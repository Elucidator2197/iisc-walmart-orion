#!/bin/sh
# last chain: re-run the 3 sources affected by the empty-key bug, refresh summaries, then the privacy scan
cd "$(dirname "$0")/../../../.."
export STEP0_MIN_FREE_GB=5 STEP0_MEM=6GB STEP0_TEMP=2000MB STEP0_THREADS=8 STEP0_KEY_EXT=3 STEP0_SAMPLE_MOD=20
P=".venv/bin/python -I docs/eda/step0/scripts"
echo "$(date '+%F %T') LAST start reruns" >> docs/eda/step0/run.log
STEP0_NO_NARROW=0 $P/b1_profile.py data__raw__orion__device_drivers_daily_detail.jsonl_gz --force >/dev/null 2>&1
STEP0_NARROW_MIN=1 $P/b1_profile.py data__raw__orion__installed_application_daily_detail.jsonl_gz --force >/dev/null 2>&1
STEP0_NARROW_MIN=1 $P/b1_profile.py data__raw__orion__system_events_daily_log.jsonl_gz --force >/dev/null 2>&1
for step in c1_sources_csv d1_weekly d2_chart e1_surprises; do
  $P/$step.py > docs/eda/step0/_work/last_$step.out 2>&1
  echo "$(date '+%F %T') LAST end $step rc=$?" >> docs/eda/step0/run.log
done
$P/f1_privacy_scan.py > docs/eda/step0/_work/privacy_run.out 2>&1
echo "$(date '+%F %T') LAST ALL DONE (privacy rc=$?)" >> docs/eda/step0/run.log
