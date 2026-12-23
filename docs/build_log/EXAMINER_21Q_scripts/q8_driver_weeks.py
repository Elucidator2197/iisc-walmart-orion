"""21-Q item 8: Driver reinstall tickets per week (weeks 1-15 = W22-W36, the Saturday window [S, S+7)) and their share on the top hardware models, to look for one rollout event.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q8_driver_weeks.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

B = Base()
tt = B.tt.copy()
reg = BC.registry(tt["pc"].drop_duplicates().to_numpy())               # hardware model of the PC (registry; same two columns as the dashboard)
tt["model"] = reg["model"].reindex(tt["pc"]).to_numpy()
tt["sat"] = sat_of(tt["opened"].dt.normalize())
tt = tt[(tt["sat"] >= "2026-05-30") & (tt["sat"] <= "2026-09-05")].copy()
tt["week"] = (tt["sat"] - pd.Timestamp("2026-05-30")).dt.days // 7 + 1
DRV = 5
d = tt[B.FL[tt.index.to_numpy()][:, DRV] if False else tt[f"t{DRV}"].to_numpy(bool)] if f"t{DRV}" in tt.columns else None
assert d is not None
d = d.copy()
top = d["model"].value_counts()
top_model = top.index[0]
fleet_models = reg["model"].value_counts()                           # models among PCs with any ticket of the 8 issues
# fleet share of the top model among scored PCs of a validation Saturday (all PCs, not only ticketed)
allreg = BC.registry(B.uni)
fleet_share = (allreg["model"] == top_model).mean()
rows = []
for w, g in d.groupby("week"):
    n = len(g)
    r = {"week": int(w), "saturday": str(g["sat"].iloc[0].date()), "block": "train" if w <= 10 else "validation", "driver_tickets": n, "distinct_pcs": int(g["pc"].nunique()),
         "driver_first_issue_only": int((tt.loc[g.index, "first"] == DRV).sum()), "all_8_issue_tickets_that_week": int((tt["week"] == w).sum())}
    vc = g["model"].value_counts()
    for k in range(3):
        r[f"top{k + 1}_model"] = vc.index[k] if len(vc) > k else ""
        r[f"top{k + 1}_model_tickets"] = int(vc.iloc[k]) if len(vc) > k else 0
    r["on_overall_top_model"] = int((g["model"] == top_model).sum())
    r["share_on_overall_top_model_pct"] = 100 * r["on_overall_top_model"] / n
    r["share_on_top_model_of_that_week_pct"] = 100 * r["top1_model_tickets"] / n
    rows.append(r)
R = pd.DataFrame(rows)
R.to_csv(OUT / "q8_driver_tickets_per_week.csv", index=False)
# the same for all other 7 issues, tickets per week (for scale), and the top model overall
oth = tt.groupby("week").size().rename("all_8_issues")
byissue = {S.SHORT[i]: tt[tt[f"t{i}"].to_numpy(bool)].groupby("week").size() for i in range(K)}
pd.DataFrame(byissue).fillna(0).astype(int).assign(all_8=oth).reset_index().to_csv(OUT / "q8_tickets_per_week_by_issue.csv", index=False)
tm = d.groupby("model").agg(tickets=("tk", "size"), pcs=("pc", "nunique")).sort_values("tickets", ascending=False).head(8)
tm["share_of_driver_tickets_pct"] = 100 * tm["tickets"] / len(d)
tm["share_of_fleet_pcs_pct"] = [100 * (allreg["model"] == m).mean() for m in tm.index]
tm.reset_index().to_csv(OUT / "q8_top_models_driver.csv", index=False)
print(R[["week", "saturday", "block", "driver_tickets", "distinct_pcs", "all_8_issue_tickets_that_week", "top1_model", "top1_model_tickets", "on_overall_top_model", "share_on_overall_top_model_pct"]].to_string())
print(tm.to_string()); print("top model", top_model, "fleet share", round(100 * fleet_share, 2))
