# explain_v1: per-issue results against base rates, and a "why" for every direct alert (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/explain_v1/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls (off VPN); one heavy process at a time; free disk never under 31 GB (floor 20 GB). I did not open, list, count or copy anything in `.secrets/` (the project's key function reads its salt when tickets are matched).

Companions: `DIRECT_V1.md`, `MIXED_V2.md`, `KG_V1.md`, `ISSUE_B2_INPUTS_PLAIN.csv` (the plain meaning of every input), `ALGORITHMS.md/.csv` (rows "... (explain_v1)"), `reports/explain_v1/*.csv` and `tables.md` (every table), `configs/contests/explain_v1.yaml`, `configs/experiments/explain_v1_{part1_direct,part1_mixed,why_direct}.yaml`, `configs/algorithms.yaml` (part `explainer`), `results/runs/index.csv` (3 new rows), `results/explain_v1/why_direct.parquet`.

Setup: frame_v3b; train W22-W31, validation W32-W36; the recommended alert setup (weekly Saturday, one fleet list, 7-day window, calibration on W28-W31); direct = XGBoost A4 (step-16 setting); mixed = mixed_v2 F3 Saturday list without triggers. Hours = resolved minus opened, summed, no cap; a ticket with no resolved time is a ticket with no hours. Intervals: 95%, 1,000 resamples of PCs (paired for differences and lifts).

## 1. Answer in short

**Part 1: where the model adds over the rules (direct, top 3, tickets named minus the best of rules a, b, c; interval from 1,000 paired resamples).**
- The 85% figure (1,158 of 1,359) is carried by Slow: 637 of the 1,359 scorable tickets (47%) are Slow, and every rule names 99.4% of them (rule a: Slow, Driver and Wi-Fi are the three most common training issues). On Slow the model is at 99.2%: lift 1.00 over rules a and b, 2.35 over random. Outside Slow (722 tickets) the model names 526 (72.9%) against 281 (38.9%) for rule a, 358 (49.6%) for rule b and 272 (37.7%) for random 3 of 8; the mixed list names 507 (70.2%).
- **Adds** (interval above zero): Freezing +36.9 (+26.2 to +49.0; 74% against 38% for the best rule), Crash +21.7 (+12.7 to +31.0; 67% against 38%), Boot +8.8 (+0.6 to +18.2; 48% against 37%), Disk +72.0 (+55.0 to +87.0; 84% against 40%). **Nothing:** Slow (-1, -3 to 0) and Battery (+4.2, -0.2 to +8.9; 21 tickets). **Worse than a rule:** Wi-Fi -45 (-59 to -32; 19% against 98% of rule a) and Driver reinstall -23 (-34 to -14; 90% against 100% of rule a): in the training weeks those two issues were so common that "always name Slow, Driver, Wi-Fi" names almost all of their tickets.
- In the top 1 the model adds for Freezing (+25.3), Disk (+60.0) and Driver (+58.0, over rule b; rule a never names it first) and is behind the rules for Slow (-113), Crash (-6.7), Boot (-8.4), Wi-Fi (-7.0) and Battery (-2.5).
- Mixed (F3 list): the same pattern with a little less: adds for Freezing (+40.9), Crash (+11.7), Boot (+15.8), Disk (+65.0); worse for Wi-Fi (-49.0), Driver (-21.0) and Battery (-6.8).
- **Mean hours per ticket** (without the 15 bulk-closed Freezing tickets): Freezing 287 (129), Crash 214, Wi-Fi 85, Boot 83, Disk 59, Slow 56, Battery 38, Driver 25. So the model adds on the issues that cost the most hours (Freezing, Crash, Boot) and adds nothing or less on Wi-Fi, where the hours are third highest and rule a names 98% of the tickets, and on Slow and Driver, which are cheap and common.
- **Early warning per issue** (watchlist of 1% of the PCs, direct): lift over random PCs Disk 60.7 (61% of its tickets), Battery 50.0 (12 of 24 tickets; under 30 tickets), Driver 42.7 (43%), Slow 31.9 (32%), Wi-Fi 12.9 (13%), Crash 12.3 (12%), Freezing 7.8 (8%), Boot 5.3 (5%). ROC-AUC per issue: Driver 0.936, Battery 0.934, Disk 0.910, Slow 0.900, Wi-Fi 0.868, Boot 0.849, Crash 0.833, Freezing 0.716.

