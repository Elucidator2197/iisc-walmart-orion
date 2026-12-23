"""23-R: right fix on real fixes only (headline for RQ3): validation tickets of the step-21 set (first issue, known 41-type fix type) whose fix type is a real fix (the 9 note-only types out), right fix in the top 3 and first,
for B1, B2, B3, walk (PageRank on GraphH), ranker without graph, ranker with graph (LTRH); graph gain; all, and by history group (A past ticket on the issue, B past tickets only on other issues, C no past ticket).
Also right team on the same kind of sets (Table 4.5 target 2). Saved scores only; 95% intervals from 1,000 PC resamples (Poisson(1), reference seed), paired."""
import json, os, sys
sys.path.insert(0, "src"); os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from pathlib import Path
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2

OUT = Path("reports/reconcile_23r"); OUT.mkdir(parents=True, exist_ok=True)
K = 8; R = Path("results/compare_v1"); SC = R / "kg" / "scores"
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype"); c50 = list(lab["name"])
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]; c41 = [c for c in c50 if c not in GENERIC]
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]
ref = np.load(R / "kg" / "reference.npz", allow_pickle=True)
P = FS.load_population(); order = TK.train_order(P); bva = TK.block_tickets(P, "validation", order)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool); ti, ii = np.nonzero(fl)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target", "resolved"] + [f"t{i}" for i in range(K)])
okpc = set(t0_.pc[t0_.any_target]); keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]]); ti, ii = ti[keep], ii[keep]
assert len(ti) == len(ref["pair_ticket"]) and (ti == ref["pair_ticket"]).all() and (ii == ref["pair_issue"]).all()
pairs = pd.DataFrame({"ticket": ti, "issue": ii, "tk": bva["tk"].to_numpy()[ti], "pc": bva["pc"].to_numpy()[ti], "prim": bva["prim"].to_numpy()[ti], "sat": bva["sat"].to_numpy()[ti], "qk": ref["pair_qk"],
                      "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})
prim = (pairs.issue == pairs.prim).to_numpy()
tt = t0_[t0_.any_target & t0_.resolved.notna()]
hfl, hpc, hres = tt[[f"t{i}" for i in range(K)]].to_numpy(bool), tt["pc"].to_numpy(), pd.to_datetime(tt["resolved"]).to_numpy()
by_pc = {}
for r, p_ in enumerate(hpc): by_pc.setdefault(p_, []).append(r)
grp = np.empty(len(pairs), dtype="U1")
for k, (p_, d_, i_) in enumerate(zip(pairs.pc.to_numpy(), pairs.sat.to_numpy(), pairs.issue.to_numpy())):
    rows_ = by_pc.get(p_); past = np.asarray(rows_)[hres[np.asarray(rows_)] < d_] if rows_ else np.zeros(0, int)
    grp[k] = "A" if (len(past) and hfl[past, i_].any()) else ("B" if len(past) else "C")
pairs["group"] = grp

def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((R / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))["setting_index"]

rows, drows = [], []
for kind, tcol in (("fixtype", "true_fixtype"), ("team", "true_team")):
    sel = prim & (pairs[tcol] > -2).to_numpy(); sub = pairs[sel].reset_index(drop=True); true = sub[tcol].to_numpy(); qk = sub["qk"].to_numpy()
    mult = E2.mult_for(sub["pc"].to_numpy())
    S_ = {"B1 issue popularity": np.load(SC / f"B1_0_{kind}_V.npy")[qk]}
    for m, nm in (("B2", "B2 issue + hardware model"), ("B3", "B3 the PC's own last label")):
        S_[nm] = np.load(SC / f"{m}_{chosen(m, kind)}_{kind}_V.npy")[qk]
    S_["walk alone (PageRank, history-only graph)"] = np.load(f"results/kgh_v1/scores/PRH_{kind}_V.npy")[qk]
    S_["ranker without graph"] = np.load(f"results/improve_v1/kg/LTRNOPR_{kind}_V.npy")[qk]
    S_["ranker with graph (GraphH)"] = np.load(f"results/kgh_v1/scores/LTRH_{kind}_V.npy")[qk]
    if kind == "fixtype":
        code = np.array([c41[t] for t in true]); real = ~np.isin(code, NOTE_ONLY); sets = [("all with known fix type", np.ones(len(sub), bool)), ("real fixes only", real)]
    else:
        real = np.ones(len(sub), bool); sets = [("all with known team", np.ones(len(sub), bool))]
    gr = sub["group"].to_numpy()
    HH = {m: E2.hit_arrays(s, true) for m, s in S_.items()}
    for sname, sm in sets:
        for gname, gm in (("all", np.ones(len(sub), bool)), ("group A (past ticket, same issue)", gr == "A"), ("group B (past tickets, none on this issue)", gr == "B"), ("group C (no past ticket)", gr == "C")):
            g = sm & gm
            for m, h in HH.items():
                for hk, hn in (("h3", "in top 3"), ("h1", "first")):
                    v, lo, hi = E2.interval(mult, g, h[hk].astype(float))
                    rows.append(dict(target=kind, ticket_set=sname, group=gname, tickets=int(g.sum()), method=m, measure=hn, right=int(h[hk][g].sum()), pct=100 * v, lo=100 * lo, hi=100 * hi))
            for a, b, nm in (("ranker with graph (GraphH)", "ranker without graph", "graph gain (ranker with minus without)"), ("ranker with graph (GraphH)", "B3 the PC's own last label", "ranker with graph minus B3"),
                             ("ranker with graph (GraphH)", "B2 issue + hardware model", "ranker with graph minus B2"), ("ranker without graph", "B3 the PC's own last label", "ranker without graph minus B3"),
                             ("walk alone (PageRank, history-only graph)", "B3 the PC's own last label", "walk minus B3")):
                for hk, hn in (("h3", "in top 3"), ("h1", "first")):
                    d = HH[a][hk].astype(float) - HH[b][hk].astype(float)
                    v, lo, hi = E2.interval(mult, g, d)
                    drows.append(dict(target=kind, ticket_set=sname, group=gname, tickets=int(g.sum()), comparison=nm, measure=hn, difference_points=100 * v, lo=100 * lo, hi=100 * hi, tickets_difference=int(round(d[g].sum()))))
R_ = pd.DataFrame(rows); D_ = pd.DataFrame(drows)
R_.to_csv(OUT / "rq3_real_fix_headline.csv", index=False); D_.to_csv(OUT / "rq3_real_fix_differences.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print(R_[(R_.target == "fixtype") & (R_.ticket_set == "real fixes only")].round(1).to_string())
print(D_[(D_.target == "fixtype") & (D_.ticket_set == "real fixes only")].round(1).to_string())
print(R_[(R_.target == "team")&(R_.group=='all')].round(1).to_string()); print(D_[(D_.target == "team")&(D_.group=='all')].round(1).to_string())
print(pairs[prim].groupby("group").size())
