"""STEP 3B item 1: the union of the earlier fix studies in the fix_classifier contest (v4 and v5 "Study 7"): completeness against the archived files, provenance, the candidates on
synthetic tickets, the device-scope board and its place in decide_fix, and the earlier settings left as they were. Nothing here reads data/ or results/."""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ew.classifiers import fix_old as FO
from ew.classifiers import fix_text as FT
from ew.contest.candidate import Skip
from ew.contest.grid import expand_grid
from ew.core import config
from tests.fixtures.synthetic_checks import FakeStore, text_tables

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "docs" / "build_log" / "scripts" / "fix_grid_union.py"
HAVE_ARCHIVE = bool(list((ROOT / "_archive").glob("**/7_root_cause_results.json")))
CLASSES = ["Disk cleanup", "Restart / power cycle", "Driver / patch update", "Auto-cleared / monitoring"]       # three device-scope classes and one that is not
EARLIER = {"tel_similarity_knn", "tel_class_prior", "tel_gaussian_nb", "tel_logistic", "tel_random_forest", "tel_extra_trees", "tel_hist_gb", "text_cosine_knn", "hybrid_tfidf_telemetry",
           "late_fusion", "early_fusion", "stacking"}


FEATURE_SET_METHODS = ("tel_similarity_knn", "tel_class_prior", "tel_logistic", "tel_random_forest", "tel_hist_gb")


