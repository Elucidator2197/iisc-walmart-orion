#!/usr/bin/env python3
"""Items 2-6 - the Orion pull, into data/incoming/ only.

One query per table covers every PC group at once (the views are unpartitioned: a query scans the table's full column
history whatever the PCs or days, so one scan per table is the cheapest way). Same tables, columns and filters as the
October pull (scripts/pull_option_a.py TABLES / LOG_FILTER / HOST, message text included for system events). Groups:
  A  store PCs, 8-21 Oct                       -> data/incoming/oct_extend/orion_week_<wk>/<table>.jsonl.gz
  B  new PCs (item 3), 30 d before first ticket -> data/incoming/new_pcs/...
  C  text-named PCs (item 6), their windows     -> data/incoming/text_pcs/...
Rows stream into gzip files with the sha256 of the plain stream; at the end of the table each file is decompressed and its
hash compared with the plain stream's (the Prompt-3 check without a plain copy on disk), then renamed. Each finished
table writes <pull>/<table>.done and its PULL_MANIFEST.csv rows.

  python3 scripts/pull/orion_pull.py plan                 # dry-run every query, print bytes / cost / disk estimate
  python3 scripts/pull/orion_pull.py run [--tables a,b]   # run (resumes; skips finished tables)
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

import pull_option_a as PA  # noqa: E402  (module-level constants only; its main() is not run)

END, A_FROM = "2026-10-21", "2026-10-08"
LISTS = K.INCOMING / "pc_lists"
PULL = {"A": "oct_extend", "B": "new_pcs", "C": "text_pcs"}
HOST = PA.HOST
LOG_FILTER = PA.LOG_FILTER
TABLES = PA.TABLES
CORE = list(PA.CORE)
# priority order of the request: 2/3 core, 4 extra health tables (cheap first), 5 event logs
EXTRA = ["device_driver_errors_daily_detail", "battery_daily_detail", "wireless_network_daily_detail",
         "dhcp_interface_daily_detail", "hygiene_checks_daily_summary", "network_adapter_daily_detail",
         "top_process_metric_daily_detail", "application_performance_daily_summary",
         "device_performance_category_daily_detail", "device_drivers_daily_detail"]
# installed_application_daily_detail (1,768 GB, $11.05) was NOT approved: dropped from this pull
LOGS = ["event_details_daily_log", "system_events_daily_log"]
ORDER = CORE + EXTRA + LOGS
ITEM = {**{t: "2/3 core" for t in CORE}, **{t: "4/3 extra" for t in EXTRA}, **{t: "5 event log" for t in LOGS},
        "installed_application_daily_detail": "4 extra (run on its own, Prompt 5f)"}
# compressed bytes per PC-day measured on the October pull (data/MANIFEST.csv, option_a), for the disk plan
GZ_PER_PC_DAY = {"application_crash_daily_log": 10.4, "application_performance_daily_summary": 445, "battery_daily_detail": 14.2,
                 "device_daily_detail": 40.4, "device_driver_errors_daily_detail": 9.3, "device_drivers_daily_detail": 116,
                 "device_performance_category_daily_detail": 86.6, "device_performance_daily_summary": 15.2,
                 "device_performance_event_daily_summary": 17.6, "dhcp_interface_daily_detail": 11.1,
                 "event_details_daily_log": 1435, "hygiene_checks_daily_summary": 20.6,
                 "installed_application_daily_detail": 661, "network_adapter_daily_detail": 34.2,
                 "system_events_daily_log": 1760, "top_process_metric_daily_detail": 53.8,
                 "wireless_network_daily_detail": 6.4}


def lists():
    """(A, B, C) frames. Before pc_groups.py has run, A comes from the store registry and B / C are empty (plan only)."""
    empty = pd.DataFrame(columns=["host", "start_day", "end_day"])
    if (LISTS / "store_pcs.csv").exists():
        a = pd.read_csv(LISTS / "store_pcs.csv", dtype=str)
    else:
        a = pd.DataFrame({"host": sorted(pd.read_parquet(PA.C.DAILY / "pcs.parquet", columns=["host"])["host"].unique())})
    b = pd.read_csv(LISTS / "new_pcs.csv", dtype=str) if (LISTS / "new_pcs.csv").exists() else empty
    c = pd.read_csv(LISTS / "text_pcs.csv", dtype=str) if (LISTS / "text_pcs.csv").exists() and not \
        K.load_state().get("skip_item6") else empty
    return a, b[~b["host"].isin(set(a["host"]))], c[~c["host"].isin(set(a["host"]) | set(b["host"]))]


def freeze_lists(a, b, c):
    """A saved query job carries the PC lists it started with; changing them afterwards would mix two lists."""
    import hashlib
    h = hashlib.sha256(json.dumps([sorted(a["host"]), sorted(zip(b["host"], b["start_day"])),
                                   sorted(zip(c["host"], c["start_day"], c["end_day"]))]).encode()).hexdigest()[:16]
    old = K.load_state().get("lists_hash")
    if old and old != h:
        raise SystemExit("PC lists changed after table queries started; delete state['jobs'] only if you accept paying "
                         "for those scans again")
    K.update_state("lists_hash", h)


def params(a, b, c):
    p = B.scalars(a_from=A_FROM, end=END)
    p += B.param_arrays(a_hosts=a["host"], b_hosts=b["host"], b_from=b["start_day"], c_hosts=c["host"],
                        c_from=c["start_day"], c_to=c["end_day"])
    return p


PCS = ("WITH pcs AS (SELECT h AS pc_host, 'A' AS pc_grp, @a_from AS d0, @end AS d1 FROM UNNEST(@a_hosts) AS h "
       "UNION ALL SELECT h, 'B', @b_from[OFFSET(i)], @end FROM UNNEST(@b_hosts) AS h WITH OFFSET i "
       "UNION ALL SELECT h, 'C', @c_from[OFFSET(i)], @c_to[OFFSET(i)] FROM UNNEST(@c_hosts) AS h WITH OFFSET i) ")


def sql_for(table):
    cols, extra, mode = TABLES[table]
    if table == "system_events_daily_log":
        cols += ", message"                      # the October pull ran with --message
    src = f"`{B.SOURCE_DATASET}.{table}`"
    join = f"FROM {src} JOIN pcs ON {HOST} = pcs.pc_host AND load_date BETWEEN pcs.d0 AND pcs.d1"
    flt = f" WHERE {extra}" if extra else ""
    if mode == "versions":
        wk = "FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)))"
        return (f"{PCS}SELECT pcs.pc_grp AS grp, {HOST} AS host, {cols}, {wk} AS week, MIN(load_date) AS first_seen, "
                f"MAX(load_date) AS last_seen, COUNT(DISTINCT load_date) AS days_seen {join}{flt} "
                f"GROUP BY pcs.pc_grp, host, {cols}, week")
    return f"{PCS}SELECT pcs.pc_grp AS grp, {cols} {join}{flt}"


def iso_week(row):
    if row.get("week"):
        return row["week"]
    y, w, _ = date.fromisoformat(str(row.get("load_date"))[:10]).isocalendar()
    return f"{y}-W{w:02d}"


def days_of(row):
    return (row.get("load_date"), row.get("first_seen"), row.get("last_seen"))


def pc_of(row):
    return row.get("host") or str(row.get("computer_name") or "").split(".")[0].lower()


def plan(tables):
    a, b, c = lists()
    p = params(a, b, c)
    cl = B.client()
    pcd = {"A": len(a) * 14, "B": int(((pd.Timestamp(END) - pd.to_datetime(b["start_day"])).dt.days + 1).sum()) if len(b) else 0,
           "C": int(((pd.to_datetime(c["end_day"]) - pd.to_datetime(c["start_day"])).dt.days + 1).sum()) if len(c) else 0}
    K.log(f"[plan] PCs: A {len(a):,} (14 d), B {len(b):,}, C {len(c):,}; PC-days A {pcd['A']:,}, B {pcd['B']:,}, C {pcd['C']:,}"
          f"; free disk {K.free_gb():.1f} GB")
    rows, tot_scan, tot_gz = [], 0, 0
    for t in tables:
        b_ = B.dry(cl, sql_for(t), p, f"table:{t}", "data")
        gz = GZ_PER_PC_DAY[t] * sum(pcd.values()) / 1e9
        std = b_ <= K.BUDGET_PER_QUERY_BYTES
        rows.append({"item": ITEM[t], "table": t, "scan_gb": round(b_ / 1e9, 1), "cost_usd": round(b_ / 1e12 * K.USD_PER_TB, 2),
                     "est_gz_gb": round(gz, 2), "under_200gb": std})
        tot_scan += b_
        tot_gz += gz
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    K.log(f"[plan] total scan {tot_scan / 1e9:,.0f} GB (${tot_scan / 1e12 * K.USD_PER_TB:.2f}), est. compressed {tot_gz:.1f} GB; "
          f"under 200 GB each: {int(df['under_200gb'].sum())} of {len(df)}; sum of the under-200 tables "
          f"{df.loc[df['under_200gb'], 'scan_gb'].sum():,.0f} GB")
    K.RUN.mkdir(parents=True, exist_ok=True)
    df.to_csv(K.RUN / "plan.csv", index=False)


class Router:
    """Rows of one table -> one GzWriter per (group, week)."""

    def __init__(self, table):
        self.table, self.w, self.n = table, {}, 0
        self.pcs, self.days = {}, {}
        for p in K.INCOMING.glob(f"*/orion_week_*/{table}.jsonl.gz.partial"):    # leftovers of an interrupted run
            p.unlink()

    def add(self, row):
        grp = row.pop("grp")
        wk = iso_week(row)
        key = (PULL[grp], wk)
        w = self.w.get(key)
        if w is None:
            w = self.w[key] = K.GzWriter(K.INCOMING / PULL[grp] / f"orion_week_{wk}" / f"{self.table}.jsonl.gz")
        w.write(json.dumps(row, default=str) + "\n", pc=pc_of(row), days=days_of(row))
        self.pcs.setdefault(PULL[grp], set()).add(pc_of(row))
        d = row.get("load_date")
        if d:
            self.days.setdefault(PULL[grp], set()).add(str(d)[:10])
        self.n += 1

    def abort(self):
        for w in self.w.values():
            w.abort()

    def close(self, billed, job_id):
        res = {}
        for (pull, wk), w in sorted(self.w.items()):
            r = w.close()
            rel = f"{pull}/orion_week_{wk}/{self.table}.jsonl.gz"
            (K.INCOMING / pull / f"orion_week_{wk}" / f"{self.table}.done").write_text(f"{r['rows']} rows\n")
            share = r["rows"] / self.n if self.n else 0
            K.manifest_add({"source": "orion", "table": self.table, "pull": pull, "group": {v: k for k, v in PULL.items()}[pull],
                            "week": wk, "file": rel, **r, "bytes_scanned": int(billed * share),
                            "cost_usd": round(billed * share / 1e12 * K.USD_PER_TB, 4), "query_job": job_id[:12],
                            "pulled_at": K.now(), "notes": "scan cost split by row share (one query serves all groups)"})
            res.setdefault(pull, {})[wk] = r["rows"]
        return res


def run_table(cl, t, p, nbytes, job):
    K.log(f"[{t}] reading result")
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
    for pull, weeks in res.items():
        (K.INCOMING / pull).mkdir(parents=True, exist_ok=True)
        n = sum(weeks.values())
        (K.INCOMING / pull / f"{t}.done").write_text(f"{n} rows, {billed / 1e9:.1f} GB billed (shared by all groups), "
                                                     f"weeks {', '.join(f'{k}: {v}' for k, v in weeks.items())}\n")
    K.update_state(f"tables/{t}", {"done": True, "rows": rt.n, "billed_bytes": billed, "finished": K.now(),
                                    "by_pull": {k: sum(v.values()) for k, v in res.items()},
                                    "pcs_by_pull": {k: len(v) for k, v in rt.pcs.items()},
                                    "days_by_pull": {k: len(v) for k, v in rt.days.items()}})
    K.log(f"[{t}] done: {rt.n:,} rows -> " + ", ".join(f"{k} {sum(v.values()):,}" for k, v in res.items()) +
          f"; billed {billed / 1e9:,.1f} GB; free {K.free_gb():.1f} GB; incoming {K.folder_gb():.2f} GB")


def run(tables):
    a, b, c = lists()
    freeze_lists(a, b, c)
    p = params(a, b, c)
    cl = B.client()
    state = K.load_state().get("tables", {})
    todo = [t for t in tables if not state.get(t, {}).get("done")]
    K.log(f"[run] {len(todo)} tables to do: {', '.join(todo)}; groups A {len(a):,} B {len(b):,} C {len(c):,}")
    blocked = []
    jobs = {}
    for i, t in enumerate(todo):
        try:
            if t not in jobs:
                nb = B.dry(cl, sql_for(t), p, f"table:{t}", "data")
                jobs[t] = (nb, B.start(cl, sql_for(t), p, f"table:{t}", nb))
            if i + 1 < len(todo) and todo[i + 1] not in jobs:        # start the next query while this one is read
                n = todo[i + 1]
                try:
                    nb2 = B.dry(cl, sql_for(n), p, f"table:{n}", "data")
                    jobs[n] = (nb2, B.start(cl, sql_for(n), p, f"table:{n}", nb2))
                except B.NeedApproval as e:
                    K.log(f"  {e}")
            nb, job = jobs[t]
            B.finish(job, f"table:{t}", nb)
            run_table(cl, t, p, nb, job)
        except B.NeedApproval as e:
            K.log(f"[{t}] {e}")
            blocked.append(t)
            K.update_state(f"blocked/{t}", str(e))
        except SystemExit as e:
            K.log(f"[{t}] STOPPED: {e}")
            raise
        except Exception as e:      # noqa: BLE001  one failing table must not stop the others
            K.log(f"[{t}] FAILED: {type(e).__name__}: {str(e)[:300]}")
            K.update_state(f"failed/{t}", f"{type(e).__name__}: {str(e)[:300]}")
    K.log(f"[run] finished; blocked for approval: {blocked or 'none'}; billed so far {K.billed_total() / 1e9:,.0f} GB "
          f"(${K.billed_total() / 1e12 * K.USD_PER_TB:.2f}); free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["plan", "run"])
    ap.add_argument("--tables", default="")
    a = ap.parse_args()
    tables = [t for t in (a.tables.split(",") if a.tables else ORDER) if t]
    bad = [t for t in tables if t not in TABLES]
    if bad:
        raise SystemExit(f"unknown tables: {bad}")
    {"plan": plan, "run": run}[a.step](tables)


if __name__ == "__main__":
    main()
