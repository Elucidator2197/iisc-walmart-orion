# reports/mac_check_v1

Aggregate counts only (no PC name, serial, user name, ticket number or ticket text). Written by `docs/build_log/MAC_CHECK_V1_scripts/`; read with `docs/build_log/MAC_CHECK_V1.md` (the answer is its section 0).
Prefixes: `pop_` step 1 (population, identification, ticket links), `tables_` step 2 (what each table holds for Macs), `tickets_` step 3 (tickets and hours), `readiness_` step 4 (rows, positives, inputs, estimate). Classes: Mac = registry exclusion `Mac` or `Mac (retired)`; Windows = the frame's population; Other = the rest. Weeks W16-W36 and tickets opened before 12 Sep 2026 only.

- `pop_all_tickets.csv`: all tickets of the store opened before 12 Sep 2026: count, tickets with no resolved time, hours
- `pop_checks.csv`: population and ticket-link counts of this run against the earlier documents (`equal`)
- `pop_link_concentration.csv`: tickets per PC by class and link rule: most on one PC, median, share on the 10 busiest PCs
- `pop_mac_signals.csv`: how Macs are identified: registry signals (operating system, manufacturer, model, chassis, agreement of the signals) by group, with PC counts
- `pop_p_rule_match.csv`: population P before the cut-off: rows, rows with no link rule found, rows whose PC and opening time are shared with another ticket
- `pop_registry_groups.csv`: registry groups (Windows and Mac, active and retired; Other): PCs, fields present, reading days, eligible PCs, PCs that never reach 7 days
- `pop_ticket_links_by_rule.csv`: tickets and PCs tied by each link rule, by class: all, in P, the 8 issues, the 15 device issues, hours
- `pop_ticket_links_totals.csv`: by class: registry PCs, PCs with readings, PCs and tickets tied, P tickets and P tickets per 1,000 PCs with readings
- `pop_windows_signals.csv`: the registry signals of `pop_mac_signals.csv` for Windows (no Windows PC has a Mac signal)
- `readiness_blocks.csv`: frame rows by group and block (train, validation): eligible PC-Saturdays, cases, healthy rows, rows, concentration on the busiest PCs
- `readiness_checks.csv`: replication of the frame row rules against `saturday_counts.csv` and FRAME_V3.md (`equal`)
- `readiness_estimate.csv`: time and disk estimate of a Mac frame and a Mac direct model, step by step (nothing was built)
- `readiness_estimate_arms.csv`: inputs and scaled fit seconds per arm for Macs, against the registered Windows runs
- `readiness_inputs_by_family.csv`: inputs per family: candidates, kept for Windows, with a Mac source, to recode, near-constant, not available
- `readiness_inputs_by_group.csv`: inputs kept for Windows by group (CORE, EVENTS, NEW, PRESENCE, PROFILE, HISTORY) and their Mac status
- `readiness_inputs_detail.csv`: one row per candidate input (1,114): Windows decision, Mac window share and fill, Mac status and reason
- `readiness_inputs_proxy_check.csv`: the Mac availability rule applied to the Windows figures: kept inputs it passes, dropped inputs it rejects
- `readiness_positives_by_issue.csv`: positive PC-Saturdays per issue, group and block (Mac and Windows), distinct PCs, concentration
- `readiness_presence_apps.csv`: application presence flags: names present per PC-week, Mac against Windows
- `readiness_presence_apps_ranks.csv`: share of PC-weeks in which the application name of each rank (1 to 100) is present, Mac against Windows
- `readiness_registry_fields.csv`: registry fields by group: PCs, usable values, distinct values
- `readiness_saturday_counts.csv`: per Saturday W22-W36 and group: eligible PCs, cases, healthy rows, rows, positives per issue
- `readiness_tickets_cells.csv`: 8-issue tickets that fall in an eligible PC-Saturday or not (1 to 6 days, no reading), by class and block
- `readiness_timing.csv`: seconds of the stages of the readiness step (measured)
- `tables_derived_index.csv`: derived files (case lists, registry base, population P, frame files): rows and PCs by class
- `tables_family_summary.csv`: which families and groups exist for Macs: counts of inputs and a note
- `tables_frame_coverage.csv`: tables that feed frame_v3b: PCs covered, days per PC, share of eligible PCs with 7 or more days in the window, by class
- `tables_frame_fill.csv`: tables that feed frame_v3b: fill of every column by class (W22-W36)
- `tables_frame_index.csv`: tables that feed frame_v3b: source folder, unit, weeks held, columns tested, seconds
- `tables_frame_presence_local_flags.csv`: presence flags of the frame tables: PC-weeks, and PC-weeks with one of the top names, by class
- `tables_frame_summary.csv`: one row per frame table: Mac and Windows coverage, fill summary, verdict, note
- `tables_frame_windows.csv`: tables that feed frame_v3b: share of eligible PCs with a value in the 43-day window before the Saturdays W22, W27, W32 and W36, per column and class
- `tables_other_coverage.csv`: other Orion tables: coverage by class (as `tables_frame_coverage.csv`)
- `tables_other_fill.csv`: other Orion tables: fill of every column by class
- `tables_other_index.csv`: other Orion tables: source folder, unit, weeks held, columns tested
- `tables_other_presence_local_flags.csv`: presence flags of the other tables: PC-weeks, and PC-weeks with one of the top names, by class
- `tables_other_summary.csv`: one row per other table: Mac and Windows coverage, fill summary, verdict, reason
- `tickets_by_block_issue_fits.csv`: tickets and hours by class, block and issue, a ticket counted under every issue it fits
- `tickets_by_block_issue_once.csv`: tickets and hours by class, block and issue, each ticket once
- `tickets_checks.csv`: tickets and hours of this run against FUNNEL_AND_HOURS.md (`equal`)
- `tickets_concentration.csv`: tickets per PC among the 8-issue tickets, by class and block
- `tickets_funnel_by_class.csv`: steps of the ticket funnel by class: tickets, PCs, hours, median, mean, 90th percentile
- `tickets_mac_active_retired.csv`: Mac active against Mac retired: 8-issue and 7 left-out tickets and hours by block
- `tickets_mac_share.csv`: Mac tickets and hours against all, by block and issue (each ticket once), with medians and means (the share columns are rounded to 4 decimals)
