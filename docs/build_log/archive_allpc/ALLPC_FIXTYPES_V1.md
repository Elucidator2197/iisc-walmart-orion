# ALLPC_FIXTYPES_V1: fix types and support teams in numbers, the same way as the issues

Written for the project owner, 2 Nov 2026. Read only: no model fitted, no data change, no new pull (off VPN), new files only; nothing of `results/allpc_compare_v1/` or any file of step 21i was touched. No PC name, serial, user name, ticket number, ticket text or close-note text is in this file or in `reports/allpc_fixtypes_v1/` (fix-type word labels from KG_V2 and team names are shown). Close-note text was read in memory, embedded in a child process over a pipe and never written; the one scratch table (hashed ticket key, week, hours, issue, team, type) lived in the session scratchpad and is deleted. Free disk stayed above 24 GB (floor 22 GB). No git, no tests, no gate, no `make audit`; no secrets folder was touched. Scripts: `docs/build_log/ALLPC_FIXTYPES_V1_scripts/` (`a_tickets.py`, `b_tables.py`, `c_validation.py`, `d_render.py`, this intro); tables as CSV in `reports/allpc_fixtypes_v1/`.

## What was done

- **Population** (tables 1-3) = ALLPC_SPLIT_V1: Windows + Mac + VM as one, conflicting links removed, readings before the ticket, short-name links dropped, issue rules with C1-C10, each ticket once under its first issue in the order of `reports/allpc_split_v1/issue_order.csv`; the **11 issues** = the 10 predicted issues + Network connectivity (watch). Rebuilt from the ticket store and checked against ALLPC_SPLIT_V1 table 3: all 55 cells (11 issues x 5 blocks) equal. Blocks: history W05-W21 (6,320 tickets), development W22-W37 (8,181), test W38-W42 (2,180, **counts, hours and medians only**: no share, no spread, no issue mix); W43+ (dropped there) is not used. Hours = resolved minus opened, uncapped, always with the ticket count and the median over tickets with hours.
- **Fix type** = the nearest of the 50 centroids of KG_V2 (`results/kg_v2/fixtypes/centroids.npy`) to the MiniLM vector of the close note: inference only, nothing refitted. Check: for the 10,003 tickets that KG_V2 also typed, the type is the same for 100.00%. A close note counts with 3+ characters (KG_V2). **New in this step:** a type is given only when the note holds at least one dictionary word (lower case, 3+ letters, /usr/share/dict/words minus first names, as for the KG_V2 labels); that removes 245 development notes that the KG_V2 rule would have typed (the "side" row of table 1 shows the KG_V2 rule). **Usable fix label** = typed and not one of the 9 generic or survey types dropped in step 21: FT01 "resolved", FT17 "caller closed", FT42 "parent closed resolved" (closed with a parent ticket), FT44 "provided resolved", FT47 "customer non" (customer did not reply), FT48 "resolved" (a second, small type) are **closing phrases**; FT07 (positive / negative opinion with serial and battery words), FT49 (opinion of the technician), FT50 (feedback, delete, appreciate) are **survey templates**. FT07 is the one doubtful case: in KG_V2, 92.6% of its tickets with a known class are "Hardware replaced / repaired", so it is partly a real hardware-swap note; it is kept in the generic list because step 21 and the brief drop it.
- **Support team** = the assignment group of the ticket as stored (final group; a hand-over cannot be counted, KG_V2). **Usable team** = group filled and a team with 30+ tickets of the 11 issues in W05-W37 (my choice; "5+" is in the side row); the spread in table 3 is over all filled groups.
- **Table 4** is **not** the all-PC population. It reads the saved validation results of the **Windows round (validation weeks W32-W36, 8 issues, Windows PCs, 970 tickets with a fix type and 1,305 with a team)**; it is to be redone on all PCs in step 21j. No model was refitted: the saved score matrices of the step-21 methods (`results/compare_v1/kg/scores`, B1 and B3 at their chosen setting, the learned ranker LTR with the PageRank score), of the ranker without the graph score (`results/improve_v1/kg/LTRNOPR_*`, step 22) and of the stage-2 triage I1 (`results/improve_v2/i1/stack_*`) are read; "named in the top 3" is direct A4 with the isotonic maps of step 21 (rebuilt by the same code from the saved out-of-fold scores). The TOTAL rows reproduce the saved tables exactly (B1 272 / 6,809 h, B3 387 / 9,885 h, LTR 407 / 13,577 h for fix types; B1 407 / 12,812 h, B3 656 / 20,305 h, LTR 679 / 22,310 h for teams; the I1 hit rates equal IMPROVE_V2's 8-issue rows). "PC's own history" is B3 (the PC's last fix or team for the issue first, then the counts on its hardware model); the ranker takes B1, B2, B3 and the PageRank score as inputs. The fix types of that round are the 41 usable types; a "right fix" means the ticket's true type is among the method's top 3 for the **named issue**, so a ticket named under another issue than its own counts when the type matches.

## Things to read first

- **Types move over time.** "resolved" (FT01) is 18 history tickets, 969 in development and 338 in test; FT25 (live caption, Driver) is 3, 194 and 32. Types were fitted on Windows tickets of the 8 old issues in W22-W31 and are applied unchanged to Mac, VM, the three new issues and the history weeks; 4,837 of 5,891 typed history tickets and 6,777 of 7,658 typed development tickets are within cosine 0.5 of their centre (table 1, side row). The type mix per issue also differs from KG_V2 because the issue rules changed (C1-C10): for example the Spanish-language "para local" type (FT02) held 532 Disk tickets in KG_V2 and holds 76 tickets over all 11 issues in W05-W37 here (42 Disk tickets in development).
- **A fix type is an outcome label, not a verified fix.** Several types are generic phrases or workflow words; the word labels are noisy.
- **Table 4 groups by the true type**, which is known only after resolution: it shows how many tickets of a type the system gets right (recall), not how often a suggested type is right. Cells under 50 tickets are wide; read the TOTAL and issue rows first. A type that dominates an issue (FT02 in Disk, FT35 in Freezing) is hit by issue popularity alone.
- **Stage-2 triage reads the ticket text at opening**, so it is no early warning; the other methods use only the PC, its history and the alert.

## Table 1. Fix-label funnel and support-team funnel (tickets, hours = resolved minus opened summed, median hours over tickets with hours)

### Fix label

| step | history tickets | history hours | history median h | development tickets | development hours | development median h | test tickets | test hours | test median h |
|---|---|---|---|---|---|---|---|---|---|
| 1. tickets of the 11 issues | 6,320 | 787,484 | 2.9 | 8,181 | 547,284 | 1.5 | 2,180 | 94,470 | 1.3 |
| 2. with a close note (3+ characters) | 6,091 | 727,328 | 2.6 | 7,903 | 491,586 | 1.3 | 2,040 | 80,118 | 1.2 |
| 3. close note with a dictionary word | 5,891 | 708,903 | 2.5 | 7,658 | 480,420 | 1.2 | 1,945 | 76,311 | 1.1 |
| 4. assigned a fix type (nearest of the 50 types) | 5,891 | 708,903 | 2.5 | 7,658 | 480,420 | 1.2 | 1,945 | 76,311 | 1.1 |
| 5. of them in a generic or survey type (9 types) | 842 | 240,017 | 6.4 | 1,823 | 112,504 | 0.3 | 549 | 14,768 | 0.2 |
| 6. usable fix label (step 4 minus step 5) | 5,049 | 468,886 | 2.0 | 5,835 | 367,916 | 1.6 | 1,396 | 61,542 | 1.6 |
| side: any close note of 3+ characters gets a type (KG_V2 rule, no dictionary-word test) | 6,091 | 727,328 | 2.6 | 7,903 | 491,586 | 1.3 | 2,040 | 80,118 | 1.2 |
| side: assigned a type with cosine to its centre 0.5 or more | 4,837 | 611,686 | 2.4 | 6,777 | 400,336 | 1.0 | 1,696 | 62,862 | 0.9 |

### Support team

| step | history tickets | history hours | history median h | development tickets | development hours | development median h | test tickets | test hours | test median h |
|---|---|---|---|---|---|---|---|---|---|
| T1. tickets of the 11 issues (support team) | 6,320 | 787,484 | 2.9 | 8,181 | 547,284 | 1.5 | 2,180 | 94,470 | 1.3 |
| T2. assignment group filled | 6,320 | 787,484 | 2.9 | 8,181 | 547,284 | 1.5 | 2,180 | 94,470 | 1.3 |
| T3. usable team (team with 30+ tickets of the 11 issues in W05-W37) | 5,951 | 694,783 | 2.6 | 7,717 | 459,161 | 1.3 | 2,016 | 81,021 | 1.2 |
| side: team with 5+ tickets in W05-W37 | 6,226 | 749,048 | 2.8 | 8,062 | 505,740 | 1.4 | 2,145 | 89,182 | 1.2 |

## Table 2a. Per fix type: tickets, hours, median hours per block (the 50 types; the 9 generic or survey types are marked)

| type | words | generic / survey | history tickets | history hours | history median h | development tickets | development hours | development median h | test tickets | test hours | test median h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FT01 | resolved | yes: closing phrase 'resolved' | 18 | 3,472 | 0.0 | 969 | 3,699 | 0.1 | 338 | 306 | 0.1 |
| FT02 | para local |  | 33 | 1,234 | 26.3 | 43 | 1,274 | 21.8 | 10 | 261 | 13.0 |
| FT03 | slack browser license search access |  | 191 | 15,852 | 1.1 | 209 | 17,190 | 3.9 | 59 | 3,394 | 2.1 |
| FT04 | chrome browser task ended cache |  | 278 | 55,227 | 12.9 | 312 | 35,462 | 18.2 | 93 | 7,526 | 6.2 |
| FT05 | module training additional service cleanup |  | 250 | 27,585 | 21.0 | 257 | 30,303 | 38.8 | 71 | 7,366 | 67.1 |
| FT06 | problem related resolved |  | 330 | 85,411 | 14.2 | 307 | 61,241 | 23.2 | 62 | 5,754 | 54.0 |
| FT07 | serial battery positive opinion negative | yes: survey template (positive / negative opinion; also serial and battery words) | 206 | 26,394 | 1.5 | 346 | 24,475 | 2.9 | 126 | 7,302 | 2.9 |
| FT08 | keyboard battery boot booted class |  | 227 | 9,083 | 0.6 | 255 | 14,327 | 0.6 | 62 | 2,228 | 1.0 |
| FT09 | class registry control value remains |  | 119 | 4,881 | 0.5 | 195 | 5,182 | 0.9 | 14 | 639 | 1.2 |
| FT10 | increase storage disk virtual free |  | 208 | 21,626 | 8.7 | 143 | 8,658 | 4.4 | 15 | 1,530 | 70.6 |
| FT11 | mouse group stable sent additional |  | 234 | 20,877 | 0.4 | 178 | 11,501 | 4.0 | 45 | 3,026 | 18.6 |
| FT12 | duplicate recovery said chat confirmation |  | 210 | 59,046 | 52.3 | 262 | 28,839 | 25.3 | 54 | 5,261 | 44.8 |
| FT13 | booting charger button press charging |  | 168 | 1,341 | 0.5 | 273 | 1,684 | 0.7 | 83 | 918 | 1.0 |
| FT14 | outlined password connect step login |  | 196 | 4,436 | 0.6 | 314 | 4,453 | 0.5 | 66 | 1,180 | 0.4 |
| FT15 | live caption language pack ready |  | 16 | 50 | 0.4 | 121 | 58 | 0.4 | 1 | 1 | 0.5 |
| FT16 | unnecessary cleanup disk performance clean |  | 162 | 7,143 | 0.6 | 178 | 4,827 | 0.5 | 75 | 669 | 0.7 |
| FT17 | caller closed | yes: closing phrase 'caller closed' | 164 | 45,725 | 65.8 | 202 | 31,285 | 46.9 | 34 | 3,584 | 24.0 |
| FT18 | double gone setting web open |  | 112 | 1,382 | 0.9 | 156 | 4,642 | 1.2 | 22 | 262 | 0.4 |
| FT19 | camera zoom connexus driver meeting |  | 207 | 11,826 | 2.5 | 129 | 5,798 | 2.4 | 25 | 989 | 1.1 |
| FT20 | launch client performance type version |  | 137 | 3,402 | 0.5 | 64 | 2,493 | 1.3 | 11 | 30 | 0.4 |
| FT21 | gladly haven charger proceed follow |  | 152 | 25,096 | 7.0 | 181 | 14,327 | 8.0 | 51 | 4,040 | 27.4 |
| FT22 | excel license storage account correct |  | 92 | 6,645 | 0.7 | 86 | 6,484 | 2.6 | 31 | 749 | 2.2 |
| FT23 | headset microphone audio sound voice |  | 118 | 4,819 | 0.5 | 175 | 3,577 | 0.4 | 55 | 557 | 0.6 |
| FT24 | preferred caller lock category password |  | 90 | 3,372 | 0.2 | 130 | 1,840 | 0.1 | 37 | 187 | 0.1 |
| FT25 | live caption learn language voice |  | 3 | 2 | 0.5 | 194 | 90 | 0.4 | 32 | 25 | 0.9 |
| FT26 | mouse display monitor cable plugged |  | 143 | 2,516 | 1.2 | 170 | 2,287 | 1.2 | 45 | 467 | 0.9 |
| FT27 | recovery key booted given login |  | 52 | 1,041 | 0.4 | 114 | 1,566 | 0.6 | 10 | 103 | 0.4 |
| FT28 | outlook meeting add license office |  | 78 | 4,492 | 1.1 | 90 | 6,773 | 1.1 | 26 | 847 | 1.0 |
| FT29 | printer connexus print non correct |  | 211 | 31,928 | 64.8 | 86 | 10,426 | 13.6 | 17 | 658 | 8.5 |
| FT30 | proxy profile policy login force |  | 216 | 2,201 | 0.3 | 151 | 2,659 | 0.3 | 52 | 469 | 0.6 |
| FT31 | charger faulty charging collected cable |  | 114 | 649 | 0.4 | 180 | 1,479 | 0.5 | 55 | 358 | 0.6 |
| FT32 | outlined worked resolved perform device |  | 13 | 2,033 | 6.2 | 66 | 3,580 | 2.4 | 0 | 0 |  |
| FT33 | para hoy favor monitor drive |  | 171 | 7,292 | 18.0 | 239 | 8,408 | 8.1 | 78 | 2,979 | 7.1 |
| FT34 | disconnected task response voice closed |  | 35 | 8,533 | 151.2 | 37 | 9,493 | 166.9 | 7 | 1,032 | 25.8 |
| FT35 | module language course reflect progress |  | 76 | 7,238 | 23.5 | 108 | 26,462 | 38.8 | 20 | 937 | 49.0 |
| FT36 | optimization checker cleanup disk clean |  | 23 | 125 | 1.5 | 49 | 53 | 1.0 | 10 | 8 | 0.8 |
| FT37 | connexus freezing slow stated login |  | 79 | 20,867 | 202.8 | 79 | 18,026 | 155.9 | 18 | 3,439 | 172.1 |
| FT38 | missing temporary fix team working |  | 80 | 3,426 | 0.8 | 50 | 5,823 | 6.9 | 5 | 1,060 | 24.8 |
| FT39 | favor hoy para |  | 65 | 411 | 2.4 | 37 | 234 | 1.4 | 6 | 65 | 4.5 |
| FT40 | configuration change restart memory software |  | 87 | 2,727 | 5.1 | 84 | 4,903 | 24.7 | 38 | 2,140 | 24.3 |
| FT41 | chrome browser prompt additionally proxy |  | 60 | 1,561 | 1.4 | 57 | 68 | 0.7 | 32 | 265 | 0.7 |
| FT42 | parent closed resolved | yes: closing phrase 'parent closed resolved' (closed with a parent ticket) | 240 | 151,182 | 6.6 | 74 | 35,963 | 362.2 | 3 | 148 | 3.2 |
| FT43 | remains path stable registry temporary |  | 1 | 3 | 3.5 | 29 | 109 | 0.5 | 0 | 0 |  |
| FT44 | provided resolved | yes: closing phrase 'provided resolved' | 112 | 4,358 | 2.6 | 89 | 2,207 | 2.8 | 26 | 837 | 6.4 |
| FT45 | number serial replacement computer |  | 10 | 1,406 | 33.7 | 14 | 842 | 48.9 | 3 | 126 | 52.3 |
| FT46 | making export class registry backup |  | 2 | 101 | 50.6 | 33 | 475 | 0.7 | 0 | 0 |  |
| FT47 | customer non | yes: closing phrase 'customer non' (customer did not reply) | 28 | 3,158 | 66.4 | 49 | 8,480 | 114.1 | 9 | 1,143 | 124.8 |
| FT48 | resolved | yes: closing phrase 'resolved' (second, small type) | 41 | 3,454 | 40.0 | 42 | 5,481 | 98.9 | 13 | 1,448 | 70.2 |
| FT49 | positive negative opinion technician important | yes: survey template (opinion of the technician) | 29 | 1,938 | 1.0 | 33 | 826 | 0.5 | 0 | 0 |  |
| FT50 | survey greatly delete appreciate feedback | yes: survey template (feedback, delete, appreciate) | 4 | 336 | 95.8 | 19 | 86 | 0.4 | 0 | 0 |  |

## Table 2b. Per fix type: share and the issues it falls under most (tests W38-W42: counts only, so no shares)

| type | words | generic | history share of assigned | history share of usable | development share of assigned | development share of usable | top 3 issues, W05-W37 pooled | tickets W05-W37 |
|---|---|---|---|---|---|---|---|---|
| FT01 | resolved | yes | 0.3% |  | 12.7% |  | Slow 37%; Driver 20%; Component 15% | 987 |
| FT02 | para local |  | 0.6% | 0.7% | 0.6% | 0.7% | Disk 95%; Slow 4%; Network 1% | 76 |
| FT03 | slack browser license search access |  | 3.2% | 3.8% | 2.7% | 3.6% | Slow 52%; Crash 13%; Network 12% | 400 |
| FT04 | chrome browser task ended cache |  | 4.7% | 5.5% | 4.1% | 5.3% | Slow 42%; Windows OS 13%; Crash 12% | 590 |
| FT05 | module training additional service cleanup |  | 4.2% | 5.0% | 3.4% | 4.4% | Slow 30%; Network 19%; Windows OS 16% | 507 |
| FT06 | problem related resolved |  | 5.6% | 6.5% | 4.0% | 5.3% | Driver 63%; Slow 16%; Crash 5% | 637 |
| FT07 | serial battery positive opinion negative | yes | 3.5% |  | 4.5% |  | Component 52%; Slow 26%; Battery 5% | 552 |
| FT08 | keyboard battery boot booted class |  | 3.9% | 4.5% | 3.3% | 4.4% | Slow 40%; Component 18%; Boot 14% | 482 |
| FT09 | class registry control value remains |  | 2.0% | 2.4% | 2.5% | 3.3% | Wi-Fi 30%; Driver 29%; Network 17% | 314 |
| FT10 | increase storage disk virtual free |  | 3.5% | 4.1% | 1.9% | 2.5% | Slow 60%; Disk 28%; Windows OS 10% | 351 |
| FT11 | mouse group stable sent additional |  | 4.0% | 4.6% | 2.3% | 3.1% | Slow 46%; Network 13%; Component 12% | 412 |
| FT12 | duplicate recovery said chat confirmation |  | 3.6% | 4.2% | 3.4% | 4.5% | Slow 39%; Component 13%; Driver 9% | 472 |
| FT13 | booting charger button press charging |  | 2.9% | 3.3% | 3.6% | 4.7% | Slow 30%; Component 29%; Boot 17% | 441 |
| FT14 | outlined password connect step login |  | 3.3% | 3.9% | 4.1% | 5.4% | Windows OS 33%; Slow 19%; Network 16% | 510 |
| FT15 | live caption language pack ready |  | 0.3% | 0.3% | 1.6% | 2.1% | Driver 60%; Slow 39%; Component 1% | 137 |
| FT16 | unnecessary cleanup disk performance clean |  | 2.7% | 3.2% | 2.3% | 3.1% | Slow 86%; Crash 4%; Wi-Fi 2% | 340 |
| FT17 | caller closed | yes | 2.8% |  | 2.6% |  | Crash 22%; Slow 20%; Driver 12% | 366 |
| FT18 | double gone setting web open |  | 1.9% | 2.2% | 2.0% | 2.7% | Slow 73%; Crash 12%; Freezing 6% | 268 |
| FT19 | camera zoom connexus driver meeting |  | 3.5% | 4.1% | 1.7% | 2.2% | Slow 32%; Driver 25%; Component 22% | 336 |
| FT20 | launch client performance type version |  | 2.3% | 2.7% | 0.8% | 1.1% | Boot 39%; Slow 35%; Crash 13% | 201 |
| FT21 | gladly haven charger proceed follow |  | 2.6% | 3.0% | 2.4% | 3.1% | Slow 39%; Network 18%; Component 11% | 333 |
| FT22 | excel license storage account correct |  | 1.6% | 1.8% | 1.1% | 1.5% | Slow 70%; Crash 17%; Freezing 6% | 178 |
| FT23 | headset microphone audio sound voice |  | 2.0% | 2.3% | 2.3% | 3.0% | Slow 55%; Driver 22%; Component 20% | 293 |
| FT24 | preferred caller lock category password |  | 1.5% | 1.8% | 1.7% | 2.2% | Slow 85%; Network 5%; Wi-Fi 3% | 220 |
| FT25 | live caption learn language voice |  | 0.1% | 0.1% | 2.5% | 3.3% | Driver 81%; Slow 19% | 197 |
| FT26 | mouse display monitor cable plugged |  | 2.4% | 2.8% | 2.2% | 2.9% | Slow 43%; Component 36%; Network 12% | 313 |
| FT27 | recovery key booted given login |  | 0.9% | 1.0% | 1.5% | 2.0% | Slow 37%; Component 23%; Windows OS 13% | 166 |
| FT28 | outlook meeting add license office |  | 1.3% | 1.5% | 1.2% | 1.5% | Slow 58%; Network 15%; Freezing 13% | 168 |
| FT29 | printer connexus print non correct |  | 3.6% | 4.2% | 1.1% | 1.5% | Slow 72%; Driver 18%; Component 3% | 297 |
| FT30 | proxy profile policy login force |  | 3.7% | 4.3% | 2.0% | 2.6% | Network 44%; Freezing 18%; Wi-Fi 14% | 367 |
| FT31 | charger faulty charging collected cable |  | 1.9% | 2.3% | 2.4% | 3.1% | Battery 75%; Component 13%; Slow 6% | 294 |
| FT32 | outlined worked resolved perform device |  | 0.2% | 0.3% | 0.9% | 1.1% | Driver 49%; Network 20%; Windows OS 13% | 79 |
| FT33 | para hoy favor monitor drive |  | 2.9% | 3.4% | 3.1% | 4.1% | Component 39%; Network 26%; Slow 16% | 410 |
| FT34 | disconnected task response voice closed |  | 0.6% | 0.7% | 0.5% | 0.6% | Slow 38%; Network 15%; Crash 15% | 72 |
| FT35 | module language course reflect progress |  | 1.3% | 1.5% | 1.4% | 1.9% | Freezing 98%; Slow 1%; Windows OS 1% | 184 |
| FT36 | optimization checker cleanup disk clean |  | 0.4% | 0.5% | 0.6% | 0.8% | Slow 97%; Driver 1%; Boot 1% | 72 |
| FT37 | connexus freezing slow stated login |  | 1.3% | 1.6% | 1.0% | 1.4% | Slow 56%; Driver 11%; Freezing 8% | 158 |
| FT38 | missing temporary fix team working |  | 1.4% | 1.6% | 0.7% | 0.9% | Slow 75%; Network 12%; Driver 6% | 130 |
| FT39 | favor hoy para |  | 1.1% | 1.3% | 0.5% | 0.6% | Disk 96%; Slow 3%; Network 1% | 102 |
| FT40 | configuration change restart memory software |  | 1.5% | 1.7% | 1.1% | 1.4% | Slow 50%; Network 26%; Windows OS 12% | 171 |
| FT41 | chrome browser prompt additionally proxy |  | 1.0% | 1.2% | 0.7% | 1.0% | Slow 82%; Crash 14%; Component 2% | 117 |
| FT42 | parent closed resolved | yes | 4.1% |  | 1.0% |  | Slow 45%; Driver 19%; Wi-Fi 11% | 314 |
| FT43 | remains path stable registry temporary |  | 0.0% | 0.0% | 0.4% | 0.5% | Driver 90%; Windows OS 7%; Wi-Fi 3% | 30 |
| FT44 | provided resolved | yes | 1.9% |  | 1.2% |  | Network 61%; Slow 28%; Disk 4% | 201 |
| FT45 | number serial replacement computer |  | 0.2% | 0.2% | 0.2% | 0.2% | Component 46%; Slow 33%; Battery 8% | 24 |
| FT46 | making export class registry backup |  | 0.0% | 0.0% | 0.4% | 0.6% | Driver 63%; Wi-Fi 23%; Windows OS 6% | 35 |
| FT47 | customer non | yes | 0.5% |  | 0.6% |  | Slow 71%; Windows OS 12%; Network 8% | 77 |
| FT48 | resolved | yes | 0.7% |  | 0.5% |  | Slow 29%; Boot 18%; Network 14% | 83 |
| FT49 | positive negative opinion technician important | yes | 0.5% |  | 0.4% |  | Component 21%; Network 18%; Disk 13% | 62 |
| FT50 | survey greatly delete appreciate feedback | yes | 0.1% |  | 0.2% |  | Driver 70%; Slow 13%; Component 9% | 23 |

## Table 3a. Per issue: how spread are the fix types (usable labels only; top 1 / 3 / 5 = share of the issue's usable labels held by the 1 / 3 / 5 most common types)

| issue | history: tickets with label | history: distinct | history: top 1 | history: top 3 | history: top 5 | development: tickets with label | development: distinct | development: top 1 | development: top 3 | development: top 5 | test: tickets with label |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow | 2,041 of 2,448 | 39 | 7.7% | 20.4% | 31.9% | 2,195 of 2,854 | 36 | 7.3% | 18.4% | 28.8% | 605 of 893 |
| Driver | 522 of 612 | 29 | 43.5% | 63.6% | 74.1% | 850 of 1,136 | 34 | 20.2% | 48.2% | 63.2% | 88 of 143 |
| Component | 441 of 560 | 28 | 12.9% | 34.5% | 51.0% | 589 of 961 | 29 | 17.3% | 43.6% | 58.6% | 161 of 292 |
| Windows OS | 204 of 277 | 25 | 28.9% | 53.9% | 69.1% | 376 of 458 | 27 | 28.5% | 57.7% | 71.0% | 90 of 119 |
| Wi-Fi | 180 of 252 | 19 | 27.8% | 52.2% | 66.7% | 232 of 333 | 24 | 18.5% | 43.5% | 61.2% | 41 of 61 |
| Freezing | 255 of 290 | 27 | 28.6% | 50.2% | 59.6% | 242 of 334 | 22 | 44.6% | 62.4% | 73.6% | 73 of 101 |
| Disk | 205 of 294 | 19 | 30.2% | 71.7% | 85.9% | 197 of 399 | 27 | 22.8% | 62.4% | 76.6% | 51 of 128 |
| Crash | 306 of 424 | 26 | 13.1% | 32.4% | 45.8% | 270 of 404 | 28 | 11.1% | 31.5% | 47.4% | 48 of 81 |
| Boot | 236 of 268 | 25 | 32.2% | 55.1% | 72.5% | 172 of 255 | 20 | 25.0% | 61.6% | 75.6% | 35 of 45 |
| Battery | 138 of 178 | 20 | 63.0% | 76.1% | 82.6% | 202 of 246 | 19 | 66.3% | 79.7% | 88.1% | 49 of 70 |
| Network | 521 of 717 | 31 | 20.9% | 37.4% | 51.2% | 510 of 801 | 33 | 14.5% | 35.5% | 50.0% | 155 of 247 |
| ALL 11 ISSUES | 5,049 of 6,320 | 41 | 6.5% | 17.0% | 26.1% | 5,835 of 8,181 | 41 | 5.4% | 16.0% | 25.2% | 1,396 of 2,180 |

## Table 3b. Per issue, development W22-W37: the 5 most common fix types (share of the issue's usable labels, tickets, hours, median hours)

| issue | #1 | #2 | #3 | #4 | #5 |
|---|---|---|---|---|---|
| Slow | FT16 unnecessary cleanup disk performance clean - 7.3% (160 t, 4,064 h, median 0.5 h) | FT04 chrome browser task ended cache - 5.6% (123 t, 12,860 h, median 4.3 h) | FT18 double gone setting web open - 5.5% (120 t, 1,969 h, median 1.0 h) | FT03 slack browser license search access - 5.3% (116 t, 7,148 h, median 1.6 h) | FT24 preferred caller lock category password - 5.2% (114 t, 100 h, median 0.1 h) |
| Driver | FT06 problem related resolved - 20.2% (172 t, 10,461 h, median 12.9 h) | FT25 live caption learn language voice - 18.8% (160 t, 76 h, median 0.3 h) | FT09 class registry control value remains - 9.2% (78 t, 1,093 h, median 0.8 h) | FT15 live caption language pack ready - 8.6% (73 t, 38 h, median 0.4 h) | FT14 outlined password connect step login - 6.4% (54 t, 407 h, median 0.5 h) |
| Component | FT33 para hoy favor monitor drive - 17.3% (102 t, 3,824 h, median 7.0 h) | FT13 booting charger button press charging - 15.6% (92 t, 284 h, median 1.3 h) | FT26 mouse display monitor cable plugged - 10.7% (63 t, 877 h, median 1.1 h) | FT08 keyboard battery boot booted class - 8.8% (52 t, 2,685 h, median 1.1 h) | FT23 headset microphone audio sound voice - 6.1% (36 t, 325 h, median 0.9 h) |
| Windows OS | FT14 outlined password connect step login - 28.5% (107 t, 716 h, median 0.3 h) | FT05 module training additional service cleanup - 14.9% (56 t, 4,622 h, median 33.5 h) | FT04 chrome browser task ended cache - 14.4% (54 t, 2,319 h, median 20.1 h) | FT13 booting charger button press charging - 9.3% (35 t, 51 h, median 0.3 h) | FT30 proxy profile policy login force - 4.0% (15 t, 9 h, median 0.3 h) |
| Wi-Fi | FT09 class registry control value remains - 18.5% (43 t, 1,557 h, median 0.7 h) | FT14 outlined password connect step login - 14.2% (33 t, 1,138 h, median 4.1 h) | FT30 proxy profile policy login force - 10.8% (25 t, 354 h, median 1.2 h) | FT12 duplicate recovery said chat confirmation - 9.1% (21 t, 1,560 h, median 23.8 h) | FT04 chrome browser task ended cache - 8.6% (20 t, 1,462 h, median 63.1 h) |
| Freezing | FT35 module language course reflect progress - 44.6% (108 t, 26,462 h, median 38.8 h) | FT30 proxy profile policy login force - 10.7% (26 t, 818 h, median 0.2 h) | FT06 problem related resolved - 7.0% (17 t, 5,683 h, median 217.2 h) | FT28 outlook meeting add license office - 6.2% (15 t, 403 h, median 0.2 h) | FT03 slack browser license search access - 5.0% (12 t, 816 h, median 0.6 h) |
| Disk | FT10 increase storage disk virtual free - 22.8% (45 t, 725 h, median 2.9 h) | FT02 para local - 21.3% (42 t, 1,227 h, median 21.1 h) | FT39 favor hoy para - 18.3% (36 t, 55 h, median 1.4 h) | FT33 para hoy favor monitor drive - 10.2% (20 t, 470 h, median 9.9 h) | FT06 problem related resolved - 4.1% (8 t, 8,296 h, median 1,120.2 h) |
| Crash | FT04 chrome browser task ended cache - 11.1% (30 t, 6,688 h, median 49.0 h) | FT06 problem related resolved - 10.4% (28 t, 13,498 h, median 523.6 h) | FT03 slack browser license search access - 10.0% (27 t, 3,458 h, median 41.1 h) | FT12 duplicate recovery said chat confirmation - 9.3% (25 t, 2,215 h, median 27.6 h) | FT18 double gone setting web open - 6.7% (18 t, 1,616 h, median 14.9 h) |
| Boot | FT08 keyboard battery boot booted class - 25.0% (43 t, 1,948 h, median 0.2 h) | FT13 booting charger button press charging - 25.0% (43 t, 216 h, median 0.4 h) | FT05 module training additional service cleanup - 11.6% (20 t, 1,712 h, median 26.1 h) | FT27 recovery key booted given login - 8.7% (15 t, 190 h, median 0.9 h) | FT04 chrome browser task ended cache - 5.2% (9 t, 4,738 h, median 6.3 h) |
| Battery | FT31 charger faulty charging collected cable - 66.3% (134 t, 699 h, median 0.5 h) | FT12 duplicate recovery said chat confirmation - 7.9% (16 t, 2,015 h, median 0.6 h) | FT21 gladly haven charger proceed follow - 5.4% (11 t, 53 h, median 3.2 h) | FT14 outlined password connect step login - 5.0% (10 t, 128 h, median 0.5 h) | FT04 chrome browser task ended cache - 3.5% (7 t, 89 h, median 0.4 h) |
| Network | FT33 para hoy favor monitor drive - 14.5% (74 t, 1,847 h, median 10.0 h) | FT05 module training additional service cleanup - 10.6% (54 t, 7,552 h, median 26.6 h) | FT30 proxy profile policy login force - 10.4% (53 t, 138 h, median 0.3 h) | FT14 outlined password connect step login - 7.6% (39 t, 792 h, median 0.5 h) | FT09 class registry control value remains - 6.9% (35 t, 854 h, median 0.4 h) |
| ALL 11 ISSUES | FT14 outlined password connect step login - 5.4% (314 t, 4,453 h, median 0.5 h) | FT04 chrome browser task ended cache - 5.3% (312 t, 35,462 h, median 18.2 h) | FT06 problem related resolved - 5.3% (307 t, 61,241 h, median 23.2 h) | FT13 booting charger button press charging - 4.7% (273 t, 1,684 h, median 0.7 h) | FT12 duplicate recovery said chat confirmation - 4.5% (262 t, 28,839 h, median 25.3 h) |

## Table 3c. Per issue, history W05-W21: the 5 most common fix types

| issue | #1 | #2 | #3 | #4 | #5 |
|---|---|---|---|---|---|
| Slow | FT29 printer connexus print non correct - 7.7% (157 t, 26,347 h, median 78.9 h) | FT16 unnecessary cleanup disk performance clean - 6.5% (133 t, 6,259 h, median 0.5 h) | FT10 increase storage disk virtual free - 6.2% (127 t, 11,738 h, median 2.1 h) | FT04 chrome browser task ended cache - 6.1% (124 t, 12,201 h, median 1.6 h) | FT11 mouse group stable sent additional - 5.4% (110 t, 8,828 h, median 0.4 h) |
| Driver | FT06 problem related resolved - 43.5% (227 t, 6,498 h, median 11.8 h) | FT19 camera zoom connexus driver meeting - 11.9% (62 t, 1,445 h, median 1.5 h) | FT29 printer connexus print non correct - 8.2% (43 t, 3,615 h, median 6.7 h) | FT23 headset microphone audio sound voice - 6.3% (33 t, 1,145 h, median 0.7 h) | FT05 module training additional service cleanup - 4.2% (22 t, 351 h, median 0.5 h) |
| Component | FT33 para hoy favor monitor drive - 12.9% (57 t, 2,004 h, median 5.3 h) | FT26 mouse display monitor cable plugged - 11.1% (49 t, 564 h, median 1.8 h) | FT19 camera zoom connexus driver meeting - 10.4% (46 t, 2,445 h, median 3.0 h) | FT12 duplicate recovery said chat confirmation - 8.4% (37 t, 6,023 h, median 1.9 h) | FT13 booting charger button press charging - 8.2% (36 t, 45 h, median 1.0 h) |
| Windows OS | FT14 outlined password connect step login - 28.9% (59 t, 1,237 h, median 1.6 h) | FT05 module training additional service cleanup - 13.2% (27 t, 3,296 h, median 72.4 h) | FT10 increase storage disk virtual free - 11.8% (24 t, 1,367 h, median 21.8 h) | FT04 chrome browser task ended cache - 10.8% (22 t, 1,406 h, median 27.3 h) | FT03 slack browser license search access - 4.4% (9 t, 414 h, median 20.2 h) |
| Wi-Fi | FT09 class registry control value remains - 27.8% (50 t, 3,618 h, median 0.5 h) | FT30 proxy profile policy login force - 15.0% (27 t, 1,535 h, median 1.9 h) | FT14 outlined password connect step login - 9.4% (17 t, 275 h, median 0.4 h) | FT21 gladly haven charger proceed follow - 7.8% (14 t, 4,318 h, median 1.2 h) | FT04 chrome browser task ended cache - 6.7% (12 t, 2,839 h, median 143.8 h) |
| Freezing | FT35 module language course reflect progress - 28.6% (73 t, 6,997 h, median 23.2 h) | FT30 proxy profile policy login force - 15.3% (39 t, 75 h, median 0.3 h) | FT13 booting charger button press charging - 6.3% (16 t, 33 h, median 0.3 h) | FT19 camera zoom connexus driver meeting - 4.7% (12 t, 1,223 h, median 1.6 h) | FT03 slack browser license search access - 4.7% (12 t, 270 h, median 0.2 h) |
| Disk | FT39 favor hoy para - 30.2% (62 t, 173 h, median 2.4 h) | FT10 increase storage disk virtual free - 26.8% (55 t, 7,991 h, median 17.8 h) | FT02 para local - 14.6% (30 t, 1,089 h, median 27.0 h) | FT33 para hoy favor monitor drive - 11.2% (23 t, 1,494 h, median 5.3 h) | FT11 mouse group stable sent additional - 2.9% (6 t, 1,360 h, median 6.4 h) |
| Crash | FT04 chrome browser task ended cache - 13.1% (40 t, 7,690 h, median 48.8 h) | FT08 keyboard battery boot booted class - 11.4% (35 t, 507 h, median 0.5 h) | FT03 slack browser license search access - 7.8% (24 t, 4,855 h, median 148.3 h) | FT22 excel license storage account correct - 7.2% (22 t, 1,948 h, median 0.6 h) | FT21 gladly haven charger proceed follow - 6.2% (19 t, 1,703 h, median 7.6 h) |
| Boot | FT20 launch client performance type version - 32.2% (76 t, 1,438 h, median 0.3 h) | FT13 booting charger button press charging - 13.1% (31 t, 20 h, median 0.4 h) | FT08 keyboard battery boot booted class - 9.7% (23 t, 679 h, median 0.3 h) | FT05 module training additional service cleanup - 8.9% (21 t, 1,407 h, median 10.1 h) | FT33 para hoy favor monitor drive - 8.5% (20 t, 418 h, median 24.5 h) |
| Battery | FT31 charger faulty charging collected cable - 63.0% (87 t, 157 h, median 0.4 h) | FT12 duplicate recovery said chat confirmation - 8.0% (11 t, 116 h, median 0.8 h) | FT14 outlined password connect step login - 5.1% (7 t, 248 h, median 0.6 h) | FT13 booting charger button press charging - 3.6% (5 t, 2 h, median 0.5 h) | FT05 module training additional service cleanup - 2.9% (4 t, 477 h, median 0.1 h) |
| Network | FT30 proxy profile policy login force - 20.9% (109 t, 68 h, median 0.2 h) | FT05 module training additional service cleanup - 8.4% (44 t, 2,430 h, median 3.5 h) | FT14 outlined password connect step login - 8.1% (42 t, 559 h, median 0.4 h) | FT11 mouse group stable sent additional - 7.3% (38 t, 3,320 h, median 0.1 h) | FT33 para hoy favor monitor drive - 6.5% (34 t, 1,046 h, median 21.3 h) |
| ALL 11 ISSUES | FT06 problem related resolved - 6.5% (330 t, 85,411 h, median 14.2 h) | FT04 chrome browser task ended cache - 5.5% (278 t, 55,227 h, median 12.9 h) | FT05 module training additional service cleanup - 5.0% (250 t, 27,585 h, median 21.0 h) | FT11 mouse group stable sent additional - 4.6% (234 t, 20,877 h, median 0.4 h) | FT08 keyboard battery boot booted class - 4.5% (227 t, 9,083 h, median 0.6 h) |

## Table 3d. Per issue: how spread are the support teams (every ticket has a team)

| issue | history: tickets with label | history: distinct | history: top 1 | history: top 3 | history: top 5 | development: tickets with label | development: distinct | development: top 1 | development: top 3 | development: top 5 | test: tickets with label |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow | 2,448 of 2,448 | 107 | 16.5% | 39.2% | 51.7% | 2,854 of 2,854 | 108 | 13.6% | 34.3% | 52.3% | 893 of 893 |
| Driver | 612 of 612 | 41 | 44.6% | 64.5% | 75.5% | 1,136 of 1,136 | 45 | 30.9% | 66.3% | 77.6% | 143 of 143 |
| Component | 560 of 560 | 58 | 14.1% | 28.0% | 40.2% | 961 of 961 | 69 | 10.5% | 27.8% | 41.4% | 292 of 292 |
| Windows OS | 277 of 277 | 16 | 71.1% | 92.1% | 95.3% | 458 of 458 | 23 | 50.2% | 92.4% | 93.9% | 119 of 119 |
| Wi-Fi | 252 of 252 | 38 | 41.3% | 58.3% | 70.2% | 333 of 333 | 46 | 48.0% | 68.2% | 73.0% | 61 of 61 |
| Freezing | 290 of 290 | 45 | 28.6% | 49.7% | 57.6% | 334 of 334 | 43 | 34.7% | 52.4% | 63.2% | 101 of 101 |
| Disk | 294 of 294 | 26 | 55.8% | 79.3% | 86.1% | 399 of 399 | 40 | 57.1% | 77.2% | 83.5% | 128 of 128 |
| Crash | 424 of 424 | 53 | 27.4% | 50.5% | 63.9% | 404 of 404 | 58 | 27.7% | 61.1% | 71.3% | 81 of 81 |
| Boot | 268 of 268 | 44 | 45.1% | 58.6% | 67.5% | 255 of 255 | 44 | 21.2% | 42.0% | 53.3% | 45 of 45 |
| Battery | 178 of 178 | 25 | 20.2% | 50.6% | 68.5% | 246 of 246 | 25 | 19.9% | 57.7% | 78.5% | 70 of 70 |
| Network | 717 of 717 | 71 | 18.1% | 36.8% | 47.8% | 801 of 801 | 78 | 13.2% | 29.5% | 40.2% | 247 of 247 |
| ALL 11 ISSUES | 6,320 of 6,320 | 176 | 18.7% | 35.5% | 44.5% | 8,181 of 8,181 | 186 | 19.6% | 34.3% | 44.3% | 2,180 of 2,180 |

## Table 3e. Per issue, development W22-W37: the 5 most common teams

| issue | #1 | #2 | #3 | #4 | #5 |
|---|---|---|---|---|---|
| Slow | APEX Global Tech Support - L1 - 13.6% (387 t, 12,252 h, median 1.3 h) | APEX Enterprise Contact Center - IDC Cactus - 10.6% (302 t, 363 h, median 1.1 h) | NCR - Canada - SSC Support - 10.1% (289 t, 12,289 h, median 0.2 h) | APEX IDC Techbar - CES - 9.5% (271 t, 114 h, median 0.3 h) | APEX US Tech Spots - Virtual Techbar - 8.6% (245 t, 24,794 h, median 70.9 h) |
| Driver | APEX Global Tech Support - L1 - 30.9% (351 t, 10,367 h, median 1.3 h) | APEX IDC Techbar - CES - 21.5% (244 t, 119 h, median 0.4 h) | OPS - Health and Wellness - Pharmacy Store - 13.9% (158 t, 12,101 h, median 15.3 h) | APEX - Enterprise Tech Spot - Hula - 5.7% (65 t, 88 h, median 0.1 h) | APEX - Enterprise Tech Spot - Change - 5.6% (64 t, 142 h, median 0.2 h) |
| Component | APEX Global Tech Support - L1 - 10.5% (101 t, 2,379 h, median 1.1 h) | APEX Enterprise Tech Spot - IDC PTPP1 - 8.6% (83 t, 155 h, median 1.8 h) | APEX US Tech Spots - Virtual Techbar - 8.6% (83 t, 4,256 h, median 15.8 h) | APEX - Enterprise Tech Spot - Change - 7.7% (74 t, 462 h, median 0.2 h) | APEX Enterprise Tech Spot - IDC CapitaLand - 5.9% (57 t, 81 h, median 1.2 h) |
| Windows OS | APEX - Windows Engineering - OS - L3 - 50.2% (230 t, 21,445 h, median 41.0 h) | APEX Global Tech Support - L1 - 41.0% (188 t, 1,572 h, median 0.3 h) | APEX US Tech Spots - Virtual Techbar - 1.1% (5 t, 474 h, median 52.1 h) | WS Tech - Ops East Asia - 0.9% (4 t, 87 h, median 0.0 h) | APEX - Enterprise Tech Spot - Hula - 0.7% (3 t, 120 h, median 0.1 h) |
| Wi-Fi | APEX Global Tech Support - L1 - 48.0% (160 t, 7,212 h, median 3.0 h) | APEX US Tech Spots - Virtual Techbar - 16.2% (54 t, 7,069 h, median 108.0 h) | APEX - Enterprise Tech Spot - Upstream - 3.9% (13 t, 21 h, median 0.1 h) | APEX - Enterprise Tech Spot - Trust - 2.7% (9 t, 858 h, median 126.2 h) | APEX - Enterprise Tech Spot - Change - 2.1% (7 t, 844 h, median 0.3 h) |
| Freezing | OPS - PS - Learning - 34.7% (116 t, 29,828 h, median 38.8 h) | APEX Global Tech Support - L1 - 10.8% (36 t, 1,283 h, median 1.5 h) | OPS - Health and Wellness - Pharmacy Store - 6.9% (23 t, 5,898 h, median 229.5 h) | APEX Enterprise Tech Spot - IDC PTPP1 - 6.3% (21 t, 4 h, median 0.1 h) | APEX - Enterprise Tech Spot - Upstream - 4.5% (15 t, 237 h, median 0.0 h) |
| Disk | MX - TI - ADE - 57.1% (228 t, 7,086 h, median 4.7 h) | APEX Global Tech Support - L1 - 15.5% (62 t, 2,946 h, median 3.9 h) | APEX Enterprise Tech Spot - SV Excellence - 4.5% (18 t, 8 h, median 0.0 h) | APEX Windows Engineering VDI L3 - 3.5% (14 t, 8,379 h, median 1,082.4 h) | APEX US Tech Spots - Virtual Techbar - 2.8% (11 t, 811 h, median 24.6 h) |
| Crash | APEX Global Tech Support - L1 - 27.7% (112 t, 4,789 h, median 14.7 h) | APEX US Tech Spots - Virtual Techbar - 26.0% (105 t, 12,098 h, median 74.3 h) | APEX - Windows Engineering - OS - L3 - 7.4% (30 t, 6,306 h, median 176.1 h) | OPS - Health and Wellness - Pharmacy Store - 6.4% (26 t, 14,795 h, median 623.6 h) | APEX - Enterprise Tech Spot - Hula - 3.7% (15 t, 5 h, median 0.1 h) |
| Boot | APEX Global Tech Support - L1 - 21.2% (54 t, 1,425 h, median 1.8 h) | NCR - Canada - SSC Support - 14.5% (37 t, 1,171 h, median 0.1 h) | APEX US Tech Spots - Virtual Techbar - 6.3% (16 t, 2,054 h, median 125.7 h) | APEX Device Lifecycle Experience - 5.9% (15 t, 1,461 h, median 106.2 h) | NCR - Canada - Dispatched - 5.5% (14 t, 1,597 h, median 24.0 h) |
| Battery | APEX Enterprise Tech Spot - IDC CapitaLand - 19.9% (49 t, 28 h, median 0.4 h) | APEX US Tech Spots - Virtual Techbar - 19.1% (47 t, 4,466 h, median 7.9 h) | APEX Global Tech Support - L1 - 18.7% (46 t, 821 h, median 0.6 h) | APEX Enterprise Tech Spot - IDC PTPP1 - 13.4% (33 t, 18 h, median 0.4 h) | APEX Enterprise Tech Spot - IDC Building 11 - 7.3% (18 t, 8 h, median 0.4 h) |
| Network | APEX Global Tech Support - L1 - 13.2% (106 t, 4,306 h, median 1.3 h) | NCR - Non-POS L1 - 10.2% (82 t, 1,478 h, median 2.2 h) | NCR - Canada - SSC Support - 6.0% (48 t, 9,136 h, median 1.4 h) | NCR - Non-POS - APEX - 5.7% (46 t, 1,036 h, median 1.7 h) | APEX US Tech Spots - Virtual Techbar - 5.0% (40 t, 3,336 h, median 29.9 h) |
| ALL 11 ISSUES | APEX Global Tech Support - L1 - 19.6% (1,603 t, 49,351 h, median 1.3 h) | APEX US Tech Spots - Virtual Techbar - 8.0% (652 t, 65,902 h, median 57.3 h) | APEX IDC Techbar - CES - 6.7% (549 t, 245 h, median 0.4 h) | NCR - Canada - SSC Support - 5.5% (448 t, 28,585 h, median 0.2 h) | APEX Enterprise Contact Center - IDC Cactus - 4.5% (370 t, 510 h, median 1.1 h) |

## Table 3f. Per issue, history W05-W21: the 5 most common teams

| issue | #1 | #2 | #3 | #4 | #5 |
|---|---|---|---|---|---|
| Slow | OPS - Health and Wellness - Pharmacy Store - 16.5% (404 t, 63,505 h, median 19.0 h) | APEX Global Tech Support - L1 - 15.0% (366 t, 25,982 h, median 3.2 h) | APEX Enterprise Contact Center - IDC Cactus - 7.7% (189 t, 543 h, median 1.2 h) | NCR - Canada - SSC Support - 6.5% (158 t, 5,675 h, median 0.2 h) | APEX US Tech Spots - Virtual Techbar - 6.0% (148 t, 42,495 h, median 189.4 h) |
| Driver | OPS - Health and Wellness - Pharmacy Store - 44.6% (273 t, 7,250 h, median 11.8 h) | APEX Global Tech Support - L1 - 11.8% (72 t, 4,704 h, median 5.0 h) | APEX - Enterprise Tech Spot - Change - 8.2% (50 t, 208 h, median 0.4 h) | APEX Windows Engineering - Windows Hardware Standards - L3 - 7.2% (44 t, 67,435 h, median 1,103.7 h) | APEX - Enterprise Tech Spot - Hula - 3.8% (23 t, 3 h, median 0.1 h) |
| Component | APEX Global Tech Support - L1 - 14.1% (79 t, 7,667 h, median 4.5 h) | APEX Enterprise Tech Spot - IDC PTPP1 - 7.1% (40 t, 58 h, median 1.1 h) | APEX Enterprise Contact Center - IDC Cactus - 6.8% (38 t, 84 h, median 1.7 h) | APEX US Tech Spots - Virtual Techbar - 6.2% (35 t, 3,353 h, median 38.8 h) | APEX - Enterprise Tech Spot - Change - 5.9% (33 t, 79 h, median 0.5 h) |
| Windows OS | APEX - Windows Engineering - OS - L3 - 71.1% (197 t, 23,978 h, median 56.0 h) | APEX Global Tech Support - L1 - 18.8% (52 t, 671 h, median 0.6 h) | APEX - Enterprise Tech Spot - Upstream - 2.2% (6 t, 32 h, median 0.2 h) | APEX US Tech Spots - Virtual Techbar - 1.8% (5 t, 1,700 h, median 343.4 h) | Verint - 1.4% (4 t, 427 h, median 97.2 h) |
| Wi-Fi | APEX Global Tech Support - L1 - 41.3% (104 t, 5,570 h, median 2.7 h) | APEX US Tech Spots - Virtual Techbar - 8.7% (22 t, 4,834 h, median 125.2 h) | SD - FS - NOC - Enterprise - 8.3% (21 t, 27,575 h, median 1,105.1 h) | APEX Windows Engineering - Windows Hardware Standards - L3 - 7.5% (19 t, 14,326 h, median 816.6 h) | APEX - Enterprise Tech Spot - Upstream - 4.4% (11 t, 2 h, median 0.1 h) |
| Freezing | OPS - PS - Learning - 28.6% (83 t, 10,391 h, median 24.5 h) | APEX Global Tech Support - L1 - 16.9% (49 t, 2,921 h, median 0.6 h) | APEX Enterprise Tech Spot - IDC Building 10 - 4.1% (12 t, 4 h, median 0.3 h) | APEX Windows Engineering - Windows Hardware Standards - L3 - 4.1% (12 t, 8,792 h, median 804.3 h) | APEX Enterprise Tech Spot - IDC Pardhanani - 3.8% (11 t, 4 h, median 0.3 h) |
| Disk | MX - TI - ADE - 55.8% (164 t, 4,833 h, median 2.8 h) | APEX Global Tech Support - L1 - 18.7% (55 t, 8,716 h, median 19.0 h) | APEX Windows Engineering VDI L3 - 4.8% (14 t, 6,956 h, median 321.2 h) | CL - Soporte - HP - Region Metropolitana - 4.1% (12 t, 43 h, median 3.0 h) | APEX US Tech Spots - Virtual Techbar - 2.7% (8 t, 3,020 h, median 395.0 h) |
| Crash | APEX Global Tech Support - L1 - 27.4% (116 t, 7,476 h, median 6.2 h) | APEX US Tech Spots - Virtual Techbar - 13.2% (56 t, 11,156 h, median 141.2 h) | APEX - Windows Engineering - OS - L3 - 9.9% (42 t, 5,984 h, median 147.2 h) | APEX Windows Engineering - Windows Hardware Standards - L3 - 6.8% (29 t, 48,309 h, median 1,678.5 h) | APEX - Enterprise Tech Spot - Change - 6.6% (28 t, 145 h, median 0.2 h) |
| Boot | APEX Global Tech Support - L1 - 45.1% (121 t, 4,146 h, median 0.4 h) | CAM - ServiceDesk 1-5 - 7.1% (19 t, 408 h, median 24.3 h) | NCR - Canada - Dispatched - 6.3% (17 t, 976 h, median 25.2 h) | APEX Enterprise Tech Spot - SV Tech Corners - 4.5% (12 t, 58 h, median 0.5 h) | APEX - Enterprise Tech Spot - Change - 4.5% (12 t, 6 h, median 0.1 h) |
| Battery | APEX Global Tech Support - L1 - 20.2% (36 t, 4,362 h, median 0.7 h) | APEX Enterprise Tech Spot - IDC PTPP1 - 16.3% (29 t, 14 h, median 0.4 h) | APEX Enterprise Tech Spot - IDC CapitaLand - 14.0% (25 t, 11 h, median 0.3 h) | APEX US Tech Spots - Virtual Techbar - 9.0% (16 t, 2,516 h, median 52.9 h) | APEX - Enterprise Tech Spot - DGTC - 9.0% (16 t, 0 h, median 0.0 h) |
| Network | APEX Global Tech Support - L1 - 18.1% (130 t, 2,911 h, median 1.1 h) | NCR - Non-POS L1 - 10.7% (77 t, 1,941 h, median 1.3 h) | NCR - Networking - 7.9% (57 t, 215 h, median 1.0 h) | APEX Enterprise Tech Spot - San Bruno - 6.3% (45 t, 5 h, median 0.1 h) | APEX US Tech Spots - Virtual Techbar - 4.7% (34 t, 5,479 h, median 31.7 h) |
| ALL 11 ISSUES | APEX Global Tech Support - L1 - 18.7% (1,180 t, 75,125 h, median 1.8 h) | OPS - Health and Wellness - Pharmacy Store - 11.3% (712 t, 82,531 h, median 14.7 h) | APEX US Tech Spots - Virtual Techbar - 5.5% (350 t, 81,227 h, median 127.0 h) | APEX - Windows Engineering - OS - L3 - 5.3% (332 t, 59,707 h, median 115.8 h) | APEX Enterprise Contact Center - IDC Cactus - 3.8% (239 t, 645 h, median 1.3 h) |

## Table 4a. WINDOWS ROUND, validation W32-W36: fix type given the true issue, hit@1 / hit@3 in %, per issue

| group | tickets | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|
| TOTAL | 970 | 23.0 / 36.5 | 32.6 / 50.7 | 34.4 / 50.8 | 34.5 / 54.0 | 60.1 / 82.0 |
| Slow | 430 | 8.8 / 16.7 | 13.7 / 32.3 | 13.7 / 32.1 | 13.5 / 36.5 | 52.3 / 76.3 |
| Freezing | 78 | 37.2 / 42.3 | 34.6 / 53.8 | 35.9 / 52.6 | 38.5 / 55.1 | 62.8 / 79.5 |
| Crash | 45 | 11.1 / 11.1 | 11.1 / 15.6 | 11.1 / 17.8 | 8.9 / 33.3 | 35.6 / 64.4 |
| Boot | 85 | 27.1 / 44.7 | 48.2 / 61.2 | 43.5 / 64.7 | 44.7 / 62.4 | 68.2 / 83.5 |
| Disk | 121 | 68.6 / 77.7 | 71.9 / 82.6 | 74.4 / 86.8 | 74.4 / 86.8 | 81.8 / 96.7 |
| Driver | 135 | 10.4 / 54.1 | 48.1 / 80.7 | 62.2 / 72.6 | 60.7 / 75.6 | 70.4 / 95.6 |
| Wi-Fi | 52 | 23.1 / 34.6 | 25.0 / 42.3 | 23.1 / 50.0 | 26.9 / 50.0 | 38.5 / 71.2 |
| Battery | 24 | 79.2 / 87.5 | 79.2 / 87.5 | 79.2 / 91.7 | 79.2 / 95.8 | 87.5 / 91.7 |

## Table 4b. WINDOWS ROUND: fix type, tickets named in the top 3 by direct A4 whose right fix is in the method's top 3 (tickets, hours), per issue

| group | scorable tickets (hours) | named in top 3 (hours) | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|---|
| TOTAL | 768 (27,567 h) | 670 (22,057 h) | 272 (6,809 h) | 387 (9,885 h) | 387 (10,212 h) | 407 (13,577 h) | 586 (17,145 h) |
| Slow | 361 (9,765 h) | 359 (9,745 h) | 62 (1,313 h) | 131 (3,078 h) | 130 (3,138 h) | 143 (3,789 h) | 291 (6,742 h) |
| Freezing | 58 (3,349 h) | 42 (2,789 h) | 30 (1,313 h) | 34 (1,479 h) | 34 (1,728 h) | 35 (2,033 h) | 38 (1,850 h) |
| Crash | 29 (4,770 h) | 12 (2,213 h) | 1 (26 h) | 1 (26 h) | 1 (0 h) | 5 (1,349 h) | 9 (1,965 h) |
| Boot | 40 (1,444 h) | 19 (916 h) | 12 (173 h) | 13 (598 h) | 15 (787 h) | 15 (787 h) | 18 (916 h) |
| Disk | 114 (4,905 h) | 108 (4,427 h) | 92 (3,528 h) | 98 (3,607 h) | 102 (3,656 h) | 101 (4,015 h) | 106 (4,366 h) |
| Driver | 119 (1,535 h) | 110 (1,208 h) | 62 (412 h) | 95 (657 h) | 89 (438 h) | 92 (950 h) | 107 (837 h) |
| Wi-Fi | 32 (1,575 h) | 9 (541 h) | 3 (39 h) | 5 (436 h) | 6 (460 h) | 5 (436 h) | 7 (465 h) |
| Battery | 15 (224 h) | 11 (218 h) | 10 (4 h) | 10 (4 h) | 10 (4 h) | 11 (218 h) | 10 (4 h) |

## Table 4c. WINDOWS ROUND: fix type, hit@1 / hit@3 in %, the 15 fix types with most validation tickets (grouped by the true type)

| group | tickets | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|
| FT25 live caption learn language voice | 104 | 0.0 / 51.9 | 41.3 / 78.8 | 64.4 / 74.0 | 62.5 / 86.5 | 58.7 / 100.0 |
| FT02 para local | 83 | 100.0 / 100.0 | 98.8 / 100.0 | 100.0 / 100.0 | 100.0 / 100.0 | 100.0 / 100.0 |
| FT03 slack browser license search access | 48 | 0.0 / 0.0 | 2.1 / 20.8 | 2.1 / 16.7 | 0.0 / 8.3 | 47.9 / 75.0 |
| FT13 booting charger button press charging | 44 | 52.3 / 52.3 | 38.6 / 59.1 | 36.4 / 56.8 | 34.1 / 61.4 | 72.7 / 88.6 |
| FT08 keyboard battery boot booted class | 42 | 0.0 / 40.5 | 26.2 / 47.6 | 23.8 / 42.9 | 23.8 / 59.5 | 61.9 / 88.1 |
| FT04 chrome browser task ended cache | 40 | 12.5 / 85.0 | 10.0 / 25.0 | 10.0 / 12.5 | 0.0 / 20.0 | 25.0 / 65.0 |
| FT16 unnecessary cleanup disk performance clean | 40 | 95.0 / 95.0 | 22.5 / 47.5 | 22.5 / 55.0 | 20.0 / 50.0 | 62.5 / 80.0 |
| FT21 gladly haven charger proceed follow | 37 | 0.0 / 0.0 | 0.0 / 5.4 | 0.0 / 2.7 | 0.0 / 2.7 | 29.7 / 59.5 |
| FT23 headset microphone audio sound voice | 37 | 0.0 / 0.0 | 40.5 / 56.8 | 21.6 / 56.8 | 16.2 / 59.5 | 64.9 / 70.3 |
| FT12 duplicate recovery said chat confirmation | 35 | 0.0 / 0.0 | 2.9 / 17.1 | 5.7 / 22.9 | 5.7 / 25.7 | 11.4 / 77.1 |
| FT06 problem related resolved | 33 | 42.4 / 42.4 | 42.4 / 63.6 | 45.5 / 66.7 | 51.5 / 75.8 | 66.7 / 87.9 |
| FT11 mouse group stable sent additional | 31 | 0.0 / 0.0 | 3.2 / 16.1 | 3.2 / 32.3 | 6.5 / 25.8 | 6.5 / 16.1 |
| FT35 module language course reflect progress | 29 | 100.0 / 100.0 | 93.1 / 100.0 | 89.7 / 96.6 | 86.2 / 96.6 | 100.0 / 100.0 |
| FT05 module training additional service cleanup | 29 | 0.0 / 0.0 | 17.2 / 24.1 | 20.7 / 31.0 | 20.7 / 44.8 | 58.6 / 86.2 |
| FT14 outlined password connect step login | 27 | 0.0 / 37.0 | 14.8 / 29.6 | 11.1 / 33.3 | 11.1 / 25.9 | 33.3 / 59.3 |

## Table 4d. WINDOWS ROUND: fix type, right fix in the top 3 among the tickets named in the top 3 (tickets, hours), the 15 fix types

| group | scorable tickets (hours) | named in top 3 (hours) | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|---|
| FT25 live caption learn language voice | 100 (39 h) | 97 (38 h) | 54 (23 h) | 83 (32 h) | 81 (31 h) | 86 (33 h) | 97 (38 h) |
| FT02 para local | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) |
| FT03 slack browser license search access | 35 (1,729 h) | 25 (944 h) | 0 (0 h) | 6 (67 h) | 5 (59 h) | 3 (39 h) | 22 (445 h) |
| FT13 booting charger button press charging | 25 (10 h) | 20 (9 h) | 4 (1 h) | 3 (1 h) | 4 (1 h) | 4 (1 h) | 16 (5 h) |
| FT08 keyboard battery boot booted class | 36 (676 h) | 27 (649 h) | 9 (172 h) | 13 (397 h) | 12 (397 h) | 17 (499 h) | 26 (502 h) |
| FT04 chrome browser task ended cache | 28 (1,714 h) | 23 (1,049 h) | 22 (790 h) | 4 (33 h) | 2 (2 h) | 4 (56 h) | 16 (385 h) |
| FT16 unnecessary cleanup disk performance clean | 35 (360 h) | 35 (360 h) | 33 (359 h) | 18 (119 h) | 20 (119 h) | 19 (279 h) | 30 (257 h) |
| FT21 gladly haven charger proceed follow | 21 (1,362 h) | 18 (1,171 h) | 0 (0 h) | 0 (0 h) | 0 (0 h) | 0 (0 h) | 10 (354 h) |
| FT23 headset microphone audio sound voice | 36 (293 h) | 35 (293 h) | 0 (0 h) | 21 (30 h) | 21 (30 h) | 22 (31 h) | 24 (289 h) |
| FT12 duplicate recovery said chat confirmation | 23 (2,318 h) | 17 (1,601 h) | 0 (0 h) | 3 (463 h) | 3 (421 h) | 4 (641 h) | 14 (1,243 h) |
| FT06 problem related resolved | 26 (4,435 h) | 21 (3,145 h) | 7 (385 h) | 12 (804 h) | 13 (1,075 h) | 15 (2,398 h) | 18 (2,996 h) |
| FT11 mouse group stable sent additional | 19 (1,154 h) | 14 (972 h) | 0 (0 h) | 3 (154 h) | 3 (109 h) | 4 (294 h) | 5 (25 h) |
| FT35 module language course reflect progress | 29 (1,313 h) | 29 (1,313 h) | 29 (1,313 h) | 29 (1,313 h) | 28 (1,291 h) | 28 (1,291 h) | 29 (1,313 h) |
| FT05 module training additional service cleanup | 19 (3,121 h) | 16 (2,558 h) | 0 (0 h) | 4 (609 h) | 5 (816 h) | 9 (1,737 h) | 13 (2,174 h) |
| FT14 outlined password connect step login | 13 (238 h) | 9 (212 h) | 1 (0 h) | 3 (3 h) | 3 (3 h) | 2 (3 h) | 5 (2 h) |

