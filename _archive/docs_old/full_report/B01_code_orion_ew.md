# B01 - Code walkthrough: `orion_ew/` (package, excluding `orion_ew/tuning/`)

Every file was read in full before it was described. Line numbers refer to the files as of 2026-10-11.
Severity of review notes: **High** (wrong result or leak possible), **Medium** (fragile, misleading or silent
failure), **Low** (style, duplication, small inefficiency).

## Part 1 - configuration, data acquisition, ingest, labels, features, logs

### orion_ew/__init__.py

**Header.** 1 line, last modified 2026-10-04. Package marker for `orion_ew`; it holds only a one-line docstring.

**Where it fits.** Python runs it on the first `import orion_ew...` from any module, script, study or dashboard page.
It imports nothing and calls nothing.

**Reads / writes.** Nothing.

**Constants and config.** None.

**Functions / classes.** None. The only statement is the docstring (line 1):

```python
"""Orion Early Warning - predict device incidents from SNOW history + Orion telemetry."""
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Low | orion_ew/__init__.py:1 | No `__version__` and no public API list. Not a bug; code and model version are therefore tracked only through artifacts (model card, freeze hashes), not the package. |

### orion_ew/config.py

**Header.** 197 lines, last modified 2026-10-11. Central settings: file paths, window sizes, metric lists, feature
names, alert budgets, fleet counts and model parameters. At import it overlays the values chosen by the tuning
studies from `artifacts/tuned_params.json`.

**Where it fits.** Imported as `C` by almost every module: 50+ files in `orion_ew/` (including `orion_ew/tuning/`),
all dashboard pages (`dashboard/common.py`, `dashboard/views/*.py`), `run_pipeline.py`, `run_tuning.py`, 9 scripts
and `experiments/d10_d11_study.py`. `orion_ew/evaluation.py` imports only `RANDOM_STATE` (`from orion_ew.config import
RANDOM_STATE as SEED`, line 63). `orion_ew/memory.py` calls `C.load_tuned()` again to read the `root_cause` block.
It calls only `json`, `os`, `pathlib`.

**Reads / writes.** Reads `artifacts/tuned_params.json` (`C.TUNED`) once at import (config.py:load_tuned, lines
157-162). Writes nothing. Reads env vars `ORION_HOME` (line 14) and `ORION_IGNORE_TUNED` (lines 159, 172).
`run_tuning.py` sets `ORION_IGNORE_TUNED=1` before any `orion_ew` import (run_tuning.py lines 23-29), so studies
start from code defaults; it removes the variable again for the final pipeline run (run_tuning.py line 65).

**Functions and module-level code.**

| Name (lines) | What it does | In / out | Side effects | Callers |
|---|---|---|---|---|
| `load_tuned()` (157-162) | Returns the parsed `tuned_params.json` as a dict, or `{}` if the file is missing or `ORION_IGNORE_TUNED` is set. | none -> `dict` | File read. A malformed JSON raises at import (not silent). | config.py line 165; `orion_ew/memory.py` (1 call) |
| Override block (165-196) | Replaces defaults with tuned values; forces at least `STABLE_TREES` trees; if `ONSET`, adds the `onset` statistic; builds `MODEL_COLS`; adds a `profile` entry to `METRIC_LABELS`. | module globals | Mutates module globals at import (incl. the `METRIC_LABELS` dict). | runs once on first import |

Tuned-parameter override logic (verbatim, lines 157-196 excerpt):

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
_KG = _T.get("kg", {})
SYMPTOM_PCT = _KG.get("symptom_pct", SYMPTOM_PCT)
...
ONSET = _T.get("features", {}).get("onset", False)
if ONSET:
    STATS = STATS + ("onset",)
    TREND_STATS = TREND_STATS | {"onset"}
    FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
    EXTRA_FEATURE_COLS = [f"{m}_{s}" for m in EXTRA_METRICS for s in STATS]
...
PROFILE = _T.get("features", {}).get("profile", False)
MODEL_COLS = FEATURE_COLS + (PROFILE_COLS if PROFILE else [])
```

Leak guard (verbatim, lines 54-56):

```python
# Tickets after this day are not used as labels: SNOW W38-W39 are missing, so telemetry after 13 Sep is used only
# for scoring and for testing the frozen model on new weeks (M5).
LABEL_END = "2026-09-13"
```

`C.LABEL_END` is referenced in only 3 places: `orion_ew/features.py:label_last_day` (line 34),
`orion_ew/log_fusion.py` (line 203, report text) and `scripts/freeze_results.py` (line 118, metadata). The cap is
therefore enforced through `features.label_last_day` (used by `build_training_set`, `backtest.py`, `memory.py`),
not by every module (see the ingest, labels and logs sections).

**Every constant.** "Uses" = number of `C.<NAME>` references outside config.py (count / files), from a read-only
regex scan of `orion_ew`, `dashboard`, `scripts`, `experiments`, `run_pipeline.py`, `run_tuning.py`.
Tuned values are copied from `artifacts/tuned_params.json` (`generated_at` 2026-10-10T13:51:44).
Paths are relative to `HOME` (= repo root unless `ORION_HOME` is set).

| Name | Code default | Value after tuned_params override | Line | Uses |
|---|---|---|---|---|
| `ROOT` | repo root (parent of `orion_ew/`) | not tuned | 11 | 59 / 37 |
| `HOME` | `ORION_HOME` env or `ROOT` | not tuned | 14 | 1 / 1 |
| `DATA` | `data/` | not tuned | 15 | 1 / 1 |
| `MONTHLY` | `data/monthly_pull/` | not tuned | 16 | 16 / 6 |
| `ARTIFACTS` | `artifacts/` | not tuned | 17 | 28 / 14 |
| `OUTPUTS` | `outputs/` | not tuned | 18 | 5 / 4 |
| `TELEMETRY` | `artifacts/telemetry.parquet` | not tuned | 20 | 11 / 9 |
| `TELEMETRY_EXTRA` | `artifacts/telemetry_extra.parquet` | not tuned | 21 | 3 / 2 |
| `DEVICES` | `artifacts/devices.parquet` | not tuned | 22 | 35 / 27 |
| `INCIDENTS` | `artifacts/incidents.parquet` | not tuned | 23 | 43 / 32 |
| `TRAINING_SET` | `artifacts/training_set.parquet` | not tuned | 24 | 31 / 26 |
| `MODEL` | `artifacts/model.joblib` | not tuned | 25 | 8 / 3 |
| `MODEL_CARD` | `artifacts/model_card.json` | not tuned | 26 | 12 / 5 |
| `TEXT_MODEL` | `artifacts/text_model.joblib` | not tuned | 27 | 6 / 4 |
| `GRAPH` | `artifacts/knowledge_graph.pkl` | not tuned | 28 | 3 / 2 |
| `PATTERNS` | `artifacts/patterns.parquet` | not tuned | 29 | 8 / 4 |
| `KG_CASES` | `artifacts/kg_cases.parquet` | not tuned | 30 | 4 / 3 |
| `KG_EDGES` | `artifacts/kg_edges.parquet` | not tuned | 31 | 4 / 2 |
| `MIN_PATTERN_SUPPORT` | 30 | 30 (overridden by key `kg.min_support`, same value) | 32 / 180 | 7 / 4 |
| `ALERTS` | `artifacts/alerts.parquet` | not tuned | 33 | 12 / 7 |
| `SHAP_ALERTS` | `artifacts/shap_alerts.parquet` | not tuned | 34 | 3 / 2 |
| `KG_REPLICATION` | `outputs/thesis/results/kg_replication.csv` | not tuned | 35 | 6 / 3 |
| `TRIAGE` | `artifacts/triage.parquet` | not tuned | 36 | 8 / 4 |
| `FEEDBACK` | `artifacts/feedback.jsonl` | not tuned | 37 | 3 / 1 |
| `RUN_LOG` | `artifacts/run_log.json` | not tuned | 38 | 4 / 2 |
| `POPULATION` | `artifacts/population.json` | not tuned | 39 | 6 / 3 |
| `TUNED` | `artifacts/tuned_params.json` | not tuned | 40 | 7 / 4 |
| `FUSION` | `artifacts/fusion.joblib` | not tuned | 41 | 4 / 3 |
| `MEMORY` | `artifacts/root_cause_memory.joblib` | not tuned | 42 | 4 / 3 |
| `MEMORY_CASES` | `artifacts/root_cause_cases.parquet` | not tuned | 43 | 1 / 1 |
| `TUNING_OUT` | `outputs/tuning/` | not tuned | 44 | 12 / 7 |
| `EVAL` | `artifacts/eval/` | not tuned | 45 | 29 / 16 |
| `THESIS_OUT` | `outputs/thesis/` | not tuned | 46 | 47 / 36 |
| `RANDOM_STATE` | 42 | not tuned | 48 | 68 / 32 |
| `LOOKBACK` | 30 | **21** (overridden by key `window.lookback`) | 49 / 166 | 26 / 21 |
| `GAP` | 3 | not tuned | 50 | 41 / 23 |
| `LEAD_TIME_GAPS` | `[1, 3, 7, 14]` | not tuned | 51 | 2 / 2 |
| `LEAD_TIME_WIDTH` | 14 | not tuned | 52 | 6 / 4 |
| `RECENT_TICKET_DAYS` | 14 | not tuned | 53 | 8 / 4 |
| `LABEL_END` | `"2026-09-13"` | not tuned | 56 | 3 / 3 |
| `EXCLUDE_VIRTUAL` | `True` | not tuned | 59 | 7 / 7 |
| `OTHER_TICKETS_AS_NEGATIVES` | `True` | not tuned | 63 | 8 / 6 |
| `MIN_COVERAGE` | 7 | **14** (overridden by key `window.min_coverage`) | 64 / 167 | 23 / 19 |
| `ACTIVE_STATES` | {New, Assigned, Work in Progress, Pending, On Hold} | not tuned | 65 | 4 / 4 |
| `METRICS` | 15 core metric names | not tuned | 67-72 | 10 / 6 |
| `BAD_LOW` | {perf_score, disk_free} | not tuned | 73 | 6 / 3 |
| `METRIC_LABELS` | display name + unit for the 15 metrics | not tuned; key `profile` added at line 197 | 75-91 | 11 / 8 |
| `EXTRA_GROUPS` | 8 groups, 28 extra metric names | not tuned | 95-106 | 2 / 1 |
| `EXTRA_METRICS` | flat list of the 28 extra metrics | not tuned | 107 | 4 / 2 |
| `EXTRA_BAD_LOW` | {bat_health_pct, wifi_signal} | not tuned | 108 | 1 / 1 |
| `STATS` | 9 stats: mean, min, max, std, first, last, delta, slope, cusum | `+ ("onset",)` only if key `features.onset` is true; tuned value is `false`, so unchanged | 110 / 187 | 1 / 1 |
| `LEVEL_STATS` | {mean, min, max, first, last} | not tuned | 111 | 2 / 2 |
| `TREND_STATS` | {std, delta, slope, cusum} | `+ onset` only if `features.onset`; unchanged | 112 / 188 | 2 / 2 |
| `FEATURE_COLS` | `<metric>_<stat>` for 15 x 9 = 135 columns | rebuilt only if onset; unchanged | 113 / 189 | 52 / 28 |
| `EXTRA_FEATURE_COLS` | `<extra metric>_<stat>` (28 x 9) | rebuilt only if onset; unchanged | 114 / 190 | 1 / 1 |
| `TIER_PRECISION` | Critical 0.80, High 0.60, Elevated 0.40 | not tuned | 118 | 2 / 1 |
| `ALERT_CAPACITY` | High 10, Elevated 50 (cumulative budgets) | not tuned | 122 | 19 / 8 |
| `KNOWN_PROBLEM` | `"Known problem"` | not tuned | 125 | 8 / 5 |
| `KNOWN_STATES` | ("Open ticket", "Recent ticket") | not tuned | 126 | 1 / 1 |
| `DISK_FULL_PCT` | 90 | not tuned | 129 | 2 / 2 |
| `TIER_ORDER` | High, Elevated, Known problem, Normal | not tuned | 130 | 7 / 4 |
| `N_CONTROLS` | 10_000 | not tuned | 133 | **0** (only used for `NEG_FRACTION`) |
| `FLEET_ORION_DEVICES` | 367_084 | not tuned (hard-coded from a SQL run on 2026-10-09) | 134 | 2 / 2 |
| `FLEET_TICKET_DEVICES` | 2_781 | not tuned (hard-coded) | 135 | 1 / 1 |
| `FLEET_NO_TICKET_DEVICES` | 367_084 - 2_781 | not tuned | 136 | 11 / 6 |
| `NEG_FRACTION` | `N_CONTROLS / FLEET_NO_TICKET_DEVICES` | not tuned | 138 | **0** |
| `HW_ISSUE_TYPES` | {Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault} | not tuned | 140-141 | 5 / 2 |
| `QUANTILES` | (5, 10, 20, 50, 80, 90, 95) | not tuned | 143 | 1 / 1 |
| `SYMPTOM_PCT` | 90 | **80** (overridden by key `kg.symptom_pct`) | 144 / 179 | 8 / 4 |
| `KG_METHOD` | `"pattern"` | **`"cases"`** (overridden by key `kg.method`) | 145 / 181 | 4 / 3 |
| `PATTERN_SCORING` | `"lift_log_support"` | `"lift_log_support"` (key `kg.scoring`, same value) | 146 / 182 | 2 / 2 |
| `KG_K` | 15 | **30** (overridden by key `kg.k`) | 147 / 183 | 4 / 3 |
| `PREDICTOR` | Random Forest; n_estimators 400, max_depth 20, max_features sqrt, min_samples_leaf 5, class_weight balanced | **Extra Trees**; class_weight balanced, max_depth null, min_samples_leaf 5, n_estimators 400 -> forced to **2000** by `STABLE_TREES` (overridden by key `predictor`, then lines 172-175). No `max_features` key, so the library default applies. | 148-150 / 168 / 173-175 | 14 / 10 |
| `TEXT_MODEL_CFG` | Logistic Regression; ngram (1,2), min_df 1, sublinear_tf True, C 30, class_weight balanced | **C 10, class_weight null, sublinear_tf false**, ngram [1,2], min_df 1 (overridden by key `text_model`) | 151-153 / 176 | 3 / 3 |
| `CALIBRATION` | method none, tiers cumulative | **method platt, tiers bootstrap** (overridden by key `calibration`) | 154 / 177 | 11 / 4 |
| `_T` | result of `load_tuned()` | - | 165 | 0 (private) |
| `STABLE_TREES` | 2000 | not tuned (hard-coded) | 171 | 0 (used inside config only) |
| `_KG` | `_T["kg"]` or `{}` | - | 178 | 0 (private) |
| `ONSET` | `False` | `false` (key `features.onset`) | 185 | 0 (used inside config only) |
| `PROFILE_ATTRS` | profile_model, profile_manufacturer, profile_chassis, profile_os -> device columns | not tuned | 192-193 | 1 / 1 |
| `PROFILE_COLS` | the 4 profile column names | not tuned | 194 | 22 / 14 |
| `PROFILE` | `False` | **`true`** (overridden by key `features.profile`) | 195 | 10 / 9 |
| `MODEL_COLS` | `FEATURE_COLS` (+ `PROFILE_COLS` if `PROFILE`) | 135 + 4 = 139 columns because `PROFILE` is true | 196 | 11 / 4 |

The `root_cause` block of `tuned_params.json` is not read here; `orion_ew/memory.py` reads it through
`C.load_tuned()`. `artifacts/model_card.json` confirms the effective values: `algorithm` "Extra Trees",
`params.clf__n_estimators` 2000, `window.lookback_days` 21, `window.gap_days` 3, `window.min_coverage_days` 14.

**Hard-coded numbers not driven by tuning:** `STABLE_TREES = 2000` (171), fleet counts 367_084 / 2_781 / 10_000
(133-135), `DISK_FULL_PCT = 90` (129), `ALERT_CAPACITY` 10 / 50 (122), `LABEL_END` (56). All are in config, so they
are at least central.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/config.py:49, 64 | Inline comments describe the code defaults (30-day lookback, 7-day coverage) while the running values are 21 and 14 after override (166-167). A reader of this file alone gets stale numbers. |
| 2 | Medium | orion_ew/config.py:148-150 | The code-default predictor (Random Forest, 400 trees, depth 20) is not what runs; production is Extra Trees with 2000 trees. Any code that runs with `ORION_IGNORE_TUNED=1` (all tuning studies) uses Random Forest 400 unless a study sets its own grid. |
| 3 | Medium | orion_ew/config.py:172 | The 2000-tree floor is applied whenever `ORION_IGNORE_TUNED` is unset, even if `tuned_params.json` is missing (then Random Forest 400 -> 2000). Model card reports 2000 while `tuned_params.json` says 400; this is by design (P12) but easy to misread. |
| 4 | Medium | orion_ew/config.py:166-183 | Partial tuned file falls back silently: a missing key (e.g. `window.lookback`) keeps the code default with no warning. |
| 5 | Low | orion_ew/config.py:133, 138 | `N_CONTROLS` and `NEG_FRACTION` are dead: no `C.N_CONTROLS` / `C.NEG_FRACTION` reference anywhere (comment at 137 says per-week reports use `reports.fleet_fraction()`). |
| 6 | Low | orion_ew/config.py:134-135 | Fleet counts are frozen from one SQL run (2026-10-09). If the device pull or incident download changes, `FLEET_NO_TICKET_DEVICES` (used 11 times) silently goes stale. |
| 7 | Low | orion_ew/config.py:197 | Import-time mutation of `METRIC_LABELS` (adds `profile` key) - harmless, but any code iterating `METRIC_LABELS` expecting only metrics gets one extra entry. |
| 8 | Low | orion_ew/config.py:14, 159 | `ORION_HOME` also moves `TUNED`; the demo therefore runs with its own (or no) tuned file and code defaults. Correct but worth knowing when comparing demo and real runs. |

**Could not verify:**
- The numbers quoted in comments (retrain-noise SD at lines 169-170, disk precision/recall at lines 127-128, "10 a
  day: sample precision 0.50" at line 121) were not traced to a results file in this pass.

### orion_ew/anonymise.py

**Header.** 26 lines, last modified 2026-10-10. Turns hostnames, serials and ticket numbers into short salted
SHA-256 keys (for example `dev_<12 hex>`), so exported tables and reports never show raw identifiers.

**Where it fits.** Used by every export that shows a device or ticket: `orion_ew/api.py` (lines 42, 164),
`orion_ew/error_analysis.py` (34), `orion_ew/kg_examples.py` (98), `orion_ew/metric_anomaly.py` (152),
`orion_ew/model.py` (lazy import line 150, call 162), `orion_ew/shapley.py` (93), and scripts
`scripts/build_review_pack.py` (68, 91, 158; prefixes `tkt`, `chk`), `scripts/make_rating_sheet.py` (41),
`scripts/misrouted_review.py` (57, prefix `tkt`), `scripts/sample_for_labelling.py` (119, prefix `tkt`).
It calls `hashlib`, `secrets`, `functools.lru_cache` and `config.ROOT`.

**Reads / writes.** Reads `.secrets/anon_salt` (under `ROOT`, not `HOME`, so the demo shares the real salt).
Creates it (16 random bytes as 32 hex chars, mode 0600) if missing.

**Constants and config.** `SALT_FILE = C.ROOT / ".secrets" / "anon_salt"` (line 13). Hard-coded: key length 12 hex
characters (line 26), salt size 16 bytes (line 20), default prefix `"dev"` (line 25).

**Functions.**

| Name (lines) | What it does | In / out | Side effects | Callers |
|---|---|---|---|---|
| `_salt()` (16-22) | Returns the salt string. Creates the salt file with a random token on first use if it does not exist. Cached (`lru_cache(maxsize=1)`), so the file is read once per process. | none -> `str` | May create `.secrets/` and the salt file; uses `secrets.token_hex` (cryptographic randomness, no seed by design). | `key()` |
| `key(value, prefix="dev")` (25-26) | `prefix + "_" + sha256(salt + lower(strip(str(value))))[:12]`. Case and surrounding spaces do not change the key. | any value -> `str` like `dev_1a2b3c4d5e6f` | none besides `_salt()` | modules and scripts listed above |

Verbatim (lines 16-26):

```python
@lru_cache(maxsize=1)
def _salt():
    if not SALT_FILE.exists():
        SALT_FILE.parent.mkdir(exist_ok=True)
        SALT_FILE.write_text(secrets.token_hex(16))
        SALT_FILE.chmod(0o600)
    return SALT_FILE.read_text().strip()


def key(value, prefix="dev"):
    return f"{prefix}_" + hashlib.sha256((_salt() + str(value).strip().lower()).encode()).hexdigest()[:12]
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/anonymise.py:18-21 | If the salt file is missing (fresh clone, exported repo, other machine), a new salt is created silently and every key changes. Keys already published in reports or rating sheets would no longer match new outputs. No warning is printed. |
| 2 | Low | orion_ew/anonymise.py:20-21 | The file is written first and `chmod 0o600` is applied after, so for a moment it has the default (umask) permissions. Two processes starting at the same time could also race and write different salts. |
| 3 | Low | orion_ew/anonymise.py:26 | `key(None)` hashes the string `"none"`, so all missing values share one key. Callers guard this in `api.py:164`, but not in the list comprehensions (e.g. `model.py:162`). |
| 4 | Low | orion_ew/anonymise.py:26 | 12 hex characters = 48 bits. For a few hundred thousand devices the collision chance is small but not zero; no collision check exists. |

### orion_ew/acquire.py

**Header.** 289 lines, last modified 2026-10-10. "Stage 0": builds BigQuery SQL that aggregates each Orion table
to one row per (device, day) with the same query for ticket devices and controls, runs it in host chunks, and
saves Parquet files under `data/bq/`. Also holds two helpers that other code reuses: `incident_identity()` and
`control_hosts()`.

**Where it fits.** Not a step of `run_pipeline.py` (its steps start at `ingest`). Callers:
`orion_ew/ingest.py:telemetry_files` (line 133, lazy import of `control_hosts`) and `scripts/pull_option_a.py`
(line 43, imports `incident_identity`). `run()` and `estimate()` are only reachable via `python -m orion_ew.acquire`
(lines 288-289); no module reads its main outputs (`telemetry_base/extra.parquet`, `devices.parquet`,
`serial_map.parquet`). Locally `data/bq/` contains only `control_hosts.json`. It calls
`google.cloud.bigquery`, `orion_config.QUERY_PROJECT / SOURCE_DATASET` (values masked here as `<project>/<dataset>`),
`ingest.short_host`, `config`.

**Reads / writes.**

| Path | R/W | By |
|---|---|---|
| `data/monthly_pull/snow_incidents_week_*.jsonl` (all weeks, W35-W41 locally) | R | `incident_identity` |
| `data/monthly_pull/controls/device_daily_detail.jsonl` | R (only if cache missing) | `control_hosts` |
| `data/bq/control_hosts.json` | R/W (cache) | `control_hosts` |
| `data/bq/serial_map.parquet`, `data/bq/hosts.json`, `data/bq/part_<query>.parquet`, `data/bq/telemetry_base.parquet`, `data/bq/telemetry_extra.parquet`, `data/bq/devices.parquet` | W | `run` |
| BigQuery `<project>/<dataset>` tables: device_performance_daily_summary, device_daily_detail, device_performance_event_daily_summary, application_crash_daily_log, device_performance_category_daily_detail, system_events_daily_log, hygiene_checks_daily_summary, battery_daily_detail, device_driver_errors_daily_detail, application_performance_daily_summary, top_process_metric_daily_detail, wireless_network_daily_detail | R (query cost) | `run`, `estimate` (dry run) |

**Constants and config.** `OUT = data/bq` (24); `CHUNK = 60000` hosts per query (26, hard-coded);
`HOST` SQL expression = lower-case text before the first dot of `computer_name` (27); `BAD` maps health status
Good/Fair/Poor/Very Poor -> 0/1/2/3 (44); `CATEGORY_KEYS` (45-48, 8 category scores); `SYSTEM_EVENTS` (49-59, 9 rules
by source / level / event id); `DEVICE_ATTRS` SQL (134-141); `SERIAL_MAP` SQL (143-146); `WHERE` (148). Uses
`C.LOOKBACK` (tuned 21) and `C.DATA`, `C.MONTHLY`. Hard-coded: the history margin `+ 2` days (lines 169, 242); the
training window starts at `ref - LOOKBACK` (features.py:build_training_set, lines 213-214), so this is 2 spare days.

**Functions.**

| Name (lines) | What it does | Inputs -> outputs | Side effects | Callers / callees |
|---|---|---|---|---|
| `num(col)` (30-41) | Returns a SQL `CASE` expression that parses an Orion text value to FLOAT64: sentinels -> NULL; "less than X" -> X/2; range "a-b" -> midpoint; else the first number. Docstring: "SQL twin of ingest.parse_value". | column name `str` -> SQL `str` | none | used in `queries` |
| `queries(src)` (62-131) | Builds 12 SQL strings in two groups: `base` (perf, detail, events, crash -> the 15 core metrics) and `extra` (category, system, hygiene, battery, drivers, apps, procs, wifi -> the 28 extra metrics). Each groups by (host, date) and takes MAX (MIN for battery health and Wi-Fi). Events are max per category then summed; crashes max per process then summed; system events counted as distinct event identities on the event's own date. | dataset `str` -> `{"base": {...}, "extra": {...}}` with `{where}` placeholders | none | `run`, `estimate` |
| `_run(client, sql, params, log, label)` (151-161) | Runs one parameterised query and downloads it, first with the Storage Read API, else (any exception) re-runs and pages over REST. Logs rows and GB scanned. | -> `DataFrame` | BigQuery cost; on fallback the query is executed a second time | `_chunked`, `run` |
| `estimate(log=print)` (164-183) | Dry-runs every query for the first `CHUNK` ticket hosts and logs GB per query and total. | -> total GB `float` | BigQuery dry run (free) | manual use only |
| `_chunked(client, sql, hosts, start, end, log, label)` (186-193) | Splits `hosts` into `CHUNK`-sized lists, runs `_run` per chunk, concatenates. | -> `DataFrame` (empty if no hosts) | BigQuery cost | `run` |
| `incident_identity()` (196-215) | Scans every weekly SNOW file; collects short hostnames of `cmdb_ci`, lower-cased `u_serial_number`, and the earliest `opened_at` date string. Bad JSON lines are skipped silently. | -> `(set hosts, set serials, str first)` | file reads | `run`, `estimate`, `scripts/pull_option_a.py` |
| `control_hosts()` (218-234) | Returns the fixed control sample: cached `data/bq/control_hosts.json`, else the distinct short hostnames in the controls `device_daily_detail.jsonl`, sorted, then cached. | -> `list[str]` | may write the cache | `run`, `ingest.telemetry_files` |
| `run(end=None, log=print, refresh=False)` (237-285) | Computes the window `first - (LOOKBACK + 2)` .. `end` (default today). Builds a serial -> host map in BigQuery (no junk-serial filter here), unions ticket hosts, serial-found hosts and controls, then per group runs every query (cached per query in `part_<name>.parquet`), takes `groupby(host,date).max()` and outer-joins the parts. Finally pulls latest device attributes. Each step is skipped if its file exists unless `refresh`. | -> None | BigQuery cost; writes all `data/bq/*` files | `__main__` only |

Value parsing in SQL (verbatim, lines 30-41):

```python
def num(col):
    """SQL twin of ingest.parse_value."""
    v = f"LOWER(TRIM(CAST({col} AS STRING)))"
    rng = r"^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*$"
    return f"""(CASE
      WHEN {col} IS NULL OR {v} IN ('', 'none', 'nan', 'null', '[no results]', 'no data', 'n/a')
           OR STARTS_WITH({v}, 'not available') OR STRPOS({v}, 'error') > 0 THEN NULL
      WHEN STARTS_WITH({v}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({v}, r'(\\d+(?:\\.\\d+)?)') AS FLOAT64) / 2
      WHEN REGEXP_CONTAINS({v}, r'{rng}') THEN
           (SAFE_CAST(REGEXP_EXTRACT({v}, r'^\\s*(\\d+(?:\\.\\d+)?)') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({v}, r'-\\s*(\\d+(?:\\.\\d+)?)\\s*$') AS FLOAT64)) / 2
      ELSE SAFE_CAST(REGEXP_EXTRACT({v}, r'(\\d+(?:\\.\\d+)?)') AS FLOAT64) END)"""
```

System-event de-duplication (verbatim, lines 92-100):

```python
    # Event logs repeat recent history across days: dedupe by event identity, count on the event's own date.
    system = f"""
      WITH e AS (SELECT {HOST} AS host, source, level, event_id,
                        CONCAT(IFNULL(time_created, ''), '|', IFNULL(event_id, ''), '|', IFNULL(source, '')) AS k,
                        CAST(SAFE.PARSE_DATETIME('%Y-%m-%d %H:%M:%S', time_created) AS DATE) AS ev_date
                 FROM `{src}.system_events_daily_log` WHERE {{where}})
      SELECT host, CAST(ev_date AS STRING) AS date,
        {sev}
      FROM e WHERE ev_date BETWEEN DATE(@start) AND DATE(@end) GROUP BY 1, 2"""
```

Window start (verbatim, lines 241-244):

```python
    inc_hosts, serials, first = incident_identity()
    start = (date.fromisoformat(first) - timedelta(days=C.LOOKBACK + 2)).isoformat()
    end = end or date.today().isoformat()
    ctrl = control_hosts()
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/acquire.py:237-285 | Dead path in the current pipeline: nothing reads `data/bq/telemetry_*.parquet`, `devices.parquet` or `serial_map.parquet`; ingest uses the JSONL pulls instead. The module docstring ("Stage 0") reads as if it feeds the pipeline. Only `control_hosts()` and `incident_identity()` are live. |
| 2 | Medium | orion_ew/acquire.py:31, 62-131 vs orion_ew/ingest.py:80-112 | "Twin" claim is only partly true. SQL takes `MAX` per (host, day) for the core perf/detail metrics; `ingest._read_table` keeps the last non-null row (dict `update`). Same for numeric negatives: SQL casts to string and drops the sign; `parse_value` keeps the sign of a numeric input. Outputs would differ where a day has several rows. |
| 3 | Medium | orion_ew/acquire.py:169, 242 | Window start depends on the tuned `C.LOOKBACK` at pull time plus a hard-coded `+ 2`. A later longer lookback (code default 30) or the lead-time study gaps up to 14 (`C.LEAD_TIME_GAPS`) would need history that this pull would not contain. |
| 4 | Low | orion_ew/acquire.py:155-158 | Bare `except Exception` around the Storage API download re-executes the whole query (second cost if not cached) and hides the original error. |
| 5 | Low | orion_ew/acquire.py:143-146, 248-256 | Serial map has no junk / shared-serial filter (ingest has `JUNK_SERIALS` and a one-owner rule), so placeholder serials can pull telemetry for unrelated hosts. Only cost; ingest re-filters when linking tickets. |
| 6 | Low | orion_ew/acquire.py:202-205, 226-229 | JSON decode errors are skipped with no count logged. |
| 7 | Low | orion_ew/acquire.py:222, 233, 260 | `json.load(open(...))` / `json.dump(..., open(..., "w"))` leave file handles to the garbage collector. |
| 8 | Low | orion_ew/acquire.py:19 | Module-level `from google.cloud import bigquery` makes `ingest.telemetry_files` (option-A branch) require the BigQuery client library even for offline runs, just to read a cached JSON list. |

**Could not verify:**
- Whether `data/bq/control_hosts.json` was built by this function or copied from `experiments/pull_temporal_controls.py`
  (docstring line 219 says the sample was "chosen once" there).

### orion_ew/ingest.py

**Header.** 408 lines, last modified 2026-10-10. "Stage 1": turns the raw Orion telemetry JSONL (plain or gzip) and
weekly SNOW incident JSONL into de-duplicated Parquet tables (one row per device-day; one row per ticket), assigns
each device to a pool, and links tickets to devices by hostname, then by serial number.

**Where it fits.** First step of `run_pipeline.py` (`ingest.run()`, line 43; skipped unless `--refresh` when
`artifacts/telemetry.parquet` and `artifacts/incidents.parquet` exist, lines 35-37). Other users:
`orion_ew/features.py:extra_store` (lines 72-75, calls `ingest.ingest_extra()` lazily);
`orion_ew/monitoring.py` (lines 23-30, reads `PERF_FIELDS`, `DETAIL_FIELDS`, `COUNT_METRICS`);
`short_host` is imported by `orion_ew/acquire.py` (22), `orion_ew/kg_impact.py` (34), `orion_ew/logs.py` (32).
It calls `acquire.control_hosts` (lazy, line 133), `config`, `numpy`, `pandas`, `ProcessPoolExecutor`.

**Reads / writes.**

| Path | R/W | By |
|---|---|---|
| `data/monthly_pull/option_a/<table>.done` and `option_a/orion_week_*/<table>.jsonl.gz` (4 core tables) | R | `telemetry_files` (option-A branch, used when all 4 `.done` markers exist - true locally) |
| `data/monthly_pull/option_a_topup/orion_week_*/<table>.jsonl.gz` | R (if its 4 `.done` exist) | `telemetry_files` |
| `data/monthly_pull/orion_week_*/<table>.jsonl`, `data/monthly_pull/controls/<table>.jsonl` | R (legacy branch only) | `telemetry_files` |
| `data/bq/control_hosts.json` | R | via `acquire.control_hosts` |
| `data/monthly_pull/snow_incidents_week_*.jsonl` (W35-W41 locally) | R | `ingest_incidents` |
| `data/monthly_pull/*/<extra table>.jsonl` (matches only `orion_week_2026-W35..W37`; not the gzip option-A files) | R | `ingest_extra` |
| `artifacts/telemetry.parquet` (`C.TELEMETRY`) | W | `ingest_telemetry` |
| `artifacts/devices.parquet` (`C.DEVICES`) | W (and R in `ingest_incidents`) | `ingest_telemetry` |
| `artifacts/incidents.parquet` (`C.INCIDENTS`) | W | `ingest_incidents` |
| `artifacts/telemetry_extra.parquet` (`C.TELEMETRY_EXTRA`) | W | `ingest_extra` |

**Output schemas.**
- `telemetry.parquet`: `host`, `date` (datetime), the 15 `C.METRICS` as float32. Perf/detail metrics are NaN when
  missing; the 6 count metrics (`COUNT_METRICS`) are 0.0 on a reported day with no event/crash rows.
- `devices.parquet`: `host`, `pool` ("incident_pull" / "control_pull"), `model`, `manufacturer`, `chassis_type`,
  `operating_system`, `os_version`, `is_virtual`, `country`, `serial_number`, `ram_gb`, `reboot_required`,
  `last_detail_date`, `first_seen`, `last_seen`, `days_reported`. Object columns cast to pandas `string`.
- `incidents.parquet`: the 15 `INCIDENT_FIELDS`, `host` (short CI name or serial-linked host), `ci_host` (original),
  `match` ("hostname" / "serial" / "none"); dates parsed; `description` and `close_notes` cut to 1500 characters.
- `telemetry_extra.parquet`: `host`, `date`, the 28 `C.EXTRA_METRICS` as float32 (inf -> NaN).

**Constants and config.** Module constants: `PERF_FIELDS` (24-26), `DETAIL_FIELDS` (27-28), `EVENT_CATS` (29-30),
`COUNT_METRICS` (31-32), `DEVICE_ATTRS` (33-34, a list here but a SQL string in acquire.py), `INCIDENT_FIELDS`
(35-37), `JUNK_SERIALS` (38-39), regexes `_NUM`, `_RANGE`, sentinel set `_MISSING` (41-43), `CATEGORY_KEYS` (247-250,
inverse of acquire.py's), `HEALTH` (251), `EXTRA_TABLES` (355-357), `COUNTED` (358). Config used: `C.MONTHLY`,
`C.TELEMETRY`, `C.TELEMETRY_EXTRA`, `C.DEVICES`, `C.INCIDENTS`, `C.ARTIFACTS`, `C.METRICS`, `C.EXTRA_METRICS`.
Hard-coded, not in config: worker counts `min(8, cpu)` (151, 367) and `min(4, files)` (222); text cut 1500 (121);
the "option_a" / "option_a_topup" folder names (130, 135). `C.LABEL_END` and `C.EXCLUDE_VIRTUAL` are **not** applied
here: `incidents.parquet` holds every ticket in the W35-W41 files and `telemetry.parquet` keeps virtual machines.

**Functions.**

| Name (lines) | What it does | Inputs -> outputs | Side effects | Callers / callees |
|---|---|---|---|---|
| `parse_value(raw)` (46-63) | Orion value -> float. Numbers pass through (NaN -> None); sentinels and anything containing "error" -> None; "less than X" -> X/2; "a-b" -> midpoint; else the first unsigned number in the text ("C: 34%" -> 34). | any -> `float` or `None` | none | `_read_table`, `_json_num`, `_read_extra` |
| `short_host(name)` (66-67) | Lower-case, trim, keep text before the first dot. `None` -> "". | any -> `str` | none | here, acquire, kg_impact, logs |
| `_rows(path)` (70-77) | Generator over JSON lines of a plain or `.gz` file; bad lines skipped silently. | path -> `dict` per line | file read | `_read_table`, `_read_incidents`, `_read_extra` |
| `_read_table(args)` (80-112) | Worker for one core-table file. Records every (host, day) seen (`present`). Perf / detail metrics: `dict.update`, so the last non-null row wins. Latest `device_daily_detail` row per host -> device attributes. Events: max per (host, day, category), skipping categories starting with "["; crashes: max per (host, day, process). | `(path, table)` -> `(table, daily, counts, attrs, present)` | none | `ingest_telemetry` (process pool) |
| `_read_incidents(path)` (115-123) | Keeps `INCIDENT_FIELDS`, adds `host = short_host(cmdb_ci)`, cuts description / close notes to 1500 chars. | path -> `list[dict]` | none | `ingest_incidents` (process pool) |
| `telemetry_files()` (126-144) | Option-A branch: all gzip week files of the 4 core tables (+ top-up), and the control host set. Legacy branch: per-pool JSONL files and `None`. Sorted largest first. | -> `(list[(pool, path, table)], set or None)` | none | `ingest_telemetry` |
| `ingest_telemetry(log=print)` (147-201) | Parses all files in parallel, merges per (host, day) (values: last file wins; counts: max), assigns pools, builds one row per present (host, day), writes telemetry and devices. | -> `(tel DataFrame, dev DataFrame)` | writes 2 Parquet files | `run` |
| `link_serials(inc, dev)` (204-217) | For tickets whose host is not a known device, maps `u_serial_number` to a host when the serial is not junk and belongs to exactly one device. Sets `ci_host` and `match`. | `inc`, `dev` -> `inc` (mutated in place and returned) | mutates `inc` | `ingest_incidents` |
| `ingest_incidents(log=print, dev=None)` (220-243) | Reads all weekly SNOW files in parallel, de-duplicates by `number` keeping the last (latest week file wins because paths are sorted), parses dates, drops rows without `opened_at`, links serials (if devices are known), writes incidents. | -> `inc DataFrame` | writes `incidents.parquet` | `run` |
| `_system_metrics(r)` (254-275) | Returns the list of `sys_*` metrics one system-event row counts towards (same 9 rules as `acquire.SYSTEM_EVENTS`). | row `dict` -> `list[str]` | none | `_read_extra` |
| `_json_num(raw, key)` (278-286) | Parses a JSON object string and returns `parse_value(obj[key])`, or None on any parse problem. | -> `float` or `None` | none | `_read_extra` |
| `_read_extra(args)` (289-352), inner `put(key, metric, v, how)` (294-304) | Worker for one extra-table file. `put` aggregates by "set" (distinct items), "sum", "max" or "min". System events are de-duplicated by CRC32 of time_created / event_id / source and counted on the event's own date. | `(path, table)` -> `(agg, present)` | none | `ingest_extra` |
| `ingest_extra(log=print)` (361-400) | Merges extra-table workers across weekly pulls (sets united; `hyg_noncompliant` max; battery and Wi-Fi min; others max), turns sets into counts, zero-fills counted and `sys_*` metrics, writes `telemetry_extra.parquet`. | -> `ext DataFrame` | writes Parquet | `features.extra_store` (lazy) |
| `run(log=print)` (403-408) | `mkdir artifacts`, then `ingest_telemetry`, then `ingest_incidents(dev)`. Does **not** build the extra table. | -> None | writes 3 Parquet files | `run_pipeline.py` |

Value parsing (verbatim, lines 46-63):

```python
def parse_value(raw):
    """Orion value -> float. Handles buckets, units ('C: 34%', '157 GB') and sentinels."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw == raw else None
    s = str(raw).strip()
    low = s.lower()
    if low in _MISSING or low.startswith("not available") or "error" in low:
        return None
    if low.startswith("less than"):
        m = _NUM.search(s)
        return float(m.group()) / 2 if m else None
    m = _RANGE.match(s)
    if m:
        return (float(m.group(1)) + float(m.group(2))) / 2
    m = _NUM.search(s)
    return float(m.group()) if m else None
```

Pool assignment and per-day merge (verbatim, lines 153-181):

```python
        for (pool, path, _), (table, d, c, a, pres) in zip(jobs, results):
            for key, vals in d.items():
                daily.setdefault(key, {}).update(vals)
            for key, vals in c.items():
                slot = counts[key]
                for k, v in vals.items():
                    slot[k] = max(slot.get(k, 0.0), v)
            for host, rec in a.items():
                if host not in attrs or rec["_day"] >= attrs[host]["_day"]:
                    attrs[host] = rec
            present |= pres
            for host, _ in pres:
                if controls is not None:
                    pool_of[host] = "control_pull" if host in controls else "incident_pull"
                elif pool_of.get(host) != "incident_pull":
                    pool_of[host] = pool
            log(f"    done {table} ({pool or os.path.basename(os.path.dirname(path))})")

    rows = []
    for host, day in present:
        vals = daily.get((host, day), {})
        row = {"host": host, "date": day}
        row.update({m: vals.get(m, np.nan) for m in list(PERF_FIELDS) + list(DETAIL_FIELDS)})
        evt = counts.get((host, day), {})
        row["event_total"] = sum(v for (kind, _), v in evt.items() if kind == "evt")
        for cat, metric in EVENT_CATS.items():
            row[metric] = evt.get(("evt", cat), 0.0)
        row["crash_count"] = sum(v for (kind, _), v in evt.items() if kind == "crash")
        rows.append(row)
```

Ticket-to-device linking (verbatim, lines 38-39 and 204-217):

```python
JUNK_SERIALS = {"", "none", "null", "n/a", "na", "0", "default string", "to be filled by o.e.m.",
                "system serial number", "[no results]"}
...
def link_serials(inc, dev):
    """Tickets whose CI name is not a monitored hostname are linked by the device serial number."""
    sn = dev[["host", "serial_number"]].dropna()
    sn = sn.assign(sn=sn["serial_number"].str.strip().str.lower())
    sn = sn[~sn["sn"].isin(JUNK_SERIALS)]
    owners = sn.groupby("sn")["host"].nunique()
    s2h = sn[sn["sn"].isin(owners[owners == 1].index)].drop_duplicates("sn").set_index("sn")["host"]
    inc["ci_host"] = inc["host"]
    known = inc["host"].isin(set(dev["host"])).to_numpy()
    via = inc["u_serial_number"].fillna("").str.strip().str.lower().map(s2h)
    use = ~known & via.notna().to_numpy()
    inc.loc[use, "host"] = via[use]
    inc["match"] = np.where(known, "hostname", np.where(use, "serial", "none"))
    return inc
```

Ticket de-duplication (verbatim, lines 221-227):

```python
    paths = sorted(glob.glob(str(C.MONTHLY / "snow_incidents_week_*.jsonl")))
    with ProcessPoolExecutor(max_workers=min(4, len(paths) or 1)) as ex:
        records = [r for chunk in ex.map(_read_incidents, paths) for r in chunk]
    inc = pd.DataFrame(records).drop_duplicates(subset=["number"], keep="last")
    for col in ("opened_at", "resolved_at", "closed_at"):
        inc[col] = pd.to_datetime(inc[col], errors="coerce")
    inc = inc.dropna(subset=["opened_at"]).reset_index(drop=True)
```

Extra-table missing-day handling (verbatim, lines 383-391):

```python
    sys_metrics = [m for m in C.EXTRA_METRICS if m.startswith("sys_")]
    rows = []
    for host, day in present:
        vals = merged.get((host, day), {})
        row = {"host": host, "date": day}
        for m in C.EXTRA_METRICS:
            v = vals.get(m)
            v = float(len(v)) if isinstance(v, set) else v
            row[m] = 0.0 if v is None and (m in COUNTED or m in sys_metrics) else (np.nan if v is None else v)
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/ingest.py:221-224 | `incidents.parquet` contains every ticket from all weekly SNOW files (W35-W41 locally; an ad-hoc check found tickets opened up to 2026-10-10), i.e. after `C.LABEL_END` (2026-09-13). Nothing here filters them; each consumer must cap. In this batch `features.build_training_set` caps labels via `label_last_day`, but `labels.train_text_model` and the control-exclusion rule do not (see labels note 2, features note 3). |
| 2 | Medium | orion_ew/ingest.py:361-366, 403-408 | `run()` does not rebuild `telemetry_extra.parquet`; `features.extra_store` builds it only when missing. After `--refresh` the extra table can be older than `telemetry.parquet`. |
| 3 | Medium | orion_ew/ingest.py:363 | `ingest_extra` globs `MONTHLY/*/<table>.jsonl`, so it ignores the option-A gzip files that now hold all extra tables for every device (incl. controls, W31-W41). Matches config's "extra tables only for incident devices" rule, but that rule is now a choice, not a data limit; docs that say "only incident devices have them locally" are stale. |
| 4 | Medium | orion_ew/ingest.py:93-98, 154-155 | Several rows for the same (host, day) are resolved by "last non-null row wins" (`dict.update`), with file order = largest file first. Not MAX as in the SQL "twin" (acquire.py) and not documented. Same input gives the same result, but the rule is arbitrary. |
| 5 | Medium | orion_ew/ingest.py:175-180 | Count metrics are 0.0 on any day where at least one of the 4 core tables reported, even if the event / crash table itself had no row (not pulled or not reported). "No data" and "zero events" are merged. Same for `COUNTED` and `sys_*` extra metrics (391). |
| 6 | Medium | orion_ew/ingest.py:164-166 | In option-A mode the pool is "control_pull" only by membership in the cached control list; every other device is "incident_pull". A control that later files a ticket stays "control_pull" here; labels must handle it (see labels.py). |
| 7 | Low | orion_ew/ingest.py:70-77 | `_rows` silently skips undecodable lines; no counter or log. Truncated gzip files would just lose rows. |
| 8 | Low | orion_ew/ingest.py:41, 61-63 | `parse_value` drops a leading minus from text values and takes the first number in any text (e.g. "Disk 1: 34%" -> 1; "1,234" -> 1). Data samples checked (Wi-Fi `signal_strength` values like "4", "5") are not affected. |
| 9 | Low | orion_ew/ingest.py:317-324 | System events are kept only if `(host, event date)` is also in `present` (built from `load_date`); SQL twin keeps any event date in the window. Small mismatch. |
| 10 | Low | orion_ew/ingest.py:247-275 vs orion_ew/acquire.py:45-59 | Category keys and system-event rules are duplicated (inverted dict in one file). `short_host` is also re-implemented in `experiments/build_temporal_features.py:51` and `experiments/overall_eda.py:26`. |
| 11 | Low | orion_ew/ingest.py:404 | `C.ARTIFACTS.mkdir(exist_ok=True)` without `parents=True`: fails if `ORION_HOME` points to a folder that does not exist yet. |

**Could not verify:**
- How often a (host, day) has several rows with different values in the core tables (no data scan was run).

### orion_ew/labels.py

**Header.** 207 lines, last modified 2026-10-10. "Stage 2a": gives every ticket an issue type (from its own words)
and a resolution class (from close notes / close code) with ordered keyword rules, flags device-health tickets,
and trains the "Signal A" text model that predicts P(hardware root cause) from ticket words.

**Where it fits.** Pipeline step `labels` (`run_pipeline.py`, `labels.run`). Other users (by function):
`label_incidents` - `orion_ew/retrieval_eval.py`, `orion_ew/root_cause_eval.py`, `orion_ew/text_eval.py`,
`orion_ew/tuning/root_cause.py`, `orion_ew/tuning/significance.py`; `text_dataset` - `orion_ew/tuning/text.py`
(line 26), `orion_ew/tuning/fusion_study.py`, `orion_ew/tuning/significance.py`, `scripts/run_audits.py`;
`text_hardware_proba` - `orion_ew/triage.py`, `scripts/sample_for_labelling.py`; `fix_section` - `orion_ew/memory.py`;
`ISSUE_RULES`, `RESOLUTION_RULES`, `_ISSUE_RE`, `HW_RES`, `ticket_text` - `scripts/sample_for_labelling.py`.
It calls `estimators.build_text` (TF-IDF + classifier from `C.TEXT_MODEL_CFG`), scikit-learn split / metric
functions, `joblib`.

**Reads / writes.** Reads `artifacts/incidents.parquet`; rewrites the same file with three new columns
(`issue_type`, `resolution`, `is_hardware`) (`run`, lines 193-201). Writes `artifacts/text_model.joblib`
(`{"pipeline", "metrics"}`) (`train_text_model`, line 186). `text_hardware_proba` reads `artifacts/text_model.joblib`.

**Constants and config.** `ISSUE_RULES` (21-43, 8 types), `RESOLUTION_RULES` (45-79, 11 classes), compiled `_ISSUE_RE`
/ `_RES_RE` (81-82), `PERIPHERAL_RE` (84-85), `NOT_DEVICE_RE` (87), `HW_RES` (88-89), `SW_RES` (90), `FIX_MARKERS`
(91-92), `FIX_TAIL_CHARS = 400` (93, hard-coded). Config: `C.HW_ISSUE_TYPES` (5 device-health types),
`C.RANDOM_STATE` (42), `C.TEXT_MODEL_CFG` (tuned: Logistic Regression, C 10, class_weight null), `C.INCIDENTS`,
`C.TEXT_MODEL`. Hard-coded in code: test size 0.2 (lines 159, 174, 176), threshold 0.5 for F1 (180, 184).
`C.LABEL_END` is **not** used: issue types, resolutions and the text model use every ticket in `incidents.parquet`.

**Rule order and special cases.**

| Step | Issue type (`label_incidents`, lines 130-132) |
|---|---|
| 1 | Text contains "live caption" -> "Software / Application" (accessibility campaign, not a device fault). |
| 2 | Else text matches `PERIPHERAL_RE` (printer, scanner, signature pad, lexmark, epson, zebra, keyboard, mouse, monitor, dock*, headset, webcam, charging cable, peripheral, label printer) -> "Peripheral / Accessory". |
| 3 | Else the type in `ISSUE_RULES` with the most distinct matching patterns; ties go to the earlier type (order: Disk / Storage, Crash / Freeze, Performance / Slowness, Boot / Power, Hardware Fault, Network, Access / Account, Software / Application); no hit -> "Other". |
| - | `is_hardware = issue_type in C.HW_ISSUE_TYPES` = {Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault}. |

| Step | Resolution (`label_incidents`, lines 127-128, 133-134) |
|---|---|
| 1 | `fix_section(close_notes)`: whitespace collapsed; "dispatch status: cancel" without "resolution notes" -> ""; else text after the last fix marker ("resolution notes:", "action taken:", "root cause:", "fix -", ...); else the whole note if <= 400 chars; else the last 400 chars from the first sentence break. |
| 2 | Resolution text = fix section + close code. If the note is non-empty but its fix section is empty, the text is "" (close code ignored). |
| 3 | Best rule by distinct hits, ties to the earlier class (order as in `RESOLUTION_RULES`); empty text or no hit -> "Unresolved / other". |

Text-model target (`resolution_target`, lines 139-144): 1 if resolution in `HW_RES` = {Hardware replaced / repaired,
Reimage / rebuild, Disk cleanup, Restart / power cycle, Driver / patch update}; 0 if in `SW_RES` = {Software fix /
reinstall, Access / account fix}; -1 (dropped) otherwise. Input text = `short_description + " " + description`.

Verbatim (lines 84-93, 125-136, 139-144):

```python
PERIPHERAL_RE = re.compile(r"printer|scanner|signature pad|lexmark|epson|zebra|keyboard|\bmouse\b|"
                           r"\bmonitor\b|\bdock|headset|webcam|charging cable|peripheral|label printer")
# Accessibility-feature campaign filed as "Windows Driver Reinstall": 50/75 closed as user guidance, not a device fault.
NOT_DEVICE_RE = re.compile(r"live caption")
HW_RES = {"Hardware replaced / repaired", "Reimage / rebuild", "Disk cleanup",
          "Restart / power cycle", "Driver / patch update"}
SW_RES = {"Software fix / reinstall", "Access / account fix"}
...
def label_incidents(inc):
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Software / Application" if NOT_DEVICE_RE.search(t) else
                         "Peripheral / Accessory" if PERIPHERAL_RE.search(t) else _best(t, _ISSUE_RE, "Other")
                         for t in text]
    out["resolution"] = [_best(t, _RES_RE, "Unresolved / other") if t.strip() else "Unresolved / other"
                         for t in res_text]
    out["is_hardware"] = out["issue_type"].isin(C.HW_ISSUE_TYPES)
    return out


def resolution_target(resolution):
    if resolution in HW_RES:
        return 1
    if resolution in SW_RES:
        return 0
    return -1
```

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `fix_section(note)` (96-108) | Extracts the "what fixed it" part of a close note (rules above). | `str` -> `str` | none | `label_incidents`, `memory.py` |
| `_best(text, rules, default)` (111-117) | Counts distinct matching regexes per rule; returns the first rule with the strict maximum, or `default` if none hit. | -> `str` | none | `label_incidents` |
| `ticket_text(df)` (120-122) | Lower-case `short_description + description + category + subcategory`. | DataFrame -> Series | none | `label_incidents`, sample script |
| `label_incidents(inc)` (125-136) | Adds `issue_type`, `resolution`, `is_hardware` to a copy. | DataFrame -> DataFrame (+3 cols) | none | `run`, 5 evaluation / tuning modules |
| `resolution_target(resolution)` (139-144) | Maps resolution to 1 / 0 / -1 (above). | `str` -> `int` | none | `text_dataset` |
| `ticket_template(df)` (147-149) | Title lower-cased with digit runs replaced by "#": group key for template-held-out splits. | -> Series | none | `text_dataset` |
| `strict_template(df)` (152-155) | First 4 words of the title after removing non-letters (T11): merges near-duplicate templates. | -> Series | none | `strict_template_auc` |
| `strict_template_auc(lab, x, y)` (158-161) | One `GroupShuffleSplit` (20% test, seed 42) by strict template; fits a fresh text pipeline; returns test ROC-AUC. | -> `float` | none | `train_text_model` |
| `text_dataset(inc)` (164-168) | Keeps tickets with target 0/1; returns (labelled rows, texts, targets, templates). | -> `(DataFrame, ndarray, ndarray, ndarray)` | none | `train_text_model`, tuning, audits |
| `train_text_model(inc, log=print)` (171-190) | Computes 3 test AUCs (random stratified split; unseen templates; strict templates, each 20% test, seed 42) and macro F1 at 0.5, then fits the final pipeline on **all** labelled tickets and saves it with the metrics. | -> `dict` metrics | writes `text_model.joblib` | `run` |
| `run(log=print)` (193-201) | Labels incidents, overwrites `incidents.parquet`, trains the text model. | -> DataFrame | 2 files written | `run_pipeline.py` |
| `text_hardware_proba(df)` (204-207) | Loads the saved pipeline (every call) and returns P(hardware) for each row's title + description. | DataFrame -> ndarray | file read | `triage.py`, sample script |

Effective text model in the current artifacts (from `artifacts/model_card.json`): `text_model.algorithm` "Logistic
Regression", `text_model.n_labeled` 84323. Study evidence (`outputs/tuning/3_text_summary.txt`, lines 39-45): chosen
"Logistic Regression (C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False)", unseen-template
AUC 0.9871, random-split AUC 0.9888.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/labels.py:30-31, 111-117 | Tie rule + broad words mislabel tickets as device-health. Example: `\bpower\b` (Boot / Power) matches "Power BI"; with one Software hit (e.g. "license") the tie goes to Boot / Power, which is in `C.HW_ISSUE_TYPES`. An ad-hoc read-only check of `artifacts/incidents.parquet` found Power BI tickets labelled Boot / Power (count not quoted; not in a results file). Such tickets become positives of the device-health model. |
| 2 | Medium | orion_ew/labels.py:171-186, 193-200 | Leak risk: the text model is fitted on every labelled ticket, including tickets opened after `C.LABEL_END` (incidents.parquet holds tickets up to 2026-10-10). Any later evaluation that scores W38+ tickets with `text_hardware_proba` (triage, fusion, frozen-model checks) would score tickets the model was trained on. Downstream use not verified in this batch. |
| 3 | Medium | orion_ew/labels.py:84-85 | `PERIPHERAL_RE` wins before any scoring, so "laptop slow, please monitor" or "PC freezes when docked" become "Peripheral / Accessory" (not device-health). `\bmonitor\b` also matches the verb. Ad-hoc check: every ticket whose text contains the word "monitor" is labelled Peripheral / Accessory. |
| 4 | Medium | orion_ew/labels.py:88-89 | "Restart / power cycle", "Disk cleanup" and "Driver / patch update" count as hardware root cause (target 1). This is a design choice, but the name "P(hardware root cause)" overstates it; restarts fix many software faults. |
| 5 | Low | orion_ew/labels.py:34-36 | Hardware Fault patterns `keyboard`, `\bmouse\b`, `\bmonitor\b`, `docking`, `\bdock\b`, `printer`, `scanner`, `peripheral` are unreachable: `PERIPHERAL_RE` catches them first. |
| 6 | Low | orion_ew/labels.py:47, 61 | "repaired (app\|application\|office)" (Software fix) also hits "repair" (Hardware replaced); with one hit each the tie goes to hardware. No such close notes in the current data (ad-hoc check), so no effect today. |
| 7 | Low | orion_ew/labels.py:127 | `fix_section(n)` is computed twice per ticket (condition and value). |
| 8 | Low | orion_ew/labels.py:4-5 | Docstring says the text model is "tuned in experiments/signal_a_monthly_tuning.py (5,344 combinations)"; the running settings come from `orion_ew/tuning/text.py` via `tuned_params.json`. Stale doc. |
| 9 | Low | orion_ew/labels.py:205 | `text_hardware_proba` reloads the joblib file on every call. |
| 10 | Low | orion_ew/labels.py:198 | `run` overwrites `incidents.parquet` in place; re-running `labels` without `ingest` is fine, but the file mixes raw and derived columns. |

**Could not verify:**
- Which downstream evaluations call `text_hardware_proba` on tickets opened after `C.LABEL_END` (outside this batch).

### orion_ew/features.py

**Header.** 259 lines, last modified 2026-10-10. "Stage 2b": holds all device-days in memory, cuts a telemetry
window per device and reference day, turns it into 9 statistics per metric, and builds the training set
(positives = ticket devices at their reference ticket, negatives = clean controls) plus "normal fleet" ranges.

**Where it fits.** Pipeline step `features` (`run_pipeline.py`: `TelemetryStore`, `build_training_set`,
`population_stats`). It is the shared window/feature code for scoring and studies:
`TelemetryStore` (15 files, e.g. `orion_ew/backtest.py`, `orion_ew/frozen_eval.py`, `orion_ew/monitoring.py`,
`orion_ew/tuning/common.py`, `experiments/d10_d11_study.py`); `feature_matrix` (14 files incl. `orion_ew/model.py`,
`orion_ew/predict.py`, `orion_ew/triage.py`, `orion_ew/memory.py`); `build_training_set` (`run_pipeline.py`,
`orion_ew/frozen_eval.py`, `orion_ew/tuning/common.py`, `experiments/d10_d11_study.py`); `profile_codes` (7 files);
`to_day` (12), `from_day` (6), `label_last_day` (`orion_ew/backtest.py`, `orion_ew/memory.py`), `virtual_hosts`
(`orion_ew/backtest.py`, `orion_ew/logs.py`, `orion_ew/monitoring.py`, `orion_ew/outcomes.py`), `feature_quantiles`
(6), `load_population` (`orion_ew/graph.py`, `orion_ew/predict.py`, `orion_ew/triage.py`), `onset_matrix`
(`orion_ew/tuning/onset.py`, `orion_ew/tuning/significance.py`), `extra_store` (`orion_ew/tuning/root_cause.py`).
It calls `ingest.ingest_extra` (lazy), `feedback.usable` (lazy), `config`, numpy, pandas, `zlib`.

**Reads / writes.**

| Path | R/W | By |
|---|---|---|
| `artifacts/telemetry.parquet` | R | `TelemetryStore()` default |
| `artifacts/devices.parquet` (`host`, `is_virtual`) | R | `virtual_hosts` |
| `artifacts/telemetry_extra.parquet` | R (built if missing) | `extra_store` |
| `artifacts/training_set.parquet` (`C.TRAINING_SET`) | W (if `write=True`) | `build_training_set` |
| `artifacts/population.json` (`C.POPULATION`) | W / R | `population_stats` / `load_population` |

`training_set.parquet` columns: `host`, `ref_date`, `label_any`, `label_hw`, `issue_type`, `resolution`,
`incident_number`, `source` ("incident" / "control" / feedback rows), `coverage_days`, `week` ("YYYY-Www" of
`ref_date`), the 135 `C.FEATURE_COLS`, the 4 `C.PROFILE_COLS`.

**Constants and config.** Module: `N_METRICS` (18) = 15, `N_STATS` (19) = 9 (10 if onset), `SIGN` (20) = -1 for
`C.BAD_LOW` metrics else +1, `EPOCH` (21), `ONSET_DAYS = 3` (124, hard-coded). Config: `C.LOOKBACK` (tuned 21),
`C.GAP` (3), `C.MIN_COVERAGE` (tuned 14), `C.LABEL_END`, `C.EXCLUDE_VIRTUAL`, `C.OTHER_TICKETS_AS_NEGATIVES`,
`C.RANDOM_STATE`, `C.METRICS`, `C.BAD_LOW`, `C.STATS`, `C.FEATURE_COLS`, `C.PROFILE_ATTRS`, `C.PROFILE_COLS`,
`C.QUANTILES`, `C.EXTRA_METRICS`, `C.EXTRA_BAD_LOW`. Hard-coded: daily quantiles `(10, 50, 90)` (248) instead of
`C.QUANTILES`; `onset_stats` needs at least `ONSET_DAYS + 3` rows (133). No stale 30-day / 7-day / 400-tree values
in code; defaults are read from config at call time.

**Window construction.** `TelemetryStore.window(host, end_day, span)` returns the rows with
`end_day - span <= day <= end_day` (both ends included, i.e. `span + 1` calendar days). Training uses
`end_day = ref_day - GAP` and `span = lookback - GAP` (lines 213-214), so the window is days `ref - 21 .. ref - 3`
= 19 calendar days with the tuned values; `coverage_days` = number of reported days in it; rows with fewer than
`MIN_COVERAGE` (14) are dropped (216-217). Scoring callers use the same span with `end_day = scoring day`
(e.g. `orion_ew/predict.py` line 98).

```python
    def window(self, host, end_day, span):
        days, vals = self.index[host]
        m = (days >= end_day - span) & (days <= end_day)
        return days[m], vals[m]
```

```python
    end_days = [to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
    rows["coverage_days"] = cov
    keep = cov >= min_coverage
    rows = rows[keep].reset_index(drop=True)
```

**Feature formulas** (`window_stats`, lines 79-121; per metric, NaN readings ignored; all NaN if the metric has no
reading in the window):

| # | Stat | Formula |
|---|---|---|
| 0 | mean | `nanmean` |
| 1 | min | `nanmin` |
| 2 | max | `nanmax` |
| 3 | std | `nanstd` (population, ddof 0) |
| 4 | first | first non-NaN value in day order |
| 5 | last | last non-NaN value |
| 6 | delta | last - first |
| 7 | slope | least-squares slope of value vs day offset (`day - first day of window`), valid points only; per day; 0 if all valid points are on one day |
| 8 | cusum | one-sided CUSUM: `dev = sign * (value - window median)` (0 for NaN), `run = max(0, run + dev)`, feature = max of `run`. No slack and no scaling, so it is in metric units and grows with the number of reported days. |
| 9 | onset (only if tuned on; currently off) | `sign * (mean(last 3) - mean(earlier)) / std(window)`; NaN if fewer than 6 rows |

Missing days: absent calendar days are simply not rows; slope uses true day offsets; CUSUM steps only over
reported days; NaN readings add 0 to CUSUM and are skipped by the other stats.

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
```

**Labels, leak guard and pool use** (`build_training_set`, lines 184-204, verbatim):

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

`label_last_day` (32-34) = `min(store.last_day, LABEL_END)`. Controls are removed if they have **any** ticket in
`incidents.parquet` (also after `LABEL_END`), so a control that files later is neither a positive nor a negative.
Virtual machines are removed when the store is built (`EXCLUDE_VIRTUAL`, lines 53-54), so their tickets and
controls drop out.

**Profile codes** (`profile_codes`, 168-176): for model, manufacturer, chassis type and OS, the lower-cased string
(or "unknown") is turned into a CRC32 integer. These codes are later target-encoded inside the predictor
(`orion_ew/estimators.py` line 171, `TargetEncoder(..., random_state=C.RANDOM_STATE)`).

```python
    for j, attr in enumerate(C.PROFILE_ATTRS.values()):
        vals = pd.Series(list(hosts)).map(dev[attr]).astype("object")
        vals = vals.where(vals.notna(), "unknown").astype(str).str.strip().str.lower()
        out[:, j] = [zlib.crc32(v.encode()) for v in vals]
```

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `to_day(ts)` (24-25) | Timestamp -> integer days since 1970-01-01 (time of day dropped). | -> `int` | none | 12 files |
| `from_day(day)` (28-29) | Inverse of `to_day`. | `int` -> `Timestamp` | none | 6 files |
| `label_last_day(store)` (32-34) | Last day whose tickets may be labels: `min(store.last_day, LABEL_END)`. | store -> `int` | none | `build_training_set`, backtest, memory |
| `virtual_hosts()` (37-42) | Hosts with `is_virtual == "Yes"` in devices.parquet; empty set if the file is missing. | -> `set` | file read | `TelemetryStore`, 4 modules |
| `TelemetryStore.__init__(tel=None, metrics=None, bad_low=None)` (48-60) | Loads telemetry (default file), drops VMs, converts dates to day ints, splits rows into per-host arrays using contiguous host runs; records `last_day`. | -> object with `index {host: (days, vals)}`, `metrics`, `sign`, `last_day` | file read | 15 files |
| `TelemetryStore.hosts()` (62-63) | List of hosts in the index. | -> `list` | none | monitoring, predict |
| `TelemetryStore.window(host, end_day, span)` (65-68) | Rows with day in `[end_day - span, end_day]`. | -> `(days, vals[n x m])` | none | feature functions |
| `extra_store()` (71-76) | Store over the 28 extra metrics; builds the extra Parquet first if missing. | -> `TelemetryStore` | may run `ingest.ingest_extra` | tuning/root_cause |
| `window_stats(days, vals, sign=SIGN)` (79-121) | 9 (or 10) stats per metric (table above), flattened metric-major. | -> `ndarray (m * N_STATS)` | none | `feature_matrix` |
| `onset_stats(vals, sign=SIGN)` (127-143) | Onset stat per metric (above). | -> `ndarray (m)` | none | `window_stats`, `onset_matrix` |
| `onset_matrix(store, hosts, end_days, span)` (146-153) | Onset stat only, same windows. | -> `ndarray (n x m)` | none | tuning/onset, tuning/significance |
| `feature_matrix(store, hosts, end_days, span)` (156-165) | Feature row per (host, end day); hosts not in store get NaN and coverage 0. | -> `(ndarray n x m*N_STATS, int coverage[n])` | none | 14 files |
| `profile_codes(hosts, devices)` (168-176) | CRC32 codes of 4 static attributes. | -> `ndarray (n x 4)` | none | `build_training_set`, 7 files |
| `build_training_set(store, inc, devices, feedback=None, log=print, lookback=None, min_coverage=None, write=True)` (179-227) | Positives (above), controls with reference dates drawn from the positives' dates (seed 42), optional feedback rows (`feedback.usable`), windows, coverage filter, profile codes, ISO week. | -> DataFrame | writes training_set.parquet if `write`; seeded RNG | pipeline, frozen_eval, tuning/common, d10_d11 study |
| `feature_quantiles(frame)` (230-236) | Per feature, percentiles `C.QUANTILES` over non-NaN values. | -> `dict` | none | `population_stats`, 6 files |
| `population_stats(store, training, log=print)` (239-254) | Feature quantiles over training controls + daily 10/50/90 percentiles of every control device-day in the store. | -> `dict` | writes population.json | pipeline |
| `load_population()` (257-259) | Reads population.json. | -> `dict` | file read | graph, predict, triage |

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/features.py:65-68, 213-214 | Window is `lookback - GAP + 1` = 19 calendar days (ref-21 .. ref-3), not 21 and not 18. `artifacts/model_card.json` reports `lookback_days` 21; `orion_ew/model_card.py` line 81 and `orion_ew/log_fusion.py` line 118 say `LOOKBACK - GAP` = 18 days. Off-by-one in the docs; `MIN_COVERAGE` 14 is out of 19 possible days. |
| 2 | Medium | orion_ew/features.py:112-118 | CUSUM has no slack and no scaling: value is in metric units and grows with the number of reported days in the window (14-19). Coverage is filtered but still varies, so CUSUM partly measures data density; a tree model can still exploit it. |
| 3 | Medium | orion_ew/features.py:198-199 | Control exclusion uses every ticket in `incidents.parquet`, including tickets after `LABEL_END`. That uses future information to clean the negative set (controls that will file later are removed). It avoids label noise but makes the control set "cleaner than reality" for the W35-W37 evaluation. |
| 4 | Medium | orion_ew/features.py:168-176 | Profile attributes come from the latest `device_daily_detail` row (`ingest`, `last_detail_date`), possibly after the reference ticket and its fix (e.g. OS changed after a reimage). Small leak risk for `profile_os`. |
| 5 | Low | orion_ew/features.py:188, 190 | `groupby("host").first()` takes the first **non-null** value per column, which can mix rows. Safe today because the used columns are never null after ingest / labels, but fragile. |
| 6 | Low | orion_ew/features.py:57-59 | Per-host split assumes `tel` is sorted by host; no sort or check. All current callers pass the sorted Parquet (only `extra_store` passes a frame), so it holds today. |
| 7 | Low | orion_ew/features.py:206-210 | Feedback rows are appended without a check here that their `ref_date` is `<= LABEL_END`; depends on `feedback.usable` (not verified in this batch). |
| 8 | Low | orion_ew/features.py:244-249 | `population_stats` uses every control device-day in the store (up to the last telemetry day, after `LABEL_END`) and hard-coded (10, 50, 90) instead of `C.QUANTILES`. Reference ranges only; not a label leak. |
| 9 | Low | orion_ew/features.py:73-75 | `extra_store` never rebuilds an existing extra Parquet (stale after `--refresh`, see ingest note 2). |
| 10 | Low | orion_ew/features.py:109 | Slope is 0 (not NaN) when all valid readings fall on one day; a single reading gives slope 0 and std 0, which looks like "stable". |

**Could not verify:**
- Whether `feedback.usable` enforces `LABEL_END` on feedback rows.

### orion_ew/logs.py

**Header.** 263 lines, last modified 2026-10-10. "S1": reads raw Windows system-event rows and Orion event-detail
rows, masks variable parts of messages, mines message templates with Drain3 per event type, and stores one row per
run of the same template on the same device and day, plus a template table and a results page.

**Where it fits.** Thesis study S1, run as `python3 -m orion_ew.logs` (lines 262-263) and by
`scripts/freeze_results.py` step `s1_logs` (lines 58, 88-107; only if a raw log file is newer than
`log_events.parquet`). Not a `run_pipeline.py` step. Imported by: `orion_ew/log_anomaly.py` (31: `EVENTS`,
`log_hosts`), `orion_ew/log_fusion.py` (28: `EVENTS`, `log_hosts`), `orion_ew/kg_impact.py` (35: `EVENTS`,
`log_hosts`), `orion_ew/kg_examples.py` (22: `log_hosts`), `orion_ew/metric_anomaly.py` (198: `log_hosts`),
`orion_ew/text_eval.py` (30: `mask`), `scripts/freeze_results.py` (`SYS`, `DET`, `sources`). It calls
`ingest.short_host`, `features.virtual_hosts` (lazy), `evaluation._md`, `drain3` (lazy), `orjson`, numpy, pandas.

**Reads / writes.**

| Path | R/W | By |
|---|---|---|
| `data/monthly_pull/option_a/system_events_daily_log.done`, `event_details_daily_log.done` | R (existence) | `option_a_complete` |
| `data/monthly_pull/option_a/orion_week_*/system_events_daily_log.jsonl.gz`, `.../event_details_daily_log.jsonl.gz` (W31-W41 locally) | R | `sources`, `_read` |
| fallback: `data/monthly_pull/orion_week_*/<table>.jsonl` | R | `sources` |
| `data/monthly_pull/option_a/hosts.json` (else `artifacts/devices.parquet`) | R | `log_hosts` |
| `artifacts/devices.parquet`, `artifacts/incidents.parquet` | R | `write_md` |
| `artifacts/log_events.parquet` (`EVENTS`) | W | `run` |
| `artifacts/log_templates.parquet` (`TEMPLATES`) | W | `run` |
| `outputs/thesis/results/s1_log_templates.md` | W | `write_md` |

`log_events.parquet` columns: `host`, `ts`, `day` (= `load_date`), `level`, `source`, `event_id`, `template_id`, `n`
(categoricals except `ts`, `day`, `n`). `log_templates.parquet`: `template_id`, `events`, `devices`, `critical`,
`error`, `warning`, `source`, `event_id`, `template`.

**Constants and config.** `EVENTS`, `TEMPLATES` (34; paths defined here, not in config), `RESULTS` (35),
`LEVELS = {Critical, Error, Warning}` (36), `SYS`, `DET` table names (37), `MASKS` (38-41). Config: `C.ARTIFACTS`,
`C.THESIS_OUT`, `C.MONTHLY`, `C.DEVICES`, `C.INCIDENTS`, `C.EXCLUDE_VIRTUAL`. Hard-coded: Drain3 similarity 0.5 and
depth 4 (147), worker count `min(6, cpu)` (127), template text cut 110 chars and top 25 (235-236). `C.LABEL_END`
is **not** used: events from every pulled week are read and templates are mined over all of them.

Masking (verbatim, lines 38-41, 64-67):

```python
MASKS = [(re.compile(r"\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?"), "<GUID>"),
         (re.compile(r"\b(?:[A-Z]+\\)+\S+"), "<DEVPATH>"),
         (re.compile(r"0x[0-9A-Fa-f]+"), "<HEX>"),
         (re.compile(r"\b\d+(?:[.:]\d+)*\b"), "<NUM>")]
...
def mask(msg):
    for rx, tok in MASKS:
        msg = rx.sub(tok, msg)
    return " ".join(msg.split())
```

Row parsing (verbatim, lines 94-108):

```python
            if kind == SYS:
                level, src = r.get("level") or "", r.get("source") or ""
                if level not in LEVELS or not src:
                    continue
                ts = r.get("time_created") or ""
                ts = ts[:19].replace(" ", "T") if ts[:1].isdigit() else "NaT"
                t, m = f"{src}|{r.get('event_id') or ''}", r.get("message") or ""
            else:
                cat, ts = r.get("event_category") or "", r.get("start_time_utc") or ""
                if not cat or not ts[:1].isdigit():   # corrupt rows spill multi-line evidence into the category
                    continue
                ts, level, t, m = f"{ts[6:10]}-{ts[0:2]}-{ts[3:5]}T{ts[11:19]}", "Event", f"EventDetails|{cat}", ""
            cols["host"].append(host(short_host(r.get("computer_name"))))
            cols["ts"].append(ts)
            cols["day"].append(str(r.get("load_date") or "NaT")[:10])
```

De-duplication (verbatim, lines 135-139) - only for the older overlapping pulls:

```python
    ev = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    if not option_a_complete():   # older pulls overlap in time: drop exact repeats
        key = pd.DataFrame(ev).duplicated(["host", "ts", "typ", "msg"]).to_numpy()
        ev = {k: v[~key] for k, v in ev.items()}
    return ev, {k: b.names for k, b in books.items()}
```

Run collapsing (verbatim, lines 179-187):

```python
def collapse_runs(ev, tmpl):
    """Sort by device and time; one row per run of the same template on the same device and day, n = run length."""
    order = np.lexsort((ev["ts"], ev["host"]))
    h, d, t = ev["host"][order], ev["day"][order], tmpl[order]
    start = np.r_[True, (h[1:] != h[:-1]) | (d[1:] != d[:-1]) | (t[1:] != t[:-1])]
    idx = np.flatnonzero(start)
    n = np.diff(np.r_[idx, len(order)]).astype(np.int32)
    keep = order[idx]
    return {k: v[keep] for k, v in ev.items()}, tmpl[keep], n
```

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `option_a_complete()` (44-45) | True if both log tables have an option-A `.done` marker. | -> `bool` | file checks | `sources`, `read_all`, `run` |
| `log_hosts()` (48-54) | Devices whose log tables were pulled: option-A `hosts.json`, else all hosts in devices.parquet; minus VMs if `EXCLUDE_VIRTUAL`. | -> `set` | file reads | 5 modules |
| `sources(kind)` (57-61) | Sorted raw file list for `SYS` or `DET` (option-A gzip if complete, else older JSONL). | -> `list[str]` | glob | `read_all`, freeze_results |
| `mask(msg)` (64-67) | Applies `MASKS` in order, collapses whitespace. | `str` -> `str` | none | `mine`, `text_eval.py` |
| `Codes` (70-79): `__init__` (71-72), `__call__(s)` (74-79) | String -> dense int code book; `names` keeps the reverse list. | `str` -> `int` | mutates itself | `_read`, `read_all`, `mine` |
| `_read(args)` (82-118) | Worker: parses one file. System events kept only for Critical / Error / Warning with a source; type = source + "\|" + event_id. Event details: type = "EventDetails\|" + category, timestamp rebuilt from `MM/DD/YYYY HH:MM:SS`. Returns int-coded arrays and local code books; rows with no `load_date` dropped. | `(path, kind)` -> `(path, arrays, books)` | none | `read_all` (process pool) |
| `read_all(log=print)` (121-139) | Runs `_read` over all files (largest first), remaps local codes to global ones, concatenates; drops exact repeats only in the non-option-A case. | -> `(ev dict of arrays, names dict)` | none | `run` |
| `mine(ev, names, log=print)` (142-176) | For each system event type, one Drain3 miner over the unique masked messages; each (type, message) pair gets template id `source:event_id:cluster`; event-detail types get `ED:<category>`. Returns a template code per event row, template names, template text, counts. | -> `(codes, names, text, stats)` | none | `run` |
| `collapse_runs(ev, tmpl)` (179-187) | Sort by host and time; a new run starts when host, day or template changes; keeps the first row of each run with `n` = run length. | -> `(ev, tmpl, n)` | none | `run` |
| `run(log=print)` (190-226) | read -> mine -> template table (events, devices, level counts, source, event id, text) -> collapse -> write both Parquet files and the markdown page. | -> `(events DataFrame, templates DataFrame)` | writes 3 files | `__main__`, freeze_results |
| `write_md(ev, tab, stats, total)` (229-259) | Builds `s1_log_templates.md`: totals, raw -> masked -> template counts, coverage of ticket devices vs clean controls, per-type table, top 25 templates, event-detail categories. | -> None | writes markdown | `run` |

Results written by this module (`outputs/thesis/results/s1_log_templates.md`, lines 3-6): 131,696,725 Critical /
Error / Warning events and 55,693,177 event-detail events on 16,078 devices, 27 Jul - 09 Oct 2026; stored as
37,024,977 runs; 39,469 distinct raw messages -> 1,637 after masking -> 140 templates over 19 event types, plus 11
event-detail categories; coverage 5,969 devices with a ticket and 9,802 clean controls (of 9,919).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/logs.py:136-138 | In option-A mode (the current data) there is no de-duplication. `ingest.py` (line 318) and `acquire.py` (line 92) both state that this event log "repeats recent history across days" and de-duplicate by event identity; here a repeated event is kept once per `load_date`, which inflates counts and run lengths `n`. `scripts/pull_option_a.py` (line 104) selects raw rows without de-duplication. |
| 2 | Medium | orion_ew/logs.py:108, 117 | `day` is the `load_date`, not the event's own date (`ts`). `ingest._read_extra` counts system events on the event date. Downstream windows that use `day` place an event on the day it was reported, possibly days later. Not a future leak, but inconsistent with ingest. |
| 3 | Medium | orion_ew/logs.py:190-226; results line 3 | No `LABEL_END` cap: the result page covers 27 Jul - 09 Oct 2026, and Drain3 templates are mined from all weeks and all devices. The vocabulary is label-free, but template ids for W35-W37 depend on post-cut-off messages; downstream S2 / S3 must window by date themselves. |
| 4 | Low | orion_ew/logs.py:99, 105, 113 | Timestamps are built by string slicing (`MM/DD/YYYY` positions for event details). A non-zero-padded or different format produces an invalid string and `np.array(..., dtype="datetime64[s]")` raises, stopping the whole run. SYS `time_created` is local-format, DET `start_time_utc` is UTC: mixed time bases in `ts`. |
| 5 | Low | orion_ew/logs.py:148-168 | Drain3 output depends on message order, which follows global code order, which follows file sizes. Re-running with new files can renumber `cluster_id`, so template ids are not stable across runs (matters for anything frozen on template ids). |
| 6 | Low | orion_ew/logs.py:34; orion_ew/log_anomaly.py:474 | Output paths live in this module, not in config; `log_anomaly.py` hard-codes `artifacts/log_templates.parquet` again instead of `logs.TEMPLATES`. |
| 7 | Low | orion_ew/logs.py:3, 253 | Docstring and page text say "~21 / about 21 event types"; the current result shows 19 event types. |
| 8 | Low | orion_ew/logs.py:90-93 | Undecodable JSON lines are skipped with no count. |
| 9 | Low | orion_ew/logs.py:172-173 | `mask` is recomputed for every system message just to count them (already computed in the loop via `masked`). |
| 10 | Low | orion_ew/logs.py:135 | `parts[0]` raises `IndexError` with an unclear message if no log file is found. |
| 11 | Low | orion_ew/logs.py:238-240 | "clean controls" in the coverage line = control pool minus any device in `incidents.parquet`, including tickets after `LABEL_END` (same rule as features.py note 3). |

**Could not verify:**
- How often the same system event (same `time_created`, source, event id) appears on more than one `load_date` in
  the option-A pull (no data scan run), i.e. the size of the inflation in note 1.
- Whether the S0 pull included the `message` column (`--message`); the 39,469 distinct raw messages in the results
  suggest it did.

## Part 2 - model, estimators, calibration, baselines, evaluation, reports

Settings in force for this part (orion_ew/config.py lines 157-197, read with artifacts/tuned_params.json):

| Setting | config.py default | Value in production (tuned_params.json) |
|---|---|---|
| `LOOKBACK` | 30 days | 21 days |
| `MIN_COVERAGE` | 7 days | 14 days |
| `PREDICTOR` | Random Forest, 400 trees, depth 20, `sqrt`, leaf 5, balanced | Extra Trees, `class_weight="balanced"`, `max_depth=None`, `min_samples_leaf=5`, `n_estimators` 400 in the file, raised to `STABLE_TREES = 2000` at import (config.py lines 169-176) |
| `PROFILE` | False | True (device profile target-encoded, `MODEL_COLS = FEATURE_COLS + PROFILE_COLS`) |
| `ONSET` | False | False |
| `CALIBRATION` | `{"method": "none", "tiers": "cumulative"}` | `{"method": "platt", "tiers": "bootstrap"}` |
| `TEXT_MODEL_CFG` | LR, C=30, balanced, sublinear tf | LR, C=10, `class_weight=None`, ngram (1,2), min_df 1, `sublinear_tf=False` |

Tuning studies set `ORION_IGNORE_TUNED=1` (config.py lines 157-162), so they see the defaults above, not these
values, and keep their own grid tree counts (no 2000-tree override).

### orion_ew/estimators.py

**Header.** 183 lines, last modified 2026-10-10. One registry of model families, hyperparameter grids and pipeline
builders, shared by the tuning studies and the production pipeline so the tuned winner is rebuilt exactly.

**Where it fits.** Model-building layer for step "model" of run_pipeline.py and for all tuning studies.
Imported by orion_ew/model.py, orion_ew/labels.py (text model), orion_ew/tuning/{predictor, text, windows, onset,
profile, calibration, final, significance, fusion_study}.py and scripts/run_audits.py. Calls only scikit-learn
(1.5.2 in the system `python3`), optional `lightgbm` / `xgboost`, and `config`.

**Reads / writes.** No files. Reads `C.PREDICTOR`, `C.TEXT_MODEL_CFG`, `C.PROFILE`, `C.PROFILE_COLS`,
`C.RANDOM_STATE` at call time.

**Constants and config used.**

| Name (line) | Value | Note |
|---|---|---|
| `RS` (25) | `C.RANDOM_STATE` = 42 | seed for SGD, tree models, boosting, Passive Aggressive, TargetEncoder |
| `CS` (26) | `[0.03, 0.1, 0.3, 1, 3, 10, 30, 100]` | hard-coded C grid for LR / Linear SVM |
| `PREDICTOR_FAMILIES` (29-64) | 10 families + up to 2 optional | name -> (estimator, needs scaling, grid, reason) |
| `MISSING_FAMILIES`, `OPTIONAL_FAMILIES` (67, 86) | LightGBM, XGBoost | added only if importable |
| `TFIDF_GRID` (88) | ngram (1,1)/(1,2), min_df 1/3, sublinear True/False | text grid shared by all text families |
| `TEXT_FAMILIES` (90-104) | 7 families | |
| `HYPERPARAM_DOCS` (106-131) | plain-English parameter notes | used by tuning reports |
| hard-coded | `max_iter=3000/5000`, `TfidfVectorizer(max_features=50000)` (line 145), `CalibratedClassifierCV(..., cv=3)` (line 154) | not in config |

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `predictor_pipeline(name)` (134-140) | Builds `impute (median) -> [StandardScaler if family needs it] -> clf` with a fresh clone of the family estimator. | family name -> `Pipeline` | none | `build_predictor`, tuning/predictor.py (grid search) |
| `text_pipeline(name)` (143-145) | `TfidfVectorizer(max_features=50000) -> clf` (clone). | family name -> `Pipeline` | none | `build_text`, tuning/text.py |
| `_fix(params)` (148-149) | Turns JSON lists for `*ngram_range` back into tuples. | dict -> dict | none | `build_predictor`, `build_text` |
| `_with_proba(pipe)` (152-154) | If the pipeline has no `predict_proba` (Linear SVM, Ridge, SGD hinge, Passive Aggressive) wraps it in `CalibratedClassifierCV(method="sigmoid", cv=3)`. | pipe -> estimator | none | `build_predictor`, `build_text` |
| `build_predictor(cfg=None, profile=None)` (157-162) | Production / study predictor: family pipeline, tuned params set, optional profile encoder, probability wrapper. Unfitted. `cfg` defaults to `C.PREDICTOR`; `profile` defaults to `C.PROFILE`. | -> estimator | none | model.py `fit`, `retrain_variants`; tuning studies |
| `with_profile(pipe)` (165-174) | Puts a `ColumnTransformer` with a binary `TargetEncoder` on the last `len(PROFILE_COLS)` = 4 columns in front of the model; other columns pass through. | pipe -> `Pipeline(profile, model)` | none | `build_predictor` |
| `build_text(cfg=None)` (176-179) | Same for the ticket-text model; `cfg` defaults to `C.TEXT_MODEL_CFG`. | -> estimator | none | labels.py, tuning/text.py, fusion_study, significance, run_audits |
| `clean(params)` (182-183) | Tuples -> lists so params can be saved as JSON. | dict -> dict | none | tuning/predictor.py, tuning/text.py |

**Production predictor (resolved).** `build_predictor()` with the tuned config gives:
`Pipeline(profile = ColumnTransformer(TargetEncoder(target_type="binary", random_state=42) on the last 4 columns,
remainder="passthrough"), model = Pipeline(impute = SimpleImputer("median"), clf = ExtraTreesClassifier(n_jobs=-1,
random_state=42, class_weight="balanced", max_depth=None, min_samples_leaf=5, n_estimators=2000)))`.
Not set and therefore library defaults (scikit-learn 1.5.2): `max_features="sqrt"`, `bootstrap=False`,
`criterion="gini"`; TargetEncoder `cv=5`, `shuffle=True`, `smooth="auto"`. Extra Trees has `predict_proba`, so no
`CalibratedClassifierCV` wrapper; probability calibration is done separately in model.py / calibration.py.

```python
# orion_ew/estimators.py:predictor_pipeline / _with_proba / build_predictor / with_profile (lines 134-174)
def predictor_pipeline(name):
    est, scale, _, _ = PREDICTOR_FAMILIES[name]
    steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    return Pipeline(steps)
...
def _with_proba(pipe):
    # Risk scores must be probabilities; margin-only models are Platt-calibrated.
    return pipe if hasattr(pipe, "predict_proba") else CalibratedClassifierCV(pipe, method="sigmoid", cv=3)


def build_predictor(cfg=None, profile=None):
    cfg = cfg or C.PREDICTOR
    pipe = predictor_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    if C.PROFILE if profile is None else profile:
        pipe = with_profile(pipe)
    return _with_proba(pipe)


def with_profile(pipe):
    """Target-encode the device-profile codes (the last len(PROFILE_COLS) columns) before the model.

    TargetEncoder cross-fits during fit, so a training row never sees its own label in its encoding.
    """
    n = len(C.PROFILE_COLS)
    enc = ColumnTransformer([("te", TargetEncoder(target_type="binary", random_state=C.RANDOM_STATE), slice(-n, None))],
                            remainder="passthrough")
    return Pipeline([("profile", enc), ("model", pipe)])
```

```python
# orion_ew/estimators.py: Extra Trees family and its tuning grid (lines 56-59)
    "Extra Trees": (ExtraTreesClassifier(n_jobs=-1, random_state=RS), False,
                    {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
                     "clf__min_samples_leaf": [1, 5], "clf__class_weight": ["balanced", "balanced_subsample"]},
                    "More randomised forest; lower variance."),
```

Cross-fitting: `Pipeline.fit` calls `ColumnTransformer.fit_transform`, which calls `TargetEncoder.fit_transform`;
that uses 5-fold shuffled cross-fitting, so a training row is encoded with folds that exclude it. At predict time
the encoder uses the full-training-set encoding. This is scikit-learn behaviour, not code in this file.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/estimators.py:171-174 | `ColumnTransformer` outputs the 4 encoded profile columns FIRST, then the passthrough columns. The fitted model's column order is `PROFILE_COLS + FEATURE_COLS`, not `MODEL_COLS`. orion_ew/importance.py:58-60 handles this; any other reader of `feature_importances_` must too (orion_ew/memory.py:181 reads `rf.feature_importances_` - not checked here). |
| 2 | Medium | orion_ew/estimators.py:57-58 vs config.py:169-176 | Tuning grids only try 200 / 400 trees; production silently uses 2000 (`STABLE_TREES`). The tuned "winner" is therefore not rebuilt exactly as the module docstring (lines 3-4) claims. Documented in config as P12, but stale wherever "400 trees" is quoted. |
| 3 | Low | orion_ew/estimators.py:30 | "Baseline (most frequent)" uses `DummyClassifier(strategy="prior")`, not `"most_frequent"`. Same AUC (0.5), but the name is wrong. |
| 4 | Low | orion_ew/estimators.py:33, 36, 91, 94 | No `random_state` on `LogisticRegression(solver="liblinear")` or `LinearSVC`; liblinear can shuffle in the dual solver. Minor non-determinism risk in studies only. |
| 5 | Low | orion_ew/estimators.py:60-63, 79-83 | Hist Gradient Boosting and XGBoost grids have no class weighting while all other families try `"balanced"`. The family comparison is not like-for-like on the imbalanced task. |
| 6 | Low | orion_ew/estimators.py:154 | `CalibratedClassifierCV(cv=3)` changes the model being compared (ensemble of 3 calibrated fits) for margin-only families only. |
| 7 | Low | orion_ew/estimators.py:102 | "previous leaderboard #1" is a stale claim about an older run. |
| 8 | Low | orion_ew/estimators.py:145 | `max_features=50000` cap is not in the TF-IDF grid or config. |

**Could not verify:**
- Which Python environment the pipeline runs with: `.venv/bin/python` has no scikit-learn installed; system
  `python3` has 1.5.2. Library defaults above assume 1.5.2.
- Whether lightgbm / xgboost were installed when the predictor study last ran (`MISSING_FAMILIES` is decided at
  import).

### orion_ew/model.py

**Header.** 310 lines, last modified 2026-10-10. Pipeline step "model": trains the device-health (`hw`) and
any-ticket (`any`) predictors, validates them on the last labelled week, retrains on all labelled weeks, and writes
the model bundle and model card. Also holds the production alert-budget tiering (`capacity_tiers`).

**Where it fits.** `run(store)` is called by run_pipeline.py (step `model`, line 78). Other functions are reused by
orion_ew/predict.py (`load`, `load_card`, `capacity_tiers`), orion_ew/monitoring.py (`capacity_tiers`),
orion_ew/triage.py, orion_ew/shapley.py, orion_ew/reports.py (`target_frame`, `time_split`, `fit`), and many studies
(ablation, backtest, beyond_type, feedback_sim, frozen_eval, importance, kg_examples, linkability, log_fusion,
model_card, tuning/{calibration, common, final}, experiments/d10_d11_study.py, scripts/run_audits.py).
Calls: `estimators.build_predictor`, `calibration` (`inner_oof`, `CalibratedModel`, `cutoffs`, `cal_metrics`,
`NAMES`, `CUTOFF_METHODS`), `features` (`to_day`, `feature_matrix`), `baselines.scores`, `anonymise.key`,
`importance` (`permutation`, `groups`), `evaluation.precision_at_capacity`, `reports.fleet_rows`.

**Reads / writes.**

| Direction | Path | Where |
|---|---|---|
| reads | artifacts/training_set.parquet (`C.TRAINING_SET`) | `run` line 223 |
| reads | artifacts/devices.parquet (`C.DEVICES`) | `export_predictions` line 153 |
| reads | outputs/tuning/2_predictor_results.json | `runner_up` line 138 |
| reads | artifacts/text_model.joblib (`C.TEXT_MODEL`, only its `metrics`) | `run` line 253 |
| writes | artifacts/eval/w37_predictions.parquet (name from the last week; `C.EVAL`) | `export_predictions` lines 176-178 |
| writes | artifacts/eval/oof_predictions.parquet | lines 179-186 |
| writes | artifacts/model.joblib (`C.MODEL`, compress=3) | lines 251-252 |
| writes | artifacts/model_card.json (`C.MODEL_CARD`) | lines 267-268 |

**Constants and config used.** `PRIMARY = "hw"` (27), `KS = (10, 25, 50, 100, 200)` (28);
`C.OTHER_TICKETS_AS_NEGATIVES` (True), `C.MODEL_COLS`, `C.FEATURE_COLS`, `C.PROFILE_COLS`, `C.PROFILE` (True),
`C.CALIBRATION` (`platt` / `bootstrap`), `C.PREDICTOR`, `C.LOOKBACK` (21), `C.GAP` (3), `C.MIN_COVERAGE` (14),
`C.LEAD_TIME_GAPS` ([1, 3, 7, 14]), `C.LEAD_TIME_WIDTH` (14), `C.LEVEL_STATS`, `C.TREND_STATS`,
`C.ALERT_CAPACITY` ([("High", 10), ("Elevated", 50)]), `C.KNOWN_PROBLEM`. Hard-coded, not in config: `bins=10`
(line 83), `n=120` ROC points (91), `C.MIN_COVERAGE // 2` lead-time coverage gate (200), `n_days=7`, `n_boot=1000`
(298), `feature_repeats=5` (210), the card's limitation texts (259-266).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers -> callees |
|---|---|---|---|---|
| `target_frame(train, target)` (31-36) | `hw`: all rows, label `label_hw` (D11: other-ticket devices are negatives). If D11 is off: device-health positives + no-ticket controls only. `any`: all rows, label `label_any`. | df -> (df, label name) | none | `run`, many studies |
| `time_split(df)` (39-44) | Test = rows of the latest week among non-feedback rows; train = every other row (feedback rows always train). | df -> (train mask, test mask, sorted weeks) | none | `evaluate`, `export_predictions`, `lead_time`, reports.py, run_audits |
| `fit(x, y, profile=None)` (47-48) | `E.build_predictor(profile).fit`. Uncalibrated. | -> fitted pipeline | trees seeded 42 | everywhere |
| `model_x(df)` (51-53) | `df[C.MODEL_COLS]` as array (135 features + 4 profile codes). | df -> ndarray | none | `evaluate`, `export_predictions`, `run`, studies |
| `calibrated_fit(x, y)` (56-61) | Fits the base model on all given rows, gets 5-fold out-of-fold scores of the same rows (`CAL.inner_oof`), fits the calibrator on those OOF scores, returns calibrated OOF scores for learning tier cut-offs. | -> (`CalibratedModel`, base, calibrated OOF) | 6 model fits | `evaluate`, `export_predictions`, `run`, backtest, feedback_sim |
| `precision_at_k(y, s)` (64-69) | Precision and lift in the top k for k in `KS`. Order: `np.argsort(-s)` (not stable). | -> dict | none | `evaluate`, `lead_time` |
| `tier_report(tiers, y, s)` (72-80) | Applies probability cut-offs to unseen scores; reports precision and count flagged per tier. | -> dict | none | `evaluate`, tuning/final.py |
| `calibration(y, s, bins=10)` (83-88) | 10 equal-width reliability bins: mean score, observed rate, n. | -> list | none | `evaluate`, tuning/calibration.py |
| `curve_points(y, s, n=120)` (91-94) | Up to 120 evenly spaced ROC points. | -> list | none | `evaluate` |
| `evaluate(df, label, log, name)` (97-133) | Future-week validation: split, leak assert, calibrated fit on train weeks, scores the test week, learns tier cut-offs from train OOF, computes AUC, AP, P@k, tiers, reliability (raw and calibrated), calibration metrics, ROC, alert-budget precision, and a levels-only / trends-only ablation. | -> (result dict, (x_te, y_te, raw, s, base)) | logs | `run` |
| `runner_up()` (136-145) | Best other family by `cv_auc` from the predictor study. | -> (name, cfg) or None | file read | `export_predictions` |
| `export_predictions(df, label, raw, prob, log)` (148-188; inner `frame` 159-174) | Writes the test-week predictions and "cross-week" OOF predictions, each with baseline scores (`BL.scores`) and the runner-up family's score. Device ids anonymised by `A.key`. | -> None | writes 2 Parquet files | `run` (hw only) |
| `lead_time(store, df, label, log)` (191-207) | For each gap in 1/3/7/14 days: rebuilds 14-day feature windows ending `gap` days before the reference date, keeps rows with coverage >= 7, fits an uncalibrated model on train weeks, reports test AUC and P@25. | -> list | 4 fits | `run` (hw only) |
| `importances(model, x_test, y_test, feature_repeats=5)` (210-218) | Permutation importance (AUC drop) of the train-weeks model on the test week, per feature (top 25) and per metric with CI. | -> 3 dicts | randomness inside `importance.py` | `run` |
| `run(store, log=print)` (221-270) | For `hw` and `any`: `evaluate`; for `hw` also lead time + export; then retrains with `calibrated_fit` on ALL rows of the target frame and learns production cut-offs on all non-feedback rows; permutation importance; saves bundle and card. | -> card dict | writes model.joblib, model_card.json, eval files | run_pipeline.py |
| `load()` (273-274), `load_card()` (277-279) | Read the bundle / card. | -> dict | file read | predict, triage, shapley, monitoring, model_card |
| `capacity_tiers(risk, known)` (282-295) | Product tiers = alert budgets (P2 + P4). See excerpt. | -> (tier array, edge risk) | none | predict.py:149, monitoring.py:91 |
| `budget_precision(y, s, n_days=7, n_boot=1000, other=None)` (298-310) | Precision / recall / true alerts per day of each budget on the unseen week, at sample scale and at fleet scale (negatives down-weighted by `fleet_rows`), 95% bootstrap CI. | -> dict | bootstrap (seed inside evaluation.py) | `evaluate` |

**Split, leak guard, calibration fit (verbatim).**

```python
# orion_ew/model.py:time_split, calibrated_fit (lines 39-61)
def time_split(df):
    # Engineer feedback always trains; the held-out week is chosen from historical tickets only.
    hist = (df["source"] != "feedback").values
    weeks = sorted(df.loc[hist, "week"].unique())
    test = (df["week"] == weeks[-1]).values & hist
    return ~test, test, weeks
...
def calibrated_fit(x, y):
    """(calibrated model, raw model, calibrated out-of-fold scores of the training rows for learning cut-offs)."""
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    cm = CAL.CalibratedModel(C.CALIBRATION["method"], base, oof, y, folds)
    return cm, base, cm.calibrated_oof(oof, folds)
```

```python
# orion_ew/model.py:evaluate (lines 97-108)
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

So the calibrator is fitted only on 5-fold out-of-fold scores of the training weeks (W35, W36 in the current card);
the test week (W37) reaches neither the model, the calibrator nor the cut-off learning. The 4th argument `s` of
`CAL.cutoffs` is the test-week score vector (its use is covered under orion_ew/calibration.py).

**Retraining on all labelled weeks (verbatim).**

```python
# orion_ew/model.py:run (lines 229-249)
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
        ...
        card["targets"][target] = res
        models[target] = final
```

The "any ticket" model uses the same pipeline, features and calibration; only the label changes (`label_any`). It is
saved as `models["any"]` and read by orion_ew/predict.py:106 (`risk_any`). Reported metrics are those of the
W35+W36 -> W37 model; the deployed model is a different fit (all three weeks), so its own performance on W37 is not
measured (by design).

**Alert budgets / capacity tiers / known problem (verbatim).**

```python
# orion_ew/model.py:capacity_tiers (lines 282-295)
def capacity_tiers(risk, known):
    ...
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

Budgets are cumulative: the top 10 new devices are High, ranks 11-50 Elevated. Ties keep input order (stable sort).
A device with an open or recent ticket is "Known problem" if its risk is at least the 50th new device's risk.

```python
# orion_ew/model.py:budget_precision (lines 298-306)
def budget_precision(y, s, n_days=7, n_boot=1000, other=None):
    """Precision and recall of each alert budget on the unseen week: sample and fleet scale (95% bootstrap CI)."""
    from . import evaluation as EV
    from .reports import fleet_rows
    _, nf, _ = fleet_rows(y, other)
    out = {name: {"alerts_per_day": n} for name, n in C.ALERT_CAPACITY}
    for scale, frac in (("sample", None), ("fleet", nf)):
        cap = EV.precision_at_capacity(y, s, n_days, [n for _, n in C.ALERT_CAPACITY], neg_fraction=frac,
                                       n_boot=n_boot)
```

Current card values (artifacts/model_card.json, `targets.hw`, generated 2026-10-10T13:54:06): train weeks
2026-W35, 2026-W36; test week 2026-W37; n_train 8522, n_test 4197, pos_train 615, pos_test 334; AUC
0.7137203718372211; average precision 0.2632630755647633; `budget_tiers.High.sample.precision` 0.6,
`budget_tiers.High.fleet.precision` 0.12630783833790127; `budget_tiers.Elevated.sample.precision`
0.25142857142857145, `.fleet.precision` 0.056945227569073754; ablation "Levels only" 0.6778643076260112, "Trends only"
0.6332494214263681; `targets.any.auc` 0.8221744665328296. `data`: 12719 rows (12719 distinct hosts in
training_set.parquet, so one row per device), 4482 with a ticket, 949 device-health, 0 feedback rows. Card
`params.clf__n_estimators` = 2000.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/model.py:251 | The bundle stores `"feature_cols": C.FEATURE_COLS` (135 columns) but the models expect `C.MODEL_COLS` (139, with the 4 profile codes). No reader uses this key today (grep), but it is wrong metadata for any future consumer. |
| 2 | Medium | orion_ew/model.py:179-186 | "oof_predictions" for week w trains on the other non-test week only (`hist & ~te & week != w`): W35 is predicted by a W36-only model, W36 by a W35-only model. One of the two folds runs backward in time. outputs/thesis/results/stability.csv lists the fold "2026-W36 -> 2026-W35". Studies that treat these rows as "unseen future" evidence (e.g. pooled subgroup AUCs in reports.py) overstate the time-split guarantee. |
| 3 | Medium | orion_ew/model.py:42-44, 99-100 | Feedback rows of the TEST week are put in the training set (`~test`). The assert only checks historical rows. Today there are 0 feedback rows, so no effect; with real feedback, a test-week device could train its own score. Also `export_predictions` (line 181) drops feedback rows, so OOF and test-week training sets follow different rules. |
| 4 | Medium | orion_ew/model.py:169-171 | Runner-up scores: params from the study (tuned with `profile=False`, untuned tree count) are rebuilt with `profile=C.PROFILE` (True) and no 2000-tree override, uncalibrated. The comparison is not with the configuration that the study ranked. |
| 5 | Low | orion_ew/model.py:191-207 | Lead-time windows are 14 days with coverage >= 7 (`MIN_COVERAGE // 2`), while the main model uses 21 days and coverage >= 14. Each gap also keeps a different subset of rows (`ok`), so AUCs per gap are not on the same devices. The 1-day / 3-day numbers are not the production setting. |
| 6 | Low | orion_ew/model.py:262 | Limitation "About 3 weeks of telemetry" is stale: telemetry spans 27 Jul - 13 Sep (config.py `LABEL_END`, T10 comment); there are 3 LABELLED weeks (W35-W37). |
| 7 | Low | orion_ew/model.py:251, 263-264 | Limitation says risk is calibrated to the training mix; true, but production tiers in `prod_tiers` are probability cut-offs while the product uses alert budgets (`capacity_tiers`); both are saved, which can confuse readers of `bundle["tiers"]`. |
| 8 | Low | orion_ew/model.py:65 | `precision_at_k` uses `np.argsort(-s)` (quicksort, unstable) while `capacity_tiers` uses `kind="stable"` and evaluation.py has its own tie-break. Tied scores can give slightly different top-k sets in different reports. |
| 9 | Low | orion_ew/model.py:142-144 | `runner_up` may pick "Baseline (most frequent)" or an optional family; `ranked[0]` raises `IndexError` if the study has only one family. |
| 10 | Low | orion_ew/model.py:123-129 | Ablation models use `profile=False` and are uncalibrated while "All features" is the calibrated, profile model: the gap mixes "features removed" with "profile removed". |
| 11 | Low | orion_ew/model.py:255 | Card says `devices_in_training: len(train)`; correct only because training_set.parquet has one row per host (checked: 12719 rows = 12719 hosts). |
| 12 | Low | orion_ew/model.py:237 | Every `calibrated_fit` is 6 fits of 2000 trees; `run` does it 2 targets x (evaluate + final) plus 2 per OOF week in export, plus ablation and lead-time fits (all 2000 trees). Slow, not wrong. |

**Could not verify:**
- That artifacts/model_card.json was written by the current model.py (card time 2026-10-10T13:54:06; file
  modified 2026-10-10, time of day not compared).
- How `CAL.cutoffs` uses its 4th argument `s` (see calibration.py section).

### orion_ew/calibration.py

**Header.** 250 lines, last modified 2026-10-05. Calibrators (raw score -> probability), the inner 5-fold
out-of-fold scheme they are fitted on, calibration metrics, and the probability tier cut-off rules. Shared by the
pipeline and tuning study 8.

**Where it fits.** Used inside the "model" step via orion_ew/model.py (`inner_oof`, `CalibratedModel`, `cutoffs`,
`cal_metrics`, `NAMES`, `CUTOFF_METHODS`). Also imported by orion_ew/backtest.py (`cutoffs`), orion_ew/model_card.py
(via `M.CAL.NAMES`), orion_ew/tuning/{calibration, final, significance}.py, scripts/run_audits.py (reads
`m.cal.m.coef_`). Calls only scikit-learn and numpy.

**Reads / writes.** No files.

**Constants and config used.** `EPS = 1e-6` (17), `INNER_FOLDS = 5` (18), `C.RANDOM_STATE` (42),
`C.TIER_PRECISION` ([Critical 0.80, High 0.60, Elevated 0.40]). Hard-coded, not in config: Platt / cal-metric
`LogisticRegression(C=1e6, max_iter=1000)` (42, 160), histogram 10 bins (86), Wilson `z=1.2816` (one-sided 90%,
168), `min_n=10` (174, 184), bootstrap 200 resamples and ">= 100 successes" (220, 225), `threshold_spread n=200`
(238). Production choice (artifacts/tuned_params.json): `method="platt"`, `tiers="bootstrap"`; outputs/tuning/
8_calibration_summary.txt line 40: "DECISION: Platt (sigmoid on score) - dev Brier 0.0652 (per week 0.0683 / 0.0622)
vs raw 0.0930".

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `_logit(p)` (21-23) | Clipped log-odds. | array -> array | none | `LogitScaling`, `cal_metrics` |
| `Identity` (27-34) | No calibration. | | | `POST_HOC["none"]` |
| `_LR` (37-46) | Base for logistic calibrators: near-unregularised LR (`C=1e6`) on a feature map `_x(s)`. | `fit(s, y)`, `transform(s)` | none | Platt, LogitScaling, Beta |
| `Platt(_LR)` (49-53) | LR on the raw score itself (`s` as one column). Production method. | | | `CalibratedModel` |
| `LogitScaling(_LR)` (56-60) | LR on logit(s). | | | study 8 |
| `Beta(_LR)` (63-68) | LR on [log s, -log(1-s)] (beta calibration, no constraint on coefficient signs). | | | study 8 |
| `Isotonic` (71-79) | `IsotonicRegression(out_of_bounds="clip", 0..1)`. | | | study 8 |
| `HistBinning` (82-96) | 10 equal-mass bins; each bin rate smoothed with one pseudo-count at the overall rate. | | | study 8 |
| `POST_HOC`, `ENSEMBLE`, `NAMES`, `WHY`, `SIMPLICITY` (99-107) | Registries; `SIMPLICITY` is the tie-break order of study 8. | | | model.py, model_card.py, tuning |
| `inner_oof(x, y, fit)` (110-117) | 5-fold `StratifiedKFold(shuffle=True, random_state=42)` out-of-fold scores of the training rows; keeps the fold models and their held-out indices. | -> (oof, [(model, idx)]) | 5 fits | model.py `calibrated_fit`, tuning |
| `CalibratedModel(method, base, oof, y, fold_models)` (120-147) | Post-hoc: calibrator fitted on `(oof, y)` and applied to the full `base` model. Ensemble: each fold model gets its own calibrator fitted on its held-out fold; scores are averaged. `predict_proba` returns two columns so it is a drop-in for sklearn models. `calibrated_oof` gives training-row scores on the calibrated scale for cut-off learning. | | none | model.py, tuning, predict.py (via bundle) |
| `ece(y, p, bins=10, strategy="uniform")` (151-156) | Expected calibration error, equal-width or equal-mass bins. | -> float | none | `cal_metrics` |
| `cal_metrics(y, p)` (159-165) | Brier, log-loss, ECE (both), calibration slope / intercept (LR of y on logit p), mean prediction, observed rate, AUC. | -> dict | none | model.py, tuning |
| `_wilson_low(k, n, z=1.2816)` (168-171) | One-sided 90% Wilson lower bound of precision. | | none | `_cumulative` |
| `_cumulative(y, s, target, lower=False, min_n=10)` (174-181) | Sort by score; largest top set (>= 10 rows) whose cumulative precision (or its Wilson lower bound) reaches the target; returns (score at that rank, precision). | -> (thr, prec) or (None, None) | none | `cutoffs`, `threshold_spread` |
| `_expected(p, target, min_n=10)` (184-189) | Label-free: lowest cut-off where the mean calibrated probability of the flagged set reaches the target. | | none | `cutoffs("expected")` |
| `CUTOFF_METHODS` (192-206) | Names and reasons of 5 rules. | | | model.py, tuning |
| `cutoffs(method, y_learn, s_learn, s_apply=None)` (209-235) | Per tier in `C.TIER_PRECISION`, threshold + "validated" precision by the chosen rule. `s_apply` is used ONLY by `expected`. | -> dict | bootstrap RNG seeded 42 | model.py, backtest.py, tuning |
| `threshold_spread(y, s, n=200)` (238-250) | Bootstrap SD of the cumulative cut-off per tier and the share of resamples where the tier exists. | -> dict | RNG seeded 42 | tuning/calibration.py |

**What the production calibrator is fitted on (verbatim).**

```python
# orion_ew/calibration.py:inner_oof, CalibratedModel.__init__/score (lines 110-134)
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

With `method="platt"`: a 2-parameter logistic map `p = sigmoid(a * s + b)` is fitted on the 5-fold OOF raw scores of
the rows passed to `calibrated_fit` (training weeks in `evaluate`; all labelled weeks for the deployed model), then
applied to the full-data base model's raw score.

**Bootstrap cut-offs (production tier rule, verbatim).**

```python
# orion_ew/calibration.py:cutoffs (lines 209-235)
def cutoffs(method, y_learn, s_learn, s_apply=None):
    """{tier: {threshold, validated_precision, target_precision}}. s_apply is used only by 'expected'."""
    out = {}
    for name, target in C.TIER_PRECISION:
        if method == "cumulative":
            thr, val = _cumulative(y_learn, s_learn, target)
        elif method == "wilson":
            thr, val = _cumulative(y_learn, s_learn, target, lower=True)
        elif method == "bootstrap":
            rng = np.random.default_rng(C.RANDOM_STATE)
            ts = []
            for _ in range(200):
                i = rng.integers(0, len(y_learn), len(y_learn))
                t, _ = _cumulative(y_learn[i], s_learn[i], target)
                if t is not None:
                    ts.append(t)
            thr = float(np.median(ts)) if len(ts) >= 100 else None
            val = float(y_learn[s_learn >= thr].mean()) if thr is not None and (s_learn >= thr).any() else None
        elif method == "probability":
            thr = target
            val = float(y_learn[s_learn >= thr].mean()) if (s_learn >= thr).any() else None
        elif method == "expected":
            thr, val = _expected(s_learn if s_apply is None else s_apply, target)
        else:
            raise ValueError(method)
        out[name] = {"threshold": thr, "validated_precision": val, "target_precision": target}
    return out
```

Bootstrap: 200 plain (not stratified) row resamples with replacement, seed 42, re-created per tier (so all tiers use
the same 200 resamples). Answer to model.py's open point: with `tiers="bootstrap"` the test-week scores `s` passed
by `model.evaluate` are ignored, so there is no leak. These probability tiers feed the thesis tier tables and
`bundle["tiers"]`; the product tiers are alert budgets (`model.capacity_tiers`). Current production tiers
(artifacts/model_card.json `targets.hw.production_tiers`): Critical threshold null; High threshold
0.5996965213099102, validated_precision 0.5833333333333334; Elevated threshold 0.22934656416153362,
validated_precision 0.4032697547683924.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/calibration.py:226, 229 | `validated_precision` for `bootstrap` (and `probability`) is measured on the SAME OOF rows the cut-off was learned on: in-sample, not validated. In the card High shows 0.5833333333333334 < target 0.6, because the median threshold is not the one that hits the target on the full sample. The label "validated" is misleading. |
| 2 | Medium | orion_ew/calibration.py:123-130 | Post-hoc calibrator is fitted on OOF scores from 80%-data fold models but applied to the 100%-data base model, whose scores are a bit more extreme. Standard practice, but a small systematic mismatch; not measured on the deployed model (it has no held-out week). |
| 3 | Low | orion_ew/calibration.py:175 | `np.argsort(-s)` is not stable; with tied scores the chosen threshold row is arbitrary, and applying `s >= thr` later includes all ties, so realised precision can differ from `val`. |
| 4 | Low | orion_ew/calibration.py:1-7 | Docstring promises tiers whose precision "holds on new weeks"; config.py lines 116-122 say probability tiers are thesis-only and product tiers are alert budgets. Docstring is stale for the product. |
| 5 | Low | orion_ew/calibration.py:49-53 | "Platt" fits a sigmoid on the probability score, not on a margin / log-odds (that is `LogitScaling`). Naming is fine for the thesis but differs from the textbook definition. |
| 6 | Low | orion_ew/calibration.py:63-68 | Beta calibration without the usual non-negative coefficient constraint can become non-monotone; scripts/run_audits.py:130 checks monotonicity only for the deployed calibrator. |
| 7 | Low | orion_ew/calibration.py:160 | `cal_metrics` slope uses `_logit(p)`; with `Identity` on a constant score it would fail (degenerate LR). Not reachable in production. |
| 8 | Low | orion_ew/calibration.py:220, 225, 238 | Bootstrap size 200 and the 100-success rule are hard-coded, not in config; the CUTOFF_METHODS label repeats "200" as text. |

**Could not verify:**
- The fitted Platt coefficients of the deployed model (not printed; would need loading artifacts/model.joblib).
- How many of the 200 resamples reached 0.80 for Critical. From the code, `threshold: null` under `bootstrap`
  means fewer than 100 did (line 225); the exact count is not stored.

### orion_ew/baselines.py

**Header.** 31 lines, last modified 2026-10-10. The simple baselines the predictor must beat (THESIS_GAPS T14):
random, three single-metric rules, a logistic regression on the same telemetry features, and a smoothed
hardware-model ticket rate. Each is fitted on training rows only.

**Where it fits.** Evaluation support. `scores` is called by orion_ew/model.py:`export_predictions` (line 167, test
week and leave-one-week-out frames), orion_ew/backtest.py:155, orion_ew/beyond_type.py:64,
orion_ew/frozen_eval.py:87 and 90, orion_ew/linkability.py:55, orion_ew/tuning/profile.py:54; `SMOOTH` is reused by
orion_ew/outcomes.py:55. Calls scikit-learn only.

**Reads / writes.** No files. The hardware model per row is passed in by the caller (model.py maps
`host -> devices.parquet["model"]`, lines 161 and 167).

**Constants and config used.**

| Name (line) | Value | Note |
|---|---|---|
| `RULES` (13-14) | `disk_pct_last` (+1), `perf_score_last` (-1), `crash_count_last` (+1) | last-day value, signed so higher = riskier |
| `SMOOTH` (15) | 20 | m-estimate weight; hard-coded here, not in config |
| `C.RANDOM_STATE` | 42 | random baseline seed |
| `C.FEATURE_COLS` | 135 telemetry features | logistic baseline; no profile columns |
| hard-coded | `LogisticRegression(max_iter=3000, class_weight="balanced")` (24) | |

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `scores(train, test, y_train, hw_train, hw_test)` (18-31) | Returns a dict of test-row scores: `base_random` (uniform, seed 42), `base_disk_pct`, `base_low_perf_score`, `base_app_crashes` (missing values filled with the training median), `base_logreg` (median impute -> scale -> balanced LR on `FEATURE_COLS`), `base_hw_model_rate` (smoothed positive rate of the device's hardware model in the training rows; unknown model -> overall training rate). | -> `{name: ndarray}` | none (RNG seeded) | see above |

**Hardware-model ticket rate (verbatim).**

```python
# orion_ew/baselines.py:scores (lines 18-31)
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

Which data and dates: the rows the caller passes as `train`. In model.py:`export_predictions` that is the training
weeks (2026-W35 + 2026-W36) for the W37 test frame, and the other non-test week for each cross-week frame (W36
for W35, W35 for W36; W37 is never used). Labels are those of the caller's target (`label_hw` for the primary
model). Formula:
rate(model) = (positives + 20 x prior) / (rows + 20), prior = training positive rate. The hardware model itself
comes from devices.parquet, which is one static attribute per device (no date).

Result (outputs/thesis/results/rq1_model_vs_baselines.csv lines 2-3): Model (Extra Trees) ROC AUC
0.7137203718372211; Hardware-model ticket rate ROC AUC 0.7097532865927476, DeLong p vs model 0.7372932538864314;
P@25 both 0.76. Logistic regression on the same 135 features: 0.5869743815501278 (line 5).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/baselines.py:28-30; results csv line 3 | The hardware-model baseline is almost as good as the model (DeLong p 0.737), and the model itself contains the same information (`profile_model`, target-encoded). Not a code bug, but the main thesis finding this file produces; telemetry adds little over device type on W37. |
| 2 | Low | orion_ew/baselines.py:28 | `groupby("m")` drops rows with a missing hardware model (pandas default `dropna=True`); they count in `prior` but not in any group. Behaviour is reasonable but undocumented. |
| 3 | Low | orion_ew/baselines.py:15 | `SMOOTH = 20` is not tuned and not in config; orion_ew/outcomes.py:55 re-implements the same formula instead of calling a shared function (duplicated logic). |
| 4 | Low | orion_ew/baselines.py:20 | `base_random` uses the same seed for every call, so all folds get the same random vector prefix. Harmless for a random baseline. |
| 5 | Low | orion_ew/baselines.py:13-14 | Rules use the last-day value only (`*_last`); "disk used %" is a level rule, so it ignores trend. Matches the docstring. |
| 6 | Low | orion_ew/baselines.py:24-26 | The LR baseline does not get the profile columns, while the model does; the comparison "same 135 features" (results line 5) is fair for telemetry, not for the full model input. |

**Could not verify:**
- How many test-week devices have a hardware model unseen in training (they get the prior); not computed.

### orion_ew/evaluation.py

**Header.** 814 lines, last modified 2026-10-11. Stand-alone metrics library for the thesis (THESIS_GAPS T12):
confidence intervals, DeLong, ranking and fleet-weighted precision, alert-capacity precision, tiers, calibration,
model comparison, group recall, label agreement, top-k, McNemar, retrieval metrics, drift (PSI), a markdown
writer, plus a CLI (`report`, `demo`). Pure functions on arrays; no package files are read except `RANDOM_STATE`.

**Where it fits.** Analysis layer used by almost every study and report. Imported by 27 modules (grep):
orion_ew/{ablation, backtest, beyond_type, duplicates, error_analysis, feedback_sim, fleet_new_weeks, frozen_eval,
importance, issue_type, kg_eval, kg_examples, kg_impact, kg_stats, linkability, log_anomaly, log_fusion,
log_lstm_grid, logs, metric_anomaly, model_card, monitoring, outcomes, reports, retrieval_eval, root_cause_eval,
shapley, text_eval, vectordb}.py, orion_ew/model.py (`precision_at_capacity`, lazily), scripts/misrouted_review.py,
experiments/d10_d11_study.py. Call counts across orion_ew, scripts, experiments (grep `EV.<name>`): `_md` 118,
`wilson_ci` 23, `auc_with_ci` 16, `pr_auc_with_ci` 9, `delong_test` 6, `precision_at_capacity` 5, `mcnemar_test` 4;
`_desc_order` is also used by orion_ew/outcomes.py:77 and `_fast_delong` by orion_ew/ablation.py:44. Not called from
outside this file: `bootstrap_ci` (internal), `lead_time_table`, `weekday_leak_check`, `agreement_report`,
`per_class_report`, `run_report`, `run_demo`, `_synthetic`, `main` (CLI / demo only).

**Reads / writes.** Library functions: none. CLI `report` reads the `--pred` file and writes `<out>/report.md`,
`precision_at_k.csv`, `fleet_precision.csv`, `capacity.csv`, `reliability.csv`, `tiers.csv`,
`model_vs_baselines.csv`, `recall_by_issue_type.csv` (default `<out>` = `thesis_report`, relative to the working
directory). `demo` writes to `thesis_report_demo/`.

**Constants and config used.** `SEED` = `config.RANDOM_STATE` (42; fallback literal 42 when run stand-alone,
lines 62-65). `DEFAULT_KS = (10, 25, 50, 100, 200)` (67, same as model.py `KS`). `DEFAULT_TIERS = {"Critical": 0.80,
"High": 0.60, "Elevated": 0.40}` (68) duplicates `config.TIER_PRECISION`. Hard-coded: bootstrap `n_boot=2000`
default (most functions), `1000` in `compare_scores`/`lead_time_table`/`weekday_leak_check`, 95% level
(`alpha=0.05`, 1.96 in DeLong CI lines 167-168), PSI thresholds 0.1 / 0.25 (626), PSI `eps=1e-4`, synthetic sizes
540 / 11,401.

**Functions.**

| Name (lines) | What it does | In -> out | Randomness / side effects | Callers |
|---|---|---|---|---|
| `_as_arrays(y, s=None)` (75-84) | Casts to int / float arrays; raises on length mismatch or NaN scores. | | none | most functions |
| `_class_weights(y, neg_fraction, pos_fraction=1.0)` (87-99) | Fleet weights: positive = 1/pos_fraction, negative = 1/neg_fraction (scalar or per row). None -> all ones. | -> ndarray | none | fleet functions |
| `effective_neg_fraction(y, neg_fraction)` (102-106) | One fraction for all negatives = sampled negatives / fleet devices they stand for (harmonic-style). | -> float | none | reports.py:112 |
| `wilson_ci(k, n, alpha=0.05)` (113-123) | Two-sided Wilson score interval; NaN for n = 0; rounded to 12 decimals. | -> (lo, hi) | none | 23 call sites |
| `bootstrap_ci(metric, y, s, n_boot=2000, alpha=0.05, stratified=True, seed=SEED, weights=None)` (126-157) | Percentile bootstrap; stratified keeps positive and negative counts fixed; optional sample weights follow the rows. Non-stratified skips one-class resamples. | -> dict | RNG seed 42 | `auc_with_ci`, `pr_auc_with_ci` |
| `auc_with_ci(y, s, n_boot=2000, seed=SEED)` (160-170) | ROC AUC + stratified bootstrap CI + DeLong SE and normal CI (clipped to 0..1). | -> dict | seed 42 | 16 sites |
| `pr_auc_with_ci(y, s, n_boot=2000, seed=SEED, neg_fraction=None)` (173-188) | Average precision + CI; with `neg_fraction` also the fleet-weighted AP, its CI and the fleet base rate. | -> dict | seed 42 | 9 sites |
| `_fast_delong(scores_2d, y)` (195-217) | Sun & Xu (2014) fast DeLong: AUCs and their covariance via mid-ranks. | -> (aucs, cov) | none | `auc_with_ci`, `delong_test`, ablation.py |
| `delong_test(y, s1, s2)` (220-233) | Two-sided z-test of correlated AUCs on the same rows. | -> dict | none | `compare_scores`, 6 sites |
| `paired_bootstrap(metric, y, s1, s2, n_boot=2000, seed=SEED)` (236-250) | Stratified paired bootstrap of a metric difference; p = 2 x min(share <= 0, share >= 0). | -> dict | seed 42 | 3 sites |
| `_desc_order(s, seed=SEED)` (257-261) | Descending order with ties broken by a seeded random key (never row order). | -> idx | seed 42 | ranking functions, outcomes.py |
| `precision_at_k(y, s, ks=DEFAULT_KS)` (264-278) | P@k with Wilson CI, recall@k, lift@k; k > n collapses to n once. | -> DataFrame | none | reports.py:85 |
| `prior_shift_adjust(p, neg_fraction, pos_fraction=1.0)` (281-290) | Case-control -> fleet probability via odds x neg_fraction / pos_fraction. Ranking unchanged. | -> ndarray | none | reports.py:112, `run_report` |
| `fleet_adjusted_precision(y, s, neg_fraction, ks, thresholds=None, pos_fraction=1.0)` (293-323) | Weighted walk down the ranking until k fleet devices; also precision above score thresholds, sample vs fleet. | -> DataFrame | none | reports.py:109 |
| `_capacity_precision(y, s, w, budgets)` (326-330) | Weighted precision and weighted TP at each alert budget. | -> (prec, tp) | none | `precision_at_capacity` |
| `precision_at_capacity(y, s, n_days, alerts_per_day=(5,10,20,50), neg_fraction=None, n_boot=0, seed=SEED)` (333-357) | Precision, recall, true alerts per day when the team works N alerts a day for `n_days`; fleet-weighted if `neg_fraction`; optional stratified bootstrap CI. | -> DataFrame | seed 42 | model.py:305, reports.py, backtest, others |
| `tier_report(y, p, tiers=DEFAULT_TIERS, n_days=7, neg_fraction=None)` (360-385) | Disjoint probability bands; per band devices, precision + Wilson CI, recall, alerts/day, `keeps_promise` = Wilson low >= cut; fleet precision / volume if weighted. | -> DataFrame | none | reports.py:88 |
| `calibration_report(y, p, n_bins=10, strategy="quantile")` (392-415) | Brier, log loss, ECE, MCE, reliability table (equal-mass bins by default). | -> (dict, DataFrame) | none | 3 sites |
| `compare_scores(y, scores, reference=None, k=25, n_boot=1000, seed=SEED)` (422-440) | One table: AUC + CI, AP + CI, P@k, DeLong p vs reference (default best AUC). | -> DataFrame | seed 42 | reports.py:90, `run_report` |
| `recall_by_group(y, s, groups, top_k=None, threshold=None)` (443-465) | Per positive group: recall at the operating point and AUC of that group vs all negatives (n >= 5). | -> DataFrame | none | 1 site |
| `lead_time_table(df, lead_col, y_col, score_col, n_boot=1000)` (468-480) | AUC / AP with CIs per lead time. | -> DataFrame | seed 42 | demo only |
| `weekday_leak_check(y, ref_dates, n_splits=5, seed=SEED)` (483-503) | Cross-fitted LR on one-hot reference weekday; AUC CI above 0.5 = weekday leak. | -> (dict, DataFrame) | seed 42 | `run_report` only |
| `agreement_report(labels_a, labels_b)` (510-519) | Accuracy, Cohen's kappa, confusion matrix. | | none | demo only |
| `per_class_report(y_true, y_pred)` (522-530) | Per-class P/R/F1, macro / weighted F1. | | none | demo only |
| `topk_accuracy(y_true, proba, classes, ks=(1,3))` (533-545) | Top-k accuracy with Wilson CI. | -> (dict, hits) | none | 3 sites |
| `frequency_baseline_topk(y_true, train_labels, ks=(1,3))` (548-554) | Always guess the most frequent TRAINING classes. | | none | 1 site |
| `mcnemar_test(correct_a, correct_b)` (557-568) | Exact binomial McNemar on discordant pairs. | -> dict | none | 4 sites |
| `retrieval_metrics(relevance, ks=(1,3,5))` (571-597) | MRR, hit@k, precision@k, nDCG@k. | -> dict | none | 2 sites |
| `psi(expected, actual, n_bins=10, eps=1e-4)` (604-617) | Population Stability Index, bins from reference quantiles; 0.0 if fewer than 3 edges. | -> float | none | 1 site |
| `psi_table(df_ref, df_new, features=None)` (620-628) | PSI per shared numeric feature, labelled stable / moderate / shifted. | -> DataFrame | none | monitoring.py:112 |
| `_read(path)` (635-638) | Parquet or CSV. | | file read | `main` |
| `_md(df, index=True, floatfmt=".3f", **kw)` (641-656) | Markdown table via `tabulate`, else a built-in writer. | -> str | none | 118 sites |
| `_fmt(d)` (659-661) | `k = v` string. | | none | `run_report`, demo |
| `run_report(df, out_dir, neg_fraction, n_days, n_boot=2000)` (664-725) | CLI report from a predictions file: AUC, AP, P@k, fleet precision, capacity, calibration, tiers, prior shift, comparisons, recall by issue type, weekday check. | -> str | writes files | `main`, demo |
| `_synthetic(seed=7)` (732-751) | Fake week: 540 positives, 11,401 negatives. | -> DataFrame | seed 7 | `run_demo` |
| `run_demo(out_dir)` (754-791) | Runs everything on synthetic data. | | prints, writes | `main` |
| `main(argv=None)` (794-810) | argparse CLI; `__main__` guard at 813-814. | | | `__main__` |

**Bootstrap (verbatim).**

```python
# orion_ew/evaluation.py:bootstrap_ci (lines 126-155)
def bootstrap_ci(metric: Callable, y, s, n_boot: int = 2000, alpha: float = 0.05,
                 stratified: bool = True, seed: int = SEED, weights=None):
    ...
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
```

Resamples: 2000 by default (`compare_scores` defaults to 1000, but reports.py:`rq1_core` passes `n_boot=2000`;
outputs/thesis/results/rq1_core.json `roc_auc.n_boot` = 2000),
stratified by class, percentile CI, seed 42. Rows are resampled independently (no clustering by week or device
group).

**DeLong (verbatim).**

```python
# orion_ew/evaluation.py:_fast_delong, delong_test (lines 212-231)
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
```

**Wilson (verbatim).**

```python
# orion_ew/evaluation.py:wilson_ci (lines 113-123)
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

(A second, one-sided 90% Wilson lower bound lives in orion_ew/calibration.py:`_wilson_low`.)

**Fleet weights and prior shift (verbatim).**

```python
# orion_ew/evaluation.py:_class_weights, effective_neg_fraction, prior_shift_adjust (lines 87-106, 281-290)
def _class_weights(y, neg_fraction: Optional[float], pos_fraction: float = 1.0):
    ...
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
...
def prior_shift_adjust(p, neg_fraction: float, pos_fraction: float = 1.0):
    ...
    p = np.clip(np.asarray(p, dtype=float), 1e-12, 1 - 1e-12)
    odds = p / (1 - p) * (neg_fraction / pos_fraction)
    return odds / (1 + odds)
```

Weight of a row = 1 for a positive (every ticket device is in the sample), 1/f for a negative, where f is the
fraction of fleet no-ticket devices that the sampled negatives represent. f can be per row (D11: other-ticket
negatives have f = 1). The value of f per week is computed in orion_ew/reports.py (`fleet_fraction`,
`fleet_rows`; see that section).

**Precision at capacity and tie-break (verbatim).**

```python
# orion_ew/evaluation.py:_desc_order, _capacity_precision, precision_at_capacity (lines 257-261, 326-357)
def _desc_order(s, seed: int = SEED):
    ...
    s = np.asarray(s)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))
...
def _capacity_precision(y, s, w, budgets):
    order = _desc_order(s)
    cw, cpos = np.cumsum(w[order]), np.cumsum((w * y)[order])
    idx = np.minimum(np.searchsorted(cw, budgets, side="left"), len(cw) - 1)
    return cpos[idx] / cw[idx], cpos[idx]
...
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
```

Budget = alerts per day x `n_days` (7 for one week). The walk stops at the first row where the cumulative weight
reaches the budget; that row is counted in full.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/evaluation.py:326-330 | At fleet scale one clean-control row weighs 1/f fleet devices (114 for W37: outputs/thesis/results/capacity.md line 5). The row that crosses the budget is counted in full, so the realised number of alerts can exceed the budget by up to one row weight, and precision moves in large steps. Evidence: outputs/thesis/results/rq1_fleet_precision.csv rows k = 25, 50 and 100 all use the same 22 sample rows and the same fleet precision 0.126308. Model card High fleet CI is [0.07962302928072258, 0.21316445512960655]. |
| 2 | Medium | orion_ew/evaluation.py:257-261 vs orion_ew/model.py:65, 289 | Three tie-break rules in the code base: random seeded (`_desc_order`), unstable quicksort (`model.precision_at_k`, `calibration._cumulative`), and row order (`model.capacity_tiers`, stable). The docstring here warns that row order favours positives; production tiering uses row order. Effect only when scores tie. |
| 3 | Medium | orion_ew/evaluation.py:126-157 | Bootstrap resamples rows independently; rows from the same week, site or hardware model are correlated, so CIs are likely too narrow. Not stated where CIs are reported. |
| 4 | Low | orion_ew/evaluation.py:22-23 | Docstring says `--neg-fraction = 10,000 / (number of Orion devices with no ticket in the period)`. config.py line 137 says per-week reports must use `reports.fleet_fraction()` because each control has one reference week. The CLI guidance is stale. |
| 5 | Low | orion_ew/evaluation.py:733 | `_synthetic` says "shaped like W37: ~12,000 devices, 540 positives"; the real W37 test set has 4197 rows and 334 positives (artifacts/model_card.json). Stale. |
| 6 | Low | orion_ew/evaluation.py:68 | `DEFAULT_TIERS` duplicates `config.TIER_PRECISION`; a change in config would not reach the CLI. |
| 7 | Low | orion_ew/evaluation.py:392-415 vs orion_ew/calibration.py:151-156, orion_ew/model.py:83-88 | Three reliability / ECE implementations with different bin defaults (quantile here, uniform in calibration.py, uniform 10 bins in model.py). Numbers labelled "ECE" can differ between reports. |
| 8 | Low | orion_ew/evaluation.py:449-451 | `recall_by_group(top_k=...)` uses `s >= k-th score`, so ties can flag more than k devices; not `_desc_order`. |
| 9 | Low | orion_ew/evaluation.py:591-592 | nDCG ideal DCG is built from the retrieved list only, not from all relevant items; it is "nDCG within the retrieved set" and reads high. |
| 10 | Low | orion_ew/evaluation.py:230-231 | Zero-variance branch returns p = 0.0 when AUCs differ but variance is ~0; a degenerate but "significant" result. |
| 11 | Low | orion_ew/evaluation.py:612-613 | `psi` silently returns 0.0 ("stable") when the reference has fewer than 3 distinct quantile edges (e.g. a mostly-zero event count). Drift in such features is hidden. |
| 12 | Low | orion_ew/evaluation.py:468-530 | `lead_time_table`, `weekday_leak_check`, `agreement_report`, `per_class_report` are only reached from the CLI / demo (dead code for the pipeline). |

**Could not verify:**
- Whether `tabulate` is installed in the environment that produced the results (affects `_md` formatting only).
- Whether any study calls `bootstrap_ci(stratified=False)`; no call site with that flag was found by grep of
  `EV.bootstrap_ci` (it is only called inside this file).

### orion_ew/reports.py

**Header.** 353 lines, last modified 2026-10-10. Thesis result reports built from the saved prediction exports
(RQ1 core, capacity curve, week-pair stability) plus two reports that retrain (lead time, learning curve). Also owns
the fleet weighting (`fleet_fraction`, `fleet_rows`) used by model.py.

**Where it fits.** Analysis / thesis layer after the "model" step. Called by run_pipeline.py step `card`
(`rq1_core`, line 60; `capacity`, line 62, only if capacity.csv is missing) and by scripts/regenerate_results.py
(lines 28-29: `rq1_core`, `capacity`, `stability`, `lead_time`, `learning_curve`). `fleet_rows` is imported lazily
by orion_ew/model.py:301-302 (`budget_precision`). Comments in orion_ew/backtest.py:67 and
orion_ew/fleet_new_weeks.py:3 say they follow the same weighting. Calls: `evaluation` (many functions), `model`
(`target_frame`, `time_split`, `fit`, `PRIMARY`; lazily), `features` (`TelemetryStore`, `feature_matrix`, `to_day`;
lazily in `lead_time`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | artifacts/eval/w37_predictions.parquet (last of `w*_predictions.parquet` by name), artifacts/eval/oof_predictions.parquet | `load_predictions` (34-36) |
| reads | artifacts/training_set.parquet, artifacts/devices.parquet, artifacts/incidents.parquet | `fleet_fraction` (47-49), `lead_time`, `learning_curve` |
| reads | telemetry store (via `features.TelemetryStore()`) | `lead_time` (261) |
| writes | outputs/thesis/results/rq1_precision_at_k.csv, rq1_reliability_raw.csv, rq1_reliability_platt.csv, rq1_tiers.csv, rq1_model_vs_baselines.csv, rq1_by_issue_type.csv, rq1_subgroups.csv, rq1_fleet_precision.csv, rq1_capacity_fleet.csv, rq1_core.json, rq1_core.md | `rq1_core` |
| writes | outputs/thesis/results/capacity.csv, capacity.md | `capacity` |
| writes | outputs/thesis/results/stability.csv, stability.md | `stability` |
| writes | outputs/thesis/results/lead_time.csv, lead_time.md | `lead_time` |
| writes | outputs/thesis/results/learning_curve.csv, learning_curve_runs.csv, learning_curve.md | `learning_curve` |

**Constants and config used.** `RESULTS = C.THESIS_OUT / "results"` (15), `N_DAYS = 7` (16), `CAPACITY = (5, 10, 20,
50, 100)` (17), `MODEL = "Model (Extra Trees)"` (18, hard-coded label), `NAMES` (19-21, includes the hard-coded
"same 135 features"). Config: `C.FLEET_NO_TICKET_DEVICES` (364,303 = 367,084 - 2,781), `C.FLEET_ORION_DEVICES`,
`C.EVAL`, `C.TRAINING_SET`, `C.DEVICES`, `C.INCIDENTS`, `C.LEAD_TIME_WIDTH` (14), `C.MIN_COVERAGE` (14),
`C.PROFILE`, `C.PROFILE_COLS`, `C.MODEL_COLS`, `C.FEATURE_COLS`, `C.RANDOM_STATE`. `EV.DEFAULT_TIERS`
(0.8 / 0.6 / 0.4). Hard-coded: subgroup minimum 30 positives / 30 negatives (99), subgroup bootstrap 1000 (100),
lead-time gaps 1-14 (256), learning-curve fractions and 5 seeds (299), "still rising" rule
`max(0.005, 2 x sd)` (349).

**Functions.**

| Name (lines) | What it does | In -> out | Randomness / side effects | Callers |
|---|---|---|---|---|
| `_name(col)` (24-27) | Display name for a `base_*` / `alt_*` column. | | none | `rq1_core` |
| `_save(df, name)` (30-31) | CSV to `RESULTS`. | | writes | all reports |
| `load_predictions()` (34-36) | Test-week export (last `w*_predictions.parquet` by name) + OOF export. | -> (test, oof) | reads | `rq1_core`, `capacity`, `stability` |
| `fleet_fraction(n_neg)` (39-56) | Sampling fraction f of one week's clean controls vs the eligible no-ticket fleet. See excerpt. | -> (f, info) | reads 3 Parquet files per call | `fleet_rows` |
| `fleet_rows(y, other=None)` (59-68) | Per-row negative fractions: clean controls get f, other-ticket negatives (D11) get 1. | -> (f, per-row array, info) | via `fleet_fraction` | `rq1_core`, `capacity`, model.py:302 |
| `_other(df)` (71-72) | `other_ticket` column as bool, if present. | | none | `rq1_core`, `capacity` |
| `rq1_core(log=print, n_boot=2000)` (75-195) | RQ1 on the locked week: AUC (raw score), AP (+ fleet), P@k, reliability raw and Platt (quantile bins), probability tiers, comparison with baselines and runner-up (DeLong), recall by issue type, subgroup AUCs on pooled OOF + test, fleet precision, fleet capacity, prior-shift mean. | -> numbers dict | bootstrap seed 42; writes 11 files | run_pipeline.py, regenerate_results.py |
| `capacity(log=print)` (198-227) | T18 capacity curve: precision / recall / true alerts per day for 5-100 alerts a day; sample rows with Wilson CI (count rebuilt as `round(precision x n)`), fleet rows with stratified bootstrap 2000. | -> DataFrame | writes 2 files | run_pipeline.py, regenerate_results.py |
| `stability(log=print, n_boot=2000)` (230-253) | T19: AUC / AP with CIs for the two cross-week OOF folds and the locked week; says whether all CIs share a common point. | -> DataFrame | writes 2 files | regenerate_results.py |
| `lead_time(log=print, gaps=range(1, 15), n_boot=2000)` (256-296) | T21: for each gap 1-14 days, rebuilds 14-day windows, keeps coverage >= 7, retrains (uncalibrated) on train weeks, scores the SAME test devices (those eligible at every gap). | -> DataFrame | 14 fits; writes 2 files | regenerate_results.py |
| `learning_curve(log=print, fracs=(0.25, 0.5, 0.75, 1.0), seeds=5, n_boot=2000)` (299-353) | T26: trains on stratified subsets of the training weeks (seeds 42-46), scores the locked week, for "Full model (telemetry + profile)" and "Telemetry only". | -> DataFrame | `train_test_split(random_state=42+k)`; writes 3 files | regenerate_results.py |

**Fleet weights: the fraction f and the eligible share (verbatim).**

```python
# orion_ew/reports.py:fleet_fraction, fleet_rows (lines 39-68)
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

Formula: eligible share = (clean controls in the training set, all weeks) / (all clean controls in the control
pull); eligible fleet = `FLEET_NO_TICKET_DEVICES` x eligible share; f = (clean controls in the scored week) /
eligible fleet. Weight in evaluation.py = 1/f per clean control, 1 per other-ticket negative, 1 per positive.
W37 values (outputs/thesis/results/rq1_core.json `fleet`): `eligible_share` 0.8449938448912597, `eligible_fleet`
307833.7926754206, `negatives_in_week` 2710, `neg_fraction` 0.008803451942189528, `other_ticket_negatives` 1153;
rq1_core.md line 119: "each control = 114 fleet devices".

**RQ1 core: scores used (verbatim).**

```python
# orion_ew/reports.py:rq1_core (lines 83-92, 108-112)
    auc = EV.auc_with_ci(y, s, n_boot)
    ap = EV.pr_auc_with_ci(y, s, n_boot, neg_fraction=nfw)
    pk = EV.precision_at_k(y, s)
    cal_raw, rel_raw = EV.calibration_report(y, s)
    cal, rel = EV.calibration_report(y, p)
    tiers = EV.tier_report(y, p, n_days=N_DAYS, neg_fraction=nfw)
    others = [c for c in df.columns if c.startswith(("base_", "alt_"))]
    cmp = EV.compare_scores(y, {MODEL: s, **{_name(c): df[c].to_numpy(float) for c in others}},
                            reference=MODEL, n_boot=n_boot)
    by_issue = EV.recall_by_group(y, s, df["issue_type"].where(df["y"] == 1), top_k=int(y.sum()))
...
    if nf:
        fp = EV.fleet_adjusted_precision(y, s, nfw, ks=(10, 25, 50, 100, 200, 500, 1000),
                                         thresholds=[t for t in EV.DEFAULT_TIERS.values()])
        cap = EV.precision_at_capacity(y, s, N_DAYS, alerts_per_day=CAPACITY, neg_fraction=nfw, n_boot=n_boot)
        pf = EV.prior_shift_adjust(p, EV.effective_neg_fraction(y, nfw))
```

`s` = raw Extra Trees score, `p` = Platt probability (both from artifacts/eval/w37_predictions.parquet). Prior-shift
correction uses one effective fraction over all negatives (clean controls at f, other-ticket at 1).

**Lead time with a common test set (verbatim).**

```python
# orion_ew/reports.py:lead_time (lines 265-273)
    mats = {}
    for g in gaps:
        x, cov = F.feature_matrix(store, df["host"].tolist(), [F.to_day(r) - g for r in df["ref_date"]],
                                  C.LEAD_TIME_WIDTH)
        mats[g] = (np.hstack([x, df[C.PROFILE_COLS].to_numpy()]) if C.PROFILE else x, cov >= C.MIN_COVERAGE // 2)
    common = te & np.logical_and.reduce([ok for _, ok in mats.values()])   # same test devices at every gap
    rows = []
    for g, (x, ok) in mats.items():
        s = M.fit(x[tr & ok], y[tr & ok]).predict_proba(x[common])[:, 1]
```

**Results copied from outputs.** rq1_core.json: test "2026-W35+2026-W36 -> 2026-W37", n 4197, positives 334, ROC AUC
0.7137203718372211 (CI 0.6859153941663656-0.7403365027645976, `n_boot` 2000); fleet PR-AUC 0.05397464769462164 vs
fleet base rate 0.001079785154793897; `not_significantly_different`: "Hardware-model ticket rate", "Runner-up:
Random Forest"; pooled out-of-sample AUC 0.6984137485865818. stability.csv: W35 -> W36 0.697672, W36 -> W35
0.688359, W35+W36 -> W37 0.713720 (as printed in the CSV). lead_time.md line 22: "Best ROC-AUC 0.729 at 1 days ahead.
14 of 14 horizons have a CI that reaches it"; line 3: same 4,162 test devices, 333 positives. learning_curve.md
line 16: full model "Gain from 50% to 100%: +0.009; from 75% to 100%: +0.002. Flat at the top".

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/reports.py:109-110 | Fleet "precision at the tier cut-offs" applies the probability cut-offs 0.8 / 0.6 / 0.4 to the RAW score `s`, not to the Platt probability `p`. rq1_fleet_precision.csv: "score >= 0.6" uses 88 sample rows, while rq1_tiers (on `p`) has 1 device at >= 0.6 (rq1_core.json `tiers.High.devices` = 1). Same labels, different scales. |
| 2 | Medium | orion_ew/reports.py:88; orion_ew/model.py:240; orion_ew/model.py:282-295 | Three different "tier" definitions are published: rq1_tiers = fixed probability bands 0.8 / 0.6 / 0.4 on `p`; model card `production_tiers` = bootstrap cut-offs (High 0.5996965213099102, Elevated 0.22934656416153362); product = alert budgets 10 / 50 a day. Readers can mix them up. |
| 3 | Medium | orion_ew/reports.py:95-105 | Subgroup and "pooled out-of-sample" AUCs pool RAW scores from three different models (W36-only, W35-only, W35+W36). Raw scores of different models are not on one scale, and the W36 -> W35 fold predicts the past. The pooled AUC (0.6984137485865818) mixes between-model shifts with discrimination. |
| 4 | Medium | orion_ew/config.py:134-136 via reports.py:45, 52 | `FLEET_TICKET_DEVICES = 2_781` ("= the incident download") while training_set.parquet has 4482 rows with `label_any = 1` (checked). If the incident download has grown, `FLEET_NO_TICKET_DEVICES` is a stale count. Effect on f is small, but the number is out of date. |
| 5 | Low | orion_ew/reports.py:50-52 | The eligible share is measured on the control pool across ALL labelled weeks and applied to each week. It assumes the coverage pass rate is the same for the fleet as for the control pull and constant over weeks. Not tested. |
| 6 | Low | orion_ew/reports.py:47-49 | `fleet_fraction` re-reads three Parquet files on every call (model.py calls it per target in `evaluate`; `rq1_core` and `capacity` once each). Slow, and it creates a hidden model.py -> reports.py dependency. |
| 7 | Low | orion_ew/reports.py:35 | `sorted(glob("w*_predictions.parquet"))[-1]` picks by name: a later export such as `w9_...` or a second week file would silently change the "locked week". Today only w37_predictions.parquet exists (artifacts/eval listing). |
| 8 | Low | orion_ew/backtest.py:67; orion_ew/fleet_new_weeks.py:3 | Fleet weighting is re-implemented in other modules ("as in reports.fleet_fraction") instead of calling it: duplicated logic. fleet_new_weeks.md line 3 uses 37 fleet devices per control for a 27-day cohort, a different f by design. |
| 9 | Low | orion_ew/reports.py:256-273 vs orion_ew/model.py:191-207 | Two lead-time implementations: model card (4 gaps, a different row subset per gap) and this report (14 gaps, common rows). Both use 14-day windows and coverage >= 7, not the production 21 / 14. Model card 1-day AUC 0.7275379347440247 vs lead_time.md 0.729 for the same question. |
| 10 | Low | orion_ew/reports.py:209-213 | Sample Wilson CI rebuilds the hit count as `round(precision x n)` from a float instead of using the count. |
| 11 | Low | orion_ew/reports.py:18, 20 | Labels "Model (Extra Trees)" and "same 135 features" are hard-coded; wrong if the tuned algorithm or `ONSET` changes. |
| 12 | Low | orion_ew/reports.py:159-160, 218-220 | Non-fleet text says the sample is "all ticket devices + 10,000 healthy devices"; with D11 the negatives also include other-ticket devices (1153 in W37). Only shown when fleet counts are missing. |
| 13 | Low | orion_ew/reports.py:244-249 | Stability text says "three pairs" (hard-coded) and treats "all CIs share one point" as "within sampling noise"; this is not a formal test. |

**Could not verify:**
- Why `FLEET_TICKET_DEVICES` (2,781) is lower than the ticket devices in the training set (4482); the SQL behind it
  (scripts/fleet_count.sql) was not run.
- Whether `FLEET_ORION_DEVICES` includes virtual machines; `fleet_fraction` treats excluded VMs in the control pull
  as ineligible (orion_ew/backtest.py:67 comment), which is only consistent if the fleet count includes VMs.

## Part 3 - product: graph, memory, predict, triage, shapley, monitoring, feedback, model card

Settings in force for this part (orion_ew/config.py lines 157-197 with artifacts/tuned_params.json, `generated_at`
2026-10-10T13:51:44). Only the values that these files use are listed.

| Setting | config.py default | Value in production |
|---|---|---|
| `LOOKBACK` / `MIN_COVERAGE` | 30 / 7 days | 21 / 14 days (`window`) |
| `SYMPTOM_PCT` | 90 | 80 (`kg.symptom_pct`) |
| `MIN_PATTERN_SUPPORT` | 30 | 30 (`kg.min_support`, same value) |
| `KG_METHOD` | `"pattern"` | `"cases"` (`kg.method`) |
| `PATTERN_SCORING` | `"lift_log_support"` | `"lift_log_support"` (`kg.scoring`) |
| `KG_K` | 15 | 30 (`kg.k`) |
| `PREDICTOR` | Random Forest 400 | Extra Trees, `n_estimators` forced to `STABLE_TREES` = 2000 |
| `CALIBRATION` | none / cumulative | platt / bootstrap |
| root-cause memory | read by memory.py, not config.py | `mode_b`: `text_classifier`, family "Text Logistic Regression", `C` 10, `class_weight` balanced, `ref_spec.sim` "text"; `mode_c`: `tel_classifier`, family "Random Forest", `min_samples_leaf` 5, `class_weight` balanced, `max_depth` null, `prior_blend` 0.2, `scope` "device", `extra_groups` ["System event log"] |

The `tuned_params.json` file has no `fusion`, `triage` or `monitoring` block; those modules run on code constants.

### orion_ew/graph.py

**Header.** 290 lines (read in full, lines 1-290), last modified 2026-10-10. Pipeline step "graph": turns each
training window into named symptoms, mines symptom patterns (singles and pairs) with ticket lift, builds a NetworkX
knowledge graph, and provides the `Explainer` that names the likely issue and fix for any device.

**Where it fits.** Step `graph` of run_pipeline.py (line 86, `graph.run()`), after `model` and before `memory`.
Imported by orion_ew/predict.py (alert explanations), orion_ew/triage.py, orion_ew/memory.py (lazy, line 125),
orion_ew/kg_eval.py, orion_ew/kg_examples.py, orion_ew/kg_stats.py, orion_ew/metric_anomaly.py,
orion_ew/tuning/kg.py, orion_ew/tuning/significance.py and dashboard/common.py (lines 262-273, cached
`Explainer.load()` and `load_graph()`). Calls `networkx`, `numpy`, `pandas`, `pickle`, `config`, and
`features.load_population` (orion_ew/features.py).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` (`C.TRAINING_SET`) | `run` |
| reads | `artifacts/incidents.parquet` (`C.INCIDENTS`) | `run` |
| reads | `artifacts/devices.parquet` (`C.DEVICES`) | `run` |
| reads | `artifacts/population.json` (`C.POPULATION`, via `F.load_population`) | `run` |
| writes | `artifacts/patterns.parquet` (`C.PATTERNS`) | `run` |
| writes | `artifacts/kg_cases.parquet` (`C.KG_CASES`) | `run` |
| writes | `artifacts/kg_edges.parquet` (`C.KG_EDGES`) | `run` |
| writes | `artifacts/knowledge_graph.pkl` (`C.GRAPH`, pickle) | `run` |
| reads | `artifacts/patterns.parquet`, `artifacts/kg_cases.parquet`, optional `outputs/thesis/results/kg_replication.csv` (`C.KG_REPLICATION`) | `Explainer.load` |
| reads | `artifacts/knowledge_graph.pkl` | `load_graph` |

**Constants and config used.** `C.METRICS`, `C.METRIC_LABELS`, `C.BAD_LOW`, `C.SYMPTOM_PCT` (80),
`C.MIN_PATTERN_SUPPORT` (30), `C.FEATURE_COLS` (135 columns), `C.PATTERN_SCORING`, `C.KG_METHOD` ("cases"),
`C.KG_K` (30). Module constants: `UNKNOWN` (line 24: "None", "Unresolved / other", "Other", "", None),
`CATALOG` (line 39, 30 symptoms = 15 metrics x {level, trend}), `PATTERN_SCORES` (lines 199-203).
Hard-coded, not in config: replication filter `test_support >= 30` (line 225; equals `MIN_PATTERN_SUPPORT` by
value only), `lift_hw > 1.0` candidate filter (line 234), "2x lift" log threshold (line 115), title cut 140 chars
(line 144), 3 examples per pattern (line 109), Wilson `z = 1.96` (line 280).

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `symptom_catalog()` (27-36) | For every core metric makes two symptoms: `<metric>:level` ("X high", or "X low" for `BAD_LOW` metrics) and `<metric>:trend` ("X rising" / "X falling"). | none -> dict id -> {metric, kind, label} | none | module level (`CATALOG`) |
| `symptoms_frame(feat, quantiles, pct=None)` (42-55) | Boolean matrix rows x 30 symptoms. Level uses the window `_mean`; trend uses `_slope` and also needs the right sign. Bad direction is above the `pct`-th quantile of healthy windows (or below the `100-pct`-th for `BAD_LOW`). | feature frame, quantile dict -> bool DataFrame | none | predict, triage, memory, kg_eval, kg_stats, metric_anomaly, tuning/kg, tuning/significance |
| `symptom_lists(sym)` (58-61) | Row-wise tuple of fired symptom ids. | bool frame -> list of tuples | none | same callers |
| `_top(counter)` (64-69) | Most common value after dropping `UNKNOWN`; returns (value, share of known). "Unknown", 0.0 if nothing known. | Counter -> (str, float) | none | `mine_patterns`, `Explainer.vote` |
| `mine_patterns(train, sym_lists, log=print, min_support=None)` (72-117) | Counts devices per single symptom; keeps singles with support >= `min_support`; adds all pairs of frequent singles; for each item set with support >= `min_support` computes device-health and any-ticket rate, lift over the training base rate, most common issue and fix among device-health rows, up to 3 example incident numbers, and a Wilson 95% lower bound. Sorted by `lift_hw`, then `support`. | training frame + symptom lists -> (patterns DataFrame, base_hw) | logs a count line | `run`, kg_eval, kg_stats, tuning/kg, tuning/significance |
| `build_graph(train, sym_lists, inc, devices, patterns)` (120-157) | NetworkX `DiGraph`: symptom nodes; device nodes (+ `IS_MODEL` hardware-model edge); incident nodes for training hosts with `HAD`, `IS_TYPE`, `RESOLVED_BY` edges; `PRECEDED_BY` edges from each ticket window to its symptoms; `INDICATES` edges from single-symptom patterns to their likely issue. | frames -> `nx.DiGraph` | none | `run` |
| `flow_edges(train, sym_lists)` (160-176) | Weighted Symptom -> Issue and Issue -> Resolution counts over device-health rows (`label_hw == 1`) for the flow chart. | -> DataFrame(source, source_type, target, target_type, weight) | none | `run` |
| `run(log=print)` (179-196) | Step entry point: loads training set, incidents, devices, population; builds symptoms with the population quantiles; mines patterns; saves patterns, cases (incident rows only, with symptom list and ticket title), flow edges and the pickled graph. | -> graph | writes 4 artifacts (table above) | run_pipeline.py |
| `PATTERN_SCORES` (199-203) | Three scoring rules for the best pattern: `lift`, `lift_log_support` (lift x log(1+support)), `wilson`. | dict of lambdas | none | `Explainer` |
| `class Explainer` (206-275) | Explains a symptom set: best mined pattern plus likely issue and fix. With `method="cases"` (production) issue and fix come from a vote over the k = 30 most similar past device-health cases (Jaccard). | | | predict, triage, kg_examples, kg_stats, tuning, dashboard |
| `Explainer.__init__(patterns, cases, scoring=None, method=None, k=None)` (213-219) | Stores patterns and cases; resolves defaults from config; precomputes case symptom sets, a device-health mask and a pattern-id lookup. | | none | `load`, studies |
| `Explainer.load(cls, replicated_only=False)` (221-230) | Reads patterns and cases. With `replicated_only` keeps only patterns whose lift > 1 held on dev and on the unseen week with >= 30 test devices (`kg_replication.csv`); if the CSV is missing, keeps all patterns silently. | -> Explainer | file reads | predict (`replicated_only=True`), triage and dashboard (`False`), kg_examples (`True`) |
| `Explainer.best_pattern(symptoms)` (232-238) | Looks up every single and pair of the device's symptoms; keeps those with `lift_hw > 1`; returns the max by (score, support), or `None`. | symptom ids -> pattern dict or None | none | `explain` |
| `Explainer._neighbours(symptoms, k, hw_only=True)` (240-247) | Jaccard similarity to every case sharing >= 1 symptom (device-health cases only if `hw_only`); top k. | -> list of (jaccard, case index) | none | `vote`, `similar_cases` |
| `Explainer.vote(symptoms)` (249-253) | Majority issue and majority fix (unknowns dropped) over the k neighbours. | -> (issue, fix) | none | `explain` |
| `Explainer.explain(symptoms)` (255-264) | Pattern text, lift, support, rate; likely issue / fix from the pattern, replaced by the vote when `method == "cases"`. | -> dict | none | predict, triage, studies |
| `Explainer.similar_cases(symptoms, k=3, hw_only=True)` (266-275) | Top-k neighbours as dicts with incident number, host, similarity, issue, fix, title, date. | -> list of dict | none | dashboard/views/device.py:175 (`k=8`) |
| `wilson_lower(successes, n, z=1.96)` (278-284) | Wilson score 95% lower bound of a rate; `n` floored at 1. | arrays -> array | none | `mine_patterns`, kg_stats |
| `load_graph()` (287-290) | Unpickles the graph. | -> `nx.DiGraph` | file read | kg_eval, dashboard/common.py |

**Symptom definition** (verbatim, orion_ew/graph.py:symptoms_frame, lines 42-55):

```python
def symptoms_frame(feat, quantiles, pct=None):
    """Boolean frame [rows x symptoms]: a symptom fires beyond the healthy fleet's pct-th percentile."""
    pct = pct or C.SYMPTOM_PCT
    hi, lo = str(pct), str(100 - pct)
    out = {}
    for sid, meta in CATALOG.items():
        m = meta["metric"]
        col = f"{m}_mean" if meta["kind"] == "level" else f"{m}_slope"
        q, v = quantiles[col], feat[col]
        if meta["kind"] == "level":
            out[sid] = (v < q[lo]) if m in C.BAD_LOW else (v > q[hi])
        else:
            out[sid] = ((v < q[lo]) & (v < 0)) if m in C.BAD_LOW else ((v > q[hi]) & (v > 0))
    return pd.DataFrame(out, index=feat.index).fillna(False).astype(bool)
```

The quantiles come from `population.json`, built by orion_ew/features.py:population_stats (lines 239-254) from
training rows with `label_any == 0` ("clean controls"). Only percentiles in `C.QUANTILES` (5, 10, 20, 50, 80, 90,
95) exist, so `pct` must be one of 80 / 90 / 95 (its mirror must also exist); any other value raises `KeyError`.

**Pattern mining: support, lift, Wilson** (verbatim excerpt, orion_ew/graph.py:mine_patterns, lines 80-112):

```python
    members = {}
    for i, s in enumerate(sym_lists):
        for sid in s:
            members.setdefault((sid,), []).append(i)
    frequent = [k[0] for k, v in members.items() if len(v) >= min_support]
    for i, s in enumerate(sym_lists):
        fs = sorted(x for x in s if x in frequent)
        for pair in combinations(fs, 2):
            members.setdefault(pair, []).append(i)

    rows = []
    for key, idx in members.items():
        idx = np.array(idx)
        if len(idx) < min_support:
            continue
        hw_idx = idx[y_hw[idx] == 1]
        top_issue, issue_share = _top(Counter(issue[hw_idx])) if len(hw_idx) else ("Unknown", 0.0)
        top_fix, fix_share = _top(Counter(res[hw_idx])) if len(hw_idx) else ("Unknown", 0.0)
        rate_hw, rate_any = y_hw[idx].mean(), y_any[idx].mean()
        rows.append({
            "pattern_id": " + ".join(key), "size": len(key),
            "pattern": " + ".join(CATALOG[s]["label"] for s in key),
            "support": int(len(idx)), "tickets_hw": int(y_hw[idx].sum()), "tickets_any": int(y_any[idx].sum()),
            "rate_hw": float(rate_hw), "rate_any": float(rate_any),
            "lift_hw": float(rate_hw / base_hw) if base_hw else 0.0,
            "lift_any": float(rate_any / base_any) if base_any else 0.0,
            "likely_issue": top_issue, "issue_share": float(issue_share),
            "likely_fix": top_fix, "fix_share": float(fix_share),
            "examples": ", ".join([n for n in inc_no[hw_idx] if n][:3]),
        })
    pat = pd.DataFrame(rows).sort_values(["lift_hw", "support"], ascending=False).reset_index(drop=True)
    pat["wilson_hw"] = wilson_lower(pat["tickets_hw"].to_numpy(), pat["support"].to_numpy())
```

"Support" counts training windows (rows), not distinct devices, although the log text and the dashboard say
"devices". Lift is `rate_hw / base_hw`, both measured on the training sample.

**Explainer scoring and case vote** (verbatim, orion_ew/graph.py:Explainer, lines 232-264):

```python
    def best_pattern(self, symptoms):
        s = sorted(symptoms)
        keys = [(x,) for x in s] + list(combinations(s, 2))
        cands = [self.by_id[" + ".join(k)] for k in keys if " + ".join(k) in self.by_id]
        cands = [c for c in cands if c["lift_hw"] > 1.0]
        if not cands:
            return None
        return max(cands, key=lambda c: (self.scoring(c), c["support"]))

    def _neighbours(self, symptoms, k, hw_only=True):
        s = set(symptoms)
        if not s:
            return []
        scored = [(len(s & cs) / len(s | cs), i) for i, cs in enumerate(self.case_sets)
                  if cs and (self.case_hw[i] or not hw_only) and s & cs]
        scored.sort(reverse=True)
        return scored[:k]

    def vote(self, symptoms):
        nb = self._neighbours(symptoms, self.k)
        issues = Counter(self.cases.at[i, "issue_type"] for _, i in nb)
        fixes = Counter(self.cases.at[i, "resolution"] for _, i in nb)
        return _top(issues)[0] if nb else "Unknown", _top(fixes)[0] if nb else "Unknown"

    def explain(self, symptoms):
        p = self.best_pattern(symptoms)
        out = {"pattern": p["pattern"] if p else None, "pattern_lift": p["lift_hw"] if p else None,
               "pattern_support": p["support"] if p else None, "pattern_rate": p["rate_hw"] if p else None,
               "likely_issue": p["likely_issue"] if p else "Unknown",
               "likely_fix": p["likely_fix"] if p else "Unknown"}
        if self.method == "cases":
            out["likely_issue"], out["likely_fix"] = self.vote(symptoms)
        return out
```

**Leak guard.** None inside this file. The training set it mines is already capped at `C.LABEL_END` by
orion_ew/features.py:label_last_day. The production explainer mines all labelled weeks, which is correct for
scoring new days; held-out KG evaluation re-mines on dev weeks only (orion_ew/kg_eval.py lines 50-52).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/graph.py:74-76, 103-104 | `rate_hw` and `lift_hw` are computed on the training sample (all ticket windows plus sampled controls), not on the fleet. Because controls are under-sampled, rates are inflated and the rate ratio is not invariant to the sampling ratio. The dashboard shows `rate_hw` as "Ticket rate" (dashboard/views/knowledge.py:85) as if it were a real-world rate. |
| 2 | Medium | orion_ew/graph.py:101, 115 | "support" counts training rows, not distinct devices; a device with several ticket windows counts several times. Log text (line 115) and dashboard column "Devices" (knowledge.py:83) say devices. |
| 3 | Medium | orion_ew/graph.py:221-230 vs triage.py:66, dashboard/common.py:263 | predict.py uses `Explainer.load(replicated_only=True)`; triage and the dashboard use all patterns. The same device can show a different "best pattern" in the alert list and on the device page. If `kg_replication.csv` is missing the filter is skipped with no warning. |
| 4 | Medium | orion_ew/graph.py:109, 272-274 | Pattern `examples` hold raw incident numbers and `similar_cases` returns raw incident number and host. Both reach the dashboard (knowledge.py:79-92, device.py:175) without `anonymise`. Fine for an internal tool, but a privacy risk for thesis screenshots and exports. |
| 5 | Low | orion_ew/graph.py:245-246 | Ties in Jaccard are broken by the larger case index (`sort(reverse=True)` on tuples), i.e. by file order. Deterministic but arbitrary; with k = 30 ties at the cut-off are likely because Jaccard takes few distinct values. |
| 6 | Low | orion_ew/graph.py:45, 49 | `pct` must be in `C.QUANTILES` and so must `100 - pct`; otherwise `KeyError`. A `None` quantile (empty column) would raise `TypeError`. Not validated. |
| 7 | Low | orion_ew/graph.py:225 | Replication threshold `>= 30` is hard-coded rather than `C.MIN_PATTERN_SUPPORT`. |
| 8 | Low | orion_ew/graph.py:113 | If no item set reaches `min_support`, `pd.DataFrame([]).sort_values([...])` raises `KeyError` (no columns). Only a risk on tiny data (demo). |
| 9 | Low | orion_ew/graph.py:129 | `str(a.get("pool"))` stores the text "nan" for a missing pool. If `devices` had duplicate hosts, `dev_attr.loc[h]` returns a frame and `pd.isna(a.get("model"))` raises. |
| 10 | Low | orion_ew/graph.py:54 | `.fillna(False)` is a no-op: comparisons with NaN already give False. |
| 11 | Low | orion_ew/graph.py:2-4 | Docstring says "80 as tuned by study 4" - matches tuned_params (`kg.symptom_pct` 80); the code default is still 90 (config.py:144). |

**Could not verify:**
- Whether `artifacts/devices.parquet` has one row per host (affects note 9).
- The size of the sampling distortion in note 1 (needs the training-set composition per class; not computed here).

### orion_ew/memory.py

**Header.** 553 lines (read in full, lines 1-280 and 281-553), last modified 2026-10-10. Pipeline step "memory":
builds the root-cause case library (every past ticket on a monitored device with a known fix) and fits the two
query modes - **B** (a new ticket: text, optionally telemetry) and **C** (a predicted alert: telemetry only) - plus
all the similarity and classifier families that the root-cause study compares.

**Where it fits.** Step `memory` of run_pipeline.py (line 88, `memory.run(store)`), after `graph`. Production
consumer: orion_ew/triage.py (`MEM.load()` line 32, `mem.explain("B", ...)` lines 40 and 44). Study / evaluation
consumers: orion_ew/tuning/root_cause.py (study 7), orion_ew/tuning/significance.py, orion_ew/retrieval_eval.py,
orion_ew/root_cause_eval.py, orion_ew/text_eval.py. dashboard/views/device.py imports it only for `DEVICE_SCOPE`
(line 12, feedback drop-down). scripts/freeze_model.py freezes `C.MEMORY`. Calls `features` (`from_day`,
`to_day`, `label_last_day`, `feature_matrix`, `feature_quantiles`), `labels.fix_section`, `graph.symptoms_frame`
(lazy), `feedback.load` (lazy), scikit-learn, scipy, joblib.

**Mode C is fitted but never queried in the product.** No module, script or dashboard page calls
`explain("C", ...)` (grep over orion_ew, dashboard, scripts). predict.py takes likely issue and fix from the
knowledge-graph `Explainer`, not from this memory. The module docstring (lines 9-13) and the step log (line 547)
present mode C as live.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/incidents.parquet` (`C.INCIDENTS`, already labelled by labels.run) | `run` |
| reads | `artifacts/tuned_params.json` block `root_cause` (via `C.load_tuned()`) | `run` |
| reads | `artifacts/feedback.jsonl` (`C.FEEDBACK`, via `feedback.load`) | `feedback_cases` |
| reads | telemetry through the `TelemetryStore` passed in (`artifacts/telemetry.parquet`) | `build_cases`, `feedback_cases` |
| writes | `artifacts/root_cause_memory.joblib` (`C.MEMORY`, joblib, compress 3) | `run` |
| writes | `artifacts/root_cause_cases.parquet` (`C.MEMORY_CASES`, cases without the `text` column) | `run` |
| reads | `artifacts/root_cause_memory.joblib` | `load` |

**Constants and config used.** `C.LOOKBACK` (21), `C.GAP` (3), `C.MIN_COVERAGE` (14), `C.FEATURE_COLS` (135),
`C.RANDOM_STATE` (42 = `RS`, line 37). Module constants: `UNKNOWN_CAUSE` (35), `MIN_CLASS = 15` (36, causes with
fewer cases become "Other fix"), `DEVICE_SCOPE` (39-40, six causes telemetry can plausibly see), classifier grids
`TELEMETRY_CLASSIFIERS` (275-291) and `TEXT_CLASSIFIERS` (294-298), `DEFAULT_C` / `DEFAULT_B` (510-511, used only if
`tuned_params.json` has no `root_cause` block). Hard-coded, not in config: coverage rule `MIN_COVERAGE // 2` (= 7)
and `cov_c >= 1` (lines 50, 56); fix note cut at 240 chars (65); TF-IDF `ngram (1, 2)`, `min_df 1`,
`sublinear_tf True`, `max_features 50000` (lines 234, 321, 337 - not `C.TEXT_MODEL_CFG`); 200 trees in the
similarity forests (179, 217), 300 trees in classifier forests (281, 285); NCA `max_iter 60` (198); text-only
fallback `C = 3`, `class_weight None` (lines 418-419, not tuned); `k_refs = 3` (434).

**Production configuration (resolved).** From `tuned_params.json`: mode C = `TelemetryClassifier("Random Forest",
{min_samples_leaf 5, class_weight "balanced", max_depth None})` -> `RandomForestClassifier(n_estimators=300,
n_jobs=-1, random_state=42)` on median-imputed, z-scored core features, restricted to `DEVICE_SCOPE` causes, with
20% class-prior blend; references by cosine on z-scored telemetry (no `ref_spec` in the tuned block, so the
fallback at line 507 applies). Mode B = `TextClassifier("Text Logistic Regression", {C 10, class_weight
"balanced"})` on TF-IDF of the ticket text, all causes; references by TF-IDF cosine (`ref_spec.sim = "text"`).
The tuned key `mode_c.extra_groups = ["System event log"]` is **never read** (no reference to `extra_groups` in
memory.py); production mode C uses only the 135 core features.

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `build_cases(store, inc, lookback=None, min_coverage=None)` (44-69) | Keeps tickets on monitored hosts with a known resolution opened on or before `label_last_day`; builds `x_b` (window ending on the ticket day) and `x_c` (window ending `GAP` days earlier), both of length `lookback - GAP`; drops rows with low coverage; merges rare causes into "Other fix"; adds ISO week, creation text (title + description) and the fix section of the close note. | store, incidents -> (cases, x_b, x_c) | none | `run`; retrieval_eval, root_cause_eval, text_eval, tuning/root_cause, tuning/significance |
| `class Prep` (72-81), `fit(x)` (75-78), `transform(x)` (80-81) | Median impute (keeps empty columns) then standardise, fitted on memory cases only; NaN -> 0. | arrays | none | all telemetry methods |
| `_cos(a, b)` (84-87) | Row-normalised dot product. | -> sim matrix | none | `_pair_sim` |
| `_dist_to_sim(d)` (90-91) | `1 / (1 + d)`. | | none | `_pair_sim` |
| `_pair_sim(q, m, metric)` (94-97) | Cosine, Manhattan or Euclidean similarity matrix. | | none | similarity classes |
| `class Similarity` (100-108) | Base: `fit(x, y, text)`, `sim(x, text)` -> n_query x n_memory. | | | subclasses |
| `class JaccardSymptoms(pct)` (111-132) | Jaccard on symptom flags; quantiles are fitted on the memory cases themselves (ticket windows), not on clean controls. | | none | `build_similarity` (`"jaccard"`) |
| `class Minkowski(metric)` (135-151) | Euclidean / Manhattan / cosine on z-scored features. | | none | `build_similarity`; production mode-C references (`"cosine"`) |
| `class PCAWhitened(n)` (154-168) | PCA with whitening (seed 42) then Euclidean. | | none | `build_similarity` (`"pca"`) |
| `class ImportanceWeighted` (171-186) | Weights z-scored features by `sqrt(importance x n_features)` of a 200-tree balanced forest. Plain forest on 135 columns, so the column-order issue noted for the profile encoder (estimators.py) does not apply here. | | none | `build_similarity` (`"importance"`) |
| `class NCAMetric(n)` (189-203) | Neighbourhood Components Analysis projection (seed 42, 60 iterations), then Euclidean. | | none | `build_similarity` (`"nca"`) |
| `class RFProximity(leaf)` (206-225) | Share of the 200 trees in which query and case fall in the same leaf. | | none | `build_similarity` (`"rf"`), `DEFAULT_C/B` |
| `class TextCosine` (228-239) | TF-IDF (1-2 grams) cosine on ticket text. | | none | mode-B references, `Hybrid`, text-only fallback |
| `class Hybrid(alpha, tel)` (242-258) | `alpha x text cosine + (1 - alpha) x row-min-max-scaled telemetry similarity`. | | none | `build_method` (`"hybrid"`) |
| `knn_scores(sim, y_mem, classes, k, weighting)` (261-271) | Top-k neighbours vote (similarity-weighted or uniform), normalised to class scores. | -> (scores, idx) | none | `RootCauseMemory._scores`, tuning/root_cause |
| `TELEMETRY_CLASSIFIERS` (275-291), `TEXT_CLASSIFIERS` (294-298) | Family -> (factory, grid[, reason]). | dicts | | classifier classes, study 7 |
| `class TelemetryClassifier(family, params)` (301-312) | `Prep` + chosen telemetry classifier; `proba` aligned to the class list. | | none | `build_method`, study 7 |
| `class TextClassifier(family, params)` (315-326) | TF-IDF + chosen text classifier; ignores `x`. | | none | `build_method`, study 7 |
| `class EarlyFusion(dims, model)` (329-348) | TF-IDF -> TruncatedSVD (seed 42) concatenated with z-scored telemetry, then LR (balanced) or HGB. | | none | `build_method` (`"early"`) |
| `class LateFusion(w, text_clf, tel_clf)` (351-364) | `w x p_text + (1 - w) x p_tel`. | | none | `build_method` (`"late"`) |
| `class Stacking(text_clf, tel_clf, classes)` (367-389) | Out-of-fold (StratifiedKFold, shuffle, seed 42, 2-5 folds) text and telemetry probabilities -> logistic meta-model; base models then refit on all data. | | none | `build_method` (`"stack"`) |
| `_align(p, have, classes)` (392-396) | Places a model's class columns into the global sorted class list. | | none | classifier `proba` methods |
| `class RootCauseMemory(cases, x_b, x_c, cfg_c, cfg_b)` (400-459) | Production object. Per mode: case subset (`DEVICE_SCOPE` if `scope == "device"`), sorted class list, class prior, fitted method and reference similarity. Also a text-only classifier and text references for tickets on unmonitored devices. | | fits models | `run`; loaded by triage |
| `RootCauseMemory._scores(mode, x, text)` (424-432) | kNN vote or classifier probabilities, then optional prior blend `(1 - lambda) x scores + lambda x prior`. | -> scores | none | `explain` |
| `RootCauseMemory.explain(mode, x, text=None, k_refs=3)` (434-459) | Per query: top cause, confidence, top 3, and up to 3 reference incidents **of the predicted cause**, ranked by the reference similarity. Uses the text-only path when mode is B and `x is None`. | -> list of dict | none | triage.py |
| `build_similarity(spec)` (462-478) | Factory from a spec dict (`jaccard`, `euclidean`, `manhattan`, `cosine`, `pca`, `importance`, `nca`, `rf`, `text`). | | none | `build_method`, `build_reference_sim`, studies |
| `build_method(cfg, classes)` (481-497) | Factory for `retrieval`, `hybrid`, `tel_classifier`, `text_classifier`, `early`, `late`, `stack`. | | none | `RootCauseMemory`, study 7 |
| `build_reference_sim(cfg)` (500-507) | Reference similarity: the method itself for retrieval / hybrid; TF-IDF cosine if `ref_hybrid` is present; else `ref_spec` or default cosine. | | none | `RootCauseMemory` |
| `feedback_cases(store)` (514-531) | Latest "Confirmed issue" feedback per host with a root cause becomes a case: number `FEEDBACK-<host>`, empty text, telemetry window ending at the alert's `window_end` (same matrix for `x_b` and `x_c`). | -> (cases, x) or None | file read | `run` |
| `run(store, log=print)` (534-549) | Builds cases, appends feedback cases, reads the tuned `root_cause` block, fits `RootCauseMemory`, saves joblib and cases parquet. | -> memory | writes 2 artifacts | run_pipeline.py |
| `load()` (552-553) | `joblib.load(C.MEMORY)`. | | file read | triage.py |

Randomness: all forests, PCA, NCA, SVD, HGB and the stacking folds use `RS = 42`. Logistic regression (lbfgs) and
TF-IDF are deterministic.

**Case library and leak guard** (verbatim, orion_ew/memory.py:build_cases, lines 49-69):

```python
    lookback = lookback or C.LOOKBACK
    min_cov = max(1, (C.MIN_COVERAGE if min_coverage is None else min_coverage) // 2)
    t = inc[inc["host"].fillna("").isin(store.index) & (inc["resolution"] != UNKNOWN_CAUSE)
            & (inc["opened_at"].dt.normalize() <= F.from_day(F.label_last_day(store)))].copy()
    ends = np.array([F.to_day(x) for x in t["opened_at"]])
    x_b, cov = F.feature_matrix(store, t["host"].tolist(), ends, lookback - C.GAP)
    x_c, cov_c = F.feature_matrix(store, t["host"].tolist(), ends - C.GAP, lookback - C.GAP)
    keep = (cov >= min_cov) & (cov_c >= 1)
    t, x_b, x_c = t[keep].reset_index(drop=True), x_b[keep], x_c[keep]
    counts = t["resolution"].value_counts()
    rare = set(counts[counts < MIN_CLASS].index)
    t["root_cause"] = t["resolution"].where(~t["resolution"].isin(rare), "Other fix")
    iso = t["opened_at"].dt.isocalendar()
    t["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    t["text"] = (t["short_description"].fillna("") + " " + t["description"].fillna("")).str.strip()
    t["fix_note"] = [L.fix_section(n)[:240] for n in t["close_notes"].fillna("")]
    cols = ["number", "host", "opened_at", "week", "root_cause", "issue_type", "short_description", "text",
            "fix_note", "category"]
    return t[cols], x_b, x_c
```

Close notes stay out of the inputs: the model input text is title + description (line 64); close notes feed only
the label (`resolution`, from orion_ew/labels.py:label_incidents lines 125-137) and the displayed `fix_note`.
The only time guard is the `label_last_day` cap at build time. `explain` has no "earlier than the query" filter, so
for a query ticket that is itself in the memory (a closed ticket re-scored) the top reference can be the ticket
itself; in triage this is avoided only because open tickets have no known resolution yet (see triage section).

**Modes B and C at query time** (verbatim, orion_ew/memory.py:RootCauseMemory, lines 403-432):

```python
    def __init__(self, cases, x_b, x_c, cfg_c, cfg_b):
        self.cases = cases.reset_index(drop=True)
        self.cfg = {"C": cfg_c, "B": cfg_b}
        xs = {"C": x_c, "B": x_b}
        all_idx = np.arange(len(self.cases))
        self.idx = {m: (all_idx[self.cases["root_cause"].isin(DEVICE_SCOPE).to_numpy()]
                        if cfg.get("scope") == "device" else all_idx) for m, cfg in self.cfg.items()}
        self.classes = {m: np.array(sorted(self.cases["root_cause"].iloc[i].unique())) for m, i in self.idx.items()}
        self.prior = {m: self.cases["root_cause"].iloc[i].value_counts(normalize=True).reindex(self.classes[m])
                      .fillna(0).to_numpy() for m, i in self.idx.items()}
        y, text = self.cases["root_cause"].to_numpy(), self.cases["text"].to_numpy()
        self.models, self.refs = {}, {}
        for m, cfg in self.cfg.items():
            i = self.idx[m]
            self.models[m] = build_method(cfg, self.classes[m]).fit(xs[m][i], y[i], text[i])
            self.refs[m] = build_reference_sim(cfg).fit(xs[m][i], y[i], text[i])
        self.text_only = build_method({"kind": "text_classifier", "family": "Text Logistic Regression",
                                       "params": {"C": 3, "class_weight": None}}, self.classes["B"]).fit(
            x_b[self.idx["B"]], y[self.idx["B"]], text[self.idx["B"]])
        self.text_refs = TextCosine().fit(x_b[self.idx["B"]], y[self.idx["B"]], text[self.idx["B"]])

    def _scores(self, mode, x, text):
        cfg, m = self.cfg[mode], self.models[mode]
        if cfg["kind"] in ("retrieval", "hybrid"):
            y_mem = self.cases["root_cause"].to_numpy()[self.idx[mode]]
            sc = knn_scores(m.sim(x, text), y_mem, self.classes[mode], cfg["k"], cfg["weighting"])[0]
        else:
            sc = m.proba(x, text, self.classes[mode])
        lam = cfg.get("prior_blend", 0)
        return (1 - lam) * sc + lam * self.prior[mode] if lam else sc
```

```python
# orion_ew/memory.py:RootCauseMemory.explain (lines 441-459) and build_reference_sim (lines 500-507)
        if mode == "B" and x is None:
            scores = self.text_only.proba(None, text, classes)
            sim = self.text_refs.sim(None, text)
        else:
            scores = self._scores(mode, x, text)
            sim = self.refs[mode].sim(x, text)
        mem = self.cases.iloc[self.idx[mode]].reset_index(drop=True)
        y_mem = mem["root_cause"].to_numpy()
        out = []
        for i in range(n):
            order = np.argsort(-scores[i])[:3]
            cause = classes[order[0]]
            same = np.flatnonzero(y_mem == cause)
            ref_idx = same[np.argsort(-sim[i, same])[:k_refs]] if len(same) else []
...
def build_reference_sim(cfg):
    """Similarity used to pick the reference incidents shown to engineers. P6: tickets (mode B) use ticket text only;
    the tuned hybrid's 10% telemetry share added nothing (retrieval_eval: MRR -0.005, p = 0.38)."""
    if cfg["kind"] in ("retrieval", "hybrid"):
        return build_method(cfg, None)
    if "ref_hybrid" in cfg:
        return TextCosine()
    return build_similarity(cfg.get("ref_spec", {"sim": "cosine"}))
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/memory.py:403-422, 534-543 | Tuned `mode_c.extra_groups = ["System event log"]` is never read. Production mode C is fitted on the 135 core features only, so the deployed classifier is not the configuration study 7 selected and scored (study 7 picked "Base + System event log"). Any mode-C accuracy quoted from study 7 does not describe the artifact. |
| 2 | Medium | orion_ew/memory.py:1-13, 547 vs triage.py:40-44 | Mode C is fitted and logged but never queried by predict.py, triage.py, scripts or the dashboard (by design: P3 comment, predict.py lines 113-114). The fit is wasted work and the docstring still describes mode C as product behaviour. |
| 3 | Medium | orion_ew/memory.py:1-11 vs tuned `mode_b` | Docstring says mode B uses "ticket text + telemetry"; the tuned mode B is a text-only classifier (`TextClassifier` ignores `x`) with text references. Telemetry is not used for tickets. Stale. |
| 4 | Medium | orion_ew/memory.py:418-419 | Text-only fallback for unmonitored devices is hard-coded LR `C = 3`, `class_weight None` while tuned mode B is `C = 10`, balanced. Two different text models answer the same question depending on whether the device has telemetry. |
| 5 | Medium | orion_ew/memory.py:441-459 | No time guard in `explain`: references are drawn from the whole memory. Correct for new tickets, but any evaluation that queries this production object with already-stored tickets can retrieve the query itself. |
| 6 | Medium | orion_ew/memory.py:524-528 | Feedback cases embed the raw host in the case number (`FEEDBACK-<host>`) and `explain` returns raw `number` and `host` (lines 453-455), shown by dashboard/common.py:references_panel without anonymising. Feedback causes are not passed through the `MIN_CLASS` merge, and their empty text adds blank-text rows to the mode-B text training set. |
| 7 | Low | orion_ew/memory.py:524 | `fb["likely_issue"]` raises `KeyError` if the feedback log has no `likely_issue` field (depends on what feedback.record wrote). |
| 8 | Low | orion_ew/memory.py:118-120 | `JaccardSymptoms` derives quantiles from ticket windows; the product KG uses clean-control quantiles. Its `why` text "Current product" is therefore not the product definition. Study-only. |
| 9 | Low | orion_ew/memory.py:395 | `_align` uses `searchsorted` without checking membership; a model class missing from `classes` would be put in a wrong column silently. Safe in production (same class set). |
| 10 | Low | orion_ew/memory.py:234, 321, 337 | TF-IDF settings are hard-coded three times and differ from `C.TEXT_MODEL_CFG` (`sublinear_tf` False in production text model). Duplicated logic. |
| 11 | Low | orion_ew/memory.py:265 | `knn_scores` builds `cls_idx` for all memory rows on every call; fine for the current size. |

**Could not verify:**
- Whether `features.feature_matrix` includes the end day (affects "up to the ticket" for `x_b`; the A02 note says
  the window covers `LOOKBACK - GAP + 1` days).
- Whether the SNOW `description` field can be edited after creation (would let later text into mode-B inputs).
- How many feedback cases exist: `artifacts/feedback.jsonl` does not exist today (directory listing), so
  `feedback_cases` returns `None` and the memory holds ticket cases only.

### orion_ew/predict.py

**Header.** 168 lines (read in full, lines 1-168), last modified 2026-10-10. Pipeline step "predict": scores every
monitored device as of the last telemetry day, assigns budget tiers, attaches symptoms, KG pattern, metric
drivers, ticket status, the disk rule and an action, and saves the alert table plus Shapley values for flagged
devices.

**Where it fits.** Step `predict` of run_pipeline.py (line 90, `predict.run(store)`), after `memory`, before
`vectordb` / `triage`. Nobody else imports it (grep over orion_ew, dashboard, scripts, experiments). Its output
`artifacts/alerts.parquet` is read by dashboard/common.py (lines 165-180), orion_ew/api.py, orion_ew/shapley.py,
orion_ew/kg_eval.py, orion_ew/kg_examples.py and scripts/make_rating_sheet.py; `artifacts/shap_alerts.parquet` by
dashboard/views/device.py (line 75). Calls `model.load`, `model.load_card`, `model.capacity_tiers`
(orion_ew/model.py lines 282-295), `features` (`load_population`, `feature_matrix`, `profile_codes`, `from_day`),
`graph` (`Explainer.load(replicated_only=True)`, `symptoms_frame`, `symptom_lists`, `CATALOG`) and
`shapley.explain` (lazy import, line 156).

**Reads / writes.**

| Direction | Path | Where |
|---|---|---|
| reads | `artifacts/model.joblib` (`C.MODEL`), `artifacts/model_card.json` (`C.MODEL_CARD`) | `run` line 88 |
| reads | `artifacts/population.json`, `artifacts/incidents.parquet`, `artifacts/devices.parquet` (twice: lines 91 and 104), `artifacts/training_set.parquet` (column `host` only) | `run` lines 89-92, 104 |
| reads | `artifacts/patterns.parquet`, `artifacts/kg_cases.parquet`, `outputs/thesis/results/kg_replication.csv` | via `G.Explainer.load` |
| reads | telemetry via the `TelemetryStore` | `run` line 98 |
| writes | `artifacts/alerts.parquet` (`C.ALERTS`) | `run` line 154 |
| writes | `artifacts/shap_alerts.parquet` (`C.SHAP_ALERTS`) | `run` line 162 |

**Constants and config used.** `C.LOOKBACK - C.GAP` (= 18, window length), `C.MIN_COVERAGE` (14),
`C.FEATURE_COLS`, `C.PROFILE` (True -> 4 profile codes appended), `C.METRICS`, `C.BAD_LOW`, `C.METRIC_LABELS`,
`C.ACTIVE_STATES`, `C.RECENT_TICKET_DAYS` (14), `C.GAP` (3), `C.DISK_FULL_PCT` (90), `C.ALERT_CAPACITY`
(High 10, Elevated 50, cumulative), `C.KNOWN_STATES`, `C.KNOWN_PROBLEM`. Module constants: `EVIDENCE` (13-14, nine
feature columns copied onto each alert), `DEVICE_COLS` (15), `ACTIONS` (17-29), `ISSUE_ACTIONS` (30-36).
Hard-coded, not in config: lead-time AUC threshold `0.70` (line 82), driver `top=3` (44), quantile keys "10",
"50", "90" (52-56).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `recommended_action(fix, issue)` (39-41) | Action text from `ACTIONS[fix]`, else `ISSUE_ACTIONS[issue]`, else a generic "review with the user" text. | -> str | none | `run` |
| `drivers(feat_row, pop, metric_weight, top=3)` (44-66) | For each core metric: level z = (mean - p50) / (p90 - p10), trend z on the slope the same way, sign-flipped for `BAD_LOW`; score = max(z_level, z_trend, 0) x the metric's permutation importance from the model card. Returns the top 3 with value, slope, normal range and kind. | feature dict -> list of dict | none | `run` |
| `ticket_status(inc, now)` (69-77) | Per host: last ticket date, ticket count, first active ticket number, status "Open ticket" / "Recent ticket" (last 14 days) / "Earlier ticket". | incidents -> DataFrame by host | none | `run` |
| `lead_time_hint(card)` (80-83) | Largest `days_ahead` in the card's lead-time sweep with AUC >= 0.70, else `C.GAP`. | card -> int | none | `run` |
| `run(store, log=print)` (86-168) | Scores all hosts with coverage >= 14 days using the calibrated `hw` and `any` models; builds symptoms and KG explanation; applies the disk rule; sets tiers with `M.capacity_tiers`; saves alerts; computes Shapley values for every non-Normal device. | store -> alerts DataFrame | writes 2 artifacts; logs | run_pipeline.py |

**Resolved values.** artifacts/model_card.json `targets.hw.lead_time`: days ahead 1 / 3 / 7 / 14 with AUC 0.7275 /
0.7197 / 0.7196 / 0.701 (rounded to 4 places), so `lead_time_hint` returns **14** and every alert carries
`horizon_days = 14`. `targets.hw.importance_by_metric` has six negative weights (perf_score, event_mem,
mem_pressure, crash_count, event_appcrash, mem_util), so `drivers` can never list those metrics (score = max(z, 0) x
negative weight <= 0, dropped at line 59).

**Daily scoring and alert content** (verbatim, orion_ew/predict.py:run, lines 97-145 excerpt):

```python
    now_day = store.last_day
    now = F.from_day(now_day)
    hosts = store.hosts()
    x, cov = F.feature_matrix(store, hosts, [now_day] * len(hosts), C.LOOKBACK - C.GAP)
    keep = cov >= C.MIN_COVERAGE
    hosts = [h for h, k in zip(hosts, keep) if k]
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    xm = feat.to_numpy()
    if C.PROFILE:
        xm = np.hstack([xm, F.profile_codes(hosts, pd.read_parquet(C.DEVICES))])
    risk = bundle["models"]["hw"].predict_proba(xm)[:, 1]
    risk_any = bundle["models"]["any"].predict_proba(xm)[:, 1]
...
    # P3: telemetry recognises only disk issues (L13) and its root-cause guesses match the baseline (L14), so alerts
    # name an issue only when the disk is nearly full and carry no telemetry root cause or look-alike references.

    rows = []
    feat_records = feat.to_dict("records")
    for i, h in enumerate(hosts):
        ex = explainer.explain(sym_lists[i])
        st = status.loc[h] if h in status.index else None
        disk = feat_records[i].get("disk_pct_last", 0) >= C.DISK_FULL_PCT
        issue, fix = ("Disk / Storage", "Disk cleanup") if disk else ("Unknown", "Unknown")
...
            "likely_issue": issue, "likely_fix": fix,
            "pattern_issue": ex["likely_issue"], "pattern_fix": ex["likely_fix"],
            "root_cause": None, "root_cause_conf": None, "root_cause_top3": "[]", "references": "[]",
            "action": recommended_action(fix, issue),
```

**Budgets and the known-problem tier** (verbatim, orion_ew/model.py:capacity_tiers, lines 286-295, called at
predict.py line 149):

```python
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

So: the top 10 devices with no open or recent ticket are High, ranks 11-50 Elevated; devices with an open or
recent ticket whose risk is at least the 50th new device's risk are "Known problem" and do not use the budget.
`likely_issue` is "Disk / Storage" only when `disk_pct_last >= 90`, else "Unknown"; the KG vote is kept in
`pattern_issue` / `pattern_fix`. Memory mode C is deliberately not used (P3 comment, lines 113-114).

**Leak guard.** None needed for scoring (no labels). `ticket_status` uses the full incident table, not capped at
`LABEL_END`, which is right for "is there a ticket now" but depends on how fresh the SNOW snapshot is.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/predict.py:69-77, 97-98 | "Now" is the last telemetry day, but ticket status comes from the SNOW snapshot, with no freshness check. outputs/monitoring/freshness.csv shows SNOW current (last ticket 2026-10-10, telemetry 2026-10-09), but config.py (lines 54-56) says SNOW W38-W39 are missing; the 14-day "Recent ticket" window from 2026-10-09 reaches into W39, so devices with a ticket on missing days would be treated as "new" and use the budget. |
| 2 | Medium | orion_ew/predict.py:58-59 | Driver score multiplies by permutation importance; six metrics have negative importance in the current card, so crash count, memory utilisation, perf score etc. can never be shown as drivers even when far outside the normal range. The dashboard "drivers" are therefore a filtered view, not "metrics furthest from the healthy fleet" as the docstring (line 45) says. |
| 3 | Medium | orion_ew/predict.py:80-83 | `horizon_days` = 14 rests on an AUC of 0.701 vs a hard-coded 0.70 bar from one small test week (card limitation: "metrics are directional"). A tiny change in the sweep flips the hint between 14 and 7. |
| 4 | Medium | orion_ew/predict.py:125, 158-162 | `open_ticket` stores a raw incident number and `shap_alerts.parquet` stores raw hosts; both feed the dashboard. Not anonymised (internal tool; risk for exports). |
| 5 | Low | orion_ew/predict.py:17-29 | `ACTIONS` has 11 entries but `fix` is only ever "Disk cleanup" or "Unknown" (line 122), so 10 entries and all of `ISSUE_ACTIONS` except via "Disk / Storage" are dead in this step. |
| 6 | Low | orion_ew/predict.py:51, 56 | `trd or 0` keeps NaN (NaN is truthy), so a missing slope gives `slope: NaN` in the driver JSON and a NaN in `max(...)`; a `None` quantile would raise `TypeError`. |
| 7 | Low | orion_ew/predict.py:91, 104 | `devices.parquet` is read twice; `cov[keep]` is recomputed on every loop iteration (line 128). Small inefficiencies. |
| 8 | Low | orion_ew/predict.py:157-162 | Shapley is computed for "Known problem" devices too (`tier != "Normal"`), not only for budget alerts; `shap_alerts.parquet` is not rewritten (stale file kept) when no device is flagged. |
| 9 | Low | orion_ew/predict.py:166 | Log prints "budget 50 a day" (`C.ALERT_CAPACITY[-1][1]`); the High tier (10) is not mentioned. Cosmetic. |

**Could not verify:**
- Whether the W38-W39 SNOW gap named in config.py still exists in `artifacts/incidents.parquet` (note 1).
- Whether `features.profile_codes` returns the same code mapping used at training time for unseen models.

### orion_ew/triage.py

**Header.** 120 lines (read in full, lines 1-120), last modified 2026-10-11. Pipeline step "triage": for every open
ticket computes the text probability of a device-health root cause (Signal A), the device's telemetry risk, a
fused score, a "likely misrouted" flag, a root cause with references (memory mode B) and near-duplicate groups.

**Where it fits.** Step `triage` of run_pipeline.py (line 94, `triage.run(store)`), after `vectordb`. Imported by
dashboard/views/triage_queue.py (`T.load_fusion`, line 10) and scripts/misrouted_review.py (`HW_CATEGORIES`, line
26). Output `artifacts/triage.parquet` is read by dashboard/common.py (lines 185-194), orion_ew/api.py and
scripts/misrouted_review.py. Calls `labels.text_hardware_proba` (orion_ew/labels.py lines 204-207), `features`,
`graph.Explainer.load()`, `memory.load` / `explain("B", ...)`, `fusion.FixedWeight` (fallback only),
`model.load` / `load_card`, and `duplicates.open_groups` (lazy, line 102).

**Reads / writes.**

| Direction | Path | Where |
|---|---|---|
| reads | `artifacts/model_card.json`, `artifacts/model.joblib` | `run` line 64 |
| reads | `artifacts/population.json`, `artifacts/incidents.parquet`, `artifacts/devices.parquet` | `run` lines 65-67, 82 |
| reads | `artifacts/patterns.parquet`, `artifacts/kg_cases.parquet` (all patterns, no replication filter) | `G.Explainer.load()` line 66 |
| reads | `artifacts/text_model.joblib` (`C.TEXT_MODEL`) | `L.text_hardware_proba` line 70 |
| reads | `artifacts/fusion.joblib` (`C.FUSION`) if present | `load_fusion` lines 53-54 |
| reads | `artifacts/root_cause_memory.joblib` (`C.MEMORY`) if present | `attach_root_cause` lines 30-32 |
| reads | whatever `duplicates.open_groups` reads (not traced here) | line 103 |
| writes | `artifacts/triage.parquet` (`C.TRIAGE`) | `run` line 116 |

**Constants and config used.** `C.ACTIVE_STATES`, `C.LOOKBACK - C.GAP` (18), `C.MIN_COVERAGE // 2` (= 7, line 80),
`C.FEATURE_COLS`, `C.PROFILE`, `C.MEMORY`, `C.FUSION`. Module constant `HW_CATEGORIES` (line 24). Hard-coded, not
in config: misrouted thresholds text >= 0.6 and telemetry >= 0.5 (line 100); fallback AUC floor 0.01 (lines 56-57).

**Deployed fusion (resolved).** `artifacts/fusion.joblib` holds `name` "Text only (Signal A)", `tuned` True,
class `TextOnly` (read-only inspection). outputs/tuning/5_fusion_summary.txt: "Text only (Signal A)" AUC 0.9635
(± 0.0047), telemetry risk alone 0.5120 on the 5,176-ticket protocol. So in production
**`fused_risk` equals `text_hw` for every ticket**; telemetry only affects the misrouted flag and the display.

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `attach_root_cause(q, store)` (27-49) | Fills `root_cause`, `root_cause_conf`, `root_cause_top3` and `references` from memory mode B: with a telemetry window ending on the ticket day when the device has usable telemetry, text only otherwise. Leaves defaults if the memory file is missing. | queue frame (mutated in place) -> None | mutates `q`; file read | `run`; calls `MEM.load`, `F.feature_matrix`, `mem.explain` |
| `load_fusion(card=None)` (52-59) | Loads the tuned fusion bundle; if absent builds `FixedWeight` with AUC-proportional text weight `(AUC_text - 0.5) / ((AUC_text - 0.5) + (AUC_tel - 0.5))` from the model card. | -> dict(fusion, name, description, tuned) | file read | `run`, dashboard/views/triage_queue.py |
| `run(store, log=print)` (62-120) | Selects tickets in an active state; text probability for all; telemetry risk and KG pattern / fix for tickets on monitored devices with >= 7 days coverage in the 18-day window ending on the ticket day; fused score; misrouted flag; root cause; duplicate groups; age; saves the queue sorted by fused risk. | store -> DataFrame | writes `triage.parquet`; logs | run_pipeline.py |

**Triage fusion and the misrouted flag** (verbatim, orion_ew/triage.py:run, lines 92-101):

```python
    fz = load_fusion(card)
    tel = q["telemetry_risk"]
    both = tel.notna().to_numpy()
    fused = q["text_hw"].to_numpy().copy()
    if both.any():
        fused[both] = fz["fusion"].score(q.loc[both, "text_hw"].to_numpy(), tel[both].to_numpy())
    q["fused_risk"] = np.clip(fused, 0, 1)
    soft = ~q["category"].fillna("").isin(HW_CATEGORIES)
    q["misrouted"] = soft & (q["text_hw"] >= 0.6) & (tel.fillna(0) >= 0.5)
    attach_root_cause(q, store)
```

**Root cause for tickets (mode B)** (verbatim, orion_ew/triage.py:attach_root_cause, lines 33-45):

```python
    text = (q["short_description"].fillna("") + " " + q["description"].fillna("")).str.strip().to_numpy()
    tel = q["has_telemetry"].to_numpy()
    out = [None] * len(q)
    if tel.any():
        idx = np.flatnonzero(tel)
        ends = [F.to_day(t) for t in q.loc[idx, "opened_at"]]
        x, _ = F.feature_matrix(store, q.loc[idx, "host"].tolist(), ends, C.LOOKBACK - C.GAP)
        for j, r in zip(idx, mem.explain("B", x, text[idx])):
            out[j] = r
    if (~tel).any():
        idx = np.flatnonzero(~tel)
        for j, r in zip(idx, mem.explain("B", None, text[idx])):
            out[j] = r
```

Inputs are creation text only (title + description); close notes are not used. Open tickets normally have an
empty close note, so orion_ew/labels.py:label_incidents (lines 125-137) gives them "Unresolved / other" and
memory.build_cases drops them: an open ticket cannot retrieve itself as a reference. A re-opened ticket that already
has a close note or close code could (not checked).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/triage.py:92-98, 108 | With the deployed `TextOnly` fusion, `fused_risk` = `text_hw`; the telemetry risk has no effect on ranking. Yet the queue labels monitored tickets "Text + telemetry" (line 108), and the docstring (lines 3-7) and dashboard header (dashboard/views/triage_queue.py lines 12-14: "combined with what the device's telemetry shows") describe a real fusion. |
| 2 | Medium | orion_ew/triage.py:100 | Misrouted flag uses telemetry risk >= 0.5, a hard-coded cut on a Platt probability calibrated to the training mix (model card limitation) and on a signal with ticket-level AUC 0.5120 (study 5). The flag rests on a near-random signal; thresholds are not in config or tuned. Dashboard chart draws the text rule at 0.5 (triage_queue.py line 59) while the code uses 0.6. |
| 3 | Medium | orion_ew/triage.py:99 | "Soft" category = anything not in `HW_CATEGORIES`, including an empty category. Docstring says "software/access category". |
| 4 | Medium | orion_ew/triage.py:27-45 vs memory.py:418-419 | Monitored tickets go through tuned mode B (LR C 10, balanced); unmonitored or low-coverage tickets go through the hard-coded text-only LR (C 3, no weighting). Both are text-only, so the split by telemetry changes the model, not the inputs. The function docstring (line 28) says "ticket text + telemetry". The telemetry matrix built at line 39 is unused by the text classifier. |
| 5 | Low | orion_ew/triage.py:79-80 | Telemetry window ends on the ticket day, while the model was trained on windows ending `GAP` = 3 days before the ticket; coverage rule is `MIN_COVERAGE // 2` (7) vs 14 in predict.py. Different inputs from training; no label leak. |
| 6 | Low | orion_ew/triage.py:66 | Uses all KG patterns (`Explainer.load()`), predict.py uses replicated-only patterns. |
| 7 | Low | orion_ew/triage.py:55-58 | Fallback weights use the text model's random-split `test_auc`, which labels.py itself calls optimistic (headline is the strict-template AUC). Only used when `fusion.joblib` is missing (fresh install / demo). |
| 8 | Low | orion_ew/triage.py:109-112 | Output keeps raw `number` and `host`; references JSON holds raw incident numbers and hosts. Internal only. |
| 9 | Low | orion_ew/triage.py:107 | `age_days` is measured to the last telemetry day, not the ticket snapshot date. |

**Could not verify:**
- What `duplicates.open_groups` reads and how it matches (orion_ew/duplicates.py not in this part).
- How many open tickets reach `telemetry_risk >= 0.5` (needs the current triage.parquet; not opened).

### orion_ew/fusion.py

**Header.** 239 lines (read in full, lines 1-239), last modified 2026-10-04. Library of 16 ways to combine the
ticket-text probability (Signal A, `a`) with the telemetry risk (`b`) into one triage score; each method has
`fit(a, b, y)`, `score(a, b)` and a `complexity` count used by the one-standard-error selection rule.

**Where it fits.** Not a pipeline step on its own. Used by study 5 (orion_ew/tuning/fusion_study.py: `candidates()`
lines 71-92, 169, 210; `by_name()` line 135; `W_GRID` lines 72, 83), which saves the chosen method to
`artifacts/fusion.joblib` (fusion_study.py lines 150-152), and by orion_ew/triage.py (`FixedWeight` fallback,
line 58). `artifacts/fusion.joblib` is unpickled by triage.py and dashboard/views/triage_queue.py, which needs this
module importable. Calls only numpy and scikit-learn.

**Reads / writes.** No files.

**Constants and config used.** No `config` import. `EPS = 1e-4` (line 14, logit clipping), `W_GRID` = 0.00 to 1.00
in 21 steps of 0.05 (line 15). Hard-coded, not in config: `GBMStack` `max_depth=2`, `max_iter=100`,
`learning_rate=0.1`, `random_state=42` (lines 207-208; literal 42, not `C.RANDOM_STATE`); `LogisticRegression`
defaults (`C = 1`) in Platt / stacking; AUC floor 0.01 (line 74).

**Functions and classes.**

| Name (lines) | What it does | complexity | Learned in `fit` | Callers |
|---|---|---|---|---|
| `_logit(p)` (18-20) | Clipped log-odds. | - | - | Platt, stacking |
| `_auc(y, s)` (23-24) | ROC-AUC, or 0.5 if `y` has one class (silent). | - | - | weight methods |
| `class Fusion` (27-39) | Base; `describe()` prints "w x text + (1 - w) x telemetry" when `w` is set, else the name. | 0 | nothing | all |
| `TextOnly` (42-46) | Returns `a`. **Deployed** (artifacts/fusion.joblib). | 0 | nothing | study 5, triage |
| `TelemetryOnly` (49-53) | Returns `b`. | 0 | nothing | study 5 |
| `FixedWeight(w, name, source="")` (56-63) | `w a + (1 - w) b`. | 0 | nothing | study 5 ("Equal weights"), triage fallback |
| `AUCProportional` (66-77) | `w = (AUC_a - 0.5) / ((AUC_a - 0.5) + (AUC_b - 0.5))`, each floored at 0.01. | 1 | `w` | study 5 |
| `LRCoefficientWeights` (80-91) | `w = |beta_text| / sum |beta|` from a logistic fit on raw probabilities. | 1 | `w` | study 5 |
| `PlanAverage` (94-104) | Mean of the two weights above. | 1 | `w` | study 5 |
| `GridWeight` (107-118) | `w` on `W_GRID` with the best training ROC-AUC (first maximum wins ties). | 1 | `w` | study 5 (also gives `base_w`) |
| `RankAverage` (121-138) | Percentile rank of each signal against the training distribution, weighted average, `w` from the grid. | 1 | sorted arrays, `w` | study 5 |
| `PlattAverage` (141-151) | Logistic calibration of each signal's logit, then mean. | 4 | 2 LR models | study 5 |
| `IsotonicAverage` (154-163) | Isotonic calibration of each signal, then mean. | 6 | 2 isotonic fits | study 5 |
| `LogisticStack` (166-179) | Logistic regression on the two logits. | 3 | LR | study 5 |
| `LogisticStackInteraction` (182-197) | Adds `logit(a) x logit(b)`. | 4 | LR | study 5 |
| `GBMStack` (200-209) | Shallow gradient boosting on raw `(a, b)`. | 10 | HGB | study 5 |
| `MaxRule` (212-216), `GeometricMean` (219-223), `NoisyOr` (226-228) | OR, AND, independent-evidence rules. | 0 | nothing | study 5 |
| `candidates()` (231-235) | Fresh instances of all 16 methods. | | | fusion_study.py |
| `by_name(name)` (238-239) | First candidate with that name (`StopIteration` if none). | | | fusion_study.py line 135 |

Randomness: only `GBMStack` (seed 42). All other fits are deterministic.

**Why "Text only" wins** (orion_ew/tuning/fusion_study.py:one_se_choice, line 108, read for context):
`min(near, key=lambda r: (r["complexity"], -r["auc"]))` - among methods within one standard error of the best,
the lowest `complexity` wins. `TextOnly` has complexity 0 (inherited from `Fusion`, line 28) and tied the best
AUC (outputs/tuning/5_fusion_summary.txt: "Text only (Signal A)" 0.9635 ± 0.0047, "Rank average (Borda)" 0.9635,
"Tuned weight (grid search)" 0.9635 with `w_text` 1.00), so it is selected.

```python
# orion_ew/fusion.py:Fusion / TextOnly / FixedWeight / AUCProportional (lines 27-77 excerpt)
class Fusion:
    name, family, complexity, source = "", "", 0, ""
    w = None
...
class TextOnly(Fusion):
    name, family, source = "Text only (Signal A)", "Single signal", "Ablation"

    def score(self, a, b):
        return a
...
class FixedWeight(Fusion):
    family = "Weighted average"

    def __init__(self, w, name, source=""):
        self.w, self.name, self.source = w, name, source

    def score(self, a, b):
        return self.w * a + (1 - self.w) * b


class AUCProportional(FixedWeight):
    """w_i ∝ max(0, AUC_i - 0.5) - architecture plan 'Method A' (the pre-tuning product rule)."""
    complexity = 1
...
    def fit(self, a, b, y):
        sa, sb = max(_auc(y, a) - 0.5, 0.01), max(_auc(y, b) - 0.5, 0.01)
        self.w = sa / (sa + sb)
        return self
```

**Leak guard.** None here; out-of-fold signals and device-grouped folds are the study's job
(fusion_study.py docstring lines 1-12, not reviewed in this part).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/fusion.py:28, 42-53, 212-228 | Parameter-free methods (text only, telemetry only, rules) all get complexity 0, so the one-SE rule prefers them over any learned weight. With a near-random second signal this is the right outcome, but it means "fusion" in the product is a single signal; see triage note 1. |
| 2 | Low | orion_ew/fusion.py:23-24 | `_auc` returns 0.5 silently for a one-class fold, which can bias weight learning in tiny folds instead of failing. |
| 3 | Low | orion_ew/fusion.py:207-208 | Seed 42 is a literal; not tied to `C.RANDOM_STATE` (same value today). |
| 4 | Low | orion_ew/fusion.py:56-63 | `FixedWeight` has complexity 0 even when its `w` was learned outside (triage fallback passes AUC weights). Only matters if someone adds such an instance to `candidates()`. |
| 5 | Low | orion_ew/fusion.py:141-151 | "Platt" uses `LogisticRegression()` with default L2 `C = 1`, i.e. regularised Platt. Fine, but not textbook Platt scaling. |
| 6 | Low | orion_ew/fusion.py:113-114, 126 | Grid ties are resolved to the first (lowest) `w` by `argmax`; a tie between 1.00 and lower weights would pick the lower one. Study reports `w_text` 1.00 for the grid, so no tie occurred on average. |

**Could not verify:**
- The `cv_auc` values stored inside artifacts/fusion.joblib were not copied (not an allowed results source).

### orion_ew/shapley.py

**Header.** 171 lines (read in full, lines 1-171), last modified 2026-10-11. Permutation-sampling Shapley values
(Strumbelj and Kononenko) of the deployed device-health risk, with the 16 signal groups as players, and a study (T24)
of how well the dashboard's "top risk drivers" agree with them.

**Where it fits.** Two uses. (1) `explain` is called by orion_ew/predict.py (lines 156-162) for every non-Normal
alert, writing `artifacts/shap_alerts.parquet` for dashboard/views/device.py. (2) `run` is pipeline step `shapley`
(run_pipeline.py lines 52-54, after `triage`) and can run alone (`python3 -m orion_ew.shapley`); it writes the T24
thesis files, and orion_ew/model_card.py (line 55) reads `shap_signals.csv`. Calls `importance.groups`
(orion_ew/importance.py lines 30-36), `features` (`TelemetryStore`, `feature_matrix`, `profile_codes`),
`model.load` / `model_x`, `anonymise.key`, `evaluation.wilson_ci` / `_md`.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` (background) | `background_matrix` (every call) |
| reads | `artifacts/model.joblib`, `artifacts/alerts.parquet`, `artifacts/devices.parquet`, telemetry | `run` |
| writes | `outputs/thesis/results/shap_agreement.csv` | `run` line 102 |
| writes | `outputs/thesis/results/shap_signals.csv` | `run` line 111 |
| writes | `outputs/thesis/results/shap_agreement.md` | `write_md` line 167 |

**Constants and config used.** `N_PERM = 128` (24), `N_BACKGROUND = 200` (25), `TOP = 3` (26), `RESULTS =
outputs/thesis/results` (27), `C.RANDOM_STATE` (42, seed of the permutation RNG and of the background sample),
`C.MODEL_COLS` (139 columns -> 16 groups), `C.LOOKBACK - C.GAP`, `C.PROFILE`, `C.METRIC_LABELS`. Hard-coded: verdict
cut-offs 1.5 / 2.2 mean overlap (line 141-142), reproduction tolerance `1e-6` (78).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `shapley(f, x, background, grp, n_perm=128, seed=42)` (30-48) | For each device: draws one background row per permutation (with replacement), draws `n_perm` random orders of the groups, switches groups from background to device values one by one, scores all `n_perm x (g + 1)` rows in one call, and credits each step's change to the group switched in. Returns mean contributions, their standard errors, `f(x)` and mean `f(background)` over all background rows. | -> (phi, se, fx, base) | RNG `default_rng(seed)` | `explain` |
| `background_matrix()` (51-54) | 200 training rows with `label_any == 0` (seed 42), as model input (`MODEL_COLS`). | -> array | file read | `explain` |
| `explain(model, x, n_perm=128)` (57-60) | Shapley of `model.predict_proba(z)[:, 1]` (the Platt-calibrated risk) over metric groups. | -> tuple | file read | predict.py, `run` |
| `alert_matrix(store, alerts, devices)` (63-66) | Rebuilds alert features at `store.last_day` (+ profile codes). | -> array | none | `run` |
| `run(log=print, n_perm=128)` (69-116) | Loads model and non-Normal alerts, asserts recomputed risk equals saved risk (< 1e-6), computes Shapley, compares top-3 Shapley signals with the dashboard drivers per alert (overlap, top-1 match, profile share), writes CSVs and the markdown report. | -> (per, summary) | writes 3 files; logs | run_pipeline.py, `__main__` |
| `_agree(per, col)` (119-124) | Overlap counts, dashboard driver count and Shapley list length per alert. | | none | `write_md` |
| `write_md(per, summary, n_tel, n_perm, base, resid)` (127-167) | Agreement table with chance overlap `n_drivers x k_shap / pool` and Wilson CI, top-1 match, verdict LOW / MODERATE / HIGH, signal table. | | writes md | `run` |

**Players, permutations, background** (verbatim, orion_ew/shapley.py:shapley and background_matrix, lines 30-54):

```python
def shapley(f, x, background, grp, n_perm=N_PERM, seed=C.RANDOM_STATE):
    """phi [n_devices x n_groups], its standard error, f(x) and mean f(background)."""
    rng = np.random.default_rng(seed)
    names, idx = list(grp), list(grp.values())
    g = len(names)
    phi, se, fx = np.zeros((len(x), g)), np.zeros((len(x), g)), f(x)
    for i, row in enumerate(x):
        z = np.repeat(background[rng.integers(0, len(background), n_perm)][:, None, :], g + 1, axis=1)
        orders = np.array([rng.permutation(g) for _ in range(n_perm)])
        for step in range(g):
            for p in range(n_perm):
                cols = idx[orders[p, step]]
                z[p, step + 1:][:, cols] = row[cols]
        out = f(z.reshape(-1, x.shape[1])).reshape(n_perm, g + 1)
        gains = np.diff(out, axis=1)
        contrib = np.zeros((n_perm, g))
        np.put_along_axis(contrib, orders, gains, axis=1)
        phi[i], se[i] = contrib.mean(0), contrib.std(0, ddof=1) / np.sqrt(n_perm)
    return pd.DataFrame(phi, columns=names), pd.DataFrame(se, columns=names), fx, f(background).mean()


def background_matrix():
    train = pd.read_parquet(C.TRAINING_SET)
    clean = train[train["label_any"] == 0]
    return M.model_x(clean.sample(min(N_BACKGROUND, len(clean)), random_state=C.RANDOM_STATE))
```

Players = `importance.groups(C.MODEL_COLS, "metric")`: the 15 metrics (9 statistics each) plus `profile` (the 4
profile codes) = 16. `z[p, step + 1:]` is a basic slice (a view), so the fancy assignment writes into `z`.

**Leak / consistency guard.** `run` line 78 asserts that the features rebuilt from the store reproduce the saved
alert risk to 1e-6, so Shapley values explain exactly the scores that were shown.

**Results as written** (outputs/thesis/results/shap_agreement.md): 70 alerted devices; mean background risk 0.051;
additivity max residual 1.2e-02; telemetry top-3 mean overlap 2.043 vs chance 0.600; top-1 match 97% (90%-99%);
profile is the largest driver for 96% of alerts and carries 34% of positive Shapley mass; verdict MODERATE.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/shapley.py:72, 145 | `run` keeps every non-Normal tier, including "Known problem", but the report says "alerted devices (Elevated or High)". The written report has 70 devices while the budget is 50 (High 10 + Elevated 40), so about 20 are Known-problem devices. |
| 2 | Medium | orion_ew/shapley.py:7-8, 37, 48 | Docstring says values add up to `f(x) - mean f(background)` "exactly". Each permutation telescopes to `f(x) - f(its sampled background row)`, but `base` is the mean over all 200 rows, so the sum differs by the background sampling error (reported residual 1.2e-02, not ~0). |
| 3 | Medium | orion_ew/shapley.py:27, 102-111, 167; run_pipeline.py:52-54 | A routine pipeline run overwrites thesis evidence in `outputs/thesis/results/` with the latest day's alerts, so the T24 numbers change with every run and the model card (which reads `shap_signals.csv`) changes with them. |
| 4 | Medium | orion_ew/shapley.py:146-147 vs predict.py:58-59 | The agreement compares Shapley with dashboard drivers that are pre-filtered by permutation importance (six metrics with negative weight can never appear). High top-1 agreement is partly built in; the "share_in_dashboard_top3" of 0.000 for memory signals reflects the filter, not the device. |
| 5 | Low | orion_ew/shapley.py:146 | "Median per-value sampling SE" is the median of each device's maximum SE (`max_se`), not of all values. |
| 6 | Low | orion_ew/shapley.py:73 vs predict.py:104 | `run` drops duplicate hosts in devices before `profile_codes`; predict.py does not. Results agree only if `profile_codes` handles duplicates the same way (the assert would catch a mismatch). |
| 7 | Low | orion_ew/shapley.py:78 | `assert` is removed under `python -O`. |
| 8 | Low | orion_ew/shapley.py:57-60 | `background_matrix` re-reads the training set on every `explain` call; predict.py computes Shapley for alerts and the `shapley` step recomputes them all again (double cost with a 2000-tree model). |
| 9 | Low | orion_ew/shapley.py:96 | `p["profile"]` raises `KeyError` if `C.PROFILE` is turned off; the module assumes 16 players. |
| 10 | Low | orion_ew/shapley.py:134 vs graph.py:278-284 | Two Wilson implementations (`EV.wilson_ci` here, `G.wilson_lower` in graph.py). |

**Could not verify:**
- Whether `features.profile_codes` de-duplicates hosts internally (note 6).
- The exact tier mix of the 70 devices in the written report (alerts.parquet not opened).

### orion_ew/monitoring.py

**Header.** 224 lines (read in full, lines 1-224), last modified 2026-10-11. Pipeline step "monitoring" (T36):
re-scores every monitored device for each of the last 21 days with the deployed model and writes a drift report -
feature and score PSI between week-end snapshots, daily alert-budget edges, data freshness per Orion table and the
calibration of the latest labelled week.

**Where it fits.** Step `monitoring` of run_pipeline.py (lines 55-57, after `shapley`); also
`python3 -m orion_ew.monitoring`. No other module imports it (grep over orion_ew, dashboard, scripts). Calls
`features` (`TelemetryStore`, `feature_matrix`, `profile_codes`, `virtual_hosts`, `from_day`), `model.load` /
`capacity_tiers`, `evaluation` (`psi`, `psi_table`, `calibration_report`, `_md`) and `ingest` field lists
(`PERF_FIELDS`, `DETAIL_FIELDS`, `COUNT_METRICS`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/model.joblib`, `artifacts/devices.parquet`, `artifacts/incidents.parquet` (`host`, `opened_at`), telemetry store | `run` |
| reads | `artifacts/telemetry.parquet` (all columns, then 2 + n columns) | `freshness`, `raw_weekly` |
| reads | last match of `artifacts/eval/w*_predictions.parquet` (today only `w37_predictions.parquet`) | `run` line 125 |
| writes | `outputs/monitoring/daily_alerts.csv`, `feature_psi.csv`, `score_drift.csv`, `freshness.csv`, `calibration_reliability.csv`, `summary.json`, `report.md` | `run` lines 130-139, `write_md` line 221 |

**Constants and config used.** `OUT = outputs/monitoring` (26), `DAYS = 21` (27, hard-coded; equals `LOOKBACK` by
value only), `TABLES` (28-31, four Orion source tables -> metric names). Config: `C.LOOKBACK - C.GAP` (18),
`C.MIN_COVERAGE` (14), `C.PROFILE`, `C.RECENT_TICKET_DAYS` (14), `C.ALERT_CAPACITY`, `C.KNOWN_PROBLEM`,
`C.EXCLUDE_VIRTUAL`, `C.FLEET_NO_TICKET_DEVICES` (364,303), `C.FEATURE_COLS`, `C.EVAL`. Hard-coded thresholds in
`status`: features "shifted" at PSI > 0.25, score PSI > 0.25 -> ACT, source more than 1 day behind -> ACT, last-day
volume < 0.8 x 14-day median -> WATCH, ECE > 0.05 -> WATCH (lines 145-168). Freshness window 14 days (line 57).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `snapshot(store, model, hosts, day, devices)` (34-40) | Features of every host for the window ending `day`; risk only where coverage >= 14. | -> DataFrame (features, host, risk, ok) | none | `run` |
| `known_on(inc, hosts, day)` (43-47) | Hosts with a ticket opened in the 15 calendar days up to and including `day`. | -> bool array | none | `run` |
| `freshness(store_last)` (50-67) | Per Orion table: last day with data, days behind telemetry, devices on the last day, 14-day median, ratio; plus last SNOW ticket date. | -> DataFrame | file read (full telemetry parquet) | `run` |
| `run(log=print, days=21)` (70-142) | Builds fleet weights for clean controls; for each of the 21 days scores all hosts, applies `capacity_tiers`, records edges, known problems, new alerts and weighted fleet above the edge; keeps Sunday snapshots; PSI per feature and for the score between consecutive Sundays; freshness; calibration of the locked-week export; writes all files. | -> summary dict | writes 7 files; logs | run_pipeline.py, `__main__` |
| `status(psi, score, fresh, cal)` (145-168) | OK / WATCH / ACT with notes (rules above). | -> dict | none | `run` |
| `raw_weekly(metrics)` (171-182) | Per ISO week, share of device-days > 0 and mean for the shifted metrics (last 8 weeks). | -> DataFrame | file read | `write_md` |
| `write_md(daily, psi, score, fresh, cal, rel, summary)` (185-221) | Markdown report. | | writes report.md | `run` |

**PSI bins and thresholds** (verbatim, orion_ew/evaluation.py:psi and psi_table, lines 604-628, called at
monitoring.py lines 112-113):

```python
def psi(expected, actual, n_bins: int = 10, eps: float = 1e-4):
    """Population Stability Index of one feature, bins from expected quantiles.

    Conventional reading: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 shifted.
    """
    e = pd.Series(expected, dtype=float).dropna().to_numpy()
    a = pd.Series(actual, dtype=float).dropna().to_numpy()
    edges = np.unique(np.quantile(e, np.linspace(0, 1, n_bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    pe = np.histogram(e, edges)[0] / len(e) + eps
    pa = np.histogram(a, edges)[0] / len(a) + eps
    return float(((pa - pe) * np.log(pa / pe)).sum())


def psi_table(df_ref: pd.DataFrame, df_new: pd.DataFrame, features: Optional[Sequence[str]] = None):
    """PSI for every shared numeric feature, worst first."""
    feats = features or [c for c in df_ref.columns
                         if c in df_new.columns and pd.api.types.is_numeric_dtype(df_ref[c])]
    rows = [{"feature": f, "psi": psi(df_ref[f], df_new[f])} for f in feats]
    t = pd.DataFrame(rows).sort_values("psi", ascending=False).reset_index(drop=True)
    t["status"] = pd.cut(t["psi"], [-np.inf, 0.1, 0.25, np.inf],
                         labels=["stable", "moderate", "shifted"])
    return t
```

Ten quantile bins of the earlier week; duplicate edges are merged; fewer than 3 distinct edges -> PSI 0.0.
`pd.cut` bins are right-closed: <= 0.1 stable, (0.1, 0.25] moderate, > 0.25 shifted.

**Daily budget loop** (verbatim, orion_ew/monitoring.py:run, lines 88-106):

```python
    for d in day_list:
        s = snapshot(store, model, hosts, d, devices)
        t, edge = M.capacity_tiers(s["risk"].to_numpy(), known_on(inc, hosts, d))
        t = np.where(s["ok"], t, "Not scored")
        budget = [n for n, _ in C.ALERT_CAPACITY]
        alert = set(np.array(hosts)[np.isin(t, budget)])
        row = {"date": F.from_day(d).date(), "scored": int(s["ok"].sum()),
               "fleet_scored": float(w[s["ok"].to_numpy()].sum()), "mean_risk": float(s["risk"].mean()),
               "edge_risk": edge, "new_alerts": len(alert - prev) if prev else np.nan}
        for name, n in C.ALERT_CAPACITY:
            row[f"edge_{name}"] = float(np.sort(s.loc[np.isin(t, budget[:budget.index(name) + 1]), "risk"])[0])
        row[C.KNOWN_PROBLEM] = int((t == C.KNOWN_PROBLEM).sum())
        row["fleet_above_edge"] = float(w[(s["risk"] >= edge).to_numpy() & is_ctrl].sum())
        daily.append(row)
        prev = alert
        if F.from_day(d).weekday() == 6:   # Sunday = week end
            iso = F.from_day(d).isocalendar()
            snaps[f"{iso.year}-W{iso.week:02d}"] = s[s["ok"]]
```

**Latest written output** (outputs/monitoring/report.md, generated 2026-10-10T14:35:22, latest day 2026-10-09):
status WATCH; 2 features shifted in 2026-W39 -> 2026-W40 (event_netoutage_std, event_netoutage_slope); score PSI
0.003 for both pairs. outputs/monitoring/freshness.csv: all four Orion tables last day 2026-10-09 (0 days behind);
SNOW last ticket 2026-10-10 (-1 days behind).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/monitoring.py:193-195 | Report text says "The deployed model was trained on these weeks". The scored days (2026-09-19 to 2026-10-09 in the latest report) are all after `C.LABEL_END` (2026-09-13), so the model never saw them. The sentence is wrong; the conclusion (no performance here) still holds because these weeks have no labels yet. |
| 2 | Medium | orion_ew/monitoring.py:43-47 vs predict.py:69-77 | `known_on` uses only "ticket opened in the last 15 days"; predict.py also marks hosts with any ticket in an active state as known. The docstring calls this "the alert list's 'known problem' rule", but monitored budgets and edges are computed on a different known set from the one the product uses. |
| 3 | Medium | orion_ew/monitoring.py:157 | Staleness alarm only checks sources whose name starts with "device": `application_crash_daily_log` and ServiceNow can be any number of days late without raising ACT. |
| 4 | Medium | orion_ew/evaluation.py:611-613 | For zero-heavy count features (crashes, events), the 10 quantile edges collapse; with fewer than 3 distinct edges PSI is forced to 0.0 ("stable") even if the new week has many non-zero values. Drift in rare-event features can be hidden. |
| 5 | Low | orion_ew/monitoring.py:104-106, 110-113 | Consecutive Sunday windows (18 days each) overlap by 11 days, so week-over-week PSI is damped by construction; thresholds 0.1 / 0.25 come from the credit-scoring convention for independent samples. |
| 6 | Low | orion_ew/monitoring.py:125-128 | Calibration uses the locked-week export (`w37_predictions.parquet`) from the evaluation model trained on earlier weeks, not the deployed model, and never changes until a new week is labelled. `sorted(glob)[-1]` is lexicographic (a future `w4_...` would sort after `w37_...`) and raises `IndexError` if no file exists. |
| 7 | Low | orion_ew/monitoring.py:99 | `np.sort(...)[0]` raises `IndexError` on a day where a tier is empty (tiny or demo data). |
| 8 | Low | orion_ew/monitoring.py:51 | `freshness` loads the whole telemetry parquet with all columns; `raw_weekly` reads it again. Memory heavy for a daily step. |
| 9 | Low | orion_ew/monitoring.py:27 | `DAYS = 21` is hard-coded; scoring 21 days x all devices with a 2000-tree model makes this the heaviest daily step. |

**Could not verify:**
- Whether `TelemetryStore` already excludes virtual hosts (affects the fleet weight denominator at line 82).
- The `calibration_report` binning (orion_ew/evaluation.py line 392, covered in Part 2).

### orion_ew/feedback.py

**Header.** 73 lines (read in full, lines 1-73), last modified 2026-10-10. The engineer feedback loop: appends
verdicts from the dashboard to a JSON-lines log, loads them, turns the latest verdict per device into training
rows, and filters those rows (`usable`) so that only new confirmed positives are trained on.

**Where it fits.** Used at step `features` of run_pipeline.py (line 79: `feedback.training_rows()` passed to
`features.build_training_set`, which calls `FB.usable` at orion_ew/features.py lines 206-210), by
orion_ew/memory.py:feedback_cases (`FB.load`, line 517), by dashboard/views/device.py (`VERDICTS`, `record`,
`load`, lines 201-211) and dashboard/views/feedback_loop.py (`load`, `LEARNABLE`, `VERDICTS`), and by
orion_ew/feedback_sim.py (`LEARNABLE`, `usable`). Calls only `json`, `datetime`, `pandas`, `config`.

**Reads / writes.** Appends to and reads `artifacts/feedback.jsonl` (`C.FEEDBACK`). The file does not exist today
(artifacts/ listing), so the loop has not run in production: `training_rows()` returns `None` and no feedback rows
are in the current training set or memory.

**Constants and config used.** `VERDICTS` (18: "Confirmed issue", "False alarm", "Already fixed", "Needs
follow-up"), `LEARNABLE` (19: Confirmed -> 1, False alarm -> 0), `TRAINED` (20, {"Confirmed issue"} - not referenced
anywhere), `C.GAP` (3), `C.ARTIFACTS`, `C.FEEDBACK`. Hard-coded: note cut at 500 characters (line 27), default
`user="engineer"` (23).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `record(host, verdict, note, alert, user="engineer", root_cause=None)` (23-32) | Appends one JSON line: time stamp, host, verdict, note (<= 500 chars), user, root cause, and the alert's risk, tier, likely issue, pattern and `window_end` (date part). | -> entry dict | creates `artifacts/`; appends to the log | dashboard/views/device.py line 208 |
| `load()` (35-42) | Reads the log into a DataFrame with parsed `ts`; empty frame with the expected columns if the file is missing. | -> DataFrame | file read | `training_rows`, memory.py, dashboard |
| `training_rows()` (45-60) | Keeps verdicts in `LEARNABLE`, takes the latest per host, and builds training-schema rows: `ref_date = window_end + GAP` (so features end on the reviewed `window_end`), labels 1 / 0, issue from the alert if confirmed, `source = "feedback"`. | -> DataFrame or None | file read | run_pipeline.py |
| `usable(fb, ticket_hosts)` (63-73) | Drops false alarms (label 0) and confirmations on devices that are already device-health training positives; returns kept rows and drop counts. | -> (rows, dict) | none | features.build_training_set, feedback_sim.py |

**usable() rules** (verbatim, orion_ew/feedback.py:usable, lines 63-73):

```python
def usable(fb, ticket_hosts):
    """Keep only feedback rows that add a new positive. Returns (rows, {reason: dropped}).

    ticket_hosts: devices already in training as device-health positives (their ticket is the label).
    """
    if fb is None or fb.empty:
        return fb, {}
    neg = fb["label_hw"] == 0
    dup = ~neg & fb["host"].isin(ticket_hosts)
    return fb[~neg & ~dup], {"false alarm (tracked, not trained on)": int(neg.sum()),
                             "confirmed, device already a training positive": int(dup.sum())}
```

**Window geometry** (verbatim, orion_ew/feedback.py:training_rows, lines 51-60):

```python
    fb = fb.sort_values("ts").groupby("host").tail(1)
    label = fb["verdict"].map(LEARNABLE)
    return pd.DataFrame({
        "host": fb["host"].values,
        # Same window geometry as training: features end GAP days before ref_date.
        "ref_date": pd.to_datetime(fb["window_end"]).values + pd.Timedelta(days=C.GAP),
        "label_any": label.values, "label_hw": label.values,
        "issue_type": fb["likely_issue"].where(label == 1, "None").fillna("Other").values,
        "resolution": "Unresolved / other", "incident_number": "", "source": "feedback",
    })
```

**Leak guard.** orion_ew/model.py:time_split (lines 39-44) never puts `source == "feedback"` rows in the held-out
week, so feedback cannot inflate the reported test metrics. Feedback rows are not capped by `C.LABEL_END`
(they are appended after the ticket cap in features.py lines 186-187, 206-210).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/feedback.py:45-60, 63-73 | Only confirmed positives are trained on, and they come from alert windows dated after `LABEL_END`, while controls get reference dates sampled from ticket dates up to `LABEL_END` (features.py lines 200-204). Positives-only from a later period can make the model learn calendar drift (e.g. the event_netoutage shift in the monitoring report) as risk. They are also the model's own top-ranked devices (selection bias). The docstring discusses the bias of adding negatives but not this one. |
| 2 | Low | orion_ew/feedback.py:51 | "Latest verdict per host" means a later False alarm silently cancels an earlier Confirmed on the same host (the latest row is then dropped by `usable`). |
| 3 | Low | orion_ew/feedback.py:58 vs graph.py:24 | A confirmed alert's `issue_type` is the alert's `likely_issue`, which predict.py sets to "Unknown" unless disk >= 90%. "Unknown" is not in `graph.UNKNOWN`, so it would be counted as a real issue type in pattern mining and flow edges. |
| 4 | Low | orion_ew/feedback.py:20 | `TRAINED` is dead: nothing reads it; the rule lives in `usable` as `label_hw == 0`. |
| 5 | Low | orion_ew/feedback.py:23-32 | Raw host, free-text note and user are stored unanonymised; appends are not locked (two dashboard sessions could interleave lines). |
| 6 | Low | orion_ew/feedback.py:40-42 | A log with only blank lines gives an empty frame without a `ts` column -> `KeyError`; a malformed line raises. No schema check. |

**Could not verify:**
- The effect of note 1 in practice: no feedback exists yet; feedback_sim.py (next section) is the only evidence.

### orion_ew/feedback_sim.py

**Header.** 163 lines (read in full, lines 1-163), last modified 2026-10-10. Thesis study T38: simulates one round of
engineer feedback with real outcomes as verdicts and measures whether retraining with those verdicts (all rows, or
only rows kept by `feedback.usable`, "P1") changes the next week's alert quality, against retraining noise.

**Where it fits.** Study, not a pipeline step. Run by `python3 -m orion_ew.feedback_sim` and by
scripts/regenerate_results.py (lines 26 and 31). Nothing imports its functions. Calls `backtest.train_as_of`,
`backtest.population`, `backtest._stats` (orion_ew/backtest.py, not in this part), `model.model_x` /
`calibrated_fit`, `feedback.LEARNABLE` / `usable`, `evaluation._md`, `features.TelemetryStore`.

**Reads / writes.**

| Direction | Path |
|---|---|
| reads | `artifacts/training_set.parquet`, `artifacts/devices.parquet`, `artifacts/incidents.parquet` (`host`, `opened_at`, `is_hardware`), telemetry store |
| writes | `outputs/thesis/results/feedback_sim_reviews.csv` (line 112), `outputs/thesis/results/feedback_sim.csv` (113), `outputs/thesis/results/feedback_sim.md` (159) |

**Constants and config used.** `REVIEW_AT` 2026-08-30, `SCORE_AT` 2026-09-06, `HORIZON` 7 days (line 25, dates
hard-coded in the module, not in config), `REVIEWED = (0, 35, 70, 140)` (26: 0 / 5 / 10 / 20 a day for a week),
`N_BOOT = 2000` (27), `N_SHUFFLE = 10` (28), `CAP = 10` alerts a day (29), `RESULTS = outputs/thesis/results` (24).
Config: `C.RANDOM_STATE` (42), `C.GAP` (3), production `C.PREDICTOR` (2000 trees, because the module does not set
`ORION_IGNORE_TUNED`).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `run(log=print, n_boot=2000)` (32-116) | (1) Model as of 30 Aug scores the population; top-N "new" devices are reviewed; verdict = device-health ticket within 7 days. (2) Model as of 6 Sep retrained with no feedback, with all N verdict rows, and with only `usable` rows; plus 10 "noise" retrains each dropping 3 random healthy rows (seeds 142-151). (3) All arms score the same evaluation devices (never trained on, never reviewed: top 140 reviewed hosts excluded for every arm); paired stratified bootstrap (seed 42, strata = label x control flag) of ROC-AUC, PR-AUC and precision at 10 a day on sample and fleet scale; `beyond_noise` = p < 0.05 and difference outside the noise range. | -> results DataFrame | writes 2 CSVs + md; ~17 fits of the 2000-tree calibrated model | `__main__`, regenerate_results.py |
| `write_md(review, out, noise_t, info, n_eval, pos, n_train, pos_train, n_boot)` (119-159) | Writes the T38 report: review rounds, effect table, noise table and fixed "Reading" bullets. | | writes md | `run` |

**Simulated feedback through usable()** (verbatim, orion_ew/feedback_sim.py:run, lines 68-76):

```python
    for n in REVIEWED[1:]:
        rev = np.array(order[:n])
        fb = pd.DataFrame({"host": h1[rev], "label_hw": y1[rev], "row": rev,
                           "ref_date": REVIEW_AT + pd.Timedelta(days=C.GAP)})
        kept, dropped = FB.usable(fb, pos_hosts)
        for variant, use in (("all rows (before P1)", rev), ("P1 filter", kept["row"].to_numpy())):
            xf, yf = (np.vstack([x0, x1[use]]), np.r_[y0, y1[use]]) if len(use) else (x0, y0)
            arms[(n, variant)] = M.calibrated_fit(xf, yf)[0].score(x2)
```

**Leak guard.** Verdict tickets (31 Aug - 6 Sep) are all known by the retrain date (6 Sep); evaluation tickets are
7-13 Sep, inside `C.LABEL_END` (13 Sep); evaluated devices exclude training controls and all reviewed devices.
No future information enters the retrain.

**Results as written** (outputs/thesis/results/feedback_sim.md): retrain on 8,522 rows (615 positives); 12,882
evaluation devices (313 device-health tickets). Review rounds: 35 / 70 / 140 reviewed -> 4 / 7 / 16 confirmed,
review precision 0.114 / 0.100 / 0.114, **rows used after P1 filter 0 / 0 / 0** (all confirmed devices were already
training positives). Before P1, 140 reviews: fleet precision@10/day -0.0549 (CI -0.2286 to -0.0170, p 0.012,
beyond noise); fleet PR-AUC -0.0082 (p 0.035, beyond noise).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/feedback_sim.py:4-6, 72-75 | By construction a "Confirmed" device filed a device-health ticket by 6 Sep, so it is already a training positive at the retrain; `usable` therefore keeps 0 rows in every round (written result), and the P1 arm is the no-feedback model refitted on identical data (diff exactly +0.0000, CI 0 to 0). The study can show the harm of the pre-P1 rule, not any benefit of P1. |
| 2 | Medium | orion_ew/feedback_sim.py:155-156 | Fixed report text says "the P1 arms add 1-2" rows; the written results show 0. Stale sentence. The bullet "with P1 it disappears" is true only because P1 adds nothing. |
| 3 | Low | orion_ew/feedback_sim.py:62-66 | Retraining noise uses 10 perturbed refits; the code's own report (line 155-157) admits this is too few to bound the noise tail, yet `beyond_noise` is used as the decision rule. |
| 4 | Low | orion_ew/feedback_sim.py:25 | Review / score dates are module literals; they are tied to `C.LABEL_END` (13 Sep) only by hand. A later label cap or data pull silently keeps the old dates. |
| 5 | Low | orion_ew/feedback_sim.py:79, 92-93 | Uses the private `BT._stats` across modules. |
| 6 | Low | orion_ew/feedback_sim.py:46-47 | `verdict` mapping inverts `LEARNABLE` with two list lookups; correct but opaque. |
| 7 | Low | orion_ew/feedback_sim.py:6-8 | Docstring says feedback features are built "exactly as feedback.training_rows() builds them"; the sim uses `x1` from `BT.population` at `REVIEW_AT`, which matches only if that window ends on `REVIEW_AT` (not checked here). |

**Could not verify:**
- `backtest.population` window end and the meaning of `c2` (control flag) used in the strata (orion_ew/backtest.py not in
  this part).

### orion_ew/model_card.py

**Header.** 269 lines (read in full, lines 1-269), last modified 2026-10-10. Thesis item T39 and pipeline step
"card": builds a Mitchell-et-al. model card from the saved thesis results, adds it as a `model_card` section to
`artifacts/model_card.json`, and renders `outputs/thesis/model_card.md`.

**Where it fits.** Step `card` of run_pipeline.py (lines 58-70): it first runs `reports.rq1_core()` (and
`reports.capacity()` if missing), and runs `model_card.run()` only when `backtest.json`, `lead_time.csv`,
`stability.csv` and `permutation_importance_metrics.csv` exist. Also run by scripts/regenerate_results.py (line 26)
and `python3 -m orion_ew.model_card`. Calls `model.load_card`, `model.CAL.NAMES`, `evaluation._md`, `git` via
`subprocess`.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/model_card.json` (`C.MODEL_CARD`) | `build`, `run` |
| reads | `outputs/thesis/results/rq1_core.json`, `capacity.csv`, `backtest.json`, `lead_time.csv`, `stability.csv`, `permutation_importance_metrics.csv`, optional `shap_signals.csv` | `build` lines 45-56 |
| reads | `artifacts/training_set.parquet` (weekly counts) | `build` |
| writes | `artifacts/model_card.json` (whole card rewritten with a `model_card` key) | `build` line 176 |
| writes | `outputs/thesis/model_card.md` | `render` line 257 |

**Constants and config used.** `RES = outputs/thesis/results` (20), `OUT_MD = outputs/thesis/model_card.md` (21).
Config: `C.FEATURE_COLS` (135), `C.PROFILE_COLS` (4), `C.LOOKBACK - C.GAP` (18), `C.ALERT_CAPACITY`,
`C.DISK_FULL_PCT` (90), `C.MIN_COVERAGE` (14), `C.CALIBRATION["method"]` (platt). Hard-coded in card text (not
read from results): "814 of 74,652 device-health tickets ... 501 become training positives" (120-121), "10,000
randomly drawn Orion devices" (118), "devices with < 7 days are not scored" (108), "Only 3 weeks of data" (141),
"about 0.60 (M1)" (151), "about 0.68 ... about 0.57 (M3)" (154), "about 0.55, T20" (158), "15 Orion metrics x 9
statistics" (80-81), baseline key `'delong_p_vs_Model (Extra Trees)'` (197), AUC tolerance `1e-9` (48).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers |
|---|---|---|---|---|
| `_git()` (24-32) | Short commit hash, with "+uncommitted changes" if the work tree is dirty; "unknown" on error. | -> str | runs `git` | `build` |
| `_ci(d, k, lo, hi, f)` (35-40) | Formats "value (low-high)", or "n/a". | -> str | none | `render` |
| `build()` (43-177) | Loads the pipeline card and the results files; asserts the card's hw AUC equals `rq1_core.json` (< 1e-9); assembles model details, intended use, out of scope, factors, training / evaluation data, sample and fleet metrics, baselines, backtests (group "new"), lead time, stability, calibration, subgroups, issue types, permutation and Shapley explanations, limitations and ethics; writes the card back. | -> dict | rewrites `artifacts/model_card.json` | `run` |
| `render(mc)` (180-257) | Turns the dict into markdown tables (precision at k, budget tiers, capacity, baselines with DeLong p, backtests, lead time 1/3/7/14, subgroups, issue types, top-6 permutation signals) and text. | -> None | writes md | `run` |
| `run(log=print)` (260-265) | `build` then `render`; logs the version. | -> dict | as above | run_pipeline.py, regenerate_results.py |

**Consistency guard** (verbatim, orion_ew/model_card.py:build, lines 43-49):

```python
def build():
    card = M.load_card()
    hw = card["targets"][M.PRIMARY]
    rq1 = json.loads((RES / "rq1_core.json").read_text())
    gap = abs(hw["auc"] - rq1["roc_auc"]["value"])
    assert gap < 1e-9, (f"model_card.json AUC {hw['auc']:.4f} != rq1_core {rq1['roc_auc']['value']:.4f}: rerun "
                        "reports.rq1_core() after the pipeline")
```

**Card text vs artifacts** (artifacts/model_card.json, `generated_at` 2026-10-10T13:54:06; `model_card` section
generated 2026-10-10T15:08:13, version suffix "+uncommitted changes"):

| Card statement (line) | Artifact value | Match |
|---|---|---|
| "devices with < 7 days are not scored" (108) | `window.min_coverage_days` 14; `out_of_scope` (line 103) correctly uses `C.MIN_COVERAGE` = 14 | **No** (stale default 7) |
| "10,000 randomly drawn Orion devices" (118) | `data.devices_in_training` 12719, `devices_with_ticket` 4482 -> 8,237 rows with no ticket | **No** (10,000 is the pull size, not the training negatives) |
| "501 become training positives" (120-121) | `data.device_health_tickets` 949 | **No** |
| "Every setting chosen by tuning studies 1-11" (89) | `params.clf__n_estimators` 2000 = `STABLE_TREES`, not a tuned value (tuned_params says 400) | **No** |
| "Fleet precision is about {x:.0%} at 100 alerts a day" (146) | fleet capacity row at 100 / day: precision 0.0552150751247833 -> "6%" | Yes (computed) |

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/model_card.py:2-4 vs 108, 118-121, 141, 151-158 | Docstring promises "Every number comes from outputs/thesis/results/"; many numbers are literals in the text. Three of them disagree with the current artifacts (table above: 7 vs 14 days, 10,000 vs 8,237 negatives, 501 vs 949 positives). The M1 / M3 / T20 figures were not traced in this pass. |
| 2 | Medium | orion_ew/model_card.py:89 vs config.py:169-176 | "How chosen: every setting chosen by tuning studies" sits next to `n_estimators=2000`, which is a fixed production override (P12), not a tuning result. |
| 3 | Medium | orion_ew/model_card.py:176 | `build` rewrites the production `artifacts/model_card.json` that predict.py and triage.py read. A failure mid-way is unlikely (single `json.dump`), but the thesis step mutates a runtime artifact. |
| 4 | Low | orion_ew/model_card.py:197 | DeLong p column looks up the literal key `'delong_p_vs_Model (Extra Trees)'`; if the algorithm name changes, every p prints "nan" silently. |
| 5 | Low | orion_ew/model_card.py:146 | `.iat[0]` raises `IndexError` if `capacity.csv` has no fleet row at 100 a day. |
| 6 | Low | orion_ew/model_card.py:48 | Guard is an `assert` (dropped under `python -O`); it checks only the hw ROC-AUC, not PR-AUC, tiers or calibration. |
| 7 | Low | orion_ew/model_card.py:77 | The version string records "+uncommitted changes" for the current card, so the code that produced it cannot be recovered from git alone. |
| 8 | Low | orion_ew/model_card.py:55 | Shapley table comes from `shap_signals.csv`, which the daily `shapley` step overwrites (see shapley note 3); the card's explanation section changes with each pipeline run. |

**Could not verify:**
- The literal figures "814 of 74,652", "about 0.60 (M1)", "about 0.68 / 0.57 (M3)", "about 0.55 (T20)" against
  results files (not searched in this pass).
- Whether `outputs/thesis/model_card.md` on disk was rendered from the current `artifacts/model_card.json`.

## Part 4 - evaluation and research modules (backtests, ablation, importance, M1, M3, M5, M8, F6, issue type, root cause, retrieval)

Reference dates for the "stale result" checks in this part: `artifacts/model.joblib` 2026-10-10 14:01,
`artifacts/tuned_params.json` 2026-10-10 13:51 (`generated_at` 2026-10-10T13:51:44). Settings in force (config.py
defaults overridden by tuned_params.json): `LOOKBACK` 21 (default 30), `MIN_COVERAGE` 14 (default 7), `GAP` 3
(not tuned), predictor Extra Trees with `n_estimators` raised to `STABLE_TREES` = 2000 (tuned value 400),
`max_depth` None, `min_samples_leaf` 5, `class_weight` balanced; `CALIBRATION` {method "platt", tiers "bootstrap"}
(default none / cumulative); `PROFILE` True (default False); `ONSET` False; `LABEL_END` 2026-09-13;
`OTHER_TICKETS_AS_NEGATIVES` (D11) True; `EXCLUDE_VIRTUAL` (D10) True; `RANDOM_STATE` 42.

### orion_ew/backtest.py

**Header.** 267 lines (read in full, lines 1-267), last modified 2026-10-10 (15:31). T20 prospective backtest:
for each Sunday as-of date S, train only on rows with reference date <= S, score every monitored device with the
window ending on S, and check who files a device-health ticket in the next 7 or 14 days.

Result files (all in `outputs/thesis/results/`, all modified 2026-10-10 14:13): `backtest.md`, `backtest.json`,
`backtest_summary.csv`, `backtest_capacity.csv`, `backtest_topk.csv`, `backtest_tiers.csv`. They are newer than
the model (14:01) and tuned params (13:51). The code file itself (15:31) is newer than its results: the results
may not match the current code (what changed could not be checked).

**Where it fits.** Thesis task T20 (THESIS_STATUS.md line 35; limitations L1, L2, L5, L9). Called by
scripts/regenerate_results.py:steps (line 29, step "backtest") - so also by scripts/freeze_results.py step 1
("regenerate"); by `python3 -m orion_ew.backtest`. orion_ew/feedback_sim.py reuses `train_as_of`, `population` and
`_stats` (lines 41-98). Readers of its outputs: orion_ew/model_card.py (line 51, `backtest.json`),
dashboard/views/performance.py (lines 218-227, backtest table), scripts/regenerate_results.py:headline (lines 43-47,
changelog). Calls: orion_ew/model.py (`target_frame`, `model_x`, `calibrated_fit`), orion_ew/features.py
(`TelemetryStore`, `feature_matrix`, `profile_codes`, `label_last_day`, `virtual_hosts`, `to_day`, `from_day`),
orion_ew/calibration.py:cutoffs, orion_ew/baselines.py:scores, orion_ew/evaluation.py (`wilson_ci`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/telemetry.parquet` (via `F.TelemetryStore`, virtual machines dropped) | `run` |
| reads | `artifacts/training_set.parquet` (`C.TRAINING_SET`) | `run` |
| reads | `artifacts/devices.parquet` (`C.DEVICES`, de-duplicated by host) | `run`, `F.virtual_hosts` |
| reads | `artifacts/incidents.parquet` (`C.INCIDENTS`; columns host, opened_at, is_hardware) | `run` |
| writes | `outputs/thesis/results/backtest_{summary,capacity,topk,tiers}.csv` | `run` |
| writes | `outputs/thesis/results/backtest.json` (populations + summary rows) | `run` |
| writes | `outputs/thesis/results/backtest.md` | `write_md` |

**Constants and config used.** Config: `C.LOOKBACK` (21), `C.GAP` (3), `C.MIN_COVERAGE` (14), `C.EXCLUDE_VIRTUAL`,
`C.FLEET_NO_TICKET_DEVICES` (367,084 - 2,781), `C.PROFILE`, `C.FEATURE_COLS`, `C.CALIBRATION["tiers"]`
("bootstrap"), `C.RANDOM_STATE` (42), `C.LABEL_END` (through `F.label_last_day`). Module constants, all hard-coded
and not in config: `HORIZONS` (7, 14), `KNOWN_DAYS` 14 (equal to `C.RECENT_TICKET_DAYS` by value only),
`MIN_TRAIN_POS` 50, `KS` (10, 25, 50, 100, 200), `CAPACITY` (5, 10, 20, 50, 100 alerts a day), `N_BOOT` 2000,
`GROUPS`, `BASELINES`, the A/B tag map `{7: "A", 14: "B"}` (line 146), and "2000" typed into the report text.

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `plans(train, last_day)` (40-48) | Lists (S, h) pairs: every Sunday from the first reference date to the last label day, for h in 7 and 14, kept when the label window S+1..S+h ends by `last_day` and at least 50 device-health ticket rows have `ref_date <= S`. | training frame, last label day (int) -> list of (Timestamp, int) | none | `run` |
| `train_as_of(train, s)` (51-55) | Keeps non-feedback rows with `ref_date <= S`, applies the device-health target (`M.target_frame`, D11 keeps other-ticket rows as negatives), fits the calibrated production predictor (`M.calibrated_fit`: Extra Trees 2000 + Platt on inner out-of-fold scores). | training frame, date -> (calibrated model, training rows, labels, out-of-fold calibrated scores) | model fit (seeded inside estimators / calibration) | `run`, feedback_sim |
| `population(store, inc, devices, trained_hosts, s, h)` (58-87) | Builds the scored set: all ticket hosts in the store plus control hosts not ticketed; features for the window ending on S; keeps coverage >= `MIN_COVERAGE` and drops `trained_hosts`. Labels = device-health ticket opened in (S, S+h]. Groups: `known` (device-health ticket in (S-14, S]), `older` (only earlier ones, dropped later), `new`. Fleet weight: 1 per ticket device, `1/frac` per control, where `frac` = scored controls / (no-ticket fleet x eligible share). | store, incidents, devices, trained hosts, S, h -> (hosts, model input, feature frame, y, group, weight, is_ctrl, info dict) | none | `run`, feedback_sim |
| `_stats(y, p, w, budgets, ks)` (90-100) | One vector: weighted ROC-AUC, weighted PR-AUC, precision and recall at each cumulative-weight budget, then at each top-k. Order by score with a stable sort (ties keep row order). NaN AUCs when only one class. | arrays -> 1-D array | none | `assess`, feedback_sim |
| `assess(y, p, w, strata, h, n_boot=N_BOOT)` (103-114) | Point values of `_stats` with budgets = alerts a day x h; when `n_boot` and >= 5 positives, a stratified bootstrap (resample inside each stratum) gives 2.5 / 97.5 percentiles. Model is not refitted. | -> (point, low, high) | randomness: `default_rng(42)` per call | `run` |
| `tier_rows(y, p, w, tiers, h)` (117-130) | Applies the probability tier cut-offs as disjoint bands (highest first): devices, true positives, precision with Wilson CI, recall, alerts a day, fleet precision and fleet alerts a day. Tiers with a `None` cut-off are skipped. | -> list of dict | none | `run` |
| `run(log=print, n_boot=N_BOOT)` (133-203) | Loads data, builds the plan list, then per (S, h): trains as of S; treats only training rows with `source == "control"` as trained; builds the population; scores; computes tier cut-offs from the training out-of-fold scores; fits the baselines on the as-of training rows; for groups `new` and `known` and scales `sample` / `fleet` collects summary, capacity, top-k and tier rows (bootstrap CIs only for `new`; baseline AUCs only for `new`). Writes the 4 CSVs, the JSON and the markdown. | -> dict of 4 DataFrames | writes 6 files; log lines | regenerate_results, `__main__` |
| `_ci(v, lo, hi, fmt)` (206-209) | Formats "value (low-high)", "n/a" for NaN value. | -> str | none | `write_md` |
| `write_md(t, info)` (212-263) | Builds `backtest.md`: method bullets, populations, ranking with CIs, baselines (point only), precision at capacity, top-k, tiers (new group). | tables, info -> none | writes `backtest.md` | `run` |
| `__main__` (266-267) | `run()`. | | | CLI |

**As-of training and the scoring population** (verbatim, orion_ew/backtest.py:train_as_of and population,
lines 51-81):

```python
def train_as_of(train, s):
    df, label = M.target_frame(train[(train["source"] != "feedback") & (train["ref_date"] <= s)], "hw")
    x, y = M.model_x(df), df[label].to_numpy()
    cm, _, learn = M.calibrated_fit(x, y)
    return cm, df, y, learn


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
    older = set(hwd.loc[hwd["d"] <= s - pd.Timedelta(days=KNOWN_DAYS), "host"]) - known
    group = np.where(np.isin(hosts, list(known)), "known", np.where(np.isin(hosts, list(older)), "older", "new"))
    n_ctrl = int(is_ctrl.sum())
    frac = n_ctrl / (C.FLEET_NO_TICKET_DEVICES * eligible_share) if C.FLEET_NO_TICKET_DEVICES else None
```

Window: `feature_matrix(..., [day], C.LOOKBACK - C.GAP)` uses days `day - 18 .. day` (19 calendar days), so the
scoring window ends ON the as-of day, while training windows end 3 days before each reference date
(orion_ew/features.py:build_training_set, line `end_days = [to_day(r) - C.GAP ...]`). This matches the product
(score today, predict tickets after today).

**Which devices count as "trained"** (verbatim, orion_ew/backtest.py:run, lines 150-152):

```python
        cm, tr_df, y_learn, learn = train_as_of(train, s)
        trained = set(tr_df.loc[tr_df["source"] == "control", "host"])
        hosts, xm, feat, y, group, w, is_ctrl, info = population(store, inc, devices, trained, s, h)
```

Only controls are removed. Under D11 the as-of training set also holds other-ticket devices (`source ==
"incident"`, `label_hw == 0`, ticket opened <= S); they stay in the scored `new` group. The report text "No device
is both trained on and scored" (write_md, and docstring lines 6-7) is therefore not true for them.

**Bootstrap** (verbatim, orion_ew/backtest.py:assess, lines 103-114):

```python
def assess(y, p, w, strata, h, n_boot=N_BOOT):
    """Point estimates + stratified-bootstrap 95% CIs for every _stats() entry."""
    budgets = np.array(CAPACITY) * h
    point = _stats(y, p, w, budgets, KS)
    lo = hi = np.full(len(point), np.nan)
    if n_boot and y.sum() >= 5:
        rng = np.random.default_rng(C.RANDOM_STATE)
        cells = [np.flatnonzero(strata == v) for v in np.unique(strata)]
        boots = np.array([_stats(y[i], p[i], w[i], budgets, KS) for i in (
            np.concatenate([rng.choice(c, len(c)) for c in cells]) for _ in range(n_boot))])
        lo, hi = np.nanpercentile(boots, [2.5, 97.5], axis=0)
    return point, lo, hi
```

`strata = y * 2 + is_ctrl` (line 160): label x pool, so each resample keeps the number of positives and of controls.

**Results as written** (outputs/thesis/results/backtest.md, "Ranking", group `new`, scale `fleet`): 30 Aug +7d
ROC-AUC 0.753 (0.729-0.777); A: 06 Sep +7d 0.745 (0.718-0.771); B: 30 Aug +14d 0.755 (0.736-0.773). Populations:
3,020 / 8,522 / 3,020 training rows; 10,697 / 10,839 / 10,697 ticket devices scored; 6,249 / 2,783 / 6,249 controls
scored; 0 older-ticket devices excluded in all three. These match THESIS_STATUS.md line 178 ("backtests 0.753 /
0.745 / 0.755"); line 196 quotes the earlier 0.756 / 0.752 / 0.757.

**Leak guards.** (1) Training rows `ref_date <= S` (line 52). (2) Label day cap `F.label_last_day` = min(last
telemetry day, `LABEL_END`) in `plans` (line 46). (3) Trained controls removed from scoring (line 71). (4) Feedback
rows excluded (line 52). Gaps: see notes 1-3.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/backtest.py:151, 71; text lines 6-7 and `write_md` | Only controls are treated as "trained". D11 other-ticket devices with a ticket on or before S are training negatives and are also scored in `new` (always as label 0). The model has seen them, which can make the backtest look better. The report sentence "No device is both trained on and scored" is wrong since D11. Size of the effect not measured. |
| 2 | Medium | orion_ew/backtest.py:52 with orion_ew/features.py:build_training_set | Row selection uses future knowledge. A device-health device is referenced at its first device-health ticket (D11), so a device with an other ticket before S and a device-health ticket after S is missing from the as-of training set instead of being a negative. Controls are hosts with no ticket at any time in the download, so scored controls are known-clean by construction. |
| 3 | Medium | settings via orion_ew/config.py:165-195 | "As it would have run" holds for data, not for settings. Window 21/14, Extra Trees, profile features, Platt, D10 and D11 were chosen on 9-10 Oct using W35/W36 (selection) labels. The 30 Aug +7d label window (31 Aug-6 Sep) is W36, a selection week; A and B label windows include W37, the locked week. |
| 4 | Medium | orion_ew/backtest.py:117-130, 154, 260 | Tiers use probability cut-offs from `C.TIER_PRECISION` (Critical 0.80 / High 0.60 / Elevated 0.40) with the "bootstrap" method. Since P2 the product uses alert budgets (`C.ALERT_CAPACITY`, High 10 / Elevated 50 a day), so the sentence "cut-offs as in the product" is stale. |
| 5 | Low | orion_ew/backtest.py:92 | Stable sort keeps row order on tied scores; ticket devices (all positives) come first (line 63), so ties favour positives. evaluation.py:_desc_order (lines 257-261) fixed this with a seeded random tie-break (B2), but this file and its user feedback_sim keep their own copy. Duplicated logic with evaluation.precision_at_k / precision_at_capacity. With 2,000 trees exact ties are probably rare. |
| 6 | Low | orion_ew/config.py:135-136 used at backtest.py:80 | `FLEET_TICKET_DEVICES` = 2,781 ("the incident download") is stale: this backtest scores 10,697-10,839 ticket devices at weight 1 (backtest.md "Populations"). The no-ticket fleet (367,084 - 2,781) therefore also counts those ~8,000 extra ticket devices, which are now counted twice. Small (about 2%) but systematic. |
| 7 | Low | orion_ew/backtest.py:168 | `known` group gets no CIs (`n_boot` 0) and no baselines; its `fleet` rows equal its `sample` rows (all weights 1), so the ranking table repeats them. |
| 8 | Low | orion_ew/backtest.py:94 | A budget larger than the population is clipped silently to the last row. Not reached with current sizes (sample max 100 x 14 = 1,400 rows). |
| 9 | Low | orion_ew/backtest.py:109-112 | Bootstrap is over the scored devices only; the model is not refitted, so CIs leave out training variance. Seeded (42). |
| 10 | Low | orion_ew/backtest.py:247 (report text) | "Fleet CIs are a stratified bootstrap (2000)" is typed in; it stays "2000" if `n_boot` is changed. |
| 11 | Low | file dates | Code modified 2026-10-10 15:31, results 14:13: the results came from an earlier version of the code. |

**Could not verify:**
- How many other-ticket training negatives are scored per backtest, and how much they lift the AUC (note 1).
- What changed in orion_ew/backtest.py between 14:13 and 15:31 on 10 Oct (note 11).

### orion_ew/ablation.py

**Header.** 160 lines (read in full, lines 1-160), last modified 2026-10-10 (15:31). T22 ablation: retrains the
production predictor without groups of input columns (profile, levels, trends, CUSUM, 4 metric families, each of
15 metrics) and measures the change in ROC-AUC and PR-AUC against the full model on the same rows.

Result files: `outputs/thesis/results/ablation.csv` and `ablation.md`, both 2026-10-10 14:19 (newer than model and
tuned params; older than the code at 15:31).

**Where it fits.** T22 (THESIS_STATUS.md line 37), limitation L3 ("trends add nothing"). Called by
scripts/regenerate_results.py:steps (line 30, step "ablation") and so by scripts/freeze_results.py step 1; CLI
`python3 -m orion_ew.ablation`. Its `selection_folds` is the shared fold builder for orion_ew/importance.py (line 71),
orion_ew/beyond_type.py (57), orion_ew/linkability.py (45), orion_ew/issue_type.py (63), orion_ew/text_eval.py (150),
orion_ew/log_fusion.py (93) and experiments/d10_d11_study.py (47). Calls: orion_ew/model.py (`target_frame`,
`PRIMARY`, `fit`), orion_ew/evaluation.py (`_fast_delong`, `auc_with_ci`, `pr_auc_with_ci`, `paired_bootstrap`,
`_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` (`C.TRAINING_SET`) | `run` |
| writes | `outputs/thesis/results/ablation.csv` | `run` |
| writes | `outputs/thesis/results/ablation.md` | `write_md` |

**Constants and config used.** `C.FEATURE_COLS` (135), `C.PROFILE_COLS` (4), `C.LEVEL_STATS`, `C.TREND_STATS`,
`C.METRICS`, `C.METRIC_LABELS`, `C.PREDICTOR` (through `M.fit` -> `E.build_predictor`: Extra Trees, 2,000 trees,
`random_state` 42), `C.OTHER_TICKETS_AS_NEGATIVES` (through `M.target_frame`). Module constants: `N_BOOT` 2000,
`FAMILIES` (4 families covering the 15 metrics). Hard-coded, not in config: adoption rule +0.02 on both selection
folds (line 95), z = 1.96 (line 46).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `variants()` (27-40) | Dict of 25 variants: full, telemetry only, profile only, levels only, trends only, no CUSUM, 4 "drop family", 15 "drop metric". Each is (telemetry columns, use profile). Stat and metric are taken from the column name with `rsplit("_", 1)`. | none -> dict | none | `run` (called again inside the row loop, line 80) |
| `_delong_delta(y, s_var, s_full)` (43-47) | Paired DeLong: AUCs and covariance of the two score vectors on the same rows; returns difference (variant - full) and a normal 95% CI. | -> (d, low, high) | none | `run` |
| `selection_folds(df)` (50-57) | Sorted weeks; last week = locked test; all ordered pairs of the other weeks are cross-week folds (a trains, b tests), then one locked fold (all dev weeks -> last week). Returns (folds, last week). | frame with `week` -> (list of (name, train mask, test mask), str) | none | `run` and 7 other modules (above) |
| `run(log=print, n_boot=N_BOOT)` (60-102) | Device-health target over the training set minus feedback; for each variant fits `M.fit` (uncalibrated) on each fold and keeps test scores; per variant: per-fold AUC and dAUC, mean cross-week AUC, pooled cross-week DeLong dAUC, locked-week AUC and PR-AUC with bootstrap CI, locked-week DeLong dAUC, locked-week paired-bootstrap dPR-AUC, adoption flag. | -> DataFrame | 25 x 3 = 75 model fits; writes CSV + md; bootstrap seeded inside evaluation.py (`SEED` = 42) | regenerate_results, `__main__` |
| `_ci(v, lo, hi, signed)` (105-107) | "v (lo to hi)" or "" for NaN. | -> str | none | `write_md` |
| `_verdict(r)` (110-119) | "reference" / "worse (both)" / "better (both)" / "worse (one)" / "no detectable difference" from the two dAUC CIs. | row -> str | none | `write_md` |
| `write_md(tab, folds, test, n_boot)` (122-156) | Main table, a "Reading" list (worse-both variants, adopted variants, median locked-week CI half-width) and per-fold AUCs. | -> none | writes `ablation.md` | `run` |
| `__main__` (159-160) | `run()`. | | | CLI |

**Fold logic and the paired comparison** (verbatim, orion_ew/ablation.py:_delong_delta and selection_folds,
lines 43-57):

```python
def _delong_delta(y, s_var, s_full):
    aucs, cov = EV._fast_delong(np.vstack([s_var, s_full]), y)
    d = aucs[0] - aucs[1]
    se = np.sqrt(max(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1], 0.0))
    return d, d - 1.96 * se, d + 1.96 * se


def selection_folds(df):
    """[(name, train mask, test mask)]: both cross-week folds over the selection weeks, then the locked week."""
    weeks = sorted(df["week"].unique())
    dev, test = weeks[:-1], weeks[-1]
    folds = [(f"{a} -> {b}", (df["week"] == a).to_numpy(), (df["week"] == b).to_numpy())
             for a in dev for b in dev if a != b]
    folds.append((f"{'+'.join(dev)} -> {test}", df["week"].isin(dev).to_numpy(), (df["week"] == test).to_numpy()))
    return folds, test
```

**Per-variant statistics** (verbatim, orion_ew/ablation.py:run, lines 81-95):

```python
        row = {"variant": name, "n_features": len(cols) + (len(C.PROFILE_COLS) if profile else 0)}
        for (fold, _, _), yy, s, sf in zip(folds, y_te, ss, full):
            row[f"auc {fold}"] = roc_auc_score(yy, s)
            row[f"d_auc {fold}"] = roc_auc_score(yy, s) - roc_auc_score(yy, sf)
        cw = row[f"auc {folds[0][0]}"], row[f"auc {folds[1][0]}"]
        row["cross_week_auc"] = float(np.mean(cw))
        yc, sc, fc = np.concatenate(y_te[:-1]), np.concatenate(ss[:-1]), np.concatenate(full[:-1])
        row["cross_week_d_auc"], row["cross_week_d_ci_low"], row["cross_week_d_ci_high"] = _delong_delta(yc, sc, fc)
        yt, st, ft = y_te[-1], ss[-1], full[-1]
        a, ap = EV.auc_with_ci(yt, st, n_boot), EV.pr_auc_with_ci(yt, st, n_boot)
        row.update({"test_auc": a["value"], "test_auc_ci_low": a["ci_low"], "test_auc_ci_high": a["ci_high"],
                    "test_pr_auc": ap["value"], "test_pr_ci_low": ap["ci_low"], "test_pr_ci_high": ap["ci_high"]})
        row["test_d_auc"], row["test_d_ci_low"], row["test_d_ci_high"] = _delong_delta(yt, st, ft)
        if name != "Full model":
            dp = EV.paired_bootstrap(average_precision_score, yt, st, ft, n_boot)
```

Within-model pairing: variant and full model are scored on exactly the same test rows of the same fold, so the
DeLong covariance term is valid. For the cross-week number the two folds' scores (two different models each) are
concatenated first, then one pooled AUC is compared.

**Results as written** (outputs/thesis/results/ablation.md): Full model 139 features, cross-week AUC 0.693,
W37 AUC 0.714 (0.686 to 0.740), W37 PR-AUC 0.263 (0.223 to 0.311). "worse (both)": Telemetry only (no profile)
cross-week dAUC -0.037 (-0.044 to -0.029), W37 dAUC -0.032 (-0.044 to -0.019); Profile only -0.043 (-0.065 to
-0.022), W37 -0.043 (-0.071 to -0.015). Levels only: cross-week dAUC +0.003 (-0.004 to +0.009), "no detectable
difference". Adoption rule met by: none. Median W37 dAUC CI half-width 0.005.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | THESIS_STATUS.md line 37 vs ablation.md | The tracker says "Levels only is +0.013 better on the selection weeks (CI excludes 0)". The current result says +0.003 (-0.004 to +0.009), "no detectable difference". The tracker text is stale (from an earlier run). |
| 2 | Medium | orion_ew/ablation.py:87-88 | Cross-week dAUC pools scores from two different models (W35-trained scoring W36, W36-trained scoring W35) into one AUC. Score scales of the two models can differ, so the pooled AUC is not the mean of the per-fold AUCs that the table shows next to it ("cross-week AUC (mean of 2)", line 86). Two different definitions sit side by side. |
| 3 | Medium | orion_ew/ablation.py (whole study) | The full model's settings were tuned on the same two selection folds (study 2 / final tuning, 10 Oct). Variants are not re-tuned, so the comparison on the selection weeks favours the full model (selection bias). The locked week W37 is free of this. |
| 4 | Low | orion_ew/ablation.py:53-55, 85 | Assumes exactly 2 selection weeks. With 3 or more, `folds` holds 6+ cross-week folds but `cw` uses only the first two and the pooled numbers use all. Today the training set has W35-W37 only (the report confirms). Shared by 7 other modules. |
| 5 | Low | orion_ew/ablation.py:110-119 | Verdicts are not symmetric: "worse (one)" exists, "better (one)" does not. "Drop family: crashes" (W37 dAUC +0.006, CI +0.000 to +0.012) and "Drop metric: App-crash events" (+0.005, +0.001 to +0.009) are labelled "no detectable difference". |
| 6 | Low | orion_ew/ablation.py:62 | The assert checks the union of families equals `C.METRICS`, not that each metric is in exactly one family (message says "exactly one"). |
| 7 | Low | orion_ew/ablation.py:72, 80 | 75 fits of a 2,000-tree Extra Trees (slow); `variants()` is rebuilt for each row. Fits are seeded (42) through `E.build_predictor`. |
| 8 | Low | orion_ew/ablation.py:72 | Uses the raw (uncalibrated) predictor. AUC and PR-AUC do not change under the monotone Platt step, so this is fine. The profile target encoder cross-fits inside the fold (estimators.py:with_profile), so no label leak there. |

**Could not verify:**
- When "Levels only +0.013" was last true (which run produced the tracker text).

(Checked: `EV._fast_delong` (orion_ew/evaluation.py lines 195-217) keeps the row order of `scores_2d`, so index 0 is
the variant and index 1 the full model, as line 45 assumes.)

### orion_ew/importance.py

**Header.** 132 lines (read in full, lines 1-132), last modified 2026-10-10 (15:31). T23 permutation importance:
the ROC-AUC drop when one column, or all columns of one metric, is shuffled on the held-out week of each fold; also
the in-sample impurity importance of the locked-week model, for comparison.

Result files (`outputs/thesis/results/`, all 2026-10-10 15:08): `permutation_importance.csv`,
`permutation_importance_metrics.csv`, `permutation_importance.md`. Newer than model and tuned params; older than the
code (15:31).

**Where it fits.** T23 (THESIS_STATUS.md line 38), limitations L4 and L10. Called by
scripts/regenerate_results.py:steps (line 32, step "importance", second-to-last before the model card) and so by
scripts/freeze_results.py step 1; CLI `python3 -m orion_ew.importance`. orion_ew/model.py:importances (lines
210-218) imports `permutation` and `groups` to put importance into `artifacts/model_card.json` (feature repeats 5,
metric repeats 30); that is what dashboard/views/performance.py (lines 155-174) shows. orion_ew/model_card.py (line
54) reads `permutation_importance_metrics.csv`. Calls: orion_ew/ablation.py:selection_folds, orion_ew/model.py
(`target_frame`, `PRIMARY`, `model_x`, `fit`), `scipy.stats.spearmanr`, orion_ew/evaluation.py:_md.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` | `run` |
| writes | `outputs/thesis/results/permutation_importance.csv` (per feature) | `run` |
| writes | `outputs/thesis/results/permutation_importance_metrics.csv` (per metric group) | `run` |
| writes | `outputs/thesis/results/permutation_importance.md` | `write_md` |

**Constants and config used.** `C.MODEL_COLS` (135 telemetry + 4 profile = 139), `C.PROFILE_COLS`,
`C.METRIC_LABELS`, `C.RANDOM_STATE` (42), `C.PREDICTOR` via `M.fit`. Module constants: `N_REPEATS` 30, `TOP` 15
(both hard-coded).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `metric_of(col)` (26-27) | "profile" for any profile column, else the metric part of `<metric>_<stat>`. | str -> str | none | `groups`, `run` |
| `groups(cols, by="feature")` (30-36) | Column-index groups: one per column, or one per metric (the 4 profile columns form one group). | -> dict name -> list of indices | none | `run`, model.py:importances |
| `permutation(model, x, y, grp, n_repeats=N_REPEATS, seed=C.RANDOM_STATE)` (39-53) | Base AUC; `n_repeats` row permutations drawn once and reused for every group; for each group replaces its columns with permuted rows and records the AUC drop; mean, SD and 2.5 / 97.5 percentiles over repeats. | fitted model, X, y, groups -> DataFrame | randomness: `default_rng(42)` | `run`, model.py:importances |
| `impurity(model)` (56-63) | Normalised `feature_importances_` of the tree model. With the profile encoder, the encoder outputs the 4 profile columns first (ColumnTransformer then `remainder="passthrough"`), so they are moved to the end to match `MODEL_COLS`. | pipeline -> Series | none | `run` |
| `run(log=print, n_repeats=N_REPEATS)` (66-102) | Device-health target, no feedback rows; for each of the 3 folds fits `M.fit` on the train mask and runs per-feature and per-metric permutation on the test mask; impurity from the last (locked) fold model; builds wide tables (locked fold first, other folds as extra "mean" columns), Spearman of permutation vs impurity by metric, top-15 overlap. | -> (feature table, metric table) | 3 fits; writes 2 CSVs + md | regenerate_results, `__main__` |
| `run.wide(long, last)` (82-87, nested) | Locked-fold rows indexed by name plus a "mean <fold>" column per other fold, sorted by locked-fold mean drop. | -> DataFrame | none | `run` |
| `write_md(fw, mw, folds, test, n_repeats, rho, overlap)` (105-128) | Markdown: by-metric table, metrics whose CI reaches 0, Spearman with impurity, top-15 features, overlap count. | -> none | writes md | `run` |
| `__main__` (131-132) | `run()`. | | | CLI |

**Shuffle logic** (verbatim, orion_ew/importance.py:permutation, lines 39-53):

```python
def permutation(model, x, y, grp, n_repeats=N_REPEATS, seed=C.RANDOM_STATE):
    """DataFrame [name, mean, sd, ci_low, ci_high] of ROC-AUC drops; the same shuffles are used for every group."""
    base = roc_auc_score(y, model.predict_proba(x)[:, 1])
    rng = np.random.default_rng(seed)
    perms = [rng.permutation(len(y)) for _ in range(n_repeats)]
    rows = []
    for name, idx in grp.items():
        xp, drops = x.copy(), []
        for p in perms:
            xp[:, idx] = x[p][:, idx]
            drops.append(base - roc_auc_score(y, model.predict_proba(xp)[:, 1]))
        d = np.array(drops)
        rows.append({"name": name, "mean": d.mean(), "sd": d.std(ddof=1),
                     "ci_low": np.percentile(d, 2.5), "ci_high": np.percentile(d, 97.5)})
    return pd.DataFrame(rows).assign(base_auc=base)
```

Shuffling is on the held-out rows only (`x[te]`), so there is no train/test leak. Each repeat overwrites only the
group's columns from the original `x`, so shuffles do not accumulate.

**Results as written** (outputs/thesis/results/permutation_importance.md): base AUC 2026-W37 0.714. Device profile
drop 0.0711 (0.0544 to 0.0878); cross-week fold means 0.0507 and 0.0705. Network latency events 0.0056 (-0.0001 to
0.0108), fold means 0.0081 and 0.0074. CPU queue length 0.0038 (0.0002 to 0.0078).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | THESIS_STATUS.md line 109 (L4) vs permutation_importance.md | L4 says the profile drop is "0.12 when scrambled"; the current file says 0.0711 (0.0544 to 0.0878). Tracker number is stale. |
| 2 | Medium | THESIS_STATUS.md line 115 (L10) vs permutation_importance.md | L10 says network latency events "rank high in W37 but low in the other weeks". Now W37 0.0056, other folds 0.0081 and 0.0074 - higher in the other weeks. Stale. |
| 3 | Low | orion_ew/importance.py:39-53 vs orion_ew/model.py:210-218 | Two producers of importance: this module (30 repeats per feature) writes the thesis CSVs; model.py:importances (5 repeats per feature) writes the model card that the dashboard shows. Same function, different repeat counts and possibly different fitted models, so the dashboard and the thesis table can differ slightly. |
| 4 | Low | orion_ew/importance.py:51-52 | CIs are over shuffles only (the docstring says so). Metrics with CI above 0 (e.g. CPU queue length, low 0.0002) are "used by this model", not "important in general"; fold-to-fold spread is larger than these CIs. |
| 5 | Low | orion_ew/importance.py:73-77 | Cost: 3 folds x (139 + 16 groups) x 30 repeats = 13,950 `predict_proba` calls on a 2,000-tree model. Fits seeded (42). |
| 6 | Low | orion_ew/importance.py:2-3, 115 | Permutation of the raw codes before the target encoder: a shuffled row gets another device's full profile (all 4 columns move together in the "profile" group). Single-feature rows break the joint profile (e.g. model from one device, OS from another); fine for importance, but the per-feature numbers for profile columns are not "realistic devices". |
| 7 | Low | orion_ew/importance.py:97 | Spearman over 16 metric groups includes "profile", which dominates both rankings; a rank correlation over 16 points has a wide CI that is not reported. |

**Could not verify:**
- Whether the model-card importance (model.py) and this file's table come from identical fitted models (both seeded 42, but the model card model is fitted inside `model.evaluate`, not read here).

### orion_ew/beyond_type.py

**Header.** 145 lines (read in full, lines 1-145), last modified 2026-10-10 (15:31). M1: separates "device type"
from "telemetry" by scoring the hardware-model ticket rate, profile only, telemetry only and the full model on the
three out-of-sample folds, with paired tests against the full model and a within-hardware-model ROC-AUC.

Result files: `outputs/thesis/results/m1_beyond_device_type.md` (2026-10-10 14:23) and
`artifacts/eval/m1_predictions.parquet` (2026-10-10 14:15). Both are newer than model and tuned params.

**Where it fits.** M1 (THESIS_STATUS.md line 305; limitation L20, line 125). Not in
scripts/regenerate_results.py; run by scripts/freeze_results.py step 11 ("m1", `python3 -m orion_ew.beyond_type`)
and by hand. scripts/build_review_pack.py (line 37) copies the md into the review pack. No module reads
`m1_predictions.parquet`. Calls: orion_ew/ablation.py:selection_folds, orion_ew/model.py (`target_frame`, `PRIMARY`,
`fit`), orion_ew/baselines.py:scores, orion_ew/evaluation.py (`auc_with_ci`, `pr_auc_with_ci`, `delong_test`,
`paired_bootstrap`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` | `predictions` |
| reads | `artifacts/devices.parquet` (column `model`, de-duplicated by host) | `predictions` |
| writes | `artifacts/eval/m1_predictions.parquet` (`C.EVAL`) | `run` |
| writes | `outputs/thesis/results/m1_beyond_device_type.md` | `write_md` |

**Constants and config used.** `C.FEATURE_COLS` (135), `C.PROFILE_COLS` (4), `C.PREDICTOR` via `M.fit`,
`C.RANDOM_STATE` (42), `BL.SMOOTH` (20, m-estimate inside `BL.scores`). Module constants: `N_BOOT` 2000,
`VARIANTS` (3), `HW` label. Hard-coded: missing hardware model filled with the string "unknown" (line 56).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `within_auc(y, s, g)` (30-39) | Per group with both classes: group AUC weighted by (positives x negatives); sum / total pairs. This equals the AUC over only the (positive, negative) pairs inside the same group. NaN if no group has both classes. | labels, scores, group keys -> float | none | `compare`, `boot_within` |
| `boot_within(y, s, g, n_boot=N_BOOT)` (42-47) | Bootstrap (resample positives and negatives separately, all rows) of `within_auc`; 2.5 / 97.5 percentiles. | -> array [low, high] | randomness: `default_rng(42)` | `compare` |
| `predictions()` (50-66) | Device-health target, no feedback rows; for each of the 3 folds fits the 3 model variants (`M.fit`, uncalibrated) and the hardware-model rate (`BL.scores`) on the training mask and scores the test mask. | none -> (long frame fold / y / hardware_model / 4 score columns, locked fold name) | 9 model fits (seeded 42) | `run` |
| `compare(d, n_boot)` (69-83) | For each of the 4 scores: ROC-AUC and PR-AUC with bootstrap CI, within-model AUC with groups = fold + hardware model, its bootstrap CI; for non-full scores DeLong p and paired-bootstrap PR-AUC difference vs the full model. | frame -> list of dict | none (seeded inside evaluation.py) | `run` |
| `run(log=print, n_boot=N_BOOT)` (86-99) | Builds predictions, saves them, compares on the locked fold and on all folds pooled, counts hardware models with both classes, writes the md. | -> dict | writes 2 files | freeze_results, `__main__` |
| `_table(rows)` (102-112) | Formats rows for markdown. | -> DataFrame | none | `write_md` |
| `write_md(res, locked, d, usable, n_boot)` (115-141) | Method text, locked-week table, pooled table, "Reading" bullets; the verdict sentence uses only the POOLED telemetry-only within-model CI. | -> none | writes md | `run` |
| `__main__` (144-145) | `run()`. | | | CLI |

**Within-model AUC** (verbatim, orion_ew/beyond_type.py:within_auc and compare, lines 30-39 and 69-71):

```python
def within_auc(y, s, g):
    """ROC-AUC over (positive, negative) pairs that share a group; NaN if no group has both classes."""
    num = den = 0.0
    for _, idx in pd.Series(np.arange(len(y))).groupby(g):
        yy, ss = y[idx.to_numpy()], s[idx.to_numpy()]
        p, n = int(yy.sum()), int((1 - yy).sum())
        if p and n:
            num += roc_auc_score(yy, ss) * p * n
            den += p * n
    return num / den if den else np.nan
```

```python
def compare(d, n_boot):
    y, full = d["y"].to_numpy(), d[list(VARIANTS)[0]].to_numpy()
    g = (d["fold"] + " | " + d["hardware_model"]).to_numpy()   # pairs share fold AND model (scores differ by fold)
```

Because the hardware-model rate is one number per hardware model within a fold, every within-group pair is a tie
and scores 0.5 exactly; the report uses this as a check (0.500 (0.500-0.500) in both tables).

**Results as written** (outputs/thesis/results/m1_beyond_device_type.md): 66 hardware models with both classes;
pooled 12,719 rows, 949 positives. Locked week: full model ROC-AUC 0.714 (0.686-0.740), hardware-model rate 0.710
(0.681-0.739), DeLong p 0.737; within-model AUC full 0.541 (0.499-0.584), telemetry only 0.538 (0.495-0.580).
Pooled: within-model telemetry only 0.570 (0.546-0.596), full 0.573 (0.548-0.600). These match L20.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/beyond_type.py:128-133 | The verdict "telemetry carries a real signal beyond device type" is taken from the POOLED within-model CI. Two of the three pooled folds are the selection weeks W35 / W36, on which the settings were tuned. On the locked week alone the telemetry-only within-model CI is 0.495-0.580 and includes 0.5. The reading text does not say this. |
| 2 | Medium | orion_ew/beyond_type.py:94 (`compare(d, ...)` pooled) | Pooled overall ROC-AUC / PR-AUC / DeLong mix scores from three different fitted models (and three hardware-model rate tables). The within-model AUC handles this by grouping on fold; the overall pooled numbers do not. Same issue as ablation note 2. |
| 3 | Low | orion_ew/beyond_type.py:55-56 | Devices with no hardware model are all put in one group "unknown"; pairs inside it count as "same hardware model" although the devices may differ. |
| 4 | Low | orion_ew/beyond_type.py:42-47 | The bootstrap resamples rows over all groups; duplicated rows create extra tied pairs. Seeded (42). Fine as an approximation, not documented. |
| 5 | Low | orion_ew/beyond_type.py:90 | `artifacts/eval/m1_predictions.parquet` is written but read by no module (dead output, useful for audit only). |
| 6 | Low | orion_ew/beyond_type.py:3 (docstring) | "The model ties the hardware-model ticket rate on ROC-AUC" is a result statement typed into code; still true for the current file (0.714 vs 0.710, p 0.737). |
| 7 | Low | not in scripts/regenerate_results.py | M1 is only rerun by the final freeze or by hand, so after a regenerate it can describe an older model than rq1_core. Today it is newer than the model (14:23 vs 14:01). |

**Could not verify:**
- Nothing further for this file.

### orion_ew/linkability.py

**Header.** 147 lines (read in full, lines 1-147), last modified 2026-10-10 (15:31). M3 linkability control: does
the model learn device health or just "devices that file (SNOW-linkable) tickets"? It scores three groups
(device-health, other-ticket, clean-control devices) with models trained on device health vs clean controls only,
plus one model trained on linked devices only.

Result files: `outputs/thesis/results/m3_linkability.md` (2026-10-10 14:24) and `artifacts/eval/m3_predictions.parquet`
(2026-10-10 14:23). Both are newer than model and tuned params.

**Where it fits.** M3 (THESIS_STATUS.md line 306: "trains on clean controls by design, to show the problem D11
fixes"); limitation L21 (line 126); motivated decision D11. Run by scripts/freeze_results.py step 12 and by hand; not
in scripts/regenerate_results.py. scripts/build_review_pack.py (line 38) copies the md. No module reads
`m3_predictions.parquet`. Calls: orion_ew/ablation.py:selection_folds, orion_ew/beyond_type.py (`within_auc`,
`boot_within`), orion_ew/model.py:fit, orion_ew/baselines.py:scores, orion_ew/evaluation.py (`auc_with_ci`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` | `predictions` |
| reads | `artifacts/devices.parquet` (column `model`) | `predictions` |
| writes | `artifacts/eval/m3_predictions.parquet` | `run` |
| writes | `outputs/thesis/results/m3_linkability.md` | `write_md` |

**Constants and config used.** `C.FEATURE_COLS`, `C.PROFILE_COLS`, `C.PREDICTOR` via `M.fit`. Not used:
`C.OTHER_TICKETS_AS_NEGATIVES` - the module builds its own target (`prod` mask) instead of `M.target_frame`. Module
constants: `N_BOOT` 2000, `VARIANTS` (3), `HW`, `LINKED`, `GROUPS`, `CONTRASTS` (3). Hard-coded: minimum 20 devices
per other-ticket type in `by_issue` (line 78); "unknown" for a missing hardware model (line 41).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `predictions()` (36-57) | Groups every non-feedback training row as health (`label_hw == 1`), other (`label_any == 1`, not health) or control. Per fold: 3 variants fitted on training rows of health + control only (`prod`), a full model fitted on health + other only (`linked`), and the hardware-model rate on `prod` rows; all score every test row (all three groups). | none -> (long frame, locked fold name) | 12 model fits (seeded 42) | `run` |
| `contrast(d, a, b, score, locked, n_boot)` (60-70) | Rows of groups a and b; y = 1 for a. Locked-week AUC with bootstrap CI; pooled = fold-stratified AUC (`within_auc` with group = fold) and its bootstrap CI; counts on the locked week. | -> dict | none (seeded) | `run` |
| `by_issue(d, score, locked)` (73-89) | Locked week: AUC of device-health devices vs each other-ticket type with >= 20 devices, mean scores, plus reference rows for health and controls. Uses module `N_BOOT`, not the `n_boot` argument. | -> DataFrame | none | `run` |
| `run(log=print, n_boot=N_BOOT)` (92-103) | Predictions, save, 3 contrasts x 5 scores (the linked model is skipped for the two contrasts that involve controls), by-issue table, md. | -> dict | writes 2 files | freeze_results, `__main__` |
| `write_md(res, d, locked, issues, n_boot)` (106-143) | Method text, one table per contrast, by-issue table, "Reading" bullets with a verdict from the pooled health-vs-other CI of the full model. | -> none | writes md | `run` |
| `__main__` (146-147) | `run()`. | | | CLI |

**Cohorts and training targets** (verbatim, orion_ew/linkability.py:predictions, lines 36-57):

```python
def predictions():
    df = pd.read_parquet(C.TRAINING_SET)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    grp = np.where(df["label_hw"] == 1, "health", np.where(df["label_any"] == 1, "other", "control"))
    hw = df["host"].map(pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")["model"]) \
        .fillna("unknown").astype(str).to_numpy()
    y = df["label_hw"].to_numpy()
    prod = grp != "other"            # production target: device health vs clean controls
    linked = grp != "control"
    folds, _ = selection_folds(df)
    parts = []
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "group": grp[te], "issue_type": df.loc[te, "issue_type"].to_numpy()})
        for v, (cols, profile) in VARIANTS.items():
            x = df[cols + (C.PROFILE_COLS if profile else [])].to_numpy()
            out[v] = M.fit(x[tr & prod], y[tr & prod], profile=profile).predict_proba(x[te])[:, 1]
        x = df[C.FEATURE_COLS + C.PROFILE_COLS].to_numpy()
        out[LINKED] = M.fit(x[tr & linked], y[tr & linked], profile=True).predict_proba(x[te])[:, 1]
        trp = tr & prod
        out[HW] = BL.scores(df[trp], df[te], y[trp], hw[trp], hw[te])["base_hw_model_rate"]
        parts.append(out)
    return pd.concat(parts, ignore_index=True), folds[-1][0]
```

**Contrasts** (verbatim, orion_ew/linkability.py:contrast, lines 60-70):

```python
def contrast(d, a, b, score, locked, n_boot):
    """(locked-week AUC with CI, pooled fold-stratified AUC with CI) of group a (positive) vs group b."""
    s = d[d["group"].isin([a, b])]
    y = (s["group"] == a).astype(int).to_numpy()
    lk = (s["fold"] == locked).to_numpy()
    r = EV.auc_with_ci(y[lk], s[score].to_numpy()[lk], n_boot)
    g = s["fold"].to_numpy()
    pooled = within_auc(y, s[score].to_numpy(), g)
    return {"locked": r["value"], "locked_ci": (r["ci_low"], r["ci_high"]), "pooled": pooled,
            "pooled_ci": tuple(boot_within(y, s[score].to_numpy(), g, n_boot)),
            "n_pos": int(y[lk].sum()), "n_neg": int((1 - y[lk]).sum())}
```

Pooling here is done right: `within_auc` with group = fold compares only pairs scored by the same fitted model.

**Results as written** (outputs/thesis/results/m3_linkability.md): locked week 334 device-health, 1153
other-ticket, 2710 clean-control devices. Device health vs other tickets, full model: W37 0.561 (0.523-0.598),
pooled 0.518 (0.495-0.540); linked-only model 0.685 (0.652-0.718), pooled 0.676 (0.655-0.696). Other tickets vs
clean controls, full model: pooled 0.791 (0.782-0.800). Device health vs clean controls, full model: pooled 0.782
(0.766-0.798).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | THESIS_STATUS.md line 126 (L21) vs m3_linkability.md | L21 quotes W37 0.608, pooled 0.545 (0.522-0.568), other vs control 0.745, health vs control 0.774, linked model 0.691. The current file (10 Oct 14:24) says 0.561, 0.518 (0.495-0.540), 0.791, 0.782, 0.676. The tracker limitation text is stale; M3 row (line 306) says "final rerun 10 Oct". |
| 2 | Medium | orion_ew/linkability.py:9, 43, 117 | Code comment, docstring and report call device health vs clean controls the "production target". Since D11 the production target also uses other-ticket devices as negatives (`M.target_frame`). The tracker says this is by design (to show the problem D11 fixes), but the report text does not say so; a reader will think M3 describes the deployed model. |
| 3 | Medium | orion_ew/linkability.py:141-142 (report text) | "a device whose first ticket was not device health but later filed one stays in the other-ticket group" is stale: under D11, orion_ew/features.py:build_training_set references any device with a device-health ticket at its first device-health ticket, so such devices are in "health". |
| 4 | Low | orion_ew/linkability.py:65, 120 | Report says locked-week CIs are "DeLong"; `r["ci_low"]` / `r["ci_high"]` from `EV.auc_with_ci` are bootstrap percentiles (orion_ew/evaluation.py:bootstrap_ci, lines 126-156). DeLong values are in `delong_ci_low` / `delong_ci_high`, unused. |
| 5 | Low | orion_ew/linkability.py:80 | `by_issue` ignores the `n_boot` argument and uses the module `N_BOOT`. |
| 6 | Low | orion_ew/linkability.py:96 | `m3_predictions.parquet` is written but read by no module. |
| 7 | Low | orion_ew/linkability.py:37-38 vs ablation / beyond_type / importance | Duplicated cohort logic: this file filters feedback rows and builds its own target instead of `M.target_frame`; if the training-set schema changes (e.g. a new `source`), the two can drift. |

**Could not verify:**
- Whether M3's choice to train on clean controls only is stated anywhere a thesis reader sees (only in THESIS_STATUS.md line 306).

### orion_ew/error_analysis.py

**Header.** 135 lines (read in full, lines 1-135), last modified 2026-10-10 (15:31). M8 error analysis on the
locked week W37: the 50 highest-scored negatives ("false alarms"), the 30 lowest-scored positives ("misses"), the 50
highest-scored positives ("true alerts") and 200 random negatives from the lower half of scores, compared on device
type, coverage and key readings; plus a hand-review sheet.

Result files: `outputs/thesis/results/m8_error_analysis.md` (2026-10-10 14:25) and
`outputs/labelling/m8_error_review.csv` (2026-10-10 14:25). Input `artifacts/eval/w37_predictions.parquet` is
2026-10-10 13:54, written by the same pipeline run's model step (orion_ew/model.py:export_predictions) shortly
before `artifacts/model.joblib` (14:01).

**Where it fits.** M8 (THESIS_STATUS.md line 315; limitation L23, line 128). Run by scripts/freeze_results.py step
15 and by hand; not in scripts/regenerate_results.py. scripts/build_review_pack.py (line 40) copies the md. The
review sheet is for a human check (M8 "Human" part). Calls: orion_ew/anonymise.py:key, `scipy.stats`
(`mannwhitneyu`, `fisher_exact`), orion_ew/evaluation.py:_md.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/eval/w37_predictions.parquet` (`C.EVAL`; device_key, y, prob, issue_type, other_ticket, hardware_model, os, baseline scores) | `groups` |
| reads | `artifacts/training_set.parquet` (rows of the same week; host, incident number, readings) | `groups` |
| reads | `artifacts/incidents.parquet` (number, short_description, resolution) | `sheet` |
| writes | `outputs/labelling/m8_error_review.csv` (`SHEET`; host names and ticket text - internal) | `sheet` |
| writes | `outputs/thesis/results/m8_error_analysis.md` | `run` |

**Constants and config used.** `C.EVAL`, `C.TRAINING_SET`, `C.INCIDENTS`, `C.RANDOM_STATE` (42). Module constants
(hard-coded, not in config): `N_FP` 50, `N_FN` 30, `N_TP` 50, `N_TN` 200, `READINGS` (10 columns incl.
`coverage_days` and `base_hw_model_rate`), the "lower half" cut (line 40), the substring "Virtual" for virtual
machines (line 116).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `groups()` (31-43) | Loads W37 predictions, maps them back to training rows by hashed device key (asserts every row maps), splits negatives and positives sorted by `prob`, and picks the four groups; the 200 low-score negatives are drawn without replacement from the lower half. | none -> (all rows, grouped rows) | randomness: `default_rng(42)` | `run` |
| `compare(g)` (46-56) | Median of each reading per group; two-sided Mann-Whitney p of false alarms vs true alerts and of misses vs true alerts. | -> DataFrame | none | `run` |
| `miss_types(d, g)` (59-69) | Issue-type counts among misses vs all positives; Fisher exact test of misses vs the other positives per type. | -> DataFrame | none | `run` |
| `top_models(g)` (72-79) | Distinct hardware models and the top 3 per group (true alert, false alarm, miss). | -> DataFrame | none | `run` |
| `sheet(g)` (82-93) | Review sheet for every group except "Healthy, low score": host, score, model, OS, issue type, incident number, ticket title and fix, readings, empty `reviewer_note` / `label_wrong`. | -> row count | writes CSV with raw host names, incident numbers and ticket text | `run` |
| `run(log=print)` (96-131) | Builds groups and tables, writes the sheet, writes the md with fixed-wording "Reading" bullets that insert the medians. | -> none | writes 2 files | freeze_results, `__main__` |
| `__main__` (134-135) | `run()`. | | | CLI |

**Group selection** (verbatim, orion_ew/error_analysis.py:groups, lines 31-43):

```python
def groups():
    p = pd.read_parquet(C.EVAL / "w37_predictions.parquet")
    t = pd.read_parquet(C.TRAINING_SET)
    t = t[t["week"] == p["week"].iat[0]].assign(device_key=lambda d: d["host"].map(A.key))
    d = p.merge(t[["device_key", "host", "incident_number", *[c for c in READINGS if c in t]]],
                on="device_key", how="left")
    assert d["host"].notna().all(), "prediction rows did not map back to training rows"
    neg, pos = d[d["y"] == 0].sort_values("prob"), d[d["y"] == 1].sort_values("prob")
    rng = np.random.default_rng(C.RANDOM_STATE)
    low = neg.iloc[: len(neg) // 2]
    parts = {"False alarm": neg.tail(N_FP), "Miss": pos.head(N_FN), "True alert": pos.tail(N_TP),
             "Healthy, low score": low.iloc[np.sort(rng.choice(len(low), N_TN, replace=False))]}
    return d, pd.concat([g.assign(group=k) for k, g in parts.items()], ignore_index=True)
```

`y == 0` includes the D11 other-ticket devices. A read-only count on `artifacts/eval/w37_predictions.parquet`
(column `other_ticket`, same sort as above) gives: 29 of the 50 "false alarms" are other-ticket devices; 383 of the
lower-half negatives (the pool for "Healthy, low score") are other-ticket devices; 1,153 of 3,863 W37 negatives are
other-ticket devices.

**Results as written** (outputs/thesis/results/m8_error_analysis.md): W37 4,197 devices, 334 positives; false
alarms score >= 0.228, misses <= 0.045. Hardware-model ticket rate medians: true alert 0.277, false alarm 0.277,
miss 0.0449, healthy low score 0.0449. Performance events a day: true alert 153, false alarm 143 (p 0.0217). Reading
text: "6x", "153 a day vs 143". No virtual-machine sentence (0 misses matched "Virtual"). 130 review rows.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/error_analysis.py:3, 38-42, 103-106, 118-119 | "False alarms = highest-scored healthy devices (clean controls)" is wrong since D11: negatives include other-ticket devices, and 29 of the 50 false alarms filed a non-device-health ticket (count above). The reading "Being a risky model is a large part of why a healthy device is flagged" therefore describes mostly ticket-filing devices. The "Healthy, low score" group is also not all healthy. The analysis should split negatives by `other_ticket`. |
| 2 | Medium | orion_ew/error_analysis.py:121-122 | Fixed wording "true alerts log far more performance events" is printed whatever the numbers are; the current numbers are 153 vs 143 a day (p 0.0217) - not "far more". |
| 3 | Medium | THESIS_STATUS.md line 128 (L23) vs m8_error_analysis.md | L23 quotes model rate 0.121 / 0.156 / 0.039, "5x", "127 a day vs 4, p = 0.004" and "3 of 30 misses are virtual machines". The current file says 0.277 / 0.277 / 0.0449, "6x", 153 vs 143 (p 0.0217) and has no virtual-machine misses (VMs are excluded since D10). Tracker text is stale. |
| 4 | Medium | orion_ew/error_analysis.py:82-93 | The review sheet holds raw host names, incident numbers and ticket text (docstring says internal only). It sits in `outputs/labelling/`, not in an access-controlled place; risk if the outputs folder is shared. |
| 5 | Low | orion_ew/error_analysis.py:46-56 | 20 Mann-Whitney tests without correction for multiple tests; the text says "readings with p < 0.05 ... are where errors differ". |
| 6 | Low | orion_ew/error_analysis.py:42 | `rng.choice(len(low), 200, replace=False)` fails if the lower half has fewer than 200 rows (not today: 3,863 negatives). |
| 7 | Low | orion_ew/error_analysis.py:116 | Virtual machines are found by the substring "Virtual" in the hardware-model name, not by `devices.is_virtual` as in D10 (orion_ew/features.py:virtual_hosts). |
| 8 | Low | orion_ew/error_analysis.py:32 | Hard-wired to `w37_predictions.parquet`; when a new locked week exists the file name changes (model.py builds it from the last week) and this module breaks or reads an old file. |

**Could not verify:**
- Whether the "Hardware-model ticket rate" medians are exactly equal between true alerts and false alarms by chance or because most come from one hardware model (top models table suggests the latter; not tested).

### orion_ew/issue_type.py

**Header.** 137 lines (read in full, lines 1-137), last modified 2026-10-10 (15:31). T28 issue-type head: a
5-class model (Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault) on the
device-health positives, selected on the cross-week folds, scored once on the locked week, adopted only with
>= +0.02 top-1 over a frequency baseline on every selection week.

Result files (`outputs/thesis/results/`, all 2026-10-10 14:19): `issue_type.md`, `issue_type.json`,
`issue_type_selection.csv`, `issue_type_confusion.csv`. Newer than model and tuned params.

**Where it fits.** T28 (THESIS_STATUS.md line 43; limitation L13, line 118; B6 line 322 quotes its macro-F1).
Called by scripts/regenerate_results.py:steps (line 30, step "issue_type") and so by scripts/freeze_results.py
step 1; CLI. orion_ew/text_eval.py (lines 152-155) reuses `CANDIDATES`, `matrix` and `build`. Not used by the
product: alerts keep the knowledge-graph "likely issue" (report text). Calls: orion_ew/ablation.py:selection_folds,
orion_ew/evaluation.py (`topk_accuracy`, `frequency_baseline_topk`, `mcnemar_test`, `_md`), scikit-learn.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` (rows with `label_hw == 1`, not feedback) | `run` |
| writes | `outputs/thesis/results/issue_type_selection.csv`, `issue_type_confusion.csv`, `issue_type.json` | `run` |
| writes | `outputs/thesis/results/issue_type.md` | `write_md` |

**Constants and config used.** `C.FEATURE_COLS`, `C.PROFILE_COLS`, `C.RANDOM_STATE` (42). Module constants:
`MIN_GAIN` 0.02, `CANDIDATES` (telemetry or telemetry + profile, x class_weight None or balanced = 4). Hard-coded,
not in config: Extra Trees `n_estimators=400`, `min_samples_leaf=5` (line 33) - independent of `C.PREDICTOR` and of
`STABLE_TREES` 2000; "5 issue types" in the report text (line 121).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `build(feat, cw)` (31-39) | Median imputer + Extra Trees (400, leaf 5, `class_weight` cw, seed 42); with profile, a multiclass `TargetEncoder` (cross-fitted, seed 42) on the last 4 columns first. | -> Pipeline | none | `run`, text_eval |
| `matrix(df, feat)` (42-43) | 135 telemetry columns, plus the 4 profile codes unless `feat == "telemetry"`. | -> ndarray | none | `run`, text_eval |
| `score(model, x, y, y_train)` (46-55) | Top-1 / top-3 accuracy with Wilson CIs; frequency baseline (class order from training labels); macro-F1 of model and of "always the most frequent training class"; exact McNemar on top-1 and top-3 hits. | -> dict (incl. predictions and probabilities) | none | `run` |
| `run(log=print)` (58-102) | Positives only; folds from `selection_folds(pos)`; fits each candidate on the two cross-week folds; picks the best by mean top-1; adoption = gain >= 0.02 on both folds; refits the best on W35+W36, scores W37 once; confusion matrix and per-class recall; writes CSVs, JSON, md. | -> dict | 4 x 2 + 1 = 9 fits (seeded); writes 4 files | regenerate_results, `__main__` |
| `write_md(tab, lock, per, cm, best, gains, adopt, folds, test, n_pos)` (105-133) | Method text, selection table, chosen candidate and gains, locked-week table, recall and confusion matrix. | -> none | writes md | `run` |
| `__main__` (136-137) | `run()`. | | | CLI |

**Selection and adoption** (verbatim, orion_ew/issue_type.py:run, lines 58-77):

```python
def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    train = pd.read_parquet(C.TRAINING_SET)
    pos = train[(train["label_hw"] == 1) & (train["source"] != "feedback")].reset_index(drop=True)
    y = pos["issue_type"].astype(str).to_numpy()
    folds, test = selection_folds(pos)

    sel = {}
    for name, (feat, cw) in CANDIDATES.items():
        x = matrix(pos, feat)
        sel[name] = [score(build(feat, cw).fit(x[tr], y[tr]), x[te], y[te], y[tr]) for _, tr, te in folds[:-1]]
        log(f"  {name:<40} selection top-1 " + " / ".join(f"{r['top1']['value']:.3f}" for r in sel[name]) +
            f" (baseline " + " / ".join(f"{r['base_top1']['value']:.3f}" for r in sel[name]) + ")")
    best = max(sel, key=lambda n: np.mean([r["top1"]["value"] for r in sel[n]]))
    gains = [r["top1"]["value"] - r["base_top1"]["value"] for r in sel[best]]
    adopt = all(g >= MIN_GAIN for g in gains)

    feat, cw = CANDIDATES[best]
    x = matrix(pos, feat)
    _, tr, te = folds[-1]
    lock = score(build(feat, cw).fit(x[tr], y[tr]), x[te], y[te], y[tr])
```

Leak guard: the locked week is only used after selection (line 77). The target encoder cross-fits during `fit`.

**Results as written** (outputs/thesis/results/issue_type.md): 949 positives. Chosen "telemetry + profile,
class_weight=None"; selection gains +0.008 / +0.004 -> not adopted. W37: top-1 0.563 (0.509-0.615) vs baseline
0.548 (0.494-0.600), McNemar p 0.125; top-3 0.904 (0.868-0.931) vs 0.859 (0.818-0.893), p 0.011; macro-F1 0.276 vs
0.142. Recall: Disk / Storage 0.545 (6 of 11), Hardware Fault 0.995, Boot / Power, Crash / Freeze and Performance /
Slowness 0.000.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | THESIS_STATUS.md lines 43 (T28) and 118 (L13) vs issue_type.md | T28 says "+0.014 / +0.008" selection gains; L13 says W37 top-1 "0.503 vs 0.473" and "Disk / Storage (6 of 10)". The current file says +0.008 / +0.004, 0.563 vs 0.548, 6 of 11. Tracker numbers are stale (McNemar p 0.125 is unchanged). |
| 2 | Low | THESIS_STATUS.md line 322 (B6) | B6 calls it the "issue-type head (telemetry)"; the chosen candidate uses telemetry + profile. |
| 3 | Low | orion_ew/issue_type.py:33 | Tree count 400 is hard-coded; the "same settings as production" idea used in M1 / M3 / T22 does not apply here (production has 2,000 trees). Not wrong, but undocumented outside the md text. |
| 4 | Low | orion_ew/issue_type.py:71-73 | The adoption rule is checked for the best-by-mean candidate only; a candidate that meets the rule on both folds but has a lower mean would never be considered. Not reached today (all gains < 0.02). |
| 5 | Low | orion_ew/issue_type.py:54 | Baseline macro-F1 uses "always the most frequent class" while baseline top-k uses frequency ranking - consistent, but macro-F1 of a constant predictor is a weak bar (the root-cause report notes the same). |
| 6 | Low | orion_ew/issue_type.py (labels) | Issue types come from the keyword taxonomy; the head learns keyword labels, not engineer labels (gold labels T30 pending). |

**Could not verify:**
- How orion_ew/text_eval.py picks `best` before `IT.CANDIDATES[best]` (line 152). It reads
  `outputs/thesis/results/issue_type.json` at line 146, so it probably takes `chosen` from there; lines 147-151 not read.

### orion_ew/root_cause_eval.py

**Header.** 142 lines (read in full, lines 1-142), last modified 2026-10-10 (15:31). T33 root-cause significance:
rescores the method chosen by tuning study 7 for mode B (new ticket, text, all causes) and mode Cd (alert,
telemetry, device causes) on the locked week against a class-prior baseline, with the memory built from the
selection weeks only.

Result files (`outputs/thesis/results/`, all 2026-10-10 14:21): `root_cause.md`, `root_cause_significance.csv`,
`root_cause_per_cause.csv`, `root_cause_confusion_B.csv`, `root_cause_confusion_Cd.csv`. Newer than model and tuned
params. Input `outputs/tuning/7_root_cause_results.json` is 2026-10-10 13:47 (study 7 of the 10 Oct retune).

**Where it fits.** T33 (THESIS_STATUS.md line 48). Called by scripts/regenerate_results.py:steps (line 30, step
"root_cause") and so by scripts/freeze_results.py step 1; CLI. scripts/build_review_pack.py (line 41) copies the md.
Calls: orion_ew/memory.py (`build_cases`, `DEVICE_SCOPE`), orion_ew/labels.py:label_incidents,
orion_ew/features.py:TelemetryStore, orion_ew/tuning/root_cause.py (`method_scores`, `class_prior`),
orion_ew/tuning/common.py:week_split, orion_ew/evaluation.py (`topk_accuracy`, `mcnemar_test`, `_md`), scikit-learn
metrics.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `outputs/tuning/7_root_cause_results.json` (`C.TUNING_OUT`; boards, chosen labels, study test accuracies) | `run` |
| reads | `artifacts/telemetry.parquet` (via `F.TelemetryStore`) and `artifacts/incidents.parquet` (relabelled with `L.label_incidents`) | `run` -> `MEM.build_cases` |
| writes | `outputs/thesis/results/root_cause_confusion_{B,Cd}.csv` | `run` |
| writes | `outputs/thesis/results/root_cause_significance.csv`, `root_cause_per_cause.csv` | `run` |
| writes | `outputs/thesis/results/root_cause.md` | `write_md` |

**Constants and config used.** `C.LOOKBACK` (21), `C.MIN_COVERAGE` (14), `C.RANDOM_STATE` (42), `C.TUNING_OUT`,
`MEM.DEVICE_SCOPE`. Module constants: `N_BOOT` 2000, `MODES` {B, Cd}. Hard-coded: drift tolerance `1e-9` (line 128),
p < 0.05 flag (line 112). Not used: `tuned_params.json["root_cause"]` - the method comes from the study JSON, not
from the deployed settings (note 1).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `macro_f1(y, pred, classes)` (31-32) | Macro-F1 over the fixed class list, 0 for empty classes. | -> float | none | `boot_f1`, `run` |
| `boot_f1(y, p_model, p_base, classes, n_boot=N_BOOT)` (35-43) | Plain (not stratified) bootstrap of model macro-F1 and of model minus baseline; two-sided bootstrap p from the sign of the difference. | -> (model CI, diff CI, p) | randomness: `default_rng(42)` | `run` |
| `run(log=print, n_boot=N_BOOT)` (46-101) | Loads study 7, rebuilds the case library with the production window, splits selection / locked weeks; per mode: finds the study's chosen board row, scores locked-week tickets with a memory of selection-week cases in scope, builds the class prior, top-1 / top-3 with McNemar, macro-F1 with bootstrap, per-cause precision / recall / F1 / in-top-3, confusion matrix; records the gap to the study's own test accuracies. | -> summary DataFrame | writes 4 CSVs + md | regenerate_results, `__main__` |
| `write_md(sm, pc, confusions, dev_weeks, test_week, n_boot, drifts=None)` (104-138) | Summary table with significance flags, verdict bullets, a "data changed since study 7" paragraph only if the gap > 1e-9, per-cause table and confusion matrices. | -> none | writes md | `run` |
| `__main__` (141-142) | `run()`. | | | CLI |

**Method choice, memory and baseline** (verbatim, orion_ew/root_cause_eval.py:run, lines 49-69):

```python
    store = F.TelemetryStore()
    cases, x_b, x_c = MEM.build_cases(store, L.label_incidents(pd.read_parquet(C.INCIDENTS)), C.LOOKBACK,
                                      C.MIN_COVERAGE)
    dev, test, dev_weeks, test_week = week_split(cases)
    scope = {"B": np.ones(len(cases), bool), "Cd": cases["root_cause"].isin(MEM.DEVICE_SCOPE).to_numpy()}
    xs = {"B": x_b, "Cd": x_c}
    summary, per_cause, confusions, drifts = [], [], {}, {}
    for mode, title in MODES.items():
        chosen = next(r for r in study["boards"][mode] if r["label"] == study["extra"][mode]["chosen"])
        classes = np.array(sorted(cases.loc[scope[mode], "root_cause"].unique()))
        mem, q = dev & scope[mode], test & scope[mode]
        y = cases.loc[q, "root_cause"].to_numpy()
        sc = RC.method_scores(chosen["cfg"], mode, cases[mem], xs[mode][mem], cases[q], xs[mode][q], classes)
        prior = RC.class_prior(cases.loc[mem, "root_cause"].to_numpy(), classes)
        res, hits = EV.topk_accuracy(y, sc, classes)
        base, bhits = EV.topk_accuracy(y, np.tile(prior, (len(y), 1)), classes)
        pred, bpred = classes[sc.argmax(1)], classes[np.full(len(y), prior.argmax())]
        f1_ci, d_ci, d_p = boot_f1(y, pred, bpred, classes, n_boot)
        drift = abs(res["top1"]["value"] - chosen["test_acc1"]) + abs(res["top3"]["value"] - chosen["test_acc3"])
        # Exact on the data study 7 ran on; after new data (S0) the case library differs, so record the gap.
        drifts[title] = (chosen["test_acc1"], chosen["test_acc3"], drift)
```

Leak guard: memory = selection-week cases only (`mem = dev & scope`), queries = locked-week cases. The class list
`classes` is taken from all weeks (line 58), which only fixes the label set, not the scores.

**Chosen methods (read-only from `outputs/tuning/7_root_cause_results.json`).** Mode B: "Text Logistic Regression
{'C': 10, 'class_weight': 'balanced'}" (study test_acc1 0.6370463078848561, test_acc3 0.8973717146433041). Mode Cd:
"Random-forest proximity (min leaf 1) | k=3 | similarity | prior λ=0.4", a retrieval method (study test_acc1
0.33993399339933994, test_acc3 0.7722772277227723). `artifacts/tuned_params.json` `root_cause.mode_c` is different:
`kind` "tel_classifier", family "Random Forest", `min_samples_leaf` 5, `prior_blend` 0.2, `extra_groups`
["System event log"].

**Results as written** (outputs/thesis/results/root_cause.md): mode B, n 799: top-1 0.637 (0.603-0.670) vs 0.422
(0.388-0.456), McNemar p 8.07e-27; top-3 0.897 (0.874-0.917) vs 0.696 (0.663-0.727); macro-F1 0.378 (0.339-0.415) vs
0.054. Mode Cd, n 303: top-1 0.340 (0.289-0.395) vs 0.264 (0.218-0.316), p 0.025; top-3 0.772 (0.722-0.816) vs 0.789
(0.739-0.831), p 0.542; macro-F1 0.219 (0.173-0.263) vs 0.070. No "data changed" paragraph, so the rescored
accuracies equal the study's (gap <= 1e-9) - consistent with "Reproduces study 7 exactly".

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/root_cause_eval.py:57, 125-126 ("Methods = study 7 winners as deployed") | For mode Cd the module tests the study-7 board winner (RF-proximity retrieval, k 3, prior 0.4). The deployed mode C in `tuned_params.json` is a different method (RF classifier, leaf 5, prior 0.2, extra group "System event log"), chosen by study 7's extra-table override. The Cd significance result (top-1 p 0.025) is therefore not about the deployed method, and the report says it is. Mode B matches. |
| 2 | Medium | orion_ew/root_cause_eval.py:5 (docstring "what alerts show") | Since P3, alerts show no root cause (orion_ew/predict.py:139 sets `root_cause` to None). Mode Cd is not shown anywhere in the product, so "what alerts show" is stale. |
| 3 | Low | orion_ew/root_cause_eval.py:35-43 | Macro-F1 bootstrap is not stratified by class; rare classes (support 1-4) may be absent from resamples, which makes the CI unstable. The md already calls macro-F1 vs a constant baseline "a weak test". |
| 4 | Low | orion_ew/root_cause_eval.py:106 | `pfmt` prints "< 0.0005" for p = 0, so the verdict line reads "p = < 0.0005" (cosmetic). |
| 5 | Low | orion_ew/root_cause_eval.py:51 | Rebuilds the whole case library (telemetry store + `build_cases`) instead of reading `artifacts/root_cause_cases.parquet`; slow and duplicates the memory step, but needed to get the per-week split. |
| 6 | Low | orion_ew/root_cause_eval.py:57 | `next(...)` raises a bare `StopIteration` if the chosen label is not on the board (for example after the extra-table override changes the label format). No clear error message. |

**Could not verify:**
- Whether `RC.method_scores` for the Cd board config uses the same feature set (`x_c`) as study 7 did for its extra-table rows (tuning/root_cause.py not read here).

### orion_ew/retrieval_eval.py

**Header.** 171 lines (read in full, lines 1-171), last modified 2026-10-10 (15:31). T34 similar-incident
retrieval: for each locked-week incident, do the top-5 "refer to these past incidents" lists contain incidents with
the same root cause? Compares TF-IDF, sentence embeddings, a text + telemetry hybrid and random for new tickets, and a
telemetry retrieval and random for alerts.

Result files (`outputs/thesis/results/`, all **2026-10-09 15:00**): `retrieval.md`, `retrieval.csv`,
`retrieval_paired.csv`. These are OLDER than `artifacts/model.joblib` (2026-10-10 14:01) and
`artifacts/tuned_params.json` (2026-10-10 13:51), and older than the 10 Oct Orion top-up and retune (window 21 / 14).
They describe an earlier case library.

**Where it fits.** T34 (THESIS_STATUS.md line 49); product decision P6 (orion_ew/memory.py:build_reference_sim,
lines 500-507, cites "retrieval_eval: MRR -0.005, p = 0.38"). Not in scripts/regenerate_results.py; run by
scripts/freeze_results.py step 10 ("retrieval") and by hand. Not in scripts/build_review_pack.py. Calls:
orion_ew/memory.py (`build_cases`, `DEVICE_SCOPE`, `TextCosine`, `build_similarity`), orion_ew/labels.py:
label_incidents, orion_ew/features.py:TelemetryStore, orion_ew/tuning/common.py:week_split,
orion_ew/evaluation.py (`retrieval_metrics`, `_md`), `sentence_transformers` (optional).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/telemetry.parquet` (store), `artifacts/incidents.parquet` (relabelled; `resolved_at`, `closed_at`) | `run` |
| reads | local Hugging Face cache for `sentence-transformers/all-MiniLM-L6-v2` (offline) | `embed` |
| writes | `outputs/thesis/results/retrieval.csv`, `retrieval_paired.csv` | `run` |
| writes | `outputs/thesis/results/retrieval.md` | `write_md` |

**Constants and config used.** `C.LOOKBACK`, `C.MIN_COVERAGE`, `C.RANDOM_STATE` (42), `MEM.DEVICE_SCOPE`. Module
constants (hard-coded, not in config or tuned_params): `EMBED_MODEL`, `KS` (1, 3, 5), `TOP` 5, `N_BOOT` 2000,
`HYBRID` {alpha 0.9, tel_spec rf leaf 5}, `ALERT_SPEC` {pca, 10}; min-max floor `1e-9` (line 92). Sets the
environment variable `HF_HUB_OFFLINE=1` if not set (line 58).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `per_query(rel)` (35-48) | Per-query MRR, hit@k, precision@k, nDCG@k from a [queries x 5] relevance matrix. | bool matrix -> dict of arrays | none | `run` |
| `ranked(sim, eligible, rng=None)` (51-54) | Top-5 memory indices per query among eligible items; with `rng`, random scores instead of `sim`. Ineligible items get -inf. | -> int matrix | uses `rng` | `run` |
| `embed(texts)` (57-61) | Encodes texts with the local sentence-transformer (CPU, normalised). | list -> ndarray | sets env var; loads a model | `run` |
| `run(log=print, n_boot=N_BOOT)` (64-122) | Rebuilds cases, adds `fixed_at` (resolved, else closed), splits weeks; per mode: memory = selection-week cases in scope with a fix time; queries = locked-week cases in scope; eligibility = memory fixed before query opened; builds the method similarity matrices; ranks, computes relevance (same root cause and eligible), per-query metrics, cross-checks with `EV.retrieval_metrics`, chance precision, bootstrap CIs. Writes CSVs and md. | -> DataFrame | writes 3 files; shared `rng` (seed 42) for random ranking and all bootstraps | freeze_results, `__main__` |
| `paired(per, n_boot)` (125-143) | Paired bootstrap over queries of MRR and P@3 differences: every method vs random, and embeddings / hybrid vs TF-IDF. | -> DataFrame | own `rng` (seed 42) | `run` |
| `write_md(tab, pairs, dev_weeks, test_week, n_boot)` (146-167) | Main table, paired table, metric notes. | -> none | writes md | `run` |
| `__main__` (170-171) | `run()`. | | | CLI |

**Memory, eligibility (leak guard) and methods** (verbatim, orion_ew/retrieval_eval.py:run, lines 75-97):

```python
    for mode, scope, x in (("New ticket (all causes)", np.ones(len(cases), bool), x_b),
                           ("Alert (device causes)", device, x_c)):
        m, q = dev & scope & cases["fixed_at"].notna().to_numpy(), test & scope
        mem, qry = cases[m].reset_index(drop=True), cases[q].reset_index(drop=True)
        eligible = (mem["fixed_at"].to_numpy()[None, :] < qry["opened_at"].to_numpy()[:, None])
        ym, yq, tm, tq = mem["root_cause"].to_numpy(), qry["root_cause"].to_numpy(), mem["text"].to_numpy(), \
            qry["text"].to_numpy()
        methods = {}
        if mode.startswith("New"):
            ts = MEM.TextCosine().fit(x[m], ym, tm).sim(x[q], tq)
            methods["TF-IDF cosine (text)"] = ts
            try:
                em, eq = embed(tm), embed(tq)
                methods["Sentence embeddings (all-MiniLM-L6-v2)"] = eq @ em.T
            except Exception as e:   # model missing offline: report TF-IDF only
                log(f"  embeddings unavailable ({type(e).__name__}: {e}); TF-IDF only")
            b = MEM.build_similarity(HYBRID["tel_spec"]).fit(x[m], ym, tm).sim(x[q], tq)
            b = (b - b.min(1, keepdims=True)) / np.maximum(np.ptp(b, axis=1, keepdims=True), 1e-9)
            methods["Deployed hybrid (0.9 text + 0.1 telemetry)"] = HYBRID["alpha"] * ts + (1 - HYBRID["alpha"]) * b
        else:
            methods["Deployed telemetry retrieval (PCA-whitened, 10 comps)"] = (
                MEM.build_similarity(ALERT_SPEC).fit(x[m], ym, tm).sim(x[q], tq))
        methods["Random past incidents (baseline)"] = None
```

The memory only holds selection-week incidents that were fixed before the query was opened; similarity models are
fitted on memory rows only. The query is never in its own memory (different weeks).

**What is deployed today** (orion_ew/memory.py:build_reference_sim, lines 500-507, and `tuned_params.json`
`root_cause`): mode B references use ticket text only (`ref_spec` {"sim": "text"}, P6); mode C (`tel_classifier`, no
`ref_spec`) falls back to `build_similarity({"sim": "cosine"})`, not the PCA-whitened retrieval.

**Results as written** (outputs/thesis/results/retrieval.md, 9 Oct): new tickets, 678 queries: TF-IDF P@3 0.598
(0.566-0.629), MRR 0.701 (0.670-0.731); embeddings P@3 0.623 (0.593-0.653), MRR 0.716 (0.687-0.745); hybrid MRR 0.696;
random MRR 0.445. Embeddings vs TF-IDF: P@3 +0.025 (+0.005 to +0.043), p 0.014; MRR +0.015 (-0.007 to +0.038), p
0.179. Hybrid vs TF-IDF MRR -0.005, p 0.377. Alerts, 194 queries: telemetry retrieval MRR 0.467 (0.414-0.523) vs
random 0.404 (0.352-0.460), p 0.078.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/retrieval_eval.py:9-10, 30-31, 93, 95 | The rows labelled "Deployed hybrid (0.9 text + 0.1 telemetry)" and "Deployed telemetry retrieval (PCA-whitened, 10 comps)" are not what is deployed now: since P6 mode B references are text only, and production mode C has no PCA reference spec (cosine fallback). `HYBRID` and `ALERT_SPEC` are hard-coded copies of an older tuned state, not read from `tuned_params.json`. |
| 2 | High | result file dates | Results are from 2026-10-09 15:00, before the 10 Oct top-up, retune (window 21 / 14) and model. Evidence: 678 / 194 queries here vs 799 / 303 locked-week tickets in root_cause.md (10 Oct) on the same week. The thesis numbers for T34 do not describe the current data. Not in regenerate_results, so a normal regenerate does not refresh them. |
| 3 | Medium | THESIS_STATUS.md line 49 (T34) vs retrieval.md | Tracker says embeddings P@3 "+0.025, p = 0.009" and MRR "p = 0.19"; the file says p 0.014 and 0.179. |
| 4 | Medium | orion_ew/retrieval_eval.py:86-90 | If the embedding model cannot load, the exception is swallowed (only a log line) and the embeddings row silently disappears from the report; the paired table then lacks the T34 headline comparison. |
| 5 | Low | orion_ew/retrieval_eval.py:74, 101, 112 | One `rng` serves the random baseline ranking and every bootstrap, so a method's CI depends on the order in which methods run. Seeded (42), reproducible, but CIs are not paired across methods (the `paired` function handles that). |
| 6 | Low | orion_ew/retrieval_eval.py:91-92 | The telemetry part of the hybrid is min-max scaled per query over the whole memory, including ineligible items; production `Hybrid` (memory.py:242-258) may scale differently. |
| 7 | Low | orion_ew/retrieval_eval.py:70 | Fix time falls back to `closed_at` when `resolved_at` is missing; memory items with neither are dropped (`notna`), which can bias the memory to quickly closed tickets. |
| 8 | Low | orion_ew/retrieval_eval.py:57-61 | `embed` loads the model twice per run (memory texts and query texts). |

**Could not verify:**
- Whether `MEM.TextCosine` here uses the same tuned text settings as production references (memory.py:228-240 not re-read).
- The exact cause of 678 vs 799 queries (older data is the likely cause; the code path for `q` has no fix-time filter).

### orion_ew/frozen_eval.py

**Header.** 217 lines (read in full, lines 1-217), last modified 2026-10-11 (17:20). M5 prospective test: the
model frozen with labels up to 13 Sep (`artifacts/frozen/2026-09-13/`) and the current model score devices in
W38-W41 (14 Sep - 10 Oct), against two hardware-model rate baselines (current and frozen-time), with a by-week table,
an "unseen devices" table and a D11 with/without check.

Result files: `outputs/thesis/results/m5_frozen_new_weeks.md` (2026-10-11 17:23) and
`artifacts/eval/m5_new_weeks_predictions.parquet` (2026-10-11 17:23). Both newer than model and tuned params. Frozen
inputs: `artifacts/frozen/2026-09-13/model.joblib` and `model_card.json` (2026-10-09 16:02; card window lookback 21,
gap 3, min coverage 7; Extra Trees, 2000 trees), `artifacts/pre_s0/training_set.parquet` (2026-10-09 13:09, 11,941
rows) and `artifacts/pre_s0/devices.parquet` (2026-10-04 21:25).

**Where it fits.** M5 (THESIS_STATUS.md line 314), F3 wording (line 326), B2 fair baseline (line 317), limitations
L29 / L30 (lines 134-135). Run by scripts/freeze_results.py step 13 and by hand; not in regenerate_results.
Reused by orion_ew/log_fusion.py:prospective (lines 151-158, `FE.cohort`, F5), orion_ew/metric_anomaly.py (lines
171-173, `FE.cohort` + the predictions parquet, B1), orion_ew/outcomes.py (line 22, `FROZEN`, B8) and
orion_ew/fleet_new_weeks.py (reads the predictions parquet, F6). scripts/build_review_pack.py (line 39) copies the
md. Calls: orion_ew/features.py (`TelemetryStore`, `feature_matrix`, `profile_codes`, `to_day`,
`build_training_set`), orion_ew/model.py (`load`, `target_frame`, `fit`, `model_x`), orion_ew/baselines.py:scores,
orion_ew/evaluation.py (`auc_with_ci`, `pr_auc_with_ci`, `delong_test`, `_md`), `joblib`.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/telemetry.parquet` (store), `artifacts/incidents.parquet`, `artifacts/devices.parquet` | `cohort`, `d11_check` |
| reads | `artifacts/frozen/2026-09-13/model.joblib` (`["models"]["hw"]`) | `scores` |
| reads | `artifacts/model.joblib` (via `M.load()`) and `artifacts/training_set.parquet` | `scores` |
| reads | `artifacts/pre_s0/training_set.parquet`, `artifacts/pre_s0/devices.parquet` | `scores`, `run` |
| reads | `artifacts/frozen/2026-09-13/model_card.json` (`targets.hw.auc`) | `run` |
| deletes | `artifacts/eval/m5_w40_predictions.parquet`, `outputs/thesis/results/m5_frozen_w40.md` (if present) | `run` |
| writes | `artifacts/eval/m5_new_weeks_predictions.parquet` (no host column; seen flag, y, group, week, 4 scores) | `run` |
| writes | `outputs/thesis/results/m5_frozen_new_weeks.md` | `run` |

**Constants and config used.** `C.LOOKBACK` (21), `C.GAP` (3), `C.MIN_COVERAGE` (14), `C.RECENT_TICKET_DAYS` (14),
`C.FEATURE_COLS`, `C.RANDOM_STATE` (42), `C.OTHER_TICKETS_AS_NEGATIVES` (temporarily changed in `d11_check`).
Module constants (hard-coded): `FROZEN` path, `PERIOD` ("2026-09-14", "2026-10-10"), `N_BOOT` 2000, `GROUPS`,
`CONTRASTS`, `seeds=3`. Hard-coded numbers in report text: "11,941 devices" (line 187), "6,897 ticket devices"
(line 204), "minimum coverage 7 -> 14 days", "frozen 9 Oct".

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `cohort(store, log=print)` (35-68) | Builds the W38-W41 population: first device-health ticket per host in the period (group y), first ticket of hosts with no device-health ticket in the period (group other); drops hosts with any ticket in the 14 days before their reference ticket; clean controls = control-pool hosts with no ticket at all, reference dates drawn from the positives' dates; features for the window ending GAP days before the reference date; coverage >= 14; profile codes appended. | store -> (rows with features, model matrix, devices) | randomness: `default_rng(42)` | `run`, log_fusion, metric_anomaly |
| `scores(rows, xm, devices)` (71-89) | Four scores: frozen model, current model, hardware-model rate fitted on the current training set (D11 target), hardware-model rate fitted on the pre-S0 training set restricted to device-health + clean rows (frozen-time baseline, B2). | -> dict name -> array | file reads | `run` |
| `table(rows, sc, n_boot)` (96-107) | For each contrast (vs clean, vs other, vs everyone) and score: ROC-AUC with bootstrap CI, PR-AUC with base rate, DeLong p vs the first score in `sc`. | -> DataFrame | none (seeded in evaluation.py) | `run`, `d11_check` |
| `by_week(rows, sc)` (110-122) | Point ROC-AUC per ISO week for "vs clean" and "vs everyone", with group counts. | -> DataFrame | none | `run` |
| `d11_check(store, rows, xm, n_boot, seeds=3)` (125-141) | Rebuilds the training set twice (D11 off / on) by flipping the global config flag, fits the production predictor 3 times per arm with `C.RANDOM_STATE` = 42, 43, 44, averages scores, restores the globals in `finally`. | -> DataFrame (via `table`) | mutates global config during the call; 6 fits | `run` |
| `run(log=print, n_boot=N_BOOT)` (144-213) | Cohort, scores, "seen" = hosts in the pre-S0 training set, tables (all / unseen / by week / D11), deletes the old W40 files, saves predictions, writes the md (method text, F3 reading guide, tables, coverage, caveats). | -> none | deletes 2 old files, writes 2 files | freeze_results, `__main__` |
| `__main__` (216-217) | `run()`. | | | CLI |

**Cohort construction** (verbatim, orion_ew/frozen_eval.py:cohort, lines 35-58):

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
```

Note: a host is a positive here even if it had a device-health ticket before 14 Sep (only tickets in the 14 days
before the reference ticket exclude it). Clean controls come from the same control pool that both models were
trained on (with earlier reference windows).

**The frozen-time baseline (B2)** (verbatim, orion_ew/frozen_eval.py:scores, lines 71-89):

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

A read-only count on `artifacts/pre_s0/training_set.parquet` gives 11,941 rows in total and 9,771 rows after the
filter on line 81 (device-health + clean controls). The report's "11,941 devices" is the unfiltered count; the
frozen-time baseline is fitted on the 9,771 rows.

**D11 check and the global seed** (verbatim, orion_ew/frozen_eval.py:d11_check, lines 125-141):

```python
def d11_check(store, rows, xm, n_boot, seeds=3):
    """Same data and settings, trained with and without other-ticket negatives (D11); seed-averaged scores."""
    inc, dev = pd.read_parquet(C.INCIDENTS), pd.read_parquet(C.DEVICES)
    flag, seed0, sc = C.OTHER_TICKETS_AS_NEGATIVES, C.RANDOM_STATE, {}
    try:
        for name, other in (("Clean controls only", False), ("D11: + other-ticket devices", True)):
            C.OTHER_TICKETS_AS_NEGATIVES = other
            tr = F.build_training_set(store, inc, dev, None, lambda *a: None, write=False)
            df = M.target_frame(tr[tr["source"] != "feedback"], "hw")[0]
            runs = []
            for k in range(seeds):
                C.RANDOM_STATE = seed0 + k
                runs.append(M.fit(M.model_x(df), df["label_hw"].to_numpy()).predict_proba(xm)[:, 1])
            sc[name] = np.mean(runs, axis=0)
    finally:
        C.OTHER_TICKETS_AS_NEGATIVES, C.RANDOM_STATE = flag, seed0
    return table(rows, sc, n_boot)
```

Two side effects of the global seed: (a) orion_ew/estimators.py builds the Extra Trees once at import with
`random_state=RS` (line 25, `RS = C.RANDOM_STATE`; line 56) and `predictor_pipeline` clones it (line 139), so the
three "seeds" do not change the trees - only the profile `TargetEncoder` (estimators.py line 171 reads
`C.RANDOM_STATE` at call time) varies; (b) the second arm's `build_training_set` runs while `C.RANDOM_STATE` is
still 44 from the first arm's last fit, so its control reference dates (features.py, `default_rng(C.RANDOM_STATE)`)
are drawn with a different seed from the first arm's (42).

**Results as written** (outputs/thesis/results/m5_frozen_new_weeks.md): 1,250 device-health, 5,535 other-ticket,
8,225 clean-control devices. Vs clean controls: frozen 0.692 (0.676-0.706), current 0.749 (0.735-0.762),
hardware-model rate 0.736 (0.723-0.749), frozen-time rate 0.682 (0.666-0.696), p vs frozen 0.101. Vs everyone:
frozen 0.656 (0.640-0.671), frozen-time rate 0.653 (0.637-0.668), p 0.6. Unseen devices, vs clean controls: 1,181
positives and **169** negatives; frozen 0.657 (0.616-0.700) vs frozen-time rate 0.738 (0.702-0.778), p 1.85e-05.
D11 check vs other tickets: clean-only 0.493 (0.474-0.513), D11 0.556 (0.538-0.576), p 2.31e-35. Frozen model on its
own W37: 0.768.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/frozen_eval.py:51, 150-154; report "Nothing from these weeks reached training" | Weeks are new, devices are not. Only 169 of the 8,225 clean controls are absent from the frozen model's (pre-S0) training set, so the headline "vs clean controls" mostly scores controls the frozen model was trained on as negatives (earlier windows). On devices it never saw, the frozen model is clearly BELOW the fair frozen-time baseline (0.657 vs 0.738, p 1.85e-05), while the headline says they tie (0.692 vs 0.682, p 0.10). The reading guide (F3) does not mention this; the "unseen" table is shown without comment. |
| 2 | Medium | orion_ew/frozen_eval.py:136, 132 | "Scores averaged over 3 seeds" is mostly a no-op: the Extra Trees seed is fixed at import (estimators.py:25, 56, 139); only the target-encoder seed changes. And the D11 arm's training set is built with seed 44, the clean arm's with 42, so the two arms differ in control reference dates as well as in D11 - the check is not fully "controlled". |
| 3 | Medium | orion_ew/frozen_eval.py:41-48 | Positives are "first device-health ticket in the period"; earlier device-health tickets (before 31 Aug) do not exclude a device. Such devices can be training positives of both models. 69 positives (1,250 - 1,181) are "seen" by the frozen model. Docstring line 6 describes the rule correctly; the report does not say positives may be repeat devices. |
| 4 | Medium | orion_ew/frozen_eval.py:150-152 | "Seen" means "in the pre-S0 training set", which is right for the frozen model only. The "unseen" table also shows current-model rows, but the current model trained on many more devices (S0 + top-up), so current-model rows there are not "never seen". |
| 5 | Low | orion_ew/frozen_eval.py:187 | "11,941 devices" is typed in and counts all pre-S0 rows; the frozen-time baseline (and the frozen model's device-health target) use 9,771 (count above). |
| 6 | Low | orion_ew/frozen_eval.py:159-161, 209-211 | `run` deletes `m5_w40_predictions.parquet` and `m5_frozen_w40.md` without a copy (silent destructive side effect; earlier results are lost). |
| 7 | Low | orion_ew/frozen_eval.py:128-140 | `d11_check` mutates global config (`C.OTHER_TICKETS_AS_NEGATIVES`, `C.RANDOM_STATE`); restored in `finally`, but any concurrent import-time reader would see the changed value. |
| 8 | Low | orion_ew/frozen_eval.py:64 | Profile codes are always appended, regardless of `C.PROFILE`; works because both models use profile today. |
| 9 | Low | orion_ew/frozen_eval.py:96-107, 141 | In `d11_check` output the column is still called "DeLong p vs frozen" although it compares with the clean-only arm (the md explains it in prose). |
| 10 | Low | orion_ew/frozen_eval.py:163 vs fleet_new_weeks.py / metric_anomaly.py | The predictions parquet has no host or key column; consumers must rely on row order matching `cohort()` (fragile coupling). |

**Could not verify:**
- Whether `artifacts/pre_s0/training_set.parquet` is byte-for-byte the frozen model's training set (dates fit: 9 Oct 13:09 vs model 16:02).
- How many W38-W41 positives had a device-health ticket before 14 Sep (note 3), beyond the 69 "seen" ones.

### orion_ew/fleet_new_weeks.py

**Header.** 126 lines (read in full, lines 1-126), last modified 2026-10-11 (17:20). F6: fleet-scale PR-AUC,
precision and recall at 10 and 50 alerts a day on W38-W41, from the M5 predictions, with the fleet size taken from
the 27 Jul - 13 Sep Orion count (assumption stated in the report).

Result files (`outputs/thesis/results/`, all 2026-10-11 17:24): `fleet_new_weeks.md`, `fleet_new_weeks.csv`,
`fleet_new_weeks.json`. Newer than model, tuned params and the M5 predictions (17:23).

**Where it fits.** F6 (THESIS_STATUS.md line 332; also B2 line 317 "F6 rerun"). Run by scripts/freeze_results.py
step 14 ("needs M5 predictions") and by hand; not in regenerate_results. scripts/build_review_pack.py (line 43)
copies the md. Calls: orion_ew/evaluation.py (`pr_auc_with_ci`, `precision_at_capacity`, `_md`),
orion_ew/features.py:virtual_hosts.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/eval/m5_new_weeks_predictions.parquet` (`PRED`, written by orion_ew/frozen_eval.py) | `run` |
| reads | `artifacts/incidents.parquet` (hosts), `artifacts/devices.parquet` (host, pool; `is_virtual` via `virtual_hosts`) | `fleet_weights` |
| reads | `outputs/thesis/results/rq1_core.json`, `capacity.csv` (2026-10-11 17:21) and `outputs/thesis/results_pre_s0/rq1_core.json`, `capacity.csv` (2026-10-09 20:04) | `w37_reference` |
| writes | `outputs/thesis/results/fleet_new_weeks.csv` | `run` |
| writes | `outputs/thesis/results/fleet_new_weeks.md`, `fleet_new_weeks.json` | `run` |

**Constants and config used.** `C.FLEET_ORION_DEVICES` (367,084), `C.FLEET_TICKET_DEVICES` (2,781),
`C.FLEET_NO_TICKET_DEVICES`, `C.ALERT_CAPACITY` (budgets 10 and 50), `C.MIN_COVERAGE` (14), `C.EXCLUDE_VIRTUAL`.
Module constants: `N_DAYS` 27 (hard-coded; equals the length of `frozen_eval.PERIOD` but not derived from it),
`BUDGETS`, `N_BOOT` 2000. Report text hard-codes "4.13 GB, about $0.026".

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `fleet_weights(d)` (26-39) | Clean pool = control-pool hosts with no ticket at all; eligible share = scored controls / clean pool (VMs and low-coverage controls count as ineligible); eligible fleet = no-ticket fleet x share; per-row negative fraction = scored controls / eligible fleet for controls, 1 for all other rows. | predictions -> (per-row fraction array, info dict) | file reads | `run` |
| `evaluate(d, nfw, n_boot=N_BOOT)` (42-59) | For every score column starting with "Frozen", "Current" or "Hardware": fleet PR-AUC with CI and lift over the fleet base rate, fleet precision (CI) and recall at each budget over 27 days. Role label: primary / secondary / baseline. | -> DataFrame (+ hidden `_fleet_base`) | none (seeded in evaluation.py) | `run` |
| `w37_reference()` (62-81) | W37 fleet PR-AUC and fleet precision at the same budgets for the current model (`results/`) and the frozen model at freeze time (`results_pre_s0/`). Skips a folder silently if its `rq1_core.json` is missing. | -> DataFrame | file reads | `run` |
| `run(log=print, n_boot=N_BOOT)` (84-122) | Weights, table, CSV; md with the cohort, the fleet-size assumption (numbers from config and `info`), fleet base rate, W38-W41 table and W37 reference; JSON with the assumption. | -> (table, info) | writes 3 files | freeze_results, `__main__` |
| `__main__` (125-126) | `run()`. | | | CLI |

**Fleet scaling** (verbatim, orion_ew/fleet_new_weeks.py:fleet_weights, lines 26-39):

```python
def fleet_weights(d):
    """Per-row negative sampling fraction: controls = sampled share of the eligible no-ticket fleet, others = 1."""
    from .features import virtual_hosts
    inc = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    clean = set(dev.loc[dev["pool"] == "control_pull", "host"]) - inc
    n_ctrl = int((d["group"] == "control").sum())
    eligible_share = n_ctrl / len(clean)     # VMs and devices without 14 days of telemetry count as ineligible
    eligible_fleet = C.FLEET_NO_TICKET_DEVICES * eligible_share
    nf = n_ctrl / eligible_fleet
    info = {"clean_controls_pulled": len(clean), "controls_scored": n_ctrl, "eligible_share": eligible_share,
            "eligible_fleet": eligible_fleet, "neg_fraction": nf, "one_control_stands_for": 1 / nf,
            "virtual_excluded": len(clean & virtual_hosts()) if C.EXCLUDE_VIRTUAL else 0}
    return np.where(d["group"].to_numpy() == "control", nf, 1.0), info
```

orion_ew/evaluation.py:_class_weights (lines 87-99) turns the per-row fraction into weights 1 / fraction (37.37 per
control here, 1 per ticket device). `virtual_excluded` (759 in the JSON) is only reported; VMs are already in the
denominator `len(clean)` and so count as ineligible.

**Results as written** (outputs/thesis/results/fleet_new_weeks.md / .json): 9,748 clean controls pulled, 8,225
scored, eligible share 0.8437628231432088, eligible fleet 307,385 (307385.3277595404), one control = 37 fleet devices
(37.37207632334838), fleet base rate 0.00398. Frozen model: fleet PR-AUC 0.0175 (0.0140-0.0258), precision 0.073
(0.018-0.153) at 10 a day and 0.073 (0.053-0.093) at 50. Current: 0.0253 (0.0198-0.0373), 0.107 / 0.086. Hardware-model
rate: 0.0162 (0.0130-0.0222), 0.096 / 0.071. Frozen-time rate: 0.0126 (0.0104-0.0165), 0.067 / 0.070. W37 reference:
current 0.0540 (0.0329-0.0972); frozen at freeze 0.0265 (0.0096-0.1315).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | THESIS_STATUS.md line 332 (F6) vs fleet_new_weeks.md | F6 row quotes the hardware-model rate at "0.119 / 0.072"; the current file says 0.096 / 0.071 (B2 line 317 already says 0.096). The F6 row is stale. |
| 2 | Medium | orion_ew/fleet_new_weeks.py:4-5, 99-100 | "N alerts a day" = top N x 27 devices from one score per device, and positives are scored on the window just before their ticket (best timing). Real daily ranking re-scores every device every day and repeats alerts; B8 (THESIS_STATUS.md line 139, L33) shows much lower coverage that way. The md states the one-score-per-device rule but not that it is optimistic for positives. |
| 3 | Medium | orion_ew/fleet_new_weeks.py:34; config.py:135 | No-ticket fleet = 367,084 - 2,781 (27 Jul - 13 Sep ticket devices). The cohort alone holds 6,785 ticket devices (1,250 + 5,535) at weight 1, which are also inside the 364,303 "no-ticket" devices the controls stand for. Small double count (stated as an assumption, not as a double count). Same issue as backtest note 6. |
| 4 | Low | orion_ew/fleet_new_weeks.py:102 | Text says the hardware-model rate is "fitted on the current training set", but the table also has the frozen-time rate (B2) row, also labelled "baseline". |
| 5 | Low | orion_ew/evaluation.py:352-357 (used by line 48) | Capacity bootstrap is stratified by label only, not by pool, so the number of heavy-weight controls (37 each) varies between resamples; the md calls it "stratified bootstrap" without saying over what. Wide CIs at 10 a day (0.018-0.153) partly reflect this. |
| 6 | Low | orion_ew/fleet_new_weeks.py:21 | `N_DAYS` 27 duplicates `frozen_eval.PERIOD`; if PERIOD changes, fleet budgets silently use the wrong day count. |
| 7 | Low | orion_ew/fleet_new_weeks.py:66-69 | `w37_reference` skips a missing folder silently; the "frozen at freeze" W37 values come from `results_pre_s0/` (9 Oct 20:04), which is assumed, not checked, to be the frozen model's own report. |

**Could not verify:**
- That `outputs/thesis/results_pre_s0/` was produced by exactly the model in `artifacts/frozen/2026-09-13/` (dates are consistent: frozen model 9 Oct 16:02, folder 20:03-20:04).
- Whether `EV.pr_auc_with_ci` resamples the per-row weights together with the rows (bootstrap_ci with `weights` not re-read here).

## Part 5 - RQ1-RQ3 research modules (log anomaly, LSTM grid, log fusion, knowledge graph)

Reference dates for the "stale result" checks in this part: `artifacts/model.joblib` 2026-10-10 14:01,
`artifacts/tuned_params.json` 2026-10-10 13:51. Settings in force (config.py defaults overridden by
tuned_params.json): `LOOKBACK` 21 (default 30), `MIN_COVERAGE` 14 (default 7), `GAP` 3, Extra Trees with
`n_estimators` = `STABLE_TREES` 2000, `RANDOM_STATE` 42, KG settings from tuned_params.json. The S2 log modules
(log_anomaly, log_lstm_grid) use none of the tuned predictor settings: they have their own hard-coded windows.

### orion_ew/log_anomaly.py

**Header.** 549 lines (read in full, lines 1-549), last modified 2026-10-11 16:33. S2 / RQ1: do unusual
event-log sequences precede device trouble? Unit = device-day; input = the device's log templates (S1) in the 7
days up to that day. Six unsupervised scores (PCA error, Isolation Forest, LOF on template counts; Markov and
DeepLog-style LSTM surprise on sequences) and two baselines (event volume, "any Critical event in window") are
compared on two labels (Critical event 1-3 days later; device-health ticket 3-9 days later). F4 sections
(11 Oct) add the rule definition, with/without-Critical groups, thresholded P/R/F1, per event type and the LSTM
setup.

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `artifacts/log_anomaly_scores.parquet` | 2026-10-10 13:48 | Written only by `run`. Older than the code (11 Oct 16:33); `report_only` reuses it. Not related to `model.joblib` (S2 does not use the predictor). |
| `outputs/thesis/results/s2_log_anomaly.md` | 2026-10-11 20:48 | Last written by orion_ew/log_lstm_grid.py (B3 sections appended), after the code. |

**Where it fits.** S2 (THESIS_STATUS.md line 310), F4 (line 330), limitation L25 (line 130); B3 builds on it.
Callers (grep): scripts/freeze_results.py step `s2_anomaly` (line 59, runs `python -m orion_ew.log_anomaly`,
i.e. the full `run`, not `--report-only`); orion_ew/log_lstm_grid.py (line 33, `import log_anomaly as LA`);
orion_ew/metric_anomaly.py (line 197 imports `load_events`, `_any_between`, `_days_by_host`; lines 291 and 311 read
`log_anomaly_scores.parquet`); orion_ew/kg_stats.py (line 165 reads `log_anomaly_scores.parquet`). Not in
scripts/regenerate_results.py or run_pipeline.py. Calls: orion_ew/logs.py (`EVENTS`, `log_hosts`; `log_hosts`
drops virtual machines when `C.EXCLUDE_VIRTUAL`), orion_ew/evaluation.py:_md, sklearn, torch, joblib.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/log_events.parquet` (`logs.EVENTS`) | `load_events` |
| reads | `artifacts/devices.parquet` (`C.DEVICES`) | `device_days`, `write_md` |
| reads | `artifacts/incidents.parquet` (`C.INCIDENTS`: host, opened_at, is_hardware) | `labels`, `write_md` |
| reads | `artifacts/log_templates.parquet` (optional, template text) | `f4_lines` |
| reads | `artifacts/log_anomaly_scores.parquet` | `report_only` |
| writes | `artifacts/log_anomaly_scores.parquet` | `run` |
| writes | `outputs/thesis/results/s2_log_anomaly.md` | `write_md` |

**Constants and config used.** Config: `C.RANDOM_STATE` (42, all seeds), `C.DEVICES`, `C.INCIDENTS`,
`C.ARTIFACTS`, `C.THESIS_OUT`, `C.EXCLUDE_VIRTUAL` (through `log_hosts`). Not used: `LOOKBACK`, `GAP`,
`MIN_COVERAGE`, `LABEL_END`. Hard-coded, not in config: `WIN` 7, `SEQ_CAP` 200 (never used), `CTX` 10, `TOPG` 5,
`N_BOOT` 1000, all split dates in `SPLITS` and `THRESHOLD_DAYS` (lines 37-41), label offsets (1, 3) and (3, 9),
known-problem window 14 days (line 220), `LSTM_CFG` (lines 42-43), PCA `n_components` 10, Isolation Forest 300
trees, LOF `n_neighbors` 35 on a 20,000-row subsample, top-5% share, joblib `n_jobs=6`, percentile grid 50-99.9
for thresholds, event IDs in `EVENT_TYPES` (Kernel-Power 41, "System Crash", StorDiag Error), and the
"about 98%" Kernel-Power share typed into the report text (line 487).

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `load_events()` (54-62) | Reads the S1 event table, drops rows without a timestamp, sorts by host and time, keeps only `log_hosts()` (VMs out), adds day `d`, and sets run count `n` = 1 if absent. | -> events DataFrame | file read | `run`, `report_only`, metric_anomaly, log_lstm_grid |
| `collapse(ev)` (65-68) | Drops consecutive repeats of the same template on the same device (StorDiag floods). Used only for the sequence models. | events -> events | none | `run`, `report_only` |
| `device_days(ev, start, end)` (71-75) | Grid of every log host (event hosts plus device-table hosts, intersected with `log_hosts`) x every day. Devices with no events are kept as "quiet". | -> DataFrame (host, d) | reads `C.DEVICES` | `score_split` |
| `count_matrix(ev, dd, vocab)` (78-91) | Dense float32 matrix [device-days x templates]: sum of run counts `n` over the 7 days d-6..d, built by shifting daily counts by 0-6 days. | -> ndarray | memory: dense matrix | `score_split` |
| `Markov` (95-109): `fit(seqs, k)`, `surprise(s)` | First-order transition matrix with add-one smoothing; row k = sequence start. Surprise per event = -log P(next given previous). | sequences -> per-event surprise | none | `per_event_scores` |
| `LSTMNext` (112-161): `__init__(k, emb, hidden, epochs, seed)`, `_windows(s)`, `fit(seqs)`, `surprise(s)` | DeepLog-style model: embedding (k+1 tokens, padding = k) -> 1-layer LSTM -> linear -> logits over k templates. `_windows` left-pads with token k and makes one 10-event context per event. `fit`: Adam lr 3e-3, batch 1024, cross-entropy, `epochs` passes in a seeded random order. `surprise` returns per-event -log P(true next) and 1 if the true next is outside the top 5. | -> fitted model; (nll, miss) arrays | `torch.manual_seed(seed)` in `__init__`; `torch.Generator().manual_seed(42)` for shuffling; CPU | `per_event_scores`, log_lstm_grid |
| `per_event_scores(seq_ev, fit_end, vocab, log)` (164-180) | Maps templates to integers; training data = per device the last 5,000 events dated <= `fit_end` (from the start of the logs, not from the fit-period start). Fits Markov and LSTM (LSTM only on sequences longer than 1), then scores each device's full history so each event sees its real predecessors. | -> per-event DataFrame (host, d, markov, lstm_nll, lstm_miss) | log line | `score_split` |
| `window_mean(per_ev, dd, cols)` (183-196) | Mean of per-event scores over the 7-day window (sum / count by shifting 0-6 days); 0 when the window is empty. | -> DataFrame aligned to `dd` | none | `score_split` |
| `labels(ev, dd)` (200-221) | Per device-day: `y_critical` = any Critical-level event on d+1..d+3; `y_ticket` = device-health (`is_hardware`) ticket opened on d+3..d+9; `known` = device-health ticket on d-11..d+2 (14 days before d+3). Inner `any_in` does a sorted search. | -> (int array, int array, bool array) | reads incidents | `run` |
| `boot_ci(y, s, groups, f, n_boot)` (225-234) | Bootstrap over devices (resample whole devices); skips resamples with one class; 2.5 / 97.5 percentiles. | -> [lo, hi] | `default_rng(42)` per call (same resamples for every method) | `evaluate` |
| `top_precision(y, s, share=0.05)` (237-239) | Precision of the top 5% scores (stable sort). | -> float | none | `evaluate` |
| `evaluate(frame, label, methods, names)` (242-254) | Per method: ROC-AUC, PR-AUC with device-bootstrap CIs, top-5% precision, base rate. Runs methods in parallel. | -> DataFrame | joblib `n_jobs=6` | `run`, `report_only`, `f4_extras`, log_lstm_grid |
| `METHOD_NAMES` (257-260) | Display names of the 8 scores. | | | |
| `score_split(ev, seq_ev, vocab, crit_templates, fit, test, log)` (263-282) | Builds the device-day grid from fit start to test end, log1p counts, scaler + PCA + Isolation Forest + LOF fitted on days before the test start, sequence scores fitted up to the day before the test start, and the two baselines. | -> device-day frame with 8 scores + `test` flag | seeded (42) | `run` |
| `run(log, n_boot)` (285-310) | Loads events, builds the vocabulary and Critical-template set (all dates), scores both splits, labels them, drops known problems for the ticket label, evaluates on test days, saves all scores, writes the report with F4 extras. `n_boot` is never used. | -> dict | writes parquet + md | freeze_results, `__main__` |
| `report_only(log)` (313-326) | Same report from the saved scores; no refit. Used for F4. | | writes md | `__main__ --report-only` |
| `_days_by_host(ev_sub)` (330-331) | host -> sorted unique event days. | | none | `f4_extras`, metric_anomaly |
| `_any_between(days_by_host, hosts, d, lo, hi)` (334-343) | For each (host, d): any day in d+lo..d+hi. Same logic as `labels.any_in`. | -> bool array | none | `f4_extras`, metric_anomaly |
| `prf(y, pred)` (346-350) | Precision, recall, F1 (0 when empty). | | none | `best_threshold`, `boot_prf`, `thresholded` |
| `best_threshold(y, s)` (353-357) | Threshold maximising F1 over score percentiles 50-98 (step 1) and 99-99.9 (step 0.1). | -> float | none | `thresholded` |
| `boot_prf(y, pred, groups, n_boot)` (360-368) | Device bootstrap CIs for P / R / F1. | | `default_rng(42)` | `thresholded` |
| `thresholded(scores, label)` (371-391) | F4b: per method, threshold chosen on `THRESHOLD_DAYS` selection days (0.5 for the rule), applied to the later report days; P / R / F1 with CIs and flagged share. Known problems dropped for the ticket label. | -> (DataFrame, meta) | joblib `n_jobs=6` | `f4_extras` |
| `f4_extras(scores, ev, seq_ev, crit_templates, log)` (394-426) | F4a: Critical-label test days split by `any_critical` > 0 / == 0. F4b: `thresholded` for both labels. F4c: per event type, label = same type on d+1..d+3, extra baseline = same type in d-6..d. F4d: LSTM training-set size per label (events, devices, first day, fit end). | -> dict | log lines | `run`, `report_only` |
| `_fmt(r)` (429-435) | Formats metric columns "value (lo-hi)". | | none | `f4_lines` |
| `write_md(results, ev, extras)` (438-470) | Header (devices with events, ticket devices, date range), population note (interim vs full), one table per label, then F4 lines. Builds the same table as `_fmt` inline. | | writes `s2_log_anomaly.md` | `run`, `report_only`, log_lstm_grid |
| `f4_lines(x)` (473-544) | Markdown for the rule definition, F4a-F4d. Template names from `log_templates.parquet` if present. F4d prints "Grid tried: none". | -> list of lines | file read | `write_md` |
| `__main__` (547-549) | `report_only()` with `--report-only`, else `run()`. | | | CLI |

**Splits, labels and known problems** (verbatim, orion_ew/log_anomaly.py lines 37-41 and :labels lines 200-221):

```python
SPLITS = {"critical": (("2026-08-07", "2026-08-31"), ("2026-09-01", "2026-09-10"), (1, 3)),
          "ticket": (("2026-08-21", "2026-08-28"), ("2026-08-29", "2026-09-04"), (3, 9))}
# F4 thresholds: chosen on W35-W36 device-days whose label window closes by 6 Sep, reported on later test days.
THRESHOLD_DAYS = {"critical": (("2026-08-24", "2026-09-03"), ("2026-09-04", "2026-09-10")),
                  "ticket": (("2026-08-21", "2026-08-28"), ("2026-08-29", "2026-09-04"))}
...
def labels(ev, dd):
    crit = ev[ev["level"] == "Critical"].groupby("host")["d"].apply(lambda s: np.sort(s.unique()))
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"]).dropna(subset=["host"])
    hw = inc[inc["is_hardware"]].assign(d=lambda x: x["opened_at"].dt.normalize()).groupby("host")["d"] \
        .apply(lambda s: np.sort(s.unique()))
    (a0, a1), (b0, b1) = SPLITS["critical"][2], SPLITS["ticket"][2]
    ...
    y_crit, y_tick, known = [], [], []
    for h, d in zip(dd["host"], dd["d"]):
        c, t = crit.get(h), hw.get(h)
        y_crit.append(any_in(c, d + pd.Timedelta(days=a0), d + pd.Timedelta(days=a1)))
        y_tick.append(any_in(t, d + pd.Timedelta(days=b0), d + pd.Timedelta(days=b1)))
        known.append(any_in(t, d + pd.Timedelta(days=b0 - 14), d + pd.Timedelta(days=b0 - 1)))
    return np.array(y_crit, int), np.array(y_tick, int), np.array(known)
```

The ticket test ends 4 Sep, so its label window (d+9) ends 13 Sep = `LABEL_END`; this match is by hand, not read
from config.

**Detector setup** (verbatim, orion_ew/log_anomaly.py:score_split, lines 263-282):

```python
def score_split(ev, seq_ev, vocab, crit_templates, fit, test, log):
    dd = device_days(ev, fit[0], test[1])
    x = np.log1p(count_matrix(ev, dd, vocab))
    is_fit = (dd["d"] < pd.Timestamp(test[0])).to_numpy()
    sc = StandardScaler().fit(x[is_fit])
    z = sc.transform(x)
    pca = PCA(n_components=min(10, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit])
    dd["pca"] = ((z - pca.inverse_transform(pca.transform(z))) ** 2).sum(1)
    dd["iforest"] = -IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(z[is_fit]).score_samples(z)
    fit_rows = np.flatnonzero(is_fit)
    sub = np.random.default_rng(C.RANDOM_STATE).choice(fit_rows, min(20000, len(fit_rows)), replace=False)
    dd["lof"] = -LocalOutlierFactor(n_neighbors=35, novelty=True).fit(z[sub]).score_samples(z)
    per_ev = per_event_scores(seq_ev, pd.Timestamp(test[0]) - pd.Timedelta(days=1), vocab, log)
    dd[["markov", "lstm_nll", "lstm_miss"]] = window_mean(per_ev, dd, ["markov", "lstm_nll", "lstm_miss"]).to_numpy()
    crit_cols = [j for t, j in vocab.items() if t in crit_templates]
    raw = np.expm1(x)
    dd["volume"] = raw.sum(1)
    dd["any_critical"] = (raw[:, crit_cols].sum(1) > 0).astype(float) if crit_cols else 0.0
    dd["test"] = (dd["d"] >= pd.Timestamp(test[0])).to_numpy()
    return dd
```

The last line is the one-line rule: score 1 if any Critical-level template occurred in d-6..d.

**LSTM architecture and training** (verbatim, orion_ew/log_anomaly.py:LSTMNext, lines 115-151, trimmed):

```python
    def __init__(self, k, emb=LSTM_CFG["emb"], hidden=LSTM_CFG["hidden"], epochs=LSTM_CFG["epochs"],
                 seed=C.RANDOM_STATE):
        import torch
        torch.manual_seed(seed)
        ...
        class Net(nn.Module):
            def __init__(s):
                super().__init__()
                s.e, s.l, s.o = nn.Embedding(k + 1, emb), nn.LSTM(emb, hidden, batch_first=True), nn.Linear(hidden, k)

            def forward(s, x):
                h, _ = s.l(s.e(x))
                return s.o(h[:, -1])
    ...
    def fit(self, seqs):
        ...
        opt = torch.optim.Adam(self.net.parameters(), lr=3e-3)
        loss_f = torch.nn.CrossEntropyLoss()
        g = torch.Generator().manual_seed(C.RANDOM_STATE)
        for _ in range(self.epochs):
            perm = torch.randperm(len(y), generator=g)
            for b in range(0, len(y), 1024):
```

`lr` and batch size are typed in `fit`, not read from `LSTM_CFG`; `LSTM_CFG["layers"]` is never used (nn.LSTM
default = 1 layer). Context length is the module constant `CTX`, so it cannot be changed per instance here.

**Results as written** (outputs/thesis/results/s2_log_anomaly.md): 15,070 devices with event logs; Critical label,
test 1-10 Sep, 151,550 device-days on 15,155 devices, base rate 0.081: PCA 0.700 (0.690-0.709), Isolation Forest
0.672, LOF 0.630, Markov 0.609, LSTM surprise 0.585, LSTM outside top-5 0.611, volume 0.520, rule 0.695
(0.686-0.705). Ticket label, test 29 Aug - 4 Sep, 102,317 device-days, base rate 0.026: all scores 0.511-0.552
(volume 0.552). F4b rule F1 on 4-10 Sep: 0.359 (0.343-0.375).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/freeze_results.py:59; orion_ew/log_anomaly.py:285-310 | The freeze step runs the full `run()` (refits all detectors, overwrites the 10 Oct scores that F4 used) and `write_md` rewrites `s2_log_anomaly.md` without the B3 sections that orion_ew/log_lstm_grid.py appended. freeze_results has no B3 step (grep), so a freeze would silently drop B3 from the S2 report. |
| 2 | Medium | orion_ew/log_anomaly.py:289-290 | Vocabulary and the Critical-template set (the rule) are built on all dates, incl. test days; S1 templates are also mined on all dates (orion_ew/logs.py). No labels leak, but templates first seen in the test period shape the inputs and the rule. |
| 3 | Medium | orion_ew/log_anomaly.py:170 vs 1-4 | Sequence models train on each device's events from the start of the logs (27 Jul) to the fit end; count models use only fit-start..test-start. Docstring says "fitted on the selection period only". Different fit windows for the two model families. |
| 4 | Medium | orion_ew/log_anomaly.py:40, 371-391 | F4b Critical thresholds are chosen on 24 Aug - 3 Sep: 24-31 Aug are in-sample for the detectors, 1-3 Sep are out-of-sample and part of the main S2 test period. The threshold is chosen on a mix of in- and out-of-sample scores, then applied to out-of-sample days. |
| 5 | Medium | orion_ew/log_anomaly.py:487 (f4_lines) | "Kernel-Power 41 ... about 98% of all Critical events" is typed text, not computed. The template list printed in the same report holds many user-mode driver templates at Critical level; the 98% could not be checked. |
| 6 | Medium | orion_ew/log_anomaly.py:141, 146-147, 170 | `lr` 3e-3, batch 1024 and history cap 5,000 are hard-coded in code but reported from `LSTM_CFG` in F4d; `"layers"` and `SEQ_CAP` are unused. Changing `LSTM_CFG` would make the report describe a model that was not trained. |
| 7 | Medium | outputs/thesis/results/s2_log_anomaly.md line 195 vs 200 | F4d still says "Grid tried: none" while the B3a grid section follows in the same file (f4_lines text is static). |
| 8 | Low | artifacts/log_anomaly_scores.parquet (10 Oct 13:48) vs code (11 Oct 16:33) | `report_only` reports scores made by an older version of the code; whether scoring logic changed since could not be checked. |
| 9 | Low | orion_ew/log_anomaly.py:285 | `n_boot` argument of `run` is never used (`boot_ci` always uses `N_BOOT`). |
| 10 | Low | orion_ew/log_anomaly.py:207-213 vs 334-343 | `labels.any_in` and `_any_between` duplicate the same search; both are Python loops over hundreds of thousands of device-days (slow). |
| 11 | Low | orion_ew/log_anomaly.py:225-234 | `boot_ci` drops one-class resamples silently and would crash on an empty list. |
| 12 | Low | orion_ew/log_anomaly.py:118, 143 | Torch seeds set; no `torch.use_deterministic_algorithms` / thread count. CPU results are normally repeatable but not guaranteed across machines. |
| 13 | Low | s2_log_anomaly.md line 3 vs line 9; THESIS_STATUS.md lines 130, 310 | "15,070 devices" counts devices with events; the scored test population is 15,155 devices (quiet devices from the device table added by `device_days`). |
| 14 | Low | orion_ew/log_anomaly.py:203, 220 | Ticket label and known-problem filter use `is_hardware` only; other-ticket devices (D11) are ordinary negatives here. Consistent with D11, but not stated in the report. |

**Could not verify:**
- The "about 98%" Kernel-Power 41 share of Critical events.
- Whether the 10 Oct scores parquet was produced by code equal to the current scoring functions (no version stamp).
- How many templates appear only in the test period (would need an analysis run).

### orion_ew/log_lstm_grid.py

**Header.** 344 lines (read in full, lines 1-344), last modified 2026-10-11 17:27. B3: gives the sequence models a
fair test. (a) A DeepLog-style LSTM grid (36 settings x 2 window scores) chosen on two selection folds
(W35 -> W36, W36 -> W35), with the usual adoption rule; winner and default reported once on W37 and W38-W41.
(b) Dominant-event check: PCA, Markov and LSTM rerun with the StorDiag 507 template as is, removed, or collapsed to
one per device-day. Label in both: Critical event 1-3 days later (the S2 label).

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `artifacts/eval/b3_lstm_grid.json` (`C.EVAL`) | 2026-10-11 20:48 | Newer than the code (17:27). |
| `outputs/thesis/results/s2_b3_sections.md` | 2026-10-11 20:48 | Fragment. |
| `outputs/thesis/results/s2_log_anomaly.md` | 2026-10-11 20:48 | B3 sections appended after the `<!-- B3 sections -->` marker. |

No background process for this module was running when checked (`pgrep`): the run has finished. THESIS_STATUS.md
line 319 (B3 "Running") and line 277 ("B3 grid running") are stale.

**Where it fits.** B3 (THESIS_STATUS.md line 319); answers the F4d gap "no grid tried" (line 277, L25). Callers:
only `python3 -m orion_ew.log_lstm_grid` (grep: not in scripts/freeze_results.py, scripts/regenerate_results.py or
run_pipeline.py; scripts/build_review_pack.py picks the sections up indirectly through `s2_log_anomaly.md`).
Calls: orion_ew/log_anomaly.py (`load_events`, `collapse`, `device_days`, `_days_by_host`, `_any_between`, `WIN`,
`TOPG`, `window_mean`, `Markov`, `count_matrix`, `boot_ci`, `SPLITS`), orion_ew/evaluation.py:_md, torch, sklearn.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/log_events.parquet` (via `LA.load_events`), `artifacts/devices.parquet` (via `LA.device_days`) | `run`, `device_day_frame` |
| reads | `outputs/thesis/results/s2_log_anomaly.md` (text before the marker) | `write` |
| writes | `artifacts/eval/b3_lstm_grid.json` | `run` |
| writes | `outputs/thesis/results/s2_b3_sections.md`; `outputs/thesis/results/s2_log_anomaly.md` (rewritten) | `write` |

**Constants and config used.** Config: `C.RANDOM_STATE` (42), `C.EVAL`, `C.THESIS_OUT`, `C.ROOT`. Hard-coded:
`DOM` = "Microsoft-Windows-StorDiag:507:1" (a template ID; depends on the S1 template numbering), `GRID`
(emb 16/32, hidden 32/64/128, ctx 10/20/50, epochs 3/10), `DEFAULT` (16, 64, 10, 3), `N_TRAIN` 300,000,
`BATCH` 1024, `LR` 3e-3, `HIST_CAP` 5000, fold and report dates in `FOLDS` / `REPORT` (lines 43-46), adoption
threshold 0.02 (line 206), bootstrap 500 (not `LA.N_BOOT` 1000), scoring batch 8192, `torch.set_num_threads(8)`,
and "about 97%" typed into the report text (docstring line 15, report text in `write`).

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `LSTMNext` (51-108): `__init__(k, emb, hidden, ctx, epochs, seed)`, `_windows(s, idx)`, `fit(seqs, n_train)`, `surprise(s, idx)` | Copy of `log_anomaly.LSTMNext` with context length as a parameter. `fit` samples `n_train` (300,000) event positions: device chosen with probability proportional to its sequence length, position uniform, fixed seed; then Adam / cross-entropy for `epochs`. `surprise` scores only the positions `idx`, in batches of 8,192, with full left context. | -> model; (nll, miss) | `torch.manual_seed(42)`, `torch.set_num_threads(8)` (process-wide), numpy `default_rng(42)` per fit, torch Generator 42 | `run_grid`, `report_periods`, `dominant_check` |
| `sequences(seq_ev, vocab, lo, hi)` (112-118) | Per device: template codes with lo <= d <= hi (lo None = from the start of the logs), last 5,000, only devices with more than one event. | -> list of arrays | none | `run_grid`, `report_periods`, `dominant_check` |
| `device_day_frame(ev, d0, d1)` (121-127) | Device-day grid (LA.device_days), label `y` = Critical event on d+1..d+3, `crit_in_window` = Critical event on d-6..d. | -> DataFrame | none | `run_grid`, `report_periods`, `dominant_check` |
| `score_lstm(model, seq_ev, dd, d0, d1)` (130-142) | Scores events from d0-6 to d1 (with their real predecessors) and averages them per 7-day window (`LA.window_mean`). | -> DataFrame (lstm_nll, lstm_miss) | none | `run_grid`, `report_periods`, `dominant_check` |
| `score_markov(seq_ev, train, k, dd, d0, d1)` (145-154) | Fits `LA.Markov` on `train`, scores each device's full history, keeps events from d0-6, window mean. | -> DataFrame (markov) | none | `report_periods`, `dominant_check` |
| `auc_ci(y, s, groups, n_boot=500)` (157-161) | ROC-AUC with device-bootstrap CI (`LA.boot_ci`); NaN triple if one class. | -> (auc, lo, hi) | `default_rng(42)` | `split_aucs` |
| `split_aucs(dd, col, n_boot=500)` (164-170) | `auc_ci` on all device-days, those with a Critical event in the window, and those without (F4 split). | -> dict | none | `report_periods`, `dominant_check` |
| `run_grid(seq_ev, ev, vocab, log)` (174-207) | For each of 36 settings and each fold: fit on the fold's training events, score the fold's device-days, ROC-AUC of both scores on all device-days. Long table (setting x score), winner = highest mean over both scores; default = same score; adoption = mean gain >= 0.02 and both fold gains > 0. | -> (table, best, default, gains, adopt) | 72 LSTM fits; log lines | `run` |
| `report_periods(seq_ev, ev, vocab, cfgs, log)` (210-225) | For W37 and W38-W41: one training set, fit winner and default, plus Markov; F4-split AUCs. | -> dict | 4 LSTM fits | `run` |
| `variant_events(ev, how)` (229-236) | "as is", "removed" (drop `DOM` rows), or "collapsed" (keep one `DOM` row per device-day with `n` = 1). | -> events | none | `dominant_check` |
| `dominant_check(ev, cfg, log)` (239-264) | S2 protocol (learn to 31 Aug, score 1-10 Sep). Per variant: new vocabulary, collapse, Markov + LSTM (winner settings, 300,000 windows) + PCA (scaler and PCA fit on days <= 31 Aug); F4-split AUCs. Labels always come from the full event table. | -> dict | 3 LSTM fits | `run` |
| `fmt(t)` (268-270) | "value (lo-hi)" or "-". | | none | `write` |
| `write(res)` (273-322) | Builds the B3a / B3b markdown, writes the fragment, then rewrites `s2_log_anomaly.md` = text before the marker + fragment. | | writes 2 files | `run` |
| `run(log)` (325-340) | Loads events, vocabulary on all dates, collapse, grid, report periods, dominant check, JSON, markdown. | | writes 3 files | `__main__` |
| `__main__` (343-344) | `run()`. | | | CLI |

**Folds, grid and adoption rule** (verbatim, orion_ew/log_lstm_grid.py lines 40-46 and :run_grid lines 194-207):

```python
GRID = {"emb": (16, 32), "hidden": (32, 64, 128), "ctx": (10, 20, 50), "epochs": (3, 10)}
DEFAULT = {"emb": 16, "hidden": 64, "ctx": 10, "epochs": 3}
N_TRAIN, BATCH, LR, HIST_CAP, TOPG = 300_000, 1024, 3e-3, 5000, LA.TOPG
FOLDS = {"W35 -> W36": (None, "2026-08-30", "2026-08-31", "2026-09-03"),
         "W36 -> W35": ("2026-08-31", "2026-09-06", "2026-08-24", "2026-08-30")}
REPORT = {"W37 (locked, report only)": (None, "2026-09-06", "2026-09-07", "2026-09-13"),
          "W38-W41 (prospective)": (None, "2026-09-13", "2026-09-14", "2026-10-06")}
...
    g = pd.DataFrame(rows)
    best = None
    for sc in SCORES:
        cols = [f"{f} | {sc}" for f in FOLDS]
        g[f"mean | {sc}"] = g[cols].mean(1)
    long = pd.concat([g[list(GRID) + [f"{f} | {sc}" for f in FOLDS] + [f"mean | {sc}"]]
                     .rename(columns={**{f"{f} | {sc}": f for f in FOLDS}, f"mean | {sc}": "mean"}).assign(score=sc)
                      for sc in SCORES], ignore_index=True)
    best = long.sort_values(["mean"], ascending=False).iloc[0]
    is_def = np.all([long[p] == v for p, v in DEFAULT.items()], axis=0)
    default = long[is_def & (long["score"] == best["score"])].iloc[0]
    gains = [best[f] - default[f] for f in FOLDS]
    adopt = bool(np.mean(gains) >= 0.02 and min(gains) > 0)
    return long, best, default, gains, adopt
```

Fold tuple = (train from, train to, score from, score to). W36 -> W35 learns from later events (31 Aug - 6 Sep) and
scores earlier days (24-30 Aug).

**Dominant-event variants** (verbatim, orion_ew/log_lstm_grid.py:variant_events, lines 229-236):

```python
def variant_events(ev, how):
    if how == "as is":
        return ev
    if how == "removed":
        return ev[ev["template_id"].astype(str) != DOM].reset_index(drop=True)
    dom = ev["template_id"].astype(str) == DOM
    one = ev[dom].drop_duplicates(["host", "d"]).assign(n=1)
    return pd.concat([ev[~dom], one]).sort_values(["host", "ts"]).reset_index(drop=True)
```

**Results as written** (outputs/thesis/results/s2_log_anomaly.md, B3 sections): winner embedding 32, hidden 32,
context 50, 3 epochs, score "share outside top 5": mean 0.656 vs default 0.654 (fold gains +0.002, +0.002), **not
adopted**. W37: winner share-outside-top-5 0.630 (0.620-0.641) vs default 0.631 (0.621-0.642); Markov 0.611.
W38-W41: winner 0.658 (0.651-0.665) vs default 0.650 (0.643-0.657). Dominant check (all device-days): PCA 0.700 /
0.699 / 0.700, Markov 0.614 / 0.612 / 0.613 (as is / removed / collapsed): no change.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/log_lstm_grid.py:320-322; scripts/freeze_results.py:59 | B3 lives only inside `s2_log_anomaly.md` after a marker that orion_ew/log_anomaly.py:write_md never writes. Any rerun of log_anomaly (incl. the freeze step) drops B3 from the report; freeze_results has no B3 step. |
| 2 | Medium | THESIS_STATUS.md lines 277, 319 | Tracker still says B3 "Running"; results exist (11 Oct 20:48) and the process has ended. L25 (line 130) still says "The LSTM was never tuned". |
| 3 | Medium | outputs/thesis/results/s2_log_anomaly.md line 195 | F4d "Grid tried: none" sits above the B3a grid in the same file (static text in log_anomaly.f4_lines). |
| 4 | Medium | orion_ew/log_lstm_grid.py:278 (write) vs docstring lines 3-4 | Report says "two window scores = 72 settings x 2 folds"; `len(g)` counts setting x score rows. The grid has 36 settings x 2 scores x 2 folds (72 fits). |
| 5 | Medium | orion_ew/log_lstm_grid.py:39, 233 | `DOM` is a hard-coded template ID. If S1 renumbers templates, "removed" removes nothing and the check silently reports three identical variants. No guard. |
| 6 | Medium | orion_ew/log_lstm_grid.py:44 | Fold W36 -> W35 trains on events 31 Aug - 6 Sep, which contain the Critical events that form the labels of the scored days 24-30 Aug (d+1..d+3 up to 2 Sep). Unsupervised, so no label is used, but the model has seen the labelled future events. |
| 7 | Medium | orion_ew/log_lstm_grid.py:189-207 | Choice uses ROC-AUC on all device-days, where F4 shows sequence scores are inverted on days with a Critical event in the window (W37 0.43-0.44). The selection target mixes two opposite effects. |
| 8 | Low | orion_ew/log_lstm_grid.py:51-108 vs orion_ew/log_anomaly.py:112-161 | `LSTMNext` duplicated with small differences (context parameter, sampled training, batched scoring). The S2 LSTM trains on all windows; B3 on 300,000 sampled windows, so B3 "default" is not the S2 model. |
| 9 | Low | orion_ew/log_lstm_grid.py:55 | `torch.set_num_threads(8)` changes a process-wide setting on every model init. |
| 10 | Low | orion_ew/log_lstm_grid.py:195 | `best = None` is dead code. |
| 11 | Low | orion_ew/log_lstm_grid.py:118 vs log_anomaly.py:171 | Markov here trains only on devices with > 1 event (via `sequences`); S2 Markov uses all devices. Minor protocol difference. |
| 12 | Low | orion_ew/log_lstm_grid.py:15, 308 | "about 97% of all raw events" is typed, not computed. The removed variant drops 1,079,600 of 9,643,514 sequence events (from the report), because `collapse` already removes consecutive repeats. |
| 13 | Low | orion_ew/log_lstm_grid.py:329 | Vocabulary built on all dates (same as log_anomaly note 2). |

**Could not verify:**
- That the run finished without errors (no log file read; only the outputs and the absence of a process were checked).
- The "about 97%" share of StorDiag 507 among raw events.
- Whether `b3_lstm_grid.json` and the markdown came from the same run (same timestamp 20:48, consistent).

### orion_ew/log_fusion.py

**Header.** 256 lines (read in full, lines 1-256), last modified 2026-10-11 16:38. S3 / RQ2: does adding event-log
features to the telemetry features improve the device-health predictor? Four variants (metrics only, logs only,
early fusion, late fusion by mean rank) on the cross-week folds, paired DeLong vs metrics only, adoption rule
+0.02. F5 (`prospective`, 11 Oct): the same variants trained on all labelled weeks and scored on the M5 W38-W41
cohort restricted to log devices.

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `outputs/thesis/results/s3_fusion.md` | 2026-10-10 14:12 | After `model.joblib` (14:01) but older than the code (11 Oct 16:38; `prospective` added later, `run` path assumed unchanged). |
| `artifacts/eval/s3_fusion_predictions.parquet` | 2026-10-10 14:12 | Same run. |
| `outputs/thesis/results/s3_fusion_prospective.md` | 2026-10-11 16:41 | After the code. |
| `artifacts/eval/s3_fusion_prospective_predictions.parquet` | 2026-10-11 16:40 | Same run. |

**Where it fits.** S3 (THESIS_STATUS.md line 311, L26 line 131), F5 (line 331). Callers: scripts/freeze_results.py
steps `s3_fusion` (line 60) and `s3_prosp` (line 61, `--prospective`); `python3 -m orion_ew.log_fusion`. Not in
regenerate_results.py or run_pipeline.py; the production fusion (orion_ew/fusion.py) is a different module
(THESIS_STATUS.md line 248). Calls: orion_ew/model.py (`fit`, `target_frame`), orion_ew/ablation.py:selection_folds,
orion_ew/logs.py (`EVENTS`, `log_hosts`), orion_ew/evaluation.py (`auc_with_ci`, `pr_auc_with_ci`, `delong_test`,
`paired_bootstrap`, `_md`), orion_ew/features.py:TelemetryStore, orion_ew/frozen_eval.py:cohort.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/log_events.parquet` (host, day, level, template_id, n) | `log_features` |
| reads | `artifacts/training_set.parquet` (`C.TRAINING_SET`) | `run`, `prospective` |
| reads | `artifacts/telemetry.parquet`, `artifacts/incidents.parquet`, `artifacts/devices.parquet` (via `F.TelemetryStore`, `FE.cohort`) | `prospective` |
| writes | `artifacts/eval/s3_fusion_predictions.parquet`, `outputs/thesis/results/s3_fusion.md` | `run`, `write_md` |
| writes | `artifacts/eval/s3_fusion_prospective_predictions.parquet`, `outputs/thesis/results/s3_fusion_prospective.md` | `prospective`, `write_prospective` |

**Constants and config used.** Config: `C.LOOKBACK` (21 tuned, default 30), `C.GAP` (3), `C.FEATURE_COLS`,
`C.PROFILE_COLS`, `C.OTHER_TICKETS_AS_NEGATIVES` (D11, True), `C.LABEL_END` (report text), `C.TRAINING_SET`,
`C.EVAL`; the production predictor through `M.fit` (Extra Trees, `STABLE_TREES` 2000, tuned settings; see Part 2).
`C.MIN_COVERAGE` applies only through the training set / cohort. Hard-coded: `MIN_TEMPLATE_DEVICES` 20, interim
switch "< 100 controls" (line 82), adoption 0.02 (line 142), `n_boot` 2000 (per-week `max(500, n_boot // 4)`), and
numbers typed into the F5 text: "6,897 ticket devices", "of 1,250" (lines 231-232), "+0.013 (+0.017, +0.009)"
(line 244).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `log_features(train, log)` (34-65) | Per training row: log1p count per template (only templates seen on >= 20 devices over all dates and all hosts), distinct templates, log1p total volume, log1p counts per level (Critical, Error, Warning, Event), active log days, over events with `ref - LOOKBACK < day <= ref - GAP`. Devices without events get zeros. | rows -> (rows, feature DataFrame) | reads the event table (large) | `run`, `prospective` |
| `variants(rows, feats)` (68-73) | Three model inputs: metrics only = telemetry + profile; logs only (no profile); early fusion = telemetry + logs + profile (profile last). Flag = use the profile setting in `M.fit`. | -> dict name -> (matrix, profile flag) | none | `run`, `prospective` |
| `run(log, n_boot=2000)` (76-109) | Training set restricted to log hosts, no feedback rows; target chosen by data (interim / D11 / clean); `selection_folds` (W35 -> W36, W36 -> W35, W35+W36 -> W37); per fold fits each variant with the production algorithm and adds late fusion = mean of within-fold ranks of metrics-only and logs-only. | -> none | writes parquet + md; model fits (seeded in estimators) | freeze_results, `__main__` |
| `write_md(d, folds, locked, target, rows, feats, n_boot)` (112-145) | Per fold: ROC-AUC with CI, PR-AUC (point), difference and paired DeLong p vs metrics only; adoption list from the two selection folds only (mean >= 0.02 and both > 0). | | writes `s3_fusion.md` | `run` |
| `prospective(log, n_boot=2000)` (148-174) | F5: trains each variant once on all labelled log-host rows (`M.target_frame`, D11); builds the M5 W38-W41 cohort (`FE.cohort`), keeps log hosts, copies the profile codes from the last columns of the cohort matrix, builds log features at the cohort reference dates, scores, adds late fusion (ranks over the whole cohort). | -> DataFrame | writes parquet + md | freeze_results, `__main__ --prospective` |
| `_table(f, methods, n_boot)` (177-191) | ROC-AUC and PR-AUC with CIs, DeLong diff and p vs metrics only; also returns DeLong of early fusion vs metrics. | -> (DataFrame, dict) | none | `write_prospective` |
| `write_prospective(out, tr_rows, te_feats, n_boot)` (194-251) | Pooled tables vs everyone / clean controls / other-ticket devices, per-week table, coverage note, paired bootstrap CI of the pooled gain, and the "science vs product" answers with text chosen by the result. | | writes `s3_fusion_prospective.md` | `prospective` |
| `__main__` (254-256) | `prospective()` with `--prospective`, else `run()`. | | | CLI |

**Log-feature window** (verbatim, orion_ew/log_fusion.py:log_features, lines 43-50):

```python
    seen = ev.groupby("template_id", observed=True)["host"].nunique()
    keep_t = sorted(seen[seen >= MIN_TEMPLATE_DEVICES].index.astype(str))
    ev["template_id"] = ev["template_id"].astype(str)
    ev["level"] = ev["level"].astype(str)
    win = pd.DataFrame({"host": rows["host"], "start": rows["ref_date"] - pd.Timedelta(days=C.LOOKBACK),
                        "end": rows["ref_date"] - pd.Timedelta(days=C.GAP), "row": np.arange(len(rows))})
    daily = ev.groupby(["host", "day", "template_id", "level"])["n"].sum().reset_index().merge(win, on="host")
    daily = daily[(daily["day"] > daily["start"]) & (daily["day"] <= daily["end"])]
```

The telemetry window is inclusive at both ends (orion_ew/features.py:TelemetryStore.window, lines 65-68, called
with end = ref - GAP and span = LOOKBACK - GAP from orion_ew/features.py:build_training_set, lines 213-214), i.e.
19 calendar days (ref-21 .. ref-3). The log window here is 18 days (ref-20 .. ref-3). The docstring says "the SAME
window"; the report says "18 days".

**Early vs late fusion and folds** (verbatim, orion_ew/log_fusion.py:run, lines 82-104):

```python
    if int((rows["label_any"] == 0).sum()) < 100:   # interim: controls have no logs yet
        keep = (rows["label_any"] == 1).to_numpy()
        target = "device-health vs other-ticket devices (interim: controls have no logs yet)"
    elif C.OTHER_TICKETS_AS_NEGATIVES:
        keep = np.ones(len(rows), bool)
        target = "device-health vs clean controls + other-ticket devices (production target, D11)"
    else:
        keep = ((rows["label_hw"] == 1) | (rows["label_any"] == 0)).to_numpy()
        target = "device-health vs clean controls (production target)"
    rows, feats = rows[keep].reset_index(drop=True), feats[keep].reset_index(drop=True)
    y = rows["label_hw"].to_numpy()
    folds, _ = selection_folds(rows)
    locked = folds[-1][0]
    V = variants(rows, feats)
    rank = lambda s: rankdata(s) / len(s)  # noqa: E731
    preds = []
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "y": y[te]})
        for v, (x, prof) in V.items():
            out[v] = M.fit(x[tr], y[tr], profile=prof).predict_proba(x[te])[:, 1]
        out["Late fusion (mean rank)"] = (rank(out[list(V)[0]]) + rank(out["Logs only"])) / 2
        preds.append(out)
```

**Results as written.** s3_fusion.md: D11 target, 12,719 devices, 949 device-health, 84 log columns. Early fusion
vs metrics only: W35 -> W36 +0.017 (p = 0.0038), W36 -> W35 +0.009 (p = 0.238), W37 0.734 (0.707-0.760) vs 0.714,
+0.020 (p = 5.01e-05); mean selection gain +0.013 -> not adopted; late fusion mean +0.001. s3_fusion_prospective.md:
9,453 devices, 230 device-health; vs everyone early fusion 0.765 (0.735-0.795), +0.020 (DeLong p = 0.000114);
paired bootstrap CI +0.0100 to +0.0299; vs other-ticket devices +0.008 (p = 0.251).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/log_fusion.py:154-161; orion_ew/frozen_eval.py:cohort (lines 51-54) | F5 trains on all labelled log-host rows, whose negatives include the clean controls; the W38-W41 cohort's clean controls are the same control pool at new random dates (Part 4 note: only 169 of 8,225 M5 controls are unseen). Most "vs clean controls" / "vs everyone" negatives were training negatives (same profile codes). The paired gain is less affected than the absolute AUCs (0.745 / 0.765), but "nothing was chosen on these weeks" does not mean unseen devices. |
| 2 | Medium | orion_ew/log_fusion.py:43-44, 2-4 | Template columns are chosen on all dates and all hosts (incl. W37, W38-W41 and non-training devices); window is 18 days vs the predictor's 19 (see excerpt), although the docstring says "the SAME window". |
| 3 | Medium | orion_ew/log_fusion.py:13-14 | Docstring still describes the interim population (device-health vs other-ticket); the run used the D11 target. |
| 4 | Medium | orion_ew/log_fusion.py:231-232, 244 | "6,897", "1,250" and "+0.013 (+0.017, +0.009)" are typed into the F5 text; they will be wrong after any rerun of S3 / M5 / the top-up. "+0.013" matches the current s3_fusion.md. |
| 5 | Medium | orion_ew/log_fusion.py:82-90 vs orion_ew/model.py:target_frame (lines 31-36) | `run` re-implements the target choice that `prospective` takes from `M.target_frame` (duplicated logic; same result under D11). The interim branch (< 100 controls) can switch the target silently if the log hosts change. |
| 6 | Medium | orion_ew/log_fusion.py:161 | Profile codes copied from "the last `len(PROFILE_COLS)` columns" of the cohort matrix: correct for frozen_eval.cohort (line 64 stacks profile last) but an unchecked coupling. |
| 7 | Low | orion_ew/log_fusion.py:102, 170 | Late fusion ranks within each test fold / the whole W38-W41 cohort (uses the test score distribution, no labels). Per-week rows reuse the pooled ranks. |
| 8 | Low | orion_ew/log_fusion.py:130 | S3 PR-AUC has no CI (F5 has); DeLong p is per fold, no multiple-testing note. |
| 9 | Low | orion_ew/log_fusion.py:36, 49 | Reads the full event table and merges every daily row with its host's window: memory-heavy for 37M runs (no filter by date before the merge). |
| 10 | Low | outputs/thesis/results/s3_fusion.md (10 Oct 14:12) vs code (11 Oct 16:38) | `run` result predates the last code edit; no evidence the `run` path changed, not checked line by line. |

**Could not verify:**
- That `M.fit` with `profile=True` expects the profile columns last (orion_ew/estimators.py not re-read here).
- That `run` produced `s3_fusion.md` with exactly the current code.
- The overlap count between F5 training negatives and the F5 cohort controls (taken from Part 4, not recomputed).

### orion_ew/kg_impact.py

**Header.** 245 lines (read in full, lines 1-245), last modified 2026-10-11 17:50. S4 / RQ3: a device-factor
graph (hardware model, OS, driver version, app version, log template), built only from facts inside each device's
prediction window. Factors whose device-health rate is clearly above the base rate on W35+W36 are "implicated";
the module checks if they replicate on W37, measures the blast radius (devices sharing an implicated factor) with
a risk ratio, ROC-AUC and within-model ROC-AUC, and counts why-chains.

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `artifacts/device_versions.parquet` (cache) | 2026-10-10 09:00 | Built once, never rebuilt (see notes). |
| `outputs/thesis/results/s4_implicated_factors.csv` | 2026-10-10 14:14 | From the 10 Oct run; older than the code (11 Oct 17:50). |
| `outputs/thesis/results/s4_kg_impact.md` | 2026-10-11 17:50 | Main body from the 10 Oct run; the B4 summary at the end was rewritten by orion_ew/kg_stats.py (line 364) on 11 Oct. |

**Where it fits.** S4 (THESIS_STATUS.md line 312, L27 line 132); feeds F7 (orion_ew/kg_examples.py imports it as
`KI`) and B4 (orion_ew/kg_stats.py line 30 imports it as `KI`). Callers: scripts/freeze_results.py step `s4_kg`
(line 62); `python3 -m orion_ew.kg_impact`. Not in regenerate_results.py or run_pipeline.py. Calls:
orion_ew/graph.py:wilson_lower (lines 279-285), orion_ew/beyond_type.py (`within_auc` lines 30-39, `boot_within`
lines 42-47), orion_ew/ingest.py:short_host, orion_ew/logs.py (`EVENTS`, `log_hosts`), orion_ew/evaluation.py
(`auc_with_ci`, `_md`), orion_ew/kg_stats.py:summary_lines (imported inside `write_md`; circular import resolved
at call time).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `data/monthly_pull/option_a/orion_week_*/{device_drivers_daily_detail,installed_application_daily_detail}.jsonl.gz` (S0) or `data/monthly_pull/orion_week_*/<table>.jsonl` (old pulls), only when the cache is missing | `read_versions` |
| reads / writes | `artifacts/device_versions.parquet` (cache) | `read_versions` |
| reads | `artifacts/training_set.parquet`, `artifacts/devices.parquet` (model, operating_system), `artifacts/log_events.parquet` | `run`, `edges` |
| writes | `outputs/thesis/results/s4_kg_impact.md`, `outputs/thesis/results/s4_implicated_factors.csv` | `write_md`, `run` |

**Constants and config used.** Config: `C.LOOKBACK` (21), `C.GAP` (3), `C.OTHER_TICKETS_AS_NEGATIVES` (D11),
`C.RANDOM_STATE`, `C.MONTHLY`, `C.TRAINING_SET`, `C.DEVICES`. The tuned KG settings (tuned_params.json `kg`:
method "cases", symptom_pct 80, min_support 30, scoring "lift_log_support", k 30; read at orion_ew/config.py lines
178-182) are NOT used here: S4 has its own `MIN_SUPPORT` 20 and Wilson rule, so the S4 graph is not the production
graph. Hard-coded: `MIN_SUPPORT` 20, Wilson z 1.96 (graph.py default), `FAMILIES`, the
">= 100 controls with versions" switch (lines 136, 139), bootstrap 2000 (AUC) and 1000 (within-model), 5 why-chain
examples, factor text cut at 70 characters, host cut at 4 characters (line 203).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `read_versions(log)` (45-78) | Returns the cache if it exists. Else streams the driver and app tables (S0 weekly gz files when both `.done` markers exist, else the old pulls), keys (short host, kind, name@version), keeps the min first-seen and max last-seen date, writes the cache. | -> DataFrame (host, kind, factor, first_day, last_day) | file reads; writes cache | `run`, `edges`, kg_examples, kg_stats |
| `edges(rows, log)` (81-104) | Device-factor links per training row: model and OS from the device table (static, no date); driver / app versions whose [first, last] seen span overlaps the window [ref-21, ref-3] (inclusive); log templates on days ref-20 .. ref-3. De-duplicated. | rows -> DataFrame (row, family, factor) | reads 3 files | `run`, kg_examples, kg_stats |
| `factor_stats(e, y, mask)` (107-118) | Per factor on the masked rows: devices, device-health devices, rate, Wilson 95% lower bound, lift = rate / base rate. | -> (DataFrame, base rate) | none | `run`, kg_examples, kg_stats |
| `risk_ratio(y, inside)` (121-127) | Risk ratio inside vs outside with a log-scale 95% CI; NaN if any cell is 0. | -> (rr, lo, hi) | none | `run` |
| `run(log)` (130-193) | Picks the target (D11 when >= 100 controls have versions), splits A = all weeks but the last, B = last week, builds edges, screens factors on A, merges B stats, scores B devices by max A-lift of their implicated factors for 8 family sets, computes risk ratio, ROC-AUC (CI), within-model ROC-AUC (CI), why-chain coverage, writes md and csv. | -> none | writes 2 files; seeded | freeze_results, `__main__` |
| `chains(rows, reach, imp, n)` (196-206) | Picks `n` random reached B devices (seed 42), takes each one's highest-lift implicated factor, formats a sentence with the device's first 4 host characters, issue type, factor and its A counts. | -> list of str | `default_rng(42)` | `run` |
| `write_md(rows, weeks, e, imp, blast, covered, by_fam, examples, base_a, base_b, target)` (209-241) | Report: population, graph size per family, implicated / replicate per family, top 15 by A-lift, blast-radius table, why-chain coverage, examples, then the B4 summary from kg_stats. | | writes `s4_kg_impact.md` | `run` |
| `__main__` (244-245) | `run()`. | | | CLI |

**Edges inside the prediction window (leak guard)** (verbatim, orion_ew/kg_impact.py:edges, lines 83-99):

```python
    win = pd.DataFrame({"host": rows["host"], "row": np.arange(len(rows)),
                        "lo": rows["ref_date"] - pd.Timedelta(days=C.LOOKBACK),
                        "hi": rows["ref_date"] - pd.Timedelta(days=C.GAP)})
    dev = pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")
    parts = [pd.DataFrame({"row": win["row"], "family": "model",
                           "factor": rows["host"].map(dev["model"]).fillna("unknown").astype(str).to_numpy()}),
             pd.DataFrame({"row": win["row"], "family": "os",
                           "factor": rows["host"].map(dev["operating_system"]).fillna("unknown").astype(str).to_numpy()})]
    v = read_versions(log)
    v = v.assign(host=v["host"].astype(str)).merge(win, on="host")
    v = v[(v["first_day"] <= v["hi"]) & (v["last_day"] >= v["lo"])]
    parts.append(pd.DataFrame({"row": v["row"].to_numpy(), "family": v["kind"].astype(str).to_numpy(),
                               "factor": v["factor"].astype(str).to_numpy()}))
    ev = pd.read_parquet(EVENTS, columns=["host", "day", "template_id"])
    ev = ev.assign(host=ev["host"].astype(str), template_id=ev["template_id"].astype(str)) \
        .drop_duplicates(["host", "day", "template_id"]).merge(win, on="host")
    ev = ev[(ev["day"] > ev["lo"]) & (ev["day"] <= ev["hi"])].drop_duplicates(["row", "template_id"])
```

**Factor screening, replication and blast radius** (verbatim, orion_ew/kg_impact.py:run, lines 146-174, trimmed):

```python
    weeks = sorted(rows["week"].unique())
    A, B = rows["week"].isin(weeks[:-1]).to_numpy(), (rows["week"] == weeks[-1]).to_numpy()
    log(f"  target: {target}; {len(rows):,} devices")
    e = edges(rows, log)
    sa, base_a = factor_stats(e, y, A)
    imp = sa[(sa["devices"] >= MIN_SUPPORT) & (sa["wilson_low"] > base_a)].copy()
    sb, base_b = factor_stats(e, y, B)
    imp = imp.merge(sb[["family", "factor", "devices", "health", "lift"]], on=["family", "factor"], how="left",
                    suffixes=("_A", "_B"))
    imp["replicates"] = imp["lift_B"] > 1
    ...
    lift_of = {(f, x): l for f, x, l in zip(imp["family"], imp["factor"], imp["lift_A"])}
    eb = e[B[e["row"].to_numpy()]]
    eb = eb.assign(lift=[lift_of.get(k, np.nan) for k in zip(eb["family"], eb["factor"])])
    rows_b = np.flatnonzero(B)
    model_b = e[(e["family"] == "model")].set_index("row")["factor"].reindex(rows_b).fillna("unknown").to_numpy()
    ...
        sc = eb[eb["family"].isin(fams)].groupby("row")["lift"].max().reindex(rows_b).fillna(0).to_numpy()
        inside = sc > 0
        rr, lo, hi = risk_ratio(y[rows_b], inside)
        a = EV.auc_with_ci(y[rows_b], sc, 2000)
        w = within_auc(y[rows_b], sc, model_b)
        wl, wh = boot_within(y[rows_b], sc, model_b, 1000)
```

Screening rule: a factor is implicated when it has >= 20 period-A devices and the Wilson 95% lower bound of its
device-health rate is above the period-A base rate. Replication = lift on W37 > 1 (point value, no CI). Within-model
ROC-AUC (orion_ew/beyond_type.py:within_auc) averages ROC-AUC over positive-negative pairs of the same hardware
model, weighted by pair count.

**Why-chain construction** (verbatim, orion_ew/kg_impact.py:run, lines 185-189):

```python
    hb = rows_b[y[rows_b] == 1]
    reach = eb[eb["row"].isin(hb) & eb["lift"].notna()]
    covered = reach["row"].nunique() / max(len(hb), 1)
    by_fam = reach.groupby("family")["row"].nunique().reindex(FAMILIES, fill_value=0) / max(len(hb), 1)
    examples = chains(rows, reach, imp, 5)
```

A "why-chain" is any W37 device-health device that has at least one implicated factor. No chain is followed
further; the "earlier device-health devices" are the factor's A counts.

**Results as written** (outputs/thesis/results/s4_kg_impact.md): 12,719 devices, D11 target; base rate A 0.072,
B 0.080. Implicated 11 + 1 + 377 + 600 + 17 = 1,006, seen on B 1,000, replicate 892. Blast radius: hardware model
only 745 devices, risk ratio 3.64 (2.98-4.45), ROC-AUC 0.655 (0.627-0.684); + log template 0.660 (0.626-0.694),
within-model 0.522 (0.490-0.553); all families 3,938 devices (share 0.938), risk ratio 1.40 (0.85-2.31), ROC-AUC 0.650
(0.616-0.685), within-model 0.532 (0.492-0.574). Why-chains reach 96% of W37 device-health devices.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/kg_impact.py:203; outputs/thesis/results/s4_kg_impact.md "Examples" | `chains` writes the first 4 characters of real hostnames into the thesis report (5 example lines in the current file; not copied here). Host prefixes can encode site / store. kg_examples (F7) hashes IDs; this one does not. scripts/build_review_pack.py masks hostnames, but the report itself is not masked. |
| 2 | Medium | orion_ew/kg_impact.py:187 | Why-chain coverage (96%) has no comparison group: the all-family blast radius already holds 93.8% of all W37 devices (share 0.938), so most negatives would also be "reached". 96% is not evidence of explanation (B4 / L32 addresses accuracy separately). |
| 3 | Medium | orion_ew/kg_impact.py:151 | Screening tests thousands of factors with an uncorrected Wilson bound; B4 reports 518 of 5,921 survive BH 5% vs 1,006 here (s4_kg_impact.md B4 section). Report headline still uses the uncorrected 1,006 / 892. |
| 4 | Medium | orion_ew/kg_impact.py:47-48 | `read_versions` returns the cache whenever it exists; if it was built before the S0 tables finished, it is never rebuilt (no check of source or date). Cache 10 Oct 09:00; S0 marked done 10 Oct (THESIS_STATUS.md line 308): consistent but not checked by code. |
| 5 | Medium | orion_ew/kg_impact.py:68-70 | min first-seen / max last-seen merges gaps: a version removed and later re-installed counts as present throughout. S0 dates are per-week first / last seen (docstring), so presence is coarse at week level; a version installed after the window end but in the same week can count if its weekly first-seen date is early. |
| 6 | Medium | orion_ew/kg_impact.py:15-16 | Docstring still describes the interim population; the run used D11. |
| 7 | Low | orion_ew/kg_impact.py:87-90 | Model and OS edges are static (current device table), not windowed; the docstring says every edge is inside the window. |
| 8 | Low | orion_ew/kg_impact.py:93 vs 99 | Version edges use an inclusive 19-day window (ref-21 .. ref-3), log edges an 18-day window (ref-20 .. ref-3). |
| 9 | Low | orion_ew/kg_impact.py:155 | Replication = point lift on B > 1, no CI; with small B counts many "replications" can be noise (F7 adds Wilson CIs for the top 20 only). |
| 10 | Low | orion_ew/kg_impact.py:146-147 | A / B weeks come from the data (`weeks[:-1]`, `weeks[-1]`); if the training set gains a week, the locked week moves silently. |
| 11 | Low | outputs/thesis/results/s4_implicated_factors.csv (10 Oct 14:14) vs code (11 Oct 17:50) | Main S4 results predate the last code change (likely the `summary_lines` hook); not rerun. |
| 12 | Low | orion_ew/kg_impact.py:239 | `write_md` imports kg_stats, which imports kg_impact and kg_examples (circular); works only because the import is inside the function. |

**Could not verify:**
- What the 11 Oct 17:50 change to kg_impact.py was (no diff available; results not rerun).
- Whether S0 driver / app `first_seen` values are real install dates or per-week load dates.
- That `C.LOOKBACK` was 21 when the 10 Oct S4 run happened (tuned_params.json 13:51 predates the run at 14:14, so likely yes).

### orion_ew/kg_eval.py

**Header.** 152 lines (read in full, lines 1-152), last modified 2026-10-11 17:50. T35: evaluates the PRODUCTION
knowledge graph (symptom patterns, not the S4 factor graph): node / edge schema, pattern strength, how many alerts
have a matching pattern, and replication (patterns re-mined on the selection weeks only and re-measured on the
locked week). Its replication CSV also feeds production (P5).

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `outputs/thesis/results/kg_nodes.csv`, `kg_edges.csv`, `kg_replication.csv` | 2026-10-10 14:21 | After the graph / patterns (14:01) and alerts (14:02). Older than the code (11 Oct 17:50). |
| `outputs/thesis/results/kg.md` | 2026-10-11 17:50 | Main body from the 10 Oct run; the B4 summary was rewritten by orion_ew/kg_stats.py (line 364). |

**Where it fits.** T35 (THESIS_STATUS.md line 50), P5 (line 204, 221). Callers: scripts/regenerate_results.py step
"kg" (lines 26, 31), hence also scripts/freeze_results.py step 1; `python3 -m orion_ew.kg_eval`. Consumer of its
output: orion_ew/graph.py `Explainer.load(replicated_only=True)` reads `C.KG_REPLICATION` = this module's
`kg_replication.csv` (config.py line 35; graph.py line 226): a production feature depends on a thesis result file.
Calls: orion_ew/graph.py (`load_graph`, `symptom_lists`, `symptoms_frame`, `mine_patterns`),
orion_ew/features.py:feature_quantiles, orion_ew/tuning/common.py:week_split (lines 53-57), orion_ew/evaluation.py
(`wilson_ci`, `_md`), orion_ew/kg_stats.py:summary_lines (inside `write_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/knowledge_graph.pkl` (`C.GRAPH`, via `G.load_graph`) | `run` |
| reads | `artifacts/patterns.parquet` (`C.PATTERNS`), `artifacts/alerts.parquet` (`C.ALERTS`), `artifacts/training_set.parquet` | `run` |
| writes | `outputs/thesis/results/kg_nodes.csv`, `kg_edges.csv`, `kg_replication.csv`, `kg.md` | `run`, `write_md` |

**Constants and config used.** Config (tuned values from tuned_params.json `kg`): `C.SYMPTOM_PCT` 80,
`C.MIN_PATTERN_SUPPORT` 30, `C.KG_METHOD` "cases" (report text only), `C.FEATURE_COLS`; `C.PATTERNS`, `C.ALERTS`,
`C.GRAPH`, `C.TRAINING_SET`. Hard-coded: testable support >= 30 (line 62; equals `MIN_PATTERN_SUPPORT` by value
only), lift bands (< 1, 1-1.5, 1.5-2, >= 2), quantile list, tier "Normal" (line 86), and the static sentences "No
pattern reaches 2x lift" (line 140) and "Study 4 found ...".

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `schema(g)` (26-30) | Counts nodes by type and edges by (from type, relation, to type). | graph -> (nodes, edges) DataFrames | none | `run` |
| `distribution(p)` (33-38) | Quantiles (min, p10, p25, median, p75, p90, max) of support, confidence, lift, issue share, fix share. | -> DataFrame | none | `run` |
| `members(sym_sets, pattern_id)` (41-43) | Boolean: which devices hold every symptom of the pattern (IDs joined by " + "). | -> bool array | none | `replication` |
| `replication(train, log)` (46-77) | Splits by week (`week_split`: last week = test). Symptom thresholds from selection-week healthy devices (`label_any == 0`), applied to both periods; patterns re-mined on selection weeks; per pattern, test support / device-health / lift vs the test base rate. Spearman of lifts on patterns with >= 30 test devices; count of lift > 1 that stay > 1; device-health rate of test devices matching any lift > 1 pattern vs the rest (Wilson CIs). | -> (DataFrame, summary dict) | none (no randomness) | `run` |
| `run(log)` (80-94) | Loads the production graph, patterns and alerts; flagged = tier != "Normal"; runs replication on non-feedback training rows; writes 3 CSVs and the md. | | writes 4 files | regenerate_results, `__main__` |
| `write_md(nodes, edges, pat, dist, flagged, alerts, rep, s)` (97-148) | Report: mermaid schema, node / edge tables, pattern bands and quantiles, coverage (flagged devices with a pattern, Wilson CI; all scored devices), replication bullets, top 10 by selection lift, reading notes, B4 summary. | | writes `kg.md` | `run` |
| `__main__` (151-152) | `run()`. | | | CLI |

**Replication** (verbatim, orion_ew/kg_eval.py:replication, lines 47-62):

```python
    dev, test, dev_weeks, test_week = week_split(train)
    d, t = train[dev].reset_index(drop=True), train[test].reset_index(drop=True)
    q = F.feature_quantiles(d[d["label_any"] == 0])
    sd = G.symptom_lists(G.symptoms_frame(d[C.FEATURE_COLS], q, C.SYMPTOM_PCT))
    st = [set(s) for s in G.symptom_lists(G.symptoms_frame(t[C.FEATURE_COLS], q, C.SYMPTOM_PCT))]
    pat, base_dev = G.mine_patterns(d, sd, quiet)
    y = t["label_hw"].to_numpy()
    base_t = y.mean()
    rows = []
    for r in pat.itertuples(index=False):
        m = members(st, r.pattern_id)
        n, k = int(m.sum()), int(y[m].sum())
        rows.append({"pattern": r.pattern, "dev_support": r.support, "dev_lift": r.lift_hw, "test_support": n,
                     "test_hw": k, "test_lift": (k / n / base_t) if n else np.nan})
    rep = pd.DataFrame(rows)
    ok = rep["test_support"] >= 30
```

Leak guard: thresholds and patterns use only the selection weeks; the descriptive part (production patterns) is
mined on all weeks incl. W37, as stated in the docstring.

**Results as written** (outputs/thesis/results/kg.md): production settings p80, support 30, method "cases"; 455
patterns (30 single, 425 pairs), lift max 2.281; coverage 70 of 70 flagged devices = 100% (95%-100%), 87% of all
scored devices. Replication on W37: 452 patterns mined, 431 testable, Spearman 0.45, 170 of 242 lift > 1 patterns
keep lift > 1; matched devices 8.9% (7.9%-9.9%, 3,204 devices) vs 5.0% (3.8%-6.6%, 993 devices).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/kg_eval.py:140; kg.md line 84 | Static text "No pattern reaches 2x lift" printed next to "(max 2.28)": the report contradicts itself (the lift table also shows max 2.281). |
| 2 | Medium | THESIS_STATUS.md lines 165, 204 vs kg.md | Tracker numbers are stale: "452 patterns (max lift 1.63) ... Spearman 0.31" (line 165) and "45 of 107 with lift > 1" (line 204); kg.md now says 455 patterns, max 2.28, Spearman 0.45, 170 of 242. |
| 3 | Medium | orion_ew/kg_eval.py:92; orion_ew/graph.py:226 | Production alert filtering (P5) reads a thesis CSV; regenerating thesis results changes which patterns production shows, and deleting `outputs/` breaks it. Replicated patterns are mined on W35+W36 while production patterns are mined on all weeks, so the match between the two sets is by pattern text only (graph.py not re-read here). |
| 4 | Low | orion_ew/kg_eval.py:86 vs 124 | `flagged` = tier != "Normal", which includes the known-problem tier (config.py line 130); the text says "Elevated or High". |
| 5 | Low | orion_ew/kg_eval.py:134 | `k1 / n1` has no zero guard (the next value uses `max(n0, 1)`). |
| 6 | Low | orion_ew/kg_eval.py:62 | Testable threshold 30 is a separate literal from `C.MIN_PATTERN_SUPPORT` (tuned 30); they agree by value only. |
| 7 | Low | orion_ew/kg_eval.py:88, 52 | Replication uses all non-feedback rows with `label_hw` as y (other-ticket devices are negatives) without calling `M.target_frame`; equal to D11 now, would differ if D11 were switched off. |
| 8 | Low | kg CSVs (10 Oct 14:21) vs code (11 Oct 17:50) | Results predate the last code edit (probably the B4 hook); main body not rerun. |

**Could not verify:**
- How orion_ew/graph.py matches `kg_replication.csv` rows to production patterns (graph.py not re-read for this part).
- Whether `G.mine_patterns` reads `C.MIN_PATTERN_SUPPORT` (30) or its own default.

### orion_ew/kg_examples.py

**Header.** 189 lines (read in full, lines 1-189), last modified 2026-10-11 16:44. F7 / RQ3 evidence: (1) the top 20
replicating S4 factors, one row per co-installed device set, with Wilson lift CIs on W35+W36 and W37; (2) three
worked why-chains for current High-tier alerts (telemetry anomaly -> symptom -> issue -> usual fix, plus shared S4
factors), with salted-hash device IDs.

Files it writes and their dates:

| File | Modified | Note |
|---|---|---|
| `outputs/thesis/results/s4_kg_top_factors.csv` | 2026-10-11 16:44 | Same minute as the code; newer than the model. Older than kg_impact.py (17:50), which it imports. |
| `outputs/thesis/results/s4_kg_examples.md` | 2026-10-11 16:44 | Same run. |

**Where it fits.** F7 (THESIS_STATUS.md line 333); L27 (line 132) quotes its top factor. Callers:
scripts/freeze_results.py step `s4_examples` (line 63); orion_ew/kg_stats.py line 31 imports `FAMILY` and
`population`; scripts/build_review_pack.py line 34 includes the report. Calls: orion_ew/kg_impact.py (`edges`,
`factor_stats`, `read_versions`, `MIN_SUPPORT`), orion_ew/model.py:target_frame, orion_ew/graph.py:Explainer
(`load(replicated_only=True)`, `best_pattern`, private `_neighbours`, `cases`, `k`), orion_ew/anonymise.py:key,
orion_ew/evaluation.py (`wilson_ci`, `_md`), orion_ew/logs.py:log_hosts.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet`, `artifacts/devices.parquet`, `artifacts/log_events.parquet`, `artifacts/device_versions.parquet` (via kg_impact) | `population`, `run` |
| reads | `artifacts/alerts.parquet` (`C.ALERTS`), `artifacts/telemetry.parquet` (`C.TELEMETRY`, column date, for "as of") | `run` |
| reads | production graph files via `G.Explainer.load` (graph / patterns / cases), `outputs/thesis/results/kg_replication.csv` (`C.KG_REPLICATION`) | `run` |
| writes | `outputs/thesis/results/s4_kg_top_factors.csv`, `outputs/thesis/results/s4_kg_examples.md` | `run` |

**Constants and config used.** Config: `C.LOOKBACK` (21), `C.SYMPTOM_PCT` (80, text), `C.KG_REPLICATION`,
`C.ALERTS`, `C.TELEMETRY`, `C.TRAINING_SET`, `C.OTHER_TICKETS_AS_NEGATIVES` (through `M.target_frame`); the
production explainer's tuned `k` (30) through `ex.k`. Hard-coded: `TOP` 20, 3 examples, "High" tier, 3 drivers /
4 shared factors shown, and typed text "within-model ROC-AUC 0.52-0.53" (line 177), "labels stop on 13 Sep" and
"(W35-W37)" (line 180).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `wilson(k, n)` (30-32) | Thin wrapper over `EV.wilson_ci` with int casts. | -> (lo, hi) | none | `top_factors` |
| `population(log)` (35-42) | S4 population: non-feedback training rows on log hosts, `M.target_frame(..., "hw")` (D11), A = all weeks but the last, B = last week. `log` unused. | -> (rows, y, a, b, weeks) | file read | `run`, kg_stats |
| `top_factors(e, y, a, b, log)` (45-78) | Same screen as S4 (>= 20 devices, Wilson lower bound > A base rate), keeps lift on B > 1, groups factors with exactly the same A device set into a cluster (hash of the sorted row list), ranks by Wilson lower bound then A devices, keeps the first factor per cluster, top 20 with lift CIs = Wilson rate CI / base rate; "CI above 1" flag on B. `log` unused. | -> (table, replicating factors, stats dict) | none | `run` |
| `why_chain(r, ex, imp, versions, pat_rep, cases)` (81-94) | For one alert: top drivers, symptoms, best pattern, k nearest past device-health cases (issue and fix votes), replicating S4 factors present on the device (versions + hardware model only), pattern replication row. | -> dict | none | `run` |
| `example_md(i, r, w, asof)` (97-137) | Markdown for one alert: hashed device ID, tier, risk, ticket status, coverage, model; 1 anomaly (value vs healthy 10-90% range, slope); 2 symptoms; 3 pattern with Wilson CI and replication; case vote; 4 usual fix; shared S4 factors; what the product shows (P3). | -> list of lines | none | `run` |
| `run(log)` (140-185) | Builds edges and the top-factor table (CSV), loads alerts, "as of" = latest telemetry date, the replicated-only explainer, the replication CSV, versions seen in the last 21 days; picks up to 3 High-tier alerts with different `pattern_issue`; writes the md. | | writes 2 files | freeze_results, `__main__` |
| `__main__` (188-189) | `run()`. | | | CLI |

**Co-installation clusters** (verbatim, orion_ew/kg_examples.py:top_factors, lines 48-62):

```python
    imp = sa[(sa["devices"] >= KI.MIN_SUPPORT) & (sa["wilson_low"] > base_a)]
    imp = imp.merge(sb[["family", "factor", "devices", "health"]], on=["family", "factor"], how="left",
                    suffixes=("_A", "_B")).fillna({"devices_B": 0, "health_B": 0})
    imp["lift_A"] = imp["rate"] / base_a
    imp["lift_B"] = (imp["health_B"] / imp["devices_B"].replace(0, np.nan)) / base_b
    imp = imp[imp["lift_B"] > 1].copy()
    # Same device set on W35+W36 -> one co-installation cluster.
    ea = e[a[e["row"].to_numpy()]]
    keys = set(zip(imp["family"], imp["factor"]))
    sets = (ea[[k in keys for k in zip(ea["family"], ea["factor"])]]
            .groupby(["family", "factor"])["row"].apply(lambda r: hash(tuple(sorted(r)))))
    imp["cluster"] = [sets.get((f, x)) for f, x in zip(imp["family"], imp["factor"])]
    imp = imp.sort_values(["wilson_low", "devices_A"], ascending=False)
    first = imp.drop_duplicates("cluster")
    size = imp.groupby("cluster").size()
```

**Results as written** (outputs/thesis/results/s4_kg_examples.md and s4_kg_top_factors.csv): 1,006 factors
implicated, 892 replicate, 707 distinct device sets. Top row: hardware model OptiPlex Tower Plus 7010, W35+W36 65
devices (33 device-health), lift 7.04 (5.39-8.67); W37 30 (20), lift 8.38 (6.13-10.15), "yes, CI above 1". Three
High-tier examples as of 2026-10-09 (risk 0.668, 0.646, 0.641); IDs in the file are salted hashes (not copied).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/kg_examples.py:86 | Uses the private `Explainer._neighbours`; a change in orion_ew/graph.py breaks F7 silently or changes the case vote. |
| 2 | Medium | orion_ew/kg_examples.py:177, 180 | Typed numbers / dates ("0.52-0.53", "13 Sep", "W35-W37") instead of reading S4 results and `C.LABEL_END`. |
| 3 | Medium | orion_ew/kg_examples.py:52-53 vs orion_ew/kg_impact.py:155 | Replication definitions differ slightly: kg_impact counts lift_B > 1 among factors seen on B; here factors unseen on B get NaN lift and are dropped, then "CI above 1" is a further, stricter flag. Both give 892 now. |
| 4 | Low | orion_ew/kg_examples.py:154, 89-90 | Shared factors on an alert use versions seen in the last 21 days up to "as of" (no GAP, no first-seen check) and only the version + hardware-model families (OS and log templates are never checked), so "none present" can be wrong for those families. |
| 5 | Low | orion_ew/kg_examples.py:148-149 | "As of" = latest telemetry date, read separately from `alerts.parquet` (10 Oct 14:02); if telemetry is refreshed without re-scoring, the date printed is not the alerts' date. |
| 6 | Low | orion_ew/kg_examples.py:35-42 vs orion_ew/kg_impact.py:130-147 | Population logic duplicated (kg_impact.run inlines the same rule without `M.target_frame`); `FAMILY` duplicates `KI.FAMILY_NAMES` with a different label ("App version" vs "Application version"). |
| 7 | Low | orion_ew/kg_examples.py:35, 45 | `log` parameters unused; `wilson` is a one-line wrapper. |
| 8 | Low | orion_ew/kg_examples.py:71-73 | Lift CI = Wilson rate CI / base rate; base-rate uncertainty ignored (stated in the report as "Wilson intervals of the rate divided by the base rate"). |
| 9 | Low | orion_ew/kg_examples.py:57-58 | Clusters need exactly identical A device sets; near-identical co-installed bundles stay separate (B4 reports 305 bundles under BH). |

Privacy: device IDs are salted hashes via orion_ew/anonymise.py:key (line 98); unlike kg_impact.chains, no host
prefix is written.

**Could not verify:**
- That `A.key` salt is secret and stable (orion_ew/anonymise.py not re-read here).
- That the three example devices' pattern counts exclude the device itself (the report says they may include it).

## Part 6 - newest modules (B1, B4, B5, B6, B7, B8): metric anomaly, KG statistics, vector DB, duplicates, text evaluation, outcomes, API

Reference dates for this part: `artifacts/model.joblib` 2026-10-10 14:01, `artifacts/tuned_params.json`
2026-10-10 13:51. Settings in force (config.py defaults overridden at import by tuned_params.json): `LOOKBACK` 21
(default 30), `MIN_COVERAGE` 14 (default 7), `GAP` 3, `RANDOM_STATE` 42. All seven files below were last modified
on 2026-10-11. Every path in this part is under `config.HOME` (= the repo root unless the environment variable
`ORION_HOME` is set, e.g. for the synthetic demo).

### orion_ew/metric_anomaly.py

**Header.** 365 lines (read in full, lines 1-365), last modified 2026-10-11. B1 / RQ2 anomaly layer: four
unsupervised detectors on the 135 telemetry features (Isolation Forest, PCA reconstruction error, count of
"unusual readings" beyond the healthy 80th percentile, per-device CUSUM), fitted on clean controls only, scored
against two labels (device-health ticket; Critical event 1-3 days later). An optional part fuses S2 log anomaly
scores with the telemetry Isolation Forest.

Files it writes and their dates:

| File | Modified | Written by |
|---|---|---|
| `outputs/thesis/results/b1_anomaly_fusion.md` | 2026-10-11 18:41 | `write` (main part), then `fusion` (replaces everything from `FUSION_HEAD` on) |
| `outputs/thesis/results/b1_anomaly_fusion_optional.csv` | 2026-10-11 18:41 | `fusion` |
| `artifacts/eval/b1_metric_anomaly_devicedays.parquet` (`DAYDAYS`) | 2026-10-11 17:37 | `crit_part` |
| `artifacts/eval/b1_thresholds.json` | 2026-10-11 17:43 | `write` |

The md (18:41) is newer than the thresholds json (17:43): the last run was `--fusion` (or `run(reuse=True)`), which
only rewrites the optional section; the main tables date from the 17:4x run.

**Where it fits.** B1 (THESIS_STATUS.md line 318), limitation L31 (line 136), update log line 191. Callers (grep):
none in run_pipeline.py, orion_ew/triage.py, dashboard/, scripts/freeze_results.py or scripts/regenerate_results.py;
run by hand (`python3 -m orion_ew.metric_anomaly [--reuse | --fusion]`). Its device-day file is read by
orion_ew/kg_stats.py (B4 linked anomalies) and orion_ew/outcomes.py (CUSUM change-point lead time), see below.
Calls: orion_ew/features.py (`TelemetryStore`, `feature_matrix`, `feature_quantiles`, `to_day`),
orion_ew/graph.py:symptoms_frame, orion_ew/anonymise.py:key, orion_ew/evaluation.py (`auc_with_ci`,
`pr_auc_with_ci`, `wilson_ci`, `delong_test`, `_md`), orion_ew/frozen_eval.py:cohort, orion_ew/log_anomaly.py
(`load_events`, `_any_between`, `_days_by_host`), orion_ew/logs.py:log_hosts.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/training_set.parquet` (`C.TRAINING_SET`) | `ticket_part`, `crit_part` |
| reads | `artifacts/eval/oof_predictions.parquet` (10 Oct 13:54), `artifacts/eval/w37_predictions.parquet` (10 Oct 13:54) | `ticket_part` |
| reads | `artifacts/eval/m5_new_weeks_predictions.parquet` (11 Oct 17:23) + the M5 cohort via `frozen_eval.cohort` | `ticket_part` |
| reads | telemetry store (`F.TelemetryStore()`) | `run` |
| reads | `artifacts/log_events.parquet` (through `log_anomaly.load_events`) | `crit_part` |
| reads | `artifacts/log_anomaly_scores.parquet` (10 Oct 13:48) | `run` (existence check), `fusion` |
| reads / writes | `artifacts/eval/b1_metric_anomaly_devicedays.parquet` | `crit_part` (write; read with `reuse`), `fusion` (read) |
| writes | `outputs/thesis/results/b1_anomaly_fusion.md`, `artifacts/eval/b1_thresholds.json` | `write` |
| writes | `outputs/thesis/results/b1_anomaly_fusion.md` (tail), `b1_anomaly_fusion_optional.csv` | `fusion` |

**Constants and config used.** Config: `C.LOOKBACK` (21 tuned) and `C.GAP` (3) give `SPAN` = 18 days (line 36);
`C.MIN_COVERAGE` (14 tuned) in `crit_part`; `C.FEATURE_COLS`, `C.RANDOM_STATE` (42), paths. Hard-coded, not in
config: `BASE_DAYS` 7, `K_CUSUM` 0.5, `H_CUSUM` 4.0 (line 37); `N_BOOT` 1000 (but `crit_eval` uses 300, `fusion`
500); `CRIT_SELECT` 24 Aug-3 Sep and `CRIT_REPORT` 4-10 Sep and 14 Sep-6 Oct (lines 41-42); Isolation Forest 300
trees; PCA 90% variance; clip at +-10 SD; symptom percentile 80; the fold weeks W35/W36/W37 (lines 160-161); the
percentile grid 50-98 and 99-99.9 for max-F1; top-5% threshold; `WEIGHTS` 0-1 step 0.1; `LOG_SCORES` ("pca",
"markov"), `MET` "iforest"; ticket-label cut-off date 2026-09-04 in `fusion` (line 325); the S2 rule value "0.695"
and the reading sentences ("up to +0.03", "<= 0.58", "0.73-0.77") typed into the report text (lines 257, 270,
347-350).

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `Detectors` (45-61): `fit(X)` | Median imputer (keeps empty columns), standard scaler, clip to +-10; Isolation Forest (300 trees) and PCA (90% variance) on the scaled rows; healthy-fleet quantiles from the raw rows for the symptom count. | X (clean controls only) -> self | seeds `C.RANDOM_STATE` | `ticket_part`, `crit_part`; F.feature_quantiles |
| `Detectors.score(X)` (56-61) | Isolation Forest score negated (higher = more unusual), PCA squared reconstruction error, number of symptoms beyond p80 (`G.symptoms_frame`). | X -> dict of 3 arrays | none | `score_rows`, `crit_part` |
| `cusum_scores(store, hosts, end_days)` (64-87) | Per device: takes the `SPAN`-day daily series up to `end_day`, flips signs so "up = worse", standardises each metric by the device's own first 7 days (SD floored at 10% of the mean + 0.001), runs a one-sided CUSUM on the remaining days. Score = number of metrics that ever alarm + 1/(1 + days since the last alarm). Devices with fewer than 10 days or not in the store get 0. | -> float array | none | `score_rows`, `crit_part`; `store.window`, `store.sign` |
| `score_rows(det, store, rows, X)` (90-93) | Detector scores plus CUSUM with the window ending `ref_date - GAP` (same end as the training features). | -> DataFrame | none | `ticket_part` |
| `prf(y, pred)` (97-100) | Precision, recall, F1 (0 when empty). Same as log_anomaly.prf. | | none | `f1_threshold`, `evaluate` |
| `f1_threshold(y, s)` (103-105) | Threshold with the highest F1 over score percentiles 50-98 (step 1) and 99-99.9 (step 0.1); first maximum wins. | -> float | none | `thresholds` |
| `OPS` (108) | The two operating points: max-F1 and top-5%. | | | `evaluate` |
| `thresholds(y, sc)` (111-118) | Per score column (NaN filled with the column median): max-F1 threshold, 95th percentile, and the share flagged at the max-F1 threshold. Called on selection rows only. | -> dict | none | `ticket_part`, `crit_eval` |
| `evaluate(y, scores, thr, n_boot, share_matched)` (121-145) | Per score: ROC-AUC and PR-AUC with bootstrap CIs; at each operating point the flagged share, precision, recall and false alarms per 1,000 negatives with a Wilson CI. For `share_matched` columns the threshold is re-set to flag the same share as on the selection weeks (a percentile of the **report** scores). | -> DataFrame (with `_auc`) | bootstrap (seed inside `EV`) | `ticket_part`, `crit_eval` |
| `ticket_part(store, log)` (149-188) | Label (a). Training-set rows without feedback rows, joined to the out-of-fold (W35/W36) and W37 locked scores as "supervised". Three folds: W35 -> W36, W36 -> W35, W35+W36 -> W37 (detectors fitted on the fit weeks' clean rows, `label_any == 0`). W38-W41: detectors on all clean rows, scored on the M5 cohort; reference = the frozen 13 Sep model column of `m5_new_weeks_predictions.parquet` (an assert checks rows and labels match). Thresholds from the two selection folds pooled. | -> (dict of tables, thresholds) | file reads; log | `run` |
| `crit_part(store, log, reuse)` (192-223) | Label (b). Optional reuse of the saved device-days. Otherwise: Critical-event days per host from the S2 event table; hosts = log hosts that have telemetry; detectors fitted on clean W35+W36 training rows; for each period (selection, two report periods) builds every host x day, features over `SPAN` days ending that day, keeps rows with coverage >= `MIN_COVERAGE`, scores 4 detectors, label = Critical event on d+1..d+3. | -> (dict, thresholds) | writes `DAYDAYS` | `run` |
| `crit_eval(allf)` (226-233) | Thresholds on the "select" period, evaluation on each report period with 300 bootstrap rounds. | | none | `crit_part` |
| `write(tick, tthr, crit, cthr)` (236-280) | Report: method note, detector settings, one table per ticket fold and per Critical period, reading lines with computed "best detector vs supervised" values. Also saves both threshold sets. | | writes md + json | `run` |
| `run(log, reuse)` (283-292) | Builds the store, runs both parts, writes, then runs `fusion` if the S2 score file exists. | | | `__main__` |
| `FUSION_HEAD`, `LOG_SCORES`, `MET`, `WEIGHTS` (296-298) | Optional-part constants. | | | |
| `_ecdf(ref, x)` (301-304) | Percentile of x in the sorted selection distribution `ref` (right side). | -> array 0-1 | none | `fusion` |
| `fusion(log, n_boot)` (307-357) | Merges S2 Critical-split scores (PCA, Markov) with B1 Isolation Forest per device-day (W38-W41 excluded). Selection = S2 non-test days that are in the B1 file (24-31 Aug); report = S2 test days (1-10 Sep). Weight w chosen on selection by ROC-AUC (Critical label). Six candidates (log only, telemetry only, max, rank average, weighted, noisy-OR); for the ticket label only days <= 4 Sep without a known problem. DeLong test against the better single score (chosen on the report rows). Replaces the old optional section of the md. | -> DataFrame | writes md tail + csv | `run`, `__main__ --fusion` |
| `__main__` (360-365) | `--fusion` runs only the fusion; else `run(reuse="--reuse" in argv)`. | | | CLI |

**Detectors are fitted on clean controls only** (verbatim, orion_ew/metric_anomaly.py:ticket_part lines 158-170):

```python
    clean = tr["label_any"] == 0
    X = tr[C.FEATURE_COLS].to_numpy(float)
    folds = {"W35 -> W36": (["2026-W35"], "2026-W36"), "W36 -> W35": (["2026-W36"], "2026-W35"),
             "W35+W36 -> W37": (["2026-W35", "2026-W36"], "2026-W37")}
    parts = {}
    for name, (fit_w, test_w) in folds.items():
        fm = (tr["week"].isin(fit_w) & clean).to_numpy()
        te = (tr["week"] == test_w).to_numpy()
        det = Detectors().fit(X[fm])
        sc = score_rows(det, store, tr[te], X[te]).assign(supervised=tr.loc[te, "supervised"].to_numpy())
```

**CUSUM** (verbatim, :cusum_scores lines 72-86):

```python
        v = v * store.sign
        base, rest = v[:BASE_DAYS], v[BASE_DAYS:]
        with np.errstate(all="ignore"):
            mu, sd = np.nanmean(base, 0), np.nanstd(base, 0)
        sd = np.where(np.isfinite(sd), np.maximum(sd, 0.1 * np.abs(np.nan_to_num(mu)) + 1e-3), 1.0)
        z = np.nan_to_num((rest - np.nan_to_num(mu)) / sd)
        s = np.zeros(z.shape[1])
        alarm_any, last = np.zeros(z.shape[1], bool), -1
        for t in range(len(z)):
            s = np.maximum(0, s + z[t] - K_CUSUM)
            hit = s > H_CUSUM
            if hit.any():
                last = t
            alarm_any |= hit
        out[i] = alarm_any.sum() + (1.0 / (1 + (len(z) - 1 - last)) if last >= 0 else 0.0)
```

**Thresholds chosen on the selection weeks** (verbatim, :thresholds lines 111-118 and :ticket_part lines 180-182):

```python
def thresholds(y, sc):
    """Per score: the max-F1 threshold and the threshold that flags 5% of rows (both from the selection weeks)."""
    out = {}
    for c in sc.columns:
        s = sc[c].fillna(sc[c].median()).to_numpy()
        out[c] = {"f1": f1_threshold(y, s), "top5": float(np.percentile(s, 95)),
                  "share_f1": float((s >= f1_threshold(y, s)).mean())}
    return out
...
    sel_y = np.r_[parts["W35 -> W36"][0], parts["W36 -> W35"][0]]
    sel = pd.concat([parts["W35 -> W36"][1], parts["W36 -> W35"][1]], ignore_index=True)
    thr = thresholds(sel_y, sel)
```

**Results (copied from `outputs/thesis/results/b1_anomaly_fusion.md`, lines 87-88).** Best unsupervised detector
vs supervised ROC-AUC: W35 -> W36 0.536 vs 0.698; W36 -> W35 0.565 vs 0.688; W35+W36 -> W37 0.559 vs 0.714; W38-W41
0.525 vs 0.656. Critical event: 4-10 Sep 0.516, W38-W41 0.512 (S2 rule 0.695). Rows: W37 4,197 devices / 334
device-health; W38-W41 15,010 / 1,250; Critical 4-10 Sep 96,016 device-days / 8,100 positive; W38-W41 321,599 /
23,520.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/metric_anomaly.py:290, 356 | `RESULTS.relative_to(C.ROOT)` / `p.relative_to(C.ROOT)` in log lines: `RESULTS` is under `C.HOME`; with `ORION_HOME` outside the repo this raises `ValueError` after the md is written (run stops before `fusion`). |
| 2 | Medium | :185 | `sc.fillna(sc.median())` silently fills a missing "supervised" score (rows without an OOF / W37 prediction) with the median; no count is logged. |
| 3 | Medium | :136-137 | For W38-W41 the supervised threshold is a percentile of the **report** scores (share-matched). This uses the test distribution; it is stated in the report note, but the supervised row is then not a fully "chosen-before" operating point. |
| 4 | Low | :117 | `f1_threshold(y, s)` is computed twice per column (once for `f1`, once for `share_f1`). Inefficiency only. |
| 5 | Low | :229-232 | `crit_eval` uses 300 bootstrap rounds, `N_BOOT` is 1000, `fusion` 500; the report says "bootstrap" without the count. |
| 6 | Low | :97-105 | `prf` and the percentile grid are copies of orion_ew/log_anomaly.py:prf / best_threshold (duplicated logic). |
| 7 | Low | :257, 270, 347-350 | S2 value 0.695 and fusion reading ("up to +0.03", "<= 0.58", "0.73-0.77") are typed text; they go stale if S2, S3 or F5 are rerun. |
| 8 | Low | :325 | Ticket-label cut-off `2026-09-04` (label window d+3..d+9 closes by 13 Sep) is hard-coded; not tied to the incident data end. |
| 9 | Low | :203-204 | Critical-label detectors are fitted on clean W35+W36 training rows whose windows overlap the selection device-days of the same devices (no labels used, but "clean" is a ticket-based filter). |
| 10 | Low | :331-334 | In `fusion` the "better single score" is picked on the report rows (by ROC-AUC on test), then DeLong compares against it. Conservative for the fused rows, but a test-set choice. |
| 11 | Low | :291-292 | `fusion` runs only if `log_anomaly_scores.parquet` exists (10 Oct 13:48, older than both modules); no staleness check. |

**Could not verify:**

- That `EV.auc_with_ci` / `pr_auc_with_ci` use a fixed seed (they live in orion_ew/evaluation.py; covered in Part 2).
- That every training-set row has an OOF / W37 prediction (would need a join count; not run).
- Nothing else: the optional-section numbers quoted in THESIS_STATUS.md line 318 match the md (log only (pca) 0.691
  (0.686-0.696), md line 98; markov rank average 0.575 (0.561-0.592), +0.029, p = 6.1e-06, md line 119).

### orion_ew/kg_stats.py

**Header.** 375 lines (read in full, lines 1-375), last modified 2026-10-11. B4 / RQ3 statistics for the knowledge
graph: (1) factor screen with Benjamini-Hochberg (BH) false-discovery control and W37 replication, (2) bundles of
co-installed versions (Jaccard), (3) Mantel-Haenszel adjustment for hardware model, (4) linked log + telemetry
anomalies, (5) why-chain accuracy against the majority answer (exact McNemar).

Files it writes and their dates:

| File | Modified | Written by |
|---|---|---|
| `outputs/thesis/results/b4_kg_stats.md` | 2026-10-11 17:50 | `write` |
| `outputs/thesis/results/b4_factor_tests.csv` | 2026-10-11 17:50 | `write` |
| `artifacts/eval/b4_summary.json` | 2026-10-11 17:50 | `run` |
| `outputs/thesis/results/s4_kg_impact.md`, `outputs/thesis/results/kg.md` | 2026-10-11 17:50 | `run` (replaces their B4 section in place) |

**Where it fits.** B4 (THESIS_STATUS.md line 320), L32 (line 137), update log line 192. Callers (grep):
orion_ew/kg_impact.py line 239 and orion_ew/kg_eval.py line 146 import `summary_lines` to add the B4 section to
their own reports. Not in run_pipeline.py, triage, dashboard, freeze_results or regenerate_results: run by hand
(`python3 -m orion_ew.kg_stats`). Calls: orion_ew/kg_examples.py (`population`, `FAMILY`), orion_ew/kg_impact.py
(`edges`, `factor_stats`, `risk_ratio`, `MIN_SUPPORT` = 20, `FAMILIES`), orion_ew/graph.py (`wilson_lower`,
`symptom_lists`, `symptoms_frame`, `mine_patterns`, `Explainer`, `UNKNOWN`), orion_ew/features.py:feature_quantiles,
orion_ew/tuning/common.py:week_split, orion_ew/evaluation.py (`wilson_ci`, `mcnemar_test`, `_md`), scipy.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | S4 population and edges (through `kg_examples.population`, `kg_impact.edges`; paths not opened here) | `screen` |
| reads | `artifacts/log_anomaly_scores.parquet` (10 Oct 13:48) | `linked` |
| reads | `artifacts/eval/b1_metric_anomaly_devicedays.parquet` (11 Oct 17:37) | `linked` |
| reads | `artifacts/training_set.parquet` | `why_chain_accuracy` |
| reads / writes | `artifacts/eval/b4_summary.json` | `run` (write), `summary_lines` (read) |
| writes | `outputs/thesis/results/b4_kg_stats.md`, `b4_factor_tests.csv` | `write` |
| rewrites | `outputs/thesis/results/s4_kg_impact.md`, `outputs/thesis/results/kg.md` | `run` |

**Constants and config used.** `FDR` 0.05, `JACCARD` 0.9, `LINK_DAYS` 3, `TOP_SHARE` 0.05 (line 34, not in config).
From kg_impact: `MIN_SUPPORT` 20 (also typed as "tested (>= 20 devices)" in the table header, line 256). Config:
`C.SYMPTOM_PCT`, `C.MIN_PATTERN_SUPPORT`, `C.KG_METHOD`, `C.PATTERN_SCORING`, `C.KG_K` - all overridden by the tuned
`kg` block of tuned_params.json (config.py lines 179-183), so the why-chain check **does** use the tuned KG setting
(unlike S4, see Part 5). Hard-coded dates: selection end 2026-08-31 (line 171) and ticket-label cut-off 2026-09-04
(line 184). Hard-coded reading text: "Shared factors are real and stable markers of risk" (line 313), "within-model
ROC-AUC near 0.52" (line 316), "the KG does not beat ... / does beat it for the fix" (lines 326-329, fixed wording
whatever the numbers).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `bh(p)` (38-47) | Benjamini-Hochberg q-values: sort, p x n / rank, running minimum from the top, cap at 1, back to the input order. | p array -> q array | none | `screen` |
| `binom_p(k, n, p0)` (50-52) | One-sided binomial P(X >= k). | -> p array | none | `screen` |
| `mantel_haenszel(tab)` (55-74) | Per factor over hardware-model strata (rows with n > 1): MH odds ratio sum(ad/n) / sum(bc/n), Robins-Breslow-Greenland variance of log OR, 95% CI, and a one-sided continuity-corrected CMH test (a - E - 0.5) / sqrt(V). p = 1 when V = 0. | 2x2 rows -> DataFrame (mh_or, mh_lo, mh_hi, mh_p) | none | `screen` |
| `ci_str(v, lo, hi, f)` (77-78) | "v (lo-hi)" or "-" if v is not finite. | | none | many |
| `screen(log)` (82-143) | S4 population (W35+W36 = set a, W37 = set b). Factor stats per set; factors with >= 20 devices get a binomial p vs base rate a and BH q; a second BH over all factors (`q_all_factors`). Adds W37 counts, lift and Wilson bound. Old S4 rule = Wilson lower bound > base rate. Survivors (q <= 5%) get a W37 binomial p and BH over the survivors seen on W37. Bundles: sparse factor x device matrix on set a, pairwise Jaccard, connected components at >= 0.9. MH by hardware model for every tested factor, BH over them. | -> dict | log | `run`; KI.edges, KI.factor_stats |
| `bundle_table(s, base_a, base_b)` (146-160) | One row per bundle: the factor with the smallest q (ties: more devices); lift with Wilson CI on W35+W36 and W37; MH OR; factor text cut to 60 characters. | -> DataFrame sorted by q | none | `run` |
| `linked(log)` (164-204) | Merges S2 Critical-split PCA log scores with B1 Isolation Forest (W38-W41 dropped). Top-5% thresholds from days <= 31 Aug. Per device, flag "in the last 3 calendar days" with `rolling("3D").max()`. Groups: both / log only / metric only / neither. For the Critical label (S2 test days 1-10 Sep) and ticket label (test days <= 4 Sep, known problems removed): rate with Wilson CI, risk ratio vs neither, linked vs single, linked vs log only. | -> (dict, thr_log, thr_met) | log | `run`; KI.risk_ratio |
| `why_chain_accuracy(log)` (208-248) | Training set without feedback; dev = W35+W36, test = W37 (`week_split`). Quantiles from clean dev rows; patterns mined on dev; `G.Explainer` with the config KG setting. Majority issue / fix = most common among dev device-health tickets (fix: known resolutions only). For each W37 device-health ticket: KG answer right? vs majority right? Exact McNemar; Wilson CIs. Unknown counts as wrong. | -> (DataFrame, dev_weeks, test_week) | log | `run`; G.mine_patterns, EV.mcnemar_test |
| `write(sc, bt, lk, thr_log, thr_met, wc, dev_weeks, test_week)` (252-331) | Family table (tested, S4 rule, BH survivors, seen / lift > 1 / replicate on W37, MH-significant), bundle table (top 25), linked-anomaly tables, why-chain table, reading lines. | | writes md + csv | `run` |
| `summary_lines()` (334-345) | Short B4 paragraph from `b4_summary.json`; empty list if the file is missing. | -> list | file read | kg_impact, kg_eval, `run` |
| `B4_HEAD` (348) | Section heading used to replace the section in other reports. | | | |
| `run(log)` (351-371) | Runs 1-5, writes the report and summary json, then cuts each of `s4_kg_impact.md` and `kg.md` at `B4_HEAD` (or appends) and writes the summary section. | | writes 5 files | `__main__` (374-375) |

**BH and Mantel-Haenszel** (verbatim, orion_ew/kg_stats.py:bh lines 38-47 and :mantel_haenszel lines 61-74):

```python
def bh(p):
    """Benjamini-Hochberg adjusted p-values (q-values)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    q = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out
...
    t["R"], t["S"] = t["a"] * t["d"] / n, t["b"] * t["c"] / n
    t["P"], t["Q"] = (t["a"] + t["d"]) / n, (t["b"] + t["c"]) / n
    t["E"] = (t["a"] + t["b"]) * (t["a"] + t["c"]) / n
    t["V"] = (t["a"] + t["b"]) * (t["c"] + t["d"]) * (t["a"] + t["c"]) * (t["b"] + t["d"]) / (n * n * (n - 1))
    t["PR"], t["PS_QR"], t["QS"] = t["P"] * t["R"], t["P"] * t["S"] + t["Q"] * t["R"], t["Q"] * t["S"]
    g = t.groupby("key")[["a", "E", "V", "R", "S", "PR", "PS_QR", "QS"]].sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        orr = g["R"] / g["S"]
        var = g["PR"] / (2 * g["R"] ** 2) + g["PS_QR"] / (2 * g["R"] * g["S"]) + g["QS"] / (2 * g["S"] ** 2)
        se = np.sqrt(var)
        z = (g["a"] - g["E"] - 0.5) / np.sqrt(g["V"])
    return pd.DataFrame({"mh_or": orr, "mh_lo": orr * np.exp(-1.96 * se), "mh_hi": orr * np.exp(1.96 * se),
                         "mh_p": np.where(g["V"] > 0, stats.norm.sf(z), 1.0)}, index=g.index)
```

**Bundles (Jaccard)** (verbatim, :screen lines 111-123):

```python
    # bundles among survivors (W35+W36 device sets)
    ea = e[a[e["row"].to_numpy()] & e["key"].isin(set(s["key"]))]
    ids = {k: i for i, k in enumerate(s["key"])}
    X = sparse.csr_matrix((np.ones(len(ea)), ([ids[k] for k in ea["key"]], ea["row"].to_numpy())),
                          shape=(len(s), len(rows)))
    X.data[:] = 1
    inter = (X @ X.T).tocoo()
    size = np.asarray(X.sum(1)).ravel()
    jac = inter.data / (size[inter.row] + size[inter.col] - inter.data)
    keep = jac >= JACCARD
    adj = sparse.coo_matrix((np.ones(keep.sum()), (inter.row[keep], inter.col[keep])), shape=(len(s), len(s)))
    n_b, lab = connected_components(adj, directed=False)
    s["bundle"] = lab
```

Bundles are connected components, so a chain A~B~C with A and C below 0.9 still forms one bundle.

**Linked-anomaly groups** (verbatim, :linked lines 171-180):

```python
    sel = m["d"] <= pd.Timestamp("2026-08-31")
    thr_log = np.percentile(m.loc[sel, "pca"], 100 * (1 - TOP_SHARE))
    thr_met = np.percentile(m.loc[sel, "iforest"], 100 * (1 - TOP_SHARE))
    m["log_flag"], m["met_flag"] = (m["pca"] >= thr_log).astype(int), (m["iforest"] >= thr_met).astype(int)
    # flagged at least once in the last LINK_DAYS days (calendar days, per device)
    for c in ("log_flag", "met_flag"):
        m[c + "_3d"] = (m.set_index("d").groupby("host")[c].rolling(f"{LINK_DAYS}D").max()
                        .reset_index(level=0, drop=True).to_numpy())
    m["group"] = np.select([(m["log_flag_3d"] == 1) & (m["met_flag_3d"] == 1), m["log_flag_3d"] == 1,
                            m["met_flag_3d"] == 1], ["both (linked)", "log only", "metric only"], "neither")
```

**Why-chain McNemar** (verbatim, :why_chain_accuracy lines 230-237):

```python
    kg_issue = np.array([x["likely_issue"] for x in expl]) == issue
    kg_fix = np.array([x["likely_fix"] for x in expl]) == res
    fx = ~pd.Series(res).isin(G.UNKNOWN).to_numpy()
    out = []
    for name, kg, base, mask, maj in (("Likely issue type", kg_issue, issue == maj_issue, np.ones(len(idx), bool),
                                       maj_issue),
                                      ("Usual fix", kg_fix, res == maj_fix, fx, maj_fix)):
        mc = EV.mcnemar_test(kg[mask], base[mask])
```

**Results (copied from `artifacts/eval/b4_summary.json` and `outputs/thesis/results/b4_kg_stats.md` lines 93-97).**
Tested 5,921; S4 rule 1,006; BH survivors 518; bundles 305; replicate on W37 at BH 5% 357; MH-significant 17.
Critical event: linked 0.267 (0.236-0.302), log only 0.197 (0.188-0.206), metric only 0.062 (0.057-0.068), neither
0.079 (0.078-0.081); linked vs log only RR 1.36 (1.19-1.55). Ticket: linked 0.016 (0.006-0.040) vs neither 0.027
(0.025-0.028). Why-chains: issue 0.512 (0.459-0.565) vs 'Hardware Fault' 0.548 (0.494-0.600), p = 0.00049; fix
0.387 (0.300-0.482) vs 0.198 (0.133-0.284), p = 0.0029.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/kg_stats.py:311-313 | Reading says "BH keeps 518 of the 1,006 factors the S4 rule implicated", but `len(s)` counts **all** BH survivors among the 5,921 tested; it is not computed as a subset of the 1,006 (`old & surv` is never counted). L32 repeats the wording. |
| 2 | Medium | :326-329 | Fixed text "the KG does not beat ... / does beat it for the fix" is printed whatever the numbers; it is softer than the result (KG significantly **worse** for issue, p = 0.00049). Tracker line 280 says kg.md now points to B4, but this md line was not changed. |
| 3 | Medium | :364-370 | `run` rewrites `s4_kg_impact.md` and `kg.md` (other modules' outputs). If those reports are regenerated before B4 reruns they get the old `b4_summary.json` section; ordering dependency is implicit. |
| 4 | Low | :123 | Bundles are connected components: chaining can merge factors whose own Jaccard is far below 0.9. |
| 5 | Low | :176-178 | `groupby("host").rolling(...)` output is aligned by `.to_numpy()` assuming the groupby order equals the earlier `sort_values(["host", "d"])`; true for sorted string hosts, but silent if not. |
| 6 | Low | :171, 184 | Dates 2026-08-31 and 2026-09-04 hard-coded; must match B1 `CRIT_SELECT` and S2 `SPLITS` by hand. |
| 7 | Low | :256, 316 | Header "tested (>= 20 devices)" and "ROC-AUC near 0.52" are typed text; go stale if `KI.MIN_SUPPORT` or S4 change. |
| 8 | Low | :371 | `RESULTS.relative_to(C.ROOT)` raises `ValueError` under an `ORION_HOME` outside the repo (after all files are written). |
| 9 | Low | :224-225 | Majority issue / fix: `value_counts().idxmax()` - ties broken by count order (not stable by name). |
| 10 | Low | :208-248 | Why-chain quantiles and patterns use dev rows only (no leak), but `C.FEATURE_COLS` symptoms on W37 use the dev quantiles - correct; no seed needed (deterministic mining). |

**Could not verify:**

- Which artifact files `kg_examples.population` and `kg_impact.edges` read (outside this file; Part 5 covers them).
- Whether all 518 BH survivors are inside the 1,006 S4-rule factors (would need a join on `b4_factor_tests.csv`).
- That `EV.mcnemar_test` is exact two-sided (Part 2 covers evaluation.py).

### orion_ew/vectordb.py

**Header.** 573 lines (read in full, lines 1-573), last modified 2026-10-11. S5 vector DB of ServiceNow tickets:
sentence embeddings (all-MiniLM-L6-v2) of title + start of description stored in a local Qdrant collection;
`similar()` product lookup; retrieval evaluation (embeddings vs TF-IDF vs random); grouping of near-duplicate
tickets by leader clustering; F8 threshold curve; B5 daily upsert (`upsert_new`) and link refresh.

Files it writes / maintains and their dates:

| File | Modified | Written by |
|---|---|---|
| `artifacts/ticket_embeddings.npy` | 2026-10-11 18:41 (514,250,624 bytes; shape (669597, 384), float16) | `build`, `upsert_new` |
| `artifacts/ticket_meta.parquet` | 2026-10-11 18:46 | `build`, `upsert_new`, `refresh_links` |
| `artifacts/ticket_links.parquet` | 2026-10-11 18:46 | `ticket_links` (cache) |
| `artifacts/qdrant/` (2.6 GB; `collection/tickets/storage.sqlite` 2026-10-11 18:54) | 18:54 | `index`, `upsert_new` |
| `outputs/thesis/results/grouping.md`, `grouping.csv` | 2026-10-09 21:20 | `run` / `write_md` |
| `outputs/thesis/results/vectordb_retrieval.csv` | 2026-10-09 21:19 | `run` |
| `outputs/labelling/group_check_50.csv` | 2026-10-09 21:20 | `export_groups` |
| `outputs/thesis/results/grouping_threshold.md`, `.csv` | 2026-10-11 16:50 | `threshold_curve` |

Stale: grouping.md / vectordb_retrieval.csv (9 Oct) describe a 291,885-ticket index (grouping.md line 3); the index
now holds 669,597 embeddings (W35-W41 after the B5 upsert). grouping_threshold.md (16:50) was written before the
18:41 upsert, so its "latest week" is partial W40.

**Where it fits.** S5 (THESIS_STATUS.md line 313), F8 (line 328), B5 (line 321, upsert), L28 (line 133), P6 (line
222), pipeline step `vectordb`. Callers (grep): run_pipeline.py lines 46-51 (`vectordb.upsert_new()` after
`predict`, before `triage`); scripts/freeze_results.py lines 64-65 (steps `s5_vectordb` = `run`, `s5_threshold` =
`--threshold-curve`); orion_ew/duplicates.py and orion_ew/api.py (see their sections) use `EMB`, `META`,
`truth_pairs`, `score_groups` etc. Calls: sentence-transformers, qdrant-client, sklearn TF-IDF,
orion_ew/retrieval_eval.py:per_query, orion_ew/evaluation.py (`wilson_ci`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `data/monthly_pull/snow_incidents_week_*.jsonl` (`C.MONTHLY`) | `ticket_links` |
| reads | `artifacts/incidents.parquet` (`C.INCIDENTS`) | `build`, `upsert_new`, `retrieval`, `export_groups`, `threshold_curve` |
| reads / writes | `artifacts/ticket_links.parquet` | `ticket_links` |
| reads / writes | `artifacts/ticket_embeddings.npy`, `artifacts/ticket_meta.parquet` | `build`, `upsert_new`, `refresh_links`, `threshold_curve` |
| reads / writes | `artifacts/qdrant/` collection `tickets` | `index`, `upsert_new`, `similar`, `qdrant_check` |
| writes | `outputs/thesis/results/vectordb_retrieval.csv`, `grouping.csv`, `grouping.md` | `run`, `write_md` |
| writes | `outputs/labelling/group_check_50.csv` | `export_groups` |
| writes | `outputs/thesis/results/grouping_threshold.csv`, `grouping_threshold.md` | `threshold_curve`, `write_threshold_md` |

**Constants and config used** (lines 27-35, 466-467; none in config.py): `MODEL` all-MiniLM-L6-v2, `COLLECTION`
"tickets", `UNKNOWN` "Unresolved / other", `KS` (1, 3, 5) (never used in this file), `TOP` 5, `N_QUERIES` 5000,
`N_BOOT` 2000, `SELECTION_WEEKS` W35/W36, `TEST_WEEK` W37, `WINDOW_DAYS` 3, `THRESHOLDS` 0.80-0.95, `DESC_CHARS` 300,
`SWEEP` 0.60-0.975, `CHOSEN` 0.80 (typed, not read from grouping.md), TF-IDF `min_df` 2 / `max_features` 200,000 /
1-2 grams, embedding batch 256, upsert batch 50,000, Qdrant upload batch 2,048, leader chunk 256, query batch 500,
open-ticket sentinel `fixed_ts` 4e9, Qdrant check n = 30, hand-check n = 50. Config: `C.RANDOM_STATE` (42),
`C.ACTIVE_STATES` (open states), paths.

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `ticket_links()` (39-53) | number -> parent_incident, problem_id from the raw weekly SNOW pulls (ingest drops these fields). Uses the cache unless a raw file is newer; last record per number wins. | -> DataFrame | writes `ticket_links.parquet` | `build`, `_meta_rows`, `refresh_links` |
| `ticket_text(df)` (56-57) | Embedding text = title + ". " + first 300 characters of the description, stripped. | -> Series | none | `build`, `upsert_new`, `retrieval`, duplicates |
| `embed(texts, log)` (60-65) | Loads the sentence model on CPU (sets `HF_HUB_OFFLINE=1` if unset), encodes in batches of 256, unit-normalised, stored as float16. | -> ndarray | env var set; model load | `build`, `upsert_new` |
| `build(log, refresh)` (68-83) | If the cache is missing (or `refresh`): metadata (number, opened, category, assignment group, host, resolution, fixed = resolved or closed, links, ISO week) and embeddings of all tickets; then loads both (float32) and calls `index`. | -> (emb, meta) | writes npy + parquet; Qdrant | `run`, `upsert_new` |
| `_ts(s)` (86-87) | Datetime -> epoch seconds (float), NaT -> inf. | | none | payload code, `qdrant_check` |
| `_meta_rows(inc)` (90-96) | Same metadata as inside `build` (duplicated code) for new tickets. | | reads links | `upsert_new` |
| `refresh_links(log)` (99-111) | For tickets with ISO week > W37 only, re-maps parent / problem from the current link cache; W35-W37 keep the links S5 / F8 were scored with. | | rewrites `ticket_meta.parquet` | `upsert_new` |
| `upsert_new(log, batch)` (114-171) | Daily step. (1) Indexed tickets that had no fixed time: refresh fixed time and resolution from incidents; mark those now fixed. (2) Embed tickets not in the metadata, append to the npy and metadata, save both, refresh links. (3) Open Qdrant; refuse if it has more points than metadata; `set_payload` for changed points; upload points with ids >= current count from the saved files. Builds from scratch if the cache is missing. | | rewrites npy (whole file), parquet, Qdrant | run_pipeline step `vectordb` |
| `index(emb, meta, log)` (174-193) | If the collection exists with exactly `len(meta)` points: nothing. Otherwise **deletes** it and re-creates it (cosine), uploads all points with payload (number, opened_ts, fixed_ts or 4e9, category, assignment group, host, root cause). | | Qdrant rebuild | `build` |
| `similar(vector, before_ts, k, category, known_cause, client)` (196-209) | Product lookup: top-k by cosine among points with `fixed_ts < before_ts`, optional same category, optional exclusion of unknown / empty root cause. Opens and closes its own client when none is passed. | -> list of (id, score, payload) | Qdrant read | `qdrant_check`; product callers not found by grep in this repo besides this file |
| `topk(sim, eligible)` (213-218) | Masks ineligible candidates with -inf, takes top 5 by argpartition, stable sort, returns indices and a "finite" flag. | | none | `retrieval` |
| `retrieval(emb, meta, week, log, n_boot, check)` (221-274) | Queries = 5,000 random tickets of `week` with a known cause (seeded). Candidates = known-cause tickets fixed before the latest query open time; per query only those fixed before that query opened. Methods: embeddings, embeddings + same category, TF-IDF (fitted on candidate texts), random, random same category. Relevant = same cause. Per-query metrics (`per_query`), bootstrap CIs, chance precision (first 500 queries), paired bootstrap of embeddings minus TF-IDF. | -> (table, per-query dict, info) | `default_rng(42)` shared by sampling, baselines and bootstraps | `run` |
| `qdrant_check(emb, meta, q, mem, idx_emb, n)` (277-289) | Replays 30 queries through `similar(known_cause=True)` and compares top-5 numbers and scores with the matrix search. | -> dict | Qdrant read | `retrieval` |
| `leader_groups(emb, opened, threshold, window_days, batch)` (293-322) | Time-ordered leader clustering in chunks of 256: each ticket joins the most similar live leader (opened within 3 days) if cosine >= threshold; otherwise it is compared with leaders created earlier in the same chunk; else it becomes a leader. | -> group id per ticket (= leader position) | none | `grouping`, `threshold_curve`, duplicates |
| `truth_pairs(meta, idx, window_days)` (325-343) | Ground truth: per parent incident (incl. the parent if in `idx`) and per problem id, consecutive tickets in time opened within 3 days. | -> set of position pairs | none | `grouping`, `threshold_curve`, duplicates |
| `score_groups(gid, pairs, cause)` (346-358) | Share grouped, groups of 2+, largest group, truth-pair recall, cause purity (same-cause pairs / all pairs in groups of 2+, known causes only), chance purity (sum of squared cause shares). | -> dict | none | `grouping`, `threshold_curve`, duplicates |
| `grouping(emb, meta, log)` (361-381) | For W35, W36 and every week >= W37 in the metadata: truth pairs, groups at each of 4 thresholds, scores. Picks the threshold with the best F1 of mean recall and purity on W35+W36. | -> (table, selection table, best, gids) | log | `run` |
| `export_groups(meta, gids, best, n)` (384-395) | 50 random multi-ticket W37 groups at the chosen threshold with number, opened, category, assignment group, title; blank `same_issue_as_group` column. | -> count | writes `group_check_50.csv`; seed 42 | `run` |
| `run(log, n_boot)` (398-411) | build -> retrieval on W36 (selection) and W37 (with Qdrant check) -> grouping -> export -> report. | | writes results | freeze_results `s5_vectordb`, `__main__` |
| `write_md(...)` (414-462) | grouping.md: index note, retrieval tables, paired difference, decision rule (embeddings adopted only if the CI lower bounds of both MRR and P@3 differences are > 0 on W36), grouping tables. | | writes md | `run` |
| `_purity_ci(gid, cause, n_boot, rng)` (470-483) | Bootstrap over groups (resampling groups) of pair purity. | -> (lo, hi) | uses passed rng | `threshold_curve` |
| `threshold_curve(log, n_boot)` (486-528) | F8 sweep over 9 thresholds on W35, W36, W37 and the latest embedded week: recall with Wilson CI, purity with bootstrap CI, size-preserving random baseline (`rng.permutation(gid)`), share of currently open tickets that are in a group of 2+. | -> DataFrame | writes csv + md; `default_rng(42)` | freeze_results `s5_threshold`, `__main__ --threshold-curve` |
| `write_threshold_md(tab)` (531-569) | Selection-week mean table with F1 and the chosen marker, then one table per week. | | writes md | `threshold_curve` |
| `__main__` (572-573) | `--threshold-curve` -> `threshold_curve()`, else `run()`. | | | CLI |

**Embedding text** (verbatim, orion_ew/vectordb.py:ticket_text lines 56-57):

```python
def ticket_text(df):
    return (df["short_description"].fillna("") + ". " + df["description"].fillna("").str[:DESC_CHARS]).str.strip()
```

**Qdrant payload and the `similar()` filter - only tickets fixed before the query** (verbatim, :index lines 185-190
and :similar lines 196-209):

```python
    opened, fixed = _ts(meta["opened_at"]), _ts(meta["fixed_at"])
    payload = [{"number": n, "opened_ts": float(o), "fixed_ts": float(f) if np.isfinite(f) else 4e9,
                "category": c or "", "assignment_group": g or "", "host": h or "", "root_cause": r or ""}
               for n, o, f, c, g, h, r in zip(meta["number"], opened, fixed, meta["category"].fillna(""),
                                              meta["assignment_group"].fillna(""), meta["host"].fillna(""),
                                              meta["resolution"].fillna(""))]
...
def similar(vector, before_ts, k=TOP, category=None, known_cause=False, client=None):
    """Product lookup: k most similar tickets fixed before `before_ts` (epoch s), optionally in the same category."""
    from qdrant_client import QdrantClient, models
    own = client is None
    client = client or QdrantClient(path=str(QDIR))
    must = [models.FieldCondition(key="fixed_ts", range=models.Range(lt=float(before_ts)))]
    if category:
        must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
    must_not = [models.FieldCondition(key="root_cause", match=models.MatchAny(any=[UNKNOWN, ""]))] if known_cause else []
    hits = client.query_points(COLLECTION, query=np.asarray(vector, dtype="float32"), limit=k,
                               query_filter=models.Filter(must=must, must_not=must_not)).points
    if own:
        client.close()
    return [(h.id, h.score, h.payload) for h in hits]
```

Open tickets get `fixed_ts` 4e9 (year 2096), so they never pass the filter.

**Leader clustering** (verbatim, :leader_groups lines 293-322):

```python
def leader_groups(emb, opened, threshold, window_days=WINDOW_DAYS, batch=256):
    """Group ids for tickets in time order: join the best leader opened within the window if cosine >= threshold."""
    order = np.argsort(opened, kind="stable")
    gid = np.full(len(order), -1)
    leaders, leader_t = [], []
    win = np.timedelta64(window_days, "D")
    for a in range(0, len(order), batch):
        chunk = order[a:a + batch]
        if leaders:
            lt = np.array(leader_t)
            live = np.flatnonzero(lt >= opened[chunk[0]] - win)
            if len(live):
                sims = emb[chunk] @ emb[np.array(leaders)[live]].T
                sims[(lt[live][None, :] < opened[chunk][:, None] - win)] = -1
                best = sims.argmax(1)
                hit = sims[np.arange(len(chunk)), best] >= threshold
                gid[chunk[hit]] = gid[np.array(leaders)[live][best[hit]]]
        new = []   # a chunk spans minutes, so leaders started inside it are always within the window
        for i in chunk[gid[chunk] < 0]:
            if new:
                s = emb[new] @ emb[i]
                j = int(s.argmax())
                if s[j] >= threshold:
                    gid[i] = gid[new[j]]
                    continue
            gid[i] = i
            new.append(i)
        leaders += new
        leader_t += [opened[i] for i in new]
    return gid
```

**Truth pairs and purity** (verbatim, :truth_pairs lines 333-343 and :score_groups lines 346-354):

```python
    for key in ("parent_incident", "problem_id"):
        groups = defaultdict(set)
        for i, v in enumerate(m[key]):
            if v:
                groups[v].add(i)
                if key == "parent_incident" and v in pos:
                    groups[v].add(pos[v])
        for g in groups.values():   # consecutive pairs in time: linear in group size
            g = sorted(g, key=lambda i: t[i])
            pairs.update((a, b) for a, b in zip(g, g[1:]) if t[b] - t[a] <= win)
    return pairs


def score_groups(gid, pairs, cause):
    found = sum(gid[a] == gid[b] for a, b in pairs)
    sizes = pd.Series(gid).value_counts()
    grouped = sizes[sizes > 1]
    d = pd.DataFrame({"g": gid, "c": cause})
    d = d[d["g"].isin(grouped.index) & (d["c"] != UNKNOWN)]
    same = d.groupby(["g", "c"]).size().pipe(lambda n: n * (n - 1) / 2).sum()
    total = d.groupby("g").size().pipe(lambda n: n * (n - 1) / 2).sum()
```

**Upsert crash-safety** (verbatim, :upsert_new lines 137-151):

```python
    # 2. embed new tickets, save embeddings + metadata
    if len(new):
        log(f"  embedding {len(new):,} new tickets (index has {len(meta):,})")
        e = np.vstack([embed(ticket_text(new.iloc[a:a + batch]), log) for a in range(0, len(new), batch)])
        np.save(EMB, np.vstack([np.load(EMB), e]).astype("float16"))
        meta = pd.concat([meta, _meta_rows(new)], ignore_index=True)
    meta.to_parquet(META, index=False)
    refresh_links(log)
    meta = pd.read_parquet(META)
    # 3. sync Qdrant from the saved files
    client = QdrantClient(path=str(QDIR))
    n0 = client.count(COLLECTION).count
    if n0 > len(meta):
        client.close()
        raise RuntimeError(f"Qdrant has {n0:,} points but the metadata only {len(meta):,}; not touching the index")
```

**refresh_links keeps W35-W37 unchanged** (verbatim, :refresh_links lines 99-108):

```python
def refresh_links(log=print):
    """Fill parent_incident / problem_id from the current SNOW pulls for tickets after the locked week. W35-W37 keep
    the links they were evaluated with (S5, F8), so those results do not move."""
    meta = pd.read_parquet(META)
    links = ticket_links().set_index("number")
    late = (meta["week"] > TEST_WEEK).to_numpy()
    for col in ("parent_incident", "problem_id"):
        new = meta.loc[late, "number"].map(links[col]).fillna("").astype(str).to_numpy()
        meta.loc[late, col] = new
    meta.to_parquet(META, index=False)
```

**Results (copied).** grouping.md: W36 (selection) 5,000 queries of 42,049, 61,146 candidates, chance precision
0.239; W37 5,000 of 29,671, 96,895 candidates, chance 0.256; decision "the product keeps TF-IDF" (lines 9, 21, 33).
grouping_threshold.md at 0.80: W37 recall 0.403 (0.389-0.418), purity 0.935 (0.893-0.963), random purity 0.248,
largest group 1,321, open share grouped 0.783 (line 63).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/vectordb.py:141-143, 158-168 | Crash between `np.save(EMB)` and `meta.to_parquet(META)` leaves more embeddings than metadata rows. The next run re-embeds the same "new" tickets and appends them again; Qdrant sync then takes vectors by metadata position (`emb[a:a + len(m)]`). Nothing checks `len(EMB) == len(META)`, so vectors can silently belong to the wrong ticket. The docstring calls the step "crash-safe". |
| 2 | Medium | :141 | The 514 MB npy is rewritten in place (load all + vstack + save) every day with new tickets; not atomic (no temp file + rename); a crash mid-write corrupts the only copy. Memory peak about 2x the file. |
| 3 | Medium | :176-182 | `index` deletes and rebuilds the whole collection whenever the point count differs from the metadata. `run()` (freeze step `s5_vectordb`) goes through `build` -> `index`, so after an interrupted upsert sync S5 would silently rebuild 669,597 points instead of resuming. |
| 4 | Medium | :364, results dated 9 Oct | Stale results: grouping.md / vectordb_retrieval.csv were made on 291,885 tickets. A freeze rerun now groups W35-W41 (all weeks >= W37 in metadata) and reports 669,597 points; W37 numbers can move by the 7 late tickets (tracker line 285). |
| 5 | Low | :545 | grouping_threshold.md text hard-codes "(partial W40)" while `threshold_curve` picks the latest embedded week (now W41). `CHOSEN` 0.80 (467) is typed, not read from grouping.md. |
| 6 | Low | :310 | "A chunk spans minutes" assumption: within a 256-ticket chunk new leaders are not checked against the 3-day window. False for sparse data (synthetic demo, quiet periods). |
| 7 | Low | :350-358 | Purity is pair-weighted: the largest group (1,321 tickets on W37 = about 870k pairs) dominates; truth pairs are consecutive pairs only, so recall is on chains, not all linked pairs. |
| 8 | Low | :227, 240-246 | One `default_rng(42)` drives query sampling, both random baselines and every bootstrap: CIs depend on method order. `chance_precision` uses the first 500 queries only (265). |
| 9 | Low | :240-242, 234-235 | `emb[mem]` (up to 96,895 x 384) is re-copied for every 500-query batch of both embedding methods; the full incident text table is loaded per `retrieval` call. |
| 10 | Low | :32, 68-83 vs 90-96, 160-166 vs 185-190 | Dead constant `KS`; metadata building and payload building are duplicated (build vs `_meta_rows`, index vs upsert). |
| 11 | Low | :192, 411, 527 | `relative_to(C.ROOT)` raises under an `ORION_HOME` outside the repo; line 192 is on the pipeline path (fresh install -> `build` -> `index`). The repo `demo/` folder is under the root, so the shipped demo is not affected. |
| 12 | Low | :384-395, 185-190 | Privacy: `group_check_50.csv` holds ticket numbers and raw titles (may contain names); the Qdrant payload stores device names and ticket numbers (local disk). |
| 13 | Low | :127-136 | Root cause is refreshed only for tickets that had no fixed time; later edits to an already-fixed ticket's resolution never reach the index. |
| 14 | Low | :232-238 | Method named "Embeddings (Qdrant)" is a matrix search; equivalence rests on the 30-query replay. |

**Could not verify:**

- That Qdrant now holds exactly 669,597 points (the local store was not opened: lock + 2.6 GB).
- Whether local-mode Qdrant (`QdrantClient(path=...)`) blocks a second process (dashboard / API) while the pipeline
  upserts; `similar()` opens its own client per call.
- `retrieval_eval.per_query` metric definitions (Part 4).

### orion_ew/duplicates.py

**Header.** 243 lines (read in full, lines 1-243), last modified 2026-10-11. B5 duplicate ticket groups: S5
leader clustering restricted to the same assignment group and CI class (`u_ci_class_name`), with templated tickets
(same normalised title more than 20 times on one day) left out. Evaluation on W35-W41; `open_groups()` is the
product function used by triage (column "Group") and, through the triage file, by the dashboard Groups page and the
API.

Files it writes and their dates:

| File | Modified | Written by |
|---|---|---|
| `outputs/thesis/results/grouping_duplicates.csv` | 2026-10-11 18:47 | `run` |
| `outputs/thesis/results/grouping_duplicates.md` | 2026-10-11 18:48 | `write_md` (via `run` or `--report-only`) |
| `artifacts/eval/b5_threshold.json` (`CHOICE`) | 2026-10-11 18:47 | `run`; content: threshold 0.8, template_n 20, window_days 3, chosen_on W35, W36 |

The md (18:48) is a minute newer than the csv: consistent with a `--report-only` rewrite after `run`.

**Where it fits.** B5 (THESIS_STATUS.md line 321), L34 (line 138), update log line 190. Callers (grep):
orion_ew/triage.py lines 102-106 (`open_groups(q["number"])`, merged left, missing -> own number / size 1) - so the
pipeline step `triage` depends on it. dashboard/views/groups.py, dashboard/views/triage_queue.py and orion_ew/api.py
(lines 172-176) only read the `dup_group` / `dup_group_size` columns from the triage output; dashboard/common.py
lines 188-189 fill them for older triage files. Run by hand (`python3 -m orion_ew.duplicates [--report-only]`); not
in freeze_results or regenerate_results. Calls: orion_ew/vectordb.py (`EMB`, `META`, `leader_groups`, `truth_pairs`,
`score_groups`, `_purity_ci`, `UNKNOWN`, `CHOSEN`, `SELECTION_WEEKS`, `TEST_WEEK`, `WINDOW_DAYS`),
orion_ew/evaluation.py (`wilson_ci`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/ticket_embeddings.npy` (whole file, as float32), `artifacts/ticket_meta.parquet` | `load` |
| reads | `artifacts/incidents.parquet` (number, `u_ci_class_name`, short_description, state) | `load` |
| reads | `artifacts/eval/b5_threshold.json` | `open_groups` |
| reads | `outputs/thesis/results/grouping_duplicates.csv` | `__main__ --report-only` |
| writes | `outputs/thesis/results/grouping_duplicates.csv`, `.md`, `artifacts/eval/b5_threshold.json` | `run`, `write_md` |

**Constants and config used** (lines 26-31): `THRESHOLDS` 0.80-0.95, `TEMPLATE_N` 20, `DEFAULT_T` **0.85** (used
when `b5_threshold.json` is missing; the chosen value is 0.80), `N_BOOT` 1000. From vectordb: `CHOSEN` 0.80 (S5
baselines), `WINDOW_DAYS` 3, weeks. Config: `C.ACTIVE_STATES`, `C.RANDOM_STATE` (42). Typed report text: "filled for
99.9% of tickets" (line 177), "/ 7" days per week (line 194), "about 78% of tickets" (line 208).

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `load()` (34-42) | Loads all embeddings (float16 file -> float32, about 1 GB in memory) and the metadata; adds CI class, title, `is_open` (current state in `ACTIVE_STATES`) and the templated flag from the incident table (last row per number). | -> (emb, meta) | file reads | `run`, `open_groups` |
| `norm_title(s)` (45-46) | Lower case, digits -> "#", collapse spaces, strip. | | none | `templated` |
| `templated(meta, n)` (49-52) | Ticket is templated if its normalised title appears more than `n` times on its opening day (non-empty titles only). Computed over all indexed tickets. | -> bool array | none | `load` |
| `constrained_groups(emb, meta, threshold)` (55-64) | Splits rows by "assignment group|CI class" and runs `VD.leader_groups` inside each part; group id = row position of the leader. | -> int array | none | `run`, `open_groups` |
| `link_precision(gid, meta, n_boot, rng)` (67-88) | Pair precision vs SNOW links: a within-group pair counts if both share a parent cluster (a parent ticket gets its own number as cluster) or a problem id; union by inclusion-exclusion; bootstrap over groups. | -> (value, lo, hi) | uses rng | `evaluate` |
| `evaluate(gid, meta, pairs, n_boot, rng)` (91-111) | `VD.score_groups` + Wilson CI for recall, purity CI, link precision, group size median / p95 / max, "merged triage steps" = sum(size - 1), size-preserving random baseline, share of open tickets in a group of 2+. | -> dict | uses rng | `run` |
| `run(log, n_boot)` (114-154) | For W35, W36, W37 and every later week: S5 text-only on all tickets (t = 0.80), text-only without templated, and B5 at each of 4 thresholds. Threshold = best F1 of mean recall and purity over W35+W36 (B5 rows). Saves csv, choice json, md. | -> DataFrame | writes 3 files; `default_rng(42)` shared | `__main__` |
| `write_md(tab, sel, best)` (157-211) | Method note, selection table, results (S5 baselines + B5 at the chosen threshold), templated counts, reading lines; two lines are inserted by list position. | | writes md | `run`, `__main__` |
| `open_groups(numbers)` (215-231) | Product: threshold from `b5_threshold.json` (else 0.85); open tickets (or the given numbers) that are in the metadata; non-templated ones grouped with `constrained_groups`; `dup_group` = leader's ticket number; templated tickets get a group of 1. Empty frame if the embedding cache is missing. | -> DataFrame (number, dup_group, dup_group_size, templated) | loads 1 GB embeddings per call | orion_ew/triage.py |
| `__main__` (234-243) | `--report-only` re-derives the choice from the csv and rewrites the md; else `run()`. | | | CLI |

**Templated-ticket rule** (verbatim, orion_ew/duplicates.py:norm_title / templated lines 45-52):

```python
def norm_title(s):
    return s.str.lower().str.replace(r"\d+", "#", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()


def templated(meta, n=TEMPLATE_N):
    key = pd.DataFrame({"t": norm_title(meta["title"]), "d": pd.to_datetime(meta["opened_at"]).dt.normalize()})
    cnt = key.groupby(["d", "t"])["t"].transform("size")
    return ((cnt > n) & (key["t"] != "")).to_numpy()
```

**Constrained groups** (verbatim, :constrained_groups lines 55-64):

```python
def constrained_groups(emb, meta, threshold):
    """Leader grouping inside each (assignment group, CI class) partition. Returns group ids = row positions."""
    gid = np.arange(len(meta))
    opened = meta["opened_at"].to_numpy()
    part = (meta["assignment_group"].fillna("").astype(str) + "|" + meta["ci_class"]).to_numpy()
    for _, pos in pd.Series(np.arange(len(meta))).groupby(part):
        p = pos.to_numpy()
        if len(p) > 1:
            gid[p] = p[VD.leader_groups(emb[p], opened[p], threshold)]
    return gid
```

**Link precision** (verbatim, :link_precision lines 69-88):

```python
    num = meta["number"].to_numpy()
    par = meta["parent_incident"].fillna("").astype(str).to_numpy()
    parents = set(par[par != ""])
    par = np.where(par != "", par, np.where(np.isin(num, list(parents)), num, ""))
    prob = meta["problem_id"].fillna("").astype(str).to_numpy()
    d = pd.DataFrame({"g": gid, "par": par, "prob": prob})
    size = d["g"].map(d["g"].value_counts())
    d = d[(size > 1).to_numpy()]
    if d.empty:
        return np.nan, np.nan, np.nan
    pairs = lambda s: s * (s - 1) / 2   # noqa: E731
    tot = pairs(d.groupby("g").size())
    a = pairs(d[d["par"] != ""].groupby(["g", "par"]).size()).groupby(level=0).sum()
    b = pairs(d[d["prob"] != ""].groupby(["g", "prob"]).size()).groupby(level=0).sum()
    ab = pairs(d[(d["par"] != "") & (d["prob"] != "")].groupby(["g", "par", "prob"]).size()).groupby(level=0).sum()
    linked = (a.reindex(tot.index, fill_value=0) + b.reindex(tot.index, fill_value=0)
              - ab.reindex(tot.index, fill_value=0)).to_numpy()
    tot = tot.to_numpy()
    vals = [linked[i].sum() / tot[i].sum() for i in (rng.integers(0, len(tot), len(tot)) for _ in range(n_boot))]
    return linked.sum() / tot.sum(), *np.percentile(vals, [2.5, 97.5])
```

**Product function** (verbatim, :open_groups lines 220-231):

```python
    t = json.loads(CHOICE.read_text())["threshold"] if CHOICE.exists() else DEFAULT_T
    emb, meta = load()
    m = meta[meta["is_open"]] if numbers is None else meta[meta["number"].isin(set(numbers))]
    keep = m[~m["templated"]]
    pos = keep.index.to_numpy()
    g = constrained_groups(emb[pos], keep.reset_index(drop=True), t) if len(pos) else np.array([], int)
    leader = keep["number"].to_numpy()[g] if len(pos) else np.array([], object)
    out = pd.DataFrame({"number": keep["number"].to_numpy(), "dup_group": leader})
    out["dup_group_size"] = out["dup_group"].map(out["dup_group"].value_counts()).astype(int)
    tem = m.loc[m["templated"], ["number"]].assign(dup_group=lambda d: d["number"], dup_group_size=1)
    out = pd.concat([out.assign(templated=False), tem.assign(templated=True)], ignore_index=True)
    return out
```

**Results (copied from `outputs/thesis/results/grouping_duplicates.md` lines 56-60).** W37: templated removal
shrinks the largest group 1,321 -> 382; same team + CI class purity 0.913 -> 0.921, recall 0.372 -> 0.361; B5 groups
78.2%, largest 310, purity 0.921 vs random 0.218; merged triage steps 48,534 (6,933 per day). W38 77.7% / 0.919,
W39 77.9% / 0.898, W40 78.4% / 0.916, W41 76.5% / 0.909.

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/duplicates.py:30, 220 | `DEFAULT_T` = 0.85 but the chosen threshold is 0.80. On a fresh install / demo without `b5_threshold.json` the product silently groups at a different threshold than evaluated. |
| 2 | Medium | :221, 34-42 | `open_groups` calls `load()`: the whole 514 MB float16 file becomes about 1 GB float32 plus the full incident table and the templated flag over 669,597 titles, on every call (triage step; any future API / dashboard use). Only open tickets are needed. |
| 3 | Medium | :208-210, vectordb.py:384-395 | The report points to `outputs/labelling/group_check_50.csv` for the hand check, but that file (9 Oct) holds S5 **text-only** W37 groups at 0.80, not B5 constrained groups. The hand check would not measure B5 precision. |
| 4 | Low | :217 vs 222 | Docstring says tickets not yet embedded "get a group of 1"; the code drops them (only metadata tickets are returned). triage.py lines 105-106 fill the gap, so the product works, but other callers would lose rows. |
| 5 | Low | :59 | Tickets with empty assignment group and empty CI class all share the partition "|" and can be grouped together. |
| 6 | Low | :49-52 | Templated rule counts a title per day across all teams and all indexed tickets (not only the evaluated week slice). `TEMPLATE_N` 20 is hard-coded; it was not chosen on the selection weeks. |
| 7 | Low | :118 | One rng shared by all methods and weeks: CIs depend on loop order (seeded, deterministic). |
| 8 | Low | :177, 194, 208 | Typed report facts ("99.9%", "/ 7" days, "about 78%"); `/ 7` is wrong for a partial week (only W37 is printed today). |
| 9 | Low | :153 | `RESULTS.relative_to(C.ROOT)` raises under an `ORION_HOME` outside the repo (after files are written). |
| 10 | Low | :201-210 | `L.insert(L.index("## Reading") + 2 / + 5)` depends on list positions; editing the reading list moves the inserted lines. |

**Could not verify:**

- That `u_ci_class_name` is filled for 99.9% of tickets (typed in the report; not computed in code).
- Whether the dashboard Groups page or the API ever call `open_groups` directly (grep shows they read triage output
  only).

### orion_ew/text_eval.py

**Header.** 215 lines (read in full, lines 1-215), last modified 2026-10-11. B6 text classification evaluation:
macro / micro precision, recall, F1 with bootstrap CIs, per-class Wilson CIs and confusion matrices for (1) root cause
mode B on W37 (method chosen by tuning study 7) and (2) the T28 issue-type telemetry head on W37; plus a masked
sample of 30 misclassified root-cause tickets with heuristic tags.

Files it writes and their dates:

| File | Modified | Written by |
|---|---|---|
| `outputs/thesis/results/text_eval.md` | 2026-10-11 18:06 | `write` |
| `outputs/thesis/results/text_eval_errors.csv` | 2026-10-11 18:06 | `write` |

Inputs it depends on: `outputs/tuning/7_root_cause_results.json` (2026-10-10 13:47), `outputs/thesis/results/
issue_type.json` (2026-10-10 14:19) - both older than the run, no staleness check.

**Where it fits.** B6 (THESIS_STATUS.md line 322), update log line 193, tracker line 281 (masking fix). Callers
(grep): none (run by hand, `python3 -m orion_ew.text_eval`; not in the pipeline, freeze_results or regenerate).
Calls: orion_ew/memory.py:build_cases, orion_ew/labels.py:label_incidents, orion_ew/features.py:TelemetryStore,
orion_ew/tuning/root_cause.py (`method_scores`, `class_prior`), orion_ew/tuning/common.py:week_split,
orion_ew/ablation.py:selection_folds, orion_ew/issue_type.py (`CANDIDATES`, `matrix`, `build`),
orion_ew/logs.py:mask, orion_ew/evaluation.py (`wilson_ci`, `_md`), sklearn metrics.

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `outputs/tuning/7_root_cause_results.json` (`C.TUNING_OUT`) | `root_cause_part` |
| reads | `artifacts/incidents.parquet`, telemetry store | `root_cause_part` |
| reads | `artifacts/training_set.parquet`, `outputs/thesis/results/issue_type.json` (optional) | `issue_type_part` |
| writes | `outputs/thesis/results/text_eval.md`, `text_eval_errors.csv` | `write` |

**Constants and config used** (lines 34-39): `N_BOOT` 1000, `N_ERRORS` 30, `GENERIC` word list, `MIN_DF` 50 (words in
fewer tickets are masked), regexes `TOKEN`, `WORD`; inside the code: text cut 200 / 90 characters, near miss = true
cause ranked <= 3, rare cause < 20 training tickets, short text <= 6 words (lines 121-134), fallback issue-type head
"telemetry + profile, class_weight=None" (line 151). Config: `C.LOOKBACK` (21 tuned), `C.MIN_COVERAGE` (14 tuned),
`C.RANDOM_STATE` (42), `C.TUNING_OUT`, `C.TRAINING_SET`, `C.INCIDENTS`.

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `safe_text(t, df)` (42-48) | Masks e-mails, any token with both letters and digits (`<ID>`: device names, ticket numbers), then `logs.mask` (numbers, GUIDs, paths), then every word used in fewer than 50 tickets (`<WORD>`). | -> str | none | `root_cause_part` |
| `scores(y, pred, classes)` (51-56) | sklearn macro and micro precision / recall / F1 over the given class list, `zero_division=0`. | -> dict | none | `overall` |
| `overall(y, pred, base, classes, n_boot, rng)` (59-71) | Point scores for model and baseline; bootstrap over tickets for the model's CIs only (baseline without CI). | -> DataFrame | uses rng | both parts |
| `per_class(y, pred, classes)` (74-84) | Per class: support, predicted count, precision and recall with Wilson CIs ("-" when empty), F1. | -> DataFrame | none | both parts |
| `short_names(classes)` (87-88) | Display names: text before " /" or " (", cut to 18 characters. | -> dict | none | both parts |
| `root_cause_part(log, n_boot, rng)` (91-142) | Reads the study 7 results, takes the mode B board entry marked chosen; builds memory cases (labelled incidents, tuned window); dev = all but the latest case week, test = latest (W37 at run time); scores with `RC.method_scores`; prediction = arg-max; baseline = most common dev class. Confusion matrix on present classes. Error sample: 30 random wrong tickets (seeded rng), true-cause rank, masked text, heuristic tags; tag counts. | -> dict | uses rng; telemetry load | `run` |
| `issue_type_part(log, n_boot, rng)` (145-164) | Training-set device-health rows (no feedback); `selection_folds` -> last fold (W35+W36 -> W37); fits the chosen T28 head from `issue_type.json` (or the fallback); baseline = most common training class. | -> dict | model fit | `run` |
| `write(rc, it)` (167-201) | Report: method note, root-cause tables, issue-type tables, error-analysis table with tag counts, reading lines. Saves the error sample csv. | | writes md + csv | `run` |
| `run(log, n_boot)` (204-211) | One `default_rng(42)` for both parts, then `write`. | | | `__main__` (214-215) |

**Masking for the error sample** (verbatim, orion_ew/text_eval.py:safe_text lines 42-48):

```python
def safe_text(t, df):
    """Mask numbers / GUIDs / paths (logs.mask), e-mails, mixed letter-digit IDs and any word used in fewer than
    MIN_DF tickets (names of people, devices, stores are rare words)."""
    t = re.sub(r"\S+@\S+", "<EMAIL>", t)
    t = re.sub(r"\b(?=\w*\d)(?=\w*[A-Za-z])\w+\b", "<ID>", t)
    t = mask(t)
    return WORD.sub(lambda m: m.group(0) if df.get(m.group(0).lower(), 0) >= MIN_DF else "<WORD>", t)
```

**Model vs baseline** (verbatim, :root_cause_part lines 97-103):

```python
    chosen = next(r for r in study["boards"]["B"] if r["label"] == study["extra"]["B"]["chosen"])
    classes = np.array(sorted(cases["root_cause"].unique()))
    y = cases.loc[test, "root_cause"].to_numpy()
    sc = RC.method_scores(chosen["cfg"], "B", cases[dev], x_b[dev], cases[test], x_b[test], classes)
    prior = RC.class_prior(cases.loc[dev, "root_cause"].to_numpy(), classes)
    pred = classes[sc.argmax(1)]
    base = classes[np.full(len(y), prior.argmax())]
```

**Results (copied from `outputs/thesis/results/text_eval.md`).** Method chosen by study 7: "Text Logistic Regression
{'C': 10, 'class_weight': 'balanced'}", 799 W37 tickets (line 7). Root cause macro F1 0.378 (0.339-0.415) vs 0.054;
micro F1 0.637 (0.602-0.672) vs 0.422 (lines 13, 16). Issue type macro F1 0.276 (0.210-0.321) vs 0.142; micro F1
0.563 (0.512-0.614) vs 0.548 (lines 58, 61). 11 root-cause classes, all with W37 support >= 1; three (Auto-cleared,
Disk cleanup, Other fix) are never predicted (lines 22-32).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/text_eval.py:96 | `week_split(cases)` takes the **latest** case week as test. It was W37 at run time (md line 5), but the incident table now holds W38-W41 pulls; if `build_cases` includes them, a rerun silently evaluates on W41 with W35-W40 as memory, changing the B6 protocol. No assert on `test_week == "2026-W37"`. |
| 2 | Medium | :1-8, md line 5 | Heading says "mode B: ticket text + telemetry when monitored", but the chosen method is "Text Logistic Regression" (text only), so telemetry plays no part in the B6 root-cause numbers. |
| 3 | Medium | :42-48 | Privacy: words used in >= 50 tickets survive masking, so common first names / store names can still appear in `text_eval_errors.csv` and the md; the masking is frequency-based, not a name list. A human check before sharing is still needed. |
| 4 | Low | :54, 62-64 | Bootstrap macro scores use the full class list; a resample that drops the 1-ticket class ("Other fix") scores it 0, which pulls the macro CI down (point estimate unaffected: all 11 classes present). |
| 5 | Low | :151 | Fallback issue-type head is hard-coded when `issue_type.json` lacks "chosen"; no warning is logged. |
| 6 | Low | :207 (`run`) | One rng shared by the root-cause bootstrap, the error sample and the issue-type bootstrap: changing `N_BOOT` changes which 30 tickets are sampled. |
| 7 | Low | :87-88 | Short class names cut to 18 characters can collide (duplicate row / column labels in the confusion matrix). |
| 8 | Low | :168 | `write` uses a local list named `L`, shadowing the imported module `labels as L` inside the function (harmless now, confusing). |
| 9 | Low | :211 | `RESULTS.relative_to(C.ROOT)` raises under an `ORION_HOME` outside the repo (after files are written). |
| 10 | Low | :97 | Uses the study 7 board winner, not necessarily the deployed root-cause model (see Part 4 note on root_cause_eval); stated as "same path as root_cause.md". |

**Could not verify:**

- Whether `MEM.build_cases` now includes W38-W41 incidents (would decide note 1; not run).
- Which telemetry inputs `RC.method_scores` uses for a text-only LR config (code in orion_ew/tuning/root_cause.py).

### orion_ew/outcomes.py

**Header.** 243 lines (read in full, lines 1-243), last modified 2026-10-11. B8 operational outcomes: the frozen
13 Sep model scores the whole fleet every day from 14 Sep; daily top-10 / top-50 alerts (known problems excluded);
for new device-health tickets the share alerted beforehand and the lead time, vs a frozen-time hardware-model rate
and a random daily ranking. Also: triage steps saved (from B5) and a CUSUM change-point lead time (from B1).

Files it writes and their dates:

| File | Modified | Written by |
|---|---|---|
| `artifacts/eval/b8_daily_scores.parquet` (`DAILY`, cache) | 2026-10-11 18:10 | `fleet_scores` (only if missing) |
| `outputs/thesis/results/outcomes_lead_time.csv` | 2026-10-11 18:48 | `run` |
| `outputs/thesis/results/outcomes_cusum_lead.csv` | 2026-10-11 18:48 | `run` (if the B1 device-day file exists) |
| `outputs/thesis/results/outcomes.md` | 2026-10-11 18:48 | `run` |

**Where it fits.** B8 (THESIS_STATUS.md line 324), L33 (line 139), B-S SHOULD item "change-point lead time" (line
325), update log line 194. Callers (grep): none (run by hand, `python3 -m orion_ew.outcomes`; not in the pipeline,
freeze_results or regenerate). Calls: orion_ew/features.py (`TelemetryStore`, `feature_matrix`, `profile_codes`,
`virtual_hosts`, `to_day`, `from_day`), orion_ew/frozen_eval.py:FROZEN (`artifacts/frozen/2026-09-13`),
orion_ew/baselines.py:SMOOTH (20), orion_ew/evaluation.py (`_desc_order`, `wilson_ci`, `_md`).

**Reads / writes.**

| Direction | Path | Function |
|---|---|---|
| reads | `artifacts/frozen/2026-09-13/model.joblib` (9 Oct 16:02; `["models"]["hw"]`) | `fleet_scores` |
| reads | `artifacts/devices.parquet`, telemetry store | `fleet_scores` |
| reads | `artifacts/pre_s0/training_set.parquet` (9 Oct 13:09), `artifacts/pre_s0/devices.parquet` | `fleet_scores` (baseline rates) |
| reads | `artifacts/incidents.parquet` (host, opened_at, is_hardware) | `tickets` |
| reads | `artifacts/eval/b1_metric_anomaly_devicedays.parquet` (period W38-W41) | `cusum_lead` |
| reads | `outputs/thesis/results/grouping_duplicates.csv` | `triage_saved` |
| reads / writes | `artifacts/eval/b8_daily_scores.parquet` | `fleet_scores` |
| writes | `outputs/thesis/results/outcomes_lead_time.csv`, `outcomes_cusum_lead.csv`, `outcomes.md` | `run` |

**Constants and config used** (lines 24-29): `START` 2026-09-14, `TICKETS_END` 2026-10-10, `BUDGETS` 10 / 50 a day,
`LOOKBACKS` (14, 7), `N_BOOT` 2000; `cusum_lead` look-back 14 and alarm levels (1, 3) (lines 122, 140); "/ 7" days per
week (line 163); typed reading "about 20,000 devices and 10-50 alerts a day" (line 236). Config: `C.LOOKBACK` -
`C.GAP` = 18-day window (21 - 3; matches the frozen card's lookback 21 / gap 3), `C.MIN_COVERAGE` **14** (the frozen
card says `min_coverage_days` 7), `C.RECENT_TICKET_DAYS` 14, `C.EXCLUDE_VIRTUAL` True, `C.GAP` 3 (">= 3 days
before" column), `C.RANDOM_STATE` 42.

**Functions.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `fleet_scores(store, log)` (32-60) | Returns the cached daily scores if the file exists. Else: every non-virtual store host, every day 14 Sep -> last telemetry day: features over 18 days ending that day, keep coverage >= `MIN_COVERAGE`, frozen hw model probability. Adds the frozen-time hardware-model rate (m-estimate with `BL.SMOOTH` on the pre-S0 training set) and a seeded random score. | -> DataFrame (host, d, frozen, hw_rate, random) | writes cache; `default_rng(42)` | `run` |
| `tickets(store)` (63-67) | Incidents on store hosts with a `day` column. | -> DataFrame | file read | `run` |
| `alerts(df, inc, score, k)` (70-79) | Per day: drop hosts with any ticket in the previous 14 days, take the top k by score (`EV._desc_order` tie-break). | -> (host, d) alerts | none | `run` |
| `new_tickets(inc, lookback, last_day)` (82-90) | First device-health ticket per host with day in [START + lookback, min(10 Oct, last day + 1)], dropped if that host had any ticket in the 14 days before it. | -> (host, day) | none | `run`, `cusum_lead` |
| `lead_times(al, tk, lookback)` (93-99) | First alert in [ticket day - lookback, ticket day) per ticket; lead = days from it to the ticket (NaN = not alerted). | -> tickets + lead | none | `run`, `cusum_lead` |
| `summarise(tk, n_boot, rng)` (102-119) | Share alerted (Wilson CI), share alerted >= `GAP` days before, median lead with bootstrap CI, IQR. | -> dict | uses rng | `run`, `cusum_lead` |
| `cusum_lead(inc, n_boot, rng, lookback)` (122-151) | On B1 W38-W41 device-days: alarm = CUSUM score >= 1 or >= 3; same lead logic for new device-health tickets vs never-ticketed devices at a random day; ratio of alerted shares. | -> DataFrame or None | uses rng | `run` |
| `triage_saved()` (154-165) | B5 rows at the chosen threshold: share grouped, merged triage steps, per day (= / 7), purity. | -> DataFrame or None | file read | `run` |
| `run(log, n_boot)` (168-239) | For each look-back x budget x score: alerts, lead-time summary, distinct devices alerted, alert precision (alerts followed by a device-health ticket within the look-back). Writes csv files and the md with reading lines. | | writes 3 files | `__main__` (242-243) |

**Lead-time logic** (verbatim, orion_ew/outcomes.py:new_tickets and :lead_times lines 82-99):

```python
def new_tickets(inc, lookback, last_day):
    lo = START + pd.Timedelta(days=lookback)
    hw = inc[inc["is_hardware"].astype(bool) & (inc["day"] >= lo) & (inc["day"] <= min(TICKETS_END, last_day +
                                                                                       pd.Timedelta(days=1)))]
    first = hw.sort_values("opened_at").groupby("host").first().reset_index()
    t = inc[["host", "opened_at"]].merge(first[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    return first[~first["host"].isin(recent)][["host", "day"]].reset_index(drop=True)


def lead_times(al, tk, lookback):
    m = tk.merge(al, on="host", how="left")
    m = m[(m["d"] < m["day"]) & (m["d"] >= m["day"] - pd.Timedelta(days=lookback))]
    first = m.groupby(["host", "day"])["d"].min().rename("first_alert").reset_index()
    tk = tk.merge(first, on=["host", "day"], how="left")
    tk["lead"] = (tk["day"] - tk["first_alert"]).dt.days
    return tk
```

**Frozen-time baseline duplicates the baselines.py formula** (verbatim, :fleet_scores line 55; compare
orion_ew/baselines.py line 29 `rate = (g["sum"] + SMOOTH * prior) / (g["count"] + SMOOTH)`):

```python
    rate = (g["sum"] + BL.SMOOTH * y.mean()) / (g["count"] + BL.SMOOTH)
```

**Alert precision** (verbatim, :run lines 183-189):

```python
                al = alerts(df, inc, sc, k)
                r = summarise(lead_times(al, tk, lb), n_boot, rng)
                hw = inc[inc["is_hardware"].astype(bool)][["host", "day"]]
                a2 = al.merge(hw, on="host")
                good = a2[(a2["day"] > a2["d"]) & (a2["day"] <= a2["d"] + pd.Timedelta(days=lb))][["host", "d"]] \
                    .drop_duplicates()
                plo, phi = EV.wilson_ci(len(good), len(al))
```

**Results (copied).** outcomes.md line 3: 14 Sep - 09 Oct, 26 days, about 19,853 devices a day. Lines 53-54 (14-day
look-back): High - frozen 0.009 (0.004-0.020), median lead 12 (6-14) days; hardware-model 0.018 (0.011-0.032); random
0.009 (0.004-0.020). Elevated - frozen 0.023 (0.014-0.037), median lead 14 (7-14); hardware-model 0.037
(0.025-0.054); random 0.046 (0.032-0.065). outcomes_lead_time.csv (14 days, 655 tickets): distinct devices alerted
66 / 171 / 259 (High: frozen / hw-rate / random) and 186 / 300 / 1,260 (Elevated); alerts followed by a ticket
within 14 days: High 0.158 (0.118-0.207) / 0.085 (0.057-0.125) / 0.031 (0.016-0.060), Elevated 0.112 (0.096-0.130) /
0.085 (0.071-0.102) / 0.030 (0.022-0.041). CUSUM (md lines 44-47): >= 1 metric 0.971 (0.933-0.987) of 171 tickets vs
0.948 (0.943-0.952) of 8,659 no-ticket devices, ratio 1.02; median lead 14 (14-14).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_ew/outcomes.py:33-34 | `fleet_scores` returns the cached `b8_daily_scores.parquet` whenever it exists: new telemetry days, a new frozen model or a changed `MIN_COVERAGE` are silently ignored until the file is deleted by hand. |
| 2 | Medium | :43 | Uses the current tuned `C.MIN_COVERAGE` = 14; the frozen model card (`artifacts/frozen/2026-09-13/model_card.json`) says `min_coverage_days` 7. Fewer devices are scored than the frozen product would score ("as the product does" is not exact). |
| 3 | Medium | :186-189 | Alert precision uses all alerts as the denominator, incl. alerts in the last days whose 14-day follow-up runs past the ticket data (`TICKETS_END` 10 Oct, scoring ends 9 Oct): right-censored, so precision is biased **down** for every method (comparison still fair across methods). |
| 4 | Medium | md lines 53-54 vs THESIS_STATUS.md line 139 | L33 compares the model only with random (0.9% / 4.6%); the hardware-model baseline covers **more** tickets than the frozen model at both budgets (0.018 vs 0.009; 0.037 vs 0.023). The tracker omits this. |
| 5 | Medium | :122-151 with metric_anomaly.py:86 | B1's CUSUM score at day d counts alarms anywhere in the 18-day window ending d, so the first look-back day almost always "alarms": median lead 14 (14-14) for both groups. The ratio (1.02) is meaningful; the "lead time" is not a change-point lead time. |
| 6 | Low | :55 | m-estimate formula copied from orion_ew/baselines.py line 29 (duplicated logic; only `SMOOTH` is shared). |
| 7 | Low | :85-90 | Only a host's first device-health ticket in the window is considered; if it is dropped for a recent ticket, a later qualifying ticket of the same host is not used. |
| 8 | Low | :179-183 | `alerts(...)` is recomputed for each look-back although it does not depend on it (2x work). |
| 9 | Low | :193-194 | Alert-precision column name contains the look-back, so the csv has two half-empty columns ("within 14 days", "within 7 days"). |
| 10 | Low | :163 | "per day" = steps / 7 also for partial weeks (W41 is partial). |
| 11 | Low | :25, 236 | Dates and "about 20,000 devices" typed in code / text; stale if data are extended. |
| 12 | Low | :175 | One rng shared by all bootstraps and the CUSUM control days (order-dependent CIs; seeded). |
| 13 | Low | :239 | `RESULTS.relative_to(C.ROOT)` raises under an `ORION_HOME` outside the repo (after files are written). |

**Could not verify:**

- Whether the cached daily scores were made with `MIN_COVERAGE` 14 (cache 18:10, tuned params 10 Oct) - very likely,
  but the cache stores no settings.
- That `F.feature_matrix` with the window ending on day d matches the product's daily scoring window exactly.

### orion_ew/api.py

**Header.** 202 lines (read in full, lines 1-202), last modified 2026-10-11. B7 read-only HTTP API (tornado) over
the pipeline outputs: 5 GET endpoints (`/health`, `/alerts`, `/device/{device_key}`, `/ticket/{number}/similar`,
`/groups/open`). Devices are addressed only by a salted hash `dev_` + 12 hex characters. Writes no files.

Files it reads and their dates: `artifacts/alerts.parquet` (2026-10-10 14:02; 46 columns, tiers Normal 19,920 /
Elevated 40 / Known problem 20 / High 10), `artifacts/triage.parquet` (2026-10-11 18:49), `artifacts/incidents.parquet`,
`artifacts/ticket_meta.parquet` + `artifacts/ticket_embeddings.npy` + `artifacts/qdrant/` (see vectordb), and the
salt file `.secrets/anon_salt` through orion_ew/anonymise.py:key (under `C.ROOT`, not `C.HOME`).

**Where it fits.** B7 (THESIS_STATUS.md line 323, update log line 195: "read-only tornado API ... 5 endpoints, hashed
device IDs only"). Callers (grep): none in code; mentioned in README.md and docs/full_report/A04_research_and_ticket_side.md;
no tests found. Run: `python3 -m orion_ew.api [--port 8765] [--host 127.0.0.1]` (`ORION_HOME=demo` for the demo).
Calls: orion_ew/anonymise.py:key, orion_ew/vectordb.py (`EMB`, `META`, `similar`, `_ts`), orion_ew/config.py paths
(`C.ALERTS`, `C.TRIAGE`, `C.INCIDENTS`, `C.HOME`).

**Reads / writes.**

| Direction | Path | Handler |
|---|---|---|
| reads | `artifacts/alerts.parquet` (cached by file mtime, `lru_cache(4)`) | `Health`, `Alerts`, `Device` |
| reads | `artifacts/triage.parquet` (cached by mtime) | `Groups` |
| reads | `artifacts/incidents.parquet` (7 columns, every request) | `Device` |
| reads | `artifacts/ticket_meta.parquet` (2 columns, every request), `artifacts/ticket_embeddings.npy` (memory-mapped, one row), Qdrant `artifacts/qdrant/` | `Similar` |
| writes | nothing | - |

**Constants and config used** (lines 27-32): regexes `DATE` (YYYY-MM-DD), `KEY` (`dev_` + 12 hex), `NUMBER` (2-5
capital letters + 5-12 digits), `TIERS` {High, Elevated, Known problem} (typed; duplicates `C.ALERT_CAPACITY` and
`C.KNOWN_PROBLEM`), `ALERT_COLS` (16 output columns, no `host`); `k` clamped to 1-20 (default 5); default port 8765,
default bind 127.0.0.1 (lines 193-194).

**Functions and classes.**

| Name (lines) | What it does | In -> out | Side effects | Callers / callees |
|---|---|---|---|---|
| `_mtime(p)` (35-36) | File mtime or 0. | | stat | cache keys |
| `_alerts(_m)` (39-43) / `alerts()` (46-47) | Reads the alert list and adds `device_key = A.key(host)`; re-read only when the mtime changes. | -> DataFrame | cache | handlers |
| `_triage(_m)` (50-52) / `triage()` (55-56) | Same for the triage queue. | | cache | `Groups` |
| `_clean(v)` (59-75) | JSON-safe values: non-finite floats -> null, rounded to 4 decimals; numpy ints / bools; timestamps ISO; arrays -> lists; strings starting with "[" or "{" parsed as JSON when valid. | | none | `records` |
| `records(df, cols)` (78-80) | List of dicts for the existing columns only. | | none | handlers |
| `Base` (83-97) | JSON content type, `nosniff`, `no-store`; `ok`, `fail(code, msg)`; `write_error` returns only the HTTP reason (no traceback). | | | all handlers |
| `Health.get` (100-105) | 503 if no alerts; else status, data date (`scored_at`), devices scored. | | | route `/health` |
| `Alerts.get` (108-123) | Validates `date` (only the latest list exists; other dates -> 404) and `tier`; returns the ranked alert rows with `ALERT_COLS`. | | | `/alerts` |
| `Device.get(key)` (126-141) | Validates the key; 404 if unknown; returns the alert row (+ drivers, root-cause top 3, horizon, window end) and the device's 20 latest tickets (number, opened, state, **short_description**, issue type, resolution). | | reads incidents per call | `/device/{key}` |
| `Similar.get(number)` (144-164) | Validates the ticket number and `k`; finds its row in the metadata, takes its embedding (memory-mapped), calls `VD.similar` with `before_ts` = its opened time and `known_cause=True`; returns number, score, category, assignment group, root cause, hashed device key. | | Qdrant client opened per call | `/ticket/{number}/similar` |
| `Groups.get` (167-182) | From the triage queue: groups with `dup_group_size > 1`, per group size, team, first opened, max fused risk and members (number, opened, state, **short_description**); largest first. | | | `/groups/open` |
| `app()` (185-188) | Route table; path parts `([^/]+)` are validated inside the handlers. | | | `main` |
| `main()` (191-198) | Parses `--port` / `--host`, listens, prints the data home, starts the IOLoop. | | network bind | `__main__` (201-202) |

**Input validation and error handling** (verbatim, orion_ew/api.py lines 27-29, 96-97 and :Similar.get lines 146-151):

```python
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEY = re.compile(r"^dev_[0-9a-f]{12}$")
NUMBER = re.compile(r"^[A-Z]{2,5}\d{5,12}$")
...
    def write_error(self, status_code, **kwargs):   # never leak tracebacks
        self.finish(json.dumps({"error": self._reason}))
...
        if not NUMBER.match(number):
            return self.fail(400, "ticket number must look like INC0001234")
        try:
            k = min(max(int(self.get_query_argument("k", "5")), 1), 20)
        except ValueError:
            return self.fail(400, "k must be an integer 1-20")
```

(`INC0001234` is a fake placeholder in the code.)

**Hashed-ID rule** (verbatim, :_alerts lines 39-43, :Similar.get line 164, and orion_ew/anonymise.py:key lines 25-26):

```python
@lru_cache(maxsize=4)
def _alerts(_m):
    a = pd.read_parquet(C.ALERTS)
    a["device_key"] = [A.key(h) for h in a["host"]]
    return a
...
             "device_key": A.key(p["host"]) if p.get("host") else None} for _, s, p in hits]})
...
def key(value, prefix="dev"):
    return f"{prefix}_" + hashlib.sha256((_salt() + str(value).strip().lower()).encode()).hexdigest()[:12]
```

`ALERT_COLS` has no `host` column, so the alert and device endpoints never return the device name itself.

**Bind address** (verbatim, :main lines 191-198):

```python
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    app().listen(args.port, address=args.host)
    print(f"Orion API (read-only) on http://{args.host}:{args.port}  data: {C.HOME}")
    tornado.ioloop.IOLoop.current().start()
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/api.py:136-140, 180 | Privacy: `/device` and `/groups/open` return raw ticket `short_description` and ticket numbers. Free-text titles can contain user names, device names or phone numbers, so the docstring promise "hostnames and serial numbers never leave the API" (lines 9-10) does not hold for these fields. No masking (cf. text_eval.safe_text). |
| 2 | Medium | :191-198 | No authentication, no TLS, no rate limit. Default bind 127.0.0.1 is safe, but `--host 0.0.0.0` exposes all alert, device and ticket data with no warning. |
| 3 | Medium | :136-138, 155-160 | Handlers are synchronous on one tornado IOLoop: `/device` reads the incident parquet on every call; `/ticket/.../similar` reads the 669,597-row metadata and opens a local Qdrant client (2.6 GB store) on every call. One slow request blocks all others (simple denial of service). The 1 GB embedding file is memory-mapped here (one row read), not loaded. |
| 4 | Medium | :160 with vectordb.py:199-200 | `VD.similar` opens `QdrantClient(path=...)` per request; local-mode Qdrant may refuse a second process (pipeline `vectordb` step, dashboard) on the same folder - see Could not verify. |
| 5 | Low | :30 | `TIERS` typed instead of built from `C.ALERT_CAPACITY` + `C.KNOWN_PROBLEM` (same values today). |
| 6 | Low | :105, 113 | `a["scored_at"].iloc[0]` on an empty alert file raises; the client gets a 500 with the reason only (no leak). |
| 7 | Low | :158 | 404 "ticket not in the vector index" vs 400 lets a client probe which ticket numbers exist. |
| 8 | Low | :70-74 | `_clean` turns any title / field that starts with "[" or "{" and is valid JSON into a list / dict (type changes in output). |
| 9 | Low | anonymise.py:13 | Salt lives under `C.ROOT/.secrets`, not `C.HOME`: demo and production share one salt, so hashed keys are the same across homes. scripts/export_clean_repo.py line 20 skips `.secrets` (checked). |
| 10 | Low | :147-149 | `k` outside 1-20 is clamped silently, not rejected (message says "1-20"). |

**Could not verify:**

- Whether local-mode Qdrant blocks a second client on `artifacts/qdrant/` (would need running two processes; not done)
  and how much memory a client open takes for 669,597 points.
- That `drivers` / `symptoms` values never contain device or user names (content of `alerts.parquet` not inspected).

## Part 7 - cross-module views

### 7.1 Cross-module call graph (from import statements)

Source: every `from .x import ...` / `from . import x` / `from orion_ew.x import ...` line in orion_ew/*.py, top-level
and inside functions (48 files; orion_ew/__init__.py is empty; orion_ew/tuning/ is out of scope and shown as one
external node). An arrow A --> B means "A imports B". Solid = module-level import, dashed = import inside a function.

Counting (distinct module pairs, `tuning` and `tuning.common` counted as separate targets):

| Edge set | Count |
|---|---:|
| All import edges | 195 |
| - edges to `config` (every module except config, fusion, `__init__`) | 45 |
| - edges to `anonymise` (api, error_analysis, kg_examples, metric_anomaly, model, shapley) | 6 |
| - edges from a research module to `evaluation` (all 22 research modules) | 22 |
| - 7 edges to tuning/* merged into 5 edges to one `tuning` node | 2 |
| **Edges drawn below** (95 solid + 25 dashed) | **120** |

To keep the graph readable, edges to `config` and `anonymise` are **omitted** (both nodes are shown without edges),
and edges to `evaluation` are drawn **only from product modules**. The full list is in the table after the diagram.

```mermaid
flowchart LR
  subgraph PROD["Product modules"]
    P_config[config]; P_anonymise[anonymise]; P_evaluation[evaluation]
    P_acquire[acquire]; P_ingest[ingest]; P_labels[labels]; P_features[features]; P_estimators[estimators]
    P_calibration[calibration]; P_baselines[baselines]; P_model[model]; P_graph[graph]; P_memory[memory]
    P_predict[predict]; P_triage[triage]; P_fusion[fusion]; P_shapley[shapley]; P_monitoring[monitoring]
    P_feedback[feedback]; P_model_card[model_card]; P_vectordb[vectordb]; P_duplicates[duplicates]
    P_api[api]; P_reports[reports]; P_logs[logs]
  end
  subgraph RES["Research modules"]
    R_backtest[backtest]; R_ablation[ablation]; R_importance[importance]; R_beyond_type[beyond_type]
    R_linkability[linkability]; R_error_analysis[error_analysis]; R_issue_type[issue_type]
    R_root_cause_eval[root_cause_eval]; R_retrieval_eval[retrieval_eval]; R_frozen_eval[frozen_eval]
    R_fleet_new_weeks[fleet_new_weeks]; R_log_anomaly[log_anomaly]; R_log_lstm_grid[log_lstm_grid]
    R_log_fusion[log_fusion]; R_kg_impact[kg_impact]; R_kg_eval[kg_eval]; R_kg_examples[kg_examples]
    R_kg_stats[kg_stats]; R_metric_anomaly[metric_anomaly]; R_outcomes[outcomes]; R_text_eval[text_eval]
    R_feedback_sim[feedback_sim]
  end
  X_tuning[["tuning/* (out of scope)"]]

  %% product -> product / research
  P_acquire --> P_ingest
  P_api -.-> P_vectordb
  P_duplicates --> P_evaluation & P_vectordb
  P_features -.-> P_feedback & P_ingest
  P_graph --> P_features
  P_ingest -.-> P_acquire
  P_labels --> P_estimators
  P_logs --> P_evaluation
  P_logs -.-> P_features
  P_logs --> P_ingest
  P_memory --> P_features & P_labels
  P_memory -.-> P_feedback & P_graph
  P_model --> P_calibration & P_estimators & P_features
  P_model -.-> P_baselines & P_evaluation & P_reports & R_importance
  P_model_card --> P_evaluation & P_model
  P_monitoring --> P_evaluation & P_features & P_ingest & P_model
  P_predict --> P_features & P_graph & P_model
  P_predict -.-> P_shapley
  P_reports --> P_evaluation
  P_reports -.-> P_features & P_model
  P_shapley --> P_evaluation & P_features & P_model & R_importance
  P_triage --> P_features & P_fusion & P_graph & P_labels & P_memory & P_model
  P_triage -.-> P_duplicates
  P_vectordb --> P_evaluation
  P_vectordb -.-> R_retrieval_eval

  %% research -> product / research (edges to evaluation omitted)
  R_ablation --> P_model
  R_backtest --> P_baselines & P_calibration & P_features & P_model
  R_beyond_type --> R_ablation & P_baselines & P_model
  R_feedback_sim --> R_backtest & P_features & P_feedback & P_model
  R_fleet_new_weeks -.-> P_features
  R_frozen_eval --> P_baselines & P_features & P_model
  R_importance --> R_ablation & P_model
  R_issue_type --> R_ablation
  R_kg_eval --> P_features & P_graph & X_tuning
  R_kg_eval -.-> R_kg_stats
  R_kg_examples --> P_graph & R_kg_impact & P_logs & P_model
  R_kg_impact --> R_beyond_type & P_graph & P_ingest & P_logs
  R_kg_impact -.-> R_kg_stats
  R_kg_stats --> P_features & P_graph & R_kg_examples & R_kg_impact
  R_kg_stats -.-> X_tuning
  R_linkability --> R_ablation & P_baselines & R_beyond_type & P_model
  R_log_anomaly --> P_logs
  R_log_fusion --> R_ablation & P_logs & P_model
  R_log_fusion -.-> P_features & R_frozen_eval
  R_log_lstm_grid --> R_log_anomaly
  R_metric_anomaly --> P_features & P_graph
  R_metric_anomaly -.-> R_frozen_eval & R_log_anomaly & P_logs
  R_outcomes --> P_baselines & P_features & R_frozen_eval
  R_retrieval_eval --> P_features & P_labels & P_memory & X_tuning
  R_root_cause_eval --> P_features & P_labels & P_memory & X_tuning
  R_text_eval --> R_ablation & P_features & R_issue_type & P_labels & P_logs & P_memory & X_tuning
```

What the graph shows:

- **Import cycles, all broken by function-level imports:** `acquire` <-> `ingest` (acquire.py:22, ingest.py:133);
  `model` -> `importance` -> `model` (model.py:212, importance.py:18); `model` -> `reports` -> `model`
  (model.py:301, reports.py:259/303); `kg_impact` <-> `kg_stats` (kg_impact.py:239, kg_stats.py:30); `kg_stats` ->
  `kg_examples` -> `kg_impact` -> `kg_stats` (kg_stats.py:31, kg_examples.py:20, kg_impact.py:239).
- **Product code depends on research code** in three places: `model` -> `importance` (model.py:212),
  `shapley` -> `importance.groups` (shapley.py:22) and `vectordb` -> `retrieval_eval.per_query` (vectordb.py:222).
  `retrieval_eval` itself imports `tuning.common` (retrieval_eval.py:26), so the product package is not
  self-contained without `importance`, `ablation` (via importance.py:19), `retrieval_eval` and orion_ew/tuning/.
- **Hubs** (number of importing modules, excluding config 45): `evaluation` 30, `features` 21, `model` 15,
  `graph` 8. Leaves with no orion_ew import besides config: `baselines`, `calibration`, `estimators`, `feedback`;
  `fusion` imports nothing from orion_ew.
- `error_analysis` imports only `config`, `anonymise`, `evaluation`, so it has no drawn edge.

Full import table (module | imports from orion_ew; `:N` = line in the same file; *italic* = inside a function):

| Module | Imports from orion_ew |
|---|---|
| \_\_init\_\_ | none (empty file) |
| ablation | config, evaluation, model (ablation.py:13-15) |
| acquire | config (acquire.py:21); ingest.short_host (:22) |
| anonymise | config (anonymise.py:11) |
| api | anonymise, config (api.py:24-25); *vectordb* (:152) |
| backtest | baselines, calibration, config, evaluation, features, model (backtest.py:20-25) |
| baselines | config (baselines.py:10) |
| beyond_type | baselines, config, evaluation, model (beyond_type.py:16-19); ablation.selection_folds (:20) |
| calibration | config (calibration.py:15) |
| config | none (stdlib only, config.py:7-9) |
| duplicates | config, evaluation, vectordb (duplicates.py:22-24) |
| error_analysis | anonymise, config, evaluation (error_analysis.py:17-19) |
| estimators | config (estimators.py:23) |
| evaluation | *config.RANDOM_STATE* in try/except, fallback 42 when run standalone (evaluation.py:62-65) |
| features | config (features.py:16); *ingest* (:74); *feedback* (:207) |
| feedback | config (feedback.py:16) |
| feedback_sim | backtest, config, evaluation, features, feedback, model (feedback_sim.py:17-22) |
| fleet_new_weeks | config, evaluation (fleet_new_weeks.py:16-17); *features.virtual_hosts* (:28) |
| frozen_eval | baselines, config, evaluation, features, model (frozen_eval.py:22-26) |
| fusion | none (numpy / sklearn only, fusion.py:8-12) |
| graph | config, features (graph.py:21-22) |
| importance | config, evaluation, model (importance.py:16-18); ablation.selection_folds (:19) |
| ingest | config (ingest.py:22); *acquire.control_hosts* (:133) |
| issue_type | config, evaluation (issue_type.py:21-22); ablation.selection_folds (:23) |
| kg_eval | config, evaluation, features, graph (kg_eval.py:16-19); tuning.common.week_split (:20); *kg_stats.summary_lines* (:146) |
| kg_examples | anonymise, config, evaluation, graph, kg_impact, model (kg_examples.py:16-21); logs.log_hosts (:22) |
| kg_impact | config, evaluation (kg_impact.py:30-31); beyond_type (:32); graph.wilson_lower (:33); ingest.short_host (:34); logs (:35); *kg_stats.summary_lines* (:239) |
| kg_stats | config, evaluation, features, graph, kg_impact (kg_stats.py:26-30); kg_examples (:31); *tuning.common.week_split* (:209) |
| labels | config, estimators (labels.py:17-18) |
| linkability | baselines, config, evaluation, model (linkability.py:17-20); ablation (:21); beyond_type (:22) |
| log_anomaly | config, evaluation (log_anomaly.py:29-30); logs (:31) |
| log_fusion | config, evaluation, model (log_fusion.py:24-26); ablation (:27); logs (:28); *features, frozen_eval* (:150-151) |
| log_lstm_grid | config, evaluation, log_anomaly (log_lstm_grid.py:31-33) |
| logs | config, evaluation (logs.py:30-31); ingest.short_host (:32); *features* (:50) |
| memory | config, features, labels (memory.py:31-33); *graph* (:125); *feedback* (:516) |
| metric_anomaly | anonymise, config, evaluation, features, graph (metric_anomaly.py:28-32); *frozen_eval* (:171); *log_anomaly* (:197); *logs* (:198) |
| model | calibration, config, estimators, features (model.py:22-25); *anonymise, baselines* (:150-151); *importance* (:212); *evaluation, reports.fleet_rows* (:300-301) |
| model_card | config, evaluation, model (model_card.py:16-18) |
| monitoring | config, evaluation, features, ingest, model (monitoring.py:20-24) |
| outcomes | baselines, config, evaluation, features (outcomes.py:18-21); frozen_eval.FROZEN (:22) |
| predict | config, features, graph, model (predict.py:8-11); *shapley* (:156) |
| reports | config, evaluation (reports.py:12-13); *features, model* (:258-259); *model* (:303) |
| retrieval_eval | config, evaluation, features, labels, memory (retrieval_eval.py:21-25); tuning.common (:26) |
| root_cause_eval | config, evaluation, features, labels, memory (root_cause_eval.py:18-22); tuning.root_cause (:23); tuning.common (:24) |
| shapley | anonymise, config, evaluation, features, model (shapley.py:17-21); importance.groups (:22) |
| text_eval | config, evaluation, features, issue_type, labels, memory (text_eval.py:23-28); ablation (:29); logs.mask (:30); tuning.root_cause (:31); tuning.common (:32) |
| triage | config, features, fusion, graph, labels, memory, model (triage.py:16-22); *duplicates.open_groups* (:102) |
| vectordb | config, evaluation (vectordb.py:24-25); *retrieval_eval.per_query* (:222) |

### 7.2 Functions that write files

Source: grep for `to_parquet`, `to_csv`, `write_text`, `joblib.dump`, `pickle.dump`, `np.save`, `json.dump`,
`open(..., "w"/"a"/"wb")`, Qdrant `upload_collection` / `set_payload` / `delete_collection` / `create_collection`,
`mkdir` and `shutil` in orion_ew/*.py (no `shutil` call exists). Reads such as `open(path)` in ingest.py:72,
kg_impact.py:59, graph.py:289, model.py:278, features.py:258, feedback.py:39 are not writers. Bare `mkdir` lines are
folded into the function that writes the file.

Path constants (config.py:11-46, `HOME` = `ORION_HOME` env or the repo root): `C.ARTIFACTS` = artifacts/,
`C.OUTPUTS` = outputs/, `C.EVAL` = artifacts/eval/, `C.THESIS_OUT` = outputs/thesis/, `C.TUNING_OUT` = outputs/tuning/
(not written by any orion_ew/*.py file; only by orion_ew/tuning/). Module constants: `RESULTS` = outputs/thesis/results/
in 27 modules, `RES` in model_card (e.g. ablation.py:17, reports.py:15, vectordb.py:27, model_card.py:20-21 with
`OUT_MD` = outputs/thesis/model_card.md); monitoring `OUT` = outputs/monitoring/
(monitoring.py:26); vectordb `EMB, META, QDIR` = artifacts/ticket_embeddings.npy, artifacts/ticket_meta.parquet,
artifacts/qdrant/ (vectordb.py:28), `LINKS` = artifacts/ticket_links.parquet (:29); duplicates `CHOICE` =
artifacts/eval/b5_threshold.json (duplicates.py:27); metric_anomaly `DAYDAYS` =
artifacts/eval/b1_metric_anomaly_devicedays.parquet (metric_anomaly.py:35); logs `EVENTS, TEMPLATES` =
artifacts/log_events.parquet, artifacts/log_templates.parquet (logs.py:34).

"When" values: **daily `<step>`** = run_pipeline.py step list (run_pipeline.py:23-24); **regen** =
scripts/regenerate_results.py step list (regenerate_results.py:25-32); **analysis** = `python -m orion_ew.<module>`
(`__main__` block of that module).

| module.function (file:line) | File(s) written | When it runs |
|---|---|---|
| ablation.run (ablation.py:99) | outputs/thesis/results/ablation.csv | analysis; regen |
| ablation.write_md (ablation.py:156) | outputs/thesis/results/ablation.md | called by run (:100) |
| backtest.run (backtest.py:198-199) | outputs/thesis/results/backtest_{key}.csv, backtest.json | analysis; regen |
| backtest.write_md (backtest.py:263) | outputs/thesis/results/backtest.md | called by run (:201) |
| beyond_type.run (beyond_type.py:90) | artifacts/eval/m1_predictions.parquet | analysis |
| beyond_type.write_md (beyond_type.py:141) | outputs/thesis/results/m1_beyond_device_type.md | called by run (:94) |
| duplicates.run (duplicates.py:148-149) | outputs/thesis/results/grouping_duplicates.csv; artifacts/eval/b5_threshold.json | analysis |
| duplicates.write_md (duplicates.py:211) | outputs/thesis/results/grouping_duplicates.md | run (:151); `--report-only` (:236-241) |
| error_analysis.sheet (error_analysis.py:92) | outputs/labelling/m8_error_review.csv (built from `C.ROOT`, not `C.HOME`, error_analysis.py:22) | analysis |
| error_analysis.run (error_analysis.py:130) | outputs/thesis/results/m8_error_analysis.md | analysis |
| evaluation.run_report (evaluation.py:678-723) | {out_dir}/precision_at_k.csv, fleet_precision.csv, capacity.csv, reliability.csv, tiers.csv, model_vs_baselines.csv, recall_by_issue_type.csv, report.md; out_dir = CLI `--out` or `thesis_report_demo` relative to the working directory (evaluation.py:754, 805) | standalone CLI only (evaluation.py:813) |
| features.build_training_set (features.py:224) | artifacts/training_set.parquet (only when `write=True`, :180) | daily `features` |
| features.population_stats (features.py:251-252) | artifacts/population.json | daily `features` |
| feedback.record (feedback.py:30-31) | artifacts/feedback.jsonl (append) | dashboard device view (dashboard/views/device.py:208) |
| feedback_sim.run (feedback_sim.py:112-113) | outputs/thesis/results/feedback_sim_reviews.csv, feedback_sim.csv | analysis; regen |
| feedback_sim.write_md (feedback_sim.py:159) | outputs/thesis/results/feedback_sim.md | called by run (:114) |
| fleet_new_weeks.run (fleet_new_weeks.py:91, 118-119) | outputs/thesis/results/fleet_new_weeks.csv, .md, .json | analysis |
| frozen_eval.run (frozen_eval.py:163, 212) | artifacts/eval/m5_new_weeks_predictions.parquet; outputs/thesis/results/m5_frozen_new_weeks.md | analysis |
| graph.run (graph.py:184-196) | artifacts/patterns.parquet, kg_cases.parquet, kg_edges.parquet, knowledge_graph.pkl | daily `graph` |
| importance.run (importance.py:95-96) | outputs/thesis/results/permutation_importance.csv, permutation_importance_metrics.csv | analysis; regen |
| importance.write_md (importance.py:128) | outputs/thesis/results/permutation_importance.md | called by run (:100) |
| ingest.ingest_telemetry (ingest.py:188, 199) | artifacts/telemetry.parquet, devices.parquet | daily `ingest` only with `--refresh` or when the Parquet is missing (run_pipeline.py:35-37) |
| ingest.ingest_incidents (ingest.py:241) | artifacts/incidents.parquet | as above |
| ingest.ingest_extra (ingest.py:398) | artifacts/telemetry_extra.parquet | first use of the extra-table store (features.py:72-75) |
| issue_type.run (issue_type.py:93-97) | outputs/thesis/results/issue_type_selection.csv, issue_type_confusion.csv, issue_type.json | analysis; regen |
| issue_type.write_md (issue_type.py:133) | outputs/thesis/results/issue_type.md | called by run (:98) |
| kg_eval.run (kg_eval.py:90-92) | outputs/thesis/results/kg_nodes.csv, kg_edges.csv, kg_replication.csv (= `C.KG_REPLICATION`, read by graph.py:229-230 in the daily `graph` step) | analysis; regen |
| kg_eval.write_md (kg_eval.py:148) | outputs/thesis/results/kg.md | called by run (:93) |
| kg_examples.run (kg_examples.py:146, 184) | outputs/thesis/results/s4_kg_top_factors.csv, s4_kg_examples.md | analysis |
| kg_impact.read_versions (kg_impact.py:77) | artifacts/device_versions.parquet (cache, only if missing, :48-49) | first kg_impact / kg_examples run |
| kg_impact.run (kg_impact.py:191) | outputs/thesis/results/s4_implicated_factors.csv | analysis |
| kg_impact.write_md (kg_impact.py:241) | outputs/thesis/results/s4_kg_impact.md | called by run (:190) |
| kg_stats.write (kg_stats.py:330-331) | outputs/thesis/results/b4_kg_stats.md, b4_factor_tests.csv | called by run (:358) |
| kg_stats.run (kg_stats.py:363, 366-370) | artifacts/eval/b4_summary.json; **rewrites** the B4 section of outputs/thesis/results/s4_kg_impact.md and kg.md (files owned by kg_impact / kg_eval) | analysis |
| labels.train_text_model (labels.py:186) | artifacts/text_model.joblib | daily `labels` (labels.py:200) |
| labels.run (labels.py:197) | artifacts/incidents.parquet (overwrites the ingest output in place) | daily `labels` |
| linkability.run (linkability.py:96) | artifacts/eval/m3_predictions.parquet | analysis |
| linkability.write_md (linkability.py:143) | outputs/thesis/results/m3_linkability.md | called by run (:101) |
| log_anomaly.run (log_anomaly.py:307) | artifacts/log_anomaly_scores.parquet | analysis |
| log_anomaly.write_md (log_anomaly.py:470) | outputs/thesis/results/s2_log_anomaly.md | run (:308); `--report-only` (:325) |
| log_fusion.run (log_fusion.py:107) | artifacts/eval/s3_fusion_predictions.parquet | analysis |
| log_fusion.write_md (log_fusion.py:145) | outputs/thesis/results/s3_fusion.md | called by run (:108) |
| log_fusion.prospective (log_fusion.py:171) | artifacts/eval/s3_fusion_prospective_predictions.parquet | analysis `--prospective` (:256) |
| log_fusion.write_prospective (log_fusion.py:251) | outputs/thesis/results/s3_fusion_prospective.md | called by prospective (:172) |
| log_lstm_grid.write (log_lstm_grid.py:319, 322) | outputs/thesis/results/s2_b3_sections.md; **rewrites** the tail of s2_log_anomaly.md (owned by log_anomaly) | called by run (:339) |
| log_lstm_grid.run (log_lstm_grid.py:338) | artifacts/eval/b3_lstm_grid.json | analysis |
| logs.run (logs.py:221-222) | artifacts/log_events.parquet, log_templates.parquet | analysis |
| logs.write_md (logs.py:259) | outputs/thesis/results/s1_log_templates.md | called by run (:223) |
| memory.run (memory.py:544-545) | artifacts/root_cause_memory.joblib, root_cause_cases.parquet | daily `memory` |
| metric_anomaly.crit_part (metric_anomaly.py:222) | artifacts/eval/b1_metric_anomaly_devicedays.parquet (unless `reuse`, :193) | analysis (run, :288) |
| metric_anomaly.write (metric_anomaly.py:279-280) | outputs/thesis/results/b1_anomaly_fusion.md; artifacts/eval/b1_thresholds.json | called by run (:289) |
| metric_anomaly.fusion (metric_anomaly.py:354-355) | **rewrites** the tail of outputs/thesis/results/b1_anomaly_fusion.md; b1_anomaly_fusion_optional.csv | analysis `--fusion` (:362-363) |
| model_card.build (model_card.py:175-176) | artifacts/model_card.json (overwrites the card model.run wrote) | daily `card` (only if 4 thesis reports exist, run_pipeline.py:63-69); regen |
| model_card.render (model_card.py:257) | outputs/thesis/model_card.md | daily `card`; regen |
| model.export_predictions (model.py:177, 186) | artifacts/eval/{last-week}_predictions.parquet (name from the last training week, :176), artifacts/eval/oof_predictions.parquet | daily `model` (model.py:235) |
| model.run (model.py:251, 267-268) | artifacts/model.joblib, artifacts/model_card.json | daily `model` |
| monitoring.run (monitoring.py:130-138) | outputs/monitoring/daily_alerts.csv, feature_psi.csv, score_drift.csv, freshness.csv, calibration_reliability.csv, summary.json | daily `monitoring`; regen |
| monitoring.write_md (monitoring.py:220) | outputs/monitoring/report.md | called by run (:139) |
| outcomes.fleet_scores (outcomes.py:59) | artifacts/eval/b8_daily_scores.parquet (cache, only if missing, :33-34) | analysis (run, :172) |
| outcomes.run (outcomes.py:198, 202, 238) | outputs/thesis/results/outcomes_lead_time.csv, outcomes_cusum_lead.csv, outcomes.md | analysis |
| predict.run (predict.py:154, 162) | artifacts/alerts.parquet, shap_alerts.parquet | daily `predict` |
| reports._save (reports.py:31) | outputs/thesis/results/{name}.csv (rq1_*, capacity, stability, lead_time) | called by the functions below |
| reports.rq1_core (reports.py:151, 193) | outputs/thesis/results/rq1_core.json, rq1_core.md (+ 9 rq1_*.csv via _save, :113-135) | **daily `card`** (run_pipeline.py:60); regen |
| reports.capacity (reports.py:225) | outputs/thesis/results/capacity.md (+ capacity.csv, :214) | daily `card` only if capacity.csv is missing (run_pipeline.py:61-62); regen |
| reports.stability (reports.py:251) | outputs/thesis/results/stability.md (+ .csv, :243) | regen |
| reports.lead_time (reports.py:294) | outputs/thesis/results/lead_time.md (+ .csv, :282) | regen |
| reports.learning_curve (reports.py:336-337, 351) | outputs/thesis/results/learning_curve.csv, learning_curve_runs.csv, learning_curve.md | regen |
| retrieval_eval.run (retrieval_eval.py:117, 119) | outputs/thesis/results/retrieval.csv, retrieval_paired.csv | analysis |
| retrieval_eval.write_md (retrieval_eval.py:167) | outputs/thesis/results/retrieval.md | called by run (:120) |
| root_cause_eval.run (root_cause_eval.py:93, 97-98) | outputs/thesis/results/root_cause_confusion_{mode}.csv, root_cause_significance.csv, root_cause_per_cause.csv | analysis; regen |
| root_cause_eval.write_md (root_cause_eval.py:138) | outputs/thesis/results/root_cause.md | called by run (:99) |
| shapley.run (shapley.py:102, 111) | outputs/thesis/results/shap_agreement.csv, shap_signals.csv | **daily `shapley`**; regen |
| shapley.write_md (shapley.py:167) | outputs/thesis/results/shap_agreement.md | called by run (:112) |
| text_eval.write (text_eval.py:200-201) | outputs/thesis/results/text_eval.md, text_eval_errors.csv | called by run (:210) |
| triage.run (triage.py:116) | artifacts/triage.parquet | daily `triage` |
| vectordb.ticket_links (vectordb.py:52) | artifacts/ticket_links.parquet | via build (:76, 93) and refresh_links (:103) |
| vectordb.build (vectordb.py:79-80) | artifacts/ticket_embeddings.npy, ticket_meta.parquet (+ Qdrant via index, :82) | daily `vectordb` only when no index exists (:121) |
| vectordb.refresh_links (vectordb.py:108) | artifacts/ticket_meta.parquet | daily `vectordb` (:144) |
| vectordb.upsert_new (vectordb.py:141-167) | artifacts/ticket_embeddings.npy (append), ticket_meta.parquet; Qdrant `set_payload` / `upload_collection` in artifacts/qdrant/ | daily `vectordb` (run_pipeline.py:51) |
| vectordb.index (vectordb.py:182-191) | artifacts/qdrant/ (`delete_collection` + `create_collection` + full upload) | via build (:82) |
| vectordb.export_groups (vectordb.py:394, 408) | outputs/labelling/group_check_50.csv | called by run (:409) |
| vectordb.run (vectordb.py:404, 407) | outputs/thesis/results/vectordb_retrieval.csv, grouping.csv | analysis |
| vectordb.write_md (vectordb.py:462) | outputs/thesis/results/grouping.md | called by run (:410) |
| vectordb.threshold_curve (vectordb.py:525) | outputs/thesis/results/grouping_threshold.csv | analysis `--threshold-curve` (:573) |
| vectordb.write_threshold_md (vectordb.py:568) | outputs/thesis/results/grouping_threshold.md | called by threshold_curve |

Writers outside artifacts/ and outputs/ (listed for completeness, not counted above): acquire.control_hosts
(acquire.py:233) -> data/bq/control_hosts.json; acquire.run (acquire.py:257-284) -> data/bq/serial_map.parquet,
hosts.json, part_*.parquet, telemetry_{group}.parquet, devices.parquet; anonymise._salt (anonymise.py:20) ->
.secrets/anon_salt (repo root). Total: **85** writer functions into artifacts/ / outputs/ (84 with a fixed path plus
evaluation.run_report with a caller-chosen folder), 3 more outside.

**Thesis result files overwritten by the daily pipeline** (`python run_pipeline.py`, no flags):

1. `shapley` step -> shapley.run rewrites outputs/thesis/results/shap_agreement.csv, shap_signals.csv,
   shap_agreement.md from **today's** alerts (shapley.py:73, 102-111, 167). The thesis Shapley table changes every day.
2. `card` step -> reports.rq1_core rewrites rq1_core.json, rq1_core.md and nine rq1_*.csv (reports.py:113-135,
   151, 193) from the predictions model.export_predictions just rewrote (model.py:177-186). Each retrain on new
   data moves the RQ1 headline numbers; the locked-week figures in the thesis are not protected.
3. `card` step -> model_card.run rewrites outputs/thesis/model_card.md and artifacts/model_card.json
   (model_card.py:175-176, 257), when backtest.json, lead_time.csv, stability.csv and
   permutation_importance_metrics.csv exist (run_pipeline.py:63-69).
4. `model` step -> artifacts/eval/{week}_predictions.parquet and oof_predictions.parquet (model.py:177-186), the
   inputs of every RQ1 report.
5. `card` step -> reports.capacity only on a fresh install (capacity.csv missing, run_pipeline.py:61-62).

Two writers own the same file: model.run (model.py:267-268) and model_card.build (model_card.py:175-176) both write
artifacts/model_card.json; the second wins in a full run. Three research functions edit result files that another
module generates (kg_stats.run :366-370, log_lstm_grid.write :322, metric_anomaly.fusion :354); re-running the owning
module drops or re-adds those sections depending on order.

### 7.3 Where randomness is used

Source: grep for `np.random`, `default_rng`, `RandomState`, `random_state`, `RANDOM_STATE`, `SEED`, `.sample(`, `rng.`,
`permutation`, `shuffle`, `torch.manual_seed`, `torch.randperm`, `train_test_split`, `GroupShuffleSplit`, `KFold`,
`StratifiedKFold`, `IsolationForest`, `ExtraTrees`, `RandomForest`, `TargetEncoder`, `PCA(`, `TruncatedSVD`,
`LocalOutlierFactor`, `LinearSVC`, `n_jobs` in orion_ew/*.py. Text-only hits (docstrings, report strings such as
"bootstrap") are dropped. Deterministic estimators (lbfgs `LogisticRegression` in baselines.py:24, calibration.py:42,
160, fusion.py:88-188, memory.py:279-382; `GaussianNB`, `KNeighborsClassifier`, `DummyClassifier`, NB / Ridge text
models in estimators.py) have no random state and are not listed. A consumer that reuses an `rng` made elsewhere is
cited on the line that creates the `rng`.

Seed sources: `config.RANDOM_STATE = 42` (config.py:48); `evaluation.SEED` = `config.RANDOM_STATE`, or a hard-coded
42 when evaluation.py runs standalone (evaluation.py:62-65); `RS = C.RANDOM_STATE` copied **at import time** in
estimators.py:25 and memory.py:37.

| file:line | What is random | Seed source |
|---|---|---|
| backtest.py:109-112 | stratified bootstrap of every backtest statistic (`assess`) | C.RANDOM_STATE |
| baselines.py:20 | "Random" baseline score | C.RANDOM_STATE |
| beyond_type.py:43-45 | within-device-type bootstrap (`boot_within`, reused by kg_impact, linkability) | C.RANDOM_STATE |
| calibration.py:113 | `StratifiedKFold(shuffle=True)` inner out-of-fold scores for cut-offs (`inner_oof`, daily `model`) | C.RANDOM_STATE (read at call) |
| calibration.py:218-221 | bootstrap-median cut-off method (`cutoffs`) | C.RANDOM_STATE |
| calibration.py:240-245 | bootstrap spread of thresholds (`threshold_spread`) | C.RANDOM_STATE |
| duplicates.py:118 (used :87, :100; vectordb.py:482) | bootstrap over groups; shuffled-group random baseline | C.RANDOM_STATE |
| error_analysis.py:39-42 | sample of true negatives for the review sheet | C.RANDOM_STATE |
| estimators.py:39, 47, 51, 56, 60, 71, 80, 96, 102 | SGD, Decision Tree, Random Forest, **Extra Trees (production predictor)**, HistGB, LightGBM, XGBoost, Passive Aggressive; forests with `n_jobs=-1` | `RS` = C.RANDOM_STATE frozen at import (estimators.py:25), copied by `clone` (:139) |
| estimators.py:33 | `LogisticRegression(solver="liblinear")` predictor candidate | **NONE** (primal solver, dual=False: deterministic) |
| estimators.py:36 | `LinearSVC(dual="auto")` predictor candidate | **NONE** (dual coordinate descent shuffles with the global RNG when the dual is chosen) |
| estimators.py:94 | `LinearSVC(dual="auto")` text-model candidate on TF-IDF (more features than rows, so dual is likely) | **NONE** |
| estimators.py:154 | `CalibratedClassifierCV(cv=3)` for margin-only models | **NONE** (integer cv = unshuffled folds: deterministic) |
| estimators.py:171 | `TargetEncoder` cross-fit fold shuffle for profile columns | C.RANDOM_STATE (read at call) |
| evaluation.py:134-151 | `bootstrap_ci` (stratified or plain) | evaluation.SEED (default arg) |
| evaluation.py:240-245 | `paired_bootstrap` | evaluation.SEED |
| evaluation.py:261 | random tie-break in `_desc_order` (precision@k ranking) | evaluation.SEED |
| evaluation.py:352-355 | bootstrap in `precision_at_capacity` | evaluation.SEED |
| evaluation.py:493 | `StratifiedKFold(shuffle=True)` in `weekday_leak_check` | evaluation.SEED |
| evaluation.py:734-751 | synthetic demo data + `df.sample(frac=1)` | hard-coded 7 (`_synthetic(seed=7)`, :732) |
| evaluation.py:758-790 | extra synthetic demo data in `run_demo` | hard-coded 1 |
| features.py:200-201 | reference dates of control devices (drawn from the positives' dates), daily `features` | C.RANDOM_STATE |
| feedback_sim.py:64 | 3 negatives dropped per shuffle k | C.RANDOM_STATE + 100 + k |
| feedback_sim.py:84-86 | stratified bootstrap | C.RANDOM_STATE |
| frozen_eval.py:52-54 | control reference dates for the new-week evaluation | C.RANDOM_STATE |
| frozen_eval.py:136 | `C.RANDOM_STATE = seed0 + k` for 3 seed-averaged D11 runs (`d11_check`) | C.RANDOM_STATE + k (see flag 1) |
| fusion.py:202-203 | `HistGradientBoostingClassifier` stack (`GBMStack`) | hard-coded 42 |
| importance.py:39-43 | permutation shuffles (also run in the daily `model` step, model.py:213-214, 243) | C.RANDOM_STATE (default arg, bound at definition) |
| issue_type.py:33-34 | Extra Trees issue-type classifier | C.RANDOM_STATE |
| issue_type.py:37 | multiclass `TargetEncoder` | C.RANDOM_STATE |
| kg_impact.py:197-200 | sample of example rows (`chains`) | C.RANDOM_STATE |
| labels.py:159 | `GroupShuffleSplit` (`strict_template_auc`) | C.RANDOM_STATE |
| labels.py:175 | `train_test_split` text model (daily `labels`) | C.RANDOM_STATE |
| labels.py:177 | `GroupShuffleSplit` text model (daily `labels`) | C.RANDOM_STATE |
| log_anomaly.py:116-125 | LSTM weight initialisation (`torch.manual_seed` before `nn.Embedding/LSTM/Linear`) | C.RANDOM_STATE (default arg) |
| log_anomaly.py:143-145 | `torch.randperm` batch order | `torch.Generator().manual_seed(C.RANDOM_STATE)` |
| log_anomaly.py:226-231 | device bootstrap (`boot_ci`) | C.RANDOM_STATE (new rng per call) |
| log_anomaly.py:254 | `joblib.Parallel(n_jobs=6)` over methods | **NONE** (each task builds its own seeded rng; results come back in input order: deterministic) |
| log_anomaly.py:269 | PCA | C.RANDOM_STATE |
| log_anomaly.py:271 | Isolation Forest | C.RANDOM_STATE |
| log_anomaly.py:273 | 20,000-row subsample for LOF | C.RANDOM_STATE |
| log_anomaly.py:274 | `LocalOutlierFactor(novelty=True)` | **NONE** (no random_state parameter; deterministic on the seeded subsample) |
| log_anomaly.py:361-366 | device bootstrap (`boot_prf`) | C.RANDOM_STATE |
| log_anomaly.py:389 | `joblib.Parallel(n_jobs=6)` over methods | **NONE** (as :254: deterministic) |
| log_lstm_grid.py:52-62 | LSTM weight initialisation | C.RANDOM_STATE (default arg) |
| log_lstm_grid.py:75-80 | sampling of training windows | C.RANDOM_STATE |
| log_lstm_grid.py:87-89 | `torch.randperm` batch order | seeded `torch.Generator` (C.RANDOM_STATE) |
| log_lstm_grid.py:258 | PCA | C.RANDOM_STATE |
| memory.py:163 | whitened PCA | `RS` (memory.py:37, import time) |
| memory.py:179-180, 217-218 | Random Forest (`n_jobs=-1`) | `RS` |
| memory.py:198 | `NeighborhoodComponentsAnalysis` | `RS` |
| memory.py:282, 286, 289 | RF / Extra Trees / HistGB candidates | `RS` |
| memory.py:339 | `TruncatedSVD` | `RS` |
| memory.py:343 | HistGB | `RS` |
| memory.py:378 | `StratifiedKFold(shuffle=True)` for stacking | `RS` |
| metric_anomaly.py:51 | Isolation Forest (`Detectors.fit`) | C.RANDOM_STATE |
| metric_anomaly.py:52 | PCA | C.RANDOM_STATE |
| outcomes.py:58 | "random" baseline score | C.RANDOM_STATE |
| outcomes.py:175 (used :110, :138) | bootstrap of median lead time; random control days | C.RANDOM_STATE |
| reports.py:317-318 | learning-curve training subsets | C.RANDOM_STATE + k |
| retrieval_eval.py:74 (used :53, :112) | random-ranking baseline; bootstrap over queries | C.RANDOM_STATE |
| retrieval_eval.py:127-139 | paired bootstrap | C.RANDOM_STATE |
| root_cause_eval.py:36-39 | macro-F1 bootstrap (`boot_f1`) | C.RANDOM_STATE |
| shapley.py:30-38 | Shapley permutation sampling (also daily via predict.py:156-160) | C.RANDOM_STATE (default arg) |
| shapley.py:54 | background sample of clean devices | C.RANDOM_STATE |
| text_eval.py:207 (used :63, :118) | bootstrap; sample of wrong predictions | C.RANDOM_STATE |
| vectordb.py:227 (used :228, :244-245, :261, :270) | query sample; two random-ranking baselines; bootstrap | C.RANDOM_STATE |
| vectordb.py:389 | sample of 50 groups for manual checking | C.RANDOM_STATE |
| vectordb.py:497 (used :508, :482) | shuffled-group baseline; purity bootstrap | C.RANDOM_STATE |

Totals: **69** randomness sites (table rows); **7** with no seed (estimators.py:33, 36, 94, 154; log_anomaly.py:254, 274, 389).
Of these only estimators.py:36 and :94 can give different results on identical input, and only when a `LinearSVC`
candidate is fitted (tuning), not with the production config (Extra Trees predictor, logistic-regression text model
in artifacts/tuned_params.json). No torch call runs without `torch.manual_seed`; both LSTMs run on CPU.

Flags:

1. **The D11 seed loop does not change the model seed.** frozen_eval.py:136 sets `C.RANDOM_STATE = seed0 + k`, but
   the Extra Trees `random_state` was copied into `estimators.RS` at import (estimators.py:25) and `clone` keeps it
   (estimators.py:139). Only the profile `TargetEncoder` (estimators.py:171) sees the new seed. The three
   "seed-averaged" runs therefore differ only in the encoder folds, not in the trees. The same applies to every
   default argument `seed=C.RANDOM_STATE` (importance.py:39, shapley.py:30, log_anomaly.py:116,
   log_lstm_grid.py:52) and to evaluation.SEED, all bound once at import / definition.
2. **Fixed seed, moving data.** Every daily-pipeline draw is seeded (features.py:200, calibration.py:113,
   estimators.py, labels.py:175-177, memory.py, shapley.py:30-54), so the same inputs give the same outputs. But a
   seeded draw is only reproducible for the same rows in the same order: one more ticket or control device shifts
   every later control reference date (features.py:200-201), every encoder / calibration fold and every tree. The
   code says so itself (feedback_sim.py:140-141), and the regen changelog quotes retrain noise of up to 0.014 fleet
   ROC-AUC from dropping 3 rows (scripts/regenerate_results.py, `changelog` reason text).
3. Two hard-coded seeds bypass config: fusion.py:203 (`random_state=42`) and the demo data in evaluation.py:732
   (7) and :758 (1). Changing `config.RANDOM_STATE` does not move them.
4. Parallel code is order-safe: forests use `n_jobs=-1` with a fixed `random_state`, and the two
   `joblib.Parallel` calls create one seeded rng per task (log_anomaly.py:226, 254, 389).


