"""The second VPN session (ew.vpn, step 10c) on small made-up data: job E (raw, aggregate and system modes), D2 and D-extension, F (user values as they are, no hashing), the local user-link check, the session-2
rebuild tables, the local coverage, the dry run and the preflight. Nothing here connects to anything or reads a real store."""

from __future__ import annotations

import gzip
import json
import os
import shutil
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from ew.vpn import backfill as BF
from ew.vpn import bq
from ew.vpn import core as K
from ew.vpn import estimates as E
from ew.vpn import local_coverage as LC
from ew.vpn import plan2
from ew.vpn import rebuild_orion as RO
from ew.vpn import rebuild_users as RU
from ew.vpn import session2
from ew.vpn import users as U
from ew.vpn import wholefleet as WF

REAL_CFG = K.ROOT / "configs" / "vpn_pull.yaml"


@pytest.fixture(autouse=True)
def restore_session_env():
    """ORION_VPN_SESSION is put back to what it was after every test, whatever the test or the code under test did to it."""
    old = os.environ.get("ORION_VPN_SESSION")
    yield
    if old is None:
        os.environ.pop("ORION_VPN_SESSION", None)
    else:
        os.environ["ORION_VPN_SESSION"] = old


@pytest.fixture
def vroot(tmp_path, monkeypatch):
    (tmp_path / "configs").mkdir()
    shutil.copy(REAL_CFG, tmp_path / "configs" / "vpn_pull.yaml")
    monkeypatch.setattr(K, "ROOT", tmp_path)
    monkeypatch.setattr(bq, "dataset", lambda: "ds")
    monkeypatch.delenv("ORION_VPN_SESSION", raising=False)
    return tmp_path


class FakeSession:
    """Stands in for bq.Session: serves made-up rows by query name, records the SQL and the parameters."""

    def __init__(self, job, rows_by_name, fail=()):
        self.job, self.rows, self.fail, self.started, self.dry_calls = job, rows_by_name, set(fail), [], []

    def dry(self, sql, params, name):
        self.dry_calls.append(name)
        return 10 ** 9

    def start(self, sql, params, name, nb):
        if name in self.fail:
            raise RuntimeError(f"BadRequest: {name} exploded")
        self.started.append((name, sql, params))

        class J:
            total_bytes_billed = 10 ** 9
            job_id = "fakejob" + str(len(self.started))
        return J()

    def finish(self, j, name, nb):
        return j

    def batches(self, j):
        yield self.rows[self.started[-1][0]]

    def small(self, sql, params, name, cap_gb=None):
        self.started.append((name, sql, params))
        return self.rows[name]


# ---------------------------------------------------------------------------------------------------------------- the session settings

def test_session2_settings_have_their_own_folders_and_the_raised_cap_and_the_session1_values_stay(vroot, monkeypatch):
    c1 = K.settings()
    assert c1["log_dir"] == "logs/vpn1" and c1["bigquery"]["session_cap_gb"] == 3500
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    c2 = K.settings()
    assert c2["log_dir"] == "logs/vpn2" and c2["status_file"] == "logs/vpn2/status.json"
    assert c2["bigquery"]["session_cap_gb"] == 6000 and c2["bigquery"]["per_query_cap_gb"] == 200 and c2["bigquery"]["usd_per_tb"] == 6.25 and c2["spare_gb"] == 20.0
    assert set(c2["bigquery"]["approved_large"]) == {"D2:installed_application_daily_detail", "E:system_events_daily_log", "E:event_details_daily_log", "E:application_performance_daily_summary", "G:driver_daily_pcs"}
    assert bq._budget_path() == vroot / "logs" / "vpn2" / "bq_budget.json"


# ---------------------------------------------------------------------------------------------------------------- job E

def test_e_aggregate_sql_one_row_per_pc_day_with_pv_the_fleet_top_names_and_no_free_text():
    for t in ("top_process_metric_daily_detail", "application_performance_daily_summary", "event_details_daily_log"):
        sql = WF.sql_aggregate("ds", t, "LOWER(host)")
        assert "CREATE TEMP FUNCTION pv" in sql and "GROUP BY host, d" in sql and "UNION ALL" in sql and "FROM topn" in sql
        assert "load_date >= @lo AND load_date < @hi" in sql and "IN UNNEST(@days)" in sql
        cols = WF.columns_of(t)
        assert len(cols) == len(set(cols)) and cols[-1].endswith(str(WF.SPECS[t]["top"]["n"]))
        assert f"STRUCT({', '.join(c + ' AS ' + c for c in cols)})" in sql
    assert "SELECT *" not in sql and "event_evidence" not in sql and "message" not in sql


def test_e_system_sql_is_the_october_filter_narrowed_as_in_fleet_agg():
    sql = WF.sql_system("ds", "H")
    assert "GROUP BY host, day, log_name, level, event_id" in sql and "log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'" in sql and "message" not in sql


def test_e_specs_cover_the_priority_tables_first_and_every_table_has_a_mode():
    assert WF.ORDER[:5] == ["wireless_network_daily_detail", "application_crash_daily_log", "top_process_metric_daily_detail", "device_driver_errors_daily_detail", "dhcp_interface_daily_detail"]
    assert {WF.SPECS[t]["mode"] for t in WF.ORDER} == {"raw", "aggregate", "system"}
    assert WF.SPECS["top_process_metric_daily_detail"]["range"] == "all" and WF.pv_function().count("'") > 20


