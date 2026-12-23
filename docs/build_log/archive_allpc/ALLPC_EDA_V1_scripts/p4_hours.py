"""ALLPC_EDA_V1, part 4: tickets and hours per candidate device issue, with and without the proposed rule changes (as steps 4-6 and 14 of the first analysis).

Candidates = the 15 device issues of the current rules, the other hardware-family rules with 50+ tickets, the proposed versions of the changed rules (C1-C10) and one new candidate (category Hardware
with no fault word in the title). A ticket is counted under every candidate it fits ("fits"); for the 15 current and the 15 proposed issues a second table counts each ticket once (the first issue in the
training-block order of FUNNEL_AND_HOURS.md). Per candidate, PC type and block (W05-W21, train W22-W31, validation W32-W36, test W37-W41, live W42-W43, whole period): tickets, distinct PCs, tickets
without a resolved time (count and share), hours (resolved minus opened) uncapped and capped at 30 days, median and mean hours (tickets with a resolved time), and tickets per 1,000 PC-weeks (train and
validation only: the PC-weeks are the PC x Saturday rows with 7+ telemetry days in the 43-day window; the tickets are those of PCs that are PC-weeks of that Saturday). Test and live: tickets only.
Writes reports/allpc_eda_v1/p4_*.csv.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p4_hours.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

CAP_H = 720.0
GROUPS = ["ALL PCs", "Windows", "Mac", "VM", "retired", "registry total"]


def main() -> None:
    C.guard("start p4")
    D = pd.read_parquet(C.TMP / "p_cand.parquet")
    cand = [c[3:] for c in D.columns if c.startswith("c::")]
    meta = pd.read_csv(C.OUT / "p3b_candidates.csv").set_index("candidate")
    ptype = D["ptype"].to_numpy()
    groups = {"ALL PCs": np.isin(ptype, C.WORK), "Windows": ptype == "Windows", "Mac": ptype == "Mac", "VM": ptype == "VM", "retired": ptype == "retired", "registry total": np.ones(len(D), bool)}
    blocks = {b: (D["block"] == b).to_numpy() for b in C.BLOCKS}
    blocks["whole period"] = np.ones(len(D), bool)
    H = D["h"].to_numpy(dtype=float)
    pcc = pd.factorize(D["pc"])[0]
    wk = D["wk"].to_numpy()

    # eligibility of the PC at the Saturday of its ticket (train + validation weeks only)
    con = C.connect(memory="8GB", threads=8)
    C.make_classes(con, with_all=False)
    C.telemetry_counts(con)
    tel = con.execute("SELECT pc_key, " + ", ".join(f"c{w}" for w in range(C.FIRST_WEEK, C.LAST_WEEK + 1)) + " FROM tel_cnt").df().set_index("pc_key")
    cm = tel.to_numpy()
    idx = tel.index.get_indexer(D["pc"])
    ok = (idx >= 0) & (wk >= C.FIRST_WEEK) & (wk <= C.LAST_WEEK)
    elig = np.zeros(len(D), bool)
    elig[ok] = cm[idx[ok], wk[ok] - C.FIRST_WEEK] >= C.MIN_DAYS
    el = pd.read_csv(C.OUT / "p1_eligible_pcs_per_saturday.csv")
    pcw = {}
    for g in ["Windows", "Mac", "VM", "retired"]:
        e = el[el["ptype"] == g].set_index("week")["eligible_pcs"]
        pcw[g] = {"train W22-W31": int(e.loc[22:31].sum()), "validation W32-W36": int(e.loc[32:36].sum())}
    pcw["ALL PCs"] = {b: sum(pcw[g][b] for g in C.WORK) for b in ("train W22-W31", "validation W32-W36")}
    pcw["registry total"] = {b: sum(pcw[g][b] for g in ["Windows", "Mac", "VM", "retired"]) for b in ("train W22-W31", "validation W32-W36")}
    C.log(f"PC-weeks: {pcw['ALL PCs']}")

    def cell(m: np.ndarray, b: str, g: str) -> dict:
        n = int(m.sum())
        h = H[m]
        hv = h[~np.isnan(h)]
        r = {"tickets": n, "distinct_pcs": int(len(np.unique(pcc[m]))) if n else 0, "no_resolved_time": int(n - len(hv)), "share_no_resolved_time": round((n - len(hv)) / n, 4) if n else np.nan,
             "hours_uncapped": round(float(hv.sum()), 1), "hours_capped_30d": round(float(np.minimum(hv, CAP_H).sum()), 1), "median_hours": round(float(np.median(hv)), 2) if len(hv) else np.nan,
             "mean_hours_uncapped": round(float(hv.mean()), 2) if len(hv) else np.nan, "mean_hours_capped_30d": round(float(np.minimum(hv, CAP_H).mean()), 2) if len(hv) else np.nan}
        if b in pcw.get(g, {}):
            te = int((m & elig).sum())
            r["tickets_on_pc_weeks"] = te
            r["pc_weeks"] = pcw[g][b]
            r["tickets_per_1000_pc_weeks"] = round(1000 * te / pcw[g][b], 3)
        else:
            r["tickets_on_pc_weeks"], r["pc_weeks"], r["tickets_per_1000_pc_weeks"] = np.nan, np.nan, np.nan
        return r

    rows = []
    for c in cand:
        f = D["c::" + c].to_numpy()
        for g, gm in groups.items():
            for b, bm in blocks.items():
                rows.append({"candidate": c, "version": meta.loc[c, "version"], "origin": meta.loc[c, "origin"], "ptype": g, "block": b, **cell(f & gm & bm, b, g)})
    T = pd.DataFrame(rows)
    C.write_csv(T, "p4_candidates_hours.csv")
    C.log("candidate table written")

    # each ticket once, current rules and proposed rules (the proposed version of an issue replaces the current one)
    def once(names_cur):
        F = {}
        for n in names_cur:
            F[n] = D["c::" + n].to_numpy()
        return F

    cur_order = C.ONCE_ORDER_8 + C.ONCE_ORDER_7
    prop_of = {}
    for n in cur_order:
        pn = [c for c in cand if c.startswith(n + " (proposed")]
        prop_of[n] = pn[0] if pn else n
    out = []
    for version, mp in (("current rules", {n: n for n in cur_order}), ("proposed rules (C1-C10)", prop_of)):
        assigned = np.full(len(D), "", dtype=object)
        for n in reversed(cur_order):
            assigned[D["c::" + mp[n]].to_numpy()] = n
        for g, gm in groups.items():
            for b, bm in blocks.items():
                for n in cur_order:
                    out.append({"rules": version, "issue": n, "group": "predicted (8)" if n in C.ONCE_ORDER_8 else "left out (7)", "ptype": g, "block": b, **cell((assigned == n) & gm & bm, b, g)})
                for lab, names in (("TOTAL of the 8", C.ONCE_ORDER_8), ("TOTAL of the 7", C.ONCE_ORDER_7), ("TOTAL of the 15", cur_order)):
                    out.append({"rules": version, "issue": lab, "group": lab, "ptype": g, "block": b, **cell(np.isin(assigned, names) & gm & bm, b, g)})
    O = pd.DataFrame(out)
    C.write_csv(O, "p4_once_15_current_and_proposed.csv")

    # check against FUNNEL_AND_HOURS.md section 2a (each ticket once; registry total = every group)
    ref = {"train W22-W31": {"TOTAL of the 8": (4686, 338571.7), "TOTAL of the 7": (5241, 390814.9), "Slow / unresponsive": (2129, 156639.6), "PC whole-unit / hardware replacement": (1580, 240502.6)},
           "validation W32-W36": {"TOTAL of the 8": (1798, 131373.7), "TOTAL of the 7": (2657, 207580.8), "Slow / unresponsive": (799, 45311.1), "Battery / charger": (35, 1255.2)},
           "test W37-W41": {"TOTAL of the 8": (1709, 81717.3), "TOTAL of the 7": (2593, 149114.9), "Crash / blue screen / restart": (71, 7557.1)},
           "live W42-W43": {"TOTAL of the 8": (444, 5824.6), "TOTAL of the 7": (614, 11102.3), "Memory (RAM)": (1, 0.0)},
           "W05-W21": {"TOTAL of the 8": (6527, 958456.5), "TOTAL of the 7": (8117, 822185.6), "Wi-Fi": (329, 75526.7)},
           "whole period": {"TOTAL of the 8": (15164, 1515943.9), "TOTAL of the 7": (19222, 1580798.5), "TOTAL of the 15": (34386, 3096742.4), "Slow / unresponsive": (7374, 677262.3),
                            "Driver reinstall": (2041, 184405.8), "Memory (RAM)": (22, 7479.7)}}
    cur = O[(O["rules"] == "current rules") & (O["ptype"] == "registry total")].set_index(["block", "issue"])
    chk = []
    for b, d in ref.items():
        for n, (t, h) in d.items():
            gt, gh = int(cur.loc[(b, n), "tickets"]), float(cur.loc[(b, n), "hours_uncapped"])
            chk.append({"check": f"{b}: {n}", "tickets_this_run": gt, "tickets_funnel_doc": t, "hours_this_run": gh, "hours_funnel_doc": h, "equal": bool(gt == t and abs(gh - h) <= 0.2)})
    C.write_csv(pd.DataFrame(chk), "p4_checks.csv")
    for r in chk:
        C.log(f"check {'OK ' if r['equal'] else 'DIFF'} {r['check']}: {r['tickets_this_run']} vs {r['tickets_funnel_doc']}; {r['hours_this_run']} vs {r['hours_funnel_doc']}")
    C.log(f"free disk {C.free_text()}")


if __name__ == "__main__":
    main()
