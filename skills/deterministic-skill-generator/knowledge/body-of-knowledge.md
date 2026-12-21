# Body of knowledge · deterministic-skill-generator

## Core idea

Design the how once and compile it; a model works only where judgment is needed. Mechanics run
as code with fixed inputs and stored decisions, so replay is byte-identical. Replay reproducibility
does not mean two fresh model inferences match. [DOC: `SKILL.md`, `references/pattern.md`]

## Key concepts

- **Spec** — `spec.json` freezes inputs, resources, steps and cases; unrecognized keys are rejected. [DOC: `references/pattern.md`]
- **Mechanics vs judgment** — `select`, `assert`, `render`, `copy` and `code` are mechanical; `checkpoint` emits a judgment request and validates the supplied answer's shape, never its truth. [DOC: `references/pattern.md`]
- **Mandatory evals** — every compiled skill needs a COMPLETE case with a result oracle, an ERROR case, a bad-input case, a failing case per assert/code step and an invalid-judgment case per checkpoint; a coverage gap blocks the build. [DOC: `references/pattern.md`]
- **Self-evaluation** — `generate.py verify` checks engine integrity and `generate.py selftest` requires every known-bad spec in `tests/negative-specs.json` to fail. [CÓDIGO: `scripts/check.sh`]
- **Seal** — `manifest.json` seals `scripts/`, `assets/`, `schemas/`, `examples/`, `references/` and `tests/`; the host face (SKILL.md, `agents/`, `evals/`) may be adapted. [DOC: `SKILL.md`]

## Anti-patterns

- Status-only oracles: asserting that a run is COMPLETE without asserting on its results. [DOC: `references/pattern.md`]
- Closing a coverage gap by deleting the step or gate instead of adding the case. [DOC: `references/recovery.md`]
- Rewriting the manifest to silence an integrity failure. [DOC: `references/recovery.md`]
- Recording a human approval or a judgment's truth on the model's behalf. [DOC: `SKILL.md`]

## Boundaries

A plain SKILL.md without executable mechanics belongs to `claude-skill-authoring`; a YAML
`skill.yaml` specification belongs to `skill-spec`. [INFERENCIA]
