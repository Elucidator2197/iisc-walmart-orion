# RECONCILE_23R: reconcile thesis counts (step 23-R, 5 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file or in `reports/reconcile_23r/`; hardware models are masked ("Model A"). Read-only: no git, no tests, no gate, no `make audit`, no pull, off VPN, no refit and no new training. Saved models, saved scores, saved labels and saved reports only; the only model that is run is the saved LTRH ranker, and only through the scores already saved by 21-Q3 (`results/examiner_21q3/q6_alert_scores.npz`). Training weeks 1-10 (W22-W31) and validation weeks 11-15 (W32-W36) only; no test-week or live-week file was opened (a few numbers below are quoted from earlier saved reports that also hold later blocks; each says so). Bootstrap: paired, 1,000 PC resamples (Poisson(1), the project's reference seed), 95%, as before. Disk stayed above 20 GB (floor 5 GB). New files only: this file, `docs/build_log/RECONCILE_23R_scripts/`, `reports/reconcile_23r/`. The thesis text is not in the repository, so a table number below is the one the owner named; where I could not identify which saved table it is, I say so.

Week numbers: week k = the Saturday window of W(21+k); week 1 = W22 (Sat 30 May), week 10 = W31, week 11 = W32 (Sat 8 Aug), week 15 = W36 (Sat 5 Sep). Scripts: `docs/build_log/RECONCILE_23R_scripts/` (`r_common.py` shared; `r1_labels.py`, `r2_sampled.py`, `r4_real_fix.py`, `r5_end_to_end.py`, `r6_triage_hours.py`, `r7_modelA.py`, `r8_fixtypes.py`, `r9_small.py`, `mk_tables.py`). Tables: `reports/reconcile_23r/*.csv` (named under each item).

## Answers in short

| item | answer |
|---|---|
| 1 issue labels | A ticket can carry several of the 8 issues (rule-based flags, one 0/1 per issue). Training: a PC-Saturday is positive for every issue of any ticket opened Sat-Fri; evaluation: a ticket is hit once when **any** of its issues is in the PC's top 3. Tickets with 2+ issues: **126 of 1,346** (121 two + 5 three or more), **157 of 1,798**, **872 of 4,686** training tickets. A ticket is never counted twice (counting per issue would give 1,217 instead of 1,143 named). Table 3.3's 15,164 = each ticket once; the same tickets counted under every issue they fit = 17,385; the graph's 14,169 links on 12,304 tickets are per (ticket, issue). |
| 2 list rule | 264 at 1% = **per-issue shares** list (share by training yield, floor 0). Table 4.8's direct row (1,158 / 786 / 240 / 423) = **one fleet list**. §4.6's ablation = **fleet list** (direct_v1 early-warning table). Kept model on the sampled rows, fleet list: named right 1,158, first 786, predicted 58.1 / 123 / 240 / 423 at 0.1 / 0.25 / 1 / 5%. 1,359 vs 1,346 = window (day 0-6 vs day 1-7). 1,162 = `direct_v1` A3r (see item 2d). |
| 3 seed band | Named right 1,145-1,165 (kept 1,158). Predicted at 1%: fleet list 240-257 (**kept 240 is the lowest of the five**); per-issue list 254-270 (kept 264). |
| 4 triage method | Stack of TF-IDF and MiniLM text scores plus PC and history inputs, LightGBM LambdaRank over 25 candidate labels; 205 teams, 41 fix types; trained on tickets opened W05-W31 and resolved before 8 Aug (team 81,786, fix 70,070); stacked inputs are out-of-fold (5 folds of two weeks). |
| 5 Table 4.5 gains | Right fix (970): graph gain +4.2 [+2.0, +6.3], ranker over B3 +4.3 [+2.0, +6.7], over B2 +4.7 [+2.2, +7.5]. Team (1,305): +3.8 [+2.3, +5.3], +3.4 [+1.7, +5.0], +4.4 [+2.4, +6.1]. |
| 6 35,651 of 47,056 h | The 1,305 validation tickets (first issue, PC has a ticket record, team known = resolved before 7 Sep); the 107,866 h belong to the 1,346-ticket whole-fleet base; the 273 tickets without a team label hold 73,593 h (219 resolved on or after 7 Sep). |
| 7 end to end, ranker | With the 9 note-only types skipped: right issue and right fix (both in top 3), ranker against B3: 0.1% 35 vs 37, 0.25% 56 vs 55, 1% 136 vs 129 (+7 [-3, +16]), 5% **187 vs 172 (+15 [+3, +26])**. Team: 65 / 122 / 279 / 412 vs 65 / 122 / 276 / 408. |
| 8 RQ3 headline | On the 723 real-fix tickets: right fix in top 3 B1 31.4%, B2 46.1%, B3 47.2%, walk 46.7%, ranker without graph 46.3%, **ranker with graph 50.1% [46.2, 54.0]**; first 13.4 / 25.9 / 26.0 / 22.1 / 28.1 / 27.8%; graph gain +3.7 [+0.9, +6.1] (first -0.3 [-1.8, +1.4]). Group B (45 tickets) +8.9 [-5.0, +21.4]; group C (527) +4.0 [+0.8, +6.9]. |
| 9 Model A | Validation: 0.27% of scored PC-Saturdays, 12.7% of eight-issue tickets, 37% of Driver tickets. Training weeks: 0.26%, 9.0%, 19.4%. "0.39%, 21%" = weeks 1-15, any PC (0.39% of the 358,733-PC universe, 261 of 1,229 Driver tickets). Without Model A the yearly hours **rise** at every list size (1%: 64,649 to 85,343 h). |
| 10 fix-type table | `reports/reconcile_23r/fix_types_50_groups.csv`: 9 dropped (generic), 9 note-only, 32 real fixes. "51% Disk" and "46.8% Battery" = all assigned notes W05-W36, tickets carrying the issue; "59.9%", "71.0%", "19.9%" = W22-W36, first issue, 41 types. "27.6% Driver" not reproduced. |
| 11 small counts | a) 14 tickets, 315 h, Sat 8 Aug. b) 1,127 = 9 Aug-6 Sep scorable tickets; weekly same-day 11 of 210 (5%). c) drop counts by rule below. d) resolved only. e) 76.9% is agreement with the existing rule links. f) 19,734 = GraphH links on 8 Aug. g) 13.1% pooled, 50,000-PC sample. h) 0.868 raw vs 0.863 calibrated. i) AP 0.0044 whole fleet, 0.0061 sampled. j) LR first 742 vs 786 (-44 [-75, -12]). k) -42 [-64, -25]. l) the step is 16-23 Jul. m) Slow on the 1% list: profile + history 33.5%, readings 44.3%. n) GraphC vs GraphH. |

## 1. Issue labels (multi-issue tickets)

**1a. Rule.** A ticket is **not** given one issue. Each ticket gets a 0/1 flag for each of the 8 issues from the issue dictionary (`docs/eda/issues/scripts/issue_rules.py`: title words, category, subcategory, CI class; "a ticket that fits several issues counts under each"). Training labels (`src/ew/frame_v3b/rows.py`, `eligible_all`): a PC-Saturday row has `t_i` = 1 when **any** ticket of the PC opened Sat S to Fri S+6 carries issue i (`groupby(pc)[t0..t7].max()`); `case` = any of the 8; one binary model per issue. Evaluation (21-R, `RECONCILE_V1.md` section 1): a ticket is **named right in the top 3** when any of its issues is among the PC's three highest calibrated chances (issues already open on the PC are never offered), **first** when any of its issues is the PC's first; **predicted** when its PC is on the list and one issue is in the top 3. The fleet list names one issue per PC (the highest calibrated chance among issues not open); a ticket is **caught** when that named issue is one of its issues. Per-issue rows, the fix-type and the team targets use the ticket's **first issue** in training order (Slow, Driver reinstall, Wi-Fi, Disk, Freezing, Crash, Boot, Battery), so each ticket is one query there (970 and 1,305 tickets). Hours of a ticket are counted once.

**1b. Counts** (`reports/reconcile_23r/i1_issues_per_ticket.csv`; script `r1_labels.py`; tickets of the 8 issues in population P):

