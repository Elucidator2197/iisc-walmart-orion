# What the plan has and the code does not (updated in STEP 3B; nothing in the first table is needed to run the plan)

Each line names the plan line and where the code stands. They are not part of any total in `PARAMETERS.md`.

## Built since PREPLAN step 1 (no longer open)

| # | Plan | What the plan says | State of the code |
|---|---|---|---|
| 1 | docs/PLAN.md:730 (8.2) | Fix classifier, Tier 2: "the rest of the 1,933-setting v4 study": 15 similarity measures, 26 classifiers, stacking, prior blends 0.2, 0.4, 0.6 | **Built (STEP 3B)** in `configs/contests/fix_classifier.yaml`: the union of the earlier root-cause study files (v4 and v5 ran the same 1,933 pairs; v6 ran no fix study), 1,729 distinct settings, 1,727 of them new, all Tier 2; the contest has 2,010 settings. Versions per setting: `docs/build_log/FIX_GRID_UNION.csv`; old results: `docs/build_log/FIX_EARLIER_RESULTS.md`. The files hold 24 telemetry and 11 text classifier configurations, not 26 (OQ-83); the 363 feature-set rows per file are not built (OQ-84) |
| 2 | docs/PLAN.md:816 (8.6) | Ticket helper: the earlier 16 ways of fusing ticket text with telemetry risk for triage are Tier 2 | **Built (STEP 3B)** as the contest `ticket_triage` (`configs/contests/ticket_triage.yaml`, `src/ew/triage/`): the 16 ways of `ticketside/fusion.py` `candidates()`, one setting each, 6 candidates, all Tier 2, reference text only, R4 only |
| 3 | docs/PLAN.md:970 (10), 79 | Macs: "Mac log detectors only in Tier 2" | Built in `log_detectors.yaml` (`detectors.group: mac`, source `d3_events`); never run on real Mac data (AG5, OQ-42) and the store has no system-event rows for Macs (PLAN 1273), a property of the data |
| 4 | docs/PLAN.md:1287, 1317 (13 gaps) | Add-on group "disk and SMART" named in 4.4 | **Built (STEP 3C check 10e)** as the add-on group `health_smart` (Tier 1, `configs/contests/addons.yaml` `extra_groups`): daily table from the raw hygiene pull `hygiene_checks_daily_summary` (W31 to W39, 78% of the Windows population a week), `ew/data/addon_tables.py`. Report only (`not_served`): the label gap in the share of rows with data is 2.1 points in W31 after matching on telemetry coverage (limit 2); `results/eda/addons_health_smart_availability_by_label.csv` |
| 5 | docs/PLAN.md:1288, 1318 (13 gaps) | Add-on group "battery" named in 4.4 | **Built (STEP 3C check 10e)** as `health_battery` (Tier 1): daily table from the raw `battery_daily_detail` pull (W31 to W39; 29% of the Windows population have a battery reading, the laptops). Report only (`not_served`): as health_smart for W31, and the share of rows with a battery reading is 11 to 23 points higher for label 1 in every week; `results/eda/addons_health_battery_availability_by_label.csv` |
| 10 | docs/PLAN.md section 12 | `dev` scale for A+B | Built for the rounds: A+B runs in R3 (dev) and R4 (full) with a scale-aware recipe (ROUNDS decision 4, OQ-75); the plain `make run` recipe (`ew/orchestrate/steps.py`) still runs A+B at full scale only |

## Not built, and the plan itself records why (section 13); the project does not need them to run

| # | Plan | What the plan says | State of the code |
|---|---|---|---|
| 6 | docs/PLAN.md:1242 (13 decision 5) | Second embedding model (all-mpnet-base-v2) | Not built, as the plan recommends; also a second small model for EXTENDED_GRIDS was not added (OQ-68) |
| 7 | docs/PLAN.md:1264 (13 gaps), 862 | Knowledge graph: log templates as nodes (LOGGED) and as a factor to switch off | Not built (AG6 decision 2: raw-text availability depends on the label); `drop_factor` has model, os, drv, app, sym and none |
| 8 | docs/PLAN.md:1292 (13 gaps) | Qdrant server result of the HNSW study | "Not measured": no Qdrant server here. The in-process study is measurable: hnswlib 0.8.0 is installed (STEP 3C check 7); only the server row stays "not measured" |
| 9 | docs/PLAN.md:1274, 1275 (13 gaps) | Hand-labelled anomaly windows; public log benchmarks | Not possible / not planned (company data only) |
