"""STEP 3C check 10f: the feature sets of the earlier fix study (the 363 `feature_set_rows`) as the board `*_device_extra` of the fix_classifier contest.

The daily extra metrics are built from synthetic raw files of a temporary data root; the case rows, the windows, the candidates and decide_fix run on synthetic tickets."""

from __future__ import annotations

import copy
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.classifiers import fix_extra as FX
from ew.classifiers import fix_old as FO
from ew.classifiers import fix_text as FT
from ew.contest.candidate import Skip
from ew.contest.grid import expand_grid
from ew.core import config, paths
from tests.fixtures.synthetic_checks import FakeStore, text_tables

CLASSES = ["Disk cleanup", "Restart / power cycle", "Driver / patch update", "Auto-cleared / monitoring"]
GAP, SPAN = 3, 42

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


@pytest.fixture(scope="module")
def cfg():
    return config.load_contest_config("fix_classifier")


@pytest.fixture(scope="module")
def es(cfg):
    return FX.settings(cfg["tickets"])


# ------------------------------------------------------------------------------------------------ the feature sets and the settings
def test_there_are_28_extra_metrics_in_8_groups_and_11_feature_sets_in_the_order_of_the_earlier_study(es):
    assert len(FX.metrics(es)) == 28 and len(es["groups"]) == 8 and set(es["bad_low"]) == {"bat_health_pct", "wifi_signal"}
    fs = FX.feature_sets(es)
    assert [v["label"] for v in fs.values()][:3] == ["Base (15 metrics, current)", "Base + all extra tables", "Extra tables only"] and len(fs) == 11
    assert len(FX.input_columns("base", es)) == 135
    assert len(FX.input_columns("extra_only", es)) == 28 * 9 and len(FX.input_columns("base_all_extra", es)) == 135 + 28 * 9
    assert len(FX.input_columns("base_battery", es)) == 135 + 2 * 9
    assert FX.input_columns("base_wifi", es)[-9:] == [f"x_wifi_signal_{s}" for s in F.STATS]
    with pytest.raises(ValueError):
        FX.input_columns("nope", es)


def test_the_contest_has_353_feature_set_settings_all_tier_2_marked_v4_v5_in_families_of_their_own(cfg):
    st = [s for s in expand_grid(cfg) if s.candidate_name.endswith("_device_extra")]
    assert len(st) == 353 and all(s.tier == 2 for s in st)
    assert Counter(s.candidate_name for s in st) == {"tel_similarity_knn_device_extra": 220, "tel_class_prior_device_extra": 1, "tel_logistic_device_extra": 44, "tel_random_forest_device_extra": 44,
                                                      "tel_hist_gb_device_extra": 44}
    assert all(s.family == s.candidate_name.replace("tel_similarity_knn", "tel_similarity") for s in st)
    sets = Counter(s.params.get("feature_set") for s in st)
    assert sets.pop(None) == 1 and set(sets.values()) == {32} and set(sets) == set(FX.feature_sets(FX.settings(cfg["tickets"])))      # 11 sets x (20 + 12 settings) + the floor
    blends = Counter(s.params["prior_blend"] for s in st if "prior_blend" in s.params)
    assert blends == {0: 88, 0.2: 88, 0.4: 88, 0.6: 88}


