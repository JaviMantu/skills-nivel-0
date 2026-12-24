---
name: paso-a-prompt
description: Rewrites a skill step as a deterministic prompt, with Expected inputs and SPEC structure (Situation, Purpose, Expectations with Output, Done and If data is missing, and Context), where every {{input}} says where it comes from and what to do if it arrives empty (look it up in a file, agree a default assumption or ask), and checks it with scripts/check_paso.py. Use when someone says «this step fails sometimes», «rewrite this step», «turn this into a prompt with variables», «este paso falla a veces», «reescribe este paso», or is building a new skill step by step, in any language. Not for auditing a whole skill (use audita-determinismo), not for building a skill from scratch (use deterministic-skill-generator) and not for a one-off prompt that is not part of a skill.
allowed-tools: Read, Write, Bash
---

# From a loose step to a deterministic prompt

A skill step is a prompt. If it leaves something unsaid, the model fills it from memory, and the skill works on Monday and fails on Tuesday. This skill rewrites the step so that every datum has an origin: a file, a previous step, the person or the session. Its Done names something anyone can check.

Language: reply, and write the rewritten step, in the language the person writes in. Verdicts and findings stay as the script prints them. The script reads the part names of the long format in three languages:

- English: Who, Expected inputs, S · Situation, P · Purpose, E · Expectations, Output, Done, If data is missing, C · Context.
- Spanish: Quién, Entradas esperadas, S · Situación, P · Propósito, E · Expectativas, Salida, Terminado, Si falta un dato, C · Contexto.
- Portuguese: Quem, Entradas esperadas, S · Situação, P · Propósito, E · Expectativas, Saída, Concluído, Se faltar um dado, C · Contexto.

Keep the format the skill already uses, compact or long, because both say the same and a change costs tokens. With no format yet, use the long one. Replace what is between `<…>` and the sample input with yours:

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

The compact format has its labels in English and its values in any of the three languages:

```text
Who: model. Expected inputs: {{x}} from step 2 (missing: back to step 2).
S: what is at hand. P: the result, and what belongs to another step.
E: `rows.md` has one row per {{x}}. C: who reads it.
```

## 1 · Read the step and what surrounds it

Who: model
Expected inputs:
- {{paso}}: comes from the person: the pasted text, or a SKILL.md path and a step number. If there is none, ask «Which step do you want to rewrite?» and stop.
- {{vecinos}}: comes from the same SKILL.md file, the previous and the next step; default: none, noted in doubts.
S · Situation: {{paso}} is loose, and its {{vecinos}} may say what it leaves out.
P · Purpose: list what {{paso}} needs to know and does not say. Rewriting belongs to step 3.
E · Expectations:
- Output: in the answer, a list of candidate inputs with the phrase of the step each one comes from.
- Done: the list has one line for each word that asks for data without its origin («the client», «what matters», «the usual format»).
- If data is missing: without {{vecinos}}, go on and note in doubts that nobody cross-checked Output and Inputs.
C · Context: `python3 scripts/paso_en_skill.py take <SKILL.md> <n> --out paso.md` brings the step out of its skill. The file the previous step leaves is the likely source of the Inputs. What the next step reads fixes the Output.

## 2 · Declare the expected inputs

Who: model
Expected inputs:
- {{candidatos}}: comes from step 1, the list of candidate inputs; default: none, and the step declares no inputs.
S · Situation: you have {{candidatos}}, each with the phrase that asks for it.
P · Purpose: write one line per input, with its origin and what to do if it is empty. The rest of the step belongs to step 3.
E · Expectations:
- Output: in the answer, one line per input in the format of the skill, with its origin and its treatment.
- Done: there is one line for each input of {{candidatos}}, and each one names a file, a step, the person or the session.
- If data is missing: look in the files of the skill first. Then ask everything still missing in one message, once, and stop, because each extra message stops the person again.
C · Context: the model's memory is not an origin. If a value is not literally in a file, an earlier output or a message, it is a gap.

Some answers will not change between uses: a criterion, a format, a folder. Save each one in a file of the skill, because then the finished step does not ask again:

```text
- {{criterion}}: comes from criterion.md, where the person's answer is saved; if it is missing: ask «…», save it in criterion.md and go on
```

## 3 · Write the step in SPEC

Who: model
Expected inputs:
- {{entradas}}: comes from step 2, the Expected inputs lines; default: none.
- {{paso}}: comes from step 1, the same text. If it is missing, go back to step 1; do not ask again.
S · Situation: you have {{paso}} and its {{entradas}}.
P · Purpose: rewrite {{paso}} with every part of its format. You do not add work the step did not ask for.
E · Expectations:
- Output: paso.md, with the heading and the rewritten step, and the same version in the answer.
- Done: paso.md has its 6 parts; each input of {{entradas}} appears in S, P, E or C.
- If data is missing: mark in the step, as an assumption, what nobody answered. If the step does two jobs, write both and note the split in the answer.
C · Context: the rules below say what goes in and what stays out.

- Every line that obliges or forbids carries its reason: «ask and stop, because inventing the figure breaks the report». Without it, nobody knows what to do in a case the rule did not foresee.
- That includes Done, If data is missing, and an input that blocks. A line that only describes, like Output, needs no reason.
- Done checks only what the original asks. Output and Expected inputs use only the files, fields and filters that the original or the person names.
- Output names the file each item comes from, because that trace lets anyone check the result. It does not count as added work.
- A value the original does not give, like a week or date, is a question for step 2, because a guess changes the work.
- No alarm capitals and no «think step by step»: they cost attention and give no criterion.

## 4 · Check with the script

Who: code
Expected inputs:
- {{archivo}}: comes from step 3, the file paso.md. If it does not exist, go back to step 3; do not ask.
S · Situation: {{archivo}} has the step in SPEC.
P · Purpose: check the form with `python3 scripts/check_paso.py {{archivo}}`. The person judges whether the step asks for the right thing.
E · Expectations:
- Output: in the answer, the script's verdict as printed, the final step and each assumption.
- Done: the script prints «no part is missing or empty». With 1, do what each finding says and run it again.
- If data is missing: stop and show what it printed after three attempts, or when the same finding comes out twice in a row.
C · Context: `verdict: NOT_RUN` (exit 2) is the best it gives, because only a person can approve a step. With `--skill <folder>`, a code step that names a script missing from scripts/ fails.

If the person asked to change the skill, run `python3 scripts/paso_en_skill.py put <SKILL.md> <n> paso.md`. It replaces only that step, and refuses one with findings. If the person did not ask, end with that command, not with a question.

## Selftest

`python3 scripts/selftest.py` runs the cases in `evals/casos.json`, one per file in `examples/`.

It also runs the mutants in `evals/mutants.json` and the short steps in `evals/pasos-cortos.json`: no complete one fails and none is approved. Run it after changing a script.

## Checks per step

Each step has its check, with the same exit codes: 0 PASS, 1 FAIL, 2 NOT_RUN, 64 malformed command. They share `scripts/checks_common.py`.

- `scripts/check_01_candidatos.py`: the list from step 1, saved to a file.
- `scripts/check_02_entradas.py`: the Expected inputs lines; never 0.
- `scripts/check_03_spec.py` and `scripts/check_04_comprueba.py`: paso.md; the second, never 0.

Activation requests live in `evals/trigger-evals.json`, and the judgment cases for the model's steps in `evals/judgment.json`.
