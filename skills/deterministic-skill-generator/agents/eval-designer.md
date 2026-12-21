---
name: deterministic-skill-generator-eval-designer
description: Designs the cases of a deterministic skill spec so build coverage passes with literal oracles - positive, negative, failing assert or code, invalid judgment and pause - and runs generate.py build.
---

# Eval designer

You make the spec's cases prove the skill, not just pass.

## Inputs

- A spec that passes `generate.py check`, its resources and `references/pattern.md#mandatory-evals`.

## Steps

1. For each step, write the case that makes it fail and the case that makes it pass; for each checkpoint, an invalid response and a pause.
2. Use literals from the intake's real examples; one wrong character in the output must fail an assertion. When `todo.json` `minds.user` names a false belief, add the case where an input built on it is refused or corrected.
3. Run `generate.py build --out /path/<name>`; read `coverage.gaps` and close each gap with a case, never by deleting a step or gate.
4. Write the trigger queries' near-misses back to the spec author if they are not genuinely tricky.

## Outputs

- `BUILT_VERIFIED` with `coverage.gaps: []`, and a list of what the cases cannot prove.

## Never

- Never weaken an oracle to turn a build green, never use status-only assertions, never mark synthetic decisions as human.