def test_e_missing_days_come_from_the_coverage_file_and_a_range_all_table_takes_every_day(vroot):
    f = vroot / "docs" / "build_log" / "VPN2_MISSING_DAYS.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"wireless_network_daily_detail": ["2026-04-11", "2026-04-12"], "battery_daily_detail": []}))
    assert WF.missing_days("wireless_network_daily_detail") == ["2026-04-11", "2026-04-12"] and WF.missing_days("battery_daily_detail") == []
    assert len(WF.missing_days("top_process_metric_daily_detail")) == 200 and WF.missing_days("top_process_metric_daily_detail")[0] == "2026-04-11"


def test_e_pulls_raw_aggregate_and_system_tables_splits_by_day_and_one_failing_table_does_not_stop_the_next(vroot, monkeypatch):
    monkeypatch.setattr(WF, "missing_days", lambda t, path=None: ["2026-04-11", "2026-04-12"])
    monkeypatch.setattr(E, "local_columns", lambda t, pull: ["computer_name", "load_date", "ssid", "signal_strength"])
    monkeypatch.setattr(E, "local_rate", lambda t, pull: {"rows_per_day": 1e5, "bytes_per_row": 10.0, "rows": 1, "days": 1, "bytes": 1})
    top_payload = lambda n: json.dumps({c: (n if c == "n_rows" else None) for c in WF.columns_of("top_process_metric_daily_detail")})
    rows = {"E:wireless_network_daily_detail": [{"computer_name": "pc1", "load_date": "2026-04-11", "ssid": "corp", "signal_strength": "4"},
                                                {"computer_name": "pc2", "load_date": "2026-04-12", "ssid": "corp", "signal_strength": "2"}],
            "E:top_process_metric_daily_detail": [{"tag": "D", "c1": "pc1", "c2": "2026-04-11", "c3": top_payload(5)}, {"tag": "D", "c1": "pc2", "c2": "2026-04-11", "c3": top_payload(7)},
                                                  {"tag": "D", "c1": "pc1", "c2": "2026-04-12", "c3": top_payload(6)}, {"tag": "T", "c1": "1", "c2": "chrome", "c3": "12.5"}],
            "E:system_events_daily_log": [{"host": "pc1", "day": "2026-04-11", "log_name": "System", "level": "Error", "event_id": "41", "n": 2}]}
    job = K.Job("wholefleet_E", WF.out_root(), WF.E_FIELDS)
    sess = FakeSession(job, rows, fail={"E:application_crash_daily_log"})
    res = WF.run(sess, free_gb=100.0, tables=["wireless_network_daily_detail", "application_crash_daily_log", "top_process_metric_daily_detail", "system_events_daily_log"])
    assert res["pulled"] == ["wireless_network_daily_detail", "top_process_metric_daily_detail", "system_events_daily_log"] and list(res["failed"]) == ["application_crash_daily_log"]
    root = WF.out_root()
    assert sum(1 for _ in gzip.open(root / "wireless_network_daily_detail" / "2026-04-11.jsonl.gz", "rt")) == 1
    csvf = root / "top_process_metric_daily_detail" / "2026-04-11.csv.gz"
    t = pd.read_csv(csvf)
    assert list(t.columns) == ["host", "day"] + WF.columns_of("top_process_metric_daily_detail") and len(t) == 2 and set(t["n_rows"]) == {5, 7}
    names = json.loads(next((root / "top_process_metric_daily_detail").glob("top_names_*.json")).read_text())
    assert names["names"][0]["item"] == "chrome" and names["days"] == ["2026-04-11", "2026-04-12"]
    assert json.loads(gzip.open(root / "system_events_daily_log" / "2026-04-11.jsonl.gz", "rt").readline())["event_id"] == "41"
    mf = pd.read_csv(root / "MANIFEST_wholefleet_E.csv")
    assert set(mf["table"]) == {"wireless_network_daily_detail", "top_process_metric_daily_detail", "system_events_daily_log"} and (mf["verified"] == "gunzip sha256 == plain sha256").all()
    sql_w = next(s for n, s, _ in sess.started if n == "E:wireless_network_daily_detail")
    assert "SELECT computer_name, load_date, ssid, signal_strength FROM `ds.wireless_network_daily_detail`" in sql_w and "@lo" in sql_w
    # a second run pulls nothing again (a finished table is skipped) and asks the failed table once more
    sess2 = FakeSession(job, {**rows, "E:application_crash_daily_log": [{"computer_name": "pc1", "load_date": "2026-04-11", "process_name": "x", "application_version": "1", "crash_count": "1"}]})
    res2 = WF.run(sess2, free_gb=100.0, tables=["wireless_network_daily_detail", "application_crash_daily_log", "top_process_metric_daily_detail", "system_events_daily_log"])
    assert [n for n, _, _ in sess2.started] == ["E:application_crash_daily_log"] and res2["failed"] == {}


def test_e_skips_a_table_that_does_not_fit_with_the_reason_and_still_runs_the_next(vroot, monkeypatch):
    monkeypatch.setattr(WF, "missing_days", lambda t, path=None: ["2026-04-11"])
    monkeypatch.setattr(E, "local_columns", lambda t, pull: ["computer_name", "load_date"])
    sizes = {"wireless_network_daily_detail": 3.0, "application_crash_daily_log": 0.5}
    monkeypatch.setattr(WF, "estimate_gb", lambda t, d, p, c=None: {"rows": 1.0, "gb": sizes[t]})
    job = K.Job("wholefleet_E", WF.out_root(), WF.E_FIELDS)
    sess = FakeSession(job, {"E:application_crash_daily_log": [{"computer_name": "p", "load_date": "2026-04-11"}]})
    res = WF.run(sess, free_gb=22.0, tables=["wireless_network_daily_detail", "application_crash_daily_log"])      # room = 22 - 20 = 2 GB
    assert res["pulled"] == ["application_crash_daily_log"] and "does not fit" in res["skipped"]["wireless_network_daily_detail"]


