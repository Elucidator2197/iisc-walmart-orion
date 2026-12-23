import sys
sys.path.insert(0, "src")
import numpy as np, pandas as pd
from ew.kg import settings as KS
from ew.kg import embed as EM
K = 8
pairs = pd.read_parquet(sys.argv[1] + "/h1_pairs.parquet")
t = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["pc", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
vi = pd.read_parquet(EM.vdir() / "vector_index_full.parquet")["row"].to_numpy()
hv = np.zeros(len(t), bool); hv[vi] = True
m = t.any_target.to_numpy() & t.resolved.notna().to_numpy() & hv
print("past-ticket candidates", int((t.any_target & t.resolved.notna()).sum()), "with a vector", int(m.sum()))
h = t[m]
hpc = h.pc.to_numpy(); hres = pd.to_datetime(h.resolved).to_numpy(); hfl = h[[f"t{i}" for i in range(K)]].to_numpy(bool)
by = {}
for r, p in enumerate(hpc): by.setdefault(p, []).append(r)
g2 = []
for p, d, i in zip(pairs.pc, pairs.day.to_numpy(), pairs.issue):
    rows = by.get(p)
    if not rows: g2.append("C"); continue
    rows = np.asarray(rows); past = rows[hres[rows] < d]
    g2.append("C" if len(past) == 0 else ("A" if hfl[past, i].any() else "B"))
g2 = np.array(g2)
print("pairs whose group changes:", int((g2 != pairs.grp.to_numpy()).sum()), "of", len(pairs))
print(pd.crosstab(pairs.grp, g2))
