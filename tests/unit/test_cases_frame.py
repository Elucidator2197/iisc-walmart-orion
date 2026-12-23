"""Unit tests on a tiny synthetic store: frame rules, healthy sampling by hash, purge, dev is a subset of full,
smoke slice, hash stability, and the locked weeks (PLAN 2.5, 2.6, 2.9). No real data is read."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.core import paths

VAL = FO.validation_weeks()

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


@pytest.fixture(scope="module")
def built(fixture_store):
    """full and dev frames of the synthetic store (default settings)."""
    s = FR.FrameSettings()
    full, st_full = FR.build_frame(P.scale_settings(s, "full"))
    dev, st_dev = FR.build_frame(P.scale_settings(s, "dev"))
    return {"full": full, "dev": dev, "st_full": st_full, "st_dev": st_dev, "tickets": FR.load_tickets(),
            "keys": fixture_store["keys"], "sparse": fixture_store["sparse"]}


def test_every_row_is_one_pc_on_one_day_with_a_unique_key(built):
    f = built["full"]
    assert len(f) > 500 and not f.duplicated(["pc_key", "ref_day"]).any()
    assert set(f["part"]) == {"sat", "v6"}


def test_saturday_design_weeks_5_to_34_and_ticket_days_for_v6(built):
    f = built["full"]
    sat = f[f["part"] == "sat"]
    assert (sat["ref_day"].dt.weekday == 5).all()                              # Saturday
    assert set(sat["week"]) == {f"2026-W{w:02d}" for w in range(5, 35)}
    v6 = f[f["part"] == "v6"]
    assert set(v6["week"]) <= {f"2026-W{w}" for w in range(35, 40)}
    t = built["tickets"].set_index("day")
    cases = v6[v6["label"] == 1]
    assert len(cases) > 0 and (cases["ref_day"].isin(built["tickets"]["day"])).all()   # ticket days


def test_label_is_a_device_health_ticket_within_the_horizon(built):
    f, t = built["full"], built["tickets"]
    t = t[t["link"].isin(["full name", "short name", "serial", "text name"]) & t["dh_v5"]]
    sat = f[f["part"] == "sat"].sample(300, random_state=0)
    for r in sat.itertuples():
        hits = t[(t["pc_key"] == r.pc_key) & (t["day"] >= r.ref_day) & (t["day"] <= r.ref_day + pd.Timedelta(days=13))]
        assert (len(hits) > 0) == (r.label == 1), (r.pc_key, r.ref_day)


def test_window_ends_three_days_before_the_reference_day_and_needs_seven_days(built):
    f = built["full"]
    assert ((f["ref_day"] - pd.to_timedelta(3, unit="D")).map(F.to_day) == f["end_day"]).all()
    assert (f["coverage"] >= 7).all()
    assert not set(f["pc_key"]) & built["sparse"]                              # PCs with 4 days of data never qualify
    dropped = sum(built["st_full"]["dropped_low_coverage"].values())
    assert dropped == built["st_full"]["rows_before_coverage"] - len(f)


def test_inputs_are_only_the_135_readings_plus_profile_no_ticket_field(built):
    f = built["full"]
    assert [c for c in f.columns if c in F.FEATURE_COLS] == F.FEATURE_COLS and len(F.FEATURE_COLS) == 135
    ticket_fields = {"short_description", "description", "close_notes", "close_code", "work_notes", "category", "number",
                     "cmdb_ci", "u_serial_number", "caller_id"}
    assert not ticket_fields & set(f.columns)
    assert not [c for c in f.columns if "users" in c]                         # the weekly device-users table is excluded


def test_healthy_pcs_are_chosen_by_hash_never_by_outcome(built):
    f, st = built["full"], built["st_full"]["saturday"]
    healthy = f[(f["part"] == "sat") & (f["label"] == 0)]
    for wk, g in healthy.groupby("week"):
        rate = st[wk]["rate"]
        assert all(FR.salted_u(p, "v6-sample") < rate for p in g["pc_key"])      # every sampled PC is under the hash cut
        assert np.allclose(g["weight"], 1.0 / rate)                              # weight = 1 / rate, saved with the row
    cases = f[(f["part"] == "sat") & (f["label"] == 1)]
    assert (cases["weight"] == 1.0).all()


def test_physical_damage_pcs_are_left_out(built):
    t = built["tickets"]
    dmg_hosts = set(t.loc[t["physical_damage"], "pc_key"])
    assert dmg_hosts
    f = built["full"]
    v6 = f[f["part"] == "v6"]
    assert not set(v6["pc_key"]) & dmg_hosts


def test_no_ticket_on_or_after_the_cutoff_enters(built):
    assert built["tickets"]["opened_at"].max() < FR.tickets_cutoff()
    assert built["full"]["label_end"].max() < FR.tickets_cutoff()


def test_purge_removes_answer_windows_that_reach_the_validation_week(built):
    f = built["full"]
    mon = FO.monday_of("2026-W36")
    expected = (f["part"] == "sat") & (f["label_end"] >= mon) & (f["week"] < "2026-W36")
    assert (f["purge_2026-W36"] == expected).all()
    assert set(f.loc[f["purge_2026-W36"], "week"]) == {"2026-W34"}              # only the last Saturday week reaches it
    tr, va = FO.fold_masks(f, "2026-W36")
    assert not (tr & va).any() and f.loc[tr, "week"].max() < "2026-W36"
    assert not f.loc[tr, "purge_2026-W36"].any() and tr.sum() == (f["week"] < "2026-W36").sum() - f["purge_2026-W36"].sum()


def test_training_weeks_are_strictly_before_the_validation_week(built):
    f = built["full"]
    for v in VAL:
        tr, va = FO.fold_masks(f, v)
        assert (f.loc[tr, "week"] < v).all() and (f.loc[va, "week"] == v).all()


def test_dev_is_a_subset_of_full_with_weights_recomputed(built):
    full, dev = built["full"], built["dev"]
    key = ["pc_key", "ref_day"]
    m = dev.merge(full, on=key, how="left", suffixes=("_dev", "_full"), indicator=True)
    assert (m["_merge"] == "both").all()                                        # dev is a subset of full
    assert dev["label"].sum() == full["label"].sum()                            # every case is kept
    assert len(dev) < len(full)
    early = m["week_dev"] < VAL[0]
    thinned = m[early & (m["label_dev"] == 0)]
    assert (thinned["weight_dev"] >= thinned["weight_full"]).all()              # fewer healthy rows, so each weighs more
    assert (thinned["weight_dev"] > thinned["weight_full"]).any()
    late = m[~early]
    assert np.allclose(late["weight_dev"], late["weight_full"])                 # validation weeks are not thinned
    for v in VAL:
        assert (dev["week"] == v).sum() == (full["week"] == v).sum()
    # dev healthy rows per case: 20 against 50 (up to the available PCs)
    wk = "2026-W10"
    cases = ((dev["week"] == wk) & (dev["label"] == 1)).sum()
    healthy = ((dev["week"] == wk) & (dev["label"] == 0)).sum()
    assert healthy <= 20 * cases + 1 and healthy > 0


def test_smoke_is_a_fixed_hash_slice_of_full(built, fixture_store):
    smoke = P.smoke_view(built["full"])
    assert set(smoke["pc_key"]) == {p for p in built["full"]["pc_key"].unique() if FR.salted_u(p, "smoke-slice") < 0.01}
    again = P.smoke_view(built["full"])
    assert smoke.equals(again)                                                  # fixed
    assert set(smoke["week"]) <= set(built["full"]["week"])


def test_frame_hash_is_stable_and_changes_with_any_setting(fixture_store):
    s = FR.FrameSettings()
    h = FR.frame_hash(s, "full")
    assert h == FR.frame_hash(FR.FrameSettings(), "full") and len(h) == 64
    assert FR.frame_hash(s, "dev") != h and FR.frame_hash(s, "smoke") != h
    assert FR.frame_hash(s.with_(window_days=30), "full") != h
    assert FR.frame_hash(s.with_(healthy_per_case=20), "full") != h
    assert FR.frame_hash(s.with_(design="all_saturday"), "full") != h
    assert P.FrameProvider().frame_hash("full") == h
    assert P.FrameProvider().frame_hash("full", {"gap_days": 1}) != h


def test_content_hash_ignores_row_order_and_detects_a_changed_label(built):
    f = built["full"]
    h = FR.content_hash(f)
    assert FR.content_hash(f.sample(frac=1.0, random_state=1)) == h
    g = f.copy()
    g.loc[g.index[0], "label"] = 1 - g.loc[g.index[0], "label"]
    assert FR.content_hash(g) != h


def test_provider_returns_train_and_validation_of_a_fold(built, fixture_store):
    prov = P.FrameProvider()
    train, valid = prov.get("full", "2026-W37")
    assert set(valid["week"]) == {"2026-W37"} and train["week"].max() < "2026-W37"
    assert all(c in train.columns for c in F.FEATURE_COLS + ["pc_key", "ref_day", "label", "weight"])


def test_locked_test_and_live_check_weeks_are_unreadable_until_the_freeze_marker(fixture_store):
    prov = P.FrameProvider()
    for wk in ("2026-W40", "2026-W41", "2026-W42", "2026-W43"):
        with pytest.raises(FO.LockedWeeksError):
            prov.get("full", wk)
        with pytest.raises(FO.LockedWeeksError):
            FR.load_tickets(first_week=5, last_week=int(wk[-2:]))
    with pytest.raises(FO.LockedWeeksError):
        FO.assert_day_readable(pd.Timestamp("2026-09-28"))
    FO.assert_day_readable(pd.Timestamp("2026-09-27"))                          # the last day of W39 is fine
    marker = paths.get_freeze_marker()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("frozen")
    try:
        FO.assert_readable(["2026-W40"])                                         # no longer raises
    finally:
        marker.unlink()                                                          # test file of this test only


def test_all_saturday_design_uses_saturdays_for_every_week(fixture_store):
    f, _ = FR.build_frame(FR.FrameSettings(design="all_saturday"), with_inputs=False)
    assert set(f["part"]) == {"sat"} and (f["ref_day"].dt.weekday == 5).all()
    assert set(f["week"]) == {f"2026-W{w:02d}" for w in range(5, 40)}


def test_other_variant_settings_change_the_rows(fixture_store):
    base, _ = FR.build_frame(FR.FrameSettings(), with_inputs=False)
    h7, _ = FR.build_frame(FR.FrameSettings(horizon_days=7), with_inputs=False)
    assert h7["label"].sum() <= base["label"].sum() and h7["label"].sum() < base["label"].sum() * 0.95
    mon, _ = FR.build_frame(FR.FrameSettings(reference_weekday="monday"), with_inputs=False)
    assert (mon[mon["part"] == "sat"]["ref_day"].dt.weekday == 0).all()


def test_fold_table_and_folds_json(built, tmp_path):
    f = built["full"]
    t = FO.fold_table(f)
    assert list(t["fold"]) == VAL and (t["valid_rows"] > 0).all() and (t["train_rows"] > t["valid_rows"]).all()
    rec = FO.write_folds_json(f, tmp_path / "folds.json")
    assert rec["locked_test_weeks"] == ["2026-W40", "2026-W41"]
