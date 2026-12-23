"""Tables of the studies beside the early-warning layers (gate G7): calibration methods, list designs, knowledge graph methods, the vector database and ticket retrieval,
duplicate groups, the label classifier and the ticket-side classifiers against the simple rule. Every number is a Cell with the rows (or the JSON file) behind it.
Settings: the `tables` entries of configs/report.yaml (contests, measures, how many settings are shown).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest import results
from ew.core import config
from ew.core.hashing import canonical_json
from ew.evaluation import significance as SG
from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report.cell import Cell, NotBuilt, cell
from ew.report.context import Ctx
from ew.report.table import Table

NA = "n/a"


def _or_na(c: Optional[Cell]):
    return c if c is not None else NA


def _measures(rows: pd.DataFrame, names: List[str]) -> Dict[str, Any]:
    return {m: _or_na(AG.mean_cell(rows, m)) for m in names}


def _contest_metric(contest: str, default: str) -> str:
    return str(config.load_contest_config(contest).get("metric") or default)


# ------------------------------------------------------------------------------------------------ calibration
def calibration(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per calibration method, in the order of the contest file: the mean over the scored folds of each measure."""
    rows = ctx.src.counted(spec["contest"])
    stats = AG.setting_stats(rows, _contest_metric(spec["contest"], "neg_brier"))
    if not stats:
        raise NotBuilt("the calibration contest has no counted row at this scale")
    chosen = ((ctx.src.winner(spec["contest"]) or {}).get("setting") or {}).get("candidate")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in sorted(stats, key=lambda e: (e["rank"], e["candidate"])):
        t.add(method=s["candidate"], role="no calibration (reference)" if s["ref"] else "", chosen="yes" if s["candidate"] == chosen else "",
              **_measures(s["rows"], spec["measures"]), folds=cell(s["folds"], s["cites"], "number of forward folds scored"))
    return t


