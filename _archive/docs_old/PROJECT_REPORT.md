# Orion Early Warning: detailed project report

*M.Tech thesis project, Walmart. Report date: 10 Oct 2026. Data: Orion telemetry 27 Jul - 9 Oct 2026, ServiceNow
tickets to 10 Oct 2026, labels to 13 Sep 2026. Every number below comes from a file in `outputs/thesis/results/`
(named in each section). Live trackers: `THESIS_STATUS.md` (tasks, decisions, limitations, issues) and
`docs/STATUS_FOR_HANDOFF.md`.*

---

## 1. Summary

**What it is.** A tool that joins ServiceNow (SNOW) tickets with Orion (Tanium) device telemetry, learns what a
computer looked like in the weeks before a device-health ticket, and each day ranks every monitored computer by its
risk of filing one. A dashboard shows the daily alert list (a fixed budget of new warnings per day), why each device
is flagged, a ticket triage queue with root-cause suggestions, a knowledge graph, model performance and monitoring.

**Headline results** (locked test week W37, 7-13 Sep; 4,197 devices, 334 with a device-health ticket):

| Question | Answer |
|---|---|
| Can telemetry warn before a device-health ticket? | Yes, modestly: ROC-AUC **0.714** (0.686-0.740), PR-AUC 0.263 (3.3x the 8.0% base rate); top 25 = 76% correct (sample scale). |
| Does it beat simple rules? | Yes, by far (disk %, low performance score, app crashes: 0.48-0.52). |
| Does it beat "this hardware model files many tickets"? | Barely. On W37 they tie (0.710, p = 0.74). On the four weeks after training (M5, 1,250 device-health devices) the model is ahead against healthy devices (0.749 vs 0.736, p = 0.03) but tied against everyone (0.672 vs 0.664, p = 0.25). Within the same hardware model telemetry still ranks at 0.57 (CI excludes 0.5). |
| How early? | Flat from 1 to 14 days ahead (0.72-0.73): the model sees long-running device state, not the onset of a failure. |
| At fleet scale? | Fleet precision is low (about 5-13% for the top 10-50 alerts a day at fleet weight); it is a ranking aid, not an alarm. |
| RQ1: log sequence anomaly detection | Unsupervised log anomaly scores predict a **Critical event** 1-3 days ahead (PCA 0.700) only as well as the rule "a Critical event is already in the window" (0.695); for **device-health tickets** they are near chance (0.51-0.55). |
| RQ2: log + metric fusion | Early fusion helps on every fold (+0.017 / +0.009 on the selection weeks, +0.020 on W37, p = 5e-5) but the mean selection gain (+0.013) is below the +0.02 adoption rule, so production keeps metrics only. |
| RQ3: knowledge graph and blast radius | Shared factors (drivers, app versions, log templates) replicate across weeks (892 of 1,000 implicated factors keep lift > 1), but beyond device type they add little (within-model 0.52-0.53). |
| Vector-DB incident grouping | For a new ticket, a past ticket with the same root cause is in the top 3 for 86-90% (random 45%); embeddings and TF-IDF tie on the selection week, so TF-IDF stays. |
| Ticket root cause (text) | Top-1 63.7% vs 42.2% for the baseline, top-3 89.7% vs 69.6% (p < 1e-26). Telemetry-only root cause for alerts: top-3 no better than the baseline. |

**Honest bottom line.** Telemetry carries a real but modest early-warning signal that is mostly about stable device
state and device type; logs add a small, consistent gain that falls just short of the pre-set adoption bar; the
strongest, clearly significant value is on the ticket side (text-based root cause, similar incidents, triage). The
product is built around those facts: budgeted alert lists, no telemetry root-cause claims, explanations labelled
as context.

---

## 2. Goal and research questions

Approved research questions (fixed):

| RQ | Question | Where answered |
|---|---|---|
| RQ1 | Can log **sequence anomaly detection** warn of device problems? | S1, S2 (section 9) |
| RQ2 | Does **fusing logs with metrics** improve early warning? | S3 (section 10) |
| RQ3 | Can a **knowledge graph** link anomalies to impact (blast radius)? | S4, KG (section 11) |
| Title | **Vector-DB incident grouping** | S5 (section 12) |

The core predictor ("will this device file a device-health ticket?") is the base all four build on (section 8).
Deviations from the original plan (V1-V7) are stated in thesis chapter 1.

---

## 3. Data

### 3.1 Sources

