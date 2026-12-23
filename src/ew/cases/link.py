"""Link a ticket to a PC (PLAN 2.3): four rules in order, and only the salted PC key is kept.

Rules: (1) full PC name, (2) short PC name, (3) serial number, (4) a PC name found in the ticket text.
A name or serial that matches several machines never links (counted as ambiguous). Junk serials never link.
Ported from _archive/scripts/p11g_build_tickets.py (link_table, link). Settings come from configs/frame.yaml
(r1.text_token, r1.min_viable_name_length) and configs/data.yaml (ingest.JUNK_SERIALS).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

import pandas as pd

from ew.core import config
from ew.core.privacy import key as pc_key

LINK_KINDS = ("full name", "short name", "serial", "text name")


@dataclass
class LinkTables:
    """Lookups built once from the PC registry."""
    keys_ok: Set[str]
    keys_amb: Set[str]
    short_to: pd.Series
    serial_to: pd.Series
    name2pc: Dict[str, str]


def build_link_tables(reg: pd.DataFrame) -> LinkTables:
    """Registry (pc_key, host, ambiguous, serials) -> lookup tables."""
    min_len = int(config.load_section("frame")["r1"]["min_viable_name_length"])
    ok = reg[~reg["ambiguous"].astype(bool)]
    keys_ok = set(ok["pc_key"])
    keys_amb = set(reg.loc[reg["ambiguous"].astype(bool), "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    ser = ok[["pc_key", "serials"]].explode("serials").dropna(subset=["serials"])
    serial_to = ser.groupby("serials")["pc_key"].agg(lambda x: sorted(set(x)))
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= min_len) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    return LinkTables(keys_ok, keys_amb, short_to, serial_to, name2pc)


def link_tickets(df: pd.DataFrame, lt: LinkTables) -> Tuple[List[str], List[str]]:
    """Return (pc_key or None, why) per ticket. df needs cmdb_ci, u_serial_number, short_description, description."""
    token = re.compile(config.load_section("frame")["r1"]["text_token"])
    junk = set(config.load_section("data")["ingest"]["JUNK_SERIALS"])
    ks, ws = [], []
    for ci, sn, sd, de in zip(df["cmdb_ci"].fillna(""), df["u_serial_number"].fillna(""),
                              df["short_description"].fillna(""), df["description"].fillna("")):
        ci_l, k, why = str(ci).strip().lower(), None, "none"
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in lt.keys_ok:
                k, why = full, "full name"
            elif full in lt.keys_amb:
                why = "ambiguous machine"
            else:
                c = lt.short_to.get(ci_l.split(".")[0], [])
                if len(c) == 1:
                    k, why = c[0], "short name"
                elif len(c) > 1:
                    why = "short name matches several machines"
        if k is None and why == "none":
            s = str(sn).strip().lower()
            if s and s not in junk:
                c = lt.serial_to.get(s, [])
                if len(c) == 1:
                    k, why = c[0], "serial"
                elif len(c) > 1:
                    why = "serial matches several machines"
        if k is None and why == "none":
            named = {lt.name2pc[w] for w in token.findall(f"{sd} {de}".lower()) if w in lt.name2pc}
            if len(named) == 1:
                k, why = named.pop(), "text name"
        ks.append(k)
        ws.append(why)
    return ks, ws


def link_counts(why: List[str]) -> pd.DataFrame:
    """Tickets per link rule (saved next to the link output as link_counts.csv)."""
    return pd.Series(why).value_counts().rename_axis("link").reset_index(name="tickets")
