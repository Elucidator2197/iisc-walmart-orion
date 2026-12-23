#!/usr/bin/env python3
"""Prompt 11b item 2 - ServiceNow tickets for the weeks before W35, newest first (W34, W33, ... back to 1 Jun), into
data/incoming/snow_history/. Same fields, paging and checks as scripts/pull/snow_pull.py (imported), with:
  * date_filter "Last 365 days": the earlier "Last 60 days" cuts days older than ~60 days off (probe of 23 Oct: 23 Aug 6,246
    rows with 60 days, 8,826 with the wider filter; 1 Jun 771 vs 17,837)
  * a 2-hour clock: no older week is started if it would run past it; the week in progress is finished.
Own state / log in runs/2026-10-23_pull/ (state_snow_history.json, pull_snow_history.log).
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-23_pull"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_snow_history.json", K.RUN / "pull_snow_history.log", K.RUN / "query_log_snow_history.csv"
import snow_pull as S  # noqa: E402  (its STAGE is now runs/2026-10-23_pull/staging_snow)

S.SN["DATE_FILTER"] = "Last 365 days"
LIMIT_S = 2 * 3600
FIRST_DAY = date(2026, 6, 1)
WORKERS = 7


def week_days(monday):
    return [monday + timedelta(days=i) for i in range(7)]


def main():
    t0 = time.time()
    monday = date(2026, 8, 17)          # W34
    weeks = []
    while monday >= FIRST_DAY:
        y, w, _ = monday.isocalendar()
        weeks.append({"key": f"{y}-W{w:02d}", "out": f"snow_history/snow_incidents_week_{y}-W{w:02d}.jsonl.gz",
                      "days": week_days(monday), "notes": f"history week before W35; date_filter {S.SN['DATE_FILTER']}"})
        monday -= timedelta(days=7)
    K.log(f"[snow_history] {len(weeks)} weeks W34 -> {weeks[-1]['key']}; limit {LIMIT_S // 3600} h; free {K.free_gb():.1f} GB")
    done_times = []
    reached = None
    for f in weeks:
        if (K.INCOMING / f["out"]).exists():
            reached = f["key"]
            continue
        el = time.time() - t0
        est = sum(done_times) / len(done_times) if done_times else 0
        if el + est > LIMIT_S:
            K.log(f"[snow_history] STOP: {el / 60:.0f} min used, a week takes about {est / 60:.0f} min; not starting {f['key']}")
            K.update_state("stopped", {"before": f["key"], "elapsed_min": round(el / 60), "est_week_min": round(est / 60)})
            break
        ts = time.time()
        K.check_disk()
        failed = {}
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            for d, st, err in ex.map(S.safe_fetch, f["days"]):
                if err:
                    failed[str(d)] = err
        if failed:
            K.log(f"[snow_history] {f['key']}: days failed {failed}; not assembled, re-run resumes")
            K.update_state(f"failed/{f['key']}", failed)
            break
        S.assemble(f)
        done_times.append(time.time() - ts)
        reached = f["key"]
        K.update_state("reached", {"week": reached, "elapsed_min": round((time.time() - t0) / 60)})
    K.log(f"[snow_history] finished; reached {reached}; {(time.time() - t0) / 60:.0f} min; free {K.free_gb():.1f} GB")


if __name__ == "__main__":
    main()
