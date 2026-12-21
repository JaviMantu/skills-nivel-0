#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import main, need, stage, tool, verdict


def check(work):
    spec = need(stage(work, "03-spec") / "spec.json", "run intake.py to-spec --out <work>/03-spec, then fill")
    code, out = tool("generate.py", "check", spec)
    passed = code == 0 and out.get("status") == "PASS"
    return verdict([] if passed else [str(out.get("error", out))[:400]], order=out.get("order"))

if __name__ == "__main__":
    raise SystemExit(main("03-spec", check))
