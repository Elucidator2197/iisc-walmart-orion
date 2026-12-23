# Orion Early Warning dashboard (build log, 31 Oct 2026)

Local, view only, on this Mac (localhost). Company data only. No PC name, serial, user name, ticket number or ticket text is shown or stored: a PC is "PC <rank>" for a Saturday with its hardware model and chassis. Test weeks W37-W41 and live weeks W42-W43 are never read; the lists are the validation Saturdays W32-W36 (8 Aug - 5 Sep), the fleet tables W22-W36. No model was trained, fitted or scored; nothing under `results/compare_v1/`, `results/seq_v1/` or `results/runs/` was written (the registry `results/runs/index.csv` and `per_issue.csv` of runs are read only). Streamlit 1.40.2 was installed into `.venv` (it was missing). No git, no tests, no gate, no `make audit`.

## Start

```
streamlit run src/ew/dashboard/app.py          # from the project folder; opens http://localhost:8501
```

`.streamlit/config.toml` (project folder) binds the server to localhost, turns usage statistics off and sets the theme. If the server is not bound to localhost the app shows a warning bar. Stop with Ctrl-C. Code: `src/ew/dashboard/` (`app.py`, `ui.py`, `data.py`, `settings.py`, `build_cache.py`, `views/{saturday,pc,fleet,works}.py`).

## Caches

| command | what | reads | size | when |
|---|---|---|---|---|
| `python -m ew.dashboard.build_cache` | part A: `results/dashboard/{lists,saturdays,by_issue,pc_history}.parquet`, `labels.json`, `build_log.json` | saved results only (list below) | 3.2 MB, about 4 s | can run now (done) |
| `python -m ew.dashboard.build_cache --series` | part B: `results/dashboard/series.parquet`, the 43 daily values ending S-1 of the readings behind each PC's top reasons | the DAILY tables (DuckDB, through `ew.direct_daily.features.load_arrays`) | not built | **only after step 21 has finished** (it is a heavy read of the daily tables); until then page 2 says "series not built yet" |

Part A reads: `results/direct_daily_v1/recommended/validation_scores.parquet` (weekly A4 scores, calibration last 4 weeks = the step-16 setting; one Saturday at a time with a row filter), `results/direct_daily_v1/eligible/universe.parquet`, `results/explain_v1/why_direct.parquet`, `results/tiers_v1/alerts/tier_alerts.pkl`, `results/issue_b_refresh/population/P.parquet` (tickets: issue flags, opened, resolved, hours), `results/frame_v3b/tickets/open_forever_tk.json`, `results/kg_v1/tickets/tickets.parquet`, `results/kg_v2/{fixtypes,eval}/`, `results/link_v2/failures/hf_score_validation.npy`, `results/direct_v1/scores/validation_scores_A4.parquet`. Outside `results/` it reads three columns of the registry (`pcs.parquet`: model, chassis type) and three columns of the device table (`first_seen_days_ago`, W30-W36) for the PCs of the lists: these are the only places for hardware model, chassis and age.

How the list is made: the 5% list of each Saturday (about 14,450 PCs, one issue per PC, open issues left out) ranked by the calibrated chance of the alert issue, ties in the order of the PC universe (as `direct_daily_v1`). Checked: the top 0.25% found this way equals the saved technician tier (3,617 of 3,617 alerts) and the automatic tier (25,396 of 25,396). Tickets: tickets of the 8 issues opened 9 Aug - 6 Sep (the days of the step measures; the last Saturday, 5 Sep, therefore has 2 days of outcomes). Checked: caught tickets add up to the reports exactly (technician 99 with 1,257 h, automatic 81 with 3,536 h, watch list 210 with 4,296 h, top 5% 338 with 11,568 h; 1,127 tickets).

## Pages

**1 This Saturday** (`views/saturday.py`). Picker W36..W32. Tiles: PCs scored; technician list (top 0.25%); automatic list (top 5% with Disk space or Driver reinstall, not in technician); tickets that followed on those lists (same PC, same issue, within 7 days) and their hours; share of the week's tickets with the right issue in the top 3 (every scored PC, tickets of the full Saturday window, first issue in training order). Tabs Technician / Automatic fix / Watch list (top 1%), issue filter, 100 PCs a page; columns rank, PC and model, likely issue (chip), chance (bar and %), main reason in plain words, suggested fix type and team (method B3), what happened (ticket in the window: issue, hours, same issue or not), Open (to page 2). Side cards: tickets by issue with mean hours; silent crashes this week (share of PC-weeks, link to page 3). Source of every number: `lists.parquet`, `saturdays.parquet`, `by_issue.parquet`, `reports/link_v2/hf_hard_failure_weekly_rate.csv`. Note: the top-3 share of the whole 1,359 is 1,152 here against 1,158 in the reports (the reports used the frame-built inputs of the registered run, this page the weekly fleet scores); the difference is a few split thresholds.

