"""Domain AST nodes for YAML Agent DSL specs.

These AST objects map 1:1 to DSL entities (agents, tools, flows, steps, loops).
Execution runtimes can translate these nodes into execution-specific structures
such as OpenAI Agents SDK objects.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RuntimeConfig:
    default_model: str | None = None
    tracing: bool | None = None
    log_level: str | None = None


@dataclass
class ToolSpec:
    tool_id: str
    type: str
    ref: str | None = None
    description: str | None = None
    input_schema: str | None = None
    output_schema: str | None = None


@dataclass
class HandoffSpec:
    to: str
    when: str | None = None
    description: str | None = None


@dataclass
class AgentSpec:
    agent_id: str
    model: str
    instructions: str | None = None
    prompt: str | None = None
    tools: list[str] = field(default_factory=list)
    handoffs: list[HandoffSpec] = field(default_factory=list)
    input_schema: str | None = None
    output_schema: str | None = None


@dataclass
class RunStep:
    kind: str = "run"
    id: str | None = None
    agent_id: str = ""
    with_args: dict[str, Any] = field(default_factory=dict)


@dataclass
class CallToolStep:
    kind: str = "call_tool"
    id: str | None = None
    tool_id: str = ""
    with_args: dict[str, Any] = field(default_factory=dict)


@dataclass
class IfStep:
    kind: str = "if"
    condition: str = ""
    then_steps: list["Step"] = field(default_factory=list)
    else_steps: list["Step"] = field(default_factory=list)


@dataclass
class LoopStep:
    kind: str = "loop"
    count: int | None = None
    until: str | None = None
    max_iterations: int | None = None
    steps: list["Step"] = field(default_factory=list)


@dataclass
class SetStep:
    kind: str = "set"
    path: str = ""
    value: Any = None


@dataclass
class AppendStep:
    kind: str = "append"
    to: str = ""
    value: Any = None


@dataclass
class ReturnStep:
    kind: str = "return"
    value: Any = None


Step = RunStep | CallToolStep | IfStep | LoopStep | SetStep | AppendStep | ReturnStep


@dataclass
class FlowSpec:
    flow_id: str
    input_schema: str | None = None
    output_schema: str | None = None
    state: dict[str, Any] = field(default_factory=dict)
    steps: list[Step] = field(default_factory=list)


@dataclass
class DslAst:
    version: str
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    schemas: dict[str, Any] = field(default_factory=dict)
    prompts: dict[str, dict[str, Any]] = field(default_factory=dict)
    tools: dict[str, ToolSpec] = field(default_factory=dict)
    agents: dict[str, AgentSpec] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)
    flows: dict[str, FlowSpec] = field(default_factory=dict)


@dataclass
class ExecutionContext:
    input: dict[str, Any] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)
    steps: dict[str, dict[str, Any]] = field(default_factory=dict)
    context: dict[str, Any] = field(default_factory=dict)
    env: dict[str, Any] = field(default_factory=dict)

    def to_scope(self) -> dict[str, Any]:
        return {
            "input": self.input,
            "state": self.state,
            "steps": self.steps,
            "context": self.context,
            "env": self.env,
        }


def transpile_spec(spec: dict[str, Any]) -> DslAst:
    runtime = spec.get("runtime", {}) or {}
    transpiled = DslAst(
        version=str(spec.get("version", "0.1")),
        runtime=RuntimeConfig(
            default_model=runtime.get("default_model"),
            tracing=runtime.get("tracing"),
            log_level=runtime.get("log_level"),
        ),
        schemas=dict(spec.get("schemas", {})),
        prompts=dict(spec.get("prompts", {})),
        state=dict(spec.get("state", {})),
    )
    transpiled.tools = {
        tool_id: ToolSpec(
            tool_id=tool_id,
            type=tool.get("type"),
            ref=tool.get("ref"),
            description=tool.get("description"),
            input_schema=tool.get("input_schema"),
            output_schema=tool.get("output_schema"),
        )
        for tool_id, tool in spec.get("tools", {}).items()
    }
    transpiled.agents = {
        agent_id: AgentSpec(
            agent_id=agent_id,
            model=agent.get("model"),
            instructions=agent.get("instructions"),
            prompt=agent.get("prompt"),
            tools=list(agent.get("tools", [])),
            handoffs=[
                HandoffSpec(
                    to=handoff.get("to"),
                    when=handoff.get("when"),
                    description=handoff.get("description"),
                )
                for handoff in agent.get("handoffs", [])
            ],
            input_schema=agent.get("input_schema"),
            output_schema=agent.get("output_schema"),
        )
        for agent_id, agent in spec.get("agents", {}).items()
    }
    transpiled.flows = {
        flow_id: FlowSpec(
            flow_id=flow_id,
            input_schema=flow.get("input_schema"),
            output_schema=flow.get("output_schema"),
            state=dict(flow.get("state", {})),
            steps=_transpile_steps(flow.get("steps", [])),
        )
        for flow_id, flow in spec.get("flows", {}).items()
    }
    return transpiled


def ast_to_dict(spec: DslAst) -> dict[str, Any]:
    return asdict(spec)


def _transpile_steps(steps: list[dict[str, Any]]) -> list[Step]:
    transpiled: list[Step] = []
    for step in steps:
        if "run" in step:
            transpiled.append(
                RunStep(id=step.get("id"), agent_id=step["run"], with_args=dict(step.get("with", {})))
            )
            continue
        if "call_tool" in step:
            transpiled.append(
                CallToolStep(id=step.get("id"), tool_id=step["call_tool"], with_args=dict(step.get("with", {})))
            )
            continue
        if "if" in step:
            transpiled.append(
                IfStep(
                    condition=step["if"],
                    then_steps=_transpile_steps(step.get("then", [])),
                    else_steps=_transpile_steps(step.get("else", [])),
                )
            )
            continue
        if "loop" in step:
            body = step["loop"]
            transpiled.append(
                LoopStep(
                    count=body.get("count"),
                    until=body.get("until"),
                    max_iterations=body.get("max_iterations"),
                    steps=_transpile_steps(body.get("steps", [])),
                )
            )
            continue
        if "set" in step:
            transpiled.append(SetStep(path=step["set"], value=step["value"]))
            continue
        if "append" in step:
            body = step["append"]
            transpiled.append(AppendStep(to=body["to"], value=body["value"]))
            continue
        if "return" in step:
            transpiled.append(ReturnStep(value=step["return"]))
    return transpiled
