# VPN session: pull plan and code (28 Oct 2026)

Written for the project team. **Nothing was pulled and nothing connected to any source in this step**: no network call was made (the dry run replaces `socket.connect` and counts attempts: 0), `.secrets/` was not opened or listed, no git command was run, `data/store` and `data/raw` were not touched. New files only: `configs/vpn_pull.yaml`, `src/ew/vpn/` (12 files, about 2,300 lines), `tests/unit/test_vpn_pull.py` (20 tests, all pass), this file. Step 8 (housekeeping) had already run: HOUSEKEEPING_28OCT.md (free disk 28.4 GB, guard 15.5 GB). No company names, PC names, serials, user names, ticket numbers or ticket text are in this file; the API address and the BigQuery project and dataset are shown as placeholders.

## 0. The short version

1. **One command on the VPN** (section 7): `PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn run-all 2>&1 | tee -a logs/vpn1/session_$(date +%Y%m%d).log`. It runs A (tickets), B (source checks), C (Orion back-fill) and D (driver and application history) in this order; each job skips what is already done, keeps its own folder, state file, manifest and log, and a failing job does not stop the next. C and D run only if B3 says the source holds the weeks and only if the size estimate plus 25 GB fits the free disk.
2. **Expected run time: 1.9 to 4.8 hours at today's disk** (28.4 GB free: A 1.3-2.0 h, B 16 min-1.9 h, C 24-56 min; D does not run, it would need 25.3 GB free after A and C and will have 25.2 GB), **4.5 to 9.1 hours if D also runs** (needs about 44 GB free for the 15 weekly snapshot dates, 26.5 GB for one date; two scans of 0.5 and 1.8 TB). BigQuery scan: C 62 GB ($0.39), D 2.3 TB ($14.4), B at most 400 GB ($2.50); session cap 3,500 GB.
3. **Disk is the binding constraint.** A needs 0.64 GB, C 2.5 GB (battery 0.6, SMART 1.15, performance summary 0.7), D 0.34 GB for presence and changes plus 1.2 GB per snapshot date. With 28.4 GB free and the 25 GB spare you asked for, C pulls everything (2.5 GB), D is skipped by 0.1 GB. Freeing 2-3 GB lets D run with presence, changes and one or two snapshot dates; the code picks as many snapshot dates as fit.
4. **Rebuild** (section 8, written, not run): `PYTHONPATH=src .venv/bin/python -m ew.vpn rebuild-tickets` then `... rebuild-orion`. The current stores stay unchanged; the new ticket store version goes to `data/store/tickets_refresh_vpn1/`, the new Orion tables to `data/features/`, the Issue B tables on the new tickets to `docs/build_log/ISSUE_B_*_refresh.md/.csv`.

## 1. The existing pull code (found, read, not run)

All of it is in `_archive/scripts/pull/` (and `_archive/scripts/pull_snow_weeks.py`, `pull_option_a.py`). It imports the archived package `orion_ew` and writes to the old folders (`data/incoming/`, `runs/<date>_pull/`), so it cannot be imported by the current project; its logic was copied into `src/ew/vpn/` with the changes listed in section 2. Run folders with the logs and states of every pull: `_archive/runs/2026-10-22_pull`, `2026-10-23_pull`, `2026-10-24_pull`, `2026-10-24_D3`, `2026-10-25_D4`; the pulled files were filed into `data/raw/snow/incidents/<ISO week>/` and `data/raw/orion/<table>/<ISO week>/<pull>.jsonl.gz`; pull-level files and state files are in `data/raw/snow/_pulls/` (the per-week offset states of `pull_snow_weeks.py`) and `data/raw/orion/_pulls/<date>/` (PC lists, `PULL_MANIFEST.csv`, one folder per pull: fleet_uniform, oct_extend, backfill_extra, option_a, option_a_topup, new_pcs, text_pcs, fleet_agg, fresh_controls, sep_controls); `data/incoming/PULL_MANIFEST_D3.csv`, `_D3_orion.csv`, `_D4.csv`, `_history2.csv` are the manifests of the 24-25 Oct pulls.

**Common to every ServiceNow pull** (`snow_pull.py` of 22 Oct, imported by the others)

| item | what the code does |
|---|---|
| entry points | `scripts/pull/snow_pull.py [--plan]` (22 Oct: gap days, W42, W43 partial, refresh of W40-W41); `scripts/pull/snow_history_2.py` (24 Oct, D3: re-pull of 23 Oct and 1 Feb-31 May by week, `--reverse` for a second process); `scripts/pull/step2_tickets.py` (24 Oct, 11d2: count check of 1 Jun-21 Oct against the API, re-pull of W41-W43 into `snow_refresh_2026-10-24`, 22-24 Oct into `snow_incidents_week_2026-W43_ext`); `scripts/pull/d4_tickets.py api|held|compare|repull` (25 Oct, D4: API count per day against the files, re-pull of the days that differ into `D4_tickets`, manifest `PULL_MANIFEST_D4.csv`); `scripts/pull_snow_weeks.py <ISO weeks>` (earlier, W38-W41: one worker per week, offset state in `snow_pull_state_<week>.json`) |
| what it queries | the ServiceNow incident list API: one GET per page of 250 incidents with `filter`, `date_filter`, `offset`, `limit`; the answer's `incidents` list and `next[0].totalRowCount` |
| filter | `sys_created_on>=<day> 00:00:00^sys_created_on<<next day> 00:00:00^ORDERBYsys_created_on^ORDERBYnumber` (half-open day on sys_created_on; opened_at differs on 0.04% of tickets); `date_filter` 'Last 365 days' (the 'Last 60 days' of the first pulls silently cut days older than about 60 days off) |
| columns | every field of the incident record the API returns (no field list is sent); the ticket store has 117 raw and derived columns |
| splitting | one day at a time (a week or a gap-day file is the join of its days); 6 workers on 22 Oct, 7 on 24 Oct |
| retries | per page up to 12 tries with a wait of min(90, 3 x 2^attempt) seconds (a dropped VPN or DNS connection waits and loses nothing); `pull_snow_weeks.py`: 5 tries without a wait |
| resume | each day is staged in `staging_snow/<day>.jsonl` with `<day>.state.json` (offset, bytes, API total, done) written after every page; a page written but not checkpointed is cut back; a finished file is skipped; a day that fails is reported and the others go on |
| checks | the rows of a day are compared with the API total; the day files are joined, gzipped and the gunzip sha256 is compared with the sha256 of the plain stream before the plain copy is removed (Prompt-3 procedure); duplicate numbers are dropped |
| authentication | the request headers are loaded at every request from the environment variable named in `servicenow.yaml` (`HEADERS_ENV`, a JSON text), else from the git-ignored secret file named there (`HEADERS_SECRET_FILE`); never logged; TLS verification off as in the settings file |
| where it writes | `data/incoming/<name>/` (then filed by `move_raw_to_store.py --incoming` into `data/raw/snow/incidents/<week>/`); manifest `PULL_MANIFEST*.csv` with source, table, pull, week, file, rows, PCs, first and last day, size, both sha256, pulled_at and notes |

**Common to every BigQuery pull** (`bq.py`, `common.py` of 22 Oct)

| item | what the code does |
|---|---|
| authentication | `bigquery.Client(project=<QUERY_PROJECT of configs/bigquery.yaml>)`: the Google application default credentials; the dataset is `SOURCE_DATASET` of the same file |
| safeguards | every query is dry-run first and logged (bytes, list-price cost at $6.25 per TB); a query over 200 GB or taking the prompt past its total (1,000 GB; 4,500 GB for the later prompts) stops with 'NEEDS APPROVAL' unless approved by name in `approvals.json`; `maximum_bytes_billed` = dry run + 10%; the job id is saved so a crashed run re-attaches to the finished job for free |
| reading | the result rows through the Storage Read API (Arrow batches) with a REST fallback; rows routed to gzip files by ISO week of `load_date`; sha256 of the plain stream checked against the gunzipped file; `<table>.done` marker and manifest rows per file |
| important | the views are unpartitioned: a query scans the full column history whatever the dates, so one query per table over the whole range is the cheapest (the scan is the same for 1 day or 87) |
| disk guard | `check_disk()` stops before free disk falls under 15 GB; the fleet pull sized its big tables to the free disk (hash subset) |

| pull | entry point | what it queries | columns and filters | range, splitting | where |
|---|---|---|---|---|---|
| **fleet_uniform** (23 Oct) | `fleet_uniform.py count|plan|run` | `count`: PCs of `device_daily_detail` + `device_performance_daily_summary` by device type; `run`: one query per table (4 core + 9 extras: battery, hygiene checks, driver errors, DHCP, top process, network adapter, application performance, event details) | `SELECT <columns of PA.TABLES[t]> FROM <table> WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL [AND MOD(ABS(FARM_FINGERPRINT(host)), 1000) < k]`; the two big tables (application performance, event details) a hash subset k/1000 sized to the disk; host = `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])` | 2026-07-27 .. 2026-10-21, one query per table, rows split into ISO-week files | `data/incoming/fleet_uniform/orion_week_<wk>/<table>.jsonl.gz` -> `data/raw/orion/<table>/<wk>/fleet_uniform.jsonl.gz`; state, log and query log in `runs/2026-10-23_pull/` |
| **oct_extend**, new_pcs, text_pcs (22 Oct) | `orion_pull.py plan|run [--tables]` | one query per table for three PC groups at once: A store PCs 8-21 Oct, B new PCs (30 days before their first ticket), C text-named PCs (their windows); host lists and day runs passed as array parameters | same tables, columns, `LOG_FILTER` (Critical/Error/Warning on System, Application, Storage, Kernel channels) and host expression as `pull_option_a.py`; the system-event message text included | by ISO week | `data/incoming/oct_extend|new_pcs|text_pcs/orion_week_<wk>/` |
| **backfill_extra** (22 Oct) | `backfill_extra.py plan|run [--tables]` | 11 extra tables for the example PCs that had none, plus `last_logged_in_user` of the device table | only the columns the input-group builders read, plus `computer_name`, `load_date`; `missing_runs.csv` (host, from_day, to_day) joined as arrays; cheapest scan first; cap 4,500 GB / $30 | the missing day runs, by ISO week | `data/incoming/backfill_extra/orion_week_<wk>/` |
| option_a, option_a_topup (22-24 Oct) | `pull_option_a.py [--approved]` | every Orion table for the monitored devices 27 Jul-9 Oct; installed applications and drivers as first/last day seen per (device, name, version, week) | `TABLES` of the script (the column lists copied in section 2) | one query per table | `data/incoming/option_a/` |
| D3 (24 Oct) | `d3_run.py`, `d3_specs.py` | per-PC-day summaries (max/mean of numbers, a value or a count per category) of 15 table groups (`d3_*`) | domain lists from small queries; rows of PCs outside the registry dropped locally | ISO-week parts, newest first, partial parts kept if the budget would break | `data/incoming/d3_*` (now filed in `data/raw/orion`) |
| fleet_agg (23 Oct), fleet_names (24 Oct) | `fleet_agg.py`, `pull_fleet_names.py plan|run` | drivers, installed apps and system events aggregated to daily counts per PC; for drivers and apps one combined query: top-100 names, weekly presence, daily version changes, snapshots of (name, version) pairs on at least 100 PCs on 3 dates (1,989 GB, $12.43) | fleet PCs of fleet_uniform | 27 Jul-21 Oct | `data/incoming/fleet_agg/`, `fleet_names/` (3.04 GB, still in `data/incoming`) |

Earlier scan sizes (22-24 Oct dry runs, used by the dry run below): battery_daily_detail 10.1 GB, hygiene_checks_daily_summary 44.2 GB, device_performance_daily_summary 7.8 GB, device_drivers_daily_detail 535 GB, installed_application_daily_detail 1,768 GB. Timing: 29.5 M rows of the performance summary in 4.4 min, 29.5 M battery rows in 4.4 min, 78.7 M hygiene rows in 9.8 min (23 Oct, about 110-135 k rows/s); tickets 395 k rows in 46 min with 6 workers (22 Oct), 100 k rows in 7.5 min with 7 workers (24 Oct).

## 2. What was reused and every change (log)

No existing file was edited. The archived scripts were copied into `src/ew/vpn/` with these changes only (a parameter or an addition unless said otherwise):

| new file | copied from | change and reason |
|---|---|---|
| `core.py` | `common.py` (Job state, manifest, GzWriter, sha256, disk guard) and `orion_ew.common.config` (`snow_headers`) | (1) every job has its own folder, state file, manifest and log (`Job`), so one failing job never touches another; (2) the disk floor (15.5 GB, the project's) and the spare (25 GB) come from `configs/vpn_pull.yaml`; (3) the ServiceNow and BigQuery settings are read from `configs/servicenow.yaml` / `bigquery.yaml` or their copies in `_archive/configs_old/` (the files of the 22-25 Oct pulls), not typed; (4) `GzWriter` keeps the rows and the hashes but no longer the PC and day sets (PC counts are computed at the rebuild: the 87 M PC-day sets of a day split would not fit in memory); (5) the credential loader is the same mechanism, called only when a request is made |
| `snow.py` | `snow_pull.py` (`day_filter`, `request`, `fetch_day`, `assemble`) | (1) start day and output tag are arguments, and `--topup` is the same job with `tickets.topup_start/topup_tag` (so the 8 Nov top-up is one command); (2) the last day is pulled up to the moment the job starts and marked partial (the earlier pulls left the pull day out), a partial day file is moved to `_superseded/` and pulled again by a later run; (3) one file per day, `<day>.jsonl.gz`, one manifest row per day with rows, API total, min and max opened_at, max sys_updated_on, partial flag and cutoff, first and last pull time, size, both hashes; (4) the request function is injectable (tests) and `requests` is imported when called; (5) `STAGE` is the job's own `_staging/` |
| `bq.py` | `bq.py` (`dry`, `guard`, `start`, `finish`, `arrow_batches`) | (1) the budget is one file for the whole session (`logs/vpn1/bq_budget.json`) with the caps of the config; (2) a large query is approved by name in the config (`approved_large`: the drivers and applications scans) instead of an `approvals.json` written by hand; (3) the client is created at the first query; (4) `small()` runs a counts-only query with its own cap |
| `backfill.py` C | `fleet_uniform.sql_for(t, k=all)` and `Router` | the same SQL text with the dates as parameters (`@from_day`, `@to_day`), the columns of the local fleet_uniform copy, rows split by DAY instead of ISO week, files finished together at the end of the stream |
| `backfill.py` D | `pull_fleet_names.combined_sql` | the query is unchanged except that the range, the weeks that define the top-100 names, the snapshot dates, the top-N and the 100-PC threshold are arguments (they were constants); output split into four files per table instead of one parquet per kind |
| `checks.py`, `estimates.py`, `plan.py`, `__main__.py`, `rebuild_*.py`, `refresh_compare.py` | new (the source checks, the dry run and the rebuild did not exist); the rebuild calls `ew.data.build_tickets.build_ticket_store` and `ew.data.addon_tables.build_week` unchanged |

Settings and assumptions the code makes (all in `configs/vpn_pull.yaml`): ticket start day 2026-08-22, top-up start 2026-10-12 (Monday of W42); back-fill range **2026-04-11 .. 2026-07-26** (one day more than your 25 Jul: the whole-fleet local copies start on 27 Jul, 25 and 26 Jul exist only for subsets, so ending on 25 Jul would leave 26 Jul without whole-fleet data; change `to_day` if you want exactly 25 Jul); 'disk SMART' = `hygiene_checks_daily_summary` (its JSON text carries the SMART error counts; it is the table of the `health_smart` group); 'battery health' = `battery_daily_detail`; the cut-off of the partial ticket day is the local clock of the machine at the start (the API's time zone is not documented in the code: the first run's manifest shows `max_opened_at` of the partial day next to the cutoff, check the two agree).

## 3. Job A: tickets

`python -m ew.vpn tickets` (or the first job of `run-all`). Every ticket with `sys_created_on` from 2026-08-22 00:00 up to the start of the job, one request series per day, 6 workers, output `data/raw/snow/refresh_vpn1/<day>.jsonl.gz`, `MANIFEST_tickets.csv` (one row per day), `_state_tickets.json`, staging in `_staging/` (removed per day when the day is assembled). Covers the stale weeks W35-W39, refreshes W40-W42 and adds W43 and later. Resume: re-running does only the days without a finished file, and re-pulls a partial day. **Top-up (about 8 Nov): `python -m ew.vpn tickets --topup`** = the same job with start 2026-10-12 and folder `data/raw/snow/refresh_vpn2_topup/` (the tickets of W42-W43 and later whose resolution came after the first pull). Merging is done by the rebuild: the newest `sys_updated_on` of a ticket number wins.

## 4. Job B: source checks (counts only)

`python -m ew.vpn checks`. Output `data/raw/orion/_checks_vpn1/` (`columns.csv`, `b1_perf_category_by_day_os.csv`, `b2_candidate_columns.csv`, `b2_delay_by_day.csv`, `b3_tables.csv`, `b3_weekly_by_table.csv`, `b4_candidate_columns.csv`, `b4_user_columns.csv`, `B_decisions.json`, `MANIFEST_checks.csv`); a check whose CSV exists is skipped; each check is its own try block; every query is dry-run first and counted against the 400 GB cap of B.

| check | what it does |
|---|---|
| B1 | PCs with a row per day in `device_performance_category_daily_detail`, split by operating system (Windows / Mac / other, from `device_daily_detail` of the same day), 2026-04-01 .. 2026-10-25, next to the fleet table's own PCs per day: settles whether the May-Sep Windows gap is at the source |
| B2 | the column names of `device_performance_daily_summary` and `device_daily_detail` are searched for a load or ingestion time (`load|ingest|insert|etl|created|updated|modified|process|receiv|arriv|batch|_ts|timestamp`); for each candidate, over the 14 last full days, per day: rows, median and 95th percentile of the hours between the end of the reading day (UTC midnight after it) and that time, and the share loaded on the day itself. If there is no such column the CSV says 'none found' and lists what was searched |
| B3 | every table with `computer_name` and `load_date` (found in INFORMATION_SCHEMA; the fleet table first, cheapest scan first): rows, distinct PCs, first and last day per ISO week over the whole history (so the first date available and every week from 2026-04-01 are in one table), and the PCs as a share of the fleet table's PCs of the week (whole fleet or only some PCs) |
| B4 | user-like columns (`user|assigned|owner|primary|logged|upn|email|login|account`) of the tables with a computer name, at most 8: PCs, distinct values, PCs with 2 or more values and the changes per PC per 30 days over the last 90 days. Counts only; no mapping is pulled. **Limit:** only the BigQuery dataset is searched; a CMDB assigned-to or primary-user field in ServiceNow cannot be checked with the code of the earlier pulls (the incident list API) and is not covered: tell me the endpoint if it exists |
| decisions | from B3: a table may be pulled by C or D if, in at least 90% of the weeks 2026-04-13 .. 2026-07-20, it has rows with PCs of at least 80% of the fleet table's PCs of that week (`B_decisions.json`) |

## 5. Job C: Orion back-fill (battery health, disk SMART, device performance daily summary)

`python -m ew.vpn backfill-c`. Only the tables B3 clears. Size estimated from the local fleet_uniform copy (rows per day x 107 days x compressed bytes per row); if the estimate + 25 GB is more than the free disk, only battery health and SMART are pulled (in that order, while they fit) and the log and status say so. One query per table (`SELECT <local columns> FROM <table> WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL`), rows split by day into `data/raw/orion/backfill_vpn1/<table>/<day>.jsonl.gz`, `MANIFEST_backfill_C.csv` (one row per day file: rows, size, both hashes, scan share), `_state_backfill_C.json` (table done, days without rows). Resume: a finished table is skipped; a crash mid-stream leaves only `.partial` files (removed on the next run) and the finished query result is re-read for free.

## 6. Job D: driver and application history

`python -m ew.vpn backfill-d`. The combined query of `pull_fleet_names.py` for `device_drivers_daily_detail` and `installed_application_daily_detail`, 2026-04-11 .. 2026-07-26: the top-100 names (by PCs in W15-W30), **weekly presence** per PC (which of the top-100 names were there that week), **daily version changes** per PC, and **snapshots** of the (name, version) pairs installed on at least 100 PCs on the snapshot Mondays. Whole fleet. A full snapshot of every PC and every name is not weekly-affordable: one date is 49 M application rows and 10 M driver rows (1.19 GB gz for both tables); the code takes as many of the 15 Mondays W16-W30 as the disk allows (priority: 25 May = start of training, 20 Jul, 22 Jun, 13 Apr, ...), none if only presence and changes fit, and skips D if even those (0.34 GB + 25 GB spare) do not. Output `data/raw/orion/backfill_vpn1/<table>/{top_names,presence,changes,snapshots}.jsonl.gz`, `MANIFEST_backfill_D.csv`.

## 7. The single command, the run time, what the log shows

```
cd <project>
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn run-all 2>&1 | tee -a logs/vpn1/session_$(date +%Y%m%d).log
```

Before it: connect the VPN; have the ServiceNow header source in place ($ORION_SNOW_HEADERS, or the secret file named in `servicenow.yaml`) and Google application default credentials; `make` is not needed. Later: `... -m ew.vpn tickets --topup` (about 8 Nov) or `run-all --topup`. One job alone: `-m ew.vpn tickets|checks|backfill-c|backfill-d`; `-m ew.vpn status` prints the summary at any time; `-m ew.vpn dry-run` prints the plan again (no network).

**Expected total run time** (from the dry run, section 9): **1.9 to 4.8 h at today's disk** (D skipped); **4.5 to 9.1 h with D** (A 1.3-2.0 h, B 16 min-1.9 h, C 24-56 min, D 2.5-4.3 h with all 15 snapshot dates, about 1-2 h with one). The ranges come from the rows per second of the earlier pulls; B3 alone is about 45 queries.

**What the log shows at the end** (also written to `logs/vpn1/SUMMARY_<time>.txt`; per-job logs `logs/vpn1/<job>_<time>.log`; every dry run and billed query in `logs/vpn1/query_log.csv`; job states in `logs/vpn1/status.json`):

```
===== job A ===== ... job A took 97.3 min        (one line per day: 'YYYY-MM-DD: rows of API total', FAILED lines for days that failed)
===== job B ===== ... job B took 31.0 min        (one line per query with its dry run in GB; 'finished: done [...]; C may run for [...]; D may run for [...]')
===== job C ===== ... eligible [...]; estimate GB {...}; free ..; pull [...] (all tables fit | short of disk: priority tables only); skipped {...}
===== job D ===== ... eligible [...]; presence+changes x GB, one snapshot date y GB; free ..: n of 15 snapshot dates fit

VPN SESSION SUMMARY
job            state      files          rows       GB  detail
tickets        done          70     1,0xx,xxx     0.6x  failed days [...] (empty when none)
checks         done           n             n     0.00  done ['B1','B2','B3','B4']; failed none
backfill_C     done         321    1xx,xxx,xxx     2.xx  pulled [...]; skipped none; failed none
backfill_D     skipped        0             0     0.00  pulled []; skipped {'all': 'presence + changes (0.3 GB) do not fit in ...'}
BigQuery billed this session: n GB = $n (cap 3500 GB)
free disk n GB (floor 15.5 GB)
next: python -m ew.vpn rebuild-tickets / rebuild-orion
```

(The numbers in the block above are placeholders: it shows the format only.) Exit code 0 when no job failed (a skipped job is not a failure), 1 otherwise.

## 8. The rebuild scripts (written, NOT run) and the tests

**`python -m ew.vpn rebuild-tickets`** (about 40-90 min, 3 GB of disk): (1) `plan`: index the refresh files (number, opened_at, sys_updated_on) and the store rows of those numbers; the merge rule (`rebuild_tickets.newest`): for each ticket number the row with the newest `sys_updated_on` across the current store and the refresh folders wins, a tie goes to the later source (the refresh over the store, the top-up over the first refresh), a missing `sys_updated_on` is the oldest; (2) the ISO weeks that hold a refreshed ticket (the week of the winning row's opened day, or the week the ticket is in today) are rebuilt with `ew.data.build_tickets.build_ticket_store` (same labels and the four link rules, `pc_key_v5`, `ticket_links.parquet`); every other week file and its labels are copied unchanged; (3) the new version is written to `data/store/tickets_refresh_vpn1/` and refuses to write over an existing folder; the current store `data/store/tickets/` is only read; (4) population P is rebuilt on the new version (`ew.issue_b.population.build` with the ticket store pointed at it) into `results/issue_b_refresh/population/` (not `results/issue_b`); (5) `docs/build_log/TICKET_REFRESH_COMPARE.md/.csv`: tickets per ISO week and per Saturday window W30-W43 (old, new, difference), tickets gained and lost, `resolved_at` newly filled / changed / cleared, `closed_at` the same, state changes, and the 8-issue tickets and hours per block; (6) `ticket_hours`, `report_tables` and `time_bands` are run in-process on the new version (store, population and output folder pointed at it) and copied to `docs/build_log/ISSUE_B_TICKET_HOURS_refresh.md/.csv`, `ISSUE_B_REPORT_TABLES_refresh.*`, `ISSUE_B_TIME_BANDS_refresh.*`; each is its own try block (an assertion about validation rows built on the old tickets is reported, not fatal: the saved validation rows and predictions are not rebuilt). The current stores stay as they are until you approve a switch; the switch is renaming `tickets_refresh_vpn1` (not done by the code).

**`python -m ew.vpn rebuild-orion`**: joins the day files by ISO week into `data/features/backfill_vpn1_raw/` (valid gzip, concatenated members); builds `battery_daily` and `hygiene_daily` for W15-W30 with `ew.data.addon_tables.build_week` (settings pointed at the pull `backfill_vpn1`, first week W15, cut-off 2026-07-26: same columns and definitions as the 27 Jul onward add-on tables) into `data/features/addon_tables/backfill_vpn1__*`; the device performance daily summary per PC and day into `data/features/backfill_vpn1_tables/device_performance_daily/`; driver and application history with host names replaced by salted keys; then `docs/build_log/ORION_BACKFILL_COVERAGE.md/.csv`: weekly PCs per table against the fleet (telemetry store) and, for each training Saturday W22-W31, the share of eligible PCs with data among the PCs that get a ticket of the 8 issues in the next 14 days and among healthy PCs matched on the number of days with readings in the 43-day window (50 per case, seed 7; a gap above 2 points = not neutral, the rule of the add-on groups), so we know whether the tables can be inputs.

**Tests** (`tests/unit/test_vpn_pull.py`, 20, all pass, no network, no real store): the merge rule (newest wins, tie to the later source, missing date oldest, one row per number, store columns first); `plan` and `week_rows` and `assemble` on a made-up store and refresh (a ticket whose opened day moved from W36 to W38, a new ticket, an older refresh copy that must not replace a newer store row); job A (partial last day with its cutoff, a stop after one page and the resume, manifest fields, a re-run asking nothing, a partial day pulled again with the first copy kept, a failing day not stopping the others, the top-up as the same job); B3 decisions; column pickers; C with a fake session (only eligible tables, only what fits the disk, rows split by day, manifest, skip on re-run, skipped without decisions); D (snapshot dates chosen from the disk, skip when presence does not fit, the four output files); the no-network guard; importing the modules loads neither `requests` nor the Google client; healthy matching and the neutrality gap; the weekly join of day files; the field-change counts. Also run: test_code_rules (no unused import), test_layout, test_import, test_config, test_privacy_scan, test_issue_b: all pass.

## 9. Dry run (no network): today's disk, pull date assumed 2026-10-30

Produced by `PYTHONPATH=src .venv/bin/python -m ew.vpn dry-run` (the SQL is printed with `<SOURCE_DATASET>` in place of the dataset). It prints, per job, the exact request or query for one day, the days, the expected rows and size from the local files of the same tables, the expected time from the earlier pull logs, and the disk check.

```
DRY RUN, no network. Pull date assumed 2026-10-30; free disk 28.3 GB; disk floor 15.5 GB; spare for C and D 25 GB

== A. TICKETS (ServiceNow incident list API, day by day on sys_created_on) ==
  request   GET <LIST_URL from configs/servicenow.yaml> with headers from the credential source named in it (not read in a dry run)
  one day   filter = sys_created_on>=2026-08-22 00:00:00^sys_created_on<2026-08-23 00:00:00^ORDERBYsys_created_on^ORDERBYnumber
            date_filter = Last 365 days; offset = 0, 250, 2 x 250, ...; limit = 250; retries per page = 12 (back-off min(90, 3 * 2**n) s); workers = 6
  last day  2026-10-30 is PARTIAL: filter ends at the moment the job starts (2026-10-30 09:00:00); the day is pulled again by the next run
  days      70 days, 2026-08-22 .. 2026-10-30 (pull date assumed 2026-10-30); output data/raw/snow/refresh_vpn1/<day>.jsonl.gz, MANIFEST_tickets.csv
  expected  about 1,022,228 rows (mean tickets per weekday of W35-W42 from the local store: M 16,018, T 17,594, W 17,026, T 17,617, F 16,168, S 10,167, S 8,442)
  size      about 0.64 GB compressed (622 bytes per ticket in the local W42 files)
  run time  1.3 h to 2.0 h (145-222 rows/s: 22 Oct pull 395k rows in 46 min with 6 workers; D3 W22 100k rows in 7.5 min with 7 workers)
  top-up    same command with --topup: start 2026-10-12, tag refresh_vpn2_topup (about 8 Nov)

== B. SOURCE CHECKS (BigQuery, counts only; the project and dataset are placeholders here) ==
  dry run of every query first; a check whose dry run is over its share of the 400 GB cap for B is skipped and logged; each check writes data/raw/orion/_checks_vpn1/*.csv

  setup     SELECT table_name, column_name, data_type FROM `<SOURCE_DATASET>.INFORMATION_SCHEMA.COLUMNS`
            SELECT table_name, table_type FROM `<SOURCE_DATASET>.INFORMATION_SCHEMA.TABLES`  (as the first query; free)

  B1 one query (parameters from_day, to_day = 2026-04-01 .. 2026-10-25):

WITH cat AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d FROM `<SOURCE_DATASET>.device_performance_category_daily_detail`
             WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, ANY_VALUE(CASE WHEN LOWER(operating_system) LIKE 'windows%' THEN 'windows' WHEN LOWER(operating_system) LIKE '%mac%' OR LOWER(operating_system) LIKE 'darwin%' THEN 'mac' ELSE 'other' END) AS os FROM `<SOURCE_DATASET>.device_daily_detail`
          WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet_n AS (SELECT d, os, COUNT(*) AS fleet_pcs FROM fleet GROUP BY d, os),
cat_n AS (SELECT cat.d, COALESCE(fleet.os, 'not in the fleet table') AS os, COUNT(*) AS category_pcs FROM cat LEFT JOIN fleet USING (host, d) GROUP BY cat.d, os)
SELECT COALESCE(cat_n.d, fleet_n.d) AS day, COALESCE(cat_n.os, fleet_n.os) AS os, IFNULL(category_pcs, 0) AS category_pcs, IFNULL(fleet_pcs, 0) AS fleet_pcs
FROM cat_n FULL JOIN fleet_n ON cat_n.d = fleet_n.d AND cat_n.os = fleet_n.os ORDER BY day, os

  B2 one query per candidate load-time column of device_performance_daily_summary, device_daily_detail (candidates are found in INFORMATION_SCHEMA by the name pattern '(load|ingest|insert|etl|created|updated|modified|process|receiv|arriv|batch|_ts$|timestamp)'; the 14 last full days); template with <time column>:

SELECT d AS day, COUNT(*) AS n_rows, APPROX_QUANTILES(h, 100)[OFFSET(50)] AS median_hours, APPROX_QUANTILES(h, 100)[OFFSET(95)] AS p95_hours,
       MIN(h) AS min_hours, MAX(h) AS max_hours, AVG(IF(DATE(t) = d, 1, 0)) AS share_loaded_same_day
FROM (SELECT SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, <time column> AS t, TIMESTAMP_DIFF(<time column>, TIMESTAMP(DATE_ADD(SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)), INTERVAL 1 DAY)), SECOND) / 3600.0 AS h
      FROM `<SOURCE_DATASET>.device_performance_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND <time column> IS NOT NULL) WHERE d IS NOT NULL AND t IS NOT NULL GROUP BY d ORDER BY d

  B3 one query per table that has computer_name and load_date (about 40 tables, found in INFORMATION_SCHEMA; the fleet table first), cheapest scan first; template:

SELECT FORMAT_DATE('%G-W%V', d) AS wk, COUNT(*) AS n_rows, COUNT(DISTINCT host) AS n_pcs, MIN(d) AS first_day, MAX(d) AS last_day
FROM (SELECT SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host FROM `<SOURCE_DATASET>.<table>` WHERE computer_name IS NOT NULL) WHERE d IS NOT NULL GROUP BY wk ORDER BY wk

  B4 one query per user-like column (name pattern '(user|assigned|owner|primary|logged|upn|email|login|account)'; at most 8), the last 90 days; counts only; template:

WITH t AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, CAST(<user column> AS STRING) AS u FROM `<SOURCE_DATASET>.<table>`
           WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day AND <user column> IS NOT NULL AND TRIM(CAST(<user column> AS STRING)) != ''),
