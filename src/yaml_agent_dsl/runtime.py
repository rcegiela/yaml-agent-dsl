"""Runtime protocol and results for executing DSL steps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class RunResult:
    output: Any
    input_tokens: int | None = None
    output_tokens: int | None = None


class AgentRuntime(Protocol):
    def run_agent(
        self,
        agent_id: str,
        agent_spec: dict[str, Any],
        args: dict[str, Any],
        context: dict[str, Any],
    ) -> RunResult:
        ...

    def call_tool(
        self,
        tool_id: str,
        tool_spec: dict[str, Any],
        args: dict[str, Any],
        context: dict[str, Any],
    ) -> RunResult:
        ...
