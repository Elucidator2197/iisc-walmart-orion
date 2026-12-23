#!/usr/bin/env python3
"""Prompt 5g, step 2 - backfill the extra Orion tables for the example PCs that have none (pull name backfill_extra).

Same method as Prompt 5e: one query per table for all PCs, rows stream into gzip files (sha256 of the plain data kept,
decompressed and compared at the end of the table), split by ISO week of load_date, every file in
data/incoming/PULL_MANIFEST.csv under pull "backfill_extra". Layout data/incoming/backfill_extra/orion_week_<wk>/<table>.jsonl.gz.
Same tables and filters as the October pull (scripts/pull_option_a.py), but only the columns the input-group builders
read (scripts/build_features.py, src/orion_ew/data/store.py extra_metrics_v5), plus computer_name and load_date.
  * 11 extra tables: the PCs and day runs of data/incoming/pc_lists/backfill_extra/missing_runs.csv
  * device table, column last_logged_in_user only: every example PC, 27 Jul - 21 Oct
Budget of this prompt: 4,500 GB ($30) in total; the cheapest tables run first and system events last.

  python3 scripts/pull/backfill_extra.py plan             # dry-run every query, print bytes / cost / budget check
  python3 scripts/pull/backfill_extra.py run [--tables a,b]
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402
import bq as B  # noqa: E402

import pandas as pd  # noqa: E402

import pull_option_a as PA  # noqa: E402  (constants only: HOST, LOG_FILTER)

PULL = "backfill_extra"
LISTS = K.INCOMING / "pc_lists" / "backfill_extra"
HOST, LOG_FILTER = PA.HOST, PA.LOG_FILTER
CAP_BYTES, CAP_USD = 4500e9, 30.0
USERS_FROM, USERS_TO = "2026-07-27", "2026-10-21"
BASE = "computer_name, load_date"
COLS = {   # only what the builders read (see the docstring); filters are the October pull's
    "wireless_network_daily_detail": "ssid, signal_strength",
    "dhcp_interface_daily_detail": "interface_alias, ip_address, dhcp_server",
    "battery_daily_detail": "current_full_charge_capacity_mwh, designed_capacity_mwh, battery_cycle_count",
    "device_driver_errors_daily_detail": "driver_id",
    "top_process_metric_daily_detail": "metric_category, metric",
    "hygiene_checks_daily_summary": "status, additional_data",
    "network_adapter_daily_detail": "adapter_name, adapter_type, adapter_speed, mac_address",
    "device_performance_category_daily_detail": "performance_key, health_status",
    "application_performance_daily_summary": "application_name, metric_name, metric_value",
    "event_details_daily_log": "event_category, start_time_utc",
    "system_events_daily_log": "time_created, level, source, event_id, message",
}
USERS = "device_daily_detail"                  # last_logged_in_user only
ORDER = ["wireless_network_daily_detail", "battery_daily_detail", USERS, "device_driver_errors_daily_detail",
         "dhcp_interface_daily_detail", "top_process_metric_daily_detail", "hygiene_checks_daily_summary",
         "network_adapter_daily_detail", "device_performance_category_daily_detail",
         "application_performance_daily_summary", "event_details_daily_log", "system_events_daily_log"]   # by scan size
NOTE = {t: "columns: " + (BASE + ", " + c).replace(", ", " ") for t, c in COLS.items()}
NOTE[USERS] = "columns: computer_name load_date last_logged_in_user only (all example PCs, 27 Jul-21 Oct)"


def sql_for(table):
    src = f"`{B.SOURCE_DATASET}.{table}`"
    if table == USERS:
        return (f"SELECT {BASE}, last_logged_in_user FROM {src} WHERE load_date BETWEEN @u_from AND @u_to AND "
                f"{HOST} IN UNNEST(@u_hosts)")
    pcs = ("WITH pcs AS (SELECT h AS pc_host, @m_from[OFFSET(i)] AS d0, @m_to[OFFSET(i)] AS d1 "
           "FROM UNNEST(@m_hosts) AS h WITH OFFSET i) ")
    flt = f" WHERE {LOG_FILTER}" if table == "system_events_daily_log" else ""
    return (f"{pcs}SELECT {BASE}, {COLS[table]} FROM {src} JOIN pcs ON {HOST} = pcs.pc_host AND "
            f"load_date BETWEEN pcs.d0 AND pcs.d1{flt}")


def inputs():
    runs = pd.read_csv(LISTS / "missing_runs.csv", dtype=str)
    users = pd.read_csv(LISTS / "example_pcs.csv", dtype=str)
    p = B.scalars(u_from=USERS_FROM, u_to=USERS_TO)
    p += B.param_arrays(m_hosts=runs["host"], m_from=runs["from_day"], m_to=runs["to_day"],
                        u_hosts=sorted(users["host"].dropna().unique()))
    return runs, users, p


def bf_billed():
    """Bytes billed by this prompt's queries (finished) and the dry-run bytes of the ones still running."""
    jobs = K.load_state().get("jobs", {})
    done = sum(float(j.get("billed_bytes_recorded", 0) or 0) for n, j in jobs.items() if n.startswith("bf:"))
    running = sum(float(j.get("dry_run_bytes", 0)) for n, j in jobs.items()
                  if n.startswith("bf:") and j.get("job_id") and not j.get("billed_bytes_recorded"))
    return done, running


