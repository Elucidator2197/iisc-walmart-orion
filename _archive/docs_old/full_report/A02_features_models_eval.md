# A02 - Features, models and evaluation (sections 6-8)

Built from the code and the result files (read-only, 2026-10-11). Paths are relative to the repository root.

## 6. Features

The predictor sees one row per device. The row holds 135 telemetry statistics (15 metrics x 9 statistics) over a
window of daily telemetry, plus 4 device-profile codes. Every number below comes from the code or from a result
file named next to it.

### 6.1 Which value wins: code default, tuned value, production value

`orion_ew/config.py` holds the code defaults. At import it reads `artifacts/tuned_params.json` and overwrites some of
them. Tuning studies set `ORION_IGNORE_TUNED=1`, so they start from the defaults and never get the 2,000-tree bump.

`orion_ew/config.py:load_tuned` and the override lines (lines 157-177):

```python
def load_tuned():
    # Tuning studies set ORION_IGNORE_TUNED=1 so they always start from the untuned defaults.
    if TUNED.exists() and not os.environ.get("ORION_IGNORE_TUNED"):
        with open(TUNED) as f:
            return json.load(f)
    return {}


_T = load_tuned()
LOOKBACK = _T.get("window", {}).get("lookback", LOOKBACK)
MIN_COVERAGE = _T.get("window", {}).get("min_coverage", MIN_COVERAGE)
PREDICTOR = _T.get("predictor", PREDICTOR)
# P12: more trees only average away split randomness (retrain-noise SD 0.005 -> 0.002, same mean AUC). Production
# only; tuning studies keep their grids (they set ORION_IGNORE_TUNED and compare like with like).
STABLE_TREES = 2000
if not os.environ.get("ORION_IGNORE_TUNED") and "clf__n_estimators" in PREDICTOR.get("params", {}):
    PREDICTOR = {**PREDICTOR, "params": {**PREDICTOR["params"],
                                         "clf__n_estimators": max(PREDICTOR["params"]["clf__n_estimators"],
                                                                  STABLE_TREES)}}
TEXT_MODEL_CFG = _T.get("text_model", TEXT_MODEL_CFG)
CALIBRATION = _T.get("calibration", CALIBRATION)
```

Feature settings (model settings are in section 7.1):

| Setting | Code default (`orion_ew/config.py`) | `artifacts/tuned_params.json` | Production | Which wins and why |
|---|---|---|---|---|
| `LOOKBACK` | 30 (line 49) | `window.lookback` = 21 | 21 | Tuned, line 166. Study 1 chose 21 d / 14 d, CV AUC 0.6401 vs 0.6252 for 30 d / 7 d (`outputs/tuning/1_windows_summary.txt`, DECISION). |
| `GAP` | 3 (line 50) | no key | 3 | Default; never tuned. |
| `MIN_COVERAGE` | 7 (line 64) | `window.min_coverage` = 14 | 14 | Tuned, line 167 (same study 1 decision). |
| `ONSET` | `False` (line 185, `.get(..., False)`) | `features.onset` = false | off | Tuned value = default. Study 9: "Mean development gain -0.0005 (required +0.02) ... NOT ADOPTED" (`outputs/tuning/9_onset_summary.txt`, line 45). |
| `PROFILE` | `False` (line 195, `.get(..., False)`) | `features.profile` = true | on | Tuned, line 195. Study 10: "Mean development gain +0.0379 (required +0.02); better on both weeks: True. ADOPTED" (`outputs/tuning/10_profile_summary.txt`, line 27). |
| `EXCLUDE_VIRTUAL` (D10) | `True` (line 59) | no key | `True` | Default. |
| `OTHER_TICKETS_AS_NEGATIVES` (D11) | `True` (line 63) | no key | `True` | Default. |
| `LABEL_END` | `"2026-09-13"` (line 56) | no key | same | Default. |
| `LEAD_TIME_WIDTH` / `LEAD_TIME_GAPS` | 14 / [1, 3, 7, 14] (lines 51-52) | no key | same | Default; used only by the lead-time sweep. |

`artifacts/model_card.json` confirms the production window: `"window": {"lookback_days": 21, "gap_days": 3,
"min_coverage_days": 14}`.

### 6.2 Window and gap: the exact days used

`orion_ew/features.py:TelemetryStore.window` (lines 65-68). Both bounds are inclusive:

```python
    def window(self, host, end_day, span):
        days, vals = self.index[host]
        m = (days >= end_day - span) & (days <= end_day)
        return days[m], vals[m]
```

`orion_ew/features.py:build_training_set` (lines 213-221) sets the end day and the span:

```python
    end_days = [to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
    rows["coverage_days"] = cov
    keep = cov >= min_coverage
    rows = rows[keep].reset_index(drop=True)
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    feat[C.PROFILE_COLS] = profile_codes(rows["host"], devices)
    iso = rows["ref_date"].dt.isocalendar()
    rows["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
```

So, with `ref` = the reference day (ticket day for positives):

- end day = `ref - GAP`; span = `LOOKBACK - GAP`.
- Days used = `ref - LOOKBACK` ... `ref - GAP`, both included.
- Number of calendar days = `LOOKBACK - GAP + 1`.

| Case | Days used | Calendar days |
|---|---|---|
| Production (LOOKBACK 21, GAP 3) | `ref-21` ... `ref-3` | **19** |
| Code default (LOOKBACK 30, GAP 3) | `ref-30` ... `ref-3` | 28 |
| Not used (the gap) | `ref-2`, `ref-1`, `ref` | 3 |

Check on the data (read-only): `coverage_days` in `artifacts/training_set.parquet` runs from 14 to 19. The maximum,
19, matches the 19-day window. The model card text says "over 18 days" (`orion_ew/model_card.py`, line 81 prints
`C.LOOKBACK - C.GAP`); that is the span, not the number of days (see discrepancies).

```mermaid
flowchart LR
  A["ref-21: first day"] --> B["19 calendar days of telemetry"] --> C["ref-3: last day"] --> D["ref-2, ref-1: gap"] --> E["ref: ticket day"]
```

Where windows are built:

| Place | End day | Span | Calendar days | Coverage gate |
|---|---|---|---|---|
| Training set: `orion_ew/features.py:build_training_set` (lines 213-216) | `ref - GAP` | `LOOKBACK - GAP` = 18 | 19 | `>= MIN_COVERAGE` (14) |
| Daily scoring: `orion_ew/predict.py:run` (lines 98-99) | last telemetry day | 18 | 19 (no gap: the window ends on the scoring day) | 14 |
| Backtest: `orion_ew/backtest.py:population` (lines 65-66) | as-of day S | 18 | 19, ends on S | 14 |
| M5 cohort: `orion_ew/frozen_eval.py:cohort` (lines 59-61) | `ref - GAP` | 18 | 19 | 14 |
| Lead-time sweep: `orion_ew/model.py:lead_time` and `orion_ew/reports.py:lead_time` | `ref - gap` | `LEAD_TIME_WIDTH` = 14 | 15 | `>= MIN_COVERAGE // 2` = 7 |

### 6.3 The 15 metrics

From `orion_ew/config.py` (`METRICS`, lines 67-72; `BAD_LOW`, line 73; `METRIC_LABELS`, lines 75-91).

| Metric | Label | Unit | Worse when |
|---|---|---|---|
| `perf_score` | Performance score | | lower (`BAD_LOW`) |
| `cpu_util` | CPU utilization | % | higher |
| `cpu_kernel` | CPU kernel time | % | higher |
| `cpu_queue` | CPU queue length | | higher |
| `mem_util` | Memory utilization | % | higher |
| `mem_pressure` | Memory pressure | | higher |
| `disk_pct` | Disk used | % | higher |
| `disk_free` | Disk free | GB | lower (`BAD_LOW`) |
| `uptime` | Uptime | days | higher |
| `event_total` | Performance events | /day | higher |
| `event_netlat` | Network latency events | /day | higher |
| `event_appcrash` | App-crash events | /day | higher |
| `event_mem` | Memory events | /day | higher |
| `event_netoutage` | Network outage events | /day | higher |
| `crash_count` | Application crashes | /day | higher |

Feature names are `<metric>_<stat>` (`FEATURE_COLS`, line 113): 15 x 9 = 135 columns. With the profile on,
`MODEL_COLS` = 135 + 4 = 139 (line 196). Study 10 names the adopted variant "Telemetry + profile (139)".

### 6.4 The 9 statistics

`STATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum")` (config line 110).
Level stats = mean, min, max, first, last; trend stats = std, delta, slope, cusum (lines 111-112).

`orion_ew/features.py:window_stats`, part 1 (lines 79-101): level stats and delta.

```python
def window_stats(days, vals, sign=SIGN):
    """[n_days x n_metrics] -> flat vector of n_metrics * N_STATS features (NaN if no data)."""
    nm = vals.shape[1]
    out = np.full((nm, N_STATS), np.nan)
    n = len(days)
    if n == 0:
        return out.ravel()
    valid = ~np.isnan(vals)
    cnt = valid.sum(0)
    has = cnt > 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(vals, 0)
        out[:, 0] = mean
        out[:, 1] = np.nanmin(vals, 0)
        out[:, 2] = np.nanmax(vals, 0)
        out[:, 3] = np.nanstd(vals, 0)
        med = np.nanmedian(vals, 0)
    first = vals[np.argmax(valid, 0), np.arange(nm)]
    last = vals[n - 1 - np.argmax(valid[::-1], 0), np.arange(nm)]
    out[:, 4] = np.where(has, first, np.nan)
    out[:, 5] = np.where(has, last, np.nan)
    out[:, 6] = out[:, 5] - out[:, 4]
```

Part 2 (lines 103-121): slope and CUSUM.

```python
    x = (days - days[0]).astype(float)[:, None] * valid
    xm = np.where(has, x.sum(0) / np.maximum(cnt, 1), 0.0)
    vz = np.where(valid, vals, 0.0)
    vm = np.where(has, mean, 0.0)
    dx = np.where(valid, x - xm, 0.0)
    sxx = (dx ** 2).sum(0)
    slope = np.where(sxx > 0, (dx * (vz - vm)).sum(0) / np.where(sxx > 0, sxx, 1), 0.0)
    out[:, 7] = np.where(has, slope, np.nan)

    dev = np.where(valid, sign * (vals - med), 0.0)
    running = np.zeros(nm)
    peak = np.zeros(nm)
    for row in dev:   # sustained deviation in the worse direction vs the device's own median
        running = np.maximum(0.0, running + row)
        peak = np.maximum(peak, running)
    out[:, 8] = np.where(has, peak, np.nan)
    if N_STATS > 9:
        out[:, 9] = onset_stats(vals, sign)
    return out.ravel()
```

Formulas, per metric. $V$ = the window days where the metric is not NaN; $n_V = |V|$; $v_i$ = value on day $i$.

| Stat | Formula | Notes |
|---|---|---|
| mean | $\bar v = \frac{1}{n_V}\sum_{i\in V} v_i$ | `np.nanmean` |
| min / max | $\min_{i\in V} v_i$, $\max_{i\in V} v_i$ | `np.nanmin` / `np.nanmax` |
| std | $\sqrt{\frac{1}{n_V}\sum_{i\in V}(v_i-\bar v)^2}$ | population std (`np.nanstd`, ddof 0) |
| first | value on the earliest day in $V$ | rows are sorted by date (`orion_ew/ingest.py:ingest_telemetry`, line 185) |
| last | value on the latest day in $V$ | |
| delta | last - first | raw direction, no sign flip |
| slope | $\frac{\sum_{i\in V}(x_i-\bar x)(v_i-\bar v)}{\sum_{i\in V}(x_i-\bar x)^2}$ | least-squares slope per calendar day. $x_i$ = days since the first row of the window, so missing days keep their real spacing. $\bar x$ is the mean of $x$ over $V$. Slope = 0 when the denominator is 0 (one valid day). Raw direction, no sign flip. |
| cusum | $S_0=0,\ S_t=\max\!\big(0,\ S_{t-1}+s\,(v_t-\tilde v)\big),\ \text{cusum}=\max_t S_t$ | one-sided CUSUM of the deviation from the window's own median $\tilde v$ (`np.nanmedian`). $s=-1$ for `BAD_LOW` metrics, $+1$ otherwise, so it always grows in the worse direction. NaN days add 0. No slack value $k$ and no outside reference: the median includes the days being summed. |

