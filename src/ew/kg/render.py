"""reports/kg_v1/tables.md: every table of kg_v1 in markdown, from the CSVs of the commands (counts, hours, shares and group words only; no identifiers, no ticket text)."""

from __future__ import annotations

import json
from typing import List

import numpy as np
import pandas as pd

from ew.kg import settings as S

SHORT = {iss: s for iss, s in zip(S.ISSUES, S.SHORT)}
SHORT["TOTAL"] = "TOTAL"


def rd(n: str) -> pd.DataFrame:
    return pd.read_csv(S.report_dir() / f"{n}.csv")


def md(df: pd.DataFrame, cols: List[str] = None) -> str:
    cols = cols or list(df.columns)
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


def step0() -> str:
    p = rd("step0_fix_label_profile")
    out = []
    for pop, g in p.groupby("population", sort=False):
        rows = []
        for r in g.itertuples():
            top = "; ".join(f"{getattr(r, f'top{k}_value')} {getattr(r, f'top{k}_share') * 100:.0f}%" for k in range(1, 6) if isinstance(getattr(r, f"top{k}_value", None), str) and getattr(r, f"top{k}_value"))
            rows.append({"field": r.field, "fill rate": f"{r.fill_rate * 100:.1f}%", "distinct values": "" if pd.isna(r.distinct_values) else n_(r.distinct_values),
                         "largest value (share of filled)": "" if pd.isna(r.top1_share_of_filled) else f"{r.top1_share_of_filled * 100:.1f}%", "top values (up to 100 distinct)": top})
        out.append(sec(f"Step 0: resolution fields, {pop} ({n_(g['tickets'].iloc[0])} tickets)", md(pd.DataFrame(rows))))
    b = rd("step0_fix_label_by_issue")
    b["issue"] = b["issue"].map(SHORT)
    b["known_fix_share"] = (b["known_fix_share"] * 100).round(1).astype(str) + "%"
    b["top_fix_share_of_known"] = (b["top_fix_share_of_known"] * 100).round(1).astype(str) + "%"
    out.append(sec("Step 0: known fixes per issue (tickets resolved before 7 Sep)", md(b)))
    return "\n".join(out)


def vector_part() -> str:
    c = rd("vector_stores_comparison")
    c = c.rename(columns={"size_on_disk_mb": "size on disk (MB)", "build_seconds": "build (s)", "seconds_for_1000_queries_top10": "1,000 queries, top 10 (s)", "ms_per_query": "ms per query"})
    keep = ["store", "tickets_stored", "vector_size", "size on disk (MB)", "build (s)", "1,000 queries, top 10 (s)", "ms per query", "queries_with_same_top10_set_of_100", "queries_with_same_top10_in_same_order_of_100", "largest_cosine_difference",
            "filtered_queries_with_same_top10_set_of_100"]
    c2 = c[keep].copy()
    for k in ("size on disk (MB)", "build (s)", "1,000 queries, top 10 (s)", "ms per query"):
        c2[k] = c2[k].round(2)
    c2["largest_cosine_difference"] = c2["largest_cosine_difference"].map(lambda x: f"{x:.2e}")
    out = [sec("Vector stores: FAISS (IndexFlatIP) against Qdrant (local embedded), same vectors", md(c2))]
    th = rd("groups_threshold_choice_training_weeks")
    th2 = pd.DataFrame({"distance threshold": th["distance_threshold"], "held-out tickets with a known fix": th["held_out_tickets_with_known_fix"].map(n_), "group's most common fix is right (hit@1)": (th["share_hit_at_1"] * 100).round(2).astype(str) + "%",
                        "right fix in the group's top 3 (hit@3)": (th["share_hit_at_3"] * 100).round(2).astype(str) + "%", "tickets with no group": (th["share_without_group"] * 100).round(1).astype(str) + "%", "groups (5 folds x 8 issues)": th["groups_over_5_folds_and_8_issues"].map(n_)})
    out.append(sec("Incident groups: choice of the distance threshold on the training weeks (5-fold by week)", md(th2)))
    per = rd("incident_groups_per_issue")
    per["issue_name"] = per["issue_name"].map(SHORT)
    out.append(sec("Incident groups per issue (training-week tickets, chosen threshold)", md(per.rename(columns={"issue_name": "issue"}))))
    g = rd("incident_groups")
    for i in range(S.K):
        x = g[g["issue"] == i].sort_values("training_tickets", ascending=False).head(10)
        rows = [{"group": f"{S.SHORT[i]}-{k + 1}", "words": r.words if isinstance(r.words, str) else "", "training tickets": n_(r.training_tickets), "tickets assigned (all weeks)": n_(r.all_tickets_assigned),
                 "known fix": n_(r.known_fix_tickets), "most common fix": r.top_fix if isinstance(r.top_fix, str) else ""} for k, r in enumerate(x.itertuples())]
        out.append(sec(f"The 10 largest incident groups: {S.ISSUES[i]}", md(pd.DataFrame(rows))))
    fc = rd("fix_label_check_groups_vs_issue")
    f2 = pd.DataFrame({"issue": fc["issue"].map(SHORT), "validation tickets (known fix, vector)": fc["validation_tickets_with_known_fix_and_vector"].map(n_),
                       "hit@1 group": fc["group_hit_at_1"].map(n_) + " (" + (fc["group_share_at_1"] * 100).round(1).astype(str) + "%)", "hit@1 issue": fc["issue_hit_at_1"].map(n_) + " (" + (fc["issue_share_at_1"] * 100).round(1).astype(str) + "%)",
                       "hit@3 group": fc["group_hit_at_3"].map(n_) + " (" + (fc["group_share_at_3"] * 100).round(1).astype(str) + "%)", "hit@3 issue": fc["issue_hit_at_3"].map(n_) + " (" + (fc["issue_share_at_3"] * 100).round(1).astype(str) + "%)"})
    out.append(sec("Fix-label check: does the incident group predict the actual fix better than the issue alone? (validation tickets; the group is the ticket's nearest centroid by its own text; group and issue counts from training tickets)", md(f2)))
    return "\n".join(out)


