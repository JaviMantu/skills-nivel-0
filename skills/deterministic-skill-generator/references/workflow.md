# Stage workflow

Ten steps, each with an owner, an output in its own folder of the work folder and a check, `scripts/check_<nn>_<id>.py --work <work>` (exit 0 PASS, 1 FAIL, 2 NOT_RUN, 64 usage). A step is done when its check exits 0, never on assertion. Load this file one section at a time: the section of the step you are on. `references/graph.json` links each check to its stage. [CODE]

`python3 scripts/next.py --work <work>` runs the checks in order and prints one JSON object: the first open `step`, its `owner`, `why`, and in `next` the command or the record that closes it. With `--do` it also does what code owns: it opens the ledger, drafts the spec, builds, runs the planned cases, writes the CI report and packages. With a live mandate it passes the playback and the spec ([mandate](mandate.md)). `--allow-code` says that you read every program of the spec. A rebuilt package or zip leaves the old one in `superseded/`. It never signs, and never replaces what a person signed. Exit 0 all ten closed, 1 one open, 64 usage. [CODE]

```
<work>/
  01-self-evaluate/passed.json                               02-intent/ledger/
  03-spec/spec.json + resources                              05-test-plan/test-plan.json
  06-build/<name>/         07-ci/test-report.json            08-deliver/<name>.zip
  09-feedback/feedback.json                                  approvals/02_playback.json (mandate), 04_approve_spec.json, 10_accept.json
```

An approval is `{author, date, sha256}` of the exact file approved; any later edit makes it stale. A user who arrives with a reviewed `spec.json` copies it into `03-spec/` and enters at step 3. A failed check returns to the step that owns the failing field. [DOC]

## 1 · Self-evaluate

