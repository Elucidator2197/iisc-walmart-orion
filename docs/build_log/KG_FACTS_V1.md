# KG_FACTS_V1: knowledge graph and vector store facts for the thesis (step 21-K)

Written 4 Nov 2026. Read-only: no model was trained, scored or clustered, no embedding was made, no graph was rebuilt, no pull, no git, no tests, no gate, no `make audit`. One process at a time, `nice -n 19`; free disk stayed above 14 GB. 21-W and 21-P were not touched. Test weeks W37-W41 were not read: every file used holds tickets resolved before 7 Sep 2026 and the validation Saturdays 8 Aug to 5 Sep (W32-W36). Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file. Fix-type labels are the dictionary words already published in `KG_V2.md`.

**What is saved and what is not.** The graphs are built in memory for each Saturday and were never written to disk. What is saved: the size tables of the first graph (`reports/kg_v1/graph_*_by_type*.csv`, `reports/kg_v2/ablation_graph_size.csv`), the ticket table, the fix-type assignments and centroids, the vector index, the scores of every method for the validation queries (`results/compare_v1/kg/scores/`), the tuning records (`results/compare_v1/store/kg/`, `reports/compare_v1/`) and the build logs. So:

- **Graph sizes** are the saved W36 numbers (type-level sizes were saved for W36 only; for W34 only the totals: 24,450 nodes, 1,145,235 links in the first graph). Where a number for the final graph (the step-21 redesign) was not saved, it is derived by counting the saved ticket table and the saved fix-type assignments (no graph is rebuilt) and marked "derived". Not derivable: the PC-to-driver and the exact link counts that need the feature store; marked "not saved".
- The run logs of `results/runs/logs` are gone; build time is from the saved tables, memory use was never recorded.

