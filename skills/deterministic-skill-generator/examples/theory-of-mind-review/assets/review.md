# Theory-of-mind review

Verdict: {{ steps.minds.verdict }}

## Executing reader

What the draft presupposes and the reader does not have:

```json
{{ steps.minds.reader_cannot_see }}
```

Instructions it cannot carry out, and what to ask instead:

```json
{{ steps.minds.impossible_instructions }}
```

## Requester

Latent goal: {{ steps.minds.latent_goal }}

Likely false beliefs:

```json
{{ steps.minds.false_beliefs }}
```

## Audience

First objection to expect: {{ steps.minds.predicted_objection }}

## Revision

```json
{{ steps.revise.changes }}
```

The revised draft is in revised.txt. Both are model judgments; human approval stays pending.
