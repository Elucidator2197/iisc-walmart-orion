"""After the ticket pull: a NEW ticket store version from the current store and the refresh files (written in the planning step, NOT run there).

The merge rule (one place: `newest`): for each ticket number the row with the NEWEST sys_updated_on across the current store and the refresh files wins; on equal sys_updated_on the later
source wins (the refresh over the store, a later refresh folder over an earlier one); a missing sys_updated_on is older than any date. The current store (the active one, `paths.ticket_store`) is never
changed: the new version is written to data/store/tickets_refresh_vpn1 (`--out` to change), unchanged week files are copied, and only the ISO weeks that hold a refreshed ticket (by the
opened day of the winning row, or by the week the ticket is in today) are rebuilt with ew.data.build_tickets.build_ticket_store, which gives them the same labels and links
(issue type, resolution, device health, the four link rules, pc_key_v5 and ticket_links.parquet) as the 25 Oct store. Then population P is rebuilt on the new version
(ew.issue_b.population.build with the ticket store pointed at the new version), the old and the new version are compared (docs/build_log/TICKET_REFRESH_COMPARE.md/.csv) and
ticket_hours, report_tables and time_bands are run on the new version into docs/build_log/ISSUE_B_*_refresh.md/.csv.

  python -m ew.vpn rebuild-tickets          (after the pull; takes about 40-90 minutes; needs about 3 GB of disk for the new version)
"""

from __future__ import annotations

import gzip
import json
import shutil
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

import pandas as pd
import pyarrow.parquet as pq

DERIVED = ["source_week", "opened_at_ts", "linked_host", "ci_host", "link_match", "linked", "issue_type", "resolution", "is_device_health", "pc_key_v4", "pc_key_v5", "link_v5"]


# ---------------------------------------------------------------------------------------------------------------- the merge rule

def newest(df: pd.DataFrame) -> pd.DataFrame:
    """One row per ticket number: the newest sys_updated_on wins; ties go to the higher `_src` (the later source); a missing sys_updated_on counts as the oldest. `df` needs the columns
    number, sys_updated_on and _src; the order of the rows does not matter. Returns the winners with their `_src`."""
    d = df.copy()
    d["_upd"] = pd.to_datetime(d["sys_updated_on"], errors="coerce")
    d = d.sort_values(["number", "_upd", "_src"], kind="mergesort", na_position="first")
    return d.drop_duplicates("number", keep="last").drop(columns="_upd").reset_index(drop=True)


def merge_newest(current: pd.DataFrame, refreshes: List[pd.DataFrame]) -> pd.DataFrame:
    """The current store rows (_src 0) and the refresh frames (_src 1, 2, ...): one row per number by `newest`. Columns: those of `current` first, then any new ones."""
    frames = [current.assign(_src=0)] + [r.assign(_src=i + 1) for i, r in enumerate(refreshes)]
    cols = list(current.columns) + [c for f in frames[1:] for c in f.columns if c not in current.columns and c != "_src"]
    allf = pd.concat(frames, ignore_index=True)
    out = newest(allf)
    for c in cols:
        if c not in out.columns:
            out[c] = None
    return out[cols + ["_src"]]


def iso_week_of(day: str) -> str:
    s = pd.Timestamp(str(day)[:10])
    y, w, _ = s.isocalendar()
    return f"{y}-W{w:02d}"


# ---------------------------------------------------------------------------------------------------------------- planning (indexes only)

def refresh_files(dirs: List[Path]) -> List[Tuple[int, Path]]:
    """[(source index from 1, day file)] in folder order (a later folder is a later source)."""
    out = []
    for i, d in enumerate(dirs, start=1):
        out += [(i, p) for p in sorted(Path(d).glob("*.jsonl.gz"))]
    return out


def iter_refresh(files: List[Tuple[int, Path]], fields: Optional[List[str]] = None) -> Iterable[Tuple[int, Dict[str, Any]]]:
    for src, p in files:
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    yield src, ({k: r.get(k) for k in fields} if fields else r)


