# B02 - Code walkthrough: `orion_ew/tuning/`

Every file was read in full before it was described. Line numbers refer to the files as of 2026-10-11.
Severity of review notes: **High** (wrong result or leak possible), **Medium** (fragile, misleading or silent
failure), **Low** (style, duplication, small inefficiency).

## Overview: study order and decisions

The order is the `STUDIES` list in run_tuning.py:module-level `STUDIES` (lines 31-36). `main()` (lines 39-66) first
restores any decision already saved in `outputs/tuning/<key>_results.json` (lines 46-52), then runs each study's
`run(ctx)` in list order (lines 55-60). Study numbers are file prefixes, not run order: onset (9) and profile (10)
run right after the predictor (2), and calibration (8) and significance (11) run before final (6).

```mermaid
flowchart LR
  S1["1 windows"] --> S2["2 predictor"] --> S9["9 onset"] --> S10["10 profile"] --> S3["3 text"]
  S3 --> S4["4 kg"] --> S5["5 fusion"] --> S7["7 root_cause"] --> S8["8 calibration"]
  S8 --> S11["11 significance"] --> S6["6 final"]
  S6 -->|"writes"| T[("artifacts/tuned_params.json")]
  S5 -->|"writes"| FJ[("artifacts/fusion.joblib")]
  S6 -.->|"unless --no-apply"| P["run_pipeline.py --from labels"]
```

| Run order | Module | Results key | `ctx.decisions` key written | Ends up in |
|---|---|---|---|---|
| 1 | orion_ew/tuning/windows.py | `1_windows` | `window` | tuned_params.json `window` |
| 2 | orion_ew/tuning/predictor.py | `2_predictor` | `predictor` | tuned_params.json `predictor` |
| 3 | orion_ew/tuning/onset.py | `9_onset` | `features` (key `onset`) | tuned_params.json `features.onset` |
| 4 | orion_ew/tuning/profile.py | `10_profile` | `features` (key `profile`) | tuned_params.json `features.profile` |
| 5 | orion_ew/tuning/text.py | `3_text` | `text_model` | tuned_params.json `text_model` |
| 6 | orion_ew/tuning/kg.py | `4_kg` | `kg` | tuned_params.json `kg` |
| 7 | orion_ew/tuning/fusion_study.py | `5_fusion` | `fusion` | artifacts/fusion.joblib (written by the study itself) |
| 8 | orion_ew/tuning/root_cause.py | `7_root_cause` | `root_cause` | tuned_params.json `root_cause` |
| 9 | orion_ew/tuning/calibration.py | `8_calibration` | `calibration` | tuned_params.json `calibration` |
| 10 | orion_ew/tuning/significance.py | (none) | (none) | appends tie sections to earlier summaries (see its section) |
| 11 | orion_ew/tuning/final.py | (none) | (none) | writes artifacts/tuned_params.json |

Sources for the "written" column: windows.py:run (line 37), predictor.py:run (line 66), text.py:run (line 61),
kg.py:run (line 136), fusion_study.py:run (lines 150-153), root_cause.py:run (line 288), calibration.py:run
(line 112), final.py:run (lines 56-64). Onset/profile are detailed in their sections.

Current values in artifacts/tuned_params.json (generated `2026-10-10T13:51:44`): window lookback 21 / min_coverage
14; predictor Extra Trees (class_weight balanced, max_depth null, min_samples_leaf 5, n_estimators 400); features
onset false, profile true; text Logistic Regression (C 10, class_weight null, min_df 1, ngram_range [1, 2],
sublinear_tf false); kg cases / symptom_pct 80 / min_support 30 / lift_log_support / k 30; root_cause mode_c
tel_classifier Random Forest prior_blend 0.2 extra_groups [System event log], mode_b text_classifier Text Logistic
Regression C 10 balanced; calibration platt / bootstrap.

**Settings note (checked).** orion_ew/config.py:load_tuned (lines 157-162) reads artifacts/tuned_params.json only
when `ORION_IGNORE_TUNED` is not set; the overrides follow at lines 165-197. The production-only bump to
`STABLE_TREES = 2000` (lines 171-175) is also skipped when the variable is set. run_tuning.py sets
`ORION_IGNORE_TUNED=1` at line 23, before the tuning imports at line 28, and removes it again for the pipeline
re-run (line 65). orion_ew/tuning/common.py does **not** set the variable itself; it only imports config
(line 9). So inside a tuning run every `C.*` value is the code default (e.g. `C.PREDICTOR` = Random Forest with
400 trees, `C.PROFILE` = False, `C.CALIBRATION` = none/cumulative); later studies see earlier choices only through
`ctx.decisions`.

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | run_tuning.py:4-5 | Docstring order (1-2-3-4-5-7-8-6) omits onset, profile and significance, which `STUDIES` (lines 31-36) runs. |
| 2 | Medium | orion_ew/tuning/common.py:9 | The "start from untuned defaults" guarantee lives only in run_tuning.py:23. Other importers (orion_ew/root_cause_eval.py:23, orion_ew/text_eval.py:31) load tuning code with tuned config values. |

### orion_ew/tuning/__init__.py

**Header.** 8 lines (read 1-8, last line reached). Last modified 2026-10-04. Package docstring only. It states the
shared protocol for all studies.

**Where it fits.** Imported by run_tuning.py (line 28) as the package for all 12 study modules. It holds no code.

**Reads / writes.** Nothing.

**Constants and config used.** None.

**Functions and classes.** None. The docstring (lines 1-8) says:
* tuning uses only the training weeks, with blocked-by-week folds;
* the latest week is untouched until the final study and "is never used to pick anything".

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | orion_ew/tuning/__init__.py:5-7 | The promise "never used to pick anything" is a claim. Each later section checks it per study. |

### orion_ew/tuning/common.py

**Header.** 140 lines (read 1-140, last line reached). Last modified 2026-10-10. Shared helpers for all studies:
loading the inputs once, the week-blocked split, small metrics, and the JSON/text report writers.

**Where it fits.** Not a study. run_tuning.py:main builds one `Context` (line 45) and uses `load_json` (line 47).
Every study module imports from it. Outside the package, orion_ew/kg_eval.py, orion_ew/kg_stats.py,
orion_ew/retrieval_eval.py, orion_ew/root_cause_eval.py and orion_ew/text_eval.py import `week_split`.
It calls orion_ew/features.py (`TelemetryStore`, `build_training_set`) and orion_ew/model.py (`target_frame`).

**Reads / writes.**
* Reads `C.INCIDENTS` = artifacts/incidents.parquet and `C.DEVICES` = artifacts/devices.parquet (lines 24-25),
  plus the telemetry behind `F.TelemetryStore()` (line 23).
* Writes `outputs/tuning/<name>_results.json` (`save_json`, lines 72-75) and
  `outputs/tuning/<name>_<kind>.txt` (`Report.write`, lines 135-140). `C.TUNING_OUT` = outputs/tuning
  (orion_ew/config.py line 44).

**Constants and config used.** `C.INCIDENTS`, `C.DEVICES`, `C.LOOKBACK`, `C.MIN_COVERAGE` (defaults 30 and 7,
because `ORION_IGNORE_TUNED` is set), `C.FEATURE_COLS`, `C.PROFILE_COLS`, `C.TUNING_OUT`. Hard-coded: text width
98/100 characters in `Report` (lines 99, 112, 117).

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `quiet(*_a, **_k)` | 14-15 | No-op logger. Passed as `log` to `build_training_set` so it prints nothing. Used by kg.py and significance.py too. |
| `class Context(log=print)` | 18-38 | Holds shared state for one tuning run. `__init__` (lines 21-27) loads the telemetry store, incidents and devices once and creates an empty training-set cache `_train` and `decisions` dict. Side effect: reads parquet files. |
| `Context.training_set(lookback, min_coverage)` | 29-34 | Returns the training set for one window. Built once per `(lookback, min_coverage)` key with `F.build_training_set(..., None, quiet, lookback=..., min_coverage=..., write=False)` and cached in memory. `write=False` means nothing is written to artifacts. No feedback rows (4th argument `None`). |
| `Context.window()` | 36-38 | Returns `(lookback, min_coverage)` from `decisions["window"]`, else the config defaults. Used by every later study. |
| `hw_frame(train)` | 41-42 | Device-health frame: `M.target_frame(train, "hw")[0]`. With `C.OTHER_TICKETS_AS_NEGATIVES = True` this is the whole training set, label column `label_hw` (orion_ew/model.py:target_frame, lines 31-36). |
| `use_profile(ctx)` | 45-46 | True when study 10 put `features.profile = True` in `ctx.decisions`. |
| `model_matrix(df, profile)` | 49-50 | Numpy matrix of `C.FEATURE_COLS`, plus `C.PROFILE_COLS` at the end when `profile` is true. The order matters: orion_ew/estimators.py:with_profile target-encodes the last `len(PROFILE_COLS)` columns. |
| `week_split(df)` | 53-57 | The leak guard. Sorts the unique `week` values and marks the latest week as test. Returns `(dev_mask, test_mask, dev_weeks, test_week)`. |
| `blocked_folds(weeks_arr, dev_weeks)` | 60-63 | One fold per development week: train = every row whose week is not `w`, validate = rows of week `w`. Only windows.py and predictor.py use it. |
| `p_at(y, s, k)` | 66-69 | Precision at top k: mean label of the k highest scores. Returns `None` when fewer than k rows. |
| `save_json(name, obj)` | 72-75 | Writes `outputs/tuning/{name}_results.json` (indent 2, `default=str`). Creates the folder. |
| `load_json(name)` | 78-83 | Reads that file back, or `None` if missing. Used to restore decisions (run_tuning.py:47) and by final.py / significance.py. |
| `fmt(v, f)` | 86-89 | Formats a number; `None`/NaN becomes `-`. Used by `Report.table`. |
| `params_str(p)` | 92-93 | `"k=v, ..."` with the `clf__`/`tfidf__` prefix removed; `(defaults)` when empty. |
| `class Report(title, question, protocol)` | 96-140 | Plain-text report builder. `__init__` (97-104) writes a banner with the time stamp, question and protocol. `add` (106-107) appends a line. `h` (109-112) adds a heading with an underline. `para` (114-122) word-wraps at about 98 characters. `table` (124-133) prints fixed-width columns and cuts long cells with `..`. `write` (135-140) saves `outputs/tuning/{name}_{kind}.txt` and returns the path. |

**Verbatim excerpt - the split and the folds (lines 53-63).**

```python
def week_split(df):
    """(dev_mask, test_mask, dev_weeks, test_week): the latest week is held out untouched."""
    weeks = sorted(df["week"].unique())
    test = (df["week"] == weeks[-1]).to_numpy()
    return ~test, test, weeks[:-1], weeks[-1]


def blocked_folds(weeks_arr, dev_weeks):
    """Each development week is held out once and predicted by a model trained on the others."""
    idx = np.arange(len(weeks_arr))
    return [(idx[weeks_arr != w], idx[weeks_arr == w]) for w in dev_weeks]
```

Week strings are built as `YYYY-Www` with a zero-padded week (orion_ew/features.py:build_training_set,
lines 220-221), so the string sort is in time order. In the 10 Oct run the development weeks were 2026-W35 and
2026-W36 and the untouched week was 2026-W37 (copied from outputs/tuning/2_predictor_summary.txt, PROTOCOL line).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/common.py:60-63 | `blocked_folds` is safe only if `weeks_arr` already excludes the test week: the train side is "every week except `w`". Both callers pass dev-only rows (windows.py line 23, predictor.py line 22), so no leak today, but the function does not check it. |
| 2 | Medium | orion_ew/tuning/common.py:53-57 | Two development weeks give two folds. Every CV mean in studies 1-2 rests on two numbers. The predictor summary says this itself (predictor.py lines 109-110). |
| 3 | Low | orion_ew/tuning/common.py:66-69 | `np.argsort(-s)` uses the default (unstable) sort, so ties at the k-th place are broken arbitrarily. Tree models give many tied scores. |
| 4 | Low | orion_ew/tuning/common.py:29-34 | The training-set cache holds every window built in study 1 (8 frames) in memory for the whole run. |
| 5 | Low | orion_ew/tuning/common.py:53 | `week_split` ignores `source` (feedback rows). orion_ew/model.py:time_split (lines 39-44) excludes feedback when choosing the test week. Not a problem here because `training_set` passes no feedback. |

### orion_ew/tuning/windows.py

**Header.** 59 lines (read 1-59, last line reached). Last modified 2026-10-04. Study 1: picks how many days of
telemetry history a window uses (lookback) and how many days of data a device needs to be kept (min coverage).

**Where it fits.** Study 1, first in run order. Called by run_tuning.py:main (line 59) as `windows.run(ctx)`.
It calls `ctx.training_set`, `hw_frame`, `week_split`, `blocked_folds`, `save_json`, `Report` (common.py) and
`E.build_predictor()` (orion_ew/estimators.py lines 157-162). Every later study reads its choice through
`ctx.window()`.

**Reads / writes.**
* Reads the cached training sets built by `Context.training_set` (no file written by that step).
* Writes outputs/tuning/1_windows_summary.txt (line 57) and outputs/tuning/1_windows_results.json (line 58,
  keys `rows` and `decision`). Sets `ctx.decisions["window"]` (line 37). final.py later copies it into
  artifacts/tuned_params.json.

**Constants and config used.**

| Item | Value in code | Where |
|---|---|---|
| Lookback grid | `LOOKBACKS = [14, 21, 30]` | line 9 (hard-coded, not in config) |
| Min-coverage grid | `MIN_COVERAGES = [3, 7, 14]` | line 10 (hard-coded, not in config) |
| Validity rule | skip when `mc > lb - C.GAP` (`C.GAP = 3`) - drops 14d/14d | line 19 |
| Model | `E.build_predictor()` with no config, so `C.PREDICTOR` default: Random Forest, 400 trees, max_depth 20, max_features sqrt, min_samples_leaf 5, class_weight balanced; `random_state = 42` | line 26; orion_ew/config.py lines 148-150; orion_ew/estimators.py line 51 |
| Features | `C.FEATURE_COLS` only (no profile, no onset) | line 24 |
| Folds | `blocked_folds` over the development weeks (latest week dropped by `week_split`) | lines 22-25 |
| Primary metric | mean ROC-AUC over folds; AP also recorded | lines 27-31, 35-36 |
| Adoption rule | highest mean CV AUC wins, no margin, no tie rule | lines 35-37 |
| Baseline | hard-coded 30d / 7d row | line 38 |

