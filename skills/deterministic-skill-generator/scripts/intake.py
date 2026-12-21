#!/usr/bin/env python3
"""Intake front stage of the generator: a ledger that decides question order, completeness and
what is missing, then drafts spec.json. The model asks and interprets; this script decides."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
# Works under `python3 -I`, which drops the script folder from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import copy
import json
import os
import re
import shutil
import tempfile

from runtime import (ENGINE_SCOPE, HOST_FACE, JUDGMENT_MARKER, atomic_write, digest, encoded, keys,
                     loads, local_file, relative, require, safe_name, validate, verify)

ROOT = Path(__file__).resolve().parents[1]
BANK = "assets/intake/question-bank.json"
BASES = ("user", "document", "assumption")
TAGS = {"user": "[USER]", "document": "[DOC]", "assumption": "[ASSUMPTION]"}
STATES = ("answered", "unknown", "not-applicable")
KINDS = ("text", "name", "list", "object", "enum", "oracle-positive", "oracle-negative")
JUDGMENT_LEVELS = ("mechanics+judgment", "mechanics+judgment+code")
PER_TURN = 3              # discovery practice: a few blocking questions per turn, never a questionnaire
MAX_ASSUMPTION_RATIO = 0.3
ERRORS = (ValueError, OSError, TypeError, KeyError, IndexError)


def bank():
    data = local_file(ROOT, BANK).read_bytes()
    items = loads(data)
    require(isinstance(items, list) and items, "Empty question bank")
    for q in items:
        keys(q, ("id", "group", "kind", "required", "evidence", "ask", "why"), ("min_items", "options"))
        require(q["kind"] in KINDS and q["evidence"] in ("none", "optional", "required"), "Invalid bank entry: " + q["id"])
    ids = [q["id"] for q in items]
    require(len(ids) == len(set(ids)), "Duplicate question id")
    return items, digest(data)


def check_value(q, v):
    kind, where = q["kind"], "Invalid answer for " + q["id"] + ": "
    try:
        if kind == "text":
            require(isinstance(v, str) and v.strip() and len(v) <= 4000, "non-empty text up to 4000 characters")
        elif kind == "name":
            safe_name(v)
        elif kind == "list":
            require(isinstance(v, list) and len(v) == len(set(v)) and len(v) >= q.get("min_items", 0)
                    and all(isinstance(x, str) and x.strip() and len(x) <= 500 for x in v),
                    "unique non-empty strings (at least %d)" % q.get("min_items", 0))
        elif kind == "object":
            require(isinstance(v, dict) and v, "a non-empty JSON object")
        elif kind == "enum":
            require(v in q["options"], "one of " + ", ".join(q["options"]))
        elif kind == "oracle-positive":
            keys(v, ("input", "expected"))
            require(isinstance(v["input"], dict) and isinstance(v["expected"], dict) and v["expected"],
                    "input object and non-empty expected {field: literal}")
        else:
            keys(v, ("input", "error_contains"))
            require(isinstance(v["input"], dict) and isinstance(v["error_contains"], str)
                    and len(v["error_contains"].strip()) >= 8, "input object and error_contains of at least 8 characters")
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(where + str(exc)) from exc


def check_ledger(led, items, bank_sha):
    """Structure only; what is missing or contradictory is assess()'s job."""
    keys(led, ("format", "kind", "bank_sha256", "answers", "evidence", "contradictions", "playback_confirmed", "history"))
    require(type(led["format"]) is int and led["format"] == 1 and led["kind"] == "dsg-intake-ledger", "Invalid ledger")
    require(led["bank_sha256"] == bank_sha, "Ledger was made with another question bank; start a new intake")
    require(isinstance(led["answers"], dict), "Invalid answers container")
    require(isinstance(led["evidence"], dict), "Invalid evidence container")
    require(isinstance(led["contradictions"], list), "Invalid contradictions container")
    byid = {q["id"]: q for q in items}
    for qid, a in led["answers"].items():
        require(qid in byid, "Unknown question: " + qid)
        keys(a, ("state", "basis", "value"))
        require(a["state"] in STATES, "Invalid answer state: " + qid)
        if a["state"] == "answered":
            require(a["basis"] in BASES, "Invalid answer basis: " + qid)
            check_value(byid[qid], a["value"])
        else:
            require(a["basis"] is None and a["value"] is None, "Only answered questions carry a value: " + qid)
            require(a["state"] == "unknown" or not byid[qid]["required"], "not-applicable only for optional questions: " + qid)
    for qid, items_ in led["evidence"].items():
        require(qid in byid and isinstance(items_, list), "Invalid evidence: " + qid)
        for e in items_:
            keys(e, ("file", "sha256", "note"))
            relative(e["file"])
            require(e["file"].startswith("evidence/"), "Evidence must live in the ledger's evidence/ folder")
            require(isinstance(e["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", e["sha256"])
                    and isinstance(e["note"], str), "Invalid evidence metadata: " + qid)
    seen = set()
    for c in led["contradictions"]:
        keys(c, ("id", "between", "note", "resolution"))
        require(isinstance(c["id"], str) and c["id"] and c["id"] not in seen, "Invalid or duplicate contradiction id")
        seen.add(c["id"])
        require(isinstance(c["between"], list) and c["between"]
                and all(isinstance(x, str) and x in byid for x in c["between"]),
                "Contradiction names unknown questions: " + c["id"])
        require(isinstance(c["note"], str) and (c["resolution"] is None or
                isinstance(c["resolution"], str) and c["resolution"].strip()), "Invalid contradiction metadata")
    p = led["playback_confirmed"]
    require(p is None or (isinstance(p, str) and re.fullmatch(r"[0-9a-f]{64}", p)), "Invalid playback hash")
    require(isinstance(led["history"], list) and all(isinstance(x, dict) for x in led["history"]), "Invalid history")


def load(ledger_dir):
    d = Path(ledger_dir).absolute()
    require(not d.resolve().is_relative_to(ROOT.resolve()), "The ledger must live outside the generator")
    items, sha = bank()
    led = loads(local_file(d, "ledger.json").read_bytes())
    check_ledger(led, items, sha)
    return d, led, items


def write_file(path, data, replace=False):
    """Unique staging avoids following fixed temporary symlinks; exports never clobber."""
    path = Path(path).absolute()
    require(not path.resolve().is_relative_to(ROOT.resolve()), "Output inside the generator")
    require(not any(p.is_symlink() for p in (path, *path.parents)), "Symlink destination")
    if path.exists():
        require(path.is_file(), "Destination is not a regular file")
        if not replace:
            require(path.read_bytes() == data, "Destination conflict; preserve it and choose a new name")
            return
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".dsg-intake-", delete=False) as handle:
        handle.write(data)
        temporary = Path(handle.name)
    try:
        if replace:
            os.replace(temporary, path)
        else:
            # link is an atomic no-clobber commit if another writer took the path.
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def save(d, led, command, **detail):
    items, sha = bank()
    led["history"].append({"turn": len(led["history"]) + 1, "command": command, **detail})
    check_ledger(led, items, sha)
    write_file(d / "ledger.json", encoded(led), replace=True)


