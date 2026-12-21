# Spec format 3

Format 2 still builds unchanged. Format 3 adds what a judge and a person need ([example](../examples/approved-brief/spec.json)):

- Every `checkpoint` carries `rubric` (at least two distinct criteria a judge scores 1 to 5) and `critical` (true when a wrong answer would harm a figure, a source or security). The child ships them in `evals/judgment.json` with the thresholds every judgment eval must meet: 5 runs per case; a case passes with mean at least 4 and at least 4 of 5 approved; with 3 or 4 of 5 approved, 5 more runs decide and it passes with mean at least 4 and at least 8 of 10; the suite passes with at least 90% of cases; a critical case needs 5 of 5 in the first five; a judge whose agreement with human anchors is under 0.8 is not used. The generator never runs these evals: `status` stays `NOT_RUN` until a test generator reports. [CODE]
- An `approval` step closes a person's decision on exact bytes: its response is `{approved, sha256, date}` with an author of kind `human` (or `synthetic-test` in fixtures); `state.human_approval` and `run-receipt.json` list each approval. [CODE]

Every child, in either format, ships one check per step, `scripts/check_<nn>_<id>.py` (nn is the step's position, from 01): run on a finished run folder (`--result <dir>`, plus `--input` when an assert reads the input), it exits 0 PASS, 1 FAIL, 2 NOT_RUN or 64 usage; a checkpoint's check prints `REVIEW` when the answer fits its schema, because its judgment belongs to a judge. [CODE]

`build --test-plan test-plan.json` binds the build to tests designed before it: the plan's `spec_sha256` must be the sha256 of this spec.json, and `build-proof.json` records `test_plan` (`sha256`, `spec_sha256`). A plan for another spec stops the build. [CODE]
