"""Step 21-L: how many training and validation queries have their PC added at query time (no past ticket) and how many have a hardware model that is no node on that day. Counts only; nothing is scored.
Run: EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/KG_H_V1_scripts/h3_query_counts.py"""
import os
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import duckdb, numpy as np, pandas as pd
from ew.compare_v1 import kg as K, kgh
from ew.core import paths
con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=1")
W = kgh.WorldH(lambda m: None); W._con = con
P = K.Prep(lambda m: None, world=W)
base = W.base
rows = []
for part, Q in (("training", P.train_q), ("validation (all queries)", P.val_q)):
    pc = np.array([base.pc_ix[p] for p in Q["pc"]])
    added = np.zeros(len(Q), bool); nomodel = np.zeros(len(Q), bool)
    for day, idx in Q.groupby("day").groups.items():
        g = W.graph_h(day, 90.0); idx = np.asarray(idx)
        added[idx] = g.pc_map[pc[idx]] < 0
        m = base.model_of[pc[idx]]
        nomodel[idx] = (m >= 0) & (g.model_map[np.maximum(m, 0)] < 0)
    rows.append({"queries": part, "n": len(Q), "pc_added_at_query_time": int(added.sum()), "share": round(added.mean(), 3), "model_is_no_node_seed_left_out": int(nomodel.sum()), "no_model_known": int((base.model_of[pc] < 0).sum())})
pd.DataFrame(rows).to_csv(paths.get_root() / "reports" / "kg_final" / "graph_h_query_counts.csv", index=False)
print(pd.DataFrame(rows).to_string())
