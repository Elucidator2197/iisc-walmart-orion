"""End-to-end tests of the AG4 contests on the tiny synthetic store: predictor (two stages), calibration and lists on its saved
predictions, the frame studies, add-on groups, A+B on synthetic detector scores, Macs, extras, the profile side file.
Each contest uses a reduced copy of its YAML so the fixture runs in seconds; the engine, candidates and decision rules are the real ones."""

import copy
import json
import os

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest.grid import Setting, expand_grid
from ew.core import config, paths
from ew.predictor import a_plus_b as AB
from ew.predictor import addon_contest as AC
from ew.predictor import contests, extras, macs, post, profile as PR, studies
from ew.predictor.families import PR as _PR  # noqa: F401  (the profile module is reachable from families)
from tests.fixtures.store import make_store

FOLDS = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
RF = {"n_estimators": 20, "max_depth": 3, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced", "profile_codes": False}

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def first_plan_cfg(contest):
    """The contest's config with only the first plan's candidates and no `grids:` (EXTENDED_GRIDS added Tier 2 settings and candidates; these tests run the whole contest)."""
    import json as _json
    from pathlib import Path as _P
    orig = _json.loads((_P(__file__).resolve().parents[1] / "fixtures" / "original_settings.json").read_text())[contest]["candidates"]
    cfg = copy.deepcopy(config.load_contest_config(contest))
    cfg["candidates"] = [{k: v for k, v in c.items() if k != "grids"} for c in cfg["candidates"] if c["name"] in orig]
    return cfg


def small_predictor_cfg():
    cfg = copy.deepcopy(config.load_contest_config("predictor"))
    keep = {"dummy_prior": [{"params": {"strategy": "prior", "profile_codes": False}, "tier": 1}],
            "logistic_regression": [{"params": {"C": 0.1, "penalty": "l2", "class_weight": "balanced", "profile_codes": False}, "tier": 1},
                                    {"params": {"C": 1.0, "penalty": "l2", "class_weight": "balanced", "profile_codes": False}, "tier": 1}],
            "random_forest": [{"params": dict(RF), "tier": 1, "reference": True},
                              {"params": {**RF, "max_depth": 5}, "tier": 1}]}
    cfg["candidates"] = [{**c, "settings": keep[c["name"]]} for c in cfg["candidates"] if c["name"] in keep]
    return cfg


@pytest.fixture(scope="module")
def predictor(fixture_store, tmp_path_factory):
    """The predictor contest run in two stages on the synthetic store; results in a module-level folder."""
    root = tmp_path_factory.mktemp("results_predictor")
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.RESULTS_ROOT_ENV, str(root))
    runner = contests.make_runner("predictor", "two_stage", provider=P.FrameProvider(), contest_cfg=small_predictor_cfg())
    summary = runner.run_two_stages()
    yield {"runner": runner, "summary": summary, "rows": runner.store.load_rows(), "root": root}
    mp.undo()


@pytest.fixture
def wp(predictor, monkeypatch):
    """The predictor results, with this test's results folder pointed at them (the autouse fixture redirects per test)."""
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(predictor["root"]))
    return predictor


# ------------------------------------------------------------------------------------------------ predictor
def test_predictor_two_stages_run_on_the_engine(wp):
    predictor = wp
    rows, s = predictor["rows"], predictor["summary"]
    assert s["stopped"] is False and (rows["status"] == "ok").all()
    dev, full = rows[rows["scale"] == "dev"], rows[rows["scale"] == "full"]
    assert len(dev) == 5 * 4 and set(dev["stage"]) == {1}                       # 5 Tier 1 settings x 4 folds, seed 0
    assert set(full["stage"]) == {2} and len(full) >= 4 * 4
    assert any(e for e in s["finalists"] if '"n_estimators":20' in e and '"max_depth":3' in e)       # the reference is a finalist
    assert json.loads(paths.get_winner_path("predictor", "full").read_text())["not_for_freeze"] is False
    assert paths.get_winner_path("predictor", "dev").is_file()


