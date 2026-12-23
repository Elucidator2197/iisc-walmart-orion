"""24-P item 6: the disk-health (hygiene) and battery tables against weeks 11-20, from the saved completeness check reports/final_v1/completeness.csv (15,000 PCs scorable on all ten Saturdays). Weeks: week 1 = first training week."""
import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
c = pd.read_csv(ROOT / "reports/final_v1/completeness.csv")
sats = sorted(c["saturday"].unique()); assert len(sats) == 10
wk = {s: 11 + i for i, s in enumerate(sats)}; c["week"] = c["saturday"].map(wk)
out = []
for w, g in c.groupby("week"):
    r = {"week": w, "set": g["set"].iloc[0]}
    for nm in ("hygiene", "battery", "telemetry"):
        x = g[g["input"] == nm].iloc[0]
        r[f"{nm}_mean_days_of_43"] = round(float(x["mean_days_of_43"]), 1); r[f"{nm}_share_pcs_with_a_value_in_last_7_days_pct"] = round(100 * float(x["share_pcs_last7"]))
    out.append(r)
t = pd.DataFrame(out); t.to_csv(ROOT / "reports/p_24p/item6_tables_ending.csv", index=False); print(t.to_string())
