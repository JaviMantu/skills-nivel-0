#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import platform
import subprocess

import effects
import intake
import mandate
from checks_common import Usage, child, consent, parsed, passed, read_json, spec_of, stage, to_sign
from generate import build_skill
from runtime import check_case, digest, encoded, loads, require, result_refs, run_case, verify

ROOT = Path(__file__).resolve().parents[1]
INTAKE = "python3 %s/scripts/intake.py" % ROOT
OWNERS = {1: "code", 2: "model, with the person", 3: "model", 4: "person", 5: "a model that did not write the spec",
          6: "code", 7: "code", 8: "code", 9: "model, with the person", 10: "person"}
ERRORS = (ValueError, OSError, TypeError, KeyError, IndexError, subprocess.SubprocessError)


def check(number, work):
    script = next((ROOT / "scripts").glob("check_%02d_*.py" % number))
    return parsed(subprocess.run([sys.executable, "-I", str(script), "--work", str(work)], capture_output=True, timeout=1800))[1]


def engine_stamp():
    return encoded({"generator_manifest_sha256": digest(encoded(verify(ROOT))), "python": platform.python_version()})


def self_evaluated(work):
    record, engine = stage(work, "01-self-evaluate") / "passed.json", engine_stamp()
    if record.is_file() and record.read_bytes() == engine:
        return {"status": "PASS"}
    result = check(1, work)
    if result["status"] == "PASS":
        put(record, engine)
    return result


def checked(number, work):
    if number == 1:
        return self_evaluated(work)
    if number == 2 and not stage(work, "02-intent").exists() and (stage(work, "03-spec") / "spec.json").is_file():
        return {"status": "SKIPPED", "reason": "a spec came without an intake: step 4 reviews it"}
    result = check(number, work)
    if number == 9 and result["status"] == "NOT_RUN":
        return {"status": "SKIPPED", "reason": result["reason"]}
    return result


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    intake.write_file(path, data, replace=True)


def supersede(path):
    if not path.exists():
        return
    shelf = path.parent / "superseded"
    slot = shelf / ("%02d" % (len(list(shelf.glob("*"))) + 1))
    slot.mkdir(parents=True)
    path.rename(slot / path.name)


def under_mandate(work, name, artifact, content):
    data, reason = mandate.live(work)
    require(data is not None, "a person decides this step: " + str(reason))
    require(not (stage(work, "approvals") / name).exists() or passed(work, name) is not None,
            "a person already signed approvals/%s for other bytes: show them the change" % name)
    put(stage(work, "approvals") / name, encoded(mandate.record_for(data, artifact, content)))


def do_intent(work, allow_code):
    ledger = stage(work, "02-intent") / "ledger"
    if not (ledger / "ledger.json").is_file():
        ledger.mkdir(parents=True, exist_ok=True)
        fresh = loads((ROOT / "assets/intake/ledger.template.json").read_bytes())
        intake.save(ledger, {**fresh, "bank_sha256": intake.bank()[1]}, "init")
        return
    d, led, items = intake.load(ledger)
    require(intake.next_turn(d, led, items)["status"] == "PLAYBACK", "the intake is still open")
    content = intake.playback_bytes(led, items)
    under_mandate(work, mandate.PLAYBACK, "02-intent/playback.md", content)
    put(stage(work, "02-intent") / "playback.md", content)


def do_spec(work, allow_code):
    out = stage(work, "03-spec")
    if not out.exists():
        intake.to_spec(*intake.load(stage(work, "02-intent") / "ledger"), out)


def do_approve(work, allow_code):
    found = effects.of_spec(spec_of(work), stage(work, "03-spec"))
    require(not found, "a person decides this, not a mandate: " + "; ".join(found))
    under_mandate(work, mandate.SPEC, "03-spec/spec.json", (stage(work, "03-spec") / "spec.json").read_bytes())


def do_build(work, allow_code):
    spec = spec_of(work)
    require(allow_code or not any(s["action"] == "code" for s in spec["steps"]),
            "the spec runs code: read each program and its review record, then add --allow-code")
    package = stage(work, "06-build") / spec["name"]
    supersede(package)
    build_skill(stage(work, "03-spec") / "spec.json", package, allow_code, stage(work, "05-test-plan") / "test-plan.json")