| Source | What | Access |
|---|---|---|
| ServiceNow | Tickets: title, description, close notes, category, opened date, state, device (`cmdb_ci`), serial | SNOW REST API, per ISO week (`scripts/pull_snow_weeks.py`) |
| Orion (Tanium) | Daily device telemetry and logs, 17 tables | BigQuery `<bigquery-dataset>`, queried from `<bigquery-project>` |

### 3.2 Pulls and cost

| Pull | Scope | Size | Cost (list) |
|---|---|---|---|
| Earlier pulls (to 13 Sep) | 4 core tables for 10,000 random controls; 17 tables for 2,781 ticket devices | | earlier |
| **S0 option A** (9-10 Oct) | All 17 tables, 27 Jul - 9 Oct, 16,211 devices (monitored + every SNOW ticket device found in Orion by hostname or serial); logs filtered to Critical / Error / Warning on System, Application, Storage, Kernel | ~6,067 GB scanned, 5.4 GB on disk, weekly folders | **$37.9** |
| **SNOW W38-W41** (10 Oct) | 105,267 / 104,564 / 100,725 / 92,000 tickets (W41 to 10 Oct) | ~1.9 GB | free |
| **Orion top-up** (10 Oct) | 4 core tables for 6,897 more SNOW ticket devices found through the new weeks | 92.8 GB scanned, 46 MB | **$0.58** |

The Orion views are not partitioned by date, so every query scans the whole column history; each table is
therefore pulled once, for all devices, over the whole window. Rows are split into
`data/monthly_pull/option_a/orion_week_YYYY-Www/<table>.jsonl.gz` with `.done` markers (resumable).

### 3.3 After ingest

| Item | Count |
|---|---|
| Device-days of core telemetry | 1,564,336 on 23,108 devices |
| Unique SNOW tickets | 669,597 |
| Tickets linked to an Orion device | 17,153 (9,251 by hostname, 7,902 by serial) on 6,410 devices |
| Virtual machines excluded (D10) | 1,054 of the S0 devices |
| Training set (labels to 13 Sep) | 12,719 devices: **949 device-health**, 3,533 other-ticket, 8,237 clean controls |
| Locked test week W37 | 4,197 devices, 334 device-health |

Linking is the main bottleneck: only tickets whose device is in Orion can be used (most SNOW tickets are about
servers, network gear, accounts or have no device), so all precision numbers are lower bounds.

### 3.4 The 15 daily metrics and 135 features

From the 4 core tables: performance score, CPU use, CPU kernel time, CPU queue, memory use, memory pressure, disk
used %, disk free, uptime, performance events (total, network latency, app crash, memory, network outage) and app
crashes. For each, over a **21-day lookback ending 3 days before** the reference date (18 days of data, at least 14
present): level (mean, min, max, first, last) and trend (std, change, slope, CUSUM) = 135 features, plus 4
device-profile codes (hardware model, manufacturer, chassis, OS; target-encoded).

---

## 4. Labels

- **Issue type** by keyword rules on ticket text. Device-health = Disk / Storage, Performance / Slowness, Crash /
  Freeze, Boot / Power, Hardware Fault. Peripherals, network, access and software are not device health.
- **Root cause** (12 classes) from the close notes ("Resolution notes:" / "Action taken:" sections).
- **Reference date:** the first device-health ticket of a device (D11; before, the first ticket of any kind, which
  mislabelled 89 devices that had an other ticket first).
- **Negatives (D11):** clean controls (random Orion devices with no ticket in any pulled week) **and** devices whose
  tickets are all other types. Controls get reference dates drawn from the positives' dates.
- **Label cut-off:** tickets after 13 Sep (`config.LABEL_END`) are never labels, so W35 / W36 choose settings and
  W37 stays the locked test week; W38-W41 are only used for the prospective test (M5).
- **Text model ("Signal A")**: Logistic Regression on TF-IDF, 84,323 labelled tickets, predicts "the fix will be a
  hardware fix". ROC-AUC 0.975 on unseen ticket topics (headline, near-duplicates merged), 0.987 on unseen templates,
  0.989 random split.
- **Not yet validated against hand labels** (gold sample prepared, waiting on labellers; D6 / M10).

---

## 5. System architecture

```mermaid
flowchart LR
    subgraph Sources
        S[ServiceNow API] --> RAW
        O[Orion BigQuery] --> RAW[(weekly JSONL)]
    end
    RAW --> I[1 Ingest] --> L[2 Labels + text model] --> F[3 Features] --> M[4 Model]
    M --> G[5 Knowledge graph] --> R[6 Root-cause memory] --> P[7 Predict] --> T[8 Triage]
    T --> SH[9 Shapley reasons] --> MO[10 Monitoring] --> C[11 Model card]
    P --> D[Dashboard]
    T --> D
    MO --> D
    Q[(Qdrant vector DB)] --> D
    FB[Engineer feedback] --> F
```

