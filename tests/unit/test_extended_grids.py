"""EXTENDED_GRIDS tests (read-only apart from temporary folders): the first plan's settings are unchanged, no duplicate settings, every setting of every contest builds and fits on a tiny
synthetic table (or is reported partial / skipped with its reason), the counts of the code equal settings.csv and the PLAN table, the new families store complete rows through the
engine, the parameter edge cases, the grid-block expansion, the packages, and the `edge_winners` report table. No real data, results or models are used."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ew.contest.candidate import Skip
from ew.contest.grid import expand_grid
from ew.core import config
from ew.predictor import contests, families, more
from tests.fixtures import synthetic_checks
from tests.fixtures.synthetic_fit import check, check_family, synthetic_table

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = json.loads((ROOT / "tests" / "fixtures" / "original_settings.json").read_text())
ORDER = [e["contest"] for e in config.load_project_config()["run_order"]]
ALLOWED_SKIPS = ("package '", "no training: reads the saved predictions", "uses the fix-classifier winner", "no Qdrant server")
ALLOWED_PARTIAL = ("the frame itself is built from the data store", "the group's columns are read from the data store", "detector-score columns are read",
                   "the grouping column is read from the registry")


def canon(params):
    return json.dumps(params, sort_keys=True, default=str)


def grid(contest):
    return expand_grid(config.load_contest_config(contest))


# ------------------------------------------------------------------------------------------------ (d) the first plan is unchanged
@pytest.mark.parametrize("contest", ORDER)
def test_the_first_plans_settings_are_unchanged(contest):
    """Per candidate, the first settings are the first plan's, with the same parameters, Tier, reference flag and simplicity rank; candidates keep their order."""
    if contest not in ORIGINAL:
        pytest.skip("a contest added after the first plan (STEP 3B: ticket_triage, PLAN 8.6 Tier 2): it has no first-plan settings to keep")
    if contest == "issue_type":
        pytest.skip("deliberately changed in PREPLAN step 1 to PLAN 8.3 (forest + logistic at C 0.1, 1, 10, no profile-code variant): test_issue_type_grid_matches_plan_8_3")
    now = grid(contest)
    by = defaultdict(list)
    for s in now:
        by[s.candidate_name].append(s)
    first = defaultdict(list)
    for s in ORIGINAL[contest]["settings"]:
        if contest == "window" and s["params"].get("window_days") == 180:
            continue                                  # ROUNDS step 0: the 180-day window is not testable (readings start on 2025-09-08); the other first settings keep their order
        first[s["candidate"]].append(s)
    assert set(first) <= set(by)
    for cand, lst in first.items():
        assert len(by[cand]) >= len(lst), f"{contest}/{cand} lost settings"
        for i, o in enumerate(lst):
            x = by[cand][i]
            assert (x.params, x.tier, x.reference, x.simplicity_rank) == (o["params"], o["tier"], o["reference"], o["simplicity_rank"]), f"{contest}/{cand}[{i}] changed"
    assert [s.reference for s in now if s.reference] == [True] * sum(o["reference"] for o in ORIGINAL[contest]["settings"]), "a new reference setting appeared"


def test_the_predictor_keeps_393_first_plan_settings_87_in_tier_1_and_one_reference():
    now = grid("predictor")
    first = [s for s in now if s.candidate_name in ORIGINAL["predictor"]["candidates"]]
    orig = ORIGINAL["predictor"]["settings"]
    assert len(orig) == 393 and sum(o["tier"] == 1 for o in orig) == 87
    assert len(first) > 393 and sum(1 for s in now if s.reference) == 1
    ref = [s for s in now if s.reference][0]
    assert (ref.candidate_name, ref.params) == ("random_forest", {"n_estimators": 400, "max_depth": None, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced",
                                                                   "profile_codes": False})


