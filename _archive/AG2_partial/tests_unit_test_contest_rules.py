"""Unit tests for finalist, tie-breaking, switching, and winner rules."""

import json
from pathlib import Path
import pandas as pd
import pytest

from ew.contest.selector import (
    select_finalists,
    evaluate_tie_and_switching,
    evaluate_addon_rule,
    write_winner,
)
from ew.core import paths


def test_finalist_rule_hand_worked_example():
    """f. Hand-worked test of the finalist rule:
    Per family:
    - 2 best settings by mean metric
    - Settings within 0.006 of the 2nd place up to 4 per family
    - Plus any setting marked reference
    """
    # Create hand-crafted DataFrame representing 6 settings for family 'forest'
    # Setting 1: 0.850 (best)
    # Setting 2: 0.840 (second best) -> cutoff is 0.840 - 0.006 = 0.834
    # Setting 3: 0.836 (within 0.006 of 2nd) -> included (3rd)
    # Setting 4: 0.835 (within 0.006 of 2nd) -> included (4th, hits max 4)
    # Setting 5: 0.834 (within 0.006 of 2nd) -> excluded because max 4 reached
    # Setting 6: 0.810 (poor score, but marked reference) -> included via reference rule
    records = []
    scores = [0.850, 0.840, 0.836, 0.835, 0.834, 0.810]
    for i, s in enumerate(scores):
        is_ref = (i == 5)
        for fold in ["W36", "W37", "W38", "W39"]:
            records.append({
                "candidate": f"cand_{i+1}",
                "family": "forest",
                "params_json": json.dumps({"depth": i+1, "reference": is_ref}),
                "status": "ok",
                "fold": fold,
                "metrics_json": json.dumps({"roc_auc": s}),
                "simplicity_rank": i + 1,
            })

    dev_df = pd.DataFrame(records)
    finalists_map = select_finalists(dev_df, metric_name="roc_auc", within_noise=0.006, max_per_family=4)

    forest_finalists = finalists_map["forest"]
    selected_cands = [f["candidate"] for f in forest_finalists]

    assert "cand_1" in selected_cands  # 1st place
    assert "cand_2" in selected_cands  # 2nd place
    assert "cand_3" in selected_cands  # within 0.006
    assert "cand_4" in selected_cands  # within 0.006 (hits cap of 4)
    assert "cand_5" not in selected_cands  # exceeds cap of 4
    assert "cand_6" in selected_cands  # reference setting must be included
    assert len(forest_finalists) == 5  # 4 by performance + 1 reference


def test_tie_rule_hand_worked_example():
    """h. Hand-worked test of tie rule:
    Difference < 0.006 is a tie; simpler setting (lower simplicity rank) wins.
    """
    setting_complex = {
        "candidate": "complex_rf",
        "mean_metric": 0.8005,
        "simplicity_rank": 3,
        "params": {"n_estimators": 500},
        "fold_scores": {"W36": 0.80, "W37": 0.80, "W38": 0.80, "W39": 0.80},
    }
    setting_simple = {
        "candidate": "simple_lr",
        "mean_metric": 0.8000,  # difference is 0.0005 < 0.006
        "simplicity_rank": 1,   # simpler!
        "params": {"C": 1.0},
        "fold_scores": {"W36": 0.80, "W37": 0.80, "W38": 0.80, "W39": 0.80},
    }

    ranked = [setting_complex, setting_simple]
    winner, rule, tie_flag = evaluate_tie_and_switching(ranked)

    assert tie_flag is True
    assert winner["candidate"] == "simple_lr"
    assert "simplicity" in rule


def test_switching_rule_hand_worked_example():
    """h. Hand-worked test of switching rule:
    Switch from reference requires gain >= 0.008 and better on >= 3 of 4 folds.
    """
    reference = {
        "candidate": "reference_forest",
        "mean_metric": 0.7832,
        "simplicity_rank": 2,
        "params": {"n_estimators": 400},
        "fold_scores": {"W36": 0.7736, "W37": 0.7670, "W38": 0.7961, "W39": 0.7960},
    }

    # Case 1: Gain is high (+0.010 > 0.008), but only better on 2 folds -> Should FAIL to switch
    challenger_fail = {
        "candidate": "challenger_fail",
        "mean_metric": 0.7932,
        "simplicity_rank": 2,
        "params": {"n_estimators": 600},
        "fold_scores": {"W36": 0.8200, "W37": 0.8100, "W38": 0.7700, "W39": 0.7700},
    }
    winner, rule, _ = evaluate_tie_and_switching([challenger_fail, reference], reference_setting=reference)
    assert winner["candidate"] == "reference_forest"
    assert "switching_rule_failed" in rule

    # Case 2: Gain is +0.010 (> 0.008) and better on 3 folds -> Should PASS and switch
    challenger_pass = {
        "candidate": "challenger_pass",
        "mean_metric": 0.7950,
        "simplicity_rank": 2,
        "params": {"n_estimators": 600},
        "fold_scores": {"W36": 0.7900, "W37": 0.7800, "W38": 0.8100, "W39": 0.7900},
    }
    winner, rule, _ = evaluate_tie_and_switching([challenger_pass, reference], reference_setting=reference)
    assert winner["candidate"] == "challenger_pass"
    assert "switching_rule_passed" in rule


def test_dev_row_cannot_reach_winner_json(tmp_path, monkeypatch):
    """g. A dev row can never reach winner.json (it writes winner_dev.json)."""
    contest = "test_contest_dev"
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: tmp_path / (c or ""))

    setting = {"candidate": "model", "mean_metric": 0.75}

    # Dev scale call
    dev_path = write_winner(
        contest=contest,
        scale="dev",
        winner_dict=setting,
        rule="test_dev",
        tie_flag=False,
        frame_hash="h1",
        code_hash="c1",
    )
    assert dev_path.name == "winner_dev.json"
    assert not (tmp_path / contest / "winner.json").exists()

    data = json.loads(dev_path.read_text())
    assert data["frozen"] is False
    assert data["scale"] == "dev"

    # Full scale call
    full_path = write_winner(
        contest=contest,
        scale="full",
        winner_dict=setting,
        rule="test_full",
        tie_flag=False,
        frame_hash="h1",
        code_hash="c1",
    )
    assert full_path.name == "winner.json"
    full_data = json.loads(full_path.read_text())
    assert full_data["frozen"] is True
    assert full_data["scale"] == "full"

