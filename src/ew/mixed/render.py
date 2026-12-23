"""reports/<contest>/tables.md: every table of the step in markdown, from the CSVs of ew.mixed.report (counts, hours and shares only)."""

from __future__ import annotations

import json
from typing import List

import numpy as np
import pandas as pd

from ew.mixed import settings as S
from ew.mixed.report import ci, md_table, n_, signed, out_dir

ISSUES = S.ISSUES
SHORT = {"Slow / unresponsive": "Slow", "Freezing / hanging": "Freezing", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Disk space / storage": "Disk", "Driver reinstall": "Driver",
         "Wi-Fi": "Wi-Fi", "Battery / charger": "Battery", "TOTAL": "TOTAL"}
NAMING_METHODS = ["F1", "F2", "A3r", "F3", "A4", "F2 logistic regression (default)", "F3 logistic regression (default)", "rule a (training top 3)", "rule b (own last 3)", "rule c (random 3)"]


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(out_dir() / f"{name}.csv")


def sec(title: str, *parts: str) -> str:
    return f"### {title}\n\n" + "\n\n".join(p for p in parts if p) + "\n"


def detector_tables() -> str:
    d = read("detector_checks")
    rows = []
    for fam, g in d.groupby("family", sort=False):
        any_ = g[g["issue"] == "any issue"].iloc[0]
        rel = g[g["related"]]
        txt = "; ".join(f"{SHORT[r.issue]} {r.roc_auc:.3f} ({r.roc_auc_lo:.3f}-{r.roc_auc_hi:.3f})" for r in rel.itertuples()) or "none named by the brief"
        rows.append({"family": any_["label"], "rows with a score": f"{any_['rows_with_score'] * 100:.1f}%", "ROC-AUC for the related issue(s)": txt,
                     "ROC-AUC for any issue": f"{any_.roc_auc:.3f} ({any_.roc_auc_lo:.3f}-{any_.roc_auc_hi:.3f})", "average precision, any issue": f"{any_.average_precision:.5f}"})
    full = read("detector_auc_all_issues")
    mat = full.pivot_table(index="family", columns="issue", values="roc_auc", sort=False)[ISSUES].round(3)
    mat.columns = [SHORT[c] for c in mat.columns]
    mat = mat.reset_index().rename(columns={"family": "family (validation ROC-AUC against each issue)"})
    return sec("Detector checks: ROC-AUC of each family score on the validation rows (frame sample, 65,943 rows; weighted; 95% interval from 1,000 resamples of PCs)",
               md_table(pd.DataFrame(rows)), "ROC-AUC of every family score against every issue (point values; a PC with no reading of the family ranks lowest):", md_table(mat.astype(object).where(mat.notna(), "")))