| population | tickets | links (ticket, issue) | 1 issue | 2 issues | 3+ issues | 2 or more |
|---|---|---|---|---|---|---|
| validation, all tickets, any PC (Sat-Fri windows, W32-W36) | **1,798** | 1,960 | 1,641 | 152 | 5 | **157 (8.7%)** |
| validation, scorable, old window (the sampled rows' 1,359) | 1,359 | 1,492 | 1,231 | 123 | 5 | 128 |
| validation, any PC, 21-R window (Sun-Sat, cut 11 Sep) | 1,784 | 1,944 | 1,629 | 150 | 5 | 155 |
| validation, scorable, 21-R window = the whole-fleet base | **1,346** | 1,477 | 1,220 | 121 | 5 | **126 (9.4%)** |
| training, all tickets, any PC (windows W22-W31, 30 May-7 Aug) | **4,686** | 5,586 | 3,814 | 845 | 27 | **872 (18.6%)** |

(The 1,798 and 4,686 rows reproduce 21-Q item 6c.)

**1c. Can a ticket count twice?** No, in no measure of the thesis tables. On the 1,346 base: 126 tickets carry 2+ issues; 122 of them are named right (counted once); **71 have two or more of their issues in the PC's top 3**, so counting per issue would give 1,217 instead of 1,143 named right (`i1_double_count.csv`). Predicted tickets (each once): 71 / 145 / 341 / 561 at 0.1 / 0.25 / 1 / 5%, of which 6 / 7 / 24 / 50 carry 2+ issues. The per-issue rows add up to more than the total only where a table says "counted under every issue" (`FUNNEL_AND_HOURS.md` 2b).
- **Table 3.3, 15,164 tickets** = the distinct tickets of the 8 issues in population P over the whole pull (opened 31 Jan to 28 Oct, W05-W43), **each counted once under its first issue** (`FUNNEL_AND_HOURS.md` 2a; the 8 issue rows add to 15,164). The same tickets counted under every issue they fit (2b) add to **17,385**. By block (once / every issue): W05-W21 6,527 / 7,412, train 4,686 / 5,586, validation 1,798 / 1,960, test 1,709 / 1,937, live 444 / 490 (`FUNNEL_AND_HOURS.csv`, table "per issue"; this report also holds the later blocks, quoted as saved, not re-read).
- **The graph's 14,169 links on 12,304 tickets** (GraphH/GraphC of Sat 5 Sep: tickets of the 8 issues resolved before 5 Sep, back to February; `KG_H_V1.md` links table, 5 Sep column): one link per (ticket, issue) pair (ABOUT), so a ticket with 2 issues has 2 links (1.15 links per ticket); the 12,304 are the ticket nodes (RAISED links). Source: `reports/kg_final/graph_h_links_by_week.csv`.

## 2. Alert-list rule and the kept model's counts on the sampled rows

**2a. Which list.** (`FROZEN_SETUP_ALGO_WIDE_V1.md` Part 6; `IMPROVE_V2.md` line 30; `DIRECT_V1.md` early-warning table; `results/improve_v1/variants/BASE/result.json`.)
- **21-W-SMART "current", 264 at 1%** (118 at 0.25%, 462 at 5%, 6,246 h at 1%): the **per-issue-share list** ("share per issue by training yield, floor 0", the L3 rule of improve_v1): the budget of each issue is its training yield per alert; each issue has its own top PCs by that issue's calibrated chance. The same model on **one fleet list** gives 123 / 240 / 423 (Part 6 table: -24 [-45, -5] at 1%, -39 [-61, -17] at 5%).
- **Table 4.8 direct row (1,158 / 786 / 240 / 423)**: 1,158 named in the top 3, 786 first, and **one fleet list** (one issue per PC, ranked by the highest calibrated chance) at 1% and 5%: 240 and 423 (BASE `result.json`: `c1_tickets` 240, `c5_tickets` 423, `c025_tickets` 123).
- **§4.6 ablation (411 to 427 at 5%; 1,117 to 1,162 named right)**: the **fleet list** ("fleet flag, one issue per PC", `DIRECT_V1.md` section 4 and the early-warning table). In that table at 5%: A3 (readings + profile + presence) 411, **A4 (+ history) 427**, A3r 391, A1 (profile) 320, A2 (history) 271; named in the top 3: **A1 1,117**, A2 989, A3 1,161, **A3r 1,162**, A3_noNEW 1,151, A4 1,168. So 411 and 427 are A3 and A4, 1,117 is A1 and 1,162 is A3r. All on frame_v3b, 1,359 scorable tickets, calibration on the out-of-fold scores of all ten training weeks (the step-16 setting).

**2b. Kept model on the sampled rows, fleet list** (`i2_sampled_kept_model.json`, script `r2_sampled.py`). Model: direct A4, XGBoost learning rate 0.03, depth 3, 200 trees, seed 0, registered run `direct_v1_A4`, isotonic calibration on the out-of-fold scores of W28-W31 (BASE). Population: the 65,943 weighted validation rows (W32-W36) and the 1,359 scorable tickets (Sat-Fri windows, `scorable_hours` 108,181 h). Reproduces the saved BASE vectors exactly (largest difference 0.0 for all five).

| measure | tickets | hours |
|---|---|---|
| named right in the top 3 | **1,158** | 88,965 |
| named first | **786** | 49,653 |
| predicted at 0.1% (1,444 PCs flagged over the five Saturdays) | **58.1** (the last row of the list counts as a fraction) | 606 |
| predicted at 0.25% (3,610 PCs) | **123** | 1,397 |
| predicted at 1% (14,442 PCs) | **240** | 4,240 |
| predicted at 5% (72,209 PCs) | **423** | 13,318 |

**2c. 1,359 against 1,346.** Same fleet scores, two windows (`reports/examiner_21q/q6de_windows.csv`, `q1_tickets_by_day_of_window.csv`; day counts recomputed in `i2_sampled_kept_model.json`). The sampled rows use the **training label window Sat S to Fri S+6** (day 0 to 6): scorable tickets by day 70 / 62 / 252 / 303 / 239 / 228 / 205 = **1,359**. The whole-fleet base uses **Sun S+1 to Sat S+7** (day 1 to 7), cut at 11 Sep: the 70 scorable tickets of the list Saturdays (day 0) drop out and the 57 scorable tickets of the next Saturday (day 7) come in: 1,359 - 70 + 57 = **1,346**. (The 13 scorable tickets of Sat 8 Aug have no earlier list; the 12 Sep Saturday is the first test day and is not read.)

**2d. 1,162 against 1,158.** Both are right issue in the top 3 out of the same 1,359 tickets, from different fits (`DIRECT_V1.md` Table 1; `EXAMINER_21Q2.md` item 14): **1,158** = BASE, A4 inputs, calibration on W28-W31, seed 0 (the kept fit, `results/improve_v1/variants/BASE`). The fit that gave **1,162** in the direct_v1 table is **A3r** (`direct_v1_A3r_20261029_224143`: CORE + EVENTS + NEW + PROFILE, no presence flags, no history; calibration on all ten training weeks). A4 in the same table is 1,168 (all-weeks calibration), 1,158 with W28-W31. Other fits that also give 1,162 on these tickets, none of them an "inputs" row: BASE with 40 healthy rows per case (`s3_healthy_double`), the LightGBM family choice of 21-W (`FROZEN_SETUP_ALGO_WIDE_V1.md` Part 1). I cannot see the thesis row; if "readings over profile and history" is meant to be A4, 1,162 is not an A4 number in any saved file (A4 is 1,160 in issue_b2, 1,168 in direct_v1, 1,158 in BASE).

## 3. Seed band

Five seeds of the kept XGBoost setting (0-4), calibration on the out-of-fold scores of W28-W31 of each seed's own folds 3 and 4, validation W32-W36, 1,359 scorable tickets (`results/algo_wide_v1/val/p1_direct_XGB_cur_s{0..4}.npz`; `reports/algo_wide_v1/decision_p1_direct.csv`; sums recomputed here):

| seed | named right | named first | predicted 1%, fleet list | predicted 1%, per-issue list | 0.25% fleet | 5% fleet |
|---|---|---|---|---|---|---|
| 0 (kept) | **1,158** | 786 | **240** | **264** | 123 | 423 |
| 1 | 1,148 | 779 | 245 | 254 | 118 | 441 |
| 2 | 1,165 | 792 | 257 | 270 | 115 | 444 |
| 3 | 1,157 | 780 | 252 | 258 | 117.7 | 438 |
| 4 | 1,145 | 781 | 254 | 260 | 116 | 447 |
| **band (min-max)** | **1,145-1,165** | 779-792 | **240-257** | **254-270** | 115-123 | 423-447 |

The kept seed is inside the band for the naming and for the per-issue list; **on the fleet list it is the lowest of the five at 1% and at 5%** (a low draw, as `IMPROVEMENTS.md` already says for the 5% per-issue list). Differences smaller than the band (naming 20 tickets, 1% 17 tickets) are not differences.

## 4. Triage (team routing), for the methods section

Source: `src/ew/improve/i1_data.py`, `i1_triage.py`; `IMPROVE_V2.md` section 4; `IMPROVEMENTS.md` (I1); tables `reports/improve_v2/i1_*.csv`; sizes `triage_training_sizes.csv` (script `r6_triage_hours.py`).

**Method.** When a ticket opens, predict its support team and its fix type from what is known at opening only. Three models per target: (a) TF-IDF (1-2 word grams, at most 150,000 terms, sublinear tf) + logistic regression (SGD, log loss, alpha 1e-5, 12 passes); (b) MiniLM sentence vectors (384 numbers) of the opening text + multinomial logistic regression (C = 10); (c) a **stack**: LightGBM LambdaRank that re-ranks the **25 best candidate labels** of (a) and (b). Opening text = short description + description (first 1,500 characters). Not used (the store keeps one final record, so it cannot tell what was set at opening): assignment group, resolution, close notes, close code, cause, category, subcategory, priority, impact, urgency, contact type, configuration item, any field updated later. Chosen on the training weeks by hit@3 on the 8-issue tickets: the stack (team 0.925, TF-IDF 0.901, MiniLM 0.886).

**Training weeks and tickets.** Final fit: labelled tickets of population P opened **W05-W31 and resolved before 8 Aug** (the first alert day): **81,786 for team, 70,070 for fix type**. The held-out check uses the tickets of W22-W31 (**33,653 team / 26,874 fix**, of them 4,454 / 3,513 of the 8 issues) in 5 folds. Validation: tickets opened W32-W36 with a label (16,076 team / 11,672 fix; 1,677 / 1,239 of the 8 issues); the 1,305 and 970 of the step-21 comparison are a subset.

**Target and label space.** Team = the ticket's assignment group, one of the **205 teams** of the step-21 target. Fix type = the **41 kept types** (the 50 Ward groups of the close-note vectors minus the 9 generic closing phrases); stored for the 8-issue tickets, and for the other P tickets the nearest of the 50 centres to the close-note vector (an outcome label, never an input).

**Features.** Per candidate label: the two text scores and their ranks, the log of the label's training share, a flag "this is the PC's own last label", the label's share for the PC's hardware model (with a prior), the candidate's position in the pre-ranking; per ticket (repeated over the 25 candidates): the readings of the 7 days before opening (means of performance score, CPU, memory use, memory pressure, disk used, free disk, uptime, event total, application-crash events, crash count; days with readings; Windows event 41; driver-load errors), the PC's tickets in the 30 and 90 days before, text length, the hardware model (a code), and for the 8-issue tickets the **step-21 ranker's score** for the candidate (out-of-fold in training).

**Stacking: out-of-fold.** Yes. (1) The text models (a, b): scores for the W22-W31 tickets are out-of-fold from **5 folds of two consecutive weeks (W22-23, W24-25, W26-27, W28-29, W30-31)**, each fitted on all other labelled tickets opened up to W31 and resolved before 8 Aug (so a fold also learns from later weeks: not forward in time); validation scores come from the full fit. (2) The label tables (training share, share by hardware model) of each fold are built from the tickets outside that fold. (3) The ranker score input is out-of-fold (5 folds of the step-21 training queries). (4) The stack itself is evaluated out of fold with the same 5 week folds; the stack that scores validation is fitted on all out-of-fold rows of W22-W31.

**LightGBM hyperparameters and how chosen.** `LGBMRanker`, objective lambdarank, `num_leaves` 15, `learning_rate` 0.05, `n_estimators` 200, `min_child_samples` 50, `subsample` 0.8 (every iteration), `colsample_bytree` 0.8, `lambdarank_truncation_level` 3, groups of 25 candidates, seed 0. They are **set in the code** (`i1_triage.py` line 234); the saved files record **no search** over them; they are of the same family as the fix-type ranker's frozen setting (15 leaves, 0.05). The only choice made on the training folds is the model (TF-IDF, MiniLM or stack), not its settings.

## 5. The three gains of Table 4.5

Table 4.5 is taken to be the "given the true issue" table of fix type and team (`reports/kg_final/table_4_5_given_true_issue.csv`: B1, B2, B3, walk on GraphC and GraphH, ranker without PageRank, ranker with PageRank). I cannot see which three differences the thesis prints, so the three that carry the claim are given (paired, same tickets, 1,000 PC resamples; `rq3_real_fix_differences.csv`, `rq3_all970.md` in `_md`). Ranker with graph = LTRH (GraphH). Right fix in the top 3, **970** validation tickets (first issue, known 41-type label), and right team, **1,305** tickets:

| paired difference | right fix, 970 | right fix, 723 real fixes | right team, 1,305 |
|---|---|---|---|
| **graph gain**: ranker with graph minus ranker without graph | **+4.2 [+2.0, +6.3]** (+41 tickets) | **+3.7 [+0.9, +6.1]** (+27) | **+3.8 [+2.3, +5.3]** (+50) |
| ranker with graph minus B3 (own last label) | **+4.3 [+2.0, +6.7]** (+42) | +2.9 [+0.1, +5.7] (+21) | +3.4 [+1.7, +5.0] (+44) |
| ranker with graph minus B2 (issue + hardware model) | **+4.7 [+2.2, +7.5]** (+46) | +4.0 [+0.8, +7.3] (+29) | +4.4 [+2.4, +6.1] (+57) |

(Percentages: right fix B2 50.3, B3 50.7, ranker without graph 50.8, with graph 55.1; right team 70.6, 71.6, 71.1, 74.9. These reproduce `EXAMINER_21Q.md` item 5 and `EXAMINER_21Q3.md` item 2. The older `table_4_5_new_minus_old.csv` is the GraphC-to-GraphH change, see item 11n.)

## 6. "35,651 of 47,056 hours"

(`IMPROVE_V2.md` section 4, row "team, stack_lgbm, 8 issues (the step-21 ticket set)": 1,305 tickets, hit@1 0.828, routed right first time **1,081 tickets, 35,651 h of 47,056 h**; recomputed hours in `hours_population_35651_of_47056.csv`, script `r6_triage_hours.py`.)

Population: the **1,305 validation tickets of the step-21 knowledge-graph set**: tickets of the 8 issues opened in the validation windows (Sat 8 Aug to Fri 11 Sep), **first issue only** (one query per ticket), whose PC has a ticket record in the graph world, **and whose team is known**, i.e. the ticket was **resolved before 7 Sep** (the label cut: nothing resolved on or after 7 Sep is read). Their hours sum to **47,055.8 h** (1,305 resolved tickets, mean 36.1 h, median 0.97 h).

Why not 107,866 h: that is the whole-fleet base of 1,346 scorable tickets (all issues counted once, resolved or not, Sun-Sat window, hours 107,866). The 1,305 is a different set (see `EXAMINER_21Q3.md` item 8c): the KG set is 1,578 first-issue tickets (120,649 h); the **273 without a team label hold 73,593 h** (219 resolved on or after 7 Sep, 54 never resolved in the store; mean 336 h), because tickets that are still open on 7 Sep are the long ones. So the 47,056 h is 39% of the hours of the KG set but 83% of its tickets; the routing figure is measured on tickets that were closed within about 4 weeks, and **hours of long tickets are under-represented** in "35,651 of 47,056".

| set | tickets | with a resolved time | hours | mean h | median h |
|---|---|---|---|---|---|
| KG validation set, first issue (1,578) | 1,578 | 1,524 | 120,649 | 79.2 | 1.67 |
| with a team label (the 1,305) | 1,305 | 1,305 | **47,056** | 36.1 | 0.97 |
| without a team label | 273 | 219 | 73,593 | 336.0 | 196.0 |
| with a fix type (the 970) | 970 | 970 | 36,008 | 37.1 | 1.57 |
| all tickets of the 8 issues, any PC (1,798) | 1,798 | 1,741 | 131,374 | 75.5 | 1.42 |

## 7. End to end with the learned ranker (replaces Table 4.4)

Definition as `RECONCILE_V1.md` section 2.5 and `EXAMINER_21Q3.md` item 6. Whole-fleet weekly lists (direct A4, calibration W28-W31) at **0.1 / 0.25 / 1 / 5%**; base **1,346 tickets, 107,866 h**. A ticket is **predicted** when its PC is on the list and one of its issues is in the PC's top 3 (71 / 145 / 341 / 561); the issue asked is the PC's highest-ranked issue among the ticket's issues in the top 3; the label must be in the method's **top 3** for (PC, issue, Saturday). Fix labels: the **41 kept types**; the **9 note-only types (FT02, FT33, FT39, FT06, FT38, FT32, FT35, FT12, FT21) skipped** in the main table = taken out of the choices before the top 3 is read, as the dashboard does (a ticket whose own type is one of the 9 can then never be right). Ranker = the saved LTRH models (history-only graph, LambdaRank), B3 = the PC's own last fix of the same issue (rebuilt in the graph world, same labels). Scores: the 530 alert queries (PC, issue, Saturday) that a ticket follows, saved by 21-Q3 (`q6_alert_scores.npz`; the lists are nested, so the 0.1% tickets are a subset and need no new scoring; nothing refitted, the 530 queries reproduce the 21-Q3 top 3 for the 47 week-15 alerts that 21-D4 also scored). Hours = resolved minus opened of the tickets counted, no cap; tickets with no resolved time have no hours. Files: `e2e_ranker_vs_b3.csv`, `e2e_ranker_minus_b3.csv`, `e2e_counts.json`; script `r5_end_to_end.py`.

Base counts: tickets with a known 41-type label **756** (552 of them have a real-fix type; 204 have one of the 9 note-only types); predicted with a known label **62 / 118 / 264 / 390**, of them with a real-fix type **46 / 78 / 200 / 298**; predicted with a known team 65 / 123 / 285 / 469. Hours of all predicted tickets 566 / 1,370 / 6,039 / 19,404 h.

**7a. Right issue AND right fix (both in top 3), 9 note-only types skipped, all tickets with a known label** (predicted tickets in this set: 62 / 118 / 264 / 390). Because the 9 types are skipped, this equals the count restricted to tickets whose own fix type is a real fix (46 / 78 / 200 / 298 predicted); the rows below are the same in both sets.

| list | predicted in set | B3: tickets [95%] | B3: hours | ranker: tickets [95%] | ranker: hours | ranker minus B3, tickets [95%] | ranker minus B3, hours [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | 62 | 37 [23, 54] | 20 | 35 [21, 51] | 18 | -2 [-5, +0] | -2 [-4, +0] |
| 0.25% | 118 | 55 [39, 74] | 29 | 56 [39, 75] | 29 | +1 [-5, +8] | -0 [-5, +4] |
| 1% | 264 | 129 [106, 158] | 411 | 136 [110, 165] | 386 | +7 [-3, +16] | -25 [-145, +67] |
| 5% | 390 | 172 [144, 204] | 1,922 | 187 [157, 219] | 2,035 | +15 [+3, +26] | +112 [-149, +509] |


**7b. Same, all 41 types left in the choices** (as `EXAMINER_21Q3.md` item 6, plus the 0.1% list), all tickets with a known label:

| list | predicted in set | B3: tickets [95%] | B3: hours | ranker: tickets [95%] | ranker: hours | ranker minus B3, tickets [95%] | ranker minus B3, hours [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | 62 | 53 [37, 71] | 421 | 51 [36, 69] | 419 | -2 [-5, +0] | -2 [-4, +0] |
| 0.25% | 118 | 94 [73, 116] | 1,172 | 95 [73, 119] | 1,171 | +1 [-5, +8] | -0 [-5, +4] |
| 1% | 264 | 186 [157, 219] | 1,941 | 194 [164, 229] | 1,967 | +8 [-1, +17] | +26 [-1, +75] |
| 5% | 390 | 245 [212, 284] | 3,401 | 263 [228, 300] | 3,970 | +18 [+5, +30] | +569 [-42, +1,540] |


**7c. All 41 types in the choices, restricted to tickets whose own fix type is a real fix** (not one of the 9 note-only types):

| list | predicted in set | B3: tickets [95%] | B3: hours | ranker: tickets [95%] | ranker: hours | ranker minus B3, tickets [95%] | ranker minus B3, hours [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | 46 | 37 [23, 54] | 20 | 35 [21, 51] | 18 | -2 [-5, +0] | -2 [-4, +0] |
| 0.25% | 78 | 54 [38, 72] | 29 | 55 [39, 74] | 29 | +1 [-5, +8] | -0 [-5, +4] |
| 1% | 200 | 127 [103, 156] | 361 | 134 [108, 163] | 364 | +7 [-2, +16] | +3 [-2, +8] |
| 5% | 298 | 169 [141, 201] | 1,468 | 184 [154, 217] | 2,012 | +15 [+2, +26] | +544 [-69, +1,519] |


**7d. Right issue AND right team** (205 teams, nothing to skip), all tickets with a known team (predicted 65 / 123 / 285 / 469):

| list | predicted in set | B3: tickets [95%] | B3: hours | ranker: tickets [95%] | ranker: hours | ranker minus B3, tickets [95%] | ranker minus B3, hours [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | 65 | 65 [47, 88] | 553 | 65 [47, 88] | 553 | +0 [+0, +0] | +0 [+0, +0] |
| 0.25% | 123 | 122 [96, 150] | 1,314 | 122 [96, 150] | 1,314 | +0 [+0, +0] | +0 [+0, +0] |
| 1% | 285 | 276 [236, 319] | 4,860 | 279 [240, 321] | 4,877 | +3 [+0, +7] | +17 [+0, +51] |
| 5% | 469 | 408 [363, 459] | 13,052 | 412 [367, 462] | 12,651 | +4 [-5, +13] | -401 [-2,356, +784] |


**7e. Right issue AND right team, restricted to tickets whose own fix type is a real fix** (predicted 46 / 78 / 200 / 298):

| list | predicted in set | B3: tickets [95%] | B3: hours | ranker: tickets [95%] | ranker: hours | ranker minus B3, tickets [95%] | ranker minus B3, hours [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | 46 | 46 [30, 66] | 24 | 46 [30, 66] | 24 | +0 [+0, +0] | +0 [+0, +0] |
| 0.25% | 78 | 78 [56, 101] | 43 | 78 [56, 101] | 43 | +0 [+0, +0] | +0 [+0, +0] |
| 1% | 200 | 194 [164, 228] | 716 | 197 [167, 231] | 733 | +3 [+0, +7] | +17 [+0, +51] |
| 5% | 298 | 273 [236, 312] | 3,005 | 277 [240, 315] | 2,804 | +4 [-3, +11] | -201 [-687, +68] |


Reading. At the fix type the ranker's lead over B3 is small and only the 5% list has an interval above 0 (+15 [+3, +26] with the 9 skipped; +18 [+5, +30] with all 41 in the choices, the 21-Q3 number); at 0.1% the ranker is 2 tickets behind (interval [-5, 0]). The hours of the right-fix tickets are small and no hours difference has an interval that excludes 0: the tickets that are right are the short ones. Skipping the 9 types lowers the count (B3 at 5%: 172 against 245) because 73 of B3's 245 right-fix tickets at 5% have a note-only type, which are easy to hit; the real-fix count is what a technician can act on. For the team the ranker is +0 / +0 / +3 / +4 tickets, all intervals contain 0.

## 8. Right fix on real fixes only (headline for RQ3)

Population: the **723** validation tickets (W32-W36, first issue, known 41-type label) whose fix type is a real fix = 970 minus the 247 with one of the 9 note-only types. The choices are left as they were (all 41 types). Methods: B1 issue popularity, B2 issue + hardware model, B3 the PC's own last fix, walk alone (personalised PageRank on GraphH), ranker without graph (LambdaRank without the PageRank inputs), ranker with graph (LTRH). Groups as `EXAMINER_21Q3.md` item 7 / Table C.7: **A** a past ticket on the same issue (151 of the 723), **B** past tickets, none on this issue (45), **C** no past ticket at all (527). 95% intervals, paired differences, same resamples. Files: `rq3_real_fix_headline.csv`, `rq3_real_fix_differences.csv`; script `r4_real_fix.py`. (Reproduces 21-Q3 item 2: 50.1% [46.2, 54.0], gain +3.7 [+0.9, +6.1].)

**All real-fix tickets (723):**

**all: 723 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 227 = 31.4% [27.8, 35.4] | 97 = 13.4% [11.0, 16.1] |
| B2 issue + hardware model | 333 = 46.1% [42.1, 50.0] | 187 = 25.9% [22.3, 29.3] |
| B3 the PC's own last label | 341 = 47.2% [43.5, 51.1] | 188 = 26.0% [22.4, 29.4] |
| walk alone (PageRank, history-only graph) | 338 = 46.7% [43.0, 50.7] | 160 = 22.1% [18.8, 25.7] |
| ranker without graph | 335 = 46.3% [42.7, 50.3] | 203 = 28.1% [24.8, 31.5] |
| ranker with graph (GraphH) | 362 = 50.1% [46.2, 54.0] | 201 = 27.8% [24.3, 31.4] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +3.7 [+0.9, +6.1] (+27 tickets) | -0.3 [-1.8, +1.4] (-2 tickets) |
| ranker with graph minus B3 | +2.9 [+0.1, +5.7] (+21 tickets) | +1.8 [-1.0, +4.6] (+13 tickets) |
| ranker with graph minus B2 | +4.0 [+0.8, +7.3] (+29 tickets) | +1.9 [-1.3, +5.1] (+14 tickets) |
| ranker without graph minus B3 | -0.8 [-2.9, +1.4] (-6 tickets) | +2.1 [-0.5, +4.6] (+15 tickets) |
| walk minus B3 | -0.4 [-3.4, +2.5] (-3 tickets) | -3.9 [-6.6, -1.0] (-28 tickets) |


**Group B, no past ticket of this issue (45 tickets):**

**group B (past tickets, none on this issue): 45 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 15 = 33.3% [20.4, 48.7] | 3 = 6.7% [0.0, 14.3] |
| B2 issue + hardware model | 23 = 51.1% [35.8, 66.7] | 15 = 33.3% [20.0, 47.5] |
| B3 the PC's own last label | 27 = 60.0% [45.4, 75.0] | 15 = 33.3% [20.0, 47.5] |
| walk alone (PageRank, history-only graph) | 21 = 46.7% [32.6, 60.8] | 7 = 15.6% [4.8, 27.9] |
| ranker without graph | 22 = 48.9% [34.5, 64.0] | 12 = 26.7% [13.8, 40.4] |
| ranker with graph (GraphH) | 26 = 57.8% [43.9, 70.8] | 12 = 26.7% [14.0, 39.6] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +8.9 [-5.0, +21.4] (+4 tickets) | +0.0 [-6.5, +6.3] (+0 tickets) |
| ranker with graph minus B3 | -2.2 [-17.9, +13.2] (-1 tickets) | -6.7 [-17.6, +4.2] (-3 tickets) |
| ranker with graph minus B2 | +6.7 [-6.1, +19.0] (+3 tickets) | -6.7 [-17.6, +4.2] (-3 tickets) |
| ranker without graph minus B3 | -11.1 [-21.3, -3.0] (-5 tickets) | -6.7 [-17.2, +4.2] (-3 tickets) |
| walk minus B3 | -13.3 [-32.6, +4.4] (-6 tickets) | -17.8 [-37.2, +2.3] (-8 tickets) |


**Group C, no past ticket at all (527 tickets):**

**group C (no past ticket): 527 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 165 = 31.3% [27.2, 35.6] | 79 = 15.0% [12.1, 18.1] |
| B2 issue + hardware model | 228 = 43.3% [39.2, 48.0] | 125 = 23.7% [19.9, 27.6] |
| B3 the PC's own last label | 225 = 42.7% [38.6, 47.4] | 122 = 23.1% [19.4, 27.0] |
| walk alone (PageRank, history-only graph) | 225 = 42.7% [38.2, 47.2] | 103 = 19.5% [16.0, 23.4] |
| ranker without graph | 221 = 41.9% [37.9, 46.4] | 140 = 26.6% [22.6, 30.8] |
| ranker with graph (GraphH) | 242 = 45.9% [41.7, 50.6] | 137 = 26.0% [22.3, 30.1] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +4.0 [+0.8, +6.9] (+21 tickets) | -0.6 [-2.4, +1.3] (-3 tickets) |
| ranker with graph minus B3 | +3.2 [-0.2, +6.7] (+17 tickets) | +2.8 [+0.0, +5.9] (+15 tickets) |
| ranker with graph minus B2 | +2.7 [-0.6, +6.0] (+14 tickets) | +2.3 [-0.6, +5.2] (+12 tickets) |
| ranker without graph minus B3 | -0.8 [-3.4, +2.0] (-4 tickets) | +3.4 [+0.7, +6.3] (+18 tickets) |
| walk minus B3 | +0.0 [-3.4, +3.4] (+0 tickets) | -3.6 [-7.1, -0.2] (-19 tickets) |


**Group A, a past ticket of the same issue (151 tickets), for completeness:**

**group A (past ticket, same issue): 151 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 47 = 31.1% [22.8, 39.9] | 15 = 9.9% [5.5, 14.9] |
| B2 issue + hardware model | 82 = 54.3% [45.5, 63.5] | 47 = 31.1% [22.5, 39.6] |
| B3 the PC's own last label | 89 = 58.9% [50.6, 67.9] | 51 = 33.8% [24.8, 42.7] |
| walk alone (PageRank, history-only graph) | 92 = 60.9% [52.4, 69.4] | 50 = 33.1% [24.2, 41.8] |
| ranker without graph | 92 = 60.9% [52.7, 69.9] | 51 = 33.8% [25.6, 42.6] |
| ranker with graph (GraphH) | 94 = 62.3% [53.5, 70.9] | 52 = 34.4% [26.4, 42.9] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +1.3 [-3.7, +6.0] (+2 tickets) | +0.7 [-3.8, +4.9] (+1 tickets) |
| ranker with graph minus B3 | +3.3 [-1.5, +8.5] (+5 tickets) | +0.7 [-6.1, +7.0] (+1 tickets) |
| ranker with graph minus B2 | +7.9 [+0.0, +16.3] (+12 tickets) | +3.3 [-6.2, +11.9] (+5 tickets) |
| ranker without graph minus B3 | +2.0 [-1.3, +5.6] (+3 tickets) | +0.0 [-7.2, +6.0] (+0 tickets) |
| walk minus B3 | +2.0 [-3.5, +7.6] (+3 tickets) | -0.7 [-3.9, +1.9] (-1 tickets) |


Reading. The graph gain in the top 3 is +3.7 points on all 723 real fixes, +4.0 [+0.8, +6.9] in group C (the PCs the graph is for: no own history), and +8.9 [-5.0, +21.4] in group B (45 tickets, interval contains 0). In group A there is none (+1.3 [-3.7, +6.0]). **Right first**: the graph does not move it (-0.3 [-1.8, +1.4]); the ranker without the graph is already as good first as B3 (28.1% against 26.0%). Group B is small (45): B3 is better than the ranker there in the top 3 point estimate (60.0% against 57.8%), not significantly. For reference the same table on all 970 tickets and on the team target:

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 354 = 36.5% [33.2, 39.9] | 223 = 23.0% [20.1, 25.8] |
| B2 issue + hardware model | 488 = 50.3% [46.9, 53.7] | 315 = 32.5% [29.2, 35.8] |
| B3 the PC's own last label | 492 = 50.7% [47.5, 54.4] | 316 = 32.6% [29.2, 35.8] |
| walk alone (PageRank, history-only graph) | 501 = 51.6% [48.2, 54.9] | 294 = 30.3% [27.1, 33.8] |
| ranker without graph | 493 = 50.8% [47.6, 54.3] | 334 = 34.4% [31.4, 37.6] |
| ranker with graph (GraphH) | 534 = 55.1% [51.6, 58.5] | 332 = 34.2% [31.1, 37.5] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +4.2 [+2.0, +6.3] (+41 tickets) | -0.2 [-1.5, +1.1] (-2 tickets) |
| ranker with graph minus B3 | +4.3 [+2.0, +6.7] (+42 tickets) | +1.6 [-0.4, +3.9] (+16 tickets) |
| ranker with graph minus B2 | +4.7 [+2.2, +7.5] (+46 tickets) | +1.8 [-0.5, +4.2] (+17 tickets) |
| ranker without graph minus B3 | +0.1 [-1.7, +1.8] (+1 tickets) | +1.9 [-0.1, +3.8] (+18 tickets) |
| walk minus B3 | +0.9 [-1.7, +3.5] (+9 tickets) | -2.3 [-4.5, +0.1] (-22 tickets) |


| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 604 = 46.3% [43.2, 49.3] | 316 = 24.2% [21.9, 26.7] |
| B2 issue + hardware model | 921 = 70.6% [67.7, 73.2] | 667 = 51.1% [48.0, 54.0] |
| B3 the PC's own last label | 934 = 71.6% [68.9, 74.0] | 695 = 53.3% [50.2, 56.0] |
| walk alone (PageRank, history-only graph) | 946 = 72.5% [69.8, 74.9] | 682 = 52.3% [49.2, 55.0] |
| ranker without graph | 928 = 71.1% [68.2, 73.5] | 703 = 53.9% [50.8, 56.7] |
| ranker with graph (GraphH) | 978 = 74.9% [72.3, 77.3] | 743 = 56.9% [54.1, 59.7] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +3.8 [+2.3, +5.3] (+50 tickets) | +3.1 [+1.5, +4.6] (+40 tickets) |
| ranker with graph minus B3 | +3.4 [+1.7, +5.0] (+44 tickets) | +3.7 [+2.2, +5.3] (+48 tickets) |
| ranker with graph minus B2 | +4.4 [+2.4, +6.1] (+57 tickets) | +5.8 [+4.0, +7.9] (+76 tickets) |
| ranker without graph minus B3 | -0.5 [-1.9, +1.1] (-6 tickets) | +0.6 [-0.9, +2.0] (+8 tickets) |
| walk minus B3 | +0.9 [-0.9, +2.6] (+12 tickets) | -1.0 [-3.1, +1.0] (-13 tickets) |


## 9. Model A (the tower model), one definition

Model A = the hardware model with the most Driver reinstall tickets over weeks 1-15 (the tower model of 21-Q item 8 and 21-Q3 item 5; masked). Scored PCs = the PC-Saturdays that the direct model scores (a registry PC with 7 or more days of readings in the 43-day window; the same rule for the training rows and the validation fleet). Tickets = tickets of the 8 issues; Driver tickets = tickets carrying the Driver reinstall issue. Files: `modelA_populations.csv`, `modelA_driver_validation_by_fix_type.csv`, `modelA_yearly_hours.csv`; script `r7_modelA.py`, `r8_fixtypes.py`.

| population | measure | model_A | of | pct |
|---|---|---|---|---|
| (a) validation W32-W36, scored PCs | PC-Saturdays scored | 3,869 | 1,446,092 | 0.268% |
| (a) validation W32-W36, scored PCs | distinct PCs scored on at least one Saturday | 802 | 299,172 | 0.268% |
| (a) validation W32-W36, scored PCs | eight-issue tickets (21-R base: scorable, Sun..Sat, cut 11 Sep) | 171 | 1,346 | 12.7% |
| (a) validation W32-W36, scored PCs | Driver reinstall tickets (tickets carrying the issue) | 87 | 234 | 37.2% |
| (a) validation W32-W36, scored PCs | Driver reinstall tickets (first issue Driver) | 80 | 225 | 35.6% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | PC-Saturdays scored | 7,556 | 2,873,084 | 0.263% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | distinct PCs scored on at least one Saturday | 776 | 306,853 | 0.253% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | eight-issue tickets, PC scored that Saturday | 323 | 3,570 | 9.05% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | Driver reinstall tickets (carrying), PC scored | 171 | 883 | 19.4% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | eight-issue tickets, any PC | 326 | 4,686 | 6.96% |
| (b) training W22-W31, scored PCs (eligible PC-Saturdays) | Driver reinstall tickets (carrying), any PC | 172 | 969 | 17.8% |
| (c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8) | Driver reinstall tickets (carrying) | 261 | 1,229 | 21.2% |
| (c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8) | eight-issue tickets | 501 | 6,484 | 7.73% |
| (c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8) | share of the PC universe (first-round PCs of the direct scoring, universe.parquet) | 1,394 | 358,733 | 0.389% |
| (c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8) | share of all rows of the device registry (pcs.parquet), for reference | 1,394 | 439,223 | 0.317% |


**Which population gave which numbers.**
- **"0.39% of PCs, 21% of Driver tickets"** (21-Q item 8): weeks 1-15 (W22-W36), tickets of the Sat-Fri windows, **any PC**; Driver tickets 261 of 1,229 = 21.2%; 0.39% = 1,394 PCs of the model out of the **358,733-PC universe** of the direct scoring (`universe.parquet`; against all 439,223 rows of the device registry it is 0.32%).
- **"0.27%, 12.7%, 37%"** (21-Q3 items 5 and 11): **validation W32-W36, whole fleet**: 3,869 of 1,446,092 scored PC-Saturdays (0.27%; 802 of 299,172 distinct PCs, also 0.27%), 171 of the 1,346-ticket base (12.7%), 87 of the 234 Driver tickets of the base (37.2%; 80 of 225 counted by first issue = 35.6%).
- **Training weeks 1-10**: 7,556 of 2,873,084 scored PC-Saturdays = 0.26% (776 of 306,853 PCs, 0.25%); 323 of 3,570 scorable tickets = 9.0% (326 of 4,686 = 7.0% for any PC); Driver 171 of 883 = 19.4% (172 of 969 = 17.8% any PC). Model A's Driver share is **higher in validation (37%) than in training (19%)**, and its share of all tickets is 12.7% against 9.0%.

**Its validation Driver reinstall tickets across fix types.** Tickets carrying Driver on the model, opened 8 Aug to 6 Sep (the knowledge-graph table is cut at 7 Sep): **86**, all with a fix type (21-Q8c counts 89 for the window to 11 Sep, 86 with a type). Top 5 (names are the generic names of the table in item 10):

| fix_type | generic_name | tickets | share |
|---|---|---|---|
| FT25 | Accessibility feature reinstalled | 81 | 94.2% |
| FT15 | Accessibility feature pack ready | 2 | 2.3% |
| FT23 | Headset or audio device | 1 | 1.2% |
| FT17 | Caller closed ticket | 1 | 1.2% |
| FT26 | Monitor or cable reconnected | 1 | 1.2% |


94% are one type, the accessibility-feature reinstall (FT25), 96.5% with FT15; the rest are single tickets.

**Yearly hours on the 0.1 / 0.25 / 1 / 5% lists at the validation rate** (`RECONCILE_V1.md` rule: validation total / 4.857 weeks x 52; 34 validation days). "Without Model A" removes the model's PCs from the list and refills it from the PCs below; the predicted tickets of that line are tickets of other models only:

| list | set | predicted tickets | hours in 34 days [95%] | hours per year (x 52 / 4.857) [95%] |
|---|---|---|---|---|
| 0.1% | all PCs | 71 | 566 [228, 1,048] | 6,059 [2,441, 11,222] |
| 0.1% | without Model A's PCs (list refilled) | 55 | 1,262 [725, 1,923] | 13,508 [7,767, 20,586] |
| 0.25% | all PCs | 145 | 1,370 [842, 2,063] | 14,668 [9,012, 22,082] |
| 0.25% | without Model A's PCs (list refilled) | 103 | 1,550 [985, 2,287] | 16,596 [10,541, 24,483] |
| 1% | all PCs | 341 | 6,039 [4,110, 8,606] | 64,649 [44,003, 92,132] |
| 1% | without Model A's PCs (list refilled) | 210 | 7,972 [5,391, 11,460] | 85,343 [57,718, 122,693] |
| 5% | all PCs | 561 | 19,404 [14,449, 25,331] | 207,739 [154,685, 271,193] |
| 5% | without Model A's PCs (list refilled) | 397 | 19,774 [14,708, 25,757] | 211,703 [157,464, 275,749] |


Without Model A the lists catch **fewer tickets but more hours** at every list size (1%: 210 tickets, 85,343 h a year, against 341 and 64,649 h), because Model A's tickets are very short (the 171 base tickets of the model: mean 0.40 h, median 0.34 h; the other 1,175 base tickets: mean 94.8 h over the 1,137 with a resolved time, median 3.5 h). The hours with all PCs are the "upper bound at the validation rate": they assume the validation weeks repeat for 52 weeks, and 87 of the Driver tickets are the one-model cluster.

## 10. The fix-type table (50 Ward groups)

`reports/reconcile_23r/fix_types_50_groups.csv` (script `r8_fixtypes.py`). Columns: id; short generic name (written for this table: no note text, no language names); category; **training-week notes** = the notes of the training weeks the 50 groups were formed on (Ward linkage on the close-note vectors of the 4,359 training-week notes, `results/kg_v2/fixtypes/chosen.json`), and the notes assigned in all (12,025 notes, tickets of W05-W36 by nearest centre); top issue = the issue with most tickets of the group among the training-week tickets of the 8 issues (first issue; the carrying version is in the CSV). Categories: **dropped (generic)** = the 9 closing phrases and templates removed from the 41 (FT01, FT07, FT17, FT42, FT44, FT47, FT48, FT49, FT50); **note-only** = kept in the 41 but not a fix (FT02, FT33, FT39, FT06, FT38, FT32, FT35, FT12, FT21); **real fix** = the other 32. Counts: dropped 846 / 2,120 notes, note-only 862 / 2,526, real fix 2,651 / 7,379 (training-week / all assigned).

| id | generic name | category | training-week notes (groups formed on) | all assigned notes W05-W36 | top issue |
|---|---|---|---|---|---|
| FT01 | Single closing word | dropped (generic) | 429 | 711 | Slow (52%) |
| FT02 | Short note, no fix described (disk) | note-only (kept, not a fix) | 206 | 536 | Disk (100%) |
| FT03 | Licence or access request fixed | real fix | 138 | 401 | Slow (52%) |
| FT04 | Browser cache or stuck task cleared | real fix | 153 | 486 | Slow (54%) |
| FT05 | Training module or service cleanup | real fix | 110 | 365 | Slow (49%) |
| FT06 | Templated 'problem resolved' note | note-only (kept, not a fix) | 193 | 620 | Driver (66%) |
| FT07 | Survey-feedback template | dropped (generic) | 155 | 474 | Slow (49%) |
| FT08 | Boot or input-device check | real fix | 142 | 454 | Slow (55%) |
| FT09 | Registry or control value set | real fix | 139 | 272 | Driver (59%) |
| FT10 | Disk storage increased | real fix | 142 | 404 | Slow (63%) |
| FT11 | Peripheral or group setting changed | real fix | 108 | 380 | Slow (50%) |
| FT12 | Duplicate ticket confirmation | note-only (kept, not a fix) | 159 | 434 | Slow (42%) |
| FT13 | Charging or power-button procedure | real fix | 124 | 340 | Boot (40%) |
| FT14 | Password or login steps | real fix | 137 | 313 | Driver (36%) |
| FT15 | Accessibility feature pack ready | real fix | 118 | 139 | Driver (60%) |
| FT16 | Disk cleanup for performance | real fix | 121 | 387 | Slow (94%) |
| FT17 | Caller closed ticket | dropped (generic) | 109 | 307 | Slow (27%) |
| FT18 | Web or setting reset | real fix | 117 | 255 | Slow (86%) |
| FT19 | Camera or meeting-app driver | real fix | 77 | 283 | Slow (51%) |
| FT20 | Application launch or version fix | real fix | 79 | 262 | Slow (72%) |
| FT21 | Templated follow-up note (charger) | note-only (kept, not a fix) | 90 | 287 | Slow (55%) |
| FT22 | Office licence or storage account | real fix | 69 | 205 | Slow (70%) |
| FT23 | Headset or audio device | real fix | 73 | 240 | Slow (77%) |
| FT24 | Account lock or password category | real fix | 81 | 211 | Slow (95%) |
| FT25 | Accessibility feature reinstalled | real fix | 66 | 193 | Driver (88%) |
| FT26 | Monitor or cable reconnected | real fix | 65 | 178 | Slow (81%) |
| FT27 | Recovery key or login | real fix | 63 | 115 | Slow (56%) |
| FT28 | Mail or meeting licence | real fix | 55 | 164 | Slow (56%) |
| FT29 | Printer driver or printing | real fix | 60 | 296 | Slow (82%) |
| FT30 | Proxy or policy login | real fix | 67 | 190 | Freezing (37%) |
| FT31 | Faulty charger or cable replaced | real fix | 64 | 169 | Battery (75%) |
| FT32 | Templated 'worked, resolved' note | note-only (kept, not a fix) | 51 | 59 | Driver (75%) |
| FT33 | Short note, no fix described (monitor or drive) | note-only (kept, not a fix) | 47 | 204 | Slow (51%) |
| FT34 | Disconnected task, voice response | real fix | 45 | 131 | Freezing (40%) |
| FT35 | Training-course progress note | note-only (kept, not a fix) | 45 | 157 | Freezing (100%) |
| FT36 | Optimisation or cleanup checker | real fix | 40 | 72 | Slow (100%) |
| FT37 | Application freezing, login fix | real fix | 40 | 130 | Slow (68%) |
| FT38 | Temporary-fix team note | note-only (kept, not a fix) | 36 | 126 | Slow (69%) |
| FT39 | Very short note, no fix described | note-only (kept, not a fix) | 35 | 103 | Disk (100%) |
| FT40 | Configuration change and restart (memory) | real fix | 36 | 103 | Slow (86%) |
| FT41 | Browser proxy prompt | real fix | 33 | 112 | Slow (94%) |
| FT42 | Parent ticket closed | dropped (generic) | 32 | 304 | Driver (58%) |
| FT43 | Registry path change (temporary) | real fix | 29 | 29 | Driver (93%) |
| FT44 | Closure wording ('provided') | dropped (generic) | 31 | 84 | Slow (72%) |
| FT45 | Computer replacement note | real fix | 30 | 68 | Slow (73%) |
| FT46 | Registry export or backup | real fix | 30 | 32 | Driver (70%) |
| FT47 | Contact wording (customer) | dropped (generic) | 24 | 59 | Slow (85%) |
| FT48 | Second single closing word | dropped (generic) | 30 | 91 | Boot (40%) |
| FT49 | Survey template (technician) | dropped (generic) | 19 | 70 | Boot (53%) |
| FT50 | Survey template (feedback) | dropped (generic) | 17 | 20 | Driver (94%) |


**Share of the most common type per issue** (script `r8_fixtypes.py`; `fix_type_top_share_per_issue.csv`). Disk, Driver, Battery, by population:

| population | issue | tickets_with_type | top_type | top_count | top_share | second | second_share | share_FT02_FT33_FT39 |
|---|---|---|---|---|---|---|---|---|
| (a) validation, the 970 tickets with a known 41-type label, first issue | Disk | 121 | FT02 | 83 | 68.6% | FT33 | 9.1% | 78.5% |
| (a) validation, the 970 tickets with a known 41-type label, first issue | Driver | 135 | FT25 | 82 | 60.7% | FT06 | 10.4% | 0.0% |
| (a) validation, the 970 tickets with a known 41-type label, first issue | Battery | 24 | FT31 | 19 | 79.2% | FT12 | 8.3% | 0.0% |
| (b1) training-week notes W22-W31, 50 types, first issue | Disk | 422 | FT02 | 220 | 52.1% | FT10 | 10.7% | 64.9% |
| (b1) training-week notes W22-W31, 50 types, first issue | Driver | 900 | FT06 | 152 | 16.9% | FT01 | 14.1% | 0.1% |
| (b1) training-week notes W22-W31, 50 types, first issue | Battery | 83 | FT31 | 47 | 56.6% | FT07 | 8.4% | 1.2% |
| (b2) training-week notes W22-W31, 41 kept types (generic dropped), first issue | Disk | 385 | FT02 | 220 | 57.1% | FT10 | 11.7% | 71.2% |
| (b2) training-week notes W22-W31, 41 kept types (generic dropped), first issue | Driver | 700 | FT06 | 152 | 21.7% | FT09 | 11.3% | 0.1% |
| (b2) training-week notes W22-W31, 41 kept types (generic dropped), first issue | Battery | 69 | FT31 | 47 | 68.1% | FT21 | 8.7% | 1.4% |
| (c) training + validation W22-W36, 41 kept types, first issue | Disk | 506 | FT02 | 303 | 59.9% | FT10 | 10.9% | 72.9% |
| (c) training + validation W22-W36, 41 kept types, first issue | Driver | 835 | FT06 | 166 | 19.9% | FT25 | 18.9% | 0.1% |
| (c) training + validation W22-W36, 41 kept types, first issue | Battery | 93 | FT31 | 66 | 71.0% | FT21 | 6.5% | 1.1% |
| (d) validation tickets with any type (50 types), first issue | Disk | 145 | FT02 | 83 | 57.2% | FT01 | 9.0% | 65.5% |
| (d) validation tickets with any type (50 types), first issue | Driver | 193 | FT25 | 82 | 42.5% | FT01 | 27.5% | 0.0% |
| (d) validation tickets with any type (50 types), first issue | Battery | 28 | FT31 | 19 | 67.9% | FT12 | 7.1% | 0.0% |
| (b3) training-week notes W22-W31, 41 kept types, tickets CARRYING the issue | Disk | 467 | FT02 | 220 | 47.1% | FT10 | 20.6% | 58.7% |
| (b3) training-week notes W22-W31, 41 kept types, tickets CARRYING the issue | Driver | 753 | FT06 | 152 | 20.2% | FT09 | 11.2% | 0.1% |
| (b3) training-week notes W22-W31, 41 kept types, tickets CARRYING the issue | Battery | 73 | FT31 | 48 | 65.8% | FT21 | 8.2% | 1.4% |
| (b4) training-week notes W22-W31, 50 types, tickets CARRYING the issue | Disk | 510 | FT02 | 220 | 43.1% | FT10 | 18.8% | 53.7% |
| (b4) training-week notes W22-W31, 50 types, tickets CARRYING the issue | Driver | 959 | FT06 | 152 | 15.8% | FT01 | 13.7% | 0.1% |
| (b4) training-week notes W22-W31, 50 types, tickets CARRYING the issue | Battery | 92 | FT31 | 48 | 52.2% | FT07 | 13.0% | 1.1% |


**Which population gave which number.**
- **"51% of Disk (FT02, FT33, FT39)"** and **"46.8% Battery (FT31)"**: all tickets with a close note, **W05-W36**, resolved before 7 Sep, **counted under every issue they carry**, 50 types (`reports/fix_types/fix_types_by_issue.csv`): Disk (FT02 532 + FT39 99 + FT33 81) / 1,390 = 51.2%; Battery FT31 125 / 267 = 46.8%. (Same population: Driver FT06 21.8%, FT02 alone 38.3% of Disk.)
- **"59.9% Disk", "71.0% Battery", "19.9% Driver"** (Driver's top type FT06): **W22-W36, first issue, the 41 kept types, tickets with a known type** (506, 93 and 835 tickets; `EXAMINER_21Q.md` item 6g, `reports/examiner_21q/q6g_top_fix_share_per_issue.csv`; reproduced in the (c) rows above).
- **"27.6% Driver"**: **not reproduced** by any population I tried (first issue or carrying, 41 or 50 types, training / validation / both / all of W05-W36, any denominator). The nearest numbers are Driver FT06 26.6% of the usable types (W05-W36, carrying) and FT01 27.5% of validation tickets with any type (a generic type, not the top one). If you tell me the table it comes from I can look again.
- Validation tickets with a known type (**970**; first issue; 41 types): Disk 121 tickets, FT02 68.6% (the three note-only types 78.5%); Driver 135, FT25 60.7%; Battery 24, FT31 79.2%. Training-week notes (W22-W31): Disk FT02 57.1% (41 types) or 52.1% (50 types); Driver FT06 21.7% / 16.9%; Battery FT31 68.1% / 56.6%.

## 11. Small counts

**a) 1,784 against 1,798.** Confirmed: the gap is the **14 tickets (315.1 h) opened on Saturday 8 Aug**, day 0 of the first list; in the 21-R window (Sun-Sat) a Saturday ticket belongs to the previous list and the first validation Saturday has none. 13 of the 14 have a resolved time (hours 315.1), 13 are scorable. 1,798 - 14 = 1,784. Nothing is added at the end (12 Sep is cut). Files: `reports/examiner_21q/q6e_difference.csv`, `q6e_saturday_tickets.csv`; hours in `small_counts_a_j.json`.

**b) Daily against weekly scoring (207 against 210 of 1,127 at 1%).** The **1,127** = the tickets of the 8 issues opened **9 Aug to 6 Sep (calendar days)** whose PC was scored (21-D base, 97,586 h; `DIRECT_DAILY_V1.md`, `RECONCILE_V1.md` section 2); it drops the tickets of Sat 8 Aug and of 7-11 Sep that the 1,346 base keeps. A ticket is **caught** when an alert of the PC for the ticket's issue (first choice of the 1% fleet list) is open the day the ticket is opened. A **same-day alert** = the alert is open on the day the ticket is opened (0 days of warning): for a daily list any day, for a weekly list only a ticket opened on the list Saturday itself. Weekly A4: 11 of 210 same day = **5.2%** (list Saturdays 15, 22, 29 Aug and 5 Sep fall inside 9 Aug-6 Sep; 8 Aug and 12 Sep do not); daily A4 7-day: 41 of 207 (19.8%). **The 7% elsewhere**: on the sampled-row frame (1,359 tickets, window Sat to Fri, all five list Saturdays including 8 Aug) the weekly fleet list at 1% catches 240 tickets, **17 of them on the list Saturday itself = 7.1%** (22 of 423 = 5.2% at 5%); on the 21-R base the share opened one day after the list is 24 of 341 = 7.0% (`i_caught_by_day.csv`). The difference is the base (which Saturdays and which days count), not the list. Source: `reports/examiner_21q2` item 12, `reports/direct_daily_v1/table2_days_of_warning.csv`.

**c) Inputs dropped, 190.** The rules run in the order of `src/ew/frame_v3b/build.py` (lines 148-168): **constant** (one value or none), **over 90% empty** (training or validation), **source has no value in some of the weeks W16-W36** (also checked: no input value for any row of some Saturday week), then **exact copy of an earlier kept column** (only for columns that passed the first rules). Unique counts in that order (each column counted at its first rule): **constant 46, over 90% empty 49, source missing 21, copies 74 = 190**; "no value for a whole Saturday week" never fires alone (it sits on 13 columns that already have another reason, 0 extra). In the order the owner listed (copies, empty, constant, source) the unique counts are **copies 74, over 90% empty 55, constant 40, source missing 21 = 190** (a column with several reasons goes to the first rule of the order). The raw, non-exclusive counts are 74 / 55 / 46 / 30 = 205 (`EXAMINER_21Q.md` item 6h; `q6h_dropped_by_reason_combination.csv`; `FRAME_V3B_INPUTS.csv`). **Summaries per group** (Table 3.4; ten distinct summaries exist: mean, min, max, std, first, last, delta, slope = trend, cusum, ndays): **CORE (117 kept) 9**: mean, min, max, std, first, last, delta, slope, cusum; **EVENTS (146) 3**: mean, max, last; **NEW (361) 5**: mean, max, last, trend, ndays; PRESENCE (188), PROFILE (63), HISTORY (49) use none (flags, counts and facts). Source: `q6i_summaries_per_group.csv`.

**d) Tables 3.2 and 3.3: resolved tickets only?** Yes. Hours are summed over tickets with a resolved time; the mean is total hours / tickets with a resolved time (e.g. validation 75.5 h = 131,374 h / 1,741; if divided by all 1,798 it would be 73.1 h). A still-open ticket is **counted as a ticket, has no hours, is not in the mean, and is not counted as 0**; the share without a resolved time is shown separately (training 49 of 4,686 = 1.0%, validation 57 of 1,798 = 3.2%; whole period 371 of 15,164 in the 8 issues). `FUNNEL_AND_HOURS.md` definitions; `EXAMINER_21Q.md` items 4 and 6b; `EXAMINER_21Q3.md` item 8a. One difference: `ISSUE_B_TICKET_HOURS` also leaves out unusable resolved times (negative, before 2026, after the pull), 0 tickets in the refreshed population.

**e) PC linking.** The **76.9%** (75.5 to 78.0) is for the **last logged-in user's PC** rule (caller of the ticket -> the unique PC whose last user is that caller on the ticket day). Ground truth: **the existing link, not an independent truth**: the check set is the 83,761 tickets (W05-W36) that the first three rules (full name, short name, serial) already tie to a PC; accuracy = of the 31,422 tickets for which the caller rule gives one PC, the share (24,172) where it is **the same PC as the existing link** (`LINK_V2.md` sections 1-3; `reports/link_v2/`). The 85% bar is a **decision rule fixed in the step's brief** ("adopt only at 85%", applied to the precision, `LINK_V2.md` section 6 item 4); no derivation is saved. Result: last 76.9%, primary user's PC 58.2%, stable variant 81.5%, last and primary agree 75.5%, stable and agree 80.5%; by originating rule full name 76.5%, serial 78.9%, short name 1%. **Accuracy of the four kept linking rules** (full name, short name, serial, name in the text; `DATA_DESCRIPTION_V1.md` 2.2): **not measured against an independent truth** (none exists in the data). The only checks saved are agreement with the caller's last-user PC (step 10c, `USERS_LINK_CHECK.md`, caller = last user of the tied PC: all 71.5%, full name 61.2%, serial 91.4%, short name 0.1%) and the "conflicting links" count (two rules pointing at different PCs: the ticket is dropped). Those are agreement rates, not accuracy; a measured accuracy would need a hand-labelled sample (`docs/reference/hand_check/` holds sheets; I did not open them: they list tickets).

**f) The PC -> unusual-family link count 19,734.** It is the number of UNUSUAL_IN links of **GraphH on Sat 8 Aug** (GraphC has 21,704; `KG_H_V1.md` links table). Formed in `src/ew/compare_v1/kgh.py` lines 83-87: for each of the PC's **two most unusual families** (the two highest percentiles of its 12 family scores on the alert day, against the training distribution of each family; `ew/kg/query.py`, Why.top2) a link PC -> family with weight 1 for every **PC node** of the graph (GraphH has a PC node only when the PC has a ticket resolved before the day), **plus** a link from the PC to the two most unusual families **on the alert Saturday of each of its past tickets** (`fam_state`, weight = the ticket's recency 0.5^(age/90 d)). A link is made only when the family is defined (`(a >= 0) & (b >= 0)`). **A past ticket that predates the readings** (its alert Saturday is before the first day with family scores, 25 May, or the PC had no scored reading that day) has `fam_state = -1` and gets **no link** (read from the code, `Why.top2` returns -1 when the family score is missing, and the link filter drops it; the number of such tickets was not counted); the same holds for a PC with no scored reading on the alert day. That is why the links are fewer than 2 x (PC nodes + past tickets), and why the count grows slowly (19,734 on 8 Aug to 23,076 on 5 Sep, GraphH) as more past tickets enter. Only the total is saved per Saturday, not the split between "now" and "past ticket" links.

