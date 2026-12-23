"""fixed_values.csv, rules.csv and seeds_and_scales.csv of the parameter inventory (read only; see build_inventory.py).

fixed_values.csv has two kinds of rows, both with a file:line:
  * `config`: every scalar of configs/*.yaml and of the non-candidate blocks of configs/contests/*.yaml (the values are read from the files, line numbers from the
    YAML parser). A value that is the same in several contests is listed once with the contests in `also_in`.
  * `code`: every numeric literal and every string keyword argument that names a model, solver or metric in the source of the modules that fit, score, sample or
    select (ast scan; the literals 0, 1, -1, 0.0, 1.0 are left out unless they are the value of a named keyword argument or constant).
`why` is looked up, not written: the first line of docs/PLAN.md, docs/DECISIONS.md or docs/OPEN_QUESTIONS.md that holds the value and a word of the name
(`plan:LINE` ...), else the comment on the same line of the file (`comment: ...`), else "no reason found".
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml

from build_inventory import OUT, ROOT, line_of, load, project, run_order, write_csv

CODE_DIRS = ["predictor", "detectors", "fusion", "classifiers", "explain", "evaluation", "contest", "cases", "freeze"]
CODE_FILES = ["core/seeds.py", "core/hashing.py"]
SKIP_FILES = {"evaluation/figures.py", "evaluation/tables.py", "predictor/reproduce.py", "cases/reproduce.py", "cases/compare.py"}
CONFIG_FILES = ["project", "frame", "labels", "data", "evaluation", "explain", "freeze"]           # privacy, report, studies, catalog, local: reporting and secrets, not results
TRIVIAL = {0, 1, -1, 0.0, 1.0}
STR_KW = {"solver", "kernel", "penalty", "class_weight", "strategy", "method", "tree_method", "eval_metric", "loss", "metric", "linkage", "svd_solver", "dual", "space",
          "distance", "init", "average", "scoring", "side", "kind", "mode", "weights", "criterion", "multi_class", "out_of_bounds", "alternative", "nan_policy"}
SKIP_BOOL_KW = {"verbose", "copy", "ascending", "drop", "inplace", "keepdims", "ignore_index", "sort", "dropna", "numeric_only", "exist_ok", "parents", "check_finite",
                "disable_progressbar", "return_counts", "return_inverse", "return_index", "as_index", "observed", "validate", "allow_pickle", "strict", "append", "header", "echo",
                "capture_output", "text", "check", "reverse", "flush", "raw", "skipna", "warn_on_dtype", "silent", "quiet", "overwrite", "write", "show", "tight", "tight_layout"}
SKIP_KW = {"axis", "indent", "ensure_ascii", "index", "ddof", "decimals", "dpi", "figsize", "width", "height", "encoding", "errors", "mode", "level"}


# ------------------------------------------------------------------------------------------------ documents searched for the reason
def _docs() -> List[Tuple[str, List[str]]]:
    out = []
    for name in ("PLAN", "DECISIONS", "OPEN_QUESTIONS"):
        out.append((name, (ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8").splitlines()))
    return out


DOCS = _docs()
STOP = {"tier", "rank", "simplicity", "part", "kind", "type", "order", "name", "state", "test", "fold", "folds", "week", "weeks", "with", "from", "that", "this", "value", "values", "param", "params", "config", "seed", "default", "number", "size", "days", "rows", "mean", "none", "true", "false"}


def tokens(name: str) -> List[str]:
    return [t for t in re.split(r"[^a-zA-Z0-9]+", name.lower()) if len(t) >= 4 and t not in STOP and not t.isdigit()]


def value_pattern(value: Any) -> Optional[re.Pattern]:
    s = str(value)
    if isinstance(value, float) and value == int(value) and abs(value) < 1e6:
        s = str(int(value))
    if len(s) == 0 or len(s) > 40:
        return None
    return re.compile(r"(?<![\w.])" + re.escape(s) + r"(?![\w]|\.\d)")


def is_small(value: Any) -> bool:
    try:
        return abs(float(value)) < 10 and float(value) == int(float(value))
    except (TypeError, ValueError):
        return False


def module_docstring(rel: str) -> str:
    try:
        return ast.get_docstring(ast.parse((ROOT / rel).read_text(encoding="utf-8"))) or ""
    except (OSError, SyntaxError):
        return ""


def reason_for(name: str, value: Any, comment: str = "", rel: str = "", header: str = "") -> str:
    """plan/decisions/open_questions:LINE = a line that holds the value AND a word of the name (two words when the value is a small whole number); else the
    module docstring or file header that holds the value and a word of the name; else the comment on the line; else no reason found. A lookup, not a verified reason."""
    pat, toks = value_pattern(value), tokens(name)
    need = 2 if is_small(value) else 1
    if pat is not None and len(toks) >= need:
        for doc, lines in DOCS:
            for i, text in enumerate(lines, 1):
                low = text.lower()
                if pat.search(text) and sum(t in low for t in toks) >= need:
                    return f"{doc.lower()}:{i}"
        doc_text = header or (module_docstring(rel) if rel else "")
        for sent in re.split(r"(?<=[.;])\s+|\n", doc_text):
            if pat.search(sent) and sum(t in sent.lower() for t in toks) >= need:
                return f"{'file header' if header else 'module docstring'}: {' '.join(sent.split())[:140]}"
    if comment:
        return f"comment: {comment[:140]}"
    return "no reason found"


def file_header(path: Path) -> str:
    out = []
    for text in path.read_text(encoding="utf-8").splitlines():
        if text.startswith("#"):
            out.append(text.lstrip("# "))
        elif text.strip():
            break
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ config scan (values and YAML line numbers)
def walk(node: yaml.Node, path: str, out: List[Tuple[str, Any, int]], skip: Iterable[str] = ()) -> None:
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            key = str(k.value)
            if path == "" and key in skip:
                continue
            walk(v, f"{path}.{key}" if path else key, out, skip)
    elif isinstance(node, yaml.SequenceNode):
        scalars = all(isinstance(x, yaml.ScalarNode) for x in node.value)
        if scalars:
            vals = [yaml.safe_load(x.value) if x.tag.endswith(("int", "float", "bool", "null")) else x.value for x in node.value]
            out.append((path, vals, node.start_mark.line + 1))
        else:
            for i, x in enumerate(node.value):
                walk(x, f"{path}[{i}]", out, skip)
    elif isinstance(node, yaml.ScalarNode):
        v = node.value
        try:
            v = yaml.safe_load(f"x: {v}")["x"] if node.tag.endswith(("int", "float", "bool", "null")) else v
        except Exception:
            pass
        out.append((path, v, node.start_mark.line + 1))


def yaml_scalars(path: Path, skip: Iterable[str] = ()) -> List[Tuple[str, Any, int]]:
    out: List[Tuple[str, Any, int]] = []
    node = yaml.compose(path.read_text(encoding="utf-8"))
    if node is not None:
        walk(node, "", out, skip)
    return out


def area_of_config(rel: str) -> str:
    stem = Path(rel).stem
    return {"project": "project", "frame": "frame", "labels": "labels", "data": "data", "evaluation": "evaluation", "explain": "explain", "freeze": "freeze"}.get(stem, stem)


def config_rows() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for stem in CONFIG_FILES:
        rel = f"configs/{stem}.yaml"
        comments, head = comment_map(ROOT / rel), file_header(ROOT / rel)
        for path, value, line in yaml_scalars(ROOT / rel):
            rows.append({"kind": "config", "area": area_of_config(rel), "name": path, "value": value, "location": f"{rel}:{line}", "also_in": "",
                         "why": reason_for(path, value if not isinstance(value, list) else (value[0] if value else ""), comments.get(line, ""), header=head)})
    # contest YAMLs: everything except the candidate lists (their settings are in settings.csv)
    seen: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for e in run_order():
        c = e["contest"]
        rel = f"configs/contests/{c}.yaml"
        comments, head = comment_map(ROOT / rel), file_header(ROOT / rel)
        for path, value, line in yaml_scalars(ROOT / rel, skip=("candidates",)):
            key = (path, repr(value))
            if key in seen:
                seen[key]["also_in"] += ("; " if seen[key]["also_in"] else "") + c
                continue
            row = {"kind": "config", "area": c, "name": path, "value": value, "location": f"{rel}:{line}", "also_in": "",
                   "why": reason_for(path, value if not isinstance(value, list) else (value[0] if value else ""), comments.get(line, ""))}
            seen[key] = row
            rows.append(row)
    return rows


def comment_map(path: Path) -> Dict[int, str]:
    out = {}
    for i, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(r"\s#\s*(.+)$", text)
        if m:
            out[i] = m.group(1).strip()
    return out


# ------------------------------------------------------------------------------------------------ code scan
def area_of_code(rel: str) -> str:
    parts = rel.split("/")
    return parts[0] + ("/" + parts[1].removesuffix(".py") if len(parts) > 2 or parts[0] in ("predictor", "detectors", "fusion", "classifiers", "explain", "evaluation", "contest", "cases", "freeze") else "")


class Scan(ast.NodeVisitor):
    def __init__(self, rel: str, src: str):
        self.rel, self.lines, self.src = rel, src.splitlines(), src
        self.rows: List[Dict[str, Any]] = []
        self.func: List[str] = []
        self.done: set = set()
        self.in_sub = 0

    def comment(self, line: int) -> str:
        m = re.search(r"\s#\s*(.+)$", self.lines[line - 1]) if 0 < line <= len(self.lines) else None
        return m.group(1).strip() if m else ""

    def add(self, name: str, value: Any, line: int) -> None:
        key = (name, repr(value), line)
        if key in self.done:
            return
        self.done.add(key)
        where = f"{self.rel}:{line}"
        ctx = ".".join(self.func)
        label = f"{ctx}: {name}" if ctx else name
        self.rows.append({"kind": "code", "area": area_of_code(self.rel.removeprefix("src/ew/")), "name": label, "value": value, "location": where, "also_in": "",
                          "why": reason_for(name + " " + Path(self.rel).stem, value, self.comment(line), rel=self.rel)})

    def visit_FunctionDef(self, node):                                   # noqa: N802
        self.func.append(node.name)
        a = node.args
        defaults = list(zip(a.args[len(a.args) - len(a.defaults):], a.defaults)) + [(x, d) for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]
        for arg, d in defaults:
            if isinstance(d, ast.Constant) and isinstance(d.value, (int, float)) and not isinstance(d.value, bool) and d.value not in TRIVIAL:
                self.add(f"default {arg.arg}", d.value, d.lineno)
        self.generic_visit(node)
        self.func.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):                                      # noqa: N802
        self.func.append(node.name)
        self.generic_visit(node)
        self.func.pop()

    def visit_Assign(self, node):                                        # noqa: N802
        for t in node.targets:
            if isinstance(t, ast.Name) and isinstance(node.value, (ast.Constant, ast.List, ast.Tuple, ast.Set, ast.Dict)) and (t.id.isupper() or any(
                    isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) and n.value not in TRIVIAL for n in ast.walk(node.value))):
                seg = ast.get_source_segment(self.src, node.value) or ""
                if len(seg) <= 160 and any(isinstance(n, ast.Constant) and isinstance(n.value, (int, float, str)) and not isinstance(n.value, bool) for n in ast.walk(node.value)):
                    if not (isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and len(node.value.value) > 60) and node.value is not None:
                        if not (isinstance(node.value, ast.Constant) and node.value.value in TRIVIAL):
                            self.add(t.id, " ".join(seg.split()), node.lineno)
                            self.mark(node.value)
        self.generic_visit(node)

    def mark(self, node: ast.AST) -> None:
        for n in ast.walk(node):
            if isinstance(n, ast.Constant):
                self.done.add(("lit", n.lineno, n.col_offset))

    def visit_keyword(self, node):                                       # noqa: N802
        v = node.value
        if node.arg and isinstance(v, ast.Constant) and isinstance(v.value, bool) and node.arg not in SKIP_KW and node.arg not in SKIP_BOOL_KW:
            self.add(node.arg, v.value, v.lineno)                       # novelty=True, shuffle=True, ...
        if node.arg and isinstance(v, ast.Constant) and not isinstance(v.value, bool) and node.arg not in SKIP_KW:
            if isinstance(v.value, (int, float)) or (isinstance(v.value, str) and node.arg in STR_KW):
                self.add(node.arg, v.value, v.lineno)
                self.done.add(("lit", v.lineno, v.col_offset))
        self.generic_visit(node)

    def visit_Subscript(self, node):                                     # noqa: N802
        self.in_sub += 1
        self.generic_visit(node)
        self.in_sub -= 1

    def visit_Constant(self, node):                                      # noqa: N802
        v = node.value
        if self.in_sub or isinstance(v, bool) or not isinstance(v, (int, float)) or v in TRIVIAL or v == 2:         # a bare 2 is a formula term; named 2s are kept
            return
        if ("lit", node.lineno, node.col_offset) in self.done:
            return
        seg = " ".join(self.lines[node.lineno - 1].strip().split())
        self.add(seg[:110], v, node.lineno)


def code_rows() -> List[Dict[str, Any]]:
    files = []
    for d in CODE_DIRS:
        files += sorted((ROOT / "src" / "ew" / d).rglob("*.py"))
    files += [ROOT / "src" / "ew" / f for f in CODE_FILES]
    rows: List[Dict[str, Any]] = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if rel.removeprefix("src/ew/") in SKIP_FILES or p.name == "__init__.py":
            continue
        src = p.read_text(encoding="utf-8")
        s = Scan(rel, src)
        s.visit(ast.parse(src))
        rows += s.rows
    return rows


# Reasons read by hand in PLAN / DECISIONS / OPEN_QUESTIONS for groups of values: (location contains, name contains, reason). The first match wins and replaces the lookup.
OVERRIDES: List[Tuple[str, str, str]] = [
    ("contests/extras.yaml", "extras.deep", "manual: OQ-31 (values the plan does not state: epochs 6, batch size 1024, learning rate 0.001)"),
    ("contests/extras.yaml", "extras.per_group", "manual: OQ-31 (one model per group needs at least 2,000 rows and 20 cases)"),
    ("contests/extras.yaml", "extras.horizon_days", "manual: OQ-31 (survival: days from the reference day plus 1; rows without a ticket censored at horizon + 1 = 15)"),
    ("contests/extras.yaml", "extras.span", "manual: plan 2.5 / OQ-39 (42 gap-adjusted days = 43 daily values)"),
    ("contests/metric_detectors.yaml", "detectors.autoencoder", "manual: OQ-38 (learning rate 0.001, batch size 512 are not in the plan)"),
    ("contests/metric_detectors.yaml", "detectors.sample_rows", "manual: plan 5.1 states 20,000 healthy rows for the one-class SVM; the same cap is applied to LOF (not stated in the plan)"),
    ("contests/metric_detectors.yaml", "detectors.span", "manual: plan 5.1 / OQ-39 (daily values of the 43-day window)"),
    ("contests/log_detectors.yaml", "detectors.lstm", "manual: plan 5.3 (Fixed: Adam, learning rate 3e-3, batch 1024, 300,000 sampled windows, 7-day window, seed 42)"),
    ("contests/seq_detectors.yaml", "detectors.lstm", "manual: plan 5.3 (Fixed: Adam, learning rate 3e-3, batch 1024, 300,000 sampled windows, 7-day window, seed 42)"),
    ("contests/log_detectors.yaml", "count_window_days", "manual: plan 5.2 (7-day counts per PC and event ID)"),
    ("contests/seq_detectors.yaml", "count_window_days", "manual: plan 5.2 (7-day counts per PC and event ID)"),
    ("contests/kg.yaml", "symptom_percentile", "manual: plan 9.4 (percentile 80, 90, 95; 80 chosen earlier)"),
    ("contests/kg.yaml", "min_factor_pcs", "manual: plan 9.8 step 1 (factors on at least 30 PCs)"),
    ("contests/kg.yaml", "bh_alpha", "manual: plan 9.8 step 3 (Benjamini-Hochberg at 5%)"),
    ("contests/kg.yaml", "min_class_cases", "manual: plan 8.2 (classes under 15 cases merged)"),
    ("contests/fix_classifier.yaml", "min_class_cases", "manual: plan 8.2 (classes under 15 cases merged)"),
    ("contests/fix_classifier.yaml", "tickets.tfidf", "manual: OQ-47 (TF-IDF fixed to the earlier winner of the label contest)"),
    ("contests/fix_classifier.yaml", "tickets.hybrid", "manual: OQ-47 (the hybrid candidate uses k 10 and similarity weights)"),
    ("contests/kg.yaml", "text_classifier", "manual: plan 9.7 says 'the winner of the fix contest'; the YAML fixes text_ridge alpha 1.0 (OQ-47 area; see mismatches.md)"),
    ("configs/evaluation.yaml", "nab.", "manual: OQ-27 (recalled from the published method without network; not verified)"),
    ("configs/evaluation.yaml", "significance", "manual: plan 7.5 (500 bootstrap resamples per fold, 95% intervals)"),
    ("configs/project.yaml", "finalists", "manual: plan 12 (Finalists) and OQ-10"),
    ("configs/project.yaml", "rules.", "manual: plan 4.2 / 7.6 (switching +0.008 on 3 of 4; add-on +0.02 on 3 of 4)"),
    ("configs/project.yaml", "seed_noise", "manual: plan 4.2 (a gap under 0.006 is a tie)"),
    ("configs/project.yaml", "scales.dev.healthy_per_case", "manual: plan 12 (Why 20 healthy rows is allowed: 20, 50, 100 gave 0.7861, 0.7832, 0.7747; measured on the random forest only)"),
    ("configs/project.yaml", "scales.smoke.pc_share", "manual: plan 12 (smoke = 1% slice)"),
    ("configs/freeze.yaml", "production.trees", "manual: plan 4.1 (the final served model uses 2,000 trees if a forest wins)"),
    ("configs/project.yaml", "plan.", "manual: AG7 make-plan timing model (comment in configs/project.yaml)"),
    ("configs/frame.yaml", "frame_check", "manual: plan 2.6 (fold sizes) and gate G2"),
    ("configs/frame.yaml", "reproduction", "manual: plan 12 gate G3 (0.7832 within 0.006)"),
    ("src/ew/predictor/families.py", "train_sample", "manual: plan 4.1 (KNN trained on a 50,000-row sample); applied to all 16 settings (OQ-31)"),
]


def override(location: str, name: str) -> Optional[str]:
    for loc, nm, why in OVERRIDES:
        if loc in location and nm in name:
            return why
    return None


FIXED_COLUMNS = ["kind", "area", "name", "value", "location", "also_in", "why", "why_basis"]


def basis_of(why: str) -> str:
    if why.startswith("manual:"):
        return "read by hand in the cited document"
    if why.split(":")[0] in ("plan", "decisions", "open_questions"):
        return "lookup: the cited line holds the value and a word of the name (not verified)"
    if why.startswith(("comment", "module docstring", "file header")):
        return "the author's comment or docstring"
    return "none"


# ------------------------------------------------------------------------------------------------ rules.csv
def rules_rows() -> List[Dict[str, Any]]:
    P = project()
    sel = load("predictor")["selection"]
    ev = yaml.safe_load((ROOT / "configs" / "evaluation.yaml").read_text())
    kg = load("kg")
    log = load("log_detectors")
    cal = load("calibration")
    fl = load("fusion")
    rows: List[Dict[str, Any]] = []

    def add(group, rule, values, where, applies="", note=""):
        rows.append({"group": group, "rule": rule, "values": values if isinstance(values, str) else repr(values), "location": where, "applies_to": applies, "note": note})

    add("selection", "tie margin = seed noise: a gap below the margin is a tie, the simpler setting (lower simplicity_rank) wins", {"seed_noise": P["seed_noise"], "margin_in_each_contest": sel["margin"]},
        f"configs/project.yaml:{line_of('configs/project.yaml', 'seed_noise')[len('configs/project.yaml:'):]}; src/ew/contest/selector.py:163", "every contest with a selector",
        "a gap of exactly the margin is not a tie (OQ-11); the tied group is every setting within the margin of the best, not only the second")
    add("selection", "ranking: mean over folds of the mean over seeds; order by -mean (rounded to 12 places), simplicity_rank, setting id", "-", "src/ew/contest/selector.py:104", "every contest")
    add("selection", "finalists (stage 2): per family the best N by dev mean, plus any within `within_noise` of the last one up to `max_per_family`, plus the reference",
        P["finalists"], "configs/project.yaml:" + line_of("configs/project.yaml", "finalists:").split(":")[1] + "; src/ew/contest/selector.py:109", "predictor (and A+B finalists)",
        "the reference is added on top of the cap (OQ-10), so a family can have 5; include_reference true")
    add("selection", "switching rule: replace the reference/current setting only with a mean gain >= min_gain and better on >= folds_better folds", P["rules"]["switching"],
        "configs/project.yaml:" + line_of("configs/project.yaml", "switching:").split(":")[1] + "; src/ew/contest/selector.py:189", "predictor, gap, window, A+B part 2, variants (A)",
        "gain and better-folds are computed on the fold means; the reference is the setting flagged reference: true")
    add("selection", "add-on rule: adopt an extra input group/score set only with gain >= min_gain and better on >= folds_better folds", P["rules"]["addon"],
        "configs/project.yaml:" + line_of("configs/project.yaml", "addon:").split(":")[1] + "; src/ew/contest/selector.py:199", "addons, A+B part 1, fusion vs best single detector, variants (A+B)")
    add("selection", "fusion beats the best single detector only with the add-on rule on ROC-AUC", P["rules"]["addon"], "src/ew/fusion/contest.py:105", "fusion",
        "folds with a NaN AUC are left out of the mean and of the better-fold count")
    add("selection", "seeds: base seeds and extra seeds for the best settings", {"seeds": P["seeds"], "best_for_seeds": P["plan"]["best_for_seeds"], "top_for_seeds": P["finalists"]["top_for_seeds"]},
        "configs/project.yaml:" + line_of("configs/project.yaml", "seeds:").split(":")[1], "predictor")
    add("selection", "stage-1 budget and stage-2 budget (hours) and the order in which `make plan` trims Tier 1 when over budget", {"time_budget_hours": P["time_budget_hours"], "trim_order": P["trim_order"]},
        "configs/project.yaml:" + line_of("configs/project.yaml", "time_budget_hours").split(":")[1], "make plan / make run")
    add("selection", "dev-to-full check: if a family's full-scale winner is not its dev first place, the rest of its grid runs at full scale in Tier 2", "-", "src/ew/contest/selector.py:139", "predictor")
    add("selection", "disk floor (GB) and heavy jobs at a time", {"disk_floor_gb": P["disk_floor_gb"], "heavy_jobs_at_a_time": P["heavy_jobs_at_a_time"]}, "configs/project.yaml:" + line_of("configs/project.yaml", "disk_floor_gb").split(":")[1])
    for c, where, text in [
        ("metric_detectors / log_detectors / seq_detectors", "src/ew/detectors/scores.py:142", "mean ROC-AUC over the 4 forward folds on the R1 label; tie margin; other labels reported beside"),
        ("fusion", "src/ew/fusion/contest.py:105", "+0.02 mean and better on 3 of 4 folds over the best single detector"),
        ("a_plus_b", "src/ew/predictor/a_plus_b.py:126", "part 1 add-on rule per score set against none; part 2 tie and switching rules among B's finalists with the set"),
        ("calibration", "src/ew/predictor/calibration.py:140", f"the simplest method within {cal['selection']['margin']} Brier of the best (SIMPLICITY order)"),
        ("lists", "src/ew/predictor/post.py:117", "no winner among designs with equal lists (horizon ties, OQ-29); the design in use stays"),
        ("macs", "src/ew/predictor/macs.py:96", "reported beside the Windows result; families at the Windows winners' settings"),
        ("addons", "src/ew/predictor/addon_contest.py:123", "add-on rule per group on the reference forest"),
        ("gap / window / learning_curve", "src/ew/predictor/studies.py:97", "switching rule against the reference (gap 3 inside each design; window 45); curve reported only"),
        ("fix_classifier", "src/ew/classifiers/fix_text.py:170", "macro-F1 with a top-3 floor = top-3 accuracy of always the most common fix (OQ-47)"),
        ("vectordb", "src/ew/explain/vector.py:109", "Recall@10 against exact search, then p95 query time and size; 'not measured' without hnswlib"),
        ("retrieval", "src/ew/explain/retrieval.py:139", "embeddings adopted only if they beat TF-IDF on both MRR and Precision@3"),
        ("kg", "src/ew/explain/kg/contest.py:110", f"top-1 accuracy; better than the most common fix only if McNemar p < {ev['significance']['alpha']}"),
        ("variants", "src/ew/contest/variants.py:166", "decision 9: B default; A+B if add-on rule; A if switching rule (see variants.yaml)"),
    ]:
        add("contest decision", f"{c}: {text}", "-", where, c)
    add("significance", "bootstrap intervals: resamples per fold, seed, alpha", ev["significance"], "configs/evaluation.yaml:" + line_of("configs/evaluation.yaml", "significance:").split(":")[1] + "; src/ew/evaluation/significance.py:37",
        "reports", "PLAN 7.5 states 500 resamples and 95%")
    add("significance", "DeLong test for paired ROC-AUC differences (fast DeLong)", "-", "src/ew/evaluation/significance.py:81", "reports")
    add("significance", "McNemar exact test on paired correct/incorrect", {"alpha": ev["significance"]["alpha"]}, "src/ew/evaluation/significance.py:118", "kg fix methods")
    add("significance", "Fisher exact test per factor, Benjamini-Hochberg across factors, Mantel-Haenszel within hardware model, replication lift > 1 on the validation week",
        {"bh_alpha": kg["kg"]["bh_alpha"], "min_factor_pcs": kg["kg"]["min_factor_pcs"]}, "src/ew/explain/kg/blast.py; configs/contests/kg.yaml:" + line_of("configs/contests/kg.yaml", "bh_alpha").split(":")[1], "kg blast radius")
    nab = ev["nab"]
    add("NAB", "scoring constants (sigmoid slope, weight profiles, window days, threshold fraction)", nab, "configs/evaluation.yaml:" + line_of("configs/evaluation.yaml", "nab:").split(":")[1] + "; src/ew/evaluation/nab.py:35",
        "all detectors and models", "VERIFICATION STATUS: not verified. Written from the published method without network (OQ-27); the constants are recalled from the paper, not copied from code; "
        "the file results/nab_constants.json records them but does not verify them. Project choices: window = 14 days ENDING on the ticket day; one-point streams; false positives weighted by row weight; "
        "threshold = weighted top 5% of a 20,000-row sample of in-sample training scores")
    add("data rules", "purge: Saturday rows whose label window reaches the validation Monday are removed from training", {"purge": True, "horizon_days": 14, "gap_days": 3},
        "configs/frame.yaml:" + line_of("configs/frame.yaml", "purge").split(":")[1] + "; src/ew/cases/folds.py:59", "all frame-based contests")
    add("data rules", "folds: train = every week before the validation week from W05; validation weeks", P["weeks"], "configs/project.yaml:" + line_of("configs/project.yaml", "weeks:").split(":")[1] + "; src/ew/cases/folds.py:59")
    add("data rules", "locked test and live check weeks are unreadable until the freeze marker exists", {"locked": P["weeks"]["locked_test"], "live": P["weeks"]["live_check"]}, "src/ew/cases/folds.py:39")
    add("data rules", "log availability: the share of rows with log data may differ by label by at most 2 points in any week (max_gap 0.02)", log["detectors"]["availability"],
        "configs/contests/log_detectors.yaml:" + line_of("configs/contests/log_detectors.yaml", "availability:").split(":")[1] + "; src/ew/detectors/log/availability.py",
        "log_detectors", "after matching on telemetry coverage the gap stays above 2 points in 9 weeks (OQ-45): the contest scores only rows that have counts and reports a sensitivity check")
    add("data rules", "missing readings: rule C6 (a reading missing for the whole window is filled from a random training row that has it, donor draws averaged)", load("predictor") and {"donor_draws": 5, "donor_seed": 42},
        "configs/frame.yaml:" + line_of("configs/frame.yaml", "donor_draws").split(":")[1] + "; src/ew/cases/features.py", "all inputs")
    add("data rules", "known problem: a PC with a ticket in the last N days leaves the weekly list", {"known_problem_days": sel and load("predictor")["thresholds"]["known_problem_days"]},
        "configs/contests/predictor.yaml:" + line_of("configs/contests/predictor.yaml", "known_problem_days").split(":")[1])
    add("data rules", "out-of-fold detector scores: 5 PC groups by hash of the PC key; only the top 3 settings of a detector contest", {"groups": 5, "top": 3}, "src/ew/detectors/scores.py", "fusion, A+B")
    add("data rules", "class merge: classes under N training tickets become 'Other fix'", {"min_class_cases": load("fix_classifier")["tickets"]["min_class_cases"]}, "configs/contests/fix_classifier.yaml:" + line_of("configs/contests/fix_classifier.yaml", "min_class_cases").split(":")[1])
    for e in run_order():
        c = e["contest"]
        sel_c = load(c).get("selection") or {}
        add("contest selection", f"{c}: selection block (metric, tie margin, switching, add-on)", sel_c, f"configs/contests/{c}.yaml:" + line_of(f"configs/contests/{c}.yaml", "selection:").split(":")[-1], c,
            "differs from configs/project.yaml rules" if (sel_c.get("switching") != P["rules"]["switching"] or sel_c.get("addon") != P["rules"]["addon"]) else "")
    add("evaluation", "operating points: top fraction, list size, High/Elevated sizes, recall_ks, fleet share", {k: v for k, v in sel.items() if False} or load("predictor")["thresholds"],
        "configs/contests/predictor.yaml:" + line_of("configs/contests/predictor.yaml", "thresholds:").split(":")[1], "every contest (the block is the same in all)")
    return rows


RULE_COLUMNS = ["group", "rule", "values", "location", "applies_to", "note"]


# ------------------------------------------------------------------------------------------------ seeds_and_scales.csv
def seeds_rows(fixed: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    P = project()
    rows: List[Dict[str, Any]] = []

    def add(kind, name, value, where, note=""):
        rows.append({"kind": kind, "name": name, "value": value if isinstance(value, str) else repr(value), "location": where, "note": note})

    add("seed", "seeds (project)", P["seeds"], "configs/project.yaml:" + line_of("configs/project.yaml", "seeds:").split(":")[1], "seed 0 for every setting; seeds 1 and 2 for the best 3 (PLAN 4.1)")
    add("seed", "seed_noise", P["seed_noise"], "configs/project.yaml:" + line_of("configs/project.yaml", "seed_noise").split(":")[1], "the tie margin of every contest")
    for name in ("smoke", "dev", "full"):
        sc = P["scales"][name]
        add("scale", name, sc, "configs/project.yaml:" + line_of("configs/project.yaml", f"  {name}:").split(":")[1])
    add("sampling", "healthy rows per case, R1 frame (validation rows and full-scale training)", 50, "configs/frame.yaml:" + line_of("configs/frame.yaml", "healthy_per_case: 50").split(":")[1], "weight = 1 / rate")
    add("sampling", "healthy rows per case, dev scale (training weeks only; validation rows keep 50)", 20, "configs/frame.yaml:" + line_of("configs/frame.yaml", "dev: {healthy_per_case").split(":")[1])
    add("sampling", "smoke: share of PCs by salted hash", 0.01, "configs/frame.yaml:" + line_of("configs/frame.yaml", "pc_share").split(":")[1], "smoke fold list is W39 only (W38 and W39 for the predictor)")
    for key in ("salt_sample", "salt_test_pool", "salt_train_day", "salt_smoke"):
        add("sampling", key, load("predictor") and yaml.safe_load((ROOT / "configs/frame.yaml").read_text())["r1"][key], "configs/frame.yaml:" + line_of("configs/frame.yaml", key).split(":")[1], "salted-hash purpose")
    # per-contest scale rows
    for e in run_order():
        c = e["contest"]
        cfg = load(c)
        for sc in ("smoke", "dev", "full"):
            from build_inventory import scale_info
            i = scale_info(c, sc)
            add("scale per contest", f"{c} / {sc}", {"folds": i["folds"], "seeds": i["seeds"], "extra_seeds_for_best": i["extra_seeds"]},
                f"configs/contests/{c}.yaml" if cfg.get("scales") and sc in cfg["scales"] else "configs/project.yaml (no override in the contest)")
    # caps and sample sizes and seeds found in the configs and the code
    pat = re.compile(r"(sample|max_|windows|queries|cap|rows|share|seed|batch|chunk|top_k|resamples|draws|memory_first)", re.I)
    for r in fixed:
        if r["kind"] == "config" and pat.search(str(r["name"])) and isinstance(r["value"], (int, float)):
            add("cap / sample / seed (config)", f"{r['area']}: {r['name']}", r["value"], r["location"], r["also_in"] and f"also in {r['also_in']}")
    for r in fixed:
        if r["kind"] == "code" and re.search(r"(random_state|seed|RandomState|default_rng|manual_seed|train_sample|n_nab|sample)", str(r["name"]), re.I):
            add("seed / sample (code)", r["name"], r["value"], r["location"])
    return rows


SEED_COLUMNS = ["kind", "name", "value", "location", "note"]


def main_fixed() -> Dict[str, Any]:
    cfg_rows = config_rows()
    code = code_rows()
    allrows = cfg_rows + code
    for r in allrows:
        o = override(r["location"], str(r["name"]))
        if o:
            r["why"] = o
        r["why_basis"] = basis_of(r["why"])
    write_csv("fixed_values.csv", allrows, FIXED_COLUMNS)
    rr = rules_rows()
    write_csv("rules.csv", rr, RULE_COLUMNS)
    sr = seeds_rows(allrows)
    write_csv("seeds_and_scales.csv", sr, SEED_COLUMNS)
    no_reason = sum(r["why"] == "no reason found" for r in allrows)
    return {"fixed_config": len(cfg_rows), "fixed_code": len(code), "no_reason_found": no_reason, "rules": len(rr), "seeds_and_scales": len(sr)}
