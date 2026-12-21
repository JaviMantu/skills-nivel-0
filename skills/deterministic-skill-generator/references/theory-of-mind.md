# Theory of mind in skill design

A skill is read by minds that do not share its author's knowledge. Theory of mind (ToM) here means modeling, explicitly, what each of those minds sees, wants and believes, and writing the skill so each can act from where it stands. The generator applies it at every stage: the intake asks for the minds and plays them back, the procedure and the spec draft turn them into obligations, the compiler rejects checkpoints that ask for the impossible, and every generated skill inherits operator rules for whoever answers its checkpoints. [DOC]

## The three minds

| Mind | Question | Where the generator uses it |
|---|---|---|
| Executing model | What does it see when it runs? Only the checkpoint prompt and its declared `context`, inside one request | `model_mind`, the procedure, the `steps` marker, the compiler rules, the child's operator rules |
| Requester | What do they want beyond the literal words, and what do they believe that is wrong or out of date? | `user_mind`, the procedure, the `cases` marker (near-miss or negative case) |
| Audience | Who reads or acts on the result; what do they know, value and fear? | `audience_mind` (optional), the procedure, the `steps` marker (review checkpoint) |

The domain expert's way of thinking is the fourth input; the intake already records it through `references`, `authority` and the oracles. [DOC]

## Intake

- `user_mind` and `model_mind` are required, `audience_mind` is optional. [CODE]
- The playback opens with the known/assumed/unknown partition and the three minds, so the person sees how the skill models them before confirming; a correction there is a new answer and a new playback. [CODE]
- Ask only for what lives in the person's head (goal, private constraints, beliefs they suspect are wrong); read the rest from evidence and files. In the CToM ablation, forcing more clarifying questions lowered task scores. [DOC]

## Process

- `intake.py procedure` renders "Minds the procedure serves": each mind with the design obligation it creates. [CODE]
- `to-spec` copies the minds into `todo.json` under `minds` and writes the obligations into the `TODO(judgment)` markers: at a judgment level, every checkpoint's context carries what `minds.model` says the executing model lacks; with an audience, a review checkpoint predicts its first objection before any render; the cases add a near-miss or negative case from any false belief in `minds.user`. The spec author cannot clear a marker without reading its obligation. [CODE]
- Add more ToM scaffolding only when a failing case shows a mind was misread: in Kostka and Chudziak's multi-agent study, adding modules lowered a small model's score. [DOC]

## Compiler

- `Checkpoint context is empty`: the reader would see only the prompt. [CODE]
- `Checkpoint prompt asks for what the executing model cannot see: '<phrase>'`: earlier, previous, past or other sessions, conversations or runs; choices across sessions or generations; last time; you already know; and their Spanish forms. [CODE]
- Each rule has a known-bad fixture (`checkpoint-empty-context`, `model-tom-impossible-instruction-en`, `-es`) that must fail, so weakening a rule turns the selftest red. The phrase list catches the common forms, not every impossible instruction; reviewers still read prompts. [INFERENCE]

## Guidelines every generated skill inherits

- `agents/operator.md` tells whoever answers a checkpoint to work only from what the request carries and name what it lacks instead of filling the gap; to keep what the context states apart from what they infer or do not know; and, for text someone else will read, to draft, predict that reader's first objection and revise before answering. [CODE]
- The child's SKILL.md repeats the first rule at the step where a checkpoint is answered. [CODE]
- Checkpoint design rules for spec authors live in [pattern](pattern.md#judgment-and-execution): context sufficiency, no impossible memory, NEVER/INSTEAD, an `unknowns` list for interpretive checkpoints, and an isolated review checkpoint for text others read. [DOC]

## Reference pattern: theory-of-mind-review

`examples/theory-of-mind-review` applies these rules in one spec: a `minds` checkpoint models the executing reader, the requester and the audience; a `revise` checkpoint rewrites the draft against that model. It needs no code, the selftest builds it twice on every run, and it also compiles into a usable review skill (inputs `draft`, `purpose`, `audience`, `reader_has`): [CODE]

```bash
python3 scripts/generate.py build examples/theory-of-mind-review/spec.json --out /path/theory-of-mind-review
```

## Evidence and its limits

| Claim used here | Source | Type | Caveat |
|---|---|---|---|
| Rewriting a skill to fit the model's real epistemic position improved it | Wetch, "Teaching Claude to Design Better", 5 Jan 2026 | blog | 21 of 28 decisive comparisons (75%) over 30 evals, one LLM judge, one-sided p: suggestive, not a benchmark |
| The impossible instruction in the English lint fixture | anthropics/skills `frontend-design`, commit 0075614 (4 Dec 2025) | repository | removed in later versions |
| Draft, predict the user's reply, revise: fewer user replies; indiscriminate clarification hurts | Zeng et al., CToM, arXiv:2610.12872 (Oct 2026) | preprint | the model was trained (GRPO); prompting is not training |
| More cognitive scaffolding can hurt a small model | Kostka and Chudziak, arXiv:2603.00142 (ICCCI 2025) | conference paper | one task family |
| ToM gains on static benchmarks do not always carry over to interaction | Gong et al., Findings of ACL 2026 | peer-reviewed | interactive tasks only |
| Models answer explicit mental-state questions far better than they apply them | Gu et al., SimpleToM, arXiv:2410.13648 | preprint (ICLR 2026) | GPT-4o 95.6 / 49.5 / 15.3; reasoning models do better |
| A sent message is not knowledge until the receiver processes it | Prashu, datarekha.com, Aug 2026 | course page | illustrative |

Not adopted: the L0–L5 maturity levels, the 7- and 8-layer frameworks and the six thinking archetypes (taxonomies two generated reports propose without validation); a "k_self = k_partner + 1" rule (absent from Mu et al., AAAI-26); persistent user models (privacy and determinism); free-energy and Bayesian formulas (no operational effect on a compiled skill). The full fact-check is in `knowledge/theory-of-mind-evidence.md`. [DOC]
