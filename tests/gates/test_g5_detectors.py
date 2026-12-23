"""AG5 gate tests on the real data (AG6: the served log contest has the 5 count-based candidates; Markov and LSTM moved to the blocked seq_detectors contest): every detector candidate scores the 1% smoke slice through the engine (one fold, first Tier 1 setting).
The Drain template events of the smoke slice are cached under data/features/log_events/smoke/ (built once from the raw event text)."""

from __future__ import annotations

import json

import pytest

from ew.cases import provider as P
from ew.contest.grid import expand_grid
from ew.core import paths
from ew.predictor import contests


def first_settings(runner):
    first, seen = [], set()
    for s in expand_grid(runner.contest_cfg):
        if s.candidate_name in seen:
            continue
        seen.add(s.candidate_name)
        t1 = [x for x in expand_grid(runner.contest_cfg) if x.candidate_name == s.candidate_name and x.tier == 1]
        first.append(t1[0] if t1 else s)
    return first


@pytest.mark.parametrize("contest,n", [("metric_detectors", 16), ("log_detectors", 11)])               # 9 + 7 and 5 + 6 candidates since EXTENDED_GRIDS
def test_every_detector_scores_the_smoke_slice_through_the_engine(contest, n, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    runner = contests.make_runner(contest, "smoke_all")
    first = first_settings(runner)
    assert len(first) == n
    stats = runner.run_jobs(first, "smoke", 1)
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == n and (rows["status"] == "ok").all()
    assert set(rows["scale"]) == {"smoke"} and set(rows["fold"]) == {"2026-W39"} and set(rows["frame_hash"]) == {contests.PROVIDERS.get(contest, P.FrameProvider)().frame_hash("smoke")}
    for r in rows.itertuples():
        assert paths.get_prediction_path(contest, r.key).is_file()
        m = json.loads(r.metrics_json)
        assert m["rows_scored"] > 0 and (m["rows_scored"] + m["rows_missing"]) > 0
        if m["rows_scored"] > 20:
            assert "roc_auc" in m
