"""Step 10g: the per-PC-day tables of jobs E, the data notes and the day flags, on made-up data. No network, no real store."""

from __future__ import annotations

import gzip
import json

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ew.vpn import core as K
from ew.vpn import rebuild_tables as RT
from ew.vpn import wholefleet as WF


@pytest.fixture(autouse=True)
def restore_session_env():
    import os
    old = os.environ.get("ORION_VPN_SESSION")
    yield
    if old is None:
        os.environ.pop("ORION_VPN_SESSION", None)
    else:
        os.environ["ORION_VPN_SESSION"] = old


def _jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _fake_registry(monkeypatch):
    from ew.detectors.log import l0
    monkeypatch.setattr(l0, "registry_groups", lambda: pd.DataFrame({"pc_key": ["pc_a", "pc_b"], "host": ["a", "b"]}))
    monkeypatch.setattr(l0, "names_to_pc_keys", lambda names, reg: pd.Series([f"pc_{n.split('.')[0]}" for n in names], index=names))


def test_the_number_rule_reads_the_sentinel_as_missing_and_the_buckets_as_before():
    con = duckdb.connect()
    vals = ["-99999", "-99999.0", "4", "1-4", "less than 5", "[no results]", "", "12.5"]
    got = [con.execute(f"SELECT {RT.numx('v')} FROM (SELECT ? AS v)", [v]).fetchone()[0] for v in vals]
    assert got == [None, None, 4.0, 2.5, 2.5, None, None, 12.5]


def test_the_sql_function_and_its_twin_treat_the_source_sentinel_as_missing():
    assert WF.parse_rule("-99999") is None and WF.parse_rule("-99999.0") is None and WF.parse_rule(-99999.0) is None and WF.parse_rule(99999.0) == 99999.0
    assert "'-99999'" in WF.pv_function() and "'-99999.0'" in WF.pv_function()


def test_raw_tables_join_the_pulled_days_and_the_local_week_into_one_definition_and_drop_the_known_partial_day(tmp_path, monkeypatch):
    _fake_registry(monkeypatch)
    e, loc, out = tmp_path / "e", tmp_path / "local", tmp_path / "out"
    # wireless: two pulled days of W17 (one sentinel row), the local file of W31
    _jsonl(e / "wireless_network_daily_detail" / "2026-04-22.jsonl.gz", [{"computer_name": "a.corp", "load_date": "2026-04-22", "ssid": "x", "signal_strength": "4"},
                                                                         {"computer_name": "a.corp", "load_date": "2026-04-22", "ssid": "y", "signal_strength": "-99999"},
                                                                         {"computer_name": "b.corp", "load_date": "2026-04-22", "ssid": "x", "signal_strength": "-99999"}])
    _jsonl(loc / "wireless_network_daily_detail" / "2026-W31" / "fleet_uniform.jsonl.gz", [{"computer_name": "a.corp", "load_date": "2026-07-27", "ssid": "x", "signal_strength": "2"},
                                                                                          {"computer_name": "b.corp", "load_date": "2026-07-27", "ssid": "x", "signal_strength": ""}])
    # perf events: 7 Jun is a partial day at the source
    pe = "device_performance_event_daily_summary"
    for d in ("2026-06-06", "2026-06-07"):
        _jsonl(e / pe / f"{d}.jsonl.gz", [{"computer_name": "a.corp", "load_date": d, "event_category": "netlat", "event_match_count": "5-9"}])
    # a system-events day (host / day layout) and the local fleet_agg week
    _jsonl(e / "system_events_daily_log" / "2026-10-26.jsonl.gz", [{"host": "a", "day": "2026-10-26", "log_name": "System", "level": "Error", "event_id": "41", "n": 3},
                                                                   {"host": "a", "day": "2026-10-26", "log_name": "Microsoft-Windows-Storage-ClassPnP/Operational", "level": "Error", "event_id": "502", "n": 1}])
    done = RT.build_raw_tables(lambda *a: None, e_root=e, local_root=loc, out=out)
    assert done["wireless_daily"] == ["2026-W17", "2026-W31"] and done["perf_event_daily"] == ["2026-W23"] and done["system_events_daily"] == ["2026-W44"]
    w = pd.read_parquet(out / "wireless_daily" / "2026-W17.parquet").set_index("pc_key")
    assert w.loc["pc_a", "wl_rows"] == 2 and w.loc["pc_a", "wl_signal_max"] == 4.0 and w.loc["pc_a", "wl_signal_n"] == 1 and pd.isna(w.loc["pc_b", "wl_signal_max"]) and w.loc["pc_a", "wl_ssids"] == 2
    w31 = pd.read_parquet(out / "wireless_daily" / "2026-W31.parquet").set_index("pc_key")
    assert w31.loc["pc_a", "wl_signal_max"] == 2.0 and pd.isna(w31.loc["pc_b", "wl_signal_max"])          # the local empty text is missing as the sentinel is
    p = pd.read_parquet(out / "perf_event_daily" / "2026-W23.parquet")
    assert [str(x.date()) for x in p["date"]] == ["2026-06-06"] and p["pe_netlat"].iloc[0] == 7.0                    # 7 Jun left out, 5-9 = 7
    s = pd.read_parquet(out / "system_events_daily" / "2026-W44.parquet").iloc[0]
    assert s["se_events"] == 4 and s["se_error"] == 4 and s["se_system"] == 3 and s["se_storage"] == 1 and s["se_event_ids"] == 2
    assert RT.build_raw_tables(lambda *a: None, e_root=e, local_root=loc, out=out) == {k: [] for k in RT.SPECS}          # a second run builds nothing


