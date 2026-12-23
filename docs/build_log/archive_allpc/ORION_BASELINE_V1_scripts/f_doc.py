"""ORION_BASELINE_V1, step F: assembles docs/build_log/ORION_BASELINE_V1.md from the rendered tables (e_render.py) and the hand-written part 1."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "reports" / "orion_baseline_v1"
D = json.load(open(R / "_rendered.json"))
import pandas as pd
SIZES = pd.read_csv(R / "sample_sizes.csv")
CASEN = pd.read_csv(R / "part3_case_counts.csv")

sz = SIZES.set_index("ptype")
sample_line = f"{int(sz['sample_pcs'].sum()):,} PCs (Windows {int(sz.loc['Windows', 'sample_pcs']):,}, Mac {int(sz.loc['Mac', 'sample_pcs']):,}, VM {int(sz.loc['VM', 'sample_pcs']):,}) out of {int(sz['registry_pcs'].sum()):,}"

P1_TABLES = """
| Orion table (local name) | One row is | Collected | Source | How the value is formed | Status |
|---|---|---|---|---|---|
| device_performance_daily_summary -> telemetry: perf_score, cpu_util, cpu_kernel, mem_util | one PC on one day (1.01 rows per PC-day in the raw pull) | once a day (one Tanium collection time per row, about 11:00-12:30 UTC; processed about 13:00 UTC) | Tanium client on the PC; the score is computed by Orion | `performance_overall_score` is a 0-100 integer; `avg_cpu_utilization`, `avg_cpu_kernel_utilization`, `avg_memory_utilization` are whole-number percentages with an `avg_` prefix | table, column names, timestamps and rows per PC-day: documented in the project notes (DATA_EXPLAINED.md); "average over the day" is read from the column prefix; the score being Orion-computed is **inferred**: integers only, range 2-100, never above 100 |
| device_daily_detail -> telemetry: disk_pct, disk_free, uptime (and the device-table readings) | one PC on one day (1.01 rows per PC-day) | once a day, same collection time | Tanium sensors that describe the device; error text such as "TSE-Error: Failed to receive from sensor child process" and "Not Available in Tanium" appear as values | text is stored, e.g. "C: 14%", "C: 815 GB", "14 days" or "Less than 1 day"; the project's parser (`pv()` in `src/ew/data/build_store.py`) takes the first number, and "less than N" becomes N/2 (so under 1 day = 0.5) | text format and parser: documented. That these are **snapshots at collection time**, not daily averages, is **inferred** (one text value per row, no min/max columns). Macs: the disk text lists several volumes ("/: 2%, /System/Volumes/Preboot: 1%, ..."), and the first number is taken, which gives a median of 4% used: **a likely parser problem, to confirm** |
| device_performance_event_daily_summary -> telemetry: event_total, event_netlat, event_appcrash, event_mem, event_netoutage | one PC, one event category, one day | once a day | Orion event detection on top of Tanium data | `event_match_count` per category; the project takes the max per category and day and sums categories for `event_total`; text bands such as "less than 5" are read as their middle (2.5) | counts and the band reading: documented in the pull notes; **inferred**: that a "match" is one detected episode (43% of the daily event totals end in .5, which fits bands read as midpoints) |
| application_crash_daily_log -> telemetry: crash_count; crash: cr_* | one crashing program on one PC on one day | once a day | Tanium (crash log) | `crash_count` per program, max per program and day, then summed over programs (telemetry) or max / number of programs (crash table); placeholder rows (error text instead of a program name) exist | documented (DATA_EXPLAINED.md); only about a third of the rows carry a real program name: **inferred** from the sampled check in that file |
| event_details_daily_log -> events (d3_events) | one detected event of one PC (category, evidence, start, end) in the raw table; **one PC-day** in d3_events | once a day | Orion event detection | count of event rows per category and day (D3 pull, aggregated in BigQuery) | row definition and counts: documented (DATA_EXPLAINED.md, pull manifest "Prompt D3 d3_events"); the exact aggregation SQL is not in the project: **inferred** from the column names and one row per PC-day |
| system_events_daily_log -> system_events (d3_system_events) | one Windows event-log entry in the raw table; **one PC-day** of counts in d3_system_events | once a day | Windows event log (System and Storage logs) read through Tanium; no Mac or Linux rows | count of entries per level and per chosen event number | documented (DATA_EXPLAINED.md: levels, sources, 25 event numbers). The plain meaning of each event number is general Windows knowledge, not checked in the project, except the source and level of the 20 most common (checked in the raw message file) |
| battery_daily_detail -> battery | one battery of one PC on one day, reduced to one PC-day | once a day | Tanium | lowest full-charge-capacity / design-capacity ratio over the PC's batteries (%) and the highest cycle count; 99999 / -99999 are "no reading" markers | documented in the frame notes (ISSUE_B2_INPUTS_PLAIN.md); values above 100 (12% of Mac days) are real readings of new batteries or rounding: **inferred** |
| hygiene_checks_daily_summary -> hygiene | one disk health check of one PC on one day, reduced to one PC-day | once a day | Tanium (disk health / SMART checks); Windows and VM only | largest error count, largest SMART error count, largest bad-block share, and number of non-compliant checks | documented (frame notes); bad-block unit % : **inferred** (0 to 1.35) |
| wireless_network_daily_detail -> wifi | one Wi-Fi network record of one PC on one day | once a day, only PCs using Wi-Fi (about 2-3% of eligible PCs) | Tanium | records, networks seen, strongest / weakest / average signal | counts: documented. **Signal: whole numbers 1 to 5, probably a bars rating, not dBm; inferred from the value range** |
| network_adapter_daily_detail -> netadapter (d3_netadapter) | one network adapter of one PC on one day; one PC-day in d3_netadapter | once a day | Tanium | count of adapters, split by maker | documented in the pull manifest; maker split is a count of rows |
| dhcp_interface_daily_detail -> dhcp | one network interface of one PC on one day | once a day | Tanium; Windows and VM only | number of interfaces with a DHCP record, how many Wi-Fi, how many wired | documented (frame notes) |
| top_process_metric_daily_detail -> topproc | one busy process of one PC on one day (about 5 per PC-day) | once a day | Tanium | the day's busiest processes; the metric is CPU kernel time in % of the CPU according to the project notes; values are clipped at the training 99.9th percentile as in the model (raw values up to 1e227 exist) | metric meaning: documented in ISSUE_B2_INPUTS_PLAIN.md, raw unit **not confirmed**; the raw data contains impossible values |
| application_performance_daily_summary -> appperf (d3_app_perf) | one program on one PC on one day; one PC-day in d3_app_perf | once a day | Tanium | highest and mean value over the PC's programs for crash count, CPU and memory | CPU 0-100 (%): **inferred** from the range; **memory unit not documented** (whole numbers 0-326) |
| device_driver_errors_daily_detail -> drverr | one driver record of one PC on one day | once a day | Tanium (Device Manager); Windows and VM only | number of records, records with an error code above 0, and counts of the codes 10, 14, 22, 24, 28, 43 and other | documented (frame notes); the meaning of each code is general Windows knowledge |
| gpu_utilization_daily_detail -> gpu (d3_gpu_disk) | one graphics card on one PC for one reporting period | once a day (several periods possible) | Tanium; Windows and VM only | average / minimum / peak utilisation per card, reduced to highest and mean over cards | % : **inferred**, but values reach 8,816 so some are impossible |
| device_performance_category_daily_detail -> perf_category (d3_perf_category) | one PC on one day: a 0-100 score, a status code and a weight for each of 11 categories | once a day | computed by Orion | `*_score` (0-100, 19 distinct values, so steps), `*_status` (0 to 3), `*_weight` (always 10 for CPU) | table and column names: documented. Meaning of the status code and the weight: **inferred / not documented**. **Windows and VM rows stop after W18 (early May); in W22-W37 only Macs have category scores** |
| device_daily_detail (numeric columns) -> device_extra | one PC on one day (snapshot) | once a day | Tanium | primary disk size and free space (GB), usable RAM (GB), days since last reboot / last online | sizes in GB: documented in the column names; snapshot: **inferred** |
""".strip()

P1_KINDS = """
| Reading | Kind of value | Unit |
|---|---|---|
| Orion performance score (perf_score) | score computed by Orion, one per PC-day | 0-100, higher is better |
| CPU use, CPU kernel time, memory use | daily average | % |
| Disk used, free disk space, uptime | snapshot at the time of the daily collection | %, GB, days |
| Orion events (daily summary), slow-network events etc. | daily count of matches, max per category (bands read as midpoints) | count per day |
| Events (d3_events), Windows log entries, driver errors, crash-log counts | daily total (count of rows) | count per day |
| Application crashes (telemetry) | daily total over all programs | count per day |
| Battery health, bad blocks | snapshot, worst value over the day's batteries / checks | % |
| Battery cycles | snapshot, highest over the day's batteries | cycles |
| Wi-Fi signal | snapshot values of the day's records: strongest, weakest, mean | level 1-5 (inferred) |
| Top-process readings | the day's busiest processes | % of CPU (kernel time), clipped |
| Application CPU / memory | highest and mean over programs | % ; memory unit not documented |
| GPU load | per card, highest and mean over cards | % (inferred; contains impossible values) |
| Orion category scores | score computed by Orion, one per PC-day and category | 0-100 |
""".strip()

CONFIRM = """
1. **Orion performance score and the category scores are computed by Orion** (not read from a Windows or Tanium sensor), and 100 is best. Inferred from integer values in 0-100 and from the names.
2. **Collection frequency: one collection per PC per day** at about 11:00-12:30 UTC. Inferred from 1.01 rows per PC-day and the `tanium_collected_ts` times.
3. **CPU use, CPU kernel time and memory use are averages over the day**, and over what window (24 h?) is not stated. Only the memory-pressure columns state a 24 h look-back.
4. **Disk used, free disk space, uptime and the device-table sizes are snapshots at collection time** (not daily averages or minimums). Inferred from a single text value per row.
5. **Mac disk used**: the first volume of the Mac disk text is taken (median 4% used). Probably wrong; the free-space share from the device table (Mac median 64% free) is the usable one.
6. **Orion events**: what one "match" is; values come as 0, 2.5, 5, ... because text bands like "less than 5" are read as 2.5.
7. **d3_events and d3_system_events**: the aggregation (count of rows per category / level / event number per PC-day) is inferred from column names, the pull manifest and one row per PC-day; the SQL itself is not in the project. The plain meaning of each Windows event number other than the 20 most common is general knowledge only.
8. **Wi-Fi signal** is a level from 1 to 5 (inferred), not dBm.
9. **Application memory** (`app_mem_*`): unit not documented (whole numbers 0 to 326).
10. **Top-process metric** is CPU kernel time in % of the CPU (project notes only); raw values contain impossible numbers (up to 1e227) and are clipped at the model's training 99.9th percentile.
11. **GPU load** is a percentage (inferred), with impossible values (peak up to 8,816).
12. **Battery health** is a share of design capacity; values up to 114% occur and are kept as readings (the project only drops values above 120).
13. **Orion category status (0-3) and weight**: meaning not documented.
14. **Orion category scores exist only for Macs in W22-W37**; Windows and VM rows stop after W18. Please confirm that the Windows feed was switched off (not a loss in our pull).
15. **Hygiene (disk health) bad-block percentage** unit and the meaning of "disk errors = 2" as the normal value (almost every Windows PC shows 2).
""".strip()

doc = f"""# ORION_BASELINE_V1: what each Orion reading is, how it is captured, and what is normal

