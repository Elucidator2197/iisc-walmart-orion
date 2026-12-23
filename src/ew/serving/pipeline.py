"""What the API and the dashboard read: the winners and the saved predictions in results/ (and models/ when a model is frozen).

Nothing is computed here. A reader returns None (or an empty table) when its data does not exist yet, and the caller says "not computed yet". The scale preference
is full, then dev, then smoke: a smoke result is shown only when nothing larger exists, and is always labelled with its scale. Alert tiers follow the contest's
thresholds block (weekly list of `list_size`; the top `high_size` are High, the next `elevated_size` Elevated).
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest import results
from ew.contest.store import read_rows
from ew.core import config, paths
from ew.serving import version

SCALES = ("full", "dev", "smoke")
NOT_COMPUTED = "not computed yet"


def winner_scale(contest: str) -> Optional[str]:
    for s in SCALES:
        if paths.get_winner_path(contest, s).is_file():
            return s
    return None


def winner(contest: str, scale: Optional[str] = None) -> Optional[Dict[str, Any]]:
    scale = scale or winner_scale(contest)
    if scale is None:
        return None
    body = json.loads(paths.get_winner_path(contest, scale).read_text(encoding="utf-8"))
    body["_scale"] = scale
    return body


def rows(contest: str) -> pd.DataFrame:
    if not paths.get_results_dir(contest).is_dir():
        return pd.DataFrame()
    return read_rows(contest)


def winner_rows(contest: str, scale: Optional[str] = None) -> pd.DataFrame:
    """The ok rows of the winning candidate and setting at the scale of the winner file (all folds, all seeds). The setting is the one the winner file names, whatever its
    shape (selector, fusion, adopted A+B: ew.contest.results.chosen_setting); a failed or skipped row is never one of them."""
    w = winner(contest, scale)
    r = rows(contest)
    if w is None or r.empty:
        return pd.DataFrame()
    chosen = results.chosen_setting(contest, w)
    if chosen is None:
        return pd.DataFrame()
    r = r[(r["scale"] == w["_scale"]) & (r["status"] == "ok")]
    return results.setting_rows(r, chosen)


def predictions(contest: str, scale: Optional[str] = None) -> pd.DataFrame:
    """Saved validation predictions of the winner (pc_key, ref_day, label, score, fold, seed), seed 0 first."""
    wr = winner_rows(contest, scale)
    if wr.empty:
        return pd.DataFrame()
    parts = []
    for r in wr.sort_values(["fold", "seed"]).itertuples():
        p = paths.get_prediction_path(contest, r.key)
        if p.is_file():
            parts.append(pd.read_parquet(p).assign(fold=r.fold, seed=r.seed))
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    return out[out["seed"] == out["seed"].min()].reset_index(drop=True)


def weekly_alerts(variant: Optional[str] = None, fold: Optional[str] = None) -> pd.DataFrame:
    """The weekly list of the served variant for a fold: pc_key, ref_day, score, rank, tier (High, Elevated, Other); empty if nothing is computed."""
    contest = version.contest_of(variant)
    p = predictions(contest)
    if p.empty:
        return p
    cfg = config.load_contest_config(contest)["thresholds"]
    fold = fold or sorted(p["fold"].unique())[-1]
    f = p[p["fold"] == fold].sort_values("score", ascending=False).reset_index(drop=True)
    f["rank"] = f.index + 1
    f["tier"] = ["High" if r <= cfg["high_size"] else "Elevated" if r <= cfg["high_size"] + cfg["elevated_size"] else "Other" for r in f["rank"]]
    return f.assign(scale=winner_scale(contest)).head(int(cfg["list_size"])).reset_index(drop=True)


def contest_overview() -> List[Dict[str, Any]]:
    out = []
    for e in config.load_project_config()["run_order"]:
        name = e["contest"]
        w = winner(name)
        r = rows(name)
        c = r["status"].value_counts().to_dict() if len(r) else {}
        out.append({"contest": name, "winner_scale": w["_scale"] if w else None, "rows": int(len(r)), "ok": int(c.get("ok", 0)), "failed": int(c.get("failed", 0)),
                    "skipped": int(c.get("skipped", 0)), "winner": (w.get("setting") or w.get("winner") or {}) if w else None,
                    "mean_metric": (w.get("numbers") or {}).get("mean_metric") if w else None})
    return out
