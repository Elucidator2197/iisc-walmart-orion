#!/bin/sh
# finish: re-profile the fleet registries (plural identifier column names), refresh the identifier map and summaries, privacy scan
cd "$(dirname "$0")/../../../.."
export STEP0_MIN_FREE_GB=5 STEP0_MEM=6GB STEP0_TEMP=2000MB STEP0_THREADS=8 STEP0_KEY_EXT=3
P=".venv/bin/python -I docs/eda/step0/scripts"
for s in data__store__fleet__pcs.parquet data__store__fleet__pcs_base.parquet archive__data_old__fleet.parquet_v3; do
  $P/b1_profile.py $s --force > /dev/null 2>&1
done
for step in c2_join_map c3_within_source_ids c1_sources_csv d1_weekly d2_chart e1_surprises; do
  $P/$step.py > docs/eda/step0/_work/finish_$step.out 2>&1
  echo "$(date '+%F %T') FINISH end $step rc=$?" >> docs/eda/step0/run.log
done
echo "$(date '+%F %T') FINISH ALL DONE" >> docs/eda/step0/run.log
