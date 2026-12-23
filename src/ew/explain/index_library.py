"""Which library runs the HNSW index study (AG8 decision 5).

The order is in configs/contests/vectordb.yaml `vector.index_libraries`: hnswlib first, faiss-cpu second. The study uses the first library in that list that is
installed and has a study branch written (`study_coded`). If none qualifies the index study is "not measured" and says why. Nothing is installed here (rule 4).
`check` looks at the environment only (importlib; no import of the library); `write_check` saves the result as results/vectordb/tables/index_library.csv (one line per
library: installed, version, coded, used, why), so the vector-database table of the report and its note come from a saved file.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import time
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths

COLUMNS = ["library", "module", "installed", "version", "study_coded", "used", "why", "checked"]


def _version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except Exception:
        return ""


def check(cfg: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """One record per library of `vector.index_libraries`, in order; exactly one has used=True when the study can run, none otherwise."""
    cfg = cfg or config.load_contest_config("vectordb")
    libs = cfg["vector"]["index_libraries"]
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    out: List[Dict[str, Any]] = []
    chosen = False
    for lib in libs:
        installed = importlib.util.find_spec(lib["module"]) is not None
        coded = bool(lib.get("study_coded"))
        used = installed and coded and not chosen
        if used:
            why, chosen = "first library of the list that is installed and has a study branch", True
        elif not installed:
            why = "not installed"
        elif not coded:
            why = "installed, but the study has no branch for it"
        else:
            why = "an earlier library of the list is used"
        out.append({"library": lib["name"], "module": lib["module"], "installed": installed, "version": _version(lib["package"]) if installed else "",
                    "study_coded": coded, "used": used, "why": why, "checked": now})
    return out


def used_library(records: List[Dict[str, Any]]) -> Optional[str]:
    """The name of the library the study uses, or None."""
    return next((r["library"] for r in records if r["used"]), None)


def not_measured_reason(records: List[Dict[str, Any]]) -> str:
    """The sentence stored with the study when no library can run it."""
    names = " nor ".join(r["library"] for r in records)
    detail = "; ".join(f"{r['library']}: {r['why']}" for r in records)
    return f"not measured: neither of the index libraries could run the study ({names}); {detail}. The Qdrant server result is not measured either (OQ-48)"


def write_check(cfg: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Save the check as results/vectordb/tables/index_library.csv (replaced by the latest check) and return the records."""
    recs = check(cfg)
    p = paths.get_table_path("vectordb", "index_library")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    pd.DataFrame(recs, columns=COLUMNS).to_csv(tmp, index=False)
    tmp.replace(p)
    return recs
