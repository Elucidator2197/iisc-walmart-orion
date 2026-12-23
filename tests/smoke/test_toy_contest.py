"""Smoke tests for the toy contest engine (tests a, c, d, e, i, j, k, l, m and the two-stage flow).

Tests b (gate G5, resume) is in tests/gates/test_gate_g5.py.
Smoke scale, Tier 1: 7 settings x 4 folds x 2 seeds = 56 jobs.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

from ew.contest.grid import expand_grid
from ew.contest.store import FrameHashMismatch, REQUIRED_COLUMNS
from ew.core import config, paths
from tests.toy.build import make_runner
from tests.toy.provider import ToyDataProvider

SMOKE_JOBS = 56


@pytest.fixture
def smoke_rows():
    runner = make_runner("smoke_run")
    runner.run_stage(scale="smoke", tier=1, stage=1)
    return runner, runner.store.load_rows()


def test_a_every_job_writes_exactly_one_row_and_keys_unique(smoke_rows):
    _, df = smoke_rows
    assert len(df) == SMOKE_JOBS
    assert df["key"].is_unique
    assert len(list(paths.get_rows_parts_dir("toy").glob("*.json"))) == SMOKE_JOBS
    assert set(df["scale"]) == {"smoke"}


def test_d_failing_candidate_stored_failed_and_run_completes(smoke_rows):
    _, df = smoke_rows
    failed = df[df["candidate"] == "toy_failing"]
    assert len(failed) == 8 and set(failed["status"]) == {"failed"}
    assert all("Simulated intentional failure" in t for t in failed["reason_or_traceback"])
    assert set(df[df["candidate"] != "toy_failing"]["status"]) == {"ok"}
    status = json.loads(paths.get_status_path().read_text())
    assert status["status"] == "completed"


def test_failure_traceback_holds_no_user_name_or_home_path(smoke_rows):
    _, df = smoke_rows
    tb = " ".join(df["reason_or_traceback"])
    assert str(Path.home()) not in tb and str(paths.get_root()) not in tb


def test_j_row_schema_and_library_defaults(smoke_rows):
    _, df = smoke_rows
    assert list(df.columns) == REQUIRED_COLUMNS
    ok = df[df["status"] == "ok"]
    assert ok.drop(columns=["reason_or_traceback"]).notna().all().all()
    assert (ok.drop(columns=["reason_or_traceback"]) != "").all().all()
    row = ok[ok["candidate"] == "toy_lr"].iloc[0]
    body = json.loads(row["params_json"])
    assert set(body["setting"]) == {"C", "solver"}                # what the grid gave
    resolved = body["resolved"]
    for default_name in ("tol", "max_iter", "fit_intercept", "penalty", "class_weight"):
        assert default_name in resolved and default_name not in body["setting"]
    assert resolved["C"] == body["setting"]["C"]
    rf = json.loads(ok[ok["candidate"] == "toy_rf"].iloc[0]["params_json"])["resolved"]
    assert "min_samples_leaf" in rf and "bootstrap" in rf
    metrics = json.loads(row["metrics_json"])
    assert {"roc_auc", "threshold", "confusion_matrix"} <= set(metrics)
    assert sum(map(sum, metrics["confusion_matrix"])) == row["n_valid"]
    assert row["n_train"] == 40 and row["n_valid"] == 20 and row["n_train_cases"] > 0
    assert row["seconds"] >= 0 and row["peak_mb"] > 0
    packages = json.loads(row["packages_json"])
    assert packages["scikit-learn"] != "not_installed"
    for h in ("frame_hash", "data_hash", "code_hash", "config_hash"):
        assert len(row[h]) == 64


def test_k_validation_predictions_of_every_ok_job_are_saved(smoke_rows):
    _, df = smoke_rows
    ok = df[df["status"] == "ok"]
    files = {p.stem for p in paths.get_predictions_dir("toy").glob("*.parquet")}
    assert files == set(ok["key"])                                  # every ok row, and nothing else
    p = pd.read_parquet(paths.get_prediction_path("toy", ok.iloc[0]["key"]))
    assert list(p.columns) == ["pc_key", "ref_day", "label", "score", "row_key"]
    assert (p["row_key"] == ok.iloc[0]["key"]).all()
    assert len(p) == ok.iloc[0]["n_valid"]
    assert all(k.startswith("pc_") for k in p["pc_key"])            # salted keys only


def test_m_run_record(smoke_rows):
    runner, _ = smoke_rows
    rec = json.loads(paths.get_run_path("smoke_run").read_text())
    assert rec["status"] == "completed" and rec["contest"] == "toy"
    assert rec["command"] and rec["started"] and rec["finished"] >= rec["started"]
    assert rec["project_yaml"] == (paths.get_root() / "configs" / "project.yaml").read_text()
    assert rec["contest_yamls"]["toy"] == (paths.get_root() / "configs" / "contests" / "toy.yaml").read_text()
    assert rec["packages"]["numpy"] != "not_installed"
    assert {"system", "release", "machine", "python"} <= set(rec["machine"])
    assert "node" not in rec["machine"]                              # no host name saved
    assert rec["stages"][0]["total"] == SMOKE_JOBS


def test_report_is_built_from_saved_tables(smoke_rows):
    text = paths.get_report_path("toy").read_text()
    assert "Dev order next to full order" in text
    assert ("base" + "line") not in text.lower()
    assert paths.get_table_path("toy", "summary_by_candidate").is_file()
    saved = pd.read_csv(paths.get_table_path("toy", "status_counts"))
    assert saved["jobs"].sum() == SMOKE_JOBS


def _import_file(dst: Path, name: str):
    """Import a candidate file from a path, fresh each call (so an edit is picked up)."""
    spec = importlib.util.spec_from_file_location(name, dst)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_c_editing_one_candidate_reruns_only_its_jobs(tmp_path):
    src = Path(__file__).resolve().parents[1] / "toy" / "lr.py"
    dst = tmp_path / "toy_lr_copy.py"
    shutil.copy(src, dst)
    mod = _import_file(dst, "toy_lr_copy")
    cfg = config.load_contest_config("toy")
    thr = cfg["thresholds"]["decision"]
    from tests.toy.failing import ToyFailingCandidate
    from tests.toy.rf import ToyRFCandidate

    def cands(lr):
        return {"toy_lr": lr, "toy_rf": ToyRFCandidate(thr), "toy_failing": ToyFailingCandidate()}

    r1 = make_runner("c1", candidates=cands(mod.ToyLRCandidate(thr)))
    r1.run_stage(scale="smoke", tier=1)
    first = r1.store.load_rows()
    assert len(first) == SMOKE_JOBS

    # no edit: no job with an ok row is rerun; the 8 jobs of the failing candidate have no ok row, so the next run tries them again (AG8 decision 2c)
    tier1 = [x for x in expand_grid(cfg) if x.tier == 1]
    r2 = make_runner("c2", candidates=cands(mod.ToyLRCandidate(thr)))
    s = r2.run_jobs(tier1, "smoke", 1)
    assert s["ran"] == 0 and s["failed"] == 8 and s["resumed"] == SMOKE_JOBS - 8

    # edit only the LR candidate's file
    dst.write_text(dst.read_text() + "\n# edited\n")
    mod2 = _import_file(dst, "toy_lr_copy")                                  # same path, new content
    r3 = make_runner("c3", candidates=cands(mod2.ToyLRCandidate(thr)))
    s = r3.run_jobs(tier1, "smoke", 1)
    assert s["ran"] == 24 and s["failed"] == 8 and s["resumed"] == 24       # 3 LR settings x 4 x 2 rerun; the RF jobs keep their ok rows
    after = r3.store.load_rows()
    new_ok = after[~after["key"].isin(first["key"]) & (after["status"] == "ok")]
    assert set(new_ok["candidate"]) == {"toy_lr"} and len(new_ok) == 24
    from ew.contest.store import read_rows
    assert len(read_rows("toy")) == SMOKE_JOBS + 8 + 24 + 8                  # old rows kept, never overwritten; every failed attempt is saved
    assert len(after) == SMOKE_JOBS - 24 + 8 + 24 + 8                        # the table of current rows leaves out the 24 rows of the LR file before the edit


def test_e_low_disk_stops_run_cleanly_with_reason():
    calls = {"n": 0}

    def free():
        calls["n"] += 1
        return 100.0 if calls["n"] <= 5 else 10.0                           # floor is 15.5

    runner = make_runner("disk_run", get_free_func=free)
    runner.run_stage(scale="smoke", tier=1)                                  # returns, does not raise
    status = json.loads(paths.get_status_path().read_text())
    assert status["status"] == "stopped"
    assert "below floor" in status["reason"] and "15.50" in status["reason"]
    assert len(list(paths.get_rows_parts_dir("toy").glob("*.json"))) == 5
    assert json.loads(paths.get_run_path("disk_run").read_text())["status"] == "stopped"
    # resume with enough space completes the remaining jobs
    r2 = make_runner("disk_run2", get_free_func=lambda: 100.0)
    r2.run_stage(scale="smoke", tier=1)
    assert len(r2.store.load_rows()) == SMOKE_JOBS


def test_i_frame_hash_drift_is_rejected():
    class Drifting(ToyDataProvider):
        calls = 0

        def frame_hash(self, scale, variant=None):
            Drifting.calls += 1
            return super().frame_hash(scale, variant) if Drifting.calls <= 3 else "changed"

    cfg = config.load_contest_config("toy")
    runner = make_runner("drift", provider=Drifting(cfg["provider"]))
    with pytest.raises(FrameHashMismatch):
        runner.run_stage(scale="smoke", tier=1)
    assert json.loads(paths.get_status_path().read_text())["status"] == "stopped"
    assert json.loads(paths.get_run_path("drift").read_text())["status"] == "stopped"


def test_l_trimmed_and_skipped_jobs_are_stored_with_reason():
    from tests.toy.lr import ToyLRCandidate
    from tests.toy.failing import ToyFailingCandidate
    cfg = config.load_contest_config("toy")
    thr = cfg["thresholds"]["decision"]

    class NeedsMissingPackage(ToyLRCandidate):
        def __init__(self):
            super().__init__(thr)
            self.requires = ("no_such_package_xyz",)

    # toy_rf is not registered at all -> skipped; toy_lr needs a missing package -> skipped
    r = make_runner("skip", candidates={"toy_lr": NeedsMissingPackage(), "toy_failing": ToyFailingCandidate()})
    r.run_stage(scale="smoke", tier=1)
    df = r.store.load_rows()
    assert len(df) == SMOKE_JOBS                                             # nothing dropped
    sk = df[df["status"] == "skipped"]
    assert len(sk) == 48
    assert sk[sk["candidate"] == "toy_lr"]["reason_or_traceback"].str.contains("no_such_package_xyz").all()
    assert sk[sk["candidate"] == "toy_rf"]["reason_or_traceback"].str.contains("not registered").all()
    assert not list(paths.get_predictions_dir("toy").glob("*.parquet"))

    # time trim: a clock that jumps past the budget after the first reading
    ticks = iter([0.0, 0.0, 99.0] + [99.0] * 1000)
    r2 = make_runner("trim", clock=lambda: next(ticks))
    tier1 = [x for x in expand_grid(config.load_contest_config("toy")) if x.tier == 1]
    s = r2.run_jobs(tier1, "dev", 1, max_seconds=10.0)
    d2 = r2.store.load_rows()
    d2 = d2[d2["scale"] == "dev"]
    assert s["trimmed"] > 0 and s["ran"] + s["failed"] >= 1
    assert len(d2) == 7 * 4                                                  # dev: 1 seed
    t = d2[d2["status"] == "trimmed"]
    assert t["reason_or_traceback"].str.contains("time budget").all()
    # a later run without the budget still runs the trimmed jobs (placeholders do not block)
    s2 = r2.run_jobs(tier1, "dev", 1)
    assert s2["ran"] + s2["failed"] == s["trimmed"]
    final = r2.store.load_rows()
    assert (final["status"] == "trimmed").sum() == s["trimmed"]             # placeholders kept as history


def test_two_stage_flow_and_winner_from_full_rows_only():
    runner = make_runner("two_stage")
    summary = runner.run_two_stages()
    assert summary["stopped"] is False
    df = runner.store.load_rows()

    dev = df[df["scale"] == "dev"]
    assert set(dev["tier"]) == {1} and set(dev["stage"]) == {1}
    assert len(dev) == 7 * 4                                                 # all Tier 1 settings, 4 folds

    def setting_of(d):
        return d.apply(lambda r: (r["candidate"], json.dumps(json.loads(r["params_json"])["setting"], sort_keys=True)), axis=1)

    full = df[df["scale"] == "full"].copy()
    full["sid"] = setting_of(full)
    assert set(full["stage"]) == {2} and len(full[full["seed"] == 0]) > 0

    # finalists: linear and forest each keep at least 2 settings; the failing family has none
    fin = summary["finalists"]
    assert len(fin) >= 4 and not any("toy_failing" in f for f in fin)
    assert any('"C":0.1' in f for f in fin), "the setting marked reference is always a finalist"
    fin_pairs = {(json.loads(f)["candidate"], json.dumps(json.loads(f)["setting"], sort_keys=True)) for f in fin}

    # seeds 1 and 2 go to the best 3 settings only, and those are finalists
    extra = full[full["seed"] > 0]
    assert set(extra["seed"]) == {1, 2}
    assert extra["sid"].nunique() == 3 and set(extra["sid"]) <= fin_pairs

    winner = json.loads(paths.get_winner_path("toy", "full").read_text())
    assert winner["scale"] == "full" and winner["not_for_freeze"] is False
    assert winner["frame_hash"] in set(full["frame_hash"])
    assert winner["frame_hash"] not in set(dev["frame_hash"])               # computed from full rows only
    dev_w = json.loads(paths.get_winner_path("toy", "dev").read_text())
    assert dev_w["not_for_freeze"] is True

    report = paths.get_report_path("toy").read_text()
    assert "Dev order next to full order" in report and "Family verdicts" in report
    verdicts = pd.read_csv(paths.get_table_path("toy", "family_verdicts"))
    for v, fam in zip(verdicts["verdict"], verdicts["family"]):
        if v == "dev screen not trusted":
            assert fam in summary["untrusted_families"]
    queue = pd.read_csv(paths.get_table_path("toy", "tier2_queue"))
    assert sorted(queue["family"]) == sorted(summary["untrusted_families"])
    # a family whose dev screen was not trusted had its whole grid run at full scale
    for fam in summary["untrusted_families"]:
        n_settings = full[full["family"] == fam]["sid"].nunique()
        grid = [c for c in config.load_contest_config("toy")["candidates"] if c["family"] == fam][0]
        assert n_settings == len(grid["settings"])


class FlipCandidate:
    """Scores a setting well at dev scale and badly at full scale, so the dev screen is wrong."""

    def __new__(cls):
        from ew.contest.candidate import Candidate

        class _Flip(Candidate):
            def __init__(self):
                super().__init__(name="flip", family="flip", simplicity_rank=1)

            def fit_score(self, train, valid, params, seed):
                q = params["q"]
                score = q if len(train) == 120 else 1.0 - q            # 120 rows = dev, 300 = full
                preds = valid[["pc_key", "ref_day", "label"]].copy()
                preds["score"] = 0.5
                return preds, {"roc_auc": score, "threshold": 0.5, "confusion_matrix": [[0, 0], [0, 0]]}, dict(params)

        return _Flip()


def test_untrusted_family_queues_rest_of_grid_at_full_scale():
    cfg = config.load_contest_config("toy")
    cfg["candidates"] = [{
        "name": "flip", "family": "flip", "simplicity_rank": 1,
        "settings": [{"params": {"q": 0.9}, "tier": 1}, {"params": {"q": 0.8}, "tier": 1},
                     {"params": {"q": 0.7}, "tier": 1}, {"params": {"q": 0.6}, "tier": 2}],
    }]
    runner = make_runner("flip", candidates={"flip": FlipCandidate()}, contest_cfg=cfg)
    summary = runner.run_two_stages()
    df = runner.store.load_rows()
    qs = lambda d: sorted(json.loads(p)["setting"]["q"] for p in d["params_json"].unique())

    assert qs(df[df["scale"] == "dev"]) == [0.7, 0.8, 0.9]                  # stage 1: Tier 1 only
    # finalists: dev top 2 (0.9, 0.8); 0.7 is far outside the 0.006 band
    assert len(summary["finalists"]) == 2
    assert summary["untrusted_families"] == ["flip"]                        # dev first (0.9) lost at full scale
    assert qs(df[df["scale"] == "full"]) == [0.6, 0.7, 0.8, 0.9]            # whole grid queued, Tier 2 included
    winner = json.loads(paths.get_winner_path("toy", "full").read_text())
    assert winner["setting"]["params"] == {"q": 0.6}                        # the queue found the better setting
    verdicts = pd.read_csv(paths.get_table_path("toy", "family_verdicts"))
    assert list(verdicts["verdict"]) == ["dev screen not trusted"]
    assert list(pd.read_csv(paths.get_table_path("toy", "tier2_queue"))["family"]) == ["flip"]
    assert json.loads(paths.get_winner_path("toy", "dev").read_text())["setting"]["params"] == {"q": 0.9}
