# DASH_24D: three dashboard figures re-rendered for the thesis (3.13, 3.14, 3.15)

Read-only. Saved results only: the saved calibrated list of validation week 15, the saved learned ranker scores on the history-only graph (no refit, no new training), the saved per-ticket labels, the saved 23-T normal values and the saved 23-R Model A numbers. No git, no tests, no gate, no audit, no pull, off VPN. Validation weeks 11-15 only; no test-week file was opened (the daily readings read for the example PC end the day before the week-15 Saturday). No PC name, serial, user name, ticket number or ticket text is in this file or in the images. New files only; no earlier file or screenshot was edited. Disk stayed above 20 GB (floor 5 GB).

Files: `reports/dash_24d/fig_3_13_alert_list.png`, `fig_3_14_example_alert.png`, `fig_3_15_fleet.png` (1440 px wide, device scale factor 2, so 2880 px; heights 1500 / 1404 / 1100 CSS px, i.e. the old heights except the example-PC page, which is taller because of the new panel). Pages: `Main_24d.html`, `PC_24d.html`, `Fleet_24d.html` (same folder). Facts: `_pick.json`, `_facts.json`. Scripts: `docs/build_log/DASH_24D_scripts/` (d_common, d1_pick, d1b_verify_labels, d2_render, d3_shot). Builders `src/dashboard/build*.py` were imported, not edited.

Image checks: the visible text of each page was scanned for language words, dates or months, run or contest names, file paths and PC keys: clean. All images use relative weeks ("validation week 15") only.

## Fix labels

The 13 labels are the owner's, verbatim. The ranker, the 9 skipped note-only types (FT02, FT33, FT39, FT06, FT38, FT32, FT35, FT12, FT21) and all scores are unchanged. Sixteen more fix types occur as the first real fix of some alert on the week-15 list, so their labels are written here (same style, from the type's top words and its most common resolution class; the words come from `reports/fix_types/fix_types_all.csv`, the class from `reports/kg_v2/fixtypes_labels.csv`). On the figures only FT24 (3.13 rows and 3.14) is one of these written labels; FT10, FT25 and FT09 are the owner's. The others are in the page's row data only.

| type | label written | top words / most common class |
|---|---|---|
| FT03 | Fix the access or licence for the chat app or browser | chat app, browser, licence, search, access / Access or account fix |
| FT05 | Clean up the service and guide the user through the training module | module, training, service, cleanup / Hardware replaced or repaired (41%, known for 41% only) |
| FT11 | Check the mouse and peripheral settings and guide the user | mouse, group, stable / User guidance |
| FT18 | Reset the web setting and reopen the page | double, gone, setting, web, open / Hardware replaced or repaired |
| FT20 | Relaunch or update the client application and guide the user | launch, client, performance, version / User guidance |
| FT22 | Correct the office-app licence or storage account | spreadsheet app, licence, storage, account / Software fix or reinstall |
| FT23 | Check the headset or microphone and update the audio driver | headset, microphone, audio / Driver or patch update |
| FT24 | Unlock the account and reset the password | caller, lock, category, password / Access or account fix |
| FT26 | Reconnect the monitor and cables, then restart | mouse, display, monitor, cable / Restart or power cycle |
| FT27 | Give the recovery key and guide the user through sign-in | recovery, key, booted, login / User guidance |
| FT28 | Add the mail and meeting licence in the office suite | mail app, meeting, licence, office suite / Restart or power cycle |
| FT29 | Reconnect the printer to the network and fix printing | printer, internal tool, print / Network fix |
| FT36 | Run the optimisation checker and clean up the disk | optimisation, checker, cleanup, disk / Disk cleanup |
| FT37 | Sign in again to the internal tool and reinstall it if it still freezes | internal tool, freezing, slow, login / Software fix or reinstall |
| FT40 | Change the configuration setting and restart the PC | configuration, change, restart, memory / Restart or power cycle |
| FT41 | Fix the browser proxy prompt | browser, prompt, proxy / Software fix or reinstall |

FT43, FT45 and FT46 have no alert on the list with them as first real fix and are not shown; they keep the earlier generic names in the builder's table and appear nowhere.

## Item 1: Figure 3.14, the example alert

