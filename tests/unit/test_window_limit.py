"""ROUNDS step 0: every window and every gap in the grids fits the readings. The numbers come from docs/build_log/scripts/window_limit.json (written by
docs/build_log/scripts/window_limit.py from the telemetry store and frame R1); the test itself reads no data."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from ew.contest.grid import expand_grid
from ew.core import config

ROOT = Path(__file__).resolve().parents[2]
LIMIT = json.loads((ROOT / "docs" / "build_log" / "scripts" / "window_limit.json").read_text())
FRAME = config.load_section("frame")["r1"]


def d(s):
    return date.fromisoformat(s)


def test_the_limit_file_matches_the_frame_settings():
    assert LIMIT["gap_days"] == int(FRAME["gap_days"]) and LIMIT["default_window_days"] == int(FRAME["window_days"]) and LIMIT["min_days"] == int(FRAME["min_days"])
    assert d(LIMIT["window_end_day"]) == d(LIMIT["earliest_reference_day"]) - timedelta(days=LIMIT["gap_days"])
    assert LIMIT["longest_window_days"] == (d(LIMIT["window_end_day"]) - d(LIMIT["first_reading_day"])).days


def test_every_window_in_the_grid_fits_for_the_earliest_reference_day():
    first, ref0, gap = d(LIMIT["first_reading_day"]), d(LIMIT["earliest_reference_day"]), LIMIT["gap_days"]
    for s in expand_grid(config.load_contest_config("window")):
        L = int(s.params["window_days"])
        start = ref0 - timedelta(days=gap + L)               # eligibility window [end - L, end], end = reference day - gap (src/ew/cases/frame.py:154-155)
        assert start >= first, f"window_days {L} starts {start}, before the first reading day {first}"
        assert L <= LIMIT["longest_window_days"]
        assert L - gap + 1 >= int(s.params["min_days"]), f"window {L} cannot hold {s.params['min_days']} reading days"


def test_every_gap_in_the_grid_leaves_the_required_reading_days():
    first, ref0, win = d(LIMIT["first_reading_day"]), d(LIMIT["earliest_reference_day"]), LIMIT["default_window_days"]
    for s in expand_grid(config.load_contest_config("gap")):
        g = int(s.params["gap_days"])
        assert win - g + 1 >= LIMIT["min_days"], f"gap {g} leaves fewer than {LIMIT['min_days']} reading days"
        assert ref0 - timedelta(days=g + win) >= first


def test_the_windows_that_were_moved_out_are_still_listed_in_the_yaml_as_not_testable():
    text = (ROOT / "configs" / "contests" / "window.yaml").read_text()
    assert "not testable: readings start on 2025-09-08" in text
    note = text[text.index("not testable: readings start on 2025-09-08"):text.index("candidates:")]
    for w in (150, 180, 270, 365):
        assert w > LIMIT["longest_window_days"]
        assert str(w) in note