daily AS (SELECT host, d, ANY_VALUE(u) AS u FROM t WHERE d IS NOT NULL GROUP BY host, d),
per AS (SELECT host, COUNT(DISTINCT u) AS n_values, COUNT(*) AS n_days, SUM(IF(prev_u IS NOT NULL AND u != prev_u, 1, 0)) AS changes
        FROM (SELECT host, d, u, LAG(u) OVER (PARTITION BY host ORDER BY d) AS prev_u FROM daily) GROUP BY host)
SELECT COUNT(*) AS pcs, (SELECT COUNT(DISTINCT u) FROM daily) AS distinct_values, COUNTIF(n_values >= 2) AS pcs_with_2plus_values, AVG(n_values) AS mean_values_per_pc,
       SUM(changes) AS changes, SUM(n_days) AS pc_days, SAFE_DIVIDE(SUM(changes), SUM(n_days)) * 30 AS changes_per_pc_per_30_days FROM per

  expected  about 49-57 queries; scan: not known without a dry run (columns computer_name and load_date only; the cap is 400 GB, $ 2.50 at most)
  run time  16 min to 1.9 h (20-120 s per query)

== C. ORION BACK-FILL: battery health, disk SMART, device performance daily summary (only if B3 says the source holds the weeks) ==
  range     2026-04-11 .. 2026-07-26 (107 days, first 2026-04-11, last 2026-07-26); one query per table, rows split by day into data/raw/orion/backfill_vpn1/<table>/<day>.jsonl.gz
  battery_daily_detail
    query    SELECT computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition FROM `<SOURCE_DATASET>.battery_daily_detail` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  8: computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition   (those of the local fleet_uniform copy)
    expected 36,255,946 rows, 0.62 GB compressed (338,841 rows/day and 17.2 bytes/row in the local copy); scan 10.1 GB = $0.06 (earlier dry run)
    run time 5 min to 15 min (23 Oct log: 29,479,134 rows in 4.4 min = 112,516 rows/s)
  hygiene_checks_daily_summary
    query    SELECT computer_name, load_date, check_type, status, status_message, additional_data FROM `<SOURCE_DATASET>.hygiene_checks_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  6: computer_name, load_date, check_type, status, status_message, additional_data   (those of the local fleet_uniform copy)
    expected 96,773,359 rows, 1.15 GB compressed (904,424 rows/day and 11.9 bytes/row in the local copy); scan 44.2 GB = $0.28 (earlier dry run)
    run time 13 min to 25 min (23 Oct log: 78,684,881 rows in 9.8 min = 133,139 rows/s)
  device_performance_daily_summary
    query    SELECT computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg FROM `<SOURCE_DATASET>.device_performance_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  8: computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg   (those of the local fleet_uniform copy)
    expected 36,242,223 rows, 0.71 GB compressed (338,712 rows/day and 19.6 bytes/row in the local copy); scan 7.8 GB = $0.05 (earlier dry run)
    run time 5 min to 15 min (23 Oct log: 29,467,976 rows in 4.5 min = 110,367 rows/s)
  disk      free 27.7 GB, spare 25 GB, room 2.7 GB; all three need 2.49 GB: pull ['battery_daily_detail', 'hygiene_checks_daily_summary', 'device_performance_daily_summary'] (all tables fit)

== D. DRIVER AND APPLICATION HISTORY (only if B3 shows weekly history before 25 Jul) ==
  range     2026-04-11 .. 2026-07-26 (107 days, 16 ISO weeks 2026-W15..2026-W30); per table one combined query (top-100 names T, weekly presence P, daily version changes C, snapshots S of the pairs on >= 100 PCs)
  output    data/raw/orion/backfill_vpn1/<table>/{top_names,presence,changes,snapshots}.jsonl.gz
  disk      presence + changes 0.34 GB, one full snapshot date 1.19 GB (both tables; local fleet_names tables: 3 dates = 146.6 M app rows, 30.9 M driver rows); free 25.2 GB, room 0.2 GB: presence + changes (0.3 GB) do not fit in 0.2 GB; snapshot dates none (priority list in configs/vpn_pull.yaml)
  device_drivers_daily_detail: scan 535 GB = $3.34 (22 Oct dry run); run time 21 min to 1.0 h; query:

WITH base AS (
  SELECT
    LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host,
    SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    driver_name AS name,
    IFNULL(driver_version, '') AS ver
  FROM `<SOURCE_DATASET>.device_drivers_daily_detail`
  WHERE load_date BETWEEN '2026-04-11' AND '2026-07-26'
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
    AND driver_name IS NOT NULL AND TRIM(driver_name) != ''
),
day_ver AS (
  SELECT host, d, name, MAX(ver) AS ver
  FROM base GROUP BY host, d, name
),
with_wk AS (
  SELECT *, FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', d)) AS wk
  FROM day_ver
),
top100 AS (
  SELECT name, COUNT(DISTINCT host) AS n_pcs,
    ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) AS rk
  FROM with_wk
  WHERE wk >= '2026-W15' AND wk <= '2026-W30'
  GROUP BY name
  QUALIFY ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) <= 100
),
pres AS (
  SELECT w.host, w.wk,
    STRING_AGG(DISTINCT CAST(t.rk AS STRING)) AS ranks
  FROM with_wk w
  JOIN top100 t ON w.name = t.name
  WHERE w.wk IS NOT NULL
  GROUP BY w.host, w.wk
),
chg_raw AS (
  SELECT host, d, name, ver,
    LAG(ver) OVER (PARTITION BY host, name ORDER BY d) AS prev_ver,
    LAG(d) OVER (PARTITION BY host, name ORDER BY d) AS prev_d
  FROM day_ver
),
chg AS (
  SELECT host, d, STRING_AGG(name, '|' ORDER BY name) AS changed
  FROM chg_raw
  WHERE prev_ver IS NOT NULL
    AND ver != prev_ver
    AND DATE_DIFF(SAFE.PARSE_DATE('%Y-%m-%d', d),
                  SAFE.PARSE_DATE('%Y-%m-%d', prev_d), DAY) = 1
  GROUP BY host, d
),
pop AS (
  SELECT name, ver
  FROM day_ver
  GROUP BY name, ver
  HAVING COUNT(DISTINCT host) >= 100
),
snap AS (
  SELECT dv.host, dv.d AS snap_date, dv.name, dv.ver
  FROM day_ver dv
  JOIN pop ON dv.name = pop.name AND dv.ver = pop.ver
  WHERE dv.d IN ('')
)
SELECT 'T' AS tag, CAST(rk AS STRING) AS c1, name AS c2,
       CAST(n_pcs AS STRING) AS c3, '' AS c4
FROM top100
UNION ALL
SELECT 'P', host, wk, ranks, '' FROM pres
UNION ALL
SELECT 'C', host, d, changed, '' FROM chg
UNION ALL
SELECT 'S', host, snap_date, name, ver FROM snap
  installed_application_daily_detail: scan 1,768 GB = $11.05 (22 Oct dry run); run time 22 min to 1.0 h; the same query with table installed_application_daily_detail, name column application_name, version column application_version
  to run D at this size the free disk before D must be at least 25.3 GB (presence + changes, spare 25 GB) and 26.5 GB for one snapshot date; all 15 weekly snapshot dates would be 18 GB

== TOTAL ==
  to disk   A 0.64 GB + C 2.49 GB + D 0.00 GB = 3.12 GB; free after 25.2 GB (floor 15.5 GB, spare 25 GB for C and D: fits)
  BigQuery  scan of C and D 62 GB = $0.39 (+ B at most 400 GB = $2.50); session cap 3500 GB
  run time  1.9 h to 4.8 h in all (A 1.3 h to 2.0 h; B 16 min to 1.9 h; C 24 min to 56 min; D not run at this disk)
  network   0 connection attempts during this dry run
```

**Same dry run with 80 GB free (to see D run):**

```
DRY RUN, no network. Pull date assumed 2026-10-30; free disk 80.0 GB; disk floor 15.5 GB; spare for C and D 25 GB
  disk      presence + changes 0.34 GB, one full snapshot date 1.19 GB (both tables; local fleet_names tables: 3 dates = 146.6 M app rows, 30.9 M driver rows); free 76.9 GB, room 51.9 GB: 15 of 15 snapshot dates fit; snapshot dates ['2026-04-13', '2026-04-20', '2026-04-27', '2026-05-04', '2026-05-11', '2026-05-18', '2026-05-25', '2026-06-01', '2026-06-08', '2026-06-15', '2026-06-22', '2026-06-29', '2026-07-06', '2026-07-13', '2026-07-20'] (priority list in configs/vpn_pull.yaml)
== TOTAL ==
  to disk   A 0.64 GB + C 2.49 GB + D 18.15 GB = 21.27 GB; free after 58.7 GB (floor 15.5 GB, spare 25 GB for C and D: fits)
  BigQuery  scan of C and D 2,365 GB = $14.78 (+ B at most 400 GB = $2.50); session cap 3500 GB
  run time  4.5 h to 9.1 h in all (A 1.3 h to 2.0 h; B 16 min to 1.9 h; C 24 min to 56 min; D 2.5 h to 4.3 h)
  network   0 connection attempts during this dry run
```

## 10. Open points for you

1. **D at today's disk**: skipped by about 0.1 GB. Freeing 2-3 GB before the session lets D run with presence, changes and one or two snapshot dates; 44 GB free lets it run all 15 weekly snapshot dates (18 GB). Or lower `spare_gb` in `configs/vpn_pull.yaml`.
2. **Cost**: D is $14.4 (the two scans approved by name in the config, as in the 22-24 Oct pulls); the session cap is 3,500 GB (about $22) and is checked before every query; change `session_cap_gb` / `approved_large` to refuse them.
3. **Back-fill end day** 2026-07-26 (not 25 Jul) and **'disk SMART' = hygiene checks**: see section 2.
4. **B4** covers the BigQuery dataset only, not a ServiceNow CMDB field.
5. **Partial ticket day**: its cutoff uses this machine's clock; check the first manifest row of the partial day (cutoff against max opened_at) after the run.
6. **The 25 Oct and 24 Oct ticket days** (W35 days 22-23 Aug onward) are re-pulled in full by A, which makes the 22 Oct gap-day files and the 24 Oct refresh redundant but harmless: the merge keeps the newest copy of each number.


## Step 10a (28 Oct 2026): preparation of the VPN session, no network

Everything above describes the state before this step (spare 25 GB, up to 15 snapshot dates for D, no B5); the changes below replace those values. No connection was made (the dry run counted 0 attempts), `.secrets/` was not opened or listed, no git command was run, no stored file was touched.

### Changes (file, before, after, reason)

| # | file | before | after | reason |
|---|---|---|---|---|
| 1 | `configs/vpn_pull.yaml` (backup `_archive/configs_old/vpn_pull_2026-10-28_before_step10a.yaml`) `spare_gb` | 25.0 | 20.0 | your instruction; the project guard `disk_floor_gb` 15.5 is unchanged and still stops every write |
| 2 | `configs/vpn_pull.yaml` `backfill.d_snapshot_dates_priority` | the 15 Mondays W16-W30 (as many as the disk allows) | `["2026-04-13"]`: ONE snapshot date, the first Monday of the range | job D = one snapshot date + the weekly presence + the daily version changes (together: what was installed on each PC every day of the training weeks). The code cannot take a second date however much disk there is (tested); if even presence + changes do not fit, D is skipped |
| 3 | `configs/vpn_pull.yaml` `bigquery.session_cap_gb`, `approved_large` | 3500; the drivers and applications scans | unchanged | the spend is approved |
| 4 | `configs/vpn_pull.yaml` new block `checks.b5` | none | table `cmdb_ci_computer`, fields `assigned_to` and `install_status`, operational value `1`, three endpoints to try in order, 3 network retries | settings of B5 |
| 5 | `src/ew/vpn/snow.py` | no status-returning request | new `make_get`: a GET with the headers and TLS settings of job A that returns (status, headers, body) instead of raising; only network errors are retried; a 401, 403, 404 or 400 is an answer | B5 needs the HTTP answer, not an exception |
| 6 | `src/ew/vpn/checks.py` | B1-B4 | new check B5 in its own try block (`b5_queries`, `b5_request`, `b5_count`, `b5_note`, `b5_counts`); `run(..., snow_get=)`; the BigQuery column list is read only when B2, B3 or B4 run (B1 and B5 do not need it); the output folder is created at the start | B5; the last two are small fixes found by the new tests (a B run with only B5 had no output folder for `B_decisions.json`) |
| 7 | `src/ew/vpn/plan.py` | totals only | B5 section, a job-by-job disk table (use, free after, whether it fits with the spare), the one-snapshot-date wording | the dry run asked for in this step |
| 8 | `tests/unit/test_vpn_pull.py` | 20 tests | 26 tests: 6 new (B5), and the C and D tests re-based on the new spare (23 GB free = 3 GB room, 22 GB, 20.05 GB) and the one snapshot date 2026-04-13 | the old tests assumed spare 25 and several dates |

### B5 (counts only, ServiceNow, no BigQuery)

In job B, after B4, in its own try block (`python -m ew.vpn checks` runs it with B1-B4; `run-all` runs it as part of B). It uses the API address, the headers and the TLS and timeout settings that job A uses, and reads nothing but three numbers. The endpoints are tried in this order on the total count; the first that answers with a count is used for the other two:

| endpoint | request (limit 1) | where the count is read |
|---|---|---|
| table API | `GET <API address>/api/now/table/cmdb_ci_computer` with `sysparm_limit=1`, `sysparm_fields=sys_id`, `sysparm_query=<query>` | header `X-Total-Count` |
| stats API | `GET <API address>/api/now/stats/cmdb_ci_computer` with `sysparm_count=true`, `sysparm_query=<query>` | `result.stats.count` |
| the list endpoint of job A | the incident list URL with `incident` replaced by `cmdb_ci_computer`, `filter=<query>`, `limit=1` (a guess: the earlier code only used the incident list) | `result.next[0].totalRowCount` |

The three counts: **total** (no query); **assigned_to filled** (`assigned_toISNOTEMPTY`); **assigned_to filled and install_status operational** (`assigned_toISNOTEMPTY^install_status=1`). Output `data/raw/orion/_checks_vpn1/B5.csv` with the columns count, query, endpoint, http_status, value, note; a manifest row in `MANIFEST_checks.csv`. If the table, the endpoint or a field is not allowed the CSV says so (`not allowed (HTTP 403)`, `table or endpoint not found (HTTP 404)`, `field or query not accepted (HTTP 400)`, `unreachable (...)`, with every endpoint tried listed when none answered) and B goes on; a B5 that raises is recorded as failed and B1-B4 are not affected. The API address and the table path of the paths 1 and 2 are assumptions (the earlier pulls only used the incident list endpoint); the first run's B5.csv shows which endpoint works.

### Tests of this step

`tests/unit/test_vpn_pull.py`: **26 passed**. New: the three counts from the first endpoint with limit 1 and the exact queries; fallback from a 403 and a 404 to the stats API and then to the list endpoint of job A (URL and parameters checked); everything refused (403, 404, network) written as notes and a field refused (400) written while the total is kept; job B run with only B5 using a fake session (BigQuery never asked: 0 dry runs, 0 queries; CSV columns and values; manifest; a finished check skipped on the next run); a B5 that raises is recorded as failed without an exception; the 10a config (spare 20, floor 15.5, one snapshot date, never more than one, spend approvals unchanged). Also run: test_code_rules (486, no unused import), test_layout, test_import, test_config, test_privacy_scan: all pass.

### Dry run after the changes (no network): 0 connection attempts

Every job fits with the new spare. Disk use and free disk after each job (free disk at the start 28.3 GB, guard 15.5 GB, spare 20 GB for C and D):

| job | disk use | free after | check |
|---|---|---|---|
| A tickets | 0.64 GB | 27.7 GB | above the guard |
| B checks | 0.001 GB (CSV files) | 27.7 GB | |
| C back-fill, all three tables | 2.49 GB (battery 0.62, SMART 1.15, performance summary 0.71) | 25.2 GB | needs 22.5 GB free before it, has 27.7 GB: fits |
| D one snapshot date + presence + changes | 1.53 GB (0.34 + 1.19) | 23.7 GB | needs 21.5 GB free before it, has 25.2 GB: fits |

Run time at this size: **2.8 to 7.0 h** in all (A 1.3-2.0 h, B 16 min-1.9 h, C 24-56 min, D 49 min-2.2 h). BigQuery: C and D scan 2,365 GB ($14.78; D $14.39 of it), B at most 400 GB ($2.50), session cap 3,500 GB.

```
DRY RUN, no network. Pull date assumed 2026-10-30; free disk 28.3 GB; disk floor 15.5 GB; spare for C and D 20 GB

