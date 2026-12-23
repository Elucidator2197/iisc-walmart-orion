# mixed_v2: the MIXED architecture with the detector scaling fixed (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/mixed_v2/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored and no reading dated after 6 Sep 2026 was opened; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls (off VPN); one heavy process at a time; free disk never under 27 GB (floor 20 GB).

Companions: `MIXED_V1.md` (step 18, the "before"), `DIRECT_V1.md`, `DIRECT_DAILY_V1.md` (the alert setup), `ALGORITHMS.md/.csv` (rows "... mixed_v2"), `reports/mixed_v2/*.csv`, `tables.md` (every table of this step), `compare_with_step18.md` (the same tables beside step 18; section 8 below), `configs/contests/mixed_v2.yaml`, `configs/experiments/mixed_v2_F{1,2,3}.yaml`, `configs/mixed_v2_columns.yaml` (the count columns), `configs/algorithms.yaml` (`detector.robust_zscore_capped`), `results/runs/index.csv` (11 new rows: 3 experiments, 8 `detector_grid`), `results/mixed_v2/for_step19/`.

## 1. Answer in short

Same setup as step 18: frame_v3b, 12 families and 147 columns (+ 2 change series), weekly Saturday scoring, one fleet list, 7-day window, calibration on W28-W31, XGBoost with the step-16 setting, budgets 1% and 5%, 1,359 frame tickets for naming and 1,127 whole-fleet tickets (9 Aug - 6 Sep) for early warning, paired intervals from 1,000 resamples of PCs.

- **The scaling is fixed, the detector is not much better.** The scores are now on a readable scale (0 to 5) instead of up to 10^9, and the share of PC-days "off the scale" falls from 9-86% (step 18, 100,000 or more) to 2.5-55% (at the cap). But 5 families still have a fifth or more of their PC-days at the cap: App crashes and app performance 55%, Orion events and Windows system log 47%, Network 25%, Graphics 21%, Restarts and uptime 21%. The reason is the column minimum: for a count column it is 0.35 in log units (a column that is mostly 0 and sometimes 1), so one event is already 2 units, a few events are 5, and a family of 35 columns reaches the cap on one of them often. The strongest-column score therefore still measures "something changed in one of many columns" in these families.
- **Detector checks (ROC-AUC of a family score, validation):** for the related issue: Battery 0.903 (0.879 in step 18; still largely "has a battery": 35.7% of rows have a score), Disk 0.658 (0.649), Driver 0.590 (0.589), Slow/CPU 0.513 (0.479), Freezing/CPU 0.546 (0.549), Crash/Restarts 0.538 (0.597), Boot/Restarts 0.455 (0.498), Wi-Fi/Network 0.522 (0.591), Crash/Orion events 0.536 (0.521), Boot/Orion events 0.523 (0.496). For any issue the 12 scores run from 0.467 to 0.605 (0.467 to 0.610 in step 18). Some went up (CPU, Orion events and system log, Graphics), some down (Restarts, Network, Disk space for any issue); there is no general gain.
- **The 8 settings on the training weeks (5-fold-by-week cross-validation of the F3 fusion, 3,570 scorable training tickets): 2,870 to 2,935 tickets named in the top 3** (a spread of 1.8%). Chosen by the rule fixed before the run (most top-3 tickets): **cap 5, top 1, larger of own and peer** (2,935; the second is 2,929). The differences between settings are small; the choice is weakly supported.
- **Fusion, validation:** F2 names 1,122 of 1,359 tickets in the top 3 against 1,170 for direct A3r: **-48 (-72 to -23)** (step 18: -43); F3 1,139 against 1,158 for direct A4: **-19 (-41 to +4)** (step 18: -17). Top 1: F2 780 against 777 (+3, -32 to +39; step 18: -27), F3 766 against 786 (-20, -50 to +12; step 18: -21). Mean ROC-AUC 0.827 (F2), 0.835 (F3) against 0.864 and 0.868 for direct (step 18: 0.831, 0.837). F1 (the 12 scores alone) names 1,084 in the top 3 (step 18: 1,100) and 657 in the top 1 (685). **So the scaling fix changes nothing that matters for naming.**
- **By issue (top 3, mixed_v2 minus direct, intervals excluding zero):** F2 minus A3r: Disk -12 (-21 to -4), Driver -16 (-29 to -3), Battery -13 (-20 to -7), Crash -15 (-26 to -3); Freezing +5 (-0 to +11). F3 minus A4: Battery -11 (-18 to -5); the rest are inside the intervals (Crash -10, -20 to +0). Battery is lost as in step 18: the direct models read the battery-health day count and flag directly.
- **Early warning, whole fleet, against weekly direct A4 (210 at 1%, 338 at 5%, 188 split):** Saturday F3 list 188 at 1% (-22, -47 to +1), 309 at 5% (-29, -62 to +0), 178 split (-10, -32 to +11); F2 list 148 (-62), 280 (-58), 136 (-52). Step 18: 190, 312, 175 (F3) and 138, 264, 124 (F2). Days of warning of the F3 list: median 3, mean 3.26 at 1% and 3.37 at 5% (weekly A4 3.25 and 3.43).
- **Event triggers still catch nothing beyond chance.** Triggers alone (20% of the budget): 0 tickets from 2,892 alerts at 1% (0.4 expected from the same number of alerts on random PCs), 2 (0-5) from 14,460 at 5% (1.9 expected); the whole budget as triggers: 2 (0-5) from 14,460 at 1% (1.9 expected) and 8 (3-14) from 67,245 at 5% (8.4 expected). Saturday F3 list (80%) + daily triggers (20%): 176 at 1% (-34, -60 to -12) and 295 at 5% (-43, -73 to -15), i.e. 12 and 14 fewer than the F3 list alone. Step 18 had 0-12 caught: the same random level.
- **The "why" (top 2 unusual families) matches the ticket's issue in 30% (1%) and 30% (5%) of the tickets caught by the F3 list**, against 24% and 25% for two random families; the top 1 family matches in 16% and 17%. F2: 35% and 30% (chance 21% and 24%). Step 18: 34% and 32% (F3), 33% and 38% (F2). No improvement.
- **For step 19:** carry **mixed_v2** (section 7). It is not better than mixed_v1 on any outcome measure, but it is no worse, its scores are on a readable scale, its setting was chosen on training weeks only, and it is the version whose scores the later steps can read as "how many units from normal". Both architectures go into step 19 either way; mixed_v2 is not an improvement over direct.

## 2. Settings

**Frame and blocks, hours, intervals, ticket worlds, calibration, fusion model** as `MIXED_V1.md` section 2 (frame_v3b gap 1; train W22-W31 = 25 May - 2 Aug; validation W32-W36 = 3 Aug - 6 Sep; hours = resolved minus opened, summed, no cap; 1,359 and 1,127 tickets; an issue the PC already has open is not offered; XGBoost learning rate 0.03, depth 3, 200 rounds, subsample 0.8, minimum child weight 1, `scale_pos_weight`, hist, logloss, seed 0, unweighted rows; F1 12 family scores, F2 + PROFILE, F3 + HISTORY; isotonic calibration on W28-W31 out-of-fold scores). The family scores enter the model as they are (0 to 5); step 18 used log(1 + score), a monotone change that XGBoost does not feel. No logistic-regression quick check in this step.

