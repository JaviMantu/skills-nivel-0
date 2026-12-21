#!/usr/bin/env bash
set -euo pipefail
runner_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
exec "${DSG_PYTHON:-python3}" "$runner_dir/run.py" "$@"
