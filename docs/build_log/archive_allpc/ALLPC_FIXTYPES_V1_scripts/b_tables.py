"""ALLPC_FIXTYPES_V1, script b: tables 1-3 (fix-label funnel, per fix type, per issue; the same for the support team) from the scratch table of script a. Aggregates only go to
reports/allpc_fixtypes_v1/ (no ticket key, no PC, no ticket or note text). Test W38-W42: counts, hours and medians only (no shares, no spread, no issue mix).

Run: .venv/bin/python -I docs/build_log/ALLPC_FIXTYPES_V1_scripts/b_tables.py <scratch dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SCR = Path(sys.argv[1])
OUT = ROOT / "reports" / "allpc_fixtypes_v1"
OUT.mkdir(parents=True, exist_ok=True)
BLK = {"history W05-W21": (5, 21), "development W22-W37": (22, 37), "test W38-W42": (38, 42)}
ISSUES = ["Slow / unresponsive", "Driver reinstall", "Component failure", "Windows OS issue", "Wi-Fi", "Freezing / hanging", "Disk space / storage", "Crash / blue screen / restart", "Boot / power",
          "Battery / charger", "Network connectivity"]
GENERIC = {1: "closing phrase 'resolved'", 17: "closing phrase 'caller closed'", 42: "closing phrase 'parent closed resolved' (closed with a parent ticket)", 44: "closing phrase 'provided resolved'",
           47: "closing phrase 'customer non' (no reply from the customer)", 48: "closing phrase 'resolved' (second, small)", 7: "survey template (positive / negative opinion; serial and battery words)",
           49: "survey template (positive / negative opinion of the technician)", 50: "survey template (feedback, delete, appreciate)"}
MIN_TEAM = 30


def agg(h: pd.Series, n=None) -> dict:
    hv = h.dropna()
    return {"tickets": int(len(h) if n is None else n), "with_hours": int(len(hv)), "hours": float(hv.sum()), "median_hours": float(hv.median()) if len(hv) else np.nan}


def main():
    U = pd.read_parquet(SCR / "fx_tickets.parquet")
    U = U[(U["week"] >= 5) & (U["week"] <= 42)].reset_index(drop=True)          # W43+ dropped (as ALLPC_SPLIT_V1)
    lab = pd.read_csv(ROOT / "reports" / "kg_v2" / "fixtypes_labels.csv")[["name", "words"]]
    words = dict(zip(range(50), lab["words"].fillna("")))
    U["gen"] = U["ft"].isin([x - 1 for x in GENERIC])
    U["usable_fix"] = (U["ft"] >= 0) & ~U["gen"]
    U["team_filled"] = U["team"].notna()
    hd = U[(U["week"] <= 37)]
    cnt = hd["team"].value_counts()
    big = set(cnt[cnt >= MIN_TEAM].index)
    big5 = set(cnt[cnt >= 5].index)
    U["usable_team"] = U["team"].isin(big)
    U["team_5"] = U["team"].isin(big5)
    wk = U["week"].to_numpy()
    rows = []
    steps = [("1. tickets of the 11 issues", np.ones(len(U), bool)),
             ("2. with a close note (3+ characters)", U["note_ok"].to_numpy()),
             ("3. close note with a dictionary word", U["note_dict"].to_numpy()),
             ("4. assigned a fix type (nearest of the 50 types)", (U["ft"] >= 0).to_numpy()),
             ("5. of them in a generic or survey type (9 types)", (U["ft"] >= 0).to_numpy() & U["gen"].to_numpy()),
             ("6. usable fix label (step 4 minus step 5)", U["usable_fix"].to_numpy()),
             ("side: any close note of 3+ characters gets a type (KG_V2 rule, no dictionary-word test)", U["note_ok"].to_numpy()),
             ("side: assigned a type with cosine to its centre 0.5 or more", ((U["ft"] >= 0) & (U["cos_all"] >= 0.5)).to_numpy()),
             ("side: close note present but of 1-2 characters", (U["note_any"] & ~U["note_ok"]).to_numpy()),
             ("T1. tickets of the 11 issues (support team)", np.ones(len(U), bool)),
             ("T2. assignment group filled", U["team_filled"].to_numpy()),
             (f"T3. usable team (team with {MIN_TEAM}+ tickets of the 11 issues in W05-W37)", U["usable_team"].to_numpy()),
             ("side: team with 5+ tickets in W05-W37", U["team_5"].to_numpy())]
    for name, m in steps:
        for b, (lo, hi) in BLK.items():
            g = U[m & (wk >= lo) & (wk <= hi)]
            rows.append({"step": name, "block": b, **agg(g["h"])})
    T1 = pd.DataFrame(rows)
    T1.to_csv(OUT / "table1_funnel.csv", index=False)

    # ---- table 2: per fix type
    rows = []
    A = U[U["ft"] >= 0]
    for j in range(50):
        r0 = {"name": f"FT{j + 1:02d}", "words": words[j], "generic": GENERIC.get(j + 1, "")}
        for b, (lo, hi) in BLK.items():
            g = A[(A["ft"] == j) & (A["week"] >= lo) & (A["week"] <= hi)]
            a = agg(g["h"])
            tot_a = int(((A["week"] >= lo) & (A["week"] <= hi)).sum())
            tot_u = int(((A["week"] >= lo) & (A["week"] <= hi) & ~A["gen"]).sum())
            r = dict(r0, block=b, **a)
            if not b.startswith("test"):
                r["share_of_assigned"] = a["tickets"] / tot_a
                r["share_of_usable"] = a["tickets"] / tot_u if (j + 1) not in GENERIC else np.nan
                vc = g["issue"].value_counts()
                for k in range(3):
                    r[f"issue{k + 1}"] = vc.index[k] if len(vc) > k else ""
                    r[f"issue{k + 1}_share"] = float(vc.iloc[k] / len(g)) if len(vc) > k else np.nan
            rows.append(r)
        g = A[(A["ft"] == j) & (A["week"] <= 37)]
        vc = g["issue"].value_counts()
        r = dict(r0, block="W05-W37 pooled (issue mix)", tickets=len(g))
        for k in range(3):
            r[f"issue{k + 1}"] = vc.index[k] if len(vc) > k else ""
            r[f"issue{k + 1}_share"] = float(vc.iloc[k] / len(g)) if len(vc) > k else np.nan
        rows.append(r)
    T2 = pd.DataFrame(rows)
    T2.to_csv(OUT / "table2_per_fix_type.csv", index=False)

    # ---- table 3: per issue, spread of fix types and of teams
    rows, top = [], []
    for kind in ("fixtype", "team"):
        for b, (lo, hi) in BLK.items():
            for iss in ISSUES + ["ALL 11 ISSUES"]:
                m = (U["week"] >= lo) & (U["week"] <= hi)
                if iss != "ALL 11 ISSUES":
                    m &= U["issue"] == iss
                g = U[m]
                tot = int(len(g))
                if kind == "fixtype":
                    g = g[g["usable_fix"]]
                    key = g["ft"].map(lambda j: f"FT{int(j) + 1:02d} {words[int(j)]}")
                else:
                    g = g[g["team_filled"]]
                    key = g["team"]
                n = len(g)
                r = {"target": kind, "block": b, "issue": iss, "issue_tickets": tot, "tickets_with_label": n}
                if not b.startswith("test"):
                    vc = key.value_counts()
                    r.update({"distinct": int(len(vc)), "top1_share": float(vc.iloc[:1].sum() / n) if n else np.nan, "top3_share": float(vc.iloc[:3].sum() / n) if n else np.nan,
                              "top5_share": float(vc.iloc[:5].sum() / n) if n else np.nan})
                    if kind == "team":
                        r["share_in_teams_under_30"] = float((~g["usable_team"]).mean()) if n else np.nan
                    for rank, (k, c) in enumerate(vc.iloc[:5].items(), 1):
                        hh = g.loc[key == k, "h"].dropna()
                        top.append({"target": kind, "block": b, "issue": iss, "rank": rank, "label": k, "tickets": int(c), "share": c / n, "hours": float(hh.sum()), "median_hours": float(hh.median()) if len(hh) else np.nan})
                rows.append(r)
    pd.DataFrame(rows).to_csv(OUT / "table3_spread_per_issue.csv", index=False)
    pd.DataFrame(top).to_csv(OUT / "table3_top5_per_issue.csv", index=False)

    # ---- extra: why fixes are harder (inputs of table 5)
    ex = []
    for b, (lo, hi) in list(BLK.items())[:2]:
        g = U[(U["week"] >= lo) & (U["week"] <= hi)]
        for iss in ISSUES + ["ALL 11 ISSUES"]:
            x = g if iss == "ALL 11 ISSUES" else g[g["issue"] == iss]
            n = len(x)
            ex.append({"block": b, "issue": iss, "tickets": n, "no_resolved_time": int(x["h"].isna().sum()), "with_note": int(x["note_ok"].sum()), "with_dict_note": int(x["note_dict"].sum()),
                       "generic_or_survey": int(x["gen"].sum()), "usable_fix": int(x["usable_fix"].sum()), "team_filled": int(x["team_filled"].sum()),
                       "usable_team": int(x["usable_team"].sum()), "median_hours_usable_fix": float(x.loc[x["usable_fix"], "h"].median()), "median_hours_no_usable_fix": float(x.loc[~x["usable_fix"], "h"].median()),
                       "hours_usable_fix": float(x.loc[x["usable_fix"], "h"].sum()), "hours_no_usable_fix": float(x.loc[~x["usable_fix"], "h"].sum())})
    pd.DataFrame(ex).to_csv(OUT / "table5_inputs.csv", index=False)
    print("tables 1-3 + 5 inputs written to", OUT)


if __name__ == "__main__":
    main()
