# Results

Every number below comes from stored result rows of results/. A row counts only when its status is ok and its code, config and frame hashes are the current ones. Failed, skipped, trimmed and stale rows are listed in the table status_counts and never enter a number. Rows of the smoke scale only show that the code runs: they are never shown in a results table. Each table has a sidecar file, reports/tables/<table>.keys.csv, naming the stored rows behind every number (gate G7).

Scale of this report: full.

## Items

| kind | id | thesis | status | rows | numeric_cells | cited_rows |
|---|---|---|---|---|---|---|
| table | edge_winners |  | not built |  |  |  |
| table | status_counts |  | built | 10 | 28 | 86 |
| table | measures_per_layer |  | not built |  |  |  |
| table | dev_to_full |  | not built |  |  |  |
| table | fusion_populations |  | not built |  |  |  |
| table | calibration |  | not built |  |  |  |
| table | list_designs |  | not built |  |  |  |
| table | kg_methods |  | not built |  |  |  |
| table | vector_database |  | built | 2 | 0 | 0 |
| table | duplicate_groups |  | not built |  |  |  |
| table | nab |  | not built |  |  |  |
| table | false_alarms |  | not built |  |  |  |
| table | significance |  | not built |  |  |  |
| table | variants |  | not built |  |  |  |
| table | locked_test |  | not built |  |  |  |
| table | dataset_summary | T43 table 1 | not built |  |  |  |
| table | data_problems | T43 table 2 | built | 7 | 22 | 4 |
| table | feature_list | T43 table 3 | not built |  |  |  |
| table | search_space | T43 table 4 | built | 2 | 8 | 18 |
| table | main_results | T43 table 5 | not built |  |  |  |
| table | backtest | T43 table 6 | not built |  |  |  |
| table | ablation | T43 table 7 | not built |  |  |  |
| table | label_validation | T43 table 8 | not built |  |  |  |
| table | ticket_side | T43 table 9 | not built |  |  |  |
| table | fleet_alerts | T43 table 10 | not built |  |  |  |
| table | runtime_cost | T43 table 11 | built | 2 | 8 | 18 |
| table | week_pair_stability | T43 table 12 | not built |  |  |  |
| figure | linking_funnel | T42 figure 1 | not built |  |  |  |
| figure | feature_construction | T42 figure 2 | not built |  |  |  |
| figure | roc_pr_curves | T42 figure 3 | not built |  |  |  |
| figure | reliability | T42 figure 4 | not built |  |  |  |
| figure | lead_time | T42 figure 5 | not built |  |  |  |
| figure | tiers | T42 figure 6 | not built |  |  |  |
| figure | capacity | T42 figure 7 | not built |  |  |  |
| figure | permutation_importance | T42 figure 8 | not built |  |  |  |
| figure | fusion_methods | T42 figure 9 | not built |  |  |  |
| figure | confusion | T42 figure 10 | not built |  |  |  |
| figure | kg_schema | T42 figure 11 | not built |  |  |  |
| figure | feature_drift | T42 figure 12 | not built |  |  |  |
| figure | learning_curve | T42 figure 13 | not built |  |  |  |
| figure | ablation_bars | T42 figure 14 | not built |  |  |  |
| figure | backtest_lines | T42 figure 15 | not built |  |  |  |

## Winners at the edge of the values tried

`edge_winners`

For every contest and every numeric parameter of the winning setting: the winning value, the smallest and largest value tried (counted rows) and in the grid, and whether the winner sits at an edge. A winner at an edge means the grid may stop too early: extend it and run again (EXTENDED_GRIDS).

Not built: no contest has a winner file that names a setting with a numeric parameter at this scale

## Stored rows by status

`status_counts`

How many stored rows each contest has at this scale, how many count as results, and why the others do not.

| contest | stored | counted | ok | failed | skipped | trimmed | other_hashes |
|---|---|---|---|---|---|---|---|
| gap | 2 | - | 2 | - | - | - | 2 |
| window | 2 | - | 2 | - | - | - | 2 |
| metric_detectors | 20 | - | 20 | - | - | - | 20 |
| log_detectors | 16 | - | 16 | - | - | - | 16 |
| seq_detectors | 4 | - | 4 | - | - | - | 4 |
| fusion | 17 | - | - | 17 | - | - | - |
| predictor | 11 | - | 11 | - | - | - | 11 |
| addons | 1 | - | - | 1 | - | - | - |
| learning_curve | 1 | - | 1 | - | - | - | 1 |
| a_plus_b | 12 | - | 12 | - | - | - | 12 |