**Detector** `src/ew/algos/detector/robust_zscore_capped.py`, registered as `detector: robust_zscore_capped`; settings in `configs/algorithms.yaml` (fixed `own_days` 28, `min_values` 7, `col_min_percentile` 25; grid `cap` {5, 10}, `top_k` {1, 3}, `distance` {own, own_and_peer}; `default` = the chosen setting).
- Same readings, 147 columns + 2 change series, 12 families, peers (317,948 PCs, 473 hardware models), alert days (25 May - 6 Sep) and "current value = the reading of the day before the alert day" as step 18.
- **Count columns** (92 of 149: events, crashes, log entries, driver and app errors, changes; list in `configs/mixed_v2_columns.yaml`) are replaced by log(1 + value) before anything else (own window, peer statistics, distance). The other 57 (CPU, memory and disk levels, uptime, battery, bad-block share, adapters, DHCP, graphics, top processes, application CPU and memory levels) are used as they are.
- **Scale** of a column for a PC and a day = the largest of: the PC's own MAD over the previous 28 days (when it exists: 7 or more values), the peer MAD (same hardware model that day; when 7 or more PCs have a value), the **column minimum**. Column minimum = the 25th percentile of the non-zero own MADs of the column over the scorable PC-days of the 70 training alert days (25 May - 2 Aug), whole fleet (`col_min_full.json`; values 0.004 to 2.4, median 0.35; 2 columns, two adapter makers, have no non-zero MAD in training and use 1.0).
- **Distance**: own = |x - own median| / scale (missing without 7 own values); own_and_peer = the larger of |x - own median| and |x - peer median| (over the centres that exist) / scale. Capped at `cap`. **Family score** = mean of the `top_k` largest capped distances of the family (all of them when the family has fewer; missing when none).
- Computed once for the whole fleet for the 105 alert days, a table at a time (14 min, about 17 GB of memory): both distance modes at once, keeping the 3 largest distances of every family clipped at 10 (quantised to 1/6,000), from which the family score of every setting of the grid follows exactly (a cap is monotone: the top k of capped = the capped top k). Function check: the numba pass against a plain numpy reference on 400 (PC, day) pairs x 12 families x all 8 settings (32,372 values): largest difference 8e-5 (the quantisation step).

**The grid (training weeks only).** For each of the 8 settings: the family scores of the 71,631 training frame rows, F3 (12 + PROFILE 63 + HISTORY 49 = 124 inputs), XGBoost with the step-16 setting, the five folds by week of the frame (two weeks each, fitted on the other eight); each held-out fold is calibrated by isotonic regression fitted on the out-of-fold scores of the OTHER eight training weeks (a week is never calibrated with itself); the tickets of the training weeks named in the top 3 and top 1 are counted (3,570 tickets with a frame row). **Rule fixed before the run:** most top-3 tickets, then most top-1, then highest mean out-of-fold ROC-AUC. All 8 are rows of the run index (kind `detector_grid`, alert-setup field says "validation: not used for choosing"); the validation weeks were scored once, with the chosen setting (`mixed_v2_F1/F2/F3`).

**Triggers and "why"** as step 18 (20% of the weekly budget, equal share per family, thresholds = the lowest score whose mean weekly new alerts over the 10 training weeks does not exceed the allowance, the issue named by the best training ROC-AUC, open 7 days, weekly cap, checked daily 3 Aug - 6 Sep; the "why" = the two families with the highest percentile against the training distribution). **One change forced by the cap:** with cap 5 and top 1, 3-55% of the PC-days are tied at the cap, far more than the allowance of one family (about 0.01% of the PC-days a week), so a strict threshold would give those families no alert at all. The triggers and the "why" therefore read `trigger_scores.npy`: the same score, with the PC-days at the cap told apart by the mean of their 3 largest distances (clipped at 10) divided by 10, and the PC-days with all three at 10 (up to 12.7% of the PC-days of a family) put in a fixed pseudo-random order (seed 0) above the rest. The fusion models never see this score. In the combined setup, thresholds at the 99.9th percentile of the training days; the thresholds of 6 families (App crashes, Orion events, Battery, Network, Graphics, Top processes) lie in the pseudo-random block, so these triggers pick among the fully saturated PC-days at random.

## 3. Interpretation choices of this step (the brief left them open)

1. "Scale floor = the larger of own MAD, peer MAD and a column minimum" is used as the scale in both distance modes; so "own only" still has the peer MAD in its scale (it has no peer centre). The alternative (a scale of own MAD and column minimum only in "own only") was not run.
2. Count columns: events, crashes, log entries, driver and app errors, changes, and the binned performance-event columns. Adapter, DHCP and graphics counts (configuration counts), battery cycles, uptime and the top-process columns are not counted as counts.
3. "Scorable PC-days of the training weeks" for the column minimum = the PC-days of the 70 training alert days with a family score in the weekly rule (7 or more days with readings in the 43 days before), whole fleet; the MAD is taken wherever the PC has 7 values in the 28 days, whether or not its current value exists.
4. A column with no non-zero MAD in training uses 1.0 (2 columns).
5. Cross-validation: held-out folds calibrated from the other eight weeks (not W28-W31 as in the final runs), so that the count does not use a calibration fitted on the weeks it scores. The out-of-fold models of the other folds were fitted with the held-out fold inside their training data; this affects only the calibration curve.
6. The PROFILE and HISTORY inputs of the five validation Saturdays (whole fleet) do not depend on the detector; the file of step 18 was copied into `results/mixed_v2/saturday/` instead of being rebuilt.
7. "Share of PC-days at the cap" is reported two ways: the strongest column at the cap, and the family score at the cap (for top 1 they are the same).
8. Triggers: the tie-break above (a consequence of the cap, not in the brief).

## 4. What was built

| piece | where |
|---|---|
| detector plug-in (numba; `fit` learns the column minimum, `score` for a batch, `score_series` for the whole fleet) | `src/ew/algos/detector/robust_zscore_capped.py`; entry `detector.robust_zscore_capped` in `configs/algorithms.yaml` |
| count columns | `configs/mixed_v2_columns.yaml` |
| whole-fleet pass | `src/ew/mixed/scores_v2.py` (`EW_MIXED_CONTEST=mixed_v2 python -m ew.mixed scores_v2`) |
| grid, registry rows, family scores of the chosen setting, share at the cap, trigger scores | `src/ew/mixed/grid_v2.py` (`grid_v2`, `chosen_v2 5 1 own_and_peer`, `trigger_v2 5 1 own_and_peer`) |
| contest name switch | `src/ew/mixed/settings.py` (`EW_MIXED_CONTEST`, default `mixed_v1`); `report.py`, `run.py`, `features.py`, `render.py` follow it (mixed_v1 behaviour unchanged) |
| tables beside step 18, ALGORITHMS record | `src/ew/mixed/report_v2.py`, `algorithms_record_v2.py` |
| contest registration | `configs/contests/mixed_v2.yaml`, `configs/project.yaml`, `configs/studies.yaml`, `src/ew/predictor/contests.py`, `src/ew/orchestrate/plan.py`, `steps.py`, `src/ew/rounds/plan.py` (originals in `_archive/registration_2026-10-30_before_mixed_v2/`) |
| runs | `python -m ew.run --experiment mixed_v2_F1` (F2, F3) with `EW_MIXED_CONTEST=mixed_v2` |

## 5. Time and disk

Pass 14 min (842 s of table work), grid 4 min (8 settings x 28 s), three fusion runs 1.5 min, the two report steps 3 min; about 25 min of computing in all. Free disk 37.9 GB at the start, never under 27 GB.

## 6. Caveats

- One seed (0) for every model; the spread between seeds was not measured. The eight grid settings differ by at most 65 tickets of 3,570 and the best beats the second by 6; with a different seed the choice could change. The XGBoost setting was chosen in round 2 on these validation weeks (not independent); the test weeks, which would be, were not touched.
- Validation was scored once with the chosen setting; the other seven settings were not scored on validation, so nothing says whether another setting would be better there.
- The detector is still saturated in 5 families (section 1). The column minimum (25th percentile of the non-zero own MADs) is the only knob that moves this; its percentile was not part of the grid (a higher one, or `top_k` over more columns with a lower cap, are the obvious next settings; not run).
- Battery's high ROC-AUC (0.903) comes mostly from "has a battery reading" (35.7% of rows have a score and all 24 battery cases are among them).
- Hours are dominated by a few long tickets; intervals of every hours cell are wide; read the ticket counts first.
- The triggers read a tie-broken score (section 2); for 6 families the threshold lies in a pseudo-random order of saturated PC-days. The result (chance level) would not change with another tie-break, because a family with a third of its PC-days at the cap cannot tell its few alerts apart.
- The "why" uses the same partial mapping as step 18 (6 of 12 families are related to no issue) and is compared with two random families.
- Peers are the 317,948 scorable registry PCs; a model with fewer than 7 PCs with a reading on a day gives no peer distance (473 models).
- Disclosure: no `.secrets` path was named, listed or opened by me; the project's own key function reads its salt when the validation world is built, as in earlier steps. No unit test, gate or audit was run.

