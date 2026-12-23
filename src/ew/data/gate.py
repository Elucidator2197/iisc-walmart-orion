"""The data gate (D7): `python -m ew run data --gate` writes data/_build/data_gate.json with the status of D1 to D6.

Later layers (cases, frame, provider) call require_passed() and refuse to start when the file is missing or failed.
Steps (PLAN 2.10): D1 telemetry store, D2 registry, D3 ticket store, D4 extra tables, D5 cleaning, D6 EDA. D1, D3 and D4
use the completeness check against the raw files (ew.data.checks); the stores themselves are read only and are never
rebuilt here (the --rebuild flag exists but is not used by AG3). Settings: configs/data.yaml (store.expected, gate).
"""

from __future__ import annotations

import glob
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
import pyarrow.parquet as pq

from ew.cases import folds as FO
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str

_DATA = config.load_section("data")
_EXP = _DATA["store"]["expected"]


class GateError(RuntimeError):
    """Raised when the data gate is missing or failed."""


def store_identity() -> str:
    """Hash of the two store build records: what the gate result is valid for."""
    parts = []
    for p in (paths.get_fleet_store() / "_build.json", paths.get_ticket_store() / "_build.json"):
        parts.append(sha256_file(p) if p.is_file() else "missing")
    return sha256_str(canonical_json(parts))


def require_passed() -> Dict[str, Any]:
    """Return the gate record if data_gate.json exists and passed; otherwise raise GateError."""
    p = paths.get_data_gate_path()
    if not p.is_file():
        raise GateError(f"{p.name} is missing: run `python -m ew run data --gate` first; later layers refuse to start")
    rec = json.loads(p.read_text(encoding="utf-8"))
    if not rec.get("passed"):
        failed = [k for k, v in rec.get("steps", {}).items() if not v.get("passed")]
        raise GateError(f"the data gate failed ({', '.join(failed) or 'no detail'}); later layers refuse to start")
    return rec


def _parquet_rows(files) -> int:
    return int(sum(pq.ParquetFile(f).metadata.num_rows for f in files))


def d1_telemetry(chk: Dict[str, Any]) -> Dict[str, Any]:
    files = sorted(glob.glob(str(paths.get_fleet_store() / "telemetry" / "*.parquet")))
    rows = _parquet_rows(files)
    core_diffs = int(chk.get("core_differences", 0))
    d = {"weeks": len(files), "rows": rows, "expected_weeks": _EXP["telemetry_weeks"], "expected_rows": _EXP["telemetry_rows"],
         "raw_vs_store_core_differences": core_diffs}
    d["passed"] = bool(len(files) == _EXP["telemetry_weeks"] and rows == _EXP["telemetry_rows"] and core_diffs == 0)
    return d


def d2_registry() -> Dict[str, Any]:
    import duckdb
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population"])
    files = FO.readable_files(sorted(glob.glob(str(paths.get_fleet_store() / "telemetry" / "*.parquet"))))        # STEP 3C: no content of a locked week is read
    con = duckdb.connect()
    con.register("R", reg[["pc_key"]])
    missing = con.execute(f"SELECT count(*) FROM (SELECT DISTINCT pc_key FROM read_parquet({files})) t "
                          f"LEFT JOIN R USING (pc_key) WHERE R.pc_key IS NULL").fetchone()[0]
    con.close()
    groups = reg["exclusion"].value_counts()
    d = {"pcs": int(len(reg)), "expected_pcs": _EXP["pcs"], "unique_pc_keys": int(reg["pc_key"].nunique()),
         "telemetry_pcs_not_in_registry": int(missing), "groups_sum": int(groups.sum()),
         "in_population": int(reg["in_population"].sum())}
    d["passed"] = bool(d["pcs"] == _EXP["pcs"] and d["unique_pc_keys"] == d["pcs"] and missing == 0 and d["groups_sum"] == d["pcs"])
    return d


