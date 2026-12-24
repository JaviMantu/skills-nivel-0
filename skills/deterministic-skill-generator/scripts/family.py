#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import os
import re
import tempfile

from runtime import digest, keys, loads, relative, require, safe_name

HASH = 12
NOTE = "from family.json"


def load(source):
    data = loads(source.read_bytes())
    keys(data, ("blocks", "skills"))
    require(isinstance(data["blocks"], dict) and data["blocks"], "blocks maps each name to its text")
    require(isinstance(data["skills"], dict) and data["skills"], "skills maps each folder to the blocks it uses")
    blocks = {}
    for name, value in data["blocks"].items():
        safe_name(name)
        text = "\n".join(value) if isinstance(value, list) and all(isinstance(x, str) for x in value) else value
        require(isinstance(text, str) and text.strip() and "\r" not in text, "block %s is an empty text or not a text" % name)
        require("<!-- shared:" not in text and "<!-- /shared:" not in text, "block %s holds a mark inside its text" % name)
        blocks[name] = text
    for folder, used in data["skills"].items():
        require(isinstance(used, list) and used and len(used) == len(set(used)), "%s lists each of its blocks once" % folder)
        require(set(used) <= set(blocks), "%s uses a block that is not in blocks: %s" % (folder, sorted(set(used) - set(blocks))))
    return blocks, data["skills"]


def skill_file(root, folder):
    relative(folder)
    target = root / folder / "SKILL.md"
    require(target.is_file() and target.resolve() == root.resolve() / folder / "SKILL.md",
            "%s has no SKILL.md inside the folder of family.json" % folder)
    return target


def state_of(body, mark, source):
    if not body.strip():
        return "STALE"
    if body == source:
        return "IN_SYNC" if mark == digest(source.encode("utf-8"))[:HASH] else "STALE"
    return "STALE" if mark == digest(body.encode("utf-8"))[:HASH] else "HAND_EDITED"


def scan(root, blocks, skills):
    rows, texts = [], {}
    for folder in sorted(skills):
        path = skill_file(root, folder)
        text = path.read_bytes().decode("utf-8")
        opened = re.findall(r"<!-- shared:(\S+)", text)
        require(sorted(opened) == sorted(skills[folder]),
                "%s marks %s and family.json says %s" % (folder, sorted(opened), sorted(skills[folder])))
        for name in sorted(skills[folder]):
            mark = re.compile(r"<!-- shared:%s ([0-9a-f]{%d})[^>\n]*-->\n(?:(.*?)\n)?<!-- /shared:%s -->" % (name, HASH, name), re.S)
            found = mark.search(text)
            require(found, "%s: write the block %s as <!-- shared:%s %s --> … <!-- /shared:%s -->" % (folder, name, name, "0" * HASH, name))
            rows.append((folder, name, state_of(found.group(2) or "", found.group(1), blocks[name])))
            fresh = "<!-- shared:%s %s %s -->\n%s\n<!-- /shared:%s -->" % (
                name, digest(blocks[name].encode("utf-8"))[:HASH], NOTE, blocks[name], name)
            text = text[:found.start()] + fresh + text[found.end():]
        texts[path] = text
    return rows, texts


def replace(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".family-", delete=False) as handle:
        handle.write(text.encode("utf-8"))
    os.chmod(handle.name, path.stat().st_mode & 0o777)
    os.replace(handle.name, path)


def show(rows, written=False):
    for folder, name, state in rows:
        advice = {"STALE": "run write", "HAND_EDITED": "copy the edited text into blocks.%s of family.json, then run write" % name}
        print("%s %s %s%s" % ("WRITTEN" if written and state == "STALE" else state, folder, name,
                              "" if written or state == "IN_SYNC" else ": " + advice[state]))


def run(command, source):
    blocks, skills = load(source)
    rows, texts = scan(source.parent, blocks, skills)
    states = {state for _, _, state in rows}
    if command == "check" or "HAND_EDITED" in states:
        show(rows)
        if command == "write":
            print("nothing written: a hand edit would be lost")
        return 0 if states == {"IN_SYNC"} else 1
    for path in sorted({skill_file(source.parent, folder) for folder, _, state in rows if state == "STALE"}):
        replace(path, texts[path])
    show(rows, written=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description="Keeps the blocks that several skills share equal to one source, family.json. "
                                     "Exits 0 in sync or written, 1 out of sync, 2 not run (unreadable or badly marked), 64 usage.")
    parser.add_argument("command", choices=("check", "write"))
    parser.add_argument("source", type=Path, metavar="family.json")
    try:
        args = parser.parse_args()
    except SystemExit as exc:
        return 64 if exc.code else 0
    try:
        return run(args.command, args.source)
    except (ValueError, OSError, TypeError) as exc:
        print("NOT_RUN %s" % exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
