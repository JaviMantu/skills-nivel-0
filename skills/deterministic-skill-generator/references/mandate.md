# Live mandate and TO SIGN

A mandate is what a person typed once so that a long piece of work does not stop at every approval. `scripts/mandate.py <folder>` reads it and never writes, extends or renews it: only the person's own hook does. Exit 0 means live, 1 means none, and the `reason` says why. [CODE]

## When it is live

The reader walks up from the work folder to the first `.mandate/mandate.json`. All of this must hold, and any doubt means there is no mandate:

- every field is present and of its type;
- the first 8 hex digits of the sha256 of `{goal, done, scope, limits, hours}` (canonical JSON) are the ones in the typed line, `mandato <8 hex>`;
- it has not reached `expires_at` nor `at` plus `hours`, whichever is earlier, and `at` is not in the future;
- its scope holds the work folder, symlinks resolved;
- the transcript of its session has that line, typed by a person within 10 minutes of `at`. A line from a tool, a hook, another agent or a meta message does not count. [CODE]

## What it passes

`next.py --do` records two things and goes on: the playback of step 2 (`approvals/02_playback.json`) and the spec of step 4 (`approvals/04_approve_spec.json`). Each record is `{status: "passed_under_mandate", artifact, sha256, mandate, date}`. It has no author, because no person approved anything yet. Checks 02 and 04 accept it only while the bytes, the code and the scope match and its date falls inside the mandate. When the mandate expires, what already passed stays passed and nothing new passes. [CODE]

With a live mandate the 30% limit on assumptions does not stop the intake. Every other gap does: a missing answer, evidence that changed, a contradiction. [CODE]

## What it never passes

A spec that declares payments, publishing, sending, deleting for good or credentials stops at step 4 for the person, and so does code that uses the network, starts processes or deletes files, or whose review record does not state its effects. `scripts/effects.py` finds them by words in the prompts and review records and by names in the code: a phrase it does not know gets through, so read the spec as well. [CODE]

## TO SIGN

`check_10_accept.py` prints `TO_SIGN`, one row for the playback, each assumption and the spec, with `to_sign_sha256`. The person signs once, in `approvals/10_accept.json`: `{author, date, sha256, to_sign_sha256}`, the zip and the list. Until then the skill is delivered but not accepted, and a mandate cannot sign for it. [CODE]

The record proves which bytes passed under which mandate. It does not prove who sat at the keyboard, and the transcript is a file that anyone with access to the machine can edit. [DOC]
