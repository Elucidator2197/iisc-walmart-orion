"""23-T: Table 3.5 on one definition. Read-only: saved daily readings (ISO weeks 28-35 only) and saved labels (population P) of company data; no model, no pull.

Unit  = one PC-Saturday of the fixed 50,000-PC sample (sorted unique PCs of eligible_all W22-W36, numpy default_rng(0).choice, reproduces the 20-D counts 45,589 / 1,916) on the Saturdays
        of weeks 8-14 (week 1 = ISO W22, so ISO W29-W35: 18 Jul .. 29 Aug 2026), where the PC was scored that Saturday (a row of eligible_all).
Stat  = mean of the daily values of the 7 days S-7 .. S-1 (the Saturday before to the Friday before S); missing days skipped; needs >= 4 days with a value. Markers -99999 / 99999 and
        battery health > 120 are missing (ew.frame_v3b.features.num).
Ticket window of S = day 1..7 after S (Sunday .. Saturday), as in the evaluation (RECONCILE_V1).

Run (project folder):  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/NORMALS_23T_scripts/n1_normals.py run1
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path("<project>")
os.chdir(ROOT)
from ew.frame_v3b import features as FE  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "run1"
OUT = ROOT / "reports" / "normals_23t"
OUT.mkdir(parents=True, exist_ok=True)
MIN_FREE_GB = 5
ISO_FIRST, ISO_LAST = 29, 35                       # weeks 8-14 (week 1 = ISO W22)
SATS = [pd.Timestamp.fromisocalendar(2026, w, 6) for w in range(ISO_FIRST, ISO_LAST + 1)]
D0 = SATS[0] - pd.Timedelta(days=7)                # first reading day used (11 Jul)
D1 = SATS[-1] - pd.Timedelta(days=1)               # last reading day used (28 Aug)
NDAY = (D1 - D0).days + 1                          # 49
MIN_DAYS = 4
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= MIN_FREE_GB, "free disk under floor"
assert SATS[0] == pd.Timestamp("2026-07-18") and SATS[-1] == pd.Timestamp("2026-08-29")

# ------------------------------------------------------------------------------------------------ scored PC-Saturdays, sample
el_all = pd.read_parquet(ROOT / "results/frame_v3b/frame/gap1/eligible_all.parquet", columns=["pc_key", "wk", "ref_day", "days"])
universe = np.unique(el_all["pc_key"].to_numpy())
sample = universe[np.random.default_rng(0).choice(len(universe), 50000, replace=False)]
sample_set = set(sample)
el = el_all[el_all["wk"].between(ISO_FIRST, ISO_LAST)].copy()
assert sorted(pd.to_datetime(el["ref_day"]).unique()) == SATS
el["w"] = el["wk"] - ISO_FIRST
log(f"universe {len(universe):,}; sample {len(sample):,}; scored PC-Saturdays weeks 8-14 {len(el):,}; per Saturday {el.groupby('w').size().tolist()}")

# ------------------------------------------------------------------------------------------------ tickets, day 1..7 after the Saturday
P = pd.read_parquet(ROOT / "results/issue_b_refresh/population/P.parquet", columns=["pc", "opened", "any_target"] + [f"t{i}" for i in range(8)])
P = P[P["any_target"]].copy()
day = pd.to_datetime(P["opened"]).dt.normalize()
sat = (day - pd.Timedelta(days=1)) - pd.to_timedelta(((day - pd.Timedelta(days=1)).dt.weekday - 5) % 7, unit="D")     # Saturday on or before (day - 1)
P["sat"] = sat
tk = P[P["sat"].isin(SATS)].copy()
tk["w"] = tk["sat"].map({s: i for i, s in enumerate(SATS)}).astype(int)
tk = tk.rename(columns={"pc": "pc_key"})
flag = tk.groupby(["pc_key", "w"])[[f"t{i}" for i in range(8)]].max()
flag["any8"] = True
el = el.merge(flag.reset_index(), on=["pc_key", "w"], how="left")
for c in [f"t{i}" for i in range(8)] + ["any8"]:
    el[c] = el[c].fillna(False).astype(bool)
el["in_sample"] = el["pc_key"].isin(sample_set)
log(f"tickets of the 8 issues in the 7 windows: {len(tk):,}; scored PC-Saturdays with one: {int(el['any8'].sum()):,} (sample {int((el['any8'] & el['in_sample']).sum()):,}); per issue {[int(el[f't{i}'].sum()) for i in range(8)]}")

# ------------------------------------------------------------------------------------------------ daily readings
need = np.unique(np.concatenate([sample, el.loc[el["any8"], "pc_key"].to_numpy()]))
pc_index = pd.Index(need)
log(f"PCs to read {len(need):,}")
con = duckdb.connect()
con.execute("SET threads=4; SET memory_limit='6GB'; SET preserve_insertion_order=false")
con.register("pcs_df", pd.DataFrame({"pc_key": need}))
con.execute("CREATE TEMP TABLE pcs AS SELECT * FROM pcs_df")
SP = FE.specs()
SOURCES = {"telemetry": ["perf_score", "cpu_util", "cpu_kernel", "mem_util", "disk_pct", "disk_free", "uptime", "event_total", "crash_count"],
           "system_events": ["evid_41"], "drverr": ["de_error_rows"], "netadapter": ["adapters"], "battery": ["bat_health_pct"]}


def read(spec_name: str, cols: list) -> tuple:
    """{col: float64 [PC, NDAY]} (NaN where no value) and row-present bool [PC, NDAY]; one row per PC-day (duplicates combined with max, as in the pipeline). Only ISO week files 28-35 are opened."""
    sp = SP[spec_name]
    files = [f for f in sp.files() if os.path.basename(f).startswith("2026-W") and ISO_FIRST - 1 <= int(os.path.basename(f)[6:8]) <= ISO_LAST]
    assert files and all(int(os.path.basename(f)[6:8]) <= ISO_LAST for f in files)
    parts = []
    c2 = duckdb.connect()
    for f in files:
        names = {r[0] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = "date" if "date" in names else "day"
        have = [x for x in cols if x in names]
        sel = ", ".join(FE.num('t."' + x + '"', x) + f' AS "{x}"' for x in have)
        parts.append(f"SELECT t.pc_key, CAST(t.{dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') t JOIN pcs p USING (pc_key) WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{D0.date()}' AND DATE '{D1.date()}'")
    c2.close()
    agg = ", ".join(f'max("{x}") AS "{x}"' for x in cols)
    df = con.execute(f"SELECT pc_key, day, {agg} FROM ({' UNION ALL BY NAME '.join(parts)}) GROUP BY pc_key, day").df()
    i = pc_index.get_indexer(df["pc_key"])
    o = (pd.to_datetime(df["day"]) - D0).dt.days.to_numpy()
    assert (i >= 0).all() and (o >= 0).all() and (o < NDAY).all()
    present = np.zeros((len(pc_index), NDAY), bool)
    present[i, o] = True
    out = {}
    for x in cols:
        A = np.full((len(pc_index), NDAY), np.nan)
        A[i, o] = df[x].to_numpy(dtype=np.float64)
        out[x] = A
    log(f"read {spec_name}: {len(files)} files, {len(df):,} PC-days")
    return out, present


DAILY, PRESENT = {}, {}
for sn, cols in SOURCES.items():
    d, pr = read(sn, cols)
    DAILY.update(d)
    PRESENT[sn] = pr
DAILY["disk_free_pct"] = 100.0 - DAILY["disk_pct"]

# ------------------------------------------------------------------------------------------------ statistic: 7-day mean before each Saturday
def stat7(A: np.ndarray, reduce: str = "mean") -> np.ndarray:
    """[PC, 7 Saturdays]: mean (or 'any' = share of values above 0 > 0, or 'last') of the daily values of S-7..S-1 with >= 4 days of values, else NaN."""
    out = np.full((A.shape[0], len(SATS)), np.nan)
    for w, s in enumerate(SATS):
        e = (s - D0).days
        blk = A[:, e - 7:e]
        n = np.isfinite(blk).sum(1)
        with np.errstate(all="ignore"):
            if reduce == "mean":
                v = np.nanmean(blk, axis=1)
            elif reduce == "any":
                v = np.where(n > 0, np.nansum(np.where(np.isfinite(blk), blk > 0, 0), axis=1) > 0, np.nan).astype(float)
            elif reduce == "last":
                idx = np.where(np.isfinite(blk), np.arange(7)[None, :], -1).max(1)
                v = np.where(idx >= 0, blk[np.arange(len(blk)), np.maximum(idx, 0)], np.nan)
        out[:, w] = np.where(n >= MIN_DAYS, v, np.nan)
    return out


READINGS = [
    # key, label, daily array, unit, higher is worse, related issue index, issue name
    ("cpu_util", "CPU use", "%", True, 0), ("cpu_kernel", "CPU kernel time", "%", True, 0), ("mem_util", "Memory use", "%", True, 0),
    ("disk_free", "Free disk", "GB", False, 4), ("disk_free_pct", "Free disk share", "%", False, 4), ("perf_score", "Orion performance score", "points (0-100)", False, 0),
    ("uptime", "Uptime", "days", True, 3), ("event_total", "Problem events per day", "events per day", True, 0), ("crash_count", "Application crashes per day", "crashes per day", True, 2),
    ("de_error_rows", "Driver error rows per day", "rows per day", True, 5), ("adapters", "Network adapters", "count", False, 6), ("bat_health_pct", "Battery health", "% of design capacity", False, 7)]
ISSUES = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
ST7 = {k: stat7(DAILY[k]) for k, *_ in READINGS}

# PC-Saturday masks over the (need x 7) grid
row_of = pd.Series(np.arange(len(pc_index)), index=pc_index)
e_w = el["w"].to_numpy()
el_s = el[el["in_sample"].to_numpy()].reset_index(drop=True)                       # sample PC-Saturdays scored
es_pc = row_of.reindex(el_s["pc_key"]).to_numpy().astype(int)
es_w = el_s["w"].to_numpy()
el_t = el[el["any8"].to_numpy()].reset_index(drop=True)                    # all scored PC-Saturdays with a ticket of the 8 issues (read)
et_pc = row_of.reindex(el_t["pc_key"]).to_numpy().astype(int)
et_w = el_t["w"].to_numpy()
assert len(el_t) == int(el["any8"].sum())
log(f"sample PC-Saturdays {len(el_s):,}; all-PC ticket PC-Saturdays {len(el_t):,}")

rows = []
for key, label, unit, high_bad, iss in READINGS:
    S = ST7[key]
    vs = S[es_pc, es_w]
    a = vs[np.isfinite(vs)]
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    unusual = np.percentile(a, 95 if high_bad else 5)
    # before a related ticket: all scored PCs
    rel = el_t[f"t{iss}"].to_numpy()
    vb = S[et_pc, et_w][rel]
    n_tw = int(rel.sum())
    vb_ok = vb[np.isfinite(vb)]
    # sample only
    relS = el_s[f"t{iss}"].to_numpy()
    vbs = vs[relS]
    vbs = vbs[np.isfinite(vbs)]
    noT = ~el_s["any8"].to_numpy()
    vn = vs[noT]
    vn = vn[np.isfinite(vn)]
    iqr = q75 - q25
    nt = float(np.median(vn))
    rows.append(dict(reading=label, key=key, unit=unit, worse="higher" if high_bad else "lower", n_sample=len(a), normal=med, p25=q25, p75=q75, unusual=unusual, unusual_pct=95 if high_bad else 5,
                     related_issue=ISSUES[iss], ticket_weeks=n_tw, n_before=len(vb_ok), before_median=float(np.median(vb_ok)) if len(vb_ok) else np.nan,
                     n_before_sample_only=len(vbs), before_median_sample_only=float(np.median(vbs)) if len(vbs) else np.nan,
                     n_no_ticket=len(vn), no_ticket_median=nt,
                     chk_range_has_normal=bool(q25 <= med <= q75),
                     chk_unusual_bad_side=bool(unusual >= q75) if high_bad else bool(unusual <= q25),
                     no_ticket_minus_normal=nt - med, no_ticket_diff_over_iqr=(nt - med) / iqr if iqr > 0 else (0.0 if nt == med else np.inf),
                     chk_no_ticket_close=bool(abs(nt - med) <= 0.1 * iqr) if iqr > 0 else bool(nt == med)))
T = pd.DataFrame(rows)
T.to_csv(OUT / f"table_3_5_normals_{TAG}.csv", index=False)
log("table written")

# ------------------------------------------------------------------------------------------------ fleet shares (sample, scored PC-Saturdays, per Saturday; typical week = median over the 7)
def share(S_arr: np.ndarray, cond, label: str, base_note: str) -> dict:
    per, nb = [], []
    for w in range(len(SATS)):
        m = es_w == w
        v = S_arr[es_pc[m], w]
        v = v[np.isfinite(v)]
        nb.append(len(v))
        per.append(float(cond(v).mean()) if len(v) else np.nan)
    return dict(share=label, base=base_note, typical=float(np.median(per)), lo=float(np.min(per)), hi=float(np.max(per)), base_typical=int(np.median(nb)), per_saturday=json.dumps([round(x, 6) for x in per]), base_per_saturday=json.dumps(nb))


Sm = lambda k: ST7[k]
FS = [
    share(Sm("disk_free_pct"), lambda v: v < 10, "free disk share under 10%", "scored sample PC-Saturdays with a 7-day mean of free disk share"),
    share(stat7(DAILY["evid_41"], "any"), lambda v: v > 0, "unexpected restart (event 41)", "scored sample PC-Saturdays with >= 4 days of system-event rows; any restart in the 7 days"),
    share(stat7(DAILY["crash_count"], "any"), lambda v: v > 0, "application crash", "scored sample PC-Saturdays with >= 4 days of crash-count values; any crash in the 7 days"),
    share(stat7(DAILY["de_error_rows"], "any"), lambda v: v > 0, "driver error", "scored sample PC-Saturdays with >= 4 days of driver-error rows; any error row in the 7 days"),
    share(Sm("bat_health_pct"), lambda v: v < 80, "battery health under 80%", "scored sample PC-Saturdays with a 7-day mean of battery health (PCs with a battery)"),
    share(Sm("uptime"), lambda v: v > 14, "uptime over 14 days (7-day mean)", "scored sample PC-Saturdays with a 7-day mean of uptime"),
    share(stat7(DAILY["uptime"], "last"), lambda v: v > 14, "uptime over 14 days (last reading before the Saturday)", "scored sample PC-Saturdays with >= 4 uptime days; last value of S-7..S-1"),
    share(stat7(DAILY["disk_free_pct"], "last"), lambda v: v < 10, "free disk share under 10% (last reading before the Saturday)", "scored sample PC-Saturdays with >= 4 days; last value of S-7..S-1")]
# reporting: telemetry row on a day (all 50,000 sample PCs), and on the Friday before each Saturday (all 50,000, and the sample PCs scored that Saturday)
s_idx = row_of.reindex(sample).to_numpy().astype(int)
tp = PRESENT["telemetry"][s_idx]
per_day = tp.mean(0)
fri = [(s - pd.Timedelta(days=1) - D0).days for s in SATS]
fri_all = [float(tp[:, d].mean()) for d in fri]
fri_scored = []
for w, d in enumerate(fri):
    m = es_w == w
    fri_scored.append(float(PRESENT["telemetry"][es_pc[m], d].mean()))
FS.append(dict(share="sample PCs with a telemetry row on a given day", base="all 50,000 sample PCs; 49 days 11 Jul - 28 Aug", typical=float(np.median(per_day)), lo=float(per_day.min()), hi=float(per_day.max()),
               base_typical=50000, per_saturday=json.dumps([round(float(x), 6) for x in per_day]), base_per_saturday="49 days"))
FS.append(dict(share="sample PCs with a telemetry row on the Friday before a Saturday (all sample PCs)", base="all 50,000 sample PCs; 7 Fridays", typical=float(np.median(fri_all)), lo=float(min(fri_all)), hi=float(max(fri_all)),
               base_typical=50000, per_saturday=json.dumps([round(x, 6) for x in fri_all]), base_per_saturday="[50000]*7"))
FS.append(dict(share="PCs scored that Saturday with a telemetry row on the Friday before", base="sample PCs scored that Saturday; 7 Fridays", typical=float(np.median(fri_scored)), lo=float(min(fri_scored)), hi=float(max(fri_scored)),
               base_typical=int(np.median([int((es_w == w).sum()) for w in range(7)])), per_saturday=json.dumps([round(x, 6) for x in fri_scored]), base_per_saturday=json.dumps([int((es_w == w).sum()) for w in range(7)])))
pd.DataFrame(FS).to_csv(OUT / f"fleet_shares_{TAG}.csv", index=False)
pd.DataFrame({"day": [str((D0 + pd.Timedelta(days=i)).date()) for i in range(NDAY)], "share_with_telemetry_row": per_day}).to_csv(OUT / f"reporting_by_day_{TAG}.csv", index=False)
pd.DataFrame({"saturday": [str(s.date()) for s in SATS], "week_index": range(8, 15), "iso_week": range(ISO_FIRST, ISO_LAST + 1), "scored_pcs_all": [int((e_w == w).sum()) for w in range(7)],
              "scored_sample_pcs": [int((es_w == w).sum()) for w in range(7)], "sample_with_ticket_of_8": [int(((es_w == w) & el_s["any8"].to_numpy()).sum()) for w in range(7)],
              **{f"all_pcs_ticket_{ISSUES[i]}": [int(((el[f't{i}'].to_numpy()) & (e_w == w)).sum()) for w in range(7)] for i in range(8)}}).to_csv(OUT / f"counts_by_saturday_{TAG}.csv", index=False)
json.dump({"table": T.drop(columns=["key"]).to_dict("records"), "shares": [{k: v for k, v in r.items() if k in ("share", "typical", "lo", "hi", "base_typical")} for r in FS]}, open(OUT / f"results_{TAG}.json", "w"), indent=1, default=float)
log("done")
