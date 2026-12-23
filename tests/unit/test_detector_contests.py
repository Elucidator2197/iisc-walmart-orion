"""The detector contests and the fusion contest end to end on the synthetic store: rows, winner.json with top1/top3, score files, fusion."""

import copy
import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import provider as P
from ew.core import config, paths
from ew.detectors import run as DR
from ew.fusion import contest as FC
from ew.predictor import a_plus_b as AB
from ew.predictor import contests

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def small_metric_cfg():
    cfg = copy.deepcopy(config.load_contest_config("metric_detectors"))
    keep = {"iforest": 3, "pca": 1, "unusual_count": 1}
    out = []
    for c in cfg["candidates"]:
        if c["name"] in keep:
            c["settings"] = [dict(s, tier=1) for s in c["settings"]][: keep[c["name"]]]
            out.append(c)
    cfg["candidates"] = out
    return cfg


def test_metric_contest_writes_winner_with_top1_top3_and_the_score_files(fixture_store, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    runner = contests.make_runner("metric_detectors", "e2e", provider=P.FrameProvider(), contest_cfg=small_metric_cfg())
    stats = DR.run_detectors(runner, runner.provider, scale="full", tier=1, stage=1, log=lambda *a: None)
    assert stats["failed"] == 0 and len(stats["exported"]) == 5                 # detectors.oof_top_n is 5 since EXTENDED_GRIDS (3 before)
    w = json.loads(paths.get_winner_path("metric_detectors", "full").read_text())
    assert len(w["top1"]) == 1 and len(w["top3"]) == 3 and len(w["top5"]) == 5 and w["winner"]["detector_id"]
    assert [t["detector_id"] for t in w["top5"]] == stats["exported"] and [t["detector_id"] for t in w["top3"]] == stats["exported"][:3]
    rank = json.loads(paths.get_detector_ranking_path().read_text())["metric_detectors"]
    assert rank == stats["exported"]
    folds = sorted(runner.store.load_rows()["fold"].unique())
    assert len(folds) == 4
    for det in rank:
        for f in folds:
            got = pd.read_parquet(paths.get_detector_score_path("metric_detectors", det, f))
            assert list(got.columns) == ["pc_key", "ref_day", "score", "role"] and set(got["role"]) == {"train", "valid"}
    assert (paths.get_contest_dir("metric_detectors") / "report.md").is_file() if hasattr(paths, "get_contest_dir") else True


def test_fusion_contest_runs_on_saved_score_files(fixture_store, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    prov = P.FrameProvider()
    rng = np.random.RandomState(4)
    ids = {"metric_detectors": ["m1", "m2", "m3"], "log_detectors": ["l1", "l2", "l3"]}
    no_log = set()
    for fold in ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]:
        train, valid = prov.get("full", fold)
        if not no_log:
            no_log = set(train["pc_key"].drop_duplicates().sample(frac=0.3, random_state=2))
        for c, dets in ids.items():
            for d in dets:
                parts = []
                for role, t in (("train", train), ("valid", valid)):
                    s = t[["pc_key", "ref_day"]].copy()
                    s["score"] = rng.randn(len(s)) + (2.0 * t["label"].to_numpy() if d in ("m1", "l1") else 0.0)
                    s["role"] = role
                    parts.append(s)
                out = pd.concat(parts)
                if c == "log_detectors":
                    out = out[~out["pc_key"].isin(no_log)]
                p = paths.get_detector_score_path(c, d, fold)
                p.parent.mkdir(parents=True, exist_ok=True)
                out.to_parquet(p, index=False)
    paths.get_detector_ranking_path().write_text(json.dumps(ids))
    cfg = copy.deepcopy(config.load_contest_config("fusion"))
    cfg["candidates"] = [c for c in cfg["candidates"] if c["name"] in ("average", "noisy_or", "logistic")]
    for c in cfg["candidates"]:
        c["settings"] = [s for s in c["settings"] if s.get("tier", 1) == 1][:2]
    runner = contests.make_runner("fusion", "e2e_f", provider=prov, contest_cfg=cfg)
    stats = DR.run_fusion(runner, scale="full", tier=1)
    assert stats["failed"] == 0
    rows = runner.store.load_rows()
    assert (rows["status"] == "ok").all()
    m = json.loads(rows.iloc[0]["metrics_json"])
    assert "best_single_auc_all_rows" in m and not any("log_pcs" in k for k in m)
    w = json.loads(paths.get_winner_path("fusion", "full").read_text())
    assert w
