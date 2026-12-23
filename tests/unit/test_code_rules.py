"""Code rules of the build prompts, checked on the files themselves (AG8): every Python file starts with a docstring, the banned word is written nowhere I wrote it, a module of src/
imports nothing it does not use, and the configs name no absolute path of this machine. The banned word is built from two halves below so that this file does not contain it."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BANNED = "base" + "line"
PY_FOLDERS = ("src", "tests", "app")
SKIP_PARTS = {"__pycache__", ".venv", "_archive", "_snapshots"}

# Files that may hold the banned word, and why: a CSS keyword of the dashboard, and a value in the data of the store (a label written by the source, not a word of the project; OQ-61).
WORD_ALLOWED = {"app/dashboard/common.py", "src/ew/cases/addons.py"}
# Documents written for the project that are scanned for the banned word (not the older record in docs/reference, not the build logs of earlier prompts, not scratch captures that
# quote older text).
WORD_SCAN_DOCS = ["README.md", "docs/DECISIONS.md", "docs/OPEN_QUESTIONS.md", "docs/RESULTS.md", "docs/STUDIES.md", "docs/DATA_CATALOG.md", "docs/build_log/AG8.md"]


def python_files():
    return [p for folder in PY_FOLDERS for p in sorted((ROOT / folder).rglob("*.py")) if not (SKIP_PARTS & set(p.parts))]


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def test_the_project_has_python_files_to_check():
    assert len(python_files()) > 150


@pytest.mark.parametrize("path", python_files(), ids=rel)
def test_every_python_file_starts_with_a_docstring(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    first = tree.body[0] if tree.body else None
    is_doc = isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str) and first.value.value.strip() != ""
    assert is_doc, f"{rel(path)} does not start with a docstring"


def _quoted_annotation_names(tree: ast.AST) -> set:
    """Names written inside a quoted annotation (`x: "pd.DataFrame"`): the syntax tree keeps them as text."""
    notes = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = n.args.posonlyargs + n.args.args + n.args.kwonlyargs + [a for a in (n.args.vararg, n.args.kwarg) if a]
            notes += [a.annotation for a in args if a.annotation] + ([n.returns] if n.returns else [])
        elif isinstance(n, ast.AnnAssign):
            notes.append(n.annotation)
    names = set()
    for note in notes:
        for c in ast.walk(note):
            if isinstance(c, ast.Constant) and isinstance(c.value, str):
                try:
                    names |= {x.id for x in ast.walk(ast.parse(c.value, mode="eval")) if isinstance(x, ast.Name)}
                except SyntaxError:
                    pass
    return names


def unused_imports(source: str):
    """(line, name) of every imported name that is never used: not as a name, not in a quoted annotation, not in `__all__`."""
    tree = ast.parse(source)
    imported = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                imported[(a.asname or a.name).split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom) and node.module != "__future__":
            for a in node.names:
                imported[a.asname or a.name] = node.lineno
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | _quoted_annotation_names(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets) and isinstance(node.value, (ast.List, ast.Tuple)):
            used |= {e.value for e in node.value.elts if isinstance(e, ast.Constant)}
    return sorted((line, name) for name, line in imported.items() if name not in used and name != "*")


def test_the_unused_import_check_finds_what_it_should_and_nothing_else():
    code = ("from __future__ import annotations\nimport os\nimport json as js\nfrom typing import List, Dict\nimport pandas as pd\nimport numpy as np\n"
            "def f(x: 'pd.DataFrame') -> List[int]:\n    return js.dumps(x)\n__all__ = ['np']\n")
    assert unused_imports(code) == [(2, "os"), (4, "Dict")]


# The modules written or changed in AG7 and AG8 must import nothing they do not use. Older modules (AG2 to AG6) still hold a few unused imports; they are listed, with line and name,
# in docs/build_log/AG8_counts/unused_imports_older_modules.csv and left alone (OQ-62): removing a name from a module of ew/core, ew/contest or a candidate changes every code hash.
CLEAN_SCOPE = ("src/ew/report/", "src/ew/freeze/", "src/ew/orchestrate/", "src/ew/rounds/")
CLEAN_FILES = {"src/ew/evaluation/privacy_scan.py", "src/ew/cases/locked.py", "src/ew/contest/variants.py", "src/ew/__main__.py"}


def in_clean_scope(p: Path) -> bool:
    return p.name != "__init__.py" and (rel(p).startswith(CLEAN_SCOPE) or rel(p) in CLEAN_FILES)


@pytest.mark.parametrize("path", [p for p in python_files() if in_clean_scope(p)], ids=rel)
def test_no_module_of_ag8_imports_a_name_it_does_not_use(path):
    left = unused_imports(path.read_text(encoding="utf-8"))
    assert left == [], f"{rel(path)} imports names it never uses: {left}"


def test_the_older_modules_with_unused_imports_are_listed_in_a_saved_file():
    """The CSV names every unused import of src/ outside the clean scope (file, line, name) and holds nothing else: a module that was cleaned must leave the list."""
    import csv
    path = ROOT / "docs" / "build_log" / "AG8_counts" / "unused_imports_older_modules.csv"
    now = sorted((rel(p), line, name) for p in python_files() if rel(p).startswith("src/") and p.name != "__init__.py" and not in_clean_scope(p)
                 for line, name in unused_imports(p.read_text(encoding="utf-8")))
    with path.open(encoding="utf-8", newline="") as f:
        saved = sorted((r["file"], int(r["line"]), r["name"]) for r in csv.DictReader(f))
    assert saved == now, "unused_imports_older_modules.csv is out of date: it lists the unused imports of the older modules as they are now"


def _word_files():
    out = []
    for folder in ("src", "tests", "configs", "app"):
        for p in sorted((ROOT / folder).rglob("*")):
            if p.is_file() and p.suffix in {".py", ".yaml", ".yml", ".md", ".txt", ".toml", ".cfg", ".json", ".css"} and not (SKIP_PARTS & set(p.parts)):
                out.append(p)
    out.append(ROOT / "Makefile")
    out += [ROOT / d for d in WORD_SCAN_DOCS if (ROOT / d).is_file()]
    return out


def test_the_banned_word_is_written_nowhere_but_where_it_is_data():
    found = {}
    for p in _word_files():
        if rel(p) in WORD_ALLOWED:
            continue
        n = p.read_text(encoding="utf-8", errors="ignore").lower().count(BANNED)
        if n:
            found[rel(p)] = n
    assert found == {}, found


def test_the_allowed_uses_of_the_banned_word_are_still_the_ones_listed():
    """If the use changes (a word of the project instead of a keyword or data) this fails, and the entry must go."""
    css = (ROOT / "app/dashboard/common.py").read_text(encoding="utf-8").lower()
    assert f"align-items: {BANNED}" in css and css.count(BANNED) == 1
    sql = (ROOT / "src/ew/cases/addons.py").read_text(encoding="utf-8").lower()
    assert f"t.kind = '{BANNED}'" in sql and sql.count(BANNED) == 1


def test_the_configs_name_no_absolute_path_of_this_machine():
    """Neither the project folder nor the home folder of the user is written in a config (the folders are compared in memory; a failure names the file only)."""
    here = [str(ROOT), str(Path.home())]
    bad = [rel(p) for p in (ROOT / "configs").rglob("*.yaml") if any(h in p.read_text(encoding="utf-8") for h in here)]
    assert bad == [], bad