Two graph designs exist. **Graph 1** (kg_v1, kg_v2; 10 link types; used in the ablations). **Graph 2** (compare_v1, "redesigned"; 8 link types; used by the PageRank signal of the ranker). The learned ranker (graph 2's PageRank plus three counting signals) is the best method of step 21.

## 1. Graph size on a validation Saturday

Saturday used: **W36 (5 Sep 2026)**, the last validation Saturday, because type-level sizes were saved only for it. Every ticket in it was resolved before that day.

### Nodes

| node type | graph 1 (kg_v1 / kg_v2) | graph 2 (final design) | note |
|---|---|---|---|
| PC | 10,532 | 10,532 | every PC with at least one ticket of the 8 issues opened before 7 Sep (10,240 of them have a past ticket on this Saturday) |
| hardware model | 143 | 143 | |
| driver | 200 (100 applications + 100 drivers) | 100 (drivers only) | the 100 most common of the fleet |
| past ticket | 12,304 | 12,304 | tickets of the 8 issues resolved before the day |
| issue | 8 | 8 | |
| fix type | 11 resolution classes (kg_v1) / 50 fix types (kg_v2) | 41 (9 generic types dropped) | |
| team | 205 | 205 | assignment groups |
| reading family | 12 | 12 | |
| incident group | 1,741 | none | dropped in graph 2 |
| **total** | 25,156 (classes) / 25,195 (fix types) | 23,345 (derived: sum of the above) | |

### Links

| link | graph 1, W36 (saved) | graph 2, W36 | graph 2, W34 (derived) |
|---|---|---|---|
| PC -> hardware model (IS_MODEL) | 9,515 | dropped (the model is reached through its tickets and as a seed) | |
| PC -> driver (HAS_INSTALLED) | 951,723 (applications and drivers together; split not saved) | drivers only; **not saved** | |
| PC -> past ticket (RAISED) | 12,304 | 12,304 | 11,598 |
| PC -> unusual family (UNUSUAL_IN) | 23,522 | 23,522 (same construction; not saved separately) | |
| ticket -> issue (ABOUT) | 14,169 | 14,169 | 13,404 |
| ticket -> fix type (FIXED_BY) | 7,370 (11 classes) / 11,997 (50 types) | 9,880 (41 types; derived) | 9,351 |
| ticket -> team (HANDLED_BY) | 12,304 | 12,304 | 11,598 |
| ticket -> hardware model (TICKET_MODEL) | none | 11,181 (derived) | 10,482 |
| issue -> reading family (SEEN_IN) | 12 | 12 | |
| ticket -> incident group (IN_GROUP) | 11,596 | none | |
| ticket -> similar older ticket (SIMILAR_TO) | 105,706 | none | |
| **total** | 1,148,221 (classes) / 1,152,848 (50 types) | 83,372 without PC -> driver (derived) | |

The 50-type total and the FIXED_BY count agree with the saved ablation sizes (1,152,848 less the other nine types = 11,997). A ticket has no fix-type link when it has no close note (2.5%), or, in graph 2, when its type is one of the 9 generic ones. Tickets per PC: a ticket sits on one PC, so 12,304 RAISED links over 10,532 PC nodes.

### Links per PC (W36)

| link | average per PC node | median | note |
|---|---|---|---|
| PC -> hardware model | 0.90 | 1 | 9,515 of 10,532 PCs have a known model |
| PC -> driver | 90.4 for the 200 applications and drivers together (graph 1) | not saved | |
| PC -> past ticket | 1.17 (1.20 among the 10,240 PCs with one) | 1 (max 71) | 292 PCs (2.8%) have none yet |
| PC -> unusual family | 2.23 | not saved | at most 2 now plus at most 2 per past ticket |
| all links of a PC (graph 1) | 94.7 | not saved | |

### Alerted PCs with at least one past ticket

Past ticket = a ticket of the 8 issues resolved before that Saturday (the ticket files start at W05, late January 2026). The weekly fleet list was rebuilt from the saved weekly scores of the direct model (top 1% and top 5% of the PCs of each of the 5 Saturdays by their highest issue score): the alert counts equal the saved totals (14,460 and 72,305), but which PC is in or out at the edge may differ from the stored list, so treat these as close, not exact.

| list | alerts (5 Saturdays) | with at least one past ticket | share | W36 only | average past tickets per alerted PC (W36) |
|---|---|---|---|---|---|
| top 1% | 14,460 | 7,951 | 55.0% | 56.4% | 0.86 (median 1) |
| top 5% | 72,305 | 17,829 | 24.7% | 25.4% | 0.34 (median 0) |
| whole fleet (about 289,000 PCs) | | | 2.2% to 2.4% | 2.4% | |

So for 45% of the 1% alerts and 75% of the 5% alerts the PC has no past ticket: the answer then rests on the issue, the hardware model and the unusual families only. The evaluation asks the graph only for alerts that caught a ticket, so those PCs are always nodes of the graph; a live alert on a PC that never had a ticket would need a PC node added.

## 2. How the graph is built

**Source of each node and link** (table and file names only):

| item | source |
|---|---|
| PC, past ticket, issue flags (ABOUT) | population file `population/P.parquet` of `issue_b_refresh`, matched to the weekly ticket files `2026-W05` to `2026-W36` of the ticket store; saved as `results/kg_v1/tickets/tickets.parquet` |
| hardware model (IS_MODEL, TICKET_MODEL) | `pcs.parquet` of the fleet store, column `model` |
| driver nodes and PC -> driver | the 100 most common drivers (`drivers_top_names`); presence in the week before the day from `drivers_presence` (`backfill_vpn1_tables` up to W30, `incoming/fleet_names` from W31); graph 1 adds `apps_presence` of `backfill_vpn2_tables` |
| ticket -> fix type | `results/kg_v2/fixtypes/assignments.parquet` (made from the `close_notes` field of the ticket files) |
| ticket -> team | field `assignment_group` of the ticket files |
| reading family, PC -> unusual family | the 12 families of `configs/mixed_families.yaml`; the PC's family scores of the mixed_v2 contest (`trigger_scores`); percentile table `family_percentile_table.npy` |
| issue -> family (SEEN_IN) | the issue-to-family map in `configs/mixed_families.yaml` (12 pairs) |
| vector links, groups (graph 1 only) | `results/kg_v1/vectors`, `results/kg_v1/groups` |

**Time rule.** A graph for alert day d holds only tickets with a resolved time before 00:00 of d. `fit` refuses a graph whose latest ticket is on or after the day. Date test (saved): 0 tickets on or after the day in any of the 15 graph checks; the latest ticket is 0.02 to 0.08 days before the day; adding the next 7 days changes the top-3 labels of 2 to 64 of 97 to 150 sampled queries, so the test would catch a leak.

**Unusual family links.** No threshold. For a PC and a day, the 12 family scores are turned into percentiles against the fleet (a table of 1,001 quantile points per family) and the PC is linked to the **2 families with the highest percentile**. The second link is left out when its score is missing; a PC with no score gets none. The same two-family rule is applied to the Saturday of each past ticket (family scores exist from 25 May on).

**Link weights.** All links are walked in both directions. A link that belongs to a past ticket (RAISED, ABOUT, FIXED_BY, HANDLED_BY, TICKET_MODEL, UNUSUAL_IN at a past ticket) has weight 0.5 to the power (age in days / half-life), age = day minus the ticket's resolved time. Half-life 90 days (30 days or none were tried in the step-21 search). All other links weigh 1 (PC -> driver, PC -> unusual family on the day, SEEN_IN). In graph 1, SIMILAR_TO weighs cosine times the recency of its newer ticket; its links connect a ticket to up to 10 older tickets with cosine at least 0.6.

**Build time and memory.** Assembling the matrices of one Saturday takes 0.055 s (graph 1, classes) to 0.072 s (graph 1, 50 types) on average (saved, mean of 5 graphs); preparing the inputs and the five Saturdays took 20 s in all (`KG_V2.md`, section 8). Graph 2 leaves out the 105,706 SIMILAR_TO and 11,596 IN_GROUP links, the application part of the PC -> software links and the PC -> model link, so it is smaller; its own build time was not saved (its whole PageRank run is in section 3). **Memory use was not recorded.**

## 3. Personalised PageRank settings

| setting | graph 1 (G1 of kg_v1 / kg_v2) | graph 2 (step 21, chosen on the training weeks) |
|---|---|---|
| restart (teleport) probability | 0.3 | **0.5** (grid 0.15, 0.3, 0.5) |
| iterations / tolerance | power iteration, at most 100, stop when the largest change is under 1e-9 | same |
| weighted links | yes (recency 0.5^(age/90), cosine for SIMILAR_TO) | yes (half-life **90**; grid none, 30, 90) |
| seeds | PC, hardware model, issue, 2 unusual families, equal weight | PC 1, issue 1, each of 2 families 1, hardware model **3**, the PC's own past tickets about the issue **5** in total (all its past tickets when it has none about the issue); weights normalised to 1 |
| same setting for fix types and team | | yes (setting 0 won both targets) |

**Reading the score.** The score of a fix-type node (or team node, for the team target) is its PageRank probability at the end of the walk. Labels are ranked by that probability, highest first (ties keep label order), and the top 3 are the answer. For the ranker, the scores of the 41 fix types are turned into a share (sum 1) and a rank.

**Run time per alert.** Graph 2, chosen setting: 62.0 s for 6,184 queries (4,543 training + 1,641 validation) for fix types, which includes building the daily graphs and looking up drivers and families = about 10 ms per query; team 24.1 s for the same queries (graphs already built) = about 4 ms. Queries run in batches of 400 at once. Graph 1: 29.2 s for the 1,641 validation queries (18 ms) with fix types; leaving out the PC -> driver links makes graph 1 three to six times faster.

## 4. The ranker (learned, LightGBM LambdaRank)

**One query** = a PC, an issue and a Saturday. **One row per candidate label** (41 fix types, or 205 teams). **Label** = 1 for the label of the ticket that followed, 0 for the others.

**The four signals** (all read only tickets resolved before the Saturday):

| signal | as computed |
|---|---|
| B1, issue popularity | share of each label among the past tickets about the issue |
| B2, issue + hardware model | the same share among the past tickets about the issue on the PC's hardware model, when the model has at least 5 tickets with a known label (chosen; grid 5, 10, 20), else B1's counts |
| B3, the PC's own last label | flag = 1 for the label of the PC's most recently resolved ticket about the issue (any age; look-back of 90 days was the alternative); when the PC has none, B3 equals B2 |
| PageRank | the share of the label's PageRank score among the labels (graph 2) |

The nine model inputs per row: B1 share, B2 share, B3 flag, PageRank share, ranks of B1, B2 and PageRank among the labels, the issue number, and the number of B3 flags in the query.

**LambdaRank settings.** LightGBM `LGBMRanker`, objective `lambdarank`, 200 trees, seed 0.

| | fix types | team |
|---|---|---|
| leaves | 15 | 31 |
| learning rate | 0.05 | 0.05 |
| minimum rows per leaf | 20 | 50 |
| metric | NDCG@3 (the LightGBM default for lambdarank, `eval_at` 3); no validation set was given, so it did not stop training |

All other settings are LightGBM defaults. The setting was chosen among 8 by 5-fold cross-validation by week on the training weeks (W22-W31, folds of two weeks) with the most tickets whose right label is in the top 3.

**Training data.** Training-week tickets with a label, first issue, the alert Saturday of their window: **3,606 queries for fix types** (groups of 41 rows = 147,846 rows) and **4,617 queries for team** (groups of 205 rows = 946,485 rows). A query shared by two tickets counts twice. In each cross-validation fold the ranker is fitted on the other four folds; the final fit uses all of them. Validation: 970 tickets with a fix type, 1,305 with a team. Result (given the true issue, hit@3): ranker 54.0% / 75.3%, B3 50.7% / 71.6%, graph-2 PageRank 51.6% / 72.5%, issue popularity 36.5% / 46.3%. Time of the chosen setting, 5 cross-validation fits plus the final fit: 4.5 s (fix types) and 14.5 s (team).

## 5. Fix types from close notes

| step | what was done |
|---|---|
| text | the `close_notes` field only; empty, blank and "nan" values dropped, spaces collapsed, at least 3 characters; 12,025 of the 12,332 tickets of the 8 issues resolved before 7 Sep (97.5%) have one |
| embedding | `all-MiniLM-L6-v2`, 384 numbers, up to 256 tokens, vectors of length 1, local CPU; 31 s for the 12,025 notes |
| clustering set | 4,359 notes of tickets opened W22-W31 and resolved before 8 Aug (the first validation Saturday), so no later note shapes a type |
| method | agglomerative clustering (scikit-learn), not k-means and not HDBSCAN (neither was tried). Grid: linkage average, complete or Ward, 20, 30 or 50 types |
| how 50 was chosen | 5-fold cross-validation by week: fit on eight weeks, held-out tickets join the nearest centre by cosine; score = adjusted mutual information with the 11 resolution classes of kg_v1 (known classes only). A choice must be readable (80% of types with 20+ training tickets, no type above 25%); among readable choices the fewest types within 0.005 of the best score. **Ward, 50 types** (score 0.340, the edge of the grid; 0.330 at 30, 0.318 at 20). Average linkage, the earlier choice, put 87% of tickets into one type at 20 types and fails the rule |
| every other ticket | joins its nearest centre by cosine (FAISS exact search over the 50 centres) |
| names | 5 most distinctive dictionary words per type (TF-IDF over the types; words of 3+ letters found in at least 20 training notes; first names and four place or brand words removed); no name for a type with fewer than 5 training tickets |
| share given a type | 12,025 of 12,332 tickets (97.5%); after dropping the 9 generic types (2,120 tickets, 17.6% of typed tickets) 9,905 tickets (80.3%) keep a usable fix type |

Another representation tried later (improve_v1, S7, not adopted): with mpnet the score is 0.352, with TF-IDF 0.372; the better hit rate of TF-IDF comes partly from a larger biggest type.

**The 15 largest fix types** (tickets with a note, resolved before 7 Sep; the label is the type's distinctive words; * = one of the 9 generic types dropped from graph 2 and the ranker):

| rank | type | label | tickets |
|---|---|---|---|
| 1 | FT01 * | resolved | 711 |
| 2 | FT06 | problem related resolved | 620 |
| 3 | FT02 | para local | 536 |
| 4 | FT04 | chrome browser task ended cache | 486 |
| 5 | FT07 * | serial battery positive opinion negative | 474 |
| 6 | FT08 | keyboard battery boot booted class | 454 |
| 7 | FT12 | duplicate recovery said chat confirmation | 434 |
| 8 | FT10 | increase storage disk virtual free | 404 |
| 9 | FT03 | slack browser license search access | 401 |
| 10 | FT16 | unnecessary cleanup disk performance clean | 387 |
| 11 | FT11 | mouse group stable sent additional | 380 |
| 12 | FT05 | module training additional service cleanup | 365 |
| 13 | FT13 | booting charger button press charging | 340 |
| 14 | FT14 | outlined password connect step login | 313 |
| 15 | FT17 * | caller closed | 307 |

Three of the 15 are closing phrases or survey templates (FT01, FT07, FT17); FT02 is a Spanish-language type. A type is an outcome label read from the note, not a verified fix.

## 6. Vector store

| | FAISS | Qdrant (local embedded) |
|---|---|---|
| index | `IndexFlatIP` (exact; inner product on vectors of length 1 = cosine) | local collection, exact scan, cosine |
| vectors | 101,047 tickets (all tickets of the population resolved before 7 Sep), 384 numbers | same 101,047 |
| build time | 4.2 s | 134.2 s |
| query time, 1,000 queries, top 10 | 0.09 s | 35.9 s |
| size on disk | 155.2 MB | 418.4 MB |

The vectors come from one embedding run: 671 s for 101,047 tickets (short description + description + close notes; the text is read in memory and never written). **Top-10 agreement** (100 test queries): same set for 95, same order for 92; the 5 that differ differ only by exact ties between identical tickets (equal scores, different ids); largest cosine difference 6.6e-07. With a "resolved before the day" filter the same set for 98 of 100. FAISS must run with one thread in a process that also holds torch or numba. Only FAISS was used from kg_v2 on (Qdrant stays a plug-in). In the fix-type step FAISS holds just the 50 centres.

## 7. Graph ablations already measured (not re-run)

**Hit@3 = the right label is among the graph's top 3, given the true issue** (validation W32-W36; paired change with 95% interval; * = interval excludes 0).

| graph 1 with one link type removed | right fix type in top 3 (1,278 tickets; full graph 45.9%) | right resolution class in top 3 (731; full 62.4%) |
|---|---|---|
| PC -> driver (HAS_INSTALLED) | +0.2 [-1.5, +2.3] (hit@1 +5.8 *) | +1.6 [-0.4, +3.7] |
| unusual family (UNUSUAL_IN) | **-6.2 [-7.9, -4.5] *** (hit@1 -4.1 *) | -0.7 [-2.8, +1.5] |
| similar ticket (SIMILAR_TO, the vector links) | -0.1 [-0.7, +0.5] | +0.3 [-0.8, +1.2] |
| PC -> model (IS_MODEL) | -0.1 [-0.5, +0.3] | +0.1 [-0.6, +0.9] |
| ticket -> team (HANDLED_BY) | 0.0 [0.0, 0.0] | 0.0 [-0.5, +0.6] |
| incident group (IN_GROUP) | +0.1 [-0.2, +0.4] | 0.0 [0.0, 0.0] |

Per issue, removing PC -> driver costs Driver reinstall 17 points at hit@3 (-17 [-24, -10]) and helps Disk and Slow; removing unusual family costs Driver reinstall 19 points. **The team was not ablated** (the ablation was run for the classes and the fix types); the team result for the methods below is in the second table.

**Other graph choices measured:**

| method (given the true issue, hit@3) | fix types | team | resolution classes |
|---|---|---|---|
| graph-1 PageRank (G1) | 45.9% | 53.7% | 62.4% |
| PageRank seeded with SHAP reasons (G2: the 2 families with the largest SHAP push of the alert) | 45.9% (same) | 53.8% (+0.1) | 62.4% (same) |
| node2vec (G3: 64 numbers, 10 walks of 20 steps per node, p = q = 1; cosine to PC + issue) | 31.4% (-14.6) | 16.2% (-37.5) | 42.1% (-20.2) |
| text nearest neighbours (B4: vote of the 5 nearest past tickets, FAISS) | 40.1% (-5.8) | 62.7% (+9.0) | 59.9% (-2.5) |
| issue popularity (B1) | 41.1% | 46.3% | 58.3% |
| issue + hardware model (B2) | 50.0% | 69.6% | 69.1% |

G2 changes the top 3 of only 2 to 37 of 1,641 queries; node2vec is the worst on every target and is not repeatable bit for bit. Step 21 (graph 2, validation, 970 / 1,305 tickets): PageRank minus the PC's own last label (B3): **-2 [-20, +16] tickets with the right fix type, -4 [-22, +13] with the right team** in the top 3, so the graph alone does not beat B3. The ranker without the PageRank signal (improve_v1, item 2) shows what the graph adds as an input: hit@3 fix type 50.8% without, 54.0% with (+3.2 [+1.1, +5.2]); team 71.1% without, 75.3% with (+4.2 [+2.6, +5.7]); end to end with the direct model +20 tickets [+5, +35] (fix type) and +29 [+14, +44] (team). Hit@1 for fix types does not move (+0.1).

## 8. One worked example (validation week W35, masked)

A validation ticket: its PC was on the weekly fleet list at 1% of the direct model on the Saturday (list rebuilt from the saved scores, section 1), the alert named the issue **Driver reinstall** first, and the ticket was opened within the next 7 days. The graph-2 ranker put the right fix type first.

**Strongest path, node types and generic labels:**

PC -> hardware model (Model A) -> 231 past Driver reinstall tickets on Model A (resolved before that Saturday, all with a usable fix type) -> 125 of them with fix type FT25 ("live caption learn language voice") -> fix type FT25

The PC itself had no past ticket about this issue (own-last signal off), so the path runs through its model. Issue-wide, FT25 is only 129 of 1,459 (8.8%) of the past Driver reinstall tickets; on Model A it is 125 of 231 (54%). The model changes the answer.

| signal | score of the right fix (FT25) | rank among the 41 fix types |
|---|---|---|
| B1, issue popularity | 0.088 (the issue's most common type FT06 has 0.276) | 2 |
| B2, issue + hardware model | 0.541 | 1 |
| B3, own last label | no own ticket: flag 0, falls back to B2 | 1 |
| PageRank | share 0.282 (second FT15 0.217) | 1 |
| **ranker, final score** | **2.38** (second FT15 1.92, third 0.07) | **1** |

**Reading.** The right fix is first in the final ranking, and also first in B2 and in PageRank on its own. This example was picked as one clear case of the 41 validation (ticket, issue) pairs with the ranker right, B1 wrong, the issue named first and the PC on the 1% list; it shows how the path works, not a typical gain. Over the whole validation set the hardware-model counts (B2) do most of the work and the graph adds a few points (section 7). The contribution of the PC's drivers and unusual families to this particular PageRank score was not saved.

## Skipped because it is not saved

- Per-type link counts of graph 1 for W34 (only the totals 24,450 nodes and 1,145,235 links), and PC -> driver, UNUSUAL_IN and SIMILAR_TO counts of graph 2.
- Median PC -> driver and PC -> unusual family links per PC.
- Memory use of any graph build; build time of graph 2 on its own.
- A team ablation of the link types.
- The exact weekly alert lists (rebuilt approximately from the saved scores, section 1).
