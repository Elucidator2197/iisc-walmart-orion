"""24-P item 7: text neighbours alone (B4 of kg_v2: vote of the 5 nearest past tickets, FAISS, cosine weights) on the 1,346 scorable validation tickets, against the walk on the final graph (thesis Table C.5).
NOTHING IS EMBEDDED AND NOTHING IS FITTED. B4 as defined and saved in kg_v2 does not search with the query ticket's own text: its query vector is the mean of the vectors of the PC's OWN PAST tickets (resolved before the Saturday),
else the centroid of the issue's incident groups on the PC's hardware model (ew.kg.evaluate.query_vectors, reused unchanged). The store holds every past ticket (24-N item 4: 0 missing on every Saturday), so
the 375 query tickets without a stored vector are not needed. Votes: the 5 nearest past tickets about the issue (resolved before the Saturday) among the 300 nearest; labels = the 50 fix types of kg_v2 (as the saved scores;
the 41 kept columns are taken afterwards) and the 205 teams.
Controls, in this order, before any B4 number is written (stop if one fails):
  C1 the full-graph walk (PRH) gives the saved top-three flags of FINAL_V1 block 2 for all 1,346 tickets, and the counts 518 of 1,000 (fix) and 962 of 1,308 (team);
  C2 B1/B2/B3 flags equal the saved flags;
  C3 the paired-interval code reproduces the saved 24-K row (walk minus B3, right fix, all known: -2 [-27.025, +22]);
  C4 this B4 run reproduces the SAVED B4 scores (results/kg_v2/eval/scores.npz) top-three for every query of the 1,346 that is in the saved query list.
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 nice -n 19 .venv/bin/python docs/build_log/P_24P_scripts/p7_text_neighbours.py"""
import os, sys, time, json, shutil, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "docs/build_log/EXAMINER_21Q3_scripts"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
import q3_graph_common as Q3
from ew import algos
from ew.compare_v1 import kg as K
from ew.final_v1 import block2 as B2, kgx
from ew.kg import evaluate as EV, vectors as VC
from ew.kg_v2 import evaluate as E2, targets as TG2, settings as S2
from ew.compare_v1.kgw import GENERIC
from ew.frame_v3b import settings as ST
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:7.0f} s] {m}", flush=True)
OUT = ROOT / "reports/p_24p"; OUT.mkdir(parents=True, exist_ok=True)
def disk():
    g = shutil.disk_usage(ROOT).free / 1e9
    if g < 5: lg(f"STOP: free disk {g:.1f} GB under 5 GB"); sys.exit(2)
    return g
