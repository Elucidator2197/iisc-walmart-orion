# M_24M item 3: facts for the method chapter (5 Nov 2026)

Read from code, config and saved tables; the few counts computed here come from the saved registry, the saved eligibility matrix and the daily tables on disk (read only, DuckDB 4 GB, 2 threads, no scoring, no fit, no pull). Aggregates only: no PC name, serial, user, ticket number or ticket text. Scripts: `docs/build_log/M_24M_item3_scripts/` (n3a, n3b, n3c, n3_make_md). CSVs: `reports/m_24m/item3*.csv`.

## a. The 12 reading families of the mixed design, and the 12 issue to family links

Source: `configs/mixed_families.yaml` (the 12 families, each daily source column of the 13 tables in exactly one family; header lines 1-6). Column counts are the listed source columns per family, computed by `n3a_families.py`: **147 source columns in total** (agrees with MIXED_V2.md line 9: 147 columns + 2 change series). "Input columns" = source columns; each family score of mixed_v2 is computed from these columns, not from the 624 frame inputs. Table names are those of `configs/contests/frame_v3b.yaml` (`sources`, lines 55-71).

| family | readings scored | tables (source columns in each) | input columns | change series |
|---|---|---|---|---|
| CPU and kernel | performance score, CPU use, CPU kernel time; Orion CPU events (daily and performance-event tables) | fleet telemetry (13 readings) (3); D3 events (1); performance events (1) | 5 | 0 |
| Memory | memory use; system memory events; Orion memory events (both tables) | fleet telemetry (13 readings) (2); D3 events (1); performance events (1) | 4 | 0 |
| Disk space | disk used, free disk; Orion disk-capacity events (both tables) | fleet telemetry (13 readings) (2); D3 events (1); performance events (1) | 4 | 0 |
| Disk health | disk bad-block share, disk errors, non-compliant checks, SMART errors; Orion disk-latency events (both tables) | disk health / hygiene checks (4); D3 events (1); performance events (1) | 6 | 0 |
| Restarts and uptime | uptime, crash count; Orion boot-time, logon-time and system-crash events (both tables) | fleet telemetry (13 readings) (2); D3 events (3); performance events (3) | 8 | 0 |
| App crashes and app performance | application crashes (core count, Orion events, crash table: total, maximum, processes, rows), application performance (CPU, memory, crash counts: maximum, mean, sum, rows) and the daily count of applications changed | fleet telemetry (13 readings) (1); D3 events (1); performance events (1); application crashes (4); application performance (10); change series (names changed per PC per day) (1) | 17 | 1 |
| Orion events and Windows system log | Orion total events, rows, no-result and other-text counts; Windows system log: 5 level counts, 24 event-number counts, 4 further counts, 2 no-result columns | fleet telemetry (13 readings) (1); D3 events (3); performance events (1); D3 system events (35) | 40 | 0 |
| Battery | battery cycles, battery health | battery health (2) | 2 | 0 |
| Network (adapters, DHCP, Wi-Fi) | network latency and outage events (core, Orion, performance events), Wi-Fi signal events; network adapters (adapters, 16 manufacturer counts); DHCP interfaces (total, wired, wireless) | fleet telemetry (13 readings) (2); D3 events (3); performance events (3); network adapter (17); DHCP (3) | 28 | 0 |
| Driver errors and driver changes | driver errors (error rows, drivers, 7 error-code counts) and the daily count of drivers changed | driver errors (10); change series (names changed per PC per day) (1) | 10 | 1 |
| Graphics card | graphics-card utilisation (average, maximum, minimum), sample counts, number of cards, names, periods, rows | GPU (12) | 12 | 0 |
| Top processes | top-process load (maximum, mean, sum, top 1, 3 to 7), processes listed, rows | top processes (11) | 11 | 0 |

Total: 147 source columns + 2 change series (applications changed per day, drivers changed per day).

**Issue to reading-family links of the knowledge graph (Table 3.7, fixed).** SEEN_IN edges are built from the `issues` list of each family in the same file (`src/ew/kg/graph.py` line 69; edge added at line 172). 12 links; 4 families link to no issue (disk health, app crashes and app performance, graphics card, top processes). The issue numbers are those of `mixed_families.yaml` line 6.

