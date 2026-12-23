# Tier 2 options: what the code supports (read only; nothing was run, tested, snapshotted or changed for this note)

## 1. `results/_trim.json`
- Path: `src/ew/core/paths.py:350-352`. Written only by `make plan`, at the end (`src/ew/orchestrate/plan.py:264-266`), and only when the estimate is over the budget (`trim["dropped"]` non-empty).
- Format (`plan.py:201-209`, `trim_to_budget` at `plan.py:149`): `{"<contest>": [{"candidate": "<name>", "params": {<the setting's params>}}, ...]}`.
- Read only by `steps.make` when the mode starts with "run" (`src/ew/orchestrate/steps.py:70-75`), through `plan.apply_trim` (`plan.py:201-215`): in a copy of the contest config, every **explicit** setting (`c["settings"]`) whose candidate and params match an entry gets `tier = 2`. A missing file or an unlisted contest changes nothing.
- It cuts only the **Tier of Tier-1 settings** (Tier 1 -> Tier 2). It does not touch folds, scales, seeds or Tier-2 settings, and cannot remove a setting. So it cannot cap Tier 2; written by hand it can only make Tier 2 larger and Tier 1 smaller. The built-in trim order is a fixed list of six items (`project.yaml: trim_order`, `plan.py:_is` ~110-125).
- Hashes: no change. `config_hash` removes every `tier` flag (`src/ew/core/hashing.py:118-135`) and the YAML file itself is not edited (the demotion is in a copy), so `code_hash` (`hashing.py:67-110`, which reads the YAML file bytes) is unchanged. Stored rows stay current.

## 2. `ew run` / `make run` flags
- `Makefile:25-26`: `caffeinate -i .venv/bin/python -m ew run --tier $(TIER)`. Parser (`src/ew/__main__.py:262-269`): positional `stage`, `--gate`, `--rebuild`, `--reuse-checks` (these three belong to the data commands), `--tier N` (default 1), `--only CONTEST...`. `cmd_run` (`__main__.py:216-222`) uses only `tier` and `only`.
- No `--scale`, `--fold`, `--seed`, `--max-jobs` or `--time-limit`. The engine has `max_seconds` (`src/ew/contest/runner.py:287-299`, jobs after it become `trimmed`) and `folds=` (`runner.py:287`, used by the plan probe) but `run_all.run` passes neither (`run_all.py:56` calls `steps.run_one(name, "run", tier=t, log=log)`).
- So without editing a contest YAML you can limit a run only by contest (`--only`) and by tier (`--tier`, plus hand-stopping and resuming). One fold, one scale or the first N settings cannot be chosen from the command line. Scale and fold lists come from `project.yaml` (`scales`, `weeks`) and the contests' `scales` blocks.

## 3. What is in the row hash and the job key
- Job key (`hashing.py:138-164`): contest, candidate, **that setting's params**, variant, fold, seed, scale, frame hash, code hash, config hash. Run id and stage are not in it.
- `config_hash` (`hashing.py:127-135`): the project YAML without `config_hash_ignore` keys, plus the **whole parsed contest YAML** without Tier flags. `code_hash` (`hashing.py:67-110`): the candidate's own source file, `ew/core/*.py`, `ew/contest/*.py`, and the **whole contest YAML file** (bytes).
- Consequence: adding a setting or a candidate, or editing any value or comment, in a contest YAML changes the config hash and the code hash of **every** setting of that contest, so all its stored rows are stale (kept, never counted; `ew/contest/current.py`). Other contests are not affected. An edit of a candidate's source file stales the rows of the candidates that use that file (for example `families.py`: every predictor family); the imported algorithm modules are not hashed (OQ-77).

