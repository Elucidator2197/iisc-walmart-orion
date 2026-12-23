# Issue B, measure v3: the technician-review use case (validation W32-W36)

Written for the project team. Computed by `src/ew/issue_b/measure_v3.py` (tables: reports/issue_b_measure_v3/, long table of every rule x ticket subset x flag share: docs/build_log/ISSUE_B_MEASURE_V3.csv, this text: `docs/eda/issues/scripts/measure_v3_doc.py`) from the same saved round 1 validation predictions as measure v2 (best random forest and XGBoost settings: random_forest: max_depth=8, min_samples_leaf=5, n_estimators=500 | core_events | week; xgboost: learning_rate=0.03, max_depth=3, n_estimators=500 | core_events | week). Nothing was retrained; no code, config or stored result was changed. Only W32-W36 rows and tickets are used (the W37 ticket file is read only for the validation tickets opened on 7-11 Sep, which belong to the W36 window; no W37 prediction, row or reading is touched).

## 0. How the numbers are made

- **Tickets, window, hours:** as in measure v2. Tickets of the 8 issues in the windows of the five Saturdays (tickets opened from S 00:00 up to but not including S+7 days, each ticket once): **1,787**, of which **1,345** are on a PC that has a row. Hours = resolved minus opened, capped at 7 days, no resolved time = 0 h: **57,784.1 h** for all tickets, 44,969.1 h for those with a row.
- **Flag budget = a share of the fleet.** Each Saturday every PC with a row is ranked; the PCs with the highest score are flagged until the cumulative weight reaches the share (0.1%, 0.25%, 0.5%, 1%, 2%, 5%, 10%) of that Saturday's fleet. The fleet is the weight total of the saved rows (280,278-281,041 PCs a Saturday, about 3% fewer than the eligible fleet: healthy PCs of strata without a case have no row). 1% of the fleet is about 2,800 alerts a Saturday, 14,040 over the five weeks; **all alert counts, tickets and hours below are for the 5 weeks together.** Healthy rows carry a weight (4-25); the last row taken is taken in part, so counts of alerts and RIGHT alerts are weighted estimates; caught tickets and hours of tickets are exact for a given alert set.
- **One alert per flagged PC, naming one issue; CAUGHT = right PC and right issue named** (a ticket that fits two issues is caught if either is named). Rankings of the best random forest (RF) and XGBoost (XGB): **raw** = the PC's highest raw issue score, naming that issue; **value** = the highest of score x the issue's mean capped hours in the training block (Saturdays W22-W29, after the purge; Slow / unresponsive 36.2 h, Freezing / hanging 45.5 h, Crash / blue screen / restart 60.3 h, Boot / power 32.0 h, Disk space / storage 34.7 h, Driver reinstall 28.4 h, Wi-Fi 39.6 h, Battery / charger 12.8 h), naming that issue.
- **Reference rules** (information before S only). **r1**: eligible PCs (registry population, 7 days with readings in the window) with a ticket of the 8 issues in the 28 days before S, most recent first, naming the issue of that ticket; it only has 5,842 candidates in the five weeks, so from about 0.5% of the fleet on it flags all of them and its numbers stop changing. **r1-new**: r1 skipping PCs that have an open ticket of the named issue at S (678 candidates skipped). **r2**: random PCs naming the most common training issue (Slow / unresponsive). **r3**: random PCs naming a random issue. r2 and r3 are expected values over all random draws (each PC flagged with probability = flag share), which is what a draw with seed 7 averages to; seed 7 governs the resampling.
- **FOLLOW-UP / NEW.** A ticket is a FOLLOW-UP if the same PC had an earlier ticket of an issue the ticket shares that was still open when it opened, or was opened in the previous 14 days; otherwise NEW. Open = opened earlier and resolved after, or never resolved and its state is still Assigned / Pending / Work in Progress (Canceled tickets count as closed). 'NEW only' tables keep the same alerts and count only NEW tickets as targets (precision, recall and hours are against NEW tickets).
- **Lift over random** = tickets (or hours) caught by the rule / tickets (hours) caught by r3 (random PCs, random issue) at the same flag share. **Break-even** (section D): net hours = hours caught - alerts x minutes / 60 is positive exactly when tickets caught per alert exceeds break-even precision = (minutes / 60) / mean capped hours per caught ticket; the table gives both that rate and the alert precision (RIGHT alerts / alerts; a PC with two tickets makes caught tickets exceed RIGHT alerts a little).
- **Intervals** (section H): PCs resampled 1,000 times (Poisson(1) multiplicity per PC, seed 7); the whole selection (fleet total, ranking cut-off, weights) is repeated in every resample. Hours of W36 tickets are lower bounds (stale pull).

## A. Is there a technician work-time field?

**No.** The tickets table has 117 columns. None is named duration, time worked, business duration, calendar duration or effort. The 20 columns whose names mention time, business or work are listed below (share non-empty over the 1,787 validation tickets; median and mean in hours where the column is a number or a time; correlation with opened-to-resolved hours over the tickets where both exist; the columns that are 100% empty or labels have no median):

| column | kind | non-empty | tickets | unit | median | mean | pairs | Pearson | Spearman |
|---|---|---|---|---|---|---|---|---|---|
| work_notes: number of time-stamped entries | derived from text (counts only, no text kept) | 88.0% | 1,573 | entries | 1.000 | 1.004 | 1,492 | 0.150 | 0.094 |
| work_notes: hours from first to last entry | derived from text | 88.0% | 1,573 | hours | 0.000 | 0.010 | 1,492 | 0.112 | 0.094 |
| work_notes: hours from opening to last entry | derived from text | 88.0% | 1,573 | hours | 0.738 | 52.12 | 1,492 | 0.900 | 0.880 |
| u_mitigation_time | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| business_impact | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| business_service | text / label | 0.8% | 14 | not numeric |  |  | 0 |  |  |
| cmdb_ci_business_app | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| reopened_time | date-time | 1.9% | 34 | hours after opening | 26.36 | 81.30 | 29 | 0.366 | 0.519 |
| u_business_impact_statement | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_function_last_worked | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_service_restored_time | number with unit | 0.6% | 11 | hours (converted) | 14.63 | 26.37 | 11 | 0.979 | 0.345 |
| u_time_to_engage | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_time_to_alert | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_time_to_confirm | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_time_to_mitigate | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_business_sign_off_poc | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_major_incident_completion_time | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_time_to_escalate | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_time_resolution_team_assembled | text / label | 0.0% | 0 | not numeric |  |  | 0 |  |  |
| u_workaround_provided_ind | text / label | 100.0% | 1,787 | not numeric |  |  | 0 |  |  |
| u_workaround_provided_dtm | date-time | 0.3% | 6 | hours after opening | 46.83 | 62.78 | 6 | 1.000 | 1.000 |
| u_workaround | text / label | 0.3% | 6 | not numeric |  |  | 0 |  |  |
| closed_at minus opened_at | alternative: elapsed time between two stamps | 79.7% | 1,425 | hours | 169.5 | 211.0 | 1,401 | 0.948 | 0.747 |
| sys_updated_on minus opened_at (last update) | alternative: elapsed time between two stamps | 100.0% | 1,787 | hours | 169.1 | 181.0 | 1,668 | 0.909 | 0.643 |
| resolved_at minus opened_at (the hours definition used everywhere) | reference | 93.3% | 1,668 | hours (uncapped) | 1.101 | 62.95 | 1,668 | 1.000 | 1.000 |

Reading it: 16 of the 20 columns are empty (13) or hold labels (3: business_service, u_workaround and the yes/no flag u_workaround_provided_ind); the major-incident time metrics u_time_to_* and u_mitigation_time are empty for these tickets, and u_service_restored_time exists for 11 tickets (0.6%) only. work_notes (88% filled) is a free text trail: the median ticket has **one** time-stamped entry and the span from the first to the last entry is 0 h for the typical ticket, so it does not record work; the time from opening to the last entry (correlation 0.90 with opened-to-resolved) is the resolution note, i.e. the same clock as the hours used everywhere. The alternatives beside the hours definition are `closed_at - opened_at` (median 169 h, about 7 days after opening) and the last update; both are calendar time, not work. **So opened-to-resolved (capped at 7 days) stays the hours definition, and it is elapsed time, not technician work time**; time saved in the net-hours tables is therefore an upper-bound reading of what a technician could save, and the minutes per alert are an assumption, not a measurement.

## B. Follow-up tickets

| issue (all 1,787 tickets) | tickets | follow-ups | share of tickets | hours | follow-up hours | share of hours |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 53 | 6.7% | 21,748 | 764.5 | 3.5% |
| Freezing / hanging | 227 | 11 | 4.8% | 11,437 | 179.6 | 1.6% |
| Crash / blue screen / restart | 143 | 2 | 1.4% | 8,930 | 169.8 | 1.9% |
| Boot / power | 180 | 24 | 13.3% | 5,715 | 741.2 | 13.0% |
| Disk space / storage | 204 | 14 | 6.9% | 8,544 | 579.6 | 6.8% |
| Driver reinstall | 261 | 28 | 10.7% | 2,503 | 37.36 | 1.5% |
| Wi-Fi | 112 | 6 | 5.4% | 4,419 | 177.5 | 4.0% |
| Battery / charger | 39 | 0 | 0.0% | 890.2 | 0.000 | 0.0% |
| any of the 8 (ticket level) | 1,787 | 134 | 7.5% | 57,784 | 2,618 | 4.5% |

