"""Step 95: are the performance-category (cat_*) columns usable for Windows PCs in W22-W41?  Local data only, read only.
Inputs: store table data/store/fleet/extra/d3_perf_category__perf_category_daily, store telemetry, the raw copies of the category data
(raw perf_category_daily, raw device_performance_category_daily_detail), the registry groups file of step 10 and the per-table PC-day files of steps 11/12.
OS field: operating_system / exclusion / is_virtual of the registry via os_group (Windows = Windows and not a virtual machine; Mac; VM and unknown listed separately).
Writes docs/eda/orion/CAT_COLUMNS_CHECK.csv (long: section, os, week, column, metric, value) and CAT_COLUMNS_CHECK.md.
Set ORION_EDA_SCRATCH, ORION_STEP0_SALT, ORION_ISSUES_P (see common.py). Run in the background: .venv/bin/python3 docs/eda/orion/scripts/95_cat_columns_check.py"""
import sys, os, glob, re, time, traceback
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import cases
import numpy as np, pandas as pd

log("95_cat_columns_check start; free disk %.1f GB" % check_disk())
CATG = "data/store/fleet/extra/d3_perf_category__perf_category_daily/*.parquet"
TEL = "data/store/fleet/telemetry/*.parquet"
WK = [f"2026-W{w:02d}" for w in range(22, 42)]
MON = lambda w: pd.Timestamp("2025-12-29") + pd.Timedelta(days=(w - 1) * 7)
D0, D1 = MON(22).date(), (MON(41) + pd.Timedelta(days=6)).date()
con = connect()
con.execute(f"CREATE TABLE rg AS SELECT pc_key, lower(trim(split_part(host,'.',1))) AS h, os_group, in_population FROM read_parquet('{SCR}registry_groups.parquet')")
cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{CATG}')").fetchall() if r[0].startswith("cat_")]
NAMED = ["cat_disk_capacity_status", "cat_system_crash_status", "cat_system_crash_score", "cat_app_crash_status", "cat_logon_time_status", "cat_network_outage_status"]
OUTL = []   # long rows
def add(section, os_, week, col, metric, value): OUTL.append((section, os_, week, col, metric, value))
wkx = "strftime(CAST({d} AS DATE), '%G-W%V')"

# ---------------------------------------------------------------- step 2: the data copies
t0 = time.time()
con.execute(f"CREATE TABLE catday AS SELECT pc_key, CAST(day AS DATE) AS day, {', '.join(cols)} FROM read_parquet('{CATG}')")
st = con.execute("SELECT min(day), max(day), count(*), count(DISTINCT pc_key) FROM catday").fetchone()
add("step2_data", "all", "", "store d3_perf_category", "first_day", str(st[0])); add("step2_data", "all", "", "store d3_perf_category", "last_day", str(st[1]))
add("step2_data", "all", "", "store d3_perf_category", "rows", st[2]); add("step2_data", "all", "", "store d3_perf_category", "distinct_pcs", st[3])
add("step2_data", "all", "", "store d3_perf_category", "files", len(glob.glob(CATG)))
# store: whole fleet? weekly rows and PCs by OS, all weeks (context)
ctx = con.execute(f"""SELECT {wkx.format(d='c.day')} AS wk, coalesce(rg.os_group,'not in registry') AS os, count(*) AS n_rows, count(DISTINCT c.pc_key) AS pcs
                      FROM catday c LEFT JOIN rg USING (pc_key) GROUP BY 1, 2 ORDER BY 1, 2""").df()
for r in ctx.itertuples():
    add("step2_store_weekly_all_weeks", r.os, r.wk, "", "rows", r.n_rows); add("step2_store_weekly_all_weeks", r.os, r.wk, "", "distinct_pcs", r.pcs)
