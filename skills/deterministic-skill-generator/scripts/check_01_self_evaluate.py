#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import main, tool, verdict


def check(work):
    findings = []
    for script, args in (("generate.py", ["verify"]), ("export_schema.py", ["--check"]), ("generate.py", ["selftest"])):
        code, out = tool(script, *args)
        if code != 0:
            findings.append("%s %s exits %d: %s" % (script, " ".join(args), code, str(out.get("error", out))[:300]))
    return verdict(findings)

if __name__ == "__main__":
    raise SystemExit(main("01-self-evaluate", check))
