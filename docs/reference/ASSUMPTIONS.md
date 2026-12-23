# Assumptions

*Prompt 11f (24 Oct 2026). Every exclusion, filter and fixed number of the fleet early warning, what it removes, why, and how it was decided: **tested** (with the result) or **judgement** (with the reason). Built from the audit scripts `scripts/p11f_*.py`; all counts are W23-W39 (tickets opened 1 Jun - 27 Sep) unless stated; W40-W43 were never read. Fixed numbers: `docs/thesis/PARAMETERS.md`. Source gaps and the VPN download list: `docs/NEXT_DOWNLOADS.md`.*

## 1. What Prompt 11f changed

- **W34 tickets restored** to the ticket store (100,605 tickets, 12,172 device-health v5; labels and fleet links rebuilt; old files in `runs/2026-10-24_11f/replaced/`).
- **Caller links no longer read** by `store.tickets_v5` (new `FLEET_LINK_KINDS`: full name, short name, serial, text name). The 273,183 caller rows stay in `data/fleet/ticket_links.parquet`.
- **Reference frame R1** for Prompt 11c2 (v5 labels, serial links, physical damage left out, fold-safe label windows): +0.0204 over Prompt 11c's frame on the same validation rows.
- Frozen models, raw files, tuning archives and hand labels untouched. Note: `data/tickets` now holds tickets back to 1 Jun, so rebuilding the v6 examples with `run_all.py` no longer reproduces the frozen v6 examples (their 'first device-health ticket' ignored tickets before 23 Aug); the frozen v6 model and its stamp are unaffected.

## 2. Every exclusion, filter and rule (raw files to the served model)

One row per drop point (`runs/2026-10-24_11f/step1_drop_ledger.csv`; per week: `step1_drop_per_week.csv`). "How decided" says whether the reason was tested (with the result) or is a judgement (with the reason).

