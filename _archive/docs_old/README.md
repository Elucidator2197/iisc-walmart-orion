# Documentation and report index

*Generated 2026-10-22 by `python3 scripts/write_docs_index.py`. Start with the top-level [README](../README.md); how to run every stage is in [RUNBOOK.md](RUNBOOK.md).*

| key document | for |
|---|---|
| [../README.md](../README.md) | start here: what the project does, how to run it, where outputs go |
| [RUNBOOK.md](RUNBOOK.md) | every stage of `run_all.py`: command, inputs, outputs, check, time |
| [MODELS.md](MODELS.md) | the models in use and how they were chosen (links to the selection register) |
| [DECISIONS.md](DECISIONS.md) | dated decisions |
| [CHANGELOG.md](CHANGELOG.md) | v4 and v5 changes |
| [PRIVACY.md](PRIVACY.md) | what is masked when, and the final clean export |
| [DATA_CATALOG.md](DATA_CATALOG.md), [SPLITS.md](SPLITS.md), [LABELS.md](LABELS.md), [FEATURES.md](FEATURES.md) | data, weekly splits, labels v4 / v5, model inputs |

## Start here and project status

`./` - top-level guides and trackers.

| file | title |
|---|---|
| [README.md](../README.md) | Orion Early Warning |
| [THESIS_BUILD_GAPS.md](../THESIS_BUILD_GAPS.md) | Orion Early Warning: what still needs to be built (review of the 11 Oct guide against the approved proposal) |
| [THESIS_GAPS.md](../THESIS_GAPS.md) | Orion Early Warning: gaps to close before thesis submission |
| [THESIS_GAPS_v4.md](../THESIS_GAPS_v4.md) | Orion Early Warning: the gaps left after the full code and results review (v4, 11 Oct) |
| [THESIS_STATUS.md](../THESIS_STATUS.md) | Thesis status tracker |

## Project documentation

`docs/` - how the project works (this index lives here).

| file | title |
|---|---|
| [docs/AGENT_HANDOFF_REPORT.md](AGENT_HANDOFF_REPORT.md) | Orion Early Warning: complete hand-off report for the next agent |
| [docs/ARCHITECTURE.md](ARCHITECTURE.md) | Architecture |
| [docs/CHANGELOG.md](CHANGELOG.md) | Changelog |
| [docs/CONFIG_CONSTANTS.md](CONFIG_CONSTANTS.md) | Constants moved into configs/ |
| [docs/DATA_CATALOG.md](DATA_CATALOG.md) | Data catalog |
| [docs/DATA_INVENTORY.md](DATA_INVENTORY.md) | Data inventory |
| [docs/DECISIONS.md](DECISIONS.md) | Decisions |
| [docs/FEATURES.md](FEATURES.md) | Model inputs |
| [docs/LABELS.md](LABELS.md) | Ticket labels: v4 and v5 |
| [docs/MENTOR_SUMMARY.md](MENTOR_SUMMARY.md) | Orion Early Warning — Mentor Summary (4 Oct 2026) |
| [docs/MODELS.md](MODELS.md) | Models |
| [docs/PRIVACY.md](PRIVACY.md) | Privacy |
| [docs/PROJECT_EXPLAINED.md](PROJECT_EXPLAINED.md) | Orion Early Warning: the whole project explained from zero |
| [docs/PROJECT_REPORT.md](PROJECT_REPORT.md) | Orion Early Warning: detailed project report |
| [docs/README.md](README.md) | Documentation and report index |
| [docs/RUNBOOK.md](RUNBOOK.md) | Runbook |
| [docs/SPLITS.md](SPLITS.md) | Weekly splits (v5) |
| [docs/STATUS_FOR_HANDOFF.md](STATUS_FOR_HANDOFF.md) | Orion Early Warning: complete status for hand-off (9 Oct 2026) |
| [docs/labelling_guide.md](labelling_guide.md) | Labelling guide: gold labels for Orion tickets |

## Full technical report

`docs/full_report/` - chapter-by-chapter report and the v4 numbers.

