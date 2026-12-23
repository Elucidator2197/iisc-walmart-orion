"""STEP 3B items 3 and 4: the event-ID lookup, the meaning groups as inputs of the count-based log detectors, the d3_events second source, readable names in alert reasons.

All on synthetic raw files and the fixture store (a temporary data root); the real lookup file is not read by any test here."""

from __future__ import annotations

import gzip
import inspect
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ew.core import config, paths

EPOCH = pd.Timestamp("1970-01-01")

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def _lookup_rows():
    """A small hand-made lookup: three groups, one event ID in no group."""
    return pd.DataFrame({
        "event_id": [507, 41, 7026, 20, 99], "column": ["evid_507", "evid_41", "evid_7026", "evid_20", "evid_99"],
        "source": ["Microsoft-Windows-StorDiag", "Microsoft-Windows-Kernel-Power", "Service Control Manager", "Microsoft-Windows-WindowsUpdateClient", ""],
        "level": ["Error", "Critical", "Information", "Error", "Error"],
        "raw_over_store": [1.0, 1.0, 1.57, 0.5, np.nan], "group_note": [""] * 5,
        "meaning": ["Completing a failed non-ReadWrite SCSI SRB request", "The system has rebooted without cleanly shutting down first",
                    "The following boot-start or system-start driver(s) did not load", "Installation Failure: Windows failed to install the following update with error #",
                    "no message text in the raw files"],
        "group": ["storage_errors", "unclean_reboots", "driver_failures", "update_failures", "other"],
        "rows": [10, 5, 3, 2, 1], "pcs": [4, 4, 3, 2, 0], "share_source": [1.0] * 4 + [np.nan], "share_level": [1.0] * 5, "n_sources": [1, 1, 1, 1, 0],
        "template": [""] * 5, "template_share": [1.0] * 4 + [np.nan], "basis": ["unselected text pulls"] * 5})


def _write_lookup(root: Path) -> Path:
    p = root / "_build" / "event_id_lookup.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    _lookup_rows().to_csv(p, index=False)
    return p


def _jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# ------------------------------------------------------------------------------------------------------------------ the short meaning
@pytest.mark.parametrize("template,expected", [
    ("Completing a failed upper level read request.", "Completing a failed upper level read request"),
    ("Installation Failure: Windows failed to install the following update with error <HEX>: 9MZ95KL8MR0L-Microsoft.ScreenSketch.",
     "Installation Failure: Windows failed to install the following update with error #"),
    ("The speed of processor <NUM> in group <NUM> is being limited by system firmware. The processor has been in this reduced performance state for <NUM> seconds.",
     "The speed of processor # in group # is being limited by system firmware"),
    ("The driver \\Driver\\WUDFRd failed to load. Device: <DEVPATH> Status: <HEX>", "The driver \\Driver\\WUDFRd failed to load"),
    ("The following boot-start or system-start driver(s) did not load:  dam", "The following boot-start or system-start driver(s) did not load"),
    (": The embedded controller (EC) did not respond within the specified timeout period. This may indicate that there is an error.", "The embedded controller (EC) did not respond within the specified timeout period"),
])
def test_short_meaning_is_the_first_sentence_with_placeholders_written_as_words(template, expected):
    from ew.detectors.log.event_lookup import short_meaning
    assert short_meaning(template) == expected


def test_short_meaning_takes_the_next_clause_when_the_first_sentence_is_short_and_caps_the_length():
    from ew.detectors.log.event_lookup import short_meaning
    t = "A corrected hardware error has occurred.  Component: PCI Express Downstream Switch Port Error Source: Advanced Error Reporting (PCI Express)  Primary Bus:Device:Function: <HEX>"
    out = short_meaning(t)
    assert out.startswith("A corrected hardware error has occurred. Component: PCI Express") and len(out) <= 113 and out.endswith("...")