@pytest.fixture(scope="module")
def union_script():
    spec = importlib.util.spec_from_file_location("fix_grid_union", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def cfg():
    return config.load_contest_config("fix_classifier")


@pytest.fixture(scope="module")
def checked(union_script):
    if not HAVE_ARCHIVE:
        pytest.skip("_archive/ holds no 7_root_cause_results.json")
    return union_script.check()


# ------------------------------------------------------------------------------------------------ completeness against the archive
def test_every_archived_configuration_is_one_setting_of_the_contest_and_nothing_else_is_marked(checked):
    assert checked["union"] == 1729 and checked["marked"] == 1729 + 353          # the three boards, and the 353 settings of the feature-set rows
    assert sorted(checked["by_candidate"].items()) == sorted({
        "tel_similarity_knn": 720, "tel_similarity_knn_device": 720, "tel_class_prior": 1, "tel_class_prior_device": 1, "tel_gaussian_nb": 4, "tel_gaussian_nb_device": 4,
        "tel_logistic": 24, "tel_logistic_device": 24, "tel_random_forest": 32, "tel_random_forest_device": 32, "tel_extra_trees": 16, "tel_extra_trees_device": 16,
        "tel_hist_gb": 16, "tel_hist_gb_device": 16, "text_cosine_knn": 12, "hybrid_tfidf_telemetry": 66, "late_fusion": 9, "early_fusion": 4, "stacking": 1,
        "text_logistic": 8, "text_complement_nb": 3}.items())


def test_the_archived_files_hold_the_same_1933_pairs_and_the_union_adds_up(checked):
    # 15 files until 28 Oct 2026; step 10h2 deleted the two copies in _archive/artifacts (pre_topup, pre_d11), 13 remain (outputs/, reports_old/); every file holds the same 1,933 pairs
    n = len(checked["per_board"])
    assert n == 13 and all(v == {"B": 307, "C": 813, "Cd": 813} for v in checked["per_board"].values())
    assert sum(v["B"] + v["C"] + v["Cd"] for v in checked["per_board"].values()) == checked["entries"] == n * 1933
    boards = Counter(checked["boards_of"].values())
    assert boards == {("B",): 103, ("B", "C"): 204, ("C",): 609, ("Cd",): 813}          # 1,933 pairs - the 204 telemetry-only settings that boards B and C share = 1,729


def test_two_earlier_settings_equal_settings_the_contest_already_had(checked):
    assert len(checked["overlap_with_current"]) == 2
    assert {k.split("|")[0] for k in checked["overlap_with_current"]} == {"text_logistic", "text_complement_nb"}


def test_the_csv_lists_every_setting_with_its_versions_and_matches_the_grid(cfg, union_script):
    rows = list(csv.DictReader((ROOT / "docs" / "build_log" / "FIX_GRID_UNION.csv").open(encoding="utf-8")))
    grid = expand_grid(cfg)
    assert [(r["candidate"], json.loads(r["params_json"])) for r in rows] == [(s.candidate_name, s.params) for s in grid]
    assert len({r["setting_id"] for r in rows}) == len(rows)
    by_source = Counter(r["source"] for r in rows)
    assert by_source == {"current plan": 283 - 2, "both": 2, "earlier study": 1727 + 353}
    for r in rows:
        if r["source"] == "earlier study":
            assert r["versions"] == "v4,v5" and r["old_boards"] and r["old_label"]
        if r["source"] == "current plan":
            assert r["versions"] == "current" and not r["old_boards"]
        if r["source"] == "both":
            assert r["versions"] == "v4,v5,current"


def test_the_results_document_marks_every_table_as_older_data():
    text = (ROOT / "docs" / "build_log" / "FIX_EARLIER_RESULTS.md").read_text(encoding="utf-8")
    tables = [i for i, line in enumerate(text.splitlines()) if line.startswith("|---")]
    lines = text.splitlines()
    for i in tables:
        block = "\n".join(lines[max(0, i - 6):i])
        assert "older data" in block, f"a table near line {i} is not marked older data"
    assert "v6 has no fix study" in text


# ------------------------------------------------------------------------------------------------ provenance, tiers, earlier settings
def test_every_block_of_the_earlier_study_is_marked_tier_2_with_its_versions(cfg):
    for c in cfg["candidates"]:
        if c["name"] in EARLIER | {n + "_device" for n in EARLIER} | {n + "_device_extra" for n in FEATURE_SET_METHODS}:
            blocks = c.get("grids") or [c]
            assert all(b.get("origin") == ["v4", "v5"] and int(b.get("tier", 2)) == 2 for b in blocks), c["name"]
    assert {s.candidate_name for s in expand_grid(cfg) if s.tier == 1} == {"most_common_fix", "text_logistic", "text_ridge", "text_linear_svm", "nearest_tickets", "hybrid_text_telemetry",
                                                                           "text_sgd", "text_complement_nb", "text_lightgbm"}


def test_the_283_settings_of_before_are_unchanged_and_the_new_ones_come_after_them(cfg):
    before = json.loads((ROOT / "tests" / "fixtures" / "fix_classifier_before_3b.json").read_text())["settings"]
    now = expand_grid(cfg)
    by = {}
    for s in now:
        by.setdefault(s.candidate_name, []).append(s)
    old_by = {}
    for o in before:
        old_by.setdefault(o["candidate"], []).append(o)
    for cand, lst in old_by.items():
        for i, o in enumerate(lst):
            x = by[cand][i]
            assert (x.params, x.tier, x.reference, x.simplicity_rank) == (o["params"], o["tier"], o["reference"], o["simplicity_rank"]), f"{cand}[{i}] changed"
    assert len(before) == 283 and len(now) == 283 + 1727 + 353
    assert [c["name"] for c in cfg["candidates"]][:9] == list(old_by)                       # the candidates keep their order; the earlier study comes after


# ------------------------------------------------------------------------------------------------ the candidates on synthetic tickets
def tickets():
    tr, va, classes = text_tables(n_train=160, n_valid=60)
    mapping = dict(zip(classes, CLASSES))
    for t in (tr, va):
        t["resolution"] = t["resolution"].map(mapping)
    return tr, va


def candidate(cfg, name):
    c = copy.deepcopy(cfg)
    c["tickets"]["min_class_cases"] = 5
    fam = next(x["family"] for x in c["candidates"] if x["name"] == name)
    return FT.FixCandidate(name, fam, 1, c, store=FakeStore())


REPRESENTATIVE = [
    ("tel_similarity_knn", {"sim": "rf", "leaf": 5, "k": 5, "weighting": "similarity", "prior_blend": 0.2}), ("tel_similarity_knn", {"sim": "jaccard", "pct": 90, "k": 3, "weighting": "uniform", "prior_blend": 0}),
    ("tel_similarity_knn", {"sim": "nca", "n": 10, "k": 10, "weighting": "uniform", "prior_blend": 0.4}), ("tel_similarity_knn", {"sim": "pca", "n": 20, "k": 1, "weighting": "similarity", "prior_blend": 0.6}),
    ("tel_similarity_knn", {"sim": "importance", "k": 20, "weighting": "uniform", "prior_blend": 0}), ("tel_similarity_knn", {"sim": "manhattan", "k": 40, "weighting": "similarity", "prior_blend": 0}),
    ("tel_class_prior", {}), ("tel_gaussian_nb", {"prior_blend": 0.2}), ("tel_logistic", {"C": 1, "class_weight": "balanced", "prior_blend": 0}),
    ("tel_random_forest", {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": None, "prior_blend": 0.2}), ("tel_extra_trees", {"min_samples_leaf": 1, "class_weight": "none", "prior_blend": 0}),
    ("tel_hist_gb", {"learning_rate": 0.1, "max_depth": 3, "prior_blend": 0}), ("text_cosine_knn", {"k": 5, "weighting": "similarity"}),
    ("hybrid_tfidf_telemetry", {"sim": "cosine", "alpha": 0.9, "k": 10}), ("late_fusion", {"w": 0.9}), ("early_fusion", {"dims": 50, "model": "LogReg"}), ("stacking", {}),
    ("text_logistic", {"C": 3, "class_weight": "balanced", "ngram_range": [1, 2], "min_df": 1, "sublinear_tf": True}), ("text_complement_nb", {"alpha": 0.1, "ngram_range": [1, 2], "min_df": 1, "sublinear_tf": True}),
]


@pytest.mark.parametrize("name,params", REPRESENTATIVE, ids=[f"{n}-{i}" for i, (n, _) in enumerate(REPRESENTATIVE)])
def test_every_earlier_candidate_scores_every_class_through_fit_score(cfg, name, params):
    tr, va = tickets()
    preds, m, resolved = candidate(cfg, name).fit_score(tr, va, params, 0)
    assert len(preds) == len(va) and m["n_classes"] == 4 and m["scope"] == "all" and 0 <= m["top1"] <= m["top3"] <= 1
    assert sum(sum(r) for r in m["confusion_matrix"]) == len(va)
    assert len(resolved) > len(params)                                                             # the row stores more than the setting (test_resolved_values)
    if name in ("text_cosine_knn", "late_fusion", "hybrid_tfidf_telemetry", "text_logistic"):
        assert m["top1"] > m["reference_top1"] + 0.3, name                                           # the toy words separate the four fixes


def test_a_telemetry_method_with_a_prior_blend_mixes_the_class_shares_of_the_pool(cfg):
    tr, va = tickets()
    cand = candidate(cfg, "tel_gaussian_nb")
    classes = sorted(CLASSES)
    y = tr["resolution"].to_numpy()
    p0, _ = cand.scores(tr, va, {"prior_blend": 0}, classes, y, 0)
    p6, _ = cand.scores(tr, va, {"prior_blend": 0.6}, classes, y, 0)
    prior = pd.Series(y).value_counts(normalize=True).reindex(classes).to_numpy()
    assert np.allclose(p6, 0.4 * p0 + 0.6 * prior) and np.allclose(p6.sum(1), 1)


def test_the_four_prior_blends_and_the_k_variants_of_one_measure_fit_it_once(cfg, monkeypatch):
    tr, va = tickets()
    cand = candidate(cfg, "tel_similarity_knn")
    classes, y = sorted(CLASSES), tr["resolution"].to_numpy()
    FO._CACHE.clear()
    first = FO.Pool(tr, va, y, classes)
    spec = {"sim": "rf", "leaf": 5}
    a = FO.telemetry_similarity(spec, first, 0, cand.t["old_study"])
    b = FO.telemetry_similarity(spec, FO.Pool(tr, va, y, classes), 0, cand.t["old_study"])
    assert a is b                                                                                   # the same content, the same fit
    c = FO.telemetry_similarity(spec, first, 1, cand.t["old_study"])
    assert c is not a                                                                               # another seed is another fit


def test_the_same_seed_gives_the_same_scores_and_another_seed_may_not(cfg):
    tr, va = tickets()
    cand = candidate(cfg, "tel_similarity_knn")
    classes, y = sorted(CLASSES), tr["resolution"].to_numpy()
    p = {"sim": "rf", "leaf": 5, "k": 5, "weighting": "similarity", "prior_blend": 0}
    FO._CACHE.clear()
    a, _ = cand.scores(tr, va, p, classes, y, 3)
    FO._CACHE.clear()
    b, _ = cand.scores(tr, va, p, classes, y, 3)
    assert np.array_equal(a, b)


def test_a_telemetry_pool_with_one_class_is_not_judged(cfg):
    tr, va = tickets()
    tr["has_telemetry"] = tr["resolution"] == CLASSES[0]
    with pytest.raises(Skip):
        candidate(cfg, "tel_logistic").fit_score(tr, va, {"C": 1, "class_weight": "none", "prior_blend": 0}, 0)


def test_only_the_title_and_the_description_reach_the_text_methods(cfg):
    tr, va = tickets()
    cand = candidate(cfg, "text_cosine_knn")
    classes, y = sorted(CLASSES), tr["resolution"].to_numpy()
    a, _ = cand.scores(tr, va, {"k": 3, "weighting": "uniform"}, classes, y, 0)
    FO._CACHE.clear()
    tr2, va2 = tr.copy(), va.copy()
    for t in (tr2, va2):
        t["close_notes"] = t["resolution"]                       # a label-only field: a model that read it would score 1.0
    b, _ = cand.scores(tr2, va2, {"k": 3, "weighting": "uniform"}, classes, y, 0)
    assert np.array_equal(a, b)


# ------------------------------------------------------------------------------------------------ the device-scope board
def test_the_device_board_trains_and_scores_device_scope_classes_only(cfg):
    tr, va = tickets()
    cand = candidate(cfg, "tel_logistic_device")
    preds, m, _ = cand.fit_score(tr, va, {"C": 1, "class_weight": "none", "prior_blend": 0}, 0)
    device = set(cfg["tickets"]["old_study"]["device_scope"])
    assert m["scope"] == "device" and m["n_classes"] == 3 and set(m["classes"]) == set(CLASSES[:3]) <= device
    assert set(preds["true_class"]) <= device and set(preds["pred_class"]) <= device
    assert m["n_valid_tickets"] == int(va["resolution"].isin(device).sum()) < len(va)
    assert m["reference_top3"] == pytest.approx(1.0)                                              # three classes: the top 3 always hold the answer


def test_the_device_board_is_not_judged_when_no_validation_ticket_is_in_scope(cfg):
    tr, va = tickets()
    va["resolution"] = CLASSES[3]
    with pytest.raises(Skip):
        candidate(cfg, "tel_logistic_device").fit_score(tr, va, {"C": 1, "class_weight": "none", "prior_blend": 0}, 0)


def fix_rows(spec):
    """Rows of the result store for decide_fix: (candidate, f1, top3, reference_top3) per fold."""
    rows = []
    for cand, f1, t3, ref3 in spec:
        for fold in ("2026-W36", "2026-W37", "2026-W38", "2026-W39"):
            rows.append({"key": f"{cand}{fold}", "candidate": cand, "family": cand, "scale": "full", "status": "ok", "fold": fold, "seed": 0, "stage": 1, "tier": 1, "frame_hash": "h", "code_hash": "c",
                         "params_json": json.dumps({"setting": {"x": cand}, "reference": cand == "most_common_fix", "simplicity_rank": 1 if cand == "most_common_fix" else 2}),
                         "metrics_json": json.dumps({"f1_macro": f1, "top3": t3, "reference_top3": ref3})})
    return pd.DataFrame(rows)


RULES = {"metric": "f1_macro", "margin": 0.006, "switching": {"min_gain": 0.008, "folds_better": 3}}


def test_a_device_scope_candidate_never_wins_the_contest_and_is_reported_beside_the_winner(cfg):
    rows = fix_rows([("most_common_fix", 0.10, 0.80, 0.80), ("text_logistic", 0.35, 0.90, 0.80), ("tel_logistic_device", 0.90, 0.95, 0.99), ("tel_random_forest_device", 0.80, 0.99, 0.99),
                     ("tel_gaussian_nb_device", 0.95, 0.90, 0.99)])
    body = json.loads(FT.decide_fix("fix_classifier", rows, "full", RULES).read_text())
    assert body["winner"]["candidate"] == "text_logistic" and body["top3_floor"] == pytest.approx(0.80)
    assert {s["candidate"] for s in body["settings"]} == {"most_common_fix", "text_logistic"}
    dev = body["device_scope"]
    assert dev["top3_floor"] == pytest.approx(0.99) and dev["winner"]["candidate"] == "tel_random_forest_device"        # the device floor is its own; the others fall below it
    assert {s["candidate"]: s["passes_floor"] for s in dev["settings"]} == {"tel_logistic_device": False, "tel_random_forest_device": True, "tel_gaussian_nb_device": False}


def test_without_device_rows_the_outcome_has_no_device_board(cfg):
    rows = fix_rows([("most_common_fix", 0.10, 0.80, 0.80), ("text_logistic", 0.35, 0.90, 0.80)])
    body = json.loads(FT.decide_fix("fix_classifier", rows, "full", RULES).read_text())
    assert body["device_scope"] is None and body["winner"]["candidate"] == "text_logistic"
    assert FT.decide_fix("fix_classifier", fix_rows([("tel_logistic_device", 0.5, 0.9, 0.9)]), "full", RULES) is None        # a device board alone decides nothing
