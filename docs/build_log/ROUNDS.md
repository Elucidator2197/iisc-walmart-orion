# ROUNDS log (one line per command; start, end, command, jobs ok/failed/skipped, disk free)

| start | end | command | result | disk free |
|---|---|---|---|---|
| 21:31 | 22:01 | make test (R0 step a) | interrupted by the instruction change (build task replaced the R0 run); no result | 19Gi |
| 22:17 | 22:17 | python docs/build_log/scripts/hash_snapshot.py results/_runs/hash_before.json (ROUNDS step 1: code/config hash and job keys of every setting, 22 contests) | 22 contests; hash_before.json 2.7 MB; plain_plan_before.json | 21Gi |
| 22:17 | 22:17 | make snapshot NAME=ROUNDS_start | written | 21Gi |
| 23:23 | (running) | make smoke (gate G4; the stored smoke rows were stale after the ROUNDS step 0 edits) | | 15Gi |
| 23:24 | 23:24 | make smoke (first attempt) | stopped at once by the disk watchdog: 14.95 GB free after the test suite, floor 15.5 GB; no row written | 14.95 GB |
| 23:25 | 23:29 | make smoke (second attempt) | 22 contests done, failed: none, 208.3 s | 19Gi |
| 23:45 | 23:46 | make snapshot NAME=ROUNDS_BUILT | written | 18Gi |