## Table 4e. WINDOWS ROUND: support team given the true issue, hit@1 / hit@3 in %, per issue

| group | tickets | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|
| TOTAL | 1,305 | 24.2 / 46.3 | 53.3 / 71.6 | 53.9 / 71.1 | 55.9 / 75.3 | 82.8 / 91.9 |
| Slow | 573 | 15.2 / 26.2 | 50.8 / 70.2 | 51.1 / 70.0 | 51.3 / 71.4 | 81.5 / 89.7 |
| Freezing | 105 | 28.6 / 60.0 | 53.3 / 77.1 | 61.9 / 76.2 | 61.9 / 81.9 | 92.4 / 95.2 |
| Crash | 69 | 30.4 / 63.8 | 40.6 / 68.1 | 42.0 / 69.6 | 52.2 / 78.3 | 79.7 / 87.0 |
| Boot | 116 | 19.8 / 33.6 | 44.8 / 56.0 | 35.3 / 56.0 | 43.1 / 61.2 | 68.1 / 92.2 |
| Disk | 153 | 64.7 / 77.8 | 71.2 / 80.4 | 74.5 / 82.4 | 74.5 / 86.9 | 90.2 / 94.1 |
| Driver | 194 | 8.8 / 63.9 | 61.9 / 79.4 | 61.9 / 75.3 | 65.5 / 82.0 | 87.6 / 96.4 |
| Wi-Fi | 67 | 53.7 / 76.1 | 50.7 / 74.6 | 53.7 / 76.1 | 56.7 / 77.6 | 85.1 / 95.5 |
| Battery | 28 | 10.7 / 50.0 | 17.9 / 42.9 | 17.9 / 39.3 | 17.9 / 67.9 | 64.3 / 82.1 |

