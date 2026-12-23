"""Masking for label review material (review pack, label-check sheets): keeps only frequent ticket words that are not
people's names, hostnames or serial numbers. Numbers -> '#', every other token -> '▪'."""

import re

import pandas as pd
import pyarrow.parquet as pq

from orion_ew.common import config as C
from orion_ew.common import privacy as PV

TECH = {"pc", "pcs", "nic", "lan", "wifi", "wi", "fi", "bios", "ssd", "hdd", "os", "vpn", "dns", "usb", "cpu", "ram", "dell",
        "lenovo", "hp", "mac", "macbook", "apple", "microsoft", "windows", "intel", "ncr", "apex", "idc", "ade", "ece",
        "wineng", "maceng", "optiplex", "latitude", "precision", "bitlocker", "teams", "outlook", "eol", "igel",
        "connexus", "reimage", "reimaged", "unit", "laptop", "desktop", "tower", "driver", "drivers", "firmware",
        "loaner", "hardware", "replacement", "replaced", "monitor", "printer", "lexmark", "keyboard", "mouse"}


def masker(docs):
    """mask(text): keeps only frequent ticket words (in >= 30 W35-W39 tickets) that are not names, hostnames or
    serials; numbers -> '#', every other token -> '▪'."""
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
    vocab = set(CountVectorizer(token_pattern=r"(?u)\b[a-z][a-z']+\b", min_df=30, binary=True).fit(docs).vocabulary_)
    raw = {w.strip() for w in PV.DICT.open()} if PV.DICT.exists() else set()
    lower = {w for w in raw if w[:1].islower()}
    proper = {w.lower() for w in raw if w[:1].isupper()}
    ids = PV.identifiers()
    # people's names: every word of the people columns (caller, assignee, resolver, ...), except plain lower-case
    # dictionary words that are never capitalised (e.g. "service") and the tech words
    people = [c for c in PV.settings()["personal"]["snow"] if c.endswith(("_id", "_by", "_to", "_of", "_list", "manager",
                                                                          "_poc", "_contact"))]
    names = set()
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        t = pd.read_parquet(f, columns=[c for c in people if c in pq.read_schema(f).names])
        for c in t.columns:
            for v in t[c].dropna().astype(str).str.lower().unique():
                names |= set(re.findall(r"[a-z]{3,}", v))
    names -= (lower - proper) | TECH
    proper_only = proper - lower                      # capitalised-only dictionary words: names of people and places
    keep = (vocab - proper_only - names - ids["hosts"] - ids["serials"]) | TECH | (set(ENGLISH_STOP_WORDS) - {"bill"})

    def mask(text):
        text = re.sub(r"\S+@\S+", " ", str(text or ""))
        out = []
        for tok in re.split(r"([^A-Za-z0-9']+)", text):
            if not tok or not re.search(r"[A-Za-z0-9]", tok):
                out.append(tok)
            elif tok.isdigit():
                out.append("#")
            elif tok.lower() in keep:
                out.append(tok)
            else:
                out.append("▪")
        s = re.sub(r"\s+", " ", "".join(out))
        return re.sub(r"(▪[\s\-/\\.,:;]*){2,}", "▪ ", s).replace("|", "/").strip()
    return mask
