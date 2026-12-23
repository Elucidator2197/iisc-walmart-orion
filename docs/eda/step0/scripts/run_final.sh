#!/bin/sh
# final pass after all profiling: within-source id mapping, then refresh every summary file
cd "$(dirname "$0")/../../../.."
P=".venv/bin/python -I docs/eda/step0/scripts"
for step in c3_within_source_ids c1_sources_csv d1_weekly d2_chart e3_ticket_duplicates e1_surprises; do
  echo "$(date '+%F %T') FINAL start $step" >> docs/eda/step0/run.log
  $P/$step.py > docs/eda/step0/_work/final_$step.out 2>&1
  echo "$(date '+%F %T') FINAL end $step rc=$?" >> docs/eda/step0/run.log
done
echo "$(date '+%F %T') FINAL ALL DONE" >> docs/eda/step0/run.log
