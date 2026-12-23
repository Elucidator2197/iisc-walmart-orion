# MAC_V1: Mac early warning as a switchable plug-in, I8 (step 22c)

Company data only. No PC names, serial numbers, user names, ticket numbers or ticket text are in this file or in `reports/mac_v1/` (ticket text was used inside the I1 models of step 22b on this Mac, in memory, and is never written; here the stored I1 scores were only cut by the PC class). Written 1 Nov 2026. Off VPN, no BigQuery, no new pull, no git, no tests, no gate, no `make audit`; one heavy process at a time; free disk stayed above 30 GB (floor 22 GB). The test weeks W37-W41 and the live weeks W42-W43 were not read or scored (the Mac loop stops at W36; tickets opened before 12 Sep 2026 only). Contest `mac_v1`; code `src/ew/improve/i8_mac/`; switch `I8` in `configs/improvements.yaml`; results `results/mac_v1/`; tables `reports/mac_v1/` (`tables.md` holds every table in full). Read first: `MAC_CHECK_V1.md` (sections 0-5), `mac_bigquery_check.md`, `IMPROVE_V2.md`, `IMPROVEMENTS.md`, `DIRECT_V1.md`, `FRAME_V3.md`.

## 0. The answer in short

- **I8 stays off.** The adoption rule needs two things and neither holds. (A) The Mac arm chosen on the training weeks (A2, history only) catches **2 fewer tickets than the profile + history baseline at 5% of the Macs, -2 [-8, +4]**; no Mac arm beats the baseline with an interval above zero on this measure (best readings arm A4_mac +5 [-2, +13]). (B) The combined whole-fleet list catches **exactly what the Windows-only list catches** (264 at 1%, 462 at 5%, difference 0 [0, 0]), because the training yield of a Mac alert is far below the yield of the marginal Windows alert, so the split gives the Macs 0.0% to 2.5% of the alerts. A forced proportional split (Macs get 11.5% of the alerts) loses 16 to 19 tickets at 1%.
- **Why the Macs are different.** Mac alert lists catch at chance level: 5 to 17 of the 257 scorable Mac validation tickets at 5% of the Macs (a random list catches about 13), against 34% (462 of 1,359) for the Windows list. Mean ROC-AUC of the three measured issues (Slow, Freezing, Boot / power) is 0.48 to 0.60 on Macs against 0.82 on Windows for the same three issues (0.87 over all eight). The main Windows signal is repeat tickets of the same PC: 16.8% of the Windows Slow cases have an earlier Slow ticket in the previous 90 days, **2.0% of the Mac cases** (Freezing: 6.0% of the Windows cases against 0% of the Mac cases; Boot / power 6.4% against 7.8%); 11 of the 20 best Windows inputs (A3r) have no Mac source (MAC_CHECK_V1 section 4.2).
- **Recommended instead:** the hardware-model list as a fleet report for Macs (not an alert list). It is the only Mac method above chance at 5% (17 [10, 26] tickets of 257, +10 [0, +20] over profile + history), but the ranking of the Mac models is not stable between training and validation (rank correlation 0.10 over 7 models), so it is a report of where Mac tickets concentrate, not a promise.
- **Windows is not hurt** by any of this: the I8-off check gives BASE exactly (maximum difference 0 over 14 outputs); the pooled arm leaves the Windows lists inside the seed noise (+2 [-14, +20] top 3, +2 [-18, +24] at 1%, +22 [+4, +41] at 5%, the last inside the +19..+32 spread of BASE's five single seeds).
- **Scope audit (section 2).** The Windows-only population was never recorded as an owner decision. Of the 13 filters between the ticket store and the lists, 4 are recorded as owner decisions (the 8 issues and the 7 left-out device issues, the Saturday and 7-day window with the blocks, the closed test and live weeks) and 9 are inherited. The inherited filters that remove validation tickets: not tied to a PC, conflicting links, no earlier reading, the registry groups (Macs 310 tickets and 12,946 hours, virtual machines 58, other 5), fewer than 7 reading days (66), issue already open (8).

## 1. The I8-off check (done first)

With `I8` present in `configs/improvements.yaml` and `enabled: false`, the Windows pipeline run through the switches gives BASE's validation raw chances, out-of-fold chances, calibrated chances, the fleet list and the per-issue list (every ticket-level vector at 0.25%, 1%, 5% and the top-3 / top-1 naming) and the step-21 learned ranker's output (refit from its saved inputs) with a **maximum difference of 0 over 14 outputs** (`reports/mac_v1/check_i8_off.csv`, `python -m ew.improve.i8_mac check`). The reference is independent of the new code (the registered step-16 scores, the improve_v1 calibration and list code, the saved step-21 ranker scores). The model fit of the run came from the fit cache of the 22b switches-off check (a cache hit by key, so the 13 s of this run did not refit); that fit is itself identical to the registered scores, as the first line of the table shows. The module of I8 is not imported when the switch is off. No base file was edited for I8: the call point is the generic `build_lists` hook of the 22b pipeline, reached by `python -m ew.run --experiment improve_v2_base --improve I8=on`. The loop that selects Mac rows reproduces the stored Windows frame_v3b rows exactly when run on the Windows PCs (71,631 train and 65,943 validation rows, labels, weights, parts and the per-Saturday counts equal; `reports/mac_v1/rows_check_windows.json`).


## 2. Scope audit (done before the Mac model; report only)

The Windows-only population was never a decision of the owner. Every filter between the ticket store / the registry and the frame / the lists is below. **Validation tickets** = the tickets of the 8 issues (each ticket once) opened in the validation windows (8 Aug to 11 Sep 2026); the funnel is sequential. 'Owner decision' only where a build log or a config records one (`DECISIONS.md`, 28 Oct 2026 section: 28A target, 28B reference day, 28C blocks; the project rule of the closed test and live weeks); everything else is **inherited, not decided**. The full table with the places in the code is `reports/mac_v1/scope_audit.csv`; the same numbers as in the table below equal those of `MAC_CHECK_V1.md` (1,798 P tickets, 310 on Macs, 58 on virtual machines, 1,425 on Windows PCs, 1,359 scorable, 66 without a row).

| # | filter | where in the code | when added (build log) | status | validation tickets removed | hours removed | tickets left |
|---|---|---|---|---|---|---|---|
| 1 | ticket not tied to a PC (full name, short name, serial, name in the text) | `src/ew/issue_b/population.py` (tied), links of the ticket store | `ISSUE_B.md`, 28 Oct 2026; link rules from the store build | inherited, not decided | 49,277 (tickets that fit an 8-issue rule by title and category but name no PC) | 3,433,281 | 1,868 |
| 2 | conflicting links (two rules point at different PCs) | `population.py:36-59`, `:96` | `ISSUE_B.md`, 28 Oct | inherited | 32 | 1,548 | 1,836 |
| 3 | no Orion reading on a day before the ticket opened (population P) | `population.py:70-98` | `ISSUE_B.md`, 28 Oct; refreshed 28 Oct | inherited | 38 | 1,885 | 1,798 |
| 4a | registry: virtual machine (active) | `src/ew/data/build_store.py:215-222` | registry documented in `DATA_EXPLAINED.md` (26 Oct); `PLAN.md` 'VMs stay out' | inherited (a plan statement, not recorded as an owner decision) | 58 | 4,655 | 1,740 |
| 4b | registry: Mac, active | `build_store.py:215-222`; frame population `src/ew/frame_v3b/rows.py:28-30` (`in_population`) | `PLAN.md` 4.6 'Macs get their own run' (never ran at scale); `DECISIONS.md` decision 6 'recommended answer used; the user may change it' | inherited | 301 | 12,871 | 1,439 |
| 4c | registry: Mac, retired | `build_store.py:244-251` | as 4b | inherited | 9 | 75 | 1,430 |
| 4d | registry: not Windows (and not a Mac) | `build_store.py:215-222` | as 4a | inherited | 4 | 170 | 1,426 |
| 4e | registry: chassis type not among the store PCs | `build_store.py:215-222`, list in `configs/data.yaml` | as 4a | inherited | 1 | 60 | 1,425 |
| 4f | registry: ambiguous name, virtual machine (retired), other (retired), no profile, not in the registry | `build_store.py:215-251` | as 4a | inherited | 0 | 0 | 1,425 |
| 5 | fewer than 7 days with readings in the 43-day window | `rows.py:59` (`HAVING count(*) >= min_days`), `configs/contests/frame_v3b.yaml:29` | `PLAN.md` (planned, retested in Tier 2); `ISSUE_B.md` | inherited | 66 (42 with 1 to 6 days, 24 with none) | 5,362 | 1,359 |
| 6 | the issue is already open on the PC at the Saturday (never offered) | `src/ew/frame_v3b/static.py:214`, `scoring.py:93` | `ISSUE_B_MEASURE_V3.md`, 28 Oct (follow-up) | inherited | 8 (stay counted, cannot be named) | 611 | 1,351 |
| 7 | a PC with only a left-out device-issue ticket in the label window is dropped | `rows.py:40-90`, `run.py:86` | `DECISIONS.md` 28A | **owner decision** | 0 tickets (1,903 Windows PC-Saturdays of W32-W36) | 0 | 1,351 |
| 8 | the 8 predicted issues only | `configs/contests/frame_v3b.yaml:18` | `DECISIONS.md` 28A | **owner decision** | 0 | 0 | 1,351 |
| 9 | label window [S, S+7), Saturday alert day, blocks train W22-W31 / validation W32-W36 | `frame_v3b.yaml:28`, `rows.py` | `DECISIONS.md` 28B, 28C; 7 days since `ISSUE_B2.md` (29 Oct) | **owner decision** | 0 | 0 | 1,351 |
| 10 | no reading after 6 Sep (W36); tickets from 12 Sep are test | `frame_v3b/settings.py` `LAST_READ_DAY` | project rule | **owner decision** (project rule) | 0 | 0 | 1,351 |
| 11 | 15 bulk-closed Freezing tickets of one assignment group | `frame_v3b.yaml:21`, `tickets.py` | `ISSUE_B_MEASURE_V3.md` / `ISSUE_B2.md` | inherited | 0 (reported as a second scope) | 0 | 1,351 |
| 12 | healthy rows are a sample (20 per case in training, 50 in validation) | `rows.py:sample_rows`, `frame_v3b.yaml:34` | `ISSUE_B_SPLIT.md`, 28 Oct | inherited | 0 tickets (removes healthy PC-Saturdays) | 0 | 1,351 |
| 13 | input columns dropped by the input rules (constant, over 90% empty, missing in a week, exact copy) | `src/ew/frame_v3b/build.py:input_rules` | `ISSUE_B.md` / `FRAME_V3.md` | inherited | 0 (removes inputs) | 0 | 1,351 |

Notes. (a) Windows retired PCs are in the population (9 validation tickets); retired Macs are not. (b) The first line removes tickets that are not about a PC of the fleet; the caller's PC (`LINK_V2.md`) was measured and not adopted at the 85% accuracy bar. (c) The registry rules 4a to 4f are the ones that make the population Windows only: **310 Mac tickets (12,946 hours), 58 virtual-machine tickets (4,655 hours) and 5 other tickets (230 hours)** of the 1,798 validation tickets. (d) In the Windows frame, retired Windows PCs carry 9 of the 1,425 tickets; the registry flag `in_population` is the only place where the platform enters the frame code.
**The owner decides on every 'inherited' filter before step 22.** The ones that matter for scope are 4a to 4f (platform), 1 to 3 (links) and 5 (reading days).

## 3. The Mac frame (`frame_mac_v1`)

Rows: the registry Macs (active and retired, as for Windows), a row per Mac per Saturday W22-W36 with 7 or more days of readings in the 43-day window that ends the day before the Saturday, the same label (a ticket of one of the 8 issues opened in [S, S+7)), the same healthy sampling (20 healthy rows per case in training, 50 in validation, matched on the number of days with readings) and the same weights; produced by the loop of `frame_v3b.rows` (checked against the stored Windows rows, section 1). Inputs: the Windows builder and summaries, the Windows input rules applied to the Mac rows (the source must have a value for a Mac in every week W16-W36); no PRESENCE; PROFILE recoded for Apple (the 30 most common Apple model identifiers and 'other', days since first seen, RAM, the battery flag; **the macOS version and the CPU type are not held locally**, the BigQuery check had them but no new pull was allowed); the top-process clipping uses the Windows caps (Mac PC-days clipped: n_rows 490, n_processes 628, metric_max 3,143, metric_mean 2,324, metric_sum 2,492); the Mac-only group MACX (34 performance-category columns of `d3_perf_category` and the 4 memory-pressure columns of `d3_perf_extra`, 5 summaries each) kept only where it passes the same rules; the memory-pressure columns of the performance summary are in NEW and fall out with the rest of that table (it ends at W30).

| | train W22-W31 | validation W32-W36 |
|---|---|---|
| rows | 11,340 | 12,954 |
| cases (a ticket of the 8 in [S, S+7)) | 540 | 254 |
| healthy rows | 10,800 | 12,700 |
| validation tickets of the 8 issues / with a row | | 310 / 257 (29 on PC-Saturdays with 1 to 6 reading days, 24 with none) |

Inputs per group (candidates / kept / dropped): CORE 117 / 116 / 1; EVENTS 147 / 33 / 114 (the 105 Windows system-event columns have no Mac rows); NEW 536 / 149 / 387 (kept by table: battery 10 of 10, application crashes 18 of 20, application performance 44 of 55, performance events 33 of 60, top processes 31 of 80, network adapter 10 of 100, change counts 3 of 6; none of Wi-Fi, DHCP, GPU, hygiene, driver errors or the performance summary); PROFILE 35 / 34 / 1; HISTORY 49 / 47 / 2; MACX 190 / 104 / 86. Arms: A1 34 inputs, A2 47, B2 (profile + history) 81, A3r_mac 379, A4_mac 483. Cases per issue are in the table 'Mac frame: cases per issue': Slow 227 / 101 positive PC-Saturdays (train / validation), Freezing 91 / 44, Boot / power 94 / 51 are **measured**; Crash 49 / 19, Disk 24 / 20, Wi-Fi 58 / 22, Battery 35 / 13 are **indicative** (under the frame's 30 validation positives); Driver reinstall (3 / 2) is **not offered** on Macs.

## 4. Arms, baselines and the choice on the training weeks

Setting and pipeline as Windows: XGBoost (learning rate 0.03, depth 3, 200 rounds, positive weight = healthy / case rows), one model per issue, seed 0, five out-of-fold fits by pairs of weeks, isotonic calibration on W28-W31, an issue the PC has open is never offered. Lists: MAIN = per-issue budgets from the training yield (21b L3) with the Mac eligible PCs as the base; REFERENCE = one fleet list. Baselines: rule b (the PC's own last 3 issues), profile + history model B2, hardware-model list (score of an issue = the training rate of the issue for the Mac model).

**Choice on the training weeks** (5 folds by week, tickets named in the top 3 of the 554 scorable Mac training tickets): A1 397, A2 404, A3r_mac 387, A4_mac 393 (B2 405 and the hardware list 400 are baselines). **A2 (history only) is chosen** (most tickets; the readings arms are lower on the training weeks too). The validation tables below show every arm, not only the chosen one.


## 5. Reading the Mac tables

- **Naming (top 3 / top 1 of 257).** Every method names 146 to 185 tickets in the top 3 and 101 to 106 in the top 1. The reference rule b (the PC's own last 3 issues) names 146 [123, 170] in the top 3, so the models are +27 to +39 above it; between the models there is nothing: the chosen A2 against B2 +5 [-4, +14], A3r_mac -2 [-15, +10], A4_mac -7 [-20, +5], the hardware list +4 [-7, +16]. Most of the top-3 count is the order of the issues in the training block (Slow is 36% of the Mac tickets).
- **Alerts at 5% of the Macs (main list).** hardware-model list 17 [10, 26], A4_mac 12, A3r_mac 11, rule b 8, A1 8, profile + history 7, pooled 6, A2 5 tickets. A random list catches about 13. Hours caught at 5%: 823 [213, 1,562] (hardware) down to 23 (profile + history). The per-issue budgets put 98% to 100% of a Mac budget on Slow (its yield is the highest), so the other issues are hardly ever listed (table 'Per issue'): at 5% only Slow tickets are caught, except one Boot / power step for A1 and A4_mac.
- **ROC-AUC and average precision per issue (Mac validation rows).** Slow 0.51 to 0.63, Freezing 0.49 to 0.59, Boot / power 0.45 to 0.59, over the arms and baselines (A2, history only, is at or below 0.5); Windows (A4, step 16): Slow 0.900, Freezing 0.716, Boot / power 0.849. Average precision is below 0.05 for every Mac model because only 0.02% to 0.05% of the Mac PC-Saturdays are positive for one issue.
- **Why so thin.** (1) Repeat tickets: the Windows history inputs carry much of A4; for Macs 2.0% of the Slow cases have an earlier Slow ticket in the previous 90 days (Windows 16.8%), and a Mac case is mostly a PC with no history. (2) The strongest Windows inputs (Windows system events 219 and 7026, hygiene disk errors, DHCP, GPU, the device role and the store flag) have no Mac source. (3) There are 101 Slow, 51 Boot / power and 44 Freezing validation positives, so a difference of 5 tickets cannot be told from noise: the intervals are +-8 tickets.
- **Seed noise.** The Mac arms were fitted with seed 0 only. Differences between the arms are 1 to 10 tickets of 257; the Windows single-seed spread of the main list (13 to 33 tickets of 1,359) suggests the Mac spread is of the same relative size. No decision here rests on a difference smaller than its interval.

## 6. The pooled arm (Windows and Mac rows in one model per issue)

One model per issue on 82,971 training rows (71,631 Windows + 11,340 Mac) and 1,060 inputs: the 924 Windows inputs (a Mac row gets its own value where the input passed the Mac rules, else a missing value), 135 Mac-only inputs (Apple model one-hots and MACX, missing on Windows rows), and `is_mac`; 720 inputs are left to XGBoost as missing (not imputed): the Windows-only inputs and the Mac-only inputs. Same setting and seed, the same five folds by week for both platforms, calibration per platform on W28-W31; 462 s.

- **Mac validation tickets.** Pooled: top 3 184 [159, 210], top 1 102, caught 6 [2, 11] at 5%; against the Mac-only chosen arm A2 +1 [-5, +7] at 5% (-1 [-11, +10] top 3), against profile + history -1 [-7, +5], against the hardware list -11 [-20, -2], against A4_mac -6 [-14, +2]. **No gain from the Windows rows.**
- **Windows validation tickets (against BASE, paired, main list).** top 3 1,160 (+2 [-14, +20]), top 1 789 (+3 [-20, +25]), caught 0.25% 113 (-5 [-16, +6]), 1% 266 (+2 [-18, +24]), 5% 484 (+22 [+4, +41]); fleet list 1% 257 (+17 [-1, +36]), 5% 433 (+10 [-9, +31]). Windows does not get worse: no measure is below BASE by more than the seed noise (top 3 -13, 1% -20), and the +22 at 5% is inside the +19..+32 spread of BASE's five single seeds (BASE's registered seed is a low draw, see `IMPROVE_V2.md`). Hours are in `table_pooled_windows_vs_base.csv`.

## 7. The combined list

One weekly list for the whole fleet. Units = platform x issue; the total T (0.25%, 1%, 5%) is a number of alerts per Saturday, T per cent of the eligible Windows PCs (the count BASE spends on Windows alone); each unit's training yield curve (tickets caught per alert on the training Saturdays, Mac lists counted in the same Windows-PC base) is split greedily as 21b L3 did by issue. BASE = the Windows-only list with all of T on Windows (118 / 264 / 462 tickets at 0.25% / 1% / 5%, 1,628 / 6,246 / 14,009 hours).

| Mac model in the combined list | Mac share of the alerts at 0.25% / 1% / 5% | whole-fleet tickets at 0.25% / 1% / 5% | difference vs Windows-only | Windows catch inside | Mac catch inside |
|---|---|---|---|---|---|
| chosen arm A2 | 0.0% / 0.0% / 0.5% | 118 / 264 / 462 | 0 [0, 0] / 0 [0, 0] / 0 [0, 0] | equal to BASE | 0 / 0 / 0 |
| A4_mac (best readings arm) | 0.0% / 2.5% / 2.5% | 118 / 264 / 460 | 0 / 0 / -2 [-5, 0] | 118 / 264 / 460 | 0 / 0 / 0 |
| hardware-model list | 0.0% / 0.0% / 0.5% | 118 / 264 / 462 | 0 / 0 / 0 | equal to BASE | 0 / 0 / 0 |
| pooled model | 0.0% / 0.0% / 2.0% | 118 / 264 / 462 | 0 / 0 / 0 [-4, +4] | 118 / 264 / 460 | 0 / 0 / 2 |
| forced proportional split (Macs get 11.5% of the alerts) with A4_mac | 10.0% / 12.5% / 11.5% | 116 / 245 / 459 | -2 [-5, 0] / -19 [-28, -11] / -3 [-12, +5] | 116 / 245 / 451 | 0 / 0 / 8 |
| forced split with A2 | 10.0% / 12.5% / 11.5% | 116 / 247 / 455 | -2 / -17 [-26, -8] / -7 [-14, 0] | 116 / 245 / 451 | 0 / 2 / 4 |
| forced split with the hardware list | 10.0% / 12.5% / 11.5% | 116 / 248 / 465 | -2 / -16 [-26, -8] / +3 [-7, +14] | 116 / 245 / 451 | 0 / 3 / 14 |

The yield split is the rule asked for: the yield of a Mac alert is below the yield of the last Windows alert (on average a Windows alert catches about 0.006 tickets at 5% of the PCs, a Mac alert about 0.001 to 0.002, chance level), so the greedy split leaves the Macs a few grid steps at most. The forced split is a sensitivity only: the Mac alerts gain 0 to 14 tickets and the Windows list loses 11 to 19, so the fleet catch does not rise. The Windows catch inside the yield-split combined list does not fall beyond noise (0 to -2). Hours: `table_combined_list.csv`.

## 8. I1 (triage at ticket time) on Mac tickets (no refit)

The stored I1 scores of step 22b, cut by the class of the PC the ticket is tied to (the Mac registry groups against all other P tickets). Team and fix type hit@1 and hit@3, 8-issue tickets (the step-21 ticket set) and all P tickets (table 'I1 on Mac tickets' has every model).

| set | model | Mac tickets | hit@1 | hit@3 | tickets routed right first time / hours | Windows and others hit@1 / hit@3 |
|---|---|---|---|---|---|---|
| team, 8 issues | I1 stack | 229 | 0.694 | 0.843 | 159 tickets, 3,716 of 6,583 hours | 0.857 / 0.935 |
| team, 8 issues | step-21 ranker | 229 | 0.306 | 0.576 | 70 tickets, 1,715 hours | 0.612 / 0.791 |
| team, all P tickets | I1 stack | 4,912 | 0.760 | 0.876 | 3,734 tickets, 36,508 of 57,147 hours | 0.826 / 0.939 |
| fix type, 8 issues | I1 stack | 127 | 0.449 | 0.693 | 57 tickets, 1,306 of 5,056 hours | 0.624 / 0.839 |
| fix type, 8 issues | step-21 ranker | 127 | 0.252 | 0.378 | 32 tickets, 181 hours | 0.359 / 0.565 |
| fix type, all P tickets | I1 stack | 3,358 | 0.584 | 0.839 | 1,960 tickets, 12,640 of 44,116 hours | 0.608 / 0.845 |

I1 also gains on Mac tickets (team hit@3 0.843 against 0.576, fix type 0.693 against 0.378 for the 8-issue tickets), but its hit rates are lower than on Windows and Windows and others, mostly for the 8-issue sets (team hit@1 0.694 against 0.857; with 229 tickets the 95% interval of a rate is about +-6 points). The residual risk of I1 (a description edited after opening) is unchanged.

## 9. Decision

Adoption rule (written before the run): enable I8 only if (A) the chosen Mac arm beats the profile + history baseline at the same alert count with an interval above zero on tickets caught at 5% of the Macs, AND (B) the combined list catches more whole-fleet tickets than Windows-only at the same total alerts with the Windows catch not falling beyond noise.

| criterion | result | passed |
|---|---|---|
| (A) chosen arm A2 minus profile + history, caught at 5% of the Macs | -2 [-8, +4] | no |
| (B) whole-fleet catch minus Windows-only, same total alerts | 0 [0, 0] at 0.25%, 1% and 5% | no |
| (B) Windows catch inside the combined list | 0 [0, 0] (A2); worst -2 [-5, 0] (A4_mac) | yes (no drop beyond noise) |
| information: best readings arm A4_mac minus profile + history, 5% | +5 [-2, +13] | no |
| information: pooled arm on Windows against BASE (top 3 / 1% / 5%) | +2 / +2 / +22, all inside the seed spread | no harm |

**I8 stays off** (`enabled: false`; the entry stays in `configs/improvements.yaml` with the measured switch ready: `--improve I8=on` runs the combined list and writes the whole-fleet catch beside the Windows lists). **Recommendation:** the hardware-model list for Macs as a fleet report (`table_hardware_model_report.csv`: training and validation tickets per 1,000 Mac PC-Saturdays by Apple model; the training top is Mac15,13 at 2.42 and Mac16,12 at 2.16 against 1.19 to 1.60 for the other models with 5,000 or more PC-Saturdays, the validation top is MacBookPro18,1 at 2.00 and Mac16,12 at 1.71; rank correlation between training and validation 0.10 over 7 models, so the report shows where Mac tickets concentrate, not an alert list). The platform filters (section 2, 4a to 4f) stay an open question for the owner before step 22.

## 10. What was not done, and caveats

- The Mac arms and the pooled arm have one seed each (seed 0); no Mac seed spread was measured.
- The macOS version and the CPU type are not in the local data (no new pull): the Mac PROFILE has the Apple model identifier, days since first seen, RAM and the battery flag.
- The top-process clipping uses the Windows caps; Mac-specific caps were not tested.
- The Mac signals rest on 101 Slow, 51 Boot / power and 44 Freezing validation positives; the other four issues are indicative only (a result under 30 positives is shown, never relied on).
- Mac retired PCs are in the rows as for Windows (10 training cases, none in validation, MAC_CHECK_V1 section 4.1).
- 53 of the 310 Mac validation tickets have no row (fewer than 7 reading days); the Mac counts above are of the 257 with a row. A low-reading Mac model (I4 for Macs) was not built.
- The scope audit is the report asked for; no filter was changed. The test weeks W37-W41 and the live weeks W42-W43 were never read or scored.

## 11. Files

`src/ew/improve/i8_mac/` (`settings.py`, `check.py`, `audit.py`, `rows.py`, `frame.py`, `world.py`, `models.py`, `pooled.py`, `combined.py`, `i1_mac.py`, `tables.py`, `report.py`, `decide.py`, `register.py`, `improvement.py`, `__main__.py`); `configs/improvements.yaml` (entry I8, off); `configs/experiments/mac_v1_*.yaml` (9 experiments, 9 registry rows); `results/mac_v1/{frame,fits,arms,methods,pooled,combined}`; `reports/mac_v1/` (`tables.md` and the csv/json files: `check_i8_off`, `rows_check_windows`, `scope_audit*`, `table_mac_*`, `table_combined_list`, `table_pooled_windows_vs_base`, `table_hardware_model_report`, `table_history_repeat_mac_vs_windows`, `table_windows_reference_auc`, `i1_on_mac_tickets`, `decision.json`, `chosen_arm.json`). Commands: `python -m ew.improve.i8_mac check|audit|rows|frame|models|pooled|combined|tables|i1|report|register|decide`.

# Appendix: every table (also in `reports/mac_v1/tables.md`)

### Naming on the 257 scorable Mac validation tickets (of 310)
| method | top 3 named (tickets) | top 3 hours | top 1 named (tickets) | top 1 hours | mean ROC-AUC (3 measured issues) | mean average precision |
|---|---|---|---|---|---|---|
| rule b (own last 3) | 146 [123, 170] | 7,089 [4,651, 9,722] | 105 [84, 126] | 5,859 [3,662, 8,302] |  |  |
| hardware-model list | 184 [156, 210] | 9,013 [5,618, 12,631] | 101 [80, 120] | 5,853 [3,657, 8,300] | 0.569 | 0.0006 |
| A1 profile only | 175 [150, 201] | 8,237 [5,516, 11,199] | 102 [81, 121] | 5,667 [3,421, 8,000] | 0.545 | 0.0136 |
| A2 history only | 185 [158, 211] | 8,180 [5,497, 11,139] | 102 [81, 121] | 5,856 [3,660, 8,300] | 0.482 | 0.0004 |
| profile + history | 180 [152, 206] | 7,962 [5,105, 10,858] | 103 [83, 123] | 5,291 [3,141, 7,562] | 0.553 | 0.0137 |
| A3r_mac readings + profile + history | 178 [150, 204] | 9,347 [6,131, 13,086] | 106 [86, 126] | 5,276 [3,138, 7,557] | 0.592 | 0.0008 |
| A4_mac = A3r_mac + the Mac-only inputs | 173 [144, 198] | 7,731 [4,993, 10,685] | 102 [82, 123] | 5,103 [2,974, 7,193] | 0.597 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | 184 [159, 210] | 8,482 [5,715, 11,522] | 102 [82, 121] | 5,478 [3,302, 7,915] | 0.549 | 0.0006 |

### MAIN list: per-issue budgets, tickets caught
| method | caught at 0.25% of the Macs (tickets) | caught at 1% of the Macs (tickets) | caught at 5% of the Macs (tickets) |
|---|---|---|---|
| rule b (own last 3) | 2 [0, 5] | 2 [0, 5] | 8 [3, 15] |
| hardware-model list | 0 [0, 0] | 4 [0, 8] | 17 [10, 26] |
| A1 profile only | 1 [0, 3] | 1 [0, 3] | 8 [3, 14] |
| A2 history only | 1 [0, 3] | 2 [0, 5] | 5 [1, 10] |
| profile + history | 0 [0, 0] | 1 [0, 3] | 7 [3, 12] |
| A3r_mac readings + profile + history | 1 [0, 3] | 2 [0, 5] | 11 [5, 18] |
| A4_mac = A3r_mac + the Mac-only inputs | 2 [0, 5] | 3 [0, 7] | 12 [5, 20] |
| pooled model (Windows + Mac rows, is_mac flag) | 1 [0, 3] | 2 [0, 5] | 6 [2, 11] |

### MAIN list: per-issue budgets, hours caught
| method | caught at 0.25% of the Macs (hours) | caught at 1% of the Macs (hours) | caught at 5% of the Macs (hours) |
|---|---|---|---|
| rule b (own last 3) | 1 [0, 3] | 1 [0, 3] | 260 [2, 714] |
| hardware-model list | 0 [0, 0] | 207 [0, 509] | 823 [213, 1,562] |
| A1 profile only | 0 [0, 1] | 0 [0, 1] | 478 [1, 1,248] |
| A2 history only | 0 [0, 0] | 192 [0, 577] | 454 [0, 1,169] |
| profile + history | 0 [0, 0] | 0 [0, 1] | 23 [0, 66] |
| A3r_mac readings + profile + history | 0 [0, 1] | 1 [0, 4] | 196 [1, 769] |
| A4_mac = A3r_mac + the Mac-only inputs | 1 [0, 3] | 1 [0, 3] | 361 [3, 1,002] |
| pooled model (Windows + Mac rows, is_mac flag) | 0 [0, 0] | 65 [0, 194] | 188 [0, 504] |

### REFERENCE list: one fleet list, tickets caught
| method | caught at 0.25% of the Macs (tickets) | caught at 1% of the Macs (tickets) | caught at 5% of the Macs (tickets) |
|---|---|---|---|
| rule b (own last 3) | 2 [0, 5] | 2 [0, 5] | 8 [3, 15] |
| hardware-model list | 0 [0, 0] | 4 [0, 8] | 17 [10, 26] |
| A1 profile only | 1 [0, 3] | 2 [0, 5] | 8 [2, 15] |
| A2 history only | 0 [0, 0] | 2 [0, 5] | 5 [1, 10] |
| profile + history | 2 [0, 5] | 3 [0, 7] | 10 [4, 17] |
| A3r_mac readings + profile + history | 1 [0, 3] | 2 [0, 5] | 12 [5, 21] |
| A4_mac = A3r_mac + the Mac-only inputs | 0 [0, 0] | 2 [0, 6] | 13 [6, 22] |
| pooled model (Windows + Mac rows, is_mac flag) | 1 [0, 3] | 2 [0, 5] | 8 [3, 14] |

### REFERENCE list: one fleet list, hours caught
| method | caught at 0.25% of the Macs (hours) | caught at 1% of the Macs (hours) | caught at 5% of the Macs (hours) |
|---|---|---|---|
| rule b (own last 3) | 1 [0, 3] | 1 [0, 3] | 260 [2, 714] |
| hardware-model list | 0 [0, 0] | 207 [0, 509] | 823 [213, 1,562] |
| A1 profile only | 0 [0, 1] | 0 [0, 1] | 204 [0, 602] |
| A2 history only | 0 [0, 0] | 192 [0, 577] | 454 [0, 1,169] |
| profile + history | 1 [0, 3] | 2 [0, 4] | 225 [2, 640] |
| A3r_mac readings + profile + history | 0 [0, 1] | 1 [0, 4] | 246 [1, 769] |
| A4_mac = A3r_mac + the Mac-only inputs | 0 [0, 0] | 0 [0, 1] | 360 [3, 1,002] |
| pooled model (Windows + Mac rows, is_mac flag) | 0 [0, 0] | 65 [0, 194] | 188 [0, 504] |

### Paired differences (tickets, 95% interval over Mac PCs)
| a minus b | list | top 3 | top 1 | caught 1% | caught 5% | 5% hours |
|---|---|---|---|---|---|---|
| A2 history only minus profile + history | main list | 5 [-4, 14] | -1 [-9, 6] | 1 [-2, 5] | -2 [-8, 4] | 431 [-43, 1,147] |
| A2 history only minus profile + history | fleet list | 5 [-4, 14] | -1 [-9, 6] | -1 [-6, 4] | -5 [-14, 3] | 229 [-425, 994] |
| A2 history only minus rule b (own last 3) | main list | 39 [18, 61] | -3 [-9, 1] | 0 [-3, 3] | -3 [-10, 3] | 194 [-194, 780] |
| A2 history only minus rule b (own last 3) | fleet list | 39 [18, 61] | -3 [-9, 1] | 0 [-3, 3] | -3 [-10, 3] | 194 [-194, 780] |
| A2 history only minus hardware-model list | main list | 1 [-8, 10] | 1 [0, 3] | -2 [-7, 3] | -12 [-21, -4] | -369 [-942, 241] |
| A2 history only minus hardware-model list | fleet list | 1 [-8, 10] | 1 [0, 3] | -2 [-7, 3] | -12 [-21, -4] | -369 [-942, 241] |
| hardware-model list minus profile + history | main list | 4 [-7, 16] | -2 [-10, 5] | 3 [-1, 7] | 10 [0, 20] | 801 [189, 1,561] |
| hardware-model list minus profile + history | fleet list | 4 [-7, 16] | -2 [-10, 5] | 1 [-5, 6] | 7 [-4, 18] | 598 [-137, 1,426] |
| profile + history minus rule b (own last 3) | main list | 34 [15, 53] | -2 [-9, 5] | -1 [-4, 2] | -1 [-9, 6] | -238 [-709, 41] |
| profile + history minus rule b (own last 3) | fleet list | 34 [15, 53] | -2 [-9, 5] | 1 [-2, 4] | 2 [-5, 9] | -35 [-635, 539] |
| pooled model (Windows + Mac rows, is_mac flag) minus A2 history only | main list | -1 [-11, 10] | 0 [-8, 9] | 0 [-3, 3] | 1 [-5, 7] | -266 [-992, 370] |
| pooled model (Windows + Mac rows, is_mac flag) minus A2 history only | fleet list | -1 [-11, 10] | 0 [-8, 9] | 0 [-3, 3] | 3 [-4, 10] | -266 [-992, 370] |
| pooled model (Windows + Mac rows, is_mac flag) minus profile + history | main list | 4 [-8, 17] | -1 [-12, 11] | 1 [-2, 4] | -1 [-7, 5] | 165 [-43, 494] |
| pooled model (Windows + Mac rows, is_mac flag) minus profile + history | fleet list | 4 [-8, 17] | -1 [-12, 11] | -1 [-5, 3] | -2 [-11, 7] | -37 [-519, 431] |
| pooled model (Windows + Mac rows, is_mac flag) minus hardware-model list | main list | 0 [-11, 11] | 1 [-8, 10] | -2 [-7, 3] | -11 [-20, -2] | -635 [-1,377, 41] |
| pooled model (Windows + Mac rows, is_mac flag) minus hardware-model list | fleet list | 0 [-11, 11] | 1 [-8, 10] | -2 [-7, 3] | -9 [-18, 1] | -635 [-1,376, 41] |
| pooled model (Windows + Mac rows, is_mac flag) minus A4_mac = A3r_mac + the Mac-only inputs | main list | 11 [-2, 24] | 0 [-11, 11] | -1 [-5, 3] | -6 [-14, 2] | -173 [-818, 369] |
| pooled model (Windows + Mac rows, is_mac flag) minus A4_mac = A3r_mac + the Mac-only inputs | fleet list | 11 [-2, 24] | 0 [-11, 11] | 0 [-6, 4] | -5 [-14, 4] | -172 [-818, 370] |
| A1 profile only minus profile + history | main list | -5 [-13, 3] | -1 [-7, 5] | 0 [0, 0] | 1 [-4, 6] | 455 [-3, 1,226] |
| A1 profile only minus profile + history | fleet list | -5 [-13, 3] | -1 [-7, 5] | -1 [-5, 2] | -2 [-7, 3] | -22 [-63, 0] |
| A3r_mac readings + profile + history minus profile + history | main list | -2 [-15, 10] | 3 [-6, 13] | 1 [0, 3] | 4 [-4, 12] | 173 [-57, 693] |
| A3r_mac readings + profile + history minus profile + history | fleet list | -2 [-15, 10] | 3 [-6, 13] | -1 [-5, 2] | 2 [-6, 11] | 20 [-535, 626] |
| A4_mac = A3r_mac + the Mac-only inputs minus profile + history | main list | -7 [-20, 5] | -1 [-10, 8] | 2 [0, 5] | 5 [-2, 13] | 338 [-21, 970] |
| A4_mac = A3r_mac + the Mac-only inputs minus profile + history | fleet list | -7 [-20, 5] | -1 [-10, 8] | -1 [-6, 5] | 3 [-6, 12] | 135 [-488, 895] |

### Per issue (main list; tickets by first issue)
| method | issue | scorable_tickets | h3_tickets | h1_tickets | c1_tickets | c5_tickets | roc_auc | average_precision |
|---|---|---|---|---|---|---|---|---|
| rule b (own last 3) | Slow | 102 | 102.0 | 101.0 | 1.0 | 4.0 |  |  |
| rule b (own last 3) | Freezing | 37 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Crash | 17 | 1.0 | 1.0 | 1.0 | 1.0 |  |  |
| rule b (own last 3) | Boot | 48 | 3.0 | 3.0 | 0.0 | 3.0 |  |  |
| rule b (own last 3) | Disk | 19 | 19.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Driver | 2 | 1.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Wi-Fi | 20 | 20.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| hardware-model list | Slow | 102 | 102.0 | 101.0 | 4.0 | 16.8 | 0.629 | 0.0011 |
| hardware-model list | Freezing | 37 | 35.0 | 0.0 | 0.0 | 0.0 | 0.511 | 0.0003 |
| hardware-model list | Crash | 17 | 5.0 | 0.0 | 0.0 | 0.0 | 0.544 | 0.0001 |
| hardware-model list | Boot | 48 | 40.0 | 0.0 | 0.0 | 0.0 | 0.567 | 0.0003 |
| hardware-model list | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.439 | 0.0001 |
| hardware-model list | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| hardware-model list | Wi-Fi | 20 | 2.0 | 0.0 | 0.0 | 0.0 | 0.573 | 0.0002 |
| hardware-model list | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.468 | 0.0001 |
| A1 profile only | Slow | 102 | 102.0 | 97.0 | 1.0 | 8.0 | 0.550 | 0.0008 |
| A1 profile only | Freezing | 37 | 37.0 | 0.0 | 0.0 | 0.0 | 0.513 | 0.0003 |
| A1 profile only | Crash | 17 | 5.0 | 0.0 | 0.0 | 0.0 | 0.576 | 0.0002 |
| A1 profile only | Boot | 48 | 27.0 | 4.0 | 0.0 | 0.0 | 0.571 | 0.0397 |
| A1 profile only | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.413 | 0.0001 |
| A1 profile only | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A1 profile only | Wi-Fi | 20 | 4.0 | 1.0 | 0.0 | 0.0 | 0.574 | 0.0002 |
| A1 profile only | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.499 | 0.0001 |
| A2 history only | Slow | 102 | 102.0 | 102.0 | 2.0 | 5.0 | 0.506 | 0.0006 |
| A2 history only | Freezing | 37 | 37.0 | 0.0 | 0.0 | 0.0 | 0.489 | 0.0003 |
| A2 history only | Crash | 17 | 0.0 | 0.0 | 0.0 | 0.0 | 0.513 | 0.0002 |
| A2 history only | Boot | 48 | 46.0 | 0.0 | 0.0 | 0.0 | 0.451 | 0.0003 |
| A2 history only | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.468 | 0.0001 |
| A2 history only | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A2 history only | Wi-Fi | 20 | 0.0 | 0.0 | 0.0 | 0.0 | 0.472 | 0.0001 |
| A2 history only | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.517 | 0.0001 |
| profile + history | Slow | 102 | 101.0 | 95.0 | 1.0 | 7.0 | 0.556 | 0.0007 |
| profile + history | Freezing | 37 | 37.0 | 1.0 | 0.0 | 0.0 | 0.535 | 0.0007 |
| profile + history | Crash | 17 | 1.0 | 1.0 | 0.0 | 0.0 | 0.588 | 0.0003 |
| profile + history | Boot | 48 | 34.0 | 5.0 | 0.0 | 0.0 | 0.568 | 0.0397 |
| profile + history | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.407 | 0.0001 |
| profile + history | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| profile + history | Wi-Fi | 20 | 7.0 | 1.0 | 0.0 | 0.0 | 0.586 | 0.0002 |
| profile + history | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.510 | 0.0001 |
| A3r_mac readings + profile + history | Slow | 102 | 102.0 | 96.0 | 2.0 | 11.0 | 0.599 | 0.0009 |
| A3r_mac readings + profile + history | Freezing | 37 | 35.0 | 0.0 | 0.0 | 0.0 | 0.584 | 0.0004 |
| A3r_mac readings + profile + history | Crash | 17 | 8.0 | 0.0 | 0.0 | 0.0 | 0.554 | 0.0002 |
| A3r_mac readings + profile + history | Boot | 48 | 26.0 | 9.0 | 0.0 | 0.0 | 0.592 | 0.0010 |
| A3r_mac readings + profile + history | Disk | 19 | 1.0 | 1.0 | 0.0 | 0.0 | 0.621 | 0.0002 |
| A3r_mac readings + profile + history | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A3r_mac readings + profile + history | Wi-Fi | 20 | 5.0 | 0.0 | 0.0 | 0.0 | 0.481 | 0.0001 |
| A3r_mac readings + profile + history | Battery | 12 | 1.0 | 0.0 | 0.0 | 0.0 | 0.610 | 0.0003 |
| A4_mac = A3r_mac + the Mac-only inputs | Slow | 102 | 102.0 | 96.0 | 3.0 | 12.0 | 0.607 | 0.0010 |
| A4_mac = A3r_mac + the Mac-only inputs | Freezing | 37 | 34.0 | 0.0 | 0.0 | 0.0 | 0.594 | 0.0005 |
| A4_mac = A3r_mac + the Mac-only inputs | Crash | 17 | 1.0 | 0.0 | 0.0 | 0.0 | 0.615 | 0.0002 |
| A4_mac = A3r_mac + the Mac-only inputs | Boot | 48 | 24.0 | 6.0 | 0.0 | 0.0 | 0.591 | 0.0011 |
| A4_mac = A3r_mac + the Mac-only inputs | Disk | 19 | 5.0 | 0.0 | 0.0 | 0.0 | 0.587 | 0.0002 |
| A4_mac = A3r_mac + the Mac-only inputs | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A4_mac = A3r_mac + the Mac-only inputs | Wi-Fi | 20 | 4.0 | 0.0 | 0.0 | 0.0 | 0.460 | 0.0001 |
| A4_mac = A3r_mac + the Mac-only inputs | Battery | 12 | 3.0 | 0.0 | 0.0 | 0.0 | 0.630 | 0.0001 |
| pooled model (Windows + Mac rows, is_mac flag) | Slow | 102 | 102.0 | 92.0 | 2.0 | 6.0 | 0.601 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | Freezing | 37 | 34.0 | 3.0 | 0.0 | 0.0 | 0.532 | 0.0004 |
| pooled model (Windows + Mac rows, is_mac flag) | Crash | 17 | 6.0 | 1.0 | 0.0 | 0.0 | 0.610 | 0.0005 |
| pooled model (Windows + Mac rows, is_mac flag) | Boot | 48 | 35.0 | 3.0 | 0.0 | 0.0 | 0.513 | 0.0003 |
| pooled model (Windows + Mac rows, is_mac flag) | Disk | 19 | 2.0 | 2.0 | 0.0 | 0.0 | 0.742 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.512 | 0.0000 |
| pooled model (Windows + Mac rows, is_mac flag) | Wi-Fi | 20 | 3.0 | 0.0 | 0.0 | 0.0 | 0.560 | 0.0002 |
| pooled model (Windows + Mac rows, is_mac flag) | Battery | 12 | 2.0 | 1.0 | 0.0 | 0.0 | 0.579 | 0.0001 |

### Mac frame: rows
| block | rows | cases | healthy_rows | distinct_pcs | saturdays |
|---|---|---|---|---|---|
| train W22-W31 | 11340 | 540 | 10800 | 9968 | 10 |
| validation W32-W36 | 12954 | 254 | 12700 | 11346 | 5 |

### Mac frame: cases per issue
| issue | train_positive_pc_saturdays | train_distinct_pcs | validation_positive_pc_saturdays | validation_distinct_pcs | validation_tickets_first_issue | validation_tickets_with_a_row | validation_hours_with_a_row | status |
|---|---|---|---|---|---|---|---|---|
| Slow | 227 | 224 | 101 | 101 | 112 | 102 | 5,856 | measured |
| Freezing | 91 | 90 | 44 | 44 | 47 | 37 | 1,288 | measured |
| Crash | 49 | 48 | 19 | 19 | 18 | 17 | 1,901 | indicative (under 30 validation positives) |
| Boot | 94 | 92 | 51 | 48 | 70 | 48 | 1,088 | measured |
| Disk | 24 | 23 | 20 | 20 | 21 | 19 | 292 | indicative (under 30 validation positives) |
| Driver | 3 | 3 | 2 | 2 | 2 | 2 | 3 | not offered on Macs |
| Wi-Fi | 58 | 58 | 22 | 21 | 27 | 20 | 938 | indicative (under 30 validation positives) |
| Battery | 35 | 33 | 13 | 13 | 13 | 12 | 328 | indicative (under 30 validation positives) |

### Mac frame: inputs per group
| group | dropped | kept | candidates | note |
|---|---|---|---|---|
| CORE | 1 | 116 | 117 |  |
| EVENTS | 114 | 33 | 147 |  |
| NEW | 387 | 149 | 536 |  |
| PROFILE | 1 | 34 | 35 |  |
| HISTORY | 2 | 47 | 49 |  |
| MACX | 86 | 104 | 190 |  |

### Choice of the Mac arm on the training weeks
| arm | inputs | training_cv_top3_tickets | training_cv_top1_tickets | training_scorable_tickets | fit_seconds | candidate_for_the_Mac_arm | chosen |
|---|---|---|---|---|---|---|---|
| A1 profile only | 34 | 397 | 237 | 554 | 9 | True | False |
| A2 history only | 47 | 404 | 227 | 554 | 9 | True | True |
| profile + history | 81 | 405 | 234 | 554 | 10 | False | False |
| A3r_mac readings + profile + history | 379 | 387 | 228 | 554 | 27 | True | False |
| A4_mac = A3r_mac + the Mac-only inputs | 483 | 393 | 230 | 554 | 34 | True | False |
| hardware-model list | 0 | 400 | 237 | 554 | 0 | False | False |

### Combined list
| variant | mac_method | total_alerts_pct_of_windows_pcs | windows_only_tickets | windows_only_hours | whole_fleet_tickets | whole_fleet_tickets_lo | whole_fleet_tickets_hi | whole_fleet_hours | difference_tickets | difference_lo | difference_hi | difference_hours | windows_inside_tickets | windows_inside_minus_base | windows_inside_lo | windows_inside_hi | windows_inside_hours_minus_base | mac_inside_tickets | mac_inside_hours | mac_share_of_alerts_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen_A2 | chosen Mac arm A2 | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| chosen_A2 | chosen Mac arm A2 | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| chosen_A2 | chosen Mac arm A2 | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 14,008.7 | 0.0 | 0.0 | 0.0 | 0.0 | 462.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 |
| A4_mac | A4_mac (best readings arm) | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| A4_mac | A4_mac (best readings arm) | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2.5 |
| A4_mac | A4_mac (best readings arm) | 5.0 | 462.0 | 14,008.7 | 460.0 | 413.0 | 516.0 | 13,385.0 | -2.0 | -5.0 | 0.0 | -623.8 | 460.0 | -2.0 | -5.0 | 0.0 | -623.8 | 0.0 | 0.0 | 2.5 |
| hardware | hardware-model list | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hardware | hardware-model list | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hardware | hardware-model list | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 14,008.7 | 0.0 | 0.0 | 0.0 | 0.0 | 462.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 |
| pooled | pooled model | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| pooled | pooled model | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| pooled | pooled model | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 13,385.0 | 0.0 | -4.0 | 4.0 | -623.7 | 460.0 | -2.0 | -5.0 | 0.0 | -623.8 | 2.0 | 0.0 | 2.0 |
| forced_A4_mac | A4_mac with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_A4_mac | A4_mac with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 245.0 | 208.0 | 287.0 | 4,594.8 | -19.0 | -28.0 | -11.0 | -1,651.0 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 0.0 | 0.0 | 12.5 |
| forced_A4_mac | A4_mac with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 459.0 | 412.0 | 514.0 | 12,783.1 | -3.0 | -12.0 | 5.0 | -1,225.6 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 8.0 | 258.6 | 11.5 |
| forced_A2 | chosen arm A2 with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_A2 | chosen arm A2 with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 247.0 | 210.0 | 290.0 | 4,787.2 | -17.0 | -26.0 | -8.0 | -1,458.6 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 2.0 | 192.4 | 12.5 |
| forced_A2 | chosen arm A2 with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 455.0 | 409.0 | 512.0 | 12,978.4 | -7.0 | -14.0 | 0.0 | -1,030.3 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 4.0 | 453.9 | 11.5 |
| forced_hardware | hardware-model list with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_hardware | hardware-model list with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 248.0 | 210.0 | 290.0 | 4,801.8 | -16.0 | -26.0 | -8.0 | -1,444.0 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 3.0 | 207.0 | 12.5 |
| forced_hardware | hardware-model list with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 465.0 | 419.0 | 520.0 | 12,942.8 | 3.0 | -7.0 | 14.0 | -1,065.9 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 14.0 | 418.3 | 11.5 |

### Repeat tickets, Mac against Windows
| platform | issue | window_days | positive_rows | positives_with_an_earlier_ticket_share | fleet_rows_with_an_earlier_ticket_share |
|---|---|---|---|---|---|
| Mac | Slow | 90 | 101 | 0.020 | 0.009 |
| Mac | Slow | 28 | 101 | 0.010 | 0.002 |
| Mac | Slow | 7 | 101 | 0.000 | 0.001 |
| Mac | Freezing | 90 | 44 | 0.000 | 0.003 |
| Mac | Freezing | 28 | 44 | 0.000 | 0.001 |
| Mac | Freezing | 7 | 44 | 0.000 | 0.000 |
| Mac | Boot | 90 | 51 | 0.078 | 0.002 |
| Mac | Boot | 28 | 51 | 0.059 | 0.001 |
| Mac | Boot | 7 | 51 | 0.039 | 0.000 |
| Windows | Slow | 90 | 614 | 0.168 | 0.007 |
| Windows | Slow | 28 | 614 | 0.078 | 0.002 |
| Windows | Slow | 7 | 614 | 0.034 | 0.000 |
| Windows | Freezing | 90 | 150 | 0.060 | 0.001 |
| Windows | Freezing | 28 | 150 | 0.013 | 0.000 |
| Windows | Freezing | 7 | 150 | 0.007 | 0.000 |
| Windows | Boot | 90 | 94 | 0.064 | 0.001 |
| Windows | Boot | 28 | 94 | 0.021 | 0.000 |
| Windows | Boot | 7 | 94 | 0.021 | 0.000 |

### Hardware-model report
| mac_model | train_exposure | train_weighted_cases | train_cases | train_rate_per_1000 | val_exposure | val_weighted_cases | val_cases | val_rate_per_1000 | spearman_train_vs_validation_listed_models |
|---|---|---|---|---|---|---|---|---|---|
| Mac15,13 | 18,185.8 | 44.0 | 44.0 | 2.4 | 8,672.6 | 11.0 | 11.0 | 1.3 | 0.1 |
| Mac16,12 | 25,496.4 | 55.0 | 55.0 | 2.2 | 13,995.5 | 24.0 | 24.0 | 1.7 | 0.1 |
| Mac16,7 | 98,050.6 | 157.0 | 157.0 | 1.6 | 53,229.1 | 69.0 | 69.0 | 1.3 | 0.1 |
| Mac14,10 | 18,151.3 | 28.0 | 28.0 | 1.5 | 8,538.0 | 10.0 | 10.0 | 1.2 | 0.1 |
| Mac15,7 | 82,638.7 | 122.0 | 122.0 | 1.5 | 40,341.1 | 53.0 | 53.0 | 1.3 | 0.1 |
| MacBookPro18,1 | 44,706.9 | 61.0 | 61.0 | 1.4 | 21,974.6 | 44.0 | 44.0 | 2.0 | 0.1 |
| Mac14,2 | 11,770.2 | 14.0 | 14.0 | 1.2 | 6,138.0 | 8.0 | 8.0 | 1.3 | 0.1 |
|  | 11,731.9 | 10.0 | 10.0 | 0.9 | 578.6 | 0.0 | 0.0 | 0.0 | 0.1 |

### Pooled arm on Windows against BASE
| platform | list | measure | unit | pooled | pooled_lo | pooled_hi | difference_vs_BASE | diff_lo | diff_hi |
|---|---|---|---|---|---|---|---|---|---|
| Windows | main | h3 | tickets | 1,160.0 | 1,087.0 | 1,239.0 | 2.0 | -14.0 | 20.0 |
| Windows | main | h3 | hours | 88,088.7 | 75,179.1 | 101,956.4 | -876.4 | -4,170.3 | 2,655.6 |
| Windows | main | h1 | tickets | 789.0 | 729.0 | 852.0 | 3.0 | -20.0 | 25.0 |
| Windows | main | h1 | hours | 50,531.1 | 40,683.8 | 61,225.2 | 878.0 | -3,349.4 | 4,967.8 |
| Windows | main | c025 | tickets | 113.3 | 89.5 | 137.3 | -4.7 | -15.5 | 5.8 |
| Windows | main | c025 | hours | 1,768.3 | 998.5 | 2,622.4 | 140.3 | -318.0 | 661.9 |
| Windows | main | c1 | tickets | 266.0 | 227.0 | 309.0 | 2.0 | -18.0 | 24.0 |
| Windows | main | c1 | hours | 3,939.8 | 2,488.3 | 5,708.0 | -2,306.1 | -4,838.9 | -386.7 |
| Windows | main | c5 | tickets | 484.0 | 436.0 | 541.0 | 22.0 | 4.0 | 41.0 |
| Windows | main | c5 | hours | 14,490.0 | 10,427.2 | 19,122.4 | 481.2 | -1,253.3 | 2,086.4 |
| Windows | fleet | h3 | tickets | 1,160.0 | 1,087.0 | 1,239.0 | 2.0 | -14.0 | 20.0 |
| Windows | fleet | h3 | hours | 88,088.7 | 75,179.1 | 101,956.4 | -876.4 | -4,170.3 | 2,655.6 |
| Windows | fleet | h1 | tickets | 789.0 | 729.0 | 852.0 | 3.0 | -20.0 | 25.0 |
| Windows | fleet | h1 | hours | 50,531.1 | 40,683.8 | 61,225.2 | 878.0 | -3,349.4 | 4,967.8 |
| Windows | fleet | c025 | tickets | 115.0 | 91.0 | 140.0 | -8.0 | -23.0 | 5.0 |
| Windows | fleet | c025 | hours | 1,246.2 | 621.7 | 1,898.9 | -151.1 | -456.1 | 150.1 |
| Windows | fleet | c1 | tickets | 257.0 | 220.0 | 297.0 | 17.0 | -1.0 | 36.0 |
| Windows | fleet | c1 | hours | 4,600.0 | 2,893.5 | 6,501.8 | 359.7 | -1,490.7 | 2,144.4 |
| Windows | fleet | c5 | tickets | 433.0 | 390.0 | 484.0 | 10.0 | -9.0 | 31.0 |
| Windows | fleet | c5 | hours | 13,152.5 | 9,329.3 | 17,466.1 | -166.0 | -2,068.7 | 1,249.7 |

### I1 on Mac tickets
| target | class | tickets_set | model | tickets | hit_at_1 | hit_at_3 | routed_right_first_time_tickets | routed_right_first_time_hours | all_hours |
|---|---|---|---|---|---|---|---|---|---|
| team | Mac | 8 issues (the step-21 ticket set) | stack (the I1 model) | 229 | 0.694 | 0.843 | 159 | 3,716 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | TF-IDF + LR | 229 | 0.603 | 0.782 | 138 | 3,583 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | MiniLM + LR | 229 | 0.541 | 0.751 | 124 | 4,700 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | step-21 learned ranker | 229 | 0.306 | 0.576 | 70 | 1,715 | 6,583 |
| team | Mac | all P tickets | stack (the I1 model) | 4912 | 0.760 | 0.876 | 3734 | 36,508 | 57,147 |
| team | Mac | all P tickets | TF-IDF + LR | 4912 | 0.695 | 0.826 | 3412 | 34,476 | 57,147 |
| team | Mac | all P tickets | MiniLM + LR | 4912 | 0.644 | 0.787 | 3163 | 35,780 | 57,147 |
| team | Windows and others | 8 issues (the step-21 ticket set) | stack (the I1 model) | 1076 | 0.857 | 0.935 | 922 | 31,936 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | TF-IDF + LR | 1076 | 0.822 | 0.905 | 885 | 31,777 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | MiniLM + LR | 1076 | 0.807 | 0.908 | 868 | 31,850 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | step-21 learned ranker | 1076 | 0.612 | 0.791 | 659 | 20,644 | 40,473 |
| team | Windows and others | all P tickets | stack (the I1 model) | 11164 | 0.826 | 0.939 | 9218 | 382,347 | 479,451 |
| team | Windows and others | all P tickets | TF-IDF + LR | 11164 | 0.789 | 0.911 | 8803 | 372,337 | 479,451 |
| team | Windows and others | all P tickets | MiniLM + LR | 11164 | 0.757 | 0.897 | 8446 | 368,890 | 479,451 |
| fix | Mac | 8 issues (the step-21 ticket set) | stack (the I1 model) | 127 | 0.449 | 0.693 | 57 | 1,306 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | TF-IDF + LR | 127 | 0.457 | 0.677 | 58 | 1,380 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | MiniLM + LR | 127 | 0.417 | 0.669 | 53 | 1,389 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | step-21 learned ranker | 127 | 0.252 | 0.378 | 32 | 181 | 5,056 |
| fix | Mac | all P tickets | stack (the I1 model) | 3358 | 0.584 | 0.839 | 1960 | 12,640 | 44,116 |
| fix | Mac | all P tickets | TF-IDF + LR | 3358 | 0.585 | 0.837 | 1964 | 14,066 | 44,116 |
| fix | Mac | all P tickets | MiniLM + LR | 3358 | 0.529 | 0.798 | 1778 | 12,685 | 44,116 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | stack (the I1 model) | 843 | 0.624 | 0.839 | 526 | 15,308 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | TF-IDF + LR | 843 | 0.617 | 0.830 | 520 | 14,468 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | MiniLM + LR | 843 | 0.590 | 0.798 | 497 | 15,887 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | step-21 learned ranker | 843 | 0.359 | 0.565 | 303 | 8,374 | 30,952 |
| fix | Windows and others | all P tickets | stack (the I1 model) | 8314 | 0.608 | 0.845 | 5052 | 231,683 | 399,182 |
| fix | Windows and others | all P tickets | TF-IDF + LR | 8314 | 0.602 | 0.840 | 5003 | 226,411 | 399,182 |
| fix | Windows and others | all P tickets | MiniLM + LR | 8314 | 0.578 | 0.818 | 4806 | 230,952 | 399,182 |

### Scope audit
| order | filter | where_in_code | added_when | status | validation_tickets_removed | validation_hours_removed | tickets_left | hours_left | note |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ticket not tied to a PC (links: full name, short name, serial, name in the text) | src/ew/issue_b/population.py (tied = t['pc'].notna(), link rules of the store: data/store/tickets_refresh_vpn1/ticket_links.parquet) | ISSUE_B.md (28 Oct 2026); rules from the ticket store build (AG-era) | inherited, not decided | 49277 | 3,433,281.4 | 1868 | 134,806.9 | includes tickets that are not about a PC at all; the caller's PC (LINK_V2) was measured and not adopted |
| 2 | conflicting links (two link rules point at different PCs) | src/ew/issue_b/population.py:36-59 (_conflicts_of_week), :96 (noconf) | ISSUE_B.md (28 Oct 2026) | inherited, not decided | 32 | 1,548.3 | 1836 | 133,258.7 |  |
| 3 | the PC has no Orion reading on a day before the ticket opened (population P) | src/ew/issue_b/population.py:70-98 (first_reading_day, ok = noconf & first < opened) | ISSUE_B.md (28 Oct 2026); refreshed 28 Oct (issue_b_refresh) | inherited, not decided | 38 | 1,885.0 | 1798 | 131,373.7 |  |
| 4 | registry: ambiguous name (case variants with disjoint serials) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1798 | 131,373.7 |  |
| 4 | registry: virtual machine (active) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided (PLAN.md: 'VMs stay out') | 58 | 4,654.6 | 1740 | 126,719.1 |  |
| 4 | registry: virtual machine (retired) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1740 | 126,719.1 |  |
| 4 | registry: Mac, active (operating system or maker names Apple/Mac) | src/ew/data/build_store.py:215-222; frame population src/ew/frame_v3b/rows.py:28-30 (in_population) | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided (PLAN.md 4.6: 'Macs get their own run', DECISIONS.md decision 6 'recommended answer used'; that run never ran at scale) | 301 | 12,871.0 | 1439 | 113,848.2 |  |
| 4 | registry: Mac, retired | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 9 | 74.8 | 1430 | 113,773.4 |  |
| 4 | registry: not Windows (and not a Mac) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 4 | 170.0 | 1426 | 113,603.4 |  |
| 4 | registry: chassis type not among the store PCs | src/ew/data/build_store.py:215-222; list in configs/data.yaml | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 1 | 59.7 | 1425 | 113,543.7 |  |
| 4 | registry: other (retired) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 4 | registry: no profile (seen only before 1 Feb or only in history pulls) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 4 | registry: PC not in the registry | ew.core (store) | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 5 | fewer than 7 days with readings in the 43-day window (Windows PCs; 1 to 6 days, and none) | src/ew/frame_v3b/rows.py:59 (HAVING count(*) >= min_days); configs/contests/frame_v3b.yaml:29 | PLAN.md (planned 7 days, retested in Tier 2); ISSUE_B.md 28 Oct 2026 | inherited, not decided | 66 | 5,362.4 | 1359 | 108,181.3 | 42 tickets on PCs with 1 to 6 days, 24 with none |
| 6 | the issue is already open on the PC at the alert Saturday (never offered, so it cannot be named) | src/ew/frame_v3b/static.py:214 (open_matrix), scoring.py:93 (mask_open) | ISSUE_B_MEASURE_V3.md (28 Oct 2026, FOLLOW-UP) | inherited, not decided | 8 | 611.4 | 1351 | 107,569.8 | a removed ticket stays in the count of scorable tickets; it cannot be a hit |
| 7 | a PC with only a ticket of the 7 left-out device issues in the label window is dropped (neither case nor healthy) | src/ew/frame_v3b/rows.py:40-90 (any_excluded), src/ew/frame_v3b/run.py:86 | DECISIONS.md 28A (28 Oct 2026): the 7 hardware issues are excluded | owner decision (28A) | 0 | 0.0 | 1351 | 107,569.8 | removes 1,903 Windows PC-Saturdays of W32-W36, no 8-issue ticket |
| 8 | the 8 predicted issues only (tickets that fit none of the 8 are not labels) | configs/contests/frame_v3b.yaml:18 (target_issues) | DECISIONS.md 28A (28 Oct 2026) | owner decision (28A) | 0 | 0.0 | 1351 | 107,569.8 | the funnel above is already limited to the 8 issues; tickets of the other issues are not counted |
| 9 | label window [S, S+7) and Saturday alert day; blocks train W22-W31, validation W32-W36 | configs/contests/frame_v3b.yaml:28; frame_v3b/rows.py | DECISIONS.md 28B, 28C (28 Oct 2026); 7-day window since ISSUE_B2 (29 Oct) | owner decision (28B, 28C) | 0 | 0.0 | 1351 | 107,569.8 | a ticket belongs to the Saturday window it opens in |
| 10 | readings after 6 Sep 2026 (W36) are never read; tickets opened from 12 Sep are test | src/ew/frame_v3b/settings.py:LAST_READ_DAY | project rule (test W37-W41 and live W42-W43 never read) | owner decision (project rule) | 0 | 0.0 | 1351 | 107,569.8 |  |
| 11 | bulk-closed Freezing tickets (15, one assignment group) | configs/contests/frame_v3b.yaml:21; frame_v3b/tickets.py:bulk_closed | ISSUE_B_MEASURE_V3.md / ISSUE_B2 (28-29 Oct) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | not removed in the main measure; reported as a second scope |
| 12 | healthy rows are a sample (20 per case in training, 50 in validation); weights restore the fleet | src/ew/frame_v3b/rows.py:sample_rows; configs/contests/frame_v3b.yaml:34 | ISSUE_B_SPLIT.md (28 Oct 2026) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | removes healthy PC-Saturdays, no ticket |
| 13 | input columns dropped by the input rules (constant, over 90% empty, missing in a week, exact copy) | src/ew/frame_v3b/build.py:input_rules | ISSUE_B.md / FRAME_V3.md (28-29 Oct) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | removes inputs, no ticket or PC |