| id | stage | where | what it does | what it removes | reason recorded | how decided | result / note |
|---|---|---|---|---|---|---|---|
| S7 | ticket store | `scripts/integrate_11d2_incremental.py (AFFECTED_WEEKS) and the 24 Oct 01:28-01:35 history build of data/tickets/2026-W23..W33.parquet; W34 never written` | data/tickets/2026-W34.parquet kept the 22 Oct file (6 spill-over tickets of 23 Aug); the ~100,600 W34 tickets of data/raw/snow/incidents/2026-W34/snow_history.jsonl.gz never reached the store, the labels or the links | 100,605 tickets, 12,172 device-health (v5), 268 of them linked to a fleet PC | none (an omission, not a rule): Prompt 11d2's count check compared the API with the raw files, not the store | bug, fixed in Prompt 11f | after the fix the store holds 8,825-17,039 tickets a day 17-23 Aug, within 4 of the API count every day (runs/2026-10-24_11f/fix_w34_tickets.json); every study since Prompt 11d (11d, 11d2, 11e, 11c) ran without them: 11c's W32-W34 examples lost 102 / 125 / 22 device-health cases (see E-rows) |
| S8 | ticket store | `scripts/integrate_11d2.py:439` | one copy per ticket number: a refresh / completeness copy beats the weekly pull, which beats a gap-day copy; duplicate rows inside a file dropped | 1,128 duplicate rows inside W23-W39 files (no ticket lost) | DECISIONS 2026-10-22 'Ticket copies' | rule (no information lost: same ticket number) | copies differ only in later edits; the newest copy wins |
| S9 | ticket store | `scripts/integrate_11d2_incremental.py:187` | the per-week rebuild writes only the tickets whose opened day falls in the folder's own week; spill-over tickets (opened in another week) are logged, not written | 5 W34-folder tickets opened in W33 (W33's own file holds its days) | none recorded | judgement (code comment: 'will be handled by reading the existing parquet') | negligible: <= 6 tickets per week boundary |
| LB1 | labels | `src/orion_ew/labels/labels.py:64` | device health = the v4 issue-type classes of HW_ISSUE_TYPES from keyword hits in title / description / category (ties to Network) | 1,361,483 of 1,725,908 W23-W39 tickets are not device health | v4 label rule (DECISIONS V1 option A) | tested: hand check (gold protocol, label check) | v4 vs v5 decided by a blind check of changed tickets (runs/2026-10-15_label_check/DECISION.md); the 300-ticket accuracy check is still open (docs/thesis/hand_check/) |
| LB2 | labels | `src/orion_ew/labels/labels_v5.py:120` | v4 device-health tickets about chargers, self-checkout, cash recyclers, POS card readers, phones, cameras or recorders are not device health | 162,323 tickets W23-W39 (44.5% of v4 device health); 23 linked to a population PC (0.7% of its v4 device health) | DECISIONS 2026-10-22 (label check): upper end of the truly-device-health share below 0.25 | tested: blind hand check of 30 store-device removals | kept (runs/2026-10-15_label_check/DECISION.md) |
| LB3 | labels | `src/orion_ew/labels/labels_v5.py:115` | liquid spill / cracked or broken screen / dropped device: own flag, never device health | 5,631 tickets W23-W39; 234 linked to a population PC | DECISIONS 2026-10-15 'Rule choices': damage is not a failure telemetry can foresee | judgement (the rule's precision was hand-checked; leaving its PCs out was not trained with and without) | tested in Prompt 11f step 5 (E-phys) |
| LB4 | labels | `scripts/p11c_step1_examples.py:128` | Prompt 11c's W23-W34 examples read the ticket store's is_device_health column, which is the v4 label (identical to v4 on all 1.7M tickets); W35-W39 (data/examples_v6) use v5 | W23-W34: v4 marks 2,514 linked population tickets as device health, v5 2,446 | none (not recorded: the docstring says 'DH tickets') | inconsistency, not a decision | tested in Prompt 11f step 5 (T-labels) |
| LB5 | labels | `src/orion_ew/labels/labels_v5.py:40` | v5 keeps only the store-device removal and the physical-damage flag; every add rule and the routine-request removal are undone | - | DECISIONS 2026-10-22: add rules failed their Wilson lower-end test | tested: blind hand check | add rules dropped, routine-request removal not applied |
| LB6 | labels | `src/orion_ew/labels/labels_v5.py:161` | description and close notes cut to 1,500 characters before labelling | text beyond 1,500 characters | as v4 (ingest) | judgement (inherited) | affects only the keyword label; not measured |
| L1 | links | `scripts/build_fleet_store.py:184` | ticket -> fleet PC: exact full name, else a short name or serial matching exactly one non-ambiguous PC, else a PC name in the text matching exactly one PC | 195,115 of 199,711 v5 device-health tickets W23-W39 (97.7%) link to no PC under the rule in use (the caller links are not used) | DECISIONS 2026-10-14 (link only when exactly one machine matches) | rule (a wrong PC is worse than none) | text-name precision 50/50 (DECISIONS 2026-10-22); reasons per week in step1_drop_per_week.csv (L9) |
| L2 | links | `scripts/build_fleet_store.py:219` | serial numbers in ingest.JUNK_SERIALS (placeholders such as 'to be filled by o.e.m.') never link | 119,985 device-health tickets carry a junk serial | placeholders match many machines | rule |  |
| L3 | links | `scripts/build_fleet_store.py:224` | a serial shared by several fleet PCs links to none | 77 device-health tickets W23-W39 | exactly-one-machine rule | rule |  |
| L4 | links | `scripts/build_fleet_store.py:210` | a CI name whose case variants carry disjoint serials (10 PCs) links to none | 1 ticket(s) | exactly-one-machine rule | rule |  |
| L5 | links | `scripts/build_fleet_store.py:194` | text-name links only for PC names of >= 6 characters with a digit that match exactly one PC | 1,370 device-health tickets W23-W39 linked this way (29.8% of linked) | DECISIONS 2026-10-22 text-name links (precision 50/50, >= 90% bar) | tested: precision hand check | 50/50 correct on already-linked tickets; trained with and without in Prompt 11f step 5 (T-text) |
| L6 | links | `src/orion_ew/data/store.py:254` | store.tickets_v5 (fleet) mapped EVERY link kind of data/fleet/ticket_links.parquet, including the 273,183 'caller' links Prompt 11d2 wrote, although Prompt 11c dropped the caller link | 217,285 caller links (W23-W39 by the cut-off) would have entered any V5.build run under the fleet | Prompt 11c C0b: caller link dropped (CI includes 0) | bug, fixed in Prompt 11f | store.FLEET_LINK_KINDS now limits the links to full name / short name / serial / text name; no frozen model or saved example set used them (examples_v6 predate the caller links; 11c built its own) |
| L7 | links | `src/orion_ew/data/store.py:265` | tickets linked to a PC outside the population are treated as unlinked | see S11 per group | D10 / population decision | see S11 |  |
| L8 | links | `scripts/p11c_step1_examples.py:119` | Prompt 11c's W23-W34 examples use name links only (no serial links); W35-W39 (data/examples_v6) use serial too | 810 serial-linked population device-health tickets W23-W34 | none recorded ('name links' named in the docstring) | inconsistency, not a decision | tested in Prompt 11f step 5 (T-serial) |
| S11 Mac | registry / population | `scripts/build_fleet_store.py:162` | Macs (macOS or Apple): different telemetry, own model planned | 39,996 PCs, 4,254,658 PC-days W23-W39, 18,665 linked tickets, 1,190 device-health tickets on 580 PCs (by 27 Sep) | DECISIONS v6 run: no store-PC counterpart | judgement; Mac data checked in 11c C5b (14 of 15 readings) | joins Prompt 11c2 (separate Mac model) |
| S11 virtual machine | registry / population | `scripts/build_fleet_store.py:162` | is_virtual = 'Yes' | 29,380 PCs, 2,477,416 PC-days W23-W39, 4,609 linked tickets, 102 device-health tickets on 98 PCs (by 27 Sep) | D10 (10 Oct): VMs out (+0.002 then, on the old store population) | tested on the store population only (results/d10_d11_negatives.md) | retested on the fleet in Prompt 11f step 5 (T-vm) |
| S11 chassis type not among store PCs | registry / population | `scripts/build_fleet_store.py:162` | Windows PCs whose chassis type has < 20 store PCs (Detachable, Low Profile Desktop, Tower, Tablet, docking variants, sensor errors) | 1,086 PCs, 106,177 PC-days W23-W39, 30 linked tickets, 3 device-health tickets on 3 PCs (by 27 Sep) | DECISIONS v6 run: the product targets store Windows PCs | judgement | tested in Prompt 11f step 5 (T-other) |
| S11 not Windows | registry / population | `scripts/build_fleet_store.py:162` | operating system not 'windows' (all 113: sensor errors or '[no results]', not another OS) | 113 PCs, 10,798 PC-days W23-W39, 15 linked tickets, 2 device-health tickets on 2 PCs (by 27 Sep) | as above | judgement | tested with T-other |
| S11 ambiguous name (case variants with disjoint serials) | registry / population | `scripts/build_fleet_store.py:162` | two machines under one name | 10 PCs, 1,053 PC-days W23-W39, 0 linked tickets, 0 device-health tickets on 0 PCs (by 27 Sep) | exactly-one-machine rule | rule | 10 PCs |
| S11 chassis rule | registry / population | `scripts/build_fleet_store.py:156` | chassis types kept = those with >= 20 store PCs (Desktop, Notebook, Convertible, Mini PC, All-in-One, Mini Tower, Space Saving, Laptop, Lunch Box) | 1,086 PCs | none recorded for the 20 | judgement (the 20 was not tested) | the group is tested in step 5 (T-other) |
| S11 retired | registry / population | `scripts/integrate_11d2.py:286` | Windows desktops and laptops active 1 Feb - 26 Jul but not on the fleet list: added (in_population True); 10,786 retired VMs not pulled; 7,823 retired Macs / others pulled by Prompt D but not added to the registry | 18,609 retired non-registry hosts; 48 unlinked device-health tickets W23-W39 name one | DECISIONS D2.3 (unbiased: by readings, not tickets) | rule | Mac part joins Prompt 11c2 |
| S12 | registry | `scripts/build_fleet_store.py:150` | PCs whose short host name is shared by several full names: the short-host keyed tables (fleet_agg drivers / apps / system events, users) are not joined for them, and a ticket naming only the short host links to none | 0 population PCs; 0 linked tickets W23-W39 on them | a short-host key cannot tell the machines apart | rule | 0.00% of the population: under the 1% bar |
| S10 | registry | `scripts/build_fleet_store.py:125` | the registry is built from device_daily_detail of W31-W39 (+ the retired PCs): PCs with only performance rows, or first seen after 27 Sep, have no registry row, so they are neither linked nor scored | see step 4 (fleet-list hosts not in the registry) | DECISIONS v6 run: W31-W39 only (test weeks not read) | judgement (by design for training) | serving consequence in V4 |
| S13 | registry | `scripts/build_fleet_store.py:134` | a PC's group (Mac / VM / chassis) is its latest profile up to 27 Sep (not as of each window) | PCs whose profile changed group within W31-W39 (counted in step 4) | none recorded | judgement |  |
| E2 | examples (v6 design, W35-W39) | `src/orion_ew/features/v5_dataset.py:69` | one training example per PC: its first device-health ticket by the cut-off; later device-health tickets of the same PC are not examples | 35 later device-health PC-weeks (of 827) W35-W39 | DECISIONS 2026-10-14 (one training week per PC) | judgement (never trained with and without) | tested in step 5 (T-allDH) |
| E3 | examples (v6 design) | `src/orion_ew/features/v5_dataset.py:79` | half the PCs with no ticket by the cut-off are held out for the test pool and never used in development | 146,910 of 293,937 clean PCs | DECISIONS 2026-10-14 (unseen-PC test) | judgement (share 0.5 by design) | tested in step 5 (T-share: 0.0 and 0.5) |
| E4 | examples (v6 design) | `src/orion_ew/features/v5_dataset.py:71` | a PC with only non-device-health tickets is a negative at its first ticket | - | D11 | tested (results/d10_d11_negatives.md, v4 era) | AUC vs all +0.000 (D10+D11), kept for the ticket-side contrast |
| E5 | examples (v6 design) | `data/examples_v6 (built 23 Oct); scripts/p11c_step4_*.py read it as-is` | the W35-W39 rows were built when the ticket store began on 23 Aug: 'first device-health ticket' ignores June-August tickets, so a PC already positive in W23-W34 can be a W35-W39 positive again | 234 W35-W39 device-health tickets on PCs that are also W23-W34 positives | none recorded | inconsistency | kept as the reference (it is what 11c used); a repeat failure is a real case |
| E6 | examples | `src/orion_ew/features/v5_dataset.py:199` | 50 healthy per case per week (rate = 50 x cases / others), hash 'v6-sample'; in the v6 part the rate is computed before the coverage filter, so rows later dropped for < 7 days count in the denominator | ~74% of W35-W39 others and ~96% of W23-W34 healthy candidates are not sampled | DECISIONS v6 run; 11d S4 / 11d2 D2.7c | tested: 20:1 to 167:1 within 0.008 |  |
| E8 | examples (Saturday design, W23-W34) | `scripts/p11c_step1_examples.py:259` | the healthy sample uses the same hash salt every week, so the same ~4% of PCs are the healthy examples of every week | 141,380 healthy rows W23-W34 on only 15,107 distinct PCs (9.4 rows per PC) | none recorded | judgement (implicit) | tested in step 5 (T-salt) |
| E9 | examples (Saturday design) | `scripts/p11c_step1_examples.py:295` | eligibility counts days in [end - 45, end] (46 days) while the served 45-day window is the 43 days [end - 42, end] | 460 W23-W34 rows dropped when the inputs are computed on 43 days | none | inconsistency (off by 3 days) |  |
| E10 | examples / folds | `runs/2026-10-24_11c/step3_wide_windows.py:79` | Prompt 11c's folds train on every week before the validation week; a Saturday row's 14-day label window can reach into the validation week (W34's window 22 Aug - 4 Sep covers 31 Aug - 4 Sep of W36) | 2026-W36: 82 validation positives' tickets are training labels; 2026-W37: 0 validation positives' tickets are training labels; 2026-W38: 0 validation positives' tickets are training labels; 2026-W39: 0 validation positives' tickets are training labels | none recorded | leak check missing | tested in step 5 (T-purge: those rows left out of the fold's training) |
| E11 | serving / examples | `src/orion_ew/features/features.py:33` | a PC with any ticket in the 14 days up to its window end is a known problem: never alerted (not applied to training rows) | 2,279 of 182,907 R0 rows; 286 of 3,648 device-health rows | V2-V7 one known-problem rule; 11d S8 | tested (11d S8: 7 / 14 / 30 days, < 0.2% of the fleet, no material effect) | kept 14 days |
| E1 | examples | `configs/splits.yaml:18` | nothing opened, labelled or measured after 27 Sep reaches training or tuning | W40-W43 (the tests) | DECISIONS 2026-10-14 weekly splits v5 | design (the locked test) |  |
| E12 | examples | `src/orion_ew/common/config.py:126` | 3 days between window end and the reference day | the 3 days before each reference day | 11d S3 / 11d2 D2.7a | tested (1-14 days) | keep 3 |
| E7 | examples | `src/orion_ew/features/v5_dataset.py:205` | >= 7 days of data in the window | 2,617 R0 rows | window contests v6 / 11c | tested (min coverage 3 / 7 / 14 / 21) | 7 kept |
| E13 | examples | `scripts/pull/snow_history.py (cap 1 Jun); scripts/p11c_step1_examples.py WEEKS = range(23, 35)` | no example before W23: tickets begin 1 Jun | W05-W22 telemetry has no labels | 11b: requested caps | design (no tickets) | a ServiceNow pull for Feb-May would add 17 weeks of examples (NEXT_DOWNLOADS) |
| F3 | model selection | `configs/splits.yaml:85` | the window contests (v6 and 11c step 3) run Random Forest with max_depth 10; the served v6 forest has no depth limit | - | configs/splits.yaml window block | inconsistency (contest vs served setting) | 11c's 'Extra Trees beats Random Forest at long windows' compares a depth-10 forest with unlimited trees |
| V1 | serving | `scripts/v5_production.py:330` | the daily list scores population PCs (registry in_population) with >= 7 days of data | Macs, VMs, other chassis, PCs not in the registry | population decision | see S11 |  |
| V3 | serving | `configs/serving.yaml:6` | weekly list of 50 on Mondays (10 High, 40 Elevated), 14-day horizon | PCs ranked below 50 | DECISIONS v6 final: list design | tested (v6 list design, few hits: indicative) |  |
| V4 | serving | `scripts/build_fleet_store.py:239` | PCs first seen after 27 Sep are not in the registry, so the served list never scores them until the registry is rebuilt | see step 4 | none recorded | gap (not a decision) | the registry should be rebuilt with the serving weeks before each list |
| T1 | examples (Saturday design) | `runs/2026-10-24_11f/step5_tests.json` (B_asfound) | Prompt 11c's frame without the W34 tickets | 248 device-health cases (101 / 125 / 22 in W32 / W33 / W34) | omission | tested | +0.0016 (2/4, CI [-0.008, +0.011]): inside the noise |
| T2 | examples | R1 vs R0 | v5 labels + serial links + physical damage left out + fold-safe windows | - | errors | tested | +0.0204 (3/4, CI [+0.009, +0.034]); serial links +0.0393 |
| T3 | population | J_vm / J_other / J_retired_out | virtual machines, other chassis, retired PCs in or out | 29,380 / 1,199 / 46,421 PCs | D10 / design | tested | -0.0010 / -0.0026 / -0.0034: kept as they are |
| T4 | examples | J_share0 / J_allDH / J_salt / J_nosat / J_known_out | hold-out share, one example per PC, sample salt, W23-W34 rows, known-problem rows | - | design | tested | +0.0009 / +0.0030 / -0.0065 / -0.0260 / -0.0032: none switches |
| T5 | links / labels | J_notext / J_phys_kept / J_v6from_jun | text-name links, physical damage, ticket history from 1 Jun | - | rule | tested | -0.0754 / -0.0013 / -0.0010 |

### 2a. Parse stage of the raw files (W31-W39, fleet_uniform)

| table | raw rows | rows without a PC name | rows with a bad date | PC-days kept | PC-days with several raw rows (maximum kept) | values present but read as missing |
|---|---:|---:|---:|---:|---:|---|
| application_crash_daily_log | 23,595,987 | 10 | 0 | 21,250,063 | 283,532 | crash_count 15,331,879 |
| device_daily_detail | 21,456,038 | 6 | 0 | 21,248,968 | 126,294 | disk_used_percent 6,081; disk_free_space_gb 5,503; device_uptime_days 4,657 |
| device_performance_daily_summary | 21,456,345 | 6 | 0 | 21,249,270 | 126,293 | performance_overall_score 848,987; avg_cpu_utilization 805,478; avg_cpu_kernel_utilization 807,092; avg_cpu_queue_length 2,377,645; avg_memory_utilization 878,072; memory_pressure_avg 19,154,942 |
| device_performance_event_daily_summary | 40,169,116 | 12 | 0 | 21,248,674 | 144,945 | event_match_count 3,880,999 |

Per week: `runs/2026-10-24_11f/step1_raw_parse.csv`. Event rows without a category (or '[no results]'): 3,886,913 (counted in no reading). Crash rows read as missing are mostly '[no results]' rows: a PC-day with no crash gets crash_count 0.

### 2b. Per week

**Tickets and labels (opened 1 Jun - 27 Sep)**

| week | tickets | device health v4 | store-device removal | physical damage flag | device health v5 | v5 DH linked (population) | store-device, linked | physical damage, linked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-W23 | 104,367 | 21,361 | 9,373 | 343 | 11,862 | 159 | 0 | 14 |
| 2026-W24 | 103,121 | 21,229 | 9,101 | 280 | 12,001 | 204 | 2 | 3 |
| 2026-W25 | 103,078 | 21,599 | 9,254 | 317 | 12,191 | 231 | 3 | 8 |
| 2026-W26 | 96,903 | 20,916 | 9,194 | 303 | 11,587 | 190 | 0 | 8 |
| 2026-W27 | 96,472 | 19,534 | 9,228 | 286 | 10,184 | 181 | 2 | 11 |
| 2026-W28 | 97,603 | 20,609 | 9,833 | 321 | 10,624 | 200 | 3 | 16 |
| 2026-W29 | 94,492 | 20,009 | 9,941 | 311 | 9,939 | 217 | 1 | 11 |
| 2026-W30 | 107,051 | 23,471 | 9,915 | 359 | 13,413 | 243 | 3 | 19 |
| 2026-W31 | 103,664 | 25,898 | 10,422 | 338 | 15,363 | 218 | 1 | 23 |
| 2026-W32 | 102,054 | 23,788 | 10,052 | 326 | 13,607 | 204 | 0 | 11 |
| 2026-W33 | 99,658 | 22,244 | 10,488 | 344 | 11,629 | 197 | 1 | 20 |
| 2026-W34 | 100,611 | 22,094 | 9,786 | 327 | 12,172 | 202 | 2 | 18 |
| 2026-W35 | 98,672 | 21,006 | 9,691 | 310 | 11,199 | 203 | 0 | 21 |
| 2026-W36 | 107,192 | 21,466 | 10,267 | 305 | 11,068 | 163 | 2 | 10 |
| 2026-W37 | 101,143 | 20,725 | 8,725 | 340 | 11,845 | 176 | 2 | 13 |
| 2026-W38 | 105,263 | 19,218 | 8,863 | 412 | 10,162 | 162 | 1 | 12 |
| 2026-W39 | 104,564 | 19,258 | 8,190 | 409 | 10,865 | 149 | 0 | 16 |
| **total** | 1,725,908 | 364,425 | 162,323 | 5,631 | 199,711 | 3,299 | 23 | 234 |

**Links of the device-health tickets (v5)**

| week | none | full name | serial | text name | short name | caller | serial matches several machines |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-W23 | 11,038 | 82 | 29 | 88 | 29 | 595 | 1 |
| 2026-W24 | 11,094 | 98 | 64 | 92 | 29 | 624 | - |
| 2026-W25 | 11,161 | 68 | 112 | 98 | 40 | 703 | 9 |
| 2026-W26 | 10,689 | 74 | 98 | 69 | 31 | 616 | 10 |
| 2026-W27 | 9,329 | 80 | 65 | 77 | 34 | 595 | 4 |
| 2026-W28 | 9,760 | 82 | 69 | 87 | 50 | 570 | 6 |
| 2026-W29 | 9,009 | 68 | 121 | 75 | 48 | 613 | 5 |
| 2026-W30 | 12,503 | 68 | 145 | 83 | 34 | 569 | 11 |
| 2026-W31 | 14,343 | 49 | 136 | 80 | 42 | 705 | 8 |
| 2026-W32 | 12,786 | 60 | 107 | 86 | 33 | 529 | 6 |
| 2026-W33 | 10,807 | 58 | 88 | 83 | 28 | 561 | 4 |
| 2026-W34 | 11,901 | 59 | 92 | 85 | 32 | - | 3 |
| 2026-W35 | 10,419 | 46 | 114 | 85 | 26 | 508 | 1 |
| 2026-W36 | 10,256 | 46 | 82 | 71 | 31 | 580 | 2 |
| 2026-W37 | 11,069 | 47 | 87 | 77 | 29 | 532 | 4 |
| 2026-W38 | 9,415 | 36 | 92 | 70 | 23 | 526 | - |
| 2026-W39 | 9,999 | 53 | 83 | 64 | 29 | 634 | 3 |
| **total** | 185,578 | 1,074 | 1,584 | 1,370 | 568 | 9,460 | 77 |

**Why device-health tickets stay unlinked**

| week | CI name = a retired VM / Mac / other PC (not in the registry) | CI name not an Orion PC of 27 Jul - 21 Oct nor a retired one (non-PC item or unmonitored) | CI name on the fleet list but not in the registry | no CI name; serial junk / empty | no CI name; serial not in the fleet |
|---|---:|---:|---:|---:|---:|
| 2026-W23 | 4 | 6,539 | - | 2,274 | 2,817 |
| 2026-W24 | 7 | 6,554 | 1 | 2,529 | 2,627 |
| 2026-W25 | 6 | 5,940 | - | 2,611 | 3,316 |
| 2026-W26 | 4 | 5,967 | - | 2,398 | 2,946 |
| 2026-W27 | 3 | 6,162 | - | 2,392 | 1,371 |
| 2026-W28 | 6 | 6,103 | 1 | 2,272 | 1,954 |
| 2026-W29 | 3 | 5,786 | - | 2,069 | 1,769 |
| 2026-W30 | 1 | 5,946 | - | 2,563 | 4,573 |
| 2026-W31 | - | 6,532 | - | 2,745 | 5,779 |
| 2026-W32 | 2 | 6,045 | - | 2,557 | 4,717 |
| 2026-W33 | 5 | 6,809 | 1 | 2,394 | 2,163 |
| 2026-W34 | 4 | 6,904 | - | 2,990 | 2,006 |
| 2026-W35 | 1 | 6,048 | - | 2,962 | 1,917 |
| 2026-W36 | 1 | 6,069 | - | 2,708 | 2,060 |
| 2026-W37 | 1 | 6,204 | - | 3,382 | 2,018 |
| 2026-W38 | - | 4,929 | - | 2,867 | 2,145 |
| 2026-W39 | - | 5,615 | - | 2,927 | 2,094 |
| **total** | 48 | 104,152 | 3 | 44,640 | 46,272 |

**PC-days per registry group (fleet telemetry)**

| week | in | retired | Mac | virtual machine | chassis type not among store PCs | not Windows | ambiguous name (case variants with disjoint serials) | (not in registry) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-W23 | 1,823,311 | 91,594 | 237,555 | 122,250 | 6,008 | 663 | 54 | 841 |
| 2026-W24 | 1,832,924 | 84,568 | 238,852 | 123,841 | 6,114 | 656 | 55 | 805 |
| 2026-W25 | 1,842,436 | 78,840 | 240,216 | 125,986 | 6,162 | 654 | 54 | 736 |
| 2026-W26 | 1,856,222 | 70,638 | 241,765 | 127,139 | 6,232 | 641 | 56 | 654 |
| 2026-W27 | 1,872,821 | 59,016 | 243,245 | 131,680 | 6,261 | 627 | 56 | 515 |
| 2026-W28 | 1,886,526 | 44,848 | 246,065 | 136,379 | 6,265 | 656 | 56 | 400 |
| 2026-W29 | 1,905,164 | 28,734 | 250,179 | 144,777 | 6,383 | 662 | 56 | 329 |
| 2026-W30 | 1,920,530 | 10,998 | 252,713 | 170,906 | 6,467 | 690 | 61 | 119 |
| 2026-W31 | 1,933,117 | 34 | 254,727 | 190,509 | 6,540 | 697 | 66 | 43 |
| 2026-W32 | 1,934,406 | 11 | 255,581 | 187,880 | 6,514 | 682 | 63 | 126 |
| 2026-W33 | 1,935,366 | - | 256,680 | 181,222 | 6,375 | 625 | 63 | 128 |
| 2026-W34 | 1,937,583 | - | 257,443 | 174,215 | 6,269 | 625 | 63 | 126 |
| 2026-W35 | 1,943,981 | - | 257,113 | 164,939 | 6,244 | 619 | 70 | 133 |
| 2026-W36 | 1,947,244 | - | 256,502 | 148,782 | 6,187 | 612 | 70 | 126 |
| 2026-W37 | 1,949,040 | - | 256,086 | 135,484 | 6,060 | 594 | 70 | 126 |
| 2026-W38 | 1,951,374 | - | 254,954 | 108,746 | 6,054 | 567 | 70 | 126 |
| 2026-W39 | 1,957,909 | - | 254,982 | 102,681 | 6,042 | 528 | 70 | 126 |
| **total** | 32,429,954 | 469,281 | 4,254,658 | 2,477,416 | 106,177 | 10,798 | 1,053 | 5,459 |

**Linked device-health tickets per registry group**

| week | in | retired | Mac | virtual machine | chassis type not among store PCs | not Windows |
|---|---:|---:|---:|---:|---:|---:|
| 2026-W23 | 131 | 28 | 58 | 10 | 1 | 0 |
| 2026-W24 | 172 | 32 | 66 | 12 | - | 1 |
| 2026-W25 | 196 | 35 | 79 | 8 | - | - |
| 2026-W26 | 175 | 15 | 78 | 4 | 0 | - |
| 2026-W27 | 171 | 10 | 59 | 15 | 1 | - |
| 2026-W28 | 199 | 1 | 77 | 11 | - | 0 |
| 2026-W29 | 213 | 4 | 87 | 8 | 0 | 0 |
| 2026-W30 | 241 | 2 | 76 | 11 | 0 | 0 |
| 2026-W31 | 215 | 3 | 85 | 3 | - | 1 |
| 2026-W32 | 200 | 4 | 77 | 4 | 1 | 0 |
| 2026-W33 | 196 | 1 | 59 | 1 | 0 | 0 |
| 2026-W34 | 200 | 2 | 63 | 3 | 0 | 0 |
| 2026-W35 | 200 | 3 | 68 | 0 | 0 | - |
| 2026-W36 | 162 | 1 | 61 | 6 | 0 | - |
| 2026-W37 | 174 | 2 | 63 | 1 | 0 | - |
| 2026-W38 | 162 | 0 | 57 | 2 | 0 | - |
| 2026-W39 | 147 | 2 | 77 | 3 | 0 | - |
| **total** | 3,154 | 145 | 1,190 | 102 | 3 | 2 |

**Prompt 11c's W23-W34 rows rebuilt (R0)**

| week | dh_in_window | dh_with_7_days | dh in examples_11c (as built) | eligible | healthy_candidates | rate | healthy_sampled |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-W23 | 307 | 284 | 284 | 286,133 | 285,849 | 0.050 | 14,040 |
| 2026-W24 | 255 | 235 | 235 | 285,774 | 285,539 | 0.041 | 11,614 |
| 2026-W25 | 231 | 209 | 209 | 286,311 | 286,102 | 0.037 | 10,357 |
| 2026-W26 | 269 | 240 | 240 | 287,000 | 286,760 | 0.042 | 11,853 |
| 2026-W27 | 283 | 261 | 261 | 287,941 | 287,680 | 0.045 | 12,900 |
| 2026-W28 | 252 | 234 | 234 | 288,844 | 288,610 | 0.041 | 11,532 |
| 2026-W29 | 240 | 220 | 220 | 289,297 | 289,077 | 0.038 | 10,864 |
| 2026-W30 | 254 | 231 | 231 | 290,023 | 289,792 | 0.040 | 11,380 |
| 2026-W31 | 256 | 239 | 239 | 290,221 | 289,982 | 0.041 | 11,785 |
| 2026-W32 | 263 | 247 | 145 | 290,584 | 290,337 | 0.043 | 12,157 |
| 2026-W33 | 267 | 253 | 128 | 290,445 | 290,192 | 0.044 | 12,457 |
| 2026-W34 | 235 | 221 | 199 | 290,116 | 289,895 | 0.038 | 10,898 |
| **total** | 3,112 | 2,874 | 2,625 | 3,462,689 | 3,459,815 | 0 | 141,837 |

**W35-W39 rows (v6 design) before sampling**

| week | v6 part: device health before sampling | v6 part: others before sampling | v6 part: sampling rate |
|---|---:|---:|---:|
| 2026-W35 | 193 | 37,144 | 0.260 |
| 2026-W36 | 162 | 31,553 | 0.257 |
| 2026-W37 | 167 | 32,145 | 0.260 |
| 2026-W38 | 150 | 28,854 | 0.260 |
| 2026-W39 | 132 | 25,821 | 0.256 |
| **total** | 804 | 155,517 | 1 |

**Coverage drops, known problems, one example per PC (R0)**

| week | rows dropped: < 7 days in the 42-day span | rows a 14-day known-problem rule would hide | device-health rows it would hide | later device-health tickets ignored (one example per PC), distinct PC-weeks |
|---|---:|---:|---:|---:|
| 2026-W23 | 56 | 54 | 8 | - |
| 2026-W24 | 25 | 124 | 14 | - |
| 2026-W25 | 25 | 157 | 18 | - |
| 2026-W26 | 37 | 197 | 14 | - |
| 2026-W27 | 51 | 240 | 24 | - |
| 2026-W28 | 32 | 204 | 18 | - |
| 2026-W29 | 38 | 180 | 19 | - |
| 2026-W30 | 40 | 179 | 19 | - |
| 2026-W31 | 33 | 178 | 23 | - |
| 2026-W32 | 38 | 158 | 19 | - |
| 2026-W33 | 49 | 173 | 21 | - |
| 2026-W34 | 36 | 167 | 22 | - |
| 2026-W35 | 588 | 169 | 27 | 6 |
| 2026-W36 | 437 | 72 | 15 | - |
| 2026-W37 | 430 | 14 | 12 | 6 |
| 2026-W38 | 377 | 5 | 5 | 9 |
| 2026-W39 | 325 | 8 | 8 | 14 |
| **total** | 2,617 | 2,279 | 286 | 35 |

## 3. Population: every one of the 385,652 fleet PCs

The fleet list (385,652 hosts with core readings 27 Jul - 21 Oct) in groups; device-health tickets (v5 labels, opened 1 Jun - 27 Sep) are those linked by the fleet rule (full name, short name, serial, text name); for hosts without a registry row, tickets whose CI short name equals the host. `step4_population_hosts.csv.gz` has one row per host.

| group | PCs | linked tickets | device-health tickets | PCs with device health | what it is | in the early warning? |
|---|---:|---:|---:|---:|---|---|
| in | 303,299 | 40,848 | 3,154 | 2,820 | Windows desktops / laptops of the store chassis types | yes (the population) |
| Mac | 39,996 | 18,665 | 1,190 | 580 | Apple Macs (macOS) | yes, as its own model: Prompt 11c2 (1,190 device-health tickets on 580 PCs, 3.0 per 100 PCs against 1.0 for Windows) |
| virtual machine | 29,380 | 4,609 | 102 | 98 | is_virtual = Yes | candidate segment: Prompt 11c2 (adds no cost to the Windows score; 0.82 vs 0.68 inside the group on 12 cases) |
| not in registry: device rows only after 27 Sep (new PC) | 11,761 | 98 | 6 | 6 | first device rows after 27 Sep (W40-W43 arrivals), mostly Windows desktops / notebooks | yes: serving gap - the registry must be rebuilt with the serving weeks (436 are Mac17,8, 368 virtual: to 11c2) |
| chassis type not among store PCs | 1,086 | 30 | 3 | 3 | Windows PCs with Detachable, Low Profile Desktop, Tower, Tablet, docking variants or sensor-error chassis | no: 3 device-health tickets in 17 weeks |
| not Windows | 113 | 15 | 2 | 2 | OS unknown (sensor errors, '[no results]') | no: 2 tickets |
| ambiguous name (case variants with disjoint serials) | 10 | 0 | 0 | 0 | two machines under one name | no: 10 PCs, 0 tickets |
| not in registry: performance rows only (no device-detail day) | 7 | 0 | 0 | 0 | 7 hosts with performance rows and no device row | no |
| **total** | 385,652 | | | | | |

Outside the fleet list:

- retired Windows desktops / laptops (in the population): pcs 46,421, device_health_tickets 145
- retired, not in the registry (Prompt D pulled the Mac / other readings, not built into the store): pcs 18,609, virtual 10,786, mac 6,754, device_health_tickets_naming_them 50

Population PCs by chassis (`in` group):

| chassis | PCs | device-health tickets |
|---|---:|---:|
| Desktop | 166,701 | 848 |
| Notebook | 102,293 | 1,734 |
| Convertible | 11,294 | 32 |
| Mini PC | 10,089 | 293 |
| Mini Tower | 3,222 | 169 |
| sensor error / empty | 2,522 | 50 |
| All-in-One | 2,345 | 5 |
| Space Saving | 2,313 | 15 |
| Laptop | 952 | 1 |
| Lunch Box | 868 | 2 |
| other chassis: Tower | 419 | 0 |
| other chassis: Low Profile Desktop | 280 | 5 |
| Mac model | 1 | 0 |

By role (`in` group):

| role | PCs | device-health tickets |
|---|---:|---:|
| Standard | 205,565 | 2,938 |
| Kiosk | 90,947 | 199 |
| Empty string found | 5,016 | 9 |
| Not Provided | 1,517 | 7 |
| Kiosk1809 | 137 | 0 |
| Tanium reports no results | 81 | 0 |
| Development | 33 | 1 |
| Standard1809 | 2 | 0 |
| Kiosk, Kiosk | 1 | 0 |

## 4. What the sources hold that we never took

269 of 380 Orion catalog columns were never pulled; 11 of 28 tables entirely. macOS logs: none in `data_oasis_orion_raw_vw` (the Windows event log holds no row for any of the 39,996 Macs). The columns with a clear use (written as exact queries into `docs/NEXT_DOWNLOADS.md`):

| table.column | what it holds | likely use | decision |
|---|---|---|---|
| application_crash_daily_log.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| application_performance_daily_summary.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| battery_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_daily_detail.network_gateway | default gateway | store / site of the PC: site-level ticket rates, a link from tickets' department to PCs | take (same query; privacy scan in Prompt 14) |
| device_daily_detail.device_last_online_ts | last time online | connectivity gaps; coverage | take (same query) |
| device_daily_detail.device_last_reboot_ts | last reboot time | reboot pattern beside uptime (crash reboots) | take (same query) |
| device_daily_detail.os_install_date | date the OS was installed (a reimage resets it) | days since (re)install: a recent reimage marks a PC that was just repaired; PC age proxy | take |
| device_daily_detail.ad_primary_user | Active Directory primary user | a second route for the caller link (the id.suffix callers did not match last_logged_in_user) | take |
| device_daily_detail.cpu_architecture | x64 / arm64 | segment | take (same query) |
| device_daily_detail.custom_tags | Tanium custom tags | site / function groups; known-target tags | take (same query) |
| device_disk_latency_daily_detail.computer_name | disk latency (ms) per disk and day, from 12 Aug 2026 [column computer_name] | disk / slowness failures; not covered by any pulled reading | take |
| device_disk_latency_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_disk_latency_daily_detail.disk | disk latency (ms) per disk and day, from 12 Aug 2026 [column disk] | disk / slowness failures; not covered by any pulled reading | take |
| device_disk_latency_daily_detail.metric_type | disk latency (ms) per disk and day, from 12 Aug 2026 [column metric_type] | disk / slowness failures; not covered by any pulled reading | take |
| device_disk_latency_daily_detail.latency_ms | disk latency (ms) per disk and day, from 12 Aug 2026 [column latency_ms] | disk / slowness failures; not covered by any pulled reading | take |
| device_disk_latency_daily_detail.load_date | disk latency (ms) per disk and day, from 12 Aug 2026 [column load_date] | disk / slowness failures; not covered by any pulled reading | take |
| device_driver_errors_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_drivers_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_drivers_daily_detail.driver_class | device class of the driver (DiskDrive, Display, Net ...) | group driver changes by device class (storage driver updates before disk tickets) | take only after asking (> 200 GB) |
| device_performance_category_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_performance_daily_summary.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| device_performance_event_daily_summary.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| dhcp_interface_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| event_details_daily_log.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| gpu_utilization_daily_detail.computer_name | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column computer_name] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| gpu_utilization_daily_detail.gpu_index | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column gpu_index] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.gpu_name | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column gpu_name] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.avg_utilization | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column avg_utilization] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.min_utilization | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column min_utilization] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.max_utilization | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column max_utilization] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.sample_count | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column sample_count] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.time_period_start | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column time_period_start] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.time_period_end | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column time_period_end] | slowness / display faults | take (aggregated per PC-day) |
| gpu_utilization_daily_detail.load_date | GPU utilisation per GPU and day, from 16 Apr, 51% filled [column load_date] | slowness / display faults | take (aggregated per PC-day) |
| hygiene_checks_daily_summary.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| installed_application_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| intune_mdm_certificate_status_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| network_adapter_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| remediation_action_log.load_date | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column load_date] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.run_date | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column run_date] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.action | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column action] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.action_version | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column action_version | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.model_version | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column model_version] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| remediation_action_log.computer_name | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column computer_name] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.serial_number | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column serial_number] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.os | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column os] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.target_key | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column target_key] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.remediation_tag | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column remediation_ta | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.dispatched_ts | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column dispatched_ts] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.completed_ts | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column completed_ts] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.status | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column status] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.retry_count | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column retry_count] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.disk_total_gb_before | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column disk_total_gb_ | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.disk_free_gb_before | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column disk_free_gb_b | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.disk_total_gb_after | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column disk_total_gb_ | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.disk_free_gb_after | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column disk_free_gb_a | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.freed_mb | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column freed_mb] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.precondition_detail | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column precondition_d | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.error | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column error] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.user_context | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column user_context] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.user_profile_resolved | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column user_profile_r | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.cleanup_error_count | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column cleanup_error_ | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.target_results | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column target_results | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| remediation_action_log.raw_result | Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status [column raw_result] | a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on | take |
| slowness_predictions_daily.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| slowness_predictions_daily.computer_name | Orion's own slowness risk score per PC and day, from 9 Sep [column computer_name] | baseline to beat; possible input | take |
| slowness_predictions_daily.serial_number | Orion's own slowness risk score per PC and day, from 9 Sep [column serial_number] | baseline to beat; possible input | take |
| slowness_predictions_daily.domain | Orion's own slowness risk score per PC and day, from 9 Sep [column domain] | baseline to beat; possible input | take |
| slowness_predictions_daily.model | Orion's own slowness risk score per PC and day, from 9 Sep [column model] | baseline to beat; possible input | take |
| slowness_predictions_daily.prediction_date | Orion's own slowness risk score per PC and day, from 9 Sep [column prediction_date] | baseline to beat; possible input | take |
| slowness_predictions_daily.risk_level | Orion's own slowness risk score per PC and day, from 9 Sep [column risk_level] | baseline to beat; possible input | take |
| slowness_predictions_daily.risk_score | Orion's own slowness risk score per PC and day, from 9 Sep [column risk_score] | baseline to beat; possible input | take |
| slowness_predictions_daily.risk_reasons | Orion's own slowness risk score per PC and day, from 9 Sep [column risk_reasons] | baseline to beat; possible input | take |
| slowness_predictions_daily.first_flagged_date | Orion's own slowness risk score per PC and day, from 9 Sep [column first_flagged_date] | baseline to beat; possible input | take |
| slowness_predictions_daily.days_in_current_state | Orion's own slowness risk score per PC and day, from 9 Sep [column days_in_current_state] | baseline to beat; possible input | take |
| slowness_predictions_daily.is_newly_flagged | Orion's own slowness risk score per PC and day, from 9 Sep [column is_newly_flagged] | baseline to beat; possible input | take |
| slowness_predictions_daily.context_json | Orion's own slowness risk score per PC and day, from 9 Sep [column context_json] | baseline to beat; possible input | take |
| slowness_predictions_daily.source_data_date | Orion's own slowness risk score per PC and day, from 9 Sep [column source_data_date] | baseline to beat; possible input | take |
| slowness_predictions_daily.data_is_stale | Orion's own slowness risk score per PC and day, from 9 Sep [column data_is_stale] | baseline to beat; possible input | take |
| slowness_predictions_daily.total_scored | Orion's own slowness risk score per PC and day, from 9 Sep [column total_scored] | baseline to beat; possible input | take |
| slowness_predictions_daily.flag_rate | Orion's own slowness risk score per PC and day, from 9 Sep [column flag_rate] | baseline to beat; possible input | take |
| slowness_predictions_daily.load_date | Orion's own slowness risk score per PC and day, from 9 Sep [column load_date] | baseline to beat; possible input | take |
| slowness_tanium_targets_daily.target_id | PCs Orion targets for slowness actions, from 13 Sep [column target_id] | known-target flag | take |
| slowness_tanium_targets_daily.serial_number | PCs Orion targets for slowness actions, from 13 Sep [column serial_number] | known-target flag | take |
| slowness_tanium_targets_daily.computer_name | PCs Orion targets for slowness actions, from 13 Sep [column computer_name] | known-target flag | take |
| slowness_tanium_targets_daily.tag_1 | PCs Orion targets for slowness actions, from 13 Sep [column tag_1] | known-target flag | take |
| slowness_tanium_targets_daily.tag_count | PCs Orion targets for slowness actions, from 13 Sep [column tag_count] | known-target flag | take |
| slowness_tanium_targets_daily.load_date | PCs Orion targets for slowness actions, from 13 Sep [column load_date] | known-target flag | take |
| stability_predictions_daily.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| stability_predictions_daily.computer_name | Orion's own stability risk score, from 9 Sep [column computer_name] | baseline; possible input | take |
| stability_predictions_daily.serial_number | Orion's own stability risk score, from 9 Sep [column serial_number] | baseline; possible input | take |
| stability_predictions_daily.domain | Orion's own stability risk score, from 9 Sep [column domain] | baseline; possible input | take |
| stability_predictions_daily.model | Orion's own stability risk score, from 9 Sep [column model] | baseline; possible input | take |
| stability_predictions_daily.prediction_date | Orion's own stability risk score, from 9 Sep [column prediction_date] | baseline; possible input | take |
| stability_predictions_daily.risk_level | Orion's own stability risk score, from 9 Sep [column risk_level] | baseline; possible input | take |
| stability_predictions_daily.risk_score | Orion's own stability risk score, from 9 Sep [column risk_score] | baseline; possible input | take |
| stability_predictions_daily.risk_reasons | Orion's own stability risk score, from 9 Sep [column risk_reasons] | baseline; possible input | take |
| stability_predictions_daily.first_flagged_date | Orion's own stability risk score, from 9 Sep [column first_flagged_date] | baseline; possible input | take |
| stability_predictions_daily.days_in_current_state | Orion's own stability risk score, from 9 Sep [column days_in_current_state] | baseline; possible input | take |
| stability_predictions_daily.is_newly_flagged | Orion's own stability risk score, from 9 Sep [column is_newly_flagged] | baseline; possible input | take |
| stability_predictions_daily.context_json | Orion's own stability risk score, from 9 Sep [column context_json] | baseline; possible input | take |
| stability_predictions_daily.source_data_date | Orion's own stability risk score, from 9 Sep [column source_data_date] | baseline; possible input | take |
| stability_predictions_daily.data_is_stale | Orion's own stability risk score, from 9 Sep [column data_is_stale] | baseline; possible input | take |
| stability_predictions_daily.total_scored | Orion's own stability risk score, from 9 Sep [column total_scored] | baseline; possible input | take |
| stability_predictions_daily.flag_rate | Orion's own stability risk score, from 9 Sep [column flag_rate] | baseline; possible input | take |
| stability_predictions_daily.load_date | Orion's own stability risk score, from 9 Sep [column load_date] | baseline; possible input | take |
| stability_tanium_targets_daily.target_id | PCs targeted for stability actions, from 13 Sep [column target_id] | known-target flag | take |
| stability_tanium_targets_daily.serial_number | PCs targeted for stability actions, from 13 Sep [column serial_number] | known-target flag | take |
| stability_tanium_targets_daily.computer_name | PCs targeted for stability actions, from 13 Sep [column computer_name] | known-target flag | take |
| stability_tanium_targets_daily.tag_1 | PCs targeted for stability actions, from 13 Sep [column tag_1] | known-target flag | take |
| stability_tanium_targets_daily.tag_count | PCs targeted for stability actions, from 13 Sep [column tag_count] | known-target flag | take |
| stability_tanium_targets_daily.load_date | PCs targeted for stability actions, from 13 Sep [column load_date] | known-target flag | take |
| storage_predictions_daily.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| storage_predictions_daily.computer_name | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column computer_name] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.serial_number | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column serial_number] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.domain | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column domain] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.prediction_date | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column prediction_date] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.storage_risk_level | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column storage_risk_level] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.overall_severity | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column overall_severity] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.storage_reasons | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column storage_reasons] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.first_flagged_date | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column first_flagged_date] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.days_in_current_state | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column days_in_current_stat | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.is_newly_flagged | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column is_newly_flagged] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_disk_low | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_disk_low] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_smart_failure | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_smart_failure] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_disk_capacity_event | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_disk_capacity_e | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_disk_latency | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_disk_latency] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_slow_boot | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_slow_boot] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.flag_disk_decline | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column flag_disk_decline] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disk_low_worsening | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disk_low_worsening] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.cross_stability_signal | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column cross_stability_sign | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disk_severity | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disk_severity] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.smart_severity | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column smart_severity] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disk_free_gb | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disk_free_gb] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disk_delta_7d | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disk_delta_7d] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.smart_days_in_window | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column smart_days_in_window | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.smart_first_seen_in_window | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column smart_first_seen_in_ | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.diskcap_event_count_7d | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column diskcap_event_count_ | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disklat_event_count_7d | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disklat_event_count_ | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.slow_boot_count_7d | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column slow_boot_count_7d] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.disk_last_seen | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column disk_last_seen] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.source_data_date | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column source_data_date] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.data_is_stale | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column data_is_stale] | baseline for disk failures; possible inputs | take |
| storage_predictions_daily.load_date | Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul [column load_date] | baseline for disk failures; possible inputs | take |
| system_events_daily_log.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| tanium_targets_daily.target_id | PCs targeted by Tanium actions, from 3 Aug [column target_id] | known-target flag | take |
| tanium_targets_daily.serial_number | PCs targeted by Tanium actions, from 3 Aug [column serial_number] | known-target flag | take |
| tanium_targets_daily.computer_name | PCs targeted by Tanium actions, from 3 Aug [column computer_name] | known-target flag | take |
| tanium_targets_daily.tag_1 | PCs targeted by Tanium actions, from 3 Aug [column tag_1] | known-target flag | take |
| tanium_targets_daily.tag_count | PCs targeted by Tanium actions, from 3 Aug [column tag_count] | known-target flag | take |
| tanium_targets_daily.load_date | PCs targeted by Tanium actions, from 3 Aug [column load_date] | known-target flag | take |
| top_process_metric_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| user_profile_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |
| wireless_network_daily_detail.computer_id | Tanium's stable machine id | would fix name changes and the 10 ambiguous names; tickets do not carry it | take (once) |

