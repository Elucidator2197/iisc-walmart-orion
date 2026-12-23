"""21-H step 1: the validation pairs, their PC and Saturday, and the history group (A/B/C) of each. Read-only."""
import sys, os
sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import tickets as KT
from ew.kg import settings as KS
from pathlib import Path

OUT = Path(sys.argv[1])
ref = np.load("results/compare_v1/kg/reference.npz", allow_pickle=True)
K = 8
P = FS.load_population()
order = TK.train_order(P)
bva = TK.block_tickets(P, "validation", order)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool)
ti, ii = np.nonzero(fl)
print("val tickets", len(bva), "pairs", len(ti), "ref pairs", len(ref["pair_ticket"]))
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"])
okpc = set(t0_.pc[t0_.any_target])
keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]])
print("pairs with pc in ticket table target pcs", int(keep.sum()), "; val tickets tk in table", int(bva.tk.isin(t0_.tk).sum()), "of", len(bva))
ti, ii = ti[keep], ii[keep]
same = len(ti) == len(ref["pair_ticket"]) and (ti == ref["pair_ticket"]).all() and (ii == ref["pair_issue"]).all()
print("pairs identical to reference order:", same)
assert same
prim = bva["prim"].to_numpy()[ti]
pairs = pd.DataFrame({"ticket": ti, "issue": ii, "pc": bva["pc"].to_numpy()[ti], "day": pd.to_datetime(bva["sat"]).to_numpy()[ti], "prim": prim,
                      "qk": ref["pair_qk"], "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})
sel_fix = (pairs.issue == pairs.prim) & (pairs.true_fixtype > -2)
sel_team = (pairs.issue == pairs.prim) & (pairs.true_team > -2)
print("selected fix", int(sel_fix.sum()), "team", int(sel_team.sum()), "(brief: 970 / 1305); true>=0 fix", int(((pairs.issue == pairs.prim) & (pairs.true_fixtype >= 0)).sum()), "team", int(((pairs.issue == pairs.prim) & (pairs.true_team >= 0)).sum()))

# history from the saved ticket table (tickets of the 8 issues, resolved before the alert Saturday)
t = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
print("ticket table rows", len(t), "target", int(t.any_target.sum()), "target+resolved", int((t.any_target & t.resolved.notna()).sum()))
vi = pd.read_parquet(Path("results/kg_v1/vectors/vector_index_full.parquet")) if Path("results/kg_v1/vectors/vector_index_full.parquet").exists() else None
h = t[t.any_target & t.resolved.notna()].copy()
hflags = h[[f"t{i}" for i in range(K)]].to_numpy(bool)
hpc = h["pc"].to_numpy()
hres = pd.to_datetime(h["resolved"]).to_numpy()
by_pc = {}
for r, p in enumerate(hpc):
    by_pc.setdefault(p, []).append(r)
n_any = np.zeros(len(pairs), int)
n_same = np.zeros(len(pairs), int)
for k, (p, d, i) in enumerate(zip(pairs.pc.to_numpy(), pairs.day.to_numpy(), pairs.issue.to_numpy())):
    rows = by_pc.get(p)
    if not rows:
        continue
    rows = np.asarray(rows)
    past = rows[hres[rows] < d]
    n_any[k] = len(past)
    n_same[k] = int(hflags[past, i].sum())
pairs["n_past"] = n_any
pairs["n_past_same"] = n_same
pairs["grp"] = np.where(n_same > 0, "A", np.where(n_any > 0, "B", "C"))
pairs.to_parquet(OUT / "h1_pairs.parquet", index=False)
for nm, s in (("fix", sel_fix), ("team", sel_team)):
    print(nm, pairs[s].grp.value_counts().to_dict(), "pcs", pairs[s].pc.nunique())
print("all pairs", pairs.grp.value_counts().to_dict())
