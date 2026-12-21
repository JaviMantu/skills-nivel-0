#!/usr/bin/env python3
"""Maintainer command: freeze an inspected generator and install only identical/new copies."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
# Works under `python3 -I`, which drops the script folder from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import os
from runtime import ENGINE_SCOPE, atomic_write, encoded, manifest, require, tree, verify, zip_tree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freeze", "install", "package"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        if args.command == "freeze":
            # Seal only the engine; the host face (SKILL.md, agents/, evals/, ...) stays editable.
            files = {n: b for n, b in tree(root).items() if n.startswith(ENGINE_SCOPE)}
            junk = [n for n in files if "__pycache__" in n or n.endswith(".pyc")
                    or n.rsplit("/", 1)[-1] in (".DS_Store", "Thumbs.db", "desktop.ini")
                    or n.rsplit("/", 1)[-1].startswith("._")]
            require(not junk, "Remove generated or OS files before freezing: " + ", ".join(sorted(junk)[:20]))
            target = root / "manifest.json"
            previous = target.read_bytes() if target.exists() else None
            def write(data):
                stage = root / ".manifest.json.tmp"
                stage.write_bytes(data)
                os.replace(stage, target)
            write(encoded(manifest(files, "skill-generator")))
            try:
                # A seal is only issued to an engine that passes its own self-evaluation.
                from generate import self_evaluate
                proof = self_evaluate()
            except Exception:
                if previous is None:
                    target.unlink()
                else:
                    write(previous)
                raise
            result = {"status": "FROZEN", "members": len(files), "self_evaluation": proof["status"],
                      "known_bad_rejected": len(proof["known_bad"])}
        elif args.command == "package":
            require(args.out is not None, "package requires --out")
            # Same bar as freeze: no archive leaves an engine that fails its own evals.
            from generate import self_evaluate
            proof = self_evaluate()
            result = {**zip_tree(root, args.out, "deterministic-skill-generator"),
                      "self_evaluation": proof["status"], "known_bad_rejected": len(proof["known_bad"]),
                      "install_warnings": proof["installability"]["generator_warnings"]}
        else:
            require(args.out is not None, "install requires --out")
            verify(root)
            files = tree(root)
            atomic_write(args.out, files, protected=(root,))
            require(tree(args.out) == files, "Installation readback mismatch")
            result = {"status": "INSTALLED_IDENTICAL", "members": len(files)}
        sys.stdout.buffer.write(encoded(result))
        return 0
    except (ValueError, OSError, TypeError, KeyError, IndexError) as exc:
        sys.stdout.buffer.write(encoded({"status": "ERROR", "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
