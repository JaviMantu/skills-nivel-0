# Procedure design: simple first, wow next

Turn a confirmed intake into the smallest procedure that fully does the job, then plan upgrades as separate versions. Render the draft with `intake.py procedure --ledger DIR --out procedure.md` (template `assets/intake/procedure.md.tpl`). [CODE]

## The laziness ladder

Pick the lowest rung that meets the positive and negative oracles. Escalate only with evidence that the rung below cannot. [DOC]

| Rung | `simplest_level` | Build | Escalate when |
|---|---|---|---|
| 0 | `checklist-only` | Nothing here: a checklist or prose skill. `to-spec` refuses (`DEMOTED`) | The steps repeat and someone keeps getting them wrong |
| 1 | `mechanics-only` | select, assert, render, copy | A step needs writing, interpretation or a decision |
| 2 | `mechanics+judgment` | + checkpoints answered by a named owner | A rule cannot be expressed with the built-in steps |
| 3 | `mechanics+judgment+code` | + a reviewed extension, hash-bound opt-in | Never by default; each program has a review record |

## Minds the procedure serves

The rendered procedure lists the three minds from the intake, each with the obligation it creates: the executing model's checkpoint context, the requester's goal and false beliefs as cases, the audience's review checkpoint ([theory of mind](theory-of-mind.md)). A procedure that ignores a mind the intake named is not done. [CODE]

## Removing busywork before scripting it

Before writing steps, ask of each step in the intake's `mechanics` list: does it need to exist at all; is it a waiting or hand-off step rather than work; is it checking something a schema already guarantees; is it rework caused by an unclear input. Delete, merge or move such steps upstream (into `input_schema`) before scripting them. Automating a wasteful step makes the waste permanent. [DOC]

## Simple first

The first version contains only what the oracles need. Its done condition is mechanical: the positive oracle, the negative oracle and every coverage case pass in `generate.py build`. [CODE]

## Wow next

Each upgrade in `wow_next` (carried into `todo.json` as `deferred_increments`) becomes its own version:

1. Write the new case first (a literal oracle the current version fails).
2. Add the smallest step or checkpoint that makes it pass; keep every earlier case.
3. `build` to a new destination; compare `build-proof.json`; ship only if green.

An upgrade that cannot name a failing case first is not ready. Never merge several upgrades into one version: a red build must point at one change. [DOC]

## Best practices for the procedure itself

- One job per skill; near-misses go to other skills.
- Bound every untrusted text with `maxLength`; keep checkpoint context minimal.
- Gate effects: a step that sends, publishes or deletes belongs outside the mechanics or behind a checkpoint answered by the owner named in `authority`.
- Name the human steps deliberately kept human; do not script away accountability. [DOC]
- Add theory-of-mind scaffolding (a minds checkpoint, an audience review) only when a failing case shows a reader was misread; extra modules can lower a small model's score ([theory of mind](theory-of-mind.md)). [DOC]
