#!/usr/bin/env python3
"""Prompt 11f step 1 (raw parse stage): what scripts/build_fleet_store.py telemetry() drops or changes while turning
the raw fleet_uniform files (W31-W39; W40-W43 not read) of the four core tables into one row per PC per day.

Per table and week: raw rows; rows dropped for an empty computer_name; rows dropped for a load_date that is not a
date; PC-days kept; PC-days with more than one raw row (the maximum of each reading is kept); per reading, raw values
that are present but become missing under ingest.parse_value's rules (sentinels such as '[no results]', 'not
available...', any value containing 'error'); events: rows whose category is empty or starts with '[' (counted in
no reading). Rows are only read. Writes runs/2026-10-24_11f/step1_raw_parse.csv and .json.
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import build_fleet_store as B  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402

RUN = ROOT / "runs" / "2026-10-24_11f"
WEEKS = [f"2026-W{w:02d}" for w in range(31, 40)]
TABLES = {"device_performance_daily_summary": list(I.PERF_FIELDS.values()),
          "device_daily_detail": list(I.DETAIL_FIELDS.values()),
          "device_performance_event_daily_summary": ["event_match_count"],
          "application_crash_daily_log": ["crash_count"]}


def main():
    t0 = time.time()
    out = []
    for wk in WEEKS:
        for table, fields in TABLES.items():
            t1 = time.time()
            con = B.con_()
            con.execute("SET memory_limit='6GB'")
            con.execute("SET max_temp_directory_size='2GB'")
            extra = ["event_category"] if table.endswith("event_daily_summary") else \
                ["process_name"] if table == "application_crash_daily_log" else []
            src = B.src(table, wk, ["computer_name", "load_date"] + extra + fields)
            ok = "computer_name IS NOT NULL AND trim(computer_name) != ''"
            okd = "length(substr(load_date, 1, 10)) = 10 AND TRY_CAST(substr(load_date, 1, 10) AS DATE) IS NOT NULL"
            lost = ", ".join(f"count(*) FILTER (WHERE {f} IS NOT NULL AND trim({f}) != '' AND pv({f}) IS NULL) AS lost_{f}"
                             for f in fields)
            nul = ", ".join(f"count(*) FILTER (WHERE {f} IS NULL OR trim({f}) = '') AS null_{f}" for f in fields)
            ev = (", count(*) FILTER (WHERE coalesce(event_category, '') = '' OR starts_with(event_category, '[')) "
                  "AS event_rows_no_category") if extra == ["event_category"] else ""
            r = con.execute(f"""SELECT count(*) AS raw_rows,
                    count(*) FILTER (WHERE NOT ({ok})) AS rows_no_name,
                    count(*) FILTER (WHERE ({ok}) AND NOT ({okd})) AS rows_bad_date,
                    {lost}, {nul} {ev} FROM {src}""").df().iloc[0].to_dict()
            key = f"lower(trim(computer_name)), substr(load_date, 1, 10)" + (", lower(coalesce(event_category, ''))"
                                                                             if extra == ["event_category"] else
                                                                             ", coalesce(process_name, '')" if extra else "")
            d = con.execute(f"""SELECT count(*) AS keys, count(*) FILTER (WHERE n > 1) AS keys_multi,
                                       sum(n) FILTER (WHERE n > 1) AS rows_in_multi
                                FROM (SELECT {key}, count(*) AS n FROM {src} WHERE {ok} AND {okd} GROUP BY {key})""").df().iloc[0]
            pcd = con.execute(f"""SELECT count(*) FROM (SELECT DISTINCT lower(trim(computer_name)), substr(load_date, 1, 10)
                                  FROM {src} WHERE {ok} AND {okd})""").fetchone()[0]
            con.close()
            rec = {"table": table, "week": wk, **{k: int(v) for k, v in r.items()}, "pc_days": int(pcd),
                   "dedup_keys": int(d["keys"]), "dedup_keys_with_several_rows": int(d["keys_multi"]),
                   "rows_in_those_keys": int(d["rows_in_multi"] or 0), "seconds": round(time.time() - t1, 1)}
            out.append(rec)
            print(time.strftime("%H:%M:%S"), wk, table, {k: rec[k] for k in ("raw_rows", "rows_no_name", "rows_bad_date",
                                                                             "dedup_keys_with_several_rows", "seconds")}, flush=True)
            pd.DataFrame(out).to_csv(RUN / "step1_raw_parse.csv", index=False)
    (RUN / "step1_raw_parse.json").write_text(json.dumps({"prompt": "Prompt 11f", "weeks": WEEKS, "rows": out,
                                                         "seconds": round(time.time() - t0, 1)}, indent=1))


if __name__ == "__main__":
    main()