| Component | File | Job |
|---|---|---|
| Ingest | `orion_ew/ingest.py` | Parse and clean telemetry, de-duplicate device-days, link tickets by hostname then serial |
| Labels | `orion_ew/labels.py` | Issue type, root cause, text model |
| Features | `orion_ew/features.py` | Telemetry store (VMs dropped), training set, 135 features |
| Model | `orion_ew/model.py`, `estimators.py`, `calibration.py` | Extra Trees (2,000 trees), Platt calibration, alert budgets, model card |
| Knowledge graph | `orion_ew/graph.py` | Symptoms, devices, models, incidents, issues, fixes; mined symptom patterns |
| Root-cause memory | `orion_ew/memory.py` | Case library; text classifier for new tickets; telemetry classifier for alerts (thesis only) |
| Predict | `orion_ew/predict.py` | Score every device daily; tiers, unusual readings, disk flag, actions |
| Triage | `orion_ew/triage.py` | Rank open tickets, root cause, similar incidents, misroute flag |
| Explanations | `orion_ew/shapley.py` | Permutation Shapley values per alert |
| Monitoring | `orion_ew/monitoring.py` | Feature / score drift (PSI), freshness, calibration, alert volume |
| Model card | `orion_ew/model_card.py` | Mitchell et al. card from the thesis results (checks its AUC against them) |
| Vector DB | `orion_ew/vectordb.py` | 291,885 tickets in local Qdrant (all-MiniLM-L6-v2) |
| Log analyses | `logs.py`, `log_anomaly.py`, `log_fusion.py`, `kg_impact.py` | S1-S4 |
| Tuning | `orion_ew/tuning/*`, `run_tuning.py` | 11 selection studies |
| Dashboard | `dashboard/app.py`, `views/*` | 9 pages (Streamlit) |

Run: `python3 run_pipeline.py [--refresh]` (about 25 minutes with monitoring), `python3 run_tuning.py` (about 40
minutes, then reruns the pipeline), `python3 scripts/regenerate_results.py --changelog` (all thesis reports),
`streamlit run dashboard/app.py --server.port 8601`.

---

## 6. Evaluation protocol

1. **Choose on W35 <-> W36** (train on one week, test on the other, both ways). **W37 is locked**: never used to
   choose anything; reported once.
2. **Adoption rule:** a change is adopted only if it gains at least **+0.02 ROC-AUC on average and wins on both**
   selection folds. Ties go to the simpler option.
3. Every number has a 95% CI (stratified bootstrap, 2,000 resamples; Wilson for proportions; DeLong for paired
   AUCs) and a baseline.
4. **Two scales.** *Sample*: all ticket devices + the random healthy sample (rich in tickets). *Fleet*: each healthy
   control is weighted to the eligible no-ticket Orion fleet (367,084 devices; about 1 control = 113 devices);
   other-ticket devices count as themselves.
5. **Prospective checks:** backtests (train up to a date, score everything, wait) and M5 (a model frozen on 13 Sep
   scored on W38-W41).
6. Headline changes are logged in `outputs/RESULTS_CHANGELOG.md`; old reports are kept (`results_pre_s0/`,
   `results_pre_d11/`, `results_pre_topup/`).

---

## 7. Model selection (tuning studies)

| # | Study | Compared | Chosen | Note |
|---|---|---|---|---|
| 1 | Window | 8 lookback x coverage settings | 21 days, >= 14 days of data | All runners-up statistically tied |
| 2 | Predictor | 10 algorithm families, exhaustive grids (297 combinations) | **Extra Trees** (balanced, min leaf 5, 2,000 trees in production) | Ties with Random Forest; LightGBM / XGBoost could not be installed (T25) |
| 3 | Text model | 7 families x TF-IDF grid, template-held-out CV | Logistic Regression (C = 10, 1-2 grams) | |
| 4 | Knowledge graph | symptom percentile x support x scoring | case-based, 80th percentile, support 30 | Only study whose winner is not tied |
| 5 | Ticket fusion | 16 ways to combine text and telemetry | **Text only** | Telemetry adds nothing to triage |
| 7 | Root-cause memory | 1,933 configurations | New ticket: text classifier; alert: random forest on telemetry + system events | Alert mode used in the thesis only |
| 8 | Calibration x tier rules | 8 x 5 | Platt; bootstrap cut-offs | ECE 0.012 on W37 |
| 9 | Onset features | base vs base + 15 onset | Not adopted | |
| 10 | Device profile | telemetry vs + profile | Adopted (+0.041 originally) | |
| 11 | Significance | ties for every study | | Most choices are statistical ties (only 2 selection weeks) |
| D10 / D11 | VMs, other-ticket negatives | before / after on the same test rows | Your decisions | Section 8.9 |

