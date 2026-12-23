"""docs/STUDIES.md (AG8): one entry per contest of run_order with the question it answers, the method, the result, the decision and the reason, generated from the contest YAML
(configs/contests/<contest>.yaml) and the winner file of the scale (results/<contest>/winner.json; winner_<scale>.json for a smoke or dev document). The words around the numbers are
in configs/studies.yaml; the counts of the method are worked out from the YAML (ew.contest.grid.expand_grid) and the result, decision and reason are read from the winner file by
the reader that configs/studies.yaml names (ew.report.docs_readers). Every number is also written to docs/STUDIES.keys.csv (study, field, label, text, source, pointer), and `verify`
reads each one again from its source and compares it at the precision shown; it also finds a number written in the method, result, decision or reason of a study that is not in that
file (the counterpart of gate G7's "every numeric cell has a sidecar entry"). docs/STUDIES.index.csv lists each study with its status. A contest without a winner file is listed as not
run, never filled in. The quoted header of a YAML is the comment at the top of the file, as the file has it. Nothing here is typed by hand into the document; paths come from
ew.core.paths; files are replaced only when their content changed.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.report import docs_readers as DR
from ew.report import files as FL
from ew.report import write as W
from ew.report.cell import matches_text

READ, NOT_RUN, UNREADABLE = "read", "not run", "unreadable"
INDEX_COLUMNS = ["study", "title", "status", "source", "reader", "numbers"]
SECTION = re.compile(r"^## `([^`]+)`: ", re.M)
LABELLED = re.compile(r"^\*\*(Method|Result|Decision|Reason)\.\*\* (.*)$", re.M)


@dataclass
class Study:
    """One entry of STUDIES.md."""
    contest: str
    title: str
    question: str
    decides: str
    status: str
    source: str
    method: str = ""
    header: str = ""
    result: str = ""
    decision: str = ""
    reason: str = ""
    keys: List[Any] = field(default_factory=list)


def settings() -> Dict[str, Any]:
    return config.load_section("studies")


def problems(cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    """What is wrong with configs/studies.yaml: a contest of run_order without an entry, an entry of no contest, an unknown reader, a digit in a question or in `decides`."""
    cfg = cfg or settings()
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    out = [f"{c} is in run_order but has no entry in configs/studies.yaml" for c in order if c not in cfg["studies"]]
    out += [f"{c} has an entry in configs/studies.yaml but is not in run_order" for c in cfg["studies"] if c not in order]
    for c, e in cfg["studies"].items():
        if e.get("reader") not in DR.READERS:
            out.append(f"{c}: unknown reader {e.get('reader')!r}")
        for k in ("question", "decides", "title"):
            if not str(e.get(k, "")).strip():
                out.append(f"{c}: no {k}")
            elif re.search(r"\d", str(e[k])):
                out.append(f"{c}: the {k} holds a digit (a number belongs to a file, not to the words around it)")
    return out


def grid_counts(contest_cfg: Dict[str, Any]) -> Dict[str, int]:
    """Candidate entries, families and settings (all and by Tier) that the contest YAML lists."""
    got = expand_grid(contest_cfg)
    return {"candidates": len({s.candidate_name for s in got}), "families": len({s.family for s in got}), "total": len(got),
            "tier1": sum(1 for s in got if s.tier == 1), "tier2": sum(1 for s in got if s.tier == 2)}


def yaml_header(contest: str, max_lines: int) -> str:
    """The comment at the top of configs/contests/<contest>.yaml, joined into one text (without the file name that starts it)."""
    lines: List[str] = []
    for ln in (paths.get_root() / "configs" / "contests" / f"{contest}.yaml").read_text(encoding="utf-8").splitlines():
        if not ln.startswith("#"):
            break
        lines.append(ln.lstrip("#").strip())
    if lines:
        lines[0] = re.sub(r"^configs/contests/\S+\s*[—:-]+\s*", "", lines[0])
    return " ".join(x for x in lines[:max_lines] if x)


def method_sentence(rec: DR.Recorder, cfg: Dict[str, Any]) -> str:
    """The counts and the selection settings of a contest YAML, in one sentence; every number is recorded with its pointer into the YAML."""
    rec.field = "method"
    counts = grid_counts(cfg)
    parts: List[str] = []
    if counts["total"]:
        n_cand, n_fam, n_set = counts["candidates"], counts["families"], counts["total"]
        parts.append(f"the YAML lists {rec.derived('candidate entries', n_cand, 'grid:candidates')} {DR.plural(n_cand, 'candidate entry', 'candidate entries')} in "
                     f"{rec.derived('families', n_fam, 'grid:families')} {DR.plural(n_fam, 'family', 'families')} and {rec.derived('settings listed', n_set, 'grid:total')} "
                     f"{DR.plural(n_set, 'setting', 'settings')} ({rec.derived('first-tier settings', counts['tier1'], 'grid:tier1')} in the first tier, "
                     f"{rec.derived('second-tier settings', counts['tier2'], 'grid:tier2')} in the second tier; settings that a contest makes at run time from another contest's winner are not counted)")
    sel = cfg.get("selection") or {}
    text = [f"decided by {cfg.get('metric', sel.get('metric', '?'))}"]
    if "margin" in sel:
        text.append(f"settings within {rec.num('selection.margin', 'margin')} of the best are tied and the simpler one wins")
    if "switching" in sel:
        text.append(f"switching rule: gain of at least {rec.num('selection.switching.min_gain', 'switching gain')} and better in at least "
                    f"{rec.num('selection.switching.folds_better', 'switching folds')} folds")
    if "addon" in sel:
        text.append(f"add-on rule: gain of at least {rec.num('selection.addon.min_gain', 'add-on gain')} and better in at least {rec.num('selection.addon.folds_better', 'add-on folds')} folds")
    parts.append("; ".join(text))
    return "; ".join(parts)


def winner_source(contest: str, scale: str) -> str:
    return f"results/{contest}/{paths.get_winner_path(contest, scale).name}"


def build_study(contest: str, entry: Dict[str, Any], scale: str, cfg: Dict[str, Any]) -> Study:
    """Read one contest: its YAML, its winner file and the reader of its shape. A missing winner file is `not run`; a file the reader cannot read is `unreadable` with the error."""
    source = winner_source(contest, scale)
    s = Study(contest, entry["title"], entry["question"], entry["decides"], NOT_RUN, source)
    ycfg = config.load_contest_config(contest)
    yrec = DR.Recorder(contest, f"configs/contests/{contest}.yaml", ycfg, ycfg.get("metric", ""))
    try:
        s.method = method_sentence(yrec, ycfg)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        s.status, s.result = UNREADABLE, f"the contest YAML has a shape the method text cannot read: {type(exc).__name__}: {exc}"
        s.decision, s.reason = f"none: {s.decides}", "not readable"
        return s
    s.header = yaml_header(contest, int(cfg["output"]["yaml_header_lines_max"]))
    s.keys = list(yrec.rows)
    path = paths.get_winner_path(contest, scale)
    if not path.is_file():
        s.result = cfg["output"]["not_run"].format(file=source)
        s.decision = f"none yet: {s.decides}"
        s.reason = "no rule has been applied yet"
        return s
    body = json.loads(path.read_text(encoding="utf-8"))
    rec = DR.Recorder(contest, source, body, ycfg.get("metric", ""), cfg.get("rule_words") or {})
    try:
        parts = DR.READERS[entry["reader"]](rec, body)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        s.status = UNREADABLE
        s.result = f"the winner file has a shape the reader {entry['reader']} cannot read: {type(exc).__name__}: {exc}"
        s.decision, s.reason = f"none: {s.decides}", "not readable"
        return s
    s.status = READ
    s.result, s.decision, s.reason = parts.result, f"{s.decides}. Outcome: {parts.outcome}", parts.reason
    s.keys += rec.rows
    return s


def build(scale: str = "full", cfg: Optional[Dict[str, Any]] = None) -> List[Study]:
    """Every study of run_order, in order, for a scale."""
    cfg = cfg or settings()
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    return [build_study(c, cfg["studies"][c], scale, cfg) for c in order]


def keys_frame(studies: List[Study]) -> pd.DataFrame:
    return pd.DataFrame([k for s in studies for k in s.keys], columns=DR.KEY_COLUMNS, dtype=str)


def index_frame(studies: List[Study], cfg: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """One line per study: its status at this scale, the winner file it was read from, the reader and the count of recorded numbers."""
    cfg = cfg or settings()
    rows = [[s.contest, s.title, s.status, s.source, cfg["studies"][s.contest]["reader"], str(len(s.keys))] for s in studies]
    return pd.DataFrame(rows, columns=INDEX_COLUMNS, dtype=str)


def render(studies: List[Study], scale: str, cfg: Optional[Dict[str, Any]] = None) -> str:
    """The text of STUDIES.md."""
    cfg = cfg or settings()
    out = ["# Studies", "", " ".join(str(cfg["output"]["header"]).split()), "", f"Scale of this document: {scale}.", ""]
    note = " ".join(str(config.load_section("report")["report"].get("scale_notes", {}).get(scale, "")).split())
    out += ([note, ""] if note else []) + ["## Index", "", "| study | title | status | source |", "|---|---|---|---|"]
    out += [f"| `{s.contest}` | {s.title} | {s.status} | `{s.source}` |" for s in studies] + [""]
    for s in studies:
        out += [f"## `{s.contest}`: {s.title}", "", f"**Question.** {s.question}?" if not s.question.endswith("?") else f"**Question.** {s.question}", "",
                f"**Method.** {s.method}.", ""]
        if s.header:
            out += [f"> From the header of configs/contests/{s.contest}.yaml: {s.header}", ""]
        out += [f"**Result.** {s.result}", "", f"**Decision.** {s.decision}", "", f"**Reason.** {s.reason}", "", f"Source: `{s.source}`.", ""]
    return "\n".join(out).rstrip() + "\n"


def write(scale: str = "full", studies: Optional[List[Study]] = None) -> Dict[str, Any]:
    """Write docs/STUDIES.md, docs/STUDIES.keys.csv and docs/STUDIES.index.csv (only when their content changed); returns what was written."""
    studies = studies if studies is not None else build(scale)
    changed = W.write_if_changed(paths.get_studies_doc_path(scale), render(studies, scale))
    changed = W.write_if_changed(paths.get_studies_keys_path(scale), W.csv_bytes(keys_frame(studies))) or changed
    changed = W.write_if_changed(paths.get_studies_index_path(scale), W.csv_bytes(index_frame(studies))) or changed
    return {"studies": len(studies), "read": sum(s.status == READ for s in studies), "not_run": sum(s.status == NOT_RUN for s in studies),
            "unreadable": sum(s.status == UNREADABLE for s in studies), "numbers": sum(len(s.keys) for s in studies), "changed": changed}


def paragraphs(doc: str) -> Dict[str, Dict[str, str]]:
    """{study: {method|result|decision|reason: text}} of the labelled paragraphs of STUDIES.md (the quoted YAML header and the source line are not among them)."""
    parts = SECTION.split(doc)
    return {name: {m.group(1).lower(): m.group(2) for m in LABELLED.finditer(body)} for name, body in zip(parts[1::2], parts[2::2])}


def unrecorded(scale: str = "full") -> List[str]:
    """Numbers written in the method, result, decision or reason of a study that was read from its winner file but are not in docs/STUDIES.keys.csv, and recorded numbers
    that the document no longer holds (an edited document). Every number token counts: a number glued to a letter (top3, W39) is part of a name and is not one."""
    keys = pd.read_csv(paths.get_studies_keys_path(scale), dtype=str, keep_default_na=False)
    index = pd.read_csv(paths.get_studies_index_path(scale), dtype=str, keep_default_na=False)
    text = paragraphs(paths.get_studies_doc_path(scale).read_text(encoding="utf-8"))
    failures: List[str] = []
    for study in index.loc[index["status"] == READ, "study"]:
        have = Counter((r.field, r.text) for r in keys[keys["study"] == study].itertuples(index=False))
        for field_name, line in text.get(study, {}).items():
            for token in DR.NUMBER_TOKEN.findall(line):
                if have[(field_name, token)] > 0:
                    have[(field_name, token)] -= 1
                else:
                    failures.append(f"{study}: the number {token} written in the {field_name} is not recorded in {paths.get_studies_keys_path(scale).name}")
        left = sum(have.values())
        if left:
            failures.append(f"{study}: {left} recorded number(s) are not in the document any more")
    return failures


def verify(scale: str = "full") -> List[str]:
    """Read every number of docs/STUDIES.keys.csv again from its source and compare it with the text it was written with, and find numbers of the document that are not
    recorded; the list of what differs (empty = every number checks). A missing file of the document is a failure."""
    missing = [p.name for p in (paths.get_studies_doc_path(scale), paths.get_studies_keys_path(scale), paths.get_studies_index_path(scale)) if not p.is_file()]
    if missing:
        return [f"{name} does not exist: run python -m ew docs" for name in missing]
    keys = pd.read_csv(paths.get_studies_keys_path(scale), dtype=str, keep_default_na=False)
    bodies: Dict[str, Any] = {}
    failures: List[str] = unrecorded(scale)
    for r in keys.itertuples(index=False):
        try:
            if r.source not in bodies:
                if r.source.startswith("configs/"):
                    bodies[r.source] = config.load_contest_config(Path(r.source).stem)
                else:
                    bodies[r.source] = json.loads((paths.get_results_dir(r.source.split("/")[1]) / Path(r.source).name).read_text(encoding="utf-8"))
            body, pointer = bodies[r.source], r.pointer
            if pointer.startswith("grid:"):
                same = str(grid_counts(body)[pointer[5:]]) == r.text
            elif pointer.startswith("len:"):
                same = str(len(FL.pointer_value(body, pointer[4:]))) == r.text
            elif pointer.startswith("token"):
                index, _, inner = pointer[5:].partition(":")
                same = DR.NUMBER_TOKEN.findall(str(FL.pointer_value(body, inner)))[int(index)] == r.text
            else:
                same = matches_text(r.text, FL.pointer_value(body, pointer))
        except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
            failures.append(f"{r.study} / {r.label}: {r.source} #{r.pointer} cannot be read again ({type(exc).__name__})")
            continue
        if not same:
            failures.append(f"{r.study} / {r.label}: the document says {r.text} but {r.source} #{r.pointer} says otherwise")
    return failures
