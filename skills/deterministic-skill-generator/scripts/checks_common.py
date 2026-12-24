import sys
sys.dont_write_bytecode = True
import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mandate
from runtime import digest, encoded, loads, manifest, tree

EXIT = {"PASS": 0, "REVIEW": 0, "FAIL": 1, "NOT_RUN": 2, "USAGE": 64}


class Usage(ValueError):

    def __init__(self, message, **extra):
        super().__init__(message)
        self.extra = extra


def stage(work, folder):
    return Path(work) / folder


def need(path, hint):
    if not Path(path).exists():
        raise Usage("missing %s: %s" % (path, hint))
    return Path(path)


def read_json(path, hint):
    try:
        return loads(need(path, hint).read_bytes())
    except ValueError as exc:
        raise Usage("%s is not valid JSON: %s" % (path, exc)) from exc


def parsed(process):
    try:
        return process.returncode, loads(process.stdout)
    except ValueError:
        return process.returncode, {"status": "ERROR", "error": process.stdout.decode("utf-8", "replace")[-400:]}


def tool(script, *args, timeout=900):
    return parsed(subprocess.run([sys.executable, "-I", str(HERE / script), *[str(a) for a in args]],
                                 capture_output=True, timeout=timeout))


def child(package, *args, timeout=900):
    return parsed(subprocess.run([sys.executable, "-I", str(Path(package) / "scripts/run.py"), *[str(a) for a in args]],
                                 capture_output=True, timeout=timeout, cwd=str(Path(package).parent)))


def spec_of(work):
    return read_json(stage(work, "03-spec") / "spec.json", "step 03 writes it")


def built_package(work):
    name = spec_of(work)["name"]
    return need(stage(work, "06-build") / name,
                "run generate.py build <work>/03-spec/spec.json --out <work>/06-build/%s "
                "--test-plan <work>/05-test-plan/test-plan.json" % name)


def approval_findings(approval, artifact):
    findings = ["approval lacks " + field for field in ("author", "date", "sha256")
                if not isinstance(approval.get(field), str) or not approval[field].strip()]
    if approval.get("sha256") != digest(Path(artifact).read_bytes()):
        findings.append("approval sha256 is not the sha256 of the current %s: approve it again" % Path(artifact).name)
    return findings


def consent(package, verified):
    if not any(s["action"] == "code" for s in read_json(Path(package) / "workflow.json", "build writes it")["steps"]):
        return []
    files = tree(package)
    del files["manifest.json"]
    proof = loads(files.pop("build-proof.json", b"{}"))
    if proof.get("compiled_manifest_sha256") != digest(encoded(manifest(files, "compiled-skill"))):
        return None
    return ["--allow-code", verified["package_sha256"]]


def work_ledger(work):
    folder = stage(work, "02-intent") / "ledger"
    if not (folder / "ledger.json").is_file():
        return None
    import intake
    return intake.load(folder)


def passed(work, name):
    path = stage(work, "approvals") / name
    record = read_json(path, "the approval") if path.is_file() else {}
    return record if isinstance(record, dict) and record.get("status") == mandate.PASSED else None


def to_sign(work):
    items = []
    playback, spec = passed(work, mandate.PLAYBACK), passed(work, mandate.SPEC)
    loaded = work_ledger(work) if playback else None
    if playback:
        items.append({"what": "playback", "file": playback.get("artifact"), "sha256": playback.get("sha256")})
        items += [{"what": "assumption", "id": qid, "value": a["value"]}
                  for qid, a in sorted(loaded[1]["answers"].items() if loaded else ()) if a["basis"] == "assumption"]
    if spec:
        items.append({"what": "spec", "file": spec.get("artifact"), "sha256": spec.get("sha256")})
    return items


def verdict(findings, **extra):
    return {"status": "FAIL" if findings else "PASS", "findings": findings, **extra}


def main(step, check):
    parser = argparse.ArgumentParser(description="Check of step %s of deterministic-skill-generator. "
                                     "Exit 0 PASS or REVIEW, 1 FAIL, 2 NOT_RUN, 64 usage." % step)
    parser.add_argument("--work", type=Path, required=True,
                        help="the run's work folder: one subfolder per step (02-intent ... 10-accept) and approvals/")
    args = parser.parse_args()
    try:
        result = check(args.work.resolve())
    except Usage as exc:
        result = {"status": "USAGE", "error": str(exc), **exc.extra}
    result = {"step": step, **result}
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    return EXIT[result["status"]]
