#!/usr/bin/env python3
"""Prompt D4-local steps 5-7 and the records: the column-ledger closing check, docs/DATA_INVENTORY.md section 5
(complete window), the D4-source list in docs/NEXT_DOWNLOADS.md, the Prompt D4-local rows of docs/DECISIONS.md and one
row per check in outputs/results/all_results.csv (appended). Local files only."""

import csv
import json
import shutil
import time
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-25_D4local"
PROMPT = "Prompt D4-local"
RESULTS = ROOT / "outputs/results/all_results.csv"
HEADER = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric", "score",
          "decision", "source_file", "seed"]
POPN = 349720


def row(study, what, setting, period, metric, score, decision, src, pop="local files"):
    return {"date": str(date.today()), "prompt": PROMPT, "study": study, "what_was_tried": what, "setting_and_value": setting,
            "population": pop, "fold_or_week": period, "metric": metric, "score": score, "decision": decision, "source_file": src, "seed": ""}


def main():
    c = pd.read_csv(RUN / "local_counts.csv")
    g = pd.read_csv(RUN / "gaps.csv")
    s = pd.read_csv(RUN / "series.csv")
    tk = pd.read_csv(RUN / "tickets_days.csv")
    core = pd.read_csv(RUN / "core_b_days.csv")
    mac = pd.read_csv(RUN / "mac_logs_W42.csv")
    L = pd.read_csv(ROOT / "docs/COLUMN_LEDGER.csv", dtype=str, keep_default_na=False)
    # step 5: ledger closing
    x = L[L["pulled"].isin(["no", "only for some PCs or days"])]
    pulled = x["d3_decision"].isin(["pulled", "key kept", "already pulled (before D3)"])
    reason = (x["d3_reason"].str.strip() != "") | (~x["reason_not_pulled"].isin(["", "no recorded reason"]))
    neither = x[~pulled & ~reason]
    ledger = {"marked_no_or_some": int(len(x)), "now_pulled_or_key": int(pulled.sum()), "written_reason": int((~pulled & reason).sum()),
              "neither": int(len(neither)), "neither_list": neither[["table", "column"]].values.tolist()}
    (RUN / "ledger_closing.json").write_text(json.dumps(ledger, indent=1))
    # step 6: the complete-window table
    def cnt(cls, src_pred):
        return int(((g["class"] == cls) & src_pred).sum())
    rows6 = []
    # tickets
    tkf = tk[tk["file_count"] > 0]
    rows6.append(("Tickets (all ServiceNow files, created day)", tkf["day"].min(), tkf["day"].max(), len(tkf),
                  cnt("B", g["table"] == "tickets"), 0,
                  int(((g["class"] == "P") & (g["table"] == "tickets") & g["action"].str.startswith("check")).sum()),
                  int(((g["class"] == "S") & (g["table"] == "tickets")).sum()),
                  f"{int(tkf['file_count'].median()):,} tickets a day (median); API-checked equal on {int((tk['status'] == 'complete').sum())} of {len(tk)} days"))
    # core readings: raw union and store
    cr = core[pd.to_datetime(core["day"]) >= "2026-02-01"].groupby("day").agg(raw=("raw_pc_days", "sum"), store=("store_pc_days", "first"))
    rows6.append(("15 core readings (raw files, 1 Feb on)", cr.index.min(), cr.index.max(), len(cr),
                  int(((g["class"] == "B") & (g["table"] == "core readings (15)") & (g["period"] >= "2026-02-01")).sum()), 0, 0, 0,
                  f"{int(cr['raw'].median()):,} PCs a day (median), {cr['raw'].median() / POPN:.0%} of the {POPN:,} population PCs"))
    st = s[(s["table"] == "core_readings_daily") & (s["pull"] == "data/fleet/telemetry")].iloc[0]
    sp = c[(c["pull"] == "data/fleet/telemetry")]
    rows6.append(("15 core readings (store data/fleet/telemetry)", st["first"], st["last"], int(st["periods_held"]), 0, 0,
                  int(st["partial_periods"]), int(st["periods_missing"]),
                  f"{int(sp['pcs'].median()):,} PCs a day; {int(sp['pcs_in_population'].median()):,} of them population PCs ({sp['pcs_in_population'].median() / POPN:.0%})"))
    for r in s.itertuples():
        if r.table in ("incidents", "core_readings_daily"):
            continue
        sel = c[(c["layer"] == r.layer) & (c["table"] == r.table) & (c["pull"] == r.pull)]
        pip = sel["pcs_in_population"].median()
        name = f"{r.table} [{r.pull}]"
        src = (g["source"].str.endswith(r.pull)) & (g["table"] == r.table)
        rows6.append((name, r.first, r.last, int(r.periods_held), cnt("B", g["source"] == r.pull), cnt("D", src),
                      int(((g["class"] == "P") & src & g["action"].str.startswith("check")).sum()), int(r.periods_missing),
                      f"{int(r.median_pcs):,} PCs per {r.unit} (median)" + (f"; {pip / POPN:.0%} of population PCs" if pd.notna(pip) else "")))
    # window
    days_core = set(cr.index)
    days_tk = set(tkf["day"])
    rng = pd.date_range("2026-02-01", "2026-10-24").strftime("%Y-%m-%d")
    run, best, start = 0, (0, None, None), None
    for d in rng:
        if d in days_core and d in days_tk:
            run += 1
            start = start or d
            if run > best[0]:
                best = (run, start, d)
        else:
            run, start = 0, None
    checked = set(tk.loc[tk["status"] == "complete", "day"])
    run, best2, start = 0, (0, None, None), None
    for d in rng:
        if d in days_core and d in checked:
            run += 1
            start = start or d
            if run > best2[0]:
                best2 = (run, start, d)
        else:
            run, start = 0, None
    # write DATA_INVENTORY section 5
    inv = ROOT / "docs/DATA_INVENTORY.md"
    txt = inv.read_text()
    head = "## 5. Complete window (Prompt D4-local)"
    M = [head, "",
         "*Prompt D4-local (25 Oct 2026), local files only (no BigQuery, no ServiceNow call). Per table: first and last day held, days with rows, "
         "and the gap days of `runs/2026-10-25_D4local/gaps.csv`: **B** = the raw files hold it, the store lacks it (Prompt 11g step 0 builds it; "
         "for pulls with no store layer the whole pull counts once); **D** = an impossible day (Prompt 11g removes it); **P** = PCs per day below "
         "90% of the table's median (category scores also below 90% of the usual level), counted here only when the action is a source check; "
         "**S** = a day with no rows inside the held range ('check in D4-source'). PCs per day are compared with the "
         f"{POPN:,} population PCs of the registry (`data/fleet/pcs.parquet`, in_population). Counts: `runs/2026-10-25_D4local/local_counts.csv`.*", "",
         "| table / group | first day | last day | days (or weeks) with rows | B | D | P (source check) | S | PCs per day against the registry |",
         "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for r in rows6:
        M.append("| " + " | ".join(str(v) for v in r) + " |")
    M += ["",
          f"**Longest complete window.** Once the B days are built, tickets and the 15 core readings both have rows on every day from **{best[1]} to {best[2]}** "
          f"({best[0]} days): the core readings run without a missing day from 2025-09-08 (older readings) to 2026-10-23, the ticket files from 31 Jan to 24 Oct. "
          f"Counting only ticket days whose file count equals a saved API count, the window is **{best2[1]} to {best2[2]}** ({best2[0]} days); "
          "22 Oct has files (15,245 tickets) but no saved API check, and 24 Oct (8,424 tickets, file `data/incoming/D4_tickets`) is the pull day of a run with no "
          "saved check. 27-30 Apr are complete only after the B build (the store holds about 18,300 PC-days a day there against about 325,000 in the raw files).",
          ""]
    block = "\n".join(M) + "\n"
    if head in txt:
        a = txt.index(head)
        nxt = txt.find("\n## ", a + 5)
        txt = txt[:a] + block + (txt[nxt + 1:] if nxt > 0 else "")
    else:
        txt = txt.rstrip("\n") + "\n\n" + block
    inv.write_text(txt)
    # step 7: D4-source list
    nd = ROOT / "docs/NEXT_DOWNLOADS.md"
    t = nd.read_text()
    ps = g[(g["action"] == "check in D4-source")]
    def days_of(table, srcpart):
        q = ps[(ps["table"] == table) & ps["source"].str.contains(srcpart, regex=False)]
        return len(q), (q["period"].min() if len(q) else ""), (q["period"].max() if len(q) else "")
    items = [
        ("device_performance_category_daily_detail", "d3_perf_category", "per-day rows and PCs, all days (one query covers every day: the view is not partition-pruned)",
         "load_date + computer_id: 76.5 GB (38.23 + 38.23; with computer_name instead 103.8 GB)"),
        ("device_drivers_daily_detail", "d3_drivers", "per-day rows and PCs, all days", "load_date + computer_id: 124.9 GB (62.46 + 62.46)"),
        ("system_events_daily_log", "fleet_agg", "per-day rows and PCs (the fleet_agg days below 90% of the median)",
         "load_date + computer_id: 335.6 GB (167.8 + 167.8) - **over 200 GB: stop and ask**"),
        ("remediation_action_log", "d3_remediation", "per-day rows and PCs incl. the S days 15 Jul - 16 Aug", "< 0.01 GB (10 MB minimum)"),
        ("tanium_targets_daily", "d3_targets/tanium", "per-day rows and PCs", "< 0.01 GB"),
        ("slowness_tanium_targets_daily", "slowness_tanium", "per-day rows and PCs", "0.01 GB"),
        ("stability_tanium_targets_daily", "stability_tanium", "per-day rows and PCs", "< 0.01 GB"),
        ("stability_predictions_daily", "stability_predictions", "per-day rows and PCs", "0.02 GB"),
    ]
    T = ["## D4-source (written by Prompt D4-local, 25 Oct 2026): days that need a count in the source", "",
         "From `runs/2026-10-25_D4local/gaps.csv` (P rows with action 'check in D4-source' and every S row). Scan sizes are Prompt D3's per-column dry runs "
         "(`runs/2026-10-24_D3/column_bytes.csv`); every query still needs its own dry run first and stops for approval over 200 GB.", "",
         "| table | local pull | days flagged (first - last) | what to count | expected scan |", "|---|---|---|---|---|"]
    for tb, part, what, scan in items:
        n_, a_, b_ = days_of(tb, part)
        T.append(f"| `{tb}` | {part} | {n_} ({a_} - {b_}) | {what} | {scan} |")
    T += ["| ServiceNow incidents | files | 2: 2026-10-22, 2026-10-24 (no saved API check; 24 Oct is a pull day) | `totalRowCount` per `sys_created_on` day, `date_filter` 'Last 365 days' | no BigQuery scan |",
          "| macOS log metadata | - | - | done in Prompt D3 (PD3-17): free `list_datasets` / `list_tables` on `wmt-ebs-ade-prod` found 18 datasets and no macOS log table (Jamf device and application lists in `ade_device_data_vw`, `ade_software_data`); left: the same free listing on any other project the team names | 0 bytes (list API) |",
          "",
          "SQL shape (one query per table): `SELECT SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, COUNT(*) AS n_rows, COUNT(DISTINCT computer_id) AS n_pcs FROM "
          "`wmt-ebs-ade-prod.data_oasis_orion_raw_vw.<table>` WHERE SUBSTR(CAST(load_date AS STRING), 1, 10) BETWEEN '2026-02-01' AND '2026-10-23' GROUP BY d`.",
          "Note: a parallel run of 25 Oct 03:30 (`runs/2026-10-25_D4/`) holds `source_counts.csv` and a 24 Oct ticket file; it has no row in DECISIONS.md or "
          "all_results.csv, so Prompt D4-local did not use it. If it is accepted, it may already answer part of this list.", ""]
    head7 = "## D4-source (written by Prompt D4-local"
    if head7 in t:
        a = t.index(head7)
        nxt = t.find("\n## ", a + 5)
        t = t[:a] + "\n".join(T) + "\n" + (t[nxt + 1:] if nxt > 0 else "")
    else:
        t = t.rstrip("\n") + "\n\n" + "\n".join(T) + "\n"
    nd.write_text(t)
    # results rows (append)
    R = []
    for r in g.itertuples():
        R.append(row("D4-local gaps", f"class {r[2]}: {r.table}", r.source, r.period, "shortfall", r.shortfall, r.action, "runs/2026-10-25_D4local/gaps.csv"))
    for r in tk.itertuples():
        R.append(row("D4-local tickets per day", "file count vs saved API count", f"files {r.file_count}; API {'' if pd.isna(r.api_count) else int(r.api_count)}; {r.checked_by}",
                     r.day, "file_minus_api", "" if pd.isna(r.file_minus_api) else int(r.file_minus_api), r.status, "runs/2026-10-25_D4local/tickets_days.csv"))
    for r in s.itertuples():
        R.append(row("D4-local series", f"{r.table} [{r.layer}: {r.pull}]", f"{r.first} - {r.last}", r.unit, "periods_held", r.periods_held,
                     f"missing {r.periods_missing}, partial {r.partial_periods}", "runs/2026-10-25_D4local/series.csv"))
    for r in mac.to_dict("records"):
        for k in ("Windows desktop", "Windows laptop", "Mac", "VM", "other"):
            R.append(row("D4-local Mac and logs", f"{r['table']} [{r['pull']}]", f"device type {k}", r["week"], "rows", r.get(f"rows {k}"),
                         "measured", "runs/2026-10-25_D4local/mac_logs_W42.csv"))
    R.append(row("D4-local ledger closing", "columns marked no / only for some PCs or days", "pulled, key, or written reason", "", "neither",
                 ledger["neither"], "closed" if ledger["neither"] == 0 else "open", "runs/2026-10-25_D4local/ledger_closing.json", pop="docs/COLUMN_LEDGER.csv"))
    R.append(row("D4-local complete window", "tickets and the 15 core readings: rows every day after the B build", f"{best[1]} - {best[2]}", "", "days", best[0],
                 "longest window", "docs/DATA_INVENTORY.md section 5"))
    R.append(row("D4-local complete window", "tickets API-checked and core readings", f"{best2[1]} - {best2[2]}", "", "days", best2[0],
                 "longest checked window", "docs/DATA_INVENTORY.md section 5"))
    with open(RESULTS, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER)
        for r in R:
            w.writerow(r)
    # DECISIONS
    dec = ROOT / "docs/DECISIONS.md"
    dt = dec.read_text()
    cls = g["class"].value_counts().to_dict()
    D = [("DL1", "**Local counts recomputed by this prompt** (not taken from `runs/2026-10-25_D4/`) for every raw, incoming and store table: per day (per week for the weekly tables) rows, PCs and population PCs",
          "that run has no record in DECISIONS.md or all_results.csv; the rule of this prompt is counts from the files", "`runs/2026-10-25_D4local/local_counts.csv`"),
         ("DL2", "**Core-reading B days are matched exactly**: each raw PC-day is looked up in the store by the store's own pc_key (hash of the full name), not by comparing PC counts",
          "short host and full name differ, so count comparisons would mix naming with missing data", "`core_b_days.csv`"),
         ("DL3", "**P = PCs per day below 90% of the series' median** (tickets: rows below 90% of the same weekday's median); for the category scores also below 90% of the usual level (90th percentile), because more than half their days are in the low period and the median rule alone misses them",
          "the prompt's rule, plus the level Prompt D3 used (PD3-27) where the median is itself low", "`gaps.csv`"),
         ("DL4", "**P checked only on what the fleet model uses**: the fleet store, fleet-wide raw tables, D3 pulls, users, driver / app names, tickets; the store-PC pulls and data/daily are left out",
          "their PC lists are fixed by design, so a per-day share says nothing about the source", "`pD4local_gaps.py`"),
         ("DL5", "**P days settled without a source check**: retired PCs (154 days: they leave the fleet by definition), ticket days whose file count equals a saved API count (14), store days already in B (7)",
          "the saved evidence answers them", "`gaps.csv` action column"),
         ("DL6", "**Tickets: API counts read from the saved checks of Prompt 11b (state_snow_history.json), 11d2 (ticket_completeness.json) and D3 step 2d (all_results)**, compared with the distinct ticket numbers of every file by created day",
          "the API's day filter is sys_created_on; 22 and 24 Oct have no saved check and go to the next top-up", "`tickets_days.csv`"),
         ("DL7", "**Pulls with no store layer (21 D3 tables) are one B row each**, not B days",
          "Prompt 11g step 0 builds whole pulls; per-day B rows would only repeat that", "`gaps.csv`"),
         ("DL8", f"**Results: B {cls.get('B', 0)}, D {cls.get('D', 0)}, P {cls.get('P', 0)} ({int((g['class'].eq('P') & g['action'].str.startswith('check')).sum())} need a source check), S {cls.get('S', 0)}; ledger: {ledger['neither']} columns with neither a pull nor a reason; window {best[1]} - {best[2]} ({best[0]} days), API-checked {best2[1]} - {best2[2]} ({best2[0]} days)**",
          "measured", "`docs/DATA_INVENTORY.md` section 5, `docs/NEXT_DOWNLOADS.md` D4-source")]
    head8 = "## Prompt D4-local (25 Oct): complete days from local files"
    blk = [head8, "", "| date | id | decision | reason | evidence |", "|---|---|---|---|---|"] + [f"| 2026-10-25 | {a} | {b} | {c_} | {d} |" for a, b, c_, d in D]
    blk = "\n".join(blk) + "\n\n"
    if head8 in dt:
        a = dt.index(head8)
        nxt = dt.index("\n## ", a + 5)
        dt = dt[:a] + blk + dt[nxt + 1:]
    else:
        dt = dt.replace("## Open\n", blk + "## Open\n")
    dec.write_text(dt)
    print(json.dumps(ledger)[:300])
    print("window", best, "checked", best2, "rows appended", len(R))
    for r in rows6[:3]:
        print(r)


if __name__ == "__main__":
    main()
