#!/bin/bash
# Prompt D3: re-run one query until it is complete (a partial run resumes at the next week; the saved BigQuery job is re-attached, no new billing).
# usage: d3_retry.sh <query> [max_rounds] [sleep_seconds]
cd "$(dirname "$0")/../.." || exit 1
Q="$1"; N="${2:-25}"; S="${3:-240}"
for i in $(seq 1 "$N"); do
  .venv/bin/python3 -I scripts/pull/d3_run.py run --only "$Q" >> "runs/2026-10-24_D3/stdout_${Q}.log" 2>&1
  if .venv/bin/python3 -I -c "
import json, sys
d = json.load(open('runs/2026-10-24_D3/state_bq_D3.json')).get('done', {}).get('$Q', {})
sys.exit(0 if d.get('complete') else 1)"; then
    echo "$Q complete after round $i" >> "runs/2026-10-24_D3/stdout_${Q}.log"
    exit 0
  fi
  sleep "$S"
done
echo "$Q still partial after $N rounds" >> "runs/2026-10-24_D3/stdout_${Q}.log"
