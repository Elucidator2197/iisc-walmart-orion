"""Tests of the store builders on a tiny raw fixture (the real 25 Oct stores are never rebuilt)."""

import json

import pandas as pd
import pytest

from ew.core.privacy import key
from ew.data import build_store as BS
from ew.data import build_tickets as BT
from tests.fixtures.raw import make_raw


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    root = tmp_path_factory.mktemp("raw")
    make_raw(root)
    return root


@pytest.fixture(scope="module")
def fleet(raw, tmp_path_factory):
    out = tmp_path_factory.mktemp("fleet")
    rec = BS.build_fleet_store(raw, out, "2026-W30", "2026-W32", "2026-W31", kept_chassis=["Notebook"],
                               retired=pd.DataFrame({"host": ["oldpc0006"], "chassis_type": ["Desktop"]}),
                               all_retired=pd.DataFrame(columns=["host", "operating_system", "chassis_type", "is_virtual"]),
                               log=lambda *a: None)
    return out, rec


def test_weeks_between_and_iso_week():
    assert BS.weeks_between("2025-W51", "2026-W02") == ["2025-W51", "2025-W52", "2026-W01", "2026-W02"]
    assert BS.iso_week_of("2026-07-27") == "2026-W31"


def test_value_macro_rules(raw, tmp_path):
    con = BS.connect(tmp_path / "t")
    BS.register_value_macro(con)
    q = "SELECT pv('less than 5'), pv('10-20'), pv('n/a'), pv('72.5 %'), pv('some error'), pv(NULL), pv('Not Available now')"
    assert con.execute(q).fetchone() == (2.5, 15.0, None, 72.5, None, None, None)


def test_uniform_week_has_the_15_readings_and_event_totals(fleet):
    out, rec = fleet
    t = pd.read_parquet(out / "telemetry" / "2026-W31.parquet")
    assert list(t.columns) == ["pc_key", "host", "date"] + BS.METRICS + ["pulls"]
    assert len(t) == 8 and t["pc_key"].nunique() == 5       # 3 PCs x 2 days + the Mac and the VM (device rows only)
    a = t[t["pc_key"] == key("fixa0001.corp.example", "pc")]
    assert (a["cpu_util"] == 2.5).all()                       # 'less than 5' -> 2.5
    assert (a["event_total"] == 6).all() and (a["event_netlat"] == 4).all() and (a["event_mem"] == 2).all()
    assert (a["crash_count"] == 3).all() and a["cpu_kernel"].isna().all()
    assert rec["telemetry"]["2026-W31"]["rows"] == 8


def test_core_week_files_rows_by_their_own_day_and_merges_pc_days_by_max(fleet):
    out, _ = fleet
    w30 = pd.read_parquet(out / "telemetry" / "2026-W30.parquet")
    assert w30["date"].dt.isocalendar().week.eq(30).all()      # the 27 Jul row of the W30 folder is not here
    k = key("fixa0001.corp.example", "pc")                     # unified to the registry PC with the same short host
    row = w30[(w30["pc_key"] == k) & (w30["date"] == "2026-07-20")]
    assert len(row) == 1 and row["cpu_util"].iloc[0] == 30    # two pulls, same PC-day: the maximum
    assert set(w30["pulls"].iloc[0].split("+")) <= {"pull_a", "pull_b"}


def test_unify_gives_short_names_the_key_of_the_registry_pc(fleet):
    out, _ = fleet
    base = pd.read_parquet(out / "pcs_base.parquet")
    nk = pd.DataFrame({"n": ["fixa0001", "fixa0001.other.example", "unknown0099"]})
    nk["k"] = [key(n, "pc") for n in nk["n"]]
    u = BS.unify(nk, base)
    reg_key = key("fixa0001.corp.example", "pc")
    assert list(u["k"][:2]) == [reg_key, reg_key] and bool(u["unified"][0])
    assert u["k"][2] == key("unknown0099", "pc")


