"""Dry run of the VPN session: NO NETWORK. For every job it prints the exact request or query for one day, the list of days, the expected rows and size (from the local files of the same
tables), the expected run time (from the logs of the earlier pulls) and whether the total fits in the free disk with the spare of configs/vpn_pull.yaml.

Any attempt to open a connection while it runs raises (socket.connect is replaced), and the number of attempts is printed. Company identifiers (the API address, the project and dataset)
are shown as placeholders: the real values are read only by the real run.

  python -m ew.vpn dry-run [--pull-date 2026-10-30] [--free-gb 28]
"""

from __future__ import annotations

import socket
from datetime import date, datetime, time
from typing import Any, Dict, List, Optional

from ew.core import paths
from ew.vpn import backfill as BF
from ew.vpn import checks as CK
from ew.vpn import core as K
from ew.vpn import estimates as E
from ew.vpn import snow as SN

PLACEHOLDER_DS = "<SOURCE_DATASET>"
LOGS = {"fleet_uniform": K.ROOT / "_archive" / "runs" / "2026-10-23_pull" / "pull.log"}
SCAN_GB_EARLIER = {   # dry runs of the 22-24 Oct pulls (the views are unpartitioned: the scan does not depend on the dates)
    "battery_daily_detail": 10.1, "hygiene_checks_daily_summary": 44.2, "device_performance_daily_summary": 7.8,
    "device_drivers_daily_detail": 535.0, "installed_application_daily_detail": 1768.0}


class NoNetwork:
    """Context manager: counts and refuses connection attempts."""

    def __enter__(self):
        self.calls = 0
        self._orig = socket.socket.connect

        def refuse(sock, *a, **k):
            self.calls += 1
            raise OSError("dry run: no network")
        socket.socket.connect = refuse
        return self

    def __exit__(self, *exc):
        socket.socket.connect = self._orig


def _h(v: float) -> str:
    return f"{v:.1f} h" if v >= 1 else f"{v * 60:.0f} min"


def _range(lo: float, hi: float) -> str:
    return f"{_h(lo)} to {_h(hi)}"


def plan_a(pull_date: date, cfg: Dict[str, Any], lines: List[str]) -> Dict[str, float]:
    t, est = cfg["tickets"], cfg["estimates"]
    started = datetime.combine(pull_date, time(9, 0))
    days = SN.plan_days(t["start"], started)
    weeks = [f"2026-W{w:02d}" for w in range(35, 43)]
    store = paths.get_ticket_store()
    wd = E.ticket_rows_per_weekday(store, weeks)
    bpr = E.ticket_bytes_per_row(K.ROOT / "data" / "raw" / "snow" / "incidents" / "2026-W42", store, "2026-W42")
    rows = sum(wd.get(d.weekday(), 0.0) * (0.5 if partial else 1.0) for d, partial, _ in days)
    lo, hi = E.hours(rows, tuple(est["snow_rows_per_second"]))
    sn_page = K.servicenow_cfg().get("PAGE_SIZE", 250)
    d0, p, c = days[0]
    lines += ["", "== A. TICKETS (ServiceNow incident list API, day by day on sys_created_on) ==",
              f"  request   GET <LIST_URL from configs/servicenow.yaml> with headers from the credential source named in it (not read in a dry run)",
              f"  one day   filter = {SN.day_filter(d0, None, t['order'])}",
              f"            date_filter = {t['date_filter']}; offset = 0, {sn_page}, 2 x {sn_page}, ...; limit = {sn_page}; retries per page = {t['retries']} (back-off min(90, 3 * 2**n) s); workers = {t['workers']}",
              f"  last day  {days[-1][0]} is PARTIAL: filter ends at the moment the job starts ({days[-1][2] or 'cutoff = job start'}); the day is pulled again by the next run",
              f"  days      {len(days)} days, {days[0][0]} .. {days[-1][0]} (pull date assumed {pull_date}); output data/raw/snow/{t['tag']}/<day>.jsonl.gz, MANIFEST_tickets.csv",
              f"  expected  about {rows:,.0f} rows (mean tickets per weekday of W35-W42 from the local store: " + ", ".join(f"{'MTWTFSS'[k]} {v:,.0f}" for k, v in sorted(wd.items())) + ")",
              f"  size      about {rows * bpr / 1e9:.2f} GB compressed ({bpr:.0f} bytes per ticket in the local W42 files)",
              f"  run time  {_range(lo, hi)} ({est['snow_rows_per_second'][0]}-{est['snow_rows_per_second'][1]} rows/s: 22 Oct pull 395k rows in 46 min with 6 workers; D3 W22 100k rows in 7.5 min with 7 workers)",
              f"  top-up    same command with --topup: start {t['topup_start']}, tag {t['topup_tag']} (about 8 Nov)"]
    return {"gb": rows * bpr / 1e9, "lo_h": lo, "hi_h": hi, "rows": rows}


