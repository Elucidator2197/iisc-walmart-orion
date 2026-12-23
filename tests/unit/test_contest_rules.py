"""Hand-worked examples for the selector: finalist rule (f), dev rows never in winner.json (g),
tie and switching rules (h), add-on rule. The numbers are written out by hand below."""

import json

import pytest

from ew.contest import selector
from ew.core import paths
from tests.toy.rows import make_row, make_rows_df

FOUR = ["W36", "W37", "W38", "W39"]


def S(name, family, mean, simp=1, ref=False, folds=None):
    folds = folds or [mean] * 4
    return {"setting_id": name, "candidate": name, "family": family, "setting": {"id": name},
            "mean_metric": mean, "simplicity_rank": simp, "reference": ref,
            "fold_scores": dict(zip(FOUR, folds)), "seeds": [0],
            "frame_hashes": ["fh"], "code_hashes": ["ch"]}


RULES = dict(per_family=2, within_noise=0.006, max_per_family=4, include_reference=True)


def ids(chosen):
    return [s["setting_id"] for s in chosen]


def test_finalist_rule_hand_worked():
    # family F means: A .800, B .790, C .786, D .784, E .780, R (reference) .700
    # top 2 = A, B. Anchor = B (.790). C is .004 below -> in. D is .006 below -> in (limit is inclusive).
    # Cap of 4 is now reached, so E (.010 below, and cap) is out. R is the reference -> added on top.
    fam = [S("A", "F", .800), S("B", "F", .790), S("C", "F", .786), S("D", "F", .784),
           S("E", "F", .780), S("R", "F", .700, ref=True)]
    # family G has only two settings -> both
    other = [S("G1", "G", .60), S("G2", "G", .55)]
    out = selector.select_finalists(fam + other, **RULES)
    assert ids(out["F"]) == ["A", "B", "C", "D", "R"]
    assert ids(out["G"]) == ["G1", "G2"]


def test_finalist_rule_setting_just_outside_the_noise_band_is_out():
    # anchor B = .790; C = .783 is .007 below -> out
    fam = [S("A", "F", .800), S("B", "F", .790), S("C", "F", .783)]
    assert ids(selector.select_finalists(fam, **RULES)["F"]) == ["A", "B"]


def test_finalist_rule_reference_already_in_is_not_added_twice():
    fam = [S("A", "F", .80), S("R", "F", .79, ref=True), S("C", "F", .60)]
    assert ids(selector.select_finalists(fam, **RULES)["F"]) == ["A", "R"]


def test_finalist_rule_reference_off():
    fam = [S("A", "F", .80), S("B", "F", .79), S("R", "F", .50, ref=True)]
    out = selector.select_finalists(fam, **{**RULES, "include_reference": False})
    assert ids(out["F"]) == ["A", "B"]


def test_tie_rule_picks_lower_simplicity_rank_inside_margin():
    # X .800 (rank 2), Y .795 (rank 1): difference .005 < .006 -> tie -> Y wins
    w, rule, tie, runner = selector.pick_winner(
        [S("X", "F", .800, simp=2), S("Y", "F", .795, simp=1)], 0.006, dict(min_gain=.008, folds_better=3))
    assert (w["setting_id"], tie, runner["setting_id"]) == ("Y", True, "X")
    assert rule == "tie_lower_simplicity"


def test_tie_rule_difference_of_exactly_the_margin_is_not_a_tie():
    # X .800 vs Y .794: difference .006 is not below .006 -> X wins on score
    w, rule, tie, _ = selector.pick_winner(
        [S("X", "F", .800, simp=2), S("Y", "F", .794, simp=1)], 0.006, dict(min_gain=.008, folds_better=3))
    assert (w["setting_id"], tie, rule) == ("X", False, "highest_mean")


def test_tie_rule_three_way_tie_takes_simplest():
    w, _, tie, _ = selector.pick_winner(
        [S("X", "F", .800, simp=3), S("Y", "F", .798, simp=2), S("Z", "F", .797, simp=1)],
        0.006, dict(min_gain=.008, folds_better=3))
    assert (w["setting_id"], tie) == ("Z", True)


SW = dict(min_gain=0.008, folds_better=3)


def test_switching_rule_passes_with_gain_and_folds():
    ref = S("R", "F", .700, ref=True)
    ch = S("C", "F", .710, simp=2, folds=[.71, .71, .71, .71])      # gain .010, better on 4 of 4
    w, rule, _, _ = selector.pick_winner([ch, ref], 0.006, SW)
    assert w["setting_id"] == "C" and rule.startswith("switching_passed")


