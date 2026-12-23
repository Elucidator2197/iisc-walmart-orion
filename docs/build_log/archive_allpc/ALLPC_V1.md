# ALLPC_V1: one early-warning model and one weekly list for all PCs (step 22d)

Company data only. No PC names, serial numbers, user names, ticket numbers or ticket text are in this file or in `reports/allpc_v1/`. Written 1 Nov 2026. Off VPN, no BigQuery, no new pull, no git, no tests, no gate, no `make audit`; one heavy process at a time; free disk stayed above 31 GB (floor 22 GB). The test weeks W37-W41 and the live weeks W42-W43 were not read or scored. Contest `allpc_v1`; code `src/ew/improve/i8_mac/` (`allpc_frame.py`, `allpc_world.py`, `allpc_run.py`, `allpc_report.py`, `improvement.py`); switch `I8`, mode `all_pcs`, in `configs/improvements.yaml`; results `results/allpc_v1/`; tables `reports/allpc_v1/` (`tables.md` holds every table). Read first: `MAC_V1.md`, `IMPROVE_V2.md`, `IMPROVEMENTS.md`, `MAC_SIGNALS_V1.md`; the new `docs/ARCHITECTURE.md` describes the system after this step.

## 0. The answer in short

- **The design.** The system is for PCs, not for one operating system. Stage 1 now scores every PC that users work on with **one input builder** (an input a PC type does not report is missing, not imputed; the PC type is one more input), **one XGBoost per issue** trained on all PCs together (W22-W31, step-16 setting), **one isotonic calibration** on all PCs together (W28-W31) and **one weekly list** ranking all PCs by calibrated chance with the per-issue budgets of 21b (a share of ALL eligible PCs). No platform split, no platform quota.
- **Rule and result.** Adopt the all-PC design if the Windows tickets inside it do not drop beyond the seed spread, whatever the Mac gain. They do not drop: the Windows tickets inside P1 / P2 catch **1,164 / 1,165 in the top 3 (BASE 1,158; BASE's five seeds 1,145-1,165), 277 / 290 at 1% (BASE 264; seeds 244-277) and 492 / 491 at 5% (BASE 462; seeds 462-494)**. P1's own five seeds: 1,152-1,167, 277-290, 484-497. The paired differences against BASE on the Windows tickets are +6 [-10, +21], +13 [-8, +34], +30 [+10, +50] (P1) and +7 [-7, +21], +26 [+7, +45], +29 [+9, +50] (P2). At the SAME ALERT COUNT as BASE (the share-of-all budget spends 13% (P1) and 23% (P2) more alerts) the Windows tickets are +3, +4, +6 (P1) and +2, -13, +11 (P2) tickets at 0.25%, 1%, 5% with every interval containing zero and every value inside the seed spread.
- **Chosen design: P2 (Windows + Macs + virtual machines)**, in `configs/improvements.yaml` as `I8` `enabled: true`, `mode: all_pcs`, `variant: P2`. P2 has one seed (P1 and P0 have five); P1 is the fallback (`variant: P1`) and passes the same rule with five seeds.
- **What the all-PC list buys.** All PCs of the arm: 1,673 scorable validation tickets (BASE 1,359). Top 3 1,386 (BASE 1,158), top 1 927 (786), caught 134 / 291 / 497 at 0.25% / 1% / 5% (BASE 118 / 264 / 462), median warning 3.8-3.9 days as BASE. Most of the extra top-3 count is naming, not alerts: Mac and VM tickets are named from the issue mix, while the list gives the 257 Mac tickets 0, 0 and 0-1 catches and the 57 VM tickets 1, 1 and 6 (a Mac or VM with a weak signal is ranked low, not excluded).
- **Windows ranking quality is unchanged (within 0.004) except Freezing +0.025 and Boot +0.012:** ROC-AUC on the Windows rows 0.900 / 0.716 / 0.833 / 0.849 / 0.910 / 0.936 / 0.868 / 0.934 (BASE, Slow ... Battery) against 0.900 / 0.741 / 0.837 / 0.861 / 0.911 / 0.935 / 0.864 / 0.935 inside P2.

## 1. The I8-off check (done first)

With `I8` in `configs/improvements.yaml` as `enabled: false` (its new setting `mode: all_pcs` added), the Windows pipeline run through the switches equals BASE: **maximum difference 0 over 14 outputs** (`reports/allpc_v1/check_i8_off.csv`: raw, out-of-fold and calibrated chances, fleet and per-issue lists at 0.25%, 1%, 5%, top-3 / top-1 naming, the step-21 ranker for fix type and team). As in step 22c the fit came from the fit cache of the 22b switches-off refit (13 s), and equals the registered scores. The all-PC machinery was checked the same way: **P0 run through it (own world builder, own list code) equals BASE's ticket vectors exactly** (`check_p0_reproduces_base.json`: difference 0 on top 3, top 1, 0.25%, 1%, 5%; 1,359 scorable tickets). The I8 module is not imported when the switch is off. After the decision I8 is `enabled: true`; the check was run before the switch was turned on.

## 2. Design details

- **Rows.** One row per PC per Saturday W22-W36 with 7 or more days of readings in the 43-day window ending the day before; label = a ticket of one of the 8 issues in [Saturday, +7 days); a PC with only a left-out device-issue ticket in the window is dropped; healthy rows 20 per case (training) and 50 (validation), matched on reading days, with weights; an issue the PC has open is never offered. Windows = the frame_v3b rows; Macs = the mac_v1 rows (active and retired); virtual machines = registry `virtual machine` and `virtual machine (retired)` (new rows by the same loop, which reproduces the Windows rows exactly). Other registry groups (chassis not among store PCs, not Windows, ambiguous names, no profile) are not in any arm.
- **Inputs (the unified layout, 1,061 columns).** The 924 inputs of the Windows frame (CORE 117, EVENTS 146, NEW 361, PRESENCE 188, PROFILE 63, HISTORY 49) computed by the same functions for any PC from the same tables, so a Mac or a VM gets its own value wherever its table reports one and a MISSING value otherwise; two PC-type inputs (`pf_platform__mac`, `pf_platform__vm`); and the Mac-only inputs (Apple model identifier one-hots, performance categories and memory pressure: 135 columns, missing on every other PC type). The PROFILE one-hots use the Windows vocabulary (a Mac or VM value outside it falls in 'other'). Built for Macs, the Windows-style columns equal the mac_v1 columns exactly where both exist (117 shared CORE columns, difference 0). **Not done:** an input that the Windows input rules dropped (for example the Wi-Fi readings, the performance summary) is not revived for the PC types that have it; the input rules were not re-run on the pooled rows, so that BASE's inputs and the Windows rows stay exactly as in BASE.
- **Missing, not imputed.** 460 (P1) and 474 (P2) columns are structurally missing for one PC type (missing in 90% or more of that type's training rows while another type has them) and are left to XGBoost as missing; the median imputer fills the others, as in BASE.
- **Model and list.** XGBoost per issue (learning rate 0.03, depth 3, 200 trees, positive weight healthy / case rows), 5 out-of-fold fits by pairs of weeks (a week is held out for every PC type together), isotonic calibration on the out-of-fold chances of W28-W31 of all PCs together; ONE list per Saturday: the per-issue lists of 21b L3 (the budget of each issue from the training yield) with budgets as a share of ALL the arm's eligible PCs: 0.25%, 1%, 5% of 288,838 (P0), 327,201 (P1) and 355,441 (P2) eligible PCs per validation Saturday (Windows 288,838, Macs 38,363, virtual machines 28,240). A ticket is caught when a list of one of its issues flags its PC.
- **Two budget definitions, both reported.** (i) The brief's: a share of ALL eligible PCs of the arm, so P1 spends 13% and P2 23% more alerts than P0 at the same percentage (5%: 14,442 alerts a Saturday for P0, 16,360 for P1, 17,772 for P2). (ii) 'Same alert count as P0': the same budget shares computed on the Windows PCs, so every arm spends exactly the alerts of BASE. The decision uses (i) as asked; (ii) is the check that the Windows gain is not just more alerts.
- **Measures.** Over ALL tickets of each arm's population (scorable = the PC has a row), with the PC type only as a breakdown row; paired against P0 on the Windows tickets (P0's tickets) and on the all-PC totals; seeds 0 to 4 for P0 (the cached fits of 22b) and P1, seed 0 for P2.


## 3. Reading the tables

- **Population (table 1).** P0 1,359 scorable validation tickets (1,425 on Windows PCs, 66 without 7 reading days); P1 adds 257 Mac tickets (53 without a row); P2 adds 57 VM tickets (58, 1 without a row). Registry PCs: 358,733 Windows (313,613 active, 45,120 retired), 47,592 Macs, 29,749 VMs. Training cases 3,411 / +540 / +258; validation cases 1,293 / +254 / +55.
- **Headline over all PCs (table 2).** The all-PC totals rise because more tickets are in the population; the comparison that matters for Windows is table 4. Days of warning are unchanged (3.8-3.9 median).
- **Breakdown by PC type (table 3).** In P1 / P2 the Windows rows are the Windows tickets inside the one list; the Mac rows show naming (182 of 257 in the top 3, 101-105 in the top 1) but almost no list catches (1 at 5%); the VM rows show naming 39 of 57 in the top 3 and list catches 1, 1, 6 at 0.25% / 1% / 5%. The one list does not reserve places for any PC type; the Mac and VM numbers are what their signals earn.
- **Windows paired check (table 4).** No Windows measure falls below BASE. At the budget of the brief the P1 and P2 gains at 5% (+30, +29) are about the size of the gap between BASE's registered seed and its other seeds (BASE's seed 0 is a low draw: +19 to +32 at 5%, `IMPROVE_V2.md`), so they are not claimed as a gain; they are not a loss. At the same alert count the Windows tickets are within +-13 of BASE.
- **Seed spread (table 5).** P0: top 3 1,145-1,165, 1% 244-277, 5% 462-494. P1 (main list): 1,152-1,167, 277-290, 484-497; (same alerts): 1,152-1,167, 251-270, 455-477. The lowest P1 value at the same alert count (455 at 5%, seed 2) is 7 below BASE's lowest seed (462) and the P1 mean (466) is above it; the rule uses seed 0 and the mean of the seeds, both pass. P2 has one seed (1,165 / 290 / 491 main; 1,165 / 251 / 473 same alerts).
- **Per issue and ROC-AUC (tables 6-7).** Inside the all-PC model the Windows rows keep their ROC-AUC. The Mac rows: Slow 0.60, Freezing 0.53, Crash 0.63, Boot 0.53, Disk 0.73, Wi-Fi 0.57, Battery 0.59; the VM rows (few positives): Slow 0.80, Disk 0.81, Boot 0.75. The budgets move a little: at 5% P2 gives Slow 3.55%, Disk 0.8%, Driver 0.4% against 4.15%, 0.225%, 0.35% for P0 (the Disk list gets more room: 0.8% against 0.225%).

