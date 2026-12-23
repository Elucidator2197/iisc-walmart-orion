#!/usr/bin/env python3
"""Prompt D4-local step 3: tickets per day, local only (no ServiceNow call).

File count = distinct ticket numbers over every ServiceNow file we hold (data/raw/snow/incidents/*, data/incoming/
snow_* and D4_tickets), by sys_created_on day (the API's day filter is sys_created_on, so the API count is per created
day). Store count = data/tickets by created day. API count = the saved checks:
  * Prompt 11b (all_results '2 ServiceNow history', per-week rows; per-day API totals in its evidence
    runs/2026-10-23_pull/state_snow_history.json), 1 Jun - 23 Aug;
  * Prompt 11d2 step 2a (all_results '2a ticket completeness'; per-day API totals in its evidence
    runs/2026-10-24_pull/ticket_completeness.json), 1 Jun - 21 Oct (the later check wins where both exist);
  * Prompt D3 step 2d (all_results 'D3 check: ServiceNow per-day count', one row per day), 1 Feb - 31 May and 23 Oct.
A day is 'top-up' when it has no saved check, or when the file count differs from the API count.
Writes runs/2026-10-25_D4local/tickets_days.csv.
"""

import glob
import json
import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-25_D4local"


def main():
    files = sorted(glob.glob(str(ROOT / "data/raw/snow/incidents/*/*.jsonl.gz")))
    files += sorted(glob.glob(str(ROOT / "data/incoming/snow_*/*.jsonl.gz"))) + sorted(glob.glob(str(ROOT / "data/incoming/snow_*.jsonl.gz")))
    files += sorted(glob.glob(str(ROOT / "data/incoming/D4_tickets/*.jsonl.gz")))
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB"})
    f = con.execute(f"""SELECT substr(sys_created_on, 1, 10) AS day, count(DISTINCT number) AS file_count, count(*) AS file_rows
                        FROM read_json({files}, format='newline_delimited', columns={{'number': 'VARCHAR', 'sys_created_on': 'VARCHAR'}},
                                       ignore_errors=true) GROUP BY 1""").df()
    st = con.execute(f"""SELECT substr(CAST(sys_created_on AS VARCHAR), 1, 10) AS day, count(DISTINCT number) AS store_count
                         FROM read_parquet({sorted(glob.glob(str(ROOT / 'data/tickets/2026-W*.parquet')))}) GROUP BY 1""").df()
    api = {}
    h = json.loads((ROOT / "runs/2026-10-23_pull/state_snow_history.json").read_text())["snow"]
    for wk, v in h.items():
        for d, n in (v.get("api_totals") or {}).items():
            api[d] = (int(n), "Prompt 11b (2 ServiceNow history; state_snow_history.json)")
    c = json.loads((ROOT / "runs/2026-10-24_pull/ticket_completeness.json").read_text())["per_day"]
    for d, v in c.items():
        if v.get("api_total") is not None:
            api[d] = (int(v["api_total"]), "Prompt 11d2 step 2a (ticket_completeness.json)")
    ar = pd.read_csv(ROOT / "outputs/results/all_results.csv", low_memory=False)
    d3 = ar[(ar["prompt"].astype(str) == "Prompt D3") & (ar["study"] == "D3 check: ServiceNow per-day count")]
    for r in d3.itertuples():
        m = re.search(r"rows written=(\d+)", str(r.setting_and_value))
        if m:
            api[str(r.what_was_tried)] = (int(m.group(1)) - int(float(r.score)), "Prompt D3 step 2d (all_results)")
    days = pd.date_range("2026-02-01", f["day"].max()).strftime("%Y-%m-%d")
    t = pd.DataFrame({"day": days}).merge(f, on="day", how="left").merge(st, on="day", how="left")
    t["api_count"] = t["day"].map(lambda d: api.get(d, (None, ""))[0])
    t["checked_by"] = t["day"].map(lambda d: api.get(d, (None, "no saved check"))[1])
    t[["file_count", "file_rows", "store_count"]] = t[["file_count", "file_rows", "store_count"]].fillna(0).astype(int)
    t["file_minus_api"] = t["file_count"] - t["api_count"]
    t["store_minus_files"] = t["store_count"] - t["file_count"]

    def status(r):
        if pd.isna(r["api_count"]):
            return "top-up: no saved check"
        if r["file_minus_api"] != 0:
            return f"top-up: files differ from the API by {int(r['file_minus_api']):+d}"
        return "complete"
    t["status"] = t.apply(status, axis=1)
    t["store_status"] = ["store holds every file ticket" if s == 0 else ("store lacks tickets (build: B)" if s < 0 else "store has more") for s in t["store_minus_files"]]
    t.to_csv(RUN / "tickets_days.csv", index=False)
    print(t["status"].value_counts().to_dict(), t["store_status"].value_counts().to_dict())
    print(t[t["status"] != "complete"][["day", "file_count", "api_count", "checked_by", "status"]].to_string())


if __name__ == "__main__":
    main()