Every statistic is NaN when the metric has no valid value in the window (`has` is False). If the window has no rows at
all, all 135 values are NaN (line 84-85).

### 6.5 Onset features (off)

Code default: off (`ONSET = _T.get("features", {}).get("onset", False)`, config line 185). Tuned value:
`"onset": false`. Production: off, so `STATS` stays at 9 and line 119 (`if N_STATS > 9`) never runs.

If it were on, config lines 186-190 add a 10th statistic, `onset`, and treat it as a trend stat.
`orion_ew/features.py:onset_stats` (lines 127-143), with `ONSET_DAYS = 3` (line 124):

```python
def onset_stats(vals, sign=SIGN):
    """Per metric: (mean of the last ONSET_DAYS readings - mean of the earlier ones) / the device's own std.

    Positive = getting worse. Measures a problem STARTING, which level stats (current state) cannot.
    """
    nm = vals.shape[1]
    if len(vals) < ONSET_DAYS + 3:
        return np.full(nm, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        recent = np.nanmean(vals[-ONSET_DAYS:], 0)
        before = np.nanmean(vals[:-ONSET_DAYS], 0)
        sd = np.nanstd(vals, 0)
    d = sign * (recent - before)
    out = np.divide(d, sd, out=np.zeros_like(d), where=sd > 0)
    out[np.isnan(d) | np.isnan(sd)] = np.nan
    return out
```

Formula: $\text{onset} = s\,(\text{mean of last 3 rows} - \text{mean of earlier rows}) / \text{std}$; NaN with fewer than 6
rows; 0 when std = 0.

### 6.6 Missing days and missing values

1. **One row per device-day that Orion reported.** `orion_ew/ingest.py:ingest_telemetry` builds one row per
   `(host, day)` in `present` (line 172). Event counts and crash counts are filled with 0 on a reported day (lines
   177-180: `evt.get(("evt", cat), 0.0)`); the other metrics stay NaN when missing. Rows are sorted by host and date
   (line 185).
2. **Missing calendar days are simply absent.** The window holds only the days that exist. Slope uses the real day
   offsets, so gaps do not distort it.
3. **Coverage = rows in the window.** `orion_ew/features.py:feature_matrix` (line 163): `coverage[i] = len(d)`. It
   counts device-days, not non-NaN values of a metric.
4. **Coverage is a gate, not a feature.** Rows with `coverage_days < MIN_COVERAGE` (14) are dropped
   (`build_training_set` line 216; `predict.run` line 99; `backtest.population`; `frozen_eval.cohort` line 61). The
   config comment says so: "density is a quality gate, not a feature" (line 64). `coverage_days` is saved in the
   training set but is not in `MODEL_COLS`. A device not in the store gets coverage 0 and is dropped.
5. **Missing metric values inside a kept window.** All 9 stats of that metric are NaN. The model then fills NaN with
   the training median: `SimpleImputer(strategy="median")` is the first step of every predictor pipeline
   (`orion_ew/estimators.py:predictor_pipeline`, lines 134-140). It is fitted on the training rows only.
6. **Virtual machines (D10)** are removed from the store before any window is built
   (`orion_ew/features.py:TelemetryStore.__init__`, lines 53-54), so they are never trained on or scored.

### 6.7 BAD_LOW sign flip

`SIGN = np.array([-1.0 if m in C.BAD_LOW else 1.0 for m in C.METRICS])` (`orion_ew/features.py`, line 20; the store
builds the same array in `TelemetryStore.__init__`, line 51). `BAD_LOW = {"perf_score", "disk_free"}`.

The sign is used in only two places: the CUSUM deviation (line 112) and the onset difference (line 140). Mean, min,
max, std, first, last, delta and slope keep the raw direction; the trees can split either way on them. Outside the
features, the same idea is repeated by hand in the rule baselines (`low_perf_score` uses sign -1, section 8.13) and in
`orion_ew/predict.py:drivers`. The extra tables (root cause only) use their own `EXTRA_BAD_LOW` (config line 108).

### 6.8 Device-profile codes

Four static attributes (`PROFILE_ATTRS`, config lines 192-193): `model`, `manufacturer`, `chassis_type`,
`operating_system`, saved as `profile_model`, `profile_manufacturer`, `profile_chassis`, `profile_os`.

`orion_ew/features.py:profile_codes` (lines 168-176):

```python
def profile_codes(hosts, devices):
    """[n_hosts x len(PROFILE_COLS)] stable numeric codes (crc32) of each device's static attributes."""
    dev = devices.drop_duplicates("host").set_index("host")
    out = np.zeros((len(hosts), len(C.PROFILE_COLS)))
    for j, attr in enumerate(C.PROFILE_ATTRS.values()):
        vals = pd.Series(list(hosts)).map(dev[attr]).astype("object")
        vals = vals.where(vals.notna(), "unknown").astype(str).str.strip().str.lower()
        out[:, j] = [zlib.crc32(v.encode()) for v in vals]
    return out
```

- The code is the CRC-32 of the trimmed, lower-cased text. A missing value becomes the text "unknown".
- The code is only an ID. Its size means nothing. The model never uses it raw: it is target-encoded first (6.9).
- The 4 codes are the last 4 columns of `MODEL_COLS` (config line 196), which `with_profile` relies on.

### 6.9 Target encoding and how it is cross-fitted

`orion_ew/estimators.py:with_profile` (lines 165-173), called by `build_predictor` when `C.PROFILE` is on:

```python
def with_profile(pipe):
    """Target-encode the device-profile codes (the last len(PROFILE_COLS) columns) before the model.

    TargetEncoder cross-fits during fit, so a training row never sees its own label in its encoding.
    """
    n = len(C.PROFILE_COLS)
    enc = ColumnTransformer([("te", TargetEncoder(target_type="binary", random_state=C.RANDOM_STATE), slice(-n, None))],
                            remainder="passthrough")
    return Pipeline([("profile", enc), ("model", pipe)])
```

How the cross-fitting works:

- Only `target_type` and `random_state` (42) are set. The other settings are scikit-learn defaults. On the installed
  scikit-learn 1.5.2 (system `python3`, read-only check) these are `cv=5`, `shuffle=True`, `smooth="auto"`.
- `Pipeline.fit` calls `ColumnTransformer.fit_transform`, which calls `TargetEncoder.fit_transform`. That method
  cross-fits: the rows are split into 5 shuffled folds (scikit-learn uses `StratifiedKFold` for a binary target), and
  each row's encoding is learned from the other 4 folds. So a training row never sees its own label.
- At scoring time (`transform`) the encoder uses encodings learned on all training rows. An unseen category gets the
  overall target mean.
- The encoder sits inside the model pipeline, so every fit refits it on that fit's rows only: the 5 inner calibration
  fold models (section 7.4), every tuning fold, every backtest as-of model and the W37 evaluation model.
- The `ColumnTransformer` puts the 4 encoded columns first and the 135 telemetry columns after them; order does not
  matter to the trees.
- Known side effect (THESIS_STATUS.md, L19, line 124): "the profile encoder and calibration split rows into folds by
  position", so dropping a few rows can move results. P12 later traced the noise to the Extra Trees random splits
  (section 7.1).

## 7. Models

### 7.1 The predictor: estimator and every hyperparameter

| Setting | Code default (`orion_ew/config.py` lines 148-150, 154) | `artifacts/tuned_params.json` | Production (`artifacts/model_card.json` `params`) | Which wins and why |
|---|---|---|---|---|
| Algorithm | Random Forest | Extra Trees | Extra Trees | Tuned (config line 168 replaces the whole `PREDICTOR` dict). Study 2: "Chosen: Extra Trees ... CV AUC 0.6537. Its untouched-week AUC is 0.6835" (`outputs/tuning/2_predictor_summary.txt`, DECISION). |
| `n_estimators` | 400 | 400 | **2000** | `STABLE_TREES` = 2000 (config lines 171-175): production takes `max(400, 2000)`. Skipped when `ORION_IGNORE_TUNED` is set. |
| `max_depth` | 20 | null (no limit) | None | Tuned. |
| `min_samples_leaf` | 5 | 5 | 5 | Same everywhere. |
| `class_weight` | "balanced" | "balanced" | "balanced" | Same everywhere. |
| `max_features` | "sqrt" | not set | "sqrt" | The tuned dict has no key, so the scikit-learn default for `ExtraTreesClassifier` applies: "sqrt" (read-only check, scikit-learn 1.5.2). The study 2 Extra Trees grid has no `max_features`. |
| `bootstrap`, `criterion`, `min_samples_split` | - | - | False, "gini", 2 | scikit-learn defaults (read-only check). |
| `random_state`, `n_jobs` | - | - | 42, -1 | `orion_ew/estimators.py`, line 56. |
| Missing values | - | - | median imputation | `orion_ew/estimators.py:predictor_pipeline`, line 136. No scaling for trees (scale flag False, line 56). |
| Profile encoding | off | `features.profile` = true | `TargetEncoder` in front | section 6.9. |
| Calibration | `"method": "none"` | `"method": "platt"` | Platt | Tuned (config line 177). Study 8 (`outputs/tuning/8_calibration_summary.txt`). |
| Tier cut-off method | `"tiers": "cumulative"` | `"tiers": "bootstrap"` | bootstrap | Tuned. Used only for the thesis probability tiers; the product uses alert budgets (7.5). |

The estimator registry, `orion_ew/estimators.py` lines 56-58:

```python
    "Extra Trees": (ExtraTreesClassifier(n_jobs=-1, random_state=RS), False,
                    {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
                     "clf__min_samples_leaf": [1, 5], "clf__class_weight": ["balanced", "balanced_subsample"]},
```

`orion_ew/estimators.py:predictor_pipeline` and `build_predictor` (lines 134-140 and 157-162):

```python
def predictor_pipeline(name):
    est, scale, _, _ = PREDICTOR_FAMILIES[name]
    steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    return Pipeline(steps)
```

```python
def build_predictor(cfg=None, profile=None):
    cfg = cfg or C.PREDICTOR
    pipe = predictor_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    if C.PROFILE if profile is None else profile:
        pipe = with_profile(pipe)
    return _with_proba(pipe)
```

`_with_proba` (lines 152-154) adds sigmoid calibration only for models without `predict_proba`; Extra Trees has it,
so nothing is added there.

**Why 2,000 trees.**

- THESIS_STATUS.md, L19 (line 124): "Retrain instability: dropping just 3 of 6,671 healthy rows moves fleet ROC-AUC
  by -0.003 to -0.014 ... Week-to-week comparisons of retrained models need a +/-0.01 allowance until P12 is fixed."
- THESIS_STATUS.md, P12 (line 228): "the noise came from the Extra Trees random splits. Production now uses 2,000
  trees (`config.STABLE_TREES`; retrain-noise SD 0.005 -> 0.002, same mean AUC). Tuning studies keep their grids."
- `outputs/RESULTS_CHANGELOG.md`, "2026-10-09 - 400 -> 2,000 trees (P12 / M0)": W37 ROC-AUC 0.7683 -> 0.7679,
  W37 PR-AUC 0.3048 -> 0.3048 (numbers of that day, before D10/D11).
- `artifacts/model_card.json`: `"params": {"clf__class_weight": "balanced", "clf__max_depth": null,
  "clf__min_samples_leaf": 5, "clf__n_estimators": 2000}`.
- The run that measured the SD 0.005 -> 0.002: NOT FOUND as a result file (only quoted in THESIS_STATUS.md and the
  changelog).

**Class weights.** `class_weight="balanced"` gives each class the weight $w_c = n / (2\,n_c)$. It is recomputed in
every fit. With the row counts of `artifacts/training_set.parquet` (which match the model card):

| Fit | Rows | Positives | Positive weight | Negative weight |
|---|---:|---:|---:|---:|
| Production `hw` model (all labelled weeks) | 12,719 | 949 | 6.701264488935722 | 0.5403143585386576 |
| W37 evaluation model (W35+W36) | 8,522 | 615 | 6.928455284552846 | 0.5388895915012014 |

### 7.2 Targets: `hw` (device health) and `any`