def value(led, qid):
    a = led["answers"].get(qid)
    return a["value"] if a and a["state"] == "answered" else None


def infer_schema(v):
    """Closed input_schema from one real example: every field required, untrusted text bounded."""
    if isinstance(v, bool):
        return {"type": "boolean"}
    if isinstance(v, int):
        return {"type": "integer"}
    if isinstance(v, float):
        return {"type": "number"}
    if isinstance(v, str):
        return {"type": "string", "minLength": 1, "maxLength": 4000}
    if v is None:
        return {"type": "null"}
    if isinstance(v, list):
        require(bool(v), "Input example has an empty list; give one real element")
        return {"type": "array", "items": infer_schema(v[0]), "maxItems": 100}
    require(isinstance(v, dict) and bool(v), "Input example has an empty object")
    return {"type": "object", "properties": {k: infer_schema(x) for k, x in v.items()},
            "required": sorted(v), "additionalProperties": False}


def render(led, items, template):
    text = local_file(ROOT, template).read_text(encoding="utf-8")
    def show(v):
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True)
    answers = []
    for q in items:
        a = led["answers"].get(q["id"])
        if a is None:
            answers.append("- `%s`: (not asked)" % q["id"])
        elif a["state"] != "answered":
            answers.append("- `%s`: %s" % (q["id"], a["state"]))
        else:
            answers.append("- `%s` %s: %s" % (q["id"], TAGS[a["basis"]], show(a["value"])))
    evidence = ["- `%s`: %s sha256 %s (%s)" % (qid, e["file"], e["sha256"], e["note"])
                for qid in sorted(led["evidence"]) for e in led["evidence"][qid]] or ["- none"]
    contra = ["- %s (%s): %s -> %s" % (c["id"], ", ".join(c["between"]), c["note"], c["resolution"] or "UNRESOLVED")
              for c in led["contradictions"]] or ["- none"]
    def bullets(v):
        return "\n".join("- " + x for x in v) if v else "- none"
    def mind(qid):
        return show(value(led, qid)) if value(led, qid) is not None else "not answered"
    recorded = [led["answers"][q["id"]] for q in items if q["id"] in led["answers"]]
    basis = [a["basis"] for a in recorded if a["state"] == "answered"]
    partition = "%d said, %d documented, %d assumed, %d unknown" % (
        basis.count("user"), basis.count("document"), basis.count("assumption"),
        sum(a["state"] == "unknown" for a in recorded))
    values = {"ANSWERS": "\n".join(answers), "EVIDENCE": "\n".join(evidence), "CONTRADICTIONS": "\n".join(contra),
              "USER_MIND": mind("user_mind"), "MODEL_MIND": mind("model_mind"), "AUDIENCE_MIND": mind("audience_mind"),
              "PARTITION": partition,
              "NAME": show(value(led, "skill_name") or "unnamed"), "LEVEL": show(value(led, "simplest_level")),
              "MECHANICS": bullets(value(led, "mechanics")), "JUDGMENTS": bullets(value(led, "judgments")),
              "WOW": bullets(value(led, "wow_next"))}
    for key, v in values.items():
        text = text.replace("@@" + key + "@@", v)
    require("@@" not in text, "Unresolved intake template token")
    return text


