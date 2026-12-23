"""Selection logic and finalist rules for Orion Early Warning contests.

Implements:
- Finalist rule per family (top 2, within 0.006 of 2nd up to 4, plus reference).
- Tie rule (margin < 0.006 resolved by simplicity rank).
- Switching rule (gain >= 0.008 and better on >= 3 of 4 folds).
- Add-on rule (gain >= 0.02 and better on >= 3 of 4 folds).
- winner.json generation (full scale only; smoke/dev write winner_<scale>.json).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from ew.core import paths

TIE_MARGIN = 0.006
SWITCHING_MIN_GAIN = 0.008
SWITCHING_FOLDS_BETTER = 3
ADDON_MIN_GAIN = 0.02
ADDON_FOLDS_BETTER = 3


def select_finalists(
    dev_rows_df: pd.DataFrame,
    metric_name: str = "roc_auc",
    within_noise: float = TIE_MARGIN,
    max_per_family: int = 4,
    include_reference: bool = True,
) -> Dict[str, List[Dict[str, Any]]]:
    """Select finalist settings per family from dev-scale results.

    Rule:
    Per family:
    - 2 settings with best mean metric over folds.
    - Plus any setting within `within_noise` (0.006) of the 2nd place (at most 4 per family).
    - Plus the setting marked reference.
    """
    finalists_by_family: Dict[str, List[Dict[str, Any]]] = {}
    if dev_rows_df.empty:
        return finalists_by_family

    ok_rows = dev_rows_df[dev_rows_df["status"] == "ok"].copy()
    if ok_rows.empty:
        return finalists_by_family

    # Extract primary metric per row
    def _extract_metric(m_json: str) -> float:
        try:
            m = json.loads(m_json)
            return float(m.get(metric_name, 0.0))
        except Exception:
            return 0.0

    ok_rows["val_metric"] = ok_rows["metrics_json"].apply(_extract_metric)

    # Group by family and setting signature (candidate + params_json)
    for family, fam_group in ok_rows.groupby("family"):
        # Mean score per setting
        settings_perf = []
        for (cand, p_json), s_group in fam_group.groupby(["candidate", "params_json"]):
            mean_score = s_group["val_metric"].mean()
            # Check if reference setting
            is_ref = False
            simplicity = 1
            sample_row = s_group.iloc[0]
            try:
                p_dict = json.loads(p_json)
                is_ref = bool(p_dict.get("reference", False) or s_group.get("tier", 1).iloc[0] == 1 and sample_row.get("candidate", "") == "reference")
            except Exception:
                p_dict = {}

            settings_perf.append({
                "candidate": cand,
                "family": str(family),
                "params_json": p_json,
                "params": p_dict,
                "mean_metric": mean_score,
                "reference": is_ref,
                "simplicity_rank": int(sample_row.get("simplicity_rank", 1)),
                "fold_scores": dict(zip(s_group["fold"], s_group["val_metric"])),
            })

        # Sort descending by mean metric, then by lower simplicity rank
        settings_perf.sort(key=lambda x: (-x["mean_metric"], x["simplicity_rank"]))

        selected: List[Dict[str, Any]] = []
        if len(settings_perf) <= 2:
            selected = list(settings_perf)
        else:
            selected.append(settings_perf[0])
            selected.append(settings_perf[1])
            cutoff = settings_perf[1]["mean_metric"] - within_noise

            for s in settings_perf[2:]:
                if len(selected) >= max_per_family:
                    break
                if s["mean_metric"] >= cutoff:
                    selected.append(s)

        if include_reference:
            # Check if a reference setting was omitted
            for s in settings_perf:
                if s["reference"] and s not in selected:
                    selected.append(s)

        finalists_by_family[str(family)] = selected

    return finalists_by_family


def evaluate_tie_and_switching(
    ranked_settings: List[Dict[str, Any]],
    reference_setting: Optional[Dict[str, Any]] = None,
    tie_margin: float = TIE_MARGIN,
    switching_min_gain: float = SWITCHING_MIN_GAIN,
    switching_folds_better: int = SWITCHING_FOLDS_BETTER,
) -> Tuple[Dict[str, Any], str, bool]:
    """Apply tie breaking and switching rules to select the winner.

    Returns
    -------
    winner : Dict[str, Any]
    rule_applied : str
    tie_flag : bool
    """
    if not ranked_settings:
        raise ValueError("No settings available for selection")

    if len(ranked_settings) == 1:
        return ranked_settings[0], "only_candidate", False

    top_setting = ranked_settings[0]
    runner_up = ranked_settings[1]

    # Check for tie
    score_diff = top_setting["mean_metric"] - runner_up["mean_metric"]
    tie_flag = abs(score_diff) < tie_margin

    if tie_flag:
        # Lower simplicity rank wins
        if runner_up["simplicity_rank"] < top_setting["simplicity_rank"]:
            top_setting = runner_up
            rule_applied = "tie_breaker_simplicity"
        else:
            rule_applied = "tie_breaker_top_rank"
    else:
        rule_applied = "highest_mean_metric"

    # If reference setting is present and differs from top_setting, check switching rule
    if reference_setting is not None and top_setting != reference_setting:
        ref_mean = reference_setting["mean_metric"]
        gain = top_setting["mean_metric"] - ref_mean

        ref_folds = reference_setting.get("fold_scores", {})
        cand_folds = top_setting.get("fold_scores", {})
        common_folds = set(ref_folds.keys()).intersection(set(cand_folds.keys()))

        better_count = sum(1 for f in common_folds if cand_folds[f] > ref_folds[f])

        if gain >= switching_min_gain and better_count >= switching_folds_better:
            rule_applied = f"switching_rule_passed (gain={gain:.4f}, folds={better_count})"
        else:
            top_setting = reference_setting
            rule_applied = f"switching_rule_failed (retained reference: gain={gain:.4f}, folds={better_count})"

    return top_setting, rule_applied, tie_flag


def evaluate_addon_rule(
    base_setting: Dict[str, Any],
    addon_setting: Dict[str, Any],
    addon_min_gain: float = ADDON_MIN_GAIN,
    addon_folds_better: int = ADDON_FOLDS_BETTER,
) -> Tuple[bool, float, int]:
    """Test whether an addon setting meets the addon rule over the base setting.

    Requires mean gain >= 0.02 and better on at least 3 of 4 folds.
    """
    gain = addon_setting["mean_metric"] - base_setting["mean_metric"]
    base_folds = base_setting.get("fold_scores", {})
    addon_folds = addon_setting.get("fold_scores", {})
    common_folds = set(base_folds.keys()).intersection(set(addon_folds.keys()))

    better_count = sum(1 for f in common_folds if addon_folds[f] > base_folds[f])
    passed = (gain >= addon_min_gain) and (better_count >= addon_folds_better)
    return passed, gain, better_count


def write_winner(
    contest: str,
    scale: str,
    winner_dict: Dict[str, Any],
    rule: str,
    tie_flag: bool,
    frame_hash: str,
    code_hash: str,
    runner_up: Optional[Dict[str, Any]] = None,
) -> Path:
    """Save winner specification to JSON according to scale."""
    target_path = paths.get_winner_path(contest, scale=scale)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "contest": contest,
        "scale": scale,
        "frozen": (scale.lower() == "full"),
        "rule": rule,
        "tie_flag": tie_flag,
        "winner": winner_dict,
        "runner_up": runner_up,
        "frame_hash": frame_hash,
        "code_hash": code_hash,
    }

    tmp_path = target_path.with_suffix(".tmp.json")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    tmp_path.replace(target_path)
    return target_path

