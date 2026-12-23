"""The log-availability check (AG6 decision 2): shares by label and week and the 2-point rule, on a hand example."""

import pandas as pd
import pytest

from ew.detectors.log.availability import by_label_and_week

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def test_shares_gaps_and_the_two_point_rule_hand_worked():
    # W20: healthy 4 rows, 3 with counts (0.75); cases 2 rows, 2 with counts (1.0) -> gap 0.25. W21: both labels 1 of 2 -> gap 0.
    frame = pd.DataFrame({"week": ["W20"] * 6 + ["W21"] * 4, "label": [0, 0, 0, 0, 1, 1, 0, 0, 1, 1]})
    flags = pd.DataFrame({"has_counts": [1, 1, 1, 0, 1, 1, 1, 0, 1, 0], "has_text": [0] * 10}).astype(bool)
    out = by_label_and_week(frame, flags, 0.02).set_index(["week", "label"])
    assert out.loc[("W20", 0), "share_counts"] == pytest.approx(0.75) and out.loc[("W20", 1), "share_counts"] == pytest.approx(1.0)
    assert out.loc[("W20", 1), "gap_counts"] == pytest.approx(0.25) and out.loc[("W21", 0), "gap_counts"] == pytest.approx(0.0)
    assert bool(out.loc[("W20", 0), "exceeds"]) and not bool(out.loc[("W21", 0), "exceeds"])
    assert out.loc[("W20", 0), "rows"] == 4 and out.loc[("W20", 1), "rows"] == 2


# ------------------------------------------------------------------------------------------------ restricted population and text days (AG6 decisions 3 and 4)
def test_window_text_days_counts_days_inside_the_window_only():
    from ew.detectors.log.text_days import window_text_days
    text = pd.DataFrame({"pc_key": ["a"] * 4 + ["b"], "day": [10, 12, 20, 40, 15], "rows": 1})
    frame = pd.DataFrame({"pc_key": ["a", "a", "b", "c"], "end_day": [20, 45, 15, 15]})
    # span 10: window [end - 10, end]: a@20 -> days 10, 12, 20 (3); a@45 -> days 40 (1); b@15 -> day 15 (1); c has no text (0)
    assert list(window_text_days(frame, text, 10)) == [3, 1, 1, 0]


def test_the_restricted_check_requires_the_same_minimum_text_days_for_both_labels_when_it_fails():
    from ew.detectors.log.text_days import restricted_checks
    cfg = {"text_window_days": 10, "availability": {"max_gap": 0.02}, "min_text_days_tries": [3]}
    # week W1, one PC per row. cases have 6 or 8 text days of 10; healthy rows have 0 (not in the population: no text at all) or 2 or 8
    text_rows = [("c1", d) for d in range(1, 7)] + [("c2", d) for d in range(1, 9)] + [("h1", d) for d in (1, 2)] + [("h2", d) for d in range(1, 9)]
    text = pd.DataFrame(text_rows, columns=["pc_key", "day"]).assign(rows=1)
    frame = pd.DataFrame({"pc_key": ["c1", "c2", "h1", "h2", "h3"], "week": "W1", "label": [1, 1, 0, 0, 0], "end_day": 8})
    out = restricted_checks(frame, text, cfg)
    first = out[out["min_text_days"] == 0]
    # inside the population (h3 has no text): cases mean share (6/10 + 8/10) / 2 = 0.7, healthy (2/10 + 8/10) / 2 = 0.5, gap 0.2 -> exceeds
    assert first["gap_1_minus_0"].iloc[0] == pytest.approx(0.2) and bool(first["exceeds"].iloc[0]) and not bool(first["passed"].iloc[0])
    second = out[out["min_text_days"] == 3]
    # with at least 3 text days both labels lose the row with 2 days: cases 0.7, healthy 0.8, gap -0.1 -> still over the limit
    assert second["gap_1_minus_0"].iloc[0] == pytest.approx(-0.1) and not bool(second["passed"].iloc[0])


def test_the_matched_counts_gap_is_the_case_weighted_gap_inside_coverage_groups():
    import pandas as pd
    from ew.detectors.log.availability import matched_by_coverage
    # coverage 43: cases 2 of 2 with counts, healthy 1 of 2 -> gap 0.5; coverage 20: cases 0 of 1, healthy 0 of 3 -> gap 0. Cases per group 2 and 1.
    frame = pd.DataFrame({"week": "W1", "label": [1, 1, 0, 0, 1, 0, 0, 0], "coverage": [43, 43, 43, 43, 20, 20, 20, 20]})
    flags = pd.DataFrame({"has_counts": [1, 1, 1, 0, 0, 0, 0, 0]}).astype(bool)
    t = matched_by_coverage(frame, flags, 0.02).iloc[0]
    assert t["gap_matched"] == pytest.approx((0.5 * 2 + 0.0 * 1) / 3) and t["gap_unmatched"] == pytest.approx(2 / 3 - 1 / 5) and bool(t["exceeds"])
    assert t["rows_matched_cases"] == 3 and t["rows_cases"] == 3


def test_the_restricted_provider_keeps_only_the_rows_of_pcs_with_text(fixture_store):
    from ew.detectors.log.restricted import RestrictedProvider
    prov = RestrictedProvider(pcs=set(fixture_store["keys"][:60]))
    train, valid = prov.get("full", "2026-W38")
    assert set(train["pc_key"]) <= set(fixture_store["keys"][:60]) and set(valid["pc_key"]) <= set(fixture_store["keys"][:60])
    assert train.attrs["population"] == "restricted" and len(train) > 0
    assert prov.frame_hash("full") != P_hash("full")


def P_hash(scale):
    from ew.cases import provider as P
    return P.FrameProvider().frame_hash(scale)