**Functions and classes.**

`run(ctx)` (lines 14-59). Loops over the 9 lookback x coverage pairs and skips the invalid one, leaving 8. For each
pair it builds the device-health frame, keeps only development rows, and fits the default predictor once per
development week (train on the other weeks, score the held-out week). It stores mean/std CV AUC, mean CV AP, the
device and positive counts and the per-fold AUCs. Rows are sorted by CV AUC; the top row becomes
`ctx.decisions["window"]`. It writes the summary (leaderboard + decision vs the 30d/7d baseline) and the JSON, and
returns the decision. Randomness: the forest seed is fixed (42). No file outside outputs/tuning/ is touched.

**Verbatim excerpt - fold loop and selection (lines 16-38).**

```python
    rows = []
    for lb in LOOKBACKS:
        for mc in MIN_COVERAGES:
            if mc > lb - C.GAP:
                continue
            df = hw_frame(ctx.training_set(lb, mc))
            dev, _, dev_weeks, _ = week_split(df)
            d = df[dev].reset_index(drop=True)
            x, y, wk = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy(), d["week"].to_numpy()
            aucs, aps = [], []
            for tr, va in blocked_folds(wk, dev_weeks):
                s = E.build_predictor().fit(x[tr], y[tr]).predict_proba(x[va])[:, 1]
                aucs.append(roc_auc_score(y[va], s))
                aps.append(average_precision_score(y[va], s))
            rows.append({"lookback": lb, "min_coverage": mc, "devices": int(len(d)), "positives": int(y.sum()),
                         "cv_auc": float(np.mean(aucs)), "cv_auc_std": float(np.std(aucs)),
                         "cv_ap": float(np.mean(aps)), "fold_aucs": [float(a) for a in aucs]})
            ctx.log(f"    lookback {lb:>2}d, min coverage {mc:>2}d -> CV AUC {rows[-1]['cv_auc']:.4f}")

    rows.sort(key=lambda r: -r["cv_auc"])
    best = rows[0]
    ctx.decisions["window"] = {"lookback": best["lookback"], "min_coverage": best["min_coverage"]}
    baseline = next(r for r in rows if r["lookback"] == 30 and r["min_coverage"] == 7)
```

Leak guard: the test week is removed before any fit (line 22-23). The untouched week is never scored here.

**Results (copied).** outputs/tuning/1_windows_results.json `decision` = `{"lookback": 21, "min_coverage": 14}`,
8 rows. outputs/tuning/1_windows_summary.txt: chosen 21d / 14d, CV AUC 0.6401; previous 30d / 7d 0.6252
(+0.0148). Winner devices 8,522, positives 615. The summary also lists four options statistically tied with the
winner (21d/3d, 21d/7d, 14d/7d, 14d/3d); that block is not written by this file (see significance.py).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/windows.py:21-31 | Each window has a different device set (8,522 to 9,028 devices in the summary). CV AUC is compared across different populations; a stricter coverage rule can raise AUC by dropping hard devices. The T16 block in the summary re-scores "on the devices every window keeps", which shows the winner tied with 4 others. |
| 2 | Medium | orion_ew/tuning/windows.py:26 | The window is chosen with the default Random Forest; study 2 then picks Extra Trees on that window. No joint check of window x model (greedy, one factor at a time). |
| 3 | Low | orion_ew/tuning/windows.py:9-10, 38 | Grids and the 30/7 baseline are hard-coded. If the grid ever drops 30/7, `next(...)` raises `StopIteration`. |
| 4 | Low | orion_ew/tuning/windows.py:15 | Log text says `[tune 1/6]`; there are 11 studies now. |
| 5 | Low | orion_ew/tuning/windows.py:35-37 | Highest mean AUC wins with no margin. Winner 0.6401 vs runner-up 0.6377 (summary), well inside the 2-fold spread. |

### orion_ew/tuning/predictor.py

**Header.** 128 lines (read 1-128, last line reached). Last modified 2026-10-10. Study 2: exhaustive grid search
over every predictor family in orion_ew/estimators.py, ranked by week-blocked CV ROC-AUC on the development weeks.

**Where it fits.** Study 2, second in run order. Called by run_tuning.py:main (line 59). Uses the window from
study 1 (`ctx.window()`, line 18). Calls `GridSearchCV` (scikit-learn), `E.predictor_pipeline`, `E.build_predictor`,
`E.clean`, and common.py helpers. Its decision is used by onset, profile, calibration, significance and final.

**Reads / writes.**
* Writes outputs/tuning/2_predictor_summary.txt (line 111), outputs/tuning/2_predictor_detailed.txt (line 125),
  outputs/tuning/2_predictor_results.json (lines 126-127; keys `families`, `decision`, `dev_weeks`, `test_week`,
  `t25`). Sets `ctx.decisions["predictor"]` (line 66).

**Constants and config used.**

The search space is `E.PREDICTOR_FAMILIES` (orion_ew/estimators.py lines 29-64, plus optional LightGBM/XGBoost at
lines 67-86). Every value:

| Family | Grid (every value) | Combos |
|---|---|---|
| Baseline (most frequent) | none (`DummyClassifier(strategy="prior")`) | 1 |
| Gaussian NB | var_smoothing [1e-9, 1e-8, 1e-7, 1e-6] | 4 |
| Logistic Regression (liblinear) | C [0.03, 0.1, 0.3, 1, 3, 10, 30, 100] x penalty [l1, l2] x class_weight [balanced, None] | 32 |
| Linear SVM | C [same 8] x class_weight [balanced, None] | 16 |
| SGD | loss [log_loss, hinge, modified_huber] x alpha [1e-5, 1e-4, 1e-3, 1e-2] x penalty [l2, l1, elasticnet] x class_weight [balanced, None] | 72 |
| K-Nearest Neighbors | n_neighbors [5, 15, 25, 45] x weights [uniform, distance] x metric [euclidean, manhattan] | 16 |
| Decision Tree | max_depth [5, 10, 20, None] x min_samples_leaf [1, 5, 20] x criterion [gini, entropy] x class_weight [balanced, None] | 48 |
| Random Forest | n_estimators [200, 400] x max_depth [10, 20, None] x min_samples_leaf [1, 5] x max_features [sqrt, 0.3] x class_weight [balanced, balanced_subsample] | 48 |
| Extra Trees | n_estimators [200, 400] x max_depth [10, 20, None] x min_samples_leaf [1, 5] x class_weight [balanced, balanced_subsample] | 24 |
| Hist Gradient Boosting | learning_rate [0.03, 0.1, 0.3] x max_iter [200, 400] x max_depth [None, 6, 12] x l2_regularization [0.0, 1.0] | 36 |
| LightGBM (only if installed) | learning_rate [0.03, 0.1] x n_estimators [200, 400] x num_leaves [15, 31, 63] x min_child_samples [20, 50] x class_weight [balanced, None] | 48 |
| XGBoost (only if installed) | learning_rate [0.03, 0.1] x n_estimators [200, 400] x max_depth [3, 6, 9] x min_child_weight [1, 5] x subsample [0.8, 1.0] | 48 |

Built-in total 297, which matches "10 algorithm families, 297 hyperparameter combinations" in
outputs/tuning/2_predictor_summary.txt. LightGBM and XGBoost were "not installed" in that run
(2_predictor_results.json `t25`). All seeded estimators use `random_state = C.RANDOM_STATE = 42`.

| Item | Value | Where |
|---|---|---|
| Features | `C.FEATURE_COLS` only (no profile columns, no onset) | lines 22-23 |
| Folds | `blocked_folds` on development weeks; `GridSearchCV(cv=folds, n_jobs=-1, refit=False)` | lines 24, 29-30 |
| Primary metric | `mean_test_auc` (ROC-AUC); AP recorded | lines 30, 35-37 |
| Selection | family winner = highest CV AUC (NaN treated as -1); champion = best non-optional family | lines 38, 50-51 |
| Adoption rule (optional libraries) | adopt only if the library's best combo beats the champion by >= 0.02 AUC on **every** development fold | lines 52-65 (0.02 hard-coded, line 59) |
| Untouched week | each family winner is refit on all dev rows and scored on the test week: reported only | lines 40-46 |

**Functions and classes.**

`run(ctx)` (lines 15-128). Builds the device-health frame for the chosen window and splits it into development
rows and the untouched week. For each family it runs a full grid search with the week folds and AUC/AP scoring,
then sorts every combination by CV AUC. It refits each family's best combination on all development rows and
scores the untouched week (AUC, AP, P@25) for the report. It then picks the champion among built-in families,
checks the optional boosting libraries against the 0.02-per-fold rule, and stores the decision. It looks up the
previous product setting (`C.PREDICTOR`, the untuned default) inside the Random Forest grid to show the gain.
Finally it writes the summary, the detailed per-combination file and the JSON. Side effects: CPU-heavy
(`n_jobs=-1`); seeds fixed.

**Verbatim excerpt - grid search and the untouched-week report (lines 24-46).**

```python
    folds = blocked_folds(d["week"].to_numpy(), dev_weeks)

    families = {}
    for name, (_, _, grid, why) in E.PREDICTOR_FAMILIES.items():
        t0 = time.time()
        gs = GridSearchCV(E.predictor_pipeline(name), grid or {}, cv=folds, n_jobs=-1, refit=False,
                          scoring={"auc": "roc_auc", "ap": "average_precision"}, error_score=np.nan)
        gs.fit(x, y)
        cv = gs.cv_results_
        combos = []
        for i, p in enumerate(cv["params"]):
            combos.append({"params": E.clean(p), "cv_auc": float(cv["mean_test_auc"][i]),
                           "cv_auc_std": float(cv["std_test_auc"][i]), "cv_ap": float(cv["mean_test_ap"][i]),
                           "fold_aucs": [float(cv[f"split{k}_test_auc"][i]) for k in range(len(folds))]})
        combos.sort(key=lambda c: -np.nan_to_num(c["cv_auc"], nan=-1))
        best = combos[0]
        # Untouched-week score of each family's CV winner - reported, never used for selection.
        model = E.build_predictor({"algorithm": name, "params": best["params"]}).fit(x, y)
        s = model.predict_proba(xt)[:, 1]
        families[name] = {"why": why, "combinations": len(combos), "best_params": best["params"],
                          "cv_auc": best["cv_auc"], "cv_auc_std": best["cv_auc_std"], "cv_ap": best["cv_ap"],
                          "test_auc": float(roc_auc_score(yt, s)), "test_ap": float(average_precision_score(yt, s)),
                          "test_p25": p_at(yt, s, 25), "seconds": round(time.time() - t0, 1), "all_combos": combos}
```

**Verbatim excerpt - selection and adoption rule (lines 50-66).**

```python
    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = next((n, f) for n, f in ranked if n not in E.OPTIONAL_FAMILIES)
    # Ground rule 2: a library family replaces the champion only with >= +0.02 CV AUC on EVERY selection week.
    t25 = []
    for n in E.OPTIONAL_FAMILIES:
        if n not in families:
            t25.append({"name": n, "status": f"not installed (pip install {E.MISSING_FAMILIES[n]})"})
            continue
        gains = [a - b for a, b in zip(families[n]["all_combos"][0]["fold_aucs"], champ["all_combos"][0]["fold_aucs"])]
        adopt = bool(gains) and all(g >= 0.02 for g in gains)
        t25.append({"name": n, "status": "adopted" if adopt else "not adopted", "gains": gains,
                    "cv_auc": families[n]["cv_auc"], "test_auc": families[n]["test_auc"]})
    adopted = [r for r in t25 if r["status"] == "adopted"]
    if adopted:
        champ_name = max(adopted, key=lambda r: r["cv_auc"])["name"]
        champ = families[champ_name]
    ctx.decisions["predictor"] = {"algorithm": champ_name, "params": champ["best_params"]}
```

Leak guard: selection uses `cv` results on development rows only. The test-week numbers (`test_auc`, `test_ap`,
`test_p25`) are computed but never enter `ranked`, `champ` or `adopt`.

**Results (copied).** 2_predictor_results.json `decision` = Extra Trees, `clf__class_weight` balanced,
`clf__max_depth` None, `clf__min_samples_leaf` 5, `clf__n_estimators` 400; `dev_weeks` [2026-W35, 2026-W36];
`test_week` 2026-W37. 2_predictor_summary.txt: CV AUC 0.6537, untouched-week AUC 0.6835; previous Random Forest
setting CV AUC 0.6401 (+0.0136); 8,522 development devices / 615 positives; 4,197 test devices / 334 positives.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/predictor.py:22-23 | Tuned on `C.FEATURE_COLS` without profile columns. Study 10 later adopts profile features (tuned_params.json `features.profile: true`), so production runs Extra Trees settings that were never searched with the profile columns. |
| 2 | Medium | orion_ew/tuning/predictor.py:38 and orion_ew/estimators.py:56-59 | Extra Trees uses `bootstrap=False` by default, so `balanced` and `balanced_subsample` are the same model. Half of the 24 ET cells are duplicates; the summary's T16 block shows the winner exactly tied (0.6537, diff +0.0000) with its `balanced_subsample` twin. The stable sort picks `balanced` by grid order. |
| 3 | Low | orion_ew/tuning/predictor.py:59 | The +0.02 adoption margin is hard-coded, not in config. |
| 4 | Low | orion_ew/tuning/predictor.py:58 | The adoption check compares only the single best combo of each family per fold; with two folds this is two numbers. |
| 5 | Low | orion_ew/tuning/predictor.py:16 | Log text `[tune 2/6]` is stale (11 studies). |
| 6 | Low | orion_ew/tuning/predictor.py:40-41 | Every family winner is refit and scored on the test week (10 extra fits). Harmless for selection, but the test week is looked at many times across studies; it is "reported only", not truly untouched. |
| 7 | Low | orion_ew/estimators.py:52 | `n_estimators` grid tops at 400. Production bumps trees to 2000 (orion_ew/config.py lines 171-175), a value never in the grid; config comments say this only averages away noise. |