## 7. Is mixed_v2 good enough for step 19?

- **As a mixed representative: yes, use mixed_v2 in step 19.** It matches mixed_v1 on every outcome measure inside the intervals (naming F3 1,139 against 1,141; fleet list at 1% 188 against 190; at 5% 309 against 312; "why" 30% against 34% and 32%), its scores are readable, and the detector setting was chosen without the validation weeks. Its family scores and why families are in `results/mixed_v2/for_step19/`; those of mixed_v1 (1.6 GB `family_scores.npy`) were deleted because these replace them (its saved validation scores, calibration and alert files in `results/mixed_v1/for_step19/` remain).
- **As an architecture: no better than before, and behind direct.** F3 is 19 tickets behind direct A4 in naming (interval -41 to +4) and 22 behind weekly A4 at 1% on the whole fleet (-47 to +1); the intervals reach zero, so "not worse" cannot be ruled out, but there is no sign of "better". Only Disk, Driver and Battery family scores beat chance for their issue; the rest sit at 0.45-0.55. The triggers add nothing (chance level) and cost the list 12-14 tickets when they take 20% of the budget.
- The scaling was a real defect (scores of 10^9) but not the cause of the weak detectors: after the fix the same families are weak. What would be worth trying before step 19 is not a scaling change but a different reading: fewer, better-chosen columns per family, or a column minimum from a higher percentile, since the families with many columns saturate. That is a decision for the next step, not done here.

## 8. Tables (validation W32-W36)

Every table of this step alone is `reports/mixed_v2/tables.md` (the layout of `reports/mixed_v1/tables.md`); the tables below put step 18 and mixed_v2 side by side (`reports/mixed_v2/compare_with_step18.md`, with the CSVs `compare_*.csv` and the others in `reports/mixed_v2/`).

Disk log: deleted the two intermediate top-3 arrays of the pass (4.8 GB, rerun with `python -m ew.mixed scores_v2` = 14 min), the duckdb temp folder (empty), and mixed_v1's `family_scores.npy` (1.6 GB): about 6.4 GB; free disk went from 27.0 GiB to 32.9 GiB.

### The 8 detector settings on the training weeks (5-fold-by-week cross-validation of F3, W22-W31; validation not used)

| rank | cap | top_k | distance | top-3 tickets (held-out folds) | top-1 tickets | mean out-of-fold ROC-AUC | scorable training tickets |
|---|---|---|---|---|---|---|---|
| 1 | 5 | 1 | larger of own and peer | 2,935 | 1,851 | 0.8310 | 3,570 |
| 2 | 5 | 3 | larger of own and peer | 2,929 | 1,839 | 0.8311 | 3,570 |
| 3 | 10 | 3 | own only | 2,927 | 1,812 | 0.8327 | 3,570 |
| 4 | 10 | 1 | own only | 2,920 | 1,845 | 0.8350 | 3,570 |
| 5 | 10 | 3 | larger of own and peer | 2,914 | 1,878 | 0.8345 | 3,570 |
| 6 | 10 | 1 | larger of own and peer | 2,910 | 1,889 | 0.8331 | 3,570 |
| 7 | 5 | 3 | own only | 2,910 | 1,801 | 0.8306 | 3,570 |
| 8 | 5 | 1 | own only | 2,870 | 1,812 | 0.8343 | 3,570 |

### Share of PC-days at the cap per family (scorable PC-days with a family score; cap 5, top 1)

| family | step 18: score 100,000 or more (validation) | mixed_v2: strongest column at the cap (validation) | mixed_v2: family score at the cap (validation) | mixed_v2: strongest column at the cap (training) | mixed_v2: family score at the cap (training) |
|---|---|---|---|---|---|
| CPU and kernel | 35.0% | 8.2% | 8.2% | 7.4% | 7.4% |
| Memory | 18.1% | 6.2% | 6.2% | 6.7% | 6.7% |
| Disk space | 23.6% | 10.6% | 10.6% | 9.5% | 9.5% |
| Disk health | 14.1% | 12.2% | 12.2% | 11.8% | 11.8% |
| Restarts and uptime | 28.9% | 20.7% | 20.7% | 24.3% | 24.3% |
| App crashes and app performance | 79.7% | 55.1% | 55.1% | 38.6% | 38.6% |
| Orion events and Windows system log | 86.3% | 46.7% | 46.7% | 49.0% | 49.0% |
| Battery | 16.4% | 5.9% | 5.9% | 6.6% | 6.6% |
| Network (adapters, DHCP, Wi-Fi) | 76.0% | 24.9% | 24.9% | 27.0% | 27.0% |
| Driver errors and driver changes | 33.2% | 2.5% | 2.5% | 3.1% | 3.1% |
| Graphics card | 26.3% | 21.3% | 21.3% | 19.8% | 19.8% |
| Top processes | 8.5% | 10.1% | 10.1% | 9.4% | 9.4% |

### Detector checks, validation rows (frame sample, 65,943 rows): ROC-AUC of each family score for its related issue(s) and for any issue, step 18 beside mixed_v2 (95% interval from 1,000 resamples of PCs)

| family | against | step 18 ROC-AUC | mixed_v2 ROC-AUC | change | rows with a score (v2) |
|---|---|---|---|---|---|
| CPU and kernel | any issue | 0.484 (0.470-0.499) | 0.509 (0.493-0.525) | +0.025 | 95.3% |
| CPU and kernel | Slow | 0.479 (0.459-0.498) | 0.513 (0.492-0.535) | +0.035 | 95.3% |
| CPU and kernel | Freezing | 0.549 (0.504-0.595) | 0.546 (0.502-0.589) | -0.003 | 95.3% |
| Memory | any issue | 0.506 (0.491-0.522) | 0.501 (0.486-0.516) | -0.005 | 95.3% |
| Memory | Slow | 0.513 (0.491-0.535) | 0.506 (0.483-0.529) | -0.007 | 95.3% |
| Memory | Freezing | 0.516 (0.470-0.560) | 0.524 (0.480-0.568) | +0.008 | 95.3% |
| Disk space | any issue | 0.545 (0.530-0.560) | 0.524 (0.508-0.539) | -0.021 | 95.3% |
| Disk space | Disk | 0.649 (0.606-0.691) | 0.658 (0.620-0.697) | +0.009 | 95.3% |
| Disk health | any issue | 0.467 (0.457-0.476) | 0.467 (0.457-0.477) | +0.000 | 95.3% |
| Restarts and uptime | any issue | 0.528 (0.510-0.545) | 0.494 (0.478-0.512) | -0.034 | 95.3% |
| Restarts and uptime | Crash | 0.597 (0.538-0.656) | 0.538 (0.479-0.598) | -0.059 | 95.3% |
| Restarts and uptime | Boot | 0.498 (0.433-0.561) | 0.455 (0.397-0.512) | -0.042 | 95.3% |
| App crashes and app performance | any issue | 0.531 (0.514-0.547) | 0.539 (0.524-0.552) | +0.007 | 100.0% |
| Orion events and Windows system log | any issue | 0.517 (0.502-0.533) | 0.540 (0.526-0.553) | +0.023 | 95.4% |
| Orion events and Windows system log | Crash | 0.521 (0.469-0.572) | 0.536 (0.489-0.580) | +0.016 | 95.4% |
| Orion events and Windows system log | Boot | 0.496 (0.435-0.558) | 0.523 (0.462-0.577) | +0.027 | 95.4% |
| Battery | any issue | 0.610 (0.594-0.625) | 0.605 (0.590-0.620) | -0.005 | 35.7% |
| Battery | Battery | 0.879 (0.845-0.910) | 0.903 (0.860-0.940) | +0.024 | 35.7% |
| Network (adapters, DHCP, Wi-Fi) | any issue | 0.551 (0.537-0.567) | 0.507 (0.493-0.521) | -0.044 | 95.3% |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.591 (0.524-0.656) | 0.522 (0.464-0.581) | -0.070 | 95.3% |
| Driver errors and driver changes | any issue | 0.584 (0.569-0.599) | 0.581 (0.566-0.596) | -0.003 | 100.0% |
| Driver errors and driver changes | Driver | 0.589 (0.554-0.626) | 0.590 (0.555-0.630) | +0.001 | 100.0% |
| Graphics card | any issue | 0.508 (0.492-0.525) | 0.529 (0.513-0.546) | +0.020 | 95.3% |
| Top processes | any issue | 0.497 (0.481-0.514) | 0.506 (0.491-0.522) | +0.008 | 95.3% |

