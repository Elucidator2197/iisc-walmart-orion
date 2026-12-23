#!/bin/sh
# re-run the ticket sources with the corrected date handling (full data, text columns summarised separately)
cd "$(dirname "$0")/../../../.."
export STEP0_MATERIALIZE=1
for s in data__store__tickets__W.parquet data__store__tickets___by_folder__W.parquet data__raw__snow__incidents.jsonl_gz \
         data__incoming__snow_incidents_week_W_ext.jsonl_gz data__incoming__snow_completeness__snow_completeness_D.jsonl_gz \
         data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz archive__data_old__tickets.parquet archive__demo__data__monthly_pull.jsonl; do
  .venv/bin/python -I docs/eda/step0/scripts/b1_profile.py "$s" --force
done
STEP0_MATERIALIZE=0 STEP0_SAMPLE_MOD=20 .venv/bin/python -I docs/eda/step0/scripts/b1_profile.py data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet --force
