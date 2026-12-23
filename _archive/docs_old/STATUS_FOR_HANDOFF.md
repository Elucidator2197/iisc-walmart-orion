# Orion Early Warning: complete status for hand-off (9 Oct 2026)

Live trackers: `THESIS_STATUS.md` (task status, decisions, limitations, product backlog, issues log) and
`THESIS_GAPS.md` (the original T01-T48 plan). Background: `docs/PROJECT_EXPLAINED.md`.

## Update 10 Oct 2026 (read first; sections 1-10 below describe 9 Oct)

**Full, current write-up: `docs/PROJECT_REPORT.md`. For another agent: `docs/AGENT_HANDOFF_REPORT.md`.** Final numbers (after the Orion top-up and retune): W37
ROC-AUC 0.714 (0.686-0.740), PR-AUC 0.263, P@25 0.76; hardware-model rate 0.710 (p = 0.74); M5 on W38-W41 current
0.749 vs clean controls / 0.672 vs everyone (rate 0.736 / 0.664); S2 PCA 0.700 vs rule 0.695; S3 fusion +0.013 (not
adopted); S4 within-model 0.52-0.53. The bullets below are from earlier on 10 Oct.

- **Data:** Orion option-A pull (17 tables, 27 Jul - 9 Oct, 16,211 devices, 1.1M device-days; weekly folders in
  `data/monthly_pull/option_a/`) and SNOW W38-W41 (669,597 unique tickets after ingest). Labels still stop at 13 Sep
  (`config.LABEL_END`), so W35 / W36 choose settings and W37 stays locked; W38-W41 are only for the prospective test.
- **Your decisions:** D3 keep the SNOW credentials; **D10** virtual machines excluded (`config.EXCLUDE_VIRTUAL`);
  **D11** other-ticket devices are training negatives (`config.OTHER_TICKETS_AS_NEGATIVES`), so the model answers
  "device-health ticket vs every other device", not "any linked ticket". Fleet weights: healthy controls stand for the
  no-ticket fleet, other-ticket devices for themselves.
- **Retune** (`run_tuning.py`): min telemetry 7 -> 14 days, text model min_df 1, alert root cause = random forest
  on telemetry + system events, bootstrap tier cut-offs. Algorithm unchanged (Extra Trees, device profile).
- **Training set:** 12,706 devices: 949 device-health, 3,533 other-ticket, 8,224 healthy controls.
- **W37 headline (new target, 4,204 devices, 334 positives):** ROC-AUC **0.718** (0.690-0.747), PR-AUC 0.261, fleet
  PR-AUC 0.015; hardware-model rate 0.709 (p = 0.43); runner-up Random Forest 0.717. Not comparable with the old
  0.800, which excluded other-ticket devices. Backtests (fleet ROC-AUC): 0.756 / 0.752 / 0.757.
- **D11 trade-off** (same data, with vs without other-ticket negatives): device health vs other tickets +0.06-0.08
  (selection weeks and W38-W41, p = 2e-8), vs healthy devices -0.02 to -0.04, vs everyone about -0.01 (n.s.).
  Fleet PR-AUC: lower on W37 (0.016 vs 0.028), higher on W38-W41 (0.016 vs 0.008, CI includes 0).
  `results/d10_d11_negatives.md`, `results/m5_frozen_new_weeks.md`.
- **M5 prospective (W38-W41):** current model 0.768 vs healthy devices / 0.747 vs everyone; frozen 13 Sep model
  0.694 / 0.686; hardware-model rate 0.738 / 0.720 (current beats the rate, p = 0.015 / 0.024).
- **RQ results on S0 data** (before D10 / D11): S2 log anomaly ~ simple Critical-event rule; S3 log + metric fusion
  +0.017 (just under the +0.02 rule); S4 log templates lift blast radius to 0.749, within-model 0.54-0.56.
