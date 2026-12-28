#!/bin/bash
# Run the 8 assignment test cases with the real model. Output is also saved to test_output.txt
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
for n in 1 2 3 4 5 6 7 8; do
  echo; echo "=================== CASE $n ==================="
  python run.py --case $n
done 2>&1 | tee test_output.txt
