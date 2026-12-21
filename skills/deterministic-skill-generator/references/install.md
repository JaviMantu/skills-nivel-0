# Install on the first try

`install_check` (in `scripts/runtime.py`) applies the strictest union of the packaging rules published by each host, so a generated skill, and this generator, is rejected here instead of on upload. It runs when a child is compiled, again into `build-proof.json` (`installability`), on every `package`, and on the generator during `selftest`/`freeze`. `python3 scripts/generate.py install-check <folder|.zip|.skill>` runs it on any skill. It names every broken rule, archive shape included, in one report (`Install: N problem(s): ...`), so one round of fixes is enough; re-run until it prints `INSTALLABLE`. `warnings` lists what a host may rewrite or refuse without blocking. [CODE]

## Rules

| Rule | Value | Why (source) |
|---|---|---|
| `name` | lowercase letters, digits, single hyphens; starts with a letter; ≤64 (the spec compiler keeps ≤63); equals the folder | agentskills.io/specification; platform.claude.com agent-skills overview [DOC] |
| Reserved words | `name` must not contain `anthropic` or `claude`; not `synced`, not `anthropic-skills*` | platform.claude.com agent-skills overview; code.claude.com/docs/en/skills [DOC] |
| `description` | 1–1024 characters (specs: 80–200), no `<` or `>`; over 200 is a warning | agentskills.io and the API allow 1024 [DOC]; support.claude.com article 12512198 states "200 characters maximum", but claude.ai accepted skills with 868 and 884 characters on 2026-10-24 and Cowork synced them [CODE]; a warning, not a silent pass, because a host that applies 200 still rejects it [ASSUMPTION] |
| Frontmatter | starts at byte 0 with `---`, closed, `name` and `description` only in generated children | agentskills.io/specification [DOC] |
| `SKILL.md` | exactly one file named `skill.md` in any case, at the package root; ≤500 lines | agentskills.io (keep under 500 lines); OpenAI API requires exactly one, case-insensitive [DOC] |
| Paths | every segment matches `[A-Za-z0-9][A-Za-z0-9._-]*`: ASCII, no spaces, no leading dot; ≤200 characters including the root folder | a real upload failed with "Zip file contains path with invalid characters"; no host publishes the exact set, so this is a defensive rule [ASSUMPTION] |
| Files | ≤200 files, ≤25 MB each; no archive inside (`.zip`, `.skill`, `.plugin`), and a warning for zip-format files such as docx or xlsx | a Claude Desktop upload over 200 files failed (observed 2026-09-30, the toolkit gate's skill budget) [ASSUMPTION]; OpenAI allows 500 [DOC]; skill uploads refuse nested zips (the toolkit's plugin upload gate) [ASSUMPTION] |
| Size | ≤30 MB uncompressed | platform.claude.com skills guide [DOC] |
| Archive | ≤50 MB; exactly one top-level folder named like the skill; members 644, scripts 755 | developers.openai.com tools-skills guide; support.claude.com article 12512198 (folder at the root, name match); a community report of a 600-mode SKILL.md not loading [DOC][ASSUMPTION] |
| Frontmatter lists | a warning for a flow list (`key: [a, b]`) at any depth, `metadata` keys included | claude.ai rewrites it as a block list (`- a`), so the synced copy is not byte-identical to the package (observed 2026-10-24) [CODE] |
| `agents/openai.yaml` | `short_description` 25–64 characters; `default_prompt` mentions `$<name>` | openai/codex `interface.rs` (64) and the skill-creator reference (25–64, `$name`) [CODE][DOC] |

## What it does not prove

It does not prove that a host selects the skill, that a host's undocumented limits are met, or that a plan allows custom skills (claude.ai needs code execution enabled). ChatGPT upload limits were not readable at the time of writing; the OpenAI API limits stand in for them [ASSUMPTION]. Record what a real upload showed, and add a fixture to `tests/install-fixtures.json` for every new host rejection. Installing is not proof either: after an install, `python3 scripts/generate.py installed <name> --reference <package>` must report every installed copy `IDENTICAL` ([hosts](hosts.md)).