### ROC-AUC of every family score against every issue, step 18 / mixed_v2 (point values; a PC with no reading of the family ranks lowest)

| family | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|
| CPU and kernel | 0.479 / 0.513 | 0.549 / 0.546 | 0.446 / 0.537 | 0.481 / 0.544 | 0.441 / 0.498 | 0.502 / 0.458 | 0.503 / 0.587 | 0.462 / 0.543 |
| Memory | 0.513 / 0.506 | 0.516 / 0.524 | 0.499 / 0.475 | 0.497 / 0.497 | 0.511 / 0.473 | 0.481 / 0.497 | 0.477 / 0.457 | 0.519 / 0.544 |
| Disk space | 0.542 / 0.503 | 0.533 / 0.541 | 0.511 / 0.421 | 0.487 / 0.502 | 0.649 / 0.658 | 0.514 / 0.519 | 0.468 / 0.471 | 0.548 / 0.563 |
| Disk health | 0.455 / 0.455 | 0.468 / 0.469 | 0.450 / 0.454 | 0.500 / 0.499 | 0.535 / 0.535 | 0.444 / 0.445 | 0.432 / 0.432 | 0.502 / 0.495 |
| Restarts and uptime | 0.521 / 0.486 | 0.555 / 0.546 | 0.597 / 0.538 | 0.498 / 0.455 | 0.584 / 0.508 | 0.502 / 0.485 | 0.516 / 0.492 | 0.440 / 0.454 |
| App crashes and app performance | 0.515 / 0.544 | 0.502 / 0.511 | 0.570 / 0.546 | 0.509 / 0.510 | 0.717 / 0.598 | 0.479 / 0.543 | 0.519 / 0.499 | 0.446 / 0.511 |
| Orion events and Windows system log | 0.500 / 0.539 | 0.562 / 0.576 | 0.521 / 0.536 | 0.496 / 0.523 | 0.560 / 0.593 | 0.507 / 0.475 | 0.474 / 0.558 | 0.520 / 0.615 |
| Battery | 0.642 / 0.635 | 0.473 / 0.478 | 0.651 / 0.642 | 0.684 / 0.683 | 0.454 / 0.451 | 0.587 / 0.580 | 0.789 / 0.792 | 0.879 / 0.903 |
| Network (adapters, DHCP, Wi-Fi) | 0.570 / 0.517 | 0.497 / 0.503 | 0.580 / 0.524 | 0.554 / 0.497 | 0.498 / 0.515 | 0.540 / 0.459 | 0.591 / 0.522 | 0.627 / 0.560 |
| Driver errors and driver changes | 0.593 / 0.585 | 0.530 / 0.538 | 0.560 / 0.560 | 0.638 / 0.624 | 0.509 / 0.519 | 0.589 / 0.590 | 0.701 / 0.681 | 0.696 / 0.673 |
| Graphics card | 0.508 / 0.548 | 0.504 / 0.511 | 0.466 / 0.468 | 0.484 / 0.507 | 0.603 / 0.578 | 0.486 / 0.503 | 0.451 / 0.518 | 0.453 / 0.496 |
| Top processes | 0.479 / 0.492 | 0.478 / 0.476 | 0.516 / 0.509 | 0.483 / 0.508 | 0.590 / 0.565 | 0.461 / 0.486 | 0.517 / 0.524 | 0.573 / 0.594 |

range over families (any issue), step 18 / mixed_v2: 0.467-0.610 / 0.467-0.605

### Naming, totals (all tickets); validation W32-W36

| method | scorable tickets | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|
| F1 (step 18) | 1,359 | 1,100 (1,031-1,178) | 685 (631-744) | 72,606 (62,057-85,741) | 33,931 (27,443-41,723) |
| F1 (v2) | 1,359 | 1,084 (1,016-1,159) | 657 (603-712) | 69,006 (57,765-81,406) | 36,718 (29,977-45,128) |
| F2 (step 18) | 1,359 | 1,127 (1,055-1,206) | 750 (693-808) | 85,697 (73,009-99,476) | 42,035 (34,542-50,393) |
| F2 (v2) | 1,359 | 1,122 (1,051-1,201) | 780 (723-844) | 84,548 (72,434-98,594) | 47,770 (38,858-57,954) |
| A3r direct | 1,359 | 1,170 (1,094-1,249) | 777 (716-837) | 89,500 (76,597-103,390) | 49,295 (39,688-59,728) |
| F3 (step 18) | 1,359 | 1,141 (1,068-1,219) | 765 (708-828) | 86,439 (73,629-100,125) | 43,949 (36,124-53,476) |
| F3 (v2) | 1,359 | 1,139 (1,067-1,217) | 766 (705-830) | 85,477 (72,922-99,694) | 49,717 (40,269-60,291) |
| A4 direct | 1,359 | 1,158 (1,084-1,235) | 786 (725-850) | 88,965 (75,886-102,483) | 49,653 (39,867-60,811) |
| rule b | 1,359 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c | 1,359 | 546 (501-598) | 200 (172-231) | 49,243 (39,459-58,746) | 21,570 (14,758-29,004) |

### Naming per issue, top-3 tickets (all tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,100 | 1,084 | 1,127 | 1,122 | 1,170 | 1,141 | 1,139 | 1,158 |
| Slow | 637 | 633 | 632 | 628 | 629 | 631 | 631 | 632 | 632 |
| Freezing | 101 | 63 | 48 | 85 | 78 | 73 | 79 | 79 | 75 |
| Crash | 75 | 28 | 30 | 47 | 40 | 55 | 47 | 40 | 50 |
| Boot | 77 | 23 | 25 | 35 | 49 | 41 | 44 | 44 | 37 |
| Disk | 166 | 121 | 123 | 128 | 126 | 138 | 127 | 132 | 139 |
| Driver | 225 | 224 | 221 | 192 | 194 | 210 | 198 | 204 | 202 |
| Wi-Fi | 57 | 7 | 5 | 9 | 5 | 8 | 12 | 7 | 11 |
| Battery | 21 | 1 | 0 | 3 | 1 | 14 | 3 | 1 | 12 |

### Naming per issue, top-1 tickets (all tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 685 | 657 | 750 | 780 | 777 | 765 | 766 | 786 |
| Slow | 637 | 553 | 559 | 522 | 538 | 506 | 539 | 530 | 520 |
| Freezing | 101 | 4 | 1 | 27 | 40 | 45 | 33 | 38 | 38 |
| Crash | 75 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 3 |
| Boot | 77 | 1 | 0 | 1 | 1 | 4 | 2 | 2 | 1 |
| Disk | 166 | 81 | 65 | 106 | 106 | 126 | 106 | 109 | 126 |
| Driver | 225 | 46 | 32 | 92 | 95 | 92 | 84 | 85 | 98 |
| Wi-Fi | 57 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 0 |
| Battery | 21 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

