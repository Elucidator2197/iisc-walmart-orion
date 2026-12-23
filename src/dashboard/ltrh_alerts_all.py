"""Step 21-D4: LTRH fix and team for EVERY alert of the week-15 1% list, with the SAVED models of step 21-D3 (results/kgh_v1/alerts_w15/LTRH_*_model.txt; nothing is refitted, trained or tuned).

Run (project folder, one thread):
    EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.ltrh_alerts_all

The 1,251 alerts of PCs that are not in the knowledge-graph world (no ticket of the eight issues in the study data) are scored by adding their PCs to the world's PC list at query time, at the END of the list, so that no
existing PC index changes. A added PC has only what is known on the Saturday: its registry hardware model (the model's index in the existing model list; a model that is not in that list gets -1), its installed
drivers (presence in the week before, the same 100 drivers) and its two most unusual families (Why.top2, the rule of every other PC) via World.day_state, and the alert's issue. It has no ticket and is no node of any graph
(GraphH makes a PC a node only through a past ticket), so the graphs and the PageRank walks of all other queries are exactly as before; the walk adds the PC for its own query only (GraphH._batch / pagerank).
Check: the 1,639 alerts scored in step 21-D3 must give exactly the same top 3 fix types and top 3 teams as results/kgh_v1/alerts_w15/alerts_w15_ltrh_top3.parquet; if any differs the run stops before saving.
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

from ew.compare_v1 import kg as K
from ew.compare_v1 import kgh
from ew.core import paths

FLOOR = 14.0
WEEK = 36
t0 = time.time()
ROOT = paths.get_root()
OUT = paths.get_results_dir("kgh_v1") / "alerts_w15"
LOG = OUT / "run_all.log"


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
meta = json.loads((OUT / "LTRH_models.json").read_text())
old = pd.read_parquet(OUT / "alerts_w15_ltrh_top3.parquet")
assert len(old) == 2890 and old["scored"].sum() == 1639
con = duckdb.connect()
con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{ROOT / 'results' / 'direct_daily_v1' / '_tmp'}'")
W = kgh.WorldH(log)
W._con = con
base = W.base
assert W.inp["fixtype"].pcs is base.pcs and W.inp["team"].pc_ix is base.pc_ix, "the per-target inputs no longer share the PC list of the base"

# ---------------------------------------------------------------------------------------------- 1. the world extension (end of the PC list; the model of each added PC from the registry)
n_old = len(base.pcs)
new = [p for p in old.loc[~old["scored"], "pc_key"]]
assert len(set(new)) == len(new) and not any(p in base.pc_ix for p in new)
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
mod = reg.reindex(new).astype("object")
blank = (mod.isna() | (mod.astype(str).str.strip() == "")).to_numpy()
mix = {m_: i for i, m_ in enumerate(base.models)}
m_new = np.array([mix.get(x, -1) if not b else -1 for x, b in zip(mod, blank)], dtype=np.int64)
unknown_name = (~blank) & (m_new < 0)
base.pcs.extend(new)
base.pc_ix.update({p: n_old + i for i, p in enumerate(new)})
ext = np.concatenate([base.model_of, m_new])
for o in (base, W.inp["fixtype"], W.inp["team"]):
    o.model_of = ext
W._ctx, W._graph, W._day, W._graph_h = {}, {}, {}, {}
log(f"world extended: {len(new):,} PCs added at the end of the PC list ({n_old:,} -> {len(base.pcs):,}); registry model blank {int(blank.sum())}, model name not in the {len(base.models)} known models {int(unknown_name.sum())}")

# ---------------------------------------------------------------------------------------------- 2. the saved models, the queries, the scores
day = pd.Timestamp(json.loads((ROOT / "results" / "dashboard" / "labels.json").read_text())["saturdays"][json.loads((ROOT / "results" / "dashboard" / "labels.json").read_text())["weeks"].index(WEEK)])
Q = pd.DataFrame({"pc": old["pc_key"].to_numpy(), "issue": old["issue"].to_numpy().astype(int), "day": day})
pr_setting = meta["pagerank_setting"]
boosters = {k: lgb.Booster(model_file=str(OUT / meta["kinds"][k]["model_file"])) for k in K.KINDS}
t1 = time.time()
pr = W.score_pr_h(Q, pr_setting, log)
res, full = {}, {}
for kind in K.KINDS:
    s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
    F = K.features(None, kind, W.score("B1", {}, kind, Q), W.score("B2", s2, kind, Q), W.score("B3", s3, kind, Q), pr[kind], Q["issue"].to_numpy())
    res[kind] = boosters[kind].predict(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)
log(f"all {len(Q):,} alerts scored with the saved models in {time.time() - t1:.0f} s")

# ---------------------------------------------------------------------------------------------- 3. the check on the 1,639 alerts scored before
fixc, teamc = W.target["fixtype"].classes, W.target["team"].classes
was = old["scored"].to_numpy(bool)
chk = {}
for kind, cls, pre in (("fixtype", fixc, "fix"), ("team", teamc, "team")):
    t3 = top3(res[kind])
    same = np.ones(len(old), bool)
    dmax = 0.0
    for j in range(3):
        same &= np.array([cls[i] == o for i, o in zip(t3[:, j], old[f"{pre}{j + 1}"])]) | ~was
        dmax = max(dmax, float(np.nanmax(np.abs(np.where(was, res[kind][np.arange(len(old)), t3[:, j]] - old[f"{pre}{j + 1}_score"].to_numpy(float), 0.0)))))
    chk[kind] = {"alerts_checked": int(was.sum()), "identical_top3_in_order": int(same[was].sum()), "largest_abs_score_difference": dmax}
    log(f"check [{kind}]: {int(was.sum()):,} alerts scored in step 21-D3: identical top 3 in order for {int(same[was].sum()):,}; largest abs difference of the top-3 scores {dmax:.2e}")
    if int(same[was].sum()) != int(was.sum()):
        log("STOP: an alert scored before gives another top 3; nothing is saved")
        sys.exit(3)

# ---------------------------------------------------------------------------------------------- 4. model status of every alert (on the week-15 Saturday) and the saved table
g = W.graph_h(day, pr_setting["fixtype"]["half_life"])
m_all = base.model_of[np.array([base.pc_ix[p] for p in old["pc_key"]])]
status = np.where(m_all < 0, "model unknown", np.where(g.model_map[np.maximum(m_all, 0)] >= 0, "model is a node", "model has no past ticket"))
added = ~was
for lab in ("model unknown", "model has no past ticket", "model is a node"):
    log(f"PCs added at query time with status '{lab}': {int(((status == lab) & added).sum()):,}; of the 1,639 scored before: {int(((status == lab) & was).sum()):,}")
out = old[["pc_key", "issue"]].copy()
out["previously_scored"] = was
out["added_at_query_time"] = added
out["model_status"] = status
for kind, cls, pre in (("fixtype", fixc, "fix"), ("team", teamc, "team")):
    t3 = top3(res[kind])
    for j in range(3):
        out[f"{pre}{j + 1}"] = [cls[i] for i in t3[:, j]]
        out[f"{pre}{j + 1}_score"] = res[kind][np.arange(len(out)), t3[:, j]]
out.to_parquet(OUT / "alerts_w15_all_ltrh.parquet", index=False)
np.save(OUT / "alerts_w15_all_fix_scores.npy", res["fixtype"])
np.save(OUT / "alerts_w15_all_team_scores.npy", res["team"])
(OUT / "alerts_w15_all_classes.json").write_text(json.dumps({"fixtype": list(fixc), "team": list(teamc)}))
(OUT / "alerts_w15_all_check.json").write_text(json.dumps({"check_vs_step_D3": chk, "pcs_added": len(new), "registry_model_blank": int(blank.sum()), "model_name_not_in_known_models": int(unknown_name.sum()),
                                                           "status_of_added_pcs": {s: int(((status == s) & added).sum()) for s in np.unique(status)}, "run_seconds": round(time.time() - t0, 1)}, indent=1))
log(f"saved to {OUT}; done in {time.time() - t0:.0f} s, free disk {disk():.1f} GB")
