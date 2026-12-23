"""21-Q item 8, follow-up: fix type (41 types) of the Driver reinstall tickets, on the tower model and on the other models, per block. Saved tables only.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q8c_driver_fixtype_by_model.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

B = Base()
tt = B.tt.copy()
tt = tt[tt["t5"].to_numpy(bool) & (tt["opened"] >= "2026-05-30") & (tt["opened"] < CUT)]
reg = BC.registry(tt["pc"].drop_duplicates().to_numpy())
tt["model"] = reg["model"].reindex(tt["pc"]).to_numpy()
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet")
a["code"] = a["fixtype"].map(lambda f: c50[int(f)])
kg = pd.read_parquet("results/kg_v1/tickets/tickets.parquet", columns=["tk"])
tt = tt.merge(a[["tk", "code"]], on="tk", how="left")
tt["block"] = np.where(tt["opened"] < "2026-08-08", "training W22-W31", "validation W32-W36")
TOP = "Dell Pro Tower Plus QBT1250"
tt["where"] = np.where(tt["model"] == TOP, "tower model", "other models")
rows = []
words = dict(zip(lab["name"], lab["words"]))
for (blk, wh), g in tt.groupby(["block", "where"]):
    k = g[g["code"].notna()]
    vc = k["code"].value_counts()
    rows.append({"block": blk, "where": wh, "driver_tickets": len(g), "with_a_fix_type": len(k), "top_type": vc.index[0], "top_words": words[vc.index[0]], "top_share_pct": 100 * vc.iloc[0] / len(k), "second_type": vc.index[1], "second_share_pct": 100 * vc.iloc[1] / len(k),
                 "FT25_or_FT15_share_pct": 100 * k["code"].isin(["FT25", "FT15"]).mean()})
R = pd.DataFrame(rows)
R.to_csv(OUT / "q8c_driver_fix_type_by_model.csv", index=False)
print(R.round(1).to_string())
