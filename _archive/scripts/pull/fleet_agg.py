#!/usr/bin/env python3
"""Prompt 10b - device drivers, installed apps and system events for every fleet_uniform PC, aggregated in BigQuery to
daily counts per PC, 27 Jul - 21 Oct. Into data/incoming/fleet_agg/ only; run folder runs/2026-10-23_pull/ (own state,
log, query log and approvals files, so the 1,209 GB of the fleet pull are not counted against this prompt's 4,600 GB).

  plan    dry-run each query, estimate each output's size and the disk left
  run     pull (resumes; job ids saved so a rerun re-attaches for free)
  check   3 sample weeks, store PCs: aggregated counts vs counts recomputed from the rows already in data/raw
"""

import argparse
import glob
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-23_pull"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_fleet_agg.json", K.RUN / "pull_fleet_agg.log", K.RUN / "query_log_fleet_agg.csv"
K.BUDGET_TOTAL_BYTES = 4.6e12        # standing approval: total under 4,600 GB ($29)
K.BUDGET_PER_QUERY_BYTES = 4.6e12
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_fleet_agg.json"

import pandas as pd  # noqa: E402

import pull_option_a as PA  # noqa: E402  (constants only)

START, END = "2026-07-27", "2026-10-21"
PULL = "fleet_agg"
HOST = PA.HOST
SRC = B.SOURCE_DATASET
FLEET = K.INCOMING / "pc_lists" / "fleet_uniform" / "fleet_pcs.csv.gz"
# system events: the October filter, narrowed to the groups present in every week (checked on the option_a rows, W31-W41)
LOG_GROUPS = ("((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning')) "
              "OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'))")
GZ_B_PER_ROW = 25.0                  # compressed bytes per output row, host-sorted, with margin (core tables: 18-40 B at 7+ columns)
SYS_ROWS_PER_PC = 50.0               # measured on option_a store PCs (12,704 PCs: 632,811 aggregated rows); fleet is lower


def sql_drivers():
    return f"""
WITH r AS (SELECT {HOST} AS host, load_date AS day, driver_name AS name, driver_version AS ver
           FROM `{SRC}.device_drivers_daily_detail`
           WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL AND driver_name IS NOT NULL),
n AS (SELECT host, day, COUNT(DISTINCT name) AS n_drivers FROM r GROUP BY host, day),
hf AS (SELECT host, MIN(day) AS d0 FROM n GROUP BY host),
nf AS (SELECT host, name, MIN(day) AS nd FROM r GROUP BY host, name),
vf AS (SELECT host, name, ver, MIN(day) AS vd FROM r GROUP BY host, name, ver),
ev AS (SELECT vf.host, vf.vd AS day,
              COUNT(DISTINCT IF(vf.vd = nf.nd AND vf.vd > hf.d0, vf.name, NULL)) AS drv_new,
              COUNT(DISTINCT IF(vf.vd > nf.nd, vf.name, NULL)) AS drv_changed
       FROM vf JOIN nf ON vf.host = nf.host AND vf.name = nf.name JOIN hf ON vf.host = hf.host GROUP BY vf.host, vf.vd),
os AS (SELECT {HOST} AS host, load_date AS day, MAX(operating_system_build_number) AS os_build
       FROM `{SRC}.device_daily_detail` WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL GROUP BY host, day)
SELECT n.host, n.day, n.n_drivers, IFNULL(ev.drv_new, 0) AS drv_new, IFNULL(ev.drv_changed, 0) AS drv_changed, os.os_build
FROM n LEFT JOIN ev ON n.host = ev.host AND n.day = ev.day LEFT JOIN os ON n.host = os.host AND n.day = os.day
ORDER BY n.host, n.day"""