def test_top_process_sentinel_days_lose_their_values_and_keep_their_counts():
    df = pd.DataFrame({"n_rows": [3, 4], "n_processes": [3, 4], "metric_max": [99999.0, 12.5], "metric_mean": [40000.0, 6.0], "metric_sum": [120000.0, 24.0], "metric_top1": [10.0, 12.5]})
    r = RT.repair_top_process(df)
    assert list(r["sentinel_day"]) == [1, 0] and r.loc[0, ["metric_max", "metric_mean", "metric_sum", "metric_top1"]].isna().all() and r.loc[0, "n_rows"] == 3 and r.loc[1, "metric_max"] == 12.5


def test_the_tail_rank_columns_are_kept_only_when_the_names_and_their_order_are_the_d3_ones(tmp_path):
    assert RT.slug("Microsoft Defender!") == "microsoft_defender"
    same = RT.rank_columns_usable("application_performance_daily_summary", ["Microsoft Defender", "Trellix"], ["microsoft_defender", "trellix", "onedrive"])
    other_order = RT.rank_columns_usable("application_performance_daily_summary", ["Trellix", "Microsoft Defender"], ["microsoft_defender", "trellix"])
    assert same["rank_columns_kept"] and same["in_both"] == 2 and not other_order["rank_columns_kept"] and other_order["in_both"] == 2
    d = tmp_path / "d3_app_perf_by_app__app_perf_by_app_daily"
    d.mkdir()
    pq.write_table(pa.table({"pc_key": ["a"], "app_trellix_crash": [1.0], "app_trellix_cpu": [1.0], "app_edge_crash": [0.0]}), d / "2026-W43.parquet")
    assert RT.d3_names("application_performance_daily_summary", tmp_path) == ["trellix", "edge"]
    t = tmp_path / "x"
    t.mkdir()
    (t / "top_names_run1.json").write_text(json.dumps({"days": ["2026-10-24", "2026-10-27"], "names": [{"rank": 2, "item": "b", "total": 1}, {"rank": 1, "item": "a", "total": 2}]}))
    assert RT.top_names_of(t) == ["a", "b"]


def test_a_day_far_from_the_same_weekday_of_the_weeks_around_it_is_flagged():
    days = pd.date_range("2026-05-04", periods=42)              # six weeks from a Monday
    pcs = [330000] * 42
    pcs[days.get_loc(pd.Timestamp("2026-06-07"))] = 95168          # a partial Sunday
    pcs[days.get_loc(pd.Timestamp("2026-05-20"))] = 300000          # 9% under: not flagged
    s = pd.DataFrame({"table": "t", "day": [str(d.date()) for d in days], "pcs": pcs})
    f = RT.day_flags(s)
    assert list(f["day"]) == ["2026-06-07"] and f.loc[0, "weekday"] == "Sun" and f.loc[0, "neighbours_median"] == 330000 and f.loc[0, "deviation_pct"] == -71.2
    assert RT.day_flags(s.iloc[:10]).empty                      # fewer than two neighbours: nothing to compare with