Data: [tables/status_counts.csv](../reports/tables/status_counts.csv). Rows behind every number: [tables/status_counts.keys.csv](../reports/tables/status_counts.keys.csv).

## Measures of the winner of every layer

`measures_per_layer`

Mean over the forward folds of the mean over seeds. The simple rules and references are set beside the layers. Half-Space Trees, where it appears, is a project implementation (written in this project, no outside reference).

Not built: no layer or reference has a counted row with any of these measures at this scale

## Dev order next to full order

`dev_to_full`

The dev screen runs every Tier 1 setting on fewer healthy rows; a family whose full-scale first place was not its dev first place is marked not trusted (PLAN 12).

Not built: no contest with a dev scale has counted rows at the dev or the full scale

## Fusion on the population it is scored on

`fusion_populations`

Every fusion setting beside the best single detector on the same rows; a fusion beats the best single detector only with the gain and fold count of its rule.

Not built: the fusion contest has no counted row at this scale

## Calibration methods

`calibration`

Scored on the weeks after the first forward fold, each learned from the earlier weeks' saved predictions. Lower is better for ece, brier and log_loss; slope and intercept are those of a logistic fit of the outcome on the probability.

Not built: the calibration contest has no counted row at this scale

## Weekly and daily list designs

`list_designs`

Designs that differ only in the horizon give the same lists; the contest claims no winner between them.

Not built: the lists contest has no counted row at this scale

## Knowledge graph methods for the fix of a ticket

`kg_methods`

Top-1 and top-3 accuracy of the fix class; the test against the reference is the exact McNemar test of the winner file.

Not built: the knowledge graph contest has no counted row at this scale

## Vector database and ticket retrieval

`vector_database`

The index study runs with the first installed library of the list; with none installed it is not measured and the rows say so.

| part | method | setting | status |
|---|---|---|---|
| index library | hnswlib |  | installed: true; used: true; first library of the list that is installed and has a study branch |
| index library | faiss-cpu |  | installed: false; used: false; not installed |

Data: [tables/vector_database.csv](../reports/tables/vector_database.csv). Rows behind every number: [tables/vector_database.keys.csv](../reports/tables/vector_database.keys.csv).

## Duplicate ticket groups

`duplicate_groups`

The best settings by pair F1; purity is set beside the purity of random groups of the same sizes.

Not built: the duplicates contest has no counted row at this scale

## NAB score of the winner of every layer

`nab`

Numenta Anomaly Benchmark score under the three weight profiles; the weights are labelled verified (otsad GetDetectorScore table), the sigmoid is the package form, the normalisation is recalled and unverified, and the 14-day window is this project's adaptation, not NAB's rule (OQ-27).

Not built: no layer or reference has a counted row with any of these measures at this scale

## False alarms of the winner of every layer

`false_alarms`

False alarms per 1,000 PC-days at three operating points (the top fraction, the best F1 threshold, the weekly list); the rows are weighted to the fleet.

Not built: no layer or reference has a counted row with any of these measures at this scale

## Paired comparisons of the layers

`significance`

ROC-AUC difference of two layers on the same rows, per fold with the DeLong test, and over the folds with the bootstrap interval of the mean gain.

Not built: no pair of layers has saved predictions of both at this scale

## Which variant is served

`variants`

B is served unless A+B passes the add-on rule or A passes the switching rule (PLAN 7.6); the measures beside ROC-AUC never change the rule.

Not built: the variants contest has no winner file and no counted row at this scale

## Locked test and live check

`locked_test`

Each variant scored once on the weeks of the set after the freeze; nothing was chosen on these rows. seen and unseen: the PCs the model had or had not seen in training.

Not built: no locked-test row at scale full: the freeze and score-locked have not run on these results

## Rows and cases of each fold

`dataset_summary`, thesis item T43 table 1