# ------------------------------------------------------------------------------------------------ building the daily values from raw files
def jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def raw_tree(root: Path, names):
    base = root / "orion"
    a, b = names[0], names[1]
    d1, d2 = "2026-08-20", "2026-08-21"
    jsonl(base / "device_performance_category_daily_detail" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "performance_key": "Boot Time Score", "health_status": "Poor"},
        {"computer_name": a, "load_date": d1, "performance_key": "Boot Time Score", "health_status": "Good"},
        {"computer_name": a, "load_date": d1, "performance_key": "WiFi Signal Score", "health_status": "Fair"}])
    jsonl(base / "hygiene_checks_daily_summary" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "status": "Non-Compliant", "additional_data": json.dumps({"smartErrors": "3", "totalDiskErrors": "10", "badBlockPercent": "0.5"})},
        {"computer_name": a, "load_date": d1, "status": "Compliant", "additional_data": "not json"}])
    jsonl(base / "battery_daily_detail" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "battery_cycle_count": "300", "designed_capacity_mwh": "50000", "current_full_charge_capacity_mwh": "40000"},
        {"computer_name": a, "load_date": d1, "battery_cycle_count": "310", "designed_capacity_mwh": "50000", "current_full_charge_capacity_mwh": "45000"}])
    jsonl(base / "system_events_daily_log" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d2, "time_created": "2026-08-20T10:00:00", "level": "Error", "source": "Microsoft-Windows-StorDiag", "event_id": "507"},
        {"computer_name": a, "load_date": d2, "time_created": "2026-08-20T10:00:00", "level": "Error", "source": "Microsoft-Windows-StorDiag", "event_id": "507"},       # the same event twice: counted once
        {"computer_name": a, "load_date": d2, "time_created": "2026-08-20T11:00:00", "level": "Error", "source": "Microsoft-Windows-StorDiag", "event_id": "507"},
        {"computer_name": a, "load_date": d2, "time_created": "2026-08-20T12:00:00", "level": "Critical", "source": "Microsoft-Windows-Kernel-Power", "event_id": "41"}])
    jsonl(base / "application_performance_daily_summary" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "application_name": "app1", "metric_name": "Daily Application Crashes", "metric_value": "2"},
        {"computer_name": a, "load_date": d1, "application_name": "app2", "metric_name": "Daily Application Crashes", "metric_value": "1"},
        {"computer_name": a, "load_date": d1, "application_name": "app3", "metric_name": "Daily Application Crashes", "metric_value": "0"},
        {"computer_name": a, "load_date": d1, "application_name": "app1", "metric_name": "Average Daily Memory", "metric_value": "512 MB"}])
    jsonl(base / "wireless_network_daily_detail" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "ssid": "corp", "signal_strength": "60"}, {"computer_name": a, "load_date": d1, "ssid": ":Wired:", "signal_strength": "10"}])
    jsonl(base / "device_driver_errors_daily_detail" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "driver_id": "drvA"}, {"computer_name": a, "load_date": d1, "driver_id": "[no results]"}, {"computer_name": a, "load_date": d1, "driver_id": "drvB"}])
    jsonl(base / "top_process_metric_daily_detail" / "2026-W34" / "option_a.jsonl.gz", [
        {"computer_name": a, "load_date": d1, "metric_category": "Avg CPU Kernel", "metric": "12.5"}, {"computer_name": a, "load_date": d1, "metric_category": "Avg CPU Kernel", "metric": "20"}])
    jsonl(base / "battery_daily_detail" / "2026-W40" / "option_a.jsonl.gz", [                                     # a day after the cut-off: never read
        {"computer_name": b, "load_date": "2026-10-05", "battery_cycle_count": "1", "designed_capacity_mwh": "1", "current_full_charge_capacity_mwh": "1"}])
    return base


def test_the_daily_values_follow_the_rules_of_the_earlier_code_and_nothing_after_the_cutoff_is_read(tmp_path, monkeypatch, es):
    from tests.fixtures.store import make_store
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    info = make_store(tmp_path / "data", n_pcs=30)
    names, keys = info["names"], info["keys"]
    raw = raw_tree(tmp_path, [names[0].upper() + ".corp.example", names[1]])
    part = FX.build(keys[:3], es, raw_dir=raw, out_dir=tmp_path / "fx", log=lambda *_: None)
    d = pd.read_parquet(part).set_index(["pc_key", "date"])
    r1, r2 = d.loc[(keys[0], pd.Timestamp("2026-08-20"))], d.loc[(keys[0], pd.Timestamp("2026-08-21"))]
    assert r1["cat_boot"] == 2 and r1["cat_wifi"] == 1 and np.isnan(r1["cat_logon"])                     # the worst status of the day (poor 2), a category not reported is missing
    assert r1["hyg_smart_errors"] == 3 and r1["hyg_disk_errors"] == 10 and r1["hyg_bad_block_pct"] == 0.5 and r1["hyg_noncompliant"] == 1
    assert r1["bat_health_pct"] == pytest.approx(80.0) and r1["bat_cycles"] == 310                         # the lowest health of the day, the highest cycle count
    assert r1["app_crashing_apps"] == 2 and r1["app_max_mem"] == 512 and r1["wifi_signal"] == 60 and r1["drv_errors"] == 2 and r1["proc_max_kernel"] == 20
    assert r2["sys_storage_err"] == 2 and r2["sys_unexpected_shutdown"] == 1 and r2["sys_errors_total"] == 3 and r2["sys_whea"] == 0      # events counted by identity
    assert np.isnan(r2["cat_boot"]) and np.isnan(r2["bat_health_pct"])                                   # a metric of a table with no row that day is missing, not 0
    assert keys[1] not in set(d.reset_index()["pc_key"])                                                  # the only row of the second PC is after the cut-off
    assert len(d) == 2


