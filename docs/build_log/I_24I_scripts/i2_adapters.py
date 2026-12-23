"""24-I item 2: network adapters, Table 3.5. Same code path as NORMALS_23T n1_normals.py (same sample, Saturdays, statistic, tickets), restricted to the netadapter source and the adapter count.
Reads only ISO weeks 28-35 (reading days 11 Jul - 28 Aug, validation days); no test-week file. Reproduces the saved row (n 304,434; normal 4; 25th 3; 75th 6; 5th 1.0; before Wi-Fi ticket 5.714, n 101) and adds the 95th percentile and others.
Run: OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/I_24I_scripts/i2_adapters.py"""
from __future__ import annotations
import os, shutil, time
from pathlib import Path
import duckdb, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT)
from ew.frame_v3b import features as FE
OUT = ROOT / "reports" / "i_24i"; OUT.mkdir(exist_ok=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
ISO_FIRST, ISO_LAST = 29, 35
SATS = [pd.Timestamp.fromisocalendar(2026, w, 6) for w in range(ISO_FIRST, ISO_LAST + 1)]
D0 = SATS[0] - pd.Timedelta(days=7); D1 = SATS[-1] - pd.Timedelta(days=1); NDAY = (D1 - D0).days + 1; MIN_DAYS = 4
t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:5.0f} s] {m}", flush=True)
el_all = pd.read_parquet("results/frame_v3b/frame/gap1/eligible_all.parquet", columns=["pc_key", "wk", "ref_day", "days"])
universe = np.unique(el_all["pc_key"].to_numpy())
sample = universe[np.random.default_rng(0).choice(len(universe), 50000, replace=False)]; sample_set = set(sample)
el = el_all[el_all["wk"].between(ISO_FIRST, ISO_LAST)].copy(); assert sorted(pd.to_datetime(el["ref_day"]).unique()) == SATS
el["w"] = el["wk"] - ISO_FIRST
P = pd.read_parquet("results/issue_b_refresh/population/P.parquet", columns=["pc", "opened", "any_target"] + [f"t{i}" for i in range(8)]); P = P[P["any_target"]].copy()
day = pd.to_datetime(P["opened"]).dt.normalize()
P["sat"] = (day - pd.Timedelta(days=1)) - pd.to_timedelta(((day - pd.Timedelta(days=1)).dt.weekday - 5) % 7, unit="D")
tk = P[P["sat"].isin(SATS)].copy(); tk["w"] = tk["sat"].map({s: i for i, s in enumerate(SATS)}).astype(int); tk = tk.rename(columns={"pc": "pc_key"})
flag = tk.groupby(["pc_key", "w"])[[f"t{i}" for i in range(8)]].max(); flag["any8"] = True
el = el.merge(flag.reset_index(), on=["pc_key", "w"], how="left")
for c in [f"t{i}" for i in range(8)] + ["any8"]:
    el[c] = el[c].fillna(False).astype(bool)
el["in_sample"] = el["pc_key"].isin(sample_set)
need = np.unique(np.concatenate([sample, el.loc[el["any8"], "pc_key"].to_numpy()])); pc_index = pd.Index(need)
con = duckdb.connect(); con.execute("SET threads=4; SET memory_limit='6GB'; SET preserve_insertion_order=false")
con.register("pcs_df", pd.DataFrame({"pc_key": need})); con.execute("CREATE TEMP TABLE pcs AS SELECT * FROM pcs_df")
sp = FE.specs()["netadapter"]
files = [f for f in sp.files() if os.path.basename(f).startswith("2026-W") and ISO_FIRST - 1 <= int(os.path.basename(f)[6:8]) <= ISO_LAST]
assert files and all(int(os.path.basename(f)[6:8]) <= ISO_LAST for f in files)
parts = []; c2 = duckdb.connect()
for f in files:
    names = {r[0] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
    dc = "date" if "date" in names else "day"
    sel = FE.num('t."adapters"', "adapters") + ' AS "adapters"'
    parts.append(f"SELECT t.pc_key, CAST(t.{dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') t JOIN pcs p USING (pc_key) WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{D0.date()}' AND DATE '{D1.date()}'")
df = con.execute(f"SELECT pc_key, day, max(\"adapters\") AS adapters FROM ({' UNION ALL BY NAME '.join(parts)}) GROUP BY pc_key, day").df()
i = pc_index.get_indexer(df["pc_key"]); o = (pd.to_datetime(df["day"]) - D0).dt.days.to_numpy(); assert (i >= 0).all() and (o >= 0).all() and (o < NDAY).all()
A = np.full((len(pc_index), NDAY), np.nan); A[i, o] = df["adapters"].to_numpy(dtype=np.float64)
log(f"read {len(files)} files, {len(df):,} PC-days")
S = np.full((A.shape[0], len(SATS)), np.nan)
for w, s in enumerate(SATS):
    e = (s - D0).days; blk = A[:, e - 7:e]; n = np.isfinite(blk).sum(1)
    with np.errstate(all="ignore"):
        S[:, w] = np.where(n >= MIN_DAYS, np.nanmean(blk, axis=1), np.nan)
row_of = pd.Series(np.arange(len(pc_index)), index=pc_index)
el_s = el[el["in_sample"].to_numpy()].reset_index(drop=True); vs = S[row_of.reindex(el_s["pc_key"]).to_numpy().astype(int), el_s["w"].to_numpy()]; a = vs[np.isfinite(vs)]
el_t = el[el["any8"].to_numpy()].reset_index(drop=True); vb = S[row_of.reindex(el_t["pc_key"]).to_numpy().astype(int), el_t["w"].to_numpy()][el_t["t6"].to_numpy()]; vb = vb[np.isfinite(vb)]
q = {p: float(np.percentile(a, p)) for p in (1, 5, 25, 50, 75, 95, 99)}
res = dict(sample_pcs=len(sample), scored_sample_pc_saturdays=len(el_s), pc_saturdays_with_the_statistic=len(a), pc_saturdays_without=len(el_s) - len(a), **{f"p{p}": v for p, v in q.items()},
           share_below_1=float((a < 1).mean()), share_at_or_below_1=float((a <= 1).mean()), share_above_6=float((a > 6).mean()), before_wifi_ticket_median=float(np.median(vb)), before_wifi_ticket_n=len(vb),
           wifi_ticket_saturdays_scored=int(el_t["t6"].sum()))
pd.DataFrame([res]).to_csv(OUT / "item2_adapters.csv", index=False)
print(pd.Series(res).to_string())
