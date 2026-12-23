# reports/mac_signals_v1: why Macs do not predict (1 Nov 2026)

Aggregate counts, shares and column names only. No device name, serial, user name, IP or MAC address, ticket number or ticket text is in these files. The write-up is `docs/build_log/MAC_SIGNALS_V1.md`; the code is `docs/build_log/MAC_SIGNALS_V1_scripts/`.

## Part A: label check (local files, Mac vs Windows, the 8-issue tickets of train W22-W31 and validation W32-W36)

| file | what it holds |
| :--- | :--- |
| `a0_checks.csv` | 31 checks of this run against the earlier numbers (ticket counts, stored attributes, issue rules): all equal |
| `a1_groups.csv`, `a1_flags.csv` | share of tickets in each step-21b group (a no frame row, b new PC, c not a device fault, d repeat, e+f rest); hours and share closed within 1 h per group |
| `a1_by_issue.csv`, `a1_hours.csv`, `a1_hours_by_issue.csv` | per issue: tickets, not-a-device-fault share, median and mean hours, share closed within 1 h |
| `a1_not_device_fault_types.csv`, `a1_resolution_classes.csv`, `a1_label_coverage.csv` | the resolution classes and the 9 fix types that count as "not a device fault"; label coverage |
| `a1_fix_types_top10.csv` | share of each of the top 10 fix types (over both platforms, and for Macs): Mac, Windows, ratio |
| `a1_channel.csv`, `a1_channel_by_label_and_speed.csv` | contact type and assignment desk: tickets, not-a-device-fault share, hours |
| `a1_new_pc_base_rate.csv` | share of PC-Saturdays that count as "new PC", against the share of tickets |
| `a2_issue_mix.csv`, `a2_issue_category.csv` | which issue each ticket is in, Mac vs Windows (each ticket once, and with the overlaps) |
| `a2_rule_parts.csv`, `a2_rule_part_alone.csv`, `a2_rule_flags.csv` | the issue rules by part (title word, subcategory): tickets they fire on, and the 13 rules where Macs look different |
| `a3_tickets_per_pc.csv`, `a3_busy_pcs.csv`, `a3_busiest_mac_effect.csv` | PCs with many tickets (counts only; PCs are labelled "Mac PC 1", "Windows PC 1", ...) |
| `a3_link_rules.csv`, `a3_link_evidence.csv`, `a3_mac_link_rules_evidence.csv`, `a3_link_rules_without_busiest.csv`, `a3_issue_mix_after_removing_doubtful_links.csv` | how the tickets were tied to PCs, and the evidence that a link is wrong |

## Part B: do Mac-specific signals exist (BigQuery, read-only, counts only, 2026-04-01 to 2026-10-28)

| file | what it holds |
| :--- | :--- |
| `b1_name_search.csv` | the 389 matches of the 12 topics (381 by column name, 8 by table name), by source label: the Orion views (`orion`), a copy of the Orion device table (`orion_copy`), Orion-named test tables and inventory snapshots (`orion_test_view`, `orion_inventory`) and two Tanium test datasets (`tanium_test_1`, `tanium_test_2`). Project and dataset names are not written anywhere |
| `b2_field_coverage.csv` | all 216 columns of the 28 Orion tables: Macs with a row, Macs with a usable value, days per Mac (quartiles), fill rate, daily coverage, days at or above 70%, brief topic, and whether it is already local (by column name) |
| `b3_key_values.csv` | the labels inside the label columns (event categories, performance keys, metric names, adapter types) with Macs, rows, coverage and the local column that holds them |
| `b4_event_evidence_patterns.csv` | text search of the event evidence for the topic words (three searches; only match counts leave BigQuery) |
| `b5_mac_fleet_make_up.csv` | Mac fleet on 2026-10-21: macOS version, build, chip, architecture, hardware model, action lock, reboot required, battery condition, custom tags (values held by 50 or more Macs) |
| `b6_sandbox_inventory_snapshots.csv`, `b6_sandbox_device_copies.csv`, `b6_tanium_test_1_fields.csv` | the Orion-named and Tanium-named tables of the query project: Mac fields of the inventory snapshots, the Orion device-table copy by month, the hardware table of Tanium test dataset 1 |
| `b7_table_summary.csv` | per Orion table: Macs with rows, mean days per Mac, Mac rows, rows per Mac-day |
| `b8_mac_score_variation.csv` | the Mac readings of each performance key: distinct values, quantiles, share at the most common value |
| `b9_topic_summary.csv` | the 12 topics of the brief: fields found, coverage, local status, verdict |
| `bq_query_log.csv` | every query: dry-run bytes, billed bytes, status. 74 queries run (all `done`), 156 dry runs (141 passed, 15 failed on a SQL error and were corrected before any run; a failed dry run bills nothing), 77 distinct names (3 only dry-run: an access check, the Tanium count of devices and the gap-fill sizing); 649.8 GB billed = $3.69; largest query 92.7 GB. The job names of 15 rows were relabelled once after the run to hide dataset names; no byte count, status or time was changed |

## Part C: download

| file | what it holds |
| :--- | :--- |
| `c_screening.csv` | the 68 fields that cover 70% or more of Macs on most days, and why none is downloaded (all are already local by column name) |
| `c_not_local_fields.csv` | the 12 fields with Mac values that have no local column of that name: date and key columns of the flagged-device lists (46.5% of Macs at most, 0 days at 70%) |
| `c_download_manifest.csv` | the manifest: header only, nothing was downloaded (`data/raw/orion/mac_extra/` was not created) |
| `c_gapfill_proposal.csv` | an optional gap-fill (OS version, build, chip for the days before W30): dry-run only, not run |

## Definitions

- **Mac** (Part B): a short host name (`LOWER(SPLIT(computer_name, '.')[0])`) with, on at least one day of the range, a device-table row that has a macOS operating system, an Apple manufacturer or a Mac chassis type, and never a Windows row: 45,929 Macs (36,214 per day, median). It is not the local registry's 47,592 Macs (other period and rule).
- **Usable value**: not NULL and not a missing marker (empty, `No Results`, `Sensor Error`, `Not Collected`, `N/A`, `Unknown`, `TSE-Error...`, -99999, 99999, ...). Every value is read as text because the declared view types are stale.
- **Macs with values**: Macs with at least one usable value in the days read. **Days per Mac**: days with a usable value, over the Macs that have one (quartiles). **Fill rate**: usable rows over Mac rows of the table. **Daily coverage**: Macs with a usable value that day over Macs with a device-table row that day (shown at 100% at most: on a few days a table has rows for slightly more Macs than the device table has).
- **Days read**: 211 days (2026-04-01 to 2026-10-28) for 18 tables; 8 sample Wednesdays for the 3 widest (event details, application performance, installed applications); 8 weekly Wednesdays 09-09 to 10-28 for the 7 tables that hold no Mac row before 09-07.
- **Covers 70% on most days**: daily coverage of 70% or more on more than half of the days read (106 of 211, or 5 of 8).
- **Already local by name**: the column name is held in a local folder (`data/raw/orion`, `data/features`, `data/store/fleet`, `data/incoming`) that carries the same Orion table: *exact name*; or the local data holds a column made from it (for example `bat_cycles` from `battery_cycle_count`): *derived form*. Names only; no local value was read.

## Row counts to remember

216 columns: 68 cover 70% on most days (all already local), 66 have Mac values but less coverage, 82 have no Mac value at all. 17 of the 28 tables hold Mac rows; 11 hold none (Windows event log, hygiene, Wi-Fi, DHCP, GPU, drivers, driver errors, Intune certificates, user profiles, stability predictions and targets).