### Naming per issue, top-3 hours (all tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 72,606 | 69,006 | 85,697 | 84,548 | 89,500 | 86,439 | 85,477 | 88,965 |
| Slow | 35,618 | 35,416 | 35,414 | 34,906 | 35,336 | 35,246 | 35,339 | 35,415 | 35,398 |
| Freezing | 28,971 | 19,626 | 14,946 | 28,487 | 26,956 | 25,414 | 28,427 | 27,127 | 26,261 |
| Crash | 16,066 | 3,810 | 5,020 | 8,635 | 8,861 | 12,533 | 7,413 | 7,621 | 11,458 |
| Boot | 6,426 | 1,102 | 481 | 2,582 | 2,838 | 4,604 | 2,953 | 2,064 | 4,376 |
| Disk | 9,854 | 6,755 | 7,236 | 6,540 | 6,631 | 6,652 | 6,755 | 7,429 | 6,530 |
| Driver | 5,580 | 5,580 | 5,542 | 3,803 | 3,791 | 4,354 | 3,922 | 4,365 | 3,894 |
| Wi-Fi | 4,859 | 317 | 369 | 742 | 136 | 477 | 1,628 | 1,455 | 828 |
| Battery | 807 | 0 | 0 | 2 | 0 | 221 | 3 | 0 | 220 |

### Naming per issue, top-1 hours (all tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 33,931 | 36,718 | 42,035 | 47,770 | 49,295 | 43,949 | 49,717 | 49,653 |
| Slow | 35,618 | 29,074 | 30,717 | 28,095 | 30,647 | 25,817 | 29,122 | 29,674 | 27,938 |
| Freezing | 28,971 | 269 | 272 | 6,620 | 10,813 | 14,429 | 7,882 | 12,032 | 12,446 |
| Crash | 16,066 | 0 | 0 | 637 | 0 | 1,276 | 0 | 1,047 | 2,323 |
| Boot | 6,426 | 2 | 0 | 0 | 0 | 124 | 313 | 31 | 53 |
| Disk | 9,854 | 3,942 | 3,540 | 4,735 | 4,632 | 5,799 | 4,346 | 4,999 | 4,999 |
| Driver | 5,580 | 643 | 2,189 | 1,897 | 1,678 | 1,849 | 2,235 | 1,883 | 1,894 |
| Wi-Fi | 4,859 | 0 | 0 | 51 | 0 | 0 | 51 | 51 | 0 |
| Battery | 807 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

### Naming, totals (without the 15 bulk-closed Freezing tickets); validation W32-W36

| method | scorable tickets | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|
| F1 (step 18) | 1,344 | 1,090 (1,020-1,167) | 685 (631-744) | 60,751 (51,290-70,551) | 33,931 (27,443-41,723) |
| F1 (v2) | 1,344 | 1,076 (1,006-1,151) | 657 (603-712) | 59,643 (50,406-69,932) | 36,718 (29,977-45,128) |
| F2 (step 18) | 1,344 | 1,112 (1,041-1,190) | 747 (691-806) | 67,826 (57,980-78,678) | 38,616 (31,997-46,365) |
| F2 (v2) | 1,344 | 1,108 (1,038-1,184) | 774 (716-839) | 67,879 (58,355-78,933) | 40,758 (33,865-49,046) |
| A3r direct | 1,344 | 1,156 (1,081-1,235) | 768 (708-828) | 72,831 (62,296-83,436) | 38,671 (31,930-46,671) |
| F3 (step 18) | 1,344 | 1,126 (1,054-1,203) | 761 (704-825) | 68,569 (59,061-79,636) | 39,370 (32,311-47,689) |
| F3 (v2) | 1,344 | 1,125 (1,055-1,204) | 760 (699-824) | 68,824 (58,773-80,103) | 42,705 (35,185-51,801) |
| A4 direct | 1,344 | 1,144 (1,070-1,220) | 778 (717-841) | 72,312 (61,443-83,390) | 40,242 (32,826-49,041) |
| rule b | 1,344 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c | 1,344 | 536 (489-588) | 194 (166-225) | 37,424 (30,200-45,047) | 14,351 (9,597-19,178) |

### Naming per issue, top-3 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 1,090 | 1,076 | 1,112 | 1,108 | 1,156 | 1,126 | 1,125 | 1,144 |
| Slow | 637 | 633 | 632 | 628 | 629 | 631 | 631 | 632 | 632 |
| Freezing | 86 | 53 | 40 | 70 | 64 | 59 | 64 | 65 | 61 |
| Crash | 75 | 28 | 30 | 47 | 40 | 55 | 47 | 40 | 50 |
| Boot | 77 | 23 | 25 | 35 | 49 | 41 | 44 | 44 | 37 |
| Disk | 166 | 121 | 123 | 128 | 126 | 138 | 127 | 132 | 139 |
| Driver | 225 | 224 | 221 | 192 | 194 | 210 | 198 | 204 | 202 |
| Wi-Fi | 57 | 7 | 5 | 9 | 5 | 8 | 12 | 7 | 11 |
| Battery | 21 | 1 | 0 | 3 | 1 | 14 | 3 | 1 | 12 |

### Naming per issue, top-1 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 685 | 657 | 747 | 774 | 768 | 761 | 760 | 778 |
| Slow | 637 | 553 | 559 | 522 | 538 | 506 | 539 | 530 | 520 |
| Freezing | 86 | 4 | 1 | 24 | 34 | 36 | 29 | 32 | 30 |
| Crash | 75 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 3 |
| Boot | 77 | 1 | 0 | 1 | 1 | 4 | 2 | 2 | 1 |
| Disk | 166 | 81 | 65 | 106 | 106 | 126 | 106 | 109 | 126 |
| Driver | 225 | 46 | 32 | 92 | 95 | 92 | 84 | 85 | 98 |
| Wi-Fi | 57 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 0 |
| Battery | 21 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

### Naming per issue, top-3 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 60,751 | 59,643 | 67,826 | 67,879 | 72,831 | 68,569 | 68,824 | 72,312 |
| Slow | 35,618 | 35,416 | 35,414 | 34,906 | 35,336 | 35,246 | 35,339 | 35,415 | 35,398 |
| Freezing | 11,101 | 7,770 | 5,583 | 10,616 | 10,287 | 8,745 | 10,556 | 10,474 | 9,608 |
| Crash | 16,066 | 3,810 | 5,020 | 8,635 | 8,861 | 12,533 | 7,413 | 7,621 | 11,458 |
| Boot | 6,426 | 1,102 | 481 | 2,582 | 2,838 | 4,604 | 2,953 | 2,064 | 4,376 |
| Disk | 9,854 | 6,755 | 7,236 | 6,540 | 6,631 | 6,652 | 6,755 | 7,429 | 6,530 |
| Driver | 5,580 | 5,580 | 5,542 | 3,803 | 3,791 | 4,354 | 3,922 | 4,365 | 3,894 |
| Wi-Fi | 4,859 | 317 | 369 | 742 | 136 | 477 | 1,628 | 1,455 | 828 |
| Battery | 807 | 0 | 0 | 2 | 0 | 221 | 3 | 0 | 220 |

### Naming per issue, top-1 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 (step 18) | F1 (v2) | F2 (step 18) | F2 (v2) | A3r direct | F3 (step 18) | F3 (v2) | A4 direct |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 33,931 | 36,718 | 38,616 | 40,758 | 38,671 | 39,370 | 42,705 | 40,242 |
| Slow | 35,618 | 29,074 | 30,717 | 28,095 | 30,647 | 25,817 | 29,122 | 29,674 | 27,938 |
| Freezing | 11,101 | 269 | 272 | 3,202 | 3,801 | 3,804 | 3,303 | 5,020 | 3,035 |
| Crash | 16,066 | 0 | 0 | 637 | 0 | 1,276 | 0 | 1,047 | 2,323 |
| Boot | 6,426 | 2 | 0 | 0 | 0 | 124 | 313 | 31 | 53 |
| Disk | 9,854 | 3,942 | 3,540 | 4,735 | 4,632 | 5,799 | 4,346 | 4,999 | 4,999 |
| Driver | 5,580 | 643 | 2,189 | 1,897 | 1,678 | 1,849 | 2,235 | 1,883 | 1,894 |
| Wi-Fi | 4,859 | 0 | 0 | 51 | 0 | 0 | 51 | 51 | 0 |
| Battery | 807 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

