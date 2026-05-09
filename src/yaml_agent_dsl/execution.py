"""Translation from DSL AST objects to execution-specific objects."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any

from agents import Agent, WebSearchTool, function_tool
from pydantic import BaseModel, create_model

from yaml_agent_dsl.grammar_ast import AgentSpec, DslAst


@dataclass
class ExecutionAgent:
    agent_id: str
    sdk_agent: Agent


class OpenAISdkTranslator:
    """Translate DSL AST objects into OpenAI Agents SDK equivalents."""

    def __init__(self, ast: DslAst):
        self.ast = ast

    def to_sdk_agent(self, agent_id: str, runtime_agent_spec: dict[str, Any]) -> Agent:
        output_type = self._resolve_output_type(runtime_agent_spec)
        return Agent(
            name=agent_id,
            model=runtime_agent_spec.get("model"),
            instructions=runtime_agent_spec.get("instructions"),
            tools=self._resolve_agent_tools(runtime_agent_spec),
            output_type=output_type,
        )

    def build_execution_model_dict(self) -> dict[str, Any]:
        agents: dict[str, Any] = {}
        for agent_id, agent_spec in self.ast.agents.items():
            runtime_spec = self.agent_spec_to_runtime_dict(agent_spec)
            agents[agent_id] = {
                "runtime_spec": runtime_spec,
                "resolved_tools": self._resolved_tool_descriptors(runtime_spec),
            }
        return {
            "runtime": "openai_agents_sdk",
            "agents": agents,
        }

    @staticmethod
    def agent_spec_to_runtime_dict(agent_spec: AgentSpec) -> dict[str, Any]:
        return {
            "model": agent_spec.model,
            "instructions": agent_spec.instructions,
            "prompt": agent_spec.prompt,
            "tools": list(agent_spec.tools),
            "input_schema": agent_spec.input_schema,
            "output_schema": agent_spec.output_schema,
        }

    def _resolve_agent_tools(self, runtime_agent_spec: dict[str, Any]) -> list[Any]:
        tools: list[Any] = []
        for tool_id in runtime_agent_spec.get("tools", []):
            tool_spec = self.ast.tools.get(tool_id)
            if not tool_spec:
                continue
            if tool_spec.type == "builtin" and (tool_id == "web_search" or tool_spec.ref == "web_search"):
                tools.append(WebSearchTool())
            elif tool_spec.type == "python":
                tools.append(self._python_function_tool(tool_id, {"ref": tool_spec.ref, "description": tool_spec.description}))
        return tools

    def _resolved_tool_descriptors(self, runtime_agent_spec: dict[str, Any]) -> list[dict[str, Any]]:
        descriptors: list[dict[str, Any]] = []
        for tool_id in runtime_agent_spec.get("tools", []):
            tool_spec = self.ast.tools.get(tool_id)
            if not tool_spec:
                descriptors.append({"tool_id": tool_id, "status": "missing"})
                continue
            if tool_spec.type == "builtin" and (tool_id == "web_search" or tool_spec.ref == "web_search"):
                descriptors.append({"tool_id": tool_id, "type": tool_spec.type, "resolved_as": "WebSearchTool"})
            elif tool_spec.type == "python":
                descriptors.append(
                    {
                        "tool_id": tool_id,
                        "type": tool_spec.type,
                        "resolved_as": "function_tool",
                        "ref": tool_spec.ref,
                    }
                )
            else:
                descriptors.append(
                    {
                        "tool_id": tool_id,
                        "type": tool_spec.type,
                        "resolved_as": "not_mapped",
                        "ref": tool_spec.ref,
                    }
                )
        return descriptors

    def _resolve_output_type(self, runtime_agent_spec: dict[str, Any]) -> type[Any] | None:
        schema_id = runtime_agent_spec.get("output_schema")
        if not schema_id:
            return None
        schema = self.ast.schemas.get(schema_id)
        if not isinstance(schema, dict):
            return None
        return self._schema_to_pydantic_model(schema, model_name=f"{schema_id}Output")

    def _schema_to_pydantic_model(self, schema: dict[str, Any], model_name: str) -> type[BaseModel]:
        if schema.get("type") != "object":
            # Fallback for non-object schemas.
            value_type = self._schema_to_python_type(schema, nested_name=f"{model_name}Value")
            return create_model(model_name, value=(value_type, ...))

        properties = schema.get("properties", {}) or {}
        required = set(schema.get("required", []) or [])
        field_definitions: dict[str, tuple[Any, Any]] = {}
        for field_name, field_schema in properties.items():
            annotation = self._schema_to_python_type(field_schema, nested_name=f"{model_name}_{field_name.title()}")
            if field_name in required:
                field_definitions[field_name] = (annotation, ...)
            else:
                field_definitions[field_name] = (annotation | None, None)
        return create_model(model_name, **field_definitions)

    def _schema_to_python_type(self, schema: dict[str, Any], nested_name: str) -> Any:
        schema_type = schema.get("type")
        if isinstance(schema_type, list):
            non_null = [item for item in schema_type if item != "null"]
            if len(non_null) == 1:
                base = self._schema_to_python_type({**schema, "type": non_null[0]}, nested_name=nested_name)
                return base | None
            return Any
        if schema_type == "string":
            return str
        if schema_type == "integer":
            return int
        if schema_type == "number":
            return float
        if schema_type == "boolean":
            return bool
        if schema_type == "array":
            item_schema = schema.get("items", {}) if isinstance(schema.get("items"), dict) else {}
            item_type = self._schema_to_python_type(item_schema, nested_name=f"{nested_name}Item")
            return list[item_type]
        if schema_type == "object":
            return self._schema_to_pydantic_model(schema, model_name=nested_name)
        return Any

    def _python_function_tool(self, tool_id: str, tool_spec: dict[str, Any]) -> Any:
        callable_obj = self._load_python_callable(tool_spec)

        @function_tool(name_override=tool_id, description_override=tool_spec.get("description"))
        def _wrapped_tool(**kwargs: Any) -> Any:
            try:
                return callable_obj(args=kwargs, context={})
            except TypeError:
                return callable_obj(**kwargs)

        return _wrapped_tool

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
