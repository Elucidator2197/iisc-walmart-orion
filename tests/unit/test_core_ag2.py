"""Unit tests for the AG2 additions to core: path redirect, scrubber, config checks, rule loading."""

import copy
import getpass
from pathlib import Path

import pytest
import yaml

from ew.contest import selector
from ew.contest.runner import get_installed_packages_info, setting_id
from ew.core import config, paths, privacy


def test_results_root_redirect_applies_to_every_output_path(results_root):
    assert paths.get_results_dir("c") == results_root / "c"
    assert paths.get_status_path() == results_root / "_status.json"
    assert paths.get_run_path("r1") == results_root / "_runs" / "r1.json"
    assert paths.get_lock_path() == results_root / "_runner.lock"
    assert paths.get_table_path("c", "t") == results_root / "c" / "tables" / "t.csv"
    assert paths.get_prediction_path("c", "k") == results_root / "c" / "predictions" / "k.parquet"


def test_scrub_text_removes_root_home_and_login_name():
    text = f"File {paths.get_root()}/src/x.py in {Path.home()}/cache by {getpass.getuser()}"
    out = privacy.scrub_text(text)
    assert str(paths.get_root()) not in out and str(Path.home()) not in out
    if len(getpass.getuser()) >= 3:
        assert getpass.getuser() not in out


def test_salted_keys_are_stable_and_hide_the_value():
    k = privacy.key("PC-12345")
    assert k == privacy.key("pc-12345") and k.startswith("pc_") and "12345" not in k


def test_contest_config_rejects_bad_selection_and_scale_keys(tmp_path):
    good = config.load_contest_config("toy")
    bad = copy.deepcopy(good)
    bad["selection"]["bogus"] = 1
    p = tmp_path / "bad.yaml"
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError, match="selection"):
        config.load_contest_config(p)

    bad = copy.deepcopy(good)
    bad["scales"]["smoke"]["weeks"] = 3
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError, match="scale"):
        config.load_contest_config(p)

    bad = copy.deepcopy(good)
    bad["candidates"] = [{"family": "x"}]
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError, match="name"):
        config.load_contest_config(p)


def test_rules_come_from_yaml_not_code():
    proj, toy = config.load_project_config(), config.load_contest_config("toy")
    rules = selector.rules_from_config(proj, toy)
    assert rules["margin"] == 0.006 and rules["switching"] == {"min_gain": 0.008, "folds_better": 3}
    assert rules["addon"] == {"min_gain": 0.02, "folds_better": 3}
    assert rules["finalists"]["per_family"] == 2 and rules["finalists"]["max_per_family"] == 4
    toy["selection"]["margin"] = 0.01                                   # a YAML change changes the rule
    assert selector.rules_from_config(proj, toy)["margin"] == 0.01


def test_packages_info_has_psutil_and_shap():
    info = get_installed_packages_info()
    assert info["psutil"] != "not_installed" and info["shap"] != "not_installed"


def test_setting_id_is_order_independent():
    assert setting_id("a", {"x": 1, "y": 2}) == setting_id("a", {"y": 2, "x": 1})
    assert setting_id("a", {"x": 1}) != setting_id("b", {"x": 1})
