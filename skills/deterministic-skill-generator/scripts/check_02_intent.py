#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import main, need, stage, tool, verdict


def check(work):
    ledger = need(stage(work, "02-intent") / "ledger", "run intake.py init --ledger <work>/02-intent/ledger")
    code, out = tool("intake.py", "status", "--ledger", ledger)
    if out.get("status") == "DEMOTED":
        return verdict(["the simplest sufficient level is a checklist: do not build a skill"])
    return verdict([] if out.get("status") == "COMPLETE" else out.get("gaps") or [str(out)[:300]],
                   playback_sha256=out.get("playback_sha256"), assumptions=out.get("assumptions"),
                   passed_under_mandate=out.get("passed_under_mandate"))

if __name__ == "__main__":
    raise SystemExit(main("02-intent", check))
