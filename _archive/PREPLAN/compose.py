import json, os, collections, re
import gen
from gen import *
OUT = "<project>/docs/build_log/DATA_EXPLAINED.md"
PQ = json.load(open(f"{DE}/pq_profile.json"))
L = []
def add(*a): L.extend(a)
add("# Data explained: what one row is in each source table",
    "",
    "Read only. Built on 26 Oct 2026 from the files themselves (nothing trained, no `make plan`/`make run`, no code or config changed).",
    "",
    "**How to read the numbers.**",
    "- *Rows, PCs and dates* of the five tables device_performance_daily_summary, device_daily_detail, application_crash_daily_log, d3_system_events and d3_events come from a full pass over every file in the week folders **W05–W39 only**; for the two big event tables (event_details_daily_log, system_events_daily_log) only the **first 20,000 lines of each file** were read, and their whole-table counts are quoted from `docs/build_log/L0.md` (marked 'L0'). Rows dated after the frame cut-off 2026-09-27 would be skipped and counted; none were found in the full passes. The folders for weeks W40–W43 (locked test and live check) and the whole `oct_extend` pull (it lives in W40+ folders) were **not opened**; where a number for them is quoted it comes from an earlier document and is marked so.",
    "- *Distinct PCs* = distinct salted keys of the computer name. *PC-days* = distinct (PC, day) pairs, counted per file and summed over the files of a pull, so a PC-day that appears in two pulls is counted twice in the total line and once per pull in the pull table.",
    "- *Missing* = key absent, null, or an empty/blank string, as a share of the rows in which the column appears. *Sentinel strings* (text such as `NaN`, `None`, `null`, `N/A`) are counted separately; the raw files also use `Not Available in Tanium`, `[no results]` and `TSE-Error: ...` as 'no value' markers; those are **not** counted as missing here (they are ordinary text in the file).",
    "- *Type* is what the file stores. The raw jsonl files store almost everything as text; 'text holding numbers' means at least 98% of the non-missing values parse as numbers.",
    "- **Privacy.** Computer names, hostnames, serials, computer ids and user names are shown only as salted keys (`pc_…`, `id_…`). IP addresses are shown as `<ip>`, domain\\user strings as `<domain/user>`. Free text (event messages, evidence, ticket text) is shown through a *safe-word filter*: only words that occur in at least 30 different PCs (30 different callers for tickets) survive, other words become `·` and numbers become `#`; this removes names that belong to one PC or person, it is a filter, not a proof, so read the examples as shapes.",
    "")
add("## At a glance", "",
    "| table | one row = | rows | distinct PCs | first – last day | columns |", "|---|---|---|---|---|---|",
    "| device_performance_daily_summary | one PC on one day (performance readings) | 24,075,891 | 373,892 | 2026-07-25 – 2026-09-27 | 21 |",
    "| device_daily_detail | one PC on one day (device description) | 25,888,818 | 373,885 | 2026-07-25 – 2026-09-27 | 58 |",
    "| event_details_daily_log | one detected event of one PC (category, evidence, start, end) | 395.7 M lines in the whole tree (L0); sample 984,527 | 57,361 in fleet_uniform alone (L0) | 2026-07-25 – 2026-10-21 (L0) | 10 |",
    "| application_crash_daily_log | one application (name, version) that crashed on one PC on one day | 26,466,302 | 373,911 | 2026-07-25 – 2026-09-27 | 8 |",
    "| registry (pcs.parquet) | one PC | 439,223 | 439,223 | 2025-09-08 – 2026-10-23 (first/last seen) | 17 |",
    "| d3_system_events | one PC on one day: counts by level and by 25 event IDs | 56,477,001 | 378,473 | 2026-03-23 – 2026-09-27 | 51 |",
    "| d3_events | one PC on one day: counts by event category | 78,688,631 | 438,171 | 2026-02-05 – 2026-09-27 | 19 |",
    "| system_events_daily_log (message text) | one Windows event-log entry | 290.7 M lines (L0, six text pulls) ; sample 995,566 | 12,243 in the sample | 2026-07-25 – 2026-09-27 in the sample | 15 over all pulls |",
    "| ticket store | one ServiceNow incident | 3,562,328 (W05–W39) | 71,579 linked | 2026-01-31 – 2026-09-27 | 117 |", "",
    "Notes: in `computer_name`/`host`/`computer_id`/`serial`, `host` repeats the name (same salted key), `computer_id` and `serial` are separate identifiers. About 1% of PC-days in the three raw readings tables appear in more than one pull (rows per PC-day 1.01); the d3 tables have exactly one row per PC-day.", "")
