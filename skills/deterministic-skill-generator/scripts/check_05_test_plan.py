#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import digest, main, need, read_json, spec_of, stage, verdict


def check(work):
    spec_file = need(stage(work, "03-spec") / "spec.json", "step 03 writes it")
    plan = read_json(stage(work, "05-test-plan") / "test-plan.json",
                     "the test generator writes it from the approved spec, before any build")
    findings = []
    if plan.get("format") != 1 or plan.get("kind") != "test-plan":
        findings.append("not a format 1 test-plan")
    if plan.get("spec_sha256") != digest(spec_file.read_bytes()):
        findings.append("spec_sha256 is not the approved spec: redesign the tests from 03-spec/spec.json")
    cases = [c for c in plan.get("cases", []) if isinstance(c, dict)] if isinstance(plan.get("cases"), list) else []
    covered = {sid for case in cases for sid in case.get("steps", [])}
    missing = [s["id"] for s in spec_of(work)["steps"] if s["id"] not in covered]
    if not cases:
        findings.append("the plan has no cases")
    if missing:
        findings.append("steps without a planned case: " + ", ".join(missing))
    return verdict(findings, cases=len(cases))

if __name__ == "__main__":
    raise SystemExit(main("05-test-plan", check))