# ---------------------------------------------------------------------------------------------------------------- D2 and D-extension

def test_history_query_options_fixed_names_ranges_and_daily_counts_and_the_session1_query_is_unchanged():
    base = BF.combined_sql("ds", "H", "t", "n", "v", "2026-04-11", "2026-07-26", "2026-W15", "2026-W30", ["2026-04-13"], 100, 100)
    assert "ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) <= 100" in base and "@names" not in base and "'N'" not in base and "load_date BETWEEN '2026-04-11' AND '2026-07-26'" in base
    new = BF.combined_sql("ds", "H", "t", "n", "v", "2026-04-11", "2026-10-27", "", "", ["2026-04-13"], 100, 100, fixed_names=True, daily_counts=True, ranges=[["2026-04-11", "2026-07-27"], ["2026-10-21", "2026-10-27"]])
    assert "UNNEST(@names) AS n WITH OFFSET off" in new and "SELECT 'N', d," in new and "(load_date BETWEEN '2026-04-11' AND '2026-07-27' OR load_date BETWEEN '2026-10-21' AND '2026-10-27')" in new
    assert "QUALIFY" not in new


def test_d2_and_dext_use_the_local_top_names_in_rank_order_write_the_parts_and_skip_what_does_not_fit(vroot, monkeypatch):
    names = vroot / "data" / "incoming" / "fleet_names"
    names.mkdir(parents=True)
    (names / "apps_top_names.json").write_text(json.dumps([{"rank": 2, "name": "B", "n_pcs": 5}, {"rank": 1, "name": "A", "n_pcs": 9}]))
    (names / "drivers_top_names.json").write_text(json.dumps([{"rank": 1, "name": "D1", "n_pcs": 9}]))
    monkeypatch.setattr(BF, "history_estimates", lambda label, w, d, s: {"fixed_gb": 0.5, "per_snapshot_gb": 1.0, "gb": 0.5 + s})
    rows = {"D2:installed_application_daily_detail": [{"tag": "P", "c1": "pc1", "c2": "2026-W16", "c3": "1,2", "c4": ""}, {"tag": "C", "c1": "pc1", "c2": "2026-04-14", "c3": "A", "c4": ""},
                                                       {"tag": "S", "c1": "pc1", "c2": "2026-04-13", "c3": "A", "c4": "1.0"}, {"tag": "N", "c1": "2026-04-14", "c2": "300000", "c3": "9000000", "c4": ""}]}
    job = K.Job("backfill_D2", BF.out_root2(), BF.D_FIELDS)
    sess = FakeSession(job, rows)
    res = BF.run_d2(sess, free_gb=60.0)
    assert res["pulled"] == ["installed_application_daily_detail"]
    name, sql, params = sess.started[0]
    assert name == "D2:installed_application_daily_detail" and params[0].values == ["A", "B"] and "UNNEST(@names)" in sql and "'2026-04-13'" in sql
    d = BF.out_root2() / "installed_application_daily_detail"
    assert {p.name for p in d.glob("*.jsonl.gz")} == {"presence.jsonl.gz", "changes.jsonl.gz", "snapshots.jsonl.gz", "daily_counts.jsonl.gz"}
    assert json.loads(gzip.open(d / "daily_counts.jsonl.gz", "rt").readline()) == {"day": "2026-04-14", "pcs": "300000", "name_rows": "9000000"}
    assert json.loads(gzip.open(d / "presence.jsonl.gz", "rt").readline()) == {"host": "pc1", "week": "2026-W16", "ranks": "1,2"}
    # drivers after 21 Oct: no snapshot, and a table that does not fit is skipped with the reason
    j2 = K.Job("backfill_Dext", BF.out_root2(), BF.D_FIELDS)
    res2 = BF.run_dext(FakeSession(j2, {}), free_gb=20.2)
    assert res2["pulled"] == [] and "does not fit" in res2["skipped"]["device_drivers_daily_detail"]


# ---------------------------------------------------------------------------------------------------------------- F

def test_key_form_joins_id_email_and_domain_login_and_normalise_lowers_and_trims():
    assert U.normalise("  CORP\\Jane.Doe ") == "corp\\jane.doe" and U.normalise("   ") is None and U.normalise(None) is None
    assert U.key_form(" CORP\\Jane.Doe ") == U.key_form("jane.doe@example.com") == U.key_form("jane.doe") == "jane.doe" and U.key_form("@x") is None and U.key_form("") is None
    assert not hasattr(U, "hash_value") and not hasattr(U, "load_salt")


