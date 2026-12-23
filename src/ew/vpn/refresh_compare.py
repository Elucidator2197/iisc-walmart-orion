"""The comparison of the current ticket store with the new version (after the ticket refresh), and the Issue B tables on the new version. Written in the planning step, not run there.

compare_stores: tickets per ISO week and per Saturday window W30-W43 (old, new, difference), tickets gained and lost, resolved_at newly filled / changed / cleared, closed_at the same,
state changes, and the 8-issue tickets and hours per block (population P of the old and the new version). run_issue_b_refresh: population P rebuilt on the new version
(ew.issue_b.population.build with the ticket store pointed at it), then ticket_hours, report_tables and time_bands run in this process on the new version with their output folder and the
population pointed at the new version; their files are copied to docs/build_log/ISSUE_B_<name>_refresh.md and .csv. Neither the current store nor results/issue_b is written.
"""

from __future__ import annotations

import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Dict, List, Optional

import numpy as np
import pandas as pd

BLOCKS = {"train W22-W31": (22, 31), "validation W32-W36": (32, 36), "test W37-W41": (37, 41), "live W42-W43": (42, 43)}
COLS = ["number", "opened_at_ts", "resolved_at", "closed_at", "state"]
REPORTS = ["ISSUE_B_TICKET_HOURS", "ISSUE_B_REPORT_TABLES", "ISSUE_B_TIME_BANDS"]


def read_store(store_dir: Path, weeks: List[str]) -> pd.DataFrame:
    parts = []
    for w in weeks:
        f = Path(store_dir) / f"{w}.parquet"
        if f.exists():
            t = pd.read_parquet(f, columns=COLS)
            t["week_file"] = w
            parts.append(t)
    d = pd.concat(parts, ignore_index=True)
    for c in ("resolved_at", "closed_at", "state"):
        d[c] = d[c].astype("string").replace("", pd.NA)
    return d


def saturday_window(ts: pd.Series) -> pd.Series:
    day = pd.to_datetime(ts).dt.normalize()
    sat = day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")
    return sat.dt.isocalendar().week.astype("Int64").map(lambda w: f"W{w:02d}" if pd.notna(w) else "")


def field_changes(old: pd.DataFrame, new: pd.DataFrame, col: str) -> Dict[str, int]:
    j = old[["number", col]].merge(new[["number", col]], on="number", suffixes=("_old", "_new"))
    a, b = j[f"{col}_old"], j[f"{col}_new"]
    return {f"{col} newly filled": int((a.isna() & b.notna()).sum()), f"{col} changed": int((a.notna() & b.notna() & (a != b)).sum()), f"{col} cleared": int((a.notna() & b.isna()).sum()),
            f"{col} unchanged": int(((a == b) | (a.isna() & b.isna())).sum())}


