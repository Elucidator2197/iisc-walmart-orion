"""allpc_compare_v1, PART 1 table 5: cases (PC-Saturdays with a ticket of the issue in the next 7 days, PCs with 7+ reading days in the 43-day window) per issue and block, from the frame rows.
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/s3_cases.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd, yaml
import common2 as K
ROOT = K.ROOT
ISSUES = yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())["issues"]
SPL = yaml.safe_load((ROOT / "configs" / "split_allpc.yaml").read_text())
B = {"fold 1 train W22-W27": SPL["folds"]["fold1"]["train"], "fold 1 check W28-W31": SPL["folds"]["fold1"]["check"], "fold 2 train W22-W31": SPL["folds"]["fold2"]["train"],
     "fold 2 check W32-W34": SPL["folds"]["fold2"]["check"], "fold 3 train W22-W34": SPL["folds"]["fold3"]["train"], "fold 3 check W35-W37": SPL["folds"]["fold3"]["check"],
     "final train W22-W33": SPL["final"]["train"], "calibration W34-W37": SPL["final"]["calibration"], "development W22-W37": SPL["development"]}
d = K.RES / "frame" / "base"
r = pd.read_parquet(d / "rows.parquet", columns=["pc_key", "wk", "label", "days"] + [f"t{i}" for i in range(len(ISSUES))])
ex = pd.read_parquet(K.REG, columns=["pc_key", "exclusion"]).drop_duplicates("pc_key").set_index("pc_key")["exclusion"]
r["ptype"] = r["pc_key"].map(ex).map({"in": "Windows", "Mac": "Mac", "virtual machine": "VM"})
sc = pd.read_csv(d / "saturday_counts.csv").set_index("wk")
rows = []
for blk, (lo, hi) in B.items():
    m = (r["wk"] >= lo) & (r["wk"] <= hi)
    rows.append({"issue": "(eligible PC-Saturday rows)", "block": blk, "cases": int(sc.loc[lo:hi, "eligible"].sum()), "windows": np.nan, "mac": np.nan, "vm": np.nan})
    for i, n in enumerate(ISSUES + ["any of the 11"]):
        c = r[m & ((r[f"t{i}"] == 1) if i < len(ISSUES) else (r["label"] == 1))]
        rows.append({"issue": n, "block": blk, "cases": len(c), "windows": int((c.ptype == "Windows").sum()), "mac": int((c.ptype == "Mac").sum()), "vm": int((c.ptype == "VM").sum())})
out = pd.DataFrame(rows)
out["under_30"] = (out["cases"] < 30) & (out["issue"] != "(eligible PC-Saturday rows)")
K.write_csv(out, "part1_table5_cases.csv")
K.log("cases table written; under 30: " + str(out[out.under_30][["issue", "block", "cases"]].values.tolist()))