Written for: someone seeing Orion for the first time. Read only: no model, no data change, new files only. Company data only; this file holds no PC name, serial, user name or ticket text (reading names, hardware class and OS names only).

## Scope and choices (read first)

- **Population:** all PCs as one (Windows, Mac, VM), PC type as a breakdown. {sample_line}; the sample is the first 50,000 of the registry in hash order. Fleet coverage (part 4) uses all PCs.
- **Period:** development weeks W22-W37, readings Mon 25 May to Sun 13 Sep 2026 (day-to-day change needs two consecutive days). Pre-ticket weeks use days from 23 May. Tickets opened up to Fri 18 Sep were used to find the cases (the W38 ticket file was opened for its 14-18 Sep rows only). Nothing later was read. Week files above W37 were never opened.
- **A PC-day** is one PC on one day that has a row in the table. **Fill** = share of those rows with a usable value (no marker, no -99999). Percentiles are over PC-days with a value.
- **Counts** (events, crashes, errors): "with one or more" is the share of PC-days with a value of 1 or more; "median on those days" is the median of the days with at least one.
- **Day-to-day variation** = median absolute change of the same PC between two consecutive days.
- **Healthy vs before a ticket** (part 3): a PC-week is a PC and a Saturday S of W22-W37; its value is the mean of the 7 days S-7 to S-1 (3 days needed). A **case** is an eligible PC-week (7+ reading days in the 43 days before S) with a ticket that fits the issue, opened in [S, S+7), with the live rules (`issue_rules_allpc.py`). **Healthy** = eligible PC-weeks of the sampled PCs with no ticket of any of the 15 device issues in [S, S+7). Healthy medians are weighted to the same Saturdays and the same PC-type mix as the cases. "Most related" = the one-input AUC inside each PC type (cases against healthy of the same type), the 10 strongest, skipping a reading whose rank correlation with an already chosen one is above 0.9. This is descriptive: the readings are chosen on the same weeks they are shown on, so differences are larger than they would be on new weeks.
- **Disk limit:** you changed the stop limit from 22 GB to 12 GB free during the run (free disk moved between 20 and 25 GB because of other processes); it never fell under 12 GB. Free disk was checked before every table.
- **Left out of the main table** (in `reading_stats.csv` and `part2_baseline_by_type.csv`): the 19 adapter-maker counts, the fleet's no. 1-10 top-process columns, event records with no category, the 12 performance-event matches (copies of the events), Orion category status and weight columns, and counts of "number of rows" type. Installed-software flags, driver/app change counts, hardware-model one-hots and ticket history are inputs of the model but not daily readings.
- **Known limits of the data:** the Mac disk-used reading is wrong (part 1). Windows event log, DHCP, GPU, hygiene and driver errors have no Mac rows. Orion category scores exist only for Macs in the period. Top-process values are clipped at the model's training 99.9th percentile.

