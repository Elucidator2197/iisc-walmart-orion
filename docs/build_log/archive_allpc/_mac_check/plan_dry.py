"""Dry runs only (free): bytes each planned query would scan, for every table. Nothing is run.
Run: .venv/bin/python -I _mac_check/plan_dry.py [table ...]"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402
from common import E, L, RANGE  # noqa: E402

ds = bqx.settings()["dataset"]
cols = B.load_columns(str(bqx.RES / "q0_columns.csv"))
tables = sys.argv[1:] or sorted(cols)
rows = []
for t in tables:
    out = {"table": t}
    for label, sql in (("A_full", B.sql_coverage(ds, t, [RANGE])), ("A_EL", B.sql_coverage(ds, t, [E, L])), ("B_fill", B.sql_fill(ds, t, [c for c, _ in cols[t]]))):
        try:
            out[label] = bqx.dry(sql, f"plan:{t}:{label}")
        except Exception as e:      # noqa: BLE001
            out[label] = None
            print(f"  {t} {label}: {str(e)[:400]}")
    rows.append(out)
with open(bqx.HERE / "plan_dry.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["table", "A_full", "A_EL", "B_fill"])
    w.writeheader()
    w.writerows(rows)
print()
print(f"{'table':44s} {'A full range':>13s} {'A E+L':>10s} {'B fill':>10s}   (GB)")
tot = {"A_full": 0, "A_EL": 0, "B_fill": 0}
for r in rows:
    print(f"{r['table']:44s} " + " ".join(f"{(r[k] or 0) / 1e9:>12,.1f}" for k in ("A_full", "A_EL", "B_fill")))
    for k in tot:
        tot[k] += r[k] or 0
print(f"{'TOTAL':44s} " + " ".join(f"{tot[k] / 1e9:>12,.1f}" for k in tot))
