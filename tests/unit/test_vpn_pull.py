"""The VPN session code (ew.vpn) on small made-up data: the ticket merge rule, the day split and resume of job A, the decisions of B, C and D, the dry run (no network), the rebuild helpers.
Nothing here connects to anything or reads a real store."""

from __future__ import annotations

import gzip
import json
import os
import shutil
import socket
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ew.vpn import backfill as BF
from ew.vpn import bq
from ew.vpn import checks as CK
from ew.vpn import core as K
from ew.vpn import estimates as E
from ew.vpn import plan as PL
from ew.vpn import rebuild_orion as RO
from ew.vpn import rebuild_tickets as RT
from ew.vpn import refresh_compare as RC
from ew.vpn import snow as SN

REAL_CFG = K.ROOT / "configs" / "vpn_pull.yaml"


@pytest.fixture(autouse=True)
def restore_session_env():
    """ORION_VPN_SESSION is put back to what it was after every test (a test of the other VPN file must not leak it into these)."""
    old = os.environ.get("ORION_VPN_SESSION")
    yield
    if old is None:
        os.environ.pop("ORION_VPN_SESSION", None)
    else:
        os.environ["ORION_VPN_SESSION"] = old


@pytest.fixture
def vroot(tmp_path, monkeypatch):
    """A temporary project root with the real vpn_pull.yaml, so logs, status files and outputs never touch the real folders."""
    (tmp_path / "configs").mkdir()
    shutil.copy(REAL_CFG, tmp_path / "configs" / "vpn_pull.yaml")
    monkeypatch.setattr(K, "ROOT", tmp_path)
    monkeypatch.setattr(bq, "dataset", lambda: "ds")
    return tmp_path


# ---------------------------------------------------------------------------------------------------------------- the merge rule

def test_newest_sys_updated_on_wins_and_a_tie_goes_to_the_later_source():
    df = pd.DataFrame([
        {"number": "A", "sys_updated_on": "2026-09-01 10:00:00", "state": "store old", "_src": 0},
        {"number": "A", "sys_updated_on": "2026-09-02 10:00:00", "state": "refresh newer", "_src": 1},
        {"number": "B", "sys_updated_on": "2026-09-05 10:00:00", "state": "store newer", "_src": 0},
        {"number": "B", "sys_updated_on": "2026-09-04 10:00:00", "state": "refresh older", "_src": 1},
        {"number": "C", "sys_updated_on": "2026-09-05 10:00:00", "state": "store tie", "_src": 0},
        {"number": "C", "sys_updated_on": "2026-09-05 10:00:00", "state": "refresh tie", "_src": 1},
        {"number": "D", "sys_updated_on": None, "state": "store without a date", "_src": 0},
        {"number": "D", "sys_updated_on": "2026-01-01 00:00:00", "state": "refresh with a date", "_src": 1},
        {"number": "E", "sys_updated_on": "2026-09-05 10:00:00", "state": "store has a date", "_src": 0},
        {"number": "E", "sys_updated_on": None, "state": "refresh has none", "_src": 1},
        {"number": "F", "sys_updated_on": "2026-09-05 10:00:00", "state": "only in the store", "_src": 0},
    ])
    got = RT.newest(df.sample(frac=1, random_state=3)).set_index("number")["state"].to_dict()
    assert got == {"A": "refresh newer", "B": "store newer", "C": "refresh tie", "D": "refresh with a date", "E": "store has a date", "F": "only in the store"}


def test_merge_newest_keeps_the_store_columns_first_and_one_row_per_number_with_later_refreshes_winning_ties():
    cur = pd.DataFrame({"number": ["A", "B"], "sys_updated_on": ["2026-09-01 00:00:00"] * 2, "resolved_at": [None, "x"], "state": ["Open", "Closed"]})
    r1 = pd.DataFrame({"number": ["A", "C"], "sys_updated_on": ["2026-09-03 00:00:00"] * 2, "resolved_at": ["2026-09-03 01:00:00", None], "extra": ["e1", "e2"]})
    r2 = pd.DataFrame({"number": ["A"], "sys_updated_on": ["2026-09-03 00:00:00"], "resolved_at": ["second"]})
    m = RT.merge_newest(cur, [r1, r2])
    assert list(m.columns)[:4] == ["number", "sys_updated_on", "resolved_at", "state"] and "extra" in m.columns
    assert m["number"].is_unique and set(m["number"]) == {"A", "B", "C"}
    a = m.set_index("number").loc["A"]
    assert a["resolved_at"] == "second" and a["_src"] == 2            # equal date: the later refresh folder wins
    assert m.set_index("number").loc["B", "_src"] == 0 and m.set_index("number").loc["C", "_src"] == 1


def _store(tmp_path, weeks):
    d = tmp_path / "store"
    d.mkdir()
    for wk, rows in weeks.items():
        pq.write_table(pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False), d / f"{wk}.parquet")
    return d


