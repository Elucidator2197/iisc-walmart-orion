# Split numbers of frame R1 (read from the frame files; nothing trained, no make plan/run)

Source: `data/cases/frame_R1.parquet` (full, 485,056 rows), `frame_R1_dev.parquet` (dev, 215,725 rows), `frame_R1_smoke.parquet` (1% of PCs, 4,341 rows); only the columns `week`, `label`, `weight`, `ref_day`, `label_end` and the four `purge_<week>` flags were read. The fold arithmetic is `ew.cases.folds.fold_masks` (`src/ew/cases/folds.py:59-66`): training = reference weeks before the validation week minus the rows flagged `purge_<week>`; validation = the rows of that week. The saved `data/cases/folds.json` and `frame_purge_counts_R1.csv` give the same numbers as the tables below, and docs/PLAN.md:147-152 (section 2.6) states the same full-scale training and validation rows and cases.

## 1. Rows, cases and healthy rows per reference week, full scale (W05 to W39)
A "case" is a row with label 1; healthy = label 0. Rows W05 to W34 are the Saturday design (`configs/frame.yaml:31,33`: Saturday reference days, `sat_last_week: 34`); W35 to W39 are the v6 design (`configs/frame.yaml:22,34`, `healthy_per_case: 50`), which is why those weeks hold fewer rows.

| Reference week | Rows | Cases | Healthy rows | Share of rows | Share of cases |
|---|---|---|---|---|---|
| 2026-W05 | 14,040 | 277 | 13,763 | 2.89% | 2.87% |
| 2026-W06 | 12,601 | 249 | 12,352 | 2.60% | 2.58% |
| 2026-W07 | 12,106 | 239 | 11,867 | 2.50% | 2.48% |
| 2026-W08 | 13,215 | 261 | 12,954 | 2.72% | 2.71% |
| 2026-W09 | 13,646 | 269 | 13,377 | 2.81% | 2.79% |
| 2026-W10 | 12,957 | 256 | 12,701 | 2.67% | 2.66% |
| 2026-W11 | 11,268 | 223 | 11,045 | 2.32% | 2.31% |
| 2026-W12 | 10,608 | 210 | 10,398 | 2.19% | 2.18% |
| 2026-W13 | 11,452 | 227 | 11,225 | 2.36% | 2.36% |
| 2026-W14 | 11,667 | 230 | 11,437 | 2.41% | 2.39% |
| 2026-W15 | 11,345 | 225 | 11,120 | 2.34% | 2.33% |
| 2026-W16 | 11,377 | 226 | 11,151 | 2.35% | 2.35% |
| 2026-W17 | 12,627 | 251 | 12,376 | 2.60% | 2.60% |
| 2026-W18 | 13,758 | 273 | 13,485 | 2.84% | 2.83% |
| 2026-W19 | 13,297 | 264 | 13,033 | 2.74% | 2.74% |
| 2026-W20 | 13,970 | 277 | 13,693 | 2.88% | 2.87% |
| 2026-W21 | 14,669 | 291 | 14,378 | 3.02% | 3.02% |
| 2026-W22 | 16,619 | 329 | 16,290 | 3.43% | 3.41% |
| 2026-W23 | 19,119 | 379 | 18,740 | 3.94% | 3.93% |
| 2026-W24 | 17,945 | 355 | 17,590 | 3.70% | 3.68% |
| 2026-W25 | 15,597 | 309 | 15,288 | 3.22% | 3.21% |
| 2026-W26 | 15,796 | 313 | 15,483 | 3.26% | 3.25% |
| 2026-W27 | 18,462 | 366 | 18,096 | 3.81% | 3.80% |
| 2026-W28 | 20,237 | 401 | 19,836 | 4.17% | 4.16% |
| 2026-W29 | 19,891 | 393 | 19,498 | 4.10% | 4.08% |
| 2026-W30 | 18,988 | 376 | 18,612 | 3.91% | 3.90% |
| 2026-W31 | 17,697 | 350 | 17,347 | 3.65% | 3.63% |
| 2026-W32 | 17,519 | 346 | 17,173 | 3.61% | 3.59% |
| 2026-W33 | 18,749 | 372 | 18,377 | 3.87% | 3.86% |
| 2026-W34 | 17,065 | 338 | 16,727 | 3.52% | 3.51% |
| 2026-W35 | 8,773 | 184 | 8,589 | 1.81% | 1.91% |
| 2026-W36 | 7,527 | 155 | 7,372 | 1.55% | 1.61% |
| 2026-W37 | 7,544 | 159 | 7,385 | 1.56% | 1.65% |
| 2026-W38 | 6,928 | 142 | 6,786 | 1.43% | 1.47% |
| 2026-W39 | 5,997 | 121 | 5,876 | 1.24% | 1.26% |
| **total** | **485,056** | **9,636** | **475,420** | 100% | 100% |

