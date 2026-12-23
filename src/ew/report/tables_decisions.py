"""Tables of the decisions and of the checks behind them (gate G7): the variant that is served and why, the locked test and the live check, the paired comparisons of the layers
(DeLong and the interval of the gain), and the data problems the checks found. Every number is a Cell with the rows or files behind it.
Settings: the `tables` entries and `pairs` of configs/report.yaml; the rules of the variants contest are in configs/contests/variants.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ew.core import config
from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report import intervals as IV
from ew.report.cell import Cell, NotBuilt, cell
from ew.report.context import Ctx
from ew.report.table import Table

NA = "n/a"


def _or_na(c: Optional[Cell]):
    return c if c is not None else NA


# ------------------------------------------------------------------------------------------------ variants
def variants(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per variant (B, A+B, A): the measures from its counted rows, which rule judged it against the current choice, the gain and the folds it won (from the winner
    file of the contest), and whether it is the one served; then the order of the variants by each measure."""
    rows = ctx.src.counted(spec["contest"])
    body = ctx.src.winner(spec["contest"])
    if body is None and rows.empty:
        raise NotBuilt("the variants contest has no winner file and no counted row at this scale")
    rel = ctx.src.winner_file(spec["contest"])
    vcfg = config.load_contest_config(spec["contest"])["variants"]
    served = (body or {}).get("served")
    judged = {d.get("variant"): (i, d) for i, d in enumerate((body or {}).get("decisions") or [])}
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for name in vcfg["order"]:
        mine = rows[rows["candidate"] == name] if len(rows) else rows
        i, d = judged.get(name, (None, None))
        gain: Any = "-"
        better: Any = "-"
        if d is not None:
            gain = _or_na(FL.file_cell(body, rel, f"decisions[{i}].gain", f"gain of {name} over the current choice in the winner file of the contest"))
            better = _or_na(FL.file_cell(body, rel, f"decisions[{i}].better_folds", f"folds where {name} is ahead of the current choice, in the winner file of the contest"))
        t.add(variant=name, source=str(vcfg["sources"].get(name, "")), served="yes" if served == name else "",
              rule=str(d.get("rule", "")) if d else ("default" if name == vcfg["default"] else ""), rule_status=str(d.get("status", "")) if d else "",
              gain=gain, better_folds=better, **{m: _or_na(AG.mean_cell(mine, m) if len(mine) else None) for m in spec["measures"]})
    for measure, order in ((body or {}).get("orders") or {}).items():
        t.add(variant=f"order by {measure}", source=" > ".join(str(n) for n in order))
    for diff in (body or {}).get("disagreement") or []:
        t.add(variant=f"order by {diff.get('measure')} differs from the rule metric", source=str(diff.get("text", "")))
    return t