def test_issue_type_grid_matches_plan_8_3():
    st = grid("issue_type")
    models = config.load_contest_config("issue_type")["study"]["models"]
    got = sorted((s.candidate_name, models[s.params["model"]]["family"], models[s.params["model"]]["params"].get("C")) for s in st)
    assert got == sorted([("issue_forest", "random_forest", None), ("issue_logistic", "logistic_regression", 0.1), ("issue_logistic", "logistic_regression", 1.0),
                          ("issue_logistic", "logistic_regression", 10.0)])
    assert not any("profile_codes" in s.params for s in st) and sum(s.reference for s in st) == 1 and all(s.tier == 1 for s in st)
    assert models["random_forest"]["params"] == {"n_estimators": 400, "min_samples_leaf": 5, "class_weight": "balanced"}
    assert all(models[k]["params"]["class_weight"] == "balanced" for k in models)


def test_new_settings_of_an_existing_candidate_are_tier_2_and_a_new_candidate_has_tier_1_settings():
    for contest in [c for c in ORDER if c != "issue_type" and c in ORIGINAL]:                 # a contest added after the first plan (ticket_triage) has no first-plan candidates
        old = {s["candidate"]: sum(1 for x in ORIGINAL[contest]["settings"] if x["candidate"] == s["candidate"]) for s in ORIGINAL[contest]["settings"]}
        seen = Counter()
        for s in grid(contest):
            seen[s.candidate_name] += 1
            if s.candidate_name in old and seen[s.candidate_name] > old[s.candidate_name]:
                plan_tier1 = contest == "addons" and s.params.get("group") in ("health_smart", "health_battery")          # STEP 3C 10e: PLAN 4.4 names the disk-health and battery groups in Tier 1
                assert s.tier == 2 or plan_tier1, f"{contest}/{s.candidate_name}: a new setting of a first-plan candidate is Tier 1"
        cfg = config.load_contest_config(contest)
        family_of = {c["name"]: c.get("family", c["name"]) for c in cfg["candidates"]}
        old_families = {family_of[c] for c in old}
        earlier_study = {c["name"] for c in cfg["candidates"] if c.get("origin") or any(b.get("origin") for b in c.get("grids") or [])}      # STEP 3B item 1: "the rest of the 1,933-setting v4 study" is Tier 2 by PLAN 8.2
        for cand in {s.candidate_name for s in grid(contest)} - set(old) - earlier_study:
            tiers = [s.tier for s in grid(contest) if s.candidate_name == cand]
            if contest == "a_plus_b" or family_of[cand] in old_families:        # the A+B contest has no Tier 1 at all (full scale only); its entries mirror the predictor's families                  # a new design of a family the first plan already had (for example a list size): Tier 2
                continue
            assert 1 in tiers, f"{contest}/{cand}: a new family with no Tier 1 setting"
            if len(tiers) >= 3:
                assert 1 <= tiers.count(1) <= 6, f"{contest}/{cand}: {tiers.count(1)} Tier 1 settings (3 to 6 expected)"


# ------------------------------------------------------------------------------------------------ (b) no duplicates
@pytest.mark.parametrize("contest", ORDER)
def test_no_duplicate_parameter_combinations(contest):
    seen = {}
    for s in grid(contest):
        k = (s.candidate_name, canon(s.params))
        assert k not in seen, f"{contest}/{s.candidate_name}: duplicate parameters {s.params}"
        seen[k] = 1


def test_setting_ids_of_settings_csv_are_unique_and_follow_the_grid_order():
    rows = list(csv.DictReader((ROOT / "docs" / "parameters" / "settings.csv").open(encoding="utf-8")))
    assert len({r["setting_id"] for r in rows}) == len(rows)
    for contest in ORDER:
        if contest == "a_plus_b":
            continue                                                  # its rows are the real settings, not the YAML placeholders (test_a_plus_b_rows_are_the_real_settings)
        mine = [r for r in rows if r["contest"] == contest]
        assert [(r["candidate"], r["params_json"]) for r in mine] == [(s.candidate_name, json.dumps(s.params, sort_keys=True, default=str)) for s in grid(contest)]


