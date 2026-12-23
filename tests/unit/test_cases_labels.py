"""Unit tests: label rules on hand-made tickets (v4 issue types, v5 device-health, physical damage, store devices)."""

import pandas as pd

from ew.cases import labels


def _t(title, desc="", close_notes="", close_code="", work_notes="", category="", subcategory=""):
    return pd.DataFrame([{"number": "INC1", "short_description": title, "description": desc, "category": category,
                          "subcategory": subcategory, "close_notes": close_notes, "close_code": close_code,
                          "work_notes": work_notes}])


def v4(**kw):
    r = labels.label_incidents(_t(**kw))
    return r.iloc[0]["issue_type"], bool(r.iloc[0]["is_hardware"]), r.iloc[0]["resolution"]


def v5(**kw):
    t = labels.label_incidents(_t(**kw))
    t = t.rename(columns={"is_hardware": "is_device_health"})
    r = labels.label_v5(t).iloc[0]
    return r["issue_type_v5"], bool(r["is_device_health_v5"]), r["rule_v5"]


def test_v4_issue_types():
    assert v4(title="C: drive is full, low disk space")[:2] == ("Disk / Storage", True)
    assert v4(title="laptop is very slow and has high cpu")[:2] == ("Performance / Slowness", True)
    assert v4(title="blue screen BSOD on startup")[:2] == ("Crash / Freeze", True)
    assert v4(title="laptop won't boot, battery dead")[:2] == ("Boot / Power", True)
    assert v4(title="cannot reset password")[:2] == ("Access / Account", False)
    assert v4(title="outlook email not syncing")[:2] == ("Software / Application", False)


def test_v4_power_bi_is_not_a_power_problem():
    assert v4(title="Power BI report fails to refresh")[1] is False


def test_v4_peripherals_are_never_device_health():
    assert v4(title="printer jam on the label printer")[:2] == ("Peripheral / Accessory", False)


def test_v4_resolution_classes():
    assert v4(title="slow pc", close_notes="Resolution notes: replaced the hard drive")[2] == "Hardware replaced / repaired"
    assert v4(title="slow pc", close_notes="Resolution notes: reimaged the machine")[2] == "Reimage / rebuild"
    assert v4(title="slow pc", close_notes="Resolution notes: reset password for the user")[2] == "Access / account fix"


def test_v5_physical_damage_is_flagged_and_not_device_health():
    assert v5(title="laptop screen cracked after being dropped")[1:] == (False, "physical damage")
    assert v5(title="liquid spill on the laptop, now slow")[1:] == (False, "physical damage")


def test_v5_damage_to_a_peripheral_is_not_pc_damage():
    assert v5(title="liquid spill on keyboard")[1:] == (False, "")


def test_v5_store_devices_are_not_the_pc():
    assert v5(title="self checkout sco crashes and freezes")[1:] == (False, "not the PC: store device")


def test_v5_keeps_v4_device_health_for_ordinary_tickets():
    assert v5(title="laptop crashes and freezes every day")[:2] == ("Crash / Freeze", True)


def test_v5_non_device_health_stays_non_device_health():
    assert v5(title="cannot reset password")[1] is False


def test_fix_section_takes_the_part_after_the_marker():
    assert labels.fix_section("User reported slowness. Resolution notes: replaced the SSD") == "replaced the SSD"
    assert labels.fix_section("") == ""


def test_hardware_work_in_close_notes_is_found_unless_advice():
    assert labels.hardware_work("replaced the hard drive on the laptop")[0] == "hardware replaced / repaired"
    assert labels.hardware_work("please replace the hard drive") is None
    assert labels.hardware_work("replaced the toner in the printer") is None       # not the PC


def test_label_version_long_table_has_both_versions():
    t = labels.label_incidents(_t(title="blue screen"))
    t = t.rename(columns={"is_hardware": "is_device_health"})
    lt = labels.long_table(t, labels.label_v5(t))
    assert sorted(lt["label_version"]) == ["v4", "v5"]
