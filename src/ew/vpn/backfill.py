"""Jobs C and D: the Orion back-fill for the weeks before the local copies start (2026-07-25), whole fleet.

C   battery health (battery_daily_detail), disk SMART (hygiene_checks_daily_summary) and the device performance daily summary: one query per table over the whole range (the views are
    unpartitioned, so one scan per table, as fleet_uniform.py of 23 Oct), the columns the local copy (fleet_uniform pull) already has, the rows split by day into
    data/raw/orion/backfill_vpn1/<table>/<day>.jsonl.gz with a manifest row per file. SQL: `SELECT <local columns> FROM <table> WHERE load_date BETWEEN @from_day AND @to_day AND
    computer_name IS NOT NULL` (sql_for(t, k = all PCs) of fleet_uniform.py).
D   driver and installed-application history: the combined query of _archive/scripts/pull/pull_fleet_names.py (top-100 names, weekly presence per PC, daily version changes, snapshots
    of the (name, version) pairs seen on at least 100 PCs), with the dates, the training weeks and the snapshot dates as parameters instead of constants. The weekly presence and the daily
    changes cover the whole range; the full snapshots are 49 M rows (apps) and 10 M rows (drivers) per date, so as many snapshot dates as the disk allows are taken (choose_snapshots).

Both run only when B3 says the source holds the weeks (decisions in data/raw/orion/_checks_vpn1/B_decisions.json) and only for the tables that fit the disk with the spare of
configs/vpn_pull.yaml. A table is skipped, with the reason in the status file, when it does not fit; the next table still runs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ew.vpn import bq
from ew.vpn import core as K
from ew.vpn import estimates as E

C_FIELDS = ["table", "day", "file", "rows", "size_bytes", "sha256_gz", "sha256_plain_before_gzip", "verified", "bytes_scanned", "cost_usd", "query_job", "pulled_at", "notes"]
D_FIELDS = ["table", "part", "file", "rows", "size_bytes", "sha256_gz", "sha256_plain_before_gzip", "verified", "bytes_scanned", "cost_usd", "query_job", "pulled_at", "notes"]


def out_root() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn1"


def load_decisions() -> Dict[str, Any]:
    p = K.ROOT / "data" / "raw" / "orion" / "_checks_vpn1" / "B_decisions.json"
    return json.loads(p.read_text()) if p.is_file() else {}


# ---------------------------------------------------------------------------------------------------------------- C

def sql_c(ds: str, table: str, cols: List[str]) -> str:
    return f"SELECT {', '.join(cols)} FROM `{ds}.{table}` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL"


def c_sizes_gb(tables: List[str], n_days: int, pull: str) -> Dict[str, float]:
    """Compressed GB of the range from the local copy of the same table (rows per day and bytes per row of the whole-fleet pull)."""
    out = {}
    for t in tables:
        r = E.local_rate(t, pull)
        out[t] = r["rows_per_day"] * n_days * r["bytes_per_row"] / 1e9
    return out


class DayRouter:
    """Rows of one table -> one GzWriter per day of load_date; files are finished together at the end of the stream (a crash leaves only .partial files, removed on the next run)."""

    def __init__(self, job: K.Job, table: str, root: Path):
        self.job, self.table, self.dir = job, table, root / table
        self.w: Dict[str, K.GzWriter] = {}
        self.n = 0
        for p in self.dir.glob("*.jsonl.gz.partial"):
            p.unlink()

    def add(self, row: Dict[str, Any]) -> None:
        day = str(row.get("load_date"))[:10]
        w = self.w.get(day)
        if w is None:
            w = self.w[day] = K.GzWriter(self.dir / f"{day}.jsonl.gz")
        w.write(json.dumps(row, default=str) + "\n")
        self.n += 1

    def abort(self) -> None:
        for w in self.w.values():
            w.abort()

    def close(self, billed: int, job_id: str, usd_per_tb: float) -> Dict[str, int]:
        res = {}
        for day, w in sorted(self.w.items()):
            r = w.close()
            share = r["rows"] / self.n if self.n else 0
            self.job.manifest_add({"table": self.table, "day": day, "file": f"{self.table}/{day}.jsonl.gz", **r, "bytes_scanned": int(billed * share),
                                   "cost_usd": round(billed * share / 1e12 * usd_per_tb, 4), "query_job": job_id[:12], "pulled_at": K.now(),
                                   "notes": "one query for the whole range; scan cost split by row share"})
            res[day] = r["rows"]
        return res


def run_c(sess: Optional[bq.Session] = None, decisions: Optional[Dict[str, Any]] = None, free_gb: Optional[float] = None, tables_override: Optional[List[str]] = None) -> Dict[str, Any]:
    cfg = K.settings()
    b = cfg["backfill"]
    job = K.Job("backfill_C", out_root(), C_FIELDS)
    decisions = decisions if decisions is not None else load_decisions()
    ok = {t: v for t, v in (decisions.get("C") or {}).items() if v.get("ok")}
    if not decisions.get("C"):
        job.log("SKIPPED: B3 has not run (no decisions): run the checks first")
        K.set_status("backfill_C", {"state": "skipped", "reason": "B3 has not run"})
        return {"state": "skipped", "pulled": [], "skipped": {}}
    order = [t for t in (tables_override or b["c_tables"]) if t in ok]
    skipped: Dict[str, str] = {t: "B3: the source has no data for these weeks for the whole fleet" for t in b["c_tables"] if t not in ok}
    days = K.days_between(b["from_day"], b["to_day"])
    sizes = c_sizes_gb(order, len(days), b["c_local_copy"]) if order else {}
    free = K.free_gb() if free_gb is None else free_gb
    plan = E.plan_tables(free, float(cfg["spare_gb"]), sizes, order, [t for t in b["c_priority_if_short_of_disk"] if t in order]) if order else {"pull": [], "skipped": {}, "reason": "nothing eligible"}
    skipped.update(plan["skipped"])
    job.log(f"eligible {order}; estimate GB {({k: round(v, 2) for k, v in sizes.items()})}; free {free:.1f} GB, spare {cfg['spare_gb']} GB: pull {plan['pull']} ({plan['reason']}); skipped {skipped}")
    sess = sess or bq.Session(job)
    ds, usd = bq.dataset(), float(cfg["bigquery"]["usd_per_tb"])
    pulled, failed = [], {}
    for t in plan["pull"]:
        if job.load_state().get("tables", {}).get(t, {}).get("done"):
            pulled.append(t)
            continue
        try:
            cols = E.local_columns(t, b["c_local_copy"])
            sql, params = sql_c(ds, t, cols), bq.scalars(from_day=b["from_day"], to_day=b["to_day"])
            name = f"C:{t}"
            nb = sess.dry(sql, params, name)
            j = sess.start(sql, params, name, nb)
            sess.finish(j, name, nb)
            rt = DayRouter(job, t, out_root())
            try:
                for batch in sess.batches(j):
                    for row in batch:
                        rt.add(row)
                    job.check_disk()
                res = rt.close(j.total_bytes_billed or 0, j.job_id, usd)
            except BaseException:
                rt.abort()
                raise
            job.update_state(f"tables/{t}", {"done": True, "rows": rt.n, "days_with_rows": len(res), "days_without_rows": [str(d) for d in days if str(d) not in res], "columns": cols, "finished": K.now()})
            job.log(f"{t}: {rt.n:,} rows on {len(res)} of {len(days)} days; free {K.free_gb():.1f} GB")
            pulled.append(t)
        except bq.NeedApproval as e:
            failed[t] = str(e)
            job.log(f"{t}: {e}")
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001  one failing table must not stop the others
            failed[t] = f"{type(e).__name__}: {str(e)[:300]}"
            job.log(f"{t}: FAILED {failed[t]}")
    state = "failed" if failed else ("done" if pulled else "skipped")
    K.set_status("backfill_C", {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed})
    return {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed}


# ---------------------------------------------------------------------------------------------------------------- D

def combined_sql(ds: str, host: str, table: str, name_col: str, ver_col: str, start: str, end: str, train_w0: str, train_w1: str, snap_dates: List[str], top_n: int, pop_min: int,
                 fixed_names: bool = False, daily_counts: bool = False, ranges: Optional[List[List[str]]] = None) -> str:
    """The query of _archive/scripts/pull/pull_fleet_names.py (one scan of the table: top names T, weekly presence P, daily version changes C, snapshots S); the range, the training
    weeks that define the top names, the snapshot dates and the two thresholds are arguments (they were constants). `start` and `end` are inlined, not parameters, so the text can be printed.
    Session 2 (10c) options, all off for the session-1 query: `fixed_names` takes the top names from the query parameter @names (rank = position, so the ranks are those of the local
    fleet_names pull) instead of the top-N of the training weeks; `daily_counts` adds the tag N (PCs and name rows per day); `ranges` is a list of [from, to] day ranges that replace start..end
    (a day in any of them is read; the daily changes need two consecutive days inside one range)."""
    snap_in = ", ".join(f"'{d}'" for d in snap_dates) or "''"
    day_filter = " OR ".join(f"load_date BETWEEN '{a}' AND '{b}'" for a, b in (ranges or [[start, end]]))
    day_filter = f"({day_filter})" if ranges and len(ranges) > 1 else day_filter
    if fixed_names:
        top_cte = "top100 AS (SELECT n AS name, CAST(NULL AS INT64) AS n_pcs, off + 1 AS rk FROM UNNEST(@names) AS n WITH OFFSET off)"
    else:
        top_cte = f"""top100 AS (
  SELECT name, COUNT(DISTINCT host) AS n_pcs,
    ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) AS rk
  FROM with_wk
  WHERE wk >= '{train_w0}' AND wk <= '{train_w1}'
  GROUP BY name
  QUALIFY ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) <= {top_n}
)"""
    counts = "\nUNION ALL\nSELECT 'N', d, CAST(COUNT(DISTINCT host) AS STRING), CAST(COUNT(*) AS STRING), '' FROM day_ver GROUP BY d" if daily_counts else ""
    return f"""
