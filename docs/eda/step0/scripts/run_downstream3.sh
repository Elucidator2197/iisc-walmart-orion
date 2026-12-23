#!/bin/sh
# third pass: re-run the ticket duplicate comparison and the join map after the fixes
cd "$(dirname "$0")/../../../.."
while pgrep -f run_downstream2.sh > /dev/null; do sleep 5; done
P=".venv/bin/python -I docs/eda/step0/scripts"
for step in e3_ticket_duplicates c2_join_map; do
  echo "$(date '+%F %T') DOWNSTREAM3 start $step" >> docs/eda/step0/run.log
  $P/$step.py > docs/eda/step0/_work/downstream_$step.out 2>&1
  echo "$(date '+%F %T') DOWNSTREAM3 end $step rc=$?" >> docs/eda/step0/run.log
done
echo "$(date '+%F %T') DOWNSTREAM3 ALL DONE" >> docs/eda/step0/run.log
