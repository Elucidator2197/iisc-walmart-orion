"""Gate G7 (PLAN 12, AG8): "Every table and figure is built from results/ only; every number has the stored rows behind it."

Run on the smoke results of a temporary root (tests/fixtures/smoke_root.py: a copy of the real results/, the real store linked read-only, EW_ROOT moved to a temporary
folder) with the real row counting (status ok and the current code, config and frame hashes): the smoke report is built (it goes to reports/_smoke/ and docs/_smoke/), every
item that was built passes the G7 check, every numeric cell of every table has a sidecar entry and every entry names stored rows, an item that cannot be built says why, and
no smoke row reaches the report of the full scale. The report of the smoke slice only shows that the chain works: its numbers are not results (the smoke rows hold one fold).
The smoke rows must be current: run `make smoke` after any change of code or settings, otherwise the rows are stale, almost nothing is built and these tests fail."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd
import pytest

from ew.contest import results
from ew.core import paths, privacy
from ew.report import command, manifest as MF, verify as VF
from ew.report.cell import is_number_text
from ew.report.sources import Sources
from tests.conftest import _changes, _real_files
from tests.fixtures import smoke_root as SR

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")
MIN_BUILT = 10                  # items the smoke results must support (the rest says why it cannot be built)
pytestmark = pytest.mark.skipif(not (SR.real_results() / "predictor" / "winner_smoke.json").is_file(), reason="run `make smoke` first")


def _point_at(mp, root):
    mp.setenv(paths.ROOT_ENV, str(root))
    mp.setenv(paths.RESULTS_ROOT_ENV, str(root / "results"))
    mp.setenv(paths.DATA_ROOT_ENV, str(root / "data"))
    privacy.get_salt.cache_clear()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(root, smoke outcome, full outcome): the smoke and the full report built once on a temporary copy of the real results."""
    root = tmp_path_factory.mktemp("g7_smoke")
    SR.fill_root(root)
    mp = pytest.MonkeyPatch()
    _point_at(mp, root)
    try:
        smoke = command.build("smoke")
        full = command.build("full")
    finally:
        mp.undo()
        privacy.get_salt.cache_clear()
    return root, smoke, full


@pytest.fixture()
def at_root(built, monkeypatch):
    """The temporary root of `built` as the project root of the test (the autouse fixture of conftest.py points the results elsewhere for every test)."""
    _point_at(monkeypatch, built[0])
    return built


def read_item(item, scale):
    base = paths.get_report_dir(scale)
    return (pd.read_csv(base / item["data_file"], dtype=str, keep_default_na=False), pd.read_csv(base / item["keys_file"], dtype=str, keep_default_na=False))


def test_g7_passes_on_the_smoke_report(at_root):
    _, smoke, _ = at_root
    assert smoke.problems == [] and smoke.ok, "\n".join(command.summary(smoke, "smoke"))
    m = smoke.manifest
    assert set(m["status"]) <= {MF.BUILT, MF.NOT_BUILT}, m[~m["status"].isin([MF.BUILT, MF.NOT_BUILT])][["id", "status", "reason"]]
    assert (m[m["status"] == MF.NOT_BUILT]["reason"].str.len() > 10).all(), "an item that is not built says why"
    assert (m["status"] == MF.BUILT).sum() >= MIN_BUILT, m[["id", "status", "reason"]].to_string()
    assert not (smoke.check["status"] == VF.FAIL).any() and VF.passed(smoke.check)


def test_every_numeric_cell_of_every_smoke_table_has_a_sidecar_entry(at_root):
    _, smoke, _ = at_root
    total = 0
    for _, item in smoke.manifest[smoke.manifest["status"] == MF.BUILT].iterrows():
        data, side = read_item(item, "smoke")
        cells = {(str(i), c) for i in data.index for c in data.columns if data.at[i, c].strip() and is_number_text(data.at[i, c])}
        assert cells == set(zip(side["row"], side["column"])), item["id"]
        assert (side["keys"] != "").all(), item["id"]
        assert int(item["numeric_cells"]) == len(cells), item["id"]
        assert not cells or int(item["cited_rows"]) > 0, item["id"]
        total += len(cells)
    assert total > 0