Of 1,787 tickets, 134 are follow-ups (7.5%). Almost all follow-ups come from a same-issue ticket of the previous 14 days: only 3 are follow-ups through a ticket opened earlier that was still open (of these, 1 through one never resolved); 173 never-resolved tickets of the population count as open. For the 1,345 tickets with a row the shares are in b_follow_up_share_by_issue.csv (7.3% of tickets, 3.7% of hours).

Follow-up share of the tickets each rule catches (caught tickets with a follow-up flag / caught tickets):

| rule | flag share | alerts | caught | caught, NEW only | follow-up share of caught | hours caught | follow-up share of caught hours |
|---|---|---|---|---|---|---|---|
| RF raw | 0.1% | 1,404 | 19.00 | 18.00 | 5.3% | 540.8 | 0.0% |
| RF raw | 0.25% | 3,509 | 46.00 | 40.00 | 13.0% | 1,146 | 27.0% |
| RF raw | 0.5% | 7,019 | 96.00 | 82.00 | 14.6% | 1,702 | 19.5% |
| RF raw | 1% | 14,038 | 152.0 | 129.0 | 15.1% | 2,707 | 16.8% |
| RF raw | 5% | 70,189 | 263.0 | 236.0 | 10.3% | 4,970 | 9.9% |
| RF raw | 10% | 140,378 | 353.0 | 320.0 | 9.3% | 7,489 | 8.9% |
| XGB raw | 0.1% | 1,404 | 43.00 | 36.00 | 16.3% | 583.4 | 0.9% |
| XGB raw | 0.25% | 3,509 | 72.82 | 60.00 | 17.6% | 934.6 | 11.8% |
| XGB raw | 0.5% | 7,019 | 112.0 | 93.00 | 17.0% | 1,632 | 11.9% |
| XGB raw | 1% | 14,038 | 189.0 | 161.0 | 14.8% | 3,209 | 15.2% |
| XGB raw | 5% | 70,189 | 296.0 | 257.0 | 13.2% | 5,746 | 12.5% |
| XGB raw | 10% | 140,378 | 384.0 | 341.0 | 11.2% | 8,617 | 10.3% |
| XGB value | 0.1% | 1,404 | 0.000 | 0.000 |  | 0.000 |  |
| XGB value | 0.25% | 3,509 | 1.000 | 1.000 | 0.0% | 124.5 | 0.0% |
| XGB value | 0.5% | 7,019 | 4.000 | 4.000 | 0.0% | 128.3 | 0.0% |
| XGB value | 1% | 14,038 | 48.00 | 42.00 | 12.5% | 199.4 | 1.6% |
| XGB value | 5% | 70,189 | 209.0 | 179.0 | 14.4% | 3,321 | 12.0% |
| XGB value | 10% | 140,378 | 324.0 | 286.0 | 11.7% | 6,912 | 10.4% |
| r1 | 0.1% | 1,404 | 38.00 | 0.000 | 100.0% | 716.0 | 100.0% |
| r1 | 0.25% | 3,509 | 60.00 | 12.00 | 80.0% | 1,430 | 73.1% |
| r1 | 0.5% | 5,842 | 96.00 | 46.00 | 52.1% | 1,834 | 57.0% |
| r1 | 1% | 5,842 | 96.00 | 46.00 | 52.1% | 1,834 | 57.0% |
| r1 | 5% | 5,842 | 96.00 | 46.00 | 52.1% | 1,834 | 57.0% |
| r1 | 10% | 5,842 | 96.00 | 46.00 | 52.1% | 1,834 | 57.0% |
| r1-new | 0.1% | 1,404 | 40.00 | 1.000 | 97.5% | 635.4 | 100.0% |
| r1-new | 0.25% | 3,509 | 66.00 | 21.00 | 68.2% | 1,322 | 66.0% |
| r1-new | 0.5% | 5,164 | 92.00 | 46.00 | 50.0% | 1,661 | 52.5% |
| r1-new | 1% | 5,164 | 92.00 | 46.00 | 50.0% | 1,661 | 52.5% |
| r1-new | 5% | 5,164 | 92.00 | 46.00 | 50.0% | 1,661 | 52.5% |
| r1-new | 10% | 5,164 | 92.00 | 46.00 | 50.0% | 1,661 | 52.5% |
| r3 | 0.1% | 1,404 | 0.185 | 0.171 | 7.5% | 6.249 | 3.4% |
| r3 | 0.25% | 3,509 | 0.463 | 0.428 | 7.5% | 15.62 | 3.4% |
| r3 | 0.5% | 7,019 | 0.926 | 0.857 | 7.5% | 31.25 | 3.4% |
| r3 | 1% | 14,038 | 1.853 | 1.714 | 7.5% | 62.49 | 3.4% |
| r3 | 5% | 70,189 | 9.262 | 8.569 | 7.5% | 312.5 | 3.4% |
| r3 | 10% | 140,378 | 18.52 | 17.14 | 7.5% | 624.9 | 3.4% |

r1 catches 52% follow-ups when it flags every candidate (95% interval 42.6% to 61.6%), against a follow-up share of 7.5% of all tickets and 10-18% of what the models catch: half of what r1 'predicts' is a PC that is still being worked on. r1-new, which skips PCs with an open ticket of the issue, removes only a few candidates (the follow-ups are mostly tickets of the last 14 days that were already resolved), so it is still about 50% follow-ups; its NEW-only catch (46 tickets) equals r1's. The models' catch is less follow-up-heavy (10-18%), yet their recall of NEW tickets is only slightly lower than for all tickets (section C).

## C. Measure 1: hours captured in the top k% of PCs

All tickets (1,787 in the windows, 1,345 with a row; hours total 57,784.1 h). 'recall of all' divides by 1,787, 'recall of with-row' by 1,345. Lift is over r3.