def test_load_daily_builds_only_the_pcs_not_asked_for_before(tmp_path, monkeypatch, es):
    from tests.fixtures.store import make_store
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    info = make_store(tmp_path / "data", n_pcs=30)
    raw = raw_tree(tmp_path, [info["names"][0], info["names"][1]])
    calls = []
    real = FX.build
    monkeypatch.setattr(FX, "build", lambda pcs, es_, **kw: calls.append(list(pcs)) or real(pcs, es_, raw_dir=raw, log=lambda *_: None, **kw))
    out = tmp_path / "fx"
    a = FX.load_daily(info["keys"][:2], es, out_dir=out)
    b = FX.load_daily(info["keys"][:2], es, out_dir=out)                                                   # nothing new to build
    c = FX.load_daily(info["keys"][1:4], es, out_dir=out)                                                  # one new PC
    assert [len(x) for x in calls] == [2, 2] and calls[1] == sorted(info["keys"][2:4]) and len(a) == len(b) == 2 and len(c) == 0 + len(c)
    assert set(c["pc_key"]) <= set(info["keys"][1:4])


def test_the_builder_refuses_a_cutoff_in_the_locked_weeks(tmp_path, monkeypatch, es):
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    with pytest.raises(Exception):
        FX.build(["pc_x"], es, raw_dir=tmp_path, out_dir=tmp_path / "fx", last_day="2026-10-10")


# ------------------------------------------------------------------------------------------------ windows of the case rows
def daily_frame(es, pcs, end, n=10, level=1.0, skip=()):
    ml = FX.metrics(es)
    rows = []
    for pc in pcs:
        if pc in skip:
            continue
        for k in range(n):
            rows.append({"pc_key": pc, "date": pd.Timestamp("1970-01-01") + pd.Timedelta(days=end - k), **{m: level for m in ml}})
    return pd.DataFrame(rows)


def test_a_window_summarises_the_days_up_to_the_end_and_a_pc_without_data_has_none(es):
    end = F.to_day(pd.Timestamp("2026-09-01"))
    ml = FX.metrics(es)
    d = daily_frame(es, ["p1"], end, n=5)
    d.loc[d["date"] == pd.Timestamp("1970-01-01") + pd.Timedelta(days=end), "bat_health_pct"] = 70.0       # the last day
    d = pd.concat([d, pd.DataFrame([{"pc_key": "p1", "date": pd.Timestamp("1970-01-01") + pd.Timedelta(days=end + 1), **{m: 99.0 for m in ml}}])], ignore_index=True)       # a day after the end: ignored
    X, cov = FX.window_matrix(d, ["p1", "p2"], [end, end], SPAN, es)
    assert X.shape == (2, 28 * 9) and list(cov) == [5, 0] and np.isnan(X[1]).all()
    cols = FX.columns_of(ml)
    assert X[0, cols.index("x_bat_health_pct_max")] == 70.0 and X[0, cols.index("x_bat_health_pct_min")] == 1.0 and X[0, cols.index("x_bat_health_pct_last")] == 70.0 and X[0, cols.index("x_cat_boot_mean")] == 1.0


def test_attach_uses_the_case_row_of_a_training_ticket_and_the_own_row_of_a_validation_ticket(es):
    tr, va = tickets_with_extra_ids()
    end_tr = F.to_day(pd.Timestamp("2026-09-01")) - GAP
    d = daily_frame(es, ["t0", "v0"], end_tr, n=4, level=2.0)
    ta, vaa = FX.attach(tr, va, es, daily=d, gap=GAP, span=SPAN)
    assert ta["has_extra"].tolist()[:2] == [True, False] and bool(vaa["has_extra"].iloc[0]) and not vaa["has_extra"].iloc[1:].any()
    assert ta.loc[0, "x_cat_boot_mean"] == 2.0 and np.isnan(ta.loc[1, "x_cat_boot_mean"])
    assert len(FX.columns_of(FX.metrics(es))) == 252 and set(FX.columns_of(FX.metrics(es))) <= set(ta.columns) & set(vaa.columns)
    tr2 = tr.copy()
    tr2.loc[0, "has_telemetry"] = False                                                                    # a ticket without a case row has no window
    assert not FX.attach(tr2, va, es, daily=d, gap=GAP, span=SPAN)[0]["has_extra"].iloc[0]


