"""Markdown tables of direct_mix_v1 from reports/direct_mix_v1/*.csv -> reports/direct_mix_v1/tables.md. Counts only."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ew.direct.report import md_table, n_, signed
from ew.direct_mix import settings as S

ISS = ["TOTAL"] + S.ISSUES
BUD = {"1": "1% of the scorable PCs per week", "5": "5% of the scorable PCs per week"}


def ci(v, lo, hi):
    return f"{n_(v)} ({n_(lo)}-{n_(hi)})"


def chg(r, tag, h=False):
    k = "d_hours" if h else "d_tickets"
    v = r.get(f"vs_{tag}_{k}")
    if v is None or pd.isna(v):
        return ""
    return f"{signed(v)} ({signed(r[f'vs_{tag}_{k}_lo'])} to {signed(r[f'vs_{tag}_{k}_hi'])})"


def order(t: pd.DataFrame, b: str):
    ids = t[t["budget"].astype(str) == b]["setup_id"].drop_duplicates().tolist()
    pri = lambda s: (0 if s.startswith("s17|weekly") else 1 if s.startswith("s17|") else 2, s)
    return sorted(ids, key=pri)


def t1_totals(t: pd.DataFrame, b: str) -> str:
    x = t[(t["issue"] == "TOTAL") & (t["budget"].astype(str) == b)].set_index("setup_id")
    rows = []
    for sid in order(t, b):
        r = x.loc[sid]
        rows.append({"setup": r["setup"], "alerts": n_(r["alerts"]), "tickets caught": ci(r["tickets_caught"], r["tickets_caught_lo"], r["tickets_caught_hi"]), "share of tickets": f"{100 * r['share_of_tickets']:.1f}%",
                     "hours caught": ci(r["hours_caught"], r["hours_caught_lo"], r["hours_caught_hi"]), "caught per 1,000 alerts": f"{r['tickets_caught_per_1000_alerts']:.1f}",
                     "change in tickets vs weekly A4": chg(r, "weekly"), "change in hours vs weekly A4": chg(r, "weekly", True),
                     "change in tickets vs best daily": chg(r, "best_daily"), "change in hours vs best daily": chg(r, "best_daily", True)})
    return md_table(pd.DataFrame(rows))


def t1_issue(t: pd.DataFrame, b: str) -> str:
    out = []
    for sid in order(t, b):
        x = t[(t["setup_id"] == sid) & (t["budget"].astype(str) == b)].set_index("issue")
        rows = []
        for i in ISS:
            r = x.loc[i]
            rows.append({"issue": i, "tickets": n_(r["scorable_tickets"]), "caught": ci(r["tickets_caught"], r["tickets_caught_lo"], r["tickets_caught_hi"]), "vs weekly A4": chg(r, "weekly"), "vs best daily": chg(r, "best_daily"),
                         "hours caught": n_(r["hours_caught"]), "hours vs weekly A4": chg(r, "weekly", True), "alerts": n_(r["alerts"]),
                         "per 1,000 alerts": ("n/a" if pd.isna(r["tickets_caught_per_1000_alerts"]) else f"{r['tickets_caught_per_1000_alerts']:.1f}")})
        out.append(f"**{x.iloc[0]['setup']}**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def t2(t: pd.DataFrame, b: str, issues: bool) -> str:
    x = t[t["budget"].astype(str) == b]
    ids = order(x, b)
    if not issues:
        y = x[x["issue"] == "TOTAL"].set_index("setup_id")
        rows = [{"setup": y.loc[s, "setup"], "tickets caught": int(y.loc[s, "tickets_caught"]), "median days": f"{y.loc[s, 'median_days_of_warning']:.1f}", "mean days": f"{y.loc[s, 'mean_days_of_warning']:.2f}",
                 "same day": f"{int(y.loc[s, 'same day'])} ({100 * y.loc[s, 'same day share']:.0f}%)", "1-2 days": f"{int(y.loc[s, '1-2 days'])} ({100 * y.loc[s, '1-2 days share']:.0f}%)",
                 "3-6 days": f"{int(y.loc[s, '3-6 days'])} ({100 * y.loc[s, '3-6 days share']:.0f}%)", "7+ days": int(y.loc[s, '7+ days'])} for s in ids]
        return md_table(pd.DataFrame(rows))
    out = []
    for s in ids:
        y = x[x["setup_id"] == s].set_index("issue")
        rows = [{"issue": i, "caught": int(y.loc[i, "tickets_caught"]), "median days": ("n/a" if pd.isna(y.loc[i, "median_days_of_warning"]) else f"{y.loc[i, 'median_days_of_warning']:.1f}"),
                 "same day": int(y.loc[i, "same day"]), "1-2 days": int(y.loc[i, "1-2 days"]), "3-6 days": int(y.loc[i, "3-6 days"]), "7+ days": int(y.loc[i, "7+ days"])} for i in ISS]
        out.append(f"**{y.iloc[0]['setup']}**\n\n" + md_table(pd.DataFrame(rows)))
    return "\n\n".join(out)


def choices_md() -> str:
    d = S.report_dir()
    c = pd.read_csv(d / "choice_weeks_m1_cadence_and_shares.csv")
    c["budget"] = c["budget"].astype(str)
    rows = [{"budget": f"{r.budget}%", "issue": r.issue, "tickets": n_(r.tickets_in_universe), "caught by the weekly list": n_(r.weekly_caught), "caught by the daily list": n_(r.daily_caught),
             "cadence picked": r.cadence, "alerts of the weekly list": n_(r.weekly_list_alerts), "budget share": f"{100 * r.budget_share:.1f}%"} for r in c.itertuples()]
    a = pd.read_csv(d / "choice_weeks_all_setups.csv")
    a["budget"] = a["budget"].astype(str)
    rows2 = []
    for r in a.itertuples():
        rows2.append({"setup": r.setup, "budget": f"{r.budget}%", "alerts": n_(r.alerts), "tickets caught": n_(r.tickets_caught), "hours caught": n_(r.hours_caught), "chosen": r.chosen if isinstance(r.chosen, str) else ""})
    return "### M1: cadence and budget share per issue (choice weeks W28-W31, out of fold)\n\n" + md_table(pd.DataFrame(rows)) + "\n\n### All setups on the choice weeks (out of fold)\n\n" + md_table(pd.DataFrame(rows2))


def run() -> None:
    d = S.report_dir()
    t1 = pd.read_csv(d / "table1_tickets_caught.csv")
    t2_ = pd.read_csv(d / "table2_days_of_warning.csv")
    parts = ["# direct_mix_v1: tables (counts only)\n", "## Choices made on the training weeks W28-W31\n", choices_md()]
    for b in S.BUDGETS:
        parts += [f"\n## Table 1, totals, {BUD[b]} (validation W32-W36, 1,127 tickets)\n", t1_totals(t1, b)]
    for b in S.BUDGETS:
        parts += [f"\n## Table 1 per issue, {BUD[b]}\n", t1_issue(t1, b)]
    for b in S.BUDGETS:
        parts += [f"\n## Table 2, days of warning, totals, {BUD[b]}\n", t2(t2_, b, False)]
    for b in S.BUDGETS:
        parts += [f"\n## Table 2 per issue, {BUD[b]}\n", t2(t2_, b, True)]
    (d / "tables.md").write_text("\n".join(parts), encoding="utf-8")
    S.log(f"tables written to {d / 'tables.md'}")


if __name__ == "__main__":
    run()