ServiceNow: 22 of 105 stored fields are used; 17 unused fields have a use (see `step3_servicenow_fields.csv`). The full list with the reason for every column: `runs/2026-10-24_11f/step3_source_gaps.csv`.

## 5. Fixed numbers

`docs/thesis/PARAMETERS.md` lists all 867 values: rule 254, design 172, report setting 119, not used by v6 / v7 113, values tried (grid) 85, tested 73, judgement 51. Its section 2 lists the judgement calls.

## 6. The judgement calls tested in Prompt 11f

All twenty-four frames, one row each. Gains are on R0's validation rows against the variant's base (R0 for corrections, R1 for judgement calls, the Random Forest of the same span for the window checks). The bootstrap interval is of the mean over the four folds.

| variant | what | rows | device health | AUC on R0's validation rows W36 / W37 / W38 / W39 | mean | vs | gain per fold | mean gain | better | bootstrap 95% | mean precision top 100 | own rows AUC W36-W39 | decision |
|---|---|---:|---:|---|---:|---|---|---:|---:|---|---:|---|---|
| R0 | Prompt 11c's frame rebuilt (W34 tickets restored) | 182,907 | 3,648 | 0.7789 / 0.7251 / 0.7579 / 0.7771 | 0.7597 |  | - | - | -/4 | - | 0.140 | 0.7789 / 0.7251 / 0.7579 / 0.7771 | reference |
| B_asfound | as Prompt 11c built it: W34 tickets (17-23 Aug) missing | 170,431 | 3,400 | 0.7871 / 0.7201 / 0.7628 / 0.7753 | 0.7613 | R0 | +0.0082 / -0.0050 / +0.0049 / -0.0018 | +0.0016 | 2/4 | [-0.0082, +0.0106] | 0.143 | 0.7871 / 0.7201 / 0.7628 / 0.7753 | corrected |
| C_labels_v5 | W23-W34 labels v5 (as W35-W39) instead of v4 | 180,096 | 3,591 | 0.7742 / 0.7273 / 0.7735 / 0.7825 | 0.7644 | R0 | -0.0047 / +0.0022 / +0.0156 / +0.0054 | +0.0046 | 3/4 | [-0.0037, +0.0124] | 0.148 | 0.7742 / 0.7273 / 0.7735 / 0.7825 | corrected |
| C_serial | W23-W34 serial links added (as W35-W39) | 265,199 | 5,261 | 0.8514 / 0.7708 / 0.7876 / 0.7863 | 0.7990 | R0 | +0.0725 / +0.0458 / +0.0297 / +0.0092 | +0.0393 | 4/4 | [+0.0270, +0.0509] | 0.165 | 0.8514 / 0.7708 / 0.7876 / 0.7863 | corrected |
| C_phys_sat | W23-W34 physical-damage PCs left out (as W35-W39) | 181,389 | 3,618 | 0.7748 / 0.7105 / 0.7766 / 0.7797 | 0.7604 | R0 | -0.0041 / -0.0146 / +0.0187 / +0.0025 | +0.0006 | 2/4 | [-0.0076, +0.0087] | 0.150 | 0.7748 / 0.7105 / 0.7766 / 0.7797 | corrected |
| C_purge | Saturday rows whose label window reaches the validation week left out of that fold | 182,907 | 3,648 | 0.7129 / 0.7251 / 0.7579 / 0.7771 | 0.7432 | R0 | -0.0660 / +0.0000 / +0.0000 / +0.0000 | -0.0165 | 0/4 | [-0.0234, -0.0103] | 0.130 | 0.7129 / 0.7251 / 0.7579 / 0.7771 | corrected |
| R1 | all four corrections (v5 labels, serial links, physical damage left out, fold-safe label windows) | 257,882 | 5,116 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | 0.7801 | R0 | -0.0048 / +0.0471 / +0.0210 / +0.0182 | +0.0204 | 3/4 | [+0.0088, +0.0342] | 0.150 | 0.7741 / 0.7722 / 0.7789 / 0.7954 | corrected |
| J_vm | virtual machines in the population | 265,652 | 5,264 | 0.7632 / 0.7754 / 0.7872 / 0.7909 | 0.7792 | R1 | -0.0110 / +0.0032 / +0.0083 / -0.0044 | -0.0010 | 2/4 | [-0.0075, +0.0059] | 0.148 | 0.7701 / 0.7876 / 0.7981 / 0.8000 | keep the current rule |
| J_other | Windows PCs of the other chassis types and OS-unknown PCs in the population | 258,177 | 5,121 | 0.7569 / 0.7721 / 0.7866 / 0.7944 | 0.7775 | R1 | -0.0172 / -0.0001 / +0.0077 / -0.0010 | -0.0026 | 1/4 | [-0.0088, +0.0045] | 0.145 | 0.7580 / 0.7724 / 0.7855 / 0.7938 | keep the current rule |
| J_retired_out | retired PCs (active Feb-Jul, gone by 27 Jul) out of the population | 249,899 | 4,951 | 0.7631 / 0.7686 / 0.7870 / 0.7884 | 0.7768 | R1 | -0.0110 / -0.0036 / +0.0081 / -0.0069 | -0.0034 | 1/4 | [-0.0099, +0.0038] | 0.152 | 0.7631 / 0.7686 / 0.7870 / 0.7884 | keep the current rule |
| J_share0 | no clean PCs held out for the test pool (clean_pc_test_share 0) | 257,879 | 5,116 | 0.7731 / 0.7675 / 0.7929 / 0.7907 | 0.7810 | R1 | -0.0010 / -0.0047 / +0.0139 / -0.0047 | +0.0009 | 1/4 | [-0.0052, +0.0080] | 0.142 | 0.7785 / 0.7706 / 0.7997 / 0.7974 | keep the current rule |
| J_allDH | W35-W39: every device-health ticket a positive (one per PC per week) | 258,955 | 5,138 | 0.7741 / 0.7722 / 0.7804 / 0.8061 | 0.7832 | R1 | +0.0000 / +0.0000 / +0.0015 / +0.0107 | +0.0030 | 2/4 | [-0.0013, +0.0080] | 0.155 | 0.7741 / 0.7758 / 0.7836 / 0.8163 | keep the current rule |
| J_notext | no text-name links (training labels) | 155,172 | 3,088 | 0.7044 / 0.6867 / 0.7141 / 0.7138 | 0.7047 | R1 | -0.0697 / -0.0855 / -0.0649 / -0.0816 | -0.0754 | 0/4 | [-0.0936, -0.0562] | 0.100 | 0.7727 / 0.7859 / 0.8414 / 0.8305 | keep the current rule |
| J_phys_kept | physical-damage PCs kept (as non-device-health) | 258,354 | 5,125 | 0.7679 / 0.7737 / 0.7826 / 0.7912 | 0.7788 | R1 | -0.0062 / +0.0015 / +0.0037 / -0.0041 | -0.0013 | 2/4 | [-0.0072, +0.0047] | 0.150 | 0.7695 / 0.7743 / 0.7827 / 0.7913 | keep the current rule |
| J_v6from_jun | W35-W39 first tickets judged on tickets from 1 Jun | 254,012 | 5,039 | 0.7680 / 0.7620 / 0.7945 / 0.7919 | 0.7791 | R1 | -0.0062 / -0.0102 / +0.0156 / -0.0034 | -0.0010 | 1/4 | [-0.0072, +0.0062] | 0.163 | 0.7577 / 0.7542 / 0.7861 / 0.7760 | keep the current rule |
| J_salt | W23-W34 healthy sample salted by week (other PCs each week) | 259,661 | 5,116 | 0.7619 / 0.7686 / 0.7793 / 0.7847 | 0.7736 | R1 | -0.0122 / -0.0036 / +0.0003 / -0.0106 | -0.0065 | 1/4 | [-0.0144, +0.0010] | 0.155 | 0.7619 / 0.7686 / 0.7793 / 0.7847 | keep the current rule |
| J_nosat | no W23-W34 rows (W35-W39 only, as v6) | 38,656 | 777 | 0.7284 / 0.7216 / 0.7645 / 0.8020 | 0.7541 | R1 | -0.0458 / -0.0506 / -0.0144 / +0.0066 | -0.0260 | 1/4 | [-0.0379, -0.0149] | 0.130 | 0.7284 / 0.7216 / 0.7645 / 0.8020 | keep the current rule |
| J_known_out | known-problem rows (a ticket in the 14 days up to the window end) out of training | 257,882 | 5,116 | 0.7599 / 0.7607 / 0.7858 / 0.8015 | 0.7770 | R1 | -0.0142 / -0.0115 / +0.0068 / +0.0061 | -0.0032 | 2/4 | [-0.0103, +0.0039] | 0.150 | 0.7599 / 0.7607 / 0.7858 / 0.8015 | keep the current rule |
| M_rf10_45 | Random Forest depth 10 at span 42 on R1 | 257,882 | 5,116 | 0.7636 / 0.7731 / 0.7826 / 0.7897 | 0.7773 | R1 | -0.0105 / +0.0009 / +0.0037 / -0.0057 | -0.0029 | 2/4 | [-0.0119, +0.0057] | 0.130 | 0.7636 / 0.7731 / 0.7826 / 0.7897 | keep the current rule |
| M_et_45 | Extra Trees depth None at span 42 on R1 | 257,882 | 5,116 | 0.7624 / 0.7825 / 0.7958 / 0.7888 | 0.7824 | R1 | -0.0118 / +0.0104 / +0.0169 / -0.0066 | +0.0022 | 2/4 | [-0.0051, +0.0105] | 0.165 | 0.7624 / 0.7825 / 0.7958 / 0.7888 | keep the current rule |
| M_rf_90 | Random Forest depth None at span 87 on R1 | 257,882 | 5,116 | 0.7827 / 0.7576 / 0.8019 / 0.7948 | 0.7843 | R1 | +0.0086 / -0.0146 / +0.0229 / -0.0005 | +0.0041 | 2/4 | [-0.0071, +0.0159] | 0.150 | 0.7827 / 0.7576 / 0.8019 / 0.7948 | keep the current rule |
| M_rf10_90 | Random Forest depth 10 at span 87 on R1 | 257,882 | 5,116 | 0.7648 / 0.7637 / 0.7853 / 0.7833 | 0.7743 | M_rf_90 | -0.0180 / +0.0061 / -0.0166 / -0.0116 | -0.0100 | 1/4 | [-0.0199, -0.0010] | 0.128 | 0.7648 / 0.7637 / 0.7853 / 0.7833 | keep the current rule |
| M_et_90 | Extra Trees depth None at span 87 on R1 | 257,882 | 5,116 | 0.7793 / 0.7788 / 0.8097 / 0.7862 | 0.7885 | M_rf_90 | -0.0034 / +0.0212 / +0.0078 / -0.0086 | +0.0042 | 2/4 | [-0.0042, +0.0137] | 0.165 | 0.7793 / 0.7788 / 0.8097 / 0.7862 | keep the current rule |
| M_et_90_R0 | Extra Trees depth None at span 87 on R0 | 182,907 | 3,648 | 0.8379 / 0.7423 / 0.7964 / 0.7625 | 0.7848 | M_et_90 | +0.0586 / -0.0365 / -0.0133 / -0.0236 | -0.0037 | 1/4 | [-0.0158, +0.0099] | 0.167 | 0.8379 / 0.7423 / 0.7964 / 0.7625 | keep the current rule |