def plan_b(cfg: Dict[str, Any], lines: List[str]) -> Dict[str, float]:
    c, est = cfg["checks"], cfg["estimates"]
    host = cfg["bigquery"]["host"]
    n_tables = len([p for p in (E.RAW).iterdir() if p.is_dir() and not p.name.startswith("_")])
    q_lo = 3 + 2 + n_tables + 4
    q_hi = 3 + 6 + n_tables + c["max_user_tables"]
    lo, hi = q_lo * est["b_seconds_per_query"][0] / 3600, q_hi * est["b_seconds_per_query"][1] / 3600
    lines += ["", "== B. SOURCE CHECKS (BigQuery, counts only; the project and dataset are placeholders here) ==",
              f"  dry run of every query first; a check whose dry run is over its share of the {c['b_cap_gb']} GB cap for B is skipped and logged; each check writes data/raw/orion/_checks_vpn1/*.csv",
              "", f"  setup     {CK.sql_columns(PLACEHOLDER_DS)}", f"            {CK.sql_tables(PLACEHOLDER_DS)}  (as the first query; free)",
              "", "  B1 one query (parameters from_day, to_day = " + f"{c['from_day']} .. {c['to_day']}):", CK.sql_b1(PLACEHOLDER_DS, c["perf_category_table"], c["fleet_table"], host),
              "", "  B2 one query per candidate load-time column of " + ", ".join(c["delay_tables"]) + f" (candidates are found in INFORMATION_SCHEMA by the name pattern {c['delay_column_pattern']!r}; the {c['delay_days']} last full days); template with <time column>:",
              CK.sql_b2(PLACEHOLDER_DS, c["delay_tables"][0], "<time column>", "TIMESTAMP"),
              "", f"  B3 one query per table that has computer_name and load_date (about {n_tables} tables, found in INFORMATION_SCHEMA; the fleet table first), cheapest scan first; template:", CK.sql_b3(PLACEHOLDER_DS, "<table>", host),
              "", f"  B4 one query per user-like column (name pattern {c['user_column_pattern']!r}; at most {c['max_user_tables']}), the last {c['user_window_days']} days; counts only; template:", CK.sql_b4(PLACEHOLDER_DS, "<table>", "<user column>", host),
              "", "  B5 ServiceNow computer configuration table, no BigQuery: three counts through the same API address and headers as job A (limit 1), endpoints tried in this order until one answers:",
              *[f"     {e['style']}: " + (f"GET <address of the API>{e['path'].format(table=c['b5']['table'])}" if "path" in e else "GET the incident list endpoint with 'incident' replaced by the table") for e in c["b5"]["endpoints"]],
              *[f"     count '{q['count']}': query {q['query'] or '(none)'}" for q in CK.b5_queries(c["b5"])],
              f"     written to data/raw/orion/_checks_vpn1/B5.csv (count, query, endpoint, http_status, value, note); a table or field that is not allowed is written as such and B goes on",
              "", f"  expected  about {q_lo}-{q_hi} queries (+ 3-6 ServiceNow requests for B5); scan: not known without a dry run (columns computer_name and load_date only; the cap is {c['b_cap_gb']} GB, $ {c['b_cap_gb'] / 1e3 * cfg['bigquery']['usd_per_tb']:.2f} at most)",
              f"  run time  {_range(lo, hi)} ({est['b_seconds_per_query'][0]}-{est['b_seconds_per_query'][1]} s per query)"]
    return {"lo_h": lo, "hi_h": hi}


