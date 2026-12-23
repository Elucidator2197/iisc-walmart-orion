"""24-N items 1 and 2: history groups A / B / C and the B1 contrasts on the 1,346 (validation) and 747 (test) scorable tickets.
Reads saved outputs only (no fit, no refit): the per-ticket top-three flags of FINAL_V1 block 2 (results/final_v1/kg/v2_validation_tickets, v2_test_primary_tickets; B1, B2, B3, walk, ranker with the graph),
the ranker without the graph of 24-K (reports/k_24k/_work/nograph_*.parquet, read only), the ticket table of the population file (pc, resolved, issue flags), and the saved 1% lists of 24-E (reports/e2e_24e/_work/val_lists5.npz).
Group of a ticket = what its PC had in the ticket history before the alert Saturday (tickets of the 8 issues resolved before that Saturday 00:00): A a past ticket on the ticket's first issue, B past tickets on other issues only, C none.
Intervals: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired, as in 24-K (same weights).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 nice -n 19 .venv/bin/python docs/build_log/N_24N_scripts/n1_groups_b1.py"""
import os, sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx
from ew.frame_v3b import settings as ST
from ew.kg import settings as KS
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
OUT = ROOT / "reports/n_24n"; OUT.mkdir(exist_ok=True)
K24 = ROOT / "reports/k_24k"
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]
NOTE = np.array([c in kgx.NOTE_ONLY for c in keep])
P = ST.load_population()[["tk", "pc", "resolved", "any_target"] + [f"t{i}" for i in range(8)]]
P["resolved"] = pd.to_datetime(P["resolved"])
pcmap = P.drop_duplicates("tk").set_index("tk")["pc"]
H = P[P["any_target"] & P["resolved"].notna()].reset_index(drop=True)
hfl, hpc, hres = H[[f"t{i}" for i in range(8)]].to_numpy(bool), H["pc"].to_numpy(), H["resolved"].to_numpy("datetime64[ns]")
by_pc = {}
for r, p_ in enumerate(hpc):
    by_pc.setdefault(p_, []).append(r)
by_pc = {k: np.asarray(v) for k, v in by_pc.items()}


def group_of(pcs, sats, issues, allowed=None):
    """A / B / C for (pc, Saturday, issue). `allowed` = optional boolean over the rows of H (a past ticket must also be allowed)."""
    g = np.empty(len(pcs), dtype="U1"); npast = np.zeros(len(pcs), int)
    for k, (p_, d_, i_) in enumerate(zip(pcs, sats, issues)):
        rows = by_pc.get(p_)
        past = rows[hres[rows] < d_] if rows is not None else np.zeros(0, int)
        if allowed is not None and len(past):
            past = past[allowed[past]]
        g[k] = "A" if (len(past) and hfl[past, int(i_)].any()) else ("B" if len(past) else "C"); npast[k] = len(past)
    return g, npast


def boot_w(pcs, n=1000, seed=7):
    codes, uniq = pd.factorize(pcs); W = np.random.RandomState(seed).poisson(1.0, size=(n, len(uniq))).astype(float); return codes, W
def ci(codes, W, d, g):
    per = np.bincount(codes, weights=np.where(g, d, 0.0), minlength=W.shape[1]); s = W @ per
    return float(d[g].sum()), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


