#!/bin/sh
# Prompt D3: one short progress report of the phase B pulls into /tmp/d3_poll.txt (read it with the Read tool).
cd "$(dirname "$0")/../.." || exit 1
{
  date '+%d %b %H:%M:%S'
  for q in d3_drivers d3_system_events d3_events d3_perf_category d3_app_perf_by_app; do
    echo "$(grep -F "[run] $q" runs/2026-10-24_D3/pull_bq_D3.log | tail -n 1 | cut -c22-200)"
  done
  ps -axo pid,pcpu,rss,etime,command | grep "d3_run.py" | grep -v grep | grep -v caffeinate | awk '{printf "pid %s cpu %s rss %.0fMB up %s\n",$1,$2,$3/1024,$4}'
  .venv/bin/python3 -I -c "import shutil;print('free',round(shutil.disk_usage('.').free/1e9,2),'GB')"
  echo "swap: $(sysctl -n vm.swapusage | cut -c1-70)"
} > /tmp/d3_poll.txt 2>&1