Dev scale (same 9,636 cases; training rows thinned to 20 healthy rows per case, validation weeks keep 50: `configs/frame.yaml:57`; PLAN.md:1148):

| Reference week | Rows | Cases | Healthy rows | Share of rows | Share of cases |
|---|---|---|---|---|---|
| 2026-W05 | 5,764 | 277 | 5,487 | 2.67% | 2.87% |
| 2026-W06 | 5,215 | 249 | 4,966 | 2.42% | 2.58% |
| 2026-W07 | 4,992 | 239 | 4,753 | 2.31% | 2.48% |
| 2026-W08 | 5,484 | 261 | 5,223 | 2.54% | 2.71% |
| 2026-W09 | 5,625 | 269 | 5,356 | 2.61% | 2.79% |
| 2026-W10 | 5,349 | 256 | 5,093 | 2.48% | 2.66% |
| 2026-W11 | 4,623 | 223 | 4,400 | 2.14% | 2.31% |
| 2026-W12 | 4,328 | 210 | 4,118 | 2.01% | 2.18% |
| 2026-W13 | 4,734 | 227 | 4,507 | 2.19% | 2.36% |
| 2026-W14 | 4,822 | 230 | 4,592 | 2.24% | 2.39% |
| 2026-W15 | 4,679 | 225 | 4,454 | 2.17% | 2.33% |
| 2026-W16 | 4,691 | 226 | 4,465 | 2.17% | 2.35% |
| 2026-W17 | 5,227 | 251 | 4,976 | 2.42% | 2.60% |
| 2026-W18 | 5,693 | 273 | 5,420 | 2.64% | 2.83% |
| 2026-W19 | 5,517 | 264 | 5,253 | 2.56% | 2.74% |
| 2026-W20 | 5,767 | 277 | 5,490 | 2.67% | 2.87% |
| 2026-W21 | 6,044 | 291 | 5,753 | 2.80% | 3.02% |
| 2026-W22 | 6,808 | 329 | 6,479 | 3.16% | 3.41% |
| 2026-W23 | 7,834 | 379 | 7,455 | 3.63% | 3.93% |
| 2026-W24 | 7,342 | 355 | 6,987 | 3.40% | 3.68% |
| 2026-W25 | 6,416 | 309 | 6,107 | 2.97% | 3.21% |
| 2026-W26 | 6,491 | 313 | 6,178 | 3.01% | 3.25% |
| 2026-W27 | 7,560 | 366 | 7,194 | 3.50% | 3.80% |
| 2026-W28 | 8,286 | 401 | 7,885 | 3.84% | 4.16% |
| 2026-W29 | 8,129 | 393 | 7,736 | 3.77% | 4.08% |
| 2026-W30 | 7,760 | 376 | 7,384 | 3.60% | 3.90% |
| 2026-W31 | 7,200 | 350 | 6,850 | 3.34% | 3.63% |
| 2026-W32 | 7,120 | 346 | 6,774 | 3.30% | 3.59% |
| 2026-W33 | 7,639 | 372 | 7,267 | 3.54% | 3.86% |
| 2026-W34 | 6,942 | 338 | 6,604 | 3.22% | 3.51% |
| 2026-W35 | 3,648 | 184 | 3,464 | 1.69% | 1.91% |
| 2026-W36 | 7,527 | 155 | 7,372 | 3.49% | 1.61% |
| 2026-W37 | 7,544 | 159 | 7,385 | 3.50% | 1.65% |
| 2026-W38 | 6,928 | 142 | 6,786 | 3.21% | 1.47% |
| 2026-W39 | 5,997 | 121 | 5,876 | 2.78% | 1.26% |
| **total** | **215,725** | **9,636** | **206,089** | 100% | 100% |

