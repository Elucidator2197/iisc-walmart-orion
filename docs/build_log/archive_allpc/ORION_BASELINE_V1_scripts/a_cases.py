"""ORION_BASELINE_V1, step A: which PC-Saturdays had a ticket of each of the 11 issues (development weeks W22-W37). Read only, one process.

Tickets: the ticket store files W05-W38, keeping only tickets opened up to Fri 18 Sep 2026 (the end of the W37 label window); nothing later is kept. Rules: issue_rules_allpc.py (current live rules,
the old rules + C1-C10). Links: the stored link, conflicting links removed, short-name links dropped, PC types Windows / Mac / VM (as ALLPC_SPLIT_V1). A ticket is attached to the Saturday S on or
before its opened day (label window [S, S+7)); S in W22-W37. Writes only a scratch table (PC key, week, issue flags) to the scratch folder given as argument; no ticket text or number is written.

Run: .venv/bin/python -I docs/build_log/ORION_BASELINE_V1_scripts/a_cases.py <scratch_dir>
"""
import glob
import os
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts"))
sys.path.insert(0, str(ROOT / "src"))

import importlib.util
import numpy as np
import pandas as pd
import duckdb

import p2_tickets as P2

SCRATCH = Path(sys.argv[1])
TICKETS = ROOT / "data" / "store" / "tickets_refresh_vpn1"
REG = ROOT / "data" / "store" / "fleet" / "pcs.parquet"
POP_P = ROOT / "results" / "issue_b_refresh" / "population" / "P.parquet"
LAST_TICKET_DAY = pd.Timestamp("2026-09-18 23:59:59")
ISSUES11 = ["Slow / unresponsive", "Driver reinstall", "Component failure", "Windows OS issue", "Crash / blue screen / restart", "Disk space / storage",
            "Freezing / hanging", "Wi-Fi", "Boot / power", "Battery / charger", "Network connectivity"]
LEFT_OUT = ["PC whole-unit / hardware replacement", "Monitor / display / screen", "PC offline", "Memory (RAM)"]
WORK = ["Windows", "Mac", "VM"]


def guard(where):
    if shutil.disk_usage(str(ROOT / "data")).free < 22 * 10 ** 9:
        print("STOP: free disk under 22 GB at", where)
        raise SystemExit(3)


def main():
    guard("start")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    files = [f for f in sorted(glob.glob(str(TICKETS / "2026-W*.parquet"))) if int(os.path.basename(f)[6:8]) <= 38]
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at"]) for f in files], ignore_index=True)
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t = t[t["opened"] <= LAST_TICKET_DAY].reset_index(drop=True)
    lk = pd.read_parquet(TICKETS / "ticket_links.parquet")[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc", "link_fleet": "link_rule"})
    t = t.merge(lk, on="number", how="left")
    tied = t["pc"].notna()
    with Pool(6, initializer=P2._init, initargs=(set(t.loc[tied, "number"]),)) as pool:
        k = pd.concat(pool.map(P2.one, files), ignore_index=True)
    tt = t[tied].merge(k, on="number", how="left")
    tt["conflict"] = (tt[["k_full", "k_short", "k_serial", "k_text"]].nunique(axis=1) > 1).to_numpy()
    con = duckdb.connect()
    reg = con.execute(f"""SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' ELSE 'other' END AS ptype FROM read_parquet('{REG}')""").df()
    tt = tt.merge(reg, on="pc", how="left")
    P = pd.read_parquet(POP_P, columns=["pc", "opened"])
    P["opened"] = pd.to_datetime(P["opened"])
    P = P[P["opened"] <= LAST_TICKET_DAY]
    pk = set(zip(P["pc"], P["opened"]))
    tt["readings"] = [(a, b) in pk for a, b in zip(tt["pc"], tt["opened"])]
    Pm = tt[tt["readings"] & ~tt["conflict"] & tt["ptype"].isin(WORK) & (tt["link_rule"] != "short name")].copy().reset_index(drop=True)
    print("P tickets used (opened up to 18 Sep, all weeks):", len(Pm), Pm["ptype"].value_counts().to_dict(), flush=True)
    need = set(Pm["number"])
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=["number", "category", "subcategory", "u_ci_class_name", "short_description"])
        parts.append(x[x["number"].isin(need)])
    Pm = Pm.merge(pd.concat(parts), on="number", how="left").reset_index(drop=True)
    cat = Pm["category"].fillna("").astype(str)
    sub = Pm["subcategory"].fillna("").astype(str)
    ci = Pm["u_ci_class_name"].fillna("").astype(str)
    title = Pm["short_description"].fillna("").astype(str).str.lower()
    spec = importlib.util.spec_from_file_location("issue_rules_allpc", ROOT / "docs" / "eda" / "issues" / "scripts" / "issue_rules_allpc.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rules = {r[0]: r[3].to_numpy() for r in mod.build(cat, sub, ci, title)}
    out = pd.DataFrame({"pc": Pm["pc"], "ptype": Pm["ptype"], "opened": Pm["opened"]})
    d = out["opened"].dt.normalize()
    out["sat"] = d - pd.to_timedelta((d.dt.dayofweek + 2) % 7, unit="D")
    out["wsat"] = out["sat"].dt.isocalendar().week.astype(int)
    for n in ISSUES11 + LEFT_OUT:
        out[n] = rules[n] if n in rules else False
        if n not in rules:
            print("RULE NOT FOUND:", n)
    out = out[(out["wsat"] >= 22) & (out["wsat"] <= 37) & (out["sat"].dt.year == 2026)]
    anyd = out[ISSUES11 + LEFT_OUT].any(axis=1)
    out["any_device"] = anyd
    out[["pc", "ptype", "sat", "wsat", "any_device"] + ISSUES11 + LEFT_OUT].to_parquet(SCRATCH / "case_tickets.parquet", index=False)
    print("dev tickets:", len(out), "device-issue tickets:", int(anyd.sum()))
    for n in ISSUES11 + LEFT_OUT:
        print(f"  {n}: tickets {int(out[n].sum())}, PC-Saturdays {out.loc[out[n], ['pc', 'wsat']].drop_duplicates().shape[0]}")


if __name__ == "__main__":
    main()
