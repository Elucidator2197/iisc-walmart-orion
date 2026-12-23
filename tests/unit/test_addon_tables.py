"""STEP 3C check 10e: the disk-health (SMART) and battery add-on groups: daily tables built from the raw pulls, read like any table group, a label-neutrality check, and the
"not served" mark. Synthetic raw files and the fixture store in a temporary root; the real raw files are not read."""

from __future__ import annotations

import gzip
import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import addons as AD
from ew.core import config, paths

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def _jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


@pytest.fixture()
def raw(tmp_path, monkeypatch):
    from tests.fixtures.store import make_store
    root = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root, n_pcs=30)
    names = info["names"]
    r = tmp_path / "orion"
    hy = lambda n, d, ct, st, ad: {"computer_name": n, "load_date": d, "check_type": ct, "status": st, "status_message": "x", "additional_data": ad}   # noqa: E731
    rows = [hy(names[0], "2026-08-24", "Hard Disk Bad Blocks", "Compliant", '{"badBlockCount":10,"badBlockPercent":0.5}'),
            hy(names[0], "2026-08-24", "SMART", "Non-Compliant", '{"smartErrors":3,"totalDiskErrors":7}'),
            hy(names[0], "2026-08-24", "SMART", "Non-Compliant", '{"smartErrors":3,"totalDiskErrors":7}'),               # the same row in a second pull below: counted once
            hy(names[1], "2026-08-25", "SMART", "Compliant", "not json"),
            hy(names[1], "2026-09-28", "SMART", "Non-Compliant", '{"smartErrors":99}')]                                    # after the frame cut-off: never read
    _jsonl(r / "hygiene_checks_daily_summary" / "2026-W35" / "fleet_uniform.jsonl.gz", rows[:3] + rows[3:4])
    _jsonl(r / "hygiene_checks_daily_summary" / "2026-W35" / "option_a.jsonl.gz", rows[1:2])
    _jsonl(r / "hygiene_checks_daily_summary" / "2026-W35" / "sep_incident_pull.jsonl.gz", [hy(names[2], "2026-08-24", "SMART", "Non-Compliant", '{"smartErrors":50}')])   # selected by tickets: never read
    _jsonl(r / "hygiene_checks_daily_summary" / "2026-W40" / "fleet_uniform.jsonl.gz", rows[4:5])                           # a locked week
    bat = lambda n, d, full, des, cyc: {"computer_name": n, "load_date": d, "battery_model": "m", "battery_cycle_count": cyc, "capacity_remaining": "x",   # noqa: E731
                                        "designed_capacity_mwh": des, "current_full_charge_capacity_mwh": full, "battery_condition": "Good"}
    _jsonl(r / "battery_daily_detail" / "2026-W35" / "fleet_uniform.jsonl.gz", [
        bat(names[0], "2026-08-24", "40000", "50000", "120"), bat(names[0], "2026-08-24", "30000", "50000", "200"),    # two batteries: lowest health, highest cycles
        bat(names[1], "2026-08-24", "Not Available in Tanium", "50000", "0"),                                           # a desktop
        bat(names[3], "2026-08-25", "25000", "50000", "10")])
    return {"root": root, "raw": r, "info": info, "tmp": tmp_path}


def _build(raw):
    from ew.data import addon_tables as T
    return T.build(raw_dir=raw["raw"], log=lambda *_: None, weeks=None)


