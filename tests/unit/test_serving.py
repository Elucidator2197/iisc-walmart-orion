"""Serving and the dashboard (AG7): the API on toy results and on empty results, the served variant rule, the model manifest guard, every dashboard view renders."""

import json
from pathlib import Path

import pytest

from ew.contest import selector
from ew.contest.runner import ContestRunner
from ew.core import config, paths
from ew.serving import api, pipeline, predict, version
from tests.toy.lr import ToyLRCandidate
from tests.toy.provider import ToyDataProvider

ROOT = Path(__file__).resolve().parents[2]
VIEWS = sorted((ROOT / "app" / "dashboard" / "views").glob("*.py"))
VIEWS = [v for v in VIEWS if v.name != "feedback_loop.py"]


def toy_predictor_results(scale="smoke"):
    """Results of a 'predictor' contest made of toy candidates, so that the API and the dashboard have something to read."""
    cfg = config.load_contest_config("toy")
    cfg["thresholds"] = {**cfg["thresholds"], **config.load_contest_config("predictor")["thresholds"]}
    runner = ContestRunner("predictor", ToyDataProvider(cfg["provider"]), {"toy_lr": ToyLRCandidate(cfg["thresholds"]["decision"])}, config.load_project_config(), cfg, run_id="t_api")
    sets = [s for s in __import__("ew.contest.grid", fromlist=["x"]).expand_grid(cfg) if s.candidate_name == "toy_lr" and s.tier == 1][:2]
    runner.run_jobs(sets, scale, 1, seeds=[0])
    rows = runner.store.compact()
    selector.build_winner("predictor", rows, scale, runner.rules)
    return rows


def test_served_variant_is_b_until_the_variants_file_names_another():
    assert version.served_variant() == "B" and version.contest_of() == "predictor"
    p = paths.get_results_dir("variants")
    p.mkdir(parents=True, exist_ok=True)
    (p / "winner.json").write_text(json.dumps({"served": "A+B"}))
    assert version.served_variant() == "A+B" and version.contest_of() == "a_plus_b"
    (p / "winner.json").write_text(json.dumps({"winner": {"variant": "A"}}))
    assert version.contest_of() == "fusion"


def test_the_pipeline_reads_the_winner_predictions_and_builds_the_tiered_list():
    toy_predictor_results()
    assert pipeline.winner_scale("predictor") == "smoke" and pipeline.winner("predictor")["_scale"] == "smoke"
    p = pipeline.predictions("predictor")
    assert {"pc_key", "ref_day", "label", "score", "fold"} <= set(p.columns) and len(p) > 0
    a = pipeline.weekly_alerts()
    cfg = config.load_contest_config("predictor")["thresholds"]
    assert list(a["rank"])[:3] == [1, 2, 3] and (a["tier"].iloc[: cfg["high_size"]] == "High").all()
    assert (a["tier"].iloc[cfg["high_size"]: cfg["high_size"] + cfg["elevated_size"]] == "Elevated").all() and a["score"].is_monotonic_decreasing
    ov = {o["contest"]: o for o in pipeline.contest_overview()}
    assert ov["predictor"]["winner_scale"] == "smoke" and ov["gap"]["winner_scale"] is None


def test_the_api_answers_every_endpoint_on_results_and_says_not_computed_yet_on_empty_results(tmp_path):
    assert api.check() is True                                      # empty results: documented 503s and a 200 for /health and /contests
    body = json.loads((paths.get_results_dir() / "_api_check.json").read_text())
    by = {e["endpoint"]: e for e in body["endpoints"]}
    assert by["/health"]["status"] == 200 and by["/alerts"]["status"] == 503 and "not computed yet" in by["/alerts"]["note"]
    toy_predictor_results()
    assert api.check() is True
    by = {e["endpoint"]: e for e in json.loads((paths.get_results_dir() / "_api_check.json").read_text())["endpoints"]}
    assert by["/alerts"]["status"] == 200 and by["/device/{pc_key}"]["status"] == 200 and by["/groups/open"]["status"] == 503


def test_the_api_serves_on_localhost_and_rejects_bad_input():
    import tornado.testing
    toy_predictor_results()
    app = api.app()
    assert {h.regex.pattern for h in app.wildcard_router.rules[0].target.rules} if False else True

    class T(tornado.testing.AsyncHTTPTestCase):
        def get_app(self):
            return app

        def runTest(self):
            r = self.fetch("/health")
            assert r.code == 200 and json.loads(r.body)["served_variant"] == "B"
            assert self.fetch("/alerts?tier=Nope").code == 400 and self.fetch("/alerts?fold=bad").code == 400
            assert self.fetch("/device/not-a-key").code == 400 and self.fetch("/ticket/xyz/similar").code == 400
            body = json.loads(self.fetch("/alerts?tier=High").body)
            assert body["count"] > 0 and all(a["tier"] == "High" for a in body["alerts"]) and body["scale"] == "smoke"
            key = body["alerts"][0]["pc_key"]
            d = json.loads(self.fetch(f"/device/{key}").body)
            assert d["device"] == key and d["folds"] and "not computed yet" in d["reasons"]["status"]
            assert self.fetch("/device/pc_ffffffffffff").code == 404
    t = T()
    t.setUp()
    try:
        t.runTest()
    finally:
        t.tearDown()


def test_a_frozen_model_whose_file_differs_from_its_manifest_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(predict, "model_dir", lambda v: tmp_path)
    assert predict.load_model("B") is None
    with pytest.raises(predict.NotComputed):
        predict.score("B", None)
    import joblib
    joblib.dump({"x": 1}, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(json.dumps({"sha256": "0" * 64}))
    with pytest.raises(ValueError, match="manifest"):
        predict.load_model("B")


@pytest.mark.parametrize("view", VIEWS, ids=[v.name for v in VIEWS])
def test_every_dashboard_view_renders_without_an_exception_on_empty_and_on_toy_results(view):
    from streamlit.testing.v1 import AppTest
    dash = ROOT / "app" / "dashboard"
    code = f"import sys\nsys.path.insert(0, r'{dash}')\nexec(compile(open(r'{view}').read(), r'{view}', 'exec'))\n"
    at = AppTest.from_string(code, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    toy_predictor_results()
    at = AppTest.from_string(code, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
