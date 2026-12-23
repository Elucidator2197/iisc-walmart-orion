"""21-Q items 2(d), 4 and 8, small follow-up (saved scores only): who sits on the exactly-1.0 Driver slots of the 1% list, the base rate of a ticket per PC-Saturday, and how much of the Driver result sits on the one tower model.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q8b_driver_slots.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
sc = TN["scor"].to_numpy()
bt = Boot(TN)
allreg = BC.registry(B.uni)
TOP = "Dell Pro Tower Plus QBT1250"
n_l = nl(weeks, 1.0)
rows, pcs_at1 = [], []
Pwin = TN[TN["scor"]]
for wi, W in enumerate(weeks):
    inf = infos[wi]
    idx = np.flatnonzero((inf["rank"] < n_l[wi]) & (inf["key"] >= 1.0) & (inf["named"] == 5))
    mod = allreg["model"].reindex(W.keys[idx]).to_numpy()
    tk = Pwin[Pwin["wi"] == wi]
    drv = set(tk.loc[[bool(f[5]) for f in tk["FLi"]], "row"])
    anyt = set(tk["row"])
    rows.append({"saturday": str(W.s.date()), "driver_slots_at_1.0": len(idx), "on_tower_model": int((mod == TOP).sum()), "raised_driver": int(sum(r in drv for r in idx)), "raised_driver_on_tower": int(sum((r in drv) and (m == TOP) for r, m in zip(idx, mod))),
                 "raised_any": int(sum(r in anyt for r in idx))})
    # base rate: PC-Saturdays with a ticket of the 8 issues in the window
R = pd.DataFrame(rows)
R.loc[len(R)] = ["TOTAL"] + [int(R[c].sum()) for c in R.columns[1:]]
R.to_csv(OUT / "q8b_driver_slots_at_one_by_model.csv", index=False)
print(R.to_string())
# base rates
tot_pcsat = sum(W.n for W in weeks)
distinct = Pwin.groupby(["wi", "row"]).ngroups
drv_distinct = Pwin[[bool(f[5]) for f in Pwin["FLi"]]].groupby(["wi", "row"]).ngroups
pd.DataFrame([{"PC_Saturdays_scored": tot_pcsat, "with_a_ticket_of_the_8_issues_in_the_window": distinct, "pct": 100 * distinct / tot_pcsat, "with_a_Driver_ticket": drv_distinct, "pct_driver": 100 * drv_distinct / tot_pcsat}]).to_csv(OUT / "q4_base_rate.csv", index=False)
print(pd.read_csv(OUT / "q4_base_rate.csv").to_string())
# Driver tickets of the base on the tower model, and how many the 1% list predicts
mdl = allreg["model"].reindex(TN["pc"]).to_numpy()
isdrv = np.array([bool(f[5]) for f in TN["FLi"]])
pred1 = predicted(TN, H, weeks, 1.0)
rows = []
for nm, m in (("Driver tickets of the base (any position)", sc & isdrv), ("... on the tower model", sc & isdrv & (mdl == TOP)), ("... on other models", sc & isdrv & (mdl != TOP))):
    rows.append({"set": nm, "tickets": int(m.sum()), "predicted_1pct": int((m & pred1).sum()), "predicted_5pct": int((m & predicted(TN, H, weeks, 5.0)).sum()), "top3_right": int((m & H["h3"]).sum())})
rows.append({"set": "all other tickets of the base", "tickets": int((sc & ~isdrv).sum()), "predicted_1pct": int((sc & ~isdrv & pred1).sum()), "predicted_5pct": int((sc & ~isdrv & predicted(TN, H, weeks, 5.0)).sum()), "top3_right": int((sc & ~isdrv & H["h3"]).sum())})
pd.DataFrame(rows).to_csv(OUT / "q8b_driver_tickets_tower_model.csv", index=False)
print(pd.DataFrame(rows).to_string())
