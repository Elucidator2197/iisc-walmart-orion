"""AG6 decision 2: nothing served is derived from the availability of raw-text (or any log) data.

The served pipeline is A (metric detectors + event-ID count detectors, fusion) and A+B. This test fails if a served score set, fusion
input or configuration carries a flag built from availability, if the A+B / fusion code still mentions such a flag, or if a served
detector contest lists a candidate that reads raw text.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd

from ew.core import config
from ew.fusion.base import FusionData, design
from ew.predictor import a_plus_b as AB

ROOT = Path(__file__).resolve().parents[2]
RAW_TEXT_KINDS = {"drain_markov", "markov", "lstm", "drain", "sequence"}


def test_no_flag_in_the_served_configs():
    for name in ("a_plus_b", "fusion"):
        text = "\n".join(l.split("#")[0] for l in (ROOT / "configs" / "contests" / f"{name}.yaml").read_text().splitlines())
        assert not re.search(r"no_log|no-log|has_text|has_log|availab", text), name
    cfg = config.load_contest_config("a_plus_b")["a_plus_b"]
    assert "no_log_flag" not in cfg and "log_contest" not in cfg


def test_no_flag_in_the_served_code():
    for f in ("src/ew/predictor/a_plus_b.py", *[str(p.relative_to(ROOT)) for p in (ROOT / "src/ew/fusion").glob("*.py")]):
        code = "\n".join(l for l in (ROOT / f).read_text().splitlines() if not l.strip().startswith(("#", '"""')))
        assert not re.search(r"\bno_log\b|ab_no_log|\.no_log|has_text", code), f


def test_attach_scores_adds_only_score_columns():
    df = pd.DataFrame({"pc_key": ["a", "b"], "ref_day": pd.to_datetime(["2026-09-01"] * 2)})
    assert AB.attach_scores(df, "2026-W36", "none", {"score_sets": {"none": 0}, "detector_contests": []}, "valid")[1] == []


def test_the_fusion_design_matrix_holds_only_percentile_columns():
    p = np.array([[0.2, np.nan, 0.7], [0.9, 0.4, 0.1]])
    x = design(p, 2)
    assert x.shape == (2, 3) and x[0, 1] == 0.5 and np.isfinite(x).all()                  # missing = median percentile, no extra column
    assert design(p, 2, interaction=True).shape == (2, 4)                                 # only the interaction term may be added


def test_served_detector_contests_read_no_raw_text():
    ab = config.load_contest_config("a_plus_b")["a_plus_b"]
    assert set(ab["detector_contests"]) == {"metric_detectors", "log_detectors"}
    log = config.load_contest_config("log_detectors")
    for c in log["candidates"]:
        src = str(c.get("source", ""))
        assert "raw" not in src and "text" not in src and c["name"] not in RAW_TEXT_KINDS, c["name"]
