# Step 21-P: light work in parallel with 21-W (4 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file, in `reports/figures_data/val/` or in `reports/dashboard/`. Off VPN, no pulls, no git, no tests, no gate, no `make audit`. One process at a time, every Python job under `nice -n 19`, one thread, no training, no re-scoring, no search. Test weeks W37-W41 and live weeks W42-W43 were not read; every figure is from the validation Saturdays W32-W36. 21-W was not touched (no file of it opened, its contest not read). Free disk was 20.7 GB at the start and 16 GB at the end (floor for this step: 5 GB). Scripts: `docs/build_log/PARALLEL_V1_scripts/` (`figures_val.py`, `case_studies.py`, `check_reproduction.json`, `totals.json`).

## What was changed

1. **`docs/ARCHITECTURE.md`** (part 1): the technician / automatic-fix / review tiers and the per-issue shares are gone. Alerts are one weekly list for the whole fleet, ranked by each PC's highest calibrated chance; every alert carries the likely fix and the team. Changed lines (diff before / after):

```
19c19   -  weekly Saturday list: PCs ranked by calibrated chance, per-issue budgets (a share of the eligible PCs)
        +  ONE weekly Saturday list for the whole fleet: PCs ranked by their highest calibrated chance
22c22   -  alert tiers (T technician / A automatic / R review)  ->  stage 2: what to do
        +  every alert carries the likely fix and the team  ->  stage 2: what to do
33c33   -  **Calibration and list.** ... The weekly Saturday list ranks PCs by calibrated chance with the per-issue budgets of step 21b (0.25%, 1%, 5% of the eligible PCs).
        +  **Calibration and list.** ... The alerts are one weekly Saturday list for the whole fleet: every eligible PC is ranked by its highest calibrated chance over the issues, and the list is cut at a
           share of the fleet (0.25%, 1%, 5%). Every alert carries the issues in order of chance, the likely fix and the team. There are no tiers and no separate list per issue.
35,36d34 -  **Alert tiers.** `configs/alert_tiers.yaml`: T (technician), A (automatic action), R (review) by issue and budget, applied to the list.   (paragraph and blank line removed)
```

   Not changed: `configs/alert_tiers.yaml` and the tier code still exist (they were not asked for); only the description of the architecture changed. `docs/DECISIONS.md` and other docs that still say "tiers" were not edited.

2. **`reports/figures_data/val/`** (part 2): `gain_curve.csv`, `warning_days.csv`, `calibration.csv`, `missed_tickets.csv`, `baselines.csv`, `case_studies.md`.
3. **`src/dashboard/build.py`** (+ `__init__.py`) and the sample **`reports/dashboard/W36/`** (part 3).

## Saved files used (part 2) and the reproduction check

| what | file (all existed; nothing re-scored) |
|---|---|
| direct A4, weekly rows of the 5 Saturdays, whole fleet (calibration = last 4 training weeks, the step-16 setting) | `results/direct_daily_v1/recommended/validation_scores.parquet` (column `p7d_issue0..7`, rows with `day` = Saturday) |
| mixed F3, same Saturdays and PCs | `results/mixed_v2/saturday/scores_mixed_v2_F3.parquet` (`cal_0..7`; PC from `pos` through `results/direct_daily_v1/eligible/universe.parquet`) |
| tickets of the 8 issues (flags, opened, hours), open issues | `results/issue_b_refresh/population/P.parquet`, `results/frame_v3b/tickets/open_forever_tk.json` |
| lists with reasons, fix and team suggestions, outcomes (case studies, dashboard) | `results/dashboard/{lists,saturdays}.parquet`, `labels.json`; `results/kg_v2/fixtypes/assignments.parquet`, `results/kg_v1/tickets/tickets.parquet` (recorded fix type and team) |
| baseline (b) | one column (`disk_pct`) of the telemetry daily table, the last reading in the 7 days before each Saturday (a light read: 1 thread, 3 GB limit) |
| case study readings | the 43 daily values of one reading for three PCs (same table, `ew.direct_daily.features.load_arrays`) |

**Check against the numbers in the brief: reproduced in part only, and the two numbers belong to two different score sets.**

| number | where it reproduces | result |
|---|---|---|
| direct 1% fleet list = **210** (of 1,127 tickets in the study window 9 Aug-6 Sep) | the whole-fleet scores above | **210** (and 99 at 0.25%, 338 at 5%, equal to the dashboard cache: 99 / 210 / 338). Full seven-day windows (1,359 tickets): 119 / 259 / 407 |
| direct top 3 = **1,158** (of 1,359) | not on the whole-fleet scores: they give **1,153** (any issue of the ticket; the dashboard, first issue only, 1,152) | the difference was already noted in `DASHBOARD.md` (the reports used the frame-built rows) |
| direct top 3 = 1,158 | the frame-built validation rows, `results/improve_v2/runs/base/cal.npy` through `ew.direct.measures.headline` | **1,158** (88,965 h); but its 1% fleet list is **240** (423 at 5%), not 210. The original registered run `direct_v1_A4` gives 1,168 / 257 / 427 |
| mixed F3 top 3 | whole-fleet scores | 1,139, equal to `COMPARE_V1.md` (1,139) |

