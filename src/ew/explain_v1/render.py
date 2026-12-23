"""reports/explain_v1/tables.md: every table of explain_v1 in markdown (Part 1 from part1_*.csv; Part 2 from why_direct.parquet). Counts, hours, shares and plain-language reasons only."""

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd

from ew.direct_daily import measures as MSR
from ew.explain_v1 import analysis as AN
from ew.explain_v1 import settings as S
from ew.explain_v1 import why as WY

SH = dict(zip(S.ISSUES, S.SHORT))
SH["TOTAL"] = "TOTAL"
ARCH = {"direct": "DIRECT (XGBoost A4)", "mixed": "MIXED (mixed_v2 F3 list, no triggers)"}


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


def sg(v, lo, hi, d=0):
    return "n/a" if pd.isna(v) else f"{v:+,.{d}f} ({lo:+,.{d}f} to {hi:+,.{d}f})"


def sec(title: str, *parts: str) -> str:
    return f"### {title}\n\n" + "\n\n".join(p for p in parts if p) + "\n"


def lift(v, lo, hi):
    if pd.isna(v):
        return "rule names none"
    up = "no upper bound" if (pd.isna(hi) or not np.isfinite(hi)) else f"{hi:.2f}"
    lw = "0.00" if (pd.isna(lo) or not np.isfinite(lo)) else f"{lo:.2f}"
    return f"{v:.2f} ({lw}-{up})"