## 4. Running Tier 2 in stages without editing configs
What `make run TIER=2` does (`run_all.py` `schedule`, `steps.py`):
- predictor (`steps.py:143-152`): Tier 1 via `run_two_stages` (`runner.py:408-468`: all Tier-1 settings at dev on all 4 folds -> `select_finalists` -> finalists at full -> 2 extra seeds for the best 3 -> the rest of any family whose dev winner was not its full winner), then **every Tier-2 setting at full scale on all 4 folds** (`steps.py:150-151`).
- gap, window, fusion, addons (`steps.py:99-114, 133-141, 155-171`): every setting up to the tier at dev and again at full, all folds. Detectors, generic ticket contests, extras: every setting up to the tier at full scale (`steps.py:117-131, 216-222`).
- (a) all Tier 2 on one fold at dev: **not supported** (no fold or scale option; the plan probe's `folds=` is not exposed).
- (b) keep the top fraction per family: **only for Tier 1 of the predictor**, by scale, not by fold: `select_finalists` (`selector.py:109-136`) keeps the best 2 per family (+ those within 0.006, up to 4, + the reference) from the full 4-fold dev table (`runner.py:420-430`). Not applied to Tier 2.
- (c) survivors on all four folds: the finalist stage does that for Tier 1 of the predictor (stage 2 at full, 4 folds). There is no survivor stage for Tier 2.

## 5. The selector with unequal folds
`setting_table` (`src/ew/contest/selector.py:56-100`) averages over the folds a setting has (`fold_scores` only holds folds with an ok row, line 94; `mean_metric = sum/len`, line 96). There is no check that every setting has all folds: a setting with one fold is ranked on that one fold's score, next to settings with four, so it is **not compared fairly and not ignored**; it does not fail. The switching and add-on rules count only common folds (`_folds_better`, `selector.py:157-160`), so a one-fold setting cannot pass "better on 3 of 4" against a reference. `pick_winner` (`selector.py:163-196`) and `select_finalists` do use the raw mean.

## 6. A run stopped by hand
Unstarted jobs are simply absent: nothing writes a "not run" row. `trimmed` rows exist only when `max_seconds` is set (`runner.py:299, 353`), which `make run` never does. Traces: `results/_status.json` keeps the last state ("running"), `results/_runs/<id>.json` has `finished: null` (`runner.py:_write_run_record`), `results/_progress.json` shows the contest as running. `make doctor` and `make audit` list the absent jobs as **missing** for the scales that have rows and whose settings are known from the YAML (`src/ew/orchestrate/audit.py:57-76`, `doctor.py:39-41`); the predictor's full-scale finalists, A+B and macs are `not_checked` (`audit.py:63-65`). The report (`reports/tables/status_counts.csv`) counts stored rows only; missing jobs do not appear in it.

## 7. Hours, from the plan's probe rows measured so far (19:12; 5 contests fully probed, the predictor's dev scale and 2 of its 34 full-scale probes)
Method: for each candidate `t = a + b*units` fitted on its probe rows (fold W36) for the scale (`plan.fit_line`, `plan.units`), summed over the settings of the tier, times the folds (4) of the scale. Column 1 = all Tier-1 settings at dev x 4 folds (only contests with a dev flag; the others have no dev stage). Column 2 = Tier-1 finalists at full: min(3, settings) per candidate at the candidate's mean full time x 4 folds (without the 2 extra seeds of the best 3, which the plan adds); for contests without a dev flag every Tier-1 setting at full x 4 folds. Column 3 = all Tier-2 settings at dev x ONE fold.
| contest | T1 at dev, 4 folds (h) | T1 finalists at full (h) | T2 at dev, 1 fold (h) | status of the numbers |
|---|---|---|---|---|
| gap | 0.29 | 0.34 | 0.14 | measured at dev and full |
| window | 0.21 | 0.31 | 0.40 | measured at dev and full |
| metric_detectors | no dev stage | 3.30 | 7.95 | full probes only; dev time guessed as full / 2.43 |
| log_detectors | no dev stage | 0.38 | 0.53 | same guess |
| seq_detectors | no dev stage | 0.18 | 0.28 | same guess |
| predictor | 8.32 | 10.94 | 45.95 | dev measured for 34 probes; full = dev x 2.43 (guess) for all but 2 families; 2 families not timed, given the mean of the timed ones |
| fusion, addons, learning_curve, a_plus_b, calibration, lists, macs, extras, label, fix, issue_type, vectordb, retrieval, duplicates, kg | - | - | - | not timed yet (the probe is still running; fusion and A+B cannot be timed before detector scores exist) |
Guessed: the dev/full ratio 2.43 (the median over the 4 candidates that have both, matching 440,000 against 181,000 rows); that a Tier-2 setting costs what its candidate's fitted line says (a setting that differs in kind, such as elasticnet with saga instead of liblinear, a 1000-tree CatBoost, or an MLP of 3 layers, may cost much more); that the first and most expensive Tier-1 probes bracket the candidate. The totals of the timed rows are about 8.8 h (T1 dev), 15.4 h (T1 finalists at full) and 55 h (T2 at dev, one fold); the Tier-1 totals are lower bounds, because 15 contests are missing.

## Which Tier 2 strategies the code supports now
- (A) run everything: yes (`make run TIER=2`; resumable; all folds; the predictor's Tier 2 at full scale, others at dev and full).
- (B) staged halving on one fold, then survivors: no. Halving exists only for Tier 1 of the predictor and only across scales (dev, all folds -> finalists at full).
- (C) cap by family (top N by a simple rule): not for Tier 2; `select_finalists` does it for Tier 1 of the predictor only. `_trim.json` cannot cap Tier 2.
- (D) other: run Tier 2 contest by contest with `--only` and stop by hand (resume skips stored jobs; the selector then ranks whatever folds are stored, section 5).