# ------------------------------------------------------------------------------------------------ (a) every setting builds and fits
@pytest.fixture(scope="module")
def fit_results():
    """{contest: [(candidate, params, status, reason)]}: one synthetic fit of every setting (about two minutes in all)."""
    import warnings
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for contest in ORDER:
            cfg = config.load_contest_config(contest)
            rows = []
            for s in expand_grid(cfg):
                try:
                    st, why = check(contest, s.candidate_name, s.params, cfg)
                except Exception as exc:                                                        # noqa: BLE001
                    st, why = "FAILED", f"{type(exc).__name__}: {str(exc)[:200]}"
                rows.append((s.candidate_name, s.params, st, why))
            out[contest] = rows
    return out


@pytest.mark.parametrize("contest", ORDER)
def test_every_setting_instantiates_and_fits_on_a_tiny_synthetic_table(fit_results, contest):
    bad = [(c, p, why) for c, p, st, why in fit_results[contest] if st == "FAILED"]
    assert not bad, f"{len(bad)} setting(s) of {contest} failed, e.g. {bad[:2]}"
    for c, p, st, why in fit_results[contest]:
        assert st in ("ok", "partial", "skipped")
        if st == "skipped":
            assert why and any(a in why for a in ALLOWED_SKIPS), f"{contest}/{c}: skipped without a stored reason ({why!r})"
        if st == "partial":
            assert why and any(a in why for a in ALLOWED_PARTIAL), f"{contest}/{c}: partial without a stored reason ({why!r})"


def test_a_plus_b_rows_are_the_real_settings_and_the_placeholders_are_not_counted():
    rows = [r for r in csv.DictReader((ROOT / "docs" / "parameters" / "settings.csv").open(encoding="utf-8")) if r["contest"] == "a_plus_b"]
    part1 = [r for r in rows if r["setting_id"].startswith("a_plus_b/part1/")]
    part2 = [r for r in rows if r["setting_id"].startswith("a_plus_b/part2/")]
    cfg = config.load_contest_config("a_plus_b")
    assert [json.loads(r["params_json"])["score_set"] for r in part1] == list(cfg["a_plus_b"]["score_sets"]) == ["none", "top1", "top3"]
    assert all(r["counted"] == "yes" and r["tier"] == "1" for r in part1) and [r["is_reference"] for r in part1] == ["True", "False", "False"]
    assert {r["candidate"] for r in part2} == {c["name"] for c in config.load_contest_config("predictor")["candidates"]} and all(r["counted"] == "no" for r in part2)
    assert len(rows) == len(part1) + len(part2) and not [r for r in rows if "placeholder" in r["params_json"]]
    crow = [r for r in csv.DictReader((ROOT / "docs" / "parameters" / "contests.csv").open(encoding="utf-8")) if r["contest"] == "a_plus_b"][0]
    assert (crow["settings"], crow["settings_tier1"], crow["settings_tier2"], crow["has_dev_scale"]) == ("3", "3", "0", "True")


def test_the_fit_check_file_lists_every_setting_and_no_failure():
    rows = list(csv.DictReader((ROOT / "docs" / "parameters" / "fit_check.csv").open(encoding="utf-8")))
    assert len(rows) == sum(len(grid(c)) for c in ORDER)
    assert not [r for r in rows if r["status"] == "FAILED"]
    assert all(r["reason"] for r in rows if r["status"] != "ok")


# ------------------------------------------------------------------------------------------------ (c) counts
def parse_counts_table():
    text = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    m = re.search(r"<!-- grids:counts:start -->(.*?)<!-- grids:counts:end -->", text, re.S)
    assert m, "PLAN.md has no generated counts table"
    out = {}
    for line in m.group(1).splitlines():
        cells = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[0] and cells[0] not in ("Contest", "total") and not set(cells[0]) <= {"-"}:
            out[cells[0]] = [tuple(int(x) for x in c.split("/")) for c in cells[1:]]
    return out


