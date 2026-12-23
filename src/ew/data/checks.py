"""Completeness check of the built stores against the raw files (steps D1 to D4, gate G1).

Ported from _archive/scripts/check_store_complete.py. For every table and every day:
  * core readings: the PC-days of every raw core_readings_daily pull and of the four core tables of the uniform fleet
    pull, keyed exactly as the store keys them (build_store.unify), against the store's PC-days;
  * every built extra table: rows per day in the raw files against the store;
  * tickets: distinct ticket numbers per opened day and per opened ISO week in all raw ServiceNow files against the
    store, and per created day against the API counts saved by earlier prompts (read only, under _archive/).
Every differing day is listed in store_differences.csv; the full tables in store_check_*.csv. The pass rule (D1 to D4)
is: no difference except the ones listed in configs/data.yaml gate.known_ticket_differences (+36 tickets on 24 Oct).
Raw files, the 25 Oct stores and the archived API counts are only read.
"""

from __future__ import annotations

import glob
import gzip
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ew.core import config, paths
from ew.data import build_store as BS

_GATE = config.load_section("data")["gate"]


def _tmp(out: Path) -> Path:
    return out / "_tmp"


def core(con, fleet: Path, raw: Path) -> pd.DataFrame:
    """Raw PC-days (keyed as the store keys them) against the store's PC-days, per day."""
    rd = lambda fl: (f"SELECT lower(trim(computer_name)) AS n, CAST(substr(load_date, 1, 10) AS DATE) AS d FROM read_json({fl}, "  # noqa: E731
                     "format='newline_delimited', columns={'computer_name': 'VARCHAR', 'load_date': 'VARCHAR'}, ignore_errors=true) "
                     "WHERE computer_name IS NOT NULL AND trim(computer_name) != '' "
                     "AND TRY_CAST(substr(load_date, 1, 10) AS DATE) IS NOT NULL")
    core_f = sorted(glob.glob(str(raw / "orion" / "core_readings_daily" / "*" / "*.jsonl.gz")))
    uni = [f for t in _GATE["core_tables"] for f in glob.glob(str(raw / "orion" / t / "*" / "fleet_uniform.jsonl.gz"))]
    base = pd.read_parquet(fleet / "pcs_base.parquet", columns=["pc_key", "host", "ambiguous"])
    nk = BS.unify(BS.namemap(con, core_f), base)                 # history names: unified as the store builder does
    nu = BS.namemap(con, uni)                                    # uniform-pull names: their own full-name key
    con.register("NKU", nu[["n", "k"]])
    con.register("NKH", nk[["n", "k"]])
    con.execute(f"""CREATE OR REPLACE TABLE RAWK AS
        SELECT DISTINCT NKH.k AS k, x.d FROM ({rd(core_f)}) x JOIN NKH USING (n)
        UNION SELECT DISTINCT NKU.k AS k, x.d FROM ({rd(uni)}) x JOIN NKU USING (n)""")
    st = sorted(glob.glob(str(fleet / "telemetry" / "*.parquet")))
    con.execute(f"CREATE OR REPLACE TABLE ST AS SELECT DISTINCT pc_key AS k, CAST(date AS DATE) AS d FROM read_parquet({st})")
    d = con.execute("""SELECT coalesce(r.d, s.d) AS day, count(r.k) AS raw_pc_days, count(s.k) AS store_pc_days,
                              count(*) FILTER (WHERE s.k IS NULL) AS raw_missing_from_store,
                              count(*) FILTER (WHERE r.k IS NULL) AS store_without_raw
                       FROM RAWK r FULL OUTER JOIN ST s ON r.k = s.k AND r.d = s.d GROUP BY 1 ORDER BY 1""").df()
    d.insert(0, "table", "core readings (15)")
    return d


def extras(con, fleet: Path, raw: Path) -> pd.DataFrame:
    """Rows per day of every extra table: raw files against the store."""
    out = []
    for d in sorted((fleet / "extra").glob("*__*")):
        pull, tab = d.name.split("__")
        files = sorted(glob.glob(str(raw / "orion" / tab / "*" / f"{pull}.jsonl.gz")))
        if not files:
            continue
        with gzip.open(files[0], "rt") as fh:
            cols = list(json.loads(fh.readline()).keys())
        per = "wk" if "wk" in cols else "day"
        sper = "week" if per == "wk" else "CAST(date AS VARCHAR)"
        r = con.execute(f"""SELECT substr(CAST({per} AS VARCHAR), 1, 10) AS day, count(*) AS raw_rows FROM read_json({files},
                            format='newline_delimited', columns={{'{per}': 'VARCHAR'}}, ignore_errors=true) GROUP BY 1""").df()
        s = con.execute(f"SELECT substr({sper}, 1, 10) AS day, count(*) AS store_rows FROM read_parquet('{d}/*.parquet') GROUP BY 1").df()
        m = r.merge(s, on="day", how="outer").fillna(0)
        m.insert(0, "table", f"{tab} [{pull}]")
        out.append(m)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["table", "day", "raw_rows", "store_rows"])