So 1,158 and 210 cannot both come from one score file: 1,158 is the frame-built rows (65,943 weighted rows), 210 the whole-fleet weekly scores (about 289,000 PCs a Saturday). The figures need "% of PCs alerted" from 0.1% to 100%, which only the whole-fleet scores can give (the frame rows are a weighted sample), so **part 2 uses the whole-fleet scores**; the top-3 count there is 1,153 against 1,158. The saved scores are there and reproduce their own reported numbers (210 / 99 / 338, 1,152, 1,139), so I did not skip part 2; say if you want the frame-built world instead.

**Definitions** (the project's): a ticket is *predicted* when its PC is on the list and the list's named issue (the highest calibrated chance among the issues not already open) is one of the ticket's issues; hours = resolved minus opened, no cap, a ticket without a resolved time has no hours; a PC is *scorable* when it has 7 or more days with readings in the 43-day window; the list is cut at `round(share x scored PCs)` of that Saturday, ties by the order of the PC universe. Figures use the full seven days after each Saturday (1,359 scorable tickets, 108,181 h); the 210 check uses the study window. "All tickets" = the 1,798 tickets of the 8 issues opened in W32-W36 (131,374 h), whether or not their PC was scored. Random = random PCs naming a random issue (the diagonal of the gain curve for the model's stricter "right issue" measure).

## Findings worth knowing (validation, direct; full windows)

| list size | tickets predicted | % of tickets | % of hours | mixed (tickets) | random (tickets) |
|---|---|---|---|---|---|
| 0.1% of PCs | 56 | 4.1% | 0.6% | 63 | 0.2 |
| 1% | 259 | 19.1% | 4.7% | 225 | 1.9 |
| 5% | 407 | 29.9% | 12.3% | 376 | 9.3 |
| 10% | 525 | 38.6% | 16.3% | 447 | 18.6 |

- Days of warning (direct, 1%, days 0 to 6): 14, 18, 55, 54, 45, 38, 35 (median 3); at 5%: 19, 22, 82, 83, 74, 64, 63. Day 7 is empty (the window ends before it).
- Where the 1,798 tickets go at the 1% list: scorable 1,359 -> PC on the list 361 -> right issue in the PC's top 3 342 -> predicted 259 (hours 108,181 -> 7,890 -> 6,210 -> 5,041). At 5%: 624 -> 567 -> 407.
- Against simple rules, tickets whose PC is on the list (any issue): 1%: model 361, most tickets in the last 90 days 200, lowest free disk share 31, random 13.6; 5%: model 624, rule (a) 465, rule (b) 110, random 68. The rules name no issue; the model also names the right one (259 / 407).
- Calibration (direct, pooled over the 8 issues, 1,429 PC-weeks with a ticket): the lowest five deciles of calibrated chance hold 39 of them (2.7%), the top decile 1,000 (70%). In the top decile the mean calibrated chance (0.19%) is about twice the observed rate (0.086%): the lists rank well, but the chance itself runs high at the top on the validation weeks. At the very top of the Driver reinstall scores the isotonic step gives a 100% chance (case 2 shows one), which is a property of the calibration at the top end, not a certainty.
- Case studies: Disk and Driver tickets had the recorded fix type first and the team first; the Slow ticket had the team first but its recorded fix type was not in the top 3 (shown as it is, not swapped for a better one; the selection rule is written in the file).

Notes on the choices: baseline (a) counts all tickets of the PC in the population (any issue) in the 90 days before the Saturday, ties broken at random (seed 0); baseline (b) ranks by the highest used-disk share of the last reading in the 7 days before, PCs with no reading last. Calibration bins are ten equal-size groups of PC-weeks (as the earlier reliability tables), so most bins are at chance near zero. The fix types are shown by their code only (their cluster keywords come from close notes and are not copied into reports).

## CSV heads (reports/figures_data/val/)

