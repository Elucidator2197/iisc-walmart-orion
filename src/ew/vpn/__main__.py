"""Command line of the VPN session.

  python -m ew.vpn run-all               A (tickets), B (checks), C and D (Orion back-fill), in this order; every job skips what is already done and a failing job does not stop the next
  python -m ew.vpn run-all --topup       the same with the ticket top-up (start day and tag of configs/vpn_pull.yaml tickets.topup_*) instead of A; B, C and D skip what they have
  python -m ew.vpn tickets [--start D] [--tag T] [--topup]     job A alone
  python -m ew.vpn checks | backfill-c | backfill-d            one job alone
  python -m ew.vpn dry-run [--pull-date D] [--free-gb G]       NO NETWORK: requests, days, expected rows, size and time, disk check
  python -m ew.vpn status                                      the status file, manifests, billed bytes and free disk
  python -m ew.vpn rebuild-tickets | rebuild-orion             after the pulls (written, not run in the planning step; they never change the current stores)
  python -m ew.vpn session2 [--only A,B2,F,G,E,Dx,D2]          the second session (10c): tickets top-up, B2, user map, driver PCs per day, whole-fleet back-fill E, driver extension, applications D2
  python -m ew.vpn dry-run2 [--free-gb G] [--only E]                  NO NETWORK: sizes, scan, dollars and time of every session-2 job
  python -m ew.vpn rebuild-users                               after session 2, no network: the local check of the user-to-PC map against the tickets
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from typing import Any, Dict, List

from ew.vpn import bq
from ew.vpn import core as K


def _rows_and_bytes(manifest) -> Dict[str, Any]:
    return K.manifest_totals(manifest)


def summary() -> str:
    """The last lines of every run: status per job, what is on disk, what BigQuery billed, free disk, what to do next."""
    cfg = K.settings()
    sp = K.ROOT / cfg["status_file"]
    st = json.loads(sp.read_text()) if sp.exists() else {}
    manifests = {"tickets": K.ROOT / cfg["tickets"]["out_root"] / cfg["tickets"]["tag"] / "MANIFEST_tickets.csv",
                 "topup": K.ROOT / cfg["tickets"]["out_root"] / cfg["tickets"]["topup_tag"] / "MANIFEST_tickets.csv",
                 "backfill_C": K.ROOT / "data" / "raw" / "orion" / "backfill_vpn1" / "MANIFEST_backfill_C.csv",
                 "backfill_D": K.ROOT / "data" / "raw" / "orion" / "backfill_vpn1" / "MANIFEST_backfill_D.csv",
                 "checks": K.ROOT / "data" / "raw" / "orion" / "_checks_vpn1" / "MANIFEST_checks.csv"}
    lines = ["VPN SESSION SUMMARY", f"{'job':14s} {'state':9s} {'files':>6s} {'rows':>13s} {'GB':>8s}  detail"]
    for name in ("tickets", "checks", "backfill_C", "backfill_D"):
        s = st.get(name, {})
        m = _rows_and_bytes(manifests[name])
        detail = {"tickets": f"failed days {s.get('failed_days')}" if s.get("failed_days") else "", "checks": f"done {s.get('done')}; failed {s.get('failed') or 'none'}",
                  "backfill_C": f"pulled {s.get('pulled')}; skipped {s.get('skipped') or 'none'}; failed {s.get('failed') or 'none'}",
                  "backfill_D": f"pulled {s.get('pulled')}; skipped {s.get('skipped') or 'none'}; failed {s.get('failed') or 'none'}; snapshot dates {s.get('snapshot_dates')}"}[name]
        lines.append(f"{name:14s} {s.get('state', 'not run'):9s} {m['files']:6d} {m['rows']:13,d} {m['gb']:8.2f}  {detail}")
    if manifests["topup"].exists():
        m = _rows_and_bytes(manifests["topup"])
        lines.append(f"{'tickets topup':14s} {'':9s} {m['files']:6d} {m['rows']:13,d} {m['gb']:8.2f}")
    billed = bq.billed_total()
    lines += [f"BigQuery billed this session: {billed / 1e9:,.1f} GB = ${billed / 1e12 * float(cfg['bigquery']['usd_per_tb']):.2f} (cap {cfg['bigquery']['session_cap_gb']} GB)",
              f"free disk {K.free_gb():.1f} GB (floor {cfg['disk_floor_gb']} GB)",
              "next: python -m ew.vpn rebuild-tickets   (merge the refresh into a NEW ticket store version and compare; the current stores are not changed)",
              "      python -m ew.vpn rebuild-orion     (new tables from the back-fill and the coverage check)",
              f"logs: {cfg['log_dir']}/ (one log per job and run), {cfg['log_dir']}/query_log.csv (every dry run and billed query), {cfg['status_file']}"]
    return "\n".join(lines)


def run_all(topup: bool = False, only: List[str] = None) -> int:
    from ew.vpn import backfill as BF
    from ew.vpn import checks as CK
    from ew.vpn import snow as SN
    jobs = [("A", lambda: SN.run(topup=topup)), ("B", CK.run), ("C", BF.run_c), ("D", BF.run_d)]
    failed = 0
    for name, fn in jobs:
        if only and name not in only:
            continue
        t0 = time.time()
        print(f"\n===== job {name} =====", flush=True)
        try:
            res = fn()
            bad = (res or {}).get("failed")
            failed += 1 if bad else 0
        except SystemExit as e:
            print(f"job {name} STOPPED: {e}", flush=True)
            K.set_status({"A": "tickets", "B": "checks", "C": "backfill_C", "D": "backfill_D"}[name], {"state": "stopped", "reason": str(e)[:300]})
            failed += 1
        except BaseException as e:      # noqa: BLE001  one job failing must not stop the next
            print(f"job {name} FAILED: {type(e).__name__}: {str(e)[:300]}", flush=True)
            K.set_status({"A": "tickets", "B": "checks", "C": "backfill_C", "D": "backfill_D"}[name], {"state": "failed", "reason": f"{type(e).__name__}: {str(e)[:300]}"})
            failed += 1
        print(f"job {name} took {(time.time() - t0) / 60:.1f} min", flush=True)
    text = summary()
    print("\n" + text, flush=True)
    p = K.ROOT / K.settings()["log_dir"] / f"SUMMARY_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text + "\n", encoding="utf-8")
    return 1 if failed else 0


def main(argv: List[str] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ew.vpn")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run-all")
    r.add_argument("--topup", action="store_true")
    r.add_argument("--only", default="")
    t = sub.add_parser("tickets")
    t.add_argument("--start")
    t.add_argument("--tag")
    t.add_argument("--topup", action="store_true")
    t.add_argument("--workers", type=int)
    sub.add_parser("checks")
    sub.add_parser("backfill-c")
    sub.add_parser("backfill-d")
    d = sub.add_parser("dry-run")
    d.add_argument("--pull-date")
    d.add_argument("--free-gb", type=float)
    sub.add_parser("status")
    rt = sub.add_parser("rebuild-tickets")
    rt.add_argument("--reports-only", action="store_true", help="the new store exists: population, comparison and the Issue B tables again")
    sub.add_parser("rebuild-orion")
    sub.add_parser("rebuild-users")
    s2 = sub.add_parser("session2")
    s2.add_argument("--only", default="")
    d2 = sub.add_parser("dry-run2")
    d2.add_argument("--free-gb", type=float)
    d2.add_argument("--only", default="", help="E: the plan of job E alone, from what is already done (state and day files)")
    a = ap.parse_args(argv)
    if a.cmd == "run-all":
        return run_all(a.topup, [x for x in a.only.split(",") if x])
    if a.cmd == "tickets":
        from ew.vpn import snow as SN
        return 1 if SN.run(a.start, a.tag, a.workers, a.topup)["failed"] else 0
    if a.cmd == "checks":
        from ew.vpn import checks as CK
        return 1 if CK.run()["failed"] else 0
    if a.cmd == "backfill-c":
        from ew.vpn import backfill as BF
        return 1 if BF.run_c().get("failed") else 0
    if a.cmd == "backfill-d":
        from ew.vpn import backfill as BF
        return 1 if BF.run_d().get("failed") else 0
    if a.cmd == "dry-run":
        from ew.vpn import plan
        print(plan.dry_run(date.fromisoformat(a.pull_date) if a.pull_date else None, a.free_gb))
        return 0
    if a.cmd == "status":
        print(summary())
        return 0
    if a.cmd == "rebuild-tickets":
        from ew.vpn import rebuild_tickets as RT
        RT.run(reports_only=a.reports_only)
        return 0
    if a.cmd == "rebuild-orion":
        from ew.vpn import rebuild_orion as RO
        RO.run()
        return 0
    if a.cmd == "rebuild-users":
        from ew.vpn import rebuild_users as RU
        RU.run()
        return 0
    if a.cmd == "session2":
        from ew.vpn import session2
        return session2.run([x for x in a.only.split(",") if x])
    if a.cmd == "dry-run2":
        from ew.vpn import plan2
        print(plan2.dry_run(a.free_gb, only=a.only or None))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