def refresh_index(files: List[Tuple[int, Path]]) -> pd.DataFrame:
    """number, opened_at, sys_updated_on, _src of every refresh row (three small columns; the rows themselves are read again per week)."""
    rows = [{"number": str(r.get("number")), "opened_at": r.get("opened_at"), "sys_updated_on": r.get("sys_updated_on"), "_src": s} for s, r in iter_refresh(files, ["number", "opened_at", "sys_updated_on"])]
    return pd.DataFrame(rows, columns=["number", "opened_at", "sys_updated_on", "_src"])


def store_index(store_dir: Path, numbers: Optional[Set[str]] = None) -> pd.DataFrame:
    """number, opened_at_ts, sys_updated_on, week (the week file it is in) of the store rows (only the given numbers when a set is given)."""
    parts = []
    for f in sorted(Path(store_dir).glob("2026-W*.parquet")):
        t = pq.read_table(f, columns=["number", "opened_at_ts", "sys_updated_on"]).to_pandas()
        t["week"] = f.stem
        if numbers is not None:
            t = t[t["number"].isin(numbers)]
        parts.append(t)
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["number", "opened_at_ts", "sys_updated_on", "week"])
    out["_src"] = 0
    return out


def plan(store_dir: Path, dirs: List[Path]) -> Dict[str, Any]:
    """Which week files change: the winner of every refresh ticket number, its week, and the weeks of the old copies. Reads only indexes."""
    files = refresh_files(dirs)
    ri = refresh_index(files)
    ri["week"] = [iso_week_of(o) if o else "unknown" for o in ri["opened_at"]]
    si = store_index(store_dir, set(ri["number"]))
    both = pd.concat([si.rename(columns={"opened_at_ts": "opened_at"}).assign(opened_at=lambda d: d["opened_at"].astype(str)), ri], ignore_index=True)
    win = newest(both)                      # a winning refresh row sits in the week of its own opened day, a winning store row stays in its file
    new_week = win.set_index("number")["week"].to_dict()
    src_of = win.set_index("number")["_src"].to_dict()
    old_weeks = set(si["week"])
    new_weeks = set(new_week.values())
    affected = sorted(w for w in (old_weeks | new_weeks) if w != "unknown")
    return {"winners": win, "new_week": new_week, "src_of": src_of, "affected_weeks": affected, "refresh_rows": int(len(ri)), "refresh_numbers": int(ri["number"].nunique()),
            "numbers_from_refresh": int((win["_src"] > 0).sum()), "numbers_kept_from_store": int((win["_src"] == 0).sum()), "files": files}


# ---------------------------------------------------------------------------------------------------------------- building the new version

def raw_columns(store_dir: Path) -> List[str]:
    cols = pq.ParquetFile(sorted(Path(store_dir).glob("2026-W*.parquet"))[0]).schema_arrow.names
    return [c for c in cols if c not in DERIVED]


def week_rows(store_dir: Path, pl: Dict[str, Any], week: str, raw_cols: List[str]) -> pd.DataFrame:
    """The winning raw rows (columns of the raw tickets only, strings) whose new week is `week`: store rows that stay, refresh rows that won."""
    nw, src_of = pl["new_week"], pl["src_of"]
    want_store = {n for n, w in nw.items() if w == week and src_of[n] == 0}
    want_ref = {n for n, w in nw.items() if w == week and src_of[n] > 0}
    parts: List[pd.DataFrame] = []
    if want_store:
        for f in sorted(Path(store_dir).glob("2026-W*.parquet")):
            t = pq.read_table(f, columns=raw_cols).to_pandas()
            t = t[t["number"].isin(want_store)]
            if len(t):
                parts.append(t.assign(_src=0))
    if want_ref:
        best: Dict[str, Tuple[pd.Timestamp, int, Dict[str, Any]]] = {}
        for src, r in iter_refresh(pl["files"]):
            n = str(r.get("number"))
            if n in want_ref:
                u = pd.to_datetime(r.get("sys_updated_on"), errors="coerce")
                key = (u if not pd.isna(u) else pd.Timestamp.min, src)
                if n not in best or key >= (best[n][0], best[n][1]):
                    best[n] = (key[0], key[1], r)
        parts.append(pd.DataFrame([b[2] for b in best.values()]).reindex(columns=raw_cols).astype("string").assign(_src=1))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=raw_cols + ["_src"])


