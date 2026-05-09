# CLI Reference

This document describes:
- command-line usage (`yaml_agent_dsl.cli`)

## CLI Overview

Entry point:

```bash
python -m yaml_agent_dsl.cli <spec.yaml> [options]
```

The CLI always:
1. loads and merges imports
2. validates the spec
3. prints `validation: ok` on success

Then, depending on flags, it performs exactly one operation mode.

## CLI Arguments

- `spec` (positional) - path to DSL YAML.
- `--grammar` - path to key hierarchy EBNF (default: `grammars/key_hierarchy.ebnf`).
- `--log-level` - logger level (`ERROR` default).
- `--log-file` - write structured JSON logs to file.
- `--output-file` - append command output text to file.

Flow execution:
- `--flow <flow_id>` - run a flow.
- `--input '<json>'` - JSON object for flow input (default `{}`).
- `--result-json-out <path>` - write final flow result JSON.
- `--suppress-result-stdout` - do not print flow result JSON to stdout.

Diagram generation:
- `--diagram` - print Mermaid diagram.
- `--diagram-out <path>` - write Mermaid diagram to file (`.md` writes fenced block).

Transpilation dumps:
- `--dump-transpiled` - dump grammar AST + domain AST + execution model and exit.
- `--dump-transpiled-out <target>` - output directory or base filename stem for dumps.

## CLI Mode Behavior

Priority in current implementation:
1. dump mode (`--dump-transpiled` / `--dump-transpiled-out`)
2. diagram mode (`--diagram` / `--diagram-out`)
3. flow mode (`--flow`)

If multiple mode flags are combined, the first matching mode above wins.
