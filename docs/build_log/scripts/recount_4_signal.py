"""Recount stage 4 (item 10): signal check on the new Orion tables. No model, nothing tuned. Read-only on data/features, data/store/fleet and results.
For each of the 8 issues and each Saturday S of W22-W36: cases = registry PCs (in_population) with a population-P ticket of that issue opened on a day in [S, S+14) and at least 7 days
with readings in [S-43, S-1]; controls = eligible PCs with no P ticket of any of the 8 issues in [S, S+14), matched on the exact number of days with readings in [S-43, S-1],
5 per case, drawn without replacement with seed 7 (ew.vpn.rebuild_orion.match_healthy). For every numeric column of every table: mean, maximum and trend (least-squares slope per day)
over the days S-43 .. S-1 (the window ends the day before the Saturday). Per issue, column and summary: share of PCs with a value, Cohen's d (cases minus controls, pooled SD, among PCs with a
value; only with >= 30 PCs with a value in both groups). Per table and issue: the share with any value in the window, cases minus controls (availability gap).
Top-process columns: also the median, and the mean / max / trend are taken on values clipped at the 99.9th percentile of the PC-days of the training weeks W22-W31 (so the few impossible
values cannot dominate); the number of clipped PC-days is reported.
Only readings with a date up to the day before a Saturday of W22-W36 are read (nothing from W37 on). Output: <scratch>/signal_*.csv and signal_meta.json (no PC names or ticket data).
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_4_signal.py <scratch_dir>"""
import glob, json, os, shutil, sys, time
import duckdb
import numpy as np, pandas as pd

sys.path.insert(0, "src")
from ew.core import paths
from ew.vpn import rebuild_orion as RO

SCR = sys.argv[1].rstrip("/") + "/"
F, X = "data/features/", "data/store/fleet/extra/"
WEEKS = list(range(22, 37))
LOOK, HORIZON, MIN_DAYS, PER_CASE, SEED = 43, 14, 7, 5, 7
TRAIN = (22, 31)
ISSUES = None
LOG = open(SCR + "signal_run.log", "a")


def log(m):
    line = time.strftime("%H:%M:%S ") + m
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


def check_disk(where=""):
    g = shutil.disk_usage(SCR).free / 1e9
    if g < 15.5:
        log(f"STOP: free disk {g:.1f} GB under 15.5 GB {where}")
        sys.exit(2)
    return g


# table name -> (list of globs, date column or None for auto, extra)
SRC = {
    "battery": ([F + "addon_tables/backfill_vpn1__battery_daily/*.parquet", F + "addon_tables/orion_raw__battery_daily/*.parquet"], None),
    "disk health / hygiene": ([F + "addon_tables/backfill_vpn1__hygiene_daily/*.parquet", F + "addon_tables/orion_raw__hygiene_daily/*.parquet"], None),
    "performance summary": ([F + "backfill_vpn1_tables/device_performance_daily/*.parquet", F + "backfill_vpn2_tables/device_performance_daily/*.parquet"], None),
    "Wi-Fi": ([F + "backfill_vpn2_tables/wireless_daily/*.parquet"], None),
    "network adapter (D3 aggregate, whole period)": ([X + "d3_netadapter__netadapter_daily/*.parquet"], None),
    "network adapter (local tail from 27 Jul)": ([F + "backfill_vpn2_tables/netadapter_daily/*.parquet"], None),
    "DHCP": ([F + "backfill_vpn2_tables/dhcp_daily/*.parquet"], None),
    "app crashes": ([F + "backfill_vpn2_tables/crash_daily/*.parquet"], None),
    "top processes": ([F + "backfill_vpn2_tables/top_process_metric_daily_detail/*.parquet"], None),
    "app performance (D3 aggregate)": ([X + "d3_app_perf__app_perf_daily/*.parquet"], None),
    "driver errors": ([F + "backfill_vpn2_tables/driver_errors_daily/*.parquet"], None),
    "GPU (D3 aggregate)": ([X + "d3_gpu_disk__gpu_daily/*.parquet"], None),
    "performance events": ([F + "backfill_vpn2_tables/perf_event_daily/*.parquet"], None),
    "system events (D3 aggregate)": ([X + "d3_system_events__system_events_daily/*.parquet"], None),
}
HISTORY = {"driver changes": F + "backfill_vpn1_tables/drivers_changes.parquet", "driver changes (local tail)": F + "backfill_vpn2_tables/drivers_ext_changes.parquet",
           "app changes": F + "backfill_vpn2_tables/apps_changes.parquet"}
