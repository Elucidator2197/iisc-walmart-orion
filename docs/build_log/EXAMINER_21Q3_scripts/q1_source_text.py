"""21-Q3 item 1: which text is embedded for the fix-type assignment. Reads the saved close-note vectors and fix-type centres only (results/kg_v2/fixtypes/); nothing is fitted.
Check: the nearest centre of every saved close-note vector reproduces the saved assignment of that ticket. The code that builds the vectors reads the column close_notes only (src/ew/kg_v2/fixtypes.py load_notes).
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q1_source_text.py"""
import numpy as np
import pandas as pd
from pathlib import Path

D = Path("results/kg_v2/fixtypes")
V = np.load(D / "notes_vectors.npy").astype(np.float64)
C = np.load(D / "centroids.npy").astype(np.float64)
a = pd.read_parquet(D / "assignments.parquet")
idx = pd.read_parquet(D / "notes_index.parquet")
assert len(V) == len(a) == len(idx) and (a["tk"].to_numpy() == idx["tk"].to_numpy()).all()
ip = V @ C.T
l2 = ((V ** 2).sum(1)[:, None] - 2 * ip + (C ** 2).sum(1)[None, :])
rows = []
for name, pred in (("inner product (FAISS flat, as used)", ip.argmax(1)), ("euclidean (control)", l2.argmin(1))):
    rows.append({"nearest centre of the saved close-note vector": name, "tickets": len(a), "same as the saved fix type": int((pred == a["fixtype"].to_numpy()).sum()), "share": float((pred == a["fixtype"].to_numpy()).mean())})
out = pd.DataFrame(rows)
out["vector_norm_min"] = float(np.linalg.norm(V, axis=1).min()); out["vector_norm_max"] = float(np.linalg.norm(V, axis=1).max())
Path("reports/examiner_21q3").mkdir(parents=True, exist_ok=True)
out.to_csv("reports/examiner_21q3/q1_fixtype_source_text.csv", index=False)
print(out.to_string())
