"""STEP 3C check 1: every line of docs/parameters/mismatches.md that records a difference or a note names a decision, and the decision is written in docs/DECISIONS.md."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = ("## Differences, grid by grid", "## Differences, structural and by rule", "## Differences the plan or the open questions already record", "## Notes the plan carries beside a grid")


def _lines():
    text = (ROOT / "docs" / "parameters" / "mismatches.md").read_text(encoding="utf-8")
    out, active = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            active = line.startswith(SECTIONS)
            continue
        if active and line.startswith("- ") and not line.startswith("- none"):
            out.append(line)
    return out


def test_every_difference_and_note_line_names_a_decision_that_exists():
    decisions = (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
    lines = _lines()
    assert len(lines) >= 30
    bad = [l[:100] for l in lines if "[NO DECISION]" in l or not re.search(r"\[decision 3C-M\d+\]", l)]
    assert not bad, bad
    missing = sorted({m for l in lines for m in re.findall(r"\[decision (3C-M\d+)\]", l) if f"**{m}**" not in decisions})
    assert not missing, missing


def test_not_built_lists_only_gaps_the_plan_records_and_nothing_it_needs():
    text = (ROOT / "docs" / "parameters" / "not_built.md").read_text(encoding="utf-8")
    second = text.split("## Not built, and the plan itself records why")[1]
    rows = [l for l in second.splitlines() if l.startswith("| ") and not l.startswith("| #") and not l.startswith("|---")]
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert rows and all("docs/PLAN.md" in r for r in rows)
    for gone in ("Fix classifier, Tier 2", "Ticket helper", "disk and SMART", "Add-on group \"battery\""):
        assert gone not in second, gone
