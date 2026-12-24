# Intake: interview, request evidence, validate, draft the spec

Intake is the generator's front stage. It ends in a `spec.json` draft that the unchanged compiler builds. The model talks to the person and interprets; `scripts/intake.py` owns the ledger and decides order, completeness and what is missing. [CODE]

## Commands

All commands print one JSON object; exit 0 on success, 1 with `{"status": "ERROR"}`. The ledger folder lives outside the generator. [CODE]

| Command | Does |
|---|---|
| `init --ledger DIR` | New ledger bound to the current question bank (`bank_sha256`) |
| `next --ledger DIR` | Next turn: at most 3 asks (contradictions first, then bank order, then evidence) and `fill_first`, the open questions to fill without asking when the answer is already known; or `PLAYBACK`, `READY`, `DEMOTED` |
| `answer --ledger DIR --id Q (--text T or --json J) [--basis user,document,assumption] [--state answered,unknown,not-applicable]` | Records an answer validated by the question's kind |
| `answers --ledger DIR --from F` | Records many answers in one call, `{question: {value, basis, evidence, note, state}}`. With `evidence` and no `value`, it reads the value from that file, relative to `F`. One bad answer records none and names every problem |
| `evidence --ledger DIR --id Q --file F --note N` | Copies the file to `DIR/evidence/` and binds its SHA-256 |
| `contradiction --ledger DIR --ids a,b --note N` / `resolve --ledger DIR --id c1 --resolution R` | Tracks contradictions the interviewer noticed |
| `status --ledger DIR` | The completeness gate: `gaps`, `confidence`, `assumptions` |
| `playback --ledger DIR [--out F]` / `confirm --ledger DIR --sha256 H` | Renders the understanding; confirmation binds its hash |
| `procedure --ledger DIR [--out F]` | Renders the simple-first procedure draft ([procedure](procedure.md)) |
| `to-spec --ledger DIR --out SPECDIR` | Drafts `spec.json` + `todo.json`; refuses unless `status` is `COMPLETE` |
| `fill --spec SPECDIR/spec.json --judgments J` | Applies judgment answers; refuses to touch any field that is not a `TODO(judgment)` marker |
| `graph` | Checks `references/graph.json` against the files |

## The question bank

`assets/intake/question-bank.json` (sealed) orders 19 questions: purpose, name, triggers and near-misses (at least 3 each), users and context, the three minds (what the requester wants beyond the literal request and wrongly believes, what the executing model will not see, and optionally the audience; see [theory of mind](theory-of-mind.md)), a real input example (evidence required), a real good output (evidence required), mechanics, judgments, a positive and a negative oracle, risks and effects, authority, the simplest sufficient level, references (optional) and wow-next upgrades (optional). Each entry says why it matters. [CONFIG]

## What the completeness gate refuses

- A required question missing or `unknown`.
- A required-evidence answer, or any answer with basis `document`, without an evidence file; an evidence file whose bytes changed.
- More than 30% of required answers resting on `assumption`, unless a mandate is live: then the person signs each one at step 10 ([mandate](mandate.md)).
- Mechanical contradictions: a query both trigger and near-miss; `mechanics-only` with judgments listed (or a judgment level with none); a positive oracle input that does not fit the input example's shape; a negative oracle that reuses the positive input.
- Any contradiction recorded and not resolved.
- A playback that was not confirmed, or was confirmed before an answer changed (hash mismatch).
- `simplest_level: checklist-only` returns `DEMOTED`: no deterministic skill is needed. [CODE]

## Interview practice

1. Ask the asks `next` prints, in that order, in plain words. Never more than it prints.
2. Prefer a real file to a description. Attach it with `evidence`; record what was said with `--basis user`, what a document shows with `--basis document`, and a guess only with `--basis assumption`.
3. Interpret into the question's kind (`list`, `object`, oracle JSON) yourself; show the person the literal you recorded when it matters.
4. When two answers disagree, record a `contradiction`; ask which is right; `resolve` with the person's words. Do not pick silently.
5. When `next` says `PLAYBACK`, render it, read it back, and `confirm` only if the person agrees with every line. A correction is a new answer and a new playback. The playback opens with what is known, assumed and unknown, and with the three minds: ask whether they read as the person's situation.
6. If a fact cannot be had now, record `unknown`; the gate keeps it as a named gap instead of inventing it.
7. Ask only for what lives in the person's head (preferences, authority, private constraints); read the rest from evidence and files. More questions are not better: in the CToM ablation, forcing extra clarification lowered task scores ([theory of mind](theory-of-mind.md)).

A complete request (all answers and files supplied at once) takes the fast path: record everything with `answers`, play back once, confirm. [DOC]

## From draft to build

`to-spec` fills the mechanical fields: `name`, `purpose`, `activation`, `input_schema` (closed, inferred from the input example: every field required, strings bounded at 4000), the positive case's input and literal values, and the negative case. It leaves `TODO(judgment)` markers for the description, resources, steps, the assertion refs and extra coverage cases; `todo.json` lists their paths, the deferred wow-next increments and the three `minds` answers. The `steps` and `cases` markers carry the obligations those minds create (checkpoint context, an audience review checkpoint, a false-belief case), so clearing a marker means meeting them. Write the resources into the spec folder, write a judgments file (`[{"path": [...], "value": ..., "splice": true?}]`, applied in order; `splice` replaces one array element with a list), run `fill`, then `generate.py check` and `build`. Any marker left blocks `check` and `build` with `Unresolved intake judgment marker at ...`. [CODE]

## Local 3.0.1 integrity and write guards

Every CLI entry verifies the engine. Exports never replace different existing files; an identical export may be retried. State and spec changes use unique temporary files, and evidence rejects symlink ancestors on reads and writes. Structural containers are validated before access; the input example itself must fit the inferred schema before playback can be confirmed. Use one writer per ledger. See [local corrections](local-changes.md).
