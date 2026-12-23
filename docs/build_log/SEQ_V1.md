# SEQ_V1: event-sequence models on the Windows event logs (30 Oct 2026)

Company data only. Counts, hours and shares; no PC name, serial, user name, ticket number or ticket text. Frame frame_v3b, train W22-W31, validation W32-W36; test (W37-W41) and live (W42-W43) weeks were never read; no freeze, no score-locked, no new data pull. Contest `seq_v1` (`configs/contests/seq_v1.yaml`), code `src/ew/seq_v1/`, plug-ins `gru_seq` and `tcn_seq` (`src/ew/algos/classifier/seq_nets.py`, `configs/algorithms.yaml`), experiments `configs/experiments/seq_v1_*.yaml`, registry rows `seq_v1_*` in `results/runs/index.csv`, tables `reports/seq_v1/`.

Setup as in the earlier steps: weekly Saturday scoring, one fleet list, 7-day window, isotonic calibration on the out-of-fold training scores of W28-W31; direct = XGBoost A4 (step-16 setting); mixed = mixed_v2 F3 Saturday list without triggers. Hours = resolved minus opened, summed, no cap (a ticket without a resolved time counts with no hours). Intervals: 1,000 resamples of PCs (paired for every difference).

## 1. Summary

- **Sequences do not beat the summaries and do not improve the direct model.** The two networks alone (S1) end at mean ROC-AUC 0.811 (GRU) and 0.827 (TCN) against 0.831 for XGBoost on 269 summaries of the same channels (S0). Naming in the top 3: S1 GRU -39 tickets against S0 (-61 to -17), S1 TCN -14 (-37 to +7). Adding the 8 sequence scores to A4 (S2) changes nothing that survives the interval: top-3 tickets -11 (-28 to +4) with the GRU, +6 (-10 to +23) with the TCN, mean ROC-AUC 0.868 / 0.871 against 0.868 for A4.
- **Where they help (and it is small):** Crash is the one issue where the GRU alone beats the summaries in naming (+19 top-3 tickets, +9 to +29; +4,205 hours) and the S2 TCN adds +0.008 ROC-AUC (+0.000 to +0.016) over A4 on Crash and +0.011 on Freezing (+0.002 to +0.020). Driver reinstall: the S1 TCN has +0.018 ROC-AUC over S0 (+0.003 to +0.035) and both S2 models add hours in the top 3 (+805 and +480). Boot did not show a gain (S1 GRU +0.029 ROC-AUC, interval -0.011 to +0.072). With 32 ROC-AUC cells per contrast and a handful of intervals excluding 0, a few of these are what chance alone gives; treat them as leads, not findings.
- **Early warning (fleet list, 1% / 5%):** S2 GRU catches 264 tickets at 1% against 240 for A4 (+24, +6 to +42, the only early-warning interval above 0), and 425 against 423 at 5%. S2 TCN: -4 and -14, intervals include 0. The sequence models alone catch 163-167 tickets at 1% and 269-277 at 5% (S0: 159 and 318; S1 minus S0 at 5%: -41 and -49, intervals below 0).
- **Step 0 (the two hardware models):** their tickets do not look automatic. See section 3.

## 2. What was built

### Channels (71 = 66 count channels + 5 'day present' channels; list in full in the tables below)

For each frame row (PC, Saturday S) a matrix of the 43 days ending S-1 (17 Apr - 4 Sep 2026 over all rows):

| group | channels |
|---|---|
| Windows system events: counts by level (critical, error, warning, information, total, 3 aggregates) and by the kept event numbers (evid_*) | 34 |
| Orion event categories (ev_*: crash, disk capacity, logon time, network outage, slow network response, ...) | 14 |
| Application crashes (crash table and per-day application crash sum / max) | 6 |
| Driver errors (de_code_24, 28, 43, other, ...) | 10 |
| Driver and application change counts | 2 |
| 'day present' 0/1 channels, one per table (system events, Orion events, crash table, driver errors, change counts) | 5 |

log(1 + count); missing days = 0 plus the 'day present' channel; each count channel scaled with the mean and standard deviation of the training weeks only (`results/seq_v1/tensors/scaler.json`); built in chunks of 10,000 rows (137,574 rows = 71,631 train + 65,943 validation, 84 s, 0.8 GB as float16). Median 5.4% of the channel-days are non-zero; 94.7% of the days are present for the four daily tables.

### Models (PyTorch 2.7.1, CPU), one network with 8 outputs

| | GRU | TCN |
|---|---|---|
| structure | 1 GRU layer, hidden 64, last hidden state, dropout 0.2, linear to 8 | 3 Conv1d layers (kernel 3, dilation 1 / 2 / 4, 32 channels, ReLU), global max pool over days, linear to 8 |
| trainable parameters | 26,824 | 13,320 |
| loss | binary cross-entropy per output, multiplied by the frame weight (weights divided by their mean; train weights run from 1 to about 75), mean over the 8 outputs | same |
| optimiser | Adam, lr 0.001, batch 256, at most 30 epochs | same |
| early stopping | weighted mean ROC-AUC on W30-W31 (fits on W22-W29), patience 5: best epochs 28, 28, 27 | best epochs 27, 30, 30 |
| epochs of every later fit | 28 (median of the 3 best epochs) | 30 |
| seeds | 3 (0, 1, 2), scores averaged | 3 |
| time | 520 s (6 parallel single-thread processes) | 2,046 s |

Validation scores come from the full fit on W22-W31 (stage B); out-of-fold training scores from the frame's five folds of two weeks each (stage C), with the same number of epochs. Both models are registered as Classifier plug-ins (multi-output: `fit(X, Y, weights)` takes Y [rows, 8]; recorded in ALGORITHMS).

**Disclosure.** The loss is the one specified: the frame weights restore the fleet rate, so positive rows carry only about 0.1% of the weight and the networks learn the common issues (Slow, Disk, Driver) first. The GRU puts almost no rare-issue row (Boot, Wi-Fi, Battery) into its top 3 (6, 1 and 0 of 77, 57 and 21 tickets), the TCN somewhat more (31, 8, 0). A class-balanced loss would probably help the rare issues; it was not run (it would be a deviation from the brief and would need its own round).

### Arms

| arm | what | inputs | time |
|---|---|---|---|
| S1 GRU / S1 TCN | the sequence network alone, calibrated | 43 x 71 | 6 s + 0 s on top of the training |
| S0 | XGBoost (step-16 setting) on summaries of the same channels: per count channel the mean, maximum, mean of the last 7 days and days with a count over zero (log scale), and the share of present days of each table | 269 | 77 s |
| S2 GRU / S2 TCN | A4 (924 inputs) + the 8 sequence scores (out-of-fold on training rows, full-fit on validation rows) | 932 | 292 s each |
| references | direct A4 and mixed_v2 F3 Saturday list, calibrated as in step 19 | | |

All arms calibrated by isotonic regression on the out-of-fold training scores of W28-W31. Scores of every arm are in `results/runs/<run_id>/scores_validation.parquet` (raw and calibrated validation scores) and `scores_oof.parquet`.

### How early warning is measured here

The fleet list of the frame world (the frame weights restore the fleet of about 289,000 scorable PCs a Saturday): each Saturday the 1% or 5% of the PCs with the highest calibrated score for any issue they do not have open are flagged with that issue; a ticket is caught when it is opened in the 7 days after the Saturday with that issue among its issues; days of warning = opened minus the Saturday. This is the same measure as the direct_v1 and mixed reports. The whole-fleet alert simulation of steps 17-19 was not repeated for the sequence arms because that needs sequence tensors for the whole fleet (about 1.4 million rows, 8 GB) and was outside the 2-3 hours.

Average precision is tiny for every method (about 0.01 for the best) because the frame weights give the positives the fleet rate (0.1%); it is shown for completeness and the differences are all within noise.

## 3. Step 0: are the tickets of the two hardware models automatic?

Reported only; no label was changed. The two models are Dell Pro Tower Plus QBT1250 and OptiPlex Tower Plus 7010 (772 of the 4,929 tickets of the 8 issues on scorable PC-weeks of W22-W36: 15.7%; train 532, validation 240; 43.0 tickets per 1,000 PC-weeks against 0.97 for all other models, 44 times).

**They do not look scripted.** Evidence from the ticket fields (counts and shares in the tables below):

- Who opened them: 157 distinct openers, the most frequent one opens 17% of the tickets; none of the opener or creator accounts looks like a system account by name (0%); in 27% the opener is the caller. For all other models 42% of the tickets are opened or created by accounts with a system-like name pattern (integration, service) and the close code 'Integration' is 12%: the automatic source is among the other models, not the two.
- Channel: e-mail 53%, self-service 29%, walk-in 17% (phone is not among the three most frequent; for the other models it is 27%); the assignment groups are two desks, the Techbar (65%) and the Contact Center (34%).
- Resolution: close code 'Solved' 98%; resolution classes spread (software fix / reinstall 22%, user guidance / no fault 22%, network fix 20%); 77% resolved within 1 hour (other models 38%), but only 16% within 15 minutes (other models 23%); median 0.49 h, mean 1.2 h per ticket (other models median 3.4 h, mean 85 h).
- Per issue they are Slow (512 of 2,274 tickets, 23%), Driver reinstall (269 of 1,117, 24%), Boot (25, 8%), Freezing (11), Crash (7); none for Disk, Wi-Fi or Battery. In validation: Slow 145 of 637, Driver reinstall 96 of 234 (41%), Boot 10 of 94.
- Other near-automatic sources: no PC-week has 5 or more tickets of one issue. No contact type, channel, category or close code has a value where half or more of the tickets close within 15 minutes. One field does: the assignment group: 7 of 23 groups with 30+ tickets (Tech Spots and similar desks, 853 tickets, 20.5% of the other tickets) close half or more within 15 minutes; the largest has 315 tickets (58% within 15 minutes). They are human walk-up desks, not machines.

