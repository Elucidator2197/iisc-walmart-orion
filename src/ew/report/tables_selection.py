"""Tables about how the settings were chosen (gate G7): the dev order beside the full order, fusion on the population it is scored on, the ablation of the add-on groups, the
A+B score sets and the fusion input sets, the search space and the cost of each study, and the rows and cases of each fold. Every number is a Cell with the rows behind it.
Settings: the `tables` entries of configs/report.yaml (contests, measures, the dev-only places shown).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config
from ew.core.hashing import canonical_json
from ew.report import aggregate as AG
from ew.report.cell import Cell, NotBuilt, cell
from ew.report.context import Ctx
from ew.report.table import Table

NA = "n/a"
VERDICT_TEXT = {"trusted": "trusted", "untrusted": "dev screen not trusted", "pending": "pending full scale"}


def _or_na(c: Optional[Cell]):
    return c if c is not None else NA


# ------------------------------------------------------------------------------------------------ dev to full
def dev_to_full(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """The dev order beside the full order, per family (PLAN 12): a family is `trusted` when its full first place was its dev first place, `dev screen not trusted` when not."""
    if ctx.scale != "full":
        raise NotBuilt(f"the dev-to-full check compares the dev and full scales; this report is of scale {ctx.scale}")
    t = Table(spec["id"], spec["title"], spec.get("note", ""), scales=("dev", "full"))
    keep_dev = int(spec["dev_only_per_family"])
    for name in spec["contests"]:
        metric = str(config.load_contest_config(name).get("metric") or ctx.metric)
        dev, full = AG.setting_stats(ctx.src.counted(name, "dev"), metric), AG.setting_stats(ctx.src.counted(name, "full"), metric)
        if not dev and not full:
            continue
        for fam in sorted({s["family"] for s in dev + full}):
            d = [s for s in dev if s["family"] == fam]
            f = [s for s in full if s["family"] == fam]
            verdict = "pending" if not (d and f) else ("trusted" if (d[0]["candidate"], d[0]["sid"]) == (f[0]["candidate"], f[0]["sid"]) else "untrusted")
            shown: Dict[Any, None] = {(s["candidate"], s["sid"]): None for s in f}
            shown.update({(s["candidate"], s["sid"]): None for s in d[:keep_dev]})
            for cand, sid in shown:
                de = next((s for s in d if (s["candidate"], s["sid"]) == (cand, sid)), None)
                fu = next((s for s in f if (s["candidate"], s["sid"]) == (cand, sid)), None)
                ref = de or fu
                cells: Dict[str, Any] = {}
                for tag, entry, order in (("dev", de, d), ("full", fu, f)):
                    if entry is None:
                        cells[f"{tag}_place"], cells[f"{tag}_mean"] = "-", "-"
                        continue
                    cells[f"{tag}_place"] = cell(order.index(entry) + 1, entry["cites"], f"place among the settings of the family by the mean {metric} at the {tag} scale")
                    cells[f"{tag}_mean"] = cell(entry["mean"], entry["cites"], f"mean over folds of the mean over seeds of {metric}, {tag} scale", "mean_folds", metric)
                t.add(contest=name, family=fam, setting=f"{cand}: {AG.setting_text(ref['setting'])}", **cells, verdict=VERDICT_TEXT[verdict])
    if t.empty():
        raise NotBuilt("no contest with a dev scale has counted rows at the dev or the full scale")
    return t


# ------------------------------------------------------------------------------------------------ fusion
def fusion_populations(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """Every fusion setting beside the best single detector on the same rows, then the single detectors; the population is the one the fusion is scored on."""
    rows = ctx.src.counted(spec["contest"])
    if rows.empty:
        raise NotBuilt("the fusion contest has no counted row at this scale")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    pop = spec["population"]
    stats = AG.setting_stats(rows, ctx.metric)
    for s in stats:
        g = s["rows"]
        ahead = [v for v, _ in AG.fold_means(g, f"{ctx.metric} - best_single_auc_all_rows").values()]
        better = cell(int(sum(v > 0 for v in ahead)), s["cites"], "number of folds where the fusion is ahead of the best single detector") if ahead else NA
        t.add(population=pop, method=s["candidate"], setting=AG.setting_text(s["setting"]), roc_auc=_or_na(AG.mean_cell(g, ctx.metric)),
              best_single=_or_na(AG.mean_cell(g, "best_single_auc_all_rows")), gain=_or_na(AG.mean_cell(g, f"{ctx.metric} - best_single_auc_all_rows")), better_folds=better,
              folds=cell(len(s["fold_means"]), s["cites"], "number of forward folds with stored rows for this setting"))
    seen: Dict[str, None] = {}
    for s in stats:
        for r in s["rows"].itertuples(index=False):
            seen.update(dict.fromkeys((r.m.get(spec["single_path"]) or {}).keys()))
    for det in seen:
        path = f"{spec['single_path']}.{det}"
        owner = next((s for s in stats if AG.mean_cell(s["rows"], path) is not None), None)
        if owner is None:
            continue
        t.add(population=pop, method="single detector", setting=det, roc_auc=_or_na(AG.mean_cell(owner["rows"], path)), best_single="-", gain="-", better_folds="-", folds="-")
    return t


# ------------------------------------------------------------------------------------------------ ablation
def _pair(part: str, item: str, without: pd.DataFrame, with_: pd.DataFrame, metric: str, decision: str) -> Dict[str, Any]:
    a, b = AG.mean_cell(without, metric), AG.mean_cell(with_, metric)
    if a is None or b is None:
        return {"part": part, "item": item, "without": _or_na(a), "with": _or_na(b), "gain": NA, "better_folds": NA, "decision": decision}
    fa, fb = AG.fold_means(without, metric), AG.fold_means(with_, metric)
    common = sorted(set(fa) & set(fb))
    cites = list(a.keys) + list(b.keys)
    gain = cell(b.value - a.value, cites, "mean ROC-AUC with the part minus the mean without it") if common else NA
    better = cell(int(sum(fb[f][0] > fa[f][0] for f in common)), cites, "number of folds where the setting with the part is ahead of the one without it") if common else NA
    return {"part": part, "item": item, "without": a, "with": b, "gain": gain, "better_folds": better, "decision": decision}


def _without(setting: Dict[str, Any], drop: str) -> Dict[str, Any]:
    return {k: v for k, v in setting.items() if k != drop}


def ablation(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """The add-on groups, the score sets of A+B and the input sets of the fusion, each with and without, on the same folds."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    m = ctx.metric
    addons = ctx.src.counted("addons")
    if len(addons):
        winner = ctx.src.winner("addons") or {}
        for grp in sorted({str(s.get("group")) for s in addons["setting"]}):
            on = addons[[s.get("group") == grp and s.get("with_group") is True for s in addons["setting"]]]
            off = addons[[s.get("group") == grp and s.get("with_group") is False for s in addons["setting"]]]
            kept = (winner.get("groups") or {}).get(grp, {}).get("kept")
            t.add(**_pair("add-on group", grp, off, on, m, "" if kept is None else ("kept" if kept else "not kept")))
    ab = ctx.src.counted("a_plus_b")
    if len(ab):
        test = ab[[s.get("part") == "test" for s in ab["setting"]]]
        bases: Dict[str, List[int]] = {}
        for idx, setting in zip(test.index, test["setting"]):
            bases.setdefault(canonical_json(_without(setting, "score_set")), []).append(idx)
        sets = ((ctx.src.winner("a_plus_b") or {}).get("part1") or {}).get("sets") or {}
        for idxs in bases.values():
            same = test.loc[idxs]
            none = same[[s.get("score_set") == "none" for s in same["setting"]]]
            for ss in sorted({str(s.get("score_set")) for s in same["setting"]} - {"none"}):
                with_ = same[[s.get("score_set") == ss for s in same["setting"]]]
                passed = (sets.get(ss) or {}).get("passed")
                t.add(**_pair("A+B score set", f"{ss} detector scores added to B", none, with_, m, "" if passed is None else ("passed the add-on rule" if passed else "failed the add-on rule")))
    fu = ctx.src.counted("fusion")
    if len(fu):
        by_rest: Dict[Any, Dict[str, pd.DataFrame]] = {}
        for (cand, _sid), sub in fu.groupby(["candidate", "sid"], sort=False):
            setting = sub.iloc[0]["setting"]
            by_rest.setdefault((cand, canonical_json(_without(setting, "inputs"))), {})[str(setting.get("inputs"))] = sub
        for (cand, _rest), by in sorted(by_rest.items()):
            if "top1" in by and "top3" in by:
                rest = _without(by["top1"].iloc[0]["setting"], "inputs")
                t.add(**_pair("fusion input set", f"{cand}: {AG.setting_text(rest)}", by["top1"], by["top3"], m, "three detectors instead of the best one"))
    if t.empty():
        raise NotBuilt("the add-on, A+B and fusion contests have no counted rows at this scale")
    return t


