"""ORION_BASELINE_V1, step E: builds the main first-timer table, the Mac / VM tables, parts 1-5 and docs/build_log/ORION_BASELINE_V1.md from the CSV files of steps B, C and D. Aggregates only."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import numpy as np
import pandas as pd

import catalog as C

R = ROOT / "reports" / "orion_baseline_v1"
DOC = ROOT / "docs" / "build_log" / "ORION_BASELINE_V1.md"

S = pd.read_csv(R / "reading_stats.csv")
FW = pd.read_csv(R / "fleet_weekly.csv")
COV = pd.read_csv(R / "part4_coverage_weekly.csv")
TOP = pd.read_csv(R / "part3_top10_by_issue.csv")
ALLI = pd.read_csv(R / "part3_all_readings_by_issue.csv")
CASEN = pd.read_csv(R / "part3_case_counts.csv")
TAB = pd.read_csv(R / "table_coverage.csv")
SIZES = pd.read_csv(R / "sample_sizes.csv")

LOW_BAD = {"perf_score", "disk_free", "disk_free_pct", "disk_free_share", "primary_disk_free_space_gb", "bat_health_pct", "os_available_ram_gb", "wl_signal_max", "wl_signal_min", "wl_signal_mean"}
LOW_BAD |= {c for c in S["col"].unique() if c.startswith("cat_") and c.endswith("_score")}
SHORT = {"Slow / unresponsive": "Slow", "Driver reinstall": "Driver", "Component failure": "Component failure", "Windows OS issue": "Windows OS", "Crash / blue screen / restart": "Crash",
         "Disk space / storage": "Disk", "Freezing / hanging": "Freezing", "Wi-Fi": "Wi-Fi", "Boot / power": "Boot", "Battery / charger": "Battery", "Network connectivity": "Network"}
ORDER_T = {t: i for i, t in enumerate(C.ORDER)}


def num(v, unit="", kind="level"):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    a = abs(v)
    if unit.startswith("score") or unit in ("%", "cycles", "status code") or unit.startswith("% of"):
        s = f"{v:.0f}"
    elif a >= 100:
        s = f"{v:,.0f}"
    elif a >= 10:
        s = f"{v:.0f}"
    elif a >= 1:
        s = f"{v:.1f}" if abs(v - round(v)) > 0.05 else f"{v:.0f}"
    elif a == 0:
        s = "0"
    else:
        s = f"{v:.2f}"
    suffix = {"%": "%", "GB": " GB", "days": " days", "cycles": " cycles"}.get(unit, "")
    if unit.startswith("% of"):
        suffix = "%"
    return s + suffix


def rng(a, b, unit, kind):
    sa, sb = num(a, unit, kind), num(b, unit, kind)
    if unit in ("GB", "days", "cycles"):
        sa = sa.replace(" GB", "").replace(" days", "").replace(" cycles", "")
    return f"{sa} to {sb}"


def stat(col, grp="ALL PCs"):
    x = S[(S["col"] == col) & (S["grp"] == grp)]
    return x.iloc[0] if len(x) and x.iloc[0]["filled"] > 0 else None


def applies(col):
    """Which PC types have readings (fill at least 5%) for this reading."""
    out = []
    for g in ("Windows", "Mac", "VM"):
        r = stat(col, g)
        if r is not None and r["fill"] >= 0.05 and r["rows"] >= 1000:
            out.append(g)
    return out


def unusual(r, col, unit, kind):
    if col in LOW_BAD:
        return f"below {num(r['p05'], unit, kind)}"
    p95 = r["p95"]
    if kind == "count" and p95 <= 0:
        return f"any (1 or more; happens on {r['any_share'] * 100:.0f}% of PC-days)" if r["any_share"] >= 0.005 else f"any (1 or more; {r['any_share'] * 100:.1f}% of PC-days)"
    if kind == "count" and p95 < 1:
        return f"1 or more (on {r['any_share'] * 100:.0f}% of PC-days)"
    return f"above {num(p95, unit, kind)}"


def best_issue(col):
    x = ALLI[(ALLI["col"] == col) & (ALLI["case_cover"] >= 0.3)]
    if x.empty:
        x = ALLI[ALLI["col"] == col]
    return None if x.empty else x.sort_values("strength", ascending=False).iloc[0]


def before(col, unit, kind):
    b = best_issue(col)
    if b is None:
        return "not enough cases"
    cm, hm = b["case_median"], b["healthy_median"]
    weak = " - no clear difference" if b["strength"] < 0.03 else ""
    if kind == "count" and max(cm, hm) < 0.05:
        return f"any in {b['case_share_any'] * 100:.0f}% of weeks vs {b['healthy_share_any'] * 100:.0f}% healthy ({SHORT[b['issue']]}{weak})"
    return f"{num(cm, unit, kind)} vs {num(hm, unit, kind)} healthy ({SHORT[b['issue']]}{weak})"


NOTES = {"disk_pct": ". Mac values are not usable: the parser reads the first volume of the Mac disk text (Mac median 4% used).",
         "disk_free_pct": ". Mac values are not usable (derived from disk used)."}


def name_with_scope(col, name):
    ap = applies(col)
    if ap == ["Mac"]:
        return name + " (Mac only)"
    if ap == ["Windows"]:
        return name + " (Windows only)"
    if "Mac" not in ap and ap:
        return name + " (Windows + VM only)"
    return name


# ------------------------------------------------------------------ main table
main = S[(S["main"]) & (S["grp"] == "ALL PCs") & (S["filled"] > 0)].copy()
main["ord_t"] = main["table"].map(ORDER_T)
main["ord_a"] = main["area"].map({a: i for i, a in enumerate(C.AREAS)})
main = main.sort_values(["ord_a", "ord_t"], kind="stable")
rows = []
for _, r in main.iterrows():
    rows.append({"Area": r["area"], "Reading": name_with_scope(r["col"], r["name"]), "What it means": r["meaning"] + NOTES.get(r["col"], ""), "Unit": r["unit"],
                 "Normal value on a typical PC": num(r["p50"], r["unit"], r["kind"]) if not (r["kind"] == "count" and r["p50"] == 0) else "0",
                 "Normal range (25th to 75th percentile)": rng(r["p25"], r["p75"], r["unit"], r["kind"]) if r["p25"] != r["p75"] else f"{num(r['p25'], r['unit'], r['kind'])} (same for most PCs)",
                 "Unusual when (95th or 5th percentile, the bad side)": unusual(r, r["col"], r["unit"], r["kind"]),
                 "Typical value in the week before a ticket of its most related issue": before(r["col"], r["unit"], r["kind"]),
                 "_col": r["col"], "_table": r["table"]})
MAIN = pd.DataFrame(rows)
MAIN.drop(columns=["_col", "_table"]).to_csv(R / "main_table.csv", index=False)

# ------------------------------------------------------------------ Mac / VM tables: differ more than 20% from all PCs
def differs(col, g):
    a, t = stat(col, "ALL PCs"), stat(col, g)
    if a is None or t is None or t["fill"] < 0.05 or t["rows"] < 1000:
        return None
    if a["p50"] == 0 and t["p50"] == 0:
        ra, rt = a["any_share"], t["any_share"]
        if ra == 0 and rt == 0:
            return None
        d = abs(rt - ra) / max(ra, 1e-9)
        what = "share of PC-days with one or more"
    else:
        if a["p50"] == 0:
            return (9.99, "all-PC median is 0") if t["p50"] != 0 else None
        d = abs(t["p50"] - a["p50"]) / abs(a["p50"])
        what = "median"
    return (d, what) if d > 0.20 else None


def type_table(g):
    out = []
    for _, m in MAIN.iterrows():
        d = differs(m["_col"], g)
        if d is None:
            continue
        t, a = stat(m["_col"], g), stat(m["_col"], "ALL PCs")
        mm = main[main["col"] == m["_col"]].iloc[0]
        out.append({"Area": m["Area"], "Reading": m["Reading"].replace(" (Windows + VM only)", "").replace(" (Mac only)", ""), "Unit": m["Unit"],
                    f"Normal value ({g})": num(t["p50"], mm["unit"], mm["kind"]), f"Normal range ({g})": rng(t["p25"], t["p75"], mm["unit"], mm["kind"]),
                    f"Unusual when ({g})": unusual(t, m["_col"], mm["unit"], mm["kind"]), "All PCs normal": num(a["p50"], mm["unit"], mm["kind"]),
                    "Difference": (d[1] if d[0] == 9.99 else f"{d[0] * 100:.0f}% ({d[1]})")})
    return pd.DataFrame(out)


MAC, VM = type_table("Mac"), type_table("VM")
MAC.to_csv(R / "main_table_mac.csv", index=False)
VM.to_csv(R / "main_table_vm.csv", index=False)

# ------------------------------------------------------------------ part 2 tables
def p2_levels():
    out = []
    for _, r in main.iterrows():
        if r["kind"] == "count":
            continue
        u, k = r["unit"], r["kind"]
        out.append([r["name"], u, f"{r['fill'] * 100:.0f}%", num(r["p10"], u, k), num(r["p25"], u, k), num(r["p50"], u, k), num(r["p75"], u, k), num(r["p90"], u, k), num(r["p99"], u, k),
                    f"{r['zero_share'] * 100:.0f}%", num(r["mad_day"], u, k)])
    return pd.DataFrame(out, columns=["Reading", "Unit", "Filled", "10th", "25th", "Median", "75th", "90th", "99th", "Zeros", "Typical day-to-day change (median |change|)"])


def p2_counts():
    out = []
    for _, r in main.iterrows():
        if r["kind"] != "count":
            continue
        u, k = r["unit"], r["kind"]
        out.append([r["name"], f"{r['fill'] * 100:.0f}%", f"{r['any_share'] * 100:.1f}%", num(r["median_when_any"], u, k), num(r["p50"], u, k), num(r["p90"], u, k), num(r["p99"], u, k), num(r["mad_day"], u, k)])
    return pd.DataFrame(out, columns=["Reading", "Filled", "PC-days with 1 or more", "Median on those days", "Median (all days)", "90th", "99th", "Typical day-to-day change"])


P2L, P2C = p2_levels(), p2_counts()
S.round(4).to_csv(R / "part2_baseline_by_type.csv", index=False)

# ------------------------------------------------------------------ part 3 text
def p3_block(issue):
    t = TOP[TOP["issue"] == issue].sort_values("rank")
    n = CASEN[CASEN["issue"] == issue].iloc[0]
    lines = [f"**{issue}**: {n['case_pc_weeks']:,} PC-weeks with a ticket (Windows {n['cases_windows']:,}, Mac {n['cases_mac']:,}, VM {n['cases_vm']:,}) against {n['healthy_pc_weeks']:,} healthy PC-weeks.", "",
             "| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |", "|---|---|---|---|---|---|"]
    for _, r in t.iterrows():
        u, k = r["unit"], r["kind"]
        cm, hm = r["case_median"], r["healthy_median"]
        if k == "count" and max(cm, hm) < 0.05:
            cs, hs = f"any in {r['case_share_any'] * 100:.0f}% of weeks", f"any in {r['healthy_share_any'] * 100:.0f}%"
            ratio = f"x{r['case_share_any'] / r['healthy_share_any']:.1f}" if r["healthy_share_any"] > 0 else "–"
        else:
            cs, hs = num(cm, u, k), num(hm, u, k)
            ratio = f"x{cm / hm:.2f}" if hm > 0 else "healthy median 0"
        nm = r["name"]
        per = " per day" if u == "count per day" and not cs.startswith("any") else ""
        words = f"{nm}: {cs}{per} in the week before a {SHORT[issue]} ticket vs {hs}{per} on healthy PCs"
        out_note = "" if r["case_cover"] >= 0.8 else f" ({r['case_cover'] * 100:.0f}% of the cases have this reading)"
        lines.append(f"| {int(r['rank'])} | {nm} | {cs} | {hs} | {ratio} | {words}{out_note} |")
    return "\n".join(lines)


# ------------------------------------------------------------------ part 4 table
def p4_table():
    out = []
    for fid, fname, ftab, fexpr, how, test in C.FLEET:
        x = FW[FW["measure_id"] == fid]
        row = [fname]
        for g in ("ALL PCs", "Windows", "Mac", "VM"):
            y = x[x["grp"] == g]
            if y.empty or y["pcs_reporting"].sum() == 0:
                row.append("no data")
            else:
                row.append(f"{y['share'].mean() * 100:.1f}% ({y['share'].min() * 100:.1f}-{y['share'].max() * 100:.1f})")
        out.append(row)
    for g_label, f in (("Fleet coverage: PCs reporting per day / registry", "share_of_registry_per_day"), ("Fleet coverage: PCs with at least one day in the week / registry", "share_of_registry_in_week")):
        row = [g_label]
        for g in ("ALL PCs", "Windows", "Mac", "VM"):
            y = COV[COV["group"] == g]
            row.append(f"{y[f].mean() * 100:.1f}% ({y[f].min() * 100:.1f}-{y[f].max() * 100:.1f})")
        out.append(row)
    return pd.DataFrame(out, columns=["Measure (share of PCs that reported in the week)", "ALL PCs: mean of 16 weeks (lowest-highest week)", "Windows", "Mac", "VM"])


P4 = p4_table()
P4.to_csv(R / "part4_fleet_table.csv", index=False)

# ------------------------------------------------------------------ part 5
def p5():
    out = []
    pc = S[(S["table"] == "perf_category") & S["col"].str.endswith("_score")]
    tel = S[(S["col"] == "perf_score")]
    for src_name, d in (("Orion performance score (overall)", tel),) + tuple(((n, pc[pc["col"] == c]) for c, n in [(c, x) for c, x in zip(pc["col"].unique(), pc.drop_duplicates("col")["name"])])):
        row = {"Score": src_name}
        for g in ("ALL PCs", "Windows", "Mac", "VM"):
            y = d[d["grp"] == g]
            if y.empty or y.iloc[0]["filled"] < 1000:
                row[g] = "no rows in W22-W37" if (y.empty or y.iloc[0]["rows"] < 1000) else "too few rows"
                continue
            y = y.iloc[0]
            if y["p01"] == y["p99"]:
                row[g] = f"constant {y['p50']:.0f}"
            else:
                tag = f"constant {y['p50']:.0f} for 90%+ of days; " if y["p10"] == y["p90"] else ""
                row[g] = f"{tag}median {y['p50']:.0f} (10th {y['p10']:.0f}, 25th {y['p25']:.0f}, 75th {y['p75']:.0f}, 90th {y['p90']:.0f})"
        out.append(row)
    return pd.DataFrame(out)


P5 = p5()
P5.to_csv(R / "part5_scores.csv", index=False)

for nm_, d in (("main_table", MAIN), ):
    pass

# ------------------------------------------------------------------ write helper values for the document
def md(df, cols=None):
    cols = cols or list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols) + " |")
    return "\n".join(lines)


import json
json.dump({"main": md(MAIN.drop(columns=["_col", "_table", "Area"]).assign(**{"Reading": MAIN["Area"] + ": " + MAIN["Reading"]})),
           "mac": md(MAC), "vm": md(VM), "p2l": md(P2L), "p2c": md(P2C), "p4": md(P4), "p5": md(P5),
           "p3": {i: p3_block(i) for i in C.ISSUES11}}, open(R / "_rendered.json", "w"))
print(len(MAIN), "main rows;", len(MAC), "Mac rows;", len(VM), "VM rows")
