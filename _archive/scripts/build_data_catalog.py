#!/usr/bin/env python3
"""docs/DATA_CATALOG.md: every source table we pulled (ServiceNow and every Orion table) and, for every column, which
pulls and weeks have it, its coverage per week, and where it is used - or that it is unused and why. Flags every
column that exists in only some pulls or weeks; ends with the unused columns that exist in every pull and week.

  python3 scripts/build_data_catalog.py [--sample N]

* Presence and coverage come from the raw files themselves (`data/raw/<source>/<table>/<week>/<pull>.jsonl.gz`): the
  first N rows (default 3,000) of every file are read and each column's non-null share is counted (a BigQuery JSON
  export leaves NULL fields out, so a column is "present" in a pull / week only if some sampled row has a value).
  Coverage per week = non-null share over the sampled rows of that week's files (all pulls together). The week is the
  raw folder: ISO week of load_date (October pulls, backfill), the ticket week (sep_incident_pull), `2026-W31_W37`
  (sep_controls), ISO week of sys_created_on (ServiceNow).
* Use: the curated readers below (USAGE / SNOW) plus a search of the current code for the column name, filed under the
  use the file serves (input, label rule, linking, ticket side, knowledge graph, monitoring, display). Pull scripts,
  this script, the privacy scan, the export and archive/ are not readers.
* Also writes docs/data_catalog_columns.csv (one row per table x column with every number).
Values are never printed.
"""

import argparse
import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402

# ---------------------------------------------------------------------------------------------------- curated readers
INPUT, LABEL, LINK, TSIDE, KG, MON, DISP, KEY = ("input", "label rule", "linking", "ticket side", "knowledge graph",
                                                 "monitoring", "display", "key")
USAGE = {
    **{("*", c): (KEY, "join keys: computer_name -> PC key, load_date -> day") for c in ("computer_name", "load_date")},
    **{("device_performance_daily_summary", c): (INPUT, f"telemetry reading {m} (9 summaries each)") for c, m in (
        ("performance_overall_score", "perf_score"), ("avg_cpu_utilization", "cpu_util"),
        ("avg_cpu_kernel_utilization", "cpu_kernel"), ("avg_cpu_queue_length", "cpu_queue"),
        ("avg_memory_utilization", "mem_util"), ("memory_pressure_avg", "mem_pressure"))},
    **{("device_daily_detail", c): (INPUT, f"telemetry reading {m} (9 summaries each)") for c, m in (
        ("disk_used_percent", "disk_pct"), ("disk_free_space_gb", "disk_free"), ("device_uptime_days", "uptime"))},
    ("device_daily_detail", "is_virtual"): (LINK, "row filter: virtual machines are left out (D10)"),
    ("device_daily_detail", "serial_number"): (LINK, "links tickets to PCs by serial; ambiguous-name check"),
    **{("device_daily_detail", c): (INPUT, "profile group input; profile history; knowledge-graph factor; alert display")
       for c in ("model", "manufacturer", "chassis_type", "operating_system")},
    ("device_daily_detail", "last_logged_in_user"): (INPUT, "personal group: distinct users in the window (counts only)"),
    ("device_daily_detail", "ad_primary_user"): (INPUT, "personal group: distinct primary users (counts only)"),
    ("device_performance_event_daily_summary", "event_category"): (INPUT, "telemetry readings event_total, event_netlat, "
                                                                          "event_appcrash, event_mem, event_netoutage"),
    ("device_performance_event_daily_summary", "event_match_count"): (INPUT, "same five readings (count)"),
    ("application_crash_daily_log", "crash_count"): (INPUT, "telemetry reading crash_count"),
    ("application_crash_daily_log", "process_name"): (INPUT, "de-duplication key of crash counts"),
}
SNOW = {
    "number": (KEY, "ticket key; de-duplication"), "opened_at": (LABEL, "reference date, week, label window"),
    "cmdb_ci": (LINK, "links the ticket to a PC by host name"), "u_serial_number": (LINK, "links the ticket to a PC by serial"),
    "short_description": (LABEL, "issue type -> device-health label; text model; duplicates"),
    "description": (LABEL, "issue type -> device-health label; text model"),
    "category": (LABEL, "issue type -> device-health label"), "subcategory": (LABEL, "issue type -> device-health label"),
    "close_notes": (TSIDE, "resolution -> likely-fix model target; physical-damage label rule"),
    "close_code": (TSIDE, "resolution"), "state": (LABEL, "known-problem rule; triage status"),
    "priority": (DISP, "triage, dashboard"), "resolved_at": (TSIDE, "triage, ticket status"),
    "closed_at": (TSIDE, "triage, ticket status"), "assignment_group": (TSIDE, "duplicate groups, triage"),
    "u_ci_class_name": (LABEL, "store-device removal rule; duplicate groups"),
    "parent_incident": (TSIDE, "duplicate-grouping ground truth"), "caller_id": (INPUT, "personal group: earlier callers (left out: leaky)"),
}
NOT_USED_WHY = {
    "computer_id": "Tanium internal id; pull bookkeeping", "dataproc_processed_ts": "source pipeline timestamp; bookkeeping",
    "tanium_collected_ts": "collection timestamp; bookkeeping", "week": "week bucket written by the pull (= file week)",
    "days_seen": "days seen in the week; first_seen / last_seen are used instead", "sys_id": "ServiceNow internal id",
    "sys_updated_on": "ServiceNow bookkeeping", "sys_created_on": "file week only (opened_at is the ticket's date)",
}
STORE_PULLS = {"option_a", "option_a_topup", "sep_incident_pull", "sep_controls", "oct_extend"}
GENERIC = {"state", "level", "source", "message", "status", "metric", "host", "day", "model", "number", "week", "cpu",
           "priority", "category", "name", "type", "value", "version", "country", "location", "active", "impact",
           "urgency", "cause", "notes", "description", "metric_name", "metric_value", "event_id"}