LAB = {"B1": "B1 most common fix for the issue", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own history", "NOGRAPH": "ranker without the graph", "LTRH": "ranker with the graph"}
frames = {"validation": ("v2_validation", "validation"), "test": ("v2_test_primary", "test")}
sizes, rows, pair, b1rows, chk = [], [], [], [], []
for fr, (fname, ng) in frames.items():
    t = pd.read_parquet(ROOT / f"results/final_v1/kg/{fname}_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True)
    g_ = pd.read_parquet(K24 / f"_work/nograph_{ng}.parquet"); assert (g_["tk"].to_numpy() == t["tk"].to_numpy()).all()
    for c in g_.columns:
        if c != "tk":
            t[c] = g_[c].to_numpy()
    pcs = pcmap.reindex(t["tk"]).to_numpy(); assert not pd.isna(pcs).any()
    sats = pd.to_datetime(t["s"]).to_numpy("datetime64[ns]")
    grp, npast = group_of(pcs, sats, t["first"].to_numpy())
    codes, W = boot_w(pcs)
    ft, tt = t["true_fixtype"].to_numpy(), t["true_team"].to_numpy()
    kf = ft >= 0; rf = kf & ~NOTE[np.maximum(ft, 0)]; kt = tt >= -1
    subs = (("fix", "fixtype", "right fix, all known types", kf), ("fix", "fixtype", "right fix, real fixes", rf), ("team", "team", "right team, known team", kt))
    for gname in ("all", "A", "B", "C"):
        gm = np.ones(len(t), bool) if gname == "all" else (grp == gname)
        sizes.append(dict(frame=fr, group=gname, scorable_tickets=int(gm.sum()), known_fix_all=int((gm & kf).sum()), real_fix=int((gm & rf).sum()), known_team=int((gm & kt).sum())))
        for kind, k, sname, sm in subs:
            g = gm & sm
            for m in ("B1", "B2", "B3", "NOGRAPH", "LTRH"):
                x = t[f"h3_{k}_{m}"].to_numpy(bool)
                rows.append(dict(frame=fr, group=gname, target=sname, base=int(g.sum()), method=LAB[m], right_in_top3=int(x[g].sum()), share=float(x[g].mean()) if g.sum() else np.nan))
            d = t[f"h3_{k}_LTRH"].to_numpy(float) - t[f"h3_{k}_NOGRAPH"].to_numpy(float)
            v, lo, hi = ci(codes, W, d, g)
            pair.append(dict(frame=fr, group=gname, target=sname, base=int(g.sum()), diff_tickets=v, lo=lo, hi=hi, diff_points=100 * v / max(g.sum(), 1), lo_points=100 * lo / max(g.sum(), 1), hi_points=100 * hi / max(g.sum(), 1)))
    # item 2: ranker with the graph minus B1
    for kind, k, sname, sm in subs:
        d = t[f"h3_{k}_LTRH"].to_numpy(float) - t[f"h3_{k}_B1"].to_numpy(float)
        v, lo, hi = ci(codes, W, d, sm)
        b1rows.append(dict(frame=fr, target=sname, base=int(sm.sum()), ranker_with_graph=int(t[f"h3_{k}_LTRH"].to_numpy(bool)[sm].sum()), B1=int(t[f"h3_{k}_B1"].to_numpy(bool)[sm].sum()), diff_tickets=v, lo=lo, hi=hi,
                           diff_points=100 * v / sm.sum(), lo_points=100 * lo / sm.sum(), hi_points=100 * hi / sm.sum()))
    # controls: (a) group sizes add up; (b) the all-ticket gain equals 24-K's saved paired table
    assert (pd.Series(grp).value_counts().sum() == len(t))
    if fr == "validation":
        # sensitivity: a past ticket must also have a stored text vector (the graph's possible past tickets; validation Saturdays only need the old table)
        old = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk"]); vi = pd.read_parquet(KS.sub("vectors") / "vector_index_full.parquet", columns=["row"])
        has_vec = pd.Series(False, index=old["tk"].to_numpy()); has_vec.iloc[vi["row"].to_numpy()] = True
        allowed = has_vec.reindex(H["tk"].to_numpy()).fillna(False).to_numpy(bool)
        g2, _ = group_of(pcs, sats, t["first"].to_numpy(), allowed)
        chk.append(dict(frame=fr, check="group changed when a past ticket must also have a stored text vector", tickets=int((g2 != grp).sum()), of=len(t),
                        A_B_C_with_vector=" / ".join(str(int((g2 == x).sum())) for x in "ABC"), A_B_C_main=" / ".join(str(int((grp == x).sum())) for x in "ABC")))
    chk.append(dict(frame=fr, check="past tickets (min / median / max) of the PC before the Saturday", tickets=int(npast.min()), of=int(np.median(npast)), A_B_C_with_vector=str(int(npast.max())), A_B_C_main=" / ".join(str(int((grp == x).sum())) for x in "ABC")))
Sz, R, Pp, B1 = pd.DataFrame(sizes), pd.DataFrame(rows), pd.DataFrame(pair), pd.DataFrame(b1rows)
Sz.to_csv(OUT / "item1_group_sizes.csv", index=False); R.to_csv(OUT / "item1_methods_by_group.csv", index=False); Pp.to_csv(OUT / "item1_graph_gain_by_group.csv", index=False); B1.to_csv(OUT / "item2_ranker_minus_B1.csv", index=False)
pd.DataFrame(chk).to_csv(OUT / "item1_checks.csv", index=False)
# control against 24-K saved paired table (ranker with minus without graph, 'all' group)
kp = pd.read_csv(K24 / "item7_given_issue_paired_all.csv")
kp = kp[(kp.a.str.startswith("ranker with the graph")) & (kp.b.str.startswith("ranker without")) & (kp.measure == "top3")]
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(Sz.to_string()); print(R.pivot_table(index=["frame", "target", "group", "base"], columns="method", values="right_in_top3").to_string()); print(Pp.round(1).to_string()); print(B1.round(1).to_string()); print(pd.DataFrame(chk).to_string())
print("24-K saved gain (control):"); print(kp[["frame", "subset", "base", "diff_tickets", "lo", "hi"]].round(1).to_string())
bad = []
for _, r in Pp[Pp.group == "all"].iterrows():
    m = kp[(kp.frame == r.frame) & (kp.base == r.base)]
    if not (len(m) and abs(m.diff_tickets.iloc[0] - r.diff_tickets) < 1e-9 and abs(m.lo.iloc[0] - r.lo) < 1e-6 and abs(m.hi.iloc[0] - r.hi) < 1e-6):
        bad.append((r.frame, r.target))
print("control mismatches:", bad)

# ------------------------------------------------------------------ the 1% list shares (validation, saved lists of 24-E)
L = np.load(ROOT / "reports/e2e_24e/_work/val_lists5.npz", allow_pickle=True)
srows = []
for w in range(5):
    n = int(L[f"n_{w}"][0]); nl = int(round(0.01 * n)); keys = L[f"keys_{w}"][:nl]; top = L[f"top3_{w}"][:nl, 0]
    sat = np.datetime64(str(L[f"sat_{w}"][0]), "ns")
    g, _ = group_of(keys, np.full(nl, sat), top)
    g3 = np.empty(nl, dtype="U1")
    # alternative: A when a past ticket is on ANY of the alert's three issues
    top3 = L[f"top3_{w}"][:nl]
    for k, (p_, i3) in enumerate(zip(keys, top3)):
        rows_ = by_pc.get(p_); past = rows_[hres[rows_] < sat] if rows_ is not None else np.zeros(0, int)
        g3[k] = "A" if (len(past) and hfl[past][:, i3].any()) else ("B" if len(past) else "C")
    srows.append(dict(week=w + 11, saturday=str(sat.astype("datetime64[D]")), alerts=nl, A=int((g == "A").sum()), B=int((g == "B").sum()), C=int((g == "C").sum()),
                      A_any_of_top3=int((g3 == "A").sum()), B_any_of_top3=int((g3 == "B").sum()), C_any_of_top3=int((g3 == "C").sum())))
S = pd.DataFrame(srows); S.to_csv(OUT / "item1_list1pct_groups_by_week.csv", index=False)
mean = {c: float(S[c].mean()) for c in ["alerts", "A", "B", "C", "A_any_of_top3", "B_any_of_top3", "C_any_of_top3"]}
sh = S.copy()
for c in ["A", "B", "C", "A_any_of_top3", "B_any_of_top3", "C_any_of_top3"]:
    sh[c] = 100 * S[c] / S["alerts"]
summary = {"mean_alerts_per_saturday": mean["alerts"], **{f"mean_{c}_count": mean[c] for c in ["A", "B", "C"]}, **{f"mean_share_{c}_pct": float(sh[c].mean()) for c in ["A", "B", "C", "A_any_of_top3", "B_any_of_top3", "C_any_of_top3"]},
           "mean_share_with_any_past_pct": float(((S["A"] + S["B"]) / S["alerts"]).mean() * 100), "total_alerts": int(S["alerts"].sum()), "total_with_past": int((S["A"] + S["B"]).sum())}
pd.DataFrame([summary]).to_csv(OUT / "item1_list1pct_groups_mean.csv", index=False)
print(S.to_string()); print(summary)
