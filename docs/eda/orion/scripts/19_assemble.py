"""Step 19: join the per-table parts into the tables of docs/eda/orion/ and draw the coverage and drift charts (items 0a, 0b, 1-6).
Reads SCR/parts/<table>/*.csv (steps 11, 12) and the outputs of steps 13, 80, 90. Writes only into docs/eda/orion/.
Run: .venv/bin/python3 docs/eda/orion/scripts/19_assemble.py"""
import sys, os, glob
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

P = SCR + "parts/"
tabs = sorted(d for d in os.listdir(P) if os.path.isdir(P + d))
kind = lambda t: "store (telemetry)" if t == "telemetry" else "store (d3)" if t.startswith("d3_") else "raw (no store copy)"


def cat(name):
    fs = [P + t + f"/{name}.csv" for t in tabs if os.path.exists(P + t + f"/{name}.csv")]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()


log("19_assemble start")
# ---- 0b / 1: coverage
cs = cat("coverage_summary"); cs.insert(1, "source", cs["table"].map(kind))
cs.to_csv(OUT + "1_coverage_summary.csv", index=False)
cs[["table", "source", "first_day", "last_day", "weeks_between", "weeks_without_rows", "weeks_without_rows_list", "distinct_pcs", "rows"]].to_csv(OUT + "0b_table_date_ranges.csv", index=False)
cw = cat("coverage_weekly"); cw.insert(1, "source", cw["table"].map(kind))
cw.to_csv(OUT + "1_coverage_weekly.csv", index=False)
cw[["table", "week", "distinct_pcs", "registry_pcs"]].to_csv(OUT + "0b_distinct_pcs_per_week.csv", index=False)
# ---- 0a: telemetry vs raw core readings, W05-W43
t = cw[cw["table"] == "telemetry"].set_index("week"); r = cw[cw["table"] == "core_readings_daily"].set_index("week")
weeks = [f"2026-W{w:02d}" for w in range(5, 44)]
a = pd.DataFrame({"week": weeks})
for nm, x in (("telemetry", t), ("raw_core_readings", r)):
    a[f"{nm}_rows"] = a["week"].map(x["rows"]) if len(x) else np.nan
    a[f"{nm}_distinct_pcs"] = a["week"].map(x["distinct_pcs"]) if len(x) else np.nan
    a[f"{nm}_share_of_registry_pcs"] = a["week"].map(x["share_of_registry_pcs_reporting"]) if len(x) else np.nan
a["rows_telemetry_minus_raw"] = a["telemetry_rows"].fillna(0) - a["raw_core_readings_rows"].fillna(0)
a.to_csv(OUT + "0a_telemetry_vs_raw_core_readings_by_week.csv", index=False)
# ---- 2: column statistics and flags
st = cat("column_stats"); st.insert(1, "source", st["table"].map(kind))
LT = ("message", "event_evidence", "status_message", "additional_data", "custom_tags", "last_logged_in_user", "ad_primary_user", "process_name", "application_name", "driver_name", "hardware_id", "driver_id")
st.loc[st["column"].isin(LT) & (st["source"] == "raw (no store copy)"), "distinct_approx"] = np.nan   # raw long-text fields were cut to 1 character in the sample
st.to_csv(OUT + "2_column_stats.csv", index=False)
cw2 = cat("column_weekly"); cw2.to_csv(OUT + "2_column_weekly_empty_zero_median_p95.csv", index=False)
dup = cat("duplicate_columns")
dupset = set(zip(dup["table"], dup["column_b"])) if len(dup) else set()
fl = st.copy()
fl["duplicate_of_another_column"] = [(t_, c) in dupset for t_, c in zip(fl["table"], fl["column"])]
fl["frozen_per_pc_over_90pct"] = fl["share_pcs_frozen"] > 0.9
fl["mostly_empty_over_90pct"] = fl["share_empty"] > 0.9
fl["has_negatives"] = fl["negatives"].fillna(0) > 0
fl["percent_named_above_100"] = fl["pct_name_above_100"].fillna(False).astype(bool)
fl["unusable"] = fl["all_empty"].astype(bool) | fl["constant"].astype(bool) | fl["mostly_empty_over_90pct"] | fl["duplicate_of_another_column"]
keep = fl[fl[["all_empty", "constant", "frozen_per_pc_over_90pct", "mostly_empty_over_90pct", "has_negatives", "percent_named_above_100", "duplicate_of_another_column"]].any(axis=1)]
keep[["table", "source", "column", "type", "share_empty", "share_zero", "min", "max", "negatives", "above_100", "all_empty", "constant", "share_pcs_frozen", "frozen_per_pc_over_90pct",
      "mostly_empty_over_90pct", "has_negatives", "percent_named_above_100", "duplicate_of_another_column", "unusable"]].to_csv(OUT + "2_column_flags.csv", index=False)