def plan_c(cfg: Dict[str, Any], free_gb: float, lines: List[str]) -> Dict[str, Any]:
    b, est = cfg["backfill"], cfg["estimates"]
    days = K.days_between(b["from_day"], b["to_day"])
    order = list(b["c_tables"])
    sizes = BF.c_sizes_gb(order, len(days), b["c_local_copy"])
    plan = E.plan_tables(free_gb, float(cfg["spare_gb"]), sizes, order, list(b["c_priority_if_short_of_disk"]))
    lines += ["", "== C. ORION BACK-FILL: battery health, disk SMART, device performance daily summary (only if B3 says the source holds the weeks) ==",
              f"  range     {b['from_day']} .. {b['to_day']} ({len(days)} days, first {days[0]}, last {days[-1]}); one query per table, rows split by day into data/raw/orion/backfill_vpn1/<table>/<day>.jsonl.gz"]
    tot_lo = tot_hi = 0.0
    for t in order:
        r = E.local_rate(t, b["c_local_copy"])
        cols = E.local_columns(t, b["c_local_copy"])
        rows = r["rows_per_day"] * len(days)
        lo, hi = E.hours(rows, tuple(est["bq_stream_rows_per_second"]))
        lo += est["bq_query_minutes"][0] / 60
        hi += est["bq_query_minutes"][1] / 60
        lg = E.parse_pull_logs(LOGS["fleet_uniform"], t)
        lines += [f"  {t}", f"    query    {BF.sql_c(PLACEHOLDER_DS, t, cols)}   (from_day = {b['from_day']}, to_day = {b['to_day']}); one day = the rows with load_date = that day of the same result",
                  f"    columns  {len(cols)}: {', '.join(cols)}   (those of the local fleet_uniform copy)",
                  f"    expected {rows:,.0f} rows, {sizes[t]:.2f} GB compressed ({r['rows_per_day']:,.0f} rows/day and {r['bytes_per_row']:.1f} bytes/row in the local copy); scan {SCAN_GB_EARLIER[t]:.1f} GB = ${SCAN_GB_EARLIER[t] / 1e3 * cfg['bigquery']['usd_per_tb']:.2f} (earlier dry run)",
                  f"    run time {_range(lo, hi)}" + (f" (23 Oct log: {lg['rows']:,} rows in {lg['seconds'] / 60:.1f} min = {lg['rows_per_second']:,.0f} rows/s)" if lg else "")]
        tot_lo += lo
        tot_hi += hi
    lines += [f"  disk      free {free_gb:.1f} GB, spare {cfg['spare_gb']:.0f} GB, room {free_gb - cfg['spare_gb']:.1f} GB; all three need {sum(sizes.values()):.2f} GB: pull {plan['pull']}"
              + (f"; skipped {list(plan['skipped'])}: {plan['reason']}" if plan["skipped"] else f" ({plan['reason']})")]
    return {"gb": sum(sizes[t] for t in plan["pull"]), "lo_h": tot_lo, "hi_h": tot_hi, "plan": plan, "scan_gb": sum(SCAN_GB_EARLIER[t] for t in plan["pull"])}