Training and validation rows and cases of each forward fold, as stored with the rows of the direct model.

Not built: the layer Direct model (B) has no counted rows at this scale: no winner.json: the contest has no winner at this scale

## Data problems the checks found

`data_problems`, thesis item T43 table 2

The checks of the log data (AG6 decisions 2 to 4) and the rows the accidental probe left in results/. The leak and data-problem catalogue itself is in docs/reference/.

| check | measure | file | rows | flagged | largest_gap | limit |
|---|---|---|---|---|---|---|
| Log counts and text: share of rows with log data, by label | gap_counts | eda/log_availability_by_label.csv | 70 | 44 | 0.0401 | 0.0200 |
| Log counts and text: share of rows with log data, by label | gap_text | eda/log_availability_by_label.csv | 70 | 44 | 0.5480 | 0.0200 |
| Log counts after matching on telemetry coverage | gap_unmatched | eda/log_counts_matched.csv | 35 | 9 | 0.0401 | 0.0200 |
| Log counts after matching on telemetry coverage | gap_matched | eda/log_counts_matched.csv | 35 | 9 | 0.0278 | 0.0200 |
| Share of window days with text, restricted population | gap_1_minus_0 | eda/log_text_restricted_checks.csv | 198 | 78 | 0.1809 | 0.0200 |
| Rows of the accidental timing probe (OQ-57), by status | status failed | eda/probe_rows_audit.csv | 16 |  |  |  |
| Rows of the accidental timing probe (OQ-57), by status | status ok | eda/probe_rows_audit.csv | 34 |  |  |  |

Data: [tables/data_problems.csv](../reports/tables/data_problems.csv). Rows behind every number: [tables/data_problems.keys.csv](../reports/tables/data_problems.keys.csv).

## The inputs of the direct model

`feature_list`, thesis item T43 table 3

Not built: the list of the inputs is a property of the frame (configs/frame.yaml and data/cases), not a result stored in results/; the report reads results/ only

## Search space of each study

`search_space`, thesis item T43 table 4

Settings and jobs stored for each contest at this scale, by status; trimmed and skipped jobs are rows too.

| contest | candidates | settings | jobs | ok | failed | skipped | trimmed |
|---|---|---|---|---|---|---|---|
| fusion | 9 | 9 | 17 | - | 17 | - | - |
| addons | 1 | 1 | 1 | - | 1 | - | - |

Data: [tables/search_space.csv](../reports/tables/search_space.csv). Rows behind every number: [tables/search_space.keys.csv](../reports/tables/search_space.keys.csv).

## Main results with intervals against simple rules

`main_results`, thesis item T43 table 5

Mean ROC-AUC over the forward folds with the 95 percent interval of the mean (bootstrap of every fold, resampled together), from the saved predictions of one seed.

Not built: no layer or reference has a counted row at this scale

## Backtest: every forward fold

`backtest`, thesis item T43 table 6

One line per layer and forward fold, with the 95 percent interval of the fold's ROC-AUC from the bootstrap of the saved predictions.

Not built: no layer or reference has a counted row at this scale

## Ablation: what each part adds

`ablation`, thesis item T43 table 7

The add-on groups, the score sets of A+B and the input sets of the fusion, each with and without, on the same folds.

Not built: the add-on, A+B and fusion contests have no counted rows at this scale

## Label classifier on unseen ticket templates

`label_validation`, thesis item T43 table 8

The best settings by ROC-AUC on templates the model has not seen (PLAN 8.1).

Not built: the label classifier contest has no counted row at this scale

## Root cause and issue type against the simple rule

`ticket_side`, thesis item T43 table 9

Top-1 and top-3 accuracy of the winner beside the simple rule (the most common class). The exact McNemar test compares the top-1 answers of a method and of the simple rule on the same tickets, where the simple rule's answers are saved; when the winner is the simple rule itself, the best other method is tested against it.

Not built: neither ticket-side contest has a counted winner at this scale

## Fleet-adjusted precision and alerts

`fleet_alerts`, thesis item T43 table 10

Precision in the top share of the fleet (rows weighted to the fleet) and the alerts of the weekly list, per week and per day.

Not built: no layer or reference has counted rows with the tier counts or the fleet precision at this scale

## Time and memory of each study