**g) Reporting rate.** (`DATA_DESCRIPTION_V1.md` section 1.4 and the reporting table; step 20-D, the saved report only; the script and its daily tables are not re-run here.) Population of **13.1% of PC-days with no row**: the **sample of 50,000 PCs (seed 0)**, all PC-days of the 105 days 25 May to 6 Sep (W22-W36): telemetry rows exist for 86.9% of sample PC-days, so 13.1% have none (PC off or not reporting). **87.0% of PCs reporting on a given day**: the same 50,000 sample PCs, the **typical day** (range 86.0% to 87.6% over the 105 days); 87.0% is the middle of the daily shares and 86.9% is the pooled share, hence the two figures. **95.1% of eligible PCs reporting the day before a Saturday**: among the sample PCs that are **eligible** (7 or more reading days in the 43-day window) on a Saturday, the share with a telemetry row on the Friday, over the 15 Saturdays (range 94.8% to 95.5%); the complement 4.9% is the "eligible PCs with no row the day before" (not 13.1%: eligible PCs report more often by construction).

**h) ROC-AUC 0.868 (sampled rows) against 0.863 (whole fleet, Table 4.10 validation column).** Populations confirmed (`i2_sampled_auc_ap_per_issue.csv`, `i_whole_fleet_auc_ap.csv`; scripts `r2_sampled.py`, `r9_small.py`; `FINAL_V1.md` item 5 prints the 0.863 per issue). **0.868** = the mean over the 8 issues of the weighted ROC-AUC of the **raw score** on the 65,943 sampled validation rows (weights restore the fleet), label = a ticket of the issue in the Sat-Fri window. **0.863** = the same model on the **whole fleet** (1,446,092 PC-Saturdays, no weights), score = the **calibrated chance**, rows where the issue is not already open, label = a ticket of the issue in the Sun-Sat window: 0.8631 (0.8636 if the rows with the issue open are kept). The raw score on the whole fleet is also **0.868** (0.8679, `EXAMINER_21Q.md` q23_raw_auc_per_issue.csv, all rows), so the sample reproduces the whole fleet and the 0.005 gap is the **isotonic calibration** (it turns many different raw scores into the same chance, and ties count half), not the sample or the window.

