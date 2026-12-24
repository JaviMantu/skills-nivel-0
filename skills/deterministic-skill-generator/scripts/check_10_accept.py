#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import Usage, approval_findings, digest, encoded, main, need, read_json, spec_of, stage, to_sign, verdict


def check(work):
    name = spec_of(work)["name"]
    shipped = need(stage(work, "08-deliver") / (name + ".zip"), "step 08 writes it")
    pending = to_sign(work)
    pending_sha256 = digest(encoded(pending))
    signature = stage(work, "approvals") / "10_accept.json"
    if not signature.exists():
        raise Usage("missing %s: the person signs the sha256 of 08-deliver/%s.zip and of TO SIGN once it is a wow" % (signature, name),
                    TO_SIGN=pending, to_sign_sha256=pending_sha256)
    approval = read_json(signature, "the person signs it")
    findings = approval_findings(approval, shipped)
    if "status" in approval:
        findings.append("a mandate never accepts the result: the person signs it")
    if pending and approval.get("to_sign_sha256") != pending_sha256:
        findings.append("the signature does not cover the TO SIGN list: sign to_sign_sha256 " + pending_sha256)
    return verdict(findings, TO_SIGN=pending, to_sign_sha256=pending_sha256)

if __name__ == "__main__":
    raise SystemExit(main("10-accept", check))
