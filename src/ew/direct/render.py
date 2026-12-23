"""Markdown tables of the direct_v1 report from the CSVs in reports/direct_v1/ (python -m ew.direct.render -> reports/direct_v1/tables.md). Counts only."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ew.direct.report import ci, md_table, n_, out_dir, signed

METHODS = ["A1", "A2", "A3", "A3r", "A3_noNEW", "A4", "rule a (training top 3)", "rule b (own last 3)", "rule c (random 3)"]
ISSUES = ["TOTAL", "Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
SC_ALL, SC_NB = "all tickets", "without the 15 bulk-closed Freezing tickets"
PCT = lambda x: "n/a" if pd.isna(x) else f"{100 * x:.1f}%"


def table1_total(t: pd.DataFrame, scope: str) -> str:
    x = t[(t.issue == "TOTAL") & (t.scope == scope)].set_index("method").loc[[m for m in METHODS if m in set(t.method)]].reset_index()
    rows = []
    for r in x.itertuples():
        rows.append({"method": r.method, "scorable tickets": n_(r.scorable_tickets), "scorable hours": n_(r.scorable_hours),
                     "top-3 tickets": ci(r.top3_tickets, r.top3_tickets_lo, r.top3_tickets_hi), "issue_b2": n_(r.b2_top3_tickets), "change": signed(r.change_top3_tickets),
                     "top-1 tickets": ci(r.top1_tickets, r.top1_tickets_lo, r.top1_tickets_hi), "issue_b2 ": n_(r.b2_top1_tickets), "change ": signed(r.change_top1_tickets)})
    a = md_table(pd.DataFrame(rows))
    rows = []
    for r in x.itertuples():
        rows.append({"method": r.method, "top-3 hours": ci(r.top3_hours, r.top3_hours_lo, r.top3_hours_hi), "issue_b2": n_(r.b2_top3_hours), "change": signed(r.change_top3_hours),
                     "top-1 hours": ci(r.top1_hours, r.top1_hours_lo, r.top1_hours_hi), "issue_b2 ": n_(r.b2_top1_hours), "change ": signed(r.change_top1_hours)})
    return a + "\n\n" + md_table(pd.DataFrame(rows))


def pivot(t: pd.DataFrame, scope: str, col: str, with_b2: bool = False, hours: bool = False) -> str:
    x = t[t.scope == scope]
    ms = [m for m in METHODS if m in set(t.method)]
    rows = []
    for iss in ISSUES:
        r = {"issue": iss}
        s = x[(x.issue == iss) & (x.method == ms[0])].iloc[0]
        r["scorable"] = n_(s["scorable_hours" if hours else "scorable_tickets"])
        for m in ms:
            y = x[(x.issue == iss) & (x.method == m)].iloc[0]
            r[m] = n_(y[col])
        rows.append(r)
    return md_table(pd.DataFrame(rows))


def per_issue_b2(t: pd.DataFrame, scope: str, col: str) -> str:
    x = t[t.scope == scope]
    ms = [m for m in ("A1", "A2", "A3", "A3_noNEW", "A4") if m in set(t.method)]
    rows = []
    for iss in ISSUES:
        r = {"issue": iss}
        for m in ms:
            y = x[(x.issue == iss) & (x.method == m)].iloc[0]
            r[m] = f"{n_(y[col])} vs {n_(y['b2_' + col])} ({signed(y[col] - y['b2_' + col])})"
        rows.append(r)
    return md_table(pd.DataFrame(rows))


def table2(d: pd.DataFrame, scope: str) -> str:
    x = d[d.scope == scope]
    out = []
    for c in x.contrast.unique():
        rows = []
        for iss in ISSUES:
            r = {"issue": iss}
            for g, m, lab in (("top3", "tickets", "top-3 tickets"), ("top3", "hours", "top-3 hours"), ("top1", "tickets", "top-1 tickets"), ("top1", "hours", "top-1 hours")):
                y = x[(x.contrast == c) & (x.issue == iss) & (x.group == g) & (x.measure == m)].iloc[0]
                r[lab] = f"{signed(y.a_minus_b)} ({signed(y.lo)} to {signed(y.hi)})"
            rows.append(r)
        out.append(f"**{c}**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def fleet(fl: pd.DataFrame) -> str:
    x = fl[fl.ranking.isin(["probability", "recency", "expected"])]
    rows = []
    for sh in sorted(x.flag_share_pct.unique()):
        for m in x.method.unique():
            y = x[(x.method == m) & (x.flag_share_pct == sh)]
            if y.empty:
                continue
            r = y.iloc[0]
            lo = r.get("tickets_caught_lo")
            rows.append({"flag share": f"{sh:g}%", "method": m, "PCs flagged": n_(r.pcs_flagged), "tickets caught": (ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi) if pd.notna(lo) else f"{r.tickets_caught:.1f}"),
                         "share of tickets": PCT(r.share_of_tickets), "hours caught": n_(r.hours_caught), "share of hours": PCT(r.share_of_hours), "lift (tickets)": f"{r.lift_tickets:.0f}x", "median days of warning": ("n/a" if pd.isna(r.get("median_warning_days")) else f"{r.median_warning_days:.1f}")})
    return md_table(pd.DataFrame(rows))


def watch(wl: pd.DataFrame) -> str:
    out = []
    for sh in sorted(wl.flag_share_pct.unique()):
        x = wl[wl.flag_share_pct == sh]
        ms = [m for m in METHODS if m in set(x.method)]
        rows = []
        for iss in ISSUES[1:]:
            r = {"issue": iss, "tickets": n_(x[(x.issue == iss)].tickets.iloc[0])}
            for m in ms:
                y = x[(x.issue == iss) & (x.method == m)].iloc[0]
                r[m] = f"{y.tickets_caught:.1f} / {y.hours_caught:,.0f} h" if m in ("rule a (training top 3)", "rule c (random 3)") else f"{y.tickets_caught:.0f} / {y.hours_caught:,.0f} h"
            rows.append(r)
        tot = {"issue": "all issues (sum)", "tickets": n_(x[x.method == ms[0]].tickets.sum())}
        for m in ms:
            y = x[x.method == m]
            tot[m] = f"{y.tickets_caught.sum():.0f} / {y.hours_caught.sum():,.0f} h"
        rows.append(tot)
        out.append(f"**Watchlist of {sh:g}% of the PCs per issue** (tickets of the issue caught / hours of those tickets; a ticket fitting two issues counts under both)\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def split(sp: pd.DataFrame, spi: pd.DataFrame) -> str:
    rows = [{"method": r.method, "PCs on a list": n_(r.pcs_on_a_list), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": PCT(r.share_of_tickets),
             "hours caught": ci(r.hours_caught, r.hours_caught_lo, r.hours_caught_hi), "share of hours": PCT(r.share_of_hours), "lift (tickets)": f"{r.lift_tickets:.0f}x", "median days of warning": f"{r.median_warning_days:.1f}"} for r in sp.itertuples()]
    a = md_table(pd.DataFrame(rows))
    x = spi[spi.method == "A3r"]
    b = md_table(pd.DataFrame([{"issue": r.issue, "training tickets": n_(r.training_tickets), "share of PCs on the list": f"{r.share_of_pcs_pct:.3f}%", "tickets of the issue": n_(r.tickets), "caught on own list": f"{r.tickets_caught_on_own_list:.0f}", "hours caught on own list": n_(r.hours_caught_on_own_list)} for r in x.itertuples()]))
    return a + "\n\nShares of the 1% budget by issue (the same for every input set):\n\n" + b


def roc(r: pd.DataFrame, bri: pd.DataFrame) -> str:
    ms = [m for m in METHODS if m in set(r.method)]
    out = []
    for col, lo, hi, title in (("roc_auc", "roc_auc_lo", "roc_auc_hi", "ROC-AUC (raw scores)"), ("average_precision", "ap_lo", "ap_hi", "average precision (raw scores; level set by the healthy sampling of the frame)")):
        rows = []
        for iss in ISSUES[1:]:
            d = {"issue": iss}
            for m in ms:
                y = r[(r.method == m) & (r.issue == iss)].iloc[0]
                d[m] = f"{y[col]:.3f} ({y[lo]:.3f}-{y[hi]:.3f})" if col == "roc_auc" else f"{y[col]:.4f} ({y[lo]:.4f}-{y[hi]:.4f})"
            rows.append(d)
        out.append(f"**{title}**\n\n" + md_table(pd.DataFrame(rows)))
    rows = []
    for iss in ISSUES[1:]:
        d = {"issue": iss}
        for m in ms:
            y = bri[(bri.method == m) & (bri.issue == iss)].iloc[0]
            d[m] = f"{y.brier:.6f} (fleet rate {y.brier_of_the_fleet_rate:.6f}); pred/obs {y.mean_predicted / y.observed_rate:.2f}"
        rows.append(d)
    out.append("**Brier score of the calibrated scores on the validation fleet (whole-fleet weights), the Brier score of always predicting the fleet rate, and mean predicted over observed rate**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def inputs(s: str) -> str:
    top = pd.read_csv(out_dir() / f"top_inputs_{s}.csv").head(20)
    a = md_table(pd.DataFrame([{"rank": r.rank, "input": r.input, "plain meaning": r.plain_meaning, "mean gain share over the 8 issues": f"{100 * r.mean_gain_share_over_8_issues:.2f}%", "issue where largest": f"{r.issue_where_largest} ({100 * r.largest_gain_share_in_one_issue:.1f}%)"} for r in top.itertuples()]))
    per = pd.read_csv(out_dir() / f"top3_inputs_per_issue_{s}.csv")
    b = md_table(pd.DataFrame([{"issue": r.issue, "rank": r.rank_in_issue, "input": r.input, "plain meaning": r.plain_meaning, "gain share in the issue": f"{100 * r.share:.1f}%"} for r in per.itertuples()]))
    return a + "\n\nTop 3 inputs of each issue:\n\n" + b


def quick(q: pd.DataFrame) -> str:
    return md_table(pd.DataFrame([{"input set": r.input_set, "algorithm (library default)": r.algorithm.replace("_", " "), "top-3 tickets": n_(r.top3_tickets), "XGBoost top-3": n_(r.xgboost_top3_tickets), "difference": signed(r.top3_difference_tickets),
                                   "relative": f"{100 * r.top3_difference_relative:+.1f}%", "top-1 tickets": n_(r.top1_tickets), "XGBoost top-1": n_(r.xgboost_top1_tickets), "top-3 hours": n_(r.top3_hours), "XGBoost top-3 hours": n_(r.xgboost_top3_hours),
                                   "more than 2% better": "yes" if r.more_than_2_percent_better else "no", "fit seconds": f"{r.fit_seconds:.0f}"} for r in q.itertuples()]))


def run() -> str:
    d = out_dir()
    t = pd.read_csv(d / "table1_named_correctly.csv")
    parts = ["# direct_v1 tables (validation W32-W36; counts only)\n"]
    parts += ["## Table 1, all tickets: totals\n", table1_total(t, SC_ALL), "\n## Table 1, without the 15 bulk-closed Freezing tickets: totals\n", table1_total(t, SC_NB)]
    for scope, tag in ((SC_ALL, "all tickets"), (SC_NB, "without the 15 bulk-closed Freezing tickets")):
        parts.append(f"\n## Table 1 per issue, {tag}\n")
        parts += ["Top-3 tickets named correctly\n", pivot(t, scope, "top3_tickets"), "\nTop-1 tickets named correctly\n", pivot(t, scope, "top1_tickets"),
                  "\nTop-3 hours of the tickets named correctly\n", pivot(t, scope, "top3_hours", hours=True), "\nTop-1 hours of the tickets named correctly\n", pivot(t, scope, "top1_hours", hours=True),
                  "\nTop-3 tickets: now against issue_b2 XGBoost of the same arm (change)\n", per_issue_b2(t, scope, "top3_tickets"), "\nTop-1 tickets: now against issue_b2 (change)\n", per_issue_b2(t, scope, "top1_tickets"),
                  "\nTop-3 hours: now against issue_b2 (change)\n", per_issue_b2(t, scope, "top3_hours"), "\nTop-1 hours: now against issue_b2 (change)\n", per_issue_b2(t, scope, "top1_hours")]
    t2 = pd.read_csv(d / "table2_paired_differences.csv")
    parts += ["\n## Table 2, all tickets: paired differences\n", table2(t2, SC_ALL), "\n## Table 2, without the 15 bulk-closed Freezing tickets\n", table2(t2, SC_NB)]
    fl, wl = pd.read_csv(d / "early_warning_fleet_flag.csv"), pd.read_csv(d / "early_warning_watchlists.csv")
    parts += ["\n## Early warning: fleet flag each Saturday (one issue per PC, highest calibrated probability)\n", fleet(fl), "\n## Early warning: per-issue watchlists\n", watch(wl),
              "\n## Early warning: split budget (1% of the PCs in total)\n", split(pd.read_csv(d / "early_warning_split_budget.csv"), pd.read_csv(d / "early_warning_split_budget_by_issue.csv"))]
    parts += ["\n## ROC-AUC, average precision, Brier\n", roc(pd.read_csv(d / "roc_auc_average_precision.csv"), pd.read_csv(d / "calibration_brier.csv"))]
    parts += ["\n## Top 20 inputs of A3r (XGBoost gain)\n", inputs("A3r"), "\n## Top 20 inputs of A4 (XGBoost gain)\n", inputs("A4")]
    parts += ["\n## Quick check: other algorithms at library defaults\n", quick(pd.read_csv(d / "quick_check_other_algorithms.csv"))]
    md = "\n".join(parts) + "\n"
    (d / "tables.md").write_text(md, encoding="utf-8")
    return md


if __name__ == "__main__":
    run()
    print("written")
