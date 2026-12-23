"""Recount stage 6: where the change in tickets and hours per block comes from (counts and hours only). Compares the OLD population (results/issue_b) with the NEW one
(results/issue_b_refresh) ticket by ticket through the salted ticket key: only in OLD, only in NEW, in both with the resolved time newly filled / changed / cleared / unchanged.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_6_decompose.py <scratch_dir>"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from ew.issue_b import frame as FR, measures as ME, ticket_hours as TH
SCR = sys.argv[1].rstrip("/") + "/"


def prep(P):
    P = P[P["any_target"]].copy()
    P["opened"] = pd.to_datetime(P["opened"])
    P["sat"] = ME.saturday_on_or_before(P["opened"].dt.normalize())
    P["block"] = TH.block_of_week(TH.sat_week(P["sat"]))
    return P.set_index("tk")


o, n = prep(pd.read_parquet("results/issue_b/population/P.parquet")), prep(pd.read_parquet("results/issue_b_refresh/population/P.parquet"))
rows_v = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet", columns=["pc_key", "ref_day"])
have = set(zip(rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"])))
out = []
for block in list(TH.BLOCKS) + ["all four blocks"]:
    ob = o[o["block"].isin(TH.BLOCKS) if block == "all four blocks" else o["block"] == block]
    nb = n[n["block"].isin(TH.BLOCKS) if block == "all four blocks" else n["block"] == block]
    both = ob.index.intersection(nb.index)
    only_o, only_n = ob.index.difference(nb.index), nb.index.difference(ob.index)
    a, b = ob.loc[both, "res_hours"], nb.loc[both, "res_hours"]
    newly = a.isna() & b.notna()
    cleared = a.notna() & b.isna()
    changed = a.notna() & b.notna() & ((a - b).abs() > 1e-6)
    moved = (ob.loc[both, "pc"] != nb.loc[both, "pc"]).sum()
    out.append(dict(block=block, old_tickets=len(ob), new_tickets=len(nb), only_old=len(only_o), only_new=len(only_n), only_old_hours=float(ob.loc[only_o, "res_hours"].sum()),
                    only_new_hours=float(nb.loc[only_n, "res_hours"].sum()), only_new_opened_after_24oct=int((nb.loc[only_n, "opened"] > "2026-10-24 22:23:00").sum()),
                    both=len(both), both_resolved_newly_filled=int(newly.sum()), both_resolved_cleared=int(cleared.sum()), both_resolved_changed=int(changed.sum()), both_unchanged=int((~newly & ~cleared & ~changed).sum()),
                    hours_added_by_newly_filled=float(b[newly].sum()), hours_change_by_changed=float((b[changed] - a[changed]).sum()), hours_lost_by_cleared=float(-a[cleared].sum()),
                    both_pc_changed=int(moved), old_hours=float(ob["res_hours"].sum()), new_hours=float(nb["res_hours"].sum())))
# scorable (a saved round 1 row) in validation
for lab, P in (("OLD", o), ("NEW", n)):
    v = P[P["block"] == "validation W32-W36"]
    ok = np.array([(p, pd.Timestamp(s)) in have for p, s in zip(v["pc"], v["sat"])])
    P2 = v[ok]
    globals()[f"sc_{lab}"] = P2
so, sn = sc_OLD, sc_NEW
both = so.index.intersection(sn.index)
out.append(dict(block="validation, with a saved row (scorable)", old_tickets=len(so), new_tickets=len(sn), only_old=len(so.index.difference(sn.index)), only_new=len(sn.index.difference(so.index)),
                only_old_hours=float(so.loc[so.index.difference(sn.index), "res_hours"].sum()), only_new_hours=float(sn.loc[sn.index.difference(so.index), "res_hours"].sum()), both=len(both),
                both_resolved_newly_filled=int((so.loc[both, "res_hours"].isna() & sn.loc[both, "res_hours"].notna()).sum()),
                hours_added_by_newly_filled=float(sn.loc[both, "res_hours"][so.loc[both, "res_hours"].isna()].sum()),
                both_resolved_changed=int(((so.loc[both, "res_hours"] - sn.loc[both, "res_hours"]).abs() > 1e-6).sum() - 0),
                old_hours=float(so["res_hours"].sum()), new_hours=float(sn["res_hours"].sum())))
D = pd.DataFrame(out)
D.to_csv(SCR + "decompose.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 30)
print(D.T.to_string())