def test_the_aggregate_builder_applies_the_repair_and_drops_the_rank_columns_of_the_tail(tmp_path, monkeypatch):
    from ew.vpn import rebuild_orion as RO
    _fake_registry(monkeypatch)
    src, out = tmp_path / "raw2", tmp_path / "tables"
    tp = src / "top_process_metric_daily_detail"
    tp.mkdir(parents=True)
    cols = "n_rows,n_processes,n_categories," + ",".join(RT.TOP_VALUE_COLUMNS)
    for d, bad in (("2026-04-13", True), ("2026-04-14", False)):
        row = ",".join(["3", "3", "1"] + ["99999" if (bad and c == "metric_max") else "5" for c in RT.TOP_VALUE_COLUMNS])
        with gzip.open(tp / f"{d}.csv.gz", "wt") as f:
            f.write(f"host,day,{cols}\n" + f"a,{d},{row}\n")
    ap = src / "application_performance_daily_summary"
    ap.mkdir()
    with gzip.open(ap / "2026-10-26.csv.gz", "wt") as f:
        f.write("host,day,n_rows,n_apps,crashes_sum,crashes_top1,crashes_top2\na,2026-10-26,10,4,3,2,1\n")
    (ap / "top_names_r.json").write_text(json.dumps({"days": [], "names": [{"rank": 1, "item": "zzz", "total": 1}]}))
    notes = []
    RO.build_aggregate_tables(lambda *a: None, src=src, out=out, notes=notes, d3_dir=tmp_path / "none")
    t = pd.read_parquet(out / "top_process_metric_daily_detail" / "2026-W16.parquet").sort_values("date")
    assert list(t["sentinel_day"]) == [1, 0] and pd.isna(t["metric_max"].iloc[0]) and t["n_rows"].iloc[0] == 3 and t["metric_max"].iloc[1] == 99999.0 * 0 + 5
    a = pd.read_parquet(out / "application_performance_daily_summary" / "2026-W44.parquet")
    assert list(a.columns) == ["pc_key", "date", "day", "n_rows", "n_apps", "crashes_sum"] and notes[0]["rank_columns_kept"] is False


def test_the_ticket_store_comes_from_the_config_key_and_a_redirected_data_root_keeps_the_default(monkeypatch):
    from ew.core import paths
    monkeypatch.delenv("EW_DATA_ROOT", raising=False)
    monkeypatch.delenv("EW_ROOT", raising=False)
    assert paths.get_ticket_store().name == "tickets_refresh_vpn1"            # configs/project.yaml paths.ticket_store (28 Oct 2026); the 25 Oct version `tickets` stays on disk
    monkeypatch.setenv("EW_DATA_ROOT", "/nowhere")
    assert str(paths.get_ticket_store()) == "/nowhere/store/tickets"


def test_the_user_link_check_accepts_the_pandas_string_type_of_the_ticket_store():
    from ew.vpn import rebuild_users as RU
    from ew.vpn import users as U
    m = pd.DataFrame([{"pc_key": "pcA", "day": "2026-02-01", "primary": "alice", "primary_key": "alice", "last": "bob", "last_key": "bob"}])
    tk = pd.DataFrame({"pc_key": pd.array(["pcA", None], dtype="string"), "day": ["2026-02-10", "2026-02-10"], "caller": ["bob", "bob"], "link": ["serial", "none"]})
    out = RU.check(m, tk, window=("2026-02-01", "2026-12-31"))
    assert out["match rate, all"].iloc[0]["caller = last logged-in user, % (key form)"] == 100.0 and U.key_form("bob") == "bob"


def test_a_redirected_data_root_uses_the_configured_ticket_store_only_where_that_folder_exists(tmp_path, monkeypatch):
    from ew.core import paths
    monkeypatch.delenv("EW_ROOT", raising=False)
    monkeypatch.setenv("EW_DATA_ROOT", str(tmp_path))
    (tmp_path / "store" / "tickets").mkdir(parents=True)
    assert paths.get_ticket_store() == tmp_path / "store" / "tickets"                         # a fabricated test store is called `tickets`
    (tmp_path / "store" / "tickets_refresh_vpn1").mkdir()
    assert paths.get_ticket_store() == tmp_path / "store" / "tickets_refresh_vpn1"            # a linked copy of the real store has the configured one
