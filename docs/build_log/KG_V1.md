# kg_v1: the knowledge graph at the end of both architectures (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/kg_v1/` or in the run index (group labels are dictionary words only; first names and one surname-like word were screened out; labels of groups under 5 tickets are blank). Test weeks W37-W41 and live weeks W42-W43 were never scored and no ticket resolved on or after 7 Sep 2026 was read as a past ticket or embedded; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls (off VPN; one package, `faiss-cpu` 1.15.1, was installed); one heavy process at a time; free disk never under 31 GB (floor 20 GB). The ticket text is read in memory by the embedder and the word labels and is never written anywhere; I did not open, list, count or copy anything in `.secrets/` (the project's key function reads its salt when tickets are matched).

Companions: `DIRECT_V1.md`, `DIRECT_DAILY_V1.md`, `MIXED_V1.md`, `MIXED_V2.md`, `ALGORITHMS.md/.csv` (rows "... (kg_v1)"), `reports/kg_v1/*.csv` and `tables.md` (every table), `configs/contests/kg_v1.yaml`, `configs/experiments/kg_v1_{direct,mixed}[_novec].yaml`, `configs/algorithms.yaml` (parts `embedder`, `vector_store`, `grouper`, `kg`), `results/runs/index.csv` (4 new rows), `results/kg_v1/`.

Frame: the frame of steps 16-18, frame_v3b (the brief says frame_v3; frame_v3b is frame_v3 with the Wi-Fi and battery fixes and is what the direct and mixed runs of steps 16-19 used, so the same models and tickets are compared). Blocks: train W22-W31, validation W32-W36. Hours = resolved minus opened, summed, no cap; a ticket with no resolved time is a ticket with no hours. Intervals: 95%, 1,000 resamples of PCs.

## 1. Answer in short