## Table 4f. WINDOWS ROUND: team, right team in the top 3 among the tickets named in the top 3 (tickets, hours), per issue

| group | scorable tickets (hours) | named in top 3 (hours) | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|---|
| TOTAL | 983 (35,837 h) | 847 (28,278 h) | 407 (12,812 h) | 656 (20,305 h) | 650 (20,188 h) | 679 (22,310 h) | 792 (24,994 h) |
| Slow | 452 (11,864 h) | 449 (11,842 h) | 122 (2,851 h) | 332 (8,254 h) | 332 (8,065 h) | 342 (8,471 h) | 411 (9,955 h) |
| Freezing | 63 (3,947 h) | 45 (3,079 h) | 34 (1,281 h) | 38 (1,447 h) | 39 (1,794 h) | 41 (2,098 h) | 43 (2,379 h) |
| Crash | 43 (7,121 h) | 22 (4,060 h) | 11 (1,567 h) | 13 (2,669 h) | 13 (2,426 h) | 17 (3,687 h) | 19 (3,752 h) |
| Boot | 57 (1,790 h) | 27 (1,206 h) | 11 (225 h) | 19 (830 h) | 18 (797 h) | 19 (935 h) | 26 (1,205 h) |
| Disk | 134 (6,799 h) | 117 (5,682 h) | 112 (5,391 h) | 113 (5,391 h) | 112 (5,391 h) | 114 (5,408 h) | 116 (5,681 h) |
| Driver | 177 (2,061 h) | 166 (1,412 h) | 102 (1,032 h) | 129 (1,250 h) | 123 (1,250 h) | 132 (1,246 h) | 159 (1,264 h) |
| Wi-Fi | 41 (2,030 h) | 10 (778 h) | 7 (462 h) | 7 (462 h) | 7 (462 h) | 7 (462 h) | 9 (541 h) |
| Battery | 16 (224 h) | 11 (218 h) | 8 (3 h) | 5 (3 h) | 6 (3 h) | 7 (3 h) | 9 (217 h) |