def api_counts(root: Path) -> Dict[str, Tuple[int, str]]:
    """Per created day: (ServiceNow API count, the prompt that saved it), from the archived files named in the config."""
    api: Dict[str, Tuple[int, str]] = {}
    files = [root / f for f in _GATE["api_count_files"]]
    for f in files:
        if not f.is_file():
            continue
        if f.name == "state_snow_history.json":
            for v in json.loads(f.read_text())["snow"].values():
                for d_, n in (v.get("api_totals") or {}).items():
                    api[d_] = (int(n), "Prompt 11b")
        elif f.name == "ticket_completeness.json":
            for d_, v in json.loads(f.read_text())["per_day"].items():
                if v.get("api_total") is not None:
                    api[d_] = (int(v["api_total"]), "Prompt 11d2")
        elif f.name == "all_results.csv":
            ar = pd.read_csv(f, low_memory=False)
            for x in ar[(ar["prompt"].astype(str) == "Prompt D3") & (ar["study"] == "D3 check: ServiceNow per-day count")].itertuples():
                m = re.search(r"rows written=(\d+)", str(x.setting_and_value))
                if m:
                    api[str(x.what_was_tried)] = (int(m.group(1)) - int(float(x.score)), "Prompt D3")
        elif f.name == "tickets_api_counts.csv":
            for x in pd.read_csv(f).itertuples():
                if str(x.day) not in api and pd.notna(x.api_total):
                    api[str(x.day)] = (int(x.api_total), "Prompt D4")
    return api


def tickets(con, tdir: Path, raw: Path, root: Path):
    """Tickets per opened day, per opened week, and per created day against the API counts."""
    files = sorted(glob.glob(str(raw / "snow" / "incidents" / "*" / "*.jsonl.gz")))
    r = con.execute(f"""SELECT number, min(substr(opened_at, 1, 10)) AS od, min(substr(sys_created_on, 1, 10)) AS cd
                        FROM read_json({files}, format='newline_delimited',
                        columns={{'number': 'VARCHAR', 'opened_at': 'VARCHAR', 'sys_created_on': 'VARCHAR'}}, ignore_errors=true)
                        GROUP BY 1""").df()
    st = sorted(glob.glob(str(tdir / "2026-W*.parquet")))
    s = con.execute(f"SELECT number, substr(CAST(opened_at AS VARCHAR), 1, 10) AS od, "
                    f"substr(CAST(sys_created_on AS VARCHAR), 1, 10) AS cd FROM read_parquet({st})").df()
    rd = r.groupby("od")["number"].nunique().rename("raw_tickets")
    sd = s.groupby("od")["number"].nunique().rename("store_tickets")
    day = pd.concat([rd, sd], axis=1).fillna(0).reset_index().rename(columns={"index": "day", "od": "day"})
    day["missing_from_store"] = day["raw_tickets"] - day["store_tickets"]
    wk = lambda x: pd.to_datetime(x, errors="coerce").dt.strftime("%G-W%V")  # noqa: E731
    r["w"], s["w"] = wk(r["od"]), wk(s["od"])
    week = pd.concat([r.groupby("w")["number"].nunique().rename("raw_tickets"),
                      s.groupby("w")["number"].nunique().rename("store_tickets")], axis=1).fillna(0).reset_index()
    week["missing_from_store"] = week["raw_tickets"] - week["store_tickets"]
    api = api_counts(root)
    cday = pd.concat([r.groupby("cd")["number"].nunique().rename("raw_tickets"),
                      s.groupby("cd")["number"].nunique().rename("store_tickets")], axis=1).fillna(0).reset_index()
    cday = cday.rename(columns={cday.columns[0]: "created_day"})
    cday["api_count"] = cday["created_day"].map(lambda x: api.get(x, (None, ""))[0])
    cday["api_checked_by"] = cday["created_day"].map(lambda x: api.get(x, (None, "no saved check"))[1])
    return day, week, cday


