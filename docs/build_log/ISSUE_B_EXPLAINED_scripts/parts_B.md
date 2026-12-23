Scores are the random forest's (best setting) probabilities, one model per issue, in the order of the 8 issues.

| ticket (salted id) | issue(s) | opened on | Saturday row used | window end (Saturday - 3 days) | days from window end to opening | top 3 named | result | resolution hours |
|---|---|---|---|---|---|---|---|---|
| tk_0068fdc5 | Slow / unresponsive | Monday 2026-08-24 | 2026-08-22 | 2026-08-19 | 5 | Slow / unresponsive, Driver reinstall, Freezing / hanging | hit | 0.700 |
| tk_00e9d7f3 | Driver reinstall | Wednesday 2026-08-12 | 2026-08-08 | 2026-08-05 | 7 | Slow / unresponsive, Battery / charger, Driver reinstall | hit | 3.900 |
| tk_00895dc7 | Crash / blue screen / restart | Monday 2026-09-07 | 2026-09-05 | 2026-09-02 | 5 | Slow / unresponsive, Freezing / hanging, Driver reinstall | miss | 24.300 |
| tk_0183a269 | Wi-Fi | Monday 2026-08-17 | 2026-08-15 | 2026-08-12 | 5 | Freezing / hanging, Slow / unresponsive, Crash / blue screen / restart | miss | 237.500 |
| tk_008ece9b | Slow / unresponsive + Freezing / hanging | Thursday 2026-09-03 | 2026-08-29 | 2026-08-26 | 8 | Slow / unresponsive, Driver reinstall, Crash / blue screen / restart | hit | 206.300 |

**Ticket tk_0068fdc5** (Slow / unresponsive): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.673 | 0.134 | 0.097 | 0.051 | 0.059 | 0.194 | 0.012 | 0.004 |

**Ticket tk_00e9d7f3** (Driver reinstall): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.383 | 0.218 | 0.266 | 0.173 | 0.235 | 0.282 | 0.228 | 0.344 |

**Ticket tk_00895dc7** (Crash / blue screen / restart): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.433 | 0.368 | 0.350 | 0.294 | 0.159 | 0.366 | 0.218 | 0.069 |

**Ticket tk_0183a269** (Wi-Fi): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.404 | 0.424 | 0.324 | 0.283 | 0.175 | 0.181 | 0.197 | 0.034 |

**Ticket tk_008ece9b** (Slow / unresponsive + Freezing / hanging): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.462 | 0.260 | 0.388 | 0.263 | 0.151 | 0.398 | 0.172 | 0.102 |