def tickets_with_extra_ids():
    tr, va, _ = text_tables(n_train=6, n_valid=3)
    tr["case_pc_key"] = [f"t{i}" for i in range(len(tr))]
    tr["case_ref_day"] = pd.Timestamp("2026-09-01")
    va["pc_key"] = [f"v{i}" for i in range(len(va))]
    va["ref_day"] = pd.Timestamp("2026-09-01")
    return tr, va


# ------------------------------------------------------------------------------------------------ the candidates on synthetic tickets
def tickets(es, informative=True):
    """Synthetic tickets whose class shows in the extra metrics only (the 135 core inputs are noise); the last 12 validation PCs have no extra data."""
    tr, va, classes = text_tables(n_train=200, n_valid=60)
    mapping = dict(zip(classes, CLASSES))
    rng = np.random.RandomState(7)
    end = F.to_day(pd.Timestamp("2026-09-01")) - GAP
    for t in (tr, va):
        t["resolution"] = t["resolution"].map(mapping)
        t["ref_day"] = pd.Timestamp("2026-09-01")
    tr["case_pc_key"], va["pc_key"] = [f"t{i}" for i in range(len(tr))], [f"v{i}" for i in range(len(va))]
    tr["case_ref_day"] = pd.Timestamp("2026-09-01")
    ml = FX.metrics(es)
    rows = []
    for t, pcol in ((tr, "case_pc_key"), (va, "pc_key")):
        for pc, res in zip(t[pcol], t["resolution"]):
            if pc in {f"v{i}" for i in range(48, 60)}:
                continue
            ci = CLASSES.index(res)
            for k in range(6):
                v = {m: rng.randn() * 0.3 for m in ml}
                if informative:
                    v["sys_storage_err"] += 4.0 * (ci == 0) + 2.0 * (ci == 1)
                    v["hyg_smart_errors"] += 4.0 * (ci == 2)
                rows.append({"pc_key": pc, "date": pd.Timestamp("1970-01-01") + pd.Timedelta(days=end - k), **v})
    return tr, va, pd.DataFrame(rows)


def cand(cfg, name, monkeypatch, daily):
    c = copy.deepcopy(cfg)
    c["tickets"]["min_class_cases"] = 5
    fam = next(x["family"] for x in c["candidates"] if x["name"] == name)
    monkeypatch.setattr(FX, "load_daily", lambda pcs, es_, **kw: daily)
    FO._CACHE.clear()
    return FT.FixCandidate(name, fam, 1, c, store=FakeStore())


