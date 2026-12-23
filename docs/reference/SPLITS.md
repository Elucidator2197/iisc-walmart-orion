# Weekly splits (v5)

*Settings: `configs/splits.yaml`. Code: `src/orion_ew/selection/splits.py` (folds, add-on rule, leak check, locked-test
door), `src/orion_ew/features/v5_dataset.py` (examples), readers in `src/orion_ew/data/store.py`. Counts below
come from the dry run `python3 scripts/build_splits.py --dry-run` (`runs/2026-10-15_splits_dry_run/counts.json`); no
product model was trained, tuned or scored (the only model fitted is the pull check's quick check model). Window used for the counts: lookback 30 days, gap 3 days, minimum
coverage 3 days (the current v4 settings; v5 tuning will choose its own).*

## The protocol

| part | weeks | rule |
|---|---|---|
| forward validation | train W35 -> validate W36; W35-W36 -> W37; W35-W37 -> W38; W35-W38 -> W39 | every tuning study chooses on these 4 folds; score = mean over the 4 validation weeks |
| final training | W35-W39 | label cut-off = freeze date **2026-09-27** |
| locked test | W40-W41 | scored **once**, after the model is frozen, through `splits.open_locked_test()` (refuses a tuning run and a second scoring); every PC scored as the product would score it, reported for **all** PCs and for **unseen** PCs (main check on new PCs) |
| fresh-PC test | W40-W41 | negatives = the `fresh_controls` pull (never pulled before, never ticketed, never trained on); positives = the unseen locked test's device-health PCs (never used in training) |

**One PC, one training week.** Every training PC is one example in exactly one training week. Membership uses only
data up to the freeze date and a salted hash of the PC key:

- a ticket opened by 27 Sep -> training PC: **positive** at its first device-health ticket if it has one by the
  cut-off, else **other-ticket negative** at its first ticket (D11, as in v4);
- no ticket by 27 Sep ("clean at freeze") -> the hash sends it to the **test pool** with probability
  `clean_pc_test_share` = 0.5, else to **training** as a clean negative on a reference day drawn from the training
  positives' reference days (later tickets are ignored: they were unknown at the freeze);
- test pool -> positive at its first device-health ticket in W40-W41, else other-ticket negative at its first ticket
  there, else clean negative on a day drawn from 28 Sep - 10 Oct.

So no training example depends on anything after 27 Sep. The test-pool PCs were never training PCs: they are the
**unseen** part of the locked test. The price: a PC that is clean at the freeze but files a device-health ticket in
W40-W41 is an unseen positive only if the hash put it in the test pool, so the unseen locked test holds 101
device-health cases (100 after the known-problem rule). `clean_pc_test_share` stays 0.5 and the training folds and
final training set are unchanged by the locked-test design below (checked: the training rows of the full build are
identical, row for row and value for value, to the frame tuning reads; fingerprint `d1eb236340e4cf92`).

**Fold labels are as known on 27 Sep.** Every fold - and the final training - uses the labels as they were known on
the freeze date 27 Sep, not as they were known at the end of its own training weeks. Example: in fold 1 (train W35 ->
validate W36) a W35 PC whose first ticket was opened in W36 is still a W35 other-ticket negative, and a W35 clean
negative is a PC with no ticket by 27 Sep. This is a simplification: a real deployment at the end of W35 would have
known fewer tickets. It affects every setting a study compares alike (all settings see the same rows and labels), so it
does not favour one setting over another; it can make the absolute fold scores differ somewhat from what a model
deployed at each fold's end would have seen.

## The locked test as the product scores it

The product scores every PC in the fleet, including PCs it was trained on, and its alert list hides PCs with a known
problem. The locked test now does the same:

1. **Unseen PCs** (`seen = False`): the test pool above, exactly as built (half of the clean-at-freeze PCs by hash).
2. **Seen PCs** (`seen = True`): every PC with a training example gets one locked-test example as well, by the same
   rule as the test pool: positive at its first device-health ticket opened 28 Sep - 10 Oct, else other-ticket
   negative at its first ticket opened then, else clean negative on a hash-drawn day from 28 Sep - 10 Oct (11 Oct
   excluded; same hash as the test pool). Test labels come **only** from tickets opened 28 Sep - 10 Oct; training
   still uses only data and labels up to 27 Sep. "Has a training example" means after the coverage filter: 561 PCs
   whose training example was dropped for too little telemetry get no seen test example.
3. **Known-problem rule** (`features.recent_ticket_hosts`, `RECENT_TICKET_DAYS` = 14), applied to every locked-test
   and fresh-PC example: the product scores a PC on its window end (reference day - 3-day gap) and lists it as a known
   problem - not an alert - if any ticket of any kind was opened in the 14 days up to and including that day. Such
   examples are removed from scoring (flag `known_problem`). The live product also treats a currently open ticket as
   known; that state cannot be reconstructed for past days, so the check uses the ticket-opened rule only, as the
   backtest does. A positive's own ticket is never counted (it is opened after the scoring day).
4. Results are reported for **all** PCs and for **unseen** PCs separately. Unseen PCs stay the main check that the
   model works on new PCs; seen PCs show how the product does on the PCs it already knows.

| locked test W40-W41 | examples | device-health | other-ticket negatives | clean negatives |
|---|---:|---:|---:|---:|
| all, before the rule | 20,334 | 240 | 3,375 | 16,719 |
| all, removed as known problems | 2,877 | 20 | 252 | 2,605 |
| **all, scored** | **17,457** | **220** | **3,123** | **14,114** |
| seen, before the rule | 14,328 | 139 | 1,878 | 12,311 |
| seen, removed as known problems | 2,876 | 19 | 252 | 2,605 |
| **seen, scored** | **11,452** | **120** | **1,626** | **9,706** |
| unseen, before the rule | 6,006 | 101 | 1,497 | 4,408 |
| unseen, removed as known problems | 1 | 1 | 0 | 0 |
| **unseen, scored** | **6,005** | **100** | **1,497** | **4,408** |

The rule removes 2,877 examples (14%) and 20 device-health cases (8%), almost all from seen PCs (a ticket in the 14
days before the scoring day). The one unseen device-health case removed must have had another ticket opened in W40-W41 at least 3
days before its device-health ticket (unseen PCs have no ticket by 27 Sep).

**Fresh-PC test** (as built): 100 positives (the unseen locked-test device-health PCs left after the rule; 101 before
it; none ever used in training) against 9,290 fresh-control negatives (none removed by the rule) = 9,390 examples.

**Pull check.** A quick check model (scikit-learn HistGradientBoosting, 200 trees, not the product model) tried to tell
fresh-control negatives (9,290) from unseen locked-test negatives (5,905) on the 135 inputs, with 5-fold stratified
cross-validation. Out-of-fold ROC-AUC **0.572** (folds 0.560-0.586), **below the 0.60 flag**: the fresh-PC test
mostly measures PC health, not the pull, though the pulls are not perfectly alike. The inputs that separate them most
(drop in held-out AUC when permuted; medians fresh vs unseen):

| input | AUC drop | median fresh | median unseen |
|---|---:|---:|---:|
| cpu_queue_mean | 0.010 | 0.036 | 0.179 |
| cpu_queue_min | 0.007 | 0.000 | 0.000 |
| cpu_util_std | 0.004 | 2.21 | 2.94 |
| cpu_util_mean | 0.003 | 11.07 | 13.36 |
| uptime_std | 0.003 | 3.66 | 3.58 |

With the unseen **clean** negatives only (4,408; no other-ticket negatives) the AUC is **0.509** (chance): the small
separation comes from the unseen other-ticket negatives - PCs that filed some ticket and are busier - not from the
pull itself.

**Last days.** Telemetry ends 9 Oct; 10 Oct is a partial ticket day and 11 Oct has no tickets. The locked test covers
tickets opened 28 Sep - 10 Oct; 11 Oct is no one's reference day (positives cannot exist; drawn negative days exclude
it: 0 examples on 11 Oct). With the 3-day gap every window ends by
2026-10-07, inside the telemetry (ends 2026-10-09). W41 negatives are negative only as far as
tickets up to 10 Oct show (right-censored). W41 device-health cases by day (all locked-test PCs, before the known-problem rule): 5 Oct 27, 6 Oct 25, 7 Oct 20,
8 Oct 25, 9 Oct 20.