# ---------------------------------------------------------------- readings tables
import csv
SAMPLED = {"event_details_daily_log", "system_events_daily_log"}
def l0_table(table):
    p = "<project>/docs/build_log/L0_counts/l0_raw_by_pull_%s.csv" % table
    rows = list(csv.DictReader(open(p)))
    L = ["| pull | kind | lines (whole folder tree) | lines with text | distinct PCs | first day | last day |", "|---|---|---|---|---|---|---|"]
    tot = 0
    for r in rows:
        L.append(f"| {r['pull']} | {r['kind']} | {int(r['rows']):,} | {int(r['text_rows']):,} | {int(r['pcs']):,} | {r['first_day']} | {r['last_day']} |"); tot += int(r["rows"])
    return L, tot
def sample_pulltable(M):
    L = ["| pull | files | sampled lines | distinct PCs in sample | PC-days in sample | lines per PC-day (sample) | first day in sample | last day in sample |", "|---|---|---|---|---|---|---|---|"]
    for k, p in M["pulls"].items():
        L.append(f"| {k} | {p['files']} | {p['rows']:,} | {len(p['pcs']):,} | {p['pairs']:,} | {p['rows'] / max(1, p['pairs']):.1f} | {p['first']} | {p['last']} |")
    return L
def schema_by_pull(res, pulls_text):
    by = collections.defaultdict(collections.Counter); rows = collections.Counter()
    for s_ in res:
        for c, d in s_["cols"].items():
            if c != "_textex": by[s_["pull"]][c] += d["n"]
        rows[s_["pull"]] += s_["rows"]
    allc = []
    for p in by:
        for c in by[p]:
            if c not in allc: allc.append(c)
    L = ["| pull | has message text? | " + " | ".join(allc) + " |", "|---|---|" + "---|" * len(allc)]
    for p in by:
        L.append(f"| {p} | {pulls_text.get(p, '')} | " + " | ".join("x" if by[p].get(c, 0) >= 0.99 * rows[p] else ("-" if not by[p].get(c) else "part") for c in allc) + " |")
    return L
SAMPLE_NOTE = ("*Sampled table.* The first 20,000 lines of **each file** (W30–W39 folders) were read, not every line: enough to read the structure, the columns, the missing shares, "
               "the examples and the lines per PC-day (the first lines of a file are not a random sample: they cover only the first days of that week file and the PCs that come first, so lines per PC-day and the event-ID mix are indicative, not exact). The whole-table counts below are **from `docs/build_log/L0.md` / `L0_counts/` (an earlier full count), "
               "which also include days after 2026-09-27 for the pulls whose folders reach W40+ (`oct_extend`, and the last days of the others); they were not re-read here.*")
