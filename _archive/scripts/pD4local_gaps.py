#!/usr/bin/env python3
"""Prompt D4-local step 2: the gap table, largest first. Local files only. Classes:
  B  build only: the raw files hold PC-days (or tickets / weeks) that the store lacks. Core readings: exact per-day
     match by pc_key (core_b_days.csv). Tickets: tickets_days.csv (store count < file count). Users W43: newest_users is
     not merged with fleet_users W43. Pulls with no store layer at all (D3 pulls, fleet extra tables) are listed once per
     table as 'no store layer' (not as days).
  D  impossible days: periods that are not a date between 2025-09-01 and 2026-10-24 (from local_counts.csv).
  P  partial days: PCs per day below 90% of the median of the same series (tickets: rows below 90% of the median of the
     same weekday). Series = the tables the fleet model uses: the fleet store, each fleet-wide raw table (fleet_uniform,
     fleet_agg, history pulls), each D3 pull, users per week, driver / app names per week, tickets. The store-PC pulls
     (option_a, sep_*, *_controls, oct_extend, new_pcs, text_pcs, backfill_extra) and data/daily (store PCs only, not
     used by v6 / v7) are left out: their PC lists are fixed by design, so a per-day share says nothing about the source.
  S  per series: first and last day held, and every day with no rows inside that range -> 'check in D4-source'.
Writes runs/2026-10-25_D4local/gaps.csv and series.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-25_D4local"
FLEETWIDE = {"fleet_uniform", "fleet_agg", "fleet_history", "fleet_history_2", "newest_readings", "older_readings",
             "retired_pcs", "retired_mac_other", "fleet_users", "newest_users"}


def main():
    c = pd.read_csv(RUN / "local_counts.csv")
    core = pd.read_csv(RUN / "core_b_days.csv")
    tk = pd.read_csv(RUN / "tickets_days.csv")
    G = []

    def add(cls, table, src, period, unit, raw, store, short, action, note=""):
        G.append({"class": cls, "table": table, "source": src, "unit": unit, "period": period, "raw": raw, "store": store,
                  "shortfall": short, "action": action, "note": note})
    # B: core readings
    for r in core[core["missing_from_store"] > 0].itertuples():
        add("B", "core readings (15)", r.source, r.day, "day", int(r.raw_pc_days), int(r.in_store), int(r.missing_from_store),
            "build: Prompt 11g step 0", "PC-days in the raw files not in data/fleet/telemetry")
    # B: tickets
    for r in tk[tk["store_minus_files"] < 0].itertuples():
        add("B", "tickets", "snow files -> data/tickets", r.day, "day", int(r.file_count), int(r.store_count), int(-r.store_minus_files),
            "build: Prompt 11g step 0", "tickets (by created day) in the files, not in data/tickets")
    # B: users W43
    u = c[(c["table"] == "device_user_weekly") & (c["period"] == "2026-W43")]
    nu = u.loc[u["pull"] == "newest_users", "pcs"].sum()
    add("B", "logged-in users", "newest_users (raw) vs fleet_users", "2026-W43", "week", int(nu), int(u.loc[u["pull"] == "fleet_users", "pcs"].sum()),
        int(nu), "build: Prompt 11g step 0", "22-23 Oct users of W43 are in a separate file, not merged with fleet_users W43")
    # B (table level): pulls with no store layer
    inc = c[(c["layer"] == "incoming") & (c["source"] == "orion")]
    for (t, pl), g in inc.groupby(["table", "pull"]):
        add("B", t, pl, f"{g['period'].min()} .. {g['period'].max()}", g["unit"].iloc[0], int(g["rows"].sum()), 0, int(g["rows"].sum()),
            "build: Prompt 11g step 0 (whole pull, no store layer yet)", "D3 pull in data/incoming, not filed, not built")
    # D: impossible days
    d = c[c["unit"] == "day"].copy()
    d["dt"] = pd.to_datetime(d["period"], errors="coerce")
    bad = d[d["dt"].isna() | (d["dt"] < "2025-09-01") | (d["dt"] > "2026-10-24")]
    for r in bad.itertuples():
        add("D", r.table, f"{r.layer}: {r.pull}", r.period, "day", int(r.rows), None, int(r.rows), "remove: Prompt 11g", "not a possible day")
    # series for P and S
    ok = d[~d.index.isin(bad.index)]
    ser = []
    for (layer, t, pl), g in ok.groupby(["layer", "table", "pull"]):
        if layer == "store" and pl == "data/daily/extra" or layer == "store" and pl == "data/daily/telemetry":
            continue
        if layer == "raw" and t != "incidents" and pl not in FLEETWIDE:
            continue
        if t == "incidents" and layer != "store":
            continue
        ser.append((layer, t, pl, g.sort_values("period")))
    # tickets: the union of the files, by created day
    tkf = tk.rename(columns={"day": "period", "file_count": "rows"})
    tkf["pcs"] = tkf["rows"]
    ser.append(("files", "incidents", "all ServiceNow files (created day)", tkf[tkf["rows"] > 0][["period", "rows", "pcs"]]))
    weeks = c[c["unit"] == "week"]
    for (layer, t, pl), g in weeks.groupby(["layer", "table", "pull"]):
        if layer == "raw" and pl not in FLEETWIDE:
            continue
        ser.append((layer, t, pl, g.sort_values("period")))
    S_rows = []
    for layer, t, pl, g in ser:
        g = g.copy()
        unit = "week" if str(g["period"].iloc[0]).count("W") else "day"
        if t == "incidents":
            wd = pd.to_datetime(g["period"]).dt.dayofweek
            med = g.groupby(wd)["rows"].transform("median")
            part = g[g["rows"] < 0.9 * med]
            for r, m in zip(part.itertuples(), med[part.index]):
                add("P", "tickets", f"{layer}: {pl}", r.period, unit, int(r.rows), None, int(m - r.rows), "check in D4-source",
                    f"rows {int(r.rows):,} < 90% of the weekday median {int(m):,}")
            medv = float(g["rows"].median())
        else:
            medv = float(g["pcs"].median())
            part = g[g["pcs"] < 0.9 * medv]
            for r in part.itertuples():
                add("P", t, f"{layer}: {pl}", r.period, unit, int(r.pcs), None, int(medv - r.pcs), "check in D4-source",
                    f"PCs {int(r.pcs):,} < 90% of the median {int(medv):,}")
        first, last = str(g["period"].min()), str(g["period"].max())
        if unit == "day":
            full = pd.date_range(first, last).strftime("%Y-%m-%d")
        else:
            y0, w0, y1, w1 = int(first[:4]), int(first[-2:]), int(last[:4]), int(last[-2:])
            full = [f"{y0}-W{w:02d}" for w in range(w0, w1 + 1)] if y0 == y1 else list(g["period"])
        miss = sorted(set(full) - set(g["period"].astype(str)))
        for m in miss:
            add("S", t, f"{layer}: {pl}", m, unit, 0, None, int(medv), "check in D4-source", "no rows inside the table's held range")
        S_rows.append({"layer": layer, "table": t, "pull": pl, "unit": unit, "first": first, "last": last, "periods_held": int(len(g)),
                       "periods_in_range": int(len(full)), "periods_missing": len(miss), "median_pcs": medv,
                       "partial_periods": int(len(part)), "rows": int(g["rows"].sum())})
    # perf category scores: more than half the days sit in the low period, so the median rule misses them; also flag
    # days below 90% of the usual level (90th percentile of the days), as Prompt D3 (PD3-27) measured it
    pc = c[c["pull"] == "d3_perf_category/perf_category_daily"]
    q = float(pc["pcs"].quantile(0.9))
    for r in pc[(pc["pcs"] < 0.9 * q) & (pc["pcs"] >= 0.9 * pc["pcs"].median())].itertuples():
        add("P", r.table, "incoming: d3_perf_category/perf_category_daily", r.period, "day", int(r.pcs), None, int(q - r.pcs),
            "check in D4-source", f"PCs {int(r.pcs):,} < 90% of the usual level {int(q):,} (90th percentile; the median {int(pc['pcs'].median()):,} lies in the low period)")
    gp = pd.DataFrame(G)
    # actions that the saved evidence already settles
    api_eq = set(tk.loc[tk["status"] == "complete", "day"])
    m = (gp["class"] == "P") & (gp["table"] == "tickets") & gp["period"].isin(api_eq) & gp["source"].str.startswith("files")
    gp.loc[m, "action"] = "none: the saved API count is equal (a low day, e.g. 25 May Memorial Day)"
    m = (gp["class"] == "P") & gp["source"].str.contains("retired_")
    gp.loc[m, "action"] = "none: retired PCs drop out over time by definition (last day before 27 Jul)"
    m = (gp["class"] == "P") & (gp["table"] == "tickets") & gp["source"].str.startswith("store")
    gp.loc[m, "action"] = "build: the store copy is older than the files (B for these days)"
    m = (gp["class"] == "P") & (gp["source"] == "store: data/fleet/telemetry")
    gp.loc[m, "action"] = "build: same days as the B rows of fleet_history_2 (27-30 Apr)"
    order = {"B": 0, "D": 1, "P": 2, "S": 3}
    gp = gp.sort_values(["shortfall"], ascending=False, key=lambda s: s.fillna(0)).reset_index(drop=True)
    gp.insert(0, "rank", range(1, len(gp) + 1))
    gp.to_csv(RUN / "gaps.csv", index=False)
    pd.DataFrame(S_rows).to_csv(RUN / "series.csv", index=False)
    print(gp["class"].value_counts().to_dict())
    print(gp.groupby(["class", "table", "source"]).agg(n=("period", "size"), short=("shortfall", "sum"), first=("period", lambda x: min(map(str, x))), last=("period", lambda x: max(map(str, x)))).to_string())


if __name__ == "__main__":
    main()