## Table 4g. WINDOWS ROUND: team, hit@1 / hit@3 in %, the 15 fix types with most validation tickets with a team

| group | tickets | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|
| FT25 live caption learn language voice | 104 | 0.0 / 78.8 | 93.3 / 99.0 | 93.3 / 93.3 | 93.3 / 100.0 | 100.0 / 100.0 |
| FT02 para local | 83 | 100.0 / 100.0 | 97.6 / 100.0 | 97.6 / 100.0 | 91.6 / 100.0 | 100.0 / 100.0 |
| FT03 slack browser license search access | 48 | 35.4 / 45.8 | 68.8 / 79.2 | 70.8 / 81.2 | 72.9 / 83.3 | 81.2 / 87.5 |
| FT13 booting charger button press charging | 44 | 45.5 / 52.3 | 52.3 / 75.0 | 45.5 / 79.5 | 50.0 / 81.8 | 72.7 / 88.6 |
| FT08 keyboard battery boot booted class | 42 | 4.8 / 28.6 | 47.6 / 64.3 | 47.6 / 71.4 | 50.0 / 78.6 | 95.2 / 100.0 |
| FT04 chrome browser task ended cache | 40 | 12.5 / 30.0 | 42.5 / 67.5 | 50.0 / 67.5 | 50.0 / 65.0 | 77.5 / 95.0 |
| FT16 unnecessary cleanup disk performance clean | 40 | 35.0 / 37.5 | 70.0 / 87.5 | 67.5 / 87.5 | 65.0 / 90.0 | 87.5 / 95.0 |
| FT21 gladly haven charger proceed follow | 37 | 35.1 / 48.6 | 43.2 / 73.0 | 45.9 / 78.4 | 45.9 / 81.1 | 81.1 / 86.5 |
| FT23 headset microphone audio sound voice | 37 | 8.1 / 16.2 | 67.6 / 86.5 | 70.3 / 89.2 | 75.7 / 97.3 | 97.3 / 100.0 |
| FT12 duplicate recovery said chat confirmation | 35 | 74.3 / 80.0 | 57.1 / 88.6 | 54.3 / 85.7 | 65.7 / 94.3 | 91.4 / 100.0 |
| FT06 problem related resolved | 33 | 0.0 / 60.6 | 66.7 / 78.8 | 72.7 / 81.8 | 81.8 / 90.9 | 97.0 / 97.0 |
| FT11 mouse group stable sent additional | 31 | 45.2 / 51.6 | 54.8 / 80.6 | 54.8 / 77.4 | 51.6 / 77.4 | 87.1 / 93.5 |
| FT05 module training additional service cleanup | 29 | 0.0 / 13.8 | 34.5 / 37.9 | 37.9 / 37.9 | 37.9 / 37.9 | 51.7 / 93.1 |
| FT35 module language course reflect progress | 29 | 0.0 / 96.6 | 69.0 / 96.6 | 82.8 / 93.1 | 89.7 / 93.1 | 96.6 / 96.6 |
| FT14 outlined password connect step login | 27 | 81.5 / 81.5 | 70.4 / 88.9 | 70.4 / 88.9 | 70.4 / 88.9 | 92.6 / 92.6 |

