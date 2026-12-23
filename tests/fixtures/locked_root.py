"""A temporary root for the locked-test tests: a synthetic store through W43 (never the real one), a training-frame file, toy frozen models B and A (A+B is not adopted),
their manifest, the freeze record and the freeze marker, all at scale dev (models/_dev/, results/locked_test/_dev/).

`fill(root, freeze=True)` takes the folder made by the `temp_root` fixture. B is a logistic regression on the 135 inputs; A averages a stand-in metric detector with the real
any-critical rule of the log contest, which reads the event files of the store (so a test can check that the frozen detector reads the weeks after W39 only when it is told to).
The models are toys: the tests check what the command does with them, not how well they score.
"""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd
import pytest
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from ew.cases import features as F
from ew.core import config, paths
from ew.freeze import manifest
from ew.fusion.average import AverageFusion
from ew.fusion.base import FusionData
from ew.predictor import calibration as CAL
from ew.predictor import contests
from ew.serving import frozen
from tests.fixtures import store as ST

SCALE = "dev"
LATER_WEEKS = ("2026-W40", "2026-W41", "2026-W42", "2026-W43")


class MetricStandIn:
    """A stand-in metric detector: the score of a row is its first input (higher = more unusual)."""

    def fit(self, views, seed):
        return self

    def score(self, views):
        return views.x135()[:, 0]


def toy_models(n: int = 400, seed: int = 0) -> Dict[str, Any]:
    """{variant: frozen model} for B and A, fitted on random rows."""
    rng = np.random.RandomState(seed)
    x = rng.rand(n, len(F.FEATURE_COLS)) * 50
    y = (x[:, 0] + 10 * rng.rand(n) > 55).astype(int)
    pipe = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), LogisticRegression(max_iter=300)).fit(x, y)
    b = frozen.FrozenRisk("B", "logistic_regression", {}, False, F.FEATURE_COLS, pipe, CAL.make("platt").fit(np.clip(pipe.predict_proba(x)[:, 1], 0, 1), y), None, {"toy": True})
    cfg = config.load_contest_config("log_detectors")
    cand = contests.FACTORIES["log_detectors"](cfg)["simple_rule_any_critical"]
    log_det = frozen.FrozenDetector("log_detectors", "simple_rule_any_critical__toy0001", "simple_rule_any_critical", {}, cand.dcfg, cand.make({}))
    metric_det = frozen.FrozenDetector("metric_detectors", "standin__toy0002", "standin", {}, {}, MetricStandIn())
    keys = pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-19")})
    log_scores = (rng.rand(n, 1) > 0.7).astype(float)
    data = FusionData(keys, y, x[:, :1], log_scores, [metric_det.column], [log_det.column])
    comb = AverageFusion({}).fit(data, 0)
    a = frozen.FrozenFusion("A", "average", {}, "top1", [metric_det, log_det], 1, comb, CAL.make("platt").fit(np.clip(comb.score(data), 0, 1), y), {"toy": True})
    return {"B": b, "A": a, "rows": n, "cases": int(y.sum())}


def fill(root: Path, n_pcs: int = 300, freeze: bool = True) -> Dict[str, Any]:
    """Write the synthetic store, the training-frame file and the toy freeze under `root` (the folder of the temp_root fixture). freeze=False leaves out the freeze marker."""
    data = root / "data"
    info = ST.make_store(data, n_pcs=n_pcs, last_day=date(2026, 10, 21), last_ticket_week=43)
    ST.make_system_events(data, info["keys"], later_weeks=LATER_WEEKS)
    cases = data / "cases"
    cases.mkdir(parents=True, exist_ok=True)
    seen = list(info["keys"][: n_pcs // 2])
    late = list(info["keys"][n_pcs // 2: n_pcs // 2 + 5])        # PCs with a row only in a week after the training weeks: unseen
    pd.DataFrame({"pc_key": seen + late, "week": ["2026-W30"] * len(seen) + ["2026-W41"] * len(late)}).to_parquet(cases / f"frame_R1_{SCALE}.parquet", index=False)
    info.update(seen=set(seen), late=set(late))
    toy = toy_models()
    for v in ("B", "A"):
        manifest.save_model(v, toy[v], SCALE, 3)
        manifest.write_model_manifest(v, SCALE, {"scale": SCALE})
    det = lambda m: [{"detector_id": d.detector_id, "contest": d.contest} for d in m.detectors]
    record = {"scale": SCALE, "g6": {"refused": False, "contests_checked": 0}, "training": {"scale": SCALE, "rows": toy["rows"], "cases": toy["cases"]},
              "variants": {"B": {"status": "ok", "family": "logistic_regression", "winner_setting": {"C": 1}, "calibration": {"method": "platt"}, "detectors": []},
                           "A+B": {"status": "skipped", "reason": "not adopted: toy"},
                           "A": {"status": "ok", "family": "average", "winner_setting": {"inputs": "top1"}, "inputs": "top1", "calibration": {"method": "platt"},
                                 "detectors": det(toy["A"])}}}
    manifest.atomic_write_new(paths.get_freeze_record_path(SCALE), json.dumps(record).encode("utf-8"))
    manifest.write_models_manifest(SCALE)
    if freeze:
        manifest.write_marker({"frozen_at": "toy", "scale": SCALE})
    return info


@pytest.fixture(scope="module")
def locked_template(tmp_path_factory):
    """(folder, info) of a root filled once per test module by `fill`; every test copies it (the models and manifests hold relative paths only)."""
    template = tmp_path_factory.mktemp("locked_template") / "root"
    for name in paths.FOLDERS_GUARDED:
        (template / name).mkdir(parents=True)
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.ROOT_ENV, str(template))
    mp.setenv(paths.RESULTS_ROOT_ENV, str(template / "results"))
    mp.setenv(paths.DATA_ROOT_ENV, str(template / "data"))
    try:
        info = fill(template)
    finally:
        mp.undo()
    return template, info


@pytest.fixture()
def root(temp_root, locked_template):
    """The temporary root of the test holding a copy of the filled template (frozen, with the synthetic store through W43)."""
    shutil.copytree(locked_template[0], temp_root, dirs_exist_ok=True)
    return temp_root


@pytest.fixture()
def info(locked_template):
    return locked_template[1]
