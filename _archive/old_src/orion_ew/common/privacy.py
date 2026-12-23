"""Privacy check shared by scripts/privacy_scan.py, scripts/build_review_pack.py and scripts/export_clean_repo.py.

Looks for anything that must not leave this laptop (configs/privacy.yaml): device hostnames and serial numbers,
ticket numbers, values of every personal column in the data store (people, contact details, IP / MAC addresses, full
hostnames), e-mail and IP addresses, the BigQuery project and dataset names, the local user name and absolute paths.
Never returns the matched values themselves - only counts and the kinds found.
"""

import fnmatch
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from orion_ew.common import config as C

# Ordinary words that also occur as placeholder CI names or serial values in the raw data (checked by hand).
COMMON = {"alert", "application", "graphql", "macos", "orion", "scales", "simulation", "unknown", "access", "device",
          "duplicate", "multiple", "offline", "testing", "windows", "computer", "connexus", "email", "outlook",
          "printer", "reach", "server", "tanium", "cancel", "deployment", "internal", "internet", "invalid", "laptop",
          "others", "resolved", "atlas", "localhost", "logging", "salesforce", "slack", "citrix", "submitted",
          "p3425we"}   # last one: a monitor model number typed into a serial field (reviewed 14 Oct)
DICT = Path("/usr/share/dict/words")


@lru_cache(maxsize=1)
def dictionary():
    """English words (plain alphabetic tokens that are dictionary words do not identify a device or a person)."""
    return {w.strip().lower() for w in DICT.open()} if DICT.exists() else set()
TICKET = re.compile(r"\b(?:INC|PRB|RITM|CHG|TASK|SCTASK|REQ|KB)\d{5,}\b", re.I)
TICKET_EXAMPLE = {"inc0001234"}                       # format example in an API error message
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b", re.I)
# IPv4 address, but not a version number: not right after "@" (name@1.2.3.4) or a "version / build / v" word
IPV4 = re.compile(r"(?<![@\w.])(?<!version )(?<!build )(?<!firmware )(?<!v)"
                  r"(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b(?!\.\d)(?!@)", re.I)
MAC = re.compile(r"\b[0-9A-F]{2}(?:[:-][0-9A-F]{2}){5}\b", re.I)
WORD = re.compile(r"[a-z0-9][a-z0-9._\\-]{3,}")
SAFE_IPS = {"127.0.0.1", "0.0.0.0", "255.255.255.255"}


def settings():
    return C.cfg("privacy")


def never_share(rel):
    """True for a project-relative path that must never leave this laptop."""
    rel = str(rel)
    return any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in settings()["never_share"])


@lru_cache(maxsize=1)
def identifiers():
    """Sets of lower-case strings to look for (built from the data store; cached for the process)."""
    hosts, serials, numbers, personal = set(), set(), set(), set()
    for p in (C.DEVICES, C.FRESH_DEVICES):
        if p.exists():
            d = pd.read_parquet(p, columns=["host", "serial_number"])
            hosts |= set(d["host"].dropna().astype(str).str.lower())
            serials |= set(d["serial_number"].dropna().astype(str).str.strip().str.lower())
    pers = settings()["personal"]
    snow_cols = pers["snow"] + ["cmdb_ci", "u_serial_number", "number", "linked_host", "ci_host"]
    tk = sorted(C.TICKETS_STORE.glob("*.parquet"))
    for f in tk:
        import pyarrow.parquet as pq
        cols = [c for c in snow_cols if c in pq.read_schema(f).names]
        t = pd.read_parquet(f, columns=cols)
        numbers |= set(t["number"].dropna().str.lower())
        for c in ("linked_host", "ci_host"):
            hosts |= set(t[c].dropna().str.lower())
        hosts |= set(t["cmdb_ci"].dropna().str.lower().str.split(".").str[0])
        hosts |= set(t["cmdb_ci"].dropna().str.lower())
        serials |= set(t["u_serial_number"].dropna().str.strip().str.lower())
        for c in pers["snow"]:
            if c in t:
                personal |= _values(t[c])
    for table, cols in pers["orion"].items():
        for f in sorted((C.DAILY / "extra" / table).glob("*.parquet")):
            import pyarrow.parquet as pq
            have = [c for c in cols + ["computer_name"] if c in pq.read_schema(f).names]
            t = pd.read_parquet(f, columns=have)
            for c in have:
                personal |= _values(t[c])
    words = dictionary()
    plain = lambda t: t.isalpha() and t in words                          # noqa: E731
    hosts = {h for h in hosts if len(h) >= 5 and not plain(h)} - COMMON
    serials = {s for s in serials if len(s) >= 6 and not plain(s)} - COMMON
    bq = C.cfg("bigquery") if (C.CONFIGS / "bigquery.yaml").exists() else {}
    cloud = {p for k in ("QUERY_PROJECT", "SOURCE_DATASET") for p in re.split(r"[.`]", str(bq.get(k, "")).lower())
             if len(p) >= 5}
    local = C.cfg("local") if (C.CONFIGS / "local.yaml").exists() else {}
    user = str(local.get("LOCAL_USER_NAME", "")).lower()
    personal = {v for v in personal - COMMON - SAFE_IPS
                if not all(w in words for w in v.split()) or any(ch.isdigit() for ch in v)}
    return {"hosts": hosts, "serials": serials, "numbers": numbers, "personal": personal, "cloud": cloud,
            "user": user}