def test_f_query_selects_the_values_and_key_forms_with_no_salt_no_hash_and_the_change_row_filter():
    sql = U.sql_users("ds", "H", "device_daily_detail", "ad_primary_user", "last_logged_in_user")
    low = sql.lower()
    assert "salt" not in low and "sha256" not in low and "to_hex" not in low and "@salt" not in sql
    assert "TO_JSON_STRING([IFNULL(p, ''), IFNULL(NULLIF(TRIM(REGEXP_EXTRACT(p," in sql and "IFNULL(l, '')" in sql and "LOWER(TRIM(ad_primary_user))" in sql and "LOWER(TRIM(last_logged_in_user))" in sql
    assert "LAG(p) OVER w" in sql and "rn = 1 OR" in sql and "load_date >= @from_day AND load_date < @to_next" in sql


def test_f_needs_no_salt_variable_and_the_preflight_no_longer_asks_for_one(vroot, monkeypatch):
    monkeypatch.delenv("ORION_STEP0_SALT", raising=False)
    assert "salt_env" not in K.settings()["users"] and "hash_chars" not in K.settings()["users"]
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    monkeypatch.setattr(K, "servicenow_cfg", lambda: {"HEADERS_ENV": "ORION_SNOW_HEADERS", "HEADERS_SECRET_FILE": ".secrets/none.json"})
    monkeypatch.setattr(K, "bigquery_cfg", lambda: {})
    monkeypatch.setenv("ORION_SNOW_HEADERS", "{}")
    assert not any("job F" in p or "salt" in p.lower() for p in session2.preflight())
    sess = FakeSession(K.Job("users_F", U.out_dir().parent, U.F_FIELDS), {"F:users": []})
    res = U.run(sess, free_gb=100.0)
    assert res["state"] == "done" and [p.name for p in sess.started[0][2]] == ["from_day", "to_next"]


F_USER_ROWS = [("pc1", "2026-02-02", ["corp\\jane.doe", "jane.doe", "bob.smith@example.com", "bob.smith"]),
               ("pc1", "2026-02-10", ["", "", "bob.smith@example.com", "bob.smith"]),
               ("pc2", "2026-02-03", ["doe, john", "doe, john", "", ""])]           # a value may hold a comma


def _f_rows():
    rows = [{"tag": "U", "c1": h, "c2": d, "c3": json.dumps(v)} for h, d, v in F_USER_ROWS]
    rows.append({"tag": "F", "c1": "primary", "c2": "100", "c3": json.dumps({"n_filled": 90, "n_at": 0, "n_backslash": 0, "n_space": 0, "mean_length": 7.5, "n_distinct": 50})})
    return {"F:users": rows}


def test_f_writes_week_files_of_change_rows_with_the_values_as_they_are(vroot):
    job = K.Job("users_F", U.out_dir().parent, U.F_FIELDS)
    sess = FakeSession(job, _f_rows())
    res = U.run(sess, free_gb=100.0)
    assert res["state"] == "done"
    t0 = pd.read_csv(U.out_dir() / "2026-W06.csv.gz", dtype=str, keep_default_na=False)
    assert list(t0.columns) == U.HEADER and len(t0) == 2
    assert t0.loc[0].tolist() == ["pc1", "2026-02-02", "corp\\jane.doe", "jane.doe", "bob.smith@example.com", "bob.smith"]
    assert t0.loc[1].tolist() == ["pc2", "2026-02-03", "doe, john", "doe, john", "", ""]
    t1 = pd.read_csv(U.out_dir() / "2026-W07.csv.gz", dtype=str, keep_default_na=False)
    assert t1.loc[0, "primary"] == "" and t1.loc[0, "last"] == "bob.smith@example.com"
    assert pd.read_csv(U.out_dir() / "_format_profile.csv").loc[0, "n_filled"] == 90


def test_f_writes_no_user_value_into_any_docs_or_reports_file_the_log_the_status_or_the_console(vroot, capsys):
    (vroot / "docs" / "build_log").mkdir(parents=True)
    (vroot / "reports").mkdir()
    sess = FakeSession(K.Job("users_F", U.out_dir().parent, U.F_FIELDS), _f_rows())
    assert U.run(sess, free_gb=100.0)["state"] == "done"
    values = {x.lower() for _, _, v in F_USER_ROWS for x in v if len(x) >= 5} | {"jane.doe", "bob.smith"}
    seen = 0
    for p in [q for q in vroot.rglob("*") if q.is_file() and not (U.out_dir() in q.parents and q.name.endswith(".csv.gz"))]:        # everything the job wrote except the data/raw week files
        data = p.read_bytes()
        if p.suffix == ".gz":
            data = gzip.decompress(data)
        seen += 1
        text = data.decode("utf-8", "ignore").lower()
        for v in values:
            assert v not in text, (p.relative_to(vroot), "holds a user value")
    assert seen >= 2 and not list((vroot / "docs").rglob("*.*")) and not list((vroot / "reports").rglob("*.*"))
    out = capsys.readouterr()
    assert not any(v in (out.out + out.err).lower() for v in values)


def test_f_error_text_stays_free_of_the_query_values(vroot):
    class Boom(FakeSession):
        def dry(self, sql, params, name):
            raise RuntimeError("BadRequest: Syntax error at [3:5]")
    res = U.run(Boom(K.Job("users_F", U.out_dir().parent, U.F_FIELDS), {}), free_gb=100.0)
    assert res["state"] == "failed" and "Syntax error" in json.dumps(res)


def _map():
    rows = [("pcA", "2026-02-01", "alice@x.com", "bob"), ("pcA", "2026-03-01", "carol", "bob"), ("pcB", "2026-02-01", "dave", "alice"), ("pcC", "2026-02-01", "alice@x.com", "")]
    return pd.DataFrame([{"pc_key": p, "day": d, "primary": U.normalise(a) or "", "primary_key": U.key_form(a) or "", "last": U.normalise(b) or "", "last_key": U.key_form(b) or ""} for p, d, a, b in rows])


