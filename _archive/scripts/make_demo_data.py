#!/usr/bin/env python3
"""B7 - Synthetic demo dataset in the raw Orion + ServiceNow JSONL format, so the full pipeline and the dashboard
run without company data.

  ~300 PCs (half with tickets, half clean controls, a few VMs), 60 days of daily telemetry (four Orion tables, with
  the real quirks: range buckets such as "1-4", units such as "C: 64%", missing days), and 2,000 ServiceNow tickets
  (about a third on the demo PCs, the rest on other CIs). Device-health tickets are preceded by a slow drift in the
  matching metrics (disk filling up, crashes, CPU queue, events), so the model has something to learn. Every value
  is random: no real device, user or ticket appears.

Usage:
  python3 scripts/make_demo_data.py                 # writes demo/ (ORION_HOME for the demo)
  ORION_HOME=demo python3 run_pipeline.py --refresh
  ORION_HOME=demo streamlit run app/dashboard/app.py
"""

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SEED = 7
DAYS = pd.date_range("2026-07-20", periods=60, freq="D")           # labels end 13 Sep (config.LABEL_END)
TICKET_START = pd.Timestamp("2026-08-12")
N_TICKET_PCS, N_CONTROLS, N_VM, N_TICKETS = 150, 140, 10, 2000
DRIFT = 0.3   # strength of the pre-ticket drift (1 = obvious); low so the demo model is realistic, not perfect
MODELS = [("Latitude 5440", "Dell Inc.", "Laptop", 0.6), ("OptiPlex 7010", "Dell Inc.", "Desktop", 1.6),
          ("EliteBook 840 G9", "HP", "Laptop", 1.0), ("ThinkCentre M70q", "Lenovo", "Desktop", 0.8),
          ("Precision 3660", "Dell Inc.", "Desktop", 1.2), ("Surface Laptop 5", "Microsoft Corporation", "Laptop", 0.9)]
OSES = [("Microsoft Windows 11 Enterprise", "10.0.22631"), ("Microsoft Windows 10 Enterprise", "10.0.19045")]
GROUPS = ["Demo - Desktop Support", "Demo - Service Desk", "Demo - Field Services", "Demo - Network Ops",
          "Demo - Identity & Access", "Demo - App Support"]
# issue -> (titles, descriptions, resolution notes, assignment group, category, metric drift)
HEALTH = {
    "disk": (["Low disk space on C drive", "C drive full, cannot save files", "Disk space warning on laptop"],
             ["User reports the hard drive is almost full and apps fail to save."],
             ["Resolution: disk cleanup done, deleted temp files and freed space.",
              "Action taken: cleared temp files, disk space freed."], 0, "Hardware", "disk"),
    "crash": (["PC freezing and blue screen", "Laptop crashes several times a day", "Computer not responding"],
              ["Device freezes and shows a blue screen, unsaved work lost."],
              ["Resolution: driver update applied, BIOS firmware updated.",
               "Resolution: reimaged the device, rebuild completed."], 0, "Hardware", "crash"),
    "slow": (["Computer very slow", "High CPU and slowness on PC", "Laptop sluggish, memory full"],
             ["Applications take minutes to open, CPU at 100 percent."],
             ["Resolution: restart and power cycle resolved the slowness.",
              "Resolution: reboot cleared it, user confirmed."], 0, "Hardware", "slow"),
    "boot": (["PC won't boot", "Laptop will not power on", "Device shuts down randomly"],
             ["Device does not start after the morning power on."],
             ["Resolution: replaced the battery, hardware repaired.",
              "Resolution: motherboard replaced by depot, new unit shipped."], 2, "Hardware", "boot"),
    "fault": (["Fan noise and overheating", "Hardware fault reported by diagnostics", "Laptop overheating"],
              ["Fan is loud and the device gets very hot, thermal warnings."],
              ["Resolution: fan replaced, hardware repaired.", "Resolution: RMA raised, unit swapped."], 2,
              "Hardware", "fault"),
}
OTHER = {
    "outlook": (["Outlook not opening", "Teams application keeps closing", "Need software install"],
                ["Application error message when starting."],
                ["Resolution: reinstalled the application, profile configured.",
                 "Resolution: cleared cache and reinstalled Office."], 5, "Software"),
    "access": (["Password reset needed", "Account locked out", "MFA enrollment issue"],
               ["User cannot log in, account locked."],
               ["Resolution: reset password and unlocked the account.", "Resolution: MFA enroll completed."], 4,
               "Access"),
    "network": (["No wifi connection", "Network drops every hour", "VPN connectivity problem"],
                ["Network connectivity is lost intermittently."],
                ["Resolution: switch port reset, pc is online.", "Resolution: DNS settings fixed, back online."], 3,
                "Network"),
    "howto": (["How to map a shared drive", "Question about printer setup", "Request for guidance"],
              ["User needs help with a setting."],
              ["Resolution: guided the user, no issue found.", "Resolution: advised the user, working as designed."],
              1, "Inquiry / Help"),
}
OTHER_CI = ["Business Application", "POS Register", "Self-Checkout", "Unverified CI"]