def test_switching_rule_fails_when_gain_too_small():
    ref = S("R", "F", .700, ref=True)
    ch = S("C", "F", .707, simp=2)                                  # gain .007 < .008
    w, rule, _, runner = selector.pick_winner([ch, ref], 0.006, SW)
    assert w["setting_id"] == "R" and rule.startswith("switching_failed_kept_reference")
    assert runner["setting_id"] == "C"


def test_switching_rule_fails_when_better_on_only_two_folds():
    ref = S("R", "F", .700, ref=True)
    ch = S("C", "F", .712, simp=2, folds=[.75, .75, .69, .69])      # gain .012, but better on 2 of 4
    w, rule, _, _ = selector.pick_winner([ch, ref], 0.006, SW)
    assert w["setting_id"] == "R" and "folds_better=2" in rule


def test_switching_rule_passes_with_three_of_four_folds():
    ref = S("R", "F", .700, ref=True)
    ch = S("C", "F", .712, simp=2, folds=[.75, .75, .75, .60])      # mean .7125, better on 3 of 4
    ch["mean_metric"] = .7125
    w, rule, _, _ = selector.pick_winner([ch, ref], 0.006, SW)
    assert w["setting_id"] == "C"


def test_addon_rule():
    base = S("B", "F", .700)
    ok = S("AB", "F", .720, folds=[.72, .72, .72, .72])
    assert selector.evaluate_addon_rule(base, ok, .02, 3) == (True, .02, 4)
    small = S("AB2", "F", .719, folds=[.719] * 4)
    assert selector.evaluate_addon_rule(base, small, .02, 3)[0] is False
    two = S("AB3", "F", .730, folds=[.80, .80, .66, .66])
    assert selector.evaluate_addon_rule(base, two, .02, 3)[0] is False


def _rules():
    return {"metric": "roc_auc", "margin": .006, "switching": SW}


def test_dev_rows_never_reach_winner_json():
    rows = [make_row(key=f"d{i}", scale="dev", fold=f, metric_value=.8) for i, f in enumerate(FOUR)]
    df = make_rows_df(rows)
    assert selector.build_winner("toy", df, "full", _rules()) is None      # no full rows -> nothing
    assert not paths.get_winner_path("toy", "full").exists()
    p = selector.build_winner("toy", df, "dev", _rules())
    assert p.name == "winner_dev.json"
    data = json.loads(p.read_text())
    assert data["not_for_freeze"] is True and data["scale"] == "dev"
    assert not paths.get_winner_path("toy", "full").exists()


def test_write_winner_full_refuses_non_full_source_rows():
    w = S("W", "F", .8) | {"reference": False}
    with pytest.raises(ValueError, match="full-scale rows only"):
        selector.write_winner("toy", "full", w, "r", False, "fh", "ch", source_scales=["dev", "full"])
    assert not paths.get_winner_path("toy", "full").exists()


def test_full_winner_json_content_and_mixed_scale_input():
    rows = [make_row(key=f"d{i}", scale="dev", fold=f, metric_value=.95, setting={"C": 1})
            for i, f in enumerate(FOUR)]
    rows += [make_row(key=f"f{i}", scale="full", fold=f, metric_value=.70, setting={"C": 2},
                      frame_hash="fh_valid") for i, f in enumerate(FOUR)]
    p = selector.build_winner("toy", make_rows_df(rows), "full", _rules())
    data = json.loads(p.read_text())
    assert data["setting"]["params"] == {"C": 2}            # the dev rows (.95) did not leak in
    assert data["numbers"]["mean_metric"] == pytest.approx(.70)
    assert data["not_for_freeze"] is False and data["tie_flag"] is False
    assert data["frame_hash"] == "fh_valid" and data["code_hash"] == "ch"
    assert {"setting", "rule", "numbers", "runner_up", "tie_flag", "frame_hash", "code_hash"} <= set(data)


def test_family_screen_verdicts():
    dev = [S("A", "F", .9), S("B", "F", .8), S("X", "G", .7), S("Y", "G", .6)]
    full = [S("A", "F", .7), S("B", "F", .6), S("Y", "G", .65), S("X", "G", .5)]
    v = selector.family_screen(dev, full)
    assert v["F"]["verdict"] == "trusted"
    assert v["G"]["verdict"] == "untrusted"
    assert selector.family_screen(dev, [])["F"]["verdict"] == "pending"