**Add-on rule** (onset features, device profile, extra tables, optional model libraries): adopt only with a mean gain of
at least **+0.02** over the 4 validation weeks **and** better on at least **3 of the 4** weeks
(`splits.addon_adopt`; v4 kept "better on both weeks").

**Leak check.** `splits.check_no_leak` stops the run (LeakError) if a training or tuning frame holds a row outside
W35-W39, a reference date or ticket after 27 Sep, or a non-training role. The v5 tuning context loads telemetry,
tickets and labels **cut at 27 Sep**, so W40-W41 cannot even be read; building test rows from a tuning run is refused.
Rerun after the locked-test change (2026-10-15): the final training rows of the full build and the tuning frame both
pass; no locked-test label comes from outside 28 Sep - 10 Oct. Self-test in the dry run: a W40 row -> stopped (LeakError); a ticket after the cut-off ->
stopped (LeakError).

**v4 for comparison.** `PROTOCOL: v4` (or `ORION_PROTOCOL=v4`) gives every study the old W35 <-> W36 folds with W37
untouched, on v4's readers (`artifacts/*.parquet`, September-only extra tables). Checked: all v4 folds, report masks,
the text and fusion ticket selections and the output paths are identical to the code before this change, and the W37
check still gives ROC-AUC **0.6838** with every score bit-identical. v5 tuning writes to `outputs/tuning_v5/` and
`artifacts/v5/` and never re-runs the v4 pipeline.

