"""Step 96: write docs/eda/orion/CAT_COLUMNS_CHECK.md from CAT_COLUMNS_CHECK.csv (step 95) and the recorded reasons. Reads only small files.
Run from the project root: python3 -I docs/eda/orion/scripts/96_cat_columns_report.py"""
import re
import numpy as np, pandas as pd

O = "docs/eda/orion/"
L = pd.read_csv(O + "CAT_COLUMNS_CHECK.csv", low_memory=False); L["v"] = pd.to_numeric(L["value"], errors="coerce")
WK = [f"2026-W{w:02d}" for w in range(22, 42)]
meta = L[L["section"] == "meta"]["value"].iloc[0].split(" | ")
sp = lambda c: c.replace("cat_", "")
pct = lambda x: "" if x != x else f"{100 * x:.1f}%"
def md(df):
    return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(map(str, r)) + " |" for r in df.values.tolist()])

# ---- 1: quoted reasons (read from the files, shown verbatim)
cfg = [l for l in open("configs/frame.yaml").read().splitlines() if "category_gap_where" in l]
rb = [l for l in open("docs/build_log/ROUNDS_BUILD.md").read().splitlines() if "category_gap_where" in l][0]
cause = rb[rb.index("Cause (read, not guessed)"):][:700]
s3 = [l for l in open("docs/build_log/STEP3C_10f_notes.md").read().splitlines() if "known category gap" in l][0][:330]
snap = [l for l in open("_archive/docs_old/snapshot/PROJECT_SNAPSHOT_2026-10-25.md").read().splitlines() if "category-score gap" in l][0].strip()[:330]
gb = L[L["section"] == "step4_gap_boundary"].set_index("metric")["value"]

out = ["# Check: are the performance-category (cat_*) columns usable for Windows PCs in W22-W41?", "",
       "Local data only, read only. OS field: registry `operating_system` / `exclusion` / `is_virtual` (os_group: Windows = Windows and not a virtual machine; Mac; VM and unknown listed separately). Numbers: full store table and full telemetry (no sample) for steps 2-4; step 5 uses the Windows in-population PCs. Script: scripts/95_cat_columns_check.py, report scripts/96_cat_columns_report.py; every table is also in CAT_COLUMNS_CHECK.csv (long format).", "",
       "## 1. Where the Windows skip is set and why", "",
       f"- **Setting:** `configs/frame.yaml:91` and `:103` (also listed in docs/PARAMETERS.md:1491): `{cfg[0].strip()}`; used by add-on group `category_scores` (`where: category_gap_where`).",
       "- **It is a filter that mirrors a data gap, not a modelling choice.** The comment on the setting says: \"Windows PCs have no category rows then\".",
       f"- docs/build_log/ROUNDS_BUILD.md:30: {cause}",
       f"- docs/build_log/STEP3C_10f_notes.md:21: \"{s3}\"",
       f"- _archive/docs_old/snapshot/PROJECT_SNAPSHOT_2026-10-25.md (the D4 check, DECISIONS G0.1 / G0.2 as cited there): \"{snap}\"",
       "- **Why the source has no rows: no reason recorded.** The notes say the gap is \"at the source\" and \"known\"; nothing says why Orion produced no Windows category rows 2 May to 20 Sep.", "",
       "## 2. Where the data is", ""]
g = lambda sec, col, m: L[(L["section"] == sec) & (L["column"] == col) & (L["metric"] == m)]["value"]
def wk_range(sec, os_):
    x = L[(L["section"] == sec) & (L["os"] == os_) & (L["metric"] == "distinct_pcs")]
    return x
store_w = L[(L["section"] == "step2_store_weekly_all_weeks") & (L["metric"] == "distinct_pcs") & (L["os"] == "Windows")].set_index("week")["v"]
mac_w = L[(L["section"] == "step2_store_weekly_all_weeks") & (L["metric"] == "distinct_pcs") & (L["os"] == "Mac")].set_index("week")["v"]
rows = [
 ["store: `data/store/fleet/extra/d3_perf_category__perf_category_daily/<week>.parquet`", f"{g('step2_data','store d3_perf_category','first_day').iloc[0]} to {g('step2_data','store d3_perf_category','last_day').iloc[0]} (W05-W43, {g('step2_data','store d3_perf_category','files').iloc[0]} files)", f"{int(float(g('step2_data','store d3_perf_category','rows').iloc[0])):,}",
  f"No, and not constant: Windows {int(store_w['2026-W10']):,} PCs in W10, then {int(store_w[[w for w in store_w.index if '2026-W20'<=w<='2026-W38']].min())}-{int(store_w[[w for w in store_w.index if '2026-W20'<=w<='2026-W38']].max())} PCs a week in W20-W38, then {int(store_w['2026-W40']):,} in W40; Mac {int(mac_w['2026-W30']):,} PCs every week"],
 ["raw: `data/raw/orion/perf_category_daily/<week>/d3_perf_category.jsonl.gz`", f"same {g('step2_data','raw perf_category_daily','files').iloc[0]} weekly files", f"{int(float(g('step2_data','raw perf_category_daily','rows_total_listed').iloc[0])):,}", "Same as the store: rows and weekly distinct PCs per OS are identical (it is the file the store table was built from)"],
 ["raw: `data/raw/orion/device_performance_category_daily_detail/<week>/`", f"{g('step2_data','raw device_performance_category_daily_detail','first_day').iloc[0]} to {g('step2_data','raw device_performance_category_daily_detail','last_day').iloc[0]} ({g('step2_data','raw device_performance_category_daily_detail','files').iloc[0]} files)", f"{int(float(g('step2_data','raw device_performance_category_daily_detail','rows').iloc[0])):,}",
  f"No: {int(float(g('step2_data','raw device_performance_category_daily_detail','distinct_pcs').iloc[0])):,} PCs in all, one row per PC, day and category key ({int(float(g('step2_data','raw device_performance_category_daily_detail','distinct_keys').iloc[0]))} keys); a different Orion table with the same Windows break (see below)"],
 ["archive: `_archive/data_old/daily/extra/device_performance_category_daily_detail` and `_archive/data_old/features/health_perf_category`", "listed in docs/eda/step0/SOURCES.csv (14 and 7 files)", "13,021,700 and 1,906,881", "Old derived copies; not read (archive)"]]
