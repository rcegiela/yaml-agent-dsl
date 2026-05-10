# yaml-agent-dsl

`yaml-agent-dsl` is an experimental YAML DSL for declarative AI-agent orchestration with grammar-aware validation and runtime execution, including meta-agent workflows where agents can create, assess, and improve other agents.

## Quick Start

```bash
pip install -e .
chmod +x scripts/*.sh
scripts/validate_examples.sh
scripts/run_interview.sh "AI consciousness"
```

## Documentation

- [`01-overview-and-flow.md`](docs/01-overview-and-flow.md) - overall concept, runtime flow, and transformation pipeline diagram
- [`02-yaml-syntax.md`](docs/02-yaml-syntax.md) - YAML DSL syntax, expressions, and detailed flow step reference
- [`03-code-components.md`](docs/03-code-components.md) - module/component reference
- [`04-examples.md`](docs/04-examples.md) - examples, commands, and agent-improving-agent pipeline diagram
- [`05-cli-and-flow-steps.md`](docs/05-cli-and-flow-steps.md) - CLI usage reference
- [`06-custom-tools.md`](docs/06-custom-tools.md) - how to define and use custom tools
- [`07-input-output-schemas.md`](docs/07-input-output-schemas.md) - schema definitions, runtime validation, and best practices

## License

Apache-2.0