- **Changelog:** `outputs/RESULTS_CHANGELOG.md` ("D10 + D11 + retune"); old reports in
  `outputs/thesis/results_pre_d11/`, old tuning in `artifacts/pre_d11/`.
- **Open:** S1-S4 not yet rerun on the D10 / D11 target; Orion top-up pull for devices whose first ticket is in
  W38 / W39 / W41 (they mostly lack telemetry); gold labels (D6); hand checks (M8, S5).

## 1. What the tool does

It predicts which end-user PCs (Windows and Mac laptops and desktops) are likely to get a **device-health
ServiceNow ticket** soon: disk, crash or freeze, slowness, boot or power, or a hardware fault. It works from
**Orion device telemetry**. For each alert it explains why, suggests a likely root cause and similar past incidents,
and gives support engineers a daily ranked watch-list in a Streamlit dashboard. A second part, the **triage queue**,
takes already-open tickets and estimates whether each one is really a hardware problem.

## 2. Data

| Source | What | Range | Size |
|---|---|---|---|
| ServiceNow tickets | 291,885 ticket rows on 22,047 devices: title, description, category, close notes, close code, assignment group, serial | Opened 26 Aug - 4 Oct 2026. **W38 and W39 missing** (the pull dropped on a VPN outage); W40 partial | Raw 1.6 GB JSONL -> `artifacts/incidents.parquet` (93 MB) |
| Orion, 4 core tables | `device_performance_daily_summary` (perf score, CPU, CPU kernel, CPU queue, memory, memory pressure); `device_daily_detail` (disk used %, disk free, uptime, device attributes); `device_performance_event_daily_summary` (events: total, network latency, app-crash, memory, network outage); `application_crash_daily_log` (crash count) | 27 Jul - 13 Sep 2026 | 552,844 device-days, 12,781 devices -> `artifacts/telemetry.parquet` (4.3 MB) |
| Orion, 13 extra tables (battery, drivers, Wi-Fi, system events, installed apps, ...) | Pulled **only for ticket devices** | Same | Most of the 25 GB raw pull in `data/monthly_pull/`. **Not used for prediction**: controls lack them, so the model would learn "has these tables = has a ticket" (a leak) |
| Devices | 2,781 ticket devices (`incident_pull`) + 10,000 random devices with no ticket (`control_pull`) | - | `artifacts/devices.parquet` |
| Fleet size | Distinct devices reporting to Orion: **367,084** (BigQuery count, 4.1 GB scan) | 27 Jul - 13 Sep | Used for fleet-scale numbers |

- **Linking:** tickets are linked to devices by hostname and serial number (serial adds 249 tickets); junk and shared
  serials are ignored. Only **849 of 67,841 device-health tickets** link to an Orion device, the biggest data
  limitation.
- **Weeks:** W35 (24-30 Aug) and W36 (31 Aug - 6 Sep) are used to choose every setting. **W37 (7-13 Sep) is locked**
  and only used to report results.
- **BigQuery:** the Orion views are not date-partitioned, so every query scans the full history of the columns it
  reads. Query project `<bigquery-project>`; source `<bigquery-dataset>`.

## 3. Pipeline (`python run_pipeline.py`, about 4 minutes)

`ingest -> labels -> features -> model -> graph -> memory -> predict -> triage`. Use `--from <step>` to resume.

### Step 1: Ingest (`orion_ew/ingest.py`)
- Raw SNOW + Orion JSONL -> compact Parquet.
- Parses Orion text values ("1-4" -> 2.5, "C: 34%" -> 34, "Less than 1 day" -> 0.5, "[no results]" -> missing).
- Removes duplicate device-days.
- Links tickets to devices by hostname and serial.

### Step 2: Labels (`orion_ew/labels.py`)
- **Issue type:** keyword rules over title, description and category, 10 classes:
  - device-health: Disk / Storage, Crash / Freeze, Performance / Slowness, Boot / Power, Hardware Fault;
  - other: Peripheral / Accessory, Network, Access / Account, Software / Application, Other.
  - "Live caption" tickets are forced to Software (they were mislabelled through the word "driver").
