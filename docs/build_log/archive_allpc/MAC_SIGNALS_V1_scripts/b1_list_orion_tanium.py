"""B1: list the datasets (API call, free) of the project that holds the Orion source dataset, and the tables of those that look like Orion or Tanium.
No data row is read. Names go to the scratch folder only.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b1_list_orion_tanium.py"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402

s = bqx.settings()
src_project, src_ds = s["dataset"].split(".")[0], s["dataset"].split(".")[-1]
bqx.register_names(src_project, src_ds)
c = bqx.client()
out = bqx.RES / "b1_prod_datasets.txt"
bqx.RES.mkdir(parents=True, exist_ok=True)

KEY = re.compile(r"orion|tanium|oasis|endpoint|mac|jamf|intune|device", re.I)
rows = []
try:
    for d in c.list_datasets(project=src_project, max_results=1000):
        rows.append(d.dataset_id)
except Exception as e:      # noqa: BLE001
    print("list_datasets on the source project failed:", type(e).__name__, bqx.scrub(e)[:500])

print(f"{len(rows)} datasets in the source project")
with open(out, "w", encoding="utf-8") as f:
    for ds in rows:
        tabs = []
        if KEY.search(ds):
            try:
                tabs = [t.table_id for t in c.list_tables(f"{src_project}.{ds}", max_results=2000)]
            except Exception as e:      # noqa: BLE001
                tabs = [f"<list failed: {type(e).__name__}>"]
        f.write(f"{ds}\t{len(tabs)}\t{','.join(tabs)}\n")
hits = [d for d in rows if KEY.search(d)]
print(f"{len(hits)} of them match orion|tanium|oasis|endpoint|mac|jamf|intune|device; details in the scratch file")
print("is the configured source dataset listed:", src_ds in rows)