def test_counts_in_plan_settings_csv_and_code_agree():
    plan = parse_counts_table()
    assert list(plan) == ORDER
    rows = list(csv.DictReader((ROOT / "docs" / "parameters" / "settings.csv").open(encoding="utf-8")))
    crow = {r["contest"]: r for r in csv.DictReader((ROOT / "docs" / "parameters" / "contests.csv").open(encoding="utf-8"))}
    total = 0
    for c in ORDER:
        st = grid(c)
        n1 = sum(s.tier == 1 for s in st)
        first = ORIGINAL.get(c, {"candidates": [], "settings": []})          # a contest added after the first plan (ticket_triage, STEP 3B) has none in it
        before = first["settings"]
        b1 = sum(s["tier"] == 1 for s in before)
        cands, sets, t1, t2 = plan[c]
        if c == "a_plus_b":
            assert (sets, t1, t2) == ((3, 3), (3, 3), (0, 0)) and cands[1] == len(config.load_contest_config(c)["candidates"])
        else:
            assert cands == (len(first["candidates"]), len(config.load_contest_config(c)["candidates"])), c
            assert sets == (len(before), len(st)) and t1 == (b1, n1) and t2 == (len(before) - b1, len(st) - n1), f"PLAN counts of {c} differ from the code"
        if c == "a_plus_b":
            assert (int(crow[c]["settings"]), int(crow[c]["settings_tier1"]), int(crow[c]["settings_tier2"])) == (3, 3, 0)
            assert len([r for r in rows if r["contest"] == c and r["counted"] == "yes"]) == 3
            total += 3
            continue
        assert len([r for r in rows if r["contest"] == c]) == len(st)
        assert (int(crow[c]["settings"]), int(crow[c]["settings_tier1"]), int(crow[c]["settings_tier2"])) == (len(st), n1, len(st) - n1)
        total += len(st)
    assert total == len([r for r in rows if r["counted"] == "yes"])


def test_plan_sections_name_the_families_and_ranges_that_the_code_has():
    text = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for name in ("rbf_svm", "lda", "qda", "bernoulli_nb", "complement_nb", "ridge_classifier", "adaboost", "bagging", "balanced_random_forest", "easy_ensemble", "catboost", "mlp",
                 "voting_ensemble", "stacking_ensemble", "elliptic_envelope", "knn_distance", "hbos", "copod", "ecod", "half_space_trees", "deep_svdd", "count_tfidf_pca", "count_rarity",
                 "rate_zscore", "rate_cusum", "text_lightgbm", "temperature"):
        assert name in text, f"PLAN.md does not mention {name}"
    for name in ORDER:
        if name in ("predictor", "metric_detectors", "log_detectors", "seq_detectors", "fusion", "calibration", "lists", "label_classifier", "fix_classifier", "retrieval", "duplicates", "kg",
                    "gap", "window", "learning_curve", "addons"):
            assert f"<!-- grids:{name}:start -->" in text, f"PLAN.md has no generated grid table for {name}"


# ------------------------------------------------------------------------------------------------ ranges
NUMERIC_EXEMPT = {("predictor", "adaboost", "learning_rate"), }