Rerunning all studies on the final data (10 Oct, twice) chose the same settings both times.

---

## 8. Results: the core predictor

### 8.1 Locked week W37 (`rq1_core.md`)

| Metric | Value |
|---|---|
| ROC-AUC | **0.714** (0.686-0.740) |
| PR-AUC | 0.263 (0.223-0.311); base rate 0.080 |
| Precision at top 10 / 25 / 50 / 100 / 200 | 0.80 / 0.76 / 0.62 / 0.56 / 0.36 |
| Calibration (Platt) | Brier 0.067, ECE 0.012; mean predicted 0.073 vs observed 0.080 |
| Fleet PR-AUC | 0.054 (0.033-0.097) vs fleet base rate 0.0011 |

### 8.2 Against baselines (W37)

| Method | ROC-AUC | PR-AUC | DeLong p vs model |
|---|---|---|---|
| **Model (Extra Trees)** | **0.714** | **0.263** | - |
| Hardware-model ticket rate | 0.710 | 0.239 | 0.74 |
| Runner-up: Random Forest | 0.701 | 0.265 | 0.08 |
| Logistic regression, same features | 0.587 | 0.108 | 1e-13 |
| Rule: low performance score | 0.517 | 0.085 | 3e-21 |
| Rule: disk used % | 0.498 | 0.084 | 1e-27 |
| Random | 0.491 | 0.076 | 2e-23 |
| Rule: app crashes | 0.480 | 0.080 | 6e-40 |

### 8.3 Alert budgets and capacity (`capacity.csv`, model card)

Tiers are budgets, not probability cut-offs: **High = top 10 new warnings a day, Elevated = top 50**, among devices
with no open or recent ticket; devices with one are listed as "Known problem".

| Alerts a day (7 days) | Sample precision (95% CI) | Recall | Fleet precision (95% CI) |
|---|---|---|---|
| 5 | 0.63 (0.46-0.77) | 0.07 | 0.13 (0.08-0.74) |
| 10 | 0.60 (0.48-0.71) | 0.13 | 0.13 (0.08-0.21) |
| 20 | 0.46 (0.38-0.54) | 0.19 | 0.14 (0.05-0.21) |
| 50 | 0.25 (0.21-0.30) | 0.26 | 0.06 (0.04-0.12) |
| 100 | 0.20 (0.17-0.23) | 0.41 | 0.06 (0.03-0.07) |

Fleet numbers are very uncertain: each sampled healthy device stands for about 113 real ones, so one more healthy
device near the top moves fleet precision a lot (fleet PR-AUC was 0.015 in the previous run with almost the same
model).

### 8.4 Stability across weeks (`stability.csv`)

| Train -> test | Positives | ROC-AUC | PR-AUC (lift) |
|---|---|---|---|
| W35 -> W36 | 385 | 0.698 (0.671-0.724) | 0.177 (2.5x) |
| W36 -> W35 | 230 | 0.688 (0.654-0.721) | 0.166 (2.2x) |
| W35+W36 -> W37 | 334 | 0.714 (0.686-0.740) | 0.263 (3.3x) |

### 8.5 Backtests: the product as it would have run (`backtest.md`)

Train on what was known on the as-of day, score every monitored device, wait, count new device-health tickets
(devices with no recent ticket).

| Backtest | Tickets | Fleet ROC-AUC | Hardware-model rate |
|---|---|---|---|
| 30 Aug, 7 days | 384 | 0.753 (0.729-0.777) | 0.713 |
| A: 6 Sep, 7 days | 334 | 0.745 (0.718-0.771) | 0.745 |
| B: 30 Aug, 14 days | 716 | 0.755 (0.736-0.773) | 0.714 |

Devices with a recent ticket are barely predictable (about 0.55; L5).

### 8.6 Lead time (`lead_time.csv`)

ROC-AUC 0.729 at 1 day, 0.722 at 3 days, about 0.72 out to 14 days ahead: flat. The model reads long-running state
(how a device has been), not a failure starting (L3). Trend-only features reach 0.633; onset features were not
adopted.

### 8.7 What drives the score

- **Ablation** (`ablation.md`): removing the device profile or the telemetry hurts on every week; no single metric
  family matters alone; no variant meets the adoption rule.
