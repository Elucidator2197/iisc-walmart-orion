# tiers_v1: tiered alerts by action, and a fleet risk report by hardware model (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/tiers_v1/` or in the run index (hardware model names and counts are in the fleet risk report as asked). Test weeks W37-W41 and live weeks W42-W43 were never scored; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls (off VPN); one heavy process at a time; free disk never under 31 GB (floor 20 GB). I did not open, list, count or copy anything in `.secrets/`.

Companions: `KG_V1.md` (fixes per issue), `EXPLAIN_V1.md`, `DIRECT_V1.md`, `ALGORITHMS.md/.csv` (rows "... (tiers_v1)"), `reports/tiers_v1/*.csv` and `tables.md` (every table), `configs/alert_tiers.yaml` (the tiers: issue lists and budgets), `configs/contests/tiers_v1.yaml`, `configs/experiments/tiers_v1_{direct,mixed,fleet_risk}.yaml`, `configs/algorithms.yaml` (part `tier_policy`), `results/runs/index.csv` (3 new rows), `results/tiers_v1/reasons_tiers.parquet`.

Setup: frame_v3b; train W22-W31, validation W32-W36; weekly Saturday fleet list (one issue per PC, open 7 days, calibration W28-W31); direct = the weekly A4 scores of direct_daily_v1 (XGBoost A4, step-16 setting); mixed = the mixed_v2 F3 Saturday list without triggers. Whole fleet on the five validation Saturdays (8 Aug - 5 Sep; about 289,000 scorable PCs each), 1,127 tickets opened 9 Aug - 6 Sep. Hours = resolved minus opened, summed, no cap; a ticket with no resolved time is a ticket with no hours. Intervals: 95%, 1,000 resamples of PCs.

## 1. Answer in short