- **Resolution (what fixed it):** keyword rules over the fix part of the close notes, 12 classes (Hardware replaced,
  Reimage, Disk cleanup, Restart, Driver / patch, Software fix, Access fix, Network fix, Auto-cleared, Known problem,
  User guidance, Unresolved).
- **Text model "Signal A":** TF-IDF (1-2 word n-grams) + Logistic Regression (C=10) predicts P(the fix is a hardware
  fix) from the ticket text. AUC 0.987 on a random split, 0.985 on unseen ticket templates, 0.972 with a stricter
  template split (decision D1 still open).

### Step 3: Features (`orion_ew/features.py`)
- **Positives:** each device's first ticket. The reference date is the ticket date; the telemetry window ends **3 days
  before** it.
- **Negatives:** the 10,000 controls (9,270 after the coverage filter), with reference dates drawn from real ticket
  dates.
- **Window:** 30 days before to 3 days before the reference date, both ends kept = **28 days**; a device needs **at least 3 days** of data (tuned 12 Oct, v4).
- **Features:** 15 metrics x 9 statistics = **135 telemetry features**.
  - Level statistics: mean, min, max, first, last.
  - Trend statistics: standard deviation, change, slope, CUSUM (sustained drift in the bad direction).
- **Device profile:** 4 codes (model, manufacturer, chassis, OS).
- **Training set:** 501 device-health positives (123 / 213 / 165 in W35 / W36 / W37), 9,270 controls, 2,671 devices
  with any ticket.
- **Feedback rows** from engineers join here through `feedback.usable()` (see change 13).

### Step 4: Model (`orion_ew/model.py`, `estimators.py`, `calibration.py`)
- **Algorithm:** Extra Trees (balanced class weights, min leaf 5), **2,000 trees** in production (P12; tuning used
  400).
- **Profile:** target-encoded (each model / OS becomes its cross-fitted ticket rate) before the trees.
- **Calibration:** Platt scaling, fitted on 5-fold out-of-fold scores of the training weeks only. W37 never reaches
  the calibrator (enforced in code).
- **Tiers (P2, alert budgets):** among devices with no open or recent ticket, the top 10 a day are High and the top
  50 are Elevated (`config.ALERT_CAPACITY`). Devices with an open or recent ticket that score at least as high are
  "Known problem" and do not use the budget (P4). The old probability tiers (Critical >= 0.80) are kept only in the
  thesis studies.
- **Targets:** "device-health ticket" (main) and "any ticket".
- **Model card:** permutation importance (ROC-AUC drop on the unseen week when a signal is shuffled).
- **Exports:** W37 predictions and the cross-week out-of-fold predictions (hashed device IDs, all baseline scores)
  go to `artifacts/eval/`.

### Step 5: Knowledge graph (`orion_ew/graph.py`)
- **Symptoms:** 30 named symptoms. A device has one when a feature is beyond the 80th percentile of healthy
  devices.
- **Patterns:** single symptoms and pairs seen on >= 30 devices, scored by lift.
- **Graph:** 15,529 nodes (devices, incidents, symptoms, issue types, fixes, hardware models), 36,757 links.
- **Explainer:** the "cases" method takes the 30 most similar past cases and returns the likely issue and usual fix.

### Step 6: Root-cause memory (`orion_ew/memory.py`)
A case library of 2,228 past incidents with a known fix, used in two modes:
- **Mode B (new ticket):** text Logistic Regression (C=3, balanced) predicts the cause; reference incidents are found
  by ticket-text similarity only (P6; the 10% telemetry share added nothing).
- **Mode Cd (alert, no ticket yet):** telemetry-only retrieval (PCA-whitened distance, 10 components, nearest 1
  case, blended 20% with the cause frequencies) over 6 device causes. **Not shown on alerts** (P3): it ties the
  baseline.

