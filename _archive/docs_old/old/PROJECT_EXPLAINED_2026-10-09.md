# Orion Early Warning: the whole project explained

*Snapshot as of 9 Oct 2026 (data up to 13 Sep 2026).*

---

## Part 0: The big idea

1. **ServiceNow (SNOW)** has the tickets people file ("my laptop is slow", "disk full", "app keeps crashing").
2. **Orion** (built on Tanium) has the daily health data of each computer: CPU, memory, disk, crashes, events.
3. We **join the two** and ask what the computer's health looked like in the days **before** a ticket.
4. A model **learns those patterns**. Then every day it looks at every computer and says:
   > "This device will probably have a problem in the next ~2 weeks. Likely cause: disk full. Last time this happened, engineers fixed it by cleaning the disk. Here are 3 similar past incidents."

The aim is to fix the problem **before** the user complains.

---

## Part 1: Words you need to know

| Word | Simple meaning |
|---|---|
| **Ticket / incident** | A problem report in ServiceNow |
| **Telemetry** | The daily health numbers Orion collects from each computer |
| **Device-health ticket** | A ticket about the machine itself: disk, slowness, crash/freeze, boot/power, hardware fault. This is what we predict, because telemetry can "see" it. |
| **Control device** | A healthy computer (no ticket), used as the "normal" example |
| **Feature** | One number that describes a device, e.g. "average disk % over the last 21 days" |
| **Model** | The learned rule that turns features into a risk score |
| **Training** | Showing the model past examples so it learns |
| **Test week / unseen week** | A week of data hidden from the model during building, used only at the end to check it honestly |
| **AUC** | How well the model ranks risky devices above safe ones. 0.5 = coin flip, 1.0 = perfect. Ours is about 0.71. |
| **Precision** | Of the devices we flagged, how many really had a problem |
| **P@25** | Precision among the top 25 riskiest devices |
| **Calibration** | Making "risk 0.6" really mean "about 60% chance" |
| **Root cause** | What actually fixed the problem (restart, disk cleanup, hardware replaced…) |
| **Baseline** | The dumb guess, e.g. "always say the most common cause". Every method must beat it. |
| **Leak** | When the model accidentally sees a clue it won't have in real life, so test results look better than reality |
| **Pipeline** | The chain of steps that turns raw data into results |
| **Artifact** | A file the pipeline produces (model, alert list…) |
| **Tuning** | Trying many algorithms and settings and picking the best in a fair way |

---

## Part 2: The data we have

### 2.1 ServiceNow tickets
- Pulled through the SNOW API, week by week, into `data/monthly_pull/snow_incidents_week_2026-W35/36/37/40.jsonl`.
- **291,885 unique tickets** in total.
- Weeks W35, W36 and W37 (24 Aug – 13 Sep) are complete.
- W38–W40 (14 Sep – 4 Oct) is **only partly downloaded**. The pull stopped when the network/VPN dropped.
- Fields we use:
  - title, description, close notes, category
  - opened date, state
  - device name (`cmdb_ci`)
  - **serial number** (`u_serial_number`)

### 2.2 Orion telemetry
- Window: **27 Jul – 13 Sep 2026**.
- Two groups of devices:

| Group | Devices | Tables downloaded | Folder |
|---|---|---|---|
| Incident devices (had a ticket) | 2,781 | **all 17 tables** | `data/monthly_pull/orion_week_2026-W35/36/37/` |
| Healthy controls (random sample, no ticket) | 10,000 | **only 4 tables** | `data/monthly_pull/controls/` |

- The **4 basic tables** we use for prediction:
  1. `device_performance_daily_summary`: performance score, CPU, CPU kernel, CPU queue, memory, memory pressure
  2. `device_daily_detail`: disk used %, disk free GB, uptime, plus device info (model, serial, OS, RAM)
  3. `device_performance_event_daily_summary`: event counts (network latency, app crash, memory, network outage)
  4. `application_crash_daily_log`: app crash counts

- From these come **15 daily health metrics**:
  > performance score, CPU use, CPU kernel time, CPU queue, memory use, memory pressure, disk used %, disk free, uptime, total performance events, network-latency events, app-crash events, memory events, network-outage events, application crashes

- The **13 extra tables** exist only for incident devices: system event log, SMART/disk hygiene, battery, drivers, Wi-Fi, app performance, top processes, and so on.