def playback_sha(led, items):
    return digest(render(led, items, "assets/intake/playback.md.tpl").encode("utf-8"))


def assess(d, led, items):
    """The completeness gate: every gap is named so the next turn asks exactly for it."""
    gaps = []
    required = [q for q in items if q["required"]]
    for q in items:
        a = led["answers"].get(q["id"])
        if q["required"] and a is None:
            gaps.append("missing answer: " + q["id"])
        elif q["required"] and a["state"] == "unknown":
            gaps.append("unknown, blocking: " + q["id"])
        if a and a["state"] == "answered" and (q["evidence"] == "required" or a["basis"] == "document") \
                and not led["evidence"].get(q["id"]):
            gaps.append("evidence required: " + q["id"])
    for qid in sorted(led["evidence"]):
        for e in led["evidence"][qid]:
            try:
                intact = digest(local_file(d, e["file"]).read_bytes()) == e["sha256"]
            except (ValueError, OSError):
                intact = False
            if not intact:
                gaps.append("Evidence changed or missing: " + e["file"])
    assumed = [q["id"] for q in required if (led["answers"].get(q["id"]) or {}).get("basis") == "assumption"]
    if len(assumed) > MAX_ASSUMPTION_RATIO * len(required):
        gaps.append("Assumption ratio %d/%d exceeds %.1f: confirm %s" % (len(assumed), len(required),
                                                                          MAX_ASSUMPTION_RATIO, ", ".join(assumed)))
    # Mechanical contradictions: found by rule, so no interviewer can miss them.
    triggers, misses = value(led, "triggers") or [], value(led, "near_misses") or []
    for query in sorted(set(triggers) & set(misses)):
        gaps.append("contradiction: a query is both trigger and near-miss: " + query)
    level, judgments = value(led, "simplest_level"), value(led, "judgments")
    if level == "mechanics-only" and judgments:
        gaps.append("contradiction: simplest_level mechanics-only but judgments listed")
    if level in JUDGMENT_LEVELS and judgments == []:
        gaps.append("contradiction: simplest_level %s but no judgment listed" % level)
    example, positive, negative = value(led, "input_example"), value(led, "oracle_positive"), value(led, "oracle_negative")
    if example is not None and positive is not None:
        try:
            schema = infer_schema(example)
            validate(example, schema, "input example")
        except ValueError as exc:
            gaps.append("contradiction: input example cannot be represented by its inferred schema (%s)" % exc)
        else:
            try:
                validate(positive["input"], schema, "input")
            except ValueError as exc:
                gaps.append("contradiction: positive oracle input does not match the input example shape (%s)" % exc)
    if positive is not None and negative is not None and encoded(positive["input"]) == encoded(negative["input"]):
        gaps.append("contradiction: negative oracle reuses the positive input")
    for c in led["contradictions"]:
        if not c["resolution"]:
            gaps.append("Unresolved contradiction %s (%s): %s" % (c["id"], ", ".join(c["between"]), c["note"]))
    blocking = list(gaps)
    current = playback_sha(led, items)
    if led["playback_confirmed"] != current:
        gaps.append("playback not confirmed for current ledger" + (" (stale: answers changed after confirmation)"
                                                                  if led["playback_confirmed"] else ""))
    answered = [q for q in required if (led["answers"].get(q["id"]) or {}).get("state") == "answered"]
    grounded = [q for q in answered if led["answers"][q["id"]]["basis"] != "assumption"]
    status = "DEMOTED" if level == "checklist-only" else ("COMPLETE" if not gaps else "INCOMPLETE")
    return {"status": status, "gaps": gaps, "blocking_before_playback": blocking, "required": len(required),
            "answered": len(answered), "assumptions": assumed, "playback_sha256": current,
            "confidence": round(len(grounded) / len(required), 2)}


