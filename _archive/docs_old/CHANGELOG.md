# Changelog

*v4, v5, v5.1, v5.3 and v6 so far (2026-10-24). Headline result changes of every report run are in `outputs/RESULTS_CHANGELOG.md`;
dated decisions in [DECISIONS.md](DECISIONS.md).*

## Prompt D (download everything) - 24 Oct 2026

- **Retired Mac/other PCs (step 2):** 7,823 PCs, 638,594 PC-days (W05-W30), 26 weekly files filed to
  `data/raw/orion/core_readings_daily/<week>/retired_mac_other.jsonl.gz`.
- **Older readings (step 2b):** 38,613,264 PC-days (2025-W37 to 2026-W05), 21 weekly files filed to
  `data/raw/orion/core_readings_daily/<week>/older_readings.jsonl.gz`.
- **Newest readings + users (step 3):** 661,623 PC-days + 331,756 user-weeks (W43) filed to
  `core_readings_daily` and `device_user_weekly`.
- **Source catalog (step 4):** 28 tables, 380 columns cataloged (`docs/source_catalog.csv`).
- **Filing:** `move_raw_to_store.py` extended with `FLAT_TABLE` dict for flat-layout pulls
  (`table_YYYY-Www.jsonl.gz`); 49 files moved, sha256 0 mismatches.
- **Results:** 758 rows logged to `outputs/results/all_results.csv` (18,085 total).

## v7 prep (Prompt 11c) - 24 Oct 2026 (not frozen)

- **Caller link:** confirmed DROP (mean gain +0.0066, bootstrap CI [-0.0006, +0.0147] includes 0; reverted to name links).
- **Driver/app features:** BigQuery pull completed (1,989 GB, $12.43); `6a_all_top100` (driver + app presence flags)
  passes the add-on rule (+0.0217, 4/4); 7C pool top25-200 also pass.
- **Extended examples:** W23-W34 built (12 additional weeks, 2,625 DH cases).
- **Learning curve:** flat -- 5 weeks (0.7639) equals all weeks (0.7641).
- **Wide window test:** 50 configs; best 90d/7/ET AUC 0.7859 vs v6's 45d/7/RF 0.7638 (+0.022). Longer windows
  consistently help; ET outperforms RF at longer windows.
- **Algorithm contest:** 393 settings, 12 families (45d window, 11e extras). Winner: XGBoost 0.7818, then ET 0.7805,
  RF 0.7768. Note: contest used 45d features, not the 90d winner from the window test.
- **Add-on contests:** 5 of 21 groups pass: driver_app_6a_all_top100 (+0.0217, 4/4), 7C top25-200 (+0.022-0.029).
- **List design:** best precision daily/10/7d (0.200). Disk rule top-50 prec 0.335 (beats model on disk-full PCs).
  Quota list prec 0.47-0.57.
- **Mac check:** 40K Macs, 93% with telemetry, 14/15 readings present (cpu_queue missing). Data sufficient.
- **No v7 frozen or served.** Final freeze deferred to Prompt 11c2 after Prompt 11f audit.
- **Results:** 904 rows logged to `outputs/results/all_results.csv` (17,326 total).
- **Scripts:** `scripts/log_results_11c.py`, `scripts/p11c_*.py`; studies in
  `runs/2026-10-24_11c/STUDIES_prompt_11c.md`.

## v6 final - 23 Oct 2026 (frozen and served)

- **Studies:** `scripts/v6_studies.py` (failure types, own-normal z-scores, PC-model rate, survival, list design);
  `scripts/v6_test_list.py` (the list design on the test weeks); `scripts/write_results.py` -> `docs/RESULTS.md`.
- **Freeze and test:** `models/v6/2026-10-23/`; `v5_production.py` locked test scores v5.3 as the reference for v6 and
  adds store / never-store groups; groups over 50k rows use 200 bootstrap resamples (+ DeLong interval).
- **List design:** `configs/serving.yaml` `LIST_CADENCE: weekly`, `LIST_DAY`, `LIST_HORIZON_DAYS`; the daily scorer takes
  the tiers from the latest Monday's ranking.
- **Reproduction:** `run_all.py` runs the fleet variants (`ORION_VARIANT=v6` / `v6r`): fleet group builder, fleet tuning
  (`scripts/v6_tune.sh`, `scripts/v6_settings.py`), the variant's own folders, state and run folders.
- **Packages:** lifelines 0.30.3, scikit-survival 0.23.1; scikit-learn kept at 1.5.2.
- **Fleet store:** W40-W43 telemetry added to `data/fleet/` (registry unchanged: population as of the freeze).

## v6 retune - 23 Oct 2026 (uniform fleet; not frozen)

- **Filing:** `move_raw_to_store.py` knows fleet_uniform / fleet_agg and `--pull-day`.
- **Fleet store:** `scripts/build_fleet_store.py` -> `data/fleet/` (telemetry W31-W39, registry, profile history,
  ticket links incl. text names); `store.py` switches to it for `population: fleet` (variant v6).
