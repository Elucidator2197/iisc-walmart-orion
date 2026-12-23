#!/bin/sh
# runs all post-profiling steps in order; each logs to run.log
cd "$(dirname "$0")/../../../.."
P=".venv/bin/python -I docs/eda/step0/scripts"
for step in c1_sources_csv c2_join_map c3_within_source_ids d1_weekly e3_ticket_duplicates e2_file_duplicates; do
  echo "$(date '+%F %T') DOWNSTREAM start $step" >> docs/eda/step0/run.log
  $P/$step.py >> docs/eda/step0/_work/downstream_$step.out 2>&1
  echo "$(date '+%F %T') DOWNSTREAM end $step rc=$?" >> docs/eda/step0/run.log
done
echo "$(date '+%F %T') DOWNSTREAM ALL DONE" >> docs/eda/step0/run.log
