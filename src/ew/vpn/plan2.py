"""Dry run of the second VPN session (step 10c): NO NETWORK. For every job: rows, disk, BigQuery scan, dollars and time, from the local files, the local coverage (docs/build_log/VPN2_*) and the
dry runs of the 10b session (logs/vpn1/query_log.csv). Any attempt to open a connection raises (plan.NoNetwork) and is counted.

Scan estimate of a table: the 10b dry run of its B3 query (two columns: load_date and computer_name, 1 Apr - 25 Oct) scaled by the bytes per row of the columns the job reads (BigQuery counts a
STRING as 2 bytes + its length; the lengths are measured on the local copy). The views were first thought unpartitioned (one scan whatever the days), but the 10b scans shrank with the days asked
(B4, 90 days, scanned as much per day as B3, 208 days), so two numbers are given: the upper bound (whole table, used for the budget) and the expected scan if the days asked prune the scan.

  python -m ew.vpn dry-run2 [--free-gb 29]
"""

from __future__ import annotations

import csv
import gzip
import json
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Dict, List, Optional

from ew.core import paths
from ew.vpn import backfill as BF
from ew.vpn import core as K
from ew.vpn import estimates as E
from ew.vpn import plan as P
from ew.vpn import snow as SN
from ew.vpn import wholefleet as WF

B3_DAYS = 208                  # 1 Apr .. 25 Oct, the range of the 10b B3 queries
BASE_BYTES_PER_ROW = 30.0      # load_date (10 + 2) + computer_name (about 18)
GPU_COL_BYTES = 12.0           # no local raw copy of the gpu table: an assumption per column


def b3_scan_gb(table: str, log: Optional[Path] = None) -> Optional[float]:
    """GB of the 10b dry run of the B3 query of the table (logged also for the three queries that were over the cap and not run)."""
    p = log or K.ROOT / "logs" / "vpn1" / "query_log.csv"
    best = None
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["name"] == f"B3:{table}" and r["kind"] == "dry":
                best = int(float(r["dry_run_bytes"])) / 1e9
    return best


def col_bytes(table: str, pull: str, cols: List[str], n: int = 200_000) -> Dict[str, float]:
    """Mean BigQuery bytes per row of each column (2 + length for a text, 0 for NULL), measured on the first n rows of the newest local file of the pull."""
    for wk in sorted((E.RAW / table).glob("2026-W*"), reverse=True):
        f = wk / f"{pull}.jsonl.gz"
        if f.is_file():
            tot = {c: 0.0 for c in cols}
            rows = 0
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    r = json.loads(line)
                    for c in cols:
                        v = r.get(c)
                        tot[c] += 0.0 if v is None else 2.0 + len(str(v))
                    rows += 1
                    if rows >= n:
                        break
            return {c: tot[c] / max(1, rows) for c in cols}
    return {c: GPU_COL_BYTES for c in cols}


def scan_estimate(table: str, cols: List[str], pull: Optional[str], n_days: int) -> Dict[str, float]:
    """{'upper': GB of the whole table, 'pruned': GB if the days asked prune the scan} for a query that reads `cols` (plus load_date and computer_name)."""
    base = b3_scan_gb(table)
    if base is None:
        return {"upper": float("nan"), "pruned": float("nan")}
    cb = col_bytes(table, pull, cols) if pull else {c: GPU_COL_BYTES for c in cols}
    extra = sum(v for c, v in cb.items() if c not in ("computer_name", "load_date"))
    upper = base * (BASE_BYTES_PER_ROW + extra) / BASE_BYTES_PER_ROW
    return {"upper": upper, "pruned": upper * min(1.0, n_days / B3_DAYS)}


def usd(gb: float) -> float:
    return gb / 1e3 * float(K.settings()["bigquery"]["usd_per_tb"])


def hours_range(rows: float, cfg: Dict[str, Any], big: bool = False) -> Dict[str, float]:
    est = cfg["estimates"]
    lo, hi = E.hours(rows, tuple(est["bq_stream_rows_per_second"]))
    q = est["bq_big_query_minutes"] if big else est["bq_query_minutes"]
    return {"lo": lo + q[0] / 60, "hi": hi + q[1] / 60}


