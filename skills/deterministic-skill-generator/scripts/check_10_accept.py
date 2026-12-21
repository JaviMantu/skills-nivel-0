#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import approval_findings, main, need, read_json, spec_of, stage, verdict


def check(work):
    name = spec_of(work)["name"]
    shipped = need(stage(work, "08-deliver") / (name + ".zip"), "step 08 writes it")
    approval = read_json(stage(work, "approvals") / "10_accept.json",
                         "the person writes {author, date, sha256} of 08-deliver/%s.zip once it is a wow" % name)
    return verdict(approval_findings(approval, shipped))

if __name__ == "__main__":
    raise SystemExit(main("10-accept", check))