**Rule outcome: week 15 was enough (no fallback to week 14 or 13).** Rank **249** on the 1% list (of 2,890). Issue: **Disk space / storage**. Reading that changed: **disk capacity events each day** (the main reason's statistic is the daily average, 1.58 events per day; the chart shows 38 of 43 days with a reading, zero on most days, a peak of 16 events on its highest day and a rise at the end). The chart axis starts at 0; the tile reads "highest day on the chart: 16", equal to the chart's marked peak (the tile's saved statistic is the average, 1.58, which is also shown).

How the rule ran (counts on the 2,890 alerts): (a) no ticket of the same issue in the 14 days before the Saturday: 2,720 alerts (2,730 if "opened" only is counted; "opened or resolved" is the primary reading, as in 23-R); (c) a ticket carrying the alert's issue opened on day 1-7 after the Saturday: 48 alerts (55 under the looser page status "Ticket followed", i.e. the ticket's issue is in the alert's top three); 49 alerts pass (a) and (c) under at least one reading. Of the 248 alerts ranked above the pick: 55 fail (a); 191 pass (a) but have no ticket of the alert's issue on day 1-7; 2 pass (a) and (c) and fail (b) (no clear change in a daily reading among their reasons). All four combinations of the two readings of (a) and (c) pick the same alert (rank 249), so the ambiguity does not matter.

The ticket that followed (opened on day 2 after the Saturday) has a recorded fix type and team in the saved per-ticket labels. Labels were checked first: for the 47 week-15 tickets whose PC and first issue are on the 1% list (44 with a known fix type, 47 with a known team), the top-1 and top-3 hits recomputed from the saved ranker scores equal the saved hit flags in 44 of 44 (fix, top 1 and top 3) and 47 of 47 (team, top 1 and top 3) cases (`d1b_verify_labels.py`).

- **Was the fix the ranker showed the ticket's recorded fix type? No, at top 1 and at top 3.** The page shows the first three real fixes in the ranker's order: "Free up disk space or increase storage" (the ranker's 4th place), "Unlock the account and reset the password" (5th) and "Correct the device registry setting and restart" (6th). The ticket's recorded type is **FT02**, one of the 9 note-only types (short notes that describe no fix), which the dashboard skips by design; the ranker's own raw first choice was exactly that type, so before skipping the answer is right at 1 and at 3. This is the result of the fixed rule, not a choice of mine; the figure therefore shows an example where the shown fix does not match a recorded type that names no fix.
- **Team: right.** The first team shown (masked as Team D) is the ticket's team, so it is right at 1 and at 3.

Panels as before: issue chances (labelled "Chance (ranking score), by issue"; the alert's chance is 3.6%), main reasons, the reading chart, "Likely fix from past tickets" with its graph path, and the team. New: "Standard steps" for Disk space / storage above the likely fix (the owner's text; display only). The PC is shown as "Example PC".

## Item 2: Figure 3.13, the alert list

Same week, 1% list, issue filter "All eight issues", sorted by the chance (list order; ties inside a step keep the raw-score order of 23-R). The chance column is headed "Chance (ranking score)", the fix column "Likely fix from past tickets", and the footer line about PCs sharing a chance of 100% is removed. The outcome column is kept and rows were not chosen by outcome.

The top ten rows are all Driver reinstall, so the first page with at least three issues was taken: **rows 1,971-1,980**. The 1% list holds only four issues (Slow 1,748 alerts, Disk space 894, Driver reinstall 238, Freezing 10), which is why no earlier page has three. Issues on the rows: Disk space / storage 6 (rows 1,971-1,973, 1,975-1,977), Driver reinstall 1 (row 1,974), Slow / unresponsive 3 (rows 1,978-1,980). **One row shows "Ticket followed"** (row 1,974); nine show "No ticket"; none shows "Other issue".

## Item 3: Figure 3.15, the fleet page

Removed: the five posture tiles (PCs reporting on a day, under 10% free disk, unexpected restart, application crash, driver error); no fleet-wide health share is left on the page. The 23-T "normal values" panel is kept (median and 25th-75th range, the 95th (5th) percentile, and the median of the week before a related ticket against no ticket; the table's ticket counts n were dropped from that last column, units added). Its subtitle names weeks 8-14, no dates.

Shares shown (each issue's share of the 1,798 eight-issue tickets of validation weeks 11-15, every ticket counted once; no counts, no hours): Slow 44.4%, Driver reinstall 14.0%, Disk space 11.0%, Boot / power 8.8%, Freezing 8.6%, Crash 6.0%, Wi-Fi 5.3%, Battery 1.9% (sum 100.0%). Hardware-model panel (new on this page; it was not on the earlier fleet pages): Model A has 0.27% of PCs and 12.7% of tickets (validation weeks; 802 of 299,172 scored PCs and 171 of 1,346 scorable eight-issue tickets in `modelA_populations.csv`; counts not shown); all other models 99.73% and 87.3%. Model A here is the hardware model with the most Driver reinstall tickets (23-R); on the alert list and example-PC pages "Model A, B, ..." are letters by number of PCs, so the letter A does not mean the same model on all three figures.

## Could not do / to know

- The hardware-model panel did not exist on any earlier fleet page I could find, so it was built from the saved 23-R numbers (only Model A has a validation-only saved share; other models are not shown).
- The share base of the issue panel (all 1,798 tickets) differs from the Model A ticket base (1,346 scorable tickets), because those are the two saved bases.
- The "(rank n)" after a fix on the alert list is the ranker's own place of the shown fix (note-only types are counted in that place); it was on the earlier version and is kept.
- The example PC's recorded fix type is a note-only type, so the figure does not show a fix match (see item 1). A different example would need a different rule.
