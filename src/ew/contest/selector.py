"""Selection logic for Orion Early Warning contests: finalists, ties, switching and add-on rules.

Every threshold comes from the YAML files (rules_from_config); none is typed here (rule 8).
Settings are built only from saved ResultStore rows (setting_table).

- Finalist rule, per family: the best `per_family` settings by mean metric over folds, plus any
  setting within `within_noise` of the last of those (at most `max_per_family`), plus the setting
  marked reference.
- Tie rule: settings whose mean is less than `margin` below the best are tied; the lowest
  simplicity rank wins.
- Switching rule: a challenger replaces the reference only with a gain of at least `min_gain`
  and better on at least `folds_better` folds.
- Add-on rule: same shape with the add-on thresholds.
- winner.json is built from full-scale rows only; smoke and dev write winner_<scale>.json,
  marked not for freeze.
- Only a row that counts is ranked (AG8 decision 2): status ok, and, when the caller gives `current`, the current code, config and
  frame hash (ew.contest.current). A failed, skipped or trimmed row, or a row of other hashes, is ignored.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ew.contest import current as CU
from ew.core import paths
from ew.core.hashing import canonical_json

EPS_DIGITS = 9  # compare rounded differences so 0.806 - 0.800 counts as 0.006


def rules_from_config(project_cfg: Dict[str, Any], contest_cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve the selection rules: contest YAML `selection` overrides project.yaml."""
    sel = contest_cfg.get("selection") or {}
    fin = project_cfg["finalists"]
    return {
        "metric": sel.get("metric") or contest_cfg.get("metric"),
        "margin": float(sel.get("margin", project_cfg["seed_noise"])),
        "switching": dict(sel.get("switching") or project_cfg["rules"]["switching"]),
        "addon": dict(sel.get("addon") or project_cfg["rules"]["addon"]),
        "finalists": {
            "per_family": int(fin["per_family"]),
            "within_noise": float(sel.get("margin", fin["within_noise"])),
            "max_per_family": int(fin["max_per_family"]),
            "include_reference": bool(fin["include_reference"]),
            "top_for_seeds": int(fin["top_for_seeds"]),
        },
    }


def _diff(a: float, b: float) -> float:
    return round(float(a) - float(b), EPS_DIGITS)


def setting_table(rows_df: pd.DataFrame, scale: str, metric: str, current: Optional[CU.Current] = None) -> List[Dict[str, Any]]:
    """Build one entry per (candidate, setting) from the rows of one scale that count (status ok; with `current`, also the current code, config and frame hash).

    mean_metric is the mean over folds of the per-fold mean over seeds.
    """
    if rows_df is None or rows_df.empty:
        return []
    sub = rows_df[(rows_df["scale"] == scale) & (rows_df["status"] == "ok")]
    if current is not None and len(sub):
        sub = CU.counted(sub, current)
    entries: Dict[str, Dict[str, Any]] = {}
    for _, r in sub.iterrows():
        p = json.loads(r["params_json"])
        m = json.loads(r["metrics_json"])
        if metric not in m or m[metric] is None or (isinstance(m[metric], float) and m[metric] != m[metric]):
            continue          # a fold that cannot be scored (no cases) has no value; it is not counted
        sid = canonical_json({"candidate": r["candidate"], "setting": p["setting"]})
        e = entries.setdefault(sid, {
            "setting_id": sid,
            "candidate": r["candidate"],
            "family": r["family"],
            "setting": p["setting"],
            "reference": bool(p.get("reference", False)),
            "simplicity_rank": int(p.get("simplicity_rank", 1)),
            "tier": int(r["tier"]),
            "_scores": {},
            "seeds": set(),
            "frame_hashes": set(),
            "code_hashes": set(),
        })
        e["_scores"].setdefault(str(r["fold"]), []).append(float(m[metric]))
        e["seeds"].add(int(r["seed"]))
        e["frame_hashes"].add(r["frame_hash"])
        e["code_hashes"].add(r["code_hash"])
    out = []
    for e in entries.values():
        fold_scores = {f: sum(v) / len(v) for f, v in sorted(e.pop("_scores").items())}
        e["fold_scores"] = fold_scores
        e["mean_metric"] = sum(fold_scores.values()) / len(fold_scores)
        e["seeds"] = sorted(e["seeds"])
        e["frame_hashes"] = sorted(e["frame_hashes"])
        e["code_hashes"] = sorted(e["code_hashes"])
        out.append(e)
    return rank(out)


