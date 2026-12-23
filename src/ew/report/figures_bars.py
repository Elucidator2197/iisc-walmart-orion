"""Figures drawn as bars and lines over the layers and studies (gate G7): lead time, precision and alert volume by tier, fusion methods, the learning curve, the gain of each part
in the ablation, and the backtest of every layer in every forward fold. The ablation, fusion and backtest figures draw the numbers of the tables of the same names, so a figure
and its table cannot disagree. Every plotted number is a Cell citing the stored rows behind it. Settings: the `figures` entries of configs/report.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.report import aggregate as AG
from ew.report import tables_layers as TL
from ew.report import tables_selection as TS
from ew.report.cell import NotBuilt, cell
from ew.report.context import Ctx
from ew.report.figure import FigureResult, numbers
from ew.report.table import Table

NA = "n/a"


def _or_na(c):
    return c if c is not None else NA


def _table_spec(ctx: Ctx, table_id: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """The spec of the table a figure draws, with the figure's own id, title and note."""
    base = next(t for t in ctx.cfg["tables"] if t["id"] == table_id)
    return {**base, "id": spec["id"], "title": spec["title"], "note": spec.get("note", base.get("note", ""))}


def _keep(table: Table, columns: List[str]) -> Table:
    """A copy of a table with only these columns (the same cells, so the same rows are cited)."""
    out = Table(table.id, table.title, table.note, table.uses, table.scales)
    for r in table.rows:
        out.add(**{c: r.get(c, "") for c in columns})
    return out


