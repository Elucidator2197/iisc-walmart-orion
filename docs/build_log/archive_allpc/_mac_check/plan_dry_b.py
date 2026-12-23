"""Dry runs of the fill-rate queries only (free). Run: .venv/bin/python -I _mac_check/plan_dry_b.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx
import build as B

ds = bqx.settings()["dataset"]
cols = B.load_columns(str(bqx.RES / "q0_columns.csv"))
tot = 0
for t in sorted(cols):
    try:
        b = bqx.dry(B.sql_fill(ds, t, [c for c, _ in cols[t]]), f"plan:{t}:B_fill2")
    except Exception as e:
        print(f"  {t}: {str(e)[:300]}")
        continue
    tot += b
print(f"TOTAL B_fill: {tot / 1e9:,.1f} GB")