# ------------------------------------------------------------------------------------------------------------------ the groups of the YAML
def test_every_event_id_is_in_at_most_one_group_and_every_grouped_id_is_a_column_of_the_table(monkeypatch):
    from ew.detectors.log import event_lookup as EL
    groups = EL.settings()["groups"]
    ids = [i for g in groups.values() for i in g]
    assert len(ids) == len(set(ids)), "an event ID is in two groups"
    all_ids = set(EL.system_event_ids())
    assert len(all_ids) == 25 and set(ids) <= all_ids
    for i in all_ids:
        assert EL.group_of_id(i, groups) in set(groups) | {EL.OTHER_GROUP}
    with pytest.raises(ValueError):
        EL.group_of_id(1, {"a": [1], "b": [1]})


# ------------------------------------------------------------------------------------------------------------------ building from raw files
def _raw(tmp_path):
    raw = tmp_path / "orion" / "system_events_daily_log"
    host = "ABCD1234"
    common = {"load_date": "2026-09-01", "time_created": "2026-09-01T10:00:00"}
    prim = []
    for i in range(40):                                                                       # 40 PCs write event 507 (StorDiag, Error); 2 of 10 rows are a second level
        prim.append({**common, "computer_name": f"pc{i:03d}.corp.example", "log_name": "System", "level": "Error", "source": "Microsoft-Windows-StorDiag", "event_id": "507",
                     "message": "Completing a failed non-ReadWrite SCSI SRB request"})
    for i in range(3):
        prim.append({**common, "computer_name": f"pc{i:03d}.corp.example", "log_name": "System", "level": "Warning", "source": "Microsoft-Windows-StorDiag", "event_id": "507",
                     "message": "Completing a failed non-ReadWrite SCSI SRB request"})
    for i in range(25):                                                                       # event 219: the PC name sits in the message; digits and hex are masked
        prim.append({**common, "computer_name": f"pc{i:03d}.corp.example", "log_name": "System", "level": "Warning", "source": "Microsoft-Windows-Kernel-PnP", "event_id": "219",
                     "message": f"The driver \\Driver\\WUDFRd failed to load on pc{i:03d}. Status: 0xC000{i:04X} after {i + 5} tries"})
    for i in range(2):                                                                        # one PC-specific message, written by 1 PC: never the most common while another has 20 PCs
        prim.append({**common, "computer_name": f"{host}.corp.example", "log_name": "System", "level": "Error", "source": "Microsoft-Windows-WindowsUpdateClient", "event_id": "20",
                     "message": f"secret text of {host}"})
    for i in range(30):
        prim.append({**common, "computer_name": f"pc{i:03d}.corp.example", "log_name": "System", "level": "Error", "source": "Microsoft-Windows-WindowsUpdateClient", "event_id": "20",
                     "message": "Installation Failure: Windows failed to install the following update."})
    prim.append({**common, "load_date": "2026-10-05", "computer_name": "pc001.corp.example", "log_name": "System", "level": "Error", "source": "LATE", "event_id": "41", "message": "after the cut-off"})
    _jsonl(raw / "2026-W35" / "option_a.jsonl.gz", prim)
    _jsonl(raw / "2026-W35" / "sep_incident_pull.jsonl.gz", [                                  # event 7026 only in a pull selected by tickets
        {**common, "computer_name": f"pc{i:03d}.corp.example", "log_name": "System", "level": "Information", "source": "Service Control Manager", "event_id": "7026",
         "message": "The following boot-start or system-start driver(s) did not load:  dam"} for i in range(22)])
    _jsonl(raw / "2026-W35" / "fleet_agg.jsonl.gz", [{"host": "pc001", "day": "2026-09-01", "log_name": "System", "level": "Error", "event_id": "86", "n": 4},
                                                       {"host": "pc002", "day": "2026-09-01", "log_name": "System", "level": "Error", "event_id": "86", "n": 6}])
    return tmp_path / "orion", host