| file | title |
|---|---|
| [docs/full_report/00_index.md](full_report/00_index.md) | Orion Early Warning: full technical report (index) |
| [docs/full_report/A01_architecture_and_data.md](full_report/A01_architecture_and_data.md) | A01 - Architecture and data (sections 0-5) |
| [docs/full_report/A02_features_models_eval.md](full_report/A02_features_models_eval.md) | A02 - Features, models and evaluation (sections 6-8) |
| [docs/full_report/A03_tuning_studies.md](full_report/A03_tuning_studies.md) | A03 - Tuning studies (section 9) |
| [docs/full_report/A04_research_and_ticket_side.md](full_report/A04_research_and_ticket_side.md) | A04 - Research analyses, ticket side and product (sections 10-12) |
| [docs/full_report/A05_safeguards_config_results.md](full_report/A05_safeguards_config_results.md) | A05 - Safeguards, config, results index, discrepancies, open issues (sections 13-18) |
| [docs/full_report/B01_code_orion_ew.md](full_report/B01_code_orion_ew.md) | B01 - Code walkthrough: `orion_ew/` (package, excluding `orion_ew/tuning/`) |
| [docs/full_report/B02_code_tuning.md](full_report/B02_code_tuning.md) | B02 - Code walkthrough: `orion_ew/tuning/` |
| [docs/full_report/B03_code_dashboard.md](full_report/B03_code_dashboard.md) | B03 - Code walkthrough: `dashboard/` |
| [docs/full_report/B04_code_scripts_runners.md](full_report/B04_code_scripts_runners.md) | B04 - Code walkthrough: `scripts/`, `run_pipeline.py`, `run_tuning.py`, `orion_config.py` |
| [docs/full_report/B05_code_experiments_pipeline.md](full_report/B05_code_experiments_pipeline.md) | B05 - Code walkthrough: `experiments/` and `pipeline/` (research-phase code) |
| [docs/full_report/V4_NUMBERS.md](full_report/V4_NUMBERS.md) | V4 numbers (current values) |

## Model selection register and mentor settings

`docs/thesis/` - every tuned choice and why.

| file | title |
|---|---|
| [docs/thesis/MENTOR_SETTINGS.md](thesis/MENTOR_SETTINGS.md) | Settings tried and chosen (for mentor review) |
| [docs/thesis/MODEL_SELECTION_REGISTER.md](thesis/MODEL_SELECTION_REGISTER.md) | Model selection register |

## Thesis reports (current results)

`outputs/thesis/results/` - one report per result, regenerated by scripts/regenerate_results.py.

