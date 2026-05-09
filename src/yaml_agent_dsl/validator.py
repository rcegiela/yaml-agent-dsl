"""Grammar-based validators for YAML Agent DSL specs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from yaml_agent_dsl.expression import is_expression, validate_expression
from yaml_agent_dsl.grammar_parser import parse_key_grammar
from yaml_agent_dsl.loader import load_spec


class ValidationError(ValueError):
    """Raised when the DSL spec is invalid."""


class SpecValidator:
    """Validate YAML DSL specs against hierarchy, value, and semantic rules."""

    def __init__(self, key_grammar_text: str):
        self.rules = parse_key_grammar(key_grammar_text)

    @classmethod
    def from_file(cls, path: str | Path) -> "SpecValidator":
        return cls(Path(path).read_text(encoding="utf-8"))

    def validate(self, spec: dict[str, Any]) -> None:
        self._validate_required_rules_loaded()
        self._validate_hierarchy(spec)
        self._validate_values(spec)
        self._validate_semantics(spec)

    def _validate_required_rules_loaded(self) -> None:
        required = {"spec", "agent_body", "flow_body", "step", "run_step", "if_step", "loop_step"}
        missing = required - set(self.rules)
        if missing:
            raise ValidationError(f"Key grammar missing rules: {sorted(missing)}")

    def _validate_hierarchy(self, spec: dict[str, Any]) -> None:
        if not isinstance(spec, dict):
            raise ValidationError("Spec root must be a map/object")
        self._require_keys(spec, ["version", "agents", "flows"], "spec")
        self._allow_keys(spec, ["version", "imports", "runtime", "schemas", "prompts", "tools", "agents", "state", "flows"], "spec")

        if "prompts" in spec:
            if not isinstance(spec["prompts"], dict):
                raise ValidationError("prompts must be a map")
            for prompt_id, prompt in spec["prompts"].items():
                self._validate_identifier(prompt_id, "prompt_id")
                self._require_keys(prompt, ["text"], f"prompts.{prompt_id}")
                self._allow_keys(prompt, ["text"], f"prompts.{prompt_id}")

        if "schemas" in spec:
            if not isinstance(spec["schemas"], dict):
                raise ValidationError("schemas must be a map")
            for schema_id, schema in spec["schemas"].items():
                self._validate_identifier(schema_id, "schema_id")
                Draft202012Validator.check_schema(schema)

        if not isinstance(spec["agents"], dict) or not spec["agents"]:
            raise ValidationError("agents must be a non-empty map")
        for agent_id, agent in spec["agents"].items():
            self._validate_identifier(agent_id, "agent_id")
            if not isinstance(agent, dict):
                raise ValidationError(f"agent {agent_id!r} must be a map")
            self._require_keys(agent, ["model"], f"agents.{agent_id}")
            if ("instructions" in agent) == ("prompt" in agent):
                raise ValidationError(f"agents.{agent_id} must contain exactly one of instructions or prompt")
            self._allow_keys(agent, ["model", "instructions", "prompt", "tools", "handoffs", "input_schema", "output_schema"], f"agents.{agent_id}")
            if "handoffs" in agent:
                if not isinstance(agent["handoffs"], list):
                    raise ValidationError(f"agents.{agent_id}.handoffs must be a list")
                for handoff in agent["handoffs"]:
                    self._require_keys(handoff, ["to"], f"agents.{agent_id}.handoffs[]")
                    self._allow_keys(handoff, ["to", "when", "description"], f"agents.{agent_id}.handoffs[]")

        if "tools" in spec:
            if not isinstance(spec["tools"], dict):
                raise ValidationError("tools must be a map")
            for tool_id, tool in spec["tools"].items():
                self._validate_identifier(tool_id, "tool_id")
                self._require_keys(tool, ["type"], f"tools.{tool_id}")
                self._allow_keys(tool, ["type", "ref", "description", "input_schema", "output_schema"], f"tools.{tool_id}")

        if not isinstance(spec["flows"], dict) or not spec["flows"]:
            raise ValidationError("flows must be a non-empty map")
        for flow_id, flow in spec["flows"].items():
            self._validate_identifier(flow_id, "flow_id")
            if not isinstance(flow, dict):
                raise ValidationError(f"flow {flow_id!r} must be a map")
            self._require_keys(flow, ["steps"], f"flows.{flow_id}")
            self._allow_keys(flow, ["input_schema", "output_schema", "state", "steps"], f"flows.{flow_id}")
            self._validate_steps(flow["steps"], f"flows.{flow_id}.steps")

    def _validate_steps(self, steps: Any, path: str) -> None:
        if not isinstance(steps, list):
            raise ValidationError(f"{path} must be a list")
        for idx, step in enumerate(steps):
            step_path = f"{path}[{idx}]"
            if not isinstance(step, dict):
                raise ValidationError(f"{step_path} must be a map")
            step_kinds = [k for k in ["run", "call_tool", "if", "loop", "set", "append", "return"] if k in step]
            if len(step_kinds) != 1:
                raise ValidationError(f"{step_path} must contain exactly one step kind, found {step_kinds}")
            kind = step_kinds[0]
            if kind == "run":
                self._allow_keys(step, ["id", "run", "with"], step_path)
            elif kind == "call_tool":
                self._allow_keys(step, ["id", "call_tool", "with"], step_path)
            elif kind == "if":
                self._require_keys(step, ["if", "then"], step_path)
                self._allow_keys(step, ["if", "then", "else"], step_path)
                self._validate_steps(step["then"], f"{step_path}.then")
                if "else" in step:
                    self._validate_steps(step["else"], f"{step_path}.else")
            elif kind == "loop":
                self._allow_keys(step, ["loop"], step_path)
                body = step["loop"]
                if not isinstance(body, dict):
                    raise ValidationError(f"{step_path}.loop must be a map")
                self._require_keys(body, ["steps"], f"{step_path}.loop")
                if ("count" in body) == ("until" in body):
                    raise ValidationError(f"{step_path}.loop must contain exactly one of count or until")
                self._allow_keys(body, ["count", "until", "max_iterations", "steps"], f"{step_path}.loop")
                self._validate_steps(body["steps"], f"{step_path}.loop.steps")
            elif kind == "set":
                self._require_keys(step, ["set", "value"], step_path)
                self._allow_keys(step, ["set", "value"], step_path)
            elif kind == "append":
                self._allow_keys(step, ["append"], step_path)
                body = step["append"]
                self._require_keys(body, ["to", "value"], f"{step_path}.append")
                self._allow_keys(body, ["to", "value"], f"{step_path}.append")
            elif kind == "return":
                self._allow_keys(step, ["return"], step_path)

    def _validate_values(self, node: Any) -> None:
        if is_expression(node):
            validate_expression(node)
        elif isinstance(node, list):
            for item in node:
                self._validate_values(item)
        elif isinstance(node, dict):
            for item in node.values():
                self._validate_values(item)
        elif isinstance(node, (str, int, float, bool)) or node is None:
            return
        else:
            raise ValidationError(f"Unsupported YAML value type: {type(node).__name__}")

    def _validate_semantics(self, spec: dict[str, Any]) -> None:
        agents = set(spec["agents"].keys())
        tools = set(spec.get("tools", {}).keys())
        schemas = set(spec.get("schemas", {}).keys())
        prompts = set(spec.get("prompts", {}).keys())

        for agent_id, agent in spec["agents"].items():
            if "prompt" in agent and agent["prompt"] not in prompts:
                raise ValidationError(f"agents.{agent_id}.prompt references unknown prompt {agent['prompt']!r}")
            for schema_field in ["input_schema", "output_schema"]:
                if schema_field in agent and agent[schema_field] not in schemas:
                    raise ValidationError(f"agents.{agent_id}.{schema_field} references unknown schema {agent[schema_field]!r}")
            for tool in agent.get("tools", []):
                if tool not in tools:
                    raise ValidationError(f"agents.{agent_id}.tools references unknown tool {tool!r}")
            for handoff in agent.get("handoffs", []):
                if handoff["to"] not in agents:
                    raise ValidationError(f"agents.{agent_id}.handoffs references unknown agent {handoff['to']!r}")

        for tool_id, tool in spec.get("tools", {}).items():
            for schema_field in ["input_schema", "output_schema"]:
                if schema_field in tool and tool[schema_field] not in schemas:
                    raise ValidationError(f"tools.{tool_id}.{schema_field} references unknown schema {tool[schema_field]!r}")

        for flow_id, flow in spec["flows"].items():
            for schema_field in ["input_schema", "output_schema"]:
                if schema_field in flow and flow[schema_field] not in schemas:
                    raise ValidationError(f"flows.{flow_id}.{schema_field} references unknown schema {flow[schema_field]!r}")
            seen_step_ids: set[str] = set()
            self._validate_step_semantics(flow["steps"], flow_id, agents, tools, seen_step_ids)

    def _validate_step_semantics(self, steps: list[dict[str, Any]], flow_id: str, agents: set[str], tools: set[str], seen: set[str]) -> None:
        for step in steps:
            if "id" in step:
                if step["id"] in seen:
                    raise ValidationError(f"flows.{flow_id} duplicate step id {step['id']!r}")
                seen.add(step["id"])
            if "run" in step and step["run"] not in agents:
                raise ValidationError(f"flows.{flow_id} references unknown agent {step['run']!r}")
            if "call_tool" in step and step["call_tool"] not in tools:
                raise ValidationError(f"flows.{flow_id} references unknown tool {step['call_tool']!r}")
            if "if" in step:
                self._validate_step_semantics(step["then"], flow_id, agents, tools, seen)
                self._validate_step_semantics(step.get("else", []), flow_id, agents, tools, seen)
            if "loop" in step:
                body = step["loop"]
                if "until" in body and "max_iterations" not in body:
                    raise ValidationError(f"flows.{flow_id} until loops require max_iterations")
                self._validate_step_semantics(body["steps"], flow_id, agents, tools, seen)

    @staticmethod
    def _require_keys(obj: dict[str, Any], keys: list[str], path: str) -> None:
        missing = [key for key in keys if key not in obj]
        if missing:
            raise ValidationError(f"{path} missing required keys: {missing}")

    @staticmethod
    def _allow_keys(obj: dict[str, Any], keys: list[str], path: str) -> None:
        unknown = [key for key in obj if key not in keys]
        if unknown:
            raise ValidationError(f"{path} has unknown keys: {unknown}")

    @staticmethod
    def _validate_identifier(value: str, label: str) -> None:
        if not isinstance(value, str) or not value.replace("_", "a").replace("-", "a").isalnum():
            raise ValidationError(f"Invalid {label}: {value!r}")


def load_yaml(path: str | Path) -> dict[str, Any]:
    return load_spec(path)