def next_turn(d, led, items):
    state = assess(d, led, items)
    if state["status"] == "DEMOTED":
        return {"status": "DEMOTED", "say": "The simplest sufficient level is a checklist: no deterministic skill is "
                "needed. Offer a checklist or prose skill, or revisit simplest_level with the person."}
    asks = []
    for gap in state["blocking_before_playback"]:
        if gap.startswith(("contradiction:", "Unresolved contradiction", "Evidence changed", "Assumption ratio")):
            asks.append({"type": "resolve", "gap": gap})
    for q in items:
        a = led["answers"].get(q["id"])
        if a is None or (a["state"] == "unknown" and q["required"]):
            asks.append({"type": "question", "id": q["id"], "ask": q["ask"], "why": q["why"], "kind": q["kind"],
                         **({"options": q["options"]} if "options" in q else {}),
                         **({"evidence": q["evidence"]} if q["evidence"] != "none" else {})})
        elif "evidence required: " + q["id"] in state["gaps"]:
            asks.append({"type": "evidence", "id": q["id"], "ask": "Attach the document or file behind this answer.",
                         "why": q["why"]})
    if asks:
        return {"status": "ASK", "asks": asks[:PER_TURN], "remaining": max(0, len(asks) - PER_TURN),
                "confidence": state["confidence"]}
    if state["status"] != "COMPLETE":
        return {"status": "PLAYBACK", "say": "Run `playback`, read it back, and `confirm` its sha256 only if the person "
                "agrees with every line.", "playback_sha256": state["playback_sha256"]}
    return {"status": "READY", "say": "Run `to-spec`, then fill every TODO(judgment) with `fill`.",
            "confidence": state["confidence"]}


def markers(v, path=()):
    if isinstance(v, str):
        if JUDGMENT_MARKER in v:
            yield list(path)
    elif isinstance(v, dict):
        for k in sorted(v):
            yield from markers(v[k], path + (k,))
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from markers(x, path + (i,))


