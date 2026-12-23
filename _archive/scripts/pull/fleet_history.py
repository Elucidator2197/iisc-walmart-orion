#!/usr/bin/env python3
"""Prompt 11b - older history of the four core Orion tables (the 15 readings), one row per PC per day, reduced in BigQuery.
Own run state in runs/2026-10-23_pull/ (state_fleet_history.json, pull_fleet_history.log, query_log_fleet_history.csv,
approvals_fleet_history.json); output into data/incoming/fleet_history/.

  earliest    first day of each core table (reads load_date only)
  plan        dry-run the history query and estimate the output
  test        27-29 Jul through the same query, compared with the local reader (ingest.parse_value) on raw fleet_uniform rows
  run         the full history, newest weeks first, stop at the disk floor
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-23_pull"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_fleet_history.json", K.RUN / "pull_fleet_history.log", K.RUN / "query_log_fleet_history.csv"
K.BUDGET_TOTAL_BYTES = 1e12          # standing approval: under 1,000 GB for this prompt's Orion history
K.BUDGET_PER_QUERY_BYTES = 1e12
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_fleet_history.json"

import pandas as pd  # noqa: E402

import pull_option_a as PA  # noqa: E402  (constants only)
from orion_ew.data import ingest as I  # noqa: E402

PULL = "fleet_history"
SRC = B.SOURCE_DATASET
CORE = list(PA.CORE)
LAST_DAY = "2026-07-26"
FLOOR_START = "2026-05-01"
FLEET = K.ROOT / "data" / "raw" / "orion" / "_pulls" / "2026-10-23" / "pc_lists" / "fleet_uniform" / "fleet_pcs.csv.gz"
PF, DF, EC = I.PERF_FIELDS, I.DETAIL_FIELDS, I.EVENT_CATS
READINGS = list(PF) + list(DF) + ["event_total"] + list(EC.values()) + ["crash_count"]
MISSING = sorted(I._MISSING)
WS = " \\t\\r\\n"

_T = f"TRIM(v, '{WS}')"
_S = f"LOWER(TRIM(v, '{WS}'))"
_NUMRE = "r'\\d+(?:\\.\\d+)?'"
# ingest.parse_value as a SQL function: sentinels / errors -> NULL; "less than N" -> N / 2; "a-b" -> midpoint; else the first number
PV = f"""
CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64 AS (
  CASE
    WHEN v IS NULL THEN NULL
    WHEN {_S} IN ({', '.join("'" + m + "'" for m in MISSING)}) OR STARTS_WITH({_S}, 'not available') OR STRPOS({_S}, 'error') > 0 THEN NULL
    WHEN STARTS_WITH({_S}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) / 2
    WHEN REGEXP_CONTAINS({_T}, r'^\\d+(?:\\.\\d+)?\\s*-\\s*\\d+(?:\\.\\d+)?$')
      THEN (SAFE_CAST(REGEXP_EXTRACT({_T}, r'^(\\d+(?:\\.\\d+)?)\\s*-') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({_T}, r'-\\s*(\\d+(?:\\.\\d+)?)$') AS FLOAT64)) / 2
    ELSE SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) END);
"""


def history_sql(d0, d1):
    key = "LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d"
    ok = (f"computer_name IS NOT NULL AND TRIM(computer_name) != '' AND LENGTH(SUBSTR(load_date, 1, 10)) = 10 "
          f"AND SUBSTR(load_date, 1, 10) BETWEEN '{d0}' AND '{d1}'")
    perf = ", ".join(f"MAX(pv({f})) AS {m}" for m, f in PF.items())
    det = ", ".join(f"MAX(pv({f})) AS {m}" for m, f in DF.items())
    cats = ", ".join(f"IFNULL(SUM(IF(cat = '{c}', v, NULL)), 0) AS {m}" for c, m in EC.items())
    return PV + f"""
WITH perf AS (SELECT {key}, {perf} FROM `{SRC}.device_performance_daily_summary` WHERE {ok} GROUP BY n, d),
det AS (SELECT {key}, {det} FROM `{SRC}.device_daily_detail` WHERE {ok} GROUP BY n, d),
ev0 AS (SELECT {key}, LOWER(IFNULL(event_category, '')) AS cat, MAX(pv(event_match_count)) AS v
        FROM `{SRC}.device_performance_event_daily_summary` WHERE {ok} GROUP BY n, d, cat),