# raw copies (jsonl): weekly rows by OS
opt = "format='newline_delimited', ignore_errors=true, maximum_object_size=268435456, compression='gzip'"
fl = sorted(glob.glob("data/raw/orion/perf_category_daily/*/*.jsonl.gz"))
con.execute(f"CREATE TABLE rawcat AS SELECT lower(trim(split_part(computer_name,'.',1))) AS h, day, cat_disk_capacity_status AS c1 FROM read_json({fl}, columns={{'computer_name':'VARCHAR','day':'DATE','cat_disk_capacity_status':'BIGINT'}}, {opt}) WHERE computer_name IS NOT NULL")
rc = con.execute(f"SELECT {wkx.format(d='day')} AS wk, coalesce(os_group,'not in registry') AS os, count(*) AS n_rows, count(DISTINCT h) AS pcs, count(c1) AS nn FROM (SELECT DISTINCT * FROM rawcat) r LEFT JOIN (SELECT DISTINCT h, os_group FROM rg) USING (h) GROUP BY 1, 2 ORDER BY 1, 2").df()
for r in rc.itertuples():
    add("step2_raw_perf_category_daily_weekly", r.os, r.wk, "", "rows", r.n_rows); add("step2_raw_perf_category_daily_weekly", r.os, r.wk, "", "distinct_pcs", r.pcs)
add("step2_data", "all", "", "raw perf_category_daily", "files", len(fl)); add("step2_data", "all", "", "raw perf_category_daily", "rows_total_listed", int(con.execute("SELECT count(*) FROM rawcat").fetchone()[0]))
fl2 = sorted(glob.glob("data/raw/orion/device_performance_category_daily_detail/*/*.jsonl.gz"))
con.execute(f"CREATE TABLE rawdet AS SELECT lower(trim(split_part(computer_name,'.',1))) AS h, load_date AS day, performance_key AS k FROM read_json({fl2}, columns={{'computer_name':'VARCHAR','load_date':'DATE','performance_key':'VARCHAR'}}, {opt}) WHERE computer_name IS NOT NULL")
rd = con.execute(f"SELECT {wkx.format(d='day')} AS wk, coalesce(os_group,'not in registry') AS os, count(*) AS n_rows, count(DISTINCT h) AS pcs FROM rawdet r LEFT JOIN (SELECT DISTINCT h, os_group FROM rg) USING (h) GROUP BY 1, 2 ORDER BY 1, 2").df()
for r in rd.itertuples():
    add("step2_raw_category_detail_weekly", r.os, r.wk, "", "rows", r.n_rows); add("step2_raw_category_detail_weekly", r.os, r.wk, "", "distinct_pcs", r.pcs)
dk = con.execute("SELECT count(*), count(DISTINCT h), min(day), max(day), count(DISTINCT k) FROM rawdet").fetchone()
for m, v in zip(("rows", "distinct_pcs", "first_day", "last_day", "distinct_keys"), dk): add("step2_data", "all", "", "raw device_performance_category_daily_detail", m, str(v) if "day" in m else v)
add("step2_data", "all", "", "raw device_performance_category_daily_detail", "files", len(fl2))
con.execute("DROP TABLE rawcat; DROP TABLE rawdet")
log(f"step 2 done {time.time() - t0:.0f}s")

# ---------------------------------------------------------------- step 3: coverage by OS and week
t0 = time.time()
con.execute(f"CREATE TABLE telw AS SELECT {wkx.format(d='date')} AS wk, pc_key FROM read_parquet('{TEL}') WHERE CAST(date AS DATE) BETWEEN DATE '{D0}' AND DATE '{D1}' GROUP BY 1, 2")
sel = ", ".join(f"max(({c} IS NOT NULL)::INT) AS {c}" for c in cols)
con.execute(f"CREATE TABLE catw AS SELECT {wkx.format(d='day')} AS wk, pc_key, 1 AS any_row, {sel} FROM catday WHERE day BETWEEN DATE '{D0}' AND DATE '{D1}' GROUP BY 1, 2")
agg = ", ".join(f"sum(coalesce(c.{c},0)) AS {c}" for c in cols)
cov = con.execute(f"""SELECT t.wk, rg.os_group AS os, count(*) AS n_tel, sum(coalesce(c.any_row,0)) AS n_row, {agg}
                      FROM telw t JOIN rg USING (pc_key) LEFT JOIN catw c USING (wk, pc_key) GROUP BY 1, 2 ORDER BY 1, 2""").df()
