"""Unit tests: add-on groups read only days inside the window, never a locked week, and are NaN (not 0) without data."""

import numpy as np
import pandas as pd
import pytest

from ew.cases import addons as A
from ew.cases import features as F
from ew.core import paths

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


@pytest.fixture(scope="module")
def extra(fixture_store):
    """A synthetic extra table: one PC with values on known days, a sentinel after the window end and a W41 file."""
    k = fixture_store["keys"][0]
    d = paths.get_fleet_store() / "extra" / "d3_predictions__storage_predictions"
    d.mkdir(parents=True, exist_ok=True)
    days = pd.to_datetime(["2026-05-20", "2026-05-25", "2026-05-31", "2026-06-05"])      # window end 2026-06-01, span 14
    pd.DataFrame({"pc_key": k, "date": days, "risk": [1.0, 3.0, 5.0, 1e9], "level": ["low", "high", "medium", "critical"]}) \
        .to_parquet(d / "2026-W21.parquet", index=False)
    pd.DataFrame({"pc_key": [k], "date": pd.to_datetime(["2026-10-12"]), "risk": [777.0], "level": ["critical"]}) \
        .to_parquet(d / "2026-W41.parquet", index=False)                                   # a locked week: must never be read
    frame = pd.DataFrame({"pc_key": [k, fixture_store["keys"][1]], "end_day": F.to_day("2026-06-01")})
    return frame


def test_group_uses_days_in_the_window_only(extra):
    X, names = A.window(extra, "d3_predictions", "storage_predictions", 10, group="g")     # E-10 = 22 May .. E = 1 Jun
    row = dict(zip(names, X[0]))
    assert row["g__risk__mean"] == pytest.approx((3.0 + 5.0) / 2)          # 25 May and 31 May; 20 May is before E-10; 5 Jun is after E
    assert row["g__risk__max"] == 5.0 and row["g__risk__last"] == 5.0 and row["g__days"] == 2


def test_text_levels_are_coded_ordinal_and_the_latest_value_wins(extra):
    X, names = A.window(extra, "d3_predictions", "storage_predictions", 14, group="g")
    assert dict(zip(names, X[0]))["g__level__code"] == 2.0                  # 'medium' on 31 May


def test_a_pc_without_data_in_the_window_is_nan_with_zero_days(extra):
    X, names = A.window(extra, "d3_predictions", "storage_predictions", 14, group="g")
    row = dict(zip(names, X[1]))
    assert row["g__days"] == 0 and np.isnan(row["g__risk__mean"])
    assert A.has_data(X, names).tolist() == [True, False]


def test_week_files_after_the_last_allowed_week_are_never_listed_or_read(extra):
    files = A.week_files("d3_predictions", "storage_predictions")
    assert files and all(f.split("/")[-1] <= "2026-W39.parquet" for f in files)
    X, names = A.window(extra, "d3_predictions", "storage_predictions", 400, group="g")
    assert dict(zip(names, X[0]))["g__risk__max"] != 777.0 and dict(zip(names, X[0]))["g__risk__max"] < 1e9 + 1


def test_every_group_names_a_known_kind():
    for n in A.group_names():
        assert A._AD["groups"][n]["kind"] in {"table", "targets", "presence", "device_detail", "drivers", "users"}
    assert len(A.group_names()) == 18


def test_chunked_queries_give_the_same_matrix_and_a_chunk_without_data_has_every_column(extra, monkeypatch):
    """ROUNDS step 0c: the full frame in one DuckDB join ran out of memory (the stored addons failure); rows are now queried in chunks. Same matrix, whatever the chunk size,
    and a chunk in which no row has data keeps the columns (all NaN, days 0)."""
    k = extra["pc_key"].tolist()
    frame = pd.DataFrame({"pc_key": [k[0], k[1], k[0], k[1], k[0]], "end_day": F.to_day("2026-06-01")})
    X1, n1 = A.window(frame, "d3_predictions", "storage_predictions", 14, group="g")
    monkeypatch.setattr(A, "CHUNK_ROWS", 2)
    X2, n2 = A.window(frame, "d3_predictions", "storage_predictions", 14, group="g")
    assert n1 == n2 and np.allclose(X1, X2, equal_nan=True)
    nodata = frame.iloc[[1, 3]].reset_index(drop=True)                      # the PC without data: a whole chunk empty
    X3, n3 = A.window(nodata, "d3_predictions", "storage_predictions", 14, group="g")
    assert n3 == n1 and (X3[:, n3.index("g__days")] == 0).all() and np.isnan(X3[:, n3.index("g__risk__mean")]).all()
