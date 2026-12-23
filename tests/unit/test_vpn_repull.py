"""Step 10h: the top-process re-pull. The parse rule with the -99999 sentinel against the project's rule, and the reset of one job E table. Made-up data, no network."""

from __future__ import annotations

import csv
import json
import os
import re

import pytest
import yaml

from ew.vpn import core as K
from ew.vpn import wholefleet as WF

OLD_SENTINELS = ["", "[no results]", "n/a", "nan", "no data", "none", "null"]            # configs/data.yaml _MISSING


@pytest.fixture(autouse=True)
def restore_session_env():
    old = os.environ.get("ORION_VPN_SESSION")
    yield
    if old is None:
        os.environ.pop("ORION_VPN_SESSION", None)
    else:
        os.environ["ORION_VPN_SESSION"] = old


def _project_parse_value(raw, cfg):
    """The October rule (orion_ew.data.ingest.parse_value) with the patterns and the missing list of configs/data.yaml, written out independently of wholefleet.parse_rule."""
    num, rng = re.compile(cfg["_NUM"]["pattern"]), re.compile(cfg["_RANGE"]["pattern"])
    missing = {str(x).lower() for x in cfg["_MISSING"]}
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw == raw else None
    s = str(raw).strip()
    low = s.lower()
    if low in missing or low.startswith("not available") or "error" in low:
        return None
    if low.startswith("less than"):
        m = num.search(s)
        return float(m.group()) / 2 if m else None
    m = rng.match(s)
    if m:
        return (float(m.group(1)) + float(m.group(2))) / 2
    m = num.search(s)
    return float(m.group()) if m else None


def test_data_yaml_lists_no_negative_sentinel_so_the_source_one_is_the_only_addition():
    cfg = yaml.safe_load((K.ROOT / "configs" / "data.yaml").read_text())
    ing = next(v for v in _walk(cfg) if isinstance(v, dict) and "_MISSING" in v)
    assert [str(x) for x in ing["_MISSING"]] == OLD_SENTINELS and not any(str(x).startswith("-") for x in ing["_MISSING"])
    assert WF.MISSING_SENTINELS == OLD_SENTINELS + ["-99999", "-99999.0"]


def _walk(d):
    if isinstance(d, dict):
        yield d
        for v in d.values():
            yield from _walk(v)


def test_the_parse_rule_equals_the_project_rule_on_numbers_and_text_except_for_the_sentinel():
    cfg = next(v for v in _walk(yaml.safe_load((K.ROOT / "configs" / "data.yaml").read_text())) if "_MISSING" in v)
    numbers = [0, 0.0, 1, 12, 12.5, 0.1, 99.99, 100, 99999, 99999.0, 123456789.123, 1e-05, 2.5e-07, 1.5e+20, 10 ** 12, 42890907.0]
    texts = ["12.5", "12", "  7 ", "less than 5", "Less than 0.5", "5 - 10", "3-4", "10-20 %", "37 %", "C: 34%", "157 GB", "n/a", "NaN", "none", "[No Results]", "Not available", "error 5", "", "abc", "1-4"]
    for x in numbers + texts:
        assert WF.parse_rule(x) == _project_parse_value(x, cfg), repr(x)
    assert WF.parse_rule(99999.0) == 99999.0 and WF.parse_rule("99999") == 99999.0 and WF.parse_rule("-99999") is None and WF.parse_rule("-99999.0") is None and WF.parse_rule(-99999.0) is None
    for x in numbers:                                                  # the text a cast gives, read back, is the number itself
        assert WF.parse_rule(str(x)) == float(x)


def test_the_sql_function_differs_from_the_one_of_session_2_only_by_the_two_sentinels_and_the_scientific_branch():
    new = WF.pv_function()
    older = WF.pv_function(sentinels=OLD_SENTINELS)
    assert new.replace("'-99999', '-99999.0', ", "") == older
    assert "'-99999'" in new and "'-99999.0'" in new and "'-99999'" not in older
    sci = f"    WHEN REGEXP_CONTAINS(TRIM(v, ' \\t\\r\\n'), r'{WF.SCI_PATTERN}') THEN SAFE_CAST(TRIM(v, ' \\t\\r\\n') AS FLOAT64)\n"
    assert sci in new                                                  # the one branch added in step 10e


def test_the_top_process_query_casts_the_column_and_carries_the_sentinel_function():
    sql = WF.sql_aggregate("ds", "top_process_metric_daily_detail", "H")
    assert "pv(CAST(metric AS STRING))" in sql and "IN ('', '-99999', '-99999.0'," in sql
    assert WF.SPECS["top_process_metric_daily_detail"]["range"] == "all" and len(WF.missing_days("top_process_metric_daily_detail")) == 200