So the pattern is two desks that handle these two models quickly and often, not automated tickets (why the rate is 44 times higher is not in the ticket fields; one possibility is that these desktops are served at the desks, which the data cannot confirm). The ticket rate is real work, but it is concentrated: the fleet list spends alerts on these PCs.

**Counterfactual (one refit of A4, same settings, training PCs of the two models left out; measures on the validation tickets of the other PCs, beside the original A4 on the same PCs and tickets):**

| | scorable tickets | top-3 | top-1 | caught at 1% (hours) | caught at 5% (hours) |
|---|---|---|---|---|---|
| A4 original, all PCs | 1,359 | 1,158 | 786 | 240 (4,240) | 423 (13,318) |
| A4 original, same PCs / tickets | 1,119 | 927 | 629 | 150 (7,439) | 288 (14,945) |
| A4 refitted without the two models | 1,119 | 911 | 629 | 156 (8,327) | 285 (13,749) |
| refit minus original (paired) | | -16 (-33 to +1) | +0 (-21 to +24) | | |

Leaving them out does not improve the model on the other PCs (top-3 -16, interval -33 to +1; median days of warning 4.4 against 4.3). What changes is the list: with all PCs the 1% list catches 240 tickets, 90 of them (38%) on the two models, which together carry about 0.5 h per ticket; without those PCs the same list catches 150-156 tickets but 7,400-8,300 hours instead of 4,240.

**Recommendation: keep them in the labels and the training set.** The tickets are human-raised and quickly resolved, and excluding them gives no gain in naming. Treat them in the alert policy instead: for example report them as a separate group in the fleet-risk report (already in tiers_v1) and consider capping the alerts they receive if hours are the goal. The decision is yours.


## 4. What the networks react to (integrated gradients, validation rows with a ticket of the issue)

Method: integrated gradients (16 steps, baseline = the training mean of every channel) of each issue's output, averaged over the validation rows that had a ticket of the issue in the following week and the issue in the network's top 3, up to 300 rows per issue and over the three seeds. When fewer than 30 such rows exist (GRU: Crash 1, Boot 0, Battery 0) all rows with a ticket of the issue are used (marked in the tables). Attribution is summed over five periods before the Saturday and, per period, over channels; the full tables follow below.

- **Where in time.** Per day, the last three days carry the most (GRU: 5.8-9.5% of the absolute attribution per day), the days 4-28 before the least (1.1-3.3% per day), and the oldest period (days 29-43) comes back up (1.8-2.8% per day). The networks read both the last days and the level of the whole six weeks; the oldest period holds 27-42% of the total.
- **The attribution is spread thin.** The strongest (period, channel) pair holds 7.0% of an issue's attribution at most (GRU Disk) and typically 3-5%; no single channel decides.
- **Examples (GRU), one per issue, in plain words** (levels are standard deviations of the log-count, training weeks; 'caught' = the rows used):
  - Slow: a high level of Windows event 219 in the oldest period (days 29-43 before: +0.37 for the rows used, -0.01 for all rows) raises the score; it is a six-week level, not a recent jump.
  - Freezing: a driver or application change in the last three days raises the score, but the rows used have fewer app changes than average (+0.24 against +0.40): the network's reaction is weak and not tied to a visible pattern.
  - Crash: event 219 over the oldest weeks (+0.45 against -0.01) and application changes in the last three days (+0.70 against +0.40).
  - Boot: event 219 and event 1010 in the oldest period (+0.27 and +0.54 against -0.01 for all rows): a long history of the same driver-load and system events, not a recent change.
  - Disk space: the disk-capacity event in the last three days (+1.93 against +0.04) and again in days 4-7 (+1.93): the network reacts to the disk-capacity event firing in the last week, together with a high logon-time count over the whole six weeks.
  - Driver reinstall: a raised logon-time count and event 219 in the oldest period, and slow-network-response events (+0.68 against +0.01).
  - Wi-Fi: driver errors with an 'other' code in the last three days (+1.47 against 0.00) and network-outage events (+0.85 against +0.08).
  - Battery: network-outage events in days 29-43 (+0.80 against +0.03) and event 219 in days 15-28 (24 rows only; weak).
- **TCN.** Its attributions are mostly negative (a high level lowers the score, through the ReLU and max pooling) and spread over the oldest periods; they are less readable and are listed in the tables only.
- Caveat: integrated gradients describe what the network uses, not a cause; where the model's score barely beats a summary (most issues) the patterns are as likely to be the long-run level of a PC as an event before the ticket.

## 5. Files, time and disk

- Reports: `reports/seq_v1/` (tables.md, naming.csv, paired.csv, early_warning.csv, early_warning_paired.csv, roc_ap.csv, roc_ap_paired.csv, patterns_*.csv, step0_*.csv). Registry rows: `seq_v1_S1_GRU`, `seq_v1_S1_TCN`, `seq_v1_S0`, `seq_v1_S2_GRU`, `seq_v1_S2_TCN`, `seq_v1_step0_refit` (run folders in `results/runs/` hold the config, per-issue scores, validation and out-of-fold scores, isotonic functions). Network weights and scores: `results/seq_v1/scores/`. ALGORITHMS record: `docs/build_log/ALGORITHMS.md` / `.csv` (gru_seq, tcn_seq, S0, S2, calibration).
- Time: sequences 84 s; GRU 520 s; TCN 2,046 s; S1 rows 6 s; S0 77 s; S2 2 x 292 s; step-0 refit 298 s; report tables 90 s; attribution 17 s. About 1 h 20 min in all, including writing the code.
- Cleanup: the sequence tensors (X, P and the scaled copy, 1.54 GB) were deleted at the end; free disk 30.0 GB. `rows.parquet` and `scaler.json` stay; rebuild with `python -m ew.seq_v1 build` (84 s).
- Registration: the original `configs/project.yaml`, `studies.yaml`, `input_sets.yaml`, `algorithms.yaml`, `predictor/contests.py`, `orchestrate/plan.py` and `steps.py`, `rounds/plan.py` and `direct/run.py` are archived in `_archive/registration_2026-10-30_before_seq_v1/`. No stored row of an earlier contest was changed.

# Tables (also in `reports/seq_v1/tables.md`; csv files beside it)

Counts, hours and shares only. Hours = resolved minus opened, summed, no cap; tickets without a resolved time count with no hours. Intervals: 1,000 resamples of PCs.

## Channels

71 channels in all (66 count channels on log(1+count) + 5 'day present' 0/1 channels)

| group | channels |
|---|---|
| Windows system events | 34 |
| Orion event categories | 14 |
| Application crashes | 6 |
| Driver errors | 10 |
| Driver and application changes | 2 |
| present | 5 |

| group | channel | plain meaning |
|---|---|---|
| Windows system events | system_events.all_critical | log entries: Critical |
| Windows system events | system_events.all_error | log entries: Error |
| Windows system events | system_events.all_warning | log entries: Warning |
| Windows system events | system_events.all_information | log entries: Information |
| Windows system events | system_events.all_other_level | log entries: other level |
| Windows system events | system_events.system_error | System log: Error |
| Windows system events | system_events.system_information | System log: Information |
| Windows system events | system_events.sys_rows | System log: all entries |
| Windows system events | system_events.evid_507 | event 507 |
| Windows system events | system_events.evid_1010 | event 1010 |
| Windows system events | system_events.evid_19 | event 19 |
| Windows system events | system_events.evid_17 | event 17 |
| Windows system events | system_events.evid_20 | event 20 |
| Windows system events | system_events.evid_219 | event 219 |
| Windows system events | system_events.evid_37 | event 37 |
| Windows system events | system_events.evid_500 | event 500 |
| Windows system events | system_events.evid_505 | event 505 |
| Windows system events | system_events.evid_502 | event 502 |
| Windows system events | system_events.evid_7026 | event 7026 |
| Windows system events | system_events.evid_20003 | event 20003 |
| Windows system events | system_events.evid_0 | event 0 |
| Windows system events | system_events.evid_41 | event 41 |
| Windows system events | system_events.evid_504 | event 504 |
| Windows system events | system_events.evid_503 | event 503 |
| Windows system events | system_events.evid_13 | event 13 |
| Windows system events | system_events.evid_506 | event 506 |
| Windows system events | system_events.evid_10111 | event 10111 |
| Windows system events | system_events.evid_501 | event 501 |
| Windows system events | system_events.evid_4101 | event 4101 |
| Windows system events | system_events.evid_510 | event 510 |
| Windows system events | system_events.evid_10110 | event 10110 |
| Windows system events | system_events.evid_86 | event 86 |
| Windows system events | system_events.evid_none | entries without a number |
| Windows system events | system_events.evid_no_results | entries with no result |
| Orion event categories | events.ev_process_network_latency | events: slow network response |
| Orion event categories | events.ev_app_crash | events: application crash |
| Orion event categories | events.ev_memory | events: memory |
| Orion event categories | events.ev_wifi_signal | events: Wi-Fi signal |
| Orion event categories | events.ev_network_outage | events: network outage |
| Orion event categories | events.ev_cpu | events: CPU |
| Orion event categories | events.ev_disk_capacity | events: disk capacity |
| Orion event categories | events.ev_disk_latency | events: disk latency |
| Orion event categories | events.ev_boot_time | events: boot time |
| Orion event categories | events.ev_logon_time | events: logon time |
| Orion event categories | events.ev_system_crash | events: system crash |
| Orion event categories | events.ev_no_results | events: no result |
| Orion event categories | events.ev_other_text | events: other |
| Orion event categories | events.ev_rows | events: all records |
| Application crashes | crash.cr_total | crashes, all programs |
| Application crashes | crash.cr_rows | crash-log records |
| Application crashes | crash.cr_processes | programs that crashed |
| Application crashes | crash.cr_max | crashes of the worst program |
| Application crashes | appperf.app_crashes_sum | crashes, all programs |
| Application crashes | appperf.app_crashes_max | crashes of the worst program |
| Driver errors | drverr.de_rows | driver records |
| Driver errors | drverr.de_error_rows | drivers with an error |
| Driver errors | drverr.de_drivers | drivers listed |
| Driver errors | drverr.de_code_10 | driver error 10 |
| Driver errors | drverr.de_code_14 | driver error 14 |
| Driver errors | drverr.de_code_22 | driver error 22 |
| Driver errors | drverr.de_code_24 | driver error 24 |
| Driver errors | drverr.de_code_28 | driver error 28 |
| Driver errors | drverr.de_code_43 | driver error 43 |
| Driver errors | drverr.de_code_other | driver error, other code |
| Driver and application changes | changes.app_changes | app_changes |
| Driver and application changes | changes.driver_changes | driver_changes |
| present | present: system events | present: system events |
| present | present: Orion events | present: Orion events |
| present | present: crash table | present: crash table |
| present | present: driver errors | present: driver errors |
| present | present: change counts | present: change counts |

