# Contest report: toy

Metric: `roc_auc`. Rows stored: 207.

## Jobs by scale, stage and status

| scale | stage | status | jobs |
|---|---|---|---|
| dev | 1 | failed | 4 |
| dev | 1 | ok | 24 |
| full | 2 | ok | 44 |
| smoke | 1 | failed | 8 |
| smoke | 1 | ok | 79 |
| smoke | 1 | skipped | 48 |

## Summary by candidate

| scale | candidate | family | tier | status | jobs | mean_score | seconds |
|---|---|---|---|---|---|---|---|
| dev | toy_failing | broken | 1 | failed | 4 |  | 0.0145 |
| dev | toy_lr | linear | 1 | ok | 12 | 0.8082 | 0.1294 |
| dev | toy_rf | forest | 1 | ok | 12 | 0.7528 | 0.719 |
| full | toy_lr | linear | 1 | ok | 36 | 0.8259 | 0.4322 |
| full | toy_rf | forest | 1 | ok | 8 | 0.8197 | 0.5533 |
| smoke | toy_failing | broken | 1 | failed | 8 |  | 0.0269 |
| smoke | toy_lr | linear | 1 | ok | 55 | 0.7786 | 0.5861 |
| smoke | toy_lr | linear | 1 | skipped | 24 |  | 0.0 |
| smoke | toy_rf | forest | 1 | ok | 24 | 0.7692 | 1.4392 |
| smoke | toy_rf | forest | 1 | skipped | 24 |  | 0.0 |

## Dev order next to full order, per family

| family | place | dev_setting | dev_mean | full_setting | full_mean |
|---|---|---|---|---|---|
| forest | 1 | toy_rf {"max_depth": 3, "n_estimators": 20} | 0.7656 | toy_rf {"max_depth": 3, "n_estimators": 20} | 0.8207 |
| forest | 2 | toy_rf {"max_depth": 3, "n_estimators": 10} | 0.7551 | toy_rf {"max_depth": 3, "n_estimators": 10} | 0.8187 |
| forest | 3 | toy_rf {"max_depth": 5, "n_estimators": 10} | 0.7377 |  |  |
| linear | 1 | toy_lr {"C": 10.0, "solver": "lbfgs"} | 0.8084 | toy_lr {"C": 10.0, "solver": "lbfgs"} | 0.8259 |
| linear | 2 | toy_lr {"C": 0.1, "solver": "lbfgs"} | 0.8081 | toy_lr {"C": 1.0, "solver": "lbfgs"} | 0.8259 |
| linear | 3 | toy_lr {"C": 1.0, "solver": "lbfgs"} | 0.8081 | toy_lr {"C": 0.1, "solver": "lbfgs"} | 0.8258 |

## Family verdicts

| family | dev_first | full_first | verdict |
|---|---|---|---|
| forest | toy_rf {"max_depth": 3, "n_estimators": 20} | toy_rf {"max_depth": 3, "n_estimators": 20} | trusted |
| linear | toy_lr {"C": 10.0, "solver": "lbfgs"} | toy_lr {"C": 10.0, "solver": "lbfgs"} | trusted |

## Tier 2 queue

(none)

## Winner

toy_lr {"C": 0.1, "solver": "lbfgs"}: mean roc_auc 0.8258, rule switching_failed_kept_reference (gain=0.000136004, folds_better=2), tie True.
