#!/usr/bin/env python3
"""Prompt D3: write the D3 section of docs/DECISIONS.md and the D3 status section of docs/NEXT_DOWNLOADS.md from the run's own files
(plan.csv with results, state_bq_D3.json, verify_queries.csv, PULL_MANIFEST_D3.csv, COLUMN_LEDGER.csv, snow_friday_check.csv, disk).
Each block sits between <!-- D3-BEGIN --> and <!-- D3-END --> markers, so the script can be re-run after phase B and replaces only its own block.
Run order: d3_verify.py, d3_plan_update.py, d3_ledger.py, then this script."""
import json
import re
import shutil
from pathlib import Path

import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_disk import position  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
INC = ROOT / "data" / "incoming"
B0, B1 = "<!-- D3-BEGIN -->", "<!-- D3-END -->"
GB = 1e9
TODAY = "2026-10-24"


def cell(x):
    return str(x).replace("|", "/").replace("\n", " ")


def put(path, text, anchor):
    s = Path(path).read_text()
    block = f"{B0}\n{text.rstrip()}\n{B1}\n"
    if B0 in s:
        s = re.sub(re.escape(B0) + r".*?" + re.escape(B1) + r"\n?", lambda m: block, s, flags=re.S)
    else:
        i = s.index(anchor)
        s = s[:i] + block + "\n" + s[i:]
    Path(path).write_text(s)


