"""24-T item 9 extra: alerts at a calibrated chance of exactly 1 on the 1% lists, and the mean chance without them. Saved weekly scores only."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
Pv = EV.Period("t_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lambda m: None)
tops = np.concatenate([np.where(W.O, -np.inf, W.C).max(1)[W.rank < Pv.nl(1.0)[i]] for i, W in enumerate(Pv.weeks)])
one = tops >= 0.9999
R = pd.DataFrame([dict(alerts=len(tops), at_chance_1=int(one.sum()), share_at_1=float(one.mean()), mean_all=float(tops.mean()), mean_without_those=float(tops[~one].mean()), median_all=float(np.median(tops)), p90=float(np.percentile(tops, 90)), max_below_1=float(tops[~one].max()))])
R.to_csv(ROOT / "reports/p_24t/item9_ties_at_one.csv", index=False); print(R.T.to_string())