### 2.3 BigQuery
- The source of Orion data (`<bigquery-dataset>`), queried from the `<bigquery-project>` project.
- The Orion views are **not split by date**. Any query reads the whole table, so pulling the missing data costs about **1.6 TB** of scanning. Decision so far: **no scan**.

---

## Part 3: How we got here (the research phase)

Before building the product we ran many experiments. They live in `pipeline/` and `experiments/`, and their reports are in `outputs/`.

| Step | What we did | What we learned |
|---|---|---|
| SNOW EDA (`pipeline/snow_eda.py`) | Studied 212K tickets: categories, wording, close notes | About 10% of tickets are ambiguous (filed as software, show hardware signs). About 1,060 were clearly misfiled (filed "software", fixed by hardware). |
| Orion matching (`orion_full_match.py`, `orion_resolution_*`, `orion_correlated_*`) | Matched ticket devices to Orion across 17 tables | Many tickets can't be matched: servers, switches, printers, or no device name |
| Three signals (`signal_a/b/c_*`) | **A** = ticket text model, **B** = event anomaly detector, **C** = metric health score | Text is very strong for classifying tickets; telemetry is weaker on its own |
| Fusion (`experiments/fusion.py`) | Combined A+B+C | Later replaced by the proper fusion study (Part 6) |
| Algorithm benchmark (`algorithm_benchmark.py`, `search_strategy_comparison.py`) | Compared many algorithms and search methods | Tree models (Random Forest family) work best on telemetry |
| Temporal dataset (`build_temporal_*`, `pull_temporal_controls.py`) | Built "telemetry before the ticket" windows plus healthy controls | The base for prediction |
| Time validation (`time_validation.py`) | Trained on early weeks, tested on a later week | Future-week accuracy ≈ random-split accuracy, so it's a real forecast, not a trick |
| Control sanity check | Checked we weren't just detecting "device type" | Current state (levels) matters most; trends add some signal |
| Lead-time sweep | How many days ahead can we warn? | Accuracy stays flat from 1 to 14 days ahead |
| Fleet scoring / watchlists | Scored all devices | Found healthy-looking devices that later filed tickets (true early warnings) |

All of this was then rebuilt properly as the **product**.

---

## Part 4: The product (`orion_ew/` package)

Every file and what it does:

| File | Job in simple words |
|---|---|
| `config.py` | All settings in one place: paths, the 15 metrics, window length, tier targets. Loads the tuned winners from `artifacts/tuned_params.json`. |
| `ingest.py` | Reads raw files, cleans values, removes duplicates, links tickets to devices |
| `labels.py` | Decides each ticket's issue type and root cause; trains the text model |
| `features.py` | Turns daily telemetry into 135 summary numbers per device |
| `estimators.py` | The menu of algorithms (10 predictor families, 7 text families) |
| `model.py` | Trains the predictor, calibrates it, sets risk tiers, writes the model card |
| `calibration.py` | Calibration methods and tier cut-off rules (shared by the product and study 8) |
| `graph.py` | Builds the knowledge graph and mines symptom patterns |
| `memory.py` | Root-cause memory: library of past incidents plus methods to find similar ones |
| `fusion.py` | 16 ways to combine text and telemetry scores |
| `predict.py` | Scores every device today and builds the alert list |
| `triage.py` | Ranks open tickets and attaches the root cause |
| `feedback.py` | Saves engineer feedback (confirm/reject, real root cause) |
| `acquire.py` | **Ready but not run.** Pulls all tables from BigQuery for all devices with the same query (needs approval). |
| `tuning/*.py` | The 8 tuning studies (Part 6) |

Runner scripts:
- `run_pipeline.py`: runs the 8 steps.
- `run_tuning.py`: runs all studies, then the pipeline.

---

## Part 5: The pipeline step by step

```mermaid
flowchart LR
    A[1 Ingest] --> B[2 Labels] --> C[3 Features] --> D[4 Model]
    D --> E[5 Graph] --> F[6 Memory] --> G[7 Predict] --> H[8 Triage] --> I[Dashboard]
```

### Step 1: Ingest (`ingest.py`)
- **Cleans Orion values:**
  - `"1-4"` becomes 2.5 (this used to be read as −4, a bug we fixed)
  - `"C: 34%"` becomes 34
  - `"Less than 1 day"` becomes 0.5
  - `"[no results]"` or `"TSE-Error"` becomes empty
