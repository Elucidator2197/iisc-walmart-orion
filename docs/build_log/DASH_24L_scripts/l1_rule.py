"""24-L item 1: the display rule for fix suggestions, on training-week tickets only (resolved before the Saturday of validation week 11, the first validation Saturday).
Aggregate counts only; writes reports/dash_24l/item1_fix_rule_per_issue.csv and _rule.json.
    PYTHONPATH=src .venv/bin/python docs/build_log/DASH_24L_scripts/l1_rule.py"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path("<project>"); sys.path.insert(0, str(ROOT / "src"))
from ew.kg import settings as KS
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx
OUT = ROOT / "reports" / "dash_24l"; OUT.mkdir(exist_ok=True)
SAT1 = KS.VAL_SATURDAYS[0]
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / unexpected restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
t = pd.read_parquet(KS.root() / "tickets" / "tickets.parquet", columns=["tk", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(8)])
a = pd.read_parquet(KS.sub("fixtypes") if False else (KS.root().parent / "kg_v2" / "fixtypes" / "assignments.parquet"))
names = TG2.fixtype_names().sort_values("fixtype"); nm = dict(zip(names["fixtype"].astype(int), names["name"]))
a["code"] = a["fixtype"].map(nm)
keep = [c for c in names["name"] if c not in GENERIC]
real = set(keep) - set(kgx.NOTE_ONLY)
tr = t[t["any_target"] & t["resolved"].notna() & (t["resolved"] < SAT1)].merge(a[["tk", "code"]], on="tk", how="left")
print("training tickets of the 8 issues resolved before", SAT1.date(), len(tr), "with an assigned type", int(tr["code"].notna().sum()))
tr["real"] = tr["code"].isin(real)
R = tr[tr["real"]]
print("with a real fix type", len(R), "distinct real types", R["code"].nunique(), "(real set", len(real), ")")
all_n = len(R); share_all = R["code"].value_counts() / all_n
rows = []
for i, iss in enumerate(ISS):
    g = R[R[f"t{i}"]]; n = len(g)
    vc = g["code"].value_counts()
    for c in sorted(real):
        s = vc.get(c, 0) / n if n else 0.0
        ratio = s / share_all[c] if c in share_all.index else np.nan
        rows.append(dict(issue=iss, issue_index=i, code=c, n_issue_real_tickets=n, n_type=int(vc.get(c, 0)), share=s, share_all=float(share_all.get(c, 0)), ratio=ratio, passes=bool(s >= 0.05 and ratio >= 1.5)))
df = pd.DataFrame(rows); df.to_csv(OUT / "item1_fix_rule_per_issue.csv", index=False)
(OUT / "_rule.json").write_text(json.dumps({"first_validation_saturday_is_before": str(SAT1.date()), "training_tickets_8_issues": int(len(tr)), "with_real_fix": int(all_n), "real_types": sorted(real)}, indent=1))
print(df[df["passes"]].groupby("issue")["code"].apply(list).to_string())
print(df.groupby("issue")["n_issue_real_tickets"].first().to_string())
