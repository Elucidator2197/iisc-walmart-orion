"""The second VPN session (step 10c): one command, `python -m ew.vpn session2`.

Order (each job skips what is done, a failing job does not stop the next, the disk guard of every job is the one of configs/vpn_pull.yaml):
  A   tickets: the next days after job A of session 1 and the partial day 2026-10-28 (the partial day is pulled again, the old file goes to _superseded/)
  B2  the load-delay check that failed in session 1 (the other checks are done and skipped)
  F   user-to-PC map as the values themselves, lower-cased and trimmed, data/raw only (small, high value for the link check)
  G   PCs per day of the driver table, 8 Jun - 10 Jul (counts only: is the fall of driver changes 21-30 Jun a gap in the source?)
  E   whole-fleet back-fill of the tables not held for the whole fleet, in order of value (Wi-Fi signal, application crashes, top processes, driver errors first)
  Dx  driver history 21-27 Oct (after the local fleet_names pull)
  D2  installed-application history 11 Apr - 27 Oct (the largest scan, last)
Session 2 has its own log folder (logs/vpn2), status file and BigQuery budget (the `session2` block of configs/vpn_pull.yaml), so the files of session 1 stay as they are.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, List, Optional, Tuple

from ew.vpn import core as K

SESSION = "session2"


def preflight() -> List[str]:
    """Problems that stop the session before it starts; empty = ready. Checks that things EXIST, never opens or prints a credential."""
    import importlib.util
    cfg = K.settings()
    problems: List[str] = []
    try:
        sn = K.servicenow_cfg()
        if not os.environ.get(sn["HEADERS_ENV"]) and not (K.ROOT / sn["HEADERS_SECRET_FILE"]).is_file():
            problems.append(f"ServiceNow headers: neither ${sn['HEADERS_ENV']} nor the secret file named in servicenow.yaml is there")
    except Exception as e:      # noqa: BLE001
        problems.append(f"configs/servicenow.yaml: {type(e).__name__}")
    try:
        K.bigquery_cfg()
    except Exception as e:      # noqa: BLE001
        problems.append(f"configs/bigquery.yaml: {type(e).__name__}")
    for mod in ("google.cloud.bigquery", "google.cloud.bigquery_storage"):
        if importlib.util.find_spec(mod) is None:
            problems.append(f"python module {mod} is missing")
    if K.free_gb() < float(cfg["disk_floor_gb"]) + 1:
        problems.append(f"free disk {K.free_gb():.1f} GB is at the floor of {cfg['disk_floor_gb']} GB")
    return problems


def jobs() -> List[Tuple[str, str, Callable[[], Any]]]:
    from ew.vpn import backfill as BF
    from ew.vpn import checks as CK
    from ew.vpn import snow as SN
    from ew.vpn import users as US
    from ew.vpn import wholefleet as WF
    return [("A", "tickets", lambda: SN.run()), ("B2", "checks", CK.run), ("F", "users_F", US.run), ("G", "check_G", WF.run_g),
            ("E", "wholefleet_E", WF.run), ("Dx", "backfill_Dext", BF.run_dext), ("D2", "backfill_D2", BF.run_d2)]


def summary() -> str:
    import json
    from ew.vpn import bq
    cfg = K.settings()
    st = json.loads((K.ROOT / cfg["status_file"]).read_text()) if (K.ROOT / cfg["status_file"]).exists() else {}
    root = K.ROOT / "data" / "raw" / "orion"
    mans = {"tickets": K.ROOT / cfg["tickets"]["out_root"] / cfg["tickets"]["tag"] / "MANIFEST_tickets.csv", "users_F": root / "backfill_vpn2" / "MANIFEST_users_F.csv",
            "wholefleet_E": root / "backfill_vpn2" / "MANIFEST_wholefleet_E.csv", "backfill_Dext": root / "backfill_vpn2" / "MANIFEST_backfill_Dext.csv",
            "backfill_D2": root / "backfill_vpn2" / "MANIFEST_backfill_D2.csv", "checks": root / "_checks_vpn1" / "MANIFEST_checks.csv", "check_G": root / "backfill_vpn2" / "MANIFEST_check_G.csv"}

    L = ["VPN SESSION 2 SUMMARY", f"{'job':14s} {'state':9s} {'files':>6s} {'rows':>13s} {'GB':>8s}  detail"]
    for name in ("tickets", "checks", "users_F", "check_G", "wholefleet_E", "backfill_Dext", "backfill_D2"):
        s = st.get(name, {})
        t = K.manifest_totals(mans[name])
        n, rows, gb = t["files"], t["rows"], t["gb"]
        detail = "; ".join(f"{k} {s[k]}" for k in ("pulled", "skipped", "failed", "failed_days", "done", "reason") if s.get(k))
        L.append(f"{name:14s} {s.get('state', 'not run'):9s} {n:6d} {rows:13,d} {gb:8.2f}  {detail}")
    billed = bq.billed_total()
    L += [f"BigQuery billed this session: {billed / 1e9:,.1f} GB = ${billed / 1e12 * float(cfg['bigquery']['usd_per_tb']):.2f} (cap {cfg['bigquery']['session_cap_gb']} GB)",
          f"free disk {K.free_gb():.1f} GB (floor {cfg['disk_floor_gb']} GB, spare {cfg['spare_gb']} GB)",
          "next, no network: python -m ew.vpn rebuild-tickets | rebuild-orion | rebuild-users",
          f"logs: {cfg['log_dir']}/ (one log per job), {cfg['log_dir']}/query_log.csv (every dry run and billed query), {cfg['status_file']}"]
    return "\n".join(L)


def run(only: List[str] = None) -> int:
    with K.session_env(SESSION):          # the variable is put back on exit
        return _run(only)


def _run(only: Optional[List[str]]) -> int:
    problems = preflight()
    for p in problems:
        print("PREFLIGHT:", p, flush=True)
    if problems:
        print("STOP: fix the lines above and run the command again (nothing was started)", flush=True)
        return 2
    failed = 0
    for name, status_name, fn in jobs():
        if only and name not in only:
            continue
        t0 = time.time()
        print(f"\n===== job {name} =====", flush=True)
        try:
            res = fn()
            failed += 1 if (res or {}).get("failed") else 0
        except SystemExit as e:
            print(f"job {name} STOPPED: {e}", flush=True)
            K.set_status(status_name, {"state": "stopped", "reason": K.scrub_error(str(e))[:300]})
            failed += 1
        except BaseException as e:      # noqa: BLE001  one job failing must not stop the next
            print(f"job {name} FAILED: {type(e).__name__}", flush=True)
            K.set_status(status_name, {"state": "failed", "reason": K.scrub_error(f"{type(e).__name__}: {str(e)[:300]}")})
            failed += 1
        print(f"job {name} took {(time.time() - t0) / 60:.1f} min", flush=True)
    text = summary()
    print("\n" + text, flush=True)
    p = K.ROOT / K.settings()["log_dir"] / f"SUMMARY_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text + "\n", encoding="utf-8")
    return 1 if failed else 0