### Step 7: Predict (`orion_ew/predict.py`)
- Scores every monitored device with the window ending on the latest day: **11,934 scored; 10 High + 40 Elevated
  new warnings and 148 known problems**.
- Each alert gets:
  - "unusual readings" (distance from the healthy fleet, weighted by importance);
  - **Shapley reasons** (permutation-sampling Shapley, 128 permutations, 200 healthy background devices, 16
    players = 15 signals + profile);
  - a knowledge-graph pattern, **only from the 45 patterns that held on an unseen week** (P5);
  - likely issue **"Disk / Storage" only when the disk is >= 90% used**, otherwise "Unknown" (P3);
  - a recommended action. No telemetry root cause or reference incidents (P3).
- Writes `artifacts/alerts.parquet` and `artifacts/shap_alerts.parquet`.

### Step 8: Triage (`orion_ew/triage.py`)
- Covers **63,283 open tickets**, 376 of them with telemetry.
- Risk = text model only (the fusion study chose "text only").
- Root cause from mode B.
- **Misrouted flag:** software category AND text >= 0.6 AND telemetry risk >= 0.5. It fires on **1 ticket**.

### Separate tools
- **`python run_tuning.py`** (about 15 min): studies 1-11; writes `artifacts/tuned_params.json` and
  `outputs/tuning/`.
- **`python3 -m orion_ew.monitoring`:** drift report -> `outputs/monitoring/`.
- **Thesis analyses** -> `outputs/thesis/results/`: `orion_ew/backtest.py`, `ablation.py`, `importance.py`,
  `shapley.py`, `issue_type.py`, `root_cause_eval.py`, `retrieval_eval.py`, `kg_eval.py`, `feedback_sim.py`,
  `model_card.py`, and `reports.py` (`rq1_core`, `capacity`, `stability`, `lead_time`, `learning_curve`).
- **Audits:** `scripts/run_audits.py` (T08-T11) -> `outputs/thesis/checks/`.
- **Labelling:** `scripts/sample_for_labelling.py` (400-ticket gold sample + guide) and `scripts/misrouted_review.py`
  (50-ticket review + scorer).
- **Fleet count:** `scripts/fleet_count.sql`.

## 4. Dashboard (`streamlit run dashboard/app.py --server.port 8601`)

| Section | Page | Shows |
|---|---|---|
| Monitor | Command Center | Headline numbers, alert summary |
| | Early-Warning Alerts | Ranked alert list |
| | Device 360 | Risk, Shapley "Why the model scored it high", "Unusual readings", knowledge graph, root cause + references, telemetry trends, ticket history, feedback form |
| Investigate | Triage Queue | Open tickets ranked by text risk |
| | Knowledge Graph | Symptom -> issue -> fix flows, patterns |
| Govern | Model Performance | ROC, precision at k, Sample / Fleet switch, capacity chart, lead time with CI band, importance with CIs, calibration, tiers |
| | Monitoring | Drift status, alerts per day, PSI heatmap, freshness, calibration |
| | Tuning & Selection | All tuning studies |
| | Feedback & Learning | Verdicts, field precision, retrain button |

## 5. Tuning studies (what was compared, what won)

Protocol: choose on W35 <-> W36 (train on one week, test on the other, both ways); W37 is only reported. A more
complex option is adopted only if it gains **>= +0.02 and wins on both selection weeks**.

