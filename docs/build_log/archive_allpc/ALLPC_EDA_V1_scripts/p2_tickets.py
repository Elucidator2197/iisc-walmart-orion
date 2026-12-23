"""ALLPC_EDA_V1, part 2: tickets to PCs, per PC type (as steps 10-11 of the first analysis).

Reads the active ticket store (data/store/tickets_refresh_vpn1: tickets, ticket_links.parquet), the registry and the population file P.parquet of the refresh. For every ticket: the PC of the stored
link and the PC each of the four linking rules gives (full name, short name, serial, name in the text), whether two rules point at different PCs (conflict, the test of ew.issue_b.population),
whether the ticket is in the population P (the PC has Orion readings before the ticket opened = (PC, opened) found in P.parquet), the PC type of the PC, the window block (the Saturday window
the ticket opens in) and the hours (resolved minus opened; no cap and capped at 30 days). Tickets of W37-W43 are only COUNTED: no reading is joined to any ticket.
Writes reports/allpc_eda_v1/p2_*.csv (aggregates only) and the scratch table results/allpc_eda_v1/_tmp/tk_tied.parquet (ticket number, PC key: never copied to docs/ or reports/).

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p2_tickets.py
"""
import glob
import os
import re
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "src"))     # python -I ignores PYTHONPATH

import numpy as np
import pandas as pd

import common as C
from ew.issue_b import population as POP

CAP_H = 30 * 24.0
RULES = ["full name", "short name", "serial", "text name"]
_TIED: set = set()


def _init(tied):
    global _TIED
    _TIED = tied
    POP._init_link()


def one(f: str) -> pd.DataFrame:
    """The PC each of the four rules gives for the tied tickets of one weekly file (the test of ew.issue_b.population._conflicts_of_week, rule by rule)."""
    t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
    t = t[t["number"].isin(_TIED)]
    LT, TOKEN, JUNK = POP._LT, POP._TOKEN, POP._JUNK
    out = []
    for num, ci, sn, sd, de in zip(t["number"], t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""), t["short_description"].fillna(""), t["description"].fillna("")):
        full = short = ser = txt = None
        ci_l = str(ci).strip().lower()
        if ci_l:
            k = POP.pc_key(ci_l, "pc")
            if k in LT.keys_ok:
                full = k
            sh = LT.short_to.get(ci_l.split(".")[0], [])
            if len(sh) == 1:
                short = sh[0]
        s = str(sn).strip().lower()
        if s and s not in JUNK:
            sr = LT.serial_to.get(s, [])
            if len(sr) == 1:
                ser = sr[0]
        named = {LT.name2pc[w] for w in TOKEN.findall(f"{sd} {de}".lower()) if w in LT.name2pc}
        if len(named) == 1:
            txt = next(iter(named))
        out.append((num, full, short, ser, txt))
    return pd.DataFrame(out, columns=["number", "k_full", "k_short", "k_serial", "k_text"])


def window_week(opened: pd.Series) -> pd.Series:
    d = pd.to_datetime(opened).dt.normalize()
    sat = d - pd.to_timedelta((d.dt.dayofweek + 2) % 7, unit="D")
    return sat.dt.isocalendar().week.astype(int)


def stats(g: pd.DataFrame) -> dict:
    h = g["h"].dropna()
    n = len(g)
    return {"tickets": n, "pcs": int(g["pc"].nunique()) if "pc" in g else 0, "no_resolved_time": int(n - len(h)), "hours_uncapped": round(float(h.sum()), 1), "hours_capped_30d": round(float(h.clip(upper=CAP_H).sum()), 1),
            "mean_hours": round(float(h.mean()), 2) if len(h) else np.nan, "median_hours": round(float(h.median()), 2) if len(h) else np.nan}


