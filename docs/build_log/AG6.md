# AG6 build log: ticket side and knowledge graph (resumed after OQ-43)

AG6 first stopped at the log-availability check (OQ-43). After the user's decisions on OQ-43 it resumed; this is the full record. No full-scale contest was run (decision 3).

## Decisions of the user, in order of work (all in docs/DECISIONS.md before building)
1. The pulls option_a, backfill_extra and oct_extend are not ticket-neutral: PLAN 2.1 and 5.2 and DECISIONS carry the diagnosis (case PCs are 17.9% of the in-frame PCs with text in them against 8.7% of the frame).
2. Served pipeline = whole-fleet sources only. `ab_no_log` and every no-log flag are removed from A+B and fusion (one population, all R1 rows; a missing score is skipped or median-filled); LOGGED and log-template nodes are not built. `tests/unit/test_no_availability_features.py` fails if a served config, code file or feature carries an availability flag.
3. Sequence detectors (Markov, LSTM): own contest `seq_detectors` on the restricted population (`ew/detectors/log/restricted.py`, labelled "restricted population, not served"). The check `results/eda/log_text_restricted_checks.csv` FAILS for every minimum number of text days tried, so they are **not run** (OQ-44).
4. Event-ID counts matched on telemetry coverage (`results/eda/log_counts_matched.csv`): 9 of 35 weeks stay over 2 points, so this is a stop for the counts (OQ-45). Nothing in the AG5 count detectors or in the A+B/fusion configs was changed; no served run happens.
5. Pull logs searched: OQ-46 (the S0 pull plan was built from monitored devices plus ticket hosts).
6. AG6 resumed (below). 7. Everything recorded in DECISIONS.md first.

## Built
- **K0** (`docs/build_log/K0.md`, `AG6_counts/k0_*.csv`): R1 case tickets with a known fix per fold. About 1,760 to 1,870 training tickets, but only 33 to 43 per validation week.
- **Embeddings** (`ew/explain/embed.py`): the 669,597 saved vectors and the local all-MiniLM-L6-v2 files were found (none downloaded); speed and agreement with the saved vectors in `docs/build_log/embedding_speed.md`.
- **Label classifier** (`ew/classifiers/label_data.py`, `label_text.py`, `configs/contests/label_classifier.yaml`): 7 families x TF-IDF grid = 264 runs + 3 embedding settings, ROC-AUC on unseen templates.
- **Fix classifier** (`fix_data.py`, `fix_text.py`, `fix_classifier.yaml`): the reference, text logistic/ridge/SVM, nearest tickets, hybrid (30 settings), macro-F1 with a top-3 floor. **Issue-type contest**: the AG4 one, unchanged.
- **Vector database** (`ew/explain/vector.py`, `vectordb.yaml`, 55 settings), **retrieval** (`retrieval.py`, `retrieval.yaml`), **duplicate groups** (`duplicates.py`, `duplicates.yaml`: 324 Tier 1 + 27 Tier 2).
- **Knowledge graph** (`ew/explain/kg/`: symptoms, factors, patterns, build, provider, context, five fix-method files, contest, blast, run; `kg.yaml`): per-fold graph with 10 relations, GraphML and JSON export, the files of plan 9.9, McNemar decision, blast-radius test.
- **Helper and reasons** (`helper.py`, `shapley.py`, `reasons.py`, `configs/explain.yaml`): Shapley for B and A+B, detectors fired + readings beyond the healthy 80th percentile for A, the ticket helper.
- **Support**: `ew/detectors/log/{availability,text_days,restricted}.py`, `evaluation/significance.mcnemar_exact`, `ew/core/paths` functions, run wiring in `ew/predictor/contests.py` for the six new contests plus `seq_detectors`.

## Tests
- Full suite: 441 passed and 1 failed (the G5 gate still expected 7 log detectors; updated to the 5 served ones, now passes); then one test added (`fold` artifacts of the graph). Files: `test_no_availability_features.py`, `test_log_availability.py` (text days, restricted check, matched counts, restricted provider), `test_ticket_side.py` (label unseen templates, fix classes and floor, Qdrant recall on 1,000 vectors, retrieval metrics, leader clustering, pair measures, templated cut), `test_kg.py` (McNemar, symptoms, patterns, toy-graph fix suggestion, blast radius, K0 counts, schema with every relation, no-leak when later weeks are rewritten, export, engine run, saved files), `test_explain.py` (Shapley additivity and values, A-variant reasons, embedding store, label-only fields, snapshot windows, helper), and the gate `tests/gates/test_g6_ticket_side.py` (all six studies run on the smoke slice through the engine and write rows and predictions: 6 passed).

## Not done, and why
- No full-scale contest (decision 3); so no label, fix, vector, retrieval, duplicate or knowledge-graph result at scale, and no real winner. The smoke runs show the code works, nothing more.
- Sequence detectors not run (OQ-44); counts stay unconfirmed (OQ-45).
- Vector index study cannot separate settings in embedded mode (OQ-48). `issue_type` keeps C = 1 for logistic regression only (AG4 file; the plan lists C 0.1, 1, 10).
- Shapley/reasons and the helper are tested on toy models; they were not run on a real B or A+B model (none is trained yet).
- The `text_classifier` fix method uses a default (ridge, alpha 1) until a fix_classifier winner exists.

## Open questions
OQ-43 to OQ-46 (checks) and OQ-47 to OQ-50 (choices, index study, driver/app availability, graph without templates), all in docs/OPEN_QUESTIONS.md.

## What the next prompt needs
Your decisions on OQ-44 (the sequence detectors), OQ-45 (the counts) and OQ-49 (driver and app data); whether a Qdrant server is available for the index study (OQ-48); then the full-scale runs, one heavy process at a time, started by you: label classifier, fix classifier, retrieval, duplicates, knowledge graph (`ew.explain.kg.run.run_kg`), and the detector/fusion/A+B chain once OQ-45 is settled.