def check_cap(name, nbytes):
    """This prompt's own cap (4,500 GB / $30 in total). Inside it the query is approved by the standing approval and
    recorded in approvals.json; over it the run stops and the user is asked."""
    done, running = bf_billed()
    total = done + running + nbytes
    if total > CAP_BYTES or total / 1e12 * K.USD_PER_TB > CAP_USD:
        raise B.NeedApproval(f"NEEDS APPROVAL: {name} ({nbytes / 1e9:,.0f} GB) would take Prompt 5g to {total / 1e9:,.0f} GB "
                             f"(${total / 1e12 * K.USD_PER_TB:.2f}); the standing approval is 4,500 GB / $30")
    p = K.RUN / "approvals.json"
    a = json.loads(p.read_text()) if p.exists() else {}
    a[name] = {"approved_by": "user (Prompt 5g standing approval: total under 4,500 GB / $30)", "when": K.now(),
               "dry_run": f"{nbytes / 1e9:,.1f} GB; prompt total after this query {total / 1e9:,.0f} GB"}
    p.write_text(json.dumps(a, indent=1))


def plan(tables):
    runs, users, p = inputs()
    cl = B.client()
    K.log(f"[plan] missing runs {len(runs):,} on {runs['host'].nunique():,} PCs; user column for {users['host'].nunique():,} PCs; "
          f"free disk {K.free_gb():.1f} GB")
    rows, total = [], 0
    for t in tables:
        b = B.dry(cl, sql_for(t), p, f"bf:{t}", "data")
        rows.append({"table": t, "scan_gb": round(b / 1e9, 1), "cost_usd": round(b / 1e12 * K.USD_PER_TB, 2)})
        total += b
    df = pd.DataFrame(rows)
    df["cumulative_gb"] = df["scan_gb"].cumsum().round(1)
    print(df.to_string(index=False))
    K.log(f"[plan] total {total / 1e9:,.0f} GB (${total / 1e12 * K.USD_PER_TB:.2f}); cap 4,500 GB / $30: "
          f"{'INSIDE' if total <= CAP_BYTES and total / 1e12 * K.USD_PER_TB <= CAP_USD else 'OVER - ask the user'}")
    df.to_csv(K.RUN / "backfill_plan.csv", index=False)
    return df


def iso_week(row):
    y, w, _ = date.fromisoformat(str(row["load_date"])[:10]).isocalendar()
    return f"{y}-W{w:02d}"


