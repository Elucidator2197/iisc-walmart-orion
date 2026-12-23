# Studies

*Written by `scripts/write_studies.py` from saved result files. Each study: question, why, method, result with its source file, decision and reason.*

## Prompt 12 (23 Oct): v6 studies, freeze and test

### F1. Failure types

- **Question.** Which device-health issue types does the telemetry rank, and does a model on the visible types only help?
- **Why.** Some types (e.g. a broken screen) may leave no trace in telemetry.
- **Method.** Fold ROC-AUC of the fold models per issue type (positives of the type vs all negatives); 'visible' = above 0.60; a model trained without the other types' cases.
- **Result.** disk or storage 0.856 (64 cases); crash or freeze 0.677 (36 cases); boot or power 0.660 (79 cases); slow performance 0.773 (100 cases); hardware fault 0.782 (311 cases); PC's own network adapter: no cases; visible-only model 0.7638 vs standard 0.7638.
- **Source.** `reports/v6/studies/types.json`
- **Decision.** No separate model.
- **Reason.** Every type ranks above 0.60, so the visible-only model is the standard model.

### F2. Each PC against its own normal

- **Question.** Do z-scores of the last 3 days against the rest of the window and the PC's previous 30 days add?
- **Why.** Candidate inputs for the final model.
- **Method.** Add-on contest on the 4 forward folds with the v6 settings (+0.02 on the mean, better on 3 of 4).
- **Result.** gains [-0.0025, -0.0025, 0.0108, -0.0058], mean -0.0000, better 1/4.
- **Source.** `reports/v6/studies/own_normal.json`
- **Decision.** Not kept
- **Reason.** Add-on rule.

### F3. The PC model inside the model

- **Question.** Does the hardware model's device-health rate (per fold, training weeks only) add as one input?
- **Why.** Candidate inputs for the final model.
- **Method.** Add-on contest on the 4 forward folds with the v6 settings (+0.02 on the mean, better on 3 of 4).
- **Result.** gains [0.0145, 0.0131, 0.0017, 0.0075], mean +0.0092, better 4/4.
- **Source.** `reports/v6/studies/model_rate.json`
- **Decision.** Not kept
- **Reason.** Add-on rule.

### F4. Survival analysis

- **Question.** Do Cox or a random survival forest rank time-to-ticket better than the classifier?
- **Why.** The classifier ignores when the ticket comes.
- **Method.** cohorts on the Wednesday of W35-W39: every population PC with >= min days of data, all PCs with a device-health ticket after the day (to 27 Sep) + 6,000 others (weighted); time = days to the first device-health ticket, censored at 27 Sep (21 Oct is after the cut-off: not read); training cohorts censored at the validation day; Cox (lifelines, penalizer 2.0, the standardised non-constant inputs of the 135), random survival forest (scikit-survival 0.23.1, 200 trees, leaf 20), classifier = the fold's Random Forest
- **Result.** 2026-W36: Cox 0.711, RSF 0.734, classifier 0.730 (541 events); 2026-W37: Cox 0.683, RSF 0.746, classifier 0.754 (399 events); 2026-W38: Cox 0.702, RSF 0.764, classifier 0.771 (222 events); 2026-W39: Cox 0.733, RSF 0.824, classifier 0.830 (83 events); means Cox 0.707, RSF 0.767, classifier 0.771.
- **Source.** `reports/v6/studies/survival.json`
- **Decision.** No survival model.
- **Reason.** The classifier's risk is at least as good.

### F5. Alert-list design

- **Question.** Which list (daily or weekly, 50 / 100 / 500, 7 / 14 / 30 days) has the best precision with at least 3 days of warning?
- **Why.** Fleet-wide, only 0-1 of 50 daily alerts had a device-health ticket in the next days (Prompt 11).
- **Method.** fleet-wide lists from each fold's model (trained on the weeks before) on Mon / Wed / Fri of the validation week; known problems excluded; hits = a linked device-health ticket after the day within the horizon, cut at 27 Sep (effective horizon given); exact fleet counts, so no reweighting needed
- **Result.** chosen weekly (Monday list, kept 7 days), size 50, 14 days: precision 0.025, lift 30.7, recall 0.0062, any-ticket precision 0.030, median warning 6.0 days, 7.0 false alarms a day (18 designs: docs/thesis/MENTOR_SETTINGS.md).
- **Source.** `reports/v6/studies/list_design.json`
- **Decision.** Weekly list of 50, High = top 10 (configs/serving.yaml).
- **Reason.** best precision among designs whose median warning is >= 3 days; few hits, so indicative.

### F6. Locked test and live check (v6, scored once)

- **Question.** How does v6 do on W40-W41 and W42-W43?
- **Why.** The final estimate; PCs never in a store pull were never looked at before.
- **Method.** Frozen v6 vs v5.3, v4 and the PC-model baseline on the same examples; 95% intervals; paired DeLong.
- **Result.** locked test W40-W41: all PCs: v6 0.733 (v5.3 0.699, v4 0.608); locked test W40-W41: unseen PCs: v6 0.731 (v5.3 0.706, v4 0.603); locked test W40-W41: all PCs vs clean negatives: v6 0.734 (v5.3 0.700, v4 0.609); live check W42-W43: all PCs: v6 0.812 (v5.3 0.715, v4 0.629); live check W42-W43: unseen PCs: v6 0.815 (v5.3 0.713, v4 0.613); live check W42-W43: all PCs vs clean negatives: v6 0.813 (v5.3 0.716, v4 0.630); locked test W40-W41: inside the sep_incident_pull pull (device health vs other tickets): v6 0.841 (v5.3 0.950, v4 0.750); locked test W40-W41: inside the option_a_topup pull (device health vs other tickets): v6 0.561 (v5.3 0.625, v4 0.577); live check W42-W43: inside the option_a_topup pull (device health vs other tickets): v6 0.559 (v5.3 0.500, v4 0.912); locked test W40-W41: never-store PCs: v6 0.759 (v5.3 0.676, v4 0.756); locked test W40-W41: never-store PCs, unseen: v6 0.757 (v5.3 0.676, v4 0.755); locked test W40-W41: store PCs: v6 0.682 (v5.3 0.655, v4 0.561); live check W42-W43: never-store PCs: v6 0.703 (v5.3 0.497, v4 0.411); live check W42-W43: never-store PCs, unseen: v6 0.701 (v5.3 0.497, v4 0.411); live check W42-W43: store PCs: v6 0.770 (v5.3 0.679, v4 0.594)
- **Source.** `reports/v6/locked_test/<date>/results.json`
- **Decision.** Reported.
- **Reason.** One scoring.

### F7. The list design on the test weeks

- **Question.** What does the weekly list of 50 catch on W40-W43?
- **Why.** The design was chosen on the folds.
- **Method.** weekly list of 50 on Mondays; horizon 14 days (tickets to 21 Oct)
- **Result.** locked test W40-W41: v6 2 hits, precision 0.020, lift 20.4; PC-model baseline 1 hits; live check W42-W43: v6 1 hits, precision 0.010, lift 23.5; PC-model baseline 1 hits
- **Source.** `reports/v6/test_list_design.json`
- **Decision.** Reported.
- **Reason.** One scoring.

### F8. Reproduction run

- **Question.** Does run_all.py reproduce v6 from the examples to the locked test?
- **Why.** A thesis result must be reproducible from the code and the store.
- **Method.** `ORION_VARIANT=v6r python run_all.py --from examples --to locked_test` into new dated folders; compare.
- **Result.** examples identical (38,828 rows, max input difference 0.0); decisions equal True; best fold-mean difference 1.0e-06; test predictions identical True (max difference 7.8e-16); stage minutes examples 2.3, input_groups 4.2, choose_settings 56.0, train_freeze 3.1, locked_test 14.7.
- **Source.** `reports/v6/reproduction.json`
- **Decision.** Reproducible.
- **Reason.** Same examples, settings and predictions.

## Prompt 11 (23 Oct): the uniform fleet (v6)

### U1. Fleet store parsing

- **Question.** Does the SQL version of ingest's parsing give the same daily readings?
- **Why.** The fleet (345k PCs a week) is built with DuckDB, not the Python parser of the store.
- **Method.** Build W35 from the raw fleet file; compare the 15 readings with data/daily/telemetry on the PC-days in both.
- **Result.** 146,152 shared PC-days: event and crash counts agree 100%, the other readings 99.71-99.94% (the rest: duplicate rows, max vs last value). Every store PC of W35 (31,918) is in the fleet download. W31-W39 built: 85,254,662 PC-days.
- **Source.** `data/fleet/_build.json`, `runs/2026-10-23_fleet/build_fleet_store.log`
- **Decision.** Use data/fleet/ for v6.
- **Reason.** Same values as the store; built in 2 minutes with little memory.

### U2. Population

- **Question.** Which fleet PCs are in the model's population?
- **Why.** The product scores store Windows PCs; the fleet download holds every monitored device.
- **Method.** Windows, not virtual, not an ambiguous name, chassis type among those of >= 20 store PCs.
- **Result.** 303,299 of 373,884 PCs in; out: Mac 39,996, virtual machine 29,380, chassis type not among store PCs 1,086, not Windows 113, ambiguous name (case variants with disjoint serials) 10. In: {'Desktop': 169257, 'Notebook': 103591, 'Convertible': 11486, 'Mini PC': 10078, 'All-in-One': 2358, 'Mini Tower': 2355, 'Space Saving': 2324, 'Laptop': 970, 'Lunch Box': 880}.
- **Source.** `reports/v6/population.json`, `data/fleet/pcs.parquet`
- **Decision.** Population fixed for v6.
- **Reason.** Macs and virtual machines have no store-PC counterpart and different telemetry.

### U3. Labels and ticket links

- **Question.** How many device-health cases does each link type add?
- **Why.** PC names in ticket text could not be used before (PCs were downloaded because of their tickets); in one uniform download they cannot bias who is in the data.
- **Method.** v5 labels (DECISION.md rules) joined after the download; links: full name, short name, serial (current rule), then a PC name in the ticket text matching exactly one fleet PC.
- **Result.** Tickets to the cut-off linked to population PCs: 11,552 ({'full name': 4129, 'text name': 3895, 'serial': 3528}); device-health training cases by link: {'text name': 325, 'serial': 284, 'full name': 173}.
- **Source.** `reports/v6/population.json`
- **Decision.** Keep the text-name links.
- **Reason.** They add about 42% of the cases and are safe in a uniform download.

### U4. Examples and sampling

- **Question.** How many examples, and what is the positive rate?
- **Why.** 300k PCs cannot all be training examples; device-health cases are rare.
- **Method.** v5.3's example design; every device-health case and >= 50 others per case per week (salted hash); sample_weight = 1 / rate.
- **Result.** 2026-W35: 9,289 examples, 188 device health, fleet rate 0.0054; 2026-W36: 7,879 examples, 157 device health, fleet rate 0.0052; 2026-W37: 8,003 examples, 163 device health, fleet rate 0.0054; 2026-W38: 7,275 examples, 147 device health, fleet rate 0.0053; 2026-W39: 6,382 examples, 127 device health, fleet rate 0.0052; sampling {"2026-W35": 0.2604, "2026-W36": 0.2574, "2026-W37": 0.2604, "2026-W38": 0.2604, "2026-W39": 0.2565}.
- **Source.** `reports/v6/population.json`, `data/examples_v6/`
- **Decision.** Use the sample; reweight precision with sample_weight.
- **Reason.** Per-week ROC-AUC does not change under uniform sampling of the negatives.

### U5. Pull check: store PCs inside the fleet

- **Question.** Can the 135 inputs tell the store PCs from the other fleet PCs?
- **Why.** To confirm the population is uniform: every v6 PC comes from one download.
- **Method.** Training negatives; quick check model (Hist Gradient Boosting, 5-fold CV).
- **Result.** ROC-AUC 0.6541; top inputs ['uptime_mean', 'event_netlat_mean', 'mem_util_min', 'cpu_util_std', 'event_netlat_min'].
- **Source.** `reports/v6/population.json`
- **Decision.** Population is uniform by construction; the store PCs are a non-random subset of it.
- **Reason.** Store PCs were partly picked through tickets (sep_incident_pull, option_a_topup), so they differ from the fleet.

### U6. Input groups for the fleet

- **Question.** Which groups does the fleet data support, and how well covered?
- **Why.** Prompt 6 groups were built on store PCs from the store's extra tables.
- **Method.** Same metrics where the fleet has the columns, from the raw fleet files (W31-W39) for the example PCs.
- **Result.** health_smart 38 inputs, has data 100%; health_battery 20 inputs, has data 100%; health_driver_errors 11 inputs, has data 100%; health_top_process 11 inputs, has data 100%; health_wifi 11 inputs, has data 100%; health_app_perf 20 inputs, has data 15%; network_adapter 56 inputs, has data 100%; network_dhcp 20 inputs, has data 100%; health_system_events 47 inputs, has data 100%; eventlog 42 inputs, has data 100%; health_event_details 20 inputs, has data 15%; versions 26 inputs, has data 100%; static 5 inputs, has data 100%; profile 7 inputs, has data 100%. Not built: personal (identifiers, leaky); BIOS / driver ages (dates not in the fleet pull); DHCP IPs (not in the fleet pull).
- **Source.** `runs/2026-10-23_v6_features/`, `data/features_v6/`
- **Decision.** Use these groups in the add-on contests.
- **Reason.** Every group the fleet data supports.

### U7. Window contest

- **Question.** How many days of history, how many days of data, with which tree family?
- **Why.** v5.3 showed the window study must try both tree families.
- **Method.** 14 / 30 / 45 days x 3 / 7 days, Random Forest (v4) and Extra Trees (v5.3), missing-reading fix, 4 forward folds.
- **Result.** Best Extra Trees 45 / 7: 0.7635; range 0.7395-0.7635.
- **Source.** `outputs/tuning_v6/runs/2026-10-23/1_windows_results.json`
- **Decision.** Window {'lookback': 45, 'min_coverage': 7}.
- **Reason.** Highest fold mean. Telemetry starts 27 Jul, so 45-day windows of early W35 examples are shorter.

### U8. Prediction model contest

- **Question.** Which algorithm and settings rank device-health PCs best?
- **Why.** New population; LightGBM and XGBoost now installed.
- **Method.** Every algorithm and grid (393 settings), 4 forward folds, missing-reading fix on every candidate; optional families must win by the add-on rule.
- **Result.** Random Forest 0.7638; Extra Trees 0.7635; XGBoost 0.7622; LightGBM 0.7604; Hist Gradient Boosting 0.7560; Logistic Regression 0.7201; SGD 0.7192; Linear SVM 0.7081; Decision Tree 0.7012; K-Nearest Neighbors 0.6782; Gaussian NB 0.6467; Baseline (most frequent) 0.5000
- **Source.** `outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json`
- **Decision.** Random Forest.
- **Reason.** Highest fold mean (optional families: +0.02 rule).

### U9. Onset features

- **Question.** Does the onset features step help on the uniform folds?
- **Why.** Part of the full retune.
- **Method.** As in the earlier tuning runs (study code unchanged), on the v6 folds.
- **Result.** mean gain +0.0039, better on 3 of 4 weeks (adopt at +0.02).
- **Source.** `outputs/tuning_v6/runs/2026-10-23/9_onset_results.json`
- **Decision.** {'onset': False}
- **Reason.** Study rule (adopt only on +0.02 and the fold rule; calibration by Brier on the folds).

### U10. Device profile

- **Question.** Does the device profile step help on the uniform folds?
- **Why.** Part of the full retune.
- **Method.** As in the earlier tuning runs (study code unchanged), on the v6 folds.
- **Result.** mean gain +0.0192, better on 4 of 4 weeks (adopt at +0.02).
- **Source.** `outputs/tuning_v6/runs/2026-10-23/10_profile_results.json`
- **Decision.** {'profile': False}
- **Reason.** Study rule (adopt only on +0.02 and the fold rule; calibration by Brier on the folds).

### U11. Calibration

- **Question.** Does the calibration step help on the uniform folds?
- **Why.** Part of the full retune.
- **Method.** As in the earlier tuning runs (study code unchanged), on the v6 folds.
- **Result.** development Brier: raw 0.0211, chosen (Logit scaling) 0.0192; methods tried: None (raw score), Platt (sigmoid on score), Logit scaling, Beta calibration, Histogram binning (10 equal-mass bins), Isotonic regression, CV ensemble + sigmoid (sklearn CalibratedClassifierCV), CV ensemble + isotonic (sklearn CalibratedClassifierCV).
- **Source.** `outputs/tuning_v6/runs/2026-10-23/8_calibration_results.json`
- **Decision.** {'method': 'logit', 'tiers': 'cumulative'}
- **Reason.** Study rule (adopt only on +0.02 and the fold rule; calibration by Brier on the folds).

### U12. Add-on contests

- **Question.** Does any input group add to the 135 telemetry inputs?
- **Why.** Groups never helped on store PCs; the fleet is larger and uniform.
- **Method.** One contest per group with the chosen settings; +0.02 on the mean and better on 3 of 4 weeks; has-data rules (coverage by week and class); the sub-pull check of 8d does not apply (one pull).
- **Result.** eventlog +0.0051 (4/4); health_smart +0.0031 (4/4); health_driver_errors -0.0004 (2/4); health_top_process +0.0094 (4/4); health_system_events -0.0030 (1/4); health_battery +0.0073 (4/4); health_wifi -0.0026 (1/4); profile +0.0096 (4/4); network_dhcp +0.0013 (2/4); static -0.0026 (1/4); network_adapter +0.0073 (3/4); versions +0.0077 (2/4); health_app_perf +0.0172 (3/4); health_event_details +0.0172 (4/4); risk + PC-model rate +0.0129
- **Source.** `runs/2026-10-23_v6_addons/progress.json`
- **Decision.** Kept: none.
- **Reason.** Add-on rule.

### U13. Earlier settings and the PC-model baseline on the v6 folds

- **Question.** How do v4's and v5.3's settings and the PC-model baseline score on the same folds?
- **Why.** Reference points for the retuned v6 settings.
- **Method.** Same examples and folds; settings as frozen before.
- **Result.** v4 settings 0.7573; PC-model baseline 0.7281; v5.3 settings 0.7578
- **Source.** `reports/v6/baselines_folds.json`
- **Decision.** Reported only.
- **Reason.** The choice is made by the contests above.