## Examples and device-health cases per week and role

| week | role | examples | device-health | other-ticket negatives | clean negatives |
|---|---|---:|---:|---:|---:|
| 2026-W35 | train | 2,075 | 93 | 1,012 | 970 |
| 2026-W36 | train | 3,379 | 129 | 1,966 | 1,284 |
| 2026-W37 | train | 2,803 | 131 | 1,434 | 1,238 |
| 2026-W38 | train | 3,028 | 133 | 1,611 | 1,284 |
| 2026-W39 | train | 3,278 | 124 | 1,867 | 1,287 |
| 2026-W40 | fresh_test | 4,971 | 0 | 0 | 4,971 |
| 2026-W40 | test (all, before the rule) | 10,808 | 123 | 1,845 | 8,840 |
| 2026-W41 | fresh_test | 4,319 | 0 | 0 | 4,319 |
| 2026-W41 | test (all, before the rule) | 9,526 | 117 | 1,530 | 7,879 |

Dropped for fewer than 3 days of telemetry in the window: training 814, locked test 878 (390 unseen, 488 seen),
fresh-PC test 205. A training PC appears once in training and at most once in the locked test (seen).

## Folds

| fold | train weeks | train examples | train device-health | validate week | validate examples | validate device-health |
|---:|---|---:|---:|---|---:|---:|
| 1 | W35 | 2,075 | 93 | W36 | 3,379 | 129 |
| 2 | W35+W36 | 5,454 | 222 | W37 | 2,803 | 131 |
| 3 | W35+W36+W37 | 8,257 | 353 | W38 | 3,028 | 133 |
| 4 | W35+W36+W37+W38 | 11,285 | 486 | W39 | 3,278 | 124 |

| set | examples | device-health |
|---|---:|---:|
| final training (W35-W39) | 14,563 | 610 |
| locked test, all PCs scored (W40-W41) | 17,457 | 220 (+ 3,123 other-ticket and 14,114 clean negatives) |
| locked test, unseen PCs scored | 6,005 | 100 (+ 1,497 other-ticket and 4,408 clean negatives) |
| fresh-PC test (W40-W41) | 9,390 | 100 (vs 9,290 fresh PCs) |

