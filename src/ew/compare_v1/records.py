"""The ALGORITHMS record of compare_v1: for every algorithm of every part the searched range, the settings drawn, the chosen setting (training weeks only), every parameter of the chosen fit, the seed and the fit time.
Written to docs/build_log/ALGORITHMS.csv (rows 'compare_v1 ...', the earlier rows kept) and docs/build_log/ALGORITHMS.md (a section) and reports/compare_v1/algorithms_record.csv."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.compare_v1 import clf as CL
from ew.compare_v1 import det as DT_
from ew.compare_v1 import final as FN
from ew.compare_v1 import kg as K
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.core import paths

MARK = "<!-- compare_v1 -->"


def lib(part: str, plug: str) -> str:
    try:
        v = algos.library_versions(part, plug)
        return ", ".join(f"{k} {x}" for k, x in v.items())
    except Exception:
        return ""


def rows() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []

    def add(part, algo, plug_part, plug, param, value, source):
        out.append({"part": part, "algorithm": algo, "library": algos.spec(plug_part, plug).get("library", "") if plug else "", "library_version": lib(plug_part, plug) if plug else "", "parameter": param,
                    "value": json.dumps(value, default=str), "source": source, "seed": S.SEED, "experiment_example": "compare_v1"})
    # classifiers
    for arch in CL.ARCHS:
        for a in CL.ORDER:
            if a == "SEQ" and arch == "mixed":
                continue
            plug = CL.PLUG.get(a, "tcn_seq2")
            part = f"classifier, {arch} (compare_v1)"
            add(part, CL.NAMES[a], "classifier", plug, "searched range", CL.GRIDS[a], "compare_v1 brief")
            add(part, CL.NAMES[a], "classifier", plug, "settings drawn (8 of the grid, seed 0)", CL.settings_of(a), "random search")
            ch = FN.chosen_classifier(arch, a)
            if ch is None:
                continue
            add(part, CL.NAMES[a], "classifier", plug, "chosen setting (training weeks)", ch["setting"], "5-fold-by-week cross-validation, tickets named in the top 3")
            add(part, CL.NAMES[a], "classifier", plug, "cross-validation top-3 tickets of the chosen setting", ch["cv"]["cv_top3_tickets"], "training weeks")
            for k, v in (ch.get("resolved_issue_0") or {}).items():
                add(part, CL.NAMES[a], "classifier", plug, f"resolved parameter {k} (issue 0)", v, "fitted object")
            add(part, CL.NAMES[a], "classifier", plug, "fit seconds, 8 final models", ch["fit_seconds_final_models"], "measured")
    # detectors
    for a in DT_.ORDER:
        store = SR.Store("det", a)
        if not list(store.dir.glob("*.json")):
            continue
        plug = DT_.PLUG[a]
        part = "detector (compare_v1)"
        add(part, DT_.NAMES[a], "detector", plug, "searched range", DT_.GRIDS[a], "compare_v1 brief")
        add(part, DT_.NAMES[a], "detector", plug, "settings drawn", DT_.settings_of(a), "random search")
        ch = DT_.chosen(a)
        add(part, DT_.NAMES[a], "detector", plug, "chosen setting (most stable ranking across the 5 folds)", ch["setting"], "mean Spearman")
        add(part, DT_.NAMES[a], "detector", plug, "stability of the chosen setting", ch["stability_spearman"], "training weeks")
        add(part, DT_.NAMES[a], "detector", plug, "fit and scoring seconds (12 families, all frame rows)", ch["detector_fit_and_score_seconds"], "measured")
    # knowledge graph
    plugk = {"B1": "popularity", "B2": "popularity_model", "B3": "own_last_lookback", "PR": "pagerank_design", "LTR": "lambdarank"}
    for m in K.ORDER:
        part = "knowledge graph (compare_v1)"
        add(part, K.NAMES[m], "kg", plugk[m], "searched range", K.GRIDS[m], "compare_v1 brief")
        add(part, K.NAMES[m], "kg", plugk[m], "settings drawn", K.settings_of(m), "random search")
        for kind in K.KINDS:
            try:
                ch = K.chosen(m, kind)
            except Exception:
                continue
            add(part, K.NAMES[m], "kg", plugk[m], f"chosen setting, target {kind}", ch["setting"], "training weeks: tickets with the label in the top 3")
            add(part, K.NAMES[m], "kg", plugk[m], f"seconds to score the queries, target {kind}", ch["seconds"], "measured")
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    r = pd.DataFrame(rows())
    r.to_csv(S.report_dir() / "algorithms_record.csv", index=False)
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("compare_v1")]
    pd.concat([old, r], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by compare_v1 (31 Oct 2026): the algorithms of every part, searched with the same budget

The full record (searched ranges, the settings drawn, the chosen settings, every parameter of the chosen fits, seed, fit time) is in `ALGORITHMS.csv` (parts "... (compare_v1)") and, with the tables, in
`COMPARE_V1.md`. Search: 8 settings per algorithm from its grid (the brief's 16, cut to 8 for every algorithm alike), the same random permutation seed 0; chosen by 5-fold-by-week cross-validation on W22-W31 only.
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")
