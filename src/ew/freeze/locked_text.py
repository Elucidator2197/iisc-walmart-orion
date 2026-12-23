"""The generated text of one scored set: results/locked_test/report_<set>.md (PLAN 7.7, AG8).

Every number in it is read from the stored rows of the set (results/locked_test rows, status ok or not) or from the counts CSV saved beside the rows; none is typed.
The text states what the weeks are: the v6 model was scored on them once on 23 Oct 2026 (configs/freeze.yaml, locked.statement), so they are not untouched, and nothing in the
project was chosen on them. A row that is skipped or failed is listed with its reason. The file is written once and never replaced.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew.core import paths
from ew.freeze import locked_rows, manifest


def fmt(v: Any, digits: int = 4) -> str:
    """A number as text; a missing value is n/a."""
    if v is None or (isinstance(v, float) and v != v):
        return "n/a"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def _table(header: List[str], body: List[List[str]]) -> List[str]:
    return ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"] + ["| " + " | ".join(r) + " |" for r in body]


def lines(which: str, scale: str, lcfg: Dict[str, Any], rows: pd.DataFrame, counts: pd.DataFrame, frame_hash: str) -> List[str]:
    """The text of one set as lines of Markdown."""
    spec = lcfg[which]
    mine = rows[rows["fold"] == locked_rows.fold_label(spec)].copy()
    out = [f"# {spec['label'].capitalize()}: {', '.join(spec['weeks'])} (scale {scale})", "", " ".join(str(lcfg["statement"]).split()), "",
           f"Days {spec['first_day']} to {spec['last_day']}. Rows hash {frame_hash[:16]}. Each model was scored once on this set; the numbers below are read from the stored rows.", ""]
    head = ["model", "status", "rows scored", "cases", "ROC-AUC", "PR-AUC", "Recall@50", "Precision@50", "ROC-AUC seen", "ROC-AUC unseen", "Brier (calibrated)"]
    body: List[List[str]] = []
    notes: List[str] = []
    for r in mine.sort_values("candidate").itertuples():
        m = json.loads(r.metrics_json)
        if r.status != "ok":
            body.append([r.candidate, r.status] + ["n/a"] * (len(head) - 2))
            notes.append(f"- {r.candidate}: {r.status}: {str(r.reason_or_traceback).strip().splitlines()[-1] if str(r.reason_or_traceback).strip() else ''}")
            continue
        body.append([r.candidate, "ok", fmt(m.get("rows_scored")), fmt(int(r.n_valid_cases)), fmt(m.get("roc_auc")), fmt(m.get("pr_auc")), fmt(m.get("recall_at_50")),
                     fmt(m.get("precision_at_50")), fmt((m.get("seen") or {}).get("roc_auc")), fmt((m.get("unseen") or {}).get("roc_auc")),
                     fmt((m.get("calibrated") or {}).get("brier"))])
    out += _table(head, body) + [""] + notes + ([""] if notes else [])
    wk_head = ["model", "week", "rows", "cases", "ROC-AUC", "PR-AUC", "Recall@50", "Precision@50"]
    wk_body: List[List[str]] = []
    for r in mine[mine["status"] == "ok"].sort_values("candidate").itertuples():
        for wk, m in (json.loads(r.metrics_json).get("per_week") or {}).items():
            wk_body.append([r.candidate, wk, fmt(m.get("rows")), fmt(m.get("cases")), fmt(m.get("roc_auc")), fmt(m.get("pr_auc")), fmt(m.get("recall_at_50")),
                            fmt(m.get("precision_at_50"))])
    if wk_body:
        out += ["## By week", ""] + _table(wk_head, wk_body) + [""]
    if len(counts):
        out += ["## Counts behind the rows", ""] + _table(["scope", "item", "value"], [[str(a), str(b), fmt(c)] for a, b, c in counts[["scope", "item", "value"]].itertuples(index=False)]) + [""]
    return out


def write(which: str, scale: str, lcfg: Dict[str, Any], rows: pd.DataFrame, counts: pd.DataFrame, frame_hash: str):
    """results/locked_test/report_<set>.md (written once)."""
    target = paths.get_locked_file(f"report_{which}.md", scale)
    manifest.atomic_write_new(target, ("\n".join(lines(which, scale, lcfg, rows, counts, frame_hash)) + "\n").encode("utf-8"))
    return target
