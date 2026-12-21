# Pattern provenance

Original implementation for a generator independent of model and host. Ideas cross-checked against local sources: Addy Osmani, agent-skills (MIT, copyright 2025): contracts before execution, tasks with acceptance, behavior tests; jggomez, expert-ai-developer-skills (Apache-2.0, copyright 2026): core/adapters split, states, mechanics scripts. No code or substantial text from those repositories is incorporated; their licenses and notices remain in their sources. Their AGENTS files and global rules are not redistributed.

Rejected: absent tools treated as a pass, host equivalence by name replacement, destroying destinations to copy, and untested documented CLIs. The principle was adopted, with a new implementation and executed oracles. Review evidence (inventory/hashes/locators/coverage) is kept in the owning project; no private material is copied into this global skill. [DOC]

## Intake stage (3.0.0)

Intent, not text or technology, was taken from these local sources; no substantial text was copied and their runtimes, prompts and controls are not redistributed. [DOC]

- A legacy process-architecture assistant (internal methodology library): method precedes technology; the lowest sufficient intervention wins and escalation needs proof the lower level fails; bounded discovery (few grouped questions per round, then name what is still required). Became the laziness ladder, `DEMOTED` for checklist-only needs, and `PER_TURN = 3` in `next`.
- A legacy busy-to-productive assistant (same library): demotion-first classification (no intervention, process, habit, skill, automation, assistant, agent); removing waiting, rework and busywork before automating; a deterministic automation is controlled by software, not by a model. Became the busywork pass in `references/procedure.md` and the mechanics/judgment split questions.
- A legacy discovery assistant (same library): an intake card with a fast path when complete; ask only decision-changing questions; a designed interview is not an executed one (no manufactured quotations); preserve conflicts instead of resolving them silently; readiness is never approval. Became the basis tags, contradiction tracking, the confirmed playback, and `NOT_EXECUTED` for hosts that cannot run the gates.
- Anthropic skill-creator (official plugin): capture intent, interview for edge cases, formats, example files and success criteria before writing; test prompts with and without the skill; trigger evals with realistic near-misses; a description that says what and when. Became the question bank's order, the required real input/output examples, and the near-miss questions feeding `activation`.

Rejected from those sources: fixed knowledge-file layouts, provider-specific runtimes, scoring matrices and branded outputs; they do not fit a stdlib, host-neutral generator.
