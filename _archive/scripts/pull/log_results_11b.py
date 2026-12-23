#!/usr/bin/env python3
"""Prompt 11b - append this prompt's results to outputs/results/all_results.csv (one row per result; rows are only appended, never
rewritten or deleted). Every row is built from a saved file of runs/2026-10-23_pull/ or from the manifest. Run once, at the end.

columns: date, prompt, study, what_was_tried, setting_and_value, population, fold_or_week, metric, score, decision, source_file, seed
"""

import csv
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-23_pull"
OUT = ROOT / "outputs" / "results" / "all_results.csv"
COLS = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric", "score", "decision",
        "source_file", "seed"]
DATE, PROMPT = "2026-10-23", "11b history download"
rows = []


def add(study, tried, setting, pop, wk, metric, score, decision, src, seed=""):
    rows.append({"date": DATE, "prompt": PROMPT, "study": study, "what_was_tried": tried, "setting_and_value": setting, "population": pop,
                 "fold_or_week": wk, "metric": metric, "score": score, "decision": decision, "source_file": src, "seed": seed})


def js(name):
    return json.loads((RUN / name).read_text())


def rel(p):
    return str(Path(p).relative_to(ROOT))


# ---- 0a disk
cl = pd.read_csv(RUN / "disk_cleanup_fleet_history.csv")
for r in cl.itertuples():
    add("0a disk space", "remove a rebuildable cache", f"removed {r.removed_path.replace('<home>', '~')} ({r.files} files)", "this Mac",
        "", "bytes_removed", int(r.bytes), "removed; npm re-downloads on demand", "runs/2026-10-23_pull/disk_cleanup_fleet_history.csv")
add("0a disk space", "free space before and after the cache removal", "before", "this Mac", "", "free_gb", 23.69, "below the 25-26 GB target",
    "runs/2026-10-23_pull/disk_cleanup_fleet_history.csv")
add("0a disk space", "free space before and after the cache removal", "after", "this Mac", "", "free_gb", 32.82, "target met", "runs/2026-10-23_pull/disk_cleanup_fleet_history.csv")
add("0a disk space", "v6r intermediate files (models, examples)", "models/v6r_2026-10-23 + data/examples_v6r_2026-10-23", "project", "", "gb", 0.148,
    "not removed: too small to matter", "runs/2026-10-23_pull/superseded_raw_candidates.csv")
sc = pd.read_csv(RUN / "superseded_raw_candidates.csv")
for p, g in sc.groupby("pull"):
    add("0a disk space", "superseded raw pull files covered by fleet_uniform", p, "data/raw/orion", "", "bytes_candidate_for_external_storage", int(g.bytes.sum()),
        "not moved; nothing worth moving (0.83 GB in total) and no external volume mounted", "runs/2026-10-23_pull/superseded_raw_candidates.csv")

# ---- 1 earliest days
e = js("state_fleet_history.json")["earliest"]
for t, v in e.items():
    add("1 earliest day", "earliest load_date in each Orion core table", t, "Orion", "", "first_day", v["first_day"], "history capped at 1 May", "runs/2026-10-23_pull/state_fleet_history.json")
    add("1 earliest day", "days present before 27 Jul", t, "Orion", "", "days", v["days"], "", "runs/2026-10-23_pull/state_fleet_history.json")
pr = pd.read_csv(RUN / "snow_probe_counts.csv")
for r in pr.itertuples():
    add("1 earliest day", f"ServiceNow tickets created on one day ({r.probe})", f"date_filter {r.date_filter}", "ServiceNow API", r.day, "tickets", r.tickets,
        "wider filter needed for old days" if r.probe == "date_filter" else "first ticket 2016-10-11", "runs/2026-10-23_pull/snow_probe_counts.csv")
add("1 earliest day", "earliest ticket date the ServiceNow API returns", "binary search on day counts", "ServiceNow API", "", "first_day", "2016-10-11",
    "history capped at 1 Jun", "runs/2026-10-23_pull/snow_probe_counts.csv")