def test_the_extra_metrics_help_a_classifier_that_could_not_know_the_fix_from_the_core_inputs(cfg, es, monkeypatch):
    tr, va, daily = tickets(es)
    base_p = {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": None, "prior_blend": 0}
    c = cand(cfg, "tel_random_forest_device_extra", monkeypatch, daily)
    _, m_base, r_base = c.fit_score(tr, va, {**base_p, "feature_set": "base"}, 0)
    preds, m_extra, r_extra = c.fit_score(tr, va, {**base_p, "feature_set": "extra_only"}, 0)
    assert m_extra["scope"] == m_base["scope"] == "device_extra" and m_extra["n_classes"] == 3
    assert m_extra["n_valid_tickets"] == m_base["n_valid_tickets"] and m_extra["n_valid_tickets"] < 60 - 12 + 1       # the same tickets for every feature set; the 12 without data are not scored, nor the one outside device scope
    assert m_extra["top1"] > m_base["top1"] + 0.2 and m_extra["top1"] > 0.7                                 # the class is in the extra metrics only
    assert r_extra["feature_set"] == "extra_only" and r_extra["n_inputs"] == 252 and r_base["n_inputs"] == 135 and r_extra["scope"] == "device_extra"
    assert len(preds) == m_extra["n_valid_tickets"]


@pytest.mark.parametrize("name,params", [
    ("tel_similarity_knn_device_extra", {"sim": "nca", "n": 10, "k": 3, "weighting": "uniform", "prior_blend": 0, "feature_set": "base_all_extra"}),
    ("tel_similarity_knn_device_extra", {"sim": "manhattan", "k": 10, "weighting": "similarity", "prior_blend": 0.2, "feature_set": "base_system_event_log"}),
    ("tel_similarity_knn_device_extra", {"sim": "importance", "k": 10, "weighting": "similarity", "prior_blend": 0.4, "feature_set": "base_disk_hygiene_smart"}),
    ("tel_similarity_knn_device_extra", {"sim": "rf", "leaf": 5, "k": 20, "weighting": "similarity", "prior_blend": 0.6, "feature_set": "extra_only"}),
    ("tel_logistic_device_extra", {"C": 0.1, "class_weight": "balanced", "prior_blend": 0, "feature_set": "base_battery"}),
    ("tel_hist_gb_device_extra", {"learning_rate": 0.05, "max_depth": 3, "prior_blend": 0.2, "feature_set": "base_wifi"}),
    ("tel_class_prior_device_extra", {}),
])
def test_every_method_of_the_panel_scores_through_fit_score(cfg, es, monkeypatch, name, params):
    tr, va, daily = tickets(es)
    preds, m, resolved = cand(cfg, name, monkeypatch, daily).fit_score(tr, va, params, 0)
    assert len(preds) == m["n_valid_tickets"] > 0 and 0 <= m["top1"] <= m["top3"] <= 1 and m["scope"] == "device_extra"
    assert resolved["scope"] == "device_extra" and resolved["feature_set"] == params.get("feature_set", "base") and len(resolved) > len(params)


def test_a_validation_set_without_extra_data_is_not_judged(cfg, es, monkeypatch):
    tr, va, daily = tickets(es)
    daily = daily[~daily["pc_key"].str.startswith("v")]
    with pytest.raises(Skip):
        cand(cfg, "tel_logistic_device_extra", monkeypatch, daily).fit_score(tr, va, {"C": 0.1, "class_weight": "balanced", "prior_blend": 0, "feature_set": "base"}, 0)


def test_the_floor_method_and_the_methods_score_the_same_tickets(cfg, es, monkeypatch):
    tr, va, daily = tickets(es)
    _, a, _ = cand(cfg, "tel_class_prior_device_extra", monkeypatch, daily).fit_score(tr, va, {}, 0)
    _, b, _ = cand(cfg, "tel_logistic_device_extra", monkeypatch, daily).fit_score(tr, va, {"C": 0.1, "class_weight": "balanced", "prior_blend": 0, "feature_set": "base_battery"}, 0)
    assert a["n_valid_tickets"] == b["n_valid_tickets"] and a["reference_top3"] == b["reference_top3"]


# ------------------------------------------------------------------------------------------------ decide_fix
RULES = {"metric": "f1_macro", "margin": 0.006, "switching": {"min_gain": 0.008, "folds_better": 3}}


def rows(spec):
    out = []
    for cand_, f1, t3, ref3 in spec:
        for fold in ("2026-W36", "2026-W37", "2026-W38", "2026-W39"):
            out.append({"key": f"{cand_}{fold}", "candidate": cand_, "family": cand_, "scale": "full", "status": "ok", "fold": fold, "seed": 0, "stage": 1, "tier": 1, "frame_hash": "h", "code_hash": "c",
                        "params_json": json.dumps({"setting": {"x": cand_}, "reference": cand_ == "most_common_fix", "simplicity_rank": 1 if cand_ == "most_common_fix" else 2}),
                        "metrics_json": json.dumps({"f1_macro": f1, "top3": t3, "reference_top3": ref3})})
    return pd.DataFrame(out)


def test_the_feature_set_board_has_its_own_floor_and_winner_and_never_wins_the_contest():
    r = rows([("most_common_fix", 0.10, 0.80, 0.80), ("text_logistic", 0.35, 0.90, 0.80), ("tel_logistic_device", 0.90, 0.95, 0.99), ("tel_random_forest_device_extra", 0.70, 0.97, 0.95),
              ("tel_logistic_device_extra", 0.95, 0.90, 0.95)])
    body = json.loads(FT.decide_fix("fix_classifier", r, "full", RULES).read_text())
    assert body["winner"]["candidate"] == "text_logistic" and {s["candidate"] for s in body["settings"]} == {"most_common_fix", "text_logistic"}
    assert {s["candidate"] for s in body["device_scope"]["settings"]} == {"tel_logistic_device"}
    ex = body["device_extra_scope"]
    assert ex["top3_floor"] == pytest.approx(0.95) and ex["winner"]["candidate"] == "tel_random_forest_device_extra"
    assert {s["candidate"]: s["passes_floor"] for s in ex["settings"]} == {"tel_random_forest_device_extra": True, "tel_logistic_device_extra": False}
    assert "device_extra_scope_note" in body


def test_without_feature_set_rows_the_outcome_has_no_such_board():
    body = json.loads(FT.decide_fix("fix_classifier", rows([("most_common_fix", 0.1, 0.8, 0.8), ("text_logistic", 0.3, 0.9, 0.8)]), "full", RULES).read_text())
    assert body["device_extra_scope"] is None and body["device_scope"] is None
