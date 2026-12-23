"""24-N item 3: link ablations of the walk (thesis Table C.5) on the 1,346 validation tickets (first issue given), weekly frame.
The saved walk (personalised PageRank, the kept setting of results/kgh_v1/alerts_w15/LTRH_models.json) is re-run on the graph of each validation Saturday, with the full graph and with ONE link type removed
(PC -> unusual family, PC -> installed driver, past ticket -> hardware model; ablate() of the 21-Q3 shared code: the seeds that rest on the removed link go too). Walk alone, and the SAVED ranker (LTRH, no refit) fed the ablated walk scores.
Nothing is fitted. World: the 21-L world (tickets opened before 7 Sep = the graph of every validation Saturday, as kgx documents) plus the query PCs that are no node yet (kgx.add_pcs).
Controls before any ablation: B1/B2/B3 flags, the full-graph walk flags and the saved-ranker flags equal the saved per-ticket flags of FINAL_V1 block 2 (v2_validation) for all 1,346 tickets, both targets; if not, stop.
Effort guard: the full-graph run is timed (graph build and walk apart); if full + the three ablations would take more than 2 h at nice 19, only the full graph and the ticket -> hardware model ablation are run and the estimate for the rest is written.
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 nice -n 19 .venv/bin/python docs/build_log/N_24N_scripts/n2_link_ablation.py"""
import os, sys, time, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "docs/build_log/EXAMINER_21Q3_scripts"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
import q3_graph_common as Q3
from ew.compare_v1 import kg as K
from ew.final_v1 import block2 as B2, kgx
from ew.kg_v2 import evaluate as E2, targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.frame_v3b import settings as ST
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:7.0f} s] {m}", flush=True)
OUT = ROOT / "reports/n_24n"; WK = OUT / "_work"; WK.mkdir(parents=True, exist_ok=True)
def disk():
    g = shutil.disk_usage(ROOT).free / 1e9
    if g < 5: lg(f"STOP: free disk {g:.1f} GB under 5 GB"); sys.exit(2)
    return g
