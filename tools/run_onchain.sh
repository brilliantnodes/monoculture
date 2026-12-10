#!/bin/bash
# On-chain check (addendum 3): strict design, honest leader, the five pages where the
# direct arm found model errors; one-model committees and the mixed committee; 3 trials.
cd "$(dirname "$0")/.."
PY=/home/user/mono/venv-live/bin/python
SLUGS=h02-revenue-thousands,h08-application-final,h09-headcount-excluding,h07-maturity-computed,t10-licence-decision
for set in "MONO-Q:qwen2.5:3b*5" "DIV-4:qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b" "MONO-G:gemma2:2b*5" "MONO-L:llama3.2:3b*5"; do
  name=${set%%:*}; spec=${set#*:}
  echo "=== $name $spec $(date -u +%H:%M:%S)"
  python3 -I tools/validators.py "$spec" > examples/validators-H-$name.json
  LIVE_KEY_DIR=/home/user/mono/keys $PY tools/run_matrix.py --part H-$name --modes strict --faults none --slugs $SLUGS \
     --control-trials 3 --lie-trials 0 --workers 1 --wave 1 --base http://pages/ --stop-at "2026-12-13 12:00"
done
echo "=== done $(date -u +%H:%M:%S)"
