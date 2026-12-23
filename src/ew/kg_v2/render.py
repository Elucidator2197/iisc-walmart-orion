"""reports/kg_v2/tables.md: every table of kg_v2 in markdown. Counts, hours, shares, fix-type words, team (assignment group) names and plain-language labels only; no PC, user or ticket identifier."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ew.kg_v2 import settings as S

SH = dict(zip(S.ISSUES, S.SHORT))
SH["TOTAL"] = "TOTAL"
METHODS = ["B1", "B2", "B3", "B4", "G1", "G2", "G3"]
DESC = {"B1": "B1 issue popularity", "B2": "B2 issue + model popularity", "B3": "B3 the PC's own last", "B4": "B4 vote of 5 nearest (FAISS)", "G1": "G1 PageRank", "G2": "G2 PageRank + SHAP families", "G3": "G3 node2vec"}
TLAB = {"class": "11 resolution classes", "fixtype": "fix types (close notes)", "team": "support team"}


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


def pc(x, d=1):
    return "n/a" if pd.isna(x) else f"{x * 100:.{d}f}%"


def pci(v, lo, hi, d=1):
    return "n/a" if pd.isna(v) else f"{v * 100:.{d}f}% ({lo * 100:.{d}f} to {hi * 100:.{d}f})"


def sgp(v, lo, hi, d=1):
    if pd.isna(v):
        return ""
    star = " *" if (lo > 0 or hi < 0) else ""
    return f"{v * 100:+.{d}f} ({lo * 100:+.{d}f} to {hi * 100:+.{d}f}){star}"


def ci0(v, lo, hi):
    return "n/a" if pd.isna(v) else f"{v:,.0f} ({lo:,.0f} to {hi:,.0f})"


def sg0(v, lo, hi):
    if pd.isna(v):
        return ""
    star = " *" if (lo > 0 or hi < 0) else ""
    return f"{v:+,.0f} ({lo:+,.0f} to {hi:+,.0f}){star}"


# ------------------------------------------------------------------------------------------------ step 1 and 2
def fixtypes_section() -> str:
    ch = rd("fixtypes_choice_training_weeks")
    lab = rd("fixtypes_labels")
    per = rd("fixtypes_per_issue")
    unk = rd("fixtypes_unresolved_or_other")
    ubt = rd("fixtypes_unresolved_or_other_by_type")
    c = ch.copy()
    for col in ("adjusted_mutual_information", "normalized_mutual_information", "purity", "largest_type_share"):
        c[col] = c[col].round(4)
    out = ["#### Choice of linkage and number of types on the training weeks (5-fold by week; AMI = adjusted mutual information with step 19's 11 resolution classes, known classes only)\n", md(c)]
    l = lab[["name", "words", "training_tickets", "all_tickets_with_a_note", "known_class_share", "top_class", "top_class_share_of_known", "second_class", "second_class_share_of_known"]].copy()
    for col in ("known_class_share", "top_class_share_of_known", "second_class_share_of_known"):
        l[col] = l[col].map(pc)
    out += ["\n#### The fix types: sizes, labels (5 distinctive dictionary words; blank = fewer than 5 training tickets) and the step-19 classes inside each\n", md(l)]
    top = per.sort_values(["issue", "tickets"], ascending=[True, False]).groupby("issue").head(6).copy()
    top["share_of_the_issue"] = top["share_of_the_issue"].map(pc)
    out += ["\n#### Fix types per issue: the 6 largest of each issue (share of the issue's tickets with a close note)\n", md(top[["issue", "name", "words", "tickets", "share_of_the_issue", "issue_tickets_with_a_note"]])]
    u = unk.copy()
    for col in ("share_assigned", "median_cosine_unresolved", "median_cosine_known"):
        u[col] = u[col].round(3)
    out += ["\n#### How many of step 19's 'Unresolved / other' tickets get a fix type (a type needs a close note; cosine = similarity to the type's centre)\n", md(u)]
    ub = ubt.head(12).copy()
    ub["share_of_them"] = ub["share_of_them"].map(pc)
    out += ["\n#### The types the 'Unresolved / other' tickets fall into (12 largest)\n", md(ub)]
    return "\n".join(out)


def teams_section() -> str:
    p = rd("team_target_profile")
    for col in ("largest_team_share", "top3_teams_share", "top10_teams_share", "validation_tickets_in_the_training_top3_teams", "validation_tickets_whose_team_has_no_training_ticket_of_the_issue"):
        p[col] = p[col].map(pc)
    out = ["#### The team target: concentration per issue (tickets of the 8 issues resolved before 7 Sep)\n", md(p)]
    h = rd("team_history_check")
    out += ["\n#### What the ticket store has about team history\n", md(h.T.reset_index().rename(columns={"index": "check", 0: "value"}))]
    x = rd("team_routing_proxies")
    r = []
    for proxy in x["proxy"].unique():
        for iss in ["TOTAL"] + S.ISSUES:
            y = x[(x["proxy"] == proxy) & (x["issue"] == iss)]
            a, b = y[y["group"] == "yes"].iloc[0], y[y["group"] == "no"].iloc[0]
            r.append({"proxy": proxy, "issue": SH[iss], "tickets with it": int(a["tickets"]), "share": pc(a["share_of_the_issue"]), "median hours with": n_(a["median_hours"], 2), "mean hours with": n_(a["mean_hours"], 1),
                      "tickets without": int(b["tickets"]), "median hours without": n_(b["median_hours"], 2), "mean hours without": n_(b["mean_hours"], 1), "total hours with": n_(a["total_hours"]), "total hours without": n_(b["total_hours"])})
    out += ["\n#### Proxies for a hand-over between teams: tickets with and without (hours = resolved minus opened; mean and median over tickets with hours)\n", md(pd.DataFrame(r))]
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ the methods
def a_section() -> str:
    a = rd("a_given_true_issue")
    out = []
    for T in S.TARGETS:
        x = a[(a["target"] == T)]
        rows = []
        for m in METHODS:
            y = x[(x["method"] == m) & (x["issue"] == "TOTAL")]
            if y.empty:
                continue
            g = lambda meas: y[y["measure"] == meas].iloc[0]
            h1, h3, rr = g("hit_at_1"), g("hit_at_3"), g("mrr")
            rows.append({"method": DESC[m], "tickets": int(h1["tickets"]), "hit@1": pci(h1["value"], h1["lo"], h1["hi"]), "hit@3": pci(h3["value"], h3["lo"], h3["hi"]), "MRR": f"{rr['value']:.3f} ({rr['lo']:.3f} to {rr['hi']:.3f})",
                         "hit@1 minus B1": sgp(h1.get("minus_B1"), h1.get("minus_B1_lo"), h1.get("minus_B1_hi")), "hit@3 minus B1": sgp(h3.get("minus_B1"), h3.get("minus_B1_lo"), h3.get("minus_B1_hi")),
                         "hit@1 minus G1": sgp(h1.get("minus_G1"), h1.get("minus_G1_lo"), h1.get("minus_G1_hi")), "hit@3 minus G1": sgp(h3.get("minus_G1"), h3.get("minus_G1_lo"), h3.get("minus_G1_hi")),
                         "MRR minus B1": "" if pd.isna(rr.get("minus_B1")) else f"{rr['minus_B1']:+.3f} ({rr['minus_B1_lo']:+.3f} to {rr['minus_B1_hi']:+.3f})" + (" *" if (rr["minus_B1_lo"] > 0 or rr["minus_B1_hi"] < 0) else ""),
                         "MRR minus G1": "" if pd.isna(rr.get("minus_G1")) else f"{rr['minus_G1']:+.3f} ({rr['minus_G1_lo']:+.3f} to {rr['minus_G1_hi']:+.3f})" + (" *" if (rr["minus_G1_lo"] > 0 or rr["minus_G1_hi"] < 0) else "")})
        out.append(f"#### (a) Given the true issue, target = {TLAB[T]}: all methods, validation tickets with a known label (95% intervals, 1,000 resamples of PCs; paired differences in points; * = interval excludes 0)\n\n" + md(pd.DataFrame(rows)))
        for meas, ml in (("hit_at_3", "hit@3"), ("hit_at_1", "hit@1"), ("mrr", "MRR")):
            rows = []
            for iss in S.ISSUES:
                y = x[(x["issue"] == iss) & (x["measure"] == meas)]
                r = {"issue": SH[iss], "tickets": int(y["tickets"].iloc[0]) if len(y) else 0}
                for m in METHODS:
                    z = y[y["method"] == m]
                    if len(z):
                        z = z.iloc[0]
                        r[m] = (pci(z["value"], z["lo"], z["hi"], 0) if meas != "mrr" else f"{z['value']:.2f}")
                rows.append(r)
            out.append(f"##### {ml} per issue, target = {TLAB[T]}\n\n" + md(pd.DataFrame(rows)))
        for ref in ("B1", "G1"):
            rows = []
            for meas, ml in (("hit_at_3", "hit@3"), ("hit_at_1", "hit@1")):
                for iss in ["TOTAL"] + S.ISSUES:
                    y = x[(x["issue"] == iss) & (x["measure"] == meas)]
                    r = {"measure": ml, "issue": SH[iss]}
                    for m in METHODS:
                        z = y[y["method"] == m]
                        if len(z) and m != ref:
                            z = z.iloc[0]
                            r[m] = sgp(z.get(f"minus_{ref}"), z.get(f"minus_{ref}_lo"), z.get(f"minus_{ref}_hi"), 0)
                    rows.append(r)
            out.append(f"##### Paired difference against {ref} (points), per issue, target = {TLAB[T]}\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def extra_section() -> str:
    e = rd("a_extra_paired")
    rows = []
    for T in S.TARGETS:
        for c in e["contrast"].unique():
            y = e[(e["target"] == T) & (e["contrast"] == c) & (e["issue"] == "TOTAL")]
            r = {"target": TLAB[T], "contrast": c}
            for meas, ml in (("hit_at_1", "hit@1"), ("hit_at_3", "hit@3")):
                z = y[y["measure"] == meas].iloc[0]
                r[ml] = sgp(z["difference"], z["lo"], z["hi"])
            z = y[y["measure"] == "mrr"].iloc[0]
            r["MRR"] = f"{z['difference']:+.3f} ({z['lo']:+.3f} to {z['hi']:+.3f})" + (" *" if (z["lo"] > 0 or z["hi"] < 0) else "")
            rows.append(r)
    return "#### Further paired differences, given the true issue (points; * = interval excludes 0)\n\n" + md(pd.DataFrame(rows))


def b_section() -> str:
    b = rd("b_end_to_end")
    out = []
    for T in S.TARGETS:
        for top, lab in ((3, "top 3"), (1, "top 1")):
            rows = []
            for arch in ("direct", "mixed"):
                for m in METHODS:
                    y = b[(b["target"] == T) & (b["architecture"] == arch) & (b["method"] == m)]
                    if y.empty:
                        continue
                    y = y.iloc[0]
                    k = "top3" if top == 3 else "top1"
                    rows.append({"architecture": arch, "method": DESC[m], f"named in the {lab} (tickets)": ci0(y[f"{k}_tickets"], y[f"{k}_tickets_lo"], y[f"{k}_tickets_hi"]),
                                 "scorable with a known label": int(y["scorable_tickets_with_a_known_label"]),
                                 f"right label in the method's top 3: tickets": ci0(y[f"right3_{k}_tickets"], y[f"right3_{k}_tickets_lo"], y[f"right3_{k}_tickets_hi"]),
                                 "hours": ci0(y[f"right3_{k}_hours"], y[f"right3_{k}_hours_lo"], y[f"right3_{k}_hours_hi"]),
                                 f"right label first: tickets": ci0(y[f"right1_{k}_tickets"], y[f"right1_{k}_tickets_lo"], y[f"right1_{k}_tickets_hi"]),
                                 "hours ": ci0(y[f"right1_{k}_hours"], y[f"right1_{k}_hours_lo"], y[f"right1_{k}_hours_hi"]),
                                 **({"top-3 tickets minus B1": sg0(y.get("right3_top3_tickets_minus_B1"), y.get("right3_top3_tickets_minus_B1_lo"), y.get("right3_top3_tickets_minus_B1_hi")),
                                     "top-3 tickets minus G1": sg0(y.get("right3_top3_tickets_minus_G1"), y.get("right3_top3_tickets_minus_G1_lo"), y.get("right3_top3_tickets_minus_G1_hi")),
                                     "top-3 hours minus B1": sg0(y.get("right3_top3_hours_minus_B1"), y.get("right3_top3_hours_minus_B1_lo"), y.get("right3_top3_hours_minus_B1_hi"))} if top == 3 else {})})
            out.append(f"#### (b) End to end, issue named in the {lab}, target = {TLAB[T]} (frame world, tickets and hours; paired differences * = interval excludes 0)\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def c_section() -> str:
    c = rd("c_alert_lists")
    out = []
    for T in S.TARGETS:
        rows = []
        for key in ("direct@1", "direct@5", "mixed@1", "mixed@5"):
            for m in METHODS:
                y = c[(c["target"] == T) & (c["setup"] == key) & (c["method"] == m)]
                if y.empty:
                    continue
                y = y.iloc[0]
                rows.append({"fleet list": key.replace("@", " at ") + "%", "method": DESC[m], "tickets caught": ci0(y["tickets_caught"], y["tickets_caught_lo"], y["tickets_caught_hi"]), "caught with a known label": int(y["caught_with_a_known_label"]),
                             "right label in the top 3: tickets": ci0(y["right_fix_tickets"], y["right_fix_tickets_lo"], y["right_fix_tickets_hi"]), "hours": ci0(y["right_fix_hours"], y["right_fix_hours_lo"], y["right_fix_hours_hi"]),
                             "tickets minus B1": sg0(y.get("right_fix_tickets_minus_B1"), y.get("right_fix_tickets_minus_B1_lo"), y.get("right_fix_tickets_minus_B1_hi")),
                             "tickets minus G1": sg0(y.get("right_fix_tickets_minus_G1"), y.get("right_fix_tickets_minus_G1_lo"), y.get("right_fix_tickets_minus_G1_hi")),
                             "hours caught": n_(y["hours_caught"]), "median days of warning": n_(y["median_days_of_warning"], 2)})
        out.append(f"#### (c) The weekly Saturday fleet lists (whole fleet), target = {TLAB[T]}: of the tickets caught, those with the actual label in the method's top 3 for the alert's PC, issue and Saturday\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def ablation_section() -> str:
    a = rd("ablation_hits")
    sz = rd("ablation_graph_size")
    out = []
    for T in ("class", "fixtype"):
        rows = []
        x = a[(a["label_set"] == T) & (a["issue"] == "TOTAL")]
        for name in x["dropped_edge_type"].unique():
            y = x[x["dropped_edge_type"] == name]
            g = lambda m: y[y["measure"] == m].iloc[0]
            h1, h3, rr = g("hit_at_1"), g("hit_at_3"), g("mrr")
            s = sz[(sz["label_set"] == T) & (sz["dropped_edge_type"] == name)].iloc[0]
            rows.append({"edge type left out": name, "hit@1": pci(h1["value"], h1["lo"], h1["hi"]), "hit@3": pci(h3["value"], h3["lo"], h3["hi"]), "MRR": f"{rr['value']:.3f}",
                         "hit@1 change": sgp(h1.get("change_vs_full"), h1.get("change_lo"), h1.get("change_hi")), "hit@3 change": sgp(h3.get("change_vs_full"), h3.get("change_lo"), h3.get("change_hi")),
                         "MRR change": "" if pd.isna(rr.get("change_vs_full")) else f"{rr['change_vs_full']:+.3f} ({rr['change_lo']:+.3f} to {rr['change_hi']:+.3f})" + (" *" if (rr["change_lo"] > 0 or rr["change_hi"] < 0) else ""),
                         "nodes": n_(s["nodes_last_graph"]), "edges": n_(s["edges_last_graph"]), "graph build s (mean of 5)": n_(s["mean_build_seconds_5_graphs"], 2), "query s (all days)": n_(s["query_seconds_all_days"], 1)})
        out.append(f"#### Ablation of G1, label set = {TLAB[T]}: one edge type left out at a time (given the true issue; paired changes in points; * = interval excludes 0)\n\n" + md(pd.DataFrame(rows)))
        rows = []
        for iss in S.ISSUES:
            r = {"issue": SH[iss]}
            for name in x["dropped_edge_type"].unique():
                if name.startswith("none"):
                    continue
                y = a[(a["label_set"] == T) & (a["issue"] == iss) & (a["dropped_edge_type"] == name) & (a["measure"] == "hit_at_3")]
                if len(y):
                    y = y.iloc[0]
                    r[name] = sgp(y.get("change_vs_full"), y.get("change_lo"), y.get("change_hi"), 0)
            rows.append(r)
        out.append(f"##### hit@3 change per issue, label set = {TLAB[T]}\n\n" + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def date_section() -> str:
    d = rd("date_test")
    d["days_between_latest_and_alert_day"] = d["days_between_latest_and_alert_day"].round(2)
    return md(d)


def run() -> None:
    parts = [("Step 1: fix types from the close notes", fixtypes_section()), ("Step 2: the support team", teams_section()), ("Methods given the true issue", a_section()), ("Further paired differences", extra_section()), ("End to end", b_section()),
             ("Fleet lists", c_section()), ("Ablation of the edge types", ablation_section()), ("Date test", date_section())]
    text = "# kg_v2 tables (validation W32-W36; train W22-W31)\n\nCounts, hours and shares only. Hours = resolved minus opened, summed over tickets, no cap. Intervals: 95%, 1,000 resamples of PCs.\n\n"
    text += "\n\n".join(f"## {h}\n\n{b}" for h, b in parts) + "\n"
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    S.log(f"tables.md written ({len(text):,} characters)")