## Step 0: the two hardware models

#### The two models against all other models (8-issue tickets of train + validation on scorable PC-weeks)

| measure | the two models | all other models |
|---|---|---|
| tickets | 772 | 4157 |
| share_of_all_tickets | 0.1566240616757963 | 0.8433759383242037 |
| pc_weeks | 17945.0 | 4301231.0 |
| tickets_per_1000_pc_weeks | 43.02033992755643 | 0.9664675066277538 |
| distinct_pcs_with_a_ticket | 497 | 3651 |
| tickets_per_ticketing_pc | 1.5533199195171026 | 1.1385921665297178 |
| opened_by_equals_caller | 0.2707253886010363 | 0.1554005292278085 |
| opened_or_created_by_a_system-like_account | 0.0 | 0.4159249458744287 |
| distinct_openers | 157 | 635 |
| share_of_the_most_frequent_opener | 0.1728395061728395 | 0.3057020849032906 |
| contact_type | Email 53%; Self-service 29%; Walk-in 17% | Self-service 59%; Phone 27%; Walk-in 12% |
| opened_from |  100% |  96%; identifier-like values 4% |
| category | Hardware 58%; Application 41%; End user equipment 0% | Hardware 48%; Application 38%; Access 5% |
| subcategory | Performance 63%; Error 31%; Error/Failure 2% | Performance 36%; Error 11%; Error/Failure 8% |
| close_code | Solved 98%; Not Solved 1%; Closed/Resolved by Caller 0% | Solved 66%; Solved Remotely 13%; Integration 12% |
| resolution_class | Software fix / reinstall 22%; User guidance / no fault 22%; Network fix 20% | Unresolved / other 48%; User guidance / no fault 10%; Restart / power cycle 9% |
| assignment_group | APEX IDC Techbar - CES 65%; APEX Enterprise Contact Center - IDC Cactus 34%; APEX - Software Delivery Services 0% | APEX Global Tech Support - L1 21%; MX - TI - ADE 10%; APEX US Tech Spots - Virtual Techbar 8% |
| share_with_a_resolved_time | 0.9987046632124352 | 0.982439259081068 |
| resolved_within_1_hour | 0.7704280155642024 | 0.376101860920666 |
| resolved_within_15_minutes | 0.1582360570687419 | 0.2260039177277179 |
| median_hours | 0.4897222222222222 | 3.4420833333333336 |
| mean_hours_per_ticket | 1.2096452216465172 | 85.44558803089835 |
| total_hours | 933.8461111111112 | 355197.3094444444 |

#### Their tickets per issue and block

| block | issue | tickets_of_the_two_models | tickets_all | share | hours_of_the_two_models |
|---|---|---|---|---|---|
| train | TOTAL | 532 | 3570 | 0.149 | 811.204 |
| train | Slow / unresponsive | 367 | 1637 | 0.224 | 334.407 |
| train | Freezing / hanging | 8 | 268 | 0.03 | 12.025 |
| train | Crash / blue screen / restart | 5 | 279 | 0.018 | 380.952 |
| train | Boot / power | 15 | 227 | 0.066 | 10.164 |
| train | Disk space / storage | 0 | 392 | 0.0 | 0.0 |
| train | Driver reinstall | 173 | 883 | 0.196 | 93.127 |
| train | Wi-Fi | 0 | 589 | 0.0 | 0.0 |
| train | Battery / charger | 0 | 56 | 0.0 | 0.0 |
| validation | TOTAL | 240 | 1359 | 0.177 | 122.642 |
| validation | Slow / unresponsive | 145 | 637 | 0.228 | 84.194 |
| validation | Freezing / hanging | 3 | 154 | 0.019 | 4.131 |
| validation | Crash / blue screen / restart | 2 | 106 | 0.019 | 0.804 |
| validation | Boot / power | 10 | 94 | 0.106 | 4.504 |
| validation | Disk space / storage | 0 | 173 | 0.0 | 0.0 |
| validation | Driver reinstall | 96 | 234 | 0.41 | 37.809 |
| validation | Wi-Fi | 0 | 70 | 0.0 | 0.0 |
| validation | Battery / charger | 0 | 24 | 0.0 | 0.0 |
| both | TOTAL | 772 | 4929 | 0.157 | 933.846 |
| both | Slow / unresponsive | 512 | 2274 | 0.225 | 418.601 |
| both | Freezing / hanging | 11 | 422 | 0.026 | 16.156 |
| both | Crash / blue screen / restart | 7 | 385 | 0.018 | 381.756 |
| both | Boot / power | 25 | 321 | 0.078 | 14.668 |
| both | Disk space / storage | 0 | 565 | 0.0 | 0.0 |
| both | Driver reinstall | 269 | 1117 | 0.241 | 130.936 |
| both | Wi-Fi | 0 | 659 | 0.0 | 0.0 |
| both | Battery / charger | 0 | 80 | 0.0 | 0.0 |

#### PC-weeks with 5 or more tickets of one issue

| issue | pc_weeks_with_5_or_more_tickets_of_the_issue | pcs | tickets | of_those_tickets_on_the_two_models |
|---|---|---|---|---|
| Slow / unresponsive | 0 | 0 | 0 | 0 |
| Freezing / hanging | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | 0 | 0 | 0 |
| Boot / power | 0 | 0 | 0 | 0 |
| Disk space / storage | 0 | 0 | 0 | 0 |
| Driver reinstall | 0 | 0 | 0 | 0 |
| Wi-Fi | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | 0 | 0 | 0 |

#### Fields where some values close mostly within 15 minutes (other tickets)

| field | values_with_30_or_more_tickets | values_where_half_or_more_close_within_15_minutes | tickets_in_those_values | share_of_the_other_tickets | largest_such_value_tickets | largest_such_value_share_closed_within_15_minutes |
|---|---|---|---|---|---|---|
| assignment_group | 23 | 7 | 853 | 0.205 | 315 | 0.578 |
| contact_type | 4 | 0 | 0 | 0.0 | 0 |  |
| u_opened_from | 1 | 0 | 0 | 0.0 | 0 |  |
| category | 6 | 0 | 0 | 0.0 | 0 |  |
| close_code | 6 | 0 | 0 | 0.0 | 0 |  |
| resolution | 11 | 0 | 0 | 0.0 | 0 |  |

#### Counterfactual: direct A4 refitted once without the two models

| method | scorable tickets | scorable hours | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|---|---|
| A4 (original), all PCs | 1,359 (1,280 to 1,443) | 108,181 (94,785 to 122,859) | 1,158 (1,084 to 1,235) | 88,965 (75,886 to 102,483) | 786 (725 to 850) | 49,653 (39,867 to 60,811) |
| A4 (original) on the same PCs and tickets | 1,119 (1,052 to 1,195) | 108,059 (93,386 to 124,039) | 927 (868 to 997) | 88,849 (75,067 to 103,266) | 629 (580 to 687) | 49,564 (39,296 to 60,913) |
| A4 refitted without the two models | 1,119 (1,052 to 1,195) | 108,059 (93,386 to 124,039) | 911 (852 to 980) | 87,382 (74,073 to 101,407) | 629 (580 to 685) | 51,265 (41,001 to 62,072) |

(per issue)

