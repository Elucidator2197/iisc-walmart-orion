# EXAMINER_21Q3: examiner checks, part 3 (step 21-Q3, 5 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file or in `reports/examiner_21q3/`; "PCs" only; hardware models and drivers are masked (Model A, Driver 62). Off VPN, no pulls, no git, no tests, no gate, no `make audit`. Validation Saturdays W32-W36 (weeks 11-15, 8 Aug to 5 Sep) and training weeks W22-W31 only; the ticket tables are cut at 12 Sep on load, no test or live week is read. One process at a time at `nice -n 19`, one thread; free disk stayed above 22 GB (floor 5 GB). Saved models and saved scores only: the one model that is run is the saved LTRH ranker (loaded from `results/kgh_v1/alerts_w15/`, nothing refitted). New files only; earlier contests, the frozen design and the configs are unchanged. Items 9 and 10 are **not started** (see the end).

Intervals: 95%, 1,000 PC resamples (Poisson(1) weights), paired for every difference. Scripts: `docs/build_log/EXAMINER_21Q3_scripts/`; tables: `reports/examiner_21q3/*.csv`; per-alert scores of item 6 and the walks of item 4: `results/examiner_21q3/`.

## Answers in short

| item | answer |
|---|---|
| 1 fix-type source text | **Close note only.** The ticket store is read with two columns (`number`, `close_notes`); short description and description are not embedded. The saved close-note vectors reproduce all 12,025 saved assignments, so nothing was re-assigned and no number moves (55.1, 50.8, B1, B3, 82.0% unchanged). |
| 2 real fixes only | Without the 9 note-only types (247 of 970 tickets) the base is 723: ranker with graph **50.1%** [46.2, 54.0], without graph 46.3%, B3 47.2%, B2 46.1%, B1 31.4%, walk 46.7%, triage 79.9%. Graph gain **+3.7 [+0.9, +6.1]** (27 tickets); on all 970 it is +4.2 [+2.0, +6.3]. |
| 3 baselines outside Slow | Base 713. Best fixed three chosen on training (Boot, Disk, Driver) **64.9%** [61.2, 69.0]; three non-Slow issues with most training tickets (Driver, Wi-Fi, Disk) 61.9%; the model 72.4% [69.3, 76.0]: **+7.4 [+3.4, +12.0]** and **+10.5 [+6.1, +15.4]**. The 54.4% of 21-Q was the wrong comparison (it offered Slow, which is useless outside Slow). |
| 4 link ablations | Walk alone, right fix (out of 970): full 51.6%; without PC to unusual family 51.6% (0.0); without PC to driver 51.5% (-0.1); without ticket to hardware model 46.6% (**-5.1** [-8.4, -1.8]); without ticket to fix history 17.6% (-34.0, the readout itself). Right team (out of 1,305): 72.5%; +0.2; -0.2; **-14.6** [-16.9, -12.3]; fix-history link +0.2. Text neighbours (history only): 42.6% fix, 62.7% team. A ranker ablation needs a refit and was not done: the ranker rows are the saved ranker fed the ablated walk (no refit). |
| 5 tower model | **Yes**: the worked example's hardware model is the tower model of 21-Q item 8 (231 past Driver tickets with a known fix, 125 of them FT25 on 29 Aug: exact match). Without its PCs (list refilled): right issue 84.9% to 82.8% (-2.1 [-2.6, -1.6]); predicted at 1% 25.3% to 17.9% (-7.5 [-9.6, -5.5]); at 5% 41.7% to 33.8% (-7.9 [-9.6, -6.3]). It holds 23% of the 1% slots. |
| 6 end to end, ranker | Right issue and right fix, same 41-type labels, ranker against B3: 0.25% 95 against 94 (+1); 1% 194 against 186 (+8 [-1, +17]); 5% 263 against 245 (**+18 [+5, +30]**). Team: 122 / 279 / 412 against 122 / 276 / 408 (+0, +3, +4; all intervals contain 0). |
| 7 B3 against B2 | **B3 uses the PC's last fix of the same issue only** (key `(pc, issue)`). In group B it never uses an own fix (0 of 51) and its top 3 equals B2 with minimum 10 for 51 of 51. The 4-ticket gap (27 against 23) is the minimum (B2 with 10 also gets 27), n = 51. |
| 8 bases | (a) both means are over tickets with a resolved time only. (b) isotonic is fitted on the **sampled rows** of weeks 28-31 (27,342 rows, 1,302 with a ticket) **weighted back to the fleet**, not on all fleet rows. (c) the 41 is not a count of unknown teams: 1,305 is out of 1,578, a different set from the 1,346; 273 of the 1,578 have no team label (219 resolved on or after 7 Sep, 54 never resolved). (d) 3,606 and 3,550 are different sets: 2,766 are in both. |
| 11 graph impact | Overall the most over-represented hardware model is Model A (tower): 12.7% of tickets on 0.27% of PC-Saturdays, ratio 47x; for Driver tickets 37% of tickets, ratio 139x, and its PageRank importance from the Driver node is rank 1 of 142 model nodes. Over-represented drivers are weakly tied to the walk (0 to 1 of the top 10 in common). |

