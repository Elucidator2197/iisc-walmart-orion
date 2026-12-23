# Ticket refresh: current store against the new version

Current store tickets against the new version tickets_refresh_vpn1; refresh folders ['refresh_vpn1']; merge rule: the newest sys_updated_on of a ticket number wins, a tie goes to the later source. Weeks rebuilt: (store built earlier). Weeks W30-W44 are compared. Population P of the new version: a resolved time from 2026-10-29 on has no usable hours (the old P: from 2026-10-26).

## tickets per ISO week of opening

| week | old | new | difference |
|---|---|---|---|
| 2026-W30 | 107,051 | 107,051 | 0 |
| 2026-W31 | 103,664 | 103,664 | 0 |
| 2026-W32 | 102,054 | 102,054 | 0 |
| 2026-W33 | 99,663 | 99,663 | 0 |
| 2026-W34 | 100,611 | 100,611 | 0 |
| 2026-W35 | 98,672 | 98,672 | 0 |
| 2026-W36 | 107,192 | 107,192 | 0 |
| 2026-W37 | 101,143 | 101,143 | 0 |
| 2026-W38 | 105,263 | 105,263 | 0 |
| 2026-W39 | 104,564 | 104,564 | 0 |
| 2026-W40 | 100,725 | 100,725 | 0 |
| 2026-W41 | 110,185 | 110,185 | 0 |
| 2026-W42 | 96,506 | 96,506 | 0 |
| 2026-W43 | 85,173 | 93,618 | 8,445 |
| 2026-W44 | 0 | 35,088 | 35,088 |

## tickets per Saturday window

| Saturday week | old | new | difference |
|---|---|---|---|
| W40 | 108,034 | 108,034 | 0 |
| W38 | 106,598 | 106,598 | 0 |
| W35 | 105,499 | 105,499 | 0 |
| W31 | 104,274 | 104,274 | 0 |
| W37 | 104,248 | 104,248 | 0 |
| W36 | 101,956 | 101,956 | 0 |
| W30 | 101,684 | 101,684 | 0 |
| W33 | 100,906 | 100,906 | 0 |
| W39 | 100,008 | 100,008 | 0 |
| W34 | 99,543 | 99,543 | 0 |
| W41 | 99,520 | 99,520 | 0 |
| W32 | 99,219 | 99,219 | 0 |
| W42 | 94,155 | 94,155 | 0 |
| W29 | 88,399 | 88,399 | 0 |
| W43 | 8,423 | 51,956 | 43,533 |

## gained and lost

| item | tickets |
|---|---|
| tickets in both | 1,422,466 |
| gained (only in the new version) | 43,533 |
| lost (only in the old version) | 0 |

## field changes (tickets in both)

| item | tickets |
|---|---|
| resolved_at newly filled | 55,499 |
| resolved_at changed | 781 |
| resolved_at cleared | 264 |
| resolved_at unchanged | 1,365,922 |
| closed_at newly filled | 136,315 |
| closed_at changed | 0 |
| closed_at cleared | 0 |
| closed_at unchanged | 1,286,151 |
| state newly filled | 0 |
| state changed | 155,831 |
| state cleared | 0 |
| state unchanged | 1,266,635 |

## state changes (old -> new)

| state_old | state_new | tickets |
|---|---|---|
| Resolved | Closed | 92,111 |
| Assigned | Closed | 26,242 |
| Work in Progress | Closed | 8,537 |
| Assigned | Resolved | 7,805 |
| Pending | Closed | 7,331 |
| Work in Progress | Resolved | 4,235 |
| Assigned | Pending | 2,811 |
| Assigned | Work in Progress | 1,682 |
| Assigned | Canceled | 1,493 |
| Pending | Resolved | 1,325 |
| Work in Progress | Pending | 562 |
| Work in Progress | Assigned | 446 |
| Work in Progress | Canceled | 413 |
| Pending | Assigned | 342 |
| Resolved | Assigned | 140 |
| Pending | Canceled | 132 |
| Pending | Work in Progress | 98 |
| Resolved | Work in Progress | 59 |
| Resolved | Canceled | 37 |
| Resolved | Pending | 30 |

## 8-issue tickets and hours per block

| block | version | tickets of the 8 issues | no resolved time | hours (resolved - opened, no cap) | tickets over 7 days |
|---|---|---|---|---|---|
| train W22-W31 | old | 4,686 | 49 | 338,571.7 | 555 |
| train W22-W31 | new | 4,686 | 49 | 338,571.7 | 555 |
| validation W32-W36 | old | 1,787 | 119 | 104,998.9 | 190 |
| validation W32-W36 | new | 1,798 | 57 | 131,373.7 | 243 |
| test W37-W41 | old | 1,696 | 113 | 64,917.7 | 156 |
| test W37-W41 | new | 1,709 | 87 | 81,717.3 | 194 |
| live W42-W43 | old | 288 | 60 | 2,212.1 | 0 |
| live W42-W43 | new | 444 | 65 | 5,824.6 | 2 |