- **Fix label (step 0):** the store's `resolution` class (12 values, 100% filled, derived by the ticket pipeline from the close notes and close code by fixed keyword rules); "Unresolved / other" is the unknown class. For the 12,332 tickets of the 8 issues resolved before 7 Sep, 59.9% have one of the 11 known classes; the largest known class is 17.3% (User guidance / no fault). It passes the rule (fill over 50%, no value over 80%). The raw fields were weaker: `close_code` (Solved 60-64%, says whether not what), `u_resolution_type` (Permanently 31%, Integration 20%: how, not what), category and subcategory (type of problem), assignment group (205 teams). Known share per issue: 27% for Disk space (most of its tickets are automatic and carry no fix text) to 78% for Driver reinstall.
- **Vector part:** all-MiniLM-L6-v2 (384 numbers, local), 101,047 tickets embedded in 11 min. FAISS (IndexFlatIP) 155 MB, built in 4 s, 1,000 queries in 0.09 s; Qdrant (local embedded) 418 MB, built in 134 s, 1,000 queries in 35.9 s. Both exact: same top 10 for 95 of 100 queries (92 in the same order; the other 5 differ only by exact ties between identical tickets: equal scores, different ids); 98 of 100 with a "resolved before" filter. Incident groups: threshold 0.3 chosen on the training weeks (the group's most common fix is right for 39.7% of held-out tickets; 0.4 gives 38.4%, 0.5 gives 37.3%); 1,741 groups, of which 1,148 are single tickets (0.3 is the strictest value of the grid and the one at its edge). Groups per issue: Slow 806, Driver 172, Crash 183, Wi-Fi 162, Boot 148, Freezing 114, Disk 114, Battery 42.
- **Fix-label check:** the incident group predicts the actual fix better than the issue alone: hit@1 37.9% against 26.5% and hit@3 72.5% against 60.7% on 731 validation tickets (a ticket's group is its nearest centroid by its own text, which includes the close notes: a check that the groups carry the fix, not a forecast). So a second target, the incident group, is reported.
- **KG alone, given the true issue (801 validation tickets with a known fix):** PageRank with the vector edges names the actual fix first for 27.3% and in the top 3 for 62.0% (MRR 0.494), against 22.2% and 58.2% (0.448) for the issue's most common fixes: **+5.1 points at hit@1 (1.9 to 8.5) and +3.9 at hit@3 (2.1 to 5.9)**. The gain sits in two places: Slow hit@1 +10.4 points (4.0 to 16.8) and Driver reinstall hit@3 +17.4 (10.2 to 25.4); for the other issues PageRank gives the same list as the popularity or differs inside the intervals. **The vector edges change nothing:** +0.7 points at hit@1 (-1.7 to +3.2) and -0.2 at hit@3 (-1.1 to +0.6). The vote of the 5 nearest tickets alone reaches 27.1% / 58.4%.
- **End to end:** of the 1,158 tickets the direct architecture names in its top 3 (530 with a known fix), **317 also have the actual fix in the KG's top 3 (59.8% of the known; 15,579 hours)**, 121 with the fix first; mixed: 1,139 named (518 known), **307 (59.3%; 14,148 hours)**, 121 first. In the top 1: direct 786 named (347 known), 208 right (59.9%); mixed 766 (339), 188 (55.5%). The ceiling is the 628 of 1,359 scorable tickets with a known fix. On the whole-fleet alerts the KG adds: of the tickets the direct list catches at 1% (210), 85 have the fix in the top 3 (123 had a known fix); at 5% 128 of 338; mixed 59 of 188 and 107 of 309.
- **Reading:** the KG finds the right fix in the top 3 for about 60% of the tickets with a known fix; about 4 points of that are better than always giving the issue's most common three fixes. The gain over popularity is small and mostly Slow and Driver reinstall. The fix classes are coarse (11) and 40% of tickets have none, so the numbers are a first measure of the method, not of what a technician would call the right fix.
- **Dates:** every graph holds only tickets resolved before its alert day (0 tickets resolved on or after the day in any of the five graphs; the latest is 0.02 to 0.08 days before it); adding the next 7 days would change the top-3 fixes of 20/150, 52/150, 35/150, 19/150 and 1/15 sampled queries, so the test has teeth.

## 2. Step 0: the fix label

Profile of the resolution fields of the P tickets resolved before 7 Sep (all P: 101,047; the 8 issues: 12,332): fill rate, distinct values and top values in section 8 (`step0_fix_label_profile.csv`). Free-text fields: close notes 97.5% filled; `cause` 3.8%, `u_workaround` 4.3%, `u_possible_root_cause` 0%: not usable as labels. Structured fields: `close_code` (9 values; Solved 64%), `u_resolution_type` (26; Permanently 31%), `category` (20), `subcategory` (66; Performance 41%), `assignment_group` (205; the largest team 21.5%), and `resolution` (12 values). **Choice: `resolution`**, because it is the only field that names what was done (restart or power cycle, hardware replaced or repaired, driver or patch update, software fix or reinstall, access or account fix, network fix, disk cleanup, known problem or workaround, user guidance, auto-cleared, reimage); the others describe the channel, the type of problem or the team. A combination with `u_resolution_type` (Workaround, Hardware Replacement, Restart) would recover about 1% more tickets and was not used. Classes with at least 15 known training tickets of the 8 issues are kept (all 11); rarer ones would be "Other fix" (none occurs). The unknown class has no FIXED_BY edge and is left out of every fix measure (counted in the denominators of the tables as "tickets with a known fix").

## 3. The vector database part

**(v1) Text and model.** Text = short description + description + close notes of each P ticket resolved before 7 Sep 2026 (101,047 of 105,240 tickets opened before it), spaces collapsed; `sentence-transformers/all-MiniLM-L6-v2` (sentence-transformers 3.3.1, torch 2.7.1), 384 numbers, 256 tokens, CPU, local files only (offline), vectors normalised. 671 s. Plug-in `embedder.minilm`.

**(v2) Two stores, same vectors** (plug-ins `vector_store.faiss_flat`, `vector_store.qdrant_local`; interface `VectorStore`): see the comparison table. FAISS is 2.7 times smaller on disk, 31 times faster to build and about 420 times faster per query; Qdrant (local mode, a numpy scan) brings the payload filter and an on-disk collection, and is the one that would be used as a server later. Both return the same neighbours up to exact ties. Note: FAISS must run with one thread in a process that also holds torch or numba (their OpenMP runtimes clash; segmentation fault otherwise).

**(v3) Incident groups.** Plug-in `grouper.agglomerative` (cosine distance, average linkage). Per issue, the training-week (W22-W31) tickets of the issue; threshold from {0.3, 0.4, 0.5} chosen by 5-fold-by-week on the training weeks: groups on eight weeks, each held-out ticket joins its nearest centroid (or has none within the threshold), predicted fix = the most common known fix of the group (the issue's when it has no group or no known fix), score = share equal to the ticket's own fix. Final groups on all training tickets; every other ticket with a vector (any week) joins its nearest centroid within the threshold. Words: 5 most distinctive TF-IDF words of the group among the groups of the issue, only lower-case dictionary words of 3+ letters in at least 20 training tickets, no first names, none for a group under 5 tickets. The 10 largest groups per issue are in section 8.

**(v4) Fix-label check:** section 1 and the table in section 8; per issue the group is better for every issue (Battery 90.5% against 85.7% at hit@1; Driver 26.5% against 10.6%).

**(v5) Similar past tickets for an alert.** Query vector = mean of the PC's own past ticket vectors (any P ticket resolved before the alert day) when it has any (51% of the queries), else the centroid of the issue's groups weighted by their tickets on the PC's hardware model. The 5 nearest past tickets about the issue from FAISS (checked against Qdrant: same 5 for 100 of 100 queries). The vote of their fixes is a method of table (a). The vector similarity enters the graph as the `SIMILAR_TO` edges (below).

## 4. The graph and the method

Built per alert Saturday (8, 15, 22, 29 Aug, 5 Sep) from the tickets of the 8 issues resolved before it (10,780 to 12,304 tickets; 105,706 similar-ticket edges at the last). Nodes (last graph): 10,532 PCs, 143 hardware models, 8 issues, 12,304 past tickets, 11 fixes, 205 teams (assignment groups), 200 installed drivers and applications (the 100 most common applications and the 100 most common drivers of the fleet), 12 detector families, 1,741 incident groups: 25,156 nodes, 1,148,221 edges. Edge types, exactly these 10: IS_MODEL, HAS_INSTALLED (presence in the week before the alert day), RAISED, UNUSUAL_IN (the PC's top 2 unusual families on the alert day from the mixed_v2 family scores, and the 2 it had on the alert Saturday of each past ticket from 25 May on), ABOUT, FIXED_BY, HANDLED_BY, SEEN_IN (the issue-to-family map of `configs/mixed_families.yaml`), IN_GROUP, SIMILAR_TO (a ticket to the up to 10 most similar tickets resolved before it, cosine at least 0.6). Counts per type and per block (tickets opened before W22, in W22-W31, in W32-W36) in section 8.

Method (plug-in `kg.pagerank`, interface `KGRanker`): personalised PageRank, seeds = the PC, its hardware model, the named issue and its top 2 unusual families (equal restart weight; for direct alerts the families of the same PC-day), restart probability alpha 0.3, edges walked both ways in proportion to their weight, weight of an edge of a past ticket 0.5 to the power (age in days / 90) with age = alert day minus the day the ticket was resolved, 1 for the other edges (SIMILAR_TO: cosine times the recency of its newer ticket), 100 iterations at most, tolerance 1e-9. Output: scores of the fix nodes (top 3 fixes), of the past tickets about the issue (top 5) and of the incident groups. Baseline for comparison only: the issue's most common fixes among tickets resolved before the day. No parameter was tuned; none is random.

## 5. Interpretation choices of this step (the brief left them open)

1. "P tickets" = the tickets of the population P of the project; the graph holds the 8-issue tickets only (so every past ticket has an ABOUT edge); the vector stores hold all P tickets resolved before 7 Sep, as asked, and the query vector of a PC uses all its P tickets.
2. "Top 100" installed software = the 100 most common applications and the 100 most common drivers (200 nodes), the presence flags of the frame.
3. "Alpha 0.3" = restart probability; "alert day" = the Saturday; "resolved before d" = resolved before 00:00 of d.
4. End to end (b): when the issue is named correctly in the top 3 (top 1), the KG is asked about the ticket's own issue that is ranked highest (for a ticket with several issues); right fix = the actual fix is among the KG's 3 top fixes (also reported: first).
5. Tickets with an unknown fix cannot be right or wrong; they stay in "named" and are out of "right fix"; the ceiling is shown.
6. Validation tickets for (a): all 1,798 validation-world tickets with a known fix under the ticket's first issue (801); the scorable subset (628) is in the CSV. A query shared by several tickets is computed once.
7. The second target "fix group" (the validation ticket's own incident group, by its text) is ranked among the issue's groups.
8. A PC's UNUSUAL_IN edges come from `trigger_scores.npy` of mixed_v2 (the family score with the PC-days at the cap told apart): the same "why" as the mixed_v2 report.
9. Main table alert columns: the weekly Saturday fleet lists on the whole fleet (weekly direct A4 of direct_daily_v1; the F3 list of mixed_v2 with no triggers; rule b simulated as a list of PCs with an own earlier ticket, most recent issue first) at 1% and 5% of the scorable PCs per week; for "+ KG" rows, the tickets caught whose actual fix is in the KG's top 3 (asked for the alert's PC, issue and Saturday).
10. Intervals of the KG-alone hits (a) are from 1,000 resamples of PCs of the 801 tickets; those of (b) and (c) from the frame world and the whole-fleet world, as in steps 16-19.

## 6. What was built

| piece | where |
|---|---|
| tickets, fix label, step 0 | `src/ew/kg/tickets.py`, `labels.py` |
| embedder plug-in; stores; grouper | `src/ew/algos/embedder/minilm.py`, `vector_store/faiss_flat.py`, `qdrant_local.py`, `grouper/agglomerative.py`; interfaces `Embedder`, `VectorStore`, `Grouper` added to `src/ew/algos/base.py` |
| embedding, store comparison, groups | `src/ew/kg/embed.py`, `vectors.py`, `groups.py` |
| graph, KG ranker plug-in | `src/ew/kg/graph.py`, `src/ew/algos/kg/pagerank.py`, `query.py` |
| measures (a)-(d), date test, intervals | `src/ew/kg/evaluate.py`; tables `render.py`; ALGORITHMS record `algorithms_record.py` |
| commands | `python -m ew.kg step0 | embed | vectors | groups | evaluate | intervals | render` (`EW_MIXED_CONTEST=mixed_v2` for the last three that read mixed_v2); `python -m ew.run --experiment kg_v1_direct kg_v1_mixed kg_v1_direct_novec kg_v1_mixed_novec` writes the registry rows |
| registration | `configs/contests/kg_v1.yaml`, `configs/project.yaml`, `studies.yaml`, `src/ew/predictor/contests.py`, `orchestrate/plan.py`, `steps.py`, `rounds/plan.py`, `src/ew/direct/run.py` (dispatch of `kg_v1_` experiments), `src/ew/algos/base.py` (3 interfaces); originals in `_archive/registration_2026-10-30_before_kg_v1/` |
| files | `results/kg_v1/vectors/` (vectors 155 MB, FAISS index 155 MB, Qdrant collection 418 MB), `groups/`, `tickets/`, `eval/` |

## 7. Caveats

- One configuration of every part, nothing tuned, nothing random: no seed spread to report; the threshold of the groups is the edge of its grid.
- The fix label is a keyword reading of close notes: it has 11 classes, no fix at all for 40% of tickets (73% for Disk space), and it is coarse ("Restart / power cycle", "User guidance"); the right fix in the top 3 of 11 classes is easy to hit (the issue's three most common fixes already cover 58% of the known fixes), which is why the popularity baseline is strong and the gain is a few points.
- The incident groups are built from the text including the close notes, so a ticket's group is known only after resolution; the fix-label check measures that groups carry the fix, not that a group can be predicted in advance. Predicting the group of the coming ticket (the second target) is hard: 20.5% at hit@1, almost all of it Driver reinstall (70.8%); 1.8% for Slow.
- Group labels are dictionary words: a few labels hold Spanish words (the largest Disk space group, tickets in Spanish) and a few internal system or building words; names of persons were screened (first names by a list, one surname-like word by reading); the labels were read once, not exhaustively beyond the 10 largest per issue and the words list of the 194 groups of 5 or more tickets.
- The similar-ticket count in the examples is the number among the 300 nearest past tickets (all issues) that are about the issue with cosine 0.6 or more: a lower bound.
- The PC-state edges (UNUSUAL_IN) of past tickets exist only for tickets from 25 May on (the family scores start there).
- The same 5 unusual families appear for direct and mixed alerts (same PC-day); the two architectures differ only in the alert list.
- Hours are dominated by a few long tickets; read ticket counts first.

## 8. Time and disk

Compute: step 0 and loading 7 s each time; embedding 671 s; store comparison 229 s (Qdrant build 134 s); groups 25 s (run three times, deterministic); evaluation 169 s each (run three times after a trial, identical numbers; the last two change only the example alerts); the date test is part of it; intervals 30 s. About 35 minutes of computing in all. Disk: `results/kg_v1` 714 MB (vectors 155 MB, FAISS index 155 MB, Qdrant collection 418 MB), `reports/kg_v1` 0.3 MB; free disk 33.9 GB before the embedding, 31 GB at the end. Temp files deleted: scratch tables and logs of the session and the bytecode caches of the new packages: 3.8 MB (0.004 GB) freed; the vector stores are the product and are kept.

## 9. Tables (validation W32-W36)

### Step 0: resolution fields, all P tickets resolved before 7 Sep (101,047 tickets)

| field | fill rate | distinct values | largest value (share of filled) | top values (up to 100 distinct) |
|---|---|---|---|---|
| close_code | 99.0% | 12 | 60.1% | Solved 60%; Solved Remotely 16%; Integration 16%; Not Solved 3%; Solved Remotely (Permanently) 3% |
| resolution | 100.0% | 12 | 39.1% | Unresolved / other 39%; Access / account fix 19%; User guidance / no fault 11%; Hardware replaced / repaired 7%; Software fix / reinstall 7% |
| u_resolution_type | 98.0% | 28 | 40.3% | Permanently 40%; Integration 23%; Configuration 11%; In Person 6%; Workaround 4% |
| category | 99.9% | 27 | 37.2% | Application 37%; Hardware 23%; Access 23%; End user equipment 6%; VDI 4% |
| subcategory | 83.1% | 96 | 13.7% | Access 14%; Password / Account issue 13%; Error/Failure 12%; Maintenance 7%; Performance 5% |
| assignment_group | 100.0% | 534 | 32.4% |  |
| close_notes | 98.2% |  |  |  |
| cause | 2.7% |  |  |  |
| u_workaround | 2.1% |  |  |  |
| u_possible_root_cause | 0.0% |  |  |  |
| resolution, known classes only (not 'Unresolved / other') | 60.9% | 11 | 31.3% | Access / account fix 31%; User guidance / no fault 19%; Hardware replaced / repaired 12%; Software fix / reinstall 12%; Restart / power cycle 8% |

### Step 0: resolution fields, tickets of the 8 issues resolved before 7 Sep (12,332 tickets)

| field | fill rate | distinct values | largest value (share of filled) | top values (up to 100 distinct) |
|---|---|---|---|---|
| close_code | 99.2% | 9 | 64.2% | Solved 64%; Integration 12%; Solved Remotely 12%; Solved Remotely (Permanently) 5%; Not Solved 4% |
| resolution | 100.0% | 12 | 40.1% | Unresolved / other 40%; User guidance / no fault 10%; Restart / power cycle 9%; Hardware replaced / repaired 8%; Software fix / reinstall 7% |
| u_resolution_type | 98.3% | 26 | 31.3% | Permanently 31%; Integration 20%; Configuration 13%; In Person 12%; Workaround 5% |
| category | 99.9% | 20 | 42.1% | Application 42%; Hardware 41%; Access 5%; VDI 5%; Storage 2% |
| subcategory | 86.3% | 66 | 40.6% | Performance 41%; Error/Failure 9%; Error 9%; Access 6%; Capacity 4% |
| assignment_group | 100.0% | 205 | 21.5% |  |
| close_notes | 97.5% |  |  |  |
| cause | 3.8% |  |  |  |
| u_workaround | 4.3% |  |  |  |
| u_possible_root_cause | 0.0% |  |  |  |
| resolution, known classes only (not 'Unresolved / other') | 59.9% | 11 | 17.3% | User guidance / no fault 17%; Restart / power cycle 15%; Hardware replaced / repaired 13%; Software fix / reinstall 11%; Known problem / workaround 10% |

### Step 0: known fixes per issue (tickets resolved before 7 Sep)

| issue | tickets | known_fix_share | top_fix | top_fix_share_of_known | classes_seen |
|---|---|---|---|---|---|
| Slow | 5929 | 61.3% | Restart / power cycle | 16.3% | 11 |
| Freezing | 1308 | 57.3% | Restart / power cycle | 20.1% | 11 |
| Crash | 1187 | 60.7% | User guidance / no fault | 25.4% | 11 |
| Boot | 1033 | 62.5% | Hardware replaced / repaired | 30.3% | 11 |
| Disk | 1452 | 27.0% | Disk cleanup | 41.3% | 11 |
| Driver | 1889 | 78.4% | Known problem / workaround | 32.3% | 11 |
| Wi-Fi | 1130 | 76.1% | User guidance / no fault | 21.3% | 11 |
| Battery | 269 | 63.6% | Hardware replaced / repaired | 78.4% | 10 |

### Vector stores: FAISS (IndexFlatIP) against Qdrant (local embedded), same vectors

| store | tickets_stored | vector_size | size on disk (MB) | build (s) | 1,000 queries, top 10 (s) | ms per query | queries_with_same_top10_set_of_100 | queries_with_same_top10_in_same_order_of_100 | largest_cosine_difference | filtered_queries_with_same_top10_set_of_100 |
|---|---|---|---|---|---|---|---|---|---|---|
| faiss_flat | 101047 | 384 | 155.21 | 4.24 | 0.09 | 0.09 | 95 | 92 | 6.56e-07 | 98 |
| qdrant_local | 101047 | 384 | 418.37 | 134.21 | 35.94 | 35.94 | 95 | 92 | 6.56e-07 | 98 |

### Incident groups: choice of the distance threshold on the training weeks (5-fold by week)

| distance threshold | held-out tickets with a known fix | group's most common fix is right (hit@1) | right fix in the group's top 3 (hit@3) | tickets with no group | groups (5 folds x 8 issues) |
|---|---|---|---|---|---|
| 0.3 | 3,383 | 39.73% | 65.83% | 17.8% | 7,336 |
| 0.4 | 3,383 | 38.37% | 65.62% | 5.7% | 4,242 |
| 0.5 | 3,383 | 37.27% | 66.48% | 0.8% | 2,203 |

### Incident groups per issue (training-week tickets, chosen threshold)

| issue | groups | training_tickets | median_group_size | largest_group | singleton_groups |
|---|---|---|---|---|---|
| Battery | 42 | 92 | 1.0 | 25 | 29 |
| Boot | 148 | 347 | 1.0 | 38 | 103 |
| Crash | 183 | 371 | 1.0 | 30 | 133 |
| Disk | 114 | 536 | 1.0 | 278 | 79 |
| Driver | 172 | 963 | 1.0 | 163 | 102 |
| Freezing | 114 | 406 | 1.0 | 53 | 76 |
| Slow | 806 | 2106 | 1.0 | 81 | 538 |
| Wi-Fi | 162 | 681 | 1.0 | 130 | 88 |

### The 10 largest incident groups: Slow / unresponsive

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Slow-1 | double suddenly gone setting option | 81 | 150 | 48 | Hardware replaced / repaired |
| Slow-2 | caption language live ready pop | 57 | 89 | 56 | Network fix |
| Slow-3 | unresponsive unnecessary cleanup disk ended | 55 | 92 | 10 | Restart / power cycle |
| Slow-4 | significantly bios applied temporary plus | 47 | 84 | 41 | Driver / patch update |
| Slow-5 | uplock password lock listed reset | 36 | 79 | 33 | Access / account fix |
| Slow-6 | checker optimization cleanup image scan | 34 | 50 | 33 | Driver / patch update |
| Slow-7 | apply distribution point path country | 33 | 114 | 18 | Disk cleanup |
| Slow-8 | unrelated excel add prod opening | 30 | 58 | 2 | User guidance / no fault |
| Slow-9 | validation hardware ade replacement black | 28 | 61 | 0 |  |
| Slow-10 | validation hardware ade replacement power | 25 | 60 | 6 | Hardware replaced / repaired |

### The 10 largest incident groups: Freezing / hanging

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Freezing-1 | disconnected disconnect verify security ade | 53 | 138 | 21 | Access / account fix |
| Freezing-2 | enable proxy ade got login | 53 | 99 | 17 | Restart / power cycle |
| Freezing-3 | module language course exact associate | 51 | 171 | 15 | Restart / power cycle |
| Freezing-4 | path apply distribution center point | 33 | 113 | 18 | Disk cleanup |
| Freezing-5 | connexus specific single start message | 20 | 63 | 18 | Software fix / reinstall |
| Freezing-6 | stable operating group install policy | 17 | 98 | 8 | Hardware replaced / repaired |
| Freezing-7 | outlook command station stuck send | 9 | 11 | 8 | Hardware replaced / repaired |
| Freezing-8 | run function quit window facing | 8 | 45 | 8 | Restart / power cycle |
| Freezing-9 | zoom collaboration screen apex monitor | 6 | 9 | 2 | Software fix / reinstall |
| Freezing-10 | signature lane tasco pad pharmacy | 6 | 11 | 6 | Known problem / workaround |

### The 10 largest incident groups: Crash / blue screen / restart

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Crash-1 | prod unrelated excel add opening | 30 | 58 | 2 | User guidance / no fault |
| Crash-2 | older prompt key recovery dell | 18 | 24 | 10 | Restart / power cycle |
| Crash-3 | software reset reinstall web default | 14 | 41 | 10 | User guidance / no fault |
| Crash-4 | slack remotely load pst sign | 13 | 24 | 7 | User guidance / no fault |
| Crash-5 | acrobat adobe license pro copy | 11 | 29 | 6 | Software fix / reinstall |
| Crash-6 | unexpectedly slow browser apex chrome | 11 | 26 | 1 | Network fix |
| Crash-7 | unexpectedly tower slow protection asset | 10 | 43 | 3 | User guidance / no fault |
| Crash-8 | outlook freezing station stuck command | 9 | 11 | 8 | Hardware replaced / repaired |
| Crash-9 | recovery key blue screen locker | 9 | 18 | 6 | User guidance / no fault |
| Crash-10 | worker knowledge office virtual mart | 8 | 33 | 6 | User guidance / no fault |

### The 10 largest incident groups: Boot / power

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Boot-1 | pending loading normally internal powered | 38 | 64 | 36 | Restart / power cycle |
| Boot-2 | key recovery unexpectedly policy blue | 18 | 35 | 13 | User guidance / no fault |
| Boot-3 | facing loaner apex machine faulty | 17 | 52 | 15 | Hardware replaced / repaired |
| Boot-4 | detailed serial apex ist apple | 17 | 48 | 16 | Hardware replaced / repaired |
| Boot-5 | critical status site task closed | 12 | 20 | 12 | Auto-cleared / monitoring |
| Boot-6 | port gen apex hardware disconnect | 12 | 21 | 3 | Known problem / workaround |
| Boot-7 | feedback survey value positive negative | 9 | 19 | 0 |  |
| Boot-8 | address charging shipping response replacement | 7 | 33 | 4 | Hardware replaced / repaired |
| Boot-9 | indicate disconnected removed include seat | 7 | 16 | 7 | Network fix |
| Boot-10 | selected certificate appear account way | 7 | 11 | 6 | Software fix / reinstall |

### The 10 largest incident groups: Disk space / storage

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Disk-1 | hoy sitio favor para solo | 278 | 680 | 0 |  |
| Disk-2 | close additionally clean available day | 32 | 85 | 13 | Disk cleanup |
| Disk-3 | software office manager personnel low | 14 | 40 | 9 | Disk cleanup |
| Disk-4 | training room purpose freezing slow | 13 | 43 | 9 | Disk cleanup |
| Disk-5 | stated media security advised increase | 10 | 27 | 6 | Disk cleanup |
| Disk-6 | horizon performance disk media took | 10 | 36 | 9 | Disk cleanup |
| Disk-7 | client yes impacted samp performance | 10 | 28 | 9 | Disk cleanup |
| Disk-8 | survey best greatly received added | 9 | 53 | 3 | Access / account fix |
| Disk-9 | mailbox prod usage size outlook | 8 | 33 | 1 | Software fix / reinstall |
| Disk-10 | para favor error mart sin | 7 | 20 | 0 |  |

### The 10 largest incident groups: Driver reinstall

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Driver-1 | caption live language selected pop | 163 | 264 | 162 | Network fix |
| Driver-2 | remains stable temporary path operating | 129 | 126 | 103 | Restart / power cycle |
| Driver-3 | lane gold signature pharmacy newly | 63 | 326 | 60 | Known problem / workaround |
| Driver-4 | disabled registry source step class | 60 | 62 | 53 | Known problem / workaround |
| Driver-5 | pharmacy instead primary execution printing | 49 | 67 | 45 | Known problem / workaround |
| Driver-6 | static causing feedback headset wired | 28 | 35 | 11 | Known problem / workaround |
| Driver-7 | fully shipping address process number | 28 | 28 | 20 | Hardware replaced / repaired |
| Driver-8 | ade reinstall booting hardware saying | 25 | 43 | 2 | Driver / patch update |
| Driver-9 | register survey best greatly appreciate | 20 | 20 | 20 | Access / account fix |
| Driver-10 | login unable outlined shipping address | 19 | 20 | 12 | User guidance / no fault |

### The 10 largest incident groups: Wi-Fi

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Wi-Fi-1 | remains stable operating removed temporary | 130 | 125 | 104 | Restart / power cycle |
| Wi-Fi-2 | disabled registry parent class navigate | 66 | 65 | 57 | Known problem / workaround |
| Wi-Fi-3 | fully number remote shipping disabled | 28 | 28 | 20 | Hardware replaced / repaired |
| Wi-Fi-4 | office eagle building slack short | 27 | 76 | 17 | User guidance / no fault |
| Wi-Fi-5 | number outlined shipping login disabled | 21 | 22 | 14 | User guidance / no fault |
| Wi-Fi-6 | register survey ensure greatly appreciate | 20 | 20 | 20 | Access / account fix |
| Wi-Fi-7 | parent building change tech support | 14 | 54 | 5 | Known problem / workaround |
| Wi-Fi-8 | icon missing apex number fully | 14 | 20 | 11 | User guidance / no fault |
| Wi-Fi-9 | repair password disabled location confirmed | 14 | 20 | 17 | User guidance / no fault |
| Wi-Fi-10 | gone value control class backup | 11 | 12 | 10 | Restart / power cycle |

### The 10 largest incident groups: Battery / charger

| group | words | training tickets | tickets assigned (all weeks) | known fix | most common fix |
|---|---|---|---|---|---|
| Battery-1 | adaptor dell got working different | 25 | 54 | 22 | Hardware replaced / repaired |
| Battery-2 | cable end working collected close | 7 | 25 | 7 | Hardware replaced / repaired |
| Battery-3 | cable working serial good different | 5 | 12 | 5 | Hardware replaced / repaired |
| Battery-4 |  | 4 | 20 | 3 | Auto-cleared / monitoring |
| Battery-5 |  | 4 | 5 | 4 | User guidance / no fault |
| Battery-6 |  | 3 | 7 | 2 | Hardware replaced / repaired |
| Battery-7 |  | 3 | 9 | 1 | User guidance / no fault |
| Battery-8 |  | 2 | 4 | 0 |  |
| Battery-9 |  | 2 | 2 | 2 | Hardware replaced / repaired |
| Battery-10 |  | 2 | 4 | 2 | Hardware replaced / repaired |

### Fix-label check: does the incident group predict the actual fix better than the issue alone? (validation tickets; the group is the ticket's nearest centroid by its own text; group and issue counts from training tickets)

| issue | validation tickets (known fix, vector) | hit@1 group | hit@1 issue | hit@3 group | hit@3 issue |
|---|---|---|---|---|---|
| TOTAL | 731 | 277 (37.9%) | 194 (26.5%) | 530 (72.5%) | 444 (60.7%) |
| Slow | 347 | 120 (34.6%) | 87 (25.1%) | 230 (66.3%) | 193 (55.6%) |
| Freezing | 42 | 17 (40.5%) | 6 (14.3%) | 31 (73.8%) | 28 (66.7%) |
| Crash | 42 | 18 (42.9%) | 15 (35.7%) | 27 (64.3%) | 26 (61.9%) |
| Boot | 80 | 40 (50.0%) | 32 (40.0%) | 63 (78.8%) | 55 (68.8%) |
| Disk | 26 | 14 (53.8%) | 11 (42.3%) | 18 (69.2%) | 13 (50.0%) |
| Driver | 132 | 35 (26.5%) | 14 (10.6%) | 110 (83.3%) | 93 (70.5%) |
| Wi-Fi | 41 | 14 (34.1%) | 11 (26.8%) | 30 (73.2%) | 15 (36.6%) |
| Battery | 21 | 19 (90.5%) | 18 (85.7%) | 21 (100.0%) | 21 (100.0%) |

### Graph size: nodes per type (graph of the last validation Saturday, 2026-09-05; all tickets resolved before it)

| node_type | nodes |
|---|---|
| pc | 10,532 |
| model | 143 |
| issue | 8 |
| ticket | 12,304 |
| fix | 11 |
| team | 205 |
| software | 200 |
| family | 12 |
| group | 1,741 |

### Graph size: edges per type and per block of the ticket (opened before W22, in W22-W31, in W32-W36), 2026-09-05

| edge_type | edges | before W22 | W22-W31 (train) | W32-W36 (validation) | no block (not from a ticket) |
|---|---|---|---|---|---|
| IS_MODEL | 9,515 | 0 | 0 | 0 | 9,515 |
| HAS_INSTALLED | 951,723 | 0 | 0 | 0 | 951,723 |
| RAISED | 12,304 | 6,105 | 4,550 | 1,649 | 0 |
| UNUSUAL_IN | 23,522 | 0 | 6,526 | 2,426 | 14,570 |
| ABOUT | 14,169 | 6,923 | 5,460 | 1,786 | 0 |
| FIXED_BY | 7,370 | 3,725 | 2,755 | 890 | 0 |
| HANDLED_BY | 12,304 | 6,105 | 4,550 | 1,649 | 0 |
| SEEN_IN | 12 | 0 | 0 | 0 | 12 |
| IN_GROUP | 11,596 | 4,715 | 5,355 | 1,526 | 0 |
| SIMILAR_TO | 105,706 | 48,204 | 42,127 | 15,375 | 0 |

### Graph size per alert Saturday (with the vector edges)

| day | nodes | edges |
|---|---|---|
| 2026-08-08 | 23,632 | 1,137,826 |
| 2026-08-15 | 24,051 | 1,147,921 |
| 2026-08-22 | 24,450 | 1,145,235 |
| 2026-08-29 | 24,788 | 1,146,791 |
| 2026-09-05 | 25,156 | 1,148,221 |

### (a) KG alone, given the ticket's true issue: fix hit@1 / hit@3 / MRR (all validation tickets)

| issue | tickets with a known fix | PageRank + vector edges | PageRank, no vector edges | issue popularity | 5 nearest tickets (vote) |
|---|---|---|---|---|---|
| TOTAL | 801 | 27.3% / 62.0% / 0.494 | 26.6% / 62.3% / 0.490 | 22.2% / 58.2% / 0.448 | 27.1% / 58.4% / 0.484 |
| Slow | 374 | 26.5% / 56.7% / 0.474 | 24.3% / 57.0% / 0.463 | 16.0% / 56.1% / 0.404 | 17.9% / 51.3% / 0.417 |
| Freezing | 47 | 12.8% / 61.7% / 0.412 | 12.8% / 66.0% / 0.416 | 12.8% / 66.0% / 0.414 | 25.5% / 66.0% / 0.493 |
| Crash | 54 | 29.6% / 51.9% / 0.485 | 29.6% / 51.9% / 0.485 | 29.6% / 51.9% / 0.476 | 33.3% / 57.4% / 0.508 |
| Boot | 87 | 42.5% / 77.0% / 0.632 | 43.7% / 77.0% / 0.638 | 39.1% / 69.0% / 0.587 | 35.6% / 79.3% / 0.592 |
| Disk | 34 | 35.3% / 70.6% / 0.534 | 35.3% / 70.6% / 0.532 | 38.2% / 70.6% / 0.549 | 38.2% / 67.6% / 0.550 |
| Driver | 138 | 11.6% / 70.3% / 0.421 | 11.6% / 69.6% / 0.419 | 11.6% / 52.9% / 0.369 | 36.2% / 54.3% / 0.529 |
| Wi-Fi | 46 | 32.6% / 41.3% / 0.483 | 34.8% / 41.3% / 0.487 | 32.6% / 41.3% / 0.483 | 17.4% / 56.5% / 0.413 |
| Battery | 21 | 85.7% / 100.0% / 0.929 | 85.7% / 100.0% / 0.929 | 85.7% / 100.0% / 0.929 | 85.7% / 100.0% / 0.921 |

### (a) KG alone, given the ticket's true issue: fix hit@1 / hit@3 / MRR (scorable tickets (frame row))

| issue | tickets with a known fix | PageRank + vector edges | PageRank, no vector edges | issue popularity | 5 nearest tickets (vote) |
|---|---|---|---|---|---|
| TOTAL | 628 | 24.4% / 59.2% / 0.469 | 23.9% / 59.1% / 0.466 | 19.9% / 55.6% / 0.428 | 25.8% / 54.9% / 0.468 |
| Slow | 326 | 25.2% / 56.1% / 0.465 | 24.2% / 55.8% / 0.460 | 16.6% / 55.8% / 0.408 | 18.7% / 50.6% / 0.420 |
| Freezing | 35 | 17.1% / 57.1% / 0.431 | 17.1% / 57.1% / 0.431 | 17.1% / 57.1% / 0.425 | 22.9% / 60.0% / 0.468 |
| Crash | 38 | 23.7% / 42.1% / 0.425 | 23.7% / 42.1% / 0.424 | 23.7% / 42.1% / 0.413 | 28.9% / 47.4% / 0.449 |
| Boot | 40 | 40.0% / 72.5% / 0.601 | 40.0% / 72.5% / 0.602 | 40.0% / 72.5% / 0.603 | 27.5% / 77.5% / 0.528 |
| Disk | 25 | 44.0% / 72.0% / 0.589 | 44.0% / 72.0% / 0.589 | 44.0% / 72.0% / 0.595 | 44.0% / 68.0% / 0.590 |
| Driver | 123 | 7.3% / 67.5% / 0.391 | 7.3% / 67.5% / 0.391 | 7.3% / 49.6% / 0.335 | 34.1% / 52.0% / 0.513 |
| Wi-Fi | 28 | 32.1% / 35.7% / 0.461 | 32.1% / 35.7% / 0.455 | 32.1% / 35.7% / 0.461 | 25.0% / 57.1% / 0.455 |
| Battery | 13 | 84.6% / 100.0% / 0.923 | 84.6% / 100.0% / 0.923 | 84.6% / 100.0% / 0.923 | 84.6% / 100.0% / 0.910 |

### (a) second target, the incident group: hit@1 / hit@3 / MRR (validation tickets with a group)

| issue | PageRank + vector edges | PageRank, no vector edges | most common group of the issue | tickets with a group |
|---|---|---|---|---|
| TOTAL | 20.5% / 30.4% / 0.294 | 20.1% / 30.8% / 0.294 | 4.8% / 28.0% / 0.198 | 601 |
| Slow | 1.8% / 6.8% / 0.084 | 1.4% / 7.1% / 0.085 | 1.4% / 3.2% / 0.062 | 280 |
| Freezing | 30.3% / 57.6% / 0.461 | 27.3% / 57.6% / 0.446 | 27.3% / 57.6% / 0.444 | 33 |
| Crash | 3.6% / 10.7% / 0.129 | 3.6% / 10.7% / 0.134 | 0.0% / 17.9% / 0.095 | 28 |
| Boot | 24.2% / 48.5% / 0.385 | 24.2% / 48.5% / 0.385 | 13.6% / 37.9% / 0.285 | 66 |
| Disk | 7.1% / 21.4% / 0.240 | 7.1% / 21.4% / 0.243 | 7.1% / 14.3% / 0.230 | 14 |
| Driver | 70.8% / 75.0% / 0.760 | 70.8% / 75.0% / 0.761 | 0.8% / 75.0% / 0.404 | 120 |
| Wi-Fi | 0.0% / 12.8% / 0.117 | 0.0% / 12.8% / 0.119 | 0.0% / 12.8% / 0.108 | 39 |
| Battery | 23.8% / 57.1% / 0.460 | 23.8% / 61.9% / 0.463 | 23.8% / 61.9% / 0.470 | 21 |

### (b) End to end, issue named in the top 3 AND the actual fix in the KG's top 3 / first (tickets / hours) (all tickets)

| issue | scorable tickets | direct + KG (PageRank + vector edges): named | direct + KG (PageRank + vector edges): + fix in top 3 | direct + KG (PageRank + vector edges): + fix first | direct + KG (PageRank, no vector edges): named | direct + KG (PageRank, no vector edges): + fix in top 3 | direct + KG (PageRank, no vector edges): + fix first | mixed + KG (PageRank + vector edges): named | mixed + KG (PageRank + vector edges): + fix in top 3 | mixed + KG (PageRank + vector edges): + fix first | mixed + KG (PageRank, no vector edges): named | mixed + KG (PageRank, no vector edges): + fix in top 3 | mixed + KG (PageRank, no vector edges): + fix first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,158 | 317 / 15,579 h | 121 | 1,158 | 317 / 15,578 h | 120 | 1,139 | 307 / 14,148 h | 121 | 1,139 | 307 / 14,146 h | 118 |
| Slow | 637 | 632 | 182 / 8,217 h | 77 | 632 | 181 / 8,215 h | 76 | 632 | 179 / 7,331 h | 80 | 632 | 178 / 7,329 h | 77 |
| Freezing | 101 | 75 | 11 / 1,514 h | 5 | 75 | 11 / 1,514 h | 5 | 79 | 10 / 1,799 h | 4 | 79 | 10 / 1,799 h | 4 |
| Crash | 75 | 50 | 8 / 336 h | 5 | 50 | 8 / 336 h | 5 | 40 | 8 / 151 h | 5 | 40 | 8 / 151 h | 5 |
| Boot | 77 | 37 | 16 / 2,852 h | 9 | 37 | 16 / 2,852 h | 9 | 44 | 16 / 598 h | 10 | 44 | 16 / 598 h | 10 |
| Disk | 166 | 139 | 13 / 1,529 h | 8 | 139 | 13 / 1,529 h | 8 | 132 | 14 / 2,059 h | 9 | 132 | 14 / 2,059 h | 9 |
| Driver | 225 | 202 | 78 / 1,127 h | 9 | 202 | 79 / 1,128 h | 9 | 204 | 76 / 1,125 h | 9 | 204 | 77 / 1,126 h | 9 |
| Wi-Fi | 57 | 11 | 1 / 1 h | 1 | 11 | 1 / 1 h | 1 | 7 | 3 / 1,083 h | 3 | 7 | 3 / 1,083 h | 3 |
| Battery | 21 | 12 | 8 / 3 h | 7 | 12 | 8 / 3 h | 7 | 1 | 1 / 0 h | 1 | 1 | 1 / 0 h | 1 |

### (b) End to end, issue named in the top 1 AND the actual fix in the KG's top 3 / first (tickets / hours) (all tickets)

| issue | scorable tickets | direct + KG (PageRank + vector edges): named | direct + KG (PageRank + vector edges): + fix in top 3 | direct + KG (PageRank + vector edges): + fix first | direct + KG (PageRank, no vector edges): named | direct + KG (PageRank, no vector edges): + fix in top 3 | direct + KG (PageRank, no vector edges): + fix first | mixed + KG (PageRank + vector edges): named | mixed + KG (PageRank + vector edges): + fix in top 3 | mixed + KG (PageRank + vector edges): + fix first | mixed + KG (PageRank, no vector edges): named | mixed + KG (PageRank, no vector edges): + fix in top 3 | mixed + KG (PageRank, no vector edges): + fix first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 786 | 208 / 8,330 h | 72 | 786 | 209 / 8,328 h | 79 | 766 | 188 / 8,810 h | 76 | 766 | 191 / 8,810 h | 77 |
| Slow | 637 | 520 | 153 / 6,263 h | 58 | 520 | 152 / 6,261 h | 65 | 530 | 147 / 5,691 h | 65 | 530 | 147 / 5,691 h | 66 |
| Freezing | 101 | 38 | 4 / 256 h | 3 | 38 | 4 / 256 h | 3 | 38 | 4 / 1,298 h | 1 | 38 | 4 / 1,298 h | 1 |
| Crash | 75 | 3 | 0 / 0 h | 0 | 3 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 |
| Boot | 77 | 1 | 1 / 53 h | 0 | 1 | 1 / 53 h | 0 | 2 | 0 / 0 h | 0 | 2 | 0 / 0 h | 0 |
| Disk | 166 | 126 | 6 / 649 h | 4 | 126 | 6 / 649 h | 4 | 109 | 5 / 731 h | 3 | 109 | 5 / 731 h | 3 |
| Driver | 225 | 98 | 44 / 1,108 h | 7 | 98 | 46 / 1,108 h | 7 | 85 | 32 / 1,090 h | 7 | 85 | 35 / 1,091 h | 7 |
| Wi-Fi | 57 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 |
| Battery | 21 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 |

### (b) End to end, issue named in the top 3 AND the actual fix in the KG's top 3 / first (tickets / hours) (without the 15 bulk-closed Freezing tickets)

| issue | scorable tickets | direct + KG (PageRank + vector edges): named | direct + KG (PageRank + vector edges): + fix in top 3 | direct + KG (PageRank + vector edges): + fix first | direct + KG (PageRank, no vector edges): named | direct + KG (PageRank, no vector edges): + fix in top 3 | direct + KG (PageRank, no vector edges): + fix first | mixed + KG (PageRank + vector edges): named | mixed + KG (PageRank + vector edges): + fix in top 3 | mixed + KG (PageRank + vector edges): + fix first | mixed + KG (PageRank, no vector edges): named | mixed + KG (PageRank, no vector edges): + fix in top 3 | mixed + KG (PageRank, no vector edges): + fix first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 1,144 | 317 / 15,579 h | 121 | 1,144 | 317 / 15,578 h | 120 | 1,125 | 307 / 14,148 h | 121 | 1,125 | 307 / 14,146 h | 118 |
| Slow | 637 | 632 | 182 / 8,217 h | 77 | 632 | 181 / 8,215 h | 76 | 632 | 179 / 7,331 h | 80 | 632 | 178 / 7,329 h | 77 |
| Freezing | 86 | 61 | 11 / 1,514 h | 5 | 61 | 11 / 1,514 h | 5 | 65 | 10 / 1,799 h | 4 | 65 | 10 / 1,799 h | 4 |
| Crash | 75 | 50 | 8 / 336 h | 5 | 50 | 8 / 336 h | 5 | 40 | 8 / 151 h | 5 | 40 | 8 / 151 h | 5 |
| Boot | 77 | 37 | 16 / 2,852 h | 9 | 37 | 16 / 2,852 h | 9 | 44 | 16 / 598 h | 10 | 44 | 16 / 598 h | 10 |
| Disk | 166 | 139 | 13 / 1,529 h | 8 | 139 | 13 / 1,529 h | 8 | 132 | 14 / 2,059 h | 9 | 132 | 14 / 2,059 h | 9 |
| Driver | 225 | 202 | 78 / 1,127 h | 9 | 202 | 79 / 1,128 h | 9 | 204 | 76 / 1,125 h | 9 | 204 | 77 / 1,126 h | 9 |
| Wi-Fi | 57 | 11 | 1 / 1 h | 1 | 11 | 1 / 1 h | 1 | 7 | 3 / 1,083 h | 3 | 7 | 3 / 1,083 h | 3 |
| Battery | 21 | 12 | 8 / 3 h | 7 | 12 | 8 / 3 h | 7 | 1 | 1 / 0 h | 1 | 1 | 1 / 0 h | 1 |

### (b) End to end, issue named in the top 1 AND the actual fix in the KG's top 3 / first (tickets / hours) (without the 15 bulk-closed Freezing tickets)

| issue | scorable tickets | direct + KG (PageRank + vector edges): named | direct + KG (PageRank + vector edges): + fix in top 3 | direct + KG (PageRank + vector edges): + fix first | direct + KG (PageRank, no vector edges): named | direct + KG (PageRank, no vector edges): + fix in top 3 | direct + KG (PageRank, no vector edges): + fix first | mixed + KG (PageRank + vector edges): named | mixed + KG (PageRank + vector edges): + fix in top 3 | mixed + KG (PageRank + vector edges): + fix first | mixed + KG (PageRank, no vector edges): named | mixed + KG (PageRank, no vector edges): + fix in top 3 | mixed + KG (PageRank, no vector edges): + fix first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 778 | 208 / 8,330 h | 72 | 778 | 209 / 8,328 h | 79 | 760 | 188 / 8,810 h | 76 | 760 | 191 / 8,810 h | 77 |
| Slow | 637 | 520 | 153 / 6,263 h | 58 | 520 | 152 / 6,261 h | 65 | 530 | 147 / 5,691 h | 65 | 530 | 147 / 5,691 h | 66 |
| Freezing | 86 | 30 | 4 / 256 h | 3 | 30 | 4 / 256 h | 3 | 32 | 4 / 1,298 h | 1 | 32 | 4 / 1,298 h | 1 |
| Crash | 75 | 3 | 0 / 0 h | 0 | 3 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 |
| Boot | 77 | 1 | 1 / 53 h | 0 | 1 | 1 / 53 h | 0 | 2 | 0 / 0 h | 0 | 2 | 0 / 0 h | 0 |
| Disk | 166 | 126 | 6 / 649 h | 4 | 126 | 6 / 649 h | 4 | 109 | 5 / 731 h | 3 | 109 | 5 / 731 h | 3 |
| Driver | 225 | 98 | 44 / 1,108 h | 7 | 98 | 46 / 1,108 h | 7 | 85 | 32 / 1,090 h | 7 | 85 | 35 / 1,091 h | 7 |
| Wi-Fi | 57 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 | 1 | 0 / 0 h | 0 |
| Battery | 21 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 | 0 | 0 / 0 h | 0 |

### (c) THE MAIN TABLE, naming and right fix (validation W32-W36; 1,359 scorable tickets, 108,181 hours; 95% interval from 1,000 resamples of PCs)

| row | scorable tickets | named, top 3: tickets | top 3: hours | named, top 1: tickets | top 1: hours | top 3 + right fix (KG top 3): tickets | hours | top 1 + right fix (KG top 3): tickets | hours  | top 3 + fix first: tickets |
|---|---|---|---|---|---|---|---|---|---|---|
| rule b | 1,359 | 991 (923-1,061) | 49,248 (41,278-58,521) | 719 (666-778) | 39,138 (31,841-47,614) |  |  |  |  |  |
| direct | 1,359 | 1,158 (1,084-1,235) | 88,965 (75,886-102,483) | 786 (725-850) | 49,653 (39,867-60,811) |  |  |  |  |  |
| direct + KG | 1,359 | 1,158 (1,084-1,235) | 88,965 (75,886-102,483) | 786 (725-850) | 49,653 (39,867-60,811) | 317 (279-360) | 15,579 (10,750-21,212) | 208 (178-242) | 8,330 (4,925-12,673) | 121 |
| mixed | 1,359 | 1,139 (1,067-1,217) | 85,477 (72,922-99,694) | 766 (705-830) | 49,717 (40,269-60,291) |  |  |  |  |  |
| mixed + KG | 1,359 | 1,139 (1,067-1,217) | 85,477 (72,922-99,694) | 766 (705-830) | 49,717 (40,269-60,291) | 307 (269-349) | 14,148 (9,715-19,307) | 188 (161-220) | 8,810 (5,375-13,001) | 121 |
| direct + KG (no vector edges) | 1,359 | 1,158 (1,084-1,235) | 88,965 (75,886-102,483) | 786 (725-850) | 49,653 (39,867-60,811) | 317 (279-361) | 15,578 (10,750-21,209) | 209 (179-242) | 8,328 (4,922-12,672) | 120 |
| mixed + KG (no vector edges) | 1,359 | 1,139 (1,067-1,217) | 85,477 (72,922-99,694) | 766 (705-830) | 49,717 (40,269-60,291) | 307 (270-350) | 14,146 (9,707-19,302) | 191 (163-224) | 8,810 (5,375-13,001) | 118 |

### (c) THE MAIN TABLE, alerts on the whole fleet (weekly Saturday, one fleet list, 7-day window; 1,127 tickets opened 9 Aug - 6 Sep; 1% and 5% of the scorable PCs per week)

| row | 1%: alerts | 1%: tickets caught | 1%: hours caught | 1%: median days of warning | 5%: alerts | 5%: tickets caught | 5%: hours caught | 5%: median days of warning | 1%: caught with the right fix in the KG's top 3 | 1%: hours with the right fix | 5%: caught with the right fix in the KG's top 3 | 5%: hours with the right fix |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rule b | 14,460 | 94 (73-116) | 3,320 (1,415-6,488) | 3.0 | 34,048 | 215 (182-247) | 8,265 (4,775-12,692) | 3.0 |  |  |  |  |
| direct | 14,460 | 210 (177-244) | 4,296 (2,568-6,489) | 3.0 | 72,305 | 338 (297-380) | 11,568 (7,947-16,072) | 3.0 |  |  |  |  |
| direct + KG | 14,460 | 210 (177-244) | 4,296 (2,568-6,489) | 3.0 | 72,305 | 338 (297-380) | 11,568 (7,947-16,072) | 3.0 | 85 (65-108) | 113 (34-240) | 128 (106-155) | 3,343 (1,161-6,639) |
| mixed | 14,460 | 188 (156-220) | 5,986 (3,750-8,596) | 3.0 | 72,305 | 309 (270-349) | 10,337 (7,060-14,365) | 3.0 |  |  |  |  |
| mixed + KG | 14,460 | 188 (156-220) | 5,986 (3,750-8,596) | 3.0 | 72,305 | 309 (270-349) | 10,337 (7,060-14,365) | 3.0 | 59 (41-78) | 318 (26-890) | 107 (83-134) | 2,110 (673-4,202) |
| direct + KG (no vector edges) | 14,460 | 210 (177-244) | 4,296 (2,568-6,489) | 3.0 | 72,305 | 338 (297-380) | 11,568 (7,947-16,072) | 3.0 | 88 (67-111) | 115 (36-242) | 131 (108-158) | 3,344 (1,162-6,641) |
| mixed + KG (no vector edges) | 14,460 | 188 (156-220) | 5,986 (3,750-8,596) | 3.0 | 72,305 | 309 (270-349) | 10,337 (7,060-14,365) | 3.0 | 61 (43-81) | 319 (26-890) | 110 (86-136) | 2,111 (674-4,203) |

### (d) Five example alerts (caught alerts of the F3 list of mixed_v2 at 1%: one for each issue first, then the next best with a different answer; no identifiers)

| alert | issue | unusual_families | likely_fixes | actual_fix_in_top_3 | actual_fix_was_first | similar_past_tickets_about_the_issue_among_the_300_nearest_with_cosine_0.6_or_more | typical_words_of_the_best_matching_incident_group | pc_had_earlier_tickets | alert_saturday |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Driver reinstall | Graphics card and Network (adapters, DHCP, Wi-Fi) | Known problem / workaround; Driver / patch update; User guidance / no fault | yes | no | 144 | caption live language selected pop | yes | 2026-08-08 |
| 2 | Slow / unresponsive | Orion events and Windows system log and Graphics card | User guidance / no fault; Restart / power cycle; Software fix / reinstall | no | no | 106 | double suddenly gone setting option | yes | 2026-08-08 |
| 3 | Freezing / hanging | Driver errors and driver changes and CPU and kernel | Restart / power cycle; User guidance / no fault; Access / account fix | no | no | 136 | module language course exact associate | yes | 2026-08-22 |
| 4 | Disk space / storage | Disk space and CPU and kernel | Disk cleanup; User guidance / no fault; Software fix / reinstall | yes | no | 283 | hoy sitio favor para solo | no | 2026-08-22 |
| 5 | Driver reinstall | Driver errors and driver changes and Disk space | Known problem / workaround; User guidance / no fault; Driver / patch update | yes | no | 151 | caption live language selected pop | yes | 2026-08-22 |

### Date test: the graph of an alert Saturday holds only tickets resolved before it

| alert_day | tickets_in_graph | latest_resolved_in_graph | days_between_latest_and_alert_day | tickets_resolved_on_or_after_the_day_in_the_graph | tickets_resolved_on_or_after_the_day_not_in_graph | queries_checked | queries_whose_top3_fixes_change_if_the_next_7_days_are_added |
|---|---|---|---|---|---|---|---|
| 2026-08-08 | 10780 | 2026-08-07 | 0.06 | 0 | 1552 | 150 | 20 |
| 2026-08-15 | 11199 | 2026-08-14 | 0.04 | 0 | 1133 | 150 | 52 |
| 2026-08-22 | 11598 | 2026-08-21 | 0.08 | 0 | 734 | 150 | 35 |
| 2026-08-29 | 11936 | 2026-08-28 | 0.02 | 0 | 396 | 150 | 19 |
| 2026-09-05 | 12304 | 2026-09-04 | 0.05 | 0 | 28 | 15 | 1 |
