"""The rows of the locked test and the live check (ew.cases.locked) on a synthetic store through W43 (never the real store): the label rules on hand-worked tickets, one row
per PC, the days and weeks of each set, the seen flag, the known-problem flag, the inputs of the window, the counts, and what is read (tickets of W35 to W43 only after the
freeze marker exists, no reading after telemetry_end)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import locked as LK
from ew.core import config, paths
from tests.fixtures.locked_root import SCALE, info, locked_template, root  # noqa: F401  (fixtures)

CFG = config.load_section("freeze")
LCFG = CFG["locked"]
TRAIN = (CFG["freeze"]["train_first_week"], CFG["freeze"]["train_last_week"])
DAYS = pd.date_range(LCFG["test"]["first_day"], LCFG["test"]["last_day"], freq="D")


def tk(rows):
    return pd.DataFrame(rows, columns=["host", "opened_at", "is_hardware", "issue_type", "resolution", "number", "physical_damage"]).assign(
        opened_at=lambda d: pd.to_datetime(d["opened_at"]))


# ---------------------------------------------------------------------------------------------------- the label rules (hand-worked)
def toy_assign():
    t = tk([("a", "2026-10-02 10:00", True, "Disk", "x", "INC1", False), ("a", "2026-10-05 09:00", True, "Disk", "x", "INC2", False),      # first device-health ticket wins
            ("b", "2026-10-03 08:00", False, "Access", "x", "INC3", False), ("b", "2026-09-30 12:00", False, "Access", "x", "INC4", False),  # first other ticket wins
            ("c", "2026-09-27 23:59", True, "Disk", "x", "INC5", False),                                                                      # the day before the set: not in it
            ("d", "2026-10-11 23:00", True, "Boot", "x", "INC6", False),                                                                      # the last day of the set counts
            ("e", "2026-10-04 08:00", False, "Damage", "x", "INC7", True),                                                                    # physical damage: left out
            ("g", "2026-10-02 08:00", True, "Disk", "x", "INC8", False),                                                                      # not in the population
            ("h", "2026-10-12 00:30", True, "Disk", "x", "INC9", False),                                                                      # the day after the set
            ("f", "2026-10-06 08:00", True, "Disk", "x", "INC10", False), ("f", "2026-10-07 08:00", False, "Access", "x", "INC11", False)])  # a device-health ticket, then another kind
    return LK.assign(t, {"a", "b", "c", "d", "e", "f", "h"}, DAYS, LCFG["test"]["salt_day"])


def test_a_device_health_ticket_in_the_days_makes_a_case_on_the_day_of_the_first_one():
    rows, st = toy_assign()
    r = rows.set_index("host")
    assert r.loc["a", "label_hw"] == 1 and r.loc["a", "ref_date"] == pd.Timestamp("2026-10-02") and r.loc["a", "incident_number"] == "INC1"
    assert r.loc["d", "label_hw"] == 1 and r.loc["d", "ref_date"] == pd.Timestamp("2026-10-11")
    assert r.loc["f", "label_hw"] == 1 and r.loc["f", "ref_date"] == pd.Timestamp("2026-10-06")          # a case even though another kind of ticket comes later


def test_a_pc_with_other_tickets_only_is_a_negative_on_the_day_of_its_first_ticket():
    rows, _ = toy_assign()
    b = rows.set_index("host").loc["b"]
    assert b["label_hw"] == 0 and b["label_any"] == 1 and b["ref_date"] == pd.Timestamp("2026-09-30") and b["incident_number"] == "INC4"


def test_a_pc_without_a_ticket_in_the_days_is_a_clean_negative_on_a_day_drawn_by_its_salted_hash():
    rows, _ = toy_assign()
    r = rows.set_index("host")
    for h in ("c", "h"):                                                                                  # tickets outside the days do not count
        want = DAYS[int(FR.salted_u(h, LCFG["test"]["salt_day"]) * len(DAYS))]
        assert r.loc[h, "label_hw"] == 0 and r.loc[h, "label_any"] == 0 and r.loc[h, "ref_date"] == want and r.loc[h, "incident_number"] == ""


def test_a_pc_with_a_physical_damage_ticket_in_the_days_is_left_out_and_a_pc_outside_the_population_never_enters():
    rows, st = toy_assign()
    assert sorted(rows["host"]) == ["a", "b", "c", "d", "f", "h"]
    assert st == {"population_pcs": 7, "pcs_with_device_health_ticket": 3, "pcs_with_other_ticket_only": 2, "pcs_without_ticket": 2, "left_out_physical_damage": 1,
                  "tickets_in_days": 8}


def test_every_row_lands_in_a_week_of_the_set():
    rows, _ = toy_assign()
    assert set(rows["week"]) <= set(LCFG["test"]["weeks"]) and rows["ref_date"].between(DAYS[0], DAYS[-1]).all()
    assert rows.set_index("host").loc["d", "week"] == "2026-W41" and rows.set_index("host").loc["a", "week"] == "2026-W40"


def test_the_weeks_of_the_two_sets_follow_the_calendar():
    assert LK.week_labels("2026-W35", "2026-W43") == [f"2026-W{w}" for w in range(35, 44)]
    live = pd.date_range(LCFG["live"]["first_day"], LCFG["live"]["last_day"], freq="D")
    assert set(FR.iso_week_label(live)) == set(LCFG["live"]["weeks"]) and set(FR.iso_week_label(DAYS)) == set(LCFG["test"]["weeks"])


# ---------------------------------------------------------------------------------------------------- what the loaders read
def test_tickets_of_the_locked_weeks_are_unreadable_until_the_freeze_marker_exists(root):
    paths.get_freeze_marker().unlink()
    with pytest.raises(FO.LockedWeeksError):
        LK.load_tickets("2026-W35", "2026-W43")


def test_the_tickets_of_the_locked_weeks_are_read_without_the_cutoff_and_with_their_labels(root):
    t = LK.load_tickets("2026-W35", "2026-W43")
    assert t["opened_at"].min() >= pd.Timestamp("2026-08-24") and t["opened_at"].max() >= pd.Timestamp("2026-10-12")
    assert t["opened_at"].max() > FR.tickets_cutoff()                                                      # the frame loader would have cut these
    assert t["number"].is_unique and {"dh_v5", "physical_damage", "pc_key", "link", "day", "issue_v5", "resolution"} <= set(t.columns)
    assert t["dh_v5"].any() and t["pc_key"].notna().any()


def test_a_missing_ticket_store_is_named(root):
    for p in paths.get_ticket_store().glob("2026-W4*.parquet"):
        p.unlink()
    for p in paths.get_ticket_store().glob("2026-W3[5-9].parquet"):
        p.unlink()
    with pytest.raises(FileNotFoundError, match="no ticket file"):
        LK.load_tickets("2026-W35", "2026-W43")


# ---------------------------------------------------------------------------------------------------- the rows of each set on the synthetic store
@pytest.fixture()
def test_rows(root):
    return LK.build("test", SCALE, LCFG, TRAIN, log=lambda m: None)


def test_one_row_per_pc_in_the_two_weeks_of_the_locked_test(test_rows, info):
    f, counts = test_rows
    assert f["pc_key"].is_unique and len(f) > 100 and set(f["week"]) == {"2026-W40", "2026-W41"}
    assert f["ref_day"].between(pd.Timestamp(LCFG["test"]["first_day"]), pd.Timestamp(LCFG["test"]["last_day"])).all()
    assert not (set(f["pc_key"]) & info["sparse"])                                                          # PCs with fewer than min_days days of readings are dropped
    assert (f["coverage"] >= FR.FrameSettings().min_days).all() and (f["end_day"] == [F.to_day(r) - 3 for r in f["ref_day"]]).all()
    assert (f["part"] == "locked_test").all() and set(F.FEATURE_COLS + F.PROFILE_COLS) <= set(f.columns)


def test_cases_are_on_the_day_of_their_first_ticket_with_weight_one_and_healthy_rows_carry_one_over_the_rate(test_rows):
    f, counts = test_rows
    cases = f[f["label"] == 1]
    assert len(cases) > 0 and (cases["weight"] == 1.0).all() and (cases["ticket_opened"].dt.normalize() == cases["ref_day"]).all()
    rates = counts[counts["item"] == "rate"].set_index("scope")["value"].astype(float)
    for wk, g in f[f["label"] == 0].groupby("week"):
        assert np.allclose(g["weight"], 1.0 / rates[wk])
    assert (f["label_any"][f["label"] == 1] == 1).all() and (f["ticket_key"][f["label"] == 1] != "").all()


def test_no_ticket_number_is_kept_only_its_salted_key(test_rows):
    f, _ = test_rows
    assert "ticket_number" not in f.columns and f["ticket_key"][f["ticket_key"] != ""].str.startswith("tk_").all()


def test_seen_means_a_row_among_the_training_weeks_and_a_row_of_a_later_week_does_not_count(test_rows, info):
    f, _ = test_rows
    got = set(f.loc[f["seen"], "pc_key"])
    assert got == (info["seen"] & set(f["pc_key"])) and got and not (set(f["pc_key"]) & info["late"] & got)
    assert (~f["seen"]).sum() > 0


def test_the_known_problem_flag_is_the_alert_lists_rule_recomputed_from_the_tickets(root, test_rows):
    f, _ = test_rows
    t = LK.load_tickets("2026-W35", "2026-W43")
    t = t[t["link"].isin(config.load_section("frame")["r1"]["links"])]
    want = []
    for r in f.itertuples():
        asof = r.ref_day - pd.Timedelta(days=3)
        mine = t[t["pc_key"] == r.pc_key]["day"]
        want.append(bool(((mine > asof - pd.Timedelta(days=14)) & (mine <= asof)).any()))
    assert list(f["known_problem"]) == want and f["known_problem"].any() and not f["known_problem"].all()


def test_the_inputs_are_the_135_summaries_of_the_window_that_ends_three_days_before_the_reference_day(root, test_rows):
    f, _ = test_rows
    r = f.iloc[0]
    tel = pd.concat([pd.read_parquet(p) for p in sorted((paths.get_fleet_store() / "telemetry").glob("*.parquet"))])
    tel = tel[tel["pc_key"] == r["pc_key"]].sort_values("date")
    end = pd.Timestamp(F.from_day(int(r["end_day"])))
    w = tel[(tel["date"] >= end - pd.Timedelta(days=42)) & (tel["date"] <= end)]
    want = F.window_stats((w["date"].values.astype("datetime64[D]") - F.EPOCH).astype(int), w[F.METRICS].to_numpy(dtype=np.float64))
    np.testing.assert_allclose(r[F.FEATURE_COLS].to_numpy(dtype=float), want, rtol=1e-4, atol=1e-4, equal_nan=True)


def test_the_counts_add_up_to_the_rows(test_rows):
    f, counts = test_rows
    s = counts[counts["scope"] == "set"].set_index("item")["value"].astype(float)
    assert s["rows"] == len(f) and s["cases"] == f["label"].sum() and s["seen_rows"] + s["unseen_rows"] == len(f) and s["known_problem_rows"] == f["known_problem"].sum()
    assert s["rows_before_sampling"] >= s["rows_after_sampling"] >= s["rows"] and s["rows_after_sampling"] - s["rows"] == s["dropped_low_coverage"]
    wk = counts[counts["item"] == "rows"].set_index("scope")["value"].astype(float)
    assert wk["2026-W40"] + wk["2026-W41"] == len(f) and s["days_in_set"] == 14 and s["pcs"] == len(f)
    assert {"population_pcs", "pcs_with_device_health_ticket", "pcs_with_other_ticket_only", "pcs_without_ticket", "left_out_physical_damage", "tickets_read"} <= set(s.index)


def test_the_live_check_has_its_own_days_and_weeks(root):
    f, _ = LK.build("live", SCALE, LCFG, TRAIN, log=lambda m: None)
    assert set(f["week"]) == {"2026-W42", "2026-W43"} and f["pc_key"].is_unique
    assert f["ref_day"].between(pd.Timestamp(LCFG["live"]["first_day"]), pd.Timestamp(LCFG["live"]["last_day"])).all() and (f["part"] == "locked_live").all()


def test_no_reading_after_telemetry_end_and_no_ticket_week_outside_w35_to_w43_is_loaded(root, monkeypatch):
    seen = {"days": [], "weeks": []}
    real_tel, real_t = F.load_telemetry, LK.load_tickets
    monkeypatch.setattr(F, "load_telemetry", lambda pcs, a, b: (seen["days"].append(pd.Timestamp(b)), real_tel(pcs, a, b))[1])
    monkeypatch.setattr(LK, "load_tickets", lambda a, b: (seen["weeks"].append((a, b)), real_t(a, b))[1])
    LK.build("live", SCALE, LCFG, TRAIN, log=lambda m: None)
    assert seen["days"] and max(seen["days"]) <= pd.Timestamp(LCFG["telemetry_end"]) and seen["weeks"] == [("2026-W35", "2026-W43")]


def test_the_rows_and_their_counts_are_saved_once_and_never_replaced(root, test_rows):
    f, counts = test_rows
    fp, cp = LK.save(f, counts, "test", SCALE)
    assert fp == str(paths.get_locked_frame_path("test", SCALE)) and cp == str(paths.get_locked_counts_path("test", SCALE))
    assert pd.read_parquet(fp).shape == f.shape and list(pd.read_csv(cp).columns) == ["scope", "item", "value"]
    with pytest.raises(FileExistsError):
        LK.save(f, counts, "test", SCALE)


def test_a_gate_that_failed_stops_the_rows(root):
    paths.get_data_gate_path().write_text('{"passed": false, "steps": {"D1": {"passed": false}}}')
    from ew.data.gate import GateError
    with pytest.raises(GateError):
        LK.build("test", SCALE, LCFG, TRAIN, log=lambda m: None)
