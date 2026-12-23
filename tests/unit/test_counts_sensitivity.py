"""The count-detector sensitivity check (AG7): hand example with rows without counts."""

import json

import numpy as np
import pandas as pd
import pytest

from ew.core import paths
from ew.detectors.log import counts_sensitivity as CS


def rows_and_predictions(monkeypatch_tmp):
    rows = []
    # setting A: scores of 6 rows, 2 without counts (NaN). labels: with counts [1,0,1,0] scores [.9,.1,.8,.3]; without counts [1,0] (a case and a healthy row)
    data = {"A": ([1, 0, 1, 0, 1, 0], [0.9, 0.1, 0.8, 0.3, np.nan, np.nan]), "B": ([1, 0, 1, 0, 1, 0], [0.6, 0.5, 0.4, 0.55, np.nan, np.nan])}
    for name, (y, s) in data.items():
        key = f"k{name}"
        paths.get_prediction_path("log_detectors", key).parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"pc_key": list("abcdef"), "ref_day": "2026-09-01", "label": y, "score": s}).to_parquet(paths.get_prediction_path("log_detectors", key), index=False)
        rows.append({"key": key, "candidate": name, "scale": "full", "status": "ok", "fold": "2026-W36", "seed": 0, "params_json": json.dumps({"setting": {"x": name}})})
    return pd.DataFrame(rows)


def test_auc_on_rows_with_counts_and_on_all_rows_hand_worked():
    rows = rows_and_predictions(None)
    jobs = CS.per_job("log_detectors", rows, "full").set_index("candidate")
    assert jobs.loc["A", "auc_counts_only"] == pytest.approx(1.0)            # [.9,.8] above [.1,.3]
    # all rows: the two rows without counts take a score below every other: case @ lowest, healthy @ lowest -> tied pair counts 0.5
    # positives: .9,.8,low ; negatives: .1,.3,low -> wins: .9>3 negatives, .8>3, low>0 and ties with low: (3+3+0.5)/9
    assert jobs.loc["A", "auc_all_rows"] == pytest.approx(6.5 / 9) and jobs.loc["A", "rows_with_counts"] == 4 and jobs.loc["A", "rows"] == 6


def test_the_check_stops_when_a_score_moves_by_more_than_the_tolerance(tmp_path):
    t, verdict = CS.run("log_detectors", rows_and_predictions(None), "full", 0.006, 0.006, {"A": 1, "B": 2})
    assert verdict["stop"] is True and "move by more than" in verdict["reason"] and paths.get_log_counts_sensitivity_path().is_file()
    assert set(t["candidate"]) == {"A", "B"} and verdict["winner_counts_only"].startswith("A|")
    t2, v2 = CS.run("log_detectors", rows_and_predictions(None), "full", 0.006, 0.9, {"A": 1, "B": 2})
    assert v2["stop"] is False and v2["winner_counts_only"] == v2["winner_all_rows"]
