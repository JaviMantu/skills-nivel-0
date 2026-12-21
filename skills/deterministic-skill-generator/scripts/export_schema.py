#!/usr/bin/env python3
"""Maintainer exporter for the structural JSON Schema; runtime also checks graph/refs."""
import json
from pathlib import Path


def object_schema(properties, required=None):
    return {"type": "object", "properties": properties,
            "required": list(properties) if required is None else required,
            "additionalProperties": False}


def build():
    text = {"type": "string", "minLength": 1}
    name = {"type": "string", "pattern": "^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$", "maxLength": 63}
    strings = {"type": "array", "items": text, "uniqueItems": True}
    mapping = {"type": "object", "additionalProperties": text}
    # Input/response schemas implement a documented closed subset, checked by schema_check.
    data_schema = {"type": "object", "required": ["type"], "properties": {
        "type": {"enum": ["object", "array", "string", "integer", "number", "boolean", "null"]},
        "properties": {"type": "object"}, "required": strings,
        "additionalProperties": {"const": False}, "items": {"type": "object"},
        "enum": {"type": "array", "minItems": 1}, "minLength": {"type": "integer", "minimum": 0},
        "minItems": {"type": "integer", "minimum": 0}, "maxLength": {"type": "integer", "minimum": 0},
        "maxItems": {"type": "integer", "minimum": 0}, "minimum": {"type": "number"},
        "maximum": {"type": "number"}, "description": {"type": "string"}, "title": {"type": "string"}},
        "additionalProperties": False}
    actions = []
    definitions = {
        "select": ({"from": text, "fields": {**mapping, "minProperties": 1}, "many": {"type": "boolean"}}, ["from", "fields"]),
        "assert": ({"left": text, "op": {"enum": ["equals", "not-empty", "contains"]}, "right": {}}, ["left", "op"]),
        "render": ({"template": text, "format": {"enum": ["markdown", "html", "text"]}}, ["template", "format"]),
        "copy": ({"resource": text}, ["resource"]),
        "checkpoint": ({"prompt": text, "context": mapping, "response_schema": data_schema,
                        "rubric": {"type": "array", "minItems": 2, "uniqueItems": True,
                                   "items": {"type": "string", "minLength": 8, "maxLength": 300}},
                        "critical": {"type": "boolean"}}, ["prompt", "context", "response_schema"]),
        "approval": ({"approve": {"type": "string", "pattern": "^artifacts/"}, "prompt": text}, ["approve", "prompt"]),
        "code": ({"program": text, "runtime": {"enum": ["python", "node", "bash"]}, "context": mapping,
                  "response_schema": data_schema, "timeout": {"type": "integer", "minimum": 1, "maximum": 300},
                  "review": {"type": "string", "pattern": "^references/"}},
                 ["program", "runtime", "context", "response_schema", "timeout", "review"])}
    for action, (props, req) in definitions.items():
        actions.append(object_schema({"id": name, "action": {"const": action}, "needs": strings,
                                      "output": {"type": "string", "pattern": "^artifacts/[^\\\\:]+$"}, **props},
                                     ["id", "action", "needs", *req]))
    case = object_schema({"name": name, "input": {}, "responses": {"type": "array"},
                          "expect_status": {"enum": ["COMPLETE", "WAITING_FOR_JUDGMENT", "WAITING_FOR_APPROVAL", "ERROR"]},
                          "assertions": {"type": "array", "items": object_schema({"ref": text, "equals": {}})},
                          "error_contains": {"type": "string", "minLength": 8}}, ["name", "input", "responses", "expect_status", "assertions"])
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "Deterministic Skill Spec formats 2 and 3 (structural; runtime adds graph, schema-subset and resource "
                     "checks, and in format 3 requires rubric and critical on every checkpoint and allows approval steps)",
            **object_schema({"format": {"type": "integer", "enum": [2, 3]}, "name": name,
                "version": {"type": "string", "pattern": "^\\d+\\.\\d+\\.\\d+$"},
                "description": {"type": "string", "minLength": 80, "maxLength": 200, "pattern": "^[^<>]*$"},
                "purpose": {"type": "string", "minLength": 1, "maxLength": 4000},
                "activation": object_schema({k: {**strings, "minItems": 3, "items": {**text, "maxLength": 500}}
                                             for k in ("should_trigger", "should_not_trigger")}),
                "input_schema": data_schema, "resources": strings,
                "steps": {"type": "array", "minItems": 1, "items": {"oneOf": actions}},
                "cases": {"type": "array", "minItems": 1, "items": case}})}


def build_ledger():
    """Intake ledger (documentation of what scripts/intake.py check_ledger enforces)."""
    text = {"type": "string", "minLength": 1}
    sha = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
    answer = object_schema({"state": {"enum": ["answered", "unknown", "not-applicable"]},
                            "basis": {"enum": ["user", "document", "assumption", None]}, "value": {}})
    evidence = object_schema({"file": {"type": "string", "pattern": "^evidence/"}, "sha256": sha, "note": {"type": "string"}})
    contradiction = object_schema({"id": text, "between": {"type": "array", "items": text, "minItems": 1},
                                   "note": {"type": "string"}, "resolution": {"type": ["string", "null"]}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "Deterministic Skill Generator intake ledger format 1 (runtime adds per-question kinds and gaps)",
            **object_schema({"format": {"const": 1}, "kind": {"const": "dsg-intake-ledger"}, "bank_sha256": sha,
                             "answers": {"type": "object", "additionalProperties": answer},
                             "evidence": {"type": "object", "additionalProperties": {"type": "array", "items": evidence}},
                             "contradictions": {"type": "array", "items": contradiction},
                             "playback_confirmed": {"oneOf": [sha, {"type": "null"}]},
                             "history": {"type": "array", "items": {"type": "object"}}})}


if __name__ == "__main__":
    import sys
    root = Path(__file__).resolve().parents[1]
    targets = {root / "schemas/spec.schema.json": build(), root / "schemas/intake-ledger.schema.json": build_ledger()}
    if sys.argv[1:] == ["--check"]:
        for target, schema in targets.items():
            text = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
            # Drift gate: each published schema must be exactly what this exporter produces.
            if not target.is_file() or target.read_text(encoding="utf-8") != text:
                print("FAIL schemas/%s drifted from export_schema.py; run it and re-freeze" % target.name)
                sys.exit(1)
        print("schema: OK")
    elif sys.argv[1:]:
        sys.exit("usage: export_schema.py [--check]")
    else:
        for target, schema in targets.items():
            target.parent.mkdir(exist_ok=True)
            target.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