def write_raw_week(root: Path, week: str, df: pd.DataFrame, raw_cols: List[str]) -> Path:
    """<root>/incidents/<week>/merged.jsonl.gz: one JSON object per ticket (null for a missing value), the raw columns only."""
    d = Path(root) / "incidents" / week
    d.mkdir(parents=True, exist_ok=True)
    p = d / "merged.jsonl.gz"
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        for rec in df[raw_cols].astype(object).where(df[raw_cols].notna(), None).to_dict(orient="records"):
            fh.write(json.dumps(rec, default=str) + "\n")
    return p


def assemble(current_dir: Path, rebuilt_dir: Path, out_dir: Path, affected: List[str], old_numbers_of_affected: Set[str]) -> Dict[str, Any]:
    """New version = unchanged week files and labels copied from the current store + rebuilt week files and labels + ticket_links (old links of the unchanged weeks, new links of the rebuilt weeks)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "labels").mkdir(exist_ok=True)
    copied, rebuilt = [], []
    for f in sorted(Path(current_dir).glob("2026-W*.parquet")):
        if f.stem in affected:
            continue
        shutil.copy2(f, out_dir / f.name)
        lab = Path(current_dir) / "labels" / f.name
        if lab.exists():
            shutil.copy2(lab, out_dir / "labels" / f.name)
        copied.append(f.stem)
    for f in sorted(Path(rebuilt_dir).glob("2026-W*.parquet")):
        shutil.copy2(f, out_dir / f.name)
        lab = Path(rebuilt_dir) / "labels" / f.name
        if lab.exists():
            shutil.copy2(lab, out_dir / "labels" / f.name)
        rebuilt.append(f.stem)
    old = pd.read_parquet(Path(current_dir) / "ticket_links.parquet")
    new = pd.read_parquet(Path(rebuilt_dir) / "ticket_links.parquet")
    keep = old[~old["number"].isin(old_numbers_of_affected | set(new["number"]))]
    links = pd.concat([keep, new], ignore_index=True)
    links.to_parquet(out_dir / "ticket_links.parquet", index=False)
    for extra in ("_by_folder",):
        shutil.rmtree(Path(rebuilt_dir) / extra, ignore_errors=True)
    rec_old = json.loads((Path(current_dir) / "_build.json").read_text()) if (Path(current_dir) / "_build.json").exists() else {"weeks": {}}
    rec_new = json.loads((Path(rebuilt_dir) / "_build.json").read_text()) if (Path(rebuilt_dir) / "_build.json").exists() else {"weeks": {}}
    rec = {"weeks": {**{w: v for w, v in rec_old.get("weeks", {}).items() if w not in affected}, **rec_new.get("weeks", {})}, "links": links["link_fleet"].value_counts().to_dict() if "link_fleet" in links else {},
           "refresh": {"weeks_copied": copied, "weeks_rebuilt": rebuilt, "built": time.strftime("%Y-%m-%d %H:%M:%S")}}
    (out_dir / "_build.json").write_text(json.dumps(rec, indent=1))
    return rec["refresh"]


def build_new_store(current_dir: Path, refresh_dirs: List[Path], out_dir: Path, registry: pd.DataFrame, log: Callable[..., None] = print) -> Dict[str, Any]:
    """The whole new version. Refuses to write over an existing out_dir; the current store is only read."""
    from ew.data import build_tickets as BT
    current_dir, out_dir = Path(current_dir), Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit(f"{out_dir} exists and is not empty: refusing to write over it")
    pl = plan(current_dir, refresh_dirs)
    log(f"refresh rows {pl['refresh_rows']:,} ({pl['refresh_numbers']:,} numbers); winners from the refresh {pl['numbers_from_refresh']:,}, kept from the store {pl['numbers_kept_from_store']:,}; weeks rebuilt {pl['affected_weeks']}")
    cols = list(pq.ParquetFile(sorted(current_dir.glob("2026-W*.parquet"))[0]).schema_arrow.names)
    rc = raw_columns(current_dir)
    tmp = out_dir.parent / (out_dir.name + "_work")
    old_numbers: Set[str] = set()
    for w in pl["affected_weeks"]:
        f = current_dir / f"{w}.parquet"
        if f.exists():
            old_numbers |= set(pq.read_table(f, columns=["number"]).to_pandas()["number"])
    for w in pl["affected_weeks"]:
        df = week_rows(current_dir, pl, w, rc)
        log(f"{w}: {len(df):,} tickets to rebuild")
        if len(df):
            write_raw_week(tmp / "raw", w, df, rc)
    # every ticket of an affected week that did not change must be in the rebuilt weeks too: week_rows takes the winners of the refresh numbers only, so add the untouched store rows
    for w in pl["affected_weeks"]:
        f = current_dir / f"{w}.parquet"
        if not f.exists():
            continue
        t = pq.read_table(f, columns=rc).to_pandas()
        t = t[~t["number"].isin(set(pl["new_week"]))]
        if len(t):
            p = tmp / "raw" / "incidents" / w / "untouched.jsonl.gz"
            p.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(p, "wt", encoding="utf-8") as fh:
                for rec in t.astype(object).where(t.notna(), None).to_dict(orient="records"):
                    fh.write(json.dumps(rec, default=str) + "\n")
    rebuilt = tmp / "rebuilt"
    BT.build_ticket_store(tmp / "raw", rebuilt, registry, refresh_from="1900-01-01", ref_columns=cols, log=log)
    info = assemble(current_dir, rebuilt, out_dir, pl["affected_weeks"], old_numbers)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"plan": {k: v for k, v in pl.items() if k not in ("winners", "files", "new_week", "src_of")}, **info}


def run(out: Optional[str] = None, reports_only: bool = False) -> Dict[str, Any]:
    """The command `python -m ew.vpn rebuild-tickets`: merge, build the new version, population P, comparison, Issue B tables on the new version. Stops (does nothing) when the refresh is missing.
    The base and the 'old' version of the comparison is the ACTIVE store (`paths.get_ticket_store()`, configs/project.yaml `paths.ticket_store`); the new version goes to `out`, default
    data/store/tickets_refresh_<today>, and the command refuses an existing folder. Switch to it by changing the config key. `reports_only` skips the store build (the folder `out` exists) and runs
    population, comparison and the Issue B tables again, against the active store."""
    import datetime as _dt
    from ew.core import paths
    from ew.vpn import core as K
    from ew.vpn import refresh_compare as RC
    cfg = K.settings()["tickets"]
    dirs = [K.ROOT / cfg["out_root"] / t for t in (cfg["tag"], cfg["topup_tag"]) if (K.ROOT / cfg["out_root"] / t).is_dir()]
    if not dirs:
        raise SystemExit("no refresh folder under data/raw/snow: run the ticket pull first")
    cur = paths.get_ticket_store()
    new = Path(out) if out else cur.parent / f"tickets_refresh_{_dt.date.today():%Y%m%d}"
    registry = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    t0 = time.time()
    if reports_only:
        info = {"weeks_rebuilt": "(store built earlier)"}
    else:
        info = build_new_store(cur, dirs, new, registry)
        print(f"new store written to {new} in {(time.time() - t0) / 60:.0f} min: {info}")
    results = paths.get_results_dir("issue_b").parent / "issue_b_refresh"
    p_new = RC.build_population(new, results / "population")
    p_old = pd.read_parquet(paths.get_results_dir("issue_b") / "population" / "P.parquet")
    weeks = [f"2026-W{w:02d}" for w in range(30, 45)]
    tables = RC.compare_stores(cur, new, weeks, p_old, p_new)
    docs = paths.get_build_log_dir()
    RC.write_compare(tables, docs / "TICKET_REFRESH_COMPARE.md", docs / "TICKET_REFRESH_COMPARE.csv",
                     f"Current store {cur.name} against the new version {new.name}; refresh folders {[d.name for d in dirs]}; merge rule: the newest sys_updated_on of a ticket number wins, a tie goes to the later source. "
                     f"Weeks rebuilt: {info['weeks_rebuilt']}. Weeks W30-W44 are compared. Population P of the new version: a resolved time from {K.settings()['tickets']['resolved_before_new']} on has no usable hours (the old P: from 2026-10-26).")
    status = RC.run_issue_b_refresh(new, p_new, results / "build_log", docs)
    print("Issue B tables on the new version:", status)
    return {"store": str(new), **info, "issue_b": status}
