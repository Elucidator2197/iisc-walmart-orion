# Orion Early Warning: complete project plan

Superseded in parts on 28 Oct 2026: see DECISIONS.md, 28 Oct section.

25 Oct 2026 · Kshitiz

How to read this plan: every part starts with a simple diagram. Under it, numbered steps explain each box. Then come the data it reads, every algorithm with every hyperparameter value, what it is compared with, and what is saved. Sections 1 to 9 cover what the project does and how each part is compared. Sections 10 to 13 cover the contests, the code, the runner and the open decisions.

## 1. The project on one page

**Goal.** Warn the service desk, every Monday, about the company PCs that are likely to get a device-health ticket in the next 14 days. Use only company data: Orion (Tanium) readings and event logs, and ServiceNow tickets.

**Research questions.** RQ1: can anomaly detection on event logs find PCs heading for a problem? RQ2: does fusing log signals and metric signals work better than either alone? RQ3: can a small knowledge graph explain an alert (likely issue, usual fix, which other PCs share the cause)?

**Three architectures, built and compared on exactly the same rows.** B learns the ticket label directly from the readings. A first detects unusual PCs without the label, then fuses the detector scores. A+B is B with A's detector scores added as extra inputs. B is served unless A or A+B beats it by a rule written before any run.

*(Diagram in the doc: The whole project. Explained in the text below it.)*

1. **Link and decide, first.** A ticket only names its PC inside its text or fields, so it is linked to the PC by name or serial. Keyword rules then decide whether it is Orion-related, meaning a device-health problem: disk, slowness, crash, blue screen or battery. This gives the cases: which PCs had a problem and when. It comes before everything else, because the cases decide which PCs and days become rows.
2. **Cut a window per row, looking back 45 days.** Only for the PC-days that step 1 picked (each case, plus 50 healthy PCs per case), take the readings and events of the days from 45 days before the reference day to 3 days before it, both days included: 43 calendar days. The last 3 days before the reference day are the warning gap: an alert must come before the user calls.
3. **Frame R1.** The label from step 1 and the inputs from step 2, joined on PC key and reference day. The label is 1 if an Orion-related ticket for that PC opens within 14 days after the reference day, otherwise 0. Frame R1 has 485,056 rows and 9,636 cases.
4. **B: direct model.** A classifier learns the label from the inputs (section 4).
5. **A: detect, then fuse.** Metric detectors and log detectors learn what normal looks like from healthy rows. Fusion joins their scores into one (section 5).
6. **A+B: mixed.** B's model with A's detector scores as extra columns (section 6).
7. **Risk score.** Every architecture ends in one number per PC and day, calibrated the same way (section 7).
8. **Weekly list.** Every Monday the 50 PCs with the highest risk: High = top 10, Elevated = next 40 (section 7).
9. **Reasons.** The ticket side (section 8) and the knowledge graph (section 9) explain each alert. They never change the score.
10. **Evaluation and choice.** All three architectures are measured on the same rows, folds and measures, and the written rule picks the served one (section 7.6).

**What is already true today.** The data is complete and checked: 126,382,143 PC-day rows of readings (2025-W37 to 2026-W43) and 3,954,917 tickets (2026-W05 to W43). Frame R1 exists. The reference forest (random forest, 400 trees, depth none, leaf 5) scores mean ROC-AUC 0.7832 over the 4 forward folds (seed 0). The new code must reproduce that within seed noise (about 0.006) before anything else runs. Earlier detectors on older data scored 0.52 to 0.61 (metrics) and 0.50 to 0.56 (logs) against ticket labels, so A may well trail B. The comparison answers RQ2 either way.

## 2. Data we use

There are three sources and two keys. Orion data is keyed by PC and day. Tickets are keyed by ticket number, and the PC is only named inside the ticket. The diagram shows how the two keys meet in one row.

*(Diagram in the doc: How one ticket and one PC become one row of frame R1, in order. Explained in the text below it.)*

1. **Link the ticket to a PC.** Four rules, in order: full PC name, short PC name, serial number, and a PC name found in the ticket text (section 2.3). The match uses a private name-to-key map; only the salted PC key is saved.
2. **Is it Orion-related?** Keyword rules on title, description and close notes (section 2.4).
3. **Cases and reference days.** A linked Orion-related ticket makes its PC a case. Reference days are Saturdays for W05 to W34 and ticket days (the v6 design) for W35 to W39. A row gets label 1 if the ticket opens within 14 days after its reference day. Each case brings 50 healthy PCs, picked by a salted hash, never by outcome, with label 0 and weight 1/rate.
4. **Cut the window.** Only now is Orion data read, and only for the rows of step 3: the days from 45 days before the reference day to 3 days before it (43 calendar days). At least 7 days must have readings, otherwise the row is dropped.
5. **Summarise.** 15 readings, 9 summaries each = 135 inputs (section 2.7).
6. **One row.** PC key, reference day, label, 135 inputs, weight and fold.

So the order is fixed: steps 1 to 3 (tickets) come first and decide which PCs and days exist as rows; steps 4 and 5 (Orion) only fill those rows. The Orion stores themselves were built and checked earlier, at the data step (2.10).

### 2.1 Orion tables and the columns used

**The 15 daily readings.** These are the core inputs of every architecture.

| # | Orion table | Orion column | Name in the project | What it measures |
|---|---|---|---|---|
| 1 | device_performance_daily_summary | performance_overall_score | perf_score | Orion's overall health score (low = bad) |
| 2 | device_performance_daily_summary | avg_cpu_utilization | cpu_util | How busy the CPU is, % |
| 3 | device_performance_daily_summary | avg_cpu_kernel_utilization | cpu_kernel | CPU time in Windows and drivers, % |
| 4 | device_performance_daily_summary | avg_cpu_queue_length | cpu_queue | Tasks waiting for the CPU |
| 5 | device_performance_daily_summary | avg_memory_utilization | mem_util | RAM in use, % |
| 6 | device_performance_daily_summary | memory_pressure_avg | mem_pressure | How short of RAM the PC is |
| 7 | device_daily_detail | disk_used_percent | disk_pct | Disk full, % |
| 8 | device_daily_detail | disk_free_space_gb | disk_free | Free disk, GB (low = bad) |
| 9 | device_daily_detail | device_uptime_days | uptime | Days since the last restart |
| 10 | event_details_daily_log | event_category + event_match_count | event_total | All performance events per day |
| 11 | event_details_daily_log | one category | event_netlat | Network-latency events per day |
| 12 | event_details_daily_log | one category | event_appcrash | App-crash events per day |
| 13 | event_details_daily_log | one category | event_mem | Memory events per day |
| 14 | event_details_daily_log | one category | event_netoutage | Network-outage events per day |
| 15 | application_crash_daily_log | process_name + crash_count | crash_count | App crashes per day, all apps |

Readings 10 to 14 are Orion's own performance-event counts, and reading 15 is the app crash log. They are part of the 15 readings, so all three architectures see them. They are not the Windows event log of RQ1.

**Known gaps in the readings.** `cpu_queue` is empty at the source before W31 and is treated as missing, never as zero. `cpu_util`, `cpu_kernel` and `mem_util` start in February 2026, so windows reaching before 1 Feb 2026 are flagged and filled by rule C6 (section 2.7). Macs have 14 of the 15 readings.

**The Windows event log (RQ1 "logs").**

| Source | What it holds | Size | Read by |
|---|---|---|---|
| `d3_system_events` (system_events_daily_log) | Event ID, source, level and count per PC and day, whole fleet | 64,159,579 rows; **event counts start on 23 Mar 2026 (W13)**, nothing earlier exists, so the 7-day counts of a row before W13 are missing (the detector score is declared missing); to 23 Oct (W43) | Count-based log detectors (A); event-count add-on group (B, A+B) |
| `d3_events` (event table) | 14 event-category counts per PC and day, from 5 Feb 2026 (W06) | 87,321,504 rows | Mac log detectors; for Windows an optional second count source of the count-based detectors (`events_source`); it failed the label-neutrality check (STEP 3C, 10 weeks over 2 points after matching), so those settings are report only |
| Raw event messages | Full message text, **restricted**: text exists only from 25 Jul 2026 (W30) and only for the PCs of the pulls; the three pulls chosen by tickets are never used for a model (they would leak the label, OQ-43) | 28,426 PCs in all, 25,389 after excluding the pulls chosen by tickets (24,249 with text on or before the frame cut-off); 25 Jul to 21 Oct (L0, OQ-37). Case PCs are 17.9% of the PCs with text in the three kept pulls against 8.7% of all frame PCs, so text availability is not neutral | Drain3 templates, then Markov and LSTM sequence models, on the restricted population only and not served (AG6 decisions 2 and 3); the fixed names of event IDs (`data/_build/event_id_lookup.csv`) |

Step L0 checks the columns of both event tables before any log detector is written, and records which source each detector uses. Macs have almost no system events, so Mac log detectors use event details, performance events and crashes instead.

**The registry and the extra tables.**

| Data | What is used | Read by |
|---|---|---|
| Registry (`pcs.parquet`, 439,223 PCs, built from device tables) | Group (Windows 303,299, Mac 39,996, VM 29,380), retired flag, chassis, hardware model, OS, first and last day seen | Who is in the run; profile codes; knowledge graph nodes |
| Drivers and installed apps | Name, version, first and last day seen on each PC | Add-on groups; knowledge graph (HAS_DRIVER, HAS_APP); presence flags of the 100 most common |
| Other extra tables (21 in all: application performance, performance categories, disk health and SMART, battery health, driver errors, top processes, Wi-Fi signal, GPU, network adapter and others) | Daily values per PC | Add-on groups only, each kept only if it passes the add-on rule (disk health / SMART and battery are not in this store, see below) |

**Disk health (SMART) and battery (STEP 3C, check 10e).** The store has no table for them (its 21 extra tables come from the `d3_` pulls). The raw Orion pulls `data/raw/orion/hygiene_checks_daily_summary` (disk errors, SMART errors, bad blocks, noncompliant checks) and `battery_daily_detail` (health and cycles) hold them from 25 Jul 2026 (W30) to 21 Oct: 27.8 and 31.5 million rows, one row per PC, day and check or battery, for about 78% of the Windows population in a week from the uniform fleet pull; the battery has a reading for the 29% that are laptops. Nothing earlier exists, so frame rows before W31 have no data (94.9% to 98.3% of the rows of W31 and 99.9% to 100% from W36 have some). The earlier v6 study used the same two raw tables (`health_smart`, `health_battery`). They are built into daily tables under `data/features/addon_tables/` (the store is read only) and used as the add-on groups `health_smart` (13 inputs) and `health_battery` (7 inputs); both fail the label-neutrality check (gap over 2 points after matching on telemetry coverage in W31 for the first; 10 to 23 points in every week for the battery reading, because laptops are ticketed more often), so they are judged and reported but not served. The earlier copies are in `_archive/data_old/daily/extra`.

The exact list of the 21 extra tables with every column is written into `DATA_CATALOG.md` by the data step and printed in the EDA report. Not used: the weekly device-users table (it leaked the answer in run 11e), the network adapter and DHCP tables for the label (network problems are not device-health), the 8 source tables still to download (about 537 GB), and `installed_vendor`.

### 2.2 Ticket fields and how each is used

| Field | Used for | Never used for |
|---|---|---|
| Ticket number | Joining; looking up saved embeddings | — |
| Short description (title), description | Orion-related rules; label classifier; embeddings; similar tickets | Model input |
| Close notes, close code | Fix class (what solved it); Orion-related rules | Any input, because they hold the answer |
| Category | EDA; ticket side | Model input |
| PC name, serial | Linking to a PC (then dropped for salted keys) | Anything shown |
| Opened, resolved and closed times; state | Day 0 of a case; "known problem" rule of the list; open tickets for the helper | Model input |
| Assignment group, CI class | Duplicate-group filters | Model input |
| Parent incident, problem ID | Truth for duplicate groups | Model input |
| Caller | Nothing: the caller link was tested and dropped (gain +0.0066, interval −0.0006 to +0.0147) | — |

No ticket field is ever an input of B, A or A+B. No-leak test 2 checks this before training.

### 2.3 Linking a ticket to a PC

| Rule | Tickets linked |
|---|---|
| Full PC name | 57,925 |
| PC name found in the ticket text | 40,418 |
| Serial number | 35,986 |
| Short PC name | 5,658 |
| Serial matching several machines | 1,525 |
| Ambiguous | 2 |
| Linked in total | 141,514 of 3,954,917 (3.6%) |

Junk serials (the list is in `configs/data.yaml`) never link. About 98% of device-health tickets name no PC, so only linked tickets can train. Example: 2026-W06 has 113,585 tickets, 10,678 device-health (v5 rule) and 3,363 linked.

### 2.4 Deciding which tickets are Orion-related

- **Rule.** Keyword rules in `configs/labels.yaml` (issue rules, resolution rules, hardware-work words, keep rules) read the title, description and close notes. They give three things: Orion-related yes or no, an issue type, and a fix class.
- **What counts.** Disk, slowness, crashes and freezes, blue screens, boot or power, battery, and hardware faults. Physical damage (a dropped or broken PC) does not count, because no reading can foresee it.
- **Issue types.** Hardware fault, slow performance, boot or power, disk or storage, crash or freeze, and the PC's own network adapter. In the v6 validation folds (590 cases) these were 311, 100, 79, 64, 36 and 0.
- **Fix classes.** 11 to 12 classes read from close notes, for example disk cleanup, reimage or rebuild, hardware replaced or repaired, and auto-cleared or monitoring. Classes under 15 cases are merged.
- **Two rule versions are kept.** The ticket store holds one row per ticket for the v4 rules and one for the v5 rules: 7,909,834 rows. Frame R1 uses v5.
- **Accuracy.** Not measured yet. The 300-ticket hand check is exported and waits for your scoring. The text classifier of section 8.1 is a second opinion only.

### 2.5 Frame R1: one row in detail

| Setting | Value | How it was settled |
|---|---|---|
| Row | One PC on one reference day | — |
| Reference days | Saturday for W05 to W34; ticket days (v6 design) for W35 to W39 | Saturday 0.7832, Wednesday 0.7823, Monday 0.7820 |
| Window (look-back) | Starts 45 days before the reference day and ends 3 days before it: 43 calendar days (example: reference Saturday 26 Sep 2026, window 12 Aug to 23 Sep). The setting `window_days` = 45 is the look-back; the gap is 3. A Saturday-design PC is eligible if it has 7 days of readings in the 46 days from 48 to 3 days before the reference day | Retested in section 4 (window study) |
| Minimum days | 7 days with readings | Retested in Tier 2 (14 days) |
| Warning gap | 3 days | Retested in section 4 (gap study): gap 1 looked better on one frame and not on the other |
| Label horizon | An Orion-related ticket within 14 days | 7 days 0.7781, 14 days 0.7832, 30 days 0.7808 |
| Healthy PCs per case | 50, picked by salted hash, weight 1/rate | 20 gave 0.7861, 50 gave 0.7832, 100 gave 0.7747 |
| Size | 485,056 rows, 9,636 cases | Gate G2 checks it |

### 2.6 Folds, locked test and live check

Every model trains only on weeks before the week it is scored on. Saturday rows whose label window reaches the validation Monday are purged.

| Fold | Train weeks | Train rows (cases) | Validation rows (cases) |
|---|---|---|---|
| W36 | W05 to W35 | 439,995 (8,721) | 7,527 (155) |
| W37 | W05 to W36 | 464,587 (9,214) | 7,544 (159) |
| W38 | W05 to W37 | 472,131 (9,373) | 6,928 (142) |
| W39 | W05 to W38 | 479,059 (9,515) | 5,997 (121) |

- **Locked test (W40 to W41) and live check (W42 to W43).** Scored once per architecture, after the winners are frozen on W05 to W39. The loader refuses to read these weeks until the freeze marker exists. The v6 model was scored on them once on 23 Oct, so they are not untouched. No choice in this plan is made on them, and the thesis says so.

### 2.7 Inputs: the 135 numbers, missing values, add-on groups

Each of the 15 readings is a list of up to 43 daily values (the window of 2.5). Each list becomes 9 numbers, so every row gets 15 × 9 = 135 inputs, however many days it reported.

| Summary | Meaning | Kind |
|---|---|---|
| mean | Average over the window | Level |
| min, max | Lowest and highest day | Level |
| first, last | First and latest day | Level |
| std | How jumpy it is | Trend |
| delta | Last minus first | Trend |
| slope | Straight-line trend per day | Trend |
| cusum | How long it has kept moving the bad way | Trend |

- **Profile codes** from the registry are added to the 135.
- **Missing values, rule C6.** A reading missing for the whole window is filled from a random training row that has it (5 draws, averaged), so a gap does not look like risk. Other gaps take the training median. Presence flags are kept for the 100 most common drivers and apps.
- **Add-on groups.** Event-ID counts from the Windows event log, drivers and apps, the top 25 of the 1,033 extra inputs, performance categories, disk and SMART, battery (both report only, section 2.1), top processes, Wi-Fi and others. One group at a time is added to B's winner, and a group is kept only if it passes the add-on rule (+0.02 and better on 3 of 4 folds). Today none is in the served model. In an earlier add-on contest the event-log group gained +0.0051 and was not kept.

### 2.8 Cleaning and privacy

- Impossible days in the daily event tables are removed (6,227 rows).
- Junk serials never link a ticket. Retired PCs stay in the registry with a flag.
- Macs and virtual machines are separate groups. VMs stay out; Macs get their own run with the same code (section 4.6).
- Every cleaning rule is one function that prints how many rows it changed into `cleaning_log.csv`. Gate G1 checks the count equals the last build.
- No PC name, serial, user name or e-mail appears in any saved file, table or screenshot.

### 2.9 No-leak tests (run before any training)

1. No reading dated after the reference day minus 3 enters a row.
2. No ticket field enters an input.
3. Training weeks are strictly earlier than the validation week, and the purge removes the 17,065 W34 rows from the W36 fold.
4. Healthy PCs are chosen by hash, never by outcome, and the weights are saved.
5. The weekly device-users table is excluded.
6. Every result row carries the frame hash; a row with another hash is rejected.
7. The locked-test weeks cannot be read before the freeze.
8. (Added with the detectors) No detector score for a reference day uses data dated after the reference day minus 3, and no out-of-fold score comes from a detector fitted on its own PC group.

### 2.10 Data steps and EDA