def part1_tables() -> str:
    nm = rd("part1_naming_vs_rules")
    out = []
    for arch, title in ARCH.items():
        for top in (3, 1):
            x = nm[(nm["architecture"] == arch) & (nm["named_in_top"] == top)]
            rows = []
            for iss in ["TOTAL"] + S.ISSUES:
                r = x[x["issue"] == iss].iloc[0]
                rows.append({"issue": SH[iss], "scorable tickets": n_(r.scorable_tickets), "mean hours per ticket (without the 15 bulk-closed)": f"{n_(r.mean_hours_per_ticket)} ({n_(r.mean_hours_per_ticket_without_bulk_closed)})",
                             "model: named": ci(r.model_tickets, r.model_tickets_lo, r.model_tickets_hi), "share": f"{r.model_share * 100:.1f}%",
                             "rule a (training top 3)": f"{n_(r.rule_a_tickets)} ({r.rule_a_share * 100:.1f}%)", "rule b (own last 3)": f"{n_(r.rule_b_tickets)} ({r.rule_b_share * 100:.1f}%)",
                             "rule c (random 3 of 8, expected)": f"{n_(r.rule_c_tickets, 1)} ({r.rule_c_share * 100:.1f}%)",
                             "lift over a": lift(r.lift_over_rule_a, r.lift_over_rule_a_lo, r.lift_over_rule_a_hi), "lift over b": lift(r.lift_over_rule_b, r.lift_over_rule_b_lo, r.lift_over_rule_b_hi),
                             "lift over c": lift(r.lift_over_rule_c, r.lift_over_rule_c_lo, r.lift_over_rule_c_hi)})
            out.append(sec(f"Naming per issue, top {top}: {title} (validation W32-W36; lift = model / rule, 95% interval from 1,000 paired resamples of PCs)", md(pd.DataFrame(rows))))
            rows = []
            for iss in ["TOTAL"] + S.ISSUES:
                r = x[x["issue"] == iss].iloc[0]
                rows.append({"issue": SH[iss], "model minus rule a (tickets)": sg(r.minus_rule_a_tickets, r.minus_rule_a_lo, r.minus_rule_a_hi), "model minus rule b": sg(r.minus_rule_b_tickets, r.minus_rule_b_lo, r.minus_rule_b_hi),
                             "model minus rule c (expected)": sg(r.minus_rule_c_tickets, r.minus_rule_c_lo, r.minus_rule_c_hi, 1), "model minus the best of the three": sg(r.minus_best_rule_tickets, r.minus_best_rule_lo, r.minus_best_rule_hi, 1),
                             "rule c, the one random draw of earlier steps": n_(r.rule_c_realised_draw_tickets)})
            out.append(sec(f"Naming per issue, top {top}: tickets named by the model minus tickets named by each rule, {title}", md(pd.DataFrame(rows))))
    wl = rd("part1_watchlists_per_issue")
    for arch, title in ARCH.items():
        rows = []
        for iss in S.ISSUES:
            for pct in (0.5, 1.0):
                r = wl[(wl["architecture"] == arch) & (wl["issue"] == iss) & (wl["watchlist_pct"] == pct)].iloc[0]
                rows.append({"issue": SH[iss], "watchlist": f"{pct:g}% of PCs", "tickets": n_(r.tickets), "caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of the issue's tickets": f"{r.share_of_tickets * 100:.1f}%",
                             "random PCs would catch": n_(r.expected_if_random_pcs, 1), "lift over random PCs": lift(r.lift_over_random_pcs, r.lift_lo, r.lift_hi), "tickets caught per 1,000 alerts": ci(r.tickets_per_1000_alerts, r.per_1000_lo, r.per_1000_hi, 1),
                             "hours caught": ci(r.hours_caught, r.hours_caught_lo, r.hours_caught_hi), "share of hours": f"{r.share_of_hours * 100:.1f}%", "note": "under 30 tickets" if r.under_30_tickets else ""})
        out.append(sec(f"Early warning per issue: a watchlist per issue, {title} (frame sample, weights restore the fleet; PCs with the issue open left out; alerts = the PCs on the list over the five Saturdays)", md(pd.DataFrame(rows))))
    rc = rd("part1_roc_auc_average_precision")
    rows = []
    for iss in S.ISSUES:
        rec = {"issue": SH[iss]}
        for arch in ARCH:
            r = rc[(rc["architecture"] == arch) & (rc["issue"] == iss)].iloc[0]
            rec[f"{arch}: ROC-AUC"] = f"{r.roc_auc:.3f} ({r.roc_auc_lo:.3f}-{r.roc_auc_hi:.3f})"
            rec[f"{arch}: average precision"] = f"{r.average_precision:.4f} ({r.ap_lo:.4f}-{r.ap_hi:.4f})"
        rec["validation positive rows"] = n_(r.positive_rows)
        rows.append(rec)
    out.append(sec("ROC-AUC and average precision per issue (raw scores, validation rows of the frame sample; average precision depends on that sampling: compare methods within an issue)", md(pd.DataFrame(rows))))
    sm = rd("part1_summary_by_hours_per_ticket")
    for arch, title in ARCH.items():
        x = sm[sm["architecture"] == arch].sort_values("mean_hours_per_ticket", ascending=False)
        rows = [{"issue": SH[r.issue], "scorable tickets": n_(r.scorable_tickets), "mean hours per ticket (without bulk-closed)": f"{n_(r.mean_hours_per_ticket)} ({n_(r.mean_hours_per_ticket_without_bulk_closed)})",
                 "model top 3": f"{r.model_top3_share * 100:.1f}%", "best rule top 3": f"{r.best_rule_top3_share * 100:.1f}%", "top 3: model minus best rule (tickets)": sg(r.top3_minus_best_rule, r.top3_minus_best_rule_lo, r.top3_minus_best_rule_hi, 1),
                 "top 3 verdict": r.top3_verdict, "model top 1": f"{r.model_top1_share * 100:.1f}%", "top 1: model minus best rule": sg(r.top1_minus_best_rule, r.top1_minus_best_rule_lo, r.top1_minus_best_rule_hi, 1),
                 "top 1 verdict": r.top1_verdict, "ROC-AUC": f"{r.roc_auc:.3f}", "1% watchlist lift": lift(r.watchlist_1pct_lift, r.watchlist_1pct_lift_lo, r.watchlist_1pct_lift_hi),
                 "1% watchlist share of tickets": f"{r.watchlist_1pct_share_of_tickets * 100:.1f}%"} for r in x.itertuples()]
        out.append(sec(f"Summary sorted by mean hours per ticket, {title}: 'adds' = the model names more tickets than the best of the three rules (interval above zero), 'nothing' = interval contains zero, 'worse' = below", md(pd.DataFrame(rows))))
    return "\n".join(out)


