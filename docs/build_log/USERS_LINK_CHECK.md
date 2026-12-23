# User-to-PC map: link check

How often the caller of a ticket is the primary user (ad_primary_user) or the last logged-in user of the PC the ticket is already tied to by rules 1-3, on the day the ticket was opened. The map (job F) holds the user values as they are, lower-cased and trimmed, in data/raw only; they are joined to the callers directly in memory. 'Key form' = the text after the last backslash and before the first @. Counts only; no user name; no ticket is linked by this check.

## tickets used

| what | tickets |
|---|---|
| tickets opened in the map's days | 3,994,524 |
| tied to a PC by rules 1-3 (full name, short name, serial) | 100,787 |
| of those, the PC has a map row on the ticket day | 93,667 |
| of those, the caller field is not empty | 93,667 |

## match rate, all

| all | tickets with a map row | caller = primary user, % (value) | caller = primary user, % (key form) | caller = last logged-in user, % (value) | caller = last logged-in user, % (key form) | caller = either, % (key form) |
|---|---|---|---|---|---|---|
| all tickets of rules 1-3 | 93,667 | 0.0 | 9.6 | 26.8 | 71.5 | 72.3 |

## match rate, by link rule

| rule | tickets with a map row | caller = primary user, % (value) | caller = primary user, % (key form) | caller = last logged-in user, % (value) | caller = last logged-in user, % (key form) | caller = either, % (key form) |
|---|---|---|---|---|---|---|
| full name | 56,859 | 0.0 | 9.6 | 19.4 | 61.2 | 62.6 |
| serial | 35,149 | 0.0 | 10.0 | 40.0 | 91.4 | 91.5 |
| short name | 1,659 | 0.0 | 0.1 | 0.0 | 0.1 | 0.1 |

## match rate, by month of the ticket

| month | tickets with a map row | caller = primary user, % (value) | caller = primary user, % (key form) | caller = last logged-in user, % (value) | caller = last logged-in user, % (key form) | caller = either, % (key form) |
|---|---|---|---|---|---|---|
| 2026-01 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 2026-02 | 7,992 | 0.0 | 8.8 | 21.0 | 66.1 | 67.2 |
| 2026-03 | 9,271 | 0.0 | 8.7 | 22.6 | 65.4 | 66.6 |
| 2026-04 | 9,372 | 0.0 | 9.2 | 25.3 | 70.0 | 71.0 |
| 2026-05 | 10,283 | 0.0 | 8.9 | 26.7 | 72.7 | 73.6 |
| 2026-06 | 11,865 | 0.0 | 9.8 | 25.5 | 72.0 | 72.7 |
| 2026-07 | 12,375 | 0.0 | 10.1 | 25.4 | 75.8 | 76.6 |
| 2026-08 | 11,110 | 0.0 | 11.1 | 30.4 | 73.4 | 74.2 |
| 2026-09 | 11,742 | 0.0 | 9.8 | 31.4 | 73.0 | 73.7 |
| 2026-10 | 9,656 | 0.0 | 9.3 | 31.0 | 71.7 | 72.1 |

## chance level (PC drawn at random from the tickets of the same ISO week)

| tickets with a map row | caller = primary user, % (key form) | caller = last logged-in user, % (key form) |
|---|---|---|
| 93,664 | 0.0 | 0.0 |

## PCs the caller is the primary user of on the ticket day (tickets tied by rules 1-3)

| PCs the caller is the primary user of | tickets |
|---|---|
| 0 | 85,475 |
| 1 | 13,795 |
| 2 | 1,293 |
| 3 | 224 |

## PCs the caller is the primary user of on the ticket day (all other tickets; counts only, nothing is linked)

| PCs the caller is the primary user of | tickets |
|---|---|
| 0 | 3,482,223 |
| 1 | 357,798 |
| 2 | 44,259 |
| 3 | 9,429 |

## format of the two sides

| side | values | with @ % | with backslash % | with space % | mean length |
|---|---|---|---|---|---|
| ticket caller_id | 3,994,496 | 5.9 | 0.0 | 24.3 | 13.3 |
| map primary (job F) | 90,288,264 | 0.0 | 86.9 | 68.5 | 22.8 |
| map last (job F) | 90,288,264 | 0.0 | 88.4 | 1.3 | 14.0 |

