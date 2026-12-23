"""Tests of docs/DATA_CATALOG.md (AG8): the schemas of a store read from the footers of its parquet files only. A tiny synthetic store sits under a temporary root; the real
data/store/ is never opened and the real docs/ is never written. Covered: tables and columns with types, files and share filled; lists and files without statistics; the weekly
files of a locked week are not opened before the freeze marker (a corrupt file proves it) and are after it; no value of any row reaches an output; the document is rendered from the
two saved CSV files; the check finds a changed store, a changed CSV and a changed document; a second write changes nothing."""

from __future__ import annotations

import time

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ew.cases import folds as FO
from ew.core import paths
from ew.report import docs_catalog as DC

SECRET_HOST, SECRET_TICKET, SECRET_SERIAL = "SECRETHOST-0042", "INC0099887", "SN-ZZ-31337"
LOCKED = FO.locked_weeks()[0]


def put(path, table, **kw):
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, path, **kw)


def store_of(root):
    return root / "data" / "store"


def telemetry_w05():
    return pa.table({"pc_key": ["a1", "a2", "a3", "a4"], "cpu": pa.array([0.1, None, 0.3, 0.4], pa.float64()),
                     "tags": pa.array([["x"], [], ["y", "z"], None], pa.list_(pa.string())), "count": pa.array([1, 2, 3, 4], pa.int64())})


def telemetry_w06():
    return pa.table({"pc_key": ["b1", "b2", "b3"], "cpu": pa.array([0.5, 0.6, 0.7], pa.float64()), "tags": pa.array([["q"], None, []], pa.list_(pa.string())),
                     "count": pa.array([1.5, 2.5, 3.5], pa.float64()), "extra_flag": pa.array([True, False, True])})


@pytest.fixture()
def fake_store(temp_root):
    """A small store: weekly telemetry (two weeks and a locked week that is not even a parquet file), one file of PCs and one of ticket links, and a JSON build record."""
    s = store_of(temp_root)
    put(s / "fleet" / "telemetry" / "2026-W05.parquet", telemetry_w05())
    put(s / "fleet" / "telemetry" / "2026-W06.parquet", telemetry_w06())
    (s / "fleet" / "telemetry" / f"{LOCKED}.parquet").write_bytes(b"this is not a parquet file")
    put(s / "fleet" / "pcs.parquet", pa.table({"pc_key": ["k1", "k2"], "host": [SECRET_HOST, None], "serials": pa.array([[SECRET_SERIAL], []], pa.list_(pa.string()))}))
    put(s / "tickets" / "ticket_links.parquet", pa.table({"number": [SECRET_TICKET, SECRET_TICKET], "pc_key_fleet": ["k1", "k2"]}))
    (s / "fleet" / "_build.json").write_text('{"note": "a build record"}', encoding="utf-8")
    return temp_root


def table_row(tables, name):
    got = tables[tables["table"] == name]
    assert len(got) == 1, name
    return got.iloc[0]


def column_row(columns, table, name):
    got = columns[(columns["table"] == table) & (columns["column"] == name)]
    assert len(got) == 1, (table, name)
    return got.iloc[0]


WEEKLY = "fleet/telemetry/<week>.parquet"


def test_tables_are_the_weekly_files_of_a_folder_or_a_single_file(fake_store):
    tables, columns = DC.scan()
    assert list(tables["table"]) == ["fleet/pcs.parquet", WEEKLY, "tickets/ticket_links.parquet"]          # sorted by name
    t = table_row(tables, WEEKLY)
    assert (t.kind, t.files, t.first_week, t.last_week, t.rows, t.column_count, t.locked_files_not_opened) == ("weekly", "2", "2026-W05", "2026-W06", "7", "5", "1")
    p = table_row(tables, "fleet/pcs.parquet")
    assert (p.kind, p.files, p.first_week, p.last_week, p.rows, p.column_count, p.locked_files_not_opened) == ("single", "1", "", "", "2", "3", "0")


