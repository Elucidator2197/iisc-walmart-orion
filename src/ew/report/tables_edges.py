"""Table `edge_winners` (EXTENDED_GRIDS): for every contest with a winner file and every numeric parameter of the winning setting, where the winning value sits among the values
that were tried. A winner at the smallest or the largest value tried (`lower edge`, `upper edge`) says the grid may stop too early, so a further extension can be run; a winner
at the edge of the whole grid of the YAML is marked as well. The winning value is a Cell citing the winner file; the smallest and largest value tried are Cells citing the counted rows; the position in the grid is text (the grid is a YAML file, not a result).
Settings: the `edge_winners` entry of configs/report.yaml; the grid is ew.contest.grid.expand_grid of configs/contests/<contest>.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ew.contest import results
from ew.contest.grid import expand_grid
from ew.core import config
from ew.report import cell as C
from ew.report import files as FL
from ew.report.cell import NotBuilt
from ew.report.context import Ctx
from ew.report.table import Table

POINTER = {"selector": "setting.params", "detector": "winner.setting", "fusion": "best_fusion_all_rows.setting", "a_plus_b": "part2.winner.setting"}


def _numeric(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def position(value: Any, values: List[Any]) -> str:
    """'lower edge', 'upper edge', 'interior' or 'single value' for a winning value among the values tried."""
    vs = sorted(set(values))
    if len(vs) < 2:
        return "single value"
    if value == vs[0]:
        return "lower edge"
    if value == vs[-1]:
        return "upper edge"
    return "interior"


def edge_winners(ctx: Ctx, spec: Dict[str, Any]) -> Table:
    t = Table(spec["id"], spec["title"], spec.get("note", ""))
    for entry in config.load_project_config()["run_order"]:
        contest = entry["contest"]
        body = ctx.src.winner(contest)
        chosen = results.chosen_setting(contest, body) if body else None
        if chosen is None:
            continue
        rows = ctx.src.counted(contest)
        mine = rows[rows["candidate"] == chosen["candidate"]] if len(rows) else rows
        grid = [s.params for s in expand_grid(config.load_contest_config(contest)) if s.candidate_name == chosen["candidate"]]
        rel = ctx.src.winner_file(contest)
        for name, value in chosen["params"].items():
            if not _numeric(value):
                continue
            has = [i for i, r in enumerate(mine["setting"]) if name in r and _numeric(r[name])] if len(mine) else []
            sub = mine.iloc[has] if has else mine.iloc[0:0]
            tried = [r[name] for r in sub["setting"]]
            grid_vals = [g[name] for g in grid if name in g and _numeric(g[name])]
            cell = FL.file_cell(body, rel, f"{POINTER[chosen['shape']]}.{name}", f"{name} of the winning setting of {contest}, in its winner file")
            if cell is None:
                continue
            where = position(value, tried) if tried else "no counted row"
            grid_where = position(value, grid_vals) if grid_vals else "not in the grid"
            cites = list(sub["cite"])
            low = [c for c, v in zip(cites, tried) if v == min(tried)] if tried else []
            high = [c for c, v in zip(cites, tried) if v == max(tried)] if tried else []
            t.add(contest=contest, candidate=chosen["candidate"], parameter=name, winner=cell,
                  tried_min=C.cell(min(tried), low, f"smallest value of {name} among the counted rows of {chosen['candidate']}", "min", f"setting.{name}") if tried else "-",
                  tried_max=C.cell(max(tried), high, f"largest value of {name} among the counted rows of {chosen['candidate']}", "max", f"setting.{name}") if tried else "-",
                  values_tried=C.cell(len(set(tried)), cites, f"number of distinct values of {name} among the counted rows of {chosen['candidate']}") if tried else "-",
                  position=where, grid_position=grid_where,
                  extend="yes" if where in ("lower edge", "upper edge") or grid_where in ("lower edge", "upper edge") else "")
    if t.empty():
        raise NotBuilt("no contest has a winner file that names a setting with a numeric parameter at this scale")
    return t