def test_registry_flags_population_and_exclusions(fleet):
    out, rec = fleet
    reg = pd.read_parquet(out / "pcs.parquet")
    by = dict(zip(reg["host"], reg["exclusion"]))
    assert by["fixa0001"] == "in" and by["macd0004"] == "Mac" and by["vme0005"] == "virtual machine"
    assert by["oldpc0006"] == "retired" and bool(reg.set_index("host").loc["oldpc0006", "in_population"])
    assert rec["pcs"] == len(reg) and sum(rec["by_exclusion"].values()) == len(reg)
    hist = pd.read_parquet(out / "profile_history.parquet")
    assert {"host", "day", "model", "manufacturer", "chassis_type", "operating_system"} <= set(hist.columns)


def test_real_store_rebuild_needs_the_flag():
    with pytest.raises(RuntimeError, match="refusing to rebuild"):
        BS.rebuild_real_stores()
    with pytest.raises(RuntimeError, match="refusing to rebuild"):
        BT.rebuild_real_tickets()


@pytest.fixture(scope="module")
def tickets(raw, fleet, tmp_path_factory):
    out = tmp_path_factory.mktemp("tickets")
    reg = pd.read_parquet(fleet[0] / "pcs.parquet")
    rec = BT.build_ticket_store(raw / "snow", out, reg, refresh_from="2026-07-15", log=lambda *a: None)
    return out, rec


def test_one_copy_per_ticket_and_rank_rule(tickets):
    out, _ = tickets
    t = pd.concat([pd.read_parquet(f) for f in sorted(out.glob("2026-W*.parquet"))])
    assert t["number"].is_unique
    inc1 = t[t["number"] == "INC1"].iloc[0]
    assert "OLD COPY" not in inc1["short_description"]                # weekly pull (rank 1) beats the gap-day copy (rank 0)
    inc2 = t[t["number"] == "INC2"].iloc[0]
    assert "re-pulled" in inc2["short_description"]                   # whole-day re-pull (rank 3) beats the weekly pull


def test_refresh_file_counts_only_from_the_refresh_day(tickets):
    out, _ = tickets
    nums = set(pd.concat([pd.read_parquet(f, columns=["number"]) for f in out.glob("2026-W*.parquet")])["number"])
    assert "INC4" not in nums and "INC5" in nums                      # INC4 opened before the refresh day


def test_ticket_is_filed_under_the_iso_week_of_its_opened_day(tickets):
    out, _ = tickets
    w32 = pd.read_parquet(out / "2026-W32.parquet")
    assert set(w32["number"]) == {"INC3", "INC5"} or "INC3" in set(w32["number"])      # INC3 sat in the W31 folder, opened 3 Aug
    w31 = pd.read_parquet(out / "2026-W31.parquet")
    assert "INC3" not in set(w31["number"])


def test_links_labels_and_files(tickets):
    out, rec = tickets
    lk = pd.read_parquet(out / "ticket_links.parquet").set_index("number")
    assert lk.loc["INC1", "link_fleet"] == "short name"           # CI 'fixa0001' vs the registry key of its full name
    assert lk.loc["INC3", "link_fleet"] == "full name" and lk.loc["INC2", "link_fleet"] == "serial"
    lab = pd.read_parquet(out / "labels" / "2026-W31.parquet")
    assert set(lab["label_version"]) == {"v4", "v5"}
    v5 = lab[lab["label_version"] == "v5"].set_index("number")
    assert bool(v5.loc["INC1", "is_device_health"]) is True and bool(v5.loc["INC2", "is_device_health"]) is False
    t = pd.read_parquet(out / "2026-W31.parquet")
    assert {"opened_at_ts", "pc_key_v5", "link_v5", "issue_type", "is_device_health"} <= set(t.columns)
    assert json.loads((out / "_build.json").read_text())["links"] == rec["links"]
