#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"
TOPIC="${1:-AI consciousness}"
RESULT_JSON="${2:-$OUT_DIR/run_interview_result.json}"
LOG_FILE="${3:-$OUT_DIR/run_interview.log}"

uv run python -m yaml_agent_dsl.cli examples/interview_planned_finish.yaml \
  --flow create_interview \
  --input "{\"topic\": \"${TOPIC}\"}" \
  --result-json-out "$RESULT_JSON" \
  --suppress-result-stdout \
  --log-level INFO \
  --log-file "$LOG_FILE"