| file | title |
|---|---|
| [outputs/thesis/results/ablation.md](../outputs/thesis/results/ablation.md) | T22 - Ablation study |
| [outputs/thesis/results/b1_anomaly_fusion.md](../outputs/thesis/results/b1_anomaly_fusion.md) | B1 - Unsupervised metric anomaly baselines (RQ2, anomaly layer) |
| [outputs/thesis/results/b4_kg_stats.md](../outputs/thesis/results/b4_kg_stats.md) | B4 - Knowledge-graph statistics (RQ3): multiple testing, bundles, device-type adjustment, linked anomalies, why-chain accuracy |
| [outputs/thesis/results/backtest.md](../outputs/thesis/results/backtest.md) | T20 - Prospective backtest |
| [outputs/thesis/results/capacity.md](../outputs/thesis/results/capacity.md) | T18 - Capacity curve |
| [outputs/thesis/results/d10_d11_negatives.md](../outputs/thesis/results/d10_d11_negatives.md) | D10 + D11 - exclude virtual machines, add other-ticket devices as negatives |
| [outputs/thesis/results/feedback_sim.md](../outputs/thesis/results/feedback_sim.md) | T38 - Feedback-loop simulation |
| [outputs/thesis/results/fleet_new_weeks.md](../outputs/thesis/results/fleet_new_weeks.md) | F6 - Fleet numbers on the new weeks (W38-W41) |
| [outputs/thesis/results/grouping.md](../outputs/thesis/results/grouping.md) | S5 - Vector DB: similar-incident retrieval and ticket grouping |
| [outputs/thesis/results/grouping_duplicates.md](../outputs/thesis/results/grouping_duplicates.md) | B5 - Duplicate ticket groups (text + 3 days + same team + same CI class) |
| [outputs/thesis/results/grouping_threshold.md](../outputs/thesis/results/grouping_threshold.md) | Grouping threshold curve (F8) |
| [outputs/thesis/results/issue_type.md](../outputs/thesis/results/issue_type.md) | T28 - Issue-type head for alerts |
| [outputs/thesis/results/kg.md](../outputs/thesis/results/kg.md) | T35 - Knowledge-graph evaluation |
| [outputs/thesis/results/lead_time.md](../outputs/thesis/results/lead_time.md) | T21 - Lead time |
| [outputs/thesis/results/learning_curve.md](../outputs/thesis/results/learning_curve.md) | T26 - Learning curve |
| [outputs/thesis/results/m1_beyond_device_type.md](../outputs/thesis/results/m1_beyond_device_type.md) | M1 - What telemetry adds beyond device type |
| [outputs/thesis/results/m3_linkability.md](../outputs/thesis/results/m3_linkability.md) | M3 - Linkability control |
| [outputs/thesis/results/m5_frozen_new_weeks.md](../outputs/thesis/results/m5_frozen_new_weeks.md) | M5 - Frozen model on the new weeks (W38-W41) |
| [outputs/thesis/results/m8_error_analysis.md](../outputs/thesis/results/m8_error_analysis.md) | M8 - Error analysis (locked week) |
| [outputs/thesis/results/outcomes.md](../outputs/thesis/results/outcomes.md) | B8 - Operational outcomes |
| [outputs/thesis/results/permutation_importance.md](../outputs/thesis/results/permutation_importance.md) | T23 - Permutation importance |
| [outputs/thesis/results/retrieval.md](../outputs/thesis/results/retrieval.md) | T34 - Similar-incident retrieval |
| [outputs/thesis/results/root_cause.md](../outputs/thesis/results/root_cause.md) | T33 - Root-cause significance |
| [outputs/thesis/results/rq1_core.md](../outputs/thesis/results/rq1_core.md) | RQ1 - Can device telemetry predict a device-health ticket before it is filed? |
| [outputs/thesis/results/s1_log_templates.md](../outputs/thesis/results/s1_log_templates.md) | S1 - Log templates (Drain3) |
| [outputs/thesis/results/s2_b3_sections.md](../outputs/thesis/results/s2_b3_sections.md) | B3a. LSTM tuning (grid chosen on W35 <-> W36) |
| [outputs/thesis/results/s2_log_anomaly.md](../outputs/thesis/results/s2_log_anomaly.md) | S2 - RQ1: log sequence anomaly detection |
| [outputs/thesis/results/s3_fusion.md](../outputs/thesis/results/s3_fusion.md) | S3 - RQ2: log + metric fusion |
| [outputs/thesis/results/s3_fusion_prospective.md](../outputs/thesis/results/s3_fusion_prospective.md) | S3 prospective - RQ2 fusion on W38-W41 (F5) |
| [outputs/thesis/results/s4_kg_examples.md](../outputs/thesis/results/s4_kg_examples.md) | S4 examples - RQ3 knowledge-graph evidence (F7) |
| [outputs/thesis/results/s4_kg_impact.md](../outputs/thesis/results/s4_kg_impact.md) | S4 - RQ3: knowledge graph linking, replication and blast radius |
| [outputs/thesis/results/sensitivity_fixed_settings.md](../outputs/thesis/results/sensitivity_fixed_settings.md) | Sensitivity of fixed settings (report only) |
| [outputs/thesis/results/shap_agreement.md](../outputs/thesis/results/shap_agreement.md) | T24 - Shapley drivers and explanation agreement |
| [outputs/thesis/results/stability.md](../outputs/thesis/results/stability.md) | T19 - Week-pair stability |
| [outputs/thesis/results/text_eval.md](../outputs/thesis/results/text_eval.md) | B6 - Text classification evaluation (root cause, issue type) |

## Thesis checks and audits

`outputs/thesis/checks/` - validity audits T08-T11.

| file | title |
|---|---|
| [outputs/thesis/checks/calibration_fit.md](../outputs/thesis/checks/calibration_fit.md) | T09 - Calibration-fit audit |
| [outputs/thesis/checks/sampling.md](../outputs/thesis/checks/sampling.md) | T10 - Control sampling and fleet count |
| [outputs/thesis/checks/text_split.md](../outputs/thesis/checks/text_split.md) | T11 - Text-model split audit |
| [outputs/thesis/checks/weekday_check.md](../outputs/thesis/checks/weekday_check.md) | T08 - Weekday leak check |