def test_every_cited_row_is_stored_and_counts(at_root):
    """The check of the gate itself, repeated here on the files it wrote: each cited row exists in results/ and counts (status ok, current hashes)."""
    _, smoke, _ = at_root
    src = Sources("smoke")
    for _, item in smoke.manifest[smoke.manifest["status"] == MF.BUILT].iterrows():
        _, side = read_item(item, "smoke")
        for keys in side["keys"]:
            for key in keys.split(";"):
                if key.startswith(("file:", "csv:")):
                    continue
                store = key.rsplit(":", 1)[0]
                rows = src.locked(only_ok=False) if store == src.locked_store() else src.everything(store)
                hit = rows[rows["cite"] == key] if len(rows) else rows
                assert len(hit) == 1, f"{item['id']}: {key} names {len(hit)} stored rows"
                assert hit.iloc[0]["reason"] == "" or item["uses"] in ("stored", "record"), f"{item['id']}: {key} does not count ({hit.iloc[0]['reason']})"


def test_no_smoke_row_reaches_the_report_of_the_full_scale(at_root):
    _, _, full = at_root
    assert full.problems == [] and full.ok, "\n".join(command.summary(full, "full"))
    smoke_cites = set()
    for contest in sorted(p.name for p in paths.get_results_dir().iterdir() if p.is_dir()):
        rows = results.all_rows(contest)
        if len(rows):
            smoke_cites |= {f"{contest}:{str(k)[:16]}" for k in rows[rows["scale"] == "smoke"]["key"]}
    assert smoke_cites, "the results hold smoke rows"
    for _, item in full.manifest[full.manifest["status"] == MF.BUILT].iterrows():
        _, side = read_item(item, "full")
        cited = {k for keys in side["keys"] for k in keys.split(";")}
        assert not (cited & smoke_cites), f"{item['id']} cites a smoke row"


def test_the_smoke_report_is_written_to_the_smoke_folders_and_says_what_it_is(at_root):
    _, smoke, _ = at_root
    assert paths.get_report_dir("smoke").name == "_smoke" and paths.get_report_manifest_path("smoke").is_file()
    text = paths.get_results_doc_path("smoke").read_text(encoding="utf-8")
    assert paths.get_results_doc_path("smoke").parent.name == "_smoke"
    assert "Scale of this report: smoke." in text and "only show that the code runs and are not results" in text
    assert text.count("Not built:") == int((smoke.manifest["status"] == MF.NOT_BUILT).sum())
    assert "This is a smoke report" not in paths.get_results_doc_path("full").read_text(encoding="utf-8")


def test_the_cli_builds_the_smoke_report_on_a_temporary_root(built):
    root = built[0]
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", paths.ROOT_ENV: str(root), paths.RESULTS_ROOT_ENV: str(root / "results"), paths.DATA_ROOT_ENV: str(root / "data")}
    r = subprocess.run([PY, "-m", "ew", "report", "--scale", "smoke"], cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert r.returncode == 0, (r.stdout[-600:], r.stderr[-600:])
    assert "report scale=smoke:" in r.stdout and "G7:" in r.stdout and "passed" in r.stdout


def test_the_documents_of_the_smoke_results_are_generated_checked_and_pass_the_privacy_scan(at_root):
    """STUDIES.md of the smoke winners (every contest read, every number recorded and re-read) and the catalog of the linked store; then the privacy scan over the smoke report and
    every document of the temporary root: no device name, serial number, ticket number, personal value, address, token, login name or absolute path (counts only)."""
    from ew.evaluation import privacy_scan
    from ew.report import docs_command
    root = at_root[0]
    out = docs_command.build("smoke")
    assert out.ok, "\n".join(docs_command.summary(out))
    assert out.studies["unreadable"] == 0 and out.studies["read"] > 0 and out.catalog["tables"] > 0
    assert (root / "docs" / "_smoke" / "STUDIES.md").is_file() and (root / "docs" / "DATA_CATALOG.md").is_file()
    res = privacy_scan.run(targets=[root / "reports" / "_smoke", root / "docs"], write=False)
    assert res.scanned["files scanned"] > 10 and res.loaded["store files read"] > 0 and res.loaded["hostnames loaded"] > 0
    assert res.found == 0, ({k: v for k, v in res.total.items() if v}, res.per_file)


def test_the_cli_refuses_a_smoke_report_on_the_real_folders():
    before = _real_files()
    r = subprocess.run([PY, "-m", "ew", "report", "--scale", "smoke"], cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
    assert r.returncode == 3 and "refused" in r.stderr and not _changes(before, _real_files())