def test_build_reads_the_raw_files_once_and_writes_counts_and_masked_templates_only(tmp_path, monkeypatch):
    from ew.detectors.log import event_lookup as EL
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    raw_dir, host = _raw(tmp_path)
    out = tmp_path / "lookup.csv"
    EL.build(raw_dir=raw_dir, out=out, ids=[507, 219, 20, 7026, 86, 41], cutoff="2026-09-27", log=lambda *_: None)
    df = pd.read_csv(out, keep_default_na=False).set_index("event_id")
    assert list(pd.read_csv(out).columns) == EL.COLUMNS
    assert df.loc[507, "source"] == "Microsoft-Windows-StorDiag" and df.loc[507, "level"] == "Error" and df.loc[507, "rows"] == 43
    assert abs(float(df.loc[507, "share_level"]) - 40 / 43) < 1e-9 and df.loc[507, "group"] == "storage_errors"
    assert df.loc[219, "template"] == "The driver \\Driver\\WUDFRd failed to load on <host>. Status: <HEX> after <NUM> tries"       # the PC name, hex and digits are masked
    assert df.loc[219, "pcs"] >= 20 and df.loc[219, "group"] == "driver_failures"
    assert df.loc[20, "template"] == "Installation Failure: Windows failed to install the following update."         # 30 PCs beat the 1-PC message although that one has 2 rows
    assert df.loc[20, "meaning"] == "Installation Failure: Windows failed to install the following update"
    assert df.loc[7026, "basis"].startswith("ticket-selected text pulls") and df.loc[7026, "group"] == "driver_failures"
    assert df.loc[86, "source"] == "" and df.loc[86, "level"] == "Error" and df.loc[86, "rows"] == 10 and df.loc[86, "meaning"] == "no message text in the raw files"
    assert df.loc[86, "basis"].startswith("aggregate counts only")
    assert 41 in df.index and df.loc[41, "basis"].startswith("not found")                         # its only row is after the cut-off: never read
    text = out.read_text()
    assert host not in text and "secret text" not in text and "corp.example" not in text and "pc0" not in text.replace("pcs", "")
    with pytest.raises(FileExistsError):                                                          # built once
        EL.build(raw_dir=raw_dir, out=out, ids=[507], cutoff="2026-09-27", log=lambda *_: None)


def test_the_builder_refuses_a_cutoff_in_the_locked_weeks(tmp_path, monkeypatch):
    from ew.detectors.log import event_lookup as EL
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    raw_dir, _ = _raw(tmp_path)
    with pytest.raises(Exception):
        EL.build(raw_dir=raw_dir, out=tmp_path / "x.csv", ids=[507], cutoff="2026-10-10", log=lambda *_: None)


def test_refresh_recomputes_meaning_and_group_from_the_stored_template_and_archives_the_file_before(tmp_path, monkeypatch):
    from ew.detectors.log import event_lookup as EL
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    p = _write_lookup(tmp_path / "data")
    df = pd.read_csv(p, keep_default_na=False)
    df["template"] = ["Completing a failed Read SCSI SRB request.", "x", "y", "Installation Failure: Windows failed to install.", ""]
    df["meaning"] = "old"
    df.to_csv(p, index=False)
    monkeypatch.setattr(EL, "settings", lambda: {"groups": {"storage_errors": [507], "update_failures": [20]}})
    EL.refresh(p, log=lambda *_: None, root=tmp_path)                                             # the archive copy and the log row go to the temporary root, not the project's _archive
    out = pd.read_csv(p, keep_default_na=False).set_index("event_id")
    assert out.loc[507, "meaning"] == "Completing a failed Read SCSI SRB request" and out.loc[507, "group"] == "storage_errors"
    assert out.loc[41, "group"] == "other" and out.loc[99, "meaning"] == "no message text in the raw files"
    archived = sorted((tmp_path / "_archive" / "STEP3B").glob("event_id_lookup_before_*.csv"))
    assert archived and (pd.read_csv(archived[-1])["meaning"] == "old").all()
    log = (tmp_path / "_archive" / "MOVES.csv").read_text().splitlines()
    assert len(log) == 1 and "copy, then meaning and group recomputed" in log[0]
    EL.refresh(p, log=lambda *_: None, root=tmp_path)                                             # a second call changes nothing and archives nothing
    assert len(sorted((tmp_path / "_archive" / "STEP3B").glob("*.csv"))) == 1


