"""ROUNDS step 2: no round target sets a time limit anywhere. The engine's `max_seconds` exists (ew.contest.runner) but no command passes it; the round code refuses it."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_no_round_module_passes_a_time_limit():
    for f in sorted((ROOT / "src" / "ew" / "rounds").glob("*.py")):
        text = f.read_text()
        code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
        for m in re.finditer(r"max_seconds\s*=\s*([^,)\n]+)", code):
            assert m.group(1).strip() == "None", f"{f.name}: max_seconds={m.group(1)}"
        assert "stage1_seconds" not in code and "stage2_seconds" not in code and "time_limit" not in code and "timeout" not in code.replace("no time limit", ""), f.name


def test_the_makefile_round_targets_have_no_time_limit():
    text = (ROOT / "Makefile").read_text()
    targets = text[text.index("round0:"):]
    assert "timeout" not in targets and "--max-seconds" not in targets and "ulimit" not in targets and "gtimeout" not in targets
    for t in ("round0", "round1", "screen1", "round2", "screen2", "round3", "round4"):
        assert f"{t}:" in targets


def test_the_cli_has_no_time_flag():
    from ew import __main__ as m
    import inspect
    src = inspect.getsource(m)
    assert "--max-seconds" not in src and "--time-limit" not in src and "--timeout" not in src
