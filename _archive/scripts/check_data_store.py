#!/usr/bin/env python3
"""Checks that the data layers match the originals; writes data/_build/checks.json and prints a summary.

1. telemetry: the store rows of the option_a / option_a_topup PCs equal artifacts/telemetry.parquet exactly (the v4
   ingest output), the fresh-control rows equal artifacts/fresh/telemetry.parquet; rows and dates per week.
2. tickets: per ISO week, the same tickets as artifacts/incidents.parquet, with the same PC link and labels.
3. extra: every raw October row is accounted for (sum of n_raw over the October rows = raw rows) and every September
   row is either superseded or kept as unique; rows and dates per week.
4. raw: data/_build/raw_check.json (rows, first / last date and the PC set of every raw file, re-read from the
   compressed files, against the profile taken before the move).
5. duplicate short hostnames: PC-days where one short hostname reports more than one full computer name.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

BUILD = C.DATA / "_build"


def frame_equal(a, b):
    try:
        pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True), check_exact=True)
        return "identical"
    except AssertionError as e:
        return "DIFF: " + str(e)[:300]


def per_week(df, datecol):
    iso = pd.to_datetime(df[datecol]).dt.isocalendar()
    wk = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    g = df.assign(_w=wk).groupby("_w")[datecol]
    return {w: {"rows": int(n), "first": str(lo)[:10], "last": str(hi)[:10]}
            for w, n, lo, hi in zip(g.size().index, g.size(), g.min(), g.max())}


def main():
    res = {}
    # ------------------------------------------------------------------ telemetry
    tel = pd.concat([pd.read_parquet(f) for f in sorted((C.DAILY / "telemetry").glob("*.parquet"))], ignore_index=True)
    cols = ["host", "date"] + C.METRICS
    oct_main = tel[tel["pulls"].str.contains("option_a")].sort_values(["host", "date"])[cols]
    fresh = tel[tel["pulls"].str.contains("fresh_controls")].sort_values(["host", "date"])[cols]
    old = pd.read_parquet(C.TELEMETRY).sort_values(["host", "date"])[cols]
    oldf = pd.read_parquet(C.FRESH_TELEMETRY).sort_values(["host", "date"])[cols]
    res["telemetry"] = {
        "rows": len(tel), "vs_artifacts_telemetry_parquet": frame_equal(oct_main, old),
        "vs_artifacts_fresh_telemetry_parquet": frame_equal(fresh, oldf),
        "rows_from_september_only": int((~tel["pulls"].str.contains("option_a|fresh_controls")).sum()),
        "per_week_store": per_week(tel, "date"),
        "per_week_original": per_week(pd.concat([old, oldf]), "date")}
    res["telemetry"]["per_week_identical"] = res["telemetry"]["per_week_store"] == res["telemetry"]["per_week_original"]
    # ------------------------------------------------------------------ tickets
    tk = pd.concat([pd.read_parquet(f, columns=["number", "opened_at_ts", "linked_host", "ci_host", "link_match",
                                                "issue_type", "resolution", "is_device_health"])
                    for f in sorted(C.TICKETS_STORE.glob("*.parquet"))], ignore_index=True)
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "opened_at", "host", "ci_host", "match", "issue_type",
                                                "resolution", "is_hardware"])
    m = tk.merge(inc, on="number", how="outer", indicator=True)
    both = m[m["_merge"] == "both"]
    res["tickets"] = {
        "store_tickets": len(tk), "incidents_parquet_tickets": len(inc),
        "only_in_store": int((m["_merge"] == "left_only").sum()), "only_in_incidents": int((m["_merge"] == "right_only").sum()),
        "opened_at_differs": int((both["opened_at_ts"] != both["opened_at"]).sum()),
        "per_week_store": per_week(tk, "opened_at_ts"), "per_week_original": per_week(inc, "opened_at")}
    # link and labels, column by column (both frames have ci_host / issue_type / resolution: suffixes _s / _o)
    mm = tk.merge(inc, on="number", suffixes=("_s", "_o"))
    res["tickets"]["link_differs"] = int(((mm["linked_host"].fillna("") != mm["host"].fillna(""))
                                          | (mm["ci_host_s"].fillna("") != mm["ci_host_o"].fillna(""))
                                          | (mm["link_match"] != mm["match"])).sum())
    res["tickets"]["labels_differ"] = int(((mm["issue_type_s"] != mm["issue_type_o"])
                                           | (mm["resolution_s"] != mm["resolution_o"])
                                           | (mm["is_device_health"] != mm["is_hardware"].astype(bool))).sum())
    res["tickets"]["per_week_identical"] = res["tickets"]["per_week_store"] == res["tickets"]["per_week_original"]
    # ------------------------------------------------------------------ extra
    ext = json.load(open(BUILD / "extra.json"))
    res["extra"] = {}
    for t, st in ext.items():
        if "rows_written" not in st:
            continue
        d = pd.concat([pd.read_parquet(f, columns=["pulls", "n_raw"]) for f in sorted((C.DAILY / "extra" / t).glob("*.parquet"))])
        is_oct = d["pulls"].str.contains("option_a|fresh_controls")
        sup = st.get("supersession", {})
        res["extra"][t] = {"rows": int(len(d)), "october_raw_rows": st["october_rows"],
                           "october_raw_rows_accounted": int(d.loc[is_oct, "n_raw"].sum()),
                           "september_raw_rows": st["september_rows"],
                           "september_rows_superseded": sum(v["matched"] for v in sup.values()),
                           "september_rows_unique": sum(v["unique"] for v in sup.values()),
                           "weeks": len(st["weeks"])}
        e = res["extra"][t]
        e["october_lossless"] = e["october_raw_rows"] == e["october_raw_rows_accounted"]
        e["september_accounted"] = (e["september_rows_superseded"] + e["september_rows_unique"]) == e["september_raw_rows"]
    # ------------------------------------------------------------------ raw
    rc = BUILD / "raw_check.json"
    res["raw"] = json.load(open(rc)) if rc.exists() else "not run"
    # ------------------------------------------------------------------ duplicate short hostnames
    dd = pd.concat([pd.read_parquet(f, columns=["host", "day", "computer_name"])
                    for f in sorted((C.DAILY / "extra" / "device_daily_detail").glob("*.parquet"))])
    n = dd.groupby(["host", "day"])["computer_name"].nunique()
    res["duplicate_short_hostnames"] = {"pc_days_with_2plus_computer_names": int((n > 1).sum()),
                                        "short_hostnames_affected": int(n[n > 1].reset_index()["host"].nunique())}
    json.dump(res, open(BUILD / "checks.json", "w"), indent=1, default=str)
    short = {k: ({kk: vv for kk, vv in v.items() if not kk.startswith("per_week")} if isinstance(v, dict) and k != "extra"
                 else v) for k, v in res.items() if k != "raw"}
    short["raw"] = {k: (v if k != "differences" else len(v)) for k, v in res["raw"].items()} if isinstance(res["raw"], dict) else res["raw"]
    print(json.dumps(short, indent=1, default=str))


if __name__ == "__main__":
    main()