- **Permutation importance** (`permutation_importance.md`, W37 ROC-AUC drop when shuffled): device profile 0.071
  (0.054-0.088); every single telemetry metric 0.006 or less (network latency events, CPU use, CPU queue, disk free,
  uptime lead), most CIs include 0. The telemetry signal is spread across many correlated metrics: no one metric
  matters alone, but together they add +0.03 PR-AUC over the profile (M1).
- **Shapley** (`shap_agreement.md`): the profile is the largest driver for 96% of alerts (34% of the positive
  Shapley mass). The dashboard's "unusual readings" agree moderately with the model's own reasons (top-1 telemetry
  driver 97%), so both are shown, labelled differently.
- **Learning curve** (`learning_curve.md`): +0.002 from 75% to 100% of the data: more weeks of the same data will
  not move ROC-AUC much.

### 8.8 Beyond device type (M1, `m1_beyond_device_type.md`)

| Pooled over 3 folds | ROC-AUC | Within the same hardware model |
|---|---|---|
| Full model | 0.698 | **0.573** (0.548-0.600) |
| Telemetry only | 0.664 | 0.570 (0.546-0.596) |
| Profile only | 0.653 | 0.505 |
| Hardware-model rate | 0.684 | 0.500 (by construction) |

Within a hardware model, telemetry still ranks devices above chance: a real signal beyond device type, but modest.

### 8.9 Which negatives? Linkability (M3) and D11

M3 (`m3_linkability.md`) showed a model trained on clean controls mostly learns "this device will file *some*
linked ticket": other-ticket devices vs clean controls 0.791 pooled, device health vs other tickets only 0.518.
Your decision **D11** added other-ticket devices as negatives. Same data, with and without them
(`d10_d11_negatives.md`, M5):

| | Clean controls only | + other-ticket devices (D11) |
|---|---|---|
| Device health vs other tickets (selection weeks, mean) | baseline | **+0.071** (both folds) |
| Device health vs other tickets (W38-W41) | 0.493 | **0.556** (p = 2e-35) |
| Device health vs clean controls | baseline | -0.02 to -0.04 |
| Device health vs everyone | W37: about -0.01 (n.s.); W38-W41: 0.660 | W38-W41: **0.672** (p = 0.001) |

So the headline is now measured against everyone (healthy and other-ticket devices); against healthy devices only
the same model scores 0.79-0.80 on W37 (M3 reference table). **D10** (exclude virtual machines) changed almost
nothing (+0.002) and removes devices without physical hardware from alerts.

### 8.10 Prospective test on W38-W41 (M5, `m5_frozen_new_weeks.md`)

The model frozen on 13 Sep (trained before S0) and the current model (labels to 13 Sep) score the four weeks after
the label cut-off. Positives: first device-health ticket in the period with no ticket in the 14 days before (new
warnings). Thanks to the Orion top-up, every week is now covered: **1,250 device-health, 5,535 other-ticket and
8,225 clean devices**.

| Contrast (ROC-AUC, 95% CI) | Frozen 13 Sep model | **Current model** | Hardware-model rate |
|---|---|---|---|
| vs clean controls | 0.692 (0.676-0.706) | **0.749** (0.735-0.762) | 0.736 (0.723-0.749) |
| vs other-ticket devices | 0.603 | 0.557 | 0.558 |
| vs everyone | 0.656 | **0.672** (0.657-0.687) | 0.664 (0.650-0.679) |

- Current vs frozen: better vs clean controls (p = 2e-16) and vs everyone (p = 0.04): **retraining matters**.
- Current vs hardware-model rate: ahead vs clean controls (p = 0.03), **tied vs everyone (p = 0.25)** and vs other
  tickets (p = 0.89). On new weeks the model's edge over device type is small.
- Per week vs clean controls: 0.779 (W38), 0.753 (W39), 0.735 (W40), 0.725 (W41, partial): accuracy fades as the
  weeks move away from training.
- Controlled D11 check (same data, with vs without other-ticket negatives): vs other tickets 0.493 -> **0.556**
  (p = 2e-35), vs everyone 0.660 -> **0.672** (p = 0.001), vs clean controls 0.772 -> 0.749 (p = 2e-13). D11 is the
  better choice for the real task (ranking a fleet that includes other-ticket devices).
- The frozen model is better than the current one vs other tickets (0.603 vs 0.557), but it differs in data, minimum
  coverage (7 vs 14 days) and VMs; the controlled check isolates D11.

---

## 9. RQ1: log sequence anomaly detection (S1, S2)