WITH base AS (
  SELECT
    {host} AS host,
    SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    {name_col} AS name,
    IFNULL({ver_col}, '') AS ver
  FROM `{ds}.{table}`
  WHERE {day_filter}
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
    AND {name_col} IS NOT NULL AND TRIM({name_col}) != ''
),
day_ver AS (
  SELECT host, d, name, MAX(ver) AS ver
  FROM base GROUP BY host, d, name
),
with_wk AS (
  SELECT *, FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', d)) AS wk
  FROM day_ver
),
{top_cte},
pres AS (
  SELECT w.host, w.wk,
    STRING_AGG(DISTINCT CAST(t.rk AS STRING)) AS ranks
  FROM with_wk w
  JOIN top100 t ON w.name = t.name
  WHERE w.wk IS NOT NULL
  GROUP BY w.host, w.wk
),
chg_raw AS (
  SELECT host, d, name, ver,
    LAG(ver) OVER (PARTITION BY host, name ORDER BY d) AS prev_ver,
    LAG(d) OVER (PARTITION BY host, name ORDER BY d) AS prev_d
  FROM day_ver
),
chg AS (
  SELECT host, d, STRING_AGG(name, '|' ORDER BY name) AS changed
  FROM chg_raw
  WHERE prev_ver IS NOT NULL
    AND ver != prev_ver
    AND DATE_DIFF(SAFE.PARSE_DATE('%Y-%m-%d', d),
                  SAFE.PARSE_DATE('%Y-%m-%d', prev_d), DAY) = 1
  GROUP BY host, d
),
pop AS (
  SELECT name, ver
  FROM day_ver
  GROUP BY name, ver
  HAVING COUNT(DISTINCT host) >= {pop_min}
),
snap AS (
  SELECT dv.host, dv.d AS snap_date, dv.name, dv.ver
  FROM day_ver dv
  JOIN pop ON dv.name = pop.name AND dv.ver = pop.ver
  WHERE dv.d IN ({snap_in})
)
SELECT 'T' AS tag, CAST(rk AS STRING) AS c1, name AS c2,
       CAST(n_pcs AS STRING) AS c3, '' AS c4
