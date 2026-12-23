"""23-R: triage training sizes; population behind '35,651 of 47,056 hours' (the 1,305 validation tickets with a team label) against the 107,866 h of the 1,346 whole-fleet base."""
import json, os, sys
sys.path.insert(0, "src"); os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from pathlib import Path
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK
from ew.kg import settings as KS
OUT = Path("reports/reconcile_23r"); K = 8; R = Path("results/compare_v1")
ref = np.load(R / "kg" / "reference.npz", allow_pickle=True)
P = FS.load_population(); order = TK.train_order(P); bva = TK.block_tickets(P, "validation", order)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool); ti, ii = np.nonzero(fl)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"])
okpc = set(t0_.pc[t0_.any_target]); keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]]); ti, ii = ti[keep], ii[keep]
assert len(ti) == len(ref["pair_ticket"])
pairs = pd.DataFrame({"ticket": ti, "issue": ii, "prim": bva["prim"].to_numpy()[ti], "hours": bva["res_hours"].to_numpy(float)[ti], "resolved": bva["resolved"].to_numpy()[ti],
                      "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})
pr = pairs[pairs.issue == pairs.prim]
rows = []
def add(name, m, extra=""):
    h = pr.loc[m, "hours"]
    rows.append(dict(set=name, tickets=int(m.sum()), with_resolved_time=int(h.notna().sum()), hours=float(h.sum()), mean_hours=float(h.mean()), median_hours=float(h.median()), note=extra))
add("KG validation set: first issue, PC has a ticket record (8 Aug - 11 Sep, Sat..Fri windows)", np.ones(len(pr), bool))
add("  with a team label (resolved before 7 Sep): the 1,305", (pr.true_team > -2).to_numpy())
add("  without a team label (resolved on/after 7 Sep or never)", (pr.true_team <= -2).to_numpy())
add("  with a fix type: the 970", (pr.true_fixtype > -2).to_numpy())
allv = bva
rows.append(dict(set="all validation tickets of the 8 issues, any PC (Sat..Fri windows)", tickets=len(allv), with_resolved_time=int(allv.res_hours.notna().sum()), hours=float(allv.res_hours.sum()), mean_hours=float(allv.res_hours.mean()), median_hours=float(allv.res_hours.median())))
res = pd.to_datetime(pr["resolved"]); 
rows.append(dict(set="first-issue KG tickets resolved on/after 7 Sep", tickets=int((res >= pd.Timestamp('2026-09-07')).sum()), hours=float(pr.loc[(res >= pd.Timestamp('2026-09-07')).to_numpy(), 'hours'].sum())))
T = pd.DataFrame(rows); T.to_csv(OUT / "hours_population_35651_of_47056.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 90); print(T.to_string())
# triage training sizes
tk = pd.read_parquet("results/improve_v2/i1/tickets.parquet")
print(tk.columns.tolist())
op = tk["open_wk"].to_numpy(int); resolved = pd.to_datetime(tk["resolved"]); first = pd.Timestamp("2026-08-08")
out = []
for kind, col in (("team", "team_idx"), ("fix", "fix_idx")):
    y = tk[col].to_numpy(int)
    tr = (op <= 31) & (resolved < first).to_numpy() & (y >= 0); va = (op >= 32) & (op <= 36) & (y >= 0)
    oof = tr & (op >= 22); is8 = tk["any_target"].to_numpy(bool)
    out.append(dict(target=kind, labelled_tickets_in_final_fit=int(tr.sum()), of_them_opened_W22_W31=int(oof.sum()), of_them_8_issues_W22_W31=int((oof & is8).sum()), first_week=int(op[tr].min()), classes=int(y.max() + 1),
                    validation_tickets=int(va.sum()), validation_8issue=int((va & is8).sum()), n_P_tickets_in_table=len(tk), min_open_wk=int(op.min()), max_open_wk=int(op.max())))
O = pd.DataFrame(out); O.to_csv(OUT / "triage_training_sizes.csv", index=False); print(O.T.to_string())
