#!/usr/bin/env python3
"""Prompt 5h - one uniform sample of the Orion fleet, 27 Jul - 21 Oct, into data/incoming/fleet_uniform/ only.

Paths, state, query log and budget are this pull's own (runs/2026-10-23_pull/), not the 22 Oct pull's.
  count   one query over device_daily_detail + device_performance_daily_summary: every PC with core telemetry, by device type
  plan    dry-run every table for the chosen population (sample = hash bucket < SAMPLE_BUCKETS of 1000, or all)
  run     pull (resumes; a finished table is skipped; job ids are saved so a rerun re-attaches for free)
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-23_pull"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state.json", K.RUN / "pull.log", K.RUN / "query_log.csv"
K.BUDGET_TOTAL_BYTES = 1e12          # standing approval for core; extras are approved by name in approvals.json
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals.json"

import pandas as pd  # noqa: E402

import pull_option_a as PA  # noqa: E402  (constants only)

START, END = "2026-07-27", "2026-10-21"
PULL = "fleet_uniform"
HOST, LOG_FILTER, TABLES, CORE = PA.HOST, PA.LOG_FILTER, PA.TABLES, list(PA.CORE)
# the nine extras of the request, cheapest scan first (dry runs of 22 Oct); disk errors = hygiene_checks_daily_summary
EXTRA = ["wireless_network_daily_detail", "battery_daily_detail", "device_driver_errors_daily_detail",
         "dhcp_interface_daily_detail", "top_process_metric_daily_detail", "hygiene_checks_daily_summary",
         "network_adapter_daily_detail", "application_performance_daily_summary", "event_details_daily_log"]
LISTS = K.INCOMING / "pc_lists" / PULL
FLEET = LISTS / "fleet_pcs.csv.gz"
BUCKETS = 1000
BUCKET = f"MOD(ABS(FARM_FINGERPRINT({HOST})), {BUCKETS})"
# compressed bytes per PC-day, October pull (data/MANIFEST.csv, option_a)
GZ_PER_PC_DAY = {"application_crash_daily_log": 10.4, "application_performance_daily_summary": 445, "battery_daily_detail": 14.2,
                 "device_daily_detail": 40.4, "device_driver_errors_daily_detail": 9.3, "device_drivers_daily_detail": 116,
                 "device_performance_category_daily_detail": 86.6, "device_performance_daily_summary": 15.2,
                 "device_performance_event_daily_summary": 17.6, "dhcp_interface_daily_detail": 11.1,
                 "event_details_daily_log": 1435, "hygiene_checks_daily_summary": 20.6, "network_adapter_daily_detail": 34.2,
                 "system_events_daily_log": 1760, "top_process_metric_daily_detail": 53.8, "wireless_network_daily_detail": 6.4}

COUNT_SQL = f"""
WITH dd AS (SELECT {HOST} AS host, MAX(chassis_type) AS chassis_type, MAX(device_role_type) AS role, MAX(is_virtual) AS is_virtual,
                   COUNT(DISTINCT load_date) AS dd_days
            FROM `{B.SOURCE_DATASET}.device_daily_detail`
            WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL GROUP BY host),
pf AS (SELECT {HOST} AS host, COUNT(DISTINCT load_date) AS pf_days
       FROM `{B.SOURCE_DATASET}.device_performance_daily_summary`
       WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL GROUP BY host)
SELECT COALESCE(dd.host, pf.host) AS host, dd.chassis_type, dd.role, dd.is_virtual, dd.dd_days, pf.pf_days,
       MOD(ABS(FARM_FINGERPRINT(COALESCE(dd.host, pf.host))), {BUCKETS}) AS bucket