## Table 4h. WINDOWS ROUND: team, right team in the top 3 among the tickets named in the top 3 (tickets, hours), the 15 fix types

| group | scorable tickets (hours) | named in top 3 (hours) | issue popularity | PC's own history | ranker, no graph score | ranker, with graph score | stage-2 triage |
|---|---|---|---|---|---|---|---|
| FT25 live caption learn language voice | 100 (39 h) | 97 (38 h) | 83 (32 h) | 96 (37 h) | 93 (36 h) | 97 (38 h) | 97 (38 h) |
| FT02 para local | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) | 83 (2,275 h) |
| FT03 slack browser license search access | 35 (1,729 h) | 25 (944 h) | 6 (10 h) | 19 (347 h) | 19 (347 h) | 20 (362 h) | 21 (363 h) |
| FT13 booting charger button press charging | 25 (10 h) | 20 (9 h) | 12 (4 h) | 17 (6 h) | 17 (6 h) | 17 (6 h) | 18 (6 h) |
| FT08 keyboard battery boot booted class | 36 (676 h) | 27 (649 h) | 7 (172 h) | 20 (445 h) | 21 (445 h) | 22 (545 h) | 27 (649 h) |
| FT04 chrome browser task ended cache | 28 (1,714 h) | 23 (1,049 h) | 6 (121 h) | 19 (784 h) | 18 (550 h) | 17 (510 h) | 23 (1,049 h) |
| FT16 unnecessary cleanup disk performance clean | 35 (360 h) | 35 (360 h) | 14 (281 h) | 32 (357 h) | 31 (357 h) | 32 (358 h) | 34 (295 h) |
| FT21 gladly haven charger proceed follow | 21 (1,362 h) | 18 (1,171 h) | 4 (246 h) | 11 (738 h) | 11 (738 h) | 12 (738 h) | 13 (961 h) |
| FT23 headset microphone audio sound voice | 36 (293 h) | 35 (293 h) | 5 (96 h) | 31 (292 h) | 31 (292 h) | 34 (293 h) | 35 (293 h) |
| FT12 duplicate recovery said chat confirmation | 23 (2,318 h) | 17 (1,601 h) | 11 (1,089 h) | 14 (1,123 h) | 13 (879 h) | 16 (1,387 h) | 17 (1,601 h) |
| FT06 problem related resolved | 26 (4,435 h) | 21 (3,145 h) | 12 (869 h) | 16 (1,732 h) | 17 (2,003 h) | 19 (3,021 h) | 20 (3,070 h) |
| FT11 mouse group stable sent additional | 19 (1,154 h) | 14 (972 h) | 4 (67 h) | 11 (968 h) | 11 (968 h) | 11 (968 h) | 13 (414 h) |
| FT05 module training additional service cleanup | 19 (3,121 h) | 16 (2,558 h) | 2 (769 h) | 7 (1,182 h) | 7 (1,279 h) | 7 (1,279 h) | 15 (2,344 h) |
| FT35 module language course reflect progress | 29 (1,313 h) | 29 (1,313 h) | 28 (965 h) | 28 (965 h) | 27 (943 h) | 27 (943 h) | 28 (965 h) |
| FT14 outlined password connect step login | 13 (238 h) | 9 (212 h) | 7 (159 h) | 8 (181 h) | 8 (181 h) | 8 (181 h) | 8 (209 h) |