| rule | flag share | alerts (5 weeks) | RIGHT alerts | tickets caught | recall of all | recall of with-row | hours caught | hours share | lift tickets | lift hours |
|---|---|---|---|---|---|---|---|---|---|---|
| RF raw | 0.1% | 1,404 | 18.00 | 19.00 | 1.1% | 1.4% | 540.8 | 0.9% | 102.6 | 86.53 |
| RF raw | 0.25% | 3,509 | 44.00 | 46.00 | 2.6% | 3.4% | 1,146 | 2.0% | 99.33 | 73.35 |
| RF raw | 0.5% | 7,019 | 90.00 | 96.00 | 5.4% | 7.1% | 1,702 | 2.9% | 103.6 | 54.48 |
| RF raw | 1% | 14,038 | 140.0 | 152.0 | 8.5% | 11.3% | 2,707 | 4.7% | 82.05 | 43.31 |
| RF raw | 2% | 28,076 | 175.6 | 187.6 | 10.5% | 13.9% | 3,650 | 6.3% | 50.63 | 29.21 |
| RF raw | 5% | 70,189 | 251.0 | 263.0 | 14.7% | 19.6% | 4,970 | 8.6% | 28.39 | 15.91 |
| RF raw | 10% | 140,378 | 337.0 | 353.0 | 19.8% | 26.2% | 7,489 | 13.0% | 19.06 | 11.98 |
| RF value | 0.1% | 1,404 | 2.000 | 2.000 | 0.1% | 0.1% | 0.019 | 0.0% | 10.80 | 0.003 |
| RF value | 0.25% | 3,509 | 2.000 | 2.000 | 0.1% | 0.1% | 0.019 | 0.0% | 4.318 | 0.001 |
| RF value | 0.5% | 7,019 | 4.000 | 4.000 | 0.2% | 0.3% | 25.13 | 0.0% | 4.318 | 0.804 |
| RF value | 1% | 14,038 | 5.000 | 5.000 | 0.3% | 0.4% | 25.13 | 0.0% | 2.699 | 0.402 |
| RF value | 2% | 28,076 | 11.00 | 11.00 | 0.6% | 0.8% | 319.5 | 0.6% | 2.969 | 2.556 |
| RF value | 5% | 70,189 | 17.00 | 17.00 | 1.0% | 1.3% | 434.0 | 0.8% | 1.835 | 1.389 |
| RF value | 10% | 140,378 | 122.0 | 129.0 | 7.2% | 9.6% | 2,681 | 4.6% | 6.964 | 4.289 |
| XGB raw | 0.1% | 1,404 | 37.00 | 43.00 | 2.4% | 3.2% | 583.4 | 1.0% | 232.1 | 93.35 |
| XGB raw | 0.25% | 3,509 | 66.82 | 72.82 | 4.1% | 5.4% | 934.6 | 1.6% | 157.2 | 59.83 |
| XGB raw | 0.5% | 7,019 | 104.0 | 112.0 | 6.3% | 8.3% | 1,632 | 2.8% | 120.9 | 52.22 |
| XGB raw | 1% | 14,038 | 175.0 | 189.0 | 10.6% | 14.1% | 3,209 | 5.6% | 102.0 | 51.35 |
| XGB raw | 2% | 28,076 | 206.0 | 221.0 | 12.4% | 16.4% | 3,981 | 6.9% | 59.65 | 31.85 |
| XGB raw | 5% | 70,189 | 278.0 | 296.0 | 16.6% | 22.0% | 5,746 | 9.9% | 31.96 | 18.39 |
| XGB raw | 10% | 140,378 | 364.0 | 384.0 | 21.5% | 28.6% | 8,617 | 14.9% | 20.73 | 13.79 |
| XGB value | 0.1% | 1,404 | 0.000 | 0.000 | 0.0% | 0.0% | 0.000 | 0.0% | 0.000 | 0.000 |
| XGB value | 0.25% | 3,509 | 1.000 | 1.000 | 0.1% | 0.1% | 124.5 | 0.2% | 2.159 | 7.972 |
| XGB value | 0.5% | 7,019 | 4.000 | 4.000 | 0.2% | 0.3% | 128.3 | 0.2% | 4.318 | 4.106 |
| XGB value | 1% | 14,038 | 45.00 | 48.00 | 2.7% | 3.6% | 199.4 | 0.3% | 25.91 | 3.190 |
| XGB value | 2% | 28,076 | 107.0 | 115.0 | 6.4% | 8.6% | 998.4 | 1.7% | 31.04 | 7.988 |
| XGB value | 5% | 70,189 | 196.0 | 209.0 | 11.7% | 15.5% | 3,321 | 5.7% | 22.56 | 10.63 |
| XGB value | 10% | 140,378 | 308.0 | 324.0 | 18.1% | 24.1% | 6,912 | 12.0% | 17.49 | 11.06 |
| r1 | 0.1% | 1,404 | 35.00 | 38.00 | 2.1% | 2.8% | 716.0 | 1.2% | 205.1 | 114.6 |
| r1 | 0.25% | 3,509 | 56.00 | 60.00 | 3.4% | 4.5% | 1,430 | 2.5% | 129.6 | 91.51 |
| r1 | 0.5% | 5,842 | 90.00 | 96.00 | 5.4% | 7.1% | 1,834 | 3.2% | 103.6 | 58.70 |
| r1 | 1% | 5,842 | 90.00 | 96.00 | 5.4% | 7.1% | 1,834 | 3.2% | 51.82 | 29.35 |
| r1 | 2% | 5,842 | 90.00 | 96.00 | 5.4% | 7.1% | 1,834 | 3.2% | 25.91 | 14.68 |
| r1 | 5% | 5,842 | 90.00 | 96.00 | 5.4% | 7.1% | 1,834 | 3.2% | 10.36 | 5.870 |
| r1 | 10% | 5,842 | 90.00 | 96.00 | 5.4% | 7.1% | 1,834 | 3.2% | 5.182 | 2.935 |
| r1-new | 0.1% | 1,404 | 37.00 | 40.00 | 2.2% | 3.0% | 635.4 | 1.1% | 215.9 | 101.7 |
| r1-new | 0.25% | 3,509 | 61.00 | 66.00 | 3.7% | 4.9% | 1,322 | 2.3% | 142.5 | 84.59 |
| r1-new | 0.5% | 5,164 | 86.00 | 92.00 | 5.1% | 6.8% | 1,661 | 2.9% | 99.33 | 53.16 |
| r1-new | 1% | 5,164 | 86.00 | 92.00 | 5.1% | 6.8% | 1,661 | 2.9% | 49.66 | 26.58 |
| r1-new | 2% | 5,164 | 86.00 | 92.00 | 5.1% | 6.8% | 1,661 | 2.9% | 24.83 | 13.29 |
| r1-new | 5% | 5,164 | 86.00 | 92.00 | 5.1% | 6.8% | 1,661 | 2.9% | 9.933 | 5.316 |
| r1-new | 10% | 5,164 | 86.00 | 92.00 | 5.1% | 6.8% | 1,661 | 2.9% | 4.966 | 2.658 |
| r2 | 0.1% | 1,404 | 0.602 | 0.624 | 0.0% | 0.0% | 16.53 | 0.0% | 3.368 | 2.646 |
| r2 | 0.25% | 3,509 | 1.505 | 1.560 | 0.1% | 0.1% | 41.33 | 0.1% | 3.368 | 2.646 |
| r2 | 0.5% | 7,019 | 3.010 | 3.120 | 0.2% | 0.2% | 82.67 | 0.1% | 3.368 | 2.646 |
| r2 | 1% | 14,038 | 6.020 | 6.240 | 0.3% | 0.5% | 165.3 | 0.3% | 3.368 | 2.646 |
| r2 | 2% | 28,076 | 12.04 | 12.48 | 0.7% | 0.9% | 330.7 | 0.6% | 3.368 | 2.646 |
| r2 | 5% | 70,189 | 30.10 | 31.20 | 1.7% | 2.3% | 826.7 | 1.4% | 3.368 | 2.646 |
| r2 | 10% | 140,378 | 60.20 | 62.40 | 3.5% | 4.6% | 1,653 | 2.9% | 3.368 | 2.646 |
| r3 | 0.1% | 1,404 | 0.179 | 0.185 | 0.0% | 0.0% | 6.249 | 0.0% | 1.000 | 1.000 |
| r3 | 0.25% | 3,509 | 0.447 | 0.463 | 0.0% | 0.0% | 15.62 | 0.0% | 1.000 | 1.000 |
| r3 | 0.5% | 7,019 | 0.894 | 0.926 | 0.1% | 0.1% | 31.25 | 0.1% | 1.000 | 1.000 |
| r3 | 1% | 14,038 | 1.788 | 1.853 | 0.1% | 0.1% | 62.49 | 0.1% | 1.000 | 1.000 |
| r3 | 2% | 28,076 | 3.575 | 3.705 | 0.2% | 0.3% | 125.0 | 0.2% | 1.000 | 1.000 |
| r3 | 5% | 70,189 | 8.938 | 9.262 | 0.5% | 0.7% | 312.5 | 0.5% | 1.000 | 1.000 |
| r3 | 10% | 140,378 | 17.88 | 18.52 | 1.0% | 1.4% | 624.9 | 1.1% | 1.000 | 1.000 |

NEW tickets only (alerts as above; targets = NEW tickets):

