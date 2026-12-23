# DASH_24L: four dashboard figures re-rendered for print (3.13, 3.14, 3.15, 4.5)

Saved results only: the saved week-15 calibrated list and ranker scores, the saved per-ticket labels, the saved 23-T normal values, the saved 24-E chain, the saved 21-R direct-against-mixed pairs, the saved 21-Q3 alert scores of the saved ranker. No git, no tests, no gate, no audit, no pull (off VPN), no refit, no training. Validation weeks 11-15 and training weeks only; no test-week file was opened (one note on the weekly ticket file of the week-15 window, see "To know"). No PC name, serial, user name, ticket number or ticket text is in this file or in the images. New files only: this file, `reports/dash_24l/`, `docs/build_log/DASH_24L_scripts/`. Free disk stayed above 23 GB (floor 5 GB).

**24-K.** There is no K_24K.md, but its saved outputs exist (`reports/k_24k/`). They re-count nothing that Figure 4.5 shows: the kept weekly design in `item_variants_validation.csv` ("A4_saved") has right issue in top 3 = 1,143 and tickets predicted 71 / 145 / 341 / 561, the numbers of the 24-F figure. So Figure 4.5 uses the same saved results as 24-F item 5 and no value changed.

## Images (all in `reports/dash_24l/`; pages `*.html` beside them)

| image | file | pixels | viewport / scale |
|---|---|---|---|
| 3.13 (a) tiles and alert table | `fig_3_13a_alert_list.png` | 2880 x 3801 | 960 px, x3 |
| 3.13 (b) What the user receives | `fig_3_13b_what_the_user_receives.png` | 2880 x 1011 | 960 px, x3 |
| 3.14 (a) header, chart, why, chance by issue | `fig_3_14a_example_pc.png` | 2880 x 2613 | 960 px, x3 |
| 3.14 (b) standard steps, likely fix, team, graph | `fig_3_14b_example_pc.png` | 2880 x 2670 | 960 px, x3 |
| 3.15 fleet health | `fig_3_15_fleet.png` | 2925 x 1451 | 1,300 px, x2.25 |
| 4.5 results | `fig_4_5_results.png` | 2925 x 1409 | 1,300 px, x2.25 |

Print checks (`_shots.json`, measured in the browser): smallest rendered text is 15 CSS px on every image (svg text included, scaled by the svg width); no horizontal overflow; height / width is 1.32, 0.35, 0.91, 0.93 (limit 1.35) and 0.50, 0.48 (limit 0.6). The visible text of each page was scanned for dates, months, run or contest names, paths, PC keys, operating-system names and language words: clean. Model labels on the pages: Hardware model X, Model B, C, D, E (B-E by number of week-15 alerts, A and X skipped, same letter on every page; the example PC is Model B, as rows 1,972, 1,973, 1,975-1,977).

## Item 1: display rule for fix suggestions (display only; no score, order, list or count changed)

Training tickets: the 10,780 tickets of the eight issues resolved before the validation-week-11 Saturday; 6,584 have a real fix type (32 types: the 41 of the ranker minus the 9 note-only types). A type is shown for an issue when its share of the issue's real-fix tickets is at least 5% and at least 1.5 times its share among all 6,584. Full table: `item1_fix_rule_per_issue.csv` (every type, every issue).