catpcs = con.execute("SELECT c.wk, rg.os_group AS os, count(*) AS n FROM catw c JOIN rg USING (pc_key) GROUP BY 1, 2").df()
for r in cov.itertuples(index=False):
    d = r._asdict()
    add("step3_coverage", d["os"], d["wk"], "", "pcs_with_telemetry", d["n_tel"]); add("step3_coverage", d["os"], d["wk"], "", "pcs_with_any_cat_row", d["n_row"])
    add("step3_coverage", d["os"], d["wk"], "", "share_with_any_cat_row", d["n_row"] / d["n_tel"])
    for c in cols: add("step3_column_coverage", d["os"], d["wk"], c, "share_with_value", d[c] / d["n_tel"])
for r in catpcs.itertuples(): add("step3_coverage", r.os, r.wk, "", "pcs_with_cat_row_whether_or_not_telemetry", r.n)
log(f"step 3 done {time.time() - t0:.0f}s")
W = cov[cov["os"] == "Windows"].set_index("wk")
rest = [c for c in cols if c not in NAMED]
mac_or_win = {c: np.mean([cov[(cov["os"] == o)].set_index("wk").loc[WK, c].div(cov[(cov["os"] == o)].set_index("wk").loc[WK, "n_tel"]).mean() for o in ("Windows", "Mac")]) for c in rest}
extra2 = sorted(rest, key=lambda c: (-mac_or_win[c], c))[:2]
EIGHT = NAMED + extra2
add("meta", "", "", "", "eight_columns", " | ".join(EIGHT))

# ---------------------------------------------------------------- step 4: value sanity per week (rows of the store table)
t0 = time.time()
san = {}
for osn in ("Windows", "Mac"):
    for c in EIGHT:
        d = con.execute(f"""SELECT {wkx.format(d='x.day')} AS wk, x.{c} AS v, count(*) AS n FROM catday x JOIN rg USING (pc_key)
                            WHERE rg.os_group = '{osn}' AND x.day BETWEEN DATE '{D0}' AND DATE '{D1}' AND x.{c} IS NOT NULL GROUP BY 1, 2""").df()
        san[(osn, c)] = d
        for wk_ in WK:
            g = d[d["wk"] == wk_]
            n = int(g["n"].sum())
            add("step4_sanity", osn, wk_, c, "rows_with_value", n)
            if n:
                add("step4_sanity", osn, wk_, c, "distinct_values", g["v"].nunique()); add("step4_sanity", osn, wk_, c, "share_most_common_value", g["n"].max() / n)
                add("step4_sanity", osn, wk_, c, "min", g["v"].min()); add("step4_sanity", osn, wk_, c, "max", g["v"].max())
        # flags: weeks with n >= 1000; compare with the other such weeks (total variation distance, top-share change)
        big = [w for w in WK if d[d["wk"] == w]["n"].sum() >= 1000]
        dist = {w: d[d["wk"] == w].set_index("v")["n"] / d[d["wk"] == w]["n"].sum() for w in big}
        for w in WK:
            n = int(d[d["wk"] == w]["n"].sum())
            if w not in big:
                flag = "not assessable (fewer than 1,000 rows)" if n else "no rows"
            else:
                oth = [x for x in big if x != w]
                if dist[w].shape[0] <= 1: flag = "constant"
                elif not oth: flag = "ok (only week assessable)"
                else:
                    ref = pd.concat([dist[x] for x in oth], axis=1).fillna(0).mean(axis=1)
                    tv = 0.5 * (dist[w].reindex(ref.index.union(dist[w].index)).fillna(0) - ref.reindex(ref.index.union(dist[w].index)).fillna(0)).abs().sum()
                    topd = abs(dist[w].max() - np.mean([dist[x].max() for x in oth]))
                    flag = f"CHANGE vs other weeks (TV distance {tv:.2f})" if (tv > 0.10 or topd > 0.10) else "ok"
            add("step4_sanity", osn, w, c, "flag", flag)