| rule | flag share | alerts (5 weeks) | RIGHT alerts | tickets caught | recall of all | recall of with-row | hours caught | hours share | lift tickets | lift hours |
|---|---|---|---|---|---|---|---|---|---|---|
| RF raw | 0.1% | 1,404 | 18.00 | 18.00 | 1.1% | 1.4% | 540.7 | 1.0% | 105.0 | 89.60 |
| RF raw | 0.25% | 3,509 | 40.00 | 40.00 | 2.4% | 3.2% | 836.0 | 1.5% | 93.36 | 55.42 |
| RF raw | 0.5% | 7,019 | 82.00 | 82.00 | 5.0% | 6.6% | 1,371 | 2.5% | 95.70 | 45.43 |
| RF raw | 1% | 14,038 | 129.0 | 129.0 | 7.8% | 10.3% | 2,251 | 4.1% | 75.27 | 37.30 |
| RF raw | 2% | 28,076 | 162.6 | 162.6 | 9.8% | 13.0% | 3,162 | 5.7% | 47.43 | 26.20 |
| RF raw | 5% | 70,189 | 236.0 | 236.0 | 14.3% | 18.9% | 4,480 | 8.1% | 27.54 | 14.85 |
| RF raw | 10% | 140,378 | 320.0 | 320.0 | 19.4% | 25.7% | 6,822 | 12.4% | 18.67 | 11.31 |
| RF value | 0.1% | 1,404 | 2.000 | 2.000 | 0.1% | 0.2% | 0.019 | 0.0% | 11.67 | 0.003 |
| RF value | 0.25% | 3,509 | 2.000 | 2.000 | 0.1% | 0.2% | 0.019 | 0.0% | 4.668 | 0.001 |
| RF value | 0.5% | 7,019 | 4.000 | 4.000 | 0.2% | 0.3% | 25.13 | 0.0% | 4.668 | 0.833 |
| RF value | 1% | 14,038 | 5.000 | 5.000 | 0.3% | 0.4% | 25.13 | 0.0% | 2.918 | 0.416 |
| RF value | 2% | 28,076 | 11.00 | 11.00 | 0.7% | 0.9% | 319.5 | 0.6% | 3.209 | 2.647 |
| RF value | 5% | 70,189 | 17.00 | 17.00 | 1.0% | 1.4% | 434.0 | 0.8% | 1.984 | 1.439 |
| RF value | 10% | 140,378 | 111.0 | 111.0 | 6.7% | 8.9% | 2,182 | 4.0% | 6.477 | 3.617 |
| XGB raw | 0.1% | 1,404 | 36.00 | 36.00 | 2.2% | 2.9% | 578.2 | 1.0% | 210.1 | 95.83 |
| XGB raw | 0.25% | 3,509 | 60.00 | 60.00 | 3.6% | 4.8% | 824.7 | 1.5% | 140.0 | 54.67 |
| XGB raw | 0.5% | 7,019 | 93.00 | 93.00 | 5.6% | 7.5% | 1,438 | 2.6% | 108.5 | 47.65 |
| XGB raw | 1% | 14,038 | 161.0 | 161.0 | 9.7% | 12.9% | 2,722 | 4.9% | 93.95 | 45.10 |
| XGB raw | 2% | 28,076 | 190.0 | 190.0 | 11.5% | 15.2% | 3,488 | 6.3% | 55.43 | 28.90 |
| XGB raw | 5% | 70,189 | 257.0 | 257.0 | 15.5% | 20.6% | 5,030 | 9.1% | 29.99 | 16.67 |
| XGB raw | 10% | 140,378 | 341.0 | 341.0 | 20.6% | 27.3% | 7,732 | 14.0% | 19.90 | 12.81 |
| XGB value | 0.1% | 1,404 | 0.000 | 0.000 | 0.0% | 0.0% | 0.000 | 0.0% | 0.000 | 0.000 |
| XGB value | 0.25% | 3,509 | 1.000 | 1.000 | 0.1% | 0.1% | 124.5 | 0.2% | 2.334 | 8.256 |
| XGB value | 0.5% | 7,019 | 4.000 | 4.000 | 0.2% | 0.3% | 128.3 | 0.2% | 4.668 | 4.252 |
| XGB value | 1% | 14,038 | 42.00 | 42.00 | 2.5% | 3.4% | 196.1 | 0.4% | 24.51 | 3.250 |
| XGB value | 2% | 28,076 | 97.00 | 97.00 | 5.9% | 7.8% | 806.9 | 1.5% | 28.30 | 6.686 |
| XGB value | 5% | 70,189 | 179.0 | 179.0 | 10.8% | 14.4% | 2,922 | 5.3% | 20.89 | 9.686 |
| XGB value | 10% | 140,378 | 286.0 | 286.0 | 17.3% | 22.9% | 6,195 | 11.2% | 16.69 | 10.27 |
| r1 | 0.1% | 1,404 | 0.000 | 0.000 | 0.0% | 0.0% | 0.000 | 0.0% | 0.000 | 0.000 |
| r1 | 0.25% | 3,509 | 12.00 | 12.00 | 0.7% | 1.0% | 385.1 | 0.7% | 28.01 | 25.53 |
| r1 | 0.5% | 5,842 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 53.68 | 26.16 |
| r1 | 1% | 5,842 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 26.84 | 13.08 |
| r1 | 2% | 5,842 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 13.42 | 6.541 |
| r1 | 5% | 5,842 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 5.368 | 2.616 |
| r1 | 10% | 5,842 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 2.684 | 1.308 |
| r1-new | 0.1% | 1,404 | 1.000 | 1.000 | 0.1% | 0.1% | 0.000 | 0.0% | 5.835 | 0.000 |
| r1-new | 0.25% | 3,509 | 21.00 | 21.00 | 1.3% | 1.7% | 449.8 | 0.8% | 49.02 | 29.82 |
| r1-new | 0.5% | 5,164 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 53.68 | 26.16 |
| r1-new | 1% | 5,164 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 26.84 | 13.08 |
| r1-new | 2% | 5,164 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 13.42 | 6.541 |
| r1-new | 5% | 5,164 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 5.368 | 2.616 |
| r1-new | 10% | 5,164 | 46.00 | 46.00 | 2.8% | 3.7% | 789.4 | 1.4% | 2.684 | 1.308 |
| r2 | 0.1% | 1,404 | 0.574 | 0.574 | 0.0% | 0.0% | 16.04 | 0.0% | 3.349 | 2.658 |
| r2 | 0.25% | 3,509 | 1.435 | 1.435 | 0.1% | 0.1% | 40.10 | 0.1% | 3.349 | 2.658 |
| r2 | 0.5% | 7,019 | 2.870 | 2.870 | 0.2% | 0.2% | 80.19 | 0.1% | 3.349 | 2.658 |
| r2 | 1% | 14,038 | 5.740 | 5.740 | 0.3% | 0.5% | 160.4 | 0.3% | 3.349 | 2.658 |
| r2 | 2% | 28,076 | 11.48 | 11.48 | 0.7% | 0.9% | 320.8 | 0.6% | 3.349 | 2.658 |
| r2 | 5% | 70,189 | 28.70 | 28.70 | 1.7% | 2.3% | 801.9 | 1.5% | 3.349 | 2.658 |
| r2 | 10% | 140,378 | 57.40 | 57.40 | 3.5% | 4.6% | 1,604 | 2.9% | 3.349 | 2.658 |
| r3 | 0.1% | 1,404 | 0.171 | 0.171 | 0.0% | 0.0% | 6.034 | 0.0% | 1.000 | 1.000 |
| r3 | 0.25% | 3,509 | 0.428 | 0.428 | 0.0% | 0.0% | 15.09 | 0.0% | 1.000 | 1.000 |
| r3 | 0.5% | 7,019 | 0.857 | 0.857 | 0.1% | 0.1% | 30.17 | 0.1% | 1.000 | 1.000 |
| r3 | 1% | 14,038 | 1.714 | 1.714 | 0.1% | 0.1% | 60.34 | 0.1% | 1.000 | 1.000 |
| r3 | 2% | 28,076 | 3.428 | 3.428 | 0.2% | 0.3% | 120.7 | 0.2% | 1.000 | 1.000 |
| r3 | 5% | 70,189 | 8.569 | 8.569 | 0.5% | 0.7% | 301.7 | 0.5% | 1.000 | 1.000 |
| r3 | 10% | 140,378 | 17.14 | 17.14 | 1.0% | 1.4% | 603.4 | 1.1% | 1.000 | 1.000 |

Reading it: ranking by the **raw** score is the working ranking; the **value** ranking (score x mean hours) does worse for both models. For the random forest it names Crash / blue screen / restart for every PC (all 14,038 alerts at 1%) because its Crash scores times 60 h beat the other issues' scores for almost every PC, so the flag order collapses to a single issue and 5 of 14,038 alerts are right. For XGBoost the value ranking names Crash for 83% of the alerts at 1% (5 right) and loses the Disk space catches of the raw ranking (0 against 78) and most of the Slow catches (42 against 101). The raw scores are not on a common scale across the eight one-versus-rest models (section E), so multiplying them by hours does not give an expected value.

## D. Measure 2: break-even

All tickets. Net hours at 15 / 30 / 60 minutes per alert; `+` = positive, `▲` = the flag share where that rule's net hours is largest. Break-even = precision needed to break even (tickets caught per alert must exceed it).