**S1 templates** (`s1_log_templates.md`): 131.7M Windows events + 55.7M event-detail events on 16,078 devices
(27 Jul - 9 Oct), stored as 37.0M runs; 39,469 raw messages -> 1,637 masked -> 140 Drain3 templates over 19 event
types + 11 event-detail categories. Orion's feed is curated (about 21 Windows event types; storage diagnostics
dominate), so sequences are short and repetitive (L24).

**S2 anomaly detection** (`s2_log_anomaly.md`; 15,070 devices, fit and test periods separated):

| Method | Critical event in 1-3 days | Device-health ticket in 3-9 days |
|---|---|---|
| PCA reconstruction error (counts) | **0.700** (0.690-0.709) | 0.532 |
| Isolation Forest | 0.672 | 0.537 |
| Local Outlier Factor | 0.630 | 0.511 |
| Markov chain surprise (sequence) | 0.609 | 0.549 |
| LSTM next-event surprise (sequence) | 0.585 | 0.540 |
| LSTM share outside top-5 | 0.611 | 0.538 |
| Baseline: event volume | 0.520 | **0.552** |
| Baseline: any Critical event in window | 0.695 | 0.521 |

**Answer to RQ1:** unsupervised log anomaly scores anticipate Critical events only as well as a one-line rule, and
sequence models (Markov, LSTM) are weaker than count-based detectors. For device-health tickets they are near chance
and below plain event volume. Logs are useful when used **supervised** (RQ2), not as unsupervised anomaly alarms.

---

## 10. RQ2: log + metric fusion (S3)

`s3_fusion.md`; production target (device health vs everyone), 12,719 devices, log features over the predictor's
window (templates seen on >= 20 devices).

| Method | W35 -> W36 | W36 -> W35 | W37 (locked) |
|---|---|---|---|
| Metrics only (production) | 0.698 | 0.688 | 0.714 |
| Logs only | 0.653 | 0.655 | 0.713 |
| **Early fusion (metrics + logs)** | 0.714 (+0.017, p = 0.004) | 0.698 (+0.009, p = 0.24) | **0.734 (+0.020, p = 5e-5)** |
| Late fusion (mean rank) | 0.695 | 0.693 | 0.732 |

**Answer to RQ2:** early fusion is better on every fold and significantly so on W37, but the mean selection gain
(+0.013) misses the +0.02 adoption rule, so production keeps metrics only. (On the earlier target, device health vs
clean controls, the gain was +0.017.) A larger pull with more weeks could settle it.

---

## 11. RQ3: knowledge graph, impact and blast radius (KG, S4)

**Production graph** (`kg.md`): 19,224 nodes (30 symptoms, 12,719 devices, 213 hardware models, 6,240 incidents,
issues, fixes) and 59,251 edges; 455 symptom patterns (support >= 30), 1 with >= 2x device-health lift. 170 of 242
patterns with lift > 1 on the selection weeks keep it on W37 (Spearman 0.45). Alerts show only replicating
patterns, labelled as context.

**S4 shared-factor graph** (`s4_kg_impact.md`): devices linked to hardware model, OS, driver versions (513k links,
6,465 versions), application versions (2.6M links, 43,004 versions) and log templates (75k links, 120 templates).

| | Value |
|---|---|
| Factors implicated on W35+W36 (Wilson lower bound above the base rate) | 1,006 (11 models, 1 OS, 377 drivers, 600 apps, 17 log templates) |
| Keep lift > 1 on W37 | 892 of 1,000 seen |
| Why-chains reach | 96% of W37 device-health devices |

Blast radius on W37 (devices sharing an implicated factor):

| Graph | Risk ratio inside vs outside | ROC-AUC | Within the same hardware model |
|---|---|---|---|
| Hardware model only (baseline) | 3.64 (2.98-4.45) | 0.655 | 0.500 |
| + Driver versions | 1.39 | 0.637 | 0.521 |
| + Application versions | 1.68 | 0.639 | 0.531 |
| + Log templates | 1.77 | 0.660 | 0.522 |
| All families | 1.40 | 0.650 | 0.532 (0.492-0.574) |

Top factors are one hardware model (OptiPlex Tower Plus 7010, lift 7-8 in both periods) and a cluster of
co-installed Citrix / remote-access versions on the same ~40 devices (one site profile, not 12 separate causes).

**Answer to RQ3:** the graph links tickets to concrete, replicating shared factors and reaches almost every
device-health device, but the impact signal beyond device type is small (within-model 0.52-0.53, CIs touch 0.5).
Drivers and app versions mostly mark device type and site. Useful for explaining and for scoping a rollout's blast
radius, not as an independent predictor.