### Paired difference F2 minus A3r, step 18 beside mixed_v2 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | step 18 top-3 tickets | step 18 top-3 hours | step 18 top-1 tickets | step 18 top-1 hours | mixed_v2 top-3 tickets | mixed_v2 top-3 hours | mixed_v2 top-1 tickets | mixed_v2 top-1 hours |
|---|---|---|---|---|---|---|---|---|
| TOTAL | -43 (-68 to -17) | -3,803 (-9,862 to +2,928) | -27 (-60 to +8) | -7,260 (-15,405 to +1,034) | -48 (-72 to -23) | -4,952 (-10,214 to +495) | +3 (-32 to +39) | -1,525 (-7,843 to +4,711) |
| Slow | -3 (-9 to +2) | -340 (-1,367 to +425) | +16 (-6 to +41) | +2,277 (-2,207 to +6,845) | -2 (-7 to +3) | +89 (-229 to +507) | +32 (+8 to +60) | +4,830 (+1,811 to +8,579) |
| Freezing | +12 (+6 to +20) | +3,073 (+655 to +6,466) | -18 (-29 to -8) | -7,808 (-14,311 to -1,751) | +5 (-0 to +11) | +1,542 (+228 to +3,566) | -5 (-14 to +5) | -3,616 (-8,624 to +953) |
| Crash | -8 (-19 to +3) | -3,898 (-8,135 to +294) | -1 (-5 to +2) | -639 (-3,108 to +1,274) | -15 (-26 to -3) | -3,672 (-7,328 to +243) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | -6 (-18 to +7) | -2,022 (-5,228 to -43) | -3 (-8 to +1) | -124 (-339 to +0) | +8 (-3 to +19) | -1,766 (-5,236 to +509) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -10 (-18 to -2) | -112 (-917 to +594) | -20 (-30 to -10) | -1,064 (-1,998 to -141) | -12 (-21 to -4) | -21 (-360 to +373) | -20 (-30 to -11) | -1,167 (-2,238 to -201) |
| Driver | -18 (-29 to -7) | -551 (-1,665 to +45) | +0 (-20 to +20) | +49 (-1,140 to +1,183) | -16 (-29 to -3) | -563 (-1,677 to +33) | +3 (-15 to +22) | -171 (-1,284 to +910) |
| Wi-Fi | +1 (-4 to +7) | +265 (-33 to +835) | +1 (+0 to +3) | +51 (+0 to +154) | -3 (-9 to +2) | -341 (-984 to +128) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -11 (-18 to -5) | -219 (-650 to -2) | -2 (-5 to +0) | -2 (-5 to +0) | -13 (-20 to -7) | -221 (-652 to -3) | -2 (-5 to +0) | -2 (-5 to +0) |

### Paired difference F3 minus A4, step 18 beside mixed_v2 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | step 18 top-3 tickets | step 18 top-3 hours | step 18 top-1 tickets | step 18 top-1 hours | mixed_v2 top-3 tickets | mixed_v2 top-3 hours | mixed_v2 top-1 tickets | mixed_v2 top-1 hours |
|---|---|---|---|---|---|---|---|---|
| TOTAL | -17 (-41 to +7) | -2,526 (-8,269 to +3,708) | -21 (-52 to +12) | -5,705 (-12,948 to +1,647) | -19 (-41 to +4) | -3,488 (-8,112 to +1,508) | -20 (-50 to +12) | +64 (-5,913 to +5,462) |
| Slow | -1 (-5 to +2) | -59 (-230 to +52) | +19 (-4 to +41) | +1,183 (-2,197 to +4,659) | +0 (-3 to +3) | +17 (-1 to +52) | +10 (-13 to +33) | +1,735 (-1,429 to +5,102) |
| Freezing | +4 (-2 to +11) | +2,165 (+321 to +5,135) | -5 (-14 to +4) | -4,564 (-9,923 to +147) | +4 (-1 to +10) | +866 (+135 to +1,793) | +0 (-8 to +8) | -414 (-4,575 to +2,927) |
| Crash | -3 (-13 to +8) | -4,045 (-8,459 to -75) | -3 (-7 to +0) | -2,323 (-5,312 to +0) | -10 (-20 to +0) | -3,837 (-6,810 to -835) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +7 (-3 to +18) | -1,423 (-4,548 to +760) | +1 (-2 to +5) | +260 (-128 to +907) | +7 (-5 to +19) | -2,312 (-5,571 to -64) | +1 (-2 to +5) | -22 (-159 to +93) |
| Disk | -12 (-21 to -4) | +225 (-466 to +1,079) | -20 (-30 to -9) | -653 (-1,841 to +478) | -7 (-15 to +1) | +899 (+46 to +2,000) | -17 (-27 to -7) | +0 (-1,274 to +1,469) |
| Driver | -4 (-14 to +7) | +28 (-13 to +89) | -14 (-30 to +2) | +341 (-730 to +1,415) | +2 (-8 to +13) | +471 (-11 to +1,416) | -13 (-30 to +5) | -10 (-1,062 to +1,090) |
| Wi-Fi | +1 (-7 to +9) | +800 (-762 to +3,113) | +1 (+0 to +3) | +51 (+0 to +154) | -4 (-11 to +2) | +627 (-883 to +2,977) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -9 (-15 to -4) | -217 (-646 to -1) | +0 (+0 to +0) | +0 (+0 to +0) | -11 (-18 to -5) | -220 (-650 to -2) | +0 (+0 to +0) | +0 (+0 to +0) |

### Paired difference F2 minus A3r, step 18 beside mixed_v2 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | step 18 top-3 tickets | step 18 top-3 hours | step 18 top-1 tickets | step 18 top-1 hours | mixed_v2 top-3 tickets | mixed_v2 top-3 hours | mixed_v2 top-1 tickets | mixed_v2 top-1 hours |
|---|---|---|---|---|---|---|---|---|
| TOTAL | -44 (-69 to -18) | -5,005 (-10,539 to +531) | -21 (-52 to +14) | -54 (-6,236 to +5,572) | -48 (-72 to -23) | -4,952 (-10,214 to +495) | +6 (-28 to +41) | +2,088 (-2,479 to +7,130) |
| Slow | -3 (-9 to +2) | -340 (-1,367 to +425) | +16 (-6 to +41) | +2,277 (-2,207 to +6,845) | -2 (-7 to +3) | +89 (-229 to +507) | +32 (+8 to +60) | +4,830 (+1,811 to +8,579) |
| Freezing | +11 (+5 to +19) | +1,872 (+431 to +4,021) | -12 (-22 to -3) | -602 (-3,439 to +2,368) | +5 (-0 to +11) | +1,542 (+228 to +3,566) | -2 (-10 to +7) | -3 (-2,560 to +2,442) |
| Crash | -8 (-19 to +3) | -3,898 (-8,135 to +294) | -1 (-5 to +2) | -639 (-3,108 to +1,274) | -15 (-26 to -3) | -3,672 (-7,328 to +243) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | -6 (-18 to +7) | -2,022 (-5,228 to -43) | -3 (-8 to +1) | -124 (-339 to +0) | +8 (-3 to +19) | -1,766 (-5,236 to +509) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -10 (-18 to -2) | -112 (-917 to +594) | -20 (-30 to -10) | -1,064 (-1,998 to -141) | -12 (-21 to -4) | -21 (-360 to +373) | -20 (-30 to -11) | -1,167 (-2,238 to -201) |
| Driver | -18 (-29 to -7) | -551 (-1,665 to +45) | +0 (-20 to +20) | +49 (-1,140 to +1,183) | -16 (-29 to -3) | -563 (-1,677 to +33) | +3 (-15 to +22) | -171 (-1,284 to +910) |
| Wi-Fi | +1 (-4 to +7) | +265 (-33 to +835) | +1 (+0 to +3) | +51 (+0 to +154) | -3 (-9 to +2) | -341 (-984 to +128) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -11 (-18 to -5) | -219 (-650 to -2) | -2 (-5 to +0) | -2 (-5 to +0) | -13 (-20 to -7) | -221 (-652 to -3) | -2 (-5 to +0) | -2 (-5 to +0) |

