---
name: deterministic-skill-generator-primary
type: primary
---

# Primary

## Objective

Compile a reviewed workflow spec into a sealed, executable skill whose mandatory evals pass with no coverage gaps.

## Required Inputs

- The task to automate, or a `spec.json` plus its resources in one folder.
- Which steps are mechanical and which need judgment (checkpoints).
- Whether trusted extension code is needed (`--allow-code`).

## Process

1. Self-evaluate: `bash scripts/check.sh` must end `check-deterministic-skill-generator: OK`.
2. Design: inputs, mechanics, judgments and literal oracles; start from the closest example.
3. Iterate with `python3 scripts/generate.py check /path/spec.json` until it reports no errors.
4. Build with `python3 scripts/generate.py build /path/spec.json --out /path/new-skill`.
5. Inspect `build-proof.json`: `behavioral_selftest.coverage.gaps` must be `[]`.

## Output

The sealed package path, its `build-proof.json` status and coverage, pending judgments, and every unobserved check marked `NOT_EXECUTED`, with evidence tags.
