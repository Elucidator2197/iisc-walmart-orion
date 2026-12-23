# Issue B gate: positives per issue and block (before training)

Positive rows = PC-Saturday rows with label_i = 1 (one ticket sits in the label window of two Saturdays, so a ticket gives up to two positive rows). Compared with docs/eda/issues/T3a_weekly_counts.csv summed over the block's weeks (tickets, by the week they opened), then with the same tickets turned into PC-Saturdays in population P without any eligibility rule ('unique_pc_saturdays_in_P'); `lost_to_eligibility` = those minus the frame rows (PCs outside the registry population or with fewer than 7 days with readings in the window).

| issue | block | tickets_opened_in_block_weeks_T3a | ticket_saturday_pairs_in_P | unique_pc_saturdays_in_P | positive_rows | positive_rows_after_purge | distinct_pcs | distinct_pcs_after_purge | lost_to_eligibility | lost_pc_not_in_registry_population | lost_fewer_than_7_days_with_readings | flag_under_30_positives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | train | 2096 | 4260 | 4074 | 3067.0 | 2510.0 | 1550.0 | 1309.0 | 1007.0 | 839.0 | 168.0 | False |
| Slow / unresponsive | validation | 836 | 1588 | 1510 | 1192.0 | 1192.0 | 712.0 | 712.0 | 318.0 | 264.0 | 54.0 | False |
| Slow / unresponsive | test | 918 | 1804 | 1753 | 1335.0 | 1335.0 | 764.0 | 764.0 | 418.0 | 344.0 | 74.0 | False |
| Freezing / hanging | train | 417 | 856 | 838 | 533.0 | 417.0 | 288.0 | 227.0 | 305.0 | 290.0 | 15.0 | False |
| Freezing / hanging | validation | 247 | 445 | 426 | 302.0 | 302.0 | 179.0 | 179.0 | 124.0 | 117.0 | 7.0 | False |
| Freezing / hanging | test | 221 | 488 | 469 | 364.0 | 364.0 | 208.0 | 208.0 | 105.0 | 88.0 | 17.0 | False |
| Crash / blue screen / restart | train | 385 | 782 | 765 | 549.0 | 445.0 | 289.0 | 238.0 | 216.0 | 164.0 | 52.0 | False |
| Crash / blue screen / restart | validation | 150 | 275 | 274 | 199.0 | 199.0 | 119.0 | 119.0 | 75.0 | 60.0 | 15.0 | False |
| Crash / blue screen / restart | test | 132 | 243 | 243 | 180.0 | 180.0 | 103.0 | 103.0 | 63.0 | 57.0 | 6.0 | False |
| Boot / power | train | 348 | 704 | 677 | 427.0 | 355.0 | 232.0 | 197.0 | 250.0 | 221.0 | 29.0 | False |
| Boot / power | validation | 187 | 360 | 324 | 188.0 | 188.0 | 111.0 | 111.0 | 136.0 | 124.0 | 12.0 | False |
| Boot / power | test | 146 | 298 | 253 | 162.0 | 162.0 | 96.0 | 96.0 | 91.0 | 80.0 | 11.0 | False |
| Disk space / storage | train | 540 | 1043 | 1014 | 737.0 | 594.0 | 366.0 | 317.0 | 277.0 | 260.0 | 17.0 | False |
| Disk space / storage | validation | 216 | 394 | 380 | 314.0 | 314.0 | 181.0 | 181.0 | 66.0 | 59.0 | 7.0 | False |
| Disk space / storage | test | 193 | 425 | 409 | 353.0 | 353.0 | 191.0 | 191.0 | 56.0 | 43.0 | 13.0 | False |
| Driver reinstall | train | 946 | 1943 | 1816 | 1605.0 | 1372.0 | 811.0 | 740.0 | 211.0 | 24.0 | 187.0 | False |
| Driver reinstall | validation | 268 | 513 | 470 | 422.0 | 422.0 | 235.0 | 235.0 | 48.0 | 11.0 | 37.0 | False |
| Driver reinstall | test | 150 | 298 | 290 | 272.0 | 272.0 | 160.0 | 160.0 | 18.0 | 4.0 | 14.0 | False |
| Wi-Fi | train | 700 | 1381 | 1295 | 1091.0 | 1033.0 | 542.0 | 520.0 | 204.0 | 144.0 | 60.0 | False |
| Wi-Fi | validation | 111 | 224 | 215 | 135.0 | 135.0 | 82.0 | 82.0 | 80.0 | 66.0 | 14.0 | False |
| Wi-Fi | test | 92 | 165 | 163 | 83.0 | 83.0 | 51.0 | 51.0 | 80.0 | 71.0 | 9.0 | False |
| Battery / charger | train | 97 | 191 | 182 | 107.0 | 91.0 | 59.0 | 50.0 | 75.0 | 73.0 | 2.0 | False |
| Battery / charger | validation | 43 | 74 | 74 | 43.0 | 43.0 | 26.0 | 26.0 | 31.0 | 26.0 | 5.0 | False |
| Battery / charger | test | 29 | 65 | 60 | 39.0 | 39.0 | 23.0 | 23.0 | 21.0 | 19.0 | 2.0 | False |

