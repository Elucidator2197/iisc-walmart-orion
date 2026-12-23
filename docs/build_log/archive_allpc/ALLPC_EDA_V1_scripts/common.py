"""ALLPC_EDA_V1 shared helpers (read-only, local files only, no model fitting, no BigQuery, no git).

Rules kept here:
- paths are built from named sub-folders only; the project root itself is never listed, searched or measured;
- the registry key `pc_key` and the plain registry `host` are used only inside DuckDB / pandas memory, never printed or written to docs/ or reports/;
- readings: nothing dated after 6 Sep 2026 (end of W36) is read; tickets of W37-W41 (test) and W42-W43 (live) are COUNTED only (no reading is joined to them);
- ticket text (short_description) is read inside the scripts to apply the issue rules and to count dictionary words; it is never printed or written;
- the free-disk guard stops the process under 22 GB.
"""
from __future__ import annotations

import glob
import os
import shutil
import time
from datetime import date, timedelta
from pathlib import Path
from typing import List, Tuple

import duckdb
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
OUT = ROOT / "reports" / "allpc_eda_v1"
TMP = ROOT / "results" / "allpc_eda_v1" / "_tmp"
REG = DATA / "store" / "fleet" / "pcs.parquet"
TICKETS = DATA / "store" / "tickets_refresh_vpn1"
LINKS = TICKETS / "ticket_links.parquet"
POP_P = ROOT / "results" / "issue_b_refresh" / "population" / "P.parquet"
FRAME_DIR = ROOT / "results" / "frame_v3b" / "frame"
FRAME_CFG = ROOT / "configs" / "contests" / "frame_v3b.yaml"
RULES_FILE = ROOT / "docs" / "eda" / "issues" / "scripts" / "issue_rules.py"

FLOOR_BYTES = 22 * 10 ** 9                  # stop under 22 GB free (decimal GB, as the brief says)
LAST_READ_DAY = date(2026, 9, 6)            # last day of W36: no reading after this day is read
FIRST_WINDOW_DAY = date(2026, 4, 17)        # first day of the 43-day window of the first training Saturday (30 May)
SPAN = 43
MIN_DAYS = 7
FIRST_WEEK, LAST_WEEK = 22, 36              # Saturdays of the training and validation blocks (readings are read for these)
BLOCKS = ["W05-W21", "train W22-W31", "validation W32-W36", "test W37-W41", "live W42-W43"]
BLOCK_WEEKS = {"W05-W21": (5, 21), "train W22-W31": (22, 31), "validation W32-W36": (32, 36), "test W37-W41": (37, 41), "live W42-W43": (42, 43)}
MIN_N = 50                                  # an issue is listed only with >= 50 tickets in P (03_issues.py of the first analysis)
MIN_BLOCK = 30                              # the 30-case floor per block (03_issues.py MIN_BLOCK; docs/eda/issues/T4: flag_under_30; frame_v3b min_positives)

