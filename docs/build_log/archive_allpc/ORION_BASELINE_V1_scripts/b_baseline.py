"""ORION_BASELINE_V1, step B: the baseline of every Orion reading we use, per PC-day, by PC type (ALL PCs = Windows + Mac + VM). Read only, one process, one table at a time.

For each daily table (catalog.py): the PC-days of 50,000 sampled PCs (hash order of the registry, Windows + Mac + VM) in W22-W37 (Mon 25 May - Sun 13 Sep 2026); fill rate, percentiles, share of zeros,
share of PC-days with at least one (counts), median on those days, median absolute day-to-day change of the same PC (consecutive days only), range checks; part 4 weekly fleet shares; and the mean of each
reading over the 7 days before each Saturday of W22-W37 for the sampled PCs and for every PC with a device ticket (scratch parquet, used by step C). Free disk is checked before every table (stop under 22 GB).
Days after Sun 13 Sep are never read; week files above W37 are never opened. No PC key, name or ticket is written to reports/.

Run: .venv/bin/python -I docs/build_log/ORION_BASELINE_V1_scripts/b_baseline.py <scratch_dir> [table ...]
"""
import json
import os
import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import duckdb
import pandas as pd

import catalog as C

SCRATCH = Path(sys.argv[1])
OUT = ROOT / "reports" / "orion_baseline_v1"
REG = ROOT / "data" / "store" / "fleet" / "pcs.parquet"
FLOOR = 12 * 10 ** 9                     # owner, 2 Nov: the 22 GB floor may drop by up to 10 GB -> stop under 12 GB
N_SAMPLE = 50000
QS = [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
SATS = [date.fromisocalendar(2026, w, 6) for w in range(22, 38)]


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def guard(where):
    free = shutil.disk_usage(str(ROOT / "data")).free
    if free < FLOOR:
        print(f"STOP: free disk {free / 1e9:.2f} GB is under 12 GB at {where}", flush=True)
        raise SystemExit(3)
    log(f"free disk {free / 1e9:.2f} GB before {where}")


def num(col):
    return f"NULLIF(NULLIF(try_cast({col} AS DOUBLE), -99999), 99999)"


def expr_for(col):
    base = num(col)
    if col == "bat_health_pct":
        return f"(CASE WHEN {base} > 120 THEN NULL ELSE {base} END)"
    if col == "bat_cycles":
        return f"(CASE WHEN {base} = 65535 THEN NULL ELSE {base} END)"
    return base


def main():
    only = sys.argv[2:]
    SCRATCH.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    guard("start")
    con = duckdb.connect()
    tmp = SCRATCH / "duck_tmp"
    tmp.mkdir(exist_ok=True)
    con.execute(f"SET memory_limit='14GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='1GB'; SET preserve_insertion_order=false")
    con.execute(f"""CREATE TEMP TABLE reg AS SELECT pc_key, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' END AS ptype
                    FROM read_parquet('{REG}') WHERE exclusion IN ('in', 'Mac', 'virtual machine')""")
    con.execute(f"CREATE TEMP TABLE samp AS SELECT pc_key FROM reg ORDER BY hash(pc_key) LIMIT {N_SAMPLE}")
    con.execute(f"CREATE TEMP TABLE casepc AS SELECT DISTINCT pc AS pc_key FROM read_parquet('{SCRATCH / 'case_tickets.parquet'}') WHERE any_device")
    con.execute("""CREATE TEMP TABLE sel AS SELECT r.pc_key, r.ptype, (s.pc_key IS NOT NULL) AS in_sample, (c.pc_key IS NOT NULL) AS in_case
                   FROM reg r LEFT JOIN samp s USING (pc_key) LEFT JOIN casepc c USING (pc_key) WHERE s.pc_key IS NOT NULL OR c.pc_key IS NOT NULL""")
    con.execute("CREATE TEMP TABLE sats AS SELECT unnest(?) AS sat", [SATS])
    sizes = con.execute("SELECT ptype, count(*) FILTER (WHERE in_sample) AS sample_pcs, count(*) FILTER (WHERE in_case) AS case_pcs, count(*) AS in_sel FROM sel GROUP BY ptype ORDER BY 1").df()
    regsz = con.execute("SELECT ptype, count(*) AS registry_pcs FROM reg GROUP BY ptype").df()
    sizes = sizes.merge(regsz, on="ptype")
    sizes.to_csv(OUT / "sample_sizes.csv", index=False)
    log("sample sizes:\n" + sizes.to_string(index=False))

    stat_rows, tab_rows, fleet_rows = [], [], []
    tel_rows = {}
    stat_path, tab_path, fleet_path = OUT / "reading_stats.csv", OUT / "table_coverage.csv", OUT / "fleet_weekly.csv"
    done = set()
    if only and stat_path.exists():                          # re-run of single tables: keep the others
        old = pd.read_csv(stat_path)
        stat_rows = [old[~old["table"].isin(only)]]
        tab_rows = [pd.read_csv(tab_path).query("table not in @only")]
        fleet_rows = [pd.read_csv(fleet_path).query("source_table not in @only")]
    for tname in C.ORDER:
        if only and tname not in only:
            continue
        guard(tname)
        spec = C.T[tname]
        fl = C.files(spec["globs"])
        cols = [c[0] for c in spec["cols"]]
        meta = {c[0]: c for c in spec["cols"]}
        derived = spec.get("derived", [])
        for d_ in derived:
            meta[d_[0]] = d_
        lo = C.TEL_FIRST if tname == "telemetry" else C.PRE_FIRST
        caps = json.loads((ROOT / "results" / "frame_v3b" / "frame" / "top_process_caps.json").read_text())["caps"] if tname == "topproc" else {}
        ex = lambda c: f"LEAST({expr_for(c)}, {caps[c]})" if c in caps else expr_for(c)       # top processes: clipped at the frame's training 99.9th percentile (junk values up to 1e227 exist)
        sel_exprs = ", ".join(f"max({ex(c)}) AS {c}" if spec.get("dedupe") else f"{ex(c)} AS {c}" for c in cols)
        nan_days = spec.get("nan_days", [])
        t0 = time.time()
        if spec.get("dedupe"):
            con.execute(f"""CREATE OR REPLACE TEMP TABLE x0 AS SELECT t.pc_key, s.ptype, s.in_sample, CAST(t.date AS DATE) AS d, {sel_exprs}
                            FROM read_parquet({fl}, union_by_name=true) t JOIN sel s ON t.pc_key = s.pc_key
                            WHERE CAST(t.date AS DATE) BETWEEN DATE '{lo}' AND DATE '{C.BASE_LAST}' GROUP BY 1, 2, 3, 4""")
        else:
            con.execute(f"""CREATE OR REPLACE TEMP TABLE x0 AS SELECT t.pc_key, s.ptype, s.in_sample, CAST(t.date AS DATE) AS d, {sel_exprs}
                            FROM read_parquet({fl}, union_by_name=true) t JOIN sel s ON t.pc_key = s.pc_key
                            WHERE CAST(t.date AS DATE) BETWEEN DATE '{lo}' AND DATE '{C.BASE_LAST}'""")
        dsel = ", ".join(f"({e}) AS {n}" for n, _, _, _, _, _, _, e in derived)
        con.execute(f"CREATE OR REPLACE TEMP TABLE x AS SELECT *{', ' + dsel if dsel else ''} FROM x0")
        if nan_days:
            nd = ", ".join(f"DATE '{n}'" for n in nan_days)
            con.execute("UPDATE x SET " + ", ".join(f"{c} = NULL" for c in cols) + f" WHERE d IN ({nd})")
        con.execute("DROP TABLE x0")
        allc = cols + [dd[0] for dd in derived]
        nrow = con.execute("SELECT count(*) FROM x").fetchone()[0]
        log(f"{tname}: {len(fl)} files, {nrow:,} PC-day rows loaded in {time.time() - t0:.0f}s")

        # ---- baseline table b: sample PCs, W22-W37, with the day-to-day change columns
        lag = ", ".join(f"CASE WHEN d - lag(d) OVER w = 1 THEN abs({c} - lag({c}) OVER w) END AS dc_{c}" for c in allc)
        con.execute(f"""CREATE OR REPLACE TEMP TABLE b AS SELECT pc_key, ptype, d, weekofyear(d) AS wk, {', '.join(allc)}, {lag}
                        FROM x WHERE in_sample AND d BETWEEN DATE '{C.BASE_FIRST}' AND DATE '{C.BASE_LAST}' WINDOW w AS (PARTITION BY pc_key ORDER BY d)""")
        # the day-to-day change needs the day before the first baseline day for a few rows: ignored (one day of 112)
        tc = con.execute("SELECT coalesce(ptype, 'ALL PCs') AS ptype, count(*) AS rows, count(DISTINCT pc_key) AS pcs, count(DISTINCT d) AS days FROM b GROUP BY GROUPING SETS ((ptype), ())").df()
        tc["table"] = tname
        if tname == "telemetry":
            tel_rows = dict(zip(tc["ptype"], tc["rows"]))
        tc["rows_vs_telemetry_pc_days"] = [r / tel_rows[p] if tel_rows.get(p) else None for p, r in zip(tc["ptype"], tc["rows"])]
        tc["rows_per_pc"] = tc["rows"] / tc["pcs"]
        tab_rows.append(tc)

        for c in allc:
            q = f"""SELECT coalesce(ptype, 'ALL PCs') AS grp, count(*) AS rows, count({c}) AS filled, min({c}) AS vmin, max({c}) AS vmax, avg({c}) AS mean,
                           quantile_cont({c}, {QS}) AS q, avg(({c} = 0)::DOUBLE) AS zero_share, avg(({c} >= 1)::DOUBLE) AS any_share,
                           quantile_cont({c}, 0.5) FILTER (WHERE {c} >= 1) AS median_when_any, quantile_cont(dc_{c}, 0.5) AS mad_day, count(dc_{c}) AS n_changes,
                           avg(({c} = round({c}))::DOUBLE) AS integer_share, avg(({c} > 100)::DOUBLE) AS share_over_100, avg(({c} < 0)::DOUBLE) AS share_negative,
                           count(DISTINCT {c}) AS distinct_values
                    FROM b GROUP BY GROUPING SETS ((ptype), ())"""
            r = con.execute(q).df()
            qq = pd.DataFrame([list(v) if v is not None and v is not pd.NA else [None] * len(QS) for v in r.pop("q")], columns=[f"p{int(x * 100):02d}" for x in QS], index=r.index)
            r = pd.concat([r, qq], axis=1)
            r["fill"] = r["filled"] / r["rows"]
            m = meta[c]
            r.insert(0, "table", tname)
            r.insert(1, "col", c)
            r.insert(2, "name", m[1])
            r.insert(3, "meaning", m[2])
            r.insert(4, "unit", m[3])
            r.insert(5, "kind", m[4])
            r.insert(6, "area", m[5])
            r.insert(7, "main", bool(m[6]))
            stat_rows.append(r)

        # ---- part 4: weekly fleet shares for this table
        for fid, fname, ftab, fexpr, how, test in C.FLEET:
            if ftab != tname:
                continue
            col = fexpr
            agg = {"median": f"median({col})", "mostdays": f"avg(CASE WHEN {col} {test} THEN 1.0 ELSE 0.0 END)", "any": f"max({col})", "last": f"arg_max({col}, d)"}[how]
            cond = {"median": f"v {test}", "mostdays": "v > 0.5", "any": f"v {test}", "last": f"v {test}"}[how]
            fr = con.execute(f"""WITH w AS (SELECT pc_key, ptype, wk, {agg} AS v FROM b WHERE {col} IS NOT NULL GROUP BY 1, 2, 3)
                                 SELECT coalesce(ptype, 'ALL PCs') AS grp, wk, count(*) AS pcs_reporting, avg(({cond})::DOUBLE) AS share FROM w GROUP BY GROUPING SETS ((ptype, wk), (wk))""").df()
            fr.insert(0, "measure", fname)
            fr.insert(1, "measure_id", fid)
            fr.insert(2, "source_table", tname)
            fleet_rows.append(fr)

        # ---- the 7 days before each Saturday (step C input)
        guard(tname + " pre-week")
        pw = ", ".join(f"CAST(CASE WHEN count(x.{c}) >= 3 THEN avg(x.{c}) END AS DOUBLE) AS {c}" for c in allc)
        con.execute(f"""COPY (SELECT x.pc_key, s.sat, {pw} FROM x JOIN sats s ON x.d BETWEEN s.sat - 7 AND s.sat - 1 GROUP BY 1, 2)
                        TO '{SCRATCH / ('pw_' + tname + '.parquet')}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
        if tname == "telemetry":
            sel_e = ", ".join(f"count(DISTINCT x.d) FILTER (WHERE x.d BETWEEN s.sat - 43 AND s.sat - 1) AS n_{s.isocalendar()[1]}" for s in SATS[:1])
            con.execute(f"""COPY (SELECT x.pc_key, s.sat, count(DISTINCT x.d) AS n_days FROM x JOIN sats s ON x.d BETWEEN s.sat - 43 AND s.sat - 1 GROUP BY 1, 2)
                            TO '{SCRATCH / 'elig.parquet'}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
        # ---- save after every table
        pd.concat(stat_rows, ignore_index=True).to_csv(stat_path, index=False)
        pd.concat(tab_rows, ignore_index=True).to_csv(tab_path, index=False)
        if fleet_rows:
            pd.concat(fleet_rows, ignore_index=True).to_csv(fleet_path, index=False)
        con.execute("DROP TABLE x; DROP TABLE b")
        log(f"{tname}: done in {time.time() - t0:.0f}s")
    log("all tables done")


if __name__ == "__main__":
    main()
