# Orion Early Warning: the gaps left after the full code and results review (v4, 11 Oct)

Source: `docs/full_report/` (A01-A05, B01-B05). Row numbers such as "A05 row 65" or "High #8" point to A05 section 16
(discrepancies) and A05 section 17.1 (High code notes). Git workflow and tests stay out of scope.

## 1. Verdict

Everything the proposal promised is built. The work left is about validity and presentation, not features.

1. **The future-weeks tests reuse training devices.** Of the 8,225 clean controls in W38-W41, 8,056 were training
   negatives for the frozen model. On the 169 it never saw, the frozen model scores 0.657 vs 0.738 for the
   device-type baseline (p = 1.85e-05). The headline "tie" (0.692 vs 0.682) is inflated. Affects M5, F5, F6, B8.
   Only W37 is device-disjoint: **W37 is the only clean headline today.**
2. **What is deployed is not always what was evaluated** (mode C, T34 "deployed" rows, KG below majority baseline,
   Alerts page probability tiers, "Power BI" keyword rule).
3. **The daily alerts catch fewer tickets than random** (66 distinct devices in 26 days; 0.9% vs random 0.9% at
   10/day, 2.3% vs 4.6% at 50/day; precision per alert 0.158 vs 0.031).

Also: 8 stale result files, 20+ stale tracker numbers, 114 discrepancies (12 High), privacy leaks.

## 2. What the evidence supports today

| Claim | Evidence | Holds? |
|---|---|---|
| Model ranks risk well above rules and random | W37 0.714 (0.686-0.740) vs rules 0.48-0.52 | Yes (device-disjoint) |
| Model beats device type | W37 0.714 vs hardware-model rate 0.710, p = 0.74 | No: tie |
| Telemetry adds signal within a device type | Pooled within-model 0.570 (0.546-0.596) | Yes, small |
| Model learns "files tickets" more than "device is failing" | Any-ticket 0.822; health vs other 0.556-0.625 | Yes: present it |
| RQ2: logs + metrics beat metrics | S3 +0.017 (p = 0.004), +0.009 (p = 0.24), W37 +0.020 (p = 5e-5) | Yes, small (check R1) |
| RQ2 on future weeks | F5 +0.020; vs other tickets +0.008 (p = 0.25) | Weak until device-disjoint |
| RQ1 | PCA 0.700 ~ rule 0.695 > Markov 0.609; tuned LSTM not adopted | Mostly negative answer |
| RQ3 | Linked RR 3.38; 17 factors survive adjustment; why-chain issue worse, fix better | Partly |
| Vector-DB grouping finds duplicates | Purity 0.92; link precision 0.012 (lower bound); no hand check | Not shown yet |
| Ticket text drives triage / root cause | Top-1 0.637 vs 0.422; macro-F1 0.378 vs 0.054 | Yes (labels unverified) |
| Frozen model holds on future weeks | Tie overall; loses on unseen devices | No, as reported |
| Alerts operationally useful | Higher precision, lower coverage than random | Not yet (R3) |

## 3. Tier 1: protect the work first

| # | Fix | Source |
|---|---|---|
| P1 | `sample_for_labelling.py`: refuse to overwrite the gold sample and key unless `--force` | High #20 |
| P2 | `misrouted_review.py`: explicit subcommand and an overwrite guard | High #21 |
| P3 | `freeze_model.py`: refuse if `FROZEN_MODEL.md` exists unless `--force` | High #18 |
| P4 | `freeze_results.py`: non-zero exit on any failed report; add the B3 step; `write_md` keeps the B3 section | High #8, #19 |
| P5 | `make_demo_data.py`: only delete inside `demo/` or a folder with a demo marker | High #22 |
| P6 | `vectordb.py`: assert `len(embeddings) == len(meta)`; write both files atomically | High #11 |
| P7 | `anonymise.py`: fail if the salt file is missing; never recreate it silently | A05 17.2 #27 |

## 4. Tier 2: validity fixes that change numbers (then one full rerun)

| # | Fix | Why | Source |
|---|---|---|---|
| V1 | Label rules: tighten broad patterns (`\bpower\b` matches "Power BI"); keyword ties go to a non-device-health class; print how many positives change | Wrong training positives | High #1 |
| V2 | Device profile as of the window end, not the latest `device_daily_detail` row | OS can change after a reimage | B01 features.py note 4 |
| V3 | Cap everything at `LABEL_END`: text-model training data, control exclusion, tuning studies 3 and 5 (W35 <-> W36 split, W37 locked) | Uses the future | A05 G1, G2 |
| V4 | Unsupervised vocabularies on training days only: S1/S2 template vocabulary and Critical-template list, S3 template filter, LSTM training events | Label-free look-ahead | A05 G2, 17.2 #7 |
| V5 | One window everywhere: 19 calendar days (21 lookback, 3 gap, both ends kept); S3 / F5 log features same window; fix model card, Device 360, docs | Methods must be exact | A05 row 44 |
| V6 | One "known problem" rule (any ticket in the last `RECENT_TICKET_DAYS`) for product, backtest, monitoring, B8; one tie-break (`evaluation._desc_order`) in model.py and calibration.py | Three definitions today | A05 rows 36, 39 |
| V7 | Backtest: exclude every trained host from scoring; fix the "no device is both trained on and scored" text | D11 devices trained and scored | A05 rows 71-72 |

Then `run_tuning.py` (W35 <-> W36 only), the pipeline, every report; log headline changes in
`outputs/RESULTS_CHANGELOG.md`. The frozen 13 Sep model stays the clean future test.