def _fake_root(tmp):
    root = tmp / "backfill_vpn2"
    for t, ext in (("top_process_metric_daily_detail", "csv.gz"), ("wireless_network_daily_detail", "jsonl.gz")):
        d = root / t
        d.mkdir(parents=True)
        for day in ("2026-04-11", "2026-04-12"):
            (d / f"{day}.{ext}").write_bytes(b"x" + t.encode())
    (root / "top_process_metric_daily_detail" / "top_names_run1.json").write_text("{}")
    state = {"jobs": {"E:top_process_metric_daily_detail": {"job_id": "old", "billed_bytes_recorded": 1}, "E:wireless_network_daily_detail": {"job_id": "w"}},
             "tables": {"top_process_metric_daily_detail": {"done": True, "rows": 5}, "wireless_network_daily_detail": {"done": True, "rows": 7}}}
    (root / "_state_wholefleet_E.json").write_text(json.dumps(state, indent=1))
    with open(root / "MANIFEST_wholefleet_E.csv", "w", newline="") as f:
        w = csv.DictWriter(f, WF.E_FIELDS)
        w.writeheader()
        for t in ("top_process_metric_daily_detail", "wireless_network_daily_detail"):
            for day in ("2026-04-11", "2026-04-12"):
                w.writerow({"table": t, "day": day, "file": f"{t}/{day}.x", "rows": 3})
    return root, state


def test_reset_moves_one_tables_files_keeps_copies_and_changes_only_that_tables_entries(tmp_path):
    root, state = _fake_root(tmp_path)
    man_before = (root / "MANIFEST_wholefleet_E.csv").read_text()
    wl_files = sorted(p.name for p in (root / "wireless_network_daily_detail").iterdir())
    res = WF.reset_table("top_process_metric_daily_detail", "top_process_20261028", root)
    dest = root / "_superseded" / "top_process_20261028"
    assert res["files_moved"] == 3 and res["manifest_rows_removed"] == 2 and res["manifest_rows_kept"] == 2
    assert sorted(p.name for p in dest.iterdir()) == ["2026-04-11.csv.gz", "2026-04-12.csv.gz", "MANIFEST_wholefleet_E.csv.before", "_state_wholefleet_E.json.before", "top_names_run1.json"]
    assert not any((root / "top_process_metric_daily_detail").iterdir())
    assert (dest / "MANIFEST_wholefleet_E.csv.before").read_text() == man_before and json.loads((dest / "_state_wholefleet_E.json.before").read_text()) == state
    new = json.loads((root / "_state_wholefleet_E.json").read_text())
    assert new == {"jobs": {"E:wireless_network_daily_detail": {"job_id": "w"}}, "tables": {"wireless_network_daily_detail": {"done": True, "rows": 7}}}
    rows = list(csv.DictReader(open(root / "MANIFEST_wholefleet_E.csv")))
    assert {r["table"] for r in rows} == {"wireless_network_daily_detail"} and [r["day"] for r in rows] == ["2026-04-11", "2026-04-12"]
    assert sorted(p.name for p in (root / "wireless_network_daily_detail").iterdir()) == wl_files            # the other table's files are where they were
    with pytest.raises(SystemExit):
        WF.reset_table("top_process_metric_daily_detail", "top_process_20261028", root)                 # never over an existing folder


def test_after_the_reset_job_e_would_ask_for_that_table_alone_with_all_its_days(tmp_path, monkeypatch):
    from ew.vpn import plan2
    root, state = _fake_root(tmp_path)
    state["tables"] = {t: {"done": True} for t in WF.ORDER}
    state["jobs"] = {f"E:{t}": {"job_id": "x"} for t in WF.ORDER}
    (root / "_state_wholefleet_E.json").write_text(json.dumps(state))
    monkeypatch.setattr(WF, "out_root", lambda: root)
    monkeypatch.setattr(plan2, "e_rows", lambda t, days, cfg: {"days": len(days), "rows": 1.0, "gb": 0.1, "scan_upper": 1.0, "scan_pruned": 1.0, "lo_h": 0.1, "hi_h": 0.2, "mode": WF.SPECS[t]["mode"]})
    WF.reset_table("top_process_metric_daily_detail", "top_process_20261028", root)
    assert WF.done_tables(root) == [t for t in WF.ORDER if t != "top_process_metric_daily_detail"] and len(WF.pending_days("top_process_metric_daily_detail", root)) == 200
    with K.session_env("session2"):
        from datetime import date
        rows = plan2.plan_rows(K.settings(), 100.0, date(2026, 10, 30), only="E")
    retry = [r for r in rows if "RETRY" in r["job"]]
    assert [r["table"] for r in retry] == ["top_process_metric_daily_detail"] and "aggregate, 200 days" in retry[0]["job"] and len([r for r in rows if r.get("skipped")]) == len(WF.ORDER) - 1