TXT = {}
def raw_section(table, folder, title, one_row, extra=None, cols_example=None, pull_note=None):
    sampled = table in SAMPLED
    res = load(table + "_sample") if sampled else load(table)
    if res is None:
        add(f"### {title}", "", f"(scan of `{table}` not finished)", ""); return None
    M = merge(res); safe = safe_vocab(M)
    add(f"### {title}", "", f"Path: `data/raw/orion/{folder}/<week>/<pull>.jsonl.gz`. Files read: {M['files']} (weeks W30–W39 folders; pulls listed below).", "")
    add(f"**1. One row = {one_row}**", "")
    ratio = M["rows"] / max(1, M["pairs"])
    add(f"Decided from the data: {M['rows']:,} {'sampled ' if sampled else ''}rows over {M['pairs']:,} (PC, day) pairs = {ratio:.2f} rows per PC-day.", "")
    if extra: add(*extra, "")
    if sampled:
        l0, tot = l0_table(table)
        add("**3. Counts**", "", SAMPLE_NOTE, "", *l0, "", f"Whole table (L0): **{tot:,}** lines.", "", "Sample (this pass):", "", *sample_pulltable(M), "")
    else:
        add("**3. Counts**", "",
            f"- Rows: **{M['rows']:,}**; distinct PCs: **{len(M['pcs']):,}**; first day **{M['first']}**, last day **{M['last']}**; rows after the cut-off skipped: {M['skipped']}.", "",
            *pulltable(M), "")
    if pull_note: add(pull_note, "")
    tx = dict(M["textex"])
    if table == "application_crash_daily_log" and os.path.exists(f"{DE}/process_name_extra.json"):
        pe = json.load(open(f"{DE}/process_name_extra.json")); tx["process_name"] = pe["process_name"]
        add(f"*Check of `process_name` on a sample of {pe['n']:,} lines (20,000 per file, 10 files): {pe['empty']} empty, {pe['exe_like']:,} ({100 * pe['exe_like'] / pe['n']:.0f}%) look like a program name, {pe['other']:,} ({100 * pe['other'] / pe['n']:.0f}%) are other text (error messages from the collector, or names with paths and symbols); so `process_name` is not always a clean application name.*", "")
    add("**2. Columns**", "", *colstable(M, safe, tx), "")
    ex = examples(M, ["fleet_uniform", "option_a", "new_pcs", "backfill_extra", "text_pcs"] + list(M["pulls"]), safe, cols_example)
    add("**4. Five example rows** (first rows of one file; identifiers replaced)", "", *ex, "")
    return M
add("## 1. Orion readings tables", "")
M_dps = raw_section("device_performance_daily_summary", "device_performance_daily_summary", "device_performance_daily_summary", "one PC on one day (CPU, memory and performance-score readings of that day)",
    cols_example=["computer_name", "load_date", "performance_overall_score", "avg_cpu_utilization", "avg_memory_utilization", "memory_pressure_avg", "max_cpu_utilization", "computer_id"])
M_ddd = raw_section("device_daily_detail", "device_daily_detail", "device_daily_detail", "one PC on one day (the device's description that day: OS, build, disk, RAM, model, uptime, network, last user)",
    cols_example=["computer_name", "load_date", "operating_system", "os_release_id", "ram_gb", "model", "manufacturer", "chassis_type", "country", "device_role_type", "serial_number"])
M_edl = raw_section("event_details_daily_log", "event_details_daily_log", "event_details_daily_log", "one detected event (a category such as app crash, memory, Wi-Fi signal) on one PC, with its evidence text and start and end time",
    cols_example=["computer_name", "load_date", "event_category", "event_evidence", "start_time_utc", "end_time_utc"])
M_acl = raw_section("application_crash_daily_log", "application_crash_daily_log", "application_crash_daily_log", "one application (name and version) that crashed on one PC on one day, with the number of crashes",
    cols_example=["computer_name", "load_date", "process_name", "application_version", "crash_count", "computer_id"])
# ---------------------------------------------------------------- registry
R = PQ["registry"]
add("## 2. Registry (`data/store/fleet/pcs.parquet`)", "",
    "**1. One row = one PC** (decided from the data: %s rows, %s distinct salted PC keys: exactly one row per key)." % (f"{R['rows']:,}", f"{R['distinct_pc_key']:,}"), "",
    f"**3. Counts.** Rows **{R['rows']:,}**; distinct PCs **{R['distinct_pc_key']:,}**; first day (earliest `first_day`) **{R['first']}**, last day (latest `last_day`) **{R['last']}** (this table summarises all days in the device tables, including days after 2026-09-27, but holds no rows for them: it keeps only first and last day per PC, so the registry is not a W40+ data read). In the study population: {R['in_population']:,}; flagged ambiguous (several names for one short host): {R['ambiguous']}.", "",
    "**2. Columns**", "", "| column | type | missing | 3 example values |", "|---|---|---|---|")
