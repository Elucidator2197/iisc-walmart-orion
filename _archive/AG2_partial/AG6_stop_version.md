# AG6 build log: stopped at the log-availability check

AG6 (classifiers and explain) stopped early on purpose: decision 2 of the prompt says to stop and write the finding in OPEN_QUESTIONS.md if the share of rows with log data differs by label by more than 2 points in any week. It does (OQ-43).

## Done
- **Decision 1.** `docs/PLAN.md` carries the real raw-text counts (28,426 PCs in all; 25,389 after excluding the pulls chosen by tickets; 24,249 with text on or before the frame cut-off) in the six places that said 16,078 (old copy: `_archive/AG2_partial/PLAN.md.pre_AG6`). Recorded in `docs/DECISIONS.md`.
- **Decision 2.** `src/ew/detectors/log/availability.py` (flags per row, table by week and label, pull diagnosis); setting `detectors.availability_max_gap: 0.02` in `configs/contests/log_detectors.yaml`; `paths.get_log_availability_path()`; `results/eda/log_availability_by_label.csv` written (also allowed in the results guard of `tests/conftest.py`); `docs/build_log/AG6_counts/log_availability_pull_diagnosis.csv`.
- Pieces found while checking (for the next prompt): the 669,597 saved embeddings (`_archive/artifacts/ticket_embeddings.npy`, 384 numbers, float16, rows in the order of `ticket_meta.parquet`) and the all-MiniLM-L6-v2 files (Hugging Face cache) are on this machine; qdrant-client, sentence-transformers, networkx, statsmodels, scipy and shap are installed. Not timed yet.

## Result of the check
22 of 35 weeks exceed the limit. Raw text: about 50 to 55 points more label-1 rows than label-0 rows have text in W36 to W39. Event-ID counts: 0.7 to 4.0 points. Even the pulls not selected by tickets cover case PCs about twice as often as the frame (17.9% against 8.7%). Full reading and options: OQ-43.

## Tests
- `tests/unit/test_log_availability.py` (1): shares, gaps and the 2-point rule on a hand example. Passes.
- The full suite was not re-run in AG6 (nothing it covers changed apart from one path function, one config key and the results guard).

## Not done, and why
Everything else in AG6 (K0, embedding speed, label, fix and issue-type contests, vector database, retrieval, duplicates, knowledge graph, ticket helper and Shapley/alert reasons): stopped by the decision above, not by a failure.

## Open questions
OQ-43 (new). OQ-38 to OQ-42 were not read against AG6 work because AG6 stopped first.

## What the next prompt needs
1. Your answer on OQ-43: which of the options (a) to (d), or another. The AG5 detector and fusion winners depend on it (the no-log flag), so they should not be frozen before.
2. Then AG6 can run as written; the parts that do not use log data (classifiers, vector database, retrieval, duplicates) can also be done first if you say so, with the knowledge graph built without log-template nodes until OQ-43 is settled.