def test_the_daily_tables_follow_the_earlier_definitions_and_read_only_unselected_pulls_up_to_the_cutoff(raw):
    done = _build(raw)
    assert done == {"hygiene_daily": ["2026-W35"], "battery_daily": ["2026-W35"]}                # the W40 week is not even listed
    keys = raw["info"]["keys"]
    h = pd.read_parquet(paths.get_features_dir() / "addon_tables" / "orion_raw__hygiene_daily" / "2026-W35.parquet").set_index(["pc_key", "date"])
    a = h.loc[(keys[0], pd.Timestamp("2026-08-24"))]
    assert a["hyg_disk_errors"] == 7 and a["hyg_smart_errors"] == 3 and a["hyg_bad_block_pct"] == 0.5
    assert a["hyg_noncompliant"] == 1                                                            # two identical rows (two pulls) are one check
    b = h.loc[(keys[1], pd.Timestamp("2026-08-25"))]
    assert b["hyg_noncompliant"] == 0 and np.isnan(b["hyg_smart_errors"])                        # text that is not JSON gives no number
    assert (keys[1], pd.Timestamp("2026-09-28")) not in h.index and keys[2] not in set(h.reset_index()["pc_key"])      # after the cut-off; a ticket-selected pull
    assert h.reset_index()["date"].max() <= pd.Timestamp("2026-09-27")
    t = pd.read_parquet(paths.get_features_dir() / "addon_tables" / "orion_raw__battery_daily" / "2026-W35.parquet").set_index(["pc_key", "date"])
    assert t.loc[(keys[0], pd.Timestamp("2026-08-24")), "bat_health_pct"] == pytest.approx(60.0)       # min(80, 60)
    assert t.loc[(keys[0], pd.Timestamp("2026-08-24")), "bat_cycles"] == 200
    assert np.isnan(t.loc[(keys[1], pd.Timestamp("2026-08-24")), "bat_health_pct"])             # a PC with no battery reading
    assert t.loc[(keys[3], pd.Timestamp("2026-08-25")), "bat_health_pct"] == pytest.approx(50.0)


def test_no_computer_name_reaches_the_written_files_and_a_week_file_is_never_overwritten(raw):
    _build(raw)
    for f in (paths.get_features_dir() / "addon_tables").rglob("*.parquet"):
        d = pd.read_parquet(f)
        assert list(d.columns)[:3] == ["pc_key", "date", "day"] and d["pc_key"].astype(str).str.startswith("pc_").all()
        assert not any(n in str(d.to_dict("list")) for n in raw["info"]["names"][:5])
    before = {f: f.stat().st_mtime_ns for f in (paths.get_features_dir() / "addon_tables").rglob("*.parquet")}
    assert _build(raw) == {"hygiene_daily": [], "battery_daily": []} and before == {f: f.stat().st_mtime_ns for f in before}


def test_a_week_after_the_last_allowed_week_is_refused(raw):
    from ew.data import addon_tables as T
    with pytest.raises(ValueError, match="never read"):
        T.build_week("hygiene_daily", "2026-W40", None, lambda n: n, raw["raw"])


def test_the_groups_read_the_built_tables_like_any_table_group_and_the_store_comes_first(raw):
    _build(raw)
    keys = raw["info"]["keys"]
    frame = pd.DataFrame({"pc_key": [keys[0], keys[1], keys[4]], "end_day": (pd.Timestamp("2026-08-30") - pd.Timestamp("1970-01-01")).days})
    X, names = AD.build_group(frame, 42, "health_smart")
    row = dict(zip(names, X[0]))
    assert row["health_smart__hyg_smart_errors__max"] == 3 and row["health_smart__days"] == 1
    assert names[-1] == "health_smart__days" and len(names) == 4 * 3 + 1
    assert AD.has_data(X, names).tolist() == [True, True, False] and np.isnan(X[2, 0])         # a PC with no row: NaN, zero days
    Xb, nb = AD.build_group(frame, 42, "health_battery")
    assert len(nb) == 2 * 3 + 1 and dict(zip(nb, Xb[0]))["health_battery__bat_health_pct__max"] == pytest.approx(60.0)
    d = paths.get_fleet_store() / "extra" / "orion_raw__hygiene_daily"                          # a store table of the same name would win
    d.mkdir(parents=True)
    assert AD.table_dir("orion_raw", "hygiene_daily") == d


def test_the_groups_are_in_the_contest_yaml_not_in_the_pool_and_their_settings_are_tier_1_as_the_plan_says():
    from ew.contest.grid import expand_grid
    cfg = config.load_contest_config("addons")
    assert set(AD.extra_groups()) == {"health_smart", "health_battery"} and not set(AD.extra_groups()) & set(AD.group_names())
    assert len(AD.group_names()) == 18 and AD.all_group_names()[-2:] == ["health_smart", "health_battery"]
    st = [s for s in expand_grid(cfg) if s.params["group"] in AD.extra_groups()]
    assert len(st) == 4 and all(s.tier == 1 for s in st) and {s.params["with_group"] for s in st} == {True, False}
    assert set(cfg["addons"]["not_served"]) == {"health_smart", "health_battery"}