# ------------------------------------------------------------------------------------------------ lead time
def lead_time(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """Median and mean days from the alert to the ticket for the cases alerted at the top-fraction threshold, per layer and reference."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    got = 0
    for g in ctx.groups():
        if not g.has_rows:
            continue
        med, mean, n = AG.mean_cell(g.rows, "lead_time_median_days"), AG.mean_cell(g.rows, "lead_time_mean_days"), AG.mean_cell(g.rows, "lead_time_n")
        got += med is not None
        t.add(layer=g.label, median_days=_or_na(med), mean_days=_or_na(mean), alerted_cases=_or_na(n))
    if got == 0:
        raise NotBuilt("no layer has a lead time stored with its counted rows at this scale")

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        y = np.arange(len(df))
        ax.barh(y - 0.2, np.nan_to_num(numbers(df, "median_days")), height=0.4, label="median")
        ax.barh(y + 0.2, np.nan_to_num(numbers(df, "mean_days")), height=0.4, label="mean")
        ax.set_yticks(y)
        ax.set_yticklabels(df["layer"], fontsize=7)
        ax.invert_yaxis()
        ax.set_xlabel("days from the alert to the ticket")
        ax.legend(fontsize=8)
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ tiers
def tiers(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """Alerts (true and false positives) and precision of the High and Elevated tiers of the weekly list, per layer."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    got = 0
    for gid in spec["groups"]:
        g = ctx.group(gid)
        if not g.has_rows:
            continue
        for tier, label in (("tier_high", "High"), ("tier_elevated", "Elevated")):
            tp, fp = AG.mean_cell(g.rows, f"{tier}.tp"), AG.mean_cell(g.rows, f"{tier}.fp")
            alerts = AG.mean_cell(g.rows, f"{tier}.tp + {tier}.fp", "mean over folds of the alerts of the tier (true and false positives)")
            precision: Any = NA
            if tp is not None and fp is not None and tp.value + fp.value > 0:
                precision = cell(tp.value / (tp.value + fp.value), list(tp.keys) + list(fp.keys), "mean true alerts divided by mean alerts of the tier")
            got += alerts is not None
            t.add(layer=g.label, tier=label, alerts=_or_na(alerts), true_alerts=_or_na(tp), precision=precision)
    if got == 0:
        raise NotBuilt("no layer has tier counts stored with its counted rows at this scale")

    def draw(df: pd.DataFrame, fig) -> None:
        ax_p, ax_a = fig.subplots(1, 2)
        layers = list(dict.fromkeys(df["layer"]))
        x = np.arange(len(layers))
        for k, tier in enumerate(("High", "Elevated")):
            part = df[df["tier"] == tier].set_index("layer").reindex(layers)
            ax_p.bar(x + (k - 0.5) * 0.4, np.nan_to_num(numbers(part, "precision")), width=0.4, label=tier)
            ax_a.bar(x + (k - 0.5) * 0.4, np.nan_to_num(numbers(part, "alerts")), width=0.4, label=tier)
        for ax, name in ((ax_p, "precision of the tier"), (ax_a, "alerts of the tier")):
            ax.set_xticks(x)
            ax.set_xticklabels(layers, fontsize=7, rotation=20, ha="right")
            ax.set_ylabel(name)
        ax_p.legend(fontsize=8)
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ fusion methods
def fusion_methods(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """ROC-AUC of every fusion setting, with the best single detector of the same rows (the data of the table fusion_populations)."""
    table = TS.fusion_populations(ctx, _table_spec(ctx, "fusion_populations", spec))
    t = _keep(table, ["method", "setting", "roc_auc", "best_single", "gain"])

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        fused = df[df["method"] != "single detector"].copy()
        fused["_auc"] = numbers(fused, "roc_auc")
        fused = fused.sort_values("_auc")
        y = np.arange(len(fused))
        ax.barh(y, fused["_auc"].to_numpy())
        ax.set_yticks(y)
        ax.set_yticklabels([f"{m}: {s}"[:60] for m, s in zip(fused["method"], fused["setting"])], fontsize=6)
        single = numbers(fused, "best_single")
        if np.isfinite(single).any():
            ax.axvline(np.nanmax(single), color="black", linestyle="--", linewidth=0.8, label="best single detector")
            ax.legend(fontsize=8)
        ax.set_xlabel("ROC-AUC")
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ learning curve
def learning_curve(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """ROC-AUC against the number of training weeks used: the mean over folds and each fold."""
    stats = AG.setting_stats(ctx.src.counted(spec["contest"]), ctx.metric)
    if not stats:
        raise NotBuilt("the learning curve contest has no counted row at this scale")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in stats:
        g = s["rows"]
        weeks = AG.mean_cell(g, "train_weeks_used", decimals=1)
        t.add(setting=AG.setting_text(s["setting"]), fold="mean over folds", train_weeks_used=_or_na(weeks), roc_auc=_or_na(AG.mean_cell(g, ctx.metric)))
        for fold in AG.folds_of(g):
            f = AG.at_fold(g, fold)
            rows_v = AG.mean_rows_cell(f, ctx.metric, f"mean over the seeds of the ROC-AUC of fold {fold}")
            used = AG.mean_rows_cell(f, "train_weeks_used", f"training weeks used in fold {fold}")
            t.add(setting=AG.setting_text(s["setting"]), fold=fold, train_weeks_used=_or_na(used), roc_auc=_or_na(rows_v))

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        mean = df[df["fold"] == "mean over folds"].assign(_x=lambda d: numbers(d, "train_weeks_used")).sort_values("_x")
        for fold in [f for f in dict.fromkeys(df["fold"]) if f != "mean over folds"]:
            part = df[df["fold"] == fold].assign(_x=lambda d: numbers(d, "train_weeks_used")).sort_values("_x")
            ax.plot(part["_x"], numbers(part, "roc_auc"), linewidth=0.8, alpha=0.6, label=fold)
        ax.plot(mean["_x"], numbers(mean, "roc_auc"), linewidth=2.2, color="black", marker="o", label="mean over folds")
        ax.set_xlabel("training weeks used")
        ax.set_ylabel("ROC-AUC")
        ax.legend(fontsize=7)
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ ablation
def ablation_bars(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """The gain in ROC-AUC of each part (the data of the table ablation), coloured by the decision the rule gave."""
    table = TS.ablation(ctx, _table_spec(ctx, "ablation", spec))
    t = _keep(table, ["part", "item", "gain", "better_folds", "decision"])

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        d = df.assign(_g=numbers(df, "gain"))
        d = d[np.isfinite(d["_g"])]
        y = np.arange(len(d))
        colors = ["tab:green" if str(x) in ("kept", "passed the add-on rule") else "tab:grey" for x in d["decision"]]
        ax.barh(y, d["_g"].to_numpy(), color=colors)
        ax.axvline(0.0, color="black", linewidth=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{p}: {i}"[:60] for p, i in zip(d["part"], d["item"])], fontsize=6)
        ax.set_xlabel("gain in mean ROC-AUC with the part")
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ backtest
def backtest_lines(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """ROC-AUC of every layer in every forward fold, with the interval of each (the data of the table backtest)."""
    table = TL.backtest(ctx, _table_spec(ctx, "backtest", spec))
    t = _keep(table, ["layer", "fold", "roc_auc", "ci_low", "ci_high"])

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        folds = sorted(set(df["fold"]))
        pos = {f: i for i, f in enumerate(folds)}
        for layer in dict.fromkeys(df["layer"]):
            part = df[df["layer"] == layer]
            x = np.array([pos[f] for f in part["fold"]], dtype=float)
            y, lo, hi = numbers(part, "roc_auc"), numbers(part, "ci_low"), numbers(part, "ci_high")
            err = np.vstack([np.nan_to_num(y - lo), np.nan_to_num(hi - y)])
            ax.errorbar(x, y, yerr=err, marker="o", capsize=2, linewidth=1.0, label=layer)
        ax.set_xticks(range(len(folds)))
        ax.set_xticklabels(folds, fontsize=8)
        ax.set_ylabel("ROC-AUC")
        ax.legend(fontsize=6)
    return FigureResult(t, draw)
