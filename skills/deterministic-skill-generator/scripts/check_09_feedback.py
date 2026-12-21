#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import main, read_json, stage, verdict


def check(work):
    log_file = stage(work, "09-feedback") / "feedback.json"
    if not log_file.exists():
        return {"status": "NOT_RUN", "reason": "no feedback yet: 09-feedback/feedback.json is written when it arrives"}
    rounds = read_json(log_file, "a list of {failure_id, round, failing_case, fixed}")
    findings = []
    seen = {}
    for entry in rounds if isinstance(rounds, list) else [None]:
        if not isinstance(entry, dict) or not all(k in entry for k in ("failure_id", "round", "failing_case", "fixed")):
            findings.append("each round needs failure_id, round, failing_case and fixed")
            continue
        last = seen.get(entry["failure_id"], 0)
        if entry["round"] != last + 1:
            findings.append("%s: round %s does not follow round %s" % (entry["failure_id"], entry["round"], last))
        if not str(entry["failing_case"]).strip():
            findings.append("%s round %s: write the failing case before the fix" % (entry["failure_id"], entry["round"]))
        if entry["round"] > 3:
            findings.append("%s: a fourth round on the same failure; stop and show the person" % entry["failure_id"])
        seen[entry["failure_id"]] = entry["round"]
    open_failures = [e["failure_id"] for e in rounds if isinstance(e, dict) and e.get("fixed") is False
                     and seen.get(e.get("failure_id")) == e.get("round")]
    if open_failures:
        findings.append("still failing after its last round: " + ", ".join(open_failures))
    return verdict(findings, failures=len(seen))

if __name__ == "__main__":
    raise SystemExit(main("09-feedback", check))