Controls: leaving W33 out of fold 1 (+0.0133 on that fold), W32 (+0.0072) or W33 + W34 (-0.0486) separate the leak from the data loss; seeds 1 and 2 give the same signs (`step5_controls.json`).

Add-on inputs on the corrected labels and the leak-free week join: `addon_recheck.json` (driver / app flags +0.0221 4/4 kept; 7C top 25 without the domain +0.0250 4/4 kept).

## 7. Judgement calls that remain, and what each would take to test

1. **Text-name links** (30% of the linked device-health tickets; 40-44% of validation positives): precision 50/50 on already-linked tickets, and the model is better on them (AUC 0.774 vs 0.750). Test: a blind hand check of 100 text-linked device-health tickets for whether the PC named is the failing one, then train with only the confirmed ones.
2. **97.7% of device-health tickets link to no PC.** 104,152 name non-PC items; 90,912 name no CI and carry a serial that is junk or not in the fleet (possibly PCs). Test: link by ticket department / site to the PC's site (NEXT_DOWNLOADS item 4: gateway, tags) and hand-check 100 links; needs the download.
3. **Window 45 vs 90 days and Extra Trees vs Random Forest** (R1: +0.0083, CI [-0.001, +0.018]): not decided. Test: Prompt 11c2 reruns the contests on R1 with an unlimited forest and more seeds.
4. **Virtual machines** (102 device-health tickets, 12 in validation): better inside the group when trained with it, on 12 cases. Test: one more month of tickets or the Feb-May tickets (NEXT_DOWNLOADS item 7).
5. **Chassis rule (>= 20 store PCs)**: removes 1,086 PCs and 3 cases; no validation cases (112 rows, 0 positives). Cannot be tested with the cases there are.
6. **15% hash sample** of application performance and event details; **event-log filter** (Critical / Error / Warning on System, Application, Storage, Kernel) and the fleet_agg groups; **top-1 user per week**: set to fit disk or time. Test: needs a new pull of the full tables (hundreds of GB: ask first).
7. **Label accuracy**: the 300-ticket hand check (`docs/thesis/hand_check/`) is still open; every device-health number rests on keyword labels.
8. **ServiceNow `DATE_FILTER` default** is still 'Last 60 days' in `configs/servicenow.yaml`; every day 1 Jun - 21 Oct was recounted against the API and one short day re-pulled, and the W34 store gap is fixed, but a future pull with the default would cut old days short. Test: set it to 365 and recount (cheap, needs VPN).
9. **Registry built on W31-W39**: group = the PC's last profile (4,516 PCs changed group within W31-W39, 18 between Mac and another group), PCs first seen later are unknown (11,761). Test: rebuild with the serving weeks and compare lists.
10. **List design** (weekly 50, High 10 / Elevated 40, Monday, 14 days), **disk-full 90%**, PSI bands, ECE alarm: chosen on 4 lists with 5 hits or by convention. Test: weekly lists over the next weeks (live).
11. **Sample salt** of the Saturday healthy sample is the same every week (-0.0065 when salted by week: kept), **50 healthy per case** (tested 20-167), **Saturday as the reference day**: not tested against other weekdays. Test: Wednesday / Monday reference days on R1 (one run each).
12. **Prompt 11c results trained on `data/examples_11c`** (learning curve, windows, algorithm contest, add-ons, list design) are not yet rerun on R1. Test: Prompt 11c2.

