"""Unit tests: the data gate file, later layers refusing to start, cleaning rules and the EDA outputs (fixture store)."""

import json

import pandas as pd
import pytest

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.core import paths
from ew.data import cleaning, eda, gate
from tests.fixtures.store import write_gate


def test_later_layers_refuse_to_start_without_a_passing_gate(fixture_store):
    gp = paths.get_data_gate_path()
    keep = gp.read_text()
    try:
        gp.unlink()                                                   # our own fixture file
        with pytest.raises(gate.GateError, match="missing"):
            gate.require_passed()
        with pytest.raises(gate.GateError):
            P.FrameProvider().get("full", "2026-W37")
        with pytest.raises(gate.GateError):
            FR.build_frame(FR.FrameSettings(), with_inputs=False)
        write_gate(fixture_store["root"], passed=False)
        with pytest.raises(gate.GateError, match="failed"):
            gate.require_passed()
        with pytest.raises(gate.GateError):
            FR.build_frame(FR.FrameSettings(), with_inputs=False)
    finally:
        gp.write_text(keep)
    assert gate.require_passed()["passed"] is True


def test_rebuild_flag_is_refused(fixture_store):
    with pytest.raises(RuntimeError, match="not allowed"):
        gate.run_gate(rebuild=True)


def test_gate_fails_on_the_fixture_because_counts_differ_from_the_25_oct_build(fixture_store, tmp_path):
    chk = tmp_path / "chk"
    chk.mkdir()
    pd.DataFrame(columns=["table", "day", "what", "difference", "store_without_raw"]).to_csv(chk / "store_differences.csv", index=False)
    d1 = gate.d1_telemetry(gate.checks_summary_from_dir(chk))
    assert d1["passed"] is False and d1["weeks"] > 0 and d1["raw_vs_store_core_differences"] == 0


def test_known_ticket_difference_is_the_only_one_allowed(tmp_path):
    from ew.data import checks
    D = pd.DataFrame([("tickets (created day) vs API", "2026-10-24", "raw - API (Prompt D4)", 36, 0)],
                     columns=["table", "day", "what", "difference", "store_without_raw"])
    assert checks.unexplained(D).empty
    D2 = pd.concat([D, pd.DataFrame([("tickets (created day) vs API", "2026-10-23", "raw - API", 5, 0)], columns=D.columns)])
    assert len(checks.unexplained(D2)) == 1
    D3 = pd.DataFrame([("core readings (15)", "2026-05-01", "raw PC-days missing from the store", 3, 0)], columns=D.columns)
    assert len(checks.unexplained(D3)) == 1


def test_impossible_days_rule_counts_rows_outside_the_possible_range(tmp_path):
    f = tmp_path / "t.parquet"
    pd.DataFrame({"day": ["2025-08-31", "2025-09-01", "2026-10-24", "2026-10-25", None, "1970-01-01", "not a date"]}).to_parquet(f)
    n = cleaning.impossible_days([str(f)], "day", "2025-09-01", "2026-10-24")
    assert n == 5                                                # 2025-08-31, 2026-10-25, null, 1970, unparseable


def test_registry_cleaning_counts():
    reg = pd.DataFrame({"ambiguous": [True, False, False], "exclusion": ["ambiguous name", "retired", "Mac (retired)"]})
    assert cleaning.ambiguous_pcs(reg) == 1 and cleaning.retired_flagged(reg) == 2


def test_eda_writes_eight_outputs_and_a_readme_listing_every_file(fixture_store, tmp_path):
    out = tmp_path / "eda"
    res = eda.run_eda(out, log=lambda *a: None)
    names = {p.name for p in out.iterdir() if p.is_file()}
    assert "README.md" in names and res["outputs"] == 8
    readme = (out / "README.md").read_text()
    for p in res["files"]:
        assert out.joinpath(p).name in readme or p.split("/")[-1] in readme
        assert out.joinpath(p.split("/")[-1]).is_file()
    cov = pd.read_csv(out / "reading_coverage_by_day.csv")
    assert cov["pc_days"].sum() > 0 and "perf_score" in cov.columns
    corr = pd.read_csv(out / "reading_correlation.csv", index_col=0)
    assert corr.shape == (15, 15) and abs(corr.iloc[0, 0] - 1) < 1e-9
    days = pd.read_csv(out / "days_in_window_per_pc.csv")
    assert days["pcs"].sum() == 300                              # every population PC is in the histogram
    assert (out / "tickets_per_week.png").stat().st_size > 1000


def test_eda_correlation_matches_numpy_on_the_fixture(fixture_store, tmp_path):
    import numpy as np
    out = tmp_path / "eda2"
    out.mkdir()
    eda.out6_correlation(out)
    c = pd.read_csv(out / "reading_correlation.csv", index_col=0)
    tel = pd.concat([pd.read_parquet(f, columns=eda.METRICS) for f in eda._tel_files()])
    exact = tel.corr().to_numpy()                                # pandas: pairwise complete Pearson
    assert np.allclose(c.to_numpy(), exact, atol=1e-6, equal_nan=True)