def planned_case(case, spec):
    known = {c["name"]: c for c in spec["cases"]}
    if "input" not in case:
        require(case.get("name") in known, "it has no input and the spec has no case with its name")
        return known[case["name"]]
    fields = {k: v for k, v in case.items() if k in ("name", "input", "responses", "expect_status", "assertions", "error_contains")}
    whole = {"responses": [], "assertions": [], **fields}
    check_case(whole, set(), result_refs(spec["steps"]))
    return whole


def tested(package, spec, case, allow):
    name = case.get("name")
    try:
        whole = planned_case(case, spec)
    except ERRORS as exc:
        return {"case": name, "result": "NOT_EXECUTED", "reason": str(exc)}
    try:
        run_case(package, spec, whole, allow)
        return {"case": name, "result": "PASS"}
    except ERRORS as exc:
        return {"case": name, "result": "FAIL", "reason": str(exc)}


def do_ci(work, allow_code):
    spec, plan = spec_of(work), stage(work, "05-test-plan") / "test-plan.json"
    package = stage(work, "06-build") / spec["name"]
    allow = consent(package, child(package, "verify")[1])
    require(allow is not None, "this package is not the one reviewed and built with --allow-code")
    rows = [tested(package, spec, case, allow[1] if allow else None) for case in loads(plan.read_bytes())["cases"]]
    results = {row["result"] for row in rows}
    put(stage(work, "07-ci") / "test-report.json", encoded({
        "package_sha256": digest(encoded(verify(package))), "plan_sha256": digest(plan.read_bytes()), "cases": rows,
        "verdict": "FAIL" if "FAIL" in results else "PASS" if results == {"PASS"} else "NOT_EXECUTED"}))