`orion_ew/model.py:target_frame` (lines 31-36):

```python
def target_frame(train, target):
    if target == "hw":   # positives = device-health tickets vs clean controls (+ other-ticket devices, D11)
        if C.OTHER_TICKETS_AS_NEGATIVES:
            return train.reset_index(drop=True), "label_hw"
        return train[(train["label_hw"] == 1) | (train["label_any"] == 0)].reset_index(drop=True), "label_hw"
    return train, "label_any"
```

The rows come from `orion_ew/features.py:build_training_set` (lines 184-204):

```python
    inc = inc[inc["host"].fillna("").str.len() > 0]
    inc = inc[inc["host"].isin(store.index)].sort_values("opened_at")
    # Tickets after the last label day have no matching window; those devices are not clean controls either.
    labelled = inc[inc["opened_at"].dt.normalize() <= from_day(label_last_day(store))]
    first = labelled.groupby("host").first()
    if C.OTHER_TICKETS_AS_NEGATIVES:   # D11: a device-health device is referenced at its first device-health ticket
        hw = labelled[labelled["is_hardware"].astype(bool)].groupby("host").first()
        first = pd.concat([hw, first[~first.index.isin(hw.index)]])
    first = first.reset_index()
    pos = pd.DataFrame({"host": first["host"], "ref_date": first["opened_at"].dt.normalize(),
                        "label_any": 1, "label_hw": first["is_hardware"].astype(int),
                        "issue_type": first["issue_type"], "resolution": first["resolution"],
                        "incident_number": first["number"], "source": "incident"})

    ctrl_hosts = devices.loc[devices["pool"] == "control_pull", "host"]
    ctrl_hosts = sorted(set(ctrl_hosts) - set(inc["host"]))
    rng = np.random.default_rng(C.RANDOM_STATE)
    refs = rng.choice(pos["ref_date"].values, size=len(ctrl_hosts), replace=True)
    neg = pd.DataFrame({"host": ctrl_hosts, "ref_date": pd.to_datetime(refs), "label_any": 0,
                        "label_hw": 0, "issue_type": "None", "resolution": "None",
                        "incident_number": "", "source": "control"})
```

In plain words:

- **One row per device.** A device with any labelled ticket is a ticket device. Under D11 a device that ever has a
  device-health ticket (by 13 Sep) is referenced at its first device-health ticket; other ticket devices at their first
  ticket.
- **`hw` target (primary):** label = `label_hw`. Positives = devices whose reference ticket is device health. Negatives
  = clean controls **plus** devices whose ticket is not device health (D11). So the model learns "device health vs
  no ticket" and "device health vs other ticket".
- **`any` target:** same rows, label = `label_any` (any ticket = 1). Under D11 a device with both kinds of ticket is
  still referenced at its first device-health ticket, also for `any`.
- **Clean controls:** devices from the control pull with no ticket in any pulled SNOW week (line 199 subtracts all
  tickets, not only labelled ones). Their reference dates are drawn with replacement from the ticket devices'
  reference dates, seed 42 (lines 200-201).
- **Label cut-off:** `label_last_day` = min(last telemetry day, `LABEL_END` = 2026-09-13)
  (`orion_ew/features.py:label_last_day`, lines 32-34). Tickets after it are not labels; telemetry after it is used
  only for scoring and the M5 test.
- **Week:** ISO week of the reference date (lines 220-221).

Training rows per week (`artifacts/model_card.json`, `model_card.training_data.weeks`):

| Week | Devices | Device-health | Any ticket |
|---|---:|---:|---:|
| 2026-W35 | 3020 | 230 | 1026 |
| 2026-W36 | 5502 | 385 | 1969 |
| 2026-W37 | 4197 | 334 | 1487 |

Totals (`artifacts/model_card.json`, `data`): `devices_in_training` 12719, `devices_with_ticket` 4482,
`device_health_tickets` 949, `feedback_rows` 0.

### 7.3 Train / test split

`orion_ew/model.py:time_split` (lines 39-44):

```python
def time_split(df):
    # Engineer feedback always trains; the held-out week is chosen from historical tickets only.
    hist = (df["source"] != "feedback").values
    weeks = sorted(df.loc[hist, "week"].unique())
    test = (df["week"] == weeks[-1]).values & hist
    return ~test, test, weeks
```

`orion_ew/model.py:evaluate` (lines 97-107) adds a guard:

```python
def evaluate(df, label, log, name):
    tr, te, weeks = time_split(df)
    hist_tr = tr & (df["source"] != "feedback").values
    assert not (tr & te).any() and weeks[-1] not in set(df.loc[hist_tr, "week"]), "test week reached training/calibration"
    x = model_x(df)
    y = df[label].to_numpy()
    cm, base, learn = calibrated_fit(x[tr], y[tr])
    s = cm.score(x[te])
    raw = base.predict_proba(x[te])[:, 1]
    hist = (df["source"] != "feedback").values[tr]
    tiers = CAL.cutoffs(C.CALIBRATION["tiers"], y[tr][hist], learn[hist], s)
```

Result: train on 2026-W35 + 2026-W36 (8522 rows, 615 device-health), test on 2026-W37 (4197 rows, 334
device-health) (`artifacts/model_card.json`, `targets.hw`).

### 7.4 Calibration: exactly what it is fitted on

`orion_ew/model.py:calibrated_fit` (lines 56-61):

```python
def calibrated_fit(x, y):
    """(calibrated model, raw model, calibrated out-of-fold scores of the training rows for learning cut-offs)."""
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    cm = CAL.CalibratedModel(C.CALIBRATION["method"], base, oof, y, folds)
    return cm, base, cm.calibrated_oof(oof, folds)
```

`orion_ew/calibration.py:inner_oof` (lines 110-117) and `CalibratedModel` (lines 120-134):

```python
def inner_oof(x, y, fit):
    """5-fold out-of-fold scores on the training rows + the fold models (for CV-ensemble calibration)."""
    oof, models = np.zeros(len(y)), []
    for tr, te in StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=C.RANDOM_STATE).split(x, y):
        m = fit(x[tr], y[tr])
        oof[te] = m.predict_proba(x[te])[:, 1]
        models.append((m, te))
    return oof, models


class CalibratedModel:
    """predict_proba() of a base model (or fold ensemble) passed through the chosen calibration."""

    def __init__(self, method, base, oof, y, fold_models):
        self.method = method
        if method in ENSEMBLE:
            cls = ENSEMBLE[method][1]
            self.members = [(m, cls().fit(oof[te], y[te])) for m, te in fold_models]
        else:
            self.base, self.cal = base, POST_HOC[method]().fit(oof, y)

    def score(self, x):
        if self.method in ENSEMBLE:
            return np.mean([c.transform(m.predict_proba(x)[:, 1]) for m, c in self.members], axis=0)
        return self.cal.transform(self.base.predict_proba(x)[:, 1])
```

Platt (`orion_ew/calibration.py`, `_LR.fit` line 42 and `Platt._x` lines 52-53): a logistic regression with
`C=1e6` (almost no penalty) on the raw score itself (not its log-odds): $p = 1/(1+e^{-(a\,s+b)})$.

Step by step:

1. The base Extra Trees model is fitted on **all** training rows.
2. Five more models are fitted on 5 folds of the same rows: `StratifiedKFold(5, shuffle=True, random_state=42)`.
   The folds are random and stratified by label. They are **not** blocked by week.
3. Each training row gets an out-of-fold (OOF) score from the fold model that did not see it.
4. Platt is fitted on these OOF scores against the true labels of the training rows.
5. At scoring time Platt is applied to the **base** model's score. (The fold models, trained on 80% of the rows,
   are used only to make the OOF scores.)

Which rows:

| Model | Training rows (OOF + Platt) | Never seen by the calibrator |
|---|---|---|
| W37 evaluation model (`model.evaluate`) | W35 + W36: 8522 rows | W37 (assert, line 100) |
| Production model (`model.run`, line 237) | all labelled rows W35-W37: 12719 rows | W38 onward |
| Backtest model at as-of S (`backtest.train_as_of`) | rows with reference date <= S | everything scored |

The model card says the same: "5-fold out-of-fold scores of the training weeks (2026-W35, 2026-W36) only; 2026-W37
never reaches the calibrator. The deployed model is recalibrated the same way on all labelled weeks."

Effect on W37 (`artifacts/model_card.json`, `targets.hw.calibration_metrics`):

| | Brier | Log loss | ECE (uniform bins) | ECE (equal-mass bins) | Mean predicted | Observed |
|---|---:|---:|---:|---:|---:|---:|
| Raw score | 0.09083543077064007 | 0.3314272193598047 | 0.14732612277575022 | 0.1473261227757502 | 0.22690677562302203 | 0.07958065284727187 |
| Platt | 0.06657273850423076 | 0.2490218606142758 | 0.006491000814073825 | 0.012397320274674696 | 0.07308965203319803 | 0.07958065284727187 |

`outputs/thesis/results/rq1_core.json` reports ECE with equal-mass (quantile) bins, so its Platt ECE
(0.012397320274674696) equals the card's `ece_mass`.

### 7.5 Alert budgets and the known-problem tier

Settings (`orion_ew/config.py`; no key in `artifacts/tuned_params.json`, so default = production):

| Setting | Value | Line |
|---|---|---|
| `ALERT_CAPACITY` | `[("High", 10), ("Elevated", 50)]` | 122 |
| `KNOWN_PROBLEM` | "Known problem" | 125 |
| `KNOWN_STATES` | `("Open ticket", "Recent ticket")` | 126 |
| `RECENT_TICKET_DAYS` | 14 | 53 |
| `TIER_PRECISION` (thesis only) | Critical 0.80, High 0.60, Elevated 0.40 | 118 |

`orion_ew/model.py:capacity_tiers` (lines 282-295):

```python
def capacity_tiers(risk, known):
    """P2 + P4: tiers are alert budgets, not probability cut-offs. Among devices with no open or recent ticket, the
    top N by risk are High / Elevated (C.ALERT_CAPACITY, cumulative). Devices with an open or recent ticket that score
    at least the last Elevated device are 'Known problem' and do not use the budget. Returns (tiers, edge risk)."""
    risk, known = np.asarray(risk, float), np.asarray(known, bool)
    tier = np.full(len(risk), "Normal", dtype=object)
    new = np.flatnonzero(~known & ~np.isnan(risk))
    new = new[np.argsort(-risk[new], kind="stable")]
    for name, n in reversed(C.ALERT_CAPACITY):
        tier[new[:n]] = name
    budget = new[:C.ALERT_CAPACITY[-1][1]]
    edge = float(risk[budget[-1]]) if len(budget) else np.inf
    tier[known & (risk >= edge)] = C.KNOWN_PROBLEM
    return tier, edge
```

`known` comes from `orion_ew/predict.py:ticket_status` (lines 69-77) and line 149:

```python
def ticket_status(inc, now):
    inc = inc[inc["host"].fillna("").str.len() > 0]
    last = inc.groupby("host").agg(last_ticket=("opened_at", "max"), tickets=("number", "count"))
    active = inc[inc["state"].isin(C.ACTIVE_STATES)].groupby("host")["number"].first()
    last["open_ticket"] = active
    recent = now - pd.Timedelta(days=C.RECENT_TICKET_DAYS)
    last["status"] = np.where(last["open_ticket"].notna(), "Open ticket",
                              np.where(last["last_ticket"] >= recent, "Recent ticket", "Earlier ticket"))
    return last
```

```python
    alerts["tier"], edge = M.capacity_tiers(alerts["risk"], alerts["status"].isin(C.KNOWN_STATES))
```

In plain words, for each scoring run (one run = one day):

- "New" devices = no open ticket and no ticket of any kind in the last 14 days.
- High = the top 10 new devices by calibrated risk. Elevated = new devices ranked 11 to 50 (cumulative budget of 50).
- The edge = the risk of the 50th new device.
- Known problem = a device with an open or recent ticket (any ticket type) whose risk is at least the edge. It does
  not use the budget.
- Everything else is Normal. Devices with NaN risk are never alerted.
- Ties: `np.argsort(..., kind="stable")` keeps the input order for equal risks. The input is the alert table already
  sorted by risk (`predict.run`, `sort_values("risk", ascending=False)`).