## 4. Decision

Rule (written in the brief): adopt P1 (or P2) as THE stage-1 design if the Windows tickets inside it do not drop beyond the seed spread, whatever the Mac gain. Applied: the Windows tickets inside the list must not fall below the lowest of BASE's five single seeds on top 3 (1,145), caught at 1% (244) and caught at 5% (462), for seed 0 and, where five seeds exist, for their mean.

| arm | Windows top 3 / 1% / 5% (seed 0) | mean of the seeds | rule |
|---|---|---|---|
| P0 BASE | 1,158 / 264 / 462 | 1,155 / 264 / 483 | reference (minimum of seeds 1,145 / 244 / 462) |
| P1 | 1,164 / 277 / 492 | 1,160 / 283 / 490 | passes |
| P2 | 1,165 / 290 / 491 | one seed | passes |
| P1, same alert count | 1,164 / 268 / 468 | 1,160 / 261 / 466 | passes |
| P2, same alert count | 1,165 / 251 / 473 | one seed | passes |

**Chosen: P2.** `configs/improvements.yaml`: `I8: enabled: true, settings: {mode: all_pcs, variant: P2}`. P1 is the same design without the virtual machines (`variant: P1`). The Mac gain is not a criterion; it is small: Mac tickets are named in the top 3 at the issue-mix level and almost never caught by the list (`MAC_V1.md`, `MAC_SIGNALS_V1.md`: Orion holds no Mac failure signal).

