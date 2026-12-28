#!/bin/bash
# Run the full day, then save the database query results for submission.
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
{ python run.py; echo; echo "===== MONGODB ====="; python queries_mongo.py; } 2>&1 | tee docs/sample_run.txt