for c in R["cols"]:
    add(f"| {c['name']} | {c['type']} | {pct(c['missing'], R['rows'])} | {'; '.join('`' + str(e)[:70] + '`' for e in c['ex']) or '(none)'} |")
add("", "Related files: `pcs_base.parquet` (385,644 PCs, the same columns without country and device role) and `profile_history.parquet` (%s rows: one row per host and day on which the model, manufacturer, chassis or OS changed; host salted in the file's build)." % f"{R['profile_history']['rows']:,}", "",
    "**Exclusion reasons** (counts of the `exclusion` column): " + ", ".join(f"{k}: {v:,}" for k, v in R["group_counts"].items()), "",
    "**4. Five example rows** (host and serials replaced)", "")
cols = ["pc_key", "host", "first_day", "last_day", "is_virtual", "model", "manufacturer", "chassis_type", "operating_system", "exclusion", "in_population", "country", "device_role_type", "serials"]
add("| " + " | ".join(cols) + " |", "|" + "---|" * len(cols))
for r in R["example_rows"]:
    add("| " + " | ".join(str(r.get(c, ""))[:40].replace("|", "/") for c in cols) + " |")
add("")
# ---------------------------------------------------------------- d3 tables
def d3_section(table, folder, title, one_row, kind):
    res = load(table)
    if res is None:
        add(f"### {title}", "", "(scan not finished)", ""); return None
    M = merge(res); safe = safe_vocab(M)
    add(f"### {title}", "", f"Path: `data/raw/orion/{folder}/<week>/{table}.jsonl.gz` (the pull's own file; the same data is also in `data/store/fleet/extra/` as parquet). Files read: {M['files']} (week folders W13/W06 to W39).", "",
        f"**1. One row = {one_row}**", "",
        f"Decided from the data: {M['rows']:,} rows over {M['pairs']:,} (PC, day) pairs = **{M['rows'] / max(1, M['pairs']):.3f} rows per PC-day** (so one row per PC-day).", "",
        "**3. Counts**", "", f"- Rows **{M['rows']:,}**; distinct PCs **{len(M['pcs']):,}**; first day **{M['first']}**, last day **{M['last']}**; after-cut-off rows skipped: {M['skipped']}.", "")
    add("**2. Columns**", "", *colstable(M, safe, M["textex"]), "")
    add("**4. Five example rows**", "", *examples(M, list(M["pulls"]), safe, [c for c in M["cols"] if c in IDCOLS or c in ("day",)] + [c for c in M["cols"] if c not in IDCOLS and c != "day"][:9]), "")
    return M