def test_every_numeric_parameter_of_a_first_plan_family_takes_at_least_five_values_or_is_a_flag():
    """The task: every numeric hyperparameter of an existing family is widened to at least 5 to 7 values. A parameter that had one value in the first plan (for example the fixed solver
    iterations) is not a hyperparameter of the grid and is not counted; a parameter that varied must now have at least 5 values, or be a two-valued option."""
    for contest in ("predictor", "metric_detectors", "log_detectors", "fusion"):
        first_vals = defaultdict(lambda: defaultdict(set))
        for o in ORIGINAL[contest]["settings"]:
            for k, v in o["params"].items():
                first_vals[o["candidate"]][k].add(canon(v))
        now_vals = defaultdict(lambda: defaultdict(set))
        for s in grid(contest):
            for k, v in s.params.items():
                now_vals[s.candidate_name][k].add(canon(v))
        for cand, params in first_vals.items():
            for k, vs in params.items():
                numeric = all(isinstance(json.loads(x), (int, float)) and not isinstance(json.loads(x), bool) for x in vs if x != "null")
                if len(vs) >= 2 and numeric and k not in ("profile_codes",):
                    assert len(now_vals[cand][k]) >= 5, f"{contest}/{cand}.{k}: {len(now_vals[cand][k])} values ({sorted(now_vals[cand][k])})"


def test_rates_and_penalties_are_log_spaced_over_at_least_two_decades():
    ranges = {("predictor", "logistic_regression", "C"): (1e-3, 1e3), ("predictor", "sgd", "alpha"): (1e-6, 1e-1), ("predictor", "gaussian_nb", "var_smoothing"): (1e-12, 1e-2),
              ("predictor", "linear_svm", "C"): (1e-3, 1e3), ("predictor", "lightgbm", "learning_rate"): (0.01, 0.3), ("predictor", "xgboost", "learning_rate"): (0.01, 0.3)}
    for (contest, cand, k), (lo, hi) in ranges.items():
        vals = sorted({s.params[k] for s in grid(contest) if s.candidate_name == cand and k in s.params and isinstance(s.params[k], (int, float))})
        assert vals[0] <= lo * 1.0001 and vals[-1] >= hi * 0.9999, f"{cand}.{k}: {vals[0]}..{vals[-1]}"


# ------------------------------------------------------------------------------------------------ (e) rows through the engine
class SyntheticFrame:
    """A provider with the columns of frame R1 that the families read (135 inputs, label, weight, keys, week); the folds are two weeks."""

    @staticmethod
    def build():
        from ew.cases import features as F
        from ew.contest.provider import DataProvider
        from ew.core.hashing import frame_hash as fh

        class Provider(DataProvider):
            def get(self, scale, fold, variant=None):
                rng = np.random.RandomState(abs(hash((scale, fold))) % 100000)

                def make(n, week):
                    x = rng.randn(n, len(F.FEATURE_COLS))
                    y = (rng.rand(n) < 0.12).astype(int)
                    y[:6], y[6:12] = 1, 0
                    x[y == 1, :4] += 1.0
                    t = pd.DataFrame(x, columns=F.FEATURE_COLS)
                    t["label"], t["weight"] = y, 1.0
                    t["pc_key"] = [f"{week}-{i}" for i in range(n)]
                    t["ref_day"] = "2026-09-05"
                    t["week"] = week
                    t["known_problem"] = False
                    t["ticket_opened"] = pd.NaT
                    return t
                return make(240, "2026-W30"), make(120, fold)

            def frame_hash(self, scale, variant=None):
                return fh({"synthetic": scale, "variant": variant or {}})

            def data_hash(self):
                return fh({"synthetic": "data"})
        return Provider()


NEW_FAMILIES = list(more.NAMES)


@pytest.fixture(scope="module")
def engine_rows(tmp_path_factory):
    import os
    from ew.contest.runner import ContestRunner
    from ew.core import paths, privacy
    root = tmp_path_factory.mktemp("rows")
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.RESULTS_ROOT_ENV, str(root / "results"))
    privacy.get_salt.cache_clear()
    try:
        cfg = config.load_contest_config("predictor")
        runner = ContestRunner("predictor", SyntheticFrame().build(), families.make_family_candidates(cfg), config.load_project_config(), cfg, run_id="extended_rows")
        picks = []
        for fam in NEW_FAMILIES:
            picks.append([s for s in expand_grid(cfg) if s.candidate_name == fam and s.tier == 1][0])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            runner.run_jobs(picks, "smoke", 1)
        rows = runner.store.load_rows()
        from ew.orchestrate import audit
        audited = audit.check_rows("predictor", rows)               # the AG2 row-completeness check, while the temporary results folder is still the active one
    finally:
        mp.undo()
        privacy.get_salt.cache_clear()
    return rows, audited