| Step | What it does | Output | Pass rule |
|---|---|---|---|
| D1 Telemetry store | Raw `.jsonl.gz` to weekly parquet, the 15 readings per PC and day | `data/store/fleet/telemetry/` (59 weeks, 2025-W37 to 2026-W43, 126,382,143 rows) | Rows equal the raw files on every day |
| D2 Registry | One row per PC | `pcs.parquet` (439,223 PCs) | Every PC in telemetry is in it; groups add up |
| D3 Ticket store | Every ServiceNow file to weekly parquet, with label columns | `data/store/tickets/` (3,954,917 tickets, opened 2026-01-31 to 2026-10-24) | Tickets per day match the API counts (265 of 266 days; 24 Oct has +36, explained) |
| D4 Extra tables | The 21 extra tables | `data/store/fleet/extra/` | Same day-by-day check as D1 |
| D5 Cleaning | The rules of 2.8 | Cleaned store and `cleaning_log.csv` | Counts equal the last build |
| D6 EDA | The report below | `reports/eda/` | Every file written, no number typed by hand |
| D7 Gate | `ew run data --gate` | `data_gate.json` | D1 to D6 pass; later steps refuse to start otherwise |

EDA report: reading coverage per reading and day with start dates; value ranges and outliers, Windows against Mac; tickets per week by issue type and the device-health rate per week; share of tickets linked, by week and by rule; device groups, chassis and hardware models; correlation between the 15 readings; days of data per PC in the 46-day eligibility window (2.5); rows per day for every event table, Windows against Mac.

## 3. What each architecture reads

| Data | B | A | A+B | Ticket side and graph |
|---|---|---|---|---|
| 15 readings | As the 135 summary inputs | Row-based detectors: the 135 inputs. Day-by-day detectors: the daily values of the 43-day window | As in B and as in A | Symptoms of the graph |
| Registry | Who is in the run; profile codes | Who is in the run | Who is in the run; profile codes | Model, OS in the graph |
| Windows event-ID counts | Only as an add-on group, if kept | Count-based log detectors | As detector scores, plus the add-on group if kept | Log templates in the graph |
| Raw event messages | Not read | Drain3, then sequence models (25,389 PCs), restricted population, not served | Not served | None (log templates and LOGGED are not built) |
| Extra tables | Add-on groups, if kept | Not read | Add-on groups, if kept | Drivers and apps in the graph |
| Ticket label | Fits the whole model | Picks healthy rows, the winning detector, the fusion weights | Fits the whole model | Defines the cases of the graph |
| Ticket text | Not read | Not read | Not read | Classifiers, embeddings, duplicate groups, graph |
| Detector scores | Not used | Made here | Read from A | Not used |

## 4. Architecture B: direct model

One classifier learns, from the 135 inputs, which PCs get an Orion-related ticket within 14 days. It answers: how well do the readings alone predict a ticket?

*(Diagram in the doc: Architecture B. Explained in the text below it.)*

1. **Rows of frame R1.** The 135 inputs, profile codes, label, weight and fold of every row (section 2).
2. **Frame studies first.** The warning gap and the window change the rows themselves, so they run before the algorithm contest (4.3).
3. **Stage 1, dev scale.** Every Tier 1 setting of the families of 4.1 (12 in the first plan, 26 with EXTENDED_GRIDS) is trained on every case plus 20 healthy rows per case (weights recomputed). It is scored on the untouched validation rows of the 4 forward folds, seed 0. Dev numbers are saved with scale = dev and never appear in a thesis table.
4. **Stage 2, full scale.** Finalists run on all rows: the best 2 settings of each family by mean dev ROC-AUC, plus any within 0.006 of the second (at most 4 per family), plus the reference forest. The best 3 overall then run seeds 1 and 2. If a family's full-scale winner was not its dev first place, the rest of its grid runs at full scale in Tier 2.
5. **Studies on the winner.** Add-on groups (2.7), learning curve, Macs, and the Tier 2 extras (4.4 to 4.6).
6. **Output.** One probability per PC and day, passed to the shared end (section 7).

### 4.1 Algorithms and hyperparameters (first plan: 12 families, 393 settings; extended: see 4.1a)

Tier 1 runs first and is required. Tier 2 runs after and never blocks the thesis. "Best earlier" is ROC-AUC on the older 11c frame, which had four errors, so it only shows the order of the families.

| Family | Full grid (settings) | Tier 1 subset (settings) | Best earlier |
|---|---|---|---|
| Most frequent class (reference) | none (1) | all (1) | 0.5000 |
| Gaussian naive Bayes | var_smoothing 1e-9, 1e-8, 1e-7, 1e-6 (4) | all (4) | 0.6865 |
| Logistic regression | solver liblinear; C 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 × penalty l1, l2 × class_weight balanced, none (32) | C 0.1, 1, 10 × l1, l2 × balanced, none (12) | 0.7666 (C 0.1, l1, none) |
| Linear SVM | C as above × class_weight balanced, none; Platt-calibrated (16) | C 0.03, 0.1, 0.3, 1 × balanced (4) | 0.7445 (C 0.03, balanced) |
| SGD classifier | loss log, hinge, modified_huber × alpha 1e-5, 1e-4, 1e-3, 1e-2 × penalty l2, l1, elasticnet × class_weight balanced, none (72) | loss log × alpha 4 values × l2, elasticnet × balanced (8) | 0.7594 (log, 0.01, balanced, elasticnet) |
| K nearest neighbours | k 5, 15, 25, 45 × weights uniform, distance × metric euclidean, manhattan (16) | k 15, 45 × distance × both metrics, on a 50,000-row training sample (4) | 0.6979 (k 45, distance, manhattan) |
| Decision tree | max_depth 5, 10, 20, none × min_samples_leaf 1, 5, 20 × criterion gini, entropy × class_weight balanced, none (48) | depth 5, 10, 20 × leaf 5, 20 × entropy × balanced (6) | 0.7107 (depth 5, entropy) |
| Random forest | n_estimators 200, 400 × max_depth 10, 20, none × min_samples_leaf 1, 5 × max_features sqrt, 0.3 × class_weight balanced, balanced_subsample (48) | 400 trees × depth 10, 20, none × leaf 1, 5 × max_features sqrt, 0.3 × balanced (12) | 0.7768 (depth 20, leaf 5) |
| Extra trees | n_estimators 200, 400 × max_depth 10, 20, none × min_samples_leaf 1, 5 × class_weight balanced, balanced_subsample (24) | 400 trees × depth 20, none × leaf 1, 5 × balanced (4) | 0.7805 (depth none, leaf 5) |
| Histogram gradient boosting | learning_rate 0.03, 0.1, 0.3 × max_iter 200, 400 × max_depth none, 6, 12 × l2_regularization 0, 1 (36) | rate 0.03, 0.1 × 200 iterations × depth 6, 12 × L2 0, 1 (8) | 0.7736 (rate 0.03, depth 12, L2 1) |
| LightGBM | learning_rate 0.03, 0.1 × n_estimators 200, 400 × num_leaves 15, 31, 63 × min_child_samples 20, 50 × class_weight balanced, none (48) | rate 0.03 × 200, 400 trees × leaves 15, 31 × min child 20, 50 × none (8) | 0.7740 (rate 0.03, 200 trees, 15 leaves) |
| XGBoost | tree_method hist; learning_rate 0.03, 0.1 × n_estimators 200, 400 × max_depth 3, 6, 9 × min_child_weight 1, 5 × subsample 0.8, 1.0 (48) | rate 0.03 × 200, 400 trees × depth 3, 6 × min child weight 1, 5 × subsample 0.8, 1.0 (16) | 0.7818 (depth 3, 200 trees, weight 1) |

Tier 1 totals 87 of the 393 settings of the first plan (the extended grids of 4.1a add 14 families and more settings; the counts are in the table at the end of section 10). The reference forest of gate G3 is random forest, 400 trees, depth none, leaf 5, max_features sqrt, balanced, seed 0: mean ROC-AUC 0.7832 (folds 0.7736, 0.7670, 0.7961, 0.7960).

**Fixed for every run:** sample weights from frame R1; seed 0 for every setting, seeds 1 and 2 for the best 3; inputs as in 2.7 with rule C6 fitted on training rows only; one heavy job at a time; the final served model uses 2,000 trees if a forest wins (retrain noise 0.002 with 2,000 trees against 0.005 with 400).

<!-- grids:predictor:start -->
#### 4.1a Extended grids (EXTENDED_GRIDS)

Added on top of the table above; nothing in it changed (the 393 settings keep their order, values, Tiers and the one reference). Every numeric hyperparameter of a family now takes 5 to 7 values or more (rates, penalties and regularisation log-spaced), every categorical one its missing options, and 14 families were added (RBF-kernel SVM on a capped sample, linear and quadratic discriminant analysis, Bernoulli and complement naive Bayes, ridge classifier, AdaBoost, bagging, balanced random forest and easy ensemble from imbalanced-learn, CatBoost, an MLP of 1 to 3 hidden layers, a soft-voting and a stacking ensemble). New settings of a first-plan family are Tier 2; each new family has 3 to 4 standard settings in Tier 1. A grid block is the cross product of the values it lists around the first plan's centre point (the other values stay at it), so the grid grows by sweeps and crosses of the main parameters, not by the full cross product of every value (decision EG-2). Settings of one family are generated in the contest YAML under `grids:` and expanded by `ew.contest.grid.expand_grid`. River was not added: it needs numpy 2.2 or newer and the lock holds 2.1.3; Half-Space Trees (5.1) are written in this project instead (OQ-67).

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| dummy_prior | 4 | 1 | 3 | strategy: prior, most_frequent, stratified, uniform |
| gaussian_nb | 11 | 4 | 7 | var_smoothing: 1e-12, 1e-11, 1e-10, 1e-09, 1e-08, 1e-07, 1e-06, 1e-05, 0.0001, 0.001, 0.01 |
| logistic_regression | 92 | 12 | 80 | C: 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000; penalty: l1, l2, elasticnet; class_weight: balanced, none; l1_ratio: 0.1, 0.3, 0.5, 0.7, 0.9 |
| linear_svm | 36 | 4 | 32 | C: 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000; class_weight: balanced, none; loss: hinge, squared_hinge; penalty: l1 |
| sgd | 165 | 8 | 157 | loss: log_loss, hinge, modified_huber, squared_hinge, perceptron, squared_error; alpha: 1e-06, 3e-06, 1e-05, 3e-05, 0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1; penalty: l2, l1, elasticnet; class_weight: balanced, none; l1_ratio: 0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95 |
| knn | 72 | 4 | 68 | n_neighbors: 3, 5, 7, 9, 11, 15, 21, 25, 31, 45, 61, 81, 101; weights: uniform, distance; metric: euclidean, manhattan, cosine, minkowski; train_sample: 50000; p: 1.5, 2, 3, 4, 5 |
| decision_tree | 150 | 6 | 144 | max_depth: 3, 4, 5, 6, 8, 10, 15, 20, 30, none; min_samples_leaf: 1, 2, 3, 5, 10, 20, 30, 50; criterion: gini, entropy, log_loss; class_weight: balanced, none; max_features: 0.3, sqrt, log2; ccp_alpha: 1e-06, 1e-05, 0.0001, 0.001, 0.01, 0.03 |
| random_forest | 152 | 12 | 140 | n_estimators: 100, 200, 300, 400, 600, 800, 1000; max_depth: 3, 5, 8, 10, 12, 15, 20, 30, none; min_samples_leaf: 1, 2, 3, 5, 10, 20, 30, 50; max_features: 0.1, 0.2, 0.3, 0.4, 0.5, sqrt, log2; class_weight: balanced, balanced_subsample, none; criterion: entropy, log_loss; max_samples: 0.2, 0.3, 0.5, 0.7, 0.9 |
| extra_trees | 135 | 4 | 131 | n_estimators: 100, 200, 300, 400, 600, 800, 1000; max_depth: 3, 5, 8, 10, 12, 15, 20, 30, none; min_samples_leaf: 1, 2, 3, 5, 10, 20, 30, 50; class_weight: balanced, balanced_subsample; max_features: 0.1, 0.2, 0.3, 0.5, sqrt, log2; criterion: entropy, log_loss; bootstrap: True; max_samples: 0.2, 0.3, 0.5, 0.7, 0.9 |
| hist_gradient_boosting | 113 | 8 | 105 | learning_rate: 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3; max_iter: 100, 200, 300, 400, 600, 1000, 1500; max_depth: 3, 4, 6, 8, 10, 12, none; l2_regularization: 0, 0.1, 1, 10, 100; max_leaf_nodes: 15, 31, 63, 127, 255; min_samples_leaf: 5, 10, 20, 50, 100, 200; class_weight: balanced |
| lightgbm | 173 | 8 | 165 | learning_rate: 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3; n_estimators: 100, 200, 300, 400, 600, 1000, 1500; num_leaves: 7, 15, 31, 63, 127, 255; min_child_samples: 5, 10, 20, 50, 100, 200; class_weight: balanced, none; subsample_freq: 1; subsample: 0.5, 0.6, 0.7, 0.8, 0.9, 1; colsample_bytree: 0.3, 0.5, 0.7, 0.9, 1; reg_alpha: 0, 0.01, 0.1, 1, 10, 100; reg_lambda: 0, 0.1, 1, 10, 100; scale_pos_weight: 1, 2, 5, 10, 20, 50 |
| xgboost | 161 | 16 | 145 | learning_rate: 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3; n_estimators: 100, 200, 300, 400, 600, 1000, 1500; max_depth: 3, 4, 5, 6, 8, 9, 10, 12; min_child_weight: 1, 2, 3, 5, 10; subsample: 0.5, 0.6, 0.7, 0.8, 0.9, 1; colsample_bytree: 0.3, 0.5, 0.7, 0.9, 1; reg_alpha: 0, 0.01, 0.1, 1, 10, 100; reg_lambda: 0, 1, 5, 10, 50; gamma: 0.01, 0.1, 0.5, 1, 2, 5, 10; scale_pos_weight: 1, 2, 5, 10, 20, 50 |
| rbf_svm | 93 | 3 | 90 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100; gamma: 0.0001, 0.001, 0.01, scale, auto; class_weight: balanced, none; train_sample: 5000, 10000, 20000, 50000 |
| lda | 17 | 3 | 14 | solver: svd, lsqr, eigen; shrinkage: 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, none, auto; tol: 1e-06, 1e-05, 0.001, 0.01 |
| qda | 11 | 3 | 8 | reg_param: 0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1 |
| bernoulli_nb | 48 | 3 | 45 | alpha: 0.001, 0.01, 0.03, 0.1, 0.3, 1, 3, 10; binarize: 0, 0.1, 0.25, 0.5, 1, 1.5 |
| complement_nb | 16 | 3 | 13 | alpha: 0.001, 0.01, 0.03, 0.1, 0.3, 1, 3, 10; norm: False, True |
| ridge_classifier | 21 | 3 | 18 | alpha: 0.001, 0.01, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000, 10000; class_weight: balanced, none |
| adaboost | 211 | 3 | 208 | n_estimators: 25, 50, 100, 200, 400, 800, 1000; learning_rate: 0.01, 0.03, 0.1, 0.3, 0.5, 1; base_depth: 1, 2, 3, 4, 5, 8 |
| bagging | 41 | 3 | 38 | n_estimators: 50, 100, 200, 400, 800; base_depth: 3, 5, 10, 15, 20, none; max_samples: 0.3, 0.5, 0.7, 0.9, 1; max_features: 0.1, 0.3, 0.5, 0.7, 1; bootstrap: True |
| balanced_random_forest | 367 | 3 | 364 | n_estimators: 100, 200, 300, 400, 800, 1000; max_depth: 3, 5, 10, 15, 20, none; min_samples_leaf: 1, 2, 5, 10, 20, 50; max_features: 0.3, sqrt; sampling_strategy: 0.1, 0.25, 0.5, 0.75, 1, auto; replacement: False, True |
| easy_ensemble | 90 | 3 | 87 | n_estimators: 5, 10, 20, 40, 80; ada_estimators: 10, 25, 50, 100, 200, 400; sampling_strategy: 0.5, 1, auto; replacement: False |
| catboost | 130 | 4 | 126 | learning_rate: 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3; iterations: 100, 300, 500, 600, 1000, 1500; depth: 3, 4, 5, 6, 7, 8, 9, 10, 12; l2_leaf_reg: 1, 3, 10, 30, 100; auto_class_weights: Balanced, SqrtBalanced; rsm: 0.1, 0.3, 0.5, 0.7, 0.9, 1; bootstrap_type: Bernoulli; subsample: 0.3, 0.5, 0.7, 0.8, 0.9, 1 |
| mlp | 79 | 3 | 76 | hidden: (64), (128, 64), (128, 64, 32), (32), (128), (256), (32, 32), (64, 32), (256, 128), (64, 64, 32), (256, 128, 64); alpha: 1e-06, 1e-05, 0.0001, 0.001, 0.01, 0.1; learning_rate_init: 0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03; activation: tanh; batch_size: 64, 128, 256, 512, 1024, 2048 |
| voting_ensemble | 7 | 3 | 4 | members: [4 members], [3 members], [2 members], [6 members]; weights: none, (2, 1, 1, 1), (1, 1, 2, 1), (1, 1, 1, 2) |
| stacking_ensemble | 15 | 3 | 12 | members: [4 members], [3 members], [2 members], [6 members]; final_C: 0.01, 0.1, 1, 10 |
| **total** | **2410** | **130** | **2280** | |
<!-- grids:predictor:end -->

### 4.2 How B is decided

- Each setting is ranked by mean ROC-AUC over the 4 forward folds. A gap under 0.006 (seed noise) is a tie, and the simpler setting wins.
- Changing a setting already in use needs +0.008 mean gain and better on at least 3 of 4 folds (switching rule).
- Adding an input group needs +0.02 and better on at least 3 of 4 folds (add-on rule).
- Reported beside ROC-AUC: PR-AUC, Recall@50 and Precision@50 on the weekly list, Brier score, seconds and peak memory per fit.

### 4.3 Frame studies (run first, because they change the rows)

| Study | Values | In use | Rule |
|---|---|---|---|
| Warning gap | 1, 3, 14 days, on two frame designs (R1 and all-Saturday) | 3 days | Switching rule against 3 days, on both designs. Earlier: gap 1 gave 0.7921 on its own rows (+0.0102, 4 of 4) but 0.7911 on the all-Saturday frame (+0.0008, 2 of 4); gap 14 gave 0.7685. Undecided today |
| Window | Tier 1: look-backs of 30, 45, 60, 90 days at 7 minimum days, random forest, seed 0 (180 days and longer are not testable, see below). Tier 2: 120 days, minimum days 14, and extra trees | 45 days | Switching rule against 45 days |