def e_rows(table: str, days: List[str], cfg: Dict[str, Any]) -> Dict[str, Any]:
    sp = WF.SPECS[table]
    pcs = float(cfg["wholefleet"]["pcs_per_day"])
    est = WF.estimate_gb(table, days, pcs)
    if sp["mode"] == "aggregate":
        cols = ["computer_name", "load_date"] + {"top_process_metric_daily_detail": ["metric_category", "process_name", "metric"],
                                                  "application_performance_daily_summary": ["application_name", "metric_name", "metric_value"],
                                                  "event_details_daily_log": ["event_category"]}[table]
        pull = "fleet_uniform"
    elif sp["mode"] == "system":
        cols, pull = ["computer_name", "load_date", "log_name", "level", "event_id"], None
    else:
        cols = sp.get("cols") or E.local_columns(table, sp["pull"])
        pull = sp.get("pull")
    sc = scan_estimate(table, cols, pull, len(days))      # a range query scans at most the whole table; one for 4 of 208 days that prunes costs about 4/208 of it
    t = hours_range(est["rows"], cfg, big=sc["upper"] > 100)
    return {"days": len(days), "rows": est["rows"], "gb": est["gb"], "scan_upper": sc["upper"], "scan_pruned": sc["pruned"], "lo_h": t["lo"], "hi_h": t["hi"], "cols": cols, "mode": sp["mode"]}


def plan_rows(cfg: Dict[str, Any], free_gb: float, pull_date: date, only: Optional[str] = None) -> List[Dict[str, Any]]:
    """One row per job in the order of the session; disk columns follow the run order. only='E': job E alone, as it would run NOW - a table that is done in its state file is a 'done, skipped'
    row, the days of the others are the missing days minus the day files already on disk."""
    out: List[Dict[str, Any]] = []
    if only == "E":
        done = set(WF.done_tables())
        for tname in WF.ORDER:
            if tname in done:
                out.append({"job": f"E {tname}: DONE, skipped", "rows": 0, "gb": 0.0, "scan": 0.0, "scan_pruned": 0.0, "lo_h": 0.0, "hi_h": 0.0, "table": tname, "skipped": True})
                continue
            days_t = WF.pending_days(tname)
            if not days_t:
                out.append({"job": f"E {tname}: no day left to ask, skipped", "rows": 0, "gb": 0.0, "scan": 0.0, "scan_pruned": 0.0, "lo_h": 0.0, "hi_h": 0.0, "table": tname, "skipped": True})
                continue
            r = e_rows(tname, days_t, cfg)
            out.append({"job": f"E {tname} ({r['mode']}, {r['days']} days): RETRY", "rows": r["rows"], "gb": r["gb"], "scan": r["scan_upper"], "scan_pruned": r["scan_pruned"], "lo_h": r["lo_h"], "hi_h": r["hi_h"], "table": tname})
        return out
    # A: ticket top-up
    started = datetime.combine(pull_date, time(9, 0))
    store = paths.get_ticket_store()
    wd = E.ticket_rows_per_weekday(store, [f"2026-W{w:02d}" for w in range(35, 43)])
    bpr = E.ticket_bytes_per_row(K.ROOT / "data" / "raw" / "snow" / "incidents" / "2026-W42", store, "2026-W42")
    days = SN.plan_days("2026-10-28", started)
    rows = sum(wd.get(d.weekday(), 0.0) * (0.5 if partial else 1.0) for d, partial, _ in days)
    lo, hi = E.hours(rows, tuple(cfg["estimates"]["snow_rows_per_second"]))
    out.append({"job": "A tickets: the partial day 2026-10-28 again and the days to the pull date", "rows": rows, "gb": rows * bpr / 1e9, "scan": 0.0, "scan_pruned": 0.0, "lo_h": lo, "hi_h": hi})
    # B2
    out.append({"job": "B2 re-run (9 queries: the load-time columns of two tables)", "rows": 9 * 14, "gb": 0.0, "scan": 0.0007, "scan_pruned": 0.0007, "lo_h": 9 * 20 / 3600, "hi_h": 9 * 120 / 3600})
    # F
    f_rows = 24_000_000
    f_scan = (b3_scan_gb(cfg["users"]["table"]) or 3.4) * 1.5
    t = hours_range(f_rows, cfg)
    out.append({"job": "F user-to-PC map (values as they are, data/raw; change rows)", "rows": f_rows, "gb": f_rows * 35 / 1e9, "scan": f_scan, "scan_pruned": f_scan, "lo_h": t["lo"], "hi_h": t["hi"]})
    # G
    g_scan = (b3_scan_gb(cfg["g_driver_daily"]["table"]) or 129.0) * 1.9
    out.append({"job": "G driver PCs per day 8 Jun - 10 Jul (counts)", "rows": 33, "gb": 0.0, "scan": g_scan, "scan_pruned": g_scan * 33 / B3_DAYS, "lo_h": 0.3, "hi_h": 1.0})
    # E
    miss = json.loads((K.ROOT / cfg["wholefleet"]["missing_days_file"]).read_text()) if (K.ROOT / cfg["wholefleet"]["missing_days_file"]).exists() else {}
    for tname in WF.ORDER:
        days_t = WF.missing_days(tname, K.ROOT / cfg["wholefleet"]["missing_days_file"]) if miss else WF.all_days()
        if not days_t:
            continue
        r = e_rows(tname, days_t, cfg)
        out.append({"job": f"E {tname} ({r['mode']}, {r['days']} days)", "rows": r["rows"], "gb": r["gb"], "scan": r["scan_upper"], "scan_pruned": r["scan_pruned"], "lo_h": r["lo_h"], "hi_h": r["hi_h"], "table": tname})
    # Dx
    for key, label, name in (("dext", "Dx driver history 21-27 Oct", "device_drivers_daily_detail"), ("d2", "D2 installed-application history", "installed_application_daily_detail")):
        b = cfg[key]
        dd = [d for a, z in b["ranges"] for d in K.days_between(a, z)]
        wks = sorted({K.iso_week(d) for d in dd})
        spec = b["tables"][name]
        h = BF.history_estimates(spec["label"], len(wks), len(dd), len(b["snapshot_dates"]))
        base = b3_scan_gb(name) or 0.0
        upper = base * (BASE_BYTES_PER_ROW + 45.0) / BASE_BYTES_PER_ROW if key == "d2" else 109.2
        t = hours_range(h["gb"] * 1e9 / 20, cfg, big=True)
        out.append({"job": f"{label} ({len(dd)} days, {len(b['snapshot_dates'])} snapshot date)", "rows": h["gb"] * 1e9 / 20, "gb": h["gb"], "scan": upper, "scan_pruned": upper * min(1.0, len(dd) / B3_DAYS), "lo_h": t["lo"], "hi_h": t["hi"]})
    return out


