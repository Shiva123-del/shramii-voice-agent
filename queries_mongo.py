"""Cases sent to a human, urgent first."""
from shramii import db

for d in db.mongo().decisions.find({"to_human": True}, {"_id": 0, "at": 0}).sort("urgent", -1):
    print(d)