---

## 12. Ticket side: vector DB, retrieval, root cause, triage

**S5 vector DB and grouping** (`grouping.md`): 291,885 tickets embedded (all-MiniLM-L6-v2) in a local Qdrant
collection with time, category, group, device and root cause.

| Method (W37, locked) | Recall@3 | Precision@3 | MRR |
|---|---|---|---|
| Embeddings (Qdrant) | 0.896 | 0.799 | 0.850 |
| TF-IDF cosine | 0.892 | 0.783 | 0.843 |
| Random, same category | 0.694 | 0.489 | 0.600 |
| Random past ticket | 0.445 | 0.209 | 0.344 |

Embeddings and TF-IDF tie on the selection week, so the product keeps TF-IDF. Grouping at cosine 0.80 (chosen on
W35 / W36) finds 40% of the ticket pairs ServiceNow links on W37 with cause purity 0.94 (random pairs 0.24; L28).

**Root cause** (`root_cause.md`, W37):

| Mode | Top-1 | Top-3 | Baseline top-1 / top-3 |
|---|---|---|---|
| New ticket (text) | **0.637** (0.603-0.670) | **0.897** | 0.422 / 0.696 (p < 1e-26) |
| Alert (telemetry only) | 0.340 | 0.772 | 0.264 / 0.789 (top-3 p = 0.54) |

So alerts show no telemetry root cause; only "Disk / Storage" when the disk is >= 90% used (precision 0.54 /
recall 0.70 on W37; L22). Issue type from telemetry is not adopted (top-1 0.563 vs 0.548 baseline; T28).

**Triage:** 116,494 open tickets ranked by the text model; 1,106 have telemetry; fusion with telemetry was tested
(study 5) and adds nothing. The misrouted-ticket flag fires on 1 ticket and needs redesign after a human review
(P7 / D7, skipped).

---

## 13. The product

**Daily run (10 Oct):** 19,990 devices scored as of 9 Oct; **50 new early warnings** (budget 50 a day; High =
top 10) and 20 known problems (open or recent ticket).

| Dashboard page | Shows |
|---|---|
| Command Center | Totals, tiers, top risks, trends |
| Early-Warning Alerts | Ranked list: tier, reasons, disk flag, recommended action, filters |
| Device 360 | Health charts against the healthy range, model's Shapley reasons, unusual readings, context pattern, feedback form |
| Triage Queue | Open tickets ranked, root cause, 3 similar past incidents with fixes |
| Knowledge Graph | Replicating patterns, network view |
| Model Performance | Sample / fleet toggle, ROC, **PR curve, model vs baselines, backtests (new)**, capacity, lead time, importance, calibration, budgets, limitations |
| Tuning & Selection | Every study's evidence and decision |
| Monitoring | Drift (PSI), freshness, calibration, alert volume. Status **WATCH**: two network-outage features shifted W39 -> W40; score PSI 0.003 (stable) |
| Feedback & Learning | Confirmations and false alarms; only new confirmations are trained on (P1) |

**Feedback loop:** engineers confirm or reject alerts and pick the root cause; confirmations of new devices become
training positives and enter the root-cause library; false alarms are tracked but not trained on (they would bias
the random control sample; L18).

**Security:** SNOW credentials in `.secrets/` (not in git); dashboard on localhost only. D3: the current service
credentials are kept (your decision); rotation recommended before any wider use.

---

## 14. Decisions

| # | Decision | Outcome |
|---|---|---|
| D1 | Text-model headline | 0.975 strict (0.987 template) |
| D2 | Critical tier | Dropped; budgets instead (P2) |
| D3 | SNOW credentials | Keep current (10 Oct) |
| D4 | Orion pull | Option A approved and done ($37.9) + top-up ($0.58) |
| D5 | LightGBM / XGBoost | Skipped (cannot install offline) |
| D6 | Gold labels | Waiting on you |
| D7 | Misrouted review | Skipped |
| D8 | Feedback design | Done as P1 |
| D9 | Packages | Qdrant, Drain3, sentence-transformers, PyTorch installed |
| D10 | Virtual machines | Excluded |
| D11 | Training negatives | Other-ticket devices added |

---

## 15. Limitations (full list: `THESIS_STATUS.md` section 4, L1-L30)

1. **Linking:** only tickets on Orion devices count; fleet precision is a lower bound (L1).
2. **Device type dominates** (L4, L20): the model ties the hardware-model rate on W37; beyond device type telemetry
   adds a modest 0.57 within-model.
