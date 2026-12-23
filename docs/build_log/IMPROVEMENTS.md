# IMPROVEMENTS: the switchable improvements of the early-warning pipeline (improve_v2, step 22b)

Company data only. No PC names, serial numbers, user names, ticket numbers or ticket text are in this file. Written 1 Nov 2026. Results: `reports/improve_v2/`, `docs/build_log/IMPROVE_V2.md`. Switch file: `configs/improvements.yaml`.

## How the switches work

- One module per improvement in `src/ew/improve/` (`i1_triage.py` ... `i7_fixed_measure.py`), each with a class `Improvement` that implements only the hooks it needs (`filter_train`, `wrap_classifier`, `score`, `calibrate`, `build_lists`, `extra`; see `src/ew/improve/base.py`). The pipeline (`src/ew/improve/pipeline.py`) runs the stages in a fixed order: filter the training rows, fit the 8 per-issue classifiers, make the chance matrices, calibrate, build the lists (main list = per-issue budgets, reference = fleet list), measure. An improvement that is off is not even imported.
- `configs/improvements.yaml`: one entry per improvement with `enabled: true/false` and its `settings`. All entries are `false` by default in the code base; the file as delivered has the winners on (see the end of this file).
- Command line override for one run: `python -m ew.run --experiment improve_v2_base --improve I2=on,I5=on` (a named setting variant: `--improve I5@driver_w26_31=on`).
- The base pipeline code was not edited except for the two call points that read the switches: the `--improve` argument in `src/ew/run.py` and the `improve_v2_` dispatch in `src/ew/direct/run.py` (the same kind of dispatch the other contests use).
- **Switches-off check (done first):** with every improvement off, a full refit through the new pipeline gives BASE's validation raw chances, out-of-fold chances, calibrated chances, the fleet list and the per-issue list (every ticket-level vector at 0.25%, 1%, 5%, and the top-3 / top-1 naming) and the step-21 learned ranker's output for fix type and team (refit from its saved inputs) with a **maximum difference of 0 over 14 outputs** (`reports/improve_v2/check_switches_off.csv`, `python -m ew.improve check`). The reference arrays do not come from the new code: they are the registered step-16 scores, the improve_v1 calibration, the improve_v1 `flagged_fraction` and L3 code, and the saved step-21 ranker scores. With the delivered file (I1 and I7 on) the list vectors and the calibrated chances are also identical to BASE (maximum difference 0), because those two do not change the alerts.
- **Removing an improvement later:** set `enabled: false` in `configs/improvements.yaml`, or delete its module `src/ew/improve/<module>.py` and its entry in the YAML. Nothing else changes: no other module imports another improvement, and the registry rows and result folders of a removed improvement stay as the record.

## BASE for this round

Direct A4 (the step-16 XGBoost, 924 inputs, seed 0), weekly Saturday list, 7-day label, isotonic calibration on the out-of-fold scores of W28-W31; **main list = per-issue budgets** (the improve_v1 L3 rule: the budget of each issue is set from the training-week yield; 118 / 264 / 462 tickets at 0.25% / 1% / 5%), **reference = the fleet list** (one issue per PC; 123 / 240 / 423); fix type and team from the step-21 learned ranker with PageRank. Validation W32-W36 (1,798 tickets, 1,359 scorable). Intervals: 1,000 resamples of PCs, paired against BASE. Settings of an improvement are chosen on the training weeks only.

**Seed noise, measured again here (I6 has 5 seeds).** On the main list the four other seeds move BASE by top 3: -13 to +7; 1%: -20 to +13; 5%: +19 to +32 (all four above seed 0). On the fleet list: top 3 -13 to +7; 1% +5 to +17; 5% +15 to +24 (the 21b numbers for two seeds were -10 to +7, +5 to +17, +18 to +21). Seed 0, the registered BASE, is a low draw at the 5% list: the five seeds give 462, 489, 494, 488, 481 tickets (mean 483).

**Decision rule** (`src/ew/improve/decide.py`): keep an improvement when, on the main list, at least one of top-3 named, caught at 1%, caught at 5% gains more than the largest single-seed shift on that measure (main list: +7, +13, +32) and its paired interval is above zero, and no main measure loses outside the noise with an interval below zero. I1 (a stage) is kept when its gain over the step-21 ranker has an interval above zero; I7 (a report) is kept as a report.

## I1 triage at ticket time (stage; switch `I1`; module `i1_triage.py` with `i1_data.py`)