## MAIN TABLE: every reading, by area

"Normal value" = fleet median of PC-days; "normal range" = 25th to 75th percentile; "unusual when" = the 95th percentile (or the 5th for readings where low is bad); the last column is the median over PC-weeks of the 7-day average before a ticket of the issue the reading is most related to, against healthy PC-weeks of the same Saturdays and PC mix (the issue is in brackets; "no clear difference" marks readings whose best AUC is under 0.53, i.e. not really related to any issue). Rows marked Windows + VM only have no Mac readings, so "all PCs" there means Windows and VM.

{D['main']}

### The same table for Mac, only where the Mac normal value differs by more than 20% from all PCs

(When the all-PC median is 0, any non-zero Mac median counts as different; for counts with a zero median the share of PC-days with one or more is compared.)

{D['mac']}

### The same table for VM, only where the VM normal value differs by more than 20% from all PCs

{D['vm']}

## Part 1. How each reading is captured

Orion is a BigQuery dataset of 28 views; every readings view has `computer_name`, `load_date` and the collection time `tanium_collected_ts` (so the data comes from Tanium) plus `dataproc_processed_ts` (when the daily job processed it). There is **no data dictionary of Orion in the project**; the descriptions below come from `docs/build_log/DATA_EXPLAINED.md`, `docs/build_log/mac_bigquery_check.md`, `docs/build_log/ISSUE_B2_INPUTS_PLAIN.md`, the pull manifests (`data/incoming/PULL_MANIFEST_D3_orion.csv`), the build code (`src/ew/data/build_store.py`, `configs/data.yaml`) and the values themselves. "Documented" = stated in those project files; **inferred** = my reading of the data, with the evidence named.

