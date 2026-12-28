#!/bin/bash
# Set up the Python environment and run the agent. Output is also saved to last_run.txt
cd "$(dirname "$0")" || exit 1
{
  python3 -m venv .venv && source .venv/bin/activate && pip install -q -r requirements.txt && python run.py "$@"
} 2>&1 | tee last_run.txt