def test_user_link_check_measures_how_often_the_caller_is_the_primary_or_last_user_of_the_tied_pc(vroot):
    tk = pd.DataFrame([{"pc_key": "pcA", "day": "2026-02-10", "caller": "ALICE", "link": "full name"},          # primary of pcA on that day: alice (key form)
                       {"pc_key": "pcA", "day": "2026-03-10", "caller": "alice", "link": "serial"},              # changed to carol on 1 Mar: no match
                       {"pc_key": "pcB", "day": "2026-02-10", "caller": "alice", "link": "short name"},          # last user of pcB
                       {"pc_key": "pcB", "day": "2026-02-10", "caller": "zed", "link": "text name"},             # rule 4: not used
                       {"pc_key": None, "day": "2026-02-10", "caller": "alice", "link": "none"},                 # unlinked: counted in the per-caller table only
                       {"pc_key": "pcA", "day": "2026-01-01", "caller": "alice", "link": "full name"}])          # before the map starts: out
    out = RU.check(_map(), tk)
    used = out["tickets used"].set_index("what")["tickets"]
    assert used["tied to a PC by rules 1-3 (full name, short name, serial)"] == 3 and used["of those, the PC has a map row on the ticket day"] == 3
    m = out["match rate, all"].iloc[0]
    assert m["tickets with a map row"] == 3 and m["caller = primary user, % (key form)"] == 33.3 and m["caller = last logged-in user, % (key form)"] == 33.3 and m["caller = either, % (key form)"] == 66.7
    assert m["caller = primary user, % (value)"] == 0.0        # 'ALICE' / 'alice' are not 'alice@x.com' as whole values
    by_rule = out["match rate, by link rule"].set_index("rule")
    assert by_rule.loc["full name", "caller = primary user, % (key form)"] == 100.0 and by_rule.loc["serial", "caller = primary user, % (key form)"] == 0.0
    per = out["PCs the caller is the primary user of on the ticket day (all other tickets; counts only, nothing is linked)"].set_index("PCs the caller is the primary user of")["tickets"]
    assert per.get(2, 0) + per.get(1, 0) + per.get(0, 0) == 2          # the rule-4 ticket (zed) and the unlinked one (alice, 2 PCs on 10 Feb: pcA and pcC)
    assert out["format of the two sides"].iloc[0]["side"] == "ticket caller_id"
    assert "alice" not in json.dumps({k: v.astype(str).values.tolist() for k, v in out.items()}).lower().replace("alice@x.com", "")


# ---------------------------------------------------------------------------------------------------------------- the session-2 rebuild tables

def _fake_registry(monkeypatch):
    from ew.detectors.log import l0
    monkeypatch.setattr(l0, "registry_groups", lambda: pd.DataFrame({"pc_key": ["pc_a", "pc_b"], "host": ["a", "b"]}))
    monkeypatch.setattr(l0, "names_to_pc_keys", lambda names, reg: pd.Series([f"pc_{n}" for n in names], index=names))


def test_rebuild_turns_the_e_csv_days_into_week_parquet_files_and_the_history_into_pc_key_tables(vroot, monkeypatch, tmp_path):
    _fake_registry(monkeypatch)
    src, out = tmp_path / "raw2", tmp_path / "tables"
    cols = ["n_rows", "metric_max"]
    for day, rows in {"2026-04-13": [("a", 3, 1.5), ("b", 4, ""), ("zz", 1, 1.0)], "2026-04-14": [("a", 5, 2.5)], "2026-04-20": [("a", 6, 3.5)]}.items():
        d = src / "top_process_metric_daily_detail"
        d.mkdir(parents=True, exist_ok=True)
        with gzip.open(d / f"{day}.csv.gz", "wt") as f:
            f.write("host,day,n_rows,metric_max\n" + "".join(f"{h},{day},{n},{m}\n" for h, n, m in rows))
    made = RO.build_aggregate_tables(lambda *a, **k: None, src=src, out=out)
    assert sorted(made) == ["top_process_metric_daily_detail/2026-W16", "top_process_metric_daily_detail/2026-W17"]
    t = pd.read_parquet(out / "top_process_metric_daily_detail" / "2026-W16.parquet")
    assert list(t.columns) == ["pc_key", "date", "day"] + cols + ["sentinel_day"] and len(t) == 3 and set(t["pc_key"]) == {"pc_a", "pc_b"} and t["metric_max"].isna().sum() == 1
    assert RO.build_aggregate_tables(lambda *a, **k: None, src=src, out=out) == []              # nothing is rebuilt
    hd = src / "installed_application_daily_detail"
    hd.mkdir()
    for part, rows in {"presence": [{"host": "a", "week": "2026-W16", "ranks": "1,2"}], "changes": [{"host": "a", "date": "2026-04-14", "changed_names": "X"}], "daily_counts": [{"day": "2026-04-14", "pcs": "3", "name_rows": "9"}]}.items():
        with gzip.open(hd / f"{part}.jsonl.gz", "wt") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
    assert sorted(RO.convert_history2(lambda *a, **k: None, src=src, out=out)) == ["apps_changes.parquet", "apps_daily_counts.parquet", "apps_presence.parquet"]
    assert pd.read_parquet(out / "apps_presence.parquet")["pc_key"].tolist() == ["pc_a"]
    have = RO.history_have("apps", out)
    assert set(have) == {"2026-W16"} and len(have["2026-W16"]) == 2


