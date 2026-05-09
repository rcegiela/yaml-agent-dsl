# Examples

## YAML Examples In Repository

- `examples/interview.yaml` - original interview flow example.
- `examples/interview_planned_finish.yaml` - planner-driven interview with formatter output.
- `examples/prompts.yaml`, `examples/schemas.yaml` - shared imports for original example.
- `examples/interview_planned_finish_prompts.yaml`, `examples/interview_planned_finish_schemas.yaml` - imports for planned-finish example.

## Typical Commands

```bash
scripts/validate_examples.sh
scripts/run_interview.sh "AI consciousness"
scripts/generate_diagram.sh
scripts/run_agent_improving_agent.sh "AI consciousness" ./temp ./temp/interview_improvement_result.json ./temp/interview_improvement.log 3
```

## Agent Improving Agent Pipeline

```mermaid
flowchart TD
  A[[CLI input<br/>(topic, iterations, output-dir)]]
  B[[improvement_flow.yaml]]
  C[[improvement_schemas.yaml]]
  D[[improvement_prompts.yaml]]
  E[[Base interview YAMLs<br/>(main + prompts + schemas)]]

  T1(Load + validate improvement spec)
  F[[Interpreter + OpenAI runtime]]

  T2(Iteration loop<br/>(N times, default 3))
  T3(Run baseline interview flow)
  G[[Interview markdown]]

  T4(Assess interview quality)
  H[[Assessment + recommendations]]

  T5(Generate improved YAML bundle)
  I[[Improved YAMLs<br/>(main/prompts/schemas)]]

  T6(Save iteration artifacts)
  J[[iteration_XX/interview.md]]
  K[[iteration_XX/assessment_recommendations.json]]
  L[[iteration_XX/iteration_result.json]]
  M[[iteration_XX/*.improved.yaml]]

  T7(Chain improved YAMLs into next iteration)
  T8(Final aggregation)
  N[[interview_improvement_result.json<br/>(runs, scores, token totals)]]

  A --> T1
  B --> T1
  C --> T1
  D --> T1
  T1 --> F

  F --> T2
  E --> T3
  I --> T3
  T2 --> T3 --> G
  G --> T4 --> H
  H --> T5 --> I
  I --> T6
  G --> T6
  H --> T6

  T6 --> J
  T6 --> K
  T6 --> L
  T6 --> M

  T6 --> T7 --> T2
  T2 --> T8 --> N
```

## Generated Artifacts

`./temp` contains run outputs, including:
- per-iteration markdown interview (`interview.md`)
- per-iteration assessment JSON
- per-iteration result JSON
- improved YAML variants
- aggregate result JSON (`interview_improvement_result.json`)