def bucket(v):
    """Orion reports small counts as range buckets."""
    if v <= 0:
        return "0"
    if v < 5:
        return "1-4"
    if v < 20:
        return "5-19"
    if v < 100:
        return "20-99"
    return "100-199"


def make_devices(rng):
    n = N_TICKET_PCS + N_CONTROLS + N_VM
    hosts = [f"demo{i:04d}" for i in range(n)]
    risk = np.array([m[3] for m in MODELS])
    mi = rng.choice(len(MODELS), n, p=np.ones(len(MODELS)) / len(MODELS))
    dev = pd.DataFrame({"host": hosts, "model_i": mi, "risk": risk[mi] * rng.lognormal(0, 0.4, n),
                        "os_i": rng.choice(2, n, p=[0.7, 0.3]), "virtual": [False] * (n - N_VM) + [True] * N_VM,
                        "serial": [f"SN{rng.integers(10**7, 10**8)}" for _ in range(n)]})
    dev["pool"] = ["ticket"] * N_TICKET_PCS + ["control"] * N_CONTROLS + ["control"] * N_VM
    return dev


def make_tickets(rng, dev):
    """Device-health tickets on high-risk ticket PCs, other tickets on the rest and on other CIs."""
    rows = []
    tpc = dev[dev["pool"] == "ticket"]
    p = tpc["risk"] / tpc["risk"].sum()
    health_keys, other_keys = list(HEALTH), list(OTHER)
    span = (DAYS[-1] - TICKET_START).days
    n_pc = int(N_TICKETS * 0.33)
    for i in range(N_TICKETS):
        on_pc = i < n_pc
        host = rng.choice(tpc["host"], p=p) if on_pc else ""
        hw = on_pc and rng.random() < 0.45
        kind = rng.choice(health_keys) if hw else rng.choice(other_keys)
        spec = HEALTH[kind] if hw else OTHER[kind]
        opened = TICKET_START + pd.Timedelta(days=float(rng.uniform(0, span)))
        rows.append({"host": host, "hw": hw, "kind": kind, "opened": opened, "spec": spec})
    t = pd.DataFrame(rows).sort_values("opened").reset_index(drop=True)
    # each PC files its first device-health ticket at most once per 10 days (simpler drift story)
    return t


def drift_plan(t):
    """host -> list of (ticket day, kind): metrics drift over the 10 days before each device-health ticket."""
    plan = {}
    for r in t[t["hw"]].itertuples():
        plan.setdefault(r.host, []).append((r.opened.normalize(), r.kind))
    return plan