out += [md(pd.DataFrame(rows, columns=["copy", "weeks covered", "rows", "whole fleet?"])), ""]
det = L[(L["section"] == "step2_raw_category_detail_weekly") & (L["metric"] == "distinct_pcs")].pivot(index="week", columns="os", values="v")
out += ["Raw category-detail table, distinct PCs per week by OS (W30-W43):", "", md(det.fillna(0).astype(int).reset_index().rename(columns={"week": "week"})), "",
        f"**The break, exactly:** Windows rows in the store table stop after {gb['last_day_with_1000_plus_rows_before_gap']} and restart on {gb['first_day_with_1000_plus_rows_after_gap']} ({int(float(gb['days_between_without_1000_rows']))} days without 1,000+ Windows rows). Both raw category tables show the same break, so it is not a store-building or add-on filter effect.", "",
        "## 3. Coverage by week, W22-W41", "",
        f"The 8 columns: {', '.join('`' + c + '`' for c in meta)} (six named plus the two with the highest coverage). Cell = share of PCs with telemetry that week that have a non-empty value of the column on at least one day of the week. 'cat row' = any cat_* row that week.", ""]
for osn in ("Windows", "Mac"):
    w = L[(L["section"] == "step3_coverage") & (L["os"] == osn)].pivot(index="week", columns="metric", values="v").reindex(WK)
    c = L[(L["section"] == "step3_column_coverage") & (L["os"] == osn) & (L["column"].isin(meta))].pivot(index="week", columns="column", values="v").reindex(WK)
    t = pd.DataFrame({"week": WK, "PCs with telemetry": w["pcs_with_telemetry"].astype(int).map("{:,}".format).values, "PCs with a cat row": w["pcs_with_any_cat_row"].astype(int).map("{:,}".format).values, "share": w["share_with_any_cat_row"].map(pct).values})
    for cc in meta: t[sp(cc)] = c[cc].map(pct).values
    out += [f"### {osn}", "", md(t), ""]
out += ["Other OS groups and all 34 columns per week are in the CSV (sections step3_coverage, step3_column_coverage). Every cat_* column has the same coverage within a few hundredths of a point, because a cat row is either present with its values or absent.", "",
        "## 4. Sanity of the values, Windows", ""]
S = L[(L["section"] == "step4_sanity") & (L["os"] == "Windows")]
cells = {}
for c in meta:
    for w in WK:
        x = S[(S["column"] == c) & (S["week"] == w)].set_index("metric")["v"]
        n = int(x.get("rows_with_value", 0)) if "rows_with_value" in x else 0
        cells[(w, c)] = "no rows" if n == 0 else (f"n={n:,}; {int(x['distinct_values'])} values; top {100 * x['share_most_common_value']:.0f}%; {x['min']:g}..{x['max']:g}")
