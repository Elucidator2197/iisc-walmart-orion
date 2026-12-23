"""24-K item 7 (part): the learned ranker WITHOUT the graph (same LightGBM LambdaRank, the 7 inputs left when the PageRank share and rank are dropped), on the validation (1,346) and test (747) scorable tickets, given the issue.
REFIT (listed in K_24K.md): the ranker without the graph was never saved as a model (only its 1,641 validation scores of the sampled queries). Refit with exactly the recorded setting (results/compare_v1 chosen LTR setting per
target), seed 0, the same training queries as LTRH (4,543 distinct queries; GraphH inputs B1/B2/B3 of results/kgh_v1/scores and compare_v1). Control: the refit WITH the PageRank inputs must reproduce the saved LTRH validation scores
(results/kgh_v1/scores/LTRH_*_V.npy) exactly; if not, stop. Scoring: B1/B2/B3 of the extended world (final_v1.kgx) for the queries (PC, first issue, Saturday) exactly as block 2, then the 7-input ranker.
Check: B1/B2/B3 hits equal the saved flags. Models saved to models/k_24k/ (LightGBM text files). Test weeks are opened here (allowed).
Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/K_24K_scripts/k2_ranker_without_graph.py"""
import os, sys, time, shutil, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
import duckdb, lightgbm as lgb
import numpy as np, pandas as pd
from ew import algos
from ew.compare_v1 import kg as K, kgh, settings as S
from ew.core import paths
from ew.final_v1 import block2 as B2, kgx
from ew.kg_v2 import evaluate as E2
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
MOD = ROOT / "models/k_24k"; WK = ROOT / "reports/k_24k/_work"; WK.mkdir(parents=True, exist_ok=True)
NO_PR = [0, 1, 2, 4, 5, 7, 8]
RES = paths.get_results_dir("kgh_v1"); SC = K.sdir("scores")
con = duckdb.connect(); con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{WK / 'tmp'}'")
Wo = kgh.WorldH(lg); Wo._con = con
P = K.Prep(lg, world=Wo)
models, rec_set = {}, {}
for kind in K.KINDS:
    rec = K.chosen("LTR", kind); cB2, cB3 = K.chosen("B2", kind), K.chosen("B3", kind)
    ld = lambda m, r, part: np.load(SC / f"{m}_{r['setting_index']}_{kind}_{part}.npy")
    prT, prV = np.load(RES / "scores" / f"PRH_{kind}_T.npy"), np.load(RES / "scores" / f"PRH_{kind}_V.npy")
    FT = K.features(P, kind, np.load(SC / f"B1_0_{kind}_T.npy"), ld("B2", cB2, "T"), ld("B3", cB3, "T"), prT, P.train_q["issue"].to_numpy())
    FV = K.features(P, kind, np.load(SC / f"B1_0_{kind}_V.npy"), ld("B2", cB2, "V"), ld("B3", cB3, "V"), prV, P.val_q["issue"].to_numpy())
    true = P.train[f"true_{kind}"].to_numpy(); L = FT.shape[1]; tr = np.flatnonzero(true >= 0)
    y = np.zeros((len(tr), L), dtype=int); y[np.arange(len(tr)), true[tr]] = 1
    out = {}
    for tag, cols in (("with_graph_control", list(range(FT.shape[2]))), ("no_graph", NO_PR)):
        X = FT[P.train_qk[tr]][:, :, cols].reshape(-1, len(cols))
        m = algos.build("kg", "lambdarank", {**rec["setting"], "n_jobs": 1}, S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
        out[tag] = m
    sc = out["with_graph_control"].score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)
    saved = np.load(RES / "scores" / f"LTRH_{kind}_V.npy")
    assert float(np.abs(sc - saved).max()) == 0.0, f"control failed for {kind}: {np.abs(sc - saved).max()}"
    lg(f"[{kind}] control: refit with the graph inputs reproduces the saved LTRH validation scores exactly ({len(saved):,} queries); setting {rec['setting']}; {len(tr):,} training tickets")
    out["no_graph"].model.booster_.save_model(str(MOD / f"ranker_no_graph_{kind}.txt"))
    models[kind] = out["no_graph"].model.booster_; rec_set[kind] = {"setting": rec["setting"], "training_tickets": int(len(tr)), "inputs": NO_PR, "seed": S.SEED}
    # saved-score comparison on the old validation queries: no-graph vs with graph (sampled queries), for the record
    sv = models[kind].predict(FV[:, :, NO_PR].reshape(-1, len(NO_PR))).reshape(FV.shape[0], L).astype(np.float32)
    np.save(WK / f"nograph_old_val_{kind}.npy", sv)
(MOD / "ranker_no_graph_models.json").write_text(json.dumps(rec_set, indent=1, default=str))
# ---------------------------------------------------------------- the two frames
meta, boosters = B2.load_models()
W = kgx.world(now_families=True, log=lg)
for fr, fname, fam in (("validation", "v2_validation", True), ("test", "v2_test_primary", False)):
    if not fam:
        B2.reset_now_families(W, False)
    t = pd.read_parquet(ROOT / f"results/final_v1/kg/{fname}_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True)
    tb = W.table; row_of = pd.Series(np.arange(len(tb)), index=tb["tk"].to_numpy()); r = row_of.reindex(t["tk"].to_numpy()).to_numpy().astype(int)
    pc = tb["pc"].to_numpy()[r]; sat = pd.to_datetime(t["s"]).astype("datetime64[ns]"); first = t["first"].to_numpy().astype(int)
    kgx.add_pcs(W, list(pc))
    Q = pd.DataFrame({"pc": pc, "issue": first, "day": sat}); Qg = Q.drop_duplicates().reset_index(drop=True)
    qg = Q.merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
    res = pd.DataFrame({"tk": t["tk"].to_numpy()})
    for kind in K.KINDS:
        s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
        b1, b2, b3 = W.score("B1", {}, kind, Qg), W.score("B2", s2, kind, Qg), W.score("B3", s3, kind, Qg)
        F = K.features(None, kind, b1, b2, b3, np.zeros_like(b1), Qg["issue"].to_numpy())[:, :, NO_PR]
        ng = models[kind].predict(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)
        key = "fixtype" if kind == "fixtype" else "team"; true = t[f"true_{key}"].to_numpy()
        for nm, sc in (("B1", b1), ("B2", b2), ("B3", b3)):
            h = E2.hit_arrays(sc[qg], true)
            assert (h["h3"] == t[f"h3_{key}_{nm}"].to_numpy()).all() and (h["h1"] == t[f"h1_{key}_{nm}"].to_numpy()).all(), (fr, kind, nm)
        h = E2.hit_arrays(ng[qg], true)
        res[f"h3_{key}_NOGRAPH"], res[f"h1_{key}_NOGRAPH"] = h["h3"], h["h1"]
    res.to_parquet(WK / f"nograph_{fr}.parquet", index=False)
    lg(f"{fr}: {len(t)} scorable tickets, {len(Qg)} queries; B1/B2/B3 hits equal the saved flags; no-graph ranker scored")
lg("done")