def telemetry(rng, dev, plan, out):
    perf, detail, events, crashes = [], [], [], []
    for d in dev.itertuples():
        m = MODELS[d.model_i]
        os_name, os_ver = OSES[d.os_i]
        disk0 = rng.uniform(35, 70)
        base = {"cpu": rng.uniform(10, 35), "mem": rng.uniform(40, 70), "queue": rng.uniform(0.5, 2)}
        uptime = rng.integers(0, 10)
        for day in DAYS:
            if rng.random() < 0.08:          # missing day
                continue
            drift = {"disk": 0.0, "crash": 0.0, "slow": 0.0, "boot": 0.0, "fault": 0.0}
            for tday, kind in plan.get(d.host, []):
                lead = (tday - day).days
                if 0 <= lead <= 12:
                    drift[kind] = max(drift[kind], DRIFT * (12 - lead) / 12 * rng.uniform(0.3, 1.7))
            disk = min(99.0, disk0 + 0.15 * (day - DAYS[0]).days * d.risk / 2 + 25 * drift["disk"]
                       + rng.normal(0, 2))
            uptime = 0 if (rng.random() < 0.12 + 0.3 * drift["boot"]) else uptime + 1
            cpu = np.clip(base["cpu"] + 30 * drift["slow"] + rng.normal(0, 5), 1, 100)
            mem = np.clip(base["mem"] + 20 * drift["slow"] + rng.normal(0, 5), 5, 100)
            queue = max(0.0, base["queue"] + 4 * drift["slow"] + rng.normal(0, 0.5))
            score = np.clip(85 - 0.4 * cpu - 15 * drift["slow"] - 10 * drift["crash"] - 8 * drift["fault"]
                            + rng.normal(0, 4), 5, 100)
            day_s = f"{day:%Y-%m-%d} 06:00:00"
            perf.append({"computer_name": f"{d.host}.demo.local", "load_date": day_s,
                         "performance_overall_score": round(float(score), 1),
                         "avg_cpu_utilization": f"{cpu:.0f}%", "avg_cpu_kernel_utilization": round(cpu / 4, 1),
                         "avg_cpu_queue_length": round(queue, 2), "avg_memory_utilization": f"{mem:.0f}%",
                         "memory_pressure_avg": round(float(mem / 100 + rng.normal(0, 0.05)), 3)})
            detail.append({"computer_name": f"{d.host}.demo.local", "load_date": day_s,
                           "disk_used_percent": f"C: {disk:.0f}%",
                           "disk_free_space_gb": f"{max(1.0, 256 * (1 - disk / 100)):.0f} GB",
                           "device_uptime_days": int(uptime), "model": m[0], "manufacturer": m[1],
                           "chassis_type": "Virtual" if d.virtual else m[2], "operating_system": os_name,
                           "os_version": os_ver, "is_virtual": "Yes" if d.virtual else "No", "country": "Demo",
                           "serial_number": d.serial, "ram_gb": "16 GB", "reboot_required": "No"})
            for cat, lam in (("NetLat", 1.0), ("AppCrash", 0.5 + 6 * drift["crash"]), ("Mem", 0.5 + 5 * drift["slow"]),
                             ("NetOutage", 0.2 + 3 * drift["fault"])):
                v = rng.poisson(lam * (0.5 + d.risk / 2))
                if v:
                    events.append({"computer_name": f"{d.host}.demo.local", "load_date": day_s,
                                   "event_category": cat, "event_match_count": bucket(v)})
            c = rng.poisson(0.3 + 4 * drift["crash"] + 1.5 * drift["boot"])
            if c:
                crashes.append({"computer_name": f"{d.host}.demo.local", "load_date": day_s,
                                "process_name": rng.choice(["explorer.exe", "outlook.exe", "teams.exe", "chrome.exe"]),
                                "crash_count": int(c)})
    for pool, folder in (("ticket", "orion_week_demo"), ("control", "controls")):
        hosts = {f"{h}.demo.local" for h in dev.loc[dev["pool"] == pool, "host"]}
        (out / folder).mkdir(parents=True, exist_ok=True)
        for name, rows in (("device_performance_daily_summary", perf), ("device_daily_detail", detail),
                           ("device_performance_event_daily_summary", events),
                           ("application_crash_daily_log", crashes)):
            with open(out / folder / f"{name}.jsonl", "w", encoding="utf-8") as f:
                for r in rows:
                    if r["computer_name"] in hosts:
                        f.write(json.dumps(r) + "\n")
    return len(perf)


