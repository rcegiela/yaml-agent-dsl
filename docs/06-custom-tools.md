# Custom Tools Guide

This guide explains how to add and use custom tools in `yaml-agent-dsl`.

## Tool Model In This Project

Tools are declared in YAML under `tools:` and can be consumed in two ways:

1. attach tool IDs to an agent (`agents.<id>.tools`) so the runtime exposes them to the model
2. call a tool directly with a `call_tool` step

Current runtime behavior differs by tool type, so choose the right pattern.

## Supported Tool Types

Declared by `tools.<tool_id>.type`.

- `python` - custom Python callable
- `builtin` - built-in tools (currently only `web_search` is mapped for agent-attached use)
- `agent` - tool alias that routes to another agent when used with `call_tool`
- `mcp` - declared/validated but direct `call_tool` execution is not implemented

## Declare A Python Tool

```yaml
tools:
  quality_rules:
    type: python
    ref: my_package.my_tools:quality_rules
    description: "Check interview quality rules."
    input_schema: QualityRulesInput
    output_schema: QualityRulesOutput
```

Notes:
- `ref` format is required: `module.submodule:function_name`
- schemas are optional but strongly recommended

## Python Callable Signatures

Runtime supports two callable styles:

1. context-aware style (preferred):

```python
def quality_rules(args: dict, context: dict) -> dict:
    ...
```

2. kwargs style:

```python
def quality_rules(topic: str, transcript: list[dict]) -> dict:
    ...
```

The runtime first tries `callable(args=args, context=context)`, then falls back to `callable(**args)`.

## Use Tool Via Agent

Attach tool to agent:

```yaml
agents:
  interviewer:
    model: gpt-5.5
    prompt: interviewer_prompt
    tools:
      - web_search
      - quality_rules
```

When agent runtime is built:
- `builtin` `web_search` maps to OpenAI `WebSearchTool`
- `python` maps to OpenAI `function_tool` wrapper

This is the preferred way to use model-facing tools.

## Use Tool Via `call_tool` Step

```yaml
- id: check_quality
  call_tool: quality_rules
  with:
    topic: "{{ input.topic }}"
    transcript: "{{ state.transcript }}"
```

Current direct `call_tool` runtime support:
- `python` -> supported
- `agent` -> supported (routes to referenced agent)
- `builtin` / `mcp` -> raises `NotImplementedError`

So for `web_search`, use agent-attached tools, not direct `call_tool`.

## Schema Integration

Tool schemas are validated by interpreter:

- `input_schema` validates args before tool execution
- `output_schema` validates result after execution

This catches malformed tool I/O early and keeps flow behavior predictable.

## Common Pitfalls

- wrong `ref` format (`module:function` required)
- function not importable on `PYTHONPATH`
- returning non-JSON-serializable values
- missing required schema fields in output
- calling `builtin`/`mcp` via `call_tool` (not implemented)

## Minimal End-To-End Example

```yaml
schemas:
  RuleInput:
    type: object
    required: [topic]
    properties:
      topic: { type: string }
    additionalProperties: false

  RuleOutput:
    type: object
    required: [ok]
    properties:
      ok: { type: boolean }
    additionalProperties: false

tools:
  quality_rules:
    type: python
    ref: my_package.my_tools:quality_rules
    input_schema: RuleInput
    output_schema: RuleOutput

flows:
  check:
    steps:
      - call_tool: quality_rules
        with:
          topic: "{{ input.topic }}"
      - return: "{{ steps.quality_rules.output.ok }}"
```