{P1_TABLES}

### Kind of value and unit

{P1_KINDS}

## Part 2. What is normal: the baseline per PC-day

Numbers for ALL PCs are below; the same figures per PC type (Windows, Mac, VM) for every reading, with fill, minimum / maximum, 1st to 99th percentiles, zero share, share of PC-days with one or more, median on those days, day-to-day change and range checks, are in `reports/orion_baseline_v1/part2_baseline_by_type.csv`. Coverage of each table against the telemetry PC-days is in `table_coverage.csv`.

### 2a. Levels and scores

{D['p2l']}

### 2b. Counts per day

{D['p2c']}

## Part 3. Healthy PCs against the week before a ticket

Case counts (PC-weeks) per issue are in the first line of each block. In plain words the ratio reads, for example, "free disk 11% before a Disk ticket vs 58% on healthy PCs". Many of the strongest readings for the non-disk issues (event 1010 "device driver loaded", Wi-Fi interface count, installed RAM) describe the kind of PC (laptop on Wi-Fi, docks, larger memory), not a fault: use them as "who files tickets", not as warning signs. Every reading's strength for every issue is in `part3_all_readings_by_issue.csv`.

{chr(10).join(D['p3'][i] + chr(10) for i in D['p3'])}

## Part 4. Fleet-level baselines in one table