def graph_part() -> str:
    n = rd("graph_nodes_by_type")
    e = rd("graph_edges_by_type_and_block")
    last = "2026-09-05"
    nn = n[(n["day"] == last) & (n["vector_edges"])][["node_type", "nodes"]]
    nn["nodes"] = nn["nodes"].map(n_)
    out = [sec(f"Graph size: nodes per type (graph of the last validation Saturday, {last}; all tickets resolved before it)", md(nn))]
    ee = e[(e["day"] == last) & (e["vector_edges"])].drop(columns=["day", "vector_edges"])
    for c in ee.columns[1:]:
        ee[c] = ee[c].map(n_)
    out.append(sec(f"Graph size: edges per type and per block of the ticket (opened before W22, in W22-W31, in W32-W36), {last}", md(ee)))
    # edges per validation Saturday
    tot = e[e["vector_edges"]].groupby("day")["edges"].sum().reset_index()
    tot["edges"] = tot["edges"].map(n_)
    tn = n[n["vector_edges"]].groupby("day")["nodes"].sum().reset_index()
    tn["nodes"] = tn["nodes"].map(n_)
    out.append(sec("Graph size per alert Saturday (with the vector edges)", md(tn.merge(tot, on="day"))))
    ev = e[(e["edge_type"] == "SIMILAR_TO") & (e["day"] == last)]
    return "\n".join(out)


def fix_part() -> str:
    a = rd("a_kg_alone_fix_hits")
    out = []
    for scope in a["scope"].unique():
        x = a[a["scope"] == scope]
        rows = []
        for iss in ["TOTAL"] + S.ISSUES:
            rec = {"issue": SHORT[iss], "tickets with a known fix": n_(x[(x["issue"] == iss)]["tickets_with_known_fix"].iloc[0])}
            for m in x["method"].unique():
                g = x[(x["method"] == m) & (x["issue"] == iss)].iloc[0]
                rec[m] = f"{g.share_hit_at_1 * 100:.1f}% / {g.share_hit_at_3 * 100:.1f}% / {g.mrr:.3f}"
            rows.append(rec)
        out.append(sec(f"(a) KG alone, given the ticket's true issue: fix hit@1 / hit@3 / MRR ({scope})", md(pd.DataFrame(rows))))
    g = rd("a_kg_alone_group_target")
    rows = []
    for iss in ["TOTAL"] + S.ISSUES:
        rec = {"issue": SHORT[iss]}
        for m in g["method"].unique():
            r = g[(g["method"] == m) & (g["issue"] == iss)].iloc[0]
            rec[m] = f"{r.share_hit_at_1 * 100:.1f}% / {r.share_hit_at_3 * 100:.1f}% / {r.mrr:.3f}"
        rec["tickets with a group"] = n_(g[(g["issue"] == iss)]["tickets_with_a_group"].iloc[0])
        rows.append(rec)
    out.append(sec("(a) second target, the incident group: hit@1 / hit@3 / MRR (validation tickets with a group)", md(pd.DataFrame(rows))))
    return "\n".join(out)


def b_part() -> str:
    b = rd("b_end_to_end_both_architectures")
    out = []
    for scope in ["all tickets", "without the 15 bulk-closed Freezing tickets"]:
        for top in (3, 1):
            x = b[(b["scope"] == scope) & (b["named_in_top"] == top)]
            rows = []
            for iss in ["TOTAL"] + S.ISSUES:
                rec = {"issue": SHORT[iss]}
                for m in x["method"].unique():
                    g = x[(x["method"] == m) & (x["issue"] == iss)].iloc[0]
                    rec["scorable tickets" if "scorable tickets" not in rec else "_"] = n_(g.scorable_tickets)
                    rec[f"{m}: named"] = n_(g.named_tickets)
                    rec[f"{m}: + fix in top 3"] = f"{n_(g.right_fix_in_top3_tickets)} / {n_(g.right_fix_in_top3_hours)} h"
                    rec[f"{m}: + fix first"] = n_(g.right_fix_in_top1_tickets)
                rec.pop("_", None)
                rows.append(rec)
            out.append(sec(f"(b) End to end, issue named in the top {top} AND the actual fix in the KG's top 3 / first (tickets / hours) ({scope})", md(pd.DataFrame(rows))))
    return "\n".join(out)