def snow(rng, dev, t, out):
    serial = dev.set_index("host")["serial"]
    last = DAYS[-1] + pd.Timedelta(hours=23)
    rows, parents = [], {}
    for i, r in enumerate(t.itertuples()):
        titles, descs, notes, g, cat = r.spec[:5]
        title = rng.choice(titles)
        if rng.random() < 0.3:
            title += f" - store {rng.integers(100, 999)}"
        fixed = r.opened + pd.Timedelta(hours=float(rng.uniform(2, 120)))
        open_now = fixed > last
        num = f"INC{90000000 + i:08d}"
        key = (r.kind, r.opened.normalize().date())
        parent = parents.get(key, "") if not r.hw and rng.random() < 0.5 else ""
        parents.setdefault(key, num)
        rows.append({
            "number": num, "opened_at": f"{r.opened:%Y-%m-%d %H:%M:%S}",
            "resolved_at": "" if open_now else f"{fixed:%Y-%m-%d %H:%M:%S}",
            "closed_at": "" if open_now else f"{fixed + pd.Timedelta(days=1):%Y-%m-%d %H:%M:%S}",
            "state": rng.choice(["Assigned", "Work in Progress", "Pending"]) if open_now else "Closed",
            "priority": rng.choice(["3 - Moderate", "4 - Low"], p=[0.3, 0.7]), "category": cat,
            "subcategory": r.kind, "short_description": title, "description": rng.choice(descs),
            "close_notes": "" if open_now else rng.choice(notes),
            "close_code": "" if open_now else "Solved (Permanently)", "assignment_group": GROUPS[g],
            "u_ci_class_name": "Computer" if r.host else rng.choice(OTHER_CI),
            "u_serial_number": serial.get(r.host, "") if r.host else "",
            "cmdb_ci": r.host or f"ci-{rng.integers(1000, 9999)}", "parent_incident": parent, "problem_id": ""})
    df = pd.DataFrame(rows)
    wk = pd.to_datetime(df["opened_at"]).dt.isocalendar()["week"]
    for w, part in df.groupby(wk):
        with open(out / f"snow_incidents_week_{int(w):02d}.jsonl", "w", encoding="utf-8") as f:
            for r in part.to_dict("records"):
                f.write(json.dumps(r) + "\n")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "demo"))
    args = ap.parse_args()
    home = Path(args.out).resolve()
    out = home / "data" / "monthly_pull"
    marker = home / ".orion_demo"   # written below; only folders that carry it may be cleared
    if out.exists():
        if home != (ROOT / "demo").resolve() and not marker.exists():
            raise SystemExit(f"refusing to clear {out}: {home} is not demo/ and has no .orion_demo marker "
                             "(it may hold real data). Choose an empty or demo folder.")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    marker.write_text("synthetic demo data written by scripts/make_demo_data.py\n", encoding="utf-8")
    (home / "artifacts").mkdir(parents=True, exist_ok=True)
    tuned = ROOT / "artifacts" / "tuned_params.json"
    if tuned.exists():   # same settings as production (window, model, calibration, KG)
        shutil.copy(tuned, home / "artifacts" / "tuned_params.json")
    rng = np.random.default_rng(SEED)
    dev = make_devices(rng)
    t = make_tickets(rng, dev)
    n_days = telemetry(rng, dev, drift_plan(t), out)
    inc = snow(rng, dev, t, out)
    print(f"demo data in {home}: {len(dev)} PCs ({int(dev['virtual'].sum())} VMs), {n_days:,} device-days, "
          f"{len(inc):,} tickets ({int(t['hw'].sum())} device-health, {int((inc['state'] != 'Closed').sum())} open)")


if __name__ == "__main__":
    main()