def to_spec(d, led, items, out):
    state = assess(d, led, items)
    require(state["status"] != "DEMOTED", "No deterministic skill needed: simplest_level is checklist-only")
    require(not state["gaps"], "Intake incomplete: " + "; ".join(state["gaps"]))
    spec = loads(local_file(ROOT, "assets/intake/spec-skeleton.json").read_bytes())
    level, positive, negative = value(led, "simplest_level"), value(led, "oracle_positive"), value(led, "oracle_negative")
    # Theory of mind rides on the markers, so the spec author meets each obligation where it applies.
    minds = ""
    if level in JUDGMENT_LEVELS:
        minds = "; each checkpoint's context carries what todo.json minds.model says the executing model lacks"
        if value(led, "audience_mind"):
            minds += "; a review checkpoint predicts the audience's first objection before any render"
    spec.update({
        "name": value(led, "skill_name"), "purpose": value(led, "purpose"),
        "activation": {"should_trigger": value(led, "triggers"), "should_not_trigger": value(led, "near_misses")},
        "input_schema": infer_schema(value(led, "input_example")),
        "steps": "%s: steps at level %s for mechanics %s and judgments %s%s" % (
            JUDGMENT_MARKER, level, json.dumps(value(led, "mechanics"), ensure_ascii=False),
            json.dumps(value(led, "judgments"), ensure_ascii=False), minds),
        "cases": [
            {"name": "positive-1", "input": positive["input"], "expect_status": "COMPLETE",
             "responses": ("%s: synthetic-test decisions for each checkpoint" % JUDGMENT_MARKER
                           if level in JUDGMENT_LEVELS else []),
             "assertions": [{"ref": "%s: result ref for '%s' (state.steps.ID.field or files.artifacts/PATH)"
                                    % (JUDGMENT_MARKER, k), "equals": v} for k, v in sorted(positive["expected"].items())]},
            {"name": "negative-1", "input": negative["input"], "responses": [], "expect_status": "ERROR",
             "assertions": [], "error_contains": negative["error_contains"]},
            "%s: splice in the cases build coverage demands (pause, invalid judgment, failing assert or code) and a "
            "near-miss or negative case from any false belief in todo.json minds.user" % JUDGMENT_MARKER]})
    todo = {"status": "DRAFTED", "playback_sha256": state["playback_sha256"], "simplest_level": level,
            "todo": list(markers(spec)), "deferred_increments": value(led, "wow_next") or [],
            "minds": {"user": value(led, "user_mind"), "model": value(led, "model_mind"),
                      "audience": value(led, "audience_mind")},
            "next": ["write the resources the steps use into this folder; give each checkpoint the context minds.model "
                     "names, and turn a false belief in minds.user into a near-miss or a negative case",
                     "intake.py fill --spec <this folder>/spec.json --judgments <file>",
                     "generate.py check, then generate.py build --out /path/<name>"]}
    atomic_write(out, {"spec.json": encoded(spec), "todo.json": encoded(todo)}, protected=(ROOT, d))
    return {"status": "DRAFTED", "out": str(Path(out).absolute()), "todo": len(todo["todo"])}


def fill(spec_file, judgments):
    """Apply judgment answers; a judgment may only replace a TODO(judgment) field, never mechanics."""
    spec_file = Path(spec_file).absolute()
    require(not spec_file.resolve().is_relative_to(ROOT.resolve()), "The spec must live outside the generator")
    spec = loads(local_file(spec_file.parent, spec_file.name).read_bytes())
    require(isinstance(judgments, list), "Judgments must be a list of {path, value, splice?}")
    for j in judgments:
        keys(j, ("path", "value"), ("splice",))
        path = j["path"]
        require(isinstance(path, list) and path, "Invalid judgment path")
        parent = spec
        for part in path[:-1]:
            parent = parent[part]
        current = parent[path[-1]]
        require(isinstance(current, str) and JUDGMENT_MARKER in current,
                "fill may only replace TODO(judgment) fields: " + json.dumps(path))
        if j.get("splice"):
            require(isinstance(parent, list) and isinstance(j["value"], list), "splice needs an array element and a list value")
            parent[path[-1]:path[-1] + 1] = j["value"]
        else:
            parent[path[-1]] = j["value"]
    left = list(markers(spec))
    require(not left, "Unresolved intake judgment marker at " + (json.dumps(left[0]) if left else ""))
    write_file(spec_file, encoded(spec), replace=True)
    return {"status": "FILLED", "spec": str(spec_file), "next": "generate.py check " + str(spec_file)}


def slug(heading):
    return re.sub(r"[^a-z0-9 -]", "", heading.strip("# \n").lower()).replace(" ", "-")


