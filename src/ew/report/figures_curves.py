"""Figures drawn as curves (gate G7): ROC and precision-recall curves of the layer winners, reliability before and after calibration, and the capacity of a list.
The curves come from the saved validation predictions of one seed (ew.report.intervals.fold_scores): each fold's curve is read on a fixed grid and the curves of the folds are
averaged. Every plotted point is a Cell citing the rows of the folds behind it. Settings: the `figures` entries and `curve_points`, `reliability_bins` of configs/report.yaml.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from ew.report import aggregate as AG
from ew.report import intervals as IV
from ew.report.cell import NotBuilt, cell
from ew.report.context import Ctx
from ew.report.figure import FigureResult, numbers
from ew.report.table import Table

NA = "n/a"


def _or_na(c):
    return c if c is not None else NA


# ------------------------------------------------------------------------------------------------ ROC and precision-recall
def _on_grid(fs: IV.FoldScores, grid: np.ndarray):
    """(true-positive rate at each false-positive rate of the grid, interpolated precision at each recall of the grid) of one fold."""
    fpr, tpr, _ = roc_curve(fs.y, fs.s)
    prec, rec, _ = precision_recall_curve(fs.y, fs.s)
    order = np.argsort(rec, kind="stable")
    rec_s, prec_s = rec[order], prec[order]
    best_after = np.maximum.accumulate(prec_s[::-1])[::-1]             # the best precision at this recall or higher
    idx = np.searchsorted(rec_s, grid, side="left")
    return np.interp(grid, fpr, tpr), np.where(idx < len(rec_s), best_after[np.clip(idx, 0, len(rec_s) - 1)], 0.0)


def roc_pr_curves(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """The mean over folds of the ROC curve and of the precision-recall curve of every layer (and the reference named in the spec)."""
    grid = np.linspace(0.0, 1.0, int(ctx.rep["curve_points"]))
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    drawn = 0
    for gid in spec["groups"]:
        g = ctx.group(gid)
        folds = IV.fold_scores(ctx, g) if g.has_rows else {}
        if not folds:
            continue
        pairs = [_on_grid(fs, grid) for fs in folds.values()]
        cites = [fs.cite for fs in folds.values()]
        for name, k, xs_name, ys_name in (("ROC", 0, "false_positive_rate", "true_positive_rate"), ("PR", 1, "recall", "precision")):
            ys = np.mean([p[k] for p in pairs], axis=0)
            for x, y in zip(grid, ys):
                t.add(layer=g.label, curve=name,
                      x=cell(float(x), cites, f"{xs_name}: a point of the grid of configs/report.yaml (curve_points)"),
                      y=cell(float(y), cites, f"{ys_name}: mean over the folds of the curve of the saved predictions at this grid point"))
        drawn += 1
    if drawn == 0:
        raise NotBuilt("no layer has saved validation predictions with both classes at this scale")

    def draw(df: pd.DataFrame, fig) -> None:
        ax_roc, ax_pr = fig.subplots(1, 2)
        for layer in dict.fromkeys(df["layer"]):
            for ax, curve in ((ax_roc, "ROC"), (ax_pr, "PR")):
                part = df[(df["layer"] == layer) & (df["curve"] == curve)]
                ax.plot(numbers(part, "x"), numbers(part, "y"), label=layer)
        ax_roc.plot([0, 1], [0, 1], linestyle="--", color="grey", linewidth=0.8)
        ax_roc.set_xlabel("false-positive rate")
        ax_roc.set_ylabel("true-positive rate")
        ax_pr.set_xlabel("recall")
        ax_pr.set_ylabel("precision")
        ax_roc.legend(fontsize=7, loc="lower right")
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ reliability
def _method_rows(ctx: Ctx, rows: pd.DataFrame, method: str) -> pd.DataFrame:
    return rows[[s.get("method") == method for s in rows["setting"]]] if len(rows) else rows


def reliability(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """Observed rate against mean predicted probability in equal-width bins, before and after calibration, on the pooled validation rows of the folds."""
    contest = spec["contest"]
    rows = ctx.src.counted(contest)
    bins = int(ctx.rep["reliability_bins"])
    edges = np.linspace(0.0, 1.0, bins + 1)
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for side in ("before", "after"):
        label = spec[side]["label"]
        mine = AG.first_seed(_method_rows(ctx, rows, spec[side]["method"]), int(ctx.rep["curve_seed"]))
        if mine is None or len(mine) == 0:
            continue
        ps, ys, cites = [], [], []
        for r in mine.itertuples(index=False):
            p = ctx.src.predictions(contest, str(r.key))
            ps.append(p["score"].to_numpy(dtype=float))
            ys.append(p["label"].to_numpy(dtype=float))
            cites.append(r.cite)
        p, y = np.concatenate(ps), np.concatenate(ys)
        keep = np.isfinite(p)
        p, y = p[keep], y[keep]
        idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, bins - 1)
        for b in range(bins):
            sel = idx == b
            if not sel.any():
                continue
            t.add(calibration=label, bin=f"{edges[b]:.1f} to {edges[b + 1]:.1f}",
                  rows=cell(int(sel.sum()), cites, "validation rows of the folds whose predicted probability is in this bin"),
                  mean_predicted=cell(float(p[sel].mean()), cites, "mean predicted probability of the rows in this bin"),
                  observed_rate=cell(float(y[sel].mean()), cites, "share of the rows in this bin that were cases"))
    if t.empty():
        raise NotBuilt("the calibration contest has no counted row with saved predictions for the methods named in configs/report.yaml")

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        for label in dict.fromkeys(df["calibration"]):
            part = df[df["calibration"] == label]
            ax.plot(numbers(part, "mean_predicted"), numbers(part, "observed_rate"), marker="o", label=label)
        ax.plot([0, 1], [0, 1], linestyle="--", color="grey", linewidth=0.8)
        ax.set_xlabel("mean predicted probability")
        ax.set_ylabel("observed rate")
        ax.legend(fontsize=8)
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ capacity
def capacity(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """Recall and precision of each list design against its size, one line per cadence and horizon."""
    stats = AG.setting_stats(ctx.src.counted(spec["contest"]), "precision")
    if not stats:
        raise NotBuilt("the lists contest has no counted row at this scale")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in sorted(stats, key=lambda e: (str(e["setting"].get("cadence", "")), AG.value_of(s_first(e), "horizon") or 0.0, AG.value_of(s_first(e), "size") or 0.0)):
        g = s["rows"]
        t.add(cadence=str(s["setting"].get("cadence", "")), design=s["candidate"],
              horizon_days=_or_na(AG.mean_cell(g, "horizon", decimals=0)), size=_or_na(AG.mean_cell(g, "size", decimals=0)),
              recall=_or_na(AG.mean_cell(g, "recall")), precision=_or_na(AG.mean_cell(g, "precision")))

    def draw(df: pd.DataFrame, fig) -> None:
        ax_r, ax_p = fig.subplots(1, 2)
        for (cadence, horizon), part in df.groupby(["cadence", "horizon_days"], sort=False):
            part = part.assign(_s=numbers(part, "size")).sort_values("_s")
            label = f"{cadence}, horizon {horizon} days"
            ax_r.plot(part["_s"], numbers(part, "recall"), marker="o", label=label)
            ax_p.plot(part["_s"], numbers(part, "precision"), marker="o", label=label)
        for ax, name in ((ax_r, "recall"), (ax_p, "precision")):
            ax.set_xscale("log")
            ax.set_xlabel("list size")
            ax.set_ylabel(name)
        ax_r.legend(fontsize=6)
    return FigureResult(t, draw)


def s_first(entry: Dict[str, Any]):
    """The first stored row of a setting entry (the rows of one setting share the design's size and horizon)."""
    return entry["rows"].iloc[0]
