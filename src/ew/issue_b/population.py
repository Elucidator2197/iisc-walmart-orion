"""Population P of Issue B: tickets tied to a PC by ticket_links, rule conflicts removed, the PC has an Orion reading on a day before the ticket opened.

Rebuilt here from the stores (the same steps as docs/eda/issues/scripts/01 and 02) and checked against the EDA: the size of P and the per-week ticket counts of the
8 issues must equal docs/eda/issues/T1_funnel.csv and T3a_weekly_counts.csv, otherwise the build stops. Each ticket also gets one flag per target issue and per
excluded hardware issue, from the unchanged rules of docs/eda/issues/scripts/issue_rules.py. Nothing here holds a ticket number, a title or a PC name: the PC is its salted key.
"""

from __future__ import annotations

import glob
import importlib.util
import re
from multiprocessing import Pool
from typing import Any, Dict, List, Tuple

import pandas as pd

from ew.cases import link as K
from ew.core import config, paths
from ew.core.privacy import key as pc_key

_LT = None
_TOKEN = None
_JUNK: set = set()


def _init_link() -> None:
    """Pool initialiser: the lookups of ew.cases.link, built once per worker."""
    global _LT, _TOKEN, _JUNK
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    _LT = K.build_link_tables(reg)
    _TOKEN = re.compile(config.load_section("frame")["r1"]["text_token"])
    _JUNK = set(config.load_section("data")["ingest"]["JUNK_SERIALS"])


def _conflicts_of_week(f: str) -> pd.DataFrame:
    """number and conflict flag (two rules that fire point at different PCs) of one weekly ticket file."""
    t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
    flags = []
    for ci, sn, sd, de in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""), t["short_description"].fillna(""), t["description"].fillna("")):
        hits = set()
        ci_l = str(ci).strip().lower()
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in _LT.keys_ok:
                hits.add(full)
            short = _LT.short_to.get(ci_l.split(".")[0], [])
            if len(short) == 1:
                hits.add(short[0])
        s = str(sn).strip().lower()
        if s and s not in _JUNK:
            ser = _LT.serial_to.get(s, [])
            if len(ser) == 1:
                hits.add(ser[0])
        named = {_LT.name2pc[w] for w in _TOKEN.findall(f"{sd} {de}".lower()) if w in _LT.name2pc}
        if len(named) == 1:
            hits |= named
        flags.append(len(hits) > 1)
    return pd.DataFrame({"number": t["number"], "conflict": flags})


