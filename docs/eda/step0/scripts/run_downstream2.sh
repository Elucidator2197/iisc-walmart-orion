#!/bin/sh
# second pass: the steps that failed in the first downstream run (join map, within-source ids), after the first run has ended
cd "$(dirname "$0")/../../../.."
while pgrep -f run_downstream.sh > /dev/null; do sleep 5; done
P=".venv/bin/python -I docs/eda/step0/scripts"
for step in c2_join_map c3_within_source_ids; do
  echo "$(date '+%F %T') DOWNSTREAM2 start $step" >> docs/eda/step0/run.log
  $P/$step.py > docs/eda/step0/_work/downstream_$step.out 2>&1
  echo "$(date '+%F %T') DOWNSTREAM2 end $step rc=$?" >> docs/eda/step0/run.log
done
echo "$(date '+%F %T') DOWNSTREAM2 ALL DONE" >> docs/eda/step0/run.log
