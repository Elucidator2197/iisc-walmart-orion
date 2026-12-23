"""allpc_drop_v1 (step 21i-D) step 1: the tickets of the ALL-PC population labelled BY BOTH rule files: the new rules (C1-C10, 11 issues) and the old rules of the 21h system (docs/eda/issues/scripts/issue_rules.py, 8 issues).
Same links, population and bulk-closed rule as s0_population.py; only tickets opened up to Fri 18 Sep 2026 are kept (the test weeks W38-W42 are not read: files up to ISO W38 are opened and rows after the 18th are dropped at once).
Writes the scratch table results/allpc_drop_v1/data/tickets_dual.parquet (PC keys, times, flags; no ticket number, no text).
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/drop_s0.py"""
import glob, importlib.util, os, sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts")); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb, numpy as np, pandas as pd, yaml
import p2_tickets as P2
import common2 as K
K.FLOOR_GB = 12.0
OUT = ROOT / "results" / "allpc_drop_v1" / "data"
OLD8 = ["Slow / unresponsive", "Driver reinstall", "Crash / blue screen / restart", "Disk space / storage", "Freezing / hanging", "Wi-Fi", "Boot / power", "Battery / charger"]
OPEN_STATES = {"Assigned", "Pending", "Work in Progress"}


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "docs" / "eda" / "issues" / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


def main():
    K.guard("drop_s0")
    cfg = yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())
    files = [f for f in sorted(glob.glob(str(K.TICKETS / "2026-W*.parquet"))) if int(os.path.basename(f)[6:8]) <= 38]
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at", "state", "assignment_group"]) for f in files], ignore_index=True)
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t = t[t["opened"] < pd.Timestamp("2026-09-19")].reset_index(drop=True)                 # nothing after Fri 18 Sep is kept
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    lk = pd.read_parquet(K.TICKETS / "ticket_links.parquet")[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc_stored", "link_fleet": "stored_rule"})
    t = t.merge(lk, on="number", how="left")
    cand = t["pc_stored"].notna()
    K.log(f"{len(t):,} tickets opened up to 18 Sep; with a stored link {int(cand.sum()):,}")
    with Pool(4, initializer=P2._init, initargs=(set(t.loc[cand, "number"]),)) as pool:
        k = pd.concat(pool.map(P2.one, files), ignore_index=True)
    t = t.merge(k, on="number", how="left")
    kept = t[["k_full", "k_serial", "k_text"]]
    t["pc"] = kept.bfill(axis=1).iloc[:, 0]
    t["conflict"] = kept.nunique(axis=1) > 1
    t["tied"] = t["pc"].notna()
    con = duckdb.connect(); con.execute(f"SET memory_limit='8GB'; SET threads=4; SET temp_directory='{K.TMP}'")
    reg = con.execute(f"""SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM'
        WHEN 'retired' THEN 'retired' WHEN 'Mac (retired)' THEN 'retired' WHEN 'other (retired)' THEN 'retired' WHEN 'virtual machine (retired)' THEN 'retired' ELSE 'other' END AS ptype FROM read_parquet('{K.REG}')""").df()
    t = t.merge(reg, on="pc", how="left")
    tf = [f for f in sorted(glob.glob(str(K.ROOT / "data/store/fleet/telemetry/*.parquet"))) if not (os.path.basename(f).startswith("2026-W") and int(os.path.basename(f)[6:8]) > 38)]
    first = con.execute(f"SELECT pc_key AS pc, min(CAST(date AS DATE)) AS first_day FROM read_parquet({tf}) WHERE CAST(date AS DATE) <= DATE '2026-09-18' GROUP BY 1").df()
    t = t.merge(first, on="pc", how="left")
    t["readings_before"] = t["tied"] & t["first_day"].notna() & (pd.to_datetime(t["first_day"]) < t["opened"].dt.normalize())
    reach = t["tied"] & ~t["conflict"] & t["readings_before"] & t["ptype"].isin(K.WORK)
    need = set(t.loc[reach, "number"])
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=["number", "category", "subcategory", "u_ci_class_name", "short_description"])
        parts.append(x[x["number"].isin(need)])
    X = pd.concat(parts, ignore_index=True)
    sub = t[reach].merge(X, on="number", how="left").reset_index(drop=True)
    cat = sub["category"].fillna("").astype(str); sb = sub["subcategory"].fillna("").astype(str); ci = sub["u_ci_class_name"].fillna("").astype(str); title = sub["short_description"].fillna("").astype(str).str.lower()
    Fn = {r[0]: r[3].to_numpy() for r in load("issue_rules_allpc").build(cat, sb, ci, title)}
    Fo = {r[0]: r[3].to_numpy() for r in load("issue_rules").build(cat, sb, ci, title)}
    ISS = list(cfg["issues"]); LEFT = list(cfg["left_out_device_issues"])
    out = sub[["pc", "ptype", "opened", "resolved", "h", "state", "assignment_group"]].copy()
    out["open_forever"] = out["resolved"].isna() & out["state"].isin(OPEN_STATES)
    for i, n in enumerate(ISS): out[f"t{i}"] = Fn[n]
    for i, n in enumerate(LEFT): out[f"x{i}"] = Fn[n]
    for i, n in enumerate(OLD8): out[f"o{i}"] = Fo[n]
    for i, n in enumerate(LEFT): out[f"ox{i}"] = Fo[n]
    bc = cfg["population"]["bulk_closed_out"]; fi = ISS.index(bc["issue"])
    out["bulk_closed"] = ((out["assignment_group"] == bc["assignment_group"]) & out[f"t{fi}"] & (out["opened"] >= pd.Timestamp(bc["opened_from"])) & (out["opened"] < pd.Timestamp(bc["opened_to"]) + pd.Timedelta(days=1))
                          & (out["resolved"] >= pd.Timestamp(bc["resolved_from"])) & (out["resolved"] < pd.Timestamp(bc["resolved_to"]) + pd.Timedelta(days=1)))
    out["sat"] = out["opened"].dt.normalize() - pd.to_timedelta((out["opened"].dt.normalize().dt.dayofweek + 2) % 7, unit="D")
    out["alert_week"] = out["sat"].dt.isocalendar().week.astype(int)
    out.drop(columns=["state", "assignment_group"]).to_parquet(OUT / "tickets_dual.parquet", index=False)
    # check against the table of the contest: the new flags of the same tickets must be identical
    old = pd.read_parquet(K.DATA / "tickets_p.parquet")
    old = old[old["opened"] < pd.Timestamp("2026-09-19")].reset_index(drop=True)
    new = out.reset_index(drop=True)
    same = len(old) == len(new) and (old["pc"].to_numpy() == new["pc"].to_numpy()).all() and all((old[f"t{i}"].to_numpy() == new[f"t{i}"].to_numpy()).all() for i in range(len(ISS)))
    K.log(f"tickets_dual: {len(new):,} population tickets up to 18 Sep; same as tickets_p (pc and the 11 new flags, same order): {same}")
    if not same:
        raise SystemExit("MISMATCH with tickets_p")


if __name__ == "__main__":
    main()
