# Input And Output Schemas

This guide explains how `input_schema` and `output_schema` work in `yaml-agent-dsl`.

## Why Schemas Matter

Schemas are used to:
- define expected structure for agent/tool/flow inputs and outputs
- validate data at runtime
- fail fast with clear validation errors
- improve reliability of multi-step flows

Schemas are JSON Schema objects (Draft 2020-12 compatible).

## Where Schemas Are Declared

Declare reusable schemas under top-level `schemas:`.

```yaml
schemas:
  Question:
    type: object
    required: [question, turn]
    properties:
      question: { type: string }
      turn: { type: integer }
    additionalProperties: false
```

Then reference them from:
- agents (`input_schema`, `output_schema`)
- tools (`input_schema`, `output_schema`)
- flows (`input_schema`, `output_schema`)

## Agents: Input And Output Validation

```yaml
agents:
  interviewer:
    model: gpt-5.5
    prompt: interviewer_prompt
    input_schema: QuestionInput
    output_schema: Question
```

Runtime behavior:
1. Before `run` step execution, agent args are validated against `input_schema` (if provided).
2. After model response, output is validated against `output_schema` (if provided).

If validation fails, execution raises `StructuredOutputError`.

## Tools: Input And Output Validation

```yaml
tools:
  quality_rules:
    type: python
    ref: my_pkg.tools:quality_rules
    input_schema: RuleInput
    output_schema: RuleOutput
```

Runtime behavior in `call_tool`:
1. `with` arguments are validated against `tools.<id>.input_schema` (if provided).
2. Tool return value is validated against `tools.<id>.output_schema` (if provided).

## Flows: Input And Final Output Validation

```yaml
flows:
  create_interview:
    input_schema: InterviewInput
    output_schema: InterviewOutput
    steps: [...]
```

Runtime behavior:
1. `input_data` passed to `run_flow` is validated against flow `input_schema`.
2. Final returned value from flow is validated against flow `output_schema`.

## Validation At Load Time vs Runtime

Two separate checks happen:

1. Spec validation time:
   - referenced schema IDs must exist in `schemas`
   - schema objects are checked as valid JSON Schema

2. Runtime execution:
   - actual values are validated against those schemas

This means a spec can be structurally valid, but still fail during execution if model/tool outputs do not match the schema.

## OpenAI Runtime And Structured Outputs

For agent `output_schema`, the OpenAI adapter tries to improve structured responses by converting schema definitions to a Pydantic model used as SDK `output_type`, then still applies local JSON Schema validation in the interpreter.

Practical result:
- better chance of model returning the right shape
- hard validation guard remains in interpreter

## Common Failure Modes

- unknown schema ID reference
- required field missing in output
- wrong type (`string` instead of `object`, etc.)
- extra fields when `additionalProperties: false`
- nullability mismatch (`type: string` vs `type: [string, "null"]`)

## Recommended Schema Practices

- Keep schemas small and explicit.
- Use `required` deliberately.
- Use `additionalProperties: false` for strict outputs.
- Add enums for constrained fields.
- Use dedicated schemas for each step interface instead of one large schema.
- Version schema IDs when making breaking shape changes.

## Minimal End-To-End Example

```yaml
schemas:
  EchoInput:
    type: object
    required: [text]
    properties:
      text: { type: string }
    additionalProperties: false

  EchoOutput:
    type: object
    required: [echo]
    properties:
      echo: { type: string }
    additionalProperties: false

agents:
  echoer:
    model: gpt-5.5
    prompt: echo_prompt
    input_schema: EchoInput
    output_schema: EchoOutput

flows:
  run_echo:
    input_schema: EchoInput
    output_schema: EchoOutput
    steps:
      - id: call_echoer
        run: echoer
        with:
          text: "{{ input.text }}"
      - return: "{{ steps.call_echoer.output }}"
```