log(f"step 4 done {time.time() - t0:.0f}s")
# Windows W39-W41 pooled: distinct values and top share for all columns (used by the verdict)
for c in cols:
    d = con.execute(f"SELECT x.{c} AS v, count(*) AS n FROM catday x JOIN rg USING (pc_key) WHERE rg.os_group='Windows' AND x.day >= DATE '2026-09-21' AND x.day <= DATE '{D1}' AND x.{c} IS NOT NULL GROUP BY 1").df()
    add("step4_windows_W39_W41_pooled", "Windows", "W39-W41", c, "rows_with_value", int(d["n"].sum()))
    add("step4_windows_W39_W41_pooled", "Windows", "W39-W41", c, "distinct_values", int(d["v"].nunique()))
    if len(d): add("step4_windows_W39_W41_pooled", "Windows", "W39-W41", c, "share_most_common_value", float(d["n"].max() / d["n"].sum()))

# gap boundaries and a before / after comparison for Windows (days with at least 1,000 Windows rows)
dd = con.execute("SELECT x.day, count(*) AS n FROM catday x JOIN rg USING (pc_key) WHERE rg.os_group = 'Windows' GROUP BY 1 ORDER BY 1").df()
big = pd.to_datetime(dd[dd["n"] >= 1000]["day"])
prev = big[big < pd.Timestamp("2026-06-01")]; nxt = big[big >= pd.Timestamp("2026-06-01")]
add("step4_gap_boundary", "Windows", "", "", "last_day_with_1000_plus_rows_before_gap", str(prev.max().date())); add("step4_gap_boundary", "Windows", "", "", "first_day_with_1000_plus_rows_after_gap", str(nxt.min().date()))
add("step4_gap_boundary", "Windows", "", "", "days_between_without_1000_rows", int((nxt.min() - prev.max()).days - 1))
for c in EIGHT:
    d1 = con.execute(f"SELECT x.{c} AS v, count(*) AS n FROM catday x JOIN rg USING (pc_key) WHERE rg.os_group='Windows' AND x.day BETWEEN DATE '{MON(10).date()}' AND DATE '{prev.max().date()}' AND x.{c} IS NOT NULL GROUP BY 1").df().set_index("v")["n"]
    d2 = con.execute(f"SELECT x.{c} AS v, count(*) AS n FROM catday x JOIN rg USING (pc_key) WHERE rg.os_group='Windows' AND x.day >= DATE '2026-09-21' AND x.day <= DATE '{D1}' AND x.{c} IS NOT NULL GROUP BY 1").df().set_index("v")["n"]
    p1, p2 = d1 / d1.sum(), d2 / d2.sum(); ix = p1.index.union(p2.index)
    add("step4_before_vs_after_gap", "Windows", "W10-pre-gap vs W39-W41", c, "total_variation_distance", float(0.5 * (p1.reindex(ix).fillna(0) - p2.reindex(ix).fillna(0)).abs().sum()))
    add("step4_before_vs_after_gap", "Windows", "W10-pre-gap vs W39-W41", c, "share_most_common_before", float(p1.max())); add("step4_before_vs_after_gap", "Windows", "W10-pre-gap vs W39-W41", c, "share_most_common_after", float(p2.max()))

# ---------------------------------------------------------------- step 5: ticket neutrality (Windows population, matched on days with readings)
t0 = time.time()
tf = cases.ticket_flags()
con.register("tf_df", tf)
con.execute("CREATE TABLE tk AS SELECT pc AS pc_key, CAST(opened AS DATE) AS opened, any8 FROM tf_df")
sat = cases.saturdays(); sat = sat[sat["week"].isin(WK)]
con.register("sat_df", sat); con.execute("CREATE TABLE satd AS SELECT week, CAST(sat AS DATE) AS s FROM sat_df")
con.execute("CREATE TABLE u AS SELECT pc_key FROM rg WHERE os_group = 'Windows' AND in_population")
con.execute(f"""CREATE TABLE hz AS SELECT satd.week, tk.pc_key, max(tk.any8::INT) AS a8 FROM satd JOIN tk ON tk.opened > satd.s AND tk.opened <= satd.s + {cases.HORIZON}
                WHERE tk.pc_key IN (SELECT pc_key FROM u) GROUP BY 1, 2""")
