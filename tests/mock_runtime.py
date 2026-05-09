"""Deterministic mock runtime used only in tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from yaml_agent_dsl.runtime import RunResult


@dataclass
class MockAgentRuntime:
    counters: dict[str, int] = field(default_factory=dict)

    def run_agent(self, agent_id: str, agent_spec: dict[str, Any], args: dict[str, Any], context: dict[str, Any]) -> RunResult:
        self.counters[agent_id] = self.counters.get(agent_id, 0) + 1
        n = self.counters[agent_id]
        topic = args.get("topic") or context.get("input", {}).get("topic", "the topic")

        if agent_id == "interviewer":
            previous_answer = args.get("previous_answer")
            question = (
                f"What follows from that point about {topic}?"
                if previous_answer
                else f"What is the most important idea about {topic}?"
            )
            return RunResult({"question": question, "turn": n})

        if agent_id == "interviewee":
            question = args.get("question", "")
            return RunResult({"answer": f"As the Construct, I would answer: {question}", "turn": n})

        if agent_id == "editor":
            transcript = args.get("transcript", [])
            return RunResult({"article": _format_interview(transcript), "status": "edited"})

        if agent_id == "reviewer":
            return RunResult({"approved": True, "comments": "Approved by mock reviewer."})

        return RunResult({"agent": agent_id, "args": args})

    def call_tool(self, tool_id: str, tool_spec: dict[str, Any], args: dict[str, Any], context: dict[str, Any]) -> RunResult:
        return RunResult({"tool": tool_id, "args": args})


def _format_interview(transcript: list[dict[str, Any]]) -> str:
    lines = ["# Interview\n"]
    for turn in transcript:
        speaker = turn.get("speaker", "speaker")
        text = turn.get("text", "")
        lines.append(f"**{speaker.title()}:** {text}\n")
    return "\n".join(lines)