def test_coverage_sources_list_the_session2_tables_and_history_and_read_them_through_sql(vroot, monkeypatch, tmp_path):
    import duckdb
    monkeypatch.setattr(RO, "features_dir", lambda: tmp_path / "feat")
    d = tmp_path / "feat" / "backfill_vpn2_tables" / "top_process_metric_daily_detail"
    d.mkdir(parents=True)
    pd.DataFrame({"pc_key": ["a", "b"], "date": [date(2026, 4, 14), date(2026, 4, 15)]}).to_parquet(d / "2026-W16.parquet")
    pd.DataFrame({"pc_key": ["a"], "week": ["2026-W16"]}).to_parquet(tmp_path / "feat" / "backfill_vpn2_tables" / "apps_presence.parquet")
    pd.DataFrame({"pc_key": ["a", "a"], "date": ["2026-04-14", "2026-04-14"]}).to_parquet(tmp_path / "feat" / "backfill_vpn2_tables" / "apps_changes.parquet")
    got = RO.coverage_sources()
    assert set(got) == {"E top_process_metric_daily_detail", "history apps"} and RO.LAST_CHECK_WEEK == "2026-W36"
    con = duckdb.connect()
    con.register("weekdates", RO.week_dates())
    assert sorted(con.execute(f"SELECT DISTINCT pc_key FROM ({got['E top_process_metric_daily_detail']})").df()["pc_key"]) == ["a", "b"]
    h = con.execute(f"SELECT pc_key, date FROM ({got['history apps']}) ORDER BY date").df()
    assert [str(x)[:10] for x in h["date"]] == ["2026-04-14", "2026-04-15"] and set(h["pc_key"]) == {"a"}           # the change day and the Wednesday of W16
    assert saturday_ok(RO.saturday_of_week("2026-W36"))


def saturday_ok(ts):
    return ts.weekday() == 5


# ---------------------------------------------------------------------------------------------------------------- the local coverage

def _raw(tmp, table, pull, week, rows):
    d = tmp / table / week
    d.mkdir(parents=True, exist_ok=True)
    with gzip.open(d / f"{pull}.jsonl.gz", "wt") as f:
        for host, day in rows:
            f.write(json.dumps({"computer_name": f"{host}.corp", "load_date": day}) + "\n")


def test_local_scan_counts_pcs_per_day_week_and_pull_and_a_subset_pull_is_not_whole_fleet(vroot, monkeypatch, tmp_path):
    raw = tmp_path / "raw"
    _raw(raw, "t1", "fleet_uniform", "2026-W31", [(h, d) for h in "abcd" for d in ("2026-07-27", "2026-07-28")])
    _raw(raw, "t1", "option_a", "2026-W31", [("a", "2026-07-27")])
    monkeypatch.setattr(LC, "RAW", raw)
    monkeypatch.setattr(K, "ROOT", tmp_path)
    got = LC.scan(lambda *a: None, tables=["t1"])
    assert got["days"].set_index("day")["pcs"].to_dict() == {"2026-07-27": 4, "2026-07-28": 4} and got["weeks"]["raw_pcs"].tolist() == [4]
    assert set(got["pulls"]["pull"]) == {"fleet_uniform", "option_a"}


def test_missing_days_count_the_d3_aggregates_as_a_local_form_and_event_tables_use_their_own_steady_share():
    weeks = [f"2026-W{w}" for w in (31, 32)]
    weekly = pd.DataFrame([{"table": "t", "week": w, "raw_whole_fleet": False, "store_aggregate_share": 0.99, "reference": "own table"} for w in weeks] +
                          [{"table": "ev", "week": w, "raw_whole_fleet": False, "store_aggregate_share": 0.88, "reference": "fleet table"} for w in weeks])
    days = pd.DataFrame({"table_name": [], "day": [], "pcs": [], "rows": [], "week": []})
    agg = pd.DataFrame([{"agg": "a_t", "day": d, "pcs": 100} for d in ("2026-07-27", "2026-07-28", "2026-08-03")] + [{"agg": "a_t", "day": "2026-08-04", "pcs": 10},
                        {"agg": "a_ev", "day": "2026-07-27", "pcs": 90}])
    LC.STORE_AGG["t"], LC.STORE_AGG["ev"] = ["a_t"], ["a_ev"]
    try:
        miss = LC.missing_days(days, weekly, "t", "2026-07-27", "2026-08-04", agg_days=agg)
        assert miss == ["2026-07-29", "2026-07-30", "2026-07-31", "2026-08-01", "2026-08-02", "2026-08-04"]       # held by the aggregate: 27, 28 Jul and 3 Aug; 4 Aug has 10 of 100 PCs
        assert LC.missing_days(days, weekly, "ev", "2026-07-27", "2026-07-28", agg_days=agg) == ["2026-07-28"]
        assert LC.missing_days(days, weekly, "t", "2026-07-27", "2026-07-28") == ["2026-07-27", "2026-07-28"]      # without aggregates nothing is held
    finally:
        del LC.STORE_AGG["t"], LC.STORE_AGG["ev"]


# ---------------------------------------------------------------------------------------------------------------- dry run, preflight, command

