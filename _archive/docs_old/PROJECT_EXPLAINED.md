# Orion Early Warning: the whole project explained from zero

*Written 11 Oct 2026 for someone who knows nothing about the project. Every number comes from a report in
`outputs/thesis/results/` or `outputs/tuning/` (named in brackets). The 9 Oct version of this guide is in
`docs/old/`. For the short technical write-up see `docs/PROJECT_REPORT.md`; for another engineer or agent see
`docs/AGENT_HANDOFF_REPORT.md`.*

---

## Contents

- **Part 1.** The big idea in one page
- **Part 2.** Words you need
- **Part 3.** The data: where it comes from, how it was pulled, what it looks like
- **Part 4.** From raw data to an alert: the pipeline, step by step
- **Part 5.** Every algorithm used, in plain words, and what it was compared with
- **Part 6.** How we test: the rules and the scores
- **Part 7.** Results: the predictor
- **Part 8.** Results: the three research questions and the vector database
- **Part 9.** Results: the ticket side (text, root cause, similar incidents, triage)
- **Part 10.** The big comparison table: what beats what
- **Part 11.** The product: dashboard, alerts, feedback, monitoring
- **Part 12.** Every report file and what it says
- **Part 13.** Decisions, limitations and mistakes we fixed
- **Part 14.** What is left, how to run it, where things are

---

## Part 1. The big idea in one page

**The problem.** Walmart's IT support gets hundreds of thousands of ServiceNow tickets. Some are about the computer
itself: a full disk, a slow PC, crashes, a PC that will not boot, broken hardware. We call these **device-health
tickets**. Usually the user notices first, then files a ticket, then an engineer fixes it.

**The idea.** Every Walmart PC also reports its health every day to a tool called **Orion** (built on Tanium): CPU
use, memory, disk, crashes, Windows event logs and more. If a PC's health data looks "sick" in the weeks before a
ticket, a model can learn that look and warn the support team **before** the user complains.

**What we built.**

1. A **predictor**: each day it gives every monitored PC a risk score for "will this PC get a device-health ticket
   soon?" and puts the top 10 (High) and top 50 (Elevated) new warnings on a list.
