# Orion Early Warning: what still needs to be built (review of the 11 Oct guide against the approved proposal)

*Saved from the user's review of 11 Oct 2026. Task status is tracked in `THESIS_STATUS.md` (rows B1-B8).*

Approved title: *Detecting Log/Metric Issues, Grouping Incidents with a Vector DB, and Explaining Impact via a Small
Knowledge Graph.* Approved RQs: RQ1 log-sequence anomaly detection; RQ2 fusing log-sequence and metric anomalies
for early warning; RQ3 a knowledge graph that links the anomalies. Approved work plan, Phase 3: final experiments,
plus "clean repo, run guide, demo subset".

## 1. Verdict

The project is close to complete. What remains:

1. Two parts of the approved scope need a small addition: an unsupervised metric anomaly baseline for RQ2, and
   duplicate-incident groups (not just topic clusters).
2. Four places where an examiner can break a result: M5 baseline fairness, an untuned LSTM, ~50,000 KG factors
   without multiple-testing correction, a tie-break bug in the capacity code.
3. Approved deliverables not yet built: API endpoints, a run guide, a demo subset, and the proposal's outcome
   measures (time-to-useful-signal, fewer duplicated triage steps).

## 1b. How the change of data affects this list

The proposal assumed public benchmarks (HDFS / LogHub logs, NAB metric series with labelled anomaly windows, GitHub
issues). The mid-term panel moved the project to Walmart production data:

| What the proposal assumed | What production data gives | Consequence |
|---|---|---|
| Metric series with labelled anomaly windows (NAB) | Daily aggregates per PC; ticket labels, no anomaly labels | Supervised models are natural; supervised log + metric fusion (S3 / F5) is a legitimate RQ2 answer |
| High-frequency service metrics | One value per PC per day | Spike / change detection is coarse; flat lead time partly a data property |
| Rich application / Kubernetes logs | Curated Windows event feed (~21 types; one event 97%) | RQ1 tests a narrower log source; dominant-event check (B3) needed |
| Service incidents with a blast radius | End-user PC tickets | Blast radius = PCs sharing a hardware model, driver or app version |
| GitHub issues: public, shareable | ServiceNow tickets: private; keyword labels; 17,153 of 669,597 link to a PC | Gold labels, linkage limits, fleet weighting, anonymisation, publication approval |
| "Privacy-preserving, repeatable, easy to share" | Data cannot leave Walmart | Reproducibility via a run guide + synthetic demo subset (B7) |

State every row in chapter 1 as an allowed deviation ("requested by the mid-term panel").

## 3. Tasks

- **B1** Unsupervised metric anomaly baseline (MUST): Isolation Forest and PCA on the 135 features, the "unusual
  readings" distance, a per-device CUSUM change detector; trained on clean controls of the selection weeks;
  evaluated against the ticket and critical-event labels on W35-W36, W37, W38-W41; false alarms per 1,000 devices per
  day at a threshold chosen on the selection weeks. OPTIONAL: fuse with the log anomaly scores (max, rank average,
  weighted rank average, noisy-OR). Output `b1_anomaly_fusion.md`.
- **B2** Fair frozen-time baseline for M5 (hardware-model rate from data up to 13 Sep only); fix the capacity
  tie-break in shared code; rerun capacity and fleet_new_weeks; changelog if numbers move.
- **B3** LSTM grid on W35 <-> W36 (embedding 16/32, hidden 32/64/128, window 10/20/50, epochs 3/10); dominant-event
  check (drop or collapse the dominant disk event); keep the F4 split. Update `s2_log_anomaly.md`.
- **B4** KG statistics: Benjamini-Hochberg FDR 5% on the screening; bundles (Jaccard >= 0.9); Mantel-Haenszel odds
  ratio stratified by hardware model with FDR; linked-anomaly lift (log and metric anomaly within 3 days); why-chain
  accuracy vs the majority baseline. Update `s4_kg_impact.md`, `kg.md`.
- **B5** Duplicate groups (similarity + 3-day window + same assignment group + same CI class) vs topic clusters; pair
  precision / recall vs SNOW links; group-size distribution; templated tickets excluded; threshold on W35-W36;
  index all tickets + daily upsert; Triage Queue "group of N open tickets" + a Groups view. Output
  `grouping_duplicates.md`.
- **B6** Text-side evaluation: macro / micro P / R / F1, confusion matrix, support; error analysis of 30
  misclassified tickets. Output `text_eval.md`.
- **B7** Read-only API (tornado: `/alerts`, `/device/{hashed_id}`, `/ticket/{number}/similar`, `/groups/open`); run
  guide (new README); synthetic demo subset (~300 PCs, 60 days, 2,000 tickets, raw format) that runs the pipeline
  and dashboard; clean repo export.
- **B8** Outcome measures: time-to-useful-signal (days from first alert to ticket) for backtests and M5 frozen;
  duplicated triage steps saved (from B5). Output `outcomes.md`.
- SHOULD: rolling retrain simulation on W38-W41; engineer rating of 20 alerts; change-point lead time from B1.
- Do not build: more predictor tuning, LightGBM, onset features, extra tables, supervised log sequence model, bigger KG.

Order: B2, B3, B1 (must), B4, B5, B6, B8, B7 (demo subset first), then the optional part of B1.
Ground rules: W37 locked; choose on W35 <-> W36 only; no LABEL_END change; production predictor settings unchanged;
adoption rule for new components; no tests; no BigQuery without dry run + approval; ask before deleting; CIs and
baselines; hashed IDs; changelog for headline changes; check disk.