def d3_tickets(chk: Dict[str, Any]) -> Dict[str, Any]:
    tdir = paths.get_ticket_store()
    files = sorted(tdir.glob("2026-W*.parquet"))
    n = _parquet_rows(files)
    lab_rows = _parquet_rows(sorted((tdir / "labels").glob("2026-W*.parquet")))
    lk = pd.read_parquet(tdir / "ticket_links.parquet", columns=["number", "pc_key_fleet", "link_fleet"]).drop_duplicates("number")
    rules = {k: int(v) for k, v in lk["link_fleet"].value_counts().items() if k != "none"}
    first = last = None
    readable = FO.readable_files(files)                               # STEP 3C: the last ticket date is that of the last readable week; a locked week's file is not opened
    for f in (readable[0], readable[-1]):
        s = pd.read_parquet(f, columns=["opened_at_ts"])["opened_at_ts"]
        first = str(s.min().date()) if f == readable[0] else first
        last = str(s.max().date()) if f == readable[-1] else last
    d = {"tickets": n, "expected_tickets": _EXP["tickets"], "label_rows": lab_rows, "expected_label_rows": _EXP["tickets_with_two_label_versions"],
         "link_rules": rules, "expected_link_rules": dict(_EXP["link_rules"]),
         "linked_in_total": int(sum(rules.values())), "expected_linked_in_total": _EXP["linked_in_total"],
         "first_opened": first, "last_opened": last,
         "ticket_check_unexplained_differences": int(chk.get("unexplained_differences", -1))}
    d["passed"] = bool(n == _EXP["tickets"] and lab_rows == _EXP["tickets_with_two_label_versions"] and rules == dict(_EXP["link_rules"]) and d["linked_in_total"] == _EXP["linked_in_total"]
                       and d["ticket_check_unexplained_differences"] == 0)
    return d


def d4_extras(chk: Dict[str, Any]) -> Dict[str, Any]:
    tables = sorted(p.name for p in (paths.get_fleet_store() / "extra").glob("*__*"))
    d = {"extra_tables": len(tables), "expected_extra_tables": 21, "raw_vs_store_extra_differences": int(chk.get("extra_differences", 0))}
    d["passed"] = bool(len(tables) == d["expected_extra_tables"] and d["raw_vs_store_extra_differences"] == 0)
    return d


def d5_cleaning() -> Dict[str, Any]:
    from ew.data import cleaning
    df = cleaning.run_cleaning(log=lambda *a: None)
    return {"rules": int(len(df)), "log": str(paths.get_cleaning_log_path()), "passed": bool(cleaning.cleaning_passed(df))}


def d6_eda() -> Dict[str, Any]:
    out = paths.get_eda_dir()
    readme = out / "README.md"
    listed = []
    if readme.is_file():
        for line in readme.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and not line.startswith("| file") and not line.startswith("|---"):
                name = line.split("|")[1].strip()
                if name:
                    listed.append(name)
    missing = [n for n in listed if not (out / n).is_file()]
    d = {"files_listed": len(listed), "missing_files": missing}
    d["passed"] = bool(readme.is_file() and len(listed) >= int(_DATA["eda"]["outputs"]) and not missing)
    return d


def checks_summary_from_dir(d: Path) -> Dict[str, Any]:
    """Re-evaluate saved check tables (cheap): counts of differences by table and the unexplained ones."""
    from ew.data import checks
    D = pd.read_csv(d / "store_differences.csv") if (d / "store_differences.csv").is_file() else pd.DataFrame(
        columns=["table", "day", "what", "difference", "store_without_raw"])
    bad = checks.unexplained(D)
    return {"differences": int(len(D)), "unexplained_differences": int(len(bad)),
            "core_differences": int(D["table"].eq("core readings (15)").sum()),
            "extra_differences": int((~D["table"].str.startswith("tickets") & ~D["table"].eq("core readings (15)")).sum())}


def run_gate(recompute: bool = True, rebuild: bool = False, checks_dir: Optional[Path] = None, run_eda: bool = True,
             log=print) -> Dict[str, Any]:
    """Run D1 to D6 and write data_gate.json. recompute=False reuses saved check tables in checks_dir."""
    if rebuild:
        raise RuntimeError("--rebuild is not allowed here: the 25 Oct stores are final (AG3 does not rebuild them)")
    t0 = time.time()
    checks_dir = checks_dir or (paths.get_build_dir() / "checks_AG3")
    if recompute:
        from ew.data import checks
        res = checks.run_checks(checks_dir, log=log)
        (checks_dir / "summary.json").write_text(json.dumps({**res, "store_identity": store_identity()}, indent=1, default=str))
    chk = checks_summary_from_dir(checks_dir)
    if run_eda:
        from ew.data import eda
        eda.run_eda(log=log)
    steps = {"D1": d1_telemetry(chk), "D2": d2_registry(), "D3": d3_tickets(chk), "D4": d4_extras(chk),
             "D5": d5_cleaning(), "D6": d6_eda()}
    rec = {"passed": bool(all(s["passed"] for s in steps.values())), "steps": steps, "store_identity": store_identity(),
           "checks_dir": str(checks_dir), "finished": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(time.time() - t0, 1),
           "rebuild": False}
    p = paths.get_data_gate_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    tmp.replace(p)
    return rec