| method | issue | top3 tickets | top1 tickets |
|---|---|---|---|
| A4 (original), all PCs | Slow | 632 (581 to 687) | 520 (473 to 572) |
| A4 (original), all PCs | Freezing | 75 (59 to 93) | 38 (27 to 51) |
| A4 (original), all PCs | Crash | 50 (36 to 63) | 3 (0 to 7) |
| A4 (original), all PCs | Boot | 37 (26 to 50) | 1 (0 to 3) |
| A4 (original), all PCs | Disk | 139 (113 to 165) | 126 (102 to 150) |
| A4 (original), all PCs | Driver | 202 (171 to 234) | 98 (76 to 121) |
| A4 (original), all PCs | Wi-Fi | 11 (5 to 18) | 0 (0 to 0) |
| A4 (original), all PCs | Battery | 12 (6 to 19) | 0 (0 to 0) |
| A4 (original) on the same PCs and tickets | Slow | 487 (444 to 535) | 404 (365 to 450) |
| A4 (original) on the same PCs and tickets | Freezing | 75 (59 to 92) | 38 (27 to 50) |
| A4 (original) on the same PCs and tickets | Crash | 50 (37 to 64) | 3 (0 to 7) |
| A4 (original) on the same PCs and tickets | Boot | 34 (23 to 47) | 1 (0 to 4) |
| A4 (original) on the same PCs and tickets | Disk | 139 (115 to 165) | 126 (102 to 152) |
| A4 (original) on the same PCs and tickets | Driver | 119 (99 to 142) | 57 (42 to 73) |
| A4 (original) on the same PCs and tickets | Wi-Fi | 11 (5 to 18) | 0 (0 to 0) |
| A4 (original) on the same PCs and tickets | Battery | 12 (6 to 19) | 0 (0 to 0) |
| A4 refitted without the two models | Slow | 488 (444 to 535) | 427 (387 to 471) |
| A4 refitted without the two models | Freezing | 74 (58 to 91) | 36 (25 to 48) |
| A4 refitted without the two models | Crash | 51 (37 to 65) | 6 (2 to 11) |
| A4 refitted without the two models | Boot | 40 (28 to 53) | 7 (3 to 13) |
| A4 refitted without the two models | Disk | 135 (111 to 161) | 122 (98 to 148) |
| A4 refitted without the two models | Driver | 101 (81 to 121) | 31 (20 to 43) |
| A4 refitted without the two models | Wi-Fi | 8 (3 to 14) | 0 (0 to 0) |
| A4 refitted without the two models | Battery | 14 (7 to 22) | 0 (0 to 0) |


| method | flag % | tickets caught | of scorable | hours caught | median days of warning |
|---|---|---|---|---|---|
| A4 (original), all PCs | 1.0 | 240 (203 to 280) | 1359.0 | 4,240 (2,707 to 6,128) | 3.8 |
| A4 (original), all PCs | 5.0 | 423 (377 to 473) | 1359.0 | 13,318 (9,306 to 17,947) | 3.93 |
| A4 (original) on the same PCs and tickets | 1.0 | 150 (127 to 176) | 1119.0 | 7,439 (4,908 to 10,625) | 4.28 |
| A4 (original) on the same PCs and tickets | 5.0 | 288 (253 to 326) | 1119.0 | 14,945 (10,892 to 20,140) | 4.35 |
| A4 refitted without the two models | 1.0 | 156 (130 to 183) | 1119.0 | 8,327 (5,140 to 11,958) | 4.37 |
| A4 refitted without the two models | 5.0 | 285 (251 to 324) | 1119.0 | 13,749 (9,893 to 18,111) | 4.52 |


| measure | refit minus original (same PCs) |
|---|---|
| top3 tickets | -16.0 (-33.0 to +1.0) |
| top3 hours | -1,467.1 (-7,310.6 to +3,660.6) |
| top1 tickets | +0.0 (-21.0 to +24.0) |
| top1 hours | +1,701.0 (-3,528.2 to +6,812.3) |

## Naming

#### Tickets named in the top 3: tickets (95% interval from 1,000 resamples of PCs)

| issue | scorable | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,098 (1,024 to 1,174) | 1,123 (1,052 to 1,198) | 1,137 (1,065 to 1,215) | 1,147 (1,072 to 1,227) | 1,164 (1,087 to 1,242) | 1,158 (1,084 to 1,235) | 1,141 (1,068 to 1,219) |
| Slow | 637 | 633 (582 to 688) | 632 (582 to 687) | 632 (582 to 687) | 630 (579 to 685) | 632 (582 to 686) | 632 (581 to 687) | 631 (580 to 685) |
| Freezing | 101 | 70 (55 to 87) | 77 (61 to 94) | 73 (57 to 90) | 70 (55 to 87) | 77 (61 to 95) | 75 (59 to 93) | 79 (63 to 97) |
| Crash | 75 | 61 (46 to 76) | 33 (21 to 45) | 42 (29 to 55) | 51 (37 to 64) | 50 (36 to 64) | 50 (36 to 63) | 47 (33 to 60) |
| Boot | 77 | 6 (2 to 12) | 31 (21 to 42) | 37 (26 to 50) | 34 (23 to 46) | 38 (27 to 51) | 37 (26 to 50) | 44 (32 to 58) |
| Disk | 166 | 118 (94 to 141) | 135 (110 to 160) | 131 (106 to 155) | 135 (110 to 159) | 139 (113 to 165) | 139 (113 to 165) | 127 (103 to 152) |
| Driver | 225 | 209 (178 to 242) | 207 (176 to 238) | 207 (176 to 240) | 208 (177 to 241) | 205 (174 to 237) | 202 (171 to 234) | 198 (167 to 230) |
| Wi-Fi | 57 | 1 (0 to 3) | 8 (3 to 15) | 12 (5 to 20) | 8 (3 to 14) | 11 (4 to 19) | 11 (5 to 18) | 12 (6 to 19) |
| Battery | 21 | 0 (0 to 0) | 0 (0 to 0) | 3 (0 to 7) | 11 (5 to 18) | 12 (6 to 19) | 12 (6 to 19) | 3 (0 to 7) |

#### Tickets named in the top 3: hours (95% interval from 1,000 resamples of PCs)

| issue | scorable | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 86,395 (74,176 to 100,852) | 80,869 (68,956 to 94,118) | 86,379 (73,710 to 99,736) | 85,717 (72,848 to 99,006) | 87,738 (75,315 to 101,652) | 88,965 (75,886 to 102,483) | 86,439 (73,629 to 100,125) |
| Slow | 35,618 | 35,416 (28,444 to 43,813) | 35,415 (28,444 to 43,813) | 35,416 (28,444 to 43,813) | 35,398 (28,426 to 43,794) | 35,416 (28,444 to 43,813) | 35,398 (28,426 to 43,794) | 35,339 (28,355 to 43,797) |
| Freezing | 28,971 | 26,820 (17,895 to 36,153) | 27,110 (18,077 to 36,464) | 26,947 (17,952 to 36,180) | 24,812 (16,616 to 33,978) | 26,941 (18,164 to 36,116) | 26,261 (17,627 to 35,712) | 28,427 (19,368 to 37,751) |
| Crash | 16,066 | 13,329 (8,344 to 18,277) | 5,836 (2,939 to 9,321) | 9,124 (5,066 to 13,466) | 11,318 (6,667 to 15,943) | 10,917 (6,228 to 15,245) | 11,458 (6,688 to 16,103) | 7,413 (4,315 to 10,819) |
| Boot | 6,426 | 930 (189 to 2,023) | 1,255 (470 to 2,334) | 4,098 (1,258 to 7,784) | 2,451 (882 to 4,576) | 2,594 (721 to 5,051) | 4,376 (1,464 to 8,162) | 2,953 (1,240 to 5,348) |
| Disk | 9,854 | 6,462 (4,521 to 8,530) | 6,931 (4,905 to 9,030) | 6,281 (4,374 to 8,143) | 6,339 (4,532 to 8,146) | 6,588 (4,818 to 8,455) | 6,530 (4,741 to 8,397) | 6,755 (4,823 to 8,746) |
| Driver | 5,580 | 3,438 (1,461 to 5,956) | 3,442 (1,383 to 5,757) | 3,809 (1,679 to 6,312) | 4,698 (2,346 to 7,389) | 4,374 (2,026 to 6,985) | 3,894 (1,785 to 6,398) | 3,922 (1,834 to 6,471) |
| Wi-Fi | 4,859 | 1 (0 to 2) | 880 (27 to 2,107) | 704 (61 to 1,555) | 483 (21 to 1,175) | 689 (151 to 1,405) | 828 (160 to 1,685) | 1,628 (127 to 3,980) |
| Battery | 807 | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 1) | 218 (2 to 647) | 218 (2 to 647) | 220 (2 to 650) | 3 (0 to 8) |

#### Tickets named first: tickets (95% interval from 1,000 resamples of PCs)

| issue | scorable | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 690 (633 to 750) | 705 (645 to 768) | 755 (695 to 814) | 783 (724 to 848) | 761 (704 to 818) | 786 (725 to 850) | 765 (708 to 828) |
| Slow | 637 | 523 (478 to 571) | 492 (444 to 539) | 546 (498 to 596) | 522 (474 to 571) | 529 (483 to 577) | 520 (473 to 572) | 539 (492 to 588) |
| Freezing | 101 | 32 (22 to 45) | 30 (20 to 41) | 37 (26 to 49) | 34 (23 to 45) | 36 (25 to 48) | 38 (27 to 51) | 33 (22 to 45) |
| Crash | 75 | 0 (0 to 0) | 0 (0 to 0) | 2 (0 to 5) | 6 (2 to 11) | 2 (0 to 5) | 3 (0 to 7) | 0 (0 to 0) |
| Boot | 77 | 0 (0 to 0) | 0 (0 to 0) | 4 (1 to 9) | 3 (0 to 7) | 0 (0 to 0) | 1 (0 to 3) | 2 (0 to 5) |
| Disk | 166 | 90 (69 to 111) | 108 (84 to 130) | 112 (89 to 134) | 125 (101 to 148) | 122 (97 to 146) | 126 (102 to 150) | 106 (83 to 128) |
| Driver | 225 | 45 (31 to 60) | 74 (56 to 94) | 53 (38 to 71) | 90 (71 to 113) | 72 (54 to 90) | 98 (76 to 121) | 84 (65 to 106) |
| Wi-Fi | 57 | 0 (0 to 0) | 1 (0 to 3) | 1 (0 to 3) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 1 (0 to 3) |
| Battery | 21 | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 3 (0 to 7) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) |

#### Tickets named first: hours (95% interval from 1,000 resamples of PCs)