NUMERIC = ("DOUBLE", "BIGINT", "INTEGER", "FLOAT", "HUGEINT", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER")
KEYS = {"pc_key", "date", "day", "host", "sentinel_day"}      # sentinel_day: the repair flag of the top-process tables, constant 0 after the re-pull


def build_pairs():
    """Cases and matched controls per issue and Saturday; the (week, pc) pairs to summarise."""
    Pn = pd.read_parquet("results/issue_b_refresh/population/P.parquet")
    Pn = Pn[Pn["any_target"]].copy()
    Pn["day"] = pd.to_datetime(Pn["opened"]).dt.normalize()
    from ew.issue_b import population
    issues = population.issues()[0]
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    tele = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("2026-W*.parquet") if "2026-W15" <= p.stem <= "2026-W36")
    con = duckdb.connect()
    rng_rows, build, units = [], [], []
    for w in WEEKS:
        S = RO.saturday_of_week(f"2026-W{w:02d}")
        a, b = S - pd.Timedelta(days=LOOK), S - pd.Timedelta(days=1)
        days = con.execute(f"SELECT pc_key, count(DISTINCT CAST(date AS DATE)) AS n FROM read_parquet({tele}) WHERE CAST(date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1").df()
        days = days[days["pc_key"].isin(pop) & (days["n"] >= MIN_DAYS)].set_index("pc_key")["n"].astype(int).sort_index()        # DuckDB returns rows in arbitrary order; the seeded draw needs a fixed one
        h = Pn[(Pn["day"] >= S) & (Pn["day"] < S + pd.Timedelta(days=HORIZON))]
        ticketed = set(h["pc"])
        healthy = days[~days.index.isin(ticketed)]
        pool = {int(k): list(g.index) for k, g in healthy.groupby(healthy)}
        for i, name in enumerate(issues):
            cs = [p for p in h.loc[h[f"t{i}"], "pc"].unique() if p in days.index]
            if not cs:
                continue
            strata = days[cs]
            cstr = {int(k): int(v) for k, v in strata.value_counts().items()}
            matched = RO.match_healthy(cstr, pool, per_case=PER_CASE, seed=SEED)
            ctrl = [p for v in matched.values() for p in v]
            for p in cs:
                units.append((name, w, p, "case"))
            for p in ctrl:
                units.append((name, w, p, "ctrl"))
            build.append(dict(issue=name, week=f"2026-W{w:02d}", cases=len(cs), controls=len(ctrl), controls_per_case=len(ctrl) / len(cs), cases_with_no_healthy_in_stratum=int(sum(n for k, n in cstr.items() if not matched.get(k)))))
        log(f"W{w}: eligible {len(days):,}, healthy pool {len(healthy):,}")
    U = pd.DataFrame(units, columns=["issue", "week", "pc", "role"])
    return U, pd.DataFrame(build), issues


def src_sql(globs, cols_wanted, lo, hi, extra_expr=None):
    """UNION ALL BY NAME of the files, each file reduced to pc_key, d (DATE) and the wanted numeric columns (try_cast to DOUBLE), rows with a date in [lo, hi] only."""
    c = duckdb.connect()
    parts, cols_seen = [], {}
    for g in globs:
        for f in sorted(glob.glob(g)):
            if os.path.basename(f).startswith("2026-W") and int(os.path.basename(f)[6:8]) > 36:
                continue            # nothing from W37 on is opened
            d = c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()
            names = {r[0]: r[1] for r in d}
            dc = "date" if "date" in names else "day"
            have = [x for x in cols_wanted if x in names]
            sel = ", ".join(f'try_cast("{x}" AS DOUBLE) AS "{x}"' for x in have)
            parts.append(f"SELECT pc_key, CAST({dc} AS DATE) AS d{', ' + sel if sel else ''} FROM read_parquet('{f}') WHERE CAST({dc} AS DATE) BETWEEN DATE '{lo}' AND DATE '{hi}'")
    c.close()
    return "(" + " UNION ALL BY NAME ".join(parts) + ")"


def numeric_cols(globs):
    c = duckdb.connect()
    seen = {}
    for g in globs:
        fs = sorted(glob.glob(g))
        fs = [f for f in fs if not (os.path.basename(f).startswith("2026-W") and int(os.path.basename(f)[6:8]) > 36)]
        for f in fs:
            for r in c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall():
                if r[0] not in KEYS and (r[1] in NUMERIC or r[1].startswith("DECIMAL")):
                    seen[r[0]] = 1
    c.close()
    return list(seen)