**i) Average precision of the kept model on validation.** Mean over the 8 issues: **whole fleet 0.0044** (calibrated chance, issue not open, 1,446,092 rows; per issue Slow 0.0094, Freezing 0.0003, Crash 0.0004, Boot 0.0003, Disk 0.0165, Driver 0.0081, Wi-Fi 0.0002, Battery 0.0004; 0.00443 with all rows); **sampled rows 0.0061** (raw score, weighted rows; Slow 0.0106, Freezing 0.0004, Crash 0.0005, Boot 0.0004, Disk 0.0277, Driver 0.0084, Wi-Fi 0.0004, Battery 0.0006). AP depends on the base rate (0.017% to 0.045% of rows) and on the score used, so the two are not comparable; the registry value (0.0061) is the sampled one.

**j) Logistic regression on the sampled rows, right first.** The step-21 logistic regression (setting `C=0.001, class_weight=balanced, elastic net 0.2`, chosen on the training weeks; `COMPARE_V1.md`; calibration W28-W31): named first **742** against **786** for the kept XGBoost = **-44 [-75, -12]** (Figure 4.5's 44), named right in the top 3 1,166 against 1,158 (+8 [-11, +27]). Same 1,359 tickets, same resamples (`small_counts_a_j.json`). (The quick check of `DIRECT_V1.md`, A4 inputs and library defaults, is another run: 658 first against 781.)

**k) Repeat PCs removed, 1% list refilled: -42.** **-42 [-64, -25]** (299 against 341 tickets predicted at 1%; a PC is dropped when the issue the list would name had a ticket of that issue opened or resolved in the 14 days before the Saturday; 966 alerts dropped of 14,460; list refilled from below; base 1,346; 1,000 PC resamples, paired). At 5% -54 [-75, -37]. `EXAMINER_21Q2.md` item 9, `reports/examiner_21q2/q9_lists_with_repeat_pcs_removed.csv`.

