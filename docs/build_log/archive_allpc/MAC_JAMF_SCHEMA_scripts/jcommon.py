"""MAC_JAMF_SCHEMA shared helpers: paths, the three roles, the CSV writer with its privacy guards, the free-disk guard.

Rules kept here:
  * paths are built from named sub-folders only; the project root itself is never listed, searched or measured;
  * only roles ("device-management dataset", "Mac engineering dataset", "Mac app-install dataset"), table names, column names, types and metadata counts are written;
    no project or dataset name, no value of any column;
  * the free-disk guard stops the process under 22 GiB.
"""
from __future__ import annotations

import csv
import shutil
from pathlib import Path
from typing import Dict, List

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
OUT = ROOT / "reports" / "mac_jamf_schema"
TMP = ROOT / "results" / "mac_jamf_schema" / "_tmp"
BQ = TMP / "bq"

ROLE_ORDER = ["device_management", "mac_engineering", "mac_app_install"]
ROLE_LABEL = {"device_management": "device-management dataset", "mac_engineering": "Mac engineering dataset", "mac_app_install": "Mac app-install dataset"}
WIN_LO, WIN_HI = "2026-04-01", "2026-10-28"      # the Orion window of the brief (211 days)
FLOOR_BYTES = 22 * 2 ** 30

FORBIDDEN_COLUMNS = {"pc_key", "host", "pc", "tk", "number", "serial", "serials", "computer_id", "computer_name", "caller_id", "ad_primary_user", "short_description", "description",
                     "cmdb_ci", "u_serial_number", "sys_id", "opened_by", "assigned_to", "last_logged_in_user", "mac_address", "device_ipv4_address", "fqdn", "target_id", "serial_number"}


def free_bytes() -> int:
    return shutil.disk_usage(str(DATA)).free


def free_text() -> str:
    b = free_bytes()
    return f"{b / 1e9:.2f} GB ({b / 2 ** 30:.2f} GiB)"


def guard(where: str = "") -> int:
    b = free_bytes()
    if b < FLOOR_BYTES:
        print(f"STOP: free disk {free_text()} is under 22 GiB at {where}", flush=True)
        raise SystemExit(3)
    return b


def read_bq(role: str, kind: str) -> List[Dict[str, str]]:
    """The scratch result of one metadata query (j2_metadata.py)."""
    p = BQ / f"j2_{role}_{kind}.csv"
    return list(csv.DictReader(open(p, encoding="utf-8")))


def write_csv(df: pd.DataFrame, name: str) -> Path:
    """Write a table to reports/mac_jamf_schema/<name>; refuses identifier column headers and any long text cell."""
    bad = FORBIDDEN_COLUMNS & set(map(str, df.columns))
    if bad:
        raise ValueError(f"identifier column headers refused in {name}: {sorted(bad)}")
    for c in df.columns:
        if df[c].dtype == object:
            longest = df[c].dropna().astype(str).str.len().max() if len(df) else 0
            if longest and longest > 160:
                raise ValueError(f"text cell of {longest} characters refused in {name}.{c}")
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    df.to_csv(p, index=False)
    return p


def fmt_int(x) -> str:
    return "" if x is None or (isinstance(x, float) and pd.isna(x)) else f"{int(x):,}"


def fmt_gb(b) -> str:
    return "" if b is None or (isinstance(b, float) and pd.isna(b)) else (f"{b / 1e9:,.1f} GB" if b >= 1e8 else f"{b / 1e6:,.1f} MB")