- **Examples:** `v5_dataset.sample_healthy` (all device-health cases, >= 50 others per case, `sample_weight`).
- **Groups:** `scripts/build_features_fleet.py` (from the raw fleet files) -> `data/features_v6/`.
- **Tuning:** `MissingAsMissing` is a scikit-learn classifier and wraps every candidate when `missing: donor`; the
  window study tries Random Forest and Extra Trees over the variant's window grid; LightGBM and XGBoost installed.
- **Checks:** `scripts/v6_population.py`, `scripts/v6_checks.py` (baselines, fleet_tiers); `scripts/write_studies.py`
  -> `docs/thesis/STUDIES.md`; mentor page has a uniform-population section.

## v5.3 run - 23 Oct 2026 (served)

- **Data catalogue:** `scripts/build_data_catalog.py` rewritten: every raw table and column with pulls, weeks,
  coverage per week (sampled), use (input, label rule, linking, ticket side, knowledge graph, monitoring, display),
  flags for columns in only some pulls or weeks, and the unused columns present everywhere; also
  `docs/data_catalog_columns.csv`.
- **Missing readings:** `models.estimators.MissingAsMissing` (settings `predictor.missing: donor`); optional
  `drop_readings`.
- **Variant v5.3** in `configs/splits.yaml` (v5.1's population, examples and groups; own models / reports folders).
- **New script:** `scripts/v5_3_checks.py` (pullcheck, within_pull, windows, addon).
- **Locked-test stage:** scores every earlier v5 model as a reference (v5, v5.1) and adds groups inside the
  ticket-selected pulls; MANIFEST title names the variant.
- **Reports:** `v5_report.py` writes the v5.3 section first; mentor page sections 15-17; FEATURES.md has the v5.3
  input rules (also in `scripts/write_features_doc.py`).
- **Serving:** `SERVING_VERSION: v5.3`.

## v5.1 run - 23 Oct 2026 (store PCs only)

- **Why:** v5 partly learned the pull signature of the PCs downloaded because they had tickets (new_pcs, text_pcs):
  on store PCs it scored 0.579 on the locked test against 0.618 for v4. v5 is kept unchanged for the record.
- **Variants:** `configs/splits.yaml` has `VARIANT` (env `ORION_VARIANT`) and per-variant output folders; v5.1 writes
  to `data/examples_v5.1/`, `data/features_v5.1/`, `outputs/tuning_v5.1/`, `artifacts/v5.1/`, `models/v5.1/`,
  `reports/v5.1/`. `splits.outputs(variant)` reads another variant's folders.
- **Population:** every example has a `pull` column (store / fresh / new_or_text); `splits.check_population` stops a
  run if a training, tuning, test or live row comes from a pull selected by tickets. `store.usable_pcs_v5` keeps store
  and fresh PCs only (daily scoring passes `population="all"`: every PC is scored in operation).
- **Add-on contests:** two new rules (coverage by store sub-pull; the gain must survive with the sub-pull known); no
  group kept.
- **Locked-test stage:** scores the served variant, the saved v5 model (v5.1 runs), v4 and the PC-model baseline on
  the same examples; paired DeLong tests against each; predictions carry `pull`.
- **New scripts / options:** `scripts/v5_1_checks.py` (folds = serving decision on the clean folds, short_history,
  v52), `scripts/v5_duplicate_threshold.py --exclude-templated`; `v5_alert_explanations.py` follows the variant;
  daily scoring evidence columns fixed (`disk_pct_last`, not `disk_pct__last`); `v5_report.py` writes the v5.1
  section first in `docs/RESULTS_v5.md` and the v5.1 mentor page (v5's kept as `docs/old/MENTOR_SETTINGS_v5.md`).

## v5 run - 22-23 Oct 2026

- **New data filed:** the 22 Oct pulls (8-21 Oct extension, new PCs, text-named PCs, backfill of missing extra-table
  runs, ServiceNow gap days, refreshed W40-W41, W42-W43) moved into `data/raw/` with checksums; the weekly store, the
  PC registry (37,228 PCs), links (25,023 tickets on a PC under v5, incl. 2,530 text-name links) and both label
  versions rebuilt. Telemetry now ends 21 Oct.
- **Store builder:** pull names for the new pulls; ticket-copy priority (fresh W40-W41 copies win, training weeks keep
  theirs, gap days fill missing days); big tables merged in host partitions; a disk watchdog stops a build below
  16 GB free.
- **Labels:** v5 is the label version (`LABEL_VERSION: v5`) with only the kept rules (store-device removal,
  physical-damage flag).
- **Splits:** locked test 28 Sep - 11 Oct; new live-check role W42-W43 (12-21 Oct), scored once with the locked test.
- **Inputs:** all groups rebuilt for W35-W43; performance categories left out; event-only tables count 0 on telemetry
  days; event-log group from the store.
- **Tuning:** smoke mode (one setting, fold 1), per-setting checkpoints and `--resume`; v5 label end in the runner.
- **Production v5 (stages 11-17):** `scripts/v5_production.py` (train and freeze to `models/v5/`, locked test and
  live check scored once to `reports/v5/locked_test/`, daily scoring, monitoring), `scripts/v5_ticket_side.py`,
  `scripts/v5_kg.py`, `scripts/v5_addon_contests.py`, `scripts/v5_report.py`; dashboard and API follow
  `SERVING_VERSION` (v5 default, v4 selectable). Nothing in `artifacts/` or `outputs/` of v4 is written.

## v5 - preparation (14-22 Oct 2026)

### Data
- One data store: raw pulls filed (checksum-verified renames) into `data/raw/<source>/<table>/<week>/`, compressed,
  never edited; weekly layers `data/daily/telemetry/`, `data/daily/extra/<table>/`, `data/tickets/<week>.parquet`;
  every file in `data/MANIFEST.csv` with size and sha256; checks in `scripts/check_data_store.py`; catalog in
  `DATA_CATALOG.md`.
- PC key (`pc_key`) = salted hash of the full computer name in every layer; PC registry `data/daily/pcs.parquet`;
  names whose letter-case variants have disjoint serials are flagged ambiguous and not used.
- Ticket link v5: a ticket links to a PC only when exactly one usable machine matches (28 tickets change vs v4).
- `extra_metrics_v5` reads the October and September pulls together (fixes v4's September-only extra tables) and can
  return one daily frame per table.

### Protocol
- Weekly splits v5 (`configs/splits.yaml`, `SPLITS.md`): four forward folds, label cut-off 27 Sep, locked test
  W40-W41 scored once, fresh-PC test, one training week per PC, add-on rule (+0.02, 3 of 4 folds), leak check.
- Locked test as the product scores it: seen PCs added, the known-problem rule applied, reported for all and unseen
  PCs; pull check of the fresh-PC test.
- `scripts/build_examples.py` writes the examples to `data/examples/<week>.parquet`.

### Labels
- Label version v5 stored beside v4 per ticket (`data/tickets/labels/<week>.parquet`, `LABELS.md`); reader switch
  `store.tickets_v5(labels=...)` / `ORION_LABEL_VERSION`; default v4.
- Blind label check (`scripts/build_label_check.py`, `scripts/score_label_check.py`): v5 = v4 with the store-device
  removal applied; physical damage its own flag (`physical_damage`, left out of prediction labels; hardware on the
  ticket side); every add rule dropped; routine-request removal not applied (`DECISION.md`, 22 Oct). Applying it is
  Prompt 8.
- Models read ticket text only through `labels.model_text` (title + description); work notes and close notes are
  label-only.

### Inputs
- 15 extra input groups (529 inputs) in `data/features/<group>/<week>.parquet`: the 8 extra Orion health tables,
  network adapter and DHCP, event-log templates present in every week, driver / app / OS version changes, BIOS and
  driver age, OS release, disk size, device profile and the model's past device-health rate (per fold), derived
  personal values (`FEATURES.md`). Not adopted or tested yet.

### Running
- `run_all.py`: 17 stages in a fixed order, a dated `runs/` folder and manifest rows per stage, a check per stage,
  resume after a crash, start / stop at a named stage, pull only when asked (`RUNBOOK.md`).
- `run_pipeline.py --to` runs a slice of the serving pipeline.
- `scripts/move_raw_to_store.py --undo` prints the folders it would touch and refuses on the real `data/raw/` without
  `--confirm`.

## v4 - 12 Oct 2026

Tier 1 guards (P1-P7), Tier 2 fixes (V1-V7), retune, pipeline and every report rerun; old values in
`outputs/thesis/results_pre_v4/`, frozen copy in `models/v4/` and `reports/v4/`.

- **Labels (V1):** product names and app restarts no longer count as device words; keyword ties between a
  device-health class and another class go to the other class.
- **Leakage fixes:** device profile as of the window end (V2); nothing after `LABEL_END` = 13 Sep, incl. the text
  model (V3); log vocabularies fitted on training days only (V4); one window everywhere (V5); one known-problem rule
  and one tie-break (V6); the backtest never scores a trained device (V7).
- **Guards (P1-P7):** labelling sheets, the freeze and the demo refuse to overwrite; vector-index writes are atomic;
  the salt file is never recreated silently.
- **Retune -> product:** Random Forest (2,000 trees in production), 30-day window ending 3 days before, minimum
  coverage 3 days, no profile, no onset, Platt calibration, capacity tiers. W37 ROC-AUC 0.6834 (was 0.714 before v4
  on the same week with the earlier settings and labels).
- **Tier 3 data:** 10,000 fresh controls and the W38-W41 fleet count (350,817 devices).
- **Gold-label protocol** written before any sample was drawn (old vs v4 rule); sample of 300 drawn; no labels yet.
- **Sensitivity of fixed settings** reported (no setting changed).

Earlier history (9-11 Oct: freeze of the 13 Sep model, S0 pull, D10 / D11, retune, research studies S1-S5, B1-B8,
F2-F8) is in `THESIS_STATUS.md` section 5.
