## 2 · Extract risks

Who: model. Expected inputs: {{week}} from step 1 (missing: back to step 1); {{threshold}} from the person (if empty: default: high).
S: `sources.json` has the reports of {{week}}. P: list the risks at {{threshold}}; ranking belongs to step 3.
E: `risks.json` has one row per risk, with its quote. C: step 3 reads only that file.