### Paired difference F3 minus A4, step 18 beside mixed_v2 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | step 18 top-3 tickets | step 18 top-3 hours | step 18 top-1 tickets | step 18 top-1 hours | mixed_v2 top-3 tickets | mixed_v2 top-3 hours | mixed_v2 top-1 tickets | mixed_v2 top-1 hours |
|---|---|---|---|---|---|---|---|---|
| TOTAL | -18 (-42 to +5) | -3,743 (-9,099 to +2,018) | -17 (-48 to +15) | -873 (-5,829 to +4,493) | -19 (-41 to +4) | -3,488 (-8,112 to +1,508) | -18 (-49 to +14) | +2,463 (-1,997 to +6,932) |
| Slow | -1 (-5 to +2) | -59 (-230 to +52) | +19 (-4 to +41) | +1,183 (-2,197 to +4,659) | +0 (-3 to +3) | +17 (-1 to +52) | +10 (-13 to +33) | +1,735 (-1,429 to +5,102) |
| Freezing | +3 (-3 to +9) | +948 (+176 to +1,909) | -1 (-9 to +7) | +268 (-2,399 to +2,623) | +4 (-1 to +10) | +866 (+135 to +1,793) | +2 (-5 to +9) | +1,985 (+355 to +4,063) |
| Crash | -3 (-13 to +8) | -4,045 (-8,459 to -75) | -3 (-7 to +0) | -2,323 (-5,312 to +0) | -10 (-20 to +0) | -3,837 (-6,810 to -835) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +7 (-3 to +18) | -1,423 (-4,548 to +760) | +1 (-2 to +5) | +260 (-128 to +907) | +7 (-5 to +19) | -2,312 (-5,571 to -64) | +1 (-2 to +5) | -22 (-159 to +93) |
| Disk | -12 (-21 to -4) | +225 (-466 to +1,079) | -20 (-30 to -9) | -653 (-1,841 to +478) | -7 (-15 to +1) | +899 (+46 to +2,000) | -17 (-27 to -7) | +0 (-1,274 to +1,469) |
| Driver | -4 (-14 to +7) | +28 (-13 to +89) | -14 (-30 to +2) | +341 (-730 to +1,415) | +2 (-8 to +13) | +471 (-11 to +1,416) | -13 (-30 to +5) | -10 (-1,062 to +1,090) |
| Wi-Fi | +1 (-7 to +9) | +800 (-762 to +3,113) | +1 (+0 to +3) | +51 (+0 to +154) | -4 (-11 to +2) | +627 (-883 to +2,977) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -9 (-15 to -4) | -217 (-646 to -1) | +0 (+0 to +0) | +0 (+0 to +0) | -11 (-18 to -5) | -220 (-650 to -2) | +0 (+0 to +0) | +0 (+0 to +0) |

### Early warning, whole fleet, totals, 1% of the scorable PCs per week (fleet list) (1,127 tickets opened 9 Aug - 6 Sep)

| setup | alerts | tickets caught | share of tickets | change vs weekly A4 | hours caught | caught per 1,000 alerts | expected on random PCs |
|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,460 | 210 (177-244) | 18.6% |  | 4,296 | 14.5 | 4.2 |
| F1 list (step 18) | 14,460 | 48 (34-63) | 4.3% | -162 (-194 to -130) | 1,029 | 3.3 | 2.7 |
| F2 list (step 18) | 14,460 | 138 (112-167) | 12.2% | -72 (-103 to -42) | 2,985 | 9.5 | 2.8 |
| F3 list (step 18) | 14,460 | 190 (160-222) | 16.9% | -20 (-45 to +6) | 5,118 | 13.1 | 4.5 |
| triggers alone (20% of the budget) (step 18) | 2,777 | 0 (0-0) | 0.0% | -210 (-244 to -177) | 0 | 0.0 | 0.4 |
| F3 list (80%) + daily triggers (20%) (step 18) | 14,338 | 171 (142-201) | 15.2% | -39 (-64 to -15) | 4,410 | 11.9 | 3.7 |
| F2 list (80%) + daily triggers (20%) (step 18) | 14,331 | 118 (94-146) | 10.5% | -92 (-121 to -64) | 1,598 | 8.2 | 2.8 |
| triggers alone (whole budget) (step 18) | 12,736 | 2 (0-5) | 0.2% | -208 (-242 to -175) | 167 | 0.2 | 2.0 |
| F1 list (mixed_v2) | 14,460 | 38 (27-51) | 3.4% | -172 (-203 to -142) | 1,313 | 2.6 | 3.6 |
| F2 list (mixed_v2) | 14,460 | 148 (121-181) | 13.1% | -62 (-90 to -34) | 2,648 | 10.2 | 3.2 |
| F3 list (mixed_v2) | 14,460 | 188 (156-220) | 16.7% | -22 (-47 to +1) | 5,986 | 13.0 | 4.5 |
| triggers alone (20% of the budget) (mixed_v2) | 2,892 | 0 (0-0) | 0.0% | -210 (-244 to -177) | 0 | 0.0 | 0.4 |
| F3 list (80%) + daily triggers (20%) (mixed_v2) | 14,460 | 176 (145-207) | 15.6% | -34 (-60 to -12) | 5,051 | 12.2 | 3.7 |
| F2 list (80%) + daily triggers (20%) (mixed_v2) | 14,460 | 139 (113-171) | 12.3% | -71 (-98 to -43) | 2,582 | 9.6 | 3.0 |
| triggers alone (whole budget) (mixed_v2) | 14,460 | 2 (0-5) | 0.2% | -208 (-242 to -175) | 0 | 0.1 | 1.9 |

### Early warning, whole fleet, totals, 5% of the scorable PCs per week (fleet list) (1,127 tickets opened 9 Aug - 6 Sep)

| setup | alerts | tickets caught | share of tickets | change vs weekly A4 | hours caught | caught per 1,000 alerts | expected on random PCs |
|---|---|---|---|---|---|---|---|
| weekly direct A4 | 72,305 | 338 (297-380) | 30.0% |  | 11,568 | 4.7 | 22.0 |
| F1 list (step 18) | 72,305 | 103 (82-125) | 9.1% | -235 (-273 to -196) | 2,098 | 1.4 | 16.7 |
| F2 list (step 18) | 72,305 | 264 (231-305) | 23.4% | -74 (-107 to -42) | 6,775 | 3.7 | 20.4 |
| F3 list (step 18) | 72,305 | 312 (275-356) | 27.7% | -26 (-55 to +0) | 10,272 | 4.3 | 22.3 |
| triggers alone (20% of the budget) (step 18) | 12,736 | 2 (0-5) | 0.2% | -336 (-378 to -295) | 167 | 0.2 | 2.0 |
| F3 list (80%) + daily triggers (20%) (step 18) | 70,245 | 293 (257-333) | 26.0% | -45 (-74 to -17) | 10,425 | 4.2 | 20.7 |
| F2 list (80%) + daily triggers (20%) (step 18) | 70,261 | 248 (216-286) | 22.0% | -90 (-123 to -56) | 6,344 | 3.5 | 17.1 |
| triggers alone (whole budget) (step 18) | 66,623 | 12 (6-19) | 1.1% | -326 (-367 to -285) | 743 | 0.2 | 11.6 |
| F1 list (mixed_v2) | 72,305 | 98 (78-119) | 8.7% | -240 (-279 to -205) | 3,622 | 1.4 | 19.1 |
| F2 list (mixed_v2) | 72,305 | 280 (244-322) | 24.8% | -58 (-90 to -28) | 7,310 | 3.9 | 21.6 |
| F3 list (mixed_v2) | 72,305 | 309 (270-349) | 27.4% | -29 (-62 to +0) | 10,337 | 4.3 | 21.2 |
| triggers alone (20% of the budget) (mixed_v2) | 14,460 | 2 (0-5) | 0.2% | -336 (-376 to -295) | 0 | 0.1 | 1.9 |
| F3 list (80%) + daily triggers (20%) (mixed_v2) | 72,268 | 295 (255-334) | 26.2% | -43 (-73 to -15) | 9,611 | 4.1 | 17.2 |
| F2 list (80%) + daily triggers (20%) (mixed_v2) | 72,298 | 256 (220-295) | 22.7% | -82 (-115 to -50) | 6,450 | 3.5 | 18.4 |
| triggers alone (whole budget) (mixed_v2) | 67,245 | 8 (3-14) | 0.7% | -330 (-372 to -288) | 313 | 0.1 | 8.4 |

