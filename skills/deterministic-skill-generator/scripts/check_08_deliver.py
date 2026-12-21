#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tempfile

from checks_common import built_package, child, digest, main, need, spec_of, stage, tool, verdict


def check(work):
    package = built_package(work)
    name = spec_of(work)["name"]
    shipped = need(stage(work, "08-deliver") / (name + ".zip"),
                   "run <work>/06-build/%s/scripts/run.py package --out <work>/08-deliver/%s.zip" % (name, name))
    findings = []
    with tempfile.TemporaryDirectory() as temporary:
        again = Path(temporary).resolve() / (name + ".zip")
        code, out = child(package, "package", "--out", again)
        if code != 0 or digest(again.read_bytes()) != digest(shipped.read_bytes()):
            findings.append("the zip is not the package: packaging it again gives other bytes")
    code, out = tool("generate.py", "install-check", shipped)
    if code != 0:
        findings.append("install-check fails: %s" % str(out.get("error", out))[:300])
    return verdict(findings, zip_sha256=digest(shipped.read_bytes()))

if __name__ == "__main__":
    raise SystemExit(main("08-deliver", check))