**What it does.** When a ticket is opened, predict its support team and fix type from what is known at opening: short description + description text, the PC's profile (hardware model, chassis), its readings in the 7 days before opening, and its past tickets. Not used, because the store holds one final record per ticket and cannot tell which fields were set at opening: assignment group, resolution, close notes, close code, cause, category, subcategory, priority, impact, urgency, contact type, configuration item, and any field updated after opening. The description itself could have been edited after opening; the store cannot tell, so that residual risk is stated. Models, chosen on the training weeks (5 folds by week over W22-W31, fitting on all other tickets opened up to W31 and resolved before 8 Aug): (a) TF-IDF (1-2 grams, 150,000 terms) + logistic regression (SGD, log loss); (b) MiniLM sentence vectors of the opening text + logistic regression; (c) LightGBM LambdaRank over the 25 best candidate labels of (a) and (b) with the text scores, the label's training share, the PC's own last label, the label's share for the PC's hardware model, the readings, the PC's recent tickets and, for the 8-issue tickets, the step-21 ranker's score (out-of-fold in training). Targets: team = the ticket's assignment group, one of the 205 teams of the step-21 target; fix type = the step-21 41 types (stored for the 8-issue tickets; for the other P tickets the nearest centroid of the step-19e types to the close-note vector, an outcome label that is never an input).
**Switch.** `I1`. **Files.** `src/ew/improve/i1_data.py`, `i1_triage.py`; `results/improve_v2/i1/` (tickets table without text, scores); tables `reports/improve_v2/i1_*.csv`.
**Result (validation W32-W36).** Chosen on the training weeks: the stack (c) for both targets (cv hit@3 on the 8-issue tickets: team 0.925 stack, 0.901 TF-IDF, 0.886 MiniLM; fix 0.779, 0.769, 0.753). On the 8-issue tickets of the step-21 comparison: team hit@1 / hit@3 0.828 / 0.919 against the ranker's 0.559 / 0.753 (hit@3 +0.166 [+0.144, +0.190]); fix type 0.601 / 0.820 against 0.345 / 0.540 (hit@3 +0.279 [+0.243, +0.317]). On all P tickets: team 0.806 / 0.920; fix 0.601 / 0.843. Tickets routed right first time (team): 1,081 of 1,305 (35,651 of 47,056 hours) against 729 (22,359 h). Leakage checks (`i1_leakage_checks.csv`): the results hold on the 94% of tickets whose text has no resolution-phase word and on the 97% whose text is not a copy of a training text.
**Keep or drop.** **Keep** (stage; does not change the alert lists).

## I2 cleaner healthy examples (model; switch `I2`; module `i2_clean_healthy.py`)

**What it does.** Drops from the healthy training rows any PC-week whose caller-matched user (the step-20 last-user rule, a unique PC that day) raised an UNLINKED 8-issue ticket in that row's label window. Training only; validation labels unchanged.
**Switch.** `I2`. **Files.** `src/ew/improve/i2_clean_healthy.py` (reads `results/link_v2/links/extras.parquet`).
**Result.** 35,557 unlinked 8-issue tickets have a unique last-user PC; 148 of 68,220 healthy training rows (0.22%) matched and were dropped (71,483 rows left). Main list against BASE: top 3 +2 [-12, +16]; 1% +1 [-15, +16]; 5% +13 [-3, +30] (noise: +7, +13, +32). Fleet list: 1% +19 [0, +39], 5% +8 [-14, +30].
**Keep or drop.** **Drop**: too few rows change, and no measure gains more than the noise.

## I3 any-ticket first, then the issue (model; switch `I3`; module `i3_any_then_issue.py`)

**What it does.** Model 1: XGBoost (step-16 setting) for "any of the 8 issues". Model 2: the issue given a ticket, chosen on the training weeks between the renormalised BASE chances (share of the training cases whose issue is in the top 3: 0.833) and a multiclass XGBoost on the case rows (0.852, chosen). Chance of issue k = P(any) x P(k | ticket), calibrated as BASE.
**Switch.** `I3`. **Files.** `src/ew/improve/i3_any_then_issue.py`.
**Result.** Main list: top 3 +3 [-15, +22]; 1% **-46 [-75, -19]**; 5% -9 [-37, +18]. The small issues do not reach the lists in a useful way: at 5% Freezing 2, Crash 1, Boot 1, Wi-Fi 2, Battery 1 tickets (BASE 0, 0, 0, 3, 0), and Slow drops from 320 to 264 at 5%.
**Keep or drop.** **Drop**: loses at 1% outside the noise.

## I4 low-reading PCs (model; switch `I4`; module `i4_low_reading.py`)

