#!/bin/bash
# Prompt D3: compact status of the background pulls (writes /tmp/d3_prog.txt)
cd "$(dirname "$0")/../.." || exit 1
L=runs/2026-10-24_D3/pull_bq_D3.log
{
  date '+%H:%M:%S'
  echo "FREE $(.venv/bin/python3 -I -c "import shutil;print(round(shutil.disk_usage('.').free/1e9,1))") GB; workers: $(ps aux | grep -E 'd3_run.py|snow_history_2' | grep -v grep | wc -l)"
  grep -E "COMPLETE|PARTIAL|SKIPPED|FAILED|Traceback" $L | tail -${1:-3} | cut -c1-210
  for q in d3_perf_extra d3_netadapter d3_device_extra d3_app_perf; do echo "$q: $(grep -c "\] $q 20[0-9][0-9]-W[0-9]*:" $L) parts"; done
  grep -E "done in" runs/2026-10-24_D3/pull_snow_D3.log runs/2026-10-24_D3/pull_snow_D3_b.log | cut -d: -f3- | tail -2 | cut -c1-100
  echo "snow files: $(ls data/incoming/snow_history_2 | wc -l)"
} > /tmp/d3_prog.txt 2>&1
