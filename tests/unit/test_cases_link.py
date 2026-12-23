"""Unit tests: each of the four link rules, ambiguity and junk serials (PLAN 2.3)."""

import pandas as pd

from ew.cases import link
from ew.core.privacy import key


def _registry():
    rows = [
        {"pc_key": key("alpha0001.corp.example", "pc"), "host": "alpha0001", "ambiguous": False, "serials": ["sn-a1"]},
        {"pc_key": key("beta0002", "pc"), "host": "beta0002", "ambiguous": False, "serials": ["sn-b2"]},
        {"pc_key": key("gamma0003", "pc"), "host": "gamma0003", "ambiguous": False, "serials": ["shared-serial"]},
        {"pc_key": key("delta0004", "pc"), "host": "delta0004", "ambiguous": False, "serials": ["shared-serial"]},
        {"pc_key": key("twin0005.a.example", "pc"), "host": "twin0005", "ambiguous": False, "serials": []},
        {"pc_key": key("twin0005.b.example", "pc"), "host": "twin0005", "ambiguous": False, "serials": []},
        {"pc_key": key("amb0006", "pc"), "host": "amb0006", "ambiguous": True, "serials": ["sn-amb"]},
    ]
    return pd.DataFrame(rows)


def _link(**kw):
    base = {"cmdb_ci": "", "u_serial_number": "", "short_description": "", "description": ""}
    lt = link.build_link_tables(_registry())
    ks, ws = link.link_tickets(pd.DataFrame([{**base, **kw}]), lt)
    return ks[0], ws[0]


def test_rule1_full_name():
    k, why = _link(cmdb_ci="ALPHA0001.corp.example")
    assert (k, why) == (key("alpha0001.corp.example", "pc"), "full name")


def test_rule2_short_name():
    k, why = _link(cmdb_ci="beta0002.corp.example")             # full key unknown, short name matches one PC
    assert (k, why) == (key("beta0002", "pc"), "short name")


def test_rule2_short_name_matching_two_machines_does_not_link():
    assert _link(cmdb_ci="twin0005.c.example") == (None, "short name matches several machines")


def test_rule3_serial_and_serial_on_two_machines():
    assert _link(u_serial_number="SN-A1") == (key("alpha0001.corp.example", "pc"), "serial")
    assert _link(u_serial_number="shared-serial") == (None, "serial matches several machines")


def test_junk_serials_never_link():
    assert _link(u_serial_number="to be filled by o.e.m.") == (None, "none")
    assert _link(u_serial_number="none") == (None, "none")


def test_rule4_pc_name_in_text_needs_exactly_one_machine():
    assert _link(short_description="laptop gamma0003 is slow") == (key("gamma0003", "pc"), "text name")
    assert _link(description="alpha0001 and beta0002 both mentioned") == (None, "none")
    assert _link(description="twin0005 broke") == (None, "none")            # name belongs to two machines


def test_ambiguous_machine_never_links():
    assert _link(cmdb_ci="amb0006") == (None, "ambiguous machine")


def test_rules_apply_in_order():
    # the CI name wins over a serial that points at another PC
    k, why = _link(cmdb_ci="alpha0001.corp.example", u_serial_number="sn-b2")
    assert why == "full name" and k == key("alpha0001.corp.example", "pc")


def test_link_counts_table():
    t = link.link_counts(["serial", "none", "none"])
    assert dict(zip(t["link"], t["tickets"])) == {"none": 2, "serial": 1}