| issue | scorable | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 40,017 (32,442 to 48,823) | 44,699 (36,073 to 54,891) | 46,280 (37,572 to 56,898) | 47,522 (38,407 to 58,018) | 46,787 (38,177 to 56,954) | 49,653 (39,867 to 60,811) | 43,949 (36,124 to 53,476) |
| Slow | 35,618 | 27,697 (21,796 to 34,735) | 28,682 (22,733 to 36,126) | 28,170 (21,794 to 35,514) | 26,892 (21,052 to 34,448) | 28,482 (22,504 to 35,806) | 27,938 (21,720 to 35,380) | 29,122 (22,982 to 36,713) |
| Freezing | 28,971 | 6,613 (2,639 to 11,379) | 9,266 (4,135 to 14,992) | 11,720 (5,915 to 18,489) | 10,646 (5,152 to 17,151) | 10,284 (4,960 to 16,531) | 12,446 (6,222 to 19,724) | 7,882 (3,535 to 13,266) |
| Crash | 16,066 | 0 (0 to 0) | 0 (0 to 0) | 1 (0 to 2) | 4,039 (1,043 to 7,462) | 1,713 (0 to 4,473) | 2,323 (0 to 5,312) | 0 (0 to 0) |
| Boot | 6,426 | 0 (0 to 0) | 0 (0 to 0) | 210 (0 to 629) | 1 (0 to 2) | 0 (0 to 0) | 53 (0 to 160) | 313 (0 to 907) |
| Disk | 9,854 | 4,738 (3,231 to 6,388) | 5,090 (3,584 to 6,799) | 4,855 (3,380 to 6,569) | 4,968 (3,546 to 6,482) | 4,763 (3,418 to 6,268) | 4,999 (3,590 to 6,507) | 4,346 (3,002 to 5,810) |
| Driver | 5,580 | 969 (17 to 2,679) | 1,636 (344 to 3,468) | 1,299 (101 to 3,095) | 975 (234 to 1,963) | 1,545 (321 to 3,357) | 1,894 (498 to 3,708) | 2,235 (749 to 4,217) |
| Wi-Fi | 4,859 | 0 (0 to 0) | 24 (0 to 73) | 24 (0 to 73) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 51 (0 to 154) |
| Battery | 807 | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 1 (0 to 3) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) |

## Paired naming differences

#### S1 GRU minus S0 summaries (paired 95% interval; * = interval excludes 0)

| issue | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|
| TOTAL | -39 (-61 to -17) * | +16 (-4,865 to +4,130) | -65 (-97 to -34) * | -6,263 (-13,233 to +77) |
| Slow | +1 (+0 to +3) | +0 (+0 to +0) | -23 (-45 to -1) * | -474 (-4,034 to +2,599) |
| Freezing | -3 (-8 to +2) | -127 (-1,091 to +764) | -5 (-11 to +1) | -5,107 (-10,537 to +9) |
| Crash | +19 (+9 to +29) * | +4,205 (+1,684 to +6,941) * | -2 (-5 to +0) | -1 (-2 to +0) |
| Boot | -31 (-43 to -20) * | -3,167 (-6,922 to -563) * | -4 (-9 to -1) * | -210 (-629 to -0) * |
| Disk | -13 (-22 to -5) * | +181 (-959 to +1,461) | -22 (-34 to -10) * | -117 (-1,412 to +1,260) |
| Driver | +2 (-6 to +10) | -371 (-1,109 to +3) | -8 (-24 to +7) | -330 (-1,201 to +388) |
| Wi-Fi | -11 (-19 to -4) * | -703 (-1,554 to -59) * | -1 (-3 to +0) | -24 (-73 to +0) |
| Battery | -3 (-7 to +0) | -0 (-1 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

#### S1 TCN minus S0 summaries (paired 95% interval; * = interval excludes 0)

| issue | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|
| TOTAL | -14 (-37 to +7) | -5,509 (-10,976 to -263) * | -50 (-80 to -21) * | -1,581 (-6,318 to +2,938) |
| Slow | +0 (-3 to +3) | -0 (-1 to +0) | -54 (-77 to -32) * | +511 (-2,548 to +3,422) |
| Freezing | +4 (-1 to +9) | +163 (-653 to +1,154) | -7 (-14 to -1) * | -2,454 (-6,249 to +358) |
| Crash | -9 (-20 to +2) | -3,288 (-6,628 to +157) | -2 (-5 to +0) | -1 (-2 to +0) |
| Boot | -6 (-19 to +5) | -2,842 (-6,416 to -299) * | -4 (-9 to -1) * | -210 (-629 to -0) * |
| Disk | +4 (-3 to +11) | +649 (-260 to +1,750) | -4 (-14 to +6) | +235 (-1,117 to +1,556) |
| Driver | +0 (-9 to +9) | -367 (-2,120 to +1,314) | +21 (+4 to +39) * | +337 (-16 to +916) |
| Wi-Fi | -4 (-11 to +2) | +176 (-1,037 to +1,497) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -3 (-7 to +0) | -0 (-1 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

#### S2 A4 + GRU minus direct A4 (paired 95% interval; * = interval excludes 0)

| issue | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|
| TOTAL | -11 (-28 to +4) | -3,248 (-7,577 to +259) | -3 (-28 to +24) | -2,131 (-7,235 to +2,498) |
| Slow | -2 (-5 to +0) | -0 (-1 to +0) | +2 (-15 to +20) | -1,046 (-3,523 to +1,234) |
| Freezing | -5 (-10 to +0) | -1,449 (-3,799 to +250) | -4 (-10 to +1) | -1,800 (-5,507 to +983) |
| Crash | +1 (-5 to +8) | -140 (-2,120 to +1,485) | +3 (+0 to +7) | +1,716 (+0 to +3,861) |
| Boot | -3 (-12 to +5) | -1,925 (-5,139 to -22) * | +2 (-2 to +6) | -52 (-160 to +2) |
| Disk | -4 (-8 to -1) * | -191 (-520 to -0) * | -1 (-6 to +4) | -30 (-786 to +669) |
| Driver | +6 (-2 to +14) | +805 (+14 to +2,051) * | -8 (-23 to +6) | -919 (-2,629 to +341) |
| Wi-Fi | -3 (-9 to +3) | -345 (-917 to +2) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -1 (-3 to +0) | -2 (-6 to +0) | +3 (+0 to +7) | +1 (+0 to +3) |

#### S2 A4 + TCN minus direct A4 (paired 95% interval; * = interval excludes 0)

| issue | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|
| TOTAL | +6 (-10 to +23) | -1,227 (-6,464 to +3,610) | -25 (-49 to +0) | -2,866 (-7,517 to +1,618) |
| Slow | +0 (-3 to +3) | +17 (-0 to +52) | +9 (-10 to +27) | +544 (-2,387 to +3,452) |
| Freezing | +2 (-3 to +7) | +680 (-2,097 to +3,822) | -2 (-6 to +2) | -2,162 (-5,638 to +178) |
| Crash | +0 (-7 to +7) | -541 (-3,093 to +1,521) | -1 (-3 to +0) | -610 (-1,831 to +0) |
| Boot | +1 (-9 to +10) | -1,782 (-5,429 to +901) | -1 (-3 to +0) | -53 (-160 to +0) |
| Disk | +0 (-3 to +3) | +59 (-0 to +176) | -4 (-9 to +0) | -236 (-820 to -4) * |
| Driver | +3 (-4 to +11) | +480 (+0 to +1,436) * | -26 (-39 to -14) * | -348 (-1,024 to -5) * |
| Wi-Fi | +0 (-6 to +6) | -139 (-814 to +366) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | +0 (-3 to +3) | -2 (-6 to +1) | +0 (+0 to +0) | +0 (+0 to +0) |

## Early warning

#### Early warning: the fleet list each Saturday at 1% and 5% (one issue per PC, 7-day window)

| flag % | method | PCs flagged (weighted) | tickets caught | of scorable | hours caught | lift (tickets) | median days of warning | mean days of warning |
|---|---|---|---|---|---|---|---|---|
| 1 | S1 GRU | 14,442 | 163 (133 to 193) | 1,359 | 1,463 (782 to 2,323) | 87.40 | 3.79 | 3.74 |
| 1 | S1 TCN | 14,442 | 167 (139 to 200) | 1,359 | 2,153 (1,321 to 3,183) | 89.54 | 3.79 | 3.77 |
| 1 | S0 summaries | 14,442 | 159 (131 to 191) | 1,359 | 2,331 (1,111 to 4,081) | 85.25 | 3.81 | 3.82 |
| 1 | S2 A4 + GRU | 14,442 | 264 (228 to 303) | 1,359 | 5,228 (3,267 to 7,572) | 141.55 | 3.79 | 3.85 |
| 1 | S2 A4 + TCN | 14,442 | 236 (202 to 272) | 1,359 | 4,802 (3,158 to 6,847) | 126.54 | 3.80 | 3.87 |
| 1 | direct A4 | 14,442 | 240 (203 to 280) | 1,359 | 4,240 (2,707 to 6,128) | 128.69 | 3.80 | 3.88 |
| 1 | mixed F3 | 14,442 | 223 (191 to 256) | 1,359 | 5,732 (3,742 to 8,124) | 119.57 | 3.79 | 3.84 |
| 5 | S1 GRU | 72,209 | 277 (240 to 315) | 1,359 | 6,735 (4,345 to 9,235) | 29.71 | 3.79 | 3.84 |
| 5 | S1 TCN | 72,209 | 269 (230 to 307) | 1,359 | 7,053 (4,768 to 9,805) | 28.85 | 3.81 | 3.93 |
| 5 | S0 summaries | 72,209 | 318 (278 to 358) | 1,359 | 9,694 (6,725 to 13,344) | 34.10 | 3.81 | 3.90 |
| 5 | S2 A4 + GRU | 72,209 | 425 (382 to 475) | 1,359 | 13,406 (9,375 to 18,005) | 45.58 | 3.86 | 4.07 |
| 5 | S2 A4 + TCN | 72,209 | 409 (366 to 455) | 1,359 | 14,261 (10,063 to 18,986) | 43.86 | 3.84 | 4.06 |
| 5 | direct A4 | 72,209 | 423 (377 to 473) | 1,359 | 13,318 (9,306 to 17,947) | 45.36 | 3.93 | 4.11 |
| 5 | mixed F3 | 72,209 | 387 (345 to 431) | 1,359 | 11,684 (8,071 to 15,394) | 41.50 | 3.93 | 4.08 |

#### Paired differences (95%; * = excludes 0)

| contrast | flag % | tickets | hours |
|---|---|---|---|
| S1 GRU minus S0 summaries | 1 | +4 (-18 to +24) | -868 (-2,588 to +269) |
| S1 GRU minus S0 summaries | 5 | -41 (-68 to -16) * | -2,960 (-5,758 to -640) * |
| S1 TCN minus S0 summaries | 1 | +8 (-17 to +32) | -178 (-1,888 to +1,138) |
| S1 TCN minus S0 summaries | 5 | -49 (-79 to -21) * | -2,642 (-5,636 to -98) * |
| S2 A4 + GRU minus direct A4 | 1 | +24 (+6 to +42) * | +988 (-111 to +2,597) |
| S2 A4 + GRU minus direct A4 | 5 | +2 (-23 to +25) | +87 (-1,998 to +1,936) |
| S2 A4 + TCN minus direct A4 | 1 | -4 (-23 to +15) | +562 (-1,328 to +2,429) |
| S2 A4 + TCN minus direct A4 | 5 | -14 (-38 to +10) | +943 (-1,362 to +3,548) |

## ROC-AUC and average precision

#### ROC-AUC per issue (frame weights; 95% interval from 1,000 resamples of PCs)

| issue | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|
| Slow | 0.858 (0.843 to 0.873) | 0.845 (0.829 to 0.859) | 0.864 (0.851 to 0.878) | 0.899 (0.885 to 0.911) | 0.900 (0.887 to 0.912) | 0.900 (0.887 to 0.913) | 0.869 (0.855 to 0.882) |
| Freezing | 0.557 (0.501 to 0.613) | 0.691 (0.650 to 0.730) | 0.658 (0.617 to 0.697) | 0.708 (0.676 to 0.739) | 0.727 (0.695 to 0.760) | 0.716 (0.683 to 0.749) | 0.687 (0.648 to 0.722) |
| Crash | 0.781 (0.733 to 0.822) | 0.792 (0.752 to 0.828) | 0.792 (0.756 to 0.828) | 0.832 (0.795 to 0.864) | 0.841 (0.809 to 0.871) | 0.833 (0.797 to 0.864) | 0.776 (0.726 to 0.824) |
| Boot | 0.846 (0.813 to 0.880) | 0.825 (0.782 to 0.864) | 0.817 (0.775 to 0.856) | 0.852 (0.819 to 0.880) | 0.847 (0.812 to 0.877) | 0.849 (0.817 to 0.877) | 0.820 (0.783 to 0.855) |
| Disk | 0.882 (0.854 to 0.909) | 0.885 (0.856 to 0.912) | 0.895 (0.864 to 0.921) | 0.912 (0.884 to 0.936) | 0.912 (0.886 to 0.936) | 0.910 (0.883 to 0.934) | 0.870 (0.835 to 0.903) |
| Driver | 0.913 (0.891 to 0.933) | 0.916 (0.898 to 0.934) | 0.898 (0.879 to 0.915) | 0.936 (0.924 to 0.949) | 0.937 (0.925 to 0.949) | 0.936 (0.923 to 0.949) | 0.923 (0.906 to 0.940) |
| Wi-Fi | 0.826 (0.779 to 0.866) | 0.802 (0.758 to 0.843) | 0.837 (0.794 to 0.875) | 0.873 (0.838 to 0.906) | 0.871 (0.836 to 0.902) | 0.868 (0.834 to 0.899) | 0.838 (0.801 to 0.872) |
| Battery | 0.828 (0.771 to 0.883) | 0.864 (0.764 to 0.940) | 0.889 (0.846 to 0.929) | 0.930 (0.884 to 0.966) | 0.934 (0.889 to 0.970) | 0.934 (0.888 to 0.971) | 0.913 (0.878 to 0.947) |
| mean of 8 | 0.811 | 0.827 | 0.831 | 0.868 | 0.871 | 0.868 | 0.837 |

#### Average precision per issue (frame weights; 95% interval from 1,000 resamples of PCs)

| issue | S1 GRU | S1 TCN | S0 summaries | S2 A4 + GRU | S2 A4 + TCN | direct A4 | mixed F3 |
|---|---|---|---|---|---|---|---|
| Slow | 0.007 (0.006 to 0.012) | 0.007 (0.005 to 0.016) | 0.007 (0.005 to 0.017) | 0.011 (0.009 to 0.018) | 0.011 (0.009 to 0.022) | 0.011 (0.008 to 0.019) | 0.012 (0.007 to 0.020) |
| Freezing | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.002) | 0.000 (0.000 to 0.002) | 0.000 (0.000 to 0.001) | 0.008 (0.000 to 0.031) |
| Crash | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.001) | 0.001 (0.000 to 0.019) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) |
| Boot | 0.001 (0.000 to 0.001) | 0.000 (0.000 to 0.002) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) |
| Disk | 0.004 (0.002 to 0.007) | 0.004 (0.003 to 0.021) | 0.005 (0.003 to 0.008) | 0.034 (0.018 to 0.069) | 0.034 (0.017 to 0.071) | 0.028 (0.016 to 0.062) | 0.034 (0.016 to 0.076) |
| Driver | 0.006 (0.004 to 0.008) | 0.010 (0.004 to 0.022) | 0.003 (0.002 to 0.012) | 0.011 (0.006 to 0.035) | 0.007 (0.005 to 0.020) | 0.008 (0.006 to 0.019) | 0.013 (0.005 to 0.038) |
| Wi-Fi | 0.001 (0.000 to 0.031) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.001) | 0.000 (0.000 to 0.001) | 0.016 (0.000 to 0.050) |
| Battery | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.004) | 0.000 (0.000 to 0.000) | 0.001 (0.000 to 0.002) | 0.001 (0.000 to 0.001) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| mean of 8 | 0.002 | 0.003 | 0.002 | 0.007 | 0.007 | 0.006 | 0.010 |