# ------------------------------------------------------------------------------------------------------------------ label neutrality
def _frame(share1, share0, n=4000, seed=0, cov_effect=False):
    rng = np.random.RandomState(seed)
    label = (rng.rand(n) < 0.2).astype(int)
    cov = rng.choice([43, 30], n, p=[0.7, 0.3])
    p = np.where(label == 1, share1, share0)
    if cov_effect:                                                                               # coverage explains the gap: label 1 has more full-coverage rows, data follow coverage
        label = np.where(rng.rand(n) < np.where(cov == 43, 0.3, 0.05), 1, 0)
        p = np.where(cov == 43, 0.99, 0.5)
    has = rng.rand(n) < p
    f = pd.DataFrame({"week": "2026-W31", "label": label, "coverage": cov})
    return f, pd.DataFrame({"has_days": has, "has_values": has})


def test_a_gap_over_two_points_is_marked_and_a_gap_explained_by_coverage_is_matched_away():
    from ew.cases import addon_availability as AA
    f, fl = _frame(0.99, 0.90)
    t = AA.by_label_and_week(f, fl, 0.02)
    r = t[t.flag == "has_days"].iloc[0]
    assert r["exceeds"] and r["exceeds_after_matching"] and r["gap"] > 0.05
    f2, fl2 = _frame(0, 0, cov_effect=True)
    t2 = AA.by_label_and_week(f2, fl2, 0.02)
    r2 = t2[t2.flag == "has_days"].iloc[0]
    assert r2["exceeds"] and not r2["exceeds_after_matching"] and abs(r2["matched_gap"]) < 0.02 and r2["matched_label1_share"] == 1.0
    assert AA.verdict(t)["served"] is False and AA.verdict(t2)["served"] is True
    f3, fl3 = _frame(0.95, 0.95)
    r3 = AA.by_label_and_week(f3, fl3, 0.02).query("flag == 'has_days'").iloc[0]
    assert not r3["exceeds"] and r3["matched_gap"] == r3["gap"]


def test_the_neutrality_run_writes_the_csv_per_group(raw, tmp_path, monkeypatch):
    from ew.cases import addon_availability as AA
    _build(raw)
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    keys = raw["info"]["keys"]
    frame = pd.DataFrame({"pc_key": keys[:6] * 2, "week": ["2026-W35"] * 12, "label": [0, 1] * 6, "coverage": 43,
                          "end_day": (pd.Timestamp("2026-08-30") - pd.Timestamp("1970-01-01")).days})
    out = AA.run("health_smart", frame=frame, log=lambda *_: None)
    p = tmp_path / "res" / "eda" / "addons_health_smart_availability_by_label.csv"
    assert p.is_file() and set(pd.read_csv(p)["flag"]) == {"has_days", "has_values"} and len(out) == 2


# ------------------------------------------------------------------------------------------------------------------ the not-served mark
def test_a_group_that_fails_the_neutrality_check_is_reported_and_never_kept(monkeypatch, tmp_path):
    from ew.predictor import addon_contest as AC
    from ew.predictor import studies
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    pair = lambda base, w: {False: {"mean_metric": base, "fold_scores": {f"f{i}": base for i in range(4)}},                     # noqa: E731
                            True: {"mean_metric": base + w, "fold_scores": {f"f{i}": base + w for i in range(4)}}}
    table = [{"setting": {"group": g, "with_group": k}, **v[k]} for g, v in (("health_smart", pair(0.7, 0.05)), ("ledger_events", pair(0.7, 0.05))) for k in (False, True)]
    monkeypatch.setattr(AC.selector, "setting_table", lambda rows, scale, metric: table)
    monkeypatch.setattr(AC.selector, "evaluate_addon_rule", lambda b, w, g, f: (True, 0.05, 4))
    captured = {}
    monkeypatch.setattr(studies, "write_outcome", lambda c, s, body: captured.update(body) or body)
    AC.decide_addons("addons", pd.DataFrame(), "full", {"metric": "roc_auc", "addon": {"min_gain": 0.02, "folds_better": 3}})
    assert captured["kept"] == ["ledger_events"] and captured["not_served"] == ["health_battery", "health_smart"]
    assert captured["groups"]["health_smart"]["kept"] is False and "label gap" in captured["groups"]["health_smart"]["not_served"]
    assert captured["groups"]["health_smart"]["gain"] == 0.05                                    # still judged and reported