## 5. What this changes and what it does not

- Stage 1 reads as one system for all PCs (`docs/ARCHITECTURE.md`). Per-platform numbers appear as breakdown rows only.
- The step-22c findings stand as findings about signal, not as a design: a separate Mac model and a platform split of the budget did not help (`MAC_V1.md`); the all-PC design does not need them.
- The list now spends more alerts at the same percentage (13% more in P1, 23% more in P2); the alert tiers (`alert_tiers.yaml`) state budgets as a share of Windows PCs, so the owner decides whether the percentages stay shares of all PCs or shares of the Windows count (table 'same alert count').
- **Not done / caveats.** P2 has one seed. The input rules were not re-run on the pooled rows (BASE's 924 inputs stay as they are; inputs that only a Mac or a VM could use are not revived except the Mac-only group of mac_v1). The 5-seed spread of P1 is measured on the same validation weeks as everything else. The step-22c scope audit (`MAC_V1.md` section 2) still stands: the registry groups `chassis type not among store PCs`, `not Windows`, `ambiguous name`, `no profile` and the retired groups other than Windows, Mac and VM are in no arm. The I1 triage and the knowledge graph (stage 2) were not changed.

## 6. Files

`src/ew/improve/i8_mac/{allpc_settings,allpc_frame,allpc_world,allpc_run,allpc_report,improvement}.py`; `configs/improvements.yaml` (I8 on); `configs/experiments/allpc_v1_*.yaml` (11 experiments and registry rows: P0 and P1 seeds 0-4, P2 seed 0); `results/allpc_v1/{frame_vm,unified,fits via results/mac_v1/fits,runs}`; `reports/allpc_v1/` (`tables.md`, `decision.json`, `check_i8_off.*`, `check_p0_reproduces_base.json`, `table_*.csv`). Commands: `python -m ew.improve.i8_mac allpc-frame`, `allpc all`, `allpc P1 0`; the report: `allpc_report.run()`.

# Appendix: every table (also in `reports/allpc_v1/tables.md`)

### Population of each arm (validation W32-W36)
| arm | pc_type | registry_pcs | train_rows | train_cases | validation_rows | validation_cases | validation_tickets_of_the_8_issues | validation_tickets_with_a_row | scorable_hours | tickets_without_a_row_7_days_rule |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | Windows | 358733 | 71631 | 3411 | 65943 | 1293 | 1425 | 1359 | 108,181 | 66 |
| P1 | Windows | 358733 | 71631 | 3411 | 65943 | 1293 | 1425 | 1359 | 108,181 | 66 |
| P1 | Mac | 47592 | 11340 | 540 | 12954 | 254 | 310 | 257 | 11,693 | 53 |
| P2 | Windows | 358733 | 71631 | 3411 | 65943 | 1293 | 1425 | 1359 | 108,181 | 66 |
| P2 | Mac | 47592 | 11340 | 540 | 12954 | 254 | 310 | 257 | 11,693 | 53 |
| P2 | Virtual machine | 29749 | 5418 | 258 | 2761 | 55 | 58 | 57 | 4,654 | 1 |

### Headline over all PCs of each arm (seed 0)
| arm | list budget | scorable_tickets | scorable_hours | h3_tickets | h3_hours | h1_tickets | h1_hours | c025_tickets | c025_hours | c025_median_days_of_warning | c1_tickets | c1_hours | c1_median_days_of_warning | c5_tickets | c5_hours | c5_median_days_of_warning |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 = BASE (Windows only) | share of ALL eligible PCs | 1359 | 108,181.3 | 1,158 [1,084, 1,235] | 88,965 [75,886, 102,483] | 786 [725, 850] | 49,653 [39,867, 60,811] | 118 [94, 143] | 1,628 [968, 2,346] | 3.8 | 264 [227, 306] | 6,246 [3,807, 9,320] | 3.8 | 462 [415, 519] | 14,009 [9,775, 18,720] | 3.9 |
| P1 = all PCs (Windows + Macs) | share of ALL eligible PCs | 1616 | 119,874.6 | 1,346 [1,267, 1,430] | 102,964 [88,722, 117,824] | 906 [839, 972] | 55,634 [45,842, 66,032] | 133 [107, 161] | 1,566 [932, 2,287] | 3.8 | 277 [237, 320] | 5,617 [3,329, 8,624] | 3.8 | 493 [443, 549] | 15,970 [11,618, 21,147] | 3.9 |
| P1 = all PCs (Windows + Macs) | same alert count as P0 | 1616 | 119,874.6 | 1,346 [1,267, 1,430] | 102,964 [88,722, 117,824] | 906 [839, 972] | 55,634 [45,842, 66,032] | 121 [95, 148] | 1,559 [926, 2,282] | 3.8 | 268 [227, 311] | 5,408 [3,182, 8,307] | 3.8 | 469 [421, 526] | 14,548 [10,194, 19,778] | 3.9 |
| P2 = P1 + virtual machines | share of ALL eligible PCs | 1673 | 124,529.0 | 1,386 [1,306, 1,470] | 104,366 [90,667, 119,693] | 927 [865, 992] | 56,935 [47,199, 67,392] | 134 [108, 163] | 1,379 [764, 2,047] | 3.8 | 291 [252, 336] | 5,964 [3,793, 8,559] | 3.9 | 497 [447, 554] | 18,748 [13,783, 24,225] | 3.9 |
| P2 = P1 + virtual machines | same alert count as P0 | 1673 | 124,529.0 | 1,386 [1,306, 1,470] | 104,366 [90,667, 119,693] | 927 [865, 992] | 56,935 [47,199, 67,392] | 121 [96, 149] | 1,375 [758, 2,055] | 3.8 | 252 [214, 293] | 5,211 [3,190, 7,569] | 3.9 | 479 [432, 536] | 16,302 [12,147, 21,324] | 3.9 |

### Breakdown by PC type (tickets inside the arm's list)
| arm | list | pc_type | scorable_tickets | scorable_hours | h3_tickets | h3_tickets_ci | h3_hours | h1_tickets | h1_tickets_ci | h1_hours | c025_tickets | c025_tickets_ci | c025_hours | c1_tickets | c1_tickets_ci | c1_hours | c5_tickets | c5_tickets_ci | c5_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 = BASE (Windows only) | main | All PCs of the arm | 1359 | 108,181 | 1,158.0 | 1,158 [1,084, 1,235] | 88,965.1 | 786.0 | 786 [725, 850] | 49,653.1 | 118.0 | 118 [94, 143] | 1,627.9 | 264.0 | 264 [227, 306] | 6,245.8 | 462.0 | 462 [415, 519] | 14,008.7 |
| P0 = BASE (Windows only) | main | Windows | 1359 | 108,181 | 1,158.0 | 1,158 [1,084, 1,235] | 88,965.1 | 786.0 | 786 [725, 850] | 49,653.1 | 118.0 | 118 [94, 143] | 1,627.9 | 264.0 | 264 [227, 306] | 6,245.8 | 462.0 | 462 [415, 519] | 14,008.7 |
| P1 = all PCs (Windows + Macs) | main | All PCs of the arm | 1616 | 119,875 | 1,346.0 | 1,346 [1,267, 1,430] | 102,964.2 | 906.0 | 906 [839, 972] | 55,634.0 | 133.0 | 133 [107, 161] | 1,566.0 | 277.0 | 277 [237, 320] | 5,617.4 | 493.0 | 493 [443, 549] | 15,969.8 |
| P1 = all PCs (Windows + Macs) | main | Windows | 1359 | 108,181 | 1,164.0 | 1,164 [1,089, 1,242] | 93,634.5 | 801.0 | 801 [738, 867] | 49,957.6 | 133.0 | 133 [107, 161] | 1,566.0 | 277.0 | 277 [237, 320] | 5,617.4 | 492.0 | 492 [443, 549] | 15,969.8 |
| P1 = all PCs (Windows + Macs) | main | Mac | 257 | 11,693 | 182.0 | 182 [156, 211] | 9,329.6 | 105.0 | 105 [85, 126] | 5,676.3 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 | 1.0 | 1 [0, 4] | 0.0 |
| P1 = all PCs (Windows + Macs) | eq | All PCs of the arm | 1616 | 119,875 | 1,346.0 | 1,346 [1,267, 1,430] | 102,964.2 | 906.0 | 906 [839, 972] | 55,634.0 | 120.5 | 121 [95, 148] | 1,559.5 | 268.0 | 268 [227, 311] | 5,408.0 | 469.0 | 469 [421, 526] | 14,548.3 |
| P1 = all PCs (Windows + Macs) | eq | Windows | 1359 | 108,181 | 1,164.0 | 1,164 [1,089, 1,242] | 93,634.5 | 801.0 | 801 [738, 867] | 49,957.6 | 120.5 | 121 [95, 148] | 1,559.5 | 268.0 | 268 [227, 311] | 5,408.0 | 468.0 | 468 [419, 524] | 14,548.3 |
| P1 = all PCs (Windows + Macs) | eq | Mac | 257 | 11,693 | 182.0 | 182 [156, 211] | 9,329.6 | 105.0 | 105 [85, 126] | 5,676.3 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 | 1.0 | 1 [0, 4] | 0.0 |
| P2 = P1 + virtual machines | main | All PCs of the arm | 1673 | 124,529 | 1,386.0 | 1,386 [1,306, 1,470] | 104,366.2 | 927.0 | 927 [865, 992] | 56,934.7 | 134.0 | 134 [108, 163] | 1,378.6 | 290.8 | 291 [252, 336] | 5,963.9 | 497.0 | 497 [447, 554] | 18,748.0 |
| P2 = P1 + virtual machines | main | Windows | 1359 | 108,181 | 1,165.0 | 1,165 [1,088, 1,246] | 92,898.0 | 801.0 | 801 [741, 865] | 49,792.7 | 133.0 | 133 [107, 163] | 1,376.5 | 289.8 | 290 [251, 335] | 5,961.9 | 491.0 | 491 [442, 547] | 18,041.2 |
| P2 = P1 + virtual machines | main | Mac | 257 | 11,693 | 182.0 | 182 [155, 209] | 9,314.6 | 101.0 | 101 [82, 122] | 5,665.5 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 |
| P2 = P1 + virtual machines | main | Virtual machine | 57 | 4,654 | 39.0 | 39 [26, 53] | 2,153.6 | 25.0 | 25 [16, 35] | 1,476.6 | 1.0 | 1 [0, 3] | 2.0 | 1.0 | 1 [0, 3] | 2.0 | 6.0 | 6 [1, 11] | 706.7 |
| P2 = P1 + virtual machines | eq | All PCs of the arm | 1673 | 124,529 | 1,386.0 | 1,386 [1,306, 1,470] | 104,366.2 | 927.0 | 927 [865, 992] | 56,934.7 | 121.0 | 121 [96, 149] | 1,374.9 | 252.0 | 252 [214, 293] | 5,210.9 | 479.0 | 479 [432, 536] | 16,302.3 |
| P2 = P1 + virtual machines | eq | Windows | 1359 | 108,181 | 1,165.0 | 1,165 [1,088, 1,246] | 92,898.0 | 801.0 | 801 [741, 865] | 49,792.7 | 120.0 | 120 [95, 148] | 1,372.8 | 251.0 | 251 [213, 292] | 5,208.9 | 473.0 | 473 [426, 529] | 15,595.6 |
| P2 = P1 + virtual machines | eq | Mac | 257 | 11,693 | 182.0 | 182 [155, 209] | 9,314.6 | 101.0 | 101 [82, 122] | 5,665.5 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 | 0.0 | 0 [0, 0] | 0.0 |
| P2 = P1 + virtual machines | eq | Virtual machine | 57 | 4,654 | 39.0 | 39 [26, 53] | 2,153.6 | 25.0 | 25 [16, 35] | 1,476.6 | 1.0 | 1 [0, 3] | 2.0 | 1.0 | 1 [0, 3] | 2.0 | 6.0 | 6 [1, 11] | 706.7 |

### Paired against P0 (differences, tickets and hours, 95% interval)
| arm | list budget | scope | h3_tickets | h3_hours | h1_tickets | h1_hours | c025_tickets | c025_hours | c1_tickets | c1_hours | c5_tickets | c5_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 = all PCs (Windows + Macs) | share of ALL eligible PCs | Windows tickets (P0's tickets) | 6 [-10, 21] | 4,669 [1,102, 8,633] | 15 [-7, 36] | 305 [-4,271, 4,602] | 15 [4, 27] | -62 [-234, 54] | 13 [-8, 34] | -628 [-3,528, 2,562] | 30 [10, 50] | 1,961 [-346, 5,021] |
| P1 = all PCs (Windows + Macs) | share of ALL eligible PCs | all-PC totals of the arm | 188 [158, 219] | 13,999 [9,350, 19,283] | 120 [88, 149] | 5,981 [504, 11,072] | 15 [4, 27] | -62 [-234, 54] | 13 [-8, 34] | -628 [-3,528, 2,562] | 31 [12, 53] | 1,961 [-346, 5,021] |
| P1 = all PCs (Windows + Macs) | same alert count as P0 | Windows tickets (P0's tickets) | 6 [-10, 21] | 4,669 [1,102, 8,633] | 15 [-7, 36] | 305 [-4,271, 4,602] | 3 [-9, 14] | -68 [-243, 47] | 4 [-16, 26] | -838 [-3,720, 2,414] | 6 [-13, 24] | 540 [-1,610, 3,394] |
| P1 = all PCs (Windows + Macs) | same alert count as P0 | all-PC totals of the arm | 188 [158, 219] | 13,999 [9,350, 19,283] | 120 [88, 149] | 5,981 [504, 11,072] | 3 [-9, 14] | -68 [-243, 47] | 4 [-16, 26] | -838 [-3,720, 2,414] | 7 [-11, 27] | 540 [-1,610, 3,394] |
| P2 = P1 + virtual machines | share of ALL eligible PCs | Windows tickets (P0's tickets) | 7 [-7, 21] | 3,933 [484, 7,678] | 15 [-10, 39] | 140 [-4,472, 4,588] | 15 [0, 29] | -251 [-555, -13] | 26 [7, 45] | -284 [-2,339, 1,272] | 29 [9, 50] | 4,033 [1,098, 7,482] |
| P2 = P1 + virtual machines | share of ALL eligible PCs | all-PC totals of the arm | 228 [193, 261] | 15,401 [10,672, 20,995] | 141 [106, 175] | 7,282 [1,698, 12,754] | 16 [1, 30] | -249 [-555, -9] | 27 [9, 46] | -282 [-2,333, 1,272] | 35 [15, 56] | 4,739 [1,647, 8,305] |
| P2 = P1 + virtual machines | same alert count as P0 | Windows tickets (P0's tickets) | 7 [-7, 21] | 3,933 [484, 7,678] | 15 [-10, 39] | 140 [-4,472, 4,588] | 2 [-13, 16] | -255 [-525, -74] | -13 [-30, 4] | -1,037 [-3,241, 590] | 11 [-10, 32] | 1,587 [-587, 3,966] |
| P2 = P1 + virtual machines | same alert count as P0 | all-PC totals of the arm | 228 [193, 261] | 15,401 [10,672, 20,995] | 141 [106, 175] | 7,282 [1,698, 12,754] | 3 [-12, 17] | -253 [-523, -71] | -12 [-29, 5] | -1,035 [-3,239, 590] | 17 [-5, 38] | 2,294 [10, 4,858] |

### Seed spread (tickets, main list unless the list column says eq)
| arm | seed | list | windows_h3 | windows_h1 | windows_c025 | windows_c1 | windows_c5 | all_h3 | all_c1 | all_c5 |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 0 | main | 1,158.0 | 786.0 | 118.0 | 264.0 | 462.0 | 1,158.0 | 264.0 | 462.0 |
| P0 | 1 | main | 1,148.0 | 779.0 | 117.0 | 244.0 | 489.0 | 1,148.0 | 244.0 | 489.0 |
| P0 | 2 | main | 1,165.0 | 792.0 | 120.0 | 270.0 | 494.0 | 1,165.0 | 270.0 | 494.0 |
| P0 | 3 | main | 1,157.0 | 780.0 | 114.0 | 267.0 | 488.0 | 1,157.0 | 267.0 | 488.0 |
| P0 | 4 | main | 1,145.0 | 781.0 | 107.6 | 277.0 | 481.0 | 1,145.0 | 277.0 | 481.0 |
| P1 | 0 | main | 1,164.0 | 801.0 | 133.0 | 277.0 | 492.0 | 1,346.0 | 277.0 | 493.0 |
| P1 | 0 | eq | 1,164.0 | 801.0 | 120.5 | 268.0 | 468.0 | 1,346.0 | 268.0 | 469.0 |
| P1 | 1 | main | 1,167.0 | 802.0 | 127.0 | 284.2 | 497.0 | 1,348.0 | 285.2 | 498.0 |
| P1 | 1 | eq | 1,167.0 | 802.0 | 123.2 | 258.0 | 477.0 | 1,348.0 | 259.0 | 478.0 |
| P1 | 2 | main | 1,159.0 | 795.0 | 122.4 | 290.0 | 486.0 | 1,342.0 | 290.0 | 486.0 |
| P1 | 2 | eq | 1,159.0 | 795.0 | 117.0 | 251.0 | 455.0 | 1,342.0 | 251.0 | 455.0 |
| P1 | 3 | main | 1,160.0 | 791.0 | 131.0 | 280.0 | 484.0 | 1,339.0 | 280.0 | 485.0 |
| P1 | 3 | eq | 1,160.0 | 791.0 | 126.0 | 259.0 | 462.0 | 1,339.0 | 259.0 | 463.0 |
| P1 | 4 | main | 1,152.0 | 810.0 | 137.5 | 283.0 | 493.0 | 1,330.0 | 283.0 | 494.0 |
| P1 | 4 | eq | 1,152.0 | 810.0 | 132.3 | 270.0 | 470.0 | 1,330.0 | 270.0 | 471.0 |

### ROC-AUC and average precision per issue
| arm | platform | issue | positive_rows | roc_auc | average_precision |
|---|---|---|---|---|---|
| P0 = BASE (Windows only) | All PCs | Slow | 614 | 0.900 | 0.0106 |
| P0 = BASE (Windows only) | All PCs | Freezing | 150 | 0.716 | 0.0004 |
| P0 = BASE (Windows only) | All PCs | Crash | 106 | 0.833 | 0.0005 |
| P0 = BASE (Windows only) | All PCs | Boot | 94 | 0.849 | 0.0004 |
| P0 = BASE (Windows only) | All PCs | Disk | 169 | 0.910 | 0.0277 |
| P0 = BASE (Windows only) | All PCs | Driver | 215 | 0.936 | 0.0084 |
| P0 = BASE (Windows only) | All PCs | Wi-Fi | 67 | 0.868 | 0.0004 |
| P0 = BASE (Windows only) | All PCs | Battery | 24 | 0.934 | 0.0006 |
| P0 = BASE (Windows only) | Windows | Slow | 614 | 0.900 | 0.0106 |
| P0 = BASE (Windows only) | Windows | Freezing | 150 | 0.716 | 0.0004 |
| P0 = BASE (Windows only) | Windows | Crash | 106 | 0.833 | 0.0005 |
| P0 = BASE (Windows only) | Windows | Boot | 94 | 0.849 | 0.0004 |
| P0 = BASE (Windows only) | Windows | Disk | 169 | 0.910 | 0.0277 |
| P0 = BASE (Windows only) | Windows | Driver | 215 | 0.936 | 0.0084 |
| P0 = BASE (Windows only) | Windows | Wi-Fi | 67 | 0.868 | 0.0004 |
| P0 = BASE (Windows only) | Windows | Battery | 24 | 0.934 | 0.0006 |
| P1 = all PCs (Windows + Macs) | All PCs | Slow | 715 | 0.877 | 0.0094 |
| P1 = all PCs (Windows + Macs) | All PCs | Freezing | 194 | 0.716 | 0.0006 |
| P1 = all PCs (Windows + Macs) | All PCs | Crash | 125 | 0.818 | 0.0044 |
| P1 = all PCs (Windows + Macs) | All PCs | Boot | 145 | 0.831 | 0.0003 |
| P1 = all PCs (Windows + Macs) | All PCs | Disk | 189 | 0.894 | 0.0226 |
| P1 = all PCs (Windows + Macs) | All PCs | Driver | 217 | 0.936 | 0.0169 |
| P1 = all PCs (Windows + Macs) | All PCs | Wi-Fi | 89 | 0.840 | 0.0005 |
| P1 = all PCs (Windows + Macs) | All PCs | Battery | 37 | 0.901 | 0.0003 |
| P1 = all PCs (Windows + Macs) | Windows | Slow | 614 | 0.900 | 0.0106 |
| P1 = all PCs (Windows + Macs) | Windows | Freezing | 150 | 0.732 | 0.0071 |
| P1 = all PCs (Windows + Macs) | Windows | Crash | 106 | 0.838 | 0.0051 |
| P1 = all PCs (Windows + Macs) | Windows | Boot | 94 | 0.861 | 0.0004 |
| P1 = all PCs (Windows + Macs) | Windows | Disk | 169 | 0.912 | 0.0252 |
| P1 = all PCs (Windows + Macs) | Windows | Driver | 215 | 0.937 | 0.0171 |
| P1 = all PCs (Windows + Macs) | Windows | Wi-Fi | 67 | 0.869 | 0.0006 |
| P1 = all PCs (Windows + Macs) | Windows | Battery | 24 | 0.936 | 0.0005 |
| P1 = all PCs (Windows + Macs) | Mac | Slow | 101 | 0.599 | 0.0009 |
| P1 = all PCs (Windows + Macs) | Mac | Freezing | 44 | 0.526 | 0.0005 |
| P1 = all PCs (Windows + Macs) | Mac | Crash | 19 | 0.629 | 0.0007 |
| P1 = all PCs (Windows + Macs) | Mac | Boot | 51 | 0.526 | 0.0003 |
| P1 = all PCs (Windows + Macs) | Mac | Disk | 20 | 0.733 | 0.0013 |
| P1 = all PCs (Windows + Macs) | Mac | Driver | 2 | 0.614 | 0.0000 |
| P1 = all PCs (Windows + Macs) | Mac | Wi-Fi | 22 | 0.565 | 0.0002 |
| P1 = all PCs (Windows + Macs) | Mac | Battery | 13 | 0.586 | 0.0001 |
| P2 = P1 + virtual machines | All PCs | Slow | 739 | 0.874 | 0.0089 |
| P2 = P1 + virtual machines | All PCs | Freezing | 204 | 0.707 | 0.0008 |
| P2 = P1 + virtual machines | All PCs | Crash | 131 | 0.815 | 0.0004 |
| P2 = P1 + virtual machines | All PCs | Boot | 153 | 0.827 | 0.0003 |
| P2 = P1 + virtual machines | All PCs | Disk | 197 | 0.889 | 0.0190 |
| P2 = P1 + virtual machines | All PCs | Driver | 219 | 0.935 | 0.0118 |
| P2 = P1 + virtual machines | All PCs | Wi-Fi | 93 | 0.831 | 0.0005 |
| P2 = P1 + virtual machines | All PCs | Battery | 37 | 0.907 | 0.0003 |
| P2 = P1 + virtual machines | Windows | Slow | 614 | 0.900 | 0.0105 |
| P2 = P1 + virtual machines | Windows | Freezing | 150 | 0.741 | 0.0137 |
| P2 = P1 + virtual machines | Windows | Crash | 106 | 0.837 | 0.0005 |
| P2 = P1 + virtual machines | Windows | Boot | 94 | 0.861 | 0.0003 |
| P2 = P1 + virtual machines | Windows | Disk | 169 | 0.911 | 0.0239 |
| P2 = P1 + virtual machines | Windows | Driver | 215 | 0.935 | 0.0120 |
| P2 = P1 + virtual machines | Windows | Wi-Fi | 67 | 0.864 | 0.0006 |
| P2 = P1 + virtual machines | Windows | Battery | 24 | 0.935 | 0.0005 |
| P2 = P1 + virtual machines | Mac | Slow | 101 | 0.601 | 0.0009 |
| P2 = P1 + virtual machines | Mac | Freezing | 44 | 0.518 | 0.0005 |
| P2 = P1 + virtual machines | Mac | Crash | 19 | 0.632 | 0.0031 |
| P2 = P1 + virtual machines | Mac | Boot | 51 | 0.519 | 0.0004 |
| P2 = P1 + virtual machines | Mac | Disk | 20 | 0.725 | 0.0009 |
| P2 = P1 + virtual machines | Mac | Driver | 2 | 0.527 | 0.0000 |
| P2 = P1 + virtual machines | Mac | Wi-Fi | 22 | 0.570 | 0.0002 |
| P2 = P1 + virtual machines | Mac | Battery | 13 | 0.579 | 0.0001 |
| P2 = P1 + virtual machines | Virtual machine | Slow | 24 | 0.795 | 0.0010 |
| P2 = P1 + virtual machines | Virtual machine | Freezing | 10 | 0.365 | 0.0001 |
| P2 = P1 + virtual machines | Virtual machine | Crash | 6 | 0.829 | 0.0003 |
| P2 = P1 + virtual machines | Virtual machine | Boot | 8 | 0.750 | 0.0004 |
| P2 = P1 + virtual machines | Virtual machine | Disk | 8 | 0.806 | 0.1256 |
| P2 = P1 + virtual machines | Virtual machine | Driver | 2 | 0.723 | 0.0010 |
| P2 = P1 + virtual machines | Virtual machine | Wi-Fi | 4 | 0.597 | 0.0001 |
| P2 = P1 + virtual machines | Virtual machine | Battery | 0 |  |  |

### Per issue (main list, tickets by first issue)
| arm | platform | issue | scorable_tickets | scorable_hours | h3_tickets | h3_hours | h1_tickets | h1_hours | c025_tickets | c025_hours | c1_tickets | c1_hours | c5_tickets | c5_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 = BASE (Windows only) | All PCs | Slow | 637 | 35,617.7 | 632.0 | 35,398.3 | 520.0 | 27,938.3 | 52.0 | 35.6 | 176.0 | 3,983.5 | 320.0 | 11,467.7 |
| P0 = BASE (Windows only) | All PCs | Freezing | 101 | 28,971.5 | 75.0 | 26,261.3 | 38.0 | 12,446.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | All PCs | Crash | 75 | 16,066.2 | 50.0 | 11,458.0 | 3.0 | 2,323.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | All PCs | Boot | 77 | 6,425.8 | 37.0 | 4,376.2 | 1.0 | 53.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | All PCs | Disk | 166 | 9,854.2 | 139.0 | 6,529.7 | 126.0 | 4,998.8 | 56.0 | 1,588.8 | 70.0 | 2,256.5 | 70.0 | 2,256.5 |
| P0 = BASE (Windows only) | All PCs | Driver | 225 | 5,580.0 | 202.0 | 3,893.8 | 98.0 | 1,893.8 | 10.0 | 3.6 | 18.0 | 5.7 | 69.0 | 27.9 |
| P0 = BASE (Windows only) | All PCs | Wi-Fi | 57 | 4,859.1 | 11.0 | 827.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 256.6 |
| P0 = BASE (Windows only) | All PCs | Battery | 21 | 806.9 | 12.0 | 220.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | Windows | Slow | 637 | 35,617.7 | 632.0 | 35,398.3 | 520.0 | 27,938.3 | 52.0 | 35.6 | 176.0 | 3,983.5 | 320.0 | 11,467.7 |
| P0 = BASE (Windows only) | Windows | Freezing | 101 | 28,971.5 | 75.0 | 26,261.3 | 38.0 | 12,446.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | Windows | Crash | 75 | 16,066.2 | 50.0 | 11,458.0 | 3.0 | 2,323.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | Windows | Boot | 77 | 6,425.8 | 37.0 | 4,376.2 | 1.0 | 53.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P0 = BASE (Windows only) | Windows | Disk | 166 | 9,854.2 | 139.0 | 6,529.7 | 126.0 | 4,998.8 | 56.0 | 1,588.8 | 70.0 | 2,256.5 | 70.0 | 2,256.5 |
| P0 = BASE (Windows only) | Windows | Driver | 225 | 5,580.0 | 202.0 | 3,893.8 | 98.0 | 1,893.8 | 10.0 | 3.6 | 18.0 | 5.7 | 69.0 | 27.9 |
| P0 = BASE (Windows only) | Windows | Wi-Fi | 57 | 4,859.1 | 11.0 | 827.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 256.6 |
| P0 = BASE (Windows only) | Windows | Battery | 21 | 806.9 | 12.0 | 220.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | All PCs | Slow | 739 | 41,473.3 | 735.0 | 41,271.3 | 631.0 | 35,518.3 | 62.0 | 45.3 | 140.0 | 1,772.5 | 316.0 | 10,875.0 |
| P1 = all PCs (Windows + Macs) | All PCs | Freezing | 138 | 30,259.5 | 105.0 | 29,409.5 | 39.0 | 10,428.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | All PCs | Crash | 92 | 17,967.3 | 62.0 | 14,258.5 | 4.0 | 2,936.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | All PCs | Boot | 125 | 7,513.9 | 78.0 | 4,990.6 | 8.0 | 240.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | All PCs | Disk | 185 | 10,145.8 | 142.0 | 6,933.5 | 126.0 | 4,859.5 | 56.0 | 1,515.7 | 77.0 | 2,760.3 | 98.0 | 3,976.1 |
| P1 = all PCs (Windows + Macs) | All PCs | Driver | 227 | 5,582.9 | 200.0 | 4,198.6 | 98.0 | 1,650.0 | 15.0 | 5.0 | 59.0 | 24.6 | 78.0 | 58.7 |
| P1 = all PCs (Windows + Macs) | All PCs | Wi-Fi | 77 | 5,797.4 | 13.0 | 1,684.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1,059.9 | 1.0 | 1,059.9 |
| P1 = all PCs (Windows + Macs) | All PCs | Battery | 33 | 1,134.4 | 11.0 | 218.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Windows | Slow | 637 | 35,617.7 | 633.0 | 35,415.7 | 535.0 | 30,068.9 | 62.0 | 45.3 | 140.0 | 1,772.5 | 315.0 | 10,875.0 |
| P1 = all PCs (Windows + Macs) | Windows | Freezing | 101 | 28,971.5 | 79.0 | 28,125.3 | 36.0 | 10,278.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Windows | Crash | 75 | 16,066.2 | 57.0 | 12,957.2 | 4.0 | 2,936.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Windows | Boot | 77 | 6,425.8 | 35.0 | 4,153.4 | 3.0 | 164.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Windows | Disk | 166 | 9,854.2 | 139.0 | 6,933.4 | 125.0 | 4,859.5 | 56.0 | 1,515.7 | 77.0 | 2,760.3 | 98.0 | 3,976.1 |
| P1 = all PCs (Windows + Macs) | Windows | Driver | 225 | 5,580.0 | 200.0 | 4,198.6 | 98.0 | 1,650.0 | 15.0 | 5.0 | 59.0 | 24.6 | 78.0 | 58.7 |
| P1 = all PCs (Windows + Macs) | Windows | Wi-Fi | 57 | 4,859.1 | 12.0 | 1,633.6 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1,059.9 | 1.0 | 1,059.9 |
| P1 = all PCs (Windows + Macs) | Windows | Battery | 21 | 806.9 | 9.0 | 217.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Slow | 102 | 5,855.6 | 102.0 | 5,855.6 | 96.0 | 5,449.3 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Freezing | 37 | 1,288.0 | 26.0 | 1,284.2 | 3.0 | 150.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Crash | 17 | 1,901.2 | 5.0 | 1,301.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Boot | 48 | 1,088.2 | 43.0 | 837.3 | 5.0 | 76.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Disk | 19 | 291.6 | 3.0 | 0.1 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Driver | 2 | 2.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Wi-Fi | 20 | 938.4 | 1.0 | 50.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P1 = all PCs (Windows + Macs) | Mac | Battery | 12 | 327.6 | 2.0 | 0.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | All PCs | Slow | 764 | 42,955.7 | 758.0 | 42,714.5 | 661.0 | 38,073.5 | 74.0 | 102.3 | 171.0 | 3,544.7 | 328.0 | 13,138.0 |
| P2 = P1 + virtual machines | All PCs | Freezing | 143 | 30,259.9 | 109.0 | 29,743.1 | 39.0 | 10,410.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | All PCs | Crash | 98 | 18,185.8 | 65.0 | 13,921.8 | 2.0 | 1,276.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | All PCs | Boot | 133 | 8,248.3 | 86.0 | 6,327.1 | 9.0 | 122.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | All PCs | Disk | 192 | 10,248.5 | 145.0 | 7,186.2 | 127.0 | 4,938.2 | 47.0 | 1,271.9 | 68.8 | 2,399.6 | 95.0 | 4,052.5 |
| P2 = P1 + virtual machines | All PCs | Driver | 229 | 5,853.1 | 201.0 | 3,645.7 | 87.0 | 1,898.2 | 13.0 | 4.3 | 51.0 | 19.7 | 69.0 | 27.3 |
| P2 = P1 + virtual machines | All PCs | Wi-Fi | 81 | 7,643.2 | 11.0 | 595.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 1,315.1 |
| P2 = P1 + virtual machines | All PCs | Battery | 33 | 1,134.4 | 11.0 | 232.8 | 2.0 | 215.1 | 0.0 | 0.0 | 0.0 | 0.0 | 2.0 | 215.1 |
| P2 = P1 + virtual machines | Windows | Slow | 637 | 35,617.7 | 633.0 | 35,415.7 | 544.0 | 31,062.1 | 74.0 | 102.3 | 171.0 | 3,544.7 | 323.0 | 12,433.3 |
| P2 = P1 + virtual machines | Windows | Freezing | 101 | 28,971.5 | 82.0 | 28,459.1 | 38.0 | 10,410.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Windows | Crash | 75 | 16,066.2 | 54.0 | 12,605.8 | 2.0 | 1,276.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Windows | Boot | 77 | 6,425.8 | 39.0 | 4,924.7 | 3.0 | 92.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Windows | Disk | 166 | 9,854.2 | 138.0 | 7,085.7 | 125.0 | 4,838.0 | 46.0 | 1,269.9 | 67.8 | 2,397.6 | 94.0 | 4,050.5 |
| P2 = P1 + virtual machines | Windows | Driver | 225 | 5,580.0 | 201.0 | 3,645.7 | 87.0 | 1,898.2 | 13.0 | 4.3 | 51.0 | 19.7 | 69.0 | 27.3 |
| P2 = P1 + virtual machines | Windows | Wi-Fi | 57 | 4,859.1 | 10.0 | 544.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 1,315.1 |
| P2 = P1 + virtual machines | Windows | Battery | 21 | 806.9 | 8.0 | 216.7 | 2.0 | 215.1 | 0.0 | 0.0 | 0.0 | 0.0 | 2.0 | 215.1 |
| P2 = P1 + virtual machines | Mac | Slow | 102 | 5,855.6 | 100.0 | 5,816.4 | 95.0 | 5,635.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Freezing | 37 | 1,288.0 | 24.0 | 1,283.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Crash | 17 | 1,901.2 | 8.0 | 1,309.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Boot | 48 | 1,088.2 | 44.0 | 838.0 | 6.0 | 30.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Disk | 19 | 291.6 | 2.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Driver | 2 | 2.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Wi-Fi | 20 | 938.4 | 1.0 | 50.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Mac | Battery | 12 | 327.6 | 3.0 | 16.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Slow | 25 | 1,482.4 | 25.0 | 1,482.4 | 22.0 | 1,376.2 | 0.0 | 0.0 | 0.0 | 0.0 | 5.0 | 704.7 |
| P2 = P1 + virtual machines | Virtual machine | Freezing | 5 | 0.5 | 3.0 | 0.3 | 1.0 | 0.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Crash | 6 | 218.5 | 3.0 | 6.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Boot | 8 | 734.4 | 3.0 | 564.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Disk | 7 | 102.7 | 5.0 | 100.4 | 2.0 | 100.3 | 1.0 | 2.0 | 1.0 | 2.0 | 1.0 | 2.0 |
| P2 = P1 + virtual machines | Virtual machine | Driver | 2 | 270.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Wi-Fi | 4 | 1,845.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| P2 = P1 + virtual machines | Virtual machine | Battery | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
