"""Tests of the Issue B package: window summaries equal the project's own, blocks and Saturdays, the grid, ranks and the resampling."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.contest.grid import expand_grid
from ew.core import config
from ew.issue_b import frame as FR
from ew.issue_b import measures as ME
from ew.issue_b.provider import IssueBProvider


def test_the_nine_summaries_equal_the_projects_window_stats():
    rng = np.random.RandomState(1)
    A = rng.randn(5, 43, 3).astype(np.float32) * 4 + 20
    A[rng.rand(5, 43, 3) < 0.3] = np.nan
    A[0, :, 1] = np.nan
    sign = np.array([1.0, -1.0, 1.0])
    S = FR.summaries9(A, sign)
    for i in range(5):
        ref = F.window_stats(np.arange(43), A[i].astype(float), sign).reshape(3, 9)
        assert np.allclose(np.nan_to_num(ref), np.nan_to_num(S[i]), atol=1e-3)


def test_blocks_saturdays_and_the_unseen_test_block():
    assert FR.block_of(22) == "train" and FR.block_of(32) == "validation" and FR.block_of(41) == "test"
    assert FR.ref_day(22).weekday() == 5
    with pytest.raises(PermissionError):
        FR.load_block("test", "core", "raw")


def test_the_grid_has_the_brief_settings():
    cfg = config.load_contest_config("issue_b")
    s = expand_grid(cfg)
    by = {}
    for x in s:
        by[x.candidate_name] = by.get(x.candidate_name, 0) + 1
    assert by == {"logistic_regression": 4 * 8, "random_forest": 2 * 3 * 2 * 8, "xgboost": 2 * 2 * 2 * 8}


def test_latest_saturday_and_ranks():
    d = pd.Series(pd.to_datetime(["2026-08-08", "2026-08-09", "2026-08-14", "2026-08-15"]))
    assert list(ME.saturday_on_or_before(d).dt.strftime("%m-%d")) == ["08-08", "08-08", "08-08", "08-15"]
    S = np.array([[0.1, 0.9, 0.5, 0.2], [0.3, 0.2, 0.1, 0.4]])
    r = ME.rank_from_scores(S, np.array([0, 1]))
    assert r[0].tolist() == [3, 0, 1, 2] and r[1].tolist() == [1, 2, 3, 0]


def test_the_bootstrap_interval_holds_the_rate():
    t = pd.DataFrame({"pc": [f"p{i % 40}" for i in range(200)], "res_hours": np.ones(200)})
    hit = np.arange(200) % 2 == 0
    ci = ME.bootstrap_pcs(t, hit, hit, 200, 7)
    assert ci["top3"][0] <= 0.5 <= ci["top3"][1]


def test_the_provider_gives_a_hash_per_variant_only_once_the_frame_exists():
    p = IssueBProvider()
    with pytest.raises(Exception):
        p.frame_hash("dev", {"input_set": "core", "scaling": "raw"})
