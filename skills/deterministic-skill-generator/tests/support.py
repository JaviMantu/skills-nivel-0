import datetime
import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
AUDITOR = ROOT.parent / "audita-determinismo/scripts/audit_skill.py"
sys.path.insert(0, str(SCRIPTS))
import mandate  # noqa: E402
from generate import build_skill  # noqa: E402
from runtime import digest, encoded, loads, verify, zip_tree  # noqa: E402

EXAMPLES = ("brief", "receipt", "approved-brief")
SIGNED = {"author": "Test person", "date": "2026-12-23"}


def run(script, *args, cwd=None, env=None):
    done = subprocess.run([sys.executable, "-I", str(script), *[str(a) for a in args]], capture_output=True, cwd=cwd,
                          env=dict(os.environ, **(env or {})), stdin=subprocess.DEVNULL, timeout=600)
    try:
        return done.returncode, loads(done.stdout)
    except ValueError:
        return done.returncode, {"text": (done.stdout + done.stderr).decode("utf-8", "replace")}


def check(number, work, **kw):
    return run(next(SCRIPTS.glob("check_%02d_*.py" % number)), "--work", work, **kw)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded(value))
    return path


def example_spec(name):
    return loads((ROOT / "examples" / name / "spec.json").read_bytes())


def build_example(name, folder):
    package = folder / example_spec(name)["name"]
    build_skill(ROOT / "examples" / name / "spec.json", package, True)
    return package


def work_with_spec(work, example):
    shutil.copytree(ROOT / "examples" / example, work / "03-spec")
    return work / "03-spec/spec.json"


def planned(work):
    spec_file = work / "03-spec/spec.json"
    spec = loads(spec_file.read_bytes())
    return save(work / "05-test-plan/test-plan.json", {
        "format": 1, "kind": "test-plan", "spec_sha256": digest(spec_file.read_bytes()),
        "cases": [{"name": c["name"], "steps": [s["id"] for s in spec["steps"]]} for c in spec["cases"]]})


def finished_work(work, example):
    spec_file = work_with_spec(work, example)
    save(work / "approvals/04_approve_spec.json", {**SIGNED, "sha256": digest(spec_file.read_bytes())})
    plan = planned(work)
    package = work / "06-build" / loads(spec_file.read_bytes())["name"]
    build_skill(spec_file, package, True, plan)
    save(work / "07-ci/test-report.json", {"package_sha256": digest(encoded(verify(package))), "verdict": "PASS",
                                           "plan_sha256": digest(plan.read_bytes())})
    zip_tree(package, work / "08-deliver" / (package.name + ".zip"), package.name)
    return package


def defects(folder):
    done = subprocess.run([sys.executable, "-B", str(AUDITOR), str(folder), "--json"], capture_output=True, text=True,
                          timeout=300)
    return [f["code"] + " " + f["problem"] for f in json.loads(done.stdout) if f["code"] != "P4"]


class Person:
    session = "0a1b2c3d-test-session"

    def __init__(self, folder, project, hours_ago=0, **changed):
        self.config, self.project = folder / "config", project
        self.env = {"CLAUDE_CONFIG_DIR": str(self.config)}
        self.at = mandate.now() - datetime.timedelta(hours=hours_ago)
        self.terms = {"goal": "Build the demo skill", "scope": [str(project)], "limits": [], "hours": 1,
                      "done": [{"criterion": "it passes", "command": "true"}], **changed}
        self.typed = "mandato " + mandate.code_of(self.terms)

    def grant(self, **changed):
        save(self.project / ".mandate/mandate.json", {
            **self.terms, "version": 1, "expires_at": (self.at + datetime.timedelta(hours=24)).isoformat(),
            "granted_by": {"plugin": "test", "command": "test", "typed": self.typed, "session": self.session,
                           "at": self.at.isoformat()}, **changed})
        return self

    def types(self, text=None, **changed):
        line = {"type": "user", "origin": {"kind": "human"}, "timestamp": self.at.isoformat(),
                "message": {"role": "user", "content": "Go on.\n" + (self.typed if text is None else text)}, **changed}
        path = self.config / "projects/test" / (self.session + ".jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(line) + "\n", encoding="utf-8")
        return self


def drive(work, *flags, env=None):
    save_bytes(work / "01-self-evaluate/passed.json", importlib.import_module("next").engine_stamp())
    return run(SCRIPTS / "next.py", "--work", work, *flags, env=env)


def save_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path
