#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import effects
import mandate
from checks_common import approval_findings, main, need, passed, read_json, spec_of, stage, verdict


def check(work):
    spec = need(stage(work, "03-spec") / "spec.json", "step 03 writes it")
    approval = read_json(stage(work, "approvals") / "04_approve_spec.json",
                         "the person writes {author, date, sha256} of 03-spec/spec.json")
    if passed(work, mandate.SPEC) is None:
        return verdict(approval_findings(approval, spec))
    refused = mandate.refusal(approval, spec.read_bytes(), work)
    findings = ([refused] if refused else []) + ["a person decides this, not a mandate: " + e for e in effects.of_spec(spec_of(work), spec.parent)]
    return verdict(findings, passed_under_mandate=approval.get("mandate"))

if __name__ == "__main__":
    raise SystemExit(main("04-approve-spec", check))
