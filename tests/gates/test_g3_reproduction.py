"""Gate G3 (reproduction): the reference forest on frame R1 gives a mean ROC-AUC of 0.7832 within 0.006 over the four
forward folds (the folds were 0.7736, 0.7670, 0.7961, 0.7960). It is the one training run AG3 allows (about 7 minutes).
The run goes through the contest engine (ew.cases.reproduce.run_g3), so every fold has a full result row and zstd
predictions under data/cases/g3_reproduction/. This test reads the saved run when it belongs to the current frame hash
and runs it once otherwise (or with EW_RERUN_G3=1). Nothing is tuned to make it pass."""

from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from ew.cases import provider as P
from ew.cases import reproduce as R
from ew.core import config, paths

TARGET = config.load_section("frame")["reproduction"]


@pytest.fixture(scope="module")
def run():
    p = R.summary_path()
    rows_p = paths.get_cases_dir() / R.CONTEST / R.CONTEST / "rows.parquet"
    current = P.FrameProvider().frame_hash("full")
    fresh = False
    if p.is_file() and rows_p.is_file() and os.environ.get("EW_RERUN_G3") != "1":
        rows = pd.read_parquet(rows_p)
        fresh = set(rows["frame_hash"]) == {current} and (rows["status"] == "ok").sum() == 4
    if not fresh:
        R.run_g3()
    return json.loads(p.read_text())


def test_g3_mean_roc_auc_is_the_reference_within_tolerance(run):
    assert len(run["folds"]) == 4 and run["failed_jobs"] == 0
    assert abs(run["mean_roc_auc"] - TARGET["mean_roc_auc"]) <= TARGET["tolerance"], run
    assert run["passed"] is True


def test_g3_fold_values_are_close_to_the_reference_folds(run):
    got = [run["folds"][k] for k in sorted(run["folds"])]
    assert np.allclose(got, TARGET["folds"], atol=2 * TARGET["tolerance"]), (got, TARGET["folds"])


def test_g3_every_fold_has_a_full_result_row_and_compressed_predictions(run):
    root = paths.get_cases_dir() / R.CONTEST / R.CONTEST
    rows = pd.read_parquet(root / "rows.parquet")
    ok = rows[rows["status"] == "ok"]
    assert len(ok) == 4 and set(ok["scale"]) == {"full"} and set(ok["frame_hash"]) == {P.FrameProvider().frame_hash("full")}
    p = json.loads(ok.iloc[0]["params_json"])
    assert p["setting"]["n_estimators"] == 400 and p["resolved"]["base__clf__min_samples_leaf"] == 5
    assert p["resolved"]["base__clf__max_depth"] is None and p["resolved"]["base__clf__max_features"] == "sqrt"
    assert p["resolved"]["base__clf__class_weight"] == "balanced" and p["resolved"]["base__clf__bootstrap"] is True
    m = json.loads(ok.iloc[0]["metrics_json"])
    assert {"roc_auc", "pr_auc", "p_at_50", "p_at_100", "threshold", "confusion_matrix"} <= set(m)
    assert (ok["seed"] == 0).all() and ok["n_train"].min() > 400000
    for key in ok["key"]:
        f = root / "predictions" / f"{key}.parquet"
        assert f.is_file() and pq.ParquetFile(f).metadata.row_group(0).column(0).compression == "ZSTD"