def plan_d(cfg: Dict[str, Any], free_gb: float, lines: List[str]) -> Dict[str, Any]:
    b, est = cfg["backfill"], cfg["estimates"]
    days = K.days_between(b["from_day"], b["to_day"])
    weeks = sorted({K.iso_week(d) for d in days})
    tabs = b["d_tables"]
    e = {tabs[t]["label"]: BF.d_estimates(tabs[t]["label"], len(weeks), len(days)) for t in tabs}
    room = free_gb - float(cfg["spare_gb"])
    choice = E.choose_snapshots(room, sum(v["fixed_gb"] for v in e.values()), sum(v["per_snapshot_gb"] for v in e.values()), list(b["d_snapshot_dates_priority"]))
    lines += ["", "== D. DRIVER AND APPLICATION HISTORY (only if B3 shows weekly history before 25 Jul) ==",
              f"  range     {b['from_day']} .. {b['to_day']} ({len(days)} days, {len(weeks)} ISO weeks {weeks[0]}..{weeks[-1]}); per table one combined query (top-{b['d_top_n']} names T, weekly presence P, daily version changes C, snapshots S of the pairs on >= {b['d_pop_min_pcs']} PCs)",
              f"  output    data/raw/orion/backfill_vpn1/<table>/{{top_names,presence,changes,snapshots}}.jsonl.gz",
              f"  disk      presence + changes {sum(v['fixed_gb'] for v in e.values()):.2f} GB, one full snapshot date {sum(v['per_snapshot_gb'] for v in e.values()):.2f} GB (both tables; local fleet_names tables: 3 dates = 146.6 M app rows, 30.9 M driver rows); "
              f"free {free_gb:.1f} GB, room {room:.1f} GB: {choice['reason']}; snapshot dates {choice['dates'] or 'none'} (priority list in configs/vpn_pull.yaml)"]
    tot_lo = tot_hi = 0.0
    scan = 0.0
    first_done = False
    for t, spec in tabs.items():
        sql = BF.combined_sql(PLACEHOLDER_DS, cfg["bigquery"]["host"], t, spec["name"], spec["version"], b["from_day"], b["to_day"], weeks[0], weeks[-1], choice["dates"], int(b["d_top_n"]), int(b["d_pop_min_pcs"]))
        rows = e[spec["label"]]["fixed_gb"] * 1e9 / 20 + len(choice["dates"]) * e[spec["label"]]["per_snapshot_gb"] * 1e9 / 20
        lo, hi = E.hours(rows, tuple(est["bq_stream_rows_per_second"]))
        lo += est["bq_big_query_minutes"][0] / 60
        hi += est["bq_big_query_minutes"][1] / 60
        tot_lo += lo
        tot_hi += hi
        scan += SCAN_GB_EARLIER[t]
        first = not first_done
        first_done = True
        lines += [f"  {t}: scan {SCAN_GB_EARLIER[t]:,.0f} GB = ${SCAN_GB_EARLIER[t] / 1e3 * cfg['bigquery']['usd_per_tb']:.2f} (22 Oct dry run); run time {_range(lo, hi)}; "
                  + ("query:" if first else f"the same query with table {t}, name column {spec['name']}, version column {spec['version']}")]
        if first:
            lines.append(sql)
    gb = sum(v["fixed_gb"] for v in e.values()) + len(choice["dates"]) * sum(v["per_snapshot_gb"] for v in e.values())
    need = float(cfg["spare_gb"]) + sum(v["fixed_gb"] for v in e.values())
    lines.append(f"  to run D at this size the free disk before D must be at least {need:.1f} GB (presence + changes, spare {cfg['spare_gb']:.0f} GB) and {need + sum(v['per_snapshot_gb'] for v in e.values()):.1f} GB for one snapshot date; "
                 f"the job is limited to {len(b['d_snapshot_dates_priority'])} snapshot date(s) ({len(b['d_snapshot_dates_priority']) * sum(v['per_snapshot_gb'] for v in e.values()):.1f} GB for both tables)")
    return {"gb": gb if choice["run"] else 0.0, "lo_h": tot_lo, "hi_h": tot_hi, "choice": choice, "scan_gb": scan}


