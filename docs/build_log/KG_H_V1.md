# KG_H_V1: GraphH, the history-only knowledge graph, and the graph results rerun on validation (step 21-L, 4 Nov 2026)

Company data only. No PC names, serials, user names, ticket numbers or ticket text in this file or in `reports/kg_final/`. Validation Saturdays 8, 15, 22, 29 Aug and 5 Sep 2026 (W32-W36); test weeks W37-W41 and live weeks W42-W43 were not read. No git, no tests, no gates, no `make audit`, no new pull. One process at a time, `nice -n 19`, one thread; free disk stayed at 17-18 GB (floor 14 GB). New files only: `GraphC`, the earlier contests and `docs/build_log/FROZEN...` of earlier steps were not edited.

## Decision

**Replace GraphC by GraphH in the frozen design for 22-W.** Reasons:

1. GraphH is the leak-free definition: on 8 Aug GraphC held 1,423 PC nodes with no past ticket (1,100 of them with their first ticket opening on or after that day), 8 hardware models and 14 teams with no past ticket; GraphH holds none. A live alert is always made on a graph that cannot contain a PC, team or model whose first ticket comes later, so GraphH is also the design that matches live use.
2. It costs nothing in accuracy. PageRank on its own barely changes (below). The refitted ranker moves by +1.0 [-0.4, +2.5] points (fix types) and -0.4 [-1.1, +0.4] (team) at hit@3, inside the intervals, and the graph's credit (ranker with minus without the PageRank input) stays above zero for both targets.
3. The thesis conclusions do not change. What changes is a handful of numbers (listed in the tables), none of them by more than about one point.

What GraphH does not show is a gain: the one new-minus-old interval that excludes 0 on hit measures is team hit@1 (+1.1 [+0.2, +1.9]), and team hit@3 moves the other way (-0.4); fix hit@3 +1.0 with an interval that includes 0. I read the differences as the effect of retraining a tree model on slightly different inputs, not as a benefit of the new graph. The ranker has one seed (0); a seed spread for the ranker was not measured.

## 1. Graph size on the five Saturdays

`reports/kg_final/graph_h_nodes_by_week.csv`, `graph_h_links_by_week.csv` (day, type, count; PC -> driver is its own row) and the same for GraphC: `graph_c_nodes_by_week.csv`, `graph_c_links_by_week.csv`. GraphC on 5 Sep reproduces the corrected values: 83,371 links without PC -> driver, 11,180 ticket -> model, 23,345 nodes.

**Nodes**

| node type | 8 Aug C / H | 15 Aug C / H | 22 Aug C / H | 29 Aug C / H | 5 Sep C / H |
|---|---|---|---|---|---|
| PC | 10,532 / 9,109 | 10,532 / 9,438 | 10,532 / 9,734 | 10,532 / 9,981 | 10,532 / 10,240 |
| hardware model | 143 / 135 | 143 / 136 | 143 / 137 | 143 / 138 | 143 / 142 |
| team | 205 / 191 | 205 / 194 | 205 / 198 | 205 / 202 | 205 / 205 |
| past ticket | 10,780 | 11,199 | 11,598 | 11,936 | 12,304 |
| driver, issue, fix type, reading family | 100, 8, 41, 12 | same | same | same | same |
| **total** | 21,821 / 20,376 | 22,240 / 21,128 | 22,639 / 21,828 | 22,977 / 22,418 | 23,345 / 23,052 |

**Links** (past-ticket links are identical in both graphs; only the links of PC nodes differ)

