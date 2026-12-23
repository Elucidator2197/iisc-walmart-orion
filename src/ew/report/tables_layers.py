"""Tables of the layer winners and the simple rules beside them (gate G7): the stored rows by status, the measures per layer (also NAB and false alarms, the same table with other
measures), the main results with intervals, the backtest by fold, the fleet-adjusted alerts and the stability between pairs of weeks. Every number is a Cell with the rows behind it.
The winner file names the setting of a layer; the numbers come from its counted rows (ew.report.layers). Settings: the `tables` entries of configs/report.yaml.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, Optional

import numpy as np
from scipy.stats import spearmanr

from ew.core import config
from ew.report import aggregate as AG
from ew.report import intervals as IV
from ew.report.cell import Cell, NotBuilt, cell
from ew.report.context import Ctx
from ew.report.layers import Group
from ew.report.table import Table

NA = "n/a"


def _or_na(c: Optional[Cell]):
    return c if c is not None else NA


def _labels(g: Group) -> Dict[str, str]:
    """The text columns of a layer or reference row."""
    return {"layer": g.label, "kind": g.kind, "setting": f"{g.candidate}: {g.setting}" if g.has_rows else "", "note": g.note if g.has_rows else f"{NA}: {g.missing}"}


def _folds_cell(rows) -> Optional[Cell]:
    if rows is None or len(rows) == 0:
        return None
    return cell(len(AG.folds_of(rows)), list(rows["cite"]), "number of forward folds with stored rows for this setting")


# ------------------------------------------------------------------------------------------------ status
def status_counts(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """How many stored rows each contest has at the scale, how many count, and how many do not and why (status, or other hashes)."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""), uses="record")
    cols = {"stored": None, "counted": "", "ok": "ok", "failed": "failed", "skipped": "skipped", "trimmed": "trimmed"}
    for name in [e["contest"] for e in config.load_project_config()["run_order"]]:
        e = ctx.src.everything(name)
        if e.empty:
            continue
        status = e["status"].astype(str).str.lower()
        stale = e["reason"].str.endswith("hash differs")
        cells: Dict[str, Any] = {}
        for col, want in cols.items():
            mask = np.ones(len(e), bool) if want is None else ((e["reason"] == "").to_numpy() if want == "" else (status == want).to_numpy())
            sub = e[mask]
            cells[col] = cell(len(sub), list(sub["cite"]), f"number of stored rows at this scale: {col}", "count") if len(sub) else "-"
        sub = e[stale]
        cells["other_hashes"] = cell(len(sub), list(sub["cite"]), "rows with status ok whose code, config or frame hash is not the current one (kept, never counted)", "count") if len(sub) else "-"
        t.add(contest=name, **cells)
    if t.empty():
        raise NotBuilt("no contest has a stored row at this scale")
    return t


