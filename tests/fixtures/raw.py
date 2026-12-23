"""A tiny synthetic raw tree (data/raw layout) for the build tests: Orion core tables and ServiceNow incidents."""

from __future__ import annotations

import gzip
import json

import pandas as pd
from pathlib import Path
from typing import Dict, List

from ew.core import config

ING = config.load_section("data")["ingest"]
METRICS = config.load_section("data")["readings"]["METRICS"]


def _write(path: Path, rows: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def make_raw(root: Path) -> Dict[str, object]:
    """Write raw/orion and raw/snow under `root`. Two uniform weeks (2026-W31, W32) for 3 PCs, one core week (W30)."""
    orion, snow = root / "orion", root / "snow"
    pcs = ["fixa0001.corp.example", "FIXB0002", "fixc0003"]
    # ---- uniform weeks: the four core tables + device detail
    for wk, days in (("2026-W31", ["2026-07-27", "2026-07-28"]), ("2026-W32", ["2026-08-03"])):
        perf, det, ev, cr = [], [], [], []
        for i, name in enumerate(pcs):
            for d in days:
                perf.append({"computer_name": name, "load_date": d + "T00:00:00", "performance_overall_score": "90",
                             "avg_cpu_utilization": "less than 5" if i == 0 else "10-20", "avg_cpu_kernel_utilization": "n/a",
                             "avg_cpu_queue_length": "1.5", "avg_memory_utilization": "50", "memory_pressure_avg": "3"})
                det.append({"computer_name": name, "load_date": d + "T00:00:00", "disk_used_percent": "60",
                            "disk_free_space_gb": "100", "device_uptime_days": "4", "serial_number": f"SN{i}",
                            "is_virtual": "No", "model": "HP", "manufacturer": "HP", "chassis_type": "Notebook",
                            "operating_system": "Windows 11"})
                ev.append({"computer_name": name, "load_date": d + "T00:00:00", "event_category": "netlat", "event_match_count": "4"})
                ev.append({"computer_name": name, "load_date": d + "T00:00:00", "event_category": "mem", "event_match_count": "2"})
                cr.append({"computer_name": name, "load_date": d + "T00:00:00", "process_name": "app.exe", "crash_count": "1"})
                cr.append({"computer_name": name, "load_date": d + "T00:00:00", "process_name": "other.exe", "crash_count": "2"})
        for table, rows in (("device_performance_daily_summary", perf), ("device_daily_detail", det),
                            ("device_performance_event_daily_summary", ev), ("application_crash_daily_log", cr)):
            _write(orion / table / wk / "fleet_uniform.jsonl.gz", rows)
    # a Mac and a VM in the details of W31, to test exclusions
    det = [{"computer_name": "macd0004", "load_date": "2026-07-27T00:00:00", "serial_number": "SN9", "is_virtual": "No", "model": "MacBook",
            "manufacturer": "Apple", "chassis_type": "Notebook", "operating_system": "macOS"},
           {"computer_name": "vme0005", "load_date": "2026-07-27T00:00:00", "serial_number": "SN8", "is_virtual": "Yes", "model": "VM",
            "manufacturer": "VMware", "chassis_type": "Virtual", "operating_system": "Windows 11"}]
    p = orion / "device_daily_detail" / "2026-W31" / "fleet_uniform.jsonl.gz"
    with gzip.open(p, "at", encoding="utf-8") as f:
        for r in det:
            f.write(json.dumps(r) + "\n")
    # ---- core_readings_daily: week folder W30 holds days of W30 and one of W31; two pulls give the same PC-day with different values
    def core(name, day, **vals):
        r = {"computer_name": name, "load_date": day + "T00:00:00", **{m: "1" for m in METRICS}}
        r.update({k: str(v) for k, v in vals.items()})
        return r
    _write(orion / "core_readings_daily" / "2026-W30" / "pull_a.jsonl.gz",
           [core("fixa0001", "2026-07-20", cpu_util=10), core("fixa0001", "2026-07-21", cpu_util=20),
            core("fixc0003.corp.example", "2026-07-20", cpu_util=5), core("fixa0001", "2026-07-27", cpu_util=7)])
    _write(orion / "core_readings_daily" / "2026-W30" / "pull_b.jsonl.gz",
           [core("FIXA0001", "2026-07-20", cpu_util=30), core("oldpc0006", "2026-07-21", cpu_util=9)])
    # ---- ServiceNow: weekly pull, a re-pull of one ticket, a gap-day copy, a refresh file with an old ticket
    def inc(num, opened, desc, **kw):
        return {"number": num, "opened_at": opened, "short_description": desc, "description": desc, "category": "Hardware",
                "subcategory": "", "close_notes": kw.pop("close_notes", ""), "close_code": "", "work_notes": "",
                "cmdb_ci": kw.pop("ci", ""), "u_serial_number": kw.pop("sn", ""), "state": "Closed", **kw}
    w = snow / "incidents" / "2026-W31"
    _write(w / "snow_weekly_a.jsonl.gz", [inc("INC1", "2026-07-28 10:00:00", "laptop is slow", ci="fixa0001"),
                                           inc("INC2", "2026-07-29 10:00:00", "cannot reset password", sn="SN1"),
                                           inc("INC3", "2026-08-03 09:00:00", "disk full on c: drive", ci="fixb0002")])
    _write(w / "snow_gap_days_x.jsonl.gz", [inc("INC1", "2026-07-28 10:00:00", "OLD COPY gap day: laptop is slow", ci="fixa0001")])
    _write(w / "snow_repull_D3_x.jsonl.gz", [inc("INC2", "2026-07-29 10:00:00", "cannot reset password (re-pulled)", sn="SN1")])
    _write(w / "snow_refresh_x.jsonl.gz", [inc("INC4", "2026-07-01 10:00:00", "refresh copy of an old ticket"),
                                           inc("INC5", "2026-08-01 10:00:00", "blue screen crash", ci="fixc0003")])
    return {"pcs": pcs}


def make_event_text(root: Path, hosts, seed: int = 2) -> Dict[str, object]:
    """Raw system_events_daily_log files: text for `hosts` from 2026-07-27 in the pull option_a, a ticket-selected pull (new_pcs) for
    other hosts, and rows after the frame cut-off in oct_extend. Messages carry changing GUIDs, numbers and hex codes."""
    import random
    rnd = random.Random(seed)
    base = root / "orion" / "system_events_daily_log"
    types = [("Microsoft-Windows-StorDiag", "507", "Completing a failed non-ReadWrite SCSI SRB request on {guid} code {hex}"),
             ("Microsoft-Windows-Kernel-Power", "41", "The system has rebooted without cleanly shutting down, bugcheck {num}"),
             ("Microsoft-Windows-WindowsUpdateClient", "20", "Installation Failure: Windows failed to install update KB{num}")]

    def row(host, day, hour):
        src, eid, tmpl = types[rnd.randrange(len(types))]
        msg = tmpl.format(guid="{" + "-".join(f"{rnd.getrandbits(n * 4):0{n}x}" for n in (8, 4, 4, 4, 12)) + "}", hex=hex(rnd.getrandbits(24)), num=rnd.randrange(100000))
        return {"computer_name": host.upper(), "load_date": day, "time_created": f"{day} {hour:02d}:10:00", "log_name": "System",
                "level": "Critical" if eid == "41" else "Error", "source": src, "event_id": eid, "message": msg}
    days = pd.date_range("2026-07-27", "2026-09-27", freq="D").strftime("%Y-%m-%d").tolist()
    main = [row(h, d, hr) for h in hosts for d in days for hr in rnd.sample(range(24), 2)]
    _write(base / "2026-W35" / "option_a.jsonl.gz", main)
    extra_host = "ticketpc9999"
    _write(base / "2026-W36" / "new_pcs.jsonl.gz", [row(extra_host, d, 3) for d in days[:20]])
    _write(base / "2026-W41" / "oct_extend.jsonl.gz", [row(h, "2026-10-12", 5) for h in hosts[:5]])
    return {"hosts": list(hosts), "ticket_selected_host": extra_host}