| rule | flag share | alerts | precision (RIGHT/alerts) | tickets caught per alert | mean h per caught ticket | break-even 15 | break-even 30 | break-even 60 | net h 15 | net h 30 | net h 60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| RF raw | 0.1% | 1,404 | 1.28% | 1.35% | 28.46 | 0.88% | 1.76% | 3.51% | 189.8 + | -161.1 ▲ | -863.0 ▲ |
| RF raw | 0.25% | 3,509 | 1.25% | 1.31% | 24.91 | 1.00% | 2.01% | 4.01% | 268.6 + ▲ | -608.8 | -2,363 |
| RF raw | 0.5% | 7,019 | 1.28% | 1.37% | 17.73 | 1.41% | 2.82% | 5.64% | -52.51 | -1,807 | -5,317 |
| RF raw | 1% | 14,038 | 1.00% | 1.08% | 17.81 | 1.40% | 2.81% | 5.62% | -802.9 | -4,312 | -11,331 |
| RF raw | 2% | 28,076 | 0.63% | 0.67% | 19.46 | 1.28% | 2.57% | 5.14% | -3,369 | -10,387 | -24,425 |
| RF raw | 5% | 70,189 | 0.36% | 0.37% | 18.90 | 1.32% | 2.65% | 5.29% | -12,577 | -30,125 | -65,219 |
| RF raw | 10% | 140,378 | 0.24% | 0.25% | 21.22 | 1.18% | 2.36% | 4.71% | -27,605 | -62,700 | -132,889 |
| RF value | 0.1% | 1,404 | 0.14% | 0.14% | 0.009 | 2647.06% | 5294.12% | 10588.24% | -350.9 ▲ | -701.9 ▲ | -1,404 ▲ |
| RF value | 0.25% | 3,509 | 0.06% | 0.06% | 0.009 | 2647.06% | 5294.12% | 10588.24% | -877.3 | -1,755 | -3,509 |
| RF value | 0.5% | 7,019 | 0.06% | 0.06% | 6.282 | 3.98% | 7.96% | 15.92% | -1,730 | -3,484 | -6,994 |
| RF value | 1% | 14,038 | 0.04% | 0.04% | 5.026 | 4.97% | 9.95% | 19.90% | -3,484 | -6,994 | -14,013 |
| RF value | 2% | 28,076 | 0.04% | 0.04% | 29.04 | 0.86% | 1.72% | 3.44% | -6,699 | -13,718 | -27,756 |
| RF value | 5% | 70,189 | 0.02% | 0.02% | 25.53 | 0.98% | 1.96% | 3.92% | -17,113 | -34,660 | -69,755 |
| RF value | 10% | 140,378 | 0.09% | 0.09% | 20.78 | 1.20% | 2.41% | 4.81% | -32,414 | -67,508 | -137,697 |
| XGB raw | 0.1% | 1,404 | 2.64% | 3.06% | 13.57 | 1.84% | 3.69% | 7.37% | 232.4 + ▲ | -118.5 ▲ | -820.4 ▲ |
| XGB raw | 0.25% | 3,509 | 1.90% | 2.08% | 12.83 | 1.95% | 3.90% | 7.79% | 57.28 + | -820.1 | -2,575 |
| XGB raw | 0.5% | 7,019 | 1.48% | 1.60% | 14.57 | 1.72% | 3.43% | 6.86% | -123.0 | -1,878 | -5,387 |
| XGB raw | 1% | 14,038 | 1.25% | 1.35% | 16.98 | 1.47% | 2.94% | 5.89% | -300.4 | -3,810 | -10,829 |
| XGB raw | 2% | 28,076 | 0.73% | 0.79% | 18.01 | 1.39% | 2.78% | 5.55% | -3,038 | -10,057 | -24,094 |
| XGB raw | 5% | 70,189 | 0.40% | 0.42% | 19.41 | 1.29% | 2.58% | 5.15% | -11,802 | -29,349 | -64,443 |
| XGB raw | 10% | 140,378 | 0.26% | 0.27% | 22.44 | 1.11% | 2.23% | 4.46% | -26,478 | -61,572 | -131,761 |
| XGB value | 0.1% | 1,404 | 0.00% | 0.00% |  |  |  |  | -350.9 ▲ | -701.9 ▲ | -1,404 ▲ |
| XGB value | 0.25% | 3,509 | 0.03% | 0.03% | 124.5 | 0.20% | 0.40% | 0.80% | -752.8 | -1,630 | -3,385 |
| XGB value | 0.5% | 7,019 | 0.06% | 0.06% | 32.07 | 0.78% | 1.56% | 3.12% | -1,626 | -3,381 | -6,891 |
| XGB value | 1% | 14,038 | 0.32% | 0.34% | 4.154 | 6.02% | 12.04% | 24.08% | -3,310 | -6,820 | -13,838 |
| XGB value | 2% | 28,076 | 0.38% | 0.41% | 8.682 | 2.88% | 5.76% | 11.52% | -6,021 | -13,039 | -27,077 |
| XGB value | 5% | 70,189 | 0.28% | 0.30% | 15.89 | 1.57% | 3.15% | 6.29% | -14,226 | -31,774 | -66,868 |
| XGB value | 10% | 140,378 | 0.22% | 0.23% | 21.33 | 1.17% | 2.34% | 4.69% | -28,183 | -63,277 | -133,466 |
| r1 | 0.1% | 1,404 | 2.49% | 2.71% | 18.84 | 1.33% | 2.65% | 5.31% | 365.1 + | 14.15 + ▲ | -687.7 ▲ |
| r1 | 0.25% | 3,509 | 1.60% | 1.71% | 23.83 | 1.05% | 2.10% | 4.20% | 552.2 + ▲ | -325.1 | -2,080 |
| r1 | 0.5% | 5,842 | 1.54% | 1.64% | 19.11 | 1.31% | 2.62% | 5.23% | 373.7 + | -1,087 | -4,008 |
| r1 | 1% | 5,842 | 1.54% | 1.64% | 19.11 | 1.31% | 2.62% | 5.23% | 373.7 + | -1,087 | -4,008 |
| r1 | 2% | 5,842 | 1.54% | 1.64% | 19.11 | 1.31% | 2.62% | 5.23% | 373.7 + | -1,087 | -4,008 |
| r1 | 5% | 5,842 | 1.54% | 1.64% | 19.11 | 1.31% | 2.62% | 5.23% | 373.7 + | -1,087 | -4,008 |
| r1 | 10% | 5,842 | 1.54% | 1.64% | 19.11 | 1.31% | 2.62% | 5.23% | 373.7 + | -1,087 | -4,008 |
| r1-new | 0.1% | 1,404 | 2.64% | 2.85% | 15.88 | 1.57% | 3.15% | 6.30% | 284.4 + | -66.52 ▲ | -768.4 ▲ |
| r1-new | 0.25% | 3,509 | 1.74% | 1.88% | 20.02 | 1.25% | 2.50% | 4.99% | 444.2 + ▲ | -433.2 | -2,188 |
| r1-new | 0.5% | 5,164 | 1.67% | 1.78% | 18.06 | 1.38% | 2.77% | 5.54% | 370.1 + | -920.9 | -3,503 |
| r1-new | 1% | 5,164 | 1.67% | 1.78% | 18.06 | 1.38% | 2.77% | 5.54% | 370.1 + | -920.9 | -3,503 |
| r1-new | 2% | 5,164 | 1.67% | 1.78% | 18.06 | 1.38% | 2.77% | 5.54% | 370.1 + | -920.9 | -3,503 |
| r1-new | 5% | 5,164 | 1.67% | 1.78% | 18.06 | 1.38% | 2.77% | 5.54% | 370.1 + | -920.9 | -3,503 |
| r1-new | 10% | 5,164 | 1.67% | 1.78% | 18.06 | 1.38% | 2.77% | 5.54% | 370.1 + | -920.9 | -3,503 |
| r2 | 0.1% | 1,404 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -334.4 ▲ | -685.4 ▲ | -1,387 ▲ |
| r2 | 0.25% | 3,509 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -836.0 | -1,713 | -3,468 |
| r2 | 0.5% | 7,019 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -1,672 | -3,427 | -6,936 |
| r2 | 1% | 14,038 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -3,344 | -6,854 | -13,872 |
| r2 | 2% | 28,076 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -6,688 | -13,707 | -27,745 |
| r2 | 5% | 70,189 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -16,721 | -34,268 | -69,362 |
| r2 | 10% | 140,378 | 0.04% | 0.04% | 26.50 | 0.94% | 1.89% | 3.77% | -33,441 | -68,536 | -138,724 |
| r3 | 0.1% | 1,404 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -344.7 ▲ | -695.6 ▲ | -1,398 ▲ |
| r3 | 0.25% | 3,509 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -861.7 | -1,739 | -3,494 |
| r3 | 0.5% | 7,019 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -1,723 | -3,478 | -6,988 |
| r3 | 1% | 14,038 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -3,447 | -6,956 | -13,975 |
| r3 | 2% | 28,076 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -6,894 | -13,913 | -27,951 |
| r3 | 5% | 70,189 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -17,235 | -34,782 | -69,876 |
| r3 | 10% | 140,378 | 0.01% | 0.01% | 33.73 | 0.74% | 1.48% | 2.96% | -34,470 | -69,564 | -139,753 |

The same table for NEW tickets only is in d_measure2_break_even.csv (subset = new).

Flag share with the largest net hours (all tickets):

| rule | 15 min | 30 min | 60 min |
|---|---|---|---|
| RF raw | 0.25%: 268.6 h | 0.1%: -161.1 h | 0.1%: -863.0 h |
| RF value | 0.1%: -350.9 h | 0.1%: -701.9 h | 0.1%: -1,404 h |
| XGB raw | 0.1%: 232.4 h | 0.1%: -118.5 h | 0.1%: -820.4 h |
| XGB value | 0.1%: -350.9 h | 0.1%: -701.9 h | 0.1%: -1,404 h |
| r1 | 0.25%: 552.2 h | 0.1%: 14.15 h | 0.1%: -687.7 h |
| r1-new | 0.25%: 444.2 h | 0.1%: -66.52 h | 0.1%: -768.4 h |
| r2 | 0.1%: -334.4 h | 0.1%: -685.4 h | 0.1%: -1,387 h |
| r3 | 0.1%: -344.7 h | 0.1%: -695.6 h | 0.1%: -1,398 h |


## E. Measure 4: calibration (best random forest and XGBoost, weighted validation rows)

| algorithm | issue | Brier (7-day window) | Brier of constant prevalence | mean predicted | observed rate |
|---|---|---|---|---|---|
| random_forest | Slow / unresponsive | 0.098 | 0.000 | 0.265 | 0.000 |
| random_forest | Freezing / hanging | 0.068 | 0.000 | 0.227 | 0.000 |
| random_forest | Crash / blue screen / restart | 0.050 | 0.000 | 0.145 | 0.000 |
| random_forest | Boot / power | 0.040 | 0.000 | 0.131 | 0.000 |
| random_forest | Disk space / storage | 0.030 | 0.000 | 0.134 | 0.000 |
| random_forest | Driver reinstall | 0.063 | 0.000 | 0.180 | 0.000 |
| random_forest | Wi-Fi | 0.020 | 0.000 | 0.096 | 0.000 |
| random_forest | Battery / charger | 0.018 | 0.000 | 0.063 | 0.000 |
| random_forest | overall (average of the 8 issues) | 0.048 | 0.000 | 0.155 | 0.000 |
| xgboost | Slow / unresponsive | 0.132 | 0.000 | 0.285 | 0.000 |
| xgboost | Freezing / hanging | 0.048 | 0.000 | 0.162 | 0.000 |
| xgboost | Crash / blue screen / restart | 0.027 | 0.000 | 0.088 | 0.000 |
| xgboost | Boot / power | 0.019 | 0.000 | 0.070 | 0.000 |
| xgboost | Disk space / storage | 0.045 | 0.000 | 0.128 | 0.000 |
| xgboost | Driver reinstall | 0.098 | 0.000 | 0.204 | 0.000 |
| xgboost | Wi-Fi | 0.028 | 0.000 | 0.089 | 0.000 |
| xgboost | Battery / charger | 0.003 | 0.000 | 0.013 | 0.000 |
| xgboost | overall (average of the 8 issues) | 0.050 | 0.000 | 0.130 | 0.000 |

