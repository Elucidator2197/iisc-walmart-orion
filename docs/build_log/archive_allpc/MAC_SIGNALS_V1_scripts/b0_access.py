"""B0: can we reach BigQuery (VPN, credentials), and which datasets does the query project hold? API calls and one free dry run: no data row is read, nothing is billed.
Names stay in the scratch folder results/mac_signals_v1/_tmp/bq/ (never in reports).
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b0_access.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402

bqx.RES.mkdir(parents=True, exist_ok=True)
out = bqx.RES / "b0_datasets.txt"

print("dry run of SELECT 1 ...")
b = bqx.dry("SELECT 1 AS x", "b0_select1")
print("access ok; bytes", b)

c = bqx.client()
rows = []
try:
    for d in c.list_datasets(max_results=500):
        try:
            tabs = [t.table_id for t in c.list_tables(d.dataset_id, max_results=2000)]
        except Exception as e:      # noqa: BLE001
            tabs = [f"<list failed: {type(e).__name__}>"]
        rows.append((d.dataset_id, len(tabs), tabs))
except Exception as e:      # noqa: BLE001
    print("list_datasets failed:", type(e).__name__, bqx.scrub(e)[:400])

with open(out, "w", encoding="utf-8") as f:
    for ds, n, tabs in rows:
        f.write(f"{ds}\t{n}\t{','.join(tabs[:60])}\n")
print(f"{len(rows)} datasets in the query project; details in the scratch file")
s = bqx.settings()
print("source dataset (configured) is among them:", any(r[0] == s["dataset"].split(".")[-1] for r in rows))
