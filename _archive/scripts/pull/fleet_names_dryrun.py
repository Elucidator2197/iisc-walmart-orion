#!/usr/bin/env python3
"""Prompt 11e step 6: DRY RUN ONLY (free, no data read) of the pull that step 6 (a) drivers / apps, (b) and (c) would
need: for every fleet PC, each driver and installed app with each version and its first and last day seen (27 Jul -
21 Oct, as fleet_agg). The fleet_agg pull of Prompt 10b kept only daily counts, so names are not in the store.
Nothing is pulled: a real pull needs your approval of the cost printed here.

  python3 scripts/pull/fleet_names_dryrun.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_11e"
K.QUERY_LOG = K.RUN / "query_log_names_dryrun.csv"
K.LOG = K.RUN / "names_dryrun.log"
import bq as B  # noqa: E402
import pull_option_a as PA  # noqa: E402

HOST, SRC = PA.HOST, B.SOURCE_DATASET
START, END = "2026-07-27", "2026-10-21"


def sql(table, name, ver):
    return f"""
SELECT {HOST} AS host, {name} AS name, {ver} AS ver, MIN(load_date) AS first_seen, MAX(load_date) AS last_seen,
       COUNT(DISTINCT load_date) AS days
FROM `{SRC}.{table}`
WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL AND {name} IS NOT NULL
GROUP BY host, name, ver"""


def main():
    cl = B.client()
    p = B.scalars(start=START, end=END)
    res = {}
    for t, n, v in (("device_drivers_daily_detail", "driver_name", "driver_version"),
                    ("installed_application_daily_detail", "application_name", "application_version")):
        b = B.dry(cl, sql(t, n, v), p, f"11e names dry run: {t}", "data")
        res[t] = {"bytes": b, "gb": round(b / 1e9, 1), "usd_list_price": round(b / 1e12 * K.USD_PER_TB, 2), "sql": sql(t, n, v)}
    (K.RUN / "names_dryrun.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "sql"} for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main()