| link | 8 Aug C / H | 15 Aug C / H | 22 Aug C / H | 29 Aug C / H | 5 Sep C / H |
|---|---|---|---|---|---|
| PC -> past ticket (RAISED) | 10,780 | 11,199 | 11,598 | 11,936 | 12,304 |
| ticket -> issue (ABOUT) | 12,515 | 12,965 | 13,404 | 13,774 | 14,169 |
| ticket -> fix type (FIXED_BY) | 8,764 | 9,072 | 9,351 | 9,592 | 9,880 |
| ticket -> team (HANDLED_BY) | 10,780 | 11,199 | 11,598 | 11,936 | 12,304 |
| ticket -> hardware model (TICKET_MODEL) | 9,674 | 10,088 | 10,481 | 10,814 | 11,180 |
| issue -> reading family (SEEN_IN) | 12 | 12 | 12 | 12 | 12 |
| PC -> unusual family (UNUSUAL_IN) | 21,704 / 19,734 | 22,174 / 20,596 | 22,694 / 21,528 | 23,070 / 22,258 | 23,522 / 23,076 |
| total without PC -> driver | 74,229 / 72,259 | 76,709 / 75,131 | 79,138 / 77,972 | 81,134 / 80,322 | 83,371 / 82,925 |
| PC -> driver (HAS_INSTALLED) | 218,294 / 188,973 | 218,381 / 194,988 | 218,425 / 201,447 | 217,898 / 206,013 | 216,322 / 210,244 |
| total with PC -> driver | 292,523 / 261,232 | 295,090 / 270,119 | 297,563 / 279,419 | 299,032 / 286,335 | 299,693 / 293,169 |

**Date checks** (`graph_h_future_check.csv`): on every Saturday the latest resolved ticket node is before 00:00 of the day and the latest opened ticket node is before it too; GraphH has 0 PC nodes without a past ticket, 0 PC nodes whose first ticket opens on or after the day, 0 model nodes and 0 team nodes without a past ticket. The build asserts this (resolved and opened before d for every ticket node, the family state of every past ticket from a Saturday before d, every PC, model and team node justified by a past ticket, every edge endpoint in range). The assertion ran for every GraphH built (the 5 validation Saturdays for the sizes, and every training and validation Saturday used for scoring).

**Query-time PC** (`graph_h_query_counts.csv`): the scored PC is not a node, and is added for the query, for 3,790 of 4,543 training queries (83%) and 1,228 of 1,641 validation queries (75%). The query's hardware model is no node (no past ticket on it) for 31 training and 7 validation queries; its seed is then left out before the seeds are normalised (in GraphC that seed sat on an isolated node). 170 / 16 queries have no known hardware model in either graph.

