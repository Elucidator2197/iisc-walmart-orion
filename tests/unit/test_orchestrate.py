"""The runner commands (AG7): the plan arithmetic and the trimming order (hand examples), status, doctor and audit on the toy contest, the run order."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from ew.contest import selector
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.orchestrate import audit, doctor, plan, progress, status, steps
from tests.toy.build import make_runner

PLAN = {"n_inputs": 135, "units": {"rf": {"trees": "n_estimators", "features": "max_features"}, "a": {"iterations": "n"}},
        "stage2_finalist_share": 3, "best_for_seeds": 3}


# ------------------------------------------------------------------------------------------------ plan arithmetic
def test_features_per_split_and_units_hand_worked():
    assert plan.features_per_split("sqrt", 135) == pytest.approx(math.sqrt(135))
    assert plan.features_per_split(0.3, 135) == pytest.approx(40.5) and plan.features_per_split(None, 135) == 135
    u_sqrt = plan.units(PLAN, "rf", {"n_estimators": 400, "max_features": "sqrt"})
    u_03 = plan.units(PLAN, "rf", {"n_estimators": 400, "max_features": 0.3})
    assert u_sqrt == pytest.approx(400) and u_03 / u_sqrt == pytest.approx(40.5 / math.sqrt(135))        # about 3.5 times the cost
    assert plan.units(PLAN, "unknown_family", {"x": 3}) == 1.0


def test_the_fitted_line_goes_through_the_two_probes_and_never_has_a_negative_fixed_cost():
    assert plan.fit_line([(100, 10), (400, 40)]) == pytest.approx((0.0, 0.1))
    a, b = plan.fit_line([(100, 20), (200, 30)])
    assert (a, b) == pytest.approx((10.0, 0.1)) and plan.predict((a, b), 250) == pytest.approx(35.0)
    a2, b2 = plan.fit_line([(100, 5), (200, 30)])                       # the line would cross zero: scale through the origin instead
    assert a2 == 0.0 and b2 == pytest.approx((5 / 100 + 30 / 200) / 2)
    assert plan.fit_line([(1.0, 7.0), (1.0, 9.0)]) == (8.0, 0.0)         # equal units: the mean of the probes


def tiny_cfg():
    return {"candidates": [{"name": "a", "family": "a", "simplicity_rank": 1, "settings": [{"params": {"n": 1}, "tier": 1}, {"params": {"n": 2}, "tier": 1},
                                                                                        {"params": {"n": 3}, "tier": 2}]}],
            "scales": {"dev": {"fold_list": ["w1", "w2"], "seeds": 1}, "full": {"fold_list": ["w1", "w2", "w3", "w4"], "seeds": 1}}}


def test_stage_hours_for_a_contest_with_and_without_a_dev_scale():
    lines = {"a": {"dev": (0.0, 10.0), "full": (0.0, 100.0)}}
    e = plan.estimate_contest(tiny_cfg(), 1, lines, PLAN, config.load_project_config(), has_dev=True)
    # stage 1: (10 * 1 + 10 * 2) s per fold x 2 dev folds = 60 s. stage 2: 2 finalists x mean full (150 s) x 4 folds = 1200 s, plus the best candidate (150 s)
    # x 2 extra seeds x 4 folds = 1200 s -> 2400 s
    assert e["stage1_hours"] == pytest.approx(60 / 3600) and e["stage2_hours"] == pytest.approx(2400 / 3600) and e["settings"] == 2
    e2 = plan.estimate_contest(tiny_cfg(), 1, lines, PLAN, config.load_project_config(), has_dev=False)
    assert e2["stage1_hours"] == 0 and e2["stage2_hours"] == pytest.approx((100 + 200) * 4 / 3600)
    e3 = plan.estimate_contest(tiny_cfg(), 2, lines, PLAN, config.load_project_config(), has_dev=False)
    assert e3["stage2_hours"] == pytest.approx((100 + 200 + 300) * 4 / 3600)                        # Tier 2 adds the third setting


# ------------------------------------------------------------------------------------------------ the trimming order
def contests_and_lines():
    cfgs = {"window": config.load_contest_config("window"), "predictor": config.load_contest_config("predictor")}
    plan_cfg = config.load_project_config()["plan"]
    # one second per unit of every family at every scale: easy to count
    lines = {"window": {"gap_forest": {"dev": (0.0, 1.0), "full": (0.0, 1.0)}}, "predictor": {}}
    for c in cfgs["predictor"]["candidates"]:
        lines["predictor"][c["name"]] = {"dev": (1.0, 0.0), "full": (1.0, 0.0)}
    lines["window"] = {c["name"]: {"dev": (3600.0, 0.0), "full": (3600.0, 0.0)} for c in cfgs["window"]["candidates"]}
    return cfgs, lines, plan_cfg


def test_the_trim_order_is_applied_item_by_item_until_the_estimate_fits():
    cfgs, lines, plan_cfg = contests_and_lines()
    project = config.load_project_config()
    flags = {"window": True, "predictor": True}
    big = {**project, "time_budget_hours": {"stage1": 1e9, "stage2": 1e9}}
    r0 = plan.trim_to_budget(cfgs, lines, plan_cfg, big, flags)
    assert r0["items_applied"] == [] and r0["dropped"] == {} and r0["fits"] is True
    # window: each Tier-1 setting costs 1 h per fold at dev: 4 settings x 4 folds = 16 h stage 1 (the 180-day window left the grid: ROUNDS step 0, readings start on 2025-09-08).
    # Allow 12 h: the first item of the trim order, 180-day windows, drops nothing now, so the second, 90-day windows (1 setting), gives 12 h
    tight = {**project, "time_budget_hours": {"stage1": r0["before"]["stage1_hours"] - 4.0 + 1e-9, "stage2": 1e9}}
    r1 = plan.trim_to_budget(cfgs, lines, plan_cfg, tight, flags)
    assert r1["items_applied"] == ["windows_180_days", "windows_90_days"] and [d["params"]["window_days"] for d in r1["dropped"]["window"]] == [90] and r1["fits"]
    assert r1["after"]["stage1_hours"] == pytest.approx(r0["before"]["stage1_hours"] - 4.0)
    # an impossible budget applies every item and still reports it does not fit
    none = {**project, "time_budget_hours": {"stage1": 0.0, "stage2": 0.0}}
    r2 = plan.trim_to_budget(cfgs, lines, plan_cfg, none, flags)
    assert r2["items_applied"] == project["trim_order"] and r2["fits"] is False
    kept = {(d["candidate"]) for d in r2["dropped"]["predictor"]}
    assert {"random_forest"} <= kept and "windows" not in str(r2["dropped"]["predictor"])
    sgd = [s for s in expand_grid(cfgs["predictor"]) if s.candidate_name == "sgd" and s.tier == 1]
    dropped_sgd = [d for d in r2["dropped"]["predictor"] if d["candidate"] == "sgd"]
    assert len(dropped_sgd) == len(sgd) - 1                                           # only the first Tier-1 setting of SGD stays


def test_trimmed_settings_move_to_tier_2_in_the_config_copy_and_the_yaml_is_untouched(tmp_path):
    cfg = config.load_contest_config("window")
    paths.get_trim_path().parent.mkdir(parents=True, exist_ok=True)
    paths.get_trim_path().write_text(json.dumps({"window": [{"candidate": cfg["candidates"][0]["name"], "params": next(s.params for s in expand_grid(cfg) if s.params.get("window_days") == 90 and s.tier == 1)}]}))
    trimmed = plan.apply_trim("window", cfg)
    assert sum(s.tier == 1 for s in expand_grid(trimmed)) == sum(s.tier == 1 for s in expand_grid(cfg)) - 1
    assert sum(s.tier == 1 for s in expand_grid(config.load_contest_config("window"))) == sum(s.tier == 1 for s in expand_grid(cfg))


# ------------------------------------------------------------------------------------------------ run order
def test_run_order_has_the_studies_first_then_the_contests_in_the_order_of_the_prompt():
    names = [e["contest"] for e in config.load_project_config()["run_order"]]
    assert names[:2] == ["issue_b", "issue_b2"]                                              # 28 Oct 2026: the two Issue B rounds run first, each with its own recipe
    assert names[2:4] == ["gap", "window"]
    ordered = ["metric_detectors", "log_detectors", "fusion", "predictor", "addons", "learning_curve", "a_plus_b", "calibration", "lists", "macs", "extras",
               "label_classifier", "fix_classifier", "issue_type", "vectordb", "retrieval", "duplicates", "kg", "variants"]
    assert [n for n in names if n in ordered] == ordered and names[-1] == "variants"
    for e in config.load_project_config()["run_order"]:
        assert e["kind"] in steps.KINDS


# ------------------------------------------------------------------------------------------------ status, doctor, audit on the toy contest
@pytest.fixture()
def toy(monkeypatch):
    monkeypatch.setattr(steps, "spec_of", lambda name: {"contest": name, "kind": "generic"})
    runner = make_runner("t1")
    firsts = steps.first_settings(runner)
    return runner, firsts


def test_audit_lists_a_job_with_no_row_and_passes_when_every_job_is_stored(toy):
    runner, firsts = toy
    runner.run_jobs(firsts[:2], "smoke", 1)
    rows = runner.store.compact()
    a = audit.check_jobs("toy", rows, 1)
    n_jobs = len(runner.folds_and_seeds("smoke")[0]) * len(runner.folds_and_seeds("smoke")[1])
    assert len(a["missing"]) == n_jobs * (len(firsts) - 2) and a["missing"][0]["candidate"] == firsts[2].candidate_name
    runner.run_jobs(firsts[2:], "smoke", 1)
    a2 = audit.check_jobs("toy", runner.store.compact(), 1)
    assert a2["missing"] == [] and a2["scales"]["smoke"]["expected_jobs"] == len(firsts) * n_jobs


def test_audit_checks_that_every_ok_row_is_complete_and_has_predictions(toy):
    runner, firsts = toy
    runner.run_jobs(firsts, "smoke", 1)
    rows = runner.store.compact()
    assert audit.check_rows("toy", rows)["bad_rows"] == []
    broken = rows.copy()
    ok_idx = broken.index[broken["status"] == "ok"][0]
    broken.loc[ok_idx, "metrics_json"] = ""
    bad = audit.check_rows("toy", broken)["bad_rows"]
    assert len(bad) == 1 and "metrics_json" in bad[0]["problem"]
    key = broken.loc[broken.index[broken["status"] == "ok"][1], "key"]
    paths.get_prediction_path("toy", key).rename(paths.get_prediction_path("toy", key).with_suffix(".moved"))     # a moved file, nothing deleted
    assert any("no predictions" in b["problem"] for b in audit.check_rows("toy", rows)["bad_rows"])


def test_audit_traces_a_winner_to_stored_rows(toy):
    runner, firsts = toy
    runner.run_jobs(firsts, "smoke", 1)
    rows = runner.store.compact()
    selector.build_winner("toy", rows, "smoke", runner.rules)
    assert audit.check_winners("toy", rows)["winner_problems"] == []
    f = paths.get_results_dir("toy") / "winner_dev.json"
    f.write_text(json.dumps({"winner": {"candidate": "toy_lr", "setting": {"x": 1}}}))
    problems = audit.check_winners("toy", rows)["winner_problems"]
    assert problems and "no ok rows at scale dev" in problems[0]["problem"]
    full = paths.get_results_dir("toy") / "winner.json"
    full.write_text(json.dumps({"winner": {"candidate": "toy_lr", "setting": {"x": 1}}}))
    assert any(p["file"] == "winner.json" for p in audit.check_winners("toy", rows)["winner_problems"])


def test_doctor_lists_failed_and_missing_jobs_and_status_counts_them(toy):
    runner, firsts = toy
    runner.run_jobs(firsts[:1] + firsts[2:], "smoke", 1)                                  # leaves the second candidate out
    d = doctor.collect(["toy"])
    assert d["problems"] and any(f["candidate"] == "toy_failing" for f in d["failed"]) and d["missing"] and "make run" in doctor.render(d)
    st = status.collect(["toy"])
    t = st["contests"]["toy"]
    assert t["failed"] >= 1 and t["ok"] >= 1 and t["ok"] + t["failed"] + t["skipped"] <= t["expected"] and t["expected"] == len(firsts) * len(runner.folds_and_seeds("smoke")[0]) * len(runner.folds_and_seeds("smoke")[1]) and st["free_gb"] > 0
    assert "toy" in status.render(st)


def test_the_real_data_and_case_steps_wrote_their_counts_files():
    assert audit.check_counts()["counts_missing"] == []


def test_progress_file_merges_updates(tmp_path):
    progress.update("c1", state="running", mode="smoke")
    progress.update("c1", state="done", seconds=3.0)
    progress.update("c2", state="waiting")
    p = progress.read()
    assert p["c1"]["state"] == "done" and p["c1"]["mode"] == "smoke" and p["c1"]["seconds"] == 3.0 and p["c2"]["state"] == "waiting" and "updated" in p["c1"]


# ------------------------------------------------------------------------------------------------ the probe, the run loop, the smoke settings
def test_the_probe_runs_the_first_and_the_most_expensive_setting_and_stores_ordinary_rows(monkeypatch):
    from tests.toy.build import make_runner as toy_runner
    monkeypatch.setattr(steps, "spec_of", lambda name: {"contest": name, "kind": "generic", "dev": True})
    monkeypatch.setattr(steps, "make", lambda name, mode, provider=None, contest_cfg=None: toy_runner("probe", contest_cfg=contest_cfg))
    plan_cfg = {**config.load_project_config()["plan"], "units": {"toy_rf": {"trees": "n_estimators"}}, "probe_fold": "2026-W36"}
    m = plan.probe_contest("toy", plan_cfg, log=lambda *a: None)
    assert set(m["toy_rf"]) == {"dev", "full"}
    pts = sorted(m["toy_rf"]["full"])
    assert [p[0] for p in pts] == [10.0, 20.0] and all(t >= 0 for _, t, _ in pts)           # first setting (10 trees) and the most expensive Tier-1 one (20 trees)
    line = plan.fit_line([(u, t) for u, t, _ in pts])
    assert plan.predict(line, 10.0) == pytest.approx(pts[0][1], abs=1e-6) or line[0] >= 0
    from ew.contest.store import ResultStore
    rows = ResultStore("toy").load_rows()
    assert set(rows["stage"]) == {0} and set(rows["fold"]) == {"2026-W36"} and (rows[rows["candidate"] == "toy_rf"]["status"] == "ok").all()
    assert max(p for _, _, p in pts) > 0                                                     # peak memory is recorded


def test_run_loop_records_failed_and_stopped_contests_and_audits_after_each_one(monkeypatch, temp_root):
    calls = []

    def fake_run_one(name, mode, tier=1, log=print, max_seconds=None):
        calls.append(name)
        if name == "window":
            raise RuntimeError("boom")
        if name == "metric_detectors":
            return {"full": {"stopped": True}}
        return {"full": {"stopped": False}}
    monkeypatch.setattr(steps, "run_one", fake_run_one)
    monkeypatch.setattr(audit, "run", lambda only=None: {"ok": True, "checked": list(only or [])})
    from ew.orchestrate import run_all
    rec = run_all.run(tier=1)
    assert calls == ["issue_b", "issue_b2", "gap", "window", "metric_detectors"]              # the disk watchdog stop halts the whole run
    assert rec["halted_at"] == "metric_detectors" and rec["failed"] == ["window"] and rec["contests"]["gap"]["state"] == "done"
    assert "boom" in rec["contests"]["window"]["traceback"] and all("audit_ok" in v for v in rec["contests"].values())
    p = progress.read()
    assert p["window"]["state"] == "failed" and p["metric_detectors"]["state"] == "stopped" and p["gap"]["tier"] == 1
    assert "stopped at metric_detectors" in run_all.render(rec)


def test_tier_2_only_contests_are_left_out_of_tier_1(monkeypatch, temp_root):
    calls = []
    monkeypatch.setattr(steps, "run_one", lambda name, mode, tier=1, log=print, max_seconds=None: calls.append(name) or {})
    monkeypatch.setattr(audit, "run", lambda only=None: {"ok": True, "checked": []})
    from ew.orchestrate import run_all
    run_all.run(tier=1)
    assert "seq_detectors" not in calls and "extras" not in calls and "kg" in calls
    calls.clear()
    run_all.run(tier=2)
    assert "seq_detectors" in calls and "extras" in calls


def _names(sched):
    return [(e["contest"], t) for e, t in sched]


def test_schedule_tier_1_leaves_out_tier_2_contests_and_ends_with_variants():
    from ew.orchestrate import run_all
    run_order = config.load_project_config()["run_order"]
    one = _names(run_all.schedule(1))
    assert {t for _, t in one} == {1} and one[-1] == ("variants", 1)
    assert [n for n, _ in one] == [e["contest"] for e in run_order if int(e.get("tier_min", 1)) == 1 and e["kind"] != "variants"] + ["variants"]
    assert "seq_detectors" not in dict(one) and "extras" not in dict(one)


def test_schedule_tier_2_finishes_tier_1_first_and_runs_the_matched_sequence_detectors_after_every_other_contest():
    """AG8 decision 4: the matched sequence detectors run in Tier 2, after Tier 1 has finished, and variants come last."""
    from ew.orchestrate import run_all
    one, two = _names(run_all.schedule(1)), _names(run_all.schedule(2))
    assert two[:len(one)] == one                                            # the whole Tier-1 pass comes first
    second = [n for n, t in two if t == 2]
    assert second[-1] == "variants" and second.index("seq_detectors") > max(second.index(n) for n in dict(one) if n not in ("variants",))
    assert second.index("extras") > second.index("kg") and second.index("seq_detectors") < second.index("variants")
    assert [n for n, t in two if t == 2][:5] == ["issue_b", "issue_b2", "gap", "window", "metric_detectors"]
    assert dict(two)["seq_detectors"] == 2 and ("seq_detectors", 1) not in two
    only = _names(run_all.schedule(2, only=["seq_detectors", "kg"]))
    assert only == [("kg", 1), ("kg", 2), ("seq_detectors", 2)]


def test_the_run_goes_through_the_schedule_and_records_every_step(monkeypatch, temp_root):
    from ew.orchestrate import run_all
    calls = []
    monkeypatch.setattr(steps, "run_one", lambda name, mode, tier=1, log=print, max_seconds=None: calls.append((name, tier)) or {})
    monkeypatch.setattr(audit, "run", lambda only=None: {"ok": True, "checked": []})
    rec = run_all.run(tier=2, log=lambda *a: None)
    assert calls == _names(run_all.schedule(2)) and [(x["contest"], x["tier"]) for x in rec["steps"]] == calls
    assert rec["contests"]["seq_detectors"]["tier"] == 2 and rec["contests"]["gap"]["tier"] == 2          # the contest's latest step


def test_the_plan_output_says_where_the_matched_sequence_detectors_run():
    """The sentence is built from run_order and from population.label of the contest YAML, not typed in the code."""
    label = config.load_contest_config("seq_detectors")["population"]["label"]
    assert label == "restricted, matched, not served"
    text = plan.render({"before": {"stage1_hours": 1, "stage2_hours": 1}, "after": {"stage1_hours": 1, "stage2_hours": 1}, "budget": {"stage1": 8, "stage2": 6},
                        "per_contest_after": {}, "items_applied": [], "dropped": {}, "fits": True})
    assert f'seq_detectors ("{label}")' in text and "starts only after Tier 1 has finished" in text
    one = [l for l in text.splitlines() if l.startswith("run order, Tier 1")][0]
    assert "seq_detectors" not in one and one.endswith("kg, variants")
    two = [l for l in text.splitlines() if l.startswith("run order, Tier 2")][0]
    assert two.index("seq_detectors") < two.index("variants last") and "extras" in two


def test_plan_md_section_12_and_the_plan_output_carry_the_same_run_order_rule():
    from pathlib import Path
    plan_md = (paths.get_root() / "docs" / "PLAN.md").read_text()
    section = plan_md[plan_md.index("## 12. Running it"):plan_md.index("## 13. Decisions")]
    assert "matched sequence detectors" in section and '"restricted, matched, not served"' in section and "after Tier 1 has finished" in section
    assert "never enter A, A+B, the fusion or serving" in section


def test_the_smoke_settings_of_a_study_are_the_first_setting_and_its_reference():
    for name, first_key in (("gap", "gap_days"), ("window", "window_days"), ("learning_curve", None)):
        allv = expand_grid(config.load_contest_config(name))
        pick = steps.study_smoke_settings(allv)
        assert 1 <= len(pick) <= 2 and pick[0] is [s for s in allv if s.tier == 1][0]
        if len(pick) == 2:
            assert pick[1].reference
    gap = steps.study_smoke_settings(expand_grid(config.load_contest_config("gap")))
    assert gap[0].params["gap_days"] == 1 and gap[1].params == {"gap_days": 3, "design": "r1", "model": "reference"}
    assert steps.expected_settings("gap", "smoke", 1)[0].params == gap[0].params


def test_expected_settings_follow_the_recipes():
    ad = steps.expected_settings("addons", "smoke", 1)
    assert [s.params["with_group"] for s in ad] == [False, True] and {s.params["group"] for s in ad} == {"ledger_system_events"}
    assert steps.expected_settings("predictor", "full", 1) is None and steps.expected_settings("a_plus_b", "smoke", 1) is None
    assert len(steps.expected_settings("label_classifier", "full", 1)) == 270              # 267 of the first plan + 3 LightGBM settings (EXTENDED_GRIDS)
    assert len(steps.expected_settings("predictor", "dev", 1)) == 130                      # 87 of the first plan + 43 Tier 1 settings of the 14 added families
    assert {s.candidate_name for s in steps.expected_settings("predictor", "smoke", 1)} == {c["name"] for c in config.load_contest_config("predictor")["candidates"]}
    assert steps.folds_and_seeds(config.load_contest_config("predictor"), "smoke")["folds"] == ["2026-W38", "2026-W39"]
    assert steps.folds_and_seeds(config.load_contest_config("gap"), "smoke")["folds"] == ["2026-W39"]


def test_a_job_the_data_cannot_judge_is_stored_as_skipped_with_the_reason_not_as_a_failure(tmp_path):
    from ew.contest.candidate import Candidate, Skip
    runner = make_runner("skipper")
    class Shy(Candidate):
        def __init__(self):
            super().__init__("toy_lr", "shy", 1)

        def fit_score(self, train, valid, params, seed):
            raise Skip("one class only")
    runner.candidates["toy_lr"] = Shy()
    sets = [s for s in expand_grid(runner.contest_cfg) if s.candidate_name == "toy_lr" and s.tier == 1][:1]
    stats = runner.run_jobs(sets, "dev", 1, seeds=[0])
    rows = runner.store.compact()
    assert stats["failed"] == 0 and stats["skipped"] == len(rows) and (rows["status"] == "skipped").all()
    assert rows["reason_or_traceback"].str.startswith("not judged: one class only").all()


def test_a_fold_without_validation_rows_is_skipped_by_the_engine():
    import pandas as pd
    from tests.toy.provider import ToyDataProvider
    class Empty(ToyDataProvider):
        def get(self, scale, fold, variant=None):
            tr, va = super().get(scale, fold, variant)
            return tr, va.iloc[0:0]
    cfg = config.load_contest_config("toy")
    runner = make_runner("empty", provider=Empty(cfg["provider"]))
    sets = [s for s in expand_grid(runner.contest_cfg) if s.candidate_name == "toy_lr" and s.tier == 1][:1]
    runner.run_jobs(sets, "dev", 1, seeds=[0])
    rows = runner.store.compact()
    assert (rows["status"] == "skipped").all() and rows["reason_or_traceback"].str.contains("no rows to score").all()


def test_doctor_does_not_list_a_failed_row_of_a_job_that_is_no_longer_in_the_plan(toy):
    runner, firsts = toy
    runner.run_jobs(firsts, "smoke", 1)
    d = doctor.collect(["toy"])
    assert any(f["candidate"] == "toy_failing" for f in d["failed"]) and d["stale_failed"] == []
    # the same rows judged against a plan with other folds: the failed rows are stale, not current
    import ew.orchestrate.audit as A
    monkey = A.steps.folds_and_seeds
    A.steps.folds_and_seeds = lambda cfg, scale: {"folds": ["2026-W99"], "seeds": [0]}
    try:
        d2 = doctor.collect(["toy"])
    finally:
        A.steps.folds_and_seeds = monkey
    assert d2["failed"] == [] and len(d2["stale_failed"]) >= 1 and "no longer in the plan" in doctor.render(d2)
