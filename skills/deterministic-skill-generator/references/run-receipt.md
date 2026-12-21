# Run receipt, assert red-proof and verifier proposal

Three pieces of one pattern: every build proves its asserts can fail, every run leaves a receipt, and every built skill proposes a second skill that verifies it. All three are plain JSON with no brand, host or provider field. [CODE]

## Assert red-proof (build)

`generate.py build` runs the first `COMPLETE` case with its fixture answers before the behavioral selftest; that run is the **output example**. For each `assert` step it copies the example, replaces the value at the step's `left` with its **hollow** mutant and evaluates the assert again:

| Value | Hollow mutant |
|---|---|
| non-empty string, list, object | `""`, `[]`, `{}` |
| empty string, list, object | `"dsg-mutant"`, `["dsg-mutant"]`, `{"dsg-mutant": true}` |
| number | `0`, or `1` when it was `0` |
| boolean | its negation |
| `null` | `"dsg-mutant"` |

An assert that still passes checks nothing (for example `contains` with `right: ""` on a string). The build stops with `vacuous-assert: step <id> ...`, prints `"code": "vacuous-assert"` and exits **4**. Every killed assert is recorded in `build-proof.json` as `assert_red_proof: [{"step", "mutant": "hollow:<left>", "result": "KILLED"}]`. If the example run does not complete, each assert is recorded `NOT_EXECUTED` and the selftest that follows names the failure. Scope, measured: `equals` and `not-empty` never survive hollowing, and `contains` survives only with `right: ""` on a non-empty string, which anchored coverage also rejects. The red-proof does not add a guarantee coverage lacks; it names that defect for what it is, before the selftest, on the real output example, and records the kill in the build proof. [CODE]

## Run receipt (every generated skill)

`scripts/run.py run --out <dir>` writes `run-receipt.json` next to `state.json`, inside the packet that `manifest.json` covers. It is written on `COMPLETE`, on `WAITING_FOR_JUDGMENT` and on `ERROR` (an ERROR packet holds only `state.json` and the receipt, never artifacts). A package that fails `verify`, or input or decisions that are not valid JSON, write nothing. Destinations are immutable, an ERROR packet included: retry a failed run with a new `--out`. [CODE]

```json
{
  "format": 1,
  "kind": "run-receipt",
  "skill": "<spec.name>",
  "version": "<spec.version>",
  "engine": "<generator version>",
  "package_sha256": "<sha256 of the package manifest>",
  "input_sha256": "<sha256 of the canonical input>",
  "status": "COMPLETE | WAITING_FOR_JUDGMENT | ERROR",
  "verdict": "PASS | FAIL | NOT_EXECUTED",
  "outputs": [{"path": "artifacts/...", "sha256": "...", "bytes": 0}],
  "assertions": [{"step": "<id>", "left": "<ref>", "op": "equals | not-empty | contains", "right": "<if any>",
                  "result": "PASS | FAIL | NOT_EXECUTED"}],
  "error": null,
  "human_approval": null
}
```

- `verdict`: `PASS` when the run completed; `FAIL` on any error (an assert that failed, bad input, a code step that failed); `NOT_EXECUTED` while a checkpoint waits for judgment.
- `assertions[].result`: `PASS` when the step ran, `FAIL` for the assert named by the error, `NOT_EXECUTED` for every assert the run did not reach.
- `outputs`: only `artifacts/` files, sorted by path. A verifier recomputes each `sha256` from the file.
- `outputs[].sha256` is over the raw file bytes; `package_sha256` and `input_sha256` are over canonical JSON (sorted keys, UTF-8, no NaN). The receipt never claims that a judgment is right or that a human approved. [CODE]

Every child selftest builds the receipt of each case and fails if its verdict or assertion results disagree with the case outcome. [CODE]

## Verifier proposal

`generate.py propose-verifier <built-skill> --out <dir>` reads a `BUILT_VERIFIED` package and writes, without overwriting:

- `<dir>/verifier-proposal.json`, `format: 1`, `kind: verifier-proposal`: `subject` (name, version, `package_sha256`), `verifier.name` (`verify-<name>`), `outputs` (path, step, action, `type`: markdown, html, text, json or bytes), `gates` (`verify`, `selftest` with `--allow-code <sha>` when the skill has code, and the `run-receipt.json` checks), `assertions` (each assert step), `assert_red_proof` (from the build proof), `examples` (the spec cases with inputs, fixture answers and oracles) and `human_approval: null`.
- `<dir>/intake-verify-<name>/`: an intake ledger for the verifier. What the build knows is prefilled with basis `document` and the proposal as evidence (purpose, name, triggers, near-misses, mechanics, no judgments, `mechanics-only`); when the subject has no code step, the receipt of the example run is the input example. The three minds, the output example, the oracles, risks and authority stay unanswered: the person gives them, and the playback confirms the prefilled answers too.

`build` ends with `"next": "propose-verifier: ..."`. Continue the verifier like any intake: `intake.py next --ledger <dir>/intake-verify-<name>`. [CODE]

## Approvals in format 3

`human_approval` stays `null` unless the workflow has `approval` steps; then it lists each one: `step`, `artifact`, `sha256` of the approved bytes, `date` and `author` (`human`, or `synthetic-test` in fixtures). It records who signed which bytes; it never says the content is right. [CODE]