- **Removes duplicate device-days.** The same day appeared in several weekly downloads.
- **Links tickets to devices:**
  1. By **hostname**: 3,749 tickets.
  2. If that fails, by **serial number**: 249 more tickets on 214 devices (new). Junk serials ("0", "Default string") and the 5 serials shared by two devices are skipped.
- **Output:** `telemetry.parquet` (552,844 device-days, 12,781 devices), `devices.parquet`, `incidents.parquet`.
- **Extra tables:** also parsed locally into `telemetry_extra.parquet` (100,667 device-days, incident devices only), for testing.

### Step 2: Labels (`labels.py`)
For every ticket:
- **Issue type**, by keyword rules on the text: Disk/Storage, Performance/Slowness, Crash/Freeze, Boot/Power, Hardware Fault, Peripheral, Network, Account, and so on.
  - The first five = **device-health ticket**: 74,724 of 291,885.
  - Peripherals (mouse, keyboard, monitor) are kept separate, since the PC's health doesn't explain them.
- **Root cause**, from the **close notes**, i.e. what fixed it. The fix section is taken after "Resolution notes:" or "Action taken:", otherwise from the last sentence:
  - Hardware replaced/repaired
  - Restart/power cycle
  - Driver/patch update
  - Disk cleanup
  - Software fix/reinstall
  - Network fix
  - Reimage/rebuild
  - Access/account fix
  - User guidance/no fault
  - Known problem/workaround
  - Auto-cleared/monitoring
  - Unresolved/other
- **Text model ("Signal A"):** reads a ticket's words and gives a "device-health problem?" score.
  - Logistic Regression on word patterns (TF-IDF).
  - Trained on 36,974 tickets.
  - **Target:** P(the fix will be a hardware fix), where "hardware fix" means the close-note keywords say Hardware replaced, Reimage, Disk cleanup, Restart or Driver / patch update; Software fix and Access fix count as "not hardware"; other fixes are left out.
  - **AUC 0.972 on ticket topics it never saw** (headline: first 4 title words, near-duplicates merged); 0.985 on unseen templates (digits removed); 0.987 on a random split. So it isn't just memorising templates.

### Step 3: Features (`features.py`)
- **Positives:** devices that filed a device-health ticket. Their "reference date" is the ticket date.
- **Negatives:** the 10,000 healthy controls, given random reference dates drawn from the same date range.
- **Window:** a **21-day lookback ending 3 days before** the reference date, so **18 days** of telemetry (the 3-day gap means we predict, not react). A device needs at least 7 days of data, otherwise it's skipped.
- For each of the 15 metrics, 9 numbers:
  - **Level:** mean, min, max, first, last
  - **Trend:** spread (std), change (last − first), slope, and CUSUM ("how long has it drifted in the bad direction")
- 15 × 9 = **135 telemetry features per device**, plus 4 device-profile codes (model, manufacturer, chassis, OS; adopted in study 10).
- **Training set:** 11,941 devices, of which **501** had a device-health ticket (540 before the "Live caption" label fix). The locked week W37 has 3,100 devices and 165 positives.
- **Safety rule:** tickets after the last telemetry day (13 Sep) are not used, because there is no matching telemetry for them.

### Step 4: Model (`model.py`)
- **Algorithm:** **Extra Trees** (a forest of randomised decision trees that vote). It won against 9 other algorithm families.
- **Calibration:** **Platt scaling**, a small formula that maps the raw vote to an honest probability. Before, the model said 18.9% on average when reality was 5.4%. Now it says 5.4%.
- **Risk tiers = alert budgets** (how many devices the team can check a day), not probability cut-offs. The old "Critical >= 80%" tier was empty in every test, so it was dropped.

| Tier | Rule | On the unseen week (W37) |
|---|---|---|
| High | top 10 a day among devices with **no open or recent ticket** | 5 of 10 really got a device-health ticket (sample); about 1 in 40 at fleet scale |
| Elevated | top 50 a day (includes High) | 2 of 10 (sample); about 1 in 25 at fleet scale |
| Known problem | device already has an open or recent ticket and scores at least as high as the 50th new warning | listed separately, does not use the budget |
| Normal | everything else | |