add("## 3. d3_system_events and d3_events (the two 'D3' daily count tables)", "")
M_se = d3_section("d3_system_events", "system_events_daily", "d3_system_events", "one PC on one day: counts of its Windows event-log entries by level (all logs, System log, Storage log) and one count per each of 25 chosen event IDs", "se")
M_ev = d3_section("d3_events", "events_daily", "d3_events", "one PC on one day: counts of its Orion-detected events by category", "ev")
if M_se:
    S = M_se["sums"]; NZ = M_se["nonzero"]
    ids = [(k[5:], v) for k, v in S.items() if k.startswith("evid_")]
    named = sorted([x for x in ids if x[0].isdigit()], key=lambda x: -x[1])
    other = {k: v for k, v in ids if not k.isdigit()}
    # raw level/source for the id from system_events_daily_log
    RAW = load("system_events_daily_log_sample"); RP = None
    if RAW:
        RM = merge(RAW); RP = RM["pair_cat"]
    def raw_level(i):
        if not RP: return "(raw scan not finished)"
        c = {k.split("|", 1)[1]: v for k, v in RP.items() if k.startswith(i + "|") and not k.startswith("src|") and "idsrc" not in k and "idlog" not in k}
        t = sum(c.values()) or 1
        return ", ".join(f"{k} {100 * v / t:.0f}%" for k, v in sorted(c.items(), key=lambda x: -x[1])[:2]) or "not in the sample"
    def raw_src(i):
        if not RP: return "(raw scan not finished)"
        c = {k.split("|", 1)[1]: v for k, v in RP.items() if k.startswith("idsrc:" + i + "|")}
        t = sum(c.values()) or 1
        return ", ".join(f"{k} {100 * v / t:.0f}%" for k, v in sorted(c.items(), key=lambda x: -x[1])[:1]) or "not in the sample"
    add("### d3_system_events: the event-ID questions (item 5)", "",
        "- **Event-ID column?** No. There is no row per event. The 25 chosen event IDs are 25 **columns** (`evid_<id>`), plus three catch-all columns `evid_none`, `evid_no_results`, `evid_other`. So the table can only say, per PC-day, how many entries of each of those 25 IDs there were.",
        "- **Level column?** Not as one column: the levels are 17 count columns (`all_critical`, `all_error`, `all_warning`, `all_information`, `all_verbose`, `all_other_level`; the same five for `system_` and for `storage_`).",
        "- **Source/provider column?** No. **Message column?** No (a per-PC-day count table has none). **Count column?** Every value column is a count; `sys_rows` is the number of entries in the System log that day and `logs` the number of different logs seen.",
        f"- **Distinct event IDs:** 25 named IDs (+ 3 catch-all buckets). Over all rows read: `evid_none` total {other.get('none', 0):,.0f}, `evid_no_results` {other.get('no_results', 0):,.0f}, `evid_other` {other.get('other', 0):,.0f}.",
        f"- **Rows per PC per day:** {M_se['rows'] / max(1, M_se['pairs']):.3f} ({M_se['rows']:,} rows / {M_se['pairs']:,} PC-days).", "",
        "**The 20 most common event IDs** (total of the column over all rows read; PC-days with a non-zero count; level and source are **not** in this table, so they are taken from the raw message file `system_events_daily_log`, where each line has them; those percentages are over the PCs of that pull only, W30–W39):", "",
        "| rank | event ID | total count | PC-days with a count | level in the raw message file | main source in the raw message file |", "|---|---|---|---|---|---|")
    for n, (i, v) in enumerate(named[:20], 1):
        add(f"| {n} | {i} | {v:,.0f} | {NZ.get('evid_' + i, 0):,} | {raw_level(i)} | {raw_src(i)} |")
    add("", "Level totals over the rows read (all logs): " + ", ".join(f"{k[4:]} {S.get(k, 0):,.0f}" for k in ["all_critical", "all_error", "all_warning", "all_information", "all_verbose", "all_other_level"]), "")
if M_ev:
    S = M_ev["sums"]
    add("### d3_events: the category columns", "",
        "One column per event category (12 named + `ev_no_results` + `ev_other_text`) and `ev_rows` = total events of the PC-day. Totals over all rows read: " + ", ".join(f"{k[3:]} {v:,.0f}" for k, v in sorted(S.items(), key=lambda x: -x[1]) if k.startswith("ev_")), "",
        f"Rows per PC per day: {M_ev['rows'] / max(1, M_ev['pairs']):.3f}.", "")