#### S1 GRU minus S0 summaries: paired differences (* = interval excludes 0)

| issue | ROC-AUC difference | AP difference |
|---|---|---|
| Slow | -0.007 (-0.016 to +0.001) | +0.000 (-0.008 to +0.004) |
| Freezing | -0.101 (-0.179 to -0.020) * | -0.000 (-0.000 to +0.000) |
| Crash | -0.012 (-0.046 to +0.021) | -0.000 (-0.019 to +0.000) |
| Boot | +0.029 (-0.011 to +0.072) | +0.000 (-0.000 to +0.001) |
| Disk | -0.012 (-0.038 to +0.013) | -0.001 (-0.003 to +0.001) |
| Driver | +0.015 (-0.000 to +0.029) | +0.003 (-0.006 to +0.005) |
| Wi-Fi | -0.011 (-0.034 to +0.010) | +0.001 (+0.000 to +0.031) * |
| Battery | -0.061 (-0.126 to +0.002) | -0.000 (-0.000 to +0.000) |
| mean of 8 | -0.020 | +0.000 |

#### S1 TCN minus S0 summaries: paired differences (* = interval excludes 0)

| issue | ROC-AUC difference | AP difference |
|---|---|---|
| Slow | -0.020 (-0.029 to -0.011) * | +0.000 (-0.008 to +0.008) |
| Freezing | +0.033 (-0.016 to +0.086) | +0.000 (-0.000 to +0.001) |
| Crash | -0.000 (-0.031 to +0.031) | -0.000 (-0.019 to +0.000) |
| Boot | +0.008 (-0.031 to +0.049) | +0.000 (-0.000 to +0.001) |
| Disk | -0.010 (-0.033 to +0.014) | -0.001 (-0.003 to +0.016) |
| Driver | +0.018 (+0.003 to +0.035) * | +0.007 (-0.003 to +0.018) |
| Wi-Fi | -0.035 (-0.065 to -0.005) * | -0.000 (-0.000 to +0.000) |
| Battery | -0.025 (-0.115 to +0.040) | +0.000 (-0.000 to +0.004) |
| mean of 8 | -0.004 | +0.001 |

#### S2 A4 + GRU minus direct A4: paired differences (* = interval excludes 0)

| issue | ROC-AUC difference | AP difference |
|---|---|---|
| Slow | -0.001 (-0.005 to +0.002) | +0.000 (-0.005 to +0.004) |
| Freezing | -0.008 (-0.029 to +0.013) | +0.000 (-0.000 to +0.001) |
| Crash | -0.002 (-0.009 to +0.005) | +0.000 (-0.000 to +0.000) |
| Boot | +0.003 (-0.009 to +0.014) | +0.000 (-0.000 to +0.000) |
| Disk | +0.003 (-0.005 to +0.010) | +0.006 (-0.005 to +0.024) |
| Driver | +0.000 (-0.004 to +0.004) | +0.003 (-0.001 to +0.022) |
| Wi-Fi | +0.005 (-0.004 to +0.015) | +0.000 (+0.000 to +0.001) * |
| Battery | -0.004 (-0.009 to +0.001) | +0.000 (-0.000 to +0.000) |
| mean of 8 | -0.001 | +0.001 |

