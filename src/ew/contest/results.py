"""Which stored rows count, and which setting a winner file stands for (AG8). Shared by gate G6, the variants contest, the freeze, the report and serving.

counted_rows(contest, scale)       the stored rows that count as results: status ok, and the current code, config and frame hash (ew.contest.current)
status_counts(contest, scale)      how many stored rows there are per status, and how many are stale (other hashes): the count shown beside every result
chosen_setting(contest, body)      {candidate, family, params, shape} of the setting a winner file names, whatever the shape of that file; None when it names none
chosen_rows(contest, scale, body)  the counted rows of that setting at the scale (all folds, all seeds)
claimed_fold_scores(body)          the per-fold scores the winner file states (selector, detector and A+B shapes); None for the others
fold_scores(rows, metric)          the same scores recomputed from rows: the mean over seeds of each fold (the rule of ew.contest.selector.setting_table)
The locked-test rows are the one exception to the hash rule: they are scored once and cannot be recomputed, so they count when their status is ok (`counted_rows(..., hashes=False)`).
Nothing here writes anything.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.contest import current as CU
from ew.contest.store import read_rows
from ew.core import paths
from ew.core.hashing import canonical_json


def all_rows(contest: str) -> pd.DataFrame:
    """Every stored row of a contest (any status, any hashes), read from the row parts."""
    return read_rows(contest)


def counted_rows(contest: str, scale: Optional[str] = None, hashes: bool = True, current: Optional[CU.Current] = None) -> pd.DataFrame:
    """The stored rows that count. hashes=False applies the status rule only (the locked-test rows)."""
    rows = all_rows(contest)
    if rows.empty:
        return rows
    if scale is not None:
        rows = rows[rows["scale"] == scale]
    if rows.empty:
        return rows.reset_index(drop=True)
    cur = (current or CU.for_contest(contest)) if hashes else None
    return CU.counted(rows, cur).reset_index(drop=True)


def status_counts(contest: str, scale: Optional[str] = None, hashes: bool = True, current: Optional[CU.Current] = None) -> Dict[str, int]:
    """{'ok': n, 'failed': n, 'skipped': n, 'trimmed': n, 'stale': n, 'counted': n}: the stored rows of a contest by status; `stale` = rows of other hashes (any status)."""
    rows = all_rows(contest)
    if scale is not None and not rows.empty:
        rows = rows[rows["scale"] == scale]
    out = {k: 0 for k in ("ok", "failed", "skipped", "trimmed", "stale", "counted")}
    if rows.empty:
        return out
    cur = (current or CU.for_contest(contest)) if hashes else None
    reason = CU.reasons(rows, cur)
    stale = reason.str.endswith("hash differs")
    for status, n in rows["status"].astype(str).str.lower().value_counts().items():
        out[status] = int(n)
    out["stale"] = int(stale.sum())
    out["counted"] = int((reason == "").sum())
    return out


# ---------------------------------------------------------------------------------------------- what a winner file names
def chosen_setting(contest: str, body: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The setting a winner file names: {candidate, family, params, shape}. The shapes: the selector's (`setting`), the detector contests' (`winner`), the fusion
    contest's (`best_fusion_all_rows`) and the A+B contest's (`part2.winner` of an adopted set). None for outcomes that name no single setting (studies, lists, vector database)."""
    s = body.get("setting")
    if isinstance(s, dict) and "candidate" in s and "params" in s:
        return {"candidate": s["candidate"], "family": s.get("family", s["candidate"]), "params": s["params"], "shape": "selector"}
    w = body.get("winner")
    if isinstance(w, dict) and w.get("candidate") and isinstance(w.get("setting"), dict):
        return {"candidate": w["candidate"], "family": w["candidate"], "params": w["setting"], "shape": "detector"}
    b = body.get("best_fusion_all_rows")
    if isinstance(b, dict) and isinstance(b.get("setting"), dict) and "method" in b["setting"]:
        st = dict(b["setting"])
        method = st.pop("method")
        return {"candidate": method, "family": method, "params": st, "shape": "fusion"}
    if "part1" in body and "adopted" in body:
        p2 = body.get("part2") or {}
        if body["adopted"] and isinstance(p2.get("winner"), dict) and p2.get("family"):
            return {"candidate": p2["family"], "family": p2["family"], "params": p2["winner"]["setting"], "shape": "a_plus_b"}
    return None


def claimed_fold_scores(body: Dict[str, Any]) -> Optional[Dict[str, float]]:
    """The per-fold scores a winner file states for its chosen setting, or None when the shape holds none."""
    n = body.get("numbers")
    if isinstance(n, dict) and isinstance(n.get("fold_scores"), dict):
        return {str(k): float(v) for k, v in n["fold_scores"].items()}
    w = body.get("winner")
    if isinstance(w, dict) and isinstance(w.get("fold_scores"), dict) and w.get("candidate"):
        return {str(k): float(v) for k, v in w["fold_scores"].items()}
    p2 = body.get("part2")
    if isinstance(p2, dict) and isinstance(p2.get("winner"), dict) and isinstance(p2["winner"].get("fold_scores"), dict):
        return {str(k): float(v) for k, v in p2["winner"]["fold_scores"].items()}
    return None


def setting_rows(rows: pd.DataFrame, chosen: Dict[str, Any]) -> pd.DataFrame:
    """The rows of one candidate and one setting (the setting is compared as canonical JSON, so key order never matters)."""
    if rows is None or rows.empty:
        return rows
    sub = rows[rows["candidate"] == chosen["candidate"]]
    want = canonical_json(chosen["params"])
    keep = [canonical_json(json.loads(p)["setting"]) == want for p in sub["params_json"]]
    return sub[np.asarray(keep, dtype=bool)] if len(sub) else sub


def chosen_rows(contest: str, scale: str, body: Optional[Dict[str, Any]] = None, hashes: bool = True) -> pd.DataFrame:
    """The counted rows of the setting the contest's winner file names (all folds, all seeds); empty when the file names none."""
    if body is None:
        p = paths.get_winner_path(contest, scale)
        if not p.is_file():
            return pd.DataFrame()
        body = json.loads(p.read_text(encoding="utf-8"))
    chosen = chosen_setting(contest, body)
    if chosen is None:
        return pd.DataFrame()
    return setting_rows(counted_rows(contest, scale, hashes=hashes), chosen)


def fold_scores(rows: pd.DataFrame, metric: str) -> Dict[str, float]:
    """{fold: mean over seeds of the metric}; a row with no value for the metric (a fold that cannot be scored) is not counted."""
    per: Dict[str, list] = {}
    for r in rows.itertuples():
        m = json.loads(r.metrics_json)
        v = m.get(metric)
        if v is None or (isinstance(v, float) and v != v):
            continue
        per.setdefault(str(r.fold), []).append(float(v))
    return {f: float(np.mean(v)) for f, v in sorted(per.items())}
