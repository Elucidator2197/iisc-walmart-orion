"""Figures drawn as matrices and maps (gate G7): the confusion matrices of the ticket-side winners and the schema of the knowledge graph. The confusion counts are summed from the
`confusion_matrix` stored with the counted rows of the winner at one seed; the schema counts are read from graph_counts.json of the knowledge graph run, each with a `file:`
citation. The drawing positions of the graph nodes and the relations are in configs/report.yaml (a drawing layout, not a result).
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.contest import results
from ew.core import paths
from ew.core.hashing import canonical_json
from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report.cell import NotBuilt, cell, is_number_text
from ew.report.context import Ctx
from ew.report.figure import FigureResult, numbers
from ew.report.table import Table

NA = "n/a"


def _label(name: Any) -> str:
    """A class name as table text: a name that reads as a number is written `class <name>` (a table holds no bare number without its rows)."""
    s = str(name)
    return f"class {s}" if is_number_text(s) else s


# ------------------------------------------------------------------------------------------------ confusion
def _sum_matrices(rows: pd.DataFrame) -> Tuple[Dict[Tuple[str, str], int], List[str]]:
    """The confusion counts summed over the rows (true class, predicted class) and the cites of the rows that hold a matrix."""
    totals: Dict[Tuple[str, str], int] = {}
    cites: List[str] = []
    for r in rows.itertuples(index=False):
        classes, mat = r.m.get("classes"), r.m.get("confusion_matrix")
        if not classes or not mat:
            continue
        cites.append(r.cite)
        for i, true_class in enumerate(classes):
            for j, predicted in enumerate(classes):
                key = (_label(true_class), _label(predicted))
                totals[key] = totals.get(key, 0) + int(mat[i][j])
    return totals, cites


def confusion(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """The confusion matrix of the winner of each ticket-side task: tickets of a true class (rows) placed in a predicted class (columns), summed over the forward folds."""
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    seed = int(ctx.rep["curve_seed"])
    for task in spec["tasks"]:
        body = ctx.src.winner(task["contest"])
        chosen = results.chosen_setting(task["contest"], body) if body else None
        counted = ctx.src.counted(task["contest"])
        if chosen is None or counted.empty:
            continue
        rows = AG.first_seed(AG.of_setting(counted, chosen["candidate"], canonical_json(chosen["params"])), seed)
        if rows is None or rows.empty:
            continue
        totals, cites = _sum_matrices(rows)
        if not cites:
            continue
        names = sorted({c for pair in totals for c in pair})
        for true_class in names:
            for predicted in names:
                t.add(task=task["label"], true_class=true_class, predicted_class=predicted,
                      tickets=cell(totals.get((true_class, predicted), 0), cites, "tickets of this true class that the winner placed in this class, summed over the folds"))
    if t.empty():
        raise NotBuilt("neither ticket-side contest has a counted winner with a stored confusion matrix at this scale")

    def draw(df: pd.DataFrame, fig) -> None:
        tasks = list(dict.fromkeys(df["task"]))
        axes = fig.subplots(1, len(tasks), squeeze=False)[0]
        for ax, task in zip(axes, tasks):
            part = df[df["task"] == task]
            names = sorted(set(part["true_class"]) | set(part["predicted_class"]))
            pos = {n: i for i, n in enumerate(names)}
            mat = np.zeros((len(names), len(names)))
            for tc, pc, v in zip(part["true_class"], part["predicted_class"], numbers(part, "tickets")):
                mat[pos[tc], pos[pc]] = 0.0 if np.isnan(v) else v
            ax.imshow(mat, cmap="Blues")
            ax.set_xticks(range(len(names)))
            ax.set_xticklabels(names, rotation=90, fontsize=5)
            ax.set_yticks(range(len(names)))
            ax.set_yticklabels(names, fontsize=5)
            ax.set_xlabel("predicted class")
            ax.set_ylabel("true class")
            ax.set_title(task, fontsize=8)
            if len(names) <= 12:
                for i in range(len(names)):
                    for j in range(len(names)):
                        ax.text(j, i, f"{int(mat[i, j])}", ha="center", va="center", fontsize=6)
    return FigureResult(t, draw)


# ------------------------------------------------------------------------------------------------ knowledge graph schema
def kg_schema(ctx: Ctx, spec: Dict[str, Any]) -> FigureResult:
    """The node and relation types of the knowledge graph with their counts (latest fold of graph_counts.json), drawn at the positions of the spec."""
    kg_dir = paths.get_kg_dir(ctx.scale)
    rel = f"{kg_dir.relative_to(paths.get_results_dir()).as_posix()}/{spec['counts_file']}"
    counts = ctx.src.json_file(rel)
    if not counts:
        raise NotBuilt(f"no {rel} in results/: the knowledge graph contest has not run at this scale")
    fold = sorted(counts)[-1]
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for name in spec["positions"]:
        t.add(kind="node", name=name, source="", target="", fold=fold,
              count=FL.file_cell(counts, rel, f"{fold}.nodes.{name}", f"nodes of type {name} in the graph of fold {fold}") or NA)
    for name, (source, target) in spec["relations"].items():
        t.add(kind="relation", name=name, source=source, target=target, fold=fold,
              count=FL.file_cell(counts, rel, f"{fold}.relations.{name}", f"relations of type {name} in the graph of fold {fold}") or NA)
    positions = spec["positions"]

    def draw(df: pd.DataFrame, fig) -> None:
        ax = fig.subplots(1, 1)
        for r in df[df["kind"] == "relation"].itertuples(index=False):
            a, b = positions[r.source], positions[r.target]
            ax.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "->", "lw": 0.8, "color": "grey"})
            ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, f"{r.name}\n{r.count}", fontsize=6, ha="center", va="center", color="dimgrey")
        for r in df[df["kind"] == "node"].itertuples(index=False):
            x, y = positions[r.name]
            ax.text(x, y, f"{r.name}\n{r.count}", ha="center", va="center", fontsize=7, bbox={"boxstyle": "round", "fc": "white", "ec": "black"})
        ax.set_xlim(-0.15, 1.1)
        ax.set_ylim(-0.1, 1.15)
        ax.axis("off")
    return FigureResult(t, draw)