def check_graph(graph, root=ROOT):
    """Every concept, stage and gate points at something that exists; no engine file is orphaned."""
    keys(graph, ("format", "nodes", "edges"))
    byid = {}
    for n in graph["nodes"]:
        keys(n, ("id", "kind", "file", "label"), ("anchor", "command"))
        require(n["id"] not in byid, "Duplicate graph node: " + n["id"])
        require(n["kind"] in ("concept", "stage", "gate", "script", "reference", "asset", "schema", "agent"),
                "Unknown graph node kind: " + n["id"])
        byid[n["id"]] = n
        relative(n["file"])
        if n["file"] == "SKILL.md" or n["file"].startswith(HOST_FACE):
            continue  # host face: hosts may adapt it, so only its location is checked
        require(n["file"].startswith(ENGINE_SCOPE), "Graph node outside the engine and host face: " + n["id"])
        try:
            target = local_file(root, n["file"])
        except ValueError:
            raise ValueError("Graph node points to a missing file: %s -> %s" % (n["id"], n["file"]))
        if "anchor" in n:
            heads = {slug(l) for l in target.read_text(encoding="utf-8").splitlines() if l.startswith("#")}
            require(n["anchor"] in heads, "Graph node points to a missing heading: %s -> %s#%s" % (n["id"], n["file"], n["anchor"]))
        if n["kind"] == "gate":
            script, _, sub = n.get("command", "").partition(" ")
            require(n["file"] == script and sub and ('"%s"' % sub.split()[0]) in target.read_text(encoding="utf-8"),
                    "Gate command not implemented: " + n["id"])
    covered = {n["file"] for n in byid.values()}
    engine = sorted(p.relative_to(root).as_posix() for folder in ("references", "scripts", "schemas", "assets/intake")
                    for p in (root / folder).glob("*") if p.is_file())
    orphans = [f for f in engine if f not in covered]
    require(not orphans, "Graph misses engine file: " + ", ".join(orphans))
    for e in graph["edges"]:
        keys(e, ("from", "to", "rel"))
        require(e["from"] in byid and e["to"] in byid, "Graph edge to unknown node: %s -> %s" % (e["from"], e["to"]))
        require(e["rel"] in ("next", "gated-by", "explains", "implements", "uses", "owned-by", "checks"),
                "Unknown graph relation: " + e["rel"])
    for n in byid.values():
        if n["kind"] == "stage":
            require(any(e["from"] == n["id"] and e["rel"] == "gated-by" and byid[e["to"]]["kind"] == "gate"
                        for e in graph["edges"]), "Stage without gate: " + n["id"])
    return {"status": "PASS", "nodes": len(byid), "edges": len(graph["edges"])}


def run_fixture_ops(target, ops, folder=None):
    from generate import mutate
    plain = [op for op in ops if "write_file" not in op]
    for op in ops:
        if "write_file" in op:
            (folder / op["write_file"]).write_text(op["text"], encoding="utf-8")
    return mutate(target, plain)


def self_evaluate_writes(working):
    """Replay observed write-boundary regressions with synthetic fixtures only."""
    folder = working / "intake-write-guards"
    folder.mkdir()
    sentinel = folder / "valuable.txt"
    original = b"PREEXISTING EVIDENCE"
    sentinel.write_bytes(original)
    checks = []
    try:
        write_file(sentinel, b"different")
        error = None
    except ValueError as exc:
        error = str(exc)
    require(error and "Destination conflict" in error and sentinel.read_bytes() == original,
            "Export overwrote a different destination")
    checks.append("conflicting-export-preserved")
    write_file(sentinel, original)
    checks.append("identical-export-idempotent")
    ledger = folder / "ledger"
    shutil.copytree(ROOT / "tests/intake/demo/ledger", ledger)
    (ledger / ".ledger.json.tmp").symlink_to(sentinel)
    d, led, items = load(ledger)
    save(d, led, "synthetic-write-guard")
    require(not (d / "ledger.json").is_symlink() and sentinel.read_bytes() == original,
            "Fixed ledger temporary symlink redirected a write")
    checks.append("ledger-temp-symlink-ignored")
    spec = folder / "spec"
    to_spec(d, led, items, spec)
    (spec / ".spec.json.tmp").symlink_to(sentinel)
    fill(spec / "spec.json", loads(local_file(ROOT, "tests/intake/demo/judgments.json").read_bytes()))
    require(not (spec / "spec.json").is_symlink() and sentinel.read_bytes() == original,
            "Fixed spec temporary symlink redirected a write")
    checks.append("spec-temp-symlink-ignored")
    outside = folder / "outside-evidence"
    (d / "evidence").rename(outside)
    (d / "evidence").symlink_to(outside, target_is_directory=True)
    state = assess(d, led, items)
    require(any(g.startswith("Evidence changed or missing:") for g in state["gaps"]),
            "Evidence directory symlink was accepted by completeness gate")
    checks.append("evidence-parent-symlink-read-rejected")
    try:
        write_file(d / "evidence/new.txt", b"must not escape")
        error = None
    except ValueError as exc:
        error = str(exc)
    require(error and "Symlink destination" in error and not (outside / "new.txt").exists(),
            "Evidence parent symlink redirected a write")
    checks.append("evidence-parent-symlink-write-rejected")
    return {"status": "PASS", "checks": checks, "synthetic_fixtures_only": True}


