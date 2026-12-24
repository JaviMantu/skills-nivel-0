---
name: deterministic-skill-generator
description: "Compiles a reviewed workflow spec into a sealed, self-testing skill that installs on any host, with an intake interview when no spec exists. Scripts do every repeatable step and model judgments become explicit checkpoints; runs replay byte-identically from stored decisions; trivial oracles and weak eval cases are refused; the result ships as a deterministic zip for ChatGPT or Claude. Use when a repeatable workflow must run the same way on any model: «make this skill deterministic», «build a skill from this spec», «design a skill and ask me what you need», «harden this skill so it self-tests», «prove it replays byte-identically», «package this skill as a zip», «crea una skill determinista», in any language. Not for prose-only skills or one-off prompts, not for a skill.yaml spec of an agent ecosystem, not for rewriting a single step (use paso-a-prompt) and not for auditing an existing skill (use audita-determinismo)."
version: 4.1.0
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
metadata:
  lineage: "native:deterministic-skill-generator"
  family: "Meta"
  triggers: "deterministic skill, compile skill from spec, build spec.json, executable skill, skill with mandatory evals, activation evals, byte-identical replay, harden skill self-evaluation, package skill zip, skill intake interview, design a skill ask me, playback validation, install check, skill upload limits, installed copies byte-identical, sibling skill drift, check per step, person approval step, judgment rubric"
---

# Deterministic Skill Generator · 4.1.0

Design the how once; compile and run the mechanics. A model works only on judgment: the interview, new logic and declared checkpoints. Scripts decide the rest. [DOC]

Start and resume with one command: `python3 scripts/next.py --work <work> --do`. It runs the checks in order and does the steps that code owns. Then it prints the first open step, `why` it is open and, in `next`, what closes it. [CODE]

**With a live mandate, continue to the end; the person signs once.** `scripts/mandate.py <work>` exits 0 when one covers the work. Playback and spec then pass as `passed_under_mandate`; step 10 lists them in `TO SIGN` with every assumption. Payments, publishing, sending, deleting for good and credentials still stop for the person ([mandate](references/mandate.md)). [CODE]

Each step has its own check, `scripts/check_*.py --work <work>`: exit 0 PASS, 1 FAIL, 2 NOT_RUN, 64 usage. An approval is `{author, date, sha256}` of the exact file; any later edit makes it stale. Load only the section of the open step in [workflow](references/workflow.md). [CODE]

Talk to the person, and write what they will read, in their language. Keys, file names, ids and codes stay in English. [DOC]

## When to use

- A repeatable workflow must run the same on any model, from a `spec.json`, loose steps or an interview.
- A skill must prove its replay, get its verifier or install on the first try; installed copies must match a package.
- Several skills share steps: `scripts/family.py` keeps one source ([family](references/family.md)).

Not for prose-only skills, one-off prompts, rewording an existing SKILL.md, general interviews or discovery workshops, or open-ended judgment.

## 1 · Self-evaluate first

Who: code. Expected inputs: none.

S: someone may have edited the generator.

P: prove that it passes its own gate; build nothing.

E: `bash scripts/check.sh` must end with `check-deterministic-skill-generator: OK`; `check_01_self_evaluate.py` exits 0.

C: if it fails, stop: a generator that fails its own evals cannot certify others. Never rewrite the manifest to silence it ([recovery](references/recovery.md)).

## 2 · Intent

Who: model, with the person. Expected inputs: {{task}} from the person (missing: ask «What should this skill do, for whom, and how will you know it worked?» and stop). {{evidence}} from a file of the person (missing: ask «Can you share one real input and one good output?» and stop).

S: the person has a task, not a spec: {{task}} and {{evidence}}. Do not write a spec from a one-line request. A reviewed `spec.json` goes to `<work>/03-spec/` and enters at step 3.

P: fill the intake ledger; you do not write the spec.

E: the ledger lands in `<work>/02-intent/ledger/`. `status` must be `COMPLETE`. `check_02_intent.py` exits 0.

C: The ledger script owns order and completeness; you own the conversation.