== A. TICKETS (ServiceNow incident list API, day by day on sys_created_on) ==
  request   GET <LIST_URL from configs/servicenow.yaml> with headers from the credential source named in it (not read in a dry run)
  one day   filter = sys_created_on>=2026-08-22 00:00:00^sys_created_on<2026-08-23 00:00:00^ORDERBYsys_created_on^ORDERBYnumber
            date_filter = Last 365 days; offset = 0, 250, 2 x 250, ...; limit = 250; retries per page = 12 (back-off min(90, 3 * 2**n) s); workers = 6
  last day  2026-10-30 is PARTIAL: filter ends at the moment the job starts (2026-10-30 09:00:00); the day is pulled again by the next run
  days      70 days, 2026-08-22 .. 2026-10-30 (pull date assumed 2026-10-30); output data/raw/snow/refresh_vpn1/<day>.jsonl.gz, MANIFEST_tickets.csv
  expected  about 1,022,228 rows (mean tickets per weekday of W35-W42 from the local store: M 16,018, T 17,594, W 17,026, T 17,617, F 16,168, S 10,167, S 8,442)
  size      about 0.64 GB compressed (622 bytes per ticket in the local W42 files)
  run time  1.3 h to 2.0 h (145-222 rows/s: 22 Oct pull 395k rows in 46 min with 6 workers; D3 W22 100k rows in 7.5 min with 7 workers)
  top-up    same command with --topup: start 2026-10-12, tag refresh_vpn2_topup (about 8 Nov)

