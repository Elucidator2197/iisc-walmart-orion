# HISTORY_SPLIT_V1: fix type and team by the PC's ticket history (step 21-H, 4 Nov 2026)

Read-only on saved scores. Nothing was trained, scored or re-scored; no pull, off VPN; the test weeks W37-W41 were not read (validation Saturdays W32-W36, 8 Aug to 5 Sep 2026). One process at a time, `nice -n 19`; free disk stayed above 14 GB; 21-W and 21-R were not touched. No git, no tests, no gates, no `make audit`. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file.

## What was done

* **Tickets and scores.** The validation (ticket, issue) pairs of compare_v1 (1,718 pairs; the order and the issue of every pair were checked against the saved `reference.npz`). As in COMPARE_V1 only the ticket's first issue is asked ("given the true issue"): **970 tickets with a fix type, 1,305 with a team** (both counts reproduced). Scores are the saved validation scores of `results/compare_v1/kg/scores/` at the setting chosen on the training weeks (never on validation); the ranker without the graph is the saved score file of `improve_v1` item 2. Overall hit@3 reproduces the published values (fix types B1 36.5, B2 50.3, B3 50.7, PageRank 51.6, ranker 54.0, ranker without graph 50.8; team 46.3, 70.6, 71.6, 72.5, 75.3, 71.1).
* **History groups.** Past ticket = a ticket of the 8 issues resolved before the alert Saturday (the saved ticket table, W05 to W36). A: at least one past ticket about the same issue as the question; B: past tickets but none about this issue; C: no past ticket. Requiring a text vector on the past ticket (the graph's own rule) changes the group of 0 of the 1,718 pairs.
* **B4 (text nearest neighbours)** was dropped from compare_v1 and has no compare_v1 scores. The scores saved by kg_v2 for the same validation queries were used (50 fix types; the 9 generic types' columns removed to get the 41 kept types; team unchanged). Its overall hit@3 is 42.6 (fix types) and 62.7 (team). It was not retuned, so read it as the old B4, not a compare_v1 candidate.
* **Interval.** Difference per ticket (ranker with minus without the graph), resampling PCs with Poisson(1) weights, 1,000 times, same seed as the other tables; the interval is on the group's rate. Every group has at least 30 tickets, so every group has an interval.

## Fix types: right fix type in the top 3 (given the true issue)

| Group | Tickets | B1 issue popularity | B2 issue + hardware model | B3 the PC's own last fix | B4 text nearest neighbours | PageRank (graph 2) alone | ranker without the graph's score | ranker with the graph |
|---|---|---|---|---|---|---|---|---|
| A. past ticket, same issue | 218 | 100 (45.9%) | 140 (64.2%) | 148 (67.9%) | 121 (55.5%) | 148 (67.9%) | 152 (69.7%) | 150 (68.8%) |
| B. past tickets, none about this issue | 51 | 15 (29.4%) | 23 (45.1%) | 27 (52.9%) | 16 (31.4%) | 22 (43.1%) | 22 (43.1%) | 27 (52.9%) |
| C. no past ticket | 701 | 239 (34.1%) | 325 (46.4%) | 317 (45.2%) | 276 (39.4%) | 331 (47.2%) | 319 (45.5%) | 347 (49.5%) |
| All validation tickets | 970 | 354 (36.5%) | 488 (50.3%) | 492 (50.7%) | 413 (42.6%) | 501 (51.6%) | 493 (50.8%) | 524 (54.0%) |

Paired difference, fix types: ranker with the graph minus ranker without it (right label in the top 3; points = percentage points of the group's tickets; interval = 95%, 1,000 PC resamples):

| Group | Tickets | Difference (tickets) | Difference (points) | 95% interval (points) |
|---|---|---|---|---|
| A. past ticket, same issue | 218 | -2 | -0.9 | [-4.2, +2.2] |
| B. past tickets, none about this issue | 51 | +5 | +9.8 | [+0.0, +20.8] |
| C. no past ticket | 701 | +28 | +4.0 | [+1.5, +6.4] |
| All validation tickets | 970 | +31 | +3.2 | [+1.1, +5.2] |

## Support team: right team in the top 3 (given the true issue)

| Group | Tickets | B1 issue popularity | B2 issue + hardware model | B3 the PC's own last fix | B4 text nearest neighbours | PageRank (graph 2) alone | ranker without the graph's score | ranker with the graph |
|---|---|---|---|---|---|---|---|---|
| A. past ticket, same issue | 241 | 146 (60.6%) | 208 (86.3%) | 233 (96.7%) | 228 (94.6%) | 231 (95.9%) | 233 (96.7%) | 235 (97.5%) |
| B. past tickets, none about this issue | 71 | 32 (45.1%) | 43 (60.6%) | 43 (60.6%) | 45 (63.4%) | 59 (83.1%) | 40 (56.3%) | 58 (81.7%) |
| C. no past ticket | 993 | 426 (42.9%) | 670 (67.5%) | 658 (66.3%) | 545 (54.9%) | 656 (66.1%) | 655 (66.0%) | 690 (69.5%) |
| All validation tickets | 1305 | 604 (46.3%) | 921 (70.6%) | 934 (71.6%) | 818 (62.7%) | 946 (72.5%) | 928 (71.1%) | 983 (75.3%) |

Paired difference, team: ranker with the graph minus ranker without it (right label in the top 3; points = percentage points of the group's tickets; interval = 95%, 1,000 PC resamples):

| Group | Tickets | Difference (tickets) | Difference (points) | 95% interval (points) |
|---|---|---|---|---|
| A. past ticket, same issue | 241 | +2 | +0.8 | [+0.0, +2.3] |
| B. past tickets, none about this issue | 71 | +18 | +25.4 | [+15.2, +36.7] |
| C. no past ticket | 993 | +35 | +3.5 | [+1.6, +5.3] |
| All validation tickets | 1305 | +55 | +4.2 | [+2.6, +5.7] |

PCs per group (fix types): A 184, B 48, C 667; (team): A 206, B 68, C 949. Most PCs have one ticket in the validation weeks, so the PC resamples behave like ticket resamples.

## The same split for the PCs on the 1% list (direct model, weekly A4)

The 1% Saturday list of the direct model was rebuilt with the stored list function on the saved weekly scores of every scorable PC: 14,460 alerts over the 5 Saturdays (equals the saved total). The group is that of the alerted PC and the issue the alert names, as of the alert Saturday.

| | Alerts (PC, issue, Saturday) | A: same issue | B: other issues only | C: no past ticket | Distinct PCs | of them A | B | C |
|---|---|---|---|---|---|---|---|---|
| 1% list, W32-W36 | 14,460 | 6,942 (48.0%) | 1,046 (7.2%) | 6,472 (44.8%) | 4,264 | 1,822 | 374 | 2,068 |

By Saturday (alerts A / B / C): W32 1,304 / 229 / 1,365; W33 1,389 / 206 / 1,301; W34 1,422 / 208 / 1,260; W35 1,407 / 191 / 1,288; W36 1,420 / 212 / 1,258.

Distinct PCs are grouped at their first alert. A PC can be alerted again after its alert closes, so the 4,264 PCs carry the 14,460 alerts. 55.2% of the alerts have a past ticket (KG_FACTS_V1 had 55.0% from an approximate rebuild of the list; this one uses the stored list function).

## Reading

1. The hardware-model counts (B2 over B1) help in every group and most where most tickets are: fix types +40 / +8 / +86 tickets and team +62 / +11 / +244 in A / B / C; with a same-issue past ticket the PC's own last fix is the strongest single input (B3 over B2: fix types +8, team +25), and the graph adds nothing there (-2 [-4.2, +2.2] points fix types, +2 [+0.0, +2.3] team).
2. The graph's score helps where the PC has no same-issue past ticket: in C it adds +28 fix-type and +35 team tickets (intervals above 0), and in B the largest gain per ticket, team +25.4 points [+15.2, +36.7] on only 71 tickets and fix types +9.8 points [+0.0, +20.8] on 51 (interval touches 0), and PageRank alone is far ahead of B2 / B3 for team in B (59 of 71 against 43 / 43); C holds 72% (fix types) and 76% (team) of the validation tickets, so it carries the overall gain.
3. On the 1% list the groups are very different from the tickets: 48% of the alerts are A and 45% C (against 22% and 72% of validation tickets), so a live alert more often has a same-issue past ticket than a ticket does, where the PC's own last fix already does most of the work; the 52% of alerts in B and C are where the graph's gain would apply (not measured on the alerts here).

## Limits

* The groups are by the PC's history, not a random split: A tickets are repeat cases (PCs that had the same issue before), so differences between groups mix history with other differences between those PCs. The tickets of B are few (51 fix types, 71 team): read their points with the interval, not alone.
* The ranker with and without the graph is one fit each, one seed (as in IMPROVE_V1 item 2); seed noise of the fit is not in the interval, which resamples PCs only.
* The comparison with the 1% list is counts only: the model's right-fix numbers were not computed on the alerts here (an alert caught a ticket in only some cases; that is KG_FACTS_V1 / COMPARE_V1 part c).
* Methods are at the settings chosen on the training weeks of compare_v1; ties at the edge of the top 3 follow `hit_arrays` of compare_v1.

Scripts: `docs/build_log/HISTORY_SPLIT_V1_scripts/` (h1_prep.py groups, h2_metrics.py hit counts and intervals, h3_alerts.py the 1% list, h4_check.py history rule check, h5_doc.py this file).
