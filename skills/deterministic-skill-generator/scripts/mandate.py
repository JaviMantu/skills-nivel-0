#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import datetime
import glob
import json
import os
import re

from runtime import digest, encoded, loads

TERMS = ("goal", "done", "scope", "limits", "hours")
GRANT = ("plugin", "command", "typed", "session", "at")
TYPED = re.compile(r"mandato ([0-9a-f]{8})")
SESSION = re.compile(r"[\w-]{8,64}")
SAME_MOMENT = datetime.timedelta(minutes=10)
UNREADABLE = (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError, RecursionError)
PASSED = "passed_under_mandate"
PLAYBACK, SPEC = "02_playback.json", "04_approve_spec.json"
RECORD = {"status", "artifact", "sha256", "mandate", "date"}


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def moment(text):
    when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return when if when.tzinfo else when.astimezone()


def code_of(data):
    canonical = json.dumps({k: data[k] for k in TERMS}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return digest(canonical.encode("utf-8"))[:8]


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def shape_problem(data):
    if type(data["version"]) is not int or data["version"] != 1:
        return "version is not 1"
    if not is_text(data["goal"]) or not is_text(data["expires_at"]):
        return "goal and expires_at are texts"
    if not isinstance(data["done"], list) or not data["done"] or not all(
            is_text(d["criterion"]) and is_text(d["command"]) for d in data["done"]):
        return "done needs rows with a criterion and a command"
    if not isinstance(data["scope"], list) or not data["scope"] or not all(
            is_text(s) and os.path.isabs(s) for s in data["scope"]):
        return "scope is a list of absolute folders"
    if not isinstance(data["limits"], list) or not all(is_text(x) for x in data["limits"]):
        return "limits is a list of texts"
    if type(data["hours"]) not in (int, float) or not data["hours"] > 0:
        return "hours is a positive number"
    if not all(is_text(data["granted_by"][k]) for k in GRANT):
        return "granted_by names " + ", ".join(GRANT)
    return None


def transcript_lines(session):
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    for path in sorted(glob.glob(os.path.join(glob.escape(config), "projects", "*", session + ".jsonl"))):
        with open(path, "rb") as handle:
            yield from handle


def typed_by_a_person(record, typed, at):
    origin = record.get("origin")
    if record.get("type") != "user" or not isinstance(origin, dict) or origin.get("kind") != "human":
        return False
    if any(record.get(k) for k in ("hostSaysNotTyped", "isMeta", "isSidechain")):
        return False
    content = record["message"]["content"]
    parts = [content] if isinstance(content, str) else [c.get("text", "") for c in content if isinstance(c, dict)]
    lines = {line.strip() for part in parts for line in part.splitlines()}
    return typed in lines and abs(moment(record["timestamp"]) - at) <= SAME_MOMENT


def in_transcript(granted):
    if not SESSION.fullmatch(granted["session"]):
        return False
    for raw in transcript_lines(granted["session"]):
        if granted["typed"].encode("utf-8") not in raw:
            continue
        try:
            if typed_by_a_person(json.loads(raw), granted["typed"], moment(granted["at"])):
                return True
        except UNREADABLE:
            continue
    return False


def covers(scope, folder):
    real = Path(os.path.realpath(folder))
    return any(root == real or root in real.parents for root in (Path(os.path.realpath(s)) for s in scope))


def problem(data, folder):
    wrong = shape_problem(data)
    if wrong:
        return wrong
    granted = data["granted_by"]
    typed = TYPED.fullmatch(granted["typed"])
    if not typed or typed.group(1) != code_of(data):
        return "its terms are not the ones the person accepted: the code does not match"
    if moment(granted["at"]) > now() + SAME_MOMENT:
        return "it was granted in the future"
    if not covers(data["scope"], folder):
        return "its scope does not cover " + str(folder)
    if not in_transcript(granted):
        return "no person typed `%s` in the transcript of its session" % granted["typed"]
    return None


def ends(data):
    return min(moment(data["expires_at"]), moment(data["granted_by"]["at"]) + datetime.timedelta(hours=data["hours"]))


def find(folder):
    start = Path(folder).resolve()
    return next((p / ".mandate/mandate.json" for p in (start, *start.parents) if (p / ".mandate/mandate.json").is_file()), None)


def read(folder):
    path = find(folder)
    if path is None:
        return None, "no .mandate/mandate.json from this folder up"
    try:
        data = loads(path.read_bytes())
        wrong = problem(data, folder)
        ends(data)
    except UNREADABLE as exc:
        return None, "unreadable mandate: %s %s" % (type(exc).__name__, exc)
    return (None, wrong) if wrong else (data, None)


def live(folder):
    data, reason = read(folder)
    if data is not None and ends(data) <= now():
        return None, "it expired at " + ends(data).isoformat()
    return data, reason


def report(folder):
    data, reason = live(folder)
    if data is None:
        return {"status": "NONE", "reason": reason}
    return {"status": "LIVE", "code": code_of(data), "goal": data["goal"], "limits": data["limits"], "ends": ends(data).isoformat()}


def record_for(data, artifact, content):
    return {"status": PASSED, "artifact": artifact, "sha256": digest(content), "mandate": code_of(data), "date": now().isoformat()}


def refusal(record, content, folder):
    if not isinstance(record, dict) or set(record) != RECORD or record["status"] != PASSED:
        return "not a %s record: it has exactly %s" % (PASSED, ", ".join(sorted(RECORD)))
    if record["sha256"] != digest(content):
        return "the bytes changed after they passed under the mandate: pass them again"
    data, reason = read(folder)
    if data is None:
        return "no mandate backs this record: " + reason
    if record["mandate"] != code_of(data):
        return "the record names another mandate"
    try:
        passed = moment(record["date"])
    except UNREADABLE:
        return "the record has no readable date"
    if not moment(data["granted_by"]["at"]) - SAME_MOMENT <= passed <= min(ends(data), now() + SAME_MOMENT):
        return "the record was not made while the mandate was live"
    return None


def main():
    parser = argparse.ArgumentParser(description="Reads the project's mandate; never writes, extends or renews it. "
                                     "Exits 0 when one is live for the folder, 1 when none is, 64 usage.")
    parser.add_argument("folder", type=Path)
    try:
        args = parser.parse_args()
    except SystemExit as exc:
        return 64 if exc.code else 0
    result = report(args.folder)
    sys.stdout.buffer.write(encoded(result))
    return 0 if result["status"] == "LIVE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
