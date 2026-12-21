# Executable contract · @@NAME@@

Version @@VERSION@@. `workflow.json` is this package's typed contract; `manifest.json` pins every resource and program. Never edit a compiled copy to make an old decision fit; change the source spec and rebuild.

## Steps

@@STEPS@@

Dependencies are ordered stably. A reference to another step requires a declared ancestor; cycles, missing steps and unknown keys block.

## Judgment and recovery

`python3 scripts/run.py context --input /path/input.json` prints the pending request (add `--decisions /path/decisions.json` when earlier answers exist). A host without a shell returns only the answer; an operator with Python runs the workflow.

The decisions file is an object keyed by checkpoint, for example:

```json
{"draft": {"request_sha256": "COPY_FROM_REQUEST", "response": {"field": "value per schema"}, "author": {"kind": "model", "name": "model actually used"}}}
```

This shows the shape only; use the real checkpoint ID, schema and hash. Keep decisions outside the package. `model`, `human` and `synthetic-test` record declared provenance, not authentication or approval. The runtime checks shape, not semantic truth.

COMPLETE exits 0; WAITING_FOR_JUDGMENT exits 3; ERROR exits 1. Every run writes `run-receipt.json` (sha256 per output, result per assertion, verdict PASS, FAIL or NOT_EXECUTED); a failure writes only its state and that receipt, never artifacts, so retry it with a new `--out`. Destinations are immutable: an identical retry is accepted, a conflict is never overwritten. An interruption before the final rename leaves at most a `.dsg-*` scratch folder; remove only that, and only when no writer is active. Resume recomputes from inputs and decisions, never from a partial cache.

## Evals this package had to pass

`python3 scripts/run.py selftest` runs the cases in `workflow.json` (frozen copy: `evals/cases.json`) and fails unless coverage is complete: every step executed by a passing case, a bad input rejected, every assert and code step shown failing, every checkpoint shown rejecting an invalid answer, and a pause for judgment. Every passing or paused case is replayed byte-identically. Fixture answers are synthetic, never real inferences or approvals.

## Extensions

A `code` step runs only an inventoried resource, JSON over stdin/stdout, with a timeout and an output schema; it needs `--allow-code` at build and at run. No shell is built from data. It is trusted code, not a sandbox. A missing interpreter or a non-conforming result blocks.
