# Three predicted validation tickets (case studies)

Validation Saturdays W32-W36, direct A4, the 1% list (one weekly list for the whole fleet). Aggregates and plain words only: no PC name, serial, user, ticket number or ticket text. Selection rule: of the tickets caught by the 1% list whose first ticket in the week is of the alert issue, with a recorded fix type and team, opened 2 or more days after the Saturday and with a daily reading among the top 3 reasons, the one with the best list position (fixed before looking at the cases). "Likely fix" and "team" are method B3 of the knowledge-graph comparison (the PC's own last fix, else the hardware model's most common); the learned ranker (best method) was not saved per alert. Fix types are shown by their code (clusters of close notes; the cluster keywords are not copied here). Reasons are the three inputs that pushed the chance up most (SHAP).

## Case 1: Disk space / storage

- Week: W34 (alert Saturday 2026-08-22). The PC ranked in the top 0.07% of the fleet that week (the 1% list holds the top 1%), calibrated chance 3.6% for this issue.
- Days of warning: the ticket was opened 3 days after the alert Saturday and took 19.7 hours to resolve.
- Top 3 reasons:
  1. disk used: highest day: this PC 100; fleet median 44
  2. days since last ticket: Disk space / storage: this PC 11.1; fleet median 366
  3. events: disk capacity: average over the days of the window: this PC 0.651; fleet median 0

- Main reading: disk used: highest day (daily values, 43 days ending the day before the Saturday, oldest first; "-" = no reading that day; fleet median of the summary 44):

  67 68 69 69 70 72 73 74 73 75 75 79 78 81 81 81 81 82 87 83 86 90 85 86 87 100 87 87 88 90 90 91 80 73 68 70 69 71 71 76 75 80 77

  (43 of 43 days have a reading; first 67, last 77, lowest 67, highest 100.)

- Likely fix (top 3): FT02; FT39; FT33. Recorded fix type: FT02 -> right as the first choice.
- Team (top 3): MX - TI - ADE; APEX Productivity L2; APEX Global Tech Support - L1. Recorded team: MX - TI - ADE -> the right team was FIRST.

## Case 2: Driver reinstall

- Week: W35 (alert Saturday 2026-08-29). The PC ranked in the top 0.01% of the fleet that week (the 1% list holds the top 1%), calibrated chance 100.0% for this issue.
- Days of warning: the ticket was opened 3 days after the alert Saturday and took 0.6 hours to resolve.
- Top 3 reasons:
  1. days since last ticket: any issue: this PC 1.9; fleet median 366
  2. driver no. 74: AMD Crash Defender: this PC yes; share of the fleet with it 14%
  3. events, all kinds: lowest day: this PC 39.5; fleet median 0

- Main reading: events, all kinds: lowest day (daily values, 43 days ending the day before the Saturday, oldest first; "-" = no reading that day; fleet median of the summary 0):

  150 150 150 150 150 150 150 150 150 150 77 150 152 150 152 150 150 77 150 150 150 150 150 150 39.5 150 150 150 150 150 152 150 152 250 150 150 74.5 150 150 152 150 150 150

  (43 of 43 days have a reading; first 150, last 150, lowest 39.5, highest 250.)

- Likely fix (top 3): FT25; FT15; FT23. Recorded fix type: FT25 -> right as the first choice.
- Team (top 3): APEX IDC Techbar - CES; APEX Global Tech Support - L1; OPS - Health and Wellness - Pharmacy Store. Recorded team: APEX IDC Techbar - CES -> the right team was FIRST.

## Case 3: Slow / unresponsive

- Week: W34 (alert Saturday 2026-08-22). The PC ranked in the top 0.28% of the fleet that week (the 1% list holds the top 1%), calibrated chance 2.1% for this issue.
- Days of warning: the ticket was opened 4 days after the alert Saturday and took 0.4 hours to resolve.
- Top 3 reasons:
  1. driver no. 15: Intel(R) Innovation Platform Framework Extensible Framework: this PC yes; share of the fleet with it 43%
  2. events: logon time: average over the days of the window: this PC 0.233; fleet median 0
  3. application no. 55: Microsoft Update Health Tools: this PC no; share of the fleet with it 86%

- Main reading: events: logon time: average over the days of the window (daily values, 43 days ending the day before the Saturday, oldest first; "-" = no reading that day; fleet median of the summary 0):

  0 0 0 1 0 0 0 0 0 0 1 0 0 0 1 1 1 1 0 0 0 0 0 0 1 0 0 0 0 0 0 1 1 0 0 0 0 0 1 0 0 0 0

  (43 of 43 days have a reading; first 0, last 0, lowest 0, highest 1.)

- Likely fix (top 3): FT23; FT15; FT18. Recorded fix type: FT26 -> not in the top 3.
- Team (top 3): APEX IDC Techbar - CES; APEX Global Tech Support - L1; APEX Enterprise Contact Center - IDC Cactus. Recorded team: APEX IDC Techbar - CES -> the right team was FIRST.
