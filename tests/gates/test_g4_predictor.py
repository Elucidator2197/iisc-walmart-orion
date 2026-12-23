"""AG4 gate tests on the real data: every family's first setting scores the 1% smoke slice through the engine (one fold), and the
R1 reproduction through the predictor contest (the second and last training run of the prompt).
The reproduction reads the saved run when it belongs to the current frame hash and code; EW_RERUN_G4=1 reruns it (about 7 minutes)."""

from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from ew.cases import provider as P
from ew.contest.grid import expand_grid
from ew.core import config, hashing, paths
from ew.predictor import contests
from ew.predictor import reproduce as R

TARGET = config.load_section("frame")["reproduction"]


def test_every_familys_first_setting_scores_the_smoke_slice_through_the_engine(tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    runner = contests.make_runner("predictor", "smoke_all")
    first, seen = [], set()
    for s in expand_grid(runner.contest_cfg):
        if s.candidate_name not in seen:
            seen.add(s.candidate_name)
            first.append(s)
    assert len(first) == 26                                    # 12 families of the first plan + 14 added in EXTENDED_GRIDS
    stats = runner.run_jobs(first, "smoke", 1)
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == 52 and (rows["status"] == "ok").all()          # AG7: two smoke folds (W38, W39) for the predictor
    assert set(rows["scale"]) == {"smoke"} and set(rows["fold"]) == {"2026-W38", "2026-W39"} and set(rows["frame_hash"]) == {P.FrameProvider().frame_hash("smoke")}
    for r in rows.itertuples():
        assert paths.get_prediction_path("predictor", r.key).is_file()
        assert "roc_auc" in json.loads(r.metrics_json)


def test_a_fold_of_the_smoke_slice_with_a_case_gives_a_finite_auc():
    train, valid = P.FrameProvider().get("smoke", "2026-W39")
    assert valid["label"].sum() >= 1
    cand = contests.FACTORIES["predictor"](config.load_contest_config("predictor"))["random_forest"]
    p = next(s.params for s in expand_grid(config.load_contest_config("predictor")) if s.reference)
    _, m, _ = cand.fit_score(train, valid, p, 0)
    assert np.isfinite(m["roc_auc"])


@pytest.fixture(scope="module")
def reproduction():
    p = R.summary_path()
    rows_p = paths.get_cases_dir() / R.RUN_FOLDER / "predictor" / "rows.parquet"
    fresh = False
    if p.is_file() and rows_p.is_file() and os.environ.get("EW_RERUN_G4") != "1":
        rows = pd.read_parquet(rows_p)
        ok = rows[rows["status"] == "ok"]
        fresh = len(ok) == 4 and set(ok["frame_hash"]) == {P.FrameProvider().frame_hash("full")}
    if not fresh:
        R.run_reference()
    return json.loads(p.read_text())


def test_r1_reproduction_through_the_predictor_contest(reproduction):
    r = reproduction
    assert len(r["folds"]) == 4 and r["failed_jobs"] == 0 and r["settings_run"] == 1
    assert abs(r["mean_roc_auc"] - TARGET["mean_roc_auc"]) <= TARGET["tolerance"], r
    assert r["passed"] is True


def test_reproduction_rows_hold_the_reference_settings_and_zstd_predictions(reproduction):
    root = paths.get_cases_dir() / R.RUN_FOLDER / "predictor"
    ok = pd.read_parquet(root / "rows.parquet")
    ok = ok[ok["status"] == "ok"]
    p = json.loads(ok.iloc[0]["params_json"])
    assert p["setting"]["n_estimators"] == 400 and p["setting"]["profile_codes"] is False and p["resolved"]["base__clf__max_depth"] is None
    assert (ok["seed"] == 0).all() and (ok["scale"] == "full").all() and ok["n_train"].min() > 400000
    for key in ok["key"]:
        f = root / "predictions" / f"{key}.parquet"
        assert f.is_file() and pq.ParquetFile(f).metadata.row_group(0).column(0).compression == "ZSTD"