con.execute("""CREATE TABLE grp AS SELECT satd.week, u.pc_key, CASE WHEN hz.a8 = 1 THEN 'A' WHEN hz.a8 = 0 THEN 'B' ELSE 'C' END AS grp
               FROM satd CROSS JOIN u LEFT JOIN hz ON hz.week = satd.week AND hz.pc_key = u.pc_key""")
con.execute("CREATE TABLE telwin (week VARCHAR, pc_key VARCHAR, tel_days INTEGER)")
con.execute("CREATE TABLE catwin (week VARCHAR, pc_key VARCHAR, " + ", ".join(f"{c} INTEGER" for c in cols) + ")")
sel2 = ", ".join(f"max(({c} IS NOT NULL)::INT)" for c in cols)
for wk_, s_ in sat.itertuples(index=False):
    a = f"DATE '{s_.date()}' - {cases.WINDOW_LOOKBACK}"; b = f"DATE '{s_.date()}' - {cases.GAP}"
    con.execute(f"INSERT INTO telwin SELECT '{wk_}', pcid, count(*) FROM read_parquet('{SCR}daily/telemetry.parquet') WHERE day BETWEEN {a} AND {b} AND pcid IN (SELECT pc_key FROM u) GROUP BY pcid")
    con.execute(f"INSERT INTO catwin SELECT '{wk_}', pc_key, {sel2} FROM catday WHERE day BETWEEN {a} AND {b} AND pc_key IN (SELECT pc_key FROM u) GROUP BY pc_key")
strata = con.execute("SELECT g.week, coalesce(t.tel_days, 0) AS tel_days, g.grp, count(*) AS n, " + ", ".join(f"sum(coalesce(c.{c}, 0)) AS {c}" for c in cols) +
                     " FROM grp g LEFT JOIN telwin t USING (week, pc_key) LEFT JOIN catwin c USING (week, pc_key) WHERE g.grp IN ('A','C') GROUP BY 1, 2, 3").df()
def matched(df, c):
    a = df[df["grp"] == "A"].set_index(["week", "tel_days"]); k = df[df["grp"] == "C"].set_index(["week", "tel_days"])
    j = a[["n", c]].join(k[["n", c]], lsuffix="_A", rsuffix="_C", how="inner")
    if j.empty or j["n_A"].sum() == 0: return np.nan, np.nan, 0, np.nan
    nA = j["n_A"].sum(); shA = j[f"{c}_A"].sum() / nA; shC = (j["n_A"] * (j[f"{c}_C"] / j["n_C"])).sum() / nA
    return shA, shC, int(nA), 100 * (shA - shC)
NEUT = []
for scope, weeks in (("all 20 Saturdays W22-W41", WK), ("Saturdays W39-W41 (windows that reach the Windows data)", ["2026-W39", "2026-W40", "2026-W41"])):
    s = strata[strata["week"].isin(weeks)]
    for c in cols:
        shA, shC, nA, gap = matched(s, c)
        add("step5_neutrality", "Windows", scope, c, "share_A_with_value", shA); add("step5_neutrality", "Windows", scope, c, "share_matched_controls_with_value", shC)
        add("step5_neutrality", "Windows", scope, c, "A_pc_saturdays_matched", nA); add("step5_neutrality", "Windows", scope, c, "gap_pp_A_minus_controls", gap)
        add("step5_neutrality", "Windows", scope, c, "flag_over_10pp", bool(abs(gap) > 10) if gap == gap else False)
for wk_ in WK:
    s = strata[strata["week"] == wk_]
    for c in EIGHT:
        shA, shC, nA, gap = matched(s, c)
        if nA: add("step5_neutrality_by_saturday", "Windows", wk_, c, "gap_pp_A_minus_controls", gap); add("step5_neutrality_by_saturday", "Windows", wk_, c, "share_A_with_value", shA); add("step5_neutrality_by_saturday", "Windows", wk_, c, "share_controls_with_value", shC)
gs = strata.groupby(["week", "grp"])["n"].sum().unstack(fill_value=0)
for wk_, r in gs.iterrows(): add("step5_group_sizes", "Windows", wk_, "", "A_pcs", int(r.get("A", 0))); add("step5_group_sizes", "Windows", wk_, "", "C_pcs", int(r.get("C", 0)))
log(f"step 5 done {time.time() - t0:.0f}s")