# ------------------------------------------------------------------------------------------------------------------ coverage of the raw files
def test_assign_groups_leaves_out_an_id_whose_raw_rows_are_a_small_part_of_the_store_count():
    from ew.detectors.log import event_lookup as EL
    df = pd.DataFrame({"event_id": [17, 19, 13, 86], "raw_over_store": [0.5, 0.007, 1.0, np.nan]})
    g, note = EL.assign_groups(df, {"min_coverage": 0.9, "groups": {"hardware_errors": [13, 17, 19]}})
    assert g == ["other", "other", "hardware_errors", "other"]
    assert note[0].startswith("left out of hardware_errors: the raw rows are 50.0% of the store count") and note[1].startswith("left out of hardware_errors: the raw rows are 0.7%")
    assert note[2] == "" and note[3] == ""
    g2, _ = EL.assign_groups(df, {"groups": {"hardware_errors": [13, 17, 19]}})                    # no floor: every YAML group stands
    assert g2 == ["hardware_errors", "hardware_errors", "hardware_errors", "other"]


def test_coverage_is_raw_rows_over_the_store_count_on_the_same_pc_days(tmp_path, monkeypatch):
    from ew.detectors.log import event_lookup as EL
    from tests.fixtures.store import make_store
    root = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root, n_pcs=30)
    d = root / "store" / "fleet" / "extra" / "d3_system_events__system_events_daily"
    d.mkdir(parents=True, exist_ok=True)
    k0, k1 = info["keys"][0], info["keys"][1]
    day = pd.Timestamp("2026-08-20")
    pd.DataFrame({"pc_key": [k0, k1], "date": [day, day], "day": [day, day], "evid_507": [10, 3], "evid_41": [4, 0], "evid_19": [100, 0]}).to_parquet(d / "2026-W20.parquet", index=False)
    raw = tmp_path / "orion" / "system_events_daily_log" / "2026-W20"
    rows = [{"computer_name": info["names"][0], "load_date": "2026-08-20", "event_id": "507"} for _ in range(10)]
    rows += [{"computer_name": info["names"][1], "load_date": "2026-08-20", "event_id": "507"} for _ in range(3)]
    rows += [{"computer_name": info["names"][0], "load_date": "2026-08-20", "event_id": "41"} for _ in range(2)]
    rows += [{"computer_name": info["names"][0], "load_date": "2026-08-20", "event_id": "19"}]
    _jsonl(raw / "option_a.jsonl.gz", rows)
    cov = EL.coverage([507, 41, 19], {507: "unselected text pulls", 41: "unselected text pulls", 19: "unselected text pulls"}, raw_dir=tmp_path / "orion", weeks=("2026-W20",))
    assert cov == {507: 1.0, 41: 0.5, 19: 0.01}


# ------------------------------------------------------------------------------------------------------------------ groups from counts
def test_group_matrix_sums_the_event_ids_of_a_group_and_keeps_missing_rows_missing():
    from ew.detectors.log import event_lookup as EL
    counts = pd.DataFrame({"evid_507": [1.0, 2.0, np.nan], "evid_41": [0.0, 5.0, np.nan], "evid_7026": [3.0, np.nan, np.nan], "evid_20": [0.0, 0.0, np.nan], "evid_99": [9.0, 9.0, 9.0],
                           "all_error": [7.0, 7.0, np.nan]})
    g = EL.group_matrix(counts, _lookup_rows())
    assert list(g.columns) == ["grp_storage_errors", "grp_unclean_reboots", "grp_driver_failures", "grp_update_failures"]      # "other" is not an input
    assert g["grp_storage_errors"].tolist()[:2] == [1.0, 2.0] and np.isnan(g["grp_storage_errors"].iloc[2])
    assert g["grp_driver_failures"].iloc[0] == 3.0 and np.isnan(g["grp_driver_failures"].iloc[1:]).all()     # a group whose only column is missing for the row is missing; the sum skips a missing member
    two = EL.group_matrix(counts.assign(evid_20=[0.0, np.nan, np.nan]), _lookup_rows().assign(group=["storage_errors", "unclean_reboots", "storage_errors", "update_failures", "other"]))
    assert two["grp_storage_errors"].tolist()[:2] == [4.0, 2.0]                                                 # 507 + 7026 for row 0; row 1 has 7026 missing and still sums 507
    assert g["grp_unclean_reboots"].tolist()[:2] == [0.0, 5.0]
    # a group none of whose columns is in the counts is left out
    assert "grp_storage_errors" not in EL.group_matrix(counts[["evid_41", "evid_20"]], _lookup_rows()).columns