# ------------------------------------------------------------------------------------------------ locked test
def locked_test(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """One line per model and set (locked test, live check): the measures of the row stored when the frozen model was scored, and the sha256 of the model file; a model that
    was not scored (A+B when not adopted) is listed with its status and reason."""
    rows = ctx.src.locked(only_ok=False)
    if rows.empty:
        raise NotBuilt(f"no locked-test row at scale {ctx.scale}: the freeze and score-locked have not run on these results")
    order = list(config.load_contest_config("variants")["variants"]["order"])
    rows = rows.assign(_o=[order.index(c) if c in order else len(order) for c in rows["candidate"]]).sort_values(["stage", "_o", "candidate"]).reset_index(drop=True)
    statement = " ".join(str(config.load_section("freeze")["locked"]["statement"]).split())
    t = Table(spec["id"], spec["title"], f"{spec.get('note', '')} {statement}".strip())
    for _, r in rows.iterrows():
        meta = (r["p"] or {}).get("resolved", {})
        sha = str(meta.get("model_sha256") or "")
        ok = r["reason"] == ""
        status = "ok" if ok else f"{r['status']}: {str(r['reason_or_traceback']).strip().splitlines()[-1][:200] if str(r['reason_or_traceback']).strip() else ''}"
        cells = {m: (_or_na(AG.value_cell(r, m, f"{m} of the stored row of this model on this set")) if ok else NA) for m in spec["measures"]}
        t.add(set=str(meta.get("set_label") or f"stage {r['stage']}"), weeks=str(r["fold"]), model=str(r["candidate"]), status=status, frozen_model=f"sha256:{sha[:12]}" if sha else "", **cells)
    return t


# ------------------------------------------------------------------------------------------------ significance
def significance(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """For every pair of layers or references of configs/report.yaml: per forward fold the two ROC-AUCs on the rows both scored, their difference and the DeLong p-value; over
    the folds, the mean gain with its bootstrap interval and the number of folds where the first is ahead."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    built = 0
    for pair in ctx.cfg["pairs"]:
        ga, gb = ctx.group(pair["a"]), ctx.group(pair["b"])
        head = {"comparison": pair["label"], "a": ga.label, "b": gb.label}
        if not (ga.has_rows and gb.has_rows):
            t.add(**head, fold=f"{NA}: {ga.missing if not ga.has_rows else gb.missing}")
            continue
        res = IV.paired(IV.fold_scores(ctx, ga), IV.fold_scores(ctx, gb))
        if not res["folds"]:
            t.add(**head, fold=f"{NA}: no forward fold has saved predictions of both with cases and non-cases")
            continue
        for p in res["folds"]:
            t.add(**head, fold=p["fold"],
                  rows=cell(p["rows"], p["cites"], "rows both layers scored in this fold"), cases=cell(p["cases"], p["cites"], "cases among those rows"),
                  auc_a=cell(p["auc_a"], p["cites"], "ROC-AUC of the first on the shared rows of this fold"), auc_b=cell(p["auc_b"], p["cites"], "ROC-AUC of the second on the shared rows"),
                  difference=cell(p["diff"], p["cites"], "first minus second"), p_value=cell(p["p_value"], p["cites"], "two-sided DeLong test that the two ROC-AUCs are equal"))
        o = res["overall"]
        t.add(**head, fold="all folds", folds=cell(o["folds"], o["cites"], "forward folds compared"),
              mean_gain=cell(o["mean_gain"], o["cites"], "mean over folds of the ROC-AUC of the first minus the second"),
              ci_low=cell(o["ci_low"], o["cites"], "95 percent bootstrap interval of the mean gain: lower end"), ci_high=cell(o["ci_high"], o["cites"], "95 percent bootstrap interval of the mean gain: upper end"),
              better_folds=cell(o["better_folds"], o["cites"], "folds where the first is ahead of the second"))
        built += 1
    if built == 0:
        raise NotBuilt("no pair of layers has saved predictions of both at this scale")
    return t


# ------------------------------------------------------------------------------------------------ data problems
def data_problems(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    """What the log-data checks flagged (rows flagged, the largest gap against the limit) and the rows the accidental probe left, counted by status; each from a CSV of results/eda."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for chk in spec["checks"]:
        rel, df = chk["file"], ctx.src.csv_file(chk["file"])
        if df is None:
            t.add(check=chk["label"], measure=NA, file=rel, detail=f"{NA}: the file is not in results/")
            continue
        total = FL.csv_cell(df, rel, "csv_count", "", f"rows of {rel}")
        if chk.get("gap"):
            flagged = FL.csv_cell(df, rel, "csv_true", chk["flag"], f"rows of {rel} where {chk['flag']} is true")
            limit = FL.csv_cell(df, rel, "csv_max", chk["limit"], f"{chk['limit']} in {rel}")
            for col in chk["gap"]:
                t.add(check=chk["label"], measure=col, file=rel, rows=_or_na(total), flagged=_or_na(flagged),
                      largest_gap=_or_na(FL.csv_cell(df, rel, "csv_max_abs", col, f"largest absolute value of {col} in {rel}")), limit=_or_na(limit))
        elif chk.get("count_by"):
            col = chk["count_by"]
            for value in sorted(df[col].astype(str).unique()):
                t.add(check=chk["label"], measure=f"{col} {value}", file=rel, rows=_or_na(FL.csv_cell(df, rel, "csv_count", f"{col}={value}", f"rows of {rel} with {col} {value}")))
        else:
            t.add(check=chk["label"], measure="all rows", file=rel, rows=_or_na(total))
    if all(str(r.get("measure")) == NA for r in t.rows):
        raise NotBuilt("none of the check files of results/eda exists")
    return t