def load_rules(path: str):
    """The module of the issue rules, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("issue_rules_eda", paths.get_root() / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def first_reading_day() -> pd.Series:
    """First day with a telemetry row, per PC key."""
    import duckdb
    con = duckdb.connect()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet"))
    d = con.execute(f"SELECT pc_key, min(CAST(date AS DATE)) AS d FROM read_parquet({files}) GROUP BY 1").df()
    return pd.Series(pd.to_datetime(d["d"]).to_numpy(), index=d["pc_key"].to_numpy())


def build(workers: int = 6, log=print, resolved_before: str = "2026-10-26") -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """P with its issue flags, and the counts of every step. `resolved_before`: a resolved time on or after this day is unusable (res_hours missing): the day after the last day of the ticket pull
    (26 Oct for the 25 Oct pull; the refreshed store of 28 Oct uses 29 Oct, passed by ew.vpn.refresh_compare.build_population)."""
    cfg = config.load_contest_config("issue_b")
    tk = cfg["tickets"]
    files = sorted(glob.glob(str(paths.get_ticket_store() / "2026-W*.parquet")))
    cols = ["number", "opened_at", "resolved_at", "category", "subcategory", "u_ci_class_name", "short_description"]
    t = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    stats: Dict[str, Any] = {"tickets": int(len(t))}
    log(f"tickets read: {len(t)}")
    with Pool(workers, initializer=_init_link) as pool:
        conf = pd.concat(pool.map(_conflicts_of_week, files), ignore_index=True)
    lk = pd.read_parquet(paths.get_ticket_store() / "ticket_links.parquet")[["number", "pc_key_fleet"]].rename(columns={"pc_key_fleet": "pc"})
    t = t.merge(conf, on="number", how="left").merge(lk, on="number", how="left")
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    tied = t["pc"].notna()
    noconf = tied & ~t["conflict"].fillna(False)
    first = first_reading_day()
    ok = noconf & (t["pc"].map(first) < t["opened"].dt.normalize())
    stats.update(tied=int(tied.sum()), conflicts_removed=int((tied & ~noconf).sum()), population=int(ok.sum()))
    rules_mod = load_rules(tk["rules_file"])
    p = t[ok].reset_index(drop=True)
    cat = p["category"].fillna("").astype(str)
    sub = p["subcategory"].fillna("").astype(str)
    ci = p["u_ci_class_name"].fillna("").astype(str)
    title = p["short_description"].fillna("").astype(str).str.lower()
    rules = {r[0]: r[3].to_numpy() for r in rules_mod.build(cat, sub, ci, title)}
    out = pd.DataFrame({"tk": [pc_key(n, "tk") for n in p["number"]], "pc": p["pc"].to_numpy(), "opened": p["opened"].to_numpy(), "resolved": p["resolved"].to_numpy()})
    miss = [n for n in tk["target_issues"] + tk["excluded_hardware_issues"] if n not in rules]
    if miss:
        raise RuntimeError(f"issue rules not found in the rules file: {miss}")
    for i, name in enumerate(tk["target_issues"]):
        out[f"t{i}"] = rules[name]
    for i, name in enumerate(tk["excluded_hardware_issues"]):
        out[f"x{i}"] = rules[name]
    out["any_target"] = out[[f"t{i}" for i in range(len(tk["target_issues"]))]].any(axis=1)
    out["any_excluded"] = out[[f"x{i}" for i in range(len(tk["excluded_hardware_issues"]))]].any(axis=1)
    hours = (pd.to_datetime(out["resolved"]) - pd.to_datetime(out["opened"])).dt.total_seconds() / 3600
    bad = (hours < 0) | (pd.to_datetime(out["opened"]) < "2026-01-01") | (pd.to_datetime(out["resolved"]) >= resolved_before)
    out["res_hours"] = hours.where(~bad)
    stats["target_tickets"] = int(out["any_target"].sum())
    return out, stats


def check_against_eda(p: pd.DataFrame, stats: Dict[str, Any]) -> pd.DataFrame:
    """The size of P and the weekly ticket counts per target issue against the EDA tables; raises on any difference."""
    cfg = config.load_contest_config("issue_b")
    want = int(cfg["tickets"]["eda_population_tickets"])
    fun = pd.read_csv(paths.get_root() / "docs/eda/issues/T1_funnel.csv")
    if stats["population"] != want or int(fun["tickets_left"].iloc[-1]) != want:
        raise RuntimeError(f"population P has {stats['population']} tickets; the EDA has {want}: stop and report")
    t3 = pd.read_csv(paths.get_root() / "docs/eda/issues/T3a_weekly_counts.csv").set_index("issue")
    wk = pd.to_datetime(p["opened"]).dt.isocalendar().week.astype(int)
    rows = []
    for i, name in enumerate(cfg["tickets"]["target_issues"]):
        for w in range(5, 44):
            mine = int((p[f"t{i}"].to_numpy() & (wk == w).to_numpy()).sum())
            eda = int(t3.loc[name, f"2026-W{w:02d}"])
            rows.append({"issue": name, "week": f"2026-W{w:02d}", "tickets_here": mine, "tickets_eda": eda, "equal": mine == eda})
    d = pd.DataFrame(rows)
    if not d["equal"].all():
        raise RuntimeError(f"{int((~d['equal']).sum())} weekly issue counts differ from docs/eda/issues/T3a_weekly_counts.csv: stop and report")
    return d


def population_path():
    """results/issue_b/population/P.parquet."""
    return paths.get_results_dir("issue_b") / "population" / "P.parquet"


def load() -> pd.DataFrame:
    """P with its flags, as saved by the population command."""
    return pd.read_parquet(population_path())


def issues() -> Tuple[List[str], List[str]]:
    """(target issues, excluded hardware issues) of the contest config."""
    tk = config.load_contest_config("issue_b")["tickets"]
    return list(tk["target_issues"]), list(tk["excluded_hardware_issues"])


def save(p: pd.DataFrame, stats: Dict[str, Any], check: pd.DataFrame) -> None:
    """Write P, the counts and the EDA comparison."""
    path = population_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    p.to_parquet(path, index=False, compression="zstd")
    pd.DataFrame([stats]).to_csv(path.parent / "population_counts.csv", index=False)
    check.to_csv(path.parent / "population_vs_eda_T3a.csv", index=False)
