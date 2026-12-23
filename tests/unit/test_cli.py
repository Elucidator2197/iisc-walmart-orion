"""Unit tests for the ew CLI exit codes.

Every command is built (AG8 built the last ones: freeze, score-locked, report, privacy-scan and docs), so no command exits 2 as "not built yet".
The runner commands, freeze, score-locked, report, privacy-scan and docs are never run here on the real folders (they refuse: tests/unit/test_real_folders_refused.py): only
`--help` is called, which starts nothing.
The snapshot command returns 0 on success.
The env command returns 0 when all packages are present (or 1 if some are missing).
"""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PY, "-m", "ew"] + args,
        cwd=str(ROOT),
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )


def test_no_command_is_left_unbuilt() -> None:
    """The table of unbuilt commands is empty since AG8 built the last one (report); `_stub` and its exit code 2 are no longer reachable."""
    from ew import __main__ as cli
    assert cli._NOT_BUILT == {}


@pytest.mark.parametrize("cmd", ["smoke", "plan", "run", "status", "doctor", "audit", "probe-audit", "freeze", "score-locked", "report", "privacy-scan", "docs"])
def test_the_commands_exist_and_are_wired_without_running_them(cmd: str) -> None:
    """`--help` only: the command parses and prints its usage (exit 0); nothing is started."""
    result = _run([cmd, "--help"])
    assert result.returncode == 0 and "usage" in result.stdout.lower(), result.stderr


@pytest.mark.parametrize("cmd", ["freeze", "score-locked", "report", "docs"])
def test_the_commands_with_a_scale_take_full_dev_and_smoke(cmd: str) -> None:
    out = _run([cmd, "--help"]).stdout.replace(" ", "").replace("\n", "")
    assert "--scale{full,dev,smoke}" in out


def test_the_makefile_targets_call_the_commands():
    text = (ROOT / "Makefile").read_text()
    for target, cmd in (("smoke", "-m ew smoke"), ("plan", "-m ew plan"), ("run", "caffeinate -i $(PY) -m ew run --tier $(TIER)"), ("status", "-m ew status"),
                        ("doctor", "-m ew doctor"), ("audit", "-m ew audit"), ("freeze", "-m ew freeze"), ("score-locked", "-m ew score-locked"), ("report", "-m ew report"),
                        ("docs", "-m ew docs"), ("privacy", "-m ew privacy-scan"), ("snapshot", "-m ew snapshot --name $(NAME)")):
        assert f"\n{target}:" in text and cmd in text, target
    assert ".PHONY: " in text and all(t in text.split(".PHONY:")[1].splitlines()[0].split() for t in ("freeze", "score-locked", "report", "docs", "privacy"))


def test_make_report_audits_first_and_writes_the_documents_after_the_report():
    block = (ROOT / "Makefile").read_text().split("\nreport:\n")[1].split("\n\n")[0].splitlines()
    assert [ln.strip() for ln in block] == ["$(PY) -m ew audit", "$(PY) -m ew report", "$(PY) -m ew docs"]


def test_the_readme_has_ten_lines_of_how_to_run_and_names_the_last_commands() -> None:
    text = (ROOT / "README.md").read_text()
    block = text.split("## How to run")[1].split("```")[1].strip().splitlines()
    assert len(block) == 10, block
    assert [ln.split()[0] for ln in block] == ["make"] * 10
    for target in ("freeze", "score-locked", "report", "privacy", "snapshot"):
        assert any(ln.split()[1] == target for ln in block), target
    assert ("base" + "line") not in text.lower()


def test_env_exits_0_or_1() -> None:
    """env exits 0 if all packages import, 1 if any are missing."""
    result = _run(["env"])
    assert result.returncode in (0, 1), (
        f"`ew env` returned {result.returncode}, expected 0 or 1"
    )


def test_snapshot_exits_0_on_new_name_and_writes_into_the_folder_the_variable_names(tmp_path) -> None:
    """Snapshot with a unique name exits 0. EW_SNAPSHOT_DIR sends it to a temporary folder, so a test run no longer adds a cli_test_* snapshot to the real _snapshots/."""
    import os
    import time
    name = f"cli_test_{time.strftime('%H%M%S')}"
    before = set(p.name for p in (ROOT / "_snapshots").iterdir()) if (ROOT / "_snapshots").is_dir() else set()
    result = subprocess.run([PY, "-m", "ew", "snapshot", "--name", name], cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", "EW_SNAPSHOT_DIR": str(tmp_path / "snaps")},
                            capture_output=True, text=True)
    assert result.returncode == 0, (
        f"`ew snapshot` returned {result.returncode}\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )
    made = list((tmp_path / "snaps").iterdir())
    assert len(made) == 1 and made[0].name.endswith(name) and (made[0] / "MANIFEST.sha256").is_file() and (made[0] / "src" / "ew" / "__main__.py").is_file()
    after = set(p.name for p in (ROOT / "_snapshots").iterdir()) if (ROOT / "_snapshots").is_dir() else set()
    assert after == before and os.environ.get("EW_SNAPSHOT_DIR") is None
