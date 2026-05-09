#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"
OUT_FILE="${1:-$OUT_DIR/interview.md}"
LOG_FILE="${2:-$OUT_DIR/generate_diagram.log}"
mkdir -p "$(dirname "$OUT_FILE")" "$(dirname "$LOG_FILE")"

uv run python -m yaml_agent_dsl.cli examples/interview_planned_finish.yaml \
  --diagram-out "$OUT_FILE" \
  --log-level INFO \
  --log-file "$LOG_FILE"
printf 'Mermaid diagram written to %s\n' "$OUT_FILE"
