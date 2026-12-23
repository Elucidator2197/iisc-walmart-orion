"""reports/tiers_v1/tables.md: every table of tiers_v1 in markdown. Counts, hours, shares, hardware model names and plain-language reasons only."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.tiers_v1 import settings as S

SH = dict(zip(S.ISSUES, S.SHORT))
SH["TOTAL"] = "TOTAL"
ARCH = {"direct": "DIRECT (weekly A4)", "mixed": "MIXED (mixed_v2 F3 list, no triggers)"}


def rd(n: str) -> pd.DataFrame:
    return pd.read_csv(S.report_dir() / f"{n}.csv")


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if (not isinstance(r[c], str) and pd.isna(r[c])) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def n_(x, d=0):
    return "n/a" if pd.isna(x) else f"{x:,.{d}f}"


def ci(v, lo, hi, d=0):
    return f"{n_(v, d)} ({n_(lo, d)}-{n_(hi, d)})"


def sec(title: str, *parts: str) -> str:
    return f"### {title}\n\n" + "\n\n".join(p for p in parts if p) + "\n"


def tl(t) -> str:
    return f"{t:g}%"


def stat_row(r, label: str) -> dict:
    return {"setup": label, "alerts per week": n_(r.alerts_per_week), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "hours caught": ci(r.hours_caught, r.hours_caught_lo, r.hours_caught_hi),
            "tickets per 1,000 alerts": ci(r.tickets_per_1000_alerts, r.per_1000_lo, r.per_1000_hi, 1), "median days of warning": n_(r.median_days_of_warning, 1)}


def fixes_tables() -> str:
    f = pd.read_csv(S.report_dir() / "part1_fixes_per_issue.csv")
    out = []
    rows = []
    for iss in S.ISSUES:
        x = f[f["issue"] == iss]
        rec = {"issue": SH[iss], "tickets": n_(x["tickets"].iloc[0]), "fix known": f"{x['known_fix_share'].iloc[0] * 100:.0f}%"}
        for r in x.itertuples():
            rec[f"fix {r.rank}"] = f"{r.fix} {r.share_of_known * 100:.0f}%"
        rows.append(rec)
    out.append(sec("The 5 most common fixes per issue (step 19 fix label; tickets resolved before 7 Sep; share of the tickets with a known fix)", md(pd.DataFrame(rows))))
    g = pd.read_csv(S.report_dir() / "part1_largest_groups_per_issue.csv")
    rows = [{"issue": SH[r.issue], "group": r.rank, "word label": r.words, "training tickets": n_(r.training_tickets), "most common fix": r.most_common_fix} for r in g.itertuples()]
    out.append(sec("The 3 largest incident groups per issue (step 19; groups of 5 or more training tickets)", md(pd.DataFrame(rows))))
    return "\n".join(out)


def tier_tables() -> str:
    t = rd("part1_tiers")
    tot = rd("part1_total")
    ref = rd("part1_reference")
    pi = rd("part1_per_issue")
    rare = rd("part1_rare")
    out = []
    cfg = S.tiers_config()
    out.append(sec("The tier configuration (configs/alert_tiers.yaml)", "```\n" + open(S.tiers_config.__globals__["paths"].get_root().joinpath("configs", "alert_tiers.yaml")).read() + "```"))
    for arch, title in ARCH.items():
        rows = []
        for r in ref[ref["architecture"] == arch].itertuples():
            rows.append(stat_row(r, f"reference: {r.setup} (any issue, one list)"))
        x = t[(t["architecture"] == arch) & (t["tier"] == "T") & (t["auto_issues"] == "default") & (t["r_pct"] == t["r_pct"].min())]
        for r in x.itertuples():
            rows.append(stat_row(r, f"tier T: top {tl(r.t_pct)} of PCs"))
        out.append(sec(f"Tier T (technician), {title}: whole fleet, validation Saturdays 8 Aug - 5 Sep (1,127 tickets opened 9 Aug - 6 Sep; 95% interval from 1,000 resamples of PCs)", md(pd.DataFrame(rows))))
        for variant, vlab in (("default", "AUTO issues Disk space and Driver reinstall"), ("with Slow", "AUTO issues Disk space, Driver reinstall and Slow (sensitivity)")):
            rows = []
            for tt in sorted(t["t_pct"].unique()):
                x = t[(t["architecture"] == arch) & (t["tier"] == "A") & (t["auto_issues"] == variant) & (t["t_pct"] == tt) & (t["r_pct"] == t["r_pct"].min())]
                for r in x.itertuples():
                    rows.append(stat_row(r, f"tier A given T {tl(tt)}"))
            out.append(sec(f"Tier A (automatic), {title}: {vlab}: PCs in the top 5% whose named issue is an AUTO issue and that are not in tier T", md(pd.DataFrame(rows))))
        rows = []
        for variant in ("default", "with Slow"):
            for tt in sorted(t["t_pct"].unique()):
                for rr in sorted(t["r_pct"].unique()):
                    x = tot[(tot["architecture"] == arch) & (tot["auto_issues"] == variant) & (tot["t_pct"] == tt) & (tot["r_pct"] == rr)].iloc[0]
                    rec = stat_row(x, f"T {tl(tt)} + A + R {tl(rr)} per issue" + (" (Slow in AUTO)" if variant == "with Slow" else ""))
                    rec = {"setup": rec["setup"], "alerts per week: T / A / R / total": f"{n_(x.alerts_T_per_week)} / {n_(x.alerts_A_per_week)} / {n_(x.alerts_R_per_week)} / {n_(x.alerts_per_week)}", **{k: v for k, v in rec.items() if k not in ("setup", "alerts per week")}}
                    rows.append(rec)
        out.append(sec(f"Totals of T + A + R per week, {title} (a ticket is counted once if several tiers catch it)", md(pd.DataFrame(rows))))
        # per issue, tier T (default) and tier A, and the total
        for tier, lab in (("T", "tier T"), ("A", "tier A (AUTO = Disk space, Driver reinstall)"), ("T+A+R", "T + A + R")):
            rows = []
            for tt in sorted(t["t_pct"].unique()):
                x = pi[(pi["architecture"] == arch) & (pi["tier"] == tier) & (pi["auto_issues"] == "default") & (pi["t_pct"] == tt) & (pi["r_pct"] == pi["r_pct"].min())]
                for iss in ["TOTAL"] + S.ISSUES:
                    y = x[x["issue"] == iss]
                    if not len(y):
                        continue
                    r = y.iloc[0]
                    rows.append({"T budget": tl(tt), "issue": SH[iss], "tickets of the issue": n_(r.scorable_tickets), "alerts naming the issue (5 weeks)": n_(r.alerts), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi),
                                 "hours caught": n_(r.hours_caught), "share of tickets": f"{r.share_of_tickets * 100:.1f}%", "tickets per 1,000 alerts": n_(r.tickets_caught_per_1000_alerts, 1), "median days": n_(r.median_days_of_warning, 1)})
            out.append(sec(f"Per issue (the ticket's first issue), {lab}, {title}", md(pd.DataFrame(rows))))
        rows = []
        x = rare[(rare["architecture"] == arch) & (rare["auto_issues"] == "default")]
        for r in x.itertuples():
            rows.append({"watchlist": SH[r.watchlist_issue], "R budget": tl(r.r_pct), "T budget": tl(r.t_pct), "alerts per week": n_(r.alerts_per_week), "tickets of the issue": n_(r.issue_tickets), "caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi),
                         "share of the issue's tickets": f"{r.share_of_issue_tickets * 100:.1f}%", "hours caught": ci(r.hours_caught, r.hours_caught_lo, r.hours_caught_hi), "tickets per 1,000 alerts": ci(r.tickets_per_1000_alerts, r.per_1000_lo, r.per_1000_hi, 1),
                         "median days": n_(r.median_days_of_warning, 1)})
        out.append(sec(f"Tier R (rare, costly issues), {title}: a watchlist per issue, PCs not already in T or A", md(pd.DataFrame(rows))))
    return "\n".join(out)


def reasons_tables() -> str:
    ex = rd("part1_reasons_exist")
    mt = rd("part1_reasons_match")
    out = []
    rows = [{"tier": r.tier, "issue": SH.get(r.issue, "ALL"), "alerts": n_(r.alerts), "at least one reading reason pushes up": f"{r.with_a_reading_reason_pushing_up * 100:.0f}%", "3 reading reasons": f"{r.with_3_reading_reasons * 100:.0f}%",
             "mean number of reading reasons": f"{r.mean_number_of_reading_reasons:.2f}",
             "median share of the push that comes from reading inputs": f"{r.median_share_of_the_positive_push_from_reading_inputs * 100:.0f}%",
             "top reading push at least the top context push": f"{r.top_reading_push_at_least_the_top_context_push * 100:.0f}%"} for r in ex.itertuples()]
    out.append(sec("Readable reasons: how often a reading reason (an input of the 12 reading families) with a positive push exists (direct; tier T = the 0.5% list; tier R = the union of the watchlists)", md(pd.DataFrame(rows))))
    rows = [{"list": r.list, "issue": SH.get(r.issue, r.issue), "caught tickets": n_(r.caught_tickets), "reading reasons include a related family": f"{n_(r.reading_reasons_match)} ({r.share * 100:.0f}%)",
             "chance (same number of reasons drawn from 12 families)": f"{r.chance_for_the_same_number_of_reasons * 100:.0f}%", "same measure over all alerts of the tier and issue": f"{r.same_measure_over_all_alerts_of_the_tier_and_issue * 100:.0f}%",
             "caught tickets with at least one reading reason": f"{r.caught_with_at_least_one_reading_reason * 100:.0f}%"} for r in mt.itertuples()]
    out.append(sec("Readable reasons: match rate of the reading reasons alone (caught tickets whose reading reasons include a family related to the ticket's issue, mapping of step 18)", md(pd.DataFrame(rows))))
    e = rd("part1_reason_examples")
    out.append(sec("Readable reasons: six example alerts of tier T and tier R in plain words (no identifiers)", md(e)))
    return "\n".join(out)


def risk_tables() -> str:
    fl = rd("part2_fleet_totals").iloc[0]
    out = [sec("Fleet risk: the fleet (W22-W36 Saturdays, scorable PC-weeks)", f"{n_(fl.pcs)} PCs with a scorable PC-week, {n_(fl.pc_weeks)} PC-weeks, {n_(fl.tickets)} tickets of the 8 issues on them, "
             f"{fl.rate:.3f} tickets per 1,000 PC-weeks ({fl.rate_lo:.3f}-{fl.rate_hi:.3f}), {n_(fl.hours)} hours.")]

    def main_rows(df, n=None):
        rows = []
        for i, r in enumerate(df.itertuples(), 1):
            rows.append({"#": i, "group": r.group, "PCs": n_(r.scorable_pcs), "PC-weeks": n_(r.pc_weeks), "tickets": n_(r.tickets), "per 1,000 PC-weeks": ci(r.tickets_per_1000_pc_weeks, r.rate_lo, r.rate_hi, 2),
                         "vs fleet rate": f"{r.rate_vs_fleet:.2f}x ({r.rate_vs_fleet_lo:.2f}-{r.rate_vs_fleet_hi:.2f})", "hours": n_(r.hours), "mean hours per ticket": n_(r.mean_hours_per_ticket, 1),
                         "share of tickets": f"{r.share_of_tickets * 100:.2f}%", "share of PC-weeks": f"{r.share_of_pc_weeks * 100:.2f}%", "ticket share / PC-week share": f"{r.share_of_tickets_vs_share_of_pc_weeks:.2f}",
                         "flag (over 2x, interval above 1.5x)": "FLAG" if r.flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x else ""})
        return pd.DataFrame(rows)

    m = rd("part2_hardware_model")
    out.append(sec(f"Hardware models with at least 200 scorable PCs: {len(m)} models, {n_(m.scorable_pcs.sum())} PCs ({m.pc_weeks.sum() / fl.pc_weeks * 100:.0f}% of the PC-weeks)", ""))
    out.append(sec("The 20 hardware models with the highest ticket rate", md(main_rows(m.sort_values("tickets_per_1000_pc_weeks", ascending=False).head(20)))))
    top = m.sort_values("tickets_per_1000_pc_weeks", ascending=False).head(20)
    rows = []
    for r in top.itertuples():
        rec = {"model": r.group}
        for i in range(S.K):
            rec[SH[S.ISSUES[i]]] = ci(getattr(r, f"rate_issue{i}"), getattr(r, f"rate_issue{i}_lo"), getattr(r, f"rate_issue{i}_hi"), 2)
        rows.append(rec)
    out.append(sec("The same 20 models: tickets of each issue per 1,000 PC-weeks (a ticket with several issues counts under each)", md(pd.DataFrame(rows))))
    out.append(sec("The 20 hardware models with the most hours", md(main_rows(m.sort_values("hours", ascending=False).head(20)))))
    fm = m[m["flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x"]].sort_values("tickets_per_1000_pc_weeks", ascending=False)
    out.append(sec(f"Models flagged: rate more than twice the fleet rate with the lower end of the interval above 1.5 times it ({len(fm)} models)", md(main_rows(fm)) if len(fm) else "none"))
    c = rd("part2_chassis_type")
    out.append(sec("By chassis type (at least 200 scorable PCs), sorted by rate", md(main_rows(c.sort_values("tickets_per_1000_pc_weeks", ascending=False)))))
    out.append(sec("By chassis type: sorted by hours", md(main_rows(c.sort_values("hours", ascending=False)))))
    a = rd("part2_age_band")
    out.append(sec("By age band: days since the PC was first seen on the Saturday (the field reaches back 464 days only, so the bands 2-3 years and 3 years or more are empty)", md(main_rows(a))))
    b = rd("part2_BIOS_age_band")
    out.append(sec("By BIOS age band: days since the installed BIOS was released (a hardware age proxy; the BIOS of the last reading, so a PC whose BIOS was updated shows the age of the new one)", md(main_rows(b))))
    rows = []
    for tab, lab in ((c, "chassis type"), (a, "age band (first seen)"), (b, "age band (BIOS)")):
        for r in tab.itertuples():
            rec = {"kind": lab, "group": r.group}
            for i in range(S.K):
                rec[SH[S.ISSUES[i]]] = ci(getattr(r, f"rate_issue{i}"), getattr(r, f"rate_issue{i}_lo"), getattr(r, f"rate_issue{i}_hi"), 2)
            rows.append(rec)
    out.append(sec("Chassis types and age bands: tickets of each issue per 1,000 PC-weeks", md(pd.DataFrame(rows))))
    return "\n".join(out)


def run(log=S.log) -> str:
    from ew.tiers_v1 import reasons as RS
    import pandas as pd
    W = pd.read_parquet(S.root() / "reasons_tiers.parquet")
    summ = RS.summarize(W)
    summ["exist"].to_csv(S.report_dir() / "part1_reasons_exist.csv", index=False)
    summ["match"].to_csv(S.report_dir() / "part1_reasons_match.csv", index=False)
    Wm = summ["W"]
    ex = []
    for tier in ("T", "R"):
        x = Wm[(Wm["tier"] == tier) & (Wm["n_reading_reasons_with_positive_push"] >= 3) & (Wm["context_line"] != "")].sort_values("score", ascending=False)
        used = set()
        for r in x.itertuples():
            if r.issue in used:
                continue
            used.add(r.issue)
            ex.append({"tier": tier, "issue": S.ISSUES[r.issue], "score": f"{r.score:.4f}", "reading reasons": r.reading_line, "PC context": r.context_line, "alert Saturday": str(pd.Timestamp(r.day).date())})
            if len([e for e in ex if e["tier"] == tier]) == 3:
                break
    pd.DataFrame(ex).to_csv(S.report_dir() / "part1_reason_examples.csv", index=False)
    parts = ["# Tables of tiers_v1 (validation W32-W36; fleet risk W22-W36)\n", "Company data only; counts, hours, shares, hardware model names and plain-language reasons. Intervals: 95%, 1,000 resamples of PCs.\n",
             fixes_tables(), tier_tables(), reasons_tables(), risk_tables()]
    text = "\n".join(parts)
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    return text