def part2_tables(W, lists, U, w) -> str:
    gn = WY.group_names()
    labels = {g: WY.families()[g]["label"] for g in WY.families()}
    labels.update({"PROFILE": "PROFILE (type of PC, hardware, software versions)", "PRESENCE": "PRESENCE (which common apps and drivers are installed)", "HISTORY": "HISTORY (the PC's own earlier tickets)"})
    gs = AN.group_shares(W)
    gs.to_csv(S.report_dir() / "part2_group_shares.csv", index=False)
    out = []
    for lst in ("5% list", "1% list", "scorable tickets' PCs"):
        for how in ("group with the largest push", "group of the largest single input"):
            x = gs[(gs["list"] == lst) & (gs["how"] == how)]
            rows = []
            for iss in ["ALL"] + S.ISSUES:
                y = x[x["issue"] == iss]
                rec = {"issue": SH.get(iss, "ALL"), "rows": n_(y["rows"].iloc[0])}
                for g in gn:
                    v = y[y["group"] == g]["share"].iloc[0]
                    rec[g] = "no alerts" if pd.isna(v) else f"{v * 100:.0f}%"
                rows.append(rec)
            out.append(sec(f"Part 2: how often each group is the top reason, {lst}, by the {how} (share of the explained alerts of the issue)", md(pd.DataFrame(rows))))
    out.append(sec("Part 2: the 15 groups", md(pd.DataFrame({"group": gn, "meaning": [labels[g] for g in gn]}))))
    mt = AN.match_rate(W, lists, U, w)
    mt.to_csv(S.report_dir() / "part2_why_match_rate.csv", index=False)
    rows = []
    for r in mt.itertuples():
        rows.append({"list": r.list, "issue": SH.get(r.issue, r.issue), "caught tickets": n_(r.caught_tickets), "top-3 reasons include a related family": f"{n_(r.top3_reasons_match)} ({r.top3_reasons_match_share * 100:.0f}%)" if r.caught_tickets else "",
                     "chance: 3 groups drawn at random of 15": f"{r.chance_3_random_groups_of_15 * 100:.0f}%", "same measure over all alerts of the issue (caught or not)": f"{r.same_measure_over_all_alerts_of_the_issue * 100:.0f}%" if pd.notna(r.same_measure_over_all_alerts_of_the_issue) else "",
                     "top 2 families only (like the mixed 'why')": f"{n_(r.top2_families_match)} ({r.top2_families_match_share * 100:.0f}%)" if r.caught_tickets else "",
                     "top 3 groups by push include a related family": f"{r.top3_groups_by_push_match_share * 100:.0f}%" if r.caught_tickets else "", "alerts in the list": n_(r.alerts_in_list)})
    out.append(sec("Part 2: the 'why' match rate: caught tickets whose reasons include a family related to the ticket's issue (mapping of step 18)", md(pd.DataFrame(rows))))
    mr = AN.mixed_reference()
    mr = mr.assign(top2_why_matches=mr["top2_why_matches"].astype(int), caught_tickets=mr["caught_tickets"].astype(int))
    mr = mr.rename(columns={"setup": "mixed setup", "caught_tickets": "caught tickets", "top2_why_matches": "top-2 families match", "top2_why_matches_share": "share", "top1_why_matches_share": "top-1 family match", "chance_share_random_pair": "chance (random pair of 12 families)"})
    out.append(sec("For comparison: the 'why' of the mixed architecture (mixed_v2 report; top 2 unusual families of the F3 and F2 lists)", md(mr.round(3))))
    ex = AN.examples(W, lists, U)
    ex.to_csv(S.report_dir() / "part2_example_alerts.csv", index=False)
    out.append(sec("Part 2: five example alerts in plain words (alerts of the 1% list that caught a ticket, the best scored for each different issue and top reason group; no identifiers)", md(ex.assign(calibrated_score=ex["calibrated_score"].map(lambda v: f"{v:.4f}")))))
    meta = pd.read_json(S.root() / "why_direct_meta.json", typ="series")
    out.append(sec("Part 2: checks", f"Rows explained: {int(meta['alerts']):,} alerts of the 5% list (the 1% list is inside it: {bool(meta['nested_1pct_in_5pct'])}) and {int(meta['tickets']):,} scorable tickets' PCs. The calibrated score recomputed from the explained inputs agrees with "
                   f"the score saved for the fleet lists: median absolute difference {meta['check_median_abs_diff']:.1e}, largest {meta['check_max_abs_diff']:.1e}, {int(meta['check_rows_over_1e-3'])} alerts differ by more than 0.001."))
    return "\n".join(out)


def run(log=S.log) -> str:
    from ew.mixed import report as MR
    W = AN.load()
    F = MR.Frame(log)
    U, lists, _ = WY.alert_lists(F.w, log)
    parts = ["# Tables of explain_v1 (validation W32-W36)\n", "Company data only; counts, hours, shares and plain-language reasons. Intervals: 95%, 1,000 resamples of PCs.\n", part1_tables(), part2_tables(W, lists, U, F.w)]
    text = "\n".join(parts)
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    return text