def main() -> None:
    C.guard("start p2")
    store_files = sorted(glob.glob(str(C.TICKETS / "2026-W*.parquet")))
    C.log(f"reading opened/resolved of {len(store_files)} weekly ticket files")
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at"]) for f in store_files], ignore_index=True)
    assert t["number"].is_unique
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t = t.drop(columns=["opened_at", "resolved_at"])
    assert t["opened"].notna().all()
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    t["wk"] = window_week(t["opened"])
    t["block"] = t["wk"].map(C.block_of_week)
    assert (t["block"] != "other").all(), t.loc[t["block"] == "other", "wk"].unique()
    C.log(f"{len(t):,} tickets, opened {t['opened'].min()} .. {t['opened'].max()}")

    lk = pd.read_parquet(C.LINKS)[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc", "link_fleet": "link_rule"})
    t = t.merge(lk, on="number", how="left")
    tied = t["pc"].notna()
    C.log(f"tied to a PC: {int(tied.sum()):,}; stored rules: {t.loc[tied, 'link_rule'].value_counts().to_dict()}")

    # the four rules, one by one, for the tied tickets
    with Pool(6, initializer=_init, initargs=(set(t.loc[tied, "number"]),)) as pool:
        k = pd.concat(pool.map(one, store_files), ignore_index=True)
    C.log(f"rule keys for {len(k):,} tied tickets")
    tt = t[tied].merge(k, on="number", how="left")
    keys = tt[["k_full", "k_short", "k_serial", "k_text"]]
    nhit = keys.apply(lambda c: c.notna()).sum(axis=1)
    distinct = keys.nunique(axis=1)
    tt["conflict"] = (distinct > 1).to_numpy()
    # check against the project's own conflict count (1,707 tickets)
    C.log(f"conflicts: {int(tt['conflict'].sum()):,} (FUNNEL_AND_HOURS: 1,707)")

    # PC type
    con = C.connect(memory="4GB", threads=4)
    C.make_classes(con, with_all=False)
    reg = con.execute("SELECT pc_key AS pc, ptype, grp FROM reg_cls").df()
    tt = tt.merge(reg, on="pc", how="left")
    tt["ptype"] = tt["ptype"].fillna("not in registry")
    tt["grp"] = tt["grp"].fillna("not in registry")

    # population P: the (PC, opened) pair is in P.parquet
    P = pd.read_parquet(C.POP_P, columns=["pc", "opened"])
    P["opened"] = pd.to_datetime(P["opened"])
    pk = set(zip(P["pc"], P["opened"]))
    tt["in_p"] = [(a, b) in pk for a, b in zip(tt["pc"], tt["opened"])]
    C.log(f"in P by (PC, opened): {int(tt['in_p'].sum()):,} (P.parquet rows {len(P):,}, FUNNEL_AND_HOURS 131,689)")
    assert int((tt["in_p"] & tt["conflict"]).sum()) == 0
    keep = ["number", "opened", "resolved", "h", "wk", "block", "pc", "link_rule", "k_full", "k_short", "k_serial", "k_text", "conflict", "in_p", "ptype", "grp"]
    C.TMP.mkdir(parents=True, exist_ok=True)
    tt[keep].to_parquet(C.TMP / "tk_tied.parquet", index=False)

    # ------------------------------------------------------------------ a. untied tickets by block (no PC, so no PC type)
    rows = []
    for block in C.BLOCKS + ["whole period W05-W43"]:
        sel = (t["block"] == block) if block in C.BLOCKS else pd.Series(True, index=t.index)
        rows.append({"block": block, "step": "a. all tickets", "ptype": "(no PC type)", **stats(t[sel])})
        rows.append({"block": block, "step": "a2. not tied to a PC", "ptype": "(no PC type)", **stats(t[sel & ~tied])})
    # ------------------------------------------------------------------ b-d. funnel by PC type and block
    tt["step_b"] = True
    tt["step_c"] = ~tt["conflict"]
    tt["step_d"] = tt["in_p"]
    tt["step_e"] = tt["in_p"] & (tt["link_rule"] != "short name")      # sensitivity: P without the tickets whose stored link is the short-name rule (a few PCs hold thousands of them)
    groups = {"ALL PCs": tt["ptype"].isin(C.WORK), **{p: tt["ptype"] == p for p in C.WORK + C.OTHER_TYPES}, "registry total (every group)": tt["ptype"].notna() & (tt["ptype"] != "not in registry"),
              "key not in registry": tt["ptype"] == "not in registry"}
    names = {"step_b": "b. tied to a PC", "step_c": "c. conflicting links removed", "step_d": "d. population P (the PC has readings before the ticket)",
             "step_e": "e. sensitivity: P without short-name links"}
    for gname, gm in groups.items():
        for block in C.BLOCKS + ["whole period W05-W43"]:
            bm = (tt["block"] == block) if block in C.BLOCKS else pd.Series(True, index=tt.index)
            for sk, sname in names.items():
                rows.append({"block": block, "step": sname, "ptype": gname, **stats(tt[gm & bm & tt[sk]])})
    fun = pd.DataFrame(rows)
    C.write_csv(fun, "p2_funnel_by_type_and_block.csv")
    # group detail (registry groups) for the whole period
    rows = []
    for g, d in tt.groupby("grp"):
        rows.append({"registry_group": g, "ptype": d["ptype"].iloc[0], "tied": len(d), "tied_pcs": int(d["pc"].nunique()), "conflicts": int(d["conflict"].sum()), "in_P": int(d["in_p"].sum()), "pcs_in_P": int(d.loc[d["in_p"], "pc"].nunique())})
    C.write_csv(pd.DataFrame(rows).sort_values("tied", ascending=False), "p2_funnel_by_registry_group.csv")

    # ------------------------------------------------------------------ link rules per type
    lrows = []
    for gname, gm in groups.items():
        d = tt[gm]
        for rule in RULES:
            kc = {"full name": "k_full", "short name": "k_short", "serial": "k_serial", "text name": "k_text"}[rule]
            # stored rule = the first rule that fires (ticket_links)
            first = d[d["link_rule"] == rule]
            fires = d[d[kc].notna()]
            others = [c for c in ["k_full", "k_short", "k_serial", "k_text"] if c != kc]
            disagree = fires[[kc] + others].apply(lambda r: any(pd.notna(r[o]) and r[o] != r[kc] for o in others), axis=1) if len(fires) else pd.Series([], dtype=bool)
            lrows.append({"ptype": gname, "rule": rule, "stored_rule_tickets": len(first), "stored_rule_pcs": int(first["pc"].nunique()), "stored_rule_conflicts": int(first["conflict"].sum()),
                          "stored_rule_in_P": int(first["in_p"].sum()), "stored_rule_hours": round(float(first["h"].sum()), 1), "stored_rule_no_resolved": int(first["h"].isna().sum()),
                          "rule_fires_tickets": len(fires), "rule_fires_and_another_rule_points_elsewhere": int(disagree.sum()), "rule_fires_unique_pc_pcs": int(fires[kc].nunique())})
    C.write_csv(pd.DataFrame(lrows), "p2_link_rules_by_type.csv")
    # rule pairs that disagree (conflict tickets)
    prow = []
    pairs = [("full name", "k_full", "short name", "k_short"), ("full name", "k_full", "serial", "k_serial"), ("full name", "k_full", "text name", "k_text"),
             ("short name", "k_short", "serial", "k_serial"), ("short name", "k_short", "text name", "k_text"), ("serial", "k_serial", "text name", "k_text")]
    for gname, gm in groups.items():
        d = tt[gm]
        for an, ac, bn, bc in pairs:
            both = d[d[ac].notna() & d[bc].notna()]
            prow.append({"ptype": gname, "rule_a": an, "rule_b": bn, "tickets_where_both_fire": len(both), "tickets_where_they_point_to_different_pcs": int((both[ac] != both[bc]).sum())})
        prow.append({"ptype": gname, "rule_a": "(any)", "rule_b": "(any)", "tickets_where_both_fire": int((d[["k_full", "k_short", "k_serial", "k_text"]].notna().sum(axis=1) >= 2).sum()),
                     "tickets_where_they_point_to_different_pcs": int(d["conflict"].sum())})
    C.write_csv(pd.DataFrame(prow), "p2_link_rule_pairs_by_type.csv")
    # number of rules firing per ticket
    nr = pd.DataFrame({"ptype": tt["ptype"], "rules_firing": nhit.to_numpy(), "conflict": tt["conflict"]})
    nr = nr[nr["ptype"].isin(C.WORK + C.OTHER_TYPES)]
    C.write_csv(nr.groupby(["ptype", "rules_firing"]).agg(tickets=("conflict", "size"), conflicts=("conflict", "sum")).reset_index(), "p2_rules_firing_per_ticket.csv")

    # busiest PCs in P per type (concentration: a few PCs holding many tickets is a sign of wrong links)
    crow = []
    for gname in ["ALL PCs"] + C.WORK:
        d = tt[groups[gname] & tt["in_p"]]
        n = d.groupby("pc").size().sort_values(ascending=False)
        crow.append({"ptype": gname, "tickets_in_P": int(n.sum()), "pcs_in_P": len(n), "max_tickets_on_one_pc": int(n.iloc[0]), "pcs_with_5_or_more": int((n >= 5).sum()),
                     "tickets_on_those_pcs": int(n[n >= 5].sum()), "share_on_the_10_busiest_pcs": round(float(n.iloc[:10].sum() / n.sum()), 4)})
    C.write_csv(pd.DataFrame(crow), "p2_concentration_in_P.csv")

    # ------------------------------------------------------------------ checks against FUNNEL_AND_HOURS.md
    reg_total = fun[(fun["ptype"] == "registry total (every group)") & (fun["block"] == "whole period W05-W43")].set_index("step")["tickets"]
    chk = [("all tickets", len(t), 3998450), ("tied to a PC", int(reg_total["b. tied to a PC"]) + int((tt["ptype"] == "not in registry").sum()), 141739),
           ("after conflicts removed", int(reg_total["c. conflicting links removed"]) + int(((tt["ptype"] == "not in registry") & ~tt["conflict"]).sum()), 140032),
           ("population P", int(reg_total["d. population P (the PC has readings before the ticket)"]), 131689),
           ("conflicts", int(tt["conflict"].sum()), 1707)]
    C.write_csv(pd.DataFrame([{"check": a, "this_run": b, "earlier_document": c, "equal": b == c} for a, b, c in chk]), "p2_checks.csv")
    for a, b, c in chk:
        C.log(f"check {'OK ' if b == c else 'DIFF'} {a}: {b:,} vs {c:,}")
    C.log(f"free disk {C.free_text()}")


if __name__ == "__main__":
    main()
