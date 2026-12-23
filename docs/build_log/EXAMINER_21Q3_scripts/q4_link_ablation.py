"""21-Q3 item 4: link ablations on the final graph (GraphH). The walk (personalised PageRank, the saved setting of the ranker) is re-run on the validation queries of 21-L (970 fix-type, 1,305 team tickets, first issue,
true issue given) on the graph of each Saturday with ONE link type removed: PC -> unusual family, PC -> driver, ticket -> hardware model, ticket -> fix history (FIXED_BY; for the team target also ticket -> team).
Walk alone: complete. Ranker with graph: the SAVED ranker (LTRH, results/kgh_v1/alerts_w15/LTRH_*_model.txt) is only applied to the ablated walk scores, with NO refit, so these rows measure how much the saved ranker
leans on each link, they are not a re-trained ablation (a proper ranker ablation needs the training queries re-walked and the ranker refitted, which this part does not do).
Also the text-neighbour baseline (B4: nearest past tickets by vector search; only tickets resolved before each Saturday) from its saved scores.
Run:  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q4_link_ablation.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q3_scripts")
from q3_graph_common import *

import lightgbm as lgb

disk()
meta = json.loads((ALERTS / "LTRH_models.json").read_text())
params = meta["pagerank_setting"]
pairs = validation_pairs()
prim = (pairs.issue == pairs.prim).to_numpy()
log(f"pairs {len(pairs):,}; first issue {int(prim.sum()):,}; fix known {int((prim & (pairs.true_fixtype > -2)).sum())}; team known {int((prim & (pairs.true_team > -2)).sum())}")
use = prim & ((pairs.true_fixtype > -2) | (pairs.true_team > -2)).to_numpy()
Qp = pairs[use][["pc", "issue", "day"]].drop_duplicates().reset_index(drop=True)
row_of = pairs[["pc", "issue", "day"]].merge(Qp.reset_index().rename(columns={"index": "r"}), on=["pc", "issue", "day"], how="left")["r"].to_numpy()   # NaN for pairs not in Q
qk_of_row = pairs[use].assign(r=row_of[use].astype(int)).drop_duplicates("r").sort_values("r")["qk"].to_numpy()
assert len(qk_of_row) == len(Qp)
log(f"distinct walk queries {len(Qp):,}")

W = world()
disk()
VARIANTS = ["full graph", "PC -> unusual family", "PC -> driver", "ticket -> hardware model", "ticket -> fix history", "ticket -> team"]
walk = {}
for v in VARIANTS:
    f = RES3 / f"q4_walk_{v.replace(' ', '_').replace('>', 'to')}.npz"
    if f.exists():
        z = np.load(f)
        walk[v] = {"fixtype": z["fixtype"], "team": z["team"]}
        continue
    walk[v] = score_walk(W, Qp, params, v)
    np.savez_compressed(f, **walk[v])
    log(f"free disk {disk():.1f} GB")

# ---- controls: the full-graph walk equals the saved PRH scores, the saved ranker on it equals the saved LTRH scores
boost = {k: lgb.Booster(model_file=str(ALERTS / meta["kinds"][k]["model_file"])) for k in K.KINDS}
B = {}
for kind in K.KINDS:
    b2c, b3c = chosen("B2", kind), chosen("B3", kind)
    B[kind] = (np.load(SC / f"B1_0_{kind}_V.npy")[qk_of_row], np.load(SC / f"B2_{b2c}_{kind}_V.npy")[qk_of_row], np.load(SC / f"B3_{b3c}_{kind}_V.npy")[qk_of_row])


def ranker(kind, pr):
    F = K.features(None, kind, B[kind][0], B[kind][1], B[kind][2], pr, Qp["issue"].to_numpy())
    return boost[kind].predict(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)


ctrl = []
for kind in K.KINDS:
    prh = np.load(ROOT / "results" / "kgh_v1" / "scores" / f"PRH_{kind}_V.npy")[qk_of_row]
    ltrh = np.load(ROOT / "results" / "kgh_v1" / "scores" / f"LTRH_{kind}_V.npy")[qk_of_row]
    r_full = ranker(kind, walk["full graph"][kind])
    ctrl.append({"target": kind, "queries": len(Qp), "walk_largest_abs_difference_to_saved_PRH": float(np.abs(walk["full graph"][kind] - prh).max()),
                 "ranker_on_new_walk_largest_abs_difference_to_saved_LTRH": float(np.abs(r_full - ltrh).max()),
                 "ranker_top3_identical_share": float((np.argsort(-r_full, 1, kind="stable")[:, :3] == np.argsort(-ltrh, 1, kind="stable")[:, :3]).all(1).mean())})
pd.DataFrame(ctrl).to_csv(OUT / "q4_controls.csv", index=False)
print(pd.DataFrame(ctrl).to_string())

# ---- B4 (text nearest neighbours; history only), as h2_run b4_scores
z4 = np.load(ROOT / "results" / "kg_v2" / "eval" / "scores.npz")
q2 = pd.read_parquet(ROOT / "results" / "kg_v2" / "eval" / "queries.parquet")
m4 = pairs[["pc", "issue", "day"]].merge(q2.reset_index().rename(columns={"index": "q2"}), on=["pc", "issue", "day"], how="left")["q2"]
ok4 = m4.notna().to_numpy()
from ew.kg_v2 import targets as TG2
c50 = TG2.build(W.D)["fixtype"].classes
b4 = {"fixtype": z4["fixtype__B4"][:, [c50.index(c) for c in W.target["fixtype"].classes]], "team": z4["team__B4"]}

# ---- tables
rows, drows = [], []
for kind, tn, nm in (("fixtype", "true_fixtype", "right fix"), ("team", "true_team", "right team")):
    sel = prim & (pairs[tn] > -2).to_numpy()
    sub = pairs[sel].reset_index(drop=True)
    true = sub[tn].to_numpy()
    r_ = row_of[sel].astype(int)
    mult = E2.mult_for(sub["pc"].to_numpy())
    allg = np.ones(len(sub), bool)
    H = {}
    for v in VARIANTS:
        if kind == "fixtype" and v == "ticket -> team":
            continue
        H[("walk alone", v)] = E2.hit_arrays(walk[v][kind][r_], true)["h3"]
        H[("saved ranker on the ablated walk (no refit)", v)] = E2.hit_arrays(ranker(kind, walk[v][kind])[r_], true)["h3"]
    keep_ = ok4[sel]
    h4 = np.zeros(len(sub), bool)
    h4[keep_] = E2.hit_arrays(b4[kind][m4.to_numpy()[sel][keep_].astype(int)], true[keep_])["h3"]
    log(f"  B4 [{kind}]: {int(keep_.sum())} of {len(sub)} tickets found in the saved B4 queries")
    H[("text nearest neighbours (B4, history only)", "no graph")] = h4
    H[("ranker without graph (no walk input)", "no graph")] = E2.hit_arrays(np.load(ROOT / "results" / "improve_v1" / "kg" / f"LTRNOPR_{kind}_V.npy")[sub["qk"].to_numpy()], true)["h3"]
    H[("saved ranker, full graph (as run)", "full graph")] = E2.hit_arrays(np.load(ROOT / "results" / "kgh_v1" / "scores" / f"LTRH_{kind}_V.npy")[sub["qk"].to_numpy()], true)["h3"]
    for (meth, v), h in H.items():
        val, lo, hi = E2.interval(mult, allg, h.astype(float))
        rows.append({"target": nm, "method": meth, "link removed": v, "tickets": len(sub), "right_in_top3": int(h.sum()), "pct": 100 * val, "lo": 100 * lo, "hi": 100 * hi})
        base_key = (meth, "full graph")
        if v not in ("full graph", "no graph") and base_key in H:
            d = h.astype(float) - H[base_key].astype(float)
            dv, dlo, dhi = E2.interval(mult, allg, d)
            drows.append({"target": nm, "method": meth, "link removed": v, "tickets": len(sub), "change_vs_full_graph_points": 100 * dv, "lo": 100 * dlo, "hi": 100 * dhi, "tickets_change": int(round(d.sum()))})
R = pd.DataFrame(rows)
R.to_csv(OUT / "q4_link_ablation.csv", index=False)
D = pd.DataFrame(drows)
D.to_csv(OUT / "q4_link_ablation_changes.csv", index=False)
pd.set_option("display.width", 250)
print(R.round(1).to_string()); print(D.round(1).to_string())
log(f"done; free disk {disk():.1f} GB")