# ------------------------------------------------------------------------------------------------ lists
def list_designs(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per list design (cadence, size, horizon): the mean over folds of each measure; the design in use and the designs the contest cannot tell apart are marked."""
    rows = ctx.src.counted(spec["contest"])
    stats = AG.setting_stats(rows, _contest_metric(spec["contest"], "precision"))
    if not stats:
        raise NotBuilt("the lists contest has no counted row at this scale")
    w = ctx.src.winner(spec["contest"]) or {}
    tied = {canonical_json(d) for g in w.get("tied_groups", []) if len(g.get("designs", [])) > 1 for d in g["designs"]}
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in sorted(stats, key=lambda e: (str(e["setting"].get("cadence", "")), e["sid"])):
        st = s["setting"]
        numbers = {m: _or_na(AG.mean_cell(s["rows"], m, decimals=0)) for m in spec["design_numbers"]}
        t.add(cadence=str(st.get("cadence", "")), design=s["candidate"], in_use="yes" if s["ref"] else "", tied_with_other_designs="yes" if s["sid"] in tied else "",
              **numbers, **_measures(s["rows"], spec["measures"]))
    return t


# ------------------------------------------------------------------------------------------------ knowledge graph
def kg_methods(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per knowledge graph method and setting: accuracy of the fix class and the case-retrieval measures; the McNemar test against the reference comes from the winner file."""
    stats = AG.setting_stats(ctx.src.counted(spec["contest"]), "top1")
    if not stats:
        raise NotBuilt("the knowledge graph contest has no counted row at this scale")
    winner = ctx.src.winner(spec["contest"]) or {}
    rel = ctx.src.winner_file(spec["contest"])
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in stats:
        extra: Dict[str, Any] = {k: NA for k in spec["from_winner"]}
        for i, e in enumerate(winner.get("settings") or []):
            if e.get("candidate") == s["candidate"] and canonical_json(e.get("setting") or {}) == s["sid"]:
                for k in spec["from_winner"]:
                    if isinstance(e.get(k), bool):
                        extra[k] = "yes" if e[k] else "no"
                    else:
                        extra[k] = _or_na(FL.file_cell(winner, rel, f"settings[{i}].{k}", f"{k} of this setting in the winner file of the contest"))
        t.add(method=s["candidate"], setting=AG.setting_text(s["setting"]), reference="yes" if s["ref"] else "", **_measures(s["rows"], spec["measures"]), **extra)
    return t


# ------------------------------------------------------------------------------------------------ vector database
def _first_line(text: Any) -> str:
    lines = str(text).strip().splitlines()
    return lines[0][:200] if lines else ""


def vector_database(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """The index study (one line per setting, measured or not), the retrieval of past tickets, and which index library could run the study."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    stored = ctx.src.stored(spec["contest"])
    if len(stored):
        for (cand, sid), g in stored.groupby(["candidate", "sid"], sort=False):
            ok = g[g["reason"] == ""]
            first = g.iloc[0]
            status = "measured" if len(ok) else "not measured: " + (_first_line(first["reason_or_traceback"]) or str(first["status"]))
            t.add(part="index study", method=cand, setting=AG.setting_text(first["setting"]), status=status,
                  **{m: _or_na(AG.mean_cell(ok, m) if len(ok) else None) for m in spec["measures"]})
    ret = ctx.src.counted(spec["retrieval"])
    for cand in sorted(set(ret["candidate"])) if len(ret) else []:
        g = ret[ret["candidate"] == cand]
        t.add(part="retrieval of past tickets", method=cand, setting=AG.setting_text(g.iloc[0]["setting"]), status="measured",
              **{m: _or_na(AG.mean_cell(g, m)) for m in spec["retrieval_measures"]})
    lib = ctx.src.csv_file(spec["library_check"])
    if lib is None:
        t.add(part="index library", method=NA, setting="", status=f"{NA}: no saved library check ({spec['library_check']})")
    else:
        for r in lib.itertuples(index=False):
            t.add(part="index library", method=str(r.library), setting="", status=f"installed: {str(r.installed).lower()}; used: {str(r.used).lower()}; {r.why}")
    if not any(isinstance(v, Cell) for row in t.rows for v in row.values()) and not len(stored) and lib is None:
        raise NotBuilt("the vector database contest has no stored row at this scale, and no library check is saved")
    return t


# ------------------------------------------------------------------------------------------------ duplicates, label classifier
def _top(ctx: Ctx, spec: Dict[str, Any], metric: str, what: str) -> Table:
    stats = AG.setting_stats(ctx.src.counted(spec["contest"]), metric)
    if not stats:
        raise NotBuilt(f"the {what} contest has no counted row at this scale")
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for s in stats[: int(spec["top"])]:
        t.add(method=s["candidate"], setting=AG.setting_text(s["setting"]), reference="yes" if s["ref"] else "", **_measures(s["rows"], spec["measures"]))
    return t


def duplicate_groups(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """The best `top` duplicate-grouping settings by pair F1: pair precision and recall, purity beside chance purity, how many tickets are grouped and the group sizes."""
    return _top(ctx, spec, "pair_f1", "duplicates")


def label_validation(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """The best `top` settings of the label classifier by ROC-AUC on unseen ticket templates, with the other measures."""
    return _top(ctx, spec, ctx.metric, "label classifier")


# ------------------------------------------------------------------------------------------------ ticket side against the simple rule
def _answers(ctx: Ctx, contest: str, rows: pd.DataFrame) -> Optional[pd.DataFrame]:
    """(ticket, right) for every ticket of the rows' folds at the curve seed: whether the top-1 class is the true class; None when the predictions hold no classes."""
    parts = []
    for r in AG.first_seed(rows, int(ctx.rep["curve_seed"])).itertuples(index=False):
        p = ctx.src.predictions(contest, str(r.key))
        if "correct_top1" in p.columns:
            right = p["correct_top1"].astype(bool).to_numpy()
        elif {"true_class", "pred_class"} <= set(p.columns):
            right = (p["true_class"].astype(str) == p["pred_class"].astype(str)).to_numpy()
        else:
            return None
        base = p["pc_key"].astype(str).reset_index(drop=True) + "|" + p["ref_day"].astype(str).reset_index(drop=True)
        parts.append(pd.DataFrame({"ticket": str(r.fold) + "|" + base + "|" + base.groupby(base).cumcount().astype(str), "right": right}))
    return pd.concat(parts, ignore_index=True) if parts else None


def _mcnemar(ctx: Ctx, contest: str, rows: pd.DataFrame, rule_rows: pd.DataFrame) -> Any:
    """The exact McNemar p-value of the top-1 answers of two sets of rows on the same tickets, as a Cell; text n/a when the answers are not saved."""
    a, b = _answers(ctx, contest, rows), _answers(ctx, contest, rule_rows)
    if a is None or b is None:
        return f"{NA}: the answers are not saved"
    m = a.merge(b, on="ticket", suffixes=("_a", "_b"))
    if m.empty:
        return f"{NA}: no ticket scored by both"
    seed = int(ctx.rep["curve_seed"])
    cites = list(AG.first_seed(rows, seed)["cite"]) + list(AG.first_seed(rule_rows, seed)["cite"])
    return cell(SG.mcnemar_exact(m["right_a"], m["right_b"])["p"], cites,
                "two-sided exact McNemar test of the top-1 answers of this method and of the simple rule on the same tickets")


def _task_lines(ctx: Ctx, spec: Dict[str, Any], task: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The lines of one task: the winner, the simple rule, and (when the winner is the simple rule) the best other method."""
    contest, label = task["contest"], task["label"]
    body = ctx.src.winner(contest)
    chosen = results.chosen_setting(contest, body) if body else None
    counted = ctx.src.counted(contest)
    win = AG.of_setting(counted, chosen["candidate"], canonical_json(chosen["params"])) if chosen is not None and len(counted) else None
    if win is None or len(win) == 0:
        return [{"task": label, "role": "winner", "method": NA, "setting": f"{NA}: no counted winner at this scale"}]
    rule_name = task.get("simple_rule")
    rule_stats = AG.setting_stats(counted[counted["candidate"] == rule_name], "top1") if rule_name else []
    best_rule = rule_stats[0]["rows"] if rule_stats else None
    winner_is_rule = bool(rule_name) and chosen["candidate"] == rule_name
    lines = [{"task": label, "role": "winner", "method": chosen["candidate"], "setting": AG.setting_text(chosen["params"]), **_measures(win, spec["measures"]),
              "mcnemar_p": (f"{NA}: the winner is the simple rule" if winner_is_rule else (_mcnemar(ctx, contest, win, best_rule) if best_rule is not None else f"{NA}: the simple rule's answers are not saved"))}]
    if best_rule is not None:
        rule = {"task": label, "role": "simple rule", "method": rule_name, "setting": AG.setting_text(best_rule.iloc[0]["setting"]), **_measures(best_rule, spec["measures"]), "mcnemar_p": ""}
    else:
        beside = {m: _or_na(AG.mean_cell(win, spec["rule_measures"][m])) if m in spec["rule_measures"] else NA for m in spec["measures"]}
        rule = {"task": label, "role": "simple rule", "method": "most common class", "setting": "accuracy stored with every row of the winner's setting", **beside, "mcnemar_p": ""}
    lines.append(rule)
    if winner_is_rule:
        others = AG.setting_stats(counted[counted["candidate"] != rule_name], "top1")
        if others and best_rule is not None:
            top = others[0]
            lines.append({"task": label, "role": "best other method", "method": top["candidate"], "setting": AG.setting_text(top["setting"]), **_measures(top["rows"], spec["measures"]),
                          "mcnemar_p": _mcnemar(ctx, contest, top["rows"], best_rule)})
    return lines


def ticket_side(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One block per ticket-side task: the winner, the simple rule (the most common class) and, where the winner is the simple rule, the best other method; the exact McNemar
    test of the top-1 answers where the simple rule's answers are saved."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for task in spec["tasks"]:
        for line in _task_lines(ctx, spec, task):
            t.add(**line)
    if all(str(r.get("method")) == NA for r in t.rows):
        raise NotBuilt("neither ticket-side contest has a counted winner at this scale")
    return t
