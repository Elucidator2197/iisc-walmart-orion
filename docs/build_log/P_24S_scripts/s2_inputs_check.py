"""24-S: (a) the resolved fusion-classifier parameters of the mixed_v2 F3 run against the ones compare_v1.det.fusion builds (config resolution only, nothing fitted);
(b) what a float16 round trip (the storage type of the compare_v1 detector cube) does to the saved mixed_v2 family scores of the 137,574 frame rows (cap 5, top 1, own and peer). An emulation of the input difference, NOT the compare_v1 inputs (those were deleted).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24S_scripts/s2_inputs_check.py"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew import algos
from ew.mixed import features as FT
OUT = ROOT / "reports/p_24s"
a = algos.resolve_params("classifier", "xgboost", "default", {"native_missing_prefixes": ["fs_"]})
run = json.loads((ROOT / "results/runs/mixed_v2_F3_20261030_145545/run.json").read_text())
b = run["parts"]["classifier"]["params"]
print("compare_v1 fusion params:", a); print("mixed_v2 F3 run params:  ", b); print("identical:", a == b, "| fs prefix:", FT.PREFIX, "| seed in run:", run["seed"], "| fit_weights:", run["fit_weights"])
store = FT.Store(); run_d = ROOT / "results/runs/mixed_v2_F3_20261030_145545"
d = pd.concat([pd.read_parquet(run_d / "scores_oof.parquet", columns=["pc_key", "ref_day"]), pd.read_parquet(run_d / "scores_validation.parquet", columns=["pc_key", "ref_day"])], ignore_index=True)
F = FT.transform(store.lookup(d["pc_key"], d["ref_day"])); G = F.astype(np.float16).astype(np.float32)
ok = ~np.isnan(F); below = ok & (F < 5.0 - 1e-6); chg = ok & (F != G); dif = np.abs(F - G)
rows = [dict(measure="frame rows (train + validation)", value=len(d)), dict(measure="family-score cells present", value=int(ok.sum())), dict(measure="cells below the cap (5)", value=int(below.sum())),
        dict(measure="cells at the cap", value=int((ok & ~below).sum())), dict(measure="cells changed by a float16 round trip", value=int(chg.sum())), dict(measure="share of present cells changed", value=float(chg.sum() / ok.sum())),
        dict(measure="share of below-cap cells changed", value=float((chg & below).sum() / below.sum())), dict(measure="largest absolute change", value=float(np.nanmax(dif))), dict(measure="mean absolute change of the changed cells", value=float(dif[chg].mean())),
        dict(measure="distinct values (float32 store)", value=int(len(np.unique(F[ok])))), dict(measure="distinct values after float16", value=int(len(np.unique(G[ok]))))]
pd.DataFrame(rows).to_csv(OUT / "float16_roundtrip_on_mixed_v2_family_scores.csv", index=False); print(pd.DataFrame(rows).to_string())
