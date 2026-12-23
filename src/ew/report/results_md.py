"""docs/RESULTS.md, generated from the saved report files and nothing else (gate G7): the scope text of configs/report.yaml, the list of items from the manifest, and each built
table as the Markdown of its saved CSV (cut after `max_rows_in_results_md` rows; the whole table stays in reports/tables/), each built figure as its PNG with links to its data
CSV and sidecar, and each item that could not be built with its reason. The text around the tables holds no number: every number is in a table, and every number of a table
has its rows in the sidecar. A smoke or dev report goes to docs/_<scale>/RESULTS.md on a temporary root. Paths come from ew.core.paths.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from ew.core import paths
from ew.report import manifest as MF
from ew.report import write as W
from ew.report.table import render_markdown


def _link(target: Path, doc: Path) -> str:
    return os.path.relpath(target, doc.parent).replace(os.sep, "/")


def _item_lines(item: pd.Series, spec: Dict[str, Any], scale: str, doc: Path, max_rows: int) -> List[str]:
    base = paths.get_report_dir(scale)
    head = f"`{item['id']}`" + (f", thesis item {item['thesis']}" if item["thesis"] else "")
    out = [f"## {item['title']}", "", head, ""]
    note = str(item["note"]).strip() or str(spec.get("note", "")).strip()
    if note:
        out += [" ".join(note.split()), ""]
    if item["status"] != MF.BUILT:
        return out + [f"Not built: {item['reason']}", ""]
    data, keys, image = base / item["data_file"], base / item["keys_file"], (base / item["image_file"]) if item["image_file"] else None
    if image is not None:
        out += [f"![{item['title']}]({_link(image, doc)})", ""]
    else:
        df = pd.read_csv(data, dtype=str, keep_default_na=False)
        out += render_markdown(df, max_rows) + [""]
        if len(df) > max_rows:
            out += ["The table is cut here; the whole table is in the data file.", ""]
    out += [f"Data: [{item['data_file']}]({_link(data, doc)}). Rows behind every number: [{item['keys_file']}]({_link(keys, doc)}).", ""]
    return out


def render(scale: str, cfg: Dict[str, Any], manifest: pd.DataFrame) -> str:
    """The text of RESULTS.md for the manifest of a scale."""
    doc = paths.get_results_doc_path(scale)
    rep = cfg["report"]
    specs = {("table", e["id"]): e for e in cfg["tables"]}
    specs.update({("figure", e["id"]): e for e in cfg["figures"]})
    out = ["# Results", "", " ".join(str(rep["results_md_scope"]).split()), "", f"Scale of this report: {scale}.", ""]
    scale_note = " ".join(str(rep.get("scale_notes", {}).get(scale, "")).split())
    out += ([scale_note, ""] if scale_note else []) + ["## Items", ""]
    index = manifest[["kind", "id", "thesis", "status", "rows", "numeric_cells", "cited_rows"]]
    out += render_markdown(index) + [""]
    for _, item in manifest.iterrows():
        out += _item_lines(item, specs.get((item["kind"], item["id"]), {}), scale, doc, int(rep["max_rows_in_results_md"]))
    return "\n".join(out).rstrip() + "\n"


def write(scale: str, cfg: Dict[str, Any], manifest: pd.DataFrame) -> bool:
    """Write docs/RESULTS.md (only when its content changed); returns True when it was written."""
    return W.write_if_changed(paths.get_results_doc_path(scale), render(scale, cfg, manifest))