| issue_number | issue | reading_family |
|---|---|---|
| 0 | Slow / unresponsive | CPU and kernel |
| 0 | Slow / unresponsive | Memory |
| 1 | Freezing / hanging | CPU and kernel |
| 1 | Freezing / hanging | Memory |
| 2 | Crash / blue screen / restart | Orion events and Windows system log |
| 2 | Crash / blue screen / restart | Restarts and uptime |
| 3 | Boot / power | Orion events and Windows system log |
| 3 | Boot / power | Restarts and uptime |
| 4 | Disk space / storage | Disk space |
| 5 | Driver reinstall | Driver errors and driver changes |
| 6 | Wi-Fi | Network (adapters, DHCP, Wi-Fi) |
| 7 | Battery / charger | Battery |

Per family: CPU and kernel 2 issues (0, 1); Memory 2 (0, 1); Disk space 1 (4); Restarts and uptime 2 (2, 3); Orion events and Windows system log 2 (2, 3); Battery 1 (7); Network 1 (6); Driver errors and driver changes 1 (5). Total 12.

## b. Population on each validation Saturday

Registry population = 358,733 PCs (`in_population` of the fleet registry; `src/ew/direct_daily/eligible.py` `universe()`). **Scored** = a registry PC with readings (a telemetry row) on 7 or more of the 43 days ending the day before the Saturday (`eligible.py` `scorable()`, `MIN_DAYS = 7`, `SPAN = 43`); the saved matrix is `results/final_v1/scores/validation_v2/eligible.npy` (columns = the 5 Saturdays; 1,446,092 PC-Saturdays in all, equal to the sum below). The scoring then reads all 13 daily reading tables including the GPU table, with a missing value where a PC has no row; the GPU table is not an eligibility condition. "Any reading in the 7 days before" = a row in the telemetry table on at least one of the 7 days [Saturday - 7, Saturday - 1] (`readings.npy`); the any-table column adds the other 12 daily reading tables (computed here, `n3b_population.py`).

| Saturday | registry PCs | any telemetry reading in the 7 days before | any reading in any of the 13 daily tables, 7 days before | scored (7+ days of readings in the 43 days before) | scored AND a reading in the 7 days before | share scored of PCs with a reading in the 7 days | scored with a GPU-table row in the 7 days | scored with no reading in the 7 days |
|---|---|---|---|---|---|---|---|---|
| 2026-08-08 | 358,733 | 279,547 | 279,571 | 289,815 | 277,248 | 99.17% | 277,240 | 12,567 |
| 2026-08-15 | 358,733 | 279,478 | 279,488 | 289,620 | 277,507 | 99.29% | 277,497 | 12,113 |
| 2026-08-22 | 358,733 | 279,947 | 279,958 | 289,009 | 277,388 | 99.08% | 277,381 | 11,621 |
| 2026-08-29 | 358,733 | 281,086 | 281,148 | 288,630 | 277,956 | 98.86% | 277,949 | 10,674 |
| 2026-09-05 | 358,733 | 281,591 | 281,624 | 289,018 | 278,603 | 98.93% | 278,597 | 10,415 |

Reading: the scored count is larger than the count with a reading in the last 7 days because a PC is scored on 7 of 43 days of history, not on the last 7 days. The share asked for (scored of the PCs with any reading in the 7 days before) is **98.86% to 99.29%** over the five Saturdays (telemetry only: 98.88% to 99.29%); the PCs with a reading in the last 7 days that are not scored are 1,981 to 3,192 per Saturday (fewer than 7 days of readings in 43). Scored PCs with a row in the GPU table in the 7 days before: 277,240 to 278,597 (the rest are scored with the GPU inputs missing). Per-table counts: `reports/m_24m/item3b_tables_7d_by_saturday.csv`.

## c. Operating systems of the scored PCs, Saturday 5 Sep 2026 (week 15)

Field: registry `operating_system` (the field behind the 7 `pf_os` inputs; `src/ew/frame_v3b/static.py` lines 29-38 `_os_class` and 56-58). Scored PCs that day: 289,018 (equals the 289,018 of the table above). **No scored PC is not Windows** (all 289,018 carry a Windows 10 or Windows 11 name). **The field is not missing for any scored PC** (0 missing or empty; 0 missing in the whole registry population of 358,733). 16 distinct raw values (localised editions appear as separate values).

Major release:

