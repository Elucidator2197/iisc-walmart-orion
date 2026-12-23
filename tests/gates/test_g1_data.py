"""Gate G1 (data): the completeness check against the raw files passes; the only allowed difference is the known
+36 tickets on 24 Oct (PLAN 12, Gates). Uses the saved check tables of `ew run data --gate` when they belong to the
current stores (hash of the store build records); otherwise, or with EW_RECHECK=1, it runs the check again (~4 minutes).
Real data, read only."""

from __future__ import annotations

import json
import os

import pandas as pd
import pytest

from ew.core import config, paths
from ew.data import checks, cleaning, gate

EXP = config.load_section("data")["store"]["expected"]


@pytest.fixture(scope="module")
def check_dir(tmp_path_factory):
    d = paths.get_build_dir() / "checks_AG3"
    summary = d / "summary.json"
    fresh = summary.is_file() and json.loads(summary.read_text()).get("store_identity") == gate.store_identity()
    if os.environ.get("EW_RECHECK") == "1" or not fresh:
        res = checks.run_checks(d, log=lambda *a: None)
        summary.write_text(json.dumps({**res, "store_identity": gate.store_identity()}, indent=1, default=str))
    return d


def test_g1_completeness_check_passes_with_only_the_known_difference(check_dir):
    D = pd.read_csv(check_dir / "store_differences.csv")
    assert len(checks.unexplained(D)) == 0
    assert len(D) == 1
    row = D.iloc[0]
    assert (row["table"], row["day"], int(row["difference"])) == ("tickets (created day) vs API", "2026-10-24", 36)


def test_g1_every_pc_day_and_ticket_in_the_raw_files_is_in_the_store(check_dir):
    s = json.loads((check_dir / "summary.json").read_text())
    assert s["store_pc_days"] == s["raw_pc_days"] == EXP["telemetry_rows"]
    assert s["store_tickets"] == s["raw_tickets"] == EXP["tickets"]
    core = pd.read_csv(check_dir / "store_check_core.csv")
    assert (core["raw_missing_from_store"] == 0).all() and (core["store_without_raw"] == 0).all()
    ext = pd.read_csv(check_dir / "store_check_extras.csv")
    assert (ext["raw_rows"] == ext["store_rows"]).all() and ext["table"].nunique() == 21


def test_g1_the_data_gate_passed_for_these_stores():
    rec = gate.require_passed()
    assert rec["store_identity"] == gate.store_identity()
    assert sorted(rec["steps"]) == ["D1", "D2", "D3", "D4", "D5", "D6"]
    assert all(v["passed"] for v in rec["steps"].values())


def test_g1_store_counts_and_link_rules_are_the_documented_ones():
    d3 = json.loads(paths.get_data_gate_path().read_text())["steps"]["D3"]
    assert d3["tickets"] == EXP["tickets"] and d3["label_rows"] == EXP["tickets_with_two_label_versions"]
    assert d3["link_rules"] == dict(EXP["link_rules"]) and d3["linked_in_total"] == EXP["linked_in_total"]
    d1 = json.loads(paths.get_data_gate_path().read_text())["steps"]["D1"]
    assert d1["weeks"] == EXP["telemetry_weeks"] and d1["rows"] == EXP["telemetry_rows"]
    assert json.loads(paths.get_data_gate_path().read_text())["steps"]["D2"]["pcs"] == EXP["pcs"]


def test_g1_cleaning_counts_equal_the_documented_ones():
    log = pd.read_csv(paths.get_cleaning_log_path())
    imp = log[log["where"].str.startswith("original daily event tables")].iloc[0]
    assert int(imp["rows_changed"]) == 6227 == int(imp["documented"])
    assert cleaning.cleaning_passed(log)
    assert (log[log["where"].str.startswith("store extra")]["rows_changed"] == 0).all()


def test_g1_the_25_oct_stores_were_not_written_to():
    store = paths.get_data_dir() / "store"
    assert sorted(p.name for p in store.iterdir()) == ["fleet", "tickets"]
    assert sorted(p.name for p in (store / "fleet").iterdir()) == ["_build.json", "extra", "pcs.parquet", "pcs_base.parquet",
                                                                    "profile_history.parquet", "telemetry"]
    assert not list(store.rglob("*.tmp")) and not list(store.rglob("cleaning_log.csv"))