**l) The drop in event and crash counts.** From the store (`EXAMINER_21Q2.md` item 11; `reports/examiner_21q2/q11_pull_source_by_week.csv`, `q11b_daily_around_the_switch.csv`): **yes, weeks 1-9 (W22-W30) come from the back-filled history pulls (`fleet_history`) and weeks 10-15 (W31-W36) from the daily whole-fleet pull (`fleet_uniform`) from 27 July (the first day of W31)**. The drop does **not** line up with that boundary: the 90th percentile of app-crash events is 249.5 up to 15 July, 74.5 on 17 July, 12 on 22 July and 2.5 from 23 July; the crash count 240, 53, 11, 3; event total median 12 to 7. The step is on **16-23 July, inside the back-filled period** (weeks 8-9), 4 to 11 days before the source changes; CPU, memory and disk readings have the same median and 90th percentile before and after the switch. So the drop is in the last back-filled weeks, not at the join; its cause is not known. Not re-run here (it needs the daily tables).

**m) Slow issue: where the SHAP mass sits.** (`slow_shap_mass.csv`; saved TreeSHAP of the weekly A4 boosters, `results/explain_v1/why_direct.parquet`; population: the **7,724 Slow alerts of the 1% list** over the five Saturdays; 140 of the 1,359 validation tickets are Slow tickets whose PC is on the 1% list: same picture.) Mass = the sum over alerts of the positive pushes of each input group (a group's push = the sum of its inputs' pushes in log-odds), as a share of the positive total:

