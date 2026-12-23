"""AG6 gate tests on the real data: every ticket-side study runs on the smoke slice through the engine (one fold) and writes its rows and predictions.

Smoke scale: the label classifier reads 1% of the labelled tickets of W35 to W39; the vector database, retrieval and duplicate studies read a seeded sample of
the saved-embedding tickets (50 queries, 5,000 index tickets, 4,000 tickets); the fix classifier and the knowledge graph read the dev frame with 20 validation
tickets (OQ-47). The first setting of every candidate is run; for the knowledge graph also the Tier 2 text-plus-graph method. Nothing here is a full-scale run.
"""

from __future__ import annotations

import json

import pytest

from ew.cases import provider as P
from ew.contest.grid import expand_grid
from ew.core import paths
from ew.predictor import contests

COUNTS = {"label_classifier": 9, "fix_classifier": 33, "vectordb": 2, "retrieval": 3, "duplicates": 3, "kg": 7}


def first_settings(runner):
    first, seen = [], set()
    for s in expand_grid(runner.contest_cfg):
        if s.candidate_name not in seen:
            seen.add(s.candidate_name)
            first.append(s)
    return first


@pytest.mark.parametrize("contest", list(COUNTS))
def test_every_study_runs_on_the_smoke_slice_through_the_engine(contest, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    runner = contests.make_runner(contest, "smoke_all")
    first = first_settings(runner)
    assert len(first) == COUNTS[contest]
    stats = runner.run_jobs(first, "smoke", 1)
    rows = runner.store.load_rows()
    assert stats["failed"] == 0 and len(rows) == COUNTS[contest], rows[rows["status"] != "ok"][["candidate", "reason_or_traceback"]].to_string()
    allowed = {"ok", "skipped"} if contest == "vectordb" else {"ok"}                       # vectordb: hnswlib is not installed and the Qdrant server is not measured
    assert set(rows["status"]) <= allowed and set(rows["scale"]) == {"smoke"}
    assert set(rows["frame_hash"]) == {runner.provider.frame_hash("smoke")}
    metric = runner.rules["metric"]
    for r in rows[rows["status"] == "ok"].itertuples():
        assert paths.get_prediction_path(contest, r.key).is_file()
        m = json.loads(r.metrics_json)
        assert metric in m
        assert json.loads(r.params_json)["resolved"] is not None