## Table 5. Why fixes are harder than issues, in plain words

1. **An issue is known for every ticket; a fix is known for about 7 in 10.** In development W22-W37, 8,181 tickets fall under the 11 issues and all of them have an issue (that is how they were picked) and a team. Only 5,835 (71.3%) have a usable fix label: 278 (3.4%) have no close note, 245 more have a note with no dictionary word, and 1,823 (23.8% of the typed ones) fall in one of the 9 generic or survey types (a closing phrase such as "resolved" or "caller closed", or a survey template). In history W05-W21 the usable share is 79.9%.
2. **The fixes that are named are spread thin.** There are 41 usable fix types in all; over the 11 issues together the most common type holds only 5.4% of the usable labels, the top 3 16.0%, the top 5 25.2%. Inside one issue the picture depends on the issue: the most common fix type holds 7.3% (Slow / unresponsive, 36 distinct types) to 66.3% (Battery / charger) of the usable labels, and the top 3 hold 18.4% to 79.7% (median 48.2%); 19 to 36 distinct types are seen per issue. Slow / unresponsive is by far the largest issue (2,195 usable labels) and has the flattest spread (top 3 = 18.4%). Once the issue is known, naming the fix is a choice among 19-36 types, with a leading type that is right in 7% (Slow) to 66% (Battery) of the cases; naming the issue is a choice among 10 or 11.
3. **The team is easier to fill but not easy.** All 8,181 tickets have an assignment group, and 94.3% sit in a team with 30+ tickets. Over the 11 issues there are 186 teams in development, the biggest holds 19.6%, the top 3 34.3%, the top 5 44.3%; per issue the top 3 teams hold 27.8% (Component failure) to 92.4% (Windows OS issue). The store keeps only the final group, so a hand-over cannot be counted (KG_V2).
4. **The close notes that exist are often not about the fix.** 1,823 development tickets (23.8% of the typed; history 842 of 5,891, test 549 of 1,945) sit in the 9 generic or survey types, and the share grows from week to week: the biggest, "resolved" (FT01), holds 18 tickets in history, 969 in development and 338 in test, with a median of 0.1 hours in development (closed at once). "Parent closed resolved" (FT42) and "caller closed" (FT17) hold tickets with medians of 362.2 and 46.9 hours. The tickets without a usable fix label are 20.1% of the history tickets but 40.5% of its hours (median 20.5 hours against 2.0); in development they are 28.7% of the tickets and 32.8% of the hours (medians 1.0 and 1.6). So in history the long tickets are the ones without a usable fix; in development the missing labels are mostly quick closures.
5. **The result in the Windows round (table 4, W32-W36).** Given the true issue, the best of the methods that need no ticket text names the right fix type in its top 3 for 54.0% of 970 tickets (first place 34.5%); the team in 75.3% of 1,305 (first place 55.9%). The step-21 count for naming the issue at all was 1,158 of 1,359 scorable tickets in the top 3 (85%). Stage-2 triage, which reads the ticket text when the ticket opens, gets the fix type in its top 3 for 82.0% and the team for 91.9%: what the ticket says is far better than anything the PC and its history say. It only exists once the ticket is open, so it is no early warning, and its text could hold hints written late; IMPROVE_V2's check on all P validation tickets (not only these) gives the same hit@3 within 0.5 points on the 93% of tickets whose text has no resolution-phase word (fix 0.840 against 0.843).