add("### 7. How d3_events differs from d3_system_events", "",
    "| | d3_system_events | d3_events |", "|---|---|---|",
    "| Source table in Orion | `system_events_daily_log` (Windows event-log entries: level, source, event ID, message) | `event_details_daily_log` (Orion's own detected events: category, evidence text, start and end time) |",
    "| What is counted | log entries, by level (3 groups of logs) and by 25 event IDs | detected events, by category (12 categories) |",
    "| Columns | `day`, 4 id columns, 17 level counts, `sys_rows`, `logs`, 28 event-ID counts | `day`, 4 id columns, 14 category counts, `ev_rows` |",
    "| Text kept | none (message and times left out) | none (text and times left out) |",
    "| Weeks pulled | W13 to W43 (31 week files) | W06 to W43 (38 week files) |",
    "| Rows are | one per PC-day | one per PC-day |",
    "| Linked by | the same `computer_name` / salted PC key | the same |", "",
    "(Pull descriptions: `data/incoming/PULL_MANIFEST_D3_orion.csv`, notes of the two pulls: both 'rows of PCs outside the registry/fleet/retired lists dropped locally'.)", "")
# ---------------------------------------------------------------- message text files
add("## 4. Raw message-text files (the six pulls)", "",
    "Two raw tables hold message or evidence text: `system_events_daily_log` (the Windows event message) and `event_details_daily_log` (the evidence text of an Orion event). A file is named after the **pull** that produced it. The six pulls that carry text and are used are: `option_a`, `backfill_extra`, `oct_extend` (not opened here: its folders are W40+), and the three chosen by tickets, `sep_incident_pull`, `new_pcs`, `text_pcs` (never used for training). `fleet_agg` (no text, counts per host and day) and `fleet_uniform` (event categories per PC-day) are the other pulls in the folders. Which pull is which, and how it was chosen: `docs/build_log/L0.md`.", "")
RAW = load("system_events_daily_log_sample")
if RAW:
    M = merge(RAW); safe = safe_vocab(M)
    add("### system_events_daily_log", "", "Path: `data/raw/orion/system_events_daily_log/<week>/<pull>.jsonl.gz`.", "",
        "**6. One line = one Windows event-log entry** (time, level, source, event ID, message) of one PC.", "",
        f"Decided from the data: {M['rows']:,} sampled lines over {M['pairs']:,} (PC, day) pairs = **{M['rows'] / max(1, M['pairs']):.1f} lines per PC per day** on average (sample).", "",
        "**Pulls (file names), whole table, from L0:**", "", *l0_table("system_events_daily_log")[0], "", "**Sample of this pass:**", "", *sample_pulltable(M), "",
        f"Sample: {M['rows']:,} lines, {len(M['pcs']):,} distinct PCs, {M['first']} to {M['last']}. Message length: mean {M['textlen'] / max(1, M['textn']):.0f} characters.", "",
        "**Columns** (a column can be absent from some pulls: `n` below is the share of lines in which the key appears):", "", *colstable(M, safe, M["textex"]), "")
    add("Presence of each key (share of lines): " + ", ".join(f"{c} {100 * m['n'] / M['rows']:.0f}%" for c, m in M["cols"].items() if c != "_textex"), "")
    cat = M["cat"]
    add(f"Distinct event IDs in the sampled raw lines: **{len(cat.get('event_id', {})):,}**; distinct levels: {dict(cat.get('level', {}))}; distinct sources: {len(cat.get('source', {})):,}; logs seen: {dict(cat.get('log_name', {}))}", "")
    add("**Which columns each pull's file has** (x = in every sampled line, - = absent):", "", *schema_by_pull(RAW, {"option_a": "yes (one of the six)", "backfill_extra": "yes (six)", "oct_extend": "yes (six; folders W40+, not opened)", "sep_incident_pull": "yes (six; chosen by tickets)", "new_pcs": "yes (six; chosen by tickets)", "text_pcs": "yes (six; chosen by tickets)", "fleet_agg": "NO: aggregated counts, one line = host, day, log, level, event ID and a count `n`"}), "",
        "*`fleet_agg` is not one of the six text pulls: its lines are already counts (`n`), keyed by `host` and `day` instead of `computer_name` and `load_date`; its lines are left out of the event-ID statistics.*", "")
    add("**Five example lines**", "", *examples(M, ["option_a", "new_pcs", "text_pcs", "backfill_extra"] + list(M["pulls"]), safe), "")