### U14. Tiers for a fleet-wide daily list

- **Question.** Which calibrated probabilities give the alert budget per day across the fleet, and what do they catch?
- **Why.** A fleet-wide list scores ~290k PCs a day; the budget is fixed in configs/serving.yaml (10 High, 50 High + Elevated, cumulative).
- **Method.** Per fold: the calibrated fold model scores every population PC on the Wednesday of the validation week (known problems excluded); thresholds = the 10th and 50th highest probabilities. A first estimate from the weighted sample was dropped (budget far below the sample's resolution).
- **Result.** 2026-W36: High 0.381, Elevated 0.312, device health in top 10 / 50 0 / 1 (fleet rate 0.0010 over 14 d); 2026-W37: High 0.208, Elevated 0.185, device health in top 10 / 50 0 / 0 (fleet rate 0.0009 over 14 d); 2026-W38: High 0.310, Elevated 0.264, device health in top 10 / 50 0 / 0 (fleet rate 0.0006 over 12 d); 2026-W39: High 0.379, Elevated 0.291, device health in top 10 / 50 0 / 1 (fleet rate 0.0002 over 5 d)
- **Source.** `reports/v6/fleet_tiers.json`
- **Decision.** Mean thresholds {"High": 0.319, "Elevated": 0.263}; the rank rule stays (exactly the budget a day); recorded for the freeze, not served.
- **Reason.** The budget fits by construction; the thresholds move between folds (0.19-0.38), so a fixed cut-off would not. At fleet scale 0-1 of the 50 daily alerts had a device-health ticket in the next days.

## Prompt 11b (23-24 Oct): history download and callers

### H1. Disk space for the history

- **Question.** How much space does the history need, and what can be freed without touching data or evidence?
- **Why.** Free space was 23.7 GB against a 15 GB floor, 8 GB of working room for Prompt 11c and a download of about 3.5 GB.
- **Method.** Dry runs and a measured bytes-per-row for the size; a list of the biggest folders; only rebuildable non-evidence files considered.
- **Result.** Free space 23.69 GB -> 32.82 GB by removing the npm download cache (9.0 GB, outside the project). Nothing in the project was deleted; the v6r intermediates are 0.15 GB; 0.83 GB of older raw files are covered by fleet_uniform and were not moved.
- **Source.** `runs/2026-10-23_pull/disk_cleanup_fleet_history.csv`, `superseded_raw_candidates.csv`
- **Decision.** Remove the npm cache only; ask before moving raw files (none worth moving).
- **Reason.** Smallest removal that meets the target (about 26.5 GB), with no effect on data.

| value tried | free GB after | kept |
|---|---|---|
| nothing (start) | 23.69 | - |
| remove ~/.npm/_cacache (9.0 GB) | 32.82 | yes |
| delete v6r intermediates (0.15 GB) | +0.15 | no: too small |
| delete data/daily/extra (2.6 GB, rebuildable) | +2.6 | no: store-PC studies read it |
| move older raw pulls (0.83 GB) | +0.83 | no: needs approval, no external volume |

### H2. How far back the sources go

- **Question.** What is the earliest day in each Orion core table and the earliest ticket the ServiceNow API returns?
- **Why.** The readings start on 27 Jul and the tickets on 24 Aug, which caps the look-back window and leaves 5 training weeks.
- **Method.** One count query per Orion core table (1.7-2.9 GB scanned, $0.01-0.02 each); ServiceNow day counts with five `date_filter` settings and a binary search on the day.
- **Result.** Orion: 2025-09-08 in all four tables (322 days before 27 Jul, about 334k PCs a day). ServiceNow: 2016-10-11. The "Last 60 days" setting of the earlier pulls cuts old days: 23 Aug 6,246 tickets with it and 8,826 without; 1 Jun 771 against 17,837.
- **Source.** `runs/2026-10-23_pull/earliest_days_*.csv`, `snow_probe_counts.csv`
- **Decision.** Pull Orion from 1 May and tickets from 1 Jun (the caps); use "Last 365 days".
- **Reason.** Both sources go further back than the requested caps; the old filter would have returned partial days.

| Orion table | earliest day | days before 27 Jul |
|---|---|---|
| device_daily_detail | 2025-09-08 | 322 |
| device_performance_daily_summary | 2025-09-08 | 322 |
| device_performance_event_daily_summary | 2025-09-08 | 322 |
| application_crash_daily_log | 2025-09-08 | 322 |

| day | (none) | Last 180 days | Last 365 days | Last 60 days | Last 90 days |
|---|---|---|---|---|---|
| 2026-06-01 | 17837 | 17837 | 17837 | 771 | 1157 |
| 2026-07-15 | 15522 | 15522 | 15522 | 902 | 3455 |
| 2026-08-20 | 17022 | 17022 | 17022 | 12134 | 17022 |
| 2026-08-23 | 8826 | 8826 | 8826 | 6246 | 8826 |
| 2026-08-24 | 15812 | 15812 | 15812 | 15465 | 15812 |
| 2026-08-25 | 17055 | 17055 | 17055 | 17055 | 17055 |

### H3. Orion history, SQL against the local reader

- **Question.** Does the BigQuery version of the cleaning give the same daily readings as the local reader?
- **Why.** The history is reduced to one row per PC per day in BigQuery to keep it small; a different value would silently change the model inputs.
- **Method.** Query for 27-29 Jul (all PCs), compared on 50,746 PC-days of a 5% hash sample (19,131 PCs) with `ingest._read_table` run on the raw fleet_uniform rows; then the same raw rows with the same `parse_value` and the maximum over duplicate rows.
- **Result.** Event and crash counts: 0 differences. Performance and device readings, last-row rule: 358 PC-days differ (0.71%), all with 2-7 duplicate raw rows; PC-days with one row: 0 differences. Maximum rule: 0 differences on all 15 readings.
- **Source.** `runs/2026-10-23_pull/state_fleet_history.json`, `history_test_differences.csv`
- **Decision.** Full pull with the maximum rule (as the fleet store).
- **Reason.** The cleaning matches exactly; only the choice among conflicting duplicate rows differs, and the maximum is deterministic.

| reading | PC-days different: last-row rule | PC-days different: maximum rule |
|---|---|---|
| perf_score | 166 | 0 |
| cpu_util | 177 | 0 |
| cpu_kernel | 156 | 0 |
| cpu_queue | 0 | 0 |
| mem_util | 190 | 0 |
| mem_pressure | 2 | 0 |
| disk_pct | 177 | 0 |
| disk_free | 186 | 0 |
| uptime | 173 | 0 |
| event_total | 0 | 0 |
| event_netlat | 0 | 0 |
| event_appcrash | 0 | 0 |
| event_mem | 0 | 0 |
| event_netoutage | 0 | 0 |
| crash_count | 0 | 0 |

### H4. Orion history pull

- **Question.** How many days and PCs of the 15 readings exist from 1 May to 26 Jul?
- **Why.** More look-back and more training weeks.
- **Method.** One BigQuery query (42.0 GB scanned, $0.26), one file per ISO week, newest first, gzip while writing, sha256 verified; estimate 0.75 GB.
- **Result.** 13 weeks, 87 days (1 May - 26 Jul), 27,661,074 PC-days, 0.48 GB; 0 mismatches over the files; 1,379,706 rows of PCs outside the fleet list dropped.
- **Source.** `runs/2026-10-23_pull/state_fleet_history.json`, `data/incoming/PULL_MANIFEST.csv`
- **Decision.** Kept; filed later with the other pulls.
- **Reason.** Complete to the cap; no disk stop needed.

| week | days | PCs | rows | MB gz |
|---|---|---|---|---|
| 2026-W30 | 2026-07-20..2026-07-26 | 341,724 | 2,352,147 | 40 |
| 2026-W29 | 2026-07-13..2026-07-19 | 333,484 | 2,309,135 | 41 |
| 2026-W28 | 2026-07-06..2026-07-12 | 329,622 | 2,278,738 | 40 |
| 2026-W27 | 2026-06-29..2026-07-05 | 325,517 | 2,258,114 | 39 |
| 2026-W26 | 2026-06-22..2026-06-28 | 323,237 | 2,235,865 | 39 |
| 2026-W25 | 2026-06-15..2026-06-21 | 319,957 | 2,219,659 | 38 |
| 2026-W24 | 2026-06-08..2026-06-14 | 317,699 | 2,206,823 | 38 |
| 2026-W23 | 2026-06-01..2026-06-07 | 316,227 | 2,194,440 | 38 |
| 2026-W22 | 2026-05-25..2026-05-31 | 314,770 | 2,184,685 | 38 |
| 2026-W21 | 2026-05-18..2026-05-24 | 313,733 | 2,178,576 | 38 |
| 2026-W20 | 2026-05-11..2026-05-17 | 312,295 | 2,167,338 | 38 |
| 2026-W19 | 2026-05-04..2026-05-10 | 310,200 | 2,154,769 | 38 |
| 2026-W18 | 2026-05-01..2026-05-03 | 307,891 | 920,785 | 16 |

### H5. ServiceNow history

- **Question.** How many weeks of tickets before W35 can be pulled in 2 hours?
- **Why.** The tickets start on 24 Aug; older tickets add training weeks.
- **Method.** Same fields, paging and checks as Prompt 5e, newest week first, date_filter "Last 365 days", 7 threads, clock stops new weeks at 2 hours.
- **Result.** 12 weeks, W34 to W23 (1 Jun), 1,209,085 tickets in 105 minutes; every day's API total equals the rows written; 0 file mismatches.
- **Source.** `runs/2026-10-23_pull/state_snow_history.json`, `pull_snow_history.log`
- **Decision.** Kept.
- **Reason.** Complete to 1 Jun inside the limit.

| week | tickets | PCs named | MB gz |
|---|---|---|---|
| 2026-W34 | 100,610 | 9182 | 62.1 |
| 2026-W33 | 99,660 | 9260 | 61.5 |
| 2026-W32 | 102,055 | 10559 | 61.4 |
| 2026-W31 | 103,663 | 10478 | 61.7 |
| 2026-W30 | 107,055 | 9448 | 62.9 |
| 2026-W29 | 94,488 | 8772 | 58.8 |
| 2026-W28 | 97,605 | 10474 | 59.6 |
| 2026-W27 | 96,472 | 9317 | 58.4 |
| 2026-W26 | 96,901 | 8488 | 59.3 |
| 2026-W25 | 103,079 | 9956 | 62.6 |
| 2026-W24 | 103,126 | 9878 | 62.5 |
| 2026-W23 | 104,371 | 8227 | 62.7 |

### H6. Callers and PC users

- **Question.** Can a ticket's caller be matched to the user logged in on a PC?
- **Why.** Prompt 11d tests linking tickets by caller.
- **Method.** Orion's most frequent logged-in user per PC and week (BigQuery, 6.5 GB, $0.04, 1 May - 21 Oct); shapes and match counts for the 871,174 tickets of W35-W43 (shapes and counts only, no names printed); one attempt at a ServiceNow user route.
- **Result.** Orion: user for 385,535 of 385,651 fleet PCs; 8,582,101 PC-weeks. Callers: 41% id.suffix, 34% bare id, 21% one constant name, 1.5% email. Bare ids equal the PC's own logged-in user for 80% of linked tickets; id.suffix: 1 of 7,204. ServiceNow user table: could not be run (no route).
- **Source.** `runs/2026-10-23_pull/caller_check.json`, `caller_check_by_week.csv`
- **Decision.** Use bare-id callers as they are (80% match on the ticket's own PC); id.suffix (41% of tickets) and emails (619 of 13,286 match) need the user table or an export.
- **Reason.** Measured match rates.

| caller form | tickets | caller id equals some Orion user | share |
|---|---|---|---|
| id.suffix | 356776 | 866 | 0.2% |
| bare id | 298804 | 241544 | 80.8% |
| email | 13286 | 619 | 4.7% |

| value tried | result |
|---|---|
| ServiceNow gateway /user/list | HTTP 400 |
| ServiceNow gateway /sys_user/list | HTTP 400 |
| ServiceNow gateway /incident/user | HTTP 400 |

## Prompt 11c studies (24 Oct 2026)

### C0b. Caller link confirmation

- **Q:** Does the 11d2 caller link gain hold with full v6 settings and paired bootstrap?
- **Result:** Mean gain +0.0066 (down from +0.0116). CI [-0.0006, +0.0147] includes 0. 3/4 folds improve.
- **Decision:** DROP caller links. Revert to name links only.
- **Reason:** Bootstrap CI includes 0; the +0.0116 was biased upward by selection from 36 variants.

| fold | val_week | auc_caller | auc_name | gain |
|------|----------|-----------|---------|------|
| 1 | 2026-W36 | 0.7490 | 0.7317 | +0.0174 |
| 2 | 2026-W37 | 0.7260 | 0.7310 | -0.0050 |
| 3 | 2026-W38 | 0.7742 | 0.7625 | +0.0117 |
| 4 | 2026-W39 | 0.7664 | 0.7642 | +0.0023 |
| **mean** | | | | **+0.0066** |

Bootstrap (1,000 resamples): 95% CI [-0.0006, +0.0147].

Source: `runs/2026-10-24_11c/step0_checks.json`

---

### C0c. AUC discrepancy

- **Q:** Why does 11d2's step6 baseline (~0.70) differ from v6's baselines (0.764)?
- **Result:** The gap (0.061) comes from three sources:
  1. **Label difference (dominant):** step6 re-derives labels from name-linked DH tickets only, finding ~104 positives per validation week vs ~157 in examples_v6. ~40% fewer positives.
  2. **Expanding forward folds (significant):** step6 fold 1 trains on only W35 (9,289 examples, 115 positives), yielding AUC 0.626 that pulls the 4-fold mean down. step7e uses 5-fold leave-one-week-out with 30,000+ examples per fold.
  3. **Fewer trees (minor):** step6 uses 200 trees vs 400; typically < 0.005 AUC effect.
- **Decision:** Explained; no action.

| setting | AUC |
|---------|-----|
| step6 baseline (name-linked, expanding, 200 trees) | 0.7005 |
| step7e baseline (all labels, leave-one-out, 400 trees) | 0.7612 |
| discrepancy | 0.0608 |

step6 fold AUCs: 0.6263, 0.7070, 0.7177, 0.7508

Source: `runs/2026-10-24_11c/step0_checks.json`

---

### C0d. Upper bound

- **Q:** What does the "any ticket" AUC 0.972 upper bound actually count?
- **Result:** `label_any` = binary indicator of whether the PC had ANY ServiceNow incident linked by hostname in the 14-day forward window. AUC 0.972 against `label_hw` (device-health truth). 29.7% of all-ticket PCs also file a device-health ticket.
- **Decision:** Reported. It is unknowable at scoring time: you cannot predict which PCs will file a support ticket next week.

| baseline | AUC |
|----------|-----|
| any_ticket | 0.9716 |
| v6_model | 0.7612 |
| hw_model_rate | 0.7309 |
| disk_pct_max | 0.5980 |
| crash_count_sum | 0.5588 |

Source: `runs/2026-10-24_11c/step0_checks.json`

---

### C0e. Driver/app names

- **Dry run:** 1,989 GB ($12.43). Pull completed: drivers 415 GB ($2.59), apps 1,574 GB ($9.84).
- **6a tests (driver/app presence flags):**

| group | inputs | mean_gain | folds improved | kept |
|-------|--------|-----------|----------------|------|
| drivers_top20 | 20 | +0.0023 | 2/4 | no |
| drivers_top50 | 50 | +0.0154 | 4/4 | no |
| drivers_top100 | 100 | +0.0172 | 4/4 | no |
| apps_top20 | 20 | -0.0012 | 1/4 | no |
| apps_top50 | 50 | +0.0032 | 4/4 | no |
| apps_top100 | 100 | +0.0104 | 4/4 | no |
| **all_top100** | **200** | **+0.0217** | **4/4** | **YES** |

- **6b version changes:** 3 inputs, mean_gain +0.008 (4/4) -- fails add-on rule.
- **6c ticket-rate versions (cross-fitted DH rate):**

| sub-group | mean_gain | folds improved | kept |
|-----------|-----------|----------------|------|
| all | +0.0148 | 3/4 | no |
| drivers | +0.0037 | 2/4 | no |
| apps | +0.0113 | 3/4 | no |

- **7A combined (profile + OS-build flags + profile DH rates + driver/app):** +0.0313 (4/4) -- PASSES. Without driver/app: +0.003 (2/4). Marginal driver/app effect: +0.028.
- **7C with driver/app pool (475 features):**

| top-k | mean_gain | folds improved | kept |
|-------|-----------|----------------|------|
| top25 | +0.0223 | 3/4 | YES |
| top50 | +0.0223 | 3/4 | YES |
| top100 | +0.0257 | 4/4 | YES |
| top200 | +0.0294 | 4/4 | YES |

Rule: mean gain >= +0.02 and better on at least 3 of 4 validation weeks.

Source: `runs/2026-10-24_11c/step0e_fleet_names.json`, `runs/2026-10-24_11c/step0e_driver_app_features.json`

---

### C1. Extended training data

- **Q:** How many additional weeks of examples can be built?
- **Result:** 12 additional weeks (W23-W34) built. 2,625 DH cases total across those weeks.
- **Decision:** Built for use in steps 2-4.

| week | dh_cases | total_examples |
|------|----------|---------------|
| W23 | 284 | 14,324 |
| W24 | 235 | 11,849 |
| W25 | 209 | 10,566 |
| W26 | 240 | 12,093 |
| W27 | 261 | 13,161 |
| W28 | 234 | 11,766 |
| W29 | 220 | 11,084 |
| W30 | 231 | 11,611 |
| W31 | 239 | 12,024 |
| W32 | 145 | 7,257 |
| W33 | 128 | 6,424 |
| W34 | 199 | 10,032 |

Source: `runs/2026-10-24_11c/step1_extended_examples.json`

---

### C2. Learning curve

- **Q:** Does adding more training weeks improve AUC?
- **Result:** Flat. 5 weeks (0.7639) is essentially equal to all weeks (0.7641). More data does not help.
- **Decision:** Training data volume is not the bottleneck.

| config | n_training_weeks | fold W36 | fold W37 | fold W38 | fold W39 | mean AUC |
|--------|-----------------|----------|----------|----------|----------|----------|
| a_last5 | 5 | 0.7817 | 0.7150 | 0.7723 | 0.7865 | 0.7639 |
| b_last9 | 9 | 0.7632 | 0.7283 | 0.7838 | 0.7705 | 0.7614 |
| c_last13 | 13 | 0.7634 | 0.7473 | 0.7654 | 0.7645 | 0.7602 |
| d_all | all | 0.7634 | 0.7450 | 0.7749 | 0.7731 | 0.7641 |

Source: `runs/2026-10-24_11c/step2_learning_curve.json`

---

### C3. Wide window test

- **Q:** Which feature window (lookback x min_coverage x algorithm) is best?
- **Result:** 50 configs tested: 7 windows (7/14/21/30/45/60/90 days) x valid min_coverage values x 2 algorithms (RF, ET). Best: 90d/7/ET AUC 0.7859 (v6 was 45d/7/RF 0.7638, delta +0.0221).
- **Decision:** Longer windows consistently help. ET increasingly outperforms RF at longer windows.

Top 10 configs by AUC:

| lookback | min_cov | algorithm | cv_auc |
|----------|---------|-----------|--------|
| 90 | 7 | ET | 0.7859 |
| 90 | 21 | ET | 0.7840 |
| 90 | 14 | ET | 0.7807 |
| 90 | 3 | ET | 0.7802 |
| 60 | 7 | ET | 0.7782 |
| 60 | 14 | ET | 0.7777 |
| 60 | 21 | ET | 0.7766 |
| 60 | 3 | ET | 0.7739 |
| 45 | 14 | ET | 0.7724 |
| 45 | 7 | ET | 0.7717 |

Window means (averaging over min_cov and algorithm):

| lookback | mean AUC (ET) | mean AUC (RF) |
|----------|-------------|-------------|
| 7d | 0.7417 | 0.7473 |
| 14d | 0.7486 | 0.7567 |
| 21d | 0.7477 | 0.7560 |
| 30d | 0.7649 | 0.7641 |
| 45d | 0.7700 | 0.7659 |
| 60d | 0.7766 | 0.7671 |
| 90d | 0.7827 | 0.7676 |

Source: `runs/2026-10-24_11c/step3_wide_windows.json`

---

### C4a. Algorithm contest

- **Q:** Which algorithm family wins on the 11c data (45d window, 11e extras)?
- **Result:** 393 settings across 12 families. Winner: XGBoost 0.7818, then ET 0.7805, RF 0.7768.
- **Note:** Was run with 45d features, not the 90d winner from step 3.

| rank | algorithm | best AUC | fold 1 | fold 2 | fold 3 | fold 4 |
|------|-----------|----------|--------|--------|--------|--------|
| 1 | XGBoost | 0.7818 | 0.7681 | 0.7603 | 0.8110 | 0.7879 |
| 2 | Extra Trees | 0.7805 | 0.7626 | 0.7490 | 0.8032 | 0.8072 |
| 3 | Random Forest | 0.7768 | 0.7611 | 0.7505 | 0.7991 | 0.7966 |
| 4 | LightGBM | 0.7740 | -- | -- | -- | -- |
| 5 | Hist GB | 0.7736 | -- | -- | -- | -- |
| 6 | Logistic Reg | 0.7666 | -- | -- | -- | -- |
| 7 | SGD | 0.7594 | -- | -- | -- | -- |
| 8 | Linear SVM | 0.7445 | -- | -- | -- | -- |
| 9 | Decision Tree | 0.7107 | -- | -- | -- | -- |
| 10 | KNN | 0.6979 | -- | -- | -- | -- |
| 11 | Gaussian NB | 0.6865 | -- | -- | -- | -- |
| 12 | Baseline | 0.5000 | -- | -- | -- | -- |

v6 comparison (delta = 11c - v6):

| algorithm | v6 AUC | 11c AUC | delta |
|-----------|--------|---------|-------|
| XGBoost | 0.7622 | 0.7818 | +0.0196 |
| Extra Trees | 0.7635 | 0.7805 | +0.0170 |
| Random Forest | 0.7638 | 0.7768 | +0.0130 |
| Logistic Reg | 0.7201 | 0.7666 | +0.0465 |

Source: `runs/2026-10-24_11c/step4_algorithm_contest.json`

---

### C4b. Add-on contests

- **Q:** Which input groups improve XGBoost beyond the 135 baseline inputs?
- **Result:** 21 groups tested. 5 pass the add-on rule (mean >= +0.02, 3/4 folds):

| group | mean_gain | folds improved | kept |
|-------|-----------|----------------|------|
| driver_app_6a_all_top100 | +0.0217 | 4/4 | YES |
| 7C_top25 | +0.0223 | 3/4 | YES |
| 7C_top50 | +0.0223 | 3/4 | YES |
| 7C_top100 | +0.0257 | 4/4 | YES |
| 7C_top200 | +0.0294 | 4/4 | YES |

Groups that did not pass (selection):

| group | mean_gain | folds improved |
|-------|-----------|----------------|
| fleet_versions | +0.0198 | 4/4 |
| fleet_profile | +0.0120 | 4/4 |
| fleet_network_adapter | +0.0114 | 4/4 |
| fleet_eventlog | +0.0075 | 4/4 |
| fleet_health_system_events | +0.0049 | 2/4 |
| fleet_health_top_process | +0.0038 | 4/4 |
| fleet_static | +0.0034 | 2/4 |
| fleet_health_battery | +0.0030 | 2/4 |
| fleet_health_smart | +0.0021 | 3/4 |
| fleet_network_dhcp | +0.0012 | 3/4 |
| fleet_health_app_perf | +0.0003 | 2/4 |
| fleet_health_driver_errors | -0.0001 | 1/4 |
| fleet_health_event_details | -0.0010 | 2/4 |
| fleet_health_wifi | 0.0000 | 0/4 |

XGBoost baseline mean AUC: 0.7509

Source: `runs/2026-10-24_11c/step4_addons.json`

---

### C-list. List-design comparison

- **Q:** What list frequency, size and horizon gives the best precision?
- **Result:** Best precision: daily/10/7d (0.200). v6 design (weekly/50/14d): 0.140 name-linked, 0.245 all-linked. Disk rule top-50 prec = 0.335 (beats model -- picks only disk-full PCs). Quota list prec = 0.47-0.57.

| design | mean_precision | mean_lift |
|--------|---------------|-----------|
| daily/10/7d | 0.200 | 8.69 |
| daily/10/14d | 0.200 | 8.69 |
| weekly/10/7d | 0.200 | 8.69 |
| daily/25/7d | 0.140 | 6.08 |
| weekly/50/14d (v6) | 0.140 | 6.11 |
| daily/100/7d | 0.148 | 6.44 |
| daily/200/7d | 0.125 | 5.46 |

Precision by link type (weekly/50/14d):

| link type | mean precision |
|-----------|---------------|
| name-linked | 0.140 |
| all-linked | 0.245 |

Simple rules (top-50 precision):

| rule | prec@50 |
|------|---------|
| disk_pct_max | 0.335 |
| perf_score_mean | 0.055 |
| crash_count_mean | 0.035 |

Quota list (per fold):

| fold | size | precision |
|------|------|-----------|
| 1 | 97 | 0.474 |
| 2 | 92 | 0.543 |
| 3 | 100 | 0.500 |
| 4 | 87 | 0.540 |

Bootstrap CI (top-50): mean 0.139, 95% CI [0.04, 0.28].

Source: `runs/2026-10-24_11c/step4_list_design.json`

---

### C5b. Mac data check

- **Q:** Is Mac telemetry data sufficient to build a Mac-specific model?
- **Result:** 40K Macs, 93% with telemetry, 14/15 readings present (cpu_queue missing: 7 rows out of 256K). Data is sufficient.

| reading | pct_pcs_with_data |
|---------|------------------|
| perf_score | 98.29 |
| cpu_util | 98.24 |
| cpu_kernel | 98.19 |
| cpu_queue | **0.00** |
| mem_util | 98.47 |
| mem_pressure | 98.30 |
| disk_pct | 99.98 |
| disk_free | 99.96 |
| uptime | 99.99 |
| event_total | 100.00 |
| event_netlat | 100.00 |
| event_appcrash | 100.00 |
| event_mem | 100.00 |
| event_netoutage | 100.00 |
| crash_count | 100.00 |

Top chassis types: Mac16,7 (11,786), Mac15,7 (8,758), MacBookPro18,1 (4,798), Mac16,12 (3,286).

Source: `runs/2026-10-24_11c/step5b_mac_check.json`

## Prompt 11d (24 Oct): setup assumptions and sensitivity

### S0. Caller link

- **Question.** Can a ticket's caller be linked to the PC's logged-in user, and does this catch more device-health cases?
- **Why.** Most device-health tickets are never linked to a PC; a listed PC whose user calls without naming it counts as a false alarm.
- **Method.** Match id.suffix (before/after dot), email (local part), and bare-id callers against Orion logged-in users (domain prefix removed). Link a ticket when the caller is the PC's main user in the 14 days before the ticket and the caller has exactly one such PC (PCs with > 3 users excluded). Check on tickets already linked by PC name.
- **Result.** id.suffix before_dot matches an Orion user 0.3% of the time; after_dot 0%. Email local_part 87%. Bare_id 98%. Best linking precision: email-only 86.6%, bare+email 84.4% — both below 90%.
- **Source.** `runs/2026-10-24_caller_link/caller_link_results.json`
- **Decision.** Not adopted.
- **Reason.** Best precision (86.6%) falls short of the 90% threshold. The bare_id form has a persistent ~16% error rate from shared workstations.

| form | match rate on linked tickets | precision as link | tickets linked |
|---|---|---|---|
| id.suffix before_dot | 0.3% | - | - |
| id.suffix after_dot | 0.0% | - | - |
| email local_part | 87.3% | 86.6% | 14,624 |
| bare_id | 97.8% | 84.4% | 313,913 |

### S1. Data checks

- **Question.** (a) Time zones, (b) value ranges, (c) Macs and VMs.
- **Why.** Confirm the data assumptions the project rests on.
- **Method.** (a) Check date format and verify no ticket falls inside its own window. (b) Check all 15 readings for values outside physical limits. (c) Count device-health tickets for Macs and VMs.
- **Result.** (a) UTC throughout, 0 violations. (b) 98 cpu_util > 100% (max 134%), no negatives, mem_pressure 89% missing. (c) Macs 2,104 DH tickets (787 PCs), VMs 112 (108 PCs) — both > 50.
- **Source.** `runs/2026-10-24_studies/item1_data_checks.json`
- **Decision.** (a) Confirmed. (b) Handled by bounded features. (c) Macs and VMs stay out (different telemetry); recorded for future work.
- **Reason.** No violations found; outliers handled by existing pipeline.

### S2. Label horizon

- **Question.** Is a 7- or 30-day horizon better than the current 14 days?
- **Why.** The horizon determines which tickets count as device-health cases.
- **Method.** Relabel v6 examples with horizons 7, 14, 30 days (gap fixed at 3). Train v6 settings on 4 forward folds.
- **Result.** Mean AUC: 7d 0.757, 14d 0.753, 30d 0.747. Difference 7d vs 14d = +0.004, within noise (~0.006 paired SE).
- **Source.** `runs/2026-10-24_studies/item2_label_horizon.json`
- **Decision.** Keep 14 days.
- **Reason.** Difference within noise.

| horizon | mean AUC | mean P@50 | mean P@100 |
|---|---|---|---|
| 7d | 0.757 | 0.110 | 0.095 |
| 14d (current) | 0.753 | 0.110 | 0.095 |
| 30d | 0.747 | 0.120 | 0.113 |

### S3. Warning gap

- **Question.** Is a 1-, 7- or 14-day gap better than the current 3 days?
- **Why.** The gap is the minimum warning time before a failure.
- **Method.** Relabel v6 examples with gaps 1, 3, 7, 14 days (horizon fixed at 14). Train v6 settings on 4 forward folds.
- **Result.** 1d and 3d nearly identical (AUC 0.754 vs 0.753). 7d and 14d collapse: most positives lose their label.
- **Source.** `runs/2026-10-24_studies/item3_warning_gap.json`
- **Decision.** Keep 3 days.
- **Reason.** Features built with GAP=3; extending the gap destroys signal.

| gap | mean AUC | mean P@50 | note |
|---|---|---|---|
| 1d | 0.754 | 0.110 | identical to 3d |
| 3d (current) | 0.753 | 0.110 | |
| 7d | 0.520 | 0.020 | most positives lost |
| 14d | 0.657 | 0.007 | most positives lost |

### S4. Healthy-example sampling

- **Question.** Is the 50:1 sampling ratio (healthy to failing PCs) too high or too low?
- **Why.** A wrong ratio could bias precision or AUC.
- **Method.** Train with 20:1, 50:1, 100:1 ratios on 4 forward folds.
- **Result.** AUC stable: 20:1 0.757, 50:1 0.754, 100:1 0.755.
- **Source.** `runs/2026-10-24_studies/item4_sampling.json`
- **Decision.** Keep 50:1.
- **Reason.** Model insensitive in the 20-100 range.

### S5. Selection metric

- **Question.** Does ranking by PR-AUC or precision@50/100 change the winning model?
- **Why.** AUC may favour a model that is good overall but weak at the top of the list.
- **Method.** Rerank all 393 v6 settings by mean AP (PR-AUC proxy) vs mean AUC. Precision@50/100 not computable from saved data.
- **Result.** By AP, winner flips from Random Forest (0.0778) to Extra Trees (0.0782). Gap 0.0004. Spearman ρ(AUC, AP) = 0.930.
- **Source.** `runs/2026-10-24_studies/item5_selection_metric.json`
- **Decision.** Keep AUC.
- **Reason.** No practical difference; same algorithm in the top 2 by both metrics.

### S6. Baselines

- **Question.** How much does the model gain over simple rules? What is the upper bound?
- **Why.** The model's value must be clear against alternatives a human could implement.
- **Method.** Score v6 folds with: disk ≥ 90%, crash > 0, uptime, HW-model rate, any ticket (upper bound). Compare at the list level (top 50, overlap, precision, lift). Test a quota list (10 per failure type).
- **Result.** Best rule: disk ≥ 90% (AUC 0.604); HW model rate 0.723; v6 model 0.740; upper bound (any ticket) 0.972. Quota list improves diversity and mean precision over plain top-50.
- **Source.** `runs/2026-10-24_studies/item6_baselines.json`
- **Decision.** Reported. Model gain over best rule: +0.12 AUC.
- **Reason.** Clear improvement over any single rule.

| rule | mean AUC | model gain |
|---|---|---|
| disk ≥ 90% | 0.604 | +0.136 |
| crash > 0 | 0.525 | +0.215 |
| uptime (low) | 0.524 | +0.216 |
| HW model rate | 0.723 | +0.017 |
| any ticket (upper bound) | 0.972 | - |

### S7. One model or several

- **Question.** Do separate models for desktops and laptops (or by role, country, hardware family) beat one model?
- **Why.** Different PC types may fail differently.
- **Method.** Train separate RF models per segment; train one model with segment features as inputs. Compare fold AUC.
- **Result.** Separate desktop model 0.756, laptop 0.665. One model scores desktop 0.764, laptop 0.680. Adding segment features: -0.0005. Profile features: +0.005 (fails +0.02 rule).
- **Source.** `runs/2026-10-24_studies/item7_segment_models.json`
- **Decision.** Keep one model without segment features.
- **Reason.** Separate models are worse (less training data); features add nothing.

### S8. Known-problem window

- **Question.** Is the 14-day window for excluding PCs with recent tickets right?
- **Why.** Too short misses repeat offenders; too long hides failing PCs.
- **Method.** Test 7, 14, 30 days. Count excluded PCs, repeat offenders, effect on precision.
- **Result.** All windows exclude < 0.2% of fleet. Repeat rate 3.5-4.3%. No effect on precision.
- **Source.** `runs/2026-10-24_studies/item8_known_problem.json`
- **Decision.** Keep 14 days.
- **Reason.** No material impact at any window.

### S9. Noise level

- **Question.** Are the +0.02 add-on and +0.005 switching thresholds well-calibrated?
- **Why.** Thresholds set the bar for adopting improvements.
- **Method.** Bootstrap 4 fold AUCs; compute paired SE for settings evaluated on the same folds.
- **Result.** Paired SE ~0.006. +0.02 is ~5x SE (sensible). +0.005 is < 1x SE (too small). Profile gain +0.019 is significant (CI [0.012, 0.027]) but correctly rejected by +0.02 rule.
- **Source.** `runs/2026-10-24_studies/item9_noise_level.json`
- **Decision.** Keep +0.02 for add-ons. Raise switching threshold to +0.008 (~2x paired SE).
- **Reason.** Measured noise level.

| threshold | multiple of paired SE | assessment |
|---|---|---|
| +0.02 (add-on) | ~5x | sensible, conservative |
| +0.005 (switching, old) | < 1x | too small, noise-driven |
| +0.008 (switching, new) | ~2x | recommended |

### S10. Summary features

- **Question.** Which of the 9 summary types matter, and do percentiles or days-above-limit add?
- **Why.** Removing weak summaries could simplify; new ones could help.
- **Method.** Remove each summary type in turn (ablation). Try adding p25/p75 and days-above-limit features.
- **Result.** Slope and cusum most important (removing them drops AUC by 0.005 and 0.004). Delta, mean, std least important (removing them slightly improves AUC). Percentiles +0.005 (fails +0.02). Days-above-limit -0.001 (fails).
- **Source.** `runs/2026-10-24_studies/item10_summaries.json`
- **Decision.** Keep all 9 types. No new features adopted.
- **Reason.** No new feature passes the add-on rule.

| summary type | AUC drop when removed | importance |
|---|---|---|
| slope | +0.005 | most important |
| cusum | +0.004 | important |
| max | +0.002 | moderate |
| first | +0.001 | small |
| last | +0.001 | negligible |
| min | -0.000 | neutral |
| std | -0.002 | removable |
| mean | -0.004 | removable |
| delta | -0.006 | removable |

### S11. Model age on the fleet

- **Question.** Does the model's accuracy decay with weeks since training?
- **Why.** Determines the retraining schedule.
- **Method.** Train on W35-W36 and score W37-W39; train on W35-W37 and score W38-W39; compare with fresh models.
- **Result.** No decay within 2 weeks: W35-W37 model scores 0.773 on W39 vs 0.765 for fresh. W35-W36 model underperforms by 2-3 AUC points after 2-3 weeks, but this is training set size, not time.
- **Source.** `runs/2026-10-24_studies/item11_model_age.json`
- **Decision.** No retraining schedule change. Monthly retraining would suffice.
- **Reason.** Decay is data-volume, not temporal.

| train | scored | weeks_after | AUC |
|---|---|---|---|
| W35+W36 | W37 | 1 | 0.726 |
| W35+W36 | W38 | 2 | 0.748 |
| W35+W36 | W39 | 3 | 0.745 |
| W35+W36+W37 | W38 | 1 | 0.778 |
| W35+W36+W37 | W39 | 2 | 0.773 |
| W35-W38 (fresh) | W39 | 0 | 0.765 |

## Prompt 11d2 (24 Oct): data updates, caller link, redone studies

### D2.2. Ticket completeness

- **Question.** Are the ServiceNow tickets complete for every day Jun 1 - Oct 21, and are W41-W43 up to date with close notes?
- **Why.** The 'Last 60 days' filter in earlier pulls silently truncated old days.
- **Method.** (a) One API count call per day for 143 days (no date_filter), compared with held tickets. (b) Re-pulled W41-W43 with 'Last 365 days'. (c) Pulled Oct 22-24.
- **Result.** (a) 1 short day: Aug 26 (held 16,717, API 16,728, -11); re-pulled. 142 of 143 days were complete. (b) W41 109,413, W42 96,506, W43 46,931 tickets refreshed. (c) Oct 22-24: 28,995 tickets.
- **Source.** `runs/2026-10-24_pull/ticket_completeness.json`, `step2_tickets.json`
- **Decision.** All tickets are now complete. Short day re-pulled.
- **Reason.** Only 11 tickets were missing from one day.

### D2.3. Retired PCs (unbiased)

- **Question.** How many PCs were active Feb-Jul but not on the 27 Jul-21 Oct fleet list, and should they be in the population?
- **Why.** Prompt 11d identified 129 PCs by their tickets (outcome bias). A PC that failed and was replaced may be among the retired PCs.
- **Method.** BigQuery: all distinct hosts with readings in 4 core tables Feb 1 - Jul 26, minus the fleet list. Pull their chassis_type. Filter to Windows desktops and laptops. Pull their readings (one row per PC per day, maximum rule).
- **Result.** 65,030 hosts not on fleet list; 46,421 are Windows desktop/laptop (population-eligible). 3,250,887 PC-days pulled across W05-W30. Cost: $0.41 (67 GB scanned).
- **Source.** `runs/2026-10-24_pull/step3_retired_pcs.json`
- **Decision.** Add all 46,421 retired Windows PCs to the population for the weeks they were active.
- **Reason.** PCs selected by readings (not tickets) avoid outcome bias.

| chassis_type | retired PCs |
|---|---|
| Notebook | 25,242 |
| Desktop | 15,826 |
| Convertible | 3,015 |
| Mini PC | 830 |
| Mini Tower | 486 |
| Space Saving | 439 |
| All-in-One | 223 |
| Laptop | 217 |
| Lunch Box | 143 |

### D2.4. Fleet details

- **Question.** What country, device role, manufacturer and model does each PC have?
- **Why.** Prompt 11d could not split by country or device role.
- **Method.** BigQuery aggregated query on device_daily_detail (14.4 GB, $0.09).
- **Result.** 385,644 hosts. device_role_type: Standard 231,566, Kiosk 94,513. Country: mostly unknown; US 20,723, IN 2,087.
- **Source.** `runs/2026-10-24_pull/step4_fleet_details.json`
- **Decision.** Merged into data/fleet/pcs.parquet.
- **Reason.** Enables segment analysis.

### D2.6. Caller link (decided by training)

- **Question.** Does adding caller-linked tickets to the model's labels improve prediction on name-linked truth?
- **Why.** Prompt 11d rejected the caller link using an arbitrary 90% precision bar. The right test is: does it help the model?
- **Method.** 36 variants (3 caller forms × 3 user windows × 4 max_users). For each: build examples, train v6 settings on 4 folds, score AUC on name-linked truth. Adopt if best beats name-only by +0.008 (switching threshold).
- **Result.** Best variant: bare_14d_maxany (AUC 0.7120 vs name-only 0.7005, +0.0116 > +0.008). Precision on name-linked: 83.6%. Adds +95 DH cases (+12.1%).
- **Source.** `runs/2026-10-24_caller_link/step6_caller_link_training.json`
- **Decision.** ADOPTED. Every later step uses name + caller links.
- **Reason.** +0.0116 AUC exceeds the +0.008 switching threshold. Decided by training, not a precision bar.

| variant | AUC(name) | delta | precision | DH added/week |
|---|---|---|---|---|
| name-only (baseline) | 0.7005 | -- | -- | -- |
| bare_14d_maxany (adopted) | 0.7120 | +0.0116 | 83.6% | 628 |
| bare_30d_maxany | 0.7076 | +0.0071 | -- | -- |
| bare_7d_maxany | 0.7051 | +0.0047 | -- | -- |

### D2.7a. Warning gap (redone)

- **Question.** What gap gives the best accuracy-vs-warning-time trade-off?
- **Why.** Prompt 11d tested fewer values and used stale data.
- **Method.** 9 gap values (1-7, 10, 14 days), v6 settings on 4 forward folds with updated examples (caller-link labels).
- **Result.** Gaps 1-3 perform similarly (AUC 0.747-0.751). Sharp cliff at gap=4 (cases drop from ~660 to ~90).
- **Source.** `runs/2026-10-24_studies_11d2/step7a_warning_gap.json`
- **Decision.** Keep 3 days.
- **Reason.** 1d and 2d give negligibly better AUC; the cliff at 4d confirms 3d is the right boundary.

| gap | mean AUC | std | P@50 | P@100 | cases |
|---|---|---|---|---|---|
| 1d | 0.751 | 0.016 | 0.105 | 0.095 | 659 |
| 2d | 0.748 | 0.013 | 0.110 | 0.098 | 661 |
| 3d (current) | 0.747 | 0.014 | 0.100 | 0.098 | 661 |
| 4d | 0.716 | 0.115 | 0.020 | 0.018 | 91 |
| 5d | 0.726 | 0.108 | 0.020 | 0.018 | 93 |
| 6d | 0.705 | 0.133 | 0.015 | 0.018 | 93 |
| 7d | 0.704 | 0.157 | 0.030 | 0.025 | 89 |
| 10d | 0.717 | 0.052 | 0.015 | 0.020 | 85 |
| 14d | 0.734 | 0.047 | 0.020 | 0.020 | 97 |

### D2.7b. Label horizon (redone)

- **Question.** 7, 14 or 30 days?
- **Method.** Updated examples, v6 settings, 4 folds.
- **Result.** 7d 0.749, 14d 0.747, 30d 0.749 — all within 0.003.
- **Source.** `runs/2026-10-24_studies_11d2/step7b_label_horizon.json`
- **Decision.** Keep 14 days.
- **Reason.** No meaningful difference.

| horizon | mean AUC | P@50 | P@100 | cases |
|---|---|---|---|---|
| 7d | 0.749 | 0.095 | 0.090 | 627 |
| 14d | 0.747 | 0.100 | 0.098 | 661 |
| 30d | 0.749 | 0.120 | 0.110 | 742 |

### D2.7c. Sampling (redone, all folds)

- **Question.** Is the 50:1 ratio right?
- **Method.** 4 ratios (20, 50, 100, all=167), all 4 folds.
- **Result.** AUC stable: 20:1 0.754, 50:1 0.747, 100:1 0.747, 167:1 0.746.
- **Source.** `runs/2026-10-24_studies_11d2/step7c_sampling.json`
- **Decision.** Keep 50:1.
- **Reason.** Model insensitive to ratio in the 20-167 range.

### D2.7d. Selection metric (with predictions)

- **Question.** Does ranking by PR-AUC or precision@50/100 change the winner?
- **Method.** Retrained top 7 settings on updated examples. Computed AUC, AP, P@50, P@100 from saved per-PC predictions.
- **Result.** AUC winner=ET (0.754), AP winner=RF (0.075), P@50 winner=ET (0.185), P@100 winner=RF (0.143).
- **Source.** `runs/2026-10-24_studies_11d2/step7d_selection_metric.json`
- **Decision.** Keep AUC.
- **Reason.** All metrics give top-2 algorithms from {RF, ET}; differences modest.

### D2.7e. Baselines (list level)

- **Question.** How much does the model gain over simple rules? What is the upper bound?
- **Method.** v6 model vs disk≥90%, crash>0, uptime, HW model rate, any-ticket upper bound. Top-50 overlap, precision, lift. Quota list (10 per failure type).
- **Result.** v6 AUC 0.761, HW model rate 0.731, disk 0.598. Any-ticket upper bound 0.972. Quota P@50=0.120, plain 0.128.
- **Source.** `runs/2026-10-24_studies_11d2/step7e_baselines.json`
- **Decision.** Model clearly better than rules. Quota list noted for diversity.
- **Reason.** +0.030 AUC over best single rule (HW model rate).

| rule | mean AUC | P@50 | overlap with v6 |
|---|---|---|---|
| v6 model | 0.761 | 0.128 | -- |
| hw_model_rate | 0.731 | 0.080 | 1.6/50 |
| disk≥90% | 0.598 | 0.088 | 3.8/50 |
| crash>0 | 0.559 | 0.044 | 0.0/50 |
| uptime_min | 0.518 | 0.012 | 0.2/50 |
| quota (10/type) | -- | 0.120 | -- |
| any-ticket (upper bound) | 0.972 | 0.240 | -- |

### D2.7f. Segments (with country and device role)

- **Question.** Do separate models help? Which segments are hardest?
- **Method.** Per-segment AUC with single model. Separate models vs single. Segment features as inputs.
- **Result.** Desktop 0.799, Laptop 0.676, Kiosk 0.621. Separate models worse. Segment features +0.001.
- **Source.** `runs/2026-10-24_studies_11d2/step7f_segments.json`
- **Decision.** Keep one model without segment features.
- **Reason.** Separate models lose from less data. Features add nothing.

| segment | AUC (single model) | AUC (separate) | delta |
|---|---|---|---|
| Desktop | 0.799 | 0.756 | -0.043 |
| Laptop | 0.676 | 0.665 | -0.011 |
| Standard | 0.709 | -- | -- |
| Kiosk | 0.621 | -- | -- |

### D2.7g. Noise (profile gain on updated data)

- **Question.** Is the profile gain (+0.019 from v6) still above noise on the updated data?
- **Method.** Trained with/without profile on 11d2 examples. Bootstrap CI.
- **Result.** Profile gain shrank to +0.005 (was +0.019). 95% CI [0.001, 0.009] — significant but below +0.02 hurdle. Profile still wins 4/4 folds.
- **Source.** `runs/2026-10-24_studies_11d2/step7g_noise.json`
- **Decision.** Profile not adopted (+0.005 < +0.02 threshold).
- **Reason.** The gain on updated data is real but too small.

### D2.7h. Data checks (after steps 2-4)

- **Question.** Are time zones, value ranges and coverage consistent after the data updates?
- **Method.** Check refreshed W41-W43 timestamps, retired PC telemetry ranges, coverage per week W05-W43.
- **Result.** UTC throughout (no timezone artifacts). cpu_util > 100% in 98 rows (handled). Retired PCs drop from 31K (W05) to 0 (W31). Coverage consistent.
- **Source.** `runs/2026-10-24_studies_11d2/step7h_data_checks.json`
- **Decision.** Data checks passed.
- **Reason.** No new issues.

### D2.8. Hand-check sheets

- **Question.** Can a person check the label accuracy, duplicate grouping and fix types?
- **Why.** Required for the thesis: a manual validation of automated labels.
- **Method.** (a) 300 tickets, 75 per stratum (DH yes/no × link by name/caller). (b) 60 ticket pairs by TF-IDF similarity. (c) 100 closed tickets with rule-assigned fix types.
- **Result.** Three Excel files in docs/thesis/hand_check/ with instruction rows and empty review columns.
- **Source.** `docs/thesis/hand_check/accuracy_sheet.xlsx`, `dup_pairs_sheet.xlsx`, `fix_sheet.xlsx`
- **Decision.** Sheets ready for review.
- **Reason.** 300 tickets give ±5 points on accuracy (95% CI). 60 pairs ±12. 100 fixes ±10.

## Prompt 11e (24 Oct): other ways to build the inputs (fleet folds only)

*Setup (Prompts 11d / 11d2): rows and labels of `data/examples_v6_11d2` (uniform fleet, v5 labels with name + caller links, device-health ticket within 14 days, 3-day gap, 50:1 sampling); the 135 inputs recomputed for the v6 window (45 / 7): 38,410 examples, 870 device health (418 rows with < 7 days of data dropped). Model: the v6 Random Forest (balanced, no depth limit, sqrt, leaf 5, 400 trees, missing readings count as missing), seed 42; 4 forward folds; W40-W43 never read. Baseline (135 inputs): 0.7237 / 0.7311 / 0.7657 / 0.7739, mean 0.7486. Add-on rule: +0.02 on the mean and better on >= 3 of 4 folds (Prompt 11d's noise test: ~5x the paired SE). Every fold's per-PC predictions: `runs/2026-10-24_11e/predictions/`; every score: `outputs/results/all_results.csv` (prompt 11e).*

### E1. Every column

- **Question.** For every column of every downloaded table: type, kind, coverage, conversion failures, how it becomes numbers, and its tested decision?
- **Why.** Inputs may be missing because a column was never looked at.
- **Method.** Full scan of every fleet raw file (one DuckDB query per table and weekly file), coverage over population PCs and PC-days; curated map of readers and tested decisions; memory pressure: keep vs drop on the folds.
- **Result.** 150 columns in 19 tables; 19 columns (not IDs or dates) had no tested decision and joined step 7. memory_pressure_avg is a macOS reading: 98.1% of Mac PC-days have it, 7 of 9.7 million Windows-population PC-days; the 89% gap of Prompt 11d is the fleet-wide mix. In the Windows model its 9 inputs are always missing: dropping them gives identical predictions (max difference 1.7e-16).
- **Source.** `docs/DATA_CATALOG.md` (column table), `runs/2026-10-24_11e/step1_columns.csv`, `runs/2026-10-24_11e/11e_step1_mem_pressure.json`
- **Decision.** no change needed for the Windows model (the inputs carry nothing and change nothing); keep the reading in the store for a Mac model, where it is present
- **Reason.** Dropping memory pressure changes nothing (identical predictions); it is a Mac reading.

**Every value tried and its scores**

| memory pressure | fold AUC W36 / W37 / W38 / W39 | mean | decision |
|---|---|---:|---|
| keep (as now) | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | kept |
| drop | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | no change |

Untested columns: application_crash_daily_log.application_version, battery_daily_detail.battery_model, battery_daily_detail.capacity_remaining, battery_daily_detail.battery_condition, device_daily_detail.os_version, device_daily_detail.bios_version, device_daily_detail.ram_gb, device_daily_detail.cpu, device_daily_detail.country, device_daily_detail.device_role_type, device_daily_detail.reboot_required, device_daily_detail.domain, device_driver_errors_daily_detail.driver_error_name, device_driver_errors_daily_detail.config_manager_error_code, device_user_weekly.distinct_users, device_user_weekly.user_days, event_details_daily_log.event_evidence, hygiene_checks_daily_summary.status_message, top_process_metric_daily_detail.process_name.

### E2. Two windows together

- **Question.** Do summaries of the last 3, 7 or 14 days beside the full window add?
- **Why.** Recent change may be hidden in 42-day summaries.
- **Method.** 9 summaries x 15 readings over the last k days, beside the 135 inputs.
- **Result.** best: last 3 days +0.0051 (3/4); none passes the rule
- **Source.** `runs/2026-10-24_11e/11e_step2_two_windows.json`
- **Decision.** Kept: none
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| last 3 days | 135 | 0.7224 / 0.7402 / 0.7782 / 0.7740 | 0.7537 | -0.0012 / +0.0091 / +0.0126 / +0.0001 | +0.0051 | 3/4 | 0.1325 | 0.0423 | not kept |
| last 7 days | 135 | 0.7025 / 0.7355 / 0.7785 / 0.7693 | 0.7465 | -0.0212 / +0.0044 / +0.0128 / -0.0046 | -0.0021 | 2/4 | 0.1200 | 0.0476 | not kept |
| last 14 days | 135 | 0.7021 / 0.7341 / 0.7729 / 0.7750 | 0.7460 | -0.0216 / +0.0031 / +0.0073 / +0.0011 | -0.0026 | 3/4 | 0.1325 | 0.0489 | not kept |

### E3. Compared with similar PCs

- **Question.** Does each reading's latest value and trend as a z-score against PCs of the same hardware model add?
- **Why.** A reading normal for one model may be odd for another.
- **Method.** z of last and slope vs the hardware model's training-row mean and SD; models below a minimum fall back to the fleet; minimum tested 5, 20, 50.
- **Result.** best: min 20 rows +0.0089 (4/4); none passes the rule
- **Source.** `runs/2026-10-24_11e/11e_step3_similar_pcs.json`
- **Decision.** Kept: none
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| min 5 rows | 30 | 0.7147 / 0.7289 / 0.7773 / 0.7774 | 0.7496 | -0.0089 / -0.0022 / +0.0117 / +0.0035 | +0.0010 | 2/4 | 0.1300 | 0.0475 | not kept |
| min 20 rows | 30 | 0.7284 / 0.7405 / 0.7789 / 0.7823 | 0.7575 | +0.0047 / +0.0094 / +0.0133 / +0.0084 | +0.0089 | 4/4 | 0.1375 | 0.0457 | not kept |
| min 50 rows | 30 | 0.7211 / 0.7319 / 0.7822 / 0.7816 | 0.7542 | -0.0025 / +0.0008 / +0.0166 / +0.0077 | +0.0056 | 3/4 | 0.1375 | 0.0477 | not kept |

### E4. Ratios

- **Question.** Do crashes and error events per day of uptime, disk free / disk size and memory pressure / use add?
- **Why.** Ratios normalise for PC size and uptime.
- **Method.** Daily ratios, 9 summaries each; each alone and all five together; uptime below 1 day counts as 1.
- **Result.** best: sys_errors_per_uptime_day +0.0012 (3/4); none passes the rule
- **Source.** `runs/2026-10-24_11e/11e_step4_ratios.json`
- **Decision.** Kept: none
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| crash_per_uptime_day | 9 | 0.7142 / 0.7376 / 0.7723 / 0.7737 | 0.7494 | -0.0095 / +0.0065 / +0.0067 / -0.0002 | +0.0009 | 2/4 | 0.1450 | 0.0476 | not kept |
| events_per_uptime_day | 9 | 0.7127 / 0.7315 / 0.7663 / 0.7774 | 0.7470 | -0.0110 / +0.0004 / +0.0006 / +0.0035 | -0.0016 | 3/4 | 0.1450 | 0.0455 | not kept |
| sys_errors_per_uptime_day | 9 | 0.7136 / 0.7359 / 0.7692 / 0.7804 | 0.7498 | -0.0100 / +0.0049 / +0.0035 / +0.0065 | +0.0012 | 3/4 | 0.1325 | 0.0408 | not kept |
| disk_free_share | 9 | 0.7230 / 0.7243 / 0.7704 / 0.7735 | 0.7478 | -0.0006 / -0.0068 / +0.0048 / -0.0004 | -0.0008 | 1/4 | 0.1325 | 0.0494 | not kept |
| mem_pressure_per_use | 9 | 0.7188 / 0.7239 / 0.7680 / 0.7702 | 0.7452 | -0.0049 / -0.0072 / +0.0023 / -0.0037 | -0.0034 | 1/4 | 0.1375 | 0.0441 | not kept |
| all five | 45 | 0.7140 / 0.7376 / 0.7583 / 0.7747 | 0.7461 | -0.0097 / +0.0065 / -0.0073 / +0.0008 | -0.0024 | 2/4 | 0.1375 | 0.0438 | not kept |

### E5. Automatic summaries (tsfresh)

- **Question.** Do tsfresh's efficient features, selected on the training weeks, add?
- **Why.** Hand-made summaries may miss shapes of the series.
- **Method.** tsfresh 0.21.2 EfficientFCParameters on each example's 42-day series of each reading (11,655 features, 5,958 not constant); per fold select_features (Benjamini-Hochberg) on training rows, fdr 0.01 / 0.05 / 0.10.
- **Result.** best: fdr 0.05 +0.0058 (3/4)
- **Source.** `runs/2026-10-24_11e/11e_step5_tsfresh.json`
- **Decision.** Kept: none
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| fdr 0.01 | 2880 | 0.7290 / 0.7412 / 0.7695 / 0.7745 | 0.7536 | +0.0053 / +0.0102 / +0.0039 / +0.0006 | +0.0050 | 4/4 | 0.1350 | 0.0393 | not kept |
| fdr 0.05 | 3099 | 0.7273 / 0.7367 / 0.7625 / 0.7910 | 0.7544 | +0.0036 / +0.0056 / -0.0031 / +0.0171 | +0.0058 | 3/4 | 0.1400 | 0.0457 | not kept |
| fdr 0.1 | 3234 | 0.7279 / 0.7473 / 0.7589 / 0.7759 | 0.7525 | +0.0042 / +0.0162 / -0.0068 / +0.0020 | +0.0039 | 3/4 | 0.1350 | 0.0414 | not kept |

| fdr | features selected per fold | selected features alone: fold AUC |
|---|---|---|
| fdr 0.01 | [1573, 2384, 2671, 2880] | 0.7213 / 0.7391 / 0.7571 / 0.7841 |
| fdr 0.05 | [2014, 2637, 2916, 3099] | 0.7276 / 0.7264 / 0.7603 / 0.7754 |
| fdr 0.1 | [2219, 2781, 3055, 3234] | 0.7130 / 0.7311 / 0.7584 / 0.7805 |

### E6. Names as inputs

- **Question.** Do OS-build flags, driver / app name flags and training-week ticket rates of model, make, chassis and OS add?
- **Why.** Names only fed counts and the knowledge graph.
- **Method.** (a) flags for the top 20 / 50 / 100 OS builds (training rows); drivers and apps, (b) and (c): could not be run (no names on the fleet; see not-possible notes); ticket rates with rare cut-off 5 / 10 / 20 / 50 / 100 and smoothing m 0 / 20, training rows cross-fitted (5-fold) - leave-one-out was tried first and inverts the signal (all ten settings -0.10 to -0.12).
- **Result.** best: rates cut 20 m 0 (cross-fitted) +0.0148 (4/4). Not possible: drivers_and_apps_flags_(a): no names on the fleet: fleet_agg (Prompt 10b) aggregated driver and app tables to daily counts per PC in BigQuery; changed_version_flags_(b): same: no names or versions per PC on the fleet; high_ticket_rate_versions_(c): same; what_would_make_it_possible: a pull of (PC, name, version, first day, last day) for drivers and apps (scripts/pull/fleet_names_dryrun.py); its dry run on 24 Oct was refused (403 VPC Service Controls: this machine is not on the network BigQuery accepts); upper bound from Prompt 10b's scans of the same tables: 420 GB ($2.62) drivers + 1,567 GB ($9.80) apps; needs your approval
- **Source.** `runs/2026-10-24_11e/11e_step6_names.json`, `11e_step6_names_rates_crossfit.json`, `names_dryrun.log`
- **Decision.** Kept: none
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| os builds top 20 | 20 | 0.7106 / 0.7334 / 0.7602 / 0.7719 | 0.7440 | -0.0131 / +0.0023 / -0.0054 / -0.0020 | -0.0045 | 1/4 | 0.1325 | 0.0455 | not kept |
| os builds top 50 | 50 | 0.7126 / 0.7270 / 0.7654 / 0.7772 | 0.7456 | -0.0111 / -0.0041 / -0.0003 / +0.0033 | -0.0030 | 1/4 | 0.1325 | 0.0461 | not kept |
| os builds top 100 | 100 | 0.7105 / 0.7260 / 0.7773 / 0.7745 | 0.7471 | -0.0132 / -0.0051 / +0.0116 / +0.0006 | -0.0015 | 2/4 | 0.1350 | 0.0421 | not kept |
| rates cut 5 m 0 (cross-fitted) | 4 | 0.7244 / 0.7464 / 0.7753 / 0.7830 | 0.7573 | +0.0008 / +0.0153 / +0.0096 / +0.0091 | +0.0087 | 4/4 | 0.1450 | 0.0475 | not kept |
| rates cut 10 m 0 (cross-fitted) | 4 | 0.7244 / 0.7400 / 0.7742 / 0.7851 | 0.7559 | +0.0007 / +0.0089 / +0.0085 / +0.0112 | +0.0073 | 4/4 | 0.1450 | 0.0510 | not kept |
| rates cut 20 m 0 (cross-fitted) | 4 | 0.7253 / 0.7476 / 0.7858 / 0.7948 | 0.7634 | +0.0017 / +0.0165 / +0.0201 / +0.0209 | +0.0148 | 4/4 | 0.1500 | 0.0495 | not kept |
| rates cut 50 m 0 (cross-fitted) | 4 | 0.7285 / 0.7446 / 0.7721 / 0.7874 | 0.7581 | +0.0048 / +0.0135 / +0.0065 / +0.0134 | +0.0096 | 4/4 | 0.1575 | 0.0530 | not kept |
| rates cut 100 m 0 (cross-fitted) | 4 | 0.7265 / 0.7398 / 0.7810 / 0.7747 | 0.7555 | +0.0029 / +0.0087 / +0.0154 / +0.0008 | +0.0069 | 4/4 | 0.1400 | 0.0493 | not kept |
| rates cut 5 m 20 (cross-fitted) | 4 | 0.7258 / 0.7474 / 0.7801 / 0.7866 | 0.7600 | +0.0021 / +0.0163 / +0.0144 / +0.0127 | +0.0114 | 4/4 | 0.1450 | 0.0496 | not kept |
| rates cut 10 m 20 (cross-fitted) | 4 | 0.7320 / 0.7469 / 0.7822 / 0.7898 | 0.7627 | +0.0083 / +0.0158 / +0.0165 / +0.0159 | +0.0142 | 4/4 | 0.1550 | 0.0535 | not kept |
| rates cut 20 m 20 (cross-fitted) | 4 | 0.7295 / 0.7492 / 0.7789 / 0.7842 | 0.7604 | +0.0059 / +0.0181 / +0.0132 / +0.0103 | +0.0119 | 4/4 | 0.1475 | 0.0530 | not kept |
| rates cut 50 m 20 (cross-fitted) | 4 | 0.7216 / 0.7422 / 0.7772 / 0.7870 | 0.7570 | -0.0021 / +0.0111 / +0.0116 / +0.0131 | +0.0084 | 3/4 | 0.1475 | 0.0527 | not kept |
| rates cut 100 m 20 (cross-fitted) | 4 | 0.7234 / 0.7436 / 0.7823 / 0.7729 | 0.7556 | -0.0003 / +0.0125 / +0.0167 / -0.0010 | +0.0070 | 2/4 | 0.1400 | 0.0493 | not kept |
| rates cut 5 m 0 (leave-one-out: FAILED approach) | 4 | 0.6560 / 0.6139 / 0.6088 / 0.6252 | 0.6260 | -0.0677 / -0.1172 / -0.1569 / -0.1487 | -0.1226 | 0/4 | 0.0575 | 0.0139 | not kept |
| rates cut 10 m 0 (leave-one-out: FAILED approach) | 4 | 0.6646 / 0.6144 / 0.6422 / 0.6535 | 0.6437 | -0.0590 / -0.1167 / -0.1235 / -0.1204 | -0.1049 | 0/4 | 0.0575 | 0.0159 | not kept |
| rates cut 20 m 0 (leave-one-out: FAILED approach) | 4 | 0.6595 / 0.6073 / 0.6246 / 0.6445 | 0.6340 | -0.0641 / -0.1238 / -0.1410 / -0.1294 | -0.1146 | 0/4 | 0.0550 | 0.0144 | not kept |
| rates cut 50 m 0 (leave-one-out: FAILED approach) | 4 | 0.6422 / 0.5974 / 0.6332 / 0.6543 | 0.6318 | -0.0814 / -0.1337 / -0.1325 / -0.1196 | -0.1168 | 0/4 | 0.0625 | 0.0157 | not kept |
| rates cut 100 m 0 (leave-one-out: FAILED approach) | 4 | 0.6387 / 0.5991 / 0.6439 / 0.6449 | 0.6317 | -0.0850 / -0.1320 / -0.1218 / -0.1290 | -0.1169 | 0/4 | 0.0575 | 0.0231 | not kept |
| rates cut 5 m 20 (leave-one-out: FAILED approach) | 4 | 0.6547 / 0.6101 / 0.6324 / 0.6455 | 0.6357 | -0.0689 / -0.1209 / -0.1333 / -0.1284 | -0.1129 | 0/4 | 0.0600 | 0.0194 | not kept |
| rates cut 10 m 20 (leave-one-out: FAILED approach) | 4 | 0.6543 / 0.6059 / 0.6214 / 0.6514 | 0.6332 | -0.0694 / -0.1252 / -0.1443 / -0.1225 | -0.1153 | 0/4 | 0.0500 | 0.0159 | not kept |
| rates cut 20 m 20 (leave-one-out: FAILED approach) | 4 | 0.6583 / 0.5959 / 0.6121 / 0.6418 | 0.6270 | -0.0653 / -0.1352 / -0.1535 / -0.1321 | -0.1215 | 0/4 | 0.0600 | 0.0125 | not kept |
| rates cut 50 m 20 (leave-one-out: FAILED approach) | 4 | 0.6389 / 0.5921 / 0.6406 / 0.6464 | 0.6295 | -0.0847 / -0.1390 / -0.1250 / -0.1275 | -0.1191 | 0/4 | 0.0600 | 0.0157 | not kept |
| rates cut 100 m 20 (leave-one-out: FAILED approach) | 4 | 0.6358 / 0.5848 / 0.6242 / 0.6587 | 0.6259 | -0.0878 / -0.1463 / -0.1414 / -0.1152 | -0.1227 | 0/4 | 0.0625 | 0.0215 | not kept |

### E7. Near misses together

- **Question.** Do the near misses help together: profile + versions + names; event-log templates on the 15% sample; all extra groups with training-week selection; the untested columns?
- **Why.** Each near miss alone gave +0.005 to +0.019.
- **Method.** A: profile + versions + step 6's best names ({'os_builds': 'os builds top 100', 'rates': 'rates cut 20 m 0'}); B: event-log templates + event-detail categories on the sample rows only (vs the 135 inputs on the same rows); C: pool of 1033 extras, per fold ranked by a v6 forest's importance on the training rows, top 25 / 50 / 100 / 200 / all; C2: C + tsfresh features selected per fold; D: the untested columns of step 1 as one group.
- **Result.** best: C top 200 +0.0399 (4/4)
- **Source.** `runs/2026-10-24_11e/11e_step7_near_misses.json`, `11e_step7_near_misses_C2.json`
- **Decision.** Kept: A, D, D by table: device_daily_detail, C top 25, C top 50, C top 100, C top 200, C top all, C2 top 25, C2 top 50, C2 top 100, C2 top 200, C2 top all
- **Reason.** Add-on rule.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| A | 137 | 0.7539 / 0.7558 / 0.8137 / 0.7882 | 0.7779 | +0.0302 / +0.0247 / +0.0480 / +0.0143 | +0.0293 | 4/4 | 0.1475 | 0.0601 | kept |
| B | 62 | 0.7287 / 0.6964 / 0.7593 / 0.7103 | 0.7237 | +0.0105 / +0.0097 / +0.0097 / +0.0333 | +0.0158 | 4/4 | 0.0800 | 0.0425 | not kept |
| D | 115 | 0.7471 / 0.7540 / 0.7918 / 0.7941 | 0.7718 | +0.0235 / +0.0229 / +0.0262 / +0.0202 | +0.0232 | 4/4 | 0.1425 | 0.0609 | kept |
| D by table: application_crash_daily_log | 2 | 0.7139 / 0.7272 / 0.7652 / 0.7707 | 0.7442 | -0.0098 / -0.0038 / -0.0005 / -0.0032 | -0.0043 | 0/4 | 0.1350 | 0.0478 | not kept |
| D by table: battery_daily_detail | 20 | 0.7184 / 0.7302 / 0.7660 / 0.7691 | 0.7459 | -0.0053 / -0.0009 / +0.0003 / -0.0048 | -0.0027 | 1/4 | 0.1275 | 0.0403 | not kept |
| D by table: device_daily_detail | 30 | 0.7376 / 0.7564 / 0.7900 / 0.7992 | 0.7708 | +0.0139 / +0.0253 / +0.0243 / +0.0252 | +0.0222 | 4/4 | 0.1375 | 0.0662 | kept |
| D by table: device_driver_errors_daily_detail | 18 | 0.7160 / 0.7305 / 0.7713 / 0.7742 | 0.7480 | -0.0077 / -0.0006 / +0.0057 / +0.0003 | -0.0006 | 2/4 | 0.1375 | 0.0426 | not kept |
| D by table: device_user_weekly | 18 | 0.7089 / 0.7264 / 0.7622 / 0.7781 | 0.7439 | -0.0147 / -0.0047 / -0.0034 / +0.0042 | -0.0047 | 1/4 | 0.1350 | 0.0490 | not kept |
| D by table: event_details_daily_log | 9 | 0.7116 / 0.7340 / 0.7642 / 0.7670 | 0.7442 | -0.0121 / +0.0029 / -0.0015 / -0.0069 | -0.0044 | 1/4 | 0.1350 | 0.0444 | not kept |
| D by table: hygiene_checks_daily_summary | 9 | 0.7188 / 0.7260 / 0.7669 / 0.7723 | 0.7460 | -0.0049 / -0.0051 / +0.0013 / -0.0016 | -0.0026 | 1/4 | 0.1375 | 0.0476 | not kept |
| D by table: top_process_metric_daily_detail | 9 | 0.7161 / 0.7361 / 0.7726 / 0.7745 | 0.7498 | -0.0076 / +0.0050 / +0.0070 / +0.0006 | +0.0013 | 3/4 | 0.1325 | 0.0502 | not kept |
| C top 25 | 25 | 0.7638 / 0.7610 / 0.8034 / 0.7997 | 0.7820 | +0.0401 / +0.0299 / +0.0378 / +0.0257 | +0.0334 | 4/4 | 0.1475 | 0.0593 | kept |
| C top 50 | 50 | 0.7597 / 0.7632 / 0.8105 / 0.8042 | 0.7844 | +0.0360 / +0.0321 / +0.0448 / +0.0303 | +0.0358 | 4/4 | 0.1500 | 0.0618 | kept |
| C top 100 | 100 | 0.7564 / 0.7596 / 0.8094 / 0.8112 | 0.7841 | +0.0328 / +0.0285 / +0.0437 / +0.0373 | +0.0356 | 4/4 | 0.1525 | 0.0698 | kept |
| C top 200 | 200 | 0.7592 / 0.7740 / 0.8161 / 0.8047 | 0.7885 | +0.0355 / +0.0430 / +0.0504 / +0.0308 | +0.0399 | 4/4 | 0.1575 | 0.0698 | kept |
| C top all | 1033 | 0.7574 / 0.7753 / 0.8071 / 0.8040 | 0.7859 | +0.0337 / +0.0442 / +0.0414 / +0.0301 | +0.0374 | 4/4 | 0.1450 | 0.0670 | kept |
| C2 top 25 | 25 | 0.7535 / 0.7533 / 0.8029 / 0.8004 | 0.7775 | +0.0298 / +0.0222 / +0.0373 / +0.0265 | +0.0289 | 4/4 | 0.1600 | 0.0531 | kept |
| C2 top 50 | 50 | 0.7626 / 0.7524 / 0.8000 / 0.7978 | 0.7782 | +0.0389 / +0.0213 / +0.0344 / +0.0239 | +0.0296 | 4/4 | 0.1550 | 0.0493 | kept |
| C2 top 100 | 100 | 0.7543 / 0.7578 / 0.7910 / 0.8013 | 0.7761 | +0.0307 / +0.0267 / +0.0253 / +0.0274 | +0.0275 | 4/4 | 0.1325 | 0.0469 | kept |
| C2 top 200 | 200 | 0.7580 / 0.7568 / 0.7971 / 0.7902 | 0.7755 | +0.0343 / +0.0257 / +0.0314 / +0.0163 | +0.0270 | 4/4 | 0.1450 | 0.0552 | kept |
| C2 top all | 4132 | 0.7368 / 0.7594 / 0.7794 / 0.8023 | 0.7695 | +0.0131 / +0.0284 / +0.0138 / +0.0284 | +0.0209 | 4/4 | 0.1525 | 0.0592 | kept |

### E7b. Checks of the inputs that passed

- **Question.** Which column carries the untested group's gain, does the gain hold without it and with other seeds, and what does the selection pick?
- **Why.** Large gains need a leak and robustness check before they are used.
- **Method.** Each untested device_daily_detail column alone; step 7C / 7D without the AD domain inputs; seeds 1 and 2 for the passing sets; the top-200 inputs per fold with names; device-health and linked-ticket rates per domain.
- **Result.** The AD domain alone gives +0.0206 (4/4) and carries all of 7D's gain (7D without it: +0.0058); its values split the fleet into business units whose device-health and linked-ticket rates differ widely (a base-rate prior, not a device reading). 7C without the domain still passes at every k (+0.0254 to +0.0326). Every passing set passes again with seeds 1 and 2. A first run of 7D / 7C was superseded: weekly user rows dated by their Monday let a window see days after its end (fixed: dated by Sunday; the users group then gives -0.0047).
- **Source.** `runs/2026-10-24_11e/11e_kept_checks.json`, `11e_domain_checks.json`, `step7_run1_users_leak.log`
- **Decision.** Gains confirmed; domain flagged as a business-unit prior
- **Reason.** Robustness and leak checks.

**Every value tried and its scores**

| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | mean precision top 100 | mean fleet precision top 0.5% | decision |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| baseline: the 135 inputs | 0 | 0.7237 / 0.7311 / 0.7657 / 0.7739 | 0.7486 | - | - | - | 0.1350 | 0.0512 | reference |
| device_daily_detail bios_version | 2 | 0.7115 / 0.7305 / 0.7686 / 0.7692 | 0.7449 | -0.0121 / -0.0006 / +0.0029 / -0.0047 | -0.0036 | 1/4 | 0.1350 | 0.0424 | not kept |
| device_daily_detail country | 2 | 0.7100 / 0.7321 / 0.7688 / 0.7732 | 0.7460 | -0.0136 / +0.0010 / +0.0032 / -0.0007 | -0.0025 | 2/4 | 0.1400 | 0.0389 | not kept |
| device_daily_detail cpu | 9 | 0.7209 / 0.7250 / 0.7662 / 0.7700 | 0.7455 | -0.0027 / -0.0061 / +0.0006 / -0.0039 | -0.0030 | 1/4 | 0.1400 | 0.0424 | not kept |
| device_daily_detail device_role_type | 2 | 0.7123 / 0.7310 / 0.7748 / 0.7699 | 0.7470 | -0.0114 / -0.0001 / +0.0092 / -0.0040 | -0.0016 | 1/4 | 0.1275 | 0.0458 | not kept |
| device_daily_detail domain | 2 | 0.7369 / 0.7516 / 0.7868 / 0.8013 | 0.7692 | +0.0132 / +0.0206 / +0.0211 / +0.0274 | +0.0206 | 4/4 | 0.1350 | 0.0562 | kept |
| device_daily_detail os_version | 2 | 0.7144 / 0.7251 / 0.7735 / 0.7641 | 0.7443 | -0.0092 / -0.0060 / +0.0078 / -0.0098 | -0.0043 | 1/4 | 0.1450 | 0.0460 | not kept |
| device_daily_detail ram_gb | 9 | 0.7174 / 0.7264 / 0.7609 / 0.7702 | 0.7437 | -0.0063 / -0.0046 / -0.0048 / -0.0037 | -0.0048 | 0/4 | 0.1375 | 0.0477 | not kept |
| device_daily_detail reboot_required | 2 | 0.7213 / 0.7299 / 0.7725 / 0.7704 | 0.7485 | -0.0024 / -0.0012 / +0.0068 / -0.0035 | -0.0000 | 1/4 | 0.1400 | 0.0406 | not kept |
| C without domain top 25 | 25 | 0.7594 / 0.7394 / 0.7972 / 0.7999 | 0.7740 | +0.0357 / +0.0083 / +0.0316 / +0.0260 | +0.0254 | 4/4 | 0.1450 | 0.0622 | kept |
| C without domain top 50 | 50 | 0.7530 / 0.7467 / 0.8097 / 0.7916 | 0.7752 | +0.0293 / +0.0157 / +0.0440 / +0.0177 | +0.0267 | 4/4 | 0.1650 | 0.0566 | kept |
| C without domain top 100 | 100 | 0.7483 / 0.7515 / 0.8042 / 0.7995 | 0.7759 | +0.0246 / +0.0204 / +0.0386 / +0.0256 | +0.0273 | 4/4 | 0.1500 | 0.0590 | kept |
| C without domain top 200 | 200 | 0.7476 / 0.7658 / 0.8025 / 0.7948 | 0.7777 | +0.0240 / +0.0347 / +0.0368 / +0.0208 | +0.0291 | 4/4 | 0.1675 | 0.0626 | kept |
| C without domain top all | 1031 | 0.7502 / 0.7713 / 0.8036 / 0.7996 | 0.7812 | +0.0266 / +0.0402 / +0.0380 / +0.0257 | +0.0326 | 4/4 | 0.1525 | 0.0666 | kept |
| D without domain | 113 | 0.7243 / 0.7370 / 0.7783 / 0.7780 | 0.7544 | +0.0007 / +0.0059 / +0.0126 / +0.0041 | +0.0058 | 4/4 | 0.1425 | 0.0437 | not kept |

| seed | candidate | gain per fold | mean gain | better | passes |
|---|---|---|---:|---:|---|
| seed 1 | 7A profile+versions+names | +0.0579 / +0.0191 / +0.0361 / +0.0186 | +0.0329 | 4/4 | yes |
| seed 1 | 7D untested columns | +0.0287 / +0.0301 / +0.0254 / +0.0193 | +0.0259 | 4/4 | yes |
| seed 1 | 7D device_daily_detail only | +0.0250 / +0.0176 / +0.0226 / +0.0258 | +0.0228 | 4/4 | yes |
| seed 1 | 7C top 25 | +0.0571 / +0.0370 / +0.0387 / +0.0287 | +0.0404 | 4/4 | yes |
| seed 1 | 7C top 200 | +0.0418 / +0.0394 / +0.0369 / +0.0307 | +0.0372 | 4/4 | yes |
| seed 2 | 7A profile+versions+names | +0.0441 / +0.0275 / +0.0435 / +0.0266 | +0.0354 | 4/4 | yes |
| seed 2 | 7D untested columns | +0.0328 / +0.0274 / +0.0261 / +0.0340 | +0.0301 | 4/4 | yes |
| seed 2 | 7D device_daily_detail only | +0.0229 / +0.0339 / +0.0255 / +0.0340 | +0.0290 | 4/4 | yes |
| seed 2 | 7C top 25 | +0.0478 / +0.0315 / +0.0348 / +0.0395 | +0.0384 | 4/4 | yes |
| seed 2 | 7C top 200 | +0.0478 / +0.0489 / +0.0425 / +0.0400 | +0.0448 | 4/4 | yes |

| AD domain code | examples W35-W38 | device-health rate | linked-ticket rate |
|---|---:|---:|---:|
| 3019819413.0 | 11,756 | 0.0083 | 0.0582 |
| 2645012151.0 | 5,296 | 0.0026 | 0.0113 |
| 1233252507.0 | 5,184 | 0.0556 | 0.1991 |
| 1999479216.0 | 3,691 | 0.0488 | 0.0577 |
| 70176287.0 | 2,044 | 0.0000 | 0.0357 |
| 1387952873.0 | 1,377 | 0.0428 | 0.0944 |
| 3846179506.0 | 1,320 | 0.0250 | 0.0492 |
| 4213713810.0 | 1,103 | 0.0390 | 0.0517 |
| 3374745062.0 | 158 | 0.0506 | 0.2848 |
| 1663152905.0 | 66 | 0.0000 | 0.0000 |
| 2619389026.0 | 56 | 0.0000 | 0.0357 |
| 494311016.0 | 31 | 0.0000 | 0.1935 |
| 3315366522.0 | 3 | 0.0000 | 0.0000 |
| 1620795495.0 | 2 | 0.0000 | 0.0000 |
| 3860196303.0 | 2 | 0.0000 | 0.0000 |

Inputs selected in all 4 folds (7C top 200): 125; by source per fold: 2026-W36: recent14d 43, recent7d 37, recent3d 28, ratio 19, modelz 18, versions 11, network_adapter 11, health_top_process 9; 2026-W37: recent14d 44, recent7d 36, modelz 25, recent3d 24, ratio 20, versions 11, network_adapter 11, health_top_process 9; 2026-W38: recent14d 42, recent7d 35, modelz 26, ratio 23, recent3d 22, network_adapter 12, versions 10, health_top_process 9; 2026-W39: recent14d 38, recent7d 38, modelz 25, recent3d 24, ratio 22, network_adapter 11, versions 10, health_top_process 9

### E8. The raw days (neural networks)

- **Question.** Do small networks reading the 42 x 15 daily readings beat or add to the tree model?
- **Why.** Summaries may lose the order of events.
- **Method.** Prompt 11e step 8: small neural networks on the raw days (fleet folds only).
- **Result.** best CNN cnn_16_7 -0.0174 vs tree, combined +0.0064 (4/4); best GRU gru_32_2 -0.0257, combined +0.0028 (4/4)
- **Source.** `runs/2026-10-24_11e/11e_step8_nn.json`
- **Decision.** Not kept
- **Reason.** Add-on rule (combination vs the tree).

**Every value tried and its scores**

| configuration | fold AUC W36 / W37 / W38 / W39 | mean AUC | mean precision top 100 | epochs per fold |
|---|---|---:|---:|---|
| cnn_16_3 | 0.7081 / 0.7129 / 0.7443 / 0.7414 | 0.7267 | 0.0825 | [10, 9, 11, 10] |
| cnn_16_7 | 0.6978 / 0.7164 / 0.7527 / 0.7577 | 0.7311 | 0.0900 | [13, 7, 10, 10] |
| cnn_32_3 | 0.7172 / 0.7193 / 0.7393 / 0.7414 | 0.7293 | 0.0925 | [7, 7, 9, 10] |
| cnn_32_7 | 0.6979 / 0.7190 / 0.7482 / 0.7513 | 0.7291 | 0.0825 | [9, 9, 9, 10] |
| cnn_64_3 | 0.7140 / 0.7134 / 0.7436 / 0.7508 | 0.7305 | 0.0975 | [5, 7, 9, 10] |
| cnn_64_7 | 0.7138 / 0.7195 / 0.7410 / 0.7457 | 0.7300 | 0.1050 | [5, 7, 9, 7] |
| gru_16_1 | 0.6976 / 0.6978 / 0.7354 / 0.7465 | 0.7193 | 0.1025 | [13, 7, 29, 21] |
| gru_16_2 | 0.6946 / 0.7092 / 0.7394 / 0.7351 | 0.7196 | 0.0825 | [18, 7, 11, 16] |
| gru_32_1 | 0.6900 / 0.7054 / 0.7389 / 0.7360 | 0.7176 | 0.0925 | [10, 7, 11, 16] |
| gru_32_2 | 0.6892 / 0.7080 / 0.7406 / 0.7536 | 0.7228 | 0.0750 | [10, 7, 11, 16] |
| gru_64_1 | 0.6938 / 0.7055 / 0.7361 / 0.7300 | 0.7164 | 0.0850 | [10, 9, 11, 8] |
| gru_64_2 | 0.6881 / 0.7079 / 0.7421 / 0.7263 | 0.7161 | 0.0700 | [10, 9, 10, 8] |

| best of each | NN mean AUC | tree mean AUC | combined mean AUC | combined gain per fold | mean gain | better | NN / tree / combined precision top 100 | decision |
|---|---:|---:|---:|---|---:|---:|---|---|
| cnn_16_7 | 0.7311 | 0.7486 | 0.7550 | +0.0037 / +0.0084 / +0.0081 / +0.0056 | +0.0064 | 4/4 | 0.0900 / 0.1350 / 0.1100 | not kept |
| gru_32_2 | 0.7228 | 0.7486 | 0.7514 | +0.0001 / +0.0059 / +0.0012 / +0.0040 | +0.0028 | 4/4 | 0.0750 / 0.1350 / 0.1150 | not kept |

### E9. Input set for Prompt 11c

- **Decision.** Prompt 11c uses the 135 inputs + the top 25 extra inputs chosen in each training run by the impurity importance of a v6 Random Forest fitted on the training weeks, from the step 7C pool (the 14 fleet groups, the last-3/7/14-day summaries, the five ratios, the hardware-model z-scores, the training-week ticket rates of model / make / chassis / OS, the OS-build flags and the step-1 columns with no earlier test, incl. the AD domain) - set '7C: C top 25', fold-mean gain +0.0334 (4/4 folds)
- **Reason.** It passes the add-on rule and passed again with seeds 1 and 2 (yes); the best passing set ('7C: C top 200', +0.0399) is within the 0.008 switching threshold, and this one uses the fewest inputs. Caveat: the AD domain is a business-unit prior (device-health rate 0.04%-5.5% and linked-ticket rate 1%-28% by domain), so 11c must also report the same recipe without the domain inputs ('7C no domain: C without domain top 25', +0.0254, also passing). Nothing else in steps 1-6 and 8 passed (best: ticket rates +0.0148, CNN + tree +0.0064).

| item | best setting | mean gain | better | kept |
|---|---|---:|---:|---|
| 1 memory pressure (drop) | drop the 9 inputs | +0.0000 | 0/4 | no change (Mac-only reading) |
| 2 two windows | last 3 days: recent_3d | +0.0051 | 3/4 | no |
| 3 similar PCs | min 20 rows: model_z_min20 | +0.0089 | 4/4 | no |
| 4 ratios | sys_errors_per_uptime_day: ratio_sys_errors_per_uptime_day | +0.0012 | 3/4 | no |
| 5 tsfresh | fdr 0.05: tsfresh_fdr0.05 | +0.0058 | 3/4 | no |
| 6 names: OS-build flags | os builds top 100: os_build_top100 | -0.0015 | 2/4 | no |
| 6 names: ticket rates (cross-fitted) | rates cut 20 m 0: rates_cut20_m0_crossfit | +0.0148 | 4/4 | no |
| 7A profile + versions + names | A: profile+versions+names | +0.0293 | 4/4 | yes |
| 7B event-log on the 15% sample | B: eventlog_on_sample | +0.0158 | 4/4 | no |
| 7C all extras, training-week selection | C top 200: all_extras_top200 | +0.0399 | 4/4 | yes |
| 7C2 all extras + tsfresh, selection | C2 top 50: all_extras_tsfresh_top50 | +0.0296 | 4/4 | yes |
| 7D untested columns | D: untested_columns | +0.0232 | 4/4 | yes |
| 7C without the AD domain | C without domain top all: all_extras_no_domain_topall | +0.0326 | 4/4 | yes |
| 7D without the AD domain | D without domain: untested_no_domain | +0.0058 | 4/4 | no |
| 8 CNN + tree combined | cnn_16_7 | +0.0064 | 4/4 | no |
| 8 GRU + tree combined | gru_32_2 | +0.0028 | 4/4 | no |

### Time per item

| item | minutes |
|---|---:|
| 11e step 0 base frame and baseline | 1.0 |
| 11e step 2 two windows | 2.3 |
| 11e step 3 similar PCs | 0.9 |
| 11e step 4 ratios | 4.4 |
| 11e step 6a OS build flags | 2.3 |
| 11e step 6 ticket rates (leave-one-out, failed approach) | 2.3 |
| 11e step 6 names (OS flags + leave-one-out rates, run 1) | 4.7 |
| 11e step 6 ticket rates (cross-fitted) | 3.0 |
| 11e step 6 names (cross-fitted rates rerun) | 3.0 |
| 11e step 1 memory pressure test | 0.4 |
| 11e step 8 neural networks | 35.0 |
| 11e step 1 column table (run 1) | 54.8 |
| 11e step 7A (run 1) | 0.5 |
| 11e step 7B (run 1) | 0.2 |
| 11e step 7D (run 1, users leak) | 5.4 |
| 11e step 5 tsfresh extraction | 63.0 |
| 11e step 7A (run 2) | 0.2 |
| 11e step 7B (run 2) | 0.1 |
| 11e step 7D (run 2) | 7.4 |
| 11e step 7C all extras with selection | 7.9 |
| 11e step 7 near misses (A, B, C, D; run 2) | 16.3 |
| 11e step 5 tsfresh | 20.4 |
| 11e kept checks 1 untested device_daily_detail columns | 1.7 |
| 11e kept checks 3 selected inputs | 0.5 |
| 11e kept checks 2 seeds | 6.6 |
| 11e kept checks | 11.1 |
| 11e domain checks | 7.2 |
| 11e step 7C2 all extras + tsfresh with selection | 14.9 |
| 11e step 7 near misses (C2 run) | 16.8 |
| 11e step 1 column table (run 2, population PCs only) | 66.5 |
| 11e step 7 (run 1, stopped: users leak) | - (stopped at 08:34 after A, B, D and C top 25 / 50) |

## Prompt 11f (24 Oct): every exclusion and untested assumption, in one pass

*Setup. Choices on the folds only; W40-W43 never read (tickets cut at the 27 Sep label cut-off, telemetry before 28 Sep). Reference frame R0 = Prompt 11c's training frame rebuilt on the current data (W23-W34 Saturday design + W35-W39 v6 design, 45 / 7 inputs, 182,907 rows, 3,648 device-health cases); every variant changes one rule, is trained on the four forward folds with the v6 Random Forest (400 trees, balanced, no depth limit, missing as missing, seed 42) and is scored on R0's validation rows W36 / W37 / W38 / W39 (the v6 design: the same rows and labels for every variant) and on its own validation rows. Corrections are applied because they are errors; judgement calls switch only under Prompt 11d's switching rule (mean gain >= 0.008 and better on >= 3 of 4 folds), with a paired bootstrap 95% interval (500 resamples inside each fold). Per-PC predictions: `runs/2026-10-24_11f/predictions/`; every score: `outputs/results/all_results.csv` (prompt 11f).*

### F1. Every place data is dropped (step 1)

- **Question.** Where, from the raw files to the served model, is data dropped, how much per week, why, and was the reason tested?
- **Why.** Exclusions had been found one at a time (Macs, retired PCs, the caller bar, the 60-day filter, the AD domain), each costing a rerun.
- **Method.** Read every pull query, script and config; located each drop point by file and line; counted what each removes per week (W23-W39 only): raw rows (DuckDB over the raw weekly files), tickets, labels, links, registry groups, example stages, serving; rebuilt Prompt 11c's frame to count the example stage.
- **Result.** 44 drop points (`step1_drop_ledger.csv`), 1,148 per-week counts (`step1_drop_per_week.csv`), the raw parse counts of 36 table-weeks (`step1_raw_parse.csv`). Five errors found, not judgements: (1) the W34 tickets never reached the store (F2); (2) the fleet ticket loader still read the 217,285 caller links (by the cut-off) that Prompt 11c dropped; (3) Prompt 11c's W23-W34 examples use v4 labels, no serial links and no physical-damage rule while W35-W39 use v5, serial links and the rule; (4) its Saturday label windows reach into the validation week (W34's window ends 4 Sep; 82 of the 157 W36 validation positives are also training labels, F6); (5) its window contest ran Random Forest with depth 10 while the served forest has no depth limit. 97.7% of v5 device-health tickets (195,115 of 199,711) link to no PC under the rule in use: 104,152 name a CI that is not an Orion PC (POS registers, Linux servers, VMs, business applications, debit readers), 46,272 carry no CI name and a serial not in the fleet, 44,640 carry no CI name and a junk or empty serial, 48 name a retired non-registry host, 3 a fleet-list host missing from the registry. Parse stage W31-W39: 23.6M crash rows, 15.3M of them '[no results]' (a PC-day without a crash counts 0); 3.9M event rows without a category; 126,294 PC-days (0.6%) with several raw rows (the maximum is kept); 6-12 rows without a PC name per table.
- **Source.** `runs/2026-10-24_11f/step1_drop_ledger.csv`, `step1_drop_per_week.csv`, `step1_raw_parse.csv`, `step1_drops.json`, `docs/thesis/ASSUMPTIONS.md`
- **Decision.** Errors corrected or recorded; the judgement calls that remove more than 1% of PCs, tickets or cases were tested (F6-F8); the rest are listed with what each would take to test.
- **Reason.** Requested; an error is corrected, a judgement is tested.

### F2. The W34 tickets were never in the ticket store

- **Question.** Does data/tickets hold every ticket of the raw ServiceNow files?
- **Why.** Step 1 counted 6 tickets for W34 (17-23 Aug) against ~100,000 in every other week.
- **Method.** Compared the raw week folder with the store; rebuilt W34 with Prompt 11d2's per-week rebuild (`scripts/p11f_fix_w34_tickets.py`: parse, v4 label, links, v5 labels, fleet links); old files kept in `runs/2026-10-24_11f/replaced/`; raw files only read.
- **Result.** `snow_history.jsonl.gz` of W34 held 100,610 tickets; the history build of 24 Oct 01:28-01:35 wrote W23-W33 and skipped W34. After the fix the store holds 8,825-17,039 tickets a day for 17-23 Aug, within 4 of the API count on every day. 22,094 v4 / 12,172 v5 device-health tickets; 268 linked to a fleet PC. Prompt 11c's W32 / W33 / W34 examples had 101 / 125 / 22 device-health cases fewer than the rebuilt frame (their 14-day label windows reach 17-23 Aug).
- **Source.** `runs/2026-10-24_11f/fix_w34_tickets.json`
- **Decision.** Fixed in the derived store (data/tickets, labels, data/fleet/ticket_links.parquet). Every study since Prompt 11d (11d, 11d2, 11e, 11c) ran without these tickets; trained with and without in F6 (B_asfound vs R0: +0.0016, 2/4, CI [-0.0082, +0.0106]) the missing tickets change the scores less than the noise, but they are cases.
- **Reason.** A missing week is an omission; Prompt 11d2's completeness check compared the API with the raw files, not with the store.

### F3. Every fixed number (step 2)

- **Question.** Which thresholds, cut-offs, windows, defaults and constants are fixed, and which were tested?
- **Why.** Prompt 14 needs a register to check.
- **Method.** Every leaf of every config YAML (line from the YAML node) and every module constant, numeric comparison and numeric keyword of the fleet-path code (Python syntax trees), plus the thresholds inside SQL strings; a curated table assigns tested / judgement / design / rule / grid / report setting / not used.
- **Result.** 867 values: rule 254, design 172, report setting 119, not used by v6 113, values tried (grid) 85, tested 73, judgement 51. The 51 judgement values are listed in `docs/thesis/PARAMETERS.md` section 2 with a reason each.
- **Source.** `docs/thesis/PARAMETERS.md`, `runs/2026-10-24_11f/step2_parameters.csv`
- **Decision.** Register written; judgement values untested stay untested (cost / benefit in ASSUMPTIONS section 7).
- **Reason.** Most untested values are display or report settings; the ones that shape data are tested in F6-F8.

### F4. What the sources hold that we never took (step 3)

- **Question.** Which Orion tables and columns and ServiceNow fields were never pulled, and are any worth taking? Are there macOS logs?
- **Why.** Macs have no log signals; other sources may hold readings we lack.
- **Method.** `docs/source_catalog.csv` (28 views, 380 columns, Prompt D) against the column lists of the pull scripts; Mac PCs counted in the W35 raw files of every log / event table; all 105 stored ServiceNow fields with fill rates (W30).
- **Result.** 269 of 380 columns not pulled (11 tables entirely: disk latency, GPU use, Intune certificates, remediation log, Orion's slowness / stability / storage predictions, the three Tanium target tables, user profiles); 88 pulled for the fleet, 12 for store PCs only, 11 as counts / names. macOS logs: the Windows event log (`system_events_daily_log`) holds 0 rows for the 39,996 Macs; `device_driver_errors` and `hygiene_checks` 0 Macs; the performance-event, crash, top-process and battery tables hold 37,3xx Macs each and `event_details` (15% sample) 5,653 Macs with network latency, Wi-Fi, app-crash and CPU evidence; no table of `data_oasis_orion_raw_vw` holds a macOS unified log, crash report or kernel panic, so Macs have no log signals in this dataset (other datasets: list them, NEXT_DOWNLOADS item 0). ServiceNow: 22 of 105 fields used; 17 unused fields have a use (department / store, structured resolution type, knowledge article, issue start, reopened, correlation id, contact type, opened by).
- **Source.** `runs/2026-10-24_11f/step3_source_gaps.csv`, `step3_servicenow_fields.csv`, `step3_sources.json`
- **Decision.** Eight items with a clear use written as exact queries into `docs/NEXT_DOWNLOADS.md` (Orion's own predictions, remediation log and targets, disk latency, GPU, device-detail extras, category scores, driver class, ServiceNow Feb-May, plus a metadata query for macOS log tables); none run (no VPN; 403).
- **Reason.** Each has a stated use and a test after download.

### F5. Every one of the 385,652 fleet PCs (step 4)

- **Question.** What is each fleet PC, and how many device-health tickets does each group have?
- **Why.** About 13,000 PCs were none of Windows desktop / laptop, Mac or virtual machine.
- **Method.** Fleet list (`fleet_pcs.csv.gz`, short host) joined to the registry; hosts without a registry row split by their readings; device-health tickets by the fleet link rule (CI short name for hosts without a registry row), opened 1 Jun - 27 Sep.
- **Result.** In the population 303,299 (3,154 device-health tickets on 2,820 PCs); Macs 39,996 (1,190 on 580 PCs); virtual machines 29,380 (102 on 98); no registry row, first device rows after 27 Sep 11,761 (6; incl. 436 Mac17,8, 368 virtual); other chassis 1,086 (3); not Windows 113 (2); ambiguous names 10 (0); performance rows only 7 (0). Sum 385,652. The ~13,000 are 11,761 + 1,086 + 113 + 10 + 7 = 12,977. Outside the list: 46,421 retired Windows PCs in the population (145 device-health tickets) and 18,609 retired non-registry hosts (10,786 virtual, 6,754 Mac; 50 tickets name them).
- **Source.** `runs/2026-10-24_11f/step4_population.json`, `step4_population.csv`, `step4_population_hosts.csv.gz`
- **Decision.** Macs and retired Macs / others join Prompt 11c2; virtual machines join 11c2 as a candidate segment (F7); other chassis, not-Windows and ambiguous PCs stay out (5 device-health tickets in 17 weeks); the 11,761 new PCs are Windows desktops / laptops that the registry (built on W31-W39) does not know: the registry must be rebuilt with the serving weeks before every list.
- **Reason.** Counts above; tests in F7.

### F6. Corrections to Prompt 11c's frame

- **Question.** What do the four errors change, trained with and without?
- **Why.** Prompt 11c's windows, algorithm contest, learning curve and add-ons were run on this frame.
- **Method.** R0 vs B_asfound (W34 tickets missing), C_labels_v5 (v5 labels in W23-W34), C_serial (serial links in W23-W34), C_phys_sat (physical-damage PCs left out in W23-W34), C_purge (Saturday rows whose label window reaches the validation week left out of that fold) and R1 = all four. Controls: leave out W33 / W32 / W33+W34 of fold 1 (same data loss without the leak) and seeds 1 and 2.
- **Result.** Serial links add +0.0393 (4/4, CI [+0.027, +0.051]): the validation truth contains serial-linked positives, so a model that never sees them is worse. Labels v5 +0.0046, physical damage +0.0006, missing W34 tickets +0.0016: inside the noise. Fold-safe windows: fold 1 falls from 0.7789 to 0.7129; leaving out W33 instead gives +0.0133, W32 +0.0072, W33+W34 -0.0486: the drop is the leak, not the data loss; seeds 1 and 2: -0.0543 and -0.0807 on fold 1. R1 vs R0: +0.0204 (3/4, CI [+0.0088, +0.0342]; seeds 1 and 2: +0.0180 and +0.0177). R1's fold AUCs are 0.7741 / 0.7722 / 0.7789 / 0.7954 (mean 0.7801); R0's 0.7789 / 0.7251 / 0.7579 / 0.7771 (mean 0.7597).
- **Source.** `runs/2026-10-24_11f/step5_tests.json`, `step5_controls.json`, `variants/*.json`
- **Decision.** R1 is the reference frame for Prompt 11c2: v5 labels, serial links, physical damage left out, label windows that do not reach the validation week. Every Prompt 11c result trained on `data/examples_11c` (learning curve, windows, algorithm contest, add-ons, list design) must be rerun on R1.
- **Reason.** Errors are corrected, not tested for adoption; the size of each is reported.

**Every value tried and its scores**

| variant | what | rows | device health | AUC on R0's validation rows W36 / W37 / W38 / W39 | mean | vs | gain per fold | mean gain | better | bootstrap 95% | mean precision top 100 | own rows AUC W36-W39 | decision |
|---|---|---:|---:|---|---:|---|---|---:|---:|---|---:|---|---|
| R0 | Prompt 11c's frame rebuilt (W34 tickets restored) | 182,907 | 3,648 | 0.7789 / 0.7251 / 0.7579 / 0.7771 | 0.7597 |  | - | - | -/4 | - | 0.140 | 0.7789 / 0.7251 / 0.7579 / 0.7771 | reference |
| B_asfound | as Prompt 11c built it: W34 tickets (17-23 Aug) missing | 170,431 | 3,400 | 0.7871 / 0.7201 / 0.7628 / 0.7753 | 0.7613 | R0 | +0.0082 / -0.0050 / +0.0049 / -0.0018 | +0.0016 | 2/4 | [-0.0082, +0.0106] | 0.143 | 0.7871 / 0.7201 / 0.7628 / 0.7753 | corrected |
| C_labels_v5 | W23-W34 labels v5 (as W35-W39) instead of v4 | 180,096 | 3,591 | 0.7742 / 0.7273 / 0.7735 / 0.7825 | 0.7644 | R0 | -0.0047 / +0.0022 / +0.0156 / +0.0054 | +0.0046 | 3/4 | [-0.0037, +0.0124] | 0.148 | 0.7742 / 0.7273 / 0.7735 / 0.7825 | corrected |
| C_serial | W23-W34 serial links added (as W35-W39) | 265,199 | 5,261 | 0.8514 / 0.7708 / 0.7876 / 0.7863 | 0.7990 | R0 | +0.0725 / +0.0458 / +0.0297 / +0.0092 | +0.0393 | 4/4 | [+0.0270, +0.0509] | 0.165 | 0.8514 / 0.7708 / 0.7876 / 0.7863 | corrected |
| C_phys_sat | W23-W34 physical-damage PCs left out (as W35-W39) | 181,389 | 3,618 | 0.7748 / 0.7105 / 0.7766 / 0.7797 | 0.7604 | R0 | -0.0041 / -0.0146 / +0.0187 / +0.0025 | +0.0006 | 2/4 | [-0.0076, +0.0087] | 0.150 | 0.7748 / 0.7105 / 0.7766 / 0.7797 | corrected |
| C_purge | Saturday rows whose label window reaches the validation week left out of that fold | 182,907 | 3,648 | 0.7129 / 0.7251 / 0.7579 / 0.7771 | 0.7432 | R0 | -0.0660 / +0.0000 / +0.0000 / +0.0000 | -0.0165 | 0/4 | [-0.0234, -0.0103] | 0.130 | 0.7129 / 0.7251 / 0.7579 / 0.7771 | corrected |
| R1 | all four corrections (v5 labels, serial links, physical damage left out, fold-safe label windows) | 257,882 | 5,116 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | 0.7801 | R0 | -0.0048 / +0.0471 / +0.0210 / +0.0182 | +0.0204 | 3/4 | [+0.0088, +0.0342] | 0.150 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | corrected |
| K_drop_W33_fold1 | control: W33 rows left out of fold 1's training (R0) | 182,907 | 3,648 | 0.7922 / 0.7251 / 0.7579 / 0.7771 | 0.7631 | R0 | +0.0133 / +0.0000 / +0.0000 / +0.0000 | +0.0033 | 1/4 | [-0.0010, +0.0079] | 0.143 | 0.7922 / 0.7251 / 0.7579 / 0.7771 | control |
| K_drop_W32_fold1 | control: W32 rows left out of fold 1's training (R0) | 182,907 | 3,648 | 0.7861 / 0.7251 / 0.7579 / 0.7771 | 0.7615 | R0 | +0.0072 / +0.0000 / +0.0000 / +0.0000 | +0.0018 | 1/4 | [-0.0025, +0.0055] | 0.143 | 0.7861 / 0.7251 / 0.7579 / 0.7771 | control |
| K_drop_W33_W34_fold1 | control: W33 + W34 rows left out of fold 1's training (R0) | 182,907 | 3,648 | 0.7303 / 0.7251 / 0.7579 / 0.7771 | 0.7476 | R0 | -0.0486 / +0.0000 / +0.0000 / +0.0000 | -0.0121 | 0/4 | [-0.0188, -0.0056] | 0.130 | 0.7303 / 0.7251 / 0.7579 / 0.7771 | control |
| R0_seed1 | R0, Random Forest seed 1 | 182,907 | 3,648 | 0.7710 / 0.7297 / 0.7644 / 0.7855 | 0.7627 |  | - | - | -/4 | - | 0.147 | 0.7710 / 0.7297 / 0.7644 / 0.7855 | reference |
| C_purge_seed1 | fold-safe label windows, seed 1 | 182,907 | 3,648 | 0.7167 / 0.7297 / 0.7644 / 0.7855 | 0.7491 | R0_seed1 | -0.0543 / +0.0000 / +0.0000 / +0.0000 | -0.0136 | 0/4 | [-0.0206, -0.0072] | 0.140 | 0.7167 / 0.7297 / 0.7644 / 0.7855 | control |
| R1_seed1 | R1 (all four corrections), seed 1 | 257,882 | 5,116 | 0.7621 / 0.7744 / 0.7917 / 0.7944 | 0.7806 | R0_seed1 | -0.0089 / +0.0446 / +0.0273 / +0.0089 | +0.0180 | 3/4 | [+0.0062, +0.0301] | 0.140 | 0.7621 / 0.7744 / 0.7917 / 0.7944 | control |
| R0_seed2 | R0, Random Forest seed 2 | 182,907 | 3,648 | 0.7829 / 0.7266 / 0.7603 / 0.7706 | 0.7601 |  | - | - | -/4 | - | 0.150 | 0.7829 / 0.7266 / 0.7603 / 0.7706 | reference |
| C_purge_seed2 | fold-safe label windows, seed 2 | 182,907 | 3,648 | 0.7022 / 0.7266 / 0.7603 / 0.7706 | 0.7399 | R0_seed2 | -0.0807 / +0.0000 / +0.0000 / +0.0000 | -0.0202 | 0/4 | [-0.0270, -0.0138] | 0.140 | 0.7022 / 0.7266 / 0.7603 / 0.7706 | control |
| R1_seed2 | R1 (all four corrections), seed 2 | 257,882 | 5,116 | 0.7696 / 0.7682 / 0.7739 / 0.7996 | 0.7778 | R0_seed2 | -0.0133 / +0.0416 / +0.0137 / +0.0290 | +0.0177 | 3/4 | [+0.0040, +0.0304] | 0.158 | 0.7696 / 0.7682 / 0.7739 / 0.7996 | control |

### F7. Judgement calls, trained with and without

- **Question.** Do the exclusions and design choices that remove > 1% of PCs, tickets or cases, or could change a decision, change the score?
- **Why.** Step 5 of the prompt.
- **Method.** Each against R1 on R0's validation rows: virtual machines in; other chassis and OS-unknown in; retired PCs out; clean-PC hold-out 0 (share 0.5 -> 0); every device-health ticket a positive; no text-name links; physical-damage PCs kept; W35-W39 first tickets judged on tickets from 1 Jun; healthy sample salted by week; no W23-W34 rows; known-problem rows out of training.
- **Result.** None switches. Virtual machines in -0.0010 (CI [-0.0075, +0.0059]); inside the 2,743 virtual-machine validation rows (12 device-health) the model trained with them scores 0.824 pooled (fold AUCs 0.749 / 0.999 / 0.905 / 0.880), the model trained without them 0.680 (0.597 / 0.648 / 0.923 / 0.677). Other chassis / OS unknown -0.0026 (112 validation rows, 0 cases: no AUC). Retired out -0.0034; share 0 +0.0009; every device-health ticket +0.0030; physical damage kept -0.0013; tickets from 1 Jun -0.0010; salted sample -0.0065; known-problem rows out -0.0032. No W23-W34 rows -0.0260 (CI [-0.038, -0.015]): the Saturday weeks help. No text-name links -0.0754 (0/4, CI [-0.094, -0.056]) - but text-linked positives are 55-70 of 126-163 validation positives each week and the model is better on them (R1 AUC 0.774 / 0.772 / 0.779 / 0.795 with them, 0.750 / 0.755 / 0.803 / 0.796 without), so part of the loss is that the truth contains cases the no-text model never saw; scored without them J_notext is 0.774 / 0.784 / 0.839 / 0.830.
- **Source.** `runs/2026-10-24_11f/step5_tests.json` (comparisons, posthoc), `variants/J_*.json`
- **Decision.** All current rules kept. Virtual machines join Prompt 11c2 as a candidate segment (no cost to the Windows score; better inside the group, on 12 cases); text-name links stay (but see ASSUMPTIONS section 7).
- **Reason.** The switching rule; groups with data for a model go to 11c2.

**Every value tried and its scores**

| variant | what | rows | device health | AUC on R0's validation rows W36 / W37 / W38 / W39 | mean | vs | gain per fold | mean gain | better | bootstrap 95% | mean precision top 100 | own rows AUC W36-W39 | decision |
|---|---|---:|---:|---|---:|---|---|---:|---:|---|---:|---|---|
| R1 | all four corrections (v5 labels, serial links, physical damage left out, fold-safe label windows) | 257,882 | 5,116 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | 0.7801 | R0 | -0.0048 / +0.0471 / +0.0210 / +0.0182 | +0.0204 | 3/4 | [+0.0088, +0.0342] | 0.150 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | corrected |
| J_vm | virtual machines in the population | 265,652 | 5,264 | 0.7632 / 0.7754 / 0.7872 / 0.7909 | 0.7792 | R1 | -0.0110 / +0.0032 / +0.0083 / -0.0044 | -0.0010 | 2/4 | [-0.0075, +0.0059] | 0.148 | 0.7701 / 0.7876 / 0.7981 / 0.8000 | keep the current rule |
| J_other | Windows PCs of the other chassis types and OS-unknown PCs in the population | 258,177 | 5,121 | 0.7569 / 0.7721 / 0.7866 / 0.7944 | 0.7775 | R1 | -0.0172 / -0.0001 / +0.0077 / -0.0010 | -0.0026 | 1/4 | [-0.0088, +0.0045] | 0.145 | 0.7580 / 0.7724 / 0.7855 / 0.7938 | keep the current rule |
| J_retired_out | retired PCs (active Feb-Jul, gone by 27 Jul) out of the population | 249,899 | 4,951 | 0.7631 / 0.7686 / 0.7870 / 0.7884 | 0.7768 | R1 | -0.0110 / -0.0036 / +0.0081 / -0.0069 | -0.0034 | 1/4 | [-0.0099, +0.0038] | 0.152 | 0.7631 / 0.7686 / 0.7870 / 0.7884 | keep the current rule |
| J_share0 | no clean PCs held out for the test pool (clean_pc_test_share 0) | 257,879 | 5,116 | 0.7731 / 0.7675 / 0.7929 / 0.7907 | 0.7810 | R1 | -0.0010 / -0.0047 / +0.0139 / -0.0047 | +0.0009 | 1/4 | [-0.0052, +0.0080] | 0.142 | 0.7785 / 0.7706 / 0.7997 / 0.7974 | keep the current rule |
| J_allDH | W35-W39: every device-health ticket a positive (one per PC per week) | 258,955 | 5,138 | 0.7741 / 0.7722 / 0.7804 / 0.8061 | 0.7832 | R1 | +0.0000 / +0.0000 / +0.0015 / +0.0107 | +0.0030 | 2/4 | [-0.0013, +0.0080] | 0.155 | 0.7741 / 0.7758 / 0.7836 / 0.8163 | keep the current rule |
| J_notext | no text-name links (training labels) | 155,172 | 3,088 | 0.7044 / 0.6867 / 0.7141 / 0.7138 | 0.7047 | R1 | -0.0697 / -0.0855 / -0.0649 / -0.0816 | -0.0754 | 0/4 | [-0.0936, -0.0562] | 0.100 | 0.7727 / 0.7859 / 0.8414 / 0.8305 | keep the current rule |
| J_phys_kept | physical-damage PCs kept (as non-device-health) | 258,354 | 5,125 | 0.7679 / 0.7737 / 0.7826 / 0.7912 | 0.7788 | R1 | -0.0062 / +0.0015 / +0.0037 / -0.0041 | -0.0013 | 2/4 | [-0.0072, +0.0047] | 0.150 | 0.7695 / 0.7743 / 0.7827 / 0.7913 | keep the current rule |
| J_v6from_jun | W35-W39 first tickets judged on tickets from 1 Jun | 254,012 | 5,039 | 0.7680 / 0.7620 / 0.7945 / 0.7919 | 0.7791 | R1 | -0.0062 / -0.0102 / +0.0156 / -0.0034 | -0.0010 | 1/4 | [-0.0072, +0.0062] | 0.163 | 0.7577 / 0.7542 / 0.7861 / 0.7760 | keep the current rule |
| J_salt | W23-W34 healthy sample salted by week (other PCs each week) | 259,661 | 5,116 | 0.7619 / 0.7686 / 0.7793 / 0.7847 | 0.7736 | R1 | -0.0122 / -0.0036 / +0.0003 / -0.0106 | -0.0065 | 1/4 | [-0.0144, +0.0010] | 0.155 | 0.7619 / 0.7686 / 0.7793 / 0.7847 | keep the current rule |
| J_nosat | no W23-W34 rows (W35-W39 only, as v6) | 38,656 | 777 | 0.7284 / 0.7216 / 0.7645 / 0.8020 | 0.7541 | R1 | -0.0458 / -0.0506 / -0.0144 / +0.0066 | -0.0260 | 1/4 | [-0.0379, -0.0149] | 0.130 | 0.7284 / 0.7216 / 0.7645 / 0.8020 | keep the current rule |
| J_known_out | known-problem rows (a ticket in the 14 days up to the window end) out of training | 257,882 | 5,116 | 0.7599 / 0.7607 / 0.7858 / 0.8015 | 0.7770 | R1 | -0.0142 / -0.0115 / +0.0068 / +0.0061 | -0.0032 | 2/4 | [-0.0103, +0.0039] | 0.150 | 0.7599 / 0.7607 / 0.7858 / 0.8015 | keep the current rule |

### F8. Window and algorithm on the corrected frame

- **Question.** Do Prompt 11c's long-window and Extra-Trees choices survive on R1?
- **Why.** Prompt 11c's contest used the leaky frame and Random Forest with depth 10 against Extra Trees without a depth limit.
- **Method.** Random Forest depth 10 / unlimited and Extra Trees at 45 and 90 days on R1, scored on the same rows; Extra Trees 90 days on R0.
- **Result.** R1 mean AUC: Random Forest 45 d 0.7801; depth 10, 45 d 0.7773 (-0.0029); Extra Trees 45 d 0.7824 (+0.0022); Random Forest 90 d 0.7843 (+0.0041, CI [-0.0071, +0.0159]); depth 10, 90 d 0.7743 (-0.0100 vs unlimited 90 d, CI [-0.0199, -0.0010]); Extra Trees 90 d 0.7885 (+0.0083 vs Random Forest 45 d, CI [-0.0013, +0.0184], 3/4 folds; +0.0042 vs unlimited Random Forest 90 d). On R0 Extra Trees 90 d scores 0.838 on fold 1 (0.779 on R1): the leak flatters long windows.
- **Source.** `runs/2026-10-24_11f/step5_tests.json`, `step5_window_vs_r1.json`
- **Decision.** Prompt 11c's +0.022 for 90 days / Extra Trees is not reproduced: on the corrected frame the gain is +0.008 with an interval that includes 0, and 'Extra Trees beats Random Forest' is mostly the depth-10 limit. Prompt 11c2 must re-run its window and algorithm contests on R1 with a depth-unlimited forest.
- **Reason.** Corrected frame; the switching rule is met only marginally (mean +0.0083, 3/4) and the interval includes 0.

**Every value tried and its scores**

| variant | what | rows | device health | AUC on R0's validation rows W36 / W37 / W38 / W39 | mean | vs | gain per fold | mean gain | better | bootstrap 95% | mean precision top 100 | own rows AUC W36-W39 | decision |
|---|---|---:|---:|---|---:|---|---|---:|---:|---|---:|---|---|
| R1 | all four corrections (v5 labels, serial links, physical damage left out, fold-safe label windows) | 257,882 | 5,116 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | 0.7801 | R0 | -0.0048 / +0.0471 / +0.0210 / +0.0182 | +0.0204 | 3/4 | [+0.0088, +0.0342] | 0.150 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | corrected |
| M_rf10_45 | Random Forest depth 10 at span 42 on R1 | 257,882 | 5,116 | 0.7636 / 0.7731 / 0.7826 / 0.7897 | 0.7773 | R1 | -0.0105 / +0.0009 / +0.0037 / -0.0057 | -0.0029 | 2/4 | [-0.0119, +0.0057] | 0.130 | 0.7636 / 0.7731 / 0.7826 / 0.7897 | keep the current rule |
| M_et_45 | Extra Trees depth None at span 42 on R1 | 257,882 | 5,116 | 0.7624 / 0.7825 / 0.7958 / 0.7888 | 0.7824 | R1 | -0.0118 / +0.0104 / +0.0169 / -0.0066 | +0.0022 | 2/4 | [-0.0051, +0.0105] | 0.165 | 0.7624 / 0.7825 / 0.7958 / 0.7888 | keep the current rule |
| M_rf_90 | Random Forest depth None at span 87 on R1 | 257,882 | 5,116 | 0.7827 / 0.7576 / 0.8019 / 0.7948 | 0.7843 | R1 | +0.0086 / -0.0146 / +0.0229 / -0.0005 | +0.0041 | 2/4 | [-0.0071, +0.0159] | 0.150 | 0.7827 / 0.7576 / 0.8019 / 0.7948 | keep the current rule |
| M_rf10_90 | Random Forest depth 10 at span 87 on R1 | 257,882 | 5,116 | 0.7648 / 0.7637 / 0.7853 / 0.7833 | 0.7743 | M_rf_90 | -0.0180 / +0.0061 / -0.0166 / -0.0116 | -0.0100 | 1/4 | [-0.0199, -0.0010] | 0.128 | 0.7648 / 0.7637 / 0.7853 / 0.7833 | keep the current rule |
| M_et_90 | Extra Trees depth None at span 87 on R1 | 257,882 | 5,116 | 0.7793 / 0.7788 / 0.8097 / 0.7862 | 0.7885 | M_rf_90 | -0.0034 / +0.0212 / +0.0078 / -0.0086 | +0.0042 | 2/4 | [-0.0042, +0.0137] | 0.165 | 0.7793 / 0.7788 / 0.8097 / 0.7862 | keep the current rule |
| M_et_90_R0 | Extra Trees depth None at span 87 on R0 | 182,907 | 3,648 | 0.8379 / 0.7423 / 0.7964 / 0.7625 | 0.7848 | M_et_90 | +0.0586 / -0.0365 / -0.0133 / -0.0236 | -0.0037 | 1/4 | [-0.0158, +0.0099] | 0.167 | 0.8379 / 0.7423 / 0.7964 / 0.7625 | keep the current rule |

### F9. Do the add-on inputs Prompt 11c kept still pass?

- **Question.** Prompt 11e's frame carries the caller link in its labels, and Prompt 11c's driver / app flags are joined on the example's own week (up to 6 days after the window end). Do the inputs still pass without those?
- **Why.** Two flaws in the inputs that Prompt 11c2 will use.
- **Method.** Prompt 11e's base frame with caller-free labels (data/examples_v6: identical rows, 38,410) and the flags joined on the last full week before the window end; add-on rule; same for 11e's top 25 extras without the AD domain.
- **Result.** Driver + app top-100 flags: caller labels, same week +0.0217 (4/4, kept; reproduces Prompt 11c's number); caller labels, safe week +0.0195 (4/4, not kept); caller-free labels, same week +0.0261, safe week +0.0221 (4/4, kept). 7C top 25 without the domain: caller labels +0.0254, caller-free +0.0250 (4/4, kept).
- **Source.** `runs/2026-10-24_11f/addon_recheck/addon_recheck.json`
- **Decision.** Both input sets stay for Prompt 11c2, with the flags joined on the last full week before the window end and caller-free labels.
- **Reason.** Both pass the +0.02 rule once the leaks are removed (the safe-week gain on caller-free labels is +0.0221).

**Add-on inputs rechecked (fold AUC gains over the 135 inputs, W36 / W37 / W38 / W39)**

| inputs | labels | week join | gains | mean | better | decision |
|---|---|---|---|---:|---:|---|
| 6a_all_top100 | caller labels | same week (as 11c) | +0.0140 / +0.0298 / +0.0271 / +0.0160 | +0.0217 | 4/4 | kept |
| 6a_all_top100 | caller labels | last full week before the window end | +0.0119 / +0.0231 / +0.0272 / +0.0158 | +0.0195 | 4/4 | not kept |
| 6a_all_top100 | caller-free labels | same week (as 11c) | +0.0311 / +0.0263 / +0.0246 / +0.0224 | +0.0261 | 4/4 | kept |
| 6a_all_top100 | caller-free labels | last full week before the window end | +0.0313 / +0.0174 / +0.0209 / +0.0189 | +0.0221 | 4/4 | kept |
| 7C_top25_no_domain | caller labels | selection per fold | +0.0357 / +0.0083 / +0.0316 / +0.0260 | +0.0254 | 4/4 | kept |
| 7C_top25_no_domain | caller-free labels | selection per fold | +0.0319 / +0.0211 / +0.0245 / +0.0225 | +0.0250 | 4/4 | kept |

**Time per step (Prompt 11f)**

| step | minutes |
|---|---:|
| 11f step 1 drop ledger | 1.2 |
| 11f step 4 population | 0.4 |
| 11f step 3 sources | 0.0 |
| 11f step 2 parameters | 10.7 |
| 11f step 5 build frames | 4.4 |
| 11f step 5 tests | 73.7 |
| 11f step 5 controls | 23.6 |
| 11f step 5 add-on recheck | 4.5 |
| 11f step 1 drop ledger rerun 2 | 0.3 |

## Earlier studies (Prompts 8-8e, 22-23 Oct)

Tuning studies 1-11 of each run are in [MODEL_SELECTION_REGISTER.md](MODEL_SELECTION_REGISTER.md) and [MENTOR_SETTINGS.md](MENTOR_SETTINGS.md); results in [../RESULTS_v5.md](../RESULTS_v5.md); decisions in [../DECISIONS.md](../DECISIONS.md). The checks run outside the tuning runner:

| study | question | result | decision | source |
|---|---|---|---|---|
| Pull artefacts (8b) | Does v5 hold on store PCs only? | locked test 0.579 vs v4 0.618 | build v5.1 on store PCs | `reports/v5/pull_artifacts.json` |
| Model age (8b) | Does AUC fall with weeks since training? | no decay on the folds | no retraining schedule change | `reports/v5/model_age/results.json` |
| Add-on pull rule (8d) | Do group gains survive with the sub-pull known? | personal +0.004, network_dhcp -0.007 | no group kept | `runs/2026-10-23_v5.1_addons/` |
| Short history (8d) | Does short history raise scores? | mean score falls, AUC holds | keep; < 7 days -> not enough data | `reports/v5.1/short_history.json` |
| v5.2 (8d) | New-batch PCs back + short-history copies? | pull check 0.73, folds 0.637 vs 0.652 | not kept | `reports/v5.1/v5.2.json` |
| Duplicate threshold (8d) | Best duplicate threshold without templates? | all F1 < 0.001 | keep 0.80 | `reports/v5.1/ticket_side/duplicate_threshold_no_templates.json` |
| Pull giveaway (8e) | Which inputs give the store sub-pull away? | cpu_queue / mem_pressure collection; rest real | missing as missing | `reports/v5.3/pull_check.json` |
| Inside one pull (8e) | Fold AUC where the pull cannot help | 0.547 / 0.672 | indicative | `reports/v5.3/within_pull_folds.json` |
| Window with Extra Trees (8e) | Does ET change the window? | ET 30 / 3 + fix 0.6566 | v5.3 | `reports/v5.3/windows.json` |
| Unused columns (8e) | country / role / domain as a group? | +0.013 | not kept | `reports/v5.3/addon_unused_columns.json` |

