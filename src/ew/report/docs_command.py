"""`python -m ew docs [--scale full|dev|smoke]` (AG8): generate docs/STUDIES.md (from the contest YAMLs and the winner files of the scale) and docs/DATA_CATALOG.md (from the schemas of
the stores), each with the CSV files it is built from, then check what was written: every number of STUDIES.md is read again from its source and every number written in the text
is recorded (ew.report.docs_studies.verify), and the stores are read again and compared with the saved catalog (ew.report.docs_catalog.verify).

A contest without a winner file at the scale is listed as not run, which is not a problem; a winner file the reader cannot read, a failed check or a problem of configs/studies.yaml
is, and makes the command exit 1. Exit code 0 = nothing wrong; 3 = refused by the guard. The full scale writes docs/; a smoke or dev scale writes docs/_<scale>/ and runs only on a
temporary root (the guard refuses it on the real folders). The catalog is of the stores and has no scale: on a temporary root without a store it is skipped. Files are replaced only
when their content changed, so a second run leaves every file as it was.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ew.core.privacy import scrub_text
from ew.orchestrate import guard
from ew.report import docs_catalog as DC
from ew.report import docs_studies as DS


@dataclass
class Outcome:
    """What `docs` produced: the counts of both documents and the problems found."""
    scale: str
    studies: Dict[str, Any] = field(default_factory=dict)
    catalog: Optional[Dict[str, Any]] = None
    problems: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def _guard(scale: str) -> None:
    if scale == "full":
        guard.require_temp_root("docs")
    else:
        guard.require_temp_root_always(f"docs --scale {scale}")


def build(scale: str = "full") -> Outcome:
    """Write both documents and check them (no guard: `run` is the command)."""
    found = DS.problems()
    if found:
        return Outcome(scale, problems=[f"configs/studies.yaml: {p}" for p in found])
    studies = DS.build(scale)
    out = Outcome(scale, studies=DS.write(scale, studies))
    out.problems += [f"study {s.contest} is unreadable: {s.result}" for s in studies if s.status == DS.UNREADABLE]
    out.problems += [f"STUDIES: {f}" for f in DS.verify(scale)]
    store = DC.store_root()
    if store.is_dir():
        out.catalog = DC.write(store)
        out.problems += [f"DATA_CATALOG: {f}" for f in DC.verify(store)]
    elif scale == "full":
        out.problems.append("DATA_CATALOG: there is no store to catalogue (data/store/ does not exist)")
    return out


def summary(out: Outcome) -> List[str]:
    """The console text of a run."""
    if not out.studies:
        return [f"docs refused: configs/studies.yaml has {len(out.problems)} problem(s)"] + [f"  {p}" for p in out.problems]
    s, c = out.studies, out.catalog
    lines = [f"docs scale={out.scale}: studies {s['studies']} (read {s['read']}, not run {s['not_run']}, unreadable {s['unreadable']}), {s['numbers']} numbers recorded"]
    lines.append(f"data catalog: {c['tables']} tables, {c['columns']} columns, {c['files']} files read, {c['locked_not_opened']} locked-week file(s) not opened" if c
                 else "data catalog: not written (no store)")
    lines.append("checks: " + ("passed" if out.ok else f"{len(out.problems)} problem(s)"))
    return lines + [f"  {p}" for p in out.problems[:20]]


def run(scale: str = "full") -> int:
    """The command: guard, build, print the summary, exit code."""
    _guard(scale)
    out = build(scale)
    print(scrub_text("\n".join(summary(out))))
    return 0 if out.ok else 1
