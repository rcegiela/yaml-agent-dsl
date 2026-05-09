#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

OUT_DIR="./temp"
mkdir -p "$OUT_DIR"

shopt -s dotglob nullglob
rm -rf "$OUT_DIR"/*
shopt -u dotglob nullglob
printf 'Cleared %s\n' "$OUT_DIR"
