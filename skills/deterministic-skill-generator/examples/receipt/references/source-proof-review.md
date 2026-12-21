# Review record · extensions/source-proof.py

- Responsibility: confirm `received_at` carries a timezone and that `source_sha256` is the SHA-256 of `source_text`.
- Dependencies: Python 3.9+ stdlib only (`datetime`, `hashlib`, `json`, `sys`).
- Effects: reads stdin, writes one JSON object to stdout. No files, network, processes or clock reads.
- Limits: proves a hash matches supplied text; it does not prove the source is authentic or authoritative.
- Oracles: `receipt-bound-source` (literal hash) and `wrong-source-hash` (must fail).
- Reviewed by: example author (synthetic demo; a real extension needs a reviewer other than its author).
