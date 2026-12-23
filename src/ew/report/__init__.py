"""`make report` (PLAN 12 "Reports", gate G7, AG8): every table and figure is built from the stored result rows of results/ and from nothing else; no number is typed by hand.

The pieces, one file each: cell (a number that carries the rows behind it), table (rows of cells; the CSV and its sidecar), sources (the counted rows, winner files and
saved predictions of one scale), aggregate (means over seeds and folds with their row keys), layers (the winner of every layer and the simple-rule references), the table
builders (tables_layers, tables_selection, tables_studies, tables_decisions), the figure builders (figures_curves, figures_bars, figures_matrix) with figure (the writer),
registry (builder names), manifest (reports/report_manifest.csv), results_md (docs/RESULTS.md), verify (gate G7) and command (`python -m ew report`).
Settings: configs/report.yaml. Only rows of status ok whose code, config and frame hashes are the current ones are counted; a smoke row is never shown.
"""