Each cell: mean over the 16 weeks W22-W37 of the share of PCs that reported in that week (lowest-highest week). Denominator = PCs with a value that week in the table of the reading (battery health: PCs with a battery value, 36% of Windows PCs; unexpected restart, driver errors: Windows and VM only). Definitions: free disk is the device-table share (free / total); "under 5%" uses the PC's median of the week; memory above 90% on more than half of the days; unexpected restart = at least one Windows event 41; application crash = at least one crash on any day; driver error = at least one driver with an error code; battery health = median of the week under 80%; uptime = last day of the week above 14 days; Orion scores = median of the week under 50 (category scores only exist for Macs).

{D['p4']}

## Part 5. Orion scores (0-100)

Orion provides one overall score (`performance_overall_score`, in telemetry as `perf_score`) and an 11-category set (`cat_*_score`, each with a status code 0-3 and a weight). The overall score seems to measure the PC's general health for the day; the median PC scores 90 and 75% of PC-days are 83 or higher. Category scores seem to measure how well the PC did in one area (boot, CPU, application crashes, disk capacity, disk latency, logon, memory, network outage, Wi-Fi signal, system crash, process network latency); they move in steps (19 distinct values), and several are constant. They exist only for Macs in W22-W37 (Windows and VM rows stop after W18 in this pull). The overall score is under 50 for only 0.1% of PC-weeks (part 4); the Mac application-crash score is under 50 for 18.5% of Macs in a week.

{D['p5']}

Where scores are constant: boot, disk latency, logon, memory and system-crash scores are 100 on every Mac day; the disk-capacity score is 100 on 90%+ of days. The CPU, network-outage, Wi-Fi-signal and process-network-latency scores are low for most Macs (median 33, 50, 14 and 5), so a low category score is normal on a Mac and says little by itself.

## Readings whose capture method is only inferred (for the owner to confirm)

{CONFIRM}

## Files

`reports/orion_baseline_v1/`: `main_table.csv`, `main_table_mac.csv`, `main_table_vm.csv`, `reading_stats.csv` and `part2_baseline_by_type.csv` (every reading x PC type), `table_coverage.csv`, `fleet_weekly.csv`, `part3_case_counts.csv`, `part3_top10_by_issue.csv`, `part3_all_readings_by_issue.csv`, `part4_fleet_table.csv`, `part4_coverage_weekly.csv`, `part5_scores.csv`, `sample_sizes.csv`. Scripts: `docs/build_log/ORION_BASELINE_V1_scripts/` (a_cases, b_baseline, c_before_ticket, d_coverage, e_render, f_doc, catalog). Scratch tables with PC keys stayed in the session scratch folder and are deleted at the end.
"""
(ROOT / "docs" / "build_log" / "ORION_BASELINE_V1.md").write_text(doc)
print(len(doc), "characters")