disk()
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]; NOTE = np.array([c in kgx.NOTE_ONLY for c in keep])
meta, boosters = B2.load_models()
params = meta["pagerank_setting"]
t = pd.read_parquet(ROOT / "results/final_v1/kg/v2_validation_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True); assert len(t) == 1346
P = ST.load_population(); pcs = P.drop_duplicates("tk").set_index("tk")["pc"].reindex(t["tk"]).to_numpy()
sat = pd.to_datetime(t["s"]).astype("datetime64[ns]"); first = t["first"].to_numpy().astype(int)
W = Q3.world(); lg("world built")
kgx.add_pcs(W, list(pcs), lg)
Q = pd.DataFrame({"pc": pcs, "issue": first, "day": sat}); Qg = Q.drop_duplicates().reset_index(drop=True)
qg = Q.merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
lg(f"{len(t)} tickets, {len(Qg)} distinct queries on {Qg['day'].nunique()} Saturdays")
B = {}
for kind in K.KINDS:
    s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
    B[kind] = (W.score("B1", {}, kind, Qg), W.score("B2", s2, kind, Qg), W.score("B3", s3, kind, Qg))
    key = "fixtype" if kind == "fixtype" else "team"; true = t[f"true_{key}"].to_numpy()
    for nm, sc in zip(("B1", "B2", "B3"), B[kind]):
        h = E2.hit_arrays(sc[qg], true)
        assert (h["h3"] == t[f"h3_{key}_{nm}"].to_numpy()).all() and (h["h1"] == t[f"h1_{key}_{nm}"].to_numpy()).all(), (kind, nm)
lg("control 1: B1/B2/B3 flags equal the saved flags (1,346 tickets, both targets)")
def ranker(kind, pr):
    F = K.features(None, kind, B[kind][0], B[kind][1], B[kind][2], pr, Qg["issue"].to_numpy())
    return boosters[kind].predict(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)
def flags(sc, kind):
    key = "fixtype" if kind == "fixtype" else "team"
    return E2.hit_arrays(sc[qg], t[f"true_{key}"].to_numpy())["h3"]
# ---- timing: graph build for the five Saturdays, then the full walk
tm = {}
t1 = time.time()
for hl in sorted({v["half_life"] for v in params.values()}):
    for day in sorted(Qg["day"].unique()):
        W.graph_h(pd.Timestamp(day), hl)
tm["graph_build_s"] = time.time() - t1; lg(f"graphs of the 5 Saturdays built: {tm['graph_build_s']:.0f} s")
t1 = time.time(); walk = {"full graph": Q3.score_walk(W, Qg, params, "full graph")}; tm["walk_full_s"] = time.time() - t1; lg(f"full-graph walk: {tm['walk_full_s']:.0f} s")
t1 = time.time(); g0 = W.graph_h(pd.Timestamp(sorted(Qg["day"].unique())[0]), list(params.values())[0]["half_life"]); _ = Q3.ablate(g0, "PC -> driver"); tm["ablate_copy_one_day_s"] = time.time() - t1
for kind in K.KINDS:
    key = "fixtype" if kind == "fixtype" else "team"; tr = t[f"true_{key}"].to_numpy()
    assert (flags(walk["full graph"][kind], kind) == t[f"h3_{key}_PRH"].to_numpy()).all(), f"control 2 failed {kind}"
    assert (flags(ranker(kind, walk["full graph"][kind]), kind) == t[f"h3_{key}_LTRH"].to_numpy()).all(), f"control 3 failed {kind}"
lg("controls 2 and 3: the full-graph walk and the saved ranker on it give the saved top-three flags for all 1,346 tickets, both targets")
est_one = tm["walk_full_s"] + tm["ablate_copy_one_day_s"] * 5
tm["estimate_four_runs_s"] = tm["graph_build_s"] + tm["walk_full_s"] + 3 * est_one
VARS = ["full graph", "PC -> unusual family", "PC -> driver", "ticket -> hardware model"]
run_all = tm["estimate_four_runs_s"] <= 7200
todo = VARS if run_all else ["full graph", "ticket -> hardware model"]
tm["ran_all_variants"] = bool(run_all); tm["estimate_each_ablation_s"] = est_one
lg(f"estimate: graph build {tm['graph_build_s']:.0f} s + full {tm['walk_full_s']:.0f} s + 3 x {est_one:.0f} s = {tm['estimate_four_runs_s']:.0f} s; limit 7,200 s -> running {todo}")
(OUT / "item3_timing.json").write_text(json.dumps(tm, indent=1))
for v in todo[1:]:
    t1 = time.time(); walk[v] = Q3.score_walk(W, Qg, params, v); tm[f"walk_{v}_s"] = time.time() - t1; lg(f"{v}: {tm[f'walk_{v}_s']:.0f} s, free disk {disk():.1f} GB")
    (OUT / "item3_timing.json").write_text(json.dumps(tm, indent=1))
tm["total_s"] = time.time() - T0; (OUT / "item3_timing.json").write_text(json.dumps(tm, indent=1))
# ---- tables
codes, uniq = pd.factorize(pcs); Wt = np.random.RandomState(7).poisson(1.0, size=(1000, len(uniq))).astype(float)
def ci(d, g):
    per = np.bincount(codes, weights=np.where(g, d, 0.0), minlength=len(uniq)); s = Wt @ per
    return float(d[g].sum()), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))
ft, tt = t["true_fixtype"].to_numpy(), t["true_team"].to_numpy(); kf = ft >= 0; rf = kf & ~NOTE[np.maximum(ft, 0)]; kt = tt >= -1
subs = (("fixtype", "right fix, all known types", kf), ("fixtype", "right fix, real fixes", rf), ("team", "right team, known team", kt))
H, rows, pair = {}, [], []
for v in todo:
    for kind in K.KINDS:
        H[("walk alone", v, kind)] = flags(walk[v][kind], kind)
        H[("saved ranker on this walk (no refit)", v, kind)] = flags(ranker(kind, walk[v][kind]), kind)
for (meth, v, kind), h in H.items():
    for k_, sname, g in subs:
        if k_ != kind: continue
        rows.append(dict(method=meth, link_removed=v, target=sname, base=int(g.sum()), right_in_top3=int(h[g].sum()), share=float(h[g].mean())))
        if v != "full graph":
            d = h.astype(float) - H[(meth, "full graph", kind)].astype(float); val, lo, hi = ci(d, g)
            pair.append(dict(method=meth, link_removed=v, target=sname, base=int(g.sum()), diff_tickets=val, lo=lo, hi=hi, diff_points=100 * val / g.sum(), lo_points=100 * lo / g.sum(), hi_points=100 * hi / g.sum()))
R, Pp = pd.DataFrame(rows), pd.DataFrame(pair)
R.to_csv(OUT / "item3_link_ablation_counts.csv", index=False); Pp.to_csv(OUT / "item3_link_ablation_paired.csv", index=False)
pd.set_option("display.width", 250); print(R.to_string()); print(Pp.round(1).to_string()); print(json.dumps(tm, indent=1))
# links removed (last Saturday's graph) for the record
lg(f"done; total {tm['total_s']:.0f} s; free disk {disk():.1f} GB")
