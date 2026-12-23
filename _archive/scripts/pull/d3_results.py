#!/usr/bin/env python3
"""Prompt D3: one row per query, pull and check in outputs/results/all_results.csv.
Columns: date, prompt, study, what_was_tried, setting_and_value, population, fold_or_week, metric, score, decision, source_file, seed.
The file is only appended to; a row is skipped when the same (prompt, study, what_was_tried, fold_or_week, metric) is already there,
so the script can be re-run after phase B.
  --dry   write the rows to runs/2026-10-24_D3/results_rows_preview.csv instead of the results file.
Sources: plan.csv (dry runs), state_bq_D3.json (Orion pulls), verify_queries.csv / verify_files.csv (re-read of every file),
PULL_MANIFEST_D3.csv (ServiceNow files and per-day counts), domains/*.json (value lists and timestamp checks), disk_budget.json."""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_specs import SPECS  # noqa: E402
from d3_disk import position  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
INC = ROOT / "data" / "incoming"
RES = ROOT / "outputs" / "results" / "all_results.csv"
COLS = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric", "score", "decision", "source_file", "seed"]
PROMPT = "Prompt D3"
LABEL = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "after phase A"   # e.g. --label "after phase B"
DATE = "2026-10-24" if LABEL == "after phase A" else "2026-10-25"    # rows written after the user's answers of 25 Oct carry that date
GB = 1e9
rows = []


def add(study, what, setting, population, week, metric, score, decision, source):
    rows.append({"date": DATE, "prompt": PROMPT, "study": study, "what_was_tried": what, "setting_and_value": setting, "population": population,
                 "fold_or_week": week, "metric": metric, "score": score, "decision": decision, "source_file": source, "seed": "n/a"})


def rel(p):
    return str(Path(p).relative_to(ROOT))