### orion_ew/tuning/text.py

**Header.** 105 lines (read 1-105, last line reached). Last modified 2026-10-04. Study 3: picks the Signal A text
model (ticket words -> hardware fix or not) from 7 algorithm families x a TF-IDF grid, with folds that hold out
whole ticket templates.

**Where it fits.** Study 3, fifth in run order (after onset and profile). Called by run_tuning.py:main (line 59).
Calls `L.text_dataset` (orion_ew/labels.py lines 164-168), `E.text_pipeline`, `E.build_text`, `E.clean`,
scikit-learn `GroupShuffleSplit`, `GroupKFold`, `GridSearchCV`, `train_test_split`. Its decision is copied into
artifacts/tuned_params.json `text_model` by final.py; orion_ew/labels.py:train_text_model then uses it via
`C.TEXT_MODEL_CFG` in the pipeline.

**Reads / writes.**
* Reads `ctx.inc` (artifacts/incidents.parquet, loaded by `Context`).
* Writes outputs/tuning/3_text_summary.txt (line 91), outputs/tuning/3_text_detailed.txt (line 102),
  outputs/tuning/3_text_results.json (lines 103-104; keys `families`, `decision`, `random_split_auc`,
  `n_templates`). Sets `ctx.decisions["text_model"]` (line 61).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Tuning sample | `TUNE_SAMPLE = 15000` tickets drawn from the 80% train part | line 20, 28-29 |
| CV folds | `FOLDS = 3`, `GroupKFold` by ticket template | lines 21, 31 |
| Final test | `GroupShuffleSplit(test_size=0.2, random_state=42)` by template | line 27 |
| Random-split check | `train_test_split(test_size=0.2, stratify=y, random_state=42)` | line 58 |
| TF-IDF grid | ngram_range [(1, 1), (1, 2)] x min_df [1, 3] x sublinear_tf [True, False]; `max_features=50000` fixed | orion_ew/estimators.py lines 88, 145 |
| Logistic Regression | C [0.3, 1, 3, 10, 30] x class_weight [None, balanced] -> 80 with TF-IDF | estimators.py lines 91-92 |
| Linear SVM | C [0.1, 0.3, 1, 3] -> 32 | line 94 |
| SGD | loss [log_loss, modified_huber] x alpha [1e-5, 1e-4, 1e-3] -> 48 | lines 96-97 |
| Multinomial NB | alpha [0.01, 0.1, 0.3, 1.0] -> 32 | line 99 |
| Complement NB | alpha [0.1, 0.3, 1.0] -> 24 | line 100 |
| Ridge | alpha [0.3, 1.0, 3.0] -> 24 | line 101 |
| Passive Aggressive | C [0.01, 0.03, 0.1] -> 24 | lines 102-103 |
| Primary metric | mean CV ROC-AUC (`roc_auc`); macro-F1 recorded | lines 37, 41-42 |
| Selection rule | highest CV AUC per family, then highest across families; no margin | lines 42, 55-56 |
| Held-out F1 threshold | 0.5 (hard-coded) | line 50 |

Total 264 combinations; 3_text_results.json families sum to 264, matching "best of 264 combinations" in
outputs/tuning/0_TUNING_SUMMARY.txt. Seeds: `C.RANDOM_STATE = 42` for both splits and the sample
(`np.random.default_rng(42)`, line 28).

**Functions and classes.**

`run(ctx)` (lines 24-105). Builds the labelled ticket set (`resolution` mapped to hardware fix 1 / software fix 0;
text = short description + description; group = ticket template). Holds out 20% of templates as the final test,
samples 15,000 training tickets, and makes 3 template-grouped folds. For each of the 7 families it grid-searches
TF-IDF + model settings, keeps the best by CV AUC, refits it on the full 80% train part and scores the held-out
templates (AUC and macro-F1 at 0.5) for the report. The overall champion is the family with the highest CV AUC.
It then fits the champion on a plain random 80/20 split to show the "memorisation gap". Writes summary, detailed
and JSON files.

**Verbatim excerpt - splits and selection (lines 26-31, 55-61).**

```python
    _, x, y, groups = L.text_dataset(ctx.inc)
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    rng = np.random.default_rng(C.RANDOM_STATE)
    tune = rng.choice(tr, size=min(TUNE_SAMPLE, len(tr)), replace=False)
    xs, ys, gs_ = x[tune], y[tune], groups[tune]
    folds = list(GroupKFold(n_splits=FOLDS).split(xs, ys, gs_))
...
    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = ranked[0]
    cfg = {"algorithm": champ_name, "params": champ["best_params"]}
    xr_tr, xr_te, yr_tr, yr_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    rs = E.build_text(cfg).fit(xr_tr, yr_tr).predict_proba(xr_te)[:, 1]
    random_auc = float(roc_auc_score(yr_te, rs))
    ctx.decisions["text_model"] = cfg
```

Leak guard: the held-out templates (`te`) are scored but never used to rank. There is **no week split**: the
ticket pool is every labelled incident, so tickets from the locked week are inside the tuning sample.

**Results (copied).** 3_text_results.json `decision` = Logistic Regression, `clf__C` 10, `clf__class_weight` None,
`tfidf__min_df` 1, `tfidf__ngram_range` [1, 2], `tfidf__sublinear_tf` False; `random_split_auc`
0.9888304793343223; `n_templates` 28211. 3_text_summary.txt: 84,323 labelled tickets; CV AUC 0.9800; held-out
(unseen templates) AUC 0.9871; random split 0.9888.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/text.py:26-31 | No time split. Tickets of the locked week (and later) are in the tuning pool, which breaks the package rule "latest week untouched" (orion_ew/tuning/__init__.py:5-7). Matters if the text score feeds a locked-week number (fusion, final). |
| 2 | Medium | orion_ew/tuning/text.py:26 vs orion_ew/labels.py:152-161, 183 | Study 3 groups by `ticket_template`; the pipeline's headline metric is `strict_template_auc` (`strict_template`). The tuning objective and the reported headline use different template definitions. |
| 3 | Low | orion_ew/tuning/text.py:70 | Report text hard-codes "The previous 0.99 AUC came from a random split" - a stale number in code, not computed. |
| 4 | Low | orion_ew/tuning/text.py:55-56 | Highest CV AUC wins with no margin; the summary T16 block shows the top text configs within 0.0004 AUC (tied). |
| 5 | Low | orion_ew/tuning/text.py:25 | Log text `[tune 3/6]` is stale. |
| 6 | Low | orion_ew/tuning/text.py:58-60 | The random-split AUC is computed on one split only; "memorisation gap" 0.9888 vs 0.9871 is a single draw. |

### orion_ew/tuning/kg.py

**Header.** 180 lines (read 1-180, last line reached). Last modified 2026-10-04. Study 4: picks the Knowledge Graph
settings (symptom threshold, pattern support, pattern scoring, or the case-based method with k neighbours) by how
often the KG names the right issue type and the right fix.

**Where it fits.** Study 4, sixth in run order. Called by run_tuning.py:main (line 59). Uses the window from study 1.
Calls `F.feature_quantiles` (orion_ew/features.py), `G.symptoms_frame`, `G.symptom_lists`, `G.mine_patterns`,
`G.Explainer` (orion_ew/graph.py lines 209-262), and common.py helpers. final.py copies the decision into
artifacts/tuned_params.json `kg`; config.py lines 178-183 then set `C.SYMPTOM_PCT`, `C.MIN_PATTERN_SUPPORT`,
`C.KG_METHOD`, `C.PATTERN_SCORING`, `C.KG_K`.

**Reads / writes.**
* Reads the cached training set for the chosen window (all rows, not only `hw_frame`).
* Writes outputs/tuning/4_kg_summary.txt (line 178) and outputs/tuning/4_kg_results.json (line 179; keys `rows`,
  `baseline`, `dev_baseline`, `decision`). Sets `ctx.decisions["kg"]` (lines 136-139).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Symptom threshold | `PCTS = [80, 90, 95]` (percentile of healthy fleet) | line 19 |
| Pattern min support | `SUPPORTS = [15, 30, 60]` | line 20 |
| Pattern scoring | `SCORINGS = ["lift", "lift_log_support", "wilson"]` | line 21 |
| Case method k | `KS = [5, 15, 30]` | line 22 |
| Settings | per threshold: 3 supports x 3 scorings (pattern) + 3 k (cases, support fixed 30) = 12; x 3 thresholds = 36 | `settings()` lines 52-58 |
| Folds | one fold per development week: mine on the other development week, judge on this one | lines 113-118 |
| Primary metric | `dev_combined` = mean of issue "useful accuracy" and fix "useful accuracy" (abstain = wrong); tie-break `dev_kg_auc` | lines 84, 134 |
| Adoption rule | top row wins; **no** requirement to beat the majority baseline | lines 134-139 |
| Previous setting | hard-coded pattern / p90 / support 30 / lift_log_support | lines 140-141 |
| Features | `C.FEATURE_COLS` | lines 67-69 |
| Pattern `k` | `best["k"] or C.KG_K` (untuned default 15) for pattern winners | line 139 |

No randomness in this study.

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `evaluate(ex, test, test_syms, rank_frame, rank_syms)` | 25-50 | For each device-health row of `test`, asks the explainer for likely issue and likely fix and counts coverage (answer not "Unknown") and correct answers. Fix is scored only when the true resolution is known (`G.UNKNOWN`). Then scores every row of `rank_frame` by the best pattern's `rate_hw` (0 if none) and computes the KG-only ROC-AUC. Returns coverage, accuracy, "useful" (correct / all) and `kg_auc`. Pure function. |
| `settings()` | 52-58 | Generator of the 36 settings dicts (`method`, `symptom_pct`, `min_support`, `scoring`, `k`). |
| `score_split(train, tst, combos)` | 61-86 | Mines on `train` and evaluates every setting on `tst`. Symptom quantiles come from `train` rows with `label_any == 0` (line 63). For each threshold it builds symptom lists for train, test and the rank frame, builds the past-case table from the `train` incident rows, mines patterns once per support value (cached in `mined`), builds an `Explainer` per setting and calls `evaluate`. Adds `patterns`, `avg_symptoms`, `combined`. |
| `key(s)` | 89-90 | String key `method|pct|support|scoring|k`. |
| `baselines(train, tst)` | 93-102 | Majority issue type and majority known fix among `train` device-health rows; returns how often they are right on `tst`. |
| `run(ctx)` | 104-180 | Splits the training set by week; runs `score_split` and `baselines` on each development fold; then mines on all development weeks and scores the untouched week once (report only). Averages the fold metrics per setting, sorts by `(-dev_combined, -dev_kg_auc)`, stores the top row as the decision, writes the leaderboard (dev and test columns), the baselines, the decision paragraph and an "HONEST NOTE" when the winner does not beat the majority issue on the test week. |

**Verbatim excerpt - folds, report-only test, selection (lines 106-135).**

```python
    lb, mc = ctx.window()
    full = ctx.training_set(lb, mc)
    dev, test, dev_weeks, test_week = week_split(full)
    d = full[dev].reset_index(drop=True)
    combos = list(settings())

    # Selection: blocked folds over the development weeks (mine on one week, judge on the other).
    fold_scores, fold_base = [], []
    for w in dev_weeks:
        tr, va = d[d["week"] != w].reset_index(drop=True), d[d["week"] == w].reset_index(drop=True)
        fold_scores.append(score_split(tr, va, combos))
        fold_base.append(baselines(tr, va))
    # Report only: mine on all development weeks, evaluate once on the untouched week.
    tst = full[test].reset_index(drop=True)
    final_scores = score_split(d, tst, combos)
    baseline = baselines(d, tst)
    dev_base = {m: float(np.mean([b[m] for b in fold_base])) for m in ("issue_useful", "fix_useful")}

    rows = []
    for s in combos:
        k_ = key(s)
        dev_m = {m: float(np.mean([f[k_][m] for f in fold_scores]))
                 for m in ("issue_useful", "fix_useful", "issue_coverage", "combined", "kg_auc")}
        t = final_scores[k_]
        rows.append({**s, "patterns": t["patterns"], "avg_symptoms": t["avg_symptoms"],
                     "dev_issue": dev_m["issue_useful"], "dev_fix": dev_m["fix_useful"], "dev_combined": dev_m["combined"],
                     "dev_kg_auc": dev_m["kg_auc"], "issue_useful": t["issue_useful"], "issue_coverage": t["issue_coverage"],
                     "fix_useful": t["fix_useful"], "combined": t["combined"], "kg_auc": t["kg_auc"]})
    rows.sort(key=lambda r: (-r["dev_combined"], -r["dev_kg_auc"]))
    best = rows[0]
```

Leak guard: quantiles, patterns and past cases come only from the fold's training week (lines 63-80). Test-week
columns are in `rows` but the sort key uses only `dev_*` fields.

**Results (copied).** 4_kg_results.json `decision` = `{"method": "cases", "symptom_pct": 80, "min_support": 30,
"scoring": "lift_log_support", "k": 30}`. Winner row: `dev_issue` 0.5392433653303219, `dev_fix`
0.3284188034188034, `dev_combined` 0.43383108437456264, untouched `issue_useful` 0.5119760479041916,
`fix_useful` 0.3867924528301887. `dev_baseline`: issue 0.568746470920384, fix 0.41959706959706955. Untouched
`baseline`: issue 0.5479041916167665 ("Hardware Fault"), fix 0.19811320754716982, `n_hw` 334.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/tuning/kg.py:134-139 | No adoption rule against the baseline. The chosen setting is **below** the majority baseline on the development folds for both issue (0.539 vs 0.569) and fix (0.328 vs 0.420) - numbers from 4_kg_results.json. On the untouched week it is also below on issue (0.512 vs 0.548). The study still adopts a KG setting; outputs/tuning/0_TUNING_SUMMARY.txt calls it "best of 36 settings" without this caveat. |
| 2 | Medium | orion_ew/tuning/kg.py:20, 76-78 | The support grid barely changes anything: at p80, supports 15/30/60 give 455/452/442 patterns and identical `dev_combined` for lift_log_support and wilson (4_kg_results.json). 9 of the 36 settings are effectively duplicates. |
| 3 | Medium | orion_ew/tuning/kg.py:42-45 with orion_ew/graph.py:235-242 | `kg_auc` always uses `best_pattern`, also for the `cases` method (whose scoring is fixed to lift_log_support, line 80). So the tie-break `dev_kg_auc` cannot separate case settings; every p80 case row shows the same `kg_auc` 0.5946. |
| 4 | Low | orion_ew/tuning/kg.py:139 | For a pattern winner the decision stores `k = C.KG_K` (untuned 15) though `k` was never tuned for patterns. Harmless but confusing. |
| 5 | Low | orion_ew/tuning/kg.py:140-141 | Hard-coded "previous" setting; `next(...)` raises `StopIteration` if the grid drops it. |
| 6 | Low | orion_ew/tuning/kg.py:95-96 | `most_common(1)[0]` raises `IndexError` if a fold has no device-health row with a known fix. |
| 7 | Low | orion_ew/tuning/kg.py:105 | Log text `[tune 4/6]` is stale. |