def _values(series):
    """Distinctive personal values only: at least 6 characters and not a single ordinary word (names have a space,
    addresses digits or dots); journal texts contribute their e-mail addresses only (EMAIL check)."""
    out = set()
    for v in series.dropna().astype(str).str.strip().str.lower().unique():
        if len(v) > 80 or len(v) < 6:
            continue
        if " " in v or any(ch.isdigit() for ch in v) or "." in v or "\\" in v or "@" in v:
            out.add(v)
    return out


def scan_text(text):
    """{kind: count} of identifiers and personal data in one text. Never returns the values."""
    ids = identifiers()
    low = text.lower()
    words = {w.strip(".-_") for w in WORD.findall(low)}
    toks = re.findall(r"[a-z0-9@._\\-]+", low)
    grams = set(toks)
    for n in (2, 3, 4):
        grams |= {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}
    res = {
        "hostnames": len(words & ids["hosts"]),
        "serial numbers": len(words & ids["serials"]),
        "ticket numbers": len({t.lower() for t in TICKET.findall(text)} - TICKET_EXAMPLE) + len(words & ids["numbers"]),
        "personal column values": len(grams & ids["personal"]),
        "e-mail addresses": len(EMAIL.findall(text)),
        "IP / MAC addresses": len([i for i in IPV4.findall(text) if i not in SAFE_IPS]) + len(MAC.findall(text)),
        "BigQuery project / dataset names": sum(1 for p in ids["cloud"] if p in low),
        "local user name": low.count(ids["user"]) if ids["user"] else 0,
        "absolute paths": len([m for m in re.findall(r"/Users/\S+|/private/tmp\S*|/home/\S+", text)
                               if not any(x in m for x in ("\\", "[", "..."))]),   # skip pattern / placeholder text
    }
    return res


def scan_files(paths, root=None):
    """{file: {kind: count}} for the files with any finding, and the total per kind."""
    root = Path(root or C.ROOT)
    per, total = {}, {}
    for p in paths:
        p = Path(p)
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except (IsADirectoryError, FileNotFoundError):
            continue
        r = scan_text(text)
        for k, v in r.items():
            total[k] = total.get(k, 0) + v
        if any(r.values()):
            per[str(p.relative_to(root)) if p.is_relative_to(root) else str(p)] = {k: v for k, v in r.items() if v}
    return per, total


def default_targets(root=None):
    """Shared or shareable text files (configs/privacy.yaml scan:), minus the never-share list."""
    root = Path(root or C.ROOT)
    files = set()
    for pat in settings()["scan"]:
        files |= {p for p in root.glob(pat) if p.is_file()}
    return sorted(p for p in files if not never_share(p.relative_to(root).as_posix())
                  and not fnmatch.fnmatch(p.name, "*.pyc"))