`runtime_cost`, thesis item T43 table 11

Seconds and peak memory over every stored job of the contest at this scale (the rows of the current code).

| contest | jobs | seconds | seconds_per_job | peak_mb_max |
|---|---|---|---|---|
| fusion | 17 | 1.3146 | 0.0773 | 13527.8000 |
| addons | 1 | 2.9257 | 2.9257 | 9111.9800 |

Data: [tables/runtime_cost.csv](../reports/tables/runtime_cost.csv). Rows behind every number: [tables/runtime_cost.keys.csv](../reports/tables/runtime_cost.keys.csv).

## Stability of the comparison between pairs of weeks

`week_pair_stability`, thesis item T43 table 12

Spearman rank correlation of the settings' ROC-AUC in two forward folds, and whether the two folds agree on the best setting.

Not built: no contest has 3 settings with counted rows in two forward folds at this scale

## Linking funnel

`linking_funnel`, thesis item T42 figure 1

Not built: the counts of the linking steps are saved by the data steps beside data/cases and in reports/eda, outside results/; the report reads results/ only (OQ-58)

## How the inputs are built

`feature_construction`, thesis item T42 figure 2

Not built: a drawing of the window arithmetic; its numbers are settings of configs/frame.yaml, not results, so there is nothing in results/ to build it from

## ROC and precision-recall curves of the layer winners

`roc_pr_curves`, thesis item T42 figure 3

Not built: no layer has saved validation predictions with both classes at this scale

## Reliability before and after calibration

`reliability`, thesis item T42 figure 4

validation rows, not weighted to the fleet (the saved predictions carry no weights)

Not built: the calibration contest has no counted row with saved predictions for the methods named in configs/report.yaml

## Lead time of the alerts

`lead_time`, thesis item T42 figure 5

median and mean days from the alert to the ticket, over the cases alerted at the top-fraction threshold; the days of each case are not saved, only these summaries

Not built: no layer has a lead time stored with its counted rows at this scale

## Precision and alert volume by tier

`tiers`, thesis item T42 figure 6

Not built: no layer has tier counts stored with its counted rows at this scale

## Capacity: what a list of a given size catches

`capacity`, thesis item T42 figure 7

Not built: the lists contest has no counted row at this scale

## Permutation importance of the inputs

`permutation_importance`, thesis item T42 figure 8

Not built: no importance result is stored in results/: the explanation module computes Shapley values for single alerts at serving time, and the add-on contest only ranks columns inside a job

## Fusion methods beside the best single detector

`fusion_methods`, thesis item T42 figure 9

Not built: the fusion contest has no counted row at this scale

## Fix class and issue type: confusion matrices of the winners

`confusion`, thesis item T42 figure 10

Not built: neither ticket-side contest has a counted winner with a stored confusion matrix at this scale

## Knowledge graph schema

`kg_schema`, thesis item T42 figure 11

Not built: no kg/graph_counts.json in results/: the knowledge graph contest has not run at this scale

## Drift of the inputs between weeks

`feature_drift`, thesis item T42 figure 12

Not built: the population stability index needs the input values of every week (the frame and the feature store), which are not stored in results/

## Learning curve

`learning_curve`, thesis item T42 figure 13

Not built: the learning curve contest has no counted row at this scale

## Ablation: gain of each part

`ablation_bars`, thesis item T42 figure 14

Not built: the add-on, A+B and fusion contests have no counted rows at this scale

## Backtest: ROC-AUC of every layer in every forward fold

`backtest_lines`, thesis item T42 figure 15

Not built: no layer or reference has a counted row at this scale

## Rounds

The round design is in docs/PLAN.md section 12. R0 to R2 are screening results, kept and reported but never selected; only R3 and R4 results are winners.

## Between rounds: does a cheaper round rank like the fuller one?

Spearman correlation of the scores of the settings that were run in both rounds.

| contest | from | to | settings in both | Spearman |
|---|---|---|---|---|
| metric_detectors | R3 | R4 | 14 | 1.00 |
| log_detectors | R3 | R4 | 11 | 1.00 |
| predictor | R3 | R4 | 9 | 0.93 |
| a_plus_b | R3 | R4 | 12 | 0.97 |