def test_dry_run2_has_every_job_no_connection_and_the_session2_cap(monkeypatch):
    monkeypatch.delenv("ORION_VPN_SESSION", raising=False)
    text = plan2.dry_run(free_gb=29.0)
    for key in ("A tickets", "B2 re-run", "F user-to-PC map", "G driver PCs per day", "E wireless_network_daily_detail", "E top_process_metric_daily_detail", "Dx driver history", "D2 installed-application history"):
        assert key in text
    assert "0 connection attempts" in text and "session cap 6000 GB" in text and "everything fits" in text
    assert "does not fit" in plan2.dry_run(free_gb=22.0)
    assert "ORION_VPN_SESSION" not in os.environ          # dry_run puts the variable back


def test_dry_run2_and_session_env_restore_the_variable_to_its_old_value_also_after_an_error(monkeypatch):
    monkeypatch.setenv("ORION_VPN_SESSION", "keepme")
    plan2.dry_run(free_gb=29.0)
    assert os.environ["ORION_VPN_SESSION"] == "keepme"
    with pytest.raises(RuntimeError):
        with K.session_env("session2"):
            assert K.settings()["log_dir"] == "logs/vpn2" and os.environ["ORION_VPN_SESSION"] == "session2"
            raise RuntimeError("boom")
    assert os.environ["ORION_VPN_SESSION"] == "keepme"
    monkeypatch.delenv("ORION_VPN_SESSION")
    with K.session_env("session2"):
        pass
    assert "ORION_VPN_SESSION" not in os.environ


def test_session2_run_stops_at_the_preflight_and_leaves_the_variable_as_it_found_it(vroot, monkeypatch, capsys):
    monkeypatch.setattr(session2, "preflight", lambda: ["a problem"])
    assert session2.run() == 2 and "ORION_VPN_SESSION" not in os.environ
    assert "STOP" in capsys.readouterr().out


def test_preflight_names_what_is_missing_without_opening_a_credential(vroot, monkeypatch):
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    monkeypatch.setattr(K, "servicenow_cfg", lambda: {"HEADERS_ENV": "ORION_SNOW_HEADERS", "HEADERS_SECRET_FILE": ".secrets/none.json"})
    monkeypatch.setattr(K, "bigquery_cfg", lambda: {})
    monkeypatch.delenv("ORION_SNOW_HEADERS", raising=False)
    problems = session2.preflight()
    assert any("ServiceNow headers" in p for p in problems) and not any("job F" in p for p in problems)
    assert not any("secret" in p.lower() and "{" in p for p in problems)
    monkeypatch.setenv("ORION_SNOW_HEADERS", "{}")
    assert not any("ServiceNow" in p for p in session2.preflight())


def test_session2_has_seven_jobs_in_the_planned_order_and_a_summary_that_reads_an_empty_session(vroot, monkeypatch):
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    assert [j[0] for j in session2.jobs()] == ["A", "B2", "F", "G", "E", "Dx", "D2"]
    text = session2.summary()
    assert "VPN SESSION 2 SUMMARY" in text and "not run" in text and "cap 6000 GB" in text and "rebuild-users" in text


def test_the_g_query_counts_pcs_and_rows_per_day_only_and_writes_a_csv(vroot, monkeypatch):
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    sql = WF.sql_g("ds", "H", "device_drivers_daily_detail")
    assert "GROUP BY day" in sql and "COUNT(DISTINCT H) AS pcs" in sql and "driver_version" not in sql
    sess = FakeSession(K.Job("check_G", WF.out_root(), WF.G_FIELDS), {"G:driver_daily_pcs": [{"day": "2026-06-21", "pcs": 300000, "name_rows": 9000000, "pc_names": 8000000}]})
    assert WF.run_g(sess)["state"] == "done"
    assert pd.read_csv(WF.out_root() / "_checks" / "G_driver_daily_pcs.csv").loc[0, "pcs"] == 300000 and WF.run_g(sess)["state"] == "done" and len(sess.started) == 1


# ---------------------------------------------------------------------------------------------------------------- 10e: pv on any type, status JSON, summary count, E retry plan

@pytest.mark.parametrize("table,column", [("top_process_metric_daily_detail", "metric"), ("application_performance_daily_summary", "metric_value")])
def test_pv_is_called_on_the_column_cast_to_text_so_a_float_or_integer_column_works(table, column):
    sql = WF.sql_aggregate("ds", table, "H")
    assert f"pv(CAST({column} AS STRING))" in sql
    assert f"pv({column})" not in sql                                  # the call that failed in session 2 (FLOAT64 and INT64 against pv(STRING))
    assert "CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64" in sql
    assert "LOWER(TRIM(" not in sql[sql.index("WITH r AS"):].replace("LOWER(TRIM(CAST(", "")          # the text columns are cast too: the source types are not those of INFORMATION_SCHEMA (10b listed metric as STRING)


def test_the_parse_rule_reads_text_and_numbers_alike_and_a_number_comes_out_exactly_equal_to_itself():
    for raw, want in [("12.5", 12.5), ("12", 12.0), (12.5, 12.5), (12, 12.0), (0, 0.0), (0.0, 0.0), ("0.1", 0.1), (0.1, 0.1)]:
        got = WF.parse_rule(raw)
        assert got == want and isinstance(got, float), (raw, got)
    for x in (0.0001234, 3.14159, 99.99, 1e-05, 2.5e-07, 1.5e+20, 123456789.123, 7, 10 ** 12):          # the text a cast gives, read back
        assert WF.parse_rule(str(x)) == WF.parse_rule(x) == float(x)
    # the rules of the project stay as they were
    assert WF.parse_rule("less than 5") == 2.5 and WF.parse_rule("5 - 10") == 7.5 and WF.parse_rule("37 %") == 37.0 and WF.parse_rule("C: 34%") == 34.0
    assert all(WF.parse_rule(x) is None for x in ("", "n/a", "NaN", "none", "[no results]", "no data", "null", "Not available", "error 5", None, float("nan")))