def rank(settings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort best first: higher mean, then lower simplicity rank."""
    return sorted(settings, key=lambda s: (-round(s["mean_metric"], 12), s["simplicity_rank"], s.get("setting_id", "")))


def select_finalists(
    settings: List[Dict[str, Any]],
    per_family: int,
    within_noise: float,
    max_per_family: int,
    include_reference: bool,
) -> Dict[str, List[Dict[str, Any]]]:
    """Apply the finalist rule to dev-scale settings, per family."""
    by_family: Dict[str, List[Dict[str, Any]]] = {}
    for s in rank(settings):
        by_family.setdefault(s["family"], []).append(s)

    out: Dict[str, List[Dict[str, Any]]] = {}
    for fam, ranked in by_family.items():
        chosen = ranked[:per_family]
        if len(ranked) > per_family and chosen:
            anchor = chosen[-1]["mean_metric"]
            for s in ranked[per_family:]:
                if len(chosen) >= max_per_family:
                    break
                if _diff(anchor, s["mean_metric"]) <= within_noise:
                    chosen.append(s)
        if include_reference:
            for s in ranked:
                if s["reference"] and s not in chosen:
                    chosen.append(s)
        out[fam] = chosen
    return out


def family_screen(dev_table: List[Dict[str, Any]], full_table: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Compare, per family, the dev order with the full order.

    verdict: 'trusted' (full winner is the dev first place), 'untrusted' (it is not; the rest of
    the family's grid is queued for Tier 2 at full scale), 'pending' (no full rows yet).
    """
    out: Dict[str, Dict[str, Any]] = {}
    families = sorted({s["family"] for s in dev_table} | {s["family"] for s in full_table})
    for fam in families:
        dev = rank([s for s in dev_table if s["family"] == fam])
        full = rank([s for s in full_table if s["family"] == fam])
        if dev and full:
            verdict = "trusted" if dev[0]["setting_id"] == full[0]["setting_id"] else "untrusted"
        else:
            verdict = "pending"
        out[fam] = {"dev_order": dev, "full_order": full, "verdict": verdict}
    return out


def _folds_better(challenger: Dict[str, Any], other: Dict[str, Any]) -> int:
    a, b = challenger.get("fold_scores", {}), other.get("fold_scores", {})
    return sum(1 for f in set(a) & set(b) if _diff(a[f], b[f]) > 0)


def pick_winner(
    settings: List[Dict[str, Any]],
    margin: float,
    switching: Dict[str, Any],
) -> Tuple[Dict[str, Any], str, bool, Optional[Dict[str, Any]]]:
    """Choose the winner: tie rule first, then the switching rule against the reference.

    Returns (winner, rule text, tie flag, runner-up).
    """
    ranked = rank(settings)
    if not ranked:
        raise ValueError("No settings available for selection")
    if len(ranked) == 1:
        return ranked[0], "only_setting", False, None

    top = ranked[0]
    tied = [s for s in ranked if _diff(top["mean_metric"], s["mean_metric"]) < margin]
    tie_flag = len(tied) > 1
    winner = min(tied, key=lambda s: (s["simplicity_rank"], -s["mean_metric"]))
    rule = "tie_lower_simplicity" if tie_flag and winner is not top else (
        "tie_kept_top" if tie_flag else "highest_mean")

    reference = next((s for s in ranked if s["reference"]), None)
    if reference is not None and winner is not reference:
        gain = _diff(winner["mean_metric"], reference["mean_metric"])
        better = _folds_better(winner, reference)
        if gain >= switching["min_gain"] and better >= switching["folds_better"]:
            rule = f"switching_passed (gain={gain}, folds_better={better})"
        else:
            rule = f"switching_failed_kept_reference (gain={gain}, folds_better={better})"
            winner = reference

    runner_up = next((s for s in ranked if s is not winner), None)
    return winner, rule, tie_flag, runner_up


def evaluate_addon_rule(
    base: Dict[str, Any],
    addon: Dict[str, Any],
    min_gain: float,
    folds_better: int,
) -> Tuple[bool, float, int]:
    """True only if the add-on gains at least `min_gain` and is better on `folds_better` folds."""
    gain = _diff(addon["mean_metric"], base["mean_metric"])
    better = _folds_better(addon, base)
    return (gain >= min_gain and better >= folds_better), gain, better


def write_winner(
    contest: str,
    scale: str,
    winner: Dict[str, Any],
    rule: str,
    tie_flag: bool,
    frame_hash: Any,
    code_hash: Any,
    runner_up: Optional[Dict[str, Any]] = None,
    source_scales: Optional[List[str]] = None,
) -> Path:
    """Write winner.json (full scale) or winner_<scale>.json (smoke, dev; not for freeze).

    Refuses to write winner.json if any source row came from another scale.
    """
    scale = scale.lower()
    if scale == "full" and source_scales is not None and set(source_scales) != {"full"}:
        raise ValueError(f"winner.json may use full-scale rows only, got scales {sorted(set(source_scales))}")
    target = paths.get_winner_path(contest, scale=scale)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "contest": contest,
        "scale": scale,
        "not_for_freeze": scale != "full",
        "setting": {
            "candidate": winner["candidate"],
            "family": winner["family"],
            "params": winner["setting"],
            "reference": winner["reference"],
        },
        "rule": rule,
        "numbers": {
            "mean_metric": winner["mean_metric"],
            "fold_scores": winner["fold_scores"],
            "seeds": winner["seeds"],
        },
        "runner_up": dict(runner_up) if runner_up else None,
        "tie_flag": tie_flag,
        "frame_hash": frame_hash,
        "code_hash": code_hash,
    }
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    tmp.replace(target)
    return target


def build_winner(
    contest: str,
    rows_df: pd.DataFrame,
    scale: str,
    rules: Dict[str, Any],
    current: Optional[CU.Current] = None,
) -> Optional[Path]:
    """Rank the rows of `scale` that count and write the winner file for that scale.

    Returns None if the scale has no such row. Rows of any other scale are ignored,
    so a dev row can never reach winner.json.
    """
    settings = setting_table(rows_df, scale, rules["metric"], current)
    if not settings:
        return None
    winner, rule, tie_flag, runner_up = pick_winner(settings, rules["margin"], rules["switching"])
    frame_hash = winner["frame_hashes"][0] if len(winner["frame_hashes"]) == 1 else winner["frame_hashes"]
    code_hash = winner["code_hashes"][0] if len(winner["code_hashes"]) == 1 else winner["code_hashes"]
    return write_winner(
        contest, scale, winner, rule, tie_flag, frame_hash, code_hash, runner_up,
        source_scales=[scale],
    )
