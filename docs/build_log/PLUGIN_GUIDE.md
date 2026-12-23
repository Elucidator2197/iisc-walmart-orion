# Plug-in guide: how to add an algorithm (direct_v1, 29 Oct 2026)

Company data only. No PC names, serials, user names or ticket numbers appear in this file.

The two designs are the DIRECT architecture (one classifier per issue on the inputs) and the MIXED architecture (detectors, then a fusion classifier). Both end with the knowledge graph (KG). Every part is a plug-in: an algorithm is **one small class and one YAML entry**. A step that compares five algorithms only adds entries; it changes no code of the pipeline.

## 1. The pieces

| piece | file | what it does |
|---|---|---|
| interfaces | `src/ew/algos/base.py` | `Classifier` (`fit(X, y, weights)`, `predict_proba(X)`), `Detector` (`fit(X_family)`, `score(X_family)`), `KGRanker` (`fit(graph, before_date)`, `rank(pc, issue, day, k)`) |
| registry | `src/ew/algos/__init__.py` | `@register(part, name)`, `algos.build(part, name, params, seed)`, `algos.names(part)`, `algos.spec(part, name)` |
| algorithms | `src/ew/algos/<part>/<name>.py` | one class per algorithm; the files of the part are imported automatically |
| settings | `configs/algorithms.yaml` | per part and algorithm: `library`, `fixed` (never searched), `grid` (the search space), `default` (the setting used when an experiment names none) |
| input sets | `configs/input_sets.yaml` | A1, A2, A3, A3r, A3_noNEW, A4, A4_noPRES: lists of frame groups |
| experiment | `configs/experiments/<name>.yaml` | architecture (direct or mixed), input set, alert setup (weekly or daily, window, budget), the algorithm and setting of each part |
| command | `python -m ew.run --experiment <name>` | runs the experiment, writes `results/runs/<run_id>/`, adds one row to `results/runs/index.parquet` and `index.csv` |
| search | `python -m ew.run --search --experiment <name> --part <part> --algo <name> --n-iter 30` | generic random search over the grid with 5-fold-by-week cross-validation on the training weeks (`src/ew/direct/search.py`); the validation weeks are never read |
| report | `python -m ew.direct.report` | the direct_v1 tables from the registered runs |

Changing an algorithm or one parameter needs no code change:

```
python -m ew.run --experiment direct_v1_A3r --algo random_forest
python -m ew.run --experiment direct_v1_A3r --params learning_rate=0.05 max_depth=4
```

`--algo` takes the default setting of that algorithm; `--params key=value ...` is read as YAML (`3` is an integer, `0.1` a float, `null` is none, `sqrt` is text) and overrides one parameter of the chosen setting. The experiment file and the overrides are stored with the run.

## 2. What the pipeline hands to a classifier

`X` is a float matrix of the kept inputs of the input set (raw values, `NaN` = missing), `y` is 0/1 for one issue, `weights` is `None` (the rows are fitted without weights, as in round 1 and round 2; the weights are used by the calibration and the measures; an experiment can set `fit_weights: true`). `predict_proba(X)` returns the probability of the positive class as a 1-D array. The pipeline fits eight classifiers (one per issue) plus five out-of-fold fits per issue (folds of two training weeks each), fits an isotonic regression per issue on the out-of-fold scores (training row weights restore the whole-fleet rate) and applies it to the validation scores. A class does not do calibration, ranking or measures.

Optional: `importance(columns)` returns `{input: importance}` (XGBoost: gain); `resolved_params()` returns every parameter of the fitted library object (stored in the run); `library_versions()` returns the library versions.

## 3. Worked example: LightGBM (written here; not run)

Step 1: one class, `src/ew/algos/classifier/lightgbm.py`.