# ------------------------------------------------------------------------------------------------ measures
def measures(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per layer and reference: the mean over folds (of the mean over seeds) of each measure named in the spec."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    got = 0
    for g in ctx.groups():
        cells: Dict[str, Any] = {}
        for m in spec["measures"]:
            c = AG.mean_cell(g.rows, m) if g.has_rows else None
            got += c is not None
            cells[m] = _or_na(c)
        t.add(**_labels(g), folds=_or_na(_folds_cell(g.rows if g.has_rows else None)), **cells)
    if got == 0:
        raise NotBuilt("no layer or reference has a counted row with any of these measures at this scale")
    return t


# ------------------------------------------------------------------------------------------------ main results
def main_results(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """ROC-AUC with the 95 percent interval of the mean over folds, and the measures beside it, for every layer and reference (rows and predictions of one seed)."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    seed = int(ctx.rep["curve_seed"])
    got = 0
    for g in ctx.groups():
        if not g.has_rows:
            t.add(**_labels(g))
            continue
        rows = AG.first_seed(g.rows, seed)
        iv = IV.mean_interval(IV.fold_scores(ctx, g))
        beside = {m: _or_na(AG.mean_cell(rows, m)) for m in spec["beside"]}
        lo = hi = NA
        if iv is not None:
            lo = cell(iv["ci_low"], iv["cites"], "95 percent bootstrap interval of the mean ROC-AUC over folds: lower end (the folds' resamples averaged together)")
            hi = cell(iv["ci_high"], iv["cites"], "95 percent bootstrap interval of the mean ROC-AUC over folds: upper end")
        c = AG.mean_cell(rows, ctx.metric)
        got += c is not None
        t.add(**_labels(g), roc_auc=_or_na(c), ci_low=lo, ci_high=hi, **beside, folds=_or_na(_folds_cell(rows)))
    if got == 0:
        raise NotBuilt("no layer or reference has a counted row at this scale")
    return t


# ------------------------------------------------------------------------------------------------ backtest
def backtest(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per layer (or reference) and forward fold: the measures of that fold, and the interval of its ROC-AUC from the saved predictions."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    seed = int(ctx.rep["curve_seed"])
    for g in ctx.groups():
        if not g.has_rows:
            continue
        rows = AG.first_seed(g.rows, seed)
        fs = IV.fold_scores(ctx, g)
        for fold in AG.folds_of(rows):
            r = AG.at_fold(rows, fold).iloc[0]
            iv = IV.fold_interval(fs[fold]) if fold in fs else None
            lo = hi = NA
            if iv is not None:
                lo = cell(iv["ci_low"], [fs[fold].cite], "95 percent bootstrap interval of the ROC-AUC of this fold: lower end")
                hi = cell(iv["ci_high"], [fs[fold].cite], "95 percent bootstrap interval of the ROC-AUC of this fold: upper end")
            cells = {m: _or_na(AG.value_cell(r, m)) for m in spec["measures"]}
            t.add(layer=g.label, kind=g.kind, fold=fold, **cells, ci_low=lo, ci_high=hi, cases=_or_na(AG.value_cell(r, "cases")), rows=_or_na(AG.value_cell(r, "rows")))
    if t.empty():
        raise NotBuilt("no layer or reference has a counted row at this scale")
    return t


# ------------------------------------------------------------------------------------------------ fleet alerts
def fleet_alerts(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """Precision in the top share of the fleet and the alerts of the weekly list per week and per day, for every layer and reference."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    days = int(ctx.rep["days_per_week"])
    got = 0
    for g in ctx.groups():
        if not g.has_rows:
            t.add(**_labels(g))
            continue
        prec = AG.mean_cell(g.rows, spec["precision"])
        per_week = AG.mean_cell(g.rows, spec["alerts"], how="mean over folds of the alerts of the weekly list (true and false positives of the High and Elevated tiers)")
        per_day = None
        if per_week is not None:
            per_day = cell(per_week.value / days, per_week.keys, "alerts per week divided by the days of a week")
        got += prec is not None or per_week is not None
        t.add(**_labels(g), fleet_precision=_or_na(prec), alerts_per_week=_or_na(per_week), alerts_per_day=_or_na(per_day))
    if got == 0:
        raise NotBuilt("no layer or reference has counted rows with the tier counts or the fleet precision at this scale")
    return t


# ------------------------------------------------------------------------------------------------ week pairs
def week_pair_stability(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """For every pair of forward folds: the Spearman correlation of the settings' ROC-AUC in the two folds, and whether the folds agree on the best setting."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    need = int(spec["min_settings"])
    for name in spec["contests"]:
        rows = ctx.src.counted(name)
        if rows.empty:
            continue
        stats = AG.setting_stats(rows, ctx.metric)
        folds = sorted({f for s in stats for f in s["fold_means"]})
        for a, b in combinations(folds, 2):
            common = [s for s in stats if a in s["fold_means"] and b in s["fold_means"]]
            if len(common) < need:
                continue
            va = np.array([s["fold_means"][a][0] for s in common])
            vb = np.array([s["fold_means"][b][0] for s in common])
            cites = [c for s in common for f in (a, b) for c in s["fold_means"][f][1]]
            rho = spearmanr(va, vb)[0] if np.ptp(va) > 0 and np.ptp(vb) > 0 else float("nan")
            best_a, best_b = common[int(np.argmax(va))], common[int(np.argmax(vb))]
            same = "yes" if (best_a["candidate"], best_a["sid"]) == (best_b["candidate"], best_b["sid"]) else "no"
            t.add(contest=name, fold_a=a, fold_b=b,
                  settings=cell(len(common), cites, "settings with a ROC-AUC in both folds"),
                  spearman=cell(float(rho), cites, "Spearman rank correlation of the settings' mean ROC-AUC in the two folds") if np.isfinite(rho) else NA,
                  agree_on_best=same)
    if t.empty():
        raise NotBuilt(f"no contest has {need} settings with counted rows in two forward folds at this scale")
    return t