**What it does.** A profile + history model (A1 + A2 inputs plus three coverage inputs: reading days in the window, days since the last and since the first reading) for PC-weeks of registry PCs seen before the Saturday with 0-6 reading days; they compete with BASE's PCs for the same list places on calibrated chance (budgets are shares of BASE's eligible PCs, so the number of alerts is BASE's).
**Switch.** `I4`. **Files.** `src/ew/improve/i4_low_reading.py`; `results/improve_v2/i4/`.
**Result.** Of the 439 validation tickets with no BASE row: **373 (85%) are on PCs outside the registry population** (301 Mac, 58 virtual machine, 9 retired Mac, 4 not Windows, 1 other chassis), 8 are PCs first seen after the alert Saturday or never, and only **58 (13%)** are PCs that low-reading PCs could cover. The low model (144 training / 54 validation case rows) names those 58 tickets in its top 3 for 45 (named tickets enter "top 3" only because they now have a row). Alerts: main list 1% +0 [0, 0] and 5% -2 [-14, +9] over all tickets; among the 58: 0 caught at 1%, 12 at 5% (6 to 19); the 12 gained take places from BASE's PCs. Fleet list: 5% +12 [+2, +23].
**Keep or drop.** **Drop** (decided on alerts caught: the top-3 gain only comes from the larger set of scorable tickets).

## I5 calibration weeks per issue (model; switch `I5`; module `i5_calibration.py`)

**What it does.** `per_issue_cv` picks the number of last training weeks (2, 4, 6, 8, 10) used by the isotonic calibration of each issue by forward chaining on the training weeks (log loss on W28-W31, calibrating on the weeks before); variant `driver_w26_31` uses W26-W31 for Driver only (the 21b observation came from the validation weeks, so it is not a training-week choice).
**Switch.** `I5` or `I5@driver_w26_31`. **Files.** `src/ew/improve/i5_calibration.py`.
**Result.** The training weeks pick Slow W28-W31, Freezing W24-W31, Crash W24-W31, Boot W22-W31, Disk W30-W31, Driver W26-W31, Wi-Fi W30-W31, Battery W28-W31 (so Driver W26-W31 is also the training-week choice). The per-issue lists rank inside one issue, so a change of calibration moves the main list only through ties and through the budgets: main list top 3 -10 [-23, +4] / -3 [-10, +4], 1% -1 / 0, 5% -5 / -1. The fleet list (which compares issues) moves a little: 1% +14 [-2, +30] / +8 [-3, +19], 5% +4 / +2.
**Keep or drop.** **Drop**: no gain outside the noise on the main list.

## I6 seed averaging (model; switch `I6`; module `i6_seed_average.py`)

**What it does.** Average the raw chances (validation and out-of-fold) of 5 XGBoost seeds (0-4) per issue before calibration (seeds 1 and 2 are the improve_v1 noise refits, put in the fit cache; seeds 3 and 4 were fitted here, 5 min each).
**Switch.** `I6`. **Files.** `src/ew/improve/i6_seed_average.py`; table `results/improve_v2/runs/I6/i6_single_seeds_and_average.csv`.
**Result.** Single seeds, main list top 3 / 1% / 5%: seed 0 1,158 / 264 / 462; seed 1 1,148 / 244 / 489; seed 2 1,165 / 270 / 494; seed 3 1,157 / 267 / 488; seed 4 1,145 / 277 / 481. Average of 5: 1,164 / 268 / 486, i.e. against seed 0: +6 [-7, +19], +4 [-10, +17], **+24 [+9, +41]**; against the mean of the five single seeds (1,155 / 264 / 483) it is +9, +4, +3. The 5% gain over seed 0 is mostly seed 0 being a low draw. Fleet list against seed 0: 1% +23 [+9, +38], 5% +24 [+6, +42].
**Keep or drop.** **Drop** under the rule (inside the main-list noise of +32 at 5%; five times the fit time for about +3 tickets over the average single seed). Against the 21b noise numbers (fleet list, 5% +18 to +21, 1% +5 to +17) the fleet-list gains are just outside; if that yardstick is preferred, the switch is ready (`I6=on`). The plain finding for step 22: BASE's registered seed is about 20 tickets below the seed mean at 5%.

## I7 problems-fixed measure (report; switch `I7`; module `i7_fixed_measure.py`)

**What it does.** For the automatic tier and the per-issue lists, counts the PCs with a confirmed current problem in the 7 days after the Saturday, whether or not a ticket followed. Problems: disk used 95% or more on a day (free space under 5%); a driver error (Windows events 4101, 10110, 10111; about 1% of PCs a week; events 219 and 7026 are on 42% and 29% of PCs a week and are shown apart, not counted); an unclean shutdown (event 41). Complete weeks W32-W35 only (readings stop on 6 Sep). Fleet-weighted PC counts per week.
**Switch.** `I7`. **Files.** `src/ew/improve/i7_fixed_measure.py`; table `results/improve_v2/runs/I7/i7_problems_fixed.csv`.
**Result.** In the final message and `IMPROVE_V2.md`. Keep as a report beside tickets caught.

## I8 one model and one list for all PCs (model; switch `I8`; package `src/ew/improve/i8_mac/`, class in `improvement.py`; steps 22c `mac_v1` and 22d `allpc_v1`)

