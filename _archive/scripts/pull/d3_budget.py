#!/usr/bin/env python3
"""Prompt D3 step 6: disk budget. Measures from the frames built so far how much room Prompt 11g needs and writes
runs/2026-10-24_D3/disk_budget.json (re-read by the runner; free space is measured live)."""
import glob
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_env import K  # noqa: E402
import d3_specs as S  # noqa: E402

import pyarrow.parquet as pq  # noqa: E402

ROOT = K.ROOT
# 1) frames built so far: bytes per cell and rows per week (v6 / 11c training frames, 152 columns)
fr = []
for f in sorted(glob.glob(str(ROOT / "data" / "examples_11c" / "*.parquet")) + glob.glob(str(ROOT / "data" / "examples_v6" / "*.parquet"))):
    m = pq.ParquetFile(f).metadata
    fr.append((os.path.basename(f), m.num_rows, m.num_columns, os.path.getsize(f)))
bpc = sum(x[3] for x in fr) / sum(x[1] * x[2] for x in fr)
rows_max = max(x[1] for x in fr)
rows_mean = sum(x[1] for x in fr) / len(fr)
base_cols = fr[0][2]
# 2) D3 readings (every non-key column of every non-domain query), each tested as 9 summaries over the window
readings = sum(sum((s.get("est") or {}).get(k, 0) for k in ("num", "cat", "cnt", "days")) for s in S.SPECS.values() if s["kind"] != "domain")
cols_all = base_cols + 9 * readings
weeks = 35
per_week_mb = rows_max * cols_all * bpc / 1e6
frame_cfg_gb = weeks * per_week_mb / 1e3                 # one (window, min-data) configuration, 35 training weeks, ALL D3 columns
frame_base_gb = weeks * rows_max * base_cols * bpc / 1e9  # same, current 152 columns
configs = 6 * 2
free = K.free_gb()
STORE_FACTOR = 0.65      # the store's parquet per gz GB of a D3 download (telemetry: 10.2 B/row parquet vs 17.4 B/row gz = 0.59, + margin)
TEMP_GB = 1.0            # merge / concat working space of the store build
SNOW_GZ_GB = 1.0         # 1.65 M tickets x 0.6 KB gz (23 Oct: 14,575 rows = 8.7 MB gz)
SNOW_REBUILD_GB = 0.5    # tickets rebuilt into data/tickets (0.85 GB for 21 weeks today)
keep_free = K.MIN_FREE_GB + frame_cfg_gb + TEMP_GB + SNOW_REBUILD_GB
out = {
    "measured_frames": {"files": len(fr), "bytes_per_cell": round(bpc, 3), "rows_max_per_week": rows_max, "rows_mean_per_week": round(rows_mean),
                        "columns_now": base_cols, "mb_per_week_now": round(sum(x[3] for x in fr) / len(fr) / 1e6, 2)},
    "d3_readings_total": readings, "frame_columns_with_all_d3_as_9_summaries": cols_all,
    "one_config_35_weeks_gb_now": round(frame_base_gb, 2), "one_config_35_weeks_gb_with_all_d3": round(frame_cfg_gb, 2),
    "all_12_configs_if_kept_gb_with_all_d3": round(frame_cfg_gb * configs, 1),
    "built_one_at_a_time": True,
    "store_factor_parquet_per_gz": STORE_FACTOR, "temp_gb": TEMP_GB, "snow_gz_gb": SNOW_GZ_GB, "snow_rebuild_gb": SNOW_REBUILD_GB,
    "floor_gb": K.MIN_FREE_GB,
    "keep_free_after_d3_gb": round(keep_free, 2),
    "free_now_gb": round(free, 2),
    "max_orion_d3_gz_gb": round(max(0.0, (free - keep_free - SNOW_GZ_GB) / (1 + STORE_FACTOR)), 2),
    "formula": "11g room = one configuration's frames (35 weeks x rows_max x columns x bytes_per_cell, built one config at a time) "
               "+ temp + tickets rebuild; each gz GB downloaded also needs 0.65 GB for the store build; "
               "max Orion D3 gz = (free - (15 + frame + temp + tickets rebuild) - ServiceNow gz) / 1.65",
}
(K.RUN / "disk_budget.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