def test_group_matrix_needs_only_the_counts_and_the_lookup():
    """The read side of the lookup never opens a raw file: no function that computes groups or names mentions a raw table, a message or a computer name."""
    from ew.detectors.log import counts as CT
    from ew.detectors.log import event_lookup as EL
    banned = ("system_events_daily_log", "read_raw_text", "computer_name", "message", "get_raw_dir", "read_json")
    for fn in (EL.group_matrix, EL.group_columns, EL.readable, EL.load, EL.group_label, CT.with_groups, CT.count_matrix, CT._read_source):
        src = inspect.getsource(fn)
        assert not [b for b in banned if b in src], (fn.__name__, [b for b in banned if b in src])


# ------------------------------------------------------------------------------------------------------------------ the detectors on the fixture store
def _setup(tmp_path, monkeypatch, with_events=True):
    from tests.fixtures.store import make_store, make_system_events
    root = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root, n_pcs=60)
    logs = make_system_events(root, info["keys"], share=0.6, seed=3)
    _write_lookup(root)
    ev_have = None
    if with_events:                                                                               # d3_events: event-category counts; includes PCs that have no system-event rows
        rng = np.random.RandomState(5)
        days = pd.date_range("2026-03-23", "2026-09-27", freq="D")
        ev_have = list(info["keys"][20:50])
        rows = [pd.DataFrame({"pc_key": k, "date": days, "day": days, "ev_app_crash": rng.poisson(0.5, len(days)), "ev_memory": rng.poisson(1.0, len(days)),
                              "ev_rows": rng.poisson(4, len(days))}) for k in ev_have]
        d = root / "store" / "fleet" / "extra" / "d3_events__events_daily"
        d.mkdir(parents=True, exist_ok=True)
        pd.concat(rows).to_parquet(d / "2026-W20.parquet", index=False)
    cfg = config.load_contest_config("log_detectors")["detectors"]
    end = (pd.Timestamp("2026-08-20") - EPOCH).days
    table = pd.DataFrame({"pc_key": info["keys"], "end_day": end, "ref_day": pd.Timestamp("2026-08-23"), "label": np.arange(60) % 2})
    return root, info, logs, cfg, table, ev_have


def test_events_source_adds_the_d3_events_columns_summed_over_the_same_seven_days_and_keeps_the_rows_scored(tmp_path, monkeypatch):
    from ew.detectors.log.counts import count_matrix
    root, info, logs, cfg, table, ev_have = _setup(tmp_path, monkeypatch)
    x0, has0 = count_matrix(table, cfg)
    x1, has1 = count_matrix(table, cfg, events_source=True)
    assert list(x1.columns[: x0.shape[1]]) == list(x0.columns) and list(x1.columns[x0.shape[1]:]) == ["ev_app_crash", "ev_memory", "ev_rows"]
    pd.testing.assert_frame_equal(x1[x0.columns], x0)
    assert (has0 == has1).all()                                                                  # the rows with log data are those with event-ID counts, whatever d3_events holds
    raw = pd.read_parquet(root / "store/fleet/extra/d3_events__events_daily/2026-W20.parquet")
    k = ev_have[0]
    d = raw[(raw["pc_key"] == k) & (raw["date"] >= "2026-08-14") & (raw["date"] <= "2026-08-20")]
    i = info["keys"].index(k)
    assert x1["ev_memory"].iloc[i] == d["ev_memory"].sum() and x1["ev_rows"].iloc[i] == d["ev_rows"].sum()
    no_ev = info["keys"].index(info["keys"][0])
    assert np.isnan(x1["ev_memory"].iloc[no_ev])                                                  # a PC with no d3_events row: NaN (the detectors read it as 0)


def test_events_source_ignores_every_day_after_the_window_end(tmp_path, monkeypatch):
    from ew.detectors.log.counts import count_matrix
    root, info, logs, cfg, table, ev_have = _setup(tmp_path, monkeypatch)
    a, _ = count_matrix(table, cfg, events_source=True)
    f = root / "store/fleet/extra/d3_events__events_daily/2026-W20.parquet"
    raw = pd.read_parquet(f)
    raw.loc[raw["date"] > pd.Timestamp("2026-08-20"), ["ev_app_crash", "ev_memory", "ev_rows"]] = 9999
    raw.to_parquet(f, index=False)
    b, _ = count_matrix(table, cfg, events_source=True)
    pd.testing.assert_frame_equal(a, b)