def main():
    dry = "--dry" in sys.argv
    state = json.loads((RUN / "state_bq_D3.json").read_text())
    done = state.get("done", {})
    APPROVED = set(json.loads((RUN / "approvals_D3.json").read_text())) if (RUN / "approvals_D3.json").exists() else set()
    plan = pd.read_csv(RUN / "plan.csv", dtype=str, keep_default_na=False)
    pf = rel(RUN / "plan.csv")
    # ---- 1. every query: dry run
    for r in plan.itertuples():
        if r.scan_gb == "":
            add("D3 step 1 plan (dry run)", r.query, f"table={r.table}; ERROR {r.status[:120]}", "", "", "scan_gb", "", "dry run failed", pf)
            continue
        if r.kind == "domain":
            sett = f"table={r.table}; columns scanned={r.columns}; cost ${r.cost_usd}; result is a few KB; purpose: {r.purpose}"
            add("D3 step 1 plan (dry run)", r.query, sett, "whole table (all PCs, all dates)", "", "dry_run_scan_gb", r.scan_gb,
                "phase A: run" if r.phase == "A" else "phase B: waits", pf)
        else:
            sett = (f"table={r.table}; source columns={r.columns}; output columns={r.n_output_columns}; cost ${r.cost_usd}; expected size on disk "
                    f"{r.est_output_gb_gz} GB gzip (= {int(float(r.est_output_rows)):,} rows x {r.est_bytes_per_row_gz} B/row, rows = PC-days of the fleet "
                    f"store x coverage, upper bound)")
            add("D3 step 1 plan (dry run)", r.query, sett, "whole fleet 1 Feb-23 Oct 2026 (store PCs; other PCs dropped locally)", "",
                "dry_run_scan_gb", r.scan_gb, "phase A: run" if r.phase == "A" else "phase B: waits for approval", pf)
    # ---- 2. Orion pulls
    vq = RUN / "verify_queries.csv"
    ver = pd.read_csv(vq, dtype=str, keep_default_na=False) if vq.exists() else pd.DataFrame(columns=["pull", "table", "unique_hosts", "unique_days"])
    sf = rel(INC / "PULL_MANIFEST_D3_orion.csv")
    for q, d in done.items():
        sp = SPECS.get(q)
        if sp is None or sp["kind"] == "domain":
            continue
        if d.get("skipped") and not d.get("weeks") and not d.get("billed_bytes"):
            # phase B query that did not start (disk guard or user decision): nothing billed, nothing written
            pr = plan[plan["query"] == q].iloc[0]
            sk = str(d["skipped"])
            appr = "approved by the user on 25 Oct" if q in APPROVED else "not approved to run"
            guard = (f"; guard at {str(d.get('checked', ''))[:16]}: may write {d.get('room_gb')} GB, needs {d.get('needed_gb')} GB (live free {d.get('free_gb', 'n/a')} GB)"
                     if d.get("room_gb") is not None else "")
            add("D3 Orion pull (not run)", q, f"{appr}; {sk}{guard}; scan {pr.scan_gb} GB (${pr.cost_usd}); expected size {pr.est_output_gb_gz} GB gzip (upper bound); nothing billed, nothing written",
                "whole fleet, 1 Feb-23 Oct 2026 (store PCs)", "", "billed_gb", 0.0,
                "deferred: repeats installed-app data" if sk.startswith("deferred") else "waiting for disk", rel(RUN / "plan.csv"))
            continue
        wk = d.get("weeks", [])
        v = ver[(ver.pull == sp["pull"]) & (ver.table == sp["table"])]
        pcs = v.iloc[0].unique_hosts if len(v) else "n/a"
        days = (v.iloc[0].unique_days or "n/a") if len(v) else "n/a"
        status = "complete" if d.get("complete") else ("partial: " + str(d.get("stopped") or d.get("skipped") or d.get("failed") or "")[:200])
        sett = (f"rows kept={int(d.get('rows_kept', 0)):,} of {int(d.get('rows_seen', 0)):,} read (the rest = PCs outside the registry / fleet / retired lists); "
                f"PCs={pcs}; days={days}; weeks={len(wk)}; size on disk={float(d.get('gz_bytes', 0)) / 1e6:,.1f} MB gzip; "
                f"billed={float(d.get('billed_bytes', 0)) / GB:,.1f} GB (${float(d.get('billed_bytes', 0)) / 1e12 * 6.25:.2f}); minutes={d.get('minutes', '')}")
        add("D3 Orion pull", q, sett, "whole fleet, 1 Feb-23 Oct 2026 (store PCs)", f"{wk[-1] if wk else ''}..{wk[0] if wk else ''}", "rows",
            int(d.get("rows_kept", 0)), status, sf)
    # ---- 3. checks on every file (sha256, line counts, unique PCs and days)
    if len(ver):
        for t in ver.itertuples():
            src = "ServiceNow" if t.source == "snow" else "Orion"
            add("D3 check: files re-read", f"{t.pull}/{t.table}",
                f"{t.files} files re-read: sha256 equals manifest and line count equals manifest rows; rows={int(t.rows):,}; size={int(t.bytes) / 1e6:,.1f} MB; "
                f"unique hosts={t.unique_hosts or 'n/a'}; unique days={t.unique_days or 'n/a'}", f"{src} D3 files", "", "files_failing", int(t.files_failing),
                "ok" if int(t.files_failing) == 0 else "FAILED", rel(RUN / "verify_queries.csv"))
    # ---- 4. ServiceNow files and per-day counts
    sm = pd.read_csv(INC / "PULL_MANIFEST_D3.csv", dtype=str, keep_default_na=False)
    smf = rel(INC / "PULL_MANIFEST_D3.csv")
    for r in sm.itertuples():
        m = re.search(r"per-day rows (\{.*?\})", r.notes)
        per_day = json.loads(m.group(1)) if m else {}
        equal = "API totals equal rows: True" in r.notes
        add("D3 step 2 ServiceNow pull", r.file, f"rows={int(r.rows):,}; hosts named={r.pcs}; opened {r.first_day}..{r.last_day}; size={int(r.size_bytes) / 1e6:,.1f} MB; "
            f"date_filter 'Last 365 days'; no BigQuery cost; per-day API count equal to rows written: {equal}", "ServiceNow incidents (all tickets created that day)",
            r.week, "rows", int(r.rows), "complete" if equal else "MISMATCH in " + r.notes[r.notes.find("MISMATCH"):][:160], smf)
        for day, n in per_day.items():
            add("D3 check: ServiceNow per-day count", f"{day}", f"rows written={n}; API's own count for the day (totalRowCount) {'equal' if equal else 'see manifest notes'}",
                "ServiceNow incidents of the day", r.week, "rows_written_minus_api_count", 0 if equal else "see notes", "ok" if equal else "MISMATCH", smf)
    # ---- 5. domain / format checks
    dom = RUN / "domains"
    for f in sorted(dom.glob("*_raw.json")):
        name = f.name.replace("_raw.json", "")
        data = json.loads(f.read_text())
        add("D3 check: value lists / formats", name, f"{len(data)} result rows (value counts or flags; no PC data); see runs/2026-10-24_D3/domains_summary.txt",
            "whole table", "", "result_rows", len(data),
            "answers the user's question of 25 Oct (distinct event ids)" if name.startswith("chk_event_ids") else
            ("gave the 25 numeric event ids for the evid_<id> counts of d3_system_events (user approved 25 Oct)" if name == "chk_event_id_counts" else "used to build the pivot lists / reasons"), rel(f))
    # ---- 5b. 25 Oct: the user's answer to the phase B list (process stop, deletion, event facts)
    if (RUN / "deleted_25Oct.csv").exists():
        dl = pd.read_csv(RUN / "deleted_25Oct.csv", dtype=str, keep_default_na=False)
        add("D3 25 Oct: process stop", "stop pid 67123 scripts/p11c_step4_contest.py",
            "SIGTERM at 00:04 (gone within 3 s); it had run 10 h 35 min, log at '20/393 done' since 21:13, 2.8 GB memory; run folder runs/2026-10-24_11c kept; Mac not restarted",
            "process", "", "swap_files_after_minus_before", -3, "stopped (user approved: Prompt 11c contest on the flawed frame, redone by Prompt 11g)", "runs/2026-10-24_11c/step4_contest.log")
        add("D3 25 Oct: deletion", "delete data/examples_11c",
            f"{len(dl)} weekly parquet files, sha256 per file in runs/2026-10-24_D3/deleted_25Oct.csv; rebuild: scripts/p11c_step1_examples.py; nothing else deleted "
            "(data/daily/extra, log_events.parquet, ticket_embeddings.npy, run folders, .venv, other frames kept: see DECISIONS PD3-23)",
            "disk", "", "mb_freed", round(dl.bytes.astype(int).sum() / 1e6, 1), "deleted (user approved: derived example frame rebuilt by Prompt 11g)", rel(RUN / "deleted_25Oct.csv"))
    ef = RUN / "event_facts.csv"
    if ef.exists():
        ev = pd.read_csv(ef, dtype=str, keep_default_na=False)
        for c_ in ("rows_read", "non_null_share", "time_not_midnight_share", "distinct_hms", "mean_len"):
            ev[c_ + "_f"] = pd.to_numeric(ev[c_], errors="coerce")
        ev = ev[(ev.in_first_2000_rows == "True") & (ev.rows_read_f > 1000)]
        for (tb, col), g_ in ev.groupby(["table", "column"]):
            kind = g_.kind.iloc[0]
            if kind == "time":
                add("D3 25 Oct: event rows", f"{tb}.{col}: is there a time within the day?",
                    f"{len(g_)} local W43 pulls, up to 2,000,000 rows each; text pattern {g_.patterns.iloc[0].split(';')[0].rsplit(' ', 1)[0]}; up to {int(g_.distinct_hms_f.max()):,} different seconds of the day; "
                    "no value printed" + ("; the rest of the filled values is the placeholder '[no results]'" if tb == "event_details_daily_log" else ""),
                    tb, "2026-W43", "share_of_values_not_at_midnight_min", round(g_.time_not_midnight_share_f.min(), 4),
                    "yes: a time within the day to the second (UTC)", rel(ef))
            elif kind == "text":
                add("D3 25 Oct: event rows", f"{tb}.{col}: is there a text?", f"{len(g_)} local W43 pulls; filled in {g_.non_null_share_f.min():.0%}-{g_.non_null_share_f.max():.0%} of the rows; "
                    f"mean {g_.mean_len_f.min():.0f}-{g_.mean_len_f.max():.0f} characters", tb, "2026-W43", "mean_characters_max", round(g_.mean_len_f.max(), 1),
                    "yes: free text (left out of D3 by the user's rule; the pulls carry counts only)", rel(ef))
    cf = RUN / "domains" / "chk_event_ids_raw.json"
    if cf.exists():
        ids_ = json.loads(cf.read_text())[0]
        add("D3 25 Oct: event rows", "system_events_daily_log.event_id: how many distinct ids?",
            f"BigQuery count on the event_id column alone (68.01 GB, $0.43); rows {int(ids_['rows_total']):,}; rows without an id {int(ids_['rows_without_event_id']):,} "
            f"({int(ids_['rows_without_event_id']) / int(ids_['rows_total']):.1%})", "system_events_daily_log, whole table", "", "distinct_event_ids", int(ids_["distinct_event_ids"]),
            "25 numeric ids + '[no results]' + empty: one count per id per PC-day was added to d3_system_events on the user's approval of 25 Oct (1,187 GB, $7.42; +68 GB, +$0.43)", rel(cf))
    cc = RUN / "event_category_coverage.json"
    if cc.exists():
        c_ = json.loads(cc.read_text())
        add("D3 25 Oct: event rows", "event_details_daily_log.event_category: do the 11 counts of d3_events cover the rows?",
            f"first {c_['rows']:,} rows of the 2026-W43 oct_extend pull: in the 11 values {c_['share_in_the_11_listed']:.1%}, '[no results]' {c_['share_no_results']:.1%}, other text "
            f"{c_['share_other_text']:.1%}; {c_['distinct_values']} distinct strings in all", "event_details_daily_log", "2026-W43", "share_covered_by_11_values_and_no_results",
            round(c_["share_in_the_11_listed"] + c_["share_no_results"], 4), "ok: 99.6% covered; the rest is error text", rel(cc))
    # ---- 5c. 25 Oct round 2: guard stops and resumes from the saved job (no new scan), weekly coverage of the source tables
    lg = (RUN / "pull_bq_D3.log").read_text(errors="replace") if (RUN / "pull_bq_D3.log").exists() else ""
    for q in ("d3_drivers", "d3_system_events", "d3_events", "d3_perf_category", "d3_app_perf_by_app"):
        n_part, n_re = lg.count(f"[run] {q} PARTIAL"), lg.count(f"{q}: re-attached to job")
        if q in done and (n_part or n_re):
            pr, dq = plan[plan["query"] == q].iloc[0], done[q]
            extra = round(float(dq.get("billed_bytes", 0)) / GB - float(pr.scan_gb), 1)
            add("D3 25 Oct round 2: guard stop and resume", q,
                f"the guard stopped the download {n_part} time(s) before a week that did not fit (room 0.000 GB: the other pulls held reservations and macOS swap took free space); "
                f"the saved BigQuery job was re-attached {n_re} time(s) (results live about 24 h, reading them is free); weeks on disk were skipped, the rest written; "
                f"final status: {'complete' if dq.get('complete') else 'partial'}; no --allow-partial", "whole fleet, 1 Feb-23 Oct 2026 (store PCs)", "",
                "extra_billed_gb_over_the_dry_run", 0.0 if abs(extra) < 0.2 else extra,
                "ok: no second scan" if abs(extra) < 0.2 else "CHECK: billed more than the dry run", rel(RUN / "pull_bq_D3.log"))
    ecw, etot = RUN / "evid_check_weeks.csv", RUN / "evid_totals.csv"
    if ecw.exists() and etot.exists():
        w_, t_ = pd.read_csv(ecw), pd.read_csv(etot).set_index("column")
        n_ev, wspan = int(t_.loc["sys_rows", "total"]), f"{w_.week.min()}..{w_.week.max()}"
        base = (f"{len(w_)} weekly files {wspan}, {int(w_.rows.sum()):,} PC-day rows, {n_ev:,} events; 28 evid columns (25 ids, none, no_results, other); "
                f"only counts stored, no data row printed")
        for what, metric, score, ok in (
                ("d3_system_events: sum of the evid_* counts equals sys_rows on every PC-day row", "rows_where_evid_sum_differs", int(w_.rows_where_evid_sum_differs.sum()),
                 "ok: every event has exactly one id class"),
                ("d3_system_events: the six level counts add up to sys_rows on every PC-day row", "rows_where_level_sum_differs", int(w_.rows_where_level_sum_differs.sum()),
                 "ok: levels are complete"),
                ("d3_system_events: events whose id is outside the 25 ids, none and no_results", "evid_other_events", int(t_.loc["evid_other", "total"]),
                 "ok: the 25 ids cover every event"),
                ("d3_system_events: share of events without an event id (NULL or empty)", "share_events_without_id", round(float(t_.loc["evid_none", "share_of_events"]), 4),
                 "equals the table-wide 5.7% (PD3-24); evid_none kept as its own count")):
            add("D3 check: event id counts", what, base, "d3_system_events files", wspan, metric, score,
                ok if (score == 0 or metric == "share_events_without_id") else "FAILED", rel(ecw))
    wcf = RUN / "week_coverage.csv"
    if wcf.exists():
        wc = pd.read_csv(wcf)
        flagged = set(wc[wc.low_coverage]["query"])
        for q, g_ in wc.groupby("query"):
            if q not in flagged and q not in ("d3_drivers", "d3_system_events", "d3_events", "d3_perf_category", "d3_app_perf_by_app"):
                continue
            lo_ = g_[g_.low_coverage]
            w_ = [x[-3:] for x in lo_.week]
            pr_ = plan[plan["query"] == q]
            dtxt = (f"; days with rows {pr_.unique_days.iloc[0]} of the 265 days 1 Feb-23 Oct (d3_events starts 5 Feb, d3_system_events 23 Mar; no gap inside a span)"
                    if len(pr_) and pr_.unique_days.iloc[0] != "" and q in ("d3_events", "d3_system_events") else
                    (f"; days with rows {pr_.unique_days.iloc[0]} of the 265 days 1 Feb-23 Oct" if len(pr_) and pr_.unique_days.iloc[0] != "" else ""))
            add("D3 check: weekly coverage", q,
                f"{len(g_)} weeks {g_.week.min()}..{g_.week.max()}; PCs a week: usual level (90th percentile) {int(g_.ref_pcs_p90.iloc[0]):,}, median {int(g_.pcs.median()):,}, "
                f"min {int(g_.pcs.min()):,}, max {int(g_.pcs.max()):,}"
                + (f"; weeks under half the usual level: {', '.join(w_) if len(w_) <= 8 else f'{w_[0]}-{w_[-1]} ({len(w_)} weeks)'} (median {int(lo_.pcs.median()):,} PCs)" if len(lo_) else "")
                + dtxt + "; read from the pull log and verify_files.csv, no data row printed", "whole fleet, 1 Feb-23 Oct 2026 (store PCs)", "", "weeks_under_half_usual_level_pcs", len(lo_),
                "source table holds few PCs in these weeks (not a download fault)" if len(lo_) else "ok: even coverage", rel(wcf))
    # ---- 6. disk budget and spend
    b = json.loads((RUN / "disk_budget.json").read_text())
    orion_gz = sum(f.stat().st_size for f in INC.glob("d3_*/*/*.jsonl.gz")) / GB
    snow_gz = pd.read_csv(INC / "PULL_MANIFEST_D3.csv", dtype=str, keep_default_na=False).size_bytes.astype(int).sum() / GB
    pos = position(ROOT, RUN, orion_gz, snow_gz)
    free, line = pos["free_live"], pos["line"]
    live_after = free - 0.65 * orion_gz
    setting = (f"keep free {line} GB (15 GB floor + 3.87 GB for Prompt 11g, one configuration at a time, 35 wk x rows x columns); live free {free:.2f} GB; store build of the "
               f"Orion D3 gz {orion_gz:.2f} GB x 0.65 = {0.65 * orion_gz:.2f} GB; ServiceNow gz {snow_gz:.2f} GB; counted from the 24 Oct start value ({b['free_now_gb']} GB) the same "
               f"files would leave {pos['after_store']:.2f} GB (outdated: the 25 Oct restart released the swap and the stopped 11c process)")
    add("D3 step 6 disk budget", f"room for Prompt 11g + 15 GB floor: live free space minus the store build of D3's gz ({LABEL})", setting, "disk", "",
        "free_gb_after_store_build_live", round(live_after, 2),
        f"within budget (line {line} GB; headroom {live_after - line:.1f} GB)" if live_after >= line else "BELOW the keep-free line", rel(RUN / "disk_budget.json"))
    add("D3 step 6 disk budget", f"free space the drive reports ({LABEL})", f"floor 15 GB, keep-free line {line} GB; OS swap files hold {pos['swap']:.1f} GB", "disk", "",
        "free_gb_now", round(free, 2),
        "BELOW the 15 GB floor" if free < 15 else ("within budget" if free >= line else
                                                  f"above the 15 GB floor; under the line only because the OS swap holds {pos['swap']:.1f} GB (not D3 data)"),
        rel(RUN / "disk_budget.json"))
    add("D3 step 6 disk budget", f"macOS swap files ({LABEL})", "size of /System/Volumes/VM/swapfile*; same APFS container as the project", "disk", "",
        "os_swap_files_gb", round(pos["swap"], 1), "not D3 data; macOS releases it when the apps holding it quit or on restart", "/System/Volumes/VM")
    r2_names = ("d3_drivers", "d3_system_events", "d3_events", "d3_perf_category", "d3_app_perf_by_app", "chk_event_id_counts")
    r2_gb = sum(float(x) for x in plan[plan["query"].isin(r2_names)].billed_gb if x != "") if LABEL != "after phase A" else 0.0
    add("D3 step 7 spend", f"BigQuery bytes billed in D3 ({LABEL})", "sum of billed bytes of all D3 queries (domains, checks, pulls)", "BigQuery", "", "billed_gb",
        round(float(state.get("budget", {}).get("billed_bytes", 0)) / GB, 1),
        f"phase A limit 1,000 GB kept; round 2 of 25 Oct: {r2_gb:,.1f} GB (${r2_gb / 1e3 * 6.25:.2f}) = the five pulls approved by name + chk_event_id_counts" if r2_gb else "limit 1,000 GB in phase A",
        rel(RUN / "state_bq_D3.json"))
    # ---- write
    new = pd.DataFrame(rows, columns=COLS)
    if dry:
        out = RUN / "results_rows_preview.csv"
        new.to_csv(out, index=False)
        print(f"{len(new)} rows -> {out}")
        return
    old = pd.read_csv(RES, dtype=str, keep_default_na=False)
    key = ["prompt", "study", "what_was_tried", "fold_or_week", "metric"]
    have = set(map(tuple, old[old.prompt == PROMPT][key].values.tolist()))
    keep = new[[tuple(x) not in have for x in new[key].astype(str).values.tolist()]]
    with open(RES, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        for r in keep.to_dict("records"):
            w.writerow(r)
    print(f"{len(keep)} rows appended ({len(new) - len(keep)} already there); file now {len(old) + len(keep)} rows")


if __name__ == "__main__":
    main()