| # | Study | Compared | Winner | Note |
|---|---|---|---|---|
| 1 | Window | Lookback 21/30 days x minimum data 3/7/14 days | 21 days, >= 7 days | All runners-up tied |
| 2 | Predictor | 10 families, 297 settings: Dummy, Gaussian NB, Logistic Regression, Linear SVM, SGD, KNN, Decision Tree, Random Forest, Extra Trees, Hist Gradient Boosting. LightGBM / XGBoost ready but **not installed** | Extra Trees (CV AUC 0.688) | RF 0.685, KNN 0.646, HistGB 0.652, LR 0.606; top options tied |
| 3 | Text model | 7 families, 264 settings | Logistic Regression C=10 (0.985 on unseen templates) | Top 5 tied |
| 4 | Knowledge graph | Pattern vs cases method x thresholds | Cases, p80, k=30 | Beats the pattern settings; does not beat the majority-issue baseline |
| 5 | Fusion (triage) | 16 ways to combine text + telemetry | **Text only** | Stacking / weighted blends tied; simplest wins |
| 7 | Root cause | 1,933 settings (813 + 813 + 307 over modes C / Cd / B) plus 363 feature-set rows: 15 similarity measures x k x weighting, 26 classifiers, text / hybrid / late / early fusion, stacking, prior blend | B: text LR; Cd: PCA k=1 + prior 0.2 | Telemetry adds nothing for new tickets; extra Orion tables added nothing |
| 8 | Calibration | Calibrators x cut-off methods | Platt + fixed probability tiers | 3 of 4 tied |
| 9 | Onset features | Base vs + onset ("is a problem starting?") | **Not adopted** (-0.008) | |
| 10 | Device profile | Telemetry vs + profile | **Adopted (+0.041)** | Biggest single gain |
| 11 | Significance | Paired tests of each study's top 5 vs the winner | - | Most studies are statistical ties (2 selection weeks) |

## 6. Headline results (locked week W37: 3,100 devices, 165 positives; 95% CIs)

Numbers from the 400-tree model. The 2,000-tree pipeline gives ROC-AUC 0.7679 / PR-AUC 0.3048; the thesis reports
still need regenerating.

| Measure | Sample | Fleet (367k devices; 1 control = 116 devices) |
|---|---|---|
| ROC-AUC | **0.768** (0.732-0.804) | same |
| PR-AUC | 0.305 (0.240-0.377), base rate 0.053 | **0.026** (0.010-0.128), base rate 0.00048 (54x random) |
| Precision at top 25 | 84% | - |
| Precision at 10 alerts / day | 51% | **2.5%** |
| Precision at 100 alerts / day | 13% | **3.1%** (catches 13% of tickets) |
| High tier (top 10 a day) | 50% correct (39-63%) | **2.5%** correct (0-15%) |
| Elevated tier (top 50 a day) | 20% correct (17-23%) | **4.1%** correct (1-8%) |
| Calibration (ECE) | raw 0.125 -> Platt **0.010** | - |

**Against baselines (W37):**

| Method | ROC-AUC | PR-AUC |
|---|---|---|
| **Model (Extra Trees)** | **0.768** | **0.305** |
| Runner-up Random Forest | 0.764 (tie) | 0.292 |
| Hardware-model ticket rate | 0.761 (**tie**, p = 0.67) | 0.252 (model better, p = 0.016) |
| Logistic Regression, same 135 features | 0.608 | 0.091 |
| Single rules (disk %, perf score, crashes) | 0.46-0.50 | 0.05-0.06 |
| Random | 0.485 | 0.049 |

## 7. Analyses done (T08-T39)