Budget precision on W37 (`artifacts/model_card.json`, `targets.hw.budget_tiers`; 7 days; 95% stratified bootstrap
with 1000 resamples, `orion_ew/model.py:budget_precision`, lines 298-310; this ranks all W37 test rows, with no
known-problem removal):

| Tier | Alerts / day | Sample precision (CI) | Sample recall | Fleet precision (CI) | Fleet recall |
|---|---:|---|---:|---|---:|
| High | 10 | 0.6 (0.5-0.7146428571428568) | 0.12574850299401197 | 0.12630783833790127 (0.07962302928072258-0.21316445512960655) | 0.05089820359281437 |
| Elevated | 50 | 0.25142857142857145 (0.21714285714285714-0.29714285714285715) | 0.2634730538922156 | 0.056945227569073754 (0.03664032485655829-0.11640134121336) | 0.06287425149700598 |

The thesis probability tiers (bootstrap cut-offs on calibrated OOF scores, `orion_ew/calibration.py:cutoffs`, lines
209-235) are still computed and stored. Model card, W37: Critical and High have no cut-off (`threshold: null`, 0
flagged); Elevated threshold 0.284325887695007, training precision 0.3954802259887006, W37 precision
0.5520833333333334 on 96 devices. Production cut-offs (all labelled weeks): High 0.5996965213099102, Elevated
0.22934656416153362, Critical none. The product does not use them for tiers.

### 7.6 The "any ticket" model

Same estimator, same hyperparameters, same Platt calibration, same rows; only the label is `label_any`
(`target_frame`, line 36). It is trained in the same loop (`model.run`, line 229) and saved as `models["any"]`. The
product scores it as `risk_any` (`orion_ew/predict.py:run`, line 106). It does not drive tiers or alerts.

`artifacts/model_card.json`, `targets.any` (W35+W36 -> W37): `n_train` 8522, `pos_train` 2995, `n_test` 4197,
`pos_test` 1487, `base_rate` 0.3543006909697403, `auc` 0.8221744665328296, `avg_precision` 0.6793185827646171,
P@25 0.92 (lift 2.5966644250168125).

### 7.7 How the production model is retrained on all labelled weeks

`orion_ew/model.py:run` (lines 229-252):

```python
    for target in ("hw", "any"):
        df, label = target_frame(train, target)
        res, (x_te, y_te, raw_te, prob_te, eval_model) = evaluate(df, label, log, target)
        if target == PRIMARY:
            log("  lead-time sweep (device-health target)")
            res["lead_time"] = lead_time(store, df, label, log)
            export_predictions(df, label, raw_te, prob_te, log)
        x_all, y_all = model_x(df), df[label].to_numpy()
        final, _, learn = calibrated_fit(x_all, y_all)
        # Production cut-offs are learned on every labelled week, not only the training weeks.
        hist = (df["source"] != "feedback").to_numpy()
        prod_tiers[target] = CAL.cutoffs(C.CALIBRATION["tiers"], y_all[hist], learn[hist])
        res["production_tiers"] = prod_tiers[target]
        (res["top_features"], res["importance_by_metric"],
         res["importance_ci"]) = importances(eval_model, x_te, y_te)
        res["importance_method"] = (f"Permutation: ROC-AUC drop on {res['test_week']} when a metric's features are "
                                    "shuffled (model trained on the earlier weeks)")
        res["n_rows"] = int(len(df))
        res["n_positive"] = int(df[label].sum())
        card["targets"][target] = res
        models[target] = final

    joblib.dump({"models": models, "feature_cols": C.FEATURE_COLS, "tiers": prod_tiers[PRIMARY],
                 "tier_method": C.CALIBRATION["tiers"], "calibration": C.CALIBRATION["method"]}, C.MODEL, compress=3)
```

```mermaid
flowchart TD
  T["training_set.parquet: W35-W37, labels <= LABEL_END (13 Sep)"] --> E["evaluate: fit W35+W36 (+ Platt on their 5-fold OOF)"]
  E --> R["score W37 -> model card metrics, eval exports"]
  T --> P["calibrated_fit on ALL rows (12,719): base model + 5-fold OOF + Platt"]
  P --> M["artifacts/model.joblib: models hw and any"]
  M --> S["predict.run: score every device on the last telemetry day"]
```

- The model that is reported on W37 (trained on W35+W36) is **not** the model that is deployed.
- The deployed model is refitted on every labelled row (W35-W37, 12719 rows, 949 device-health), with the same
  settings and a fresh Platt fit on its own 5-fold OOF scores.
- Feedback rows always train (`time_split`); there were 0 (`artifacts/model_card.json`, `data.feedback_rows`).

### 7.8 Model card headline numbers

`artifacts/model_card.json` (`generated_at` 2026-10-10T13:54:06; `algorithm` Extra Trees; `tuned` true). Target
`hw`, train 2026-W35 + 2026-W36, test 2026-W37.

| Field | Value |
|---|---|
| `n_train` / `pos_train` | 8522 / 615 |
| `n_test` / `pos_test` | 4197 / 334 |
| `base_rate` | 0.07958065284727187 |
| `auc` | 0.7137203718372211 |
| `avg_precision` | 0.2632630755647633 |
| `calibration_method` | Platt (sigmoid on score) |
| `tier_method` | Bootstrap median (200 resamples) |
| `ablation` | Levels only 0.6778643076260112; Trends only 0.6332494214263681; All features 0.7137203718372211 |

Precision at k (`targets.hw.precision_at_k`):

| k | Precision | Lift |
|---:|---:|---:|
| 10 | 0.8 | 10.052694610778444 |
| 25 | 0.76 | 9.550059880239521 |
| 50 | 0.62 | 7.7908383233532925 |
| 100 | 0.56 | 7.03688622754491 |
| 200 | 0.365 | 4.586541916167664 |

Lead time (`targets.hw.lead_time`; 14-day window ending N days before the reference date, retrained per N):

| Days ahead | AUC | P@25 |
|---:|---:|---:|
| 1 | 0.7275379347440247 | 0.8 |
| 3 | 0.7196634429820142 | 0.8 |
| 7 | 0.719554936205766 | 0.64 |
| 14 | 0.700976505364074 | 0.64 |

The `model_card` block of the same file (written by `orion_ew/model_card.py`, `card_generated` 2026-10-10T15:08:13)
repeats the W37 sample metrics from `outputs/thesis/results/rq1_core.json` (section 8.14).

## 8. Evaluation machinery

### 8.1 The weeks and their roles

```mermaid
flowchart LR
  W35["W35"] -- "selection fold" --> W36["W36"]
  W36 -- "selection fold" --> W35
  W3536["W35 + W36"] -- "locked test, report only" --> W37["W37 (locked)"]
  F["Frozen model: labels to 13 Sep, frozen 9 Oct"] -- "prospective test" --> P["W38-W41 (14 Sep - 10 Oct, W41 partial)"]
```

| Role | Weeks | Who uses it | What may be chosen on it |
|---|---|---|---|
| Selection | W35 -> W36 and W36 -> W35 | tuning studies, ablation | every setting |
| Locked | W35 + W36 -> W37 | `model.evaluate`, `reports.rq1_core`, ablation, lead time | nothing (report only) |
| Prospective | W38-W41 | `frozen_eval` (M5), `fleet_new_weeks` (F6), `outcomes` (B8) | nothing; no labels after 13 Sep reach any training |

### 8.2 Selection folds (W35 -> W36, W36 -> W35)

`orion_ew/tuning/common.py:week_split` and `blocked_folds` (lines 53-63):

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

The studies pass only the development rows to `blocked_folds` (for example `orion_ew/tuning/predictor.py:run`
line 24 uses `d = df[dev]`). So with two development weeks there are exactly two folds: train W36 -> test W35, and
train W35 -> test W36. W37 is never in a fold.

`orion_ew/ablation.py:selection_folds` (lines 50-57) builds the same two folds plus the locked one:

```python
def selection_folds(df):
    """[(name, train mask, test mask)]: both cross-week folds over the selection weeks, then the locked week."""
    weeks = sorted(df["week"].unique())
    dev, test = weeks[:-1], weeks[-1]
    folds = [(f"{a} -> {b}", (df["week"] == a).to_numpy(), (df["week"] == b).to_numpy())
             for a in dev for b in dev if a != b]
    folds.append((f"{'+'.join(dev)} -> {test}", df["week"].isin(dev).to_numpy(), (df["week"] == test).to_numpy()))
    return folds, test
```

The second return value is the test **week** (e.g. "2026-W37"), not the fold name.

The pipeline also writes the two cross-week predictions to `artifacts/eval/oof_predictions.parquet`
(`orion_ew/model.py:export_predictions`, lines 176-186):

```python
    test_name = weeks[-1].split("-")[-1].lower()
    frame(tr, te, raw, prob, f"{'+'.join(weeks[:-1])} -> {weeks[-1]}").to_parquet(
        C.EVAL / f"{test_name}_predictions.parquet", index=False)
    parts = []
    for w in weeks[:-1]:
        trm = hist & ~te & (df["week"] != w).to_numpy()
        tem = hist & (df["week"] == w).to_numpy()
        cm, base, _ = calibrated_fit(x[trm], y[trm])
        others = "+".join(sorted(set(df.loc[trm, "week"])))
        parts.append(frame(trm, tem, base.predict_proba(x[tem])[:, 1], cm.score(x[tem]), f"{others} -> {w}"))
    pd.concat(parts, ignore_index=True).to_parquet(C.EVAL / "oof_predictions.parquet", index=False)
```

Week-pair stability (`outputs/thesis/results/stability.csv`, from `orion_ew/reports.py:stability`; 95% CI stratified
bootstrap, 2000):

| Train -> test | Positives | Negatives | ROC-AUC (CI) | PR-AUC (CI) | Base rate |
|---|---:|---:|---|---|---:|
| 2026-W35 -> 2026-W36 | 385 | 5117 | 0.6976718805915602 (0.6714362869883682-0.7243561441489915) | 0.17670082162786718 (0.1497984910891108-0.21461210660053456) | 0.06997455470737914 |
| 2026-W36 -> 2026-W35 | 230 | 2790 | 0.68835904628331 (0.653518466573165-0.7212482858033349) | 0.1661447428416638 (0.13880204349211245-0.21168123412617362) | 0.076158940397351 |
| 2026-W35+2026-W36 -> 2026-W37 | 334 | 3863 | 0.7137203718372211 (0.6859153941663656-0.7403365027645976) | 0.2632630755647633 (0.2225844738230163-0.3108403145801804) | 0.07958065284727187 |

### 8.3 The locked week (W37)

- Split: `model.time_split` (section 7.3). Training = W35 + W36 (8522 rows); test = W37 (4197 rows, 334 positives).
- The guard in `model.evaluate` (line 100) stops the run if W37 rows reach training or calibration.
- `export_predictions` writes `artifacts/eval/w37_predictions.parquet` with the raw score, the Platt probability, the
  baselines and the runner-up, all fitted on W35 + W36 rows only. Device IDs are hashed (`anonymise.key`).
- `reports.rq1_core`, `capacity`, `stability` read these files; they never retrain.

### 8.4 The prospective weeks (W38-W41) and the frozen model

- Frozen model: `artifacts/frozen/2026-09-13/` (`orion_ew/frozen_eval.py`, line 29). Its card: Extra Trees,
  `n_estimators` 2000, window `{"lookback_days": 21, "gap_days": 3, "min_coverage_days": 7}`, W37 AUC
  0.7678529760982913 (`artifacts/frozen/2026-09-13/model_card.json`). It was trained before D10, D11 and the
  14-day coverage retune.
- Period: `PERIOD = ("2026-09-14", "2026-10-10")` (line 30). No label from these weeks reaches training, tuning or
  calibration (`LABEL_END` = 2026-09-13).
- The current production model is also scored on these weeks, but the report marks it "secondary, post-hoc" because
  D10, D11 and the retune were decided after an early look at W40 (`outputs/thesis/results/m5_frozen_new_weeks.md`,
  "How to read this report").

### 8.5 Bootstrap

`orion_ew/evaluation.py:bootstrap_ci` (lines 126-157):