3. **State, not onset** (L3): flat lead time; trends add nothing.
4. **Few weeks:** 3 labelled weeks (2 to choose, 1 locked), so most tuning choices are statistical ties (L6).
5. **Keyword labels**, not hand-checked (L8); gold labels pending.
6. **Fleet precision is low and unstable** (L2): ranking aid, not alarm; budgets cap the workload.
7. **Root cause from telemetry** is no better than the baseline (L14); only disk is recognisable (L13, L22).
8. **Logs:** curated feed, short vocabulary (L24); anomaly detection ~ simple rules (L25); fusion just below the
   adoption bar (L26).
9. **KG:** shared factors mostly mark device type and site (L27); patterns weak (L16).
10. **Drift:** the frozen model loses accuracy on new weeks; regular retraining is needed (L29).
11. **D11 trade-off** (L30): better at device health vs other tickets, slightly worse vs healthy devices.
12. **Top-up devices** have core telemetry but no logs, so S1-S4 use the S0 device set (16,211 minus VMs).

---

## 16. Problems found and fixed (selection; full log in `THESIS_STATUS.md` section 6)

| Problem | Fix |
|---|---|
| Orion range values ("1-4") read as negative; duplicated device-days | Parsed as midpoints; de-duplicated |
| Peripheral / access tickets counted as device health; "Live caption" campaign mislabelled | Taxonomy fixed |
| Extra tables only for ticket devices (a leak) | Never used for prediction until S0 pulled them for every device |
| Probabilities 3.5x too high; empty Critical tier | Platt calibration; budget tiers |
| Feedback loop hurt the model | Only new confirmations trained on (P1) |
| Retrain noise up to 0.014 AUC | 2,000 trees (P12) |
| W40 tickets would have replaced W37 as the test week | `LABEL_END` = 13 Sep |
| Other-then-device-health devices mislabelled | Referenced at their first device-health ticket (D11) |
| Fleet weights assumed every negative is a sampled control | Per-row weights (other-ticket devices count once) |
| VM exclusion would have inflated fleet weights | Excluded VMs count as ineligible |
| Report texts with a hand-typed "7 days" | Read the setting |
| M5 first rerun seemed to contradict D11 | Controlled same-data check added |
| New SNOW weeks' devices had no telemetry | Orion top-up pull |
| Top-up devices would look "log-silent" in S2-S4 | S2-S4 use the S0 device list |
| Model card stopped when its AUC differed from a stale report | Pipeline refreshes `rq1_core` first |

---

## 17. What is left

Nothing is left that the agent can do without you or that you have not deferred:

| Item | Who | Status |
|---|---|---|
| Gold labels: label 400 + 100 tickets (`outputs/labelling/`, guide in `docs/labelling_guide.md`) -> T30, T31 | You (2 people) | Waiting (D6 / M10) |
| Hand checks: M8 error sheet (130 rows), S5 group check (50), misrouted review (50) | You | Waiting |
| LightGBM / XGBoost (study 2 ready) | You: install packages | Blocked offline (T25) |
| Thesis outputs: figures, tables, `run_thesis.py` + `RESULTS.json`, data report, README (T42-T47) | Agent, when you ask | Deferred by you |
| Anonymisation before sharing (T41) | Agent, when you ask | Deferred by you |
| Tests, pinned environment, git commits, daily schedule (T02-T07, T37) | Agent, when you ask | Skipped by you |
| Publication approval | You / Walmart | Pending |
| Optional: a logs top-up for the 6,897 new devices (system-event table is most of the $38) | Your approval | Not needed for the RQs (their labels end 13 Sep) |

---

## 18. File map

| Path | Contents |
|---|---|
| `orion_ew/` | The product package (pipeline, analyses, tuning) |
| `dashboard/` | Streamlit app (9 pages) |
| `run_pipeline.py`, `run_tuning.py` | Entry points |
| `scripts/pull_option_a.py`, `scripts/pull_snow_weeks.py` | Data pulls (dry run by default) |
| `scripts/regenerate_results.py` | All thesis reports + changelog |
| `experiments/d10_d11_study.py` | D10 / D11 before-after study |
| `data/monthly_pull/` | Raw weekly data (not in git) |
| `artifacts/` | Pipeline outputs (models, alerts, triage, training set, Qdrant) |
| `outputs/thesis/results/` | Every thesis report (markdown + CSV + JSON) |
| `outputs/tuning/` | Every tuning study, every combination |
| `outputs/monitoring/` | Monitoring report |
| `outputs/RESULTS_CHANGELOG.md` | Headline changes with reasons |
| `THESIS_STATUS.md` | Task status, decisions, limitations, issues |
