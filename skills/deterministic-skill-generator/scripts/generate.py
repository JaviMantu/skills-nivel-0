#!/usr/bin/env python3
"""Compile a reviewed workflow specification into a self-contained executable skill."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
# Works under `python3 -I`, which drops the script folder from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import copy
import json
import re
import os
import shutil
import subprocess
import tempfile

from runtime import (INSTALL_LIMITS, VERSION, assertion, atomic_write, check_names, digest, encoded, execute,
                     frontmatter_fields, getref, install_check, loads, local_file, manifest, require, run_receipt,
                     safe_name, selftest, step_owner, tree, validate_spec, verify, zip_tree)

JUDGMENT_THRESHOLDS = {"runs": 5, "min_mean": 4, "min_approved": 4, "recheck_when_approved": [3, 4],
                       "recheck_runs": 5, "min_approved_of_10": 8, "suite_min_ratio": 0.9,
                       "critical_min_approved_of_5": 5, "judge_calibration_min": 0.8, "scale": [1, 5]}

ROOT = Path(__file__).resolve().parents[1]
ERRORS = (ValueError, OSError, TypeError, KeyError, IndexError, subprocess.SubprocessError)
VACUOUS_EXIT = 4


class VacuousAssert(ValueError):
    """An assert that still passes once the value it reads is hollowed out checks nothing."""


def short_description(text):
    """Per-skill selection metadata within Codex's 25-64 characters: first sentence, cut at a word."""
    low, high = INSTALL_LIMITS["short_description_chars"]
    first = text.split(". ")[0].strip().rstrip(".")
    if len(first) < low:
        first = text.strip()
    if len(first) <= high:
        return first
    return first[:high - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def child_sections(spec):
    schema = spec["input_schema"]
    required = set(schema.get("required", []))
    inputs = ["- `%s` (%s, %s)" % (name, sub["type"], "required" if name in required else "optional")
              for name, sub in schema.get("properties", {}).items()] or ["- none"]
    outputs = ["- `%s` from step `%s`" % (s["output"], s["id"]) for s in spec["steps"] if "output" in s] or ["- none"]
    checkpoints = ["- `%s`: answers per `response_schema` (fields: %s)" %
                   (s["id"], ", ".join(sorted(s["response_schema"].get("properties", {}))) or s["response_schema"]["type"])
                   for s in spec["steps"] if s["action"] == "checkpoint"]
    checkpoints += ["- `%s`: a person approves the sha256 of `%s`" % (s["id"], s["approve"])
                    for s in spec["steps"] if s["action"] == "approval"]
    names = check_names(spec)
    steps = ["%d. `%s` · Who: %s (%s), after %s. Done when `python3 %s --result <run>` exits 0%s." %
             (n, s["id"], step_owner(s), s["action"], ", ".join(s["needs"]) or "the input", names[s["id"]],
              " and a judge scores it per `evals/judgment.json`" if s["action"] == "checkpoint" else "")
             for n, s in enumerate(spec["steps"], 1)]
    return {"INPUTS": "\n".join(inputs), "OUTPUTS": "\n".join(outputs),
            "CHECKPOINTS": "\n".join(checkpoints) or "- none: fully mechanical", "STEPS": "\n".join(steps)}


def judgment_evals(spec):
    names = check_names(spec)
    return {"format": 1, "kind": "judgment-evals", "skill": spec["name"], "status": "NOT_RUN",
            "thresholds": JUDGMENT_THRESHOLDS,
            "checkpoints": [{"step": s["id"], "check": names[s["id"]], "critical": s["critical"], "rubric": s["rubric"]}
                            for s in spec["steps"] if s["action"] == "checkpoint"],
            "anchors": [], "cases": []}


def compile_skill(spec_file, destination, allow_code=False):
    # The generator's own release is verified just like its generated children.
    verify(ROOT)
    spec_file = Path(spec_file).absolute()
    require(not spec_file.is_symlink(), "Symlink specification")
    source = spec_file.parent
    spec = loads(spec_file.read_bytes())
    validate_spec(spec, source)
    require(allow_code or not any(s["action"] == "code" for s in spec["steps"]),
            "Trusted code requires --allow-code at compilation")
    files = {"workflow.json": encoded(spec),
             "scripts/runtime.py": local_file(ROOT, "scripts/runtime.py").read_bytes()}
    for resource in spec["resources"]:
        files[resource] = local_file(source, resource).read_bytes()
    for source_name, target_name in (("run.py", "scripts/run.py"), ("run.sh", "scripts/run.sh"),
                                      ("run.mjs", "scripts/run.mjs"), ("protocol.ts", "agents/protocol.ts")):
        files[target_name] = local_file(ROOT, "assets/child/" + source_name).read_bytes()
    templates = {"SKILL.md.tpl": "SKILL.md", "contract.md.tpl": "references/workflow-contract.md",
                 "operator.md.tpl": "agents/operator.md", "openai.yaml.tpl": "agents/openai.yaml"}
    values = {"NAME": spec["name"], "DESCRIPTION_JSON": encoded(spec["description"]).decode().strip(),
              "SHORT_JSON": encoded(short_description(spec["description"])).decode().strip(),
              "PURPOSE": spec["purpose"], "VERSION": spec["version"], **child_sections(spec)}
    for source_name, target in templates.items():
        require(target not in files, "Resource collides with compiler target: " + target)
        text = local_file(ROOT, "assets/child/" + source_name).read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace("@@" + key + "@@", value)
        require("@@" not in text, "Unresolved compiler template token")
        files[target] = text.encode("utf-8")
    wrapper = local_file(ROOT, "assets/child/check_step.py.tpl").read_text(encoding="utf-8")
    for sid, target in check_names(spec).items():
        require(target not in files, "Resource collides with compiler target: " + target)
        files[target] = wrapper.replace("@@STEP@@", sid).encode("utf-8")
    if spec["format"] == 3 and any(s["action"] == "checkpoint" for s in spec["steps"]):
        files["evals/judgment.json"] = encoded(judgment_evals(spec))
    # A runnable invocation and the activation evals travel with every child.
    files["examples/input.json"] = encoded(next(c["input"] for c in spec["cases"] if c["expect_status"] == "COMPLETE"))
    files["evals/cases.json"] = encoded(spec["cases"])
    files["evals/trigger-evals.json"] = encoded(
        [{"query": q, "should_trigger": True} for q in spec["activation"]["should_trigger"]] +
        [{"query": q, "should_trigger": False} for q in spec["activation"]["should_not_trigger"]])
    files["manifest.json"] = encoded(manifest(files, "compiled-skill"))
    install_check(files, spec["name"])
    atomic_write(destination, files, protected=(ROOT, source))
    return {"status": "COMPILED", "name": spec["name"], "version": spec["version"],
            "engine": VERSION, "file_count": len(files), "trusted_code": any(s["action"] == "code" for s in spec["steps"])}


def package_sha256(package):
    return digest(encoded(verify(package)))


def hollow(value):
    """Same type, opposite emptiness: the mutant a real check on this value must reject."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return 0 if value else 1
    for kind, filled in ((str, "dsg-mutant"), (list, ["dsg-mutant"]), (dict, {"dsg-mutant": True})):
        if isinstance(value, kind):
            return kind() if value else filled
    return "dsg-mutant"


def example_run(package, spec, allow_code=None):
    """The output example: the first COMPLETE case run with its fixture answers; None if it does not complete."""
    case = next(c for c in spec["cases"] if c["expect_status"] == "COMPLETE")
    decisions, responses = {}, list(case["responses"])
    try:
        while True:
            state, files, request = execute(package, case["input"], decisions, allow_code)
            if not request or not responses:
                break
            decisions[request["checkpoint"]] = {"request_sha256": request["request_sha256"],
                "response": responses.pop(0), "author": {"kind": "synthetic-test", "name": case["name"]}}
    except ERRORS:
        return None, None, case
    return (state, files, case) if state["status"] == "COMPLETE" else (None, None, case)


def red_proof(package, spec, allow_code=None):
    """Each assert must fail on a copy of the output example whose value it reads is hollowed."""
    asserts = [s for s in spec["steps"] if s["action"] == "assert"]
    if not asserts:
        return []
    state, _, case = example_run(package, spec, allow_code)
    if state is None:
        # The behavioral selftest runs this same case next and names the failure.
        return [{"step": s["id"], "result": "NOT_EXECUTED"} for s in asserts]
    proof = []
    for step in asserts:
        mutant = {"input": copy.deepcopy(case["input"]), "steps": copy.deepcopy(state["steps"])}
        *parent, leaf = step["left"].split(".")
        holder = getref(mutant, ".".join(parent)) if parent else mutant
        key = int(leaf) if isinstance(holder, list) else leaf
        holder[key] = hollow(holder[key])
        try:
            survived = assertion(getref(mutant, step["left"]), step["op"], step.get("right"))
        except (ValueError, TypeError) as exc:
            raise VacuousAssert("vacuous-assert: step %s errors instead of failing when %s is hollowed (%s); "
                                "an error is not a failed check" % (step["id"], step["left"], exc)) from exc
        if survived:
            raise VacuousAssert("vacuous-assert: step %s still passes when %s is hollowed in the output example; "
                                "it checks nothing" % (step["id"], step["left"]))
        proof.append({"step": step["id"], "mutant": "hollow:" + step["left"], "result": "KILLED"})
    return proof


def read_test_plan(plan_file, spec_file):
    if plan_file is None:
        return None
    raw = Path(plan_file).read_bytes()
    plan = loads(raw)
    require(isinstance(plan, dict) and plan.get("kind") == "test-plan" and plan.get("format") == 1,
            "Test plan must be a format 1 test-plan.json from the test generator")
    spec_sha256 = digest(Path(spec_file).read_bytes())
    require(plan.get("spec_sha256") == spec_sha256,
            "Test plan was designed for another spec: its spec_sha256 differs from this spec.json; redesign the tests first")
    return {"sha256": digest(raw), "spec_sha256": spec_sha256}


def build_skill(spec_file, destination, allow_code=False, test_plan=None):
    """Orchestrate the mechanical promotion gates before writing the final package."""
    plan = read_test_plan(test_plan, spec_file)
    name = loads(Path(spec_file).read_bytes()).get("name")
    # Hosts load a skill by folder; a folder that differs from `name` breaks selection.
    require(Path(destination).name == name, "Destination folder must equal spec name: %s" % name)
    with tempfile.TemporaryDirectory(prefix="dsg-build-") as temporary:
        working = Path(temporary).resolve()
        first, second = working / "first" / name, working / "second" / name
        info = compile_skill(spec_file, first, allow_code)
        compile_skill(spec_file, second, allow_code)
        files = tree(first)
        require(files == tree(second), "Non-deterministic compilation")
        # Before the selftest: a vacuous assert is named for what it is, not as a coverage gap.
        asserts_proof = red_proof(first, loads(files["workflow.json"]), package_sha256(first) if allow_code else None)
        outcomes = []
        environment = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
        def test_copy(package):
            # Run exactly as an operator would: isolated interpreter, foreign cwd, hash-bound opt-in.
            command = [sys.executable, "-I", str(package / "scripts/run.py"), "selftest"]
            if allow_code:
                command += ["--allow-code", package_sha256(package)]
            process = subprocess.run(command, cwd=working, capture_output=True, env=environment,
                                     timeout=600)
            require(process.returncode == 0, "Build selftest failed: " + process.stdout.decode("utf-8", errors="replace"))
            require(tree(package) == files, "Package mutated during build selftest")
            return loads(process.stdout)
        for package in (first, second):
            outcomes.append(test_copy(package))
        require(encoded(outcomes[0]) == encoded(outcomes[1]), "Non-deterministic selftest results")
        require(outcomes[0].get("status") == "PASS" and outcomes[0].get("count", 0) > 0,
                "Missing behavioral verification")
        files["build-proof.json"] = encoded({"format": 2, "status": "BUILT_VERIFIED",
            "generator_manifest_sha256": digest((ROOT / "manifest.json").read_bytes()),
            "compiled_manifest_sha256": digest(files["manifest.json"]),
            "compilation_all_bytes_identical": True, "tests_run_outside_source_cwd": True,
            "tests_run_isolated_interpreter": True, "deterministic_zip": True,
            "final_package_selftest": "PASS_BEFORE_COMMIT", "final_copies_replay_identical": True,
            "behavioral_selftest": outcomes[0], "assert_red_proof": asserts_proof, "test_plan": plan,
            "installability": install_check(files, name),
            "human_approval": None})
        files.pop("manifest.json")
        files["manifest.json"] = encoded(manifest(files, "compiled-skill"))
        final_a, final_b = working / "final-a" / name, working / "final-b" / name
        atomic_write(final_a, files)
        atomic_write(final_b, files)
        # The proof changes package bindings: test two copies of the actual final bytes too.
        require(encoded(test_copy(final_a)) == encoded(test_copy(final_b)),
                "Non-deterministic final package outputs")
        require(zip_tree(final_a, working / "a.zip", name)["sha256"] ==
                zip_tree(final_b, working / "b.zip", name)["sha256"], "Non-deterministic zip")
        atomic_write(destination, files, protected=(ROOT, Path(spec_file).absolute().parent))
        verify(destination)
        return {**info, "status": "BUILT_VERIFIED", "file_count": len(files),
                "behavioral_cases": outcomes[0]["count"], "package_sha256": package_sha256(Path(destination)),
                "human_approval": None,
                "next": "propose-verifier: python3 scripts/generate.py propose-verifier %s --out <dir>" % destination}


def output_type(step):
    if step["action"] == "render":
        return step["format"]
    if step["action"] == "copy":
        return {".md": "markdown", ".html": "html", ".txt": "text", ".css": "text", ".js": "text",
                ".json": "json"}.get(Path(step["output"]).suffix, "bytes")
    return "json"


def propose_verifier(package, out):
    """A built skill names what its verifier must check, and an intake for `verify-<name>` starts from it."""
    from intake import bank, save, write_file
    package = Path(package).absolute()
    meta = verify(package)
    require(meta["kind"] == "compiled-skill" and "build-proof.json" in meta["files"],
            "propose-verifier needs a package made by build (build-proof.json)")
    spec = loads(local_file(package, "workflow.json").read_bytes())
    proof = loads(local_file(package, "build-proof.json").read_bytes())
    require(proof.get("status") == "BUILT_VERIFIED", "Package is not BUILT_VERIFIED")
    name = "verify-" + spec["name"]
    safe_name(name)
    sha = digest(encoded(meta))
    code = any(s["action"] == "code" for s in spec["steps"])
    proposal = {"format": 1, "kind": "verifier-proposal", "engine": VERSION,
        "subject": {"name": spec["name"], "version": spec["version"], "package_sha256": sha},
        "verifier": {"name": name, "reads": ["run-receipt.json", "the files it lists"]},
        "outputs": [{"path": s["output"], "step": s["id"], "action": s["action"], "type": output_type(s)}
                    for s in spec["steps"] if "output" in s],
        "gates": [{"id": "verify", "command": "python3 scripts/run.py verify",
                   "expect": "status PASS and package_sha256 " + sha},
                  {"id": "selftest", "command": "python3 scripts/run.py selftest" +
                   (" --allow-code " + sha if code else ""), "expect": "status PASS and coverage.gaps []"},
                  {"id": "receipt", "file": "run-receipt.json",
                   "expect": "format 1, package_sha256 matches, every output sha256 matches its file, verdict PASS"}],
        "assertions": [{"step": s["id"], "left": s["left"], "op": s["op"], **({"right": s["right"]} if "right" in s else {})}
                       for s in spec["steps"] if s["action"] == "assert"],
        "assert_red_proof": proof.get("assert_red_proof", []),
        "examples": spec["cases"], "human_approval": None}
    out = Path(out).absolute()
    require(not out.resolve().is_relative_to(package.resolve()), "Output inside the subject package")
    ledger = out / ("intake-" + name)
    require(not (ledger / "ledger.json").exists(), "Ledger exists; resume it or choose a new folder")
    data = encoded(proposal)
    # Both destinations are checked before either is written: a refusal leaves nothing behind.
    require(not (out / "verifier-proposal.json").exists() or (out / "verifier-proposal.json").read_bytes() == data,
            "Destination conflict: verifier-proposal.json; preserve it and choose a new --out")
    (ledger / "evidence").mkdir(parents=True, exist_ok=True)
    write_file(out / "verifier-proposal.json", data)
    # Every prefilled answer cites the proposal it came from; the person still confirms them at playback.
    write_file(ledger / "evidence/verifier-proposal.json", data)
    led = loads(local_file(ROOT, "assets/intake/ledger.template.json").read_bytes())
    led["bank_sha256"] = bank()[1]
    answers = {"purpose": "Checks one run of %s from its run-receipt.json: the package hash is %s, every listed output "
                          "file has the recorded sha256, and every assertion is PASS; returns PASS or the first mismatch."
                          % (spec["name"], sha),
               "skill_name": name,
               "triggers": ["Verify the last run of %s" % spec["name"], "Check the run-receipt.json of %s" % spec["name"],
                            "Did %s pass its assertions?" % spec["name"]],
               "near_misses": ["Run %s on a new input" % spec["name"], "Rebuild %s from its spec" % spec["name"],
                               "Edit the spec of %s" % spec["name"]],
               "mechanics": ["Compare package_sha256 in the receipt with " + sha,
                             "Recompute the sha256 of every output the receipt lists and compare",
                             "Require verdict PASS and every assertion result PASS"],
               "judgments": [], "simplest_level": "mechanics-only"}
    led["answers"] = {k: {"state": "answered", "basis": "document", "value": v} for k, v in answers.items()}
    led["evidence"] = {k: [{"file": "evidence/verifier-proposal.json", "sha256": digest(data),
                            "note": "verifier-proposal.json written by propose-verifier"}] for k in answers}
    state, files, _ = (None, None, None) if code else example_run(package, spec)
    if state is not None:
        # A real receipt of the example run: the verifier's input shape, from bytes, not from memory.
        receipt = run_receipt(spec, state["binding"], "COMPLETE", files, state["trace"])
        data = encoded({"receipt": receipt})
        write_file(ledger / "evidence/input_example-1.json", data)
        led["answers"]["input_example"] = {"state": "answered", "basis": "document", "value": {"receipt": receipt}}
        led["evidence"]["input_example"] = [{"file": "evidence/input_example-1.json", "sha256": digest(data),
                                             "note": "run-receipt.json of the example run, from propose-verifier"}]
    save(ledger, led, "propose-verifier", subject=spec["name"])
    return {"status": "PROPOSED", "verifier": name, "proposal": str(out / "verifier-proposal.json"),
            "proposal_sha256": digest(encoded(proposal)), "intake": str(ledger),
            "prefilled": sorted(led["answers"]), "human_approval": None,
            "next": "python3 scripts/intake.py next --ledger %s" % ledger}


def check_spec(spec_file):
    """Static lint for authoring loops: located errors, no build, no code execution."""
    spec_file = Path(spec_file).absolute()
    spec = loads(spec_file.read_bytes())
    ordered = validate_spec(spec, spec_file.parent)
    return {"status": "PASS", "name": spec["name"], "order": [s["id"] for s in ordered],
            "cases": len(spec["cases"]), "next": "build runs the coverage gates; check alone is not READY"}


def mutate(spec, ops):
    for op in ops:
        if "drop_case" in op:
            spec["cases"] = [c for c in spec["cases"] if c["name"] != op["drop_case"]]
        elif "drop_status" in op:
            spec["cases"] = [c for c in spec["cases"] if c["expect_status"] != op["drop_status"]]
        else:
            target = spec
            for part in op["path"][:-1]:
                target = target[part]
            if op.get("delete"):
                del target[op["path"][-1]]
            else:
                target[op["path"][-1]] = op["value"]
    return spec


def install_fixture(fixture):
    """A valid minimal package, then one defect from the fixture: data in, files map out."""
    folder = fixture.get("folder", "demo-install")
    description = fixture.get("description", "Builds a weekly operations report from a JSON export. Use when the weekly report is due.")
    body = "".join("line %d\n" % i for i in range(fixture.get("body_lines", 3)))
    skill = "%s---\nname: %s\ndescription: %s\n---\n\n# Demo\n\n%s" % (
        fixture.get("prefix", ""), fixture.get("name_field", folder), encoded(description).decode().strip(), body)
    yaml = 'interface:\n  display_name: "%s"\n  short_description: %s\n  default_prompt: %s\n' % (
        folder, encoded(fixture.get("short", "Builds a weekly operations report")).decode().strip(),
        encoded(fixture.get("prompt", "Use $%s to build the weekly report." % folder)).decode().strip())
    files = {"SKILL.md": skill.encode(), "agents/openai.yaml": yaml.encode(), "scripts/run.py": b"print(1)\n"}
    files.update({path: text.encode() for path, text in fixture.get("add", {}).items()})
    files.update({path: b"\0" * size for path, size in fixture.get("add_bytes", {}).items()})
    files.update({"assets/f%03d.txt" % i: b"x" for i in range(fixture.get("many_files", 0))})
    return files, folder


def self_evaluate_install():
    """Packages must install on the first try: a clean one passes, each known host rejection fails here."""
    clean = install_check(*install_fixture({}))
    require(not clean["warnings"], "Clean install fixture raised warnings: " + json.dumps(clean["warnings"]))
    own = install_check(tree(ROOT), "deterministic-skill-generator")
    negatives = []
    for fixture in loads(local_file(ROOT, "tests/install-fixtures.json").read_bytes()):
        try:
            install_check(*install_fixture(fixture))
            error = None
        except ERRORS as exc:
            error = str(exc)
        require(error is not None and fixture["error_contains"] in error,
                "Known-bad install was not rejected as expected: %s -> %s" % (fixture["name"], error))
        negatives.append({"fixture": "install:" + fixture["name"], "status": "REJECTED_AS_EXPECTED"})
    # Every YAML form real skills use for description must read as YAML reads it, then install.
    forms = []
    for fixture in loads(local_file(ROOT, "tests/frontmatter-fixtures.json").read_bytes()):
        files, folder = install_fixture({})
        text = "---\nname: %s\n%s---\n\n# Demo\n" % (folder, fixture["frontmatter"])
        files["SKILL.md"] = text.encode()
        read = frontmatter_fields(text).get("description")
        require(read == fixture["description"],
                "Frontmatter form misread: %s -> %s" % (fixture["name"], json.dumps(read)))
        install_check(files, folder)
        forms.append(fixture["name"])
    # Warnings name what a host may rewrite or refuse without blocking the package.
    warned = []
    for name, fixture, expected in (
            ("description-over-200", {"description": "Builds a weekly report. " * 10}, "description over 200"),
            ("docx-inside", {"add": {"assets/template.docx": "PK\x03\x04"}}, "zip-format file"),
            ("flow-list", {}, "frontmatter flow list (allowed-tools, tags)")):
        files, folder = install_fixture(fixture)
        if name == "flow-list":
            files["SKILL.md"] = files["SKILL.md"].replace(
                b"\n---\n", b'\nallowed-tools: ["Read", "Write"]\nmetadata:\n  tags: [a, b]\n---\n', 1)
        warnings = install_check(files, folder)["warnings"]
        require(any(expected in w for w in warnings), "Install warning missing: %s -> %s" % (name, json.dumps(warnings)))
        warned.append(name)
    return {"clean": clean["status"], "generator": own["status"], "generator_warnings": own["warnings"],
            "frontmatter_forms": forms, "warnings_raised": warned}, negatives


def read_copy(path):
    """Files of a skill folder or of the one root folder of a .zip/.skill archive."""
    import zipfile
    # Read-only: a skill installed as a link to its source is read at its target; links inside still fail.
    path = Path(path).resolve()
    if path.is_dir():
        return tree(path)
    with zipfile.ZipFile(path) as archive:
        names = [i.filename for i in archive.infolist() if not i.is_dir()]
        roots = sorted({n.split("/", 1)[0] for n in names if "/" in n})
        require(len(roots) == 1 and all("/" in n for n in names), "Archive must hold one root folder and nothing beside it: " + str(path))
        return {n.split("/", 1)[1]: archive.read(n) for n in names if n.startswith(roots[0] + "/")}


def copy_version(files):
    """Declared version: frontmatter `version`, else the `· X.Y.Z` title hosts keep, else the engine seal."""
    text = files.get("SKILL.md", b"").decode("utf-8", errors="replace")
    try:
        version = frontmatter_fields(text).get("version", "").strip("'\"")
    except ValueError:
        version = ""
    title = re.search(r"^# .*· *v?(\d+\.\d+\.\d+)", text, re.M)
    if not version and title:
        version = title.group(1)
    if not version and "manifest.json" in files:
        try:
            version = loads(files["manifest.json"]).get("engine", "")
        except ValueError:
            pass
    return version or None


def compare(files, reference):
    if reference is None:
        return None
    changed = sorted(n for n in set(files) & set(reference) if files[n] != reference[n])
    drift = {"added": sorted(set(files) - set(reference)), "missing": sorted(set(reference) - set(files)), "changed": changed}
    return "IDENTICAL" if not any(drift.values()) else {k: v[:10] for k, v in drift.items() if v}


def cowork_sync(home):
    """Last Cowork skills sync from the desktop log; unobserved stays NOT_OBSERVED."""
    log = home / "Library/Logs/Claude/main.log"
    if not log.is_file():
        return {"status": "NOT_OBSERVED", "log": str(log)}
    with log.open("rb") as handle:
        handle.seek(max(0, log.stat().st_size - 4 * 2 ** 20))
        lines = handle.read().decode("utf-8", errors="replace").splitlines()
    delta = [l for l in lines if "[SkillsPlugin] Delta" in l]
    done = [l for l in lines if "[SkillsPlugin] Sync complete" in l]
    if not done:
        return {"status": "NOT_OBSERVED", "log": str(log)}
    return {"status": "OBSERVED", "last_delta": delta[-1].strip() if delta else None, "last_sync": done[-1].strip(),
            "note": "an upload counts only after a later Sync complete; compare hashes, do not assume"}


def installed(name, reference=None, home=None, also=()):
    """Every copy of a skill on this machine, its version, and whether it matches a reference byte for byte."""
    import zipfile
    safe_name(name)
    home = Path(home) if home else Path.home()
    ref = read_copy(reference) if reference else None
    active = set()
    registry = home / ".claude/plugins/installed_plugins.json"
    if registry.is_file():
        try:
            for entries in loads(registry.read_bytes()).get("plugins", {}).values():
                active.update(str(Path(e["installPath"]).resolve()) for e in entries if "installPath" in e)
        except (ValueError, AttributeError, TypeError, KeyError):
            pass
    cowork = home / "Library/Application Support/Claude/local-agent-mode-sessions/skills-plugin"
    places = [("personal", home / ".claude/skills" / name)]
    for path in sorted((home / ".claude/plugins/cache").glob("*/*/*/skills/" + name)):
        plugin_root = str(path.parents[1].resolve())
        places.append(("plugin-cache" if plugin_root in active else "plugin-cache-inactive", path))
    places += [("cowork", p) for p in sorted(cowork.glob("*/*/skills/" + name))]
    # `<name>`, `<name>-3.2.0.skill`, `<name>-3.0.1-before-x.zip`; never another skill that starts with this name.
    versioned = re.compile(re.escape(name) + r"(?:[-_]v?\d+\.\d[A-Za-z0-9._+-]*?)?(?:\.zip|\.skill)?")
    places += [("download", p) for p in sorted((home / "Downloads").glob(name + "*"))
               if versioned.fullmatch(p.name) and (p.is_dir() or p.suffix in (".zip", ".skill"))]
    places += [("extra", Path(p)) for p in also]
    copies = []
    for kind, path in places:
        if not path.exists():
            continue
        try:
            files = read_copy(path)
            row = {"kind": kind, "path": str(path), "version": copy_version(files), "files": len(files),
                   "sha256": digest(encoded({n: digest(b) for n, b in sorted(files.items())}))}
            if path.is_symlink():
                row["link_to"] = str(path.resolve())
            if ref is not None:
                row["match"] = compare(files, ref)
        except ERRORS + (zipfile.BadZipFile,) as exc:
            row = {"kind": kind, "path": str(path), "error": str(exc), "match": "NOT_EXECUTED"}
        copies.append(row)
    # Downloads and inactive caches are history, not installs: they never make the result drift.
    live = [c for c in copies if c["kind"] in ("personal", "plugin-cache", "cowork", "extra")]
    if ref is None:
        status = "INVENTORY"
    else:
        matches = [c.get("match") for c in live]
        status = ("NOT_INSTALLED" if not live else "ALL_IDENTICAL" if all(m == "IDENTICAL" for m in matches)
                  else "DRIFT" if any(m not in ("IDENTICAL", "NOT_EXECUTED") for m in matches) else "INCOMPLETE")
    result = {"status": status, "name": name, "copies": copies, "cowork_sync": cowork_sync(home)}
    if ref is not None:
        result["reference"] = {"path": str(reference), "version": copy_version(ref), "files": len(ref),
                               "sha256": digest(encoded({n: digest(b) for n, b in sorted(ref.items())}))}
    return result


def siblings(first, second, shared=("scripts/", "references/")):
    """Drift between two skills that share an engine: the shared folders must match byte for byte."""
    a, b = ({n: d for n, d in read_copy(p).items() if n.startswith(tuple(shared))} for p in (first, second))
    drift = compare(a, b)
    return {"status": "IN_SYNC" if drift == "IDENTICAL" else "DRIFT", "shared": list(shared),
            "identical": len([n for n in set(a) & set(b) if a[n] == b[n]]),
            "drift": None if drift == "IDENTICAL" else {"only_in_first": drift.get("added", []),
                                                        "only_in_second": drift.get("missing", []),
                                                        "different": drift.get("changed", [])}}


def self_evaluate_copies(working):
    """`installed` and `siblings` on a synthetic home: stale copies, inactive caches and drift are named."""
    home = working / "home"
    name = "demo-install"
    files, _ = install_fixture({})
    def place(path, content):
        for n, b in content.items():
            (path / n).parent.mkdir(parents=True, exist_ok=True)
            (path / n).write_bytes(b)
    reference = working / "reference" / name
    place(reference, files)
    (home / ".claude/skills").mkdir(parents=True)
    (home / ".claude/skills" / name).symlink_to(reference, target_is_directory=True)
    cache = home / ".claude/plugins/cache/market/plugin"
    place(cache / "1.0.0/skills" / name, {**files, "scripts/run.py": b"print(0)\n"})
    place(cache / "1.1.0/skills" / name, files)
    (home / ".claude/plugins/installed_plugins.json").write_bytes(
        encoded({"plugins": {"plugin@market": [{"installPath": str(cache / "1.1.0")}]}}))
    place(home / "Library/Application Support/Claude/local-agent-mode-sessions/skills-plugin/a/b/skills" / name,
          {**files, "SKILL.md": files["SKILL.md"].replace(b"# Demo", b"# Demo \xc2\xb7 0.9.0")})
    log = home / "Library/Logs/Claude/main.log"
    log.parent.mkdir(parents=True)
    log.write_bytes(b"2026-10-24 15:51:57 [info] [SkillsPlugin] Delta: 2 to download, 0 to remove\n"
                    b"2026-10-24 15:51:58 [info] [SkillsPlugin] Sync complete: 2 downloaded, 0 failed\n")
    (home / "Downloads").mkdir()
    (home / "Downloads" / (name + "-extra.zip")).write_bytes(b"not this skill")
    (home / "Downloads" / (name + "-0.9.0.zip")).write_bytes(b"not a zip")
    report = installed(name, reference, home)
    kinds = {c["kind"]: c for c in report["copies"]}
    require(report["status"] == "DRIFT" and kinds["cowork"]["match"] == {"changed": ["SKILL.md"]}
            and kinds["cowork"]["version"] == "0.9.0" and kinds["personal"]["match"] == "IDENTICAL"
            and kinds["personal"].get("link_to") == str(reference.resolve())
            and kinds["plugin-cache"]["match"] == "IDENTICAL" and "plugin-cache-inactive" in kinds
            and kinds["download"]["match"] == "NOT_EXECUTED" and len(report["copies"]) == 5
            and report["cowork_sync"]["status"] == "OBSERVED", "installed misreported copies: " + json.dumps(report))
    variant = working / "variant" / name
    place(variant, {**files, "SKILL.md": b"---\nname: other\n---\n"})
    require(siblings(reference, variant)["status"] == "IN_SYNC", "siblings flagged a SKILL.md-only difference")
    place(variant, {"scripts/run.py": b"print(2)\n", "references/brand.md": b"x"})
    drift = siblings(reference, variant)
    require(drift["drift"] == {"only_in_first": [], "only_in_second": ["references/brand.md"], "different": ["scripts/run.py"]},
            "siblings misreported drift: " + json.dumps(drift))
    return {"installed": report["status"], "copies": len(report["copies"]), "siblings": drift["status"]}


def install_check_path(path):
    """Check any skill folder or .zip/.skill archive; archive-shape and package rules land in one report."""
    import zipfile
    path = Path(path)
    if path.is_dir():
        return install_check(tree(path), path.name)
    require(path.suffix in (".zip", ".skill") and path.is_file(), "install-check needs a folder, .zip or .skill")
    errors = []
    if path.stat().st_size > INSTALL_LIMITS["max_zip_bytes"]:
        errors.append("zip over 50 MB")
    with zipfile.ZipFile(path) as archive:
        names = [i.filename for i in archive.infolist() if not i.is_dir()]
        tops = sorted({n.split("/", 1)[0] for n in names})
        if len(tops) != 1 or not all("/" in n for n in names):
            errors.append("the archive must hold exactly one top-level folder: " + json.dumps(tops[:5]))
        for info in archive.infolist():
            mode = (info.external_attr >> 16) & 0o777
            if not info.is_dir() and mode and mode & 0o444 != 0o444:
                errors.append("archive member not world-readable (use 644/755): " + info.filename)
        # Judge the folder that holds SKILL.md; other roots were already reported above.
        roots = [n.split("/", 1)[0] for n in names if n.count("/") == 1 and n.endswith("/SKILL.md")]
        folder = roots[0] if roots else (tops[0] if tops else "empty-archive")
        files = {n.split("/", 1)[1]: archive.read(n) for n in names if n.startswith(folder + "/")}
    try:
        result = install_check(files, folder)
    except ValueError as exc:
        message = re.sub(r"^Install: \d+ problem\(s\): ", "", str(exc))
        errors += message.split("; ")
        result = None
    require(not errors, "Install: %d problem(s): %s" % (len(errors), "; ".join(errors[:30])))
    return result


def self_evaluate_verification(package, working):
    """Each build carries its red-proof, each run its receipt, and each skill proposes its verifier."""
    from intake import assess, load
    red = loads((package / "build-proof.json").read_bytes())["assert_red_proof"]
    spec = loads((package / "workflow.json").read_bytes())
    asserts = [s for s in spec["steps"] if s["action"] == "assert"]
    require(asserts and red == [{"step": s["id"], "mutant": "hollow:" + s["left"], "result": "KILLED"} for s in asserts],
            "Build proof lacks the assert red-proof: " + json.dumps(red))
    environment = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    receipts = {}
    for label, payload, code in (("paused", local_file(package, "examples/input.json").read_bytes(), 3),
                                 ("rejected", b"{}", 1)):
        source = working / "receipt" / (label + ".json")
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(payload)
        process = subprocess.run([sys.executable, "-I", str(package / "scripts/run.py"), "run", "--input", str(source),
                                  "--out", str(working / "receipt" / label)], cwd=working, capture_output=True,
                                 env=environment, timeout=600)
        require(process.returncode == code, "Child run exit %d, expected %d: %s" % (process.returncode, code, label))
        receipts[label] = loads((working / "receipt" / label / "run-receipt.json").read_bytes())
        verify(working / "receipt" / label)
    require(receipts["paused"]["verdict"] == "NOT_EXECUTED" and receipts["rejected"]["verdict"] == "FAIL"
            and all([(c["step"], c["result"]) for c in r["assertions"]] == [(s["id"], "NOT_EXECUTED") for s in asserts]
                    for r in receipts.values())
            and receipts["rejected"]["error"].startswith("input"), "Run receipts misreport: " + json.dumps(receipts))
    proposed = propose_verifier(package, working / "verifier")
    d, led, items = load(Path(proposed["intake"]))
    gaps = assess(d, led, items)["blocking_before_playback"]
    proposal = loads(Path(proposed["proposal"]).read_bytes())
    # What the build knows is prefilled and sourced; the three minds, oracles and authority stay the person's.
    require(proposed["verifier"] == "verify-" + spec["name"] and "input_example" in proposed["prefilled"]
            and not [g for g in gaps if g.startswith(("evidence", "Evidence", "contradiction"))]
            and "missing answer: user_mind" in gaps and "missing answer: authority" in gaps
            and [o["type"] for o in proposal["outputs"]] == ["markdown", "html", "text", "text"]
            and proposal["assert_red_proof"] == red, "Verifier proposal incomplete: " + json.dumps(gaps))
    try:
        propose_verifier(package, working / "verifier")
        error = None
    except ERRORS as exc:
        error = str(exc)
    require(error is not None and "Ledger exists" in error, "propose-verifier overwrote an intake")
    return {"red_proof": len(red), "receipts": sorted(receipts), "proposal": proposed["status"],
            "intake_prefilled": len(proposed["prefilled"])}


def run_child(package, *args):
    process = subprocess.run([sys.executable, "-I", *[str(a) for a in args]], cwd=package.parent,
                             capture_output=True, timeout=300)
    return process.returncode, loads(process.stdout) if process.stdout else {}


def self_evaluate_steps(example, package, working):
    spec = loads((package / "workflow.json").read_bytes())
    names = check_names(spec)
    require(all((package / n).is_file() for n in names.values()), "Child lacks a check script per step")
    judgment = loads((package / "evals/judgment.json").read_bytes())
    require(judgment["thresholds"] == JUDGMENT_THRESHOLDS and
            {c["step"] for c in judgment["checkpoints"]} == {s["id"] for s in spec["steps"] if s["action"] == "checkpoint"},
            "evals/judgment.json does not carry every checkpoint and the contract thresholds")
    case = next(c for c in spec["cases"] if c["name"] == "two-judgments-ready")
    base = working / "steps"
    base.mkdir()
    (base / "input.json").write_bytes(encoded(case["input"]))
    decisions = {}
    for n, response in enumerate(case["responses"]):
        code, state = run_child(package, package / "scripts/run.py", "run", "--input", base / "input.json",
                                *(["--decisions", base / "decisions.json"] if decisions else []), "--out", base / ("r%d" % n))
        require(code == 3, "Child did not pause before answer %d: %s" % (n, state))
        request = loads((base / ("r%d" % n) / "request.json").read_bytes())
        decisions[request["checkpoint"]] = {"request_sha256": request["request_sha256"], "response": response,
                                            "author": {"kind": "synthetic-test", "name": "selftest"}}
        (base / "decisions.json").write_bytes(encoded(decisions))
    by_model = {**decisions, "approve": {**decisions["approve"], "author": {"kind": "model", "name": "selftest"}}}
    (base / "by-model.json").write_bytes(encoded(by_model))
    code, state = run_child(package, package / "scripts/run.py", "run", "--input", base / "input.json",
                            "--decisions", base / "by-model.json", "--out", base / "by-model")
    require(code == 1 and "Approval needs a person: approve" in state.get("error", ""),
            "A model's approval was accepted: %s" % state)
    done = base / "done"
    code, state = run_child(package, package / "scripts/run.py", "run", "--input", base / "input.json",
                            "--decisions", base / "decisions.json", "--out", done)
    require(code == 0 and state["status"] == "COMPLETE", "Child did not complete with every answer: %s" % state)
    expected = {}
    for step in spec["steps"]:
        code, result = run_child(package, package / names[step["id"]], "--result", done, "--input", base / "input.json")
        want = "REVIEW" if step["action"] == "checkpoint" else "PASS"
        require(code == 0 and result.get("status") == want, "Step check %s: %s" % (names[step["id"]], result))
        expected[step["id"]] = want
    paused = base / "r2"
    code, result = run_child(package, package / names["html"], "--result", paused)
    require(code == 2 and result.get("status") == "NOT_RUN", "A step that did not run must be NOT_RUN: %s" % result)
    code, result = run_child(package, package / names["markdown"], "--result", base)
    require(code == 64, "A folder that is not a run must be a usage error: %s" % result)
    brief = done / "artifacts/brief.md"
    brief.write_bytes(brief.read_bytes() + b"edited after approval\n")
    caught = []
    for sid in ("markdown", "approve"):
        code, result = run_child(package, package / names[sid], "--result", done)
        require(code == 1 and result.get("status") == "FAIL", "Edited output passed %s: %s" % (names[sid], result))
        caught.append(sid)
    plan = working / "test-plan.json"
    plan.write_bytes(encoded({"format": 1, "kind": "test-plan", "spec_sha256": digest((example / "spec.json").read_bytes())}))
    planned = working / "planned" / spec["name"]
    build_skill(example / "spec.json", planned, False, plan)
    proof = loads((planned / "build-proof.json").read_bytes())
    require(proof["test_plan"] == {"sha256": digest(plan.read_bytes()), "spec_sha256": digest((example / "spec.json").read_bytes())},
            "build-proof.json does not bind the test plan")
    return {"status": "PASS", "checks": expected, "not_run": names["html"], "usage": 64,
            "edited_output_caught_by": caught, "model_approval_refused": True, "test_plan_bound": True}


def pilot_check(number, work):
    script = next((ROOT / "scripts").glob("check_%02d_*.py" % number))
    process = subprocess.run([sys.executable, "-I", str(script), "--work", str(work)], capture_output=True, timeout=900)
    return process.returncode, loads(process.stdout)


def self_evaluate_pilot(example, working):
    work = working / "pilot"
    (work / "03-spec").mkdir(parents=True)
    for folder in ("approvals", "05-test-plan", "06-build", "07-ci", "08-deliver", "09-feedback"):
        (work / folder).mkdir()
    shutil.copytree(example, work / "03-spec", dirs_exist_ok=True)
    spec_file = work / "03-spec" / "spec.json"
    spec = loads(spec_file.read_bytes())
    sign = lambda target: encoded({"author": "selftest", "date": "2026-12-14", "sha256": digest(target.read_bytes())})
    (work / "approvals/04_approve_spec.json").write_bytes(sign(spec_file))
    plan_file = work / "05-test-plan/test-plan.json"
    plan_file.write_bytes(encoded({"format": 1, "kind": "test-plan", "spec_sha256": digest(spec_file.read_bytes()),
                                   "cases": [{"name": c["name"], "steps": [s["id"] for s in spec["steps"]]}
                                             for c in spec["cases"]]}))
    package = work / "06-build" / spec["name"]
    build_skill(spec_file, package, False, plan_file)
    shipped = work / "08-deliver" / (spec["name"] + ".zip")
    zip_tree(package, shipped, spec["name"])
    (work / "approvals/10_accept.json").write_bytes(sign(shipped))
    results = {}
    for number in range(3, 11):
        code, out = pilot_check(number, work)
        results[number] = out["status"]
        want = {7: (2, "NOT_RUN"), 9: (2, "NOT_RUN")}.get(number, (0, "PASS"))
        require((code, out["status"]) == want, "Pilot check %02d on a clean run: %s" % (number, out))
    package_sha = loads(subprocess.run([sys.executable, "-I", str(package / "scripts/run.py"), "verify"],
                                       capture_output=True).stdout)["package_sha256"]
    (work / "07-ci/test-report.json").write_bytes(encoded({"package_sha256": package_sha, "verdict": "PASS",
                                                           "plan_sha256": digest(plan_file.read_bytes())}))
    (work / "09-feedback/feedback.json").write_bytes(encoded([
        {"failure_id": "f1", "round": 1, "failing_case": "stale-sign-off", "fixed": True}]))
    for number in (7, 9):
        code, out = pilot_check(number, work)
        require(code == 0 and out["status"] == "PASS", "Pilot check %02d with its evidence: %s" % (number, out))
        results[number] = out["status"]
    caught = {}
    def expect_fail(number, why):
        code, out = pilot_check(number, work)
        require(code == 1 and out["status"] == "FAIL", "Pilot check %02d missed %s: %s" % (number, why, out))
        caught[why] = "check_%02d" % number
    (work / "09-feedback/feedback.json").write_bytes(encoded([
        {"failure_id": "f1", "round": n, "failing_case": "case-%d" % n, "fixed": n == 4} for n in range(1, 5)]))
    expect_fail(9, "a fourth round on one failure")
    (work / "07-ci/test-report.json").write_bytes(encoded({"package_sha256": "0" * 64, "verdict": "PASS",
                                                           "plan_sha256": digest(plan_file.read_bytes())}))
    expect_fail(7, "a report on another package")
    shipped.write_bytes(shipped.read_bytes() + b"\0")
    expect_fail(8, "a zip that is not the package")
    expect_fail(10, "an acceptance of other bytes")
    spec_file.write_bytes(spec_file.read_bytes().replace(b'"demo-approved-brief"', b'"demo-approved-brief"', 1) + b"\n")
    expect_fail(4, "a spec edited after approval")
    expect_fail(5, "a plan for another spec")
    code, out = pilot_check(2, work)
    require(code == 64 and out["status"] == "USAGE", "Pilot check 02 without a ledger must be a usage error: %s" % out)
    return {"status": "PASS", "clean_run": results, "caught": caught, "usage": "check_02 without a ledger"}


def self_evaluate():
    """The generator's own eval: examples build twice identically; every known-bad spec fails."""
    verify(ROOT)
    positives, negatives, built = [], [], {}
    with tempfile.TemporaryDirectory(prefix="dsg-selfeval-") as temporary:
        working = Path(temporary).resolve()
        for example in sorted(p for p in (ROOT / "examples").iterdir() if p.is_dir()):
            spec = loads((example / "spec.json").read_bytes())
            code = any(s["action"] == "code" for s in spec["steps"])
            a, b = working / "a" / spec["name"], working / "b" / spec["name"]
            info = build_skill(example / "spec.json", a, code)
            build_skill(example / "spec.json", b, code)
            require(tree(a) == tree(b), "Non-deterministic build across destinations: " + example.name)
            if code:
                # A habitual or stale opt-in must not run code: only this package's hash does.
                try:
                    selftest(a, "0" * 64)
                    error = None
                except ERRORS as exc:
                    error = str(exc)
                require(error is not None and "Trusted code requires --allow-code <package_sha256>" in error,
                        "Code ran without a hash-bound opt-in: " + example.name)
            built[example.name] = a
            proof = loads((a / "build-proof.json").read_bytes())["behavioral_selftest"]
            positives.append({"example": example.name, "status": info["status"],
                              "cases": proof["count"], "coverage": proof["coverage"]})
        verification = self_evaluate_verification(built["brief"], working)
        steps = self_evaluate_steps(ROOT / "examples" / "approved-brief", built["approved-brief"], working)
        pilot = self_evaluate_pilot(ROOT / "examples" / "approved-brief", working)
        for fixture in loads(local_file(ROOT, "tests/negative-specs.json").read_bytes()):
            source = working / "neg" / fixture["name"]
            origin = ROOT / fixture["dir"] if "dir" in fixture else ROOT / "examples" / fixture["example"]
            shutil.copytree(origin, source)
            spec = mutate(loads((source / "spec.json").read_bytes()), fixture.get("ops", []))
            (source / "spec.json").write_bytes(encoded(spec))
            out = working / "out" / fixture["name"] / fixture.get("out_name", str(spec.get("name")))
            plan_file = None
            if "test_plan" in fixture:
                plan_file = working / "neg" / (fixture["name"] + "-test-plan.json")
                plan_file.write_bytes(encoded(fixture["test_plan"]))
            try:
                build_skill(source / "spec.json", out, fixture.get("allow_code", False), plan_file)
                error = None
            except ERRORS as exc:
                error = str(exc)
            require(error is not None and fixture["error_contains"] in error,
                    "Known-bad spec was not rejected as expected: %s -> %s" % (fixture["name"], error))
            negatives.append({"fixture": fixture["name"], "status": "REJECTED_AS_EXPECTED"})
        # The intake front stage is held to the same bar: a full run that builds, one known-bad per gate.
        from intake import self_evaluate_intake
        intake, intake_negatives = self_evaluate_intake(working)
        negatives += intake_negatives
        copies = self_evaluate_copies(working)
    installability, install_negatives = self_evaluate_install()
    negatives += install_negatives
    require(positives and negatives, "Self-evaluation needs examples and known-bad fixtures")
    return {"status": "PASS", "engine": VERSION, "examples": positives, "verification": verification, "steps": steps,
            "pilot": pilot,
            "intake": intake,
            "installability": installability, "copies": copies, "known_bad": negatives,
            "judgment": "SYNTHETIC_FIXTURES_ONLY", "human_approval": None}


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify")
    sub.add_parser("selftest")
    sub.add_parser("check").add_argument("spec", type=Path)
    sub.add_parser("install-check").add_argument("path", type=Path)
    where = sub.add_parser("installed")
    where.add_argument("name")
    where.add_argument("--reference", type=Path)
    where.add_argument("--also", type=Path, action="append", default=[])
    pair = sub.add_parser("siblings")
    pair.add_argument("first", type=Path)
    pair.add_argument("second", type=Path)
    pair.add_argument("--shared", action="append")
    propose = sub.add_parser("propose-verifier")
    propose.add_argument("skill", type=Path)
    propose.add_argument("--out", type=Path, required=True)
    for command in ("compile", "build"):
        compile_parser = sub.add_parser(command)
        compile_parser.add_argument("spec", type=Path)
        compile_parser.add_argument("--out", type=Path, required=True)
        compile_parser.add_argument("--allow-code", action="store_true")
        if command == "build":
            compile_parser.add_argument("--test-plan", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            result = {"status": "PASS", "manifest": verify(ROOT)}
        elif args.command == "selftest":
            result = self_evaluate()
        elif args.command == "check":
            result = check_spec(args.spec)
        elif args.command == "install-check":
            result = install_check_path(args.path)
        elif args.command == "installed":
            result = installed(args.name, args.reference, also=args.also)
        elif args.command == "siblings":
            result = siblings(args.first, args.second, tuple(s.rstrip("/") + "/" for s in args.shared or ()) or
                              ("scripts/", "references/"))
        elif args.command == "propose-verifier":
            result = propose_verifier(args.skill, args.out)
        elif args.command == "build":
            result = build_skill(args.spec, args.out, args.allow_code, args.test_plan)
        else:
            result = compile_skill(args.spec, args.out, args.allow_code)
        sys.stdout.buffer.write(encoded(result))
        # 2 = a copy or a sibling differs; 3 = nothing installed or a copy unread: neither is a verified install;
        # 4 = a vacuous assert (below).
        return {"DRIFT": 2, "NOT_INSTALLED": 3, "INCOMPLETE": 3}.get(result.get("status"), 0)
    except VacuousAssert as exc:
        sys.stdout.buffer.write(encoded({"status": "ERROR", "code": "vacuous-assert", "error": str(exc)}))
        return VACUOUS_EXIT
    except ERRORS as exc:
        sys.stdout.buffer.write(encoded({"status": "ERROR", "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(cli())