def test_every_row_holds_the_full_resolved_settings_and_measures(wp):
    predictor = wp
    r = predictor["rows"]
    r = r[(r["candidate"] == "random_forest") & (r["seed"] == 0)].iloc[0]
    p = json.loads(r["params_json"])
    assert p["setting"]["n_estimators"] == 20 and p["resolved"]["base__clf__criterion"] == "gini" and p["resolved"]["base__clf__random_state"] == 0
    m = json.loads(r["metrics_json"])
    assert {"roc_auc", "pr_auc", "precision_at_top_fraction", "f1_macro", "f1_micro", "confusion_matrix", "tier_high", "tier_elevated",
            "recall_at_50", "precision_at_50", "brier", "nab_standard", "nab_reward_low_fp_rate", "nab_reward_low_fn_rate",
            "false_alarms_per_1000_pc_days_top_fraction", "false_alarms_per_1000_pc_days_list"} <= set(m)
    assert r["n_train"] > 0 and r["n_valid_cases"] >= 0 and r["frame_hash"] == P.FrameProvider().frame_hash(r["scale"])
    assert (paths.get_prediction_path("predictor", r["key"])).is_file()


def test_top_three_get_extra_seeds_at_full_scale(wp):
    predictor = wp
    full = predictor["rows"][predictor["rows"]["scale"] == "full"]
    extra = full[full["seed"] > 0]
    assert set(extra["seed"]) == {1, 2}
    sid = extra["params_json"].map(lambda p: json.dumps(json.loads(p)["setting"], sort_keys=True)) + extra["candidate"]
    assert sid.nunique() <= 3


# ------------------------------------------------------------------------------------------------ calibration and lists
def test_calibration_contest_reads_saved_predictions_and_trains_nothing(wp):
    predictor = wp
    runner = contests.make_runner("calibration", "cal1", contest_cfg=first_plan_cfg("calibration"))
    stats = post.run_calibration(runner, "full")
    rows = runner.store.load_rows()
    failed = rows[rows["status"] == "failed"]
    assert failed.empty, failed[["candidate", "fold"]].to_string() + failed["reason_or_traceback"].iloc[0][-600:]
    assert len(rows) == 8 * 3                                                    # 8 methods x folds W37, W38, W39
    assert set(rows["fold"]) == {"2026-W37", "2026-W38", "2026-W39"} and (rows["status"] == "ok").all()
    w = json.loads(paths.get_winner_path("calibration", "full").read_text())
    assert w["setting"]["candidate"] in {"none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"}
    m = json.loads(rows.iloc[0]["metrics_json"])
    assert {"brier", "neg_brier", "raw_brier", "tier_cutoffs", "ece"} <= set(m) and set(m["tier_cutoffs"]) == {"cumulative", "wilson", "bootstrap", "probability", "expected"}
    # the source predictions were not changed and no model was fitted: the rows have no resolved forest parameters
    assert "base__clf__n_estimators" not in rows.iloc[0]["params_json"]


def test_lists_contest_scores_18_designs_on_four_folds_and_keeps_the_design_in_use(wp):
    predictor = wp
    runner = contests.make_runner("lists", "lists1", contest_cfg=first_plan_cfg("lists"))
    stats = post.run_lists(runner, "full")
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == 18 * 4 and (rows["status"] == "ok").all()
    out = json.loads(paths.get_winner_path("lists", "full").read_text())
    assert out["changed"] is False and out["design_in_use"]["size"] == 50 and len(out["designs"]) == 18
    # designs that differ only by the horizon give identical results: reported as tied, no winner claimed between them
    multi = [g for g in out["tied_groups"] if g["identical_on_every_fold"]]
    assert multi and out["best_by_precision"]["claimed"] is (len(out["best_by_precision"]["designs"]) == 1 and not any(g["within_margin_of_best"] for g in out["tied_groups"][1:]))
    report = paths.get_report_path("lists").read_text()
    assert "Designs that cannot be told apart" in report and "ticket day" in report