The building agent reports these outcomes and never changes a default by itself. Variant frames are cached under `data/cases/variants/<frame hash>/`.

**Window limit (ROUNDS step 0).** The readings start on 2025-09-08 and the earliest reference day of frame R1 is 2026-01-31, so with the 3-day gap the longest window the data can hold is 142 days (`docs/build_log/WINDOW_LIMIT.md`). The windows of 150, 180, 270 and 365 days would reach back before the first reading for the earliest weeks and are not testable: they are moved out of `window.yaml` into a commented list "not testable: readings start on 2025-09-08" (the window contest goes from 42 to 34 settings: 4 in Tier 1, 30 in Tier 2). Every gap of the gap contest (1 to 28 days) leaves the 7 required reading days, so that contest is unchanged. `tests/unit/test_window_limit.py` checks every window and gap against the earliest reference day.

<!-- grids:gap:start -->
#### 4.3a Extended frame studies (EXTENDED_GRIDS)

Warning gap 1 to 28 days on both designs, windows 14 to 120 days (150 to 365 are not testable, see the window limit above) with minimum days 3 to 21 (and extra trees). The first plan's settings are unchanged and so is the rule (switching rule against gap 3 and window 45). Each new value builds its own frame (cached under `data/cases/variants/`).

Warning gap:

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| gap_forest | 18 | 6 | 12 | gap_days: 1, 2, 3, 5, 7, 10, 14, 21, 28; design: r1, all_saturday |
| **total** | **18** | **6** | **12** | |
<!-- grids:gap:end -->

<!-- grids:window:start -->
Window:

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| window_forest | 34 | 4 | 30 | window_days: 14, 21, 30, 45, 60, 90, 120; min_days: 3, 5, 7, 10, 14, 21 |
| **total** | **34** | **4** | **30** | |
<!-- grids:window:end -->

### 4.4 Learning curve and add-on groups

| Study | Values | Rule |
|---|---|---|
| Learning curve | Train on the last 5, 9, 13, 17, 25 weeks and on all weeks (7 of 18 runs done; 11 remain) | Reported as a curve; changes no setting |
| Add-on groups, Tier 1 | Event-ID counts, drivers and apps, top 25 of the 1,033 extra inputs, performance categories, disk and SMART, battery | Add-on rule, one group at a time on B's winner |
| Add-on groups, Tier 2 | The other groups | Same |

<!-- grids:learning_curve:start -->
#### 4.4a Extended learning curve and add-on pools (EXTENDED_GRIDS)

Learning curve from the last 3 weeks to all weeks; add-on pools top 10, 15, 300 and 500 beside the first plan's 25, 50, 100 and 200 (the group list is unchanged).

Learning curve:

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| curve_forest | 12 | 6 | 6 | train_weeks: 3, 5, 7, 9, 11, 13, 15, 17, 20, 25, 30, none |
| **total** | **12** | **6** | **6** | |
<!-- grids:learning_curve:end -->

<!-- grids:addons:start -->
Add-on groups:

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| addon_forest | 58 | 14 | 44 | group: orion_storage_predictions, orion_stability_predictions, orion_slowness_predictions, remediation, disk_latency, gpu, category_scores, ledger_app_perf, ledger_app_perf_by_app, ledger_events, ledger_netadapter, ledger_perf_extra, ledger_system_events, device_detail, driver_classes, ledger_users_all, ledger_targets, driver_app_presence, profile_codes, pool_top25, pool_top50, pool_top100, pool_top200, pool_top10, pool_top15, pool_top300, pool_top500, health_smart, health_battery; with_group: False, True |
| **total** | **58** | **14** | **44** | |
<!-- grids:addons:end -->

### 4.5 Tried before on the 11e frame, rerun in Tier 2 on R1

| Candidate | Settings | Earlier result |
|---|---|---|
| Survival models | Cox (penalizer 2.0); random survival forest (200 trees, leaf 20) | Concordance 0.707 and 0.767 against 0.771 for the classifier |
| CNN on the raw daily values | channels 16, 32, 64 × kernel 3, 7 | Best 0.7311 against 0.7486 for the tree model on that frame |
| GRU on the raw daily values | hidden 16, 32, 64 × layers 1, 2 | Best 0.7228 |
| tsfresh summaries | EfficientFCParameters; false-discovery rate 0.01, 0.05, 0.10 | +0.0050, +0.0058, +0.0039; none kept |
| One model per device group | By chassis, maker, role, country | One model: 0.764 desktop, 0.680 laptop; separate: 0.756, 0.665 |

They are adopted only through the add-on or switching rule.

### 4.6 Macs

The same code runs with `group=mac` on 39,996 Macs: 14 of the 15 readings, plus event details, performance events and crashes. Tier 1: random forest, extra trees and XGBoost at the settings the Windows contest chose. Reported beside the Windows result.

### 4.7 What B saves

`results/gap/`, `window/`, `predictor/`, `learning_curve/`, `addons/`, `macs/`, `extras/`. Each has `rows.parquet` (one row per setting, fold, seed and scale), `winner.json` (setting, rule, numbers, runner-up, tie flag, full-scale rows only) and `report.md` (generated). `predictor/` and `macs/` also keep `predictions/` for the winner and the top 3.

## 5. Architecture A: detect, then fuse

A does not train a classifier on the label. Detectors learn what a normal PC looks like from healthy rows and score how unusual each row is. Fusion joins the metric score and the log score into one risk score. This answers RQ1 (log anomaly detection) and RQ2 (fusing log and metric signals).

*(Diagram in the doc: Architecture A. Explained in the text below it.)*

1. **Metric detectors.** 9 kinds (5.1) plus 7 more in 5.1a, fitted only on healthy rows of the training weeks. Row-based detectors read the 135 inputs; day-by-day detectors read the daily values of the 43-day window. No profile codes, no add-on groups.
2. **Event-log input.** Served: event-ID counts per PC (whole fleet) only. Step L0 decided it: event-ID counts per PC (whole fleet), or Drain3 templates of the raw messages (25,389 PCs, after excluding the pulls chosen by tickets; 28,426 in all) (5.2).
3. **Log detectors.** 5 kinds plus two simple rules (5.3), fitted only on healthy rows.
4. **Detector scores.** Each detector gives one score per row, higher = more unusual, using only data up to 3 days before the reference day. Validation rows are scored by detectors fitted on the training weeks. Training rows are scored out-of-fold: PCs are split into 5 groups by a hash of the PC key, and each group is scored by detectors fitted on the other four. Only the top 3 settings of each detector contest get out-of-fold scores.
5. **Fusion.** 10 ways (5.4), 11 with the MLP of 5.4a, to join the top 1, top 3 or top 5 scores of each contest (metric detectors and event-ID count detectors only). There is no no-log flag. Weights are learned only from out-of-fold training scores.
6. **Output.** One risk score per PC and day, passed to the shared end.

**Where the label is used in A, and only there:** to pick the healthy rows the detectors are fitted on, to pick the winning setting of each detector contest, and to fit the weights of the learning fusion methods.

### 5.1 Metric detectors

| Candidate | Reads | Hyperparameters and values | Tried before (older data) | Tier |
|---|---|---|---|---|
| Isolation Forest | 135 inputs | n_estimators 100, 300, 500 × max_samples 256, 0.5, auto × max_features 1.0, 0.5 | 300 trees: 0.57 to 0.59 | T1: 300 trees, max_samples 256 and auto. T2: the rest |
| PCA reconstruction error | 135 inputs, scaled | n_components 5, 10, 20; kept variance 0.8, 0.9, 0.95 | variance 0.9: 0.59 to 0.61 | T1: variance 0.9, 10 components. T2: the rest |
| Unusual-readings count | 135 inputs | Healthy percentile 80, 90, 95 (count of inputs beyond it) | 80: 0.57 to 0.61 | T1: all |
| CUSUM per PC | 43 daily values | Base days 7, 14 × k 0.25, 0.5, 1.0 × h 3, 4, 5 | base 7, k 0.5, h 4: 0.52 to 0.55 | T1: base 7, k 0.5, h 3, 4, 5. T2: the rest |
| Own-normal robust z-score | 43 daily values | Days 8 to 43 against days 1 to 7, median and MAD; threshold k 2, 3, 4; combine readings by maximum or mean of the top 3 | New as a detector | T1: all |
| EWMA control chart | 43 daily values | lambda 0.1, 0.2, 0.3 × limit L 2.5, 3.0 | New | T1: all |
| Local Outlier Factor | 135 inputs | n_neighbors 20, 35, 50; novelty on | Logs only: 0.62 to 0.64 | T2 |
| One-class SVM | 135 inputs | nu 0.01, 0.05 × gamma scale, 0.01; fitted on a 20,000-row healthy sample | New | T2 |
| Autoencoder (MLP) | 135 inputs, scaled | Bottleneck 4, 8, 16 × hidden 64, 32 × epochs 20, 50; score = reconstruction error | New | T2 |

<!-- grids:metric_detectors:start -->
#### 5.1a Extended metric detectors (EXTENDED_GRIDS)

