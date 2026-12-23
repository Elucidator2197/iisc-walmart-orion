"""The variants contest (PLAN 7.6, decision 9): which of B, A+B and A is served. It trains nothing: it reads the saved fold predictions of the winners of the predictor
contest (B), the A+B contest and the fusion contest (A), scores each fold the way the source contest did, and applies the rule.

  1. B is served unless a rule below says otherwise.
  2. A+B replaces B if it passes the add-on rule: at least +0.02 mean ROC-AUC over the four forward folds and better on 3 of the 4 folds.
     If the A+B test failed there is no A+B winner: A+B is reported as not adopted and B stays.
  3. A replaces the current choice (B, or A+B when it was adopted) only if it passes the switching rule: at least +0.008 and better on 3 of 4 folds.
  4. PR-AUC, Recall@50 and Precision@50 are reported beside ROC-AUC. If they order the variants differently the file says so; the rule does not change.
  5. A is reported in full whatever happens (RQ1 and RQ2 are answered by its detectors and fusion).

`apply_rules` is the rule on plain numbers (hand-worked examples in tests/unit/test_variants.py); `decide_variants` reads the counted rows of the contest and writes
results/variants/winner.json (winner_<scale>.json for smoke: never for a freeze) with the key `served` that the freeze, the API and the dashboard read.
All thresholds come from the YAML (the selection block of configs/contests/variants.yaml).
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.core import config, paths

EPS = 1e-12


def _fold_means(rows: pd.DataFrame, candidate: str, measure: str) -> Dict[str, float]:
    """{fold: mean over seeds of a metric} of one variant's counted rows (a NaN is left out)."""
    per: Dict[str, List[float]] = {}
    for r in rows[rows["candidate"] == candidate].itertuples():
        v = json.loads(r.metrics_json).get(measure)
        if v is None or (isinstance(v, float) and v != v):
            continue
        per.setdefault(str(r.fold), []).append(float(v))
    return {f: float(np.mean(v)) for f, v in sorted(per.items())}


def entries_from_rows(rows: pd.DataFrame, scale: str, order: List[str], metric: str, beside: List[str], expected_folds: List[str]) -> Dict[str, Optional[Dict[str, Any]]]:
    """One entry per variant that has counted rows (None for a variant with none): fold scores of the rule metric, their mean over the expected folds, the seeds,
    and the mean over folds of every measure reported beside it."""
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")] if rows is not None and len(rows) else rows
    out: Dict[str, Optional[Dict[str, Any]]] = {}
    for name in order:
        if ok is None or len(ok) == 0 or not (ok["candidate"] == name).any():
            out[name] = None
            continue
        scores = _fold_means(ok, name, metric)
        if not scores:
            out[name] = None
            continue
        used = {f: scores[f] for f in expected_folds if f in scores}
        e: Dict[str, Any] = {"fold_scores": scores, "folds": sorted(scores), "seeds": sorted({int(s) for s in ok[ok["candidate"] == name]["seed"]}),
                             "mean_metric": float(np.mean(list(used.values()))) if used else float("nan"),
                             "complete": all(f in scores for f in expected_folds), "beside": {}}
        for m in beside:
            fm = _fold_means(ok, name, m)
            e["beside"][m] = {"fold_scores": fm, "mean": float(np.mean([fm[f] for f in expected_folds if f in fm])) if any(f in fm for f in expected_folds) else float("nan")}
        out[name] = e
    return out


def judge(base_name: str, base: Dict[str, Any], other_name: str, other: Optional[Dict[str, Any]], rule: str, min_gain: float, folds_needed: int,
          expected_folds: List[str], missing_reason: str) -> Dict[str, Any]:
    """One rule applied to one variant against the current choice. status: 'passed', 'failed', 'not adopted' (no such variant) or 'not judged' (a fold has no result)."""
    out: Dict[str, Any] = {"variant": other_name, "against": base_name, "rule": rule, "min_gain": min_gain, "folds_better_needed": folds_needed,
                           "folds_expected": list(expected_folds), "gain": None, "better_folds": None, "passed": False}
    if other is None:
        out.update(status="not adopted", reason=missing_reason)
        return out
    absent = sorted({f for f in expected_folds if f not in other["fold_scores"] or f not in base["fold_scores"]})
    if absent:
        out.update(status="not judged", reason=f"{other_name} or {base_name} has no counted result for fold(s) {', '.join(absent)}, so the rule cannot be applied")
        return out
    b = {"mean_metric": float(np.mean([base["fold_scores"][f] for f in expected_folds])), "fold_scores": {f: base["fold_scores"][f] for f in expected_folds}}
    o = {"mean_metric": float(np.mean([other["fold_scores"][f] for f in expected_folds])), "fold_scores": {f: other["fold_scores"][f] for f in expected_folds}}
    passed, gain, better = selector.evaluate_addon_rule(b, o, min_gain, folds_needed)
    out.update(gain=float(gain), better_folds=int(better), passed=bool(passed), status="passed" if passed else "failed",
               reason=(f"{other_name} gains {gain:+.4f} over {base_name} in mean ROC-AUC (needs at least {min_gain:+.4f}) and is better on {better} of {len(expected_folds)} folds "
                       f"(needs {folds_needed}): {'rule passed' if passed else 'rule failed'}"))
    return out


def order_of(entries: Dict[str, Optional[Dict[str, Any]]], measure: Optional[str], order: List[str]) -> List[str]:
    """The variants that have a value, best first (ties keep the YAML order). measure None = the rule metric."""
    vals = {}
    for n in order:
        e = entries.get(n)
        if e is None:
            continue
        v = e["mean_metric"] if measure is None else e["beside"].get(measure, {}).get("mean", float("nan"))
        if v == v:
            vals[n] = v
    return sorted(vals, key=lambda n: (-round(vals[n], 12), order.index(n)))


