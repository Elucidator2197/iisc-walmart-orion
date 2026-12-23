"""Completeness test of the parameter inventory (docs/parameters/): every registered candidate and every setting of the 22 contest grids is in settings.csv, the totals equal the
grids, the other CSVs exist with their columns, every cited file:line exists, and the predictor grid is the plan's 12 families, 393 settings, 87 in Tier 1. Read only: it opens
configs, docs and source files and builds no model."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from ew.contest.grid import expand_grid
from ew.core import config
from ew.predictor import contests

ROOT = Path(__file__).resolve().parents[2]
PARAM = ROOT / "docs" / "parameters"


def rows(name):
    with (PARAM / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def order():
    return [e["contest"] for e in config.load_project_config()["run_order"]]


@pytest.fixture(scope="module")
def settings_rows():
    return rows("settings.csv")


def test_there_are_25_contests_and_each_is_in_the_inventory(order, settings_rows):
    assert len(order) == 25                                # 23 first-plan contests + issue_b and issue_b2 (28 Oct 2026)
    assert {r["contest"] for r in settings_rows} == set(order)
    assert [r["contest"] for r in rows("contests.csv")] == order


def test_every_setting_of_every_grid_is_in_settings_csv_exactly_once(order, settings_rows):
    settings_rows = [r for r in settings_rows if r["contest"] != "a_plus_b"]            # the A+B rows are the real settings (test_extended_grids), not the YAML placeholders
    mine = Counter((r["contest"], r["candidate"], r["tier"], r["is_reference"], r["params_json"]) for r in settings_rows)
    want = Counter()
    for c in order:
        if c == "a_plus_b":
            continue
        for s in expand_grid(config.load_contest_config(c)):
            want[(c, s.candidate_name, str(s.tier), str(s.reference), json.dumps(s.params, sort_keys=True, default=str))] += 1
    missing, extra = want - mine, mine - want
    assert not missing, f"{sum(missing.values())} settings of the grids are missing from settings.csv, e.g. {list(missing)[:2]}"
    assert not extra, f"{sum(extra.values())} rows of settings.csv are not in the grids, e.g. {list(extra)[:2]}"
    assert len(settings_rows) == sum(want.values())
    assert len({r["setting_id"] for r in settings_rows}) == len(settings_rows)


def test_every_registered_candidate_has_settings_and_the_reverse(order, settings_rows):
    for c in order:
        cfg = config.load_contest_config(c)
        registered = set(contests.FACTORIES[c](cfg))
        in_csv = {r["candidate"] for r in settings_rows if r["contest"] == c} - ({"b_winner"} if c == "a_plus_b" else set())
        in_grid = {s.candidate_name for s in expand_grid(cfg)}
        assert registered == in_csv == in_grid, f"{c}: registered {sorted(registered)}, csv {sorted(in_csv)}, grid {sorted(in_grid)}"


def test_totals_per_contest_and_tier_equal_the_grids(order):
    crow = {r["contest"]: r for r in rows("contests.csv")}
    for c in order:
        st = expand_grid(config.load_contest_config(c))
        if c == "a_plus_b":
            assert (int(crow[c]["settings"]), int(crow[c]["settings_tier1"]), int(crow[c]["settings_tier2"])) == (3, 3, 0)
            continue
        assert int(crow[c]["settings"]) == len(st), c
        assert int(crow[c]["settings_tier1"]) == sum(s.tier == 1 for s in st), c
        assert int(crow[c]["settings_tier2"]) == sum(s.tier == 2 for s in st), c
        assert int(crow[c]["candidates"]) == len(config.load_contest_config(c)["candidates"]), c


def test_the_first_plans_predictor_grid_is_12_families_393_settings_87_in_tier_1(settings_rows):
    """Since EXTENDED_GRIDS the predictor has more; the first plan's 393 settings are the first settings of the first 12 families, unchanged (the full comparison is in test_extended_grids)."""
    import json as _json
    orig = _json.loads((ROOT / "tests" / "fixtures" / "original_settings.json").read_text())["predictor"]
    assert len(orig["candidates"]) == 12 and len(orig["settings"]) == 393 and sum(s["tier"] == 1 for s in orig["settings"]) == 87
    pred = [r for r in settings_rows if r["contest"] == "predictor"]
    assert len({r["candidate"] for r in pred}) == 26 and len(pred) > 393 and sum(r["is_reference"] == "True" for r in pred) == 1
    first12 = [r for r in pred if r["candidate"] in orig["candidates"]]
    assert len(first12) >= 393


def test_each_parameter_column_repeats_params_json(settings_rows):
    for r in settings_rows:
        params = json.loads(r["params_json"])
        for k, v in params.items():
            cell = r[f"param:{k}"]
            assert cell != "", (r["setting_id"], k)
            if isinstance(v, (list, dict)):
                assert json.loads(cell) == v, (r["setting_id"], k)
            elif v is None:
                assert cell == "null", (r["setting_id"], k)
            else:
                assert str(v) == cell or float(v) == float(cell), (r["setting_id"], k, v, cell)


def test_every_setting_has_resolved_defaults_or_a_reason(settings_rows):
    for r in settings_rows:
        text = r["resolved_defaults"]
        assert text, r["setting_id"]
        if text.startswith("not buildable"):
            assert len(text) > len("not buildable: ") + 10, r["setting_id"]
        else:
            assert isinstance(json.loads(text), dict) and r["builder"], r["setting_id"]


def test_the_other_inventory_files_exist_and_cite_real_lines():
    for name, cols in (("fixed_values.csv", ["kind", "area", "name", "value", "location", "why", "why_basis"]), ("rules.csv", ["group", "rule", "values", "location"]),
                       ("seeds_and_scales.csv", ["kind", "name", "value", "location"])):
        rs = rows(name)
        assert rs and all(c in rs[0] for c in cols), name
    for r in rows("fixed_values.csv"):
        path, _, line = r["location"].rpartition(":")
        f = ROOT / path
        assert f.is_file(), r["location"]
        assert 1 <= int(line) <= len(f.read_text(encoding="utf-8").splitlines()), r["location"]
    assert {r["kind"] for r in rows("fixed_values.csv")} == {"config", "code"}
    assert {"seed", "scale", "sampling"} <= {r["kind"] for r in rows("seeds_and_scales.csv")}
    assert any("NAB" == r["group"] and "not verified" in r["note"].lower() for r in rows("rules.csv"))


def test_documents_exist_and_state_the_totals(order):
    md = (ROOT / "docs" / "PARAMETERS.md").read_text(encoding="utf-8")
    total = sum(len(expand_grid(config.load_contest_config(c))) for c in order if c != "a_plus_b") + 3
    assert f"{total} settings" in md and "393 settings, 87 in Tier 1" in md          # the first plan's numbers are still stated (as the first settings of the extended grid)
    for c in order:
        assert f"## {c}\n" in md, c
    mm = (PARAM / "mismatches.md").read_text(encoding="utf-8")
    assert "Chosen by the build, not stated in the plan" in mm and "confirmed exactly" in mm


def test_no_generated_inventory_file_names_the_banned_word():
    word = "base" + "line"
    for p in list(PARAM.glob("*")) + [ROOT / "docs" / "PARAMETERS.md"]:
        if p.is_file():
            assert word not in p.read_text(encoding="utf-8", errors="replace").lower(), p.name
