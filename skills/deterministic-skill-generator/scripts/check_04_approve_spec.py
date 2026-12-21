#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import approval_findings, main, need, read_json, stage, verdict


def check(work):
    spec = need(stage(work, "03-spec") / "spec.json", "step 03 writes it")
    approval = read_json(stage(work, "approvals") / "04_approve_spec.json",
                         "the person writes {author, date, sha256} of 03-spec/spec.json")
    return verdict(approval_findings(approval, spec))

if __name__ == "__main__":
    raise SystemExit(main("04-approve-spec", check))