def dry_run(pull_date: Optional[date] = None, free_gb: Optional[float] = None) -> str:
    cfg = K.settings()
    pull_date = pull_date or date(2026, 10, 30)
    free = K.free_gb() if free_gb is None else free_gb
    lines = [f"DRY RUN, no network. Pull date assumed {pull_date}; free disk {free:.1f} GB; disk floor {cfg['disk_floor_gb']} GB; spare for C and D {cfg['spare_gb']:.0f} GB"]
    with NoNetwork() as nn:
        a = plan_a(pull_date, cfg, lines)
        b = plan_b(cfg, lines)
        c = plan_c(cfg, free - a["gb"], lines)
        d = plan_d(cfg, free - a["gb"] - c["gb"], lines)
        scan_gb = c["scan_gb"] + (d["scan_gb"] if d["gb"] else 0.0)
    total_gb = a["gb"] + c["gb"] + d["gb"]
    lo = a["lo_h"] + b["lo_h"] + c["lo_h"] + (d["lo_h"] if d["gb"] else 0)
    hi = a["hi_h"] + b["hi_h"] + c["hi_h"] + (d["hi_h"] if d["gb"] else 0)
    cost = scan_gb / 1e3 * cfg["bigquery"]["usd_per_tb"]
    f0 = free
    f_a, f_b, f_c, f_d = f0 - a["gb"], f0 - a["gb"] - 0.001, f0 - a["gb"] - c["gb"], f0 - a["gb"] - c["gb"] - d["gb"]
    spare = float(cfg["spare_gb"])
    lines += ["", "== DISK, job by job (free disk at the start " + f"{f0:.1f} GB; floor {cfg['disk_floor_gb']} GB; spare {spare:.0f} GB applies to C and D) ==",
              f"  {'job':4s} {'disk use':>9s} {'free after':>11s}  check",
              f"  A    {a['gb']:8.2f}G {f_a:10.1f}G  stays above the floor: {'yes' if f_a >= cfg['disk_floor_gb'] else 'NO'}",
              f"  B    {0.001:8.3f}G {f_b:10.1f}G  CSV files only",
              f"  C    {c['gb']:8.2f}G {f_c:10.1f}G  needs {c['gb'] + spare:.1f} G free before it, has {f_b:.1f} G: {'fits' if f_b >= c['gb'] + spare else 'cut to ' + str(c['plan']['pull'])}",
              f"  D    {d['gb']:8.2f}G {f_d:10.1f}G  " + (f"needs {d['gb'] + spare:.1f} G free before it, has {f_c:.1f} G: {'fits' if f_c >= d['gb'] + spare else 'does not fit'}" if d["gb"] else f"does not run: {d['choice']['reason']}")]
    lines += ["", "== TOTAL ==",
              f"  to disk   A {a['gb']:.2f} GB + C {c['gb']:.2f} GB + D {d['gb']:.2f} GB = {total_gb:.2f} GB; free after {free - total_gb:.1f} GB (floor {cfg['disk_floor_gb']} GB, spare {cfg['spare_gb']:.0f} GB for C and D: "
              f"{'fits' if free - total_gb >= cfg['spare_gb'] else 'does NOT fit; the jobs above were cut to what fits'})",
              f"  BigQuery  scan of C and D {scan_gb:,.0f} GB = ${cost:.2f} (+ B at most {cfg['checks']['b_cap_gb']} GB = ${cfg['checks']['b_cap_gb'] / 1e3 * cfg['bigquery']['usd_per_tb']:.2f}); session cap {cfg['bigquery']['session_cap_gb']} GB",
              f"  run time  {_range(lo, hi)} in all (A {_range(a['lo_h'], a['hi_h'])}; B {_range(b['lo_h'], b['hi_h'])}; C {_range(c['lo_h'], c['hi_h'])}" + (f"; D {_range(d['lo_h'], d['hi_h'])})" if d["gb"] else "; D not run at this disk)"),
              f"  network   {nn.calls} connection attempts during this dry run"]
    return "\n".join(lines)
