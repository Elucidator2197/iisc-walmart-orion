"""ROUNDS step 0c: a family the predictor contest caps (KNN, RBF SVM) is never fitted on all rows by any contest, and an A+B placeholder setting cannot run.
Synthetic tables only."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ew.contest.grid import expand_grid
from ew.core import config
from ew.predictor import a_plus_b as AB
from ew.predictor import families
from ew.predictor.contests import FACTORIES

CONTESTS = ["predictor", "a_plus_b", "macs", "addons", "extras", "issue_type"]


def test_the_capped_families_and_their_caps_come_from_the_predictor_yaml():
    assert families.family_sample_caps() == {"knn": 50000, "rbf_svm": 20000}


def test_no_contest_builds_an_uncapped_instance_of_a_capped_family():
    caps = families.family_sample_caps()
    for c in config.load_project_config()["run_order"]:
        name = c["contest"]
        cfg = config.load_contest_config(name)
        cands = FACTORIES[name](cfg)
        for cname, cand in cands.items():
            fam = getattr(cand, "family", None)
            if fam not in caps:
                continue
            if name in ("predictor", "macs"):                       # every setting of the grid
                for s in [x for x in expand_grid(cfg) if x.candidate_name == cname]:
                    assert families.effective_sample_cap(fam, s.params) in (s.params.get("train_sample") or caps[fam], ), (name, cname, s.params)
            # every contest: the family default applies even to a setting with no train_sample of its own
            assert families.effective_sample_cap(fam, {}) == caps[fam], (name, cname)
    # the ensembles of the predictor fit their members on the rows they are given: no member may be a capped family
    for s in expand_grid(config.load_contest_config("predictor")):
        if s.candidate_name in ("voting_ensemble", "stacking_ensemble"):
            assert not {m["family"] for m in s.params["members"]} & set(caps), s.params


@pytest.mark.parametrize("family,cap", [("rbf_svm", 20000), ("knn", 50000)])
def test_the_cap_is_applied_to_a_setting_without_train_sample(family, cap):
    n = cap + 5000
    train = pd.DataFrame({"x": np.arange(n), "label": np.zeros(n, int)})
    cand = families.FamilyCandidate(family, 1, {})
    out, _ = cand.prepare(train, train.iloc[:5], {}, 0)
    assert len(out) == cap
    out2, _ = cand.prepare(train, train.iloc[:5], {"train_sample": 1000}, 0)
    assert len(out2) == 1000                                          # a setting's own cap still wins
    other = families.FamilyCandidate("random_forest", 1, {})
    assert len(other.prepare(train, train.iloc[:5], {}, 0)[0]) == n    # an uncapped family is untouched


def test_the_a_plus_b_candidate_for_a_capped_family_applies_the_same_cap():
    cfg = config.load_contest_config("a_plus_b")
    cand = FACTORIES["a_plus_b"](cfg)["rbf_svm"]
    train = pd.DataFrame({"x": np.arange(30000), "label": np.zeros(30000, int)})
    assert len(cand.prepare(train, train.iloc[:5], {"C": 1}, 0)[0]) == 20000


def test_an_a_plus_b_placeholder_setting_cannot_run():
    cfg = config.load_contest_config("a_plus_b")
    cand = FACTORIES["a_plus_b"](cfg)["random_forest"]
    valid = pd.DataFrame({"week": ["2026-W38"] * 3})
    train = pd.DataFrame({"x": [1, 2, 3], "label": [0, 1, 0]})
    with pytest.raises(ValueError, match="placeholder"):
        cand.fit_score(train, valid, {"score_set": "none", "part": "test"}, 0)


def test_the_real_a_plus_b_settings_carry_the_model_parameters_of_b():
    win = {"candidate": "rbf_svm", "family": "rbf_svm", "params": {"C": 1, "gamma": "scale", "class_weight": "balanced", "train_sample": 20000, "profile_codes": False}}
    cfg = config.load_contest_config("a_plus_b")
    for s in AB.part1_settings(win, cfg):
        assert set(s.params) - {"score_set", "part"} == set(win["params"]) and s.params["part"] == "test"
    fins = [{"candidate": "rbf_svm", "family": "rbf_svm", "setting": win["params"], "simplicity_rank": 13}]
    for s in AB.part2_settings(fins, "top1", win):
        assert set(s.params) - {"score_set", "part"} == set(win["params"]) and s.params["part"] == "finalists"