```
gain_curve.csv (570 rows = 190 shares x direct, mixed, random)
method,pct_pcs_alerted,pcs_alerted,tickets_predicted,pct_tickets_predicted,hours_predicted,pct_hours_predicted
direct,0.1,1447,56.0,4.1207,619.72,0.5729
direct,0.2,2892,101.0,7.4319,1448.27,1.3387
direct,0.3,4338,131.0,9.6394,1472.74,1.3614

warning_days.csv (32 rows)
method,pct_pcs_alerted,days_of_warning,tickets_predicted,hours_predicted
direct,1.0,0,14,751.08
direct,1.0,1,18,147.50
direct,1.0,2,55,834.47

calibration.csv (180 rows = direct, mixed x 9 issue groups x 10 bins)
method,issue,bin,pc_weeks,chance_min,chance_max,mean_chance,observed_ticket_rate,pc_weeks_with_ticket
direct,all issues (pooled),1,1156762,0.0,0.0,0.0,8.64e-07,1
direct,all issues (pooled),2,1156762,0.0,4.72e-06,2.81e-06,8.64e-07,1
direct,all issues (pooled),3,1156761,4.72e-06,7.36e-06,5.57e-06,7.78e-06,9

missed_tickets.csv (24 rows)
method,pct_pcs_alerted,stage,tickets,pct_of_all_tickets,hours,pct_of_all_hours
direct,1.0,1 all tickets of the 8 issues,1798,100.0,131373.69,100.0
direct,1.0,2 PC was scorable that Saturday,1359,75.58,108181.25,82.35
direct,1.0,3 PC is on the list,361,20.08,7890.39,6.01

baselines.csv (16 rows)
method,pct_pcs_alerted,pcs_alerted,tickets_on_list,hours_on_list,pct_tickets_on_list,pct_hours_on_list,tickets_right_issue,hours_right_issue
(a) most tickets in the last 90 days,0.1,1447,39.0,1614.13,2.87,1.49,,
(b) lowest free disk share,0.1,1447,6.0,740.82,0.44,0.68,,
direct model,0.1,1447,76.0,629.78,5.59,0.58,56.0,619.72
```

`case_studies.md`: three cases (Disk, Driver, Slow) with week, share of the fleet, days of warning, the main reading's 43 daily values, top 3 reasons in plain words, likely fix against recorded fix type, and whether the team was first. No names, serials, users, ticket numbers or ticket text.

## The dashboard builder (part 3)

`src/dashboard/build.py`: static HTML, no server, standard library + pandas + numpy only (charts are inline SVG, one small inline script filters the list by issue). Pages: `index` (the week at a glance), `list` (the 1% list: rank, PC, likely issue, chance, two reasons, likely fix, team, what happened), `evidence` (gain curve, days of warning, funnel, baselines, calibration, all from the CSVs of part 2), `cases` (case studies). **Masking is on by default**: a PC is "PC <rank>", no PC key, no hardware model in any file; `--unmasked` adds the first 8 characters of the salted key and the hardware model. The build ends with a scan of all written files for a PC key and removes the pages if one is found in a masked build (found 0). The unmasked build was run once to a scratch folder to test the flag. A build with no figure data shows "not built yet" notes (tested). Options: `--week`, `--cache` (default `results/dashboard`; **23-D points this at the test weeks** with a `lists.parquet`, `saturdays.parquet`, `labels.json` of the same columns), `--figures`, `--design`, `--out`.

**`docs/dashboard_design/` does not exist** (no such folder, and step 23-D is not described in any file I may read), so the built-in page layout is used. If a file `docs/dashboard_design/<index|list|evidence|cases>.html` appears, it replaces the built-in page shell (`{{title}}`, `{{nav}}`, `{{body}}`, `{{week}}` are filled); anything else in the design has to be added to the builder in 23-D.

Sample week W36 (Saturday 5 Sep): 289,018 PCs scored, 2,890 on the 1% list, 14,451 on the 5% list the cache holds; 1.6 MB for `list.html`, 1.8 MB with the other pages. The outcome columns follow the study window to 6 Sep, so W36 has only 2 of its 7 days (6 tickets followed on the list); use the Evidence page for the full-window numbers.

**How to open it**

```
open reports/dashboard/W36/index.html          # from the project folder; any browser, no server
# rebuild (about 1 to 3 minutes while 21-W runs; masked):
PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build --week W36
```

## Open points

- The brief's two numbers (1,158 and 210) come from two score sets (see the check); part 2 uses the whole-fleet one. Decide which world the final figures and the thesis tables quote.
- `docs/dashboard_design/` and the description of step 23-D are needed before the layout is final.
- `configs/alert_tiers.yaml`, `src/ew/tiers_v1/` and the tier columns of the old dashboard cache (`results/dashboard/lists.parquet`: `tier`, `in_T`, `in_A`) are still there; the new pages do not use the tiers (only `in_W`, the top 1%).
- Case studies use fix method B3 (own last fix, else the hardware model's most common) because the learned ranker was not saved per alert.
