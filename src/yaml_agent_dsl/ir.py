"""Compatibility re-exports for the domain AST module.

Use `yaml_agent_dsl.grammar_ast` directly for new code.
"""

from yaml_agent_dsl.grammar_ast import (
    AgentSpec,
    AppendStep,
    CallToolStep,
    DslAst,
    ExecutionContext,
    FlowSpec,
    HandoffSpec,
    IfStep,
    LoopStep,
    ReturnStep,
    RunStep,
    RuntimeConfig,
    SetStep,
    Step,
    ToolSpec,
    ast_to_dict,
    transpile_spec,
)

TranspiledSpec = DslAst
transpiled_spec_to_dict = ast_to_dict

__all__ = [
    "AgentSpec",
    "AppendStep",
    "CallToolStep",
    "DslAst",
    "ExecutionContext",
    "FlowSpec",
    "HandoffSpec",
    "IfStep",
    "LoopStep",
    "ReturnStep",
    "RunStep",
    "RuntimeConfig",
    "SetStep",
    "Step",
    "ToolSpec",
    "TranspiledSpec",
    "ast_to_dict",
    "transpile_spec",
    "transpiled_spec_to_dict",
]