| group | share of positive push, Slow alerts on the 1% list | 5% list |
|---|---|---|
| PC profile + ticket history | **33.5%** (history 27.8%, profile 5.7%) | 21.2% |
| installed software and drivers (presence) | 22.2% | 27.3% |
| **readings** (12 reading families) | **44.3%** | 51.4% |

With absolute pushes the split is 33.4% / 21.2% / 45.5%. So for Slow on the 1% list about one third of the mass is profile and history, 22% installed software, 44% readings; it is **not** "history against readings = nearly all history". The statement in `EXPLAIN_V1.md` ("Slow: PRESENCE 64%, HISTORY 27%, readings 0%") counts something else: the **share of alerts whose single largest group is that group** (5% list), which is dominated by whichever group has one big input.

**n) Ranker wider search (Table A.2).** Ran on **GraphC** (the compare_v1 graph: PC, support-team and hardware-model nodes present for the whole period, not only when a ticket had been resolved before the day; `FROZEN_SETUP_ALGO_WIDE_V1.md` Part 3: "the current is the step-21 ranker: 524 of 970 fix types and 983 of 1,305 teams"). The kept ranker of Table C.4 (534 / 978) is **GraphH** (history-only graph, LTRH; 21-L). Same code, same settings (they were not re-tuned), same 970 and 1,305 tickets; only the graph differs, and with it the ranker is retrained on the training queries (new PageRank inputs). Paired GraphC -> GraphH (`reports/kg_final/table_4_5_new_minus_old.csv`): walk alone **0 / 0** (501 / 946 in both); ranker fix type **+10 tickets (+1.0 point [-0.4, +2.5])**, team **-5 tickets (-0.4 [-1.1, +0.4])**. So 524 / 983 and 534 / 978 are the same method on two graphs, differing by retraining noise (one seed); the owner's "current walk" 524 / 983 is the GraphC **ranker**, not the walk alone (the walk alone is 501 / 946).