def test_a_column_has_its_type_files_rows_and_share_filled(fake_store):
    _, columns = DC.scan()
    cpu = column_row(columns, WEEKLY, "cpu")
    assert (cpu.type, cpu.files_with_column, cpu.files_in_table, cpu.rows, cpu.rows_with_statistics, cpu.filled, cpu.share_filled, cpu.statistics) == (
        "double", "2", "2", "7", "7", "6", "0.8571", "all files")
    key = column_row(columns, WEEKLY, "pc_key")
    assert key.share_filled == "1.0000" and key.filled == "7"
    assert column_row(columns, "fleet/pcs.parquet", "host").share_filled == "0.5000"


def test_a_column_that_is_in_some_files_only_and_one_whose_type_changed(fake_store):
    _, columns = DC.scan()
    flag = column_row(columns, WEEKLY, "extra_flag")
    assert (flag.files_with_column, flag.files_in_table, flag.rows, flag.type) == ("1", "2", "3", "bool")
    count = column_row(columns, WEEKLY, "count")
    assert count.type == "int64 / double" and count.files_with_column == "2"


def test_a_column_of_lists_has_no_share_filled(fake_store):
    _, columns = DC.scan()
    tags = column_row(columns, WEEKLY, "tags")
    assert tags.type == "list<element: string>" and tags.share_filled == "n/a" and tags.statistics == "no statistics" and tags.rows_with_statistics == "0" and tags.filled == "0"


def test_files_written_without_statistics_are_counted_apart(fake_store):
    s = store_of(fake_store)
    put(s / "fleet" / "telemetry" / "2026-W07.parquet", telemetry_w05(), write_statistics=False)
    put(s / "fleet" / "nostats.parquet", telemetry_w05(), write_statistics=False)
    tables, columns = DC.scan()
    cpu = column_row(columns, WEEKLY, "cpu")
    assert cpu.statistics == "some files" and cpu.files_with_column == "3" and cpu.rows == "11" and cpu.rows_with_statistics == "7" and cpu.share_filled == "0.8571"
    only = column_row(columns, "fleet/nostats.parquet", "cpu")
    assert only.statistics == "no statistics" and only.share_filled == "n/a" and only.rows == "4"


def test_a_locked_week_is_not_opened_before_the_freeze_marker_and_is_after_it(fake_store):
    """The locked week's file here is not a parquet file: opening it would raise, so a catalogue that returns proves it was left unopened."""
    tables, _ = DC.scan()
    assert table_row(tables, WEEKLY).locked_files_not_opened == "1"
    assert not paths.get_freeze_marker().exists()
    paths.get_freeze_marker().parent.mkdir(parents=True, exist_ok=True)
    paths.get_freeze_marker().write_text("frozen", encoding="utf-8")
    with pytest.raises(Exception):
        DC.scan()                                                        # the marker exists: the file is opened (and is corrupt)
    put(store_of(fake_store) / "fleet" / "telemetry" / f"{LOCKED}.parquet", telemetry_w06())
    tables, _ = DC.scan()
    t = table_row(tables, WEEKLY)
    assert t.files == "3" and t.locked_files_not_opened == "0" and t.last_week == LOCKED


def test_a_file_that_is_not_named_like_a_week_is_a_table_of_its_own(fake_store):
    put(store_of(fake_store) / "fleet" / "telemetry" / "notes_2026.parquet", telemetry_w05())
    tables, _ = DC.scan()
    assert "fleet/telemetry/notes_2026.parquet" in set(tables["table"]) and table_row(tables, WEEKLY).files == "2"


def test_no_value_of_any_row_reaches_the_catalog(fake_store):
    DC.write()
    for path in (paths.get_data_catalog_path(), paths.get_data_catalog_tables_path(), paths.get_data_catalog_columns_path()):
        text = path.read_text(encoding="utf-8")
        for secret in (SECRET_HOST, SECRET_TICKET, SECRET_SERIAL, "a1", "a2", "b3"):
            assert secret not in text, (path.name, secret)
    assert "host" in paths.get_data_catalog_columns_path().read_text(encoding="utf-8")            # the column name is catalogued, never its values


