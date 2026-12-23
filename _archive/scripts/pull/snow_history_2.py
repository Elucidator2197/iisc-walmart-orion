#!/usr/bin/env python3
"""Prompt D3 step 2 - ServiceNow tickets, API only (no BigQuery cost). Same fields, paging, sha256 and per-day API-count
check as scripts/pull/snow_history.py (snow_pull functions imported), date_filter "Last 365 days":
  snow_repull_D3/        23 Oct re-pulled whole (the first pull of it was partial: 13,748 vs weekday median 16,345)
  snow_history_2/        1 Feb - 31 May 2026, one file per ISO week, newest week first (W22 ... W05; W05 = 1 Feb only)
No day from 24 Oct to the day before the pull exists (pull day = 24 Oct, still a partial day, so it is not pulled).
Own state / log / manifest: runs/2026-10-24_D3/, data/incoming/PULL_MANIFEST_D3.csv. Output only to data/incoming/.
Resumable: re-run continues per day (staging in runs/2026-10-24_D3/staging_snow).
"""

import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

_TAG = "_b" if "--reverse" in sys.argv else ""      # second process (oldest weeks first): own state and log, shared staging / manifest
K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / f"state_snow_D3{_TAG}.json", K.RUN / f"pull_snow_D3{_TAG}.log", K.RUN / f"query_log_snow_D3{_TAG}.csv"
K.MANIFEST = K.INCOMING / "PULL_MANIFEST_D3.csv"
import snow_pull as S  # noqa: E402  (its STAGE is now runs/2026-10-24_D3/staging_snow)

S.SN["DATE_FILTER"] = "Last 365 days"
WORKERS = 7


def week_days(monday, first=None):
    return [d for d in (monday + timedelta(days=i) for i in range(7)) if first is None or d >= first]


def probe(days):
    """Free count calls (limit 1): API total for a few days with 'Last 365 days' and with no date_filter."""
    rows = []
    for d in days:
        out = {}
        for name, flt in (("last_365_days", "Last 365 days"), ("no_filter", "")):
            res = S.request({"filter": S.day_filter(d), "date_filter": flt, "offset": "0", "limit": "1"})
            out[name] = int(res.get("next", [{}])[0].get("totalRowCount", 0))
        rows.append({"day": str(d), **out, "equal": out["last_365_days"] == out["no_filter"]})
        K.log(f"[probe] {d}: {out}")
    p = K.RUN / "snow_probe_D3.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, ["day", "last_365_days", "no_filter", "equal"])
        w.writeheader()
        w.writerows(rows)
    return rows


def run_file(f):
    ts = time.time()
    K.check_disk()
    failed = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for d, st, err in ex.map(S.safe_fetch, f["days"]):
            if err:
                failed[str(d)] = err
    if failed:
        K.log(f"[snow_D3] {f['key']}: days failed {failed}; not assembled, re-run resumes")
        K.update_state(f"failed/{f['key']}", failed)
        return False
    S.assemble(f)
    K.log(f"[snow_D3] {f['key']} done in {(time.time() - ts) / 60:.1f} min")
    return True


def main():
    t0 = time.time()
    K.log(f"[snow_D3] start; free {K.free_gb():.1f} GB; date_filter {S.SN['DATE_FILTER']}")
    if not _TAG:
        probe([date(2026, 2, 1), date(2026, 3, 1), date(2026, 4, 15), date(2026, 5, 31), date(2026, 10, 23)])
    files = [{"key": "repull_2026-10-23", "out": "snow_repull_D3/snow_incidents_2026-10-23.jsonl.gz",
              "days": [date(2026, 10, 23)],
              "notes": "23 Oct re-pulled whole (first copy partial: 13,748 vs weekday median 16,345); Prompt D3"}]
    monday = date(2026, 5, 25)                                   # W22 (25-31 May)
    while monday >= date(2026, 1, 26):                           # W05 (26 Jan week) holds 1 Feb only
        y, w, _ = monday.isocalendar()
        files.append({"key": f"{y}-W{w:02d}", "out": f"snow_history_2/snow_incidents_week_{y}-W{w:02d}.jsonl.gz",
                      "days": week_days(monday, first=date(2026, 2, 1)),
                      "notes": f"Prompt D3 history 1 Feb-31 May; date_filter {S.SN['DATE_FILTER']}"})
        monday -= timedelta(days=7)
    K.log(f"[snow_D3] {len(files)} files: " + ", ".join(f["key"] for f in files))
    if _TAG:                       # oldest weeks first, never the 23 Oct re-pull; a week whose staging exists is another process's work
        files = [f for f in files if f["key"] != "repull_2026-10-23" and f["key"] < "2026-W12"][::-1]   # W05..W11; the first process does W22..W12
    for f in files:
        if (K.INCOMING / f["out"]).exists():
            continue
        if _TAG and any((S.STAGE / f"{d}.state.json").exists() or (S.STAGE / f"{d}.jsonl").exists() for d in f["days"]):
            K.log(f"[snow_D3{_TAG}] {f['key']}: staging exists (other process is on it) - stopping here")
            break
        if not run_file(f):
            break
    K.log(f"[snow_D3] finished in {(time.time() - t0) / 60:.0f} min; free {K.free_gb():.1f} GB")


if __name__ == "__main__":
    main()