- **Checked on the unseen week (W37):** ROC-AUC **0.768** (0.732-0.804), PR-AUC 0.305, top 25 = 21/25 (84%), with the 2,000-tree model and device profile. (The earliest version scored 0.712; see `outputs/RESULTS_CHANGELOG.md`.)
- **Lead time:** ROC-AUC stays at 0.76-0.78 from 1 to 14 days ahead (T21, with CIs). It works just as well 2 weeks early, which also means it sees long-running device state rather than a failure starting.
- A second model predicts "**any** ticket" (AUC 0.75), shown as extra information.
- **Model card** (`model_card.json`): every number, the top features, limitations.

### Step 5: Knowledge graph (`graph.py`)
- **Symptoms:**
  - A device has a symptom when a metric is beyond the **80th percentile** of healthy devices (chosen in study 4). "Disk used is higher than 80% of normal devices" = symptom "high disk".
  - 30 symptom types.
- **Graph:**
  - 15,529 nodes: symptoms, devices, hardware models, incidents, issues, fixes.
  - 36,757 links.
- **Patterns:**
  - Mines groups of symptoms that often go with an issue: 452 patterns.
  - Honest note: none is a very strong predictor (none doubles the risk) and many do not repeat on a new week, so alerts only show the **45 patterns that held on an unseen week**, as context, not evidence.

### Step 6: Root-cause memory (`memory.py`)
- **Library:** 2,228 past incidents on 1,803 devices. Each stores:
  - its telemetry pattern,
  - its ticket text,
  - its root cause,
  - its fix note,
  - its incident number.
- **Two situations:**

| Situation | Uses | Method chosen | Result (unseen week) |
|---|---|---|---|
| **New ticket** just opened | ticket text + telemetry | Text Logistic Regression | 1st guess right **66%**, in top 3 **87%** (dumb baseline 50% / 75%) |
| **Predicted alert** (no ticket yet) | telemetry only, 6 device causes | PCA distance + nearest past case, blended 20% with "how common each cause is" | top 3 **80%** vs baseline 78%; 1st guess 29% = baseline |

- For new tickets it also returns the **3 most similar past incidents** with the same cause (by ticket text only), and how each was fixed. Engineers can open them.
- Honest note: for alerts, telemetry alone does not beat the baseline, so **alerts show no root cause** (the alert-mode memory is kept for the thesis comparison only).

### Step 7: Predict (`predict.py`)
- Scores **11,934 devices** as of the latest data day (13 Sep).
- For each device:
  - **Risk and tier** (alert budget, see Step 4).
  - **Drivers:** which metrics push it furthest from normal, e.g. "disk 94%, normal range 40–70%, rising".
  - **Symptoms and matching pattern** (replicating patterns only).
  - **Likely issue:** "Disk / Storage" only when the disk is at least 90% full (the one issue telemetry can recognise); otherwise "Unknown".
  - **Recommended action** (e.g. "Free disk space remotely before the drive fills").
  - **Ticket status:**
    - No ticket (a true early warning)
    - Open ticket
    - Recent ticket
- **Output:** `alerts.parquet`.

### Step 8: Triage (`triage.py`)
- **63,283 open tickets.**
- The text model scores "is this really a device problem?"
- **Fusion:** we tested whether adding telemetry helps. It doesn't (text alone is better), so **text only** is used.
- Each ticket gets a root cause and similar past tickets.
- Flags "possibly misrouted" tickets (filed as software, look like hardware).
- **Output:** `triage.parquet`.

---

## Part 6: Tuning, or how every choice was proven

Run with `python run_tuning.py`, about 12 minutes.

**The fair-test rule for every study:**
1. Use the older weeks (W35, W36) to **choose**. Each week is tested by training on the other.
2. Keep the newest week (W37) **locked** and look at it only once at the end.
3. If two options are basically tied, pick the **simpler** one.

