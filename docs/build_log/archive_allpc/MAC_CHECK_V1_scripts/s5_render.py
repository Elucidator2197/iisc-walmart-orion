"""MAC_CHECK_V1, step 5: summary tables, the time and disk estimate, and the document docs/build_log/MAC_CHECK_V1.md, all written from the CSV files of steps 1-4 (reports/mac_check_v1/*.csv).
No data table is opened here: only the aggregate CSVs and a few reference numbers of earlier documents (named in the text and in the constants below). Nothing is built, fitted or scored.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s5_render.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

OUT = C.OUT
DOC = C.ROOT / "docs" / "build_log" / "MAC_CHECK_V1.md"
BLOCKS = ["W05-W21", "train W22-W31", "validation W32-W36"]

# Reference numbers read from earlier documents and the run registry (checked in this step against the files named here).
WIN_RUNS = {                      # results/runs/index.parquet, experiments direct_v1_*: (inputs, fit seconds) at 71,631 training rows
    "A1": (63, 19.516898), "A2": (49, 16.322937), "A3_noNEW": (514, 143.191106), "A3r": (687, 243.848063), "A3": (875, 279.001349), "A4": (924, 288.309167)}
A3R_TOP20 = [                     # DIRECT_V1.md, "Top 20 inputs of A3r (XGBoost gain)"
    "ev__ev_disk_capacity_mean", "nw_perfevent__pe_diskcap_ndays", "se__evid_219_mean", "core__disk_pct_max", "nw_battery__bat_health_pct_ndays", "se__evid_7026_max", "nw_hygiene__hyg_disk_errors_last",
    "pf_has_battery_reading", "pf_role__Standard", "pf_store_pc", "se__evid_219_max", "se__evid_7026_mean", "pf_ram_gb", "nw_perfevent__pe_netlat_max", "nw_appperf__app_cpu_rows_max",
    "nw_dhcp__dh_interfaces_last", "nw_hygiene__hyg_disk_errors_mean", "core__event_netlat_std", "nw_gpu__gpus_last", "nw_topproc__metric_sum_last"]
FRAME_MB = 247.0                  # du of results/frame_v3b/frame/gap1 (MiB): train and validation inputs, raw and week-standardised, with eligible_all
ELIGIBLE_ALL_MB = 28.3            # eligible_all.parquet of that folder, 4,319,176 eligible PC-Saturdays
DIRECT_V1_MB = 17.0               # du of results/direct_v1 (two arms: A3r, A4, with their validation scores)
MAC_PROFILE_NEW = 33              # about 30 Apple model identifiers (+ other) and 2 OS names replace the 53 Windows one-hot columns


# ------------------------------------------------------------------------------------------------ formatting helpers
def n0(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{int(round(float(x))):,}"


def n1(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{float(x):,.1f}"


def n2(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{float(x):,.2f}"


def p1(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{100 * float(x):.1f}%"


def p0(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{100 * float(x):.0f}%"


def md(headers, rows, align=None) -> str:
    align = align or (["l"] + ["r"] * (len(headers) - 1))
    sep = ["---:" if a == "r" else ":---" for a in align]
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(sep) + " |"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def rd(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / name)


# ------------------------------------------------------------------------------------------------ tables summary (item 2)
FRAME_NOTES = {
    "perf_summary": "ends at W30 for Macs and Windows alike; no input of it is kept for Windows either",
    "device_extra": "about half of the columns are Windows fields (provisioning, RAM slots, BIOS and OS install ages, Windows 11, TPM) and are empty for Macs; `hardware_model` is filled for Macs only",
    "perfevent": "dense for Macs in 5 of 12 columns (rows, network latency, network outage, Wi-Fi signal, CPU)",
    "apps_presence": "rows exist, but the 100 names are a Windows list (section 4.3); the table has more Macs than telemetry has (a presence row can exist for a Mac with no reading in W22-W36)",
    "crash": "rows every day; as on Windows most carry a placeholder instead of a process name (BigQuery check)",
    "system_events": "Windows event log: only 4 Mac PCs (42 days each); the other four daily Windows-only tables are the same",
}


def family_summary() -> pd.DataFrame:
    cov, fill, ix = rd("tables_frame_coverage.csv"), rd("tables_frame_fill.csv"), rd("tables_frame_index.csv")
    rows = []
    for r in ix.itertuples(index=False):
        t = r.table_id
        row = {"table": t, "group": r.group, "label": r.label, "folder": r.folder, "key": r.key, "unit": r.unit, "columns_tested": int(r.columns_tested),
               "first_week": r.first_week, "last_week": r.last_week}
        for k, pre in (("Mac", "mac"), ("Windows", "win")):
            c = cov[(cov["table_id"] == t) & (cov["klass"] == k)]
            f = fill[(fill["table_id"] == t) & (fill["klass"] == k)]
            row[f"{pre}_rows_W22_W36"] = int(f["rows_W22_W36"].max()) if len(f) else 0
            row[f"{pre}_pcs_covered"] = int(c["pcs_covered"].iloc[0]) if len(c) and pd.notna(c["pcs_covered"].iloc[0]) else 0
            row[f"{pre}_median_units_per_pc"] = float(c["median_units"].iloc[0]) if len(c) and pd.notna(c["median_units"].iloc[0]) else np.nan
            row[f"{pre}_p25_units_per_pc"] = float(c["p25_units"].iloc[0]) if len(c) and pd.notna(c["p25_units"].iloc[0]) else np.nan
            row[f"{pre}_share_7plus_days_in_window"] = float(c["share_7plus_days_mean"].iloc[0]) if len(c) else np.nan
            row[f"{pre}_share_1plus_days_in_window"] = float(c["share_1plus_days_mean"].iloc[0]) if len(c) else np.nan
            row[f"{pre}_eligible_pcs_per_saturday"] = float(c["eligible_pcs_mean_over_saturdays"].iloc[0]) if len(c) else np.nan
            row[f"{pre}_columns_fill_50plus"] = int((f["fill"] >= 0.5).sum()) if len(f) else 0
            row[f"{pre}_columns_fill_10_to_50"] = int(((f["fill"] >= 0.1) & (f["fill"] < 0.5)).sum()) if len(f) else 0
            row[f"{pre}_columns_fill_under_10"] = int((f["fill"] < 0.1).sum()) if len(f) else 0
            row[f"{pre}_median_fill"] = float(f["fill"].median()) if len(f) else np.nan
        m = fill[(fill["table_id"] == t) & (fill["klass"] == "Mac")].set_index("column")["fill"]
        w = fill[(fill["table_id"] == t) & (fill["klass"] == "Windows")].set_index("column")["fill"]
        j = pd.concat([m.rename("mac"), w.rename("win")], axis=1)
        have = row["mac_rows_W22_W36"] >= 1000
        row["windows_50plus_but_mac_under_10"] = "; ".join(j[(j["win"] >= 0.5) & (j["mac"] < 0.1)].index) if have else ""
        row["mac_50plus_but_windows_under_10"] = "; ".join(j[(j["mac"] >= 0.5) & (j["win"] < 0.1)].index) if have else ""
        last_w = r.last_week if pd.notna(r.last_week) else 36
        if row["mac_pcs_covered"] < 100:
            v = "no Mac rows" if row["mac_rows_W22_W36"] == 0 else "no Mac rows (a handful of PCs)"
        elif last_w < 36:
            v = f"partial (the table ends at W{int(last_w)})"
        elif row["unit"] == "week" or t.startswith(("apps_changes", "drivers_changes")):
            v = "yes" if row["mac_share_1plus_days_in_window"] >= 0.8 else "partial"
        elif row["mac_share_7plus_days_in_window"] >= 0.9 and row["mac_columns_fill_50plus"] >= 0.5 * row["columns_tested"]:
            v = "yes"
        else:
            v = "partial"
        row["mac_verdict"] = v
        row["note"] = FRAME_NOTES.get(t, "")
        rows.append(row)
    return pd.DataFrame(rows)


def other_summary() -> pd.DataFrame:
    cov, fill, ix = rd("tables_other_coverage.csv"), rd("tables_other_fill.csv"), rd("tables_other_index.csv")
    rows = []
    for r in ix.itertuples(index=False):
        t = r.table_id
        opened = int(r.columns_tested) > 0
        row = {"table": t, "label": r.label, "folder": r.folder, "key": r.key, "unit": r.unit, "files_W16_W36": int(r.files_used_W16_W36),
               "columns_tested": int(r.columns_tested), "opened": opened, "note": r.note if isinstance(r.note, str) else ""}
        for k, pre in (("Mac", "mac"), ("Windows", "win")):
            c = cov[(cov["table_id"] == t) & (cov["klass"] == k)]
            f = fill[(fill["table_id"] == t) & (fill["klass"] == k)]
            row[f"{pre}_rows_W22_W36"] = int(f["rows_W22_W36"].max()) if len(f) else 0
            row[f"{pre}_pcs_covered"] = int(c["pcs_covered"].iloc[0]) if len(c) and pd.notna(c["pcs_covered"].iloc[0]) else 0
            row[f"{pre}_median_units_per_pc"] = float(c["median_units"].iloc[0]) if len(c) and pd.notna(c["median_units"].iloc[0]) else np.nan
            row[f"{pre}_share_7plus_days_in_window"] = float(c["share_7plus_days_mean"].iloc[0]) if len(c) else np.nan
            row[f"{pre}_share_1plus_days_in_window"] = float(c["share_1plus_days_mean"].iloc[0]) if len(c) else np.nan
            row[f"{pre}_share_7plus_days_at_W36"] = float(c["share_7plus_last_saturday"].iloc[0]) if len(c) and "share_7plus_last_saturday" in c else np.nan
            row[f"{pre}_columns_fill_50plus"] = int((f["fill"] >= 0.5).sum()) if len(f) else 0
            row[f"{pre}_columns_fill_under_10"] = int((f["fill"] < 0.1).sum()) if len(f) else 0
            row[f"{pre}_median_fill"] = float(f["fill"].median()) if len(f) else np.nan
        if not opened:
            v = "not opened (dated after W36)"
        elif row["mac_pcs_covered"] < 100:
            v = "no Mac rows" if row["mac_rows_W22_W36"] == 0 else "no Mac rows (a handful of PCs)"
        elif row["mac_share_1plus_days_in_window"] >= 0.8:
            v = "yes"
        else:
            v = "partial"
        row["mac_verdict"] = v
        row["reason"] = other_reason(t, row) if v == "partial" else ""
        rows.append(row)
    return pd.DataFrame(rows)


def other_reason(t: str, r: dict) -> str:
    """Why a table of the other Orion tables is only partly there for Macs (checked against the coverage and the index of step 2)."""
    w36 = f"eligible PCs with 7 or more days in the window at W36, Mac / Windows: {p0(r['mac_share_7plus_days_at_W36'])} / {p0(r['win_share_7plus_days_at_W36'])}"
    return {
        "d3_disk_latency": f"the table starts at W33 (4 weekly files); {w36}",
        "vpn2_netadapter": f"the session-2 copy starts at W31 (6 weekly files); {w36}",
        "apps_changes_local": f"one local file that covers the later weeks only, a row only on a day with an application change; {w36}",
        "apps_presence_local": f"one local file with 6 weekly flags per PC, the later weeks only; {w36}",
        "apps_snapshots_local": "two snapshot days only in W16-W36 (27 Jul and 24 Aug), not a daily table",
        "d3_storage_predictions": "a list of the PCs flagged by the storage predictions (from W31), not a reading of every PC",
        "d3_remediation": "a list of the PCs with a remediation action (from W29)",
        "d3_tanium_targets": "a list of the PCs on a Tanium target list (from W32)",
    }.get(t, "short or flagged-PC table")


# ------------------------------------------------------------------------------------------------ families and groups (item 2, last paragraph)
def exists_label(r) -> str:
    if r.family == "apps_presence":
        return "rows yes, names no"
    if r.family.startswith("profile"):
        return "recode"
    if r.family == "perf_summary":
        return "no (table ends at W30)"
    if r.mac_available_of_candidates > 0.5 * r.candidate_inputs:
        return "yes"
    if r.mac_available_of_candidates > 0:
        return "partly"
    return "no"


def family_notes(rp: pd.DataFrame, det: pd.DataFrame) -> dict:
    bat = det[det["input"] == "nw_battery__bat_health_pct_ndays"].iloc[0]
    return {
        "telemetry": "the 13 readings of CORE",
        "events": "D3 events",
        "system_events": "Windows event log: no Mac rows",
        "battery": f"battery health filled on {p1(bat['mac_fill'])} of Mac rows against {p1(bat['windows_fill'])} of Windows rows (more than half of the Windows PCs are desktops)",
        "hygiene": "disk-health checks: Windows only",
        "perf_summary": "the table ends at W30 for both classes and no input of it is kept for Windows",
        "wifi": "no Mac rows (the performance events carry a Wi-Fi signal count for Macs)",
        "netadapter": "2.2 rows per Mac-day against 4.0 for Windows (BigQuery check)",
        "dhcp": "Windows only",
        "crash": "same placeholder rows as Windows",
        "topproc": "",
        "appperf": "",
        "drverr": "Windows only",
        "gpu": "Windows only",
        "perfevent": "30 of the 60 candidate columns are usable for Macs",
        "apps_changes": "change days exist for Macs",
        "drivers_changes": "no driver tables for Macs",
        "apps_presence": f"the 100 names are a Windows list: {n1(rp.loc['Mac', 'mean_names_present_of_100'])} of them present in a Mac PC-week on average, {n1(rp.loc['Windows', 'mean_names_present_of_100'])} on Windows",
        "drivers_presence": "no driver tables for Macs",
        "profile (registry + device table)": "model, OS, first seen and RAM exist for Macs; the role and the store flag do not",
        "history (P tickets)": "the same population P and the same linking as Windows",
    }


# ------------------------------------------------------------------------------------------------ the estimate (item 4)
def arms_table(blocks: pd.DataFrame, rgrp: pd.DataFrame) -> pd.DataFrame:
    b = blocks[blocks["group"] == "Mac (active + retired)"].set_index("block")
    bw = blocks[blocks["group"] == "Windows"].set_index("block")
    scale = float(b.loc["train W22-W31", "rows"]) / float(bw.loc["train W22-W31", "rows"])
    g = rgrp.set_index("group")
    core, ev, new_, hist = (int(g.loc[k, "mac_available_of_windows_kept"]) for k in ("CORE", "EVENTS", "NEW", "HISTORY"))
    pres, prof = int(g.loc["PRESENCE", "mac_available_of_windows_kept"]), int(g.loc["PROFILE", "mac_available_of_windows_kept"]) + MAC_PROFILE_NEW
    mac_in = {"A1": prof, "A2": hist, "A3r": core + ev + new_ + prof}
    mac_in["A3"] = mac_in["A3r"] + pres
    mac_in["A4"] = mac_in["A3"] + hist
    mac_in["A4_noPRES"] = mac_in["A3r"] + hist            # A3r + HISTORY: the top arm without PRESENCE (configs/input_sets.yaml); no Windows run of it is registered
    mac_in["A3_noNEW"] = core + ev + prof + pres
    win_kept = {k: int(g.loc[k, "windows_kept"]) for k in ("CORE", "EVENTS", "NEW", "PROFILE", "HISTORY")}
    rows = []
    for arm in ("A1", "A2", "A3_noNEW", "A3r", "A3", "A4", "A4_noPRES"):
        if arm == "A4_noPRES":
            wi, ws = sum(win_kept.values()), np.nan
            fit = WIN_RUNS["A4"][1] * (mac_in[arm] / WIN_RUNS["A4"][0]) * scale          # scaled from the A4 seconds per input
        else:
            wi, ws = WIN_RUNS[arm]
            fit = ws * (mac_in[arm] / wi) * scale
        rows.append({"arm": arm, "windows_inputs": wi, "windows_fit_seconds": ws, "mac_inputs_estimate": mac_in[arm], "mac_training_rows": int(b.loc["train W22-W31", "rows"]),
                     "mac_fit_seconds_scaled": fit})
    return pd.DataFrame(rows)


def estimate_steps(blocks: pd.DataFrame, arms: pd.DataFrame, scan_seconds: float, n_tables: int) -> pd.DataFrame:
    b = blocks[blocks["group"] == "Mac (active + retired)"].set_index("block")
    bw = blocks[blocks["group"] == "Windows"].set_index("block")
    m_train, m_valid = int(b.loc["train W22-W31", "rows"]), int(b.loc["validation W32-W36", "rows"])
    w_train, w_valid = int(bw.loc["train W22-W31", "rows"]), int(bw.loc["validation W32-W36", "rows"])
    m_rows, w_rows = m_train + m_valid, w_train + w_valid
    m_elig, w_elig = int(b["eligible_pc_saturdays"].sum()), int(bw["eligible_pc_saturdays"].sum())
    a = arms.set_index("arm")
    n_lo, n_hi, n_all = int(a.loc["A3r", "mac_inputs_estimate"]), int(a.loc["A4_noPRES", "mac_inputs_estimate"]), int(a.loc["A4", "mac_inputs_estimate"])
    frame_mb = (FRAME_MB - ELIGIBLE_ALL_MB) * (m_rows / w_rows) * (n_all / 1114) + ELIGIBLE_ALL_MB * (m_elig / w_elig)      # the frame holds every input with a Mac source (A4 count)
    four = float(a.loc[["A1", "A2", "A3r", "A4_noPRES"], "mac_fit_seconds_scaled"].sum())
    steps = [
        {"step": "Frame, rows stage (eligible PC-Saturdays, labels, case and healthy rows)", "windows_reference": "the same logic run here for all PCs: 2.7 s (readiness_timing.csv); `ew.frame_v3 rows 1` only copies the rows",
         "scale_used": f"Macs only: {m_rows:,} rows against {w_rows:,}", "mac_estimate": "under 10 s", "basis": "measured here for all PCs"},
        {"step": "Frame, inputs stage (the 43-day windows read from the daily tables)", "windows_reference": "about 2 minutes for 137,574 rows (`ew.frame_v3 inputs 1`, FRAME_V3.md); a plain pass over the "
         f"{n_tables} frame tables for all PCs took {scan_seconds:.0f} s here (step 2)", "scale_used": f"rows x {m_rows / w_rows:.3f}; the week files hold every PC, so the reading cost stays close to Windows; about {n_all} inputs instead of 1,114 candidates",
         "mac_estimate": "1 to 2 minutes for the tables that exist", "basis": "FRAME_V3.md and step 2 timing"},
        {"step": "Frame, Mac-specific pieces that do not exist yet", "windows_reference": "PROFILE one-hots (30 models, manufacturers, chassis, roles, Windows versions), the top-process caps from training rows, the top-100 application and driver lists",
         "scale_used": "Apple model identifiers (about 30 + other), OS names, caps from Mac training rows, no PRESENCE", "mac_estimate": "code, not compute: seconds each to run", "basis": "section 4.2"},
        {"step": "Frame, disk", "windows_reference": f"{FRAME_MB:.0f} MiB for gap 1 (train and validation inputs, raw and week-standardised, eligible_all {ELIGIBLE_ALL_MB:.0f} MB); `FRAME_V3B.md`: about 250 MB",
         "scale_used": f"({FRAME_MB:.0f} - {ELIGIBLE_ALL_MB:.0f}) x rows {m_rows / w_rows:.3f} x inputs {n_all}/1,114, plus eligible_all x {m_elig / w_elig:.3f}", "mac_estimate": f"about {frame_mb:.0f} MB", "basis": "du of results/frame_v3b/frame/gap1"},
        {"step": "Direct model, A1 + A2 + A3r + A4_noPRES (XGBoost per issue: 1 full fit + 5 out-of-fold fits, 8 issues, isotonic calibration)", "windows_reference": "A1 19.5 s, A2 16.3 s, A3r 243.8 s, A4 288.3 s (one process, seed 0): about 0.31 s per input at 71,631 rows",
         "scale_used": f"inputs {n_lo}-{n_hi} for A3r-A4_noPRES, {m_train:,} training rows ({100 * m_train / w_train:.1f}% of 71,631)", "mac_estimate": f"about {four:.0f} s for the four arms by scaling; allow 2 to 5 minutes with calibration and writing",
         "basis": "results/runs/index.parquet (fit_seconds, n_inputs), arms table below"},
        {"step": "Direct model, report (measures with intervals, per-issue tables)", "windows_reference": "not timed here", "scale_used": f"Mac validation rows {m_valid:,} against {w_valid:,}", "mac_estimate": "under 5 minutes", "basis": "scales with validation rows"},
        {"step": "Direct model, disk", "windows_reference": f"results/direct_v1 {DIRECT_V1_MB:.0f} MB for two arms (A3r, A4) with their validation scores; the run registry is 199 MB for all runs", "scale_used": f"rows x {m_rows / w_rows:.3f}",
         "mac_estimate": f"about {DIRECT_V1_MB / 2 * m_rows / w_rows:.1f} MB per arm", "basis": "du of results/direct_v1"},
        {"step": "Both together", "windows_reference": "", "scale_used": "", "mac_estimate": f"under 15 minutes of computing and about {frame_mb + 4 * DIRECT_V1_MB / 2 * m_rows / w_rows:.0f} MB of disk, one process at a time; no VPN and no new pull; "
         f"the Windows frame fitted in this Mac's 38.65 GB of memory and this one has {100 * m_rows / w_rows:.1f}% of its rows", "basis": ""},
        {"step": "Pooled alternative: Windows and Mac rows in one frame (Mac flag as an input)", "windows_reference": f"frame {FRAME_MB:.0f} MiB, A4 288.3 s", "scale_used": f"rows x {1 + m_rows / w_rows:.2f}",
         "mac_estimate": f"A4 about {288.309 * (1 + m_train / w_train):.0f} s, frame about {FRAME_MB * (1 + m_rows / w_rows):.0f} MiB; the median imputer of the direct pipeline would fill the Windows-only inputs of Mac rows with Windows medians, "
         "so they would have to be flagged first", "basis": "linear in rows"},
    ]
    return pd.DataFrame(steps)


# ------------------------------------------------------------------------------------------------ the document
def issue_matrix(sh: pd.DataFrame, group: str, issues: list) -> str:
    rows = []
    for issue in issues + [f"TOTAL of the {group}"]:
        cells_ = []
        for b in BLOCKS:
            r = sh.loc[(b, group, issue)]
            cells_.append(f"{n0(r['mac_tickets'])} / {n0(r['all_tickets'])} ({p1(r['mac_share_of_tickets'])}); {n0(r['mac_hours'])} h ({p1(r['mac_share_of_hours'])})")
        bold = "**" if issue.startswith("TOTAL") else ""
        rows.append([f"{bold}{issue}{bold}"] + cells_)
    return md(["issue", "W05-W21: Mac / all tickets (share); Mac hours (share)", "train W22-W31", "validation W32-W36"], rows, ["l", "r", "r", "r"])


FILE_DESC = {
    "pop_all_tickets.csv": "all tickets of the store opened before 12 Sep 2026: count, tickets with no resolved time, hours",
    "pop_checks.csv": "population and ticket-link counts of this run against the earlier documents (`equal`)",
    "pop_link_concentration.csv": "tickets per PC by class and link rule: most on one PC, median, share on the 10 busiest PCs",
    "pop_mac_signals.csv": "how Macs are identified: registry signals (operating system, manufacturer, model, chassis, agreement of the signals) by group, with PC counts",
    "pop_p_rule_match.csv": "population P before the cut-off: rows, rows with no link rule found, rows whose PC and opening time are shared with another ticket",
    "pop_registry_groups.csv": "registry groups (Windows and Mac, active and retired; Other): PCs, fields present, reading days, eligible PCs, PCs that never reach 7 days",
    "pop_ticket_links_by_rule.csv": "tickets and PCs tied by each link rule, by class: all, in P, the 8 issues, the 15 device issues, hours",
    "pop_ticket_links_totals.csv": "by class: registry PCs, PCs with readings, PCs and tickets tied, P tickets and P tickets per 1,000 PCs with readings",
    "pop_windows_signals.csv": "the registry signals of `pop_mac_signals.csv` for Windows (no Windows PC has a Mac signal)",
    "readiness_blocks.csv": "frame rows by group and block (train, validation): eligible PC-Saturdays, cases, healthy rows, rows, concentration on the busiest PCs",
    "readiness_checks.csv": "replication of the frame row rules against `saturday_counts.csv` and FRAME_V3.md (`equal`)",
    "readiness_estimate.csv": "time and disk estimate of a Mac frame and a Mac direct model, step by step (nothing was built)",
    "readiness_estimate_arms.csv": "inputs and scaled fit seconds per arm for Macs, against the registered Windows runs",
    "readiness_inputs_by_family.csv": "inputs per family: candidates, kept for Windows, with a Mac source, to recode, near-constant, not available",
    "readiness_inputs_by_group.csv": "inputs kept for Windows by group (CORE, EVENTS, NEW, PRESENCE, PROFILE, HISTORY) and their Mac status",
    "readiness_inputs_detail.csv": "one row per candidate input (1,114): Windows decision, Mac window share and fill, Mac status and reason",
    "readiness_inputs_proxy_check.csv": "the Mac availability rule applied to the Windows figures: kept inputs it passes, dropped inputs it rejects",
    "readiness_positives_by_issue.csv": "positive PC-Saturdays per issue, group and block (Mac and Windows), distinct PCs, concentration",
    "readiness_presence_apps.csv": "application presence flags: names present per PC-week, Mac against Windows",
    "readiness_presence_apps_ranks.csv": "share of PC-weeks in which the application name of each rank (1 to 100) is present, Mac against Windows",
    "readiness_registry_fields.csv": "registry fields by group: PCs, usable values, distinct values",
    "readiness_saturday_counts.csv": "per Saturday W22-W36 and group: eligible PCs, cases, healthy rows, rows, positives per issue",
    "readiness_tickets_cells.csv": "8-issue tickets that fall in an eligible PC-Saturday or not (1 to 6 days, no reading), by class and block",
    "readiness_timing.csv": "seconds of the stages of the readiness step (measured)",
    "tables_derived_index.csv": "derived files (case lists, registry base, population P, frame files): rows and PCs by class",
    "tables_family_summary.csv": "which families and groups exist for Macs: counts of inputs and a note",
    "tables_frame_coverage.csv": "tables that feed frame_v3b: PCs covered, days per PC, share of eligible PCs with 7 or more days in the window, by class",
    "tables_frame_fill.csv": "tables that feed frame_v3b: fill of every column by class (W22-W36)",
    "tables_frame_index.csv": "tables that feed frame_v3b: source folder, unit, weeks held, columns tested, seconds",
    "tables_frame_presence_local_flags.csv": "presence flags of the frame tables: PC-weeks, and PC-weeks with one of the top names, by class",
    "tables_frame_summary.csv": "one row per frame table: Mac and Windows coverage, fill summary, verdict, note",
    "tables_frame_windows.csv": "tables that feed frame_v3b: share of eligible PCs with a value in the 43-day window before the Saturdays W22, W27, W32 and W36, per column and class",
    "tables_other_coverage.csv": "other Orion tables: coverage by class (as `tables_frame_coverage.csv`)",
    "tables_other_fill.csv": "other Orion tables: fill of every column by class",
    "tables_other_index.csv": "other Orion tables: source folder, unit, weeks held, columns tested",
    "tables_other_presence_local_flags.csv": "presence flags of the other tables: PC-weeks, and PC-weeks with one of the top names, by class",
    "tables_other_summary.csv": "one row per other table: Mac and Windows coverage, fill summary, verdict, reason",
    "tickets_by_block_issue_fits.csv": "tickets and hours by class, block and issue, a ticket counted under every issue it fits",
    "tickets_by_block_issue_once.csv": "tickets and hours by class, block and issue, each ticket once",
    "tickets_checks.csv": "tickets and hours of this run against FUNNEL_AND_HOURS.md (`equal`)",
    "tickets_concentration.csv": "tickets per PC among the 8-issue tickets, by class and block",
    "tickets_funnel_by_class.csv": "steps of the ticket funnel by class: tickets, PCs, hours, median, mean, 90th percentile",
    "tickets_mac_active_retired.csv": "Mac active against Mac retired: 8-issue and 7 left-out tickets and hours by block",
    "tickets_mac_share.csv": "Mac tickets and hours against all, by block and issue (each ticket once), with medians and means (the share columns are rounded to 4 decimals)",
}


def main() -> None:
    C.guard("start s5")
    fam = family_summary()
    othr = other_summary()
    C.write_csv(fam, "tables_frame_summary.csv")
    C.write_csv(othr, "tables_other_summary.csv")

    pg = rd("pop_registry_groups.csv")
    lt = rd("pop_ticket_links_totals.csv")
    lr = rd("pop_ticket_links_by_rule.csv")
    lc = rd("pop_link_concentration.csv")
    sig = rd("pop_mac_signals.csv")
    chk_pop = rd("pop_checks.csv")
    tshare = rd("tickets_mac_share.csv")
    # the share columns of the CSV are rounded to 4 decimals: recompute them from the counts and hours so that the text rounds from the exact values
    tshare["mac_share_of_tickets"] = tshare["mac_tickets"] / tshare["all_tickets"].where(tshare["all_tickets"] > 0)
    tshare["mac_share_of_hours"] = tshare["mac_hours"] / tshare["all_hours"].where(tshare["all_hours"] > 0)
    tfun = rd("tickets_funnel_by_class.csv")
    tconc = rd("tickets_concentration.csv")
    tmr = rd("tickets_mac_active_retired.csv")
    tchk = rd("tickets_checks.csv")
    rblocks = rd("readiness_blocks.csv")
    rsat = rd("readiness_saturday_counts.csv")
    rpos = rd("readiness_positives_by_issue.csv")
    rcells = rd("readiness_tickets_cells.csv")
    rchk = rd("readiness_checks.csv")
    rfam = rd("readiness_inputs_by_family.csv")
    rgrp = rd("readiness_inputs_by_group.csv")
    rpres = rd("readiness_presence_apps.csv")
    rreg = rd("readiness_registry_fields.csv")
    rdet = rd("readiness_inputs_detail.csv")
    pxy = rd("readiness_inputs_proxy_check.csv")
    fidx = rd("tables_frame_index.csv")
    dix = rd("tables_derived_index.csv")
    fill = rd("tables_frame_fill.csv")
    ofill = rd("tables_other_fill.csv")

    # ---------------------------------------------------------------- numbers used in the text
    g = pg.set_index("group")
    mac_a, mac_r, win_a = g.loc["Mac active"], g.loc["Mac retired"], g.loc["Windows active"]
    n_registry = int(pg["pcs"].sum())
    n_mac = int(mac_a["pcs"] + mac_r["pcs"])
    lts = lt.set_index("class")
    sh = tshare.set_index(["block", "group", "issue"])
    tot8 = {b: sh.loc[(b, "8 predicted", "TOTAL of the 8 predicted")] for b in BLOCKS}
    tot7 = {b: sh.loc[(b, "7 left out", "TOTAL of the 7 left out")] for b in BLOCKS}
    rb = rblocks.set_index(["group", "block"])
    macg = "Mac (active + retired)"
    mtr, mva = rb.loc[(macg, "train W22-W31")], rb.loc[(macg, "validation W32-W36")]
    wtr, wva = rb.loc[("Windows", "train W22-W31")], rb.loc[("Windows", "validation W32-W36")]
    fi = rfam.set_index("family")
    allin = fi.loc["all inputs"]
    gi = rgrp.set_index("group")
    cells = rcells.set_index(["class", "block", "group"])
    fam_i = fam.set_index("table")
    oth_i = othr.set_index("table")
    frame_with_mac = [t for t in fam["table"] if not fam_i.loc[t, "mac_verdict"].startswith("no Mac")]
    frame_no_mac = [t for t in fam["table"] if fam_i.loc[t, "mac_verdict"].startswith("no Mac")]
    pos = rpos.set_index(["group", "block", "issue"])
    rp = rpres.set_index("class")
    rr = rreg.set_index(["field", "group"])
    tf = tfun.set_index(["class", "step"])
    scan_seconds = float(fidx["seconds_total"].sum())
    kept_not_avail = int(gi["mac_not_available_of_windows_kept"].sum())
    kept_near = int(gi["mac_near_constant_of_windows_kept"].sum())
    kept_recode = int(gi["mac_recode_of_windows_kept"].sum())
    n_role_kept = int(((rdet["input"].str.startswith("pf_role__")) & (rdet["windows_decision"] == "kept")).sum())
    arms = arms_table(rblocks, rgrp)
    est = estimate_steps(rblocks, arms, scan_seconds, len(fidx))
    C.write_csv(arms, "readiness_estimate_arms.csv")
    C.write_csv(est, "readiness_estimate.csv")
    arms_i = arms.set_index("arm")
    n_lo, n_hi, n_all = int(arms_i.loc["A3r", "mac_inputs_estimate"]), int(arms_i.loc["A4_noPRES", "mac_inputs_estimate"]), int(arms_i.loc["A4", "mac_inputs_estimate"])
    posm = lambda issue, blk: int(pos.loc[(macg, blk, issue), "positive_pc_saturdays"])

    # family and group summary file
    fnotes = family_notes(rp, rdet)
    group_verdict = {
        "CORE": "yes: the 13 telemetry readings",
        "EVENTS": "partly: D3 events yes, Windows system events no",
        "NEW": "partly: 6 of the 12 families can feed inputs (battery, network adapters, crashes, top processes, application performance, performance events) and the application change counts; the performance summary ends at W30; "
               "hygiene, Wi-Fi, DHCP, driver errors, GPU and the driver change counts have no Mac rows",
        "PRESENCE": "no: the 100 application names are a Windows list, there are no driver tables",
        "PROFILE": "recode: model, manufacturer, chassis and OS one-hots need Mac values; the role columns and the store flag are empty for Macs",
        "HISTORY": "yes: tickets are linked for Macs as for Windows",
    }
    fam_rows = []
    for r in rfam.itertuples(index=False):
        if r.family == "all inputs":
            continue
        fam_rows.append({"kind": "family", "group": r.group, "family": r.family, "candidate_inputs": r.candidate_inputs, "kept_for_windows": r.windows_kept, "mac_source_as_is_of_candidates": r.mac_available_of_candidates,
                         "mac_source_as_is_of_kept": r.mac_available_of_windows_kept, "mac_needs_recoding": r.mac_recode, "mac_near_constant": r.mac_near_constant, "mac_not_available": r.mac_not_available,
                         "exists_for_macs": exists_label(r), "note": fnotes.get(r.family, "")})
    for r in rgrp.itertuples(index=False):
        fam_rows.append({"kind": "group", "group": r.group, "family": "", "candidate_inputs": r.candidate_inputs, "kept_for_windows": r.windows_kept, "mac_source_as_is_of_candidates": np.nan,
                         "mac_source_as_is_of_kept": r.mac_available_of_windows_kept, "mac_needs_recoding": r.mac_recode_of_windows_kept, "mac_near_constant": r.mac_near_constant_of_windows_kept,
                         "mac_not_available": r.mac_not_available_of_windows_kept, "exists_for_macs": group_verdict[r.group].split(":")[0], "note": group_verdict[r.group]})
    C.write_csv(pd.DataFrame(fam_rows), "tables_family_summary.csv")

    # Mac model identifiers and identification signals
    mv_ = sig["value"].fillna("")
    mm = sig[(sig["signal"] == "model") & (sig["group"] == "Mac active") & (~mv_.str.startswith("(")) & (mv_ != "")].sort_values("pcs", ascending=False)
    top2_share = float(mm["pcs"].head(2).sum()) / float(mac_a["pcs"])
    top10_share = float(mm["pcs"].head(10).sum()) / float(mac_a["pcs"])
    agree = int(sig[(sig["signal"].str.startswith("signals agree")) & (sig["group"] == "Mac active") & (sig["value"] == "1/1/1/1")]["pcs"].iloc[0])
    sig_os = sig[(sig["signal"] == "operating system") & (sig["group"] == "Mac active")].set_index("value")["pcs"]
    sig_os_r = sig[(sig["signal"] == "operating system") & (sig["group"] == "Mac retired")].set_index("value")["pcs"]
    apple = int(sig[(sig["signal"] == "manufacturer") & (sig["group"] == "Mac active") & (sig["value"] == "Apple")]["pcs"].iloc[0])
    mac_models_distinct = int(rr.loc[("model", "Mac active"), "distinct_values"])
    win_models_distinct = int(rr.loc[("model", "Windows active"), "distinct_values"])
    mac_model_usable = int(rr.loc[("model", "Mac active"), "usable"])
    mac_chassis_ret = int(rr.loc[("chassis_type", "Mac retired"), "usable"])
    p_whole = int(chk_pop.set_index("check").loc["population P, whole store", "this_run"])
    hw_fill = float(fill[(fill["table_id"] == "device_extra") & (fill["klass"] == "Mac") & (fill["column"] == "hardware_model")]["fill"].iloc[0])

    # ---------------------------------------------------------------- the document
    L = []
    a = L.append
    a("# MAC_CHECK_V1: what Orion holds for Macs, from the files already on this Mac (1 Nov 2026)\n")
    a("Written 1 Nov 2026. A read-only check of the data already on this Mac, to decide whether Macs can join the early warning. Company data only: no PC name, serial, user name, ticket number or ticket text is in this file or in `reports/mac_check_v1/` "
      "(aggregate counts only; the registry key and the host name were used in memory and never written). Local files only, off VPN: **no BigQuery query was run**, nothing was pulled, no model was fitted or scored, no frame was built, no git, no tests, no gate, no `make audit`. "
      "Reading tables were read up to 6 Sep 2026 (week files W16-W36) and tickets only when opened before 12 Sep 2026; the test weeks W37-W41 and the live weeks W42-W43 were not read or scored, and tables dated after W36 were not opened. "
      "New files only; one heavy process at a time; the free disk stayed above the 22 GB floor. Contest name `mac_check_v1` (a check: no model, so nothing is registered in the run registry). "
      "Background: `docs/build_log/mac_bigquery_check.md` (what the source, BigQuery, holds for Macs; its scripts are in `docs/build_log/_mac_check/`), `FRAME_V3.md`, `FRAME_V3B.md`, `DIRECT_V1.md`, `IMPROVE_V2.md` (I4 and section 6), `LINK_V2.md`, `FUNNEL_AND_HOURS.md`. "
      "An earlier contest `macs` (PLAN 4.6, the older predictor design: the same code on the Mac group) never ran at scale (STUDIES.md: `results/macs/winner.json` does not exist; OPEN_QUESTIONS.md: the real Mac frame was not built; only smoke runs of 26-27 Oct exist), "
      "so the project holds no Mac model result. Code: `docs/build_log/MAC_CHECK_V1_scripts/`; every table is in `reports/mac_check_v1/*.csv`.\n")

    # ------------------------------------------------------------------ 0. answer
    a("## 0. The answer in short\n")
    a(f"- **Population.** The registry holds {n0(n_mac)} Macs ({n0(mac_a['pcs'])} active, {n0(mac_r['pcs'])} retired) = {p1(n_mac / n_registry)} of its {n0(n_registry)} PCs; {n0(lts.loc['Mac', 'pcs_with_readings'])} of them sent readings in W16-W36. "
      f"{n0(mac_a['eligible_at_some_saturday'])} of the active Macs ({p1(mac_a['eligible_at_some_saturday'] / mac_a['pcs'])}) have 7 or more reading days in the 43-day window of at least one Saturday W22-W36; "
      f"{p1(mac_a['share_never_7_days'])} never do (retired Macs {p1(mac_r['share_never_7_days'])}; Windows active {p1(win_a['share_never_7_days'])}). "
      f"{n0(lts.loc['Mac', 'pcs_tied'])} Macs ({p1(lts.loc['Mac', 'pcs_tied'] / lts.loc['Mac', 'registry_pcs'])}) are tied to at least one ticket by the project's linking rules (serial, full name, text name; a short name adds 10 Macs), "
      f"against {p1(lts.loc['Windows', 'pcs_tied'] / lts.loc['Windows', 'registry_pcs'])} of Windows PCs.")
    a(f"- **Tables.** Of the {len(fam)} tables that feed frame_v3b, {len(frame_with_mac)} hold Mac rows and {len(frame_no_mac)} hold none (at most 4 Mac PCs and 168 rows in any of them, probably reused Windows host names): `{'`, `'.join(frame_no_mac)}` "
      "(Windows event log, Wi-Fi, DHCP, GPU, disk-health checks, driver errors and every driver table). Of the 12 reading families, **7 have Mac rows** (battery, performance summary, network adapters, crashes, top processes, application performance, performance events) "
      "and **5 have none** (hygiene, Wi-Fi, DHCP, driver errors, GPU); the performance summary ends at W30 and feeds no input for Windows either, so 6 families can feed a Mac model. "
      "Of the groups, CORE and HISTORY are complete for Macs, EVENTS has the D3 events but not the Windows system events, NEW has 6 of the 12 families, PROFILE needs new Mac coding (the device role and the store flag are empty), "
      f"and PRESENCE does not carry over (a Mac has {n1(rp.loc['Mac', 'mean_names_present_of_100'])} of the 100 application names on average, a Windows PC {n1(rp.loc['Windows', 'mean_names_present_of_100'])}; no driver table has Macs).")
    a(f"- **Inputs.** Of the {n0(allin['windows_kept'])} inputs kept for Windows (A4), **{n0(allin['mac_available_of_windows_kept'])} ({p1(allin['mac_available_of_windows_kept'] / allin['windows_kept'])}) have a Mac source that passes the frame's own empty-share and week rules as they are** "
      f"(an upper bound: the constant and exact-copy rules need a built frame); {n0(kept_recode)} PROFILE one-hot columns would be recoded to Apple model identifiers and OS names (about {MAC_PROFILE_NEW} columns), {n0(kept_near)} presence flags are almost constant on Macs, "
      f"{n0(kept_not_avail)} are not available (Windows system events, hygiene, DHCP, GPU, driver errors, 18 performance-event columns, role, store flag, driver presence and change counts). A Mac model would have about {n_lo} (A3r) to {n_hi} (A4_noPRES: A3r plus history) inputs, {n_all} with the {n0(gi.loc['PRESENCE', 'mac_available_of_windows_kept'])} presence flags that vary (A4). "
      "Of the 20 inputs with the largest gain in A3r, 9 have a Mac source (section 4.2).")
    a(f"- **Tickets.** Macs hold {p1(tot8['train W22-W31']['mac_share_of_tickets'])} of the 8-issue tickets in training ({n0(tot8['train W22-W31']['mac_tickets'])} of {n0(tot8['train W22-W31']['all_tickets'])}), "
      f"**{p1(tot8['validation W32-W36']['mac_share_of_tickets'])} in validation ({n0(tot8['validation W32-W36']['mac_tickets'])} of {n0(tot8['validation W32-W36']['all_tickets'])})** and {p1(tot8['W05-W21']['mac_share_of_tickets'])} in W05-W21 ({n0(tot8['W05-W21']['mac_tickets'])} of {n0(tot8['W05-W21']['all_tickets'])}), "
      f"but only {p1(tot8['train W22-W31']['mac_share_of_hours'])}, {p1(tot8['validation W32-W36']['mac_share_of_hours'])} and {p1(tot8['W05-W21']['mac_share_of_hours'])} of their hours: a Mac ticket is closed faster "
      f"(median {n2(tot8['validation W32-W36']['mac_median_hours'])} h in validation against {n2(tot8['validation W32-W36']['windows_median_hours'])} h for Windows; mean {n1(tot8['validation W32-W36']['mac_mean_hours'])} h against {n1(tot8['validation W32-W36']['windows_mean_hours'])} h). "
      f"The 7 left-out device issues add {n0(tot7['train W22-W31']['mac_tickets'])} Mac tickets in training and {n0(tot7['validation W32-W36']['mac_tickets'])} in validation ({p1(tot7['validation W32-W36']['mac_share_of_tickets'])} of those tickets in validation). Per issue and block:\n")
    a(issue_matrix(sh, "8 predicted", C.ONCE_ORDER_8))
    a("")
    a(f"- **Readiness.** With the frame's own rules a Mac frame would have {n0(mtr['rows'])} training rows ({n0(mtr['cases'])} cases, {n1(mtr['cases_per_saturday_mean'])} per Saturday; {n0(mtr['rows_per_saturday_mean'])} rows per week) and {n0(mva['rows'])} validation rows ({n0(mva['cases'])} cases), "
      f"against {n0(wtr['rows'])} and {n0(wva['rows'])} for Windows (the same code reproduces every Windows count of `saturday_counts.csv` and FRAME_V3.md exactly). "
      f"Training positives (PC-Saturdays) are Slow {posm('Slow / unresponsive', 'train W22-W31')}, Boot / power {posm('Boot / power', 'train W22-W31')}, Freezing {posm('Freezing / hanging', 'train W22-W31')}, Wi-Fi {posm('Wi-Fi', 'train W22-W31')}, "
      f"Crash {posm('Crash / blue screen / restart', 'train W22-W31')}, Battery {posm('Battery / charger', 'train W22-W31')}, Disk {posm('Disk space / storage', 'train W22-W31')}, Driver reinstall {posm('Driver reinstall', 'train W22-W31')}; "
      f"only Slow ({posm('Slow / unresponsive', 'validation W32-W36')}), Boot / power ({posm('Boot / power', 'validation W32-W36')}) and Freezing ({posm('Freezing / hanging', 'validation W32-W36')}) have 30 or more validation positives (Windows: 7 of 8).")
    both = est.loc[est["step"] == "Both together", "mac_estimate"].iloc[0]
    a(f"- **Build cost** (estimate, nothing was built): {both.split(';')[0]}. The work is code: a Mac population, Mac profile coding, a decision on PRESENCE (section 4.4).")
    a("- **Recommendation: build a Mac model now, small and separate** (section 4.5): Macs only, no PRESENCE, the arms A1 / A2 / A3r / A4_noPRES on what Macs have; Slow, Boot / power and Freezing are measurable, Wi-Fi, Crash, Disk and Battery are indicative only, Driver reinstall cannot be modelled; "
      "Macs join the weekly list only if the Mac model beats the Mac profile-and-history baseline at the same alert count on W32-W36.\n")

    # ------------------------------------------------------------------ 1. population
    a("## 1. Population (item 1)\n")
    a("**Definitions.** Registry = `data/store/fleet/pcs.parquet` (one row per PC; 439,223 rows, the same count as the BigQuery check). Mac = registry exclusion `Mac` (active) or `Mac (retired)`; Windows = `in_population` (active 313,613 and retired 45,120, the frame's population); "
      "Other = the rest (virtual machines, other chassis, no profile). 'Reading days' = distinct telemetry days; 'eligible' = 7 or more reading days in the 43-day window ending the day before a Saturday S (W22-W36), the frame's rule; "
      "'never 7 days' = not eligible at any Saturday W22-W36. The counts were checked against IMPROVE_V2 section 6 (section 5 below).\n")
    rows = []
    for name in ("Windows active", "Windows retired", "Mac active", "Mac retired"):
        r = g.loc[name]
        rows.append([name, n0(r["pcs"]), n0(r["with_serial"]), n0(r["with_model"]), n0(r["with_os"]), n0(r["reading_days_in_W22_W36"]), n0(r["eligible_at_some_saturday"]), n0(r["never_7_days"]), p1(r["share_never_7_days"]), n0(r["no_reading_at_all"])])
    oth_pop = pg[pg["class"] == "Other"]
    rows.append([f"Other ({len(oth_pop)} groups)", n0(oth_pop["pcs"].sum()), n0(oth_pop["with_serial"].sum()), n0(oth_pop["with_model"].sum()), n0(oth_pop["with_os"].sum()), n0(oth_pop["reading_days_in_W22_W36"].sum()),
                 n0(oth_pop["eligible_at_some_saturday"].sum()), n0(oth_pop["never_7_days"].sum()), p1(oth_pop["never_7_days"].sum() / oth_pop["pcs"].sum()), n0(oth_pop["no_reading_at_all"].sum())])
    a(md(["group", "PCs", "with a serial", "with a model", "with an OS name", "PCs with readings in W22-W36", "eligible at some Saturday", "never 7 days", "share never 7 days", "no reading at all (W16-W36)"], rows))
    a(f"\n**How Macs are identified** (registry; `pop_mac_signals.csv`, `readiness_registry_fields.csv`). Active Macs: `operating_system` = `macOS` ({n0(sig_os.get('macOS'))}; {n0(sig_os.get('macOS)'))} more carry the malformed variant `macOS)`), "
      f"`manufacturer` = `Apple` ({n0(apple)}), and `model` and `chassis_type` both hold the Apple model identifier (for example `Mac16,7`): "
      f"{n0(mac_model_usable)} active Macs have a usable model, {mac_models_distinct} distinct identifiers (Windows active: {win_models_distinct} model names); the 2 most common cover {p0(top2_share)} of the active Macs and the 10 most common {p0(top10_share)}. "
      f"The OS name, the manufacturer and the model or chassis agree for {n0(agree)} of {n0(mac_a['pcs'])} active Macs. "
      f"**Retired Macs** keep only the OS name ({n0(sig_os_r.get('macOS'))} `macOS`, {n0(sig_os_r.get('macOS)'))} `macOS)`) and the chassis field ({n0(mac_chassis_ret)} usable, the same Apple identifier): no manufacturer, no model and no serial, "
      "so a retired Mac can only be linked to tickets by name. No Windows PC has a Mac signal and no Mac has a Windows OS name; 2 registry PCs outside both groups carry all three Mac signals (class Other). "
      "The BigQuery check found the same marks in the source (`operating_system` `macOS`, `manufacturer` `Apple`, a model such as `Mac16,7`) and counted 43,736 Macs with a device row over 17 Apr-6 Sep (this registry: 47,592 Macs, 43,724 with readings in W16-W36), "
      "plus 29 short host names that carry both a macOS and a Windows name: the 4 registry Macs that have 42 days of rows in each Windows-only daily table below (168 rows) are probably of that kind, not Mac readings.\n")
    a("**Linked to tickets** (all tickets of the store opened before 12 Sep 2026, linked to a registry PC by the project's rules; P = the population of tickets whose PC has readings before the ticket and whose links do not conflict, the population of the whole project):\n")
    rows = []
    for k in ("Windows", "Mac", "Other"):
        r = lts.loc[k]
        rows.append([k, n0(r["registry_pcs"]), n0(r["pcs_with_readings"]), n0(r["pcs_tied"]), p1(r["pcs_tied"] / r["registry_pcs"]), n0(r["tied_tickets"]), n0(r["p_tickets"]), n0(r["pcs_in_P"]), n1(r["P_tickets_per_1000_pcs_with_readings"]), p1(r["share_of_P_tickets"]), p1(r["share_of_pcs_with_readings"])])
    a(md(["class", "registry PCs", "PCs with readings", "PCs tied to a ticket", "share of registry", "tickets tied", "tickets in P", "PCs in P", "P tickets per 1,000 PCs with readings", "share of P tickets", "share of PCs with readings"], rows))
    a("\nBy linking rule (a PC can be tied by more than one rule; `pop_ticket_links_by_rule.csv`, `pop_link_concentration.csv`):\n")
    rows = []
    lcc = lc.set_index(["class", "rule"])
    for k in ("Mac", "Windows"):
        d = lr[lr["class"] == k].sort_values("tickets", ascending=False)
        for r in d.itertuples(index=False):
            rows.append([k, r.rule, n0(r.pcs), n0(r.tickets), n0(lcc.loc[(k, r.rule), "max_tickets_on_one_pc"]), n0(r.tickets_in_P), n0(r.tickets_in_P_8_issues), n0(r.tickets_in_P_device)])
    a(md(["class", "rule", "PCs", "tickets tied", "most tickets on one PC", "in P", "in P, one of the 8 issues", "in P, one of the 15 device issues"], rows, ["l", "l", "r", "r", "r", "r", "r", "r"]))
    mac_dev = tf.loc[("Mac", "e(i). device / hardware issues (8 + 7)"), "tickets"] / lts.loc["Mac", "pcs_with_readings"] * 1000
    win_dev = tf.loc[("Windows", "e(i). device / hardware issues (8 + 7)"), "tickets"] / lts.loc["Windows", "pcs_with_readings"] * 1000
    mac_8 = tf.loc[("Mac", "f.8 the 8 predicted issues (each ticket once)"), "tickets"] / lts.loc["Mac", "pcs_with_readings"] * 1000
    win_8 = tf.loc[("Windows", "f.8 the 8 predicted issues (each ticket once)"), "tickets"] / lts.loc["Windows", "pcs_with_readings"] * 1000
    short = lr[(lr["class"] == "Mac") & (lr["rule"] == "short name")].iloc[0]
    mac_t8 = tf.loc[("Mac", "f.8 the 8 predicted issues (each ticket once)"), "tickets"]
    a(f"\nMacs are {p1(lts.loc['Mac', 'share_of_pcs_with_readings'])} of the PCs that send readings but {p1(lts.loc['Mac', 'share_of_P_tickets'])} of the P tickets: {n1(lts.loc['Mac', 'P_tickets_per_1000_pcs_with_readings'])} P tickets per 1,000 PCs against "
      f"{n1(lts.loc['Windows', 'P_tickets_per_1000_pcs_with_readings'])} for Windows ({n1(lts.loc['Mac', 'P_tickets_per_1000_pcs_with_readings'] / lts.loc['Windows', 'P_tickets_per_1000_pcs_with_readings'])} times). "
      f"Most of that surplus is tickets of no device issue: the 15 device issues are {n1(mac_dev)} against {n1(win_dev)} tickets per 1,000 PCs with readings ({n1(mac_dev / win_dev)} times) and the 8 predicted issues {n1(mac_8)} against {n1(win_8)} ({n1(mac_8 / win_8)} times). "
      f"The short-name rule ties {n0(short['tickets'])} Mac tickets to {n0(short['pcs'])} PCs ({n0(lcc.loc[('Mac', 'short name'), 'max_tickets_on_one_pc'])} on one): short names of Macs are generic. It matters little for the 8 issues ({n0(short['tickets_in_P_8_issues'])} of "
      f"{n0(mac_t8)} Mac tickets, {p1(short['tickets_in_P_8_issues'] / mac_t8)}), but a Mac-only label count could leave that rule out. The links are the project's (`LINK_V2.md`); nothing was re-linked here.\n")

    # ------------------------------------------------------------------ 2. tables
    a("## 2. Table by table (item 2)\n")
    a("**Method.** For every daily table that feeds frame_v3b and every other Orion table held, the processed local table (`data/features/...`, `data/store/fleet/...`, `data/incoming/fleet_names/...`) was read with column and row filters (week files W16-W36 only), joined to the registry class, and summarised per class: "
      "**PCs covered** = PCs with a row in W22-W36; **days per PC** in W22-W36 (median; the period has 105 days, a weekly table has 15 weeks); **the share of the eligible PCs** of the class (7 or more telemetry days in the window) that also have 7 or more days in the table in the same 43-day window, mean over the 15 Saturdays W22-W36 "
      "(for a weekly table the presence week before the Saturday; for a change-day table the share with any change day); and the **fill** of every column used by the frame: the share of rows in W22-W36 with a usable value under the frame's own rule "
      "(-99999 and 99999 are no reading; battery health above 120 and cycles 65535 are no reading; a text value counts when it is not empty and not a marker such as `No Results`, `Sensor Error`, `Not Collected`, `N/A`, `TSE-Error`). "
      "'Windows' is the registry population. The fill of every column is in `tables_frame_fill.csv` and `tables_other_fill.csv`; the coverage in `tables_frame_coverage.csv` and `tables_other_coverage.csv`.\n")
    a("### 2.1 The tables that feed frame_v3b\n")
    rows = []
    for r in fam.itertuples(index=False):
        few_pcs, few_rows = r.mac_pcs_covered < 100, r.mac_rows_W22_W36 < 1000      # a median over a handful of PCs or a fill over a few rows says nothing: shown as "-"
        days = f"{'-' if few_pcs else n0(r.mac_median_units_per_pc)} / {n0(r.win_median_units_per_pc)}"
        if r.unit == "day" and not r.table.startswith(("apps_changes", "drivers_changes")):
            share = f"{p1(r.mac_share_7plus_days_in_window)} / {p1(r.win_share_7plus_days_in_window)}"
        else:
            share = f"{p1(r.mac_share_1plus_days_in_window)} / {p1(r.win_share_1plus_days_in_window)} (any row)"
        c50 = f"{'-' if few_rows else r.mac_columns_fill_50plus} / {r.win_columns_fill_50plus} of {r.columns_tested}"
        cmed = f"{'-' if few_rows else p0(r.mac_median_fill)} / {p0(r.win_median_fill)}"
        rows.append([f"`{r.table}`", r.group, n0(r.mac_rows_W22_W36), n0(r.mac_pcs_covered), n0(r.win_pcs_covered), days, share, c50, cmed, r.mac_verdict])
    a(md(["table", "group", "Mac rows W22-W36", "Mac PCs covered", "Windows PCs covered", "median days (weeks) per PC, Mac / Windows", "eligible PCs with 7+ days in the window, Mac / Windows", "columns filled 50% or more, Mac / Windows", "median column fill, Mac / Windows", "Mac rows?"], rows,
         ["l", "l", "r", "r", "r", "r", "r", "r", "r", "l"]))
    a("\n`-` = fewer than 100 Mac PCs (median days) or fewer than 1,000 Mac rows (fill): too few to say anything.")
    a("\nSources (the processed Orion table the frame reads; week files W16-W36; keys `pc_key`, or `host` for the local tables):\n")
    rows = [[f"`{r.table}`", r.label, f"`{r.folder}`", r.unit] for r in fam.itertuples(index=False)]
    a(md(["table", "what it is", "folder", "unit"], rows, ["l", "l", "l", "l"]))
    tel = fam_i.loc["telemetry"]
    a(f"\nNotes. (1) Where Macs have rows they report almost every day: telemetry has a median of {n0(tel['mac_median_units_per_pc'])} of the 105 days for Macs (a quarter of the Macs have {n0(tel['mac_p25_units_per_pc'])} days or fewer) against {n0(tel['win_median_units_per_pc'])} "
      f"({n0(tel['win_p25_units_per_pc'])} for the lower quarter) for Windows; {p1(tel['mac_pcs_covered'] / lts.loc['Mac', 'pcs_with_readings'])} of the Macs with readings are in the telemetry table in W22-W36. "
      f"(2) The {len(frame_no_mac)} tables without Mac rows are the local copies of the 7 source tables the BigQuery check found without Mac rows (driver errors, drivers, DHCP, GPU, hygiene checks, system events, wireless): the back-fill pull SQL had no operating-system filter, so the rows are missing at the source, not lost in the pulls. "
      "The 4 Mac PCs with 168 rows in five of them are the exception. (3) `perf_summary` ends at W30 for Macs and Windows alike and is dropped from frame_v3b for both. Per-table remarks:\n")
    for t, nt in FRAME_NOTES.items():
        a(f"- `{t}`: {nt}.")
    a("")
    a("### 2.2 Which columns are filled, Mac against Windows\n")
    a("Columns of the tables above where the fill differs by 20 points or more (tables with 1,000 or more Mac rows; every column is in `tables_frame_fill.csv`):\n")
    rows = []
    for t in fam["table"]:
        if fam_i.loc[t, "mac_rows_W22_W36"] < 1000:
            continue
        m = fill[(fill["table_id"] == t) & (fill["klass"] == "Mac")].set_index("column")["fill"]
        w = fill[(fill["table_id"] == t) & (fill["klass"] == "Windows")].set_index("column")["fill"]
        j = pd.concat([m.rename("mac"), w.rename("win")], axis=1)
        j["d"] = (j["mac"] - j["win"]).abs()
        for c, r in j[j["d"] >= 0.2].sort_values("d", ascending=False).iterrows():
            rows.append([f"`{t}`", f"`{c}`", p1(r["mac"]), p1(r["win"])])
    a(md(["table", "column", "Mac fill", "Windows fill"], rows, ["l", "l", "r", "r"]))
    a("\nAll other columns of these tables are within 20 points. Columns filled on Macs only (Mac 50% or more, Windows under 10%) and on Windows only (Windows 50% or more, Mac under 10%):\n")
    for r in fam.itertuples(index=False):
        if r.mac_50plus_but_windows_under_10:
            a(f"- `{r.table}`, Macs only: {r.mac_50plus_but_windows_under_10.replace('; ', ', ')}.")
        if r.windows_50plus_but_mac_under_10:
            a(f"- `{r.table}`, Windows only: {r.windows_50plus_but_mac_under_10.replace('; ', ', ')}.")
    a("\nThe columns of the tables with no Mac rows are empty for Macs (4 PCs at most).\n")
    a("### 2.3 Every other Orion table held\n")
    rows = []
    for r in othr.itertuples(index=False):
        if not r.opened:
            rows.append([f"`{r.table}`", r.label, "-", "-", "-", "-", "not opened: dated after W36"])
        else:
            verdict = r.mac_verdict + (f": {r.reason}" if r.reason else "")
            if r.mac_rows_W22_W36 == 0 and r.win_rows_W22_W36 == 0:
                fillc = ""                                              # no row in W22-W36 for either class
            else:
                fillc = f" (columns filled 50% or more, Mac / Windows: {'-' if r.mac_rows_W22_W36 < 1000 else r.mac_columns_fill_50plus} / {r.win_columns_fill_50plus} of {r.columns_tested})"
            rows.append([f"`{r.table}`", r.label, n0(r.mac_rows_W22_W36), n0(r.mac_pcs_covered), n0(r.win_pcs_covered), f"{p1(r.mac_share_1plus_days_in_window)} / {p1(r.win_share_1plus_days_in_window)}", verdict + fillc])
    a(md(["table", "what it is", "Mac rows W22-W36", "Mac PCs", "Windows PCs", "eligible PCs with any day in the window, Mac / Windows", "Mac rows?"], rows, ["l", "l", "r", "r", "r", "r", "l"]))
    a("\n`-` = fewer than 1,000 Mac rows: too few to give a fill.")
    yes_o = [t for t in othr["table"] if oth_i.loc[t, "mac_verdict"] == "yes"]
    part_o = [t for t in othr["table"] if oth_i.loc[t, "mac_verdict"].startswith("partial")]
    none_o = [t for t in othr["table"] if oth_i.loc[t, "mac_verdict"].startswith("no Mac")]
    notopen = [t for t in othr["table"] if not oth_i.loc[t, "opened"]]
    asn = ofill[(ofill["table_id"] == "apps_snapshots_local") & (ofill["klass"] == "Mac")].set_index("column")
    asn_w = ofill[(ofill["table_id"] == "apps_snapshots_local") & (ofill["klass"] == "Windows")].set_index("column")
    a(f"\nNotes. (1) Daily Mac readings: `{'`, `'.join(yes_o)}`. Partial (flagged-PC lists, snapshots or tables that start late): `{'`, `'.join(part_o)}`. No Mac rows (4 PCs at most): `{'`, `'.join(none_o)}`. "
      f"(2) The {len(notopen)} tables dated after W36 were not opened (the D3 slowness and stability predictions and targets from W37, the Intune certificates and user profiles from W42, the five tail pulls of W43-W44): the test and live weeks stay closed; "
      "the BigQuery check found 0 rows over 17 Apr-6 Sep, for any class, in the six D3 tables that start after the range. "
      f"(3) `d3_storage_predictions`, `d3_remediation` and `d3_tanium_targets` are lists of flagged PCs, not daily readings: Macs appear on them ({n0(oth_i.loc['d3_storage_predictions', 'mac_pcs_covered'])}, {n0(oth_i.loc['d3_remediation', 'mac_pcs_covered'])} and "
      f"{n0(oth_i.loc['d3_tanium_targets', 'mac_pcs_covered'])} PCs against {n0(oth_i.loc['d3_storage_predictions', 'win_pcs_covered'])}, {n0(oth_i.loc['d3_remediation', 'win_pcs_covered'])} and {n0(oth_i.loc['d3_tanium_targets', 'win_pcs_covered'])} Windows PCs). "
      f"(4) `d3_perf_category` is Mac-only in practice ({n0(oth_i.loc['d3_perf_category', 'mac_pcs_covered'])} Macs, {n0(oth_i.loc['d3_perf_category', 'win_pcs_covered'])} Windows PCs; {oth_i.loc['d3_perf_category', 'columns_tested']} columns, median fill {p1(oth_i.loc['d3_perf_category', 'mac_median_fill'])} on Macs). "
      f"(5) `apps_snapshots_s2` and `drivers_snapshots_s1` are single snapshots dated 13 Apr 2026, before the first window day (17 Apr): no row falls in W22-W36 for either class. The local application snapshots have two days inside W16-W36 (27 Jul and 24 Aug): "
      f"{n0(asn.loc['name', 'rows_W22_W36'])} Mac rows ({n0(oth_i.loc['apps_snapshots_local', 'mac_pcs_covered'])} Macs; name filled {p1(asn.loc['name', 'fill'])}, version {p1(asn.loc['version', 'fill'])}; Windows version {p1(asn_w.loc['version', 'fill'])}); "
      "the local driver snapshots, the driver presence and driver change tables hold no Mac.\n")
    a("Columns of these tables that differ between the classes (tables with 1,000 or more Mac rows; filled on Macs only = Mac 50% or more and Windows under 10%; Windows only = the other way round):\n")
    for t in othr["table"]:
        ro = oth_i.loc[t]
        if not ro["opened"] or ro["mac_rows_W22_W36"] < 1000:
            continue
        m = ofill[(ofill["table_id"] == t) & (ofill["klass"] == "Mac")].set_index("column")["fill"]
        w = ofill[(ofill["table_id"] == t) & (ofill["klass"] == "Windows")].set_index("column")["fill"]
        if ro["win_pcs_covered"] < 1000:
            a(f"- `{t}`: a Mac table in practice ({n0(ro['mac_pcs_covered'])} Macs against {n0(ro['win_pcs_covered'])} Windows PCs); {int((m >= 0.5).sum())} of its {len(m)} columns are filled 50% or more on Macs (median {p1(ro['mac_median_fill'])}).")
            continue
        j = pd.concat([m.rename("mac"), w.rename("win")], axis=1)
        mo = list(j[(j["mac"] >= 0.5) & (j["win"].fillna(0) < 0.1)].index)
        wo = list(j[(j["win"] >= 0.5) & (j["mac"].fillna(0) < 0.1)].index)
        if mo:
            a(f"- `{t}`, filled on Macs only: {', '.join(f'`{c}`' for c in mo)}.")
        if wo:
            a(f"- `{t}`, Windows only: {', '.join(f'`{c}`' for c in wo)}.")
        if not mo and not wo:
            a(f"- `{t}`: no column differs in that way (columns filled 50% or more, Mac / Windows: {int((m >= 0.5).sum())} / {int((w >= 0.5).sum())} of {len(m)}).")
    a("")
    dd = dix.set_index("file")
    pp = "results/issue_b_refresh/population/P.parquet"
    a(f"Derived files that hold Macs (`tables_derived_index.csv`): `data/cases/sat_coverage_d6_*` (a Saturday coverage list of all classes: {n0(dd.loc['data/cases/sat_coverage_d6_g1_w45.parquet', 'pcs_Mac'])} Macs), `data/store/fleet/pcs_base.parquet` (the registry base: {n0(dd.loc['data/store/fleet/pcs_base.parquet', 'pcs_Mac'])} active Macs) "
      f"and the population P ({n0(dd.loc[pp, 'rows_Mac'])} Mac tickets on {n0(dd.loc[pp, 'pcs_Mac'])} PCs of {n0(p_whole)} tickets over the whole store; {n0(lts.loc['Mac', 'p_tickets'])} before 12 Sep). "
      "The frame files (`frame_R1*`, `eligible_all`, `rows_train`, `rows_validation`, the add-on frames, the frame_v3b inputs) hold Windows PCs only.\n")
    a("### 2.4 Which families and groups exist for Macs\n")
    names = {"telemetry": "CORE: fleet telemetry (13 readings)", "events": "EVENTS: D3 events", "system_events": "EVENTS: D3 system events (Windows event log)", "battery": "NEW 1: battery", "hygiene": "NEW 2: disk hygiene",
             "perf_summary": "NEW 3: performance summary", "wifi": "NEW 4: Wi-Fi", "netadapter": "NEW 5: network adapters", "dhcp": "NEW 6: DHCP", "crash": "NEW 7: application crashes",
             "topproc": "NEW 8: top processes", "appperf": "NEW 9: application performance", "drverr": "NEW 10: driver errors", "gpu": "NEW 11: GPU", "perfevent": "NEW 12: performance events",
             "apps_changes": "NEW: application change counts", "drivers_changes": "NEW: driver change counts", "apps_presence": "PRESENCE: 100 application flags", "drivers_presence": "PRESENCE: 100 driver flags",
             "profile (registry + device table)": "PROFILE: registry and D3 device table", "history (P tickets)": "HISTORY: P tickets"}
    rows = []
    for r in rfam.itertuples(index=False):
        if r.family == "all inputs":
            continue
        rows.append([names[r.family], n0(r.candidate_inputs), n0(r.windows_kept), f"{n0(r.mac_available_of_candidates)} / {n0(r.mac_available_of_windows_kept)}", n0(r.mac_recode), n0(r.mac_near_constant), n0(r.mac_not_available), exists_label(r), fnotes.get(r.family, "")])
    rows.append(["**all inputs**", n0(allin["candidate_inputs"]), n0(allin["windows_kept"]), f"{n0(allin['mac_available_of_candidates'])} / {n0(allin['mac_available_of_windows_kept'])}", n0(allin["mac_recode"]), n0(allin["mac_near_constant"]), n0(allin["mac_not_available"]), "", ""])
    a(md(["family or group", "candidate inputs", "kept for Windows", "Mac source as is: of candidates / of kept", "needs Mac recoding (candidates)", "near-constant on Macs (candidates)", "not available (candidates)", "exists for Macs?", "note"], rows,
         ["l", "r", "r", "r", "r", "r", "r", "l", "l"]))
    a("\nBy group (inputs kept for Windows; `readiness_inputs_by_group.csv`, `tables_family_summary.csv`):\n")
    rows = []
    for r in rgrp.itertuples(index=False):
        rows.append([r.group, n0(r.candidate_inputs), n0(r.windows_kept), n0(r.mac_available_of_windows_kept), n0(r.mac_recode_of_windows_kept), n0(r.mac_near_constant_of_windows_kept), n0(r.mac_not_available_of_windows_kept), group_verdict[r.group]])
    a(md(["group", "candidates", "kept for Windows", "Mac source as is", "to recode", "near-constant", "not available", "exists for Macs?"], rows, ["l", "r", "r", "r", "r", "r", "r", "l"]))
    a("")
    a("### 2.5 Columns filled under 50% on Macs (tables with Mac rows)\n")
    a("Mac fill / Windows fill; every other column of these tables is filled 50% or more on Macs.\n")
    for t in fam["table"]:
        if fam_i.loc[t, "mac_rows_W22_W36"] < 1000:
            continue
        m = fill[(fill["table_id"] == t) & (fill["klass"] == "Mac")].set_index("column")["fill"]
        w = fill[(fill["table_id"] == t) & (fill["klass"] == "Windows")].set_index("column")["fill"]
        low = m[m < 0.5].sort_values()
        if len(low) == 0:
            a(f"- `{t}`: " + (f"all {len(m)} columns are" if len(m) > 1 else "its only column is") + " filled 50% or more on Macs.")
        else:
            a(f"- `{t}` ({len(low)} of {len(m)}): " + ", ".join(f"`{c}` ({p1(v)} / {p1(w.get(c, np.nan))})" for c, v in low.items()) + ".")
    a("")

    # ------------------------------------------------------------------ 3. tickets
    a("## 3. Tickets on Macs (item 3)\n")
    a("**Definitions** (those of `FUNNEL_AND_HOURS.md`). Tickets of the population P by the Saturday window of `opened`: W05-W21 (before the frame), train W22-W31, validation W32-W36; tickets opened before 12 Sep 2026 only. "
      "**Each ticket once**: a ticket that fits several issues is counted under the first in the order Slow, Driver reinstall, Wi-Fi, Disk, Freezing, Crash, Boot / power, Battery for the 8 predicted issues, then PC whole-unit, Monitor, Network, Component failure, PC offline, Windows OS issue, Memory (RAM) for the 7 left-out device issues; "
      "'every issue it fits' counts a ticket under each issue (`tickets_by_block_issue_fits.csv`). **Hours** = resolved minus opened, no cap; a ticket with no resolved time has no hours. Class = the registry class of the PC the ticket is tied to. "
      "Every count equals FUNNEL_AND_HOURS (the 8 issues: 6,527 / 4,686 / 1,798 tickets; every issue and block, hours to 0.1; section 5).\n")
    a("### 3.1 Mac, Windows and the rest, W05-W36\n")
    rows = []
    for step in ("d. population P (every issue and none)", "e(i). device / hardware issues (8 + 7)", "f.8 the 8 predicted issues (each ticket once)", "f.7 the 7 left-out device issues (each ticket once)"):
        d = tfun[tfun["step"] == step].set_index("class")
        rows.append([step, n0(d.loc["Mac", "tickets"]), n0(d.loc["Mac", "pcs"]), n0(d.loc["Windows", "tickets"]), n0(d.loc["Other", "tickets"]), n0(d.loc["All", "tickets"]), p1(d.loc["Mac", "tickets"] / d.loc["All", "tickets"]),
                     n0(d.loc["Mac", "hours"]), n0(d.loc["All", "hours"]), p1(d.loc["Mac", "hours"] / d.loc["All", "hours"]), n2(d.loc["Mac", "median_hours"]), n2(d.loc["Windows", "median_hours"]), n1(d.loc["Mac", "mean_hours"]), n1(d.loc["Windows", "mean_hours"])])
    a(md(["step", "Mac tickets", "Mac PCs", "Windows tickets", "Other", "All", "Mac share of tickets", "Mac hours", "All hours", "Mac share of hours", "median h Mac", "median h Windows", "mean h Mac", "mean h Windows"], rows))
    a("\n### 3.2 The 8 predicted issues and the 7 left-out device issues on Macs, per block (each ticket once)\n")
    a("Summary (Mac tickets / all tickets, Mac share; Mac hours, Mac share of hours):\n")
    a(issue_matrix(sh, "8 predicted", C.ONCE_ORDER_8))
    a("")
    a(issue_matrix(sh, "7 left out", C.ONCE_ORDER_7))
    a("")
    a("Detail per block (with medians and means in hours, and the Mac tickets with no resolved time):\n")
    for b in BLOCKS:
        a(f"**{b}**\n")
        rows = []
        for grp, names_ in (("8 predicted", C.ONCE_ORDER_8), ("7 left out", C.ONCE_ORDER_7)):
            for issue in names_ + [f"TOTAL of the {grp}"]:
                r = sh.loc[(b, grp, issue)]
                bold = "**" if issue.startswith("TOTAL") else ""
                rows.append([f"{bold}{issue}{bold}", n0(r["mac_tickets"]), n0(r["all_tickets"]), p1(r["mac_share_of_tickets"]), n0(r["mac_hours"]), n0(r["all_hours"]), p1(r["mac_share_of_hours"]), n2(r["mac_median_hours"]), n2(r["windows_median_hours"]),
                             n1(r["mac_mean_hours"]), n1(r["windows_mean_hours"]), n0(r["mac_no_resolved"])])
        a(md(["issue", "Mac tickets", "all tickets", "Mac share", "Mac hours", "all hours", "Mac share of hours", "median h Mac", "median h Windows", "mean h Mac", "mean h Windows", "Mac with no resolved time"], rows))
        a("")

    def rng(issue, col="mac_share_of_tickets", grp="8 predicted", nd=0):
        v = [float(sh.loc[(b, grp, issue), col]) for b in BLOCKS]
        return f"{100 * min(v):.{nd}f}% to {100 * max(v):.{nd}f}%"

    t7lo, t7hi = min(float(tot7[b]["mac_share_of_tickets"]) for b in BLOCKS), max(float(tot7[b]["mac_share_of_tickets"]) for b in BLOCKS)
    t8lo, t8hi = min(float(tot8[b]["mac_share_of_tickets"]) for b in BLOCKS), max(float(tot8[b]["mac_share_of_tickets"]) for b in BLOCKS)
    f8 = tf.loc[("Mac", "f.8 the 8 predicted issues (each ticket once)")]
    f8a = tf.loc[("All", "f.8 the 8 predicted issues (each ticket once)")]
    slow = lambda blk, col: n0(sh.loc[(blk, "8 predicted", "Slow / unresponsive"), col])
    a(f"Reading. Mac tickets are {100 * t8lo:.0f}% to {100 * t8hi:.0f}% of the 8-issue tickets and {100 * t7lo:.0f}% to {100 * t7hi:.0f}% of the 7 left-out ones in every block; the shares are highest for Battery ({rng('Battery / charger')}), "
      f"Boot / power ({rng('Boot / power')}), Freezing ({rng('Freezing / hanging')}) and Wi-Fi ({rng('Wi-Fi')}), lowest for Driver reinstall ({rng('Driver reinstall')}) and Disk ({rng('Disk space / storage')}). "
      f"Hours are a smaller share than tickets ({p0(tot8['train W22-W31']['mac_share_of_hours'])} in training and {p0(tot8['validation W32-W36']['mac_share_of_hours'])} in validation against {p0(tot8['train W22-W31']['mac_share_of_tickets'])} and {p0(tot8['validation W32-W36']['mac_share_of_tickets'])} of the tickets) "
      f"because most Mac tickets close within an hour (median {n2(tot8['train W22-W31']['mac_median_hours'])} h in training, {n2(tot8['validation W32-W36']['mac_median_hours'])} h in validation; over W05-W36 the Mac share is {p1(f8['hours'] / f8a['hours'])} of the 8-issue hours against "
      f"{p1(f8['tickets'] / f8a['tickets'])} of the tickets). The Mac mean is below the Windows mean in every block for Freezing, Boot / power and Crash; for Slow it is not "
      f"(Mac {slow('train W22-W31', 'mac_mean_hours')} h against Windows {slow('train W22-W31', 'windows_mean_hours')} h in training, {slow('validation W32-W36', 'mac_mean_hours')} h against {slow('validation W32-W36', 'windows_mean_hours')} h in validation). "
      f"Among the 7 left-out issues Macs are {p0(sh.loc[('train W22-W31', '7 left out', 'Network connectivity'), 'mac_share_of_tickets'])} of the Network connectivity tickets in training but almost none of the PC offline tickets "
      f"({n0(sh.loc[('train W22-W31', '7 left out', 'PC offline'), 'mac_tickets'])} of {n0(sh.loc[('train W22-W31', '7 left out', 'PC offline'), 'all_tickets'])} in training, {n0(sh.loc[('validation W32-W36', '7 left out', 'PC offline'), 'mac_tickets'])} of {n0(sh.loc[('validation W32-W36', '7 left out', 'PC offline'), 'all_tickets'])} in validation) and "
      f"{rng('PC whole-unit / hardware replacement', 'mac_share_of_hours', '7 left out', 1)} of the PC whole-unit hours.\n")
    a("### 3.3 Mac active, Mac retired and how concentrated the tickets are\n")
    rows = [[r.block, r.group, n0(r.tickets_8_issues), n0(r.hours_8_issues), n0(r.tickets_7_left_out), n0(r.hours_7_left_out)] for r in tmr.itertuples(index=False)]
    a(md(["block", "group", "8-issue tickets", "hours", "7 left-out tickets", "hours"], rows, ["l", "l", "r", "r", "r", "r"]))
    a("\nTickets per PC among the 8-issue tickets (each once; counts only):\n")
    tc = tconc.set_index(["class", "block"])
    rows = [[r["class"], r["block"], n0(r["tickets"]), n0(r["pcs"]), n0(r["max_tickets_on_one_pc"]), n0(r["pcs_with_3_or_more"]), p1(r["share_on_the_10_busiest_pcs"])] for _, r in tconc.iterrows()]
    a(md(["class", "block", "tickets", "PCs", "most tickets on one PC", "PCs with 3 or more", "share on the 10 busiest PCs"], rows, ["l", "l", "r", "r", "r", "r", "r"]))
    cr_v = cells.loc[("Mac retired", "validation W32-W36", "8 predicted issues")]
    cr_t = cells.loc[("Mac retired", "train W22-W31", "8 predicted issues")]
    a(f"\nOne Mac PC carries {n0(tc.loc[('Mac', 'validation W32-W36'), 'max_tickets_on_one_pc'])} of the {n0(tc.loc[('Mac', 'validation W32-W36'), 'tickets'])} validation tickets (and {n0(tc.loc[('Mac', 'W05-W21'), 'max_tickets_on_one_pc'])} of the {n0(tc.loc[('Mac', 'W05-W21'), 'tickets'])} in W05-W21): a repeat caller or a mislinked name. "
      f"In the frame a PC-Saturday is one row, and the busiest Mac PC has {n0(mtr['max_case_saturdays_on_one_pc'])} case Saturdays in training and {n0(mva['max_case_saturdays_on_one_pc'])} in validation (Windows {n0(wtr['max_case_saturdays_on_one_pc'])} and {n0(wva['max_case_saturdays_on_one_pc'])}), "
      f"so the label counts are not driven by a few PCs. The Mac retired tickets ({n0(cr_t['tickets'])} in training, {n0(cr_v['tickets'])} in validation) have almost no readings: {n0(cr_t['in_eligible_cell'])} of {n0(cr_t['tickets'])} in training and {n0(cr_v['in_eligible_cell'])} of {n0(cr_v['tickets'])} in validation sit in an eligible PC-Saturday.\n")

    # ------------------------------------------------------------------ 4. readiness
    a("## 4. Readiness: could a Mac model be built from what we hold? (item 4)\n")
    a("**Replication.** The frame's row rules (`src/ew/issue_b2/rows.py`) were replicated on the registry and the telemetry day counts: eligible = 7 or more reading days in the 43-day window ending the day before the Saturday; label = a P ticket of the issue opened in [S, S+7); case = any of the 8; "
      "a PC with only excluded-issue tickets is dropped; healthy rows = 20 (training) or 50 (validation) times the cases of the same number of reading days, capped by the healthy PCs of that stratum. "
      f"Run on the Windows population it reproduces `saturday_counts.csv` in every one of the 15 weeks (eligible PCs, cases, excluded-only, positives of the 8 issues), the {n0(4319176)} eligible PC-Saturdays and the totals of {n0(wtr['rows'])} and {n0(wva['rows'])} rows (section 5). "
      "The same code on Macs gives the numbers below.\n")
    a("### 4.1 Rows per week, cases and positives\n")
    rows = []
    for grp in ("Windows", macg, "Mac active", "Mac retired"):
        for b in ("train W22-W31", "validation W32-W36"):
            r = rb.loc[(grp, b)]
            rows.append([grp, b, n0(r["eligible_pcs_per_saturday_mean"]), n0(r["cases"]), n1(r["cases_per_saturday_mean"]), f"{n0(r['cases_per_saturday_min'])}-{n0(r['cases_per_saturday_max'])}", n0(r["healthy_kept"]), n0(r["rows"]), n0(r["rows_per_saturday_mean"]),
                         f"{n0(r['rows_per_saturday_min'])}-{n0(r['rows_per_saturday_max'])}", n2(r["case_rate_per_1000_eligible"]), n0(r["distinct_case_pcs"]), n0(r["max_case_saturdays_on_one_pc"]), p1(r["share_of_cases_on_10_busiest_pcs"])])
    a(md(["group", "block", "eligible PCs per Saturday", "cases", "cases per Saturday (mean)", "min-max", "healthy rows kept", "rows", "rows per Saturday (mean)", "min-max", "cases per 1,000 eligible PC-Saturdays", "distinct case PCs", "most case Saturdays on one PC", "cases on the 10 busiest PCs"], rows))
    a("\nPer Saturday for Macs (active and retired; `readiness_saturday_counts.csv` has every group):\n")
    rows = []
    pcols = [c for c in rsat.columns if c.startswith("positives_")]
    for _, r in rsat[rsat["group"] == macg].iterrows():
        rows.append([r["week"], r["block"].split(" ")[0], n0(r["eligible_pcs"]), n0(r["cases"]), n0(r["healthy_kept"]), n0(r["rows"])] + [n0(r[c]) for c in pcols])
    a(md(["week", "block", "eligible Macs", "cases", "healthy rows", "rows", "Slow", "Freezing", "Crash", "Boot / power", "Disk", "Driver reinstall", "Wi-Fi", "Battery"], rows))
    elig = lambda wk: n0(rsat[(rsat["group"] == "Mac active") & (rsat["week"] == wk)]["eligible_pcs"].iloc[0])
    a(f"\nMac training rows per week: {n0(mtr['rows_per_saturday_mean'])} on average ({n0(mtr['rows_per_saturday_min'])} to {n0(mtr['rows_per_saturday_max'])}), of which {n1(mtr['cases_per_saturday_mean'])} cases ({n0(mtr['cases_per_saturday_min'])} to {n0(mtr['cases_per_saturday_max'])}); "
      f"validation {n0(mva['rows_per_saturday_mean'])} rows a week ({n0(mva['rows_per_saturday_min'])} to {n0(mva['rows_per_saturday_max'])}), of which {n1(mva['cases_per_saturday_mean'])} cases ({n0(mva['cases_per_saturday_min'])} to {n0(mva['cases_per_saturday_max'])}) and 50 healthy rows per case. "
      f"Windows has {n0(wtr['rows_per_saturday_mean'])} and {n0(wva['rows_per_saturday_mean'])}. The Mac fleet that reports grows during the period (eligible active Macs: {elig('2026-W22')} in W22, {elig('2026-W36')} in W36). "
      f"Mac cases are {p1(mtr['cases'] / wtr['cases'])} (training) and {p1(mva['cases'] / wva['cases'])} (validation) of the Windows cases, from {p1(mtr['eligible_pc_saturdays'] / wtr['eligible_pc_saturdays'])} and {p1(mva['eligible_pc_saturdays'] / wva['eligible_pc_saturdays'])} of the eligible PC-Saturdays: "
      f"Macs have more cases per eligible PC ({n2(mtr['case_rate_per_1000_eligible'])} and {n2(mva['case_rate_per_1000_eligible'])} per 1,000 against {n2(wtr['case_rate_per_1000_eligible'])} and {n2(wva['case_rate_per_1000_eligible'])}). "
      f"The healthy supply is not a limit: with active and retired Macs together no stratum is short; with active Macs only {n0(rb.loc[('Mac active', 'validation W32-W36'), 'healthy_short_of_the_rule'])} of the {n0(mva['cases'] * 50)} validation healthy rows are missing. "
      f"Retired Macs add {n0(rb.loc[('Mac retired', 'train W22-W31'), 'cases'])} cases in training and {n0(rb.loc[('Mac retired', 'validation W32-W36'), 'cases'])} in validation: in practice the frame is the active Macs.\n")
    a("Positives per issue (PC-Saturdays with a ticket of the issue in [S, S+7); an issue can share a Saturday with another; `readiness_positives_by_issue.csv`):\n")
    rows = []
    for issue in C.TARGETS:
        mt, mv = pos.loc[(macg, "train W22-W31", issue)], pos.loc[(macg, "validation W32-W36", issue)]
        wt, wv = pos.loc[("Windows", "train W22-W31", issue)], pos.loc[("Windows", "validation W32-W36", issue)]
        rows.append([issue, n0(mt["positive_pc_saturdays"]), n0(mt["distinct_pcs"]), n0(mv["positive_pc_saturdays"]), n0(mv["distinct_pcs"]), "yes" if mv["positive_pc_saturdays"] >= 30 else "**no**", n0(wt["positive_pc_saturdays"]), n0(wv["positive_pc_saturdays"]), "yes" if wv["positive_pc_saturdays"] >= 30 else "no"])
    a(md(["issue", "Mac training positives", "distinct PCs", "Mac validation positives", "distinct PCs", "30 or more in validation (Mac)", "Windows training", "Windows validation", "30 or more (Windows)"], rows))
    under = [i for i in C.TARGETS if pos.loc[(macg, "validation W32-W36", i), "positive_pc_saturdays"] < 30]
    under_w = [i for i in C.TARGETS if pos.loc[("Windows", "validation W32-W36", i), "positive_pc_saturdays"] < 30]
    hw = lambda n: 100 * 1.96 * (0.25 / n) ** 0.5
    a(f"\nThe frame flags an issue whose validation count is under 30 as not reliable (`min_positives` 30, `flag_under_30_tickets` in the measures). For Macs {len(under)} of the 8 are under it ({', '.join(under)}), for Windows {len(under_w)} ({', '.join(under_w)}). "
      f"The training skip rule of the direct model is fewer than 3 positives or fewer than 3 negatives, so Driver reinstall ({posm('Driver reinstall', 'train W22-W31')} training positives) would be fitted on the edge and should not be offered. "
      "Each of the five out-of-fold folds (two weeks) holds about a fifth of the training positives, so the isotonic calibration of a Mac issue with 50 positives rests on about 10 per fold. "
      f"A 95% interval for a caught share of 50% is about plus or minus {hw(int(mva['cases'])):.0f} points on the {n0(mva['cases'])} Mac validation cases (Windows {n0(wva['cases'])}: {hw(int(wva['cases'])):.0f} points), "
      f"{hw(posm('Slow / unresponsive', 'validation W32-W36')):.0f} points for Slow ({posm('Slow / unresponsive', 'validation W32-W36')}), {hw(posm('Freezing / hanging', 'validation W32-W36')):.0f} for Freezing ({posm('Freezing / hanging', 'validation W32-W36')}), "
      f"{hw(posm('Wi-Fi', 'validation W32-W36')):.0f} for Wi-Fi ({posm('Wi-Fi', 'validation W32-W36')}) (normal approximation, a single share; a difference between two lists on the same cases is tighter).\n")
    a("Mac tickets that would still have no row (the PC-Saturday has fewer than 7 reading days), 8 issues, each ticket once:\n")
    rows = []
    for k in ("Windows", macg, "Mac active", "Mac retired"):
        for b in ("train W22-W31", "validation W32-W36"):
            r = cells.loc[(k, b, "8 predicted issues")]
            rows.append([k, b, n0(r["tickets"]), n0(r["in_eligible_cell"]), p1(r["share_in_cell"]), n0(r["no_cell_1_to_6_days"]), n0(r["no_cell_no_reading"]), n0(r["distinct_pc_saturday_cells"]), n0(r["hours"]), n0(r["hours_in_cell"])])
    a(md(["class", "block", "tickets", "in an eligible cell", "share", "no cell: 1-6 days", "no cell: no reading", "distinct PC-Saturday cells (= case rows)", "hours", "hours in a cell"], rows))
    cm_v, cm_t, cw_v = cells.loc[(macg, "validation W32-W36", "8 predicted issues")], cells.loc[(macg, "train W22-W31", "8 predicted issues")], cells.loc[("Windows", "validation W32-W36", "8 predicted issues")]
    a(f"\nA Mac frame would give a row to {p0(cm_v['share_in_cell'])} of the Mac validation tickets ({p0(cm_t['share_in_cell'])} in training) against {p0(cw_v['share_in_cell'])} for Windows: "
      f"{n0(cm_v['no_cell_1_to_6_days'] + cm_v['no_cell_no_reading'])} of the {n0(cm_v['tickets'])} validation tickets stay unscored ({n0(cm_v['no_cell_1_to_6_days'])} on PC-Saturdays with 1 to 6 reading days, {n0(cm_v['no_cell_no_reading'])} with none, "
      f"{n0(cells.loc[('Mac retired', 'validation W32-W36', '8 predicted issues'), 'tickets'])} of them on retired Macs), the same kind of loss that I4 of IMPROVE_V2 addresses for Windows ({n0(cw_v['no_cell_1_to_6_days'] + cw_v['no_cell_no_reading'])} of {n0(cw_v['tickets'])}: "
      "58 PCs seen before the Saturday with 0 to 6 reading days that I4 scores and 8 first seen after it or never). Today none of the 310 Mac validation tickets has a row.\n")
    a("### 4.2 Inputs available per family\n")
    a(f"Section 2.4 gives the count per family. The frame's input rules were applied to the Mac figures of step 2 as far as counts allow: not more than 90% empty (the share of eligible Macs with a value in the window, mean of W22, W27, W32, W36, must be 10% or more), a value in every week W16-W36, some value at all. "
      f"The same lookup on the Windows figures passes {pxy.iloc[0]['this_run']} of the {pxy.iloc[0]['of']} reading inputs the frame kept and rejects {pxy.iloc[1]['this_run']} of the {pxy.iloc[1]['of']} it dropped (the others were dropped for being constant or an exact copy, which the counts cannot show), so the Mac numbers are an upper bound. "
      f"The {n0(allin['windows_dropped'])} inputs dropped for Windows were not re-screened for Macs ({n0(allin['mac_available_of_candidates'] - allin['mac_available_of_windows_kept'])} of them have a Mac source).\n")
    a(f"What a Mac model would be built on (inputs kept for Windows that have a Mac source): CORE {n0(gi.loc['CORE', 'mac_available_of_windows_kept'])} (all 13 telemetry readings), EVENTS {n0(gi.loc['EVENTS', 'mac_available_of_windows_kept'])} (D3 events), "
      f"NEW {n0(gi.loc['NEW', 'mac_available_of_windows_kept'])} (battery {n0(fi.loc['battery', 'mac_available_of_windows_kept'])}, network adapters {n0(fi.loc['netadapter', 'mac_available_of_windows_kept'])}, crashes {n0(fi.loc['crash', 'mac_available_of_windows_kept'])}, "
      f"top processes {n0(fi.loc['topproc', 'mac_available_of_windows_kept'])}, application performance {n0(fi.loc['appperf', 'mac_available_of_windows_kept'])}, performance events {n0(fi.loc['perfevent', 'mac_available_of_windows_kept'])}, application change counts {n0(fi.loc['apps_changes', 'mac_available_of_windows_kept'])}), "
      f"HISTORY {n0(gi.loc['HISTORY', 'mac_available_of_windows_kept'])}, and the PROFILE inputs: {n0(gi.loc['PROFILE', 'mac_available_of_windows_kept'])} as they are (first seen, RAM, battery flag) and {n0(gi.loc['PROFILE', 'mac_recode_of_windows_kept'])} one-hot columns to recode "
      f"(model, manufacturer, chassis, OS: the registry has the Apple model identifier for {n0(mac_model_usable)} active Macs, one manufacturer and {n0(rr.loc[('operating_system', 'Mac active'), 'distinct_values'])} OS names, so about {MAC_PROFILE_NEW} model and OS columns would replace them); "
      f"the device role is empty for every Mac ({n0(n_role_kept)} role columns would be constant) and the store flag comes from the role: not available. "
      f"PRESENCE: {n0(fi.loc['apps_presence', 'mac_available_of_windows_kept'])} of the {n0(fi.loc['apps_presence', 'windows_kept'])} kept application flags have any variation worth using on Macs ({n0(rp.loc['Mac', 'names_present_in_50pct_or_more'])} names present in half of the PC-weeks or more, {n0(rp.loc['Mac', 'names_present_in_1pct_or_more'])} in 1% or more), "
      f"{n0(gi.loc['PRESENCE', 'mac_near_constant_of_windows_kept'])} are near-constant (present in under 1% of Mac PC-weeks) and the {n0(fi.loc['drivers_presence', 'windows_kept'])} driver flags have no Mac. That is about {n_lo} (A3r) to {n_hi} (A4_noPRES) inputs, {n_all} with those flags (A4), against {n0(WIN_RUNS['A3r'][0])} and {n0(WIN_RUNS['A4'][0])} for Windows. "
      f"Sources that hold Mac rows and that frame_v3b does not use: `d3_perf_category` ({oth_i.loc['d3_perf_category', 'columns_tested']} columns, Mac-only in practice), `hardware_model` of `device_extra` ({p1(hw_fill)} filled on Macs), "
      "the four memory-pressure columns of `d3_perf_extra`, and the D3 tables `d3_disk_latency` (from W33), `d3_app_perf_by_app` and `d3_users_all` (section 2.3).\n")
    det_i = rdet.set_index("input")
    top = det_i.loc[A3R_TOP20]
    ok = list(top.index[top["mac_status"] == "available"])
    ko = list(top.index[top["mac_status"] != "available"])
    a(f"Of the 20 inputs with the largest gain in A3r (`DIRECT_V1.md`, top-20 table), **{len(ok)} have a Mac source** (disk-capacity events, disk used, battery-health days, the battery flag, RAM, network-latency events and spread, application CPU rows, top-process load) "
      f"and **{len(ko)} do not**: Windows system events 219 and 7026 (4 inputs), hygiene disk errors (2), DHCP interfaces, GPU count, the device role, the store flag, and the disk-capacity day count of the performance events (only {p1(det_i.loc['nw_perfevent__pe_diskcap_ndays', 'mac_window_share'])} of eligible Macs have a value). "
      "So Disk, Battery and Slow keep some of their best Windows signals, Driver reinstall (system events 7026 and 219, driver presence) loses its main ones, and Wi-Fi has no Windows Wi-Fi input to lose (all 30 were dropped for Windows).\n")
    a("### 4.3 PRESENCE does not carry over\n")
    a(f"The 100 application names are the most common names of the fleet, in practice a Windows list. For the presence weeks before the Saturdays W22, W27, W32 and W36 ({n0(rp.loc['Mac', 'pc_weeks_with_a_row'])} Mac and {n0(rp.loc['Windows', 'pc_weeks_with_a_row'])} Windows PC-weeks with a row): "
      f"a Mac has a median of {n0(rp.loc['Mac', 'median_names_present'])} of the 100 names present (mean {n1(rp.loc['Mac', 'mean_names_present_of_100'])}), a Windows PC {n0(rp.loc['Windows', 'median_names_present'])} (mean {n1(rp.loc['Windows', 'mean_names_present_of_100'])}); "
      f"{n0(rp.loc['Mac', 'pc_weeks_under_10_names'])} of {n0(rp.loc['Mac', 'pc_weeks_with_a_row'])} Mac PC-weeks have fewer than 10 names; {n0(rp.loc['Mac', 'names_present_in_1pct_or_more'])} names are present in 1% of Mac PC-weeks or more ({n0(rp.loc['Mac', 'names_present_in_50pct_or_more'])} in half or more, "
      f"{n0(rp.loc['Mac', 'names_present_in_over_99pct'])} in over 99%), {n0(rp.loc['Mac', 'names_never_present'])} never. The driver presence tables hold no Mac PC at all. "
      f"A Mac list would have to be rebuilt from the {n1(asn.loc['name', 'rows_W22_W36'] / 1e6)} million Mac rows of the local application snapshots (two snapshots in range, 27 Jul and 24 Aug) or from daily installed-application pulls (not held, would need the VPN); "
      "the frame design already has arms without PRESENCE (A3r, A4_noPRES), and on Windows the flags did not help overall (`DIRECT_V1.md`: A3 1,161 against A3r 1,162 tickets in the top 3; in A4 they carry a large share of the gain for Driver reinstall, an issue Macs cannot model anyway), so the first Mac model can leave them out.\n")
    a("### 4.4 Time and disk to build a Mac frame and a Mac direct model (estimate, not built)\n")
    a("Same design: 43-day window, weekly Saturday, gap 1, XGBoost per issue (learning rate 0.03, depth 3, 200 rounds), one full fit and five out-of-fold fits per issue, isotonic calibration. This Mac: 12 CPUs, 38.65 GB RAM.\n")
    a(md(["step", "Windows reference", "scale used", "Mac estimate", "basis"], [[r.step, r.windows_reference, r.scale_used, r.mac_estimate, r.basis] for r in est.itertuples(index=False)], ["l", "l", "l", "l", "l"]))
    a("\nDirect arms (Mac inputs = the kept Windows inputs with a Mac source, plus about 33 Apple-model and OS columns in PROFILE; fit seconds = the Windows fit seconds x Mac inputs / Windows inputs x Mac training rows / 71,631):\n")
    rows = [[r.arm, n0(r.windows_inputs), n1(r.windows_fit_seconds), n0(r.mac_inputs_estimate), n0(r.mac_training_rows), n1(r.mac_fit_seconds_scaled)] for r in arms.itertuples(index=False)]
    a(md(["arm", "Windows inputs", "Windows fit seconds", "Mac inputs (estimate)", "Mac training rows", "Mac fit seconds (scaled)"], rows))
    a(f"\nThe Windows fit takes about 0.31 s per input at 71,631 rows (0.28 to 0.36 s over the six registered runs, `results/runs/index.parquet`); Mac training has {p1(mtr['rows'] / wtr['rows'])} of the rows. "
      f"A4_noPRES (A3r plus history) has no registered Windows run ({n0(arms_i.loc['A4_noPRES', 'windows_inputs'])} inputs): its Mac seconds are scaled from the seconds per input of A4. "
      "The scaling is linear in rows and inputs; the real time has a fixed part (isotonic calibration, writing, reports), hence the allowance. "
      "Computing is not the constraint: the free disk is above 32 GB against the 22 GB floor and the step-2 scan of every frame table needed a few hundred MB of temporary files.\n")
    a("### 4.5 Recommendation\n")
    a("**Build a Mac model now, as a small separate step** (frame and direct model for the Macs, same rules and settings, new names so nothing of the Windows results is touched), for these reasons:\n")
    a(f"1. Macs are the largest block of 8-issue tickets the early warning cannot see: {n0(tot8['validation W32-W36']['mac_tickets'])} of the 439 validation tickets with no frame row (301 on active Macs, 9 on retired; IMPROVE_V2 section 6), "
      f"{p0(tot8['validation W32-W36']['mac_share_of_tickets'])} of the validation tickets and {p0(tot8['validation W32-W36']['mac_share_of_hours'])} of their hours.")
    a(f"2. Everything needed is already on this Mac: 6 reading families, CORE, D3 events, battery (better filled than for Windows), HISTORY and a profile, for the {p1(mac_a['eligible_at_some_saturday'] / mac_a['pcs'])} of active Macs that are eligible at some Saturday; no pull and no VPN. "
      "The compute is minutes and the disk under 100 MB.")
    a("3. The Windows results say that the profile and the history carry much of the signal (`DIRECT_V1.md`: at 1% of the PCs A4 catches 257 tickets against 184 for the profile alone and 196 for the history alone), and both exist for Macs.")
    a(f"4. The Mac signal is not thin: {n2(mtr['case_rate_per_1000_eligible'])} and {n2(mva['case_rate_per_1000_eligible'])} cases per 1,000 eligible PC-Saturdays against {n2(wtr['case_rate_per_1000_eligible'])} and {n2(wva['case_rate_per_1000_eligible'])} for Windows, about {n0(mtr['cases_per_saturday_mean'])} cases a week.\n")
    a("Scope and limits to fix before the build (what the numbers above set):\n")
    a("- **Population:** the Mac rule of the frame: registry Macs, 7 reading days in 43; retired Macs add 10 cases in training and none in validation, so in practice the active Macs (an owner decision whether to keep the retired ones for symmetry with Windows).")
    a(f"- **Inputs:** CORE, EVENTS (D3 events only), NEW (6 families and the application change counts), HISTORY and a Mac PROFILE (Apple model identifier top 30 + other, OS name); **no PRESENCE** at first (3 of 100 names present), no Windows-only family. Arms: A1 (profile), A2 (history), A3r and A4_noPRES (A3r plus history), the set names of `configs/input_sets.yaml` (direct_v1 registered A3r and A4; A4_noPRES is defined there but has no registered run); "
      f"about {n_lo} to {n_hi} inputs.")
    a(f"- **Issues:** Slow ({posm('Slow / unresponsive', 'validation W32-W36')} validation positives), Boot / power ({posm('Boot / power', 'validation W32-W36')}) and Freezing ({posm('Freezing / hanging', 'validation W32-W36')}) can be measured; Wi-Fi ({posm('Wi-Fi', 'validation W32-W36')}), Crash ({posm('Crash / blue screen / restart', 'validation W32-W36')}), "
      f"Disk ({posm('Disk space / storage', 'validation W32-W36')}) and Battery ({posm('Battery / charger', 'validation W32-W36')}) are under the frame's 30 and would be reported as indicative only; **Driver reinstall ({posm('Driver reinstall', 'train W22-W31')} training and {posm('Driver reinstall', 'validation W32-W36')} validation positives) cannot be modelled** and should not be offered for Macs.")
    a(f"- **Coverage:** {n0(cm_v['no_cell_1_to_6_days'] + cm_v['no_cell_no_reading'])} of the {n0(cm_v['tickets'])} Mac validation tickets would still have no row; a low-reading row as in I4 would recover the {n0(cm_v['no_cell_1_to_6_days'])} with 1 to 6 days.")
    a("- **Adoption rule** (the one used for Windows): the Mac list must beat the Mac profile-and-history baseline (A1, A2, hardware-model risk) at the same alert count on W32-W36, with the same measures and 95% intervals as direct_v1 (tickets and hours in the top 3 and caught at 1% and 5% of the Macs); "
      f"the test weeks are scored once, at the end. If it does not, Macs stay on a hardware-model list (the 2 most common models cover {p0(top2_share)} of the Macs).")
    a("- **Not tested here:** whether a Windows model could score Macs (it cannot as built: PROFILE, PRESENCE and the Windows system events are missing), and a **pooled** frame with a Mac flag (+17.7% rows, same compute; a second arm worth trying because the shared families would learn from the Windows cases, with the Windows-only inputs flagged as missing instead of imputed).\n")
    a(f"**Why not later or leave Macs out.** Later buys nothing: the Mac weeks accumulate at about {n0(mva['cases_per_saturday_mean'])} cases a week, and it is the frame code that is missing, not data. Out of scope would leave {p0(tot8['validation W32-W36']['mac_share_of_tickets'])} of the validation tickets unseen at a cost of minutes of computing. "
      f"The argument for waiting is that Mac tickets are short (median {n2(tot8['validation W32-W36']['mac_median_hours'])} h; {p0(tot8['validation W32-W36']['mac_share_of_hours'])} of the hours), so the hours an alert can save are smaller than the ticket count suggests, and that only three issues can be measured; "
      "neither makes the first step expensive, and the adoption rule above answers both.\n")
    a("**Decisions that are the owner's:** (1) Mac active only, or active and retired as for Windows; (2) leave PRESENCE out for Macs, or rebuild a Mac application list from the snapshots; (3) report the four issues under 30 validation positives as indicative, or drop them; "
      "(4) run the pooled arm as well; (5) whether a Mac list is shown beside the Windows weekly list or merged into it.\n")

    # ------------------------------------------------------------------ 5. checks
    a("## 5. Checks\n")
    allchk = []
    for name, df in (("population (step 1)", chk_pop), ("tickets (step 3)", tchk), ("readiness (step 4)", rchk)):
        n_eq = int(df["equal"].astype(str).eq("True").sum())
        allchk.append((name, n_eq, len(df)))
    a("Every replication reproduces the earlier document it is compared with (`pop_checks.csv`, `tickets_checks.csv`, `readiness_checks.csv`): " + "; ".join(f"{n}: {e} of {t} equal" for n, e, t in allchk) + ". They include: the registry rows (439,223), the Mac and Windows groups (41,062; 6,530; 313,613; 45,120), "
      "the never-7-days and no-reading counts of IMPROVE_V2 section 6 for those four groups, the 141,739 tied tickets, the 131,689 and 108,316 tickets of P, the tickets and hours of every issue and block of FUNNEL_AND_HOURS (15 issues x 3 blocks), "
      "and for Windows every weekly count of `saturday_counts.csv`, the 4,319,176 eligible PC-Saturdays, the 71,631 and 65,943 rows and the 439 = 310 Mac + 63 Other + 66 Windows validation tickets with no frame row.\n")
    a("**Privacy.** No script of this step selects a ticket number, a ticket text or a user name (`s3_tickets.py` reads only the PC key, the opened and resolved times and the issue flags of the population P; the user table is read for counts of filled values only); the registry key and the host name stay in memory "
      "and `common.write_csv` refuses identifier column names. Before closing, every new text file of this step (this document, `reports/mac_check_v1/*`, the scripts) and the files of the BigQuery check (145 files in all) were also searched for any registry key, host name or serial "
      "(about 1.27 million values of 6 or more characters) and for ticket-like numbers, e-mail addresses, user paths and IP addresses: no hit.\n")
    # ------------------------------------------------------------------ 6. limits
    a("## 6. What this check did not do\n")
    a("- It read the processed local tables, not the raw pulls; the BigQuery check shows that the pull SQL had no operating-system filter and that the source holds no Mac rows in the seven Windows-only tables, so the raw files cannot hold more.")
    a("- Input availability for Macs applies the frame's empty-share, week and some-value rules to counts; the constant and exact-copy rules need the built frame, so the count of inputs is an upper bound. No Mac frame or model was built, so nothing here says how well a Mac model would do.")
    a("- The tables dated after W36 were not opened (test and live weeks) and the tickets opened from 12 Sep were not read.")
    a(f"- Ticket links are those of the project. Mac names are shorter and more generic (the short-name rule ties {n0(short['tickets'])} tickets to {n0(short['pcs'])} Macs), so a Mac label may carry more noise than a Windows one: the 8-issue tickets by link rule are "
      + ", ".join(f"{n0(lr[(lr['class'] == 'Mac') & (lr['rule'] == k)]['tickets_in_P_8_issues'].iloc[0])} {k}" for k in ("serial", "full name", "text name", "short name")) + ".")
    a("- The time and disk figures are scaled from the registered Windows runs and a measured scan, not measured on a Mac build.\n")
    # ------------------------------------------------------------------ 7. files
    a("## 7. Files\n")
    files = sorted(p.name for p in OUT.glob("*.csv"))
    a("`reports/mac_check_v1/` (aggregate counts only; `README.md` lists them): " + ", ".join(f"`{f}`" for f in files) + ".")
    a("Scripts: `docs/build_log/MAC_CHECK_V1_scripts/` (run from the project root with `.venv/bin/python -I`, one process at a time: `s1_population.py`, `s2a_frame_tables.py`, `s2b_other_tables.py`, `s3_tickets.py`, `s4_readiness.py`, `s4b_inputs.py`, `s5_render.py`; `common.py` and `tables.py` are shared). "
      "The scripts of the BigQuery check are in `docs/build_log/_mac_check/` (they hold the relative paths of their earlier place and were not changed or re-run).")
    DOC.write_text("\n".join(L) + "\n")
    C.log(f"wrote {DOC} ({len(L)} blocks); free disk {C.free_text()}")
    # README of the report folder
    lines = ["# reports/mac_check_v1", "",
             "Aggregate counts only (no PC name, serial, user name, ticket number or ticket text). Written by `docs/build_log/MAC_CHECK_V1_scripts/`; read with `docs/build_log/MAC_CHECK_V1.md` (the answer is its section 0).",
             "Prefixes: `pop_` step 1 (population, identification, ticket links), `tables_` step 2 (what each table holds for Macs), `tickets_` step 3 (tickets and hours), `readiness_` step 4 (rows, positives, inputs, estimate). "
             "Classes: Mac = registry exclusion `Mac` or `Mac (retired)`; Windows = the frame's population; Other = the rest. Weeks W16-W36 and tickets opened before 12 Sep 2026 only.", ""]
    missing = [f for f in files if f not in FILE_DESC]
    if missing:
        raise SystemExit(f"README: no description for {missing}")
    for f in files:
        lines.append(f"- `{f}`: {FILE_DESC[f]}")
    (OUT / "README.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