```python
def bootstrap_ci(metric: Callable, y, s, n_boot: int = 2000, alpha: float = 0.05,
                 stratified: bool = True, seed: int = SEED, weights=None):
    """Percentile bootstrap CI for metric(y, s[, sample_weight]).

    Stratified resampling keeps the number of positives fixed, which matters
    when there are only a few hundred of them.
    """
    y, s = _as_arrays(y, s)
    rng = np.random.default_rng(seed)
    pos = np.flatnonzero(y == 1)
    neg = np.flatnonzero(y == 0)
    w = None if weights is None else np.asarray(weights, dtype=float)

    def call(idx):
        if w is None:
            return metric(y[idx], s[idx])
        return metric(y[idx], s[idx], sample_weight=w[idx])

    point = call(np.arange(len(y)))
    vals = []
    for _ in range(n_boot):
        if stratified:
            idx = np.concatenate([rng.choice(pos, len(pos), replace=True),
                                  rng.choice(neg, len(neg), replace=True)])
        else:
            idx = rng.integers(0, len(y), len(y))
            if y[idx].min() == y[idx].max():
                continue
        vals.append(call(idx))
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"value": float(point), "ci_low": float(lo), "ci_high": float(hi),
            "n_boot": len(vals)}
```

`SEED` = `config.RANDOM_STATE` = 42 (`orion_ew/evaluation.py`, lines 62-65).

| Where | Resamples | Stratified? | Seed | Interval |
|---|---:|---|---:|---|
| `EV.auc_with_ci`, `EV.pr_auc_with_ci` (rq1 headline, compare table) | 2000 | yes (positives and negatives resampled separately) | 42 | percentile 2.5-97.5 |
| rq1 subgroups and pooled out-of-sample AUC (`reports.rq1_core`) | 1000 | yes | 42 | percentile |
| `EV.paired_bootstrap` (ablation dPR-AUC) | 2000 | yes | 42 | percentile of the difference; p = 2 x min(share <= 0, share >= 0) |
| `EV.precision_at_capacity` (fleet capacity) | 2000 (rq1, capacity, F6) | yes | 42 | percentile |
| `model.budget_precision` (model card budgets) | 1000 | yes | 42 | percentile |
| `backtest.assess` | 2000, `new` group only | yes, by label x pool (`strata = y * 2 + is_ctrl`) | 42 | percentile (`np.nanpercentile`) |
| Fleet PR-AUC (`pr_auc_with_ci` with `neg_fraction`) | 2000 | yes; the fleet weights travel with the rows | 42 | percentile |

Every call starts a new generator with seed 42, so two calls on the same `y` draw the same resamples.

### 8.6 DeLong

`orion_ew/evaluation.py:_fast_delong` and `delong_test` (lines 195-233):

```python
def _fast_delong(scores_2d, y):
    """scores_2d: (n_models, n_samples). Returns AUCs and their covariance."""
    y = np.asarray(y).astype(int)
    order = np.argsort(-y, kind="mergesort")  # positives first
    preds = np.asarray(scores_2d, dtype=float)[:, order]
    m = int(y.sum())
    n = len(y) - m
    if m == 0 or n == 0:
        raise ValueError("need both classes for AUC")
    k = preds.shape[0]
    tx = np.empty((k, m))
    ty = np.empty((k, n))
    tz = np.empty((k, m + n))
    for r in range(k):
        tx[r] = stats.rankdata(preds[r, :m])
        ty[r] = stats.rankdata(preds[r, m:])
        tz[r] = stats.rankdata(preds[r])
    aucs = tz[:, :m].sum(axis=1) / m / n - (m + 1.0) / 2.0 / n
    v01 = (tz[:, :m] - tx) / n
    v10 = 1.0 - (tz[:, m:] - ty) / m
    sx = np.atleast_2d(np.cov(v01))
    sy = np.atleast_2d(np.cov(v10))
    return aucs, sx / m + sy / n


def delong_test(y, s1, s2):
    """Two-sided DeLong test that two correlated ROC-AUCs are equal."""
    y, s1 = _as_arrays(y, s1)
    _, s2 = _as_arrays(y, s2)
    aucs, cov = _fast_delong(np.vstack([s1, s2]), y)
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    diff = aucs[0] - aucs[1]
    if var > 1e-15:
        z = diff / math.sqrt(var)
        p = 2 * stats.norm.sf(abs(z))
    else:  # identical rankings: no difference to test
        z, p = 0.0, 1.0 if abs(diff) < 1e-12 else 0.0
    return {"auc_1": float(aucs[0]), "auc_2": float(aucs[1]),
            "diff": float(diff), "z": float(z), "p_value": float(p)}
```

- Fast DeLong (Sun and Xu 2014). Ties get mid-ranks (`rankdata`).
- Single AUC: `auc_with_ci` adds a DeLong interval AUC +/- 1.96 x SE, clipped to [0, 1] (lines 160-170).
- Paired test: two-sided z test on the difference, with the covariance of the two AUCs.
- Used by: `EV.compare_scores` (each score vs the reference, the model in rq1), `ablation._delong_delta` (95% CI of a
  variant minus the full model, lines 43-47), `frozen_eval.table` (p vs the frozen model).

### 8.7 Wilson interval

`orion_ew/evaluation.py:wilson_ci` (lines 113-123):

```python
def wilson_ci(k: int, n: int, alpha: float = 0.05):
    """Wilson score interval for a proportion k/n (good for small n like P@25)."""
    if n == 0:
        return (float("nan"), float("nan"))
    z = stats.norm.ppf(1 - alpha / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo, hi = max(0.0, centre - half), min(1.0, centre + half)
    return (float(round(lo, 12)), float(round(hi, 12)))
```

Two-sided 95% ($z = \Phi^{-1}(0.975)$). Used for precision at k (`EV.precision_at_k`), tier precision
(`EV.tier_report`, `backtest.tier_rows`) and the sample rows of the capacity curve (`reports.capacity`). A separate
one-sided 90% lower bound ($z$ = 1.2816, `orion_ew/calibration.py:_wilson_low`, lines 168-171) exists only for the
"wilson" tier method, which study 8 did not choose.

### 8.8 Fleet weights

The test set is case-control: every ticket device plus a sample of clean controls. To speak about the whole fleet,
each clean control is weighted by how many fleet devices it stands for.

`orion_ew/evaluation.py:_class_weights` and `effective_neg_fraction` (lines 87-106):

```python
def _class_weights(y, neg_fraction: Optional[float], pos_fraction: float = 1.0):
    """Per-row weights that turn the case-control sample back into the fleet.

    Each sampled negative stands for 1/neg_fraction fleet devices; each
    positive for 1/pos_fraction (1.0 when every positive device is included).
    neg_fraction may be per row (D11: other-ticket negatives are all included, fraction 1).
    """
    if neg_fraction is None:
        return np.ones(len(y))
    nf = np.asarray(neg_fraction, dtype=float)
    if not ((0 < nf) & (nf <= 1)).all() or not (0 < pos_fraction <= 1):
        raise ValueError("sampling fractions must be in (0, 1]")
    return np.where(np.asarray(y) == 1, 1.0 / pos_fraction, 1.0 / nf)


def effective_neg_fraction(y, neg_fraction):
    """One sampling fraction for all negatives (sampled / fleet devices they stand for), for prior shift."""
    neg = np.asarray(y) == 0
    nf = np.broadcast_to(np.asarray(neg_fraction, dtype=float), neg.shape)
    return float(neg.sum() / (1.0 / nf[neg]).sum())
```

`orion_ew/reports.py:fleet_fraction` and `fleet_rows` (lines 39-68):

```python
def fleet_fraction(n_neg):
    """Share of one week's eligible no-ticket fleet that the week's sampled negatives stand for.

    Each control appears in ONE reference week, but in deployment every fleet device is scored every week, so the
    week's negatives are compared with the whole eligible fleet (devices passing the same min-coverage filter).
    """
    if not C.FLEET_NO_TICKET_DEVICES:
        return None, {}
    tr = pd.read_parquet(C.TRAINING_SET, columns=["host", "label_any"])
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    ticketed = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    clean = set(dev.loc[dev["pool"] == "control_pull", "host"]) - ticketed
    eligible_share = float(tr.loc[tr["label_any"] == 0, "host"].isin(clean).sum() / len(clean))
    eligible_fleet = C.FLEET_NO_TICKET_DEVICES * eligible_share
    info = {"fleet_orion_devices": C.FLEET_ORION_DEVICES, "fleet_no_ticket": C.FLEET_NO_TICKET_DEVICES,
            "eligible_share": eligible_share, "eligible_fleet": eligible_fleet, "negatives_in_week": int(n_neg),
            "neg_fraction": n_neg / eligible_fleet}
    return n_neg / eligible_fleet, info


def fleet_rows(y, other=None):
    """(control fraction, per-row negative fractions, info). D11: other-ticket negatives are all in the sample,
    so they stand for themselves (fraction 1); only the clean controls are a sample of the no-ticket fleet."""
    y = np.asarray(y)
    other = np.zeros(len(y), bool) if other is None else np.asarray(other, bool) & (y == 0)
    nf, info = fleet_fraction(int(((y == 0) & ~other).sum()))
    if nf is None:
        return None, None, info
    info["other_ticket_negatives"] = int(other.sum())
    return nf, np.where(other, 1.0, nf), info
```

Formulas:

$$\text{eligible share} = \frac{\#\{\text{training-set clean controls}\}}{\#\{\text{clean controls pulled}\}},\qquad
f = \frac{n_{\text{clean controls in the test week}}}{N_{\text{no-ticket}} \times \text{eligible share}}$$

Row weights: device-health positive = 1; other-ticket negative (D11) = 1; clean control = $1/f$.
$N_{\text{no-ticket}}$ = `FLEET_ORION_DEVICES - FLEET_TICKET_DEVICES` = 367,084 - 2,781 (`orion_ew/config.py`, lines
134-136; the fleet count from `scripts/fleet_count.sql`, 27 Jul - 13 Sep).

Values for W37 (`outputs/thesis/results/rq1_core.json`, `fleet`):

| Key | Value |
|---|---|
| `fleet_orion_devices` | 367084 |
| `fleet_no_ticket` | 364303 |
| `eligible_share` | 0.8449938448912597 |
| `eligible_fleet` | 307833.7926754206 |
| `negatives_in_week` (clean controls) | 2710 |
| `neg_fraction` = f | 0.008803451942189528 |
| `other_ticket_negatives` (weight 1) | 1153 |

`rq1_core.md` prints this as "negative sampling fraction 0.0088 (each control = 114 fleet devices)".

Other places use the same idea with their own counts:

| Place | f | Source |
|---|---|---|
| Backtest, as-of S | controls scored at S / ($N_{\text{no-ticket}}$ x share of controls with >= 14 days at S, VM controls counted as ineligible) | `orion_ew/backtest.py:population`, lines 68-81; "1 control =" 49 (30 Aug) and 110 (6 Sep) fleet devices (`backtest.md`, Populations) |
| F6, W38-W41 | controls in cohort / ($N_{\text{no-ticket}}$ x controls in cohort / clean pulled) = clean pulled / $N_{\text{no-ticket}}$ | `orion_ew/fleet_new_weeks.py:fleet_weights`, lines 26-39; `neg_fraction` 0.026757945995503744, one control = 37.37207632334838 (`fleet_new_weeks.json`) |

In F6 the eligible share cancels out, so f is simply 9748 / 364303.

### 8.9 Prior-shift correction

`orion_ew/evaluation.py:prior_shift_adjust` (lines 281-290):

```python
def prior_shift_adjust(p, neg_fraction: float, pos_fraction: float = 1.0):
    """Turn probabilities calibrated on the case-control sample into fleet terms.

    Sample odds = fleet odds * pos_fraction / neg_fraction, so
    fleet odds = sample odds * neg_fraction / pos_fraction (Saerens et al., 2002).
    Ranking is unchanged; only the probability values move.
    """
    p = np.clip(np.asarray(p, dtype=float), 1e-12, 1 - 1e-12)
    odds = p / (1 - p) * (neg_fraction / pos_fraction)
    return odds / (1 + odds)
```

$$\text{odds}_{\text{fleet}} = \text{odds}_{\text{sample}} \times \frac{f_{\text{eff}}}{1},\qquad
f_{\text{eff}} = \frac{n_{\text{neg}}}{\sum_{\text{neg}} 1/f_i}$$

In `reports.rq1_core` it is applied to the Platt probabilities with `effective_neg_fraction(y, nfw)`, which merges the
clean controls (f) and the other-ticket negatives (1) into one fraction. It is reported only; the product shows the
sample-calibrated risk. Result (`outputs/thesis/results/rq1_core.md`, Fleet scale): "Mean fleet probability after
prior-shift correction: 0.00109 (sample-calibrated mean 0.0731)". Fleet base rate: 0.001079785154793897
(`rq1_core.json`, `pr_auc.fleet_base_rate`).

### 8.10 Capacity: precision at N alerts a day

`orion_ew/evaluation.py:_desc_order` (lines 257-261), the shared tie-break (fixed by B2, 11 Oct):

```python
def _desc_order(s, seed: int = SEED):
    """Indices by descending score; ties broken at random (fixed seed), never by row order (rows are often
    stored positives first, which would favour positives among tied scores)."""
    s = np.asarray(s)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))
```

`orion_ew/evaluation.py:_capacity_precision` and `precision_at_capacity` (lines 326-357):

```python
def _capacity_precision(y, s, w, budgets):
    order = _desc_order(s)
    cw, cpos = np.cumsum(w[order]), np.cumsum((w * y)[order])
    idx = np.minimum(np.searchsorted(cw, budgets, side="left"), len(cw) - 1)
    return cpos[idx] / cw[idx], cpos[idx]


def precision_at_capacity(y, s, n_days: int, alerts_per_day: Iterable[int] = (5, 10, 20, 50),
                          neg_fraction: Optional[float] = None, n_boot: int = 0, seed: int = SEED):
    """Precision if the support team can work N alerts a day for n_days.

    Uses the fleet weighting when neg_fraction is given, so 'N a day' means
    N real fleet devices, not N rows of the sample. n_boot > 0 adds a
    stratified-bootstrap 95% CI (needed at fleet scale, where each sampled
    negative stands for many devices).
    """
    y, s = _as_arrays(y, s)
    w = _class_weights(y, neg_fraction)
    alerts_per_day = list(alerts_per_day)
    budgets = np.array(alerts_per_day) * n_days
    prec, tp = _capacity_precision(y, s, w, budgets)
    total_pos = (w * y).sum()
    out = pd.DataFrame({"alerts_per_day": alerts_per_day, "alerts_total": budgets, "precision": prec,
                        "recall": tp / total_pos, "true_alerts_per_day": tp / n_days,
                        "fleet_weighted": neg_fraction is not None})
    if n_boot:
        rng = np.random.default_rng(seed)
        pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
        boots = np.array([_capacity_precision(y[i], s[i], w[i], budgets)[0] for i in (
            np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]) for _ in range(n_boot))])
        out["ci_low"], out["ci_high"] = np.percentile(boots, [2.5, 97.5], axis=0)
    return out
```

In plain words:

- Budget = N a day x number of days (7 for W37, 27 for W38-W41).
- Walk down the ranking adding row weights until the total reaches the budget (`searchsorted`, `side="left"`: the
  first row where the running weight is at least the budget).
- Precision = weighted positives / weighted rows up to that point. Recall = weighted positives / all weighted
  positives. True alerts a day = weighted positives / days.
- At fleet scale one clean control weighs about 114 devices, so the walk can jump far past the budget (see the note
  below the table).

`outputs/thesis/results/capacity.csv` (W37, 7 days; sample CIs = Wilson, fleet CIs = stratified bootstrap 2000):

| Scale | N / day | Alerts total | Precision | Recall | True alerts / day | CI |
|---|---:|---:|---:|---:|---:|---|
| sample | 5 | 35 | 0.6285714285714286 | 0.0658682634730539 | 3.142857142857143 | 0.463369368436-0.768341804966 |
| sample | 10 | 70 | 0.6 | 0.12574850299401197 | 6.0 | 0.482937964774-0.706657422744 |
| sample | 20 | 140 | 0.45714285714285713 | 0.19161676646706588 | 9.142857142857142 | 0.376869917312-0.539704899863 |
| sample | 50 | 350 | 0.25142857142857145 | 0.2634730538922156 | 12.571428571428571 | 0.208843648625-0.299410696188 |
| sample | 100 | 700 | 0.1957142857142857 | 0.4101796407185629 | 19.571428571428573 | 0.168017257359-0.226732803665 |
| fleet | 5 | 35 | 0.12630783833790127 | 0.05089820359281437 | 2.4285714285714284 | 0.08024612365912046-0.7428571428571429 |
| fleet | 10 | 70 | 0.12630783833790127 | 0.05089820359281437 | 2.4285714285714284 | 0.08024612365912046-0.21304602461205432 |
| fleet | 20 | 140 | 0.14225580175831296 | 0.059880239520958084 | 2.857142857142857 | 0.04791539760664351-0.21304602461205432 |
| fleet | 50 | 350 | 0.056945227569073754 | 0.06287425149700598 | 3.0 | 0.03623436671338616-0.11743109024800831 |
| fleet | 100 | 700 | 0.05521507512478339 | 0.12275449101796407 | 5.857142857142857 | 0.02667520553796207-0.07318359955911509 |

Note on the fleet rows at 5 and 10 a day: they are identical. Recall 0.05089820359281437 x 334 = 17 positives, and
17 / 0.12630783833790127 = 134.6 weighted devices. So both budgets (35 and 70) stop on the same row: the first clean
control in the ranking (weight about 114) carries the running total from below 35 to about 135.
`outputs/thesis/results/rq1_fleet_precision.csv` shows the same thing for the top 25, 50 and 100 fleet devices (all
stop at sample row 22, fleet precision 0.12630783833790127).

### 8.11 Backtests (`orion_ew/backtest.py`)

"Run the product as it would have run on an earlier day." `plans` and `train_as_of` (lines 40-55):

```python
def plans(train, last_day):
    """[(as_of, horizon)]: Sundays whose label window ends by the last telemetry day and with enough positives."""
    hw = train.loc[(train["source"] == "incident") & (train["label_hw"] == 1), "ref_date"]
    out = []
    for h in HORIZONS:
        for s in pd.date_range(train["ref_date"].min(), F.from_day(last_day), freq="W-SUN"):
            if F.to_day(s) + h <= last_day and (hw <= s).sum() >= MIN_TRAIN_POS:
                out.append((s, h))
    return out


def train_as_of(train, s):
    df, label = M.target_frame(train[(train["source"] != "feedback") & (train["ref_date"] <= s)], "hw")
    x, y = M.model_x(df), df[label].to_numpy()
    cm, _, learn = M.calibrated_fit(x, y)
    return cm, df, y, learn
```

`population` (lines 58-87):

```python
def population(store, inc, devices, trained_hosts, s, h):
    """Scored devices with features at S, label, group and fleet weight."""
    day = F.to_day(s)
    tick_hosts = sorted(inc["host"].unique())
    clean = sorted(set(devices.loc[devices["pool"] == "control_pull", "host"]) & set(store.index) - set(tick_hosts))
    hosts = np.array(tick_hosts + clean)
    is_ctrl = np.r_[np.zeros(len(tick_hosts), bool), np.ones(len(clean), bool)]
    x, cov = F.feature_matrix(store, list(hosts), [day] * len(hosts), C.LOOKBACK - C.GAP)
    ok = cov >= C.MIN_COVERAGE
    # D10: excluded virtual controls are not in the store; they count as ineligible, as in reports.fleet_fraction.
    n_vm = len(set(devices.loc[devices["pool"] == "control_pull", "host"]) - set(tick_hosts) - set(store.index)
               & F.virtual_hosts()) if C.EXCLUDE_VIRTUAL else 0
    eligible_share = float(ok[is_ctrl].sum() / (is_ctrl.sum() + n_vm))
    keep = ok & ~np.isin(hosts, list(trained_hosts))
    hosts, is_ctrl, x = hosts[keep], is_ctrl[keep], x[keep]

    hwd = inc.loc[inc["is_hardware"].astype(bool), ["host", "opened_at"]].assign(d=lambda t: t["opened_at"].dt.normalize())
    label = set(hwd.loc[(hwd["d"] > s) & (hwd["d"] <= s + pd.Timedelta(days=h)), "host"])
    known = set(hwd.loc[(hwd["d"] > s - pd.Timedelta(days=KNOWN_DAYS)) & (hwd["d"] <= s), "host"])
    older = set(hwd.loc[hwd["d"] <= s - pd.Timedelta(days=KNOWN_DAYS)), "host"]) - known
    group = np.where(np.isin(hosts, list(known)), "known", np.where(np.isin(hosts, list(older)), "older", "new"))
    n_ctrl = int(is_ctrl.sum())
    frac = n_ctrl / (C.FLEET_NO_TICKET_DEVICES * eligible_share) if C.FLEET_NO_TICKET_DEVICES else None
    w = np.where(is_ctrl, 1 / frac, 1.0) if frac else np.ones(len(hosts))
    feat = pd.DataFrame(x, columns=C.FEATURE_COLS)
    xm = np.hstack([x, F.profile_codes(hosts, devices)]) if C.PROFILE else x
    info = {"ticket_devices_scored": int((~is_ctrl).sum()), "controls_scored": n_ctrl,
            "controls_eligible_share": eligible_share, "neg_fraction": frac,
            "older_ticket_devices_excluded": int((group == "older").sum())}
    return hosts, xm, feat, np.isin(hosts, list(label)).astype(int), group, w, is_ctrl, info
```

The rules, in plain words:

| Item | Rule | Code |
|---|---|---|
| As-of dates | Sundays from the first reference date; the label window must end by the last label day (`label_last_day`, <= 13 Sep); at least `MIN_TRAIN_POS` = 50 device-health positives with reference date <= S | `plans`, lines 40-48 |
| Horizons | `HORIZONS = (7, 14)` days | line 27 |
| Runs that exist | 30 Aug +7d, 6 Sep +7d (= "A"), 30 Aug +14d (= "B") | `outputs/thesis/results/backtest.md`, Populations |
| Training | all non-feedback rows with reference date <= S, D11 target, Platt on 5-fold OOF | `train_as_of`, lines 51-55 |
| Scored devices | every ticket device (any ticket, any pulled week) + clean controls with >= 14 days at S, minus the clean controls used in training | `population`, lines 61-72 |
| Window | 19 days ending on S (no gap) | line 65 |
| Label | device-health ticket opened in (S, S + h] | line 75 |
| Groups | `known` = device-health ticket in (S - 14, S]; `older` = device-health ticket on or before S - 14 (not reported); `new` = the rest | lines 76-78; `KNOWN_DAYS = 14` (line 28) |
| Fleet weight | ticket devices 1; clean controls 1 / f (see 8.8) | lines 79-81 |
| CIs | stratified bootstrap 2000 over label x pool, `new` group only | `assess`, lines 103-114; `run`, line 168 |
| Baselines | `BL.scores` fitted on the as-of training rows; ROC-AUC and PR-AUC, weighted | `run`, lines 155-156 and 176-180 |

Populations (`outputs/thesis/results/backtest.md`):

| Backtest | As-of | Horizon | Train rows | Train positives | Ticket devices scored | Controls scored | 1 control = |
|---|---|---:|---:|---:|---:|---:|---|
| 30 Aug +7d | 2026-08-30 | 7 | 3020 | 230 | 10697 | 6249 | 49 fleet devices |
| A: 06 Sep +7d | 2026-09-06 | 7 | 8522 | 615 | 10839 | 2783 | 110 fleet devices |
| B: 30 Aug +14d | 2026-08-30 | 14 | 3020 | 230 | 10697 | 6249 | 49 fleet devices |

Ranking, `new` group (`outputs/thesis/results/backtest.md`, Ranking):

| Backtest | Scale | Devices | Positives | Base rate | ROC-AUC | PR-AUC | x random |
|---|---|---:|---:|---|---|---|---|
| 30 Aug +7d | sample | 16717 | 384 | 0.02297 | 0.651 (0.625-0.680) | 0.0471 (0.0396-0.0594) | 2.0 |
| 30 Aug +7d | fleet | 317808 | 384 | 0.00121 | 0.753 (0.729-0.777) | 0.0065 (0.0048-0.0127) | 5.4 |
| A: 06 Sep +7d | sample | 13001 | 334 | 0.02569 | 0.647 (0.616-0.678) | 0.0706 (0.0558-0.0942) | 2.7 |
| A: 06 Sep +7d | fleet | 317558 | 334 | 0.00105 | 0.745 (0.718-0.771) | 0.0196 (0.0099-0.0415) | 18.6 |
| B: 30 Aug +14d | sample | 16717 | 716 | 0.04283 | 0.660 (0.640-0.680) | 0.0982 (0.0861-0.1158) | 2.3 |
| B: 30 Aug +14d | fleet | 317808 | 716 | 0.00225 | 0.755 (0.736-0.773) | 0.0151 (0.0111-0.0276) | 6.7 |

Against baselines, `new` group, point estimates (`backtest.md`, "Against baselines"):

| Backtest | Scale | Model ROC | Model PR | HW-model rate ROC | HW-model rate PR | Logistic ROC | Logistic PR | Disk % ROC | Disk % PR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 Aug +7d | sample | 0.6515 | 0.0471 | 0.6361 | 0.0462 | 0.5426 | 0.0260 | 0.5515 | 0.0314 |
| 30 Aug +7d | fleet | 0.7526 | 0.0065 | 0.7126 | 0.0075 | 0.5968 | 0.0017 | 0.4583 | 0.0014 |
| A: 06 Sep +7d | sample | 0.6471 | 0.0706 | 0.6323 | 0.0580 | 0.5516 | 0.0306 | 0.5724 | 0.0325 |
| A: 06 Sep +7d | fleet | 0.7449 | 0.0196 | 0.7450 | 0.0089 | 0.5925 | 0.0016 | 0.4525 | 0.0010 |
| B: 30 Aug +14d | sample | 0.6601 | 0.0982 | 0.6425 | 0.0868 | 0.5487 | 0.0482 | 0.5454 | 0.0541 |
| B: 30 Aug +14d | fleet | 0.7545 | 0.0151 | 0.7142 | 0.0138 | 0.6027 | 0.0032 | 0.4489 | 0.0023 |

`backtest._stats` sorts with `np.argsort(-p, kind="mergesort")` (line 92), not the shared `_desc_order`. The model's
scores are continuous; the baselines are scored there only with ROC-AUC / PR-AUC, which handle ties themselves.

### 8.12 M5: the frozen model on W38-W41 (`orion_ew/frozen_eval.py`)

Cohort, `cohort` (lines 35-68):

```python
def cohort(store, log=print):
    inc = pd.read_parquet(C.INCIDENTS)
    inc = inc[inc["host"].fillna("").isin(store.index)]
    devices = pd.read_parquet(C.DEVICES)
    lo, hi = pd.Timestamp(PERIOD[0]), pd.Timestamp(PERIOD[1]) + pd.Timedelta(days=1)
    inp = inc[(inc["opened_at"] >= lo) & (inc["opened_at"] < hi)].sort_values("opened_at")
    hw_hosts = set(inp.loc[inp["is_hardware"].astype(bool), "host"])
    first_hw = inp[inp["is_hardware"].astype(bool)].groupby("host").first().reset_index()
    first_other = inp[~inp["host"].isin(hw_hosts)].groupby("host").first().reset_index()
    cand = pd.concat([first_hw.assign(group="y"), first_other.assign(group="other")], ignore_index=True)
    # No ticket of any kind in the RECENT_TICKET_DAYS before the reference ticket: a new warning, not a known problem.
    t = inc[["host", "opened_at"]].merge(cand[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    cand = cand[~cand["host"].isin(recent)]
    pos = pd.DataFrame({"host": cand["host"], "ref_date": cand["opened_at"].dt.normalize(), "group": cand["group"]})
    ctrl = sorted(set(devices.loc[devices["pool"] == "control_pull", "host"]) - set(inc["host"]))
    rng = np.random.default_rng(C.RANDOM_STATE)
    refs = pos.loc[pos["group"] == "y", "ref_date"].values
    neg = pd.DataFrame({"host": ctrl, "ref_date": pd.to_datetime(rng.choice(refs, len(ctrl))), "group": "control"})
    rows = pd.concat([pos, neg], ignore_index=True)
    rows["y"] = (rows["group"] == "y").astype(int)
    iso = rows["ref_date"].dt.isocalendar()
    rows["week"] = "W" + iso["week"].astype(str)
    x, cov = F.feature_matrix(store, rows["host"].tolist(), [F.to_day(r) - C.GAP for r in rows["ref_date"]],
                              C.LOOKBACK - C.GAP)
    keep = cov >= C.MIN_COVERAGE
    rows = rows[keep].reset_index(drop=True)
    rows = pd.concat([rows, pd.DataFrame(x[keep], columns=C.FEATURE_COLS)], axis=1)
    xm = np.hstack([x[keep], F.profile_codes(rows["host"], devices)])
    n = rows["group"].value_counts()
    log(f"  W38-W41 cohort: {n.get('y', 0)} device-health, {n.get('other', 0):,} other-ticket, "
        f"{n.get('control', 0):,} clean controls ({int((~keep).sum())} dropped for < {C.MIN_COVERAGE} days)")
    return rows, xm, devices
```

- Positives (`y`): first device-health ticket in 14 Sep - 10 Oct; no ticket of any kind in the 14 days before it.
- Other-ticket negatives: first ticket in the period is not device health, no device-health ticket in the period,
  no ticket in the 14 days before.
- Clean controls: control-pull devices with no ticket in any pulled SNOW week; reference dates drawn from the
  positives' dates, seed 42.
- Window and gate: the production window (19 days ending 3 days before the reference date), >= 14 days.
- Cohort size (`outputs/thesis/results/fleet_new_weeks.md`): 1,250 device-health, 5,535 other-ticket, 8,225 clean
  controls.
- Contrasts (`CONTRASTS`, line 93): "vs clean controls", "vs other tickets", "vs everyone". 95% bootstrap CI (2000)
  and DeLong p vs the frozen model (`table`, lines 96-107). Also by week, on devices the frozen model never saw, and a
  D11 check (3 seeds).

The four scores, `scores` (lines 71-90):

```python
def scores(rows, xm, devices):
    frozen = joblib.load(FROZEN / "model.joblib")["models"]["hw"]
    current = M.load()["models"]["hw"]
    train = pd.read_parquet(C.TRAINING_SET)
    train = M.target_frame(train[train["source"] != "feedback"], "hw")[0]
    model_of = devices.drop_duplicates("host").set_index("host")["model"]
    hw_tr = train["host"].map(model_of).fillna("unknown").astype(str).to_numpy()
    hw_te = rows["host"].map(model_of).fillna("unknown").astype(str).to_numpy()
    # B2: the same baseline fitted only on what was known at freeze time (the frozen model's own training set).
    old = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "training_set.parquet")
    old = old[(old["source"] != "feedback") & ((old["label_hw"] == 1) | (old["label_any"] == 0))]
    old_model = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "devices.parquet").drop_duplicates("host") \
        .set_index("host")["model"]
    hw_old = old["host"].map(old_model).fillna("unknown").astype(str).to_numpy()
    return {"Frozen model (13 Sep, before S0)": frozen.predict_proba(xm)[:, 1],
            "Current model (D10 + D11, retuned, labels <= 13 Sep)": current.predict_proba(xm)[:, 1],
            "Hardware-model ticket rate": BL.scores(train, rows, train["label_hw"].to_numpy(), hw_tr,
                                                    hw_te)["base_hw_model_rate"],
            "Hardware-model ticket rate, frozen-time (fair baseline for the frozen model)":
                BL.scores(old, rows, old["label_hw"].to_numpy(), hw_old, hw_te)["base_hw_model_rate"]}
```

The two hardware-model rate baselines:

| Baseline | Fitted on | Negatives | Hardware model of training rows | Goes with |
|---|---|---|---|---|
| "Hardware-model ticket rate" | current `artifacts/training_set.parquet`, all labelled weeks W35-W37 (labels <= 13 Sep), non-feedback | clean controls + other-ticket devices (D11) | current `devices.parquet` | current model |
| "..., frozen-time" (B2) | `artifacts/pre_s0/training_set.parquet` (the frozen model's own set; 11,941 devices per `m5_frozen_new_weeks.md`) | clean controls only (`label_hw == 1` or `label_any == 0`) | `artifacts/pre_s0/devices.parquet` | frozen model (fair comparison) |

In both, test devices get their hardware model from the current `devices.parquet`; a missing model becomes the
category "unknown".

Results, all devices (`outputs/thesis/results/m5_frozen_new_weeks.md`, "All devices"):

| Contrast | Score | Pos | Neg | ROC-AUC (95% CI) | PR-AUC (base) | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs clean controls | Frozen model | 1250 | 8225 | 0.692 (0.676-0.706) | 0.305 (base 0.132) | - |
| vs clean controls | Current model | 1250 | 8225 | 0.749 (0.735-0.762) | 0.358 (base 0.132) | 1.54e-16 |
| vs clean controls | HW-model rate | 1250 | 8225 | 0.736 (0.723-0.749) | 0.313 (base 0.132) | 1.96e-08 |
| vs clean controls | HW-model rate, frozen-time | 1250 | 8225 | 0.682 (0.666-0.696) | 0.268 (base 0.132) | 0.101 |
| vs other tickets | Frozen model | 1250 | 5535 | 0.603 (0.585-0.620) | 0.284 (base 0.184) | - |
| vs other tickets | Current model | 1250 | 5535 | 0.557 (0.538-0.577) | 0.268 (base 0.184) | 6.85e-07 |
| vs other tickets | HW-model rate | 1250 | 5535 | 0.558 (0.539-0.577) | 0.249 (base 0.184) | 2.02e-05 |
| vs other tickets | HW-model rate, frozen-time | 1250 | 5535 | 0.609 (0.590-0.628) | 0.287 (base 0.184) | 0.434 |
| vs everyone | Frozen model | 1250 | 13760 | 0.656 (0.640-0.671) | 0.177 (base 0.083) | - |
| vs everyone | Current model | 1250 | 13760 | 0.672 (0.657-0.687) | 0.190 (base 0.083) | 0.0373 |
| vs everyone | HW-model rate | 1250 | 13760 | 0.664 (0.650-0.679) | 0.165 (base 0.083) | 0.328 |
| vs everyone | HW-model rate, frozen-time | 1250 | 13760 | 0.653 (0.637-0.668) | 0.159 (base 0.083) | 0.6 |

Fleet scale on the same weeks (`orion_ew/fleet_new_weeks.py`, `N_DAYS = 27`, budgets 10 and 50 a day; one control
= 37.37207632334838 fleet devices; `outputs/thesis/results/fleet_new_weeks.md`):

| Score | Role | Fleet PR-AUC (CI) | / base rate | Fleet precision @ 10/day (CI) | Fleet precision @ 50/day (CI) |
|---|---|---|---|---|---|
| Frozen model | primary (clean test) | 0.0175 (0.0140-0.0258) | 4.4x | 0.073 (0.018-0.153) | 0.073 (0.053-0.093) |
| Current model | secondary (post-hoc) | 0.0253 (0.0198-0.0373) | 6.4x | 0.107 (0.039-0.189) | 0.086 (0.059-0.102) |
| HW-model rate | baseline | 0.0162 (0.0130-0.0222) | 4.1x | 0.096 (0.042-0.184) | 0.071 (0.053-0.085) |
| HW-model rate, frozen-time | baseline | 0.0126 (0.0104-0.0165) | 3.2x | 0.067 (0.021-0.104) | 0.070 (0.043-0.085) |

Fleet base rate over the period: 0.00398 (`fleet_new_weeks.md`).

### 8.13 Baselines: exact definitions and where each is fitted

`orion_ew/baselines.py` (lines 12-31):

```python
# Single rules on the last window value, signed so that higher = riskier.
RULES = {"disk_pct": ("disk_pct_last", 1.0), "low_perf_score": ("perf_score_last", -1.0),
         "app_crashes": ("crash_count_last", 1.0)}
SMOOTH = 20   # m-estimate: a hardware model needs ~20 devices before its own rate outweighs the overall rate


def scores(train, test, y_train, hw_train, hw_test):
    """{'base_<name>': scores for test rows}. hw_* = hardware model per row."""
    out = {"base_random": np.random.default_rng(C.RANDOM_STATE).random(len(test))}
    for name, (col, sign) in RULES.items():
        out[f"base_{name}"] = sign * test[col].fillna(np.nanmedian(train[col])).to_numpy(float)
    lr = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                       LogisticRegression(max_iter=3000, class_weight="balanced"))
    out["base_logreg"] = lr.fit(train[C.FEATURE_COLS].to_numpy(), y_train).predict_proba(
        test[C.FEATURE_COLS].to_numpy())[:, 1]
    prior = float(np.mean(y_train))
    g = pd.DataFrame({"m": hw_train, "y": y_train}).groupby("m")["y"].agg(["sum", "count"])
    rate = (g["sum"] + SMOOTH * prior) / (g["count"] + SMOOTH)
    out["base_hw_model_rate"] = pd.Series(hw_test).map(rate).fillna(prior).to_numpy(float)
    return out
```

| Baseline | Exact definition |
|---|---|
| Random | uniform random numbers, seed 42 |
| Rule: disk used % | `disk_pct_last` (last valid value in the window); NaN -> training median |
| Rule: low performance score | `-perf_score_last`; NaN -> training median |
| Rule: app crashes | `crash_count_last`; NaN -> training median |
| Logistic regression | the 135 telemetry features only (no profile); median imputation, standard scaling, `LogisticRegression(max_iter=3000, class_weight="balanced")`, other settings scikit-learn defaults (C = 1.0) |
| Hardware-model ticket rate | m-estimate per hardware model: $\hat r_m = \frac{\text{pos}_m + 20\,\bar y}{n_m + 20}$, $\bar y$ = training positive rate. A model not seen in training gets $\bar y$. `SMOOTH` = 20 is a fixed choice; a study that tuned it: NOT FOUND. |
| Runner-up model | best other family of study 2: Random Forest with `class_weight=balanced_subsample, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=200` (`outputs/tuning/2_predictor_summary.txt`, CHOSEN SETTINGS PER FAMILY), built with the profile encoder, no `STABLE_TREES` bump (`orion_ew/model.py:runner_up` lines 136-145, used at lines 169-171) |

Where the hardware-model rate (and the other baselines) are fitted:

| Place | Fitted on | Scored on | Missing hardware model |
|---|---|---|---|
| `reports.rq1_core` via `model.export_predictions.frame` (line 167) | W35 + W36 rows of the D11 training set | W37 | training: NaN rows dropped by `groupby`; test: NaN -> prior |
| rq1 out-of-fold file (same function, lines 180-185) | the other selection week (W36 for W35, W35 for W36) | W35, W36 | same |
| `backtest.run` (lines 155-156) | as-of training rows (reference date <= S) | backtest population at S | same |
| `frozen_eval.scores` | current set W35-W37, or the pre-S0 set (frozen-time) | M5 cohort | "unknown" category |
| `fleet_new_weeks` | not refitted: reads both columns from `artifacts/eval/m5_new_weeks_predictions.parquet` | M5 cohort, fleet-weighted | as M5 |
| `orion_ew/outcomes.py:fleet_scores` (lines 49-57) | own copy of the formula on the pre-S0 set (clean controls only), `BL.SMOOTH` | every device, every day 14 Sep - last telemetry day | "unknown" category |

`orion_ew/outcomes.py:fleet_scores` (lines 49-57):

```python
    old = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "training_set.parquet")
    old = old[(old["source"] != "feedback") & ((old["label_hw"] == 1) | (old["label_any"] == 0))]
    om = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "devices.parquet").drop_duplicates("host").set_index("host")["model"]
    y = old["label_hw"].to_numpy()
    g = pd.DataFrame({"m": old["host"].map(om).fillna("unknown").astype(str), "y": y}).groupby("m")["y"] \
        .agg(["sum", "count"])
    rate = (g["sum"] + BL.SMOOTH * y.mean()) / (g["count"] + BL.SMOOTH)
    cur = devices.drop_duplicates("host").set_index("host")["model"]
    df["hw_rate"] = df["host"].map(cur).fillna("unknown").astype(str).map(rate).fillna(y.mean()).to_numpy(float)
```

`BL.scores` is also used by `orion_ew/beyond_type.py`, `orion_ew/linkability.py` and `orion_ew/tuning/profile.py`
(not covered here).

### 8.14 Headline numbers: `outputs/thesis/results/rq1_core.json`

Test "2026-W35+2026-W36 -> 2026-W37"; `n` 4197; `positives` 334; `base_rate` 0.07958065284727187. CIs: stratified
bootstrap, 2000 resamples.

| Metric | Value | 95% CI |
|---|---:|---|
| ROC-AUC | 0.7137203718372211 | 0.6859153941663656-0.7403365027645976 |
| ROC-AUC, DeLong | SE 0.01461794108238357 | 0.6850692073157495-0.742371536358693 |
| PR-AUC (sample) | 0.2632630755647633 | 0.2225844738230163-0.3108403145801804 |
| PR-AUC (fleet) | 0.05397464769462164 | 0.03292069524185165-0.09717925120233295 |
| Fleet base rate | 0.001079785154793897 | |
| Pooled out-of-sample ROC-AUC (W35, W36 cross-week + W37; 949 pos, 11770 neg; 1000 resamples) | 0.6984137485865818 | 0.6820467459822215-0.7160262804024806 |

Precision at k (Wilson CI):

| k | True positives | Precision | CI | Recall | Lift |
|---:|---:|---:|---|---:|---:|
| 10 | 8 | 0.8 | 0.490162471537-0.943317848546 | 0.023952095808383235 | 10.052694610778444 |
| 25 | 19 | 0.76 | 0.565703166446-0.885036863066 | 0.05688622754491018 | 9.550059880239521 |
| 50 | 31 | 0.62 | 0.48150446931-0.741372106898 | 0.09281437125748503 | 7.7908383233532925 |
| 100 | 56 | 0.56 | 0.462281046517-0.653279733698 | 0.16766467065868262 | 7.03688622754491 |
| 200 | 73 | 0.365 | 0.301405264649-0.433682973473 | 0.218562874251497 | 4.586541916167664 |

Calibration (quantile bins): raw Brier 0.09083543077064007, ECE 0.1473261227757502; Platt Brier 0.06657273850423076,
ECE 0.012397320274674696, mean predicted 0.07308965203319803 vs observed 0.07958065284727187.

Model vs baselines (`comparison`; DeLong p vs the model):

| Score | ROC-AUC (CI) | PR-AUC (CI) | P@25 | DeLong p |
|---|---|---|---:|---:|
| Model (Extra Trees) | 0.7137203718372211 (0.6859153941663656-0.7403365027645976) | 0.2632630755647633 (0.2225844738230163-0.3108403145801804) | 0.76 | - |
| Hardware-model ticket rate | 0.7097532865927476 (0.6811349343766518-0.7390149967990501) | 0.23898155968219112 (0.20281764599269916-0.28385835631615997) | 0.76 | 0.7372932538864314 |
| Runner-up: Random Forest | 0.7007995399312688 (0.6708778469465418-0.7311634174054169) | 0.2648151632744585 (0.22222566773342167-0.3142911073857348) | 0.64 | 0.08063274413918174 |
| Logistic regression, same 135 features | 0.5869743815501278 (0.5544265920656745-0.6197467606852047) | 0.10787901473102723 (0.09660035940687568-0.12618461324788155) | 0.16 | 1.4615347638791642e-13 |
| Rule: low performance score (last day) | 0.5167491834865087 (0.48490779249164107-0.5476354048310317) | 0.0849244219133839 (0.07763505775590336-0.09695107945145362) | 0.04 | 3.358729740538841e-21 |
| Rule: disk used % (last day) | 0.49791318217822705 (0.4667993872467336-0.5285936281720793) | 0.08363819576206352 (0.07439593246074656-0.10041080705077) | 0.28 | 1.4956085798060205e-27 |
| Random | 0.49078002421251204 (0.4596219740172774-0.521628675085759) | 0.07571155628651019 (0.0703914999162644-0.08329436902560787) | 0.0 | 2.354192943723478e-23 |
| Rule: app crashes (last day) | 0.4802870314251125 (0.4583391235907682-0.501350550904404) | 0.0800064009767067 (0.07559904809766058-0.09184583013912723) | 0.2 | 5.6487004019888025e-40 |

- `significantly_beaten`: Logistic regression, same 135 features; Rule: low performance score (last day); Rule: disk
  used % (last day); Random; Rule: app crashes (last day).
- `not_significantly_different`: Hardware-model ticket rate; Runner-up: Random Forest.

### 8.15 Discrepancies found

1. **Window length in the model card.** `orion_ew/model_card.py` line 81 writes "9 statistics over
   {C.LOOKBACK - C.GAP} days" = 18. The inclusive window has 19 calendar days (6.2; `coverage_days` max = 19).
2. **Coverage gate in the model card.** `orion_ew/model_card.py` line 108 hard-codes "devices with < 7 days are not
   scored"; production uses 14 (line 103 of the same file uses `C.MIN_COVERAGE` correctly).
3. **Stale config comment.** `orion_ew/config.py` line 121 says "10 a day: sample precision 0.50";
   `outputs/thesis/results/capacity.csv` and the model card now give 0.6.
4. **"Tier cut-offs" on the wrong scale.** `reports.rq1_core` calls `EV.fleet_adjusted_precision(y, s, ...,
   thresholds=[0.8, 0.6, 0.4])` with the raw score `s`, while the tier table (`EV.tier_report`) uses the Platt
   probability `p`. `rq1_fleet_precision.csv` shows 12 rows at "score >= 0.8" while the calibrated Critical tier has 0
   devices.
5. **Fleet "N a day" overshoot.** One clean control weighs about 114 fleet devices, so small budgets jump: the fleet
   rows for 5 and 10 a day (and the top 25, 50, 100 fleet devices) all end at about 135 weighted devices (8.10). The
   same pattern shows in the backtest (A, fleet: 10 and 20 a day both 0.061).
6. **Backtest "No device is both trained on and scored".** `backtest.run` excludes only the training **controls**
   (`trained = set(tr_df.loc[tr_df["source"] == "control", "host"])`). Under D11, other-ticket devices with a
   reference date <= S are training negatives and can still be scored in the `new` group.
7. **Backtest "train only on what was known".** Training rows at S use reference dates <= S, but the choice of clean
   controls (no ticket in any pulled week, `features.py` line 199) and the D11 reference date (first device-health
   ticket up to 13 Sep) use tickets after S.
8. **Two meanings of "known".** Backtest `known` = a device-health ticket in the last 14 days. The product's Known
   problem = an open ticket or any ticket in the last 14 days (`predict.ticket_status`).
9. **F6 text vs table.** `fleet_new_weeks.md` says the hardware-model rate is "fitted on the current training set",
   but the table also lists the frozen-time rate (fitted on the pre-S0 set).
10. **Unknown hardware model.** In rq1 and the backtest a missing model is dropped from the fit and scored with the
    prior; in `frozen_eval` and `outcomes` it becomes a fitted "unknown" category.

### 8.16 Could not verify

- Which Python interpreter ran the pipeline. The scikit-learn defaults quoted (TargetEncoder `cv=5`, `shuffle=True`;
  Extra Trees `max_features="sqrt"`, `bootstrap=False`) come from the system `python3` (scikit-learn 1.5.2). No
  scikit-learn package folder was found in the project `.venv`; `requirements.txt` asks for `scikit-learn>=1.5`.
- The run behind "retrain-noise SD 0.005 -> 0.002" (P12): NOT FOUND as a result file.
- How many D11 other-ticket training devices are scored in each backtest `new` group (needs a run).
- Whether `backtest.md` (written 10 Oct 14:13) matches the current code in every detail. The B2 tie-break change
  (11 Oct) does not touch `backtest._stats`.
- In the backtest every ticket device of every pulled SNOW week (10,697-10,839 scored) has weight 1, while
  $N_{\text{no-ticket}}$ removes only the 2,781 ticket devices of the 27 Jul - 13 Sep fleet count. The size of this
  overlap effect on fleet numbers was not checked.
- Why `SMOOTH` = 20: no tuning study or result file found (NOT FOUND, as in 8.13).


