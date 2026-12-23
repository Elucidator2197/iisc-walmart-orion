#!/usr/bin/env python3
"""Prompt 5g, step 1 - which PCs and days need the extra tables (read only; writes data/incoming/backfill_extra/pc_lists/).

An example (configs/splits.yaml v5, groups.examples(), v5 labels, any role, W35-W41) needs the 28 days
end-27 .. end, end = reference day - GAP (3), clipped to 27 Jul .. 7 Oct. A PC-day counts as NEEDED when it lies in the
window of any of the PC's examples AND the PC has core telemetry that day (a PC that did not report cannot have extra
rows). It counts as COVERED when the store (data/daily/extra) holds a row for that PC and day in any table that is
written every reporting day (performance categories, app performance, hygiene, top processes, network adapter, DHCP,
driver errors, battery, Wi-Fi; the two event logs only have rows on days with events, so they do not count).
The pull list is, per PC, the contiguous runs of NEEDED-but-not-COVERED days.

  python3 scripts/pull/backfill_lists.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import groups as G  # noqa: E402

OUT = K.INCOMING / "pc_lists" / "backfill_extra"
D0, D_END = pd.Timestamp("2026-07-27"), pd.Timestamp("2026-10-07")
DAILY_TABLES = ["device_performance_category_daily_detail", "application_performance_daily_summary",
                "hygiene_checks_daily_summary", "top_process_metric_daily_detail", "network_adapter_daily_detail",
                "dhcp_interface_daily_detail", "device_driver_errors_daily_detail", "battery_daily_detail",
                "wireless_network_daily_detail"]
ALL_TABLES = DAILY_TABLES + ["system_events_daily_log", "event_details_daily_log"]
SPAN = G.SPAN       # 27: the window is end-27 .. end


def day_index(s):
    return (pd.to_datetime(s) - D0).dt.days.to_numpy()


def store_days(table, con):
    """distinct (pc_key, day index) of one extra table in the store."""
    p = f"'{C.DAILY / 'extra' / table}/*.parquet'"
    df = con.execute(f"SELECT DISTINCT pc_key, TRY_CAST(day AS DATE) AS d FROM {p} WHERE pc_key IS NOT NULL AND "
                     f"TRY_CAST(day AS DATE) IS NOT NULL").df()
    df["i"] = day_index(df["d"])
    return df[["pc_key", "i"]]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ex = G.examples()
    ex = ex[ex["label_hw_v5"].notna() | ex["label_any_v5"].notna()].reset_index(drop=True)
    ex["end_date"] = [F.from_day(int(d)) for d in ex["end_day"]]
    ex["end_date"] = pd.to_datetime(ex["end_date"])
    pcs = sorted(ex["host"].unique())
    pidx = {h: i for i, h in enumerate(pcs)}
    n_days = (D_END - D0).days + 1                     # day index 0 = 27 Jul ... 72 = 7 Oct
    K.log(f"[lists] {len(ex):,} v5 examples, {len(pcs):,} PCs, window days 27 Jul..7 Oct ({n_days})")
    # needed days per PC (difference array over each example's window)
    diff = np.zeros((len(pcs), n_days + 1), dtype=np.int32)
    lo = np.clip(((ex["end_date"] - pd.Timedelta(days=SPAN)) - D0).dt.days.to_numpy(), 0, n_days)
    hi = np.clip((ex["end_date"] - D0).dt.days.to_numpy() + 1, 0, n_days)
    rows = ex["host"].map(pidx).to_numpy()
    for r, a, b in zip(rows, lo, hi):
        if b > a:
            diff[r, a] += 1
            diff[r, b] -= 1
    window = np.cumsum(diff[:, :n_days], axis=1) > 0                     # (PCs, days) inside some example window
    con = duckdb.connect(config={"threads": 8, "memory_limit": "10GB"})
    tel = con.execute(f"SELECT DISTINCT pc_key, CAST(date AS DATE) AS d FROM '{C.DAILY / 'telemetry'}/*.parquet'").df()
    tel["i"] = day_index(tel["d"])
    tel = tel[tel["pc_key"].isin(pidx) & tel["i"].between(0, n_days - 1)]
    has_tel = np.zeros_like(window)
    has_tel[tel["pc_key"].map(pidx).to_numpy(), tel["i"].to_numpy()] = True
    cover = {}
    for t in ALL_TABLES:
        s = store_days(t, con)
        s = s[s["pc_key"].isin(pidx) & s["i"].between(0, n_days - 1)]
        m = np.zeros_like(window)
        m[s["pc_key"].map(pidx).to_numpy(), s["i"].to_numpy()] = True
        cover[t] = m
        K.log(f"  store coverage {t}: {int(m.any(axis=1).sum()):,} of {len(pcs):,} example PCs have any row")
    covered = np.zeros_like(window)
    for t in DAILY_TABLES:
        covered |= cover[t]
    needed = window & has_tel
    missing = needed & ~covered
    # ---- per PC: contiguous runs of missing days
    runs = []
    for i in np.flatnonzero(missing.any(axis=1)):
        d = np.flatnonzero(missing[i])
        starts = np.r_[d[0], d[np.flatnonzero(np.diff(d) > 1) + 1]]
        ends = np.r_[d[np.flatnonzero(np.diff(d) > 1)], d[-1]]
        for a, b in zip(starts, ends):
            runs.append((pcs[i], int(a), int(b)))
    runs = pd.DataFrame(runs, columns=["pc_key", "a", "b"])
    reg = ST.pcs_v5().drop_duplicates("pc_key").set_index("pc_key")["host"]
    runs["host"] = runs["pc_key"].map(reg)
    runs["from_day"] = (D0 + pd.to_timedelta(runs["a"], unit="D")).dt.strftime("%Y-%m-%d")
    runs["to_day"] = (D0 + pd.to_timedelta(runs["b"], unit="D")).dt.strftime("%Y-%m-%d")
    runs[["pc_key", "host", "from_day", "to_day"]].to_csv(OUT / "missing_runs.csv", index=False)
    # ---- every example PC (for the logged-in user column)
    pd.DataFrame({"pc_key": pcs, "host": [reg.get(p) for p in pcs]}).to_csv(OUT / "example_pcs.csv", index=False)
    # ---- examples: window coverage before the backfill
    ex["pc_i"] = rows
    ex["need_days"] = [int(needed[r, a:b].sum()) for r, a, b in zip(rows, lo, hi)]
    ex["covered_days"] = [int((needed & covered)[r, a:b].sum()) for r, a, b in zip(rows, lo, hi)]
    ex["missing_days"] = ex["need_days"] - ex["covered_days"]
    ex["gap"] = np.where(ex["missing_days"] == 0, "complete",
                         np.where(ex["covered_days"] == 0, "no extra rows at all", "partly covered"))
    ex[["host", "ref_date", "week", "role", "end_date", "need_days", "covered_days", "missing_days", "gap"]] \
        .to_parquet(OUT / "examples_window_coverage.parquet", index=False)
    wk = ex.pivot_table(index="week", columns="gap", values="host", aggfunc="size", fill_value=0)
    wk["examples"] = wk.sum(axis=1)
    wk["pcs_to_pull"] = ex[ex["missing_days"] > 0].groupby("week")["host"].nunique()
    wk.to_csv(OUT / "gap_by_week.csv")
    print(wk.to_string())
    pc_days = int(missing.sum())
    c = {"v5_examples": len(ex), "example_pcs": len(pcs), "pcs_with_missing_days": int(missing.any(axis=1).sum()),
         "runs": len(runs), "missing_pc_days": pc_days,
         "pcs_no_short_host": int(runs["host"].isna().sum()),
         "pcs_with_zero_extra_coverage_in_needed_days": int(((needed & covered).sum(axis=1) == 0)[needed.any(axis=1)].sum()),
         "needed_pc_days": int(needed.sum()), "covered_pc_days": int((needed & covered).sum())}
    (OUT / "counts.json").write_text(json.dumps(c, indent=1))
    K.log("[lists] " + json.dumps(c))


if __name__ == "__main__":
    main()