Overall (average of the 8 issues), both outcomes: the 7-day window of this measure, and the frame's own 14-day label that the models were trained on:

| algorithm | outcome | brier | brier_of_constant_prevalence | mean_predicted | observed_rate |
|---|---|---|---|---|---|
| random_forest | ticket in the 7-day window (v3 window) | 0.048 | 0.000 | 0.155 | 0.000 |
| random_forest | label of the frame (14 days) | 0.048 | 0.000 | 0.155 | 0.000 |
| xgboost | ticket in the 7-day window (v3 window) | 0.050 | 0.000 | 0.130 | 0.000 |
| xgboost | label of the frame (14 days) | 0.050 | 0.000 | 0.130 | 0.000 |

95% interval of the overall Brier score (7-day window): random_forest 0.0482 (0.0478 to 0.0486); xgboost 0.0499 (0.0495 to 0.0503).

Reliability, 10 bins of predicted risk (weighted deciles of the predicted score, the 8 issues pooled; weighted count = fleet PC-Saturday-issue cells):

| algorithm | bin | mean predicted | observed rate, 7-day window | observed rate, 14-day label | weighted count | rows |
|---|---|---|---|---|---|---|
| random_forest | 1 | 0.005 | 0.000 | 0.000 | 1,123,011 | 98,440 |
| random_forest | 2 | 0.019 | 0.000 | 0.000 | 1,123,033 | 98,002 |
| random_forest | 3 | 0.036 | 0.000 | 0.000 | 1,123,018 | 98,964 |
| random_forest | 4 | 0.055 | 0.000 | 0.000 | 1,123,021 | 99,603 |
| random_forest | 5 | 0.081 | 0.000 | 0.000 | 1,123,019 | 100,978 |
| random_forest | 6 | 0.119 | 0.000 | 0.000 | 1,123,023 | 101,789 |
| random_forest | 7 | 0.166 | 0.000 | 0.000 | 1,123,031 | 101,902 |
| random_forest | 8 | 0.229 | 0.000 | 0.000 | 1,123,014 | 102,698 |
| random_forest | 9 | 0.331 | 0.000 | 0.000 | 1,123,030 | 102,701 |
| random_forest | 10 | 0.508 | 0.001 | 0.002 | 1,123,023 | 105,539 |
| xgboost | 1 | 0.000 | 0.000 | 0.000 | 1,123,019 | 99,423 |
| xgboost | 2 | 0.003 | 0.000 | 0.000 | 1,123,020 | 99,832 |
| xgboost | 3 | 0.009 | 0.000 | 0.000 | 1,123,028 | 99,424 |
| xgboost | 4 | 0.018 | 0.000 | 0.000 | 1,123,018 | 99,868 |
| xgboost | 5 | 0.034 | 0.000 | 0.000 | 1,123,015 | 100,139 |
| xgboost | 6 | 0.061 | 0.000 | 0.000 | 1,123,030 | 100,458 |
| xgboost | 7 | 0.105 | 0.000 | 0.000 | 1,123,018 | 101,318 |
| xgboost | 8 | 0.178 | 0.000 | 0.000 | 1,123,023 | 101,631 |
| xgboost | 9 | 0.309 | 0.000 | 0.000 | 1,123,031 | 102,583 |
| xgboost | 10 | 0.581 | 0.001 | 0.002 | 1,123,023 | 105,940 |

Per-issue reliability tables: e_reliability_per_issue.csv.

**The scores are not calibrated probabilities.** The mean predicted risk is 0.13-0.16 against an observed rate of 0.00013 (7-day window) or 0.00025 (14-day label): the models were trained on a frame with matched healthy rows (20 or 50 per case) and class-weighted losses, so their scores are inflated by roughly three orders of magnitude, and every Brier score is far worse than predicting the constant prevalence (skill about -190 to -390 in the table). The ordering is informative (the observed rate for the 7-day window rises from under 0.00001 in the lowest bin to about 0.0008 in the highest, six times the average rate), but the raw numbers cannot be read as risks or compared across issues; turning them into probabilities needs a recalibration on the fleet-weighted rows (not done: the models and stored results are unchanged).

## F. Measure 5: warning time

Tickets caught at the 1% and 5% flag shares by the day of the window they open (day 0 = the Saturday itself, 6 = the following Friday; all tickets). The alert is made on Saturday S from readings up to S-3, so the lead time is the day number plus 3 days.

| rule | flag share | caught | day 0 | day 1 | day 2 | day 3 | day 4 | day 5 | day 6 | share with 3+ days | hours caught | hours with 3+ days | share of hours with 3+ days |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RF raw | 1% | 152.0 | 12.00 | 16.00 | 30.00 | 31.00 | 24.00 | 19.00 | 20.00 | 61.8% | 2,707 | 1,557 | 57.5% |
| RF raw | 5% | 263.0 | 14.00 | 20.00 | 57.00 | 54.00 | 41.00 | 38.00 | 39.00 | 65.4% | 4,970 | 3,250 | 65.4% |
| RF value | 1% | 5.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 2.000 | 2.000 | 100.0% | 25.13 | 25.13 | 100.0% |
| RF value | 5% | 17.00 | 0.000 | 0.000 | 2.000 | 4.000 | 3.000 | 6.000 | 2.000 | 88.2% | 434.0 | 323.0 | 74.4% |
| XGB raw | 1% | 189.0 | 13.00 | 18.00 | 39.00 | 42.00 | 30.00 | 28.00 | 19.00 | 63.0% | 3,209 | 1,961 | 61.1% |
| XGB raw | 5% | 296.0 | 17.00 | 21.00 | 60.00 | 66.00 | 47.00 | 47.00 | 38.00 | 66.9% | 5,746 | 3,790 | 66.0% |
| XGB value | 1% | 48.00 | 1.000 | 6.000 | 9.000 | 11.00 | 10.00 | 9.000 | 2.000 | 66.7% | 199.4 | 145.5 | 73.0% |
| XGB value | 5% | 209.0 | 15.00 | 15.00 | 45.00 | 44.00 | 32.00 | 35.00 | 23.00 | 64.1% | 3,321 | 2,247 | 67.7% |
| r1 | 1% | 96.00 | 6.000 | 1.000 | 26.00 | 21.00 | 14.00 | 13.00 | 15.00 | 65.6% | 1,834 | 1,315 | 71.7% |
| r1 | 5% | 96.00 | 6.000 | 1.000 | 26.00 | 21.00 | 14.00 | 13.00 | 15.00 | 65.6% | 1,834 | 1,315 | 71.7% |
| r1-new | 1% | 92.00 | 5.000 | 1.000 | 26.00 | 20.00 | 13.00 | 13.00 | 14.00 | 65.2% | 1,661 | 1,142 | 68.8% |
| r1-new | 5% | 92.00 | 5.000 | 1.000 | 26.00 | 20.00 | 13.00 | 13.00 | 14.00 | 65.2% | 1,661 | 1,142 | 68.8% |
| r2 | 1% | 6.240 | 0.240 | 0.300 | 1.300 | 1.340 | 1.000 | 1.190 | 0.870 | 70.5% | 165.3 | 125.2 | 75.7% |
| r2 | 5% | 31.20 | 1.200 | 1.500 | 6.500 | 6.700 | 5.000 | 5.950 | 4.350 | 70.5% | 826.7 | 626.0 | 75.7% |
| r3 | 1% | 1.853 | 0.092 | 0.081 | 0.350 | 0.409 | 0.325 | 0.318 | 0.278 | 71.7% | 62.49 | 42.14 | 67.4% |
| r3 | 5% | 9.262 | 0.463 | 0.406 | 1.750 | 2.044 | 1.625 | 1.587 | 1.388 | 71.7% | 312.5 | 210.7 | 67.4% |

About 62-67% of the models' caught tickets, and 58-66% of their caught hours, open three or more days after the Saturday. This is no better than random PCs (r3: 72% of tickets): tickets open mostly on weekdays, so days 3-6 (Tuesday to Friday) hold most of any ticket set, and Saturday and Sunday (days 0 and 1) hold the fewest.

## G. Measure 6: issue naming

Top-1 / top-3 right-issue rate of the issue ranking at the PC's row (the ranking's own scores), for the tickets whose PC is in the flagged top 1% / 5% of the fleet (the 'caught PCs') and for all 1,345 tickets with a row (the round 1 measure). A ticket of a two-issue pair counts if either issue is named. r1 and r1-new name one issue (top-1 only; their tickets are those on candidate PCs). The average over 8 issues gives each issue the same weight.