def test_a_group_without_a_second_source_refuses_events_source(tmp_path, monkeypatch):
    from ew.detectors.log.counts import count_matrix
    root, info, logs, cfg, table, _ = _setup(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="no second count source"):
        count_matrix(table, {**cfg, "group": "mac"}, events_source=True)
    from ew.detectors.log.counts import with_groups
    with pytest.raises(ValueError, match="only the windows group"):
        with_groups(pd.DataFrame({"evid_41": [1.0]}), {**cfg, "group": "mac"})


@pytest.mark.parametrize("name,params", [("count_pca", {"n_components": 3}), ("count_iforest", {"n_estimators": 20}), ("count_lof", {"n_neighbors": 5}),
                                         ("count_tfidf_pca", {"n_components": 3, "sublinear_tf": True, "min_df": 1}),
                                         ("count_tfidf_iforest", {"n_estimators": 20, "max_samples": "auto", "sublinear_tf": True, "min_df": 1}),
                                         ("count_tfidf_lof", {"n_neighbors": 5, "metric": "cosine", "sublinear_tf": True, "min_df": 1}),
                                         ("count_rarity", {"weight": "presence", "smoothing": 1.0})])
def test_every_count_detector_reads_groups_and_the_second_source_and_never_a_raw_file(tmp_path, monkeypatch, name, params):
    from ew.detectors.base import RowViews
    from ew.detectors.candidates import registry
    from ew.detectors.log.count_pca import counts_view
    root, info, logs, cfg, table, _ = _setup(tmp_path, monkeypatch)
    cfg = {**cfg, "sample_rows": 200}

    def no_raw(*a, **k):
        raise AssertionError("a raw message file was opened")
    monkeypatch.setattr(paths, "get_raw_dir", no_raw)                                             # per-PC text lives only there: any attempt to read it fails the test
    import ew.detectors.log.events as EV
    monkeypatch.setattr(EV, "read_raw_text", no_raw)
    shapes = {}
    for extra in ({}, {"groups": True}, {"events_source": True}, {"groups": True, "events_source": True}):
        views = RowViews(table, cfg)
        det = registry()[name]({**params, **extra})
        det.fit(views, 0)
        s = det.score(views)
        x, has = counts_view(views, {**params, **extra})
        shapes[tuple(sorted(extra))] = x.shape[1]
        assert np.isnan(s[~has]).all() and np.isfinite(s[has]).all() and has.sum() == len(logs["with_logs"])
        assert det.resolved_params()["groups"] if extra.get("groups") else True
    base = shapes[()]
    assert shapes[("groups",)] == base + 3 and shapes[("events_source",)] == base + 3 and shapes[("events_source", "groups")] == base + 6       # 3 groups with a column in the fixture (507, 41, 7026), 3 d3_events columns


def test_groups_change_the_scores_and_the_group_columns_are_the_sums_of_the_event_id_columns(tmp_path, monkeypatch):
    from ew.detectors.base import RowViews
    from ew.detectors.log.count_pca import counts_view
    root, info, logs, cfg, table, _ = _setup(tmp_path, monkeypatch, with_events=False)
    v = RowViews(table, cfg)
    x, has = counts_view(v, {})
    xg, _ = counts_view(v, {"groups": True})
    assert xg.shape[1] == x.shape[1] + 3
    from ew.detectors.log.counts import count_matrix, with_groups
    c, _ = count_matrix(table, cfg)
    g = with_groups(c, cfg)
    assert np.allclose(np.nan_to_num(g["grp_storage_errors"]), np.nan_to_num(c["evid_507"]))          # the fixture has only 507 in the storage group
    assert np.allclose(np.nan_to_num(g["grp_driver_failures"]), np.nan_to_num(c["evid_7026"]))