## 2. The four validation folds
Purged = rows of the Saturday design whose label window reaches the validation Monday. Only the W36 fold has any (all 17,065 rows of W34, 338 of them cases); the W35 rows are not purged because the v6 design references them on their ticket day. Training rows are net of the purged rows.

Full scale:

| Fold | Training rows | Training cases | Purged rows | Purged cases | Validation rows | Validation cases |
|---|---|---|---|---|---|---|
| W36 | 439,995 | 8,721 | 17,065 | 338 | 7,527 | 155 |
| W37 | 464,587 | 9,214 | 0 | 0 | 7,544 | 159 |
| W38 | 472,131 | 9,373 | 0 | 0 | 6,928 | 142 |
| W39 | 479,059 | 9,515 | 0 | 0 | 5,997 | 121 |

Dev scale (validation rows and cases are the same as at full scale; training is thinned):

| Fold | Training rows | Training cases | Purged rows | Purged cases | Validation rows | Validation cases |
|---|---|---|---|---|---|---|
| W36 | 180,787 | 8,721 | 6,942 | 338 | 7,527 | 155 |
| W37 | 195,256 | 9,214 | 0 | 0 | 7,544 | 159 |
| W38 | 202,800 | 9,373 | 0 | 0 | 6,928 | 142 |
| W39 | 209,728 | 9,515 | 0 | 0 | 5,997 | 121 |

Smoke (1% of PCs by salted hash; shown only because the smoke chain scores W39, or W38 and W39 for the predictor, `configs/frame.yaml:56`):

| Fold | Training rows | Training cases | Purged rows | Purged cases | Validation rows | Validation cases |
|---|---|---|---|---|---|---|
| W36 | 3,920 | 97 | 146 | 2 | 85 | 0 |
| W37 | 4,151 | 99 | 0 | 0 | 73 | 0 |
| W38 | 4,224 | 99 | 0 | 0 | 58 | 1 |
| W39 | 4,282 | 100 | 0 | 0 | 59 | 1 |

## 3. What the frozen model is trained on before it scores the locked test
- Weeks: all reference weeks **W05 to W39** (`configs/freeze.yaml:5-6`; PLAN.md:668 section 7.7 step 1: "A, B and A+B are each fitted on all R1 rows of W05 to W39").
- Scale: **full** by default (`src/ew/__main__.py:272-273`: `--scale` defaults to full; smoke and dev run only on a temporary root, tests): 485,056 rows and 9,636 cases, PLAN.md:1191 and 1283 ("Final model on all 485,056 rows"). Dev-thinned rows are not used for the final model.
- Purge: no fold purge applies (that is for validation Mondays). The freeze applies its own rule (`src/ew/freeze/training_rows.py:27-29`): it drops rows whose label window (`label_end`) reaches the Monday of the first unread week, W40 (`configs/freeze.yaml:7`; the comment there says the last Saturday row is W34, the v6 rows of W35 to W39 also end by Sunday W39). In the frame that count is **0**: the last `label_end` is 2026-09-27, the Sunday of W39 (checked above: no row has `label_end` on or after the Monday of W40; the code stores this count as `purged_rows` in the freeze record, `training_rows.py:34`).
- The locked weeks are never read here or before the freeze marker exists (`training_rows.py:1-6` docstring; PLAN.md:154, 668). (Detector-score training rows are out-of-fold by PC group, `src/ew/detectors/base.py:33`; I did not re-read the calibration code for this note.)

## 4. Locked-test and live-check weeks in the frame files
Counted by the `week` column only (no values read):
| File | Rows in weeks after W39 (W40 to W43) | Last reference week | Last `ref_day` | Last `label_end` |
|---|---|---|---|---|
| frame_R1.parquet | **0** | 2026-W39 | 2026-09-27 | 2026-09-27 |
| frame_R1_dev.parquet | **0** | 2026-W39 | 2026-09-27 | 2026-09-27 |
| frame_R1_smoke.parquet | **0** | 2026-W39 | 2026-09-27 | 2026-09-27 |
The frame stops at W39 (`configs/frame.yaml:37` `tickets_cutoff "2026-09-28"`: tickets opened on or after that day are never read; PLAN.md:154). The locked-test rows are built separately, after the freeze (`src/ew/cases/locked.py:1,111`, written to `data/cases/locked_<which>.parquet`; I counted nothing there and read nothing).