**2 One PC** (`views/pc.py`). Chosen from page 1 (Open) or by Saturday and rank. Header: PC, model, chassis, age band, tickets in 90 days (all tickets of the population, and of the 8 issues), likely issue, chance, tier, silent-crash risk. Cards: chance per issue (8 bars, calibrated, with times the fleet average; open issues marked); why this PC (top 3 TreeSHAP reasons, PC value, fleet median, reason group); suggested fix type and suggested team, top 3 each from B3, B2 and G1 with the method named; last 43 days (from part B); tickets on this PC (issue and fix type only, last 12 before and any in the 7 days after).

**3 Fleet health** (`views/fleet.py`). Silent crashes (step 20, `reports/link_v2/hf_*.csv`): share of PC-weeks, share reported as a ticket, ticket weeks with a crash, top-1% precision and lift, weekly share W22-W35, tickets after a crash. Hardware models at risk, chassis, age band (`reports/tiers_v1/part2_*.csv`): tickets per 1,000 PC-weeks with 95% interval, times the fleet, top issue, mean hours, flag (rate over twice the fleet rate and interval low end above 1.5x), at least 200 scorable PCs.

**4 How well it works** (`views/works.py`). RESULTS: headline tiles (right issue in top 3; caught at 1% and 5% with hours and days ahead; right fix type and right team first try, method B3, from `reports/kg_v2/b_end_to_end.csv`), direct against mixed (registry runs), model against the best simple rule outside Slow, per-issue table (`reports/explain_v1`, `reports/tiers_v1`). MODEL LAB: every row of `results/runs/index.csv` (re-read every 20 s); filters architecture, part, algorithm, input set, kind, parameter text; sort by any measure; tick 2-6 runs: main measures side by side, per-issue bars (ROC-AUC, average precision, Brier from the run's `per_issue.csv`), parameters that differ; setup picker (architecture, classifier, detector, fix recommender, input set, parameter overrides) that lists the matching registry runs or prints the exact command (`python -m ew.run --experiment <nearest> --part <part> --algo <name> [--params k=v]`, or the copy-the-experiment-file steps when more than one part differs). It never starts a run.

## "Not available" and what would produce it

| where | why | what produces it |
|---|---|---|
| page 2, silent-crash risk (and page 1 table has no column for it) | the step-20 hard-failure score is saved only for the frame study sample (65,943 PC-Saturdays); 3,928 of the 72,305 list rows have it. It is a raw ranking score (0-1), not a calibrated chance | scoring the hard-failure model on the whole fleet (a step-20 extension; not done here) |
| page 2, G1 (graph) suggestions | PageRank was run only for the step-19e queries (353 alerts of the lists have saved scores) | `python -m ew.kg_v2 evaluate` with the list alerts as queries |
| page 2, "last 43 days" | part B not built | `python -m ew.dashboard.build_cache --series` after step 21; at most the readings among the 3 saved top reasons (installed software, ticket history and profile have no daily series) |
| page 1 silent crashes, W36 (5 Sep) | the label window runs past 6 Sep, the last day the project reads | not producible inside the study window |
| page 1 mean hours of an issue with no resolved ticket that week | no ticket with a resolved time | none |
| page 4 per-issue bars for a run | the run has no `per_issue.csv` (kg runs re-use the classifier's scores) | none needed |

B2 and B3 for the 72,305 list alerts are counted from the saved ticket tables (`results/kg_v1/tickets`, `results/kg_v2/fixtypes`) with the rules of `ew.algos.kg`; on the 353 alerts that also have saved step-19e scores the top-1 agrees for 100% (B3) and 99.2% (B2) of the fix types and 100% / 99.7% for the teams (top-3 as a set 99.4-100%). The saved scores are used where they exist (`fix_source` 2), the counted ones elsewhere (`fix_source` 1). Team names are the support-group names of the ticket store (not people).

## Rebuild and new runs

- New validation scores or tiers: rerun `python -m ew.dashboard.build_cache` (seconds), reload the page.
- Part B: `python -m ew.dashboard.build_cache --series` when no other heavy job runs.
- A run registered by `ew.run` (including step 21) is in `results/runs/index.csv` and appears in the MODEL LAB within 20 s (the table is re-read, no restart). The headline and RESULTS tables read reports, so they change only when a report is rebuilt.

## Checks done

Each of the four pages was run headlessly (Streamlit `AppTest`, no exception) and rendered in Chrome through its DevTools port, the compare view with four runs, then the server was stopped. Free disk 31 GiB (`df`) at start and end (floor 22 GB); the cache build logged 33.6 GB free (Python `shutil`, same disk).