| ranking | tickets | n | top-1 | top-3 | top-1 average of 8 issues | top-3 average of 8 issues |
|---|---|---|---|---|---|---|
| RF raw | tickets whose PC is in the top 1.0% of the fleet | 247.0 | 61.5% | 96.0% | 26.0% | 56.4% |
| RF raw | tickets whose PC is in the top 5.0% of the fleet | 477.0 | 55.1% | 89.9% | 30.6% | 60.2% |
| RF raw | all tickets with a row | 1,345 | 50.5% | 84.1% | 32.8% | 62.0% |
| RF value | tickets whose PC is in the top 1.0% of the fleet | 48.00 | 10.4% | 60.4% | 12.5% | 33.8% |
| RF value | tickets whose PC is in the top 5.0% of the fleet | 185.0 | 9.2% | 65.9% | 14.1% | 41.5% |
| RF value | all tickets with a row | 1,345 | 38.4% | 79.5% | 29.1% | 57.1% |
| XGB raw | tickets whose PC is in the top 1.0% of the fleet | 281.0 | 67.3% | 97.5% | 31.9% | 72.7% |
| XGB raw | tickets whose PC is in the top 5.0% of the fleet | 496.0 | 59.7% | 92.7% | 24.4% | 56.7% |
| XGB raw | all tickets with a row | 1,345 | 49.1% | 83.6% | 27.2% | 58.4% |
| XGB value | tickets whose PC is in the top 1.0% of the fleet | 102.0 | 47.1% | 87.3% | 32.5% | 62.1% |
| XGB value | tickets whose PC is in the top 5.0% of the fleet | 411.0 | 50.9% | 88.8% | 31.8% | 60.0% |
| XGB value | all tickets with a row | 1,345 | 47.8% | 81.6% | 27.8% | 56.3% |
| r1 | tickets whose PC is in the top 1.0% of the fleet | 130.0 | 73.8% |  | 59.0% |  |
| r1 | tickets whose PC is in the top 5.0% of the fleet | 130.0 | 73.8% |  | 59.0% |  |
| r1-new | tickets whose PC is in the top 1.0% of the fleet | 124.0 | 74.2% |  | 56.0% |  |
| r1-new | tickets whose PC is in the top 5.0% of the fleet | 124.0 | 74.2% |  | 56.0% |  |

Per issue, RF raw (number of tickets, top-1, top-3):

| issue | PC in top 1.0% | PC in top 5.0% | all tickets with a row |
|---|---|---|---|
| Slow / unresponsive | 116.0 / 69.8% / 100.0% | 228.0 / 70.2% / 100.0% | 624.0 / 63.1% / 99.7% |
| Freezing / hanging | 9.000 / 0.0% / 77.8% | 22.00 / 0.0% / 45.5% | 159.0 / 45.9% / 76.7% |
| Crash / blue screen / restart | 2.000 / 0.0% / 0.0% | 20.00 / 5.0% / 55.0% | 106.0 / 4.7% / 43.4% |
| Boot / power | 10.00 / 0.0% / 20.0% | 27.00 / 0.0% / 33.3% | 95.00 / 4.2% / 38.9% |
| Disk space / storage | 63.00 / 100.0% / 100.0% | 86.00 / 93.0% / 93.0% | 171.0 / 76.0% / 83.6% |
| Driver reinstall | 65.00 / 12.3% / 96.9% | 115.0 / 16.5% / 94.8% | 234.0 / 26.5% / 91.9% |
| Wi-Fi | 1.000 / 0.0% / 0.0% | 11.00 / 0.0% / 0.0% | 70.00 / 2.9% / 14.3% |
| Battery / charger | 0.000 /  /  | 5.000 / 60.0% / 60.0% | 23.00 / 39.1% / 47.8% |

Per issue, XGB raw (number of tickets, top-1, top-3):

| issue | PC in top 1.0% | PC in top 5.0% | all tickets with a row |
|---|---|---|---|
| Slow / unresponsive | 129.0 / 78.3% / 100.0% | 228.0 / 71.9% / 100.0% | 624.0 / 63.0% / 98.9% |
| Freezing / hanging | 8.000 / 0.0% / 87.5% | 18.00 / 0.0% / 72.2% | 159.0 / 28.9% / 74.2% |
| Crash / blue screen / restart | 2.000 / 0.0% / 50.0% | 20.00 / 0.0% / 40.0% | 106.0 / 3.8% / 29.2% |
| Boot / power | 9.000 / 0.0% / 0.0% | 26.00 / 3.8% / 26.9% | 95.00 / 3.2% / 24.2% |
| Disk space / storage | 78.00 / 100.0% / 100.0% | 105.0 / 95.2% / 96.2% | 171.0 / 78.4% / 86.0% |
| Driver reinstall | 77.00 / 13.0% / 98.7% | 128.0 / 24.2% / 98.4% | 234.0 / 32.9% / 97.0% |
| Wi-Fi | 0.000 /  /  | 10.00 / 0.0% / 20.0% | 70.00 / 2.9% / 35.7% |
| Battery / charger | 0.000 /  /  | 3.000 / 0.0% / 0.0% | 23.00 / 4.3% / 21.7% |

Reading it: on all 1,345 tickets the top-3 rate (84%) reproduces round 1 but the top-1 rate is 50% and the average over issues only 33% (top-1) / 62% (top-3): the overall rate is carried by Slow / unresponsive, 46% of the tickets. On the flagged PCs the rates are higher (top-1 62-67%, top-3 96-98% at 1%) but this is selection: a PC is flagged because one issue scored high, and the tickets on those PCs are then mostly that issue (Disk space / storage, Slow); the average over issues (24-32% top-1) shows the picture without that effect.

## H. Intervals at the 1% and 5% flag shares (point and 95% interval from 1,000 PC resamples)

Every headline figure of every rule and subset is in h_intervals_1pct_5pct.csv (1,200 rows). Headline figures for all tickets:

| rule | flag share | precision | recall of 1,787 | recall of 1,345 | hours share | lift tickets | net h at 30 min | follow-up share of caught | 3+ days |
|---|---|---|---|---|---|---|---|---|---|
| RF raw | 1% | 1.0% (0.8% to 1.2%) | 8.5% (7.1% to 10.0%) | 11.3% (9.4% to 13.2%) | 4.7% (3.1% to 6.8%) | 82.05 (67.84 to 95.81) | -4,312 (-5,240 to -3,102) | 15.1% (8.5% to 23.1%) | 61.8% (53.0% to 70.3%) |
| RF raw | 5% | 0.4% (0.3% to 0.4%) | 14.7% (12.9% to 16.4%) | 19.6% (17.3% to 21.8%) | 8.6% (6.3% to 11.0%) | 28.39 (25.00 to 31.68) | -30,125 (-31,525 to -28,435) | 10.3% (6.2% to 15.3%) | 65.4% (59.2% to 70.9%) |
| XGB raw | 1% | 1.2% (1.0% to 1.4%) | 10.6% (9.0% to 12.2%) | 14.1% (12.0% to 16.0%) | 5.6% (3.9% to 7.6%) | 102.0 (86.56 to 116.5) | -3,810 (-4,813 to -2,646) | 14.8% (8.5% to 21.6%) | 63.0% (55.6% to 70.6%) |
| XGB raw | 5% | 0.4% (0.3% to 0.4%) | 16.6% (14.7% to 18.4%) | 22.0% (19.5% to 24.5%) | 9.9% (7.3% to 12.7%) | 31.96 (28.29 to 35.56) | -29,349 (-30,967 to -27,703) | 13.2% (9.0% to 17.8%) | 66.9% (60.7% to 71.8%) |
| XGB value | 1% | 0.3% (0.2% to 0.4%) | 2.7% (1.9% to 3.5%) | 3.6% (2.5% to 4.6%) | 0.3% (0.0% to 0.9%) | 25.91 (17.87 to 33.56) | -6,820 (-7,019 to -6,504) | 12.5% (2.5% to 24.6%) | 66.7% (52.8% to 82.2%) |
| XGB value | 5% | 0.3% (0.2% to 0.3%) | 11.7% (10.1% to 13.4%) | 15.5% (13.4% to 17.6%) | 5.7% (3.8% to 7.7%) | 22.56 (19.45 to 25.59) | -31,774 (-32,904 to -30,600) | 14.4% (8.8% to 20.3%) | 64.1% (57.0% to 70.6%) |
| r1 | 1% | 1.5% (1.2% to 1.9%) | 5.4% (4.2% to 6.6%) | 7.1% (5.6% to 8.8%) | 3.2% (1.7% to 4.9%) | 51.82 (41.01 to 63.43) | -1,087 (-1,931 to -92.66) | 52.1% (42.6% to 61.6%) | 65.6% (57.0% to 75.0%) |
| r1 | 5% | 1.5% (1.2% to 1.9%) | 5.4% (4.2% to 6.6%) | 7.1% (5.6% to 8.8%) | 3.2% (1.7% to 4.9%) | 10.36 (8.202 to 12.69) | -1,087 (-1,931 to -92.66) | 52.1% (42.6% to 61.6%) | 65.6% (57.0% to 75.0%) |
| r1-new | 1% | 1.7% (1.3% to 2.1%) | 5.1% (4.0% to 6.4%) | 6.8% (5.3% to 8.4%) | 2.9% (1.5% to 4.5%) | 49.66 (38.96 to 60.94) | -920.9 (-1,742 to -10.52) | 50.0% (40.0% to 60.0%) | 65.2% (56.5% to 74.7%) |
| r1-new | 5% | 1.7% (1.3% to 2.1%) | 5.1% (4.0% to 6.4%) | 6.8% (5.3% to 8.4%) | 2.9% (1.5% to 4.5%) | 9.933 (7.792 to 12.19) | -920.9 (-1,742 to -10.52) | 50.0% (40.0% to 60.0%) | 65.2% (56.5% to 74.7%) |

