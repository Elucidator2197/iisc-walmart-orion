#!/usr/bin/env python3
"""Prompt 5g, step 3 - expected coverage per table and week once the backfill is filed (read only).

For every v5 example (W35-W41, any role) and every extra table: does the PC have at least one row of that table in the
example's window (28 days ending reference day - GAP, within 27 Jul .. 7 Oct)? 'before' = the store (data/daily/extra);
'after' = the store plus data/incoming/backfill_extra. For the user column: PC-days with a non-empty last_logged_in_user.
Also: needed PC-days (core telemetry in a window) still without any row after filing.
Writes runs/2026-10-22_pull/backfill_coverage_by_week.csv and backfill_coverage_summary.csv. Never touches data/.

  .venv/bin/python scripts/pull/backfill_coverage.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

LISTS = K.INCOMING / "pc_lists" / "backfill_extra"
D0 = pd.Timestamp("2026-07-27")
N_DAYS = (pd.Timestamp("2026-10-07") - D0).days + 1
TABLES = ["device_performance_category_daily_detail", "system_events_daily_log", "hygiene_checks_daily_summary",
          "battery_daily_detail", "device_driver_errors_daily_detail", "application_performance_daily_summary",
          "top_process_metric_daily_detail", "wireless_network_daily_detail", "network_adapter_daily_detail",
          "dhcp_interface_daily_detail", "event_details_daily_log", "device_daily_detail:last_logged_in_user"]
DAILY = TABLES[:2] + TABLES[2:4] + [t for t in TABLES[4:9]]            # tables with a row on every reporting day
EVERY_DAY = ["device_performance_category_daily_detail", "application_performance_daily_summary", "hygiene_checks_daily_summary",
             "top_process_metric_daily_detail", "network_adapter_daily_detail", "dhcp_interface_daily_detail",
             "device_driver_errors_daily_detail", "battery_daily_detail", "wireless_network_daily_detail"]


def di(s):
    return (pd.to_datetime(s) - D0).dt.days.to_numpy()


def matrix(df, pidx, host_col):
    m = np.zeros((len(pidx), N_DAYS), dtype=bool)
    i = di(df["d"])
    ok = (i >= 0) & (i < N_DAYS) & df[host_col].isin(pidx).to_numpy()
    if ok.any():
        m[df.loc[ok, host_col].map(pidx).astype(int).to_numpy(), i[ok].astype(int)] = True
    return m


def main():
    con = duckdb.connect(config={"threads": 8, "memory_limit": "10GB"})
    ex = pd.read_parquet(LISTS / "examples_window_coverage.parquet")
    pcs = sorted(ex["host"].unique())
    pidx = {p: i for i, p in enumerate(pcs)}
    reg = ST.pcs_v5()
    short_to_keys = reg[reg["pc_key"].isin(pidx)].groupby("host")["pc_key"].agg(list)
    ex["lo"] = np.clip(((pd.to_datetime(ex["end_date"]) - pd.Timedelta(days=27)) - D0).dt.days.to_numpy(), 0, N_DAYS)
    ex["hi"] = np.clip((pd.to_datetime(ex["end_date"]) - D0).dt.days.to_numpy() + 1, 0, N_DAYS)
    rows = ex["host"].map(pidx).to_numpy()
    tel = con.execute(f"SELECT DISTINCT pc_key, CAST(date AS DATE) AS d FROM '{C.DAILY / 'telemetry'}/*.parquet'").df()
    tel_m = matrix(tel, pidx, "pc_key")
    out, store_cov, after_cov = [], {}, {}
    for t in TABLES:
        table, col = (t.split(":") + [None])[:2]
        flt = f" AND {col} IS NOT NULL AND trim({col}) <> ''" if col else ""
        s = con.execute(f"SELECT DISTINCT pc_key, TRY_CAST(day AS DATE) AS d FROM '{C.DAILY / 'extra' / table}/*.parquet' "
                        f"WHERE pc_key IS NOT NULL{flt}").df()
        before = matrix(s, pidx, "pc_key")
        files = sorted((K.INCOMING / "backfill_extra").glob(f"orion_week_*/{table}.jsonl.gz"))
        after = before.copy()
        n_new_rows = 0
        if files:
            cols = {"computer_name": "VARCHAR", "load_date": "VARCHAR", **({col: "VARCHAR"} if col else {})}
            lst = "[" + ", ".join(f"'{f}'" for f in files) + "]"
            b = con.execute(f"SELECT DISTINCT lower(split_part(computer_name, '.', 1)) AS host, CAST(load_date AS DATE) AS d "
                            f"FROM read_json({lst}, format='newline_delimited', columns={cols}) WHERE 1=1"
                            + (f" AND {col} IS NOT NULL AND trim({col}) <> ''" if col else "")).df()
            b["pc_key"] = b["host"].map(short_to_keys)
            b = b.explode("pc_key").dropna(subset=["pc_key"])
            after |= matrix(b[["pc_key", "d"]], pidx, "pc_key")
            n_new_rows = len(b)
        store_cov[t], after_cov[t] = before, after
        has_b = np.array([before[r, a:b_].any() for r, a, b_ in zip(rows, ex["lo"], ex["hi"])])
        has_a = np.array([after[r, a:b_].any() for r, a, b_ in zip(rows, ex["lo"], ex["hi"])])
        for w, g in ex.assign(b=has_b, a=has_a).groupby("week"):
            out.append({"table": t, "week": w, "examples": len(g), "with_data_before": int(g["b"].sum()),
                        "with_data_after": int(g["a"].sum()), "share_before": round(g["b"].mean(), 4),
                        "share_after": round(g["a"].mean(), 4)})
        K.log(f"[coverage] {t}: examples with data {int(has_b.sum()):,} -> {int(has_a.sum()):,} of {len(ex):,}")
    df = pd.DataFrame(out)
    df.to_csv(K.RUN / "backfill_coverage_by_week.csv", index=False)
    # needed PC-days (core telemetry in some window) still without any row of a daily-written table
    win = np.zeros((len(pcs), N_DAYS + 1), dtype=np.int32)
    for r, a, b_ in zip(rows, ex["lo"], ex["hi"]):
        if b_ > a:
            win[r, a] += 1
            win[r, b_] -= 1
    needed = (np.cumsum(win[:, :N_DAYS], axis=1) > 0) & tel_m
    cov_b = np.zeros_like(needed)
    cov_a = np.zeros_like(needed)
    for t in EVERY_DAY:
        cov_b |= store_cov[t]
        cov_a |= after_cov[t]
    s = {"needed_pc_days": int(needed.sum()), "covered_before": int((needed & cov_b).sum()), "covered_after": int((needed & cov_a).sum()),
         "still_missing_after": int((needed & ~cov_a).sum()),
         "pcs_still_missing_any_day": int((needed & ~cov_a).any(axis=1).sum())}
    pd.DataFrame([s]).to_csv(K.RUN / "backfill_coverage_summary.csv", index=False)
    K.log("[coverage] " + str(s))
    piv = df.pivot_table(index="table", columns="week", values="share_after")
    pivb = df.pivot_table(index="table", columns="week", values="share_before")
    pd.set_option("display.width", 250)
    print("BEFORE (share of examples with data)"); print((pivb * 100).round(0).astype(int).to_string())
    print("AFTER filing"); print((piv * 100).round(0).astype(int).to_string())


if __name__ == "__main__":
    main()
