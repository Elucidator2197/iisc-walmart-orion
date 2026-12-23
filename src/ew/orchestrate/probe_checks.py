"""Checks of the stored rows after the accidental probe (AG8 decision 2, a to d). Read-only: it opens the row parts, the prediction files and the detector score
files, and writes only CSV tables (the counts behind docs/build_log/AG8.md) into the folder it is given.

  a. No stored row, prediction file or score file belongs to a locked-test fold (W40, W41) or a live-check fold (W42, W43): no row has such a fold, and no date column
     (`ref_day`, `opened_at`) of any prediction or score file reaches the Monday of the first locked week. The freeze marker does not exist.
  b. Every stored row carries a code hash, a config hash and a frame hash (the selector's rejection of rows whose hashes differ from the current ones is checked by the
     unit test tests/unit/test_row_hashes.py and by ew.contest.current).
  d. The failed rows of the probe are listed with their error message (the fusion rows: no detector score files existed).
(c, that a failed or skipped row never counts and a later successful run of the same job does, is a rule of the selector: tests/unit/test_row_hashes.py.)
Settings: the locked and live weeks come from configs/frame.yaml (folds); the ordering of contests from configs/project.yaml.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import pyarrow.parquet as pq

from ew.cases import folds as FO
from ew.contest.store import read_rows
from ew.core import paths
from ew.orchestrate import probe_audit

HASH_COLUMNS = ("code_hash", "config_hash", "frame_hash")
DATE_COLUMNS = ("ref_day", "opened_at")


def lock_boundary() -> pd.Timestamp:
    """The first day that belongs to a locked or live week: the Monday of the first locked week (W40)."""
    return FO.monday_of(FO.locked_weeks()[0])


def _dates(files: List[Path], column: str) -> pd.Series:
    """All values of a date column in the given parquet files (files without the column are skipped), as timestamps."""
    out = []
    for f in files:
        if column in pq.read_schema(f).names:
            out.append(pd.to_datetime(pq.read_table(f, columns=[column]).to_pandas()[column], errors="coerce"))
    return pd.concat(out, ignore_index=True) if out else pd.Series([], dtype="datetime64[ns]")


def check_rows_folds(contests: List[str]) -> pd.DataFrame:
    """One line per contest: the distinct folds of its stored rows and how many belong to a locked or live week."""
    locked = set(FO.locked_weeks())
    lines = []
    for c in contests:
        rows = read_rows(c)
        folds = sorted(set(rows["fold"].astype(str))) if len(rows) else []
        lines.append({"check": "stored rows: fold", "group": c, "files_or_rows": int(len(rows)), "min_date": "", "max_date": "",
                      "in_locked_or_live": int(rows["fold"].astype(str).isin(locked).sum()) if len(rows) else 0, "detail": " ".join(folds)})
    return pd.DataFrame(lines)


def check_date_files(group: str, files: List[Path], columns=DATE_COLUMNS) -> List[Dict[str, Any]]:
    """For a set of parquet files: for every date column the number of values on or after the lock boundary and the date range."""
    boundary = lock_boundary()
    lines = []
    for col in columns:
        d = _dates(files, col).dropna()
        if d.empty and not any(col in pq.read_schema(f).names for f in files):
            continue
        lines.append({"check": f"files: {col}", "group": group, "files_or_rows": len(files),
                      "min_date": str(d.min().date()) if len(d) else "", "max_date": str(d.max().date()) if len(d) else "",
                      "in_locked_or_live": int((d >= boundary).sum()), "detail": f"{len(d)} dated values; boundary {boundary.date()}"})
    return lines


def check_files(contests: List[str]) -> pd.DataFrame:
    """Prediction files of every contest, other parquet files under the contests (the graph files), and the detector score files."""
    lines: List[Dict[str, Any]] = []
    for c in contests:
        base = paths.get_results_dir(c)
        preds = sorted((base / "predictions").glob("*.parquet")) if (base / "predictions").is_dir() else []
        if preds:
            lines += check_date_files(f"{c}: predictions", preds)
        others = [p for p in sorted(base.rglob("*.parquet")) if p.name != "rows.parquet" and "predictions" not in p.parts]
        if others:
            lines += check_date_files(f"{c}: other parquet files", others)
    scores_dir = paths.get_features_dir() / "detector_scores"            # both the full-scale folder and its _smoke folder
    scores = sorted(scores_dir.rglob("*.parquet")) if scores_dir.is_dir() else []
    if scores:
        lines += check_date_files("detector score files", scores)
        folds = sorted({p.stem for p in scores})
        lines.append({"check": "files: fold in the file name", "group": "detector score files", "files_or_rows": len(scores), "min_date": "", "max_date": "",
                      "in_locked_or_live": int(sum(p.stem in set(FO.locked_weeks()) for p in scores)), "detail": " ".join(folds)})
    features = [p for p in sorted(paths.get_features_dir().rglob("*.parquet")) if scores_dir not in p.parents] if paths.get_features_dir().is_dir() else []
    if features:
        lines += check_date_files("other feature files (log events, availability flags, add-on caches)", features)
    repro = sorted((paths.get_cases_dir() / "g3_reproduction").rglob("*.parquet")) if (paths.get_cases_dir() / "g3_reproduction").is_dir() else []
    if repro:
        lines += check_date_files("data/cases/g3_reproduction (gate G3 predictions)", repro)
    return pd.DataFrame(lines)


def check_hash_columns(contests: List[str]) -> pd.DataFrame:
    """One line per contest: rows, and how many rows lack (empty value) the code, config or frame hash."""
    lines = []
    for c in contests:
        rows = read_rows(c)
        line = {"contest": c, "rows": int(len(rows))}
        for h in HASH_COLUMNS:
            line[f"missing_{h}"] = int((rows[h].isna() | (rows[h].astype(str).str.strip() == "")).sum()) if len(rows) else 0
        lines.append(line)
    return pd.DataFrame(lines)


def failed_probe_rows() -> pd.DataFrame:
    """The failed rows of the probe with their error message (the last line of the traceback; the whole traceback stays in the stored row)."""
    t = probe_audit.probe_rows()
    return t[t["status"] == "failed"][["contest", "scale", "fold", "candidate", "run_id", "key", "reason"]].reset_index(drop=True)


def run(out_dir: Path) -> Dict[str, Any]:
    """Run checks a, b and d; save the tables as CSV in out_dir; return the verdicts and the counts for the build log."""
    out_dir.mkdir(parents=True, exist_ok=True)
    contests = probe_audit.stored_contests()
    rows_folds, files, hashes, failed = check_rows_folds(contests), check_files(contests), check_hash_columns(contests), failed_probe_rows()
    locked = pd.concat([rows_folds, files], ignore_index=True)
    locked.to_csv(out_dir / "locked_weeks_check.csv", index=False)
    hashes.to_csv(out_dir / "hash_columns_check.csv", index=False)
    failed.to_csv(out_dir / "probe_failed_rows.csv", index=False)
    audit = probe_audit.probe_rows()
    audit_summary = probe_audit.summary(audit)
    audit_summary.to_csv(out_dir / "probe_rows_summary.csv", index=False)
    missing = int(hashes[[f"missing_{h}" for h in HASH_COLUMNS]].to_numpy().sum())
    fusion_failed = failed[failed["contest"] == "fusion"]
    return {
        "a_no_locked_or_live": bool(int(locked["in_locked_or_live"].sum()) == 0 and not paths.get_freeze_marker().is_file()),
        "a_locked_values": int(locked["in_locked_or_live"].sum()), "freeze_marker_exists": bool(paths.get_freeze_marker().is_file()),
        "b_every_row_has_hashes": missing == 0, "b_missing_hash_values": missing, "rows_total": int(hashes["rows"].sum()),
        "d_failed_probe_rows": int(len(failed)), "d_failed_fusion_rows": int(len(fusion_failed)),
        "d_fusion_error_messages": sorted(set(fusion_failed["reason"])),
        "probe_rows": int(len(audit)), "locked": locked, "hashes": hashes, "failed": failed, "audit_summary": audit_summary,
    }


def main() -> int:
    """`python -m ew.orchestrate.probe_checks`: write the counts into docs/build_log/AG8_counts/ and print the verdicts."""
    rec = run(paths.get_ag8_counts_dir())
    for k in ("probe_rows", "rows_total", "a_no_locked_or_live", "a_locked_values", "freeze_marker_exists", "b_every_row_has_hashes", "b_missing_hash_values",
              "d_failed_probe_rows", "d_failed_fusion_rows", "d_fusion_error_messages"):
        print(f"{k}: {rec[k]}")
    return 0 if rec["a_no_locked_or_live"] and rec["b_every_row_has_hashes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
