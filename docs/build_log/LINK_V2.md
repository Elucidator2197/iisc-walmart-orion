# LINK_V2: more tickets through the caller's PC; and a hard-failure target (build log)

Written 31 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file or in `reports/link_v2/` (the user map and the callers were joined in memory; only counts, hours and shares are written; the per-ticket files in `results/link_v2/links/` hold a salted ticket key and a salted PC key, no caller). Test weeks W37-W41 and live weeks W42-W43 were never scored and no ticket opened after the end of W36 (the check set, the extra tickets and every table stop at the window of W36) and no reading dated after 6 Sep 2026 was read; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls; one heavy process at a time; free disk never under 30 GB (floor 20 GB). I did not open, list, count or copy anything in `.secrets/`.

Companions: `USERS_LINK_CHECK.md`, `FUNNEL_AND_HOURS.md`, `KG_V1.md`, `FRAME_V3B.md`, `DIRECT_V1.md`, `reports/link_v2/*.csv` and `tables.md` (every table), `configs/contests/` (no new contest file was needed for the code; the package is `src/ew/link_v2/`), `results/link_v2/` (`links/check.parquet`, `links/extras.parquet`, `failures/`).

Frame: frame_v3b (the brief says frame_v3; frame_v3b is frame_v3 with the Wi-Fi and battery fixes, and is the frame of the direct and mixed runs of steps 16-19). Blocks: train W22-W31, validation W32-W36; W05-W21 ("before") is shown on its own. Hours = resolved minus opened, summed over tickets, no cap; tickets with no resolved time count as tickets with no hours. Intervals: 95%, 1,000 resamples of PCs.

## 1. Answer in short

- **Accuracy: neither caller rule reaches the 85% bar, so the answer is not to adopt.** On the 83,761 tickets (W05-W36) that rules 1-3 (full name, short name, serial) already tie to a PC: the **last logged-in user's PC** gives a PC for 31,422 (37.5%; for 12,360 the caller used 2+ PCs that day and the link is dropped; for 39,979 the caller has no PC in the map that day) and it is **the same PC for 76.9% of them (75.5 to 78.0)**; the **primary user's PC** gives a PC for 11,476 (13.7%) and is the same PC for **58.2% (56.5 to 59.8)**. The result is the same in train (77.9% / 59.1%) and validation (77.1% / 62.9%). By originating rule: full name 76.5% / 55.6%, serial 78.9% / 65.2%, short name 1% (the short-name link is itself the weak one). By issue (last-user rule): 66% (Boot) to 86% (Disk); the 8 issues together 78.2%, the 7 left-out device issues 64.8%, tickets about no device issue 79.5%.
- **Variants that are not in the brief do not reach the bar either:** the last-user PC that is the same unique PC on the day before, the day and the day after: 81.5% (80.4 to 82.4) for 27,091 tickets; last and primary agreeing: 75.5%; both: 80.5%.
- **Extra tickets (not adopted, so only measured):** if the last-user rule were added, 562,299 more tickets W05-W36 would be tied to a PC, 561,667 of them in P (the PC has a reading before the ticket): 5.2 times the existing P (108,316), 55,570 device tickets (1.9 times the existing 29,026) and **29,540 8-issue tickets (2.3 times the existing 13,011)** with 7.2 million hours (5.1 times; the hours are dominated by a few tickets open for months). In the train block 9,258 more 8-issue tickets (existing 4,686), in validation 4,485 (existing 1,798). The primary rule adds 19,782 8-issue tickets, the two together (last, else primary) 41,382. At the accuracy measured on the 8-issue check tickets (78.2%, 55.4%) about 6,400 (last) and 8,800 (primary) of those extra 8-issue tickets would sit on the wrong PC; and the unlinked tickets may be harder than the check tickets, so these are lower bounds.
- **Step 5 (rebuild the labels and rerun the pipelines) was not run:** the decision rule says adopt only at 85%. Nothing in the frame, the labels or the earlier results was changed.
- **Step 6, hard failures (independent of linking):** the label (event 41 Kernel-Power or an Orion system-crash event in S .. S+6) is true for **17.8% of PC-weeks** (17.7% in train, 18.0% in validation; between 16.4% and 19.3% a week). It is almost all event 41 (17.7% of PC-weeks); the Orion system-crash event is 2.0% and nearly always together with event 41. A blue screen (bugcheck event 1001) is not in the system-event tables, so it could not be part of the label. Direct A4 trained on the label: **ROC-AUC 0.743 (0.737 to 0.749)**, average precision 0.465 (2.6 times the base rate). The 1% of PCs flagged each Saturday (11,555 PC-weeks of the 1.16 million) hold 10,237 failures (88.6% precision, **4.9 times** random, 4.75 to 5.09), the 5% (57,776) hold 39,915 (69.1%, 3.8 times). Of the 197,801 failure PC-weeks of W32-W35 only 370 (0.19%) have an 8-issue ticket on the same PC the same week: **the tickets miss more than 99.8% of the hard failures**; a PC-week with a failure is 2.4 times as likely to have a ticket as one without, and 35% of the PC-weeks with an 8-issue ticket have a failure.
- **Tickets after a failure:** of the 1,504 validation 8-issue tickets opened by 6 Sep, 446 (29.7%, 27.1 to 32.1) follow a hard failure on the same PC within the 14 days before: the fleet rate of such a 14-day window is 28.3%, so **no lift (1.05)**; only Disk space stands out (91 of 176, 51.7%, lift 1.8). The lift of 2.4 above is for failures in the same week as the ticket, which include restarts that follow the ticket.
- **The hard-failure score as an input does not help the 8 issues:** A4 + the score against A4: top-3 naming -6 tickets (-16 to +3), top-1 +0 (-17 to +17); early warning at 1% +7 tickets (-7 to +22), at 5% -1 (-20 to +17); ROC-AUC differences within 0.002 for every issue.

## 2. What was done

