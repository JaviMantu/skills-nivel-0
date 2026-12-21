---
name: paso-a-prompt
description: Rewrites a skill step as a deterministic prompt, with Expected inputs and SPEC structure (Situation, Purpose, Expectations with Output, Done and If data is missing, and Context), where every {{input}} says where it comes from and what to do if it arrives empty (look it up in a file, agree a default assumption or ask), and checks it with scripts/check_paso.py. Use when someone says «this step fails sometimes», «rewrite this step», «turn this into a prompt with variables», «este paso falla a veces», «reescribe este paso», or is building a new skill step by step, in any language. Not for auditing a whole skill (use audita-determinismo), not for building a skill from scratch (use deterministic-skill-generator) and not for a one-off prompt that is not part of a skill.
allowed-tools: Read, Write, Bash
---

# From a loose step to a deterministic prompt

A skill step is a prompt. If it leaves something unsaid, the model fills it from memory, and the skill works on Monday and fails on Tuesday. This skill rewrites the step so that every piece of data comes from a file, a previous step, the person or the session, and so that its Done can be checked.

Language: reply, and write the rewritten step, in the language the person writes in. The script reads the part names in Spanish (Quién, Entradas esperadas, S · Situación, P · Propósito, E · Expectativas, Salida, Terminado, Si falta un dato, C · Contexto), in English (Who, Expected inputs, S · Situation, P · Purpose, E · Expectations, Output, Done, If data is missing, C · Context) and in Portuguese (Quem, Entradas esperadas, S · Situação, P · Propósito, E · Expectativas, Saída, Concluído, Se faltar um dado, C · Contexto). Verdicts and findings stay as the script prints them.

This is what a step looks like. Replace what is between `<…>` and the sample input with yours before running the script:

```text
## Step <n> · <name>
Who: person | model | code
Expected inputs:
- {{x}}: comes from <file, step, person or session>; if it is empty: look it up in <file and field> | default assumption: … | ask «…» and stop
S · Situation: what is at hand and where it comes from
P · Purpose: the result in one sentence, and what the step does not do because it belongs to another
E · Expectations:
- Output: file (or «in the answer»), shape and fields
- Done: the test that closes it: a file, a field, a count or a command
- If data is missing: ask and stop | go on with the default assumption and mark it | leave it in missing
C · Context: what it reads, who uses the output and which constraints apply
```

## 1 · Read the step and what surrounds it

Who: model
Expected inputs:
- {{paso}}: comes from the person, the pasted text or the path of the file they give. If they do not give it, ask «Which step do you want to rewrite?» and stop.
- {{vecinos}}: comes from the person's SKILL.md file, the previous and the next step; default: none, and you note it in doubts.
S · Situation: you have {{paso}} written in prose and, if they exist, {{vecinos}}.
P · Purpose: list what {{paso}} needs to know and does not say. You do not rewrite yet: that is step 2.
E · Expectations:
- Output: in the answer, a list of candidate inputs with the phrase of the step each one comes from.
- Done: the list has one line for each word that asks for data without saying where from («the client», «the week», «what matters», «the usual format»).
- If data is missing: if there are no {{vecinos}}, go on and note in doubts that Output and Inputs could not be cross-checked.
C · Context: the file the previous step leaves is the most likely source of the Inputs, and what the next one reads fixes the Output.

## 2 · Declare the expected inputs

Who: model
Expected inputs:
- {{candidatos}}: comes from step 1, the list of candidate inputs. If it is empty, ask «Does this step need no external data?» and stop.
S · Situation: you have {{candidatos}}, each with the phrase that asks for it.
P · Purpose: write the Expected inputs part, one line per input with its origin and what to do if it is empty. You do not write the rest of the step: that is step 3.
E · Expectations:
- Output: in the answer, one line per input in the template's form: name without spaces, origin and what to do if it is empty.
- Done: there is one line for each input of {{candidatos}}, and each one names a file, a step, the person or the session, and says look it up in, default assumption or ask.
- If data is missing: if you do not know where an input comes from, it is a gap: do not invent it; note it in missing as a question for the person at the end of your answer.
C · Context: the model's memory is not an origin. The test: if the value does not appear literally in a file, an earlier output or a message from the person, it is memory and is treated as a gap.