def main_part() -> str:
    t = rd("c_main_table")
    rows = []
    for r in t.itertuples():
        base = {"row": r.row, "scorable tickets": n_(r.scorable_tickets)}
        base["named, top 3: tickets"] = ci(r.top3_tickets, r.top3_tickets_lo, r.top3_tickets_hi)
        base["top 3: hours"] = ci(r.top3_hours, r.top3_hours_lo, r.top3_hours_hi)
        base["named, top 1: tickets"] = ci(r.top1_tickets, r.top1_tickets_lo, r.top1_tickets_hi)
        base["top 1: hours"] = ci(r.top1_hours, r.top1_hours_lo, r.top1_hours_hi)
        if "KG" in r.row and not pd.isna(r.right3_top3_tickets):
            base["top 3 + right fix (KG top 3): tickets"] = ci(r.right3_top3_tickets, r.right3_top3_tickets_lo, r.right3_top3_tickets_hi)
            base["hours"] = ci(r.right3_top3_hours, r.right3_top3_hours_lo, r.right3_top3_hours_hi)
            base["top 1 + right fix (KG top 3): tickets"] = ci(r.right3_top1_tickets, r.right3_top1_tickets_lo, r.right3_top1_tickets_hi)
            base["hours "] = ci(r.right3_top1_hours, r.right3_top1_hours_lo, r.right3_top1_hours_hi)
            base["top 3 + fix first: tickets"] = n_(r.right1_top3_tickets)
        rows.append(base)
    out = [sec("(c) THE MAIN TABLE, naming and right fix (validation W32-W36; 1,359 scorable tickets, 108,181 hours; 95% interval from 1,000 resamples of PCs)", md(pd.DataFrame(rows).fillna("")))]
    rows = []
    for r in t.itertuples():
        rec = {"row": r.row}
        for pct in (1, 5):
            g = lambda k: getattr(r, f"alerts_{pct}pct_{k}")
            rec[f"{pct}%: alerts"] = n_(g("alerts"))
            rec[f"{pct}%: tickets caught"] = ci(g("tickets_caught"), g("tickets_caught_lo"), g("tickets_caught_hi"))
            rec[f"{pct}%: hours caught"] = ci(g("hours_caught"), g("hours_caught_lo"), g("hours_caught_hi"))
            rec[f"{pct}%: median days of warning"] = n_(g("median_days_of_warning"), 1)
            if "KG" in r.row and not pd.isna(g("right_fix_tickets")):
                rec[f"{pct}%: caught with the right fix in the KG's top 3"] = ci(g("right_fix_tickets"), g("right_fix_tickets_lo"), g("right_fix_tickets_hi"))
                rec[f"{pct}%: hours with the right fix"] = ci(g("right_fix_hours"), g("right_fix_hours_lo"), g("right_fix_hours_hi"))
        rows.append(rec)
    out.append(sec("(c) THE MAIN TABLE, alerts on the whole fleet (weekly Saturday, one fleet list, 7-day window; 1,127 tickets opened 9 Aug - 6 Sep; 1% and 5% of the scorable PCs per week)", md(pd.DataFrame(rows).fillna(""))))
    return "\n".join(out)


def examples_part() -> str:
    e = rd("d_example_alerts")
    e["actual_fix_in_top_3"] = e["actual_fix_in_top_3"].map({True: "yes", False: "no"})
    e["actual_fix_was_first"] = e["actual_fix_was_first"].map({True: "yes", False: "no"})
    e["pc_had_earlier_tickets"] = e["pc_had_earlier_tickets"].map({True: "yes", False: "no"})
    d = rd("date_test")
    d["days_between_latest_and_alert_day"] = d["days_between_latest_and_alert_day"].round(2)
    out = [sec("(d) Five example alerts (caught alerts of the F3 list of mixed_v2 at 1%: one for each issue first, then the next best with a different answer; no identifiers)", md(e)),
           sec("Date test: the graph of an alert Saturday holds only tickets resolved before it", md(d))]
    return "\n".join(out)


def build() -> str:
    parts = ["# Tables of kg_v1 (validation W32-W36)\n", "Company data only; counts, hours, shares and group words. Intervals: 95%, 1,000 resamples of PCs.\n", step0(), vector_part(), graph_part(), fix_part(), b_part(), main_part(), examples_part()]
    text = "\n".join(parts)
    (S.report_dir() / "tables.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    print(len(build()))