| # | Question | What we compared | Winner | Why |
|---|---|---|---|---|
| 1 | How many days of history? | 8 window settings | 21 days, ≥7 days of data | Best accuracy |
| 2 | Which prediction algorithm? | **297 combinations, 10 algorithms** (Random Forest, Extra Trees, Gradient Boosting, Logistic Regression, SVM, KNN, Naive Bayes, Decision Tree, SGD, baseline) | Extra Trees | Highest accuracy on older weeks |
| 3 | Which text model? | **264 combinations, 7 algorithms** | Logistic Regression | Best on unseen ticket wording (0.985) |
| 4 | Knowledge graph settings? | 36 settings | — | Best issue/fix accuracy |
| 5 | How to combine text + telemetry? | **16 methods**, 25 test rounds | Text only | 0.970 vs 0.963 for the old weighted rule, won 25 of 25 rounds |
| 6 | Final check | Old setup vs new setup on the locked week | — | Writes the "decision record" |
| 7 | Root cause method? | **1,933 configurations**: 15 similarity measures, many classifiers, text/hybrid/fusion, prior blending, 11 feature sets with the extra tables | New ticket: text LogReg. Alerts: PCA + nearest case + prior blend. | Best "rare-cause" score (macro-F1) **while the top 3 must be at least as good as the dumb list**. Extra tables gave +0.004, too small, not used. |
| 8 | Calibration + tier rules? | 8 calibration methods × 5 cut-off rules = 40 pairs | Platt + "probability ≥ target" | Most honest probabilities; tiers kept their promises |

Every combination is saved in `outputs/tuning/`:
- `*_summary.txt`: easy reading
- `*_detailed.txt`: every single combination
- `*_results.json`: data
- `0_TUNING_SUMMARY.txt`: the one-page decision record

---

## Part 7: The dashboard

Start it with `streamlit run dashboard/app.py`. It opens at `localhost:8601`.

| Page | What you see | Who uses it |
|---|---|---|
| **Command Center** | Big numbers, risk tiers, top risks, trends | Manager overview |
| **Early-Warning Alerts** | Ranked device list with tier (budget), reason, likely issue (disk only), action; filters | Support engineer |
| **Device 360** | One device: health charts vs normal range, model's reasons, symptoms, **feedback form** | Engineer investigating |
| **Triage Queue** | Open tickets ranked by "real device problem", with root-cause panel | Service desk |
| **Knowledge Graph** | Network picture of symptoms, issues, fixes; patterns | Analysts |
| **Model Performance** | Accuracy on the unseen week, ROC curve, calibration chart, tiers, lead time, top features | You / mentor |
| **Tuning & Selection** | Proof of every choice: decision record + tabs (Fusion, Root cause, **Calibration & tiers**, Predictor, Text, KG, Window) | You / mentor / reviewers |
| **Feedback & Learning** | What engineers confirmed or rejected, and how it feeds training | Team lead |

---

## Part 8: The feedback loop
1. An engineer opens a device and marks **"Confirmed issue"** or **"False alarm"**, and picks the **real root cause**.
2. This is saved to `artifacts/feedback.jsonl`.
3. On the next pipeline run:
   - confirmed devices become extra training examples,
   - confirmed causes are added to the root-cause library.

So the tool gets better as people use it.

---

## Part 9: Problems we found and fixed

| Problem | Why it mattered | Fix |
|---|---|---|
| `"1-4"` read as −4 | Wrong numbers | Range becomes its middle value |
| Same day counted many times | Ticket devices looked "busier", a fake clue | De-duplicated |
| "monitor" matched "Monitoring" | Wrong labels | Better rules |
| Mouse/keyboard tickets counted as device health | Telemetry can't see them | Separated as "peripheral" |
| "dispatch" matched "patch", "updated" meant driver fix | Wrong root causes | Tighter rules |
| Two models sharing one object | Hidden bug | Each model gets its own copy |
| KG study chose using the locked week | Unfair test | Now chooses on older weeks |
| **Extra tables only for ticket devices** | **Leak:** "has battery data = ticket" | Never used for prediction; tested fairly for root cause only |
| Alert top-3 list worse than dumb list | Misleading to engineers | New rule: top 3 must be at least as good as baseline, plus prior blending |
| Risk scores about 3.5× too high | "0.6" didn't mean 60% | Calibration |
| Newer SNOW weeks without telemetry | Would create a fake test week | Tickets after the last telemetry day are excluded |
| Gain from extra tables was tiny (+0.004) | Would add complexity for noise | Adopt only if +0.02 and wins every week |

---

## Part 10: Security
- The ServiceNow login was **written inside a script** and was shown in logs.
- It has been **moved to `.secrets/snow_headers.json`**: only the owner can read it, and it's excluded from git.
- **The service-account password still needs to be rotated (changed).**
- The dashboard only runs on the local machine (`localhost`).