**What it does (mode `all_pcs`, the delivered one).** Stage 1 scores every PC users work on with ONE input builder (an input a PC type does not report is missing, not imputed; the PC type is one more input), ONE XGBoost per issue trained on all PCs together (W22-W31), ONE isotonic calibration on all PCs together (W28-W31) and ONE weekly list ranking all PCs by calibrated chance with the per-issue budgets of 21b (a share of ALL eligible PCs); no platform split, no platform quota. Variants: `P1` = Windows + Macs, `P2` = + virtual machines (delivered). With `I8` on, `score` / `calibrate` / `build_lists` give the Windows pipeline the Windows rows of the all-PC model and list, and the all-PC totals and the breakdown by PC type go to the run notes (`i8_all_pc_list`). Mode `mac_combined` is the step-22c combined list with a separate Mac model (kept for reference; it found no gain).
**Switch.** `I8` (`enabled: true`; `settings: {mode: all_pcs, variant: P2}`); off for one run: `python -m ew.run --experiment improve_v2_base --improve I8=off`. **Files.** `src/ew/improve/i8_mac/` (`allpc_frame.py` the unified input builder, `allpc_world.py`, `allpc_run.py`, `allpc_report.py`); results `results/allpc_v1/`, `reports/allpc_v1/`; build logs `ALLPC_V1.md`, `MAC_V1.md`; `docs/ARCHITECTURE.md`.
**I8-off check (done first, both steps).** With I8 present and off every Windows output equals BASE (maximum difference 0 over 14 outputs, `reports/allpc_v1/check_i8_off.csv`); P0 run through the all-PC machinery equals BASE's ticket vectors exactly.
**Result (validation W32-W36, Windows tickets inside the all-PC list, tickets named in the top 3 / caught at 1% / at 5%).** BASE 1,158 / 264 / 462 (five seeds 1,145-1,165 / 244-277 / 462-494); P1 1,164 / 277 / 492 (five seeds 1,152-1,167 / 277-290 / 484-497); P2 1,165 / 290 / 491. Paired against BASE: P1 +6 [-10, +21], +13 [-8, +34], +30 [+10, +50]; P2 +7 [-7, +21], +26 [+7, +45], +29 [+9, +50]; at the same alert count as BASE: P1 +6, +4, +6; P2 +7, -13, +11 (all intervals contain zero). All PCs of P2: 1,673 scorable tickets, top 3 1,386, caught 134 / 291 / 497 at 0.25% / 1% / 5%.
**Keep or drop.** **Keep (on, P2)** under the rule: the Windows tickets inside the design do not drop beyond the seed spread, whatever the Mac gain (the system covers all PCs; a PC with a weak signal is ranked low, not excluded). Step 22c (separate Mac model, platform split) found no gain and stays a finding about signal, not a design.

## The delivered `configs/improvements.yaml`

| improvement | main measure | gain against BASE [95% interval] | keep or drop | reason |
|---|---|---|---|---|
| I1 triage at ticket time | team / fix-type hit@3 on the 8-issue tickets | team +0.166 [+0.144, +0.190]; fix +0.279 [+0.243, +0.317] | **keep (on)** | large gain, stage after the alerts, no change to the lists; residual risk: the description could have been edited after opening |
| I2 cleaner healthy examples | caught at 1% / 5% (main list) | +1 [-15, +16] / +13 [-3, +30] | drop (off) | 148 rows change; inside the noise |
| I3 any-ticket first | caught at 1% / top 3 | -46 [-75, -19] / +3 [-15, +22] | drop (off) | loses at 1% |
| I4 low-reading PCs | caught at 1% / 5% | 0 [0, 0] / -2 [-14, +9] | drop (off) | 85% of the uncovered tickets are on PCs outside the fleet; the 58 coverable ones displace BASE's alerts |
| I5 calibration weeks | top 3 / 1% / 5% | -10 [-23, +4] / -1 / -5 | drop (off) | per-issue lists do not depend on the calibration |
| I6 seed averaging | caught at 5% | +24 [+9, +41] vs seed 0; +3 vs the seed mean | drop (off) | inside the main-list seed noise (+32); seed 0 is a low draw |
| I7 problems-fixed measure | report | n/a | **keep (on)** | adds a table, no model change |
| I8 one model and one list for all PCs | Windows tickets inside the all-PC list: top 3 / 1% / 5% | P2 +7 [-7, +21] / +26 [+7, +45] / +29 [+9, +50] (P1 +6 / +13 / +30); same alerts +7 / -13 / +11 | **keep (on, P2)** | no Windows drop beyond the seed spread; 1,673 tickets covered instead of 1,359; Mac and VM tickets ranked by their own signal |
