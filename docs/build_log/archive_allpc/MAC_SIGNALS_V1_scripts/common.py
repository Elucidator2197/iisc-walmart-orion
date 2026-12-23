"""MAC_SIGNALS_V1 shared helpers (Part A: local files only; Parts B and C use bqx.py).

Rules kept here:
- paths are built from named sub-folders only; the project root itself is never listed, searched or measured;
- the registry key `pc_key`, the ticket id `tk`, the ticket number and every other identifier are used only inside pandas / DuckDB memory, never printed or written;
- tickets only when opened before 2026-09-12 (W05-W36 label windows); no test (W37-W41) or live (W42-W43) ticket file is read;
- no model is trained or scored;
- the free-disk guard stops the process under 22 GiB (a little more cautious than 22 GB).
"""
from __future__ import annotations

import glob
import os
import shutil
import time
from datetime import date
from pathlib import Path
from typing import List

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
OUT = ROOT / "reports" / "mac_signals_v1"
TMP = ROOT / "results" / "mac_signals_v1" / "_tmp"
REG = DATA / "store" / "fleet" / "pcs.parquet"
TICKETS = DATA / "store" / "tickets_refresh_vpn1"
LINKS = TICKETS / "ticket_links.parquet"
POP_P = ROOT / "results" / "issue_b_refresh" / "population" / "P.parquet"
WIN_FRAME = ROOT / "results" / "frame_v3b" / "frame" / "gap1"
MAC_FRAME = ROOT / "results" / "mac_v1" / "frame"
KG_TICKETS = ROOT / "results" / "kg_v1" / "tickets" / "tickets.parquet"
FT_ASSIGN = ROOT / "results" / "kg_v2" / "fixtypes" / "assignments.parquet"
FT_LABELS = ROOT / "reports" / "kg_v2" / "fixtypes_labels.csv"
ATTR_PKL = ROOT / "results" / "improve_v1" / "part1" / "attributes.pkl"
ISSUE_RULES = ROOT / "docs" / "eda" / "issues" / "scripts" / "issue_rules.py"

FLOOR_BYTES = 22 * 2 ** 30                  # stop under 22 GiB free
TICKET_CUTOFF = "2026-09-12"                # tickets opened before this day only (end of the W36 label window)
END_LABEL = pd.Timestamp("2026-09-07")      # class and fix-type labels exist only for tickets resolved before this day
TRAIN = (22, 31)
VALID = (32, 36)

# the 8 predicted issues in the order of the flags t0..t7 of P and of the frame rows
TARGETS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
SHORT = ["Slow", "Freezing", "Crash", "Boot/power", "Disk", "Driver reinstall", "Wi-Fi", "Battery"]
# 'each ticket once': the issue order of the training block (FUNNEL_AND_HOURS.md, section Definitions)
ONCE_ORDER = ["Slow / unresponsive", "Driver reinstall", "Wi-Fi", "Disk space / storage", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Battery / charger"]

NON_DEVICE_CLASSES = ["Access / account fix", "User guidance / no fault"]
NON_DEVICE_TYPES = {"FT03": "access / license / browser requests", "FT12": "chat / recovery confirmation (how-to)", "FT14": "password / login steps", "FT17": "caller closed (no fault)",
                    "FT24": "password / account lock", "FT27": "recovery key / login", "FT47": "customer follow-up (no fault)", "FT49": "survey / opinion", "FT50": "survey / feedback"}
GROUPS = ["a: no frame row (fewer than 7 reading days)", "b: new PC (first seen under 43 days)", "c: not a device fault", "d: repeat of the same issue (14 days)", "e+f: has a row, not new, device fault, no repeat"]

FORBIDDEN_COLUMNS = {"pc_key", "host", "pc", "tk", "number", "serial", "serials", "computer_id", "computer_name", "caller_id", "ad_primary_user", "short_description", "description",
                     "cmdb_ci", "u_serial_number", "sys_id", "opened_by", "assigned_to", "last_logged_in_user", "mac_address", "device_ipv4_address", "fqdn", "target_id", "serial_number"}


# ------------------------------------------------------------------------------------------------ disk and process guards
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


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def connect(memory: str = "16GB", threads: int = 8, tmp_limit: str = "6GB") -> duckdb.DuckDBPyConnection:
    TMP.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET temp_directory='{TMP}'; SET max_temp_directory_size='{tmp_limit}'; SET preserve_insertion_order=false")
    return con


def files_for(globs: List[str], lo_week: int, hi_week: int) -> List[str]:
    out: List[str] = []
    for g in globs:
        for f in sorted(glob.glob(str(ROOT / g))):
            b = os.path.basename(f)
            if b.startswith("2026-W") and b[6:8].isdigit():
                if lo_week <= int(b[6:8]) <= hi_week:
                    out.append(f)
            else:
                out.append(f)
    return out


def saturday_on_or_before(d: pd.Series) -> pd.Series:
    """The Saturday on or before the day (the project's ME.saturday_on_or_before): Monday..Friday go back to the Saturday before, Sunday one day, Saturday none."""
    return d - pd.to_timedelta((d.dt.weekday + 2) % 7, unit="D")


# ------------------------------------------------------------------------------------------------ outputs
def write_csv(df: pd.DataFrame, name: str) -> Path:
    """Write an aggregate table to reports/mac_signals_v1/<name>; refuses identifier columns and any long text cell (a ticket title would be one)."""
    bad = FORBIDDEN_COLUMNS & set(map(str, df.columns))
    if bad:
        raise ValueError(f"identifier columns refused in {name}: {sorted(bad)}")
    for c in df.columns:
        if df[c].dtype == object:
            longest = df[c].dropna().astype(str).str.len().max() if len(df) else 0
            if longest and longest > 120:
                raise ValueError(f"text cell of {longest} characters refused in {name}.{c}")
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    df.to_csv(p, index=False)
    return p


def pct(x: float | None, nd: int = 1) -> str:
    return "" if x is None or pd.isna(x) else f"{100 * x:.{nd}f}%"


def saturday_of_week(week: int) -> date:
    return date.fromisocalendar(2026, week, 6)