def main():
    U, B, issues = build_pairs()
    B.to_csv(SCR + "signal_case_control_by_issue_saturday.csv", index=False)
    S9 = B.groupby("issue").agg(cases=("cases", "sum"), controls=("controls", "sum"), saturdays_with_cases=("week", "nunique"), cases_with_no_healthy=("cases_with_no_healthy_in_stratum", "sum")).reset_index()
    S9["controls_per_case"] = S9["controls"] / S9["cases"]
    S9.to_csv(SCR + "signal_case_control_by_issue.csv", index=False)
    log("cases/controls:\n" + S9.to_string(index=False))
    pw = U.assign(v=1).pivot_table(index=["week", "pc"], columns=["role", "issue"], values="v", aggfunc="max", fill_value=0).gt(0)
    pw.columns = [f"{r}__{i}" for r, i in pw.columns]
    pw = pw.reset_index()
    lo = (RO.saturday_of_week(f"2026-W{WEEKS[0]:02d}") - pd.Timedelta(days=LOOK)).date()
    hi = (RO.saturday_of_week(f"2026-W{WEEKS[-1]:02d}") - pd.Timedelta(days=1)).date()
    con = duckdb.connect()
    tmp = SCR + "duck_tmp"
    os.makedirs(tmp, exist_ok=True)
    con.execute(f"SET memory_limit='9GB'; SET threads=6; SET temp_directory='{tmp}'; SET preserve_insertion_order=false; SET max_temp_directory_size='8GB'")
    pw["wk_num"] = pw["week"].astype(int)
    con.register("pairs_df", pw[["wk_num", "pc"]].rename(columns={"pc": "pc_key"}))
    con.execute("CREATE TABLE pairs AS SELECT DISTINCT * FROM pairs_df")
    sat = pd.DataFrame({"wk_num": WEEKS, "s": [RO.saturday_of_week(f"2026-W{w:02d}").date() for w in WEEKS]})
    con.register("sat_df", sat)
    con.execute("CREATE TABLE satd AS SELECT wk_num, CAST(s AS DATE) AS s FROM sat_df")
    log(f"pairs (Saturday, PC): {len(pw):,}; window dates {lo} .. {hi}")
    pw = pw.reset_index(drop=True)

    res, avail, meta = [], [], {"tables": {}}

    def compare(tname, M, cols, stats_names):
        """M: DataFrame with wk_num, pc_key and '<stat>__<col>' columns (NaN = no value) merged to pw order."""
        for i in issues:
            ic, ik = pw[f"case__{i}"].to_numpy() if f"case__{i}" in pw else None, pw[f"ctrl__{i}"].to_numpy() if f"ctrl__{i}" in pw else None
            if ic is None or ic.sum() == 0:
                continue
            for stat in stats_names:
                X = M[[f"{stat}__{c}" for c in cols]].to_numpy(dtype=float)
                a, b = X[ic], X[ik]
                na, nb = np.sum(~np.isnan(a), 0), np.sum(~np.isnan(b), 0)
                with np.errstate(all="ignore"):
                    ma, mb = np.nanmean(a, 0), np.nanmean(b, 0)
                    va, vb = np.nanvar(a, 0, ddof=1), np.nanvar(b, 0, ddof=1)
                    sp = np.sqrt(((na - 1) * va + (nb - 1) * vb) / np.maximum(na + nb - 2, 1))
                    dd = np.where((na >= 30) & (nb >= 30) & (sp > 0), (ma - mb) / sp, np.nan)
                    meda, medb = np.nanmedian(a, 0), np.nanmedian(b, 0)
                for j, c in enumerate(cols):
                    res.append((i, tname, c, stat, int(ic.sum()), int(ik.sum()), na[j] / ic.sum(), nb[j] / ik.sum(), meda[j], medb[j], ma[j], mb[j], sp[j], dd[j]))

    def availability(tname, anyv, anyrow):
        for i in issues:
            if f"case__{i}" not in pw:
                continue
            ic, ik = pw[f"case__{i}"].to_numpy(), pw[f"ctrl__{i}"].to_numpy()
            if ic.sum() == 0:
                continue
            for wk in WEEKS + [None]:
                m = (pw["wk_num"] == wk).to_numpy() if wk else np.ones(len(pw), bool)
                nc, nk = int((ic & m).sum()), int((ik & m).sum())
                if nc == 0 or nk == 0:
                    continue
                avail.append(dict(table=tname, issue=i, week=wk or 0, cases=nc, controls=nk, cases_with_value=int((anyv & ic & m).sum()), controls_with_value=int((anyv & ik & m).sum()),
                                  cases_with_row=int((anyrow & ic & m).sum()), controls_with_row=int((anyrow & ik & m).sum())))

    def run_table(tname, globs):
        t0 = time.time()
        check_disk(tname)
        cols = numeric_cols(globs)
        is_top = tname == "top processes"
        cap = {}
        if is_top:
            tr_lo = (RO.saturday_of_week(f"2026-W{TRAIN[0]:02d}") - pd.Timedelta(days=7)).date()
            fs = [f for f in sorted(glob.glob(globs[0])) if TRAIN[0] <= int(os.path.basename(f)[6:8]) <= TRAIN[1]]
            q = ", ".join(f'quantile_cont(try_cast("{c}" AS DOUBLE), 0.999) AS "{c}"' for c in cols)
            cap_all = {k: float(v) for k, v in con.execute(f"SELECT {q} FROM read_parquet({fs}, union_by_name=true)").df().iloc[0].items()}
            qp = ", ".join(f'quantile_cont(CASE WHEN try_cast("{c}" AS DOUBLE) > 0 THEN try_cast("{c}" AS DOUBLE) END, 0.999) AS "{c}"' for c in cols)
            cap_pos = {k: float(v) for k, v in con.execute(f"SELECT {qp} FROM read_parquet({fs}, union_by_name=true)").df().iloc[0].items()}
            # a column that is 0 on more than 99.9 % of the PC-days (metric_top*) has a 99.9th percentile of 0: clipping there would erase it, and the 99.9th percentile of its positive values is itself
            # one of the impossible values (the positives are few). A top-N value cannot exceed the same day's metric_max, so such a column is clipped at the cap of metric_max.
            cap = {c: (cap_all[c] if cap_all[c] > 0 else cap_all["metric_max"]) for c in cols}
            meta["top_cap_all_values"], meta["top_cap_positive_values"] = cap_all, cap_pos
            n_train = con.execute(f"SELECT count(*), count(metric_max) FROM read_parquet({fs}, union_by_name=true)").fetchone()
            clip_train = con.execute("SELECT " + ", ".join(f'count(*) FILTER (WHERE try_cast("{c}" AS DOUBLE) > {cap[c]!r}) AS "{c}"' for c in cols) + f" FROM read_parquet({fs}, union_by_name=true)").df().iloc[0].to_dict()
            meta["top_cap_99_9"] = cap
            meta["top_train_pcdays"] = int(n_train[0])
            meta["top_train_pcdays_metric_max_present"] = int(n_train[1])
            meta["top_clipped_in_training_weeks"] = {k: int(v) for k, v in clip_train.items()}
            log(f"top processes: caps from {n_train[0]:,} training PC-days; clipped in training weeks (metric_max): {int(clip_train['metric_max']):,}")
        src = src_sql(globs, cols, lo, hi)
        con.execute("DROP VIEW IF EXISTS srcv")
        con.execute(f"CREATE VIEW srcv AS SELECT * FROM {src}")
        stats_names = ["mean", "max", "trend"] + (["median"] if is_top else [])
        parts = []
        anyexpr = "coalesce(" + ", ".join(f'd."{c}"' for c in cols) + ")" if cols else "NULL"
        frames = []
        for k in range(0, len(cols), 25):
            ch = cols[k:k + 25]
            v = {c: (f'(CASE WHEN d."{c}" > {cap[c]!r} THEN {cap[c]!r} ELSE d."{c}" END)' if is_top else f'd."{c}"') for c in ch}
            sel = ", ".join(f'avg({v[c]}) AS "mean__{c}", max({v[c]}) AS "max__{c}", regr_slope({v[c]}, CAST(date_diff(\'day\', x.s - {LOOK}, d.d) AS DOUBLE)) AS "trend__{c}"' + (f', median(d."{c}") AS "median__{c}"' if is_top else "") for c in ch)
            extra = f", count(*) AS n_rows, max(CASE WHEN {anyexpr} IS NOT NULL THEN 1 ELSE 0 END) AS any_value" if k == 0 else ""
            df = con.execute(f"""SELECT p.wk_num, p.pc_key{extra}, {sel} FROM pairs p JOIN satd x ON x.wk_num = p.wk_num
                                 JOIN srcv d ON d.pc_key = p.pc_key AND d.d BETWEEN x.s - {LOOK} AND x.s - 1 GROUP BY 1, 2""").df()
            frames.append(df)
        base = frames[0]
        for f2 in frames[1:]:
            base = base.merge(f2, on=["wk_num", "pc_key"], how="outer")
        M = pw[["wk_num", "pc"]].rename(columns={"pc": "pc_key"}).merge(base, on=["wk_num", "pc_key"], how="left")
        anyv = (M["any_value"].fillna(0).to_numpy() > 0)
        anyrow = M["n_rows"].notna().to_numpy()
        compare(tname, M, cols, stats_names)
        availability(tname, anyv, anyrow)
        meta["tables"][tname] = dict(columns=len(cols), globs=globs, first_file=sorted(glob.glob(globs[0]))[0], pairs_with_value=int(anyv.sum()))
        if is_top:
            clipped = con.execute("SELECT count(*) AS windows_pcdays, count(*) FILTER (WHERE " + " OR ".join(f'd."{c}" > {cap[c]!r}' for c in cols) + ") AS clipped_any, " +
                                  ", ".join(f'count(*) FILTER (WHERE d."{c}" > {cap[c]!r}) AS "{c}"' for c in cols) + ", count(*) FILTER (WHERE d.metric_max IS NULL) AS metric_max_missing " +
                                  f"FROM (SELECT DISTINCT p.pc_key, d.* EXCLUDE (pc_key) FROM pairs p JOIN satd x ON x.wk_num = p.wk_num JOIN srcv d ON d.pc_key = p.pc_key AND d.d BETWEEN x.s - {LOOK} AND x.s - 1) d").df().iloc[0].to_dict()
            meta["top_windows"] = {k: int(v) for k, v in clipped.items()}
            log("top processes, PC-days inside the check windows: " + json.dumps(meta["top_windows"])[:400])
        log(f"[{tname}] {len(cols)} columns in {time.time() - t0:.0f}s, free {check_disk():.1f} GB")

    for tname, (globs, _) in SRC.items():
        try:
            run_table(tname, globs)
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001
            import traceback
            log(f"[{tname}] FAILED {e!r}\n{traceback.format_exc()[-800:]}")
            meta["tables"][tname] = dict(failed=repr(e))
    # history tables: number of changed names per PC-day
    for tname, f in HISTORY.items():
        try:
            check_disk(tname)
            lo_s, hi_s = str(lo), str(hi)
            con.execute("DROP VIEW IF EXISTS srcv")
            con.execute(f"""CREATE VIEW srcv AS SELECT pc_key, CAST(date AS DATE) AS d, CAST(length(changed_names) - length(replace(changed_names, '|', '')) + 1 AS DOUBLE) AS n_changed
                            FROM read_parquet('{f}') WHERE CAST(date AS DATE) BETWEEN DATE '{lo_s}' AND DATE '{hi_s}'""")
            df = con.execute(f"""SELECT p.wk_num, p.pc_key, count(*) AS n_rows, 1 AS any_value, avg(d.n_changed) AS "mean__n_changed", max(d.n_changed) AS "max__n_changed",
                                 regr_slope(d.n_changed, CAST(date_diff('day', x.s - {LOOK}, d.d) AS DOUBLE)) AS "trend__n_changed", sum(d.n_changed) AS "sum__n_changed", count(*) AS "days__n_changed"
                                 FROM pairs p JOIN satd x ON x.wk_num = p.wk_num JOIN srcv d ON d.pc_key = p.pc_key AND d.d BETWEEN x.s - {LOOK} AND x.s - 1 GROUP BY 1, 2""").df()
            M = pw[["wk_num", "pc"]].rename(columns={"pc": "pc_key"}).merge(df, on=["wk_num", "pc_key"], how="left")
            compare(tname, M, ["n_changed"], ["mean", "max", "trend", "sum", "days"])
            availability(tname, M["n_rows"].notna().to_numpy(), M["n_rows"].notna().to_numpy())
            meta["tables"][tname] = dict(columns=1, globs=[f], pairs_with_value=int(M["n_rows"].notna().sum()))
            log(f"[{tname}] done")
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001
            import traceback
            log(f"[{tname}] FAILED {e!r}\n{traceback.format_exc()[-800:]}")
    R = pd.DataFrame(res, columns=["issue", "table", "column", "summary", "n_cases", "n_controls", "share_cases_with_value", "share_controls_with_value", "median_cases", "median_controls",
                                   "mean_cases", "mean_controls", "pooled_sd", "cohens_d"])
    R.to_csv(SCR + "signal_all_columns.csv", index=False)
    pd.DataFrame(avail).to_csv(SCR + "signal_availability_raw.csv", index=False)
    json.dump(meta, open(SCR + "signal_meta.json", "w"), indent=1, default=str)
    log(f"done: {len(R):,} rows, {len(avail):,} availability rows")


if __name__ == "__main__":
    main()