### Early warning, whole fleet, totals, split budget (1% in total, shared by issue) (1,127 tickets opened 9 Aug - 6 Sep)

| setup | alerts | tickets caught | share of tickets | change vs weekly A4 | hours caught | caught per 1,000 alerts | expected on random PCs |
|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,459 | 188 (153-224) | 16.7% |  | 2,417 | 13.0 |  |
| F1 list (step 18) | 14,459 | 39 (27-52) | 3.5% | -149 (-184 to -115) | 538 | 2.7 |  |
| F2 list (step 18) | 14,459 | 124 (100-152) | 11.0% | -64 (-89 to -37) | 1,038 | 8.6 |  |
| F3 list (step 18) | 14,459 | 175 (143-208) | 15.5% | -13 (-34 to +8) | 5,447 | 12.1 |  |
| F1 list (mixed_v2) | 14,459 | 27 (17-40) | 2.4% | -161 (-196 to -128) | 534 | 1.9 |  |
| F2 list (mixed_v2) | 14,459 | 136 (107-167) | 12.1% | -52 (-78 to -28) | 1,526 | 9.4 |  |
| F3 list (mixed_v2) | 14,459 | 178 (147-210) | 15.8% | -10 (-32 to +11) | 5,478 | 12.3 |  |

### Days of warning, totals, 1% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) |
| F1 list (step 18) | 48 | 3.0 | 2.79 | 7 (15%) | 13 (27%) | 28 (58%) |
| F2 list (step 18) | 138 | 3.0 | 3.05 | 16 (12%) | 31 (22%) | 91 (66%) |
| F3 list (step 18) | 190 | 3.0 | 3.22 | 14 (7%) | 57 (30%) | 119 (63%) |
| F3 list (80%) + daily triggers (20%) (step 18) | 171 | 3.0 | 3.20 | 14 (8%) | 52 (30%) | 105 (61%) |
| F2 list (80%) + daily triggers (20%) (step 18) | 118 | 3.0 | 3.14 | 13 (11%) | 26 (22%) | 79 (67%) |
| triggers alone (whole budget) (step 18) | 2 | 3.5 | 3.50 | 0 (0%) | 0 (0%) | 2 (100%) |
| F1 list (mixed_v2) | 38 | 3.0 | 2.76 | 5 (13%) | 13 (34%) | 20 (53%) |
| F2 list (mixed_v2) | 148 | 3.0 | 3.00 | 19 (13%) | 33 (22%) | 96 (65%) |
| F3 list (mixed_v2) | 188 | 3.0 | 3.26 | 14 (7%) | 57 (30%) | 117 (62%) |
| F3 list (80%) + daily triggers (20%) (mixed_v2) | 176 | 3.0 | 3.27 | 14 (8%) | 51 (29%) | 111 (63%) |
| F2 list (80%) + daily triggers (20%) (mixed_v2) | 139 | 3.0 | 2.89 | 19 (14%) | 33 (24%) | 87 (63%) |
| triggers alone (whole budget) (mixed_v2) | 2 | 5.5 | 5.50 | 0 (0%) | 0 (0%) | 2 (100%) |

### Days of warning, totals, 5% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) |
| F1 list (step 18) | 103 | 3.0 | 3.17 | 9 (9%) | 27 (26%) | 67 (65%) |
| F2 list (step 18) | 264 | 3.0 | 3.29 | 19 (7%) | 67 (25%) | 178 (67%) |
| F3 list (step 18) | 312 | 3.0 | 3.41 | 19 (6%) | 86 (28%) | 207 (66%) |
| triggers alone (20% of the budget) (step 18) | 2 | 3.5 | 3.50 | 0 (0%) | 0 (0%) | 2 (100%) |
| F3 list (80%) + daily triggers (20%) (step 18) | 293 | 3.0 | 3.39 | 19 (6%) | 78 (27%) | 196 (67%) |
| F2 list (80%) + daily triggers (20%) (step 18) | 248 | 3.0 | 3.27 | 19 (8%) | 61 (25%) | 168 (68%) |
| triggers alone (whole budget) (step 18) | 12 | 1.0 | 2.00 | 4 (33%) | 4 (33%) | 4 (33%) |
| F1 list (mixed_v2) | 98 | 3.0 | 3.19 | 9 (9%) | 28 (29%) | 61 (62%) |
| F2 list (mixed_v2) | 280 | 3.0 | 3.33 | 23 (8%) | 64 (23%) | 193 (69%) |
| F3 list (mixed_v2) | 309 | 3.0 | 3.37 | 19 (6%) | 87 (28%) | 203 (66%) |
| triggers alone (20% of the budget) (mixed_v2) | 2 | 5.5 | 5.50 | 0 (0%) | 0 (0%) | 2 (100%) |
| F3 list (80%) + daily triggers (20%) (mixed_v2) | 295 | 3.0 | 3.36 | 19 (6%) | 83 (28%) | 193 (65%) |
| F2 list (80%) + daily triggers (20%) (mixed_v2) | 256 | 3.0 | 3.28 | 22 (9%) | 60 (23%) | 174 (68%) |
| triggers alone (whole budget) (mixed_v2) | 8 | 3.0 | 2.88 | 2 (25%) | 0 (0%) | 6 (75%) |

### Days of warning, totals, split budget (1% in total, shared by issue)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 188 | 3.0 | 3.09 | 13 (7%) | 55 (29%) | 120 (64%) |
| F1 list (step 18) | 39 | 3.0 | 3.18 | 3 (8%) | 9 (23%) | 27 (69%) |
| F2 list (step 18) | 124 | 3.0 | 2.85 | 13 (10%) | 39 (31%) | 72 (58%) |
| F3 list (step 18) | 175 | 3.0 | 3.15 | 14 (8%) | 55 (31%) | 106 (61%) |
| F1 list (mixed_v2) | 27 | 2.0 | 2.74 | 3 (11%) | 11 (41%) | 13 (48%) |
| F2 list (mixed_v2) | 136 | 3.0 | 2.83 | 16 (12%) | 37 (27%) | 83 (61%) |
| F3 list (mixed_v2) | 178 | 3.0 | 3.22 | 12 (7%) | 53 (30%) | 113 (63%) |

### The "why" (top 2 unusual families) against the ticket's issue, tickets caught by the F3 list and F2 list, step 18 beside mixed_v2

| setup | caught tickets | top-2 why matches | top-1 why matches | chance (random pair of families) |
|---|---|---|---|---|
| F2 list @ 1% (step 18) | 138 | 46 (33%) | 35 (25%) | 21% |
| F3 list @ 1% (step 18) | 190 | 65 (34%) | 39 (21%) | 24% |
| F2 list @ 5% (step 18) | 264 | 99 (38%) | 66 (25%) | 23% |
| F3 list @ 5% (step 18) | 312 | 100 (32%) | 62 (20%) | 25% |
| F3 list (80%) + daily triggers (20%) @ 1% (step 18) | 171 | 64 (37%) | 38 (22%) | 24% |
| F3 list (80%) + daily triggers (20%) @ 5% (step 18) | 293 | 97 (33%) | 61 (21%) | 25% |
| F2 list @ 1% (mixed_v2) | 148 | 52 (35%) | 34 (23%) | 21% |
| F3 list @ 1% (mixed_v2) | 188 | 56 (30%) | 31 (16%) | 24% |
| F2 list @ 5% (mixed_v2) | 280 | 83 (30%) | 47 (17%) | 24% |
| F3 list @ 5% (mixed_v2) | 309 | 93 (30%) | 52 (17%) | 25% |
| F3 list (80%) + daily triggers (20%) @ 1% (mixed_v2) | 176 | 52 (30%) | 30 (17%) | 24% |
| F3 list (80%) + daily triggers (20%) @ 5% (mixed_v2) | 295 | 92 (31%) | 51 (17%) | 24% |