Every parameter of 5.1 is widened (Isolation Forest trees 50 to 1000 and max_samples/max_features ranges; PCA components 2 to 80 and variance 0.5 to 0.99; unusual-readings percentile 50 to 99; CUSUM base days 5 to 28, k 0.1 to 1.5, h 2 to 8; z-score k 1.5 to 5 and four ways to combine readings; EWMA lambda 0.05 to 0.5, limit 2 to 4; LOF neighbours 5 to 100 and four distances; one-class SVM nu 0.001 to 0.5 and gamma scale, auto or 1e-4 to 0.1; autoencoder bottleneck 2 to 32, hidden 16 to 256, depth 1 to 5, epochs 5 to 100, dropout 0 to 0.5) and seven detectors are added: elliptic envelope (robust Mahalanobis), kNN distance, HBOS, COPOD, ECOD (PyOD), Half-Space Trees (project implementation: written in this project in batch form, no outside reference) and Deep SVDD (PyOD, torch). The contamination of the library does not change a score (it only sets the library's own threshold), so it is not a setting. Out-of-fold scores are written for the top 5 settings of the contest (`detectors.oof_top_n`), so that the fusion contest can read the top 5. New settings of the first plan's detectors are Tier 2; each new detector has 1 to 3 settings in Tier 1.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| iforest | 51 | 2 | 49 | n_estimators: 50, 100, 200, 300, 500, 750, 1000; max_samples: 0.25, 0.5, 0.75, 1, 64, 128, 256, 512, 1024, auto; max_features: 0.1, 0.25, 0.5, 0.75, 0.9, 1; bootstrap: True |
| pca | 17 | 2 | 15 | mode: n_components, variance; value: 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 2, 3, 5, 10, 15, 20, 30, 40, 60, 80 |
| unusual_count | 10 | 3 | 7 | percentile: 50, 60, 70, 75, 80, 85, 90, 95, 97.5, 99 |
| cusum | 216 | 3 | 213 | base_days: 5, 7, 10, 14, 21, 28; k: 0.1, 0.25, 0.5, 0.75, 1, 1.5; h: 2, 3, 4, 5, 6, 8 |
| zscore | 35 | 6 | 29 | k: 1.5, 2, 2.5, 3, 3.5, 4, 5; combine: max, mean_top3, mean_top5, mean, median |
| ewma | 64 | 6 | 58 | lambda: 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5; limit: 2, 2.5, 3, 3.5, 4; base_days: 5, 10, 14, 21 |
| lof | 23 | 0 | 23 | n_neighbors: 5, 10, 15, 20, 35, 50, 75, 100; metric: manhattan, cosine, chebyshev |
| ocsvm | 63 | 0 | 63 | nu: 0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5; gamma: 0.0001, 0.001, 0.01, 0.03, 0.1, scale, auto |
| autoencoder | 47 | 0 | 47 | bottleneck: 2, 4, 8, 16, 32; hidden: 16, 32, 64, 128, 256; epochs: 5, 10, 20, 50, 100; depth: 2, 3, 4, 5; dropout: 0.05, 0.1, 0.2, 0.3, 0.5 |
| elliptic_envelope | 7 | 3 | 4 | support_fraction: 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, none |
| knn_distance | 23 | 3 | 20 | n_neighbors: 3, 5, 10, 20, 35, 50, 100; aggregate: kth, mean; metric: euclidean, manhattan, cosine, chebyshev |
| hbos | 46 | 3 | 43 | n_bins: 5, 10, 20, 30, 50, 100; alpha: 0.01, 0.05, 0.1, 0.2, 0.3, 0.5; tol: 0.05, 0.1, 0.25, 0.5, 0.75, 0.9 |
| copod | 1 | 1 | 0 | (no parameters) |
| ecod | 1 | 1 | 0 | (no parameters) |
| half_space_trees | 155 | 3 | 152 | n_trees: 10, 25, 50, 100, 250, 500; height: 5, 8, 10, 12, 15; window: 250, 1000, 5000, 10000, 20000; size_limit: 0.02, 0.05, 0.1, 0.2, 0.3, 0.5 |
| deep_svdd | 31 | 3 | 28 | hidden: (64, 32), (128, 64), (32, 16), (64, 32, 16), (128, 64, 32); epochs: 5, 10, 20, 50, 100; dropout: 0, 0.05, 0.1, 0.2, 0.3, 0.5; use_ae: False, True |
| **total** | **790** | **39** | **751** | |
<!-- grids:metric_detectors:end -->

### 5.2 Event-log input: L0 and Drain3

- **L0 (first build step).** Read the schema of `d3_system_events` and `d3_events`, confirm the raw message files (28,426 PCs in all, 25,389 after excluding the pulls chosen by tickets), and write which source each log detector uses.
- **Drain3 templates.** Turn each raw message into a template with the changing parts replaced by a wildcard. Hyperparameters: similarity threshold 0.4, 0.5, 0.6 × tree depth 3, 4, 5; masks for GUIDs, paths, hex codes and numbers; one miner per event type. Earlier: similarity 0.4, 0.5, 0.6 gave 128, 140 and 167 templates with the same PCA score (0.699 to 0.700); depth was never varied. T1: similarity 0.5, depth 4. T2: the rest. Building templates from scratch took about 30 minutes.
- **Counts.** 7-day counts per PC and event ID (or template), up to 3 days before the reference day.
- **AG6 correction (OQ-43).** None of the text pulls is neutral with respect to tickets. Case PCs are 17.9% of the in-frame PCs with text in the three remaining pulls, against 8.7% of all frame PCs (16.2% backfill_extra, 19.8% option_a, 17.1% oct_extend; 25.7%, 27.9% and 78.1% in new_pcs, sep_incident_pull and text_pcs). In W36 to W39 about 50 to 55 points more label-1 rows than label-0 rows have text. The S0 pull plan (27 Jul to 9 Oct, 16,211 devices to pull) was built from monitored devices plus ServiceNow ticket hosts, which is where the old 16,078 comes from.

### 5.3 Log detectors

| Candidate | Reads | Hyperparameters and values | Tried before (Critical label; ticket label) | Tier |
|---|---|---|---|---|
| Count PCA | 7-day counts | n_components 5, 10, 20 | 0.70; 0.50 | T1: all |
| Count Isolation Forest | 7-day counts | n_estimators 100, 300, 500 | 0.67; 0.555 | T1: 300. T2: the rest |
| Count LOF | 7-day counts | n_neighbors 20, 35, 50 | 0.62 to 0.64; 0.52 | T1: all |
| Markov chain | Template sequence | Order 1, 2 × smoothing 0.5, 1.0 | Order 1: 0.61; 0.51 | T1: all |
| LSTM next-event (DeepLog style) | Template sequence | Embedding 16, 32 × hidden 32, 64, 128 × context 10, 20, 50 events × epochs 3, 10 × score mean surprise or share outside the top 5 = 72 settings. Fixed: Adam, learning rate 3e-3, batch 1024, 300,000 sampled windows, 7-day window, seed 42 | Best 16/32/20/3 scored 0.657 against 0.652 for the default (Critical label); the 72-setting grid took 9,649 s on 2 folds | T1: embedding 16 × hidden 32, 64 × context 10, 20 × 3 epochs × both scores = 8. T2: the other 64 |
| Simple rule: event volume | 7-day counts | none | 0.52 | T1: always |
| Simple rule: any Critical event | 7-day counts | none | 0.70 (Critical label) | T1: always |

Served log detectors are the count-based ones and the two simple rules (whole-fleet sources). The sequence detectors (Markov, LSTM, on Drain3 templates) are a separate contest, `seq_detectors`. The restricted-population check failed for every minimum number of text days (`results/eda/log_text_restricted_checks.csv`), so healthy rows are matched to case rows on the exact number of text days (`results/eda/log_text_matched.csv`, gap 0 in every week by construction); the detectors run only on those rows, labelled "restricted, matched, not served", and are never served. Event-ID counts are normal numeric inputs with no missing-flag; their availability gap stays above 2 points in 9 weeks after matching on telemetry coverage (`results/eda/log_counts_matched.csv`), so the count-detector contest scores only rows that have counts and reports a sensitivity check on all rows (`results/eda/log_counts_sensitivity.csv`).

Log detectors are scored against three labels: the R1 label (decides the contest), a Critical event 1 to 3 days later, and a device-health ticket 3 to 9 days later (both reported beside it).

<!-- grids:log_detectors:start -->
#### 5.3a Extended log detectors (EXTENDED_GRIDS)

Whole-fleet and count based, no raw text in a served path: TF-IDF of the 7-day event-ID counts with PCA, Isolation Forest or LOF, a per-event-ID rarity score, and event-rate change by robust z-score or CUSUM on the daily event counts (total or Critical level). The first plan's detectors are widened (count PCA 2 to 50 components, Isolation Forest 50 to 1000 trees, LOF 5 to 100 neighbours and four distances). The two simple rules are unchanged.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| simple_rule_volume | 1 | 1 | 0 | rule: volume |
| simple_rule_any_critical | 1 | 1 | 0 | rule: any_critical |
| count_pca | 36 | 3 | 33 | n_components: 2, 3, 5, 8, 10, 15, 20, 30, 50; groups: True; events_source: True |
| count_iforest | 36 | 1 | 35 | n_estimators: 50, 100, 200, 300, 500, 750, 1000; max_samples: 64, 128, 256, 512, auto; max_features: 0.5, 1; groups: True; events_source: True |
| count_lof | 44 | 3 | 41 | n_neighbors: 5, 10, 15, 20, 35, 50, 75, 100; metric: manhattan, cosine, chebyshev; groups: True; events_source: True |
| count_tfidf_pca | 78 | 3 | 75 | n_components: 2, 3, 5, 10, 20, 30; sublinear_tf: True, False; min_df: 1, 2, 5, 10, 20; groups: True; events_source: True |
| count_tfidf_iforest | 51 | 3 | 48 | n_estimators: 50, 100, 200, 300, 500, 1000; max_samples: 128, 256, auto; sublinear_tf: True, False; min_df: 1; groups: True; events_source: True |
| count_tfidf_lof | 54 | 3 | 51 | n_neighbors: 5, 10, 20, 35, 50, 100; metric: cosine, euclidean, manhattan; sublinear_tf: True, False; min_df: 1; groups: True; events_source: True |
| count_rarity | 40 | 2 | 38 | weight: presence, log_count; smoothing: 0.1, 0.5, 1, 5, 20; groups: True; events_source: True |
| rate_zscore | 70 | 3 | 67 | k: 1.5, 2, 2.5, 3, 3.5, 4, 5; base_days: 5, 7, 10, 14, 21; series: total, critical |
| rate_cusum | 144 | 3 | 141 | k: 0.1, 0.25, 0.5, 0.75, 1, 1.5; h: 2, 3, 4, 5, 6, 8; base_days: 7, 14; series: total, critical |
| **total** | **555** | **26** | **529** | |
<!-- grids:log_detectors:end -->

<!-- grids:seq_detectors:start -->
Sequence detectors (Markov, LSTM), restricted, matched, not served, Tier 2 only. Widened: Drain similarity 0.3 to 0.7, depth 3 to 6, Markov order 1 to 4, smoothing 0.1 to 2, LSTM embedding 8 to 128, hidden 16 to 256, context 5 to 100, epochs 1 to 20. Every new Drain setting builds its own template file (about 30 minutes each from scratch).

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| markov | 90 | 4 | 86 | order: 1, 2, 3, 4; smoothing: 0.1, 0.25, 0.5, 1, 2; drain_sim: 0.3, 0.4, 0.5, 0.6, 0.7; drain_depth: 3, 4, 5, 6 |
| lstm | 110 | 8 | 102 | embedding: 8, 16, 32, 64, 128; hidden: 16, 32, 64, 128, 256; context: 5, 10, 20, 50, 100; epochs: 1, 3, 5, 10, 20; score: mean_surprise, share_outside_top5; drain_sim: 0.3, 0.4, 0.5, 0.6, 0.7; drain_depth: 3, 4, 5, 6 |
| **total** | **200** | **12** | **188** | |
<!-- grids:seq_detectors:end -->

### 5.4 Fusion

| Method | Hyperparameters and values | Learns from the label | Tier |
|---|---|---|---|
| Equal-weight average | none | no | T1 |
| Maximum | none | no | T1 |
| Geometric mean | none | no | T1 |
| Noisy-OR | none | no | T1 |
| Rank average (Borda) | none | no | T1 |
| Weighted rank average | Weight on the log score 0.0 to 1.0 in steps of 0.1, picked on training weeks | yes | T1 |
| Calibrated average | Platt or isotonic on each score, then the average | yes | T1 |
| Logistic regression on the scores | C 0.01, 0.1, 1, 10 × with or without a log-by-metric term | yes | T1 |
| Gradient boosting on the scores | depth 2, 3 × trees 100, 200 × learning rate 0.05, 0.1 | yes | T2 |
| Stacking | Logistic regression over the out-of-fold scores of every detector | yes | T2 |

Inputs: top 1 or top 3 of each served detector contest (metric detectors; log detectors = event-ID counts and simple rules). A missing score is skipped by the methods without weights and counts as the median percentile in the learning methods. No flag or population is built from the availability of log data (AG6 decision 2); one population is reported, all R1 rows. Earlier, on older data, early fusion added +0.006 and late fusion (mean rank) +0.008 over metrics alone, both below the +0.02 rule.

<!-- grids:fusion:start -->
#### 5.4a Extended fusion (EXTENDED_GRIDS)

Inputs can now be the top 5 of each contest (`top5`; so max and mean of the top-k scores for k = 1, 3, 5 are the maximum and the average with top1, top3 and top5 inputs). Logistic regression C 0.001 to 100 with an L1 penalty option, gradient boosting depth 1 to 5, 50 to 400 trees, learning rate 0.01 to 0.2 with subsample and leaf size, calibrated average with Platt, isotonic, logit, beta or histogram, the weight step of the weighted rank average, stacking cross-validation folds and C sets, and a small MLP fuser. New settings of the first plan's methods are Tier 2; the MLP has 3 settings in Tier 1.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| average | 3 | 2 | 1 | inputs: top1, top3, top5 |
| maximum | 3 | 2 | 1 | inputs: top1, top3, top5 |
| geometric_mean | 3 | 2 | 1 | inputs: top1, top3, top5 |
| noisy_or | 3 | 2 | 1 | inputs: top1, top3, top5 |
| rank_average | 3 | 2 | 1 | inputs: top1, top3, top5 |
| weighted_rank_average | 15 | 2 | 13 | inputs: top1, top3, top5; weight_step: 0.02, 0.05, 0.25, 0.5 |
| calibrated_average | 15 | 4 | 11 | inputs: top1, top3, top5; calibrator: platt, isotonic, logit, beta, histogram |
| logistic | 108 | 16 | 92 | inputs: top1, top3, top5; C: 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100; interaction: False, True; penalty: l1 |
| gradient_boosting | 338 | 0 | 338 | inputs: top1, top3, top5; max_depth: 1, 2, 3, 4, 5; n_estimators: 25, 50, 100, 200, 400, 800; learning_rate: 0.01, 0.03, 0.05, 0.1, 0.2; subsample: 0.5, 0.6, 0.7, 0.8, 0.9, 1; min_samples_leaf: 1, 5, 10, 20, 50 |
| stacking | 7 | 0 | 7 | inputs: top3; cv: 3, 5, 10; Cs: (0.01, 0.1, 1, 10), (0.001, 0.01, 0.1, 1, 10, 100) |
| mlp | 90 | 3 | 87 | inputs: top3, top1, top5; hidden: (8), (16, 8), (4), (16), (8, 4), (32, 16); alpha: 1e-05, 0.0001, 0.001, 0.01, 0.1; interaction: False |
| **total** | **588** | **35** | **553** | |
<!-- grids:fusion:end -->

### 5.5 How A is decided and what it saves

- **Detectors:** mean ROC-AUC over the 4 forward folds on the R1 label; a gap under 0.006 is a tie and the simpler setting wins. Reported beside it: PR-AUC, precision at the top 5%, alerts per 1,000 PCs per day at the top-5% and best-F1 thresholds, NAB score (three profiles), lead time in days.
- **Fusion:** better than the best single detector only if +0.02 mean ROC-AUC and better on 3 of 4 folds.
- **Saved:** `results/metric_detectors/`, `log_detectors/`, `fusion/` (rows, winner, report, predictions), the scores in `data/features/detector_scores/` (one folder per detector and setting, one file per fold), and the fusion weights.
- **Reasons shown with an alert from A:** which detectors fired, and which readings were beyond the 80th percentile of healthy PCs. This is new code, because the Shapley code needs a classifier.

## 6. Architecture A+B: mixed

A+B is B with A's detector scores as extra input columns. There is no fusion step. It answers: do the detectors add anything to the direct model?

*(Diagram in the doc: Architecture A+B. Explained in the text below it.)*

1. **Join on PC key and reference day.** B's 135 inputs plus the detector scores, in two sets: top 1 of each contest (2 columns) or top 3 of each contest (6 columns), with no availability flag. Training rows carry out-of-fold scores; validation rows carry scores from detectors fitted on the training weeks.
2. **Test.** B's winning setting is fitted with and without each score set on the 4 forward folds at full scale. A set passes only with +0.02 mean ROC-AUC and better on 3 of 4 folds.
3. **Passed: rerun B's finalists** with the better set at full scale; the best 3 get seeds 1 and 2; A+B's own setting is chosen by the tie and switching rules. **Failed:** A+B is reported as not adopted, with its numbers.
4. **Output.** One probability per PC and day.

- **Algorithms and hyperparameters:** B's families and grids (4.1, 4.1a), limited to B's finalists.
- **Reported on one population:** all R1 rows (AG6 decision 2).
- **Reasons:** Shapley value per input, the detector scores included.
- **Saved:** `results/a_plus_b/` with the test and the finalist rerun as two parts of `rows.parquet`, plus `winner.json`, `report.md` and `predictions/`.

## 7. After the risk score: the same for all three

*(Diagram in the doc: After the risk score. Explained in the text below it.)*

### 7.1 Calibration

Fitted on training weeks only. Methods: none, Platt, logit, beta, histogram (10 equal-mass bins), isotonic, cross-validated sigmoid, cross-validated isotonic. Measure: Brier score. The simpler method wins within 0.01. In use: logit (Brier 0.0192 against 0.0211 raw, v6 folds).

<!-- grids:calibration:start -->
#### 7.1a Extended calibration (EXTENDED_GRIDS)

Added: temperature scaling (one parameter T fitted on the log loss; 3 settings in Tier 1), an L2 penalty option C for Platt, logit and beta, 5 to 50 bins for histogram binning, and 3 or 10 inner folds for the cross-validated methods. The first plan's 8 methods are unchanged; the simpler method still wins within 0.01.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| none | 1 | 1 | 0 | method: none |
| platt | 7 | 1 | 6 | method: platt; C: 0.001, 0.01, 0.1, 1, 10, 100 |
| logit | 7 | 1 | 6 | method: logit; C: 0.001, 0.01, 0.1, 1, 10, 100 |
| beta | 7 | 1 | 6 | method: beta; C: 0.001, 0.01, 0.1, 1, 10, 100 |
| histogram | 7 | 1 | 6 | method: histogram; bins: 5, 8, 15, 20, 30, 50 |
| isotonic | 1 | 1 | 0 | method: isotonic |
| cv_sigmoid | 3 | 1 | 2 | method: cv_sigmoid; inner_folds: 3, 10 |
| cv_isotonic | 3 | 1 | 2 | method: cv_isotonic; inner_folds: 3, 10 |
| temperature | 5 | 3 | 2 | method: temperature; bounds: (0.05, 20), (0.2, 5), (0.5, 2), (0.01, 50), (0.1, 10) |
| **total** | **41** | **11** | **30** | |
<!-- grids:calibration:end -->

### 7.2 Tiers and the weekly list

- **In use:** a weekly list of 50 PCs on Mondays, 14-day horizon, High = top 10, Elevated = next 40. PCs with a ticket in the last 14 days are left out as known problems.
- **Compared, no training:** 18 list designs = daily or weekly × 50, 100 or 500 PCs × 7, 14 or 30 days, scored with Recall@k and Precision@k. The design in use stays unless you change it.

<!-- grids:lists:start -->
#### 7.2a Extended list designs (EXTENDED_GRIDS)

Added sizes 10, 25, 200 and 1000 (daily or weekly, 7, 14 or 30 days): 24 designs in Tier 2 beside the 18 of the first plan. The design in use stays.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| list_daily_50_7d | 1 | 1 | 0 | cadence: daily; size: 50; horizon: 7 |
| list_daily_50_14d | 1 | 1 | 0 | cadence: daily; size: 50; horizon: 14 |
| list_daily_50_30d | 1 | 1 | 0 | cadence: daily; size: 50; horizon: 30 |
| list_daily_100_7d | 1 | 1 | 0 | cadence: daily; size: 100; horizon: 7 |
| list_daily_100_14d | 1 | 1 | 0 | cadence: daily; size: 100; horizon: 14 |
| list_daily_100_30d | 1 | 1 | 0 | cadence: daily; size: 100; horizon: 30 |
| list_daily_500_7d | 1 | 1 | 0 | cadence: daily; size: 500; horizon: 7 |
| list_daily_500_14d | 1 | 1 | 0 | cadence: daily; size: 500; horizon: 14 |
| list_daily_500_30d | 1 | 1 | 0 | cadence: daily; size: 500; horizon: 30 |
| list_weekly_50_7d | 1 | 1 | 0 | cadence: weekly; size: 50; horizon: 7 |
| list_weekly_50_14d | 1 | 1 | 0 | cadence: weekly; size: 50; horizon: 14 |
| list_weekly_50_30d | 1 | 1 | 0 | cadence: weekly; size: 50; horizon: 30 |
| list_weekly_100_7d | 1 | 1 | 0 | cadence: weekly; size: 100; horizon: 7 |
| list_weekly_100_14d | 1 | 1 | 0 | cadence: weekly; size: 100; horizon: 14 |
| list_weekly_100_30d | 1 | 1 | 0 | cadence: weekly; size: 100; horizon: 30 |
| list_weekly_500_7d | 1 | 1 | 0 | cadence: weekly; size: 500; horizon: 7 |
| list_weekly_500_14d | 1 | 1 | 0 | cadence: weekly; size: 500; horizon: 14 |
| list_weekly_500_30d | 1 | 1 | 0 | cadence: weekly; size: 500; horizon: 30 |
| list_daily_10_7d | 1 | 0 | 1 | cadence: daily; size: 10; horizon: 7 |
| list_daily_10_14d | 1 | 0 | 1 | cadence: daily; size: 10; horizon: 14 |
| list_daily_10_30d | 1 | 0 | 1 | cadence: daily; size: 10; horizon: 30 |
| list_daily_25_7d | 1 | 0 | 1 | cadence: daily; size: 25; horizon: 7 |
| list_daily_25_14d | 1 | 0 | 1 | cadence: daily; size: 25; horizon: 14 |
| list_daily_25_30d | 1 | 0 | 1 | cadence: daily; size: 25; horizon: 30 |
| list_daily_200_7d | 1 | 0 | 1 | cadence: daily; size: 200; horizon: 7 |
| list_daily_200_14d | 1 | 0 | 1 | cadence: daily; size: 200; horizon: 14 |
| list_daily_200_30d | 1 | 0 | 1 | cadence: daily; size: 200; horizon: 30 |
| list_daily_1000_7d | 1 | 0 | 1 | cadence: daily; size: 1000; horizon: 7 |
| list_daily_1000_14d | 1 | 0 | 1 | cadence: daily; size: 1000; horizon: 14 |
| list_daily_1000_30d | 1 | 0 | 1 | cadence: daily; size: 1000; horizon: 30 |
| list_weekly_10_7d | 1 | 0 | 1 | cadence: weekly; size: 10; horizon: 7 |
| list_weekly_10_14d | 1 | 0 | 1 | cadence: weekly; size: 10; horizon: 14 |
| list_weekly_10_30d | 1 | 0 | 1 | cadence: weekly; size: 10; horizon: 30 |
| list_weekly_25_7d | 1 | 0 | 1 | cadence: weekly; size: 25; horizon: 7 |
| list_weekly_25_14d | 1 | 0 | 1 | cadence: weekly; size: 25; horizon: 14 |
| list_weekly_25_30d | 1 | 0 | 1 | cadence: weekly; size: 25; horizon: 30 |
| list_weekly_200_7d | 1 | 0 | 1 | cadence: weekly; size: 200; horizon: 7 |
| list_weekly_200_14d | 1 | 0 | 1 | cadence: weekly; size: 200; horizon: 14 |
| list_weekly_200_30d | 1 | 0 | 1 | cadence: weekly; size: 200; horizon: 30 |
| list_weekly_1000_7d | 1 | 0 | 1 | cadence: weekly; size: 1000; horizon: 7 |
| list_weekly_1000_14d | 1 | 0 | 1 | cadence: weekly; size: 1000; horizon: 14 |
| list_weekly_1000_30d | 1 | 0 | 1 | cadence: weekly; size: 1000; horizon: 30 |
| **total** | **42** | **18** | **24** | |
<!-- grids:lists:end -->

### 7.3 Reasons for each alert

- B and A+B: Shapley value per input (which readings pushed the risk up).
- A: which detectors fired and which readings were beyond the healthy 80th percentile.
- All: the matched knowledge-graph pattern, the likely issue, the likely fix, similar past tickets and a suggested action (section 9).

### 7.4 Measures

| For | Measures |
|---|---|
| Metric and log detectors | ROC-AUC, PR-AUC, precision at the top 5%, macro and micro F1 with a confusion matrix at the best-F1 threshold, NAB score (three profiles), false alarms per 1,000 PCs per day, lead time |
| B, A, A+B | The same, plus Recall@50 and Precision@50 on the weekly list, the confusion matrix of the High and Elevated tiers, and Brier score |
| Label classifier, fix classifier, issue-type head | Macro and micro F1, confusion matrix, top-1 and top-3 accuracy, ROC-AUC for the label |
| Knowledge graph | Top-1 and top-3 accuracy, macro and micro F1, confusion matrix, Recall@k and Precision@k of retrieved cases, blast-radius test |
| Vector database and duplicate groups | Recall@1, 3, 5, Precision@3, MRR; Recall@10 against exact search and query time; pair precision, recall, F1 and purity |

- **NAB score.** No code exists, so the scorer is written from the published method: a scaled sigmoid reward for the earliest detection inside each anomaly window, a penalty for each detection outside, three profiles (standard, reward low false positives, reward low false negatives), normalised between a detector that never fires and a perfect one. Anomaly window = the 14 days before a linked Orion-related ticket. Streams = the daily score series of every case PC and of the healthy sample in the fold. Threshold chosen on training weeks only.
- **False alarms per day.** Alerts on PC-days with no Orion-related ticket in the next 14 days, per 1,000 PCs per day, at three operating points: top 5%, best F1, and the weekly list of 50 (about 7 a day in the v6 design).

### 7.5 Significance

95% intervals from 500 bootstrap resamples per fold; DeLong p-values for paired ROC-AUC differences; three seeds for every winner.

### 7.6 Choosing the served architecture (decision 9)

- B is served unless a rule below says otherwise.
- A+B replaces B if it passes the add-on rule: +0.02 mean ROC-AUC and better on 3 of 4 folds.
- A replaces the current choice only if it passes the switching rule: +0.008 and better on 3 of 4 folds.
- PR-AUC, Recall@50 and Precision@50 are reported beside it. If they order the three differently, the report says so; the rule does not change.
- A is reported in full whatever happens, because RQ1 and RQ2 are answered by its detectors and fusion.
- A small contest named `variants` applies the rule from the saved predictions, with no training.

### 7.7 Freeze, locked test, live check, serving

1. **Freeze (gate G6).** A, B and A+B are each fitted on all R1 rows of W05 to W39 with the chosen settings and hashed. The freeze marker unlocks W40 to W43.
2. **Locked test and live check.** Each architecture is scored once on W40 to W41 and once on W42 to W43. Nothing is chosen on them. The rows are built by `ew.cases.locked.build` with the same window (45 days), gap (3), minimum days (7), label rule, healthy sampling (50 per case, weight 1/rate) and measures as a validation fold, with these differences (STEP 3C, `docs/build_log/LOCKED_BUILD_CHECK.md`): every clean PC of the population gets a row (R1 gives rows only to the clean PCs outside its test pool); a clean PC's day is drawn uniformly over the set's days (R1: from the days of the positives); one row per PC and set (R1: one per PC over the five v6 weeks); no 28 Sep ticket cutoff and telemetry to 21 Oct; W43 has 3 reference days (19 to 21 Oct); the larger pool of clean PCs gives a lower sampling rate and so higher weights. No reference day has an incomplete label window (the label is a ticket on the reference day itself) and no training row has a label window that reaches W40.
3. **Serving.** The served architecture scores the fleet every day and feeds the weekly list, the API and the dashboard. There is no human-feedback stage.
4. **Report (gate G7).** Every table and figure is built from saved result rows; no number is typed by hand.

## 8. Ticket side

The ticket side reads ticket text and fields and helps the desk with tickets that already exist. It sits behind the risk score and never changes it. It covers the proposal's "grouping incidents with a vector database".

*(Diagram in the doc: Ticket side. Explained in the text below it.)*

### 8.1 Label classifier (second opinion on the keyword rules)

- **Data:** text of 15,000 tickets from W35 to W39; splits by unseen ticket templates. Scored once on W40 to W41 (25,762 tickets in the v5 run) after the choice.
- **Decided by:** ROC-AUC on unseen templates. Reported: macro and micro F1, confusion matrix.

| Family | Hyperparameters and values |
|---|---|
| Logistic regression | C 0.3, 1, 3, 10, 30 × class_weight none, balanced |
| Linear SVM | C 0.1, 0.3, 1, 3 |
| SGD | loss log, modified_huber × alpha 1e-5, 1e-4, 1e-3 |
| Multinomial naive Bayes | alpha 0.01, 0.1, 0.3, 1 |
| Complement naive Bayes | alpha 0.1, 0.3, 1 |
| Ridge classifier | alpha 0.3, 1, 3 |
| Passive aggressive | C 0.01, 0.03, 0.1 |
| Every family above, with TF-IDF | ngram_range (1,1), (1,2) × min_df 1, 3 × sublinear_tf on, off = 33 settings × 8 = 264 runs |
| Sentence embeddings + logistic regression | all-MiniLM-L6-v2 (384 numbers); C 0.1, 1, 10 |

Earlier winner: ridge, alpha 3.0, min_df 3, (1,1), sublinear: ROC-AUC 0.9849 on W40 to W41 (0.9653 on unseen templates). All Tier 1.

<!-- grids:label_classifier:start -->
#### 8.1a Extended label classifier (EXTENDED_GRIDS)

The TF-IDF settings are now settings of their own: n-gram (1,1) to (2,3), min_df 1 to 10, max_features 10,000 to 200,000, sublinear tf; each family's own parameters are widened (C 0.01 to 300, alpha 1e-6 to 30) and LightGBM on the TF-IDF matrix is added (3 settings in Tier 1). The first plan's 264 TF-IDF runs and the 3 embedding settings are unchanged.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| ridge | 109 | 24 | 85 | alpha: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| multinomial_nb | 109 | 32 | 77 | alpha: 0.001, 0.003, 0.01, 0.1, 0.3, 1, 3, 10; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| complement_nb | 101 | 24 | 77 | alpha: 0.001, 0.01, 0.1, 0.3, 1, 3, 10; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| logistic_regression | 205 | 80 | 125 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300; class_weight: none, balanced; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| linear_svm | 109 | 32 | 77 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| sgd | 285 | 48 | 237 | loss: log_loss, modified_huber, hinge, squared_hinge; alpha: 1e-06, 3e-06, 1e-05, 3e-05, 0.0001, 0.0003, 0.001, 0.003, 0.01; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| passive_aggressive | 101 | 24 | 77 | C: 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1; ngram_range: (1, 1), (1, 2), (1, 3), (2, 2), (2, 3); min_df: 1, 2, 3, 5, 10; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| minilm_logistic | 9 | 3 | 6 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 |
| lightgbm | 82 | 3 | 79 | ngram_range: (1, 2), (1, 1), (1, 3); min_df: 1, 3, 5, 10; sublinear_tf: True; n_estimators: 100, 200, 400, 800; learning_rate: 0.03, 0.05, 0.1, 0.2; num_leaves: 15, 31, 63, 127; max_features: 10000, 100000; min_child_samples: 5, 50, 100; colsample_bytree: 0.3, 0.6 |
| **total** | **1110** | **270** | **840** | |
<!-- grids:label_classifier:end -->

### 8.2 Fix classifier (likely fix of a ticket)

- **Data:** tickets with a known fix before the validation week (191,789 in the v5.3 run); forward by week; W40 to W41 once (83,579 in the v5.3 run). 11 to 12 fix classes; classes under 15 cases merged.
- **Decided by:** macro-F1 with a top-3 floor (the rule used so far). Reported: top-1 and top-3 accuracy, confusion matrix.

| Candidate | Hyperparameters and values | Tier |
|---|---|---|
| Always the most common fix (reference) | none | T1 |
| Text logistic regression | C 1, 3, 10, 30 × class_weight none, balanced | T1 |
| Ridge | alpha 0.3, 1, 3 | T1 |
| Linear SVM | C 0.1, 0.3, 1 | T1 |
| Nearest past tickets by embedding | k 1, 3, 5, 10, 20, 40 × weighting uniform, by similarity | T1 |
| Hybrid of text and telemetry similarity | alpha 0.5, 0.7, 0.9 | T1 |
| The rest of the 1,933-setting v4 study (built in STEP 3B: 8.2a) | 15 similarity measures, 24 telemetry and 11 text classifier configurations (the plan said 26, OQ-83), stacking, prior blends 0.2, 0.4, 0.6 | T2 |

Earlier (v5.3): macro-F1 0.5565, top-1 0.7653, top-3 0.9418, against top-1 0.3978 for always "auto-cleared or monitoring".

<!-- grids:fix_classifier:start -->
#### 8.2a Extended fix classifier (EXTENDED_GRIDS)

The same widening: C, alpha, TF-IDF n-gram/min_df/sublinear/max_features as settings, k 2 to 50 for the nearest tickets, hybrid alpha 0.1 to 0.95 and k 3 to 50; and three families added (SGD, complement naive Bayes, LightGBM on TF-IDF). STEP 3B added the Tier 2 study of 1,933 settings named in 8.2: the union of the earlier root-cause study files (v4 and v5 ran the same grid; v6 ran no fix study) with duplicates removed, 1,729 distinct settings, 1,727 of them new, as the candidates tel_*, *_device, text_cosine_knn, hybrid_tfidf_telemetry, late_fusion, early_fusion and stacking (OQ-83: the plan's 26 classifiers are 24 telemetry and 11 text configurations in the files). Each setting is marked with its versions in docs/build_log/FIX_GRID_UNION.csv and by `origin` on its grid block; the old results are in docs/build_log/FIX_EARLIER_RESULTS.md (older data). The device-scope candidates (suffix _device) have their own families and never win the contest; their best setting is `device_scope` in winner.json.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| most_common_fix | 1 | 1 | 0 | (no parameters) |
| text_logistic | 48 | 8 | 40 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300; class_weight: none, balanced; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 3, 5; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| text_ridge | 30 | 3 | 27 | alpha: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 3, 5; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| text_linear_svm | 29 | 3 | 26 | C: 0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 3, 5; sublinear_tf: True, False; max_features: 10000, 100000, 200000 |
| nearest_tickets | 22 | 12 | 10 | k: 1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50; weighting: uniform, similarity |
| hybrid_text_telemetry | 22 | 3 | 19 | alpha: 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95; weighting: similarity; k: 3, 5, 20, 50 |
| text_sgd | 60 | 3 | 57 | loss: modified_huber, log_loss, hinge; alpha: 1e-06, 1e-05, 3e-05, 0.0001, 0.0003, 0.001, 0.01; class_weight: none, balanced; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 3, 5; sublinear_tf: True, False |
| text_complement_nb | 29 | 3 | 26 | alpha: 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 3, 5; sublinear_tf: True, False |
| text_lightgbm | 51 | 3 | 48 | n_estimators: 100, 200, 400, 800; learning_rate: 0.03, 0.05, 0.1, 0.2; num_leaves: 15, 31, 63; min_child_samples: 5, 50, 100 |
| tel_similarity_knn | 720 | 0 | 720 | sim: jaccard, euclidean, manhattan, cosine, pca, importance, nca, rf; pct: 80, 90, 95; k: 1, 3, 5, 10, 20, 40; weighting: uniform, similarity; prior_blend: 0, 0.2, 0.4, 0.6; n: 10, 20, 30, 40; leaf: 1, 5, 20 |
| tel_class_prior | 1 | 0 | 1 | (no parameters) |
| tel_gaussian_nb | 4 | 0 | 4 | prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_logistic | 24 | 0 | 24 | C: 0.1, 1, 10; class_weight: none, balanced; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_random_forest | 32 | 0 | 32 | min_samples_leaf: 1, 5; class_weight: balanced, none; max_depth: 10, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_extra_trees | 16 | 0 | 16 | min_samples_leaf: 1, 5; class_weight: balanced, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_hist_gb | 16 | 0 | 16 | learning_rate: 0.05, 0.1; max_depth: 3, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_similarity_knn_device | 720 | 0 | 720 | sim: jaccard, euclidean, manhattan, cosine, pca, importance, nca, rf; pct: 80, 90, 95; k: 1, 3, 5, 10, 20, 40; weighting: uniform, similarity; prior_blend: 0, 0.2, 0.4, 0.6; n: 10, 20, 30, 40; leaf: 1, 5, 20 |
| tel_class_prior_device | 1 | 0 | 1 | (no parameters) |
| tel_gaussian_nb_device | 4 | 0 | 4 | prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_logistic_device | 24 | 0 | 24 | C: 0.1, 1, 10; class_weight: none, balanced; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_random_forest_device | 32 | 0 | 32 | min_samples_leaf: 1, 5; class_weight: balanced, none; max_depth: 10, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_extra_trees_device | 16 | 0 | 16 | min_samples_leaf: 1, 5; class_weight: balanced, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_hist_gb_device | 16 | 0 | 16 | learning_rate: 0.05, 0.1; max_depth: 3, none; prior_blend: 0, 0.2, 0.4, 0.6 |
| text_cosine_knn | 12 | 0 | 12 | k: 1, 3, 5, 10, 20, 40; weighting: uniform, similarity |
| hybrid_tfidf_telemetry | 66 | 0 | 66 | sim: cosine, importance, rf; alpha: 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1; k: 10, 20; leaf: 5 |
| late_fusion | 9 | 0 | 9 | w: 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9 |
| early_fusion | 4 | 0 | 4 | dims: 50, 100 |
| stacking | 1 | 0 | 1 | (no parameters) |
| tel_similarity_knn_device_extra | 220 | 0 | 220 | sim: nca, manhattan, importance, rf; n: 10, 30; k: 3, 10, 20; weighting: uniform, similarity; feature_set: base, base_all_extra, extra_only, base_performance_categories, base_system_event_log, base_disk_hygiene_smart, base_battery, base_driver_errors, base_application_performance, base_top_processes, base_wifi; prior_blend: 0, 0.2, 0.4, 0.6; leaf: 5 |
| tel_class_prior_device_extra | 1 | 0 | 1 | (no parameters) |
| tel_logistic_device_extra | 44 | 0 | 44 | C: 0.1; class_weight: balanced; feature_set: base, base_all_extra, extra_only, base_performance_categories, base_system_event_log, base_disk_hygiene_smart, base_battery, base_driver_errors, base_application_performance, base_top_processes, base_wifi; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_random_forest_device_extra | 44 | 0 | 44 | min_samples_leaf: 5; class_weight: balanced; max_depth: none; feature_set: base, base_all_extra, extra_only, base_performance_categories, base_system_event_log, base_disk_hygiene_smart, base_battery, base_driver_errors, base_application_performance, base_top_processes, base_wifi; prior_blend: 0, 0.2, 0.4, 0.6 |
| tel_hist_gb_device_extra | 44 | 0 | 44 | learning_rate: 0.05; max_depth: 3; feature_set: base, base_all_extra, extra_only, base_performance_categories, base_system_event_log, base_disk_hygiene_smart, base_battery, base_driver_errors, base_application_performance, base_top_processes, base_wifi; prior_blend: 0, 0.2, 0.4, 0.6 |
| **total** | **2363** | **39** | **2324** | |
<!-- grids:fix_classifier:end -->

### 8.3 Issue-type head (what kind of problem an alerted PC has)

- **Data:** the 135 inputs of the case rows and their issue type (5 classes with cases).
- **Candidates:** random forest (400 trees, leaf 5, class_weight balanced) and logistic regression (C 0.1, 1, 10, balanced). Both Tier 1.
- **Decided by:** macro-F1 (a choice of this plan). Reported: confusion matrix. The head exists (`models/issue_type.py`) but has no saved score on R1.

### 8.4 Vector database

- **Embedding:** all-MiniLM-L6-v2, 384 numbers, CPU, normalised, stored as float16. Text = short description + ". " + the first 300 characters of the description. It is the only sentence model on the machine.
- **Reuse:** the 669,597 saved embeddings (tickets of 26 Aug to 10 Oct) are looked up by ticket number. Only the missing tickets of W35 to W43 and the linked device-health tickets of W05 to W39 are embedded. The smoke run times the embedding speed first.
- **Store:** embedded Qdrant (no server), collection `tickets`, cosine distance. The folder is missing on disk and is rebuilt.

| Study | Values | Decided by | Tier |
|---|---|---|---|
| Qdrant index | HNSW m 8, 16, 32 × ef_construct 64, 128, 256 × quantization none, scalar int8; search ef 32, 64, 128; plus the defaults | Recall@10 against exact cosine first, then p95 query time and size on disk | T1: m 16, 32 × ef_construct 128, 256 × none, plus defaults. T2: the rest |

Index-study caveat (AG6, OQ-48): embedded Qdrant keeps the HNSW and quantization settings but searches exactly, so in this environment every setting has Recall@10 = 1.0 and the study cannot separate the settings; it needs a Qdrant server.
| Similar-ticket retrieval | Embeddings, TF-IDF cosine, a random past ticket; 5,000 queries a week on W36 to W39 | Embeddings adopted only if they beat TF-IDF on both MRR and Precision@3 | T1 |

Earlier (older data, W36 and W37): embeddings Recall@1 0.762 and 0.809, TF-IDF 0.755 and 0.803, random 0.211 and 0.228. TF-IDF was kept because embeddings did not beat it on both measures.

<!-- grids:retrieval:start -->
#### 8.4a Extended retrieval (EXTENDED_GRIDS)

TF-IDF n-gram (1,1) to (1,3), min_df 1 to 5, sublinear, max_features; retrieved neighbours 5 to 50; a similarity cut-off of 0.50 to 0.95 in steps of 0.05 for TF-IDF and for embeddings. A second sentence-embedding model was not added (OQ-68). The adoption rule compares the best setting of each method.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| random_past_ticket | 1 | 1 | 0 | method: random |
| tfidf_cosine | 34 | 1 | 33 | method: tfidf; ngram_range: (1, 1), (1, 2), (1, 3); min_df: 1, 2, 5; sublinear_tf: True, False; max_features: 50000, 100000; top_k: 10, 20, 50; min_similarity: 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95 |
| embedding_cosine | 14 | 1 | 13 | method: embeddings; top_k: 10, 20, 50; min_similarity: 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95 |
| **total** | **49** | **3** | **46** | |
<!-- grids:retrieval:end -->

### 8.5 Duplicate groups

Leader clustering in time order: a ticket joins the most similar open group opened inside the window if cosine similarity reaches the threshold; otherwise it starts a new group. Truth = ServiceNow parent and problem links (4,082 to 10,622 pairs a week), plus your hand check of 50 groups.

| Setting | Values | Tried before | Tier |
|---|---|---|---|
| Cosine threshold | 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.975 | 0.80 best on W35 to W36: F1 0.608, recall 0.453, purity 0.922 | T1: all |
| Window | 1, 3, 7 days | No change in F1 | T1: all |
| Templated-text cut | 10, 20, 50 tickets | F1 0.508, 0.531, 0.564 | T1: all |
| Same assignment group, same CI class | each on or off | Both on in B5 | T1: all four |
| Other methods | Average-link clustering in a 3-day window; connected components over a k-nearest-neighbour graph (k 5, 10) | New | T2 |

Decided by pair F1 against the parent and problem links. Reported: pair precision and recall, root-cause purity against chance, share of tickets grouped, group size (median and 95th percentile), triage steps saved.

<!-- grids:duplicates:start -->
#### 8.5a Extended duplicate groups (EXTENDED_GRIDS)

Cosine threshold 0.50 and 0.55 added to the 9 of the first plan (0.60 to 0.975) for every method; average-link and the k-nearest-neighbour graph (k 3 to 50) cross the thresholds 0.50 to 0.975. All new settings are Tier 2.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| leader | 396 | 324 | 72 | threshold: 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975; window_days: 1, 3, 7; template_cut: 10, 20, 50; same_group: True, False; same_ci: True, False |
| average_link | 11 | 0 | 11 | threshold: 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975; window_days: 3; template_cut: 20; same_group: True; same_ci: True |
| knn_graph | 88 | 0 | 88 | k: 3, 5, 7, 10, 15, 20, 30, 50; threshold: 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975; window_days: 3; template_cut: 20; same_group: True; same_ci: True |
| **total** | **495** | **324** | **171** | |
<!-- grids:duplicates:end -->

### 8.6 Ticket helper

For one ticket: the three most similar past tickets, its duplicate group, the likely issue, the likely fix and the knowledge-graph explanation. The earlier 16 ways of fusing ticket text with telemetry risk for triage are Tier 2 (text alone tied for first); they are the contest `ticket_triage` (8.6a, STEP 3B).

<!-- grids:ticket_triage:start -->
#### 8.6a Triage fusions of the ticket helper (STEP 3B)

The earlier 16 ways of fusing the ticket-text score with the telemetry risk for triage (`_archive/old_src/orion_ew/ticketside/fusion.py`, `candidates()`), each a setting of the contest `ticket_triage`, all Tier 2, reference text only. Scored by ROC-AUC of "the ticket was fixed by hardware" on the tickets of the validation week; inputs are the winners of the label-classifier contest (text) and of the predictor contest (telemetry risk), so the contest runs in R4 only. The 21-point weight curve and the 5 x 5 device-grouped folds of the earlier study are not part of it (docs/build_log/STEP3B_item2_notes.md).

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| single_signal | 2 | 0 | 2 | method: text_only, telemetry_only |
| rule | 3 | 0 | 3 | rule: maximum, geometric_mean, noisy_or |
| weighted_average | 5 | 0 | 5 | weights: equal_weights, auc_proportional, logreg_coefficient, plan_average, grid_search |
| rank_average | 1 | 0 | 1 | ranks: borda |
| calibrated_average | 2 | 0 | 2 | calibrator: platt, isotonic |
| stacking | 3 | 0 | 3 | meta: logistic, logistic_interaction, gradient_boosting |
| **total** | **16** | **0** | **16** | |
<!-- grids:ticket_triage:end -->

## 9. Knowledge graph (RQ3)

**What it is.** One graph of the things the project already knows: each PC, what it is (hardware model, OS), what it has (drivers, apps), what it logged (log templates), what it showed before a ticket (symptoms), and each ticket's issue type and fix. Telemetry numbers stay in tables; the graph holds only things that can be named, counted and linked.

**What it is for.** Two questions about an alerted PC: (1) what is the likely issue and the usual fix? (2) which other PCs share the cause (the blast radius)? It explains an alert and answers RQ3. It never changes a risk score.

*(Diagram in the doc: Knowledge graph: node types and relations. Explained in the text below it.)*

### 9.1 Node types

| Node | Key | Built from | Kept on the node | Earlier count (10 Oct build, older data) |
|---|---|---|---|---|
| PC | Salted PC key | Registry | Group, chassis | 12,719 |
| Hardware model | Make and model | Registry | — | 213 |
| Operating system | OS name and build | Registry and device_daily_detail | — | 14 |
| Driver at a version | Driver name @ version | Drivers table | — | 6,465 |
| App at a version | App name @ version | Installed applications table | — | 43,004 |
| Log template | Drain3 template id | Raw event messages (25,389 PCs) | Template text with wildcards | 120 |
| Ticket | Ticket number | Case tickets of the fold's training weeks | Opened day, issue type, fix class, title cut to 140 characters | 6,240 |
| Issue type | Name | Keyword rules (2.4) | — | 10 |
| Fix | Name | Close-note rules (2.4) | — | 12 |
| Symptom | Reading and kind, for example disk_pct:level | The 15 readings (9.4) | Plain label, cut-off value | 30 |

### 9.2 Relations

| Relation | From → To | Rule that creates it |
|---|---|---|
| IS_MODEL | PC → Hardware model | From the registry |
| RUNS | PC → Operating system | OS on the reference day |
| HAS_DRIVER | PC → Driver at a version | Only if seen on the PC inside the window (first and last day seen), so a later update cannot leak in |
| HAS_APP | PC → App at a version | Same rule as drivers |
| LOGGED | PC → Log template | Not built (AG6 decision 2: raw-text availability depends on the label) |
| HAD | PC → Ticket | A linked Orion-related ticket of the PC in the training weeks |
| IS_TYPE | Ticket → Issue type | From the keyword rules |
| RESOLVED_BY | Ticket → Fix | From the close-note rules; tickets with no known fix get none |
| PRECEDED_BY | Ticket → Symptom | Symptoms on in the window of the last label-1 row before the ticket |
| INDICATES | Symptom → Issue type | A mined pattern (9.5), with lift, support and Wilson bound on the edge |
| SHOWED | PC → Symptom | Symptoms on in the PC's current window; rebuilt each scoring day for alerts |

### 9.3 How it is built, step by step

*(Diagram in the doc: Knowledge graph: build, use, test. Explained in the text below it.)*

- **K0. Count first.** How many R1 cases have a known fix is not in the snapshot. K0 counts it per fold, and every result table prints that n.
- **K1. Orion nodes.** PCs, hardware models and OS from the registry; drivers and apps from their tables with first and last day seen; log templates are not built (AG6 decision 2).
- **K2. Ticket nodes.** The linked Orion-related tickets of the fold's training weeks, with issue type and fix.
- **K3. Symptoms.** For each case, the 43-day window of its last label-1 row before the ticket (9.4).
- **K4. Patterns.** Single symptoms and pairs that come before tickets more often than usual (9.5).
- **K5. Save.** One graph per fold, built from that fold's training weeks only, so no later ticket is inside it. Kept as a networkx graph with GraphML and JSON export; no graph database.

### 9.4 Symptoms

- Each of the 15 readings gives two symptoms: its level (the window's mean) and its trend (the window's slope). That makes 15 × 2 = 30 symptom types.
- A symptom is on when the PC is worse than the healthy cut-off. For most readings that is above the healthy 80th percentile. For the two where low is bad (performance score and free disk), it is below the healthy 20th percentile.
- Cut-offs come only from healthy rows of the training weeks.
- Tested: percentile 80, 90, 95 (80 was chosen earlier on older data).

### 9.5 Patterns

- A pattern is one symptom or a pair of symptoms.
- **Support:** how many case and healthy PCs had it. Tested minimum support: 15, 30, 60 PCs (30 was used earlier).
- **Ticket rate:** share of those PCs that got an Orion-related ticket. **Lift:** ticket rate ÷ the average rate (lift 2 = twice the average). **Wilson bound:** the cautious lower bound of the rate.
- **Usual issue and usual fix:** the most common issue type and fix on those tickets, with their shares.
- Rates are measured on the sampled frame (50 healthy PCs per case), so they are higher than in the real fleet. Lift is still a fair comparison inside the sample, and the dashboard says so.
- Saved as `patterns.parquet`; only single-symptom patterns appear in the graph as INDICATES edges.

### 9.6 Using it for one alerted PC

- **U1.** Its symptoms today, with the same cut-offs as K3.
- **U2.** The nearest past cases: Jaccard similarity over shared factors (model, OS, drivers, apps, templates) and symptoms; the k most similar.
- **U3.** Likely issue and fix: the vote of the k nearest cases, and the best matching pattern with its lift.
- **U4.** Blast radius: other PCs that share a factor flagged by the test in 9.8.

Example with made-up names: PC 7f3a is on Monday's list. Its window shows "disk used high" and "disk used rising". The best pattern is that pair, with lift 1.8. The 30 nearest past cases were mostly disk or storage, and most were fixed by disk cleanup. The graph shows: likely issue disk or storage, usual fix disk cleanup, and 41 other PCs on the same driver version that the test flagged.

### 9.7 Output 1: likely issue and fix (7 methods compared)

| Method | Hyperparameters and values | Tier |
|---|---|---|
| Always the most common fix (reference) | none | T1 |
| Random fix by class frequency | seeds 0 to 4 | T1 |
| Graph: nearest cases by shared factors and symptoms (Jaccard) | k 5, 15, 30 × each factor type switched off in turn (model, OS, drivers, apps, templates, symptoms) | T1 |
| Graph: mined patterns | Symptom percentile 80, 90, 95 × minimum support 15, 30, 60 × ranking by lift, lift × log support, Wilson bound | T1 |
| Nearest cases without the graph | TF-IDF on ticket text, k 5, 15, 30 | T1 |
| Text classifier | The winner of the fix contest (8.2) | T1 |
| Text classifier plus graph | Late fusion of the two, weight on the graph 0.3, 0.5, 0.7 | T2 |

- **Scored on:** tickets of each fold's validation week that have a known fix.
- **Decided by:** top-1 accuracy. A method counts as better than always the most common fix only if a McNemar test gives p below 0.05.
- **Reported:** top-1 and top-3 accuracy, macro and micro F1, confusion matrix, Recall@k and Precision@k of the retrieved cases. The same table is built for the issue type.

<!-- grids:kg:start -->
#### 9.7a Extended fix-suggestion methods (EXTENDED_GRIDS)

k 3 to 50 for the nearest-case methods, symptom percentile 70 to 99 and minimum support 5 to 100 for the mined patterns, graph weight 0.1 to 0.9 and k 5 to 30 for text plus graph. All new settings are Tier 2.

| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |
|---|---|---|---|---|
| most_common_fix | 1 | 1 | 0 | (no parameters) |
| random_fix | 5 | 5 | 0 | draw_seed: 0, 1, 2, 3, 4 |
| graph_nearest_cases | 48 | 18 | 30 | k: 3, 5, 7, 10, 15, 20, 30, 50; drop_factor: none, model, os, drv, app, sym |
| graph_patterns | 108 | 27 | 81 | percentile: 70, 75, 80, 85, 90, 95, 97.5; min_support: 5, 10, 15, 20, 30, 45, 60, 100; scoring: lift, lift_log_support, wilson |
| tfidf_nearest_cases | 8 | 3 | 5 | k: 3, 5, 7, 10, 15, 20, 30, 50 |
| text_classifier | 1 | 1 | 0 | (no parameters) |
| text_plus_graph | 15 | 0 | 15 | graph_weight: 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9; k: 5, 15, 30 |
| **total** | **186** | **55** | **131** | |
<!-- grids:kg:end -->

### 9.8 Output 2: blast radius (RQ3 test)

The question: do PCs that share a factor (hardware model, OS, driver version, app version or log template) get Orion-related tickets together?

1. **Factors tested:** those on at least 30 PCs in the training weeks.
2. **Each factor:** ticket rate of PCs with it against PCs without it, in the training weeks; Fisher exact test.
3. **Many tests:** Benjamini–Hochberg at 5%.
4. **Not just the hardware model:** a Mantel–Haenszel test within hardware model; a factor stays flagged only if it still holds.
5. **Replication:** the factor must also show lift above 1 on the fold's validation week.
6. **Score:** each validation PC is scored by its riskiest flagged factor; ROC-AUC against the R1 label. Compared factor sets: hardware model only; + OS; + drivers; + apps; + log templates; all; and all, comparing only PCs of the same hardware model.

Earlier, on older data: 5,921 factors tested, 518 survived the correction, 357 held on the next week, 17 survived the within-model test and 9 of those held. As a score: hardware model only 0.655, + log templates 0.660, + drivers 0.637, + apps 0.639, all 0.650, and within the same model 0.52 to 0.53 (near a coin flip).

### 9.9 What is saved, and what is known so far

**Saved in `results/kg/`:** the graph of each fold (GraphML and JSON), `patterns.parquet`, `kg_cases.parquet` (each past case: PC key, date, symptoms, issue, fix, title), `factor_tests.csv` (every factor with each test), `rows.parquet`, `winner.json` and `report.md`.

**Known so far (older data, reported as it is):**

- Fix suggestion: right 38.7% against 19.8% for always the most common fix (W37, 10 Oct build, McNemar p = 0.003). In the v5.3 run, 36.9% against 46.2% (65 tickets). Both runs are on older data and labels; the R1 run settles it.
- Issue suggestion: 51.2% against 54.8% for always hardware fault.
- Patterns: 170 of 242 with lift above 1 kept it on the next week; median lift 1.02, highest 2.28.
- Explanations: all 70 alerted PCs of the 10 Oct run got a pattern.
- Blast radius: real shared factors exist, but beyond the hardware model they add little.

**Why it does not feed the score:** patterns are weak on their own, and the shared-factor score ranked PCs no better than the hardware model alone. Keeping it out also keeps the explanation independent of the score.

## 10. Every contest: what it compares, how it decides, what it saves

Every contest is one folder under results/ and writes the same files: rows.parquet (one row per setting, fold, seed and scale), winner.json (the chosen setting, the rule and the numbers, taken from full-scale rows only), report.md (generated, no number typed by hand) and, for contests that predict, predictions/ (per-fold scores of the winner and the top 3). The last column lists what else a contest saves. Contests that need no training read saved predictions.

| Contest | What is compared | Decided by | Also saved |
|---|---|---|---|
| metric_detectors | 9 candidates (16 with 5.1a) and their settings: Isolation Forest, PCA, unusual-readings count, CUSUM, own-normal z-score, EWMA; Tier 2: Local Outlier Factor, one-class SVM, autoencoder | Mean ROC-AUC over the 4 forward folds; under 0.006 is a tie and the simpler setting wins | Out-of-fold scores of the top 3 in data/features/detector_scores/; PR-AUC, precision at the top 5%, alerts per 1,000 PCs per day, NAB score, lead time |
| log_detectors | Drain3 as the input step, Count PCA, Count Isolation Forest, Count LOF, Markov chain, LSTM next-event, against the simple rules | Mean ROC-AUC on the R1 label; the Critical-event and 3-to-9-day ticket labels are reported beside it | Scores of the top 3; one table per label |
| fusion | 10 ways to combine scores, on top-1 and top-3 inputs, on all R1 rows | At least +0.02 over the best single detector and better on 3 of 4 folds | Weights of every learning combiner; both populations |
| predictor | 12 families and 393 settings in the first plan, 26 families with EXTENDED_GRIDS (4.1a); the top 3 rerun on seeds 1 and 2 | Mean ROC-AUC over the 4 folds; under 0.006 is a tie | PR-AUC, Recall@50, Precision@50; timing per family |
| gap | Warning gap 1, 3 and 14 days on two frame designs | Switching rule against gap 3: +0.008 and better on 3 of 4 folds | The frames, under data/cases/variants/ |
| window | 30, 45, 60, 90 days at 7 minimum days; Tier 2: 120 days, minimum days 14, extra trees (180 days and longer are not testable) | Switching rule against 45 days | The frames, under data/cases/variants/ |
| learning_curve | Training on the last 5, 9, 13, 17, 25 weeks and on all weeks | Reported as a curve; no setting changes | The 11 runs that remain of the 18 |
| addons | Each add-on group added to B's winning setting | Add-on rule: +0.02 and better on 3 of 4 folds | The columns kept for each group |
| a_plus_b | B's winning setting with and without each score set; then B's finalists with the set that passed | Add-on rule for the test; tie and switching rules for the setting | Both populations; the two parts marked in the rows |
| calibration | 8 methods (9 with temperature scaling, 7.1a): none, Platt, logit, beta, histogram, isotonic, cross-validated sigmoid and isotonic | The simpler method wins within 0.01 | Brier score per method; the High and Elevated cut-offs; no training |
| lists | 18 list designs (daily or weekly × 50, 100 or 500 PCs × 7, 14 or 30 days), 42 with 7.2a | Reported with Recall@k and Precision@k; the design in use stays unless you change it | No training |
| macs | Random forest, extra trees and XGBoost at the settings the Windows contest chose, on group = mac | Reported beside the Windows result | Mac log detectors only in Tier 2 |
| extras | Tier 2: survival models, CNN, GRU, tsfresh summaries, one model per device group | Reported against B's winning setting; adopted only through the add-on or switching rule | Concordance for survival models |
| label_classifier | 7 families × TF-IDF settings, plus sentence embeddings with logistic regression | ROC-AUC on unseen templates; scored once on W40 to W41 after the choice | Macro and micro F1, confusion matrix |
| fix_classifier | Text classifiers, nearest past tickets, the hybrid with telemetry, always the most common fix | Macro-F1 with a top-3 floor | Top-1 and top-3 accuracy, confusion matrix |
| issue_type | Random forest and logistic regression on the 135 inputs, 5 classes | Macro-F1 (a choice of this plan, section 13) | Confusion matrix |
| vectordb | Qdrant index settings: m, construction ef, quantization, search ef | Recall@10 against exact search first, then query time and size (section 13) | p95 query time, build time, size on disk |
| retrieval | Embeddings, TF-IDF and a random past ticket; 5,000 queries a week on W36 to W39 | Embeddings adopted only if they beat TF-IDF on both MRR and Precision@3 (the rule used so far) | Recall@1, 3, 5, Precision@3, MRR; no training |
| duplicates | Cosine threshold 0.60 to 0.975, window 1, 3, 7 days, templated-text cut, same assignment group and CI class | Pair F1 against the ServiceNow parent and problem links (section 13) | Precision, recall, purity, share grouped, group size, triage steps saved; the 50-group hand check |
| kg | 7 fix-suggestion methods (9.7) and the blast-radius factor sets (9.8) | Top-1 accuracy, better than always the most common fix only if McNemar p below 0.05 | Macro and micro F1, confusion matrix, Recall@k and Precision@k of retrieved cases, factor tests, patterns; the graph as GraphML and JSON |
| ticket_triage | The 16 earlier ways of fusing the ticket-text score with the telemetry risk for triage (8.6a), text only is the reference | ROC-AUC of "fixed by hardware" on the tickets of the week; the tie and switching rules (0.008, 3 of 4 folds) against text only | ROC-AUC, PR-AUC, Brier, precision in the top list, the ROC-AUC of each signal alone; runs in R4 only (needs the label and predictor winners) |
| variants | The winners of B, A and A+B on the 4 forward folds | Decision 9, section 7.6 | The served-variant file; no training |

<!-- grids:counts:start -->
### Grid counts (generated from the YAML files; `docs/parameters/update_plan.py`)

The first plan's counts next to the counts with EXTENDED_GRIDS. The tests compare this table with the code (`tests/unit/test_extended_grids.py`). `make plan` has not been run on the extended grids: the time estimates of section 12 are those of the first plan.

| Contest | Candidates (first plan / now) | Settings (first plan / now) | Tier 1 (first plan / now) | Tier 2 (first plan / now) |
|---|---|---|---|---|
| issue_b | 0 / 3 | 0 / 192 | 0 / 192 | 0 / 0 |
| issue_b2 | 0 / 3 | 0 / 96 | 0 / 96 | 0 / 0 |
| gap | 1 / 1 | 6 / 18 | 6 / 6 | 0 / 12 |
| window | 1 / 1 | 13 / 34 | 5 / 4 | 8 / 30 |
| metric_detectors | 9 / 16 | 76 / 790 | 22 / 39 | 54 / 751 |
| log_detectors | 5 / 11 | 11 / 555 | 9 / 26 | 2 / 529 |
| seq_detectors | 2 / 2 | 108 / 200 | 12 / 12 | 96 / 188 |
| fusion | 10 / 11 | 49 / 588 | 32 / 35 | 17 / 553 |
| predictor | 12 / 26 | 393 / 2410 | 87 / 130 | 306 / 2280 |
| addons | 1 / 1 | 46 / 58 | 10 / 14 | 36 / 44 |
| learning_curve | 1 / 1 | 6 / 12 | 6 / 6 | 0 / 6 |
| a_plus_b | 12 / 26 | 3 / 3 | 3 / 3 | 0 / 0 |
| calibration | 8 / 9 | 8 / 41 | 8 / 11 | 0 / 30 |
| lists | 18 / 42 | 18 / 42 | 18 / 18 | 0 / 24 |
| macs | 3 / 3 | 3 / 3 | 3 / 3 | 0 / 0 |
| extras | 1 / 1 | 21 / 21 | 0 / 0 | 21 / 21 |
| label_classifier | 8 / 9 | 267 / 1110 | 267 / 270 | 0 / 840 |
| fix_classifier | 6 / 33 | 30 / 2363 | 30 / 39 | 0 / 2324 |
| issue_type | 2 / 2 | 4 / 4 | 4 / 4 | 0 / 0 |
| vectordb | 2 / 2 | 56 / 56 | 14 / 14 | 42 / 42 |
| retrieval | 3 / 3 | 3 / 49 | 3 / 3 | 0 / 46 |
| duplicates | 3 / 3 | 351 / 495 | 324 / 324 | 27 / 171 |
| kg | 7 / 7 | 58 / 186 | 55 / 55 | 3 / 131 |
| ticket_triage | 0 / 6 | 0 / 16 | 0 / 0 | 0 / 16 |
| variants | 3 / 3 | 3 / 3 | 3 / 3 | 0 / 0 |
| **total** | 118 / 225 | **1533 / 9345** | 921 / 1307 | 612 / 8038 |
<!-- grids:counts:end -->

## 11. Code: what we reuse, what we archive, the folders

Nothing is deleted. Moves stay on the same disk volume, so they are instant and need no extra space (32 GiB free today; the runner stops below 15.5 GB). Every old result stays readable in `_archive/results_history/`.

| Existing | Action | New place | Why |
|---|---|---|---|
| `models/estimators.py` (12 families, 393 settings) | Reuse | `ew/predictor/families.py` | The grids are already written; add a Tier flag per setting |
| `models/calibration.py` | Reuse | `ew/predictor/calibration.py` | Eight methods and the tier cut-offs already exist |
| `labels/labels.py`, `labels_v5.py`, `configs/labels.yaml` | Reuse | `ew/cases/labels.py` | v5 rules (disk, slowness, crashes, blue screens, battery; physical damage left out) |
| `scripts/p11g_frame.py`, `p11g_step0f_frame.py` | Reuse, split in two | `ew/cases/frame.py`, `folds.py` | This builds frame R1 (485,056 rows, 9,636 cases) |
| `features/features.py`, `groups.py`, `scripts/p11g_addons_lib.py` | Reuse | `ew/cases/features.py`, `addons.py` | 135 core inputs (15 readings × 9 summaries) and the add-on groups |
| `scripts/p11g_build_store.py`, `p11g_build_tickets.py`, `check_store_complete.py` | Reuse | `ew/data/build.py`, `checks.py` | They built the 25 Oct stores and the completeness check passed |
| `data/fleet_2026-10-25`, `data/tickets_2026-10-25` | Keep in place | `data/store/fleet`, `data/store/tickets` | Rebuilt and checked complete; 126,382,143 telemetry rows, 3,954,917 tickets |
| `data/raw` (48 GB) | Keep, read-only | `data/raw` | Source of truth; never written |
| `features/logs.py` (Drain3), `research/rq1_log_anomaly/*` | Reuse, one file per algorithm | `ew/detectors/log/` | PCA, Isolation Forest, LOF, Markov, LSTM and its 72-setting grid exist |
| `research/rq2_fusion/metric_anomaly.py` | Reuse, one file per algorithm | `ew/detectors/metric/` | Isolation Forest, PCA, symptom count, CUSUM exist |
| `research/rq2_fusion/log_fusion.py`, `ticketside/fusion.py`, `selection/fusion_study.py` | Reuse as candidates | `ew/fusion/` | 16 ways to combine scores are already coded |
| `ticketside/vectordb.py`, `duplicates.py` | Reuse | `ew/explain/vector.py`, `duplicates.py` | The 669,597 saved embeddings are reused by ticket number |
| `explain/graph.py`, `scripts/v5_kg.py`, `research/rq3_*` | Rewrite into one graph | `ew/explain/kg/` | Two versions exist today; the v5 file holds no symptom links, and neither ran on R1 |
| `evaluation/*`, `selection/significance.py` | Reuse | `ew/evaluation/` | Metrics, bootstrap, DeLong and the report code exist |
| NAB scorer | Write new | `ew/evaluation/nab.py` | No code exists today |
| `serving/*`, `app/dashboard/*` | Keep, repoint | `ew/serving/`, `app/` | They read `results/` and `models/` instead of versioned folders |
| `selection/runner.py`, `predictor.py`, `windows.py` and the other studies | Replace | `ew/contest/` | One engine runs every study |
| `configs/*.yaml` (20 files) | Merge | `configs/project.yaml` + `configs/contests/` | One file per contest |
| `scripts/p11c_*`, `p11e_*`, `p11f_*`, `p11g_step*`, `v5_*`, `v6_*`, `integrate_*`, `pD4local_*`, `log_results_*`, `backfill_*` | Archive | `_archive/scripts/` | One-off prompt scripts; their logic is copied into modules above |
| `runs/` (4.5 GB, incl. the 3.0 GB 11g cache) | Archive | `_archive/runs/` | Results stay; the cache is rebuilt by the new frame builder |
| `data/daily`, `data/fleet`, `data/tickets`, `data/examples*`, `data/features*` | Archive | `_archive/data_old/` | Superseded by the 25 Oct stores |
| `artifacts/`, `models/v4` to `v6`, `reports/`, `outputs/`, `demo/`, `archive/`, `notebooks/` | Archive | `_archive/` | `outputs/results/all_results.csv` (27,231 rows) goes to `results_history/` |
| `docs/thesis/PARAMETERS.md`, `DATA_CATALOG.md`, `LABELS.md`, `SPLITS.md`, `THESIS_BUILD_GAPS.md`, `hand_check/` | Keep | `docs/reference/` | The record of every value used so far |
| `.secrets`, `.streamlit`, `.venv` | Keep | untouched | Never moved |
| `.git` (2.2 GB, old project history) | Archive; the new project does not use git | `_archive/old_git/` | The clean project starts with one clean history (decision 2) |

### Target folder structure

One package, one config folder, one results folder. Code lives only in `src/ew/`; `scripts/` does not exist, because every stage is started with `ew run <stage>`.

```text
orion/
├── README.md                  how to run, in ten lines
├── Makefile                   make setup | smoke | run | report
├── configs/
│   ├── project.yaml           paths, weeks, folds, seeds, tiers, scales, time budget
│   ├── data.yaml  labels.yaml  frame.yaml
│   └── contests/              one file per contest: candidates + grids + Tier flag
│       ├── metric_detectors.yaml   log_detectors.yaml   fusion.yaml
│       ├── gap.yaml   window.yaml   predictor.yaml   learning_curve.yaml
│       ├── addons.yaml   a_plus_b.yaml   calibration.yaml   lists.yaml
│       ├── macs.yaml   extras.yaml   variants.yaml
│       ├── label_classifier.yaml   fix_classifier.yaml   issue_type.yaml
│       └── vectordb.yaml   retrieval.yaml   duplicates.yaml   kg.yaml
├── src/ew/
│   ├── core/          config, paths, logging, seeds, timing, hashing, privacy keys
│   ├── contest/       Candidate, Grid, Runner, ResultStore, Selector, Report
│   ├── data/          build_store, build_tickets, checks, eda
│   ├── cases/         link, labels, frame, folds, features, addons
│   ├── detectors/     metric/ (one file per algorithm)  log/ (drain, counts, markov, lstm)
│   ├── classifiers/   label_text, fix_text
│   ├── fusion/        one file per way of combining scores
│   ├── predictor/     families, calibration, lists
│   ├── explain/       vector, duplicates, kg/, helper, shapley
│   ├── evaluation/    metrics, nab, lists, significance, tables, figures
│   └── serving/       predict, pipeline, api
├── app/dashboard/     reused; reads results/ and models/
├── tests/
│   ├── unit/          no data needed
│   ├── smoke/         every stage on a 1% slice
│   └── gates/         reproduce R1, completeness, no-leak checks
├── data/
│   ├── raw/           read-only, 48 GB
│   ├── store/         fleet/  tickets/  (the 25 Oct stores)
│   ├── cases/         frame_R1.parquet, folds.json
│   └── features/      summaries/  addons/  detector_scores/
├── results/<contest>/
│   ├── rows.parquet   one row per (candidate, setting, fold, seed)
│   ├── winner.json    chosen setting, the rule, the numbers
│   ├── report.md      generated table; no number typed by hand
│   └── predictions/   per-fold scores of the winner and the top 3
├── models/            frozen A, B, A+B with a sha256 manifest
├── reports/           thesis tables and figures, generated
├── docs/              DECISIONS.md, RESULTS.md (generated), reference/
├── _snapshots/        dated copies of src/ and configs/ (no git); make snapshot
└── _archive/          everything moved out; nothing deleted
```

Naming rules:

- No version numbers in folder names (no v4, v5.3, v6r). A version is a code hash plus a data hash that the engine writes into every result row. There is no git: the code hash covers the candidate's own file, `core/`, `contest/` and its config file, so editing one algorithm re-runs only that algorithm, and `make snapshot` keeps a dated copy of `src/`, `configs/` and `tests/` in `_snapshots/`.
- One algorithm per file, one contest per config file, so a new candidate is one file and one YAML entry.
- Every output path is built by the engine from the contest name and run id. No script writes to a path it typed itself.

## 12. Running it: the runner, scales, time and build order

An agent writes the code and the tests. After that a person (or a schedule) starts one command and the machine works through the plan by itself, saving every result as it goes.

```text
make setup            environment, lock file, unit tests
make smoke            every stage on the 1% slice (target under 30 minutes)
make plan             timing probe, then estimated hours per contest and the Tier 1 total, and the run order
make run TIER=1       everything required, unattended, in step order:
                      stage 1 at dev scale, then stage 2 on the finalists at full scale
make run TIER=2       Tier 1 first (a stored job is skipped), then the rest of the grids at full scale,
                      then the matched sequence detectors ("restricted, matched, not served"); variants last
make status           reads results/_status.json
make doctor           lists failed and missing runs
make audit            fails if any job, parameter, metric or prediction is not saved
make report           tables, figures, docs/RESULTS.md
make snapshot NAME=x  dated copy of src/, configs/, tests/ in _snapshots/ (there is no git)
make round0           R0: window and gap, then the learning curve and the reference (screening)      [rounds: see "Rounds" below]
make round1 K=..      R1: ALL settings, the K most recent weeks, fold W38, dev;  make screen1: who moves on
make round2 K=..      R2: the survivors, 2K weeks, folds W37 and W39, dev;       make screen2: who moves on
make round3           R3: the survivors, all weeks, four folds, dev;  writes the finalists
make round4           R4: the finalists at full scale; the winners
```

**How a contest runs.**

1. Each contest reads its own YAML file: candidates, parameter grids, the Tier of each setting, the selection rule.
2. The engine expands the grid into jobs. A job is one candidate, one setting, one fold, one seed. Its key is a hash of the contest, candidate, parameters, fold, seed, frame hash and code hash.
3. The result row is written as soon as one fold finishes. The old runner wrote only after the fourth fold and lost work when the machine restarted on 25 Oct. On a restart the engine skips every key already saved.
4. After the last job the selector applies the rule from the YAML and writes `winner.json` (setting, rule, numbers, runner-up, tie flag) and `report.md`. Predictions are kept only for the winner and the top 3.

**Row schema.** key, run id, contest, candidate, family, the full resolved settings (every library default included), tier, stage, scale, frame variant, fold, seed, rows and cases in train and validation, every metric of section 7 with its thresholds and confusion matrix, seconds, peak memory, status (ok, failed, skipped, trimmed) with the reason or traceback, frame, data, code and config hashes, package versions, start and finish time. The validation predictions of every job are saved, not only the winner's. A trimmed or skipped job is still a row. Every run writes results/_runs/<run id>.json, and make audit checks that nothing is missing.

**Guards for this machine** (Apple M3 Pro, 12 cores, 36 GB memory, 32 GiB free disk):

- One heavy job at a time. An unlimited-depth forest holds about 6 GB, and two at once pushed memory onto the disk before.
- A disk watchdog stops the run below 15.5 GB free and says so in the status file.
- The run starts under `caffeinate -i` so the Mac does not sleep.
- A failed job is recorded with its error and skipped; `make doctor` lists them and `make run` fills the gaps.

**Time budget.** `make plan` times one fold of every candidate and prints the Tier 1 total. If the total is over the budget in `project.yaml` (decision 3), the runner trims in this written order and prints what it dropped: windows of 180 days and 90 days; second and third settings of the linear, SVM, SGD, KNN and tree families; LSTM from 8 settings to 4; random forest settings with max features 0.3; Qdrant and duplicate sweeps to their defaults and the 0.80 neighbourhood.

**Run scales: start small, confirm at full size.** The R1 frame is 485,056 rows by 135 inputs, about 0.5 GB in memory, so the size of one fit is not the problem: the random forest takes about 7 minutes for all four folds. The cost is the number of fits. Tier 1 therefore runs in two stages, and only the second produces numbers for the thesis.

| Scale | Training rows | Folds and seeds | Used for |
|---|---|---|---|
| smoke | 1% slice | 1 fold (W39: the slice has a case there, and none in W36 and W37), 1 seed; the predictor 2 folds (W38, W39) so calibration and lists have an earlier week | Tests; the whole chain in under 30 minutes (AG7: about 16 to 19 minutes). Never reported |
| dev | Every case, but 20 healthy rows per case instead of 50 (same salted hash, weights recomputed); validation rows untouched | 4 folds, 1 seed | Stage 1: every Tier 1 setting. Saved with scale = dev, never in a thesis table |
| full | All rows (485,056 in R1) | 4 folds, 1 seed; 3 seeds for the final candidates | Stage 2: the finalists. Every number in the thesis, every `winner.json` |

- **Why 20 healthy rows is allowed.** Measured on the random forest: 20, 50 and 100 healthy rows per case gave ROC-AUC 0.7861, 0.7832 and 0.7747, and seed noise is about 0.006, so nothing was lost at 20. Only the random forest was tested. The dev-to-full check below tests every other family.
- **Finalists.** For every family: the 2 settings with the best mean ROC-AUC over the 4 dev folds, plus any setting within 0.006 of the second (at most 4 per family), plus the R1 reference forest. They run again at full scale. The best 3 across families then run 3 seeds.
- **Dev-to-full check.** The report prints the dev order next to the full order for every family. If a family's full-scale winner was not its dev first place, the dev screen is not trusted for that family and the rest of its grid runs at full scale in Tier 2.
- **Which contests have a dev scale.** The predictor, B, A+B and fusion, because their inputs are frame rows. The ticket classifiers, vector database, duplicate and knowledge graph studies take tickets or text, and the log detectors take log windows, so a cut in frame rows does not apply to them. The metric detectors are timed by `make plan` first and get a dev scale only if the probe shows they need one.
- **Time.** The dev cost is expected to fall with the row count. That is not measured; the timing probe of `make plan` measures it for every family before anything starts.

**Run order (AG8).** `make run TIER=1` follows `run_order` in `configs/project.yaml`: the frame studies (warning gap, window), the metric and log detector contests, fusion, the predictor, add-ons, learning curve, A+B, calibration, lists, Macs, the ticket-side contests, the knowledge graph, and `variants` last (it reads the winners of the others). `make run TIER=2` goes through that list once at Tier 1 (a job that is stored is skipped), then again at Tier 2 (the Tier-2 settings of the same contests), and only then runs the contests marked `tier_min: 2`: the matched sequence detectors (`seq_detectors`, Markov and LSTM) and `extras`; `variants` runs once more at the end. So the matched sequence detectors run in Tier 2, after Tier 1 has finished, and may run at full scale. They read only the rows where healthy and case PCs are matched on the number of text days; every number from them is reported as "restricted, matched, not served", and they never enter A, A+B, the fusion or serving. `make plan` prints this order; the text is built from `run_order` and from `population.label` in the contest YAML.

**Runner commands (AG7).** `python -m ew <command>`: `smoke`, `plan`, `run --tier N`, `status`, `doctor`, `audit`, `snapshot`. The order of `make run` and `make smoke` is `run_order` in `configs/project.yaml` (the frame studies first, `variants` last). Files: `results/_progress.json` (per contest), `_status.json` (the job in progress), `_runs/` (one record per run, with the thread settings), `_smoke.json`, `_plan.json`, `_trim.json` (settings the trim order moved to Tier 2; `make run` applies them), `_audit.json`. A job that the data cannot judge (no rows, one class, no cases) is stored as `skipped` with the reason `not judged: ...`, not as a failure. `make audit` fails if a planned job has no row, an ok row lacks a column or its predictions, a winner does not trace to stored rows of its scale, or a counts CSV is missing; `make run` calls it after every contest and `make report` refuses to start while it fails.

**Reports.** `make report` builds every table and figure from `results/`. The 15 figures and 12 tables the thesis plan still lists as deferred are generated here, and gate G7 checks that none is typed by hand.

### Rounds (ROUNDS: the order in which the full study is run)

`make run` follows the tiers above. The full study is run in **rounds**: each round uses more training data and more test data than the one before, and only the best settings move on. **One pool:** every setting of a contest is treated the same; the Tier 1 and Tier 2 labels of the contest YAMLs are ignored by the round targets (the YAMLs are not edited and `make run` is unchanged). No setting is sampled away before R1.

| Round | Settings | Training data | Validation data | Scale | Who moves on |
|---|---|---|---|---|---|
| R0 | frame studies first: the window contest (all its window lengths) and the warning-gap contest (all its gaps), then the learning curve contest and the reference reproduction | window and gap as each setting says; learning curve 3 weeks .. all weeks | 4 folds | dev, and full for the window/gap finalists and the reference | decides the window and gap of the frame, then K |
| R1 | ALL settings of the contest | K most recent weeks before the fold | 1 fold (W38) | dev | per family: top 20% + within 0.01 of the family best |
| R2 | R1 survivors | 2K most recent weeks (all if 2K covers all) | 2 folds (W37, W39) | dev | per family: top 30% + within 0.008 of the family best |
| R3 | R2 survivors | all weeks | 4 folds (W36-W39) | dev | the plan's finalist rule (top 2 + within 0.006, cap 4, plus the reference) |
| R4 | R3 finalists | all weeks | 4 folds | full | winner by the plan's selection rules |

- Every value above is in `configs/rounds.yaml`. A contest without a dev scale (the detectors, the ticket side, the knowledge graph, ...) runs R1 to R3 at full scale, its only scale; its R3 jobs are then also its R4 jobs.
- **Window and gap run first** because they change the rows. The current frame (43 days of readings, a 3-day gap) is their reference. A different window or gap replaces it only by the switching rule (+0.008 mean ROC-AUC and better on 3 of 4 folds). If one does, the frame must be rebuilt and every later round runs on the new frame: R0 **stops** there (the learning curve does not run) and the user decides (`docs/build_log/R0_frame_choice.md`). The window and gap contests do not go through R1 and R2; they run all their settings in R0. The windows the data cannot hold (readings start on 2025-09-08; the longest is 142 days) are not in the grid (`docs/build_log/WINDOW_LIMIT.md`).
- **K** (from R0, the learning curve): K = the smallest number of training weeks whose mean ROC-AUC is within 0.006 of the mean ROC-AUC with all weeks. `make round1 K=..` and `make round2 K=..`; the training weeks are the K (2K) most recent weeks before the fold, counted after the purge. Written with the table and the reason to `docs/build_log/R0_choice.md`.
- The reference setting of each contest always moves on, so every round can compare against it.
- **Exceptions** (R3 and R4 only), each for a reason read from the code and nothing else: *calibration* and *lists* read the saved predictions of the predictor winner at the same scale (`ew.predictor.saved.SavedPredictions`, `src/ew/predictor/saved.py:25-38`, `contests.py:31-32`); *variants* scores the saved predictions of the winners of the predictor, A+B and fusion contests (`variant_candidates.py:31`, `contests.py:34`); *A+B* needs the predictor winner and the saved detector scores and ranking (`a_plus_b.py:36`, `:114`); *Macs* take the best Windows setting of each family from the predictor rows (`macs.py:79`); *ticket_triage* (8.6a, STEP 3B) fuses the text score of the label-classifier winner with the telemetry risk of the predictor winner at the same scale (`src/ew/triage/data.py`). A+B runs in R3 (dev) and R4 (full); the other five need the predictor's full-scale winner and rows, which exist only after R4, so their jobs run in R4. *duplicates* has no training rows (`explain/duplicates.py:237-246`): it runs in every round and K does not apply.
- **Order inside a round** is the dependency order of `run_order`: detectors before fusion, fusion before A+B, the predictor before add-ons and A+B. The detector contests also write their score files in R1 and R2 (into `data/features/detector_scores/_R1/` and `_R2/`), so fusion is screened on the same folds and weeks.
- **Only R3 and R4 results can be winners.** R0 to R2 rows are screening results: they live in `results/<contest>/rounds/<round>/`, never in the tables the selector reads, carry the round and K in `variant_json` and `params_json`, and every R0-R2 number in a report is labelled "screening: <training weeks>, <folds>, <scale>". The selector guard (`ew.rounds.guard`) also drops a row with a screening tag and any setting that lacks a fold the scale requires. The rows of R3 and R4 have the plain job keys, so a plain `make run` row is reused.
- **No time limit anywhere.** A round target never passes the engine's `max_seconds`; a stopped run (power, crash, Ctrl-C) continues from the stored jobs when the same target is run again. Each target prints what it will run first.
- `ew screen --contest C --from-stage R1 --keep-fraction 0.2 --margin 0.01` writes `results/<contest>/survivors_R1.json` (every setting that entered, with score, rank and decision); `ew run --stage R1 --scale dev --folds W38 --train-weeks 8 --survivors FILE --only C` is the low-level form of a round.
- Time: `docs/build_log/ROUNDS_BUDGET.csv` (per contest and round, K = 8, 12 and all weeks; measured, estimated and guessed marked).

### Build order

Code first, training second. The agent that builds the project runs only unit tests and the 1% smoke slice. It never starts the full run.

| Phase | Work | Compute | Done when |
|---|---|---|---|
| P0 Move and skeleton | Move old folders to `_archive/`, create the new tree, environment and empty configs | none | The tree matches the folder section |
| P1 Code | Modules in this order, each with unit tests: core and contest engine; data; cases (frame, folds, labels, inputs); predictor families, calibration and lists; metric detectors; log detectors; fusion; classifiers; vector database and duplicates; knowledge graph and helper; evaluation (metrics, NAB, significance, tables); serving; runner commands | tests only | G1 to G3 pass on the real data |
| P2 Smoke | The whole chain on the 1% slice, plus the resume test | under 30 minutes | G4 and G5 pass |
| P3 Tier 1 | `make run TIER=1`, unattended, one heavy job at a time: stage 1 at dev scale, then stage 2 on the finalists at full scale | within the budget of decision 3 | Every contest has a `winner.json` |
| P4 Tier 2 | `make run TIER=2` in the background, after Tier 1 has finished (the matched sequence detectors last: "restricted, matched, not served"); reports refresh as contests finish | open | Never blocks P5 |
| P5 Freeze and report | Freeze A, B, A+B; locked test and live check once each; `make report`; mentor documents | under 1 hour | G6 and G7 pass |

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| G1 Data | Completeness check against the raw files | 0 differences except the known +36 tickets on 24 Oct |
| G2 Cases | Frame hash and sizes | 485,056 rows, 9,636 cases, fold sizes as in 2.6; all no-leak tests pass |
| G3 Reproduction | Random forest, 400 trees, depth none, leaf 5, sqrt, balanced, window 45/7, seed 0 | Mean ROC-AUC of the 4 folds 0.7832 within 0.006 (folds 0.7736, 0.7670, 0.7961, 0.7960) |
| G4 Smoke | The smoke chain | All stages finish and write their files |
| G5 Resume | Stop the runner mid-contest, start it again | It skips finished rows and ends with the same results hash |
| G6 Freeze | Winners written and models hashed | Blocks the locked test until it passes |
| G7 Report | Every number in `reports/` traced to a row in `results/` | No number typed by hand |

Tests: unit tests in `tests/unit/` (window arithmetic, purge, link rules, label rules, every detector returns one score per row, NAB scorer on a hand-worked example, metrics against scikit-learn; under 2 minutes, no data); smoke tests in `tests/smoke/` (the whole chain on a fixed 1% slice of PCs chosen by hash; target under 30 minutes); gate tests in `tests/gates/` (the table above).

### What each model trains and is scored on

| Component | Trained or fitted on | Scored on |
|---|---|---|
| Direct model B and A+B | R1 rows of each fold's training weeks: 439,995 to 479,059 rows (8,721 to 9,515 cases). Final model: all 485,056 rows (W05 to W39) | The 4 validation weeks: 5,997 to 7,544 rows, 121 to 159 cases each |
| Metric detectors | Healthy rows of the training weeks, per fold | Validation rows, and out-of-fold inside the training weeks for fusion |
| Count-based log detectors | The same PCs that have event data | The same rows |
| LSTM and Markov log models | Raw event text from 27 Jul to the day before the validation week, on the 25,389 PCs that have it; 300,000 sampled windows per fit | The same PCs on the validation days (restricted population, not served) |
| Fusion | Out-of-fold detector scores of the training weeks | Validation rows |
| Label classifier | 15,000 tickets from W35 to W39, with unseen-template splits | Once on W40 to W41 (25,762 tickets in the v5 run) after the choice |
| Fix classifier | Tickets with a known root cause before the validation week (the v5.3 run used 191,789) | Forward by week; W40 to W41 once (83,579 tickets in the v5.3 run) |
| Embeddings and retrieval | Tickets W35 to W43 and the linked device-health tickets of W05 to W39 | 5,000 queries a week on W36 to W39 |
| Duplicate groups | Weekly tickets (65,800 to 107,192 a week in W35 to W41) | Parent and problem links: 4,082 to 10,622 pairs a week |
| Knowledge graph | R1 cases of the training weeks (9,636 cases in all) | Tickets of the validation weeks that have a known fix |

### Time: what is measured and what is not

| Item | Value | Basis |
|---|---|---|
| Frame R1 build with 3 seeds of the random forest | 23.8 minutes | Measured, 25 Oct |
| Random forest, 400 trees, depth none, leaf 5, one seed, 4 folds | About 7 minutes (102.8 to 105.9 s a fold) | Measured |
| Size of the R1 frame in memory | About 0.5 GB (485,056 rows × 135 inputs × 8 bytes) | Computed |
| Dev-scale fit time | Not measured | Expected to fall with the row count; the timing probe measures it |
| T1 random forest, 12 settings | About 3 hours | Estimate: 6 sqrt settings at 7 minutes or less, 6 settings with max features 0.3 at about 3.5 times that |
| LSTM, one fit on 300,000 windows | About 67 s | Derived: 9,649 s for 144 fits in the v4 grid |
| T1 LSTM, 8 settings × 4 folds | About 36 minutes | Estimate from the line above |
| Learning curve, remaining 11 runs | Under an hour | Estimate: 8 to 44 s a fold for 5 to 13 weeks; longer for 17, 25 and all weeks |
| Drain3 templates from scratch | About 30 minutes | Measured (RUNBOOK) |
| Embedding speed, text classifier grid, other families | Not timed | The timing probe of `make plan` measures them |

The earlier reduced plan put B, the detectors, fusion, A+B and Macs at 17 to 23 hours. The ticket-side and explanation studies are added on top, so full-scale Tier 1 is estimated at about 24 hours. With the two stages, the budget in decision 3 is proposed at 8 hours for stage 1 and 6 hours for stage 2, to be confirmed by `make plan`.

### What the building agent gets

Eight prompts, written after this plan is approved, each with files to write, tests that must pass, and three fixed limits: no deleting, no network, no full training run. The only training they run is the R1 reproduction check (about 7 minutes) in AG3 and AG4; they use the existing .venv and install nothing.

| Prompt | Builds | Stops when |
|---|---|---|
| AG1 | Move and skeleton, environment check, make snapshot, `README`, `Makefile` | Tree and unit-test shell exist |
| AG2 | `core/` and `contest/` with the resume test | G5 passes on a toy contest, with the code hash, dev and full scale, and the finalist rule |
| AG3 | `data/` and `cases/` with the no-leak tests | G1 to G3 pass on the real data |
| AG4 | `predictor/` and `evaluation/` including NAB | Unit tests and the R1 reproduction pass |
| AG5 | `detectors/` and `fusion/` | Every candidate scores the smoke slice |
| AG6 | `classifiers/` and `explain/` | Every study runs on the smoke slice |
| AG7 | Runner commands, `make plan`, status, doctor, the two stages, serving and dashboard repoint | G4 passes |
| AG8 | Report builder, freeze, the variants contest and the locked test, `docs/` and the data catalogue | G6 and G7 pass on smoke results |

## 13. Decisions, choices made in this plan, and gaps

### Decisions

1. **Move the old folders to `_archive/` and use the new layout.** Recommended: yes. Moves only, nothing deleted, every old result stays readable.
2. **Work without git.** Every result row carries a code hash and a data hash, and `make snapshot` keeps dated copies of the code. The old `.git` folder (2.2 GB) moves to `_archive/`. Recommended: yes; git can be added later and nothing else changes.
3. **Tier 1 time budget.** Proposed: 8 hours for stage 1 (dev scale, every Tier 1 setting) and 6 hours for stage 2 (finalists at full scale), 14 hours in all instead of 24. `make plan` prints its own estimate first. If the estimate is higher, the trimming order in the runner section applies and what is cut moves to Tier 2; nothing is dropped, only delayed.
4. **NAB.** Anomaly window = the 14 days before a linked device-health ticket; scorer written from the published method. Recommended: no download of the public NAB files; add them only if you want the scorer validated against published numbers.
5. **Second embedding model** (`all-mpnet-base-v2`) needs a download. Recommended: skip; report MiniLM and TF-IDF.
6. **Macs in Tier 1** (random forest, extra trees, XGBoost). Recommended: yes.
7. **Locked test and live check.** They were scored once by the v6 model on 23 Oct. Recommended: score A, B and A+B once each, choose nothing on them, and say so in the thesis.
8. **Rename the old comparison word** from the mentor document (9 mentions) and the explainer. Recommended: yes; it was never in the proposal.
9. **Which variant is served.** The rule in section 7.6: B by default; A+B replaces B if it passes the add-on rule (+0.02, better on 3 of 4 folds); A replaces the current choice only if it passes the switching rule (+0.008, better on 3 of 4 folds); decided on the 4 forward folds by mean ROC-AUC, with PR-AUC and Recall@50 reported beside it. A is reported in full whatever the outcome. Recommended: yes.

Your own tasks, not decisions: score the hand-check sheets (label accuracy on 300 tickets, 50 duplicate groups, fix sheet). The text-link and site-link sheets of 11g step 8 do not exist. The warning gap (1 or 3 days) is settled by the switching rule at P3, not by choice.

Three checks come first in the build because the snapshot cannot answer them: **L0** (which log source each detector can use), **K0** (how many R1 cases have a known fix) and the embedding speed.

### Choices this plan makes that were not written before

Change any of them in one message and the prompts follow.

1. **What the metric detectors read.** Row-based detectors read the 135 inputs; day-by-day detectors (CUSUM, own-normal z-score, EWMA) read the daily values of the 43-day window. No detector reads profile codes or add-on groups.
2. **Scores obey the same cut-off as inputs.** A detector score for a reference day uses only data up to 3 days before it (no-leak test 8).
3. **Out-of-fold scheme.** 5 PC groups by hash of the PC key; only the top 3 of each detector contest get out-of-fold scores.
4. **Missing scores.** No no-log flag (AG6 decision 2); weight-free methods skip a missing score and learning methods use the median percentile.
5. **Label that decides the log contest.** The R1 label; the Critical-event and 3-to-9-day ticket labels are reported beside it.
6. **A+B input sets.** Top 1 (2 columns) and top 3 (6 columns) of each contest, with no availability flag; the better one is carried forward.
7. **Selection rules.** Issue-type head by macro-F1; Qdrant index by Recall@10, then query time and size; duplicate groups by pair F1.
8. **Issue-type head settings.** Random forest (400 trees, leaf 5, balanced) and logistic regression (C 0.1, 1, 10, balanced).
9. **Knowledge graph additions.** One graph instead of the two that exist, with HAS_APP and SHOWED added (LOGGED is not built, AG6 decision 2), so apps take part in the blast-radius test as they did in the earlier factor graph. Factors tested only if on at least 30 PCs; Fisher exact test per factor; a fix method beats the reference only with McNemar p below 0.05; text-plus-graph weights 0.3, 0.5, 0.7.

### Gaps from the snapshot and where this plan closes them

| Gap in the snapshot | Closed by |
|---|---|
| No NAB code or run (1) | NAB scorer and ticket-based anomaly windows, section 7 |
| No false alarms per day for log detectors (3) | Fixed operating points on every detector, section 7 |
| Drain3 and LSTM never run on the fleet data (4) | L0 and the log contest, section 5 |
| No Mac log results (5) | Mac detectors on event details, performance events and crashes; the snapshot found no system-event rows for the 39,996 Macs |
| No hand-labelled anomaly windows (6) | Not possible; ticket-based windows only, stated as a limit |
| Public log benchmarks (2) | Not planned: company data only |
| Fusion never rerun on current data (9, 10, 11, 12) | Section 5 on R1, with lead time |
| Knowledge graph has no symptom links and no R1 result (13, 15, 22) | One schema and seven comparison methods, section 9 |
| Blast-radius test only on old data (17) | Same test on R1 cases, section 9 |
| No hand evaluation of KG and duplicate groups (16, 23) | Needs your sheets |
| PR-AUC, Recall@k, F1, confusion matrix missing for current models (18 to 21) | Section 7 for A, B and A+B |
| Outcome measures only on v4 data (24) | Lead time and triage steps saved, section 7 |
| 11g steps 2 to 10 never run on R1 (25) | Section 4 T1 studies |
| No model trained on R1 from W05 (26) | Final model on all 485,056 rows |
| No Mac model (27) | Section 4, Macs |
| Add-on inputs not in any frozen model (28) | Add-on rule on R1, section 4 |
| Qdrant collection missing, no index settings tried (29) | Rebuilt and studied, section 8.4 |
| Disk and SMART add-on group (named in 4.4) | Built in STEP 3C from the raw pull `hygiene_checks_daily_summary` (W31 to W39; not in the 25 Oct store, which AG5-3 had taken to mean no data); fails the label-neutrality check, so report only |
| Battery add-on group (named in 4.4) | Built in STEP 3C from the raw pull `battery_daily_detail` (W31 to W39); fails the label-neutrality check (laptops), so report only |
| Driver and app data are slightly more available for case rows (AG6, OQ-49) | Accepted as a limitation: label-1 rows have a driver or app seen in the window up to 3.7 points more often than label-0 rows (W32); the blast-radius test uses only PCs that have both |
| Event-ID counts are slightly more available for case rows (OQ-45) | Kept as normal numeric inputs with no missing-flag; the count-detector contest scores only rows that have counts, with a sensitivity check on all rows (`results/eda/log_counts_sensitivity.csv`) |
| Sequence detectors (Markov, LSTM) on raw text (OQ-44) | Run only on the restricted, matched population and labelled "restricted, matched, not served"; never served (limitation of the thesis) |
| Embedded Qdrant has no HNSW search (OQ-48) | The HNSW study runs in process with hnswlib (installed, version 0.8.0, checked in STEP 3C); the Qdrant server result is "not measured" (no server in this environment) |