# ------------------------------------------------------------------------------------------------ search space and cost
def search_space(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """Settings and jobs stored for each contest at the scale, by status."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""), uses="stored")
    for name in [e["contest"] for e in config.load_project_config()["run_order"]]:
        e = ctx.src.stored(name)
        if e.empty:
            continue
        status = e["status"].astype(str).str.lower()
        by = {k: e[status == k] for k in ("ok", "failed", "skipped", "trimmed")}
        pairs = e[["candidate", "sid"]].drop_duplicates()
        t.add(contest=name,
              candidates=cell(int(e["candidate"].nunique()), list(e["cite"]), "number of candidates with a stored row"),
              settings=cell(len(pairs), list(e["cite"]), "number of distinct (candidate, setting) pairs with a stored row"),
              jobs=cell(len(e), list(e["cite"]), "number of stored jobs (candidate, setting, fold, seed)", "count"),
              **{k: (cell(len(v), list(v["cite"]), f"stored jobs with status {k}", "count") if len(v) else "-") for k, v in by.items()})
    if t.empty():
        raise NotBuilt("no contest has a stored row of the current hashes at this scale")
    return t


def runtime_cost(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """Seconds and peak memory over the stored jobs of each contest at the scale."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""), uses="stored")
    for name in [e["contest"] for e in config.load_project_config()["run_order"]]:
        e = ctx.src.stored(name)
        if e.empty:
            continue
        t.add(contest=name, jobs=cell(len(e), list(e["cite"]), "number of stored jobs", "count"),
              seconds=_or_na(AG.sum_cell(e, "col.seconds", "sum of the seconds of every stored job")),
              seconds_per_job=_or_na(AG.mean_rows_cell(e, "col.seconds", "mean seconds of a stored job")),
              peak_mb_max=_or_na(AG.extreme_cell(e, "col.peak_mb", "max", "largest peak memory (MB) of a stored job")))
    if t.empty():
        raise NotBuilt("no contest has a stored row of the current hashes at this scale")
    return t


# ------------------------------------------------------------------------------------------------ dataset summary
def dataset_summary(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """Training and validation rows and cases of each forward fold, from the rows of the direct model."""
    g = ctx.group(spec["layer"])
    if not g.has_rows:
        raise NotBuilt(f"the layer {g.label} has no counted rows at this scale: {g.missing}")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    rows = AG.first_seed(g.rows, int(ctx.rep["curve_seed"]))
    for fold in AG.folds_of(rows):
        r = AG.at_fold(rows, fold).iloc[0]
        t.add(fold=fold, **{c: _or_na(AG.value_cell(r, f"col.{c}", f"{c} stored with this row")) for c in spec["columns"]})
    return t