def test_a_missing_lookup_is_an_error_naming_the_command_not_an_empty_input(tmp_path, monkeypatch):
    from ew.detectors.log import event_lookup as EL
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "empty"))
    with pytest.raises(FileNotFoundError, match="python -m ew event-lookup"):
        EL.load()
    root, info, logs, cfg, table, _ = _setup(tmp_path, monkeypatch, with_events=False)
    (root / "_build" / "event_id_lookup.csv").unlink()            # test data of this test's temporary root
    from ew.detectors.base import RowViews
    from ew.detectors.log.count_pca import counts_view
    with pytest.raises(FileNotFoundError):
        counts_view(RowViews(table, cfg), {"groups": True})
    counts_view(RowViews(table, cfg), {})                           # without groups the lookup is not needed


def test_the_lookup_is_part_of_the_frame_hash_of_the_log_contest(tmp_path, monkeypatch):
    from ew.detectors.log.provider import LogProvider
    root, *_ = _setup(tmp_path, monkeypatch, with_events=False)
    monkeypatch.setattr("ew.cases.provider.FrameProvider.frame_hash", lambda self, scale, variant=None: "frame")
    a = LogProvider().frame_hash("smoke")
    p = root / "_build" / "event_id_lookup.csv"
    df = pd.read_csv(p)
    df.loc[0, "meaning"] = "changed"
    df.to_csv(p, index=False)
    assert LogProvider().frame_hash("smoke") != a


# ------------------------------------------------------------------------------------------------------------------ readable names
def test_readable_names_for_event_columns_groups_and_numbers():
    from ew.detectors.log import event_lookup as EL
    lk = _lookup_rows()
    assert EL.readable("evid_507", lk) == "event 507 (StorDiag, Error): Completing a failed non-ReadWrite SCSI SRB request"
    assert EL.readable("d3_system_events__system_events_daily__evid_41__max", lk) == \
        "event 41 (Kernel-Power, Critical): The system has rebooted without cleanly shutting down first (max)"
    assert EL.readable("grp_storage_errors", lk) == "storage errors"
    assert EL.readable("evid_99", lk) == "event 99 (Error): no message text in the raw files"
    assert EL.readable("evid_20", lk).endswith("with error # [unconfirmed: the raw files hold 50.0% of what this column counts]")          # min_coverage 0.9
    assert EL.readable("evid_12345", lk) == "event 12345"
    assert EL.readable("cpu_mean", lk) == "cpu_mean" and EL.readable("A_plus_B_score", lk) == "A_plus_B_score"      # nothing to translate: no lookup is read


def test_alert_reasons_carry_the_readable_names(tmp_path, monkeypatch):
    from ew.explain import reasons as RS
    root = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root))
    _write_lookup(root)

    class Linear:
        def predict_proba(self, x):
            p = 1 / (1 + np.exp(-(x @ np.array([1.0, 0.5, 0.0]))))
            return np.c_[1 - p, p]
    cols = ["d3_system_events__system_events_daily__evid_507__max", "cpu_mean", "x"]
    x = np.array([[3.0, 1.0, 0.0]])
    bg = np.zeros((20, 3))
    out = RS.shapley_reasons(Linear(), x, bg, cols, {"permutations": 16, "seed": 0, "top": 3}, "B")
    labels = {r["player"]: r["label"] for r in out[0]["reasons"]}
    assert labels[cols[0]].startswith("event 507 (StorDiag, Error):") and labels["cpu_mean"] == "cpu_mean"
    ev = RS.event_reasons({"evid_507": 12, "evid_41": 3, "evid_20": 0, "all_error": 99, "evid_7026": float("nan")}, top=5)
    assert [e["column"] for e in ev] == ["evid_507", "evid_41"] and ev[0]["count"] == 12 and ev[1]["name"].startswith("event 41 (Kernel-Power, Critical)")
    assert RS.event_reasons({}, top=3) == []                                                      # nothing to name: the lookup is not needed


