"""AG8 decision 2, b and c: every row carries the code, config and frame hash it was run with; the selector and the reports ignore rows of other hashes;
a failed or skipped row never counts, and a later ok run of the same job counts instead. Toy contest, temporary results root."""

from __future__ import annotations

import copy
import json

import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from ew.contest import current as CU
from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.contest.grid import Setting
from ew.contest.report import generate_contest_report
from ew.contest.store import ResultStore, read_rows
from ew.core import config, hashing, paths
from tests.toy.build import make_runner

HASHES = ("code_hash", "config_hash", "frame_hash")


class Flaky(Candidate):
    """A candidate whose behaviour a test switches ("fail", "skip" or "ok") without touching its source file, so the job key stays the same."""

    state = {"mode": "ok"}

    def __init__(self):
        super().__init__(name="flaky", family="linear", simplicity_rank=1)

    def unavailable(self):
        return ["not ready yet"] if Flaky.state["mode"] == "skip" else []

    def fit_score(self, train, valid, params, seed):
        if Flaky.state["mode"] == "fail":
            raise RuntimeError("temporary failure")
        score = valid["feat_0"] + valid["feat_1"]
        preds = pd.DataFrame({"pc_key": valid["pc_key"], "ref_day": valid["ref_day"], "label": valid["label"], "score": score})
        return preds, {"roc_auc": float(roc_auc_score(valid["label"], score))}, {"x": params["x"]}


SETTING = Setting(candidate_name="flaky", family="linear", params={"x": 1}, tier=1, reference=True)


def _runner(run_id: str, **kw):
    return make_runner(run_id, candidates={"flaky": Flaky()}, **kw)


def _table(runner, scale="smoke", current=None):
    return selector.setting_table(read_rows("toy"), scale, runner.rules["metric"], current)


@pytest.fixture(autouse=True)
def _flaky_ok():
    Flaky.state["mode"] = "ok"
    yield
    Flaky.state["mode"] = "ok"


# ---------------------------------------------------------------------------------------------------- b: the hashes
def test_every_row_carries_the_hashes_it_was_run_with():
    r = _runner("h1")
    r.run_jobs([SETTING], "smoke", 1)
    rows = read_rows("toy")
    assert len(rows) == 8
    for h in HASHES:
        assert rows[h].astype(str).str.len().min() == 64               # a sha256 hex digest, never empty
    cur = r.current()
    assert set(rows["code_hash"]) == {cur.code_hash("flaky")} and set(rows["config_hash"]) == {cur.config_hash}
    assert set(rows["frame_hash"]) == {cur.frame_hash("smoke", "{}")}
    assert set(CU.reasons(rows, cur)) == {""}                          # every row of this run counts under its own hashes


def test_the_job_key_holds_the_config_hash():
    base = dict(contest="toy", candidate="c", params={"a": 1}, fold="2026-W36", seed=0, scale="smoke", frame_hash="f", code_hash="c")
    assert hashing.job_key(**base, config_hash="x") != hashing.job_key(**base, config_hash="y")


def test_config_hash_ignores_tiers_and_run_order_but_not_a_setting():
    project, contest = config.load_project_config(), config.load_contest_config("toy")
    h = hashing.config_hash(project, contest)
    trimmed = copy.deepcopy(contest)
    trimmed["candidates"][0]["settings"][0]["tier"] = 2
    other_order = copy.deepcopy(project)
    other_order["run_order"] = list(reversed(other_order["run_order"]))
    other_order["disk_floor_gb"] = 1
    assert hashing.config_hash(project, trimmed) == h and hashing.config_hash(other_order, contest) == h
    changed = copy.deepcopy(contest)
    changed["thresholds"]["decision"] = 0.4
    other_seeds = copy.deepcopy(project)
    other_seeds["seeds"] = [7, 8, 9]
    assert hashing.config_hash(project, changed) != h and hashing.config_hash(other_seeds, contest) != h


def test_selector_rejects_rows_whose_code_config_or_frame_hash_is_not_the_current_one():
    r = _runner("h2")
    r.run_jobs([SETTING], "smoke", 1)
    cur = r.current()
    assert len(_table(r, current=cur)) == 1                            # with its own hashes the rows are ranked
    wrong_code = CU.Current("toy", lambda c: "other-code", cur.config_hash, lambda s, v: cur.frame_hash(s, json.dumps(v)))
    wrong_config = CU.Current("toy", cur.code_hash, "other-config", lambda s, v: cur.frame_hash(s, json.dumps(v)))
    wrong_frame = CU.Current("toy", cur.code_hash, cur.config_hash, lambda s, v: "other-frame")
    for bad, why in ((wrong_code, "code hash differs"), (wrong_config, "config hash differs"), (wrong_frame, "frame hash differs")):
        assert _table(r, current=bad) == []
        assert set(CU.reasons(read_rows("toy"), bad)) == {why}
    assert selector.build_winner("toy", read_rows("toy"), "smoke", r.rules, wrong_code) is None
    assert not paths.get_winner_path("toy", "smoke").is_file()


def test_changed_settings_make_old_rows_stale_new_jobs_run_and_old_rows_stay_on_disk():
    r1 = _runner("h3")
    r1.run_jobs([SETTING], "smoke", 1)
    old_parts = sorted(p.name for p in paths.get_rows_parts_dir("toy").glob("*.json"))
    changed = config.load_contest_config("toy")
    changed["thresholds"]["decision"] = 0.4                            # a setting that decides what a row holds
    r2 = _runner("h4", contest_cfg=changed)
    assert r2.current().config_hash != r1.current().config_hash
    assert r2.store.compact().empty or len(r2.store.compact()) == 0   # the old rows are not part of the current table
    stats = r2.run_jobs([SETTING], "smoke", 1)
    assert stats["resumed"] == 0 and stats["ran"] == 8                 # nothing is taken for done: the old rows are of other settings
    assert set(old_parts) <= {p.name for p in paths.get_rows_parts_dir("toy").glob("*.json")}      # nothing deleted
    rows = read_rows("toy")
    assert len(rows) == 16
    counted = CU.counted(rows, r2.current())
    assert len(counted) == 8 and set(counted["config_hash"]) == {r2.current().config_hash}
    assert len(_table(r2, current=r2.current())) == 1
    assert len(r2.store.compact()) == 8


