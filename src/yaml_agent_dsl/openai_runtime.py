"""OpenAI Agents SDK runtime adapter."""

from __future__ import annotations

import importlib
import json
from typing import Any

from agents import Runner

from yaml_agent_dsl.env_utils import load_dotenv_if_available
from yaml_agent_dsl.execution import OpenAISdkTranslator
from yaml_agent_dsl.grammar_ast import DslAst, transpile_spec
from yaml_agent_dsl.runtime import RunResult


class OpenAIAgentRuntime:
    """Runtime adapter that executes DSL steps with the OpenAI Agents SDK."""

    def __init__(self, spec: dict[str, Any] | DslAst, max_turns: int = 10):
        load_dotenv_if_available()
        self.spec = transpile_spec(spec) if isinstance(spec, dict) else spec
        self.max_turns = max_turns
        self.translator = OpenAISdkTranslator(self.spec)

    def run_agent(self, agent_id: str, agent_spec: dict[str, Any], args: dict[str, Any], context: dict[str, Any]) -> RunResult:
        agent = self.translator.to_sdk_agent(agent_id, agent_spec)
        result = Runner.run_sync(agent, input=json.dumps(args, ensure_ascii=False), context=context, max_turns=self.max_turns)
        output = result.final_output
        if hasattr(output, "model_dump"):
            output = output.model_dump()
        input_tokens, output_tokens = self._extract_token_usage(result)
        return RunResult(output=output, input_tokens=input_tokens, output_tokens=output_tokens)

    def call_tool(self, tool_id: str, tool_spec: dict[str, Any], args: dict[str, Any], context: dict[str, Any]) -> RunResult:
        tool_type = tool_spec.get("type")
        if tool_type == "python":
            return RunResult(self._execute_python_tool(tool_spec, args, context))
        if tool_type == "agent":
            ref = tool_spec.get("ref", tool_id)
            target_agent = self.spec.agents.get(ref)
            if target_agent is None:
                raise KeyError(f"Tool {tool_id!r} references unknown agent {ref!r}")
            return self.run_agent(ref, self.translator.agent_spec_to_runtime_dict(target_agent), args, context)
        if tool_type in {"builtin", "mcp"}:
            raise NotImplementedError(
                f"Direct call_tool for {tool_type!r} is not implemented yet. "
                "Use a run step with an agent that includes tool access."
            )
        raise ValueError(f"Unsupported tool type {tool_type!r} for tool {tool_id!r}")

    def _execute_python_tool(self, tool_spec: dict[str, Any], args: dict[str, Any], context: dict[str, Any]) -> Any:
        callable_obj = self._load_python_callable(tool_spec)
        return self._invoke_python_callable(callable_obj, args, context)

    @staticmethod
    def _extract_token_usage(result: Any) -> tuple[int | None, int | None]:
        raw_responses = getattr(result, "raw_responses", None)
        if isinstance(raw_responses, list):
            total_in = 0
            total_out = 0
            found_any = False
            for raw in raw_responses:
                for candidate in (raw, getattr(raw, "response", None), getattr(raw, "usage", None)):
                    in_tok, out_tok = OpenAIAgentRuntime._extract_tokens_from_candidate(candidate)
                    if in_tok is not None:
                        total_in += in_tok
                        found_any = True
                    if out_tok is not None:
                        total_out += out_tok
                        found_any = True
            if found_any:
                return total_in, total_out

        for candidate in (getattr(result, "usage", None), getattr(result, "final_response", None), result):
            in_tok, out_tok = OpenAIAgentRuntime._extract_tokens_from_candidate(candidate)
            if in_tok is not None or out_tok is not None:
                return in_tok, out_tok
        return None, None

    @staticmethod
    def _extract_tokens_from_candidate(candidate: Any) -> tuple[int | None, int | None]:
        if candidate is None:
            return None, None
        if hasattr(candidate, "model_dump"):
            try:
                dumped = candidate.model_dump()
            except Exception:
                dumped = None
            if isinstance(dumped, dict):
                return OpenAIAgentRuntime._extract_tokens_from_mapping(dumped)
        if isinstance(candidate, dict):
            return OpenAIAgentRuntime._extract_tokens_from_mapping(candidate)
        input_tokens = getattr(candidate, "input_tokens", None)
        output_tokens = getattr(candidate, "output_tokens", None)
        if isinstance(input_tokens, int) or isinstance(output_tokens, int):
            return (
                input_tokens if isinstance(input_tokens, int) else None,
                output_tokens if isinstance(output_tokens, int) else None,
            )
        usage = getattr(candidate, "usage", None)
        if usage is not None and usage is not candidate:
            return OpenAIAgentRuntime._extract_tokens_from_candidate(usage)
        return None, None

    @staticmethod
    def _extract_tokens_from_mapping(mapping: dict[str, Any]) -> tuple[int | None, int | None]:
        in_tok = mapping.get("input_tokens")
        out_tok = mapping.get("output_tokens")
        if isinstance(in_tok, int) or isinstance(out_tok, int):
            return in_tok if isinstance(in_tok, int) else None, out_tok if isinstance(out_tok, int) else None
        usage = mapping.get("usage")
        if isinstance(usage, dict):
            nested_in = usage.get("input_tokens")
            nested_out = usage.get("output_tokens")
            if isinstance(nested_in, int) or isinstance(nested_out, int):
                return (
                    nested_in if isinstance(nested_in, int) else None,
                    nested_out if isinstance(nested_out, int) else None,
                )
        return None, None

    @staticmethod
    def _invoke_python_callable(callable_obj: Any, args: dict[str, Any], context: dict[str, Any]) -> Any:
        try:
            return callable_obj(args=args, context=context)
        except TypeError:
            return callable_obj(**args)

    @staticmethod
    def _load_python_callable(tool_spec: dict[str, Any]) -> Any:
        ref = tool_spec.get("ref")
        if not ref or ":" not in ref:
            raise ValueError("Python tool requires ref in 'module.submodule:function_name' format")
        module_name, callable_name = ref.split(":", 1)
        module = importlib.import_module(module_name)
        try:
            return getattr(module, callable_name)
        except AttributeError as exc:
            raise ValueError(f"Python tool callable {callable_name!r} not found in module {module_name!r}") from exc