def self_evaluate_intake(working):
    """Intake evals with the generator's strictness: a full positive run plus one known-bad per gate."""
    from generate import build_skill
    demo = ROOT / "tests/intake/demo"
    graph = loads(local_file(ROOT, "references/graph.json").read_bytes())
    graph_result = check_graph(graph)
    def fresh(name):
        ledger = working / "intake" / name / "ledger"
        shutil.copytree(demo / "ledger", ledger)
        return ledger
    # Positive: complete ledger -> identical drafts -> filled spec -> BUILT_VERIFIED child.
    ledger = fresh("positive")
    d, led, items = load(ledger)
    require(next_turn(d, led, items)["status"] == "READY", "Complete demo ledger is not READY")
    a, b = working / "intake/positive/a", working / "intake/positive/b"
    to_spec(d, led, items, a)
    to_spec(d, led, items, b)
    from runtime import tree
    require(tree(a) == tree(b), "Non-deterministic to-spec")
    shutil.copytree(demo / "spec-files", a, dirs_exist_ok=True)
    fill(a / "spec.json", loads(local_file(demo, "judgments.json").read_bytes()))
    name = loads((a / "spec.json").read_bytes())["name"]
    built = build_skill(a / "spec.json", working / "intake/positive/out" / name)
    require(built["status"] == "BUILT_VERIFIED", "Intake demo did not build")
    # Order is decided by the ledger: drop the first answer and it is the first question again.
    probe = copy.deepcopy(led)
    del probe["answers"]["purpose"]
    first = next_turn(d, probe, items)["asks"][0]
    require(first.get("id") == "purpose", "next does not ask the first missing question first")
    negatives = []
    for fx in loads(local_file(ROOT, "tests/intake-fixtures.json").read_bytes()):
        keys(fx, ("name", "target", "ops", "error_contains"))
        try:
            if fx["target"] == "graph":
                check_graph(run_fixture_ops(copy.deepcopy(graph), fx["ops"]))
            else:
                require(fx["target"] in ("ledger", "confirm", "fill"), "Unknown fixture target: " + fx["target"])
                ledger = fresh(fx["name"])
                if fx["target"] != "fill":
                    raw = loads((ledger / "ledger.json").read_bytes())
                    (ledger / "ledger.json").write_bytes(encoded(run_fixture_ops(raw, fx["ops"], ledger)))
                d, led, items = load(ledger)
                if fx["target"] == "confirm":
                    confirm(d, led, items, playback_sha(led, items))
                else:
                    out = working / "intake" / fx["name"] / "spec"
                    to_spec(d, led, items, out)
                    if fx["target"] == "fill":
                        shutil.copytree(demo / "spec-files", out, dirs_exist_ok=True)
                        j = run_fixture_ops(loads(local_file(demo, "judgments.json").read_bytes()), fx["ops"])
                        fill(out / "spec.json", j)
            error = None
        except ERRORS as exc:
            error = str(exc)
        require(error is not None and fx["error_contains"] in error,
                "Known-bad intake was not rejected as expected: %s -> %s" % (fx["name"], error))
        negatives.append({"fixture": "intake/" + fx["name"], "status": "REJECTED_AS_EXPECTED"})
    return {"graph": graph_result, "write_guards": self_evaluate_writes(working),
            "demo": {"name": name, "status": built["status"],
                                            "cases": built["behavioral_cases"]}}, negatives


