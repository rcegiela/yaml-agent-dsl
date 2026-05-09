#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"

TOPIC="${1:-AI consciousness}"
OUTPUT_DIR="${2:-$OUT_DIR}"
RESULT_JSON="${3:-$OUT_DIR/interview_improvement_result.json}"
LOG_FILE="${4:-$OUT_DIR/interview_improvement.log}"
ITERATIONS="${5:-3}"

mkdir -p "$OUTPUT_DIR" "$(dirname "$RESULT_JSON")" "$(dirname "$LOG_FILE")"

uv run python -m agent_improving_agent.run \
  --topic "$TOPIC" \
  --iterations "$ITERATIONS" \
  --output-dir "$OUTPUT_DIR" \
  --result-json-out "$RESULT_JSON" \
  --log-level INFO \
  --log-file "$LOG_FILE"
