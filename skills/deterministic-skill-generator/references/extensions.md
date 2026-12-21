# Prepared-mechanics extensions

## When to add code

Use `select`, `assert`, `render` and `copy` when they express the operation. Add `code` for a mechanical transformation they do not cover: computation, parsing a format, cross-validation or document conversion. Wording or opinion stays a `checkpoint`; do not hide model calls inside an extension to call them deterministic. [DOC]

Before building, review the program and freeze its resources. Record in a versioned reference under `references/` its responsibility, dependencies, effects, limits, oracles and reviewer, and name it in the step's required `review` field (it must be a declared resource and not the program itself; see `examples/receipt/references/source-proof-review.md`). The runtime checks hashes and contracts; it does not infer that a review took place or that a hashed program is safe. [CODE]

## Executable protocol

A `code` step declares `program`, `runtime`, `context`, `response_schema`, `timeout` and `review`, besides `id`, `action` and `needs`. `program` must be an inventoried resource. `runtime` is `python`, `node` or `bash`; `timeout` is an integer from 1 to 300 seconds. [DOC]

The program receives on stdin a JSON object with the keys declared in `context`, resolved from the input or ancestors. It must write exactly one valid JSON value to stdout and exit 0. The runtime rejects empty output, invalid JSON, duplicate/non-finite JSON keys and responses outside the schema. A non-zero exit, timeout or missing interpreter blocks execution; stdout that is not JSON fails as `Code failed: <id> printed non-JSON stdout`. Python extensions run with `python3 -I` (no user site-packages; a sibling module cannot shadow the stdlib, so sibling imports need an explicit `sys.path` entry). Extension stderr goes to the operator console; it never enters results or error fingerprints. Reserve it for diagnostics and include no secrets. Bound untrusted input that reaches stdin with `maxLength`/`maxItems` in `input_schema`. [CODE]

Example of an own Python program that sums already-validated integers:

```python
import json
import sys

payload = json.load(sys.stdin)
print(json.dumps({"total": sum(payload["values"])}, sort_keys=True, allow_nan=False))
```

Example of the step that uses it:

```json
{
  "id": "sumar",
  "action": "code",
  "needs": [],
  "program": "extensions/sumar.py",
  "runtime": "python",
  "context": {"values": "input.values"},
  "response_schema": {
    "type": "object",
    "properties": {"total": {"type": "integer"}},
    "required": ["total"],
    "additionalProperties": false
  },
  "timeout": 5,
  "review": "references/sumar-review.md",
  "output": "artifacts/total.json"
}
```

`input_schema` must require `values` as an array of integers. Concrete case: input `{"values":[2,5,-1]}` and assertion `{"ref":"state.steps.sumar.total","equals":6}`. Add a negative for non-integer data and verify the input fails before the program starts. A test that only looks for the `total` key does not prove the sum. [DOC]

Technical authorization for code is requested at two moments, with different values:

```bash
python3 scripts/generate.py build /path/project/spec.json --out /path/packages/my-skill --allow-code
```

At build, `--allow-code` is a boolean author opt-in (the output folder name must equal spec `name`); build passes the package hash to its selftests and prints `package_sha256`. `generate.py compile` is a debugging primitive that verifies nothing; do not use it to produce a package. Then, from the child, read the hash from `run.py verify` and pass it:

```bash
python3 scripts/run.py verify
python3 scripts/run.py selftest --allow-code <package_sha256>
python3 scripts/run.py run --input /path/input.json --out /path/results/run-v1 --allow-code <package_sha256>
```

Any other value blocks (`Trusted code requires --allow-code <package_sha256> ...`). An edited extension with a regenerated manifest changes the hash, so a habitual flag cannot run unreviewed code. `context` can also run code steps that precede the checkpoint and requires the same value. Do not pass the hash out of habit: first read the pinned program and its review record, check its effects and the authorization of the engagement. [CODE]

## Trust boundary and determinism

The extension is **trusted local code, not a sandbox**. It runs in a temporary cwd, with a reduced environment and no shell-command interpolation from data; it can still use the network, open absolute paths, spawn processes or write outside the cwd if the program does so. The timeout bounds the wait on the direct process; it is not claimed to contain every effect of a hostile program. [DOC]

To preserve replay, avoid clocks, randomness, live network, unpinned directory order and implicit host dependencies. Use versioned local resources and sort results. External dependencies of an extension must be provisioned and verified explicitly; if missing, fail. The stdlib core does not guarantee that an arbitrary extension is portable or deterministic.

If a parser outside stdlib is needed, specify version, provisioning and independent testing. Do not silently install dependencies or download data during `run`. Source data is never concatenated into a command or evaluated as code.

## Gate to incorporate an extension

1. Review of the program and its effects, by someone other than its author when the risk warrants.
2. A positive fixture with a literal result and negatives that demonstrate the contract.
3. Two runs with the same input produce the same bytes.
4. A program/resource change produces a new version and makes earlier decisions stale.
5. Test outside the repo and check of the declared interpreters/dependencies.
6. Record of limits: which results are proven and what still needs judgment or a future tool. [DOC]

A Go for one specific extension does not authorize other extensions, tools, external effects or editorial approval.