def _refresh(tmp_path, name, days):
    d = tmp_path / name
    d.mkdir()
    for day, rows in days.items():
        with gzip.open(d / f"{day}.jsonl.gz", "wt", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    return d


def test_plan_finds_the_weeks_that_change_including_a_ticket_whose_opened_day_moved_week(tmp_path):
    store = _store(tmp_path, {
        "2026-W35": [{"number": "T1", "opened_at_ts": pd.Timestamp("2026-08-26 10:00"), "sys_updated_on": "2026-08-27 00:00:00"},
                     {"number": "T2", "opened_at_ts": pd.Timestamp("2026-08-27 10:00"), "sys_updated_on": "2026-08-27 00:00:00"}],
        "2026-W36": [{"number": "T3", "opened_at_ts": pd.Timestamp("2026-09-01 10:00"), "sys_updated_on": "2026-09-02 00:00:00"}]})
    ref = _refresh(tmp_path, "ref", {"2026-08-26": [{"number": "T1", "opened_at": "2026-08-26 10:00:00", "sys_updated_on": "2026-09-20 00:00:00", "resolved_at": "2026-09-20 00:00:00"}],
                                     "2026-09-14": [{"number": "T3", "opened_at": "2026-09-14 09:00:00", "sys_updated_on": "2026-09-15 00:00:00"},       # opened day moved from W36 to W38
                                                    {"number": "T9", "opened_at": "2026-09-14 11:00:00", "sys_updated_on": "2026-09-14 11:00:00"}]})     # new ticket
    pl = RT.plan(store, [ref])
    assert pl["refresh_rows"] == 3 and pl["numbers_from_refresh"] == 3 and pl["numbers_kept_from_store"] == 0
    assert pl["new_week"] == {"T1": "2026-W35", "T3": "2026-W38", "T9": "2026-W38"}
    assert pl["affected_weeks"] == ["2026-W35", "2026-W36", "2026-W38"]          # W36 loses T3, W35 changes T1, W38 gains T3 and T9; T2 stays in the rebuilt W35 as an untouched row


def test_an_older_refresh_copy_does_not_replace_a_newer_store_row(tmp_path):
    store = _store(tmp_path, {"2026-W35": [{"number": "T1", "opened_at_ts": pd.Timestamp("2026-08-26 10:00"), "sys_updated_on": "2026-10-01 00:00:00"}]})
    ref = _refresh(tmp_path, "ref", {"2026-08-26": [{"number": "T1", "opened_at": "2026-08-26 10:00:00", "sys_updated_on": "2026-09-01 00:00:00"}]})
    pl = RT.plan(store, [ref])
    assert pl["src_of"] == {"T1": 0} and pl["numbers_kept_from_store"] == 1


def test_week_rows_takes_the_winning_raw_rows_and_assemble_copies_the_untouched_weeks(tmp_path):
    cols = ["number", "opened_at_ts", "sys_updated_on", "state", "source_week", "pc_key_v5"]
    store = _store(tmp_path, {"2026-W35": [{"number": "T1", "opened_at_ts": pd.Timestamp("2026-08-26 10:00"), "sys_updated_on": "2026-08-27 00:00:00", "state": "Open", "source_week": "2026-W35", "pc_key_v5": "k"}],
                              "2026-W30": [{"number": "T0", "opened_at_ts": pd.Timestamp("2026-07-22 10:00"), "sys_updated_on": "2026-07-23 00:00:00", "state": "Closed", "source_week": "2026-W30", "pc_key_v5": "k"}]})
    ref = _refresh(tmp_path, "ref", {"2026-08-26": [{"number": "T1", "opened_at": "2026-08-26 10:00:00", "sys_updated_on": "2026-09-20 00:00:00", "state": "Closed"}]})
    pl = RT.plan(store, [ref])
    rc = ["number", "sys_updated_on", "state"]
    rows = RT.week_rows(store, pl, "2026-W35", rc)
    assert rows.set_index("number").loc["T1", "state"] == "Closed" and rows.set_index("number").loc["T1", "_src"] == 1
    p = RT.write_raw_week(tmp_path / "raw", "2026-W35", rows, rc)
    assert json.loads(gzip.open(p, "rt").readline())["state"] == "Closed"
    # assemble: W30 is copied, W35 comes from the rebuilt folder, the links of the affected week are replaced
    (store / "labels").mkdir()
    pd.DataFrame({"x": [1]}).to_parquet(store / "labels" / "2026-W30.parquet")
    pd.DataFrame({"number": ["T0", "T1"], "pc_key_fleet": ["a", "b"], "link_fleet": ["x", "x"]}).to_parquet(store / "ticket_links.parquet")
    (store / "_build.json").write_text(json.dumps({"weeks": {"2026-W30": {"tickets": 1}, "2026-W35": {"tickets": 1}}}))
    rb = tmp_path / "rebuilt"
    (rb / "labels").mkdir(parents=True)
    pq.write_table(pa.Table.from_pandas(pd.DataFrame([{"number": "T1", "state": "Closed"}]), preserve_index=False), rb / "2026-W35.parquet")
    pd.DataFrame({"number": ["T1"], "pc_key_fleet": ["b2"], "link_fleet": ["y"]}).to_parquet(rb / "ticket_links.parquet")
    (rb / "_build.json").write_text(json.dumps({"weeks": {"2026-W35": {"tickets": 1, "linked": 1}}}))
    out = tmp_path / "new"
    info = RT.assemble(store, rb, out, ["2026-W35"], {"T1"})
    assert info["weeks_copied"] == ["2026-W30"] and info["weeks_rebuilt"] == ["2026-W35"]
    links = pd.read_parquet(out / "ticket_links.parquet").set_index("number")
    assert links.loc["T0", "pc_key_fleet"] == "a" and links.loc["T1", "pc_key_fleet"] == "b2"
    assert (store / "2026-W35.parquet").exists() and pq.read_table(store / "2026-W35.parquet").column("state")[0].as_py() == "Open"      # the current store is untouched
    assert cols[0] == "number"


# ---------------------------------------------------------------------------------------------------------------- job A

def test_plan_days_marks_the_pull_day_partial_with_the_start_moment_as_cutoff():
    days = SN.plan_days("2026-10-28", datetime(2026, 10, 30, 9, 5, 7))
    assert [(str(d), p, c) for d, p, c in days] == [("2026-10-28", False, None), ("2026-10-29", False, None), ("2026-10-30", True, "2026-10-30 09:05:07")]
    assert SN.day_filter(date(2026, 8, 22), None, "^ORDERBYsys_created_on") == "sys_created_on>=2026-08-22 00:00:00^sys_created_on<2026-08-23 00:00:00^ORDERBYsys_created_on"


def fake_api(tickets_by_day, page=2):
    """A request function over made-up tickets (a dict day -> list of incidents); counts the pages served."""
    calls = {"n": 0}

    def request(params):
        calls["n"] += 1
        day = params["filter"].split("sys_created_on>=")[1][:10]
        rows = tickets_by_day.get(day, [])
        off, lim = int(params["offset"]), int(params["limit"])
        return {"incidents": rows[off: off + lim], "next": [{"totalRowCount": len(rows)}]}
    return request, calls


def mk(n, day, upd):
    return {"number": n, "opened_at": f"{day} 08:00:00", "sys_created_on": f"{day} 08:00:00", "sys_updated_on": upd}


def test_job_a_pulls_every_day_resumes_after_a_stop_and_writes_one_manifest_row_per_day(vroot):
    data = {"2026-10-26": [mk("A1", "2026-10-26", "2026-10-26 09:00:00"), mk("A2", "2026-10-26", "2026-10-27 09:00:00"), mk("A3", "2026-10-26", "2026-10-26 10:00:00")],
            "2026-10-27": [mk("B1", "2026-10-27", "2026-10-27 09:00:00")], "2026-10-28": []}
    request, _ = fake_api(data)
    job = K.Job("tickets", vroot / "snow" / "t", SN.MANIFEST_FIELDS)
    # stop the first day after one page: the checkpoint keeps it
    with pytest.raises(KeyboardInterrupt):
        SN.fetch_day(job, date(2026, 10, 26), None, request, 2, "Last 365 days", "", stop_after_pages=1)
    st = json.loads((job.out / "_staging" / "2026-10-26.state.json").read_text())
    assert st["offset"] == 2 and not st["done"]
    res = SN.run(start="2026-10-26", tag="t", out_root=vroot / "snow", request=request, started=datetime(2026, 10, 28, 12, 0, 0), workers=2)
    assert res["failed"] == {} and res["rows"] == 4
    mf = pd.read_csv(vroot / "snow" / "t" / "MANIFEST_tickets.csv").set_index("day")
    assert mf.loc["2026-10-26", "rows"] == 3 and mf.loc["2026-10-26", "max_sys_updated_on"] == "2026-10-27 09:00:00" and mf.loc["2026-10-26", "min_opened_at"] == "2026-10-26 08:00:00"
    assert bool(mf.loc["2026-10-28", "partial"]) and mf.loc["2026-10-28", "cutoff"] == "2026-10-28 12:00:00" and mf.loc["2026-10-26", "api_total"] == 3
    assert len(mf.loc["2026-10-26", "sha256_gz"]) == 64
    with gzip.open(vroot / "snow" / "t" / "2026-10-26.jsonl.gz", "rt") as f:
        assert [json.loads(x)["number"] for x in f] == ["A1", "A2", "A3"]
    # a second run does nothing, and a later run pulls the partial day again (the first copy moves to _superseded)
    request2, calls = fake_api({**data, "2026-10-28": [mk("C1", "2026-10-28", "2026-10-28 09:00:00")]})
    again = SN.run(start="2026-10-26", tag="t", out_root=vroot / "snow", request=request2, started=datetime(2026, 10, 28, 15, 0, 0), workers=1)
    assert calls["n"] == 1 and again["rows"] == 5          # only the partial day was asked again
    assert list((vroot / "snow" / "t" / "_superseded").glob("2026-10-28_*"))
    later = SN.run(start="2026-10-26", tag="t", out_root=vroot / "snow", request=request2, started=datetime(2026, 10, 29, 9, 0, 0), workers=1)
    assert later["rows"] >= 5


def test_a_day_that_fails_does_not_stop_the_others(vroot):
    request, _ = fake_api({"2026-10-26": [mk("A1", "2026-10-26", "2026-10-26 09:00:00")], "2026-10-27": [mk("B1", "2026-10-27", "2026-10-27 09:00:00")]})

    def flaky(params):
        if "2026-10-26" in params["filter"]:
            raise RuntimeError("gave up after 12 tries (HTTP 503)")
        return request(params)
    res = SN.run(start="2026-10-26", tag="t", out_root=vroot / "snow", request=flaky, started=datetime(2026, 10, 28, 12, 0, 0), workers=2)
    assert list(res["failed"]) == ["2026-10-26"] and (vroot / "snow" / "t" / "2026-10-27.jsonl.gz").exists()
    assert json.loads((vroot / "logs" / "vpn1" / "status.json").read_text())["tickets"]["state"] == "failed"


def test_the_topup_is_the_same_job_with_another_start_day_and_tag(vroot):
    request, calls = fake_api({"2026-10-12": [mk("A1", "2026-10-12", "2026-11-08 09:00:00")]})
    res = SN.run(topup=True, out_root=vroot / "snow", request=request, started=datetime(2026, 10, 13, 8, 0, 0), workers=1)
    assert res["days"] == 2 and Path(res["out"]).name == K.settings()["tickets"]["topup_tag"] and (Path(res["out"]) / "2026-10-12.jsonl.gz").exists()


# ---------------------------------------------------------------------------------------------------------------- job B

def weekly(table, wk, rows, pcs):
    return {"table": table, "wk": wk, "n_rows": rows, "n_pcs": pcs}


def test_b3_decides_from_the_weeks_that_have_rows_for_the_whole_fleet():
    weeks = CK.monday_weeks("2026-04-11", "2026-07-20")
    assert weeks[0] == "2026-W16" and weeks[-1] == "2026-W30" and len(weeks) == 15
    rows = [weekly("device_daily_detail", w, 1000, 100) for w in weeks]
    rows += [weekly("battery_daily_detail", w, 900, 95) for w in weeks]                           # whole fleet in every week
    rows += [weekly("hygiene_checks_daily_summary", w, 50, 10) for w in weeks]                    # rows, but 10% of the fleet
    rows += [weekly("device_performance_daily_summary", w, 900, 95) for w in weeks[8:]]            # only from the 9th week
    d = CK.decide_backfill(rows, "device_daily_detail", ["battery_daily_detail", "hygiene_checks_daily_summary", "device_performance_daily_summary", "missing_table"], "2026-04-11", "2026-07-20", 0.9, 0.8)
    assert d["battery_daily_detail"]["ok"] and not d["hygiene_checks_daily_summary"]["ok"] and not d["device_performance_daily_summary"]["ok"] and not d["missing_table"]["ok"]
    assert d["hygiene_checks_daily_summary"]["share_weeks_with_rows"] == 1.0 and d["hygiene_checks_daily_summary"]["share_weeks_whole_fleet"] == 0.0
    assert d["device_performance_daily_summary"]["first_week_with_rows"] == weeks[8]


def test_b_finds_load_time_and_user_columns_by_name_and_the_tables_with_a_computer_name():
    cols = [{"table_name": "t1", "column_name": c, "data_type": ty} for c, ty in
            [("computer_name", "STRING"), ("load_date", "STRING"), ("ingestion_ts", "TIMESTAMP"), ("load_date_time", "DATETIME"), ("etl_note", "INT64"), ("last_logged_in_user", "STRING"), ("battery", "STRING")]]
    cols += [{"table_name": "t2", "column_name": "created_at", "data_type": "STRING"}]
    assert [c["column_name"] for c in CK.pick_time_columns(cols, "t1", K.settings()["checks"]["delay_column_pattern"])] == ["ingestion_ts", "load_date_time"]
    assert [c["column_name"] for c in CK.pick_user_columns(cols, K.settings()["checks"]["user_column_pattern"])] == ["last_logged_in_user"]
    assert CK.host_tables(cols) == ["t1"]
    assert "TIMESTAMP_DIFF(x," in CK.sql_b2("d", "t", "x", "TIMESTAMP") and "DATETIME_DIFF(x," in CK.sql_b2("d", "t", "x", "DATETIME")
    with pytest.raises(ValueError):
        CK.sql_b2("d", "t", "x", "STRING")


class FakeSession:
    """Stands in for bq.Session: serves made-up rows, counts the dry runs and the scans."""

    def __init__(self, job, rows_by_name):
        self.job, self.rows, self.dry_calls, self.started = job, rows_by_name, [], []

    def dry(self, sql, params, name):
        self.dry_calls.append(name)
        return 10 ** 9

    def start(self, sql, params, name, nb):
        self.started.append((name, sql))

        class J:
            total_bytes_billed = 10 ** 9
            job_id = "fakejob" + str(len(self.started))
        return J()

    def finish(self, j, name, nb):
        return j

    def batches(self, j):
        name = self.started[-1][0]
        yield self.rows[name]


def test_c_pulls_only_the_eligible_tables_that_fit_the_disk_and_splits_the_rows_by_day(vroot, monkeypatch):
    monkeypatch.setattr(E, "local_columns", lambda t, pull: ["computer_name", "load_date", "x"])
    monkeypatch.setattr(E, "local_rate", lambda t, pull: {"rows_per_day": 1e6, "bytes_per_row": 20.0, "rows": 1, "days": 1, "bytes": 1})
    dec = {"C": {"battery_daily_detail": {"ok": True}, "hygiene_checks_daily_summary": {"ok": True}, "device_performance_daily_summary": {"ok": False}}}
    rows = {"C:battery_daily_detail": [{"computer_name": "pc1", "load_date": "2026-04-11", "x": "1"}, {"computer_name": "pc2", "load_date": "2026-04-11", "x": "2"}, {"computer_name": "pc1", "load_date": "2026-04-12", "x": "3"}]}
    job = K.Job("backfill_C", BF.out_root(), BF.C_FIELDS)
    sess = FakeSession(job, rows)
    # room = 23 - 20 = 3 GB; battery needs 107 days x 1e6 x 20 B = 2.1 GB, hygiene the same: both (4.3 GB) do not fit, the priority list keeps battery (first) only
    res = BF.run_c(sess, dec, free_gb=23.0)
    assert res["pulled"] == ["battery_daily_detail"] and "hygiene_checks_daily_summary" in res["skipped"] and "device_performance_daily_summary" in res["skipped"]
    f = BF.out_root() / "battery_daily_detail" / "2026-04-11.jsonl.gz"
    assert sum(1 for _ in gzip.open(f, "rt")) == 2 and (BF.out_root() / "battery_daily_detail" / "2026-04-12.jsonl.gz").exists()
    mf = pd.read_csv(BF.out_root() / "MANIFEST_backfill_C.csv")
    assert set(mf["day"]) == {"2026-04-11", "2026-04-12"} and mf["rows"].sum() == 3
    assert "FROM `ds.battery_daily_detail` WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL" in sess.started[0][1]
    # a second run skips the finished table; no decisions = skipped
    assert BF.run_c(sess, dec, free_gb=23.0)["pulled"] == ["battery_daily_detail"] and len(sess.started) == 1
    assert BF.run_c(sess, {}, free_gb=23.0)["state"] == "skipped"


def test_d_chooses_the_snapshot_dates_from_the_disk_and_skips_when_even_presence_does_not_fit(vroot, monkeypatch):
    assert E.choose_snapshots(10.0, 1.0, 2.0, ["a", "b", "c", "d", "e", "f"]) == {"run": True, "dates": ["a", "b", "c", "d"], "reason": "4 of 6 snapshot dates fit"}
    assert E.choose_snapshots(0.5, 1.0, 2.0, ["a"])["run"] is False
    assert E.choose_snapshots(1.5, 1.0, 2.0, ["a"])["dates"] == []
    monkeypatch.setattr(BF, "d_estimates", lambda label, w, d: {"fixed_gb": 0.1, "per_snapshot_gb": 1.0})
    dec = {"D": {"device_drivers_daily_detail": {"ok": True}, "installed_application_daily_detail": {"ok": False}}}
    job = K.Job("backfill_D", BF.out_root(), BF.D_FIELDS)
    name = "D:device_drivers_daily_detail"
    rows = {name: [{"tag": "T", "c1": "1", "c2": "driver x", "c3": "500", "c4": ""}, {"tag": "P", "c1": "pc1", "c2": "2026-W20", "c3": "1,2", "c4": ""},
                   {"tag": "C", "c1": "pc1", "c2": "2026-05-12", "c3": "driver x", "c4": ""}, {"tag": "S", "c1": "pc1", "c2": "2026-04-13", "c3": "driver x", "c4": "1.0"}]}
    sess = FakeSession(job, rows)
    res = BF.run_d(sess, dec, free_gb=22.0)               # room 2 GB: 0.1 fixed + 1 snapshot date
    assert res["pulled"] == ["device_drivers_daily_detail"] and "installed_application_daily_detail" in res["skipped"]
    sql = sess.started[0][1]
    assert "dv.d IN ('2026-04-13')" in sql and "'2026-W15'" in sql
    snap = [json.loads(x) for x in gzip.open(BF.out_root() / "device_drivers_daily_detail" / "snapshots.jsonl.gz", "rt")]
    assert snap == [{"host": "pc1", "snap_date": "2026-04-13", "name": "driver x", "version": "1.0"}]
    assert BF.run_d(sess, dec, free_gb=20.05)["state"] == "skipped"


def test_plan_tables_pulls_everything_that_fits_else_the_priority_tables_in_order():
    sizes = {"battery": 0.6, "hygiene": 1.2, "perf": 0.7}
    assert E.plan_tables(40.0, 25.0, sizes, ["battery", "hygiene", "perf"], ["battery", "hygiene"])["pull"] == ["battery", "hygiene", "perf"]
    short = E.plan_tables(26.5, 25.0, sizes, ["battery", "hygiene", "perf"], ["battery", "hygiene"])
    assert short["pull"] == ["battery"] and set(short["skipped"]) == {"hygiene", "perf"}


# ---------------------------------------------------------------------------------------------------------------- the dry run and the network

def test_the_dry_run_guard_refuses_every_connection_and_counts_them():
    with PL.NoNetwork() as nn:
        with pytest.raises(OSError):
            socket.create_connection(("127.0.0.1", 9), timeout=1)
    assert nn.calls == 1


def test_importing_the_vpn_modules_loads_neither_requests_nor_the_google_client():
    code = ("import sys; import ew.vpn.core, ew.vpn.snow, ew.vpn.bq, ew.vpn.checks, ew.vpn.backfill, ew.vpn.plan, ew.vpn.rebuild_tickets, ew.vpn.rebuild_orion, ew.vpn.refresh_compare; "
            "bad = [m for m in ('requests', 'google.cloud.bigquery') if m in sys.modules]; print(bad)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(K.ROOT), env={**__import__("os").environ, "PYTHONPATH": str(K.ROOT / "src")})
    assert out.stdout.strip() == "[]", out.stderr[-400:]


# ---------------------------------------------------------------------------------------------------------------- the rebuild helpers

def test_match_healthy_is_seeded_stratified_and_never_takes_more_than_exists():
    pool = {5: [f"h{i}" for i in range(200)], 7: ["a", "b"]}
    m1 = RO.match_healthy({5: 2, 7: 3, 9: 1}, pool, per_case=50, seed=7)
    m2 = RO.match_healthy({5: 2, 7: 3, 9: 1}, pool, per_case=50, seed=7)
    assert m1 == m2 and len(m1[5]) == 100 and sorted(m1[7]) == ["a", "b"] and m1[9] == [] and len(set(m1[5])) == 100


def test_neutrality_reweights_the_healthy_share_to_the_case_strata():
    case = {5: [True, True, False, False], 7: [True]}
    healthy = {5: [True, False] * 10, 7: [True] * 5, 9: [False]}          # 50% in stratum 5, 100% in stratum 7; stratum 9 has no cases
    r = RO.neutrality(case, healthy)
    assert r["cases"] == 5 and r["share_cases"] == pytest.approx(3 / 5) and r["share_healthy_matched"] == pytest.approx((0.5 * 4 + 1.0) / 5) and r["gap_points"] == pytest.approx(0.0)
    assert RO.neutrality({5: [True]}, {})["cases"] == 0


def test_assemble_weekly_joins_the_day_files_of_a_week_into_one_valid_gzip_file(tmp_path):
    src = tmp_path / "battery"
    for day in ("2026-04-13", "2026-04-14", "2026-04-20"):
        K.write_json_lines_gz(src / f"{day}.jsonl.gz", [{"computer_name": "pc", "load_date": day}])
    rows = RO.assemble_weekly("battery_daily_detail", src, tmp_path / "out")
    assert rows == {"2026-W16": 2, "2026-W17": 1}
    f = tmp_path / "out" / "battery_daily_detail" / "2026-W16" / "backfill_vpn1.jsonl.gz"
    assert [json.loads(x)["load_date"] for x in gzip.open(f, "rt")] == ["2026-04-13", "2026-04-14"] and (f.parent / "backfill_vpn1.done").read_text() == "2 rows\n"
    assert RO.assemble_weekly("battery_daily_detail", src, tmp_path / "out") == {}


def test_compare_counts_filled_changed_and_cleared_fields_and_the_saturday_window():
    old = pd.DataFrame({"number": ["A", "B", "C", "D"], "resolved_at": [None, "x", "y", "z"], "state": ["Open", "Open", "Closed", "Closed"]}).astype({"resolved_at": "string", "state": "string"})
    new = pd.DataFrame({"number": ["A", "B", "C", "D"], "resolved_at": ["t", "x", "y2", None], "state": ["Resolved", "Open", "Closed", "Closed"]}).astype({"resolved_at": "string", "state": "string"})
    c = RC.field_changes(old, new, "resolved_at")
    assert c == {"resolved_at newly filled": 1, "resolved_at changed": 1, "resolved_at cleared": 1, "resolved_at unchanged": 1}
    assert RC.field_changes(old, new, "state")["state changed"] == 1
    w = RC.saturday_window(pd.Series(pd.to_datetime(["2026-08-08 10:00", "2026-08-14 23:00", "2026-08-15 01:00"])))
    assert list(w) == ["W32", "W32", "W33"]


# ---------------------------------------------------------------------------------------------------------------- B5 (ServiceNow computer configuration counts)

LIST_URL = "https://servicenow.invalid/api/wms/incident/list"
Q_TOTAL, Q_ASSIGNED, Q_OPER = "", "assigned_toISNOTEMPTY", "assigned_toISNOTEMPTY^install_status=1"


def fake_servicenow(counts, refuse=None):
    """A GET over made-up counts: {query: count}; `refuse` = {(style, query): status} for answers that are not 200 (style from the path). Records every call."""
    calls = []

    def style_of(url):
        return "table_api" if "/api/now/table/" in url else "stats_api" if "/api/now/stats/" in url else "list_api"

    def get(url, params):
        st = style_of(url)
        q = params.get("sysparm_query", params.get("filter", ""))
        calls.append((st, url, dict(params)))
        code = (refuse or {}).get((st, q), (refuse or {}).get((st, "*"), 200))
        if code != 200:
            return code, {}, {"error": "x"} if code else {"network_error": "ConnectionError"}
        n = counts[q]
        if st == "table_api":
            return 200, {"x-total-count": str(n)}, {"result": [{"sys_id": "1"}]}
        if st == "stats_api":
            return 200, {}, {"result": {"stats": {"count": str(n)}}}
        return 200, {}, {"result": {"incidents": [], "next": [{"totalRowCount": n}]}}
    return get, calls


def test_b5_reads_the_three_counts_with_limit_one_from_the_first_endpoint_that_answers(vroot):
    c5 = K.settings()["checks"]["b5"]
    get, calls = fake_servicenow({Q_TOTAL: 400000, Q_ASSIGNED: 250000, Q_OPER: 200000})
    rows = CK.b5_counts(get, c5, LIST_URL)
    assert [(r["count"], r["value"], r["endpoint"]) for r in rows] == [("total", 400000, "table_api"), ("assigned_to filled", 250000, "table_api"),
                                                                       ("assigned_to filled and install_status operational", 200000, "table_api")]
    assert len(calls) == 3 and all(c[0] == "table_api" and c[1] == "https://servicenow.invalid/api/now/table/cmdb_ci_computer" and c[2]["sysparm_limit"] == "1" and c[2]["sysparm_fields"] == "sys_id" for c in calls)
    assert [c[2]["sysparm_query"] for c in calls] == [Q_TOTAL, Q_ASSIGNED, Q_OPER]


def test_b5_falls_back_to_the_next_endpoint_and_to_the_list_api_of_job_a(vroot):
    c5 = K.settings()["checks"]["b5"]
    get, calls = fake_servicenow({Q_TOTAL: 10, Q_ASSIGNED: 7, Q_OPER: 5}, refuse={("table_api", "*"): 403, ("stats_api", "*"): 404})
    rows = CK.b5_counts(get, c5, LIST_URL)
    assert [r["endpoint"] for r in rows] == ["list_api"] * 3 and [r["value"] for r in rows] == [10, 7, 5]
    assert calls[-1][1] == "https://servicenow.invalid/api/wms/cmdb_ci_computer/list" and calls[-1][2]["limit"] == "1" and calls[-1][2]["filter"] == Q_OPER
    assert [c[0] for c in calls[:2]] == ["table_api", "stats_api"]
    get2, _ = fake_servicenow({Q_TOTAL: 10, Q_ASSIGNED: 7, Q_OPER: 5}, refuse={("table_api", "*"): 403})
    assert [r["endpoint"] for r in CK.b5_counts(get2, c5, LIST_URL)] == ["stats_api"] * 3


def test_b5_writes_what_is_not_allowed_and_carries_on(vroot):
    c5 = K.settings()["checks"]["b5"]
    none, _ = fake_servicenow({}, refuse={("table_api", "*"): 403, ("stats_api", "*"): 404, ("list_api", "*"): 0})
    rows = CK.b5_counts(none, c5, LIST_URL)
    assert len(rows) == 3 and all(r["endpoint"] == "none answered" and r["value"] == "" for r in rows)
    assert "table_api: not allowed (HTTP 403)" in rows[0]["note"] and "stats_api: table or endpoint not found (HTTP 404)" in rows[0]["note"] and "unreachable" in rows[0]["note"]
    field, _ = fake_servicenow({Q_TOTAL: 400000}, refuse={("table_api", Q_ASSIGNED): 400, ("table_api", Q_OPER): 400})
    rows = CK.b5_counts(field, c5, LIST_URL)
    assert rows[0]["value"] == 400000 and rows[1]["value"] == "" and rows[1]["note"] == "field or query not accepted (HTTP 400)" and rows[2]["note"] == rows[1]["note"]


def test_job_b_runs_b5_alone_writes_b5_csv_and_never_asks_bigquery(vroot):
    get, calls = fake_servicenow({Q_TOTAL: 400000, Q_ASSIGNED: 250000, Q_OPER: 200000})
    job = K.Job("checks", CK.out_dir(), CK.MANIFEST_FIELDS)
    sess = FakeSession(job, {})
    res = CK.run(sess, only=["B5"], today=date(2026, 10, 28), snow_get=get)
    assert res["failed"] == {} and res["done"] == ["B5"] and sess.dry_calls == [] and sess.started == []
    b5 = pd.read_csv(CK.out_dir() / "B5.csv", keep_default_na=False)
    assert list(b5.columns) == ["count", "query", "endpoint", "http_status", "value", "note"] and list(b5["value"]) == [400000, 250000, 200000]
    assert pd.read_csv(CK.out_dir() / "MANIFEST_checks.csv")["check"].tolist() == ["B5"]
    n = len(calls)
    CK.run(sess, only=["B5"], today=date(2026, 10, 28), snow_get=get)          # a finished check is skipped
    assert len(calls) == n


def test_job_b_carries_on_when_the_snow_side_raises(vroot):
    def broken(url, params):
        raise RuntimeError("boom")
    job = K.Job("checks", CK.out_dir(), CK.MANIFEST_FIELDS)
    res = CK.run(FakeSession(job, {}), only=["B5"], today=date(2026, 10, 28), snow_get=broken)
    assert "B5" in res["failed"] and res["done"] == []


def test_the_config_of_10a_one_snapshot_date_spare_20_and_the_spend_still_approved():
    c = K.settings()
    assert c["spare_gb"] == 20.0 and c["disk_floor_gb"] == 15.5
    assert c["backfill"]["d_snapshot_dates_priority"] == ["2026-04-13"]
    assert c["bigquery"]["session_cap_gb"] == 3500 and c["bigquery"]["approved_large"] == ["D:device_drivers_daily_detail", "D:installed_application_daily_detail"]
    assert E.choose_snapshots(5.2, 0.34, 1.19, c["backfill"]["d_snapshot_dates_priority"])["dates"] == ["2026-04-13"]
    assert E.choose_snapshots(100.0, 0.34, 1.19, c["backfill"]["d_snapshot_dates_priority"])["dates"] == ["2026-04-13"]       # never more than one, however much disk


# ---------------------------------------------------------------------------------------------------------------- B2 (10c: per-candidate try, TIMESTAMP and DATETIME only, nothing cast)

class FakeB2Client:
    """Stands in for the BigQuery session of job B: serves the column list and the B2 queries; raises on the candidate named in `bad`; records every query text."""

    def __init__(self, job, bad=None):
        self.job, self.bad, self.queries = job, bad, []

    def small(self, sql, params, name, cap_gb=None):
        if name == "columns":
            cols = []
            for t in ("device_performance_daily_summary", "device_daily_detail"):
                cols += [{"table_name": t, "column_name": "computer_name", "data_type": "STRING"}, {"table_name": t, "column_name": "load_date", "data_type": "STRING"},
                         {"table_name": t, "column_name": "dataproc_processed_ts", "data_type": "TIMESTAMP"}, {"table_name": t, "column_name": "tanium_collected_ts", "data_type": "TIMESTAMP"},
                         {"table_name": t, "column_name": "device_last_online_ts", "data_type": "STRING"},        # a string column named like a time: never used
                         {"table_name": t, "column_name": "batch_id", "data_type": "INT64"}]                       # an integer named like a batch: never used (the 10b error)
            cols.append({"table_name": "device_daily_detail", "column_name": "etl_loaded_at", "data_type": "DATETIME"})
            return cols
        self.queries.append((name, sql))
        if self.bad and name == self.bad:
            raise RuntimeError("BadRequest: 400 Invalid cast from INT64 to TIMESTAMP in project x-proj")
        return [{"day": "2026-10-20", "n_rows": 10, "median_hours": 7.5, "p95_hours": 20.1, "min_hours": 1.0, "max_hours": 30.0, "share_loaded_same_day": 0.1}]


def test_b2_uses_timestamp_and_datetime_columns_only_and_casts_nothing(vroot):
    job = K.Job("checks", CK.out_dir(), CK.MANIFEST_FIELDS)
    fake = FakeB2Client(job)
    res = CK.run(fake, only=["B2"], today=date(2026, 10, 28))
    names = [n for n, _ in fake.queries]
    assert names == ["B2:device_performance_daily_summary.dataproc_processed_ts", "B2:device_performance_daily_summary.tanium_collected_ts",
                     "B2:device_daily_detail.dataproc_processed_ts", "B2:device_daily_detail.tanium_collected_ts", "B2:device_daily_detail.etl_loaded_at"]
    for name, sql in fake.queries:                      # the time column itself is never cast (only the text load_date is turned into a day, as in B1 and B3)
        col = name.split(".")[-1]
        assert "SAFE_CAST" not in sql.upper() and f"CAST({col}" not in sql and f"TIMESTAMP({col})" not in sql and f"DATETIME({col})" not in sql
    assert "TIMESTAMP_DIFF(dataproc_processed_ts" in fake.queries[0][1] and "DATETIME_DIFF(etl_loaded_at" in fake.queries[-1][1]
    assert res["failed"] == {} and res["done"] == ["B2"]
    b2 = pd.read_csv(CK.out_dir() / "b2_delay_by_day.csv")
    assert len(b2) == 5 and set(b2["column"]) == {"dataproc_processed_ts", "tanium_collected_ts", "etl_loaded_at"}


def test_b2_one_failing_candidate_does_not_stop_the_others_and_the_csv_grows_row_by_row(vroot):
    job = K.Job("checks", CK.out_dir(), CK.MANIFEST_FIELDS)
    fake = FakeB2Client(job, bad="B2:device_performance_daily_summary.tanium_collected_ts")
    res = CK.run(fake, only=["B2"], today=date(2026, 10, 28))
    assert list(res["failed"]) == ["B2:device_performance_daily_summary.tanium_collected_ts"]
    b2 = pd.read_csv(CK.out_dir() / "b2_delay_by_day.csv")
    assert len(b2) == 4 and "tanium_collected_ts" not in set(b2.loc[b2["table"] == "device_performance_daily_summary", "column"])
    assert res["done"] == ["B2"]                                                             # the other columns answered
    state = json.loads((CK.out_dir() / "_state_checks.json").read_text())["b2"]
    assert state["device_performance_daily_summary.tanium_collected_ts"] == "failed" and state["device_daily_detail.etl_loaded_at"] == "done"
    # a second run asks only the failed candidate again and adds its rows to the CSV
    fake2 = FakeB2Client(job)
    CK.run(fake2, only=["B2"], today=date(2026, 10, 28))
    assert [n for n, _ in fake2.queries] == ["B2:device_performance_daily_summary.tanium_collected_ts"] and len(pd.read_csv(CK.out_dir() / "b2_delay_by_day.csv")) == 5


def test_error_texts_are_scrubbed_of_the_project_and_dataset_names(vroot, monkeypatch):
    monkeypatch.setattr(K, "bigquery_cfg", lambda: {"QUERY_PROJECT": "secretproj", "SOURCE_DATASET": "secretproj.secretds"})
    out = K.scrub_error("BadRequest: 400 POST https://x/projects/secretproj/jobs: table secretproj.secretds.t\nJob ID: abc-123-def")
    assert "secretproj" not in out and "secretds" not in out and "Job ID: <id>" in out
    K.set_status("x", {"state": "failed", "reason": "failed in secretproj"})
    assert "secretproj" not in (vroot / "logs" / "vpn1" / "status.json").read_text()