**User map (job F).** `data/raw/orion/backfill_vpn2/users/` holds 18.6 million change rows (host, day, primary user, last logged-in user, and the key form of each: the text after the last backslash and before the first @). Hosts were mapped to registry PCs and only registry PCs whose operating system starts with "Windows" were kept (18.43 million rows, 390,485 PCs). Change rows became intervals (a value holds until the day before the PC's next change row, or to 27 Oct), and for each rule one row per PC and day: 49 million (user, day) cells for each rule. 9.1 million (user, day) cells of the last-user rule (19%) and 7.3 million of the primary rule (15%) have 2 or more PCs.

**Rules.** The caller field (`caller_id`) is turned into its key form (lower-cased, trimmed, after the last backslash, before the first @). For a ticket opened on day D:
- *last*: the PC whose last logged-in user has that key on D;
- *primary*: the PC whose primary user has that key on D.
A rule links the ticket only when exactly one PC has the caller on D; two or more means the caller used several PCs that day and no link is made (counted). 3,856,711 of the 3,998,450 tickets of the store have no PC from the current rules; 3,856,683 of them have a caller key.

**Check set.** The tickets that rules 1-3 tie to a PC (`link_v5` = full name, short name or serial, with its registry PC): 100,878 in the store, 83,761 opened up to the end of W36. Accuracy = among those for which a rule gives a PC, the share where it is the PC of the existing link. Recall = the same count over all check tickets. This is a different question from step 10c: there it was "is the caller the last user of the tied PC" (71.5%), here it is "is the tied PC the caller's unique last-user PC" after dropping the ambiguous callers.

**Extra tickets.** Tickets with no PC in `ticket_links` for which a rule gives a PC; the issues are the unchanged rules of the EDA (`issue_rules.py`: the 8 predicted issues and the 7 left-out device issues); P membership as in `ew.issue_b.population` (the PC has an Orion reading on a day before the ticket; the conflict test is not needed because no other rule fires); blocks by the Saturday window the ticket opens in; hours as in P (a resolved time on or after 29 Oct, or before the opened time, has no hours).

## 3. Decision

| rule | accuracy on the check set | bar | decision |
|---|---|---|---|
| last logged-in user's PC | 76.9% (75.5 to 78.0) | 85% | do not adopt |
| primary user's PC | 58.2% (56.5 to 59.8) | 85% | do not adopt |

Two reasons for the gap that show in the tables: the callers of many tickets use more than one PC on the day (the 2+ PC drop already removes 12,360 of the 83,761), and the user map gives the last user of the day, so a caller who logged in on another PC later that day moves the link. The share of the originating links that are themselves suspect (the short-name rule, 4,824 tickets) is only 5.8% of the check set; without it the last rule reaches 77.4%, still short. If the project later wants these tickets, the accuracy would have to come from a stricter rule (the stable variant is the best seen, 81.5%) or from the time of day (the map holds days, not hours).

## 4. Step 5, not run

Adopting would have meant rebuilding the labels of the frame rows (new positives on existing PC-weeks, new case rows with no features, control rows that become cases), and rerunning direct (steps 16-17), mixed (step 18) and the knowledge graph (step 19). With accuracy below the bar none of that was done, and no stored row or file of an earlier contest was touched. The main table of step 19 therefore has no "new" column.

## 5. Step 6: the hard-failure target

**Label.** For a frame row (PC, Saturday S): 1 when, in the days S .. S+6, the PC has an unclean shutdown (Windows event 41, Kernel-Power: `evid_41` of the system-event table) or an Orion system-crash event (`ev_system_crash` of the Orion event table). The tables are read with the frame's readers. Bugcheck 1001: not present, the system-event tables only carry the 24 kept numbered events and "other" (no 1001 column), so it is not part of the label. Rows 71,631 (train W22-W31) and 65,943 (validation W32-W36).

**One rule shapes the measures.** The frame never reads a reading dated after 6 Sep 2026. The window of the last validation Saturday (5 Sep) therefore holds only 2 of its 7 days: those 11,730 rows have no complete label and are left out of every measure of the label (W32-W35: 54,213 rows). Their score is still used in the stacking test, because it only uses readings up to S-1. For the tickets-after-a-failure measure the 294 validation tickets opened after 6 Sep are left out (their 14-day look-back is not fully readable): 1,504 of 1,798 remain.

**Model.** Direct A4 (XGBoost, the step-16 setting, the 924 inputs of A4), one model on the label, the same frame rows, 5 out-of-fold fits by week for the training scores. Flags: each Saturday the rows with the highest score are flagged until their frame weights reach 1% or 5% of that Saturday's eligible PCs.

**Reading the numbers.** The label is mostly event 41, which also records a power-button hold or a power cut, not only a crash; so "hard failure" here means an unclean shutdown. Counts of "failures caught" are fleet-weighted PC-weeks (one PC can fail on several days of a week and counts once). Lift over random = the share of failures among the flagged PC-weeks over the base rate (17.97%).

**Stacking test.** The out-of-fold score (training rows) and the full-fit score (validation rows) are added to the 924 inputs of A4 (925 inputs, 8 issues, 6 fits each); the scores of both are calibrated as in step 19 (isotonic, W28-W31). Paired intervals as in the earlier steps.

## 6. Choices of this step (the brief left them open)

1. "Windows registry PCs": registry PCs whose `operating_system` starts with Windows (345,452 Windows 11, 33,764 Windows 10, 9,243 Chinese-language Windows 11 of 439,223 registry PCs). Virtual machines were not removed.
2. "Drop a link when the caller used two or more PCs that day": evaluated per rule (a caller with two last-user PCs that day gets no last-user link; a caller with two primary PCs gets no primary link).
3. The check set uses `link_v5` rules 1-3, as step 10c; the text-name links (rule 4) are neither in the check set nor in the unlinked tickets.
4. Accuracy is reported among the tickets for which a rule gives a PC (the rule's precision) and as recall over all check tickets; the 85% bar is applied to the precision.
5. Only tickets opened up to the end of W36 are counted, so the "all" rows are W05-W36 and not the whole pull (W05-W44).
6. Frame: frame_v3b (see above).

## 7. What was built

| piece | where |
|---|---|
| user-map lookup | `src/ew/link_v2/usermap.py` (daily cells per rule, 2+ PCs counted) |
| steps 1-3 (links, check set, extra tickets) | `src/ew/link_v2/link.py`; tables `tables.py` |
| step 6 | `src/ew/link_v2/failures.py` |
| render | `src/ew/link_v2/render.py` |
| commands | `python -m ew.link_v2 links | tables | failures [reuse] | render` |
| files | `results/link_v2/links/check.parquet` (83,761 + the W37-W44 check tickets), `extras.parquet`, `results/link_v2/failures/labels.parquet`, `hf_score_*.npy` |

## 8. Caveats

- The check set's "truth" is the existing links, which are not perfect (the short-name rule agrees 1%, the serial rule 79% with the last-user PC); the accuracy of a rule against them is a lower bound if the existing link is wrong and an upper bound if the unlinked tickets are harder.
- The unlinked tickets differ from the check tickets (they have no host name or serial in the ticket): they may be mostly access and account issues where the caller's PC is less meaningful. The accuracy on the 7 left-out device issues (64.8%) and on 'not a device issue' (79.5%) hints at the spread.
- The map has days, not hours: a caller who used two PCs in a day is dropped, and one who moved late in the day moves the link.
- 47.7% of the check tickets (39,979) get no PC from the last-user rule: the callers' names or ids are not the map's login ids (1,308 caller values contain a space, a name instead of a login) or the caller never logged in on a registry Windows PC that day.
- The hard-failure label counts event 41 from a power-button hold as a failure; the Orion crash event adds almost nothing (2.0% of PC-weeks, nearly all with event 41). No bugcheck 1001.
- The hard-failure measures stop at W35 for the label (5 Sep rows have 2 of 7 days); the stacking test uses all five validation weeks.
- The 14-day pre-ticket window has a base rate of 28.3% for any PC, so 29.7% is no signal; the 2.4 lift in the same week mixes causes and consequences of the ticket.

## 9. Time and disk

Compute: user map and links 149-169 s (run twice, the second adds the day-before and day-after lookups); tables 5 s; hard-failure label under 2 min, model 38 s, tickets 6 s, stacking test 310 s, measures 7 s (twice). About 12 minutes of computing, about 45 minutes in all with the code. Disk: `results/link_v2` 35 MB, `reports/link_v2` 0.2 MB. Cleanup: removed the empty temp folder results/link_v2/_tmp, the scratch outputs and the bytecode caches of the new package (about 0.01 GB); the per-ticket files (35 MB) are the product and are kept; free disk 30.1 GB.

# Tables (also in `reports/link_v2/tables.md`; csv files beside it)

Counts, hours and shares only. Hours = resolved minus opened, summed, no cap; tickets with no resolved time count with no hours. Intervals: 95%, 1,000 resamples of PCs.

## Accuracy of the caller rules and the decision

#### Decision (accuracy = the rule's PC is the PC of the name / serial link, among the check tickets for which the rule gives a PC)

| rule | accuracy on the check set | bar | meets the bar | decision |
|---|---|---|---|---|
| last | 76.9% (75.5 to 78.0) | 85% | False | do not adopt |
| primary | 58.2% (56.5 to 59.8) | 85% | False | do not adopt |
| stable | 81.5% (80.4 to 82.4) | 85% | False | do not adopt |
| agree | 75.5% (73.8 to 77.0) | 85% | False | do not adopt |
| stable and agree | 80.5% (79.1 to 81.9) | 85% | False | do not adopt |

#### Accuracy, overall (the two caller rules of the brief, then three variants that are not in the brief)

| set | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| all check tickets W05-W36 | last | 83,761 | 39,979 | 12,360 | 31,422 | 24,172 | 76.9% (75.5 to 78.0) | 28.9% |
| all check tickets W05-W36 | primary | 83,761 | 71,069 | 1,216 | 11,476 | 6,683 | 58.2% (56.5 to 59.8) | 8.0% |
| all check tickets W05-W36 | stable | 83,761 |  |  | 27,091 | 22,083 | 81.5% (80.4 to 82.4) | 26.4% |
| all check tickets W05-W36 | agree | 83,761 |  |  | 6,585 | 4,972 | 75.5% (73.8 to 77.0) | 5.9% |
| all check tickets W05-W36 | stable and agree | 83,761 |  |  | 5,549 | 4,469 | 80.5% (79.1 to 81.9) | 5.3% |

#### By the rule that linked the ticket originally

| existing link rule | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| full name | last | 50,107 | 23,631 | 6,707 | 19,769 | 15,126 | 76.5% (75.3 to 77.6) | 30.2% |
| full name | primary | 50,107 | 41,725 | 881 | 7,501 | 4,174 | 55.6% (54.3 to 57.0) | 8.3% |
| serial | last | 28,830 | 11,747 | 5,626 | 11,457 | 9,044 | 78.9% (78.0 to 79.9) | 31.4% |
| serial | primary | 28,830 | 24,660 | 322 | 3,848 | 2,507 | 65.2% (63.3 to 67.0) | 8.7% |
| short name | last | 4,824 | 4,601 | 27 | 196 | 2 | 1.0% (0.0 to 100.0) | 0.0% |
| short name | primary | 4,824 | 4,684 | 13 | 127 | 2 | 1.6% (0.0 to 100.0) | 0.0% |

#### By block

| block | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| before | last | 40,879 | 20,527 | 4,669 | 15,683 | 11,944 | 76.2% (74.5 to 77.5) | 29.2% |
| before | primary | 40,879 | 35,040 | 530 | 5,309 | 2,960 | 55.8% (53.9 to 57.7) | 7.2% |
| train | last | 29,438 | 13,082 | 5,136 | 11,220 | 8,744 | 77.9% (76.5 to 79.1) | 29.7% |
| train | primary | 29,438 | 24,840 | 464 | 4,134 | 2,445 | 59.1% (56.9 to 61.3) | 8.3% |
| validation | last | 13,444 | 6,370 | 2,555 | 4,519 | 3,484 | 77.1% (75.1 to 78.7) | 25.9% |
| validation | primary | 13,444 | 11,189 | 222 | 2,033 | 1,278 | 62.9% (60.2 to 65.4) | 9.5% |

#### By caller form (does the caller value contain a space: a name instead of a login)

| caller value has a space | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| False | last | 82,453 | 38,671 | 12,360 | 31,422 | 24,172 | 76.9% (75.5 to 78.0) | 29.3% |
| False | primary | 82,453 | 69,761 | 1,216 | 11,476 | 6,683 | 58.2% (56.5 to 59.8) | 8.1% |
| True | last | 1,308 | 1,308 | 0 | 0 | 0 |  | 0.0% |
| True | primary | 1,308 | 1,308 | 0 | 0 | 0 |  | 0.0% |

#### Without the short-name links (a rule with 0.1% agreement in step 10c)

| set | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| check tickets without the short-name link | last | 78,937 | 35,378 | 12,333 | 31,226 | 24,170 | 77.4% (76.6 to 78.2) | 30.6% |
| check tickets without the short-name link | primary | 78,937 | 66,385 | 1,203 | 11,349 | 6,681 | 58.9% (57.7 to 60.0) | 8.5% |
| check tickets without the short-name link | stable | 78,937 |  |  | 27,015 | 22,081 | 81.7% (80.8 to 82.6) | 28.0% |
| check tickets without the short-name link | agree | 78,937 |  |  | 6,547 | 4,970 | 75.9% (74.6 to 77.3) | 6.3% |
| check tickets without the short-name link | stable and agree | 78,937 |  |  | 5,537 | 4,467 | 80.7% (79.2 to 82.1) | 5.7% |

#### By issue (a ticket counts under each issue it fits)

| issue (a ticket counts under each issue it fits) | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| Slow | last | 4,657 | 1,157 | 1,128 | 2,372 | 1,875 | 79.0% (77.2 to 80.8) | 40.3% |
| Slow | primary | 4,657 | 3,924 | 79 | 654 | 368 | 56.3% (52.3 to 60.1) | 7.9% |
| Freezing | last | 867 | 382 | 124 | 361 | 285 | 78.9% (74.6 to 83.6) | 32.9% |
| Freezing | primary | 867 | 760 | 9 | 98 | 52 | 53.1% (42.1 to 64.6) | 6.0% |
| Crash | last | 1,050 | 209 | 292 | 549 | 460 | 83.8% (80.5 to 86.8) | 43.8% |
| Crash | primary | 1,050 | 825 | 18 | 207 | 124 | 59.9% (52.2 to 66.8) | 11.8% |
| Boot | last | 1,089 | 485 | 224 | 380 | 251 | 66.1% (49.0 to 82.1) | 23.0% |
| Boot | primary | 1,089 | 964 | 13 | 112 | 45 | 40.2% (30.8 to 50.5) | 4.1% |
| Disk | last | 596 | 172 | 80 | 344 | 295 | 85.8% (81.7 to 89.4) | 49.5% |
| Disk | primary | 596 | 500 | 14 | 82 | 34 | 41.5% (30.5 to 52.6) | 5.7% |
| Driver | last | 1,469 | 93 | 655 | 721 | 532 | 73.8% (70.4 to 76.9) | 36.2% |
| Driver | primary | 1,469 | 1,186 | 27 | 256 | 137 | 53.5% (47.0 to 59.9) | 9.3% |
| Wi-Fi | last | 1,020 | 165 | 371 | 484 | 389 | 80.4% (76.9 to 84.0) | 38.1% |
| Wi-Fi | primary | 1,020 | 822 | 18 | 180 | 97 | 53.9% (46.2 to 61.8) | 9.5% |
| Battery | last | 276 | 95 | 35 | 146 | 122 | 83.6% (76.4 to 90.4) | 44.2% |
| Battery | primary | 276 | 243 | 2 | 31 | 21 | 67.7% (51.6 to 84.8) | 7.6% |
| 8 issues (any) | last | 9,527 | 2,571 | 2,417 | 4,539 | 3,550 | 78.2% (75.8 to 80.3) | 37.3% |
| 8 issues (any) | primary | 9,527 | 8,011 | 152 | 1,364 | 756 | 55.4% (52.5 to 58.3) | 7.9% |
| 7 left-out device issues (any) | last | 15,448 | 7,974 | 2,092 | 5,382 | 3,490 | 64.8% (63.5 to 66.3) | 22.6% |
| 7 left-out device issues (any) | primary | 15,448 | 11,937 | 406 | 3,105 | 1,346 | 43.3% (41.6 to 45.3) | 8.7% |
| not a device issue | last | 60,780 | 29,954 | 8,373 | 22,453 | 17,848 | 79.5% (77.8 to 80.7) | 29.4% |
| not a device issue | primary | 60,780 | 52,663 | 716 | 7,401 | 4,777 | 64.5% (62.1 to 66.7) | 7.9% |

#### By issue and block

| block | issue | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|---|
| before | Slow | last | 2,268 | 635 | 433 | 1,200 | 931 | 77.6% (75.1 to 80.0) | 41.0% |
| before | Slow | primary | 2,268 | 1,945 | 35 | 288 | 156 | 54.2% (48.5 to 60.1) | 6.9% |
| before | Freezing | last | 475 | 186 | 64 | 225 | 181 | 80.4% (74.5 to 85.9) | 38.1% |
| before | Freezing | primary | 475 | 417 | 3 | 55 | 32 | 58.2% (43.9 to 72.7) | 6.7% |
| before | Crash | last | 617 | 119 | 174 | 324 | 261 | 80.6% (76.0 to 84.9) | 42.3% |
| before | Crash | primary | 617 | 488 | 13 | 116 | 65 | 56.0% (45.2 to 65.1) | 10.5% |
| before | Boot | last | 559 | 237 | 77 | 245 | 151 | 61.6% (40.7 to 85.0) | 27.0% |
| before | Boot | primary | 559 | 509 | 4 | 46 | 18 | 39.1% (23.4 to 57.1) | 3.2% |
| before | Disk | last | 324 | 80 | 34 | 210 | 184 | 87.6% (83.0 to 91.9) | 56.8% |
| before | Disk | primary | 324 | 274 | 7 | 43 | 20 | 46.5% (32.4 to 60.5) | 6.2% |
| before | Driver | last | 412 | 28 | 147 | 237 | 180 | 75.9% (70.7 to 81.2) | 43.7% |
| before | Driver | primary | 412 | 311 | 10 | 91 | 48 | 52.7% (42.3 to 63.0) | 11.7% |
| before | Wi-Fi | last | 312 | 87 | 54 | 171 | 148 | 86.5% (81.3 to 91.5) | 47.4% |
| before | Wi-Fi | primary | 312 | 269 | 4 | 39 | 26 | 66.7% (51.8 to 80.7) | 8.3% |
| before | Battery | last | 143 | 51 | 12 | 80 | 67 | 83.8% (74.6 to 92.0) | 46.9% |
| before | Battery | primary | 143 | 133 | 0 | 10 | 6 | 60.0% (25.0 to 90.9) | 4.2% |
| before | 8 issues (any) | last | 4,499 | 1,330 | 875 | 2,294 | 1,775 | 77.4% (73.0 to 80.8) | 39.5% |
| before | 8 issues (any) | primary | 4,499 | 3,835 | 68 | 596 | 324 | 54.4% (50.0 to 58.5) | 7.2% |
| train | Slow | last | 1,727 | 382 | 504 | 841 | 671 | 79.8% (76.6 to 83.0) | 38.9% |
| train | Slow | primary | 1,727 | 1,420 | 34 | 273 | 151 | 55.3% (48.9 to 61.5) | 8.7% |
| train | Freezing | last | 284 | 147 | 41 | 96 | 77 | 80.2% (71.3 to 88.7) | 27.1% |
| train | Freezing | primary | 284 | 251 | 4 | 29 | 13 | 44.8% (27.6 to 64.0) | 4.6% |
| train | Crash | last | 322 | 65 | 84 | 173 | 150 | 86.7% (80.9 to 92.2) | 46.6% |
| train | Crash | primary | 322 | 250 | 4 | 68 | 41 | 60.3% (47.1 to 73.3) | 12.7% |
| train | Boot | last | 367 | 163 | 105 | 99 | 76 | 76.8% (67.7 to 84.9) | 20.7% |
| train | Boot | primary | 367 | 319 | 5 | 43 | 17 | 39.5% (25.0 to 54.6) | 4.6% |
| train | Disk | last | 199 | 56 | 32 | 111 | 95 | 85.6% (78.7 to 91.7) | 47.7% |
| train | Disk | primary | 199 | 165 | 6 | 28 | 9 | 32.1% (16.7 to 50.0) | 4.5% |
| train | Driver | last | 835 | 33 | 441 | 361 | 273 | 75.6% (71.5 to 79.9) | 32.7% |
| train | Driver | primary | 835 | 683 | 16 | 136 | 68 | 50.0% (41.2 to 58.6) | 8.1% |
| train | Wi-Fi | last | 617 | 53 | 290 | 274 | 207 | 75.5% (69.9 to 80.7) | 33.5% |
| train | Wi-Fi | primary | 617 | 486 | 13 | 118 | 55 | 46.6% (37.2 to 56.7) | 8.9% |
| train | Battery | last | 93 | 32 | 14 | 47 | 38 | 80.9% (68.4 to 92.2) | 40.9% |
| train | Battery | primary | 93 | 78 | 1 | 14 | 11 | 78.6% (53.8 to 100.0) | 11.8% |
| train | 8 issues (any) | last | 3,679 | 854 | 1,181 | 1,644 | 1,304 | 79.3% (77.2 to 81.3) | 35.4% |
| train | 8 issues (any) | primary | 3,679 | 3,045 | 65 | 569 | 304 | 53.4% (48.8 to 57.8) | 8.3% |
| validation | Slow | last | 662 | 140 | 191 | 331 | 273 | 82.5% (78.4 to 86.4) | 41.2% |
| validation | Slow | primary | 662 | 559 | 10 | 93 | 61 | 65.6% (54.7 to 75.0) | 9.2% |
| validation | Freezing | last | 108 | 49 | 19 | 40 | 27 | 67.5% (52.6 to 82.1) | 25.0% |
| validation | Freezing | primary | 108 | 92 | 2 | 14 | 7 | 50.0% (23.5 to 77.8) | 6.5% |
| validation | Crash | last | 111 | 25 | 34 | 52 | 49 | 94.2% (86.7 to 100.0) | 44.1% |
| validation | Crash | primary | 111 | 87 | 1 | 23 | 18 | 78.3% (60.0 to 94.1) | 16.2% |
| validation | Boot | last | 163 | 85 | 42 | 36 | 24 | 66.7% (47.7 to 84.2) | 14.7% |
| validation | Boot | primary | 163 | 136 | 4 | 23 | 10 | 43.5% (23.1 to 65.0) | 6.1% |
| validation | Disk | last | 73 | 36 | 14 | 23 | 16 | 69.6% (50.0 to 88.0) | 21.9% |
| validation | Disk | primary | 73 | 61 | 1 | 11 | 5 | 45.5% (15.4 to 80.0) | 6.8% |
| validation | Driver | last | 222 | 32 | 67 | 123 | 79 | 64.2% (54.7 to 73.5) | 35.6% |
| validation | Driver | primary | 222 | 192 | 1 | 29 | 21 | 72.4% (54.5 to 88.9) | 9.5% |
| validation | Wi-Fi | last | 91 | 25 | 27 | 39 | 34 | 87.2% (75.9 to 96.4) | 37.4% |
| validation | Wi-Fi | primary | 91 | 67 | 1 | 23 | 16 | 69.6% (50.0 to 88.9) | 17.6% |
| validation | Battery | last | 40 | 12 | 9 | 19 | 17 | 89.5% (75.0 to 100.0) | 42.5% |
| validation | Battery | primary | 40 | 32 | 1 | 7 | 4 | 57.1% (14.3 to 100.0) | 10.0% |
| validation | 8 issues (any) | last | 1,349 | 387 | 361 | 601 | 471 | 78.4% (74.7 to 81.7) | 34.9% |
| validation | 8 issues (any) | primary | 1,349 | 1,131 | 19 | 199 | 128 | 64.3% (57.2 to 71.1) | 9.5% |

#### By month of the ticket

| month | rule | check tickets | no PC for the caller | dropped (caller used 2+ PCs that day) | rule gives a PC | same PC as the name/serial link | accuracy (95%) | recall of all check tickets |
|---|---|---|---|---|---|---|---|---|
| 2026-01 | last | 1 | 1 | 0 | 0 | 0 |  | 0.0% |
| 2026-01 | primary | 1 | 1 | 0 | 0 | 0 |  | 0.0% |
| 2026-02 | last | 8,945 | 4,411 | 873 | 3,661 | 2,781 | 76.0% (71.8 to 79.0) | 31.1% |
| 2026-02 | primary | 8,945 | 7,709 | 102 | 1,134 | 643 | 56.7% (53.4 to 59.9) | 7.2% |
| 2026-03 | last | 10,323 | 5,252 | 1,118 | 3,953 | 2,920 | 73.9% (71.5 to 76.2) | 28.3% |
| 2026-03 | primary | 10,323 | 8,864 | 132 | 1,327 | 730 | 55.0% (52.0 to 58.0) | 7.1% |
| 2026-04 | last | 10,483 | 5,334 | 1,256 | 3,893 | 2,970 | 76.3% (74.2 to 78.2) | 28.3% |
| 2026-04 | primary | 10,483 | 8,924 | 146 | 1,413 | 777 | 55.0% (51.9 to 58.2) | 7.4% |
| 2026-05 | last | 11,334 | 5,643 | 1,435 | 4,256 | 3,324 | 78.1% (76.4 to 79.7) | 29.3% |
| 2026-05 | primary | 11,334 | 9,705 | 157 | 1,472 | 827 | 56.2% (53.0 to 59.4) | 7.3% |
| 2026-06 | last | 13,079 | 5,919 | 2,147 | 5,013 | 3,823 | 76.3% (74.6 to 77.9) | 29.2% |
| 2026-06 | primary | 13,079 | 11,068 | 193 | 1,818 | 1,078 | 59.3% (56.3 to 62.1) | 8.2% |
| 2026-07 | last | 13,336 | 5,689 | 2,468 | 5,179 | 4,148 | 80.1% (78.4 to 81.5) | 31.1% |
| 2026-07 | primary | 13,336 | 11,219 | 218 | 1,899 | 1,121 | 59.0% (56.3 to 61.9) | 8.4% |
| 2026-08 | last | 11,758 | 5,676 | 2,105 | 3,977 | 3,054 | 76.8% (74.9 to 78.5) | 26.0% |
| 2026-08 | primary | 11,758 | 9,808 | 201 | 1,749 | 1,104 | 63.1% (60.5 to 65.7) | 9.4% |
| 2026-09 | last | 4,502 | 2,054 | 958 | 1,490 | 1,152 | 77.3% (74.6 to 79.9) | 25.6% |
| 2026-09 | primary | 4,502 | 3,771 | 67 | 664 | 403 | 60.7% (56.5 to 64.8) | 9.0% |

## Extra tickets and hours

#### Existing population P (name, serial, name in the text), tickets opened up to the end of W36

| block | P tickets | device tickets | 8-issue tickets | 8-issue tickets without a resolved time | 8-issue hours | all hours |
|---|---|---|---|---|---|---|
| W05-W21 (before the blocks) | 53,861 | 14,644 | 6,527 | 113 | 958,457 | 5,279,655 |
| train W22-W31 | 36,734 | 9,927 | 4,686 | 49 | 338,572 | 2,499,217 |
| validation W32-W36 | 17,721 | 4,455 | 1,798 | 57 | 131,374 | 1,017,726 |
| all W05-W36 | 108,316 | 29,026 | 13,011 | 219 | 1,428,402 | 8,796,599 |

#### Extra tickets if the rule 'last logged-in user's PC' is added (tickets that no current rule ties to a PC)

| block | extra tickets linked | extra P tickets | extra device tickets | extra 8-issue tickets | 8-issue without a resolved time | extra 8-issue hours | extra hours, all P tickets | extra P as a multiple of the existing (all / device / 8-issue / hours) |
|---|---|---|---|---|---|---|---|---|
| W05-W21 (before the blocks) | 301,940 | 301,484 | 30,040 | 15,797 | 616 | 4,980,386 | 38,670,394 | 5.60 / 2.05 / 2.42 / 5.20 |
| train W22-W31 | 177,836 | 177,693 | 17,103 | 9,258 | 357 | 1,882,342 | 19,974,216 | 4.84 / 1.72 / 1.98 / 5.56 |
| validation W32-W36 | 82,523 | 82,490 | 8,427 | 4,485 | 597 | 359,100 | 7,807,545 | 4.65 / 1.89 / 2.49 / 2.73 |
| all W05-W36 | 562,299 | 561,667 | 55,570 | 29,540 | 1,570 | 7,221,828 | 66,452,155 | 5.19 / 1.91 / 2.27 / 5.06 |

#### Extra tickets if the rule 'primary user's PC' is added (tickets that no current rule ties to a PC)

| block | extra tickets linked | extra P tickets | extra device tickets | extra 8-issue tickets | 8-issue without a resolved time | extra 8-issue hours | extra hours, all P tickets | extra P as a multiple of the existing (all / device / 8-issue / hours) |
|---|---|---|---|---|---|---|---|---|
| W05-W21 (before the blocks) | 148,137 | 148,042 | 19,043 | 10,529 | 319 | 3,882,467 | 20,553,964 | 2.75 / 1.30 / 1.61 / 4.05 |
| train W22-W31 | 91,997 | 91,959 | 11,417 | 6,160 | 241 | 1,691,479 | 13,326,447 | 2.50 / 1.15 / 1.31 / 5.00 |
| validation W32-W36 | 48,659 | 48,642 | 5,874 | 3,093 | 481 | 305,526 | 5,240,440 | 2.74 / 1.32 / 1.72 / 2.33 |
| all W05-W36 | 288,793 | 288,643 | 36,334 | 19,782 | 1,041 | 5,879,472 | 39,120,852 | 2.66 / 1.25 / 1.52 / 4.12 |

#### Extra tickets if the rule 'last user's PC, else the primary user's PC' is added (tickets that no current rule ties to a PC)

| block | extra tickets linked | extra P tickets | extra device tickets | extra 8-issue tickets | 8-issue without a resolved time | extra 8-issue hours | extra hours, all P tickets | extra P as a multiple of the existing (all / device / 8-issue / hours) |
|---|---|---|---|---|---|---|---|---|
| W05-W21 (before the blocks) | 392,542 | 392,026 | 41,473 | 22,052 | 813 | 7,439,803 | 50,938,187 | 7.28 / 2.83 / 3.38 / 7.76 |
| train W22-W31 | 234,140 | 233,983 | 24,026 | 12,938 | 506 | 3,002,766 | 27,942,244 | 6.37 / 2.42 / 2.76 / 8.87 |
| validation W32-W36 | 112,085 | 112,044 | 12,048 | 6,392 | 903 | 552,943 | 10,901,930 | 6.32 / 2.70 / 3.56 / 4.21 |
| all W05-W36 | 738,767 | 738,053 | 77,547 | 41,382 | 2,222 | 10,995,512 | 89,782,360 | 6.81 / 2.67 / 3.18 / 7.70 |

#### 8-issue extra P tickets per issue and block, rule 'last logged-in user's PC' (a ticket counts under each issue it fits; the last row counts each ticket once)

| issue | W05-W21 (before the blocks): existing / extra tickets (no resolved time) / extra hours | train W22-W31: existing / extra tickets (no resolved time) / extra hours | validation W32-W36: existing / extra tickets (no resolved time) / extra hours | all W05-W36: existing / extra tickets (no resolved time) / extra hours |
|---|---|---|---|---|
| Slow | 3,282 / 6,739 (242) / 635,735 | 2,129 / 3,877 (172) / 256,278 | 799 / 1,733 (137) / 105,630 | 6,210 / 12,349 (551) / 997,643 |
| Freezing | 758 / 1,520 (39) / 198,395 | 419 / 924 (19) / 72,861 | 222 / 490 (45) / 58,441 | 1,399 / 2,934 (103) / 329,696 |
| Crash | 750 / 790 (37) / 93,807 | 387 / 426 (18) / 40,649 | 143 / 234 (12) / 17,126 | 1,280 / 1,450 (67) / 151,582 |
| Boot | 562 / 1,791 (76) / 196,153 | 359 / 1,110 (42) / 102,683 | 178 / 606 (32) / 52,259 | 1,099 / 3,507 (150) / 351,095 |
| Disk | 759 / 822 (24) / 63,328 | 540 / 520 (11) / 40,838 | 207 / 278 (14) / 12,212 | 1,506 / 1,620 (49) / 116,378 |
| Driver | 750 / 2,806 (145) / 3,395,311 | 969 / 1,644 (41) / 1,285,586 | 260 / 718 (307) / 74,084 | 1,979 / 5,168 (493) / 4,754,981 |
| Wi-Fi | 391 / 1,714 (56) / 488,563 | 690 / 947 (46) / 102,645 | 112 / 491 (52) / 44,180 | 1,193 / 3,152 (154) / 635,388 |
| Battery | 160 / 394 (31) / 52,135 | 93 / 217 (22) / 31,703 | 39 / 103 (13) / 8,312 | 292 / 714 (66) / 92,150 |
| any of the 8 (each ticket once) | 6,527 / 15,797 (616) / 4,980,386 | 4,686 / 9,258 (357) / 1,882,342 | 1,798 / 4,485 (597) / 359,100 | 13,011 / 29,540 (1,570) / 7,221,828 |

#### 8-issue extra P tickets per issue and block, rule 'primary user's PC' (a ticket counts under each issue it fits; the last row counts each ticket once)

| issue | W05-W21 (before the blocks): existing / extra tickets (no resolved time) / extra hours | train W22-W31: existing / extra tickets (no resolved time) / extra hours | validation W32-W36: existing / extra tickets (no resolved time) / extra hours | all W05-W36: existing / extra tickets (no resolved time) / extra hours |
|---|---|---|---|---|
| Slow | 3,282 / 3,954 (171) / 346,038 | 2,129 / 2,069 (124) / 176,996 | 799 / 858 (97) / 61,786 | 6,210 / 6,881 (392) / 584,820 |
| Freezing | 758 / 1,226 (28) / 164,112 | 419 / 682 (20) / 86,547 | 222 / 399 (39) / 69,620 | 1,399 / 2,307 (87) / 320,279 |
| Crash | 750 / 535 (17) / 33,292 | 387 / 344 (8) / 21,834 | 143 / 169 (13) / 10,582 | 1,280 / 1,048 (38) / 65,708 |
| Boot | 562 / 1,465 (43) / 121,621 | 359 / 966 (22) / 73,727 | 178 / 490 (24) / 34,737 | 1,099 / 2,921 (89) / 230,085 |
| Disk | 759 / 153 (3) / 16,182 | 540 / 150 (2) / 19,635 | 207 / 73 (1) / 10,149 | 1,506 / 376 (6) / 45,966 |
| Driver | 750 / 1,813 (25) / 2,808,142 | 969 / 1,113 (12) / 1,201,195 | 260 / 526 (267) / 57,777 | 1,979 / 3,452 (304) / 4,067,114 |
| Wi-Fi | 391 / 1,644 (39) / 446,373 | 690 / 929 (47) / 118,815 | 112 / 598 (46) / 59,865 | 1,193 / 3,171 (132) / 625,052 |
| Battery | 160 / 361 (19) / 49,861 | 93 / 183 (13) / 26,313 | 39 / 104 (8) / 10,122 | 292 / 648 (40) / 86,296 |
| any of the 8 (each ticket once) | 6,527 / 10,529 (319) / 3,882,467 | 4,686 / 6,160 (241) / 1,691,479 | 1,798 / 3,093 (481) / 305,526 | 13,011 / 19,782 (1,041) / 5,879,472 |

#### 8-issue extra P tickets per issue and block, rule 'last user's PC, else the primary user's PC' (a ticket counts under each issue it fits; the last row counts each ticket once)

| issue | W05-W21 (before the blocks): existing / extra tickets (no resolved time) / extra hours | train W22-W31: existing / extra tickets (no resolved time) / extra hours | validation W32-W36: existing / extra tickets (no resolved time) / extra hours | all W05-W36: existing / extra tickets (no resolved time) / extra hours |
|---|---|---|---|---|
| Slow | 3,282 / 8,925 (352) / 830,665 | 2,129 / 4,980 (239) / 349,921 | 799 / 2,212 (192) / 139,984 | 6,210 / 16,117 (783) / 1,320,570 |
| Freezing | 758 / 2,246 (57) / 291,627 | 419 / 1,309 (34) / 132,696 | 222 / 727 (68) / 106,790 | 1,399 / 4,282 (159) / 531,113 |
| Crash | 750 / 1,126 (45) / 118,859 | 387 / 652 (24) / 49,707 | 143 / 352 (19) / 22,385 | 1,280 / 2,130 (88) / 190,951 |
| Boot | 562 / 2,669 (103) / 265,908 | 359 / 1,678 (55) / 140,713 | 178 / 883 (47) / 67,330 | 1,099 / 5,230 (205) / 473,951 |
| Disk | 759 / 898 (27) / 70,731 | 540 / 600 (11) / 51,317 | 207 / 314 (15) / 19,213 | 1,506 / 1,812 (53) / 141,261 |
| Driver | 750 / 3,938 (155) / 5,208,191 | 969 / 2,410 (48) / 2,120,935 | 260 / 1,081 (486) / 114,699 | 1,979 / 7,429 (689) / 7,443,826 |
| Wi-Fi | 391 / 2,794 (80) / 773,742 | 690 / 1,555 (80) / 179,071 | 112 / 894 (81) / 86,642 | 1,193 / 5,243 (241) / 1,039,455 |
| Battery | 160 / 581 (42) / 77,513 | 93 / 309 (33) / 44,949 | 39 / 170 (18) / 15,127 | 292 / 1,060 (93) / 137,589 |
| any of the 8 (each ticket once) | 6,527 / 22,052 (813) / 7,439,803 | 4,686 / 12,938 (506) / 3,002,766 | 1,798 / 6,392 (903) / 552,943 | 13,011 / 41,382 (2,222) / 10,995,512 |

## Second target: hard failures

#### Weekly rate of the hard-failure label (PC has event 41 or an Orion system-crash event in S .. S+6; frame weights restore the fleet)

| block | week | Saturday | frame rows | rows with a failure | weekly rate (fleet weighted) | event 41 | Orion system crash | rows with a reading in the window |
|---|---|---|---|---|---|---|---|---|
| train | 22 | 2026-05-30 | 5,670 | 1,020 | 17.55% | 17.53% | 1.94% | 94.5% |
| train | 23 | 2026-06-06 | 6,531 | 1,213 | 17.94% | 17.89% | 2.04% | 94.9% |
| train | 24 | 2026-06-13 | 8,526 | 1,646 | 19.29% | 19.22% | 2.37% | 93.8% |
| train | 25 | 2026-06-20 | 10,731 | 1,993 | 18.24% | 18.20% | 1.93% | 94.3% |
| train | 26 | 2026-06-27 | 5,439 | 924 | 16.87% | 16.81% | 2.14% | 92.7% |
| train | 27 | 2026-07-04 | 7,392 | 1,269 | 17.24% | 17.21% | 1.49% | 95.3% |
| train | 28 | 2026-07-11 | 7,371 | 1,363 | 18.13% | 18.09% | 2.49% | 93.4% |
| train | 29 | 2026-07-18 | 6,636 | 1,251 | 18.01% | 17.97% | 2.14% | 94.0% |
| train | 30 | 2026-07-25 | 7,413 | 1,285 | 17.17% | 17.13% | 2.02% | 93.7% |
| train | 31 | 2026-08-01 | 5,922 | 991 | 16.35% | 16.33% | 1.85% | 95.3% |
| validation | 32 | 2026-08-08 | 13,719 | 2,532 | 18.63% | 18.60% | 1.77% | 95.8% |
| validation | 33 | 2026-08-15 | 14,637 | 2,579 | 17.61% | 17.60% | 1.70% | 95.7% |
| validation | 34 | 2026-08-22 | 12,342 | 2,256 | 18.24% | 18.21% | 1.81% | 95.1% |
| validation | 35 | 2026-08-29 | 13,515 | 2,355 | 17.44% | 17.40% | 1.76% | 95.5% |

#### Summary

| block | frame rows | positive rows | rate, fleet weighted | rate, unweighted | event 41 (alone or both) | Orion crash (alone or both) | both |
|---|---|---|---|---|---|---|---|
| train | 71,631 | 12,955 | 17.68% | 18.09% | 17.64% | 2.04% | 2.00% |
| validation | 54,213 | 9,722 | 17.97% | 17.93% | 17.95% | 1.76% | 1.74% |
| all complete weeks | 125,844 | 22,677 | 17.76% | 18.02% | 17.73% | 1.96% | 1.93% |

| rows | saturdays | reason |
|---|---|---|
| 11730 | 2026-09-05 | the label window runs past 6 Sep 2026, the last day that is ever read |

#### How much of it reaches the 8-issue tickets (same PC, same week S .. S+7)

| block | failure PC-weeks | PC-weeks with an 8-issue ticket | failure PC-weeks with a ticket the same week | share of failure PC-weeks with a ticket | share of other PC-weeks with a ticket | share of ticket PC-weeks with a failure | lift |
|---|---|---|---|---|---|---|---|
| train | 493,098 | 3,411 | 1,118 | 0.23% | 0.10% | 32.8% | 2.27 |
| validation | 197,801 | 1,063 | 370 | 0.19% | 0.08% | 34.8% | 2.44 |
| all complete weeks | 690,899 | 4,474 | 1,488 | 0.22% | 0.09% | 33.3% | 2.31 |

#### Direct A4 on the hard-failure label: ROC-AUC and average precision

| validation rows W32-W35 | positive rows | base rate | ROC-AUC (95%) | average precision (95%) | AP over the base rate |
|---|---|---|---|---|---|
| 54,213 | 9,722 | 17.97% | 0.743 (0.737 to 0.749) | 0.465 (0.454 to 0.476) | 2.59 |

#### PCs flagged at 1% and 5% of the eligible PCs each Saturday (W32-W35, fleet-weighted)

| flag | eligible PC-weeks | PCs flagged | failures caught (95%) | all failure PC-weeks | share of failures caught | precision among flagged | base rate | random flags would catch | lift over random (95%) |
|---|---|---|---|---|---|---|---|---|---|
| 1% | 1,155,517 | 11,555 | 10,237 (9,304 to 11,214) | 197,801 | 5.2% | 88.6% | 18.0% | 2,077 | 4.93 (4.75 to 5.09) |
| 5% | 1,155,517 | 57,776 | 39,915 (38,125 to 41,836) | 197,801 | 20.2% | 69.1% | 18.0% | 10,384 | 3.84 (3.74 to 3.95) |

#### 8-issue validation tickets that follow a hard failure on the same PC within the 14 days before the ticket

| issue | validation tickets opened by 6 Sep | after a hard failure within 14 days | share (95%) | event 41 | Orion crash | fleet rate of a 14-day window | lift | hours of the tickets after a failure | hours of all these tickets | tickets with no event reading in the 14 days |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,504 | 446 | 29.7% (27.1 to 32.1) | 445 | 77 | 28.3% | 1.05 | 39,453 | 116,845 | 31 |
| Slow | 642 | 179 | 27.9% (24.2 to 32.0) | 179 | 37 | 28.3% | 0.98 | 12,201 | 38,911 | 6 |
| Freezing | 195 | 47 | 24.1% (18.5 to 30.8) | 47 | 6 | 28.3% | 0.85 | 9,545 | 37,996 | 4 |
| Crash | 117 | 37 | 31.6% (23.4 to 40.3) | 36 | 9 | 28.3% | 1.12 | 6,755 | 18,865 | 2 |
| Boot | 154 | 34 | 22.1% (15.3 to 30.5) | 34 | 5 | 28.3% | 0.78 | 3,866 | 8,535 | 7 |
| Disk | 176 | 91 | 51.7% (43.9 to 59.5) | 91 | 6 | 28.3% | 1.82 | 6,261 | 10,283 | 3 |
| Driver | 221 | 72 | 32.6% (25.6 to 39.5) | 72 | 13 | 28.3% | 1.15 | 1,671 | 5,893 | 3 |
| Wi-Fi | 95 | 19 | 20.0% (12.5 to 28.3) | 19 | 7 | 28.3% | 0.71 | 1,391 | 6,723 | 9 |
| Battery | 35 | 8 | 22.9% (9.7 to 37.5) | 8 | 1 | 28.3% | 0.81 | 209 | 1,565 | 0 |

#### Does the hard-failure score help the 8 issues? Naming, direct A4 against A4 + the score

| method | scorable tickets | scorable hours | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|---|---|
| direct A4 | 1,359 (1,280 to 1,443) | 108,181 (94,785 to 122,859) | 1,158 (1,084 to 1,235) | 88,965 (75,886 to 102,483) | 786 (725 to 850) | 49,653 (39,867 to 60,811) |
| A4 + hard-failure score | 1,359 (1,280 to 1,443) | 108,181 (94,785 to 122,859) | 1,152 (1,077 to 1,232) | 88,406 (75,285 to 101,896) | 786 (726 to 848) | 52,970 (42,962 to 64,118) |

#### Paired differences (A4 + score minus A4; * = interval excludes 0)

| issue | top3 tickets | top3 hours | top1 tickets | top1 hours |
|---|---|---|---|---|
| TOTAL | -6 (-16 to +3) | -559 (-2,844 to +1,341) | +0 (-17 to +17) | +3,317 (-1,267 to +7,874) |
| Slow / unresponsive | +0 (+0 to +0) | +0 (+0 to +0) | +1 (-11 to +13) | +424 (-1,740 to +2,938) |
| Freezing / hanging | -2 (-5 to +0) | -968 (-2,767 to +0) | +3 (-2 to +8) | +1,268 (-2,029 to +4,790) |
| Crash / blue screen / restart | +0 (-7 to +6) | +393 (-409 to +1,583) | +3 (+0 to +7) | +1,409 (+0 to +3,249) |
| Boot / power | +1 (-2 to +5) | -239 (-720 to +1) | +3 (+0 to +7) | +93 (+0 to +278) |
| Disk space / storage | -1 (-3 to +0) | -46 (-139 to +0) | -3 (-7 to +0) | -9 (-27 to +0) |
| Driver reinstall | -4 (-9 to +0) | +310 (-2 to +934) | -7 (-17 to +3) | +132 (-112 to +520) |
| Wi-Fi | +0 (-3 to +3) | -9 (-83 to +49) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery / charger | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) | +0 (+0 to +0) |

#### Early warning: the fleet list at 1% and 5%

| method | flag % | tickets caught (95%) | hours caught (95%) | median days of warning |
|---|---|---|---|---|
| direct A4 | 1 | 240 (203 to 280) | 4,240 (2,707 to 6,128) | 3.80 |
| direct A4 | 5 | 423 (377 to 473) | 13,318 (9,306 to 17,947) | 3.93 |
| A4 + hard-failure score | 1 | 247 (211 to 285) | 4,798 (3,079 to 7,011) | 3.81 |
| A4 + hard-failure score | 5 | 422 (373 to 469) | 13,461 (9,579 to 17,979) | 3.93 |

| flag % | measure | A4 + score minus A4 |
|---|---|---|
| 1 | tickets | +7 (-7 to +22) |
| 1 | hours | +557 (-688 to +2,111) |
| 5 | tickets | -1 (-20 to +17) |
| 5 | hours | +143 (-2,010 to +1,961) |

#### ROC-AUC and average precision per issue, paired

| issue | ROC-AUC, direct A4 | ROC-AUC, with the score | difference (95%) | AP difference (95%) |
|---|---|---|---|---|
| Slow | 0.9002 | 0.8995 | -0.0008 (-0.0016 to -0.0000) * | +0.0001 (-0.0064 to +0.0016) |
| Freezing | 0.7162 | 0.7155 | -0.0007 (-0.0015 to +0.0002) | -0.0000 (-0.0000 to +0.0000) |
| Crash | 0.8334 | 0.8349 | +0.0016 (-0.0008 to +0.0039) | +0.0002 (-0.0000 to +0.0016) |
| Boot | 0.8488 | 0.8504 | +0.0016 (-0.0012 to +0.0045) | +0.0000 (-0.0000 to +0.0001) |
| Disk | 0.9097 | 0.9089 | -0.0007 (-0.0036 to +0.0020) | -0.0042 (-0.0166 to +0.0197) |
| Driver | 0.9359 | 0.9357 | -0.0002 (-0.0009 to +0.0005) | +0.0003 (-0.0004 to +0.0083) |
| Wi-Fi | 0.8682 | 0.8686 | +0.0004 (-0.0024 to +0.0032) | +0.0000 (-0.0001 to +0.0001) |
| Battery | 0.9336 | 0.9336 | -0.0000 (-0.0000 to +0.0000) | +0.0000 (-0.0000 to +0.0000) |