def sql_apps():
    return f"""
WITH r AS (SELECT {HOST} AS host, load_date AS day, application_name AS app, application_version AS ver
           FROM `{SRC}.installed_application_daily_detail`
           WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL AND application_name IS NOT NULL),
n AS (SELECT host, day, COUNT(DISTINCT app) AS n_apps FROM r GROUP BY host, day),
hf AS (SELECT host, MIN(day) AS d0, MAX(day) AS d1 FROM n GROUP BY host),
af AS (SELECT host, app, MIN(day) AS a0, MAX(day) AS a1 FROM r GROUP BY host, app),
vf AS (SELECT host, app, ver, MIN(day) AS v0 FROM r GROUP BY host, app, ver),
e1 AS (SELECT af.host, af.a0 AS day, COUNT(*) AS app_new FROM af JOIN hf ON af.host = hf.host WHERE af.a0 > hf.d0 GROUP BY af.host, af.a0),
e2 AS (SELECT af.host, af.a1 AS day, COUNT(*) AS app_removed FROM af JOIN hf ON af.host = hf.host WHERE af.a1 < hf.d1 GROUP BY af.host, af.a1),
e3 AS (SELECT vf.host, vf.v0 AS day, COUNT(DISTINCT vf.app) AS app_changed
       FROM vf JOIN af ON vf.host = af.host AND vf.app = af.app WHERE vf.v0 > af.a0 GROUP BY vf.host, vf.v0)
SELECT n.host, n.day, n.n_apps, IFNULL(e1.app_new, 0) AS app_new, IFNULL(e2.app_removed, 0) AS app_removed,
       IFNULL(e3.app_changed, 0) AS app_changed
FROM n LEFT JOIN e1 ON n.host = e1.host AND n.day = e1.day LEFT JOIN e2 ON n.host = e2.host AND n.day = e2.day
LEFT JOIN e3 ON n.host = e3.host AND n.day = e3.day
ORDER BY n.host, n.day"""


def sql_sys():
    return f"""
SELECT {HOST} AS host, load_date AS day, log_name, level, event_id, COUNT(*) AS n
FROM `{SRC}.system_events_daily_log`
WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL AND {PA.LOG_FILTER} AND {LOG_GROUPS}
GROUP BY host, day, log_name, level, event_id
ORDER BY host, day, log_name, level, event_id"""


TABLES = {"device_drivers_daily_detail": sql_drivers, "installed_application_daily_detail": sql_apps,
          "system_events_daily_log": sql_sys}
ORDER = ["device_drivers_daily_detail", "system_events_daily_log", "installed_application_daily_detail"]   # cheapest first, by 22 Oct dry runs


def sp():
    return B.scalars(start=START, end=END)


def fleet_hosts():
    return set(pd.read_csv(FLEET, dtype=str, usecols=["host"])["host"])


def fleet_pc_days():
    df = pd.read_csv(FLEET, usecols=["dd_days", "pf_days"])
    return float(df.max(axis=1).sum()), len(df)


def est_out_gb(t):
    pcd, npc = fleet_pc_days()
    rows = SYS_ROWS_PER_PC * npc if t == "system_events_daily_log" else pcd
    return rows, rows * GZ_B_PER_ROW / 1e9


def plan():
    cl = B.client()
    out, tot = [], 0.0
    for t in ORDER:
        nb = B.dry(cl, TABLES[t](), sp(), f"agg:{t}", "data")
        rows, gb = est_out_gb(t)
        out.append({"table": t, "scan_gb": round(nb / 1e9, 1), "cost_usd": round(nb / 1e12 * K.USD_PER_TB, 2),
                    "est_output_rows": int(rows), "est_output_gb": round(gb, 2)})
        tot += nb
    df = pd.DataFrame(out)
    print(df.to_string(index=False))
    free = K.free_gb()
    K.log(f"[plan] total scan {tot / 1e9:,.0f} GB (${tot / 1e12 * K.USD_PER_TB:.2f}) vs 4,600 GB; est. output {df.est_output_gb.sum():.2f} GB; "
          f"free {free:.1f} GB -> {free - df.est_output_gb.sum():.1f} GB after all three (floor {K.MIN_FREE_GB:.0f})")
    df.to_csv(K.RUN / "plan_fleet_agg.csv", index=False)


def week_of(day):
    y, w, _ = date.fromisoformat(str(day)[:10]).isocalendar()
    return f"{y}-W{w:02d}"


