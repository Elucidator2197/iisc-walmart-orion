"""Writes docs/build_log/FINAL_V1_V2.md from the CSVs of the corrected run (reports/final_v1/v2_*). Run from the project root: PYTHONPATH=src .venv/bin/python docs/build_log/FINAL_V1_scripts/v2_report.py"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

R = Path("reports/final_v1")
PER = [("v2_validation", "Validation W32-W36 (reference)"), ("v2_test_primary", "PRIMARY TEST 12, 19, 26 Sep"), ("v2_test_overlap", "Overlap check 19 + 26 Sep"),
       ("v2_stale_03oct", "Stale-data check 3 Oct"), ("v2_stale_10oct", "Stale-data check 10 Oct")]
CUTS = [(p, t) for p, t in (("v2_cut5", "Validation, hygiene + battery cut 5 days"), ("v2_cut12", "Validation, hygiene + battery cut 12 days")) if (R / p / "naming.csv").exists()]
SH = {"v2_validation": "val", "v2_test_primary": "test (3 Sat)", "v2_test_overlap": "19+26 Sep", "v2_stale_03oct": "3 Oct", "v2_stale_10oct": "10 Oct", "v2_cut5": "val cut 5", "v2_cut12": "val cut 12"}


def md(df):
    df = df.copy()
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(x, float) and np.isnan(x)) else str(x) for x in r) + " |")
    return "\n".join(out)


def f0(x):
    return f"{x:,.0f}"


def main():
    L = ["# FINAL_V1 part 2 (corrected run): direct model and knowledge graph on test, read caps lifted\n"]
    L.append("Written 5 Nov 2026. Company data only; counts, hours and shares; PCs only. Supersedes the test tables of FINAL_V1.md (that run read nothing after 6 Sep; kept there, marked superseded). "
             "Declaration, audit and completeness: FINAL_V1_READ_CAPS.md. Validation re-score with the caps lifted equals the saved scores exactly (1,446,092 rows, max difference 0.0). Test scored once.\n")
    L.append("**Headline test = 12, 19 and 26 Sep (weeks 16-18).** 3 Oct and 10 Oct are a stale-data check (hygiene and battery tables end 27 Sep) and are in no headline number. Overlap check = 19 and 26 Sep. "
             "Definition RECONCILE_V1; hours = resolved minus opened, uncapped, tickets without a resolved time count with no hours; intervals 95%, 1,000 PC resamples (seed 7), paired for differences. Live W42-W43 not scored.\n")
    sp = Path("docs/build_log/FINAL_V1_scripts/v2_summary.md")
    if sp.exists():
        L.append(sp.read_text())
    # ---- Block 1 headline
    rows = []
    for p, t in PER + CUTS:
        n = pd.read_csv(R / p / "naming.csv")
        l = pd.read_csv(R / p / "lists.csv")
        d = n[(n.method == "direct") & (n.scope == "all")].iloc[0]
        r = {"set": t, "base tickets": int(d.tickets), "no resolved time": int(d.tickets_without_resolved_time), "right issue in top 3": f"{f0(d.top3_tickets)} ({d.top3_pct:.1f}%) [{f0(d.top3_lo)}, {f0(d.top3_hi)}]", "first": f"{d.first_pct:.1f}%"}
        for s in (0.1, 0.25, 1.0, 5.0):
            x = l[(l.method == "frozen list (direct model)") & (l.list_pct == s)].iloc[0]
            r[f"{s}% list"] = f"{f0(x.tickets_predicted)} ({x.pct_of_base_tickets:.1f}%) [{f0(x.lo)}, {f0(x.hi)}]"
        rows.append(r)
    L.append("## Block 1: headline (direct model)\n\n" + md(pd.DataFrame(rows)) + "\n")
    for p, t in PER + CUTS:
        l = pd.read_csv(R / p / "lists.csv")
        n = pd.read_csv(R / p / "naming.csv")
        L.append(f"### {t}\n")
        x = n[["method", "scope", "tickets", "hours", "tickets_without_resolved_time", "top3_tickets", "top3_lo", "top3_hi", "top3_pct", "top3_hours", "first_tickets", "first_pct", "first_hours"]].copy()
        for c in ("hours", "top3_hours", "first_hours"):
            x[c] = x[c].map(f0)
        for c in ("top3_pct", "first_pct"):
            x[c] = x[c].round(1)
        for c in ("top3_tickets", "top3_lo", "top3_hi", "first_tickets"):
            x[c] = x[c].map(f0)
        L.append("Naming (right issue in the PC's top 3 / first):\n\n" + md(x) + "\n")
        y = l[["list_pct", "method", "alerts_per_week", "tickets_predicted", "lo", "hi", "pct_of_base_tickets", "hours_predicted", "pct_of_base_hours", "median_days_of_warning", "tickets_predicted_without_resolved_time",
               "precision_alerts_with_predicted_ticket"]].copy()
        y["alerts_per_week"] = y["alerts_per_week"].round(0).astype(int)
        for c in ("tickets_predicted", "lo", "hi", "hours_predicted"):
            y[c] = y[c].map(lambda v: "" if pd.isna(v) else f0(v))
        y["pct_of_base_tickets"] = y["pct_of_base_tickets"].round(1)
        y["pct_of_base_hours"] = y["pct_of_base_hours"].round(1)
        y["precision_alerts_with_predicted_ticket"] = (100 * y["precision_alerts_with_predicted_ticket"]).round(2)
        L.append("Lists (alerts = list share of the PCs scored that Saturday):\n\n" + md(y.rename(columns={"precision_alerts_with_predicted_ticket": "alerts followed by a predicted ticket %"})) + "\n")
    # ---- by issue
    sets = PER + CUTS
    roc = pd.concat([pd.read_csv(R / p / "roc_ap.csv").assign(s=SH[p]) for p, _ in sets])
    L.append("## By issue: ROC-AUC (all PCs scored, issue not already open)\n\n" + md(roc.pivot(index="issue", columns="s", values="roc_auc")[[SH[p] for p, _ in sets]].round(3).reset_index()) + "\n")
    lp = pd.concat([pd.read_csv(R / p / "lists_per_issue.csv").assign(s=SH[p]) for p, _ in sets])
    for sh in (1.0, 5.0):
        x = lp[lp.list_pct == sh]
        b = x.pivot(index="issue", columns="s", values="base_tickets")[[SH[p] for p, _ in sets]]
        pr = x.pivot(index="issue", columns="s", values="pct_predicted")[[SH[p] for p, _ in sets]].round(1)
        t = pd.concat([b.add_prefix("n "), pr.add_prefix("% ")], axis=1).reset_index()
        L.append(f"## By issue: tickets under their first issue (n) and % predicted on the {sh}% list\n\n" + md(t) + "\n")
    npi = pd.concat([pd.read_csv(R / p / "naming_per_issue.csv").assign(s=SH[p]) for p, _ in sets])
    npi["pct"] = (100 * npi.direct_top3 / npi.tickets.clip(lower=1)).round(1)
    L.append("## By issue: right issue in the PC's top 3, % of tickets under that first issue\n\n" + md(npi.pivot(index="issue", columns="s", values="pct")[[SH[p] for p, _ in sets]].reset_index()) + "\n")
    # ---- Block 2
    P2 = [("v2_validation_nofam", "Validation (no family links, like the test)"), ("v2_validation", "Validation (stored family scores, as 21-L)")] + [(p, t) for p, t in PER[1:]]
    cnt = pd.concat([pd.read_csv(R / p / "kg_counts.csv").set_index("item")["tickets"].rename(SH.get(p, p)) for p, _ in P2 if p != "v2_validation"], axis=1)
    L.append("## Block 2: right fix type and right team in the top 3 (saved rankers, history-only graph, no family links on test)\n\nTicket counts:\n\n" + md(cnt.reset_index()) + "\n")
    rows = []
    for p, t in P2:
        g = pd.read_csv(R / p / "kg_given_issue.csv")
        g = g[g.measure == "hit_at_3"]
        for (tg, sub), x in g.groupby(["target", "subset"], sort=False):
            r = {"set": t, "target": tg, "tickets": int(x.tickets.iloc[0]), "subset": sub}
            for m in ("B1", "B2", "B3", "PRH", "LTRH"):
                y = x[x.method == m].iloc[0]
                r[m] = f"{100 * y.value:.1f} [{100 * y.lo:.1f}, {100 * y.hi:.1f}]"
            rows.append(r)
    L.append("Given the issue (the ticket's first issue), right label in the top 3, % [95%]. B1 popularity, B2 issue + hardware model, B3 the PC's own last label, PRH walk alone, LTRH ranker with graph:\n\n" + md(pd.DataFrame(rows)) + "\n")
    rows = []
    for p, t in P2:
        g = pd.read_csv(R / p / "kg_given_issue_paired.csv")
        g = g[(g.measure == "hit_at_3") & (g.a == "LTRH") & (g.b.isin(["B3", "B1"]))]
        for _, y in g.iterrows():
            rows.append({"set": t, "target": y.target, "subset": y.subset, "ranker minus": y.b, "points [95%]": f"{y.a_minus_b_points:+.1f} [{y.lo_points:+.1f}, {y.hi_points:+.1f}]"})
    L.append("Paired differences (ranker minus reference), points:\n\n" + md(pd.DataFrame(rows)) + "\n")
    rows = []
    for p, t in P2:
        e = pd.read_csv(R / p / "kg_end_to_end.csv")
        for _, y in e[e.method.isin(["B1", "B3", "LTRH"])].iterrows():
            rows.append({"set": t, "list %": y.list_pct, "target": y.target, "subset": y.subset, "base": int(y.base_tickets), "predicted": int(y.predicted_tickets), "method": y.method,
                         "right (issue and label) [95%]": f"{int(y.right_issue_and_label_in_top3)} ({y.pct_of_base:.1f}% of base) [{f0(y.lo)}, {f0(y.hi)}]", "hours": f0(y.hours), "right tickets without hours": int(y.right_tickets_without_hours)})
    L.append("End to end on the frozen direct list (the ticket counts only when the PC is on the list, a ticket issue is in the PC's top 3 issues and the ranker's top 3 for that (PC, issue, Saturday) holds the label):\n\n" + md(pd.DataFrame(rows)) + "\n")
    rows = []
    for p, t in P2:
        e = pd.read_csv(R / p / "kg_end_to_end_paired.csv")
        e = e[e.b == "B3"]
        for _, y in e.iterrows():
            rows.append({"set": t, "list %": y.list_pct, "target": y.target, "subset": y.subset, "ranker minus B3, tickets [95%]": f"{y.a_minus_b_tickets:+.0f} [{y.lo:+.0f}, {y.hi:+.0f}]"})
    L.append("End to end, paired difference ranker minus B3:\n\n" + md(pd.DataFrame(rows)) + "\n")
    Path("docs/build_log/FINAL_V1_V2.md").write_text("\n".join(L), encoding="utf-8")
    print("written", sum(len(x) for x in L), "characters")


main()
