"""25-C diagnostic: how far the full-fleet typical value (used for test weeks 16-18) is from the saved sample-based value in the TEXT that is shown. Week 15 only (the one week with both):
every list row's "Main reason" line and "Reading:" line are built twice with the v6 code, once with the saved typical value and once with the full-fleet value of reports/p_25c/fleet_values_by_week.csv, and compared.
    PYTHONPATH=src .venv/bin/python docs/build_log/P_25C_scripts/d1_fleet_display.py      -> reports/p_25c/fleet_display_w15.json
"""
import json, os, sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from dashboard import build_v6 as V6
ctx = V6.Ctx()
a = SimpleNamespace(cache=str(ROOT / "results" / "dashboard"), numbers=str(ROOT / "reports" / "reconcile_v1"), figures=str(ROOT / "reports" / "figures_data" / "val"))
D, L, status = V6.week_frame(36, a)
n_hist = int(round((D.day - ctx.first_ticket) / pd.Timedelta(days=1)))
fl = pd.read_csv(ROOT / "reports" / "p_25c" / "fleet_values_by_week.csv").query("week == 15").set_index("input")["fleet"]
def lines(r):
    reason = V6.reason_line(ctx, n_hist, r, 1)
    sec = None
    if not ctx.daily(r["r1_input"]):
        for k in (2, 3):
            if pd.notna(r[f"r{k}_meaning"]) and ctx.daily(r[f"r{k}_input"]):
                sec = V6.reason_line(ctx, n_hist, r, k)
                break
    return reason, sec
d1 = d2 = d_any = 0
for _, r in L.iterrows():
    r2 = r.copy()
    for k in (1, 2, 3):
        if pd.notna(r2[f"r{k}_input"]):
            r2[f"r{k}_fleet"] = np.float32(fl[r2[f"r{k}_input"]])
    (a1, b1), (a2, b2) = lines(r), lines(r2)
    d1 += a1 != a2
    d2 += b1 != b2
    d_any += (a1 != a2) or (b1 != b2)
res = {"rows": int(len(L)), "main_reason_text_differs": int(d1), "reading_line_text_differs": int(d2), "rows_with_any_text_difference": int(d_any), "share_pct": round(100 * d_any / len(L), 2)}
(ROOT / "reports" / "p_25c" / "fleet_display_w15.json").write_text(json.dumps(res, indent=1))
print(res)
