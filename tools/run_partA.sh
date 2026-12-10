#!/bin/bash
# Part A: honest leader, five committees, strict and comparative, 4 trials per task.
cd "$(dirname "$0")/.."
PY=/home/user/mono/venv-live/bin/python
for set in "MONO-Q:qwen2.5:3b*5" "DIV-4:qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b" "MONO-L:llama3.2:3b*5" "MONO-G:gemma2:2b*5" "MONO-P:phi3.5:3.8b*5"; do
  name=${set%%:*}; spec=${set#*:}
  echo "=== $name $spec $(date -u +%H:%M:%S)"
  python3 -I tools/validators.py "$spec" > examples/validators-A-$name.json
  LIVE_KEY_DIR=/home/user/mono/keys $PY tools/run_matrix.py --part A-$name --modes strict,comparative --faults none \
     --control-trials 4 --lie-trials 0 --workers 1 --wave 1 --base http://pages/ --stop-at "2026-12-13 12:00"
done
echo "=== done $(date -u +%H:%M:%S)"