def test_each_new_family_stores_a_complete_ok_row_with_resolved_defaults(engine_rows):
    from ew.contest.store import REQUIRED_COLUMNS
    rows, audited = engine_rows
    assert set(rows["candidate"]) == set(NEW_FAMILIES)
    assert set(rows["status"]) == {"ok"}, rows[rows["status"] != "ok"][["candidate", "reason_or_traceback"]].to_dict("records")
    for r in rows.to_dict("records"):
        assert all(c in r for c in REQUIRED_COLUMNS)
        body = json.loads(r["params_json"])
        assert body["setting"] and body["resolved"], f"{r['candidate']}: no resolved parameters"
        assert len(body["resolved"]) > len(body["setting"]), f"{r['candidate']}: the resolved parameters hold no library default beyond the grid"
    assert audited["bad_rows"] == [], audited


# ------------------------------------------------------------------------------------------------ (f) edge cases
def test_l1_uses_a_solver_that_supports_it_and_elasticnet_uses_saga():
    l1 = families.make_classifier("logistic_regression", {"penalty": "l1", "C": 0.3}, 0)
    assert l1.solver == "liblinear" and l1.penalty == "l1"
    en = families.make_classifier("logistic_regression", {"penalty": "elasticnet", "C": 0.3, "l1_ratio": 0.5}, 0)
    assert en.solver == "saga" and en.l1_ratio == 0.5
    for pen in ("l1", "l2", "elasticnet"):
        sgd = families.make_classifier("sgd", {"penalty": pen, "alpha": 1e-4, "loss": "log_loss"}, 0)
        assert sgd.penalty == pen
    svm = families.make_classifier("linear_svm", {"penalty": "l1", "loss": "squared_hinge", "C": 1}, 0)
    assert svm.penalty == "l1" and svm.dual == "auto"
    f = pd.concat([pd.Series(dtype=float)])                                     # keep pandas imported for the table below
    x, y = synthetic_table()
    for p in ({"penalty": "l1", "C": 0.03}, {"penalty": "elasticnet", "C": 0.1, "l1_ratio": 0.9}):
        families.build_model("logistic_regression", {**p, "class_weight": None}, 0).fit(x, y)


@pytest.mark.parametrize("family,cw", [("random_forest", None), ("random_forest", "balanced"), ("random_forest", "balanced_subsample"), ("extra_trees", "balanced_subsample"),
                                       ("decision_tree", None), ("logistic_regression", "balanced"), ("lightgbm", "balanced"), ("hist_gradient_boosting", "balanced")])
def test_every_class_weight_value_fits(family, cw):
    base = next(s.params for s in grid("predictor") if s.candidate_name == family and s.tier == 1)
    p = {**{k: v for k, v in base.items() if k != "class_weight"}, "class_weight": cw}
    p = {k: v for k, v in p.items() if k not in ("n_estimators", "max_iter")} | ({"n_estimators": 3} if family in ("random_forest", "extra_trees", "lightgbm") else {})
    if family == "hist_gradient_boosting":
        p["max_iter"] = 5
    assert check_family(family, p)[0] == "ok"


@pytest.mark.parametrize("family", list(dict.fromkeys(s.candidate_name for s in grid("predictor"))))
def test_empty_and_single_class_training_folds_are_skipped_not_failed(family):
    cand = families.FamilyCandidate(family, 1, config.load_contest_config("predictor")["thresholds"])
    params = next(s.params for s in grid("predictor") if s.candidate_name == family and s.tier == 1)
    from ew.cases import features as F
    x, y = synthetic_table(60)
    t = pd.DataFrame(x, columns=F.FEATURE_COLS)
    t["label"], t["weight"], t["pc_key"], t["ref_day"] = y, 1.0, [f"p{i}" for i in range(60)], "2026-09-05"
    with pytest.raises(Skip):
        cand.fit_score(t.iloc[0:0], t, params, 0)
    with pytest.raises(Skip):
        cand.fit_score(t.assign(label=0), t, params, 0)
    with pytest.raises(Skip):
        cand.fit_score(t.assign(label=[1] + [0] * 59), t, params, 0)