## 5. Tier 3: a device-disjoint future test (needs approval, about $0.6)

| # | Task |
|---|---|
| D1 | Pull the 4 core Orion tables for ~10,000 fresh random devices (never pulled, active W38-W41, 27 Jul - 9 Oct); dry run first; store as "fresh controls", never train on them |
| D2 | Rerun M5, F6, B8 with fresh controls and unseen positives: all devices / unseen only / fresh controls |
| D3 | F5: unseen-device subset (log tables for fresh controls optional, dry run first) |
| D4 | Approve the W38-W41 fleet count (dry run 4.13 GB, ~$0.03) |

If D1 is declined: put the unseen-device result (0.657 vs 0.738) in the M5 headline and treat M5, F5, F6, B8 as
optimistic.

## 6. Tier 4: make deployed = evaluated

| # | Fix | Source |
|---|---|---|
| E1 | Mode C: drop from product claims; relabel `root_cause.md`, `text_eval.md`, decision record as "study-7 winner (research only)" (or implement `extra_groups` and evaluate the deployed version) | High #2, #4, #14; row 65 |
| E2 | T34 retrieval: rerun with the current configuration or retire `retrieval.md`; rerun S5 retrieval on the current index | High #5, #6 |
| E3 | KG: decision record says the chosen setting is below the majority baseline for issue type; keep the KG for "usual fix" and why-chains; never show the KG issue on alerts; fix dashboard text | High #13; rows 84, 96 |
| E4 | Tiers: budgets only; fix Alerts page and Tuning tier tab; fix `reports.py` 0.8/0.6/0.4 on the raw score | High #16; rows 34, 35, 64 |
| E5 | Two text models for one question (fallback LR C = 3 vs tuned C = 10 balanced): use one | Row 18 |
| E6 | Misrouted flag fires on 1 ticket: hide it or mark it experimental | A04 11.4 |
| E7 | Feedback loop: simulate engineer confirmations or describe as unevaluated design | Row 26 |
| E8 | Mode B is text-only: fix "ticket text + telemetry" in memory.py, triage, Triage Queue page | Row 68 |

## 7. Tier 5: strengthen the RQ answers

| # | Task |
|---|---|
| R1 | RQ2 within-hardware-model AUC of early fusion vs metrics only, on S3 folds and W37 |
| R2 | RQ2 headline from S3 (device-disjoint) + W37; F5 secondary with its caveat |
| R3 | Alert cool-down (N chosen on the selection period); rerun B8 |
| R4 | Cluster bootstrap (hardware models) for the W37 headline, the fusion gain and M1 |
| R5 | Grouping hand check from B5 groups at 0.80 and 0.90; precision with Wilson CIs |
| R6 | Rolling retrain simulation on W38-W41 (deployment simulation) |
| R7 | Model card and limitations generated from result files |

## 8. Tier 6: privacy and security

| # | Fix | Source |
|---|---|---|
| S1 | `kg_impact.chains` hostname prefixes -> salted hashes | High #10 |
| S2 | API: mask titles, hash numbers, localhost, token | High #12; 17.2 #22 |
| S3 | `export_clean_repo.py` scan: salt, hostnames, BigQuery names, absolute paths, user IDs | High #23 |
| S4 | Pre-commit hook fails open; missing patterns | 17.2 #29 |
| S5 | Raw incident numbers and hosts in dashboard and artifacts: internal only; `THESIS_MODE` for screenshots | 17.2 #28 |
| S6 | `verify=False` in the SNOW pulls: TLS on with the company CA bundle | High #17 |
| S7 | T41: anonymise everything under `outputs/thesis/` | Deferred |

## 9. Tier 7: results hygiene, then the final freeze

1. Regenerate stale files: `retrieval.md`, `vectordb_retrieval.csv`, `grouping.md`, `d10_d11_negatives.md`, all 4 audits.
2. Add missing CIs (A05 18.2 item 18).
3. Remove typed numbers from reports and the model card (rows 1-29).
4. Move `experiments/` and `pipeline/` to `legacy/`; fix "provably misclassified" in `docs/ARCHITECTURE_PLAN.txt`.
5. After the gold labels: `freeze_results.py` -> `results_final/`.

## 10. Human tasks

Approve D1 / D4 (now); gold labels after P1 and V1; B5 hand check after R5; M8 and B6 sheets; engineer rating sheet
(optional); publication approval (now).

## 11. Writing (after the freeze)

Figures, tables, `RESULTS.json` (T42-T44), data report (T45), decision record (T46). Headline framing: W37 0.714, tie
with device type; within-model 0.57; ticket-filing 0.822 vs health-vs-other 0.56-0.63 (D11 confound as a
contribution); RQ answers as in section 2; the device-disjoint future test (D2).

## 12. Do not do

Retune to rescue numbers. Add selection weeks. Choose anything on W37, W38 or later. Build new components. Install
LightGBM. Expand the KG.

## 13. Order

| Step | Work | Who |
|---|---|---|
| 1 | Tier 1 guards (P1-P7) | Agent |
| 2 | Approve D1, D4; ask for publication approval | You |
| 3 | Tier 2 fixes (V1-V7) -> retune -> pipeline -> reports | Agent |
| 4 | Gold labelling starts | You |
| 5 | Tier 3 (D1-D3) | Agent |
| 6 | Tier 4 (E1-E8) and Tier 5 (R1-R7) | Agent |
| 7 | Tier 6 privacy (S1-S7) | Agent |
| 8 | Gold labels -> T30 / T31 -> Tier 7 -> final freeze | Agent |
| 9 | Figures, tables, writing | Both |
