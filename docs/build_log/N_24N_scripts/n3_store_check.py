"""24-N item 4 gate: does the saved FAISS store already hold what text neighbours alone need on the 1,346 validation tickets?
Needs (a) every ticket of the 8 issues resolved before each validation Saturday that can have a vector (some text) to be in the store, and (b) the query ticket's own vector (the neighbour search is run with the ticket's stored vector).
Reads the saved vector index (results/kg_v1/vectors/vector_index_full.parquet: row of the ticket table, tk, day) and the saved ticket table; embeds nothing. Writes reports/n_24n/item4_store_check.csv.
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/N_24N_scripts/n3_store_check.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.kg import settings as KS
from ew.frame_v3b import settings as ST
OUT = ROOT / "reports/n_24n"; OUT.mkdir(exist_ok=True)
old = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "any_target", "resolved", "opened"])
vi = pd.read_parquet(KS.sub("vectors") / "vector_index_full.parquet")
hv = np.zeros(len(old), bool); hv[vi["row"].to_numpy()] = True
cand = old["any_target"].to_numpy(bool) & old["resolved"].notna().to_numpy()
rows = []
for sat in ("2026-08-08", "2026-08-15", "2026-08-22", "2026-08-29", "2026-09-05"):
    m = cand & (old["resolved"] < pd.Timestamp(sat)).to_numpy()
    rows.append(dict(item="past tickets of the 8 issues resolved before the Saturday", saturday=sat, tickets=int(m.sum()), with_stored_vector=int((m & hv).sum()), without_stored_vector=int((m & ~hv).sum())))
t = pd.read_parquet(ROOT / "results/final_v1/kg/v2_validation_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True)
P = ST.load_population().drop_duplicates("tk").set_index("tk")
opened = pd.to_datetime(P["opened"]).reindex(t["tk"]).to_numpy()
pos = pd.Series(np.arange(len(old)), index=old["tk"].to_numpy()); r = pos.reindex(t["tk"].to_numpy())
in_old = r.notna().to_numpy(); has = np.zeros(len(t), bool); has[in_old] = hv[r[in_old].astype(int).to_numpy()]
rows.append(dict(item="validation tickets (queries)", saturday="all five", tickets=len(t), with_stored_vector=int(has.sum()), without_stored_vector=int((~has).sum())))
rows.append(dict(item="  of them: in the saved ticket table (opened before 7 Sep) but no stored vector", saturday="all five", tickets=int((in_old & ~has).sum()), with_stored_vector=0, without_stored_vector=int((in_old & ~has).sum())))
rows.append(dict(item="  of them: opened from 7 Sep (not in the saved ticket table)", saturday="all five", tickets=int((~in_old).sum()), with_stored_vector=0, without_stored_vector=int((~in_old).sum())))
R = pd.DataFrame(rows); R.to_csv(OUT / "item4_store_check.csv", index=False)
pd.set_option("display.width", 250); print(R.to_string())