| rule | flag share | break-even 15 min | break-even 30 min | break-even 60 min | tickets caught per alert | top-1 caught PCs | top-3 caught PCs |
|---|---|---|---|---|---|---|---|
| RF raw | 1% | 1.4% (1.0% to 2.0%) | 2.8% (2.0% to 4.0%) | 5.6% (4.0% to 7.9%) | 1.1% (0.9% to 1.3%) | 61.5% (54.4% to 67.7%) | 96.0% (92.8% to 98.0%) |
| RF raw | 5% | 1.3% (1.0% to 1.8%) | 2.6% (2.1% to 3.6%) | 5.3% (4.2% to 7.2%) | 0.4% (0.3% to 0.4%) | 55.1% (49.9% to 60.0%) | 89.9% (86.8% to 92.5%) |
| XGB raw | 1% | 1.5% (1.1% to 2.0%) | 2.9% (2.2% to 4.0%) | 5.9% (4.3% to 8.0%) | 1.3% (1.1% to 1.6%) | 67.3% (60.7% to 72.3%) | 97.5% (95.5% to 99.1%) |
| XGB raw | 5% | 1.3% (1.0% to 1.7%) | 2.6% (2.0% to 3.4%) | 5.2% (4.1% to 6.9%) | 0.4% (0.4% to 0.5%) | 59.7% (55.0% to 64.3%) | 92.7% (90.2% to 94.9%) |
| XGB value | 1% | 6.0% (2.3% to 48.3%) | 12.0% (4.6% to 96.6%) | 24.1% (9.2% to 193.2%) | 0.3% (0.2% to 0.4%) | 47.1% (36.1% to 56.0%) | 87.3% (80.6% to 93.5%) |
| XGB value | 5% | 1.6% (1.2% to 2.2%) | 3.1% (2.4% to 4.4%) | 6.3% (4.8% to 8.9%) | 0.3% (0.3% to 0.3%) | 50.9% (45.7% to 55.8%) | 88.8% (85.7% to 91.9%) |
| r1 | 1% | 1.3% (0.9% to 2.4%) | 2.6% (1.7% to 4.7%) | 5.2% (3.5% to 9.5%) | 1.6% (1.3% to 2.0%) | 73.8% (66.4% to 81.2%) |  ( to ) |
| r1 | 5% | 1.3% (0.9% to 2.4%) | 2.6% (1.7% to 4.7%) | 5.2% (3.5% to 9.5%) | 1.6% (1.3% to 2.0%) | 73.8% (66.4% to 81.2%) |  ( to ) |
| r1-new | 1% | 1.4% (0.9% to 2.5%) | 2.8% (1.8% to 5.1%) | 5.5% (3.7% to 10.1%) | 1.8% (1.4% to 2.2%) | 74.2% (66.1% to 81.7%) |  ( to ) |
| r1-new | 5% | 1.4% (0.9% to 2.5%) | 2.8% (1.8% to 5.1%) | 5.5% (3.7% to 10.1%) | 1.8% (1.4% to 2.2%) | 74.2% (66.1% to 81.7%) |  ( to ) |

## I. Which issues are caught (1% flag share, all tickets)

| rule | issue | alerts naming it | RIGHT alerts | tickets caught | tickets in windows | hours caught |
|---|---|---|---|---|---|---|
| RF raw | Slow / unresponsive | 3,205 | 72.00 | 81.00 | 787.0 | 48.38 |
| RF raw | Freezing / hanging | 0.000 | 0.000 | 0.000 | 227.0 | 0.000 |
| RF raw | Crash / blue screen / restart | 0.000 | 0.000 | 0.000 | 143.0 | 0.000 |
| RF raw | Boot / power | 0.000 | 0.000 | 0.000 | 180.0 | 0.000 |
| RF raw | Disk space / storage | 7,430 | 60.00 | 63.00 | 204.0 | 2,654 |
| RF raw | Driver reinstall | 766.9 | 8.000 | 8.000 | 261.0 | 4.629 |
| RF raw | Wi-Fi | 0.000 | 0.000 | 0.000 | 112.0 | 0.000 |
| RF raw | Battery / charger | 2,635 | 0.000 | 0.000 | 39.00 | 0.000 |
| XGB raw | Slow / unresponsive | 3,835 | 91.00 | 101.0 | 787.0 | 61.10 |
| XGB raw | Freezing / hanging | 0.000 | 0.000 | 0.000 | 227.0 | 0.000 |
| XGB raw | Crash / blue screen / restart | 0.000 | 0.000 | 0.000 | 143.0 | 0.000 |
| XGB raw | Boot / power | 23.94 | 0.000 | 0.000 | 180.0 | 0.000 |
| XGB raw | Disk space / storage | 8,367 | 75.00 | 78.00 | 204.0 | 3,145 |
| XGB raw | Driver reinstall | 1,524 | 9.000 | 10.00 | 261.0 | 3.405 |
| XGB raw | Wi-Fi | 0.000 | 0.000 | 0.000 | 112.0 | 0.000 |
| XGB raw | Battery / charger | 287.8 | 0.000 | 0.000 | 39.00 | 0.000 |
| XGB value | Slow / unresponsive | 1,323 | 39.00 | 42.00 | 787.0 | 24.91 |
| XGB value | Freezing / hanging | 1,103 | 1.000 | 1.000 | 227.0 | 3.594 |
| XGB value | Crash / blue screen / restart | 11,599 | 5.000 | 5.000 | 143.0 | 170.9 |
| XGB value | Boot / power | 0.000 | 0.000 | 0.000 | 180.0 | 0.000 |
| XGB value | Disk space / storage | 0.000 | 0.000 | 0.000 | 204.0 | 0.000 |
| XGB value | Driver reinstall | 0.000 | 0.000 | 0.000 | 261.0 | 0.000 |
| XGB value | Wi-Fi | 12.64 | 0.000 | 0.000 | 112.0 | 0.000 |
| XGB value | Battery / charger | 0.000 | 0.000 | 0.000 | 39.00 | 0.000 |
| r1 | Slow / unresponsive | 2,661 | 47.00 | 50.00 | 787.0 | 632.6 |
| r1 | Freezing / hanging | 364.0 | 2.000 | 2.000 | 227.0 | 65.24 |
| r1 | Crash / blue screen / restart | 368.0 | 1.000 | 1.000 | 143.0 | 0.219 |
| r1 | Boot / power | 364.0 | 2.000 | 2.000 | 180.0 | 168.1 |
| r1 | Disk space / storage | 656.0 | 21.00 | 22.00 | 204.0 | 798.8 |
| r1 | Driver reinstall | 1,121 | 14.00 | 15.00 | 261.0 | 8.064 |
| r1 | Wi-Fi | 217.0 | 3.000 | 4.000 | 112.0 | 161.2 |
| r1 | Battery / charger | 91.00 | 0.000 | 0.000 | 39.00 | 0.000 |

Slow / unresponsive tickets are the bulk of what the models catch but are short (about 0.6 h each in these windows); the 78 Disk space tickets that XGBoost catches carry 3,145 h (40 h each), which is where its hours come from. Freezing, Crash, Wi-Fi are never named by either raw ranking.

## J. What did not match, and limits

- **No work-time column** exists (section A); the hours are elapsed time capped at 7 days, as in measure v2.
- **Scores are not probabilities** (section E); the value ranking is therefore not an expected-hours ranking and collapses onto one issue (section C).
- **Fleet counts are weighted estimates**: about 3% of the eligible PCs are not represented, alerts and RIGHT alerts are weighted, and the last flagged row is taken in part. r2 and r3 are expected values, not a drawn sample.
- **r1 cannot use a large budget**: it has about 1,170 candidates a Saturday, so beyond 0.5% of the fleet it is a fixed list and its lift falls only because the budget grows.
- **Net hours at 30 and 60 minutes per alert are negative for both models at every flag share** (r1 at 0.1% at 30 minutes is +14 h, inside its interval of zero). At 15 minutes only the 0.1% and 0.25% shares are positive for the models, and r1 is positive at every share (+374 h when it flags all its candidates). The break-even precision at 30 minutes (2-4% for the models at those shares) is above the tickets caught per alert (XGB raw at 0.1%: 3.1% against 3.7%).
- **Warning time** counts days from the Saturday, not from the last reading used (S-3).
- Follow-up uses only tickets of the population P (tickets tied to a PC with a prior reading, rule conflicts removed); earlier tickets outside P cannot be seen.
