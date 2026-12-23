"""`python -m ew report [--scale full|dev|smoke]` (PLAN 12 "Reports", gate G7): build every table and figure listed in configs/report.yaml from the stored rows of results/ only,
write each with its sidecar (the stored rows behind every number), the manifest, docs/RESULTS.md, and run the G7 check on what was written.

Order: check the lists of the config (every builder exists, every deferred item of the thesis plan is an entry); build each table and figure (an item results/ cannot support is
written to the manifest as "not built" with its reason, never filled in by hand; an unexpected error is "failed" and makes the command exit 1); write the manifest and RESULTS.md;
run gate G7 (ew.report.verify) and save reports/g7_check.csv. Exit code 0 = every built item passed G7 and nothing failed; 1 = a failure; 3 = refused by the guard.
A smoke or dev scale report runs only on a temporary root (the guard refuses it on the real folders) and writes reports/_<scale>/ and docs/_<scale>/RESULTS.md.
Generated files are replaced only when their content changed (ew.report.write), so a rebuild on the same results leaves every file as it was. Settings: configs/report.yaml.
"""

from __future__ import annotations

import sys
import traceback
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths
from ew.core.privacy import scrub_text
from ew.orchestrate import guard
from ew.report import figure as FG
from ew.report import manifest as MF
from ew.report import registry as REG
from ew.report import results_md
from ew.report import verify as VF
from ew.report import write as W
from ew.report.cell import NotBuilt
from ew.report.context import Ctx
from ew.report.sources import Sources

FAILED = "failed"


@dataclass
class Outcome:
    """What a report build produced."""
    manifest: pd.DataFrame
    check: pd.DataFrame
    problems: List[str]

    @property
    def ok(self) -> bool:
        return not self.problems and not (self.manifest["status"] == FAILED).any() and VF.passed(self.check)


def _guard(scale: str) -> None:
    if scale == "full":
        guard.require_temp_root("report")
    else:
        guard.require_temp_root_always(f"report --scale {scale}")


def build_item(ctx: Ctx, kind: str, spec: Dict[str, Any], scale: str) -> Dict[str, Any]:
    """Build one table or figure; returns its manifest line."""
    name = spec["builder"]
    if name == REG.NOT_BUILT:
        return MF.entry(kind, spec, scale, MF.NOT_BUILT, spec["reason"])
    try:
        if kind == "table":
            table = REG.TABLES[name](ctx, spec)
            info = W.write_table_files(table, paths.get_report_table_path(spec["id"], scale), paths.get_report_table_keys_path(spec["id"], scale), ctx.decimals)
        else:
            result = REG.FIGURES[name](ctx, spec)
            table = result.table
            info = FG.write_figure(result, spec["title"], paths.get_report_figure_path(spec["id"], scale), paths.get_report_figure_data_path(spec["id"], scale),
                                   paths.get_report_figure_keys_path(spec["id"], scale), ctx.decimals, ctx.rep["figure_size"], int(ctx.rep["dpi"]))
    except NotBuilt as exc:
        return MF.entry(kind, spec, scale, MF.NOT_BUILT, str(exc))
    except Exception as exc:                                                       # a bug in a builder: say so, keep going, exit 1
        print(scrub_text(f"{kind} {spec['id']} failed:\n{traceback.format_exc()}"), file=sys.stderr)
        return MF.entry(kind, spec, scale, FAILED, f"{type(exc).__name__}: {exc}")
    return MF.entry(kind, spec, scale, MF.BUILT, "", table, info)


def build(scale: str = "full", src: Optional[Sources] = None, cfg: Optional[Dict[str, Any]] = None) -> Outcome:
    """Build the whole report of a scale (no guard: `run` is the command). `src` can be replaced (tests give rows counted by status only)."""
    cfg = cfg or config.load_section("report")
    problems = REG.problems(cfg)
    if problems:
        return Outcome(MF.frame([]), pd.DataFrame(columns=VF.CHECK_COLUMNS), problems)
    src = src or Sources(scale, cfg["report"])
    ctx = Ctx(src, cfg)
    entries = [build_item(ctx, kind, spec, scale) for kind, specs in (("table", cfg["tables"]), ("figure", cfg["figures"])) for spec in specs]
    MF.write(scale, entries)
    manifest = MF.read(scale)
    check = VF.verify(scale, src, manifest)
    W.write_if_changed(paths.get_report_check_path(scale), W.csv_bytes(check))
    results_md.write(scale, cfg, manifest)
    return Outcome(manifest, check, [])


def summary(out: Outcome, scale: str) -> List[str]:
    """The console text of a build: counts by status, the G7 result and the reason of every item not built."""
    if out.problems:
        return [f"report refused: configs/report.yaml has {len(out.problems)} problem(s)"] + [f"  {p}" for p in out.problems]
    m, c = out.manifest, out.check
    lines = [f"report scale={scale}: " + ", ".join(f"{kind}s {int(((m['kind'] == kind) & (m['status'] == MF.BUILT)).sum())} built of {int((m['kind'] == kind).sum())}" for kind in ("table", "figure"))
             + f"; not built {int((m['status'] == MF.NOT_BUILT).sum())}; failed {int((m['status'] == FAILED).sum())}"]
    items = c[c["kind"].isin(["table", "figure"]) & (c["failures"] != "")]
    lines.append(f"G7: {len(items)} item(s) checked, {int((items['status'] == VF.FAIL).sum())} failed, {int((c['status'] == VF.ORPHAN).sum())} orphan file(s): " + ("passed" if VF.passed(c) else "FAILED"))
    lines += [f"  FAIL {r.kind} {r.id} row {r.row} column {r.column}: {r.reason}" for r in c[(c["status"] == VF.FAIL) & (c["reason"] != "")].head(20).itertuples(index=False)]
    lines += [f"  not built {r.kind} {r.id}: {r.reason[:110]}" for r in m[m["status"] == MF.NOT_BUILT].itertuples(index=False)]
    lines += [f"  failed {r.kind} {r.id}: {r.reason[:110]}" for r in m[m["status"] == FAILED].itertuples(index=False)]
    return lines


def run(scale: str = "full") -> int:
    """The command: guard, build, print the summary, exit code."""
    _guard(scale)
    out = build(scale)
    print(scrub_text("\n".join(summary(out, scale))))
    if scale == "full":                                                            # ROUNDS step 6: reports/rounds/<round>/ and a section in docs/RESULTS.md
        from ew.rounds import report as rounds_report
        built = rounds_report.build_all()
        rounds_report.append_to_results_md(built, scale)
        print(f"rounds report: {len(built['files'])} file(s) in reports/rounds/")
    return 0 if out.ok else 1
