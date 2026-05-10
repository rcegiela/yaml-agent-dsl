# YAML Syntax Guide

This guide summarizes the core DSL syntax used by this repository.

## Top-Level Sections

```yaml
version: "0.1"
imports:
  - schemas.yaml
  - prompts.yaml

runtime:
  default_model: gpt-5.5
  tracing: true
  log_level: INFO

schemas: {}
prompts: {}
tools: {}
agents: {}
state: {}
flows: {}
```

## Agents

Agents use exactly one of `prompt` or `instructions`, and may declare schemas/tools.

```yaml
agents:
  interviewer:
    model: gpt-5.5
    prompt: interviewer_prompt
    tools: [web_search]
    output_schema: Question
```

## Flows And Steps

```yaml
flows:
  create_interview:
    state:
      transcript: []
    steps:
      - id: ask
        run: interviewer
        with:
          topic: "{{ input.topic }}"

      - append:
          to: state.transcript
          value:
            speaker: interviewer
            text: "{{ steps.ask.output.question }}"
```

Supported step kinds:
- `run`
- `call_tool`
- `if` (`then` / optional `else`)
- `loop` (`count` or `until` + `max_iterations`)
- `set`
- `append`
- `return`

## Flow Definition Shape

```yaml
flows:
  my_flow:
    input_schema: OptionalSchema
    output_schema: OptionalSchema
    state: {}
    steps: []
```

Allowed flow keys:
- `input_schema` (optional)
- `output_schema` (optional)
- `state` (optional)
- `steps` (required)

## Step Kinds Reference

Each step map must contain **exactly one** of:
- `run`
- `call_tool`
- `if`
- `loop`
- `set`
- `append`
- `return`

### 1) `run` step

Runs an agent.

```yaml
- id: ask
  run: interviewer
  with:
    topic: "{{ input.topic }}"
```

Allowed keys:
- `id` (optional, must be unique within flow)
- `run` (required, agent ID)
- `with` (optional map of arguments)

Notes:
- validates `input_schema` / `output_schema` if declared on the agent
- output stored under `steps.<id or agent_id>.output`

### 2) `call_tool` step

Invokes a tool directly through runtime.

```yaml
- id: fetch
  call_tool: web_lookup
  with:
    query: "{{ input.topic }}"
```

Allowed keys:
- `id` (optional)
- `call_tool` (required, tool ID)
- `with` (optional map of arguments)

Notes:
- validates tool input/output schemas if declared
- output stored under `steps.<id or tool_id>.output`

### 3) `if` step

Conditional branching.

```yaml
- if: "{{ steps.review.output.approved == true }}"
  then:
    - return: "{{ steps.article.output.markdown }}"
  else:
    - return: "Not approved."
```

Allowed keys:
- `if` (required expression template)
- `then` (required list of steps)
- `else` (optional list of steps)

Notes:
- only selected branch executes
- branch steps are validated recursively

### 4) `loop` step

Repeats nested steps.

```yaml
- loop:
    count: 3
    steps:
      - run: interviewer
```

or:

```yaml
- loop:
    until: "{{ steps.decide.output.should_finish == true }}"
    max_iterations: 15
    steps:
      - run: interviewer
```

Loop body keys:
- `steps` (required list)
- exactly one of:
  - `count` (fixed number of iterations)
  - `until` (expression-based stop condition)
- `max_iterations` (optional in shape, but semantically required when `until` is used)

Notes:
- emits loop start/end iteration events
- `until` is checked after each iteration

### 5) `set` step

Assigns a value to a target path.

```yaml
- set: state.plan
  value: "{{ steps.plan.output }}"
```

Allowed keys:
- `set` (required path)
- `value` (required value/template)

### 6) `append` step

Appends a value to a list path.

```yaml
- append:
    to: state.transcript
    value:
      speaker: interviewer
      text: "{{ steps.ask.output.question }}"
```

Allowed keys:
- `append` (required map)

`append` body keys:
- `to` (required path to list)
- `value` (required value/template)

### 7) `return` step

Returns final value from current step block/flow.

```yaml
- return: "{{ steps.format.output.markdown }}"
```

Allowed keys:
- `return` (required value/template)

## Expressions

Expressions are embedded in `{{ ... }}` and validated by `grammars/expression.ebnf`.
Allowed roots include `input`, `state`, `steps`, `context`, `env`, `args`.

Valid:

```yaml
if: "{{ steps.review.output.approved == true }}"
value: "{{ input.topic }}"
```

Invalid (bare name):

```yaml
value: "{{ topic }}"
```

### Escaping literal `{{ ... }}`

Use a backslash to keep template markers as plain text:

```yaml
text: "Example expression: \{{ input.topic }}"
```

Rendered output keeps literal braces:

```text
Example expression: {{ input.topic }}
```

This is useful in prompt instructions and docs where you need to show examples
without executing template rendering.

## Schemas And Structured Output

`input_schema` and `output_schema` are enforced at runtime.

```yaml
agents:
  reviewer:
    model: gpt-5.5
    prompt: reviewer_prompt
    output_schema: Review
```