## Thesis top level

`outputs/thesis/` - frozen model, model card.

| file | title |
|---|---|
| [outputs/thesis/FROZEN_MODEL.md](../outputs/thesis/FROZEN_MODEL.md) | Frozen model |
| [outputs/thesis/model_card.md](../outputs/thesis/model_card.md) | Model card: Orion Early Warning - device-health incident predictor |

## Outputs top level

`outputs/` - results changelog and other summaries.

| file | title |
|---|---|
| [outputs/RESULTS_CHANGELOG.md](../outputs/RESULTS_CHANGELOG.md) | Results changelog |

## Labelling

`outputs/labelling/` - gold-label protocol and guides (sheets are .csv next to them).

| file | title |
|---|---|
| [outputs/labelling/GOLD_PROTOCOL.md](../outputs/labelling/GOLD_PROTOCOL.md) | Gold-label protocol: old vs v4 device-health label rule |
| [outputs/labelling/engineer_rating_guide.md](../outputs/labelling/engineer_rating_guide.md) | Engineer rating sheet - how to fill it in |

## Review pack

`outputs/review_pack/` - masked external review pack.

| file | title |
|---|---|
| [outputs/review_pack/REVIEW_PACK.md](../outputs/review_pack/REVIEW_PACK.md) | Orion Early Warning: review pack |
| [outputs/review_pack/REVIEW_PACK_CHECK.md](../outputs/review_pack/REVIEW_PACK_CHECK.md) | Review pack identifier check |

## Older result snapshots

`outputs/thesis/` - earlier versions of the reports, kept for comparison.

| file | title |
|---|---|
| [outputs/thesis/results_400trees](../outputs/thesis/results_400trees) | snapshot folder |
| [outputs/thesis/results_pre_b2](../outputs/thesis/results_pre_b2) | snapshot folder |
| [outputs/thesis/results_pre_d11](../outputs/thesis/results_pre_d11) | snapshot folder |
| [outputs/thesis/results_pre_s0](../outputs/thesis/results_pre_s0) | snapshot folder |
| [outputs/thesis/results_pre_topup](../outputs/thesis/results_pre_topup) | snapshot folder |
| [outputs/thesis/results_pre_v4](../outputs/thesis/results_pre_v4) | snapshot folder |

## Dated runs and checks

`runs/<date>_<name>/` - one folder per run or check, never reused (git-ignored). Main files:

| run | files |
|---|---|
| `2026-10-14_privacy_scan` | report.md |
| `2026-10-14_privacy_scan_splits` | report.md |
| `2026-10-14_restructure_check` | CHECK.md, check_new_code.json, check_old_code.json |
| `2026-10-14_splits_dry_run` | counts.json |
| `2026-10-15_label_check` | DECISION.md, GOLD_PROTOCOL_amendment_DRAFT.md, LABEL_GUIDE.md, label_key.csv, label_sheet.xlsx, sample.json, second_rater.xlsx, second_rater_key.csv |
| `2026-10-15_labels_v5` | GOLD_PROTOCOL_amendment_DRAFT.md, counts.json, review_examples.md |
| `2026-10-15_labels_v5_r2` | counts.json, review_examples.md |
| `2026-10-15_privacy_scan` | report.md |
| `2026-10-15_privacy_scan_label_check` | report.md |
| `2026-10-15_privacy_scan_label_check_r2` | report.md |
| `2026-10-15_privacy_scan_labels` | report.md |
| `2026-10-15_splits_dry_run` | counts.json |
| `2026-10-22_features` | core_readings_pull_check.json, eventlog.json, health_app_perf.json, health_battery.json, health_driver_errors.json, health_perf_category.json, health_smart.json, health_system_events.json ... |
| `2026-10-22_label_check_backup` | label_sheet.xlsx, second_rater.xlsx |
| `2026-10-22_label_check_scoring` | DECISION_first_run_without_undecided.md, label_sheet_as_scored.xlsx, label_sheet_as_scored_2.xlsx |
| `2026-10-22_pull` | REPORT.md, approvals.json, backfill_coverage_by_week.csv, backfill_coverage_summary.csv, backfill_plan.csv, overlap_8_9_oct.csv, overlap_examples.json, plan.csv ... |

