#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"

bash scripts/validate_examples.sh \
  "$OUT_DIR/validate_examples.log"
bash scripts/run_interview.sh \
  "AI consciousness" \
  "$OUT_DIR/run_interview_result.json" \
  "$OUT_DIR/run_interview.log"
bash scripts/generate_diagram.sh \
  "$OUT_DIR/interview.md" \
  "$OUT_DIR/generate_diagram.log"
