# Tables of kg_v1 (validation W32-W36)

Company data only; counts, hours, shares and group words. Intervals: 95%, 1,000 resamples of PCs.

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
