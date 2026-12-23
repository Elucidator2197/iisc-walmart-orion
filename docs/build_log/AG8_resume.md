# AG8 resume: state found before any change

Resumed after a stopped agent. A smoke process of the previous agent was running at the first check and ended by itself; nothing else ran afterwards except `make smoke` (1% slice, 92 s) and the tests. Snapshot `AG8_partial` was taken first.

| item | state when found |
|---|---|
| src/ew/freeze/* (15 files), cases/locked.py, contest/{current,results,variants}.py, predictor/{contests,variant_candidates}.py, serving/* | present, complete (read before use) |
| src/ew/report/* (30 files), evaluation/privacy_scan.py, orchestrate/{guard,probe_audit,probe_checks}, explain/{hnsw_index,index_library,vector} | present, complete; two defects found later (below) |
| configs/{freeze,report,studies,catalog,privacy}.yaml, contests/{variants,vectordb}.yaml, Makefile, README | present, complete |
| tests (17 unit files, 3 gate files, smoke toy) | present; 9 gate tests failed |
| docs/RESULTS.md | missing (needs a full run; the report refuses to claim results without one) |
| docs/STUDIES.md, DATA_CATALOG.md, reports/ outputs | missing |
| results/locked_test, models/ | missing (the real freeze and locked scoring belong to the user) |
| docs/build_log/AG8.md | present, incomplete (decisions 1-2 only) |

Files newer than the AG7 snapshot: 125 new smoke rows (117 ok, 8 skipped), smoke predictions and tables, data/features/detector_scores/_smoke, results/kg/_smoke. No W40-W43 fold in any of 733 rows; no stage-0 probe row added; models/ and reports/ had no new file. All consistent with the probe_rows_audit rules.

Full suite at the start: 1183 passed, 9 failed, 1 skipped (hnswlib not installed).