#### S2 A4 + TCN minus direct A4: paired differences (* = interval excludes 0)

| issue | ROC-AUC difference | AP difference |
|---|---|---|
| Slow | -0.000 (-0.003 to +0.002) | +0.001 (-0.004 to +0.007) |
| Freezing | +0.011 (+0.002 to +0.020) * | +0.000 (-0.000 to +0.001) |
| Crash | +0.008 (+0.000 to +0.016) * | +0.000 (-0.000 to +0.000) |
| Boot | -0.002 (-0.014 to +0.010) | +0.000 (-0.000 to +0.000) |
| Disk | +0.003 (-0.004 to +0.009) | +0.006 (-0.008 to +0.030) |
| Driver | +0.001 (-0.002 to +0.005) | -0.001 (-0.007 to +0.007) |
| Wi-Fi | +0.003 (-0.006 to +0.011) | -0.000 (-0.000 to +0.000) |
| Battery | +0.000 (-0.003 to +0.004) | -0.000 (-0.000 to +0.000) |
| mean of 8 | +0.003 | +0.001 |

## Where sequences help

- **S1 GRU minus S0 summaries**: top-3 tickets in total -39 (-61 to -17). Better with an interval above 0: Crash (+19). Worse with an interval below 0: Boot (-31), Disk (-13), Wi-Fi (-11). ROC-AUC better: none; worse: Freezing (-0.101).
- **S1 TCN minus S0 summaries**: top-3 tickets in total -14 (-37 to +7). Better with an interval above 0: none. Worse with an interval below 0: none. ROC-AUC better: Driver (+0.018); worse: Slow (-0.020), Wi-Fi (-0.035).
- **S2 A4 + GRU minus direct A4**: top-3 tickets in total -11 (-28 to +4). Better with an interval above 0: none. Worse with an interval below 0: Disk (-4). ROC-AUC better: none; worse: none.
- **S2 A4 + TCN minus direct A4**: top-3 tickets in total +6 (-10 to +23). Better with an interval above 0: none. Worse with an interval below 0: none. ROC-AUC better: Freezing (+0.011), Crash (+0.008); worse: none.

## What the networks react to

#### GRU: share of the absolute attribution by period before the Saturday (in brackets the signed share, + pushes the issue's score up; then the share per day of the period: the periods hold 3, 4, 7, 14 and 15 days)


| issue | caught rows (used) | days 1-3 before the Saturday | days 4-7 before | days 8-14 before | days 15-28 before | days 29-43 before | basis |
|---|---|---|---|---|---|---|---|
| Slow | 614 (300) | 17% (+13); 5.8 per day | 9% (+8); 2.2 per day | 12% (+10); 1.7 per day | 20% (+18); 1.4 per day | 42% (+34); 2.8 per day | caught (issue in the top 3) |
| Freezing | 86 (86) | 28% (+17); 9.3 per day | 9% (+7); 2.2 per day | 11% (+9); 1.6 per day | 15% (+11); 1.1 per day | 37% (+14); 2.5 per day | caught (issue in the top 3) |
| Crash | 106 (106) | 21% (+13); 6.9 per day | 10% (+8); 2.5 per day | 12% (+10); 1.7 per day | 19% (+16); 1.4 per day | 38% (+29); 2.5 per day | all rows with a ticket of the issue (only 1 caught) |
| Boot | 94 (94) | 19% (+13); 6.4 per day | 10% (+8); 2.5 per day | 12% (+10); 1.6 per day | 20% (+18); 1.4 per day | 39% (+32); 2.6 per day | all rows with a ticket of the issue (only 0 caught) |
| Disk | 122 (122) | 26% (+21); 8.7 per day | 13% (+11); 3.3 per day | 15% (+12); 2.2 per day | 19% (+14); 1.3 per day | 27% (+17); 1.8 per day | caught (issue in the top 3) |
| Driver | 213 (213) | 17% (+12); 5.8 per day | 10% (+8); 2.5 per day | 12% (+9); 1.7 per day | 20% (+17); 1.4 per day | 41% (+33); 2.8 per day | caught (issue in the top 3) |
| Wi-Fi | 58 (58) | 28% (+19); 9.5 per day | 10% (+8); 2.5 per day | 11% (+9); 1.6 per day | 19% (+15); 1.4 per day | 31% (+23); 2.1 per day | caught (issue in the top 3) |
| Battery | 24 (24) | 20% (+13); 6.8 per day | 10% (+8); 2.6 per day | 11% (+8); 1.6 per day | 21% (+14); 1.5 per day | 37% (+21); 2.5 per day | all rows with a ticket of the issue (only 0 caught) |


#### GRU: the strongest (period, channel) pairs per issue


| issue | period | channel | share of attribution | level, caught rows | level, all rows |
|---|---|---|---|---|---|
| Slow | days 29-43 before | system_events.evid_219 (event 219) | +5.1% | +0.37 | -0.01 |
| Slow | days 29-43 before | events.ev_logon_time (events: logon time) | +3.8% | +0.14 | -0.02 |
| Slow | days 15-28 before | system_events.evid_219 (event 219) | +3.0% | +0.43 | +0.02 |
| Slow | days 29-43 before | system_events.evid_1010 (event 1010) | +2.9% | +0.53 | -0.01 |
| Freezing | days 1-3 before the Saturday | changes.app_changes (app_changes) | +3.4% | +0.24 | +0.40 |
| Freezing | days 29-43 before | drverr.de_code_24 (driver error 24) | +2.2% | -0.18 | +0.00 |
| Freezing | days 29-43 before | present: Orion events | +1.9% | +1.00 | +0.95 |
| Freezing | days 1-3 before the Saturday | changes.driver_changes (driver_changes) | +1.8% | +0.17 | +0.14 |
| Crash | days 29-43 before | system_events.evid_219 (event 219) | +5.4% | +0.45 | -0.01 |
| Crash | days 1-3 before the Saturday | changes.app_changes (app_changes) | +3.4% | +0.70 | +0.40 |
| Crash | days 29-43 before | system_events.evid_1010 (event 1010) | +3.3% | +0.53 | -0.01 |
| Crash | days 15-28 before | system_events.evid_219 (event 219) | +3.0% | +0.49 | +0.02 |
| Boot | days 29-43 before | system_events.evid_219 (event 219) | +4.5% | +0.27 | -0.01 |
| Boot | days 29-43 before | system_events.evid_1010 (event 1010) | +3.0% | +0.54 | -0.01 |
| Boot | days 15-28 before | system_events.evid_219 (event 219) | +2.9% | +0.38 | +0.02 |
| Boot | days 29-43 before | events.ev_logon_time (events: logon time) | +2.5% | +0.30 | -0.02 |
| Disk | days 1-3 before the Saturday | events.ev_disk_capacity (events: disk capacity) | +7.0% | +1.93 | +0.04 |
| Disk | days 29-43 before | events.ev_logon_time (events: logon time) | +5.6% | +0.82 | -0.02 |
| Disk | days 15-28 before | events.ev_logon_time (events: logon time) | +4.2% | +0.68 | -0.01 |
| Disk | days 4-7 before | events.ev_disk_capacity (events: disk capacity) | +4.0% | +1.93 | +0.03 |
| Driver | days 29-43 before | events.ev_logon_time (events: logon time) | +4.0% | +0.22 | -0.02 |
| Driver | days 29-43 before | system_events.evid_219 (event 219) | +3.1% | +0.22 | -0.01 |
| Driver | days 29-43 before | events.ev_process_network_latency (events: slow network response) | +3.0% | +0.68 | +0.01 |
| Driver | days 15-28 before | events.ev_logon_time (events: logon time) | +2.9% | +0.31 | -0.01 |
| Wi-Fi | days 1-3 before the Saturday | drverr.de_code_other (driver error, other code) | +4.3% | +1.47 | -0.00 |
| Wi-Fi | days 29-43 before | system_events.evid_219 (event 219) | +3.9% | +0.33 | -0.01 |
| Wi-Fi | days 1-3 before the Saturday | events.ev_network_outage (events: network outage) | +3.3% | +0.85 | +0.08 |
| Wi-Fi | days 15-28 before | system_events.evid_219 (event 219) | +3.3% | +0.42 | +0.02 |
| Battery | days 29-43 before | events.ev_network_outage (events: network outage) | +2.8% | +0.80 | +0.03 |
| Battery | days 15-28 before | system_events.evid_219 (event 219) | +2.8% | +0.53 | +0.02 |
| Battery | days 29-43 before | system_events.evid_219 (event 219) | +2.7% | +0.18 | -0.01 |
| Battery | days 1-3 before the Saturday | events.ev_disk_capacity (events: disk capacity) | +2.6% | +0.85 | +0.04 |

#### TCN: share of the absolute attribution by period before the Saturday (in brackets the signed share, + pushes the issue's score up; then the share per day of the period: the periods hold 3, 4, 7, 14 and 15 days)


