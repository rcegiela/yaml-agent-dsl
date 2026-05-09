"""Mermaid diagram generation for YAML Agent DSL specs.

The diagram intentionally shows only high-level node types:
- agents
- tools
- flows
- loops

Execution relationships (run/call_tool/branching/handoffs) are represented as
edges, and low-level steps such as append/set/return are omitted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MermaidBuilder:
    lines: list[str] = field(default_factory=lambda: ["flowchart TD"])
    seen_nodes: set[str] = field(default_factory=set)
    edge_count: int = 0

    def node(self, node_id: str, label: str, shape: str = "rect") -> str:
        safe_id = _safe_id(node_id)
        if safe_id not in self.seen_nodes:
            self.seen_nodes.add(safe_id)
            escaped = _escape_label(label)
            if shape == "agent":
                self.lines.append(f"  {safe_id}([\"{escaped}\"])")
            elif shape == "flow":
                self.lines.append(f"  {safe_id}[[\"{escaped}\"]]")
            elif shape == "loop":
                self.lines.append(f"  {safe_id}{{{{\"{escaped}\"}}}}")
            elif shape == "decision":
                self.lines.append(f"  {safe_id}{{\"{escaped}\"}}")
            elif shape == "tool":
                self.lines.append(f"  {safe_id}[/\"{escaped}\"/]")
            else:
                self.lines.append(f"  {safe_id}[\"{escaped}\"]")
        return safe_id

    def edge(self, source: str, target: str, label: str | None = None, style: str = "-->") -> None:
        if label:
            self.lines.append(f"  {source} {style}|{_escape_edge_label(label)}| {target}")
        else:
            self.lines.append(f"  {source} {style} {target}")

    def render(self) -> str:
        return "\n".join(self.lines) + "\n"


def generate_mermaid(spec: dict[str, Any]) -> str:
    """Generate a high-level Mermaid diagram from a merged DSL spec."""
    builder = MermaidBuilder()
    _add_agents(builder, spec)
    _add_tools(builder, spec)
    _add_handoffs(builder, spec)
    _add_flows(builder, spec)
    return builder.render()


def _add_agents(builder: MermaidBuilder, spec: dict[str, Any]) -> None:
    for agent_id in spec.get("agents", {}):
        builder.node(f"agent_{agent_id}", f"Agent: {agent_id}", shape="agent")


def _add_tools(builder: MermaidBuilder, spec: dict[str, Any]) -> None:
    for tool_id in spec.get("tools", {}):
        builder.node(f"tool_{tool_id}", f"Tool: {tool_id}", shape="tool")


def _add_handoffs(builder: MermaidBuilder, spec: dict[str, Any]) -> None:
    for agent_id, agent in spec.get("agents", {}).items():
        source = builder.node(f"agent_{agent_id}", f"Agent: {agent_id}", shape="agent")
        for handoff in agent.get("handoffs", []):
            target_agent = handoff.get("to")
            if not target_agent:
                continue
            target = builder.node(f"agent_{target_agent}", f"Agent: {target_agent}", shape="agent")
            label = "handoff"
            if handoff.get("when"):
                label = f"handoff when {handoff['when']}"
            builder.edge(source, target, label=label, style="-.->")


def _add_flows(builder: MermaidBuilder, spec: dict[str, Any]) -> None:
    for flow_id, flow in spec.get("flows", {}).items():
        flow_node = builder.node(f"flow_{flow_id}", f"Flow: {flow_id}", shape="flow")
        _add_step_edges(builder, flow.get("steps", []), source_node=flow_node, parent_id=f"flow_{flow_id}")


def _add_step_edges(
    builder: MermaidBuilder,
    steps: list[dict[str, Any]],
    source_node: str,
    parent_id: str,
    edge_prefix: str | None = None,
) -> None:
    for index, step in enumerate(steps):
        edge_label = _edge_label_for_step(step, edge_prefix=edge_prefix)

        if "run" in step:
            agent_id = step["run"]
            agent_node = builder.node(f"agent_{agent_id}", f"Agent: {agent_id}", shape="agent")
            builder.edge(source_node, agent_node, label=edge_label)
            continue

        if "call_tool" in step:
            tool_id = step["call_tool"]
            tool_node = builder.node(f"tool_{tool_id}", f"Tool: {tool_id}", shape="tool")
            builder.edge(source_node, tool_node, label=edge_label)
            continue

        if "loop" in step:
            body = step["loop"]
            loop_label = _loop_label(body)
            loop_node = builder.node(f"{parent_id}_loop_{index}", loop_label, shape="loop")
            builder.edge(source_node, loop_node, label=edge_label)
            _add_step_edges(
                builder,
                body.get("steps", []),
                source_node=loop_node,
                parent_id=f"{parent_id}_loop_{index}",
                edge_prefix=edge_prefix,
            )
            continue

        if "if" in step:
            condition = str(step.get("if", "condition"))
            then_prefix = _combine_label(edge_prefix, f"if {condition} then")
            _add_step_edges(
                builder,
                step.get("then", []),
                source_node=source_node,
                parent_id=f"{parent_id}_if_{index}_then",
                edge_prefix=then_prefix,
            )
            else_steps = step.get("else", [])
            if else_steps:
                else_prefix = _combine_label(edge_prefix, f"if {condition} else")
                _add_step_edges(
                    builder,
                    else_steps,
                    source_node=source_node,
                    parent_id=f"{parent_id}_if_{index}_else",
                    edge_prefix=else_prefix,
                )


def _edge_label_for_step(step: dict[str, Any], edge_prefix: str | None = None) -> str:
    if "run" in step:
        core = f"run {step['run']}"
    elif "call_tool" in step:
        core = f"call_tool {step['call_tool']}"
    elif "loop" in step:
        core = "loop"
    else:
        core = "edge"
    return _combine_label(edge_prefix, core)


def _loop_label(body: dict[str, Any]) -> str:
    if "count" in body:
        return f"Loop x{body['count']}"
    return f"Loop until {body.get('until', 'condition')}"


def _combine_label(prefix: str | None, core: str) -> str:
    if prefix:
        return f"{prefix}; {core}"
    return core


def _safe_id(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", value)


def _escape_label(value: str) -> str:
    return str(value).replace('"', "'").replace("\n", " ")


def _escape_edge_label(value: str) -> str:
    return _escape_label(value).replace("|", "/")