**Part 2: the reasons.** TreeSHAP of the weekly A4 models (the ones that produced the fleet lists) for 72,305 alerts of the 5% list (the 1% list is inside it) and for the PCs of the 1,359 scorable tickets: 73,664 explained rows; the calibrated score recomputed from the explained inputs equals the saved fleet-list score (median difference 0, largest 3.0e-4, none over 0.001).
- **Top reason group (largest summed push), 5% list:** Slow (42,413 alerts): PRESENCE 64% (which common apps and drivers are installed), HISTORY 27%, App crashes 8%, Restarts 1%; readings of CPU or memory: 0%. Disk (14,679): Disk space 97%. Driver reinstall (12,819): PRESENCE 58%, Orion events and Windows system log 20%, HISTORY 9%, Driver errors 8%, PROFILE 3%. Boot (1,129): Orion events and system log 53%, PRESENCE 44%. Freezing (367): Restarts and uptime 37%, HISTORY 36%, Network 25%, Graphics 2%. Battery (888): Network 66% (adapter counts: a laptop proxy), PROFILE 34%. Wi-Fi (10 alerts): PROFILE 90%. Crash: no alert reaches the list. Overall: PRESENCE 49%, Disk space 20%, HISTORY 18%, App crashes 5%, Orion events 4%. On the scorable tickets' PCs (all issues): PRESENCE 41%, HISTORY 16%, Disk space 9%; for Freezing the reasons are Graphics card 32%, Disk health 21%, Restarts 18%.
- **"Why" match rate** (caught tickets whose top-3 reasons include a family related to the ticket's issue, mapping of step 18): **33% (69 of 210) at 1% and 29% (97 of 338) at 5%**, against 28% and 30% if 3 of the 15 groups were drawn at random, 34% and 23% over all alerts of the same issues, and 30% for the mixed "why" (top 2 families: 56 of 188 and 93 of 309). By issue: Disk 100% (67 of 67; 93 of 93) because the disk-space group is its top reason; Slow 0% (0 of 104; 0 of 191) because Slow's related families (CPU, memory) never appear among the reasons; Driver 5% (2 of 39) and 7% (4 of 54). **So the direct reason is no more often about the ticket's own readings than chance, except for Disk space;** for Slow and Driver reinstall it mostly says which PC this is (installed software, ticket history).
- The five examples are in section 8. The reasons of every alert are saved in `results/explain_v1/why_direct.parquet` (73,664 rows: source (alert or ticket), day, salted PC key, issue, score, the 3 reasons with input name, plain meaning, group, push, value, fleet value, the push of each of the 15 groups, the top group) for the dashboard and the KG.

## 2. Part 1: what was measured

Validation tickets: 1,359 scorable (108,181 hours; 1,344 without the 15 bulk-closed Freezing tickets) under their first issue (as in earlier steps). **Naming:** tickets named in the top 3 and top 1 per issue by the model (direct: the registered `direct_v1_A4` scores with the isotonic function refitted on W28-W31; mixed: `mixed_v2_F3`), against rule a (the 3 most common training issues for every PC), rule b (the PC's own last 3 issues, then the training order) and rule c (3 issues of 8 at random: the expected hits over 300 random score matrices, the issues a PC has open removed as for every method; the one random draw used in earlier steps is also shown). Lift = model / rule, with the paired interval; where a rule names no ticket the lift is "rule names none" and the difference in tickets is the figure. **Early warning:** per issue a watchlist of the top 0.5% and 1% of the eligible PCs each Saturday by that issue's calibrated score (PCs with the issue open left out), on the frame sample (weights restore the fleet); share of the issue's tickets caught, lift over random PCs (caught / (share x tickets)), tickets per 1,000 alerts (alerts = the PCs on the lists over the five Saturdays), hours. **ROC-AUC and average precision** per issue (raw scores; average precision depends on the frame sampling, compare methods within an issue). **Summary** sorted by mean hours per ticket with the verdict: "adds" if the model minus the best of the three rules has an interval above zero, "nothing" if it contains zero, "worse" if below.

## 3. Part 2: what was done

**Model and rows.** The weekly A4 boosters of direct_daily_v1 (one XGBoost per issue, the step-16 setting, median imputer; saved in `results/direct_daily_v1/models/weekly_A4`): the models behind the weekly fleet lists. Alerts: the weekly A4 list at 5% of the scorable PCs each Saturday (72,305 alerts over the five Saturdays; the 1% list of 14,460 alerts is inside it) for the alert's issue (the highest calibrated score among the issues not open); and the PC of every scorable validation ticket on its Saturday for the ticket's first issue (1,359). Inputs are built for these (PC, Saturday) pairs by the code of the daily scoring (`ew.direct_daily.features`), as for the lists.

**Reasons.** `explainer.tree_shap` (XGBoost `pred_contribs`, exact TreeSHAP): the contribution of each of the 924 inputs to the log-odds of the issue; a positive value pushes the score up. The reasons of an alert are the 3 inputs with the largest positive push; each is shown with its plain meaning (`ISSUE_B2_INPUTS_PLAIN.csv`; one input, "has a battery reading", was added by hand), the PC's value, and the fleet value of that Saturday (the weighted median of the frame validation sample; for yes/no inputs the share of PCs that have it). The 924 inputs are in 15 groups: the 12 reading families of `configs/mixed_families.yaml` (the family of the source column of each summary input; the app change counts go to App crashes and app performance, the driver change counts to Driver errors and driver changes), PROFILE (63), PRESENCE (188) and HISTORY (49). A group's push is the sum of the pushes of its inputs; the top reason group is the group with the largest push (the group of the single largest input is also reported).

**Match.** A caught ticket (210 at 1%, 338 at 5%) matches when one of the groups of its alert's top-3 reasons is a family related to the ticket's issue (Slow and Freezing: CPU and kernel, Memory; Crash and Boot: Restarts and uptime, Orion events and Windows system log; Disk: Disk space; Driver reinstall: Driver errors and driver changes; Wi-Fi: Network; Battery: Battery). Reference values: (i) 3 of the 15 groups drawn at random; (ii) the same measure over all alerts of the issue, caught or not; (iii) the mixed "why" of step 18 (top 2 of 12 families); (iv) the direct reasons restricted to their top 2 reading families.

## 4. Choices of this step (the brief left them open)

1. The reasons explain the weekly A4 models of the fleet lists (kernel inputs), not the frame-built `direct_v1_A4` of Part 1; the two differ in a few inputs at a split threshold (step 17). Part 1 uses the registered frame run, as in steps 16-19.
2. A ticket's PC is explained for the ticket's first issue, not for the issue the model ranks first; the table "scorable tickets' PCs" therefore shows why the model scores the ticket's issue.
3. The fleet value is a weighted median of the frame sample (about 13,000 rows per Saturday), not of every scorable PC.
4. Rule c is its expectation, not the single draw; the draw is shown beside it.
5. "Top reason" is defined two ways (group push, single input) and both are reported.
6. HISTORY values such as 366 days mean "no ticket in the past year" (the cap of the input).

## 5. Caveats

- Per issue the validation counts are small (Battery 21, Wi-Fi 57, Crash 75, Boot 77): read the intervals; Battery has 24 ticket-rows and its watchlist cells are marked.
- Rule a and rule b name Slow, Driver and Wi-Fi because those were the most common issues in W22-W31 (the training weeks W24-W25 hold a surge of tickets, see DIRECT_V1.md); the validation weeks have a different mix, which is why the model looks "worse" for Wi-Fi and Driver reinstall.
- The weekly fleet list names only Slow, Disk, Driver and Freezing in the 1% list (no Crash, Boot, Wi-Fi or Battery alert), so Part 2 has no reasons for those issues at 1%, and none of them in the caught tickets. The reasons of Crash, Boot, Wi-Fi and Battery exist only on the scorable tickets' PCs and (Boot, Battery, Wi-Fi) in the 5% list.
- Calibrated scores of 1.00 for some Driver reinstall alerts come from the isotonic function fitted on W28-W31 (a surge of Driver tickets); they are the saved scores of the list.
- SHAP shows what pushes the model, not a cause: a PRESENCE reason says "PCs with this driver had more tickets", not that the driver is faulty.
- One model per issue and no seeds: nothing random except the 300 draws of rule c (seed 17).

## 6. What was built

| piece | where |
|---|---|
| Explainer interface and TreeSHAP plug-in | `src/ew/algos/base.py` (`Explainer`), `src/ew/algos/explainer/tree_shap.py`; entry `explainer.tree_shap` in `configs/algorithms.yaml` |
| Part 1 (naming against rules, lifts, watchlists, ROC-AUC, summary) | `src/ew/explain_v1/part1.py` |
| Part 2 (SHAP rows, groups, `why_direct.parquet`) | `src/ew/explain_v1/why.py`; tables `analysis.py`, `render.py` |
| experiments and registry | `configs/experiments/explain_v1_*.yaml`, `src/ew/explain_v1/run.py`, dispatch in `src/ew/direct/run.py`; `PARTS` in `src/ew/direct/config.py` lists the part `explainer` |
| commands | `python -m ew.explain_v1 part1 | why | tables`; `python -m ew.run --experiment explain_v1_part1_direct explain_v1_part1_mixed explain_v1_why_direct` |
| registration | `configs/contests/explain_v1.yaml`, `configs/project.yaml`, `studies.yaml`, `src/ew/predictor/contests.py`, `orchestrate/plan.py`, `steps.py`, `rounds/plan.py`; originals in `_archive/registration_2026-10-30_before_explain_v1/` |

## 7. Time and disk

Part 1 12 s of measures (plus 1 min to load the report frame); Part 2: inputs and SHAP for 73,664 rows in 130 s (30 s per Saturday); tables 3 min. About 12 minutes of computing in all (the rest was writing). Disk: `results/explain_v1` 8.6 MB, `reports/explain_v1` 0.2 MB; free disk 32.8 GB before, 31 GiB (33 GB) at the end. Temp files deleted: bytecode caches of the new package; freed 0.004 GB.

## 8. Tables (validation W32-W36)

### Naming per issue, top 3: DIRECT (XGBoost A4) (validation W32-W36; lift = model / rule, 95% interval from 1,000 paired resamples of PCs)

| issue | scorable tickets | mean hours per ticket (without the 15 bulk-closed) | model: named | share | rule a (training top 3) | rule b (own last 3) | rule c (random 3 of 8, expected) | lift over a | lift over b | lift over c |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 80 (67) | 1,158 (1,084-1,235) | 85.2% | 914 (67.3%) | 991 (72.9%) | 541.3 (39.8%) | 1.27 (1.22-1.32) | 1.17 (1.13-1.21) | 2.14 (2.09-2.19) |
| Slow | 637 | 56 (56) | 632 (581-687) | 99.2% | 633 (99.4%) | 633 (99.4%) | 269.3 (42.3%) | 1.00 (1.00-1.00) | 1.00 (1.00-1.00) | 2.35 (2.30-2.40) |
| Freezing | 101 | 287 (129) | 75 (59-93) | 74.3% | 0 (0.0%) | 5 (5.0%) | 38.1 (37.7%) | rule names none | 15.00 (7.70-68.00) | 1.97 (1.72-2.21) |
| Crash | 75 | 214 (214) | 50 (36-63) | 66.7% | 0 (0.0%) | 4 (5.3%) | 28.3 (37.7%) | rule names none | 12.50 (6.00-56.02) | 1.77 (1.47-2.06) |
| Boot | 77 | 83 (83) | 37 (26-50) | 48.1% | 0 (0.0%) | 3 (3.9%) | 28.2 (36.6%) | rule names none | 12.33 (5.14-no upper bound) | 1.31 (1.02-1.63) |
| Disk | 166 | 59 (59) | 139 (113-165) | 83.7% | 0 (0.0%) | 67 (40.4%) | 62.8 (37.8%) | rule names none | 2.07 (1.74-2.57) | 2.21 (2.04-2.35) |
| Driver | 225 | 25 (25) | 202 (171-234) | 89.8% | 225 (100.0%) | 224 (99.6%) | 86.2 (38.3%) | 0.90 (0.85-0.94) | 0.90 (0.85-0.95) | 2.34 (2.20-2.46) |
| Wi-Fi | 57 | 85 (85) | 11 (5-18) | 19.3% | 56 (98.2%) | 54 (94.7%) | 20.6 (36.1%) | 0.20 (0.09-0.31) | 0.20 (0.09-0.32) | 0.53 (0.25-0.85) |
| Battery | 21 | 38 (38) | 12 (6-19) | 57.1% | 0 (0.0%) | 1 (4.8%) | 7.8 (36.9%) | rule names none | 12.00 (3.50-no upper bound) | 1.55 (0.96-2.12) |

### Naming per issue, top 3: tickets named by the model minus tickets named by each rule, DIRECT (XGBoost A4)

| issue | model minus rule a (tickets) | model minus rule b | model minus rule c (expected) | model minus the best of the three | rule c, the one random draw of earlier steps |
|---|---|---|---|---|---|
| TOTAL | +244 (+205 to +286) | +167 (+133 to +204) | +616.7 (+571.6 to +666.0) | +167.0 (+133.0 to +204.0) | 546 |
| Slow | -1 (-3 to +0) | -1 (-3 to +0) | +362.7 (+333.5 to +394.6) | -1.0 (-3.0 to +0.0) | 248 |
| Freezing | +75 (+59 to +93) | +70 (+54 to +88) | +36.9 (+26.2 to +49.0) | +36.9 (+26.2 to +49.0) | 52 |
| Crash | +50 (+36 to +63) | +46 (+33 to +58) | +21.7 (+12.7 to +31.0) | +21.7 (+12.7 to +31.0) | 26 |
| Boot | +37 (+26 to +50) | +34 (+22 to +47) | +8.8 (+0.6 to +18.2) | +8.8 (+0.6 to +18.2) | 30 |
| Disk | +139 (+113 to +165) | +72 (+56 to +89) | +76.2 (+59.4 to +92.3) | +72.0 (+55.0 to +87.0) | 68 |
| Driver | -23 (-34 to -14) | -22 (-34 to -12) | +115.8 (+95.8 to +136.2) | -23.0 (-34.0 to -14.0) | 88 |
| Wi-Fi | -45 (-59 to -32) | -43 (-58 to -30) | -9.6 (-16.5 to -2.9) | -45.0 (-59.0 to -32.0) | 22 |
| Battery | +12 (+6 to +19) | +11 (+5 to +18) | +4.2 (-0.2 to +8.9) | +4.2 (-0.2 to +8.9) | 12 |

### Naming per issue, top 1: DIRECT (XGBoost A4) (validation W32-W36; lift = model / rule, 95% interval from 1,000 paired resamples of PCs)

| issue | scorable tickets | mean hours per ticket (without the 15 bulk-closed) | model: named | share | rule a (training top 3) | rule b (own last 3) | rule c (random 3 of 8, expected) | lift over a | lift over b | lift over c |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 80 (67) | 786 (725-850) | 57.8% | 633 (46.6%) | 719 (52.9%) | 185.6 (13.7%) | 1.24 (1.17-1.31) | 1.09 (1.04-1.15) | 4.23 (4.03-4.43) |
| Slow | 637 | 56 (56) | 520 (473-572) | 81.6% | 633 (99.4%) | 593 (93.1%) | 94.8 (14.9%) | 0.82 (0.79-0.85) | 0.88 (0.84-0.91) | 5.48 (5.22-5.74) |
| Freezing | 101 | 287 (129) | 38 (27-51) | 37.6% | 0 (0.0%) | 5 (5.0%) | 12.7 (12.6%) | rule names none | 7.60 (3.71-34.00) | 2.99 (2.23-3.76) |
| Crash | 75 | 214 (214) | 3 (0-7) | 4.0% | 0 (0.0%) | 4 (5.3%) | 9.7 (12.9%) | rule names none | 0.75 (0.00-5.05) | 0.31 (0.00-0.69) |
| Boot | 77 | 83 (83) | 1 (0-3) | 1.3% | 0 (0.0%) | 3 (3.9%) | 9.4 (12.2%) | rule names none | 0.33 (0.00-no upper bound) | 0.11 (0.00-0.37) |
| Disk | 166 | 59 (59) | 126 (102-150) | 75.9% | 0 (0.0%) | 66 (39.8%) | 20.7 (12.5%) | rule names none | 1.91 (1.60-2.37) | 6.09 (5.43-6.64) |
| Driver | 225 | 25 (25) | 98 (76-121) | 43.6% | 0 (0.0%) | 40 (17.8%) | 28.8 (12.8%) | rule names none | 2.45 (1.76-3.65) | 3.41 (2.83-3.99) |
| Wi-Fi | 57 | 85 (85) | 0 (0-0) | 0.0% | 0 (0.0%) | 7 (12.3%) | 7.0 (12.3%) | rule names none | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| Battery | 21 | 38 (38) | 0 (0-0) | 0.0% | 0 (0.0%) | 1 (4.8%) | 2.5 (12.0%) | rule names none | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |

### Naming per issue, top 1: tickets named by the model minus tickets named by each rule, DIRECT (XGBoost A4)

| issue | model minus rule a (tickets) | model minus rule b | model minus rule c (expected) | model minus the best of the three | rule c, the one random draw of earlier steps |
|---|---|---|---|---|---|
| TOTAL | +153 (+110 to +192) | +67 (+27 to +105) | +600.4 (+547.3 to +655.0) | +67.0 (+27.0 to +105.0) | 200 |
| Slow | -113 (-135 to -93) | -73 (-96 to -51) | +425.2 (+384.2 to +470.1) | -113.0 (-135.0 to -93.0) | 96 |
| Freezing | +38 (+27 to +51) | +33 (+21 to +45) | +25.3 (+15.1 to +36.2) | +25.3 (+15.1 to +36.2) | 18 |
| Crash | +3 (+0 to +7) | -1 (-6 to +4) | -6.7 (-10.1 to -2.7) | -6.7 (-10.1 to -2.7) | 6 |
| Boot | +1 (+0 to +3) | -2 (-6 to +2) | -8.4 (-10.9 to -5.7) | -8.4 (-10.9 to -5.8) | 13 |
| Disk | +126 (+102 to +150) | +60 (+45 to +76) | +105.3 (+83.8 to +127.0) | +60.0 (+45.0 to +76.0) | 21 |
| Driver | +98 (+76 to +121) | +58 (+36 to +79) | +69.2 (+49.2 to +88.8) | +58.0 (+36.0 to +79.0) | 29 |
| Wi-Fi | +0 (+0 to +0) | -7 (-13 to -2) | -7.0 (-9.2 to -5.1) | -7.0 (-13.0 to -5.3) | 12 |
| Battery | +0 (+0 to +0) | -1 (-3 to +0) | -2.5 (-3.6 to -1.5) | -2.5 (-4.0 to -1.5) | 5 |

### Naming per issue, top 3: MIXED (mixed_v2 F3 list, no triggers) (validation W32-W36; lift = model / rule, 95% interval from 1,000 paired resamples of PCs)

| issue | scorable tickets | mean hours per ticket (without the 15 bulk-closed) | model: named | share | rule a (training top 3) | rule b (own last 3) | rule c (random 3 of 8, expected) | lift over a | lift over b | lift over c |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 80 (67) | 1,139 (1,067-1,217) | 83.8% | 914 (67.3%) | 991 (72.9%) | 541.3 (39.8%) | 1.25 (1.20-1.30) | 1.15 (1.11-1.19) | 2.10 (2.05-2.16) |
| Slow | 637 | 56 (56) | 632 (581-687) | 99.2% | 633 (99.4%) | 633 (99.4%) | 269.3 (42.3%) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 2.35 (2.30-2.40) |
| Freezing | 101 | 287 (129) | 79 (62-97) | 78.2% | 0 (0.0%) | 5 (5.0%) | 38.1 (37.7%) | rule names none | 15.80 (8.33-73.00) | 2.07 (1.83-2.29) |
| Crash | 75 | 214 (214) | 40 (27-52) | 53.3% | 0 (0.0%) | 4 (5.3%) | 28.3 (37.7%) | rule names none | 10.00 (4.62-47.00) | 1.41 (1.10-1.73) |
| Boot | 77 | 83 (83) | 44 (32-58) | 57.1% | 0 (0.0%) | 3 (3.9%) | 28.2 (36.6%) | rule names none | 14.67 (6.28-no upper bound) | 1.56 (1.26-1.86) |
| Disk | 166 | 59 (59) | 132 (107-158) | 79.5% | 0 (0.0%) | 67 (40.4%) | 62.8 (37.8%) | rule names none | 1.97 (1.65-2.42) | 2.10 (1.93-2.25) |
| Driver | 225 | 25 (25) | 204 (173-236) | 90.7% | 225 (100.0%) | 224 (99.6%) | 86.2 (38.3%) | 0.91 (0.87-0.94) | 0.91 (0.87-0.95) | 2.37 (2.26-2.47) |
| Wi-Fi | 57 | 85 (85) | 7 (2-13) | 12.3% | 56 (98.2%) | 54 (94.7%) | 20.6 (36.1%) | 0.12 (0.04-0.22) | 0.13 (0.04-0.23) | 0.34 (0.12-0.60) |
| Battery | 21 | 38 (38) | 1 (0-3) | 4.8% | 0 (0.0%) | 1 (4.8%) | 7.8 (36.9%) | rule names none | 1.00 (0.00-no upper bound) | 0.13 (0.00-0.41) |

### Naming per issue, top 3: tickets named by the model minus tickets named by each rule, MIXED (mixed_v2 F3 list, no triggers)

| issue | model minus rule a (tickets) | model minus rule b | model minus rule c (expected) | model minus the best of the three | rule c, the one random draw of earlier steps |
|---|---|---|---|---|---|
| TOTAL | +225 (+184 to +266) | +148 (+115 to +184) | +597.7 (+553.2 to +646.3) | +148.0 (+115.0 to +184.0) | 546 |
| Slow | -1 (-3 to +0) | -1 (-3 to +0) | +362.7 (+333.3 to +395.3) | -1.0 (-3.0 to +0.0) | 248 |
| Freezing | +79 (+62 to +97) | +74 (+57 to +92) | +40.9 (+30.1 to +53.2) | +40.9 (+30.1 to +53.2) | 52 |
| Crash | +40 (+27 to +52) | +36 (+24 to +48) | +11.7 (+2.7 to +20.3) | +11.7 (+2.7 to +20.3) | 26 |
| Boot | +44 (+32 to +58) | +41 (+28 to +56) | +15.8 (+6.8 to +25.3) | +15.8 (+6.8 to +25.3) | 30 |
| Disk | +132 (+107 to +158) | +65 (+50 to +81) | +69.2 (+53.7 to +83.9) | +65.0 (+49.0 to +79.5) | 68 |
| Driver | -21 (-30 to -13) | -20 (-29 to -11) | +117.8 (+97.7 to +137.8) | -21.0 (-30.0 to -13.0) | 88 |
| Wi-Fi | -49 (-65 to -34) | -47 (-62 to -33) | -13.6 (-20.1 to -7.3) | -49.0 (-65.0 to -34.0) | 22 |
| Battery | +1 (+0 to +3) | +0 (-3 to +3) | -6.8 (-10.2 to -3.5) | -6.8 (-10.2 to -3.5) | 12 |

### Naming per issue, top 1: MIXED (mixed_v2 F3 list, no triggers) (validation W32-W36; lift = model / rule, 95% interval from 1,000 paired resamples of PCs)

| issue | scorable tickets | mean hours per ticket (without the 15 bulk-closed) | model: named | share | rule a (training top 3) | rule b (own last 3) | rule c (random 3 of 8, expected) | lift over a | lift over b | lift over c |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 80 (67) | 766 (705-830) | 56.4% | 633 (46.6%) | 719 (52.9%) | 185.6 (13.7%) | 1.21 (1.14-1.28) | 1.07 (1.02-1.12) | 4.13 (3.91-4.35) |
| Slow | 637 | 56 (56) | 530 (483-581) | 83.2% | 633 (99.4%) | 593 (93.1%) | 94.8 (14.9%) | 0.84 (0.81-0.87) | 0.89 (0.85-0.93) | 5.59 (5.32-5.85) |
| Freezing | 101 | 287 (129) | 38 (27-51) | 37.6% | 0 (0.0%) | 5 (5.0%) | 12.7 (12.6%) | rule names none | 7.60 (3.57-35.00) | 2.99 (2.21-3.79) |
| Crash | 75 | 214 (214) | 1 (0-3) | 1.3% | 0 (0.0%) | 4 (5.3%) | 9.7 (12.9%) | rule names none | 0.25 (0.00-2.00) | 0.10 (0.00-0.33) |
| Boot | 77 | 83 (83) | 2 (0-5) | 2.6% | 0 (0.0%) | 3 (3.9%) | 9.4 (12.2%) | rule names none | 0.67 (0.00-no upper bound) | 0.21 (0.00-0.56) |
| Disk | 166 | 59 (59) | 109 (86-131) | 65.7% | 0 (0.0%) | 66 (39.8%) | 20.7 (12.5%) | rule names none | 1.65 (1.42-2.00) | 5.27 (4.56-5.83) |
| Driver | 225 | 25 (25) | 85 (65-107) | 37.8% | 0 (0.0%) | 40 (17.8%) | 28.8 (12.8%) | rule names none | 2.12 (1.56-3.13) | 2.95 (2.40-3.50) |
| Wi-Fi | 57 | 85 (85) | 1 (0-3) | 1.8% | 0 (0.0%) | 7 (12.3%) | 7.0 (12.3%) | rule names none | 0.14 (0.00-0.67) | 0.14 (0.00-0.49) |
| Battery | 21 | 38 (38) | 0 (0-0) | 0.0% | 0 (0.0%) | 1 (4.8%) | 2.5 (12.0%) | rule names none | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |

### Naming per issue, top 1: tickets named by the model minus tickets named by each rule, MIXED (mixed_v2 F3 list, no triggers)

| issue | model minus rule a (tickets) | model minus rule b | model minus rule c (expected) | model minus the best of the three | rule c, the one random draw of earlier steps |
|---|---|---|---|---|---|
| TOTAL | +133 (+92 to +173) | +47 (+11 to +84) | +580.4 (+527.7 to +636.0) | +47.0 (+11.0 to +84.0) | 200 |
| Slow | -103 (-126 to -82) | -63 (-88 to -40) | +435.2 (+394.6 to +478.5) | -103.0 (-126.0 to -82.0) | 96 |
| Freezing | +38 (+27 to +51) | +33 (+21 to +47) | +25.3 (+15.2 to +36.9) | +25.3 (+15.2 to +36.9) | 18 |
| Crash | +1 (+0 to +3) | -3 (-8 to +1) | -8.7 (-11.4 to -5.7) | -8.7 (-11.4 to -5.8) | 6 |
| Boot | +2 (+0 to +5) | -1 (-6 to +4) | -7.4 (-10.3 to -3.8) | -7.4 (-10.3 to -3.8) | 13 |
| Disk | +109 (+86 to +131) | +43 (+31 to +57) | +88.3 (+67.5 to +107.3) | +43.0 (+31.0 to +57.0) | 21 |
| Driver | +85 (+65 to +107) | +45 (+26 to +64) | +56.2 (+38.5 to +74.7) | +45.0 (+26.0 to +64.0) | 29 |
| Wi-Fi | +1 (+0 to +3) | -6 (-12 to -1) | -6.0 (-8.6 to -3.2) | -6.0 (-12.0 to -3.5) | 12 |
| Battery | +0 (+0 to +0) | -1 (-3 to +0) | -2.5 (-3.6 to -1.5) | -2.5 (-4.0 to -1.5) | 5 |

### Early warning per issue: a watchlist per issue, DIRECT (XGBoost A4) (frame sample, weights restore the fleet; PCs with the issue open left out; alerts = the PCs on the list over the five Saturdays)

| issue | watchlist | tickets | caught | share of the issue's tickets | random PCs would catch | lift over random PCs | tickets caught per 1,000 alerts | hours caught | share of hours | note |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow | 0.5% of PCs | 637 | 142 (114-172) | 22.3% | 3.2 | 44.58 (37.21-51.96) | 19.7 (15.8-23.8) | 1,314 (258-2,898) | 3.7% |  |
| Slow | 1% of PCs | 637 | 203 (172-238) | 31.9% | 6.4 | 31.87 (27.85-36.03) | 14.1 (11.9-16.5) | 4,635 (2,307-7,747) | 13.0% |  |
| Freezing | 0.5% of PCs | 154 | 6 (1-12) | 3.9% | 0.8 | 7.79 (1.42-15.38) | 0.8 (0.1-1.7) | 494 (2-1,448) | 1.4% |  |
| Freezing | 1% of PCs | 154 | 12 (5-20) | 7.8% | 1.5 | 7.79 (3.55-12.73) | 0.8 (0.3-1.4) | 730 (49-1,845) | 2.0% |  |
| Crash | 0.5% of PCs | 106 | 7 (2-13) | 6.6% | 0.5 | 13.21 (4.54-23.73) | 1.0 (0.3-1.8) | 741 (0-2,029) | 4.1% |  |
| Crash | 1% of PCs | 106 | 13 (7-21) | 12.3% | 1.1 | 12.26 (6.74-18.75) | 0.9 (0.5-1.5) | 1,134 (193-2,490) | 6.3% |  |
| Boot | 0.5% of PCs | 94 | 2 (0-5) | 2.1% | 0.5 | 4.26 (0.00-11.43) | 0.3 (0.0-0.7) | 0 (0-1) | 0.0% |  |
| Boot | 1% of PCs | 94 | 5 (1-10) | 5.3% | 0.9 | 5.32 (1.15-10.68) | 0.3 (0.1-0.7) | 0 (0-1) | 0.0% |  |
| Disk | 0.5% of PCs | 173 | 93 (73-115) | 53.8% | 0.9 | 107.51 (91.99-122.29) | 12.9 (10.1-15.9) | 3,514 (2,469-4,744) | 34.1% |  |
| Disk | 1% of PCs | 173 | 105 (83-127) | 60.7% | 1.7 | 60.69 (52.84-67.26) | 7.3 (5.7-8.8) | 3,878 (2,720-5,130) | 37.6% |  |
| Driver | 0.5% of PCs | 234 | 83 (63-105) | 35.5% | 1.2 | 70.94 (57.14-85.71) | 11.5 (8.7-14.5) | 211 (26-573) | 3.8% |  |
| Driver | 1% of PCs | 234 | 100 (76-125) | 42.7% | 2.3 | 42.74 (35.45-50.23) | 6.9 (5.3-8.7) | 934 (47-2,641) | 16.7% |  |
| Wi-Fi | 0.5% of PCs | 70 | 7 (2-13) | 10.0% | 0.3 | 20.00 (6.15-35.62) | 1.0 (0.3-1.8) | 440 (1-1,134) | 8.4% |  |
| Wi-Fi | 1% of PCs | 70 | 9 (3-16) | 12.9% | 0.7 | 12.86 (4.55-21.82) | 0.6 (0.2-1.1) | 607 (2-1,376) | 11.6% |  |
| Battery | 0.5% of PCs | 24 | 3 (0-7) | 12.5% | 0.1 | 25.00 (0.00-52.64) | 0.4 (0.0-1.0) | 215 (0-643) | 17.5% | under 30 tickets |
| Battery | 1% of PCs | 24 | 12 (6-19) | 50.0% | 0.2 | 50.00 (31.03-70.38) | 0.8 (0.4-1.3) | 219 (2-648) | 17.8% | under 30 tickets |

### Early warning per issue: a watchlist per issue, MIXED (mixed_v2 F3 list, no triggers) (frame sample, weights restore the fleet; PCs with the issue open left out; alerts = the PCs on the list over the five Saturdays)

| issue | watchlist | tickets | caught | share of the issue's tickets | random PCs would catch | lift over random PCs | tickets caught per 1,000 alerts | hours caught | share of hours | note |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow | 0.5% of PCs | 637 | 120 (96-144) | 18.8% | 3.2 | 37.68 (30.81-44.17) | 16.6 (13.3-19.9) | 3,575 (1,533-6,106) | 10.0% |  |
| Slow | 1% of PCs | 637 | 170 (141-200) | 26.7% | 6.4 | 26.69 (22.85-30.32) | 11.8 (9.8-13.8) | 4,411 (2,316-6,949) | 12.4% |  |
| Freezing | 0.5% of PCs | 154 | 8 (3-15) | 5.2% | 0.8 | 10.39 (3.47-19.16) | 1.1 (0.4-2.1) | 795 (31-1,881) | 2.2% |  |
| Freezing | 1% of PCs | 154 | 12 (5-21) | 7.8% | 1.5 | 7.79 (3.12-13.01) | 0.8 (0.3-1.5) | 1,146 (216-2,437) | 3.2% |  |
| Crash | 0.5% of PCs | 106 | 9 (4-15) | 8.5% | 0.5 | 16.98 (7.01-28.04) | 1.2 (0.6-2.1) | 2,065 (266-4,614) | 11.5% |  |
| Crash | 1% of PCs | 106 | 13 (6-21) | 12.3% | 1.1 | 12.26 (6.49-18.92) | 0.9 (0.4-1.5) | 2,349 (452-4,962) | 13.1% |  |
| Boot | 0.5% of PCs | 94 | 5 (1-10) | 5.3% | 0.5 | 10.64 (2.20-21.36) | 0.7 (0.1-1.4) | 272 (0-688) | 3.9% |  |
| Boot | 1% of PCs | 94 | 10 (4-16) | 10.6% | 0.9 | 10.64 (4.71-17.08) | 0.7 (0.3-1.1) | 325 (1-776) | 4.6% |  |
| Disk | 0.5% of PCs | 173 | 87 (66-107) | 50.3% | 0.9 | 100.58 (83.95-115.22) | 12.0 (9.1-14.8) | 3,357 (2,151-4,721) | 32.6% |  |
| Disk | 1% of PCs | 173 | 96 (74-118) | 55.5% | 1.7 | 55.49 (46.99-62.64) | 6.6 (5.1-8.2) | 4,167 (2,744-5,760) | 40.4% |  |
| Driver | 0.5% of PCs | 234 | 64 (45-84) | 27.4% | 1.2 | 54.70 (42.65-67.95) | 8.9 (6.2-11.6) | 936 (46-2,645) | 16.8% |  |
| Driver | 1% of PCs | 234 | 87 (65-110) | 37.2% | 2.3 | 37.18 (30.67-44.09) | 6.0 (4.5-7.6) | 957 (68-2,672) | 17.1% |  |
| Wi-Fi | 0.5% of PCs | 70 | 7 (2-13) | 10.0% | 0.3 | 20.00 (6.82-35.00) | 1.0 (0.3-1.8) | 1,526 (24-3,832) | 29.1% |  |
| Wi-Fi | 1% of PCs | 70 | 9 (4-15) | 12.9% | 0.7 | 12.86 (5.26-21.43) | 0.6 (0.3-1.0) | 1,601 (76-3,902) | 30.5% |  |
| Battery | 0.5% of PCs | 24 | 0 (0-0) | 0.0% | 0.1 | 0.00 (0.00-0.00) | 0.0 (0.0-0.0) | 0 (0-0) | 0.0% | under 30 tickets |
| Battery | 1% of PCs | 24 | 3 (0-7) | 12.5% | 0.2 | 12.50 (0.00-28.00) | 0.2 (0.0-0.5) | 1 (0-2) | 0.1% | under 30 tickets |

### ROC-AUC and average precision per issue (raw scores, validation rows of the frame sample; average precision depends on that sampling: compare methods within an issue)

| issue | direct: ROC-AUC | direct: average precision | mixed: ROC-AUC | mixed: average precision | validation positive rows |
|---|---|---|---|---|---|
| Slow | 0.900 (0.887-0.913) | 0.0106 (0.0084-0.0194) | 0.868 (0.854-0.882) | 0.0102 (0.0069-0.0158) | 614 |
| Freezing | 0.716 (0.683-0.749) | 0.0004 (0.0002-0.0009) | 0.675 (0.633-0.713) | 0.0006 (0.0002-0.0153) | 150 |
| Crash | 0.833 (0.797-0.864) | 0.0005 (0.0003-0.0009) | 0.774 (0.724-0.819) | 0.0007 (0.0003-0.0186) | 106 |
| Boot | 0.849 (0.817-0.877) | 0.0004 (0.0003-0.0006) | 0.831 (0.795-0.864) | 0.0004 (0.0003-0.0007) | 94 |
| Disk | 0.910 (0.883-0.934) | 0.0277 (0.0158-0.0625) | 0.862 (0.824-0.894) | 0.0314 (0.0167-0.0886) | 169 |
| Driver | 0.936 (0.923-0.949) | 0.0084 (0.0056-0.0190) | 0.922 (0.904-0.940) | 0.0170 (0.0056-0.0406) | 215 |
| Wi-Fi | 0.868 (0.834-0.899) | 0.0004 (0.0002-0.0008) | 0.833 (0.792-0.869) | 0.0010 (0.0003-0.0037) | 67 |
| Battery | 0.934 (0.888-0.971) | 0.0006 (0.0003-0.0015) | 0.913 (0.879-0.943) | 0.0002 (0.0001-0.0003) | 24 |

### Summary sorted by mean hours per ticket, DIRECT (XGBoost A4): 'adds' = the model names more tickets than the best of the three rules (interval above zero), 'nothing' = interval contains zero, 'worse' = below

| issue | scorable tickets | mean hours per ticket (without bulk-closed) | model top 3 | best rule top 3 | top 3: model minus best rule (tickets) | top 3 verdict | model top 1 | top 1: model minus best rule | top 1 verdict | ROC-AUC | 1% watchlist lift | 1% watchlist share of tickets |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Freezing | 101 | 287 (129) | 74.3% | 37.7% | +36.9 (+26.2 to +49.0) | adds | 37.6% | +25.3 (+15.1 to +36.2) | adds | 0.716 | 7.79 (3.55-12.73) | 7.8% |
| Crash | 75 | 214 (214) | 66.7% | 37.7% | +21.7 (+12.7 to +31.0) | adds | 4.0% | -6.7 (-10.1 to -2.7) | worse | 0.833 | 12.26 (6.74-18.75) | 12.3% |
| Wi-Fi | 57 | 85 (85) | 19.3% | 98.2% | -45.0 (-59.0 to -32.0) | worse | 0.0% | -7.0 (-13.0 to -5.3) | worse | 0.868 | 12.86 (4.55-21.82) | 12.9% |
| Boot | 77 | 83 (83) | 48.1% | 36.6% | +8.8 (+0.6 to +18.2) | adds | 1.3% | -8.4 (-10.9 to -5.8) | worse | 0.849 | 5.32 (1.15-10.68) | 5.3% |
| Disk | 166 | 59 (59) | 83.7% | 40.4% | +72.0 (+55.0 to +87.0) | adds | 75.9% | +60.0 (+45.0 to +76.0) | adds | 0.910 | 60.69 (52.84-67.26) | 60.7% |
| Slow | 637 | 56 (56) | 99.2% | 99.4% | -1.0 (-3.0 to +0.0) | nothing | 81.6% | -113.0 (-135.0 to -93.0) | worse | 0.900 | 31.87 (27.85-36.03) | 31.9% |
| Battery | 21 | 38 (38) | 57.1% | 36.9% | +4.2 (-0.2 to +8.9) | nothing | 0.0% | -2.5 (-4.0 to -1.5) | worse | 0.934 | 50.00 (31.03-70.38) | 50.0% |
| Driver | 225 | 25 (25) | 89.8% | 100.0% | -23.0 (-34.0 to -14.0) | worse | 43.6% | +58.0 (+36.0 to +79.0) | adds | 0.936 | 42.74 (35.45-50.23) | 42.7% |

### Summary sorted by mean hours per ticket, MIXED (mixed_v2 F3 list, no triggers): 'adds' = the model names more tickets than the best of the three rules (interval above zero), 'nothing' = interval contains zero, 'worse' = below

| issue | scorable tickets | mean hours per ticket (without bulk-closed) | model top 3 | best rule top 3 | top 3: model minus best rule (tickets) | top 3 verdict | model top 1 | top 1: model minus best rule | top 1 verdict | ROC-AUC | 1% watchlist lift | 1% watchlist share of tickets |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Freezing | 101 | 287 (129) | 78.2% | 37.7% | +40.9 (+30.1 to +53.2) | adds | 37.6% | +25.3 (+15.2 to +36.9) | adds | 0.675 | 7.79 (3.12-13.01) | 7.8% |
| Crash | 75 | 214 (214) | 53.3% | 37.7% | +11.7 (+2.7 to +20.3) | adds | 1.3% | -8.7 (-11.4 to -5.8) | worse | 0.774 | 12.26 (6.49-18.92) | 12.3% |
| Wi-Fi | 57 | 85 (85) | 12.3% | 98.2% | -49.0 (-65.0 to -34.0) | worse | 1.8% | -6.0 (-12.0 to -3.5) | worse | 0.833 | 12.86 (5.26-21.43) | 12.9% |
| Boot | 77 | 83 (83) | 57.1% | 36.6% | +15.8 (+6.8 to +25.3) | adds | 2.6% | -7.4 (-10.3 to -3.8) | worse | 0.831 | 10.64 (4.71-17.08) | 10.6% |
| Disk | 166 | 59 (59) | 79.5% | 40.4% | +65.0 (+49.0 to +79.5) | adds | 65.7% | +43.0 (+31.0 to +57.0) | adds | 0.862 | 55.49 (46.99-62.64) | 55.5% |
| Slow | 637 | 56 (56) | 99.2% | 99.4% | -1.0 (-3.0 to +0.0) | nothing | 83.2% | -103.0 (-126.0 to -82.0) | worse | 0.868 | 26.69 (22.85-30.32) | 26.7% |
| Battery | 21 | 38 (38) | 4.8% | 36.9% | -6.8 (-10.2 to -3.5) | worse | 0.0% | -2.5 (-4.0 to -1.5) | worse | 0.913 | 12.50 (0.00-28.00) | 12.5% |
| Driver | 225 | 25 (25) | 90.7% | 100.0% | -21.0 (-30.0 to -13.0) | worse | 37.8% | +45.0 (+26.0 to +64.0) | adds | 0.922 | 37.18 (30.67-44.09) | 37.2% |

### Part 2: how often each group is the top reason, 5% list, by the group with the largest push (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 72,305 | 0% | 0% | 20% | 0% | 1% | 5% | 4% | 0% | 1% | 1% | 0% | 0% | 1% | 49% | 18% |
| Slow | 42,413 | 0% | 0% | 0% | 0% | 1% | 8% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 64% | 27% |
| Freezing | 367 | 0% | 0% | 0% | 0% | 37% | 0% | 0% | 0% | 25% | 0% | 2% | 0% | 0% | 0% | 36% |
| Crash | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Boot | 1,129 | 0% | 0% | 0% | 0% | 0% | 2% | 53% | 0% | 0% | 0% | 0% | 0% | 0% | 44% | 1% |
| Disk | 14,679 | 0% | 0% | 97% | 0% | 1% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 2% |
| Driver | 12,819 | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 0% | 0% | 8% | 1% | 0% | 3% | 58% | 9% |
| Wi-Fi | 10 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 90% | 0% | 10% |
| Battery | 888 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 66% | 0% | 0% | 0% | 34% | 0% | 0% |

### Part 2: how often each group is the top reason, 5% list, by the group of the largest single input (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 72,305 | 0% | 0% | 20% | 0% | 0% | 0% | 4% | 0% | 0% | 2% | 2% | 0% | 5% | 45% | 22% |
| Slow | 42,413 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 71% | 29% |
| Freezing | 367 | 1% | 0% | 0% | 0% | 63% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 36% |
| Crash | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Boot | 1,129 | 0% | 0% | 0% | 0% | 0% | 0% | 6% | 0% | 0% | 0% | 0% | 0% | 0% | 89% | 5% |
| Disk | 14,679 | 0% | 0% | 97% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 3% |
| Driver | 12,819 | 0% | 0% | 0% | 0% | 0% | 0% | 22% | 0% | 0% | 10% | 12% | 0% | 19% | 15% | 21% |
| Wi-Fi | 10 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 100% | 0% | 0% |
| Battery | 888 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 100% | 0% | 0% |

### Part 2: how often each group is the top reason, 1% list, by the group with the largest push (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 14,460 | 0% | 0% | 31% | 0% | 0% | 0% | 1% | 0% | 0% | 1% | 0% | 0% | 0% | 29% | 37% |
| Slow | 7,724 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 37% | 63% |
| Freezing | 55 | 0% | 0% | 0% | 0% | 7% | 0% | 0% | 0% | 11% | 0% | 0% | 0% | 0% | 0% | 82% |
| Crash | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Boot | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Disk | 4,618 | 0% | 0% | 97% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 3% |
| Driver | 2,063 | 0% | 0% | 0% | 0% | 0% | 0% | 9% | 0% | 0% | 6% | 0% | 0% | 0% | 66% | 18% |
| Wi-Fi | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Battery | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |

### Part 2: how often each group is the top reason, 1% list, by the group of the largest single input (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 14,460 | 0% | 0% | 30% | 0% | 0% | 0% | 0% | 0% | 0% | 1% | 0% | 0% | 1% | 22% | 46% |
| Slow | 7,724 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 34% | 66% |
| Freezing | 55 | 0% | 0% | 0% | 0% | 18% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 82% |
| Crash | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Boot | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Disk | 4,618 | 0% | 0% | 95% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 5% |
| Driver | 2,063 | 0% | 0% | 0% | 0% | 0% | 0% | 3% | 0% | 0% | 5% | 1% | 0% | 4% | 26% | 60% |
| Wi-Fi | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |
| Battery | 0 | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts | no alerts |

### Part 2: how often each group is the top reason, scorable tickets' PCs, by the group with the largest push (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 1,359 | 0% | 0% | 9% | 6% | 3% | 6% | 6% | 0% | 1% | 1% | 4% | 0% | 6% | 41% | 16% |
| Slow | 637 | 0% | 0% | 0% | 4% | 3% | 11% | 1% | 0% | 0% | 0% | 0% | 0% | 0% | 54% | 27% |
| Freezing | 101 | 0% | 0% | 0% | 21% | 18% | 0% | 6% | 0% | 1% | 0% | 32% | 0% | 2% | 15% | 6% |
| Crash | 75 | 1% | 0% | 0% | 15% | 5% | 3% | 16% | 0% | 0% | 0% | 0% | 0% | 0% | 60% | 0% |
| Boot | 77 | 0% | 0% | 0% | 14% | 3% | 3% | 18% | 0% | 3% | 0% | 8% | 1% | 0% | 48% | 3% |
| Disk | 166 | 0% | 1% | 72% | 0% | 1% | 8% | 4% | 2% | 0% | 2% | 4% | 1% | 1% | 2% | 3% |
| Driver | 225 | 0% | 0% | 0% | 7% | 0% | 0% | 17% | 0% | 1% | 4% | 1% | 0% | 4% | 52% | 14% |
| Wi-Fi | 57 | 2% | 0% | 0% | 2% | 0% | 4% | 0% | 0% | 2% | 2% | 0% | 0% | 82% | 0% | 7% |
| Battery | 21 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 29% | 0% | 0% | 0% | 71% | 0% | 0% |

### Part 2: how often each group is the top reason, scorable tickets' PCs, by the group of the largest single input (share of the explained alerts of the issue)

| issue | rows | cpu_kernel | memory | disk_space | disk_health | restarts_uptime | app_crash_perf | orion_winlog | battery | network | drivers | gpu | top_processes | PROFILE | PRESENCE | HISTORY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 1,359 | 0% | 0% | 10% | 4% | 3% | 4% | 5% | 0% | 1% | 1% | 3% | 0% | 7% | 42% | 20% |
| Slow | 637 | 0% | 0% | 0% | 1% | 3% | 4% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 63% | 29% |
| Freezing | 101 | 1% | 0% | 0% | 41% | 18% | 0% | 0% | 0% | 5% | 0% | 30% | 0% | 0% | 0% | 6% |
| Crash | 75 | 0% | 0% | 3% | 0% | 9% | 4% | 7% | 0% | 0% | 0% | 1% | 0% | 0% | 76% | 0% |
| Boot | 77 | 0% | 0% | 3% | 0% | 1% | 1% | 4% | 0% | 0% | 0% | 8% | 0% | 0% | 77% | 6% |
| Disk | 166 | 0% | 0% | 75% | 0% | 1% | 17% | 0% | 1% | 1% | 0% | 0% | 0% | 1% | 0% | 6% |
| Driver | 225 | 0% | 0% | 0% | 3% | 0% | 0% | 26% | 0% | 0% | 4% | 4% | 0% | 10% | 24% | 29% |
| Wi-Fi | 57 | 2% | 0% | 0% | 0% | 0% | 5% | 0% | 0% | 0% | 2% | 0% | 0% | 91% | 0% | 0% |
| Battery | 21 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 100% | 0% | 0% |

### Part 2: the 15 groups

| group | meaning |
|---|---|
| cpu_kernel | CPU and kernel |
| memory | Memory |
| disk_space | Disk space |
| disk_health | Disk health |
| restarts_uptime | Restarts and uptime |
| app_crash_perf | App crashes and app performance |
| orion_winlog | Orion events and Windows system log |
| battery | Battery |
| network | Network (adapters, DHCP, Wi-Fi) |
| drivers | Driver errors and driver changes |
| gpu | Graphics card |
| top_processes | Top processes |
| PROFILE | PROFILE (type of PC, hardware, software versions) |
| PRESENCE | PRESENCE (which common apps and drivers are installed) |
| HISTORY | HISTORY (the PC's own earlier tickets) |

### Part 2: the 'why' match rate: caught tickets whose reasons include a family related to the ticket's issue (mapping of step 18)

| list | issue | caught tickets | top-3 reasons include a related family | chance: 3 groups drawn at random of 15 | same measure over all alerts of the issue (caught or not) | top 2 families only (like the mixed 'why') | top 3 groups by push include a related family | alerts in the list |
|---|---|---|---|---|---|---|---|---|
| 1% | TOTAL | 210 | 69 (33%) | 28% | 34% | 69 (33%) | 34% | 14,460 |
| 1% | Slow | 104 | 0 (0%) | 37% | 0% | 0 (0%) | 0% | 7,724 |
| 1% | Freezing | 0 |  | 37% | 9% |  |  | 55 |
| 1% | Crash | 0 |  | 37% |  |  |  | 0 |
| 1% | Boot | 0 |  | 37% |  |  |  | 0 |
| 1% | Disk | 67 | 67 (100%) | 20% | 100% | 67 (100%) | 100% | 4,618 |
| 1% | Driver | 39 | 2 (5%) | 20% | 12% | 2 (5%) | 10% | 2,063 |
| 1% | Wi-Fi | 0 |  | 20% |  |  |  | 0 |
| 1% | Battery | 0 |  | 20% |  |  |  | 0 |
| 5% | TOTAL | 338 | 97 (29%) | 30% | 23% | 97 (29%) | 30% | 72,305 |
| 5% | Slow | 191 | 0 (0%) | 37% | 0% | 0 (0%) | 0% | 42,413 |
| 5% | Freezing | 0 |  | 37% | 5% |  |  | 367 |
| 5% | Crash | 0 |  | 37% |  |  |  | 0 |
| 5% | Boot | 0 |  | 37% | 26% |  |  | 1,129 |
| 5% | Disk | 93 | 93 (100%) | 20% | 99% | 93 (100%) | 100% | 14,679 |
| 5% | Driver | 54 | 4 (7%) | 20% | 14% | 4 (7%) | 13% | 12,819 |
| 5% | Wi-Fi | 0 |  | 20% | 0% |  |  | 10 |
| 5% | Battery | 0 |  | 20% | 0% |  |  | 888 |

### For comparison: the 'why' of the mixed architecture (mixed_v2 report; top 2 unusual families of the F3 and F2 lists)

| mixed setup | caught tickets | top-2 families match | share | top-1 family match | chance (random pair of 12 families) |
|---|---|---|---|---|---|
| F2 list @ 1% | 148 | 52 | 0.351 | 0.23 | 0.215 |
| F3 list @ 1% | 188 | 56 | 0.298 | 0.165 | 0.244 |
| F2 list @ 5% | 280 | 83 | 0.296 | 0.168 | 0.235 |
| F3 list @ 5% | 309 | 93 | 0.301 | 0.168 | 0.247 |

### Part 2: five example alerts in plain words (alerts of the 1% list that caught a ticket, the best scored for each different issue and top reason group; no identifiers)

| alert | issue | calibrated_score | reason_1 | reason_2 | reason_3 | groups_of_the_reasons | alert_saturday |
|---|---|---|---|---|---|---|---|
| 1 | Driver reinstall | 1.0000 | days since last ticket: any issue: PC 101, fleet median 366 | driver no. 74: AMD Crash Defender: PC yes, fleet share with it 13% of PCs | days since first seen: PC 120, fleet median 368 | HISTORY, PRESENCE, PROFILE | 2026-08-08 |
| 2 | Driver reinstall | 1.0000 | days since last ticket: any issue: PC 2.07, fleet median 366 | driver no. 74: AMD Crash Defender: PC yes, fleet share with it 13% of PCs | driver no. 18: Intel® Smart Sound Technology BUS: PC yes, fleet share with it 38% of PCs | HISTORY, PRESENCE, PRESENCE | 2026-08-15 |
| 3 | Disk space / storage | 0.0532 | disk used: highest day: PC 100, fleet median 44.0 | days since last ticket: Disk space / storage: PC 40.4, fleet median 366 | events: disk capacity: average over the days of the window: PC 1.63, fleet median 0 | disk_space, HISTORY, disk_space | 2026-08-08 |
| 4 | Slow / unresponsive | 0.0453 | days since last ticket: Slow / unresponsive: PC 3.08, fleet median 366 | days since last ticket: any issue: PC 3.08, fleet median 366 | driver no. 15: Intel(R) Innovation Platform Framework Extensible Framework: PC yes, fleet share with it 43% of PCs | HISTORY, HISTORY, PRESENCE | 2026-08-29 |
| 5 | Slow / unresponsive | 0.0207 | driver no. 15: Intel(R) Innovation Platform Framework Extensible Framework: PC yes, fleet share with it 43% of PCs | uptime: average over the days of the window: PC 1.56, fleet median 6.05 | GPU samples, total: highest day: PC 69.0, fleet median 48.0 | PRESENCE, restarts_uptime, gpu | 2026-08-22 |

### Part 2: checks

Rows explained: 72,305 alerts of the 5% list (the 1% list is inside it: True) and 1,359 scorable tickets' PCs. The calibrated score recomputed from the explained inputs agrees with the score saved for the fleet lists: median absolute difference 0.0e+00, largest 3.0e-04, 0 alerts differ by more than 0.001.
