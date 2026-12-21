# Body of knowledge

Concepts the generator relies on, one section each. `references/graph.json` links every concept to the reference that details it, the script that enforces it and the gate that proves it; `intake.py graph` fails if a link points at nothing. [CODE]

## Determinism

Same package, input and decisions give the same bytes. The generator proves it by building twice, testing twice and zipping twice. It does not promise that two fresh model inferences match: judgment is recorded once and replayed. [DOC]

## Mechanics and judgment

Mechanics run on known rules without opinion (select, assert, render, copy, reviewed code). Judgment writes, interprets or decides; it lives in a checkpoint with a response schema and a request hash. Splitting the two is the core design act of every skill. [DOC]

## Oracles

An oracle is a literal expected result that a wrong implementation would fail: a file's exact bytes, a field's exact value, a refusal's specific words. Status-only or fixed-value checks are not oracles. Positive oracles prove the job; negative oracles prove the contract refuses. [DOC]

## Coverage

Every step runs in a passing case; every assert, code step and checkpoint is shown failing; bad input is shown rejected by the schema; a workflow with judgment is shown pausing. A gap blocks the build like a failure. [CODE]

## Judgment checkpoints

A checkpoint request carries only the needed context, the response schema, a `context_policy` that marks context as untrusted data, and `request_sha256`. A decision bound to an older request is refused. `human_approval` stays `null`: declared authorship is provenance, not approval. [CODE]

## Trigger design

The description is the trigger on every host: what the skill does and when to use it, 80-1024 characters, no angle brackets. Should-trigger queries use real phrasing; should-not-trigger queries are near-misses that share words but need something else. Trigger evals measure selection separately from execution. [DOC]

## Intake practices

Ask only what can change the design; at most a few questions per turn; prefer real examples and documents over descriptions; tag every answer by basis (user, document, assumption); surface contradictions instead of choosing silently; play the understanding back and get it confirmed before writing the spec. The ledger, not the interviewer, decides what is missing. [DOC]

## Simple first, wow next

Build the lowest sufficient level that fully does the job; anything optional is a later, separately tested version. Demote before escalating: if a checklist is enough, no deterministic skill is built. [DOC]

## Evidence and provenance

Evidence files are copied into the ledger and bound by SHA-256; an edited file reopens the gap. Evidence tags (`[CODE] [CONFIG] [DOC] [INFERENCE] [ASSUMPTION]`) say where each claim comes from. A hash proves identity, not truth, rights or authority. [DOC]

## Verify the verifier

Every gate has a known-bad fixture that must fail. Weakening a gate turns a fixture green, which turns the generator's self-evaluation red, which blocks `release.py freeze`. [CODE]

## Theory of mind

A skill is read by minds that do not share its author's knowledge. The executing model sees only its prompt and declared context inside one request; the requester wants more than the literal words and may believe something false; the audience knows, values and fears what the author may not. The intake records and plays back the three minds, the procedure and spec markers turn them into obligations, the compiler rejects checkpoints with no context or with prompts that ask for memory the model cannot have, and every generated skill inherits operator rules for answering from the request alone. Details: [theory of mind](theory-of-mind.md). [CODE]
