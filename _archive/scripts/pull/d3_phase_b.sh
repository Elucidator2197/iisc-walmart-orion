#!/bin/sh
# Prompt D3, phase B, user's answer of 25 Oct (after the restart): the five approved pulls one after the other, in the user's order,
# each only if the disk guard allows (no --allow-partial: a query is started only when the room covers the whole model estimate).
# d3_installed_vendor stays deferred and is not run. Nothing is deleted.   sh scripts/pull/d3_phase_b.sh   (run in the background)
cd "$(dirname "$0")/../.." || exit 1
LOG=runs/2026-10-24_D3/phase_b_driver.log
for q in d3_drivers d3_system_events d3_events d3_perf_category d3_app_perf_by_app; do
  echo "$(date '+%d %b %H:%M:%S') start $q; free $(.venv/bin/python3 -I -c "import shutil;print(round(shutil.disk_usage('.').free/1e9,1))") GB" >> "$LOG"
  PYTHONPATH=src .venv/bin/python3 -I scripts/pull/d3_run.py run --only "$q" --approved > "runs/2026-10-24_D3/run_$q.log" 2>&1
  echo "$(date '+%d %b %H:%M:%S') end   $q exit $?" >> "$LOG"
done
echo "$(date '+%d %b %H:%M:%S') all five finished; free $(.venv/bin/python3 -I -c "import shutil;print(round(shutil.disk_usage('.').free/1e9,1))") GB" >> "$LOG"