## What I did not do or could not answer

- **Table numbers**: the thesis text is outside the repository; Table 4.5's "three gains" (item 5), the 1,162 row (item 2d) and the thesis row for §4.6 are given as the candidates in the saved files; say which row is meant.
- **"27.6% Driver"** (item 10): not reproduced.
- **Accuracy of the four kept linking rules** (item 11e): no independent truth is saved; only agreement rates; a measured accuracy needs a hand-labelled sample.
- Item 11g and 11l are quoted from the saved 20-D and 21-Q2 reports; the daily tables were not re-read (22-W was running).
- The ranker numbers use the 530 alert queries a ticket follows (not all 72,305 alerts), as 21-Q3.

## 12. Dashboard re-render (after items 1-9)

Code: `src/dashboard/build_v5.py` (new; `build.py`, `build_v2`-`build_v4` unchanged). Output: `reports/reconcile_23r/dashboard_v5/` (`Main_v5.html`, `PC_v5.html`, `Results_v5.html`, the alert CSVs, `pc_example_v5.json`); screenshots **`reports/reconcile_23r/dashboard_main_v5.png`, `dashboard_pc_v5.png`, `dashboard_results_v5.png`** (the old screenshots in `reports/dashboard/` are kept). The daily tables were read for the first 15 alerts of the 1% list only (a few PCs, after 22-W's scoring step had been left running by the owner's instruction to proceed).

