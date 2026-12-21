---
name: deterministic-skill-generator
description: "Compiles a reviewed workflow spec into a sealed, self-testing skill that installs on any host, with an intake interview when no spec exists. Scripts do every repeatable step and model judgments become explicit checkpoints; runs replay byte-identically from stored decisions; trivial oracles and weak eval cases are refused; the result ships as a deterministic zip for ChatGPT or Claude. Use when a repeatable workflow must run the same way on any model: «make this skill deterministic», «build a skill from this spec», «design a skill and ask me what you need», «harden this skill so it self-tests», «prove it replays byte-identically», «package this skill as a zip», «crea una skill determinista», in any language. Not for prose-only skills or one-off prompts, not for a skill.yaml spec of an agent ecosystem, not for rewriting a single step (use paso-a-prompt) and not for auditing an existing skill (use audita-determinismo)."
version: 4.0.0
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
metadata:
  lineage: "native:deterministic-skill-generator"
  family: "Meta"
  triggers: "deterministic skill, compile skill from spec, build spec.json, executable skill, skill with mandatory evals, activation evals, byte-identical replay, harden skill self-evaluation, package skill zip, skill intake interview, design a skill ask me, playback validation, install check, skill upload limits, installed copies byte-identical, sibling skill drift, check per step, person approval step, judgment rubric"
---

# Deterministic Skill Generator · 4.0.0

Design the how once; compile and run the mechanics. A model works only where judgment is needed: interviewing, designing new logic and answering declared checkpoints. Scripts decide everything else: what to ask next, whether the intake is complete, whether a spec compiles, whether coverage holds, whether each step is done. Replay reuses stored decisions; it never promises that two fresh inferences match. [DOC]

Language: talk to the person in the language they write in, and write the person-facing text of the skill you build (questions, playback, messages to the person) in that language. Keys, file names, step ids, codes and exit codes stay in English, so the checks read them the same way in any language. [DOC]

Ten steps, each with an owner, the inputs it expects and its SPEC, each closed by its own check, `scripts/check_*.py --work <work>` (exit 0 PASS, 1 FAIL, 2 NOT_RUN, 64 usage). The work folder, one subfolder per step, and each step's mechanics are in [workflow](references/workflow.md); load only the section of the step you are on. An approval is `{author, date, sha256}` of the exact file approved; any later edit makes it stale. [CODE]

## When to use

Use when a repeatable workflow must run identically on any model: make this skill deterministic, compile or build this spec.json, turn these steps into a script-backed skill with tests, help me design a skill for X and ask me what you need, prove a skill replays byte-identically, propose the skill that verifies a built skill, check that a skill installs on the first try, check which copies of a skill are installed and whether they match the package, find drift between sibling skills that share an engine. Not for prose-only skills, one-off prompts, rewording an existing SKILL.md, general interviews or discovery workshops, or work that is mostly open-ended judgment.

## 1 · Self-evaluate first

