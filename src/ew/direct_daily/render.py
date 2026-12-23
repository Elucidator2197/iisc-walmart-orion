"""Markdown tables of direct_daily_v1 from reports/direct_daily_v1/*.csv -> reports/direct_daily_v1/tables.md. Counts only."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ew.direct.report import md_table, n_, signed
from ew.direct_daily import settings as S

D = S.report_dir()
ISS = ["TOTAL"] + S.ISSUES
FOCUS = {"1": ["weekly|A4|w7|1", "daily|A4_base|w7|1", "daily|A4_rc|w7|1", "daily|A4_rc|soonest|1", "weekly|A3r|w7|1", "daily|A3r_rc|w7|1", "daily|A3r_rc|soonest|1"],
         "5": ["weekly|A4|w7|5", "daily|A4_base|w7|5", "daily|A4_rc|w7|5", "daily|A4_rc|soonest|5", "weekly|A3r|w7|5", "daily|A3r_rc|w7|5", "daily|A3r_rc|soonest|5"],
         "split": ["weekly|A4|w7|split", "daily|A4_base|w7|split", "daily|A4_rc|w7|split", "daily|A4_rc|soonest|split", "weekly|A3r|w7|split", "daily|A3r_rc|w7|split", "daily|A3r_rc|soonest|split"]}
BUD = {"1": "1% of the scorable PCs per week (fleet list)", "5": "5% of the scorable PCs per week (fleet list)", "split": "split budget (1% in total, shared by issue)"}


def label(s: str) -> str:
    c, src, sel, b = s.split("|")
    nm = {"w1": "1-day", "w3": "3-day", "w7": "7-day", "soonest": "soonest of 1/3/7"}[sel]
    return f"weekly {src}" if c == "weekly" else f"daily {src.replace('_rc', ' + recent-change').replace('_base', '')}, {nm}"


def ci(v, lo, hi):
    return f"{n_(v)} ({n_(lo)}-{n_(hi)})"


def t1_totals(t: pd.DataFrame, b: str) -> str:
    x = t[(t.issue == "TOTAL") & (t.budget.astype(str) == b)]
    rows = []
    for r in x.itertuples():
        rows.append({"setup": label(r.setup), "alerts": n_(r.alerts), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": f"{100 * r.share_of_tickets:.1f}%",
                     "weekly": n_(r.weekly_tickets_caught), "change": ("" if pd.isna(r.change_tickets) else f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})"),
                     "hours caught": n_(r.hours_caught), "weekly hours": n_(r.weekly_hours_caught), "hours change": ("" if pd.isna(r.change_hours) else f"{signed(r.change_hours)} ({signed(r.change_hours_lo)} to {signed(r.change_hours_hi)})"),
                     "caught per 1,000 alerts": f"{r.tickets_caught_per_1000_alerts:.1f}"})
    return md_table(pd.DataFrame(rows))


def t1_issue(t: pd.DataFrame, b: str) -> str:
    out = []
    for s in FOCUS[b]:
        x = t[t.setup == s].set_index("issue")
        rows = []
        for i in ISS:
            r = x.loc[i]
            rows.append({"issue": i, "tickets": n_(r.scorable_tickets), "caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "weekly": ("" if pd.isna(r.weekly_tickets_caught) else n_(r.weekly_tickets_caught)),
                         "change": ("" if pd.isna(r.change_tickets) else f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})"), "hours caught": n_(r.hours_caught),
                         "weekly hours": ("" if pd.isna(r.weekly_hours_caught) else n_(r.weekly_hours_caught)), "per 1,000 alerts": f"{r.tickets_caught_per_1000_alerts:.1f}"})
        out.append(f"**{label(s)}**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def t2(t: pd.DataFrame, b: str, issues: bool) -> str:
    out = []
    sel = FOCUS[b]
    if not issues:
        x = t[(t.issue == "TOTAL") & t.setup.isin(sel)].set_index("setup").loc[sel]
        rows = [{"setup": label(s), "tickets caught": int(r.tickets_caught), "median days": f"{r.median_days_of_warning:.1f}", "mean days": f"{r.mean_days_of_warning:.2f}", "same day": f"{int(r['same day'])} ({100 * r['same day share']:.0f}%)",
                 "1-2 days": f"{int(r['1-2 days'])} ({100 * r['1-2 days share']:.0f}%)", "3-6 days": f"{int(r['3-6 days'])} ({100 * r['3-6 days share']:.0f}%)", "7+ days": int(r["7+ days"])} for s, r in x.iterrows()]
        return md_table(pd.DataFrame(rows))
    for s in sel[:4]:
        x = t[t.setup == s].set_index("issue")
        rows = []
        for i in ISS:
            r = x.loc[i]
            rows.append({"issue": i, "caught": int(r.tickets_caught), "median days": ("n/a" if pd.isna(r.median_days_of_warning) else f"{r.median_days_of_warning:.1f}"), "same day": int(r["same day"]), "1-2 days": int(r["1-2 days"]), "3-6 days": int(r["3-6 days"]), "7+ days": int(r["7+ days"])})
        out.append(f"**{label(s)}**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def t3(t: pd.DataFrame, issue: str = "TOTAL") -> str:
    x = t[t.issue == issue]
    rows = [{"input set": r.input_set.replace("_rc", ""), "window": {"w1": "1-day", "w3": "3-day", "w7": "7-day", "soonest": "soonest"}[r.window_selector], "budget": {"1": "1%", "5": "5%", "split": "split"}[str(r.budget)],
             "with recent-change": n_(r.with_recent_change_tickets), "without": n_(r.without_tickets), "change": f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})",
             "hours change": f"{signed(r.change_hours)} ({signed(r.change_hours_lo)} to {signed(r.change_hours_hi)})"} for r in x.itertuples()]
    return md_table(pd.DataFrame(rows))


def t4(t: pd.DataFrame) -> str:
    x = t[(t.issue == "TOTAL") & (t.budget.astype(str).isin(["1", "5"]))]
    rows = [{"setup": label(r.setup), "budget": {"1": "1%", "5": "5%"}[str(r.budget)], "tickets": int(r.tickets_in_universe), "within 7 days": int(r.caught_within_7_days), "within 14 days": int(r.caught_within_14_days),
             "hours 7 days": n_(r.hours_within_7_days), "hours 14 days": n_(r.hours_within_14_days)} for r in x.itertuples()]
    return md_table(pd.DataFrame(rows))


def naming(nm: pd.DataFrame) -> str:
    rows = []
    for m in nm.method.unique():
        r = nm[(nm.method == m) & (nm.issue == "TOTAL")].iloc[0]
        rows.append({"method": m, "top-3 tickets": n_(r.top3), "top-1 tickets": n_(r.top1), "top-3 hours": n_(r.top3_hours), "top-1 hours": n_(r.top1_hours)})
    a = md_table(pd.DataFrame(rows))
    sel = [m for m in nm.method.unique() if m.startswith("weekly A4") or "A4_rc, 7-day" in m or "A4_base, 7-day" in m or m.startswith("weekly A3r") or "A3r_rc, 7-day" in m or "A3r_base, 7-day" in m]
    out = []
    for col, title in (("top3", "top-3 tickets"), ("top1", "top-1 tickets"), ("top3_hours", "top-3 hours"), ("top1_hours", "top-1 hours")):
        p = nm[nm.method.isin(sel)].pivot_table(index="issue", columns="method", values=col, aggfunc="first").loc[ISS[0:1] + S.ISSUES if False else [i for i in ["TOTAL"] + S.ISSUES]][sel]
        p = p.map(lambda v: n_(v))
        p.insert(0, "issue", p.index)
        out.append(f"{title} per issue\n\n" + md_table(p.reset_index(drop=True)))
    return a + "\n\n" + "\n\n".join(out)


def run() -> str:
    t1 = pd.read_csv(D / "table1_tickets_caught.csv")
    t2_ = pd.read_csv(D / "table2_days_of_warning.csv")
    t3_ = pd.read_csv(D / "table3_recent_change_inputs.csv")
    t4_ = pd.read_csv(D / "table4_14_day_view.csv")
    nm = pd.read_csv(D / "naming_top3_top1.csv")
    parts = ["# direct_daily_v1 tables (validation 3 Aug - 6 Sep 2026; counts only)\n"]
    for b in ("1", "5", "split"):
        parts += [f"## Table 1, totals, {BUD[b]}\n", t1_totals(t1, b)]
    for b in ("1", "5", "split"):
        parts += [f"## Table 1 per issue, {BUD[b]}\n", t1_issue(t1, b)]
    for b in ("1", "5", "split"):
        parts += [f"## Table 2, days of warning, totals, {BUD[b]}\n", t2(t2_, b, False)]
    for b in ("1", "5"):
        parts += [f"## Table 2 per issue, {BUD[b]}\n", t2(t2_, b, True)]
    parts += ["## Table 3, recent-change inputs: daily with them against daily without them (total)\n", t3(t3_)]
    parts += ["## Table 4, 14-day view (tickets opened 22 Aug - 6 Sep; alerts of 3 Aug - 6 Sep)\n", t4(t4_)]
    parts += ["## Naming the issue, Saturday-aligned (the 1,359 scorable tickets of step 16)\n", naming(nm)]
    md = "\n\n".join(parts) + "\n"
    (D / "tables.md").write_text(md, encoding="utf-8")
    return md


if __name__ == "__main__":
    run()
    print("written")