**Exactness** (`graph_h_exactness_test.csv`): the added PC is done without rebuilding the graph (each query's walk uses the degrees of the graph plus its own PC). Against the graph built with that PC in as an ordinary node, the largest difference over the fix, team, ticket and issue blocks is 3.8e-10 for 6 added and 3 node PCs (stopping tolerance 1e-9).

## 2. Controls

| control | result |
|---|---|
| B1, B2, B3 recomputed in the GraphH world, training and validation queries, both targets | identical to the saved scores (largest difference 0); they do not use the graph |
| GraphC PageRank recomputed for 400 validation queries of 8 Aug, both targets | identical to the saved scores |
| ranker refitted on the GraphC PageRank inputs (same 9 inputs, settings, seed, 1 thread) | identical scores to the saved ranker (0 difference, same top 3 on all 1,641 queries): the refit adds no noise |
| ranker without the PageRank inputs (LTRNOPR) | no graph input; the saved scores are used |

PageRank itself changes little: largest score difference 0.0016 (fix types) and 0.0025 (team) on validation, against largest scores of 0.059 and 0.057; the top 3 changes for 1 of 1,641 validation queries (fix types) and 0 (team); on the training queries for 14 of 4,543 (fix types) and 4 (team). That is why "PageRank alone" is unchanged in every table below and why the ranker differences are small.

## 3. Old (GraphC) against new (GraphH)

New minus old, points or tickets, 95% interval over 1,000 PC resamples (seed of the earlier tables). Validation tickets: 970 with a fix type, 1,305 with a team (given the true issue). Files in `reports/kg_final/`.

### a. Table 4.5: right label in the top 3 by method (`table_4_5_given_true_issue.csv`, `table_4_5_new_minus_old.csv`)

| method | fix types, hit@3 | team, hit@3 |
|---|---|---|
| B1 issue popularity | 36.5 | 46.3 |
| B2 issue + hardware model | 50.3 | 70.6 |
| B3 own last label | 50.7 | 71.6 |
| PageRank, GraphC -> GraphH | 51.6 -> 51.6 (0.0 [0.0, 0.0]) | 72.5 -> 72.5 (0.0 [0.0, 0.0]) |
| ranker without PageRank | 50.8 | 71.1 |
| ranker, GraphC -> GraphH | 54.0 -> 55.1 (**+1.0 [-0.4, +2.5]**, +10 tickets) | 75.3 -> 74.9 (**-0.4 [-1.1, +0.4]**, -5 tickets) |

Other measures for the ranker, new minus old: hit@1 fix types -0.3 [-1.6, +0.8], team **+1.1 [+0.2, +1.9]**; MRR fix types +0.2 [-0.5, +0.8], team **+0.6 [+0.1, +1.1]**. B1, B2, B3 are unchanged (control above). Per issue values are in the CSV.

### b. Table 4.6: what the graph adds (`table_4_6_graph_credit_*.csv`)

I read "KG ablations" as the one graph ablation that exists for the final design: the ranker with and without the PageRank input (improve_v1 item 2). The link-type ablations of kg_v2 were run on the first graph (graph 1) and have no GraphC/GraphH counterpart, so they are not rerun.

Credit = ranker with PageRank minus ranker without (given the true issue, hit@3):

| target | GraphC | GraphH | new minus old |
|---|---|---|---|
| fix types | +3.2 [+1.1, +5.2] | +4.2 [+2.0, +6.3] | +1.0 [-0.4, +2.5] |
| team | +4.2 [+2.6, +5.7] | +3.8 [+2.3, +5.3] | -0.4 [-1.1, +0.4] |

End to end (validation tickets named in the top 3 by the model and the label in the ranker's top 3; direct A4 / mixed F3), tickets: ranker GraphC -> GraphH: fix types direct 407 -> 413 (+6 [-3, +16]), mixed 394 -> 397 (+3 [-5, +13]); team direct 679 -> 675 (-4 [-13, +4]), mixed 673 -> 668 (-5 [-14, +4]). Credit over the ranker without PageRank, fix types direct +20 [+5, +35] -> +26 [+11, +42], mixed +27 [+11, +44] -> +30 [+15, +46]; team direct +29 [+14, +44] -> +25 [+9, +40], mixed +26 [+11, +41] -> +21 [+7, +36]. Hours are in the CSV. PageRank alone: identical.

### c. Table 4.7: end to end on the 1% and 5% lists (`table_4_7_alert_lists.csv`, `_paired.csv`)

Tickets caught by the weekly fleet list whose label is in the ranker's top 3. Caught tickets (all with a label or not): direct 210 (1%), 338 (5%); mixed 188, 309.

| list | fix types, ranker GraphC -> GraphH | new minus old | team, ranker GraphC -> GraphH | new minus old |
|---|---|---|---|---|
| direct 1% | 137 -> 139 | +2 [-3, +8] | 200 -> 200 | 0 [0, 0] |
| direct 5% | 185 -> 189 | +4 [-1, +10] | 290 -> 289 | -1 [-5, +3] |
| mixed 1% | 121 -> 123 | +2 [-3, +8] | 176 -> 176 | 0 [0, 0] |
| mixed 5% | 166 -> 171 | +5 [-2, +12] | 269 -> 267 | -2 [-7, +3] |

PageRank alone: 0 difference on every list. Credit of the graph on the lists (GraphH ranker minus ranker without PageRank): fix types direct 1% +7 [0, +15], 5% +14 [+5, +24]; mixed 1% +4 [-1, +11], 5% +14 [+5, +25]; team direct 1% +2 [0, +5], 5% +6 [+1, +12]; mixed 1% +1 [0, +3], 5% +6 [+1, +12].

### d. Table 4.8: ranker at alert time against triage with opening text (`table_4_8_ranker_at_alert_time.csv`)

| | fix types | team |
|---|---|---|
| hit@1, GraphC -> GraphH | 34.5 -> 34.2 (-0.3 [-1.6, +0.8]) | 55.9 -> 56.9 (+1.1 [+0.2, +1.9]) |
| hit@3 | 54.0 -> 55.1 (+1.0 [-0.4, +2.5]) | 75.3 -> 74.9 (-0.4 [-1.1, +0.4]) |
| routed right first time (tickets) | 335 -> 332 (-3 [-15, +8]) of 970 | 729 -> 743 (+14 [+3, +26]) of 1,305 |
| hours of those tickets | 8,555 -> 8,179 (-376 [-1,032, +24]) of 36,008 | 22,359 -> 22,637 (+278 [-774, +1,675]) of 47,056 |

The old column reproduces the published numbers (55.9% team first, 75.3% team top 3, 54.0% fix top 3; 729 / 22,359 and 335 / 8,555 routed right first time). The triage rows do not use the graph and were not rerun; quoted from `IMPROVE_V2.md` (8-issue tickets): team hit@1 / hit@3 78.4 / 88.4 (TF-IDF text model) and 82.8 / 91.9 (stack); fix types 59.6 / 81.0 and 60.1 / 82.0. The gap to the GraphH ranker is about 21-26 points at team hit@1 and 25-26 at fix-type hit@1 (not a paired test; the triage per-ticket flags were not rerun), far beyond anything GraphH changes.

### e. Table 4.14: where the fix accuracy comes from (`table_4_14_where_the_accuracy_comes_from.csv`)

I read this as the ladder of methods, each step paired with its interval (fix types, hit@3, points, GraphH):

| step | fix types | team |
|---|---|---|
| B1 -> B2 (add the hardware model) | +13.8 [+10.4, +17.2] | +24.3 [+21.4, +27.0] |
| B2 -> B3 (add the PC's own last label) | +0.4 [-1.2, +2.2] | +1.0 [-0.1, +2.2] |
| B2 -> PageRank alone | +1.3 [-1.4, +4.2] | +1.9 [-0.2, +3.9] |
| B2 -> ranker without the graph | +0.5 [-1.4, +2.6] | +0.5 [-1.1, +2.2] |
| ranker without -> with the graph, GraphC | +3.2 [+1.1, +5.2] | +4.2 [+2.6, +5.7] |
| ranker without -> with the graph, **GraphH** | **+4.2 [+2.0, +6.3]** | **+3.8 [+2.3, +5.3]** |
| B3 -> ranker with the graph, GraphC | +3.3 [+1.0, +5.5] | +3.8 [+2.0, +5.4] |
| B3 -> ranker with the graph, **GraphH** | **+4.3 [+2.0, +6.7]** | **+3.4 [+1.7, +5.0]** |

The reading is unchanged: the hardware model does most of the work; the graph adds a few points on top of the counting methods.

### f. Table 4.15 and Figure 4.8 data: by history group (`table_4_15_by_history_group.csv`, `_paired.csv`, `figure_4_8_data.csv`)

Right label in the top 3, tickets (percent). A = past ticket about the same issue, B = past tickets but none about this issue, C = no past ticket (as in `HISTORY_SPLIT_V1.md`; the GraphC columns reproduce it).

| target, group | tickets | B3 | PageRank (C = H) | ranker without graph | ranker GraphC | ranker GraphH | GraphH minus GraphC (points) |
|---|---|---|---|---|---|---|---|
| fix A | 218 | 148 (67.9) | 148 (67.9) | 152 (69.7) | 150 (68.8) | 153 (70.2) | +1.4 [-1.1, +4.3] |
| fix B | 51 | 27 (52.9) | 22 (43.1) | 22 (43.1) | 27 (52.9) | 27 (52.9) | 0.0 [-7.3, +7.3] |
| fix C | 701 | 317 (45.2) | 331 (47.2) | 319 (45.5) | 347 (49.5) | 354 (50.5) | +1.0 [-0.7, +2.5] |
| fix all | 970 | 492 (50.7) | 501 (51.6) | 493 (50.8) | 524 (54.0) | 534 (55.1) | +1.0 [-0.4, +2.5] |
| team A | 241 | 233 (96.7) | 231 (95.9) | 233 (96.7) | 235 (97.5) | 235 (97.5) | 0.0 [0.0, 0.0] |
| team B | 71 | 43 (60.6) | 59 (83.1) | 40 (56.3) | 58 (81.7) | 58 (81.7) | 0.0 [0.0, 0.0] |
| team C | 993 | 658 (66.3) | 656 (66.1) | 655 (66.0) | 690 (69.5) | 685 (69.0) | -0.5 [-1.5, +0.5] |
| team all | 1,305 | 934 (71.6) | 946 (72.5) | 928 (71.1) | 983 (75.3) | 978 (74.9) | -0.4 [-1.1, +0.4] |

Credit of the graph (ranker with minus without), GraphC -> GraphH: fix A -0.9 -> +0.5, B +9.8 [0.0, +20.8] -> +9.8 [-2.4, +21.3] (51 tickets), C +4.0 [+1.5, +6.4] -> +5.0 [+2.3, +7.4]; team A +0.8 -> +0.8, B +25.4 [+15.2, +36.7] -> +25.4 [+15.2, +36.7], C +3.5 [+1.6, +5.3] -> +3.0 [+1.2, +4.8]. Group B and the other small cells: B has 51 and 71 tickets. B4 (text neighbours) is in the CSV, graph-free.

### g. Worked example (29 Aug, Driver reinstall, hardware model A, right fix FT25) (`worked_example_graph_h.csv`, `worked_example_graph_h_matching_queries.csv`)

The query of `KG_FACTS_V1.md` section 8 is one of 3 validation queries with the same counts and scores (model A has 231 past Driver reinstall tickets, 125 with FT25; no own ticket; PageRank share of FT25 0.282; ranker 2.38 for FT25, 1.92 for FT15, 0.07 third); 36 validation queries on 29 Aug match 231 / 125, and 13 of them share the ranker score 2.38. In all three the scored PC is **not a node of GraphH** (no past ticket), so it is added for the query; model A is a node (231 tickets).

| signal | GraphC | GraphH |
|---|---|---|
| B1 share / rank of FT25 | 0.088 / 2 | same |
| B2 count / rank | 125 of 231 (0.541) / 1 | same |
| B3 | no own ticket: falls back to B2 | same |
| PageRank share of FT25 / rank | 0.282 / 1 (FT15 0.217 second) | 0.282 / 1 (top 3 FT25, FT15, FT23 as before) |
| ranker final score FT25 / second / third | 2.38 / 1.92 (FT15) / 0.07 | 2.52 / 1.96 (FT15) / 0.18 |
| ranker rank of FT25 | 1 | 1 |

The path is the same (PC -> hardware model -> 231 past Driver reinstall tickets -> 125 with FT25 -> FT25); the right fix stays first.

## Assumptions and limits

* Table numbers are the owner's thesis numbers; the repo has no definition of them. 4.5 = hit@k by method (`kg_a_given_true_issue`), 4.6 = graph credit (`improve_v1` graph credit), 4.7 = alert-list tables (`kg_c_alert_lists`), 4.8 = ranker rows of `IMPROVE_V2.md` section 4, 4.14 = the ladder above (my reading; if it is another table, `table_e` in `kgh_eval.py` is the place to change), 4.15 / Figure 4.8 = `HISTORY_SPLIT_V1.md`.
* PageRank settings (restart 0.5, half-life 90, own-ticket weight 5, model weight 3) and ranker settings were chosen under GraphC and kept; a GraphH-specific search was not made. The ranker has one seed. The 5-fold training-week counts were not recomputed for GraphH.
* A hardware model that is no node cannot be seeded; its seed is left out (38 of 6,184 queries).
* The earlier script `KG_GRAPH_WEEKS_V1_scripts/graph_final_by_week.py` still expects 83,372 and 11,181 for 5 Sep and stops; the corrected values (83,371 / 11,180) are reproduced by `h1_sizes.py`. The old script and its tables were not edited.

## Files

`reports/kg_final/`: `graph_h_nodes_by_week.csv`, `graph_h_links_by_week.csv`, `graph_c_nodes_by_week.csv`, `graph_c_links_by_week.csv`, `graph_h_future_check.csv`, `graph_h_exactness_test.csv`, `graph_h_query_counts.csv`, `graph_h_ranker_control.csv`, `graph_c_control.csv`, `graph_free_methods_unchanged.csv`, `table_4_5_*.csv`, `table_4_6_*.csv`, `table_4_7_*.csv`, `table_4_8_ranker_at_alert_time.csv`, `table_4_14_where_the_accuracy_comes_from.csv`, `table_4_15_*.csv`, `figure_4_8_data.csv`, `worked_example_*.csv`.
Code: `src/ew/compare_v1/kgh.py` (GraphH, WorldH), `src/ew/compare_v1/kgh_eval.py`; scripts `docs/build_log/KG_H_V1_scripts/h1_sizes.py`, `h2_run.py`, `h3_query_counts.py`. Scores: `results/kgh_v1/scores/` (PRH, LTRH, recomputed B1-B3; 25 MB). Run log: `results/runs/logs/kgh_v1.log`. Frozen setup line: `FROZEN_SETUP_KG_H_V1.md`.