FROM top100
UNION ALL
SELECT 'P', host, wk, ranks, '' FROM pres
UNION ALL
SELECT 'C', host, d, changed, '' FROM chg
UNION ALL
SELECT 'S', host, snap_date, name, ver FROM snap{counts}"""


PARTS_BASE = {"T": ("top_names", ("rank", "name", "n_pcs")), "P": ("presence", ("host", "week", "ranks")), "C": ("changes", ("host", "date", "changed_names")),
              "S": ("snapshots", ("host", "snap_date", "name", "version"))}
PARTS = {**PARTS_BASE, "N": ("daily_counts", ("day", "pcs", "name_rows"))}


def d_estimates(label: str, n_weeks: int, n_days: int) -> Dict[str, float]:
    """GB of the weekly presence and the daily changes for the range, and of one snapshot date, from the local fleet_names tables (3 snapshot dates, 9 weeks, 87 days)."""
    s = E.snapshot_stats(label)
    fixed = (s["presence_rows"] / 9 * n_weeks * s["presence_bytes_per_row"] + s["changes_rows"] / 87 * n_days * s["changes_bytes_per_row"]) / 1e9
    per_snap = s["snapshots_rows"] / 3 * s["snapshots_bytes_per_row"] / 1e9
    return {"fixed_gb": fixed, "per_snapshot_gb": per_snap}


def run_d(sess: Optional[bq.Session] = None, decisions: Optional[Dict[str, Any]] = None, free_gb: Optional[float] = None) -> Dict[str, Any]:
    cfg = K.settings()
    b = cfg["backfill"]
    job = K.Job("backfill_D", out_root(), D_FIELDS)
    decisions = decisions if decisions is not None else load_decisions()
    if not decisions.get("D"):
        job.log("SKIPPED: B3 has not run (no decisions): run the checks first")
        K.set_status("backfill_D", {"state": "skipped", "reason": "B3 has not run"})
        return {"state": "skipped", "pulled": [], "skipped": {}}
    ok = [t for t in b["d_tables"] if decisions["D"].get(t, {}).get("ok")]
    skipped = {t: "B3: the source has no weekly history for these weeks for the whole fleet" for t in b["d_tables"] if t not in ok}
    days = K.days_between(b["from_day"], b["to_day"])
    weeks = sorted({K.iso_week(d) for d in days})
    est = {b["d_tables"][t]["label"]: d_estimates(b["d_tables"][t]["label"], len(weeks), len(days)) for t in ok}
    free = K.free_gb() if free_gb is None else free_gb
    room = free - float(cfg["spare_gb"])
    fixed = sum(v["fixed_gb"] for v in est.values())
    per_snap = sum(v["per_snapshot_gb"] for v in est.values())
    choice = E.choose_snapshots(room, fixed, per_snap, list(b["d_snapshot_dates_priority"])) if ok else {"run": False, "dates": [], "reason": "nothing eligible"}
    job.log(f"eligible {ok}; presence+changes {fixed:.2f} GB, one snapshot date {per_snap:.2f} GB; free {free:.1f} GB, spare {cfg['spare_gb']} GB: {choice['reason']}; dates {choice['dates']}")
    if not choice["run"]:
        K.set_status("backfill_D", {"state": "skipped", "reason": choice["reason"], "skipped": skipped})
        return {"state": "skipped", "pulled": [], "skipped": {**skipped, "all": choice["reason"]}}
    sess = sess or bq.Session(job)
    ds, host, usd = bq.dataset(), bq.host_expr(), float(cfg["bigquery"]["usd_per_tb"])
    pulled, failed = [], {}
    for t in ok:
        if job.load_state().get("tables", {}).get(t, {}).get("done"):
            pulled.append(t)
            continue
        spec = b["d_tables"][t]
        try:
            sql = combined_sql(ds, host, t, spec["name"], spec["version"], b["from_day"], b["to_day"], weeks[0], weeks[-1], choice["dates"], int(b["d_top_n"]), int(b["d_pop_min_pcs"]))
            name = f"D:{t}"
            nb = sess.dry(sql, [], name)
            j = sess.start(sql, [], name, nb)
            sess.finish(j, name, nb)
            writers = {tag: K.GzWriter(out_root() / t / f"{part}.jsonl.gz") for tag, (part, _) in PARTS_BASE.items() if not (out_root() / t / f"{part}.jsonl.gz").exists()}
            n = 0
            try:
                for batch in sess.batches(j):
                    for r in batch:
                        tag = r["tag"]
                        if tag in writers:
                            keys = PARTS_BASE[tag][1]
                            vals = (r["c1"], r["c2"], r["c3"]) if tag in ("T", "P", "C") else (r["c1"], r["c2"], r["c3"], r["c4"])
                            writers[tag].write(json.dumps(dict(zip(keys, vals))) + "\n")
                            n += 1
                    job.check_disk()
                billed = j.total_bytes_billed or 0
                for tag, w in writers.items():
                    res = w.close()
                    job.manifest_add({"table": t, "part": PARTS[tag][0], "file": f"{t}/{PARTS[tag][0]}.jsonl.gz", **res, "bytes_scanned": billed, "cost_usd": round(billed / 1e12 * usd, 4),
                                      "query_job": j.job_id[:12], "pulled_at": K.now(), "notes": f"range {b['from_day']}..{b['to_day']}; snapshot dates {choice['dates']}; top names of {weeks[0]}..{weeks[-1]}"})
            except BaseException:
                for w in writers.values():
                    w.abort()
                raise
            job.update_state(f"tables/{t}", {"done": True, "rows": n, "snapshot_dates": choice["dates"], "finished": K.now()})
            job.log(f"{t}: {n:,} rows; free {K.free_gb():.1f} GB")
            pulled.append(t)
        except bq.NeedApproval as e:
            failed[t] = str(e)
            job.log(f"{t}: {e}")
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001
            failed[t] = f"{type(e).__name__}: {str(e)[:300]}"
            job.log(f"{t}: FAILED {failed[t]}")
    state = "failed" if failed else ("done" if pulled else "skipped")
    K.set_status("backfill_D", {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed, "snapshot_dates": choice["dates"]})
    return {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed}


# ---------------------------------------------------------------------------------------------------------------- D2 and D-extension (session 2)

def out_root2() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn2"


def names_from_file(path: Path, n: int = 100) -> List[str]:
    """The top-n names in rank order from a fleet_names *_top_names.json (rank, name, n_pcs): the ranks of the local presence tables."""
    rows = sorted(json.loads(Path(path).read_text()), key=lambda r: int(r["rank"]))
    return [r["name"] for r in rows[:n]]


def history_estimates(label: str, n_weeks: int, n_days: int, snapshots: int) -> Dict[str, float]:
    """GB of one history job for a range from the local fleet_names tables (13 weeks, 87 days, 3 snapshot dates): presence + changes + snapshots."""
    e = d_estimates(label, n_weeks, n_days)
    return {**e, "gb": e["fixed_gb"] + snapshots * e["per_snapshot_gb"]}


def run_history(job_name: str, cfg_key: str, sess: Optional[bq.Session] = None, free_gb: Optional[float] = None) -> Dict[str, Any]:
    """Job D2 (`d2` block of configs/vpn_pull.yaml) or D-extension (`dext`): the combined query of job D with the top-100 names FIXED to those of the local fleet_names pull (so the ranks agree with
    the local presence tables), several day ranges in one scan, the tag N (PCs per day) and the snapshot dates of the block. Output data/raw/orion/backfill_vpn2/<table>/{presence,changes,snapshots,
    daily_counts}.jsonl.gz. The B3 decision is NOT consulted (B3 skipped installed applications because its scan was over the cap, not because the data is missing). A table runs only if its estimate
    + the spare fits the free disk; a failing table does not stop the next."""
    cfg = K.settings()
    b = cfg[cfg_key]
    job = K.Job(job_name, out_root2(), D_FIELDS)
    days = [d for a, z in b["ranges"] for d in K.days_between(a, z)]
    weeks = sorted({K.iso_week(d) for d in days})
    free = K.free_gb() if free_gb is None else free_gb
    sess = sess or bq.Session(job)
    ds, host, usd = bq.dataset(), bq.host_expr(), float(cfg["bigquery"]["usd_per_tb"])
    pulled, skipped, failed = [], {}, {}
    for t, spec in b["tables"].items():
        if job.load_state().get("tables", {}).get(t, {}).get("done"):
            pulled.append(t)
            continue
        est = history_estimates(spec["label"], len(weeks), len(days), len(b["snapshot_dates"]))
        free_now = K.free_gb() if free_gb is None else free
        if est["gb"] + float(cfg["spare_gb"]) > free_now:
            skipped[t] = f"does not fit: {est['gb']:.2f} GB + {cfg['spare_gb']:.0f} GB spare > {free_now:.1f} GB free"
            job.log(f"{t}: {skipped[t]}")
            continue
        try:
            names = names_from_file(K.ROOT / b["names_file"], int(cfg["backfill"]["d_top_n"]))
            sql = combined_sql(ds, host, t, spec["name"], spec["version"], b["ranges"][0][0], b["ranges"][-1][1], "", "", list(b["snapshot_dates"]), int(cfg["backfill"]["d_top_n"]), int(b["pop_min_pcs"]),
                               fixed_names=True, daily_counts=True, ranges=[list(r) for r in b["ranges"]])
            params = bq.arrays(names=names)
            name = f"{'D2' if cfg_key == 'd2' else 'Dx'}:{t}"
            nb = sess.dry(sql, params, name)
            j = sess.start(sql, params, name, nb)
            sess.finish(j, name, nb)
            tags = {k: v for k, v in PARTS.items() if k != "T"}
            writers = {tag: K.GzWriter(out_root2() / t / f"{part}.jsonl.gz") for tag, (part, _) in tags.items() if not (out_root2() / t / f"{part}.jsonl.gz").exists()}
            n = 0
            try:
                for batch in sess.batches(j):
                    for r in batch:
                        tag = r["tag"]
                        if tag in writers:
                            keys = tags[tag][1]
                            vals = (r["c1"], r["c2"], r["c3"]) if tag in ("P", "C", "N") else (r["c1"], r["c2"], r["c3"], r["c4"])
                            writers[tag].write(json.dumps(dict(zip(keys, vals))) + "\n")
                            n += 1
                    job.check_disk()
                billed = j.total_bytes_billed or 0
                for tag, w in writers.items():
                    res = w.close()
                    job.manifest_add({"table": t, "part": tags[tag][0], "file": f"{t}/{tags[tag][0]}.jsonl.gz", **res, "bytes_scanned": billed, "cost_usd": round(billed / 1e12 * usd, 4),
                                      "query_job": j.job_id[:12], "pulled_at": K.now(), "notes": f"ranges {b['ranges']}; snapshot dates {b['snapshot_dates']}; names fixed to {b['names_file']}"})
            except BaseException:
                for w in writers.values():
                    w.abort()
                raise
            (out_root2() / t / "top_names.json").write_text(json.dumps([{"rank": i + 1, "name": x} for i, x in enumerate(names)]))
            job.update_state(f"tables/{t}", {"done": True, "rows": n, "snapshot_dates": b["snapshot_dates"], "ranges": b["ranges"], "finished": K.now()})
            job.log(f"{t}: {n:,} rows; free {K.free_gb():.1f} GB")
            pulled.append(t)
        except bq.NeedApproval as e:
            failed[t] = str(e)
            job.log(f"{t}: {e}")
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001
            failed[t] = K.scrub_error(f"{type(e).__name__}: {str(e)[:300]}")
            job.log(f"{t}: FAILED {failed[t]}")
    state = "failed" if failed else ("done" if pulled else "skipped")
    K.set_status(job_name, {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed})
    return {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed}


def run_d2(sess: Optional[bq.Session] = None, free_gb: Optional[float] = None) -> Dict[str, Any]:
    return run_history("backfill_D2", "d2", sess, free_gb)


def run_dext(sess: Optional[bq.Session] = None, free_gb: Optional[float] = None) -> Dict[str, Any]:
    return run_history("backfill_Dext", "dext", sess, free_gb)