ev AS (SELECT n, d, IFNULL(SUM(IF(v IS NOT NULL AND cat != '' AND NOT STARTS_WITH(cat, '['), v, NULL)), 0) AS event_total, {cats}
       FROM ev0 GROUP BY n, d),
cr0 AS (SELECT {key}, IFNULL(process_name, '') AS p, MAX(pv(crash_count)) AS v
        FROM `{SRC}.application_crash_daily_log` WHERE {ok} GROUP BY n, d, p),
cr AS (SELECT n, d, IFNULL(SUM(v), 0) AS crash_count FROM cr0 GROUP BY n, d),
pres AS (SELECT n, d FROM perf UNION DISTINCT SELECT n, d FROM det UNION DISTINCT SELECT n, d FROM ev0 UNION DISTINCT SELECT n, d FROM cr0)
SELECT pres.n, pres.d, {', '.join('perf.' + m for m in PF)}, {', '.join('det.' + m for m in DF)},
       IFNULL(ev.event_total, 0) AS event_total, {', '.join(f'IFNULL(ev.{m}, 0) AS {m}' for m in EC.values())},
       IFNULL(cr.crash_count, 0) AS crash_count
FROM pres LEFT JOIN perf USING (n, d) LEFT JOIN det USING (n, d) LEFT JOIN ev USING (n, d) LEFT JOIN cr USING (n, d)
ORDER BY pres.n, pres.d"""


def sp():
    return []


def earliest_sql(t):
    return (f"SELECT SUBSTR(load_date, 1, 10) AS d, COUNT(*) AS n FROM `{SRC}.{t}` "
            f"WHERE LENGTH(SUBSTR(load_date, 1, 10)) = 10 AND SUBSTR(load_date, 1, 10) < '2026-07-27' GROUP BY d ORDER BY d")


def earliest(run=False):
    cl = B.client()
    out = {}
    for t in CORE:
        nb = B.dry(cl, earliest_sql(t), sp(), f"earliest:{t}", "count")
        out[t] = nb
    if not run:
        return out
    res = {}
    for t in CORE:
        job = B.start(cl, earliest_sql(t), sp(), f"earliest:{t}", out[t])
        B.finish(job, f"earliest:{t}", out[t])
        rows = [r for b in B.arrow_batches(job) for r in b]
        df = pd.DataFrame(rows)
        res[t] = {"first_day": df["d"].min(), "last_day_before_27jul": df["d"].max(), "days": int(len(df))}
        df.to_csv(K.RUN / f"earliest_days_{t}.csv", index=False)
        K.log(f"[earliest] {t}: {res[t]}")
    K.update_state("earliest", res)
    return res


def fleet_hosts():
    return set(pd.read_csv(FLEET, dtype=str, usecols=["host"])["host"])


def week_of(day):
    y, w, _ = date.fromisoformat(str(day)[:10]).isocalendar()
    return f"{y}-W{w:02d}"


def ordered_sql(d0, d1):
    """The history query, newest ISO week first, then PC, then day (so each week's file is written in one go and compresses well)."""
    base = history_sql(d0, d1).rsplit("ORDER BY", 1)[0]
    cols = "pres.n, pres.d, " + ", ".join(READINGS)
    return base.replace("SELECT pres.n, pres.d,", "SELECT pres.n, pres.d, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', pres.d)) AS wk,", 1) + \
        "ORDER BY wk DESC, pres.n, pres.d"


def est_bytes_per_row():
    """Measured: the fleet store's own rows (same 15 readings) written as JSON lines, gzipped, PC-sorted."""
    import glob
    import gzip
    import io
    f = sorted(glob.glob(str(K.ROOT / "data" / "fleet" / "telemetry" / "2026-W35.parquet")))[0]
    df = pd.read_parquet(f).sort_values(["pc_key", "date"]).head(1_000_000)
    b = io.BytesIO()
    with gzip.GzipFile(fileobj=b, mode="wb", compresslevel=6) as g:
        for r in df.itertuples(index=False):
            g.write((json.dumps({"n": r.host, "d": str(r.date)[:10], **{m: (None if getattr(r, m) != getattr(r, m) else round(float(getattr(r, m)), 4)) for m in READINGS}}) + "\n").encode())
    return b.tell() / len(df)


def plan():
    cl = B.client()
    nb = B.dry(cl, ordered_sql(FLOOR_START, LAST_DAY), sp(), "history_full", "data")
    bpr = est_bytes_per_row()
    days = (date.fromisoformat(LAST_DAY) - date.fromisoformat(FLOOR_START)).days + 1
    rows = 334_000 * days
    nb_t = B.dry(cl, ordered_sql("2026-07-27", "2026-07-29"), sp(), "history_test_27_29_jul", "data")
    K.log(f"[plan] window {FLOOR_START}..{LAST_DAY} ({days} days), ~{rows:,} PC-days; scan {nb / 1e9:,.1f} GB (${nb / 1e12 * K.USD_PER_TB:.2f}); "
          f"test query {nb_t / 1e9:,.1f} GB; measured {bpr:.1f} B/row gz -> est. output {rows * bpr * 1.25 / 1e9:.2f} GB (with 25% margin); free {K.free_gb():.1f} GB")
    K.update_state("plan", {"scan_bytes": nb, "test_scan_bytes": nb_t, "bytes_per_row": bpr, "est_rows": rows,
                            "est_output_gb": rows * bpr * 1.25 / 1e9})


def test():
    """27-29 Jul: the SQL result vs the local reader (ingest._read_table + the ingest.run row logic) on the raw fleet_uniform rows."""
    import numpy as np
    from concurrent.futures import ProcessPoolExecutor
    cl = B.client()
    sql = ordered_sql("2026-07-27", "2026-07-29")
    nb = B.dry(cl, sql, sp(), "history_test_27_29_jul", "data")
    job = B.start(cl, sql, sp(), "history_test_27_29_jul", nb)
    B.finish(job, "history_test_27_29_jul", nb)
    sqldf = pd.DataFrame([r for b in B.arrow_batches(job) for r in b])
    K.log(f"[test] SQL result {len(sqldf):,} PC-days for 27-29 Jul, billed {(job.total_bytes_billed or 0) / 1e9:,.1f} GB")
    fl = pd.read_csv(FLEET, dtype=str, usecols=["host", "bucket"])
    fl["bucket"] = fl["bucket"].astype(int)
    sample = set(fl.loc[fl.bucket < 50, "host"])           # 5% of the fleet, by the same hash
    sqldf["host"] = sqldf["n"].str.split(".").str[0]
    sq = sqldf[sqldf["host"].isin(sample)].copy()
    files = [(str(K.ROOT / "data" / "raw" / "orion" / t / "2026-W31" / "fleet_uniform.jsonl.gz"), t, sorted(sample)) for t in CORE]
    with ProcessPoolExecutor(4) as ex:
        parts = list(ex.map(_local_table, files))
    daily, evt, crash, dups, present = {}, {}, {}, {}, set()
    nrows_all, mx_all = {}, {}
    for t, d, c, n_by_key, nrows, mx in parts:
        present |= set(n_by_key)
        for k, v in nrows.items():
            nrows_all[k] = nrows_all.get(k, 0) + v
            dups[k] = max(dups.get(k, 0), v - 1)
        for k, v in mx.items():
            mx_all.setdefault(k, {}).update(v)
        for k, v in d.items():
            daily.setdefault(k, {}).update(v)
        for k, v in c.items():
            if t == "device_performance_event_daily_summary":
                evt.setdefault(k, {}).update(v)
            else:
                crash.setdefault(k, {}).update(v)
    rows = []
    for (h, day) in present:
        v = daily.get((h, day), {})
        e = evt.get((h, day), {})
        rows.append({"n": h, "d": day, **{m: v.get(m, np.nan) for m in list(PF) + list(DF)},
                     "event_total": sum(x for (k, _), x in e.items() if k == "evt"),
                     **{m: e.get(("evt", c), 0.0) for c, m in EC.items()},
                     "crash_count": sum(x for (k, _), x in crash.get((h, day), {}).items() if k == "crash")})
    loc = pd.DataFrame(rows)
    sq = sq[sq["d"] >= "2026-07-27"]
    m = sq.merge(loc, on=["n", "d"], how="outer", suffixes=("_sql", "_loc"), indicator=True)
    out = {"sample_pcs": len(sample), "sql_rows": len(sq), "local_rows": len(loc), "only_sql": int((m["_merge"] == "left_only").sum()),
           "only_local": int((m["_merge"] == "right_only").sum()), "per_reading": {}}
    both = m[m["_merge"] == "both"]
    bad_keys = set()
    for r in READINGS:
        a, b = both[f"{r}_sql"].astype(float), both[f"{r}_loc"].astype(float)
        diff = ~((a == b) | (a.isna() & b.isna()) | ((a - b).abs() < 1e-6))
        out["per_reading"][r] = int(diff.sum())
        bad_keys |= set(zip(both.loc[diff, "n"], both.loc[diff, "d"]))
    dup_keys = {k for k, v in dups.items() if v > 0}
    # same raw rows, same parse_value, aggregated like the SQL (max over duplicate rows): must match 100%
    mxrows = [{"n": h, "d": day, **{m: mx_all.get((h, day), {}).get(m, np.nan) for m in list(PF) + list(DF)}} for (h, day) in present]
    mxdf = pd.DataFrame(mxrows).merge(loc[["n", "d", "event_total", *EC.values(), "crash_count"]], on=["n", "d"], how="left")
    m2 = sq.merge(mxdf, on=["n", "d"], how="outer", suffixes=("_sql", "_max"), indicator=True)
    out["max_aggregate"] = {"rows_only_sql": int((m2["_merge"] == "left_only").sum()), "rows_only_local": int((m2["_merge"] == "right_only").sum()),
                            "differences": {}}
    b2 = m2[m2["_merge"] == "both"]
    for r in READINGS:
        a, b = b2[f"{r}_sql"].astype(float), b2[f"{r}_max"].astype(float)
        out["max_aggregate"]["differences"][r] = int((~((a == b) | (a.isna() & b.isna()) | ((a - b).abs() < 1e-6))).sum())
    out["max_aggregate"]["pc_days_compared"] = int(len(b2))
    out["max_aggregate"]["total_differences"] = int(sum(out["max_aggregate"]["differences"].values()))
    out["pc_days_compared"] = int(len(both))
    out["pc_days_with_a_difference"] = len(bad_keys)
    out["differences_on_pc_days_with_duplicate_rows"] = len(bad_keys & dup_keys)
    out["differences_on_pc_days_without_duplicates"] = len(bad_keys - dup_keys)
    out["pc_days_with_duplicate_rows_in_raw"] = len(dup_keys)
    out["duplicate_pc_days_with_conflicting_values"] = len(bad_keys & dup_keys)
    pd.DataFrame(sorted(bad_keys), columns=["n", "d"]).to_csv(K.RUN / "history_test_differences.csv", index=False)
    K.update_state("test", out)
    K.log(f"[test] {json.dumps(out)}")
    return out


def _local_table(args):
    """Worker: ingest._read_table on the 27-29 Jul rows of the sample PCs, keyed by the full lower-cased name like the SQL."""
    path, table, sample = args
    sample = set(sample)
    import gzip as gz
    I.short_host = lambda name: str(name or "").strip().lower()

    def rows(p):
        with gz.open(p, "rt", encoding="utf-8") as f:
            for line in f:
                if '"load_date": "2026-07-2' not in line and '"load_date":"2026-07-2' not in line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                d = str(r.get("load_date") or "")[:10]
                if d in ("2026-07-27", "2026-07-28", "2026-07-29") and str(r.get("computer_name") or "").split(".")[0].strip().lower() in sample:
                    yield r
    I._rows = rows
    _, daily, counts, _, present = I._read_table((path, table))
    fields = {**PF, **DF}
    nrows, mx = {}, {}
    if table in ("device_performance_daily_summary", "device_daily_detail"):
        fmap = PF if table == "device_performance_daily_summary" else DF
        for r in rows(path):
            k = (str(r.get("computer_name")).strip().lower(), str(r.get("load_date"))[:10])
            nrows[k] = nrows.get(k, 0) + 1
            slot = mx.setdefault(k, {})
            for m, f in fmap.items():
                v = I.parse_value(r.get(f))
                if v is not None:
                    slot[m] = v if m not in slot else max(slot[m], v)
    return table, daily, counts, {k: 1 for k in present}, nrows, mx


def run():
    cl = B.client()
    hosts = fleet_hosts()
    sql = ordered_sql(FLOOR_START, LAST_DAY)
    nb = B.dry(cl, sql, sp(), "history_full", "data")
    K.log(f"[run] history {FLOOR_START}..{LAST_DAY}: scan {nb / 1e9:,.1f} GB; free {K.free_gb():.1f} GB")
    ap = json.loads(B.APPROVALS.read_text()) if B.APPROVALS.exists() else {}
    ap["history_full"] = {"approved_by": "user (Prompt 11b standing approval: total under 1,000 GB)", "when": K.now(),
                          "dry_run": f"{nb / 1e9:,.1f} GB; running total after this query {(K.billed_total() + nb) / 1e9:,.0f} GB"}
    B.APPROVALS.write_text(json.dumps(ap, indent=1))
    job = B.start(cl, sql, sp(), "history_full", nb)
    K.log("[run] query started/attached; waiting")
    B.finish(job, "history_full", nb)
    billed = job.total_bytes_billed or 0
    st = K.load_state()
    est_week = float(st.get("plan", {}).get("est_output_gb", 1.5)) / 13 * 1e9
    cur, w, n_wk, pcs, days_done, weeks_done, stopped = None, None, 0, set(), set(), [], None
    dropped = 0
    days_wk = set()

    def close_week():
        nonlocal w, n_wk, pcs, days_wk
        if w is None:
            return
        r = w.close()
        wk = cur
        (K.INCOMING / PULL / f"orion_week_{wk}" / "core_readings_daily.done").write_text(f"{r['rows']} rows\n")
        K.manifest_add({"source": "orion", "table": "core_readings_daily", "pull": PULL, "group": "all", "week": wk,
                        "file": f"{PULL}/orion_week_{wk}/core_readings_daily.jsonl.gz", **r, "bytes_scanned": int(billed * 0),
                        "cost_usd": 0, "query_job": job.job_id[:12], "pulled_at": K.now(),
                        "notes": f"one row per PC per day, 15 readings cleaned in BigQuery (ingest.parse_value as SQL), event counts max per category then summed, "
                                 f"crash counts max per process then summed; {len(days_wk)} days; query scan and cost are on the run's own row"})
        weeks_done.append({"week": wk, "rows": r["rows"], "pcs": r["pcs"], "days": sorted(days_wk), "gz_bytes": r["size_bytes"]})
        K.update_state("weeks", weeks_done)
        K.log(f"[run] {wk} done: {r['rows']:,} rows, {r['pcs']:,} PCs, {len(days_wk)} days, {r['size_bytes'] / 1e6:.0f} MB; free {K.free_gb():.1f} GB")
        w, n_wk, pcs, days_wk = None, 0, set(), set()

    try:
        for batch in B.arrow_batches(job):
            for row in batch:
                if row["wk"] != cur:
                    close_week()
                    cur = row["wk"]
                    if K.free_gb() - est_week * 1.25 / 1e9 < K.MIN_FREE_GB:
                        stopped = f"stopped before {cur}: free {K.free_gb():.1f} GB, a week needs about {est_week / 1e9:.2f} GB"
                        break
                    w = K.GzWriter(K.INCOMING / PULL / f"orion_week_{cur}" / "core_readings_daily.jsonl.gz")
                if row["n"].split(".")[0] not in hosts:
                    dropped += 1
                    continue
                out = {"computer_name": row["n"], "load_date": row["d"], **{m: row[m] for m in READINGS}}
                w.write(json.dumps(out, separators=(",", ":")) + "\n", pc=row["n"].split(".")[0], days=(row["d"],))
                days_wk.add(row["d"])
                n_wk += 1
            if stopped:
                break
            K.check_disk()
        if not stopped:
            close_week()
        else:
            if w is not None:
                w.abort()
    except BaseException:
        if w is not None:
            w.abort()
        raise
    K.update_state("run", {"done": True, "stopped": stopped, "weeks": [x["week"] for x in weeks_done], "billed_bytes": billed,
                           "dropped_not_in_fleet": dropped, "finished": K.now()})
    K.log(f"[run] finished; weeks {[x['week'] for x in weeks_done]}; stopped: {stopped}; dropped rows of PCs outside the list {dropped:,}; "
          f"billed {billed / 1e9:,.1f} GB; free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["earliest-dry", "earliest", "plan", "test", "run"])
    a = ap.parse_args()
    {"earliest-dry": lambda: earliest(False), "earliest": lambda: earliest(True), "plan": plan, "test": test, "run": run}[a.step]()


if __name__ == "__main__":
    main()