FROM dd FULL JOIN pf ON dd.host = pf.host"""


def sp():
    return B.scalars(start=START, end=END)


def count():
    cl = B.client()
    nb = B.dry(cl, COUNT_SQL, sp(), "count_fleet", "count")
    K.log(f"[count] dry run {nb / 1e9:,.1f} GB, ${nb / 1e12 * K.USD_PER_TB:.2f} (core tables; inside the 1,000 GB standing approval)")
    job = B.start(cl, COUNT_SQL, sp(), "count_fleet", nb)
    B.finish(job, "count_fleet", nb)
    df = pd.DataFrame([r for b in B.arrow_batches(job) for r in b])
    LISTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(FLEET, index=False)
    K.log(f"[count] {len(df):,} PCs written to {FLEET.relative_to(K.ROOT)}")


def load_fleet():
    return pd.read_csv(FLEET, dtype={"host": str, "chassis_type": str, "role": str, "is_virtual": str})


def summarise():
    df = load_fleet()
    df["core_days"] = df[["dd_days", "pf_days"]].max(axis=1)
    both = df["dd_days"].notna() & df["pf_days"].notna()
    print(f"PCs total {len(df):,}; in both core tables {both.sum():,}; only device_daily_detail {(df.dd_days.notna() & df.pf_days.isna()).sum():,}; "
          f"only performance summary {(df.dd_days.isna() & df.pf_days.notna()).sum():,}")
    for col in ("chassis_type", "role", "is_virtual"):
        t = df.groupby(df[col].fillna("(none)")).agg(pcs=("host", "size"), pc_days=("core_days", "sum")).sort_values("pcs", ascending=False)
        print(f"\nby {col}"); print(t.head(25).to_string())
    return df


ORDER = CORE + EXTRA
BIG = ["application_performance_daily_summary", "event_details_daily_log"]     # sized to the disk, as a hash subset
SMALL = [t for t in ORDER if t not in BIG]
RATE = {**GZ_PER_PC_DAY, "device_performance_daily_summary": 18.4, "device_performance_event_daily_summary": 18.1,
        "application_crash_daily_log": 11.3, "application_performance_daily_summary": 445,
        "device_driver_errors_daily_detail": 11.3, "wireless_network_daily_detail": 8.5, "dhcp_interface_daily_detail": 15.9,
        "hygiene_checks_daily_summary": 26.2, "network_adapter_daily_detail": 48.2}   # max of Oct and 22 Oct rates
REBUILD_RESERVE_GB, REBUILD_SHARE = 3.0, 0.20      # filed store was 19% of raw (2.6 vs 14 GB); plus a margin
ALL_STD = 1000


def pc_days():
    df = load_fleet()
    return float(df[["dd_days", "pf_days"]].max(axis=1).sum())


def est_gb(t, k=ALL_STD):
    return RATE[t] * pc_days() * k / ALL_STD / 1e9


def sql_for(t, k=ALL_STD):
    cols = TABLES[t][0]
    flt = f" AND {BUCKET} < {int(k)}" if k < ALL_STD else ""
    return (f"SELECT {cols} FROM `{B.SOURCE_DATASET}.{t}` WHERE load_date BETWEEN @start AND @end "
            f"AND computer_name IS NOT NULL{flt}")


def spare_gb():
    """Disk usable for new downloads: free - 15 GB floor - rebuild margin, scaled for the rebuild share."""
    return max(0.0, (K.free_gb() - K.MIN_FREE_GB - REBUILD_RESERVE_GB) / (1 + REBUILD_SHARE))


def plan():
    cl = B.client()
    rows, tot = [], 0.0
    for t in ORDER:
        nb = B.dry(cl, sql_for(t), sp(), f"table:{t}", "data")
        rows.append({"table": t, "scan_gb": round(nb / 1e9, 1), "cost_usd": round(nb / 1e12 * K.USD_PER_TB, 2),
                     "est_gz_gb_all_pcs": round(est_gb(t), 2)})
    df = pd.DataFrame(rows).sort_values(["scan_gb"])
    core = df[df.table.isin(CORE)]
    ext = df[~df.table.isin(CORE)].copy()
    df = pd.concat([core, ext])
    df["cum_scan_gb"] = (df.scan_gb.cumsum() + 11.7).round(1)
    print(df.to_string(index=False))
    K.RUN.mkdir(parents=True, exist_ok=True)
    df.to_csv(K.RUN / "plan.csv", index=False)
    K.log(f"[plan] PCs {len(load_fleet()):,}, PC-days {pc_days():,.0f}; all-PC estimate core "
          f"{df[df.table.isin(CORE)].est_gz_gb_all_pcs.sum():.1f} GB, small extras "
          f"{df[df.table.isin(SMALL) & ~df.table.isin(CORE)].est_gz_gb_all_pcs.sum():.1f} GB, big extras "
          f"{df[df.table.isin(BIG)].est_gz_gb_all_pcs.sum():.1f} GB; spare disk {spare_gb():.1f} GB; "
          f"total scan {df.scan_gb.sum() + 11.7:,.0f} GB (${(df.scan_gb.sum() + 11.7) / 1e3 * K.USD_PER_TB:.2f}) vs cap 4,500 GB")


def approve(t, nb):
    ap = json.loads(B.APPROVALS.read_text()) if B.APPROVALS.exists() else {}
    ap[f"table:{t}"] = {"approved_by": "user (Prompt 5h standing approval: core up to 1,000 GB; extras while the total stays "
                                       "under 4,500 GB / $30)", "when": K.now(), "dry_run": f"{nb / 1e9:,.1f} GB"}
    K.RUN.mkdir(parents=True, exist_ok=True)
    B.APPROVALS.write_text(json.dumps(ap, indent=1))


def week_of(row):
    y, w, _ = date.fromisoformat(str(row["load_date"])[:10]).isocalendar()
    return f"{y}-W{w:02d}"


class Router:
    def __init__(self, table, note):
        self.table, self.note, self.w, self.n, self.pcs, self.days = table, note, {}, 0, set(), set()
        for p in (K.INCOMING / PULL).glob(f"orion_week_*/{table}.jsonl.gz.partial"):
            p.unlink()

    def add(self, row):
        wk = week_of(row)
        w = self.w.get(wk)
        if w is None:
            w = self.w[wk] = K.GzWriter(K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.jsonl.gz")
        pc = str(row.get("computer_name") or "").split(".")[0].lower()
        w.write(json.dumps(row, default=str) + "\n", pc=pc, days=(row.get("load_date"),))
        self.pcs.add(pc)
        self.days.add(str(row.get("load_date"))[:10])
        self.n += 1

    def abort(self):
        for w in self.w.values():
            w.abort()

    def close(self, billed, job_id):
        for wk, w in sorted(self.w.items()):
            r = w.close()
            rel = f"{PULL}/orion_week_{wk}/{self.table}.jsonl.gz"
            (K.INCOMING / PULL / f"orion_week_{wk}" / f"{self.table}.done").write_text(f"{r['rows']} rows\n")
            share = r["rows"] / self.n if self.n else 0
            K.manifest_add({"source": "orion", "table": self.table, "pull": PULL, "group": "all", "week": wk, "file": rel, **r,
                            "bytes_scanned": int(billed * share), "cost_usd": round(billed * share / 1e12 * K.USD_PER_TB, 4),
                            "query_job": job_id[:12], "pulled_at": K.now(),
                            "notes": self.note + "; scan cost split by row share"})


def run_table(cl, t, k):
    nb = B.dry(cl, sql_for(t, k), sp(), f"table:{t}", "data")
    if t not in CORE:       # extras: standing approval while the running total stays under 4,500 GB
        done_gb = sum(j.get("billed_bytes_recorded", 0) for j in K.load_state().get("jobs", {}).values()) / 1e9
        if done_gb + nb / 1e9 > 4500:
            raise B.NeedApproval(f"NEEDS APPROVAL: {t} ({nb / 1e9:,.0f} GB) would take this prompt past 4,500 GB")
        approve(t, nb)
    job = B.start(cl, sql_for(t, k), sp(), f"table:{t}", nb)
    B.finish(job, f"table:{t}", nb)
    note = "all PCs" if k >= ALL_STD else f"uniform subset: hash bucket < {k} of {BUCKETS} (FARM_FINGERPRINT of short host name)"
    rt = Router(t, note)
    K.log(f"[{t}] reading result ({note})")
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
    (K.INCOMING / PULL / f"{t}.done").write_text(f"{rt.n} rows, {len(rt.pcs)} PCs, {billed / 1e9:.1f} GB billed, {note}\n")
    K.update_state(f"tables/{t}", {"done": True, "rows": rt.n, "pcs": len(rt.pcs), "days": len(rt.days), "k": k,
                                    "billed_bytes": billed, "finished": K.now(), "note": note})
    K.log(f"[{t}] done: {rt.n:,} rows, {len(rt.pcs):,} PCs, {len(rt.days)} days; billed {billed / 1e9:,.1f} GB; "
          f"free {K.free_gb():.1f} GB; fleet_uniform {K.folder_gb(K.INCOMING / PULL):.2f} GB")


def choose_k(t, remaining_big):
    """One hash subset (in 1/1000) for both big tables: the largest whose estimate fits the spare disk."""
    ks = K.load_state().get("k", {})
    if "big" in ks:
        return ks["big"]
    need = sum(est_gb(b) for b in BIG)
    k = int(max(0, min(ALL_STD, ALL_STD * spare_gb() / need)))
    K.update_state("k/big", k)
    K.log(f"[big tables] spare disk {spare_gb():.1f} GB; all-PC estimate {need:.1f} GB -> common subset k={k}/1000")
    return k


def run():
    cl = B.client()
    K.log(f"[run] fleet {len(load_fleet()):,} PCs; free {K.free_gb():.1f} GB; billed so far {K.billed_total() / 1e9:,.0f} GB")
    for t in ORDER:
        if K.load_state().get("tables", {}).get(t, {}).get("done"):
            continue
        try:
            if t in BIG:
                k = choose_k(t, remaining_big=len([b for b in BIG if not K.load_state().get("tables", {}).get(b, {}).get("done")]))
                if k < 10:
                    K.log(f"[{t}] CUT: fewer than 1% of PCs would fit; skipped")
                    K.update_state(f"cut/{t}", f"k={k}: disk")
                    continue
            else:
                k = ALL_STD
                if est_gb(t) > spare_gb():
                    K.log(f"[{t}] CUT: estimate {est_gb(t):.1f} GB > spare disk {spare_gb():.1f} GB")
                    K.update_state(f"cut/{t}", "disk")
                    continue
            run_table(cl, t, k)
        except B.NeedApproval as e:
            K.log(f"[{t}] {e}")
            K.update_state(f"blocked/{t}", str(e))
        except SystemExit as e:
            K.log(f"[{t}] STOPPED: {e}")
            raise
        except Exception as e:      # noqa: BLE001  one failing table must not stop the others
            K.log(f"[{t}] FAILED: {type(e).__name__}: {str(e)[:300]}")
            K.update_state(f"failed/{t}", f"{type(e).__name__}: {str(e)[:300]}")
    K.log(f"[run] finished; billed {K.billed_total() / 1e9:,.0f} GB (${K.billed_total() / 1e12 * K.USD_PER_TB:.2f}); free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["count", "summary", "plan", "run"])
    a = ap.parse_args()
    {"count": count, "summary": summarise, "plan": plan, "run": run}[a.step]()


if __name__ == "__main__":
    main()
