#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import subprocess

from runtime import encoded, loads, local_file, require, selftest

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Runs every case of evals/cases.json, the ones that must fail included. Exits 0 PASS, 1 FAIL.")
    parser.add_argument("--allow-code", metavar="PACKAGE_SHA256")
    args = parser.parse_args()
    try:
        cases = loads(local_file(ROOT, "evals/cases.json").read_bytes())
        require(cases == loads(local_file(ROOT, "workflow.json").read_bytes())["cases"], "evals/cases.json is not the list in workflow.json")
        result = selftest(ROOT, args.allow_code)
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        result = {"status": "FAIL", "error": str(exc)}
    sys.stdout.buffer.write(encoded(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
