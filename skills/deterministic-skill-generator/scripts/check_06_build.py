#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import built_package, child, digest, main, need, read_json, stage, verdict


def check(work):
    package = built_package(work)
    proof = read_json(package / "build-proof.json", "build writes it")
    plan = need(stage(work, "05-test-plan") / "test-plan.json", "step 05 writes it")
    findings = []
    if proof.get("status") != "BUILT_VERIFIED":
        findings.append("build-proof status is %s" % proof.get("status"))
    if proof.get("behavioral_selftest", {}).get("coverage", {}).get("gaps") != []:
        findings.append("coverage gaps are not empty")
    if (proof.get("test_plan") or {}).get("sha256") != digest(plan.read_bytes()):
        findings.append("build-proof does not bind 05-test-plan/test-plan.json: build again with --test-plan")
    code, out = child(package, "verify")
    if code != 0:
        findings.append("the package fails verify: %s" % str(out.get("error", out))[:300])
    return verdict(findings, package_sha256=out.get("package_sha256"))

if __name__ == "__main__":
    raise SystemExit(main("06-build", check))