# ---- every query
for name in ("query_log_fleet_history.csv", "query_log_fleet_users.csv"):
    q = pd.read_csv(RUN / name)
    for r in q.itertuples():
        if r.status == "dry run":
            add("download queries", f"dry run {r.name}", "", "Orion", "", "dry_run_bytes", int(r.dry_run_bytes), f"${r.dry_run_cost_usd}", f"runs/2026-10-23_pull/{name}")
        else:
            add("download queries", f"query {r.name}", f"job {r.job_id}", "Orion", "", "billed_bytes", int(float(r.billed_bytes)) if r.billed_bytes == r.billed_bytes else "",
                f"{r.status}; ${r.billed_cost_usd}", f"runs/2026-10-23_pull/{name}")

# ---- 3 the equality test
t = js("state_fleet_history.json")["test"]
for rd, n in t["per_reading"].items():
    add("3 SQL vs local reader", "history query for 27-29 Jul vs ingest.parse_value on raw rows, last row wins (as ingest keeps)", rd, "5% of the fleet (19,131 PCs)",
        "2026-07-27..29", "pc_days_different", n, "differences only on PC-days with conflicting duplicate raw rows", "runs/2026-10-23_pull/state_fleet_history.json")
for rd, n in t["max_aggregate"]["differences"].items():
    add("3 SQL vs local reader", "same raw rows, same parse_value, max over duplicate rows (the SQL rule)", rd, "5% of the fleet (19,131 PCs)",
        "2026-07-27..29", "pc_days_different", n, "match: proceed with the full pull", "runs/2026-10-23_pull/state_fleet_history.json")
add("3 SQL vs local reader", "PC-days compared", "", "5% of the fleet", "2026-07-27..29", "pc_days", t["pc_days_compared"], "", "runs/2026-10-23_pull/state_fleet_history.json")
add("3 SQL vs local reader", "PC-days that differ from the last-row rule", "", "5% of the fleet", "2026-07-27..29", "pc_days_different", t["pc_days_with_a_difference"],
    f"all {t['differences_on_pc_days_with_duplicate_rows']} have duplicate raw rows; {t['differences_on_pc_days_without_duplicates']} without duplicates", "runs/2026-10-23_pull/history_test_differences.csv")

# ---- 3/4/5 history weeks
s = js("state_fleet_history.json")
for w in s["weeks"]:
    add("3 Orion history pull", "core readings, one row per PC per day, cleaned in BigQuery", "fleet_history", "fleet_uniform PCs", w["week"], "rows", w["rows"],
        f"pulled; {len(w['days'])} days {min(w['days'])}..{max(w['days'])}", "runs/2026-10-23_pull/state_fleet_history.json")
    add("3 Orion history pull", "PCs with a row", "fleet_history", "fleet_uniform PCs", w["week"], "pcs", w["pcs"], "", "runs/2026-10-23_pull/state_fleet_history.json")
    add("3 Orion history pull", "compressed size", "fleet_history", "fleet_uniform PCs", w["week"], "gz_bytes", w["gz_bytes"], "verified: sha256, decompressed hash, row count", "data/incoming/PULL_MANIFEST.csv")
add("3 Orion history pull", "output estimate vs written", "estimate (20.6 B/row x 29.06M PC-days x 1.25)", "fleet_uniform PCs", "", "gb", round(s["plan"]["est_output_gb"], 3),
    "fits", "runs/2026-10-23_pull/state_fleet_history.json")
add("3 Orion history pull", "output estimate vs written", "written", "fleet_uniform PCs", "", "gb", round(sum(w["gz_bytes"] for w in s["weeks"]) / 1e9, 3), "", "data/incoming/PULL_MANIFEST.csv")
add("3 Orion history pull", "rows of PCs outside the fleet list dropped", "", "Orion", "", "rows", s["run"]["dropped_not_in_fleet"], "", "runs/2026-10-23_pull/state_fleet_history.json")

# ---- 0b users and callers
cj = js("caller_check.json")
for k, v in cj["orion"].items():
    if isinstance(v, dict):
        for kk, vv in v.items():
            add("0b callers", f"Orion logged-in user: {k}", kk, "fleet PCs", kk if str(kk).startswith("2026") else "", "share" if "share" in k else "count", vv, "", "runs/2026-10-23_pull/caller_check.json")
    else:
        add("0b callers", "Orion logged-in user", k, "fleet PCs", "", "count_or_share", v, "", "runs/2026-10-23_pull/caller_check.json")