class Router:
    def __init__(self, table, hosts):
        self.table, self.hosts, self.w, self.n, self.dropped = table, hosts, {}, 0, 0
        self.pcs, self.days = set(), set()
        for p in (K.INCOMING / PULL).glob(f"orion_week_*/{table}.jsonl.gz.partial"):
            p.unlink()

    def add(self, row):
        if row["host"] not in self.hosts:
            self.dropped += 1
            return
        wk = week_of(row["day"])
        w = self.w.get(wk)
        if w is None:
            w = self.w[wk] = K.GzWriter(K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.jsonl.gz")
        w.write(json.dumps(row, default=str, separators=(",", ":")) + "\n", pc=row["host"], days=(row["day"],))
        self.pcs.add(row["host"])
        self.days.add(str(row["day"])[:10])
        self.n += 1

    def abort(self):
        for w in self.w.values():
            w.abort()

    def close(self, billed, job_id):
        for wk, w in sorted(self.w.items()):
            r = w.close()
            (K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.done").write_text(f"{r['rows']} rows\n")
            share = r["rows"] / self.n if self.n else 0
            K.manifest_add({"source": "orion", "table": self.table, "pull": PULL, "group": "all", "week": wk,
                            "file": f"{PULL}/orion_week_{wk}/{self.table}.jsonl.gz", **r, "bytes_scanned": int(billed * share),
                            "cost_usd": round(billed * share / 1e12 * K.USD_PER_TB, 4), "query_job": job_id[:12],
                            "pulled_at": K.now(), "notes": "daily counts per PC aggregated in BigQuery (fleet_uniform PCs); "
                                                           "scan cost split by row share"})


def run():
    cl = B.client()
    hosts = fleet_hosts()
    K.log(f"[run] fleet {len(hosts):,} PCs; free {K.free_gb():.1f} GB; billed so far {K.billed_total() / 1e9:,.0f} GB")
    for t in ORDER:
        if K.load_state().get("tables", {}).get(t, {}).get("done"):
            continue
        try:
            rows, gb = est_out_gb(t)
            if K.free_gb() - gb < K.MIN_FREE_GB:
                K.log(f"[{t}] CUT: estimated output {gb:.2f} GB would leave {K.free_gb() - gb:.1f} GB free (< {K.MIN_FREE_GB:.0f})")
                K.update_state(f"cut/{t}", "disk")
                continue
            sql = TABLES[t]()
            nb = B.dry(cl, sql, sp(), f"agg:{t}", "data")
            ap = json.loads(B.APPROVALS.read_text()) if B.APPROVALS.exists() else {}
            ap[f"agg:{t}"] = {"approved_by": "user (Prompt 10b standing approval: total under 4,600 GB / $29)", "when": K.now(),
                              "dry_run": f"{nb / 1e9:,.1f} GB; running total after this query "
                                         f"{(K.billed_total() + nb) / 1e9:,.0f} GB"}
            B.APPROVALS.write_text(json.dumps(ap, indent=1))
            job = B.start(cl, sql, sp(), f"agg:{t}", nb)
            K.log(f"[{t}] query started/attached; waiting")
            B.finish(job, f"agg:{t}", nb)
            rt = Router(t, hosts)
            K.log(f"[{t}] reading result")
            try:
                for batch in B.arrow_batches(job):
                    for row in batch:
                        rt.add(row)
                    K.check_disk()
                billed = job.total_bytes_billed or 0
                rt.close(billed, job.job_id)
            except BaseException:
                rt.abort()
                raise
            (K.INCOMING / PULL / f"{t}.done").write_text(f"{rt.n} rows, {len(rt.pcs)} PCs, {billed / 1e9:.1f} GB billed\n")
            K.update_state(f"tables/{t}", {"done": True, "rows": rt.n, "pcs": len(rt.pcs), "days": len(rt.days),
                                            "dropped_not_in_fleet": rt.dropped, "billed_bytes": billed, "finished": K.now()})
            K.log(f"[{t}] done: {rt.n:,} rows, {len(rt.pcs):,} PCs, {len(rt.days)} days ({rt.dropped:,} rows of PCs outside the list "
                  f"dropped); billed {billed / 1e9:,.1f} GB; free {K.free_gb():.1f} GB; {PULL} {K.folder_gb(K.INCOMING / PULL):.2f} GB")
        except B.NeedApproval as e:
            K.log(f"[{t}] {e}")
            K.update_state(f"blocked/{t}", str(e))
        except SystemExit as e:
            K.log(f"[{t}] STOPPED: {e}")
            raise
        except Exception as e:      # noqa: BLE001  one failing table must not stop the others
            K.log(f"[{t}] FAILED: {type(e).__name__}: {str(e)[:400]}")
            K.update_state(f"failed/{t}", f"{type(e).__name__}: {str(e)[:400]}")
    K.log(f"[run] finished; billed {K.billed_total() / 1e9:,.0f} GB (${K.billed_total() / 1e12 * K.USD_PER_TB:.2f}); free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["plan", "run"])
    a = ap.parse_args()
    {"plan": plan, "run": run}[a.step]()


if __name__ == "__main__":
    main()
