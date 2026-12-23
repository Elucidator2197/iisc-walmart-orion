# WINDOW_LIMIT: how long a window the readings can hold (ROUNDS step 0)

Computed by `docs/build_log/scripts/window_limit.py` from the stores (read only).

| item | value | source |
|---|---|---|
| First day with readings | **2025-09-08** | `data/store/fleet/telemetry/` (earliest `date` of the first weekly file, 2025-W37.parquet); 248,332 to 251,497 PCs a day in that first week against 325,838 to 327,360 in 2026-W14.parquet |
| Earliest reference day in frame R1 | **2026-01-31** (2026-W05, a Saturday) | `data/cases/frame_R1.parquet`, column `ref_day` |
| Warning gap in use | 3 days | `configs/frame.yaml` r1.gap_days |
| Last day a window may end (earliest reference day minus the gap) | 2026-01-28 | |
| Longest testable window | **142 days** | days from the first reading day to that end: 2025-09-08 to 2026-01-28 |

How a window is read (`src/ew/cases/frame.py:154-155`, `docs/OPEN_QUESTIONS.md` OQ-19): for `window_days` L the eligibility counts days with readings in [end - L, end] and the features read [end - (L - gap), end], with end = reference day - gap. So L must not reach back before the first reading day for the earliest reference day.

## Window contest (42 settings in the grid before this step)

| window_days | min_days | model | window starts (earliest reference day) | fits |
|---|---|---|---|---|
| 30 | 7 | reference | 2025-12-29 | yes |
| 45 | 7 | reference | 2025-12-14 | yes |
| 60 | 7 | reference | 2025-11-29 | yes |
| 90 | 7 | reference | 2025-10-30 | yes |
| 180 | 7 | reference | 2025-08-01 | **NO: before the first reading day** |
| 120 | 7 | reference | 2025-09-30 | yes |
| 45 | 14 | reference | 2025-12-14 | yes |
| 30 | 7 | extra_trees | 2025-12-29 | yes |
| 45 | 7 | extra_trees | 2025-12-14 | yes |
| 60 | 7 | extra_trees | 2025-11-29 | yes |
| 90 | 7 | extra_trees | 2025-10-30 | yes |
| 180 | 7 | extra_trees | 2025-08-01 | **NO: before the first reading day** |
| 120 | 7 | extra_trees | 2025-09-30 | yes |
| 14 | 7 | reference | 2026-01-14 | yes |
| 21 | 7 | reference | 2026-01-07 | yes |
| 150 | 7 | reference | 2025-08-31 | **NO: before the first reading day** |
| 270 | 7 | reference | 2025-05-03 | **NO: before the first reading day** |
| 365 | 7 | reference | 2025-01-28 | **NO: before the first reading day** |
| 45 | 3 | reference | 2025-12-14 | yes |
| 45 | 5 | reference | 2025-12-14 | yes |
| 45 | 10 | reference | 2025-12-14 | yes |
| 45 | 21 | reference | 2025-12-14 | yes |
| 14 | 7 | extra_trees | 2026-01-14 | yes |
| 21 | 7 | extra_trees | 2026-01-07 | yes |
| 150 | 7 | extra_trees | 2025-08-31 | **NO: before the first reading day** |
| 270 | 7 | extra_trees | 2025-05-03 | **NO: before the first reading day** |
| 365 | 7 | extra_trees | 2025-01-28 | **NO: before the first reading day** |
| 30 | 3 | reference | 2025-12-29 | yes |
| 60 | 3 | reference | 2025-11-29 | yes |
| 90 | 3 | reference | 2025-10-30 | yes |
| 30 | 5 | reference | 2025-12-29 | yes |
| 60 | 5 | reference | 2025-11-29 | yes |
| 90 | 5 | reference | 2025-10-30 | yes |
| 30 | 10 | reference | 2025-12-29 | yes |
| 60 | 10 | reference | 2025-11-29 | yes |
| 90 | 10 | reference | 2025-10-30 | yes |
| 30 | 14 | reference | 2025-12-29 | yes |
| 60 | 14 | reference | 2025-11-29 | yes |
| 90 | 14 | reference | 2025-10-30 | yes |
| 30 | 21 | reference | 2025-12-29 | yes |
| 60 | 21 | reference | 2025-11-29 | yes |
| 90 | 21 | reference | 2025-10-30 | yes |

Not testable: window_days [150, 180, 270, 365].

## Gap contest (18 settings)

A gap fits when the feature window keeps at least 7 reading days: 45 - gap + 1 >= 7, and the eligibility window still starts on or after 2025-09-08.

| gap_days | design | feature-window days | eligibility window starts | fits |
|---|---|---|---|---|
| 1 | r1 | 45 | 2025-12-16 | yes |
| 3 | r1 | 43 | 2025-12-14 | yes |
| 14 | r1 | 32 | 2025-12-03 | yes |
| 1 | all_saturday | 45 | 2025-12-16 | yes |
| 3 | all_saturday | 43 | 2025-12-14 | yes |
| 14 | all_saturday | 32 | 2025-12-03 | yes |
| 2 | r1 | 44 | 2025-12-15 | yes |
| 2 | all_saturday | 44 | 2025-12-15 | yes |
| 5 | r1 | 41 | 2025-12-12 | yes |
| 5 | all_saturday | 41 | 2025-12-12 | yes |
| 7 | r1 | 39 | 2025-12-10 | yes |
| 7 | all_saturday | 39 | 2025-12-10 | yes |
| 10 | r1 | 36 | 2025-12-07 | yes |
| 10 | all_saturday | 36 | 2025-12-07 | yes |
| 21 | r1 | 25 | 2025-11-26 | yes |
| 21 | all_saturday | 25 | 2025-11-26 | yes |
| 28 | r1 | 18 | 2025-11-19 | yes |
| 28 | all_saturday | 18 | 2025-11-19 | yes |

Gaps that do not fit: none. The gap contest is unchanged.
