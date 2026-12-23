"""What a builder gets: the sources of the scale, the whole configs/report.yaml, and the groups of rows of the layers and references (worked out once).
A builder is a function `build(ctx, spec) -> Table` (a figure builder returns a `FigureResult`); `spec` is its entry of the `tables` or `figures` list.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ew.core import config
from ew.report import layers as LY
from ew.report.sources import Sources


class Ctx:
    """The sources of one scale, the report settings and the layer groups."""

    def __init__(self, src: Sources, full_cfg: Optional[Dict[str, Any]] = None):
        self.src = src
        self.cfg = full_cfg or config.load_section("report")
        self.rep = self.cfg["report"]
        self.scale = src.scale
        self.decimals = int(self.rep["decimals"])
        self.metric = str(self.rep["metric"])
        self._groups: Optional[List[LY.Group]] = None
        self.memo: Dict[Any, Any] = {}                      # work shared between builders (saved predictions of a group, bootstrap draws)

    def groups(self) -> List[LY.Group]:
        """The layers, then the references."""
        if self._groups is None:
            self._groups = LY.all_groups(self.src, self.cfg, self.metric)
        return self._groups

    def group(self, gid: str) -> LY.Group:
        g = LY.by_id(self.groups(), gid)
        if g is None:
            raise KeyError(f"no layer or reference named {gid!r} in configs/report.yaml")
        return g

    def layer_groups(self) -> List[LY.Group]:
        return [g for g in self.groups() if g.kind == "layer"]