| Task | What was checked | Result |
|---|---|---|
| T08 | Do ticket weekdays leak? | **No leak** (weekday-only AUC 0.50-0.54) |
| T09 | What is calibration fitted on? | Training-week out-of-fold scores only; W37 blocked in code |
| T10 | How controls were drawn; fleet count | 367,084 devices; every ticket device was included |
| T11 | Text-model split | 0.985 vs a stricter 0.972 (near-duplicate titles) |
| T12-T15 | Evaluation module, exports, baselines, core report | `outputs/thesis/results/rq1_core.md` |
| T16 | Ties in tuning | Most studies tied |
| T17-T18 | Fleet scale, capacity | See section 6 |
| T19 | Week-to-week stability | 0.718 / 0.739 / 0.768; CIs overlap |
| T20 | **Backtest** (train up to a date, score every device, wait) | Fleet ROC-AUC **0.757** (7 days) and **0.737** (14 days); devices with a recent ticket ~0.55 (barely predictable) |
| T21 | Lead time 1-14 days ahead | **Flat** 0.76-0.78: the model sees long-running state, not failure onset |
| T22 | Ablation, 27 variants | No profile: -0.059. Profile alone: 0.762 ROC-AUC but much worse PR-AUC. Trends add nothing; no single metric matters alone; performance and disk families matter |
| T23 | Permutation importance | Profile 0.122 >> network latency 0.019 > disk used 0.012 > disk free 0.009; the rest ~0 |
| T24 | Shapley vs dashboard drivers | Profile is the top reason for **87%** of alerts; drivers agree on 1.6 of the top 3 (chance 0.6) |
| T25 | LightGBM / XGBoost | **Blocked**: pypi.org unreachable; code ready |
| T26 | Learning curve | 0.715 -> 0.748 -> 0.760 -> 0.768 at 25 / 50 / 75 / 100% of data: levelling off |
| T27 | Onset features | Not adopted |
| T28 | Issue-type model | Not adopted; only disk is recognisable (top-1 0.503 vs 0.473 baseline, p = 0.125) |
| T29 | Gold-label sample | 400 tickets + 100 for a second person + guide; **waiting for human labels** |
| T32 | Misrouted review | 50 tickets exported; **waiting for human review** |
| T33 | Root-cause significance | New ticket **66.4% vs 50.3%** top-1 (p < 1e-13); alert **29.4% vs 29.4%** (p = 1) |
| T34 | Similar-incident retrieval | Text: 60% of the top 3 share the root cause (random 30%); embeddings 62%; telemetry part adds nothing; alerts 33% vs 26% random |
| T35 | Knowledge graph | 452 patterns, max lift 1.63; only 46 of 124 replicate on W37 (rank agreement 0.31) |
| T36 | Monitoring | Score stable (PSI 0.003 / 0.007); 10 crash features shifted (W34 crash spike leaving the window); status WATCH |
| T38 | Feedback simulation | Original feedback **hurt** the model; fixed in P1 |
| T39 | Model card | `outputs/thesis/model_card.md` (Mitchell et al. format) |

## 8. Every change made, in order

1. **Early bugs fixed:**
   - Orion range values like "1-4" were parsed as negative numbers.
   - Duplicate device-days came from overlapping weekly pulls.
   - The "monitor" (screen) pattern also matched "Monitoring" tickets.
   - Peripherals were split out of device-health.
   - A processing-fingerprint leak and a telemetry-density confound were removed.
   - The 13 extra tables were banned from prediction (leak).
   - Tickets after the last telemetry day are excluded.
2. **Git + secret hygiene** (T01, pre-commit hook). Git and tests were then paused on your instruction.
3. **Evaluation module** (`orion_ew/evaluation.py`): bootstrap / DeLong / Wilson CIs, fleet adjustment, capacity,
   tiers, PSI, McNemar, retrieval metrics.
4. **Prediction exports** (hashed device IDs) and **baselines** (`orion_ew/baselines.py`).
5. **Label fix:** the "Live caption" campaign was mislabelled device-health. Positives went from 540 to 501.
6. **Device profile adopted** (study 10, +0.041). Headline ROC-AUC 0.712 -> 0.768 (`outputs/RESULTS_CHANGELOG.md`).
7. **Fleet count** + fleet-scale reports + the dashboard Sample / Fleet switch.
8. **Permutation importance** replaced the in-sample importance in the model card and dashboard.
9. **Shapley reasons** for every alert, shown on Device 360. The old drivers were renamed "Unusual readings".
10. **LightGBM / XGBoost** added to study 2 (inactive until installed).
11. **Monitoring module** + Monitoring page.
12. **Complete model card**, read from the results reports, with a consistency check.
13. **P1, feedback fix** (`feedback.usable()`):
    - only a "Confirmed issue" on a device with no ticket becomes a training row;
    - confirmations on devices that already have a ticket are skipped (they were counted twice);
    - false alarms are tracked for precision but no longer trained on (they biased the random healthy sample).
