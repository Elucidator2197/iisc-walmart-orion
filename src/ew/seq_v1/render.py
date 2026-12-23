"""reports/seq_v1/tables.md: every table of seq_v1 in markdown. Counts, hours, shares, channel names and plain-language patterns only; no PC, user or ticket identifier."""

from __future__ import annotations

import json
from typing import List

import numpy as np
import pandas as pd

from ew.seq_v1 import channels as CH
from ew.seq_v1 import settings as S

SH = dict(zip(S.ISSUES, S.SHORT))
SH["TOTAL"] = "TOTAL"
ORDER = ["S1 GRU", "S1 TCN", "S0 summaries", "S2 A4 + GRU", "S2 A4 + TCN", "direct A4", "mixed F3"]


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
    return "n/a" if pd.isna(v) else f"{v:,.{d}f} ({lo:,.{d}f} to {hi:,.{d}f})"


def sg(v, lo, hi, d=0):
    if pd.isna(v):
        return "n/a"
    star = " *" if (lo > 0 or hi < 0) else ""
    return f"{v:+,.{d}f} ({lo:+,.{d}f} to {hi:+,.{d}f}){star}"


def pct(x, d=1):
    return "n/a" if pd.isna(x) else f"{x * 100:.{d}f}%"


# ------------------------------------------------------------------------------------------------ sections
def channels_section() -> str:
    names, plain, grp = CH.names(), CH.plain_names(), CH.groups()
    plain = plain + [""] * (len(names) - len(plain))
    rows = pd.DataFrame({"group": grp, "channel": names, "plain meaning": plain})
    g = rows.groupby("group", sort=False).agg(channels=("channel", "count")).reset_index()
    return f"{len(names)} channels in all ({sum(1 for x in grp if x != 'present')} count channels on log(1+count) + {sum(1 for x in grp if x == 'present')} 'day present' 0/1 channels)\n\n" + md(g) + "\n\n" + md(rows)


def step0_section() -> str:
    a = rd("step0_two_models_vs_rest").set_index("group").T.reset_index().rename(columns={"index": "measure"})
    a.columns = ["measure"] + list(a.columns[1:])
    out = ["#### The two models against all other models (8-issue tickets of train + validation on scorable PC-weeks)\n", md(a), "\n#### Their tickets per issue and block\n", md(rd("step0_two_models_by_issue_and_block").round(3)),
           "\n#### PC-weeks with 5 or more tickets of one issue\n", md(rd("step0_pc_weeks_with_5_tickets")), "\n#### Fields where some values close mostly within 15 minutes (other tickets)\n", md(rd("step0_fast_closing_values").round(3))]
    try:
        nm = rd("step0_counterfactual_naming")
        nm = nm[(nm["scope"] == "all tickets")]
        rows = []
        for meth in nm["method"].unique():
            x = nm[nm["method"] == meth]
            r = {"method": meth}
            for g in ("scorable", "top3", "top1"):
                y = x[(x["group"] == g) & (x["issue"] == "TOTAL")].iloc[0]
                r[f"{g} tickets"] = ci(y["tickets"], y["tickets_lo"], y["tickets_hi"])
                r[f"{g} hours"] = ci(y["hours"], y["hours_lo"], y["hours_hi"])
            rows.append(r)
        out += ["\n#### Counterfactual: direct A4 refitted once without the two models\n", md(pd.DataFrame(rows))]
        per = []
        for meth in nm["method"].unique():
            x = nm[(nm["method"] == meth) & (nm["issue"] != "TOTAL") & (nm["group"].isin(["top3", "top1"]))]
            for iss in S.ISSUES:
                r = {"method": meth, "issue": SH[iss]}
                for g in ("top3", "top1"):
                    y = x[(x["issue"] == iss) & (x["group"] == g)]
                    r[f"{g} tickets"] = ci(y["tickets"].iloc[0], y["tickets_lo"].iloc[0], y["tickets_hi"].iloc[0]) if len(y) else ""
                per.append(r)
        out += ["\n(per issue)\n", md(pd.DataFrame(per))]
        fl = rd("step0_counterfactual_early_warning")
        out += ["\n", md(pd.DataFrame({"method": fl["method"], "flag %": fl["flag_share_pct"], "tickets caught": [ci(a_, b_, c_) for a_, b_, c_ in zip(fl["tickets_caught"], fl["tickets_caught_lo"], fl["tickets_caught_hi"])],
                                    "of scorable": fl["tickets_scorable"].round(0), "hours caught": [ci(a_, b_, c_) for a_, b_, c_ in zip(fl["hours_caught"], fl["hours_caught_lo"], fl["hours_caught_hi"])], "median days of warning": fl["median_warning_days"].round(2)}))]
        pr = rd("step0_counterfactual_paired")
        pr = pr[(pr["scope"] == "all tickets") & (pr["issue"] == "TOTAL")]
        out += ["\n", md(pd.DataFrame({"measure": pr["group"] + " " + pr["measure"], "refit minus original (same PCs)": [sg(a_, b_, c_, 1) for a_, b_, c_ in zip(pr["a_minus_b"], pr["lo"], pr["hi"])]}))]
    except FileNotFoundError:
        out.append("\n(counterfactual not run yet)")
    return "\n".join(out)