def dry_run(free_gb: Optional[float] = None, pull_date: Optional[date] = None, only: Optional[str] = None) -> str:
    with K.session_env("session2"):          # the caps, folders and approved names of session 2; the variable is put back on exit
        return _dry_run(free_gb, pull_date, only)


def _dry_run(free_gb: Optional[float], pull_date: Optional[date], only: Optional[str] = None) -> str:
    cfg = K.settings()
    free = K.free_gb() if free_gb is None else free_gb
    pull_date = pull_date or date(2026, 10, 30)
    spare = float(cfg["spare_gb"])
    with P.NoNetwork() as nn:
        rows = plan_rows(cfg, free, pull_date, only)
    L = [f"DRY RUN OF SESSION 2{' (job ' + only + ' alone, from what is on disk)' if only else ''}, no network. Pull date assumed {pull_date}; free disk {free:.1f} GB; disk floor {cfg['disk_floor_gb']} GB; spare {spare:.0f} GB (a job runs only if its size + the spare fits)",
         f"{'job':86s} {'rows':>13s} {'disk GB':>8s} {'scan GB':>9s} {'pruned':>8s} {'$ (upper)':>9s} {'time':>14s}  disk left"]
    left, tot_gb, tot_scan, tot_pruned, tot_lo, tot_hi = free, 0.0, 0.0, 0.0, 0.0, 0.0
    fits_all = True
    for r in rows:
        ok = left - r["gb"] >= spare or r["job"].startswith(("A ", "B2"))
        fits_all &= ok
        take = r["gb"] if ok else 0.0
        left -= take
        tot_gb += take
        if ok:
            tot_scan += r["scan"] if r["scan"] == r["scan"] else 0.0
            tot_pruned += r["scan_pruned"] if r["scan_pruned"] == r["scan_pruned"] else 0.0
            tot_lo += r["lo_h"]
            tot_hi += r["hi_h"]
        L.append(f"{r['job'][:86]:86s} {r['rows']:13,.0f} {r['gb']:8.2f} {r['scan']:9.1f} {r['scan_pruned']:8.1f} {usd(r['scan']):9.2f} {P._range(r['lo_h'], r['hi_h']):>14s}  {left:6.1f}{'' if ok else '  does not fit'}")
    L += ["", f"TOTAL of the jobs that fit: disk {tot_gb:.2f} GB, scan {tot_scan:,.0f} GB = ${usd(tot_scan):.2f} (if the days asked prune the scan: {tot_pruned:,.0f} GB = ${usd(tot_pruned):.2f}), time {P._range(tot_lo, tot_hi)}; "
          f"session cap {cfg['bigquery']['session_cap_gb']} GB; free disk after {left:.1f} GB; {'everything fits' if fits_all else 'some jobs do not fit at this disk'}",
          f"network   {nn.calls} connection attempts during this dry run"]
    return "\n".join(L)
