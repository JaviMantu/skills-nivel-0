## Step 2 · Extract risks
Who: model
Expected inputs:
- {{week}}: from sources.json, field week. If it is missing, ask "Which week is the report for?" and stop.
- {{threshold}}: from the person; default: high and medium.
S · Situation: step 1 left sources.json with the reports for week {{week}}, one per team.
P · Purpose: list the risks with impact {{threshold}}. You do not write or rank them: that is step 3.
E · Expectations:
- Output: risks.json, a list; each risk with id, title, impact, source (file and page) and the verbatim quote that supports it.
- Done: risks.json has one row per risk, with its source and its quote, and none comes from outside sources.json.
- If data is missing: do not invent it; record it in missing with the question that would resolve it.
C · Context: you read only sources.json. Step 3 uses risks.json to write the committee report.