- First record in one call what the person said or the files show: `intake.py answers --from <file>`. Do not ask it again.
- Then `intake.py next` prints at most 3 asks: ask them plainly and stop until the person answers.
- At `PLAYBACK`, read it back and `confirm --sha256` only if the person agrees with every line.
- `DEMOTED`: a checklist is enough; do not build ([intake](references/intake.md), [theory of mind](references/theory-of-mind.md)).

## 3 · Spec

Who: model. Expected inputs: {{ledger}} from step 2 (missing and no reviewed spec: back to step 2).

S: {{ledger}} is complete, or a reviewed spec came with the request.

P: write the simplest spec that meets the oracles, in format 3; you do not build.

E: `<work>/03-spec/spec.json` and its resources; `check_03_spec.py` exits 0. It gives located errors such as `steps[3] (markdown): ...`, no build, no code.

C: use `intake.py procedure`, `to-spec` and `fill`; `fill` refuses to touch anything but a marker.

- A leftover `TODO(judgment)` fails: fill it from the ledger or ask.
- Each checkpoint has a `rubric` (≥2 criteria scored 1 to 5). It is `critical` when a wrong answer harms a figure, a source or security.
- `approval` steps sign exact bytes ([pattern](references/pattern.md), [format 3](references/format-3.md)).

## 4 · Approve the spec

Who: person. Expected inputs: {{spec}} from step 3 (missing: back to step 3).

S: the person reads {{spec}}: steps, owners, cases and rubrics.

P: approve these exact bytes or send them back; the model never approves.

E: `<work>/approvals/04_approve_spec.json` has the sha256 of the spec; `check_04_approve_spec.py` exits 0. Without it, stop; a changed spec comes back here.

C: step 5 designs the tests from the approved spec, so the build never shapes its own tests. A live mandate names no author.

## 5 · Test plan

Who: a model that did not write the spec. Expected inputs: {{approved_spec}} from step 4 (stale or missing: back to step 4).

S: nobody has built {{approved_spec}} yet.

P: design tests from the spec alone: cases per step, output mutants, judgment and activation evals.

E: `<work>/05-test-plan/test-plan.json` has `spec_sha256` and one case or more per step; `check_05_test_plan.py` exits 0.