| major_release | scored_pcs | share |
|---|---|---|
| Windows 11 | 261,089 | 90.34% |
| Windows 10 | 27,929 | 9.66% |

Version class used by the model (`pf_os`; Windows 11 Enterprise, 10 Enterprise, 11 Pro, 10 Pro exact names, other 11 or 10 editions, other; the class "other" has 0 scored PCs that day):

| pf_os_class | scored_pcs | share |
|---|---|---|
| win11_ent | 252,463 | 87.35% |
| win10_ent | 27,469 | 9.5% |
| win11_other | 8,333 | 2.88% |
| win10_pro | 412 | 0.14% |
| win11_pro | 293 | 0.1% |
| win10_other | 48 | 0.02% |

Raw values (exact registry strings, counts of scored PCs; edition names in other languages are the localised names of Enterprise editions):

| operating_system_value | scored_pcs | share |
|---|---|---|
| Windows 11 Enterprise | 252,463 | 87.352% |
| Windows 10 Enterprise | 27,469 | 9.504% |
| Windows 11 企业版 | 7,819 | 2.705% |
| Windows 11 Entreprise | 478 | 0.165% |
| Windows 10 Pro | 412 | 0.143% |
| Windows 11 Pro | 293 | 0.101% |
| Windows 10 Education | 19 | 0.007% |
| Windows 10 Entreprise | 17 | 0.006% |
| Windows 11 Education | 16 | 0.006% |
| Windows 11 Pro N | 9 | 0.003% |
| Windows 10 企业版 | 6 | 0.002% |
| Windows 10 Enterprise Evaluation | 6 | 0.002% |
| Windows 11 Enterprise Insider Preview | 5 | 0.002% |
| Windows 11 企業版 | 4 | 0.001% |
| Windows 11 Pro for Workstations | 1 | 0.0% |
| Windows 11 Enterprise Evaluation | 1 | 0.0% |

## d. Definitions

**Role (`pf_role`).** Source: registry `device_role_type`, the role label that the device-management tool reports for the PC (e.g. a standard office PC, a kiosk, or a placeholder for not provided / not available). `static.py` lines 50-55: the 6 most common values of the registry population are kept as separate values, all others are grouped as "other". Number of values: **10 distinct raw values** in the registry population (358,733 PCs); **7 classes** after the top-6-plus-other rule; **6 kept inputs** (`pf_role__*`; the frame dropped 1 of the 7). Counts of the scored PCs on 5 Sep by class (ranked, labels not shown): 

| rank_by_scored_count | scored_pcs | share |
|---|---|---|
| 1 | 194,833 | 67.41% |
| 2 | 87,419 | 30.25% |
| 3 | 5,019 | 1.74% |
| 4 | 1,507 | 0.52% |
| 5 | 132 | 0.05% |
| 6 | 104 | 0.04% |
| 7 | 4 | 0.0% |

(A separate input, `pf_store_pc`, is built from the D3 device-table field `provisioning_role` and is not the role field above.)

**Version class (`pf_os`).** Source: registry `operating_system`, mapped by `_os_class` to **7 classes** (win11_ent, win10_ent, win11_pro, win10_pro, win11_other, win10_other, other); all 7 are kept inputs; 6 of the 7 occur among the scored PCs on 5 Sep (24 distinct raw values in the registry population, 16 among those scored). In `DATA_DESCRIPTION_V1.md` (lines 25 and 54) this field is called the operating-system version class.

