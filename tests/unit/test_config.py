"""Unit tests for ew.core.config."""

import tempfile
from pathlib import Path
import pytest
import yaml

from ew.core.config import load_project_config, load_contest_config


def test_load_project_config_default():
    cfg = load_project_config()
    assert "paths" in cfg
    assert "weeks" in cfg
    assert cfg["disk_floor_gb"] == 15.5
    assert cfg["scales"]["full"]["healthy_per_case"] == 50


def test_load_project_config_missing_section(tmp_path):
    bad_yaml = tmp_path / "bad_project.yaml"
    bad_yaml.write_text("paths: {}\n")
    with pytest.raises(ValueError, match="Missing required section"):
        load_project_config(bad_yaml)


def test_load_project_config_extra_section(tmp_path):
    # Copy valid project config and add an illegal key
    valid_cfg = load_project_config()
    valid_cfg["forbidden_extra"] = 123
    bad_yaml = tmp_path / "extra_project.yaml"
    with bad_yaml.open("w") as f:
        yaml.safe_dump(valid_cfg, f)
    with pytest.raises(ValueError, match="Unrecognized section"):
        load_project_config(bad_yaml)


def test_load_contest_config_valid(tmp_path):
    contest_yaml = tmp_path / "test_contest.yaml"
    data = {
        "contest": "test_contest",
        "metric": "roc_auc",
        "candidates": [
            {"name": "m1", "family": "f1", "grid": []}
        ]
    }
    with contest_yaml.open("w") as f:
        yaml.safe_dump(data, f)

    loaded = load_contest_config(contest_yaml)
    assert loaded["contest"] == "test_contest"
    assert loaded["metric"] == "roc_auc"


def test_load_contest_config_missing_key(tmp_path):
    bad_contest = tmp_path / "bad_contest.yaml"
    data = {"contest": "bad"}
    with bad_contest.open("w") as f:
        yaml.safe_dump(data, f)

    with pytest.raises(ValueError, match="Missing required key"):
        load_contest_config(bad_contest)


def test_load_contest_config_extra_key(tmp_path):
    bad_contest = tmp_path / "bad_contest.yaml"
    data = {
        "contest": "bad",
        "metric": "roc_auc",
        "candidates": [],
        "invalid_key": "xyz"
    }
    with bad_contest.open("w") as f:
        yaml.safe_dump(data, f)

    with pytest.raises(ValueError, match="Unrecognized key"):
        load_contest_config(bad_contest)