C: a step with no observable result gets a case that proves it rejects bad input. One critical mutant survivor fails the suite ([workflow](references/workflow.md#5--test-plan)).

## 6 · Build

Who: code. Expected inputs: {{spec}} from step 4 (missing: back to step 4); {{plan}} from step 5 (missing: back to step 5).

S: a person or a mandate passed {{spec}}, and {{plan}} covers it.

P: compile, prove and write the package.

E: `generate.py build <work>/03-spec/spec.json --out <work>/06-build/<name> --test-plan <work>/05-test-plan/test-plan.json` prints `BUILT_VERIFIED`. `behavioral_selftest.coverage.gaps` must be `[]`. `check_06_build.py` exits 0.

C: A coverage gap blocks like a failure. A vacuous assert stops the build. Use `--allow-code` only after you review each program ([workflow](references/workflow.md#6--build)).

## 7 · CI

Who: code. Expected inputs: {{package}} from step 6 (missing: back to step 6); {{plan}} from step 5 (missing: back to step 5).

S: the cases of {{plan}} have not run on {{package}}.

P: run the child's selftest and every planned case on this exact package.

E: `<work>/07-ci/test-report.json` has the `verdict` PASS for this package and plan; `check_07_ci.py` exits 0. No report: exit 2, not delivered.

C: a planned case without a runnable input is `NOT_EXECUTED` and does not pass. The check of a checkpoint prints REVIEW for a judge.

## 8 · Deliver

Who: code. Expected inputs: {{package}} from step 6, with step 7 at 0 (missing: back to step 6).

S: {{package}} passed CI.

P: ship the deterministic zip and prove that it installs.

E: `<work>/08-deliver/<name>.zip` from the child's `run.py package`; `check_08_deliver.py` exits 0 (same bytes again, `install-check` passes).

C: after any copy, `generate.py installed <name> --reference <zip>` prints `ALL_IDENTICAL`. Then run `generate.py propose-verifier` ([hosts](references/hosts.md)).

## 9 · Feedback

Who: model, with the person. Expected inputs: {{feedback}} from the person after using the skill (none: go to step 10).

S: {{feedback}} says that something is not a wow yet.

P: turn each piece into a failing case first, then fix it and rebuild from step 3.

E: `<work>/09-feedback/feedback.json` has one row per round, `{failure_id, round, failing_case, fixed}`; `check_09_feedback.py` exits 0.

C: a fourth round on one failure stops: show the person what you tried. Judge with roles that did not write it (`agents/`).

## 10 · Accept

Who: person. Expected inputs: {{zip}} from step 8 (missing: back to step 8).

S: every check passed on {{zip}}, and `TO SIGN` lists what passed under a mandate.

P: accept the delivered bytes when they are a wow; this skill never approves its own work.

E: `<work>/approvals/10_accept.json` has the sha256 of the zip and, with a list, `to_sign_sha256`; `check_10_accept.py` exits 0.

C: say what checks cannot judge: whether each rubric names what matters, and whether the skill is worth using.

## What every generated skill inherits

| Guarantee | Enforced by |
|---|---|
| Triggering description (what + when, no `<>`), ≥3 should / ≥3 should-not activation queries in `evals/trigger-evals.json` | spec validation |
| Result oracles on real results, specific error oracles (≥8 chars); no `TODO(judgment)` left | spec validation |
| One check per step with an owner (model, person, code); format 3 rubrics, flags and thresholds; approvals bound to exact bytes, never by a model | compiler + runtime |
| Every checkpoint has a context; no prompt asks for memory the executing model lacks | spec validation ([theory of mind](references/theory-of-mind.md)) |
| Every step executed; every assert and code step shown failing; every checkpoint and approval rejecting bad input; a pause case | anchored coverage |
| Every assert fails cleanly on a hollowed output (`vacuous-assert`, exit 4); every verified run writes `run-receipt.json` | build + runtime ([run receipt](references/run-receipt.md)) |
| Two identical compilations, selftests, replays and zips | build |
| Code runs only with the hash of the reviewed package, isolated interpreter, documented review | runtime + spec validation |
| Installs on the first try on Claude (Code, apps, API) and OpenAI (ChatGPT, Codex, API) | `install_check` ([install](references/install.md)) |

## Any model, any host

Python 3.9+ stdlib only, no network, works under `python3 -I`. A host without code execution can interview and answer `request.json`; it reports checks as `NOT_EXECUTED`.

- Package this skill: `python3 scripts/release.py package --out <zip>`. Before an upload: `generate.py install-check <folder-or-zip>`.
- Shared engines: `generate.py siblings A B` ([hosts](references/hosts.md)).
- `manifest.json` seals the engine. Hosts may adapt only SKILL.md, `agents/`, `evals/`, `knowledge/` and `prompts/`. [CODE]

## Contract

- **Input:** a task to automate (intake runs first), or `spec.json` (format 2 or 3) plus its resources in one folder. [DOC]
- **Output:** a work folder with one subfolder per step: the sealed package, its `build-proof.json` and the zip. [CODE]
- **Refuses at intake:** an incomplete or contradictory intake, unconfirmed or stale playback, changed evidence, `fill` outside markers. [CODE]
- **Refuses at build:** weak descriptions, status-only or fixed-value oracles; incomplete coverage, another spec's plan, unreviewed code. [CODE]
- **Never claims:** a true answer, a correct judgment, two equal fresh inferences or native selection by a host. An approval proves which bytes, not who typed it. A mandate is not an approval; unobserved checks are `NOT_EXECUTED`. [DOC]

## Corrections since 3.0.0

- 4.0.0: spec format 3, a check per step and these ten steps. Format 2 still builds.
- 4.1.0: `audita-determinismo` finds no defect in children; `next.py`, `family.py`, `mandate.py`, `intake.py answers` ([all corrections](references/local-changes.md)).

## Read on demand

[Procedure](references/procedure.md) · [Install](references/install.md) · [Run receipt](references/run-receipt.md) · [Extensions](references/extensions.md) · [Provenance](references/provenance.md) · [Body of knowledge](references/body-of-knowledge.md).