def test_all_nan_column_and_nan_validation_inputs_do_not_break_a_fit():
    x, y = synthetic_table()
    x[:, 7] = np.nan
    for fam in ("random_forest", "logistic_regression", "catboost", "mlp", "lda", "complement_nb", "xgboost"):
        p = {k: v for k, v in next(s.params for s in grid("predictor") if s.candidate_name == fam and s.tier == 1).items() if k not in ("profile_codes", "train_sample")}
        m = families.build_model(fam, synthetic_checks.shrink(p), 0).fit(x, y)
        xv = x.copy()
        xv[:5] = np.nan
        pr = m.predict_proba(xv)[:, 1]
        assert pr.shape == (len(y),) and np.isfinite(pr).all(), fam


@pytest.mark.parametrize("scale", [1e-9, 1e9])
def test_extremely_small_and_large_input_scales_fit_in_every_family(scale):
    x, y = synthetic_table()
    x = x * scale
    for fam in dict.fromkeys(s.candidate_name for s in grid("predictor")):
        p = {k: v for k, v in next(s.params for s in grid("predictor") if s.candidate_name == fam and s.tier == 1).items() if k not in ("profile_codes", "train_sample")}
        if fam in ("balanced_random_forest", "easy_ensemble"):
            xs, ys = synthetic_table(600, pos_share=0.03)
            xs = xs * scale
        else:
            xs, ys = x, y
        m = families.build_model(fam, synthetic_checks.shrink(p), 0).fit(xs, ys)
        pr = m.predict_proba(xs)[:, 1]
        assert np.isfinite(pr).all(), f"{fam} at scale {scale}"


def test_ends_of_every_range_are_in_the_grid_and_were_fitted(fit_results):
    """The extremes of each numeric parameter are settings of the grid, so the test above fitted them; this checks the extremes are really there for the headline ranges."""
    sets = grid("predictor")
    for fam, k, lo, hi in (("logistic_regression", "C", 0.001, 1000), ("random_forest", "n_estimators", 100, 1000), ("random_forest", "min_samples_leaf", 1, 50),
                           ("xgboost", "max_depth", 3, 12), ("lightgbm", "num_leaves", 7, 255), ("knn", "n_neighbors", 3, 101), ("sgd", "alpha", 1e-6, 1e-1),
                           ("hist_gradient_boosting", "max_iter", 100, 1500), ("xgboost", "learning_rate", 0.01, 0.3)):
        vals = {s.params[k] for s in sets if s.candidate_name == fam and k in s.params and isinstance(s.params[k], (int, float))}
        assert min(vals) <= lo and max(vals) >= hi, f"{fam}.{k}: {sorted(vals)}"
    bad = [(c, p) for c, p, st, why in fit_results["predictor"] if st == "FAILED"]
    assert not bad


