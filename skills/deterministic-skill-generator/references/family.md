# Families of skills

Several skills that share a step or a rule keep it in one source, `family.json`, instead of in copies that drift. `scripts/family.py` compares and writes. [CODE]

```
{"blocks": {"evidence-rule": ["line 1", "line 2"]},
 "skills": {"skill-a": ["evidence-rule"], "skill-b": ["evidence-rule"]}}
```

A block is a text or a list of lines. Paths are relative to the folder of `family.json` and cannot leave it. In each `SKILL.md` the block sits between two marks, and the 12 hex digits are the hash of the text last written there:

```
<!-- shared:evidence-rule 000000000000 -->
<!-- /shared:evidence-rule -->
```

| Command | Prints one line per skill and block | Exit |
|---|---|---|
| `family.py check family.json` | `IN_SYNC`; `STALE`, the source changed; `HAND_EDITED`, the text no longer matches its own hash | 0 all in sync, 1 if not |
| `family.py write family.json` | `WRITTEN` or `IN_SYNC` | 0 written, 1 when a block is `HAND_EDITED` |

Exit 2 means it could not run (unreadable source, a missing mark, a skill that is not there) and 64 is a usage error. `write` changes nothing when any block was edited by hand: copy that edit into `blocks` in `family.json` and write again. Two different hand edits of one block need a person to choose. [CODE]

Before you share a block between two skills, ask if both do the same job. If they do, propose to the person to join them, and keep every command somebody already uses. [DOC]

A family is not a package: each skill is still packaged and installed on its own, because a host accepts one `SKILL.md` per package. `generate.py siblings A B` compares the shared scripts and references of two skills byte for byte. [DOC]