2. **Explanations**: why each PC was flagged (unusual readings, the model's own reasons, similar past cases).
3. A **ticket side**: for tickets that are already open, a text model, a root-cause guess and similar past
   tickets (with how they were fixed).
4. **Research answers** for the thesis: can Windows **logs** warn of problems (RQ1)? Do logs + metrics together
   work better (RQ2)? Can a **knowledge graph** show which shared factors (a hardware model, a driver version)
   spread risk (RQ3)? Can a **vector database** group duplicate tickets (title topic)?
5. A **dashboard** with 9 pages, monitoring and an engineer feedback loop.

**The honest one-line result.** Telemetry gives a real but modest early warning (ROC-AUC about 0.71 on the locked
test week), much better than simple rules, but most of its power comes from **what kind of PC it is** (the hardware
model) and long-running state, not from a failure starting. Logs help a little. The strongest results are on the
ticket side (text root cause: first guess right 64% vs 42% for the simple baseline).

---

## Part 2. Words you need

| Word | Meaning |
|---|---|
| **SNOW / ServiceNow** | The ticketing system. A ticket = an "incident". |
| **Orion** | Walmart's device-health telemetry, stored in Google **BigQuery** (a cloud database). |
| **Telemetry** | The daily health numbers a PC reports. |
| **Device-health ticket** | A ticket whose text is about Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power or Hardware Fault. This is what we predict. |
| **Other-ticket device** | A PC that filed tickets, but none about device health (passwords, network, software, printers...). |
| **Clean control** | A random PC from Orion that filed no ticket at all in the period we have. |
| **Linking** | Matching a ticket to the PC it is about (by computer name, then serial number). |
| **Feature** | One number describing a PC, e.g. "average disk % over 28 days". |
| **Window** | The stretch of days whose telemetry describes a PC: here 28 days, from 30 to 3 days before the ticket (both ends included). |
| **Model / algorithm** | The learned rule that turns features into a risk score. |
| **Training / testing** | Learning from some weeks; checking on weeks the model never saw. |
| **W35, W36, W37...** | ISO weeks of 2026. W35 = 24-30 Aug, W36 = 31 Aug-6 Sep, W37 = 7-13 Sep, W38-W41 = 14 Sep-10 Oct. |
| **Selection weeks** | W35 and W36: the only weeks used to choose anything. |
| **Locked week** | W37: never used to choose; scored once to report honestly. |
| **Prospective weeks** | W38-W41: after the label cut-off; used only to check the model on the real future. |
| **ROC-AUC** | Chance that a random real case is ranked above a random non-case. 0.5 = coin flip, 1.0 = perfect. |
| **PR-AUC** | Average precision over the ranked list. Must be compared with the base rate (share of real cases). |
| **Precision / recall** | Of the flagged PCs, how many were real / of the real cases, how many were flagged. |
| **95% CI** | The range the true value probably lies in. Narrow = sure; wide = unsure. |
| **Baseline** | A simple method every clever method must beat. |
| **Sample vs fleet scale** | Our test set has all ticket PCs but only a sample of healthy ones; "fleet" re-weights to the real 367,084-PC fleet. |
| **Lift** | How many times more likely than average. Lift 2 = twice the base rate. |
| **Calibration** | Making "risk 0.3" really mean "about 30% chance". |
| **Leak** | A clue the model would not have in real life, which makes test results look too good. |

---

## Part 3. The data

### 3.1 ServiceNow tickets

- Pulled through the ServiceNow REST API, one ISO week at a time (`scripts/pull_snow_weeks.py`), 250 tickets per
  page, four weeks in parallel (about 1,100-1,750 tickets a minute per week).
- **669,597 unique tickets** from 24 Aug to 10 Oct 2026 (W35-W41).
- Fields used: title, description, close notes (what fixed it), category, opened / resolved dates, state,
  assignment group, the device (`cmdb_ci`) and its serial number, and the parent incident / problem links.

### 3.2 Orion telemetry

Orion has 17 daily tables per PC. We use them in three groups:

| Group | Tables | Used for |
|---|---|---|
| **Core (4 tables)** | performance summary, device detail, performance events, application crashes | the predictor |
| **Logs (2 tables)** | Windows system events (Critical / Error / Warning on System, Application, Storage, Kernel), Orion "event details" | RQ1 and RQ2 |
| **Versions (2 tables)** | installed drivers, installed applications (first / last day seen) | RQ3 knowledge graph |
| Others (9 tables) | battery, network, Wi-Fi, DHCP, app performance, hygiene checks, top processes, performance categories, driver errors | root-cause experiments only |

From the core tables come **15 daily health metrics**: performance score, CPU use, CPU kernel time, CPU queue,
memory use, memory pressure, disk used %, disk free GB, uptime, performance events (total, network latency, app
crash, memory, network outage) and application crashes.

### 3.3 How the data was pulled and what it cost

BigQuery charges by the amount of data a query reads, and Orion's tables are **not split by date**, so every query
reads the whole history of the columns it touches, whatever dates you ask for. So each table is pulled **once**,
for all devices and the whole window, and the rows are then split into weekly folders on disk.

| Pull | When | What | Cost (list price) |
|---|---|---|---|
| Early pulls | before 9 Oct | 4 core tables for 10,000 random clean controls; 17 tables for 2,781 ticket PCs | earlier budget |
| Fleet count | 9 Oct | number of distinct Orion PCs, 27 Jul - 13 Sep: **367,084** | 4.11 GB |
| **S0 "option A" pull** | 9-10 Oct | all 17 tables, 27 Jul - 9 Oct, 16,211 PCs (the monitored set + every ticket PC found in Orion) | ~6,067 GB, **~$37.9** |
| SNOW W38-W41 | 10 Oct | 402,556 tickets | free |
| **Orion top-up** | 10 Oct | 4 core tables for 6,897 more ticket PCs found through the new tickets | 92.8 GB, **$0.58** |
| Fleet count W38-W41 | 11 Oct | dry run only (would read 4.13 GB, ~$0.03); **not run, waiting for approval** | - |

### 3.4 The funnel: from tickets to training rows

| Step | Count |
|---|---|
| Unique tickets | 669,597 |
| Tickets linked to an Orion PC | 17,153 (9,251 by computer name, 7,902 by serial) on 6,410 PCs |
| PCs with telemetry (after the top-up) | 23,108 (1,564,336 PC-days) |
| Virtual machines removed (decision D10) | 1,054 |
| **Training set** (tickets up to 13 Sep, at least 14 days of telemetry) | **12,719 PCs: 949 device-health, 3,533 other-ticket, 8,237 clean controls** |
| Locked week W37 | 4,197 PCs, 334 device-health |

Why so few tickets link? Most tickets are not about an Orion PC (servers, network gear, printers, accounts,
software requests, or no device named). So every precision number is a **lower bound**: some "healthy" PCs had
problems that were filed without a device.

### 3.5 Labels: how a ticket becomes "device health" or not

- **Issue type** by keyword rules on the ticket text (title + description). Examples: "disk full" -> Disk /
  Storage; "slow", "freezing" -> Performance; "blue screen" -> Crash; "won't boot", "battery" -> Boot / Power;
  "replace motherboard" -> Hardware Fault. Peripherals (mouse, monitor), network, access and software are separate
  and are **not** device health.
- **Root cause** (12 classes) from the close notes: Hardware replaced / repaired, Restart / power cycle, Driver /
  patch update, Disk cleanup, Software fix / reinstall, Network fix, Reimage, Access fix, User guidance / no fault,
  Known problem, Auto-cleared, Unresolved / other.
- **One row per PC.** A PC with any device-health ticket is a **positive**, dated at its first device-health
  ticket. A PC with only other tickets is a **negative** dated at its first ticket (decision D11). A clean control
  is a **negative** with a random date drawn from the positives' dates.
- **Label cut-off: 13 Sep** (`config.LABEL_END`). Later tickets are never used as labels, so the test week stays W37.
- The labels have **not yet been checked by hand** (a gold sample of 400 + 100 tickets waits for two labellers).

### 3.6 The populations, in one picture

```mermaid
flowchart TB
    F[Orion fleet: 367,084 PCs] --> C[10,000 random clean controls<br/>pulled for comparison]
    T[669,597 SNOW tickets] --> L[17,153 linked to an Orion PC]
    L --> P[ticket PCs in Orion]
    C --> S[(training set<br/>12,719 PCs)]
    P --> S
    S --> W35[W35: choose]
    S --> W36[W36: choose]
    S --> W37[W37: locked test]
    T --> N[W38-W41 tickets<br/>prospective checks only]
```

---

## Part 4. From raw data to an alert: the pipeline

Run with `python3 run_pipeline.py`. Eleven steps, about 22 minutes.

```mermaid
flowchart LR
    I[1 Ingest] --> La[2 Labels + text model] --> Fe[3 Features] --> Mo[4 Model]
    Mo --> G[5 Knowledge graph] --> Me[6 Root-cause memory] --> Pr[7 Predict] --> Tr[8 Triage]
    Tr --> Sh[9 Shapley reasons] --> Mon[10 Monitoring] --> Ca[11 Model card]
    Pr --> D[Dashboard]
```

| Step | What it does, simply |
|---|---|
| **1 Ingest** | Reads the raw weekly files. Cleans odd values ("1-4" -> 2.5, "C: 34%" -> 34, "Less than 1 day" -> 0.5, "[no results]" -> empty). Removes duplicate PC-days. Links tickets to PCs by computer name, then by serial (junk serials like "0" or "Default string" are skipped). |
| **2 Labels** | Gives every ticket an issue type and a root cause; trains the ticket text model. |
| **3 Features** | For each PC and date, takes 28 days of telemetry and turns each of the 15 metrics into 9 numbers. Builds the training set. |
| **4 Model** | Trains the predictor on W35-W36, tests on W37, calibrates, measures, saves, then retrains on all labelled weeks for daily use. |
| **5 Knowledge graph** | Links PCs, symptoms, hardware models, tickets, issues and fixes; mines symptom patterns. |
| **6 Root-cause memory** | A library of 2,745 past incidents with known fixes, for "what fixed this before?". |
| **7 Predict** | Scores every PC on the latest day (19,990 PCs on 9 Oct), applies the alert budgets, adds reasons and actions. |
| **8 Triage** | Ranks 116,494 open tickets by "is this really a device problem?", adds root cause and similar tickets. |
| **9 Shapley** | Works out the model's own reasons for each alert. |
| **10 Monitoring** | Checks whether today's data still looks like the training data (drift). |
| **11 Model card** | Writes the model's fact sheet. |

### 4.1 A worked example of the features

Take one PC and one metric, disk used %, over the 28-day window. Nine numbers come out:

| Kind | Number | Meaning |
|---|---|---|
| Level | mean, min, max | typical, lowest, highest disk use |
| Level | first, last | where it started and ended |
| Trend | std | how much it jumped around |
| Trend | delta | last minus first |
| Trend | slope | daily rate of change |
| Trend | CUSUM | how long it has drifted in the bad direction |

15 metrics x 9 = **135 telemetry features**, plus 4 **device-profile** codes (hardware model, manufacturer,
chassis type, operating system). The window ends **3 days before** the ticket so the model predicts rather than
reacts; a PC needs at least **14 days** of data in the window.

---

## Part 5. Every algorithm, in plain words, and what it was compared with

### 5.1 The predictor: Extra Trees

**What it is.** A *decision tree* asks yes/no questions ("is disk use above 85%?", "is the hardware model X?") to
split PCs into risky and safe groups. A *forest* grows many trees on random parts of the data and lets them vote.
**Extra Trees** ("extremely randomised trees") also picks the split points at random, which makes the trees more
different from each other and the vote smoother. We use **2,000 trees**, leaves of at least 5 PCs, and give the rare
positive class extra weight ("balanced").

**Why it won** (study 2: 10 algorithm families, 297 settings, scored on W35 <-> W36; `2_predictor_summary.txt`):

| Algorithm | What it is | Selection-week ROC-AUC | W37 (report only) |
|---|---|---:|---:|
| **Extra Trees** | randomised forest | **0.654** | 0.684 |
| Random Forest | forest of trees on random samples | 0.644 | 0.674 |
| Histogram Gradient Boosting | trees built one after another, each fixing the last one's errors | 0.625 | 0.654 |
| K-Nearest Neighbours | "you look like these 25 PCs" | 0.610 | 0.653 |
| SGD (logistic loss) | fast linear model | 0.572 | 0.601 |
| Logistic Regression | weighted sum of features | 0.568 | 0.602 |
| Linear SVM | straight-line separator | 0.568 | 0.399 |
| Decision Tree | one tree | 0.563 | 0.601 |
| Gaussian Naive Bayes | assumes features independent | 0.514 | 0.560 |
| Baseline (always "no") | | 0.500 | 0.500 |

(Telemetry features only, 400 trees during the study. The production model adds the device profile, 2,000 trees
and calibration, which lifts W37 to 0.714.) Tree forests win because the signal is non-linear and comes from
combinations (a model *and* a reading). Extra Trees and Random Forest are statistically tied; Extra Trees was
kept. LightGBM and XGBoost were planned but could not be installed (no internet access to the package index).

**Device profile** (study 10; `10_profile_summary.txt`): the hardware model, manufacturer, chassis and OS are
turned into numbers by **target encoding** (each value is replaced by its ticket rate, learned only from training
rows):

| Feature set | W35->W36 | W36->W35 | W37 |
|---|---:|---:|---:|
| Telemetry (135) | 0.654 | 0.653 | 0.684 |
| **Telemetry + profile (139)** | **0.697** | **0.687** | **0.708** |
| Profile only (4) | 0.654 | 0.647 | 0.674 |
| Baseline: hardware-model ticket rate | 0.673 | 0.678 | 0.710 |

Adopted (+0.04). Note the last row: the simple "how often does this hardware model file tickets" baseline is
almost as good. This is the most important caveat of the whole project (Part 7.6).

**Onset features** (study 9): 15 extra "is it getting worse right now?" features. Not adopted (no gain:
0.7245 vs 0.7255).

**Window** (study 1): 8 settings. 21-day lookback with at least 14 days of data won (0.640) over 21/3 (0.638),
21/7 (0.633), 14/7 (0.632) ... 30/3 (0.620). All statistically tied.

### 5.2 Calibration: Platt scaling

**What it is.** A forest's raw vote share is not a probability (it said 18.9% on average when reality was 5.4%).
**Platt scaling** fits a small S-curve that maps the raw score to an honest probability, learned on out-of-fold
scores of the training weeks only.

Compared (study 8; Brier score = mean squared error of the probability, lower is better; ECE = average gap between
predicted and observed, lower is better):

| Method | Brier (selection) | Brier (W37) | ECE (selection) |
|---|---:|---:|---:|
| None (raw score) | 0.093 | 0.091 | 0.156 |
| **Platt (sigmoid)** | **0.065** | **0.067** | **0.013** |
| Logit scaling | 0.065 | 0.067 | 0.012 |
| Beta calibration | 0.065 | 0.067 | 0.011 |
| Isotonic regression | 0.065 | 0.067 | 0.011 |
| Histogram binning | 0.066 | 0.070 | 0.008 |
| sklearn CV + sigmoid | 0.065 | 0.067 | 0.011 |
| sklearn CV + isotonic | 0.065 | 0.067 | 0.012 |

All calibrators tie; Platt is the simplest. On W37: mean predicted 0.073 vs observed 0.080.

### 5.3 Alert budgets instead of probability cut-offs

At first the tiers were "Critical = probability >= 80%" and so on; the Critical tier was empty in every test, and
probabilities read about 100x too high for the real fleet. So tiers are now **budgets** (decision D2): **High =
the top 10 new warnings a day, Elevated = the top 50**, among PCs with no open or recent (14-day) ticket. PCs that
already have a ticket and score as high are listed as **Known problem** and do not use the budget.

### 5.4 The ticket text model ("Signal A"): TF-IDF + Logistic Regression

**TF-IDF** turns a ticket's words and word pairs into numbers, giving weight to words that are frequent in this
ticket but rare overall. **Logistic Regression** learns a weight per word ("SSD" pushes towards hardware, "password"
away). Target: "will the fix be a hardware fix?" (from close notes). Trained on 84,323 labelled tickets.

Compared (study 3: 7 families, 264 settings; scored on ticket **templates the model never saw**, so it cannot just
memorise repeated titles):

| Algorithm | Unseen-template ROC-AUC | F1 |
|---|---:|---:|
| **Logistic Regression** | **0.987** | **0.953** |
| Linear SVM | 0.986 | 0.951 |
| SGD | 0.986 | 0.948 |
| Ridge | 0.985 | 0.950 |
| Passive Aggressive | 0.981 | 0.942 |
| Multinomial Naive Bayes | 0.975 | 0.908 |
| Complement Naive Bayes | 0.975 | 0.901 |

Headline (decision D1): **0.975** on unseen ticket *topics* (near-duplicate titles merged, the strictest test);
0.987 on unseen templates; 0.989 on a random split.

### 5.5 Combining ticket text with telemetry (fusion, study 5)

For tickets that are already open, should we mix the text score with the PC's telemetry risk? 16 methods, 25 rounds
of device-grouped cross-validation:

| Method | ROC-AUC |
|---|---:|
| **Text only** | **0.964** |
| Rank average, tuned weight, stacking (logistic) | 0.963-0.964 (tied) |
| Plain average (A+B)/2 | 0.963 |
| Calibrated average | 0.958-0.962 |
| Noisy-OR | 0.947 |
| Equal weights | 0.944 |
| Geometric mean (AND) | 0.941 |
| Max (OR) | 0.932 |
| Telemetry only | 0.512 |

Telemetry adds nothing once you have the ticket text, so triage uses **text only**.

### 5.6 Knowledge graph (product) and patterns

- **Symptoms**: a PC has a symptom when a metric is beyond the **80th percentile** of healthy PCs ("disk used
  high", "performance events rising"); 30 symptom types.
- **Graph**: nodes for PCs, symptoms, hardware models, tickets, issues and fixes (19,224 nodes, 59,251 links).
- **Patterns**: single symptoms and pairs that come with more device-health tickets than average; scored by lift
  and support; 455 patterns with at least 30 PCs.
- **Case vote** (the chosen method, study 4): find the 30 past device-health cases with the most similar symptom
  sets (Jaccard similarity) and take the most common issue and fix. Chosen from 36 settings on the selection weeks.
- **Wilson lower bound**: a cautious estimate of a rate that punishes small samples ("3 of 3" is less convincing
  than "300 of 400").

### 5.7 Root-cause memory (study 7: 1,933 configurations)

- **New ticket (mode B):** text Logistic Regression on the ticket, plus 3 similar past tickets by text similarity.
- **Alert, no ticket yet (mode C):** a Random Forest on telemetry + system-event features, blended 20% with how
  common each cause is. Kept for the thesis only; alerts show no root cause (it does not beat the baseline).
- Compared: 15 similarity measures (cosine, PCA distance, ...), k-nearest cases, classifiers, hybrids, extra
  Orion tables. Rule: the top-3 list must be at least as good as "the 3 most common causes".

### 5.8 Explanations: Shapley values

For each alert, **Shapley values** share out the risk score among signal groups fairly (how much each signal adds,
averaged over every order of adding them), estimated by permutation sampling (128 permutations, 200 healthy
reference PCs). The dashboard shows both these "model reasons" and the "unusual readings" (how far each metric is
outside the healthy range).

### 5.9 Monitoring: PSI

The **Population Stability Index** compares this week's distribution of a feature or score with last week's.
Below 0.1 = stable, 0.1-0.25 = watch, above 0.25 = shifted.

### 5.10 Log algorithms (RQ1, RQ2)

| Algorithm | Plain explanation |
|---|---|
| **Drain3** | Turns raw log messages into templates by replacing the changing parts with `<*>` ("Disk 3 error at 0x1F" -> "Disk <*> error at <*>"). 39,469 messages -> 140 templates. |
| **PCA reconstruction error** | Learns the usual mix of event counts; a PC whose mix cannot be rebuilt from the usual patterns is "odd". |
| **Isolation Forest** | Random splits isolate odd points quickly; the fewer splits needed, the odder. |
| **Local Outlier Factor (LOF)** | Odd = in a sparser neighbourhood than its neighbours. |
| **Markov chain** | Learns "after event A, event B usually follows"; surprise = how unexpected each next event is. |
| **LSTM (DeepLog-style)** | A small neural network reads the last 10 events and guesses the next; surprise = how wrong it is. Fixed defaults (16-dim embedding, 64 hidden units, 3 epochs); **never tuned**. |
| **Early fusion** | Put log features and metrics into one model. |
| **Late fusion** | Train two models, average their ranks. |

### 5.11 Shared factors and blast radius (RQ3)

Link every PC to its hardware model, OS, driver versions, app versions and log templates in its window (3.26
million links over 49,775 factors). A factor is **implicated** if at least 20 PCs have it and the Wilson lower bound
of their device-health rate is above the base rate (chosen on W35+W36). It **replicates** if its lift stays above 1
on W37. The **blast radius** of an implicated factor = all PCs that share it.

### 5.12 Vector database and grouping (title component)

- **Embeddings**: the sentence model **all-MiniLM-L6-v2** turns each ticket's title + start of description into
  384 numbers, so tickets with similar meaning sit close together.
- **Qdrant**: a vector database that stores 291,885 embedded tickets (W35-W37 + part of W40) with their dates,
  category, group and root cause, and finds the nearest ones fast.
- Compared with **TF-IDF cosine** (word overlap) and random baselines.
- **Leader clustering**: go through tickets in time order; a ticket joins the most similar group "leader" opened in
  the last 3 days if their cosine similarity is at least **0.80**, otherwise it starts a new group.

---

## Part 6. How we test

### 6.1 The rules (never broken)

1. **Choose on W35 <-> W36 only**: train on one week, test on the other, both ways.
2. **W37 is locked**: scored once, for reporting.
3. **Adoption rule**: anything new must gain at least **+0.02** on average **and** win on both selection weeks;
   otherwise keep the simpler option.
4. **Every number has a 95% CI and a baseline.** CIs come from the **bootstrap** (resample the PCs 1,000-2,000 times
   and recompute), **Wilson** intervals for simple rates, and **DeLong** tests to compare two ROC-AUCs on the same
   PCs.
5. **Labels stop on 13 Sep.** W38-W41 are only for prospective checks.
6. **Changes to headline numbers** are logged in `outputs/RESULTS_CHANGELOG.md` with the reason.

### 6.2 Kinds of test

| Test | Question | Where |
|---|---|---|
| Cross-week (selection) | Which setting is best? | tuning studies |
| Locked week W37 | How good is the final choice? | `rq1_core.md` |
| Backtests | If the product had run on 30 Aug or 6 Sep, how would it have done? | `backtest.md` |
| Frozen model on W38-W41 (M5) | Does a model frozen on 13 Sep still work on the real future? | `m5_frozen_new_weeks.md` |
| Fleet scale | What precision would engineers see on the real 367k-PC fleet? | `rq1_core.md`, `fleet_new_weeks.md` |

### 6.3 Sample vs fleet

Our test set has every ticket PC but only a **sample** of healthy PCs, so it holds far more problems than the real
fleet. To get **fleet** numbers, each clean control is weighted to stand for the healthy PCs it represents (about
**113 real PCs** each); ticket PCs count once. Ranking (ROC-AUC) barely changes; precision drops a lot.

---

## Part 7. Results: the predictor

### 7.1 Headline on the locked week W37 (`rq1_core.md`)

4,197 PCs, 334 with a device-health ticket (base rate 8.0%).

| Score | Value (95% CI) |
|---|---|
| ROC-AUC | **0.714** (0.686-0.740) |
| PR-AUC | **0.263** (0.223-0.311), 3.3x the base rate |
| Precision in the top 10 / 25 / 50 / 100 / 200 | 0.80 / 0.76 / 0.62 / 0.56 / 0.36 |
| Calibration | Brier 0.067, ECE 0.012 (predicted 0.073 vs observed 0.080) |

### 7.2 Against baselines (W37)

| Method | ROC-AUC | PR-AUC | Model better? (DeLong p) |
|---|---:|---:|---|
| **Model (Extra Trees)** | **0.714** | **0.263** | - |
| Hardware-model ticket rate | 0.710 | 0.239 | **no, tie** (p = 0.74) |
| Runner-up: Random Forest | 0.701 | 0.265 | tie (p = 0.08) |
| Logistic regression, same features | 0.587 | 0.108 | yes (p = 1e-13) |
| Rule: low performance score | 0.517 | 0.085 | yes |
| Rule: disk used % | 0.498 | 0.084 | yes |
| Random | 0.491 | 0.076 | yes |
| Rule: app crashes | 0.480 | 0.080 | yes |

### 7.3 By issue type (W37)

| Issue | Positives | Recall at top-k | ROC-AUC |
|---|---:|---:|---:|
| Performance / Slowness | 76 | 0.54 | 0.83 |
| Disk / Storage | 11 | 0.55 | 0.82 |
| Hardware Fault | 183 | 0.18 | 0.67 |
| Boot / Power | 28 | 0.07 | 0.68 |
| Crash / Freeze | 36 | 0.14 | 0.66 |

Telemetry sees slowness and disk problems; hardware faults, boot problems and crashes much less.

### 7.4 Alert budgets and fleet precision

| Alerts a day | Sample precision (W37) | Fleet precision (W37) | Fleet precision W38-W41, frozen model |
|---|---|---|---|
| 10 | 0.60 (0.48-0.71) | 0.13 (0.08-0.21) | 0.07 (0.02-0.15) |
| 50 | 0.25 (0.21-0.30) | 0.06 (0.04-0.12) | 0.07 (0.05-0.09) |

On the real fleet, roughly **1 in 8 to 1 in 15** alerts is followed by a device-health ticket (and more PCs may have
had problems that were never filed or never linked). It is a **ranking aid**, not an alarm.

### 7.5 Stability, backtests, lead time

- **Week to week:** W35->W36 0.698, W36->W35 0.688, ->W37 0.714 (CIs overlap).
- **Backtests** (fleet ROC-AUC, as if deployed): 30 Aug +7 days **0.753**, 6 Sep +7 days **0.745**, 30 Aug +14 days
  **0.755**; the hardware-model rate gets 0.713 / 0.745 / 0.714. PCs that already had a recent ticket are hard
  (about 0.55-0.75 on small groups).
- **Lead time:** ROC-AUC about 0.72-0.73 whether we predict 1 day or 14 days ahead. **Flat**, which means the model
  sees a PC's long-running state, not a failure starting.

### 7.6 What really drives the score

- **Permutation importance** (shuffle one signal, see how much ROC-AUC drops on W37): device profile **0.071**; every
  single telemetry metric 0.006 or less.
- **Ablation** (remove a group of features; change in W37 ROC-AUC): no profile -0.032; profile only -0.043; levels
  only -0.003; trends only -0.010 / -0.018 on the two selection weeks (+0.001 on W37); no single metric family
  matters alone.
- **Shapley:** the device profile is the top reason for **96%** of alerts.
- **Beyond device type (M1):** comparing only PCs of the **same hardware model**, telemetry still ranks at **0.570**
  (0.546-0.596). So telemetry does carry real health signal, but most of the headline comes from device type.
- **Learning curve:** going from 75% to 100% of the data adds +0.002: more weeks of the same kind of data will not
  help much.

### 7.7 Which negatives? Linkability (M3) and decision D11

M3 showed that a model trained against clean controls mostly learned "this PC will file **some** ticket":
other-ticket PCs vs clean controls 0.791; device health vs other tickets only 0.518. Decision **D11** added
other-ticket PCs as negatives:

| | Controls only | + other-ticket PCs (D11) |
|---|---:|---:|
| Device health vs other tickets (W38-W41) | 0.493 | **0.556** (p = 2e-35) |
| Device health vs clean controls | baseline | -0.02 to -0.04 |
| Device health vs everyone (W38-W41) | 0.660 | **0.672** (p = 0.001) |

**D10** (exclude virtual machines) changed almost nothing (+0.002) but removes PCs without hardware from alerts.

### 7.8 The real future: W38-W41 (M5)

| | Frozen 13 Sep model (**clean test**) | Current model (*post-hoc*) | Hardware-model rate |
|---|---:|---:|---:|
| vs clean controls | 0.692 (0.676-0.706) | 0.749 (0.735-0.762) | 0.736 |
| vs other-ticket PCs | 0.603 | 0.557 | 0.558 |
| vs everyone | 0.656 (0.640-0.671) | 0.672 (0.657-0.687) | 0.664 |

1,250 device-health, 5,535 other-ticket, 8,225 clean PCs. Accuracy fades week by week (current model vs clean:
0.779 W38 -> 0.725 W41). Only the **frozen** model is a clean out-of-time test: D10, D11, the retune and the top-up
were decided after the first look at these weeks. Retraining matters (current beats frozen, p = 2e-16), and the
edge over device type on new weeks is small (tied vs everyone, p = 0.25).

### 7.9 Error analysis (M8)

False alarms sit on risky hardware models (model ticket rate 0.277, the same as true alerts), so device type drives
many false alarms. True alerts log far more performance events. Misses are failing PCs of low-risk models with
ordinary readings. A sheet of 130 cases waits for a hand check.

---

## Part 8. Results: the research questions and the vector database

### 8.1 RQ1: can log anomaly detection warn of device problems? (S1, S2, F4)

**S1:** 131.7 million Windows events + 55.7 million event details on 16,078 PCs, stored as 37 million runs; 140
templates. Orion's log feed is curated (about 21 Windows event types), and one disk-diagnostic event is 97% of
all events.

**S2:** each PC-day, look at the last 7 days of events. Two targets:

| Method | Critical event in 1-3 days | Device-health ticket in 3-9 days |
|---|---:|---:|
| PCA reconstruction error | **0.700** (0.690-0.709) | 0.532 |
| Isolation Forest | 0.672 | 0.537 |
| Local Outlier Factor | 0.630 | 0.511 |
| Markov chain | 0.609 | 0.549 |
| LSTM (next-event surprise) | 0.585 | 0.540 |
| LSTM (share outside top 5) | 0.611 | 0.538 |
| Baseline: event volume | 0.520 | **0.552** |
| **Baseline: any Critical event in the last 7 days** | **0.695** | 0.521 |

The **one-line rule** = "1 if the PC logged any Critical-level event (98% are unexpected shutdowns) in the last 7
days, else 0".

**F4 deeper look:**

| Check | Result |
|---|---|
| At a fixed threshold chosen on W35-W36 (F1 score) | the rule **0.359** (0.343-0.375) beats every anomaly score (best 0.255) |
| PCs **without** a Critical event in the window (the rule is blind) | sequence models do help: Markov **0.620** (0.610-0.631), LSTM 0.590 |
| PCs **with** one | sequence models are inverted (0.40-0.42) |
| Unexpected shutdowns next | PCA 0.696 = rule 0.696 |
| System crash ("blue screen") next | Isolation Forest 0.777 vs same-type rule 0.732 (CIs overlap) |
| Disk errors next | same-type rule **0.866** vs PCA 0.783 |

**Answer to RQ1:** unsupervised log anomaly detection mostly re-discovers "this PC already had the problem", and
loses to that simple rule at a working threshold. It adds some signal where the rule is blind, and for device-health
tickets it is near chance. Logs are more useful **supervised**, inside the predictor (RQ2).

### 8.2 RQ2: do logs + metrics together warn better? (S3, F5)

| Method | W35->W36 | W36->W35 | W37 | W38-W41 (F5, prospective) |
|---|---:|---:|---:|---:|
| Metrics only (production) | 0.698 | 0.688 | 0.714 | 0.745 |
| Logs only | 0.653 | 0.655 | 0.713 | 0.726 |
| **Early fusion** | 0.714 (+0.017) | 0.698 (+0.009) | 0.734 (+0.020, p = 5e-5) | 0.765 (**+0.0199**, p = 1e-4) |
| Late fusion | 0.695 | 0.693 | 0.732 | 0.754 |

**Answer to RQ2:** (a) **science**: yes, fusion helps, in the same direction on every fold and on the real future
(+0.010 to +0.030). (b) **product**: the gain on the selection weeks is +0.013, below the +0.02 bar, so production
keeps metrics only.

### 8.3 RQ3: can a knowledge graph show impact / blast radius? (KG, S4, F7)

| Item | Result |
|---|---|
| Factors implicated on W35+W36 | 1,006 (11 hardware models, 1 OS, 377 driver versions, 600 app versions, 17 log templates) |
| Replicate on W37 | **892 of 1,000** (707 distinct device sets) |
| Why-chains reach | 96% of W37 device-health PCs |
| Top factor | hardware model OptiPlex Tower Plus 7010: lift 7.04 (5.39-8.67) -> 8.38 on W37 |
| Blast radius ROC-AUC on W37 | device type alone 0.655; + drivers 0.637; + apps 0.639; + log templates 0.660; all 0.650 |
| **Within the same hardware model** | 0.52-0.53 (CIs touch 0.5) |

Many top "factors" are versions installed together on the same PCs (for example 11 Citrix versions on the same 40
PCs: one site's setup, not 11 causes). F7 gives three worked alerts with full why-chains: anomaly -> symptom ->
issue -> usual fix, with evidence counts and hashed PC IDs.

**Answer to RQ3:** the graph finds real, repeatable shared factors and explains almost every case, but beyond
"what kind of PC is it" they add little. It is useful for explaining and for scoping a rollout's blast radius, not
as an extra predictor.

### 8.4 Title component: vector-DB incident grouping (S5, F8)

**Finding a past ticket with the same root cause** (W37, `grouping.md`):

| Method | Recall@3 | Precision@3 | MRR |
|---|---:|---:|---:|
| Embeddings in Qdrant | 0.896 | 0.799 | 0.850 |
| TF-IDF cosine | 0.892 | 0.783 | 0.843 |
| Random, same category | 0.694 | 0.489 | 0.600 |
| Random past ticket | 0.445 | 0.209 | 0.344 |

Embeddings and TF-IDF tie on the selection week, so the product keeps the simpler TF-IDF.

**Grouping duplicates** (F8 threshold curve, W37):

| Threshold | Share of tickets grouped | Recall of SNOW-linked pairs | Purity (same root cause) | Random purity |
|---:|---:|---|---|---:|
| 0.60 | 96% | 0.608 | 0.919 | 0.245 |
| **0.80 (chosen)** | 86% | **0.403** (0.389-0.418) | **0.935** (0.893-0.963) | 0.248 |
| 0.95 | 60% | 0.203 | 0.946 | 0.236 |

Groups are about 4x purer than chance. The F1 trade-off on the selection weeks would favour 0.60, but groups are
already very large at 0.80 (the biggest has 1,321 tickets), so 0.80 was kept.

---

## Part 9. Results: the ticket side

| What | Result (W37) | Baseline |
|---|---|---|
| Text model "will the fix be hardware?" | ROC-AUC 0.975 on unseen topics | - |
| **Root cause, new ticket (text)** | top-1 **0.637** (0.603-0.670), top-3 **0.897** | 0.422 / 0.696 (p < 1e-26) |
| Root cause, alert (telemetry only) | top-1 0.340, top-3 0.772 | 0.264 / 0.789 (top-3 not better) |
| Issue type from telemetry | top-1 0.563 | 0.548 (not adopted) |
| Similar incidents for a new ticket | about 60% of the top 3 share the root cause | random 30% |
| Triage queue | 116,494 open tickets ranked by the text model; fusion with telemetry adds nothing | - |
| Misrouted-ticket flag | fires on 1 ticket; needs a redesign after human review | - |
| Disk flag on alerts | "Disk / Storage" only when disk >= 90% full: precision 0.54, recall 0.70 among device-health tickets | - |

---

## Part 10. The big comparison table: what beats what

| Question | Winner | Runner-up / baseline | Margin | Adopted? |
|---|---|---|---|---|
| Predictor algorithm | Extra Trees 0.654 | Random Forest 0.644 | tie | yes (simplest of the tied) |
| Add device profile? | with profile 0.692 | without 0.654 | +0.04 | yes |
| Add onset features? | without | with | -0.001 | no |
| Window | 21 days / >= 14 days | 7 others | tie | yes |
| Calibration | Platt | 7 others | tie | yes |
| Model vs hardware-model rate (W37) | 0.714 | 0.710 | p = 0.74 | - (honest tie) |
| Model vs simple telemetry rules | 0.714 | 0.48-0.52 | large | - |
| Other-ticket negatives (D11) | with | without | +0.06 vs other tickets | yes (your decision) |
| Text model | Logistic Regression 0.987 | Linear SVM 0.986 | tie | yes |
| Ticket triage fusion | text only 0.964 | rank average 0.964 | tie | text only |
| Log anomaly vs rule (Critical event) | rule (F1 0.359) | PCA (F1 0.250) | rule wins | - |
| Log + metric fusion | early fusion | metrics only | +0.013 selection, +0.020 W37 / W38-W41 | no (below +0.02) |
| KG factors beyond device type | within-model 0.53 | 0.50 | small | context only |
| Ticket retrieval | embeddings 0.850 MRR | TF-IDF 0.843 | tie | TF-IDF (simpler) |
| Root cause, new ticket | text classifier 0.637 | baseline 0.422 | +0.215 | yes |
| Root cause, alert | telemetry RF 0.340 | baseline 0.264 | top-3 not better | not shown to users |

---

## Part 11. The product

### 11.1 Dashboard pages (`streamlit run dashboard/app.py --server.port 8601`)

| Page | What you see | Who |
|---|---|---|
| Command Center | Totals, tiers, top risks, trends | managers |
| Early-Warning Alerts | Ranked list: tier, reasons, disk flag, recommended action, filters | support engineers |
| Device 360 | One PC: health charts vs the healthy range, Shapley reasons, unusual readings, context pattern, feedback form | engineers |
| Triage Queue | Open tickets ranked, root cause, 3 similar past tickets and their fixes | service desk |
| Knowledge Graph | Replicating patterns and a network view | analysts |
| Model Performance | Accuracy, ROC and precision-recall curves, model vs baselines, backtests, capacity, lead time, importance, calibration, budgets, limitations; sample / fleet switch | you, reviewers |
| Monitoring | Drift (PSI), data freshness, calibration, alert volume | you |
| Tuning & Selection | The evidence behind every choice | reviewers |
| Feedback & Learning | Engineer verdicts and field precision | team lead |

### 11.2 Today's run (as of 9 Oct)

19,990 PCs scored; **50 new early warnings** (10 High, 40 Elevated); 20 known problems; 116,494 open tickets in
triage. Monitoring status: **WATCH** (two network-outage features shifted from W39 to W40; the risk score itself is
stable, PSI 0.003).

### 11.3 Feedback loop

An engineer marks an alert "Confirmed issue" or "False alarm" and picks the root cause. Confirmed PCs become new
training positives (only if they are not already positives through a ticket); false alarms are counted in field
precision but **not** trained on, because that would bias the random healthy sample (the simulation showed the
first design hurt the model).

---

## Part 12. Every report file and what it says

All in `outputs/thesis/results/` unless noted.

| File | What it answers |
|---|---|
| `rq1_core.md` (+ csv / json) | Headline W37 results, baselines, P@k, calibration, tiers, subgroups, fleet scale |
| `capacity.csv` | Precision at 5-100 alerts a day, sample and fleet |
| `stability.md` / `.csv` | Week-to-week results |
| `backtest.md` | The product as if run on 30 Aug and 6 Sep |
| `lead_time.md` | Accuracy 1-14 days ahead |
| `learning_curve.md` | Does more data help? |
| `ablation.md` | Which feature groups matter |
| `permutation_importance.md` | What the model relies on |
| `shap_agreement.md` | Model reasons vs dashboard readings |
| `issue_type.md` | Can telemetry tell issue types apart? |
| `root_cause.md` | Root cause vs baseline, with significance |
| `retrieval.md` | Do similar-incident lists find the same cause? |
| `kg.md` | Knowledge-graph size, pattern strength, replication |
| `feedback_sim.md` | Does engineer feedback improve the model? |
| `m1_beyond_device_type.md` | Telemetry within the same hardware model |
| `m3_linkability.md` | Device health vs "files tickets" |
| `m5_frozen_new_weeks.md` | Frozen model on W38-W41 (clean test) |
| `m8_error_analysis.md` | What the worst mistakes look like |
| `d10_d11_negatives.md` | VMs and other-ticket negatives, before / after |
| `fleet_new_weeks.md` | Fleet precision on W38-W41 |
| `s1_log_templates.md` | Log templates (RQ1 input) |
| `s2_log_anomaly.md` | RQ1, including the F4 deep dive |
| `s3_fusion.md`, `s3_fusion_prospective.md` | RQ2 on selection / locked weeks and on W38-W41 |
| `s4_kg_impact.md`, `s4_kg_examples.md` | RQ3 shared factors, blast radius, worked why-chains |
| `grouping.md`, `grouping_threshold.md` | Vector DB retrieval and grouping |
| `outputs/thesis/model_card.md` | The model's fact sheet |
| `outputs/thesis/FROZEN_MODEL.md` | The frozen 13 Sep model and its role |
| `outputs/thesis/checks/` | Leak and validity audits (weekday leak, calibration fit, sampling, text split) |
| `outputs/tuning/` | Every tuning study, every combination (`0_TUNING_SUMMARY.txt` = decision record) |
| `outputs/monitoring/report.md` | Drift and freshness |
| `outputs/RESULTS_CHANGELOG.md` | Every headline change and why |
| `outputs/review_pack/REVIEW_PACK.md` | Masked pack for an external reviewer |

---

## Part 13. Decisions, limitations and mistakes we fixed

### 13.1 Your decisions

| # | Decision |
|---|---|
| D1 | Text-model headline = the strict 0.975 (unseen topics) |
| D2 | Drop the empty Critical tier; use alert budgets |
| D3 | Keep the current ServiceNow credentials |
| D4 | Approve the S0 Orion pull ($37.9) |
| D5 | Skip LightGBM / XGBoost (cannot install) |
| D6 | Gold labels: **still open** (needs two people) |
| D7 | Skip the misrouted-ticket review |
| D8 | New feedback design (P1) |
| D10 | Exclude virtual machines |
| D11 | Use other-ticket PCs as negatives |

### 13.2 Limitations (full list L1-L30 in `THESIS_STATUS.md`)

1. Only tickets that link to an Orion PC count (17,153 of 669,597), so precision is a lower bound.
2. Device type explains most of the signal; the model ties the hardware-model rate on W37.
3. The model sees long-running state, not a failure starting (flat lead time).
4. Only 3 labelled weeks, so most tuning choices are statistical ties.
5. Labels come from keyword rules, not yet checked by hand.
6. Fleet precision is low and uncertain.
7. Telemetry cannot name the root cause or issue type for an alert (except a nearly full disk).
8. Logs: curated feed; anomaly detection is matched by simple rules; fusion is just below the bar.
9. Knowledge-graph factors mostly mark device type and site.
10. The model loses accuracy on later weeks; it needs regular retraining.
11. The current model's W38-W41 numbers are post-hoc; only the frozen model is a clean future test.

### 13.3 Mistakes found and fixed (selection)

| Mistake | Effect | Fix |
|---|---|---|
| "1-4" read as -4 | wrong numbers | read as the middle value |
| Same PC-day in several downloads | ticket PCs looked busier (a fake clue) | de-duplicated |
| Extra tables only for ticket PCs | leak ("has battery data = ticket") | never used for prediction |
| Knowledge-graph study chose on W37 | unfair test | chooses on W35 / W36 |
| Scores 3.5x too high | misleading risk | Platt calibration |
| Feedback trained on false alarms | hurt the model | only confirmations train |
| W40 would have replaced W37 as the test week | broken protocol | labels stop on 13 Sep |
| Other-ticket-first PCs mislabelled | wrong negatives | dated at the first device-health ticket |
| Fleet weights wrong for other-ticket PCs and VMs | wrong fleet precision | per-row weights |
| Ties in the capacity calculation favoured positives | baseline looked too good on F6 | fixed-seed random tie-break (open: fix in the shared code) |
| Tuning summary said the KG was chosen "on the untouched week" | wrong wording only (code chooses on W35 / W36) | wording fixed 11 Oct |

---

## Part 14. What is left, how to run it, where things are

### 14.1 What is left

| Item | Who |
|---|---|
| Label the gold sample (400 + 100 tickets) -> label quality (T30) and reruns on gold labels (T31) | you (two people) |
| Hand checks: error-analysis sheet, 50 ticket groups, misrouted review | you |
| Approve the W38-W41 fleet count (~$0.03) | you |
| Install LightGBM / XGBoost if possible | you |
| Run the final freeze `python3 scripts/freeze_results.py` (after the gold labels) | you |
| Thesis figures, tables, README, anonymised exports | agent, when you ask |
| Open questions: fix ties in the shared capacity code; fair frozen-time baseline for M5; a small LSTM grid | your call |

### 14.2 How to run

| Command | What it does |
|---|---|
| `python3 run_pipeline.py` | the 11 pipeline steps (~22 min; `--refresh` re-reads raw data) |
| `python3 run_tuning.py` | all tuning studies, then the pipeline (~60 min) |
| `python3 scripts/regenerate_results.py --changelog` | all 15 core thesis reports (~75 min) |
| `python3 scripts/freeze_results.py --dry-run` | shows the final-freeze plan |
| `python3 scripts/build_review_pack.py` | rebuilds the masked review pack |
| `streamlit run dashboard/app.py --server.port 8601` | the dashboard |

### 14.3 Where things are

```
orion/
├── orion_ew/         the product and every analysis (one file per step / study)
│   └── tuning/       the 11 selection studies
├── dashboard/        the 9-page Streamlit app
├── scripts/          data pulls, report regeneration, final freeze, review pack
├── experiments/      early research scripts + the D10 / D11 study
├── data/             raw downloads (not in git)
├── artifacts/        pipeline outputs: models, alerts, triage, training set, vector DB
├── outputs/thesis/   every thesis report; outputs/tuning/ every study
├── docs/             this guide, PROJECT_REPORT.md, AGENT_HANDOFF_REPORT.md, labelling guide
└── THESIS_STATUS.md  the live tracker (tasks, decisions, limitations, issues)
```