14. **P12, stability:** 2,000 trees in production (`config.STABLE_TREES`); retraining noise 0.005 -> 0.002, same
    average AUC.
15. **Trackers:** `THESIS_STATUS.md` holds status, decisions, limitations, the product backlog and the issues log.
16. **M0:** model frozen (`outputs/thesis/FROZEN_MODEL.md`); all reports regenerated with 2,000 trees
    (`scripts/regenerate_results.py --changelog`).
17. **Q7, product made consistent with the findings:** P2 alert-budget tiers (Critical dropped), P3 disk-only issue
    and no telemetry root cause on alerts, P4 "Known problem" tier, P5 replicating KG patterns only, P6 text-only
    ticket references. Dashboard, monitoring and model card updated.
18. **New analyses (no new data):** M1 telemetry beyond device type (`beyond_type.py`), M3 linkability control
    (`linkability.py`), M8 error analysis (`error_analysis.py`).
19. **v2 RQ work on the logs already on disk (ticket devices only):** S1 Drain3 templates (`logs.py`), S2 log
    anomaly detection (`log_anomaly.py`), S3 log + metric fusion (`log_fusion.py`), S4 KG blast radius
    (`kg_impact.py`), S5 Qdrant vector DB + grouping (`vectordb.py`).
20. **S0 pull script** (`scripts/pull_option_a.py`): dry run by default; $37.77 with event text.

## 9. Key limitations

- Only 3 weeks of data and 1 locked test week, so most comparisons are statistical ties.
- Keyword labels, not yet checked against human labels.
- Weak linking (849 of 67,841 tickets), so fleet precision is a lower bound.
- About 3% precision at fleet scale: a ranking aid, not an alarm.
- Recognises long-running state, not failure onset.
- The device profile dominates; the model ties the hardware-model baseline on ROC-AUC.
- Telemetry can't name root causes or issue types (except a nearly full disk).
- Telemetry adds a modest signal beyond device type (same-model ROC-AUC about 0.60, M1).
- Most of the signal is device-health specific, not "ticket-prone device" (0.68 vs other tickets, M3).
- Knowledge-graph patterns are weak and unstable.
- Devices with a recent ticket are barely predictable.
- Event logs exist only for ticket devices until the S0 pull, so RQ1-RQ3 results are interim.

## 10. Pending

**Product backlog (`THESIS_STATUS.md` section 6):**

| # | Item |
|---|---|
| P7 | Redesign the misrouted flag (after the D7 review) |
| P8 | Put monitoring, Shapley and the model card into `run_pipeline.py` |
| P9 | Dashboard: backtest view, PR curve, baselines |
| P10 | Daily run script |

(P2-P6 and the 2,000-tree report rerun are done.)

**Data pull (option A chosen):** `python3 scripts/pull_option_a.py --message --approved`: all 17 tables, one pass
each, 27 Jul - 9 Oct, monitored devices + every SNOW ticket device found in Orion. Dry run: **6,043 GB, $37.77**
(with event text for Drain3; $32.62 without). Needs your spend confirmation, and D3 before the SNOW W38-W41 pull.

**Decisions waiting on you:**

| # | Decision |
|---|---|
| D3 | Rotate the SNOW password |
| D4 | Confirm the $37.77 spend for the option A pull |
| D6 | Hand-label the gold sample |
| D10 | Keep virtual machines in scope? |

**Deferred on your instruction:** git, tests (T02-T07), anonymisation (T41), figures / tables / thesis runner /
README (T42-T47).