def naming_tables() -> str:
    t = read("table1_named_correctly_long")
    out = []
    for scope in ["all tickets", "without the 15 bulk-closed Freezing tickets"]:
        x = t[t["scope"] == scope]
        rows = []
        for m in NAMING_METHODS:
            g = x[(x["method"] == m) & (x["issue"] == "TOTAL")]
            if not len(g):
                continue
            d = {r.group: r for r in g.itertuples()}
            rows.append({"method": m, "scorable tickets": n_(d["scorable"].tickets), "scorable hours": n_(d["scorable"].hours), "top-3 tickets": ci(d["top3"].tickets, d["top3"].tickets_lo, d["top3"].tickets_hi),
                         "top-1 tickets": ci(d["top1"].tickets, d["top1"].tickets_lo, d["top1"].tickets_hi), "top-3 hours": ci(d["top3"].hours, d["top3"].hours_lo, d["top3"].hours_hi),
                         "top-1 hours": ci(d["top1"].hours, d["top1"].hours_lo, d["top1"].hours_hi)})
        out.append(sec(f"Naming, totals ({scope})", md_table(pd.DataFrame(rows))))
        for grp, meas, title in (("top3", "tickets", "top-3 tickets"), ("top1", "tickets", "top-1 tickets"), ("top3", "hours", "top-3 hours"), ("top1", "hours", "top-1 hours")):
            rows = []
            for iss in ["TOTAL"] + ISSUES:
                rec = {"issue": SHORT[iss]}
                sc = x[(x["method"] == "A4") & (x["issue"] == iss) & (x["group"] == "scorable")]
                rec["scorable"] = n_(sc[meas].iloc[0]) if len(sc) else ""
                for m in NAMING_METHODS:
                    g = x[(x["method"] == m) & (x["issue"] == iss) & (x["group"] == grp)]
                    rec[m.replace(" logistic regression (default)", " LR").replace("rule a (training top 3)", "rule a").replace("rule b (own last 3)", "rule b").replace("rule c (random 3)", "rule c")] = n_(g[meas].iloc[0]) if len(g) else ""
                rows.append(rec)
            out.append(sec(f"Naming per issue, {title} ({scope})", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def paired_tables() -> str:
    t = read("table2_mixed_against_direct")
    out = []
    for scope in ["all tickets", "without the 15 bulk-closed Freezing tickets"]:
        for contrast in ["F2 minus A3r", "F3 minus A4", "F2 logistic regression (default) minus F2", "F3 logistic regression (default) minus F3"]:
            x = t[(t["scope"] == scope) & (t["contrast"] == contrast)]
            if not len(x):
                continue
            rows = []
            for iss in ["TOTAL"] + ISSUES:
                rec = {"issue": SHORT[iss]}
                for grp in ("top3", "top1"):
                    for meas in ("tickets", "hours"):
                        g = x[(x["issue"] == iss) & (x["group"] == grp) & (x["measure"] == meas)]
                        rec[f"{'top-3' if grp == 'top3' else 'top-1'} {meas}"] = f"{signed(g['a_minus_b'].iloc[0])} ({signed(g['lo'].iloc[0])} to {signed(g['hi'].iloc[0])})" if len(g) else ""
                rows.append(rec)
            out.append(sec(f"Mixed against direct, paired difference: {contrast} ({scope}; 95% interval from 1,000 paired resamples of PCs)", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def frame_early_warning() -> str:
    fl = read("early_warning_fleet_flag_frame")
    fl = fl[fl["method"].isin(["F1", "F2", "A3r", "F3", "A4", "rule b (own last 3)"])]
    out = []
    for sh in sorted(fl["flag_share_pct"].unique()):
        x = fl[fl["flag_share_pct"] == sh]
        rows = [{"method": r.method, "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": f"{r.share_of_tickets * 100:.1f}%", "hours caught": n_(r.hours_caught),
                 "lift over random": n_(r.lift_tickets, 1), "median days of warning": n_(r.median_warning_days, 1)} for r in x.itertuples()]
        out.append(sec(f"Early warning on the frame sample: fleet flag each Saturday, {sh:g}% of the PCs (one issue per PC; 1,359 scorable tickets)", md_table(pd.DataFrame(rows))))
    sp = read("early_warning_split_budget_frame")
    rows = [{"method": r.method, "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": f"{r.share_of_tickets * 100:.1f}%", "hours caught": n_(r.hours_caught),
             "median days of warning": n_(r.median_warning_days, 1)} for r in sp.itertuples()]
    out.append(sec("Early warning on the frame sample: split budget (1% of the PCs in total shared by issue)", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def roc_tables() -> str:
    r = read("roc_auc_average_precision")
    out = []
    for meas, lo, hi, title in (("roc_auc", "roc_auc_lo", "roc_auc_hi", "ROC-AUC"), ("average_precision", "ap_lo", "ap_hi", "Average precision")):
        rows = []
        for iss in ISSUES:
            rec = {"issue": SHORT[iss]}
            for m in ["F1", "F2", "A3r", "F3", "A4"]:
                g = r[(r["method"] == m) & (r["issue"] == iss)]
                rec[m] = f"{g[meas].iloc[0]:.3f} ({g[lo].iloc[0]:.3f}-{g[hi].iloc[0]:.3f})" if meas == "roc_auc" else f"{g[meas].iloc[0]:.4f} ({g[lo].iloc[0]:.4f}-{g[hi].iloc[0]:.4f})"
            rows.append(rec)
        mean = {"issue": "mean over the 8 issues"}
        for m in ["F1", "F2", "A3r", "F3", "A4"]:
            mean[m] = f"{r[r['method'] == m][meas].mean():.3f}" if meas == "roc_auc" else f"{r[r['method'] == m][meas].mean():.4f}"
        rows.append(mean)
        out.append(sec(f"{title} per issue on the validation rows (raw scores; weighted frame sample; 95% interval from 1,000 resamples of PCs)", md_table(pd.DataFrame(rows))))
    qc = read("quick_check_logistic_regression") if (out_dir() / "quick_check_logistic_regression.csv").stat().st_size > 5 else pd.DataFrame()
    rows = [{"input set": q.input_set, "logistic regression top-3": n_(q.top3_tickets), "XGBoost top-3": n_(q.xgboost_top3_tickets), "difference": signed(q.top3_difference_tickets),
             "relative": f"{q.top3_difference_relative * 100:+.2f}%", "top-1 LR / XGBoost": f"{n_(q.top1_tickets)} / {n_(q.xgboost_top1_tickets)}", "top-3 hours LR / XGBoost": f"{n_(q.top3_hours)} / {n_(q.xgboost_top3_hours)}",
             "more than 2% better": "yes" if q.more_than_2_percent_better else "no"} for q in qc.itertuples()]
    if rows:
        out.append(sec("Quick check: logistic regression (default) beside XGBoost on the same inputs (tickets named correctly in the top 3, 1,359 scorable tickets)", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def fleet_tables() -> str:
    t = read("fleet_table1")
    w = read("fleet_table2_warning")
    ctx = json.load(open(out_dir() / "context.json"))
    order = ["weekly direct A4", "F1 list", "F2 list", "F3 list", "triggers alone (20% of the budget)", "F3 list (80%) + daily triggers (20%)", "F2 list (80%) + daily triggers (20%)", "triggers alone (whole budget)"]
    names = {"1": "1% of the scorable PCs per week (fleet list)", "5": "5% of the scorable PCs per week (fleet list)", "split": "split budget (1% in total, shared by issue)"}
    out = []
    rand = read("random_expectation")
    for b in ("1", "5", "split"):
        x = t[(t["budget"].astype(str) == b) & (t["issue"] == "TOTAL")]
        rows = []
        for s in order:
            g = x[x["setup"] == s]
            if not len(g):
                continue
            r = g.iloc[0]
            rr = rand[(rand["setup"] == s) & (rand["budget"].astype(str) == b)]
            rows.append({"setup": s, "alerts": n_(r.alerts), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": f"{r.share_of_tickets * 100:.1f}%",
                         "weekly direct A4": n_(r.weekly_tickets_caught) if pd.notna(r.weekly_tickets_caught) else "", "change": f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})" if pd.notna(r.change_tickets) else "",
                         "hours caught": n_(r.hours_caught), "hours change": f"{signed(r.change_hours)} ({signed(r.change_hours_lo)} to {signed(r.change_hours_hi)})" if pd.notna(r.change_hours) else "",
                         "caught per 1,000 alerts": n_(r.tickets_caught_per_1000_alerts, 1), "expected if the alerts fell on random PCs": n_(rr["expected_if_the_same_alerts_fell_on_random_PCs"].iloc[0], 1) if len(rr) else ""})
        out.append(sec(f"Early warning, whole fleet, totals, {names[b]}", md_table(pd.DataFrame(rows))))
    for b in ("1", "5", "split"):
        for s in order:
            x = t[(t["budget"].astype(str) == b) & (t["setup"] == s)]
            if not len(x) or (s.startswith("triggers") and b == "split") or (b == "split" and "+" in s):
                continue
            rows = []
            for iss in ["TOTAL"] + ISSUES:
                g = x[x["issue"] == iss]
                if not len(g):
                    continue
                r = g.iloc[0]
                rows.append({"issue": SHORT[iss], "tickets": n_(r.scorable_tickets), "caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi),
                             "change vs weekly A4": f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})" if pd.notna(r.change_tickets) else "", "hours caught": n_(r.hours_caught),
                             "alerts": n_(r.alerts), "per 1,000 alerts": n_(r.tickets_caught_per_1000_alerts, 1)})
            out.append(sec(f"Early warning per issue, {s}, {names[b]}", md_table(pd.DataFrame(rows))))
    for b in ("1", "5", "split"):
        x = w[(w["budget"].astype(str) == b) & (w["issue"] == "TOTAL")]
        rows = []
        for s in order:
            g = x[x["setup"] == s]
            if not len(g) or int(g.iloc[0].tickets_caught) == 0:
                continue
            r = g.iloc[0]
            rows.append({"setup": s, "tickets caught": n_(r.tickets_caught), "median days": n_(r.median_days_of_warning, 1), "mean days": n_(r.mean_days_of_warning, 2),
                         "same day": f"{n_(r['same day'])} ({r['same day share'] * 100:.0f}%)", "1-2 days": f"{n_(r['1-2 days'])} ({r['1-2 days share'] * 100:.0f}%)", "3-6 days": f"{n_(r['3-6 days'])} ({r['3-6 days share'] * 100:.0f}%)"})
        out.append(sec(f"Days of warning, totals, {names[b]}", md_table(pd.DataFrame(rows))))
    for b in ("1", "5"):
        for s in ["weekly direct A4", "F3 list", "F3 list (80%) + daily triggers (20%)"]:
            x = w[(w["budget"].astype(str) == b) & (w["setup"] == s)]
            rows = [{"issue": SHORT[r.issue], "caught": n_(r.tickets_caught), "median days": n_(r.median_days_of_warning, 1), "same day": n_(r["same day"]), "1-2 days": n_(r["1-2 days"]), "3-6 days": n_(r["3-6 days"])} for _, r in x.iterrows()]
            out.append(sec(f"Days of warning per issue, {s}, {names[b]}", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def trigger_tables() -> str:
    th = read("triggers_thresholds")
    out = []
    for mode in th["mode"].unique():
        for pct in sorted(th["budget_pct"].unique()):
            x = th[(th["mode"] == mode) & (th["budget_pct"] == pct)]
            rows = [{"family": r.label, "issue named": SHORT[r.issue_named], "training ROC-AUC of that issue": f"{r.training_auc_of_that_issue:.3f}", "threshold": f"{r.threshold:,.0f}",
                     "percentile of the threshold (training days)": f"{r.training_percentile_of_threshold * 100:.2f}", "allowance (alerts/week)": n_(r.allowance_alerts_per_week, 1), "training alerts/week": n_(r.training_alerts_per_week, 1)} for r in x.itertuples()]
            out.append(sec(f"Trigger thresholds chosen on the training weeks: {mode}, budget {pct:g}% (weekly budget {x['weekly_budget_training_mean'].iloc[0]:,.0f} alerts)", md_table(pd.DataFrame(rows))))
    bf = read("triggers_by_family")
    for (s, b), x in bf.groupby(["setup", "budget"], sort=False):
        rows = [{"family": r.family, "issue named": SHORT.get(r.issue_named, r.issue_named), "alerts raised": n_(r.alerts), "tickets caught": n_(r.tickets_caught), "hours caught": n_(r.hours_caught)} for r in x.itertuples()]
        out.append(sec(f"Triggers by family on the validation weeks: {s}, budget {b}%", md_table(pd.DataFrame(rows))))
    apw = read("alerts_per_week")
    p = apw.pivot_table(index=["setup", "budget", "source"], columns="week", values="alerts", aggfunc="sum").reset_index()
    p.columns = [str(c) if not isinstance(c, (int, np.integer)) else f"week {c}" for c in p.columns]
    out.append(sec("Alerts raised per validation week (W32-W36) by source", md_table(p.astype(object).where(p.notna(), ""))))
    return "\n".join(out)


def why_tables() -> str:
    y = read("why_match")
    out = []
    keep = y[y["ticket_issue"] != "ALL ALERTS (alert's own issue)"]
    for s, x in keep.groupby("setup", sort=False):
        rows = [{"ticket issue": SHORT.get(r.ticket_issue, r.ticket_issue), "caught tickets": n_(r.caught_tickets), "top-2 why matches": f"{n_(r.top2_why_matches)} ({r.top2_why_matches_share * 100:.0f}%)" if r.caught_tickets else "",
                 "top-1 why matches": f"{n_(r.top1_why_matches)} ({r.top1_why_matches_share * 100:.0f}%)" if r.caught_tickets else "", "top-2 matches any issue of the ticket": f"{r.top2_why_matches_any_issue_of_ticket_share * 100:.0f}%" if r.caught_tickets else "",
                 "chance (random pair of families)": f"{r.chance_share_random_pair * 100:.0f}%" if pd.notna(r.chance_share_random_pair) else ""} for r in x.itertuples()]
        out.append(sec(f"The \"why\" families against the ticket's issue: {s}", md_table(pd.DataFrame(rows))))
    al = y[y["ticket_issue"] == "ALL ALERTS (alert's own issue)"]
    rows = [{"setup": r.setup, "alerts": n_(r.caught_tickets), "top-2 why includes a family related to the alert's own issue": f"{r.top2_why_matches_share * 100:.1f}%"} for r in al.itertuples()]
    out.append(sec("The \"why\" families against the alert's own named issue (all alerts, caught or not)", md_table(pd.DataFrame(rows))))
    return "\n".join(out)


def build() -> str:
    parts = [f"# Tables of {S.CONTEST} (validation W32-W36)\n", "Company data only; counts, hours and shares. Intervals: 95%, 1,000 resamples of PCs.\n",
             detector_tables(), naming_tables(), paired_tables(), roc_tables(), frame_early_warning(), fleet_tables(), trigger_tables(), why_tables()]
    text = "\n".join(parts)
    (out_dir() / "tables.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    t = build()
    print(len(t))
