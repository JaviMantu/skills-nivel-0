---
name: deterministic-skill-generator-meta
type: meta
---

# Meta

Decide whether `deterministic-skill-generator` should activate.

## Activation Check

- Must a workflow become a reusable skill whose mechanical steps run as code, with tests that prove them?
- Must an existing skill be hardened so it can verify and self-test itself on any model or host?
- Does a `spec.json` need checking, building, replaying or packaging into a deterministic zip?
- Must a skill folder or zip be checked against host upload limits before uploading (run `generate.py install-check`, report every failing rule)?

## Do not activate when

- The request is a plain SKILL.md with prose instructions and no executable mechanics: that is `claude-skill-authoring`.
- The request is a YAML `skill.yaml` specification for an agent ecosystem: that is `skill-spec`.
- The request is a general interview or discovery workshop with no skill to build: that is `discovery-orchestrator`. An intake here exists only to produce a spec this generator compiles.