dup.to_csv(OUT + "2_duplicate_columns.csv", index=False)
pd.DataFrame([dict(table=t_, columns=len(g), all_empty=int(g["all_empty"].astype(bool).sum()), constant=int(g["constant"].astype(bool).sum()), mostly_empty_over_90pct=int(g["mostly_empty_over_90pct"].sum()),
                   duplicates=int(g["duplicate_of_another_column"].sum()), with_negatives=int(g["has_negatives"].sum()), percent_above_100=int(g["percent_named_above_100"].sum()), unusable=int(g["unusable"].sum()))
              for t_, g in fl.groupby("table")]).to_csv(OUT + "2_column_flags_by_table.csv", index=False)
# ---- 3 drift, 4 groups, 5 within/between, 6 correlations
dj = cat("drift_jumps"); dj.to_csv(OUT + "3_drift_jumps.csv", index=False)
cat("drift_weekly").to_csv(OUT + "3_drift_weekly_median_p95.csv", index=False)
cat("groups").to_csv(OUT + "4_groups.csv", index=False)
cat("within_between").to_csv(OUT + "5_within_vs_between_pc_variance.csv", index=False)
cat("correlations_top30").to_csv(OUT + "6_top30_correlated_pairs.csv", index=False)
log("tables assembled")

# ---- charts: coverage per table
os.makedirs(OUT + "charts/coverage", exist_ok=True)
for tname, g in cw.groupby("table"):
    g = g.sort_values("week")
    fig, ax = plt.subplots(figsize=(9, 3.6)); x = range(len(g))
    ax.bar(x, g["rows"], color="#9db8d6"); ax.set_ylabel("rows per week", color="#3c5d82"); ax.set_yscale("log")
    ax.set_xticks(list(x)[::2]); ax.set_xticklabels([w[-3:] for w in g["week"]][::2], fontsize=7, rotation=90)
    a2 = ax.twinx(); a2.plot(list(x), 100 * g["share_of_registry_pcs_reporting"], color="#c44e52", marker="o", ms=3); a2.set_ylim(0, 105); a2.set_ylabel("% of registry PCs reporting", color="#c44e52")
    ax.set_title(f"{tname} ({kind(tname)}): weekly coverage", fontsize=9); ax.spines[["top"]].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT + f"charts/coverage/{tname}.png", dpi=110); plt.close(fig)
# ---- chart: weekly median of 6 readings with jumps marked
dw = cat("drift_weekly"); six = ["perf_score", "cpu_util", "mem_util", "disk_pct", "cpu_kernel", "uptime"]
fig, axs = plt.subplots(2, 3, figsize=(13, 6))
for ax, c in zip(axs.ravel(), six):
    g = dw[(dw["table"] == "telemetry") & (dw["column"] == c)].sort_values("week")
    ax.plot(range(len(g)), g["median"], color="#4c78a8", marker="o", ms=3, label="weekly median")
    ax.plot(range(len(g)), g["p95"], color="#e8832a", lw=1, ls="--", label="weekly 95th pct")
    j = dj[(dj["table"] == "telemetry") & (dj["column"] == c)]
    for _, rr in j.iterrows():
        if rr["week"] in list(g["week"]):
            k = list(g["week"]).index(rr["week"]); ax.axvline(k, color="#c44e52", alpha=.5, lw=1.5)
    ax.set_title(c + f"  ({len(j)} jumps > 3 SD, red)", fontsize=9); ax.set_xticks(range(0, len(g), 4)); ax.set_xticklabels([w[-3:] for w in g["week"]][::4], fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
axs[0, 0].legend(frameon=False, fontsize=7); fig.suptitle("Telemetry: weekly median and 95th percentile (1-in-20 PC sample)", fontsize=10)
fig.tight_layout(); fig.savefig(OUT + "charts/drift_six_readings.png", dpi=130); plt.close(fig)
log("19_assemble done")