| issue | training tickets with a real fix | fix types kept (share of the issue's tickets, ratio) |
|---|---|---|
| Slow / unresponsive | 3,697 | FT16 8.4% x1.6 |
| Freezing / hanging | 688 | FT30 10.6% x3.9; FT14 8.3% x1.9; FT34 7.3% x4.4 |
| Crash / unexpected restart | 669 | FT04 12.3% x1.9; FT08 12.1% x2.0; FT22 9.9% x3.5; FT11 8.4% x1.6 |
| Boot / power | 574 | FT13 22.6% x5.1; FT08 17.9% x2.9; FT20 14.8% x3.8; FT05 8.9% x1.8 |
| Disk space / storage | 500 | FT10 62.6% x10.6; FT22 5.6% x2.0; FT28 5.2% x2.3 |
| Driver reinstall | 865 | FT09 12.3% x3.2; FT19 11.3% x2.7; FT15 10.4% x5.0; FT25 9.6% x7.1; FT23 8.2% x2.7; FT29 6.9% x1.6; FT14 6.7% x1.5 |
| Wi-Fi | 598 | FT09 33.8% x8.8; FT14 15.6% x3.6; FT30 8.9% x3.2 |
| Battery / charger | 153 | FT31 68.0% x31.1 |

Types that appeared in the 24-D images and fail the rule where they appeared (share of the issue's tickets, ratio, tickets):

| type | issue | share | ratio | tickets | result |
|---|---|---|---|---|---|
| FT24 "Unlock the account and reset the password" | Slow / unresponsive | 4.6% | 1.61 | 170 | fails (share under 5%) |
| FT24 | Disk space / storage | 0.6% | 0.21 | 3 | fails |
| FT24 | Driver reinstall | 0.3% | 0.12 | 3 | fails |
| FT25 | Slow / unresponsive | 0.4% | 0.26 | 13 | fails |
| FT25 | Driver reinstall | 9.6% | 7.10 | 83 | kept |
| FT09 | Slow / unresponsive | 1.4% | 0.37 | 52 | fails |
| FT09 | Disk space / storage | 0.6% | 0.16 | 3 | fails |
| FT09 | Driver reinstall | 12.3% | 3.20 | 106 | kept |
| FT09 | Wi-Fi | 33.8% | 8.83 | 202 | kept |

(FT24, FT25 and FT09 are 0 or under 1% for the other issues and fail everywhere else.)

Week-15 1% list (2,890 alerts), fix shown by the rule, by the ranker's own place of the shown fix (note-only types counted in the place, as before): **rank 1: 388; rank 2-3: 520; rank 4-10: 1,913; none in the top 10 ("No matching past fix; see the standard steps"): 69** (65 Slow, 4 Freezing). By issue: Slow 1,748 alerts (187 / 259 / 1,237 / 65), Disk space 894 (32 / 207 / 655 / 0), Driver reinstall 238 (168 / 54 / 16 / 0), Freezing 10 (1 / 0 / 5 / 4). Fix shown most often: FT16 on 1,683 alerts, FT10 on 860, FT25 on 162, FT22 29, FT23 27, FT09 19, FT15 15, FT19 12, others 5 or fewer. For 1,681 of the 2,890 alerts the first fix shown differs from the 24-D page (nearly all Slow alerts: FT24 is no longer shown for Slow).

## Item 2: Figure 3.13, alert list

Same week, same 1% list, same rows as 24-D (rows 1,971-1,980; checked: rank, issue and outcome of all ten rows equal the 24-D rows; no difference). Tiles: about 70 tickets predicted a week (341 tickets over 34 days = 70.2 a week); about 1,200 h a week, "upper bound" (6,039 h over 34 days = 1,243 h a week, shown to two figures); median warning 3 days; right issue in top 3: 85% (1,143 of 1,346) against 76% for always naming Slow, Driver reinstall and Disk space (1,021 of 1,346, both computed from the saved 24-E ticket table). The old "Alerts this week" tile is not among the tiles named, so it is not on the image; the count (2,890) is in the table heading.

| row | issue | fix shown (ranker's place) | ticket followed |
|---|---|---|---|
| 1,971 | Disk space | Free up disk space or increase storage (#4) | no |
| 1,972 | Disk space | same (#4) | no |
| 1,973 | Disk space | same (#4) | no |
| 1,974 | Driver reinstall | Reinstall the speech and captions accessibility feature, and show the user how to use it (#1) | **yes** |
| 1,975 | Disk space | Free up disk space or increase storage (#4) | no |
| 1,976 | Disk space | same (#4) | no |
| 1,977 | Disk space | same (#4) | no |
| 1,978 | Slow | Remove unneeded files and programs to speed up the PC (#4) | no |
| 1,979 | Slow | same (#5) | no |
| 1,980 | Slow | same (#5) | no |

One of the ten rows has a ticket that followed (row 1,974). Main reason column: the top reason; a second line "Reading: ..." is added on rows 1,974, 1,976 and 1,979 (their top reason is not a daily reading and a daily reading is in the top three). "What the user receives" is image (b), written for the first row (PC 1,971, Disk space, suggested step "Free up disk space or increase storage"); it did not fit under the table within the height limit.

## Item 3: Figure 3.14, the example PC

Same example PC as 24-D (rank 249, Disk space, chance 3.6%, ticket followed). (a): the chart breaks on the 5 days with no reading (the PC reported on 38 of 43 days; the 5 gaps are marked), axis 0-20 in steps of 5, peak 16 (as before). The 43 daily values were read again from the saved daily tables (validation window, ending the day before the Saturday) and equal the 24-D series; the 5 non-reporting days held a fill value 0, now not drawn. "Fleet reference": "most PCs: no ticket in the last 216 days" (216 = days from the first ticket in the ticket history, 1 Feb, to that Saturday, computed from the data). (b): standard steps, likely fix, team and graph path (hardware-model mask "Model B", text 15 px or more).

Fixes shown (rule of item 1, ranker's top 10, in ranker order, at most 3): **Free up disk space or increase storage (ranker's #4)** and **Correct the office-app licence or storage account (ranker's #9)**; only two pass. The 24-D second and third (FT24 #5, FT09 #6) fail the rule for Disk space. **The first fix shown is not the ticket's recorded fix type**: the recorded type is FT02, one of the 9 note-only types (a short note that describes no fix); the ranker's raw first choice was that same type, which the page skips by design. The first team shown (Team D) is the ticket's team.

## Item 4: Figure 3.15

Normal values to two significant figures (9.7, 4.9, 8.6, 0.29, 0.43, 2.8 as in Table 3.5), panel title as asked. Shares are by first issue of the 1,346 scorable validation tickets: Slow 633 (47%), Driver reinstall 225 (17%), Disk space 163 (12%), Freezing 99 (7.4%), Boot / power 76 (5.6%), Crash 75 (5.6%), Wi-Fi 54 (4.0%), Battery 21 (1.6%). Hardware model X: 802 of 299,172 scored PCs (0.27%); 171 of 1,346 scorable tickets (13%); 80 of the 225 scorable Driver reinstall tickets by first issue (36%). The lower-left empty area is gone (the hardware-model panel runs under the table); the families panel and the page header are not on the image (not among the panels named).

## Item 5: Figure 4.5

Kept: the end-to-end chain (1% and 5% lists, from the saved 24-E table: 1,346 scorable; 341 and 561 predicted; 225 and 303 right fix; 332 and 486 right team; hours upper bound) and the per-year panel, now with the 0.1% list: 6,050 h (565.9 h in 34 days x 52 / (34 / 7) = 6,059, rounded to 50 like the others: 14,650 / 64,650 / 207,750). Direct against mixed, paired differences from `reports/reconcile_v1/direct_vs_mixed.csv` (95% interval, direct minus mixed): right issue in top 3 1,143 / 1,131, not significant; tickets predicted 0.1%: 71 / 65, not significant; 0.25%: 145 / 152, not significant; 1%: 341 / 270, direct larger by 71 (44 to 99); 5%: 561 / 523, direct larger by 38 (7 to 69); hours predicted 0.1%: 566 / 1,102, mixed larger by 536 (145 to 1,005); 0.25%: 1,370 / 2,166, mixed larger by 796 (84 to 1,980); 1%: 6,039 / 7,951, not significant; 5%: 19,404 / 16,298, not significant. Bold only where significant, on the larger value (so the mixed design is bold for hours at 0.1% and 0.25%). The tiles and the list-size panel (the empty left area) are not on the image.

## Item 6: facts for the text (aggregate; saved results; `_facts_l2.json`, `_facts_l3.json`)

**a. Hardware model X.** Its most common chassis value is **Desktop** (all 1,394 registry PCs of the model are Desktop). Of the **81** alerts tied at the top calibrated chance (1.0) on the week-15 1% list, **80** are on hardware model X's PCs. (728 of the 2,890 alerts are on X.)

**b. Driver reinstall tickets on hardware model X (by first issue).**

| set | tickets | recorded fix type | FT25 | FT25 share | weeks with at least 5 such tickets |
|---|---|---|---|---|---|
| validation (scorable, validation weeks) | 80 | 77 | 73 | 91% of the 80 (95% of the 77) | 3 of the 4 weeks with a ticket (weekly counts 1, 28, 23, 25) |
| training (resolved before the first validation Saturday) | 158 | 158 | 73 | 46% of the 158 | 6 of 11 weeks (weekly counts 3, 4, 2, 2, 5, 3, 6, 13, 13, 88, 19) |

Weeks are by the ticket's opening week. 3 of the 80 validation tickets were opened in the last window week and are not in the ticket table, so they have no week count (they cannot make a week reach 5). For training the first issue is the lowest-numbered issue flag.
Ten most frequent words of the short descriptions (each word counted once per ticket; application and driver names and the operating system masked; no single description shown; the descriptions are the same template on almost every ticket, so counts are close to the ticket count): validation (80 tickets): hardware 80, reinstall 80, [name 1] 80, standards 80, [name 2] 80, driver 80, [operating system] 80, live 76, captions 44, working 42. Training (158): hardware 158, [name 1] 158, standards 158, [name 2] 158, driver 158, [operating system] 158, reinstall 156, live 141, caption 126, issue 121.

**c. Constant rule "always name Boot / power, Disk space and Driver reinstall".** Count named right of the 1,346, by definition: tickets carrying any of the three issues **496**; tickets whose first issue is one of the three 464 of 713 (76 + 163 + 225; the 713 are the tickets whose first issue is not Slow). The thesis 463 is the saved 21-Q3 figure `q3_baselines_outside_slow.csv` (463 of 713 outside Slow; 494 of all 1,346), which follows the project's list rule: an issue already open on the PC is skipped and the next issue of the fixed order is offered. The review's 464 is the plain count without that skip. So: 464 of 713 is correct for "first issue in the three", 463 of 713 is correct for the rule as the project applies it (one ticket's PC already had one of the three open); I did not re-run the 21-Q3 script to see that ticket, the explanation follows from its documented rule and the one-ticket difference. On all 1,346 tickets the rule names 496 right (plain) or 494 (with the skip). For the other constant rule of the figure tile (Slow, Driver reinstall, Disk space): 1,021 of 1,346 (76%), computed.

**d. End to end on the validation 1% list (341 predicted tickets).** Real recorded fix type (32 types): **242**. Of those, the right fix is in the ranker's top 3: **153** (the ranker's 41 choices including the 9 note-only types; 155 if the 9 are skipped as on the dashboard); in B3's top 3: **145** (147 skipped). The thesis 242, 153 and 145 are **confirmed**. Check: the same scoring gives 225 right fixes of 341 for all known types, as in the 24-E chain. The fix displayed by the item 1 rule equals the recorded real fix type for **80** of the 341 tickets (80 of the 242 with a real type); 4 of the 341 have no fix shown (none of the ranker's top 10 passes the rule). The displayed fix here is for the alert issue matched to the ticket, as in the chain (the issue of the PC's top three that the ticket carries).

## Where a value differs from the old images

- 3.13: four tiles instead of five (no "Alerts this week"); "caught" words gone; hours tile "about 1,200 h, upper bound" (was "~1,243 h"); right-issue tile adds the 76% constant rule. Hardware masks: old Model M / H / F / A / O are now Model D / B / Hardware model X / C / E (rows 1,974 and 1,979 are Hardware model X; the old row 1,978 "Model A" is now Model C); one chassis per model (row 1,971 "Desktop · Model M" is now "Desktop · Model D", Model B rows read "Mini PC"). Fix: Slow rows 1,978-1,980 were "Unlock the account and reset the password (rank 1)" or the FT25 label (row 1,979), now "Remove unneeded files and programs to speed up the PC (ranker's #4 / #5)"; other rows keep their fix. Reasons: days whole (4.31 -> 4, 16.2 -> 16), 0.0698 -> 0.07, "about a year" -> "no ticket in the last 216 days", software wording ("Installed software: App 55 missing (on 85% of PCs)"), "Reading:" lines on three rows. Navigation, "How this list is made", "Issues the alerts cover" and the paging links are not on the image. The "What the user receives" example is now for PC 1,971 (Disk space wording), not the Driver reinstall wording for "PC 1".
- 3.14: mask Model H -> Model B; chart line broken on 5 days, axis 0-20 in steps of 5 (was 0, 4.4, 8.8, 13.2, 17.6); "21.4 days ago, most PCs: about a year" -> "21 days ago, most PCs: no ticket in the last 216 days"; 1.58 -> 1.6; chance by issue "0.00%" -> "<0.01%" (Slow 0.01% unchanged); likely fixes: was three (FT10 #4, FT24 #5, FT09 #6), now two (FT10 #4, FT22 #9), each with "ranker's #N"; the "highest day on the chart: 16" note after the third reason is not repeated (the chart marks the peak, 16); graph path text enlarged, "Model H" -> "Model B"; the page is split in (a) and (b).
- 3.15: normal values to two figures (9.71% -> 9.7%, 61.0% -> 61%, 0.286 -> 0.29, 4.86 d -> 4.9 days ...); issue shares are now by first issue of the 1,346 scorable tickets (old base 1,798 tickets: Slow 44.4% -> 47%, Driver 14.0% -> 17%, Disk 11.0% -> 12%, Boot 8.8% -> 5.6%, Freezing 8.6% -> 7.4%, Crash 6.0% -> 5.6%, Wi-Fi 5.3% -> 4.0%, Battery 1.9% -> 1.6%); the hardware-model share of tickets 12.7% -> 13% (same 171 of 1,346), new share of Driver reinstall tickets 36% (80 of 225); "all other models" bars and the families panel removed.
- 4.5: tiles and list-size panel removed (not named); per-year panel has the new 0.1% row; direct-against-mixed has the 0.1% and 0.25% tickets and the four hours rows and now bolds only significant differences (before, the direct value was bold on every row, including 1% hours where the difference is not significant); all chain and direct values are unchanged.

## To know / could not do

- Item 1 uses the training ticket table of the knowledge-graph world (tickets resolved before the first validation Saturday with a fix type assigned from the close notes); a ticket carrying two issues counts in both issues, and once in the all-issue total.
- Page 2's "up to three fixes" uses the same top-10 window as page 1 (my reading; the text does not say). For the example PC the rule passes only types that sit inside the top 10 (FT10 at #4, FT22 at #9); I did not compute a variant without the window.
- Row-level "main reason" and the "Reading:" prefix are produced by the page code (`l2_data.py`, `l4_render.py`), not stored in the saved list.
- For the words in item 6b I read the weekly ticket files of the training weeks and of the validation weeks, including the weekly file that holds the last days of validation week 15's window (it also holds days after that window; I kept only the 80 validation ticket keys in memory and nothing else from it). No other week file was read.
- The fix displayed for item 6d uses the saved alert scores of 21-Q3 (the saved ranker, validation weeks); the scores reproduce the 24-E count of 225.

Scripts: `docs/build_log/DASH_24L_scripts/` (l1_rule, l2_data, l3_facts, l4_render, l5_shot; l_common loads the 24-D loader).
