"""24-E part 5: why the validation fix labels of this chain (extended world, 320 of the 341 predicted tickets with a 41-type label) differ from the 23-R labels (264): the 23-R labels are the stored assignments of
the kg_v1 ticket table (resolved before 7 Sep, stored vector); the extended world also assigns a type to the tickets resolved on or after 7 Sep (nearest saved centre). Read-only."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "EXAMINER_21Q_scripts")); sys.path.insert(0, str(ROOT / "src"))
from q_common import *  # noqa
X = pd.read_parquet(ROOT / "reports/e2e_24e/_work/val_tickets.parquet")
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
old = set(asg.loc[asg["fixtype"].notna(), "tk"])
kt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "resolved"])
res = kt.drop_duplicates("tk").set_index("tk")["resolved"]
c50 = list(pd.read_csv(ROOT / "results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")["name"])
fx = dict(zip(asg["tk"], asg["fixtype"]))
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
old41 = set(k for k, v in fx.items() if not pd.isna(v) and c50[int(v)] not in GENERIC)
rows = []
for s in (0.1, 0.25, 1.0, 5.0):
    p = X[X[f"pred_{s}"] & X["scor"]]
    in_old = p["tk"].isin(old41)
    r = res.reindex(p["tk"]).to_numpy()
    after = pd.to_datetime(r) >= pd.Timestamp("2026-09-07")
    rows.append(dict(list_pct=s, predicted=len(p), known_41_extended_world=int(p["known_fix"].sum()), known_41_stored_labels_23R=int(in_old.sum()), known_extended_not_in_stored=int((p["known_fix"] & ~in_old).sum()),
                     of_those_resolved_on_or_after_7_Sep=int((p["known_fix"].to_numpy() & ~in_old.to_numpy() & after).sum()), in_stored_but_not_extended=int((~p["known_fix"] & in_old).sum()),
                     same_type_where_both=None))
R = pd.DataFrame(rows)
R.to_csv(ROOT / "reports/e2e_24e/label_coverage_23r_vs_extended.csv", index=False)
print(R.to_string())