def test_contest_report_states_the_rows_of_other_hashes_and_does_not_use_them():
    r1 = _runner("h5")
    r1.run_jobs([SETTING], "smoke", 1)
    changed = config.load_contest_config("toy")
    changed["thresholds"]["decision"] = 0.4
    r2 = _runner("h6", contest_cfg=changed)
    text = generate_contest_report("toy", r2.rules, r2.current()).read_text()
    assert "No finished jobs of the current code, settings and frames. 8 stored row(s)" in text
    r2.run_jobs([SETTING], "smoke", 1)
    text = generate_contest_report("toy", r2.rules, r2.current()).read_text()
    assert "rows of other code, settings or frames (kept, not used): 8" in text


# ---------------------------------------------------------------------------------------------------- c: failed and skipped rows
def test_a_failed_row_never_counts_and_a_later_ok_run_of_the_same_job_counts_instead():
    Flaky.state["mode"] = "fail"
    r1 = _runner("c1")
    st1 = r1.run_jobs([SETTING], "smoke", 1)
    rows = read_rows("toy")
    assert st1["failed"] == 8 and set(rows["status"]) == {"failed"}
    assert _table(r1, current=r1.current()) == [] and _table(r1) == []                                      # the selector ignores failed rows
    assert selector.build_winner("toy", rows, "smoke", r1.rules, r1.current()) is None
    assert CU.counted(rows, r1.current()).empty
    rep = generate_contest_report("toy", r1.rules, r1.current()).read_text()
    assert "failed" in rep and "temporary failure" not in rep                                              # counted as jobs by status, never a mean
    summary = pd.read_csv(paths.get_table_path("toy", "summary_by_candidate"))
    assert summary.empty                                                                                    # no failed row in the table of results

    Flaky.state["mode"] = "ok"                                                                              # the cause is gone; the same job is run again
    r2 = _runner("c2")
    st2 = r2.run_jobs([SETTING], "smoke", 1)
    assert st2["ran"] == 8 and st2["resumed"] == 0
    rows = read_rows("toy")
    assert sorted(rows["status"].unique()) == ["failed", "ok"] and len(rows) == 16                         # the failed rows are kept beside the ok rows
    assert rows[rows["status"] == "ok"]["key"].is_unique and len(CU.counted(rows, r2.current())) == 8
    tab = _table(r2, current=r2.current())
    assert len(tab) == 1 and sorted(tab[0]["fold_scores"]) == ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    assert selector.build_winner("toy", rows, "smoke", r2.rules, r2.current()) is not None
    st3 = _runner("c3").run_jobs([SETTING], "smoke", 1)
    assert st3["ran"] == 0 and st3["resumed"] == 8                                                          # an ok row makes the job done


def test_a_job_that_failed_is_not_tried_twice_in_the_same_run_but_is_tried_again_by_the_next_run():
    Flaky.state["mode"] = "fail"
    r = _runner("c4")
    r.run_jobs([SETTING], "smoke", 1)
    again = r.run_jobs([SETTING], "smoke", 2)
    assert again["ran"] == 0 and again["resumed"] == 8 and len(read_rows("toy")) == 8
    r_next = _runner("c5")
    r_next.run_jobs([SETTING], "smoke", 1)
    rows = read_rows("toy")
    assert len(rows) == 16 and set(rows["status"]) == {"failed"}                                           # a second failed attempt is saved too, not overwritten
    assert rows["key"].is_unique


def test_a_skipped_row_never_counts_and_a_later_ok_run_counts_instead():
    Flaky.state["mode"] = "skip"
    r1 = _runner("s1")
    st = r1.run_jobs([SETTING], "smoke", 1)
    rows = read_rows("toy")
    assert st["skipped"] == 8 and set(rows["status"]) == {"skipped"}
    assert _table(r1, current=r1.current()) == [] and CU.counted(rows, r1.current()).empty
    again = _runner("s2").run_jobs([SETTING], "smoke", 1)
    assert again["skipped"] == 0 and again["ran"] == 0 and len(read_rows("toy")) == 8                      # the same placeholder is not stored twice
    Flaky.state["mode"] = "ok"
    st = _runner("s3").run_jobs([SETTING], "smoke", 1)
    rows = read_rows("toy")
    assert st["ran"] == 8 and sorted(rows["status"].unique()) == ["ok", "skipped"]
    r = _runner("s4")
    assert len(_table(r, current=r.current())) == 1


def test_the_store_keeps_every_failed_attempt_and_has_ok_only_for_ok_rows():
    s = ResultStore("toy")
    from tests.toy.rows import make_predictions, make_row
    s.add_row(make_row(key="j", status="failed"), None, expected_frame_hash="fh_valid")
    s.add_row(make_row(key="j", status="failed"), None, expected_frame_hash="fh_valid")
    assert not s.has_ok("j")
    s.add_row(make_row(key="j"), make_predictions("j"), expected_frame_hash="fh_valid")
    assert s.has_ok("j")
    assert sorted(read_rows("toy")["key"]) == ["j", "j.failed", "j.failed.2"]
    assert paths.get_prediction_path("toy", "j").is_file()