### orion_ew/tuning/fusion_study.py

**Header.** 220 lines (read 1-220, last line reached). Last modified 2026-10-04. Study 5: decides how the ticket-text
score (Signal A) and the telemetry risk score are combined into one triage score, comparing 16 fusion methods with
5 x 5 device-grouped CV and a one-standard-error rule.

**Where it fits.** Study 5, seventh in run order. Called by run_tuning.py:main (line 59). Uses the text decision
(study 3) and predictor decision (study 2) from `ctx.decisions` (lines 113-114) and the window (study 1). Calls
`L.text_dataset`, `E.build_text`, `E.build_predictor`, `F.to_day`, `F.feature_matrix`, `FU.candidates`,
`FU.by_name`, `FU.GridWeight` (orion_ew/fusion.py lines 15, 27-238), `spearmanr`, and common.py helpers.

**Reads / writes.**
* Reads `ctx.inc` (tickets), `ctx.store` (telemetry) and the cached training set.
* Writes **artifacts/fusion.joblib** (`C.FUSION`, lines 150-152) directly, during the study.
* Writes outputs/tuning/5_fusion_summary.txt (line 207), outputs/tuning/5_fusion_detailed.txt (line 216),
  outputs/tuning/5_fusion_results.json (lines 217-219; keys `signals`, `leaderboard`, `per_fold`, `weight_curve`,
  `sensitivity`, `stress_test_leaderboard`, `stress_test_choice`, `decision`). Sets `ctx.decisions["fusion"]`
  (line 153). final.py does not copy `fusion` into tuned_params.json (final.py line 56 builds `tuned` from other keys).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Target | ticket-level: hardware-type fix (1) vs software-type fix (0) from `resolution` | docstring lines 3-6; orion_ew/labels.py:text_dataset |
| Repeated CV | `REPEATS, FOLDS = 5, 5` (25 folds), grouped by device, seeds `C.RANDOM_STATE + r` (42-46) | lines 27, 59-67 |
| Text OOF folds | 5 folds: `StratifiedKFold(shuffle=True, random_state=42)` ("production-like") or `GroupKFold` by template (stress test) | lines 32-38 (5 hard-coded) |
| Telemetry OOF folds | `GroupKFold(n_splits=5)` by host (5 hard-coded) | line 49 |
| Telemetry coverage gate | keep a ticket only if `cov >= max(1, mc // 2)` (hard-coded half of min coverage) | line 45 |
| Methods | 16 from `FU.candidates()`: Text only, Telemetry only, Equal weights 0.5/0.5, AUC-proportional (previous product), LogReg-coefficient weights, Plan average, Tuned weight (grid), Rank average (Borda), Calibrated Platt, Calibrated isotonic, Stacking logistic, Stacking logistic + interaction, Stacking gradient boosting, Max, Geometric mean, Noisy-OR | orion_ew/fusion.py lines 231-235 |
| Weight grid | `FU.W_GRID = linspace(0, 1, 21)` (step 0.05) | orion_ew/fusion.py line 15 |
| Sensitivity | `SENSITIVITY = [-0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15]` relative change of the text weight | line 28 |
| Previous rule | `PREVIOUS = "AUC-proportional weights"` | line 29 |
| Primary metric | mean ROC-AUC over 25 folds; AP, Brier, P@50 recorded | lines 78-81, 97 |
| Selection | one-standard-error rule: all methods with mean AUC >= best - SE (SE = std / sqrt(25)); pick lowest `complexity`, then highest AUC | lines 105-108 |
| Robustness check | rerun the whole CV with template-held-out text scores; reported only | lines 131-133 |

`complexity` is a class attribute in orion_ew/fusion.py (`Fusion` default 0, line 28; e.g. weight methods 1, Platt 4,
isotonic 6, stacking 3/4/10). `TextOnly` and `TelemetryOnly` keep the default 0, so a single-signal method wins any
one-SE tie.

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `text_oof(x, y, groups, cfg, grouped)` | 32-38 | Out-of-fold text scores. 5 folds, either grouped by template or random stratified (seed 42). Fits `E.build_text(cfg)` per fold and fills the held-out scores. |
| `telemetry_oof(ctx, tickets, pred_cfg)` | 41-56 | Out-of-fold telemetry score for each ticket. Builds features ending on the ticket's open day with length `lb - C.GAP`, keeps tickets with enough coverage, and for each of 5 host-grouped folds trains the predictor on the device-health training set **minus the fold's hosts**, then scores the fold. Tickets below the coverage gate stay NaN. |
| `repeated_group_folds(hosts)` | 59-67 | 5 repeats of a random host permutation (seed 42 + repeat); host `i` goes to fold `i % 5`. Returns 25 `(train_idx, test_idx)` pairs. Folds are balanced in hosts, not stratified by label. |
| `cv_eval(a, b, y, folds)` | 70-85 | For every fold and every one of the 16 methods: fit on train, score test (clipped to 0-1), record AUC, AP, Brier, P@50 and learned text weight `w`. Also the AUC of the fixed blend `w*a + (1-w)*b` for each grid weight. |
| `summarise(per)` | 88-102 | Per method: mean/std/SE of AUC, mean AP/Brier/P@50, paired mean difference and fold wins vs the previous rule and vs text only, mean/std of `w`. Sorted by mean AUC. |
| `one_se_choice(rows)` | 105-108 | The selection rule (see excerpt). |
| `run(ctx)` | 111-220 | Builds both OOF signals, drops tickets without a telemetry score, makes the 25 folds, runs `cv_eval` + `summarise` + `one_se_choice` for the main text score and for the template stress-test score. Fits the chosen method on all rows and **dumps it to artifacts/fusion.joblib**. Computes the weight sensitivity, the weight curve and signal stats. Writes summary, per-fold detail and JSON. |

**Verbatim excerpt - telemetry OOF (device-grouped, lines 41-56).**

```python
def telemetry_oof(ctx, tickets, pred_cfg):
    lb, mc = ctx.window()
    train = hw_frame(ctx.training_set(lb, mc))
    ends = [F.to_day(t) for t in tickets["opened_at"]]
    x, cov = F.feature_matrix(ctx.store, tickets["host"].tolist(), ends, lb - C.GAP)
    ok = cov >= max(1, mc // 2)
    s = np.full(len(tickets), np.nan)
    hosts = tickets["host"].to_numpy()
    for _, te in GroupKFold(n_splits=5).split(x, groups=hosts):
        fold_hosts = set(hosts[te])
        keep = ~train["host"].isin(fold_hosts).to_numpy()
        m = E.build_predictor(pred_cfg).fit(train.loc[keep, C.FEATURE_COLS].to_numpy(), train.loc[keep, "label_hw"])
        te_ok = te[ok[te]]
        if len(te_ok):
            s[te_ok] = m.predict_proba(x[te_ok])[:, 1]
    return s
```

**Verbatim excerpt - selection and the production artifact (lines 105-108, 128-153).**

```python
def one_se_choice(rows):
    best = rows[0]
    near = [r for r in rows if r["auc"] >= best["auc"] - best["auc_se"]]
    return min(near, key=lambda r: (r["complexity"], -r["auc"]))
...
    per, curve = cv_eval(a, b, y, folds)
    rows = summarise(per)
    chosen = one_se_choice(rows)
    per_t, curve_t = cv_eval(at, b, y, folds)
    rows_t = summarise(per_t)
    chosen_t = one_se_choice(rows_t)

    final = FU.by_name(chosen["method"]).fit(a, b, y)
    base_w = final.w if final.w is not None else FU.GridWeight().fit(a, b, y).w
...
    joblib.dump({"fusion": final, "name": chosen["method"], "description": final.describe(), "tuned": True,
                 "cv_auc": chosen["auc"], "cv_auc_std": chosen["auc_std"], "previous_cv_auc": prev_row["auc"]},
                C.FUSION)
    ctx.decisions["fusion"] = {"method": chosen["method"], "description": final.describe()}
```

Leak guard: device grouping (a device never in both train and test) for the fusion folds and the telemetry OOF.
There is **no week split** anywhere in this study: tickets, the telemetry training set and the final fit use every
week, including the locked week.

**Results (copied).** 5_fusion_results.json `decision` = `{"method": "Text only (Signal A)", "description":
"Text only (Signal A)"}`; `signals`: `n_tickets` 5176, `n_devices` 4302, `hardware_share` 0.33346213292117466,
`text_auc` 0.9635623121231968, `text_template_auc` 0.9529894033284633, `telemetry_auc` 0.5119707122105228,
`spearman` 0.07786115714400405; `stress_test_choice` "Text only (Signal A)". Leaderboard: best overall
"Rank average (Borda)" AUC 0.9635240019888904 (SE 0.0009308418564459566); Text only 0.9635208963299818
(complexity 0); previous rule 0.9628438143204309. Summary: chosen +0.0007 vs previous, beats it on 24/25 folds.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/fusion_study.py:150-152 | The study writes the production artifact artifacts/fusion.joblib itself, even with `--no-apply` or `--only fusion`, and before the final check. tuned_params.json and fusion.joblib can get out of sync if a later study fails. |
| 2 | Medium | orion_ew/tuning/fusion_study.py:43, 115-120 | No week split. Tickets and the telemetry training set include the locked week, against the package rule (orion_ew/tuning/__init__.py:5-7). |
| 3 | Medium | orion_ew/tuning/fusion_study.py:97, 107 and orion_ew/fusion.py:28 | `auc_se` = std / sqrt(25) treats 25 overlapping repeated-CV folds as independent, so the SE is too small. With `TextOnly.complexity = 0`, text only wins any tie. Here the result is the same either way: telemetry alone has AUC 0.5119707122105228 on this target, so fusion has nothing to add. |
| 4 | Medium | orion_ew/tuning/fusion_study.py:117 | The main ("production-like") text score uses random stratified folds, so the same ticket template sits in train and test. Study 3 calls such scores inflated; the template-held-out version is only a stress test. |
| 5 | Low | orion_ew/tuning/fusion_study.py:136-141 | For "Text only" `final.w` is None, so the "sensitivity of the chosen text weight" is computed around a `GridWeight` fit, not the chosen method. The report heading (line 184) does not say so. |
| 6 | Low | orion_ew/tuning/fusion_study.py:49, 52 | Telemetry OOF uses `C.FEATURE_COLS` and `C.PROFILE` = False; production adopted profile features (study 10), so this telemetry score is not the production score. |
| 7 | Low | orion_ew/tuning/fusion_study.py:45 | Coverage gate `max(1, mc // 2)` differs from the main pipeline's `min_coverage`; hard-coded. |
| 8 | Low | orion_ew/tuning/fusion_study.py:112, 160, 168, 174, 202 | "16 methods", "25 folds", "wins/25" are hard-coded text; wrong if `REPEATS`/`FOLDS` or the candidate list change. Log says `[tune 5/6]`. |

### orion_ew/tuning/root_cause.py

**Header.** 513 lines (read 1-270 and 270-513, last line 513 `det.write("7_root_cause", "detailed")` reached).
Last modified 2026-10-05. Study 7: picks the root-cause memory method for a new ticket (mode B, text + telemetry)
and for a predicted incident (mode C all causes, mode Cd device causes only), and tests whether the extra Orion
tables help mode Cd.

**Where it fits.** Study 7, eighth in run order. Called by run_tuning.py:main (line 59). Uses the window (study 1).
Calls `L.label_incidents`, `MEM.build_cases`, `MEM.build_similarity`, `MEM.knn_scores`, `MEM.TelemetryClassifier`,
`MEM.TextClassifier`, `MEM.TextCosine`, `MEM.EarlyFusion`, `MEM.Stacking`, `MEM.build_method` (orion_ew/memory.py),
`F.extra_store`, `F.feature_matrix`, `F.to_day`, scikit-learn metrics, and common.py helpers. Also imported by
orion_ew/root_cause_eval.py (line 23) and orion_ew/text_eval.py (line 31) without `ORION_IGNORE_TUNED`.

**Reads / writes.**
* Reads `ctx.inc`, `ctx.store`, and the extra-table store `F.extra_store()` (line 310).
* Writes outputs/tuning/7_root_cause_summary.txt (line 498), outputs/tuning/7_root_cause_detailed.txt (line 513),
  outputs/tuning/7_root_cause_results.json (lines 290-293; keys `class_counts`, `device_scope`, `boards`, `extra`,
  `decision`, `dev_weeks`, `test_week`, `feature_set_rows`). Sets `ctx.decisions["root_cause"]` (line 288) with
  keys `mode_c` and `mode_b`; final.py copies it into tuned_params.json `root_cause`.

**Constants and config used (all hard-coded in this file unless noted).**

