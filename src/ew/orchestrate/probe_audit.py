"""Probe-row audit (AG8 decision 1, OQ-57): lists every stored row that the accidental full-data timing probe of AG7 created.

The probe is `ew plan`: its jobs are ordinary stage-0 jobs whose run id is `<contest>_plan_probe_<time>` (ew.orchestrate.plan.PROBE_MODE). The audit reads the stored
rows of every contest under the results root (read-only: it opens nothing but the row parts) and writes one CSV line per probe row: contest, scale, fold, status
(ok, failed, trimmed, skipped), run id, code hash, config hash, frame hash, and beside them the row key, candidate, seed, stage, tier, start and finish time, seconds
and the reason (the last line of the error of a failed row; the reason of a skipped or trimmed one). Nothing is deleted or changed, and an existing audit file is never
overwritten (rule 3). Settings: none (the probe tag lives in ew.orchestrate.plan; the contest order in configs/project.yaml run_order).
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import pandas as pd

from ew.contest.store import read_rows
from ew.core import config, paths
from ew.orchestrate.plan import PROBE_MODE

COLUMNS = ["contest", "scale", "fold", "status", "run_id", "code_hash", "config_hash", "frame_hash",
           "key", "candidate", "seed", "stage", "tier", "started", "finished", "seconds", "reason"]
SCALE_ORDER = {"smoke": 0, "dev": 1, "full": 2}


def stored_contests() -> List[str]:
    """Every contest folder of the results root that has stored rows: the contests of run_order first, then any other folder."""
    base = paths.get_results_dir()
    have = sorted(p.name for p in base.iterdir() if p.is_dir() and (p / "_rows").is_dir()) if base.is_dir() else []
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    return [c for c in order if c in have] + [c for c in have if c not in order]


def is_probe_run(run_id: str) -> bool:
    """True for the run id of a probe job: `<contest>_plan_probe_<time>`."""
    return f"_{PROBE_MODE}_" in str(run_id)


def last_line(text: str) -> str:
    """The reason of a row on one line: the last non-empty line of a traceback (the error message), or the whole reason when it has one line."""
    lines = [x.strip() for x in str(text).strip().splitlines() if x.strip()]
    return lines[-1] if lines else ""


def all_rows(contests: Optional[List[str]] = None) -> pd.DataFrame:
    """Every stored row of the given contests (default: all) with the contest name; reads the row parts only."""
    frames = []
    for c in contests or stored_contests():
        df = read_rows(c)
        if len(df):
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def probe_rows(contests: Optional[List[str]] = None) -> pd.DataFrame:
    """The audit table: one line per stored row of a probe run, sorted by contest (run order), scale, candidate, fold, seed."""
    rows = all_rows(contests)
    if rows.empty:
        return pd.DataFrame(columns=COLUMNS)
    probe = rows[rows["run_id"].map(is_probe_run)].copy()
    probe["reason"] = probe["reason_or_traceback"].map(last_line)
    order = {c: i for i, c in enumerate(stored_contests())}
    probe["_c"] = probe["contest"].map(order)
    probe["_s"] = probe["scale"].map(SCALE_ORDER).fillna(9)
    probe = probe.sort_values(["_c", "_s", "candidate", "fold", "seed", "key"], kind="mergesort")
    return probe[COLUMNS].reset_index(drop=True)


def write_audit(path: Optional[Path] = None, contests: Optional[List[str]] = None) -> Path:
    """Write the audit CSV. Refuses to overwrite an existing file (stored results are never overwritten)."""
    path = Path(path) if path else paths.get_probe_audit_path()
    if path.exists():
        raise FileExistsError(f"{path} already exists and is never overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    table = probe_rows(contests)
    tmp = path.with_name(path.name + ".tmp")
    table.to_csv(tmp, index=False)
    tmp.replace(path)
    return path


def summary(table: pd.DataFrame) -> pd.DataFrame:
    """Rows per contest, scale and status of an audit table (printed by the command and used in the build log)."""
    if table.empty:
        return pd.DataFrame(columns=["contest", "scale", "status", "rows"])
    return table.groupby(["contest", "scale", "status"], sort=False).size().rename("rows").reset_index()


def main() -> int:
    """`python -m ew probe-audit`: write results/eda/probe_rows_audit.csv once and print what it holds."""
    target = paths.get_probe_audit_path()
    if target.exists():
        print(f"{target} already exists: not overwritten")
        return 0
    out = write_audit()
    table = pd.read_csv(out)
    print(f"probe rows: {len(table)} -> {out}")
    print(summary(table).to_string(index=False))
    return 0