RAWE = load("event_details_daily_log_sample")
if RAWE:
    M = merge(RAWE); safe = safe_vocab(M)
    add("### event_details_daily_log (text pulls)", "", "**Which columns each pull's file has** (x = in every sampled line, - = absent):", "", *schema_by_pull(RAWE, {"option_a": "yes (one of the six)", "backfill_extra": "no evidence text (category and start time only)", "oct_extend": "yes (six; folders W40+, not opened)", "sep_incident_pull": "yes (six; chosen by tickets)", "new_pcs": "yes (six; chosen by tickets)", "text_pcs": "yes (six; chosen by tickets)", "fleet_uniform": "yes, but not one of the six: uniform fleet pull, event categories per PC-day"}), "", "**6. One line = one detected event of one PC** (category, evidence text, start and end time).", "",
        f"Decided from the data: {M['rows']:,} sampled lines over {M['pairs']:,} PC-days = **{M['rows'] / max(1, M['pairs']):.1f} lines per PC per day** (sample).", "",
        "**Pulls, whole table, from L0:**", "", *l0_table("event_details_daily_log")[0], "", "**Sample of this pass:**", "", *sample_pulltable(M), "",
        f"Evidence text length: mean {M['textlen'] / max(1, M['textn']):.0f} characters over {M['textn']:,} lines with text ({100 * M['textn'] / max(1, M['rows']):.0f}% of lines). Event categories: {dict(M['cat'].get('event_category', {}).most_common(14))}", "")
# ---------------------------------------------------------------- tickets
T = PQ["tickets"]
add("## 5. Ticket store (`data/store/tickets/2026-Www.parquet`)", "",
    f"**1. One row = one ServiceNow incident (ticket)**, decided from the data: {T['rows']:,} rows, {T['distinct_number']:,} distinct ticket numbers (every number once). Files read: {T['files']} week files (W05–W39); the week files W40–W43 ({', '.join(T['skipped_files'])}) were **not opened**.", "",
    f"**3. Counts.** Rows **{T['rows']:,}**; distinct PCs linked by the v5 link (`pc_key_v5`) **{T['distinct_pc_key_v5']:,}**; opened from **{T['first']}** to **{T['last']}**. Columns: {T['ncols']}. Rows per week file: min {min(T['per_week'].values()):,}, max {max(T['per_week'].values()):,} (`{min(T['per_week'], key=T['per_week'].get)}` and `{max(T['per_week'], key=T['per_week'].get)}`). Also `ticket_links.parquet` ({PQ['ticket_links']['rows']:,} rows: one ticket-to-PC link candidate each, columns {', '.join(PQ['ticket_links']['cols'])}). Ticket states in the profile week {T['profile_week']}: {T['states']}.", "",
    f"**2. Columns** (missing over all {T['rows']:,} rows; examples from week {T['profile_week']}; 'salted' = identifier or near-unique value, 'safe-word filter' = free text):", "",
    "| column | type | missing | kind | 3 example values |", "|---|---|---|---|---|")
for c in T["cols"]:
    add(f"| {c['name']} | {c['type']} | {100 * c['missing_share']:.1f}% | {c['kind'].split(' (')[0]} | {'; '.join('`' + str(e).replace('|', '/')[:60] + '`' for e in c['ex']) or '(empty in that week)'} |")
add("", "**4. Five example rows** (selected columns; ticket number and PC key salted, text through the safe-word filter)", "")
cols = list(T["example_rows"][0])
add("| " + " | ".join(cols) + " |", "|" + "---|" * len(cols))
for r in T["example_rows"]:
    add("| " + " | ".join(str(r[c]).replace("|", "/")[:45] for c in cols) + " |")
add("")
open(OUT, "w").write("\n".join(L))
print(len(L), "lines")
