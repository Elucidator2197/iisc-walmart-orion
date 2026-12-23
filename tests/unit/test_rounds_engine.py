"""ROUNDS step 2: the round runner on the toy contest (synthetic data, temporary results folder). A screening round writes only under results/<contest>/rounds/<round>/,
keys carry the round and K, K cuts the training weeks, the folds and survivors are respected, no time limit exists, and a selecting round (R3) has the plain job key."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ew.contest.grid import expand_grid
from ew.contest.runner import ContestRunner
from ew.contest.store import read_rows
from ew.core import config, hashing, paths
from ew.rounds import context, spec as S
from ew.rounds.provider import RoundProvider, clean_variant, cut_to_recent_weeks
from ew.rounds.runner import RoundRunner
from tests.toy.lr import ToyLRCandidate
from tests.toy.provider import ToyDataProvider

WEEKS = [f"2026-W{w:02d}" for w in range(20, 36)]            # 16 training weeks before the folds


class WeeklyToyProvider(ToyDataProvider):
    """The toy provider with a week column on the training rows (16 weeks, equal share)."""

    def get(self, scale, fold, variant=None):
        train, valid = super().get(scale, fold, variant)
        train["week"] = [WEEKS[i % len(WEEKS)] for i in range(len(train))]
        train.attrs["frame_path"] = "x"
        valid["week"] = fold
        return train, valid


def toy_cfg():
    cfg = config.load_contest_config("toy")
    cfg = json.loads(json.dumps(cfg))
    cfg["candidates"] = [c for c in cfg["candidates"] if c["name"] == "toy_lr"]
    return cfg


def make(spec, survivors=None):
    cfg = toy_cfg()
    prov = RoundProvider(WeeklyToyProvider(cfg["provider"]), spec.train_weeks) if (spec.screening or spec.train_weeks) else WeeklyToyProvider(cfg["provider"])
    if survivors:
        spec = S.RoundSpec(spec.round, spec.scale, spec.folds, spec.train_weeks, survivors)
    return RoundRunner("toy", prov, {"toy_lr": ToyLRCandidate(0.5)}, config.load_project_config(), cfg, run_id=f"toy_{spec.round}_t", spec=spec), cfg


def settings(cfg, n=3):
    return [s for s in expand_grid(cfg)][:n]


def test_a_screening_round_writes_only_under_its_own_folder_and_tags_the_rows():
    spec = S.RoundSpec("R1", "dev", ("2026-W38",), 4)
    with context.activate(spec):
        r, cfg = make(spec)
        st = r.run_jobs(settings(cfg), "dev", 1)
        assert st["ran"] == 3 and st["failed"] == 0
        scoped_rows = read_rows("toy")
    assert len(scoped_rows) == 3 and set(scoped_rows["fold"]) == {"2026-W38"}
    assert (paths.get_results_dir("toy") / "rounds" / "R1" / "_rows").is_dir()
    assert read_rows("toy").empty                                      # outside the scope the standard store holds nothing
    row = scoped_rows.iloc[0]
    v = json.loads(row["variant_json"])
    assert v["_round"] == "R1" and v["_train_weeks"] == 4
    meta = json.loads(row["params_json"])
    assert meta["round"] == "R1" and meta["train_weeks"] == 4
    assert row["n_train"] == 4 * (120 // 16)                           # 120 dev rows over 16 weeks: the last 4 weeks hold 7 or 8 rows each


def test_k_cuts_the_training_weeks_and_all_weeks_cuts_nothing():
    tr = pd.DataFrame({"week": [WEEKS[i % 16] for i in range(160)], "x": range(160)})
    tr.attrs["frame_path"] = "p"
    cut = cut_to_recent_weeks(tr, 3)
    assert sorted(cut["week"].unique()) == WEEKS[-3:] and cut.attrs["frame_path"] == "p"
    assert cut_to_recent_weeks(tr, None) is tr and len(cut_to_recent_weeks(tr, 99)) == 160
    with pytest.raises(ValueError, match="no week column"):
        cut_to_recent_weeks(pd.DataFrame({"x": [1]}), 3)


def test_the_validation_rows_and_the_frame_hash_are_not_changed_by_the_wrapper():
    cfg = toy_cfg()
    inner = WeeklyToyProvider(cfg["provider"])
    w = RoundProvider(inner, 2)
    assert w.frame_hash("dev", {"_round": "R1", "_train_weeks": 2}) == inner.frame_hash("dev", {}) and w.data_hash() == inner.data_hash()
    assert clean_variant({"_round": "R1", "a": 1}) == {"a": 1}
    t0, v0 = inner.get("dev", "2026-W38")
    t1, v1 = w.get("dev", "2026-W38", {"_round": "R1"})
    assert v0.equals(v1) and len(t1) < len(t0)


def test_the_round_and_k_are_part_of_the_job_key_of_a_screening_round():
    keys = []
    for k in (4, 8):
        spec = S.RoundSpec("R1", "dev", ("2026-W38",), k)
        with context.activate(spec):
            r, cfg = make(spec)
            r.run_jobs(settings(cfg, 1), "dev", 1)
            keys.append(read_rows("toy")["key"].iloc[0])
    spec = S.RoundSpec("R2", "dev", ("2026-W38",), 4)
    with context.activate(spec):
        r, cfg = make(spec)
        r.run_jobs(settings(cfg, 1), "dev", 1)
        keys.append(read_rows("toy")["key"].iloc[0])
    assert len(set(keys)) == 3


def test_the_folds_of_the_round_are_the_only_folds_run_and_a_restart_resumes():
    spec = S.RoundSpec("R2", "dev", ("2026-W37", "2026-W39"), 4)
    with context.activate(spec):
        r, cfg = make(spec)
        a = r.run_jobs(settings(cfg), "dev", 1)
        b = r.run_jobs(settings(cfg), "dev", 1)
        folds = set(read_rows("toy")["fold"])
    assert a["ran"] == 6 and b["ran"] == 0 and b["resumed"] == 6 and folds == {"2026-W37", "2026-W39"}


def test_only_the_survivors_run(tmp_path):
    cfg = toy_cfg()
    keep = [s for s in settings(cfg, 3)][1:3]
    f = tmp_path / "surv.json"
    f.write_text(json.dumps({"settings": [{"candidate": s.candidate_name, "setting": s.params, "decision": "advanced"} for s in keep]
                             + [{"candidate": "toy_lr", "setting": settings(cfg, 1)[0].params, "decision": "dropped"}]}))
    spec = S.RoundSpec("R2", "dev", ("2026-W38",), 4)
    with context.activate(spec):
        r, _ = make(spec, str(f))
        st = r.run_jobs(settings(cfg, 3), "dev", 1)
        got = [json.loads(p)["setting"] for p in read_rows("toy")["params_json"]]
    assert st["total"] == 2 and got == [s.params for s in keep] or sorted(map(str, got)) == sorted(str(s.params) for s in keep)


def test_no_round_sets_a_time_limit():
    spec = S.RoundSpec("R1", "dev", ("2026-W38",), 4)
    with context.activate(spec):
        r, cfg = make(spec)
        with pytest.raises(ValueError, match="time limit"):
            r.run_jobs(settings(cfg), "dev", 1, max_seconds=60.0)
    import inspect
    from ew.rounds import recipes, run as RUN
    for mod in (recipes, RUN):
        assert "max_seconds=" not in inspect.getsource(mod).replace("max_seconds=None", "")


def test_a_selecting_round_has_the_plain_job_key_and_the_standard_store():
    spec = S.RoundSpec("R3", "dev", None, None)
    cfg = toy_cfg()
    s0 = settings(cfg, 1)[0]
    with context.activate(spec):
        r, _ = make(spec)
        r.run_jobs([s0], "dev", 1)
        rows = read_rows("toy")
    plain = ContestRunner("toy", WeeklyToyProvider(cfg["provider"]), {"toy_lr": ToyLRCandidate(0.5)}, config.load_project_config(), cfg, run_id="plain")
    expect = hashing.job_key(contest="toy", candidate=s0.candidate_name, params=s0.params, fold="2026-W36", seed=0, scale="dev", frame_hash=plain.provider.frame_hash("dev", {}),
                             code_hash=plain._code_hash("toy_lr"), variant={}, config_hash=plain._config_hash)
    assert len(rows) == 4 and expect in set(rows["key"]) and json.loads(rows["params_json"].iloc[0])["round"] == "R3"