disk()
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]; NOTE = np.array([c in kgx.NOTE_ONLY for c in keep])
meta, boosters = B2.load_models(); params = meta["pagerank_setting"]
t = pd.read_parquet(ROOT / "results/final_v1/kg/v2_validation_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True); assert len(t) == 1346
P = ST.load_population(); pcs = P.drop_duplicates("tk").set_index("tk")["pc"].reindex(t["tk"]).to_numpy()
sat = pd.to_datetime(t["s"]).astype("datetime64[ns]"); first = t["first"].to_numpy().astype(int)
W = Q3.world(); lg("world built")
kgx.add_pcs(W, list(pcs), lg)
Q = pd.DataFrame({"pc": pcs, "issue": first, "day": sat}); Qg = Q.drop_duplicates().reset_index(drop=True)
qg = Q.merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
lg(f"{len(t)} tickets, {len(Qg)} distinct queries on {Qg['day'].nunique()} Saturdays")
ft, tt = t["true_fixtype"].to_numpy(), t["true_team"].to_numpy(); kf = ft >= 0; rf = kf & ~NOTE[np.maximum(ft, 0)]; kt = tt >= -1
assert (kf.sum(), rf.sum(), kt.sum()) == (1000, 713, 1308), (kf.sum(), rf.sum(), kt.sum())
# ---- C2: B1/B2/B3 as saved
B = {}
for kind in K.KINDS:
    s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
    B[kind] = (W.score("B1", {}, kind, Qg), W.score("B2", s2, kind, Qg), W.score("B3", s3, kind, Qg))
    key = "fixtype" if kind == "fixtype" else "team"; true = t[f"true_{key}"].to_numpy()
    for nm, sc in zip(("B1", "B2", "B3"), B[kind]):
        h = E2.hit_arrays(sc[qg], true)
        assert (h["h3"] == t[f"h3_{key}_{nm}"].to_numpy()).all() and (h["h1"] == t[f"h1_{key}_{nm}"].to_numpy()).all(), ("C2", kind, nm)
lg("C2 passed: B1/B2/B3 flags equal the saved flags (1,346 tickets, both targets)")
# ---- C1: the walk
walk = Q3.score_walk(W, Qg, params, "full graph"); lg("full-graph walk done")
def flags(sc, kind):
    key = "fixtype" if kind == "fixtype" else "team"
    return E2.hit_arrays(sc[qg], t[f"true_{key}"].to_numpy())["h3"]
for kind in K.KINDS:
    key = "fixtype" if kind == "fixtype" else "team"
    assert (flags(walk[kind], kind) == t[f"h3_{key}_PRH"].to_numpy()).all(), f"C1 failed {kind}"
hw_fix, hw_team = flags(walk["fixtype"], "fixtype"), flags(walk["team"], "team")
n_fix, n_team = int(hw_fix[kf].sum()), int(hw_team[kt].sum())
assert (n_fix, n_team) == (518, 962), f"C1 failed: walk gives {n_fix} / {n_team}, not 518 / 962"
lg(f"C1 passed: the walk reproduces the saved flags and the counts {n_fix} of {int(kf.sum())} (fix) and {n_team} of {int(kt.sum())} (team)")
# ---- C3: the interval code
codes, uniq = pd.factorize(pcs); Wt = np.random.RandomState(7).poisson(1.0, size=(1000, len(uniq))).astype(float)
def ci(d, g):
    per = np.bincount(codes, weights=np.where(g, d, 0.0), minlength=len(uniq)); s = Wt @ per
    return float(d[g].sum()), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))
h3b3 = t["h3_fixtype_B3"].to_numpy()
v, lo, hi = ci(hw_fix.astype(float) - h3b3.astype(float), kf)
sv = pd.read_csv(ROOT / "reports/k_24k/item7_given_issue_paired_saved.csv")
r = sv[(sv["frame"] == "validation (stored family scores)") & (sv["target"] == "fix") & (sv["subset"] == "all known types") & (sv["a"] == "PRH") & (sv["b"] == "B3") & (sv["measure"] == "top3")].iloc[0]
assert (round(v, 3), round(lo, 3), round(hi, 3)) == (round(r["diff_tickets"], 3), round(r["lo"], 3), round(r["hi"], 3)), (v, lo, hi, r.to_dict())
lg(f"C3 passed: paired interval code reproduces the saved row walk minus B3 = {v:+.0f} [{lo:+.3f}, {hi:+.0f}]")
# ---- B4
import faiss
Vv, vi = VC.load_vectors()
store = algos.build("vector_store", "faiss_flat", None, S2.SEED).fit(Vv, np.arange(len(vi), dtype=np.int64), {"day": vi["day"].to_numpy(float)})
vi_row = vi["row"].to_numpy()
Qv, own = EV.query_vectors(W.ctx, Qg[["pc", "issue", "day"]]); lg(f"query vectors: the PC's own past tickets for {own.mean()*100:.0f}% of the {len(Qg)} queries, the group centroid for the rest")
b = W.base
ft50 = TG2.build(W.D)["fixtype"]
def relabel(lab, classes):
    inp = copy.copy(b); inp.fix = lab[b.rows]; inp.classes = list(classes); return inp