TARGETS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
EXCLUDED = ["Windows OS issue", "Component failure", "PC offline", "Network connectivity", "PC whole-unit / hardware replacement", "Monitor / display / screen", "Memory (RAM)"]
DEVICE15 = TARGETS + EXCLUDED
# 'each ticket once': the first issue in training-block order (FUNNEL_AND_HOURS.md, Definitions)
ONCE_ORDER_8 = ["Slow / unresponsive", "Driver reinstall", "Wi-Fi", "Disk space / storage", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Battery / charger"]
ONCE_ORDER_7 = ["PC whole-unit / hardware replacement", "Monitor / display / screen", "Network connectivity", "Component failure", "PC offline", "Windows OS issue", "Memory (RAM)"]

# PC types. WORK = the PCs users work on; ALL PCs in every table = these three. The other registry groups are reported beside them.
WORK = ["Windows", "Mac", "VM"]
OTHER_TYPES = ["retired", "other", "no profile"]
PTYPES = ["ALL PCs"] + WORK + OTHER_TYPES
FORBIDDEN_COLUMNS = {"pc_key", "host", "pc", "tk", "number", "serial", "serials", "computer_id", "computer_name", "caller_id", "ad_primary_user", "short_description", "description"}


# ------------------------------------------------------------------------------------------------ disk and process guards
def free_bytes() -> int:
    return shutil.disk_usage(str(DATA)).free


def free_text() -> str:
    b = free_bytes()
    return f"{b / 1e9:.2f} GB"


def guard(where: str = "") -> int:
    b = free_bytes()
    if b < FLOOR_BYTES:
        print(f"STOP: free disk {free_text()} is under 22 GB at {where}", flush=True)
        raise SystemExit(3)
    return b


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def connect(memory: str = "16GB", threads: int = 8, tmp_limit: str = "6GB") -> duckdb.DuckDBPyConnection:
    TMP.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET temp_directory='{TMP}'; SET max_temp_directory_size='{tmp_limit}'; SET preserve_insertion_order=false")
    return con


# ------------------------------------------------------------------------------------------------ weeks and windows
def saturday(week: int) -> date:
    return date.fromisocalendar(2026, week, 6)


def window(S: date, gap: int = 1) -> Tuple[date, date]:
    end = S - timedelta(days=gap)
    return end - timedelta(days=SPAN - 1), end


def monday(week: int) -> date:
    return date.fromisocalendar(2026, week, 1)


def sunday(week: int) -> date:
    return date.fromisocalendar(2026, week, 7)


def block_of_week(w: int) -> str:
    for b, (lo, hi) in BLOCK_WEEKS.items():
        if lo <= w <= hi:
            return b
    return "other"


def week_of_file(f: str) -> int | None:
    b = os.path.basename(f)
    return int(b[6:8]) if b.startswith("2026-W") and b[6:8].isdigit() else None


def files_for(globs: List[str], lo_week: int = 16, hi_week: int = 36) -> List[str]:
    """Week files W<lo>..W<hi> of the globs (paths from the project root); files without a week name (snapshot files) are returned as they are."""
    out: List[str] = []
    for g in globs:
        for f in sorted(glob.glob(str(ROOT / g))):
            w = week_of_file(f)
            if w is None or lo_week <= w <= hi_week:
                out.append(f)
    return out


def frame_cfg() -> dict:
    return yaml.safe_load(FRAME_CFG.read_text())["frame_variant"]


# ------------------------------------------------------------------------------------------------ SQL helpers
NO_READING = (-99999, 99999)
MARKERS = ("", "[no results]", "no results", "n/a", "na", "nan", "no data", "none", "null", "-99999", "-99999.0", "99999", "not collected", "sensor error", "not available", "unknown", "not provided")
MARKER_SQL = ", ".join(f"'{m}'" for m in MARKERS)


def num(expr: str, col: str | None = None) -> str:
    """The frame's own reading rule: a column as DOUBLE, -99999 / 99999 as NULL, battery limits (health above 120, cycles exactly 65535) as NULL."""
    base = f"NULLIF(NULLIF(try_cast({expr} AS DOUBLE), {NO_READING[0]}), {NO_READING[1]})"
    if col == "bat_health_pct":
        return f"(CASE WHEN {base} > 120 THEN NULL ELSE {base} END)"
    if col == "bat_cycles":
        return f"(CASE WHEN {base} = 65535 THEN NULL ELSE {base} END)"
    return base


def usable_text(expr: str) -> str:
    t = f"lower(trim(CAST({expr} AS VARCHAR)))"
    return (f"({expr} IS NOT NULL AND {t} NOT IN ({MARKER_SQL}) AND NOT starts_with({t}, 'tse-error') AND NOT starts_with({t}, 'sensor error') "
            f"AND NOT starts_with({t}, 'not available'))")


def make_classes(con: duckdb.DuckDBPyConnection, with_all: bool = True) -> None:
    """TEMP TABLE reg_cls: one row per registry PC with its PC type (`ptype`) and registry group (`grp`).
    TEMP TABLE cls: the same rows under their own type; with_all adds a second copy of every Windows / Mac / VM PC under the type 'ALL PCs', so a join on cls grouped by cls.cls gives
    the ALL PCs row first and the breakdown rows beside it (a PC is counted once in its own type and once in ALL PCs; do not count rows of cls without grouping on cls)."""
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE reg_cls AS
    SELECT pc_key, host, exclusion, in_population,
           CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM'
                WHEN 'retired' THEN 'retired' WHEN 'Mac (retired)' THEN 'retired' WHEN 'other (retired)' THEN 'retired' WHEN 'virtual machine (retired)' THEN 'retired'
                WHEN 'not Windows' THEN 'other' WHEN 'chassis type not among store PCs' THEN 'other' WHEN 'ambiguous name (case variants with disjoint serials)' THEN 'other'
                ELSE 'no profile' END AS ptype,
           CASE exclusion WHEN 'in' THEN 'Windows physical' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'virtual machine'
                WHEN 'retired' THEN 'retired Windows' WHEN 'Mac (retired)' THEN 'retired Mac' WHEN 'other (retired)' THEN 'retired other' WHEN 'virtual machine (retired)' THEN 'retired virtual machine'
                WHEN 'not Windows' THEN 'not Windows or Mac' WHEN 'chassis type not among store PCs' THEN 'chassis type outside the store list'
                WHEN 'ambiguous name (case variants with disjoint serials)' THEN 'ambiguous name' ELSE 'no profile' END AS grp,
           model, manufacturer, chassis_type, operating_system, first_day, last_day, device_role_type, country, len(serials) AS n_serials
    FROM read_parquet('{REG}')""")
    con.execute("CREATE OR REPLACE TEMP TABLE cls AS SELECT *, ptype AS cls FROM reg_cls")
    if with_all:
        con.execute("INSERT INTO cls SELECT *, 'ALL PCs' AS cls FROM reg_cls WHERE ptype IN ('Windows', 'Mac', 'VM')")


def telemetry_counts(con: duckdb.DuckDBPyConnection) -> None:
    """TEMP TABLES tel_days (pc_key, day) and tel_cnt (pc_key, n_period, n_win, n_all, c22..c36): distinct telemetry reading days of each PC in the 43-day window of every Saturday W22-W36
    and in the weeks W22-W36. Telemetry week files W16-W36 only, days up to 6 Sep."""
    files = files_for(["data/store/fleet/telemetry/2026-W*.parquet"], 16, 36)
    con.execute(f"CREATE OR REPLACE TEMP TABLE tel_days AS SELECT DISTINCT pc_key, CAST(date AS DATE) AS day FROM read_parquet({files}) "
                f"WHERE CAST(date AS DATE) BETWEEN DATE '{FIRST_WINDOW_DAY}' AND DATE '{LAST_READ_DAY}'")
    sel = []
    for w in range(FIRST_WEEK, LAST_WEEK + 1):
        a, b = window(saturday(w))
        sel.append(f"count(*) FILTER (WHERE day BETWEEN DATE '{a}' AND DATE '{b}') AS c{w}")
    last_end = window(saturday(LAST_WEEK))[1]
    con.execute(f"CREATE OR REPLACE TEMP TABLE tel_cnt AS SELECT pc_key, count(*) FILTER (WHERE day BETWEEN DATE '{monday(FIRST_WEEK)}' AND DATE '{sunday(LAST_WEEK)}') AS n_period, "
                f"count(*) FILTER (WHERE day BETWEEN DATE '{FIRST_WINDOW_DAY}' AND DATE '{last_end}') AS n_win, count(*) AS n_all, {', '.join(sel)} FROM tel_days GROUP BY pc_key")


# ------------------------------------------------------------------------------------------------ outputs
def write_csv(df: pd.DataFrame, name: str) -> Path:
    """Write an aggregate table to reports/allpc_eda_v1/<name>; refuses identifier columns."""
    bad = FORBIDDEN_COLUMNS & set(map(str, df.columns))
    if bad:
        raise ValueError(f"identifier columns refused in {name}: {sorted(bad)}")
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    df.to_csv(p, index=False)
    return p


def pct(x: float | None, nd: int = 1) -> str:
    return "" if x is None or pd.isna(x) else f"{100 * x:.{nd}f}%"


def fmt(v, d: int = 1) -> str:
    if v is None or v == "" or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int) or (hasattr(v, "dtype") and "int" in str(getattr(v, "dtype", ""))):
        return f"{int(v):,}"
    if isinstance(v, float):
        return f"{v:,.{d}f}"
    return str(v)


def md_table(df: pd.DataFrame, digits: dict | None = None, default_digits: int = 1) -> str:
    digits = digits or {}
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(fmt(v, digits.get(c, default_digits)) for c, v in zip(df.columns, r)) + " |")
    return "\n".join(out)