class Router:
    """Rows of one table -> one GzWriter per ISO week of load_date."""

    def __init__(self, table):
        self.table, self.w, self.n = table, {}, 0
        self.pcs, self.pc_days = set(), set()
        for p in (K.INCOMING / PULL).glob(f"orion_week_*/{table}.jsonl.gz.partial"):
            p.unlink()

    def add(self, row):
        wk = iso_week(row)
        w = self.w.get(wk)
        if w is None:
            w = self.w[wk] = K.GzWriter(K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.jsonl.gz")
        pc = str(row.get("computer_name") or "").split(".")[0].lower()
        day = str(row["load_date"])[:10]
        w.write(json.dumps(row, default=str) + "\n", pc=pc, days=(day,))
        self.pcs.add(pc)
        self.pc_days.add((pc, day))
        self.n += 1

    def abort(self):
        for w in self.w.values():
            w.abort()

    def close(self, billed, job_id):
        res = {}
        for wk, w in sorted(self.w.items()):
            r = w.close()
            (K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.done").write_text(f"{r['rows']} rows\n")
            share = r["rows"] / self.n if self.n else 0
            K.manifest_add({"source": "orion", "table": self.table, "pull": PULL, "group": "BF", "week": wk,
                            "file": f"{PULL}/orion_week_{wk}/{self.table}.jsonl.gz", **r,
                            "bytes_scanned": int(billed * share), "cost_usd": round(billed * share / 1e12 * K.USD_PER_TB, 4),
                            "query_job": job_id[:12], "pulled_at": K.now(),
                            "notes": NOTE[self.table] + "; scan cost split by row share (one query serves all weeks)"})
            res[wk] = r["rows"]
        return res


def run_table(t, job):
    K.log(f"[bf:{t}] reading result")
    rt = Router(t)
    try:
        for batch in B.arrow_batches(job):
            for row in batch:
                rt.add(row)
            K.check_disk()
        billed = job.total_bytes_billed or 0
        res = rt.close(billed, job.job_id)
    except BaseException:
        rt.abort()
        raise
    (K.INCOMING / PULL).mkdir(parents=True, exist_ok=True)
    (K.INCOMING / PULL / f"{t}.done").write_text(f"{rt.n} rows, {billed / 1e9:.1f} GB billed, weeks "
                                                 f"{', '.join(f'{k}: {v}' for k, v in res.items())}\n")
    K.update_state(f"bf_tables/{t}", {"done": True, "rows": rt.n, "pcs": len(rt.pcs), "pc_days": len(rt.pc_days),
                                     "calendar_days": len({d for _, d in rt.pc_days}), "billed_bytes": billed,
                                     "finished": K.now(), "weeks": res})
    K.log(f"[bf:{t}] done: {rt.n:,} rows, {len(rt.pcs):,} PCs, {len(rt.pc_days):,} PC-days; billed {billed / 1e9:,.1f} GB; "
          f"free {K.free_gb():.1f} GB")


def run(tables):
    runs, users, p = inputs()
    K.update_state("bf_lists", {"missing_runs": len(runs), "pcs": int(runs["host"].nunique()), "example_pcs": int(users["host"].nunique())})
    cl = B.client()
    state = K.load_state().get("bf_tables", {})
    todo = [t for t in tables if not state.get(t, {}).get("done")]
    K.log(f"[bf] {len(todo)} tables to do: {', '.join(todo)}")
    jobs, stopped = {}, []

    def launch(t):
        nb = B.dry(cl, sql_for(t), p, f"bf:{t}", "data")
        check_cap(f"bf:{t}", nb)
        K.check_disk(extra_gb=3.0)              # the whole backfill is about 2-3 GB gz
        jobs[t] = (nb, B.start(cl, sql_for(t), p, f"bf:{t}", nb))

    for i, t in enumerate(todo):
        try:
            if t not in jobs:
                launch(t)
            if i + 1 < len(todo) and todo[i + 1] not in jobs:     # start the next scan while this result is read
                try:
                    launch(todo[i + 1])
                except B.NeedApproval as e:
                    K.log(f"  {e}")
            nb, job = jobs[t]
            B.finish(job, f"bf:{t}", nb)
            run_table(t, job)
        except B.NeedApproval as e:
            K.log(f"[bf:{t}] {e}")
            stopped.append(t)
            K.update_state(f"bf_blocked/{t}", str(e))
            break                                                # everything after it is dearer: stop and ask
        except SystemExit as e:
            K.log(f"[bf:{t}] STOPPED: {e}")
            raise
        except Exception as e:      # noqa: BLE001
            K.log(f"[bf:{t}] FAILED: {type(e).__name__}: {str(e)[:300]}")
            K.update_state(f"bf_failed/{t}", f"{type(e).__name__}: {str(e)[:300]}")
    done, running = bf_billed()
    K.log(f"[bf] finished; stopped for approval: {stopped or 'none'}; Prompt 5g billed {done / 1e9:,.0f} GB "
          f"(${done / 1e12 * K.USD_PER_TB:.2f}); free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["plan", "run"])
    ap.add_argument("--tables", default="")
    a = ap.parse_args()
    tables = [t for t in (a.tables.split(",") if a.tables else ORDER) if t]
    bad = [t for t in tables if t not in COLS and t != USERS]
    if bad:
        raise SystemExit(f"unknown tables: {bad}")
    {"plan": plan, "run": run}[a.step](tables)


if __name__ == "__main__":
    main()
