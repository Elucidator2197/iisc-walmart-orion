"""Gate G6 (PLAN 12): the freeze starts only when every winner is final.

For every contest of run_order (configs/freeze.yaml, g6) the check reads the winner file of the freeze scale and refuses when
  - the file is missing;
  - the file says it was chosen at another scale (`scale`), or is marked `not_for_freeze` at the full scale: it was chosen from a dev or smoke row;
  - no stored row of the scale counts (ew.contest.results.counted_rows: status ok, and the current code, config and frame hash);
  - the winner file names a setting that has no counted row at the scale;
  - a per-fold score the file states differs from the one recomputed from the counted rows of that setting by more than the tolerance (the file was written from other
    rows: another scale or an older run). When the stated scores equal those of the dev or smoke rows the reason says so;
  - the A+B contest is adopted but has no winner of its finalist rerun.
Below the full scale a contest whose rows of the current hashes were all skipped "not judged" (the 1% slice holds no row of that group to score, e.g. the Mac
contest) passes with that said in the reason: nothing was judged, so no winner is claimed; at the full scale it refuses. A winner file that records a study that could not be measured (status "not measured": the vector index study) needs no counted row. One CSV per attempt, refused or
not, is written to results/freeze/ (never overwritten). Nothing here fits or changes anything.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import pandas as pd

from ew.contest import current as CU
from ew.contest import results, selector
from ew.core import config, paths

COLUMNS = ["contest", "winner_file", "exists", "scale_in_file", "not_for_freeze", "names_setting", "counted_rows", "stale_rows", "claimed_folds", "backed_folds",
           "max_abs_difference", "status", "reason"]


def contests_to_check(g6_cfg: Dict[str, Any]) -> List[str]:
    if g6_cfg["contests_from"] != "run_order":
        raise ValueError(f"unknown contests_from '{g6_cfg['contests_from']}' in configs/freeze.yaml")
    return [e["contest"] for e in config.load_project_config()["run_order"]]


def _other_scales(scale: str) -> List[str]:
    return [s for s in config.load_project_config()["scales"] if s != scale]


def check_contest(contest: str, scale: str, g6_cfg: Dict[str, Any]) -> Dict[str, Any]:
    """One row of the check: what the winner file of `contest` says and what the stored rows give."""
    p = paths.get_winner_path(contest, scale)
    row: Dict[str, Any] = {c: "" for c in COLUMNS}
    row.update(contest=contest, winner_file=p.name, exists=p.is_file(), status="pass", reason="")
    problems: List[str] = []
    if not p.is_file():
        row.update(status="refuse", reason=f"the winner file {p.name} does not exist: run the {contest} contest at scale {scale}")
        return row
    body = json.loads(p.read_text(encoding="utf-8"))
    row["scale_in_file"], row["not_for_freeze"] = body.get("scale", ""), bool(body.get("not_for_freeze", False))
    if body.get("scale") not in (None, scale):
        problems.append(f"the file says scale {body['scale']}: it was chosen from {body['scale']} rows, not from {scale} rows")
    if scale == "full" and row["not_for_freeze"]:
        problems.append("the file is marked not_for_freeze: it was chosen from dev or smoke rows")
    if body.get("status") == g6_cfg["not_measured"]:
        row["reason"] = "recorded as not measured: no counted row is needed"
        row["status"] = "refuse" if problems else "pass"
        row["reason"] = "; ".join(problems) or row["reason"]
        return row
    counts = results.status_counts(contest, scale)
    counted = results.counted_rows(contest, scale)
    row["counted_rows"], row["stale_rows"] = int(len(counted)), int(counts["stale"])
    if counted.empty and scale != "full" and _only_not_judged(contest, scale, g6_cfg):
        row["status"], row["reason"] = "pass", f"not judged at scale {scale}: every row of the current code, settings and frame was skipped, the slice holds nothing to score"
        return row
    if counted.empty:
        problems.append(f"no stored row of scale {scale} counts ({counts['ok']} ok, {counts['stale']} of other code, settings or frame, {counts['failed']} failed, "
                        f"{counts['skipped']} skipped)")
    chosen = results.chosen_setting(contest, body)
    row["names_setting"] = chosen is not None
    if chosen is None and "part1" in body and body.get("adopted"):
        problems.append("the A+B contest is adopted but its finalist rerun has no winner")
    if chosen is not None and not counted.empty:
        mine = results.setting_rows(counted, chosen)
        if mine.empty:
            problems.append(f"the setting the file names ({chosen['candidate']}) has no counted row at scale {scale}")
        else:
            problems += _compare_claims(contest, scale, body, mine, g6_cfg, row)
    row["status"] = "refuse" if problems else "pass"
    row["reason"] = "; ".join(problems)
    return row


def _only_not_judged(contest: str, scale: str, g6_cfg: Dict[str, Any]) -> bool:
    """True when the stored rows of the scale that have the current code, config and frame hash exist and every one is a skip of the kind `not judged` (the engine's
    text for a fold with nothing to score). Rows of other hashes are old runs and are not looked at."""
    rows = results.all_rows(contest)
    rows = rows[rows["scale"] == scale] if not rows.empty else rows
    if rows.empty:
        return False
    cur = CU.for_contest(contest)
    same = [(r.code_hash == cur.code_hash(r.candidate) and r.config_hash == cur.config_hash and r.frame_hash == cur.frame_hash(r.scale, r.variant_json))
            for r in rows.itertuples()]
    fresh = rows[same]
    if fresh.empty:
        return False
    prefix = str(g6_cfg["not_judged_prefix"])
    return bool((fresh["status"].astype(str).str.lower() == "skipped").all() and fresh["reason_or_traceback"].astype(str).str.startswith(prefix).all())


def _compare_claims(contest: str, scale: str, body: Dict[str, Any], mine: pd.DataFrame, g6_cfg: Dict[str, Any], row: Dict[str, Any]) -> List[str]:
    """The per-fold scores the file states against the ones recomputed from the counted rows of the chosen setting."""
    claimed = results.claimed_fold_scores(body)
    if claimed is None:
        return []
    cfg = config.load_contest_config(contest)
    metric = selector.rules_from_config(config.load_project_config(), cfg)["metric"]
    again = results.fold_scores(mine, metric)
    tol = float(g6_cfg["score_tolerance"])
    row["claimed_folds"] = len(claimed)
    row["backed_folds"] = sum(1 for f, v in claimed.items() if f in again and abs(again[f] - v) <= tol)
    diffs = [abs(again[f] - v) for f, v in claimed.items() if f in again]
    row["max_abs_difference"] = max(diffs) if diffs else ""
    if row["backed_folds"] == len(claimed):
        return []
    text = f"the file states {metric} for {len(claimed)} fold(s) but the counted rows of scale {scale} give the same for only {row['backed_folds']}"
    for other in _other_scales(scale):
        rows = results.counted_rows(contest, other)
        chosen = results.chosen_setting(contest, body)
        sub = results.setting_rows(rows, chosen) if len(rows) and chosen else rows
        there = results.fold_scores(sub, metric) if len(sub) else {}
        if there and all(f in there and abs(there[f] - v) <= tol for f, v in claimed.items()):
            text += f"; the stated scores equal those of the {other} rows: it was chosen from a {other} row"
    return [text]


def run(scale: str, fcfg: Dict[str, Any]) -> Dict[str, Any]:
    """The check of every contest of run_order: {checks: [row...], refused: bool, reasons: [text...]}."""
    g6_cfg = fcfg["g6"]
    checks = [check_contest(c, scale, g6_cfg) for c in contests_to_check(g6_cfg)]
    reasons = [f"{c['contest']}: {c['reason']}" for c in checks if c["status"] == "refuse"]
    return {"scale": scale, "checks": checks, "refused": bool(reasons), "reasons": reasons}


def write_csv(result: Dict[str, Any], fcfg: Dict[str, Any]) -> Any:
    """results/freeze/<prefix>_<UTC time>.csv; an existing file is never overwritten (a second attempt in the same second gets a number)."""
    base = paths.get_freeze_dir(result["scale"])
    base.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target, n = base / f"{fcfg['g6']['csv_prefix']}_{stamp}.csv", 2
    while target.exists():
        target, n = base / f"{fcfg['g6']['csv_prefix']}_{stamp}_{n}.csv", n + 1
    tmp = target.with_name(target.name + ".tmp")
    pd.DataFrame(result["checks"], columns=COLUMNS).to_csv(tmp, index=False)
    tmp.replace(target)
    return target
