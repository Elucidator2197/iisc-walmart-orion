"""24-T item 4: how an x% list is formed on the sampled rows (ew.frame_v3b.measures.flagged_fraction): eligible PCs per Saturday against the sum of the row weights; weights of cases and of no-ticket rows."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import run as RN
W = RN.World(1); ctx = W.ctx; rows = ctx.rows
d = pd.to_datetime(rows["ref_day"]); w = rows["weight"].to_numpy(float); out = []
for S_, n in ctx.n_elig.items():
    m = (d == pd.Timestamp(S_)).to_numpy(); hm = m & (rows["label"].to_numpy() == 0) if "label" in rows else m
    cases = m & ~hm
    out.append(dict(saturday_week=int((pd.Timestamp(S_) - pd.Timestamp("2026-05-30")).days // 7 + 1), eligible_pcs=int(n), sampled_rows=int(m.sum()), case_rows=int(cases.sum()), healthy_rows=int(hm.sum()), sum_of_weights=float(w[m].sum()), case_weights=float(w[cases].sum()), healthy_weights=float(w[hm].sum()),
                    mean_healthy_weight=float(w[hm].mean()), one_pct_budget=float(0.01 * n), five_pct_budget=float(0.05 * n)))
R = pd.DataFrame(out); R.to_csv(ROOT / "reports/p_24t/item4_sampled_rows_weights.csv", index=False); print(R.to_string())