# ---------------------------------------------------------------- step 6: verdict per column
L = pd.DataFrame(OUTL, columns=["section", "os", "week", "column", "metric", "value"])
def one(sec, osn, c, metric, week=None):
    x = L[(L["section"] == sec) & (L["os"] == osn) & (L["column"] == c) & (L["metric"] == metric)]
    if week is not None: x = x[x["week"] == week]
    return x
cs = pd.read_csv(OUT + "2_column_stats.csv"); cs = cs[cs["table"] == "d3_perf_category__perf_category_daily"].set_index("column")
dup = pd.read_csv(OUT + "2_duplicate_columns.csv"); dup = dup[dup["table"] == "d3_perf_category__perf_category_daily"]; copyof = dict(zip(dup["column_b"], dup["column_a"]))
VER = []
for c in cols:
    cw = one("step3_column_coverage", "Windows", c, "share_with_value").set_index("week")["value"].astype(float).reindex(WK).fillna(0)
    ge60 = [w for w in WK if cw[w] >= 0.6]
    every = len(ge60) == len(WK)
    p_ = one("step4_windows_W39_W41_pooled", "Windows", c, "distinct_values")
    dv = int(p_["value"].iloc[0]) if len(p_) else 0
    neut = L[(L["section"] == "step5_neutrality") & (L["column"] == c) & (L["metric"] == "gap_pp_A_minus_controls") & (L["week"].str.startswith("Saturdays W39"))]["value"]
    gap = float(neut.iloc[0]) if len(neut) and neut.iloc[0] == neut.iloc[0] else np.nan
    sane = []
    for osn in ("Windows",):
        fl_ = L[(L["section"] == "step4_sanity") & (L["os"] == osn) & (L["column"] == c) & (L["metric"] == "flag")]["value"] if c in EIGHT else pd.Series([], dtype=object)
        if len(fl_) and fl_.str.startswith(("CHANGE", "constant")).any(): sane.append("flagged weeks in step 4")
    if bool(cs.loc[c, "constant"]) or dv <= 1 and len(ge60) > 0:
        v, why = "NOT USABLE", "constant (one value)"
    elif c in copyof:
        v, why = "NOT USABLE", f"copy of {copyof[c]} (existing duplicate check)"
    elif every and not sane and not (gap == gap and abs(gap) > 10):
        v, why = "USABLE", "covers at least 60% of Windows PCs with telemetry in every week W22-W41"
    elif ge60:
        v = "PARTLY"; why = f"Windows coverage {100 * cw[ge60].min():.1f}-{100 * cw[ge60].max():.1f}% only in {', '.join(w[-3:] for w in ge60)}; W22-W38 Windows coverage at most {100 * cw[[w for w in WK if w not in ge60]].max():.1f}%"
        if gap == gap and abs(gap) > 10: why += f"; not ticket-neutral ({gap:+.1f} pp)"
    else:
        v, why = "NOT USABLE", f"Windows coverage below 60% in every week (highest {100 * cw.max():.1f}%)"
    VER.append(dict(column=c, verdict=v, reason=why, windows_coverage_W22_W38_max_pct=round(100 * cw[[w for w in WK if w <= '2026-W38']].max(), 2), windows_coverage_W39_W41_min_pct=round(100 * cw[[w for w in WK if w >= '2026-W39']].min(), 1),
                    windows_distinct_values_W39_W41=dv, neutrality_gap_pp_W39_W41=round(gap, 1) if gap == gap else np.nan))
V = pd.DataFrame(VER)
for r in V.itertuples(index=False):
    add("step6_verdict", "Windows", "", r.column, "verdict", r.verdict); add("step6_verdict", "Windows", "", r.column, "reason", r.reason)
L = pd.DataFrame(OUTL, columns=["section", "os", "week", "column", "metric", "value"])
L.to_csv(OUT + "CAT_COLUMNS_CHECK.csv", index=False)
V.to_csv(SCR + "cat_verdict.csv", index=False); strata.to_csv(SCR + "cat_neutral_strata.csv", index=False)
log("95_cat_columns_check done; verdicts: " + V["verdict"].value_counts().to_dict().__str__())