# ------------------------------------------------------------------------------------------------ frame studies
def test_gap_study_applies_the_switching_rule_per_design_and_never_changes_the_default(fixture_store, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("gap"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    runner = contests.make_runner("gap", "gap1", provider=P.FrameProvider(), contest_cfg=cfg)
    stats = studies.run_study(runner, "full", tier=1)
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == 6 * 4 and set(rows["variant_json"]) == {
        json.dumps({"design": d, "gap_days": g}, sort_keys=True, separators=(",", ":")) for d in ("r1", "all_saturday") for g in (1, 3, 14)}
    assert rows["frame_hash"].nunique() == 6                                      # six variants, each with its own frame (gap 3 on r1 is the default frame)
    out = json.loads(paths.get_winner_path("gap", "full").read_text())
    assert set(out["designs"]) == {"r1", "all_saturday"} and out["default_changed"] is False
    for d in out["designs"].values():
        assert d["reference"]["setting"]["gap_days"] == 3 and d["rule"] and len(d["all"]) == 3


def test_window_study_and_learning_curve(fixture_store, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("window"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cfg["candidates"][0].pop("grids", None)
    cfg["candidates"][0]["settings"] = [s for s in cfg["candidates"][0]["settings"] if s["params"]["window_days"] in (30, 45, 60) and s["params"]["model"] == "reference" and s["params"]["min_days"] == 7]
    runner = contests.make_runner("window", "win1", provider=P.FrameProvider(), contest_cfg=cfg)
    studies.run_study(runner, "full", tier=2)
    rows = runner.store.load_rows()
    assert len(rows) == 3 * 4 and {json.loads(v)["window_days"] for v in rows["variant_json"]} == {30, 45, 60}
    out = json.loads(paths.get_winner_path("window", "full").read_text())
    assert out["default_changed"] is False and out["reference"]["setting"]["window_days"] == 45

    cfg = copy.deepcopy(config.load_contest_config("learning_curve"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cfg["candidates"][0]["settings"] = [s for s in cfg["candidates"][0]["settings"] if s["params"]["train_weeks"] in (5, 9, None)]
    runner = contests.make_runner("learning_curve", "lc1", provider=P.FrameProvider(), contest_cfg=cfg)
    studies.run_study(runner, "full", tier=1)
    rows = runner.store.load_rows()
    used = {json.loads(r.metrics_json)["train_weeks_used"] for r in rows.itertuples() if json.loads(r.params_json)["setting"]["train_weeks"] == 5}
    assert max(used) <= 5
    curve = json.loads(paths.get_winner_path("learning_curve", "full").read_text())
    assert curve["changes_setting"] is False and [c["train_weeks"] for c in curve["curve"]] == [5, 9, None]


# ------------------------------------------------------------------------------------------------ profile side file
def test_profile_codes_live_in_a_side_file_and_the_frame_hash_does_not_change(fixture_store):
    before = P.FrameProvider().frame_hash("full")
    train, valid = P.FrameProvider().get("full", "2026-W37")
    assert not [c for c in train.columns if c.startswith("profile_")] and "frame_path" in train.attrs
    joined = PR.attach(valid)
    assert list(joined.columns[-4:]) == PR.COLS and len(joined) == len(valid) and joined[PR.COLS].notna().all().all()
    side = paths.get_profile_path(P.frame_location(FR.FrameSettings(), "full"))
    assert side.is_file() and side.name == "profile_R1.parquet"
    frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "ref_day"] + PR.COLS)
    chk = valid[["pc_key", "ref_day"]].merge(frame, on=["pc_key", "ref_day"])
    assert np.allclose(chk[PR.COLS].to_numpy(), joined[PR.COLS].to_numpy())
    assert P.FrameProvider().frame_hash("full") == before


def test_profile_codes_setting_yes_runs_and_is_recorded(fixture_store):
    cfg = small_predictor_cfg()
    cand = contests.FACTORIES["predictor"](cfg)["random_forest"]
    train, valid = P.FrameProvider().get("full", "2026-W38")
    yes = cand.fit_score(train, valid, {**RF, "profile_codes": True}, 0)
    no = cand.fit_score(train, valid, {**RF, "profile_codes": False}, 0)
    assert yes[2]["base__steps"] != no[2]["base__steps"] or yes[2].keys() != no[2].keys()
    assert "base__estimator__profile__remainder" in yes[2] or "base__profile__remainder" in yes[2]


# ------------------------------------------------------------------------------------------------ add-on groups
@pytest.fixture(scope="module")
def addon_table(fixture_store):
    """An extra table whose window mean carries the label of each row: an informative group."""
    f = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "ref_day", "end_day", "label"])
    rng = np.random.RandomState(3)
    d = paths.get_fleet_store() / "extra" / "d3_events__events_daily"
    d.mkdir(parents=True, exist_ok=True)
    rec = pd.DataFrame({"pc_key": f["pc_key"], "date": pd.to_datetime(f["end_day"], unit="D"),
                        "ev_signal": f["label"] * 4.0 + rng.randn(len(f))})
    rec.drop_duplicates(["pc_key", "date"]).to_parquet(d / "2026-W01.parquet", index=False)
    return f


def test_addon_contest_keeps_an_informative_group_and_rejects_noise(fixture_store, addon_table, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("addons"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cfg["candidates"][0]["settings"] = [{"params": {"group": "ledger_events", "with_group": w, "model": "reference"}, "tier": 1} for w in (False, True)] + \
                                       [{"params": {"group": "profile_codes", "with_group": w, "model": "reference"}, "tier": 1} for w in (False, True)]
    cfg["candidates"][0]["grids"] = []                                      # STEP 3C: the add-on YAML has a grid block for the SMART and battery groups; these tests run only the setting they name
    cfg["addons"]["min_training_rows"] = 50
    runner = contests.make_runner("addons", "ad1", provider=P.FrameProvider(), contest_cfg=cfg)
    AC.run_addons(runner, "full", tier=1)
    rows = runner.store.load_rows()
    assert len(rows) == 4 * 4 and (rows["status"] == "ok").all()
    out = json.loads(paths.get_winner_path("addons", "full").read_text())["groups"]
    assert out["ledger_events"]["kept"] is True and out["ledger_events"]["gain"] > 0.02 and out["ledger_events"]["better_folds"] >= 3
    assert out["ledger_events"]["gain"] > out["profile_codes"]["gain"]            # the informative group beats the constant profile codes
    m = json.loads(rows[rows["params_json"].str.contains('"with_group":true') & rows["params_json"].str.contains("ledger_events")].iloc[0]["metrics_json"])
    assert m["group_inputs"] > 0 and m["rows_with_data"] > 0
    cache = list(paths.get_addon_cache_dir().glob("frame_R1__ledger_events.parquet"))
    assert len(cache) == 1


def test_addon_group_uses_only_days_up_to_the_window_end(fixture_store, addon_table):
    f = addon_table.sample(50, random_state=1).reset_index(drop=True)
    from ew.cases import addons as AD
    X, names = AD.build_group(f.assign(end_day=f["end_day"]), 42, "ledger_events")
    m = dict(zip(names, X.T))
    assert np.nanmax(m["ledger_events__ev_signal__max"]) < 20                      # nothing from the future sentinel range


def test_pool_top_k_selects_k_columns_per_fold(fixture_store, addon_table, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("addons"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cfg["addons"]["pool_rank_model"] = {"n_estimators": 20, "max_depth": 4, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced"}
    from ew.cases import addons as AD
    cfg["addons"]["pool_excluded_groups"] = [g for g in AD.group_names() if g != "ledger_events"]
    cfg["candidates"][0]["settings"] = [{"params": {"group": "pool_top2", "with_group": True, "model": "reference"}, "tier": 1}]

    cfg["candidates"][0]["grids"] = []                                      # STEP 3C: the add-on YAML has a grid block for the SMART and battery groups; these tests run only the setting they name
    cfg["addons"]["min_training_rows"] = 50
    runner = contests.make_runner("addons", "pool1", provider=P.FrameProvider(), contest_cfg=cfg)
    AC.run_addons(runner, "full", tier=1)
    rows = runner.store.load_rows()
    assert (rows["status"] == "ok").all()
    m = json.loads(rows.iloc[0]["metrics_json"])
    assert m["group_inputs"] == 2 and len(m["pool_selected"]) == 2 and all(n.startswith("ledger_events__") for n in m["pool_selected"])


# ------------------------------------------------------------------------------------------------ A+B
@pytest.fixture(scope="module")
def detector_scores(fixture_store, tmp_path_factory):
    """Synthetic detector scores: metric m1 and log l1 informative, the rest noise; 30% of PCs have no log data."""
    root = tmp_path_factory.mktemp("scores")
    f = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "ref_day", "label", "week"])
    rng = np.random.RandomState(5)
    no_log = set(f["pc_key"].drop_duplicates().sample(frac=0.3, random_state=2))
    ids = {"metric_detectors": ["m1", "m2", "m3"], "log_detectors": ["l1", "l2", "l3"]}
    for c, dets in ids.items():
        for d in dets:
            for fold in FOLDS:
                sub = f[f["week"] <= fold].copy()
                sub["role"] = np.where(sub["week"] == fold, "valid", "train")
                sub["score"] = rng.randn(len(sub)) + (3.0 * sub["label"] if d in ("m1", "l1") else 0.0)
                if c == "log_detectors":
                    sub = sub[~sub["pc_key"].isin(no_log)]
                out = root / c / d
                out.mkdir(parents=True, exist_ok=True)
                sub[["pc_key", "ref_day", "score", "role"]].to_parquet(out / f"{fold}.parquet", index=False)
    (root / "ranking.json").write_text(json.dumps(ids))
    return {"root": root, "no_log": no_log}


def test_a_plus_b_part_1_with_and_without_each_score_set(fixture_store, detector_scores, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("a_plus_b"))
    rank = json.loads((detector_scores["root"] / "ranking.json").read_text())
    cands = {c["name"]: AB.APlusBCandidate(c["name"], int(c["simplicity_rank"]), cfg, scores_root=detector_scores["root"], ranking_override=rank)
             for c in cfg["candidates"]}
    runner = contests.make_runner("a_plus_b", "ab1", provider=P.FrameProvider(), contest_cfg=cfg)
    runner.candidates = cands
    win = {"candidate": "random_forest", "family": "random_forest", "params": dict(RF)}
    stats = runner.run_jobs(AB.part1_settings(win, cfg), "full", 1)
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == 3 * 4 and set(rows["stage"]) == {1}
    sets = {json.loads(r.params_json)["setting"]["score_set"]: json.loads(r.metrics_json) for r in rows.itertuples() if r.fold == "2026-W37"}
    assert sets["none"].get("score_columns") == [] and len(sets["top1"]["score_columns"]) == 2 and len(sets["top3"]["score_columns"]) == 6
    assert not any("no_log" in c for s in sets.values() for c in s["score_columns"])        # AG6 decision 2: no availability flag
    p1 = AB.decide_part1(rows, "full", runner.rules)
    assert "top1" in p1["passed"] and p1["best"] in ("top1", "top3") and p1["sets"]["top1"]["gain"] > 0.02
    body = json.loads(AB.decide("a_plus_b", rows, "full", runner.rules).read_text())
    assert body["adopted"] is True and body["part1"]["best"] == p1["best"]


def test_a_plus_b_not_adopted_when_the_scores_are_noise(fixture_store, detector_scores, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("a_plus_b"))
    rank = {"metric_detectors": ["m2", "m3"], "log_detectors": ["l2", "l3"]}                # the noise detectors only
    cand = AB.APlusBCandidate("random_forest", 8, cfg, scores_root=detector_scores["root"], ranking_override=rank)
    runner = contests.make_runner("a_plus_b", "ab2", provider=P.FrameProvider(), contest_cfg=cfg)
    runner.candidates = {"random_forest": cand}
    win = {"candidate": "random_forest", "family": "random_forest", "params": dict(RF)}
    runner.run_jobs([s for s in AB.part1_settings(win, cfg) if s.params["score_set"] in ("none", "top1")], "full", 1)
    rows = runner.store.load_rows()
    body = json.loads(AB.decide("a_plus_b", rows, "full", runner.rules).read_text())
    assert body["adopted"] is False and "not adopted" in body["note"]


def test_a_plus_b_part_2_runs_finalists_with_the_set(fixture_store, detector_scores, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("a_plus_b"))
    rank = json.loads((detector_scores["root"] / "ranking.json").read_text())
    cands = {c["name"]: AB.APlusBCandidate(c["name"], int(c["simplicity_rank"]), cfg, scores_root=detector_scores["root"], ranking_override=rank)
             for c in cfg["candidates"]}
    runner = contests.make_runner("a_plus_b", "ab3", provider=P.FrameProvider(), contest_cfg=cfg)
    runner.candidates = cands
    win = {"candidate": "random_forest", "family": "random_forest", "params": dict(RF)}
    runner.run_jobs(AB.part1_settings(win, cfg), "full", 1)
    finalists = [{"candidate": "random_forest", "family": "random_forest", "setting": dict(RF), "simplicity_rank": 8},
                 {"candidate": "random_forest", "family": "random_forest", "setting": {**RF, "max_depth": 5}, "simplicity_rank": 8}]
    best = AB.decide_part1(runner.store.load_rows(), "full", runner.rules)["best"]
    runner.run_jobs(AB.part2_settings(finalists, best, win), "full", 2)
    rows = runner.store.load_rows()
    parts = {json.loads(r.params_json)["setting"]["part"] for r in rows.itertuples()}
    assert parts == {"test", "finalists"} and set(rows["stage"]) == {1, 2}
    body = json.loads(AB.decide("a_plus_b", rows, "full", runner.rules).read_text())
    assert body["adopted"] is True and body["part2"]["winner"]["setting"]["part"] == "finalists"


def test_a_plus_b_loader_refuses_missing_scores(tmp_path):
    with pytest.raises(FileNotFoundError, match="detector contests"):
        AB.ranking(tmp_path)


# ------------------------------------------------------------------------------------------------ extras
def _fold(fixture_store, week="2026-W38"):
    train, valid = P.FrameProvider().get("full", week)
    return train, valid


@pytest.mark.parametrize("params", [
    {"kind": "survival_cox", "penalizer": 2.0, "model": "reference"},
    {"kind": "survival_rsf", "n_estimators": 10, "min_samples_leaf": 20, "train_sample": 800, "model": "reference"},
    {"kind": "cnn", "channels": 4, "kernel": 3, "model": "reference"},
    {"kind": "gru", "hidden": 4, "layers": 1, "model": "reference"},
    {"kind": "per_group", "by": "chassis_type", "model": "reference"},
])
def test_extras_candidates_fit_and_score(fixture_store, params):
    cfg = copy.deepcopy(config.load_contest_config("extras"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cfg["extras"]["deep"]["epochs"] = 1
    cfg["extras"]["per_group"] = {"min_rows": 100, "min_cases": 5}
    cand = extras.ExtrasCandidate(cfg)
    train, valid = _fold(fixture_store)
    preds, m, res = cand.fit_score(train, valid, params, 0)
    assert len(preds) == len(valid) and np.isfinite(preds["score"]).all() and "roc_auc" in m and isinstance(res, dict)
    if params["kind"].startswith("survival"):
        assert 0.0 <= m["concordance"] <= 1.0


def test_extras_tsfresh_adds_selected_features(fixture_store):
    cfg = copy.deepcopy(config.load_contest_config("extras"))
    cfg["study"]["models"]["reference"]["params"].update(RF)
    cand = extras.ExtrasCandidate(cfg)
    train, valid = _fold(fixture_store, "2026-W37")
    preds, m, res = cand.fit_score(train, valid, {"kind": "tsfresh", "fdr_level": 0.1, "feature_set": "minimal", "train_sample": 150, "model": "reference"}, 0)
    assert len(preds) == len(valid) and "tsfresh_features_selected" in m


def test_survival_targets_hand_worked():
    t = pd.DataFrame({"label": [1, 1, 0], "ref_day": pd.to_datetime(["2026-09-01"] * 3),
                      "ticket_opened": pd.to_datetime(["2026-09-01", "2026-09-06", None])})
    d, e = extras.survival_targets(t, 14)
    assert list(d) == [1, 6, 15] and list(e) == [1, 1, 0]


def test_window_tensor_holds_the_daily_values_of_the_window(fixture_store):
    train, _ = _fold(fixture_store)
    row = train.iloc[:3]
    a = extras.window_tensor(row, 42)
    assert a.shape == (3, 43, 15) and np.isfinite(a).any()
    tel = F.load_telemetry([row["pc_key"].iloc[0]], F.from_day(int(row["end_day"].iloc[0]) - 42), F.from_day(int(row["end_day"].iloc[0])))
    assert np.isfinite(a[0, :, 0]).sum() == tel["perf_score"].notna().sum()


# ------------------------------------------------------------------------------------------------ macs
@pytest.fixture(scope="module")
def mac_store(tmp_path_factory):
    root = tmp_path_factory.mktemp("macdata")
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root, n_pcs=300, n_mac=100)
    info["root"] = root
    yield info
    mp.undo()


def test_mac_frame_has_only_macs_with_its_own_hash_and_windows_is_unchanged(mac_store):
    macs_keys = set(mac_store["keys"][:100])
    prov = macs.mac_provider()
    f = prov.build(FR.FrameSettings(), "full")
    assert len(f) > 100 and set(f["pc_key"]) <= macs_keys
    win = P.ensure_frame(FR.FrameSettings(), "full")
    assert not set(win["pc_key"]) & macs_keys and len(win) > 100
    assert prov.frame_hash("full") != P.FrameProvider().frame_hash("full")
    assert FR._R1["population_saturday"] == "in_population" and FR._R1["population_v6"] == "in"      # override undone


def test_macs_contest_runs_on_the_mac_frame(mac_store, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(config.load_contest_config("macs"))
    for c in cfg["candidates"]:
        if c["name"] == "random_forest":
            c["settings"] = [{"params": dict(RF), "tier": 1, "reference": True}]
        if c["name"] == "extra_trees":
            c["settings"] = [{"params": {"n_estimators": 20, "max_depth": 3, "min_samples_leaf": 5, "class_weight": "balanced", "profile_codes": False}, "tier": 1}]
        if c["name"] == "xgboost":
            c["settings"] = [{"params": {"learning_rate": 0.1, "n_estimators": 20, "max_depth": 3, "min_child_weight": 1, "subsample": 0.8, "profile_codes": False}, "tier": 1}]
    runner = contests.make_runner("macs", "mac1", contest_cfg=cfg)
    stats = macs.run_macs(runner, "full")
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == 3 * 4 and rows["frame_hash"].nunique() == 1
    assert set(rows["frame_hash"]) == {macs.mac_provider().frame_hash("full")}
    assert json.loads(paths.get_winner_path("macs", "full").read_text())["changes_setting"] is False


# ------------------------------------------------------------------------------------------------ issue type, decisions
def test_issue_type_head_on_synthetic_cases():
    from ew.predictor.issue_type import IssueTypeCandidate
    from tests.fixtures.tables import fold_pair
    cfg = config.load_contest_config("issue_type")
    classes = cfg["study"]["classes"]
    train, valid = fold_pair(900, 450, 7)
    rng = np.random.RandomState(0)
    for t in (train, valid):
        t["label"] = 1
        k = rng.randint(0, 5, len(t))
        t["ticket_key"] = [f"tk{i}_{k[i]}" for i in range(len(t))]
        t["f"] = k
        for j in range(5):
            t[F.FEATURE_COLS[1 + j]] = 3.0 * (k == j) + rng.randn(len(t)) * 0.3      # inputs 1 to 5 tell the class (one each)
    mapping = {f"tk{i}_{c}": classes[c] for i in range(1000) for c in range(5)}
    cand = IssueTypeCandidate("issue_logistic", 1, cfg, issue_map=mapping)
    preds, m, res = cand.fit_score(train, valid, {"model": "logistic_regression", "profile_codes": False}, 0)
    assert m["f1_macro"] > 0.7 and m["top3"] >= m["top1"] and m["top1"] > m["reference_top1"]
    assert {"true_class", "pred_class"} <= set(preds.columns) and len(m["confusion_matrix"]) == 5


def test_no_code_reads_the_v4_link_columns_or_the_w43_telemetry():
    """OQ-17: no detector or candidate may read the v4 link columns or the newest-readings week (decision AG4-4)."""
    root = paths.get_root() / "src"
    banned = ("pc_key_v4", "linked_host", "ci_host", "link_match")
    for p in root.rglob("*.py"):
        if p.name in ("build_tickets.py", "rebuild_tickets.py"):          # the two builders of the ticket store name the derived columns they write (round 2 step 0: rebuild_tickets.py, the refreshed store)
            continue
        text = p.read_text()
        assert not [b for b in banned if b in text], p
    # and every reading loader refuses the locked weeks without the freeze marker
    from ew.cases import folds
    with pytest.raises(folds.LockedWeeksError):
        F.load_telemetry(["x"], pd.Timestamp("2026-10-20"), pd.Timestamp("2026-10-25"))