**Orion problem-event categories (vendor names).** The raw Orion event table (`event_details_daily_log`, column `event_category`) and the daily count table (`d3_events`, columns `ev_*`) use 11 categories. Vendor strings, checked on one raw file (`2026-W32/backfill_extra`, distinct values only): Process Network Latency, WiFi Signal, App Crash, CPU, Network Outage, Memory, Disk Capacity, Disk Latency, Boot Time, Logon Time, System Crash. Columns: `ev_process_network_latency`, `ev_wifi_signal`, `ev_app_crash`, `ev_cpu`, `ev_network_outage`, `ev_memory`, `ev_disk_capacity`, `ev_disk_latency`, `ev_boot_time`, `ev_logon_time`, `ev_system_crash`, plus `ev_no_results` (the vendor's "[no results]" rows), `ev_other_text` (error or exception text instead of a category: sensor, collector and performance-error messages) and `ev_rows` (all events of the PC-day): 14 columns (L0.md line 30; DATA_EXPLAINED.md lines 496-498, which counts "12 named" categories: its own total list names 11 plus the two non-category columns). Of the 146 kept inputs of the group Events, 42 come from the daily-event table (`d3_events`) and 104 from the system-event table (`d3_system_events`; DATA_DESCRIPTION_V1.md line 38 gives 42 for the first).

**The 25 system event numbers (`evid_*` columns of `d3_system_events`) with their Windows event source.** Source: `data/_build/event_id_lookup.csv` (EVENT_LOOKUP.md section 3): provider and level that wrote most of the ID's rows. Events 18 and 86 have no message text in any raw file, so no provider is known. 24 of the 25 are kept inputs in the frame (`evid_18` has no row in `inputs_table.csv`); the mixed-design family "Orion events and Windows system log" holds the same 24.

| event number | Windows event source (provider) | level that wrote most rows |
|---|---|---|
| 0 | Sensor | Error |
| 13 | ACPI | Error |
| 17 | Microsoft-Windows-WHEA-Logger | Warning |
| 18 | (none: no message text in the raw files) | Error |
| 19 | Microsoft-Windows-WHEA-Logger | Warning |
| 20 | Microsoft-Windows-WindowsUpdateClient | Error |
| 37 | Microsoft-Windows-Kernel-Processor-Power | Warning |
| 41 | Microsoft-Windows-Kernel-Power | Critical |
| 86 | (none: no message text in the raw files) | Error |
| 219 | Microsoft-Windows-Kernel-PnP | Warning |
| 500 | Microsoft-Windows-StorDiag | Error |
| 501 | Microsoft-Windows-StorDiag | Error |
| 502 | Microsoft-Windows-StorDiag | Error |
| 503 | Microsoft-Windows-StorDiag | Error |
| 504 | Microsoft-Windows-StorDiag | Error |
| 505 | Microsoft-Windows-StorDiag | Error |
| 506 | Microsoft-Windows-StorDiag | Error |
| 507 | Microsoft-Windows-StorDiag | Error |
| 510 | Microsoft-Windows-StorDiag | Error |
| 1,010 | Microsoft-Windows-Kernel-PnP | Information |
| 4,101 | Display | Warning |
| 7,026 | Service Control Manager | Information |
| 10,110 | Microsoft-Windows-DriverFrameworks-UserMode | Critical |
| 10,111 | Microsoft-Windows-DriverFrameworks-UserMode | Critical |
| 20,003 | Microsoft-Windows-UserPnp | Information |

## e. Text of the ticket vector for the FAISS fix-type assignment, and the sentence model

**Fix-type assignment (`src/ew/kg_v2/fixtypes.py`, KG_V2.md section 2).** The vector of a ticket is built from **one field only: the close notes** (`close_notes`). Steps: close_notes cleaned by `kg.tickets.clean` (missing, blank or "nan" to missing), runs of white space collapsed to one space, trimmed; a ticket enters when the note has 3 or more characters (`fixtypes.py` lines 39-56). Short description and description are **not** read for the fix type. There is therefore no field order. Tickets: the 8 issues, resolved before 7 Sep 2026 (12,025 with a note of 3 or more characters, KG_V2.md line 21). The 50 centres come from Ward clustering of the unit vectors of the 4,359 tickets opened W22-W31 and resolved before 8 Aug with a note (KG_V2.md line 23); every ticket with a note then takes its nearest centre by an exact FAISS `IndexFlatIP` search over the 50 centres (inner product of unit vectors = cosine; `fixtypes.py` lines 171-174).

**Sentence model.** `sentence-transformers/all-MiniLM-L6-v2`, run locally from the cache (offline), 384-dimensional vectors, `max_seq_length` 256, batch size 64, vectors normalised to length 1 (`configs/algorithms.yaml` lines 136-140; `src/ew/algos/embedder/minilm.py`).

**For comparison (not the fix-type text).** The text-neighbour vector of kg_v1 (method B4, the 5 nearest past tickets) is built from three fields in this order, joined by " . " when not empty: short description, description, close notes (`src/ew/kg/tickets.py` lines 21 and 57-59; same model, same FAISS index type). The triage text models of 24-K use the opening text instead (not part of item 3).