| Item | Value | Where |
|---|---|---|
| Telemetry similarity specs (15) | jaccard pct 80/90/95; euclidean; manhattan; cosine; pca n 10/20/40; importance; nca n 10/30; rf leaf 1/5/20 | lines 27-32 |
| Hybrid telemetry specs | rf leaf 5; cosine; importance | line 33 |
| k | `KS = [1, 3, 5, 10, 20, 40]` | line 34 |
| Vote weighting | `["uniform", "similarity"]` | line 35 |
| Hybrid text weight alpha | 0.0, 0.1, ... 1.0 (11 values); hybrid k fixed (10, 20) | lines 36, 148 |
| Late-fusion text weight | 0.1, 0.2, ... 0.9 (9 values) | line 37 |
| Early fusion | SVD dims (50, 100) x model (LogReg, HistGB) | lines 158-159 |
| Fixed sub-models for late/stack | `TEXT_LR` = Text LogReg C 3, class_weight None; `TEL_RF` = RF min_samples_leaf 5, balanced, max_depth None | lines 40-41 |
| Prior blend | `LAMBDAS = [0.2, 0.4, 0.6]` (modes C/Cd only) | lines 42, 110-114 |
| Feature-set adoption margin | `MIN_GAIN = 0.02` macro-F1 | line 43 |
| Feature-set panel | 9 methods (`FS_PANEL`): nca10 k3 uniform, nca30 k10 sim, manhattan k10 sim, importance k10 sim, rf leaf5 k20 sim, RF classifier, LogReg C 0.1 balanced, HistGB lr 0.05 depth 3, class-prior baseline | lines 49-59 |
| Telemetry classifiers | from orion_ew/memory.py lines 275-292: baseline 1, Gaussian NB 1, LogReg 6, RF 8 (300 trees), Extra Trees 4 (300 trees), HistGB 4 = 24 | memory.py |
| Text classifiers | Text LogReg C 0.3/1/3/10 x class_weight None/balanced (8), Complement NB alpha 0.1/0.3/1.0 (3) | memory.py lines 294-298 |
| Folds | one per development week: memory = other development weeks, queries = that week; final = memory all dev weeks, queries the untouched week | lines 231-243 |
| Primary metric | mean dev macro-F1 | `select` / `floor_pick` |
| Selection rule | max macro-F1 among configs with dev acc@1 AND acc@3 >= class-prior baseline; else acc@3 only; else max acc@3 | lines 190-200 |
| Seeds | `memory.py` uses `RS = C.RANDOM_STATE` for RF, ET, HistGB, PCA, NCA, SVD (memory.py lines 163, 180, 198, 218, 282-289, 339) | memory.py |

