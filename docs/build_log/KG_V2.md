# KG_V2: improve and compare the knowledge graph (build log)

Written 31 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/kg_v2/` or in the run index (fix-type labels are dictionary words only; four place or brand words found in a first reading were excluded; types of fewer than 5 training tickets have no label; team names are not listed). Test weeks W37-W41 and live weeks W42-W43 were never scored; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls; one package, `gensim` 4.4.0, was installed for node2vec; one heavy process at a time; free disk never under 29 GB (floor 20 GB). The close-notes text is read in memory by the embedder and the word labels and is never written anywhere; I did not open, list, count or copy anything in `.secrets/`.

Companions: `KG_V1.md`, `EXPLAIN_V1.md`, `DIRECT_V1.md`, `DIRECT_DAILY_V1.md`, `MIXED_V2.md`, `ALGORITHMS.md/.csv` (rows "... (kg_v2)"), `reports/kg_v2/*.csv` and `tables.md` (every table), `configs/contests/kg_v2.yaml`, `configs/experiments/kg_v2_{direct,mixed}_{B1,B2,B3,B4,G1,G2,G3}.yaml` (13), `configs/algorithms.yaml` (parts `grouper.agglomerative_k`, `kg.popularity`, `popularity_model`, `own_last`, `vote_knn`, `pagerank_g1`, `pagerank_shap`, `node2vec`), `results/runs/index.csv` (13 new rows), `results/kg_v2/` (fix-type assignments and labels, scores, queries).

Setup as step 19: frame_v3b, train W22-W31, validation W32-W36; weekly Saturday fleet list; direct = XGBoost A4, mixed = mixed_v2 F3 Saturday list without triggers; a graph or method sees only tickets resolved before the alert day. FAISS is the only vector store run (Qdrant stays a plug-in, not run). Hours = resolved minus opened, summed, no cap. Intervals: 95%, 1,000 resamples of PCs; paired for every difference.

## 1. Answer in short

- **Fix types (step 1).** The close notes of the 12,025 of 12,332 tickets of the 8 issues (97.5%) were embedded (MiniLM) and clustered. On the training weeks the choice is **50 types, Ward linkage on the unit vectors** (held-out adjusted mutual information with step 19's 11 classes 0.340; the step-19 linkage, average, gives one giant type and 26 types of under 5 tickets at 50 clusters, AMI 0.22, and fails the readability rule). 48 of the 50 types have 20 or more training tickets, 40 have a 5-word label; the largest type (the generic "resolved") holds 9.8% of the training tickets. 4,634 of step 19's 4,941 "Unresolved / other" tickets (93.8%) get a type, 3,873 of them with cosine 0.5 or more; but 15% of them fall into the generic type "resolved" and 11% into a Spanish-language "local / para" type, so many of these are still not informative.
- **Second target, the support team (step 2).** 205 teams, 100% filled. The three largest teams of an issue hold 33% (Slow) to 78% (Disk) of its tickets (36% over all). **The ticket store has no reassignment count and no team history**, so tickets that passed through 2+ teams cannot be counted; four weak proxies for a hand-over (more than one assignee 2.3% of tickets, a hand-over word in the work notes 2.0%, reopened 2.1%, resolver is not the assignee 7.9%) show tickets with a median of 117-215 hours against 2 hours without: about 7% of the 1.3 million hours sit in the 2.3% of tickets with a second assignee (6% to 8% for each proxy).
- **Methods (the headline).** **A hardware-model baseline beats the graph.** Given the true issue, hit@3 of the best method against issue popularity (B1) and against PageRank (G1): classes **B2 69.1%** against B1 58.3% and G1 62.4%; fix types **B3 51.0%** against 41.1% and 45.9%; team **B3 71.6%** against 46.3% and 53.7% (hit@1: 53.3% against 24.2% and 25.0%). B2 (issue + hardware model) and B3 (the PC's own last label, then B2) are within about 2 points of each other (B3 minus B2: classes -0.1, fix types +1.0, team +2.0 points at hit@3). PageRank (G1) is better than B1 by +4.1 (classes), +4.9 (fix types) and +7.4 (team) points at hit@3, as in step 19 (62.4% against 58.3%; step 19: 62.0 and 58.2), but worse than B2 and B3 everywhere. The SHAP seeds (G2) change the top 3 of 2 to 37 of 1,641 queries and no hit rate; the vote of the 5 nearest tickets (B4) is at or below B2; node2vec (G3) is the worst on every target.
- **End to end** (direct A4, 1,158 tickets named in the top 3): the right label in the method's top 3 for **B3** is 477 tickets (429 to 524) for the fix types against 385 for B1 (+92, 63 to 121) and 417 for G1; for the team 656 (603 to 716) against 407 for B1 and 469 for G1; for the classes B2 336 against 267 and 292. On the weekly fleet list at 1%: of the 210 tickets caught, the right fix type is in the top 3 for 134 (B3) against 95 (B1) and 104 (G1); the right team for 198 against 144 and 152. Mixed + KG is within 15 tickets of direct + KG (mixed names 1,139, direct 1,158).
- **Ablation of G1.** UNUSUAL_IN matters for the fix types (hit@3 -6.2 points without it, -4.1 at hit@1) and not for the classes; **HAS_INSTALLED is 83% of the edges, leaving it out makes the queries 3 to 6 times faster and the fix-type hit@1 +5.8 points better (hit@3 unchanged)** but it helps Driver reinstall (hit@3 -17 points without it); SIMILAR_TO, IS_MODEL, HANDLED_BY and IN_GROUP change nothing.
- **Recommendation (step 21).** Fix target: **the fix types** (97% of the tickets have one against 59%, hit@1 gain over popularity +15.5 points against +6.7, and 477 against 336 named tickets with the right fix in the top 3 for the best method of each); support team as the second target. Best method: B3 (own last, then issue + hardware model) for the fix types and the team, B2 for the 11 classes (B3 equal). Edge types: keep UNUSUAL_IN, RAISED, ABOUT, FIXED_BY, SEEN_IN and HANDLED_BY (the label edge of the team target); drop SIMILAR_TO, IN_GROUP and IS_MODEL in the present form; drop or thin HAS_INSTALLED (keep the driver part for Driver reinstall). Step 21 should tune the graph so that it beats B2: the model has to reach the tickets directly (an edge from a ticket to the hardware model of its PC) and the seed weights must favour the model and the PC's history.
- **Dates.** Every graph holds only tickets resolved before its alert day (0 tickets resolved on or after the day in any of the 15 graph checks; the latest is 0.02 to 0.08 days before the day); adding the next 7 days would change the top-3 labels of 2 to 64 of the 97 to 150 sampled queries per Saturday and target, so the test has teeth.

## 2. Step 1: the finer fix label from the close notes only

**Text and model.** Only the close notes of the tickets of the 8 issues (resolved before 7 Sep 2026; 12,025 with a note of 3 or more characters) were embedded with all-MiniLM-L6-v2 as in step 19 (31 s, 18 MB). Nothing else of the ticket is read for this label. A fix type is an OUTCOME label (known after resolution); the prediction side only ever uses the labels of tickets resolved before the alert day, so there is no leakage.

**Clustering set and choice.** Tickets opened W22-W31, resolved before 8 Aug 2026 (the first validation Saturday, so that no note from after the first alert day shapes a type) with a note: 4,359, of which 2,695 have a known step-19 class. The number of types in {20, 30, 50} and the linkage in {average, complete, Ward} were chosen on the training weeks by 5-fold-by-week cross-validation (fit on eight weeks, the held-out tickets join their nearest centroid): the adjusted mutual information (AMI) between the fix types and the 11 classes is the score; a choice is *readable* when 80% of its types have 20 or more training tickets and no type holds more than 25% of the tickets; among the readable choices the fewest types within 0.005 of the best AMI is taken. Average linkage with cosine (the grouper of step 19) fails: at 20 types 87% of the tickets are in one type. Ward linkage on vectors of length 1 (Euclidean distance on them is a monotone function of the cosine distance) separates the classes best: AMI 0.318 (20 types), 0.330 (30), **0.340 (50)**; 50 is the edge of the grid (a larger number may still gain). All three tables are in the tables below.

**Labels.** Each type has its 5 most distinctive dictionary words (TF-IDF over the types; only lower-case dictionary words of 3+ letters in at least 20 training notes; first names removed; none for a type of fewer than 5 training tickets), screened as in step 19; the first reading found four words that could be a place, brand or system name or a surname (eagle, united, mart, uplock) and they were excluded and the labels rebuilt. Several words are internal systems (a printing and a conferencing tool) and some types are written in Spanish; some types are generic closing phrases ("resolved", "caller closed", "customer non", a survey-feedback template). The table of the 50 types has their sizes, labels, and the step-19 classes inside each. Assignments (`results/kg_v2/fixtypes/assignments.parquet`, a ticket key, the type and the cosine to its centre) and labels (`labels.csv`) are saved.

**Step-19 "Unresolved / other".** 4,941 tickets of the 8 issues; 4,634 have a note and get a type (93.8%; 87% for Crash to 98% for Battery); 3,873 (78%) with cosine 0.5 or more; the median cosine (0.72) is the same as for the known-class tickets (0.70). Where the outcome is informative the type adds a label to the 40% of tickets that had none; where it is the generic "resolved" it does not.

## 3. Step 2: the support team as a target and what routing is worth

The target is the assignment group of the ticket that follows an alert (205 teams for the tickets of the 8 issues, 100% filled; the ticket of a validation Saturday is the one opened in the next 7 days). Concentration per issue and the share of validation tickets in the three training-week top teams are in the tables (38% over all; 78% for Disk space, 79% for Wi-Fi, 32% for Slow and Boot). 1.7% of the validation tickets have a team with no training ticket of their issue.

**Tickets that passed through 2+ teams: not countable.** The store has no reassignment count; `group_list` is empty for the 12,332 tickets; no ticket appears in two weekly files with different groups; the work notes name a reassignment in 0.3% (the word "reassign") to 2.0% (any of reassign, transfer, escalat, forward, hand over) of the tickets. So routing right the first time cannot be priced exactly; the tables give four weak proxies of a hand-over against the tickets without it, with count, share, median and mean hours and total hours. The tickets with a second assignee (278) have a median of 161 hours and a mean of 318 against 2.0 and 100 hours for the other 12,054; with a hand-over word in the notes (242) 117 and 331 against 2.1 and 101; reopened (253) 215 and 397 against 2.0 and 99; these are 2% of the tickets and 6% to 8% of the hours each (88,454 hours for the second-assignee tickets). Tickets resolved by someone other than the assignee (971, 7.9%) are short (median 0.12 hours). These are associations, not effects: long tickets are the ones that get passed on.

## 4. The methods (all `KGRanker` plug-ins; parameters in ALGORITHMS)

| code | plug-in | what it ranks |
|---|---|---|
| B1 | `popularity` | the labels of the past tickets about the issue, most common first |
| B2 | `popularity_model` | the same among the past tickets of the issue on the PC's hardware model (the issue's counts when fewer than 10 known-label tickets) |
| B3 | `own_last` | the label of the PC's most recently resolved ticket about the issue first (if it has one), then B2 |
| B4 | `vote_knn` | the 5 nearest past tickets about the issue (FAISS, among the 300 nearest, weighted by cosine) vote; query vector as step 19 |
| G1 | `pagerank_g1` | personalised PageRank as step 19 (alpha 0.3, half-life 90 days, 10 edge types, seeds PC + model + issue + 2 unusual families), reading the label nodes of the target |
| G2 | `pagerank_shap` | G1 for direct alerts with the 2 families of the largest summed SHAP push of the alert (step 19b `why_direct`) as family seeds; no SHAP row (29% of the queries; the file has the alerts of the 5% list and the first issue of each scorable ticket) keeps mixed's families; mixed alerts keep their own families (G2 = G1) |
| G3 | `node2vec` | 64 dimensions, 10 walks of 20 nodes per node, p = q = 1, window 10, 5 epochs; cosine of each label node to the sum of the unit vectors of the alert's PC and issue nodes; one embedding per Saturday and graph (10 in all, 19 s each) |

All baselines and methods read only tickets resolved before the alert day (`fit` refuses a context or graph with a later ticket). Targets: the 11 classes (labels as step 19; a ticket resolved on or after 7 Sep, or unresolved, has no label here: 70 of step 19's 801 first-issue tickets with a known class drop out, which leaves 731; G1 gets 62.4% and B1 58.3% against 62.0% and 58.2%), the fix types, and the team. For the fix types and the team the graphs are the step-19 graph with the label nodes replaced (fix types) or read (team nodes): 25,156 to 25,195 nodes, 1.15 million edges.

## 5. Interpretation choices of this step (the brief left them open)

1. "Given the true issue": the ticket's first issue (the one the world counts it under), as in step 19; the end-to-end and fleet-list queries use every issue the alert named. The query day is the alert Saturday of the ticket.
2. B2's "below 10 tickets" counts tickets of the issue on the hardware model with a known label; B3's fallback is B2; ties in every baseline are broken by the issue's counts then the label order.
3. G2's SHAP families: the two families (of the 12 reading families) with the largest summed SHAP push of the alert's weekly A4 model; the three non-family groups (PROFILE, PRESENCE, HISTORY) are not seeds. 71% of all queries and 100% of the direct fleet-list alerts have a SHAP row.
4. G3 is trained on each Saturday's graph (tickets resolved before it) rather than on one training graph, so that no later ticket enters; its embeddings depend on the thread order of the skip-gram training (fixed seed, 6 threads): not bit-for-bit repeatable.
5. End to end (b): when the issue is named correctly in the top 3 (top 1), the method is asked about the named issue; right = the actual label is in its top 3 (also first). Tickets with an unknown label stay in "named" and are out of "right"; the ceiling is shown. The fleet lists (c) are the weekly Saturday lists of the whole fleet (weekly direct A4; the F3 list of mixed_v2, no triggers) at 1% and 5%; the KG is asked for the alert's PC, issue and Saturday.
6. Labels of the team target are known only for tickets resolved before 7 Sep 2026 (nothing resolved on or after it is read).
7. The ablation drops one edge type and rebuilds the graph; the nodes of a dropped type stay in the graph without those edges. Dropping SIMILAR_TO equals step 19's "no vector edges".

## 6. What was built

| piece | where |
|---|---|
| fix types, team step, graphs, node2vec, evaluation, ablation, tables | `src/ew/kg_v2/` (`fixtypes.py`, `teams.py`, `targets.py`, `context.py`, `graph.py`, `n2v.py`, `evaluate.py`, `ablation.py`, `render.py`, `run.py`, `algorithms_record.py`) |
| plug-ins | `src/ew/algos/grouper/agglomerative_k.py`, `src/ew/algos/kg/{popularity,own_last,vote_knn,pagerank_target,node2vec}.py` |
| commands | `python -m ew.kg_v2 fixtypes | teams | graphs | n2v | evaluate | extra | ablation | tables`; `python -m ew.run --experiment kg_v2_<direct|mixed>_<B1..G3>` writes the registry rows |
| registration | `configs/contests/kg_v2.yaml`, `configs/project.yaml`, `studies.yaml`, `src/ew/predictor/contests.py`, `orchestrate/plan.py`, `steps.py`, `rounds/plan.py`, `src/ew/direct/run.py` (dispatch of `kg_v2_`), `configs/algorithms.yaml`; originals in `_archive/registration_2026-10-30_before_kg_v2/` |
| files | `results/kg_v2/fixtypes/` (assignments, centroids, labels, 18 MB), `eval/` (scores and queries, 5 MB) |

## 7. Caveats

- Hit rates here are measured on 731 (classes), 1,278 (fix types) and 1,305 (team) validation tickets with a known label; per-issue cells under 50 tickets (Crash, Disk, Wi-Fi, Battery, Freezing for the classes) have wide intervals. Many cells carry a star by chance alone; read the total rows first.
- The fix-type clustering has 50 types, the edge of its grid; several types are generic closing phrases and the labels are noisy; the 11 classes remain a coarse but cleaner label. A type is not a verified fix.
- B2 and B3 use the hardware model, which the graph also has; they win because the model and the PC's own history are direct counts, and PageRank dilutes them over 10,000 PCs and 12,000 tickets. This says the present graph design is weak, not that a graph cannot help.
- The team target is largely a function of the hardware model and of the PC's earlier teams (two desks serve two hardware models, see seq_v1 step 0), so its accuracy partly measures where the fleet is serviced, not what the problem is.
- The reassignment proxies are weak; the exact cost of wrong routing is unknown.
- The vote of the 5 nearest (B4) and the groups of step 19 use the incident-group centroids built from training-week texts including tickets resolved after some alert days (the centroids are not graph edges); unchanged from step 19.
- G3 is not repeatable bit for bit (thread order); the numbers would move in the last digit.

## 8. Time and disk

Compute: fix types 142 s (run three times: the first with average linkage only, the second to add linkage to the choice, the third to screen four label words); teams 6 s; graphs 20 s; node2vec 192 s; the full evaluation 240 s (the 150-query trials 56 s); ablation 288 s; extra paired differences 30 s; registry rows 5 s; tables 3 s. About 17 minutes of computing and under one hour in all with the code. Disk: `results/kg_v2` 83 MB at its largest (the node2vec embeddings, 60 MB, are temporary and were deleted; the graph walk files, 185 MB, were deleted by the embedding step); `reports/kg_v2` 0.4 MB. Cleanup: deleted the node2vec embeddings (results/kg_v2/n2v, 60 MB), scratch outputs and bytecode caches of the new package; freed 0.06 GB by df; free disk 29.9 GB.

# Tables (also in `reports/kg_v2/tables.md`; csv files beside it)

Counts, hours and shares only. Hours = resolved minus opened, summed over tickets, no cap. Intervals: 95%, 1,000 resamples of PCs.

## Step 1: fix types from the close notes

#### Choice of linkage and number of types on the training weeks (5-fold by week; AMI = adjusted mutual information with step 19's 11 resolution classes, known classes only)

| linkage | types | held_out_tickets_with_a_known_class | adjusted_mutual_information | normalized_mutual_information | purity | training_tickets | types_with_5_dictionary_words | sizeable_types_20_or_more_training_tickets | largest_type_share | median_type_size | readable | chosen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| average | 20 | 2695 | 0.1458 | 0.1919 | 0.2931 | 4359 | 11 | 5 | 0.8656 | 6.0 | False | False |
| average | 30 | 2695 | 0.1707 | 0.2274 | 0.3325 | 4359 | 15 | 9 | 0.7041 | 4.5 | False | False |
| average | 50 | 2695 | 0.2201 | 0.2911 | 0.4067 | 4359 | 24 | 14 | 0.6056 | 4.0 | False | False |
| complete | 20 | 2695 | 0.2549 | 0.3078 | 0.4308 | 4359 | 20 | 20 | 0.1574 | 196.5 | True | False |
| complete | 30 | 2695 | 0.2766 | 0.3452 | 0.4738 | 4359 | 29 | 28 | 0.1035 | 94.5 | True | False |
| complete | 50 | 2695 | 0.31 | 0.3996 | 0.5558 | 4359 | 48 | 39 | 0.0989 | 54.0 | False | False |
| ward | 20 | 2695 | 0.3175 | 0.3646 | 0.4946 | 4359 | 17 | 20 | 0.1312 | 170.0 | True | False |
| ward | 30 | 2695 | 0.3299 | 0.3921 | 0.5362 | 4359 | 23 | 30 | 0.098 | 118.5 | True | False |
| ward | 50 | 2695 | 0.3398 | 0.4267 | 0.6007 | 4359 | 40 | 48 | 0.098 | 64.5 | True | True |

#### The fix types: sizes, labels (5 distinctive dictionary words; blank = fewer than 5 training tickets) and the step-19 classes inside each

| name | words | training_tickets | all_tickets_with_a_note | known_class_share | top_class | top_class_share_of_known | second_class | second_class_share_of_known |
|---|---|---|---|---|---|---|---|---|
| FT01 | resolved | 429 | 711 | 0.0% |  | n/a |  | n/a |
| FT02 | para local | 206 | 536 | 0.2% | Software fix / reinstall | 100.0% |  | n/a |
| FT03 | slack browser license search access | 138 | 401 | 67.3% | Access / account fix | 34.4% | Software fix / reinstall | 25.6% |
| FT04 | chrome browser task ended cache | 153 | 486 | 57.4% | User guidance / no fault | 33.3% | Software fix / reinstall | 26.9% |
| FT05 | module training additional service cleanup | 110 | 365 | 40.5% | Hardware replaced / repaired | 40.5% | Disk cleanup | 20.9% |
| FT06 | problem related resolved | 193 | 620 | 92.9% | Known problem / workaround | 96.4% | User guidance / no fault | 1.9% |
| FT07 | serial battery positive opinion negative | 155 | 474 | 82.3% | Hardware replaced / repaired | 92.6% | Driver / patch update | 2.3% |
| FT08 | keyboard battery boot booted class | 142 | 454 | 81.5% | Driver / patch update | 37.3% | Restart / power cycle | 26.8% |
| FT09 | class registry control value remains | 139 | 272 | 96.3% | Restart / power cycle | 29.8% | Network fix | 26.3% |
| FT10 | increase storage disk virtual free | 142 | 404 | 61.6% | Disk cleanup | 67.1% | Auto-cleared / monitoring | 10.0% |
| FT11 | mouse group stable sent additional | 108 | 380 | 49.5% | User guidance / no fault | 27.1% | Restart / power cycle | 21.8% |
| FT12 | duplicate recovery said chat confirmation | 159 | 434 | 45.6% | User guidance / no fault | 52.5% | Access / account fix | 13.6% |
| FT13 | booting charger button press charging | 124 | 340 | 80.0% | Restart / power cycle | 27.6% | Hardware replaced / repaired | 25.4% |
| FT14 | outlined password connect step login | 137 | 313 | 93.0% | Access / account fix | 43.0% | User guidance / no fault | 23.4% |
| FT15 | live caption language pack ready | 118 | 139 | 99.3% | Network fix | 84.8% | Driver / patch update | 14.5% |
| FT16 | unnecessary cleanup disk performance clean | 121 | 387 | 83.5% | Driver / patch update | 23.8% | Restart / power cycle | 22.9% |
| FT17 | caller closed | 109 | 307 | 97.7% | User guidance / no fault | 100.0% |  | n/a |
| FT18 | double gone setting web open | 117 | 255 | 64.3% | Hardware replaced / repaired | 40.9% | Restart / power cycle | 15.9% |
| FT19 | camera zoom connexus driver meeting | 77 | 283 | 89.0% | Driver / patch update | 52.4% | Restart / power cycle | 24.2% |
| FT20 | launch client performance type version | 79 | 262 | 77.5% | User guidance / no fault | 28.1% | Restart / power cycle | 23.6% |
| FT21 | gladly haven charger proceed follow | 90 | 287 | 42.9% | Software fix / reinstall | 21.1% | Access / account fix | 20.3% |
| FT22 | excel license storage account correct | 69 | 205 | 67.8% | Software fix / reinstall | 41.7% | Restart / power cycle | 18.0% |
| FT23 | headset microphone audio sound voice | 73 | 240 | 88.8% | Driver / patch update | 29.1% | Restart / power cycle | 26.8% |
| FT24 | preferred caller lock category password | 81 | 211 | 89.6% | Access / account fix | 64.6% | User guidance / no fault | 12.7% |
| FT25 | live caption learn language voice | 66 | 193 | 99.0% | User guidance / no fault | 56.0% | Software fix / reinstall | 31.9% |
| FT26 | mouse display monitor cable plugged | 65 | 178 | 83.1% | Restart / power cycle | 32.4% | Hardware replaced / repaired | 24.3% |
| FT27 | recovery key booted given login | 63 | 115 | 67.0% | User guidance / no fault | 41.6% | Access / account fix | 36.4% |
| FT28 | outlook meeting add license office | 55 | 164 | 64.6% | Restart / power cycle | 27.4% | Software fix / reinstall | 26.4% |
| FT29 | printer connexus print non correct | 60 | 296 | 72.6% | Network fix | 39.5% | Driver / patch update | 21.4% |
| FT30 | proxy profile policy login force | 67 | 190 | 95.3% | Restart / power cycle | 39.8% | Access / account fix | 19.9% |
| FT31 | charger faulty charging collected cable | 64 | 169 | 72.2% | Hardware replaced / repaired | 78.7% | User guidance / no fault | 10.7% |
| FT32 | outlined worked resolved perform device | 51 | 59 | 20.3% | User guidance / no fault | 50.0% | Driver / patch update | 16.7% |
| FT33 | para hoy favor monitor drive | 47 | 204 | 11.3% | Software fix / reinstall | 30.4% | Access / account fix | 21.7% |
| FT34 | disconnected task response voice closed | 45 | 131 | 25.2% | Auto-cleared / monitoring | 60.6% | User guidance / no fault | 15.2% |
| FT35 | module language course reflect progress | 45 | 157 | 21.7% | Restart / power cycle | 73.5% | Hardware replaced / repaired | 8.8% |
| FT36 | optimization checker cleanup disk clean | 40 | 72 | 93.1% | Disk cleanup | 46.3% | Driver / patch update | 35.8% |
| FT37 | connexus freezing slow stated login | 40 | 130 | 96.2% | Software fix / reinstall | 71.2% | Restart / power cycle | 12.8% |
| FT38 | missing temporary fix team working | 36 | 126 | 43.7% | Software fix / reinstall | 32.7% | Auto-cleared / monitoring | 29.1% |
| FT39 | favor hoy para | 35 | 103 | 0.0% |  | n/a |  | n/a |
| FT40 | configuration change restart memory software | 36 | 103 | 56.3% | Restart / power cycle | 94.8% | User guidance / no fault | 3.4% |
| FT41 | chrome browser prompt additionally proxy | 33 | 112 | 83.9% | Software fix / reinstall | 86.2% | Restart / power cycle | 6.4% |
| FT42 | parent closed resolved | 32 | 304 | 51.6% | Known problem / workaround | 97.5% | User guidance / no fault | 1.9% |
| FT43 | remains path stable registry temporary | 29 | 29 | 100.0% | Restart / power cycle | 93.1% | Hardware replaced / repaired | 3.4% |
| FT44 | provided resolved | 31 | 84 | 32.1% | Known problem / workaround | 77.8% | User guidance / no fault | 7.4% |
| FT45 | number serial replacement computer | 30 | 68 | 13.2% | Hardware replaced / repaired | 66.7% | Known problem / workaround | 33.3% |
| FT46 | making export class registry backup | 30 | 32 | 100.0% | Restart / power cycle | 90.6% | Driver / patch update | 3.1% |
| FT47 | customer non | 24 | 59 | 52.5% | User guidance / no fault | 93.5% | Restart / power cycle | 3.2% |
| FT48 | resolved | 30 | 91 | 11.0% | Auto-cleared / monitoring | 50.0% | Network fix | 20.0% |
| FT49 | positive negative opinion technician important | 19 | 70 | 0.0% |  | n/a |  | n/a |
| FT50 | survey greatly delete appreciate feedback | 17 | 20 | 85.0% | Access / account fix | 100.0% |  | n/a |

#### Fix types per issue: the 6 largest of each issue (share of the issue's tickets with a close note)

| issue | name | words | tickets | share_of_the_issue | issue_tickets_with_a_note |
|---|---|---|---|---|---|
| Battery / charger | FT31 | charger faulty charging collected cable | 125 | 46.8% | 267 |
| Battery / charger | FT07 | serial battery positive opinion negative | 40 | 15.0% | 267 |
| Battery / charger | FT08 | keyboard battery boot booted class | 13 | 4.9% | 267 |
| Battery / charger | FT16 | unnecessary cleanup disk performance clean | 12 | 4.5% | 267 |
| Battery / charger | FT17 | caller closed | 11 | 4.1% | 267 |
| Battery / charger | FT12 | duplicate recovery said chat confirmation | 11 | 4.1% | 267 |
| Boot / power | FT13 | booting charger button press charging | 159 | 15.6% | 1022 |
| Boot / power | FT08 | keyboard battery boot booted class | 123 | 12.0% | 1022 |
| Boot / power | FT07 | serial battery positive opinion negative | 112 | 11.0% | 1022 |
| Boot / power | FT20 | launch client performance type version | 85 | 8.3% | 1022 |
| Boot / power | FT05 | module training additional service cleanup | 62 | 6.1% | 1022 |
| Boot / power | FT03 | slack browser license search access | 48 | 4.7% | 1022 |
| Crash / blue screen / restart | FT04 | chrome browser task ended cache | 89 | 7.9% | 1124 |
| Crash / blue screen / restart | FT08 | keyboard battery boot booted class | 82 | 7.3% | 1124 |
| Crash / blue screen / restart | FT17 | caller closed | 81 | 7.2% | 1124 |
| Crash / blue screen / restart | FT22 | excel license storage account correct | 69 | 6.1% | 1124 |
| Crash / blue screen / restart | FT01 | resolved | 65 | 5.8% | 1124 |
| Crash / blue screen / restart | FT12 | duplicate recovery said chat confirmation | 65 | 5.8% | 1124 |
| Disk space / storage | FT02 | para local | 532 | 38.3% | 1390 |
| Disk space / storage | FT10 | increase storage disk virtual free | 327 | 23.5% | 1390 |
| Disk space / storage | FT39 | favor hoy para | 99 | 7.1% | 1390 |
| Disk space / storage | FT33 | para hoy favor monitor drive | 81 | 5.8% | 1390 |
| Disk space / storage | FT01 | resolved | 37 | 2.7% | 1390 |
| Disk space / storage | FT22 | excel license storage account correct | 32 | 2.3% | 1390 |
| Driver reinstall | FT06 | problem related resolved | 406 | 21.8% | 1865 |
| Driver reinstall | FT01 | resolved | 186 | 10.0% | 1865 |
| Driver reinstall | FT25 | live caption learn language voice | 171 | 9.2% | 1865 |
| Driver reinstall | FT09 | class registry control value remains | 110 | 5.9% | 1865 |
| Driver reinstall | FT19 | camera zoom connexus driver meeting | 101 | 5.4% | 1865 |
| Driver reinstall | FT15 | live caption language pack ready | 92 | 4.9% | 1865 |
| Freezing / hanging | FT35 | module language course reflect progress | 155 | 12.3% | 1264 |
| Freezing / hanging | FT30 | proxy profile policy login force | 73 | 5.8% | 1264 |
| Freezing / hanging | FT14 | outlined password connect step login | 63 | 5.0% | 1264 |
| Freezing / hanging | FT01 | resolved | 57 | 4.5% | 1264 |
| Freezing / hanging | FT34 | disconnected task response voice closed | 56 | 4.4% | 1264 |
| Freezing / hanging | FT12 | duplicate recovery said chat confirmation | 56 | 4.4% | 1264 |
| Slow / unresponsive | FT01 | resolved | 360 | 6.2% | 5813 |
| Slow / unresponsive | FT16 | unnecessary cleanup disk performance clean | 349 | 6.0% | 5813 |
| Slow / unresponsive | FT04 | chrome browser task ended cache | 289 | 5.0% | 5813 |
| Slow / unresponsive | FT07 | serial battery positive opinion negative | 236 | 4.1% | 5813 |
| Slow / unresponsive | FT10 | increase storage disk virtual free | 232 | 4.0% | 5813 |
| Slow / unresponsive | FT29 | printer connexus print non correct | 227 | 3.9% | 5813 |
| Wi-Fi | FT09 | class registry control value remains | 218 | 19.9% | 1098 |
| Wi-Fi | FT14 | outlined password connect step login | 101 | 9.2% | 1098 |
| Wi-Fi | FT06 | problem related resolved | 80 | 7.3% | 1098 |
| Wi-Fi | FT30 | proxy profile policy login force | 58 | 5.3% | 1098 |
| Wi-Fi | FT12 | duplicate recovery said chat confirmation | 58 | 5.3% | 1098 |
| Wi-Fi | FT42 | parent closed resolved | 55 | 5.0% | 1098 |

#### How many of step 19's 'Unresolved / other' tickets get a fix type (a type needs a close note; cosine = similarity to the type's centre)

| issue | tickets_of_the_issue | step19_unresolved_or_other | of_those_with_a_close_note | of_those_assigned_a_fix_type | share_assigned | assigned_with_cosine_0.5_or_more | median_cosine_unresolved | known_class_tickets_with_a_type | median_cosine_known | tickets_with_no_close_note_no_type |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 12332 | 4941 | 4634 | 4634 | 0.938 | 3873 | 0.722 | 7391 | 0.699 | 307 |
| Slow / unresponsive | 5929 | 2293 | 2177 | 2177 | 0.949 | 1714 | 0.638 | 3636 | 0.677 | 116 |
| Freezing / hanging | 1308 | 558 | 514 | 514 | 0.921 | 440 | 0.715 | 750 | 0.683 | 44 |
| Crash / blue screen / restart | 1187 | 466 | 403 | 403 | 0.865 | 298 | 0.627 | 721 | 0.658 | 63 |
| Boot / power | 1033 | 387 | 376 | 376 | 0.972 | 314 | 0.67 | 646 | 0.69 | 11 |
| Disk space / storage | 1452 | 1060 | 998 | 998 | 0.942 | 941 | 0.922 | 392 | 0.651 | 62 |
| Driver reinstall | 1889 | 408 | 384 | 384 | 0.941 | 350 | 0.981 | 1481 | 0.947 | 24 |
| Wi-Fi | 1130 | 270 | 238 | 238 | 0.881 | 180 | 0.691 | 860 | 0.726 | 32 |
| Battery / charger | 269 | 98 | 96 | 96 | 0.98 | 68 | 0.673 | 171 | 0.739 | 2 |

#### The types the 'Unresolved / other' tickets fall into (12 largest)

| name | words | unresolved_or_other_tickets | share_of_them |
|---|---|---|---|
| FT01 | resolved | 711 | 15.3% |
| FT02 | para local | 535 | 11.5% |
| FT12 | duplicate recovery said chat confirmation | 236 | 5.1% |
| FT05 | module training additional service cleanup | 217 | 4.7% |
| FT04 | chrome browser task ended cache | 207 | 4.5% |
| FT11 | mouse group stable sent additional | 192 | 4.1% |
| FT33 | para hoy favor monitor drive | 181 | 3.9% |
| FT21 | gladly haven charger proceed follow | 164 | 3.5% |
| FT10 | increase storage disk virtual free | 155 | 3.3% |
| FT42 | parent closed resolved | 147 | 3.2% |
| FT03 | slack browser license search access | 131 | 2.8% |
| FT35 | module language course reflect progress | 123 | 2.7% |

## Step 2: the support team

#### The team target: concentration per issue (tickets of the 8 issues resolved before 7 Sep)

| issue | tickets | distinct_teams | teams_with_30_or_more_tickets | largest_team_share | top3_teams_share | top10_teams_share | validation_tickets_in_the_training_top3_teams | validation_tickets | validation_tickets_whose_team_has_no_training_ticket_of_the_issue |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 12332 | 205 | 47 | 21.5% | 36.1% | 64.8% | 38.0% | 1677 | 1.7% |
| Slow / unresponsive | 5929 | 141 | 28 | 16.6% | 33.1% | 65.6% | 32.2% | 762 | 4.3% |
| Freezing / hanging | 1308 | 78 | 8 | 25.2% | 45.4% | 70.9% | 52.1% | 194 | 4.1% |
| Crash / blue screen / restart | 1187 | 82 | 8 | 24.7% | 49.2% | 76.3% | 59.0% | 122 | 3.3% |
| Boot / power | 1033 | 75 | 8 | 26.6% | 39.4% | 64.7% | 31.6% | 158 | 7.6% |
| Disk space / storage | 1452 | 62 | 5 | 49.0% | 77.6% | 89.5% | 78.2% | 197 | 3.6% |
| Driver reinstall | 1889 | 51 | 9 | 25.1% | 61.6% | 86.7% | 66.8% | 247 | 0.4% |
| Wi-Fi | 1130 | 64 | 6 | 53.9% | 69.2% | 86.1% | 78.7% | 94 | 7.4% |
| Battery / charger | 269 | 35 | 2 | 22.3% | 44.6% | 83.3% | 50.0% | 40 | 5.0% |

#### What the ticket store has about team history

| check | value |
|---|---|
| tickets_checked | 12332 |
| group_list_filled_share | 0.0 |
| notes_name_a_reassignment_share | 0.0196237431073629 |
| more_than_one_assignee_share | 0.022542977619202 |
| reassignment_count_column_in_the_store | False |
| tickets_in_two_weekly_files | 0 |

#### Proxies for a hand-over between teams: tickets with and without (hours = resolved minus opened; mean and median over tickets with hours)

| proxy | issue | tickets with it | share | median hours with | mean hours with | tickets without | median hours without | mean hours without | total hours with | total hours without |
|---|---|---|---|---|---|---|---|---|---|---|
| more_than_one_assignee | TOTAL | 278 | 2.3% | 160.89 | 318.2 | 12054 | 2.01 | 100.2 | 88,454 | 1,208,232 |
| more_than_one_assignee | Slow | 141 | 2.4% | 171.83 | 326.1 | 5788 | 1.45 | 94.8 | 45,976 | 548,417 |
| more_than_one_assignee | Freezing | 30 | 2.3% | 251.47 | 350.4 | 1278 | 3.11 | 91.7 | 10,513 | 117,150 |
| more_than_one_assignee | Crash | 45 | 3.8% | 204.88 | 450.2 | 1142 | 21.30 | 192.5 | 20,257 | 219,855 |
| more_than_one_assignee | Boot | 14 | 1.4% | 130.24 | 289.8 | 1019 | 1.20 | 117.3 | 4,057 | 119,570 |
| more_than_one_assignee | Disk | 10 | 0.7% | 110.98 | 167.7 | 1442 | 7.79 | 76.9 | 1,677 | 110,952 |
| more_than_one_assignee | Driver | 27 | 1.4% | 169.76 | 344.3 | 1862 | 1.05 | 88.8 | 9,296 | 165,326 |
| more_than_one_assignee | Wi-Fi | 38 | 3.4% | 121.45 | 299.6 | 1092 | 2.96 | 105.8 | 11,385 | 115,482 |
| more_than_one_assignee | Battery | 11 | 4.1% | 3.44 | 18.0 | 258 | 0.54 | 95.1 | 198 | 24,534 |
| reassignment_in_the_notes | TOTAL | 242 | 2.0% | 117.03 | 331.3 | 12090 | 2.10 | 100.6 | 80,176 | 1,216,510 |
| reassignment_in_the_notes | Slow | 117 | 2.0% | 114.33 | 286.9 | 5812 | 1.48 | 96.5 | 33,570 | 560,822 |
| reassignment_in_the_notes | Freezing | 14 | 1.1% | 153.62 | 243.0 | 1294 | 3.40 | 96.0 | 3,402 | 124,261 |
| reassignment_in_the_notes | Crash | 30 | 2.5% | 187.97 | 688.3 | 1157 | 22.39 | 189.7 | 20,649 | 219,463 |
| reassignment_in_the_notes | Boot | 35 | 3.4% | 1.35 | 199.5 | 998 | 1.27 | 116.9 | 6,983 | 116,645 |
| reassignment_in_the_notes | Disk | 12 | 0.8% | 153.86 | 269.2 | 1440 | 7.76 | 76.0 | 3,230 | 109,399 |
| reassignment_in_the_notes | Driver | 31 | 1.6% | 95.90 | 383.2 | 1858 | 1.05 | 87.6 | 11,880 | 162,742 |
| reassignment_in_the_notes | Wi-Fi | 29 | 2.6% | 504.51 | 496.0 | 1101 | 3.10 | 102.2 | 14,385 | 112,483 |
| reassignment_in_the_notes | Battery | 6 | 2.2% | 1.59 | 32.9 | 263 | 0.55 | 93.3 | 197 | 24,534 |
| resolver_is_not_the_assignee | TOTAL | 971 | 7.9% | 0.12 | 49.5 | 11361 | 2.65 | 109.9 | 48,059 | 1,248,627 |
| resolver_is_not_the_assignee | Slow | 431 | 7.3% | 0.06 | 32.6 | 5498 | 1.97 | 105.6 | 14,064 | 580,329 |
| resolver_is_not_the_assignee | Freezing | 89 | 6.8% | 0.13 | 78.0 | 1219 | 4.47 | 99.0 | 6,944 | 120,719 |
| resolver_is_not_the_assignee | Crash | 120 | 10.1% | 0.77 | 71.2 | 1067 | 24.66 | 217.0 | 8,547 | 231,565 |
| resolver_is_not_the_assignee | Boot | 85 | 8.2% | 47.12 | 158.4 | 948 | 1.11 | 116.2 | 13,464 | 110,163 |
| resolver_is_not_the_assignee | Disk | 46 | 3.2% | 0.09 | 33.1 | 1406 | 8.99 | 79.0 | 1,523 | 111,106 |
| resolver_is_not_the_assignee | Driver | 220 | 11.6% | 0.13 | 17.5 | 1669 | 1.63 | 102.3 | 3,861 | 170,761 |
| resolver_is_not_the_assignee | Wi-Fi | 68 | 6.0% | 1.89 | 58.1 | 1062 | 3.50 | 115.7 | 3,952 | 122,916 |
| resolver_is_not_the_assignee | Battery | 9 | 3.3% | 112.37 | 540.4 | 260 | 0.54 | 76.4 | 4,863 | 19,868 |
| reopened | TOTAL | 253 | 2.1% | 215.40 | 396.8 | 12079 | 2.02 | 99.0 | 100,397 | 1,196,289 |
| reopened | Slow | 146 | 2.5% | 244.06 | 377.7 | 5783 | 1.42 | 93.2 | 55,147 | 539,246 |
| reopened | Freezing | 37 | 2.8% | 259.06 | 397.4 | 1271 | 2.92 | 88.9 | 14,703 | 112,960 |
| reopened | Crash | 37 | 3.1% | 215.08 | 548.4 | 1150 | 21.16 | 191.1 | 20,291 | 219,822 |
| reopened | Boot | 8 | 0.8% | 81.23 | 368.2 | 1025 | 1.24 | 117.7 | 2,945 | 120,682 |
| reopened | Disk | 12 | 0.8% | 111.52 | 188.3 | 1440 | 7.76 | 76.6 | 2,259 | 110,370 |
| reopened | Driver | 31 | 1.6% | 281.58 | 394.1 | 1858 | 1.05 | 87.4 | 12,218 | 162,404 |
| reopened | Wi-Fi | 23 | 2.0% | 190.80 | 392.6 | 1107 | 3.12 | 106.4 | 9,030 | 117,838 |
| reopened | Battery | 2 | 0.7% | 63.86 | 63.9 | 267 | 0.55 | 92.1 | 128 | 24,604 |

## Methods given the true issue

#### (a) Given the true issue, target = 11 resolution classes: all methods, validation tickets with a known label (95% intervals, 1,000 resamples of PCs; paired differences in points; * = interval excludes 0)

| method | tickets | hit@1 | hit@3 | MRR | hit@1 minus B1 | hit@3 minus B1 | hit@1 minus G1 | hit@3 minus G1 | MRR minus B1 | MRR minus G1 |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 issue popularity | 731 | 22.7% (19.5 to 26.1) | 58.3% (54.4 to 62.0) | 0.452 (0.427 to 0.477) |  |  | -4.5 (-8.5 to -1.0) * | -4.1 (-6.6 to -2.2) * |  | -0.044 (-0.069 to -0.022) * |
| B2 issue + model popularity | 731 | 28.0% (24.6 to 31.7) | 69.1% (65.5 to 72.5) | 0.509 (0.484 to 0.535) | +5.3 (+1.7 to +9.0) * | +10.8 (+7.2 to +14.5) * | +0.8 (-3.3 to +5.1) | +6.7 (+2.8 to +10.2) * | +0.058 (+0.032 to +0.083) * | +0.014 (-0.017 to +0.042) |
| B3 the PC's own last | 731 | 29.4% (25.8 to 33.2) | 68.9% (65.6 to 72.3) | 0.518 (0.493 to 0.545) | +6.7 (+3.0 to +10.7) * | +10.7 (+6.7 to +14.5) * | +2.2 (-1.8 to +6.1) | +6.6 (+3.1 to +9.9) * | +0.066 (+0.040 to +0.094) * | +0.022 (-0.005 to +0.050) |
| B4 vote of 5 nearest (FAISS) | 731 | 27.5% (24.1 to 30.9) | 59.9% (56.3 to 63.4) | 0.491 (0.465 to 0.516) | +4.8 (+1.2 to +8.8) * | +1.6 (-2.7 to +6.1) | +0.3 (-3.8 to +4.4) | -2.5 (-6.5 to +1.6) | +0.039 (+0.011 to +0.068) * | -0.005 (-0.033 to +0.023) |
| G1 PageRank | 731 | 27.2% (24.0 to 30.8) | 62.4% (58.5 to 66.3) | 0.496 (0.471 to 0.521) | +4.5 (+1.0 to +8.5) * | +4.1 (+2.2 to +6.6) * |  |  | +0.044 (+0.022 to +0.069) * |  |
| G2 PageRank + SHAP families | 731 | 27.2% (24.0 to 30.8) | 62.4% (58.5 to 66.3) | 0.495 (0.471 to 0.521) | +4.5 (+1.0 to +8.5) * | +4.1 (+2.2 to +6.6) * | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.044 (+0.022 to +0.069) * | -0.000 (-0.001 to +0.000) |
| G3 node2vec | 731 | 21.5% (18.4 to 25.2) | 42.1% (38.6 to 46.0) | 0.397 (0.370 to 0.425) | -1.2 (-4.9 to +2.7) | -16.1 (-21.2 to -11.2) * | -5.7 (-9.6 to -1.8) * | -20.2 (-25.2 to -15.3) * | -0.055 (-0.084 to -0.027) * | -0.099 (-0.132 to -0.068) * |

##### hit@3 per issue, target = 11 resolution classes

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 347 | 56% (50 to 61) | 61% (56 to 67) | 60% (55 to 66) | 53% (47 to 58) | 56% (51 to 62) | 56% (51 to 62) | 34% (29 to 40) |
| Freezing | 42 | 67% (52 to 81) | 79% (66 to 90) | 79% (66 to 90) | 69% (54 to 83) | 62% (46 to 76) | 62% (46 to 76) | 43% (28 to 58) |
| Crash | 42 | 62% (46 to 76) | 62% (45 to 76) | 62% (45 to 76) | 69% (54 to 83) | 62% (46 to 76) | 62% (46 to 76) | 21% (10 to 35) |
| Boot | 80 | 69% (57 to 81) | 74% (61 to 85) | 80% (70 to 89) | 80% (70 to 89) | 78% (68 to 86) | 78% (68 to 86) | 68% (56 to 78) |
| Disk | 26 | 69% (50 to 86) | 77% (58 to 92) | 77% (58 to 92) | 69% (50 to 86) | 69% (50 to 86) | 69% (50 to 86) | 58% (38 to 76) |
| Driver | 132 | 53% (44 to 62) | 86% (80 to 92) | 85% (78 to 91) | 55% (45 to 64) | 70% (61 to 79) | 70% (61 to 79) | 42% (34 to 51) |
| Wi-Fi | 41 | 37% (22 to 53) | 49% (32 to 64) | 49% (32 to 64) | 54% (39 to 67) | 37% (22 to 53) | 37% (22 to 53) | 44% (31 to 58) |
| Battery | 21 | 100% (100 to 100) | 100% (100 to 100) | 100% (100 to 100) | 100% (100 to 100) | 100% (100 to 100) | 100% (100 to 100) | 90% (76 to 100) |

##### hit@1 per issue, target = 11 resolution classes

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 347 | 17% (13 to 21) | 24% (19 to 29) | 23% (19 to 28) | 17% (13 to 21) | 26% (21 to 31) | 26% (21 to 31) | 16% (11 to 20) |
| Freezing | 42 | 14% (4 to 26) | 19% (7 to 32) | 21% (9 to 34) | 26% (13 to 41) | 14% (4 to 26) | 14% (4 to 26) | 21% (10 to 34) |
| Crash | 42 | 36% (21 to 50) | 21% (10 to 33) | 21% (10 to 33) | 40% (25 to 56) | 36% (21 to 50) | 36% (21 to 50) | 5% (0 to 13) |
| Boot | 80 | 40% (29 to 51) | 39% (27 to 50) | 45% (31 to 57) | 38% (25 to 51) | 44% (30 to 55) | 44% (30 to 55) | 44% (30 to 57) |
| Disk | 26 | 42% (23 to 62) | 38% (19 to 58) | 35% (17 to 55) | 42% (23 to 62) | 38% (20 to 58) | 38% (20 to 58) | 35% (17 to 55) |
| Driver | 132 | 11% (6 to 17) | 27% (20 to 36) | 33% (24 to 41) | 36% (27 to 45) | 11% (6 to 17) | 11% (6 to 17) | 16% (9 to 24) |
| Wi-Fi | 41 | 27% (13 to 41) | 27% (15 to 41) | 24% (12 to 38) | 20% (8 to 32) | 27% (13 to 41) | 27% (13 to 41) | 20% (9 to 32) |
| Battery | 21 | 86% (68 to 100) | 86% (68 to 100) | 86% (68 to 100) | 86% (68 to 100) | 86% (68 to 100) | 86% (68 to 100) | 90% (76 to 100) |

##### MRR per issue, target = 11 resolution classes

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 347 | 0.41 | 0.47 | 0.46 | 0.41 | 0.47 | 0.47 | 0.34 |
| Freezing | 42 | 0.42 | 0.48 | 0.49 | 0.50 | 0.42 | 0.42 | 0.38 |
| Crash | 42 | 0.54 | 0.45 | 0.45 | 0.59 | 0.54 | 0.54 | 0.25 |
| Boot | 80 | 0.59 | 0.60 | 0.65 | 0.61 | 0.64 | 0.64 | 0.58 |
| Disk | 26 | 0.58 | 0.57 | 0.55 | 0.58 | 0.56 | 0.56 | 0.50 |
| Driver | 132 | 0.36 | 0.53 | 0.57 | 0.52 | 0.42 | 0.42 | 0.39 |
| Wi-Fi | 41 | 0.44 | 0.46 | 0.44 | 0.43 | 0.44 | 0.44 | 0.40 |
| Battery | 21 | 0.93 | 0.93 | 0.93 | 0.92 | 0.93 | 0.93 | 0.92 |

##### Paired difference against B1 (points), per issue, target = 11 resolution classes

| measure | issue | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | +11 (+7 to +14) * | +11 (+7 to +15) * | +2 (-3 to +6) | +4 (+2 to +7) * | +4 (+2 to +7) * | -16 (-21 to -11) * |
| hit@3 | Slow | +5 (+0 to +11) * | +4 (-1 to +10) | -3 (-9 to +4) | +1 (-1 to +2) | +1 (-1 to +2) | -21 (-28 to -14) * |
| hit@3 | Freezing | +12 (-2 to +26) | +12 (-2 to +26) | +2 (-9 to +15) | -5 (-12 to +0) | -5 (-12 to +0) | -24 (-48 to +2) |
| hit@3 | Crash | +0 (-11 to +11) | +0 (-11 to +11) | +7 (-3 to +18) | +0 (+0 to +0) | +0 (+0 to +0) | -40 (-63 to -14) * |
| hit@3 | Boot | +5 (-5 to +15) | +11 (-3 to +27) | +11 (-1 to +25) | +9 (+0 to +21) | +9 (+0 to +21) | -1 (-20 to +16) |
| hit@3 | Disk | +8 (+0 to +19) | +8 (+0 to +19) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | -12 (-33 to +12) |
| hit@3 | Driver | +33 (+24 to +43) * | +32 (+22 to +42) * | +2 (-11 to +14) | +17 (+10 to +26) * | +17 (+10 to +26) * | -11 (-23 to +1) |
| hit@3 | Wi-Fi | +12 (-7 to +31) | +12 (-7 to +31) | +17 (+2 to +33) * | +0 (+0 to +0) | +0 (+0 to +0) | +7 (-19 to +31) |
| hit@3 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | -10 (-24 to +0) |
| hit@1 | TOTAL | +5 (+2 to +9) * | +7 (+3 to +11) * | +5 (+1 to +9) * | +5 (+1 to +9) * | +5 (+1 to +9) * | -1 (-5 to +3) |
| hit@1 | Slow | +7 (+1 to +13) * | +6 (+1 to +13) * | +0 (-5 to +6) | +9 (+2 to +16) * | +9 (+2 to +16) * | -1 (-8 to +5) |
| hit@1 | Freezing | +5 (-9 to +18) | +7 (-5 to +19) | +12 (-5 to +30) | +0 (+0 to +0) | +0 (+0 to +0) | +7 (-6 to +20) |
| hit@1 | Crash | -14 (-27 to -2) * | -14 (-27 to -2) * | +5 (-6 to +16) | +0 (+0 to +0) | +0 (+0 to +0) | -31 (-49 to -14) * |
| hit@1 | Boot | -1 (-11 to +8) | +5 (-10 to +21) | -2 (-19 to +16) | +4 (-9 to +18) | +4 (-9 to +18) | +4 (-11 to +19) |
| hit@1 | Disk | -4 (-12 to +0) | -8 (-19 to +0) | +0 (+0 to +0) | -4 (-13 to +0) | -4 (-13 to +0) | -8 (-19 to +0) |
| hit@1 | Driver | +17 (+10 to +24) * | +22 (+15 to +31) * | +25 (+17 to +34) * | +0 (+0 to +0) | +0 (+0 to +0) | +5 (+1 to +10) * |
| hit@1 | Wi-Fi | +0 (-16 to +15) | -2 (-19 to +14) | -7 (-21 to +5) | +0 (+0 to +0) | +0 (+0 to +0) | -7 (-27 to +13) |
| hit@1 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +5 (+0 to +17) |

##### Paired difference against G1 (points), per issue, target = 11 resolution classes

| measure | issue | B1 | B2 | B3 | B4 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | -4 (-7 to -2) * | +7 (+3 to +10) * | +7 (+3 to +10) * | -2 (-6 to +2) | +0 (+0 to +0) | -20 (-25 to -15) * |
| hit@3 | Slow | -1 (-2 to +1) | +5 (-1 to +11) | +4 (-2 to +10) | -3 (-10 to +3) | +0 (+0 to +0) | -22 (-29 to -15) * |
| hit@3 | Freezing | +5 (+0 to +12) | +17 (+3 to +33) * | +17 (+3 to +33) * | +7 (-5 to +21) | +0 (+0 to +0) | -19 (-44 to +7) |
| hit@3 | Crash | +0 (+0 to +0) | +0 (-11 to +11) | +0 (-11 to +11) | +7 (-3 to +18) | +0 (+0 to +0) | -40 (-63 to -14) * |
| hit@3 | Boot | -9 (-21 to +0) | -4 (-19 to +10) | +2 (-7 to +12) | +2 (-4 to +10) | +0 (+0 to +0) | -10 (-24 to +4) |
| hit@3 | Disk | +0 (+0 to +0) | +8 (+0 to +19) | +8 (+0 to +19) | +0 (+0 to +0) | +0 (+0 to +0) | -12 (-33 to +12) |
| hit@3 | Driver | -17 (-26 to -10) * | +16 (+8 to +25) * | +14 (+6 to +23) * | -16 (-27 to -4) * | +0 (+0 to +0) | -28 (-40 to -15) * |
| hit@3 | Wi-Fi | +0 (+0 to +0) | +12 (-7 to +31) | +12 (-7 to +31) | +17 (+2 to +33) * | +0 (+0 to +0) | +7 (-19 to +31) |
| hit@3 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | -10 (-24 to +0) |
| hit@1 | TOTAL | -5 (-9 to -1) * | +1 (-3 to +5) | +2 (-2 to +6) | +0 (-4 to +4) | +0 (+0 to +0) | -6 (-10 to -2) * |
| hit@1 | Slow | -9 (-16 to -2) * | -2 (-10 to +5) | -3 (-10 to +4) | -9 (-15 to -3) * | +0 (+0 to +0) | -10 (-17 to -4) * |
| hit@1 | Freezing | +0 (+0 to +0) | +5 (-9 to +18) | +7 (-5 to +19) | +12 (-5 to +30) | +0 (+0 to +0) | +7 (-6 to +20) |
| hit@1 | Crash | +0 (+0 to +0) | -14 (-27 to -2) * | -14 (-27 to -2) * | +5 (-6 to +16) | +0 (+0 to +0) | -31 (-49 to -14) * |
| hit@1 | Boot | -4 (-18 to +9) | -5 (-20 to +10) | +1 (-9 to +11) | -6 (-19 to +7) | +0 (+0 to +0) | +0 (-10 to +9) |
| hit@1 | Disk | +4 (+0 to +13) | +0 (-11 to +11) | -4 (-17 to +10) | +4 (+0 to +13) | +0 (+0 to +0) | -4 (-12 to +0) |
| hit@1 | Driver | +0 (+0 to +0) | +17 (+10 to +24) * | +22 (+15 to +31) * | +25 (+17 to +34) * | +0 (+0 to +0) | +5 (+1 to +10) * |
| hit@1 | Wi-Fi | +0 (+0 to +0) | +0 (-16 to +15) | -2 (-19 to +14) | -7 (-21 to +5) | +0 (+0 to +0) | -7 (-27 to +13) |
| hit@1 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +5 (+0 to +17) |

#### (a) Given the true issue, target = fix types (close notes): all methods, validation tickets with a known label (95% intervals, 1,000 resamples of PCs; paired differences in points; * = interval excludes 0)

| method | tickets | hit@1 | hit@3 | MRR | hit@1 minus B1 | hit@3 minus B1 | hit@1 minus G1 | hit@3 minus G1 | MRR minus B1 | MRR minus G1 |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 issue popularity | 1278 | 18.2% (16.1 to 20.5) | 41.1% (38.5 to 44.0) | 0.337 (0.318 to 0.357) |  |  | -5.1 (-7.0 to -3.3) * | -4.9 (-6.5 to -3.3) * |  | -0.045 (-0.058 to -0.034) * |
| B2 issue + model popularity | 1278 | 33.7% (31.2 to 36.5) | 50.0% (47.1 to 53.1) | 0.469 (0.447 to 0.494) | +15.5 (+13.0 to +18.1) * | +8.9 (+6.3 to +11.6) * | +10.4 (+7.9 to +12.9) * | +4.1 (+1.4 to +6.9) * | +0.132 (+0.112 to +0.152) * | +0.086 (+0.066 to +0.106) * |
| B3 the PC's own last | 1278 | 33.7% (31.1 to 36.5) | 51.0% (48.3 to 54.0) | 0.471 (0.449 to 0.495) | +15.5 (+12.9 to +18.0) * | +9.9 (+7.3 to +12.8) * | +10.4 (+8.0 to +12.8) * | +5.1 (+2.6 to +7.9) * | +0.134 (+0.114 to +0.154) * | +0.088 (+0.071 to +0.106) * |
| B4 vote of 5 nearest (FAISS) | 1278 | 25.7% (23.1 to 28.3) | 40.1% (37.3 to 42.9) | 0.389 (0.366 to 0.412) | +7.4 (+5.1 to +10.2) * | -0.9 (-3.9 to +2.1) | +2.3 (-0.2 to +4.9) | -5.8 (-8.8 to -2.8) * | +0.051 (+0.032 to +0.074) * | +0.006 (-0.014 to +0.026) |
| G1 PageRank | 1278 | 23.3% (20.8 to 25.9) | 45.9% (43.1 to 49.0) | 0.383 (0.361 to 0.406) | +5.1 (+3.3 to +7.0) * | +4.9 (+3.3 to +6.5) * |  |  | +0.045 (+0.034 to +0.058) * |  |
| G2 PageRank + SHAP families | 1278 | 23.3% (20.8 to 25.9) | 45.9% (43.1 to 49.0) | 0.383 (0.361 to 0.406) | +5.1 (+3.3 to +7.0) * | +4.9 (+3.3 to +6.5) * | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.045 (+0.034 to +0.058) * | -0.000 (-0.000 to +0.000) |
| G3 node2vec | 1278 | 21.8% (19.4 to 24.3) | 31.4% (28.8 to 34.1) | 0.312 (0.290 to 0.334) | +3.5 (+1.1 to +6.0) * | -9.7 (-13.0 to -6.8) * | -1.6 (-4.2 to +1.1) | -14.6 (-17.7 to -11.7) * | -0.026 (-0.049 to -0.004) * | -0.071 (-0.095 to -0.049) * |

##### hit@3 per issue, target = fix types (close notes)

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 567 | 30% (26 to 34) | 38% (34 to 42) | 39% (35 to 43) | 26% (23 to 30) | 30% (26 to 34) | 30% (26 to 34) | 18% (15 to 22) |
| Freezing | 105 | 31% (22 to 41) | 50% (40 to 61) | 50% (40 to 61) | 48% (38 to 57) | 50% (40 to 59) | 50% (40 to 59) | 32% (23 to 42) |
| Crash | 61 | 20% (10 to 30) | 16% (7 to 26) | 16% (7 to 26) | 26% (15 to 37) | 23% (12 to 34) | 23% (12 to 34) | 10% (3 to 18) |
| Boot | 115 | 47% (36 to 57) | 51% (40 to 63) | 57% (45 to 68) | 62% (52 to 71) | 54% (43 to 64) | 54% (43 to 64) | 36% (25 to 46) |
| Disk | 145 | 65% (57 to 73) | 69% (61 to 76) | 70% (62 to 77) | 72% (64 to 79) | 68% (61 to 76) | 68% (61 to 76) | 66% (59 to 74) |
| Driver | 193 | 64% (57 to 72) | 81% (75 to 87) | 82% (76 to 87) | 42% (35 to 50) | 77% (71 to 83) | 77% (71 to 83) | 48% (40 to 55) |
| Wi-Fi | 64 | 28% (18 to 40) | 38% (26 to 50) | 39% (27 to 51) | 31% (20 to 44) | 31% (21 to 43) | 31% (21 to 43) | 12% (5 to 22) |
| Battery | 28 | 71% (52 to 89) | 75% (57 to 91) | 75% (57 to 91) | 75% (58 to 91) | 79% (62 to 93) | 79% (62 to 93) | 71% (52 to 88) |

##### hit@1 per issue, target = fix types (close notes)

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 567 | 8% (6 to 11) | 21% (18 to 24) | 20% (17 to 24) | 14% (11 to 17) | 18% (15 to 21) | 18% (15 to 21) | 8% (6 to 10) |
| Freezing | 105 | 28% (19 to 36) | 31% (22 to 41) | 31% (22 to 41) | 31% (23 to 41) | 29% (19 to 38) | 29% (19 to 38) | 28% (19 to 36) |
| Crash | 61 | 8% (2 to 15) | 8% (2 to 16) | 8% (2 to 16) | 11% (4 to 20) | 10% (3 to 17) | 10% (3 to 17) | 5% (0 to 11) |
| Boot | 115 | 20% (13 to 28) | 36% (25 to 46) | 41% (30 to 52) | 32% (22 to 42) | 27% (18 to 38) | 27% (18 to 38) | 17% (8 to 27) |
| Disk | 145 | 57% (49 to 65) | 59% (51 to 66) | 60% (52 to 68) | 62% (53 to 70) | 57% (49 to 65) | 57% (49 to 65) | 58% (50 to 66) |
| Driver | 193 | 7% (4 to 11) | 61% (54 to 68) | 58% (50 to 65) | 31% (24 to 39) | 7% (4 to 11) | 7% (4 to 11) | 41% (34 to 49) |
| Wi-Fi | 64 | 19% (10 to 29) | 19% (10 to 29) | 20% (11 to 31) | 8% (2 to 16) | 19% (10 to 29) | 19% (10 to 29) | 2% (0 to 5) |
| Battery | 28 | 68% (48 to 85) | 68% (48 to 85) | 68% (48 to 85) | 64% (44 to 81) | 68% (48 to 85) | 68% (48 to 85) | 68% (48 to 85) |

##### MRR per issue, target = fix types (close notes)

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 567 | 0.24 | 0.36 | 0.36 | 0.27 | 0.29 | 0.29 | 0.18 |
| Freezing | 105 | 0.36 | 0.45 | 0.45 | 0.45 | 0.44 | 0.44 | 0.35 |
| Crash | 61 | 0.20 | 0.21 | 0.21 | 0.27 | 0.24 | 0.24 | 0.12 |
| Boot | 115 | 0.37 | 0.49 | 0.53 | 0.49 | 0.44 | 0.44 | 0.31 |
| Disk | 145 | 0.66 | 0.68 | 0.69 | 0.70 | 0.67 | 0.67 | 0.64 |
| Driver | 193 | 0.35 | 0.72 | 0.71 | 0.46 | 0.38 | 0.38 | 0.48 |
| Wi-Fi | 64 | 0.31 | 0.32 | 0.33 | 0.26 | 0.32 | 0.32 | 0.14 |
| Battery | 28 | 0.75 | 0.75 | 0.75 | 0.72 | 0.75 | 0.75 | 0.71 |

##### Paired difference against B1 (points), per issue, target = fix types (close notes)

| measure | issue | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | +9 (+6 to +12) * | +10 (+7 to +13) * | -1 (-4 to +2) | +5 (+3 to +7) * | +5 (+3 to +7) * | -10 (-13 to -7) * |
| hit@3 | Slow | +8 (+3 to +13) * | +9 (+4 to +13) * | -4 (-8 to +1) | -0 (-1 to +0) | -0 (-1 to +0) | -12 (-17 to -6) * |
| hit@3 | Freezing | +19 (+11 to +28) * | +19 (+11 to +28) * | +16 (+7 to +26) * | +18 (+9 to +28) * | +18 (+9 to +28) * | +1 (-5 to +7) |
| hit@3 | Crash | -3 (-14 to +8) | -3 (-14 to +8) | +7 (-6 to +20) | +3 (-6 to +13) | +3 (-6 to +13) | -10 (-22 to +3) |
| hit@3 | Boot | +4 (-4 to +14) | +10 (-2 to +22) | +15 (+3 to +27) * | +7 (+0 to +17) | +7 (+0 to +17) | -11 (-24 to +3) |
| hit@3 | Disk | +4 (+1 to +8) * | +5 (+2 to +8) * | +7 (+3 to +12) * | +3 (+1 to +7) * | +3 (+1 to +7) * | +1 (+0 to +4) |
| hit@3 | Driver | +17 (+11 to +24) * | +18 (+11 to +24) * | -22 (-32 to -12) * | +13 (+7 to +19) * | +13 (+7 to +19) * | -17 (-27 to -6) * |
| hit@3 | Wi-Fi | +9 (-2 to +22) | +11 (-1 to +24) | +3 (-4 to +11) | +3 (+0 to +8) | +3 (+0 to +8) | -16 (-27 to -5) * |
| hit@3 | Battery | +4 (+0 to +12) | +4 (+0 to +12) | +4 (-8 to +17) | +7 (+0 to +19) | +7 (+0 to +19) | +0 (-10 to +10) |
| hit@1 | TOTAL | +15 (+13 to +18) * | +15 (+13 to +18) * | +7 (+5 to +10) * | +5 (+3 to +7) * | +5 (+3 to +7) * | +4 (+1 to +6) * |
| hit@1 | Slow | +12 (+8 to +16) * | +12 (+8 to +16) * | +5 (+2 to +9) * | +10 (+6 to +13) * | +10 (+6 to +13) * | -1 (-4 to +2) |
| hit@1 | Freezing | +4 (-1 to +10) | +4 (-1 to +10) | +4 (-2 to +10) | +1 (+0 to +3) | +1 (+0 to +3) | +0 (+0 to +0) |
| hit@1 | Crash | +0 (-6 to +6) | +0 (-6 to +6) | +3 (-6 to +15) | +2 (-8 to +12) | +2 (-8 to +12) | -3 (-12 to +6) |
| hit@1 | Boot | +16 (+7 to +25) * | +21 (+9 to +33) * | +12 (-1 to +25) | +7 (+0 to +17) | +7 (+0 to +17) | -3 (-15 to +9) |
| hit@1 | Disk | +1 (-1 to +4) | +3 (-1 to +7) | +5 (-1 to +10) | +0 (+0 to +0) | +0 (+0 to +0) | +1 (+0 to +2) |
| hit@1 | Driver | +54 (+47 to +61) * | +50 (+43 to +58) * | +24 (+18 to +31) * | +0 (+0 to +0) | +0 (+0 to +0) | +34 (+25 to +43) * |
| hit@1 | Wi-Fi | +0 (-9 to +9) | +2 (-8 to +11) | -11 (-23 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | -17 (-27 to -7) * |
| hit@1 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | -4 (-12 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

##### Paired difference against G1 (points), per issue, target = fix types (close notes)

| measure | issue | B1 | B2 | B3 | B4 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | -5 (-7 to -3) * | +4 (+1 to +7) * | +5 (+3 to +8) * | -6 (-9 to -3) * | +0 (+0 to +0) | -15 (-18 to -12) * |
| hit@3 | Slow | +0 (-0 to +1) | +8 (+4 to +13) * | +9 (+4 to +13) * | -3 (-8 to +1) | +0 (+0 to +0) | -11 (-17 to -6) * |
| hit@3 | Freezing | -18 (-28 to -9) * | +1 (-8 to +10) | +1 (-8 to +10) | -2 (-12 to +7) | +0 (+0 to +0) | -17 (-26 to -8) * |
| hit@3 | Crash | -3 (-13 to +6) | -7 (-18 to +6) | -7 (-18 to +6) | +3 (-11 to +17) | +0 (+0 to +0) | -13 (-26 to +0) |
| hit@3 | Boot | -7 (-17 to +0) | -3 (-14 to +9) | +3 (-5 to +11) | +8 (-1 to +17) | +0 (+0 to +0) | -18 (-28 to -9) * |
| hit@3 | Disk | -3 (-7 to -1) * | +1 (-4 to +5) | +1 (-4 to +6) | +3 (+0 to +7) | +0 (+0 to +0) | -2 (-6 to +1) |
| hit@3 | Driver | -13 (-19 to -7) * | +4 (+1 to +8) * | +5 (+1 to +9) * | -35 (-43 to -27) * | +0 (+0 to +0) | -30 (-37 to -23) * |
| hit@3 | Wi-Fi | -3 (-8 to +0) | +6 (-5 to +18) | +8 (-4 to +19) | +0 (-8 to +9) | +0 (+0 to +0) | -19 (-29 to -9) * |
| hit@3 | Battery | -7 (-19 to +0) | -4 (-12 to +0) | -4 (-12 to +0) | -4 (-12 to +0) | +0 (+0 to +0) | -7 (-21 to +6) |
| hit@1 | TOTAL | -5 (-7 to -3) * | +10 (+8 to +13) * | +10 (+8 to +13) * | +2 (-0 to +5) | +0 (+0 to +0) | -2 (-4 to +1) |
| hit@1 | Slow | -10 (-13 to -6) * | +3 (-1 to +6) | +2 (-1 to +6) | -4 (-8 to -1) * | +0 (+0 to +0) | -11 (-14 to -7) * |
| hit@1 | Freezing | -1 (-3 to +0) | +3 (-3 to +9) | +3 (-3 to +9) | +3 (-3 to +9) | +0 (+0 to +0) | -1 (-3 to +0) |
| hit@1 | Crash | -2 (-12 to +8) | -2 (-11 to +8) | -2 (-11 to +8) | +2 (-10 to +12) | +0 (+0 to +0) | -5 (-13 to +3) |
| hit@1 | Boot | -7 (-17 to +0) | +9 (-4 to +21) | +14 (+5 to +23) * | +5 (-6 to +16) | +0 (+0 to +0) | -10 (-18 to -2) * |
| hit@1 | Disk | +0 (+0 to +0) | +1 (-1 to +4) | +3 (-1 to +7) | +5 (-1 to +10) | +0 (+0 to +0) | +1 (+0 to +2) |
| hit@1 | Driver | +0 (+0 to +0) | +54 (+47 to +61) * | +50 (+43 to +58) * | +24 (+18 to +31) * | +0 (+0 to +0) | +34 (+25 to +43) * |
| hit@1 | Wi-Fi | +0 (+0 to +0) | +0 (-9 to +9) | +2 (-8 to +11) | -11 (-23 to +0) | +0 (+0 to +0) | -17 (-27 to -7) * |
| hit@1 | Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | -4 (-12 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

#### (a) Given the true issue, target = support team: all methods, validation tickets with a known label (95% intervals, 1,000 resamples of PCs; paired differences in points; * = interval excludes 0)

| method | tickets | hit@1 | hit@3 | MRR | hit@1 minus B1 | hit@3 minus B1 | hit@1 minus G1 | hit@3 minus G1 | MRR minus B1 | MRR minus G1 |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 issue popularity | 1305 | 24.2% (21.9 to 26.7) | 46.3% (43.2 to 49.3) | 0.394 (0.373 to 0.416) |  |  | -0.8 (-1.7 to -0.1) * | -7.4 (-9.4 to -5.5) * |  | -0.032 (-0.042 to -0.025) * |
| B2 issue + model popularity | 1305 | 50.0% (46.8 to 52.8) | 69.6% (66.6 to 72.2) | 0.619 (0.592 to 0.643) | +25.7 (+22.6 to +28.8) * | +23.3 (+20.5 to +25.9) * | +25.0 (+21.7 to +28.2) * | +15.9 (+13.2 to +18.7) * | +0.224 (+0.201 to +0.246) * | +0.192 (+0.168 to +0.215) * |
| B3 the PC's own last | 1305 | 53.3% (50.2 to 56.0) | 71.6% (68.9 to 74.0) | 0.644 (0.618 to 0.666) | +29.0 (+26.0 to +32.3) * | +25.3 (+22.5 to +28.0) * | +28.3 (+25.2 to +31.6) * | +17.9 (+15.3 to +20.5) * | +0.250 (+0.228 to +0.272) * | +0.217 (+0.195 to +0.239) * |
| B4 vote of 5 nearest (FAISS) | 1305 | 48.7% (45.7 to 51.3) | 62.7% (59.8 to 65.3) | 0.580 (0.555 to 0.603) | +24.4 (+21.5 to +27.6) * | +16.4 (+13.8 to +19.1) * | +23.7 (+20.7 to +26.8) * | +9.0 (+6.3 to +11.9) * | +0.186 (+0.164 to +0.209) * | +0.153 (+0.132 to +0.176) * |
| G1 PageRank | 1305 | 25.0% (22.5 to 27.6) | 53.7% (50.8 to 56.7) | 0.427 (0.404 to 0.449) | +0.8 (+0.1 to +1.7) * | +7.4 (+5.5 to +9.4) * |  |  | +0.032 (+0.025 to +0.042) * |  |
| G2 PageRank + SHAP families | 1305 | 25.0% (22.5 to 27.6) | 53.8% (50.9 to 56.7) | 0.427 (0.404 to 0.448) | +0.8 (+0.1 to +1.7) * | +7.5 (+5.6 to +9.4) * | +0.0 (+0.0 to +0.0) | +0.1 (-0.2 to +0.3) | +0.032 (+0.025 to +0.042) * | -0.000 (-0.001 to +0.000) |
| G3 node2vec | 1305 | 12.1% (10.0 to 14.1) | 16.2% (13.7 to 18.5) | 0.174 (0.152 to 0.194) | -12.1 (-14.8 to -9.6) * | -30.1 (-33.4 to -26.8) * | -12.9 (-15.3 to -10.4) * | -37.5 (-40.8 to -34.4) * | -0.221 (-0.246 to -0.196) * | -0.253 (-0.277 to -0.230) * |

##### hit@3 per issue, target = support team

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 573 | 26% (22 to 30) | 68% (64 to 72) | 70% (66 to 74) | 57% (53 to 62) | 40% (36 to 44) | 40% (36 to 44) | 12% (9 to 15) |
| Freezing | 105 | 60% (50 to 70) | 77% (68 to 85) | 77% (68 to 85) | 62% (51 to 72) | 62% (52 to 71) | 62% (52 to 71) | 1% (0 to 3) |
| Crash | 69 | 64% (52 to 75) | 68% (57 to 80) | 68% (57 to 80) | 58% (47 to 70) | 64% (52 to 75) | 64% (52 to 75) | 0% (0 to 0) |
| Boot | 116 | 34% (24 to 43) | 50% (40 to 61) | 56% (45 to 67) | 53% (43 to 62) | 41% (30 to 51) | 41% (30 to 51) | 7% (0 to 16) |
| Disk | 153 | 78% (71 to 84) | 80% (73 to 86) | 80% (74 to 86) | 80% (74 to 87) | 79% (72 to 86) | 79% (72 to 86) | 65% (58 to 73) |
| Driver | 194 | 64% (56 to 70) | 78% (71 to 84) | 79% (73 to 85) | 72% (65 to 78) | 64% (56 to 70) | 64% (56 to 70) | 17% (11 to 23) |
| Wi-Fi | 67 | 76% (64 to 87) | 75% (63 to 85) | 75% (63 to 85) | 70% (57 to 81) | 78% (66 to 88) | 78% (66 to 88) | 1% (0 to 5) |
| Battery | 28 | 50% (32 to 68) | 43% (26 to 61) | 43% (26 to 61) | 46% (27 to 66) | 64% (46 to 80) | 64% (46 to 80) | 0% (0 to 0) |

##### hit@1 per issue, target = support team

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 573 | 15% (12 to 18) | 46% (42 to 50) | 51% (47 to 55) | 46% (42 to 50) | 15% (12 to 18) | 15% (12 to 18) | 7% (5 to 10) |
| Freezing | 105 | 29% (19 to 38) | 53% (42 to 63) | 53% (43 to 63) | 51% (41 to 61) | 29% (19 to 38) | 29% (19 to 38) | 0% (0 to 0) |
| Crash | 69 | 30% (20 to 42) | 38% (26 to 50) | 41% (29 to 52) | 29% (18 to 40) | 30% (20 to 42) | 30% (20 to 42) | 0% (0 to 0) |
| Boot | 116 | 20% (13 to 28) | 39% (29 to 49) | 45% (34 to 55) | 37% (27 to 47) | 27% (17 to 37) | 27% (17 to 37) | 6% (0 to 15) |
| Disk | 153 | 65% (57 to 73) | 70% (62 to 78) | 71% (64 to 79) | 73% (66 to 81) | 65% (58 to 73) | 65% (58 to 73) | 65% (58 to 73) |
| Driver | 194 | 9% (5 to 13) | 59% (52 to 66) | 62% (54 to 69) | 54% (47 to 61) | 9% (5 to 13) | 9% (5 to 13) | 5% (1 to 8) |
| Wi-Fi | 67 | 54% (41 to 67) | 54% (41 to 67) | 51% (38 to 64) | 49% (36 to 61) | 54% (41 to 67) | 54% (41 to 67) | 1% (0 to 5) |
| Battery | 28 | 11% (0 to 24) | 14% (3 to 28) | 18% (4 to 34) | 14% (3 to 28) | 11% (0 to 24) | 11% (0 to 24) | 0% (0 to 0) |

##### MRR per issue, target = support team

| issue | tickets | B1 | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Slow | 573 | 0.28 | 0.59 | 0.63 | 0.54 | 0.32 | 0.32 | 0.12 |
| Freezing | 105 | 0.48 | 0.67 | 0.67 | 0.58 | 0.49 | 0.49 | 0.07 |
| Crash | 69 | 0.50 | 0.53 | 0.55 | 0.46 | 0.49 | 0.49 | 0.02 |
| Boot | 116 | 0.31 | 0.48 | 0.54 | 0.47 | 0.40 | 0.40 | 0.09 |
| Disk | 153 | 0.72 | 0.76 | 0.77 | 0.77 | 0.73 | 0.73 | 0.66 |
| Driver | 194 | 0.34 | 0.70 | 0.72 | 0.66 | 0.38 | 0.38 | 0.17 |
| Wi-Fi | 67 | 0.66 | 0.66 | 0.64 | 0.62 | 0.66 | 0.66 | 0.04 |
| Battery | 28 | 0.37 | 0.36 | 0.38 | 0.37 | 0.40 | 0.40 | 0.04 |

##### Paired difference against B1 (points), per issue, target = support team

| measure | issue | B2 | B3 | B4 | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | +23 (+21 to +26) * | +25 (+22 to +28) * | +16 (+14 to +19) * | +7 (+5 to +9) * | +8 (+6 to +9) * | -30 (-33 to -27) * |
| hit@3 | Slow | +41 (+37 to +46) * | +44 (+39 to +48) * | +31 (+27 to +36) * | +14 (+10 to +18) * | +14 (+10 to +18) * | -14 (-19 to -10) * |
| hit@3 | Freezing | +17 (+10 to +25) * | +17 (+10 to +25) * | +2 (-6 to +10) | +2 (+0 to +5) | +2 (+0 to +5) | -59 (-69 to -49) * |
| hit@3 | Crash | +4 (-3 to +12) | +4 (-5 to +13) | -6 (-16 to +4) | +0 (+0 to +0) | +0 (+0 to +0) | -64 (-75 to -52) * |
| hit@3 | Boot | +16 (+7 to +26) * | +22 (+12 to +34) * | +20 (+9 to +31) * | +7 (-2 to +17) | +7 (-2 to +17) | -27 (-41 to -12) * |
| hit@3 | Disk | +2 (+0 to +4) | +3 (+1 to +6) * | +3 (+1 to +5) * | +1 (+0 to +4) | +1 (+0 to +4) | -12 (-19 to -7) * |
| hit@3 | Driver | +14 (+8 to +20) * | +15 (+10 to +21) * | +8 (+3 to +13) * | +0 (+0 to +0) | +0 (+0 to +0) | -47 (-54 to -39) * |
| hit@3 | Wi-Fi | -1 (-5 to +0) | -1 (-5 to +0) | -6 (-17 to +4) | +1 (+0 to +5) | +1 (+0 to +5) | -75 (-86 to -62) * |
| hit@3 | Battery | -7 (-24 to +11) | -7 (-24 to +11) | -4 (-22 to +15) | +14 (-5 to +35) | +14 (-5 to +35) | -50 (-68 to -32) * |
| hit@1 | TOTAL | +26 (+23 to +29) * | +29 (+26 to +32) * | +24 (+22 to +28) * | +1 (+0 to +2) * | +1 (+0 to +2) * | -12 (-15 to -10) * |
| hit@1 | Slow | +31 (+25 to +36) * | +36 (+30 to +41) * | +31 (+26 to +36) * | +0 (+0 to +1) | +0 (+0 to +1) | -8 (-12 to -4) * |
| hit@1 | Freezing | +25 (+15 to +35) * | +25 (+15 to +35) * | +23 (+10 to +35) * | +0 (+0 to +0) | +0 (+0 to +0) | -29 (-38 to -19) * |
| hit@1 | Crash | +7 (-3 to +18) | +10 (-1 to +21) | -1 (-14 to +10) | +0 (+0 to +0) | +0 (+0 to +0) | -30 (-42 to -20) * |
| hit@1 | Boot | +19 (+9 to +29) * | +25 (+14 to +37) * | +17 (+6 to +29) * | +7 (+0 to +16) | +7 (+0 to +16) | -14 (-25 to -1) * |
| hit@1 | Disk | +5 (+0 to +11) | +7 (+2 to +12) * | +8 (+4 to +15) * | +1 (+0 to +2) | +1 (+0 to +2) | +1 (+0 to +2) |
| hit@1 | Driver | +51 (+43 to +57) * | +53 (+46 to +60) * | +45 (+38 to +52) * | +0 (+0 to +0) | +0 (+0 to +0) | -4 (-9 to +1) |
| hit@1 | Wi-Fi | +0 (-4 to +4) | -3 (-9 to +3) | -4 (-18 to +9) | +0 (+0 to +0) | +0 (+0 to +0) | -52 (-66 to -39) * |
| hit@1 | Battery | +4 (+0 to +13) | +7 (+0 to +19) | +4 (-8 to +17) | +0 (+0 to +0) | +0 (+0 to +0) | -11 (-24 to +0) |

##### Paired difference against G1 (points), per issue, target = support team

| measure | issue | B1 | B2 | B3 | B4 | G2 | G3 |
|---|---|---|---|---|---|---|---|
| hit@3 | TOTAL | -7 (-9 to -5) * | +16 (+13 to +19) * | +18 (+15 to +20) * | +9 (+6 to +12) * | +0 (-0 to +0) | -38 (-41 to -34) * |
| hit@3 | Slow | -14 (-18 to -10) * | +27 (+23 to +32) * | +30 (+25 to +35) * | +17 (+12 to +22) * | +0 (-0 to +1) | -28 (-33 to -23) * |
| hit@3 | Freezing | -2 (-5 to +0) | +15 (+9 to +23) * | +15 (+9 to +23) * | +0 (-8 to +7) | +0 (+0 to +0) | -61 (-70 to -51) * |
| hit@3 | Crash | +0 (+0 to +0) | +4 (-3 to +12) | +4 (-5 to +13) | -6 (-16 to +4) | +0 (+0 to +0) | -64 (-75 to -52) * |
| hit@3 | Boot | -7 (-17 to +2) | +9 (-4 to +22) | +16 (+7 to +25) * | +13 (+4 to +22) * | +0 (+0 to +0) | -34 (-43 to -24) * |
| hit@3 | Disk | -1 (-4 to +0) | +1 (-2 to +4) | +1 (-1 to +4) | +1 (-1 to +4) | +0 (+0 to +0) | -14 (-20 to -9) * |
| hit@3 | Driver | +0 (+0 to +0) | +14 (+8 to +20) * | +15 (+10 to +21) * | +8 (+3 to +13) * | +0 (+0 to +0) | -47 (-54 to -39) * |
| hit@3 | Wi-Fi | -1 (-5 to +0) | -3 (-7 to +0) | -3 (-7 to +0) | -7 (-19 to +3) | +0 (+0 to +0) | -76 (-87 to -64) * |
| hit@3 | Battery | -14 (-35 to +5) | -21 (-44 to +3) | -21 (-44 to +3) | -18 (-40 to +5) | +0 (+0 to +0) | -64 (-80 to -46) * |
| hit@1 | TOTAL | -1 (-2 to -0) * | +25 (+22 to +28) * | +28 (+25 to +32) * | +24 (+21 to +27) * | +0 (+0 to +0) | -13 (-15 to -10) * |
| hit@1 | Slow | -0 (-1 to +0) | +31 (+25 to +35) * | +35 (+30 to +40) * | +31 (+26 to +36) * | +0 (+0 to +0) | -8 (-12 to -4) * |
| hit@1 | Freezing | +0 (+0 to +0) | +25 (+15 to +35) * | +25 (+15 to +35) * | +23 (+10 to +35) * | +0 (+0 to +0) | -29 (-38 to -19) * |
| hit@1 | Crash | +0 (+0 to +0) | +7 (-3 to +18) | +10 (-1 to +21) | -1 (-14 to +10) | +0 (+0 to +0) | -30 (-42 to -20) * |
| hit@1 | Boot | -7 (-16 to +0) | +12 (-1 to +25) | +18 (+9 to +27) * | +10 (+2 to +20) * | +0 (+0 to +0) | -21 (-29 to -14) * |
| hit@1 | Disk | -1 (-2 to +0) | +5 (-1 to +10) | +6 (+2 to +11) * | +8 (+3 to +14) * | +0 (+0 to +0) | +0 (+0 to +0) |
| hit@1 | Driver | +0 (+0 to +0) | +51 (+43 to +57) * | +53 (+46 to +60) * | +45 (+38 to +52) * | +0 (+0 to +0) | -4 (-9 to +1) |
| hit@1 | Wi-Fi | +0 (+0 to +0) | +0 (-4 to +4) | -3 (-9 to +3) | -4 (-18 to +9) | +0 (+0 to +0) | -52 (-66 to -39) * |
| hit@1 | Battery | +0 (+0 to +0) | +4 (+0 to +13) | +7 (+0 to +19) | +4 (-8 to +17) | +0 (+0 to +0) | -11 (-24 to +0) |

## Further paired differences

#### Further paired differences, given the true issue (points; * = interval excludes 0)

| target | contrast | hit@1 | hit@3 | MRR |
|---|---|---|---|---|
| 11 resolution classes | B3 minus B2 | +1.4 (-0.6 to +3.6) | -0.1 (-1.3 to +1.5) | +0.009 (-0.005 to +0.025) |
| 11 resolution classes | B2 minus G1 | +0.8 (-3.3 to +5.1) | +6.7 (+2.8 to +10.2) * | +0.014 (-0.017 to +0.042) |
| 11 resolution classes | B3 minus G1 | +2.2 (-1.8 to +6.1) | +6.6 (+3.1 to +9.9) * | +0.022 (-0.005 to +0.050) |
| 11 resolution classes | G2 minus G1 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | -0.000 (-0.001 to +0.000) |
| 11 resolution classes | B4 minus B2 | -0.5 (-4.6 to +3.9) | -9.2 (-13.4 to -5.1) * | -0.019 (-0.048 to +0.014) |
| fix types (close notes) | B3 minus B2 | +0.0 (-1.3 to +1.4) | +1.0 (+0.2 to +2.0) * | +0.002 (-0.007 to +0.012) |
| fix types (close notes) | B2 minus G1 | +10.4 (+7.9 to +12.9) * | +4.1 (+1.4 to +6.9) * | +0.086 (+0.066 to +0.106) * |
| fix types (close notes) | B3 minus G1 | +10.4 (+8.0 to +12.8) * | +5.1 (+2.6 to +7.9) * | +0.088 (+0.071 to +0.106) * |
| fix types (close notes) | G2 minus G1 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | -0.000 (-0.000 to +0.000) |
| fix types (close notes) | B4 minus B2 | -8.1 (-10.9 to -5.0) * | -9.9 (-13.0 to -6.6) * | -0.080 (-0.102 to -0.057) * |
| support team | B3 minus B2 | +3.3 (+2.1 to +4.6) * | +2.0 (+1.1 to +3.0) * | +0.025 (+0.016 to +0.035) * |
| support team | B2 minus G1 | +25.0 (+21.7 to +28.2) * | +15.9 (+13.2 to +18.7) * | +0.192 (+0.168 to +0.215) * |
| support team | B3 minus G1 | +28.3 (+25.2 to +31.6) * | +17.9 (+15.3 to +20.5) * | +0.217 (+0.195 to +0.239) * |
| support team | G2 minus G1 | +0.0 (+0.0 to +0.0) | +0.1 (-0.2 to +0.3) | -0.000 (-0.001 to +0.000) |
| support team | B4 minus B2 | -1.3 (-4.0 to +1.4) | -6.9 (-9.3 to -4.4) * | -0.039 (-0.058 to -0.017) * |

## End to end

#### (b) End to end, issue named in the top 3, target = 11 resolution classes (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 3 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  | top-3 tickets minus B1 | top-3 tickets minus G1 | top-3 hours minus B1 |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 1,158 (1,084 to 1,235) | 568 | 267 (231 to 304) | 5,967 (4,190 to 8,021) | 93 (74 to 114) | 3,081 (1,746 to 4,644) |  | -25 (-39 to -13) * |  |
| direct | B2 issue + model popularity | 1,158 (1,084 to 1,235) | 568 | 336 (297 to 378) | 6,400 (4,533 to 8,478) | 128 (104 to 155) | 4,051 (2,401 to 5,878) | +69 (+44 to +95) * | +44 (+21 to +67) * | +433 (-714 to +1,519) |
| direct | B3 the PC's own last | 1,158 (1,084 to 1,235) | 568 | 330 (291 to 374) | 6,398 (4,532 to 8,475) | 135 (110 to 162) | 3,940 (2,312 to 5,821) | +63 (+37 to +89) * | +38 (+15 to +62) * | +431 (-715 to +1,515) |
| direct | B4 vote of 5 nearest (FAISS) | 1,158 (1,084 to 1,235) | 568 | 271 (238 to 312) | 5,977 (4,218 to 8,032) | 126 (103 to 151) | 3,647 (2,227 to 5,309) | +4 (-22 to +32) | -21 (-46 to +7) | +10 (-769 to +741) |
| direct | G1 PageRank | 1,158 (1,084 to 1,235) | 568 | 292 (255 to 334) | 5,974 (4,200 to 8,030) | 110 (88 to 130) | 3,689 (2,316 to 5,346) | +25 (+13 to +39) * |  | +8 (+4 to +13) * |
| direct | G2 PageRank + SHAP families | 1,158 (1,084 to 1,235) | 568 | 292 (255 to 334) | 5,974 (4,200 to 8,030) | 110 (88 to 130) | 3,689 (2,316 to 5,346) | +25 (+13 to +39) * | +0 (+0 to +0) | +8 (+4 to +13) * |
| direct | G3 node2vec | 1,158 (1,084 to 1,235) | 568 | 192 (163 to 224) | 6,611 (4,184 to 9,410) | 90 (71 to 113) | 3,082 (1,748 to 4,634) | -75 (-105 to -46) * | -100 (-132 to -71) * | +644 (-1,436 to +3,070) |
| mixed | B1 issue popularity | 1,139 (1,067 to 1,217) | 568 | 258 (223 to 295) | 5,497 (3,802 to 7,433) | 90 (73 to 111) | 3,006 (1,722 to 4,668) |  | -25 (-39 to -13) * |  |
| mixed | B2 issue + model popularity | 1,139 (1,067 to 1,217) | 568 | 326 (288 to 368) | 6,597 (4,597 to 8,803) | 119 (97 to 144) | 4,013 (2,450 to 5,931) | +68 (+42 to +94) * | +43 (+20 to +67) * | +1,100 (-241 to +2,429) |
| mixed | B3 the PC's own last | 1,139 (1,067 to 1,217) | 568 | 320 (282 to 362) | 6,595 (4,596 to 8,800) | 126 (101 to 153) | 3,902 (2,351 to 5,819) | +62 (+36 to +88) * | +37 (+13 to +61) * | +1,098 (-243 to +2,426) |
| mixed | B4 vote of 5 nearest (FAISS) | 1,139 (1,067 to 1,217) | 568 | 259 (229 to 298) | 5,485 (3,819 to 7,426) | 121 (98 to 145) | 3,641 (2,184 to 5,388) | +1 (-26 to +28) | -24 (-48 to +3) | -12 (-802 to +716) |
| mixed | G1 PageRank | 1,139 (1,067 to 1,217) | 568 | 283 (246 to 324) | 5,504 (3,808 to 7,440) | 109 (88 to 130) | 3,615 (2,216 to 5,351) | +25 (+13 to +39) * |  | +8 (+4 to +13) * |
| mixed | G2 PageRank + SHAP families | 1,139 (1,067 to 1,217) | 568 | 283 (246 to 324) | 5,504 (3,808 to 7,440) | 109 (88 to 130) | 3,615 (2,216 to 5,351) | +25 (+13 to +39) * | +0 (+0 to +0) | +8 (+4 to +13) * |
| mixed | G3 node2vec | 1,139 (1,067 to 1,217) | 568 | 185 (156 to 217) | 7,011 (4,545 to 9,955) | 81 (63 to 104) | 3,081 (1,832 to 4,687) | -73 (-103 to -44) * | -98 (-130 to -67) * | +1,514 (-666 to +4,019) |

#### (b) End to end, issue named in the top 1, target = 11 resolution classes (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 1 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  |
|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 786 (725 to 850) | 568 | 185 (157 to 215) | 4,046 (2,563 to 5,837) | 62 (46 to 78) | 1,847 (884 to 3,077) |
| direct | B2 issue + model popularity | 786 (725 to 850) | 568 | 219 (189 to 252) | 4,672 (3,101 to 6,470) | 80 (62 to 99) | 3,063 (1,716 to 4,814) |
| direct | B3 the PC's own last | 786 (725 to 850) | 568 | 215 (184 to 247) | 4,670 (3,100 to 6,469) | 93 (72 to 115) | 3,109 (1,786 to 4,793) |
| direct | B4 vote of 5 nearest (FAISS) | 786 (725 to 850) | 568 | 172 (146 to 201) | 3,901 (2,472 to 5,575) | 76 (57 to 96) | 2,491 (1,285 to 3,914) |
| direct | G1 PageRank | 786 (725 to 850) | 568 | 198 (169 to 230) | 4,051 (2,566 to 5,843) | 66 (49 to 83) | 2,181 (1,078 to 3,433) |
| direct | G2 PageRank + SHAP families | 786 (725 to 850) | 568 | 198 (169 to 230) | 4,051 (2,566 to 5,843) | 66 (49 to 83) | 2,181 (1,078 to 3,433) |
| direct | G3 node2vec | 786 (725 to 850) | 568 | 119 (95 to 144) | 2,905 (1,608 to 4,612) | 55 (40 to 71) | 1,824 (833 to 3,061) |
| mixed | B1 issue popularity | 766 (705 to 830) | 568 | 166 (139 to 195) | 3,694 (2,253 to 5,420) | 56 (42 to 71) | 1,807 (772 to 3,142) |
| mixed | B2 issue + model popularity | 766 (705 to 830) | 568 | 208 (179 to 242) | 4,876 (3,123 to 6,669) | 77 (59 to 96) | 3,148 (1,728 to 4,845) |
| mixed | B3 the PC's own last | 766 (705 to 830) | 568 | 203 (174 to 236) | 4,874 (3,122 to 6,668) | 84 (66 to 105) | 3,147 (1,696 to 4,836) |
| mixed | B4 vote of 5 nearest (FAISS) | 766 (705 to 830) | 568 | 167 (142 to 199) | 3,761 (2,339 to 5,446) | 76 (57 to 97) | 2,575 (1,283 to 4,097) |
| mixed | G1 PageRank | 766 (705 to 830) | 568 | 175 (149 to 206) | 3,697 (2,254 to 5,424) | 69 (53 to 87) | 2,194 (1,026 to 3,551) |
| mixed | G2 PageRank + SHAP families | 766 (705 to 830) | 568 | 175 (149 to 206) | 3,697 (2,254 to 5,424) | 69 (53 to 87) | 2,194 (1,026 to 3,551) |
| mixed | G3 node2vec | 766 (705 to 830) | 568 | 121 (98 to 146) | 3,660 (2,104 to 5,490) | 53 (39 to 70) | 1,947 (878 to 3,250) |

#### (b) End to end, issue named in the top 3, target = fix types (close notes) (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 3 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  | top-3 tickets minus B1 | top-3 tickets minus G1 | top-3 hours minus B1 |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 1,158 (1,084 to 1,235) | 965 | 385 (346 to 427) | 7,210 (5,378 to 9,304) | 172 (146 to 201) | 4,394 (3,115 to 5,819) |  | -32 (-47 to -18) * |  |
| direct | B2 issue + model popularity | 1,158 (1,084 to 1,235) | 965 | 470 (424 to 517) | 9,524 (7,473 to 11,881) | 331 (293 to 372) | 5,930 (4,378 to 7,717) | +85 (+56 to +114) * | +53 (+25 to +82) * | +2,315 (+633 to +4,058) * |
| direct | B3 the PC's own last | 1,158 (1,084 to 1,235) | 965 | 477 (429 to 524) | 9,676 (7,604 to 11,975) | 326 (288 to 369) | 5,986 (4,421 to 7,728) | +92 (+63 to +121) * | +60 (+32 to +88) * | +2,466 (+733 to +4,217) * |
| direct | B4 vote of 5 nearest (FAISS) | 1,158 (1,084 to 1,235) | 965 | 341 (304 to 378) | 9,219 (7,269 to 11,609) | 244 (211 to 276) | 6,941 (5,190 to 9,075) | -44 (-78 to -11) * | -76 (-111 to -43) * | +2,009 (+352 to +3,876) * |
| direct | G1 PageRank | 1,158 (1,084 to 1,235) | 965 | 417 (375 to 462) | 7,574 (5,652 to 9,617) | 200 (172 to 229) | 4,503 (3,175 to 6,040) | +32 (+18 to +47) * |  | +365 (+14 to +1,004) * |
| direct | G2 PageRank + SHAP families | 1,158 (1,084 to 1,235) | 965 | 417 (375 to 462) | 7,574 (5,652 to 9,617) | 200 (172 to 229) | 4,503 (3,175 to 6,040) | +32 (+18 to +47) * | +0 (+0 to +0) | +365 (+14 to +1,004) * |
| direct | G3 node2vec | 1,158 (1,084 to 1,235) | 965 | 299 (261 to 338) | 7,170 (5,337 to 9,160) | 233 (201 to 265) | 4,365 (3,233 to 5,648) | -86 (-120 to -54) * | -118 (-151 to -89) * | -40 (-1,567 to +1,349) |
| mixed | B1 issue popularity | 1,139 (1,067 to 1,217) | 965 | 361 (323 to 404) | 7,467 (5,508 to 9,695) | 154 (129 to 182) | 4,571 (3,234 to 5,988) |  | -33 (-48 to -19) * |  |
| mixed | B2 issue + model popularity | 1,139 (1,067 to 1,217) | 965 | 456 (409 to 502) | 10,000 (7,775 to 12,492) | 317 (280 to 359) | 5,742 (4,230 to 7,534) | +95 (+65 to +126) * | +62 (+33 to +90) * | +2,533 (+624 to +4,485) * |
| mixed | B3 the PC's own last | 1,139 (1,067 to 1,217) | 965 | 462 (415 to 508) | 10,009 (7,790 to 12,498) | 311 (272 to 351) | 5,656 (4,138 to 7,378) | +101 (+71 to +131) * | +68 (+40 to +96) * | +2,542 (+632 to +4,487) * |
| mixed | B4 vote of 5 nearest (FAISS) | 1,139 (1,067 to 1,217) | 965 | 324 (284 to 362) | 8,857 (6,797 to 11,252) | 228 (196 to 260) | 6,357 (4,705 to 8,357) | -37 (-70 to -7) * | -70 (-105 to -40) * | +1,390 (-371 to +3,281) |
| mixed | G1 PageRank | 1,139 (1,067 to 1,217) | 965 | 394 (351 to 440) | 7,831 (5,791 to 10,064) | 180 (153 to 208) | 4,359 (3,024 to 5,885) | +33 (+19 to +48) * |  | +364 (+14 to +1,003) * |
| mixed | G2 PageRank + SHAP families | 1,139 (1,067 to 1,217) | 965 | 394 (351 to 440) | 7,831 (5,791 to 10,064) | 180 (153 to 208) | 4,359 (3,024 to 5,885) | +33 (+19 to +48) * | +0 (+0 to +0) | +364 (+14 to +1,003) * |
| mixed | G3 node2vec | 1,139 (1,067 to 1,217) | 965 | 282 (245 to 319) | 7,304 (5,427 to 9,421) | 216 (185 to 248) | 4,263 (3,139 to 5,525) | -79 (-113 to -47) * | -112 (-146 to -83) * | -163 (-1,745 to +1,374) |

#### (b) End to end, issue named in the top 1, target = fix types (close notes) (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 1 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  |
|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 786 (725 to 850) | 965 | 268 (232 to 303) | 5,928 (4,141 to 7,820) | 139 (114 to 166) | 4,054 (2,793 to 5,486) |
| direct | B2 issue + model popularity | 786 (725 to 850) | 965 | 328 (289 to 364) | 7,426 (5,618 to 9,483) | 231 (198 to 263) | 4,957 (3,536 to 6,503) |
| direct | B3 the PC's own last | 786 (725 to 850) | 965 | 333 (292 to 369) | 7,435 (5,620 to 9,496) | 229 (195 to 261) | 4,748 (3,358 to 6,270) |
| direct | B4 vote of 5 nearest (FAISS) | 786 (725 to 850) | 965 | 239 (206 to 271) | 6,847 (5,096 to 8,823) | 179 (152 to 207) | 5,324 (3,706 to 7,207) |
| direct | G1 PageRank | 786 (725 to 850) | 965 | 282 (246 to 318) | 5,979 (4,196 to 7,871) | 151 (126 to 177) | 3,878 (2,673 to 5,303) |
| direct | G2 PageRank + SHAP families | 786 (725 to 850) | 965 | 282 (246 to 318) | 5,979 (4,196 to 7,871) | 151 (126 to 177) | 3,878 (2,673 to 5,303) |
| direct | G3 node2vec | 786 (725 to 850) | 965 | 219 (187 to 252) | 5,808 (4,202 to 7,621) | 172 (145 to 200) | 4,085 (2,966 to 5,392) |
| mixed | B1 issue popularity | 766 (705 to 830) | 965 | 241 (209 to 276) | 5,482 (3,848 to 7,311) | 122 (99 to 148) | 3,723 (2,472 to 5,106) |
| mixed | B2 issue + model popularity | 766 (705 to 830) | 965 | 296 (259 to 333) | 7,404 (5,552 to 9,475) | 202 (172 to 235) | 4,397 (3,042 to 5,915) |
| mixed | B3 the PC's own last | 766 (705 to 830) | 965 | 301 (264 to 339) | 7,412 (5,563 to 9,484) | 197 (165 to 230) | 4,186 (2,869 to 5,671) |
| mixed | B4 vote of 5 nearest (FAISS) | 766 (705 to 830) | 965 | 221 (189 to 252) | 5,825 (4,207 to 7,648) | 163 (137 to 192) | 4,501 (3,010 to 6,137) |
| mixed | G1 PageRank | 766 (705 to 830) | 965 | 250 (216 to 285) | 5,505 (3,875 to 7,349) | 139 (115 to 165) | 3,548 (2,386 to 5,018) |
| mixed | G2 PageRank + SHAP families | 766 (705 to 830) | 965 | 250 (216 to 285) | 5,505 (3,875 to 7,349) | 139 (115 to 165) | 3,548 (2,386 to 5,018) |
| mixed | G3 node2vec | 766 (705 to 830) | 965 | 195 (164 to 227) | 5,692 (4,062 to 7,578) | 148 (121 to 175) | 3,751 (2,622 to 5,038) |

#### (b) End to end, issue named in the top 3, target = support team (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 3 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  | top-3 tickets minus B1 | top-3 tickets minus G1 | top-3 hours minus B1 |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 1,158 (1,084 to 1,235) | 983 | 407 (365 to 451) | 12,812 (9,961 to 15,785) | 183 (153 to 210) | 5,373 (3,905 to 6,908) |  | -62 (-83 to -43) * |  |
| direct | B2 issue + model popularity | 1,158 (1,084 to 1,235) | 983 | 639 (585 to 701) | 20,217 (16,542 to 23,982) | 480 (431 to 532) | 12,379 (9,629 to 15,175) | +232 (+198 to +271) * | +170 (+139 to +207) * | +7,405 (+4,917 to +10,094) * |
| direct | B3 the PC's own last | 1,158 (1,084 to 1,235) | 983 | 656 (603 to 716) | 20,305 (16,629 to 24,071) | 512 (463 to 566) | 12,824 (9,943 to 15,768) | +249 (+215 to +288) * | +187 (+156 to +223) * | +7,493 (+5,032 to +10,246) * |
| direct | B4 vote of 5 nearest (FAISS) | 1,158 (1,084 to 1,235) | 983 | 564 (514 to 620) | 15,395 (12,447 to 18,280) | 472 (425 to 522) | 12,817 (10,051 to 15,708) | +157 (+129 to +190) * | +95 (+62 to +127) * | +2,583 (+777 to +4,366) * |
| direct | G1 PageRank | 1,158 (1,084 to 1,235) | 983 | 469 (424 to 519) | 14,522 (11,551 to 17,676) | 183 (153 to 210) | 5,373 (3,905 to 6,908) | +62 (+43 to +83) * |  | +1,711 (+110 to +3,418) * |
| direct | G2 PageRank + SHAP families | 1,158 (1,084 to 1,235) | 983 | 470 (424 to 520) | 14,550 (11,569 to 17,729) | 183 (153 to 210) | 5,373 (3,905 to 6,908) | +63 (+44 to +84) * | +1 (-2 to +4) | +1,738 (+121 to +3,417) * |
| direct | G3 node2vec | 1,158 (1,084 to 1,235) | 983 | 191 (160 to 221) | 3,765 (2,527 to 5,109) | 143 (117 to 168) | 3,200 (2,221 to 4,358) | -216 (-251 to -182) * | -278 (-319 to -244) * | -9,047 (-11,833 to -6,400) * |
| mixed | B1 issue popularity | 1,139 (1,067 to 1,217) | 983 | 384 (343 to 428) | 12,279 (9,661 to 15,397) | 172 (143 to 199) | 5,127 (3,763 to 6,697) |  | -66 (-86 to -47) * |  |
| mixed | B2 issue + model popularity | 1,139 (1,067 to 1,217) | 983 | 635 (581 to 696) | 20,464 (16,530 to 24,431) | 470 (422 to 526) | 12,370 (9,522 to 15,196) | +251 (+217 to +290) * | +185 (+155 to +220) * | +8,185 (+5,635 to +10,984) * |
| mixed | B3 the PC's own last | 1,139 (1,067 to 1,217) | 983 | 651 (596 to 711) | 20,551 (16,638 to 24,631) | 499 (452 to 555) | 12,570 (9,752 to 15,489) | +267 (+232 to +308) * | +201 (+170 to +238) * | +8,273 (+5,747 to +11,079) * |
| mixed | B4 vote of 5 nearest (FAISS) | 1,139 (1,067 to 1,217) | 983 | 550 (499 to 607) | 14,556 (11,808 to 17,646) | 460 (413 to 511) | 11,745 (9,238 to 14,542) | +166 (+138 to +201) * | +100 (+68 to +132) * | +2,278 (+358 to +4,146) * |
| mixed | G1 PageRank | 1,139 (1,067 to 1,217) | 983 | 450 (405 to 501) | 14,571 (11,738 to 17,851) | 172 (143 to 199) | 5,127 (3,763 to 6,697) | +66 (+47 to +86) * |  | +2,293 (+748 to +3,944) * |
| mixed | G2 PageRank + SHAP families | 1,139 (1,067 to 1,217) | 983 | 451 (407 to 502) | 14,599 (11,738 to 17,860) | 172 (143 to 199) | 5,127 (3,763 to 6,697) | +67 (+48 to +88) * | +1 (-2 to +4) | +2,320 (+774 to +3,973) * |
| mixed | G3 node2vec | 1,139 (1,067 to 1,217) | 983 | 182 (152 to 212) | 3,685 (2,455 to 5,031) | 136 (111 to 160) | 3,121 (2,153 to 4,284) | -202 (-239 to -170) * | -268 (-310 to -234) * | -8,594 (-11,264 to -6,121) * |

#### (b) End to end, issue named in the top 1, target = support team (frame world, tickets and hours; paired differences * = interval excludes 0)

| architecture | method | named in the top 1 (tickets) | scorable with a known label | right label in the method's top 3: tickets | hours | right label first: tickets | hours  |
|---|---|---|---|---|---|---|---|
| direct | B1 issue popularity | 786 (725 to 850) | 983 | 293 (254 to 332) | 8,356 (6,366 to 10,483) | 150 (123 to 176) | 4,224 (3,022 to 5,553) |
| direct | B2 issue + model popularity | 786 (725 to 850) | 983 | 462 (413 to 514) | 13,192 (10,687 to 16,183) | 356 (311 to 399) | 8,177 (6,230 to 10,272) |
| direct | B3 the PC's own last | 786 (725 to 850) | 983 | 476 (424 to 526) | 13,280 (10,771 to 16,299) | 384 (340 to 428) | 8,740 (6,712 to 10,874) |
| direct | B4 vote of 5 nearest (FAISS) | 786 (725 to 850) | 983 | 417 (370 to 462) | 10,683 (8,351 to 13,200) | 363 (322 to 406) | 8,908 (6,841 to 11,140) |
| direct | G1 PageRank | 786 (725 to 850) | 983 | 347 (305 to 391) | 9,329 (7,329 to 11,687) | 150 (123 to 176) | 4,224 (3,022 to 5,553) |
| direct | G2 PageRank + SHAP families | 786 (725 to 850) | 983 | 348 (307 to 391) | 9,356 (7,355 to 11,752) | 150 (123 to 176) | 4,224 (3,022 to 5,553) |
| direct | G3 node2vec | 786 (725 to 850) | 983 | 168 (140 to 195) | 3,284 (2,254 to 4,437) | 134 (109 to 158) | 3,117 (2,117 to 4,209) |
| mixed | B1 issue popularity | 766 (705 to 830) | 983 | 254 (219 to 291) | 7,808 (5,755 to 10,123) | 136 (110 to 162) | 4,040 (2,873 to 5,383) |
| mixed | B2 issue + model popularity | 766 (705 to 830) | 983 | 445 (398 to 494) | 13,793 (11,085 to 16,943) | 329 (288 to 373) | 7,995 (5,918 to 10,178) |
| mixed | B3 the PC's own last | 766 (705 to 830) | 983 | 459 (411 to 510) | 13,880 (11,177 to 16,992) | 355 (313 to 399) | 8,507 (6,389 to 10,832) |
| mixed | B4 vote of 5 nearest (FAISS) | 766 (705 to 830) | 983 | 390 (347 to 436) | 10,327 (8,008 to 12,978) | 341 (300 to 384) | 8,776 (6,583 to 11,178) |
| mixed | G1 PageRank | 766 (705 to 830) | 983 | 319 (282 to 363) | 10,033 (7,803 to 12,510) | 136 (110 to 162) | 4,040 (2,873 to 5,383) |
| mixed | G2 PageRank + SHAP families | 766 (705 to 830) | 983 | 321 (284 to 364) | 10,061 (7,809 to 12,566) | 136 (110 to 162) | 4,040 (2,873 to 5,383) |
| mixed | G3 node2vec | 766 (705 to 830) | 983 | 156 (130 to 183) | 3,425 (2,260 to 4,699) | 122 (99 to 146) | 2,866 (1,983 to 3,959) |

## Fleet lists

#### (c) The weekly Saturday fleet lists (whole fleet), target = 11 resolution classes: of the tickets caught, those with the actual label in the method's top 3 for the alert's PC, issue and Saturday

| fleet list | method | tickets caught | caught with a known label | right label in the top 3: tickets | hours | tickets minus B1 | tickets minus G1 | hours caught | median days of warning |
|---|---|---|---|---|---|---|---|---|---|
| direct at 1% | B1 issue popularity | 210 (177 to 244) | 121 | 77 (58 to 98) | 111 (32 to 240) |  | -8 (-18 to -1) * | 4,296 | 3.00 |
| direct at 1% | B2 issue + model popularity | 210 (177 to 244) | 121 | 97 (75 to 123) | 193 (71 to 358) | +20 (+8 to +35) * | +12 (+2 to +23) * | 4,296 | 3.00 |
| direct at 1% | B3 the PC's own last | 210 (177 to 244) | 121 | 93 (71 to 118) | 191 (69 to 357) | +16 (+3 to +31) * | +8 (-2 to +19) | 4,296 | 3.00 |
| direct at 1% | B4 vote of 5 nearest (FAISS) | 210 (177 to 244) | 121 | 68 (49 to 88) | 207 (37 to 465) | -9 (-26 to +7) | -17 (-32 to -3) * | 4,296 | 3.00 |
| direct at 1% | G1 PageRank | 210 (177 to 244) | 121 | 85 (65 to 108) | 113 (34 to 240) | +8 (+1 to +18) * |  | 4,296 | 3.00 |
| direct at 1% | G2 PageRank + SHAP families | 210 (177 to 244) | 121 | 85 (65 to 108) | 113 (34 to 240) | +8 (+1 to +18) * | +0 (+0 to +0) | 4,296 | 3.00 |
| direct at 1% | G3 node2vec | 210 (177 to 244) | 121 | 42 (28 to 58) | 74 (16 to 182) | -35 (-51 to -20) * | -43 (-61 to -27) * | 4,296 | 3.00 |
| direct at 5% | B1 issue popularity | 338 (297 to 380) | 182 | 114 (94 to 139) | 1,194 (453 to 2,135) |  | -10 (-21 to -3) * | 11,568 | 3.00 |
| direct at 5% | B2 issue + model popularity | 338 (297 to 380) | 182 | 133 (108 to 162) | 990 (352 to 1,786) | +19 (+4 to +36) * | +9 (-4 to +24) | 11,568 | 3.00 |
| direct at 5% | B3 the PC's own last | 338 (297 to 380) | 182 | 129 (105 to 157) | 988 (352 to 1,783) | +15 (-1 to +32) | +5 (-9 to +20) | 11,568 | 3.00 |
| direct at 5% | B4 vote of 5 nearest (FAISS) | 338 (297 to 380) | 182 | 103 (81 to 125) | 1,384 (598 to 2,387) | -11 (-30 to +7) | -21 (-39 to -5) * | 11,568 | 3.00 |
| direct at 5% | G1 PageRank | 338 (297 to 380) | 182 | 124 (101 to 151) | 1,197 (455 to 2,135) | +10 (+3 to +21) * |  | 11,568 | 3.00 |
| direct at 5% | G2 PageRank + SHAP families | 338 (297 to 380) | 182 | 124 (101 to 151) | 1,197 (455 to 2,135) | +10 (+3 to +21) * | +0 (+0 to +0) | 11,568 | 3.00 |
| direct at 5% | G3 node2vec | 338 (297 to 380) | 182 | 67 (50 to 85) | 993 (327 to 1,853) | -47 (-66 to -28) * | -57 (-77 to -38) * | 11,568 | 3.00 |
| mixed at 1% | B1 issue popularity | 188 (156 to 220) | 99 | 53 (38 to 70) | 54 (21 to 108) |  | -5 (-15 to +0) | 5,986 | 3.00 |
| mixed at 1% | B2 issue + model popularity | 188 (156 to 220) | 99 | 77 (56 to 100) | 168 (57 to 319) | +24 (+12 to +38) * | +19 (+9 to +31) * | 5,986 | 3.00 |
| mixed at 1% | B3 the PC's own last | 188 (156 to 220) | 99 | 72 (53 to 93) | 166 (54 to 318) | +19 (+6 to +34) * | +14 (+3 to +26) * | 5,986 | 3.00 |
| mixed at 1% | B4 vote of 5 nearest (FAISS) | 188 (156 to 220) | 99 | 54 (37 to 73) | 199 (28 to 446) | +1 (-15 to +17) | -4 (-18 to +9) | 5,986 | 3.00 |
| mixed at 1% | G1 PageRank | 188 (156 to 220) | 99 | 58 (40 to 78) | 55 (23 to 110) | +5 (+0 to +15) |  | 5,986 | 3.00 |
| mixed at 1% | G2 PageRank + SHAP families | 188 (156 to 220) | 99 | 58 (40 to 78) | 55 (23 to 110) | +5 (+0 to +15) | +0 (+0 to +0) | 5,986 | 3.00 |
| mixed at 1% | G3 node2vec | 188 (156 to 220) | 99 | 44 (30 to 60) | 201 (35 to 423) | -9 (-25 to +5) | -14 (-31 to +0) | 5,986 | 3.00 |
| mixed at 5% | B1 issue popularity | 309 (270 to 349) | 163 | 96 (75 to 119) | 1,157 (257 to 2,181) |  | -9 (-21 to -1) * | 10,337 | 3.00 |
| mixed at 5% | B2 issue + model popularity | 309 (270 to 349) | 163 | 127 (101 to 156) | 961 (214 to 1,953) | +31 (+15 to +50) * | +22 (+9 to +36) * | 10,337 | 3.00 |
| mixed at 5% | B3 the PC's own last | 309 (270 to 349) | 163 | 122 (97 to 150) | 959 (213 to 1,951) | +26 (+10 to +45) * | +17 (+3 to +32) * | 10,337 | 3.00 |
| mixed at 5% | B4 vote of 5 nearest (FAISS) | 309 (270 to 349) | 163 | 93 (72 to 117) | 1,285 (357 to 2,331) | -3 (-23 to +19) | -12 (-29 to +5) | 10,337 | 3.00 |
| mixed at 5% | G1 PageRank | 309 (270 to 349) | 163 | 105 (82 to 131) | 1,159 (259 to 2,183) | +9 (+1 to +21) * |  | 10,337 | 3.00 |
| mixed at 5% | G2 PageRank + SHAP families | 309 (270 to 349) | 163 | 105 (82 to 131) | 1,159 (259 to 2,183) | +9 (+1 to +21) * | +0 (+0 to +0) | 10,337 | 3.00 |
| mixed at 5% | G3 node2vec | 309 (270 to 349) | 163 | 72 (53 to 92) | 1,022 (199 to 2,047) | -24 (-43 to -6) * | -33 (-54 to -14) * | 10,337 | 3.00 |

#### (c) The weekly Saturday fleet lists (whole fleet), target = fix types (close notes): of the tickets caught, those with the actual label in the method's top 3 for the alert's PC, issue and Saturday

| fleet list | method | tickets caught | caught with a known label | right label in the top 3: tickets | hours | tickets minus B1 | tickets minus G1 | hours caught | median days of warning |
|---|---|---|---|---|---|---|---|---|---|
| direct at 1% | B1 issue popularity | 210 (177 to 244) | 199 | 95 (75 to 117) | 1,652 (1,040 to 2,330) |  | -9 (-20 to -2) * | 4,296 | 3.00 |
| direct at 1% | B2 issue + model popularity | 210 (177 to 244) | 199 | 133 (109 to 161) | 1,742 (1,146 to 2,431) | +38 (+22 to +55) * | +29 (+15 to +43) * | 4,296 | 3.00 |
| direct at 1% | B3 the PC's own last | 210 (177 to 244) | 199 | 134 (110 to 163) | 1,747 (1,151 to 2,434) | +39 (+24 to +56) * | +30 (+17 to +44) * | 4,296 | 3.00 |
| direct at 1% | B4 vote of 5 nearest (FAISS) | 210 (177 to 244) | 199 | 95 (74 to 118) | 1,676 (1,084 to 2,347) | +0 (-13 to +14) | -9 (-21 to +1) | 4,296 | 3.00 |
| direct at 1% | G1 PageRank | 210 (177 to 244) | 199 | 104 (82 to 129) | 1,655 (1,043 to 2,331) | +9 (+2 to +20) * |  | 4,296 | 3.00 |
| direct at 1% | G2 PageRank + SHAP families | 210 (177 to 244) | 199 | 104 (82 to 129) | 1,655 (1,043 to 2,331) | +9 (+2 to +20) * | +0 (+0 to +0) | 4,296 | 3.00 |
| direct at 1% | G3 node2vec | 210 (177 to 244) | 199 | 117 (93 to 143) | 1,666 (1,056 to 2,349) | +22 (+7 to +40) * | +13 (+1 to +26) * | 4,296 | 3.00 |
| direct at 5% | B1 issue popularity | 338 (297 to 380) | 311 | 149 (125 to 177) | 3,180 (2,135 to 4,382) |  | -11 (-22 to -3) * | 11,568 | 3.00 |
| direct at 5% | B2 issue + model popularity | 338 (297 to 380) | 311 | 188 (159 to 219) | 2,986 (2,002 to 4,029) | +39 (+20 to +59) * | +28 (+11 to +45) * | 11,568 | 3.00 |
| direct at 5% | B3 the PC's own last | 338 (297 to 380) | 311 | 191 (161 to 222) | 2,994 (2,010 to 4,040) | +42 (+23 to +60) * | +31 (+14 to +48) * | 11,568 | 3.00 |
| direct at 5% | B4 vote of 5 nearest (FAISS) | 338 (297 to 380) | 311 | 139 (114 to 165) | 2,921 (1,936 to 3,983) | -10 (-27 to +8) | -21 (-37 to -6) * | 11,568 | 3.00 |
| direct at 5% | G1 PageRank | 338 (297 to 380) | 311 | 160 (133 to 189) | 3,184 (2,141 to 4,388) | +11 (+3 to +22) * |  | 11,568 | 3.00 |
| direct at 5% | G2 PageRank + SHAP families | 338 (297 to 380) | 311 | 160 (133 to 189) | 3,184 (2,141 to 4,388) | +11 (+3 to +22) * | +0 (+0 to +0) | 11,568 | 3.00 |
| direct at 5% | G3 node2vec | 338 (297 to 380) | 311 | 150 (123 to 179) | 2,815 (1,860 to 3,874) | +1 (-20 to +24) | -10 (-28 to +9) | 11,568 | 3.00 |
| mixed at 1% | B1 issue popularity | 188 (156 to 220) | 174 | 87 (67 to 108) | 1,591 (981 to 2,240) |  | -5 (-15 to +0) | 5,986 | 3.00 |
| mixed at 1% | B2 issue + model popularity | 188 (156 to 220) | 174 | 117 (94 to 143) | 1,703 (1,123 to 2,367) | +30 (+16 to +46) * | +25 (+13 to +38) * | 5,986 | 3.00 |
| mixed at 1% | B3 the PC's own last | 188 (156 to 220) | 174 | 120 (97 to 145) | 1,708 (1,129 to 2,370) | +33 (+19 to +48) * | +28 (+17 to +39) * | 5,986 | 3.00 |
| mixed at 1% | B4 vote of 5 nearest (FAISS) | 188 (156 to 220) | 174 | 90 (69 to 113) | 1,617 (996 to 2,275) | +3 (-11 to +18) | -2 (-14 to +10) | 5,986 | 3.00 |
| mixed at 1% | G1 PageRank | 188 (156 to 220) | 174 | 92 (71 to 116) | 1,593 (981 to 2,242) | +5 (+0 to +15) |  | 5,986 | 3.00 |
| mixed at 1% | G2 PageRank + SHAP families | 188 (156 to 220) | 174 | 92 (71 to 116) | 1,593 (981 to 2,242) | +5 (+0 to +15) | +0 (+0 to +0) | 5,986 | 3.00 |
| mixed at 1% | G3 node2vec | 188 (156 to 220) | 174 | 115 (90 to 141) | 1,691 (1,085 to 2,340) | +28 (+14 to +44) * | +23 (+11 to +36) * | 5,986 | 3.00 |
| mixed at 5% | B1 issue popularity | 309 (270 to 349) | 284 | 136 (113 to 162) | 2,787 (1,707 to 4,030) |  | -8 (-20 to +0) | 10,337 | 3.00 |
| mixed at 5% | B2 issue + model popularity | 309 (270 to 349) | 284 | 177 (149 to 207) | 2,688 (1,692 to 3,930) | +41 (+23 to +61) * | +33 (+17 to +49) * | 10,337 | 3.00 |
| mixed at 5% | B3 the PC's own last | 309 (270 to 349) | 284 | 182 (154 to 212) | 2,696 (1,700 to 3,932) | +46 (+28 to +65) * | +38 (+23 to +52) * | 10,337 | 3.00 |
| mixed at 5% | B4 vote of 5 nearest (FAISS) | 309 (270 to 349) | 284 | 142 (117 to 170) | 2,718 (1,712 to 3,914) | +6 (-12 to +24) | -2 (-18 to +13) | 10,337 | 3.00 |
| mixed at 5% | G1 PageRank | 309 (270 to 349) | 284 | 144 (119 to 172) | 2,790 (1,709 to 4,031) | +8 (+0 to +20) |  | 10,337 | 3.00 |
| mixed at 5% | G2 PageRank + SHAP families | 309 (270 to 349) | 284 | 144 (119 to 172) | 2,790 (1,709 to 4,031) | +8 (+0 to +20) | +0 (+0 to +0) | 10,337 | 3.00 |
| mixed at 5% | G3 node2vec | 309 (270 to 349) | 284 | 141 (115 to 169) | 2,599 (1,598 to 3,776) | +5 (-16 to +26) | -3 (-21 to +15) | 10,337 | 3.00 |

#### (c) The weekly Saturday fleet lists (whole fleet), target = support team: of the tickets caught, those with the actual label in the method's top 3 for the alert's PC, issue and Saturday

| fleet list | method | tickets caught | caught with a known label | right label in the top 3: tickets | hours | tickets minus B1 | tickets minus G1 | hours caught | median days of warning |
|---|---|---|---|---|---|---|---|---|---|
| direct at 1% | B1 issue popularity | 210 (177 to 244) | 203 | 144 (119 to 173) | 2,561 (1,631 to 3,576) |  | -8 (-14 to -3) * | 4,296 | 3.00 |
| direct at 1% | B2 issue + model popularity | 210 (177 to 244) | 203 | 192 (160 to 224) | 2,701 (1,746 to 3,759) | +48 (+31 to +66) * | +40 (+25 to +57) * | 4,296 | 3.00 |
| direct at 1% | B3 the PC's own last | 210 (177 to 244) | 203 | 198 (166 to 231) | 2,706 (1,749 to 3,765) | +54 (+38 to +71) * | +46 (+31 to +63) * | 4,296 | 3.00 |
| direct at 1% | B4 vote of 5 nearest (FAISS) | 210 (177 to 244) | 203 | 197 (165 to 230) | 2,672 (1,745 to 3,694) | +53 (+37 to +71) * | +45 (+29 to +63) * | 4,296 | 3.00 |
| direct at 1% | G1 PageRank | 210 (177 to 244) | 203 | 152 (125 to 182) | 2,664 (1,711 to 3,710) | +8 (+3 to +14) * |  | 4,296 | 3.00 |
| direct at 1% | G2 PageRank + SHAP families | 210 (177 to 244) | 203 | 152 (125 to 182) | 2,664 (1,711 to 3,710) | +8 (+3 to +14) * | +0 (+0 to +0) | 4,296 | 3.00 |
| direct at 1% | G3 node2vec | 210 (177 to 244) | 203 | 120 (97 to 145) | 1,975 (1,278 to 2,802) | -24 (-41 to -8) * | -32 (-49 to -15) * | 4,296 | 3.00 |
| direct at 5% | B1 issue popularity | 338 (297 to 380) | 318 | 189 (160 to 219) | 4,224 (2,983 to 5,712) |  | -25 (-35 to -16) * | 11,568 | 3.00 |
| direct at 5% | B2 issue + model popularity | 338 (297 to 380) | 318 | 277 (239 to 315) | 5,326 (3,930 to 6,909) | +88 (+67 to +112) * | +63 (+44 to +84) * | 11,568 | 3.00 |
| direct at 5% | B3 the PC's own last | 338 (297 to 380) | 318 | 289 (252 to 327) | 5,412 (4,003 to 7,012) | +100 (+78 to +123) * | +75 (+55 to +95) * | 11,568 | 3.00 |
| direct at 5% | B4 vote of 5 nearest (FAISS) | 338 (297 to 380) | 318 | 278 (241 to 315) | 5,305 (3,925 to 6,868) | +89 (+67 to +111) * | +64 (+45 to +84) * | 11,568 | 3.00 |
| direct at 5% | G1 PageRank | 338 (297 to 380) | 318 | 214 (183 to 245) | 4,901 (3,537 to 6,382) | +25 (+16 to +35) * |  | 11,568 | 3.00 |
| direct at 5% | G2 PageRank + SHAP families | 338 (297 to 380) | 318 | 214 (182 to 246) | 4,900 (3,537 to 6,382) | +25 (+15 to +36) * | +0 (-3 to +3) | 11,568 | 3.00 |
| direct at 5% | G3 node2vec | 338 (297 to 380) | 318 | 145 (120 to 171) | 2,503 (1,674 to 3,436) | -44 (-64 to -25) * | -69 (-91 to -47) * | 11,568 | 3.00 |
| mixed at 1% | B1 issue popularity | 188 (156 to 220) | 178 | 125 (101 to 152) | 2,566 (1,533 to 3,898) |  | -11 (-18 to -5) * | 5,986 | 3.00 |
| mixed at 1% | B2 issue + model popularity | 188 (156 to 220) | 178 | 168 (138 to 199) | 3,067 (1,968 to 4,462) | +43 (+28 to +60) * | +32 (+18 to +47) * | 5,986 | 3.00 |
| mixed at 1% | B3 the PC's own last | 188 (156 to 220) | 178 | 176 (145 to 208) | 3,151 (2,036 to 4,560) | +51 (+35 to +68) * | +40 (+26 to +55) * | 5,986 | 3.00 |
| mixed at 1% | B4 vote of 5 nearest (FAISS) | 188 (156 to 220) | 178 | 171 (141 to 202) | 3,106 (1,992 to 4,537) | +46 (+31 to +62) * | +35 (+22 to +49) * | 5,986 | 3.00 |
| mixed at 1% | G1 PageRank | 188 (156 to 220) | 178 | 136 (110 to 164) | 2,783 (1,710 to 4,099) | +11 (+5 to +18) * |  | 5,986 | 3.00 |
| mixed at 1% | G2 PageRank + SHAP families | 188 (156 to 220) | 178 | 136 (110 to 164) | 2,783 (1,710 to 4,099) | +11 (+5 to +18) * | +0 (+0 to +0) | 5,986 | 3.00 |
| mixed at 1% | G3 node2vec | 188 (156 to 220) | 178 | 111 (87 to 135) | 1,737 (1,093 to 2,489) | -14 (-30 to +1) | -25 (-41 to -9) * | 5,986 | 3.00 |
| mixed at 5% | B1 issue popularity | 309 (270 to 349) | 290 | 162 (135 to 190) | 4,345 (2,683 to 6,230) |  | -19 (-29 to -11) * | 10,337 | 3.00 |
| mixed at 5% | B2 issue + model popularity | 309 (270 to 349) | 290 | 254 (218 to 291) | 5,397 (3,723 to 7,456) | +92 (+71 to +116) * | +73 (+52 to +95) * | 10,337 | 3.00 |
| mixed at 5% | B3 the PC's own last | 309 (270 to 349) | 290 | 268 (231 to 304) | 5,485 (3,760 to 7,523) | +106 (+84 to +130) * | +87 (+66 to +109) * | 10,337 | 3.00 |
| mixed at 5% | B4 vote of 5 nearest (FAISS) | 309 (270 to 349) | 290 | 256 (221 to 291) | 5,453 (3,732 to 7,518) | +94 (+72 to +116) * | +75 (+56 to +96) * | 10,337 | 3.00 |
| mixed at 5% | G1 PageRank | 309 (270 to 349) | 290 | 181 (152 to 211) | 4,842 (3,165 to 6,792) | +19 (+11 to +29) * |  | 10,337 | 3.00 |
| mixed at 5% | G2 PageRank + SHAP families | 309 (270 to 349) | 290 | 182 (153 to 211) | 4,842 (3,165 to 6,792) | +20 (+12 to +30) * | +1 (+0 to +3) | 10,337 | 3.00 |
| mixed at 5% | G3 node2vec | 309 (270 to 349) | 290 | 133 (107 to 160) | 2,527 (1,559 to 3,706) | -29 (-46 to -11) * | -48 (-68 to -29) * | 10,337 | 3.00 |

## Ablation of the edge types

#### Ablation of G1, label set = 11 resolution classes: one edge type left out at a time (given the true issue; paired changes in points; * = interval excludes 0)

| edge type left out | hit@1 | hit@3 | MRR | hit@1 change | hit@3 change | MRR change | nodes | edges | graph build s (mean of 5) | query s (all days) |
|---|---|---|---|---|---|---|---|---|---|---|
| none (full graph) | 27.2% (24.0 to 30.8) | 62.4% (58.5 to 66.3) | 0.496 |  |  |  | 25,156 | 1,148,221 | 0.06 | 27.0 |
| HAS_INSTALLED | 29.0% (25.6 to 32.6) | 64.0% (60.4 to 67.9) | 0.512 | +1.8 (-0.6 to +4.1) | +1.6 (-0.4 to +3.7) | +0.017 (+0.003 to +0.030) * | 25,156 | 196,498 | 0.02 | 4.8 |
| SIMILAR_TO | 26.7% (23.0 to 30.2) | 62.7% (58.9 to 66.3) | 0.492 | -0.5 (-3.5 to +2.1) | +0.3 (-0.8 to +1.2) | -0.003 (-0.019 to +0.010) | 25,156 | 1,042,515 | 0.05 | 14.2 |
| UNUSUAL_IN | 25.9% (22.6 to 29.6) | 61.7% (57.9 to 65.5) | 0.488 | -1.4 (-3.3 to +0.9) | -0.7 (-2.8 to +1.5) | -0.007 (-0.019 to +0.006) | 25,156 | 1,124,699 | 0.06 | 13.6 |
| IS_MODEL | 27.5% (24.2 to 31.1) | 62.5% (58.8 to 66.3) | 0.496 | +0.3 (-0.4 to +1.0) | +0.1 (-0.6 to +0.9) | +0.000 (-0.003 to +0.004) | 25,156 | 1,138,706 | 0.06 | 14.6 |
| HANDLED_BY | 27.1% (23.9 to 30.6) | 62.4% (58.4 to 66.4) | 0.494 | -0.1 (-0.4 to +0.0) | +0.0 (-0.5 to +0.6) | -0.001 (-0.003 to +0.000) | 25,156 | 1,135,917 | 0.06 | 15.2 |
| IN_GROUP | 26.9% (23.6 to 30.5) | 62.4% (58.5 to 66.3) | 0.494 | -0.3 (-0.7 to +0.0) | +0.0 (+0.0 to +0.0) | -0.001 (-0.003 to +0.001) | 25,156 | 1,136,625 | 0.06 | 15.0 |

##### hit@3 change per issue, label set = 11 resolution classes

| issue | HAS_INSTALLED | SIMILAR_TO | UNUSUAL_IN | IS_MODEL | HANDLED_BY | IN_GROUP |
|---|---|---|---|---|---|---|
| Slow | +2 (-1 to +5) | +0 (-1 to +1) | +0 (-4 to +4) | -0 (-2 to +1) | -1 (-1 to +0) | +0 (+0 to +0) |
| Freezing | -2 (-18 to +14) | +5 (+0 to +12) | -5 (-17 to +7) | +5 (+0 to +12) | +5 (+0 to +12) | +0 (+0 to +0) |
| Crash | +10 (+2 to +20) * | +0 (+0 to +0) | +2 (+0 to +7) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Boot | +0 (+0 to +0) | +0 (+0 to +0) | -1 (-4 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk | -15 (-30 to -4) * | +0 (+0 to +0) | -4 (-13 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Driver | +5 (+1 to +12) * | -1 (-6 to +4) | -3 (-7 to +1) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Wi-Fi | +0 (+0 to +0) | +0 (+0 to +0) | +5 (+0 to +12) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

#### Ablation of G1, label set = fix types (close notes): one edge type left out at a time (given the true issue; paired changes in points; * = interval excludes 0)

| edge type left out | hit@1 | hit@3 | MRR | hit@1 change | hit@3 change | MRR change | nodes | edges | graph build s (mean of 5) | query s (all days) |
|---|---|---|---|---|---|---|---|---|---|---|
| none (full graph) | 23.3% (20.8 to 25.9) | 45.9% (43.1 to 49.0) | 0.383 |  |  |  | 25,195 | 1,152,848 | 0.07 | 29.2 |
| HAS_INSTALLED | 29.1% (26.5 to 31.9) | 46.2% (43.2 to 49.2) | 0.427 | +5.8 (+4.4 to +7.5) * | +0.2 (-1.5 to +2.3) | +0.045 (+0.035 to +0.056) * | 25,195 | 201,125 | 0.02 | 9.2 |
| SIMILAR_TO | 23.2% (20.7 to 25.8) | 45.9% (43.0 to 48.9) | 0.381 | -0.2 (-0.4 to +0.0) | -0.1 (-0.7 to +0.5) | -0.001 (-0.003 to +0.001) | 25,195 | 1,047,142 | 0.05 | 25.6 |
| UNUSUAL_IN | 19.2% (17.0 to 21.6) | 39.7% (36.8 to 42.7) | 0.338 | -4.1 (-5.6 to -2.8) * | -6.2 (-7.9 to -4.5) * | -0.045 (-0.054 to -0.035) * | 25,195 | 1,129,326 | 0.06 | 27.3 |
| IS_MODEL | 23.2% (20.7 to 25.7) | 45.9% (43.0 to 48.9) | 0.381 | -0.2 (-0.4 to +0.0) | -0.1 (-0.5 to +0.3) | -0.001 (-0.003 to +0.000) | 25,195 | 1,143,333 | 0.07 | 29.0 |
| HANDLED_BY | 23.3% (20.8 to 25.9) | 45.9% (43.1 to 49.0) | 0.383 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | -0.000 (-0.001 to +0.001) | 25,195 | 1,140,544 | 0.07 | 29.4 |
| IN_GROUP | 23.3% (20.8 to 25.9) | 46.0% (43.2 to 49.0) | 0.383 | +0.0 (+0.0 to +0.0) | +0.1 (-0.2 to +0.4) | +0.000 (-0.000 to +0.001) | 25,195 | 1,141,252 | 0.07 | 28.2 |

##### hit@3 change per issue, label set = fix types (close notes)

| issue | HAS_INSTALLED | SIMILAR_TO | UNUSUAL_IN | IS_MODEL | HANDLED_BY | IN_GROUP |
|---|---|---|---|---|---|---|
| Slow | +3 (+1 to +5) * | +0 (-0 to +1) | -4 (-7 to -2) * | +0 (-0 to +1) | +0 (+0 to +0) | +0 (+0 to +0) |
| Freezing | +4 (+0 to +9) | -1 (-3 to +0) | -10 (-16 to -3) * | +1 (+0 to +3) | +0 (+0 to +0) | +0 (+0 to +0) |
| Crash | -2 (-10 to +7) | +5 (+0 to +11) | -3 (-10 to +3) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Boot | +3 (-3 to +9) | +0 (+0 to +0) | -6 (-11 to -2) * | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk | +7 (+2 to +12) * | -3 (-6 to -1) * | +1 (-1 to +3) | -1 (-4 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Driver | -17 (-24 to -10) * | +1 (+0 to +2) | -19 (-26 to -12) * | +0 (+0 to +0) | +0 (+0 to +0) | +1 (-1 to +3) |
| Wi-Fi | +6 (+1 to +12) * | +0 (+0 to +0) | -3 (-10 to +3) | -2 (-5 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -4 (-12 to +0) | -4 (-17 to +9) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

## Date test

| alert_day | target | tickets_in_graph | latest_resolved_in_graph | days_between_latest_and_alert_day | tickets_resolved_on_or_after_the_day_in_the_graph | queries_checked | queries_whose_top3_change_if_the_next_7_days_are_added |
|---|---|---|---|---|---|---|---|
| 2026-08-08 | class | 10780 | 2026-08-07 | 0.06 | 0 | 150 | 18 |
| 2026-08-08 | fixtype | 10780 | 2026-08-07 | 0.06 | 0 | 150 | 54 |
| 2026-08-08 | team | 10780 | 2026-08-07 | 0.06 | 0 | 150 | 56 |
| 2026-08-15 | class | 11199 | 2026-08-14 | 0.04 | 0 | 150 | 31 |
| 2026-08-15 | fixtype | 11199 | 2026-08-14 | 0.04 | 0 | 150 | 26 |
| 2026-08-15 | team | 11199 | 2026-08-14 | 0.04 | 0 | 150 | 44 |
| 2026-08-22 | class | 11598 | 2026-08-21 | 0.08 | 0 | 150 | 28 |
| 2026-08-22 | fixtype | 11598 | 2026-08-21 | 0.08 | 0 | 150 | 51 |
| 2026-08-22 | team | 11598 | 2026-08-21 | 0.08 | 0 | 150 | 47 |
| 2026-08-29 | class | 11936 | 2026-08-28 | 0.02 | 0 | 150 | 17 |
| 2026-08-29 | fixtype | 11936 | 2026-08-28 | 0.02 | 0 | 150 | 64 |
| 2026-08-29 | team | 11936 | 2026-08-28 | 0.02 | 0 | 150 | 31 |
| 2026-09-05 | class | 12304 | 2026-09-04 | 0.05 | 0 | 97 | 3 |
| 2026-09-05 | fixtype | 12304 | 2026-09-04 | 0.05 | 0 | 97 | 8 |
| 2026-09-05 | team | 12304 | 2026-09-04 | 0.05 | 0 | 97 | 2 |