---

## Part 11: Honest limits
- **Little history:** about 7 weeks of telemetry and 3 full weeks of tickets. Numbers are a direction, not final proof.
- **Only Orion-monitored PCs** can be scored. Most tickets are about servers, network gear, accounts and so on, which we can't link.
- **The probability is relative to our training mix** (all ticket devices + 10K healthy sample), which has more problems than the real fleet. That is why tiers are budgets (top N a day), and the dashboard shows the fleet-scale precision next to the sample one.
- **Labels come from keyword rules**, not hand-checked.
- **Root cause for alerts is weak** (no better than baseline), so alerts show none.
- **Device type explains a lot:** comparing only devices of the same hardware model, telemetry still ranks at about 0.60 ROC-AUC (M1). Most of the signal is about device health, not "this device files tickets" (device health vs other tickets: 0.68, M3).
- **Not live:** it runs on data downloaded up to 13 Sep.

---

## Part 12: Not done yet / next steps
1. **BigQuery pull:** `acquire.py` is ready. It needs approval for about 1.6 TB, or about 40 GB for just more weeks + serial-matched devices. It would allow:
   - using the extra tables for prediction,
   - adding more weeks.
2. **Finish the SNOW pull for W38–W40** (re-run when on VPN):
   `python3 experiments/pull_monthly_snow.py --days 22 --stop-before 2026-09-14`
3. **Production basics:**
   - git repo
   - automated tests
   - daily scheduling
   - monitoring
   - hosted dashboard with login
4. **Write-back:** put the alert and root cause into ServiceNow.
5. **Pilot** with one support team, using the feedback loop.

---

## Part 13: How to run things

| Command | What it does | Time |
|---|---|---|
| `python run_pipeline.py` | Run all 8 steps with the chosen settings | ~2 min |
| `python run_pipeline.py --refresh` | Re-read the raw data first | ~3 min |
| `python run_pipeline.py --from model` | Start from a later step | less |
| `python run_tuning.py` | Re-run all 8 studies, then the pipeline | ~12 min |
| `python run_tuning.py --only calibration` | Run one study | varies |
| `streamlit run dashboard/app.py --server.port 8601` | Open the dashboard | – |

---

## Part 14: Folder map

```
orion/
├── orion_ew/           ← THE PRODUCT (all logic)
│   └── tuning/         ← the 8 proof studies
├── dashboard/          ← the website (app.py + 8 pages in views/)
├── run_pipeline.py     ← run the product
├── run_tuning.py       ← run the proof studies
├── orion_config.py     ← BigQuery project/dataset names
├── data/               ← raw downloads (SNOW + Orion), not in git
├── artifacts/          ← what the pipeline produces (models, alerts, triage…)
├── outputs/tuning/     ← all comparison reports (the evidence)
├── outputs/…           ← older research reports
├── pipeline/           ← early research scripts (EDA, matching, SNOW API client)
├── experiments/        ← research experiments + data-pull scripts
├── docs/               ← architecture_diagram.html, ARCHITECTURE_PLAN.txt, MENTOR_SUMMARY.md, PROJECT_EXPLAINED.md
├── .secrets/           ← SNOW login (private, not in git)
├── logs/               ← run logs
└── tickets-subgraph/   ← separate Node app, not part of this tool
```

**Main artifacts** (in `artifacts/`):

| File | What it is |
|---|---|
| `telemetry.parquet` | Clean daily health per device |
| `telemetry_extra.parquet` | Extra tables (incident devices only, for testing) |
| `devices.parquet` | Device info (model, serial, OS…) |
| `incidents.parquet` | Clean tickets with labels and device link |
| `text_model.joblib` | Ticket-text model |
| `training_set.parquet` | The 11,941 training examples |
| `model.joblib` / `model_card.json` | Predictor + all its numbers |
| `knowledge_graph.pkl`, `patterns.parquet` | Knowledge graph + symptom patterns |
| `root_cause_memory.joblib`, `root_cause_cases.parquet` | Root-cause library |
| `alerts.parquet` | Today's device risk list |
| `triage.parquet` | Ranked open tickets |
| `tuned_params.json` | The winning settings from tuning |
| `population.json` | "Normal ranges" from healthy devices |
| `feedback.jsonl` | Engineer feedback (created when used) |
