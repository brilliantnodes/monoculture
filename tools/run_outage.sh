#!/bin/bash
# Part C: provider outage. Strict design, honest leader, two clean pages, 3 trials.
# "dead:" points that validator at a provider host that does not exist.
cd "$(dirname "$0")/.."
PY=/home/user/mono/venv-live/bin/python
SLUGS=t01-ferry-passengers,t03-water-tariff
for set in "DIV4-k1:dead:qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b" \
           "DIV4-k2:dead:qwen2.5:3b,dead:llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b" \
           "MONOQ-k5:dead:qwen2.5:3b*5"; do
  name=${set%%:*}; spec=${set#*:}
  echo "=== $name $spec $(date -u +%H:%M:%S)"
  python3 -I tools/validators.py "$spec" > examples/validators-C-$name.json
  LIVE_KEY_DIR=/home/user/mono/keys $PY tools/run_matrix.py --part C-$name --modes strict --faults none --slugs $SLUGS \
     --control-trials 3 --lie-trials 0 --workers 1 --wave 1 --base http://pages/ --stop-at "2026-12-13 12:00"
done
echo "=== done $(date -u +%H:%M:%S)"