inp4 = {"fixtype": relabel(ft50.labels, ft50.classes), "team": relabel(W.team_t.labels, W.team_t.classes)}
from ew.kg_v2 import context as CX
nrows = len(W.D.t)
pcix_all = np.array([b.pc_ix[p] for p in Qg["pc"]])
b4 = {k: np.zeros((len(Qg), len(inp4[k].classes)), dtype=np.float32) for k in inp4}
for kind in inp4:
    for day, idx in Qg.groupby("day").groups.items():
        idx = np.asarray(idx); day = pd.Timestamp(day)
        c = CX.DayContext(inp4[kind], day, None, None, store.search, vi_row, nrows)
        r_ = algos.build("kg", "vote_knn", {"k": 5, "depth": 300}, S2.SEED).fit(c, day)
        pcix = pcix_all[idx]
        q = {"pc": pcix, "issue": Qg["issue"].to_numpy()[idx].astype(int), "model": b.model_of[pcix], "qvec": Qv[idx]}
        b4[kind][idx] = r_.score(q)
    lg(f"B4 {kind} scored")
# ---- C4: against the saved B4 scores (queries present in the saved list)
z4 = np.load(ROOT / "results/kg_v2/eval/scores.npz"); q2 = pd.read_parquet(ROOT / "results/kg_v2/eval/queries.parquet")
m4 = Qg[["pc", "issue", "day"]].merge(q2.reset_index().rename(columns={"index": "q2"}), on=["pc", "issue", "day"], how="left")["q2"]; ok4 = m4.notna().to_numpy(); mi = m4.to_numpy()[ok4].astype(int)
ctl = []
for kind, zk in (("fixtype", "fixtype__B4"), ("team", "team__B4")):
    a = np.argsort(-b4[kind][ok4], 1, kind="stable")[:, :3]; s = np.argsort(-z4[zk][mi], 1, kind="stable")[:, :3]
    same = (a == s).all(1).mean(); ctl.append(dict(target=kind, queries_in_saved_list=int(ok4.sum()), of_queries=len(Qg), top3_identical_share=float(same), max_abs_score_difference=float(np.abs(b4[kind][ok4] - z4[zk][mi]).max())))
    assert same == 1.0, f"C4 failed {kind}: {same}"
pd.DataFrame(ctl).to_csv(OUT / "item7_controls_b4_vs_saved.csv", index=False); lg(f"C4 passed: {ctl}")
# ---- tables
cls41 = [c for c in ft50.classes]
sel41 = [list(ft50.classes).index(c) for c in W.target["fixtype"].classes]
S4 = {"fixtype": b4["fixtype"][:, sel41], "team": b4["team"]}
hb4 = {"fixtype": flags(S4["fixtype"], "fixtype"), "team": flags(S4["team"], "team")}
hw = {"fixtype": hw_fix, "team": hw_team}
subs = (("fixtype", "right fix, all known types", kf), ("fixtype", "right fix, real fixes", rf), ("team", "right team, known team", kt))
rows = []
for k_, sname, g in subs:
    a, w_ = hb4[k_], hw[k_]
    d = a.astype(float) - w_.astype(float); val, lo, hi = ci(d, g)
    rows.append(dict(target=sname, base=int(g.sum()), text_neighbours_right_in_top3=int(a[g].sum()), walk_right_in_top3=int(w_[g].sum()), diff_text_minus_walk=val, lo=lo, hi=hi,
                     text_share=float(a[g].mean()), walk_share=float(w_[g].mean())))
R = pd.DataFrame(rows); R.to_csv(OUT / "item7_text_neighbours_vs_walk.csv", index=False)
pd.set_option("display.width", 250); print(R.round(3).to_string())
json.dump({"queries": len(Qg), "own_vector_share": float(own.mean()), "seconds": time.time() - T0, "embedded_new_tickets": 0, "fitted": 0}, open(OUT / "item7_run.json", "w"), indent=1)
lg(f"done; total {time.time()-T0:.0f} s; free disk {disk():.1f} GB")
