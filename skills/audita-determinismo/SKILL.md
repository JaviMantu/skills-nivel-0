---
name: audita-determinismo
description: "Audits how deterministic a whole skill is before it is published or inherited, and returns each finding with its fix, using scripts/audit_skill.py. It checks the name and the description (what it does, when to use it, when not), the length of the body, rituals, cited files that do not exist, every step written as a prompt with Expected inputs and SPEC, {{inputs}} without an origin, and missing evals or selftest. Use when someone says «audit my skill», «does this skill run the same every time?», «is it ready to share?», «I inherited this skill», «audita mi skill», «revisa el determinismo de esta skill», or before uploading a skill for a team, in any language. Not for rewriting a single step (use paso-a-prompt), not for building a skill from scratch (use deterministic-skill-generator) and not for judging whether the skill asks for the right thing: a person decides that."
allowed-tools: Read, Bash
---

# Audit the determinism of a skill

A skill runs the same way every time only when nothing is left for the model to guess: when to activate, where each input comes from, what each step delivers and how it is checked. A skill that looks fine can still fail in use because its description does not say when to activate, a step does not say what it delivers or it cites a file that no longer exists. This skill finds what a script can check and leaves to the person what needs judgment. It only reads: it does not fix the skill it audits.

Language: reply in the language the person writes in. Finding codes, file names and verdicts (`PASS`, `FAIL`, `NOT_RUN`) stay as the script prints them. The script reads skills written in Spanish, English or Portuguese.

| Code | What the script checks |
|---|---|
| S0 | the folder exists; if not, it exits with 2 (NOT_RUN) |
| S1, S2, S3 | SKILL.md exists, starts with its frontmatter and is UTF-8; S3, like an unreadable JSON in evals/, exits with 2 (NOT_RUN) |
| N1, N2 | name in lowercase with hyphens, up to 64 characters, equal to the folder |
| D1 to D4 | description not empty (also folded with `>-`), up to 1,024 characters, without `< >`, saying when to use it with a use phrase («Use when», «Se usa cuando», «Úsala cuando» and their Portuguese and French pairs; a bare «when» is not enough) and when not |
| D5 | a header value with a colon and a space goes in quotes, so any YAML reader accepts it |
| B1, B2 | body under 500 lines and free of rituals outside quotes |
| F1 | every path cited in scripts/, references/, examples/, evals/, assets/ or fixtures/ exists, also with `./` or `../` and inside code blocks |
| P1, P2 | steps `## n ·`, each with Who, Expected inputs, S, P, E (Output, Done, If data is missing) and C; a step ends at the next heading of its level or higher |
| P3 | each step follows the rules of `paso-a-prompt`: inputs with an origin and what to do if they are empty, a checkable Done, an action if data is missing, no rituals |
| H1 | no input outside a step, where nothing declares it |
| E1 | both things: a JSON in evals/ with `espera` (or `expect`) FAIL or NOT_RUN in some case, and a scripts/selftest.py that names evals/ and imports or runs (with `subprocess`) another script of the skill; a `print("evals")` does not count |
| E2 | with `--run`, scripts/selftest.py exits with 0 |

What the script cannot see: whether a figure is used in its sense. `cifras.py` in the example compares numbers, not their meaning: «3 without a contract» passes if the source says 3 of anything, and that is why step 5 of that skill is reviewed by a person. A riesgos.json with empty data or with status: error exits with 2 because there is nothing to check.

The limits on name (64) and description (1,024) come from the skill format; the 500 lines are a recommendation from Anthropic's documentation: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices (read 2026-12-14).

## 1 · Run the script

Who: code
Expected inputs:
- {{carpeta}}: comes from the person, the path of the skill they want reviewed. If they do not give it, ask «Which folder do I review?» and stop.
- {{confianza}}: comes from the person; default: no, and then the script does not run the skill's code.
S · Situation: you have {{carpeta}} with its SKILL.md and what it cites.
P · Purpose: run `python3 scripts/audit_skill.py {{carpeta}}`, and add `--run` only if {{confianza}} is yes. You do not interpret yet: that is step 2.
E · Expectations:
- Output: in the answer, the verdict and the findings as printed, one per line with its code, the problem and the fix.
- Done: the script exited with 0 (PASS) or 1 (FAIL), and every finding line appears in the answer.
- If data is missing: with 2 (NOT_RUN), the folder does not exist or something cannot be read: stop and show the message; a 2 is never read as green.
C · Context: `--run` runs the audited skill's scripts/selftest.py. With an inherited skill you do not know, do not use it until you have read that script.

## 2 · Read what the script cannot see

Who: model
Expected inputs:
- {{hallazgos}}: comes from step 1, the script's output. If it is not there, ask «Did step 1 run?» and stop.
- {{carpeta}}: comes from the person, the same path as in step 1; default: the one from step 1.
S · Situation: you have the skill in {{carpeta}} and {{hallazgos}}.
P · Purpose: note what needs judgment and the script does not check. You do not repeat the script's findings.
E · Expectations:
- Output: in the answer, a short list of observations, each marked as your reading and not as a checked finding.
- Done: the list has one line for each of the four questions in the context, with an observation or a «no observation».
- If data is missing: if a cited file cannot be read, note it as an observation and go on.
C · Context: the four questions: does each step do a single job? Is what has a single answer (counting, validating, comparing figures) in a script? Do the evals bring a bad case, a missing tool, a file with instructions inside and a similar request that does not belong to the skill? Does any action that cannot be undone (sending, deleting, paying) run without a person confirming it?

## 3 · Deliver

Who: model
Expected inputs:
- {{hallazgos}}: comes from step 1, the script's output; default: none if it came out PASS.
- {{observaciones}}: comes from step 2, the list of observations. If it is missing, ask «Did step 2 run?» and stop.
S · Situation: you have {{hallazgos}} and {{observaciones}}.
P · Purpose: deliver the review. You do not fix the skill unless the person asks, and you do not declare it ready.
E · Expectations:
- Output: in the answer, the script's verdict as printed, a table of findings with their fixes and the observations apart.
- Done: the table has one row for each code from the script, with its fix, and no more: a code the script did not give does not go in, not even as «no finding», because it would mix your reading with its verdict.
- If data is missing: if the script did not run, deliver only the observations and note that the verdict is missing.
C · Context: the script checks form; whether the skill asks for the right thing is approved by a person who did not write it.

## Selftest

`python3 scripts/selftest.py` runs the cases in `evals/casos.json` over `fixtures/`: a good skill that must pass with `--run`, one with defects that must give exactly its codes, one without frontmatter and a folder that does not exist (NOT_RUN). It also tests single cases: BOM, folded description, paths with `./` and inside code blocks, a «when» without a use phrase, the last step ending at the next section, evals that only pass, a selftest that only prints or runs nothing, endlessly nested evals and files that are not UTF-8. It also audits itself and `paso-a-prompt` if it sits next to it. Run it after changing the script.

`scripts/check_paso.py` is a copy of the one in `paso-a-prompt`, the single source of a step's rules. Packaging copies it again on every build.

## Checks per step

Each step has its check, with the same exit codes (0 PASS, 1 FAIL, 2 NOT_RUN, 64 malformed command) and the shared parts in `scripts/checks_common.py`: `scripts/check_01_corre.py` (the script ran), `scripts/check_02_lectura.py` (four observations marked as reading) and `scripts/check_03_entrega.py` (one row for each script code and no more). Activation requests live in `evals/trigger-evals.json` and judgment cases in `evals/judgment.json`.