- **a) Language names.** All 50 fix-type names were rewritten (table in item 10: for example the two accessibility types are "Accessibility feature reinstalled" and "Accessibility feature pack ready"; the three short-note types are "Short note, no fix described (...)"). The reasons of the note-only types and the "how this list is made" text were reworded ("short notes that describe no fix", "training-course notes"). The build refuses to run if any label matches a language word, and a scan of every output page and CSV finds none.
- **b) Same fix logic on both pages.** Main and PC both show the saved LTRH ranker (history-only graph) with the 9 note-only types skipped: the Main page shows the first real fix in the ranker's order with its place in brackets; the PC page shows the first three real fixes in that order and the ranker's top three teams. The old PC pages (B3 / B2 logic) are not part of this render.
- **c) New example PC.** Rule: walk the 1% list of the last validation Saturday (2,890 alerts, highest chance first) and take the first alert whose PC had no ticket of the same issue (of the 8) opened or resolved in the 14 days before the Saturday, and whose three main reasons include a daily reading with a clear change over its 43 days (`build.clear_change`: 5 or more days in a row at twice the 43-day median, or a steady rise of 10 or more days). Result: 15 alerts examined; 11 skipped for a same-issue ticket in the 14 days, 2 for having no daily reading among the reasons; the 15th (list position 14, on the 1% list) passes. **Issue: Driver reinstall (chance 100%, the top step of the calibration). Reading: problem events per day (all kinds), second reason, "fewest problem events on any day" 39.5 against a peak of 249.5 on the chart.** The ranker's fixes: "Accessibility feature pack ready", "Accessibility feature reinstalled", "Headset or audio device" (places 1, 2, 3 of the ranker order); teams E, GI, C (masked letters). PC name not reported.
- **d) Axis and peak.** The chart marks the peak of the plotted series (red ring and value); a percentage reading is drawn on 0-100 with ticks 0/25/50/75/100 (tested on a synthetic series; **the chosen reading is a count, not a percentage, so the 0-100 rule was not exercised on the real page**). The reason tile says "fewest problem events on any day: 39.5" (the saved statistic of that reason, a lowest-day input) and now also "highest day on the chart: 249.5", the same peak as the chart. The saved reason value (39.5) is the lowest day, not the peak, so the two figures in the tile are different statistics of the same series; the peak in tile and chart are both 249.5.
- **e) Yearly-hours tile.** The Results tile reads "Upper bound at the validation rate (the five validation weeks repeated for 52 weeks)"; the Main page tile reads "a week; upper bound at the validation rate, about 64,650 h a year".