# ------------------------------------------------------------------------------------------------ the grid-block mechanism
def test_grid_blocks_expand_in_order_after_the_explicit_settings_and_drop_duplicates():
    cfg = {"candidates": [{"name": "a", "family": "a", "simplicity_rank": 2,
                           "settings": [{"params": {"x": 1, "y": "u"}, "tier": 1, "reference": True}, {"params": {"x": 2, "y": "u"}, "tier": 2}],
                           "grids": [{"tier": 2, "fixed": {"z": 0}, "params": {"x": [1, 3], "y": ["u", "v"]}},
                                     {"tier": 1, "params": {"x": [1], "y": ["u"]}}]}]}
    got = expand_grid(cfg)
    assert [(s.params, s.tier, s.reference) for s in got] == [({"x": 1, "y": "u"}, 1, True), ({"x": 2, "y": "u"}, 2, False),
                                                                ({"z": 0, "x": 1, "y": "u"}, 2, False), ({"z": 0, "x": 1, "y": "v"}, 2, False),
                                                                ({"z": 0, "x": 3, "y": "u"}, 2, False), ({"z": 0, "x": 3, "y": "v"}, 2, False)]
    assert {s.simplicity_rank for s in got} == {2}
    assert [s.params for s in got][:2] == [{"x": 1, "y": "u"}, {"x": 2, "y": "u"}]


@pytest.mark.parametrize("bad", [{"params": {}}, {"params": {"x": []}}, {"params": {"x": 5}}, {"tier": 2}])
def test_a_malformed_grid_block_is_refused(bad):
    with pytest.raises(ValueError):
        expand_grid({"candidates": [{"name": "a", "settings": [{"params": {"x": 1}}], "grids": [bad]}]})


def test_a_candidate_with_only_grid_blocks_has_no_hidden_default_setting():
    got = expand_grid({"candidates": [{"name": "a", "grids": [{"tier": 1, "params": {"x": [1, 2]}}]}]})
    assert [s.params for s in got] == [{"x": 1}, {"x": 2}]


# ------------------------------------------------------------------------------------------------ packages
def test_new_packages_are_pinned_and_river_is_not_installed():
    req = (ROOT / "requirements.txt").read_text()
    lock = (ROOT / "requirements.lock.txt").read_text()
    for pkg in ("imbalanced-learn", "catboost", "pyod"):
        assert re.search(rf"^{pkg}==", req, re.M) and re.search(rf"^{pkg}==", lock, re.M | re.I), pkg
    import importlib.util
    assert importlib.util.find_spec("river") is None
    import numpy
    assert numpy.__version__ == "2.1.3"
    assert "OQ-67" in (ROOT / "docs" / "OPEN_QUESTIONS.md").read_text()


def test_decisions_record_the_extension():
    text = (ROOT / "docs" / "DECISIONS.md").read_text()
    assert "EXTENDED_GRIDS decisions" in text and "Blocks, not full cross products" in text and "Top 5 for fusion" in text


# ------------------------------------------------------------------------------------------------ edge_winners
def test_position_of_a_winning_value():
    from ew.report.tables_edges import position
    assert position(1, [1, 2, 3]) == "lower edge" and position(3, [1, 2, 3, 3]) == "upper edge" and position(2, [1, 2, 3]) == "interior" and position(5, [5, 5]) == "single value"


def test_the_edge_winners_table_is_built_from_winner_files_and_counted_rows(built_report):
    root = ROOT
    from ew.core import paths
    manifest = pd.read_csv(paths.get_report_dir("full") / "report_manifest.csv", dtype=str, keep_default_na=False)
    row = manifest[manifest["id"] == "edge_winners"]
    assert len(row) == 1 and row.iloc[0]["status"] == "built", row.to_dict("records")
    table = pd.read_csv(paths.get_report_table_path("edge_winners"), dtype=str, keep_default_na=False)
    assert {"contest", "candidate", "parameter", "winner", "tried_min", "tried_max", "position", "grid_position", "extend"} <= set(table.columns)
    assert len(table) > 0 and set(table["position"]) <= {"lower edge", "upper edge", "interior", "single value", "no counted row"}
    keys = pd.read_csv(paths.get_report_table_keys_path("edge_winners"), dtype=str, keep_default_na=False)
    assert len(keys) >= len(table)                                                      # a sidecar entry for every number (the gate G7 itself runs in the report fixture)
    flagged = table[table["extend"] == "yes"]
    assert all((r.position in ("lower edge", "upper edge")) or (r.grid_position in ("lower edge", "upper edge")) for r in flagged.itertuples())
