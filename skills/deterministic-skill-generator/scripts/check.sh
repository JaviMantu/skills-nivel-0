#!/usr/bin/env bash
# One-command gate for any host: engine integrity, then self-evaluation (examples build twice
# identically; every known-bad spec must fail). Prints one stable line so its stdout can be hashed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${DSG_PYTHON:-python3}"
if ! out="$("$PY" -I "$HERE/generate.py" verify)"; then echo "$out"; echo "FAIL engine integrity"; exit 1; fi
if ! out="$("$PY" -I "$HERE/export_schema.py" --check)"; then echo "$out"; exit 1; fi
if ! out="$("$PY" -I "$HERE/generate.py" selftest)"; then echo "$out"; echo "FAIL self-evaluation"; exit 1; fi
echo "check-deterministic-skill-generator: OK"