def test_the_document_is_rendered_from_the_two_saved_files_and_the_check_passes(fake_store):
    info = DC.write()
    assert info == {"tables": 3, "columns": 10, "files": 4, "locked_not_opened": 1, "changed": True}          # 5 + 3 + 2 columns
    assert DC.verify() == []
    doc = paths.get_data_catalog_path().read_text(encoding="utf-8")
    read = {k: pd.read_csv(p, dtype=str, keep_default_na=False) for k, p in (("tables", paths.get_data_catalog_tables_path()), ("columns", paths.get_data_catalog_columns_path()))}
    assert doc == DC.render(read["tables"], read["columns"])
    assert "# Data catalog" in doc and f"### `{WEEKLY}`" in doc and "| `cpu` | double | 2 of 2 | 0.8571 | all files |" in doc
    assert "| `fleet/telemetry/<week>.parquet` | weekly | 2 | 2026-W05 to 2026-W06 | 7 | 5 | 1 |" in doc
    assert "1 file(s) of locked weeks were not opened." in doc and ("base" + "line") not in doc.lower()


def test_a_store_that_changed_since_the_catalog_was_written_is_found(fake_store):
    DC.write()
    put(store_of(fake_store) / "fleet" / "telemetry" / "2026-W07.parquet", telemetry_w05())
    found = DC.verify()
    assert any("data_catalog_tables.csv differs from a fresh read of the stores" in f for f in found)
    assert any("data_catalog_columns.csv differs from a fresh read of the stores" in f for f in found)


def test_a_changed_csv_file_is_found(fake_store):
    DC.write()
    path = paths.get_data_catalog_columns_path()
    path.write_text(path.read_text(encoding="utf-8").replace("0.8571", "0.9999"), encoding="utf-8")
    found = DC.verify()
    assert any("data_catalog_columns.csv differs from a fresh read of the stores (first difference at line" in f for f in found)
    assert any("DATA_CATALOG.md is not the rendering of the two saved CSV files" in f for f in found)


def test_a_document_changed_by_hand_is_found(fake_store):
    DC.write()
    path = paths.get_data_catalog_path()
    path.write_text(path.read_text(encoding="utf-8").replace("0.8571", "0.9999"), encoding="utf-8")
    found = DC.verify()
    assert len(found) == 1 and found[0].startswith("DATA_CATALOG.md is not the rendering of the two saved CSV files (first difference at line ")


def test_a_missing_file_is_a_failure(fake_store):
    assert sorted(DC.verify()) == sorted(f"{n} does not exist: run python -m ew docs" for n in ("data_catalog_tables.csv", "data_catalog_columns.csv", "DATA_CATALOG.md"))


def test_a_second_write_changes_nothing(fake_store):
    DC.write()
    files = [paths.get_data_catalog_path(), paths.get_data_catalog_tables_path(), paths.get_data_catalog_columns_path()]
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in files]
    time.sleep(0.02)
    assert DC.write()["changed"] is False
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in files] == before


def test_a_missing_store_gives_an_empty_catalog_that_says_so(temp_root):
    info = DC.write()
    assert info == {"tables": 0, "columns": 0, "files": 0, "locked_not_opened": 0, "changed": True}
    assert "No parquet file was found in the store." in paths.get_data_catalog_path().read_text(encoding="utf-8")
    assert DC.verify() == []


def test_the_store_root_is_data_store_of_the_root_in_use(temp_root):
    assert DC.store_root() == temp_root / "data" / "store"


def test_the_footer_of_a_file_gives_rows_types_and_null_counts_without_reading_rows(fake_store):
    ft = DC.read_footer(store_of(fake_store) / "fleet" / "telemetry" / "2026-W05.parquet")
    assert ft.rows == 4 and ft.types["cpu"] == "double" and ft.nulls["cpu"] == 1 and ft.nulls["pc_key"] == 0 and ft.nulls["tags"] is None
    assert list(ft.types) == ["pc_key", "cpu", "tags", "count"]
