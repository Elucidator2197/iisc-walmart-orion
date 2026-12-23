"""Compare a new frame with the frame the old code built on 25 Oct (read only, in _archive/).

Reports, without hiding anything: rows only in one frame, label and weight differences, purge-flag differences,
and the largest difference of the 135 inputs, as one table (frame_comparison.csv) and a JSON record.
The old rows are cut with the same coverage rule (at least `min_days` days in the feature window) before comparing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.core import config, paths

_FRAME = config.load_section("frame")


def load_old_frame(min_days: int = int(_FRAME["r1"]["min_days"])) -> pd.DataFrame:
    """The old R1 rows with their 135 inputs, after the coverage rule, with the new column names."""
    d = paths.get_root() / _FRAME["old_frame"]["dir"]
    rows = pd.read_parquet(d / _FRAME["old_frame"]["rows"])
    x = pd.read_parquet(d / _FRAME["old_frame"]["inputs"])
    x = x.drop_duplicates(["host", "end_day"])
    m = rows.merge(x, on=["host", "end_day"], how="left")
    m = m[m["cov"].fillna(0) >= min_days].reset_index(drop=True)
    return m.rename(columns={"host": "pc_key", "ref_date": "ref_day", "label_hw": "label", "sample_weight": "weight"})


def compare_frames(new: pd.DataFrame, old: pd.DataFrame) -> Dict[str, Any]:
    """Counts of every kind of difference between two frames (keys are pc_key + ref_day)."""
    key = ["pc_key", "ref_day"]
    new = new.assign(ref_day=pd.to_datetime(new["ref_day"]))
    old = old.assign(ref_day=pd.to_datetime(old["ref_day"]))
    m = new.merge(old, on=key, how="outer", suffixes=("_new", "_old"), indicator=True)
    both = m[m["_merge"] == "both"]
    res: Dict[str, Any] = {
        "rows_new": int(len(new)), "rows_old": int(len(old)),
        "keys_only_in_new": int((m["_merge"] == "left_only").sum()),
        "keys_only_in_old": int((m["_merge"] == "right_only").sum()),
        "keys_in_both": int(len(both)),
        "duplicate_keys_new": int(new.duplicated(key).sum()), "duplicate_keys_old": int(old.duplicated(key).sum()),
        "label_differences": int((both["label_new"] != both["label_old"]).sum()),
        "weight_differences_over_1e-9": int((np.abs(both["weight_new"] - both["weight_old"]) > 1e-9).sum()),
        "max_abs_weight_difference": float(np.abs(both["weight_new"] - both["weight_old"]).max()) if len(both) else 0.0,
        "week_differences": int((both["week_new"] != both["week_old"]).sum()),
        "part_differences": int((both["part_new"] != both["part_old"]).sum()),
        "cases_new": int(new["label"].sum()), "cases_old": int(old["label"].sum()),
    }
    for c in [c for c in new.columns if c.startswith("purge_")]:
        if f"{c}_new" in both and f"{c}_old" in both:
            res[f"{c}_differences"] = int((both[f"{c}_new"].astype(bool) != both[f"{c}_old"].astype(bool)).sum())
    diffs = []
    for c in F.FEATURE_COLS:
        a, b = both[f"{c}_new"].to_numpy(float), both[f"{c}_old"].to_numpy(float)
        nan_diff = int((np.isnan(a) != np.isnan(b)).sum())
        ok = ~np.isnan(a) & ~np.isnan(b)
        diffs.append((nan_diff, float(np.abs(a[ok] - b[ok]).max()) if ok.any() else 0.0))
    res["input_nan_pattern_differences"] = int(sum(d[0] for d in diffs))
    res["max_abs_input_difference"] = float(max(d[1] for d in diffs)) if diffs else 0.0
    return res


def save_comparison(res: Dict[str, Any], out_dir: Path, name: str = "R1") -> Path:
    """Write frame_comparison_<name>.csv (one row per measure) and .json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(sorted(res.items()), columns=["measure", "value"]).to_csv(out_dir / f"frame_comparison_{name}.csv", index=False)
    p = out_dir / f"frame_comparison_{name}.json"
    p.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return p
