"""Unit tests for the project layout.

Checks that every folder and __init__.py required by the plan exists,
and that no file or folder in the new tree has 'v4', 'v5' or 'v6' in its name.
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# Folders that must exist
# ---------------------------------------------------------------------------

REQUIRED_DIRS = [
    "src/ew",
    "src/ew/core",
    "src/ew/contest",
    "src/ew/data",
    "src/ew/cases",
    "src/ew/detectors",
    "src/ew/detectors/metric",
    "src/ew/detectors/log",
    "src/ew/classifiers",
    "src/ew/fusion",
    "src/ew/predictor",
    "src/ew/explain",
    "src/ew/explain/kg",
    "src/ew/evaluation",
    "src/ew/serving",
    "src/ew/orchestrate",
    "src/ew/freeze",
    "src/ew/report",
    "tests/unit",
    "tests/smoke",
    "tests/gates",
    "tests/fixtures",
    "tests/toy",
    "data/store",
    "data/cases",
    "data/features",
    "results",
    "models",
    "reports",
    "docs/reference",
    "docs/build_log",
    "_snapshots",
    "_archive",
    "configs/contests",
]

REQUIRED_INITS = [
    "src/ew/__init__.py",
    "src/ew/core/__init__.py",
    "src/ew/contest/__init__.py",
    "src/ew/data/__init__.py",
    "src/ew/cases/__init__.py",
    "src/ew/detectors/__init__.py",
    "src/ew/detectors/metric/__init__.py",
    "src/ew/detectors/log/__init__.py",
    "src/ew/classifiers/__init__.py",
    "src/ew/fusion/__init__.py",
    "src/ew/predictor/__init__.py",
    "src/ew/explain/__init__.py",
    "src/ew/explain/kg/__init__.py",
    "src/ew/evaluation/__init__.py",
    "src/ew/serving/__init__.py",
    "src/ew/orchestrate/__init__.py",
    "src/ew/freeze/__init__.py",
    "src/ew/report/__init__.py",
    "tests/__init__.py",
    "tests/unit/__init__.py",
    "tests/smoke/__init__.py",
    "tests/gates/__init__.py",
    "tests/fixtures/__init__.py",
    "tests/toy/__init__.py",
]


@pytest.mark.parametrize("d", REQUIRED_DIRS)
def test_required_dir_exists(d: str) -> None:
    assert (ROOT / d).is_dir(), f"Missing required directory: {d}"


@pytest.mark.parametrize("f", REQUIRED_INITS)
def test_required_init_exists(f: str) -> None:
    assert (ROOT / f).is_file(), f"Missing __init__.py: {f}"


def test_every_folder_of_python_files_under_src_and_tests_is_a_package() -> None:
    """A folder that holds .py files has an __init__.py (so an import never depends on the working directory)."""
    missing = [p.relative_to(ROOT).as_posix() for base in ("src", "tests") for p in (ROOT / base).rglob("*")
               if p.is_dir() and "__pycache__" not in p.parts and any(p.glob("*.py")) and not (p / "__init__.py").is_file()]
    assert missing == [], missing


def test_no_versioned_names_in_new_tree() -> None:
    """No file or folder under src/, tests/, configs/, results/, models/, reports/,
    docs/ (excluding _archive) has v4, v5 or v6 in its name."""
    banned = {"v4", "v5", "v6"}
    scan_roots = ["src", "tests", "configs", "results", "models", "reports", "docs"]
    # One scratch capture of AG8 was named by mistake (a console listing); rule 3 forbids deleting or moving it, so it is the only name allowed (OQ-59).
    allowed = {"docs/build_log/AG8_counts/console/v5_defs.txt"}
    # 28 Oct 2026 (housekeeping): the 12 Step 0 inventory files below are named after the old files they describe (`..._v4`, `..._v6` is the end of that file's own name). Other Step 0 files
    # (FILES.csv, SOURCES.csv, JOIN_MAP.csv, DUPLICATES.md, _work/registry.json, run.log) refer to them by name, so they are allowed here and not renamed.
    allowed |= {
        "docs/eda/step0/_work/stats/archive__artifacts.parquet_v6.json",
        "docs/eda/step0/_work/stats/archive__demo__data__monthly_pull__controls.jsonl_v4.json",
        "docs/eda/step0/_work/stats/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.json",
        "docs/eda/step0/dict/archive__artifacts.parquet_v6.columns.csv",
        "docs/eda/step0/dict/archive__artifacts.parquet_v6.md",
        "docs/eda/step0/dict/archive__artifacts.parquet_v6.weeks.csv",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__controls.jsonl_v4.columns.csv",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__controls.jsonl_v4.md",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__controls.jsonl_v4.weeks.csv",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.columns.csv",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.md",
        "docs/eda/step0/dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.weeks.csv",
    }
    violations: list[str] = []
    for root_name in scan_roots:
        root = ROOT / root_name
        if not root.exists():
            continue
        for path in root.rglob("*"):
            # Skip the archive subtree inside docs if it exists
            if "_archive" in path.parts:
                continue
            if path.relative_to(ROOT).as_posix() in allowed:
                continue
            if path.relative_to(ROOT).as_posix().startswith("docs/mentor/"):         # STEP 3C: the mentor documents carry the version of the study they describe (v6_*.csv, V6_SUMMARY.md); they are documents, not code or results
                continue
            name = path.name.lower()
            for bw in banned:
                # match 'v4', 'v5', 'v6' as a word boundary token
                if (
                    name == bw
                    or name.startswith(bw + "_")
                    or name.startswith(bw + ".")
                    or f"_{bw}_" in name
                    or f"_{bw}." in name
                    or name.endswith(f"_{bw}")
                ):
                    violations.append(str(path.relative_to(ROOT)))
    assert not violations, "Versioned names found:\n" + "\n".join(violations)