| issue | caught rows (used) | days 1-3 before the Saturday | days 4-7 before | days 8-14 before | days 15-28 before | days 29-43 before | basis |
|---|---|---|---|---|---|---|---|
| Slow | 614 (300) | 11% (-8); 3.5 per day | 17% (-15); 4.1 per day | 15% (-13); 2.1 per day | 26% (-23); 1.8 per day | 33% (-29); 2.2 per day | caught (issue in the top 3) |
| Freezing | 100 (100) | 5% (-4); 1.8 per day | 9% (-7); 2.1 per day | 14% (-12); 2.0 per day | 39% (-35); 2.8 per day | 33% (-26); 2.2 per day | caught (issue in the top 3) |
| Crash | 106 (106) | 4% (-3); 1.3 per day | 10% (-9); 2.4 per day | 17% (-16); 2.5 per day | 33% (-30); 2.3 per day | 36% (-34); 2.4 per day | all rows with a ticket of the issue (only 6 caught) |
| Boot | 94 (94) | 4% (-3); 1.2 per day | 9% (-8); 2.2 per day | 17% (-16); 2.5 per day | 34% (-31); 2.4 per day | 36% (-33); 2.4 per day | all rows with a ticket of the issue (only 16 caught) |
| Disk | 125 (125) | 4% (+0); 1.2 per day | 8% (-6); 2.1 per day | 19% (-15); 2.8 per day | 37% (-27); 2.6 per day | 32% (-25); 2.1 per day | caught (issue in the top 3) |
| Driver | 210 (210) | 6% (-5); 2.0 per day | 12% (-11); 3.1 per day | 21% (-16); 3.0 per day | 31% (-22); 2.2 per day | 30% (-21); 2.0 per day | caught (issue in the top 3) |
| Wi-Fi | 54 (54) | 3% (-2); 0.9 per day | 8% (-6); 1.9 per day | 20% (-16); 2.8 per day | 36% (-31); 2.6 per day | 33% (-29); 2.2 per day | caught (issue in the top 3) |
| Battery | 24 (24) | 3% (-2); 0.9 per day | 5% (-4); 1.3 per day | 10% (-8); 1.4 per day | 30% (-26); 2.2 per day | 52% (-46); 3.5 per day | all rows with a ticket of the issue (only 4 caught) |


#### TCN: the strongest (period, channel) pairs per issue


| issue | period | channel | share of attribution | level, caught rows | level, all rows |
|---|---|---|---|---|---|
| Slow | days 29-43 before | events.ev_process_network_latency (events: slow network response) | -2.6% | +0.43 | +0.01 |
| Slow | days 29-43 before | present: crash table | -2.2% | +0.94 | +0.95 |
| Slow | days 29-43 before | present: driver errors | -2.1% | +0.94 | +0.95 |
| Slow | days 15-28 before | events.ev_process_network_latency (events: slow network response) | -2.1% | +0.45 | +0.01 |
| Freezing | days 15-28 before | events.ev_rows (events: all records) | -3.0% | -0.34 | -0.16 |
| Freezing | days 15-28 before | present: crash table | -2.4% | +1.00 | +0.95 |
| Freezing | days 15-28 before | present: Orion events | -2.3% | +1.00 | +0.95 |
| Freezing | days 15-28 before | present: driver errors | -2.1% | +1.00 | +0.95 |
| Crash | days 15-28 before | events.ev_rows (events: all records) | -2.3% | -0.39 | -0.16 |
| Crash | days 29-43 before | present: Orion events | -2.2% | +0.90 | +0.95 |
| Crash | days 15-28 before | present: Orion events | -2.1% | +0.91 | +0.95 |
| Crash | days 29-43 before | present: crash table | -2.1% | +0.90 | +0.95 |
| Boot | days 29-43 before | events.ev_process_network_latency (events: slow network response) | -3.1% | +0.27 | +0.01 |
| Boot | days 29-43 before | present: crash table | -2.3% | +0.89 | +0.95 |
| Boot | days 15-28 before | present: Orion events | -2.3% | +0.92 | +0.95 |
| Boot | days 29-43 before | present: Orion events | -2.2% | +0.89 | +0.95 |
| Disk | days 15-28 before | changes.app_changes (app_changes) | +2.1% | +0.69 | +0.16 |
| Disk | days 15-28 before | present: crash table | -1.8% | +1.00 | +0.95 |
| Disk | days 29-43 before | present: crash table | -1.7% | +1.00 | +0.95 |
| Disk | days 15-28 before | present: driver errors | -1.5% | +1.00 | +0.95 |
| Driver | days 29-43 before | events.ev_process_network_latency (events: slow network response) | -3.8% | +0.69 | +0.01 |
| Driver | days 15-28 before | events.ev_process_network_latency (events: slow network response) | -3.7% | +0.69 | +0.01 |
| Driver | days 8-14 before | events.ev_process_network_latency (events: slow network response) | -2.5% | +0.72 | +0.01 |
| Driver | days 15-28 before | present: Orion events | -2.1% | +0.93 | +0.95 |
| Wi-Fi | days 29-43 before | events.ev_rows (events: all records) | -2.6% | -0.39 | -0.05 |
| Wi-Fi | days 15-28 before | present: Orion events | -2.3% | +0.92 | +0.95 |
| Wi-Fi | days 15-28 before | present: crash table | -2.2% | +0.92 | +0.95 |
| Wi-Fi | days 15-28 before | events.ev_rows (events: all records) | -2.1% | -0.34 | -0.16 |
| Battery | days 29-43 before | system_events.evid_4101 (event 4101) | -14.9% | +0.76 | -0.02 |
| Battery | days 29-43 before | events.ev_process_network_latency (events: slow network response) | -4.2% | +0.83 | +0.01 |
| Battery | days 15-28 before | events.ev_process_network_latency (events: slow network response) | -3.3% | +0.91 | +0.01 |
| Battery | days 29-43 before | present: Orion events | -2.0% | +0.91 | +0.95 |

## Patterns in words

**GRU**
- Slow: event 219 in the days 29-43 before (higher than usual: +0.37 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+5.1% of the attribution); events: logon time in the days 29-43 before (higher than usual: +0.14 against -0.02 standard deviations of the training weeks for all PCs) raises the score (+3.8% of the attribution).
- Freezing: app_changes in the days 1-3 before the Saturday (lower than usual: +0.24 against +0.40 standard deviations of the training weeks for all PCs) raises the score (+3.4% of the attribution); driver error 24 in the days 29-43 before (lower than usual: -0.18 against +0.00 standard deviations of the training weeks for all PCs) raises the score (+2.2% of the attribution).
- Crash: event 219 in the days 29-43 before (higher than usual: +0.45 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+5.4% of the attribution); app_changes in the days 1-3 before the Saturday (higher than usual: +0.70 against +0.40 standard deviations of the training weeks for all PCs) raises the score (+3.4% of the attribution).
- Boot: event 219 in the days 29-43 before (higher than usual: +0.27 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+4.5% of the attribution); event 1010 in the days 29-43 before (higher than usual: +0.54 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+3.0% of the attribution).
- Disk: events: disk capacity in the days 1-3 before the Saturday (higher than usual: +1.93 against +0.04 standard deviations of the training weeks for all PCs) raises the score (+7.0% of the attribution); events: logon time in the days 29-43 before (higher than usual: +0.82 against -0.02 standard deviations of the training weeks for all PCs) raises the score (+5.6% of the attribution).
- Driver: events: logon time in the days 29-43 before (higher than usual: +0.22 against -0.02 standard deviations of the training weeks for all PCs) raises the score (+4.0% of the attribution); event 219 in the days 29-43 before (higher than usual: +0.22 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+3.1% of the attribution).
- Wi-Fi: driver error, other code in the days 1-3 before the Saturday (higher than usual: +1.47 against -0.00 standard deviations of the training weeks for all PCs) raises the score (+4.3% of the attribution); event 219 in the days 29-43 before (higher than usual: +0.33 against -0.01 standard deviations of the training weeks for all PCs) raises the score (+3.9% of the attribution).
- Battery: events: network outage in the days 29-43 before (higher than usual: +0.80 against +0.03 standard deviations of the training weeks for all PCs) raises the score (+2.8% of the attribution); event 219 in the days 15-28 before (higher than usual: +0.53 against +0.02 standard deviations of the training weeks for all PCs) raises the score (+2.8% of the attribution).
**TCN**
- Slow: events: slow network response in the days 29-43 before (higher than usual: +0.43 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-2.6% of the attribution); events: slow network response in the days 15-28 before (higher than usual: +0.45 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-2.1% of the attribution).
- Freezing: events: all records in the days 15-28 before (lower than usual: -0.34 against -0.16 standard deviations of the training weeks for all PCs) lowers the score (-3.0% of the attribution); event 20 in the days 15-28 before (higher than usual: +0.67 against -0.00 standard deviations of the training weeks for all PCs) lowers the score (-2.0% of the attribution).
- Crash: events: all records in the days 15-28 before (lower than usual: -0.39 against -0.16 standard deviations of the training weeks for all PCs) lowers the score (-2.3% of the attribution).
- Boot: events: slow network response in the days 29-43 before (higher than usual: +0.27 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-3.1% of the attribution).
- Disk: app_changes in the days 15-28 before (higher than usual: +0.69 against +0.16 standard deviations of the training weeks for all PCs) raises the score (+2.1% of the attribution).
- Driver: events: slow network response in the days 29-43 before (higher than usual: +0.69 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-3.8% of the attribution); events: slow network response in the days 15-28 before (higher than usual: +0.69 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-3.7% of the attribution).
- Wi-Fi: events: all records in the days 29-43 before (lower than usual: -0.39 against -0.05 standard deviations of the training weeks for all PCs) lowers the score (-2.6% of the attribution); events: all records in the days 15-28 before (lower than usual: -0.34 against -0.16 standard deviations of the training weeks for all PCs) lowers the score (-2.1% of the attribution).
- Battery: event 4101 in the days 29-43 before (higher than usual: +0.76 against -0.02 standard deviations of the training weeks for all PCs) lowers the score (-14.9% of the attribution); events: slow network response in the days 29-43 before (higher than usual: +0.83 against +0.01 standard deviations of the training weeks for all PCs) lowers the score (-4.2% of the attribution).