def compare_stores(old_dir: Path, new_dir: Path, weeks: List[str], p_old: pd.DataFrame, p_new: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    old, new = read_store(old_dir, weeks), read_store(new_dir, weeks)
    out: Dict[str, pd.DataFrame] = {}
    iso = lambda d: pd.to_datetime(d["opened_at_ts"]).dt.isocalendar()
    pw = lambda d: (iso(d)["year"].astype(str) + "-W" + iso(d)["week"].astype(str).str.zfill(2))
    wk = pd.DataFrame({"old": pw(old).value_counts(), "new": pw(new).value_counts()}).fillna(0).astype(int)
    wk["difference"] = wk["new"] - wk["old"]
    out["tickets per ISO week of opening"] = wk.rename_axis("week").reset_index()
    sw = pd.DataFrame({"old": saturday_window(old["opened_at_ts"]).value_counts(), "new": saturday_window(new["opened_at_ts"]).value_counts()}).fillna(0).astype(int)
    sw["difference"] = sw["new"] - sw["old"]
    out["tickets per Saturday window"] = sw.rename_axis("Saturday week").reset_index()
    o, n = set(old["number"]), set(new["number"])
    out["gained and lost"] = pd.DataFrame([{"item": "tickets in both", "tickets": len(o & n)}, {"item": "gained (only in the new version)", "tickets": len(n - o)}, {"item": "lost (only in the old version)", "tickets": len(o - n)}])
    ch: Dict[str, int] = {}
    for c in ("resolved_at", "closed_at", "state"):
        ch.update(field_changes(old, new, c))
    out["field changes (tickets in both)"] = pd.DataFrame([{"item": k, "tickets": v} for k, v in ch.items()])
    j = old[["number", "state"]].merge(new[["number", "state"]], on="number", suffixes=("_old", "_new"))
    m = j[j["state_old"].fillna("") != j["state_new"].fillna("")].groupby(["state_old", "state_new"]).size().reset_index(name="tickets").sort_values("tickets", ascending=False)
    out["state changes (old -> new)"] = m
    rows = []
    for b, (a, z) in BLOCKS.items():
        for lab, P in (("old", p_old), ("new", p_new)):
            sat = pd.to_datetime(P["opened"]).dt.normalize()
            sat = sat - pd.to_timedelta((sat.dt.weekday - 5) % 7, unit="D")
            w = sat.dt.isocalendar().week.astype(int)
            x = P[P["any_target"] & w.between(a, z)]
            rows.append({"block": b, "version": lab, "tickets of the 8 issues": len(x), "no resolved time": int(x["resolved"].isna().sum()), "hours (resolved - opened, no cap)": float(np.nansum(x["res_hours"])),
                         "tickets over 7 days": int((x["res_hours"] > 168).sum())})
    d = pd.DataFrame(rows)
    out["8-issue tickets and hours per block"] = d
    return out


def write_compare(tables: Dict[str, pd.DataFrame], md_path: Path, csv_path: Path, intro: str, title: str = "Ticket refresh: current store against the new version") -> None:
    L = [f"# {title}", "", intro, ""]
    flat = []
    for name, t in tables.items():
        L += [f"## {name}", "", "| " + " | ".join(map(str, t.columns)) + " |", "|" + "---|" * len(t.columns)]
        for r in t.itertuples(index=False):
            L.append("| " + " | ".join(f"{v:,.1f}" if isinstance(v, float) else (f"{v:,}" if isinstance(v, (int, np.integer)) else str(v)) for v in r) + " |")
        L.append("")
        flat.append(t.assign(table=name))
    md_path.write_text("\n".join(L) + "\n", encoding="utf-8")
    pd.concat(flat, ignore_index=True).to_csv(csv_path, index=False)


@contextmanager
def pointed_at(store: Path, p_new: Optional[pd.DataFrame] = None, build_log: Optional[Path] = None):
    """Inside the block the ticket store, the Issue B population and the build-log folder are those of the new version (restored afterwards)."""
    from ew.core import paths
    from ew.issue_b import population
    saved = (paths.get_ticket_store, population.load, paths.get_build_log_dir)
    paths.get_ticket_store = lambda: Path(store)
    if p_new is not None:
        population.load = lambda: p_new
    if build_log is not None:
        build_log.mkdir(parents=True, exist_ok=True)
        paths.get_build_log_dir = lambda: Path(build_log)
    try:
        yield
    finally:
        paths.get_ticket_store, population.load, paths.get_build_log_dir = saved


def build_population(store: Path, out_dir: Path, workers: int = 6, log: Callable[..., None] = print, resolved_before: Optional[str] = None) -> pd.DataFrame:
    """Population P of the new version, written to <out_dir>/P.parquet (results/issue_b_refresh/population), never to results/issue_b. `resolved_before` = the day after the last day of the
    ticket pull (configs/vpn_pull.yaml tickets.resolved_before_new): a resolved time from that day on has no usable hours."""
    from ew.issue_b import population
    from ew.vpn import core as K
    with pointed_at(store):
        p, stats = population.build(workers=workers, log=log, resolved_before=resolved_before or K.settings()["tickets"]["resolved_before_new"])
    out_dir.mkdir(parents=True, exist_ok=True)
    p.to_parquet(out_dir / "P.parquet", index=False)
    pd.Series(stats).to_json(out_dir / "population_counts.json")
    return p


VALIDATION_BLOCK = "validation W32-W36"
STALE_ROWS: Dict[str, int] = {}


def saved_row_aware(orig: Callable[[pd.DataFrame], np.ndarray], label: str) -> Callable[[pd.DataFrame], np.ndarray]:
    """readiness() of ticket_hours / report_tables for the NEW tickets (step 10g). The saved validation rows and predictions belong to the old tickets: a validation ticket that the new link puts
    on a PC with enough readings but that has no saved row for its (PC, Saturday) cannot be scored by the saved model rows, and the two tables assert that the scorable tickets equal the tickets
    with a row. Such a ticket is counted as 'not computed' (the 'readiness not computed' column), which keeps the comparison like for like; the number is kept in STALE_ROWS."""
    def f(P: pd.DataFrame) -> np.ndarray:
        from ew.issue_b import frame as FR
        out = orig(P)
        rows = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet", columns=["pc_key", "ref_day"])
        have = set(zip(rows["pc_key"], pd.to_datetime(rows["ref_day"])))
        pcs, sats = P["pc"].to_numpy(), pd.to_datetime(P["sat"]).to_numpy()
        n = 0
        for i in np.flatnonzero((P["block"] == VALIDATION_BLOCK).to_numpy()):
            if out[i] == "scorable" and (pcs[i], pd.Timestamp(sats[i])) not in have:
                out[i] = "not computed"
                n += 1
        STALE_ROWS[label] = n
        return out
    return f


def run_issue_b_refresh(store: Path, p_new: pd.DataFrame, work: Path, docs: Path, log: Callable[..., None] = print) -> Dict[str, str]:
    """ticket_hours, report_tables and time_bands on the new version; each is its own try block (an assertion about the validation rows built on the old store is reported, not fatal)."""
    status: Dict[str, str] = {}
    from ew.issue_b import report_tables as RT_
    from ew.issue_b import ticket_hours as TH_
    saved = (TH_.readiness, RT_.readiness_all)
    TH_.readiness, RT_.readiness_all = saved_row_aware(saved[0], "ticket_hours"), saved_row_aware(saved[1], "report_tables")
    try:
        status.update(_run_issue_b_modules(store, p_new, work, log))
    finally:
        TH_.readiness, RT_.readiness_all = saved
    for name in REPORTS:
        for ext in ("md", "csv"):
            src = work / f"{name}.{ext}"
            if src.exists():
                shutil.copy2(src, docs / f"{name}_refresh.{ext}")
                if ext == "md" and STALE_ROWS:
                    with open(docs / f"{name}_refresh.md", "a", encoding="utf-8") as f:
                        f.write(f"\n*Refresh note: {max(STALE_ROWS.values())} validation tickets are on a PC with enough readings under the new ticket links but have no saved model row (the saved rows belong to the old tickets); "
                                f"they are counted under 'readiness not computed'.*\n")
    return status


def _run_issue_b_modules(store: Path, p_new: pd.DataFrame, work: Path, log: Callable[..., None]) -> Dict[str, str]:
    import importlib
    status: Dict[str, str] = {}
    with pointed_at(store, p_new, work):
        for mod in ("ticket_hours", "report_tables", "time_bands"):
            try:
                importlib.import_module(f"ew.issue_b.{mod}").run()
                status[mod] = "ok"
            except BaseException as e:      # noqa: BLE001
                status[mod] = f"{type(e).__name__}: {str(e)[:300]}"
                log(f"{mod}: {status[mod]}")
    return status
