"""`ew screen`: who moves on from a screening round.

Per family (the `family` of the rows): the settings that entered the round are ranked by their mean ROC-AUC (or the contest's metric) over the round's folds; the top
`keep_fraction` of them (at least one) advance, with every setting within `margin` of the family's best and the reference setting. A setting that failed, was skipped, has
a missing fold or a NaN score is dropped, with the reason stored. EVERY setting that entered the round is listed in results/<contest>/survivors_<round>.json (and .csv) with
its score, its rank in the family, its rank overall and the decision. The same file format is written for R3 (finalists_R3.json) with the plan's finalist rule.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest import selector
from ew.contest.grid import expand_grid
from ew.contest.store import read_rows
from ew.core import config, paths
from ew.rounds import context, spec as S


def entered(contest: str, rows: pd.DataFrame, survivors: Optional[str]) -> List[Dict[str, Any]]:
    """The settings that entered the round: the survivors of the previous round, else the whole grid (one pool: every tier)."""
    grid = expand_grid(config.load_contest_config(contest))
    if survivors:
        keep = {S.setting_id(e["candidate"], e["setting"]) for e in S.load_survivors(survivors)}
        grid = [s for s in grid if S.setting_id(s.candidate_name, s.params) in keep]
    return [{"candidate": s.candidate_name, "family": s.family, "setting": s.params, "reference": bool(s.reference), "simplicity_rank": int(s.simplicity_rank)} for s in grid]


def _reason_of(rows: pd.DataFrame, sid: str) -> str:
    sub = rows[rows.apply(lambda r: S.setting_id(r["candidate"], json.loads(r["params_json"])["setting"]) == sid, axis=1)] if len(rows) else rows
    if sub.empty:
        return "not run in this round"
    bad = sub[sub["status"] != "ok"]
    if len(bad):
        last = str(bad.iloc[-1]["reason_or_traceback"]).strip().splitlines()
        return f"{bad.iloc[-1]['status']}: {last[-1][:160] if last else ''}"
    return "no finite score (NaN)"


def screen(contest: str, from_round: str, keep_fraction: float, margin: float, survivors_in: Optional[str] = None, out: Optional[Path] = None) -> Dict[str, Any]:
    """Write the survivors file of a screening round for one contest and return its content."""
    spec = S.for_round(from_round, k=1, train_weeks=None)          # only to open the round's folder; K does not matter for reading
    project = config.load_project_config()
    contest_cfg = config.load_contest_config(contest)
    metric = selector.rules_from_config(project, contest_cfg)["metric"]
    with context.activate(spec):
        rows = read_rows(contest)
    rows = rows[rows["params_json"].map(lambda p: json.loads(p).get("round") == from_round)] if len(rows) else rows
    scale = sorted(rows["scale"].unique())[0] if len(rows) else "dev"
    table = {e["setting_id"]: e for e in selector.setting_table(rows, scale, metric)} if len(rows) else {}
    folds_run = sorted(set(rows[(rows["status"] == "ok")]["fold"])) if len(rows) else []
    fam_of = {}
    items = entered(contest, rows, survivors_in)
    for it in items:
        it["setting_id"] = S.setting_id(it["candidate"], it["setting"])
        e = table.get(it["setting_id"])
        it["score"] = None if e is None else float(e["mean_metric"])
        it["fold_scores"] = {} if e is None else e["fold_scores"]
        it["complete"] = e is not None and all(f in e["fold_scores"] for f in folds_run)
    by_family: Dict[str, List[Dict[str, Any]]] = {}
    for it in items:
        by_family.setdefault(it["family"], []).append(it)
    summary = {}
    for fam, its in by_family.items():
        scored = sorted([i for i in its if i["score"] is not None and i["complete"]], key=lambda i: (-round(i["score"], 12), i["simplicity_rank"], i["setting_id"]))
        n_keep = max(1, math.ceil(keep_fraction * len(its))) if scored else 0
        best = scored[0]["score"] if scored else None
        for rk, i in enumerate(scored, 1):
            i["rank_in_family"] = rk
            within = best - i["score"] <= margin + 1e-12
            if rk <= n_keep:
                i["decision"], i["reason"] = "advanced", f"rank {rk} of {len(its)} is inside the top {keep_fraction:.0%} ({n_keep} setting(s))"
            elif within:
                i["decision"], i["reason"] = "advanced", f"within {margin} of the family best ({best - i['score']:.4f} below)"
            elif i["reference"]:
                i["decision"], i["reason"] = "advanced", "the reference setting always moves on"
            else:
                i["decision"], i["reason"] = "dropped", f"rank {rk} of {len(its)}; {best - i['score']:.4f} below the family best (limit {margin}), outside the top {keep_fraction:.0%}"
        for i in its:
            if "decision" not in i:
                i["rank_in_family"] = None
                if i["score"] is not None and not i["complete"]:
                    why = f"missing fold(s): has {sorted(i['fold_scores'])}, the round ran {folds_run}"
                else:
                    why = _reason_of(rows, i["setting_id"])
                i["decision"] = "advanced" if i["reference"] else "dropped"
                i["reason"] = "the reference setting always moves on (it has no score: " + why + ")" if i["reference"] else why
        summary[fam] = {"entered": len(its), "scored": len(scored), "advanced": sum(i["decision"] == "advanced" for i in its), "best": best}
    overall = sorted([i for i in items if i["score"] is not None], key=lambda i: -i["score"])
    for rk, i in enumerate(overall, 1):
        i["rank_overall"] = rk
    for i in items:
        i.setdefault("rank_overall", None)
        i.pop("complete", None)
    body = {"contest": contest, "from_round": from_round, "metric": metric, "scale": scale, "label": f"screening: {from_round}", "folds_run": folds_run,
            "rule": {"keep_fraction": keep_fraction, "margin": margin, "reference_always": True, "per": "family"}, "families": summary,
            "counts": {"entered": len(items), "advanced": sum(i["decision"] == "advanced" for i in items), "dropped": sum(i["decision"] == "dropped" for i in items)},
            "settings": items}
    path = out or (paths.get_results_dir(contest) / f"survivors_{from_round}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(body, indent=1, default=str), encoding="utf-8")
    tmp.replace(path)
    flat = pd.DataFrame([{k: (json.dumps(v, sort_keys=True, default=str) if isinstance(v, (dict, list)) else v) for k, v in i.items()} for i in items])
    flat.to_csv(path.with_suffix(".csv"), index=False)
    return body


def finalists(contest: str, rows: pd.DataFrame, scale: str, out: Optional[Path] = None) -> Dict[str, Any]:
    """After R3: the plan's finalist rule (project.yaml finalists: the best `per_family`, plus any within `within_noise` of the last of those up to `max_per_family`, plus
    the reference) on the selecting rows of R3; written as finalists_R3.json in the survivors format (decision advanced / dropped)."""
    project = config.load_project_config()
    rules = selector.rules_from_config(project, config.load_contest_config(contest))
    fin = rules["finalists"]
    table = selector.setting_table(rows, scale, rules["metric"])
    chosen = selector.select_finalists(table, fin["per_family"], fin["within_noise"], fin["max_per_family"], fin["include_reference"])
    keep = {e["setting_id"] for fam in chosen.values() for e in fam}
    items = [{"candidate": e["candidate"], "family": e["family"], "setting": e["setting"], "reference": e["reference"], "simplicity_rank": e["simplicity_rank"],
              "setting_id": e["setting_id"], "score": float(e["mean_metric"]), "fold_scores": e["fold_scores"], "rank_overall": rk,
              "decision": "advanced" if e["setting_id"] in keep else "dropped",
              "reason": "plan finalist rule" if e["setting_id"] in keep else "outside the finalist rule"} for rk, e in enumerate(table, 1)]
    body = {"contest": contest, "from_round": "R3", "metric": rules["metric"], "scale": scale, "label": "R3 finalists", "rule": fin,
            "counts": {"entered": len(items), "advanced": len(keep), "dropped": len(items) - len(keep)}, "settings": items}
    path = out or (paths.get_results_dir(contest) / "finalists_R3.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=1, default=str), encoding="utf-8")
    return body
