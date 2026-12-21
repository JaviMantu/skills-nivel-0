import datetime, hashlib, json, sys
value = json.load(sys.stdin)
time = datetime.datetime.fromisoformat(value["received_at"])
if time.tzinfo is None:
    raise ValueError("received_at requires timezone")
actual = hashlib.sha256(value["source_text"].encode("utf-8")).hexdigest()
if actual != value["source_sha256"]:
    raise ValueError("source hash mismatch")
print(json.dumps({"verified_sha256": actual, "timezone_present": True}, sort_keys=True))
