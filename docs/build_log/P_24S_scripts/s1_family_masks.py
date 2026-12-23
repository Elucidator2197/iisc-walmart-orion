"""24-S: share of frame rows with a family score in the saved mixed_v2 store (reads only saved files; nothing fitted), to compare with compare_v1's saved 'rows_with_a_family_score' (0.945716 of 137,574 frame rows, family 0).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24S_scripts/s1_family_masks.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.mixed import features as FT
store = FT.Store()
run = ROOT / "results/runs/mixed_v2_F3_20261030_145545"
tr = pd.read_parquet(run / "scores_oof.parquet", columns=["pc_key", "ref_day"]); va = pd.read_parquet(run / "scores_validation.parquet", columns=["pc_key", "ref_day"])
rows = []
for nm, d in (("train", tr), ("validation", va)):
    F = FT.transform(store.lookup(d["pc_key"], d["ref_day"]))
    rows.append(dict(block=nm, rows=len(d), family0_present=int((~np.isnan(F[:, 0])).sum()), share_family0=float((~np.isnan(F[:, 0])).mean()), any_family_present=int((~np.isnan(F)).any(1).sum()), share_all12_present=float((~np.isnan(F)).all(1).mean()),
                     **{f"share_f{j}": float((~np.isnan(F[:, j])).mean()) for j in range(12)}))
R = pd.DataFrame(rows); both = (R.family0_present.sum()) / R.rows.sum(); R.to_csv(ROOT / "reports/p_24s/family_score_presence_mixed_v2.csv", index=False)
print(R.round(4).T.to_string()); print("family 0 present, train+validation:", int(R.family0_present.sum()), "of", int(R.rows.sum()), both)