for k, v in cj["tickets"].items():
    if isinstance(v, dict):
        for kk, vv in v.items():
            add("0b callers", f"ServiceNow caller_id: {k}", kk, "tickets W35-W43 (871,174)", "", "share" if "share" in k else "count", vv, "", "runs/2026-10-23_pull/caller_check.json")
    else:
        add("0b callers", "ServiceNow caller_id", k, "tickets W35-W43", "", "count", v, "", "runs/2026-10-23_pull/caller_check.json")
for k, v in cj["match"].items():
    if isinstance(v, dict):
        for kk, vv in v.items():
            add("0b callers", f"caller vs Orion user: {k}", kk, "tickets W35-W43", "", "count", json.dumps(vv) if isinstance(vv, dict) else vv,
                "id.suffix callers do not match a PC user as they are; bare id and email do", "runs/2026-10-23_pull/caller_check.json")
    elif v is not None:
        add("0b callers", "caller vs Orion user", k, "tickets W35-W43", "", "count", v, "", "runs/2026-10-23_pull/caller_check.json")
cw = pd.read_csv(RUN / "caller_check_by_week.csv")
for r in cw.itertuples():
    add("0b callers", "PCs with a logged-in user that week", "fleet_users", "fleet PCs", r.wk, "pcs", int(r.pcs_with_user), "", "runs/2026-10-23_pull/caller_check_by_week.csv")
u = js("state_fleet_users.json")["users"]
add("0b callers", "weekly user pull (BigQuery, per PC and week)", "1 May - 21 Oct", "fleet PCs", "26 weeks", "pc_weeks", u["rows"], "pulled and verified", "runs/2026-10-23_pull/state_fleet_users.json")
add("0b callers", "weekly user pull: bytes billed", "", "fleet PCs", "", "billed_bytes", int(u["billed_bytes"]), "", "runs/2026-10-23_pull/state_fleet_users.json")
add("0b callers", "ServiceNow user table (name and email of callers)", "gateway routes /user/list, /sys_user/list, /incident/user", "ServiceNow gateway", "", "http_status", 400,
    "COULD NOT RUN: the gateway has no user route; the sys_user call in archive/tickets-subgraph needs another instance and credential. Needs the owner of the ServiceNow gateway or a sys_user export",
    "runs/2026-10-23_pull/pull_snow_history.log")

# ---- 2 ServiceNow history
sn = js("state_snow_history.json")
for key, v in sorted(sn.get("snow", {}).items()):
    add("2 ServiceNow history", "tickets of one week, newest first", "date_filter Last 365 days", "ServiceNow", key, "rows", v["rows"], "pulled; API totals equal rows: " + str(all(v["days"].get(d) == v["api_totals"].get(d) for d in v["days"])), "runs/2026-10-23_pull/state_snow_history.json")
mf = pd.read_csv(ROOT / "data" / "incoming" / "PULL_MANIFEST.csv", dtype=str)
mf = mf[mf.pull == "snow_history"]
for r in mf.itertuples():
    add("2 ServiceNow history", "compressed size and PCs named", "snow_history", "ServiceNow", r.week, "gz_bytes", int(r.size_bytes), f"{r.pcs} PCs named; verified", "data/incoming/PULL_MANIFEST.csv")
add("2 ServiceNow history", "how far it got", "limit 2 h", "ServiceNow", sn.get("reached", {}).get("week", ""), "elapsed_min", sn.get("reached", {}).get("elapsed_min", ""),
    json.dumps(sn.get("stopped", "no week left out")), "runs/2026-10-23_pull/state_snow_history.json")

OUT.parent.mkdir(parents=True, exist_ok=True)
new = not OUT.exists()
with open(OUT, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    if new:
        w.writeheader()
    w.writerows(rows)
print(f"appended {len(rows)} rows to {rel(OUT)}")
