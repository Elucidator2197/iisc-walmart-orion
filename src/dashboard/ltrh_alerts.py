"""Step 21-D3: LTRH fix and team for the alerts of the week-15 1% list. One deterministic refit of the ranker (allowed for this step only), then inference.

Run (project folder, one thread):
    EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.ltrh_alerts

1. The ranker of fit_ltr in docs/build_log/KG_H_V1_scripts/h2_run.py (LightGBM LambdaRank, 200 trees, seed 0, 9 inputs, n_jobs 1; training-week queries only, GraphH PageRank inputs from results/kgh_v1/scores/PRH_*_T.npy)
   is refitted for fix types and teams, the 1,641 validation queries are re-scored with it and compared with results/kgh_v1/scores/LTRH_{fixtype,team}_V.npy: the largest absolute difference must be 0 and the top 3 identical
   on all 1,641 queries; if not, the run stops before anything else is written.
2. Both models are saved (LightGBM text files) with a small JSON under results/kgh_v1/alerts_w15/, reloaded from the files and checked once more.
3. Every PC-issue alert of the week-15 1% list whose PC is a node of the knowledge-graph world is a query built as the validation queries are (same World / Prep / score / score_pr_h / features code): B1, B2, B3 with the chosen
   settings, GraphH PageRank, the ranker. Top 3 fix types and top 3 teams with scores are saved. Alerts that match one of the 1,641 validation queries are checked against the saved rows (all five score arrays and the top 3).
Alerts whose PC is not in the world (a PC with no ticket of the eight issues in the study data: base.pc_ix has no entry for it, so the validation code cannot build a query; the validation alert queries were filtered the same way)
are listed as not scored. Test weeks and live weeks are never read.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kg as K
from ew.compare_v1 import kgh
from ew.compare_v1 import settings as S
from ew.core import paths

FLOOR = 14.0
WEEK = 36                                                           # week 15 of the thesis
t0 = time.time()
ROOT = paths.get_root()
RES = paths.get_results_dir("kgh_v1")
OUT = RES / "alerts_w15"
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "run.log"


def log(m):
    line = time.strftime("%H:%M:%S ") + f"[{time.time() - t0:5.0f} s] " + m
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def disk():
    g = shutil.disk_usage(ROOT).free / 1e9
    if g < FLOOR:
        log(f"STOP: free disk {g:.1f} GB is under {FLOOR:.0f} GB")
        sys.exit(2)
    return g


def top3(sc):
    return np.argsort(-sc, 1, kind="stable")[:, :3]


disk()
con = duckdb.connect()
con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{ROOT / 'results' / 'direct_daily_v1' / '_tmp'}'")
W = kgh.WorldH(log)
W._con = con
P = K.Prep(log, world=W)
base = W.base
SC = K.sdir("scores")
chosen_pr = {k: K.chosen("PR", k) for k in K.KINDS}
pr_setting = {k: chosen_pr[k]["setting"] for k in K.KINDS}
prh = {(k, p): np.load(RES / "scores" / f"PRH_{k}_{p}.npy") for k in K.KINDS for p in "TV"}
log(f"free disk {disk():.1f} GB; PageRank settings {pr_setting}")


# ---------------------------------------------------------------------------------------------- 1. the refit (fit_ltr of h2_run.py, returning the model)
def fit_ltr(kind):
    rec = K.chosen("LTR", kind)
    cB2, cB3 = K.chosen("B2", kind), K.chosen("B3", kind)
    ld = lambda m, r, part: np.load(SC / f"{m}_{r['setting_index']}_{kind}_{part}.npy")
    FT = K.features(P, kind, np.load(SC / f"B1_0_{kind}_T.npy"), ld("B2", cB2, "T"), ld("B3", cB3, "T"), prh[(kind, "T")], P.train_q["issue"].to_numpy())
    FV = K.features(P, kind, np.load(SC / f"B1_0_{kind}_V.npy"), ld("B2", cB2, "V"), ld("B3", cB3, "V"), prh[(kind, "V")], P.val_q["issue"].to_numpy())
    true = P.train[f"true_{kind}"].to_numpy()
    L = FT.shape[1]
    tr = np.flatnonzero(true >= 0)
    X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
    y = np.zeros((len(tr), L), dtype=int)
    y[np.arange(len(tr)), true[tr]] = 1
    m = algos.build("kg", "lambdarank", {**rec["setting"], "n_jobs": 1}, S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
    return m, FV, rec["setting"], len(tr), FT.shape[2], cB2, cB3


models, check = {}, {}
for kind in K.KINDS:
    t1 = time.time()
    m, FV, setting, n_tr, n_feat, cB2, cB3 = fit_ltr(kind)
    sc = m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], FV.shape[1]).astype(np.float32)
    saved = np.load(RES / "scores" / f"LTRH_{kind}_V.npy")
    d = float(np.abs(sc - saved).max())
    same = float(np.mean(top3(sc) == top3(saved)))
    n_same_q = int((top3(sc) == top3(saved)).all(1).sum())
    check[kind] = {"queries": int(len(saved)), "largest_abs_difference": d, "queries_with_identical_top3_in_order": n_same_q, "identical_scores": bool(np.array_equal(sc, saved)), "fit_and_score_seconds": round(time.time() - t1, 1)}
    log(f"step 1 [{kind}]: refit on {n_tr:,} training tickets ({len(P.train_q):,} distinct training queries), {n_feat} inputs, setting {setting}; 1,641 validation queries re-scored: largest abs difference {d:.2e}, identical top 3 in {n_same_q:,} of {len(saved):,}")
    if d != 0.0 or n_same_q != len(saved):
        log("STOP: the refit does not reproduce the saved LTRH scores; nothing else is written")
        (OUT / "step1_check_FAILED.json").write_text(json.dumps({kind: check[kind]}, indent=1))
        sys.exit(3)
    models[kind] = {"model": m, "setting": setting, "n_train": n_tr, "n_feat": n_feat, "cB2": cB2, "cB3": cB3, "FV": FV, "saved": saved}

# ---------------------------------------------------------------------------------------------- 2. save the models, reload them, check again
for kind in K.KINDS:
    f = OUT / f"LTRH_{kind}_model.txt"
    models[kind]["model"].model.booster_.save_model(str(f))
    b = lgb.Booster(model_file=str(f))
    FV = models[kind]["FV"]
    sc = b.predict(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], FV.shape[1]).astype(np.float32)
    d = float(np.abs(sc - models[kind]["saved"]).max())
    check[kind]["reloaded_model_file_largest_abs_difference"] = d
    check[kind]["reloaded_model_file_identical_top3_queries"] = int((top3(sc) == top3(models[kind]["saved"])).all(1).sum())
    log(f"step 2 [{kind}]: model saved to {f.name} ({f.stat().st_size / 1e3:.0f} kB); reloaded from the file: largest abs difference {d:.2e}, identical top 3 in {check[kind]['reloaded_model_file_identical_top3_queries']:,} queries")
    if d != 0.0:
        log("STOP: the model file does not reproduce the saved scores")
        sys.exit(3)
import lightgbm
meta = {"what": "LTRH: LightGBM LambdaRank ranker on GraphH (history-only graph), refitted once in step 21-D3 with the frozen settings of fit_ltr (docs/build_log/KG_H_V1_scripts/h2_run.py); load with lightgbm.Booster(model_file=...)",
        "lightgbm": lightgbm.__version__, "seed": S.SEED, "objective": "lambdarank", "n_estimators_default": 200, "n_jobs": 1,
        "inputs_9": ["B1 share", "B2 share (fallback removed)", "B3 own-last flag", "PageRank share", "B1 rank", "B2 rank", "PageRank rank", "issue", "number of B3 flags"],
        "trained_on": "training-week queries (tickets with a known label, first issue, alert Saturday of their window), GraphH PageRank inputs results/kgh_v1/scores/PRH_<kind>_T.npy",
        "training_distinct_queries": int(len(P.train_q)), "pagerank_setting": pr_setting,
        "kinds": {k: {"model_file": f"LTRH_{k}_model.txt", "setting": models[k]["setting"], "training_tickets": models[k]["n_train"], "inputs": models[k]["n_feat"], "labels": len(P.w.target[k].classes),
                      "b2_setting": models[k]["cB2"]["setting"], "b3_setting": models[k]["cB3"]["setting"], "step1_check": check[k]} for k in K.KINDS}}
(OUT / "LTRH_models.json").write_text(json.dumps(meta, indent=1, default=str))

# ---------------------------------------------------------------------------------------------- 3. the alerts of the week-15 1% list
lab = json.loads((ROOT / "results" / "dashboard" / "labels.json").read_text())
day = pd.Timestamp(lab["saturdays"][lab["weeks"].index(WEEK)])
L = pd.read_parquet(ROOT / "results" / "dashboard" / "lists.parquet", columns=["day", "pc_key", "issue", "in_W", "rank"])
L = L[(L["day"] == day) & L["in_W"]].reset_index(drop=True)
inw = L["pc_key"].isin(base.pc_ix).to_numpy()
log(f"week-15 1% list: {len(L):,} alerts; PC is a node of the world: {int(inw.sum()):,}; not scored (no ticket of the eight issues in the study data): {int((~inw).sum()):,}")
Q = pd.DataFrame({"pc": L.loc[inw, "pc_key"].to_numpy(), "issue": L.loc[inw, "issue"].to_numpy().astype(int), "day": day}).reset_index(drop=True)
assert not Q.duplicated().any(), "duplicate alert queries"
qk = Q.merge(P.val_q.reset_index().rename(columns={"index": "qk"}), on=["pc", "issue", "day"], how="left")["qk"]
match = qk.notna().to_numpy()
log(f"alert queries {len(Q):,}; they match {int(match.sum())} of the 1,641 validation queries")
t1 = time.time()
pr = W.score_pr_h(Q, pr_setting, log)
res = {}
for kind in K.KINDS:
    cB2, cB3 = models[kind]["cB2"], models[kind]["cB3"]
    sB1 = W.score("B1", {}, kind, Q)
    sB2 = W.score("B2", cB2["setting"], kind, Q)
    sB3 = W.score("B3", cB3["setting"], kind, Q)
    F = K.features(P, kind, sB1, sB2, sB3, pr[kind], Q["issue"].to_numpy())
    sc = models[kind]["model"].score(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)
    res[kind] = {"B1": sB1, "B2": sB2, "B3": sB3, "PRH": pr[kind], "LTRH": sc}
log(f"alerts scored in {time.time() - t1:.0f} s")

# per-alert match check against the saved validation rows
rows, mismatch = [], False
if match.any():
    ix = qk[match].astype(int).to_numpy()
    for kind in K.KINDS:
        cB2, cB3 = models[kind]["cB2"], models[kind]["cB3"]
        sv = {"B1": np.load(SC / f"B1_0_{kind}_V.npy"), "B2": np.load(SC / f"B2_{cB2['setting_index']}_{kind}_V.npy"), "B3": np.load(SC / f"B3_{cB3['setting_index']}_{kind}_V.npy"),
              "PRH": prh[(kind, "V")], "LTRH": models[kind]["saved"]}
        for name, arr in sv.items():
            d = float(np.abs(res[kind][name][match] - arr[ix]).max())
            rows.append({"target": kind, "scores": name, "alerts_matched": int(match.sum()), "largest_abs_difference": d})
        same = int((top3(res[kind]["LTRH"][match]) == top3(models[kind]["saved"][ix])).all(1).sum())
        rows.append({"target": kind, "scores": "LTRH top 3 (in order)", "alerts_matched": int(match.sum()), "largest_abs_difference": float("nan"), "alerts_with_identical_top3": same})
        mismatch |= same != int(match.sum())
        log(f"per-alert match [{kind}]: {int(match.sum())} alerts equal to a validation query; LTRH top 3 identical for {same}; largest score differences " + ", ".join(f"{r['scores']} {r['largest_abs_difference']:.1e}" for r in rows if r["target"] == kind and r["scores"] != "LTRH top 3 (in order)"))
pd.DataFrame(rows).to_csv(OUT / "per_alert_match_check.csv", index=False)
if mismatch:
    log("STOP: the top 3 of an alert that matches a validation query differs from the saved row")
    sys.exit(3)

# the table of the alerts
fixc, teamc = P.w.target["fixtype"].classes, P.w.target["team"].classes
out = pd.DataFrame({"pc_key": L["pc_key"], "issue": L["issue"].astype(int), "scored": inw})
for kind, cls, pre in (("fixtype", fixc, "fix"), ("team", teamc, "team")):
    t3 = top3(res[kind]["LTRH"])
    for j in range(3):
        out[f"{pre}{j + 1}"] = None
        out[f"{pre}{j + 1}_score"] = np.nan
        out.loc[inw, f"{pre}{j + 1}"] = [cls[i] for i in t3[:, j]]
        out.loc[inw, f"{pre}{j + 1}_score"] = res[kind]["LTRH"][np.arange(len(Q)), t3[:, j]]
out["matches_validation_query"] = False
out.loc[np.flatnonzero(inw)[match], "matches_validation_query"] = True
out.to_parquet(OUT / "alerts_w15_ltrh_top3.parquet", index=False)
log(f"saved {OUT / 'alerts_w15_ltrh_top3.parquet'}: {len(out):,} alerts, {int(inw.sum()):,} scored; done in {time.time() - t0:.0f} s, free disk {disk():.1f} GB")
(OUT / "run_summary.json").write_text(json.dumps({"alerts_on_list": int(len(L)), "alerts_scored": int(inw.sum()), "alerts_not_scored": int((~inw).sum()), "matching_validation_queries": int(match.sum()), "step1": check,
                                                  "run_seconds": round(time.time() - t0, 1)}, indent=1))