```python
"""LightGBM, one binary model per issue: median imputer, LGBMClassifier with the class balance of the project (scale_pos_weight = healthy rows / case rows)."""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np
from sklearn.pipeline import Pipeline

from ew.algos import register
from ew.algos.base import Classifier
from ew.algos.classifier import _sk

NOT_LIBRARY = {"balance"}


@register("classifier", "lightgbm")
class LightGBMClassifier(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "LightGBMClassifier":
        from lightgbm import LGBMClassifier
        y = np.asarray(y, int)
        p = {k: v for k, v in self.params.items() if k not in NOT_LIBRARY}
        if self.params.get("balance", "scale_pos_weight") == "scale_pos_weight":
            p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum()))
        self.model = Pipeline([("impute", _sk.imputer()), ("clf", LGBMClassifier(random_state=self.seed, verbose=-1, **p))])
        kw = {} if weights is None else {"clf__sample_weight": np.asarray(weights, float)}
        self.model.fit(np.asarray(X, float), y, **kw)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(X, float))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.model.named_steps["clf"]), "imputer": "median", "seed": self.seed}

    def importance(self, columns: Sequence[str]) -> Dict[str, float]:
        booster = self.model.named_steps["clf"].booster_
        return {c: float(v) for c, v in zip(columns, booster.feature_importance(importance_type="gain"))}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("lightgbm", "sklearn", "numpy")
```

Step 2: one entry in `configs/algorithms.yaml`, under `classifier:`.

```yaml
  lightgbm:
    library: lightgbm
    fixed: {subsample: 0.8, subsample_freq: 1, min_child_weight: 1, n_jobs: -1, balance: scale_pos_weight}
    default: {learning_rate: 0.03, num_leaves: 8, n_estimators: 200}
    grid:
      learning_rate: [0.01, 0.03, 0.05, 0.1]
      num_leaves: [4, 8, 16, 31]
      n_estimators: [100, 200, 400, 800]
      min_child_samples: [10, 20, 50, 100]
      colsample_bytree: [0.3, 0.5, 0.8, 1.0]
      reg_lambda: [0, 1, 5, 10]
```

Step 3: use it. Nothing else changes.

```
python -m ew.run --list                                                    # lightgbm is now listed under classifier
python -m ew.run --experiment direct_v1_A3r --algo lightgbm               # one run, registered in results/runs/index.parquet
python -m ew.run --search --experiment direct_v1_A3r --part classifier --algo lightgbm --n-iter 30
```

The `library` entry is documentation and goes into the run record; the class decides how the library is called. `num_leaves: 8` is the closest LightGBM setting to XGBoost depth 3 (a tree of depth 3 has up to 8 leaves); it is an example, not a tuned value.

## 4. A detector or a KG ranker

Same two steps. A detector is a `Detector` subclass in `src/ew/algos/detector/<name>.py` (`fit(X_family)` on the healthy rows of a family of inputs, `score(X_family)` a higher score = more unusual) and an entry under `detector:`. A KG ranker is a `KGRanker` subclass in `src/ew/algos/kg/<name>.py` and an entry under `kg:`; its `fit(graph, before_date)` must use only what is dated before the alert day. The search runner has adapters for the classifier and the detector; the KG adapter is added with the first KG ranker (it needs the graph).

## 5. What a run leaves behind

`results/runs/<run_id>/`: `config.yaml` (the resolved experiment), `run.json` (parameters of every part, library versions, seed, fit times, frame hash, code version, headline measures), `per_issue.csv` (validation ROC-AUC, average precision, Brier score, fit seconds per issue), `importance.csv` (where the algorithm has importances), `isotonic.json` (the calibration functions), `scores_validation.parquet` and `scores_oof.parquet` (per PC per Saturday: frame keys, labels, weights, raw and calibrated scores).

`results/runs/index.parquet` and `index.csv`, one row per run: `run_id, date, kind (experiment or search), experiment, architecture, input_set, algorithm_json, params_json, alert_setup_json, scaling, seed, status`, then the headline measures (`scorable_tickets/hours`, `top3_tickets/hours`, `top1_tickets/hours`, `right_fix_top3/top1` (empty until a fix model exists), `alerts_1pct_tickets/hours`, `alerts_5pct_tickets/hours`, `median_days_warning_1pct`, `roc_auc_mean`, `average_precision_mean`, `brier_mean`, `brier_fleet_rate_mean`), `fit_seconds`, `n_inputs`, row counts, `frame`, `frame_hash`, `code_version`. Counts and settings only: a dashboard can read this file alone.

## 6. Rules the pipeline keeps

Train W22-W31, validation W32-W36. The test weeks (W37-W41) and the live weeks (W42-W43) are never loaded (the frame loader refuses the test block) and never scored. No freeze, no score-locked. One heavy process at a time; every run prints its estimated time and disk before it starts and stops if free disk falls under 20 GB.
