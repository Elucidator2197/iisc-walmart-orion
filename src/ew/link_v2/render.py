"""reports/link_v2/tables.md: every table of link_v2 in markdown. Counts, hours and shares only; no caller, user, PC or ticket identifier."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.link_v2 import settings as S

BLOCKS = ["before", "train", "validation", "W05-W36"]
BN = {"before": "W05-W21 (before the blocks)", "train": "train W22-W31", "validation": "validation W32-W36", "W05-W36": "all W05-W36"}


def rd(n: str) -> pd.DataFrame:
    return pd.read_csv(S.report_dir() / f"{n}.csv")


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if (not isinstance(r[c], str) and pd.isna(r[c])) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def pc(x, d=1):
    return "" if pd.isna(x) else f"{x * 100:.{d}f}%"


def n_(x, d=0):
    return "" if pd.isna(x) else f"{x:,.{d}f}"


def acc_table(df: pd.DataFrame, keys) -> str:
    o = pd.DataFrame({**{k: df[k] for k in keys}, "rule": df["rule"], "check tickets": df["check_tickets"].map(n_), "no PC for the caller": df["no PC for the caller"].map(n_),
                      "dropped (caller used 2+ PCs that day)": df["dropped, caller used 2+ PCs that day"].map(n_), "rule gives a PC": df["linked"].map(n_), "same PC as the name/serial link": df["same PC"].map(n_),
                      "accuracy (95%)": [f"{a * 100:.1f}% ({lo * 100:.1f} to {hi * 100:.1f})" if a == a else "" for a, lo, hi in zip(df["accuracy"], df["accuracy_lo"], df["accuracy_hi"])],
                      "recall of all check tickets": df["recall_of_all_check_tickets"].map(pc)})
    return md(o)


def section_accuracy() -> str:
    out = []
    d = rd("decision")
    d2 = pd.DataFrame({"rule": d["rule"], "accuracy on the check set": [f"{a * 100:.1f}% ({lo * 100:.1f} to {hi * 100:.1f})" for a, lo, hi in zip(d["accuracy_on_the_check_set"], d["ci_lo"], d["ci_hi"])], "bar": d["bar"].map(lambda x: f"{x * 100:.0f}%"),
                       "meets the bar": d["meets_the_bar"], "decision": d["decision"]})
    out += ["#### Decision (accuracy = the rule's PC is the PC of the name / serial link, among the check tickets for which the rule gives a PC)\n", md(d2)]
    out += ["\n#### Accuracy, overall (the two caller rules of the brief, then three variants that are not in the brief)\n", acc_table(rd("accuracy_overall"), ["set"])]
    out += ["\n#### By the rule that linked the ticket originally\n", acc_table(rd("accuracy_by_link_rule"), ["existing link rule"])]
    out += ["\n#### By block\n", acc_table(rd("accuracy_by_block"), ["block"])]
    out += ["\n#### By caller form (does the caller value contain a space: a name instead of a login)\n", acc_table(rd("accuracy_by_caller_form"), ["caller value has a space"])]
    out += ["\n#### Without the short-name links (a rule with 0.1% agreement in step 10c)\n", acc_table(rd("accuracy_without_short_name_link"), ["set"])]
    out += ["\n#### By issue (a ticket counts under each issue it fits)\n", acc_table(rd("accuracy_by_issue"), ["issue (a ticket counts under each issue it fits)"])]
    out += ["\n#### By issue and block\n", acc_table(rd("accuracy_by_issue_and_block"), ["block", "issue"])]
    out += ["\n#### By month of the ticket\n", acc_table(rd("accuracy_by_month"), ["month"])]
    return "\n".join(out)


def section_extra() -> str:
    s = rd("extra_tickets_summary")
    out = []
    base = s[s["rule"].str.startswith("existing")]
    rows = []
    for b in BLOCKS:
        x = base[base["block"] == b].iloc[0]
        rows.append({"block": BN[b], "P tickets": n_(x["tickets"]), "device tickets": n_(x["device tickets (8 + 7 left-out)"]), "8-issue tickets": n_(x["8-issue tickets"]), "8-issue tickets without a resolved time": n_(x["8-issue tickets without a resolved time"]),
                     "8-issue hours": n_(x["8-issue hours"]), "all hours": n_(x["all hours"])})
    out += ["#### Existing population P (name, serial, name in the text), tickets opened up to the end of W36\n", md(pd.DataFrame(rows))]
    for rule in ("last", "primary", "either"):
        rows = []
        for b in BLOCKS:
            lk = s[(s["rule"] == f"{rule}: extra tickets linked") & (s["block"] == b)].iloc[0]
            ep = s[(s["rule"] == f"{rule}: extra P tickets (the PC has a reading before the ticket)") & (s["block"] == b)].iloc[0]
            sh = s[(s["rule"] == f"{rule}: extra P tickets as a share of the existing P") & (s["block"] == b)].iloc[0]
            rows.append({"block": BN[b], "extra tickets linked": n_(lk["tickets"]), "extra P tickets": n_(ep["tickets"]), "extra device tickets": n_(ep["device tickets (8 + 7 left-out)"]), "extra 8-issue tickets": n_(ep["8-issue tickets"]),
                         "8-issue without a resolved time": n_(ep["8-issue tickets without a resolved time"]), "extra 8-issue hours": n_(ep["8-issue hours"]), "extra hours, all P tickets": n_(ep["all hours"]),
                         "extra P as a multiple of the existing (all / device / 8-issue / hours)": " / ".join(f"{sh[c]:.2f}" for c in ("tickets", "device tickets (8 + 7 left-out)", "8-issue tickets", "8-issue hours"))})
        title = {"last": "last logged-in user's PC", "primary": "primary user's PC", "either": "last user's PC, else the primary user's PC"}[rule]
        out += [f"\n#### Extra tickets if the rule '{title}' is added (tickets that no current rule ties to a PC)\n", md(pd.DataFrame(rows))]
    e = rd("extra_8_issue_tickets_per_issue_and_block")
    for rule in ("last", "primary", "either"):
        x = e[e["rule"] == rule]
        rows = []
        for iss in list(x["issue"].unique()):
            r = {"issue": iss}
            for b in BLOCKS:
                y = x[(x["issue"] == iss) & (x["block"] == b)].iloc[0]
                r[f"{BN[b]}: existing / extra tickets (no resolved time) / extra hours"] = f"{n_(y['existing P tickets'])} / {n_(y['extra P tickets'])} ({n_(y['extra without a resolved time'])}) / {n_(y['extra hours'])}"
            rows.append(r)
        title = {"last": "last logged-in user's PC", "primary": "primary user's PC", "either": "last user's PC, else the primary user's PC"}[rule]
        out += [f"\n#### 8-issue extra P tickets per issue and block, rule '{title}' (a ticket counts under each issue it fits; the last row counts each ticket once)\n", md(pd.DataFrame(rows))]
    return "\n".join(out)


def section_failures() -> str:
    out = []
    w = rd("hf_hard_failure_weekly_rate")
    w2 = pd.DataFrame({"block": w["block"], "week": w["week"], "Saturday": w["saturday"], "frame rows": w["frame_rows"].map(n_), "rows with a failure": w["rows_with_a_failure"].map(n_), "weekly rate (fleet weighted)": w["weekly_rate_fleet_weighted"].map(lambda x: pc(x, 2)),
                       "event 41": w["event_41_rate"].map(lambda x: pc(x, 2)), "Orion system crash": w["orion_system_crash_rate"].map(lambda x: pc(x, 2)), "rows with a reading in the window": w["rows_with_a_reading_in_the_window"].map(pc)})
    out += ["#### Weekly rate of the hard-failure label (PC has event 41 or an Orion system-crash event in S .. S+6; frame weights restore the fleet)\n", md(w2)]
    s = rd("hf_hard_failure_rate_summary")
    s2 = pd.DataFrame({"block": s["block"], "frame rows": s["frame_rows"].map(n_), "positive rows": s["positive_rows"].map(n_), "rate, fleet weighted": s["rate_fleet_weighted"].map(lambda x: pc(x, 2)), "rate, unweighted": s["rate_unweighted"].map(lambda x: pc(x, 2)),
                       "event 41 (alone or both)": s["event_41_only_or_both"].map(lambda x: pc(x, 2)), "Orion crash (alone or both)": s["orion_crash_only_or_both"].map(lambda x: pc(x, 2)), "both": s["both"].map(lambda x: pc(x, 2))})
    out += ["\n#### Summary\n", md(s2), "\n" + md(rd("hf_hard_failure_rows_left_out"))]
    g = rd("hf_hard_failure_vs_8_issue_tickets_same_week")
    g2 = pd.DataFrame({"block": g["block"], "failure PC-weeks": g["hard-failure PC-weeks (fleet weighted)"].map(n_), "PC-weeks with an 8-issue ticket": g["PC-weeks with an 8-issue ticket (fleet weighted)"].map(n_),
                       "failure PC-weeks with a ticket the same week": g["hard-failure PC-weeks with an 8-issue ticket the same week"].map(n_), "share of failure PC-weeks with a ticket": g["share of hard-failure PC-weeks with a ticket"].map(lambda x: pc(x, 2)),
                       "share of other PC-weeks with a ticket": g["share of PC-weeks without a failure that have a ticket"].map(lambda x: pc(x, 2)), "share of ticket PC-weeks with a failure": g["share of ticket PC-weeks that have a hard failure"].map(pc),
                       "lift": g["lift: ticket rate with a failure over without"].map(lambda x: f"{x:.2f}")})
    out += ["\n#### How much of it reaches the 8-issue tickets (same PC, same week S .. S+7)\n", md(g2)]
    r = rd("hf_roc_ap")
    r2 = pd.DataFrame({"validation rows W32-W35": r["rows"].map(n_), "positive rows": r["positive_rows"].map(n_), "base rate": r["base_rate_fleet_weighted"].map(lambda x: pc(x, 2)),
                       "ROC-AUC (95%)": [f"{a:.3f} ({lo:.3f} to {hi:.3f})" for a, lo, hi in zip(r["roc_auc"], r["roc_auc_lo"], r["roc_auc_hi"])],
                       "average precision (95%)": [f"{a:.3f} ({lo:.3f} to {hi:.3f})" for a, lo, hi in zip(r["average_precision"], r["ap_lo"], r["ap_hi"])], "AP over the base rate": r["lift_of_ap_over_base_rate"].map(lambda x: f"{x:.2f}")})
    out += ["\n#### Direct A4 on the hard-failure label: ROC-AUC and average precision\n", md(r2)]
    f = rd("hf_flag")
    f2 = pd.DataFrame({"flag": f["flag_share_pct"].map(lambda x: f"{x:g}%"), "eligible PC-weeks": f["eligible_pc_weeks"].map(n_), "PCs flagged": f["pcs_flagged"].map(n_),
                       "failures caught (95%)": [f"{a:,.0f} ({lo:,.0f} to {hi:,.0f})" for a, lo, hi in zip(f["failures_caught"], f["failures_caught_lo"], f["failures_caught_hi"])],
                       "all failure PC-weeks": f["all_failure_pc_weeks"].map(n_), "share of failures caught": f["share_of_failures_caught"].map(pc), "precision among flagged": f["precision_among_flagged"].map(pc), "base rate": f["base_rate"].map(pc),
                       "random flags would catch": f["random_would_catch"].map(n_), "lift over random (95%)": [f"{a:.2f} ({lo:.2f} to {hi:.2f})" for a, lo, hi in zip(f["lift_over_random"], f["lift_lo"], f["lift_hi"])]})
    out += ["\n#### PCs flagged at 1% and 5% of the eligible PCs each Saturday (W32-W35, fleet-weighted)\n", md(f2)]
    t = rd("hf_tickets_after_a_hard_failure")
    t2 = pd.DataFrame({"issue": t.iloc[:, 0], "validation tickets opened by 6 Sep": t["validation tickets by 6 Sep"].map(n_), "after a hard failure within 14 days": t["after a hard failure within 14 days"].map(n_),
                       "share (95%)": [f"{a * 100:.1f}% ({lo * 100:.1f} to {hi * 100:.1f})" for a, lo, hi in zip(t["share"], t["share_lo"], t["share_hi"])], "event 41": t["event_41"].map(n_), "Orion crash": t["orion_system_crash"].map(n_),
                       "fleet rate of a 14-day window": t["fleet_rate_of_a_14_day_window"].map(pc), "lift": t["lift_over_fleet_rate"].map(lambda x: f"{x:.2f}"), "hours of the tickets after a failure": t["hours_of_tickets_after_a_failure"].map(n_),
                       "hours of all these tickets": t["hours_of_all_these_tickets"].map(n_), "tickets with no event reading in the 14 days": t["tickets_with_no_event_reading_in_the_14_days"].map(n_)})
    out += ["\n#### 8-issue validation tickets that follow a hard failure on the same PC within the 14 days before the ticket\n", md(t2)]
    nm = rd("hf_stack_naming")
    nm = nm[nm["scope"] == "all tickets"]
    rows = []
    for meth in nm["method"].unique():
        x = nm[nm["method"] == meth]
        r = {"method": meth}
        for g in ("scorable", "top3", "top1"):
            y = x[(x["group"] == g) & (x["issue"] == "TOTAL")].iloc[0]
            r[f"{g} tickets"] = f"{y['tickets']:,.0f} ({y['tickets_lo']:,.0f} to {y['tickets_hi']:,.0f})"
            r[f"{g} hours"] = f"{y['hours']:,.0f} ({y['hours_lo']:,.0f} to {y['hours_hi']:,.0f})"
        rows.append(r)
    out += ["\n#### Does the hard-failure score help the 8 issues? Naming, direct A4 against A4 + the score\n", md(pd.DataFrame(rows))]
    p = rd("hf_stack_naming_paired")
    p = p[p["scope"] == "all tickets"]
    rows = []
    for iss in ["TOTAL"] + list(S.ISSUES):
        r = {"issue": iss}
        for g in ("top3", "top1"):
            for m in ("tickets", "hours"):
                y = p[(p["issue"] == iss) & (p["group"] == g) & (p["measure"] == m)].iloc[0]
                star = " *" if (y["lo"] > 0 or y["hi"] < 0) else ""
                r[f"{g} {m}"] = f"{y['a_minus_b']:+,.0f} ({y['lo']:+,.0f} to {y['hi']:+,.0f}){star}"
        rows.append(r)
    out += ["\n#### Paired differences (A4 + score minus A4; * = interval excludes 0)\n", md(pd.DataFrame(rows))]
    e = rd("hf_stack_early_warning")
    rows = [{"method": r["method"], "flag %": f"{r['flag_share_pct']:g}", "tickets caught (95%)": f"{r['tickets_caught']:,.0f} ({r['tickets_caught_lo']:,.0f} to {r['tickets_caught_hi']:,.0f})",
             "hours caught (95%)": f"{r['hours_caught']:,.0f} ({r['hours_caught_lo']:,.0f} to {r['hours_caught_hi']:,.0f})", "median days of warning": f"{r['median_warning_days']:.2f}"} for _, r in e.iterrows()]
    out += ["\n#### Early warning: the fleet list at 1% and 5%\n", md(pd.DataFrame(rows))]
    ep = rd("hf_stack_early_warning_paired")
    rows = [{"flag %": f"{r['flag_share_pct']:g}", "measure": r["measure"], "A4 + score minus A4": f"{r['difference']:+,.0f} ({r['lo']:+,.0f} to {r['hi']:+,.0f})" + (" *" if (r["lo"] > 0 or r["hi"] < 0) else "")} for _, r in ep.iterrows()]
    out += ["\n" + md(pd.DataFrame(rows))]
    ra = rd("hf_stack_roc_ap_paired")
    rows = [{"issue": r["issue"], "ROC-AUC, direct A4": f"{r['roc_auc_direct_A4']:.4f}", "ROC-AUC, with the score": f"{r['roc_auc_with_score']:.4f}", "difference (95%)": f"{r['roc_auc_diff']:+.4f} ({r['roc_lo']:+.4f} to {r['roc_hi']:+.4f})" + (" *" if (r["roc_lo"] > 0 or r["roc_hi"] < 0) else ""),
             "AP difference (95%)": f"{r['ap_diff']:+.4f} ({r['ap_lo']:+.4f} to {r['ap_hi']:+.4f})" + (" *" if (r["ap_lo"] > 0 or r["ap_hi"] < 0) else "")} for _, r in ra.iterrows()]
    out += ["\n#### ROC-AUC and average precision per issue, paired\n", md(pd.DataFrame(rows))]
    return "\n".join(out)


def run() -> None:
    parts = [("Accuracy of the caller rules and the decision", section_accuracy()), ("Extra tickets and hours", section_extra()), ("Second target: hard failures", section_failures())]
    text = "# link_v2 tables (tickets W05-W36; blocks train W22-W31, validation W32-W36)\n\nCounts, hours and shares only. Hours = resolved minus opened, summed, no cap; tickets with no resolved time count with no hours. Intervals: 95%, 1,000 resamples of PCs.\n\n"
    text += "\n\n".join(f"## {h}\n\n{b}" for h, b in parts) + "\n"
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    S.log(f"tables.md written ({len(text):,} characters)")