## 3 · Write the step in SPEC

Who: model
Expected inputs:
- {{entradas}}: comes from step 2, the Expected inputs lines. If they do not exist, ask «Did step 2 run?» and stop.
- {{paso}}: comes from the person, the same text as in step 1. If it changed, ask «Do I use the new version?» and stop.
S · Situation: you have {{paso}} and its {{entradas}}.
P · Purpose: rewrite {{paso}} with the template: Who, Expected inputs, S, P, E (Output, Done, If data is missing) and C. You do not add work the step did not ask for.
E · Expectations:
- Output: paso.md, the rewritten step in a text block, and the same version in the answer.
- Done: paso.md has the eight parts and every declared input is used in S, P, E or C.
- If data is missing: if the step does two jobs, propose splitting it, write both, ask which one stays and stop.
C · Context: every rule carries its reason on the same line, with «because»: «If data is missing: ask and stop, because inventing the figure breaks the report». A rule without a reason is applied blindly in the case it did not foresee. Every line that obliges or forbids is a rule and carries its «because», whether it is in Done, in If data is missing, in an input that blocks («ask … and stop») or in C itself; a line that only describes, like Output, does not need one. Done checks only what the original asks, and Output and Expected inputs use only the files, shape and fields the original names: a file, a filter, a field, a block or a source the original does not name does not go in as a requirement, and if the original points to something it does not give («the usual format») the Output leaves it as a gap. The Output does carry, for each item, the file it comes from, because that trace lets the result be checked; it does not count as added work. Missing data does not get a default value the original does not give, such as a week or a date: it goes as a question for the person, because adding or assuming it changes the work you were given. No alarm capitals and no «think step by step»: they cost attention and give no criterion.

## 4 · Check with the script

Who: code
Expected inputs:
- {{archivo}}: comes from step 3, the file paso.md. If it does not exist, ask «Do I save the step in paso.md?» and stop.
S · Situation: {{archivo}} has the step in SPEC.
P · Purpose: check the form with `python3 scripts/check_paso.py {{archivo}}`. You do not judge whether the step asks for the right thing: the person decides that.
E · Expectations:
- Output: in the answer, the script's verdict as printed, the final step and the list of open questions.
- Done: the script exits with 0 (`verdict: PASS`). With 1, you fix each finding and run it again.
- If data is missing: with 2 (`verdict: NOT_RUN`), the file is missing or not UTF-8: stop and show the message; a 2 is never read as green. At most three attempts; if the same finding comes out twice in a row, stop without spending the third and show the attempts.
C · Context: if the step is a code step, run `python3 scripts/check_paso.py {{archivo}} --skill <folder>` to check that the script it names exists.

## Selftest

`python3 scripts/selftest.py` runs the cases in `evals/casos.json`, one per file in `examples/`, and one mutation of the good step for each rule of the script. Four good steps must pass (in Spanish, English and Portuguese, and a code step), three bad ones must fail for their reason and each mutation must give its finding. Run it after changing the script.

## Checks per step

Each step has its check, with the same exit codes (0 PASS, 1 FAIL, 2 NOT_RUN, 64 malformed command) and the shared parts in `scripts/checks_common.py`: `scripts/check_01_candidatos.py` (the list from step 1 saved to a file), `scripts/check_02_entradas.py` (the Expected inputs lines), `scripts/check_03_spec.py` and `scripts/check_04_comprueba.py` (paso.md). The mutants live in `evals/mutants.json`, each with its finding and whether it is critical; activation requests in `evals/trigger-evals.json`, and the judgment cases for the model's steps in `evals/judgment.json`.