def test_the_sql_function_and_the_python_twin_are_built_from_the_same_patterns():
    sql = WF.pv_function()
    for pat in (WF.NUM_PATTERN, WF.RANGE_PATTERN, WF.RANGE_LEFT, WF.RANGE_RIGHT, WF.SCI_PATTERN):
        assert f"r'{pat}'" in sql
    assert sql.index(WF.SCI_PATTERN) < sql.index(WF.RANGE_PATTERN) and sql.index("less than") < sql.index(WF.SCI_PATTERN)


def test_a_failed_message_with_a_job_id_round_trips_through_the_status_file(vroot):
    msg = "BadRequest: 400 POST https://x/projects/p/jobs: No matching signature\n  Argument types: FLOAT64\n\nLocation: None\nJob ID: abc-123-def"
    K.set_status("wholefleet_E", {"state": "failed", "pulled": ["a"], "failed": {"top_process_metric_daily_detail": msg, "other": "Job ID: abc"}, "n": 3})
    s = json.loads((vroot / "logs" / "vpn1" / "status.json").read_text())["wholefleet_E"]            # json.loads must not raise
    assert s["failed"]["top_process_metric_daily_detail"].endswith("Job ID: <id>") and s["failed"]["other"] == "Job ID: <id>" and s["pulled"] == ["a"] and s["n"] == 3 and "abc-123" not in json.dumps(s)
    K.set_status("check_G", {"state": "done"})                                                           # a second write keeps the first entry
    assert set(json.loads((vroot / "logs" / "vpn1" / "status.json").read_text())) == {"wholefleet_E", "check_G"}


def test_the_summary_counts_a_file_once_even_if_its_partial_day_was_pulled_again(vroot, monkeypatch):
    monkeypatch.setenv("ORION_VPN_SESSION", "session2")
    d = vroot / "data" / "raw" / "snow" / "refresh_vpn1"
    d.mkdir(parents=True)
    pd.DataFrame([{"day": "2026-10-27", "file": "refresh_vpn1/2026-10-27.jsonl.gz", "rows": 100, "size_bytes": 10 ** 6},
                  {"day": "2026-10-28", "file": "refresh_vpn1/2026-10-28.jsonl.gz", "rows": 30, "size_bytes": 10 ** 5},          # the partial day, first pull (superseded)
                  {"day": "2026-10-28", "file": "refresh_vpn1/2026-10-28.jsonl.gz", "rows": 40, "size_bytes": 2 * 10 ** 5}]).to_csv(d / "MANIFEST_tickets.csv", index=False)
    assert K.manifest_totals(d / "MANIFEST_tickets.csv") == {"files": 2, "rows": 140, "gb": 0.001}
    line = next(x for x in session2.summary().splitlines() if x.startswith("tickets"))
    assert line.split()[-4:-2] == ["2", "140"] or line.split()[3:5] == ["2", "140"]        # "not run" is two words in the state column
    assert K.manifest_totals(vroot / "nothing.csv") == {"files": 0, "rows": 0, "gb": 0.0}


def test_the_e_plan_retries_only_the_tables_that_are_not_done_and_asks_only_the_days_without_a_file(vroot, monkeypatch):
    from datetime import date as _d
    from ew.vpn import plan2
    root = WF.out_root()
    root.mkdir(parents=True)
    failed = ["top_process_metric_daily_detail", "application_performance_daily_summary"]
    (root / "_state_wholefleet_E.json").write_text(json.dumps({"tables": {t: {"done": True} for t in WF.ORDER if t not in failed}}))
    f = vroot / "docs" / "build_log" / "VPN2_MISSING_DAYS.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"application_performance_daily_summary": ["2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27"]}))
    (root / "application_performance_daily_summary").mkdir()
    (root / "application_performance_daily_summary" / "2026-10-24.csv.gz").write_bytes(b"")               # a finished day file is not asked again
    assert WF.done_tables() == [t for t in WF.ORDER if t not in failed]
    assert WF.pending_days("application_performance_daily_summary") == ["2026-10-25", "2026-10-26", "2026-10-27"] and len(WF.pending_days("top_process_metric_daily_detail")) == 200
    monkeypatch.setattr(plan2, "e_rows", lambda t, days, cfg: {"days": len(days), "rows": 1.0, "gb": 0.1, "scan_upper": 1.0, "scan_pruned": 1.0, "lo_h": 0.1, "hi_h": 0.2, "mode": WF.SPECS[t]["mode"]})
    with K.session_env("session2"):
        rows = plan2.plan_rows(K.settings(), 100.0, _d(2026, 10, 30), only="E")
    retry = [r for r in rows if "RETRY" in r["job"]]
    assert [r["table"] for r in retry] == ["top_process_metric_daily_detail", "application_performance_daily_summary"]
    assert "aggregate, 200 days" in retry[0]["job"] and "aggregate, 3 days" in retry[1]["job"]
    assert len([r for r in rows if r.get("skipped")]) == 13 and len(rows) == 15