`bash scripts/check.sh` runs `generate.py verify` (engine integrity), `export_schema.py --check` (published schemas match the code) and `generate.py selftest`: each example builds twice identically, a sealed intake demo runs from ledger to `BUILT_VERIFIED`, a format 3 child runs every step check (an edited output fails two of them, a model's approval is refused), the pilot run of steps 3 to 10 passes and six known-bad runs fail their check, 93 known-bad fixtures fail, frontmatter reads as YAML reads it, install warnings fire, `installed` and `siblings` name stale copies and drift, the generator passes the install gate, and `tests/test_*.py` pass: the three examples against the auditor (skipped and said when `audita-determinismo` is not next to this skill), mandate, families, `next.py` and relative work folders. `next.py` keeps the PASS in `01-self-evaluate/passed.json` and runs the gate again when the generator or Python changes. If a hook blocks `bash <script>`, run its three steps one by one. Never rewrite the manifest to silence a failure ([recovery](recovery.md)). [CODE]

## 2 · Intent

`python3 scripts/intake.py init --ledger <work>/02-intent/ledger`, then `answers --from <file>` with everything the person already said or their files show, in one call. Loop what is left: `next` (at most 3 asks per turn), `answer` (basis `user`, `document` or `assumption`), `evidence --file`, `contradiction` and `resolve`. At `PLAYBACK`, render `playback`, read it back, and `confirm --sha256` only if the person agrees with every line; a later change makes it stale. The intake asks for three minds (what the requester wants and wrongly believes, what the executing model will not see, who reads the result) because a skill fails when its author assumes a reader knows what only the author knows ([intake](intake.md), [theory of mind](theory-of-mind.md)). `status` refuses missing or unknown answers, changed evidence, more than 30% assumptions (without a mandate), unresolved contradictions and an unconfirmed playback. `DEMOTED` means the need is a checklist: say so and do not build. Role: interviewer. [CODE]

## 3 · Spec

`intake.py procedure --ledger … --out procedure.md` first: pick the lowest rung that meets the oracles and remove busywork before scripting it ([procedure](procedure.md)). Then `intake.py to-spec --ledger … --out <work>/03-spec` writes the mechanical fields and leaves `TODO(judgment)` markers listed in `todo.json`; write the resources and run `intake.py fill --spec … --judgments j.json`. Without intake, write the spec from [pattern](pattern.md) and the closest example (`examples/approved-brief` for format 3 with an approval; `examples/brief`, `examples/receipt`, `examples/theory-of-mind-review`). Format 3 gives every checkpoint a `rubric` and `critical`. Role: spec-author. [CODE]

## 4 · Approve the spec

The person reads steps, owners, cases and rubrics, and writes `approvals/04_approve_spec.json`. Under a live mandate `next.py --do` writes a `passed_under_mandate` record there instead, unless a step declares an effect that only a person allows ([mandate](mandate.md)). Tests in step 5 come from this approved spec, so the build never shapes its own tests. [DOC]

## 5 · Test plan

Designed by whoever did not write the spec (the test generator or a separate reviewer), from the spec alone: cases per step, an output mutant per finding code (a mutant touching a figure, a source or security is critical; one critical survivor fails), activation evals (clear 3 of 3, frontier 2 of 3 on at least 90% of cases) and judgment evals with the thresholds in each child's `evals/judgment.json`. Minimum fields: `format: 1`, `kind: test-plan`, `spec_sha256`, `cases` with the `steps` each covers. A case with `input`, `expect_status`, `assertions` or `error_contains`, and `responses` runs as written; a case with only a name runs the case of the spec with that name. Role: eval-designer. [DOC]

## 6 · Build

`generate.py build` compiles twice and compares every byte, red-proofs every assert against a hollowed copy of the output example (a vacuous one, or one that errors instead of failing, stops the build with `vacuous-assert`, exit 4), runs selftest and replay with an isolated interpreter from a foreign cwd, enforces coverage and zip determinism, binds `--test-plan` (a plan for another spec stops it), then writes. A coverage gap blocks like a failure. Note `package_sha256`: a child with code runs only with `--allow-code <package_sha256>`; pass `--allow-code` to build only after reviewing your own code. [CODE]

## 7 · CI

The check runs the child's `run.py verify` and `run.py selftest`, then reads `07-ci/test-report.json` (`package_sha256`, `plan_sha256`, `verdict`); without it the check exits 2. A child with code runs only when its files are the ones that `build --allow-code` proved; otherwise the check fails and asks for a review and a new build. `next.py --do` writes the report: one row per planned case, `NOT_EXECUTED` when it has nothing to run, and `PASS` only when every row passes. It does not run output mutants. Each child step has its own check, `scripts/check_<nn>_<id>.py --result <run>` inside the child; a checkpoint's check prints REVIEW because a judge scores it. Roles: red-team, grader; they never edit what they judge. [CODE]

## 8 · Deliver

`python3 <work>/06-build/<name>/scripts/run.py package --out <work>/08-deliver/<name>.zip` (same input, same SHA-256). The check packages again and compares bytes, and runs `install-check`. After any upload or copy, `generate.py installed <name> --reference <zip>` must print `ALL_IDENTICAL` ([hosts](hosts.md)). Then `generate.py propose-verifier <work>/06-build/<name> --out <dir>` drafts the intake of `verify-<name>` ([run receipt](run-receipt.md)). [CODE]

## 9 · Feedback

Each piece of feedback becomes a failing case first, then a fix and a rebuild from step 3, recorded as `{failure_id, round, failing_case, fixed}`. Rounds on one failure are consecutive; a fourth stops the loop and goes to the person with what was tried. Wow-next upgrades become later, separately tested versions. [DOC]

## 10 · Accept

The person accepts the exact zip in `approvals/10_accept.json` when it is a wow. When something passed under a mandate, the check prints `TO_SIGN` and the same signature carries `to_sign_sha256`. Say what no check can judge: whether each rubric names what matters and whether the skill is worth using. [DOC]

Roles are prompts in `agents/` (host face), least privilege: the interviewer never writes the spec, the spec-author never answers for the user, the red-team and grader never edit the skill they judge. A host without subagents runs the roles one after another and says so in its report. [DOC]
