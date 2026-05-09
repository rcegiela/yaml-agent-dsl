"""Deterministic interpreter for YAML Agent DSL flows."""

from __future__ import annotations

import logging
from typing import Any

from jsonschema import ValidationError as JsonSchemaValidationError
from jsonschema import validate as validate_json_schema

from yaml_agent_dsl.expression import eval_condition, render_template, render_value, resolve_path, set_path
from yaml_agent_dsl.grammar_ast import (
    AgentSpec,
    AppendStep,
    CallToolStep,
    DslAst,
    ExecutionContext,
    IfStep,
    LoopStep,
    ReturnStep,
    RunStep,
    SetStep,
    Step,
    ToolSpec,
    transpile_spec,
)
from yaml_agent_dsl.logging_utils import log_event
from yaml_agent_dsl.runtime import AgentRuntime


class StructuredOutputError(ValueError):
    """Raised when a runtime output does not match its declared schema."""


class Interpreter:
    def __init__(self, spec: dict[str, Any] | DslAst, runtime: AgentRuntime | None = None, logger: logging.Logger | None = None):
        self.spec = transpile_spec(spec) if isinstance(spec, dict) else spec
        if runtime is None:
            from yaml_agent_dsl.openai_runtime import OpenAIAgentRuntime

            runtime = OpenAIAgentRuntime(spec=self.spec)
        self.runtime = runtime
        self.logger = logger or logging.getLogger("yaml_agent_dsl")

    def run_flow(self, flow_id: str, input_data: dict[str, Any] | None = None) -> Any:
        if flow_id not in self.spec.flows:
            raise KeyError(f"Unknown flow {flow_id!r}")
        flow = self.spec.flows[flow_id]
        if flow.input_schema:
            self._validate_structured_value(input_data or {}, flow.input_schema, f"flows.{flow_id}.input")
        context = ExecutionContext(
            input=input_data or {},
            state=dict(self.spec.state) | dict(flow.state),
            steps={},
            context={},
            env={},
        )
        log_event(self.logger, "flow_start", flow=flow_id, input=input_data or {})
        result = self._run_steps(flow.steps, context)
        if flow.output_schema:
            self._validate_structured_value(result, flow.output_schema, f"flows.{flow_id}.output")
        log_event(self.logger, "flow_end", flow=flow_id, result=result, state=context.state)
        return result

    def _run_steps(self, steps: list[Step], context: ExecutionContext) -> Any:
        last_result: Any = None
        for step in steps:
            if isinstance(step, RunStep):
                last_result = self._run_agent_step(step, context)
            elif isinstance(step, CallToolStep):
                last_result = self._call_tool_step(step, context)
            elif isinstance(step, SetStep):
                value = render_value(step.value, context.to_scope())
                set_path(step.path, context.to_scope(), value)
                log_event(self.logger, "set", path=step.path, value=value)
                last_result = value
            elif isinstance(step, AppendStep):
                target = resolve_path(step.to, context.to_scope())
                if not isinstance(target, list):
                    raise TypeError(f"Append target {step.to!r} is not a list")
                value = render_value(step.value, context.to_scope())
                target.append(value)
                log_event(self.logger, "append", path=step.to, value=value)
                last_result = value
            elif isinstance(step, IfStep):
                branch = step.then_steps if eval_condition(step.condition, context.to_scope()) else step.else_steps
                log_event(
                    self.logger,
                    "if",
                    condition=step.condition,
                    selected="then" if branch is step.then_steps else "else",
                )
                last_result = self._run_steps(branch, context)
            elif isinstance(step, LoopStep):
                last_result = self._run_loop(step, context)
            elif isinstance(step, ReturnStep):
                value = render_value(step.value, context.to_scope())
                log_event(self.logger, "return", value=value)
                return value
        return last_result

    def _run_agent_step(self, step: RunStep, context: ExecutionContext) -> Any:
        agent_id = step.agent_id
        base_agent_spec = self.spec.agents[agent_id]
        args = render_value(step.with_args, context.to_scope())
        if base_agent_spec.input_schema:
            self._validate_structured_value(args, base_agent_spec.input_schema, f"agents.{agent_id}.input")
        agent_spec = self._prepare_agent_spec(base_agent_spec, args, context)
        log_event(self.logger, "agent_start", agent=agent_id, args=args, instructions=agent_spec.get("instructions"))
        result = self.runtime.run_agent(agent_id, agent_spec, args, context.to_scope())
        output = result.output
        if base_agent_spec.output_schema:
            self._validate_structured_value(output, base_agent_spec.output_schema, f"agents.{agent_id}.output")
        step_id = step.id or agent_id
        context.steps[step_id] = {"output": output}
        log_event(
            self.logger,
            "agent_end",
            agent=agent_id,
            step_id=step_id,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            output=output,
        )
        return output

    def _prepare_agent_spec(self, agent_spec: AgentSpec, args: dict[str, Any], context: ExecutionContext) -> dict[str, Any]:
        prepared = {
            "model": agent_spec.model,
            "tools": list(agent_spec.tools),
            "handoffs": [handoff.__dict__ for handoff in agent_spec.handoffs],
            "input_schema": agent_spec.input_schema,
            "output_schema": agent_spec.output_schema,
            "prompt": agent_spec.prompt,
            "instructions": agent_spec.instructions,
        }
        prompt_scope = context.to_scope()
        prompt_scope["args"] = args
        if prepared.get("prompt"):
            prompt_id = prepared["prompt"]
            prompt_def = self.spec.prompts.get(prompt_id)
            if prompt_def is None:
                raise KeyError(f"Unknown prompt {prompt_id!r}")
            prepared["instructions"] = render_template(prompt_def["text"], prompt_scope)
        elif prepared.get("instructions"):
            prepared["instructions"] = render_template(prepared["instructions"], prompt_scope)
        return prepared

    def _call_tool_step(self, step: CallToolStep, context: ExecutionContext) -> Any:
        tool_id = step.tool_id
        tool_spec = self.spec.tools[tool_id]
        args = render_value(step.with_args, context.to_scope())
        if tool_spec.input_schema:
            self._validate_structured_value(args, tool_spec.input_schema, f"tools.{tool_id}.input")
        log_event(self.logger, "tool_start", tool=tool_id, args=args)
        result = self.runtime.call_tool(tool_id, self._tool_spec_to_runtime_dict(tool_spec), args, context.to_scope())
        output = result.output
        if tool_spec.output_schema:
            self._validate_structured_value(output, tool_spec.output_schema, f"tools.{tool_id}.output")
        step_id = step.id or tool_id
        context.steps[step_id] = {"output": output}
        log_event(self.logger, "tool_end", tool=tool_id, step_id=step_id, output=output)
        return output

    def _run_loop(self, body: LoopStep, context: ExecutionContext) -> Any:
        if body.count is not None:
            iterations = body.count
        else:
            iterations = body.max_iterations or 1
        last_result = None
        for index in range(iterations):
            log_event(self.logger, "loop_iteration_start", iteration=index + 1)
            last_result = self._run_steps(body.steps, context)
            log_event(self.logger, "loop_iteration_end", iteration=index + 1)
            if body.until and eval_condition(body.until, context.to_scope()):
                break
        return last_result

    @staticmethod
    def _tool_spec_to_runtime_dict(tool_spec: ToolSpec) -> dict[str, Any]:
        return {
            "type": tool_spec.type,
            "ref": tool_spec.ref,
            "description": tool_spec.description,
            "input_schema": tool_spec.input_schema,
            "output_schema": tool_spec.output_schema,
        }

    def _validate_structured_value(self, value: Any, schema_id: str, path: str) -> None:
        schema = self.spec.schemas.get(schema_id)
        if schema is None:
            raise StructuredOutputError(f"{path} references unknown schema {schema_id!r}")
        try:
            validate_json_schema(instance=value, schema=schema)
        except JsonSchemaValidationError as exc:
            log_event(self.logger, "structured_output_invalid", path=path, schema=schema_id, error=exc.message, value=value)
            raise StructuredOutputError(f"{path} does not match schema {schema_id!r}: {exc.message}") from exc
        log_event(self.logger, "structured_output_valid", path=path, schema=schema_id)