# ------------------------------------------------------------------------------------------------------------------ the settings of the contest
def test_every_count_detector_has_the_same_settings_with_groups_with_the_second_source_and_with_both():
    from ew.contest.grid import expand_grid
    cfg = config.load_contest_config("log_detectors")
    st = expand_grid(cfg)
    counted = ("count_pca", "count_iforest", "count_lof", "count_tfidf_pca", "count_tfidf_iforest", "count_tfidf_lof", "count_rarity")
    keys = ("groups", "events_source")
    by = {}
    for s in st:
        flags = tuple(bool(s.params.get(k)) for k in keys)
        assert set(s.params) & set(keys) <= set(keys) and all(s.params.get(k) in (None, True) for k in keys)       # absent or true, never an explicit false
        if flags != (False, False):
            assert s.candidate_name in counted and s.tier == 2
        base = {k: v for k, v in s.params.items() if k not in keys}
        by.setdefault((s.candidate_name, flags), set()).add(json.dumps(base, sort_keys=True))
    for name in counted:
        variants = [by.get((name, f), set()) for f in ((True, False), (False, True), (True, True))]
        assert all(v == variants[0] for v in variants) and len(variants[0]) >= 6, name         # the same main-parameter values in all three variants
        assert variants[0] <= by[(name, (False, False))] | variants[0]
    new = [s for s in st if s.params.get("groups") or s.params.get("events_source")]
    assert len(new) == 156 and len(st) == 399 + 156
    assert Counter(s.tier for s in st if s not in new)[1] == sum(1 for s in st if s.tier == 1)          # no Tier 1 setting was added: the plan's table is unchanged


# ------------------------------------------------------------------------------------------------------------------ STEP 3C 10d: d3_events label neutrality and report-only settings
def test_events_availability_counts_rows_with_d3_events_by_label_and_week(tmp_path, monkeypatch):
    from ew.detectors.log import availability as AV
    root, info, logs, cfg, table, ev_have = _setup(tmp_path, monkeypatch)
    cfg = {**cfg, "availability": {"max_gap": 0.02, "chunk_rows": 25}}
    frame = table.assign(week="2026-W34", coverage=7)
    fl = AV.events_flags(frame, cfg)
    assert set(np.array(info["keys"])[fl["has_events"].to_numpy()]) == set(ev_have)
    assert set(np.array(info["keys"])[fl["has_counts"].to_numpy()]) == logs["with_logs"]
    out = AV.events_by_label_and_week(frame, fl, 0.02)
    assert list(out.columns) == ["week", "label", "rows", "share_events", "share_counts", "gap_events", "gap_counts", "max_gap_allowed", "exceeds"]
    r1, r0 = frame[frame.label == 1], frame[frame.label == 0]
    exp = fl.loc[r1.index, "has_events"].mean() - fl.loc[r0.index, "has_events"].mean()
    assert abs(out["gap_events"].iloc[0] - exp) < 1e-12 and out["rows"].sum() == 60
    m = AV.matched_by_coverage(frame, fl.rename(columns={"has_counts": "_ids", "has_events": "has_counts"}), 0.02)
    assert len(m) == 1 and m["gap_matched"].iloc[0] == pytest.approx(exp)                            # one coverage group: matched equals unmatched


def test_report_only_settings_never_win_never_enter_the_top_lists_and_get_no_score_files():
    from ew.detectors import scores as SC
    assert SC.report_only("log_detectors", {"events_source": True, "n_components": 3}) and SC.report_only("log_detectors", {"groups": True, "events_source": True})
    assert not SC.report_only("log_detectors", {"groups": True}) and not SC.report_only("log_detectors", {"n_components": 3})
    assert not SC.report_only("metric_detectors", {"events_source": True})                           # only the contest that lists the parameter
    rows = pd.DataFrame([{"scale": "dev", "status": "ok", "candidate": "count_pca", "family": "count", "tier": 2, "frame_hash": "f", "code_hash": "c", "fold": f, "seed": 0, "metrics_json": json.dumps({"roc_auc": auc}),
                          "params_json": json.dumps({"setting": st, "reference": False, "simplicity_rank": 3, "resolved": {}})}
                         for st, auc in (({"n_components": 5}, 0.6), ({"n_components": 5, "events_source": True}, 0.9)) for f in ("2026-W36", "2026-W37")])
    plain = SC.top_settings(rows, "dev", 5)
    only_served = SC.top_settings(rows, "dev", 5, contest="log_detectors")
    assert len(plain) == 2 and plain[0]["setting"].get("events_source") is True
    assert [e["setting"] for e in only_served] == [{"n_components": 5}]
