"""Gate G2 (cases): frame size and fold sizes exactly as in the plan, the new frame equal to the one the old code built,
and the seven no-leak tests of PLAN 2.9. Real data, read only (the frame files are written to data/cases/)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import compare as CMP
from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import labels as LB
from ew.cases import link as LK
from ew.cases import provider as P
from ew.contest.store import FrameHashMismatch, ResultStore
from ew.core import config, paths

CHECK = config.load_section("frame")["frame_check"]
VAL = FO.validation_weeks()


@pytest.fixture(scope="module")
def frame():
    return P.ensure_frame(FR.FrameSettings(), "full")


# ---------------------------------------------------------------------------------------------- sizes
def test_g2_frame_size(frame):
    assert len(frame) == CHECK["rows"] == 485056
    assert int(frame["label"].sum()) == CHECK["cases"] == 9636
    assert not frame.duplicated(["pc_key", "ref_day"]).any()


def test_g2_fold_sizes_are_the_plan_table(frame):
    t = FO.fold_table(frame).set_index("fold")
    for v in VAL:
        exp = CHECK["folds"][v]
        got = t.loc[v]
        assert (int(got["train_rows"]), int(got["train_cases"]), int(got["valid_rows"]), int(got["valid_cases"])) == \
            (exp["train_rows"], exp["train_cases"], exp["valid_rows"], exp["valid_cases"]), v


def test_g2_the_new_frame_equals_the_one_the_old_code_built(frame):
    """STEP 3C: the old code's frame was a cache in _archive that no longer exists, so no test reads it. The comparison made against it while it existed is recorded in
    data/cases/frame_comparison_R1.json (every difference 0, 485,056 rows on both sides); this test holds the present frame to that record: the same size and case count, and the
    same content hash (keys, labels, weights) as the hashes file saved with it."""
    res = json.loads((paths.get_cases_dir() / "frame_comparison_R1.json").read_text())
    assert res["keys_only_in_new"] == res["keys_only_in_old"] == 0
    assert res["label_differences"] == res["weight_differences_over_1e-9"] == res["week_differences"] == res["part_differences"] == 0
    assert res["input_nan_pattern_differences"] == 0 and res["max_abs_input_difference"] == 0.0
    assert all(v == 0 for k, v in res.items() if k.startswith("purge_"))
    assert res["rows_new"] == res["rows_old"] == res["keys_in_both"] == len(frame) == CHECK["rows"] == 485056
    assert res["cases_new"] == res["cases_old"] == int(frame["label"].sum()) == CHECK["cases"] == 9636
    saved = json.loads(paths.get_frame_hashes_path().read_text())
    assert saved["content_hash"]["full"] == FR.content_hash(frame)


def test_g2_hashes_are_stable_and_saved_per_scale(frame):
    saved = json.loads(paths.get_frame_hashes_path().read_text())
    s = FR.FrameSettings()
    for scale in ("smoke", "dev", "full"):
        assert saved["frame_hash"][scale] == FR.frame_hash(P.scale_settings(s, scale), scale)
        assert saved["frame_hash"][scale] == P.FrameProvider().frame_hash(scale)
    assert len(set(saved["frame_hash"].values())) == 3
    assert saved["content_hash"]["full"] == FR.content_hash(frame)


# ---------------------------------------------------------------------------------------------- scales
def test_g2_dev_is_a_subset_of_full_with_every_case_and_unthinned_validation_weeks(frame):
    dev = P.ensure_frame(FR.FrameSettings(), "dev")
    m = dev.merge(frame, on=["pc_key", "ref_day"], how="left", suffixes=("_dev", "_full"), indicator=True)
    assert (m["_merge"] == "both").all()
    assert int(dev["label"].sum()) == 9636 and len(dev) < len(frame)
    for v in VAL:
        assert (dev["week"] == v).sum() == (frame["week"] == v).sum()                  # validation rows are NOT thinned
    early = m["week_dev"] < VAL[0]
    thin = m[early & (m["label_dev"] == 0)]
    assert (thin["weight_dev"] >= thin["weight_full"] - 1e-12).all() and (thin["weight_dev"] > thin["weight_full"]).any()
    assert np.allclose(m.loc[~early, "weight_dev"], m.loc[~early, "weight_full"])


def test_g2_smoke_is_a_fixed_one_percent_of_pcs(frame):
    smoke = P.ensure_frame(FR.FrameSettings(), "smoke")
    pcs = frame["pc_key"].drop_duplicates()
    chosen = {p for p in pcs if FR.salted_u(p, "smoke-slice") < 0.01}
    assert set(smoke["pc_key"]) == chosen and 0.005 < len(chosen) / len(pcs) < 0.015
    assert set(smoke["week"]) <= set(frame["week"]) and len(smoke) < len(frame) * 0.02


# ---------------------------------------------------------------------------------------------- no-leak tests
def test_leak1_no_reading_after_the_reference_day_minus_3_enters_a_row(frame):
    assert ((frame["ref_day"] - pd.Timedelta(days=3)).map(F.to_day) == frame["end_day"]).all()
    s = frame.sample(1500, random_state=7)
    pairs = pd.DataFrame({"pc_key": s["pc_key"].to_numpy(), "end_day": s["end_day"].to_numpy()})
    # poison every reading dated after the window end and recompute: nothing may change
    pcs = sorted(set(pairs["pc_key"]))
    tel = F.load_telemetry(pcs, pd.Timestamp("2025-12-01"), pd.Timestamp("2026-09-27"))
    store_ok = F.WindowStore(tel)
    poisoned = tel.copy()
    ends = pairs.groupby("pc_key")["end_day"].min()
    cutoff_day = poisoned["pc_key"].map(ends)
    day = poisoned["date"].map(F.to_day)
    for m in F.METRICS:
        poisoned.loc[day > cutoff_day, m] = 1e12
    # a row's window for its OWN end day: poisoned days are later than the earliest end of that PC only
    store_bad = F.WindowStore(poisoned)
    first = pairs.sort_values("end_day").drop_duplicates("pc_key")             # each PC's earliest window end
    a, ca = F.feature_matrix(store_ok, first["pc_key"].tolist(), first["end_day"].tolist(), 42)
    b, cb = F.feature_matrix(store_bad, first["pc_key"].tolist(), first["end_day"].tolist(), 42)
    assert np.array_equal(np.isnan(a), np.isnan(b)) and np.allclose(np.nan_to_num(a), np.nan_to_num(b)) and (ca == cb).all()
    # and the stored inputs equal a recomputation from the store
    x, cov = F.compute_inputs(pairs, 42, last_allowed_day=pd.Timestamp("2026-09-27"))
    stored = s[F.FEATURE_COLS].to_numpy(float)
    assert np.allclose(np.nan_to_num(x.astype("float32").astype(float)), np.nan_to_num(stored)) and (cov == s["coverage"].to_numpy()).all()


def test_leak2_no_ticket_field_enters_an_input(frame):
    inputs = [c for c in frame.columns if c in F.FEATURE_COLS]
    assert inputs == F.FEATURE_COLS
    ticket_cols = set(pd.read_parquet(paths.get_ticket_store() / "2026-W36.parquet").columns) - {"number"}
    assert not (ticket_cols & set(F.FEATURE_COLS + F.PROFILE_COLS))
    assert not (ticket_cols & set(frame.columns) - {"number"} - {"week"})
    assert "ticket_number" not in frame.columns                                        # only a salted key is kept
    assert not frame["ticket_key"].str.startswith("INC").any()


def test_leak3_training_weeks_precede_the_validation_week_and_the_purge_removes_17065_rows(frame):
    for v in VAL:
        tr, va = FO.fold_masks(frame, v)
        assert not (tr & va).any() and frame.loc[tr, "week"].max() < v and (frame.loc[va, "week"] == v).all()
    assert FO.purged_by_week(frame, "2026-W36") == {"2026-W34": CHECK["purged_w34_rows_in_w36_fold"]} == {"2026-W34": 17065}
    assert all(FO.purged_by_week(frame, v) == {} for v in VAL[1:])
    # a purged row's answer window reaches the validation week; an unpurged earlier row's does not
    tr, _ = FO.fold_masks(frame, "2026-W36")
    assert (frame.loc[tr & (frame["part"] == "sat"), "label_end"] < FO.monday_of("2026-W36")).all()


def test_leak4_healthy_pcs_are_chosen_by_hash_and_weights_are_saved(frame):
    st = pd.read_csv(paths.get_cases_dir() / "frame_saturday_counts_R1.csv").set_index("week")
    sat = frame[(frame["part"] == "sat") & (frame["label"] == 0)]
    for wk, g in sat.groupby("week"):
        rate = float(st.loc[wk, "rate"])
        assert all(FR.salted_u(p, "v6-sample") < rate for p in g["pc_key"].head(500))
        assert np.allclose(g["weight"], 1.0 / rate)
    assert frame["weight"].notna().all() and (frame["weight"] >= 1.0).all()
    assert (frame.loc[frame["label"] == 1, "weight"] == 1.0).all()


def test_leak5_the_weekly_device_users_table_is_excluded(frame):
    assert not [c for c in frame.columns if "user" in c.lower()]
    src = (paths.get_root() / "src" / "ew" / "cases")
    for name in ("frame.py", "features.py", "provider.py"):
        assert "device_user" not in (src / name).read_text()
    # it exists only as an add-on group (one group of the add-on contest), read only by the add-on module
    assert "d3_users_all" in (src / "addons.py").read_text() or "d3_users_all" in str(config.load_section("frame")["addons"])


def test_leak6_a_result_row_with_another_frame_hash_is_rejected(tmp_path, monkeypatch):
    from tests.toy.rows import make_predictions, make_row
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "results"))
    real = P.FrameProvider().frame_hash("full")
    store = ResultStore("toy")
    with pytest.raises(FrameHashMismatch):
        store.add_row(make_row(frame_hash="0" * 64), make_predictions(), expected_frame_hash=real)
    store.add_row(make_row(key="ok1", frame_hash=real), make_predictions("ok1"), expected_frame_hash=real)
    assert store.contains("ok1")


def test_leak7_the_locked_test_and_live_check_weeks_are_unreadable_until_the_freeze_marker(frame):
    assert not paths.get_freeze_marker().exists()                                      # nobody froze anything
    prov = P.FrameProvider()
    for wk in ("2026-W40", "2026-W41", "2026-W42", "2026-W43"):
        with pytest.raises(FO.LockedWeeksError):
            prov.get("full", wk)
        with pytest.raises(FO.LockedWeeksError):
            FR.load_tickets(first_week=5, last_week=int(wk[-2:]))
    with pytest.raises(FO.LockedWeeksError):
        F.load_telemetry(["pc_x"], pd.Timestamp("2026-09-25"), pd.Timestamp("2026-09-29"))
    assert frame["ref_day"].max() < pd.Timestamp("2026-09-28") and frame["label_end"].max() < FR.tickets_cutoff()


# ---------------------------------------------------------------------------------------------- ported rules vs the 25 Oct store
def test_ported_label_and_link_rules_reproduce_the_stored_columns():
    tdir = paths.get_ticket_store()
    t = pd.read_parquet(tdir / "2026-W36.parquet")
    lab = pd.read_parquet(tdir / "labels" / "2026-W36.parquet")
    v5 = lab[lab["label_version"] == "v5"].drop_duplicates("number").set_index("number")
    x = t.sample(15000, random_state=3).copy()
    for c in ("description", "close_notes"):
        x[c] = x[c].map(lambda v: str(v or "")[:1500])
    for c in ("short_description", "category", "subcategory", "close_code", "work_notes"):
        x[c] = x[c].fillna("").astype(str)
    v4 = LB.label_incidents(x)
    assert (v4["issue_type"].astype(str).to_numpy() == x["issue_type"].astype(str).to_numpy()).all()
    assert (v4["is_hardware"].to_numpy() == x["is_device_health"].astype(bool).to_numpy()).all()
    y = x[["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code", "work_notes",
           "issue_type", "is_device_health"]].copy()
    y["is_device_health"] = y["is_device_health"].astype(bool)
    r = LB.label_v5(y)
    s = v5.loc[y["number"]]
    assert (r["is_device_health_v5"].to_numpy() == s["is_device_health"].to_numpy()).all()
    assert (r["issue_type_v5"].to_numpy() == s["issue_type"].to_numpy()).all()
    assert (r["physical_damage"].to_numpy() == s["physical_damage"].to_numpy()).all()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    lt = LK.build_link_tables(reg)
    ks, ws = LK.link_tickets(t.sample(20000, random_state=4), lt)
    sub = t.loc[t.sample(20000, random_state=4).index]
    assert (pd.Series(ws, index=sub.index).to_numpy() == sub["link_v5"].astype(str).to_numpy()).all()
    assert (pd.Series(ks, index=sub.index).fillna("").to_numpy() == sub["pc_key_v5"].astype(object).where(sub["pc_key_v5"].notna(), "").astype(str).to_numpy()).all()