def confirm(d, led, items, sha):
    state = assess(d, led, items)
    require(not state["blocking_before_playback"], "Cannot confirm playback while gaps remain: " +
            "; ".join(state["blocking_before_playback"]))
    require(sha == state["playback_sha256"], "Playback hash does not match the current ledger; render it again")
    led["playback_confirmed"] = sha
    return {"status": "CONFIRMED", "playback_sha256": sha}


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "next", "status", "playback", "procedure", "answer", "evidence", "contradiction",
                 "resolve", "confirm", "to-spec"):
        p = sub.add_parser(name)
        p.add_argument("--ledger", type=Path, required=True)
        if name in ("answer", "evidence"):
            p.add_argument("--id", required=True)
        if name == "answer":
            p.add_argument("--json", dest="json_value")
            p.add_argument("--text")
            p.add_argument("--basis", choices=BASES, default="user")
            p.add_argument("--state", choices=STATES, default="answered")
        if name == "evidence":
            p.add_argument("--file", type=Path, required=True)
            p.add_argument("--note", required=True)
        if name == "contradiction":
            p.add_argument("--ids", required=True)
            p.add_argument("--note", required=True)
        if name == "resolve":
            p.add_argument("--id", required=True)
            p.add_argument("--resolution", required=True)
        if name == "confirm":
            p.add_argument("--sha256", required=True)
        if name in ("playback", "procedure"):
            p.add_argument("--out", type=Path)
        if name == "to-spec":
            p.add_argument("--out", type=Path, required=True)
    f = sub.add_parser("fill")
    f.add_argument("--spec", type=Path, required=True)
    f.add_argument("--judgments", type=Path, required=True)
    sub.add_parser("graph")
    args = parser.parse_args()
    try:
        verify(ROOT)
        if args.command == "graph":
            result = check_graph(loads(local_file(ROOT, "references/graph.json").read_bytes()))
        elif args.command == "fill":
            result = fill(args.spec, loads(args.judgments.read_bytes()))
        elif args.command == "init":
            d = args.ledger.absolute()
            require(not d.resolve().is_relative_to(ROOT.resolve()), "The ledger must live outside the generator")
            require(not any(p.is_symlink() for p in (d, *d.parents)), "Symlink destination")
            require(not (d / "ledger.json").exists(), "Ledger exists; resume it or choose a new folder")
            d.mkdir(parents=True, exist_ok=True)
            led = loads(local_file(ROOT, "assets/intake/ledger.template.json").read_bytes())
            led["bank_sha256"] = bank()[1]
            save(d, led, "init")
            result = {"status": "INITIALIZED", "ledger": str(d / "ledger.json")}
        else:
            d, led, items = load(args.ledger)
            byid = {q["id"]: q for q in items}
            if args.command == "next":
                result = next_turn(d, led, items)
            elif args.command == "status":
                result = assess(d, led, items)
            elif args.command in ("playback", "procedure"):
                text = render(led, items, "assets/intake/%s.md.tpl" % args.command)
                result = {"status": args.command.upper(), "sha256": digest(text.encode("utf-8"))}
                if args.out:
                    require(not args.out.absolute().resolve().is_relative_to(ROOT.resolve()), "Output inside the generator")
                    write_file(args.out, text.encode("utf-8"))
                    result["out"] = str(args.out.absolute())
                else:
                    result["text"] = text
            elif args.command == "answer":
                require(args.id in byid, "Unknown question: " + args.id)
                if args.state == "answered":
                    require((args.json_value is None) != (args.text is None), "Give exactly one of --json or --text")
                    v = loads(args.json_value.encode("utf-8")) if args.text is None else args.text
                    check_value(byid[args.id], v)
                    led["answers"][args.id] = {"state": "answered", "basis": args.basis, "value": v}
                else:
                    led["answers"][args.id] = {"state": args.state, "basis": None, "value": None}
                save(d, led, "answer", id=args.id)
                result = {"status": "RECORDED", "id": args.id, "next": next_turn(d, led, items)}
            elif args.command == "evidence":
                require(args.id in byid, "Unknown question: " + args.id)
                source = args.file.absolute()
                source = local_file(source.parent, source.name)
                listed = led["evidence"].setdefault(args.id, [])
                suffix = re.sub(r"[^a-z0-9.]", "", source.suffix.lower())[:10]
                rel = "evidence/%s-%d%s" % (args.id, len(listed) + 1, suffix)
                data = source.read_bytes()
                (d / "evidence").mkdir(exist_ok=True)
                require(not (d / rel).exists(), "Evidence slot taken: " + rel)
                write_file(d / rel, data)
                listed.append({"file": rel, "sha256": digest(data), "note": args.note})
                save(d, led, "evidence", id=args.id)
                result = {"status": "RECORDED", "file": rel, "sha256": digest(data)}
            elif args.command == "contradiction":
                cid = "c%d" % (len(led["contradictions"]) + 1)
                led["contradictions"].append({"id": cid, "between": args.ids.split(","), "note": args.note, "resolution": None})
                save(d, led, "contradiction", id=cid)
                result = {"status": "RECORDED", "id": cid}
            elif args.command == "resolve":
                match = [c for c in led["contradictions"] if c["id"] == args.id]
                require(match and args.resolution.strip(), "Unknown contradiction or empty resolution")
                match[0]["resolution"] = args.resolution
                save(d, led, "resolve", id=args.id)
                result = {"status": "RESOLVED", "id": args.id}
            elif args.command == "confirm":
                result = confirm(d, led, items, args.sha256)
                save(d, led, "confirm")
            else:
                result = to_spec(d, led, items, args.out)
        sys.stdout.buffer.write(encoded(result))
        return 0
    except ERRORS as exc:
        sys.stdout.buffer.write(encoded({"status": "ERROR", "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(cli())
