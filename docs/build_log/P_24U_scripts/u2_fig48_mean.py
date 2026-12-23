"""24-U check 2: Figure 4.8 (dashboard page 2). Find the example PC among the tied week-15 1% alerts by its saved 43-day series (reports/dash_24d/_pick.json), then compare the dashboard's mean (sum of the plotted days / 43)
with the model's window mean (ew.direct_daily.kernels.window_stats: sum of the days with a value / days with a value) on the arrays the model reads. Saved files only. No PC key is printed or written.
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24U_scripts/u2_fig48_mean.py"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd, duckdb
from ew.direct_daily import features as F, kernels as K
OUT = ROOT / "reports/p_24u"
pk = json.loads((ROOT / "reports/dash_24d/_pick.json").read_text()); series = np.array([np.nan if x is None else x for x in pk["series"]], float)
d = pd.read_parquet(ROOT / "results/explain_v1/why_direct.parquet"); d["day"] = pd.to_datetime(d["day"]); sat = d.loc[d.source == "alert", "day"].max()
a = d[(d.source == "alert") & d.in_1pct & (d.day == sat) & (d.issue == pk["issue_index"])].copy()
a["rk"] = np.arange(len(a)); a = a.sort_values("score", ascending=False)
plan = F.Plan(gap=1); con = duckdb.connect(); con.execute("SET memory_limit='2GB'; SET threads=1")
sn, col, j = plan.src["ev__ev_disk_capacity_mean"]; ci = plan.cols[sn].index(col)
Arr = F.load_arrays(con, plan, a["pc_key"].to_numpy(dtype=object), sat - pd.Timedelta(days=43), sat - pd.Timedelta(days=1))
V = Arr[sn][:, :, ci].astype(float); rep = np.isfinite(Arr["telemetry"][:, :, 0])
match = [i for i in range(len(a)) if np.allclose(np.nan_to_num(V[i], nan=-1), np.nan_to_num(series, nan=-1)) and int(rep[i].sum()) == pk["n_days_with_a_reading"]]
print("alerts searched", len(a), "| series matches:", len(match))
i = match[0] if match else None
rows = []
def add(m, v, note=""): rows.append(dict(measure=m, value=v, note=note)); print(m, "|", v, "|", note)
add("days in the window", 43); add("days the PC reported (telemetry row)", int(rep[i].sum()), "pk n_days_with_a_reading = 38"); add("values in the plotted series (non-reporting days zero-filled)", int(np.isfinite(series).sum()))
add("sum of the 43 plotted values", float(np.nansum(series))); add("non-zero plotted days", "; ".join(str(int(x)) for x in series[series != 0]))
add("sum on the 5 non-reporting days", float(np.nansum(series[~rep[i]])), "the zero-filled days"); add("sum on the 38 reporting days", float(np.nansum(series[rep[i]])))
add("dashboard: sum / 43", float(np.nansum(series) / 43), "shown as 1.6")
add("model rule on the reporting days: sum / 38", float(np.nansum(series[rep[i]]) / rep[i].sum()))
# the model's own window mean on the arrays it reads
A = Arr[sn][i:i + 1, :, :].astype(np.float32); out = np.full((1, A.shape[2], K.NS), np.nan, np.float32)
A2 = np.concatenate([np.full((1, 0, A.shape[2]), np.nan, np.float32), A], axis=1)
K.window_stats(A2, np.array([0]), np.array([A2.shape[1]]), np.ones(A.shape[2]), out)
add("model input: days with a value (kernel n) for this column", float(out[0, ci, 9]), "the events table holds 0, not NaN, on non-reporting days")
add("model input: window mean (kernel)", float(out[0, ci, 0]))
rv = float(a.iloc[i]["reason3_value"]) if a.iloc[i]["reason3_input"] == "ev__ev_disk_capacity_mean" else np.nan
add("value stored for the reason in the explained alert (why_direct)", rv, "the number the page prints")
add("NaN on non-reporting days in this column", int(np.isnan(V[i][~rep[i]]).sum()), "of the 5 non-reporting days")
pd.DataFrame(rows).to_csv(OUT / "u2_fig48_mean.csv", index=False)
