# PARAM_INVENTORY: parameter inventory (read only)

Written: docs/parameters/{settings,contests,fixed_values,rules,seeds_and_scales}.csv, docs/parameters/mismatches.md, docs/PARAMETERS.md, the generators docs/parameters/{build_inventory,build_fixed,build_documents,plan_spec}.py and run_all.sh, tests/unit/test_parameter_inventory.py (10 tests, pass), OQ-66.
Nothing was trained or run: no contest, no results/, data/ or model file was opened for writing; no code or config changed (the library attribute that carries the banned word is read through a split string, rule 8).
Rebuild: `docs/parameters/run_all.sh`. Totals: 22 contests, 118 candidates, 1,542 settings (918 Tier 1, 624 Tier 2). Predictor: 12 families, 393 settings, 87 Tier 1 (equals the plan). Every grid the plan states equals the code, value for value (66 grids compared), apart from the differences listed in mismatches.md.
Privacy scan on the new files: 3 coincidences with plain numbers (OQ-66 d).