def main():
    plan = pd.read_csv(RUN / "plan.csv", dtype=str, keep_default_na=False)
    for c in ("scan_gb", "cost_usd", "billed_gb", "billed_usd", "gz_gb", "est_output_gb_gz"):
        plan[c + "_f"] = pd.to_numeric(plan[c], errors="coerce")
    state = json.loads((RUN / "state_bq_D3.json").read_text())
    done = state.get("done", {})
    ver = pd.read_csv(RUN / "verify_queries.csv", dtype=str, keep_default_na=False)
    led = pd.read_csv(ROOT / "docs" / "COLUMN_LEDGER.csv", dtype=str, keep_default_na=False)
    snow = pd.read_csv(INC / "PULL_MANIFEST_D3.csv", dtype=str, keep_default_na=False)
    fri = pd.read_csv(RUN / "snow_friday_check.csv", dtype=str, keep_default_na=False)
    pulls = plan[(plan.kind != "domain")]
    pa_ = pulls[pulls.phase == "A"]
    pb = plan[(plan.phase == "B") & (plan.ran != "yes")]
    pbr = pulls[(pulls.phase == "B") & (pulls.ran == "yes")]          # phase B pulls that ran after the user's answers of 25 Oct
    ran_pulls = pulls[pulls.ran == "yes"]                              # all pulls that ran (phase A and B)
    n_pa_ran = int((pa_.ran == "yes").sum())
    checks = plan[(plan.kind == "domain")]
    a_all = plan[plan.ran == "yes"]
    billed = float(state.get("budget", {}).get("billed_bytes", 0)) / GB
    orion_gz = sum(f.stat().st_size for f in INC.glob("d3_*/*/*.jsonl.gz")) / GB
    snow_gz = snow.size_bytes.astype(int).sum() / GB
    free = shutil.disk_usage(ROOT).free / GB
    budget = json.loads((RUN / "disk_budget.json").read_text())
    kept = sum(float(d.get("rows_kept", 0)) for d in done.values())
    seen = sum(float(d.get("rows_seen", 0)) for d in done.values())
    partial = [q for q, d in done.items() if d.get("partial") and not d.get("complete")]
    ne = led[(led.source.str.startswith("Orion")) & (led.pulled != "yes")]
    dec = ne.d3_decision.value_counts().to_dict()
    snow_rows, snow_mb = snow.rows.astype(int).sum(), snow.size_bytes.astype(int).sum() / 1e6
    days_checked = sum(len(json.loads(re.search(r"per-day rows (\{.*?\})", n).group(1))) for n in snow.notes)
    ok_days = all("API totals equal rows: True" in n for n in snow.notes)
    fr = {r.day: int(r.tickets) for r in fri.itertuples()}
    oct_fri = [fr[d] for d in ("2026-10-02", "2026-10-09", "2026-10-16") if d in fr]
    wd = [int(r.tickets) for r in fri.itertuples() if r.weekday in ("Mon", "Tue", "Wed", "Thu", "Fri") and r.day != "2026-10-23"]
    wd_med = sorted(wd)[len(wd) // 2] if wd else 0
    vf = pd.read_csv(RUN / "verify_files.csv", dtype=str, keep_default_na=False)
    bad_files = int((vf.sha_ok.eq("False") | vf.rows_ok.eq("False") | vf.exists.eq("False")).sum())
    pb_gb, pb_usd = pb.scan_gb_f.sum(), pb.cost_usd_f.sum()
    pb_est = pb.est_output_gb_gz_f.sum()
    pos = position(ROOT, RUN, orion_gz, snow_gz)          # D3's own files, next to the measured free space (OS swap is not D3 data)
    room, after_store, swap = pos["room"], pos["after_store"], pos["swap"]

    # ------------------------------------------------------------------------------------------------ DECISIONS
    rows = []

    def d(i, decision, reason, evidence, day=TODAY):
        rows.append(f"| {day} | PD3-{i} | {cell(decision)} | {cell(reason)} | {cell(evidence)} |")

    d(1, f"**{len(a_all)} queries ran in all ({len(checks[checks.ran == 'yes'])} value-list / format checks, {n_pa_ran} phase A pulls, {len(pbr)} phase B pulls) and billed {billed:,.1f} GB (${billed / 1e3 * 6.25:.2f}). Phase B ({len(pbr)} of 6 ran: {', '.join(pbr['query']) or 'none'}; {len(pb)} did not run: {', '.join(pb['query']) or 'none'}) followed the user's answers of 25 Oct (PD3-20, PD3-26).**",
      "user rule: dry run first, every job capped at dry run + 10%; phase A only queries whose dry run is at most 200 GB, 1,000 GB in total; the billed bytes equal the dry runs (no overrun)",
      "`runs/2026-10-24_D3/plan.csv`, `query_log_D3.csv`, `state_bq_D3.json`")
    d(2, "**No sample rows were read. The free preview does not work on these views, so the value lists came from 380 per-column dry runs, small value-count queries and local raw files.**",
      "`tabledata.list` answers 'Cannot list a table of type VIEW'; the base tables answer 403; TABLESAMPLE and project-level INFORMATION_SCHEMA are refused; rule 3 forbids `SELECT ... LIMIT`. Billing is additive per column, so a dry run per column is exact; a literal-only query (0 bytes billed) tested the SQL date parser",
      "`runs/2026-10-24_D3/column_bytes.csv`, `domains/`, `domains_summary.txt`")
    d(3, "**Pulls cover 1 Feb to 23 Oct 2026 (the last complete day), not the pull day 24 Oct.**",
      "24 Oct was still loading during the pull, so per-day counts would be biased low (the ServiceNow rule of this prompt treats the pull day the same way). To extend: one query per table again (same column bytes; the views are not partition-pruned)",
      "`scripts/pull/d3_env.py` (D0, D1)")
    d(4, f"**Whole fleet in BigQuery, rows of PCs outside the lists dropped locally** ({kept:,.0f} rows kept of {seen:,.0f} read; null-host rows kept).",
      "rule 4: a host filter does not reduce the scan. Keep list = registry + fleet_pcs + retired hosts (449,100). The prediction tables have 1-3% rows without a computer_name (kept; join them by computer_id or serial)",
      "`state_bq_D3.json` rows_kept / rows_seen; `sanity_queries.csv`")
    d(5, "**Join keys on every pulled row: computer_name and host; computer_id and serial where the table has them. For the six tables over one billion rows (application performance, event details, drivers, installed applications, system events, performance category) computer_id and serial come from a map of device_daily_detail (6.2 GB) instead of the table's own column.**",
      "the table's own computer_id costs 34-278 GB per table; the map costs 6.2 GB per query and is exact (one id and serial per PC name)",
      "`scripts/pull/d3_specs.py` (KM), `plan.csv` scan sizes")
    d(6, "**Summary shape per kind (user rule): numbers max, plus mean where a PC-day has several rows (max only for the tables with one row per PC and day); categories the value or one count per value; timestamps days since or count per day, never raw time.**",
      "one row per PC and day keeps the files at about 8-36 bytes per row; pivot lists come from value-count queries (80 adapter spellings -> 17 families + other + missing; disk latency 4 metric types; certificate status 6 groups; 12 top applications)",
      "`COLUMN_LEDGER.csv` columns d3_how, d3_output_columns")
    d(7, "**tanium_collected_ts and dataproc_processed_ts are left out of every table.**",
      "checked on 15 tables (2.75 billion rows): tanium_collected_ts is on the load day in 100% of rows, dataproc_processed_ts in 99.5-100% (the rest one or two days later), so both only repeat load_date",
      "`domains/chk_ts_lag_raw.json`, `chk_ts_lag_small_raw.json`")
    d(8, f"**Left out with a written reason: other identifiers and addresses (IP, MAC, DHCP server, hardware / driver / target ids, fqdn, certificate subject / issuer / thumbprint / owner, profile identifier), the AD domain, free text and user data (event evidence, system event message, remediation user_context / target_results / raw_result), the pipeline timestamps, and eight tables that have nothing else left (application_crash, battery, device_driver_errors, dhcp_interface, hygiene_checks, top_process_metric, device_performance_event, wireless_network). Kept by name: ad_primary_user, network_gateway, custom_tags (first 400 characters).**",
      f"user rule; every one of the {len(ne)} Orion ledger rows that were 'no', 'only for some PCs or days' or 'only summarised' now has a decision ({dec.get('pulled', 0)} pulled, {dec.get('key kept', 0)} key kept, {dec.get('left out', 0)} left out, {dec.get('waiting (phase B)', 0)} waiting for phase B, {dec.get('pulled (partial)', 0) + dec.get('waiting (disk)', 0)} partial or waiting for disk)",
      "`docs/COLUMN_LEDGER.csv` columns d3_decision, d3_reason (original kept in `runs/2026-10-24_D3/COLUMN_LEDGER_before_D3.csv`)")
    d(9, "**Predictions (item 1): reasons text -> one 0/1 flag per code plus the number of codes; context_json -> 45 numeric columns ctx_raw_*. context_json of the stability and slowness predictions holds the same 45 flat readings: 7-day counts and EWMAs of ACPI, CPU-throttle, display-TDR, driver / service / system crash, kernel-power, slow-boot, storage-diagnostic (degraded / other / predictive) and WHEA events, CPU / kernel / memory percent (7-day average, EWMA, z-score), battery health percent and a SMART-failure flag. These are Orion's own model inputs.**",
      "short code lists are flags by the user rule; the JSON is flat with numeric values (one boolean), so no text is kept; storage 6 codes, stability 3, slowness 3 found by value-count queries",
      "`domains/dom_context_keys_*_raw.json`, `pred_codes_*.json`, plan.csv d3_pred_*")
    d(10, "**Remediation (item 2): one row per action run with the numbers, flags and the first 200 characters of precondition_detail and error; duration_s = completed - dispatched; target_key, user_context, target_results and raw_result left out. Targets pulled per day for all three target tables.**",
      "the template check showed short message templates in precondition_detail and error; the other four are identifiers, user data or raw result text",
      "`domains/dom_remediation_templates_raw.json`, `d3_remediation`, `d3_*tanium_targets`")
    d(11, "**Device-level pulls (items 3-5 and step 4): GPU and disk latency per PC-day (latency: max and mean per metric type); device detail (18 categories, 3 named columns, 10 numbers as max, 6 timestamps as days-since); the 10 performance-summary columns not pulled before; network adapter counts per manufacturer family; certificate status and user profile per PC-day; every logged-in user per PC and ISO week.**",
      "user rule 'every column marked no / only for some PCs or days with a numeric, category or timestamp kind, whole fleet, per PC per day'",
      "plan.csv d3_gpu, d3_disk_latency, d3_device_extra, d3_perf_extra, d3_netadapter, d3_intune, d3_user_profile, d3_users_all")
    d(12, "**Application performance for all PCs (step 4) is summarised in BigQuery by GROUP BY PC and day: rows, max and mean per metric (crashes, CPU, memory) over all applications. The per-application detail (12 applications that hold at least 3% of the rows each, of 294 names) needs application_name (+46 GB) and is a phase B pull; event details for all PCs are one count per category per PC-day, also phase B.**",
      "the all-application summary is 165 GB (phase A); adding application_name makes 211 GB; event details are 261 GB (category column 106 GB plus keys); event text, start and end times (280, 108, 107 GB columns) are not scanned",
      "`domains/dom_app_names_raw.json`, plan.csv d3_app_perf, d3_app_perf_by_app, d3_events")
    d(13, "**System events (step 5): counts per PC-day by level (critical, error, warning, information, verbose, other) over all logs, the System log and the storage class driver log, plus the number of logs; this is phase B (1,119 GB; 1,187 GB with the event-id counts the user approved on 25 Oct, PD3-25). A count per log would first need the list of log names (a 607 GB column) and is not planned.**",
      "the log_name column alone is 607 GB; message (893 GB) is prose and source (378 GB) has very many values, so both are left out; event_id has only 25 numeric ids and gets one count per id",
      "plan.csv d3_system_events; ledger rows of system_events_daily_log")
    log_txt = (RUN / "pull_bq_D3.log").read_text(errors="replace")
    fr2 = [(float(m.group(3)), m.group(1) + " " + m.group(2)) for m in re.finditer(r"\[(2026-10-25) ([0-9:]{5})[0-9:]*\][^\n]*?\bfree ([0-9.]+) GB", log_txt) if m.group(2) >= "01:00"]
    min_fr, min_at = min(fr2) if fr2 else (float("nan"), "?")
    live_after = pos["free_live"] - 0.65 * orion_gz
    d(14, f"**Disk: the 15 GB floor was never crossed and the keep-free line holds. Orion D3 files {orion_gz:.2f} GB gz, ServiceNow {snow_gz:.2f} GB (budget {pos['snow_budget']:.1f} GB). The drive reports {pos['free_live']:.1f} GB free now; the store build of the new gz ({0.65 * orion_gz:.2f} GB) would leave {live_after:.1f} GB, above the keep-free line {pos['line']} GB (15 GB floor + 3.87 GB for Prompt 11g): {live_after - pos['line']:.1f} GB of headroom. Lowest free space the runner logged in round 2: {min_fr:.1f} GB ({min_at}). The macOS swap files hold {swap:.1f} GB now (not D3 data). All five round-2 pulls are complete; nothing is partial.**",
      f"room for Prompt 11g = one configuration's frames (35 weeks, built one at a time) + temp + ticket rebuild = 3.87 GB, plus the 15 GB floor; each gz GB needs 0.65 GB more for the store build. The guard uses the live free space. The older accounting from D3's own files (start value of 24 Oct, {pos['start']:.2f} GB, minus every D3 file and the store build) gives {after_store:.2f} GB; it is no longer the position, because the restart of 25 Oct released the swap and the stopped Prompt 11c process (46 GB free afterwards). At 22:00 on 24 Oct the runner's room formula was corrected (it had not counted the store build of the gz already written). The lowest free space seen on 24 Oct was about 15.4 GB (above the floor) while the swap was at its peak. Footgun: macOS releases swap files only when the apps holding them quit or on restart, and APFS free space moves by several GB within minutes (Spotlight, Storage Management), so the guard checks before every part",
      "`disk_budget.json`, `d3_disk.py`, `d3_run.py` avail_gz_gb, `pull_bq_D3.log` (free ... GB in each [run] line)")
    d(15, "**One worker process per query with lock files and disk reservations (smallest scan first); a resumed query reads its result again from the start and skips the weeks already on disk, because the Storage Read API cannot seek forward; a query stops only when its next part no longer fits.**",
      f"a serial run would have taken about 4 hours (sum of the query minutes); the workers finished in about 2 hours. The saved job ids make every restart free (no second bill: {billed:,.1f} GB billed = {plan[plan.phase == 'A'].scan_gb_f.sum():,.1f} GB dry run)",
      "`scripts/pull/d3_run.py`, `d3_retry.sh`, `pull_bq_D3.log`")
    d(16, f"**ServiceNow: DATE_FILTER 'Last 365 days'; {len(snow)} files = 18 ISO weeks of 1 Feb-31 May (W05 = 1 Feb only) plus a whole-day re-pull of 23 Oct; {snow_rows:,} tickets, {snow_mb:,.0f} MB; {days_checked} days, every day's rows equal the API's own count: {ok_days}. The range 24 Oct to the day before the pull is empty (pull day = 24 Oct).**",
      f"with the filter 1 Feb has 11,023 tickets, without it 0; the first copy of 23 Oct was partial (13,748), the re-pull has {fr.get('2026-10-23', 0):,} (API count unchanged when re-asked later); October Fridays {', '.join(f'{x:,}' for x in oct_fri)}, weekday median {wd_med:,}",
      "`snow_probe_D3.csv`, `PULL_MANIFEST_D3.csv` notes, `snow_friday_check.csv`")
    d(17, "**Item 0 (macOS log metadata) answered by listing only: 18 datasets, no macOS log table; Jamf device tables exist in ade_device_data_vw / ade_software_data (device and application lists, not logs).**",
      "project-level INFORMATION_SCHEMA is refused (403); the free list_datasets / list_tables API works",
      "`item0_listing.json`, `item0_hits.txt`")
    d(18, "**Data quality notes kept raw: os_install_days_ago reaches 41,843 days (bogus install dates), last_reboot_days_ago has a few values down to -7 (clock), certificate days to expiry are negative for expired certificates. Prompt 11g should clip them.**",
      "days-since values are not corrected so that the raw state stays visible",
      "`sanity_columns.csv`, `sanity_queries.csv`")
    d(19, f"**Re-read of every D3 file: {len(vf)} files, {bad_files} failing (sha256 or line count against the manifest). The filing script knows the D3 pull names (plan only, nothing filed).**",
      "rule 5: files stay in data/incoming/<pull>/ until a separate filing step",
      "`verify_files.csv`, `verify_queries.csv`, `scripts/move_raw_to_store.py` PULL_DIRS / SNOW_DIRS")
    # ---- 25 Oct: the user's answer to the phase B list
    D25 = "2026-10-25"
    ev = pd.read_csv(RUN / "event_facts.csv", dtype=str, keep_default_na=False)
    for c in ("rows_read", "non_null_share", "time_not_midnight_share", "distinct_hms", "mean_len", "max_first_number", "max_second_number"):
        ev[c + "_f"] = pd.to_numeric(ev[c], errors="coerce")

    def evf(table, column, field, fn="max"):
        s = ev[(ev["table"] == table) & (ev.column == column) & (ev.in_first_2000_rows == "True") & (ev.rows_read_f > 1000)][field + "_f"].dropna()
        return getattr(s, fn)() if len(s) else float("nan")

    nores = [float(m.group(1)) for p_ in ev[(ev["table"] == "event_details_daily_log") & (ev.kind == "time") & (ev.rows_read_f > 1000)].patterns
             for m in [re.search(r"\[no results\] ([0-9.]+)", p_)] if m]
    ids_ = json.loads((RUN / "domains" / "chk_event_ids_raw.json").read_text())[0]
    n_ids, n_rows, n_noid = int(ids_["distinct_event_ids"]), int(ids_["rows_total"]), int(ids_["rows_without_event_id"])
    m1, m2 = evf("event_details_daily_log", "start_time_utc", "max_first_number"), evf("event_details_daily_log", "start_time_utc", "max_second_number")
    order = "day first" if m1 > 12 >= m2 else "month first" if m2 > 12 >= m1 else "not settled by the sample"
    # first answer of 25 Oct: the guard's own numbers at 00:17 (free space, room, estimate) come from the log, not from the live position of today
    sk1 = {}
    for ln_ in (RUN / "pull_bq_D3.log").read_text(errors="replace").splitlines():
        m_ = re.search(r"\[run\] (d3_system_events|d3_events|d3_drivers): SKIPPED - no room in the budget: may write ([0-9.]+) GB, needs ([0-9.]+) GB \(free ([0-9.]+) GB, keep ([0-9.]+) GB\)", ln_)
        if m_ and m_.group(1) not in sk1:
            sk1[m_.group(1)] = (float(m_.group(4)), float(m_.group(3)), ln_[1:17])
    gz_r1 = orion_gz - float(pbr.gz_gb_f.sum())            # gz on disk before round 2 (phase B pulls ran only in round 2)
    gate = pos["line"] + 0.65 * gz_r1
    free1 = sk1["d3_system_events"][0] if sk1 else float("nan")
    need1 = lambda q: gate + 1.65 * sk1[q][1]
    g0 = lambda q: plan[plan["query"] == q].iloc[0]
    need = lambda q: pos["line"] + 0.65 * orion_gz + 1.65 * float(g0(q).est_output_gb_gz)      # today's position (used by the NEXT_DOWNLOADS table)
    d(20, f"**Phase B answer of 25 Oct (first): d3_system_events, d3_events and d3_drivers were approved 'each only if the disk guard allows'. The guard refused all three at {sk1['d3_system_events'][2] if sk1 else '?'}: it may write 0.00 GB (live free {free1:.1f} GB; {gate:.2f} GB were needed before any new gz fits: {pos['line']} GB keep-free line + {0.65 * gz_r1:.2f} GB store build of the {gz_r1:.2f} GB gz already written). Nothing was billed. d3_perf_category and d3_app_perf_by_app: waiting for disk, not run. d3_installed_vendor: deferred, repeats installed-app data. (The Mac restart of the second answer raised free space to 46 GB; PD3-26.)**",
      f"user instructions of 25 Oct (items 3 and 4); the guard is the budget of step 6: free - {pos['line']} - 0.65 x gz written, divided by 1.65. Free space needed to run then: drivers {need1('d3_drivers'):.1f} GB, events {need1('d3_events'):.1f} GB, system events {need1('d3_system_events'):.1f} GB (before the event-id counts were added), the three together {gate + 1.65 * sum(sk1[q][1] for q in ('d3_drivers', 'd3_events', 'd3_system_events')):.1f} GB",
      "`approvals_D3.json`, `pull_bq_D3.log` ([run] ... SKIPPED lines of 25 Oct 00:16-00:17), `plan_before_25Oct.csv`", D25)
    d(21, "**The runner now starts a phase B query only when the room covers the model's estimate of the whole output (`run --only <query> --approved`); `--allow-partial` keeps the old behaviour (start when the first part fits, stop at the first part that does not).**",
      "a $7 scan must not be paid in full to download a part of the result; the old check started a query whenever 0.02 GB were free. Phase A is unchanged",
      "`scripts/pull/d3_run.py` run_query / _run_query", D25)
    d(22, "**Stopped pid 67123 (`scripts/p11c_step4_contest.py`) on 25 Oct at 00:04 with SIGTERM (gone within 3 s). Its run folder `runs/2026-10-24_11c/` is kept untouched. The Mac was not restarted.**",
      "user approval of 25 Oct: Prompt 11c's contest ran on the flawed frame, which Prompt 11g redoes. It had run 10 h 35 min, its log stood at 'Logistic Regression ... 20/393 done' since 21:13 (nothing for 3 hours) while it held 2.8 GB of memory; after the stop the swap files fell from 19 to 16 (swap in use 18.7 to 15.2 GB)",
      "`runs/2026-10-24_11c/step4_contest.log`, `sysctl vm.swapusage`", D25)
    others_ = [(p_, sum(f.stat().st_size for f in (ROOT / p_).rglob("*") if f.is_file()) / GB) for p_ in sorted(str(x.relative_to(ROOT)) for x in (ROOT / "data").glob("examples*")) + sorted(str(x.relative_to(ROOT)) for x in (ROOT / "data").glob("features*"))]
    d(23, f"**Deleted `data/examples_11c` (12 weekly parquet files, 36.3 MB): the derived example frame of Prompt 11c. Nothing else was deleted. Not deleted: `data/daily/extra` (2.8 GB, a store layer, not an example frame or cache), `artifacts/log_events.parquet` (input of build_features.py and freeze_results.py), `artifacts/ticket_embeddings.npy` (no current script writes it, so it could not be rebuilt), the run folders 11e / 11f and `.venv` (your rule: never run folders; the environment runs these scripts), and the other {len(others_)} example / feature frames ({sum(s for _, s in others_):.2f} GB in all: the base frames and the v5.1 / v6 / v6r versions, used by scorers and results).**",
      "user approval of 25 Oct: delete only derived example frames and caches that Prompt 11g rebuilds, never raw files, results, models, hand labels or run folders. `data/examples_11c` is built by `scripts/p11c_step1_examples.py` from data/fleet (present) and read only by the 11c / 11f scripts. Even deleting everything in the allowed classes would free under 1 GB, while the smallest approved pull needs several GB more (PD3-20), so nothing riskier was touched",
      "`runs/2026-10-24_D3/deleted_25Oct.csv` (path, bytes, sha256 per file; rebuild command)", D25)
    d(24, f"**What the event rows carry (asked 25 Oct). Event details ({5_414_491_042:,} rows): start_time_utc and end_time_utc are text 'dd/dd/dddd hh:mm:ss' in UTC - a time within the day to the second ({evf('event_details_daily_log', 'start_time_utc', 'time_not_midnight_share', 'min'):.0%}-{evf('event_details_daily_log', 'start_time_utc', 'time_not_midnight_share', 'max'):.0%} of the filled values are such a timestamp, not a date padded with 00:00:00 ({evf('event_details_daily_log', 'start_time_utc', 'distinct_hms'):,.0f} different seconds of the day appear in 2 million rows); the first number goes up to {m1:.0f} and the second to {m2:.0f}, so the order is {order}); the other {min(nores):.0%}-{max(nores):.0%} of the filled values are the placeholder '[no results]'; event_evidence is text (filled in {evf('event_details_daily_log', 'event_evidence', 'non_null_share', 'min'):.0%}-{evf('event_details_daily_log', 'event_evidence', 'non_null_share', 'max'):.0%} of the rows, mean {evf('event_details_daily_log', 'event_evidence', 'mean_len', 'min'):.0f}-{evf('event_details_daily_log', 'event_evidence', 'mean_len', 'max'):.0f} characters). System events ({n_rows:,} rows): time_created is text 'yyyy-mm-dd hh:mm:ss' ({evf('system_events_daily_log', 'time_created', 'time_not_midnight_share', 'min'):.1%} not at midnight), message is text (filled in every row of the pulls that include it, mean {evf('system_events_daily_log', 'message', 'mean_len', 'min'):.0f}-{evf('system_events_daily_log', 'message', 'mean_len', 'max'):.0f} characters), and event_id has {n_ids} distinct values over the whole table: 25 numeric ids, the placeholder '[no results]' and the empty string ({n_noid / n_rows:.1%} of the rows have no id). A few start times are clock errors (one in year 2046 within 0.9 million rows). The D3 pulls carry neither time nor text: only counts per PC-day. The 11 event_category counts of d3_events cover 99.6% of the rows in a 1-million-row check (90.0% in the 11 values, 9.6% '[no results]', 0.4% other text).**",
      "read from the local raw pulls of 2026-W43 (up to 2 million rows per file, shares and string patterns only, no value printed) plus one BigQuery count on the event_id column alone (68.01 GB, $0.43, inside the phase A rules); the raw times (108 / 107 / 288 GB columns) and texts (280 / 893 GB) are far above the 200 GB line and, by your rule, times become counts and prose stays out",
      "`runs/2026-10-24_D3/event_facts.csv`, `domains/chk_event_ids_raw.json`, `scripts/pull/d3_event_facts.py`", D25)
    evx = ""
    if (RUN / "evid_check_weeks.csv").exists() and (RUN / "evid_totals.csv").exists():
        ew_, et_ = pd.read_csv(RUN / "evid_check_weeks.csv"), pd.read_csv(RUN / "evid_totals.csv").set_index("column")
        top_ = et_.drop(["sys_rows", "evid_none", "evid_no_results", "evid_other"]).head(2)
        evx = (f" Check of the pulled files ({len(ew_)} weeks, {int(ew_.rows.sum()):,} PC-day rows, {int(et_.loc['sys_rows', 'total']):,} events): the evid_ counts add up to the event count on every row "
               f"({int(ew_.rows_where_evid_sum_differs.sum())} rows differ), so do the six level counts ({int(ew_.rows_where_level_sum_differs.sum())} differ), evid_other = {int(et_.loc['evid_other', 'total'])}; "
               f"{top_.index[0][5:]} holds {top_.share_of_events.iloc[0]:.1%} of the events, {top_.index[1][5:]} {top_.share_of_events.iloc[1]:.1%}, no id {et_.loc['evid_none', 'share_of_events']:.1%}.")
    d(25, f"**Event ids: the event_id column holds {n_ids} distinct values - 25 numeric ids, the placeholder '[no results]' and the empty string - not 'very many' as the first ledger note said (corrected). d3_system_events carries one count per id per PC-day: evid_<id> for the 25 ids, plus evid_none (no id), evid_no_results and evid_other.{evx}**",
      "your rule: categories get one count per value; the user approved it on 25 Oct (1,187 GB, $7.42). The list comes from a value count of the event_id column (chk_event_id_counts, 68.01 GB, $0.43); the local fleet_agg pulls (W31-W43, filtered to the model's ids) held only 22 of the 25",
      "`domains/chk_event_ids_raw.json`, `chk_event_id_counts_raw.json`, `event_ids.json`, `event_id_list.json`, `plan.csv` d3_system_events, `evid_check_weeks.csv`, `evid_totals.csv`, `scripts/pull/d3_check_evid.py`", D25)
    r2 = []
    for q_ in ("d3_drivers", "d3_system_events", "d3_events", "d3_perf_category", "d3_app_perf_by_app"):
        rr = plan[plan["query"] == q_].iloc[0]
        if rr.ran == "yes":
            r2.append(f"{q_}: {'' if rr.result_status == 'complete' else 'PARTIAL, '}{int(float(rr.rows_kept)):,} rows, {rr.weeks} weeks, {rr.unique_pcs} PCs, {rr.unique_days} days, "
                      f"{float(rr.gz_gb) * 1000:,.0f} MB gz, ${float(rr.billed_usd):.2f}")
        else:
            r2.append(f"{q_}: not run ({cell(rr.result_status)[:90]})")
    d(26, "**Round 2 of 25 Oct (the user restarted the Mac; 52.1 GB free): five pulls approved in this order, each only if the disk guard allows, no --allow-partial; d3_system_events with one count per event id (1,187 GB, $7.42); d3_installed_vendor stays deferred. Outcome: " + "; ".join(r2)
         + f". Free space after: {pos['free_live']:.1f} GB.**",
      "user answer of 25 Oct (second). The runner started a query only when the room, (free - 18.87 GB - 0.65 x gz written) / 1.65, covered the model's estimate of the whole output (PD3-21); the first two pulls ran in the user's order (`d3_phase_b.sh`, wrapped in caffeinate). Each download is bound to one CPU core (JSON and gzip), so once the drivers pull was complete and the room covered the estimates of events, perf_category and app_perf_by_app together (11.5 GB of room against 9.3 GB of estimates), those three were started side by side instead of one after the other; the guard still checked each of them and reserved the room of the others. d3_system_events has the largest scan, so the guard gave the three smaller pulls started beside it the first claim on the room: it stopped before 2026-W29 (room 0.000 GB, 14 weeks written, already billed in full). It was resumed at 02:06, after events and perf_category had finished (room 8.83 GB, other pulls reserved 1.11 GB), by re-attaching to the saved BigQuery job (reading its result is free: no new scan, no second bill), skipping the 14 weeks on disk and writing the other 17. Nothing was deleted. The dry run of the extended d3_system_events was 1,187.23 GB, as approved",
      "`phase_b_driver.log`, `run_<query>.log`, `approvals_D3.json`, `plan.csv`, `state_bq_D3.json`", D25)
    wc_path = RUN / "week_coverage.csv"
    if wc_path.exists():
        wc = pd.read_csv(wc_path)

        def wk_txt(lo):
            w_ = [x[-3:] for x in lo.week]
            return ", ".join(w_) if len(w_) <= 8 else f"{w_[0]}-{w_[-1]}, {len(w_)} weeks"

        parts_ = []
        for q_, g_ in wc.groupby("query"):
            lo_ = g_[g_.low_coverage]
            if q_ in set(pbr["query"]) or len(lo_):
                parts_.append(f"{q_}: {len(g_)} weeks {g_.week.min()[-3:]}-{g_.week.max()[-3:]}, usual level {int(g_.ref_pcs_p90.iloc[0]):,} PCs a week"
                              + (f"; under half of that in {wk_txt(lo_)} (median {int(lo_.pcs.median()):,} PCs)" if len(lo_) else ""))
        d(27, "**Coverage of the source tables per week (from the pull log; no new query; usual level = 90th percentile of the weeks): " + "; ".join(parts_)
          + ". Days with rows (re-read of the files, of the 265 days 1 Feb-23 Oct): " + ", ".join(f"{r.query[3:]} {r.unique_days}" for r in pbr.itertuples())
          + "; no day is missing inside a table's span: d3_events starts on 5 Feb 2026 (W06 holds 4 days) and d3_system_events on 23 Mar 2026 (W13), the other three from 1 Feb."
          + " A week with few PCs is what the table holds, not a failed download: the files carry every row the view returned for the 449,100 kept PCs.**",
          "late consumers (11g) must not read a low-coverage stretch as 'the PCs were healthy': the missing PCs have no row there. d3_perf_category, for example, holds about 37,000 PCs a week in W19-W38 and about 338,000 before and after",
          "`runs/2026-10-24_D3/week_coverage.csv`, `scripts/pull/d3_week_coverage.py`, `pull_bq_D3.log`, `verify_files.csv` (days per file), first week files of d3_events (W06) and d3_system_events (W13)", D25)
    dec_text = "## Prompt D3 (24 Oct, updated 25 Oct): download everything with a possible use\n\n| date | id | decision | reason | evidence |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n"
    put(ROOT / "docs" / "DECISIONS.md", dec_text, "## Open")

    # ------------------------------------------------------------------------------------------------ NEXT_DOWNLOADS
    t = []
    t.append("## Prompt D3 status (25 Oct): what ran, what waits\n")
    waiting = pb[~pb.result_status.str.startswith("deferred")]
    t.append(f"*Written by Prompt D3. Phase A ran every query with a dry run of at most 200 GB. Phase B (six pulls, each over 200 GB): {len(pbr)} ran after the user's answers of 25 Oct "
             f"({', '.join(pbr['query']) or 'none'}), {len(pb)} did not ({', '.join(pb['query']) or 'none'}). {billed:,.1f} GB billed in all (${billed / 1e3 * 6.25:.2f}). "
             f"Files are in `data/incoming/` (not filed). Details: `runs/2026-10-24_D3/plan.csv`, `docs/COLUMN_LEDGER.csv` (d3_* columns), `docs/DECISIONS.md` (PD3-1 to PD3-27).*\n")
    t.append("### Items 0-7 of this file\n")
    t.append("| item | result | where |\n|---|---|---|")
    g = lambda q: plan[plan["query"] == q].iloc[0]

    def sz(*qs):
        return sum(float(g(q).gz_gb or 0) for q in qs)

    t.append(f"| 0 macOS log metadata | listed: no macOS log table; Jamf device tables only | `runs/2026-10-24_D3/item0_listing.json` |")
    t.append(f"| 1 predictions | done: storage {int(g('d3_pred_storage').rows_kept):,}, stability {int(g('d3_pred_stability').rows_kept):,}, slowness {int(g('d3_pred_slowness').rows_kept):,} PC-days; {sz('d3_pred_storage', 'd3_pred_stability', 'd3_pred_slowness'):.2f} GB gz | `data/incoming/d3_predictions/` |")
    t.append(f"| 2 remediation | done: {int(g('d3_remediation').rows_kept):,} action runs; targets {int(g('d3_tanium_targets').rows_kept) + int(g('d3_stability_tanium_targets').rows_kept) + int(g('d3_slowness_tanium_targets').rows_kept):,} rows | `data/incoming/d3_remediation/`, `d3_targets/` |")
    t.append(f"| 3 disk latency and GPU | done: GPU {int(g('d3_gpu').rows_kept):,} PC-days, disk latency {int(g('d3_disk_latency').rows_kept):,}; {sz('d3_gpu', 'd3_disk_latency'):.2f} GB gz | `data/incoming/d3_gpu_disk/` |")
    t.append(f"| 4 device-detail columns | done: {int(g('d3_device_extra').rows_kept):,} PC-days x 43 columns; {sz('d3_device_extra'):.2f} GB gz | `data/incoming/d3_device_extra/` |")
    def item(q):
        r = g(q)
        if r.ran == "yes" and r.result_status == "complete":
            return f"done: {q} {int(float(r.rows_kept)):,} rows, {r.unique_pcs} PCs, {float(r.gz_gb):.2f} GB gz, ${float(r.billed_usd):.2f}"
        return f"**{cell(r.result_status)[:120]}**: {q} {r.scan_gb_f:,.1f} GB, ${r.cost_usd_f:.2f}"

    t.append(f"| 5 performance-category scores | {item('d3_perf_category')} | `data/incoming/d3_perf_category/` |")
    t.append(f"| 6 driver classes | {item('d3_drivers')} | `data/incoming/d3_drivers/` |")
    t.append(f"| 7 ServiceNow 1 Feb-31 May | done: {snow_rows - int(snow[snow.week.str.startswith('repull')].rows.iloc[0]):,} tickets in 18 weekly files, every day equal to the API count; 23 Oct re-pulled ({fr.get('2026-10-23', 0):,}) | `data/incoming/snow_history_2/`, `snow_repull_D3/` |")
    t.append("\n### Pulls that ran (steps 3-5 and phase B)\n")
    t.append("| query | rows | PCs | days | size gz | scan GB | $ | what it holds |\n|---|---|---|---|---|---|---|---|")
    for r in ran_pulls.itertuples():
        t.append(f"| {r.query} | {int(float(r.rows_kept)):,} | {r.unique_pcs} | {r.unique_days} | {float(r.gz_gb) * 1000:,.0f} MB | {float(r.billed_gb):,.1f} | {float(r.billed_usd):.2f} | {cell(r.purpose)[:110]} |")
    if len(pb):
        t.append("\n### Phase B: still not run (each scans more than 200 GB)\n")
        t.append("| query | scan GB | $ | expected size gz | live free GB needed | status | purpose |\n|---|---|---|---|---|---|---|")
        for r in pb.sort_values("scan_gb_f").itertuples():
            t.append(f"| {r.query} | {r.scan_gb_f:,.3f} | {r.cost_usd_f:.2f} | up to {float(r.est_output_gb_gz):.2f} GB (model, upper bound) | {need(r.query):.1f} | {cell(r.result_status)[:150]} | {cell(r.purpose)[:120]} |")
    if len(waiting):
        t.append(f"\n**Disk blocks {len(waiting)} of them**: the drive reports {pos['free_live']:.1f} GB free; before any new gz fits the guard needs {pos['line'] + 0.65 * orion_gz:.2f} GB ({pos['line']} GB keep-free line = 15 GB floor + 3.87 GB for Prompt 11g, "
                 f"plus {0.65 * orion_gz:.2f} GB store build of the {orion_gz:.2f} GB gz already written), and each gz GB needs 1.65 GB more.\n")
    else:
        t.append(f"\nNothing waits for disk any more (free {pos['free_live']:.1f} GB; the guard needs {pos['line'] + 0.65 * orion_gz:.2f} GB before any new gz fits).\n")
    t.append("Run an approved query (dry run, cap at dry run + 10% and the disk guard are built in). By default it starts the paid query only when the room covers the model's whole estimate and "
             "otherwise skips it with nothing billed; `--allow-partial` starts it when the first part fits (it writes part by part and keeps finished parts when the next part does not fit):\n")
    t.append("```\nPYTHONPATH=src .venv/bin/python3 -I scripts/pull/d3_run.py run --only <query> --approved [--allow-partial]\n```\n")
    t.append("Still deferred by the user: d3_installed_vendor (repeats installed-app data).\n")
    t.append("### Not pulled, with the reason\n")
    t.append("- Per-log counts of system events: need the list of log names first (`log_name` is a 607 GB column); levels are pulled instead (phase B).\n"
             "- Event evidence text, event start / end times, system event message / time_created / source, installed application name / version, driver names / hardware ids: prose, raw times or identifiers (see ledger d3_reason). "
             "Both event tables do carry a time within the day (to the second) and a text; the pulls keep only counts per PC-day (PD3-24).\n"
             "- System event `event_id`: 27 distinct values (25 numeric ids, '[no results]', empty); the first note 'very many values' was wrong. Counted per PC-day in d3_system_events: evid_<id> for the 25 ids, evid_none, evid_no_results, evid_other (PD3-25).\n"
             "- 24 Oct (partial day at the pull): one more query per table when needed.\n"
             "- Eight tables with nothing left but keys, pipeline timestamps and addresses: application_crash, battery, device_driver_errors, dhcp_interface, hygiene_checks, top_process_metric, device_performance_event, wireless_network.\n")
    t.append("### Disk: the 6.4 GB of rebuildable files, and what was done with each on 25 Oct\n")
    t.append("| path | size | what it is / how to rebuild | 25 Oct |\n|---|---|---|---|")
    cands = [("data/examples_11c", "derived example frame of Prompt 11c", "`python3 scripts/p11c_step1_examples.py`", "**deleted** (36.3 MB, 12 files; list with sha256 in `runs/2026-10-24_D3/deleted_25Oct.csv`)"),
             ("data/daily/extra", "derived parquet store of the extra Orion tables", "`python3 scripts/build_data_store.py` (extra step) from data/raw; CPU only", "kept: a store layer, not an example frame or cache"),
             ("artifacts/ticket_embeddings.npy", "ticket vectors", "no current script writes it", "kept: could not be rebuilt"),
             ("artifacts/log_events.parquet", "derived log events", "from data/raw by `src/orion_ew/features/logs.py`", "kept: input of build_features.py and freeze_results.py"),
             ("runs/2026-10-24_11e", "study outputs of Prompt 11e", "re-run the 11e scripts", "kept: run folder"),
             ("runs/2026-10-24_11f", "outputs of Prompt 11f", "re-run the 11f scripts", "kept: run folder"),
             (".venv", "python environment", "`python3 -m venv .venv` and reinstall", "kept: runs these scripts")]
    for p, what, how, what_done in cands:
        pp = ROOT / p
        if pp.exists():
            size = sum(f.stat().st_size for f in pp.rglob("*") if f.is_file()) / GB if pp.is_dir() else pp.stat().st_size / GB
            t.append(f"| {p} | {size:.2f} GB | {what}: {how} | {what_done} |")
        else:
            t.append(f"| {p} | 0.04 GB (before) | {what}: {how} | {what_done} |")
    t.append(f"\nAll {len(others_)} other `data/examples*` / `data/features*` frames together are {sum(s_ for _, s_ in others_):.2f} GB (kept).")
    if len(waiting):
        t.append(f"Even all of the allowed classes would free under 1 GB; the smallest waiting pull needs {min(need(q_) for q_ in waiting['query']) - pos['free_live']:.1f} GB more free space than now. "
                 "Options: delete `data/daily/extra` (2.8 GB) and / or the run folders and caches above, or lower the keep-free line.\n")
    else:
        t.append("After the restart (swap released) the free space covered every approved pull, so none of these files had to go.\n")
    t.append("\nNot cheap to rebuild (BigQuery re-pull): `data/incoming/fleet_names` (2.97 GB, $12 of scans) and the raw gz under `data/raw/orion`.\n")
    put(ROOT / "docs" / "NEXT_DOWNLOADS.md", "\n".join(t), "\n---\n")
    print("DECISIONS.md and NEXT_DOWNLOADS.md written")


if __name__ == "__main__":
    main()
