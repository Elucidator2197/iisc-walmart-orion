"""A tiny synthetic 25 Oct-style store: telemetry, registry, tickets, labels and links for ~300 fake PCs.

Written under a temporary EW_DATA_ROOT so frame, folds and provider code run end to end in seconds.
PC names are fake; keys are made with the salted key function as in the real store.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from ew.core.privacy import key as pc_key

METRICS = ["perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util", "mem_pressure", "disk_pct", "disk_free",
           "uptime", "event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count"]


def iso_label(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def write_gate(root: Path, passed: bool = True) -> Path:
    """Write data/_build/data_gate.json under `root` (later layers refuse to start without a passing one)."""
    p = root / "_build" / "data_gate.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"passed": passed, "steps": {"D1": {"passed": passed}}, "fixture": True}))
    return p


def make_store(root: Path, n_pcs: int = 300, seed: int = 0, n_mac: int = 0, first_day: date = date(2025, 12, 1),
               last_day: date = date(2026, 9, 27), last_ticket_week: int = 39) -> Dict[str, object]:
    """Write data/store/{fleet,tickets} under `root` (an EW_DATA_ROOT) and return what was written.

    last_day / last_ticket_week: the defaults stop at the cutoff (W39). The locked-test tests pass 2026-10-21 and 43 so that the synthetic store holds the locked weeks too."""
    rng = np.random.RandomState(seed)
    fleet, tickets = root / "store" / "fleet", root / "store" / "tickets"
    (fleet / "telemetry").mkdir(parents=True, exist_ok=True)
    (tickets / "labels").mkdir(parents=True, exist_ok=True)
    names = [f"fakepc{i:04d}" for i in range(n_pcs)]
    keys = [pc_key(n, "pc") for n in names]
    sparse = set(keys[-10:])                                   # the last 10 PCs report very few days
    reg = pd.DataFrame({
        "pc_key": keys, "host": names, "case_variants": 1, "ambiguous": False,
        "serials": [[f"sn{i:05d}"] for i in range(n_pcs)], "first_day": "2025-12-01", "last_day": "2026-09-27",
        "is_virtual": "No", "model": "HP EliteBook", "manufacturer": "HP", "chassis_type": "Notebook",
        "operating_system": "Windows 11", "names_for_short_host": 1, "exclusion": "in", "in_population": True,
        "country": "US", "device_role_type": "x"})
    if n_mac:                                                   # the first n_mac PCs are Macs (not in the Windows population)
        reg.loc[:n_mac - 1, ["exclusion", "in_population", "operating_system", "manufacturer"]] = ["Mac", False, "macOS", "Apple"]
    reg.to_parquet(fleet / "pcs.parquet", index=False)
    pd.DataFrame({"host": keys, "day": pd.Timestamp("2025-12-01"), "model": "HP EliteBook", "manufacturer": "HP",
                  "chassis_type": "Notebook", "operating_system": "Windows 11"}).to_parquet(fleet / "profile_history.parquet", index=False)

    days = pd.date_range(first_day, last_day, freq="D")
    by_week: Dict[str, list] = {}
    for k in keys:
        if k in sparse:
            sel = days[rng.choice(len(days), 4, replace=False)]
        else:
            sel = days
        v = rng.rand(len(sel), len(METRICS)) * 50
        df = pd.DataFrame(v.astype("float32"), columns=METRICS)
        df.insert(0, "date", sel)
        df.insert(0, "host", k)
        df.insert(0, "pc_key", k)
        df["pulls"] = "fixture"
        df.loc[rng.rand(len(df)) < 0.05, "cpu_queue"] = np.nan
        for w, g in df.groupby(df["date"].map(lambda d: iso_label(d.date()))):
            by_week.setdefault(w, []).append(g)
    for w, parts in by_week.items():
        pd.concat(parts).sort_values(["pc_key", "date"]).to_parquet(fleet / "telemetry" / f"{w}.parquet", index=False)

    # tickets W05..W39: about 6 device-health tickets a week on linked PCs, plus other tickets, a few physical damage
    t_rows, l_rows, k_rows = [], [], []
    num = 1000
    for wk in range(5, last_ticket_week + 1):
        monday = date.fromisocalendar(2026, wk, 1)
        rows = []
        for j in range(30):
            num += 1
            day = monday + timedelta(days=int(rng.randint(0, 7)))
            ts = pd.Timestamp(day) + pd.Timedelta(hours=int(rng.randint(0, 24)))
            dh = j < 6
            pc = keys[int(rng.randint(0, n_pcs - 10))]            # Macs are among the ticketed PCs too
            dmg = j == 29 and wk % 5 == 0
            kind = j % 3                                           # three kinds of device-health ticket, with their own words and fix
            issue = ("Disk / Storage", "Boot / Power", "Hardware Fault")[kind] if dh else "Access / Account"
            fix = ("Disk cleanup", "Restart / power cycle", "Driver / patch update")[kind] if dh else "Unresolved / other"
            words = ("disk space low drive full", "laptop will not boot power off", "keyboard dock monitor hardware fault")[kind] if dh else "password reset account locked"
            rows.append({"number": f"INC{num:07d}", "opened_at_ts": ts, "is_device_health": dh, "issue_type": issue, "resolution": fix,
                         "short_description": f"{words} ticket {num}", "description": f"The user reports: {words}. Details of case {num} in week {wk}.",
                         "resolved_at": str(ts + pd.Timedelta(days=1)), "closed_at": str(ts + pd.Timedelta(days=2)), "assignment_group": f"group{j % 2}",
                         "u_ci_class_name": "Computer", "parent_incident": f"INC{num - 1:07d}" if (j % 6 == 1) else "", "problem_id": ""})
            l_rows.append({"number": f"INC{num:07d}", "label_version": "v4", "issue_type": rows[-1]["issue_type"], "is_device_health": dh,
                           "label_rule": "", "physical_damage": False, "ticket_side_hardware": dh})
            l_rows.append({"number": f"INC{num:07d}", "label_version": "v5", "issue_type": "Physical damage" if dmg else rows[-1]["issue_type"],
                           "is_device_health": dh and not dmg, "label_rule": "physical damage" if dmg else "", "physical_damage": dmg,
                           "ticket_side_hardware": dh})
            linked = j % 6 != 5
            k_rows.append({"number": f"INC{num:07d}", "pc_key_fleet": pc if linked else None, "link_fleet": "full name" if linked else "none"})
        w_label = f"2026-W{wk:02d}"
        pd.DataFrame(rows).to_parquet(tickets / f"{w_label}.parquet", index=False)
        pd.DataFrame([r for r in l_rows if r["number"] in {x["number"] for x in rows}]).to_parquet(tickets / "labels" / f"{w_label}.parquet", index=False)
    pd.DataFrame(k_rows).to_parquet(tickets / "ticket_links.parquet", index=False)
    (fleet / "_build.json").write_text(json.dumps({"fixture": True, "seed": seed}))
    (tickets / "_build.json").write_text(json.dumps({"fixture": True, "seed": seed}))
    write_gate(root)
    return {"keys": keys, "names": names, "sparse": sparse}


def _events_table(rng, have, lam, days) -> pd.DataFrame:
    """Daily event counts of the PCs in `have` for `days` (the rate of each PC is lam[PC])."""
    rows = []
    for k in have:
        c = rng.poisson(lam[k], (len(days), 3))
        rows.append(pd.DataFrame({"pc_key": k, "date": days, "day": days, "all_critical": (c[:, 0] > 2).astype(int) * rng.randint(1, 3, len(days)),
                                  "all_error": c[:, 1], "all_warning": c[:, 2], "all_information": rng.poisson(5, len(days)),
                                  "all_verbose": 0, "all_other_level": 0, "evid_41": rng.poisson(0.05, len(days)),
                                  "evid_507": rng.poisson(lam[k], len(days)), "evid_7026": rng.poisson(0.3, len(days)),
                                  "evid_none": 0}))
    return pd.concat(rows)


def make_system_events(root: Path, keys, share: float = 0.7, seed: int = 1, later_weeks: Tuple[str, ...] = ()) -> Dict[str, object]:
    """A d3_system_events-style extra table for `share` of the PCs (the others have no log data): daily counts per level and event ID.

    The days up to the cutoff are one file named 2026-W20; later_weeks (e.g. ("2026-W40", "2026-W41")) adds one file per week with the days of that week, as the real
    store has (the frozen models read them for the locked test; a contest run never lists them)."""
    rng = np.random.RandomState(seed)
    d = root / "store" / "fleet" / "extra" / "d3_system_events__system_events_daily"
    d.mkdir(parents=True, exist_ok=True)
    have = list(keys[: int(len(keys) * share)])
    days = pd.date_range("2026-03-23", "2026-09-27", freq="D")
    rows, lam = [], {}
    for k in have:
        lam[k] = rng.rand() * 2
        c = rng.poisson(lam[k], (len(days), 3))
        rows.append(pd.DataFrame({"pc_key": k, "date": days, "day": days, "all_critical": (c[:, 0] > 2).astype(int) * rng.randint(1, 3, len(days)),
                                  "all_error": c[:, 1], "all_warning": c[:, 2], "all_information": rng.poisson(5, len(days)),
                                  "all_verbose": 0, "all_other_level": 0, "evid_41": rng.poisson(0.05, len(days)),
                                  "evid_507": rng.poisson(lam[k], len(days)), "evid_7026": rng.poisson(0.3, len(days)),
                                  "evid_none": 0}))
    pd.concat(rows).to_parquet(d / "2026-W20.parquet", index=False)
    later = np.random.RandomState(seed + 1000)
    for wk in later_weeks:
        monday = date.fromisocalendar(int(wk[:4]), int(wk[-2:]), 1)
        _events_table(later, have, lam, pd.date_range(monday, monday + timedelta(days=6), freq="D")).to_parquet(d / f"{wk}.parquet", index=False)
    return {"with_logs": set(have)}
