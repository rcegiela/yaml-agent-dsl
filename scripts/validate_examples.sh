#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"
LOG_FILE="${1:-$OUT_DIR/validate_examples.log}"

uv run python -m yaml_agent_dsl.cli examples/interview_planned_finish.yaml \
  --log-level INFO \
  --log-file "$LOG_FILE"
