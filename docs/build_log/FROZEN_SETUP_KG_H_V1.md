# FROZEN_SETUP_KG_H_V1: knowledge-graph line of the frozen design for 22-W (step 21-L, 4 Nov 2026)

New file. `reports/compare_v1/final_setup.json` and the earlier frozen setup are not edited; this line replaces their knowledge-graph line if the owner accepts GraphH.

**Frozen setup line (knowledge graph, fix type and support team):**

> Knowledge graph = GraphH (the compare_v1 graph GraphC with PC, support-team and hardware-model nodes present on an alert day d only when a ticket of the 8 issues was resolved before d; the scored PC, when it has no past ticket, is added at query time with its driver and reading-family links and removed again; 100 drivers, 12 reading families, 41 fix types, ticket links weighted 0.5^(age/90 days)) -> personalised PageRank (restart 0.5, seeds: PC 1, issue 1, two unusual families 1 each, hardware model 3, the PC's own past tickets 5) -> LightGBM LambdaRank on 9 inputs (B1, B2, B3 and PageRank shares and ranks, issue, number of B3 flags; 200 trees, seed 0; fix types 15 leaves / learning rate 0.05 / 20 rows per leaf, team 31 / 0.05 / 50) fitted on training-week queries (W22-W31) whose PageRank inputs come from GraphH. PageRank and ranker settings are those chosen on the training weeks under GraphC; they were not re-tuned.

Evidence and the decision are in `KG_H_V1.md`. Scores of GraphH PageRank and of the refitted ranker for the training and validation queries: `results/kgh_v1/scores/`; code `src/ew/compare_v1/kgh.py`, `kgh_eval.py`, scripts `docs/build_log/KG_H_V1_scripts/`.
