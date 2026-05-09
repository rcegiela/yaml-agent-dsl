# DSL Overview And Flow

`yaml-agent-dsl` is a declarative orchestration layer for agent workflows defined in YAML.
The YAML spec is loaded, validated, transpiled into typed AST objects, and executed through a pluggable runtime (default: OpenAI Agents SDK adapter).

## End-To-End Transformation Pipeline

```mermaid
flowchart TD
  A[[YAML DSL files<br/>(root spec + imports)]]
  C[[key_hierarchy.ebnf<br/>(DSL structure grammar)]]
  D[[key_grammar_parser.ebnf<br/>(grammar parser grammar)]]
  K[[expression.ebnf<br/>(expression grammar)]]

  T1(Load + merge imports)
  B[[Merged spec dict]]

  T2(Parse DSL grammar definition)
  E[[Grammar AST<br/>(key_grammar_ast)]]

  T3(Validate spec structure + semantics)
  T4(Validate embedded expressions)
  F[[Validated spec dict]]

  T5(Transpile dict -> domain AST)
  G[[Domain AST<br/>(grammar_ast, DslAst)]]

  T6(Translate AST -> execution model)
  I[[Execution model<br/>(OpenAI Agents SDK objects + runtime wiring)]]

  T7(Runtime execution)

  A --> T1 --> B
  C --> T2
  D --> T2
  T2 --> E

  B --> T3
  E --> T3
  K --> T4
  B --> T4
  T3 --> F
  T4 --> F

  F --> T5 --> G
  G --> T6 --> I
  I --> T7
```

## Validation Layers

1. Import-aware loading (`imports:` merge).
2. Hierarchy validation (sections, step shapes).
3. Schema validation (`schemas` as JSON Schema).
4. Value walk + expression parse checks.
5. Semantic checks (references, duplicate IDs, loop safety).
6. Runtime output validation against declared schemas.

## Runtime Model

- Interpreter runs flow steps (`run`, `call_tool`, `if`, `loop`, `set`, `append`, `return`).
- Runtime behind `AgentRuntime` protocol:
  - `run_agent(...)`
  - `call_tool(...)`
- Default runtime: OpenAI Agents SDK adapter with structured output checks.
