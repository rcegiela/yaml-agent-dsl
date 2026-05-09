#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"

SPEC_FILE="${1:-examples/interview_planned_finish.yaml}"
DUMP_TARGET="${2:-$OUT_DIR}"
LOG_FILE="${3:-$OUT_DIR/dump_transpiled.log}"

mkdir -p "$OUT_DIR" "$(dirname "$LOG_FILE")"

uv run python -m yaml_agent_dsl.cli "$SPEC_FILE" \
  --dump-transpiled-out "$DUMP_TARGET" \
  --log-level INFO \
  --log-file "$LOG_FILE"

printf 'Transpiled outputs written under %s\n' "$DUMP_TARGET"