def do_deliver(work, allow_code):
    name = spec_of(work)["name"]
    out = stage(work, "08-deliver") / (name + ".zip")
    supersede(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    code, result = child(stage(work, "06-build") / name, "package", "--out", out)
    require(code == 0, str(result.get("error", result)))


ACTIONS = {2: do_intent, 3: do_spec, 4: do_approve, 6: do_build, 7: do_ci, 8: do_deliver}


def attempt(number, work, allow_code):
    tries = 2 if number == 2 else 1
    result = {"status": "NOT_TRIED"}
    for _ in range(tries):
        try:
            ACTIONS[number](work, allow_code)
        except ERRORS as exc:
            return {**checked(number, work), "not_done": str(exc)}
        result = checked(number, work)
        if settled(result):
            break
    return result


def settled(result):
    return result["status"] in ("PASS", "REVIEW", "SKIPPED")


def record_to_sign(path, extra):
    return {"write": str(path), "record": {"author": "<the person's own name>", "date": "<date>", **extra}}


def intent_hint(work):
    ledger = stage(work, "02-intent") / "ledger"
    if not (ledger / "ledger.json").is_file():
        return {"next": "again with --do: it opens the ledger"}
    turn = intake.next_turn(*intake.load(ledger))
    command = {"ASK": INTAKE + " answers --ledger %s --from <answers.json>",
               "PLAYBACK": INTAKE + " playback --ledger %s, read it to the person, then confirm --sha256 " + turn.get("playback_sha256", "")}
    return {"next": command[turn["status"]] % ledger if turn["status"] in command else turn["say"], "turn": turn}


def spec_hint(work):
    folder = stage(work, "03-spec")
    if (folder / "spec.json").is_file() and not list(intake.markers(read_json(folder / "spec.json", "step 3 writes it"))):
        return {"next": "fix what `why` says in %s/spec.json or its resources, then again with --do" % folder}
    return {"next": "write the resources, then %s fill --spec %s/spec.json --judgments <file>; fields left: %s/todo.json" % (INTAKE, folder, folder)}


def approve_hint(work):
    spec = stage(work, "03-spec") / "spec.json"
    return {"next": "show the person %s: steps, owners, cases and rubrics; they sign it or send it back" % spec,
            "sign": record_to_sign(stage(work, "approvals") / mandate.SPEC, {"sha256": digest(spec.read_bytes())})}


def plan_hint(work):
    spec = stage(work, "03-spec") / "spec.json"
    return {"next": "write %s from the approved spec, with a case for every step" % (stage(work, "05-test-plan") / "test-plan.json"),
            "shape": {"format": 1, "kind": "test-plan", "spec_sha256": digest(spec.read_bytes()), "cases": [
                {"name": "<case-name>", "steps": [s["id"] for s in spec_of(work)["steps"]], "input": {}, "responses": [],
                 "expect_status": "COMPLETE | WAITING_FOR_JUDGMENT | WAITING_FOR_APPROVAL | ERROR",
                 "assertions": [{"ref": "state.steps.<id>.<field>", "equals": "<literal>"}],
                 "error_contains": "<only with ERROR>"}]}}


def ci_hint(work):
    report = stage(work, "07-ci") / "test-report.json"
    rows = read_json(report, "--do writes it").get("cases", []) if report.is_file() else []
    return {**repair_hint(work), "open_cases": [r for r in rows if isinstance(r, dict) and r.get("result") != "PASS"]}


def feedback_hint(work):
    return {"next": "write the failing case first, fix it from step 3 and record the round in 09-feedback/feedback.json"}


def accept_hint(work):
    shipped = stage(work, "08-deliver") / (spec_of(work)["name"] + ".zip")
    pending = to_sign(work)
    extra = {"sha256": digest(shipped.read_bytes()), **({"to_sign_sha256": digest(encoded(pending))} if pending else {})}
    return {"next": "show the person %s and TO SIGN; they sign once for all of it" % shipped, "TO_SIGN": pending,
            "sign": record_to_sign(stage(work, "approvals") / "10_accept.json", extra)}


def repair_hint(work):
    return {"next": "read `why`, fix the step that owns the failing field, then again with --do"}


HINTS = {2: intent_hint, 3: spec_hint, 4: approve_hint, 5: plan_hint, 7: ci_hint, 9: feedback_hint, 10: accept_hint}


def why(result):
    said = [result.get("not_done") or result.get("error"), result.get("reason"), *result.get("findings", [])]
    return [str(line) for line in said if line] or [result["status"]]


def advance(work, do, allow_code):
    closed, did = {}, []
    for number in range(1, 11):
        result = checked(number, work)
        if not settled(result) and do and number in ACTIONS:
            result = attempt(number, work, allow_code)
            did += [number] if settled(result) else []
        if not settled(result):
            hint = {"next": "again with --do" + (" --allow-code, once the code is reviewed" if number == 6 else "")} \
                if number in (6, 7, 8) and not do else HINTS.get(number, repair_hint)(work)
            return {"status": "PENDING", "step": number, "owner": OWNERS[number], "check": result["status"],
                    "why": why(result), "closed": closed, "did": did, **hint}
        closed["%02d" % number] = result["status"]
    return {"status": "DONE", "closed": closed, "did": did, "next": "none: the person accepted the zip"}


def main():
    parser = argparse.ArgumentParser(description="Runs the step checks in order and prints the first open step, why it is open and what "
                                     "closes it. Exits 0 when all ten are closed, 1 when one is open, 64 usage.")
    parser.add_argument("--work", type=Path, required=True, help="the run's work folder; it may not exist yet")
    parser.add_argument("--do", action="store_true", help="also do the steps that code owns, and pass steps 2 and 4 under a live mandate")
    parser.add_argument("--allow-code", action="store_true", help="you read each program and review record of the spec")
    try:
        args = parser.parse_args()
    except SystemExit as exc:
        return 64 if exc.code else 0
    work = args.work.resolve()
    try:
        require(not work.is_relative_to(ROOT), "the work folder lives outside the generator")
        result = {**advance(work, args.do, args.allow_code), "mandate": mandate.report(work)}
    except (Usage, *ERRORS) as exc:
        sys.stdout.buffer.write(encoded({"status": "ERROR", "error": str(exc)}))
        return 64
    sys.stdout.buffer.write(encoded(result))
    return 0 if result["status"] == "DONE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