t = pd.DataFrame({"week": WK, **{sp(c): [cells[(w, c)] for w in WK] for c in meta}})
out += [md(t), ""]
F = S[S["metric"] == "flag"]["value"].value_counts()
fl = S[(S["metric"] == "flag") & S["value"].str.startswith(("CHANGE", "constant"))]
out += ["Flags (weeks with at least 1,000 rows are compared with each other: total variation distance or top-share change above 0.10):", ""]
out += [f"- Windows: {', '.join(f'{k}: {v}' for k, v in F.items())}." + (" Flagged: " + "; ".join(f"{r.column} {r.week}" for r in fl.itertuples()) if len(fl) else " No Windows week is constant or changes suddenly."),
        "- W22-W38 have 0 to 5 Windows PCs, so their values are not assessable; the three weeks with data (W39-W41) agree with each other.",
        "- Before vs after the gap (Windows, W10 to 1 May against 21 Sep to W41), total variation distance of the value distribution: " + ", ".join(f"{sp(c)} {float(L[(L['section']=='step4_before_vs_after_gap') & (L['column']==c) & (L['metric']=='total_variation_distance')]['v'].iloc[0]):.2f}" for c in meta if len(L[(L['section']=='step4_before_vs_after_gap') & (L['column']==c)])) + ". Only `cat_app_crash_weight` (the weight, not a reading) changed its values after the gap.",
        "- Largest week-to-week shift inside W39-W41 (under the 0.10 flag threshold): `cat_network_outage_status` most common value " + ", ".join(f"{w[-3:]} {100 * float(S[(S['column']=='cat_network_outage_status') & (S['week']==w) & (S['metric']=='share_most_common_value')]['v'].iloc[0]):.0f}%" for w in ['2026-W39', '2026-W40', '2026-W41']) + " (W39 holds only 21-27 Sep).",
        f"- Mac, for comparison: three of the 8 columns (`logon_time_status`, `system_crash_score`, `system_crash_status`) are constant in every week W22-W41; the other five vary.", "",
        "## 5. Ticket neutrality, Windows (in-population PCs)", "",
        "Per Saturday, A = PCs with a ticket of the 8 issues in the next 14 days, controls = PCs with no ticket, matched on the same Saturday and the same number of telemetry days in the 43-day window (stratified). Cell = share with a cat_* value in the window. W22-W38 Saturdays have almost no Windows cat data in their windows (the window reaches back at most 45 days), so the informative Saturdays are W39-W41.", ""]
N = L[(L["section"] == "step5_neutrality")]
def nt(scope, c):
    x = N[(N["week"] == scope) & (N["column"] == c)].set_index("metric")["v"]
    return [pct(x["share_A_with_value"]), pct(x["share_matched_controls_with_value"]), f"{x['gap_pp_A_minus_controls']:+.1f}", int(x["A_pc_saturdays_matched"])]
SC = ["all 20 Saturdays W22-W41", "Saturdays W39-W41 (windows that reach the Windows data)"]
rowsn = [[sp(c)] + nt(SC[1], c) + nt(SC[0], c)[:3] for c in meta]
out += [md(pd.DataFrame(rowsn, columns=["column", "A W39-W41", "matched controls", "gap pp", "A PC-Saturdays", "A all 20 Sat.", "controls all 20", "gap pp all 20"])), ""]
allg = N[(N["metric"] == "gap_pp_A_minus_controls") & (N["week"] == SC[1])]["v"]
allg2 = N[(N["metric"] == "gap_pp_A_minus_controls") & (N["week"] == SC[0])]["v"]
out += [f"- All 34 columns, W39-W41: gap between {allg.min():+.1f} and {allg.max():+.1f} points; all 20 Saturdays: {allg2.min():+.1f} to {allg2.max():+.1f}. **No column has a gap over 10 points.**",
        "- By Saturday (the 8 columns, W22-W41) the gap is within -1.4 and +1.9 points; see CSV section step5_neutrality_by_saturday. Group sizes (A and C PCs per Saturday) are in section step5_group_sizes.", "",
        "## 6. Verdict per cat_* column", "",
        "USABLE = covers at least 60% of Windows PCs with telemetry in every week W22-W41, sane, neutral. PARTLY = some weeks or a subset only. NOT USABLE = reason given. Windows coverage is 0.0-0.0% in W20-W38 and about 97% from W39, so no column can be USABLE for W22-W41.", ""]
V = L[L["section"] == "step6_verdict"].pivot(index="column", columns="metric", values="value").reset_index()
V = V.sort_values(["verdict", "column"], ascending=[False, True])
out += [md(V[["column", "verdict", "reason"]]), ""]
vc = V["verdict"].value_counts().to_dict()
out += [f"Counts: {vc}. The {vc.get('NOT USABLE', 0)} NOT USABLE columns are `cat_cpu_weight` and `cat_lookback_seconds` (constant) and 8 weight columns that copy another weight column; the {vc.get('PARTLY', 0)} PARTLY columns are the 11 scores, the 11 status codes and 2 weight columns, usable only in W39-W41 (about 97% of Windows PCs with telemetry that week).", "",
        "**Source pull line: a source pull for the whole fleet W22-W41 would not help.** The two local copies of the category data (the store table and the separate raw category-detail table, which are different Orion tables pulled at different times) both show the same break: no Windows rows from 2 May to 20 Sep, then full coverage from 21 Sep, while Mac is present every week. The break starts and ends on exact day boundaries for the whole fleet at once and the earlier notes also call it a gap at the source. That points to Orion not producing Windows category rows in those 20 weeks; re-pulling the same tables would return the same empty weeks. Not provable without a source query (not done, by instruction)."]
txt = "\n".join(out) + "\n"
open(O + "CAT_COLUMNS_CHECK.md", "w").write(txt)
print(vc)
