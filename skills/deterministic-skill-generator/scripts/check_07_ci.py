#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import built_package, child, consent, digest, main, need, read_json, stage, verdict


def check(work):
    package = built_package(work)
    code, verified = child(package, "verify")
    if code != 0:
        return verdict(["the package fails verify: run step 06 again"])
    allowed = consent(package, verified)
    if allowed is None:
        return verdict(["this package is not the one reviewed and built with --allow-code: read its program and build again"])
    code, selftest = child(package, "selftest", *allowed)
    findings = [] if code == 0 and selftest.get("status") == "PASS" else ["child selftest fails: %s" % str(selftest)[:300]]
    report_file = stage(work, "07-ci") / "test-report.json"
    if not report_file.exists():
        if findings:
            return verdict(findings)
        return {"status": "NOT_RUN", "reason": "selftest passes; 07-ci/test-report.json from the test generator is missing"}
    report = read_json(report_file, "the test generator writes it")
    plan = need(stage(work, "05-test-plan") / "test-plan.json", "step 05 writes it")
    if report.get("package_sha256") != verified.get("package_sha256"):
        findings.append("test-report.json tested another package")
    if report.get("plan_sha256") != digest(plan.read_bytes()):
        findings.append("test-report.json followed another test plan")
    if report.get("verdict") != "PASS":
        findings.append("test-report verdict is %s" % report.get("verdict"))
    return verdict(findings)

if __name__ == "__main__":
    raise SystemExit(main("07-ci", check))
