#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def load_input(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    return data


def text(item: dict[str, Any], key: str) -> str:
    value = item.get(key)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{key} must be text")
    return (value or "").strip()


def entries(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    items = data.get(key, [])
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError(f"{key} must be a list of objects")
    ids = [text(item, "id") for item in items]
    if "" in ids or len(set(ids)) != len(ids):
        raise ValueError(f"every item in {key} needs its own id")
    return items


def cited_ids(claim: dict[str, Any]) -> set[str]:
    ids = claim.get("source_ids", [])
    if not isinstance(ids, list) or not all(isinstance(sid, str) for sid in ids):
        raise ValueError("source_ids must be a list of text ids")
    return {sid.strip() for sid in ids}


def verified_sources(data: dict[str, Any]) -> dict[str, str]:
    verified = {}
    for source in entries(data, "sources"):
        if not isinstance(source.get("verified", False), bool):
            raise ValueError("verified must be true or false")
        if source.get("verified"):
            verified[text(source, "id")] = text(source, "authority")
    return verified


def plan(data: dict[str, Any]) -> dict[str, Any]:
    fields = {key: text(data, key) for key in ("topic", "purpose", "observable_outcome")}
    missing = [key for key, value in fields.items() if not value]
    return {
        "schema": "learning-plan-v1",
        "status": "coverage_gap" if missing else "planned",
        **fields,
        "missing": missing,
        "phases": ["frame", "research", "retrieve", "transfer", "review"],
    }


def audit(data: dict[str, Any]) -> dict[str, Any]:
    verified = verified_sources(data)
    results = []
    for claim in entries(data, "claims"):
        valid = cited_ids(claim) & verified.keys()
        results.append({
            "id": text(claim, "id"),
            "status": "supported" if valid else "coverage_gap",
            "verified_source_ids": sorted(valid),
        })
    return {"schema": "evidence-audit-v1", "claims": sorted(results, key=lambda x: x["id"])}


def triangulate(data: dict[str, Any]) -> dict[str, Any]:
    groups: dict[str, list[str]] = {}
    verified = verified_sources(data)
    for source_id, authority in verified.items():
        if authority:
            groups.setdefault(authority, []).append(source_id)
    normalized = {key: sorted(values) for key, values in sorted(groups.items())}
    return {
        "schema": "source-diversity-v1",
        "authority_groups": normalized,
        "without_authority": sorted(sid for sid, authority in verified.items() if not authority),
        "status": "sufficient" if len(normalized) >= 2 else "coverage_gap",
    }


def safe_output_path(raw: str, cwd: Path) -> Path:
    candidate = (cwd / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
    root = cwd.resolve()
    if root not in candidate.parents:
        raise ValueError("output must be a file inside the current working directory")
    return candidate


def atomic_write(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic, offline helpers for learning plans and evidence audits.")
    parser.add_argument("command", choices=("plan", "audit", "triangulate", "track"))
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output")
    args = parser.parse_args()
    data = load_input(args.input)
    if args.command == "plan":
        result = plan(data)
    elif args.command == "audit":
        result = audit(data)
    elif args.command == "triangulate":
        result = triangulate(data)
    else:
        if not args.output:
            raise SystemExit("track requires an explicit --output")
        result = {"schema": "learning-state-v1", "plan": plan(data), "audit": audit(data)}
    payload = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = safe_output_path(args.output, Path.cwd())
        if target.exists() and target.samefile(args.input):
            raise ValueError("output must not replace the input file")
        atomic_write(target, payload)
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RecursionError) as error:
        raise SystemExit(f"error: {error}")
