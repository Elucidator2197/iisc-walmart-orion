"""Cleaning rules of PLAN 2.8: each rule is one function that returns how many rows it changes.

run_cleaning() recomputes the counts on the real data, compares them with the documented ones and writes
cleaning_log.csv (rule, where, rows changed, documented, equal). Nothing is changed in the stores; the stores
were cleaned at build time (25 Oct) and the rules here re-measure what they did.
Rules: impossible days in the daily event tables (_archive/scripts/p11g_step0c_impossible.py), junk serials never
link a ticket, ambiguous PCs never link (case variants with disjoint serials), retired PCs stay in the registry
with a flag. Settings: configs/data.yaml (cleaning, ingest.JUNK_SERIALS).
"""

from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths

_DATA = config.load_section("data")


def impossible_days(files: List[str], day_column: str, first_day: str, last_day: str) -> int:
    """Rows whose day is not a date between first_day and last_day (null or unparseable days included)."""
    import duckdb
    if not files:
        return 0
    con = duckdb.connect()
    n = con.execute(
        f"SELECT count(*) FROM read_parquet({[str(f) for f in files]}) "
        f"WHERE NOT (TRY_CAST({day_column} AS DATE) BETWEEN DATE '{first_day}' AND DATE '{last_day}') "
        f"OR TRY_CAST({day_column} AS DATE) IS NULL").fetchone()[0]
    con.close()
    return int(n)


def junk_serial_tickets(ticket_dir: Path) -> int:
    """Tickets whose serial field holds a junk value (such a serial never links a ticket)."""
    junk = {j.lower() for j in _DATA["ingest"]["JUNK_SERIALS"]}
    n = 0
    for f in sorted(ticket_dir.glob("2026-W*.parquet")):
        s = pd.read_parquet(f, columns=["u_serial_number"])["u_serial_number"].fillna("").astype(str).str.strip().str.lower()
        n += int(s.isin(junk - {""}).sum())
    return n


def ambiguous_pcs(reg: pd.DataFrame) -> int:
    """PCs flagged ambiguous (case variants of a name with disjoint serials); they never link a ticket."""
    return int(reg["ambiguous"].astype(bool).sum())


def retired_flagged(reg: pd.DataFrame) -> int:
    """PCs kept in the registry with a retired flag (exclusion text starts with 'retired' or ends with '(retired)')."""
    e = reg["exclusion"].astype(str)
    return int((e.eq("retired") | e.str.endswith("(retired)")).sum())


def _documented_registry(root: Path) -> Dict[str, Any]:
    p = root / "_archive" / "runs" / "2026-10-25_11g" / "step0e_registry.json"
    return json.loads(p.read_text()) if p.is_file() else {}


def run_cleaning(out_path: Optional[Path] = None, log=print) -> pd.DataFrame:
    """Recompute every cleaning count, compare with the documented counts, write cleaning_log.csv."""
    cfg = _DATA["cleaning"]["impossible_days"]
    root = paths.get_root()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    doc_reg = _documented_registry(root)
    rows = []

    orig = [str(f) for t in cfg["tables"] for f in sorted(glob.glob(str(root / cfg["original_dir"] / t / "*.parquet")))]
    n_orig = impossible_days(orig, "day", cfg["first_possible_day"], cfg["last_possible_day"])
    rows.append(("impossible days", "original daily event tables (files set aside on 25 Oct)", n_orig,
                 int(cfg["documented_rows_removed"])))
    for d in cfg["store_extra_dirs"]:
        fl = sorted(glob.glob(str(paths.get_fleet_store() / "extra" / d / "*.parquet")))
        rows.append(("impossible days", f"store extra {d}", impossible_days(fl, "date", cfg["first_possible_day"],
                                                                            cfg["last_possible_day"]), 0))
    rows.append(("junk serials never link", "ticket store (tickets with a junk serial)",
                 junk_serial_tickets(paths.get_ticket_store()), None))
    rows.append(("ambiguous PCs never link", "registry", ambiguous_pcs(reg),
                 int(doc_reg.get("by_exclusion", {}).get("ambiguous name (case variants with disjoint serials)", -1))
                 if doc_reg else None))
    by = doc_reg.get("by_exclusion", {})
    doc_retired = (sum(v for k, v in by.items() if k == "retired" or k.endswith("(retired)")) if by else None)
    rows.append(("retired PCs stay with a flag", "registry", retired_flagged(reg), doc_retired))
    df = pd.DataFrame(rows, columns=["rule", "where", "rows_changed", "documented"])
    df["equal_to_documented"] = [("" if d is None or (isinstance(d, float) and pd.isna(d)) else bool(int(r) == int(d)))
                                 for r, d in zip(df["rows_changed"], df["documented"])]
    out_path = out_path or paths.get_cleaning_log_path()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    log(df.to_string())
    return df


def cleaning_passed(df: pd.DataFrame) -> bool:
    """D5 pass rule: every documented count is reproduced."""
    flag = df["equal_to_documented"].astype(str)
    checked = df[flag.isin(["True", "False"])]
    return bool(len(checked) > 0 and (checked["equal_to_documented"].astype(str) == "True").all())