## 1. Fix-type source text

Code quoted (`src/ew/kg_v2/fixtypes.py`; the module docstring says "a finer fix label from the CLOSE NOTES only"):

```
load_notes, line 47:  d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=["number", "close_notes"])
load_notes, line 50:  txt = T1.clean(d["close_notes"]).fillna("").astype(str)...      (kept when len(x) >= 3)
run, line 132:        V = embed(texts, log)                  # texts = the close notes
run, line 172-173:    store = ...faiss_flat...fit(cent...);  ids, sims = store.search(V, 1)    # nearest centre of every note vector
```

| check (`q1_fixtype_source_text.csv`) | tickets | same fix type as saved |
|---|---|---|
| nearest centre of the saved close-note vector, inner product (as run) | 12,025 | 12,025 (100%) |
| the same by Euclidean distance (control) | 12,025 | 12,025 (100%) |

The opening text (short description, description) is an input of the triage model only; it never enters a label. So the "before to after" table is empty by construction:

| result | before | after |
|---|---|---|
| ranker with graph | 55.1% | 55.1% |
| ranker without graph | 50.8% | 50.8% |
| B1, B3 | 36.5%, 50.7% | unchanged |
| triage right fix | 82.0% | 82.0% |

## 2. Real fixes only

Right fix in the top 3 on the 970 validation tickets of the step-21 set (first issue, known fix type), without the 9 note-only types FT02 (83 tickets), FT21 (37), FT12 (35), FT06 (33), FT35 (29), FT33 (24), FT38 (2), FT39 (2), FT32 (2) = 247 (`q2_right_fix_real_fixes_only.csv`, `q2_differences.csv`, `q2_note_only_types_counts.csv`). The tickets are removed; the choices stay as they were.

| method | all, base 970 | real fixes only, base 723 | the 9 note-only types, base 247 |
|---|---|---|---|
| B1 issue popularity | 36.5% [33.2, 39.9] | 31.4% [27.8, 35.4] | 51.4% |
| B2 issue + hardware model | 50.3% [46.9, 53.7] | 46.1% [42.1, 50.0] | 62.8% |
| B3 own last fix | 50.7% [47.5, 54.4] | 47.2% [43.5, 51.1] | 61.1% |
| walk alone (history-only graph) | 51.6% [48.2, 54.9] | 46.7% [43.0, 50.7] | 66.0% |
| ranker without graph | 50.8% [47.6, 54.3] | 46.3% [42.7, 50.3] | 64.0% |
| ranker with graph | 55.1% [51.6, 58.5] | **50.1%** [46.2, 54.0] | 69.6% |
| triage (opening text) | 82.0% [79.5, 84.5] | 79.9% [77.2, 83.0] | 87.9% |

| paired difference (points) | all, 970 | real fixes only, 723 |
|---|---|---|
| **graph gain**: ranker with graph minus without graph | +4.2 [+2.0, +6.3] (41 tickets) | **+3.7 [+0.9, +6.1]** (27 tickets) |
| ranker with graph minus B3 | +4.3 [+2.0, +6.7] | +2.9 [+0.1, +5.7] |
| ranker with graph minus B2 | +4.7 [+2.2, +7.5] | +4.0 [+0.8, +7.3] |
| walk alone minus B3 | +0.9 [-1.7, +3.5] | -0.4 [-3.4, +2.5] |

Every method loses 3.6 to 5.1 points when the note-only types go (they are easy to hit), the ranker's lead over B2 and B3 and the graph gain stay above 0. If the 9 types are also taken out of the choices: ranker with graph 53.8%, graph gain +4.4 [+1.6, +7.0].