def _inverted(entries: Dict[str, Optional[Dict[str, Any]]], measure: str, order: List[str]) -> bool:
    """True if some pair of variants has one strictly ahead by the rule metric and strictly behind by `measure` (a tie is not a disagreement)."""
    have = [n for n in order if entries.get(n) is not None]
    for i, x in enumerate(have):
        for y in have[i + 1:]:
            rx, ry = entries[x]["mean_metric"], entries[y]["mean_metric"]
            mx, my = entries[x]["beside"].get(measure, {}).get("mean", float("nan")), entries[y]["beside"].get(measure, {}).get("mean", float("nan"))
            if any(v != v for v in (rx, ry, mx, my)):
                continue
            if (round(rx - ry, 12) > 0 and round(mx - my, 12) < 0) or (round(rx - ry, 12) < 0 and round(mx - my, 12) > 0):
                return True
    return False


def disagreement(entries: Dict[str, Optional[Dict[str, Any]]], order: List[str], beside: Dict[str, str], metric_label: str) -> List[Dict[str, Any]]:
    """The measures reported beside the rule metric that order the variants differently (a strict reversal of some pair), with both orders and a sentence."""
    base = order_of(entries, None, order)
    out = []
    for m, label in beside.items():
        o = order_of(entries, m, order)
        if len(base) > 1 and _inverted(entries, m, order):
            out.append({"measure": m, "order": o, "rule_metric_order": base,
                        "text": f"{label} orders the variants {' > '.join(o)}; {metric_label} orders them {' > '.join(base)}. The rule does not change (PLAN 7.6)."})
    return out


def apply_rules(entries: Dict[str, Optional[Dict[str, Any]]], expected_folds: List[str], variants_cfg: Dict[str, Any], addon: Dict[str, Any], switching: Dict[str, Any]) -> Dict[str, Any]:
    """The decision on plain entries: served variant, the two rule applications and the orders by every measure.

    `entries`: {variant: None | {fold_scores, mean_metric, beside}} for the default (B), the add-on variant (A+B) and the switching variant (A).
    """
    default, add_on, switch = variants_cfg["default"], variants_cfg["add_on_variant"], variants_cfg["switching_variant"]
    order = list(variants_cfg["order"])
    beside = dict(variants_cfg["beside"])
    base = entries.get(default)
    result: Dict[str, Any] = {"served": None, "decisions": [], "orders": {}, "disagreement": [], "expected_folds": list(expected_folds)}
    if base is None or not all(f in base["fold_scores"] for f in expected_folds):
        result["served"] = None
        result["reason"] = f"{default} has no counted result for every fold ({', '.join(expected_folds)}): nothing can be served from these results"
        return result
    served = default
    d1 = judge(default, base, add_on, entries.get(add_on), "add-on rule", float(addon["min_gain"]), int(addon["folds_better"]), expected_folds,
               f"{add_on} was not adopted: its test of the score sets has no counted winner (no score set passed the add-on rule), so {default} stays")
    result["decisions"].append(d1)
    if d1["passed"]:
        served = add_on
    current = served
    d2 = judge(current, entries[current], switch, entries.get(switch), "switching rule", float(switching["min_gain"]), int(switching["folds_better"]), expected_folds,
               f"{switch} has no counted winner")
    result["decisions"].append(d2)
    if d2["passed"]:
        served = switch
    result["served"] = served
    result["orders"] = {("roc_auc" if m is None else m): order_of(entries, m, order) for m in [None] + list(beside)}
    result["disagreement"] = disagreement(entries, order, beside, variants_cfg.get("metric_label", "ROC-AUC"))
    result["reason"] = f"{served} is served: " + "; ".join(d["reason"] for d in result["decisions"])
    return result


def expected_folds(cfg: Dict[str, Any], scale: str) -> List[str]:
    """The folds of a scale for this contest (the rule of ContestRunner.folds_and_seeds: the contest's `scales` block over project.yaml)."""
    project = config.load_project_config()
    sc = dict(project["scales"].get(scale, {}))
    sc.update((cfg.get("scales") or {}).get(scale, {}))
    return list(sc["fold_list"]) if sc.get("fold_list") else list(project["weeks"]["forward_folds"])[: int(sc.get("folds", 1))]


def decide_variants(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any], cfg: Optional[Dict[str, Any]] = None) -> Any:
    """Apply the rule to the counted rows of the contest at one scale and write winner.json (winner_<scale>.json for smoke and dev)."""
    cfg = cfg or config.load_contest_config(contest)
    vcfg = cfg["variants"]
    expected = expected_folds(cfg, scale)
    entries = entries_from_rows(rows, scale, list(vcfg["order"]), rules["metric"], list(vcfg["beside"]), expected)
    res = apply_rules(entries, expected, vcfg, rules["addon"], rules["switching"])
    body = {"contest": contest, "scale": scale, "not_for_freeze": scale != "full", "served": res["served"],
            "variants": {n: (None if e is None else {"source_contest": vcfg["sources"][n], "mean_roc_auc": e["mean_metric"], "fold_scores": e["fold_scores"], "seeds": e["seeds"],
                                                     "complete": e["complete"], "beside": e["beside"]}) for n, e in entries.items()},
            "rules": {"metric": rules["metric"], "add_on": dict(rules["addon"]), "switching": dict(rules["switching"]), "default": vcfg["default"]},
            **{k: v for k, v in res.items() if k != "served"},
            "note": "decision 9 (PLAN 7.6): B is served unless A+B passes the add-on rule or A passes the switching rule; the measures beside ROC-AUC never change the rule"}
    target = paths.get_winner_path(contest, scale)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(body, indent=2, default=str), encoding="utf-8")
    tmp.replace(target)
    return target