Configuration counts that follow from this space: mode C/Cd = (180 retrieval + 23 non-baseline classifiers) x 4
(raw + 3 λ) + 1 baseline = 813; mode B = 180 + 24 + 12 text retrieval + 11 text classifiers + 66 hybrid + 9 late +
4 early + 1 stack = 307. Both match outputs/tuning/0_TUNING_SUMMARY.txt ("813 configurations", "307
configurations") and `len(boards[...])` in 7_root_cause_results.json (813 / 813 / 307).

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `spec_label(spec)` | 74-75 | Human name of a similarity spec via `MEM.build_similarity(spec).name`. |
| `metrics(scores, y, classes, sim=None, mem_y=None)` | 78-92 | From a (queries x classes) score matrix: acc@1, acc@3, macro-F1 over `classes` (`zero_division=0`), and acc@1/acc@3 on `DEVICE_CAUSES`. With a similarity matrix also `ref_p5` (share of 5 nearest past incidents with the same cause) and `ref_hit3`. |
| `class_prior(y_mem, classes)` | 95-96 | Class frequencies in the memory, aligned to `classes`. |
| `evaluate(mode, mem, xm, q, xq, classes, log)` | 99-166 | Runs every configuration of a mode on one memory/query split. Inner `add(cfg, label, family, scores, sim)` (108-114) records metrics and, for modes C/Cd, three prior-blended copies. Loops: 15 telemetry similarities x k x weighting; every telemetry classifier; for mode B also text cosine retrieval, text classifiers, hybrid similarity (min-max normalised telemetry sim, line 145), late fusion, early fusion, stacking. Returns `{label: row}`. |
| `method_scores(cfg, mode, mem, xm, q, xq, classes)` | 169-178 | Rebuilds one configuration with `MEM.build_method`, scores the queries, applies its prior blend. Used by `per_class` and `feature_sets`. |
| `per_class(cfg, mode, mem, xm, q, xq, classes)` | 181-187 | Per-root-cause precision/recall/F1/support and confusion matrix of one configuration (used for the winner on the untouched week). |
| `floor_pick(rows, base)` | 190-200 | The chosen selection rule (excerpt below). |
| `select(rows)` | 203-211 | Applies four rules to a board for the report: previous (max macro-F1), chosen (`floor_pick`), max acc@3, max acc@1. |
| `MODES` (constant) | 214-216 | C, Cd, B titles. |
| `run(ctx)` | 219-294 | Labels incidents, builds cases (`x_b` = telemetry up to the ticket, `x_c` = ending `GAP` days earlier), sets the scope per mode (Cd = `MEM.DEVICE_SCOPE`), splits by ticket week, runs `evaluate` per fold and once on the untouched week, averages dev metrics per label, runs `select`. For a classifier winner it attaches the best retrieval method by dev `ref_p5` as `ref_spec`/`ref_hybrid` (lines 267-272). Writes `decision["mode_c"]` (from Cd) and `decision["mode_b"]`, then runs `feature_sets` and, if extras are adopted, **replaces** `mode_c` (lines 286-287). Writes reports and JSON. |
| `extra_matrix(ext, cases, lookback)` | 297-300 | Extra-table features over the mode-C window (ends `GAP` days before the ticket, length `lookback - GAP`). |
| `feature_sets(ctx, cases, x_c, in_scope, classes, dev_weeks, test_week, lookback)` | 303-369 | Restricts to Cd cases that have extra-table data, builds 11 feature sets (base, base + all extras, extras only, base + each of the 8 groups), runs the 9 `FS_PANEL` methods x prior blends on the same week folds plus the untouched week, picks the best per set with `floor_pick`, and adopts extras only if the best extra set beats the best base set on every dev week and by >= `MIN_GAIN`. |
| `family_best(rows)` | 372-377 | First (best) row per method family from a sorted board. |
| `write_reports(cases, dev_weeks, test_week, board, extra, secs, fs_rows)` | 380-513 | Writes the summary (class counts, metrics, rule comparison, prior-blend table, per-family boards, per-class results, feature-set table, "honest reading") and the detailed file with every configuration. |

**Verbatim excerpt - folds and the untouched-week run (lines 226-243).**

```python
    classes = {m: np.array(sorted(cases.loc[s, "root_cause"].unique())) for m, s in scope.items()}
    dev, test, dev_weeks, test_week = week_split(cases)
    xs = {"B": x_b, "C": x_c, "Cd": x_c}
    t0 = time.time()

    folds = {m: [] for m in MODES}
    for w in dev_weeks:
        ctx.log(f"    fold: memory = other development weeks, queries = {w}")
        for mode in MODES:
            mem_m = dev & (cases["week"] != w).to_numpy() & scope[mode]
            q_m = (cases["week"] == w).to_numpy() & scope[mode]
            folds[mode].append(evaluate(mode, cases[mem_m], xs[mode][mem_m], cases[q_m], xs[mode][q_m],
                                        classes[mode], ctx.log))
    ctx.log(f"    final: memory = {', '.join(dev_weeks)}, queries = untouched {test_week}")
    final = {}
    for m in MODES:
        a, b = dev & scope[m], test & scope[m]
        final[m] = evaluate(m, cases[a], xs[m][a], cases[b], xs[m][b], classes[m], ctx.log)
```

**Verbatim excerpt - selection rule (lines 190-200).**

```python
def floor_pick(rows, base):
    """Max macro-F1 with acc@1 and acc@3 >= baseline; else with acc@3 >= baseline; else max acc@3."""
    eps = 1e-9
    cand = [r for r in rows if r["label"] != BASE_LABEL]
    both = [r for r in cand if r["dev_acc1"] >= base["dev_acc1"] - eps and r["dev_acc3"] >= base["dev_acc3"] - eps]
    if both:
        return max(both, key=lambda r: r["dev_macro_f1"]), "top-1 and top-3 >= baseline"
    top3 = [r for r in cand if r["dev_acc3"] >= base["dev_acc3"] - eps]
    if top3:
        return max(top3, key=lambda r: r["dev_macro_f1"]), "top-3 >= baseline (no config also matched top-1)"
    return max(cand, key=lambda r: (r["dev_acc3"], r["dev_macro_f1"])), "none reached the top-3 floor: max top-3"
```

**Verbatim excerpt - extra-table adoption and the override (lines 344-359, 284-288).**

```python
    base_row = next(r for r in out if r["feature_set"].startswith("Base (") and r["label"] == BASE_LABEL)
    best = {}
    for name in sets:
        best[name] = floor_pick([r for r in out if r["feature_set"] == name], base_row)[0]
    b0 = best["Base (15 metrics, current)"]
    contenders = [r for n, r in best.items() if r and n != "Base (15 metrics, current)" and n != "Extra tables only"]
    top = max(contenders, key=lambda r: r["dev_macro_f1"]) if contenders else None
    every = (top is not None and b0 is not None
             and all(a > b for a, b in zip(top["dev_fold_f1"], b0["dev_fold_f1"])))
    gain = top["dev_macro_f1"] - b0["dev_macro_f1"] if top and b0 else None
    # Adopt extras only if they win on EVERY development week AND by a margin larger than week-to-week noise.
    wins = every and gain >= MIN_GAIN
    adopt = []
    if wins:
        name = top["feature_set"]
        adopt = list(C.EXTRA_GROUPS) if name == "Base + all extra tables" else [name.replace("Base + ", "")]
...
    fs_rows, fs_summary = feature_sets(ctx, cases, x_c, scope["Cd"], classes["Cd"], dev_weeks, test_week, lb)
    extra["feature_sets"] = fs_summary
    if fs_summary["adopt"]:
        decision["mode_c"] = {**fs_summary["winner_cfg"], "scope": "device", "extra_groups": fs_summary["adopt"]}
    ctx.decisions["root_cause"] = decision
```

Leak guard: memory rows are always development weeks (`dev & ...`); queries are one development week for
selection; the untouched week is only the query set of the `final` run and of `per_class`, and its metrics are
stored as `test_*` columns that no selection rule reads.

**Results (copied from 7_root_cause_results.json).** `dev_weeks` [2026-W35, 2026-W36], `test_week` 2026-W37.
* Mode Cd board winner: "Random-forest proximity (min leaf 1) | k=3 | similarity | prior λ=0.4", `dev_macro_f1`
  0.22814915347630604, `test_acc1` 0.33993399339933994, `test_acc3` 0.7722772277227723.
* Mode B winner: "Text Logistic Regression {'C': 10, 'class_weight': 'balanced'}", `dev_macro_f1`
  0.35109761078744073, `test_acc1` 0.6370463078848561, `test_acc3` 0.8973717146433041; reference method
  "TF-IDF cosine on ticket text | k=5 | similarity" (`reference_p5` 0.538343433037227).
* Feature sets: `n_cases` 644 of `n_cases_all` 999; `adopt` ["System event log"]; `winner` "Base + System event
  log | Random Forest | prior λ=0.2"; `wins_every_week` true; `gain` 0.07879412572968682. Best base set in the
  panel: "Random Forest | prior λ=0.6", `dev_macro_f1` 0.11362458540630181. Winner `dev_macro_f1`
  0.19241871113598863, `test_acc1` 0.4444444444444444, `test_acc3` 0.8412698412698413.
* Final `decision["mode_c"]` = Random Forest classifier, min_samples_leaf 5, balanced, max_depth None,
  prior_blend 0.2, scope device, extra_groups [System event log] - the same as artifacts/tuned_params.json.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/tuning/root_cause.py:286-287, 344-359 | The extra-table check compares the 9-method `FS_PANEL` on 644 rows (best base dev macro-F1 0.1136) and, when it wins, **replaces** the main-board Cd winner chosen from 813 configs on 999 rows (dev macro-F1 0.2281). The adopted config (dev 0.1924 on 644 rows) is never compared with the main-board winner on the same rows. The production mode C may be weaker than the study's own best; the adoption test does not show it is better. |
| 2 | Medium | orion_ew/tuning/root_cause.py:267-272 vs 287 | For a classifier winner the study attaches the best reference retrieval (`ref_spec`). The extra-table override builds a new dict without it, so tuned_params.json `mode_c` has no `ref_spec` and orion_ew/memory.py:build_reference_sim (lines 500-507) falls back to `{"sim": "cosine"}` silently. |
| 3 | Medium | outputs/tuning/0_TUNING_SUMMARY.txt (item 7a) | The decision record describes mode Cd as the RF-proximity k=3 λ=0.4 winner with untouched acc@1 34.0% / acc@3 77.2%; production uses the item 7c config (RF classifier + System event log, λ 0.2). The 7a numbers are not the production config's numbers. (Text comes from final.py; flagged here because the cause is the override.) |
| 4 | Medium | orion_ew/tuning/root_cause.py:310-312 | Extra tables exist locally only for incident devices (orion_ew/config.py comment above `EXTRA_GROUPS`). Mode C runs on alerted devices that usually have no ticket. Whether production has these features at alert time is not shown here (see Could not verify). |
| 5 | Low | orion_ew/tuning/root_cause.py:38-39 vs orion_ew/memory.py:39-40 | `DEVICE_CAUSES` (has "Reimage / rebuild", no "Network fix") differs from `MEM.DEVICE_SCOPE` (has "Network fix", no "Reimage / rebuild"). `device_acc1/3` use a different "device cause" set than the Cd scope. These metrics are stored but not used for selection. |
| 6 | Low | orion_ew/tuning/root_cause.py:5 | Docstring says "26 classifier configurations"; `MEM.TELEMETRY_CLASSIFIERS` holds 24. |
| 7 | Low | orion_ew/tuning/root_cause.py:226 | `classes` come from all cases including the untouched week. Labels seen only in that week enter macro-F1 as zero-F1 classes for every config. Small, uniform effect; not a selection leak in practice. |
| 8 | Low | orion_ew/tuning/root_cause.py:391, 468 | Report text hard-codes "3 days before the ticket" (should follow `C.GAP`) and "13 extra Orion tables" (config lists 8 groups / 28 metrics). |
| 9 | Low | orion_ew/tuning/root_cause.py:240-243 | All 813/813/307 configs are also run on the untouched week only to fill report columns: heavy, and many looks at the locked week. |
| 10 | Low | orion_ew/tuning/root_cause.py:220 | Log text `[tune 7/7]` is stale. |

**Could not verify:**
* How the pipeline builds mode-C features with `extra_groups` for alerted devices without extra-table data
  (orion_ew/memory.py / pipeline code was not read in full for this part).
* The "13 extra Orion tables" count in the report text (line 468).

### orion_ew/tuning/calibration.py

**Header.** 215 lines (read 1-215, last line reached). Last modified 2026-10-10. Study 8: Q1 picks a calibration
method that turns the predictor score into an honest probability (8 methods); Q2 picks the rule that sets the
Critical / High / Elevated cut-offs (5 methods).

**Where it fits.** Study 8, ninth in run order. Called by run_tuning.py:main (line 59). Uses the window (study 1),
the predictor (study 2, `ctx.decisions["predictor"]`, line 65) and the profile decision (study 10, `use_profile`,
line 68). Calls orion_ew/calibration.py (`inner_oof`, `CalibratedModel`, `cal_metrics`, `cutoffs`,
`threshold_spread`, `SIMPLICITY`, `NAMES`, `WHY`, `CUTOFF_METHODS`), `E.build_predictor`, `M.calibration`, and
common.py helpers. final.py reuses the decision; the pipeline reads it as `C.CALIBRATION` (orion_ew/model.py:
`calibrated_fit` and lines 107, 240).

**Reads / writes.**
* Writes outputs/tuning/8_calibration_summary.txt (line 215) and outputs/tuning/8_calibration_results.json
  (lines 118-121; keys `calibration`, `pairs`, `decision`, `previous_tiers`, `reliability_test`,
  `threshold_spread`, `dev_weeks`, `test_week`). Sets `ctx.decisions["calibration"]` (line 112).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Calibration methods (8, simplest first) | none, platt, logit, beta, histogram, isotonic, cv_sigmoid, cv_isotonic | orion_ew/calibration.py line 107 |
| Cut-off methods (5) | cumulative (previous), wilson (90% lower bound), bootstrap (median of 200 resamples), probability (calibrated p >= target), expected (label-free, on scored population) | orion_ew/calibration.py lines 192-206 |
| Tier targets | `C.TIER_PRECISION` = Critical 0.80, High 0.60, Elevated 0.40 | orion_ew/config.py line 118 |
| Outer folds | each development week predicted by a model trained on the other development week(s) (`tr = dev & (wk != w)`) | lines 72-73 |
| Inner OOF | `StratifiedKFold(5, shuffle=True, random_state=42)` on the training part only; fits calibrator and learns cut-offs | orion_ew/calibration.py lines 18, 110-117 |
| Q1 metric / rule | lowest mean dev Brier; methods within `TIE = 0.01` (relative 1%) count as tied; first in `SIMPLICITY` order wins | lines 21, 90-91 |
| Q2 metric / rule | mean tier precision shortfall over tiers and folds (silent tier = full shortfall); ties within +0.01 (absolute, hard-coded) -> most devices flagged | lines 36-40, 103-104 |
| Model | `ctx.decisions["predictor"]` with `profile=use_profile(ctx)`; trees as tuned (400), not production's 2000 | lines 44, 65, 68 |
| Bootstrap seeds | `np.random.default_rng(42)` inside `cutoffs` and `threshold_spread` | orion_ew/calibration.py |

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `tier_eval(tiers, y, p)` | 24-33 | For each tier: flags `p >= threshold` (none if threshold is None), measures the precision reached, counts flagged devices, and the shortfall vs target (a tier that flags nobody = full shortfall). |
| `objective(evals)` | 36-40 | Mean shortfall and mean flagged count over all tiers and folds. |
| `run_split(x, y, tr, te, pred, profile=False)` | 43-58 | One outer split. Fits the base model on `tr`, gets raw scores on `te`, computes 5-fold inner OOF scores on `tr`. For each of the 8 calibrators: fits it on the inner OOF (`CalibratedModel`), scores `te`, measures calibration metrics + reliability bins, learns each of the 5 cut-off rules on the calibrated training OOF and evaluates them on `te`. For "none" it also computes the bootstrap spread of cut-offs. |
| `run(ctx)` | 61-122 | Builds the device-health matrix (with profile columns if adopted), runs `run_split` on each development fold and once on dev -> untouched week. Q1: averages dev metrics, applies the Brier + 1% tie rule. Q2: for the chosen calibrator, min shortfall + 0.01 tie, then most flagged. Also scores the previous product rule (raw score, cumulative cut-offs from outer OOF) on the untouched week for the report. Stores the decision and writes reports and JSON. |
| `write_reports(df, dev_weeks, test_week, cal_rows, chosen_cal, pair_rows, chosen_cut, prev, prev_sf, prev_fl, folds, final_cal, secs)` | 125-215 | Summary: metric definitions, Q1 table (dev and untouched), reliability bins raw vs chosen on the untouched week, cut-off spread, Q2 table incl. the previous rule, per-tier untouched results, every pair, decision text and a note that probabilities are calibrated to the training mix (prior-shift formula). |

**Verbatim excerpt - which predictions the calibrator is fitted on (lines 43-58).**

```python
def run_split(x, y, tr, te, pred, profile=False):
    fit = lambda a, b: E.build_predictor(pred, profile=profile).fit(a, b)   # noqa: E731
    base = fit(x[tr], y[tr])
    raw = base.predict_proba(x[te])[:, 1]
    oof, fms = CAL.inner_oof(x[tr], y[tr], fit)
    cal, tiers = {}, {}
    for key in CAL.SIMPLICITY:
        cm = CAL.CalibratedModel(key, base, oof, y[tr], fms)
        p = cm.score(x[te])
        learn = cm.calibrated_oof(oof, fms)
        cal[key] = CAL.cal_metrics(y[te], p)
        cal[key]["reliability"] = M.calibration(y[te], p)
        tiers[key] = {m: tier_eval(CAL.cutoffs(m, y[tr], learn, p), y[te], p) for m in CAL.CUTOFF_METHODS}
        if key == "none":
            cal[key]["spread"] = CAL.threshold_spread(y[tr], learn)
    return cal, tiers, raw
```

The calibrator sees only inner out-of-fold scores of the training part (`oof`, labels `y[tr]`). Cut-offs are
learned on `learn` (calibrated training OOF) with labels `y[tr]`. `p` (test scores, no labels) is passed to
`cutoffs` but used only by the label-free "expected" rule (orion_ew/calibration.py:cutoffs docstring).

**Verbatim excerpt - folds and both selection rules (lines 72-79, 89-104).**

```python
    for w in dev_weeks:
        tr, te = dev & (wk != w), wk == w
        cal, tiers, raw = run_split(x, y, tr, te, pred, prof)
        raw_oof[te] = raw
        folds.append({"week": w, "cal": cal, "tiers": tiers})
        ctx.log(f"    fold {w}: Brier none {cal['none']['brier']:.4f} | " +
                " | ".join(f"{k} {cal[k]['brier']:.4f}" for k in ("platt", "isotonic", "beta")))
    final_cal, final_tiers, raw_test = run_split(x, y, dev, test, pred, prof)
...
    best_brier = min(r["dev_brier"] for r in cal_rows)
    chosen_cal = next(r for r in cal_rows if r["dev_brier"] <= best_brier * (1 + TIE))
...
    cands = [r for r in pair_rows if r["cal"] == chosen_cal["key"]]
    min_sf = min(r["dev_shortfall"] for r in cands)
    chosen_cut = max((r for r in cands if r["dev_shortfall"] <= min_sf + 0.01), key=lambda r: r["dev_flagged"])
```

Leak guard: `tr = dev & (wk != w)` keeps the untouched week out of every training part; `te` is a development week.
The untouched week appears only in `final_*` (reported) and in the previous-rule reference.

**Results (copied from 8_calibration_results.json).** `decision` = `{"method": "platt", "tiers": "bootstrap"}`.
Dev Brier: none 0.09302346404084283, platt 0.06523447613260502, beta 0.06510285785333797 (lowest),
cv_isotonic 0.06511257569007024; platt is within 1% of the best and is simplest after "none". For platt, dev
shortfall: bootstrap 0.48260869565217396 (flagged 21.333333333333332), probability 0.48494623655913977 (5.5),
cumulative 0.5516129032258065, expected 0.553551912568306, wilson 0.6 (flagged 0.0). Untouched shortfall of
bootstrap 0.4666666666666666.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/calibration.py:103-104, 111 | Q2 has no "must meet the target" rule. The chosen cut-off rule misses the tier targets by 0.48 on average on dev (targets average 0.60), i.e. Critical/High stay empty (outputs/tuning/0_TUNING_SUMMARY.txt shows Critical and High flagged 0). It is adopted anyway. |
| 2 | Medium | orion_ew/config.py:116-122 vs calibration.py:111 | The product's tiers are alert budgets (`ALERT_CAPACITY`); probability tiers (`TIER_PRECISION`) are "thesis studies only". Q2's `tiers` decision is still written to tuned_params.json and used in orion_ew/model.py lines 107 and 240 for the model card, not for alerts. Stale purpose. |
| 3 | Low | orion_ew/tuning/calibration.py:44 | Calibration is chosen for the tuned 400-tree model; production uses 2000 trees (orion_ew/config.py lines 171-175), whose score spread differs. Platt is refit in production, so only the method choice carries over. |
| 4 | Low | orion_ew/tuning/calibration.py:91 | The Q1 tie rule is relative (1% of Brier) and Q2's is absolute (+0.01 shortfall, line 104); both hard-coded. |
| 5 | Low | orion_ew/tuning/calibration.py:72-73 | Two development weeks: each training part is one week. The report says so (line 211-212 text). |
| 6 | Low | orion_ew/tuning/calibration.py:62 | Log text `[tune 8]` lacks the study count; fine but inconsistent with other studies. |

### orion_ew/tuning/onset.py

**Header.** 150 lines (read 1-150, last line reached). Last modified 2026-10-10. Study 9: tests whether "onset"
features (last 3 readings vs the device's own earlier readings, per metric) help the device-health predictor;
adopts them only on a clear gain.

**Where it fits.** Study 9, third in run order (right after the predictor). Called by run_tuning.py:main (line 59).
Uses the window (study 1) and predictor (study 2, line 43). Calls `F.onset_matrix`, `F.feature_matrix`, `F.to_day`,
`E.build_predictor`, scikit-learn metrics, common.py helpers. run_tuning.py merges its decision into
`ctx.decisions["features"]` (run_tuning.py lines 49-50); config.py reads `features.onset` at import (lines 185-190).

**Reads / writes.**
* Reads the cached training set, `ctx.store` (telemetry).
* Writes outputs/tuning/9_onset_summary.txt (line 150) and outputs/tuning/9_onset_results.json (lines 116-118;
  keys `rows`, `gain`, `wins_both_weeks`, `decision`, `test_auc_diff_ci`, `specificity`, `lead_time`, `dev_weeks`,
  `test_week`). Updates `ctx.decisions["features"]["onset"]` (line 112).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Feature sets (3) | "Base (135)" = `C.FEATURE_COLS`; "Base + onset (150)"; "Onset only (15)" | lines 48-50 |
| Rows | `hw_rows` = device-health positives + clean controls (`label_any == 0`); **other-ticket devices excluded** | line 45 |
| Folds | exactly two: dev week 0 -> dev week 1 and dev week 1 -> dev week 0 | line 55 |
| Primary metric | mean of the two fold AUCs | line 69 |
| Adoption rule | `gain >= MIN_GAIN (0.02)` AND better AUC on both folds | lines 20, 74-76 |
| Bootstrap CI | `BOOT = 1000`, stratified, seed 42 (report only, untouched week) | lines 21, 24-32 |
| Lead-time check | `C.LEAD_TIME_GAPS = [1, 3, 7, 14]`, width `C.LEAD_TIME_WIDTH = 14`, coverage `C.MIN_COVERAGE // 2` (untuned default 7 -> 3) | lines 98-109 |
| Model | `ctx.decisions["predictor"]`; `profile` not passed, so `C.PROFILE` = False | lines 35-36, 43 |

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `paired_diff_ci(y, a, b, seed=C.RANDOM_STATE)` | 24-32 | 95% CI of AUC(b) - AUC(a) on the same rows: 1000 stratified bootstrap resamples (positives and negatives resampled separately), seed 42. |
| `score(pred, x, y, tr, te)` | 35-36 | Fit the tuned predictor on `tr`, return scores on `te`. |
| `run(ctx)` | 39-119 | Builds base and onset matrices for every row (onset window ends `GAP` days before the reference date, length `lb - GAP`). Keeps `hw_rows`, splits by week, scores the 3 feature sets on both dev folds and once dev -> untouched week. Applies the adoption rule. Report-only extras on the untouched week: AUC-difference CI; "specificity" AUCs (device-health / peripheral / all other tickets vs controls); lead-time AUCs at 1/3/7/14 days ahead with and without onset. Stores `{"onset": adopt}` and writes the report and JSON. |
| `write_report(df, dev_weeks, test_week, rows, gain, both, adopt, ci, spec, lead, secs)` | 122-150 | Summary text: motivation, results table, CI, specificity table, lead-time table, decision. |

**Verbatim excerpt - rows, folds and adoption rule (lines 45, 52-56, 74-76).**

```python
    hw_rows = ((full["label_hw"] == 1) | (full["label_any"] == 0)).to_numpy()
...
    df = full[hw_rows].reset_index(drop=True)
    y, wk = df["label_hw"].to_numpy(), df["week"].to_numpy()
    dev, test, dev_weeks, test_week = week_split(df)
    folds = [(f"{a} -> {b}", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]), (dev_weeks[1], dev_weeks[0]))]
    final = (f"{'+'.join(dev_weeks)} -> {test_week} (untouched)", dev, test)
...
    gain = o["dev_auc"] - b["dev_auc"]
    both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
    adopt = bool(gain >= MIN_GAIN and both)
```

Leak guard: `gain` and `both` use only `fold0_auc` and `fold1_auc` (development weeks). `test_*`, the CI,
specificity and lead time are report only.

**Results (copied from 9_onset_results.json).** `decision` `{"onset": false}`; `gain` -0.00048384728607397953;
`wins_both_weeks` false; `test_auc_diff_ci` [-0.01152550986587723, 0.0029178359148859653]. Base (135): folds
0.7255450465187233 / 0.7233461253325193, dev 0.7244455859256214, untouched 0.7608745608414167. Base + onset (150):
0.7244966751335277 / 0.7234268021455671, dev 0.7239617386395474, untouched 0.7565238526636764.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/onset.py:45 | Rows exclude other-ticket devices, but the production target keeps them as negatives (`C.OTHER_TICKETS_AS_NEGATIVES = True`, used by `hw_frame`). The onset decision is tested on an easier task (dev AUC 0.7244 here vs 0.6537 in study 2) than the one production solves. |
| 2 | Medium | orion_ew/config.py:185-190 with onset.py:112 | Latent: if onset were adopted, later studies in the same run (profile, calibration, significance, final) would still use `C.FEATURE_COLS` fixed at import without onset. Not triggered now (`onset: false`). |
| 3 | Low | orion_ew/tuning/onset.py:55 | Hard-codes exactly two development weeks (`dev_weeks[0]`, `dev_weeks[1]`): `IndexError` with one, ignores a third. Report headers "W35->W36"/"W36->W35" (lines 133-134) are hard-coded too. |
| 4 | Low | orion_ew/tuning/onset.py:103 | Lead-time coverage uses the untuned `C.MIN_COVERAGE` (7) not the tuned window `mc` (14). |
| 5 | Low | orion_ew/tuning/onset.py:3-4, 40 | Docstring numbers "AUC 0.70 vs 0.73" are stale text in code; "base 135 / 15 onset" labels are hard-coded. Log says `[tune 9]`. |
| 6 | Low | orion_ew/tuning/onset.py:81-109 | Lead time and specificity run several extra fits on the untouched week (report only). |

### orion_ew/tuning/profile.py

**Header.** 96 lines (read 1-96, last line reached). Last modified 2026-10-10. Study 10: tests whether the device's
static profile (model, manufacturer, chassis, OS; target-encoded inside the predictor) adds to telemetry.

**Where it fits.** Study 10, fourth in run order (after onset). Called by run_tuning.py:main (line 59). Uses the
window and predictor decisions. Calls `E.build_predictor(pred, profile=...)` (which wraps the pipeline with
`with_profile`, a cross-fitted `TargetEncoder`, orion_ew/estimators.py lines 165-173), `BL.scores`
(orion_ew/baselines.py), `paired_diff_ci` (imported from onset.py), and common.py helpers. Its decision is read by
`use_profile` in calibration.py, significance.py and final.py, and by config.py at import (`C.PROFILE`, line 195).

**Reads / writes.**
* Reads the cached training set (`C.FEATURE_COLS` + `C.PROFILE_COLS`) and `ctx.devices` (hardware model, line 37).
* Writes outputs/tuning/10_profile_summary.txt (line 93) and outputs/tuning/10_profile_results.json (lines 94-95;
  keys `rows`, `gain`, `wins_both_weeks`, `decision`, `test_auc_diff_ci`, `dev_weeks`, `test_week`). Updates
  `ctx.decisions["features"]["profile"]` (line 67).

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Feature sets (3) | "Telemetry (135)"; "Telemetry + profile (139)"; "Profile only (4)" | lines 33-34 |
| Profile columns | `C.PROFILE_COLS` = profile_model, profile_manufacturer, profile_chassis, profile_os | orion_ew/config.py lines 192-194 |
| Rows | `hw_frame` (device-health positives vs controls + other-ticket devices) | line 29 |
| Folds | exactly two: dev week 0 -> 1 and 1 -> 0 | line 35 |
| Primary metric | mean of the two fold AUCs | line 49 |
| Adoption rule | `gain >= MIN_GAIN (0.02)` AND better on both folds; compared with "Telemetry (135)" only | lines 21, 61-64 |
| Reference baseline | hardware-model ticket rate (`BL.scores(...)["base_hw_model_rate"]`) - reported, not in the rule | lines 52-59 |
| Seeds | predictor `random_state` 42; `TargetEncoder(random_state=42)`; CI seed 42 | estimators.py, onset.py |

**Functions and classes.**

`run(ctx)` (lines 24-96). Builds telemetry and profile matrices from the device-health frame and the two
directional dev folds plus the dev -> untouched run. For each of the 3 feature sets it fits the tuned predictor
(with the target-encoding wrapper when profile columns are present) and records AUC, AP, P@25. It adds the
hardware-model ticket-rate baseline on the same splits. It applies the adoption rule to rows 0 and 1, computes the
untouched-week AUC-difference CI (report only), stores `{"profile": adopt}`, and writes report and JSON.

**Verbatim excerpt - sets, folds, adoption rule (lines 33-37, 61-67).**

```python
    sets = {"Telemetry (135)": (tel, False), "Telemetry + profile (139)": (np.hstack([tel, prof]), True),
            "Profile only (4)": (prof, True)}
    folds = [(f"{a} -> {b}", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]), (dev_weeks[1], dev_weeks[0]))]
    final = (f"{'+'.join(dev_weeks)} -> {test_week} (untouched)", dev, test)
    hw = df["host"].map(ctx.devices.drop_duplicates("host").set_index("host")["model"]).to_numpy()
...
    b, o = rows[0], rows[1]
    gain = o["dev_auc"] - b["dev_auc"]
    both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
    adopt = bool(gain >= MIN_GAIN and both)
    ci = paired_diff_ci(y[test], scores[("Telemetry (135)", 2)], scores[("Telemetry + profile (139)", 2)])
    decision = {"profile": adopt}
    ctx.decisions.setdefault("features", {}).update(decision)
```

Leak guard: the rule reads only `fold0_auc`/`fold1_auc`. Target encoding is fit inside each training part
(cross-fitted, orion_ew/estimators.py:with_profile docstring).

**Results (copied from 10_profile_results.json).** `decision` `{"profile": true}`; `gain` 0.03785822476778655;
`wins_both_weeks` true; `test_auc_diff_ci` [0.011555371007919498, 0.03950822791383319].

| Set | fold0 AUC | fold1 AUC | dev AUC | untouched AUC |
|---|---|---|---|---|
| Telemetry (135) | 0.6543941889652266 | 0.6529079008882656 | 0.6536510449267461 | 0.6834702327160331 |
| Telemetry + profile (139) | 0.6965404343555605 | 0.6864781050335048 | 0.6915092696945326 | 0.708446167463158 |
| Profile only (4) | 0.6538591758056287 | 0.646531868474365 | 0.6501955221399969 | 0.67437038943082 |
| Baseline: hardware-model ticket rate | 0.6730686354880218 | 0.677540906965872 | 0.6753047712269469 | 0.7097532865927476 |

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/profile.py:61-64 | The rule only asks "telemetry + profile beats telemetry". The simple hardware-model-rate baseline is computed but not in the rule. On the untouched week the baseline (0.7097532865927476) is above telemetry + profile (0.708446167463158); on dev the margin is 0.6915 vs 0.6753. "Profile only" alone nearly equals telemetry. The adopted model's edge over a one-column baseline is small. |
| 2 | Medium | orion_ew/tuning/profile.py:29 vs onset.py:45 | Study 10 uses `hw_frame` (other-ticket devices as negatives); study 9 drops them. The two feature studies are not on the same rows or target. |
| 3 | Low | orion_ew/tuning/profile.py:28 | Predictor settings come from study 2, which was tuned without profile columns (see predictor.py note 1). |
| 4 | Low | orion_ew/tuning/profile.py:35, 82-83 | Hard-codes two development weeks and the "W35->W36" / "W36->W35" headers; labels "(135)", "(139)", "(4)" are hard-coded. |
| 5 | Low | orion_ew/tuning/profile.py:21 | `MIN_GAIN = 0.02` duplicated from onset.py:20 (and predictor.py:59, root_cause.py:43) instead of one shared constant. |
| 6 | Low | orion_ew/tuning/profile.py:25 | Log text `[tune 10]`. |

### orion_ew/tuning/significance.py

**Header.** 377 lines (read 1-200 and 200-377, last line 377 `rep.write("11_significance")` reached). Last
modified 2026-10-10. Study 11 (THESIS_GAPS T16): re-scores the top options of every selection study on that
study's development data and marks which runners-up are statistically tied with the winner. It chooses nothing.

**Where it fits.** Study 11, tenth in run order (after calibration, before final). Called by run_tuning.py:main
(line 59). Reads the saved results of studies 1, 2, 3, 4, 5, 7, 8, 9, 10 via `load_json`; re-uses
`KG.key` (kg.py), `RC.method_scores` / `RC.BASE_LABEL` (root_cause.py), `CAL.*`, `MEM.build_cases`,
`E.build_predictor`, `E.build_text`, `G.*`, `F.*`, `L.*`, scipy `stats.t`. final.py reads its JSON (final.py
line 143).

**Reads / writes.**
* Reads outputs/tuning/{1_windows, 2_predictor, 3_text, 4_kg, 5_fusion, 7_root_cause, 8_calibration, 9_onset,
  10_profile}_results.json.
* **Rewrites** outputs/tuning/<study>_summary.txt for each of those studies, replacing any old
  "STATISTICAL TIES WITH THE WINNER (T16)" block (`append_to_study`, line 352).
* Writes outputs/tuning/11_significance_summary.txt (line 377) and outputs/tuning/11_significance_results.json
  (line 312; keys `studies`, `n_boot`, `top`). No `ctx.decisions` change.

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Options per study | `TOP = 5` (winner + 4 runners-up; studies 9/10: 2 options) | line 30 |
| Bootstrap resamples | `B = 1000`, `np.random.default_rng(42)` | lines 31, 36 |
| Two-fold studies | paired bootstrap of rows inside each fold (stratified for binary targets), diff = mean over folds, 95% percentile CI, two-sided p from sign proportions | lines 34-60 |
| Fusion | corrected resampled t-test (Nadeau & Bengio) on the 25 saved per-fold AUCs, `ratio = 1/(FOLDS-1)` | lines 183-204 |
| Tie rule | tied = 95% CI of the difference contains 0 | lines 57-58, 201 |
| Metrics | AUC (1, 2, 3, 9, 10), combined useful accuracy (4), fold AUC (5), macro-F1 (7 modes B and Cd), Brier (8) | per `s_*` |

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `paired(folds, options, winner, metric, higher=True, stratify=True)` | 34-60 | Core test. Point value = mean metric over folds. For 1000 resamples: resample rows within each fold (stratified or not), compute every option's metric on the same rows, average over folds. Returns per option: value, diff vs winner, CI, p, `winner`, `tied`, direction. |
| `auc(y, s)` | 63-64 | ROC-AUC wrapper. |
| `fold_week_splits(df)` | 67-70 | `(dev & week != w, dev & week == w)` for each development week. |
| `s_windows(ctx)` | 74-98 | Top-5 windows; rebuilds each frame, keeps only rows (host + ref_date) present in **all** five, refits the default predictor (`profile=False`) per fold and aligns predictions by key. |
| `s_predictor(ctx)` | 101-113 | Top-5 combos across all families by CV AUC; refit each on week folds (`profile=False`). Winner = first by CV AUC. |
| `s_text(ctx)` | 116-131 | Rebuilds study 3's 15,000-ticket tuning sample and 3 template folds; refits the top-5 text configs. |
| `kg_cases(ex, tst, syms)` | 134-142 | Per device-health row: [issue correct, fix correct or NaN when fix unknown]. |
| `kg_metric(_y, p)` | 145-146 | mean issue correct / 2 + nanmean fix correct / 2 = study 4's `combined`. |
| `s_kg(ctx)` | 149-180 | Re-mines patterns per dev fold for the top-5 KG settings and resamples rows (`stratify=False`). |
| `s_fusion(ctx)` | 183-204 | Uses saved per-fold AUCs from 5_fusion_results.json; corrected t-test of each top option vs the chosen method. |
| `s_root_cause(ctx)` | 207-240 | Modes B and Cd. Rebuilds cases, takes the board winner and the 4 best rivals that pass the same floor level, refits on dev folds, compares macro-F1 of argmax predictions. |
| `s_calibration(ctx)` | 243-261 | Top-5 calibrators by dev Brier (+ the chosen one); refits base model, inner OOF and calibrators per fold; metric Brier (lower is better). |
| `s_two_sets(ctx, study, names, adopted)` | 264-283 | Studies 9 and 10: base vs base + onset, or telemetry vs telemetry + profile, on `hw_frame` rows and dev week folds; winner = adopted set. |
| `run(ctx)` | 287-313 | Runs each job if its results JSON exists, appends T16 blocks to the study summaries, writes the overview summary and JSON. |
| `table(rep, r)` | 316-320 | Prints one comparison table. |
| `tied_line(r)` | 323-327 | "Statistically tied with the winner (...): ... Tie-break used: ...". |
| `_flag(r)` | 330-333 | Adds WINNER / tied / worse / better labels. |
| `append_to_study(r)` | 336-352 | Rewrites a study summary: keeps the text before the old T16 marker (for mode Cd keeps the whole text, so the mode B block stays), then appends the new block. |
| `write_summary(results, secs)` | 355-377 | Overview table plus a section per study and a "how to read" note. |

**Verbatim excerpt - paired bootstrap and tie rule (lines 34-60).**

```python
def paired(folds, options, winner, metric, higher=True, stratify=True):
    """folds: [{'y': y, 'pred': {option: array}}]. Paired bootstrap of every option vs the winner."""
    rng = np.random.default_rng(C.RANDOM_STATE)
    point = {o: float(np.mean([metric(f["y"], f["pred"][o]) for f in folds])) for o in options}
    boots = {o: np.zeros(B) for o in options}
    for b in range(B):
        vals = {o: [] for o in options}
        for f in folds:
            y = f["y"]
            if stratify:
                pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
                idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
            else:
                idx = rng.integers(0, len(y), len(y))
            for o in options:
                vals[o].append(metric(y[idx], f["pred"][o][idx]))
        for o in options:
            boots[o][b] = np.mean(vals[o])
    rows = []
    for o in options:
        d = boots[o] - boots[winner]
        lo, hi = (float(v) for v in np.percentile(d, [2.5, 97.5]))
        p = 1.0 if o == winner else float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())))
        rows.append({"option": o, "value": point[o], "diff": point[o] - point[winner], "ci_low": lo, "ci_high": hi,
                     "p_value": p, "winner": o == winner, "tied": o != winner and lo <= 0 <= hi,
                     "better_metric": "higher" if higher else "lower"})
    return rows
```

**Verbatim excerpt - two-feature-set re-score (lines 264-277).**

```python
def s_two_sets(ctx, study, names, adopted):
    """Studies 9 and 10: base features vs base + extra columns."""
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    lb, mc = ctx.window()
    full = ctx.training_set(lb, mc)
    df = hw_frame(full)
    y = df["label_hw"].to_numpy()
    base = df[C.FEATURE_COLS].to_numpy()
    if study == "9_onset":
        ends = np.array([F.to_day(r) for r in df["ref_date"]]) - C.GAP
        sets = {names[0]: (base, False),
                names[1]: (np.hstack([base, F.onset_matrix(ctx.store, df["host"].tolist(), ends, lb - C.GAP)]), False)}
    else:
        sets = {names[0]: (base, False), names[1]: (np.hstack([base, df[C.PROFILE_COLS].to_numpy()]), True)}
```

Leak guard: every `s_*` uses development weeks only (`fold_week_splits`, `week_split(...)[2]`, dev memory and
dev-week queries for root cause, the saved fusion folds). The untouched week is never touched in this file.

**Results (copied from 11_significance_results.json).** `n_boot` 1000, `top` 5. Runners-up tied with the winner:
1_windows 4 of 4; 2_predictor 4 of 4; 3_text 3 of 4; 4_kg 0 of 4; 5_fusion 4 of 4; 7_root_cause B 3 of 4;
7_root_cause Cd 0 of 4 (winner "Random-forest proximity (min leaf 1) | k=3 | similarity | prior λ=0.4");
8_calibration 3 of 4; 9_onset 1 of 1 (winner "Base telemetry (135)" value 0.6536510449267461, "Base + onset
(150)" value 0.6574925972808701); 10_profile 0 of 1 (winner "Telemetry + profile (139)" 0.6915092696945326).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/significance.py:264-269 vs onset.py:45 | The docstring promises "re-scored on the SAME development rows the study used" (lines 3-4). For study 9 it uses `hw_frame` (with other-ticket negatives) while study 9 used `hw_rows` (without). Result: base value 0.6537 here vs 0.7244 in study 9, and onset is **ahead** here (+0.0038) but behind in study 9 (-0.0005). The appended T16 block in 9_onset_summary.txt therefore disagrees with the table above it. |
| 2 | Medium | orion_ew/tuning/significance.py:199-201 | In `s_fusion`, `lo`/`hi` are numpy floats, so `tied` is a numpy bool; `save_json` uses `default=str`, so it is stored as the **string** "True"/"False" (5_fusion rows in 11_significance_results.json have types bool and str). final.py:147 tests `if x["tied"]`, and the string "False" is truthy. No wrong output in this run (all 4 fusion runners-up are "True"), but any non-tied option would be listed as tied. |
| 3 | Medium | orion_ew/tuning/significance.py:215-217 | Mode Cd is tested for the board winner (RF proximity), not for the production `mode_c` that study 7 adopted after the extra-table check. The ties shown do not describe the production config. |
| 4 | Medium | orion_ew/tuning/significance.py:34-60 | With two folds, the bootstrap resamples rows inside fixed weeks; week-to-week variance is not in the CI. Ties are likely under-reported for two-week studies. |
| 5 | Low | orion_ew/tuning/significance.py:336-352 | Side effect: rewrites other studies' summary files. If a study is re-run alone (`--only`), its T16 block disappears until study 11 runs again. |
| 6 | Low | orion_ew/tuning/significance.py:107-113 | Predictor winner = first by CV AUC; if an optional library were adopted by the 0.02 rule, the tested "winner" would differ from the decision. Not triggered (libraries not installed). |
| 7 | Low | orion_ew/tuning/significance.py:85-97 | `s_windows` refits with `profile=False` and the default predictor - consistent with study 1, but means different rows than study 1 reported (only rows common to all 5 windows; "n_rows" stored). |
| 8 | Low | orion_ew/tuning/significance.py:116-131, 207-240 | Heavy: retrains top-5 text models and rebuilds all root-cause cases; duplicates fold logic of studies 3, 4, 7 instead of sharing it. |

### orion_ew/tuning/final.py

**Header.** 162 lines (read 1-162, last line reached). Last modified 2026-10-11 (after the 10 Oct tuning run).
Study 6: scores the previous product configuration and the tuned configuration once on the untouched week, writes
artifacts/tuned_params.json, and writes the decision record.

**Where it fits.** Study 6, last in run order. Called by run_tuning.py:main (line 59); afterwards run_tuning.py
re-runs the pipeline unless `--no-apply` (lines 62-66). Reads every earlier decision from `ctx.decisions` and the
saved JSONs of studies 1, 2, 3, 4, 5, 7, 8, 9, 10, 11. Calls `CAL.inner_oof`, `CAL.CalibratedModel`, `CAL.cutoffs`,
`CAL.cal_metrics`, `E.build_predictor`, `M.tier_report`, and common.py helpers.

**Reads / writes.**
* Reads outputs/tuning/{1_windows, 2_predictor, 3_text, 4_kg, 5_fusion, 7_root_cause, 8_calibration, 9_onset,
  10_profile, 11_significance}_results.json (lines 88-92, 113, 130-131, 137, 143).
* Writes **artifacts/tuned_params.json** (`C.TUNED`, lines 60-65): `generated_at`, every key of `ctx.decisions`
  except `fusion`, and `provenance`.
* Writes outputs/tuning/6_final_summary.txt (line 160) and an identical copy outputs/tuning/0_TUNING_SUMMARY.txt
  (line 161). No results JSON for this study.

**Constants and config used.**

| Item | Value | Where |
|---|---|---|
| Previous configuration | window 30 / 7; Random Forest n_estimators 400, max_depth 20, max_features sqrt, min_samples_leaf 5, class_weight balanced (hard-coded copy of the config defaults) | lines 20-23 |
| Previous scoring | raw score; cut-offs "cumulative" from week-blocked OOF on development weeks; no profile | lines 33-40 |
| Tuned scoring | `ctx.decisions` window, predictor, calibration, profile; calibrator and cut-offs learned from 5-fold inner OOF on all development rows | lines 41-45 |
| Tier targets | `C.TIER_PRECISION` (0.80 / 0.60 / 0.40) through `CAL.cutoffs` | orion_ew/calibration.py |
| Adoption rule | none: tuned_params.json is written whatever the untouched-week result | lines 60-65 |

**Functions and classes.**

| Name (signature) | Lines | What it does |
|---|---|---|
| `score_config(ctx, window, pred, calib=None, profile=False)` | 26-51 | Builds the device-health frame for `window`, fits `pred` on all development rows, and scores the untouched week. With `calib=None` it uses raw scores and learns cumulative cut-offs from week-blocked OOF scores. Otherwise it fits the chosen calibrator on 5-fold inner OOF of the development rows, scores the test week through it, and learns cut-offs with the chosen rule. Returns test-week AUC, AP, P@10/25/50/100, Brier, ECE and a tier report. |
| `run(ctx)` | 54-162 | Scores previous and tuned configurations, writes tuned_params.json, then writes the report: comparison table, tiers on the untouched week, the numbered decision record (1-5, 7a-7c, 9, 10), the statistical-ties list from study 11, and item 8 (calibration). Writes 6_final and 0_TUNING summaries. Returns both score dicts. |

**Verbatim excerpt - calibration fitting for the final check (lines 26-45).**

```python
def score_config(ctx, window, pred, calib=None, profile=False):
    """calib=None: previous product rule (raw score, cut-offs from week-blocked OOF, cumulative precision)."""
    df = hw_frame(ctx.training_set(window["lookback"], window["min_coverage"]))
    dev, test, dev_weeks, test_week = week_split(df)
    x, y, wk = model_matrix(df, profile), df["label_hw"].to_numpy(), df["week"].to_numpy()
    fit = lambda a, b: E.build_predictor(pred, profile=profile).fit(a, b)   # noqa: E731
    base = fit(x[dev], y[dev])
    if calib is None:
        s = base.predict_proba(x[test])[:, 1]
        oof = np.full(len(y), np.nan)
        for w in dev_weeks:
            hold, rest = dev & (wk == w), dev & (wk != w)
            oof[hold] = fit(x[rest], y[rest]).predict_proba(x[hold])[:, 1]
        ok = ~np.isnan(oof)
        tiers = CAL.cutoffs("cumulative", y[ok], oof[ok])
    else:
        oof, folds = CAL.inner_oof(x[dev], y[dev], fit)
        cm = CAL.CalibratedModel(calib["method"], base, oof, y[dev], folds)
        s = cm.score(x[test])
        tiers = CAL.cutoffs(calib["tiers"], y[dev], cm.calibrated_oof(oof, folds), s)
```

**Verbatim excerpt - writing the production settings (lines 54-65).**

```python
def run(ctx):
    ctx.log("[tune final] final comparison on the untouched week")
    tuned = {"window": ctx.decisions["window"], "predictor": ctx.decisions["predictor"]}
    prev = score_config(ctx, PREVIOUS["window"], PREVIOUS["predictor"])
    new = score_config(ctx, tuned["window"], tuned["predictor"], ctx.decisions.get("calibration"), use_profile(ctx))
    ctx.log(f"    previous config AUC {prev['auc']:.4f} -> tuned config AUC {new['auc']:.4f}")

    params = {"generated_at": datetime.now().isoformat(timespec="seconds"), **ctx.decisions,
              "provenance": "run_tuning.py - see outputs/tuning/*_summary.txt for the evidence behind each choice"}
    params.pop("fusion", None)
    with open(C.TUNED, "w") as f:
        json.dump(params, f, indent=2, default=str)
```

Leak guard: both configurations are fit on `dev` rows only; the untouched week is scored once per configuration.
Nothing from the test-week scores flows into `params`.

**Results (copied from outputs/tuning/0_TUNING_SUMMARY.txt / 6_final_summary.txt, untouched week 2026-W37).**

| Configuration | AUC | AP | P@10 | P@25 | P@50 | P@100 | Brier | ECE |
|---|---|---|---|---|---|---|---|---|
| Previous | 0.6783 | 0.2361 | 50% | 64% | 64% | 52% | 0.0733 | 0.0785 |
| Tuned | 0.7084 | 0.2577 | 80% | 72% | 60% | 56% | 0.0667 | 0.0066 |

Tiers: Critical and High flagged 0 for both; Elevated previous cut-off 0.560, test precision 61%, 31 flagged;
tuned cut-off 0.271, test precision 55%, 98 flagged. artifacts/tuned_params.json `generated_at`
`2026-10-10T13:51:44` equals the summary's "Generated" time.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/tuning/final.py:156-159 | Decision-record item 8 says the calibration has the "lowest development Brier of 8 methods". It does not: beta (0.06510285785333797) and cv_isotonic (0.06511257569007024) are lower than platt (0.06523447613260502); platt won by the 1% tie rule (calibration.py:91). Item 8 also says "smallest development precision shortfall", but the rule is "within 0.01 of the smallest, then most flagged". |
| 2 | Medium | orion_ew/tuning/final.py:113-129 | Item 7a prints the mode-Cd board winner, but study 7 replaced `mode_c` with the extra-table config (item 7c). The record does not say which one production uses; the 7a untouched numbers (acc@1 34.0%, acc@3 77.2%) are not production's. |
| 3 | Medium | outputs/tuning/6_final_summary.txt:36-37 vs outputs/tuning/0_TUNING_SUMMARY.txt:36-37 | The two files should be identical copies (lines 160-161) but differ: 6_final says the KG was chosen by accuracy "on the untouched week"; 0_TUNING says "on the development weeks; the untouched week is reported only", matching the current code (lines 106-109). 0_TUNING_SUMMARY.txt was modified 2026-10-11 16:59 while its "Generated" stamp is 2026-10-10 13:51:44, so it was edited after the run; 6_final still carries the old wording. kg.py (modified 2026-10-04) selects on development folds, so the old wording was the error, not the selection. |
| 4 | Medium | orion_ew/tuning/final.py:57-58 | Previous (30/7 window) and tuned (21/14 window) are scored on different test-week device sets, so the AUC gain is not a paired comparison on the same devices. Device counts are computed (line 47) but not printed or saved. |
| 5 | Medium | orion_ew/tuning/final.py:31 | The final check uses the tuned 400-tree model; production uses 2000 trees (orion_ew/config.py lines 171-175). The reported untouched numbers are for a close relative of the production model, not the production model. |
| 6 | Low | orion_ew/tuning/final.py:60-65 | No gate: tuned_params.json is written even if "Tuned" lost on the untouched week. This is by design (the week must not choose), but the report should say the check is informational. |
| 7 | Low | orion_ew/tuning/final.py:147 | `if x["tied"]` is truthy for the string "False" written by significance.py for fusion rows (see significance.py note 2). |
| 8 | Low | orion_ew/tuning/final.py:20-23 | `PREVIOUS` duplicates config defaults by hand; drifts if the defaults change. |
| 9 | Low | orion_ew/tuning/final.py:111, 121, 135, 141 | Hard-coded text: "16 methods", "25-fold", "top-1 and top-3 are at least the baseline's" (ignores `constraint_met`), "needs +0.02". Item 8 is printed after the ties section, out of order. |
| 10 | Low | orion_ew/tuning/final.py:160-161 | No results JSON for study 6; its numbers exist only as text. |

**Could not verify:**
* Who or what edited outputs/tuning/0_TUNING_SUMMARY.txt on 2026-10-11 (file timestamps only).