## 3. Baselines outside Slow

Base 713 scorable validation tickets whose first issue is not Slow (21-Q definition); the model's top-3 naming is 516 of 713 = **72.4%** [69.3, 76.0] (`q3_baselines_outside_slow.csv`, `q3_best_fixed_three_training.csv`). The baselines offer only the seven non-Slow issues: a fixed triple, skipping an issue already open on the PC and offering the next non-Slow issue by training count (the project's rule). Training tickets: 2,557 outside Slow (opened 30 May to 7 Aug).

| baseline | issues | named right (of 713) | share | model minus baseline (points) |
|---|---|---|---|---|
| (a) best fixed three, chosen on the training tickets outside Slow (covers 1,682 of 2,557 = 65.8%, the best of 35 triples) | Boot, Disk, Driver | 463 | **64.9%** [61.2, 69.0] | **+7.4 [+3.4, +12.0]** (53 tickets) |
| (b) three non-Slow issues with most training tickets (tickets carrying the issue: 969, 690, 540) | Driver, Wi-Fi, Disk | 441 | 61.9% [58.0, 65.7] | **+10.5 [+6.1, +15.4]** (75 tickets) |
| (b') the same counted by first issue (910, 451, 311) | Driver, Disk, Boot | 463 | 64.9% | +7.4 [+3.4, +12.0] (same set as (a)) |

The comparison in 21-Q (Slow, Driver, Disk: 54.4%, model +18.0) offered Slow to tickets that are not Slow; with a triple from the seven non-Slow issues the baseline is 10 points stronger and the model's lead falls to +7.4. It is still above 0.

## 4. Link ablations on the final graph (GraphH)

Validation tickets of 21-L, first issue given: 970 for the fix type, 1,305 for the team (`q4_link_ablation.csv`, `q4_link_ablation_changes.csv`). The walk (personalised PageRank, the ranker's saved setting: alpha 0.5, half-life 90 days, seed weights 5 and 3) is re-run on each Saturday's graph with one link type removed, and the seeds that rest on it are removed too. Control: the full-graph walk equals the saved scores (largest difference 1.5e-11) and the saved ranker on it gives the saved top 3 for all 1,256 queries (`q4_controls.csv`). Links removed on the 5 Sep graph: PC to unusual family 23,076; PC to driver 210,244; ticket to hardware model 11,180; ticket to fix history 9,880; ticket to team 12,304.

**Walk alone** (complete; change against the full graph, paired):

| link removed | right fix, of 970 | change (points) | right team, of 1,305 | change (points) |
|---|---|---|---|---|
| none (full graph) | 501 = 51.6% [48.2, 54.9] | | 946 = 72.5% [69.8, 74.9] | |
| PC to unusual family | 501 = 51.6% | 0.0 [0.0, 0.0] | 948 = 72.6% | +0.2 [-0.1, +0.5] |
| PC to driver | 500 = 51.5% | -0.1 [-0.5, +0.2] | 944 = 72.3% | -0.2 [-0.5, +0.2] |
| ticket to hardware model | 452 = 46.6% | **-5.1 [-8.4, -1.8]** | 755 = 57.9% | **-14.6 [-16.9, -12.3]** |
| ticket to fix history (the fix readout link) | 171 = 17.6% | -34.0 [-38.4, -30.0] | 949 = 72.7% | +0.2 [-0.2, +0.7] |
| ticket to team (the team readout link) | not asked | | 1 = 0.1% | -72.4 [-74.8, -69.8] |
| text nearest neighbours (B4, only tickets resolved before each Saturday) | 413 = 42.6% [39.4, 45.8] | | 818 = 62.7% [59.8, 65.3] | |

The two readout rows (fix history for the fix target, team for the team target) remove the place the answer is read from, so they fall to near chance by construction. The text-neighbour baseline reads only tickets resolved before the Saturday (`before_day` in `kg_v2/context.py`, checked in 21-Q item 7).

**Ranker with graph.** Removing a link changes the walk input the ranker was trained on, so a proper ablation needs the training queries re-walked and the ranker refitted; this part may not refit. The rows below are therefore **not an ablation of the retrained ranker**: they show how much the *saved* ranker leans on each link when it is fed the ablated walk (no refit):

| link removed | right fix, of 970 | change | right team, of 1,305 | change |
|---|---|---|---|---|
| none (as run) | 534 = 55.1% | | 978 = 74.9% | |
| PC to unusual family | 533 = 54.9% | -0.1 [-0.3, 0.0] | 979 = 75.0% | +0.1 [0.0, +0.2] |
| PC to driver | 531 = 54.7% | -0.3 [-1.0, +0.5] | 981 = 75.2% | +0.2 [-0.2, +0.6] |
| ticket to hardware model | 505 = 52.1% | -3.0 [-5.2, -0.7] | 889 = 68.1% | -6.8 [-8.6, -5.0] |
| ticket to fix history / team (readout) | 309 = 31.9% | -23.2 [-26.7, -20.1] | 429 = 32.9% (team link) | -42.1 [-45.2, -38.9] |

Reading: only the hardware-model link carries information that the walk needs beyond the readout; the PC to family and PC to driver links change nothing measurable (given the true issue). The ranker without the graph is 50.8% (fix) and 71.1% (team), the ranker with it 55.1% and 74.9%.

## 5. Tower model

**Is the worked example's Model A the tower model of 21-Q item 8? Yes.** On 29 Aug the tower model has 231 past Driver tickets with a known fix type, 125 of them FT25: exactly the 231 and 125 of the worked example (`q5b_worked_example_model.csv`; no other model has FT25 tickets among the six largest).

Right issue in the top 3 and tickets predicted, base 1,346, weekly lists, direct A4 (`q5_tower_with_without.csv`, `q5_tower_differences.csv`, `q5_tower_places_on_lists.csv`). "Without" removes the Model A PCs (3,869 of 1,446,092 scored PC-Saturdays) and their 171 tickets; the list keeps its number of places and is refilled from the next PCs below.

| set | base | right issue in top 3 | predicted at 1% | predicted at 5% |
|---|---|---|---|---|
| with all PCs (as run) | 1,346 | 1,143 = 84.9% [83.2, 86.9] | 341 = 25.3% [22.7, 28.1] | 561 = 41.7% [39.0, 44.9] |
| without Model A PCs, list as it was (not refilled) | 1,175 | 973 = 82.8% [80.8, 85.1] | 184 = 15.7% [13.5, 18.4] | 393 = 33.4% [30.5, 36.6] |
| **without Model A PCs, list refilled from below** | 1,175 | 973 = 82.8% [80.8, 85.1] | **210 = 17.9%** [15.6, 20.5] | **397 = 33.8%** [30.9, 37.0] |
| Model A PCs only (list as run) | 171 | 170 = 99.4% | 157 = 91.8% | 168 = 98.2% |
| difference, refilled minus all (points) | | -2.1 [-2.6, -1.6] | -7.5 [-9.6, -5.5] | -7.9 [-9.6, -6.3] |

Model A PCs held 3,333 of the 14,460 slots of the 1% lists (23.0%; 86% of their own PC-Saturdays) and 3,771 of the 72,305 slots of the 5% lists (5.2%). Refilling gives back 26 tickets at 1% and 4 at 5%, so the loss is not an artefact of the shorter list: the rest of the lists predicts a smaller share of its tickets.

## 6. End to end with the ranker

Definition as `RECONCILE_V1.md` section 2.5: a ticket is predicted when its PC is on the weekly list and one of its issues is in the PC's top 3; the issue asked is the PC's highest-ranked issue among the ticket's issues inside the top 3; the label must be in the method's top 3 for (PC, issue, Saturday). Base 1,346; predicted 145 / 341 / 561 (as in 21-R). The saved LTRH models (fix type 41 classes, team 205) score the alert; PCs that are no node of the graph world (47 of them) are added at query time at the end of the PC list as in 21-D4 (`src/dashboard/ltrh_alerts_all.py`). Tables: `q6_end_to_end.csv`, `q6_end_to_end_differences.csv`.

**Two labels.** The current table counts all 50 fix types; the ranker has 41 (the 9 generic closing-phrase types are dropped, 42 fewer labelled tickets among the 561). So the current B3 numbers and the ranker are **not comparable column to column**; the "same labels" rows are. B3 rebuilt in the graph world reproduces the current team numbers exactly (122, 276, 408).

Right issue AND right fix (both in the top 3):

| list | predicted | with a known label (41 types) | B3, same labels | ranker with graph | ranker minus B3 | current table, B3, 50 types (known label) |
|---|---|---|---|---|---|---|
| 0.25% | 145 | 118 | 94 [73, 116] = 7.0% of base | 95 [73, 119] = 7.1% | +1 [-5, +8] | 94 (120) |
| 1% | 341 | 264 | 186 [157, 219] = 13.8% | 194 [164, 229] = 14.4% | +8 [-1, +17] | 192 (273) |
| 5% | 561 | 390 | 245 [212, 284] = 18.2% | 263 [228, 300] = 19.5% | **+18 [+5, +30]** | 279 (432) |

Right issue AND right team:

| list | predicted | with a known team | B3 | ranker with graph | ranker minus B3 |
|---|---|---|---|---|---|
| 0.25% | 145 | 123 | 122 [96, 150] = 9.1% | 122 [96, 150] | 0 [0, 0] |
| 1% | 341 | 285 | 276 [236, 319] = 20.5% | 279 [240, 321] = 20.7% | +3 [0, +7] |
| 5% | 561 | 469 | 408 [363, 459] = 30.3% | 412 [367, 462] = 30.6% | +4 [-5, +13] |

Percent of predicted tickets with a label that get the right fix: 79.7 / 70.5 / 62.8% (B3) against 80.5 / 73.5 / 67.4% (ranker). The ranker's gain is visible only at 5% for the fix type, and none for the team.

**Not every alert is scored.** The table needs the alerts that a ticket follows: 530 distinct (PC, issue, Saturday) queries for the 561 predicted tickets of the nested lists. The other alerts of the lists (72,305 at 5%, no ticket follows) enter no cell, and a query's score does not depend on any other query, so scoring them would not change the table (about an hour at the speed measured here: say if you want them scored, for the dashboard). Check: the 47 week-15 queries that are also alerts of 21-D4 give the same top 3 fix types and teams (47 of 47, `q6_check.csv`).

## 7. B3 against B2

**B3 uses the PC's own last fix of the same issue only, not of any issue.** Code:

```
src/ew/algos/kg/own_last_lookback.py   lab, when = c.own_last_dated(int(q["pc"][k]), int(q["issue"][k]))     # the key is (PC, issue)
src/ew/compare_v1/kgw.py  DayCtx.__init__:   for i in np.flatnonzero(self.flags[r]):  self._own_dated[(int(self.pc[r]), int(i))] = (int(self.lab[r]), self.resolved[r])
                          own_last_dated(pc, issue) -> self._own_dated.get((pc, issue), (-1, 1900-01-01))   # a PC with tickets on other issues only: nothing found
```

When the PC has no same-issue past ticket with a known label, the score is B2 with a **fixed minimum of 10 tickets** (`_plug_params`: `min_tickets: 10`); the published B2 uses 5 (chosen on the training weeks). So B3 equals B2 with minimum 10 there, not B2 with minimum 5. Check on the validation tickets (`q7_b3_vs_b2_by_group.csv`, `q7_b3_minus_b2_paired.csv`):

| target | group | tickets | B3 uses an own fix | B3 without own fix has the top 3 of B2 min 10 | B2 min 5 (published) | B2 min 10 | B3 | B3 minus B2 min 5 (points) |
|---|---|---|---|---|---|---|---|---|
| fix | A. past ticket, same issue | 218 | 216 | 2 of 2 | 140 | 138 | 148 | +3.7 [-1.0, +9.9] |
| fix | **B. past tickets, other issues only** | 51 | **0** | **51 of 51** | 23 (45.1%) | **27** | 27 (52.9%) | **+7.8 [+1.8, +16.7]** = the minimum |
| fix | C. no past ticket | 701 | 0 | 701 of 701 | 325 | 317 | 317 | -1.1 [-2.5, +0.1] |
| team | A | 241 | 241 | 0 of 0 | 208 | 207 | 233 | +10.4 [+5.5, +15.9] |
| team | B | 71 | 0 | 71 of 71 | 43 | 43 | 43 | 0.0 [-4.3, +3.7] |
| team | C | 993 | 0 | 993 of 993 | 670 | 658 | 658 | -1.2 [-2.0, -0.5] |

In group B the whole 4-ticket gap (27 against 23 of 51) is B2 with minimum 10 against 5 (B2 min 10 also has 27). It is 51 tickets: the gap is small in tickets, and in group C the same change goes the other way (-8 of 701). It is not evidence that B3 reads other issues.

## 8. Bases

**(a) Mean hours: which tickets.** In both tables the mean is over tickets **with a resolved time only**: a ticket without one is counted as a ticket, has no hours, and is not in the mean (not counted as 0). Funnel table (`funnel_and_hours.py` line 53: `mean = hh.sum() / len(hh)`, `hh` = hours of tickets with a resolved time; check: 10,184,204.3 h / (141,739 - 5,399) = 74.70 h). No cap. Issue table (`ISSUE_B_TICKET_HOURS`): the same rule, and in addition tickets with an *unusable* resolved time (negative, opened before 2026, resolved after 25 Oct) are left out of hours; the funnel table leaves nothing out (2 tickets of the store have a negative time, 0 in population P). On the 1,346-ticket base: 1,308 have a resolved time, 38 have none; 107,866 h / 1,308 = 82.5 h.

**(b) Isotonic calibration: sampled rows, weighted to the fleet.** The isotonic functions of the current design are fitted on the **sampled (case-enriched) rows** of weeks 7-10 (W28-W31), with the row weights (`step0.fit_iso`: `IsotonicRegression.fit(s, y, sample_weight=wt)`), not on all fleet rows (`q8b_isotonic_fit_rows.csv`, `q8b_rows_and_weights_per_training_week.csv`):

| | sampled rows | rows with a ticket of the 8 issues | sum of weights | weight of a row with a ticket | median weight of a row without |
|---|---|---|---|---|---|
| weeks 7-10 (W28-W31) | 27,342 | 1,302 (4.8% of rows) | 1,124,761 | 1 | 44.4 |
| all ten training weeks | 71,631 | 3,411 | 2,789,092 | 1 | 42.3 |

The weights add up to about 281,000 per week (275,000 to 285,000), the size of the scored fleet (289,000 PCs per validation Saturday): ticket rows count once, the other rows stand for about 44 PCs each. The weighted share of rows with a ticket is 0.12%. The scores fitted are out-of-fold (21-Q item 2).

**(c) "41 of 1,346 have no known team": not what the numbers say.** The 1,305 is out of **1,578** tickets (the knowledge-graph set: first issue, the PC has a ticket record, windows Saturday to Friday, 8 Aug to 11 Sep; `q8c_unknown_team.csv`), not out of the 1,346 of the 21-R base; the difference 1,346 - 1,305 = 41 is a coincidence of two different sets (the KG set also holds PCs the direct model cannot score). The team label is read only from tickets resolved before 7 Sep:

| set | tickets | team known | not known | of the unknown: resolved on or after 7 Sep | never resolved in the store |
|---|---|---|---|---|---|
| KG validation set, first issue | 1,578 | 1,305 | **273** | 219 | 54 |
| of them with a fix type | 1,578 | 970 | 608 | | |
| 21-R base (end-to-end, `q8c_base_team_label_status.csv`) | 1,346 | 1,127 are in the KG ticket table | 219 opened 7-11 Sep are not | | |

For the 21-R base the end-to-end team table uses the KG ticket table, which stops at tickets opened before 7 Sep: the 219 tickets opened 7 to 11 Sep have no team there (this is why 285 of 341 predicted tickets have a known team). 971 of the 1,346 are resolved before 7 Sep, 337 after, 38 never.

**(d) 3,606 / 4,617 against 3,550** (`q8d_training_tickets_scorable.csv`; the 3,550 reproduces `ISSUE_B_TICKET_HOURS`: 3,550 + 923 + 213 = 4,686). They are different sets of the same 4,686 training tickets (windows W22-W31):

| set | tickets |
|---|---|
| training tickets of the 8 issues | 4,686 |
| **scorable** (registry PC and 7 or more days of readings): the 3,550 | 3,550 |
| not a registry PC / registry PC with under 7 days | 923 / 213 |
| ranker, team target: resolved before 7 Sep: the **4,617** | 4,617 (3,500 scorable, 1,117 not) |
| ranker, fix target: known fix type of the 41 kept types: the **3,606** | 3,606 (**2,766** scorable, **840** not) |
| scorable tickets without a fix label | 784 = 637 generic closing-phrase types + 97 no close note + 50 not resolved before 7 Sep |

3,606 - 840 + 784 = 3,550. The ranker needs no readings, only a ticket record, so it trains on 840 tickets of PCs the direct model never scores and misses 784 scorable ones that have no usable label. The 4,617 and 3,606 are the right sizes for the ranker; the 3,550 is the right size for the direct model's evaluation.

## 11. Impact from the graph

GraphH of Saturday 5 Sep (10,240 PC nodes, 142 hardware-model nodes, 12,304 past tickets, 100 drivers; `q11_setup.csv`); 1,346 validation tickets (21-R base). Ratio = ticket share / PC share. PC share: hardware model over all 1,446,092 scored PC-Saturdays; driver over a fixed random sample of 40,000 scored PCs per Saturday (200,000 PC-Saturdays; presence in the week before; the 100 most common drivers). A driver is written Driver <rank in the fleet's list of the 100 most common>. Importance = personalised PageRank seeded on the issue node alone (alpha 0.5, half-life 90 days), read at the node: its rank among the model nodes (142) or the 100 drivers, and how many times the average node of its kind. Qualifying: a model with at least 30 PC-Saturdays and at least 10 tickets overall or 5 of the issue; a driver with at least 200 sampled PC-Saturdays. Full lists: `q11_top10_models_by_issue.csv`, `q11_top10_drivers_by_issue.csv`, `results/examiner_21q3/q11_*_all_qualifying_*.csv`.

**Hardware models, all 8 issues (27 qualify; top 10 of the ratio):**

| model | tickets (of 1,346) | PC-Saturdays | ticket share | PC share | ratio | PageRank rank (of 142) | x average node |
|---|---|---|---|---|---|---|---|
| **Model A (tower model of 21-Q item 8)** | 171 | 3,869 | 12.7% | 0.27% | **47.5** | 8 | 5.6 |
| Model F | 69 | 2,313 | 5.1% | 0.16% | 32.1 | 20 | 2.2 |
| Model E | 75 | 14,202 | 5.6% | 0.98% | 5.7 | 5 | 7.3 |
| Model O | 27 | 6,146 | 2.0% | 0.43% | 4.7 | 19 | 2.3 |
| Model H | 58 | 16,964 | 4.3% | 1.17% | 3.7 | 10 | 5.0 |
| Model C | 97 | 37,577 | 7.2% | 2.60% | 2.8 | 3 | 8.9 |
| Model R | 18 | 8,842 | 1.3% | 0.61% | 2.2 | 41 | 0.8 |
| Model B | 125 | 66,689 | 9.3% | 4.61% | 2.0 | 1 | 9.9 |
| Model D | 84 | 46,270 | 6.2% | 3.20% | 2.0 | 6 | 7.1 |
| Model S | 18 | 9,971 | 1.3% | 0.69% | 1.9 | 37 | 0.9 |

Per issue (top 3 by ratio; Model A flagged; ticket counts of the issue in brackets): **Slow** (633): Model F 58x (59 tickets, PageRank rank 2), **Model A 51x** (86, rank 5), Model AB 12x. **Driver** (234): **Model A 139x** (87 tickets = 37% of Driver tickets, PageRank rank **1**, 29x average), Model F 24x (9, rank 16), Model E 10x (23, rank 3). **Boot** (93): **Model A 36x** (9, rank 10), Model E 12x, Model G 5x. **Freezing** (151): Model V 4.7x, Model W 3.3x, Model AG 2.7x (all 5 to 8 tickets; Model A not in the top 10). **Crash** (105): Model E 11.6x (rank 1), Model R 9.4x, Model C 3.7x. **Disk** (170): Model I 12.8x (50 tickets = 29%, rank 1), Model P 8.7x (rank 3), Model Y 5.8x. **Wi-Fi** (67) and **Battery** (24): few models qualify (5 and 1): Model E 9.1x, Model D 4.2x; Model C 11.2x.

**Drivers, all 8 issues (99 qualify; top 10):** ratios are 2.3 to 2.7 (Driver 62 2.72, Driver 65 2.58, Driver 63 2.53, Drivers 44, 43, 42, 41 2.4, Driver 73 2.27, Driver 45 2.27, Driver 36 2.27); their PageRank ranks are 27 to 56 of 100 (0.6 to 1.4 x average). Driver 62 and Drivers 41-44 are on the Model A PCs (170 of the 171 Model A tickets), and for the **Driver** issue the top driver by ratio is Driver 62 (5.1x; 149 tickets of 234, 86 of them on Model A), then Driver 98 (4.3x), Driver 74 (3.8x), Driver 73 (3.8x), Drivers 41-44 (3.7x), all carried by the same 86 Model A tickets. Other issues: Slow Driver 65 3.3x; Crash Driver 63 3.7x; Boot Driver 71 3.9x; Wi-Fi Driver 92 4.3x; Battery Driver 45 4.6x; Disk Driver 91 3.7x.

**Do the over-represented nodes match the walk's importance?** (Spearman between ratio and PageRank mass over the qualifying nodes; overlap of the two top 10; `q11_agreement_ratio_vs_pagerank.csv`)

| | models: Spearman, top-10 overlap | drivers: Spearman, top-10 overlap |
|---|---|---|
| all 8 issues | +0.49, 6 of 10 | +0.64, 0 of 10 |
| Slow / Freezing / Crash | +0.28, 6 / -0.41, 8 / +0.61, 7 (of 7 to 27 qualifying) | +0.63 / +0.18 / +0.68, 0 of 10 each |
| Boot / Disk / Driver / Wi-Fi | +0.43, 7 / +0.68, 7 / +0.13, 10 / -0.90, 5 (of 5 to 10 qualifying) | +0.43 / +0.59 / +0.49 / +0.36, 0 to 1 of 10 |

Reading. The graph's importance and the over-representation agree for the hardware models that carry many tickets (Model A for Driver, Model I for Disk, Model E for Crash are rank 1 or 3 in the walk). They do not agree for drivers: nearly every driver has a ratio of 2 to 5, so the ratio mostly ranks drivers by how many PCs carry them (a likely reason, not checked: PCs with tickets have a presence record for the week more often than the sampled PCs), the walk gives drivers little weight (0.4 to 2.5 x average), and the two top 10 lists share at most one driver. Where 10 or fewer models qualify (Boot, Disk, Driver, Wi-Fi, Crash) the top-10 overlap is trivial and only the Spearman number says anything. Small models (5 to 9 tickets) fill the Freezing and Wi-Fi lists: read them as leads, not as findings.

## What I did not do

- **Items 9 and 10 are not started.** Item 9 (ranker seed noise) needs: the training inputs `results/kgh_v1/scores/PRH_<kind>_T.npy` and the saved B1/B2/B3 training scores (all on disk), the chosen ranker settings (`num_leaves 15, learning_rate 0.05, min_data_in_leaf 20`), 5 refits per target (fix 3,606 and team 4,617 queries; about 5 s and 21 s each) and the validation scores of the 1,641 queries: minutes, no new data. **One thing to know first:** the chosen setting has no sampling (`feature_fraction`, bagging), and LightGBM's `random_state` only matters with sampling, so the 5 seeds will most likely give identical models and a spread of 0; if you want a real spread, the variation has to come from elsewhere (for instance resampled training queries or a changed fold), which is a different experiment. Item 10 (logs against metrics) needs: whole-fleet validation inputs for the 924 kept inputs, which are **not saved** (only scores are), so about 1.45 million rows x 924 inputs (5.3 GB as float32) must be rebuilt with the direct_daily kernel, four XGBoost model sets (8 issues each, frozen settings, `results/examiner_21q/train_X.npy` with its names is the training matrix) plus the out-of-fold isotonic fits of each variant, and a written split of the groups into logs and metrics (a proposal for you to confirm: logs = D3 system events, D3 events, performance events, driver errors, application crashes, driver and application change counts, DHCP; metrics = the 13 fleet-telemetry readings (CORE), network adapter, GPU, application performance, top processes, performance summary, disk health, battery health, Wi-Fi; presence flags, PC profile and ticket history are neither). Hours of compute and about 8 GB of disk: say "now run items 9 and 10".
- Item 6 scores the 530 alerts that a ticket follows, not every alert of the lists (reason and equivalence above).
- Item 4 has no retrained-ranker ablation (needs a refit).
- Item 11 uses a 40,000-PC sample per Saturday for the driver PC share; model shares use the whole fleet.
- The thesis text is not in the repository: where a number's table is not identified (item 8a "issue table"), I answered from the project's own tables.