CODE = [
    (INPUT, ["src/orion_ew/features/", "scripts/build_features.py", "configs/features.yaml", "configs/data.yaml",
             "src/orion_ew/data/ingest.py"]),
    (LABEL, ["src/orion_ew/labels/", "configs/labels.yaml", "scripts/build_labels_v5.py"]),
    (LINK, ["scripts/build_data_store.py", "src/orion_ew/data/store.py"]),
    (TSIDE, ["src/orion_ew/ticketside/", "scripts/v5_ticket_side.py", "scripts/v5_duplicate_threshold.py",
             "configs/ticketside.yaml", "src/orion_ew/models/issue_type.py"]),
    (KG, ["src/orion_ew/explain/graph.py", "src/orion_ew/explain/memory.py", "scripts/v5_kg.py", "configs/explain.yaml"]),
    (MON, ["src/orion_ew/monitoring/", "configs/monitoring.yaml"]),
    (DISP, ["src/orion_ew/serving/", "dashboard/", "configs/serving.yaml"]),
]


def corpus():
    out = {}
    for cat, paths in CODE:
        for p in paths:
            q = ROOT / p
            files = [q] if q.is_file() else sorted(q.rglob("*.py")) + sorted(q.rglob("*.yaml")) if q.exists() else []
            for f in files:
                out[str(f.relative_to(ROOT))] = (cat, f.read_text(errors="ignore"))
    return out


def code_use(col, corp):
    pat = re.compile(rf"""["']{re.escape(col)}["']""") if col in GENERIC or len(col) < 5 else \
        re.compile(rf"\b{re.escape(col)}\b")
    hits = defaultdict(set)
    for path, (cat, text) in corp.items():
        if pat.search(text):
            hits[cat].add(path)
    return hits


# ---------------------------------------------------------------------------------------------------- raw scan
def scan(files, n):
    """{(pull, week): {"rows": sampled rows, "nonnull": {col: count}}} and the column order of first appearance."""
    res, order = {}, []
    for f in files:
        week, pull = f.parent.name, f.name.split(".")[0]
        nonnull, rows = defaultdict(int), 0
        with gzip.open(f, "rt", errors="ignore") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                rows += 1
                for k, v in r.items():
                    if k not in order:
                        order.append(k)
                    if v is not None and v != "":
                        nonnull[k] += 1
                if rows >= n:
                    break
        a = res.setdefault((pull, week), {"rows": 0, "nonnull": defaultdict(int)})
        a["rows"] += rows
        for k, v in nonnull.items():
            a["nonnull"][k] += v
    return res, order


def wk_label(w):
    return w.replace("2026-", "")