Live check W42-W43 (tickets only; the frame is not built for these weeks):

| issue | tickets_opened_in_block_weeks_T3a | ticket_saturday_pairs_in_P | unique_pc_saturdays_in_P |
|---|---|---|---|
| Slow / unresponsive | 300 | 147 | 142 |
| Freezing / hanging | 92 | 39 | 38 |
| Crash / blue screen / restart | 41 | 21 | 21 |
| Boot / power | 57 | 30 | 28 |
| Disk space / storage | 85 | 40 | 39 |
| Driver reinstall | 68 | 30 | 29 |
| Wi-Fi | 25 | 12 | 12 |
| Battery / charger | 16 | 10 | 10 |

## Differences over 5% and why

Frame positive rows are not tickets: every ticket is counted in two Saturdays' label windows, so the expected ratio of positive rows to T3a tickets is about 2 before any loss. The table above reproduces the three steps: tickets (T3a) -> ticket-Saturday pairs in P (a ticket opened on day d is in the window of the Saturdays on d-13..d: two of them, except at the block edges where a Saturday outside the block's weeks is not counted) -> unique PC-Saturdays (a PC with two tickets of the issue in one window counts once) -> frame rows (eligibility). Per issue and block:

| issue | block | pairs_over_tickets | unique_over_pairs_pct | frame_over_unique_pct |
|---|---|---|---|---|
| Slow / unresponsive | train | 2.03 | 95.6 | 75.3 |
| Slow / unresponsive | validation | 1.9 | 95.1 | 78.9 |
| Slow / unresponsive | test | 1.97 | 97.2 | 76.2 |
| Freezing / hanging | train | 2.05 | 97.9 | 63.6 |
| Freezing / hanging | validation | 1.8 | 95.7 | 70.9 |
| Freezing / hanging | test | 2.21 | 96.1 | 77.6 |
| Crash / blue screen / restart | train | 2.03 | 97.8 | 71.8 |
| Crash / blue screen / restart | validation | 1.83 | 99.6 | 72.6 |
| Crash / blue screen / restart | test | 1.84 | 100.0 | 74.1 |
| Boot / power | train | 2.02 | 96.2 | 63.1 |
| Boot / power | validation | 1.93 | 90.0 | 58.0 |
| Boot / power | test | 2.04 | 84.9 | 64.0 |
| Disk space / storage | train | 1.93 | 97.2 | 72.7 |
| Disk space / storage | validation | 1.82 | 96.4 | 82.6 |
| Disk space / storage | test | 2.2 | 96.2 | 86.3 |
| Driver reinstall | train | 2.05 | 93.5 | 88.4 |
| Driver reinstall | validation | 1.91 | 91.6 | 89.8 |
| Driver reinstall | test | 1.99 | 97.3 | 93.8 |
| Wi-Fi | train | 1.97 | 93.8 | 84.2 |
| Wi-Fi | validation | 2.02 | 96.0 | 62.8 |
| Wi-Fi | test | 1.79 | 98.8 | 50.9 |
| Battery / charger | train | 1.97 | 95.3 | 58.8 |
| Battery / charger | validation | 1.72 | 100.0 | 58.1 |
| Battery / charger | test | 2.24 | 92.3 | 65.0 |

- `pairs_over_tickets` near 2 (1.7 to 2.1): the two-Saturday window; below 2 at block edges (the first Saturday's earlier partner is in the previous block) and where tickets cluster on Saturdays.
- `unique_over_pairs_pct` below 100: PCs with several tickets of one issue in one window (repeat tickets on the same PC) count once.
- `frame_over_unique_pct` below 100: eligibility. `lost_pc_not_in_registry_population` = PCs that carry tickets but are not in the registry population (Macs, virtual machines, retired PCs); `lost_fewer_than_7_days_with_readings` = in the population but fewer than 7 days with readings in the 43-day window. Every difference of more than 5% between the frame and the EDA is one of these three effects; the three columns multiply to frame / T3a.

## Events and system-events tables: coverage and ticket status (rows of the frame)

Share of frame rows (PC-Saturdays, W22-W41) with at least one row of the table in the 43-day window; cases against matched healthy rows (weighted). The Orion EDA found d3_events not neutral before 5 Feb; here the windows start in mid April.

| block | table | share_rows_with_table_data | share_cases_with_data | share_matched_healthy_with_data | case_minus_healthy_pp |
|---|---|---|---|---|---|
| test | events | 1.0 | 1.0 | 1.0 | 0.0 |
| test | system_events | 1.0 | 1.0 | 1.0 | 0.0 |
| train | events | 1.0 | 1.0 | 1.0 | 0.0 |
| train | system_events | 1.0 | 1.0 | 1.0 | 0.0 |
| validation | events | 1.0 | 1.0 | 1.0 | 0.0 |
| validation | system_events | 1.0 | 1.0 | 1.0 | 0.0 |

Share of rows with table data per Saturday, lowest and highest over W22-W41:

| table | min_share | max_share |
|---|---|---|
| events | 1.0 | 1.0 |
| system_events | 1.0 | 1.0 |

## Issues with fewer than 30 positives in a block

None.