def differences(c: pd.DataFrame, e: pd.DataFrame, td: pd.DataFrame, tw: pd.DataFrame, tc: pd.DataFrame) -> pd.DataFrame:
    """Every differing day of every table, largest first."""
    diff = []
    for r in c.itertuples():
        if r.raw_missing_from_store or r.store_without_raw:
            diff.append(("core readings (15)", str(r.day), "raw PC-days missing from the store", int(r.raw_missing_from_store), int(r.store_without_raw)))
    for r in e.itertuples():
        if r.raw_rows != r.store_rows:
            diff.append((r.table, str(r.day), "rows raw - store", int(r.raw_rows - r.store_rows), 0))
    for r in td.itertuples():
        if r.missing_from_store:
            diff.append(("tickets (opened day)", str(r.day), "raw tickets missing from the store", int(r.missing_from_store), 0))
    for r in tw.itertuples():
        if r.missing_from_store:
            diff.append(("tickets (opened week)", str(r.w), "raw tickets missing from the store", int(r.missing_from_store), 0))
    for r in tc.itertuples():
        if pd.notna(r.api_count) and r.raw_tickets != r.api_count:
            diff.append(("tickets (created day) vs API", str(r.created_day), f"raw - API ({r.api_checked_by})", int(r.raw_tickets - r.api_count), 0))
        elif pd.isna(r.api_count) and r.created_day >= "2026-02-01":
            diff.append(("tickets (created day) vs API", str(r.created_day), "no saved API count", 0, 0))
    D = pd.DataFrame(diff, columns=["table", "day", "what", "difference", "store_without_raw"])
    return D.reindex(D["difference"].abs().sort_values(ascending=False).index).reset_index(drop=True)


def unexplained(D: pd.DataFrame) -> pd.DataFrame:
    """Differences that are not one of the known ones (configs/data.yaml gate.known_ticket_differences)."""
    if D.empty:
        return D
    known = {(k["day"], int(k["difference"])) for k in _GATE["known_ticket_differences"]}
    is_known = (D["table"] == "tickets (created day) vs API") & (D["store_without_raw"] == 0) & \
        pd.Series([(d, int(x)) in known for d, x in zip(D["day"], D["difference"])], index=D.index)
    return D[~is_known].reset_index(drop=True)


def run_checks(out_dir: Path, fleet: Optional[Path] = None, tickets_dir: Optional[Path] = None, raw: Optional[Path] = None,
               root: Optional[Path] = None, log=print) -> Dict[str, Any]:
    """Run D1 to D4. Writes store_check_*.csv and store_differences.csv into out_dir and returns the summary."""
    fleet = fleet or paths.get_fleet_store()
    tickets_dir = tickets_dir or paths.get_ticket_store()
    raw = raw or paths.get_raw_dir()
    root = root or paths.get_root()
    out_dir.mkdir(parents=True, exist_ok=True)
    con = BS.connect(_tmp(out_dir))
    c = core(con, fleet, raw)
    c.to_csv(out_dir / "store_check_core.csv", index=False)
    log(f"core readings: {len(c)} days compared")
    e = extras(con, fleet, raw)
    e.to_csv(out_dir / "store_check_extras.csv", index=False)
    td, tw, tc = tickets(con, tickets_dir, raw, root)
    td.to_csv(out_dir / "store_check_tickets_day.csv", index=False)
    tw.to_csv(out_dir / "store_check_tickets_week.csv", index=False)
    tc.to_csv(out_dir / "store_check_tickets_api.csv", index=False)
    con.close()
    D = differences(c, e, td, tw, tc)
    D.to_csv(out_dir / "store_differences.csv", index=False)
    bad = unexplained(D)
    bad.to_csv(out_dir / "store_differences_unexplained.csv", index=False)
    return {"days_compared_core": int(len(c)), "extra_table_days": int(len(e)), "ticket_days": int(len(td)),
            "differences": int(len(D)), "unexplained_differences": int(len(bad)),
            "known_differences": [d for d in D.to_dict(orient="records") if d not in bad.to_dict(orient="records")],
            "store_pc_days": int(c["store_pc_days"].sum()), "raw_pc_days": int(c["raw_pc_days"].sum()),
            "store_tickets": int(td["store_tickets"].sum()), "raw_tickets": int(td["raw_tickets"].sum()),
            "passed": bool(len(bad) == 0)}