def table_section(source, table, files, n, corp, rows_out, unused_everywhere):
    res, order = scan(files, n)
    pulls = sorted({p for p, _ in res})
    weeks = sorted({w for _, w in res})
    per_week = {w: {"rows": sum(res[k]["rows"] for k in res if k[1] == w),
                    "nonnull": defaultdict(int)} for w in weeks}
    for (p, w), a in res.items():
        for c, v in a["nonnull"].items():
            per_week[w]["nonnull"][c] += v
    L = [f"### {table}", "", f"- Raw: `data/raw/{source}/{table}/`; pulls {', '.join(f'`{p}`' for p in pulls)}; "
         f"weeks {', '.join(wk_label(w) for w in weeks)}; {len(files)} files.", "",
         "| column | pulls with values | weeks with values | coverage per week (non-null share of sampled rows) | flag | use | why |",
         "|---|---|---|---|---|---|---|"]
    for c in order:
        cp = [p for p in pulls if any(res[(p, w)]["nonnull"].get(c) for w in weeks if (p, w) in res)]
        cw = [w for w in weeks if per_week[w]["nonnull"].get(c)]
        cov = {w: per_week[w]["nonnull"].get(c, 0) / per_week[w]["rows"] if per_week[w]["rows"] else 0 for w in weeks}
        # present in every (pull, week) file of the table that has rows?
        cells = [k for k in res if res[k]["rows"]]
        everywhere = all(res[k]["nonnull"].get(c) for k in cells)
        flag = "" if everywhere else ("**some pulls**" if len(cp) < len(pulls) else "") + \
            (" **some weeks**" if len(cw) < len(weeks) else "") or "**some pull-weeks**"
        if source == "snow":
            cur = SNOW.get(c)
        else:
            cur = USAGE.get((table, c)) or USAGE.get(("*", c))
        hits = {} if c in NOT_USED_WHY and not cur else code_use(c, corp)     # bookkeeping: dropped by the store build
        uses = ([cur[0]] if cur else []) + [k for k in hits if not cur or k != cur[0]]
        why = cur[1] if cur else ("; ".join(f"{k}: {', '.join(sorted(v))[:120]}" for k, v in hits.items()) if hits
                                  else NOT_USED_WHY.get(c, "pulled; no current reader"))
        use = ", ".join(uses) if uses else "unused"
        L.append(f"| `{c}` | {', '.join(cp) if len(cp) < len(pulls) else 'all'} | "
                 f"{', '.join(wk_label(w) for w in cw) if len(cw) < len(weeks) else 'all'} | "
                 f"{' '.join(f'{wk_label(w)[1:]}:{cov[w]:.2f}' for w in weeks)} | {flag.strip()} | {use} | {why} |")
        rows_out.append({"source": source, "table": table, "column": c, "pulls_with_values": "+".join(cp),
                         "table_pulls": "+".join(pulls), "weeks_with_values": "+".join(cw), "table_weeks": "+".join(weeks),
                         "every_pull_and_week": everywhere, "use": use, "why": why,
                         **{f"cov_{w}": round(cov[w], 4) for w in weeks}})
        store_cells = [k for k in cells if k[0] in STORE_PULLS]
        in_store = bool(store_cells) and all(res[k]["nonnull"].get(c) for k in store_cells) and \
            {k[0] for k in store_cells} >= (STORE_PULLS - {"oct_extend"})
        rows_out[-1]["every_store_pull_and_week"] = in_store
        if use == "unused" and (everywhere or in_store):
            unused_everywhere.append((source, table, c, NOT_USED_WHY.get(c, ""), everywhere, in_store))
    L.append("")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=3000)
    n = ap.parse_args().sample
    corp = corpus()
    rows_out, unused = [], []
    L = ["# Data catalog", "",
         "*Generated by `scripts/build_data_catalog.py` from the raw files (first "
         f"{n:,} rows of every file), the current code and the curated readers in the script. No values are shown. Every "
         "number is also in [data_catalog_columns.csv](data_catalog_columns.csv).*", "",
         "## How to read it", "",
         "- **Pulls.** Store pulls (uniform, used by v5.1): `option_a` (every monitored PC, all tables, 27 Jul - 9 Oct), "
         "`option_a_topup` (core tables for PCs first seen in W38-W41 tickets), `sep_incident_pull` (September per-ticket-"
         "week pull; week folder = ticket week, rows span ~30 days before it), `sep_controls` (September control pull, "
         "week folder `2026-W31_W37`), extended by `oct_extend` (8-21 Oct) and `backfill_extra` (missing extra-table "
         "runs). `fresh_controls` = 10,000 never-ticketed PCs (fresh-PC test only). `new_pcs` / `text_pcs` = PCs pulled "
         "because they had tickets (22 Oct; never used by v5.1). ServiceNow: `snow_week_pull` (weekly), `snow_gap_days_*`, "
         "`snow_refresh_*`.",
         "- **Coverage per week** = share of sampled rows of that week (all pulls) with a value. Low coverage of a "
         "column can be real (the field is often empty) or a collection difference (some pulls never send it): see "
         "*pulls with values*.",
         "- **Flag**: **some pulls** = at least one pull that has the table never sends the column; **some weeks** = "
         "missing in at least one week; **some pull-weeks** = in every pull and every week, but not in every pull-week "
         "file. A flagged column used as an input can give the pull away (`docs/RESULTS_v5.md`, v5.3 section).",
         "- **Use**: input (an input of the device-health model or an input group), label rule, linking (store build, "
         "PC keys, ticket links, row filters), ticket side (text / likely-fix / duplicates / triage), knowledge graph, "
         "monitoring, display (dashboard / API), key; *unused* = read by no current code (kept in the store).", "",
         "The store layers (`data/daily/telemetry/`, `data/daily/extra/<table>/`, `data/tickets/`, `data/daily/pcs.parquet`) "
         "and their derived columns are described in the README and [SPLITS.md](SPLITS.md).", "",
         "## Orion (Tanium) tables", ""]
    tables = sorted(p.name for p in (C.RAW / "orion").iterdir() if p.is_dir() and not p.name.startswith("_"))
    for t in tables:
        files = sorted((C.RAW / "orion" / t).glob("*/*.jsonl.gz"))
        L += table_section("orion", t, files, n, corp, rows_out, unused)
        print(t, len(files), flush=True)
    L += ["## ServiceNow incidents", ""]
    L += table_section("snow", "incidents", sorted((C.RAW / "snow" / "incidents").glob("*/*.jsonl.gz")), n, corp,
                       rows_out, unused)
    flagged = [r for r in rows_out if not r["every_pull_and_week"]]
    used_flagged = [r for r in flagged if r["use"] != "unused" and r["use"] != KEY]
    L += ["## Columns in only some pulls or weeks that are used", "",
          f"{len(flagged)} of {len(rows_out)} columns are missing from some pull, week or pull-week; {len(used_flagged)} "
          "of them are read by current code:", "", "| table | column | use | pulls with values | weeks with values |",
          "|---|---|---|---|---|"]
    for r in used_flagged:
        L.append(f"| {r['table']} | `{r['column']}` | {r['use']} | {r['pulls_with_values'].replace('+', ', ')} | "
                 f"{r['weeks_with_values'].replace('+', ', ').replace('2026-', '')} |")
    L += ["", "## Unused columns that exist in every pull and week", "",
          "*every pull* = a value in every pull-week file of the table, all pulls (incl. new_pcs, text_pcs, fresh_controls, "
          "backfill_extra); *every store pull* = in every pull-week file of the four store pulls (option_a, option_a_topup, "
          "sep_incident_pull, sep_controls; oct_extend where it has the table) - only the four core tables are in all four. "
          "Identifiers, timestamps and bookkeeping columns are listed but are not input candidates; ServiceNow fields "
          "describe tickets, not PCs.", "", "| source | table | column | every pull | every store pull | note |",
          "|---|---|---|:-:|:-:|---|"]
    for s, t, c, why, ev, st in unused:
        L.append(f"| {s} | {t} | `{c}` | {'yes' if ev else ''} | {'yes' if st else ''} | {why} |")
    L.append("")
    (ROOT / "docs" / "DATA_CATALOG.md").write_text("\n".join(L) + "\n")
    keys = sorted({k for r in rows_out for k in r}, key=lambda k: (k.startswith("cov_"), k))
    with open(ROOT / "docs" / "data_catalog_columns.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows_out)
    print(f"docs/DATA_CATALOG.md: {len(rows_out)} columns, {len(flagged)} flagged, {len(unused)} unused everywhere")


if __name__ == "__main__":
    main()
