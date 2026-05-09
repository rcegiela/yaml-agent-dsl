# Code Components

## Core Package

Main implementation is in `src/yaml_agent_dsl/`.

- `cli.py` - command-line entry for validate/run/diagram/dump operations
- `loader.py` - YAML load + import merge
- `validator.py` - hierarchy/value/semantic checks
- `expression.py` - expression parsing/validation/evaluation
- `grammar_parser.py` - grammar parsing utilities
- `grammar_ast.py` - domain AST (`DslAst`, steps, flows, transpilation)
- `execution.py` - AST to runtime execution translation
- `interpreter.py` - deterministic flow runner
- `runtime.py` - `AgentRuntime` protocol + `RunResult`
- `openai_runtime.py` - OpenAI Agents SDK runtime adapter
- `diagram.py` - high-level Mermaid graph generation
- `logging_utils.py` - stdout/file logging formatters and helpers

## Grammars

`grammars/` contains EBNF sources used by parser/validation components:
- `key_hierarchy.ebnf`
- `key_grammar_parser.ebnf`
- `expression.ebnf`
- `values.ebnf`

## Agent Improving Agent

`src/agent_improving_agent/` contains iterative meta-flow logic:

- `improvement_flow.yaml` - orchestration spec
- `improvement_schemas.yaml` - schemas for assessment/update IO
- `improvement_prompts.yaml` - assessor/updater prompt definitions
- `tools.py` - Python tools for baseline run and writing improved YAMLs
- `run.py` - iterative runner (`--iterations`, per-iteration artifacts)

## Scripts

`scripts/` provides operational entry points:
- `validate_examples.sh`
- `run_interview.sh`
- `generate_diagram.sh`
- `dump_transpiled.sh`
- `run_agent_improving_agent.sh`
- `run_all_examples.sh`
- `clear_temp.sh`
