"""Measures of Issue B on the validation block (brief, steps 6 and 8): reference rules, top-3 and top-1 right-issue rate, hours saved, ROC-AUC and Brier per issue, and
confidence intervals by resampling PCs (1,000 resamples, seed 7).

A validation ticket is a P ticket of a target issue whose latest Saturday on or before the day it opened is a validation Saturday (W32-W36). Each ticket is scored ONCE, on its PC's
row for that Saturday (a ticket sits in the label window of two Saturdays; counting rows would count it twice). A ticket with no row (PC under 7 days of readings or outside the
registry population) is counted and left out of every rate. A ticket that fits two issues counts as hit if either is named in the top 3. Healthy rows are used only for ROC-AUC and Brier.
Hours = resolved minus opened of the ticket (tickets without a usable resolution time count 0 hours and are counted). W36 resolution times come from a stale pull (W36 and W37 were pulled
before most tickets closed): hours of W36 tickets are lower bounds.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ew.contest.store import read_rows
from ew.core import config, paths
from ew.issue_b import frame as FR
from ew.issue_b import population

REF_RULES = ["reference_a_train_top3", "reference_b_own_last3", "reference_c_random3"]


def saturday_on_or_before(day: pd.Series) -> pd.Series:
    """The latest Saturday on or before each day."""
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


def validation_tickets(p: pd.DataFrame, rows_v: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Target-issue tickets of the validation Saturdays with the index of their row (-1 if none), plus counts."""
    targets, _ = population.issues()
    tcols = [f"t{i}" for i in range(len(targets))]
    sats = {FR.ref_day(w) for w in range(FR.cfg()["blocks"]["validation"][0], FR.cfg()["blocks"]["validation"][1] + 1)}
    t = p[p["any_target"]].copy()
    t["day"] = pd.to_datetime(t["opened"]).dt.normalize()
    t["sat"] = saturday_on_or_before(t["day"])
    t = t[t["sat"].isin(sats)].reset_index(drop=True)
    idx = pd.Series(np.arange(len(rows_v)), index=pd.MultiIndex.from_arrays([rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"])]))
    key = pd.MultiIndex.from_arrays([t["pc"], t["sat"]])
    t["row"] = idx.reindex(key).fillna(-1).astype(int).to_numpy()
    counts = {"validation_tickets": int(len(t)), "tickets_with_a_row": int((t["row"] >= 0).sum()), "tickets_without_a_row": int((t["row"] < 0).sum()),
              "tickets_without_resolution_time": int(t["res_hours"].isna().sum())}
    t = t[t["row"] >= 0].reset_index(drop=True)
    t["res_hours"] = t["res_hours"].fillna(0.0)
    t.attrs["tcols"] = tcols
    return t, counts


def train_order(p: pd.DataFrame) -> List[int]:
    """Issue indices from the most to the least common target issue of the training block (tickets whose latest Saturday is a training Saturday)."""
    targets, _ = population.issues()
    a, b = FR.cfg()["blocks"]["train"]
    sats = {FR.ref_day(w) for w in range(a, b + 1)}
    t = p[p["any_target"]].copy()
    t["sat"] = saturday_on_or_before(pd.to_datetime(t["opened"]).dt.normalize())
    t = t[t["sat"].isin(sats)]
    n = [int(t[f"t{i}"].sum()) for i in range(len(targets))]
    return sorted(range(len(targets)), key=lambda i: (-n[i], i))


def reference_scores(p: pd.DataFrame, t: pd.DataFrame, order: List[int]) -> Dict[str, np.ndarray]:
    """For each reference rule, a [ticket, issue] rank matrix: 0 = first named issue, 1 second, 2 third, 99 = not named."""
    k = len(order)
    tcols = [f"t{i}" for i in range(k)]
    out = {r: np.full((len(t), k), 99, dtype=int) for r in REF_RULES}
    for j, i in enumerate(order[:3]):
        out["reference_a_train_top3"][:, i] = j
    rng = np.random.RandomState(int(FR.cfg()["reference_seed"]))
    for n in range(len(t)):
        for j, i in enumerate(rng.permutation(k)[:3]):
            out["reference_c_random3"][n, i] = j
    pt = p[p["any_target"]][["pc", "opened"] + tcols].copy()
    pt["opened"] = pd.to_datetime(pt["opened"])
    by_pc = {pc: g.sort_values("opened", ascending=False) for pc, g in pt.groupby("pc")}
    for n, r in enumerate(t.itertuples()):
        named: List[int] = []
        g = by_pc.get(r.pc)
        if g is not None:
            g = g[g["opened"].dt.normalize() < r.sat]
            for row in g[tcols].to_numpy():
                for i in np.flatnonzero(row):
                    if i not in named:
                        named.append(int(i))
                if len(named) >= 3:
                    break
        named = named[:3]
        for i in order:
            if len(named) >= 3:
                break
            if i not in named:
                named.append(i)
        for j, i in enumerate(named[:3]):
            out["reference_b_own_last3"][n, i] = j
    return out


def ticket_measures(rank: np.ndarray, t: pd.DataFrame) -> Dict[str, np.ndarray]:
    """Per ticket: hit in the top 3 (either of its issues), hit at rank 1, and per issue the issue-specific hit (NaN where the ticket is not of that issue)."""
    k = rank.shape[1]
    tc = t[[f"t{i}" for i in range(k)]].to_numpy(bool)
    in3 = rank < 3
    in1 = rank == 0
    spec = np.where(tc, in3, np.nan)
    return {"top3": (tc & in3).any(1), "top1": (tc & in1).any(1), "specific": spec}


def bootstrap_pcs(t: pd.DataFrame, hit3: np.ndarray, hit1: np.ndarray, n_boot: int, seed: int) -> Dict[str, Tuple[float, float]]:
    """95% intervals of the top-3 rate, top-1 rate and hours-saved share by resampling PCs."""
    pcs, inv = np.unique(t["pc"].to_numpy(), return_inverse=True)
    n = np.bincount(inv, minlength=len(pcs)).astype(float)
    h3 = np.bincount(inv, weights=hit3.astype(float), minlength=len(pcs))
    h1 = np.bincount(inv, weights=hit1.astype(float), minlength=len(pcs))
    hh = np.bincount(inv, weights=t["res_hours"].to_numpy() * hit3, minlength=len(pcs))
    ht = np.bincount(inv, weights=t["res_hours"].to_numpy(), minlength=len(pcs))
    rng = np.random.RandomState(seed)
    cnt = rng.multinomial(len(pcs), np.full(len(pcs), 1.0 / len(pcs)), size=n_boot).astype(float)
    den = cnt @ n
    out = {"top3": cnt @ h3 / den, "top1": cnt @ h1 / den, "hours_share": (cnt @ hh) / np.maximum(cnt @ ht, 1e-9)}
    return {k: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) for k, v in out.items()}


def summarize(name: str, rank: np.ndarray, t: pd.DataFrame, n_boot: int, seed: int) -> Dict[str, Any]:
    """One table row for a setting or a reference rule."""
    m = ticket_measures(rank, t)
    hours_total = float(t["res_hours"].sum())
    hours_hit = float(t["res_hours"].to_numpy()[m["top3"]].sum())
    ci = bootstrap_pcs(t, m["top3"], m["top1"], n_boot, seed)
    r = {"name": name, "tickets": int(len(t)), "top3_right_issue_rate": float(m["top3"].mean()), "top3_ci_low": ci["top3"][0], "top3_ci_high": ci["top3"][1],
         "top1_right_issue_rate": float(m["top1"].mean()), "top1_ci_low": ci["top1"][0], "top1_ci_high": ci["top1"][1],
         "hours_saved": hours_hit, "hours_total": hours_total, "hours_saved_share": hours_hit / hours_total if hours_total else np.nan,
         "hours_share_ci_low": ci["hours_share"][0], "hours_share_ci_high": ci["hours_share"][1]}
    targets, _ = population.issues()
    for i, issue in enumerate(targets):
        s = m["specific"][:, i]
        r[f"top3_{issue}"] = float(np.nanmean(s)) if np.isfinite(s).any() else np.nan
    return r


def stored_jobs(contest: str = "issue_b") -> pd.DataFrame:
    """The newest ok row of every (candidate, setting, variant, issue) job, with the setting group key."""
    rows = read_rows(contest)
    rows = rows[rows["status"] == "ok"].copy()
    body = rows["params_json"].map(json.loads)
    rows["setting"] = body.map(lambda b: b["setting"])
    rows["issue"] = rows["setting"].map(lambda s: s["issue"])
    rows["group"] = [json.dumps({"candidate": c, "setting": {k: v for k, v in s.items() if k != "issue"}, "variant": json.loads(v)}, sort_keys=True) for c, s, v in zip(rows["candidate"], rows["setting"], rows["variant_json"])]
    rows = rows.sort_values("finished").drop_duplicates(["group", "issue"], keep="last")
    rows["metrics"] = rows["metrics_json"].map(json.loads)
    return rows


def score_matrix(g: pd.DataFrame, rows_v: pd.DataFrame, targets: List[str]) -> np.ndarray:
    """[validation row, issue] scores of one setting group (all eight issue jobs required)."""
    key = pd.MultiIndex.from_arrays([rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"]).astype(str)])
    S = np.full((len(rows_v), len(targets)), np.nan)
    for r in g.itertuples():
        pr = pd.read_parquet(paths.get_prediction_path("issue_b", r.key))
        s = pd.Series(pr["score"].to_numpy(), index=pd.MultiIndex.from_arrays([pr["pc_key"], pr["ref_day"].astype(str)]))
        S[:, targets.index(r.issue)] = s.reindex(key).to_numpy()
    return S


def rank_from_scores(S: np.ndarray, rows_idx: np.ndarray) -> np.ndarray:
    """Rank (0 = highest score) of each issue on the ticket rows."""
    sub = S[rows_idx]
    order = np.argsort(-sub, axis=1, kind="mergesort")
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(sub.shape[1])[None, :].repeat(len(sub), 0), axis=1)
    return rank


def auc_brier_ci(y: np.ndarray, s: np.ndarray, pcs: np.ndarray, w: np.ndarray, n_boot: int, seed: int) -> Dict[str, float]:
    """ROC-AUC (unweighted and weighted) and its 95% interval by resampling PCs (row counts as sample weights)."""
    u, inv = np.unique(pcs, return_inverse=True)
    rng = np.random.RandomState(seed)
    vals = []
    for _ in range(n_boot):
        c = rng.multinomial(len(u), np.full(len(u), 1.0 / len(u)))[inv].astype(float)
        if (c * y).sum() == 0 or (c * (1 - y)).sum() == 0:
            continue
        vals.append(roc_auc_score(y, s, sample_weight=c))
    return {"auc": float(roc_auc_score(y, s)), "auc_weighted": float(roc_auc_score(y, s, sample_weight=w)), "auc_ci_low": float(np.percentile(vals, 2.5)), "auc_ci_high": float(np.percentile(vals, 97.5))}


def settings() -> Dict[str, Any]:
    """The frame_variant section (blocks, seed, resamples, minimum positives)."""
    return config.load_contest_config("issue_b")["frame_variant"]


def timedelta_days(n: int) -> timedelta:
    """A helper for the report (days as a timedelta)."""
    return timedelta(days=n)