Checks: one training row per PC, one locked-test row per PC and one fresh row per PC: all True; unseen test PCs in
training 0; seen test PCs without a training row 0; fresh PCs in training or the locked test 0; fresh positives in
training 0; locked-test labels outside 28 Sep - 10 Oct 0; training rows after the cut-off 0; training rows outside
W35-W39 0; test rows outside W40-W41 0.

## PC key and ticket links

- **PC key** = salted hash of the full computer name, lower-cased (`pc_` + 12 hex characters), stored as `pc_key` in
  every file of `data/daily/` and `data/tickets/` and in the registry `data/daily/pcs.parquet`, so it survives the
  final cleanup of names. 33,108 PCs (23,108 in the main pulls, 10,000 fresh controls).
- **Correction of the data-store report.** "464 short names belong to more than one machine" was wrong: those are
  2,037 PCs whose name appears in two letter cases (e.g. `Abc...` and `abc...`), mostly
  the same machine reported twice a day. After lower-casing, every short name maps to one full name. Only
  **3** names have case variants with disjoint serial numbers (possibly two machines); v5 marks
  them `ambiguous`, links no ticket to them and leaves them out.
- **Link rule (v5):** a ticket links to a PC only when exactly one usable machine matches: the full computer name, else
  the short name, else the serial number. Compared with v4's link (on the PCs v5 uses):
  16,528 vs 16,508 tickets linked; **28** tickets change
  (2 device-health): 24 serial matches several machines, 4 serial;
  26 PCs involved; **17** examples change label
  or role (1 device-health PC; device-health examples 741 ->
  742 before the coverage filter); 98
  clean negatives only get a different drawn reference day (the drawn days follow the positives' days).

## v5 run (22-23 Oct): rebuilt counts

*From `runs/2026-10-22_splits/counts.json` after the 22 Oct pulls were filed (new PCs, text-named PCs, backfill, gap days, refreshed W40-W41, W42-W43), the text-name links were added and the labels became v5 (DECISION.md). The locked test now covers 28 Sep - 11 Oct (the refreshed W41 completes 10-11 Oct); W42-W43 (12-21 Oct) are a live-check role, never used for training or tuning and scored once together with the locked test.*

- Final training W35-W39: **15,978 examples, 917 device health** (was 14,563 / 610); identical to the frame tuning reads.
- Folds (validate examples / device health): 2026-W36 3,259 / 175; 2026-W37 2,837 / 182; 2026-W38 2,959 / 172; 2026-W39 3,356 / 168.

| set (scored, after the known-problem rule) | examples | device health | other-ticket neg. | clean neg. |
|---|---:|---:|---:|---:|
| locked test, all | 19,672 | 292 | 3,250 | 16,130 |
| locked test, seen | 12,653 | 153 | 1,716 | 10,784 |
| locked test, unseen | 7,019 | 139 | 1,534 | 5,346 |
| live check, all | 19,350 | 165 | 1,601 | 17,584 |
| live check, seen | 13,613 | 50 | 627 | 12,936 |
| live check, unseen | 5,737 | 115 | 974 | 4,648 |

- Fresh-PC test: 9,297 fresh-control negatives vs 139 unseen positives.
- **Pull check now flags:** a quick model tells fresh-control negatives from unseen locked-test negatives with ROC-AUC **0.613** (> 0.60; clean negatives only 0.585); inputs that separate them most: uptime_cusum, uptime_slope, event_netoutage_mean, cpu_queue_min, cpu_queue_mean. The fresh-PC test therefore partly measures the pull.
- Leak check: {'final training rows (full build)': 'passed', 'tuning frame': 'passed'}; self-test {'a W40 row': 'stopped (LeakError)', 'a ticket opened after the cut-off': 'stopped (LeakError)'}. Checks: every count above 0 is 0 (`checks` in the counts file).
- Physical-damage PCs left out of examples whose label window holds the ticket: train 135, test 67, live 46.