== B. SOURCE CHECKS (BigQuery, counts only; the project and dataset are placeholders here) ==
  dry run of every query first; a check whose dry run is over its share of the 400 GB cap for B is skipped and logged; each check writes data/raw/orion/_checks_vpn1/*.csv

  setup     SELECT table_name, column_name, data_type FROM `<SOURCE_DATASET>.INFORMATION_SCHEMA.COLUMNS`
            SELECT table_name, table_type FROM `<SOURCE_DATASET>.INFORMATION_SCHEMA.TABLES`  (as the first query; free)

  B1 one query (parameters from_day, to_day = 2026-04-01 .. 2026-10-25):

WITH cat AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d FROM `<SOURCE_DATASET>.device_performance_category_daily_detail`
             WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, ANY_VALUE(CASE WHEN LOWER(operating_system) LIKE 'windows%' THEN 'windows' WHEN LOWER(operating_system) LIKE '%mac%' OR LOWER(operating_system) LIKE 'darwin%' THEN 'mac' ELSE 'other' END) AS os FROM `<SOURCE_DATASET>.device_daily_detail`
          WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet_n AS (SELECT d, os, COUNT(*) AS fleet_pcs FROM fleet GROUP BY d, os),
cat_n AS (SELECT cat.d, COALESCE(fleet.os, 'not in the fleet table') AS os, COUNT(*) AS category_pcs FROM cat LEFT JOIN fleet USING (host, d) GROUP BY cat.d, os)
SELECT COALESCE(cat_n.d, fleet_n.d) AS day, COALESCE(cat_n.os, fleet_n.os) AS os, IFNULL(category_pcs, 0) AS category_pcs, IFNULL(fleet_pcs, 0) AS fleet_pcs
FROM cat_n FULL JOIN fleet_n ON cat_n.d = fleet_n.d AND cat_n.os = fleet_n.os ORDER BY day, os

  B2 one query per candidate load-time column of device_performance_daily_summary, device_daily_detail (candidates are found in INFORMATION_SCHEMA by the name pattern '(load|ingest|insert|etl|created|updated|modified|process|receiv|arriv|batch|_ts$|timestamp)'; the 14 last full days); template with <time column>:

SELECT d AS day, COUNT(*) AS n_rows, APPROX_QUANTILES(h, 100)[OFFSET(50)] AS median_hours, APPROX_QUANTILES(h, 100)[OFFSET(95)] AS p95_hours,
       MIN(h) AS min_hours, MAX(h) AS max_hours, AVG(IF(DATE(t) = d, 1, 0)) AS share_loaded_same_day
FROM (SELECT SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, <time column> AS t, TIMESTAMP_DIFF(<time column>, TIMESTAMP(DATE_ADD(SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)), INTERVAL 1 DAY)), SECOND) / 3600.0 AS h
      FROM `<SOURCE_DATASET>.device_performance_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND <time column> IS NOT NULL) WHERE d IS NOT NULL AND t IS NOT NULL GROUP BY d ORDER BY d

  B3 one query per table that has computer_name and load_date (about 40 tables, found in INFORMATION_SCHEMA; the fleet table first), cheapest scan first; template:

SELECT FORMAT_DATE('%G-W%V', d) AS wk, COUNT(*) AS n_rows, COUNT(DISTINCT host) AS n_pcs, MIN(d) AS first_day, MAX(d) AS last_day
FROM (SELECT SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host FROM `<SOURCE_DATASET>.<table>` WHERE computer_name IS NOT NULL) WHERE d IS NOT NULL GROUP BY wk ORDER BY wk

  B4 one query per user-like column (name pattern '(user|assigned|owner|primary|logged|upn|email|login|account)'; at most 8), the last 90 days; counts only; template:

WITH t AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)) AS d, CAST(<user column> AS STRING) AS u FROM `<SOURCE_DATASET>.<table>`
           WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day AND <user column> IS NOT NULL AND TRIM(CAST(<user column> AS STRING)) != ''),
daily AS (SELECT host, d, ANY_VALUE(u) AS u FROM t WHERE d IS NOT NULL GROUP BY host, d),
per AS (SELECT host, COUNT(DISTINCT u) AS n_values, COUNT(*) AS n_days, SUM(IF(prev_u IS NOT NULL AND u != prev_u, 1, 0)) AS changes
        FROM (SELECT host, d, u, LAG(u) OVER (PARTITION BY host ORDER BY d) AS prev_u FROM daily) GROUP BY host)
SELECT COUNT(*) AS pcs, (SELECT COUNT(DISTINCT u) FROM daily) AS distinct_values, COUNTIF(n_values >= 2) AS pcs_with_2plus_values, AVG(n_values) AS mean_values_per_pc,
       SUM(changes) AS changes, SUM(n_days) AS pc_days, SAFE_DIVIDE(SUM(changes), SUM(n_days)) * 30 AS changes_per_pc_per_30_days FROM per

  B5 ServiceNow computer configuration table, no BigQuery: three counts through the same API address and headers as job A (limit 1), endpoints tried in this order until one answers:
     table_api: GET <address of the API>/api/now/table/cmdb_ci_computer
     stats_api: GET <address of the API>/api/now/stats/cmdb_ci_computer
     list_api: GET the incident list endpoint with 'incident' replaced by the table
     count 'total': query (none)
     count 'assigned_to filled': query assigned_toISNOTEMPTY
     count 'assigned_to filled and install_status operational': query assigned_toISNOTEMPTY^install_status=1
     written to data/raw/orion/_checks_vpn1/B5.csv (count, query, endpoint, http_status, value, note); a table or field that is not allowed is written as such and B goes on

  expected  about 49-57 queries (+ 3-6 ServiceNow requests for B5); scan: not known without a dry run (columns computer_name and load_date only; the cap is 400 GB, $ 2.50 at most)
  run time  16 min to 1.9 h (20-120 s per query)

== C. ORION BACK-FILL: battery health, disk SMART, device performance daily summary (only if B3 says the source holds the weeks) ==
  range     2026-04-11 .. 2026-07-26 (107 days, first 2026-04-11, last 2026-07-26); one query per table, rows split by day into data/raw/orion/backfill_vpn1/<table>/<day>.jsonl.gz
  battery_daily_detail
    query    SELECT computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition FROM `<SOURCE_DATASET>.battery_daily_detail` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  8: computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition   (those of the local fleet_uniform copy)
    expected 36,255,946 rows, 0.62 GB compressed (338,841 rows/day and 17.2 bytes/row in the local copy); scan 10.1 GB = $0.06 (earlier dry run)
    run time 5 min to 15 min (23 Oct log: 29,479,134 rows in 4.4 min = 112,516 rows/s)
  hygiene_checks_daily_summary
    query    SELECT computer_name, load_date, check_type, status, status_message, additional_data FROM `<SOURCE_DATASET>.hygiene_checks_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  6: computer_name, load_date, check_type, status, status_message, additional_data   (those of the local fleet_uniform copy)
    expected 96,773,359 rows, 1.15 GB compressed (904,424 rows/day and 11.9 bytes/row in the local copy); scan 44.2 GB = $0.28 (earlier dry run)
    run time 13 min to 25 min (23 Oct log: 78,684,881 rows in 9.8 min = 133,139 rows/s)
  device_performance_daily_summary
    query    SELECT computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg FROM `<SOURCE_DATASET>.device_performance_daily_summary` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL   (from_day = 2026-04-11, to_day = 2026-07-26); one day = the rows with load_date = that day of the same result
    columns  8: computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg   (those of the local fleet_uniform copy)
    expected 36,242,223 rows, 0.71 GB compressed (338,712 rows/day and 19.6 bytes/row in the local copy); scan 7.8 GB = $0.05 (earlier dry run)
    run time 5 min to 15 min (23 Oct log: 29,467,976 rows in 4.5 min = 110,367 rows/s)
  disk      free 27.7 GB, spare 20 GB, room 7.7 GB; all three need 2.49 GB: pull ['battery_daily_detail', 'hygiene_checks_daily_summary', 'device_performance_daily_summary'] (all tables fit)

== D. DRIVER AND APPLICATION HISTORY (only if B3 shows weekly history before 25 Jul) ==
  range     2026-04-11 .. 2026-07-26 (107 days, 16 ISO weeks 2026-W15..2026-W30); per table one combined query (top-100 names T, weekly presence P, daily version changes C, snapshots S of the pairs on >= 100 PCs)
  output    data/raw/orion/backfill_vpn1/<table>/{top_names,presence,changes,snapshots}.jsonl.gz
  disk      presence + changes 0.34 GB, one full snapshot date 1.19 GB (both tables; local fleet_names tables: 3 dates = 146.6 M app rows, 30.9 M driver rows); free 25.2 GB, room 5.2 GB: 1 of 1 snapshot dates fit; snapshot dates ['2026-04-13'] (priority list in configs/vpn_pull.yaml)
  device_drivers_daily_detail: scan 535 GB = $3.34 (22 Oct dry run); run time 22 min to 1.0 h; query:

WITH base AS (
  SELECT
    LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host,
    SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    driver_name AS name,
    IFNULL(driver_version, '') AS ver
  FROM `<SOURCE_DATASET>.device_drivers_daily_detail`
  WHERE load_date BETWEEN '2026-04-11' AND '2026-07-26'
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
    AND driver_name IS NOT NULL AND TRIM(driver_name) != ''
),
day_ver AS (
  SELECT host, d, name, MAX(ver) AS ver
  FROM base GROUP BY host, d, name
),
with_wk AS (
  SELECT *, FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', d)) AS wk
  FROM day_ver
),
top100 AS (
  SELECT name, COUNT(DISTINCT host) AS n_pcs,
    ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) AS rk
  FROM with_wk
  WHERE wk >= '2026-W15' AND wk <= '2026-W30'
  GROUP BY name
  QUALIFY ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) <= 100
),
pres AS (
  SELECT w.host, w.wk,
    STRING_AGG(DISTINCT CAST(t.rk AS STRING)) AS ranks
  FROM with_wk w
  JOIN top100 t ON w.name = t.name
  WHERE w.wk IS NOT NULL
  GROUP BY w.host, w.wk
),
chg_raw AS (
  SELECT host, d, name, ver,
    LAG(ver) OVER (PARTITION BY host, name ORDER BY d) AS prev_ver,
    LAG(d) OVER (PARTITION BY host, name ORDER BY d) AS prev_d
  FROM day_ver
),
chg AS (
  SELECT host, d, STRING_AGG(name, '|' ORDER BY name) AS changed
  FROM chg_raw
  WHERE prev_ver IS NOT NULL
    AND ver != prev_ver
    AND DATE_DIFF(SAFE.PARSE_DATE('%Y-%m-%d', d),
                  SAFE.PARSE_DATE('%Y-%m-%d', prev_d), DAY) = 1
  GROUP BY host, d
),
pop AS (
  SELECT name, ver
  FROM day_ver
  GROUP BY name, ver
  HAVING COUNT(DISTINCT host) >= 100
),
snap AS (
  SELECT dv.host, dv.d AS snap_date, dv.name, dv.ver
  FROM day_ver dv
  JOIN pop ON dv.name = pop.name AND dv.ver = pop.ver
  WHERE dv.d IN ('2026-04-13')
)
SELECT 'T' AS tag, CAST(rk AS STRING) AS c1, name AS c2,
       CAST(n_pcs AS STRING) AS c3, '' AS c4
FROM top100
UNION ALL
SELECT 'P', host, wk, ranks, '' FROM pres
UNION ALL
SELECT 'C', host, d, changed, '' FROM chg
UNION ALL
SELECT 'S', host, snap_date, name, ver FROM snap
  installed_application_daily_detail: scan 1,768 GB = $11.05 (22 Oct dry run); run time 28 min to 1.2 h; the same query with table installed_application_daily_detail, name column application_name, version column application_version
  to run D at this size the free disk before D must be at least 20.3 GB (presence + changes, spare 20 GB) and 21.5 GB for one snapshot date; the job is limited to 1 snapshot date(s) (1.2 GB for both tables)

== DISK, job by job (free disk at the start 28.3 GB; floor 15.5 GB; spare 20 GB applies to C and D) ==
  job   disk use  free after  check
  A        0.64G       27.7G  stays above the floor: yes
  B       0.001G       27.7G  CSV files only
  C        2.49G       25.2G  needs 22.5 G free before it, has 27.7 G: fits
  D        1.53G       23.7G  needs 21.5 G free before it, has 25.2 G: fits

== TOTAL ==
  to disk   A 0.64 GB + C 2.49 GB + D 1.53 GB = 4.65 GB; free after 23.7 GB (floor 15.5 GB, spare 20 GB for C and D: fits)
  BigQuery  scan of C and D 2,365 GB = $14.78 (+ B at most 400 GB = $2.50); session cap 3500 GB
  run time  2.8 h to 7.0 h in all (A 1.3 h to 2.0 h; B 16 min to 1.9 h; C 24 min to 56 min; D 49 min to 2.2 h)
  network   0 connection attempts during this dry run
```

### The command and what must be in place

The command is unchanged (B5 is part of B):

```
cd <project>
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn run-all 2>&1 | tee -a logs/vpn1/session_$(date +%Y%m%d).log
```

Before it: (1) **the VPN connected** (the ServiceNow address and BigQuery are reached through it); (2) **the ServiceNow headers**: either the environment variable `ORION_SNOW_HEADERS` set (a JSON text) in the shell that runs the command, or the git-ignored secret file named in `servicenow.yaml` present (`test -f .secrets/snow_headers.json && echo present` checks that it exists without opening it); job A and B5 use the same headers, and a header that lacks the rights on `cmdb_ci_computer` only gives a 'not allowed' line in B5.csv; (3) **Google application default credentials** for BigQuery (`gcloud auth application-default login` once; `.venv/bin/python -c "import google.auth; google.auth.default(); print('credentials found')"` checks that they are found without printing them); (4) at least 28 GB free (the run stops itself at 15.5 GB) and the machine awake (`caffeinate` is in the command); (5) `configs/servicenow.yaml` and `configs/bigquery.yaml` or their copies in `_archive/configs_old/` (they are there). Top-up about 8 Nov: `PYTHONPATH=src .venv/bin/python -m ew.vpn tickets --topup`. Rebuild after the pulls: `... -m ew.vpn rebuild-tickets` then `... -m ew.vpn rebuild-orion`.


## Step 10c (28 Oct 2026): plan of the second VPN session, no network

No connection was made (the dry run of session 2 counts 0 attempts), `.secrets/` was not opened, listed or copied, no git command was run, no file of the stores was changed, nothing was deleted. Company data only: no PC name, serial, user name, ticket number or ticket text is in this section or in the files it names. This step only appends to this file.

**What 10b gave** (read first: `logs/vpn1/`, `data/raw/orion/_checks_vpn1/`): A done (68 days, 970,835 tickets, the last day 2026-10-28 partial at 12:04:45); B1, B3, B4, B5 done, **B2 failed** ("Invalid cast from INT64 to TIMESTAMP"); C done (3 tables, 167.8 M rows, 2.33 GB); D done for drivers (4 files, 15.9 M rows, one snapshot date 2026-04-13), **D skipped for applications** because B3 had not run its query (the scan, 557.6 GB, was over the per-query cap of 200 GB), which the decision file read as "no weekly history" (`weeks_with_rows` 0 of 15). BigQuery billed 495.4 GB = $3.10 of the 3,500 GB cap. The B3 queries of event details (128.8 GB) and system events (352.3 GB) were over the cap too and were not run.

### 1. Changes (file, before, after, reason)

| file | before | after | reason |
|---|---|---|---|
| `src/ew/vpn/checks.py` | B2 cast every candidate column (`SAFE_CAST`) and one failure stopped all of B2 | per candidate: its own try, one CSV row block written as soon as it returns, only columns whose data type is TIMESTAMP or DATETIME in INFORMATION_SCHEMA (name pattern or the two known columns `dataproc_processed_ts`, `tanium_collected_ts`), nothing is cast (`TIMESTAMP_DIFF` / `DATETIME_DIFF`), state `b2/<table>.<column>` = done / failed so a re-run asks only the failed ones, error texts scrubbed | the 10b error came from an INT64 column named like a batch time |
| `configs/vpn_pull.yaml` | `vpn1` block only | + `checks.delay_known_columns`; + blocks `wholefleet` (E), `d2`, `dext`, `users` (F), `g_driver_daily` (G) and `session2` (own log folder `logs/vpn2`, own status file and budget file, **session cap 6,000 GB (was 3,500; $37.50 at most), per-query cap unchanged at 200 GB, approved by name: D2:installed_application_daily_detail, E:system_events_daily_log, E:event_details_daily_log, E:application_performance_daily_summary, G:driver_daily_pcs**) | new caps are logged here (section 7); session 1 values are unchanged |
| `src/ew/vpn/core.py` | `settings()` returned the `vpn1` block | with `ORION_VPN_SESSION=session2` the `session2` block is merged over it; `scrub_error()` removes the BigQuery project and dataset names and the job id from error texts; `set_status` scrubs what it writes | session 2 must not touch the session-1 logs / budget; the project id was found in `status.json` and the 10b logs (scrubbed in place) |
| `src/ew/vpn/backfill.py` | one history query (D) | `combined_sql` options `fixed_names` (top-100 names from the query parameter `@names` = the ranks of the local fleet_names pull), `daily_counts` (tag N: PCs and name rows per day), `ranges` (several day ranges in one scan); new `run_history`, `run_d2`, `run_dext`; the session-1 query text is unchanged | D2 and D-extension |
| `src/ew/vpn/wholefleet.py` (new) | - | job E (modes raw, aggregate, system), job G | item 3 |
| `src/ew/vpn/users.py` (new), `src/ew/vpn/rebuild_users.py` (new) | - | job F and its local check | item 5 |
| `src/ew/vpn/local_coverage.py` (new) | - | local coverage of the 17 tables; `docs/build_log/VPN2_*` | item 2 |
| `src/ew/vpn/plan2.py`, `session2.py` (new), `__main__.py` | - | `dry-run2`, `session2`, `rebuild-users` | items 6 and 8 |
| `src/ew/vpn/rebuild_orion.py` | tables for session 1 only; Saturdays W22-W31 | + `build_session2` (E aggregate tables, E raw tables through the same add-on builders, D2 and D-extension history), `coverage_tables`, Saturdays W22-**W36** (nothing from the locked weeks W37-W43 is read) | item 7 |
| `tests/unit/test_vpn_session2.py` (new, 23 tests), `tests/unit/test_vpn_pull.py` | 29 tests | one vacuous assertion removed | item 7 |

Disclosure: the first version of the local coverage scan kept every (table, day, host) in one DuckDB table, used up to 18 GiB of temporary disk space and ended with an out-of-memory error at its last step (DuckDB removed the temp files when the process ended; free disk was 21-23 GB afterwards). It was rewritten (one table at a time, hashed host names, temp folder `logs/vpn2/duckdb_tmp` capped at 4 GB and removed after the run) and ran to the end.

### 2. B2 (item 1)

`sql_b2(dataset, table, column, dtype)` is `TIMESTAMP_DIFF(<column>, <load_date as a day>, ...)` for TIMESTAMP and `DATETIME_DIFF` for DATETIME and raises for any other type; the column itself is never wrapped in a cast. Candidates of the two tables (`device_performance_daily_summary`, `device_daily_detail`): `dataproc_processed_ts` and `tanium_collected_ts` of both, plus any other TIMESTAMP/DATETIME column whose name matches the pattern (the INFORMATION_SCHEMA list of 10b has no other). Text columns such as `device_last_online_ts` are not used. Test: a fake client that raises on one candidate leaves the other four answered, the CSV has their rows, the failed one is marked and is the only one asked again by a second run.

### 3. Local coverage of the 17 tables (item 2)

How it was measured: `python -m ew.vpn.local_coverage` (DuckDB, the columns computer_name and load_date only, hashed host names) over every local raw file of the table (weekly pulls `data/raw/orion/<table>/<week>/<pull>.jsonl.gz` and the session-1 day files), plus pc_key and date of the D3 aggregates and the telemetry in `data/store/fleet`. Result files: `docs/build_log/VPN2_LOCAL_COVERAGE.csv` (table x ISO week W15-W44: source PCs, raw PCs, share, whole-fleet flag, D3 share, core-telemetry share, history presence PCs), `VPN2_LOCAL_DAYS.csv` (table x day: PCs and rows), `VPN2_LOCAL_PULLS.csv` (table x pull x week), `VPN2_LOCAL_AGG_DAYS.csv`, `VPN2_LOCAL_COVERAGE_SUMMARY.csv` (the table below) and `VPN2_MISSING_DAYS.json` (the days job E asks for). **Whole fleet** = the local raw PCs of the ISO week are at least 95% of the source's PCs of that week (`b3_weekly_by_table.csv`); for the three tables whose B3 was over the cap (applications, system events, event details) there is no source count, so the PCs of the fleet table (`device_daily_detail`) are the reference and the column says so. A **day** is missing when its week is not whole fleet, or when it has fewer than 80% of the usual PCs. A day that a D3 per-PC-day aggregate of the table holds for the whole fleet is not missing (the readings are in the store in another form); event-driven tables (system events, event details) use their own steady share of the fleet table (88% / 99%) as the whole-fleet level; a day before the table's first source day is not missing.

Weeks W15-W43 are 29 ISO weeks (the local data ends 21 Oct, Wednesday of W43; W44 has none). 'raw share' is the local raw PCs divided by the source's PCs of the week, lowest to highest week.

| table | first day (raw) | last day (raw) | days | raw share W15-W30 | raw share W31-W43 | raw whole-fleet weeks (of 29) | D3 aggregate first-last day | D3 share W15-W43 | missing days | what the local pulls are |
|---|---|---|---|---|---|---|---|---|---|---|
| wireless_network_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform = all PCs (the 307k PCs that have the table); oct_extend, option_a, backfill_extra: PCs chosen for text (not neutral to tickets); new_pcs, text_pcs, sep_incident_pull: chosen because they had tickets |
| network_adapter_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | 2026-02-01..2026-10-23 | 99% | 4 | fleet_uniform all PCs; the rest as above |
| application_crash_daily_log | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform all PCs; option_a(+topup), oct_extend: text PCs; fresh_controls, sep_controls: control PCs; new_pcs, text_pcs, sep_incident_pull: ticket PCs |
| application_performance_daily_summary | 2026-07-25 | 2026-10-21 | 89 | 0% | 19-24% | 0 | 2026-02-01..2026-10-23 | 99% | 4 | fleet_uniform = HASH SUBSET (bucket < 150 of 1000 of the short host name = 15%); the others are text/ticket PCs; whole fleet only as the D3 aggregates |
| top_process_metric_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform all PCs; rest as above |
| device_driver_errors_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform all PCs; rest as above |
| device_performance_event_daily_summary | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform all PCs; rest as above (+ control pulls) |
| gpu_utilization_daily_detail | - | - | 0 | none | none | 0 | 2026-04-16..2026-10-23 | 99-100% | 4 | NO raw copy; only the D3 aggregate gpu_daily (16 Apr - 23 Oct) |
| dhcp_interface_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | - | - | 113 | fleet_uniform all PCs; rest as above |
| device_daily_detail | 2026-07-25 | 2026-10-21 | 89 | 0% | 99-100% | 13 | 2026-02-01..2026-10-23 | 99% | 4 | fleet_uniform all PCs; rest as above; D3 device_extra and the core readings of the store also hold it |
| battery_daily_detail | 2026-04-11 | 2026-10-21 | 194 | 99-100% | 99-100% | 29 | - | - | 6 | backfill_vpn1 (session 1, 11 Apr - 26 Jul) and fleet_uniform (27 Jul - 21 Oct): all PCs |
| hygiene_checks_daily_summary | 2026-04-11 | 2026-10-21 | 194 | 99-100% | 99-100% | 29 | - | - | 6 | backfill_vpn1 and fleet_uniform: all PCs |
| device_performance_daily_summary | 2026-04-11 | 2026-10-21 | 194 | 99-100% | 99-100% | 29 | 2026-02-01..2026-10-23 | 99% | 4 | backfill_vpn1 and fleet_uniform: all PCs; D3 perf_extra to 23 Oct |
| device_drivers_daily_detail | 2026-07-27 | 2026-10-21 | 87 | none | 99-100% | 13 | 2026-02-01..2026-10-23 | 2-22% | 113 | fleet_agg = daily counts per PC aggregated in BigQuery for all PCs (27 Jul - 21 Oct); the fleet_names pull (top-100 names weekly presence, daily version changes, 3 snapshot dates) covers 28 Jul - 21 Oct for 97-98% of the PCs; session 1 job D added 11 Apr - 26 Jul (presence, changes, 1 snapshot date); D3 driver_class is a subset (2-22%) |
| installed_application_daily_detail | 2026-07-27 | 2026-10-21 | 87 | none | 100-110% | 13 | - | - | 113 | fleet_agg = daily counts for all PCs (27 Jul - 21 Oct) and the fleet_names pull; no history before 27 Jul (job D skipped it in session 1: B3's scan was over the cap, not a missing table) |
| system_events_daily_log | 2026-07-25 | 2026-10-21 | 89 | 0% | 52-76% | 0 | 2026-03-23..2026-10-23 | 88-89% | 4 | fleet_agg = counts per PC, day, log, level, event id for the PCs that have such events (52-76% of the fleet table's PCs: the event-driven share); D3 system_events_daily 23 Mar - 23 Oct holds 88-89%, the steady level |
| event_details_daily_log | 2026-07-25 | 2026-10-21 | 89 | 0% | 19-24% | 0 | 2026-02-05..2026-10-23 | 99% | 4 | fleet_uniform = HASH SUBSET (15%); whole fleet only as the D3 aggregate events_daily (5 Feb - 23 Oct, 99%) |

Pulls, in short (from `docs/eda/orion/0b_manifest_by_table_and_pull.csv` and DECISIONS / PLAN): `fleet_uniform` = all PCs, except for application performance and event details where it is a **uniform hash subset** (bucket < 150 of 1000 of the short host name = 15% of the PCs); `fleet_agg` = daily counts per PC aggregated in BigQuery for all PCs; `backfill_vpn1` = session 1, all PCs; `option_a`, `option_a_topup`, `backfill_extra`, `oct_extend` = PCs chosen for raw text (not neutral to tickets: case PCs are 16-20% of them against 8.7% of the frame); `new_pcs`, `text_pcs`, `sep_incident_pull` = **PCs chosen because they had tickets**; `fresh_controls`, `sep_controls` = control PCs. Only `fleet_uniform` (all-PC tables), `fleet_agg` and `backfill_vpn1` can make a week whole fleet.

What it says: (a) for **eight tables the local raw copy is whole fleet only from 27 Jul** (13 weeks W31-W43, 99-100% of the source) and **nothing before**: wireless, network adapter, application crash, top process, driver errors, performance events, DHCP, device daily detail; the device drivers and installed applications are held only as the fleet_agg counts and the fleet_names history from 27/28 Jul; (b) the three tables of job C are whole fleet from 11 Apr; (c) application performance, event details and system events are **subsets** in raw form (15% hash subset, text and ticket PCs; system events only the PCs that have events) but their D3 aggregates (application performance 99%, event details 99%, system events 88% = its steady share of the fleet table) are whole fleet from Feb/Mar to 23 Oct; (d) GPU has **no raw copy**, only the D3 aggregate (16 Apr - 23 Oct, 99-100%); (e) everything's last local day is 21 Oct (D3 aggregates 23 Oct), so **22-27 Oct** is missing everywhere. Days missing per table (last column): 113 (11 Apr - 26 Jul and 22-27 Oct) for the six tables without any local form for the spring - wireless, crash, top process, driver errors, performance events, DHCP - and for drivers and applications, which jobs D / D-extension / D2 cover instead; 4 (24-27 Oct) for the tables whose D3 aggregate runs to 23 Oct, 6 (22-27 Oct) for battery and hygiene checks.

### 4. Job E: whole-fleet back-fill (item 3) - `src/ew/vpn/wholefleet.py`, `python -m ew.vpn session2 --only E`

**Days**: `VPN2_MISSING_DAYS.json` (by table, above), except top processes, which is pulled for **all 200 days 11 Apr - 27 Oct in one definition** (see below). **Modes** (decided by what the local copy is):

* **raw** (the same columns as the local `fleet_uniform` copy, rows as the source has them, one `jsonl.gz` per day, the style of job C). Used where the local copy has about one row per PC and day, and for the days after the session-1 back-fill:

| table | order | columns | why |
|---|---|---|---|
| wireless_network_daily_detail | 1 | computer_name, load_date, ssid, signal_strength | Wi-Fi signal and network name (weak issue: Wi-Fi) |
| application_crash_daily_log | 2 | computer_name, load_date, process_name, application_version, crash_count | crashes per process (Crash / blue screen, Slow) |
| device_driver_errors_daily_detail | 4 | computer_name, load_date, driver_error_name, driver_id, config_manager_error_code | driver errors (Driver reinstall, Boot, Crash) |
| dhcp_interface_daily_detail | 5 | computer_name, load_date, interface_alias, dhcp_lease_expiration_ts | network interfaces and DHCP lease (Wi-Fi, outages) |
| device_performance_event_daily_summary | 6 | computer_name, load_date, event_category, event_match_count | performance events by category: all 11 categories (the store holds 5 of them) |
| device_daily_detail | 7 | computer_name, load_date, operating_system, os_version, operating_system_build_number, os_release_id, bios_version, device_uptime_days, disk_used_percent, disk_free_space_gb, disk_total_space_gb, ram_gb, cpu, model, manufacturer, chassis_type, is_virtual, country, device_role_type, serial_number, reboot_required, domain | device facts (the 22 columns of the local copy); the days D3 device_extra and the core readings do not hold |
| network_adapter_daily_detail | 8 | computer_name, load_date, adapter_name, adapter_type, adapter_speed, network_connection_id | adapter type and speed (D3 netadapter_daily holds counts by maker to 23 Oct) |
| gpu_utilization_daily_detail | 9 | computer_name, load_date, gpu_index, gpu_name, avg_utilization, min_utilization, max_utilization, sample_count | graphics load; D3 gpu_daily holds 16 Apr - 23 Oct (columns proposed: the numeric readings, the adapter number and name; no time-period text) |
| battery_daily_detail | 13 | computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition | battery health: the days after the session-1 back-fill (22-27 Oct) |
| hygiene_checks_daily_summary | 14 | computer_name, load_date, check_type, status, status_message, additional_data | disk SMART and failure counts: the days after the session-1 back-fill (22-27 Oct) |
| device_performance_daily_summary | 15 | computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg | CPU, memory and performance score: the days after the session-1 back-fill |

  SQL (the same for every raw table; `<cols>` as in the table; one query over the missing days, the `load_date` range first so the scan can shrink with the days asked, then the exact days; `@lo` = first missing day, `@hi` = the day after the last, `@days` = the list):

```sql
SELECT computer_name, load_date, ssid, signal_strength FROM `<SOURCE_DATASET>.wireless_network_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days)
```

* **aggregate** (tables with several rows per PC and day: top processes about 5, application performance about 37, event details about 55): the aggregate is computed **inside BigQuery** and gives **one row per PC per day**: counts, maxima, means, distinct counts, and the fleet-wide top-N named items as counts. The numbers in text columns are parsed with the project's rule (`ingest.parse_value` as the SQL function `pv`, the text of the D3 pull: sentinels from `configs/data.yaml` `_MISSING` become empty, 'less than X' is X/2, a range is its midpoint, units are dropped). No free text, user name or ticket text is selected. The top-N list is the N items with the largest total over the days of the query (rank, name and total are written once per run to `top_names_<run>.json`; the columns hold the value of the k-th item, so a column means 'the k-th largest of the fleet'). Output: one gzip CSV per day with header `host,day,<columns>`. **Top processes** (the weak issues Slow and Freezing; about 5 rows per PC-day in the raw copy, 2.9 GB for 119 days) is aggregated and pulled for **the whole range**, so the whole series has one definition; its columns:

| column | meaning in plain words | BigQuery expression |
|---|---|---|
| `n_rows` | top-process records of the PC that day | `COUNT(*)` |
| `n_processes` | different processes listed | `COUNT(DISTINCT item)` |
| `n_categories` | different metric categories listed (the local copy has one: average CPU kernel time) | `COUNT(DISTINCT cat)` |
| `metric_max` | largest value among the listed processes (percent of CPU) | `MAX(m)` |
| `metric_mean` | mean value | `AVG(m)` |
| `metric_sum` | sum of the values | `SUM(m)` |
| `metric_top1 .. metric_top10` | value that day of the k-th largest process of the whole fleet (by total over the pulled days) | `SUM(IF(rk = k, m, 0))` |

  SQL (top processes; the other two differ only in the table, the base columns and the metric list):

```sql

CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64 AS (
  CASE
    WHEN v IS NULL THEN NULL
    WHEN LOWER(TRIM(v, ' \t\r\n')) IN ('', '[no results]', 'n/a', 'nan', 'no data', 'none', 'null') OR STARTS_WITH(LOWER(TRIM(v, ' \t\r\n')), 'not available') OR STRPOS(LOWER(TRIM(v, ' \t\r\n')), 'error') > 0 THEN NULL
    WHEN STARTS_WITH(LOWER(TRIM(v, ' \t\r\n')), 'less than') THEN SAFE_CAST(REGEXP_EXTRACT(TRIM(v, ' \t\r\n'), r'\d+(?:\.\d+)?') AS FLOAT64) / 2
    WHEN REGEXP_CONTAINS(TRIM(v, ' \t\r\n'), r'^\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?$')
      THEN (SAFE_CAST(REGEXP_EXTRACT(TRIM(v, ' \t\r\n'), r'^(\d+(?:\.\d+)?)\s*-') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT(TRIM(v, ' \t\r\n'), r'-\s*(\d+(?:\.\d+)?)$') AS FLOAT64)) / 2
    ELSE SAFE_CAST(REGEXP_EXTRACT(TRIM(v, ' \t\r\n'), r'\d+(?:\.\d+)?') AS FLOAT64) END);

WITH r AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, LOWER(TRIM(metric_category)) AS cat, LOWER(TRIM(process_name)) AS item, pv(metric) AS m FROM `<SOURCE_DATASET>.top_process_metric_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days)),
topn AS (
  SELECT item AS item, SUM(m) AS total, ROW_NUMBER() OVER (ORDER BY SUM(m) DESC, item) AS rk
  FROM r WHERE item IS NOT NULL GROUP BY item
  QUALIFY ROW_NUMBER() OVER (ORDER BY SUM(m) DESC, item) <= 10
),
rj AS (SELECT r.*, topn.rk FROM r LEFT JOIN topn ON r.item = topn.item),
agg AS (
  SELECT host, d,
    COUNT(*) AS n_rows,
    COUNT(DISTINCT item) AS n_processes,
    COUNT(DISTINCT cat) AS n_categories,
    MAX(m) AS metric_max,
    AVG(m) AS metric_mean,
    SUM(m) AS metric_sum,
    SUM(IF(rk = 1, m, 0)) AS metric_top1,
    SUM(IF(rk = 2, m, 0)) AS metric_top2,
    SUM(IF(rk = 3, m, 0)) AS metric_top3,
    SUM(IF(rk = 4, m, 0)) AS metric_top4,
    SUM(IF(rk = 5, m, 0)) AS metric_top5,
    SUM(IF(rk = 6, m, 0)) AS metric_top6,
    SUM(IF(rk = 7, m, 0)) AS metric_top7,
    SUM(IF(rk = 8, m, 0)) AS metric_top8,
    SUM(IF(rk = 9, m, 0)) AS metric_top9,
    SUM(IF(rk = 10, m, 0)) AS metric_top10
  FROM rj GROUP BY host, d
)
SELECT 'D' AS tag, host AS c1, d AS c2, TO_JSON_STRING(STRUCT(n_rows AS n_rows, n_processes AS n_processes, n_categories AS n_categories, metric_max AS metric_max, metric_mean AS metric_mean, metric_sum AS metric_sum, metric_top1 AS metric_top1, metric_top2 AS metric_top2, metric_top3 AS metric_top3, metric_top4 AS metric_top4, metric_top5 AS metric_top5, metric_top6 AS metric_top6, metric_top7 AS metric_top7, metric_top8 AS metric_top8, metric_top9 AS metric_top9, metric_top10 AS metric_top10)) AS c3 FROM agg
UNION ALL
SELECT 'T', CAST(rk AS STRING), item, CAST(total AS STRING) FROM topn
```

  Application performance (tail 24-27 Oct only; D3 `app_perf` holds the rest) - columns:

| column | meaning in plain words | BigQuery expression |
|---|---|---|
| `n_rows` | application metric records | `COUNT(*)` |
| `n_apps` | different applications | `COUNT(DISTINCT item)` |
| `crashes_sum` | application crashes that day | `SUM(IF(metric LIKE '%crash%', v, NULL))` |
| `crashes_max_app` | crashes of the application that crashed most | `MAX(IF(metric LIKE '%crash%', v, NULL))` |
| `cpu_max` | highest average CPU of an application | `MAX(IF(metric LIKE '%cpu%', v, NULL))` |
| `cpu_mean` | mean of the applications' average CPU | `AVG(IF(metric LIKE '%cpu%', v, NULL))` |
| `mem_max` | highest average memory of an application | `MAX(IF(metric LIKE '%memory%', v, NULL))` |
| `mem_mean` | mean of the applications' average memory | `AVG(IF(metric LIKE '%memory%', v, NULL))` |
| `crashes_top1 .. crashes_top10` | crashes that day of the k-th most crashing application of the whole fleet | `SUM(IF(rk = k, IF(metric LIKE '%crash%', v, 0), 0))` |

  and its SQL is the same with `base` = `SELECT <host> AS host, <day> AS d, LOWER(TRIM(application_name)) AS item, LOWER(TRIM(metric_name)) AS metric, pv(metric_value) AS v FROM <table> WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND <day> IN UNNEST(@days)`:

```sql
WITH r AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, LOWER(TRIM(application_name)) AS item, LOWER(TRIM(metric_name)) AS metric, pv(metric_value) AS v FROM `<SOURCE_DATASET>.application_performance_daily_summary` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days)),
topn AS (
  SELECT item AS item, SUM(IF(metric LIKE '%crash%', v, 0)) AS total, ROW_NUMBER() OVER (ORDER BY SUM(IF(metric LIKE '%crash%', v, 0)) DESC, item) AS rk
  FROM r WHERE item IS NOT NULL GROUP BY item
  QUALIFY ROW_NUMBER() OVER (ORDER BY SUM(IF(metric LIKE '%crash%', v, 0)) DESC, item) <= 10
),
rj AS (SELECT r.*, topn.rk FROM r LEFT JOIN topn ON r.item = topn.item),
agg AS (
  SELECT host, d,
    COUNT(*) AS n_rows,
    COUNT(DISTINCT item) AS n_apps,
    SUM(IF(metric LIKE '%crash ...
```

  Event details (tail 24-27 Oct only; D3 `events_daily` holds the rest) - columns:

| column | meaning in plain words | BigQuery expression |
|---|---|---|
| `n_rows` | detailed event records of the PC that day | `COUNT(*)` |
| `n_categories` | different event categories | `COUNT(DISTINCT item)` |
| `events_top1 .. events_top12` | records that day of the k-th most frequent event category of the whole fleet | `SUM(IF(rk = k, 1, 0))` |

* **system** (system events, 24-27 Oct only): exactly the local `fleet_agg` copy - `host, day, log_name, level, event_id, n` - with the October filter narrowed as `fleet_agg.py` of 23 Oct did; the message text is never selected:

```sql
SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS day, log_name, level, event_id, COUNT(*) AS n FROM `<SOURCE_DATASET>.system_events_daily_log` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days) AND level IN ('Critical', 'Error', 'Warning') AND (log_name IN ('System', 'Application') OR log_name LIKE '%Storage%' OR log_name LIKE '%Kernel%') AND ((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning')) OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error')) GROUP BY host, day, log_name, level, event_id
```

**GPU** has no raw copy; the columns proposed (numeric readings, adapter number and name, no time-period text): `computer_name, load_date, gpu_index` (which graphics adapter of the PC), `gpu_name` (its model), `avg_utilization, min_utilization, max_utilization` (percent of the adapter's load over the sampling period; numbers kept as text and parsed at the rebuild with the project rule) and `sample_count` (how many samples are behind the figures). Rows as the source has them, 24-27 Oct (D3 `gpu_daily` holds 16 Apr - 23 Oct).

**What is not pulled and why**: the per-PC-day counts of drivers and applications as `fleet_agg` has them for April-July (the history of job D / D2 holds the same facts by name); the 22-column device facts for 11 Apr - 26 Jul (D3 `device_extra` and the core readings hold the PC-days; the raw columns can be asked later by changing one line, 1.8 GB); the network adapter, GPU, application-performance, event and system-event April-July rows (D3 aggregates, whole fleet).

**Resume, manifest, hash check** (as C and D): one query per table; the rows are split by day while they stream; a file is written as `.partial`, decompressed, its SHA-256 compared with the hash of the plain stream, then renamed (a mismatch discards the file); `MANIFEST_wholefleet_E.csv` has one row per day file (rows, size, both hashes, scan cost split by row share, query job prefix, time); the job state keeps the query job id (a crashed run re-attaches to the finished job for free) and `tables/<t>/done`; a day with a finished file is not asked again; a table that does not fit (`size + spare 20 GB > free disk`), fails or needs approval is logged and the next table runs; order = expected value (Wi-Fi signal, application crashes, top processes, driver errors, DHCP, performance events, device facts, network adapter, GPU, application performance, event details, system events, then the 22-27 Oct tails of the three tables of job C).

### 5. Job D2, D-extension and the driver changes of 21-30 Jun (item 4)

**D2 (installed applications)** - `python -m ew.vpn session2 --only D2`, name `D2:installed_application_daily_detail`, scan approved by name (estimate 1,394 GB = $8.71 at the upper bound; the 22 Oct dry run of this table was 1,768 GB; the session cap is 6,000 GB). Range **2026-04-11 .. 2026-10-27** as asked (the overlap with the local fleet_names pull 28 Jul - 21 Oct is kept on purpose: it lets the rebuild compare the pulled presence and changes with the local ones); one snapshot date, **2026-04-13**; the weekly presence of the top-100 names, the daily version changes and (tag N) the PCs and name rows per day. The top-100 names are **fixed to those of the local pull** (`data/incoming/fleet_names/apps_top_names.json`, the top-100 of the training weeks W31-W39), passed as the parameter `@names`, so that a rank means the same name in the local and in the pulled files. The B3 decision is not consulted (it came from a skipped query). Output `data/raw/orion/backfill_vpn2/installed_application_daily_detail/{presence,changes,snapshots,daily_counts}.jsonl.gz`.

```sql

WITH base AS (
  SELECT
    LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host,
    SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    application_name AS name,
    IFNULL(application_version, '') AS ver
  FROM `<SOURCE_DATASET>.installed_application_daily_detail`
  WHERE load_date BETWEEN '2026-04-11' AND '2026-10-27'
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
    AND application_name IS NOT NULL AND TRIM(application_name) != ''
),
day_ver AS (
  SELECT host, d, name, MAX(ver) AS ver
  FROM base GROUP BY host, d, name
),
with_wk AS (
  SELECT *, FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', d)) AS wk
  FROM day_ver
),
top100 AS (SELECT n AS name, CAST(NULL AS INT64) AS n_pcs, off + 1 AS rk FROM UNNEST(@names) AS n WITH OFFSET off),
pres AS (
  SELECT w.host, w.wk,
    STRING_AGG(DISTINCT CAST(t.rk AS STRING)) AS ranks
  FROM with_wk w
  JOIN top100 t ON w.name = t.name
  WHERE w.wk IS NOT NULL
  GROUP BY w.host, w.wk
),
chg_raw AS (
  SELECT host, d, name, ver,
    LAG(ver) OVER (PARTITION BY host, name ORDER BY d) AS prev_ver,
    LAG(d) OVER (PARTITION BY host, name ORDER BY d) AS prev_d
  FROM day_ver
),
chg AS (
  SELECT host, d, STRING_AGG(name, '|' ORDER BY name) AS changed
  FROM chg_raw
  WHERE prev_ver IS NOT NULL
    AND ver != prev_ver
    AND DATE_DIFF(SAFE.PARSE_DATE('%Y-%m-%d', d),
                  SAFE.PARSE_DATE('%Y-%m-%d', prev_d), DAY) = 1
  GROUP BY host, d
),
pop AS (
  SELECT name, ver
  FROM day_ver
  GROUP BY name, ver
  HAVING COUNT(DISTINCT host) >= 100
),
snap AS (
  SELECT dv.host, dv.d AS snap_date, dv.name, dv.ver
  FROM day_ver dv
  JOIN pop ON dv.name = pop.name AND dv.ver = pop.ver
  WHERE dv.d IN ('2026-04-13')
)
SELECT 'T' AS tag, CAST(rk AS STRING) AS c1, name AS c2,
       CAST(n_pcs AS STRING) AS c3, '' AS c4
FROM top100
UNION ALL
SELECT 'P', host, wk, ranks, '' FROM pres
UNION ALL
SELECT 'C', host, d, changed, '' FROM chg
UNION ALL
SELECT 'S', host, snap_date, name, ver FROM snap
UNION ALL
SELECT 'N', d, CAST(COUNT(DISTINCT host) AS STRING), CAST(COUNT(*) AS STRING), '' FROM day_ver GROUP BY d
```

If BigQuery answers 'resources exceeded' for the 200-day window, the same job can be run for two ranges by editing `d2.ranges` (the query takes several ranges in one scan; changes need two consecutive days inside one range).

**D-extension (drivers)**: the local driver history already covers the whole fleet from 28 Jul to 21 Oct (fleet_names weekly presence 97.7-98.2% of the source's PCs in W31-W43; session 1 added 11 Apr - 26 Jul), so the extension is only **21 - 27 Oct** (one day of overlap so the first change of 22 Oct is found), no snapshot, the same fixed names (`drivers_top_names.json`), name `Dx:device_drivers_daily_detail`, scan 109 GB (the session-1 D scan; 3.7 GB if the days asked prune it). Same query as D2 with the table `device_drivers_daily_detail`, `driver_name`, `driver_version` and the range [2026-10-21, 2026-10-27].

**The low-change period 21-30 Jun in the pulled driver changes** (`docs/build_log/VPN2_DRIVER_CHANGES_CHECK.csv`, all days 12 Apr - 26 Jul). PCs with a driver change per day, against the PCs that reported the performance summary the same day in the same source (the session-1 back-fill, 331-334 thousand PCs a day, flat throughout) - lowest and highest around the period:

| day | weekday | PCs with a driver change | names changed per changed PC | PCs reporting performance summary (same source, same days) | driver-change PCs per 1000 reporting PCs |
|---|---|---|---|---|---|
| 2026-06-17 | Wed | 13799 | 2.79 | 332802 | 41.5 |
| 2026-06-18 | Thu | 19151 | 3.4 | 333057 | 57.5 |
| 2026-06-19 | Fri | 18064 | 3.36 | 333190 | 54.2 |
| 2026-06-20 | Sat | 3512 | 2.76 | 333030 | 10.5 |
| 2026-06-21 | Sun | 857 | 2.49 | 332556 | 2.6 |
| 2026-06-22 | Mon | 779 | 2.74 | 331537 | 2.3 |
| 2026-06-23 | Tue | 1975 | 2.59 | 332202 | 5.9 |
| 2026-06-24 | Wed | 1844 | 2.77 | 332923 | 5.5 |
| 2026-06-25 | Thu | 1213 | 2.59 | 333338 | 3.6 |
| 2026-06-26 | Fri | 1451 | 2.37 | 333953 | 4.3 |
| 2026-06-27 | Sat | 2069 | 2.45 | 333840 | 6.2 |
| 2026-06-28 | Sun | 1496 | 2.28 | 333669 | 4.5 |
| 2026-06-29 | Mon | 867 | 2.75 | 333261 | 2.6 |
| 2026-06-30 | Tue | 2562 | 2.64 | 334124 | 7.7 |
| 2026-07-01 | Wed | 13400 | 2.79 | 334576 | 40.1 |
| 2026-07-02 | Thu | 13212 | 2.56 | 334503 | 39.5 |
| 2026-07-03 | Fri | 6569 | 2.1 | 334246 | 19.7 |

* The weekly presence table of the same pull is flat: 298,462 PCs in W25, 299,612 in W26, 299,532 in W27 (every PC of the fleet reports in every one of those weeks), and the other tables of the same source (performance summary 331-334 thousand PCs a day, hygiene checks about 296-298 thousand) have no dip on those days. So it is **not a gap of the whole source or of the fleet reporting**.
* The fall is abrupt on both sides: from 57 changed PCs per 1000 on Thu 18 Jun and 10 per 1000 on Sat 20 Jun to **2.3-7.7 per 1000 on 21-30 Jun** (median 4.4, against 34 for the other days), and back to **40 per 1000 on Wed 1 Jul** (13,400 PCs, a normal Wednesday; 53,518 on Thu 16 Jul is the highest day of the pull). The names changed per changed PC stay at 2.3-2.8 (usual 2.5), so the changes that did happen look like the usual ones. The window ends on the quarter's last day.
* What it can be: (1) a real freeze of driver updates (a change freeze before 1 Jul), (2) the driver table was loaded for fewer PCs or with carried-over rows on those days (a gap in this table only), or (3) the source kept earlier values. The local data cannot separate (1) from (2)/(3): the presence is weekly and the changes need two consecutive days. **It does not look like a source gap of the fleet, but a gap of the driver table itself is not excluded.** Job **G** settles it with counts only (`G:driver_daily_pcs`, scan 245 GB at the upper bound, approved by name): PCs, rows and (PC, driver) pairs per day of the driver table, 8 Jun - 10 Jul. If PCs per day stay at the usual level and the pairs per day stay flat, the table was loaded as usual and the fall is a real freeze; if they drop, it is a gap and the changes of 21-30 Jun should not be used.

```sql
SELECT SUBSTR(CAST(load_date AS STRING), 1, 10) AS day, COUNT(DISTINCT LOWER(SPLIT(computer_name, '.')[OFFSET(0)])) AS pcs, COUNT(*) AS name_rows, COUNT(DISTINCT CONCAT(LOWER(SPLIT(computer_name, '.')[OFFSET(0)]), '|', IFNULL(driver_name, ''))) AS pc_names FROM `<SOURCE_DATASET>.device_drivers_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi GROUP BY day ORDER BY day
```

### 6. Job F: the user-to-PC map as hashes (item 5) - `src/ew/vpn/users.py`, `src/ew/vpn/rebuild_users.py`

* **Pull** (`python -m ew.vpn session2 --only F`, query `F:users`, about 5 GB scan, $0.03): `device_daily_detail`, 2026-01-31 .. 2026-10-27, per PC and day `ad_primary_user` and `last_logged_in_user`, lower-cased and trimmed, **only the change rows**: the first day of the PC and every day on which either value differs from the day before (about 24 M rows, about 0.84 GB; B4: 4.5 M and 3.3 M changes per 90 days). **No user name is read from BigQuery or written to disk**: the values are replaced inside BigQuery by `hex(sha256(salt || value))[:16]` (columns `primary`, `last`) and by the same hash of the **key form** (`primary_key`, `last_key`: the text after the last backslash and before the first `@`, so an id, an e-mail address and DOMAIN\id of the same person give the same key). Output `data/raw/orion/backfill_vpn2/users/<ISO week>.csv.gz` (`host,day,primary,primary_key,last,last_key`; empty = no user) and `_format_profile.csv` (counts only: rows, filled, with '@', with a backslash, with a space, mean length, distinct values, for each column - to compare the two sides' formats).
* **Salt**: the project's step-0 salt, loaded the way `docs/eda/orion/scripts/common.py` loads it: the environment variable `ORION_STEP0_SALT` holds the **path** of the salt file, the file is read and stripped; it is sent to BigQuery as the query parameter `@salt`; it is never printed, logged, stored or put in an error text (the test searches every file the job writes for it). Without the variable job F is skipped with a message that names neither the path nor the salt, and the other jobs run. **Point for your decision: a query parameter is part of the job record in BigQuery's job history, which the project's administrators can read; if that is not acceptable, the alternative is to hash with a salt kept only on this machine (the map would then hold the values, which is what you ruled out), or to run the hash with a per-session secret that is not the step-0 salt (the local check would then need that secret).**

```sql

WITH base AS (
  SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    NULLIF(LOWER(TRIM(ad_primary_user)), '') AS p, NULLIF(LOWER(TRIM(last_logged_in_user)), '') AS l
  FROM `<SOURCE_DATASET>.device_daily_detail`
  WHERE load_date >= @from_day AND load_date < @to_next
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
),
day_u AS (SELECT host, d, MAX(p) AS p, MAX(l) AS l FROM base GROUP BY host, d),
chg AS (
  SELECT host, d, p, l, LAG(p) OVER w AS pp, LAG(l) OVER w AS pl, ROW_NUMBER() OVER w AS rn
  FROM day_u WINDOW w AS (PARTITION BY host ORDER BY d)
)
SELECT 'U' AS tag, host AS c1, d AS c2,
  CONCAT(IFNULL(SUBSTR(TO_HEX(SHA256(CONCAT(@salt, p))), 1, 16), ''), ',', IFNULL(SUBSTR(TO_HEX(SHA256(CONCAT(@salt, NULLIF(TRIM(REGEXP_EXTRACT(p, r'^(?:.*\\)?([^\\@]*)')), '')))), 1, 16), ''), ',', IFNULL(SUBSTR(TO_HEX(SHA256(CONCAT(@salt, l))), 1, 16), ''), ',', IFNULL(SUBSTR(TO_HEX(SHA256(CONCAT(@salt, NULLIF(TRIM(REGEXP_EXTRACT(l, r'^(?:.*\\)?([^\\@]*)')), '')))), 1, 16), '')) AS c3
FROM chg WHERE rn = 1 OR IFNULL(p, '') != IFNULL(pp, '') OR IFNULL(l, '') != IFNULL(pl, '')
UNION ALL
SELECT 'F', 'primary', CAST(COUNT(*) AS STRING), TO_JSON_STRING(STRUCT(COUNTIF(p IS NOT NULL) AS n_filled, COUNTIF(p LIKE '%@%') AS n_at, COUNTIF(STRPOS(p, '\\') > 0) AS n_backslash, COUNTIF(p LIKE '% %') AS n_space, AVG(LENGTH(p)) AS mean_length, COUNT(DISTINCT p) AS n_distinct)) FROM day_u
UNION ALL
SELECT 'F', 'last', CAST(COUNT(*) AS STRING), TO_JSON_STRING(STRUCT(COUNTIF(l IS NOT NULL) AS n_filled, COUNTIF(l LIKE '%@%') AS n_at, COUNTIF(STRPOS(l, '\\') > 0) AS n_backslash, COUNTIF(l LIKE '% %') AS n_space, AVG(LENGTH(l)) AS mean_length, COUNT(DISTINCT l) AS n_distinct)) FROM day_u
```

* **The local check** (written, NOT run; `python -m ew.vpn rebuild-users`, after session 2, no network): for the tickets that rules 1-3 of `ew.cases.link` already tie to a PC (`link_v5` = full name, short name or serial; the PC is `pc_key_v5`), it hashes each ticket's `caller_id` the same way (value and key form) and measures how often the caller is the primary user, or the last logged-in user, **of that PC on the day the ticket was opened** (the PC's latest change row on or before that day; the value holds until the PC's next change row or the end of the pull). Reported (`docs/build_log/USERS_LINK_CHECK.md` / `.csv`; counts and percentages only): tickets used; the match rate for the primary user and for the last user, as whole values and as key forms, and for either; by link rule and by month of the ticket; the **chance level** (the same tickets with their PC drawn at random among the tickets of the same ISO week, seed 7); for the tickets tied by rules 1-3 and for all other tickets, **how many PCs the caller is the primary user of on that day (0, 1, 2, 3 or more)** - counts only, **no ticket is linked by this step**; and the format of the two sides (caller values against the map's profile). Tests with made-up data give the expected rates.

### 7. Sizes and order of every job (item 6), caps and dollars

Free disk: the 10b summary ended at 29.0 GB; **measured today 22.8-24.4 GB** (it moves as other processes use the disk); the scratch folder of this session holds **11 GB** of intermediates of the earlier tasks (`.../scratchpad/orion/daily` 9.7 GB, `.../samples` 0.9 GB), which I did not delete: deleting them would bring the free disk to about 35 GB. The disk guard is 15.5 GB (every job stops there) and the spare is 20 GB (a table is started only if its size + 20 GB fits in the free disk).

Order of the session, by cost and value (`python -m ew.vpn dry-run2 [--free-gb N]` prints this table; 'scan' = upper bound, the whole table; 'pruned' = if the days asked shrink the scan as the 10b scans did; 'disk left' follows the run order; the pull date is assumed 30 Oct):

**At the 29.0 GB of the end of session 1 - everything fits:**

```
DRY RUN OF SESSION 2, no network. Pull date assumed 2026-10-30; free disk 29.0 GB; disk floor 15.5 GB; spare 20 GB (a job runs only if its size + the spare fits)
job                                                                                             rows  disk GB   scan GB   pruned $ (upper)           time  disk left
A tickets: the partial day 2026-10-28 again and the days to the pull date                     42,726     0.03       0.0      0.0      0.00 3 min to 5 min    29.0
B2 re-run (9 queries: the load-time columns of two tables)                                       126     0.00       0.0      0.0      0.00 3 min to 18 min    29.0
F user-to-PC map (hashes made in BigQuery; change rows)                                   24,000,000     0.84       5.2      5.2      0.03 4 min to 14 min    28.1
G driver PCs per day 8 Jun - 10 Jul (counts)                                                      33     0.00     245.0     38.9      1.53 18 min to 1.0 h    28.1
E wireless_network_daily_detail (raw, 113 days)                                           34,067,593     0.33       4.3      2.3      0.03 5 min to 15 min    27.8
E application_crash_daily_log (raw, 113 days)                                             42,066,698     0.56       8.0      4.4      0.05 6 min to 16 min    27.2
E top_process_metric_daily_detail (aggregate, 200 days)                                   76,000,000     1.70      23.4     22.5      0.15 10 min to 22 min    25.5
E device_driver_errors_daily_detail (raw, 113 days)                                       40,692,608     0.64      10.8      5.9      0.07 6 min to 16 min    24.9
E dhcp_interface_daily_detail (raw, 113 days)                                             37,244,773     0.61       7.7      4.2      0.05 6 min to 16 min    24.3
E device_performance_event_daily_summary (raw, 113 days)                                  71,529,636     0.82       8.8      4.8      0.06 10 min to 21 min    23.5
E device_daily_detail (raw, 4 days)                                                        1,354,835     0.06      51.9      1.0      0.32 1 min to 10 min    23.4
E network_adapter_daily_detail (raw, 4 days)                                               5,252,695     0.07      48.2      0.9      0.30 2 min to 11 min    23.3
E gpu_utilization_daily_detail (raw, 4 days)                                               1,824,000     0.03       5.1      0.1      0.03 1 min to 10 min    23.3
E application_performance_daily_summary (aggregate, 4 days)                                1,520,000     0.04     170.9      3.3      1.07 20 min to 1.0 h    23.3
E event_details_daily_log (aggregate, 4 days)                                              1,520,000     0.03     220.2      4.2      1.38 20 min to 1.0 h    23.3
E system_events_daily_log (system, 4 days)                                                   825,266     0.00     775.1     14.9      4.84 20 min to 1.0 h    23.3
E battery_daily_detail (raw, 6 days)                                                       2,033,044     0.04       9.7      0.3      0.06 1 min to 10 min    23.2
E hygiene_checks_daily_summary (raw, 6 days)                                               5,426,544     0.06      38.6      1.1      0.24 2 min to 11 min    23.2
E device_performance_daily_summary (raw, 4 days)                                           1,354,849     0.03       8.8      0.2      0.06 1 min to 10 min    23.1
Dx driver history 21-27 Oct (7 days, 0 snapshot date)                                        485,146     0.01     109.2      3.7      0.68 20 min to 1.0 h    23.1
D2 installed-application history (200 days, 1 snapshot date)                              73,965,063     1.48    1394.1   1340.4      8.71 29 min to 1.2 h    21.6

TOTAL of the jobs that fit: disk 7.36 GB, scan 3,145 GB = $19.66 (if the days asked prune the scan: 1,458 GB = $9.11), time 3.2 h to 9.6 h; session cap 6000 GB; free disk after 21.6 GB; everything fits
network   0 connection attempts during this dry run
```

**At today's measured disk (24.0 GB) - three E tables and D2 do not fit:**

```
DRY RUN OF SESSION 2, no network. Pull date assumed 2026-10-30; free disk 24.0 GB; disk floor 15.5 GB; spare 20 GB (a job runs only if its size + the spare fits)
job                                                                                             rows  disk GB   scan GB   pruned $ (upper)           time  disk left
A tickets: the partial day 2026-10-28 again and the days to the pull date                     42,726     0.03       0.0      0.0      0.00 3 min to 5 min    24.0
B2 re-run (9 queries: the load-time columns of two tables)                                       126     0.00       0.0      0.0      0.00 3 min to 18 min    24.0
F user-to-PC map (hashes made in BigQuery; change rows)                                   24,000,000     0.84       5.2      5.2      0.03 4 min to 14 min    23.2
G driver PCs per day 8 Jun - 10 Jul (counts)                                                      33     0.00     245.0     38.9      1.53 18 min to 1.0 h    23.2
E wireless_network_daily_detail (raw, 113 days)                                           34,067,593     0.33       4.3      2.3      0.03 5 min to 15 min    22.8
E application_crash_daily_log (raw, 113 days)                                             42,066,698     0.56       8.0      4.4      0.05 6 min to 16 min    22.3
E top_process_metric_daily_detail (aggregate, 200 days)                                   76,000,000     1.70      23.4     22.5      0.15 10 min to 22 min    20.6
E device_driver_errors_daily_detail (raw, 113 days)                                       40,692,608     0.64      10.8      5.9      0.07 6 min to 16 min    20.6  does not fit
E dhcp_interface_daily_detail (raw, 113 days)                                             37,244,773     0.61       7.7      4.2      0.05 6 min to 16 min    20.6  does not fit
E device_performance_event_daily_summary (raw, 113 days)                                  71,529,636     0.82       8.8      4.8      0.06 10 min to 21 min    20.6  does not fit
E device_daily_detail (raw, 4 days)                                                        1,354,835     0.06      51.9      1.0      0.32 1 min to 10 min    20.5
E network_adapter_daily_detail (raw, 4 days)                                               5,252,695     0.07      48.2      0.9      0.30 2 min to 11 min    20.5
E gpu_utilization_daily_detail (raw, 4 days)                                               1,824,000     0.03       5.1      0.1      0.03 1 min to 10 min    20.4
E application_performance_daily_summary (aggregate, 4 days)                                1,520,000     0.04     170.9      3.3      1.07 20 min to 1.0 h    20.4
E event_details_daily_log (aggregate, 4 days)                                              1,520,000     0.03     220.2      4.2      1.38 20 min to 1.0 h    20.4
E system_events_daily_log (system, 4 days)                                                   825,266     0.00     775.1     14.9      4.84 20 min to 1.0 h    20.4
E battery_daily_detail (raw, 6 days)                                                       2,033,044     0.04       9.7      0.3      0.06 1 min to 10 min    20.3
E hygiene_checks_daily_summary (raw, 6 days)                                               5,426,544     0.06      38.6      1.1      0.24 2 min to 11 min    20.3
E device_performance_daily_summary (raw, 4 days)                                           1,354,849     0.03       8.8      0.2      0.06 1 min to 10 min    20.2
Dx driver history 21-27 Oct (7 days, 0 snapshot date)                                        485,146     0.01     109.2      3.7      0.68 20 min to 1.0 h    20.2
D2 installed-application history (200 days, 1 snapshot date)                              73,965,063     1.48    1394.1   1340.4      8.71 29 min to 1.2 h    20.2  does not fit

TOTAL of the jobs that fit: disk 3.81 GB, scan 1,724 GB = $10.77 (if the days asked prune the scan: 103 GB = $0.64), time 2.3 h to 7.5 h; session cap 6000 GB; free disk after 20.2 GB; some jobs do not fit at this disk
network   0 connection attempts during this dry run
```

* **What does not fit at 24.0 GB**: `device_driver_errors_daily_detail` (0.64 GB), `dhcp_interface_daily_detail` (0.61 GB), `device_performance_event_daily_summary` (0.82 GB), `hygiene_checks_daily_summary` tail (0.06 GB) and **D2** (1.48 GB). The order is by value (Wi-Fi signal, application crashes, top processes first), so the first three E tables and everything small run; the loop does not stop at the first table that does not fit, so the smaller tails after them still run. **Disk needed to run everything: 7.4 GB + 20 GB spare = 27.4 GB free before the session** (3.4 GB more than today; 2.4 GB more would run all but D2). Alternatives: free the scratch folder (11 GB), or lower `spare_gb` from 20 to 17 (the 15.5 GB guard still applies).
* **Dollars**: upper bound 3,145 GB = **$19.66** (if the days asked prune the scan: 1,458 GB = $9.11); D2 alone is $8.71 of it; session 1 cost $3.10. **New caps**: session cap 6,000 GB (=$37.50) in the `session2` block (was 3,500 GB); per-query cap 200 GB (unchanged); approved by name: D2, E system events, E event details, E application performance, G. No other query is above 200 GB in the estimate. The cap is checked before every query; `maximum_bytes_billed` of each query is its dry run + 10%.
* **Time**: 3.2 h to 9.6 h in all (ranges from the rows per second of the earlier pulls; D2 and the three big E tail scans are the long ones, 20-70 minutes each); A 3-5 min (the partial day 28 Oct again, 29 and 30 Oct); B2 3-18 min.
* **Estimates**: the scan estimate scales the 10b dry run of each table's B3 query (load_date and computer_name only, 1 Apr - 25 Oct) by the bytes per row of the columns read (measured on the local copy); the output size is the local bytes per row of the same table; aggregates 8 + 0.9 bytes per column and row (calibrated on the D3 aggregates: 6-14 bytes per row). The session's dry runs are logged in `logs/vpn2/query_log.csv`.

### 8. Rebuild scripts and tests (item 7)

* `python -m ew.vpn rebuild-orion` now also: joins the E raw day files by week (`data/features/backfill_vpn2_raw/<table>/<week>/backfill_vpn2.jsonl.gz`) and builds battery / hygiene with the add-on builders, the performance summary and the device table (the five numeric columns) as per-PC-day tables; turns the E aggregate CSV days into `data/features/backfill_vpn2_tables/<table>/<week>.parquet` (pc_key, date, day, the numeric columns); turns the D2 and D-extension files into `{apps,drivers_ext}_{presence,changes,snapshots,daily_counts}.parquet`; and runs the **coverage and availability check on every new table** (weekly PCs against the fleet; for each Saturday W22-W36 the share of PCs with data among the PCs that get a ticket of the 8 issues in the next 14 days against matched healthy PCs, 50 per case, seed 7; a gap above 2 points = not neutral). Nothing from W37 on is read. Smoke-tested once with a made-up table built from the real PC keys (numbers discarded).
* `python -m ew.vpn rebuild-users`: section 6.
* Tests (all with made-up data, no network): `tests/unit/test_vpn_session2.py`, 23 tests - settings of session 2, E SQL (aggregate, system, G), modes, missing days, E pulls three modes / splits by day / resume / a failing table does not stop the next / a table that does not fit is skipped with the reason, the history query options, D2 and D-extension (fixed names in rank order, parts written, does-not-fit), F (hash equals sha256, key forms, SQL has the salt only as a parameter, no salt in any file or error text, skip without the variable), the user-link check (rates, by rule, chance, per-caller counts, no name in the output), the rebuild tables, the coverage tables, the local scan and the missing-days rule, dry run (0 connections), preflight, the job list. Results at the end of this step are in section 10.

### 9. The single command for session 2 (item 8)

```
cd <project>
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn session2 2>&1 | tee -a logs/vpn2/session_$(date +%Y%m%d).log
```

(`logs/vpn2/` exists; `mkdir -p logs/vpn2` is harmless.) **Preflight - the same as 10b plus the salt**: (1) the VPN connected; (2) the ServiceNow headers: `ORION_SNOW_HEADERS` set in the shell, or the secret file named in `servicenow.yaml` present (`test -f .secrets/snow_headers.json && echo present` checks it without opening it); (3) Google application default credentials (`.venv/bin/python -c "import google.auth; google.auth.default(); print('credentials found')"`); (4) **for job F: `export ORION_STEP0_SALT=<path of the step-0 salt file>`** in the same shell (without it F is skipped, the rest runs); (5) at least 27.4 GB free to run everything (the run stops itself at 15.5 GB; see section 7); (6) the machine awake (`caffeinate` is in the command). The command checks that (2) exists, that the config files and the Google libraries are there, (4) and the disk first, and stops with a list before it starts anything if (2), the config files, the libraries or the disk are not right; (3) is not checked by the command (the first BigQuery query fails with a clear message and the job is logged as failed). Jobs: `--only A,B2,F,G,E,Dx,D2` runs some of them.

**Order**: A (tickets: the partial day 28 Oct again - the old file moves to `_superseded/` - and the days to now), B2 (the nine load-time queries; B1, B3-B5 are done and skipped), F, G, E (tables in the order of section 7), Dx, D2 (last: the largest scan). A failing job is logged and the next one runs; every job is resumable (run the same command again).

**Expected time** 3.2 to 9.6 hours at the assumed sizes (section 7), most of it BigQuery scans that run on the server; cost $9 to $20.

**What the log shows at the end** (also `logs/vpn2/SUMMARY_<time>.txt`; per-job logs `logs/vpn2/<job>_<time>.log`; every dry run and billed query in `logs/vpn2/query_log.csv`; job states in `logs/vpn2/status.json`; BigQuery budget `logs/vpn2/bq_budget.json`):

```
===== job A ===== ... one line per day pulled ('2026-10-28: rows of API total', FAILED lines for days that failed)
===== job B2 ===== ... one dry run line per candidate column, 'finished: done [...]'
===== job F ===== ... 'users: n change rows in w weeks; free x GB'   (or the STOP line if the salt variable is missing)
===== job G ===== ... one dry run line, then the CSV is written
===== job E ===== ... per table: dry run (GB scanned, $), 'table: n rows on d of N days asked; free x GB' or 'does not fit: ...'
===== job Dx / D2 ===== ... 'table: n rows; free x GB'

VPN SESSION 2 SUMMARY
job            state      files          rows       GB  detail
tickets        done          ..      ...            ..
checks         done           ..                       done ['B1','B2','B3','B4','B5']; failed none
users_F        done          ..                       
check_G        done
wholefleet_E   done / failed ..                       pulled [...]; skipped {table: reason}; failed {...}
backfill_Dext  done
backfill_D2    done
BigQuery billed this session: n GB = $n (cap 6000 GB)
free disk n GB (floor 15.5 GB, spare 20 GB)
next, no network: python -m ew.vpn rebuild-tickets | rebuild-orion | rebuild-users
```

Exit code 0 when no job failed (a skipped job is not a failure), 1 otherwise, 2 if the preflight stops it. After the pulls, no network: `rebuild-tickets`, `rebuild-orion`, `rebuild-users`; the G file is `data/raw/orion/backfill_vpn2/_checks/G_driver_daily_pcs.csv`.

### 10. Open points for you, and the results of the tests

1. **Disk**: 24.0 GB free today against 27.4 GB needed for everything (section 7); free 3.4 GB (the 11 GB scratch folder is the easy source), or run as is (D2 and three E tables are then skipped with the reason and can be run later with the same command), or lower `spare_gb`.
2. **The salt in the BigQuery job history** (section 6): confirm that is acceptable.
3. **E modes**: raw copy where the local copy has about one row per PC-day, BigQuery aggregates for top processes (whole range), application performance and event details (tails). If you prefer top processes as a raw copy (the local columns, 2.87 GB for the 113 missing days) it is one line in `wholefleet.SPECS`.
4. **D2 range** is the whole 11 Apr - 27 Oct as asked; the overlap with the local pull is deliberate. **D-extension** is only 21-27 Oct because the local history already covers the whole fleet to 21 Oct.
5. **Scan pruning**: the 10b scans shrank with the days asked, so the real scans may be well under the upper bounds; the budget uses the upper bounds.
6. The driver-table gap question (21-30 Jun) is answered by G only.

**Tests at the end of step 10c**: `tests/unit/test_vpn_pull.py` (29) + `tests/unit/test_vpn_session2.py` (23) + `test_code_rules.py` + `test_layout.py` + `test_privacy_scan.py` + `test_docs_catalog.py`: **635 passed** (the unused imports of the new modules were removed, so `unused_imports_older_modules.csv` is unchanged). The whole `tests/unit` folder (8 min 26 s): 1,514 passed, 13 skipped, **115 failed and 21 errors, none in a vpn, code-rules, layout, privacy or catalog test**: they are in the modules that read the locked weeks (`LockedWeeksError: week(s) W37-W39 ... unreadable until freeze.marker exists`, test_cases_frame, test_addon_tables, test_predictor_contests, test_event_lookup, test_kg ...) and in the studies / parameter files (`KeyError: 'issue_b'`, test_docs_studies, test_docs_command, test_parameter_inventory). Their tracebacks do not touch `ew.vpn`; I did not run the folder before this step's edits (no git), so I cannot show a before / after, and I did not change any of those modules.


## Step 10c2 (28 Oct 2026): preparation of session 2 - disk, job F without hashing, dry run; no network

No connection was made (the dry runs count 0 attempts), `.secrets/` was not opened, listed or copied, no git command was run, nothing in `_archive/`, `data/`, `results/` or `.secrets/` was changed. No user name, PC name, serial or ticket number is in this section. This step only appends to this file; the earlier sections (for example section 6 of step 10c, which describes the salted hashes) are not edited and **are superseded by item 2 below**.

Two things that did not go as planned (logged because every action is logged):
* While checking what the older scratch folders hold, one of my shell commands - a listing of the step-0 scratch folder, which may contain the salt file, in the same command as a count of the entries of `.secrets/` - was **blocked by the permission classifier before it ran**. Nothing of it was executed: nothing was listed or counted. I did not retry it or look for another way round. A `.secrets/` entry count should not have been in any command of this step. The step-0 scratch folder is therefore **not inspected and not touched**.
* No git command was run. The status snapshot given at the start of the session shows `.gitignore` as deleted in the working tree, and a plain `ls` confirms there is no `.gitignore` in the project root now: see "Points for your decision" at the end.

### 1. Disk (item 1)

**Free disk before: 22.36 GB** (28 Oct, 15:41). Needed before session 2: **27.4 GB** (7.36 GB of jobs + 20 GB spare; step 10c section 7).

**What I listed** (all session scratchpads of the project's temp area; sizes from `du`; "newest" = the newest file date inside; ids are the first 8 characters of the session folder):

| folder | size | newest | what made it | decision |
|---|---|---|---|---|
| `babe3cfe.../orion/daily` | 10.45 GB (9.73 GiB), 41 parquet files | 27 Oct 22:18 | daily per-PC extracts of 41 tables (stores, D3 aggregates, raw tables) from `docs/eda/orion/scripts/11_store_tables.py` and `12_raw_tables.py`, for the Orion EDA | **deleted** |
| `babe3cfe.../orion/samples` | 0.94 GB (0.87 GiB), 41 parquet files | 27 Oct 22:18 | the 1-in-20 PC samples of the same 41 tables, same two scripts | **deleted** |
| `babe3cfe.../orion/parts` | 5 MB, 41 folders | 27 Oct 22:18 | per-table result parts (column statistics, correlations) that `19_assemble.py` turns into the files of `docs/eda/orion/` | **kept**: small; the only copy of the parts |
| `babe3cfe.../orion/registry_groups.parquet` | 14 MB | 27 Oct 21:38 | registry: PC key to host and group (`10_registry_and_0c.py`): a key map | **kept** (key map) |
| `babe3cfe.../orion/cat_neutral_strata.csv`, `cat_verdict.csv` | 0.27 MB | 27 Oct 23:23 | results of `95_cat_columns_check.py` | **kept** |
| `babe3cfe.../orion/duck_tmp` | empty | - | DuckDB temp folder | left (empty) |
| `babe3cfe.../issues/P.parquet`, `ticket_pc.parquet` | 29 MB | 27 Oct 20:44 | population written by `docs/eda/issues/scripts/02_funnel_and_population.py`; **`P.parquet` is the `ORION_ISSUES_P` input of the EDA scripts** | **kept** |
| `babe3cfe...` other files (`L1_full.parquet` 85 MB, `rules_per_ticket.parquet` 26 MB, logs, drafts) | 0.15 GB with the above | 27-28 Oct | earlier tasks and this session's drafts, not EDA | kept |
| `5055466a.../cov_battery_daily_detail.parquet`, `cov_hygiene_checks_daily_summary.parquet` | 0.50 + 0.45 GB | 27 Oct 02:56 | coverage scratch of the battery / hygiene back-fill check, not the Orion EDA | not touched (0.95 GB more is available here if needed) |
| `1e774b68.../de` | 0.55 GB | 26 Oct | detector scratch of an earlier task, not the EDA | not touched |
| `38f71ade.../step0_tmp` | 2.98 GB | 27 Oct 19:06 (folder date) | step-0 intermediates; may hold salt / key-map files | **not touched, not opened** |
| all other scratchpad folders | 0 | - | empty | - |

**Checks before deleting `daily` and `samples`:**
* `grep` of `src/`, `configs/`, `tests/`, `app/`, `Makefile` for `ORION_EDA_SCRATCH`, `ORION_ISSUES_P`, the temp-area path, `scratchpad`, `orion/daily` and `/daily/`: **no match**. In the whole project only `docs/eda/orion/scripts/common.py`, `95_cat_columns_check.py` and `cases.py` name `ORION_EDA_SCRATCH` (the EDA scripts).
* Issue B: the build log (`ISSUE_B*.md`) and `results/issue_b/**` name no scratch path; `src/ew/issue_b/` reads no environment variable and no temp path; the frame inputs (`results/issue_b/frame/inputs_table.csv`: 117 core readings from `fleet/telemetry`, 42 from `d3_events`, 105 from `d3_system_events`) come from `data/store`; the population is rebuilt from the stores (ISSUE_B.md); `frame.json` holds no scratch path. The only link to the Orion EDA is the KEEP list `docs/eda/orion/INPUT_COLUMNS.csv`, which is in the repository. **No code and no Issue B result reads or was built from the deleted folders.**
* All 82 files were regular files: no symbolic links, no hard links into `data/`.
* Running processes: no python or duckdb process of the project was running (`ps`); `lsof +D` on the EDA scratch folder listed nothing open.
* Everything the EDA produced is in `docs/eda/orion/` (the `0*`-`9*` CSV files, `CAT_COLUMNS_CHECK`, `INPUT_COLUMNS`, `SUMMARY.md`, `charts/`, `run.log`).

**Deleted, exactly** (these two folders only; nothing else was removed in this step; the list with sizes was kept outside the project):
* `babe3cfe.../scratchpad/orion/daily/` - 41 files, 10,450,512,244 bytes
* `babe3cfe.../scratchpad/orion/samples/` - 41 files, 938,984,429 bytes
* file names (each exists in both folders, `.parquet`): application_crash_daily_log, application_performance_daily_summary, battery_daily_detail, core_readings_daily, d3_app_perf__app_perf_daily, d3_app_perf_by_app__app_perf_by_app_daily, d3_device_extra__device_extra_daily, d3_drivers__driver_class_daily, d3_events__events_daily, d3_gpu_disk__disk_latency_daily, d3_gpu_disk__gpu_daily, d3_intune_profile__intune_cert_daily, d3_intune_profile__user_profile_daily, d3_netadapter__netadapter_daily, d3_perf_category__perf_category_daily, d3_perf_extra__perf_extra_daily, d3_predictions__slowness_predictions, d3_predictions__stability_predictions, d3_predictions__storage_predictions, d3_remediation__remediation_actions, d3_system_events__system_events_daily, d3_targets__slowness_tanium_targets, d3_targets__stability_tanium_targets, d3_targets__tanium_targets, d3_users_all__device_user_all_weekly, device_daily_detail, device_driver_errors_daily_detail, device_drivers_daily_detail, device_performance_category_daily_detail, device_performance_daily_summary, device_performance_event_daily_summary, device_user_weekly, dhcp_interface_daily_detail, event_details_daily_log, hygiene_checks_daily_summary, installed_application_daily_detail, network_adapter_daily_detail, system_events_daily_log, telemetry, top_process_metric_daily_detail, wireless_network_daily_detail

**A re-run of the EDA scripts would take about 1 hour** (the 27 Oct run log: 21:38 to 22:33 for scripts 10-92, including re-tries after failures; extracting the daily files and samples, scripts 11 and 12, is about 40 minutes of it; 70, 80, 90, 19, 91, 92 about 15 minutes; 95 about 1 minute) and needs **about 35 GB free** (the log started at 34.7 GB and ended at 23.3 GB). They need `ORION_EDA_SCRATCH`, `ORION_STEP0_SALT` and `ORION_ISSUES_P` (the kept `issues/P.parquet`). Scripts 70, 80 and 90 read `samples/` and `daily/` and stop with a missing-file error until 11 and 12 have been run again.

**Free disk after: 33.75 GB** right after the delete; **36.43 GB** when the dry run started (it moves with other processes). The 27.4 GB need is met with 6.4 to 9.0 GB to spare.

### 2. Job F without hashing (item 2; decided 28 Oct: the data stays on this machine)

| file | before | after | reason |
|---|---|---|---|
| `src/ew/vpn/users.py` | change rows with `hex(sha256(salt \|\| value))[:16]` of the value and of its key form; salt read from the file named in `ORION_STEP0_SALT` and sent as the query parameter `@salt`; functions `hash_value`, `load_salt`; the four fields joined by commas | change rows with **the value itself (lower-cased, trimmed) and its key form** (the text after the last backslash and before the first `@`); **no salt, no hashing**: `hash_value` and `load_salt` are removed, the query has only `@from_day` and `@to_next`; the four fields travel as one JSON array (`TO_JSON_STRING`) because a value can hold a comma; module text says where the values go | item 2 |
| `configs/vpn_pull.yaml` `users` | `salt_env`, `hash_chars` | both removed; comment updated | no salt variable any more |
| `src/ew/vpn/session2.py` | the preflight asked for the path of the salt file and kept "job F" problems apart | **the salt variable is out of the preflight**; any problem left stops the run | item 2 |
| `src/ew/vpn/rebuild_users.py` | callers hashed in memory with the salt (`hash_callers`, `caller_h`) | callers **joined to the map directly**: `caller_values` = `users.normalise` (lower-case, trim) and `users.key_form`, the same rules as job F; `check()` has no `salt` or `chars` argument; the report text says the map holds the values in data/raw only | item 2 |
| `src/ew/vpn/plan2.py` | job label "hashes made in BigQuery" | "values as they are, data/raw; change rows"; the size estimate is unchanged (24 M rows, 0.84 GB: conservative, text compresses better than hashes) | label |
| `tests/unit/test_vpn_session2.py` | 23 tests; the F tests used a salt and hashes; the no-salt test searched every file for the salt | 24 tests: key form and normalise (and no `hash_value` / `load_salt` left); the F query has no salt, SHA256 or hex, has the value and key-form columns and the change-row filter; no salt variable in the settings or the preflight and the job runs with only the two date parameters; the week files hold the values and key forms exactly (including a value with a comma); **no user value appears in any file the job writes outside the data/raw week files (docs/ and reports/ stay empty; the logs, the status file, the manifest and the console output hold none)**; the error text; the link check on plain values; the preflight test no longer expects a job-F line | item 2 |

**Where the values go**: only `data/raw/orion/backfill_vpn2/users/<ISO week>.csv.gz` (header `host,day,primary,primary_key,last,last_key`). `_format_profile.csv` (counts only), the manifest, the job log and the console summary hold counts and rates only. `rebuild-users` reads the values in memory and writes `docs/build_log/USERS_LINK_CHECK.md/.csv` with counts and percentages only. The privacy scan (`reports`, `docs`) never reads `data/`.

The query of job F as it will run (`<SOURCE_DATASET>` is replaced by the project's dataset at run time; the parameters are `@from_day` = 2026-01-31 and `@to_next` = 2026-10-28):

```sql

WITH base AS (
  SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    NULLIF(LOWER(TRIM(ad_primary_user)), '') AS p, NULLIF(LOWER(TRIM(last_logged_in_user)), '') AS l
  FROM `<SOURCE_DATASET>.device_daily_detail`
  WHERE load_date >= @from_day AND load_date < @to_next
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
),
day_u AS (SELECT host, d, MAX(p) AS p, MAX(l) AS l FROM base GROUP BY host, d),
chg AS (
  SELECT host, d, p, l, LAG(p) OVER w AS pp, LAG(l) OVER w AS pl, ROW_NUMBER() OVER w AS rn
  FROM day_u WINDOW w AS (PARTITION BY host ORDER BY d)
)
SELECT 'U' AS tag, host AS c1, d AS c2,
  TO_JSON_STRING([IFNULL(p, ''), IFNULL(NULLIF(TRIM(REGEXP_EXTRACT(p, r'^(?:.*\\)?([^\\@]*)')), ''), ''), IFNULL(l, ''), IFNULL(NULLIF(TRIM(REGEXP_EXTRACT(l, r'^(?:.*\\)?([^\\@]*)')), ''), '')]) AS c3
FROM chg WHERE rn = 1 OR IFNULL(p, '') != IFNULL(pp, '') OR IFNULL(l, '') != IFNULL(pl, '')
UNION ALL
SELECT 'F', 'primary', CAST(COUNT(*) AS STRING), TO_JSON_STRING(STRUCT(COUNTIF(p IS NOT NULL) AS n_filled, COUNTIF(p LIKE '%@%') AS n_at, COUNTIF(STRPOS(p, '\\') > 0) AS n_backslash, COUNTIF(p LIKE '% %') AS n_space, AVG(LENGTH(p)) AS mean_length, COUNT(DISTINCT p) AS n_distinct)) FROM day_u
UNION ALL
SELECT 'F', 'last', CAST(COUNT(*) AS STRING), TO_JSON_STRING(STRUCT(COUNTIF(l IS NOT NULL) AS n_filled, COUNTIF(l LIKE '%@%') AS n_at, COUNTIF(STRPOS(l, '\\') > 0) AS n_backslash, COUNTIF(l LIKE '% %') AS n_space, AVG(LENGTH(l)) AS mean_length, COUNT(DISTINCT l) AS n_distinct)) FROM day_u
```

The SQL was produced by the code and checked by the tests for its parts; BigQuery has not validated it (no network): the first thing the job does on the VPN is a dry run of this query, and a syntax error would stop job F there with the error text (scrubbed) and let the other jobs run.

**Tests** (no network; made-up data): `tests/unit/test_vpn_pull.py` (29) + `tests/unit/test_vpn_session2.py` (24) = **53 passed**; with `test_code_rules.py`, `test_layout.py`, `test_privacy_scan.py`, `test_docs_catalog.py`: **636 passed** (635 at the end of step 10c). Existing hazard, not changed: `plan2.dry_run` sets `ORION_VPN_SESSION` in `os.environ` for good, so if `test_vpn_session2.py` runs before `test_vpn_pull.py` in one command, 3 tests of the pull file fail (`test_a_day_that_fails_does_not_stop_the_others`, `test_the_config_of_10a_one_snapshot_date_spare_20_and_the_spend_still_approved`, `test_error_texts_are_scrubbed_of_the_project_and_dataset_names`); each passes alone and in the file order (pull first), which is the order pytest uses for the folder.

### 3. Top processes and caps (item 3)

Top processes stay a **BigQuery aggregate** (`wholefleet.SPECS["top_process_metric_daily_detail"]`: mode `aggregate`, the whole range 11 Apr - 27 Oct, one row per PC and day; no raw copy). Not changed. The caps are the ones logged in step 10c: session cap 6,000 GB ($37.50 at most), per-query cap 200 GB, approved by name D2, E system events, E event details, E application performance, G; `maximum_bytes_billed` of each query = its dry run + 10%. Not changed (the `session2` block of `configs/vpn_pull.yaml` is as it was).

### 4. Dry run of session 2 at the new free disk (item 4; no network)

`python -m ew.vpn dry-run2` (pull date assumed 30 Oct; the free disk is the measured one, 36.4 GB):

```
DRY RUN OF SESSION 2, no network. Pull date assumed 2026-10-30; free disk 36.4 GB; disk floor 15.5 GB; spare 20 GB (a job runs only if its size + the spare fits)
job                                                                                             rows  disk GB   scan GB   pruned $ (upper)           time  disk left
A tickets: the partial day 2026-10-28 again and the days to the pull date                     42,726     0.03       0.0      0.0      0.00 3 min to 5 min    36.4
B2 re-run (9 queries: the load-time columns of two tables)                                       126     0.00       0.0      0.0      0.00 3 min to 18 min    36.4
F user-to-PC map (values as they are, data/raw; change rows)                              24,000,000     0.84       5.2      5.2      0.03 4 min to 14 min    35.6
G driver PCs per day 8 Jun - 10 Jul (counts)                                                      33     0.00     245.0     38.9      1.53 18 min to 1.0 h    35.6
E wireless_network_daily_detail (raw, 113 days)                                           34,067,593     0.33       4.3      2.3      0.03 5 min to 15 min    35.2
E application_crash_daily_log (raw, 113 days)                                             42,066,698     0.56       8.0      4.4      0.05 6 min to 16 min    34.7
E top_process_metric_daily_detail (aggregate, 200 days)                                   76,000,000     1.70      23.4     22.5      0.15 10 min to 22 min    33.0
E device_driver_errors_daily_detail (raw, 113 days)                                       40,692,608     0.64      10.8      5.9      0.07 6 min to 16 min    32.3
E dhcp_interface_daily_detail (raw, 113 days)                                             37,244,773     0.61       7.7      4.2      0.05 6 min to 16 min    31.7
E device_performance_event_daily_summary (raw, 113 days)                                  71,529,636     0.82       8.8      4.8      0.06 10 min to 21 min    30.9
E device_daily_detail (raw, 4 days)                                                        1,354,835     0.06      51.9      1.0      0.32 1 min to 10 min    30.8
E network_adapter_daily_detail (raw, 4 days)                                               5,252,695     0.07      48.2      0.9      0.30 2 min to 11 min    30.8
E gpu_utilization_daily_detail (raw, 4 days)                                               1,824,000     0.03       5.1      0.1      0.03 1 min to 10 min    30.8
E application_performance_daily_summary (aggregate, 4 days)                                1,520,000     0.04     170.9      3.3      1.07 20 min to 1.0 h    30.7
E event_details_daily_log (aggregate, 4 days)                                              1,520,000     0.03     220.2      4.2      1.38 20 min to 1.0 h    30.7
E system_events_daily_log (system, 4 days)                                                   825,266     0.00     775.1     14.9      4.84 20 min to 1.0 h    30.7
E battery_daily_detail (raw, 6 days)                                                       2,033,044     0.04       9.7      0.3      0.06 1 min to 10 min    30.6
E hygiene_checks_daily_summary (raw, 6 days)                                               5,426,544     0.06      38.6      1.1      0.24 2 min to 11 min    30.6
E device_performance_daily_summary (raw, 4 days)                                           1,354,849     0.03       8.8      0.2      0.06 1 min to 10 min    30.6
Dx driver history 21-27 Oct (7 days, 0 snapshot date)                                        485,146     0.01     109.2      3.7      0.68 20 min to 1.0 h    30.5
D2 installed-application history (200 days, 1 snapshot date)                              73,965,063     1.48    1394.1   1340.4      8.71 29 min to 1.2 h    29.1

TOTAL of the jobs that fit: disk 7.36 GB, scan 3,145 GB = $19.66 (if the days asked prune the scan: 1,458 GB = $9.11), time 3.2 h to 9.6 h; session cap 6000 GB; free disk after 29.1 GB; everything fits
network   0 connection attempts during this dry run
```

**Every job fits**; the last column is the expected free disk after each job (36.4 GB to 29.1 GB; the 15.5 GB floor is never near). At the exact minimum (`--free-gb 27.4`) everything also fits and the free disk after the last job is 20.0 GB (the 20 GB spare: a table is started only if its size + 20 GB fits). 0 connection attempts in both runs.

### 5. The command for session 2 (item 5)

The salt variable is no longer needed: do **not** export `ORION_STEP0_SALT`.

```
cd <project>
mkdir -p logs/vpn2
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn session2 2>&1 | tee -a logs/vpn2/session_$(date +%Y%m%d).log
```

Preflight (on the VPN, before the command): (1) VPN connected; (2) ServiceNow headers: `ORION_SNOW_HEADERS` set, or the secret file named in `servicenow.yaml` present (`test -f .secrets/snow_headers.json && echo present` checks it without opening it); (3) Google application default credentials: `.venv/bin/python -c "import google.auth; google.auth.default(); print('credentials found')"`; (4) at least 27.4 GB free (36 GB now); (5) the machine awake (`caffeinate` is in the command). The command checks (2), the config files, the Google libraries and the disk itself and stops before starting anything if they are not right. `--only A,B2,F,G,E,Dx,D2` runs some of the jobs. After the pulls, no network: `python -m ew.vpn rebuild-tickets | rebuild-orion | rebuild-users`.

### 6. Points for your decision

1. **`.gitignore` is missing** (the status snapshot shows it deleted in the working tree; `ls` finds no such file). Job F now writes real user values to `data/raw/...`. If a `.gitignore` that covers `data/` does not exist when something is committed, those files could be committed. I did not use git and did not create a `.gitignore`; please restore it (or tell me to re-create one) before any commit.
2. BigQuery job history: the query now carries only two dates as parameters (the salt question of step 10c, point 2, is gone). The job record shows the query text, which names the two user columns but holds no user value.
3. Scratch folders not touched, if more room is needed later: `5055466a.../cov_*.parquet` 0.95 GB (coverage scratch) and `1e774b68.../de` 0.55 GB (detector scratch); `38f71ade.../step0_tmp` 2.98 GB is left for you to decide because it may hold the salt / key-map files.


## Step 10c3 (28 Oct 2026): test leak of ORION_VPN_SESSION, no network

No connection was made (the dry run counts 0 attempts), `.secrets/` was not opened, listed or counted, and no git command was run and no `.gitignore` work was done (decided 28 Oct: git is not used in this project; the `.gitignore` point of step 10c2 section 6 is withdrawn). Nothing in `data/`, `results/`, `_archive/` or the scratch folders was touched. This step only appends to this file.

**The leak.** `plan2.dry_run` set `os.environ["ORION_VPN_SESSION"] = "session2"` and never put it back; `session2.run` did the same. In one pytest command with `test_vpn_session2.py` before `test_vpn_pull.py` the variable stayed set, `core.settings()` merged the `session2` block over `vpn1`, and 3 tests of the pull file failed (`test_a_day_that_fails_does_not_stop_the_others`, `test_the_config_of_10a_one_snapshot_date_spare_20_and_the_spend_still_approved`, `test_error_texts_are_scrubbed_of_the_project_and_dataset_names`). The same would have happened to any caller of `dry_run` inside one process.

| file | before | after | reason |
|---|---|---|---|
| `src/ew/vpn/core.py` | - | `session_env(name)`: a context manager that sets `ORION_VPN_SESSION` for the block and, on exit and also after an error, sets it back to its old value or removes it if there was none | one place for the rule |
| `src/ew/vpn/plan2.py` | `dry_run` set the variable for good | `dry_run` runs its body (now `_dry_run`, unchanged) inside `K.session_env("session2")`; the unused `import os` is removed | the fix asked for |
| `src/ew/vpn/session2.py` | `run` set the variable for good | `run` runs its body (now `_run`, unchanged) inside `K.session_env(SESSION)`; `Optional` imported for the signature | the same leak, same fix; the command line behaves as before (the variable is set during the run) |
| `tests/unit/test_vpn_session2.py` | 24 tests | 26 tests: an autouse fixture `restore_session_env` puts the variable back to what it was after every test; the dry-run test also checks that the variable is gone after `dry_run`; new `test_dry_run2_and_session_env_restore_the_variable_to_its_old_value_also_after_an_error` (old value kept, restored after an exception, removed when there was none); new `test_session2_run_stops_at_the_preflight_and_leaves_the_variable_as_it_found_it` | tests |
| `tests/unit/test_vpn_pull.py` | 29 tests | 29 tests with the same autouse fixture `restore_session_env` | tests of one file must not depend on the other |

The fixture alone would hide a leak in the code, so the new tests check the variable **inside the test body** (before the fixture's clean-up) - they fail if the code leaks it.

**Results** (`PYTHONPATH=src .venv/bin/python -m pytest -q ... -p no:cacheprovider`):
* `test_vpn_pull.py` then `test_vpn_session2.py`: **55 passed**
* `test_vpn_session2.py` then `test_vpn_pull.py`: **55 passed** (this order failed 3 tests before)
* the dry-run test of the session-2 file first, then the whole pull file: 30 passed
* both VPN files with `test_code_rules.py`, `test_layout.py`, `test_privacy_scan.py`, `test_docs_catalog.py`, in both orders of the two VPN files: **638 passed** each time (636 at the end of step 10c2; +2 new tests)
* `python -m ew.vpn dry-run2` after the change: unchanged result, 0 connection attempts; free disk after the last job 29.0 GB at 36.4 GB free (the free disk moves a little between runs); the command for session 2 is the one of step 10c2 section 5, unchanged (no salt variable).


## Step 10e (28 Oct 2026): two bugs of session 2 fixed, no network

No connection was made, `.secrets/` was not opened, listed or counted, no git command was run, no data file was touched (only `logs/vpn2/status.json`, section 4). What session 2 did: A, B2, F, G, Dx and D2 finished; **job E pulled 13 of 15 tables (601 day files, 245.5 M rows, 3.18 GB) and failed on two** (`top_process_metric_daily_detail`, `application_performance_daily_summary`) with "No matching signature for function pv: Argument types FLOAT64 / INT64, Signature pv(STRING)", then its status write failed (`JSONDecodeError`). BigQuery billed 1,075.2 GB = $6.72 of the 6,000 GB cap.

### 1. pv() type bug (`src/ew/vpn/wholefleet.py`)

* **Cause**: `pv` is declared `pv(v STRING)`; in the source `top_process_metric_daily_detail.metric` is FLOAT64 and `application_performance_daily_summary.metric_value` is INT64 (the 10b column list had them as STRING, so it cannot be trusted for these views).
* **Fix**: the generated SQL calls `pv(CAST(metric AS STRING))` and `pv(CAST(metric_value AS STRING))`; the function and its parse rules are unchanged. The text columns of the same queries (`metric_category`, `process_name`, `application_name`, `metric_name`, `event_category`) are now `CAST(<column> AS STRING)` inside `LOWER(TRIM(...))` too, so a type other than the listed one cannot stop the next run the same way (no effect on a STRING column).
* **Exactness**: a number cast to text and read by `pv` comes out equal to itself: 12.5 -> `'12.5'` -> 12.5, 12 -> `'12'` -> 12.0. One addition, **the only change to the parse rules**: BigQuery writes a FLOAT64 below 1e-4 or from 1e15 in scientific notation (`'1e-05'`), which the old rule would have read as 1. So `pv` has one new branch, placed after the sentinel and 'less than' rules and before the range rule, that reads text of exactly the form `digits[.digits]e[+-]digits` as that number (`SAFE_CAST(text AS FLOAT64)`). No text that the old rule read correctly is read differently. **Known limit, as in the project's text rule: signs are not read** (a negative number would come out positive); both columns are non-negative readings (CPU percent, counts).
* **One rule, two forms**: the patterns are module constants (`NUM_PATTERN`, `RANGE_PATTERN`, `RANGE_LEFT`, `RANGE_RIGHT`, `SCI_PATTERN`); the SQL function is built from them and `parse_rule()` is its pure-Python twin (same branches, same order; a number goes through its text form).

### 2. status JSON bug (`src/ew/vpn/core.py`)

`set_status` scrubbed the text after `json.dumps`; the 'Job ID: \S+' rule read to the next space and ate the closing quote of the string, so the JSON no longer parsed. Now `scrub_obj()` scrubs every string value (and dictionary keys, list items) of the record and `json.dumps` writes the result; the JSON text itself is never scrubbed.

### 3. Summary count

`core.manifest_totals()` counts each file once: when a manifest has several rows for the same file (the partial ticket day 2026-10-28 pulled again), only the last row counts. Used by the session-2 summary and the session-1 summary. On the real manifest: tickets **68 files, 971,528 rows** (was 69 files, 974,767: the superseded partial file's row of 3,239 was in the count); the other manifests have one row per file and are unchanged.

### 4. `logs/vpn2/status.json`, job E

Repaired with `set_status` from `_state_wholefleet_E.json` (13 tables with `done`), `MANIFEST_wholefleet_E.csv` (the same 13 tables, 601 files; checked to be the same set) and the log of the run `logs/vpn2/wholefleet_E_20261028_161044.log` (the two failure texts as logged: the first ends at 'Job ID: ' because the 300-character cut of the run came there). The entry is now `state failed`, `pulled` = the 13 tables, `failed` = the two messages, plus a `repaired` note. The old file is saved in the scratchpad. Nothing under `data/` was touched.

### 5. Tests

`tests/unit/test_vpn_session2.py` has 10 new tests (33 in all): both tables' SQL casts its column (and has no `pv(<column>)`), the parse rule on `'12.5'`, `'12'`, `12.5`, `12` (and `0.1`, `1e-05`, `1.5e+20`, `2.5e-07`: the text a cast gives read back equals the number) with the old rules unchanged (less than, range, units, sentinels), SQL and Python built from the same patterns, a failed message with 'Job ID: abc' round-trips through `set_status` and `json.loads`, the summary counts a re-pulled partial day once, and the E retry plan. `tests/unit/test_vpn_pull.py`: 29, unchanged. Both files in both orders: **62 passed** each way; with `test_code_rules`, `test_layout`, `test_privacy_scan`: 628 passed.

### 6. The E plan from what is on disk (no network)

`python -m ew.vpn dry-run2 --only E` now reads `_state_wholefleet_E.json` and the day files: a done table is 'DONE, skipped', the others show the days still to ask.

```
DRY RUN OF SESSION 2 (job E alone, from what is on disk), no network. Pull date assumed 2026-10-30; free disk 31.6 GB; disk floor 15.5 GB; spare 20 GB (a job runs only if its size + the spare fits)
job                                                                                             rows  disk GB   scan GB   pruned $ (upper)           time  disk left
E wireless_network_daily_detail: DONE, skipped                                                     0     0.00       0.0      0.0      0.00 0 min to 0 min    31.6
E application_crash_daily_log: DONE, skipped                                                       0     0.00       0.0      0.0      0.00 0 min to 0 min    31.6
E top_process_metric_daily_detail (aggregate, 200 days): RETRY                            76,000,000     1.70      23.4     22.5      0.15 10 min to 22 min    29.9
E device_driver_errors_daily_detail: DONE, skipped                                                 0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E dhcp_interface_daily_detail: DONE, skipped                                                       0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E device_performance_event_daily_summary: DONE, skipped                                            0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E device_daily_detail: DONE, skipped                                                               0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E network_adapter_daily_detail: DONE, skipped                                                      0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E gpu_utilization_daily_detail: DONE, skipped                                                      0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E application_performance_daily_summary (aggregate, 4 days): RETRY                         1,520,000     0.04     170.9      3.3      1.07 20 min to 1.0 h    29.9
E event_details_daily_log: DONE, skipped                                                           0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E system_events_daily_log: DONE, skipped                                                           0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E battery_daily_detail: DONE, skipped                                                              0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E hygiene_checks_daily_summary: DONE, skipped                                                      0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9
E device_performance_daily_summary: DONE, skipped                                                  0     0.00       0.0      0.0      0.00 0 min to 0 min    29.9

TOTAL of the jobs that fit: disk 1.74 GB, scan 194 GB = $1.21 (if the days asked prune the scan: 26 GB = $0.16), time 31 min to 1.4 h; session cap 6000 GB; free disk after 29.9 GB; everything fits
network   0 connection attempts during this dry run
```

It would retry **exactly** `top_process_metric_daily_detail` and `application_performance_daily_summary` (application performance, aggregate, 4 days: 24-27 Oct) and skip the 13 done tables. **One difference from what you wrote: top processes asks for 200 days (aggregate), not 113**, because its spec is `range: all` (section 4 of Step 10c: the whole 11 Apr - 27 Oct in one definition, since the local raw copy of 27 Jul - 21 Oct is not aggregated the same way). To ask only the 113 missing days remove `"range": "all"` from `SPECS["top_process_metric_daily_detail"]`; the series would then mix the BigQuery aggregate (spring and the last days) with the local raw rows (27 Jul - 21 Oct) and the local ones would have to be aggregated the same way at the rebuild. I left it at 200 days. Estimated scan 194 GB upper bound = $1.21 (26 GB if the days asked prune it), both names are approved in the `session2` block; billed so far 1,075 GB of 6,000.

### 7. Step 10f: the command on the VPN

```
cd <project>
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn session2 --only E 2>&1 | tee -a logs/vpn2/session_$(date +%Y%m%d)_10f.log
```

Preflight as before (VPN, ServiceNow headers present because the shared preflight checks them, Google credentials; the salt is not needed for E). It skips the 13 done tables, asks BigQuery for the other two, and ends with the session summary (`logs/vpn2/SUMMARY_<time>.txt`). Expected: 31 minutes to 1.4 hours, 1.7 GB of disk, about $0.2-1.2.

Correction to section 5 of Step 10e: this step added **7 test functions (8 cases, one is parametrised over the two tables)** to `tests/unit/test_vpn_session2.py`, not 10; the file has 33 tests in all.


## Step 10g (28 Oct 2026): rebuild of the stores, comparison, switch of the ticket store, Orion back-fill tables, user link check; no network

No connection was made, `.secrets/` was not opened, listed or counted, no git command was run. Company data only. Before and after the step a listing of every file (path, size, modification time) of `results/issue_b`, `data/store/tickets` and `data/store/fleet` was taken: **0 differences**. Commands run: `rebuild-tickets` (store build 18 min, then the reports twice, see 2), `rebuild-orion` (several times: it skips what exists), `rebuild-users`. Logs: `logs/rebuild/`.

**Disk.** The stop line is 15.5 GB. Free disk was 30 GB at the start; while `rebuild-tickets`, `rebuild-orion` and the Issue B re-run ran at the same time it fell to **7.07 GB** (the machine was swapping; I was not polling at that moment and noticed it between two commands). I stopped `rebuild-orion` at once; free disk was back at 17.6 GB a minute later and 21-22 GB afterwards. The line was crossed for a few minutes; nothing was lost (every output is written to a temporary file and renamed).

### 1. Tickets: new store and switch

* **Store**: `data/store/tickets_refresh_vpn1` (1.6 GB, weeks W05-W44), built by `rebuild-tickets`: 971,528 refresh rows (the refresh folder `data/raw/snow/refresh_vpn1`, 68 files), all won on `sys_updated_on` (the store kept none: the refresh covers W34-W44), weeks W34-W44 rebuilt with the same labels and link rules, the other 29 week files copied.
* **Checks for the switch** (all hold): (a) **no ticket number lost**: 3,954,917 numbers in the old store, 0 missing from the new (checked over all weeks); (b) **no duplicate numbers**: new store 3,998,450 rows = 3,998,450 distinct numbers (old: 3,954,917 = 3,954,917); (c) **every week W30-W43 present** (and W44, 35,088 tickets); (d) **8-issue tickets per block within 3%**: train W22-W31 4,686 -> 4,686 (0.0%), validation W32-W36 1,787 -> 1,798 (+0.6%), test W37-W41 1,696 -> 1,709 (+0.8%). (Live W42-W43: 288 -> 444, the new tickets of 22-28 Oct; not part of the check.)
* **Switch, through config**: `configs/project.yaml` backed up to `_archive/configs_before_ticket_switch_2026-10-28/project.yaml` (sha256 identical to the file before), then `paths.ticket_store: tickets_refresh_vpn1`. **There was no such key**: `ew.core.paths.get_ticket_store()` returned `data/store/tickets` without reading the config, so a switch by config alone was not possible; I added the key and made the function read it (default `tickets`; a redirected data root - tests, fixtures - always uses `tickets`). `paths` is in `config_hash_ignore`, so no stored row's hash changes. The old version `data/store/tickets` is untouched and stays; to go back, set the key to `tickets`.
* **What the switch does not touch**: `results/issue_b` (population P, saved model rows and predictions) was built on the old tickets and is as it was; anything that reads P from `results/issue_b` and the ticket store together now has P of the 25 Oct tickets with the 28 Oct store. The population of the new store is in `results/issue_b_refresh/population/P.parquet`.
* **Population P, new store**: `population.build` now takes `resolved_before` (a resolved time from that day on has no usable hours; default 2026-10-26 as before). The first run of the reports used the old constant, which turned the 151 tickets resolved on 26-28 Oct into 'no hours' while their resolved time was filled (test 17, live 134). `refresh_compare.build_population` passes `configs/vpn_pull.yaml tickets.resolved_before_new` = 2026-10-29. The reports were run again (`rebuild-tickets --reports-only`; the OLD store is always `data/store/tickets` in that command, also after the switch).
* **Reports on the new store**: `ticket_hours`, `report_tables`, `time_bands` all ran (`ISSUE_B_*_refresh.md/.csv`). They assert that the scorable validation tickets equal the tickets that have a saved model row; the saved rows belong to the old tickets, and 17 validation tickets are scorable under the new links (a registry PC with 7+ days of readings) but have no saved row for their (PC, Saturday). They are counted under 'readiness not computed' (a note is appended to the md files); the saved rows and predictions were not rebuilt.

### 2. Orion back-fill: tables built (nothing is added to any model)

New code: `src/ew/vpn/rebuild_tables.py`. The raw-copy tables of job E (wireless, crash, driver errors, DHCP, performance events, network adapter, GPU tail, system events) are built from the job E day files AND the local whole-fleet pull of the same ISO week (`fleet_uniform`; `fleet_agg` for system events) with one aggregation, so each series has one definition; output `data/features/backfill_vpn2_tables/<name>/<week>.parquet` (pc_key, date, day, metrics). The number rule is the add-on rule (`addon_tables.NUM`) plus one addition: **the source now writes -99999 (or -99999.0) for 'no reading'** where the October copy had an empty text or '[no results]' (wireless signal, crash count, driver error code, adapter speed; 98% of the wireless rows of the job E months); the rule has no sign and would have read 99999, so it is a missing value. Across the join of 27 Jul the series are continuous (share of PC-days with a Wi-Fi signal 1.80% in W30, 1.76% in W31; driver errors 38.1% / 38.9%; DHCP Wi-Fi 39.6% / 39.3%; performance-event Wi-Fi 14.7% / 14.7%). Job E top processes (aggregate) -> `top_process_metric_daily_detail/` (30 weeks, one definition, **not** the local raw copy). Job E application performance and event details tails, device performance and device tails, D2 apps (presence 11.2 M, changes 33.1 M, snapshot 47.4 M, daily counts 200), D-extension drivers -> `apps_*`, `drivers_ext_*` parquet (written by DuckDB, streaming). Session-1 tables: battery, hygiene, performance summary (add-on builders, W15-W30), drivers history (W15-W30). Not built: the battery and hygiene tails of 22-27 Oct (weeks 43-44 are locked; the add-on builder refuses them; the day files are on disk).

**Data notes applied** (`docs/build_log/ORION_DATA_NOTES.csv`):
1. `device_performance_event_daily_summary` 2026-06-07 (95,138 PCs in my scan, 95,168 in yours, against about 332,000 on the neighbouring days): **left out of the table = missing**, not zero events (PC-days on 5, 6, 8, 9 Jun: 328,873; 328,901; 327,798; 328,686; none on the 7th).
2. Driver changes 21-30 Jun: kept. Check G: the driver table held 295,781-298,284 PCs a day on those days against 295,248-298,760 on the other days of 8 Jun - 10 Jul (at least 99.6% of the usual).
3. Application performance tail 24-27 Oct: the job E top-10 applications rank over those four days. **Their names do not match the D3 ones**: 9 of the 10 names are among the 12 D3 application names, but not the same names in the same order. So `crashes_top1..10` are **dropped**; kept: n_rows, n_apps, crashes_sum, crashes_max_app, cpu_max, cpu_mean, mem_max, mem_mean. Event details tail: 9 of the 12 top categories are among the 14 D3 categories, not in the same order: `events_top1..12` dropped; kept n_rows, n_categories.
4. Top processes: **the job E aggregate has a defect** found while building: the BigQuery function `pv` read the source's -99999 as 99999 (no sign). On 2,627,266 of 66,523,381 PC-days (3.95%, every month) `metric_max` is exactly 99999.0. In the table those PC-days have `metric_max`, `metric_mean`, `metric_sum`, `metric_top1..10` set to missing and `sentinel_day` = 1 (counts n_rows, n_processes, n_categories kept). A sentinel hidden behind a real maximum above 99999 cannot be detected. The function is fixed in `wholefleet.py` (the sentinel is a missing value in the SQL and in its Python twin; tested); **the table must be pulled again to get those PC-days back** (200 days, aggregate, scan about 23 GB, about $0.15). The `-99999` also exists in the other jobs' source columns, but only top processes were read through `pv` with a numeric column that carries it (application performance tail: no 99999 in cpu/memory maxima; maximum cpu_max 97).
5. Also in the data: the top-process `metric` has genuine outliers (the local copy's maximum is 42.9 million, 99th percentile 42.5); means and sums of the aggregate are dominated by them - use the maximum's percentiles or the top-k columns with care.

**Days more than 25% from the same weekday of the weeks around them** (PCs per day, every table; the day must be more than 25% away from EACH of the same weekdays two weeks before to two weeks after, at least two present; `ORION_DAY_FLAGS.csv/.md`): **4 days**: performance events 2026-06-07 (-71%, the known one); system events 2026-07-25 and 2026-07-26 (144 and 236 PCs: the local raw copy holds only subset pulls on those two days and the D3 aggregate - not mixed into this series - holds them: an artefact of the series, not of the source); **system events 2026-10-11 (Sun): 190,392 PCs against 133,806 (+42%)** - a real jump in the number of PCs with Critical/Error/Warning events that day, not explained here. No other day of any table is flagged. (The check is on PCs per day; row counts per day were not checked.)

A further observation, not a flag: the share of PC-days with an application crash falls gradually from 35% (8-16 Jul) to 21-24% (24 Jul - 2 Aug), without a step at the 27 Jul join; it is in the source (the same dates as the driver-change peak of 15-17 Jul).

### 3. Coverage and availability (`ORION_BACKFILL_COVERAGE.md/.csv`)

The tables are read through DuckDB (PC keys and dates only). Fleet = the fleet table's PCs per ISO week at the source (10b B3), so the PC counts of the locked weeks W37-W44 need no reading of the telemetry; the neutrality check uses Saturdays W22-W36 only. Per table: weeks covered, PCs per week, share of the fleet, and the coverage gap in points between PCs with a ticket of the 8 issues in the next 14 days and matched PCs without (50 per case, matched on the days with readings, seed 7); flag over 10 points. Full numbers per week and per Saturday are in the CSV; the summary is in the final message of the step. Result: **only `E system_events_daily` is flagged over 10 points (W31: +13.1, W32: +10.5)**; its gaps fall to +4.3 by W36. Reading: the table starts on 25 Jul, the 45-day windows of W31-W35 are partly before it, and PCs with a ticket have more system events than others - that is signal, not a coverage hole. Gaps between 2 and 4 points: network adapter (W31 +4.1, W32 +2.5; the same start effect), and the session-1 tables (battery, hygiene, performance summary and the driver history end at W30, so the windows of W34-W36 only partly overlap them: -2.0 to -2.4).

### 4. User-to-PC link check (`USERS_LINK_CHECK.md/.csv`)

On the new store (the active one): 3,994,524 tickets in the map's days, 100,787 tied to a PC by rules 1-3, 93,667 of them with a map row on the ticket day. **The caller is the last logged-in user of the tied PC (key form) for 71.5%** (serial rule 91.4%, full-name rule 61.2%, short-name rule 0.1%) and the primary user for **9.6%**; as whole values the last user 26.8% and the primary user 0.0% (the formats differ: the map's primary user has a backslash in 87%, a space in 68% of its values, the callers 0% and 24%); a PC drawn at random from the same week gives 0.0% for both. The caller is the primary user of exactly one PC on the ticket day for 13,795 of the linked tickets and 357,798 of the others; of none for 85,475 and 3,482,223. Nothing was linked. Monthly rates are stable (66-76% last user).

### 5. Code and tests

Edited: `src/ew/core/paths.py` (config key), `configs/project.yaml` (key), `src/ew/issue_b/population.py` (`resolved_before`), `src/ew/vpn/{rebuild_orion,rebuild_tables (new),rebuild_tickets,refresh_compare,rebuild_users,wholefleet,__main__}.py`, `configs/vpn_pull.yaml` (`tickets.resolved_before_new`). Tests: `tests/unit/test_vpn_rebuild_tables.py` (9 new), `test_vpn_session2.py` (coverage sources through SQL), with `test_vpn_pull.py`, `test_code_rules.py`, `test_layout.py`, `test_privacy_scan.py`, `test_docs_catalog.py`, `test_paths.py`, `test_config.py`, `test_data_gate.py`: **670 passed**.

Correction to section 5 of Step 10g: the count of that test set is **671 passed** (not 670); `test_vpn_session2.py` then `test_vpn_pull.py`: 62 passed.


## Step 10h (28 Oct 2026): preparation of the top-process re-pull, no network

No connection was made (the dry run counts 0 attempts), `.secrets/` was not opened, listed or counted, no git command was run, one process at a time (nothing else was running). Nothing was deleted: the old day files are moved, not removed. Nothing under `data/features`, `results`, or the other 14 job E tables was touched.

### 1. The old pull moved aside, the table reset

`wholefleet.reset_table(table, folder)` (new, tested) did it, once, on the real data:

* **Moved** 201 files of `data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/` (200 day files 2026-04-11 .. 2026-10-27 and `top_names_20261028_185447.json`) to `data/raw/orion/backfill_vpn2/_superseded/top_process_20261028/`. The folder `top_process_metric_daily_detail/` is empty. The function refuses a destination that exists.
* **Copies kept first**, in the same folder: `_state_wholefleet_E.json.before` (sha256 a5b79f3c...6766e4, the hash of the file before) and `MANIFEST_wholefleet_E.csv.before` (sha256 63582b3d...176b05). Both hashes were taken before the reset and equal those of the copies.
* **State reset, only this table**: `tables/top_process_metric_daily_detail` removed, and **also the finished query job `jobs/E:top_process_metric_daily_detail`**. The job entry matters: the job id of a finished query is kept so that a crashed run re-attaches to it for free - left in place, the re-run would have re-attached to the OLD query and read its result with the sentinel defect. The other 14 entries of `tables` and of `jobs` are identical to the saved copy.
* **Manifest**: the 200 rows of this table removed (805 -> 605 rows); the 605 that remain are exactly the rows of the copy for the other 14 tables, in the same order, same header.
* **Check**: a listing (path, size, time) of every other file under `backfill_vpn2/` taken before and after differs only in the state file and the manifest.

Not reset, on purpose: `data/features/backfill_vpn2_tables/top_process_metric_daily_detail/` (the 30 week parquet files built from the old pull). `rebuild-orion` skips week files that exist, so **before the next `rebuild-orion` that folder must be moved aside** (step 5 below); it was not asked for here.

### 2. The SQL for the re-pull

* The query is the one of step 10e/10g: `pv(CAST(metric AS STRING))`, and `pv` now lists the source's sentinel in its missing values: `IN ('', '-99999', '-99999.0', '[no results]', 'n/a', 'nan', 'no data', 'none', 'null')`. The text columns are cast to STRING too (`metric_category`, `process_name`).
* **`configs/data.yaml` lists no negative sentinel**: `_MISSING: ['', '[no results]', n/a, nan, no data, none, 'null']` and no other negative value or `99999` anywhere in the configs (checked; the test reads the file). So the two forms of -99999 are the only addition; the cast of a FLOAT64 gives `-99999`, of an INT64 `-99999`, of the source's text `-99999.0`. No other negative number is treated as missing: the rule has no sign, as the project's.
* **Numbers otherwise unchanged**, shown three ways (`tests/unit/test_vpn_repull.py`, 6 new tests):
  1. the function text with the two sentinels removed from its list is **character for character** the function of session 2 (only the scientific-notation branch of step 10e differs from the October rule, and no test number or text uses it);
  2. `parse_rule` (the Python twin) equals an independent copy of the project's `parse_value` (patterns and missing list read from `configs/data.yaml`) on 16 numbers (0, 12, 12.5, 0.1, 99999.0, 123456789.123, 1e-05, 2.5e-07, 1.5e+20, 10**12, 42890907.0 ...) and 20 texts (ranges, 'less than', units, sentinels, blanks), and 99999.0 stays 99999.0 while -99999, '-99999', '-99999.0' are missing;
  3. a number written as the text a cast gives is read back as itself.
* The reset function: files moved, copies equal to the originals, only that table's state entries and manifest rows gone, a second call refused, and after it `pending_days` = 200 for the table and the E plan retries it alone.
* Tests: the four vpn test files with `test_code_rules`, `test_layout`, `test_privacy_scan`, `test_docs_catalog`: **663 passed**; the four vpn files in the order repull, rebuild_tables, session2, pull: **77 passed**.

### 3. Dry run (`python -m ew.vpn dry-run2 --only E`, no network)

```
E top_process_metric_daily_detail (aggregate, 200 days): RETRY      76,000,000 rows  1.70 GB  scan 23.4 GB (22.5 if pruned)  $0.15   10-22 min
the other 14 tables: DONE, skipped
TOTAL: disk 1.70 GB, scan 23 GB = $0.15, time 10 min to 22 min; session cap 6000 GB (1,100 GB billed so far); free disk after 20.8 GB (22.5 GB free at the time); 0 connection attempts
```

It retries only `top_process_metric_daily_detail`, 200 days, aggregate; the other 14 are skipped. The scan is under the per-query cap of 200 GB, so no approval by name is needed. **Disk**: the run starts a table only if its size plus the spare of 20 GB fits in the free disk: **21.7 GB free are needed**; 22.5 GB were free at the dry run (the free disk moves by several GB with other work on the machine). The moved files (1.7 GB) stay on disk until you delete them.

### 4. The command on the VPN

```
cd <project>
PYTHONPATH=src caffeinate -i .venv/bin/python -m ew.vpn session2 --only E 2>&1 | tee -a logs/vpn2/session_$(date +%Y%m%d)_10h.log
```

Preflight as before (VPN, `ORION_SNOW_HEADERS` or the secret file, Google credentials; the shared preflight checks the ServiceNow headers although E does not use them). Expected: one dry run line (about 23 GB, $0.15), 10-22 minutes, then `top_process_metric_daily_detail: n rows on 200 of 200 days asked`, state `done` in `logs/vpn2/status.json`, a new `top_names_<run>.json`.

### 5. After the pull (no network; not done here)

1. Check that the sentinel is gone: the new day files must hold no `metric_max` equal to 99999.0 for the sentinel reason (genuine values above 99999 exist: the maximum of the local copy is 42.9 million; count `metric_max == 99999.0` exactly: expected 0 or a few hundred coincidences at most, against 2.6 million before).
2. Move `data/features/backfill_vpn2_tables/top_process_metric_daily_detail/` aside (for example to `data/features/backfill_vpn2_tables/_superseded/top_process_20261028/`).
3. `python -m ew.vpn rebuild-orion`: rebuilds that table (the repair for `sentinel_day` stays in the code and should find none), then the coverage and the day flags.
4. When satisfied, the folder `data/raw/orion/backfill_vpn2/_superseded/top_process_20261028/` can be deleted (1.7 GB).


## Step 10h2 (28 Oct 2026): cleanup - files the project no longer uses; no network

`.secrets/` was not opened, listed or counted (my deletion helper refuses it and everything else on the never-delete list), no git command was run, one process at a time. Every deletion is in `docs/build_log/DELETIONS_10h2.csv` (path, bytes, files, dirs, reason; 229 rows); the tables below show them.

**Free disk**: **22.43 GB before** (start of the step) -> **39.34 GB after**, +16.9 GB. The permanent deletions are 15.1 GB; the rest of the difference comes from the temporary test trees below. **Disclosure**: to check that nothing depends on the old ticket store I started `pytest tests` (whole tree) with the old store in place; the gate fixtures (G6/G7) copy `results/` and `data/features/` into a pytest temporary folder per test, the run **filled the disk to 121 MB free** and died with `No space left on device`; I removed that temporary tree (22 GB, item 7) and the disk came back. Later G7 trials were run with a watchdog (kill under 19 GB free); one was stopped at 18 GB and its 18 GB tree removed too. These two trees (40 GB) are in item 7 of the CSV; they were created by this step, so they are not part of the net gain.

### Rules checked before every deletion
(1) grep of `src/`, `configs/`, `tests/`, `Makefile` for the path; (2) no running process (none was running; `pgrep`); (3) the item is in the list. Where a check failed the path was kept (section "Kept").

### Deleted

**1. Faulty top-process pull** - `data/raw/orion/backfill_vpn2/_superseded/top_process_20261028/` (203 files, 996 MB) and the then-empty `_superseded/`. Before, the two small backups of the state file and the manifest (`*.before`, 0.3 MB, sha256 as in step 10h) were **copied to `logs/vpn2/step10h_reset_backup/`** (an addition to your list; `logs/` is never deleted).

**2. Table built from it** - `data/features/backfill_vpn2_tables/top_process_metric_daily_detail/` (30 week files, 359 MB); `rebuild-orion` builds it from the re-pull.

**3. Old ticket store** - `data/store/tickets` (81 files, 1.67 GB). Checks: `configs/project.yaml paths.ticket_store` = `tickets_refresh_vpn1` and `paths.get_ticket_store()` returns it. The code that named the old store: `ew.vpn.rebuild_tickets.run` (used `data/store/tickets` as the base and the 'old' version of the comparison) now uses the active store and a new default folder name `tickets_refresh_<date>`; the docstrings of `rebuild_tickets` and `ew.cases.labels` no longer name the path. **The test data root**: a redirected data root used to return `tickets` always; the smoke root of the G6/G7 gate fixtures links the REAL `data/store`, so it needed `store/tickets`. `paths._ticket_store_name` now uses the configured name where that folder exists in the redirected root and `tickets` otherwise (fabricated test stores); no sample of the old store is needed by any test. Trial before deleting (the folder renamed, then deleted): the whole `tests/unit` tree gives **115 failed, 21 errors** - the same failing set as before the cleanup (one test that failed before, `test_rounds_engine::test_the_round_and_k_are_part_of_the_job_key_of_a_screening_round`, passed; one new failure came from item 4, see below); gates G1, G2, G3 and G6-ticket-side give the same 15 failures with the old store present and absent (`test_g1_the_25_oct_stores_were_not_written_to` expects the folders `fleet, tickets` and fails because `tickets_refresh_vpn1` exists, with or without it); G6 freeze fails for 'no winner_smoke.json for issue_b'; G7 could not be run in full (the fixture copies 8 GB per test) - its path resolution was checked on a link root instead.

**4. `_archive/`** (136 paths, 7.29 GB, 2,072 files): `data_old` 4.54 GB, `models_old` 581 MB, **97 entries of `runs/`** (every entry except the four named below, including `runs/README.md`, `runs/run_all/` and the loose logs; the largest `2026-10-24_11e` 1,085 MB, `2026-10-24_11f` 54 MB, `2026-10-24_caller_link` 27 MB, `2026-10-24_studies_11d2` 17 MB, `2026-10-24_D3` 13 MB) and **37 entries of `artifacts/`** (all except the two files named by `configs/contests/vectordb.yaml`; the largest `incidents.parquet` 213 MB, `frozen/` 225 MB, `log_events.parquet` 188 MB, `pre_s0/` 107 MB, `triage.parquet` 56 MB). No other `_archive` entry is over 100 MB (the next are `reports_old` 94 MB and `outputs` 67 MB). Consequence: `tests/unit/test_fix_union.py` counted 15 archived `7_root_cause_results.json` files; two were in `artifacts/pre_topup` and `pre_d11`, 13 remain (the test finds them by a glob, not by a path, which is why grep did not show it): the test now expects 13 (the 1,933 pairs of every file are the same).

All paths of `runs/` and `artifacts/` with sizes (MB):
- runs: `2026-10-14_privacy_scan` 0.0 MB; `2026-10-14_privacy_scan_splits` 0.0 MB; `2026-10-14_restructure_check` 0.0 MB; `2026-10-14_splits_dry_run` 0.0 MB; `2026-10-15_label_check` 0.5 MB; `2026-10-15_labels_v5` 0.1 MB; `2026-10-15_labels_v5_r2` 0.1 MB; `2026-10-15_privacy_scan` 0.0 MB; `2026-10-15_privacy_scan_label_check` 0.0 MB; `2026-10-15_privacy_scan_label_check_r2` 0.0 MB; `2026-10-15_privacy_scan_labels` 0.0 MB; `2026-10-15_splits_dry_run` 0.0 MB; `2026-10-22_examples` 0.0 MB; `2026-10-22_features` 0.1 MB; `2026-10-22_label` 0.1 MB; `2026-10-22_label_check_backup` 0.1 MB; `2026-10-22_label_check_scoring` 0.6 MB; `2026-10-22_pull` 0.1 MB; `2026-10-22_splits` 0.0 MB; `2026-10-22_tuning_smoke` 0.1 MB; `2026-10-22_v5_store` 0.0 MB; `2026-10-23_addons` 0.0 MB; `2026-10-23_alert_explanations` 0.0 MB; `2026-10-23_daily_scoring` 0.8 MB; `2026-10-23_duplicate_threshold` 0.0 MB; `2026-10-23_features` 0.1 MB; `2026-10-23_fleet` 0.2 MB; `2026-10-23_locked_test` 0.0 MB; `2026-10-23_model_age` 0.0 MB; `2026-10-23_monitoring` 0.0 MB; `2026-10-23_monitoring_2` 0.0 MB; `2026-10-23_pull_artifacts` 0.0 MB; `2026-10-23_reports` 0.0 MB; `2026-10-23_reports_2` 0.0 MB; `2026-10-23_reports_3` 0.0 MB; `2026-10-23_research` 0.0 MB; `2026-10-23_run_all_11_17.log` 0.0 MB; `2026-10-23_run_all_16_17.log` 0.0 MB; `2026-10-23_ticket_side` 0.0 MB; `2026-10-23_train_freeze` 0.0 MB; `2026-10-23_tuning` 0.0 MB; `2026-10-23_v5.1` 0.2 MB; `2026-10-23_v5.1_addons` 0.1 MB; `2026-10-23_v5.1_alerts` 0.0 MB; `2026-10-23_v5.1_checks` 0.0 MB; `2026-10-23_v5.1_daily` 0.0 MB; `2026-10-23_v5.1_duplicates` 0.0 MB; `2026-10-23_v5.1_examples` 0.0 MB; `2026-10-23_v5.1_features` 0.0 MB; `2026-10-23_v5.1_production` 0.0 MB; `2026-10-23_v5.1_reports` 0.0 MB; `2026-10-23_v5.1_splits` 0.0 MB; `2026-10-23_v5.1_tuning` 0.0 MB; `2026-10-23_v5.2` 0.0 MB; `2026-10-23_v5.3` 0.2 MB; `2026-10-23_v5.3_alerts` 0.0 MB; `2026-10-23_v5.3_checks` 0.0 MB; `2026-10-23_v5.3_daily` 0.0 MB; `2026-10-23_v5.3_kg` 0.0 MB; `2026-10-23_v5.3_monitoring` 0.0 MB; `2026-10-23_v5.3_production` 0.0 MB; `2026-10-23_v5.3_reports` 0.0 MB; `2026-10-23_v5.3_ticket_side` 0.0 MB; `2026-10-23_v6_addons` 0.3 MB; `2026-10-23_v6_alerts` 0.0 MB; `2026-10-23_v6_checks` 0.0 MB; `2026-10-23_v6_daily` 0.0 MB; `2026-10-23_v6_features` 0.0 MB; `2026-10-23_v6_monitoring` 0.0 MB; `2026-10-23_v6_population` 0.0 MB; `2026-10-23_v6_production` 0.1 MB; `2026-10-23_v6_reports` 0.0 MB; `2026-10-23_v6_studies` 9.7 MB; `2026-10-23_v6_test_list` 0.0 MB; `2026-10-23_v6_tuning` 0.6 MB; `2026-10-23_v6r` 0.0 MB; `2026-10-23_v6r_choose_settings` 0.5 MB; `2026-10-23_v6r_examples` 0.0 MB; `2026-10-23_v6r_input_groups` 0.0 MB; `2026-10-23_v6r_input_groups_2` 0.0 MB; `2026-10-23_v6r_input_groups_3` 0.0 MB; `2026-10-23_v6r_input_groups_4` 0.0 MB; `2026-10-23_v6r_input_groups_5` 0.0 MB; `2026-10-23_v6r_locked_test` 0.0 MB; `2026-10-23_v6r_locked_test_2` 0.1 MB; `2026-10-23_v6r_train_freeze` 0.0 MB; `2026-10-24_11c` 0.5 MB; `2026-10-24_11e` 1.09 GB; `2026-10-24_11f` 53.6 MB; `2026-10-24_D` 0.1 MB; `2026-10-24_D3` 13.0 MB; `2026-10-24_caller_link` 27.2 MB; `2026-10-24_studies` 0.2 MB; `2026-10-24_studies_11d2` 16.6 MB; `2026-10-25_D4local` 1.5 MB; `README.md` 0.0 MB; `run_all` 0.0 MB
- artifacts: `alerts.parquet` 4.9 MB; `device_versions.parquet` 35.8 MB; `devices.parquet` 0.8 MB; `eval` 40.2 MB; `fresh` 5.9 MB; `frozen` 225.2 MB; `fusion.joblib` 0.0 MB; `incidents.parquet` 212.9 MB; `kg_cases.parquet` 0.2 MB; `kg_edges.parquet` 0.0 MB; `knowledge_graph.pkl` 4.8 MB; `log_anomaly_scores.parquet` 23.7 MB; `log_events.parquet` 188.0 MB; `log_templates.parquet` 0.0 MB; `model_card.json` 0.1 MB; `patterns.parquet` 0.1 MB; `population.json` 0.0 MB; `pre_d11` 6.8 MB; `pre_s0` 106.6 MB; `pre_topup` 6.5 MB; `profile_history.parquet` 0.3 MB; `root_cause_cases.parquet` 0.3 MB; `root_cause_memory.joblib` 10.8 MB; `run_log.json` 0.0 MB; `shap_alerts.parquet` 0.0 MB; `telemetry.parquet` 12.8 MB; `telemetry_extra.parquet` 0.7 MB; `text_model.joblib` 2.4 MB; `ticket_links.parquet` 3.7 MB; `training_set.parquet` 3.9 MB; `triage.parquet` 56.4 MB; `tuned_params.json` 0.0 MB; `v5` 0.0 MB; `v5.1` 0.0 MB; `v5.3` 0.0 MB; `v6` 0.0 MB; `v6r_2026-10-23` 0.0 MB
- other: `data_old` 4.54 GB; `models_old` 581.3 MB

**5. `data/incoming/`** (23 paths, 109 MB): SHA-256 compared with the twin in `data/store` / `data/raw` again today, per file:
| path | size | files | reason |
|---|---|---|---|
| `data/incoming/retired_pcs/readings` | 48.5 MB | 26 | exact byte copy (SHA-256 identical) of a file in data/raw: data/raw/orion/core_readings_daily/<week>/retired_pcs.jsonl.gz (26 of 26 files verified by SHA-256 today); the folder's 2 CSV files have no twin and are KEPT |
| `data/incoming/snow_refresh_2026-10-24` | 29.7 MB | 1 | exact byte copy (SHA-256 identical) of a file in data/raw: data/raw/snow/incidents/2026-W43/snow_refresh_2026-10-24.jsonl.gz |
| `data/incoming/snow_incidents_week_2026-W43_ext.jsonl.gz` | 17.6 MB | 1 | exact byte copy (SHA-256 identical) of a file in data/raw: data/raw/snow/incidents/2026-W43/snow_ext_2026-10-24.jsonl.gz |
| `data/incoming/snow_completeness` | 10.6 MB | 1 | exact byte copy (SHA-256 identical) of a file in data/raw: data/raw/snow/incidents/2026-W35/snow_completeness_2026-08-26.jsonl.gz |
| `data/incoming/fleet_details` | 2.6 MB | 1 | exact byte copy (SHA-256 identical) of a file in data/raw: data/raw/orion/_pulls/2026-10-24/fleet_details/fleet_details.csv.gz |
| `data/incoming/D4_tickets` | 0.0 MB | 0 | empty folder (housekeeping list of 18) |
| `data/incoming/snow_history_2` | 0.0 MB | 0 | empty folder (housekeeping list of 18) |
| `data/incoming/snow_repull_D3` | 0.0 MB | 0 | empty folder (housekeeping list of 18) |
and the 18 empty folders: `D4_tickets`, `snow_history_2`, `snow_repull_D3` and the 15 `d3_*` trees (they hold 0 files, only empty week folders): `d3_app_perf` 0.0 MB; `d3_app_perf_by_app` 0.0 MB; `d3_device_extra` 0.0 MB; `d3_drivers` 0.0 MB; `d3_events` 0.0 MB; `d3_gpu_disk` 0.0 MB; `d3_intune_profile` 0.0 MB; `d3_netadapter` 0.0 MB; `d3_perf_category` 0.0 MB; `d3_perf_extra` 0.0 MB; `d3_predictions` 0.0 MB; `d3_remediation` 0.0 MB; `d3_system_events` 0.0 MB; `d3_targets` 0.0 MB; `d3_users_all` 0.0 MB.

**6. Scratch of earlier tasks** (outside the project, `<tmp> 11 paths, 4.65 GB):
| path | size | files | reason |
|---|---|---|---|
| `<tmp> | 535.5 MB | 1 | scratch file of an earlier task (coverage extract of a raw table); nothing in src/configs/tests/Makefile names it; no process uses it |
| `<tmp> | 478.7 MB | 1 | scratch file of an earlier task (coverage extract of a raw table); nothing in src/configs/tests/Makefile names it; no process uses it |
| `<tmp> | 585.5 MB | 18 | scratch folder of an earlier task (scan logs and JSON of the daily-detail tables); not named by code; no process uses it |
| `<tmp> | 0.0 MB | 0 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 3.05 GB | 1 | scratch DuckDB working file of step 0 (table `vals`: colkey, value hash, normalised-value hash, count - hash frequencies, no key map and no salt; only the table and column names were read) |
| `<tmp> | 0.0 MB | 1 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 0.0 MB | 1 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 0.0 MB | 1 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 0.0 MB | 1 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 0.1 MB | 1 | scratch DuckDB working/spill file of step 0 |
| `<tmp> | 0.3 MB | 1 | scratch DuckDB working/spill file of step 0 |
Only table and column names of `ids.duckdb` were read: one table `vals(colkey, h, hn, n)` = value hashes with counts, no key map and no salt, so it was deleted; `salt.txt` (32 bytes, never read) is kept.

**7. Pytest temporary folders and EDA scratch**:
| path | size | files | reason |
|---|---|---|---|
| `/private/var/folders/vh/z0s9tdk171g3nm3jxs30_v700000gp/T/pytest-of-<user> (first tree)` | 22.00 GB | 48145 | pytest temporary folders left by the full-tree test run that filled the disk (du: 22 GB; size approximate, files counted before removal); pytest not running |
| `<tmp> | 85.3 MB | 1 | EDA scratch of an earlier task (full ticket rows, 140k tickets, with text and caller columns); not named by code; not in the keep list; not a key map |
| `<tmp> | 0.0 MB | 0 | empty DuckDB spill folder of the EDA scratch |
| `/private/var/folders/vh/z0s9tdk171g3nm3jxs30_v700000gp/T/pytest-of-<user>` | 18.09 GB | 50939 | pytest temporary folders (copies of results/ and data/features/ made by the G6/G7 gate fixtures; the first full-tree run left 22 GB, the G7 trial 17 GB); pytest not running |

**8. `_snapshots/`** (51 snapshots, 61 MB, 9,944 files): every snapshot except `2026-10-28_0625_ISSUE_B_R1` and the newest before Issue B started, `2026-10-27_0541_READY`: `2026-10-25_1559_cli_test_155948` 0.1 MB; `2026-10-25_1600_cli_test_160057` 0.9 MB; `2026-10-25_1603_cli_test_160338` 0.1 MB; `2026-10-25_1603_cli_test_160358` 0.1 MB; `2026-10-25_1604_AG1` 0.1 MB; `2026-10-25_1605_AG1` 0.1 MB; `2026-10-25_1625_cli_test_162527` 0.2 MB; `2026-10-25_1625_cli_test_162552` 0.2 MB; `2026-10-25_1706_AG2_partial` 0.2 MB; `2026-10-25_1707_cli_test_170703` 0.2 MB; `2026-10-25_1725_cli_test_172545` 0.2 MB; `2026-10-25_1727_cli_test_172705` 0.2 MB; `2026-10-25_1729_AG2` 0.3 MB; `2026-10-25_1729_cli_test_172917` 0.3 MB; `2026-10-25_1730_cli_test_173039` 0.3 MB; `2026-10-25_1731_AG2` 0.3 MB; `2026-10-25_1804_cli_test_180456` 0.3 MB; `2026-10-25_1835_cli_test_183553` 0.5 MB; `2026-10-25_1853_cli_test_185304` 0.5 MB; `2026-10-25_1855_cli_test_185535` 0.5 MB; `2026-10-25_1856_AG3` 0.5 MB; `2026-10-25_1958_cli_test_195848` 0.7 MB; `2026-10-25_2025_cli_test_202543` 0.8 MB; `2026-10-25_2106_cli_test_210626` 0.8 MB; `2026-10-25_2114_cli_test_211437` 0.8 MB; `2026-10-25_2118_AG4` 0.8 MB; `2026-10-25_2242_cli_test_224258` 1.0 MB; `2026-10-25_2247_AG5` 1.0 MB; `2026-10-25_2259_AG6` 1.0 MB; `2026-10-26_0031_cli_test_003134` 1.3 MB; `2026-10-26_0038_AG6` 1.3 MB; `2026-10-26_0047_cli_test_004718` 1.3 MB; `2026-10-26_0306_cli_test_030615` 1.5 MB; `2026-10-26_0314_cli_test_031406` 1.5 MB; `2026-10-26_0329_cli_test_032958` 1.5 MB; `2026-10-26_0334_AG7` 1.5 MB; `2026-10-26_0801_cli_test_080148` 1.5 MB; `2026-10-26_0836_cli_test_083655` 1.6 MB; `2026-10-26_1114_AG8_partial` 2.2 MB; `2026-10-26_1240_AG8` 2.2 MB; `2026-10-26_1308_PARAM_INVENTORY` 2.2 MB; `2026-10-26_1519_EXTENDED_GRIDS` 2.7 MB; `2026-10-26_1525_PREPLAN_start` 2.7 MB; `2026-10-26_1537_PRE_RUN_FIXES` 2.7 MB; `2026-10-26_1707_PREPLAN_hnswlib` 2.7 MB; `2026-10-26_1746_PREPLAN_before_plan` 2.7 MB; `2026-10-26_2128_PREPLAN_done` 2.7 MB; `2026-10-26_2217_ROUNDS_start` 2.8 MB; `2026-10-26_2343_ROUNDS_BUILT` 2.9 MB; `2026-10-27_0248_STEP3B` 3.1 MB; `2026-10-28_0621_ISSUE_B_R1` 3.4 MB. `_snapshots/window.yaml.before_ROUNDS_step0` is a loose file, not a snapshot: kept.

### Kept from the list, and why
* `data/incoming/retired_pcs/retired_pcs.csv.gz` (387 KB) and `all_retired_hosts.csv.gz` (553 KB): **no byte twin** in `data/store` or `data/raw` (housekeeping said 26 of 28 files had a twin: exactly these two do not); retired-PC host lists are inputs `build_store` names in its error message. The other 26 files of the folder were exact copies and are deleted.
* `_archive/runs/2026-10-25_11g` (45 MB; `configs/frame.yaml`, `configs/data.yaml`, `ew/data/cleaning.py` name paths in it), `2026-10-23_pull` (`ew/vpn/plan.py` names `pull.log`; `configs/data.yaml` names `state_snow_history.json`), `2026-10-24_pull` (`ticket_completeness.json`), `2026-10-25_D4` (`tickets_api_counts.csv`): named by code or configs.
* `_archive/artifacts/ticket_embeddings.npy` (490 MB) and `ticket_meta.parquet` (14 MB): `configs/contests/vectordb.yaml` names them (`saved_file`, `saved_meta`).
* `_archive/MOVES.csv`, `configs_old`, `configs_before_ticket_switch_2026-10-28`, `STEP3B`, `STEP3C`, `old_src`, `scripts`, `research`, `results_history`, `outputs`, `reports_old`, `docs_old`, ... and every other entry under 100 MB: not in the list, and code names several (`old_src/orion_ew`, `scripts/pull`, `research/...`).
* `step0_tmp/salt.txt`; the EDA scratch keep list (`orion/parts`, `orion/registry_groups.parquet`, `orion/cat_*.csv`, `issues/P.parquet`) and, in addition, **`issues/ticket_pc.parquet`** (ticket -> PC key) and **`rules_per_ticket.parquet`** (per ticket: the four rules and the stored PC key): their content is a ticket-to-PC key map, so they are kept as 'key-map files' (25 MB and 22 MB).
* `data/incoming`: `fleet_names` (named by configs), `PULL_MANIFEST_*.csv`, `newest_readings`, `newest_users`, `older_readings`, `retired_mac_other` (not in the list, no twin).
* The made-up coverage table `tmp5jelpgo0/` (about 100 MB) that my own smoke test of step 10g left in the user temp folder, and the other `tmp*` folders there: not pytest folders, not in the list.
* Never touched: `src/`, `configs/` (except the entry added in 10g), `tests/` (except one edited test), `docs/`, `Makefile`, `.venv/`, `.secrets/`, `data/store/fleet`, `data/store/tickets_refresh_vpn1`, `data/raw` (except item 1), `data/features` (except item 2), `results/`, `models/`, `logs/`, `data/incoming/fleet_names`, the snapshot `2026-10-28_0625_ISSUE_B_R1`.

### Code and tests changed by the cleanup
`src/ew/core/paths.py` (`_ticket_store_name`), `src/ew/vpn/rebuild_tickets.py` (`run`: active store as base, no `data/store/tickets`), `src/ew/cases/labels.py` (a docstring), `tests/unit/test_fix_union.py` (13 archived files), `tests/unit/test_vpn_rebuild_tables.py` (one new test of the path rule). With the vpn files, `test_code_rules`, `test_layout`, `test_privacy_scan`, `test_docs_catalog`, `test_paths`, `test_fix_union`, `test_cases_labels`: **712 passed**.

Addendum to Step 10h2 (you asked me to stop the full test runs): no test is running. I had already run the whole `tests/unit` tree once and some gate files (the trial of section 3) before your message; from then on only `test_paths.py` (1 passed), `test_config.py` (6 passed), `test_fix_union.py` (35 passed; it globs the archive I thinned) and `test_vpn_repull.py` (6 passed; it names the folder `top_process_20261028` under a temporary root), one file at a time. Their pytest temporary folder (100 KB) was removed (last row of `DELETIONS_10h2.csv`, 230 rows). **Free disk at the end: 39.34 GB** (22.43 GB at the start).