- **Fixes per issue (step 19 label, the store's `resolution` class, known for 27% of Disk space tickets to 78% of Driver reinstall tickets):** Disk space: Disk cleanup 41%, User guidance 15%, Software fix or reinstall 14%; Driver reinstall: Known problem or workaround 32%, Driver or patch update 18%, User guidance 14%; both have a scriptable first fix, which is why they are the AUTO issues. Slow: Restart or power cycle 16%, User guidance 15%, Software fix or reinstall 15%, Hardware replaced 14%, Driver or patch update 10% (no single action: cleanup or restart is one answer in six). Full list and the largest incident groups per issue in section 8.
- **Tier T (technician), top 0.1%, 0.25%, 0.5% of PCs each Saturday (289, 723, 1,446 alerts a week):** direct catches 53 (37-71), 99 (76-124) and 147 (118-177) tickets, 36.6, 27.4 and 20.3 per 1,000 alerts, against 210 and 14.5 for the 1% list (2,892 alerts) and 338 and 4.7 for the 5% list; mixed 54, 111, 151 (37.3, 30.7, 20.9 per 1,000). Median 3 days of warning. T names Slow, Disk space, Driver reinstall and (54 alerts) Freezing only.
- **Tier A (automatic), the top-5% list PCs with Disk space or Driver reinstall not in T:** 4,955 to 5,270 alerts a week (direct), 6,209 to 6,692 (mixed); direct catches 105, 81, 75 tickets (given T of 0.1%, 0.25%, 0.5%) at 4.0, 3.2, 3.0 per 1,000 alerts; mixed 97, 83, 65 (2.9, 2.5, 2.1). Median 4 days (direct), 3 (mixed). By issue it is Disk space: 73 of its 143 tickets (51%) are caught at T 0.1% (direct) and 28 Driver tickets; 4 Slow tickets by overlap.
- **Sensitivity, Slow added to AUTO:** A grows to 12,547-13,703 alerts a week (direct) and catches 285, 239, 191 tickets (4.2, 3.6, 3.0 per 1,000); T + A together then reach the 5% list (T 0.1% + A + R: direct 339-344 tickets from about 15,150-16,890 alerts a week against 338 from 14,461 for the single 5% list; mixed 310-313 against 309). So Slow in AUTO restores the 5% list, and almost all of the extra tickets are Slow (direct: Slow 200 of 344).
- **Tier R (rare, costly issues; Crash, Boot, Freezing, Wi-Fi watchlists of 0.1% / 0.25% each, PCs not in T or A):** 1,158 / 2,894 alerts a week for the four. Direct catches 2 tickets in five weeks at 0.1% (0.35 per 1,000 alerts; Boot 1, Wi-Fi 1) and 4 at 0.25% (0.28 per 1,000; Boot 2, Freezing 1, Wi-Fi 1; interval 0 to 8); mixed catches 6-8 at 0.1% (1.0-1.4 per 1,000) and 9-14 at 0.25% (0.6-1.0 per 1,000), spread over Boot 3-4, Freezing 1-5, Crash 0-3, Wi-Fi 2 (the mixed Wi-Fi catches carry 1,060 hours). The watchlists catch 0-5% of those issues' tickets (85 Crash, 85 Boot, 133 Freezing, 55 Wi-Fi ticket-issues); every interval includes zero or 8 tickets at most: no useful lift once the PCs of T and A are left out.
- **Totals T + A + R per week (default AUTO list):** direct, T 0.25% + A + R 0.1%: 6,960 alerts (723 + 5,079 + 1,158), 182 (153-213) tickets, 4,794 hours, 5.2 per 1,000; with R 0.25%: 8,696 alerts, 184 tickets, 4.2 per 1,000. Mixed: 8,426 alerts, 202 tickets (4.8 per 1,000); 10,162 alerts, 206 tickets. The largest combination (T 0.5% + A + R 0.25%): direct 9,294 alerts, 226 tickets; mixed 10,549 alerts, 225 tickets. Compared with the single 5% list (14,461 alerts, 338 direct and 309 mixed tickets) the default tiers use 46-64% of the alerts for 47-67% of the tickets (direct) and 56-73% of the alerts for 51-73% (mixed); the technician part is 289-1,446 alerts a week.
- **Readable reasons:** a reading reason (input of the 12 reading families) with a positive push exists for every alert (100%; the model always has some reading input pushing up), so the question is how large: the median share of the positive push that comes from reading inputs is 51% for tier T (47% Slow, 73% Disk space, 49% Driver, 59% Freezing) and 69% for tier R (Freezing 81%, Boot 77%, Crash 65%, Wi-Fi 62%); the largest reading push is at least the largest context push in only 20% of tier-T alerts (Slow 0%, Driver 7%, Disk 95%) and 24% of tier-R alerts (Freezing 86%, Crash 0%, Wi-Fi 0%). Match rate of the three reading reasons alone for caught tickets: **T 0.5%: 57 of 147 (39%) against 35% chance and 28% over all alerts; T 0.25%: 51 of 99 (52%) against 32%; T 0.1%: 27 of 53 (51%) against 29%.** By issue: Disk space 100% (the disk-space reading is always the top reading reason), Slow 0 of 75 (CPU and memory never among the reading reasons), Driver reinstall 50% at 0.5% (15 of 30) against 25% chance and 49% over all alerts. Tier R: 4 caught tickets at 0.25% (1 match) and 2 at 0.1% (0): too few to read.
- **Fleet risk (W22-W36, 316,773 PCs, 4.32 million PC-weeks, 4,929 tickets, 1.141 per 1,000 PC-weeks (1.101-1.177), 356,131 hours):** 89 hardware models have 200 or more scorable PCs (98% of the PC-weeks). **12 models are flagged** (rate over twice the fleet's with the interval above 1.5x). Two stand out: Dell Pro Tower Plus QBT1250 (43.2 per 1,000 PC-weeks, 38x the fleet; 802 PCs = 0.26% of PC-weeks and 10.0% of tickets, mean 0.5 hours per ticket: Slow 22.1 and Driver reinstall 22.6 per 1,000) and OptiPlex Tower Plus 7010 (42.6, 37x; 472 PCs, 5.6% of tickets, 2.6 hours per ticket; Slow 39.7); together 772 of the 4,929 tickets (15.7%) from 0.4% of the PC-weeks, and almost no hours (934 of 356,131). The costly ones are ThinkPad P1 Gen 8 (6.8 per 1,000, 5.9x; 27,576 hours, 112 hours per ticket), Latitude 7450 (2.6, 2.3x; 27,938 hours), ThinkPad T14s Gen 6 (2.6, 2.3x; 20,824 hours) and Latitude 7440 (3.2, 2.8x; 18,236 hours); the large old desktop models have low rates and long tickets (OptiPlex 3080: 0.23 per 1,000, 209.6 hours per ticket, 24,528 hours). By chassis: Notebook 1.86 per 1,000 (1.63x; 54% of tickets from 33% of PC-weeks), Mini PC 1.64, Convertible 1.18, Desktop 0.72 (0.63x). By age band (first seen): under 1 year 1.42 (1.24x; 80% of tickets from 65% of PC-weeks), 1-2 years 0.64; the first-seen field reaches back only 464 days, so the bands 2-3 years and 3+ are empty; with the BIOS release age as a hardware-age proxy: under 1 year 1.38, 1-2 years 0.70, 2-3 years 0.18, 3+ years 0.21 (mean hours per ticket rise from 67 to 195).

## 2. Setup of the tiers

`configs/alert_tiers.yaml` (default block) holds the tiers: T = `issues: all`, `budgets_pct: [0.1, 0.25, 0.5]`; A = `issues: [Disk space / storage, Driver reinstall]`, `list_pct: 5.0`; R = `issues: [Crash, Boot, Freezing, Wi-Fi]`, `budgets_pct: [0.1, 0.25]`; `sensitivity.automatic_plus: [Slow / unresponsive]`. Change the lists and rerun `python -m ew.tiers_v1 tiers`. Plug-in `tier_policy.issue_tiers` (interface `TierPolicy`). Tier T is the top t% of the weekly fleet list (any issue, one issue per PC); A is the top-5% list restricted to AUTO issues, minus the PCs (and Saturdays) already in T; R is, per rare issue, the top r% of the scorable PCs by that issue's calibrated score, minus PCs with that issue open and PCs already in T or A that Saturday. A ticket is caught when an alert of its PC and one of its issues was raised in the 7 days up to its opening; per-issue tables count a ticket under its first issue; the T + A + R total counts a ticket once. Alerts are counted over the five Saturdays and shown per week.

## 3. Readable reasons

TreeSHAP of the weekly A4 model of the alert's issue (as in `EXPLAIN_V1.md`), split in two lines: the 3 inputs of the 12 reading families with the largest positive push (plain meaning, the PC's value, the fleet value of that Saturday), and a context line of the 2 inputs of PRESENCE / PROFILE / HISTORY with the largest positive push in a short phrase ("last ticket 6 days ago; driver X installed"). Computed for the direct architecture only (the mixed architecture's reasons are the two unusual families of `MIXED_V2.md`), for 22,123 alerts: tier T at 0.5% (7,230; it contains the 0.25% and 0.1% lists) and the union of the tier-R watchlists (14,893). Saved with both lines and their parts in `results/tiers_v1/reasons_tiers.parquet`. Six examples are in section 8.

## 4. Choices of this step (the brief left them open)

1. Tier A given a T budget uses the same ranking as T (T is the top of the same list), so A never repeats a T alert; A's PCs are those of the top-5% list, which also holds the T ones.
2. Tier R budgets are shares of the scorable PCs per issue (four issues: 0.4% or 1.0% of the PCs in all); R depends on T and A only through the exclusion.
3. The brief's age band "days since first seen" cannot reach beyond 464 days (the device table starts in 2025), so the 2-3 and 3+ bands are empty; a second table uses the BIOS release age (the BIOS of the last reading) as a hardware-age proxy.
4. Rates use scorable PC-weeks (the weekly rule) and the tickets on them; tickets on PC-weeks that are not scorable (1,555 of 6,484 frame-block tickets) are not counted. Tickets are the frame-block tickets of the 8 issues; per-issue rates count a ticket under each of its issues.
5. A flagged model needs a rate over twice the fleet rate and the lower end of its own interval above 1.5 times the fleet rate (the fleet rate taken as a point value).
6. "Reading reason exists with a positive push" is 100% by construction (800 reading inputs, some always push up); the table adds the share of the push that comes from reading inputs and whether the top reading push is at least the top context push.

## 5. Caveats

- Small counts: tier R catches 2-8 tickets in five weeks; intervals include zero for every R cell. Do not read rates per issue from them.
- Tier T at 0.1% is 289 alerts a week and catches 53 tickets: its 36.6 per 1,000 is the highest rate, but it names only Slow, Disk space and Driver reinstall; Freezing, Crash, Boot, Wi-Fi and Battery are never in T.
- Tier A catches Disk space tickets that many are automatic or auto-closed (Disk space tickets have a known fix for 27% only); an automatic action on them may be worth less than the ticket count suggests.
- The two models with 38x the fleet rate carry 15.7% of all tickets but 0.3% of the hours (mean 0.5 and 2.6 hours per ticket): they look like a stream of short or auto-closed tickets, not a hardware fault; the cause (a deployment, a monitoring rule, a software image) is not in the data used here.
- New PCs (first seen under 1 year) have more tickets per PC-week (1.42 against 0.64): deployment effects and model mix are mixed up; no adjustment was made.
- SHAP reasons show what pushes the model, not a cause; some reading reasons are PC values equal to the fleet median (a push that comes from the trees' structure).
- One model per issue and no seeds; the only random element is the 1,000 PC resamples (seed of the frame).

## 6. What was built

| piece | where |
|---|---|
| tier config | `configs/alert_tiers.yaml` |
| tier policy plug-in and interface | `src/ew/algos/tier_policy/issue_tiers.py`, `TierPolicy` in `src/ew/algos/base.py`; entry `tier_policy.issue_tiers` in `configs/algorithms.yaml` |
| fixes per issue, tiers, reasons, fleet risk | `src/ew/tiers_v1/fixes.py`, `tiers.py`, `reasons.py`, `risk.py`; tables `render.py` |
| experiments and registry | `configs/experiments/tiers_v1_*.yaml`, `src/ew/tiers_v1/run.py`, dispatch in `src/ew/direct/run.py`; `PARTS` in `src/ew/direct/config.py` lists the part `tier_policy` |
| commands | `python -m ew.tiers_v1 fixes | tiers | reasons | risk | tables`; `python -m ew.run --experiment tiers_v1_direct tiers_v1_mixed tiers_v1_fleet_risk` |
| registration | `configs/contests/tiers_v1.yaml`, `configs/project.yaml`, `studies.yaml`, `src/ew/predictor/contests.py`, `orchestrate/plan.py`, `steps.py`, `rounds/plan.py`; originals in `_archive/registration_2026-10-30_before_tiers_v1/` |

## 7. Time and disk

Tiers 9 s (24 combinations x 2 architectures, 24 table calls each); readable reasons 108 s (run twice; the second adds the push shares); fleet risk 18 s; fixes and tables 1-3 min each. About 8 minutes of computing in all. Disk: `results/tiers_v1` 18 MB, `reports/tiers_v1` 0.3 MB; free disk 32.8 GB before and after. Temp files deleted: the bytecode caches of the new package (0.004 GB).

## 8. Tables (validation W32-W36; fleet risk W22-W36)

### The 5 most common fixes per issue (step 19 fix label; tickets resolved before 7 Sep; share of the tickets with a known fix)

| issue | tickets | fix known | fix 1 | fix 2 | fix 3 | fix 4 | fix 5 |
|---|---|---|---|---|---|---|---|
| Slow | 5,929 | 61% | Restart / power cycle 16% | User guidance / no fault 15% | Software fix / reinstall 15% | Hardware replaced / repaired 14% | Driver / patch update 10% |
| Freezing | 1,308 | 57% | Restart / power cycle 20% | User guidance / no fault 16% | Access / account fix 16% | Hardware replaced / repaired 12% | Software fix / reinstall 10% |
| Crash | 1,187 | 61% | User guidance / no fault 25% | Restart / power cycle 18% | Hardware replaced / repaired 13% | Software fix / reinstall 13% | Driver / patch update 10% |
| Boot | 1,033 | 63% | Hardware replaced / repaired 30% | User guidance / no fault 25% | Restart / power cycle 12% | Access / account fix 7% | Software fix / reinstall 6% |
| Disk | 1,452 | 27% | Disk cleanup 41% | User guidance / no fault 15% | Software fix / reinstall 14% | Auto-cleared / monitoring 7% | Access / account fix 6% |
| Driver | 1,889 | 78% | Known problem / workaround 32% | Driver / patch update 18% | User guidance / no fault 14% | Restart / power cycle 11% | Network fix 10% |
| Wi-Fi | 1,130 | 76% | User guidance / no fault 21% | Restart / power cycle 18% | Known problem / workaround 16% | Network fix 15% | Access / account fix 11% |
| Battery | 269 | 64% | Hardware replaced / repaired 78% | User guidance / no fault 12% | Network fix 2% | Restart / power cycle 2% | Auto-cleared / monitoring 2% |

### The 3 largest incident groups per issue (step 19; groups of 5 or more training tickets)

| issue | group | word label | training tickets | most common fix |
|---|---|---|---|---|
| Slow | 1 | double suddenly gone setting option | 81 | Hardware replaced / repaired |
| Slow | 2 | caption language live ready pop | 57 | Network fix |
| Slow | 3 | unresponsive unnecessary cleanup disk ended | 55 | Restart / power cycle |
| Freezing | 1 | disconnected disconnect verify security ade | 53 | Access / account fix |
| Freezing | 2 | enable proxy ade got login | 53 | Restart / power cycle |
| Freezing | 3 | module language course exact associate | 51 | Restart / power cycle |
| Crash | 1 | prod unrelated excel add opening | 30 | User guidance / no fault |
| Crash | 2 | older prompt key recovery dell | 18 | Restart / power cycle |
| Crash | 3 | software reset reinstall web default | 14 | User guidance / no fault |
| Boot | 1 | pending loading normally internal powered | 38 | Restart / power cycle |
| Boot | 2 | key recovery unexpectedly policy blue | 18 | User guidance / no fault |
| Boot | 3 | detailed serial apex ist apple | 17 | Hardware replaced / repaired |
| Disk | 1 | hoy sitio favor para solo | 278 | none known |
| Disk | 2 | close additionally clean available day | 32 | Disk cleanup |
| Disk | 3 | software office manager personnel low | 14 | Disk cleanup |
| Driver | 1 | caption live language selected pop | 163 | Network fix |
| Driver | 2 | remains stable temporary path operating | 129 | Restart / power cycle |
| Driver | 3 | lane gold signature pharmacy newly | 63 | Known problem / workaround |
| Wi-Fi | 1 | remains stable operating removed temporary | 130 | Restart / power cycle |
| Wi-Fi | 2 | disabled registry parent class navigate | 66 | Known problem / workaround |
| Wi-Fi | 3 | fully number remote shipping disabled | 28 | Hardware replaced / repaired |
| Battery | 1 | adaptor dell got working different | 25 | Hardware replaced / repaired |
| Battery | 2 | cable end working collected close | 7 | Hardware replaced / repaired |
| Battery | 3 | cable working serial good different | 5 | Hardware replaced / repaired |

### The tier configuration (configs/alert_tiers.yaml)

```
# configs/alert_tiers.yaml — alert tiers by action (tiers_v1, 30 Oct 2026). Change the issues or budgets here; no code change is needed (python -m ew.tiers_v1 tiers re-reads this file).
# Issue names are those of configs/contests/*.yaml `tickets.target_issues`. A budget is a share of the scorable PCs each Saturday (the weekly Saturday fleet list; one issue per PC; open 7 days).
default:
  technician:                               # tier T: a technician looks at the PC: the top x% of the fleet list, any issue
    issues: all
    budgets_pct: [0.1, 0.25, 0.5]
  automatic:                                # tier A: a cheap remote or scripted action on a wide list: PCs in the top `list_pct`% whose named issue is an AUTO issue and that are not in tier T
    issues: ["Disk space / storage", "Driver reinstall"]
    list_pct: 5.0
  rare:                                     # tier R: a small watchlist per rare, costly issue (the fleet list never names them): the top x% of PCs by that issue's score, PCs not in T or A
    issues: ["Crash / blue screen / restart", "Boot / power", "Freezing / hanging", "Wi-Fi"]
    budgets_pct: [0.1, 0.25]
sensitivity:
  automatic_plus: ["Slow / unresponsive"]   # Slow added to the AUTO issues (a cleanup or restart action)
```

### Tier T (technician), DIRECT (weekly A4): whole fleet, validation Saturdays 8 Aug - 5 Sep (1,127 tickets opened 9 Aug - 6 Sep; 95% interval from 1,000 resamples of PCs)

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| reference: fleet list 1% (any issue, one list) | 2,892 | 210 (177-244) | 4,296 (2,568-6,489) | 14.5 (12.2-16.9) | 3.0 |
| reference: fleet list 5% (any issue, one list) | 14,461 | 338 (297-380) | 11,568 (7,947-16,072) | 4.7 (4.1-5.3) | 3.0 |
| tier T: top 0.1% of PCs | 289 | 53 (37-71) | 608 (237-1,110) | 36.6 (25.6-49.1) | 3.0 |
| tier T: top 0.25% of PCs | 723 | 99 (76-124) | 1,257 (670-1,940) | 27.4 (21.0-34.3) | 3.0 |
| tier T: top 0.5% of PCs | 1,446 | 147 (118-177) | 1,355 (767-2,025) | 20.3 (16.3-24.5) | 3.0 |

### Tier A (automatic), DIRECT (weekly A4): AUTO issues Disk space and Driver reinstall: PCs in the top 5% whose named issue is an AUTO issue and that are not in tier T

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| tier A given T 0.1% | 5,270 | 105 (84-127) | 4,171 (2,635-6,348) | 4.0 (3.2-4.8) | 4.0 |
| tier A given T 0.25% | 5,079 | 81 (64-100) | 3,536 (2,086-5,576) | 3.2 (2.5-3.9) | 4.0 |
| tier A given T 0.5% | 4,955 | 75 (59-92) | 3,534 (2,084-5,571) | 3.0 (2.4-3.7) | 4.0 |

### Tier A (automatic), DIRECT (weekly A4): AUTO issues Disk space, Driver reinstall and Slow (sensitivity): PCs in the top 5% whose named issue is an AUTO issue and that are not in tier T

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| tier A given T 0.1% | 13,703 | 285 (252-322) | 10,960 (7,340-15,372) | 4.2 (3.7-4.7) | 3.0 |
| tier A given T 0.25% | 13,270 | 239 (210-272) | 10,311 (6,724-14,592) | 3.6 (3.2-4.1) | 4.0 |
| tier A given T 0.5% | 12,547 | 191 (164-220) | 10,214 (6,615-14,538) | 3.0 (2.6-3.5) | 4.0 |

### Totals of T + A + R per week, DIRECT (weekly A4) (a ticket is counted once if several tiers catch it)

| setup | alerts per week: T / A / R / total | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| T 0.1% + A + R 0.1% per issue | 289 / 5,270 / 1,158 / 6,717 | 160 (134-190) | 4,779 (3,227-6,921) | 4.8 (4.0-5.7) | 3.0 |
| T 0.1% + A + R 0.25% per issue | 289 / 5,270 / 2,894 / 8,453 | 162 (135-191) | 4,781 (3,227-6,923) | 3.8 (3.2-4.5) | 3.0 |
| T 0.25% + A + R 0.1% per issue | 723 / 5,079 / 1,158 / 6,960 | 182 (153-213) | 4,794 (3,244-6,936) | 5.2 (4.4-6.1) | 3.0 |
| T 0.25% + A + R 0.25% per issue | 723 / 5,079 / 2,894 / 8,696 | 184 (155-215) | 4,796 (3,244-6,938) | 4.2 (3.6-4.9) | 3.0 |
| T 0.5% + A + R 0.1% per issue | 1,446 / 4,955 / 1,158 / 7,558 | 224 (189-259) | 4,889 (3,335-7,014) | 5.9 (5.0-6.9) | 3.0 |
| T 0.5% + A + R 0.25% per issue | 1,446 / 4,955 / 2,894 / 9,294 | 226 (191-260) | 4,890 (3,337-7,016) | 4.9 (4.1-5.6) | 3.0 |
| T 0.1% + A + R 0.1% per issue (Slow in AUTO) | 289 / 13,703 / 1,158 / 15,150 | 339 (298-381) | 11,569 (7,948-16,072) | 4.5 (3.9-5.0) | 3.0 |
| T 0.1% + A + R 0.25% per issue (Slow in AUTO) | 289 / 13,703 / 2,894 / 16,886 | 344 (302-386) | 11,752 (8,164-16,287) | 4.1 (3.6-4.6) | 3.0 |
| T 0.25% + A + R 0.1% per issue (Slow in AUTO) | 723 / 13,270 / 1,158 / 15,151 | 339 (298-381) | 11,569 (7,948-16,072) | 4.5 (3.9-5.0) | 3.0 |
| T 0.25% + A + R 0.25% per issue (Slow in AUTO) | 723 / 13,270 / 2,894 / 16,887 | 344 (302-386) | 11,752 (8,164-16,287) | 4.1 (3.6-4.6) | 3.0 |
| T 0.5% + A + R 0.1% per issue (Slow in AUTO) | 1,446 / 12,547 / 1,158 / 15,151 | 339 (298-381) | 11,569 (7,948-16,072) | 4.5 (3.9-5.0) | 3.0 |
| T 0.5% + A + R 0.25% per issue (Slow in AUTO) | 1,446 / 12,547 / 2,894 / 16,887 | 344 (302-386) | 11,752 (8,164-16,287) | 4.1 (3.6-4.6) | 3.0 |

### Per issue (the ticket's first issue), tier T, DIRECT (weekly A4)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 1,447 | 53 (37-71) | 608 | 4.7% | 36.6 | 3.0 |
| 0.1% | Slow | 505 | 246 | 16 (8-25) | 12 | 3.2% | 65.0 | 3.0 |
| 0.1% | Freezing | 90 | 53 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Disk | 143 | 428 | 18 (10-28) | 588 | 12.6% | 42.1 | 3.0 |
| 0.1% | Driver | 190 | 720 | 19 (10-29) | 7 | 10.0% | 26.4 | 3.0 |
| 0.1% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 3,617 | 99 (76-124) | 1,257 | 8.8% | 27.4 | 3.0 |
| 0.25% | Slow | 505 | 1,461 | 38 (25-51) | 27 | 7.5% | 26.0 | 3.0 |
| 0.25% | Freezing | 90 | 54 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.25% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Disk | 143 | 1,380 | 42 (27-58) | 1,223 | 29.4% | 30.4 | 3.0 |
| 0.25% | Driver | 190 | 722 | 19 (10-29) | 7 | 10.0% | 26.3 | 3.0 |
| 0.25% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 7,230 | 147 (118-177) | 1,355 | 13.0% | 20.3 | 3.0 |
| 0.5% | Slow | 505 | 4,452 | 82 (62-103) | 122 | 16.2% | 18.4 | 3.0 |
| 0.5% | Freezing | 90 | 54 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Disk | 143 | 1,381 | 42 (27-58) | 1,223 | 29.4% | 30.4 | 3.0 |
| 0.5% | Driver | 190 | 1,343 | 23 (13-34) | 9 | 12.1% | 17.1 | 3.0 |
| 0.5% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Per issue (the ticket's first issue), tier A (AUTO = Disk space, Driver reinstall), DIRECT (weekly A4)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 26,350 | 105 (84-127) | 4,171 | 9.3% | 4.0 | 4.0 |
| 0.1% | Slow | 505 | 0 | 4 (1-8) | 145 | 0.8% | n/a | 4.5 |
| 0.1% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Disk | 143 | 14,251 | 73 (56-91) | 3,147 | 51.0% | 5.1 | 3.0 |
| 0.1% | Driver | 190 | 12,099 | 28 (18-40) | 879 | 14.7% | 2.3 | 4.0 |
| 0.1% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 25,396 | 81 (64-100) | 3,536 | 7.2% | 3.2 | 4.0 |
| 0.25% | Slow | 505 | 0 | 4 (1-8) | 145 | 0.8% | n/a | 4.5 |
| 0.25% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Disk | 143 | 13,299 | 49 (36-62) | 2,512 | 34.3% | 3.7 | 3.0 |
| 0.25% | Driver | 190 | 12,097 | 28 (18-40) | 879 | 14.7% | 2.3 | 4.0 |
| 0.25% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 24,774 | 75 (59-92) | 3,534 | 6.7% | 3.0 | 4.0 |
| 0.5% | Slow | 505 | 0 | 2 (0-5) | 144 | 0.4% | n/a | 4.5 |
| 0.5% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Disk | 143 | 13,298 | 49 (36-62) | 2,512 | 34.3% | 3.7 | 3.0 |
| 0.5% | Driver | 190 | 11,476 | 24 (15-35) | 877 | 12.6% | 2.1 | 4.0 |
| 0.5% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Per issue (the ticket's first issue), T + A + R, DIRECT (weekly A4)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 33,585 | 160 (134-190) | 4,779 | 14.2% | 4.8 | 3.0 |
| 0.1% | Slow | 505 | 246 | 20 (11-30) | 157 | 4.0% | 81.3 | 3.0 |
| 0.1% | Freezing | 90 | 1,500 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Crash | 62 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Boot | 73 | 1,447 | 1 (0-3) | 0 | 1.4% | 0.7 | 5.0 |
| 0.1% | Disk | 143 | 14,679 | 91 (71-114) | 3,735 | 63.6% | 6.2 | 3.0 |
| 0.1% | Driver | 190 | 12,819 | 48 (33-64) | 886 | 25.3% | 3.7 | 3.5 |
| 0.1% | Wi-Fi | 45 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 34,801 | 182 (153-213) | 4,794 | 16.1% | 5.2 | 3.0 |
| 0.25% | Slow | 505 | 1,461 | 42 (29-55) | 172 | 8.3% | 28.7 | 3.0 |
| 0.25% | Freezing | 90 | 1,501 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.25% | Crash | 62 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.25% | Boot | 73 | 1,447 | 1 (0-3) | 0 | 1.4% | 0.7 | 5.0 |
| 0.25% | Disk | 143 | 14,679 | 91 (71-114) | 3,735 | 63.6% | 6.2 | 3.0 |
| 0.25% | Driver | 190 | 12,819 | 48 (33-64) | 886 | 25.3% | 3.7 | 3.5 |
| 0.25% | Wi-Fi | 45 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 37,792 | 224 (189-259) | 4,889 | 19.9% | 5.9 | 3.0 |
| 0.5% | Slow | 505 | 4,452 | 84 (63-105) | 267 | 16.6% | 18.9 | 3.0 |
| 0.5% | Freezing | 90 | 1,501 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Crash | 62 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Boot | 73 | 1,447 | 1 (0-3) | 0 | 1.4% | 0.7 | 5.0 |
| 0.5% | Disk | 143 | 14,679 | 91 (71-114) | 3,735 | 63.6% | 6.2 | 3.0 |
| 0.5% | Driver | 190 | 12,819 | 48 (33-64) | 886 | 25.3% | 3.7 | 3.5 |
| 0.5% | Wi-Fi | 45 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Tier R (rare, costly issues), DIRECT (weekly A4): a watchlist per issue, PCs not already in T or A

| watchlist | R budget | T budget | alerts per week | tickets of the issue | caught | share of the issue's tickets | hours caught | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|---|
| Crash | 0.1% | 0.1% | 289 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.1% | 0.1% | 289 | 85 | 1 (0-3) | 1.2% | 0 (0-0) | 0.7 (0.0-2.1) | 5.0 |
| Freezing | 0.1% | 0.1% | 289 | 133 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Wi-Fi | 0.1% | 0.1% | 289 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.7 (0.0-2.1) | 6.0 |
| Crash | 0.25% | 0.1% | 723 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.25% | 0.1% | 723 | 85 | 2 (0-5) | 2.4% | 0 (0-1) | 0.6 (0.0-1.4) | 3.5 |
| Freezing | 0.25% | 0.1% | 723 | 133 | 1 (0-3) | 0.8% | 2 (0-5) | 0.3 (0.0-0.8) | 4.0 |
| Wi-Fi | 0.25% | 0.1% | 723 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.3 (0.0-0.8) | 6.0 |
| Crash | 0.1% | 0.25% | 289 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.1% | 0.25% | 289 | 85 | 1 (0-3) | 1.2% | 0 (0-0) | 0.7 (0.0-2.1) | 5.0 |
| Freezing | 0.1% | 0.25% | 289 | 133 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Wi-Fi | 0.1% | 0.25% | 289 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.7 (0.0-2.1) | 6.0 |
| Crash | 0.25% | 0.25% | 723 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.25% | 0.25% | 723 | 85 | 2 (0-5) | 2.4% | 0 (0-1) | 0.6 (0.0-1.4) | 3.5 |
| Freezing | 0.25% | 0.25% | 723 | 133 | 1 (0-3) | 0.8% | 2 (0-5) | 0.3 (0.0-0.8) | 4.0 |
| Wi-Fi | 0.25% | 0.25% | 723 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.3 (0.0-0.8) | 6.0 |
| Crash | 0.1% | 0.5% | 289 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.1% | 0.5% | 289 | 85 | 1 (0-3) | 1.2% | 0 (0-0) | 0.7 (0.0-2.1) | 5.0 |
| Freezing | 0.1% | 0.5% | 289 | 133 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Wi-Fi | 0.1% | 0.5% | 289 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.7 (0.0-2.1) | 6.0 |
| Crash | 0.25% | 0.5% | 723 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.25% | 0.5% | 723 | 85 | 2 (0-5) | 2.4% | 0 (0-1) | 0.6 (0.0-1.4) | 3.5 |
| Freezing | 0.25% | 0.5% | 723 | 133 | 1 (0-3) | 0.8% | 2 (0-5) | 0.3 (0.0-0.8) | 4.0 |
| Wi-Fi | 0.25% | 0.5% | 723 | 55 | 1 (0-3) | 1.8% | 0 (0-1) | 0.3 (0.0-0.8) | 6.0 |

### Tier T (technician), MIXED (mixed_v2 F3 list, no triggers): whole fleet, validation Saturdays 8 Aug - 5 Sep (1,127 tickets opened 9 Aug - 6 Sep; 95% interval from 1,000 resamples of PCs)

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| reference: fleet list 1% (any issue, one list) | 2,892 | 188 (156-220) | 5,986 (3,750-8,596) | 13.0 (10.8-15.2) | 3.0 |
| reference: fleet list 5% (any issue, one list) | 14,461 | 309 (270-349) | 10,337 (7,060-14,365) | 4.3 (3.7-4.8) | 3.0 |
| tier T: top 0.1% of PCs | 289 | 54 (37-74) | 1,064 (515-1,641) | 37.3 (25.6-51.1) | 3.0 |
| tier T: top 0.25% of PCs | 723 | 111 (87-136) | 1,920 (990-3,157) | 30.7 (24.0-37.6) | 3.0 |
| tier T: top 0.5% of PCs | 1,446 | 151 (122-181) | 2,889 (1,524-4,731) | 20.9 (16.9-25.0) | 3.0 |

### Tier A (automatic), MIXED (mixed_v2 F3 list, no triggers): AUTO issues Disk space and Driver reinstall: PCs in the top 5% whose named issue is an AUTO issue and that are not in tier T

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| tier A given T 0.1% | 6,692 | 97 (77-119) | 3,867 (1,915-6,381) | 2.9 (2.3-3.6) | 3.0 |
| tier A given T 0.25% | 6,545 | 83 (64-102) | 3,516 (1,623-5,978) | 2.5 (2.0-3.1) | 3.0 |
| tier A given T 0.5% | 6,209 | 65 (47-82) | 3,405 (1,518-5,896) | 2.1 (1.5-2.6) | 3.0 |

### Tier A (automatic), MIXED (mixed_v2 F3 list, no triggers): AUTO issues Disk space, Driver reinstall and Slow (sensitivity): PCs in the top 5% whose named issue is an AUTO issue and that are not in tier T

| setup | alerts per week | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| tier A given T 0.1% | 14,134 | 254 (220-289) | 9,273 (6,067-13,130) | 3.6 (3.1-4.1) | 3.0 |
| tier A given T 0.25% | 13,701 | 197 (168-226) | 8,417 (5,230-12,094) | 2.9 (2.5-3.3) | 3.0 |
| tier A given T 0.5% | 12,993 | 158 (131-185) | 7,448 (4,528-10,930) | 2.4 (2.0-2.8) | 3.0 |

### Totals of T + A + R per week, MIXED (mixed_v2 F3 list, no triggers) (a ticket is counted once if several tiers catch it)

| setup | alerts per week: T / A / R / total | tickets caught | hours caught | tickets per 1,000 alerts | median days of warning |
|---|---|---|---|---|---|
| T 0.1% + A + R 0.1% per issue | 289 / 6,692 / 1,158 / 8,139 | 159 (131-188) | 6,440 (3,496-10,205) | 3.9 (3.2-4.6) | 3.0 |
| T 0.1% + A + R 0.25% per issue | 289 / 6,692 / 2,894 / 9,875 | 165 (137-195) | 7,016 (3,991-10,712) | 3.3 (2.8-3.9) | 3.0 |
| T 0.25% + A + R 0.1% per issue | 723 / 6,545 / 1,158 / 8,426 | 202 (171-235) | 6,499 (3,586-10,271) | 4.8 (4.1-5.6) | 3.0 |
| T 0.25% + A + R 0.25% per issue | 723 / 6,545 / 2,894 / 10,162 | 206 (174-239) | 7,071 (4,024-10,798) | 4.1 (3.4-4.7) | 3.0 |
| T 0.5% + A + R 0.1% per issue | 1,446 / 6,209 / 1,158 / 8,813 | 222 (187-256) | 7,357 (4,128-11,364) | 5.0 (4.2-5.8) | 3.0 |
| T 0.5% + A + R 0.25% per issue | 1,446 / 6,209 / 2,894 / 10,549 | 225 (191-260) | 7,783 (4,717-11,641) | 4.3 (3.6-4.9) | 3.0 |
| T 0.1% + A + R 0.1% per issue (Slow in AUTO) | 289 / 14,134 / 1,158 / 15,581 | 310 (271-350) | 10,337 (7,060-14,365) | 4.0 (3.5-4.5) | 3.0 |
| T 0.1% + A + R 0.25% per issue (Slow in AUTO) | 289 / 14,134 / 2,894 / 17,317 | 313 (274-354) | 10,620 (7,226-14,578) | 3.6 (3.2-4.1) | 3.0 |
| T 0.25% + A + R 0.1% per issue (Slow in AUTO) | 723 / 13,701 / 1,158 / 15,582 | 310 (271-350) | 10,337 (7,060-14,365) | 4.0 (3.5-4.5) | 3.0 |
| T 0.25% + A + R 0.25% per issue (Slow in AUTO) | 723 / 13,701 / 2,894 / 17,318 | 313 (274-354) | 10,620 (7,226-14,578) | 3.6 (3.2-4.1) | 3.0 |
| T 0.5% + A + R 0.1% per issue (Slow in AUTO) | 1,446 / 12,993 / 1,158 / 15,597 | 310 (271-350) | 10,337 (7,060-14,365) | 4.0 (3.5-4.5) | 3.0 |
| T 0.5% + A + R 0.25% per issue (Slow in AUTO) | 1,446 / 12,993 / 2,894 / 17,333 | 313 (274-354) | 10,620 (7,226-14,578) | 3.6 (3.2-4.1) | 3.0 |

### Per issue (the ticket's first issue), tier T, MIXED (mixed_v2 F3 list, no triggers)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 1,447 | 54 (37-74) | 1,064 | 4.8% | 37.3 | 3.0 |
| 0.1% | Slow | 505 | 268 | 6 (2-12) | 5 | 1.2% | 22.4 | 3.5 |
| 0.1% | Freezing | 90 | 9 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Disk | 143 | 759 | 35 (22-49) | 1,054 | 24.5% | 46.1 | 3.0 |
| 0.1% | Driver | 190 | 411 | 13 (5-23) | 5 | 6.8% | 31.6 | 3.0 |
| 0.1% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 3,617 | 111 (87-136) | 1,920 | 9.8% | 30.7 | 3.0 |
| 0.25% | Slow | 505 | 1,702 | 49 (35-65) | 510 | 9.7% | 28.8 | 3.0 |
| 0.25% | Freezing | 90 | 14 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.25% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Disk | 143 | 1,278 | 47 (32-64) | 1,404 | 32.9% | 36.8 | 3.0 |
| 0.25% | Driver | 190 | 623 | 15 (7-26) | 6 | 7.9% | 24.1 | 3.0 |
| 0.25% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 7,230 | 151 (122-181) | 2,889 | 13.4% | 20.9 | 3.0 |
| 0.5% | Slow | 505 | 3,564 | 71 (54-90) | 1,368 | 14.1% | 19.9 | 3.0 |
| 0.5% | Freezing | 90 | 85 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Disk | 143 | 1,646 | 52 (36-70) | 1,487 | 36.4% | 31.6 | 3.5 |
| 0.5% | Driver | 190 | 1,935 | 28 (17-42) | 34 | 14.7% | 14.5 | 3.0 |
| 0.5% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Per issue (the ticket's first issue), tier A (AUTO = Disk space, Driver reinstall), MIXED (mixed_v2 F3 list, no triggers)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 33,458 | 97 (77-119) | 3,867 | 8.6% | 2.9 | 3.0 |
| 0.1% | Slow | 505 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Disk | 143 | 8,453 | 40 (29-54) | 2,222 | 28.0% | 4.7 | 3.0 |
| 0.1% | Driver | 190 | 25,005 | 57 (40-74) | 1,646 | 30.0% | 2.3 | 3.0 |
| 0.1% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 32,727 | 83 (64-102) | 3,516 | 7.4% | 2.5 | 3.0 |
| 0.25% | Slow | 505 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Disk | 143 | 7,934 | 28 (18-38) | 1,872 | 19.6% | 3.5 | 3.0 |
| 0.25% | Driver | 190 | 24,793 | 55 (39-72) | 1,644 | 28.9% | 2.2 | 3.0 |
| 0.25% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 31,047 | 65 (47-82) | 3,405 | 5.8% | 2.1 | 3.0 |
| 0.5% | Slow | 505 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Freezing | 90 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Crash | 62 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Boot | 73 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Disk | 143 | 7,566 | 23 (14-32) | 1,789 | 16.1% | 3.0 | 3.0 |
| 0.5% | Driver | 190 | 23,481 | 42 (28-57) | 1,617 | 22.1% | 1.8 | 3.5 |
| 0.5% | Wi-Fi | 45 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Per issue (the ticket's first issue), T + A + R, MIXED (mixed_v2 F3 list, no triggers)

| T budget | issue | tickets of the issue | alerts naming the issue (5 weeks) | tickets caught | hours caught | share of tickets | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|
| 0.1% | TOTAL | 1,127 | 40,693 | 159 (131-188) | 6,440 | 14.1% | 3.9 | 3.0 |
| 0.1% | Slow | 505 | 268 | 8 (3-15) | 453 | 1.6% | 29.9 | 3.5 |
| 0.1% | Freezing | 90 | 1,456 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.1% | Crash | 62 | 1,447 | 1 (0-3) | 1 | 1.6% | 0.7 | 3.0 |
| 0.1% | Boot | 73 | 1,447 | 3 (0-7) | 0 | 4.1% | 2.1 | 3.0 |
| 0.1% | Disk | 143 | 9,212 | 75 (56-95) | 3,276 | 52.4% | 8.1 | 3.0 |
| 0.1% | Driver | 190 | 25,416 | 71 (53-90) | 1,651 | 37.4% | 2.8 | 3.0 |
| 0.1% | Wi-Fi | 45 | 1,447 | 1 (0-3) | 1,060 | 2.2% | 0.7 | 2.0 |
| 0.1% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.25% | TOTAL | 1,127 | 42,132 | 202 (171-235) | 6,499 | 17.9% | 4.8 | 3.0 |
| 0.25% | Slow | 505 | 1,702 | 50 (36-66) | 510 | 9.9% | 29.4 | 3.0 |
| 0.25% | Freezing | 90 | 1,461 | 1 (0-3) | 2 | 1.1% | 0.7 | 4.0 |
| 0.25% | Crash | 62 | 1,447 | 1 (0-3) | 1 | 1.6% | 0.7 | 3.0 |
| 0.25% | Boot | 73 | 1,447 | 3 (0-7) | 0 | 4.1% | 2.1 | 3.0 |
| 0.25% | Disk | 143 | 9,212 | 75 (56-95) | 3,276 | 52.4% | 8.1 | 3.0 |
| 0.25% | Driver | 190 | 25,416 | 71 (53-90) | 1,651 | 37.4% | 2.8 | 3.0 |
| 0.25% | Wi-Fi | 45 | 1,447 | 1 (0-3) | 1,060 | 2.2% | 0.7 | 2.0 |
| 0.25% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |
| 0.5% | TOTAL | 1,127 | 44,065 | 222 (187-256) | 7,357 | 19.7% | 5.0 | 3.0 |
| 0.5% | Slow | 505 | 3,564 | 71 (54-90) | 1,368 | 14.1% | 19.9 | 3.0 |
| 0.5% | Freezing | 90 | 1,532 | 1 (0-3) | 2 | 1.1% | 0.7 | 4.0 |
| 0.5% | Crash | 62 | 1,447 | 0 (0-0) | 0 | 0.0% | 0.0 | n/a |
| 0.5% | Boot | 73 | 1,447 | 3 (0-7) | 0 | 4.1% | 2.1 | 3.0 |
| 0.5% | Disk | 143 | 9,212 | 75 (56-95) | 3,276 | 52.4% | 8.1 | 3.0 |
| 0.5% | Driver | 190 | 25,416 | 71 (53-90) | 1,651 | 37.4% | 2.8 | 3.0 |
| 0.5% | Wi-Fi | 45 | 1,447 | 1 (0-3) | 1,060 | 2.2% | 0.7 | 2.0 |
| 0.5% | Battery | 19 | 0 | 0 (0-0) | 0 | 0.0% | n/a | n/a |

### Tier R (rare, costly issues), MIXED (mixed_v2 F3 list, no triggers): a watchlist per issue, PCs not already in T or A

| watchlist | R budget | T budget | alerts per week | tickets of the issue | caught | share of the issue's tickets | hours caught | tickets per 1,000 alerts | median days |
|---|---|---|---|---|---|---|---|---|---|
| Crash | 0.1% | 0.1% | 289 | 85 | 1 (0-3) | 1.2% | 1 (0-3) | 0.7 (0.0-2.1) | 3.0 |
| Boot | 0.1% | 0.1% | 289 | 85 | 3 (0-7) | 3.5% | 0 (0-0) | 2.1 (0.0-4.8) | 3.0 |
| Freezing | 0.1% | 0.1% | 289 | 133 | 2 (0-5) | 1.5% | 448 (0-1,343) | 1.4 (0.0-3.5) | 4.0 |
| Wi-Fi | 0.1% | 0.1% | 289 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 1.4 (0.0-3.5) | 4.0 |
| Crash | 0.25% | 0.1% | 723 | 85 | 3 (0-7) | 3.5% | 264 (0-790) | 0.8 (0.0-1.9) | 6.0 |
| Boot | 0.25% | 0.1% | 723 | 85 | 4 (1-8) | 4.7% | 146 (0-437) | 1.1 (0.3-2.2) | 3.0 |
| Freezing | 0.25% | 0.1% | 723 | 133 | 5 (1-10) | 3.8% | 615 (2-1,672) | 1.4 (0.3-2.8) | 4.0 |
| Wi-Fi | 0.25% | 0.1% | 723 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 0.6 (0.0-1.4) | 4.0 |
| Crash | 0.1% | 0.25% | 289 | 85 | 1 (0-3) | 1.2% | 1 (0-3) | 0.7 (0.0-2.1) | 3.0 |
| Boot | 0.1% | 0.25% | 289 | 85 | 3 (0-7) | 3.5% | 0 (0-0) | 2.1 (0.0-4.8) | 3.0 |
| Freezing | 0.1% | 0.25% | 289 | 133 | 2 (0-5) | 1.5% | 2 (0-6) | 1.4 (0.0-3.5) | 3.5 |
| Wi-Fi | 0.1% | 0.25% | 289 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 1.4 (0.0-3.5) | 4.0 |
| Crash | 0.25% | 0.25% | 723 | 85 | 3 (0-7) | 3.5% | 264 (0-790) | 0.8 (0.0-1.9) | 6.0 |
| Boot | 0.25% | 0.25% | 723 | 85 | 4 (1-8) | 4.7% | 146 (0-437) | 1.1 (0.3-2.2) | 3.0 |
| Freezing | 0.25% | 0.25% | 723 | 133 | 3 (0-7) | 2.3% | 166 (0-496) | 0.8 (0.0-1.9) | 3.0 |
| Wi-Fi | 0.25% | 0.25% | 723 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 0.6 (0.0-1.4) | 4.0 |
| Crash | 0.1% | 0.5% | 289 | 85 | 0 (0-0) | 0.0% | 0 (0-0) | 0.0 (0.0-0.0) | n/a |
| Boot | 0.1% | 0.5% | 289 | 85 | 3 (0-7) | 3.5% | 0 (0-0) | 2.1 (0.0-4.8) | 3.0 |
| Freezing | 0.1% | 0.5% | 289 | 133 | 1 (0-3) | 0.8% | 2 (0-5) | 0.7 (0.0-2.1) | 4.0 |
| Wi-Fi | 0.1% | 0.5% | 289 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 1.4 (0.0-3.5) | 4.0 |
| Crash | 0.25% | 0.5% | 723 | 85 | 2 (0-5) | 2.4% | 263 (0-788) | 0.6 (0.0-1.4) | 6.0 |
| Boot | 0.25% | 0.5% | 723 | 85 | 3 (0-7) | 3.5% | 0 (0-0) | 0.8 (0.0-1.9) | 3.0 |
| Freezing | 0.25% | 0.5% | 723 | 133 | 2 (0-5) | 1.5% | 165 (0-496) | 0.6 (0.0-1.4) | 3.5 |
| Wi-Fi | 0.25% | 0.5% | 723 | 55 | 2 (0-5) | 3.6% | 1,060 (0-3,181) | 0.6 (0.0-1.4) | 4.0 |

### Readable reasons: how often a reading reason (an input of the 12 reading families) with a positive push exists (direct; tier T = the 0.5% list; tier R = the union of the watchlists)

| tier | issue | alerts | at least one reading reason pushes up | 3 reading reasons | mean number of reading reasons | median share of the push that comes from reading inputs | top reading push at least the top context push |
|---|---|---|---|---|---|---|---|
| T | ALL | 7,230 | 100% | 100% | 3.00 | 51% | 20% |
| T | Slow | 4,452 | 100% | 100% | 3.00 | 47% | 0% |
| T | Freezing | 54 | 100% | 100% | 3.00 | 59% | 19% |
| T | Disk | 1,381 | 100% | 100% | 3.00 | 73% | 95% |
| T | Driver | 1,343 | 100% | 100% | 3.00 | 49% | 7% |
| R | ALL | 14,893 | 100% | 100% | 3.00 | 69% | 24% |
| R | Freezing | 3,874 | 100% | 100% | 3.00 | 81% | 86% |
| R | Crash | 3,660 | 100% | 100% | 3.00 | 65% | 0% |
| R | Boot | 3,734 | 100% | 100% | 3.00 | 77% | 5% |
| R | Wi-Fi | 3,625 | 100% | 100% | 3.00 | 62% | 0% |

### Readable reasons: match rate of the reading reasons alone (caught tickets whose reading reasons include a family related to the ticket's issue, mapping of step 18)

| list | issue | caught tickets | reading reasons include a related family | chance (same number of reasons drawn from 12 families) | same measure over all alerts of the tier and issue | caught tickets with at least one reading reason |
|---|---|---|---|---|---|---|
| T 0.5% | TOTAL | 147 | 57 (39%) | 35% | 28% | 100% |
| T 0.5% | Slow | 75 | 0 (0%) | 45% | 0% | 100% |
| T 0.5% | Disk | 42 | 42 (100%) | 25% | 100% | 100% |
| T 0.5% | Driver | 30 | 15 (50%) | 25% | 49% | 100% |
| T 0.25% | TOTAL | 99 | 51 (52%) | 32% | 28% | 100% |
| T 0.25% | Slow | 33 | 0 (0%) | 45% | 0% | 100% |
| T 0.25% | Disk | 42 | 42 (100%) | 25% | 100% | 100% |
| T 0.25% | Driver | 24 | 9 (38%) | 25% | 49% | 100% |
| T 0.1% | TOTAL | 53 | 27 (51%) | 29% | 28% | 100% |
| T 0.1% | Slow | 11 | 0 (0%) | 45% | 0% | 100% |
| T 0.1% | Disk | 18 | 18 (100%) | 25% | 100% | 100% |
| T 0.1% | Driver | 24 | 9 (38%) | 25% | 49% | 100% |
| R 0.25% | TOTAL | 4 | 1 (25%) | 40% | 38% | 100% |
| R 0.25% | Freezing | 1 | 0 (0%) | 45% | 5% | 100% |
| R 0.25% | Boot | 2 | 1 (50%) | 45% | 51% | 100% |
| R 0.25% | Wi-Fi | 1 | 0 (0%) | 25% | 15% | 100% |
| R 0.1% | TOTAL | 2 | 0 (0%) | 35% | 38% | 100% |
| R 0.1% | Boot | 1 | 0 (0%) | 45% | 51% | 100% |
| R 0.1% | Wi-Fi | 1 | 0 (0%) | 25% | 15% | 100% |

### Readable reasons: six example alerts of tier T and tier R in plain words (no identifiers)

| tier | issue | score | reading reasons | PC context | alert Saturday |
|---|---|---|---|---|---|
| T | Driver reinstall | 1.0 | events, all kinds: lowest day: PC 74.5, fleet median 0 ; disk errors: average over the days of the window: PC 2.05, fleet median 2.00 ; drivers: names changed: PC 33.0, fleet median 3.00 | last ticket 6 days ago; driver AMD Crash Defender installed | 2026-08-08 |
| T | Freezing / hanging | 1.0 | uptime: average over the days of the window: PC 0.942, fleet median 6.19 ; Orion performance score: day-to-day spread (standard deviation): PC 9.95, fleet median 5.44 ; disk errors: last day with a value: PC 2.00, fleet median 2.00 | last ticket 2 days ago; last Freezing ticket 2 days ago | 2026-08-15 |
| T | Disk space / storage | 0.0532 | disk used: highest day: PC 99.0, fleet median 45.0 ; events: disk capacity: average over the days of the window: PC 3.98, fleet median 0 ; events: logon time: number of days with a value (0 to 43): PC 14.0, fleet median 0 | last Disk space ticket 53 days ago; last ticket was Disk space | 2026-08-15 |
| R | Freezing / hanging | 0.033 | uptime: average over the days of the window: PC 1.33, fleet median 5.76 ; network adapters: average over the days of the window: PC 7.00, fleet median 4.00 ; disk errors: last day with a value: PC 2.00, fleet median 2.00 | last ticket 21 days ago; last Freezing ticket 21 days ago | 2026-08-29 |
| R | Wi-Fi | 0.0052 | driver error, other code: last day with a value: PC 2.00, fleet median 0 ; event 219: highest day: PC 24.0, fleet median 3.00 ; GPU samples, largest: average over the days of the window: PC 8.83, fleet median 47.0 | the PC has a battery reading in the window; last Wi-Fi ticket 73 days ago | 2026-09-05 |
| R | Boot / power | 0.0035 | disk errors: last day with a value: PC 2.00, fleet median 2.00 ; disk free: highest day: PC 400, fleet median 160 ; GPU samples, total: last day with a value: PC no reading, fleet median 48.0 | application Microsoft Visual C++ 2015-2019 Redistributable not installed; driver Intel(R) Innovation Platform Framework Generic Participant installed | 2026-08-15 |

### Fleet risk: the fleet (W22-W36 Saturdays, scorable PC-weeks)

316,773 PCs with a scorable PC-week, 4,319,176 PC-weeks, 4,929 tickets of the 8 issues on them, 1.141 tickets per 1,000 PC-weeks (1.101-1.177), 356,131 hours.

### Hardware models with at least 200 scorable PCs: 89 models, 309,903 PCs (98% of the PC-weeks)



### The 20 hardware models with the highest ticket rate

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Dell Pro Tower Plus QBT1250 | 802 | 11,425 | 494 | 43.24 (38.65-48.54) | 37.89x (33.87-42.54) | 223 | 0.5 | 10.02% | 0.26% | 37.89 | FLAG |
| 2 | OptiPlex Tower Plus 7010 | 472 | 6,520 | 278 | 42.64 (37.05-48.41) | 37.36x (32.46-42.42) | 711 | 2.6 | 5.64% | 0.15% | 37.36 | FLAG |
| 3 | Precision 5680 | 357 | 4,814 | 35 | 7.27 (4.43-10.37) | 6.37x (3.88-9.09) | 816 | 23.3 | 0.71% | 0.11% | 6.37 | FLAG |
| 4 | ThinkPad P1 Gen 8 | 2,971 | 36,318 | 246 | 6.77 (5.89-7.61) | 5.94x (5.16-6.67) | 27,576 | 112.1 | 4.99% | 0.84% | 5.94 | FLAG |
| 5 | Dell Pro Max 16 MC16250 | 1,306 | 15,913 | 85 | 5.34 (4.15-6.48) | 4.68x (3.64-5.67) | 5,555 | 65.3 | 1.72% | 0.37% | 4.68 | FLAG |
| 6 | Dell Pro 14 PC14250 | 229 | 3,055 | 14 | 4.58 (2.21-7.26) | 4.02x (1.94-6.36) | 136 | 9.7 | 0.28% | 0.07% | 4.02 | FLAG |
| 7 | ThinkPad P1 Gen 7 | 3,437 | 49,699 | 185 | 3.72 (3.15-4.31) | 3.26x (2.76-3.77) | 14,169 | 76.6 | 3.75% | 1.15% | 3.26 | FLAG |
| 8 | Precision 5690 | 665 | 8,605 | 32 | 3.72 (2.34-5.31) | 3.26x (2.05-4.66) | 721 | 22.5 | 0.65% | 0.20% | 3.26 | FLAG |
| 9 | Latitude 7440 | 7,693 | 108,590 | 352 | 3.24 (2.86-3.61) | 2.84x (2.50-3.17) | 18,236 | 51.8 | 7.14% | 2.51% | 2.84 | FLAG |
| 10 | Latitude 5430 | 542 | 7,336 | 22 | 3.00 (1.61-4.65) | 2.63x (1.41-4.07) | 1,192 | 54.2 | 0.45% | 0.17% | 2.63 |  |
| 11 | ThinkPad T14s Gen 6 | 10,202 | 116,206 | 302 | 2.60 (2.29-2.90) | 2.28x (2.00-2.54) | 20,824 | 69.0 | 6.13% | 2.69% | 2.28 | FLAG |
| 12 | Latitude 7450 | 13,592 | 193,849 | 499 | 2.57 (2.35-2.82) | 2.26x (2.06-2.47) | 27,938 | 56.0 | 10.12% | 4.49% | 2.26 | FLAG |
| 13 | Dell Pro 14 Plus PB14250 | 7,161 | 91,418 | 226 | 2.47 (2.11-2.84) | 2.17x (1.85-2.49) | 9,167 | 40.6 | 4.59% | 2.12% | 2.17 | FLAG |
| 14 | Precision 5570 | 993 | 14,379 | 34 | 2.36 (1.49-3.41) | 2.07x (1.31-2.99) | 1,353 | 39.8 | 0.69% | 0.33% | 2.07 |  |
| 15 | HP ZBook Studio 16 inch G10 Mobile Workstation PC | 1,188 | 17,289 | 40 | 2.31 (1.56-3.09) | 2.03x (1.37-2.70) | 1,947 | 48.7 | 0.81% | 0.40% | 2.03 |  |
| 16 | HP EliteBook x360 1040 G6 | 435 | 6,139 | 14 | 2.28 (1.00-3.64) | 2.00x (0.88-3.19) | 464 | 33.2 | 0.28% | 0.14% | 2.00 |  |
| 17 | OptiPlex 5090 | 661 | 9,723 | 22 | 2.26 (1.17-3.67) | 1.98x (1.03-3.22) | 1,709 | 77.7 | 0.45% | 0.23% | 1.98 |  |
| 18 | ThinkPad L14 Gen 5 | 1,673 | 22,510 | 50 | 2.22 (1.53-3.03) | 1.95x (1.34-2.66) | 2,562 | 51.2 | 1.01% | 0.52% | 1.95 |  |
| 19 | Dell Pro Max Tower T2 FCT2250 | 2,123 | 26,524 | 57 | 2.15 (1.61-2.76) | 1.88x (1.41-2.42) | 6,976 | 122.4 | 1.16% | 0.61% | 1.88 |  |
| 20 | HP EliteDesk 800 G6 Desktop Mini PC | 6,696 | 98,802 | 211 | 2.14 (1.74-2.54) | 1.87x (1.53-2.23) | 7,094 | 33.6 | 4.28% | 2.29% | 1.87 |  |

### The same 20 models: tickets of each issue per 1,000 PC-weeks (a ticket with several issues counts under each)

| model | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|
| Dell Pro Tower Plus QBT1250 | 22.14 (18.87-25.47) | 0.09 (0.00-0.27) | 0.26 (0.00-0.61) | 2.01 (1.23-2.96) | 0.00 (0.00-0.00) | 22.58 (19.42-26.29) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| OptiPlex Tower Plus 7010 | 39.72 (34.33-45.28) | 1.53 (0.66-2.56) | 0.61 (0.15-1.29) | 0.31 (0.00-0.80) | 0.00 (0.00-0.00) | 1.69 (0.79-2.79) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| Precision 5680 | 5.19 (2.69-7.68) | 0.42 (0.00-1.01) | 0.83 (0.18-1.68) | 0.83 (0.18-1.67) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.83 (0.19-1.68) |
| ThinkPad P1 Gen 8 | 2.31 (1.84-2.79) | 0.08 (0.00-0.17) | 0.91 (0.57-1.27) | 0.96 (0.65-1.29) | 0.11 (0.03-0.24) | 2.42 (1.89-2.96) | 0.80 (0.47-1.18) | 0.14 (0.03-0.28) |
| Dell Pro Max 16 MC16250 | 2.39 (1.60-3.20) | 0.19 (0.00-0.43) | 1.01 (0.50-1.57) | 0.31 (0.06-0.62) | 0.06 (0.00-0.23) | 1.57 (0.93-2.25) | 0.50 (0.13-0.91) | 0.00 (0.00-0.00) |
| Dell Pro 14 PC14250 | 1.64 (0.32-3.20) | 1.31 (0.00-3.18) | 0.65 (0.00-1.78) | 1.31 (0.00-3.06) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.33 (0.00-1.13) |
| ThinkPad P1 Gen 7 | 1.39 (1.08-1.74) | 0.10 (0.02-0.19) | 0.48 (0.27-0.73) | 0.24 (0.12-0.38) | 0.12 (0.04-0.24) | 1.27 (0.95-1.60) | 0.70 (0.48-0.97) | 0.02 (0.00-0.06) |
| Precision 5690 | 1.98 (1.08-3.03) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.23 (0.00-0.60) | 0.00 (0.00-0.00) | 1.16 (0.46-1.99) | 0.58 (0.00-1.24) | 0.35 (0.00-0.82) |
| Latitude 7440 | 1.82 (1.53-2.10) | 0.23 (0.14-0.33) | 0.35 (0.23-0.48) | 0.16 (0.09-0.24) | 0.07 (0.03-0.13) | 0.56 (0.42-0.72) | 0.53 (0.39-0.69) | 0.24 (0.15-0.34) |
| Latitude 5430 | 1.77 (0.70-3.19) | 0.14 (0.00-0.44) | 0.00 (0.00-0.00) | 0.14 (0.00-0.43) | 0.27 (0.00-0.71) | 0.55 (0.13-1.13) | 0.68 (0.14-1.35) | 0.00 (0.00-0.00) |
| ThinkPad T14s Gen 6 | 1.06 (0.88-1.25) | 0.10 (0.04-0.17) | 0.40 (0.28-0.52) | 0.15 (0.09-0.23) | 0.06 (0.02-0.10) | 0.77 (0.61-0.94) | 0.54 (0.41-0.68) | 0.04 (0.01-0.09) |
| Latitude 7450 | 1.34 (1.17-1.53) | 0.14 (0.09-0.20) | 0.29 (0.22-0.37) | 0.19 (0.12-0.25) | 0.11 (0.06-0.16) | 0.50 (0.39-0.61) | 0.43 (0.33-0.54) | 0.04 (0.01-0.07) |
| Dell Pro 14 Plus PB14250 | 1.38 (1.13-1.65) | 0.14 (0.07-0.22) | 0.18 (0.09-0.28) | 0.34 (0.22-0.48) | 0.08 (0.03-0.14) | 0.51 (0.37-0.68) | 0.39 (0.25-0.54) | 0.01 (0.00-0.03) |
| Precision 5570 | 1.25 (0.65-2.03) | 0.07 (0.00-0.21) | 0.14 (0.00-0.40) | 0.28 (0.00-0.65) | 0.00 (0.00-0.00) | 0.42 (0.13-0.77) | 0.49 (0.14-0.95) | 0.14 (0.00-0.35) |
| HP ZBook Studio 16 inch G10 Mobile Workstation PC | 0.93 (0.48-1.44) | 0.00 (0.00-0.00) | 0.35 (0.11-0.65) | 0.17 (0.00-0.41) | 0.12 (0.00-0.29) | 0.75 (0.36-1.17) | 0.46 (0.17-0.78) | 0.00 (0.00-0.00) |
| HP EliteBook x360 1040 G6 | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.16 (0.00-0.52) | 0.16 (0.00-0.50) | 0.00 (0.00-0.00) | 0.81 (0.17-1.58) | 2.12 (0.87-3.42) | 0.00 (0.00-0.00) |
| OptiPlex 5090 | 1.95 (1.02-3.25) | 1.85 (0.90-3.08) | 0.10 (0.00-0.33) | 0.00 (0.00-0.00) | 0.51 (0.10-1.17) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| ThinkPad L14 Gen 5 | 0.89 (0.49-1.35) | 0.31 (0.09-0.56) | 0.04 (0.00-0.14) | 0.22 (0.04-0.44) | 0.00 (0.00-0.00) | 0.31 (0.13-0.57) | 0.71 (0.33-1.16) | 0.22 (0.04-0.41) |
| Dell Pro Max Tower T2 FCT2250 | 1.85 (1.34-2.41) | 0.23 (0.04-0.41) | 0.34 (0.15-0.59) | 0.08 (0.00-0.19) | 0.04 (0.00-0.12) | 0.04 (0.00-0.12) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| HP EliteDesk 800 G6 Desktop Mini PC | 0.07 (0.02-0.12) | 0.00 (0.00-0.00) | 0.01 (0.00-0.03) | 0.00 (0.00-0.00) | 2.04 (1.66-2.45) | 0.00 (0.00-0.00) | 0.03 (0.00-0.07) | 0.00 (0.00-0.00) |

### The 20 hardware models with the most hours

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Latitude 7450 | 13,592 | 193,849 | 499 | 2.57 (2.35-2.82) | 2.26x (2.06-2.47) | 27,938 | 56.0 | 10.12% | 4.49% | 2.26 | FLAG |
| 2 | ThinkPad P1 Gen 8 | 2,971 | 36,318 | 246 | 6.77 (5.89-7.61) | 5.94x (5.16-6.67) | 27,576 | 112.1 | 4.99% | 0.84% | 5.94 | FLAG |
| 3 | OptiPlex 3080 | 33,933 | 505,029 | 117 | 0.23 (0.19-0.28) | 0.20x (0.16-0.24) | 24,528 | 209.6 | 2.37% | 11.69% | 0.20 |  |
| 4 | OptiPlex SFF 7020 | 10,801 | 152,003 | 133 | 0.87 (0.72-1.04) | 0.77x (0.63-0.91) | 21,662 | 162.9 | 2.70% | 3.52% | 0.77 |  |
| 5 | ThinkPad T14s Gen 6 | 10,202 | 116,206 | 302 | 2.60 (2.29-2.90) | 2.28x (2.00-2.54) | 20,824 | 69.0 | 6.13% | 2.69% | 2.28 | FLAG |
| 6 | (no model recorded) | 24,526 | 183,921 | 131 | 0.71 (0.59-0.84) | 0.62x (0.51-0.74) | 18,326 | 139.9 | 2.66% | 4.26% | 0.62 |  |
| 7 | OptiPlex 3070 | 16,070 | 238,379 | 116 | 0.49 (0.40-0.59) | 0.43x (0.35-0.51) | 18,310 | 157.8 | 2.35% | 5.52% | 0.43 |  |
| 8 | Latitude 7440 | 7,693 | 108,590 | 352 | 3.24 (2.86-3.61) | 2.84x (2.50-3.17) | 18,236 | 51.8 | 7.14% | 2.51% | 2.84 | FLAG |
| 9 | OptiPlex 3050 | 18,370 | 273,631 | 46 | 0.17 (0.11-0.22) | 0.15x (0.10-0.20) | 15,524 | 337.5 | 0.93% | 6.34% | 0.15 |  |
| 10 | ThinkPad P1 Gen 7 | 3,437 | 49,699 | 185 | 3.72 (3.15-4.31) | 3.26x (2.76-3.77) | 14,169 | 76.6 | 3.75% | 1.15% | 3.26 | FLAG |
| 11 | Latitude 7420 | 14,840 | 213,023 | 219 | 1.03 (0.89-1.18) | 0.90x (0.78-1.03) | 13,110 | 59.9 | 4.44% | 4.93% | 0.90 |  |
| 12 | Dell Pro 14 Plus PB14250 | 7,161 | 91,418 | 226 | 2.47 (2.11-2.84) | 2.17x (1.85-2.49) | 9,167 | 40.6 | 4.59% | 2.12% | 2.17 | FLAG |
| 13 | Precision 5820 Tower | 4,645 | 69,350 | 51 | 0.74 (0.55-0.97) | 0.64x (0.48-0.85) | 8,260 | 162.0 | 1.03% | 1.61% | 0.64 |  |
| 14 | OptiPlex SFF 7010 | 6,882 | 102,348 | 37 | 0.36 (0.24-0.49) | 0.32x (0.21-0.42) | 7,331 | 198.1 | 0.75% | 2.37% | 0.32 |  |
| 15 | Dell Pro Slim Plus QBS1250 | 3,552 | 38,691 | 30 | 0.78 (0.49-1.08) | 0.68x (0.43-0.95) | 7,317 | 243.9 | 0.61% | 0.90% | 0.68 |  |
| 16 | HP EliteDesk 800 G6 Desktop Mini PC | 6,696 | 98,802 | 211 | 2.14 (1.74-2.54) | 1.87x (1.53-2.23) | 7,094 | 33.6 | 4.28% | 2.29% | 1.87 |  |
| 17 | Dell Pro Max Tower T2 FCT2250 | 2,123 | 26,524 | 57 | 2.15 (1.61-2.76) | 1.88x (1.41-2.42) | 6,976 | 122.4 | 1.16% | 0.61% | 1.88 |  |
| 18 | OptiPlex 5000 | 2,437 | 36,116 | 36 | 1.00 (0.66-1.38) | 0.87x (0.57-1.21) | 6,768 | 188.0 | 0.73% | 0.84% | 0.87 |  |
| 19 | Precision 3680 | 1,772 | 26,455 | 51 | 1.93 (1.42-2.44) | 1.69x (1.24-2.14) | 6,620 | 129.8 | 1.03% | 0.61% | 1.69 |  |
| 20 | Dell Pro Max 16 MC16250 | 1,306 | 15,913 | 85 | 5.34 (4.15-6.48) | 4.68x (3.64-5.67) | 5,555 | 65.3 | 1.72% | 0.37% | 4.68 | FLAG |

### Models flagged: rate more than twice the fleet rate with the lower end of the interval above 1.5 times it (12 models)

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Dell Pro Tower Plus QBT1250 | 802 | 11,425 | 494 | 43.24 (38.65-48.54) | 37.89x (33.87-42.54) | 223 | 0.5 | 10.02% | 0.26% | 37.89 | FLAG |
| 2 | OptiPlex Tower Plus 7010 | 472 | 6,520 | 278 | 42.64 (37.05-48.41) | 37.36x (32.46-42.42) | 711 | 2.6 | 5.64% | 0.15% | 37.36 | FLAG |
| 3 | Precision 5680 | 357 | 4,814 | 35 | 7.27 (4.43-10.37) | 6.37x (3.88-9.09) | 816 | 23.3 | 0.71% | 0.11% | 6.37 | FLAG |
| 4 | ThinkPad P1 Gen 8 | 2,971 | 36,318 | 246 | 6.77 (5.89-7.61) | 5.94x (5.16-6.67) | 27,576 | 112.1 | 4.99% | 0.84% | 5.94 | FLAG |
| 5 | Dell Pro Max 16 MC16250 | 1,306 | 15,913 | 85 | 5.34 (4.15-6.48) | 4.68x (3.64-5.67) | 5,555 | 65.3 | 1.72% | 0.37% | 4.68 | FLAG |
| 6 | Dell Pro 14 PC14250 | 229 | 3,055 | 14 | 4.58 (2.21-7.26) | 4.02x (1.94-6.36) | 136 | 9.7 | 0.28% | 0.07% | 4.02 | FLAG |
| 7 | ThinkPad P1 Gen 7 | 3,437 | 49,699 | 185 | 3.72 (3.15-4.31) | 3.26x (2.76-3.77) | 14,169 | 76.6 | 3.75% | 1.15% | 3.26 | FLAG |
| 8 | Precision 5690 | 665 | 8,605 | 32 | 3.72 (2.34-5.31) | 3.26x (2.05-4.66) | 721 | 22.5 | 0.65% | 0.20% | 3.26 | FLAG |
| 9 | Latitude 7440 | 7,693 | 108,590 | 352 | 3.24 (2.86-3.61) | 2.84x (2.50-3.17) | 18,236 | 51.8 | 7.14% | 2.51% | 2.84 | FLAG |
| 10 | ThinkPad T14s Gen 6 | 10,202 | 116,206 | 302 | 2.60 (2.29-2.90) | 2.28x (2.00-2.54) | 20,824 | 69.0 | 6.13% | 2.69% | 2.28 | FLAG |
| 11 | Latitude 7450 | 13,592 | 193,849 | 499 | 2.57 (2.35-2.82) | 2.26x (2.06-2.47) | 27,938 | 56.0 | 10.12% | 4.49% | 2.26 | FLAG |
| 12 | Dell Pro 14 Plus PB14250 | 7,161 | 91,418 | 226 | 2.47 (2.11-2.84) | 2.17x (1.85-2.49) | 9,167 | 40.6 | 4.59% | 2.12% | 2.17 | FLAG |

### By chassis type (at least 200 scorable PCs), sorted by rate

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Notebook | 112,133 | 1,439,455 | 2,677 | 1.86 (1.78-1.93) | 1.63x (1.56-1.70) | 179,408 | 67.0 | 54.31% | 33.33% | 1.63 |  |
| 2 | Mini PC | 10,218 | 147,871 | 243 | 1.64 (1.35-1.95) | 1.44x (1.18-1.70) | 7,687 | 31.6 | 4.93% | 3.42% | 1.44 |  |
| 3 | Laptop | 1,050 | 13,771 | 19 | 1.38 (0.71-2.12) | 1.21x (0.62-1.86) | 155 | 8.1 | 0.39% | 0.32% | 1.21 |  |
| 4 | Convertible | 13,324 | 178,598 | 211 | 1.18 (1.00-1.36) | 1.04x (0.87-1.19) | 10,444 | 49.5 | 4.28% | 4.14% | 1.04 |  |
| 5 | Desktop | 171,574 | 2,419,510 | 1,753 | 0.72 (0.68-0.77) | 0.63x (0.60-0.67) | 157,340 | 89.8 | 35.57% | 56.02% | 0.63 |  |
| 6 | Mini Tower | 2,493 | 35,176 | 19 | 0.54 (0.28-0.84) | 0.47x (0.25-0.74) | 535 | 28.2 | 0.39% | 0.81% | 0.47 |  |
| 7 | Lunch Box | 947 | 13,527 | 2 | 0.15 (0.00-0.38) | 0.13x (0.00-0.33) | 47 | 23.3 | 0.04% | 0.31% | 0.13 |  |
| 8 | Space Saving | 2,563 | 36,316 | 5 | 0.14 (0.03-0.27) | 0.12x (0.02-0.23) | 516 | 103.2 | 0.10% | 0.84% | 0.12 |  |
| 9 | All-in-One | 2,471 | 34,952 | 0 | 0.00 (0.00-0.00) | 0.00x (0.00-0.00) | 0 | n/a | 0.00% | 0.81% | 0.00 |  |

### By chassis type: sorted by hours

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Notebook | 112,133 | 1,439,455 | 2,677 | 1.86 (1.78-1.93) | 1.63x (1.56-1.70) | 179,408 | 67.0 | 54.31% | 33.33% | 1.63 |  |
| 2 | Desktop | 171,574 | 2,419,510 | 1,753 | 0.72 (0.68-0.77) | 0.63x (0.60-0.67) | 157,340 | 89.8 | 35.57% | 56.02% | 0.63 |  |
| 3 | Convertible | 13,324 | 178,598 | 211 | 1.18 (1.00-1.36) | 1.04x (0.87-1.19) | 10,444 | 49.5 | 4.28% | 4.14% | 1.04 |  |
| 4 | Mini PC | 10,218 | 147,871 | 243 | 1.64 (1.35-1.95) | 1.44x (1.18-1.70) | 7,687 | 31.6 | 4.93% | 3.42% | 1.44 |  |
| 5 | Mini Tower | 2,493 | 35,176 | 19 | 0.54 (0.28-0.84) | 0.47x (0.25-0.74) | 535 | 28.2 | 0.39% | 0.81% | 0.47 |  |
| 6 | Space Saving | 2,563 | 36,316 | 5 | 0.14 (0.03-0.27) | 0.12x (0.02-0.23) | 516 | 103.2 | 0.10% | 0.84% | 0.12 |  |
| 7 | Laptop | 1,050 | 13,771 | 19 | 1.38 (0.71-2.12) | 1.21x (0.62-1.86) | 155 | 8.1 | 0.39% | 0.32% | 1.21 |  |
| 8 | Lunch Box | 947 | 13,527 | 2 | 0.15 (0.00-0.38) | 0.13x (0.00-0.33) | 47 | 23.3 | 0.04% | 0.31% | 0.13 |  |
| 9 | All-in-One | 2,471 | 34,952 | 0 | 0.00 (0.00-0.00) | 0.00x (0.00-0.00) | 0 | n/a | 0.00% | 0.81% | 0.00 |  |

### By age band: days since the PC was first seen on the Saturday (the field reaches back 464 days only, so the bands 2-3 years and 3 years or more are empty)

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | under 1 year | 308,547 | 2,794,885 | 3,967 | 1.42 (1.36-1.47) | 1.24x (1.20-1.29) | 253,106 | 63.8 | 80.48% | 64.71% | 1.24 |  |
| 2 | 1-2 years | 214,315 | 1,502,114 | 959 | 0.64 (0.60-0.68) | 0.56x (0.52-0.60) | 101,965 | 106.3 | 19.46% | 34.78% | 0.56 |  |
| 3 | age unknown | 7,596 | 22,177 | 3 | 0.14 (0.00-0.31) | 0.12x (0.00-0.28) | 1,060 | 353.5 | 0.06% | 0.51% | 0.12 |  |

### By BIOS age band: days since the installed BIOS was released (a hardware age proxy; the BIOS of the last reading, so a PC whose BIOS was updated shows the age of the new one)

| # | group | PCs | PC-weeks | tickets | per 1,000 PC-weeks | vs fleet rate | hours | mean hours per ticket | share of tickets | share of PC-weeks | ticket share / PC-week share | flag (over 2x, interval above 1.5x) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | under 1 year | 244,145 | 3,320,466 | 4,586 | 1.38 (1.33-1.43) | 1.21x (1.17-1.25) | 305,947 | 66.7 | 93.04% | 76.88% | 1.21 |  |
| 2 | 1-2 years | 54,080 | 281,049 | 198 | 0.70 (0.59-0.82) | 0.62x (0.51-0.72) | 22,543 | 113.9 | 4.02% | 6.51% | 0.62 |  |
| 3 | 2-3 years | 18,783 | 189,618 | 34 | 0.18 (0.12-0.25) | 0.16x (0.11-0.21) | 5,580 | 164.1 | 0.69% | 4.39% | 0.16 |  |
| 4 | 3 years or more | 36,069 | 505,727 | 108 | 0.21 (0.17-0.26) | 0.19x (0.15-0.23) | 21,001 | 194.5 | 2.19% | 11.71% | 0.19 |  |
| 5 | age unknown | 7,611 | 22,316 | 3 | 0.13 (0.00-0.31) | 0.12x (0.00-0.27) | 1,060 | 353.5 | 0.06% | 0.52% | 0.12 |  |

### Chassis types and age bands: tickets of each issue per 1,000 PC-weeks

| kind | group | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|---|
| chassis type | Desktop | 0.40 (0.36-0.43) | 0.11 (0.10-0.12) | 0.03 (0.03-0.04) | 0.03 (0.02-0.04) | 0.08 (0.07-0.10) | 0.16 (0.14-0.18) | 0.01 (0.00-0.01) | 0.00 (0.00-0.00) |
| chassis type | Notebook | 0.87 (0.81-0.92) | 0.10 (0.08-0.12) | 0.20 (0.18-0.23) | 0.16 (0.14-0.18) | 0.08 (0.07-0.10) | 0.43 (0.39-0.46) | 0.34 (0.31-0.38) | 0.06 (0.04-0.07) |
| chassis type | Mini Tower | 0.17 (0.03-0.34) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.34 (0.14-0.58) | 0.00 (0.00-0.00) | 0.03 (0.00-0.11) | 0.00 (0.00-0.00) |
| chassis type | Convertible | 0.25 (0.18-0.34) | 0.05 (0.02-0.09) | 0.06 (0.02-0.09) | 0.10 (0.05-0.14) | 0.03 (0.01-0.06) | 0.55 (0.43-0.67) | 0.73 (0.58-0.89) | 0.00 (0.00-0.00) |
| chassis type | Mini PC | 0.06 (0.03-0.10) | 0.00 (0.00-0.00) | 0.01 (0.00-0.02) | 0.00 (0.00-0.00) | 1.56 (1.27-1.86) | 0.00 (0.00-0.00) | 0.03 (0.01-0.05) | 0.00 (0.00-0.00) |
| chassis type | All-in-One | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| chassis type | Laptop | 0.15 (0.00-0.37) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 1.16 (0.57-1.84) | 1.16 (0.61-1.80) | 0.00 (0.00-0.00) |
| chassis type | Lunch Box | 0.15 (0.00-0.38) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| chassis type | Space Saving | 0.03 (0.00-0.08) | 0.14 (0.03-0.27) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| age band (first seen) | under 1 year | 0.65 (0.62-0.69) | 0.09 (0.08-0.10) | 0.11 (0.10-0.12) | 0.10 (0.08-0.11) | 0.14 (0.13-0.16) | 0.37 (0.34-0.39) | 0.22 (0.20-0.24) | 0.02 (0.02-0.03) |
| age band (first seen) | 1-2 years | 0.30 (0.27-0.33) | 0.11 (0.09-0.13) | 0.05 (0.04-0.06) | 0.04 (0.03-0.05) | 0.11 (0.09-0.13) | 0.06 (0.05-0.08) | 0.03 (0.02-0.04) | 0.01 (0.01-0.02) |
| age band (first seen) | age unknown | 0.14 (0.00-0.31) | 0.05 (0.00-0.14) | 0.00 (0.00-0.00) | 0.05 (0.00-0.14) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
| age band (BIOS) | under 1 year | 0.63 (0.60-0.67) | 0.11 (0.10-0.12) | 0.11 (0.10-0.12) | 0.09 (0.08-0.10) | 0.16 (0.14-0.18) | 0.32 (0.30-0.34) | 0.19 (0.17-0.21) | 0.02 (0.02-0.03) |
| age band (BIOS) | 1-2 years | 0.40 (0.31-0.49) | 0.11 (0.07-0.15) | 0.02 (0.00-0.03) | 0.04 (0.02-0.07) | 0.06 (0.02-0.10) | 0.12 (0.08-0.16) | 0.06 (0.02-0.09) | 0.02 (0.01-0.04) |
| age band (BIOS) | 2-3 years | 0.08 (0.04-0.13) | 0.03 (0.01-0.06) | 0.01 (0.00-0.03) | 0.01 (0.00-0.03) | 0.03 (0.01-0.06) | 0.03 (0.01-0.05) | 0.02 (0.01-0.04) | 0.01 (0.00-0.03) |
| age band (BIOS) | 3 years or more | 0.08 (0.05-0.10) | 0.06 (0.04-0.08) | 0.01 (0.00-0.02) | 0.01 (0.00-0.03) | 0.04 (0.02-0.06) | 0.03 (0.01-0.05) | 0.02 (0.01-0.03) | 0.00 (0.00-0.00) |
| age band (BIOS) | age unknown | 0.13 (0.00-0.31) | 0.04 (0.00-0.14) | 0.00 (0.00-0.00) | 0.04 (0.00-0.14) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) |