Who: code. Expected inputs: none.
S: the generator may have been edited or copied badly. P: prove it passes its own gate; build nothing.
E: `bash scripts/check.sh` must end with `check-deterministic-skill-generator: OK`; `check_01_self_evaluate.py` exits 0. If it fails, stop: a generator that fails its own evals cannot certify others. Never rewrite the manifest to silence it ([recovery](references/recovery.md)).
C: [what the gate runs](references/workflow.md#1--self-evaluate).

## 2 · Intent

Who: model, with the person. Expected inputs: {{task}} from the person (missing: ask «What should this skill do, for whom, and how will you know it worked?» and stop); {{evidence}}, one real example (missing: record the answer with basis `assumption`).
S: the person has a task, not a spec. Do not write a spec from a one-line request. A reviewed `spec.json` goes to `<work>/03-spec/` and enters at step 3.
P: fill the intake ledger; you do not write the spec.
E: `<work>/02-intent/ledger/`. `status` must be `COMPLETE`. `check_02_intent.py` exits 0. `intake.py next` prints at most 3 asks: ask them plainly and stop until answered. `DEMOTED`: say the need is a checklist and do not build.
C: The ledger script owns order and completeness; you own the conversation. At `PLAYBACK`, read it back and `confirm --sha256` only if the person agrees with every line ([workflow](references/workflow.md#2--intent), [intake](references/intake.md), [theory of mind](references/theory-of-mind.md)).

## 3 · Spec

Who: model. Expected inputs: {{ledger}} from step 2 (missing and no reviewed spec: back to step 2).
S: the intake is complete. P: the simplest spec that meets the oracles, in format 3; you do not build.
E: `<work>/03-spec/spec.json` and resources; `check_03_spec.py` exits 0 with located errors such as `steps[3] (markdown): ...`, no build, no code. A leftover `TODO(judgment)` fails: fill it from the ledger or ask, never invent it.
C: `intake.py procedure`, `to-spec`, `fill`; `fill` refuses to touch anything but a marker. Format 3: each checkpoint has a `rubric` (≥2 criteria scored 1 to 5) and `critical` (a wrong answer harms a figure, a source or security); `approval` steps sign exact bytes ([workflow](references/workflow.md#3--spec), [pattern](references/pattern.md), [format 3](references/format-3.md)).

## 4 · Approve the spec

Who: person. Expected inputs: {{spec}} from step 3.
S: the person reads steps, owners, cases and rubrics. P: approve these exact bytes or send them back; the model never approves.
E: `<work>/approvals/04_approve_spec.json`; `check_04_approve_spec.py` exits 0. Without it, stop; a changed spec comes back here.
C: tests are designed from the approved spec, so the build never shapes its own tests.

## 5 · Test plan

Who: a model that did not write the spec. Expected inputs: {{approved spec}} from step 4 (stale: back to step 4).
S: nothing is built. P: design tests from the spec alone: cases per step, output mutants, judgment and activation evals.
E: `<work>/05-test-plan/test-plan.json` binding `spec_sha256`, every step with a case; `check_05_test_plan.py` exits 0. A step with no observable result gets a case proving it rejects bad input.
C: one critical mutant survivor fails the suite ([workflow](references/workflow.md#5--test-plan)).

## 6 · Build

Who: code. Expected inputs: {{spec}} and {{plan}} from steps 4 and 5.
S: approved and planned. P: compile, prove, write the package.
E: `generate.py build <work>/03-spec/spec.json --out <work>/06-build/<name> --test-plan <work>/05-test-plan/test-plan.json` prints `BUILT_VERIFIED`. `behavioral_selftest.coverage.gaps` must be `[]`. `check_06_build.py` exits 0. `--allow-code` only after reviewing your own code.
C: A coverage gap blocks like a failure. A vacuous assert stops the build ([workflow](references/workflow.md#6--build)).

## 7 · CI

Who: code. Expected inputs: {{package}} from step 6; {{report}} `<work>/07-ci/test-report.json` from whoever runs the plan.
S: the planned tests have not run. P: prove the package against its selftest and the plan.
E: `check_07_ci.py` exits 0: child selftest passes, the report names this package and plan with verdict PASS. No report: exit 2, not delivered.
C: each child step has its own check; a checkpoint's prints REVIEW for a judge.

## 8 · Deliver

Who: code. Expected inputs: {{package}} with step 7 at 0.
S: CI passed. P: ship the deterministic zip and prove it installs.
E: `<work>/08-deliver/<name>.zip` from the child's `run.py package`; `check_08_deliver.py` exits 0 (same bytes again, `install-check` passes). After any copy, `generate.py installed <name> --reference <zip>` prints `ALL_IDENTICAL`.
C: then `generate.py propose-verifier` ([workflow](references/workflow.md#8--deliver), [hosts](references/hosts.md)).

## 9 · Feedback

Who: model, with the person. Expected inputs: {{feedback}}, comes from the person after using the skill (none: go to step 10).
S: something is not a wow yet. P: each piece becomes a failing case first, then a fix and a rebuild from step 3.
E: `<work>/09-feedback/feedback.json` of `{failure_id, round, failing_case, fixed}`; `check_09_feedback.py` exits 0. A fourth round on one failure stops: show the person what was tried.
C: judge with roles that did not write it (`agents/`).

## 10 · Accept

Who: person. Expected inputs: {{zip}} from step 8.
S: every check passed. P: accept the delivered bytes when they are a wow; this skill never approves its own work.
E: `<work>/approvals/10_accept.json`; `check_10_accept.py` exits 0.
C: say what checks cannot judge: whether each rubric names what matters, and whether the skill is worth using.

## What every generated skill inherits

| Guarantee | Enforced by |
|---|---|
| Triggering description (what + when, no `<>`), ≥3 should / ≥3 should-not activation queries in `evals/trigger-evals.json` | spec validation |
| Result oracles on real results, specific error oracles (≥8 chars); no `TODO(judgment)` left | spec validation |
| One check per step with an owner (model, person, code); format 3 rubrics, critical flags and judgment thresholds; approvals bound to exact bytes, never by a model | compiler + runtime |
| Every checkpoint has a context; no prompt asks for memory the executing model lacks; operator rules for whoever answers it | spec validation ([theory of mind](references/theory-of-mind.md)) |
| A negative case; every step executed, every assert and code step shown failing, every checkpoint and approval shown rejecting bad input; a pause case | anchored coverage |
| Every assert fails cleanly on a hollowed output (`vacuous-assert`, exit 4); every verified run writes `run-receipt.json` | build + runtime ([run receipt](references/run-receipt.md)) |
| Two identical compilations, selftests, replays and zips | build |
| Code runs only with the hash of the reviewed package, isolated interpreter, documented review | runtime + spec validation |
| Installs on the first try on Claude (Code, apps, API) and OpenAI (ChatGPT, Codex, API) | `install_check` ([install](references/install.md)) |

## Any model, any host

Python 3.9+ stdlib only, no network, works under `python3 -I`. Hosts without code execution can interview and answer `request.json`, and report the ledger gates and checks as `NOT_EXECUTED`. Package: `python3 scripts/release.py package --out <zip>`. Before upload: `generate.py install-check <folder-or-zip>`. After install: `generate.py installed <name> --reference <zip>` (`DRIFT` exits 2); shared engines: `generate.py siblings A B` ([hosts](references/hosts.md)). `manifest.json` seals the engine (`assets/`, `examples/`, `references/`, `schemas/`, `scripts/`, `tests/`); hosts may adapt only SKILL.md, `agents/`, `evals/`, `knowledge/` and `prompts/`. [CODE]

## Contract

- **Input:** a task to automate (intake runs first), or `spec.json` (format 2 or 3) plus its resources in one folder. [DOC]
- **Output:** a work folder, one subfolder per step; a sealed package with `build-proof.json` (`BUILT_VERIFIED`, `coverage.gaps: []`, test plan bound), one check per step, trigger evals, judgment evals in format 3, and its deterministic zip. [CODE]
- **Refuses:** a package a host would reject; an incomplete or contradictory intake, unconfirmed or stale playback, changed evidence, `fill` outside markers; weak descriptions; status-only or fixed-value oracles; incomplete coverage; a format 3 checkpoint without rubric; an approval by a model or of other bytes; a plan for another spec; unreviewed code; outputs inside the generator or the spec folder. [CODE]
- **Never claims:** that an answer is true, that a judgment is correct, or that a host selected the skill natively; an approval is the sha256 a person signed; unobserved checks are `NOT_EXECUTED`. [DOC]

## Corrections since 3.0.0

3.2.0: YAML frontmatter in `install-check`; theory of mind end to end. 3.3.0: `installed`, `siblings`, upload limits. 3.4.0: assert red-proof, `run-receipt.json`, `propose-verifier`. 4.0.0: spec format 3, one check per step in every child, judgment evals, `build --test-plan`, an assert that errors on its mutant is vacuous, and these ten steps with a check each; format 2 builds unchanged ([local corrections](references/local-changes.md)).

## Read on demand

[Workflow](references/workflow.md) · [Intake](references/intake.md) · [Procedure](references/procedure.md) · [Pattern](references/pattern.md) · [Format 3](references/format-3.md) · [Install](references/install.md) · [Theory of mind](references/theory-of-mind.md) · [Run receipt](references/run-receipt.md) · [Extensions](references/extensions.md) · [Recovery](references/recovery.md) · [Hosts](references/hosts.md) · [Provenance](references/provenance.md) · [Body of knowledge](references/body-of-knowledge.md). Examples are synthetic; `release.py freeze` seals only an engine that passes `selftest`.