def naming_section() -> str:
    nm = rd("naming")
    nm = nm[nm["scope"] == "all tickets"]
    out = []
    for g, lab in (("top3", "named in the top 3"), ("top1", "named first")):
        for m, mlab in (("tickets", "tickets"), ("hours", "hours")):
            rows = []
            for iss in ["TOTAL"] + S.ISSUES:
                r = {"issue": SH[iss]}
                sc = nm[(nm["issue"] == iss) & (nm["group"] == "scorable")].iloc[0]
                r["scorable"] = n_(sc[m])
                for meth in ORDER:
                    x = nm[(nm["method"] == meth) & (nm["issue"] == iss) & (nm["group"] == g)]
                    if len(x):
                        x = x.iloc[0]
                        r[meth] = ci(x[m], x[f"{m}_lo"], x[f"{m}_hi"], 0)
                rows.append(r)
            out.append(f"#### Tickets {lab}: {mlab} (95% interval from 1,000 resamples of PCs)\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def paired_section() -> str:
    p = rd("paired")
    p = p[p["scope"] == "all tickets"]
    out = []
    for c in p["contrast"].unique():
        x = p[p["contrast"] == c]
        rows = []
        for iss in ["TOTAL"] + S.ISSUES:
            r = {"issue": SH[iss]}
            for g in ("top3", "top1"):
                for m in ("tickets", "hours"):
                    y = x[(x["issue"] == iss) & (x["group"] == g) & (x["measure"] == m)]
                    if len(y):
                        y = y.iloc[0]
                        r[f"{g} {m}"] = sg(y["a_minus_b"], y["lo"], y["hi"], 0)
            rows.append(r)
        out.append(f"#### {c} (paired 95% interval; * = interval excludes 0)\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def warning_section() -> str:
    e = rd("early_warning")
    rows = []
    for sh in (1.0, 5.0):
        for meth in ORDER:
            x = e[(e["method"] == meth) & (e["flag_share_pct"] == sh)]
            if len(x):
                x = x.iloc[0]
                rows.append({"flag %": f"{sh:g}", "method": meth, "PCs flagged (weighted)": n_(x["pcs_flagged"]), "tickets caught": ci(x["tickets_caught"], x["tickets_caught_lo"], x["tickets_caught_hi"]), "of scorable": n_(x["tickets_scorable"]),
                             "hours caught": ci(x["hours_caught"], x["hours_caught_lo"], x["hours_caught_hi"]), "lift (tickets)": n_(x["lift_tickets"], 2), "median days of warning": n_(x["median_warning_days"], 2), "mean days of warning": n_(x["mean_warning_days"], 2)})
    p = rd("early_warning_paired")
    rows2 = []
    for c in p["contrast"].unique():
        for sh in (1.0, 5.0):
            r = {"contrast": c, "flag %": f"{sh:g}"}
            for m in ("tickets", "hours"):
                y = p[(p["contrast"] == c) & (p["flag_share_pct"] == sh) & (p["measure"] == m)].iloc[0]
                r[m] = sg(y["a_minus_b"], y["lo"], y["hi"], 0)
            rows2.append(r)
    return "#### Early warning: the fleet list each Saturday at 1% and 5% (one issue per PC, 7-day window)\n\n" + md(pd.DataFrame(rows)) + "\n\n#### Paired differences (95%; * = excludes 0)\n\n" + md(pd.DataFrame(rows2))


def roc_section() -> str:
    r = rd("roc_ap")
    out = []
    for col, lab, d in (("roc_auc", "ROC-AUC", 3), ("average_precision", "Average precision", 3)):
        lo, hi = ("roc_auc_lo", "roc_auc_hi") if col == "roc_auc" else ("ap_lo", "ap_hi")
        rows = []
        for iss in S.ISSUES:
            row = {"issue": SH[iss]}
            for meth in ORDER:
                x = r[(r["method"] == meth) & (r["issue"] == iss)]
                if len(x):
                    x = x.iloc[0]
                    row[meth] = ci(x[col], x[lo], x[hi], d)
            rows.append(row)
        mean = {"issue": "mean of 8"}
        for meth in ORDER:
            x = r[r["method"] == meth]
            if len(x):
                mean[meth] = f"{x[col].mean():.{d}f}"
        rows.append(mean)
        out.append(f"#### {lab} per issue (frame weights; 95% interval from 1,000 resamples of PCs)\n\n" + md(pd.DataFrame(rows)))
    p = rd("roc_ap_paired")
    for c in p["contrast"].unique():
        x = p[p["contrast"] == c]
        rows = [{"issue": SH[i], "ROC-AUC difference": sg(y["roc_auc_diff"], y["roc_auc_lo"], y["roc_auc_hi"], 3), "AP difference": sg(y["ap_diff"], y["ap_lo"], y["ap_hi"], 3)} for i, y in zip(x["issue"], x.to_dict("records"))]
        rows.append({"issue": "mean of 8", "ROC-AUC difference": f"{x['roc_auc_diff'].mean():+.3f}", "AP difference": f"{x['ap_diff'].mean():+.3f}"})
        out.append(f"#### {c}: paired differences (* = interval excludes 0)\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def where_help() -> str:
    """Issues where an arm's naming (top 3 tickets) or ROC-AUC is better than its comparison with a paired interval above 0, and the reverse."""
    p = rd("paired")
    p = p[(p["scope"] == "all tickets") & (p["group"] == "top3") & (p["measure"] == "tickets")]
    q = rd("roc_ap_paired")
    lines = []
    for c in p["contrast"].unique():
        x = p[(p["contrast"] == c) & (p["issue"] != "TOTAL")]
        tot = p[(p["contrast"] == c) & (p["issue"] == "TOTAL")].iloc[0]
        up = [f"{SH[i]} ({v:+.0f})" for i, v, lo in zip(x["issue"], x["a_minus_b"], x["lo"]) if lo > 0]
        dn = [f"{SH[i]} ({v:+.0f})" for i, v, hi in zip(x["issue"], x["a_minus_b"], x["hi"]) if hi < 0]
        y = q[(q["contrast"] == c)]
        au = [f"{SH[i]} ({v:+.3f})" for i, v, lo in zip(y["issue"], y["roc_auc_diff"], y["roc_auc_lo"]) if lo > 0]
        ad = [f"{SH[i]} ({v:+.3f})" for i, v, hi in zip(y["issue"], y["roc_auc_diff"], y["roc_auc_hi"]) if hi < 0]
        lines.append(f"- **{c}**: top-3 tickets in total {tot['a_minus_b']:+.0f} ({tot['lo']:+.0f} to {tot['hi']:+.0f}). Better with an interval above 0: {', '.join(up) or 'none'}. Worse with an interval below 0: {', '.join(dn) or 'none'}. "
                     f"ROC-AUC better: {', '.join(au) or 'none'}; worse: {', '.join(ad) or 'none'}.")
    return "\n".join(lines)


from ew.seq_v1.attr import WINDOWS
NDAYS = {w: b - a for w, a, b in WINDOWS}


def patterns_section() -> str:
    top = rd("patterns_top_channels")
    win = rd("patterns_windows")
    out = []
    for arch in top["arch"].unique():
        out.append(f"#### {arch}: share of the absolute attribution by period before the Saturday (in brackets the signed share, + pushes the issue's score up; then the share per day of the period: the periods hold 3, 4, 7, 14 and 15 days)\n")
        rows = []
        for iss in S.ISSUES:
            x = win[(win["arch"] == arch) & (win["issue"] == iss)]
            if len(x):
                r = {"issue": SH[iss], "caught rows (used)": f"{int(x['rows_caught'].iloc[0])} ({int(x['rows_used'].iloc[0])})"}
                for _, y in x.iterrows():
                    nd = NDAYS[y["window"]]
                    r[y["window"]] = f"{y['abs_share'] * 100:.0f}% ({y['signed_share'] * 100:+.0f}); {y['abs_share'] * 100 / nd:.1f} per day"
                r["basis"] = x["basis"].iloc[0]
                rows.append(r)
        out.append(md(pd.DataFrame(rows)))
        out.append(f"\n#### {arch}: the strongest (period, channel) pairs per issue\n")
        rows = []
        for iss in S.ISSUES:
            x = top[(top["arch"] == arch) & (top["issue"] == iss)].sort_values("rank").head(4)
            for _, y in x.iterrows():
                rows.append({"issue": SH[iss], "period": y["window"], "channel": y["channel"] if (pd.isna(y["plain"]) or y["plain"] in ("", y["channel"])) else f"{y['channel']} ({y['plain']})", "share of attribution": f"{y['signed_share'] * 100:+.1f}%",
                             "level, caught rows": f"{y['level_caught']:+.2f}", "level, all rows": f"{y['level_all']:+.2f}"})
        out.append(md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def pattern_words() -> str:
    top = rd("patterns_top_channels")
    lines = []
    for arch in top["arch"].unique():
        lines.append(f"**{arch}**")
        for iss in S.ISSUES:
            x = top[(top["arch"] == arch) & (top["issue"] == iss) & (top["group"] != "present")].sort_values("rank")
            if not len(x):
                continue
            parts = []
            for _, y in x.head(2).iterrows():
                what = y["plain"] if isinstance(y["plain"], str) and y["plain"] else y["channel"]
                d = y["level_caught"] - y["level_all"]
                move = "higher than usual" if d > 0.05 else ("lower than usual" if d < -0.05 else "about as usual")
                push = "raises" if y["signed_share"] > 0 else "lowers"
                parts.append(f"{what} in the {y['window']} ({move}: {y['level_caught']:+.2f} against {y['level_all']:+.2f} standard deviations of the training weeks for all PCs) {push} the score ({y['signed_share'] * 100:+.1f}% of the attribution)")
            lines.append(f"- {SH[iss]}: " + "; ".join(parts) + ".")
    return "\n".join(lines)


def run() -> None:
    parts = [("Channels", channels_section()), ("Step 0: the two hardware models", step0_section()), ("Naming", naming_section()), ("Paired naming differences", paired_section()), ("Early warning", warning_section()),
             ("ROC-AUC and average precision", roc_section()), ("Where sequences help", where_help())]
    try:
        parts += [("What the networks react to", patterns_section()), ("Patterns in words", pattern_words())]
    except FileNotFoundError:
        pass
    text = "# seq_v1 tables (validation W32-W36; train W22-W31)\n\nCounts, hours and shares only. Hours = resolved minus opened, summed, no cap; tickets without a resolved time count with no hours. Intervals: 1,000 resamples of PCs.\n\n"
    text += "\n\n".join(f"## {h}\n\n{b}" for h, b in parts) + "\n"
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    S.log(f"tables.md written ({len(text):,} characters)")
