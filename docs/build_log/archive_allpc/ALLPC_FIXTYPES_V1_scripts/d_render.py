"""ALLPC_FIXTYPES_V1, script d: renders docs/build_log/ALLPC_FIXTYPES_V1.md and reports/allpc_fixtypes_v1/tables.md from the CSV files of scripts b and c. Reads only reports/allpc_fixtypes_v1/*.csv.

Run: .venv/bin/python -I docs/build_log/ALLPC_FIXTYPES_V1_scripts/d_render.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "reports" / "allpc_fixtypes_v1"
LAB = pd.read_csv(ROOT / "reports" / "kg_v2" / "fixtypes_labels.csv")[["name", "words"]]
WORDS = dict(zip(LAB["name"], LAB["words"].fillna("")))
SHORT = {"Slow / unresponsive": "Slow", "Driver reinstall": "Driver", "Component failure": "Component", "Windows OS issue": "Windows OS", "Wi-Fi": "Wi-Fi", "Freezing / hanging": "Freezing",
         "Disk space / storage": "Disk", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Battery / charger": "Battery", "Network connectivity": "Network"}
ISSUES = list(SHORT)
BL = ["history W05-W21", "development W22-W37", "test W38-W42"]
GEN_WORDS = {"FT01": "closing phrase 'resolved'", "FT17": "closing phrase 'caller closed'", "FT42": "closing phrase 'parent closed resolved' (closed with a parent ticket)",
             "FT44": "closing phrase 'provided resolved'", "FT47": "closing phrase 'customer non' (customer did not reply)", "FT48": "closing phrase 'resolved' (second, small type)",
             "FT07": "survey template (positive / negative opinion; also serial and battery words)", "FT49": "survey template (opinion of the technician)", "FT50": "survey template (feedback, delete, appreciate)"}


def n(x):
    return "" if pd.isna(x) else f"{int(round(x)):,}"


def p(x, d=1):
    return "" if pd.isna(x) else f"{100 * x:.{d}f}%"


def h1(x):
    return "" if pd.isna(x) else f"{x:,.1f}"


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def table1() -> str:
    T = pd.read_csv(R / "table1_funnel.csv")
    rows = []
    for step in T["step"].drop_duplicates():
        if step.startswith("side: close note present"):
            continue
        r = {"step": step}
        for b in BL:
            x = T[(T.step == step) & (T.block == b)].iloc[0]
            r[f"{b[:4] if b.startswith('test') else b.split()[0]} tickets"] = n(x.tickets)
            r[f"{b.split()[0]} hours"] = n(x.hours)
            r[f"{b.split()[0]} median h"] = h1(x.median_hours)
        rows.append(r)
    df = pd.DataFrame(rows)
    fx = df[~df["step"].str.startswith(("T", "side: team"))]
    tm = df[df["step"].str.startswith(("T", "side: team"))]
    return "### Fix label\n\n" + md(fx) + "\n\n### Support team\n\n" + md(tm)


def table2a() -> str:
    T = pd.read_csv(R / "table2_per_fix_type.csv")
    rows = []
    for nm in T["name"].drop_duplicates():
        r = {"type": nm, "words": WORDS[nm], "generic / survey": ("yes: " + GEN_WORDS[nm]) if nm in GEN_WORDS else ""}
        for b in BL:
            x = T[(T.name == nm) & (T.block == b)].iloc[0]
            k = b.split()[0]
            r[f"{k} tickets"], r[f"{k} hours"], r[f"{k} median h"] = n(x.tickets), n(x.hours), h1(x.median_hours)
        rows.append(r)
    return md(pd.DataFrame(rows))


def table2b() -> str:
    T = pd.read_csv(R / "table2_per_fix_type.csv")
    rows = []
    for nm in T["name"].drop_duplicates():
        r = {"type": nm, "words": WORDS[nm], "generic": "yes" if nm in GEN_WORDS else ""}
        for b in BL[:2]:
            x = T[(T.name == nm) & (T.block == b)].iloc[0]
            k = b.split()[0]
            r[f"{k} share of assigned"] = p(x.share_of_assigned)
            r[f"{k} share of usable"] = "" if nm in GEN_WORDS else p(x.share_of_usable)
        x = T[(T.name == nm) & (T.block.str.startswith("W05-W37"))].iloc[0]
        r["top 3 issues, W05-W37 pooled"] = "; ".join(f"{SHORT[x[f'issue{k}']]} {p(x[f'issue{k}_share'], 0)}" for k in (1, 2, 3) if isinstance(x[f"issue{k}"], str) and x[f"issue{k}"])
        r["tickets W05-W37"] = n(x.tickets)
        rows.append(r)
    return md(pd.DataFrame(rows))


def table3(kind: str) -> str:
    S = pd.read_csv(R / "table3_spread_per_issue.csv")
    S = S[S.target == kind]
    rows = []
    for iss in ISSUES + ["ALL 11 ISSUES"]:
        r = {"issue": SHORT.get(iss, iss)}
        for b in BL:
            x = S[(S.issue == iss) & (S.block == b)].iloc[0]
            k = b.split()[0]
            if b.startswith("test"):
                r[f"{k}: tickets with label"] = f"{n(x.tickets_with_label)} of {n(x.issue_tickets)}"
            else:
                r[f"{k}: tickets with label"] = f"{n(x.tickets_with_label)} of {n(x.issue_tickets)}"
                r[f"{k}: distinct"] = n(x.distinct)
                r[f"{k}: top 1"], r[f"{k}: top 3"], r[f"{k}: top 5"] = p(x.top1_share), p(x.top3_share), p(x.top5_share)
        rows.append(r)
    return md(pd.DataFrame(rows))


def table3_top(kind: str, block: str) -> str:
    T = pd.read_csv(R / "table3_top5_per_issue.csv")
    T = T[(T.target == kind) & (T.block == block)]
    rows = []
    for iss in ISSUES + ["ALL 11 ISSUES"]:
        r = {"issue": SHORT.get(iss, iss)}
        for k in range(1, 6):
            x = T[(T.issue == iss) & (T["rank"] == k)]
            if len(x):
                x = x.iloc[0]
                r[f"#{k}"] = f"{x.label} - {p(x.share)} ({n(x.tickets)} t, {n(x.hours)} h, median {h1(x.median_hours)} h)"
            else:
                r[f"#{k}"] = ""
        rows.append(r)
    return md(pd.DataFrame(rows))


METH = ["B1", "B3", "LTRNOPR", "LTR", "TRI"]
MN = {"B1": "issue popularity", "B3": "PC's own history", "LTRNOPR": "ranker, no graph score", "LTR": "ranker, with graph score", "TRI": "stage-2 triage"}


def table4(kind: str, gk: str, e2e: bool) -> str:
    D = pd.read_csv(R / "table4_validation_windows_round.csv")
    D = D[(D.target == kind) & (D.group_kind.isin(["all", gk] if gk == "issue" else [gk]))]
    rows = []
    for g in D["group"].drop_duplicates():
        x0 = D[(D.group == g) & (D.method == "B1")].iloc[0]
        gl = SHORT.get(g, g)
        if gk == "fix type":
            gl = f"{g} {WORDS.get(g, '')}"
        r = {"group": gl}
        if e2e:
            r["scorable tickets (hours)"] = f"{n(x0.scorable_tickets)} ({n(x0.hours_scorable)} h)"
            r["named in top 3 (hours)"] = f"{n(x0.named_top3)} ({n(x0.hours_named_top3)} h)"
        else:
            r["tickets"] = n(x0.tickets)
        for m in METH:
            x = D[(D.group == g) & (D.method == m)].iloc[0]
            r[MN[m]] = f"{n(x.named_top3_right_top3)} ({n(x.hours_right_top3)} h)" if e2e else f"{100 * x.hit_at_1:.1f} / {100 * x.hit_at_3:.1f}"
        rows.append(r)
    return md(pd.DataFrame(rows))


def main():
    t5 = pd.read_csv(R / "table5_inputs.csv")
    a_h = t5[(t5.issue == "ALL 11 ISSUES") & (t5.block == "history W05-W21")].iloc[0]
    a_d = t5[(t5.issue == "ALL 11 ISSUES") & (t5.block == "development W22-W37")].iloc[0]
    S = pd.read_csv(R / "table3_spread_per_issue.csv")
    sf = S[(S.target == "fixtype") & (S.block == BL[1])]
    st = S[(S.target == "team") & (S.block == BL[1])]
    allf, allt = sf[sf.issue == "ALL 11 ISSUES"].iloc[0], st[st.issue == "ALL 11 ISSUES"].iloc[0]
    sfi, sti = sf[sf.issue != "ALL 11 ISSUES"], st[st.issue != "ALL 11 ISSUES"]
    D = pd.read_csv(R / "table4_validation_windows_round.csv")
    g = lambda kind, m, col: float(D[(D.target == kind) & (D.group == "TOTAL") & (D.method == m)].iloc[0][col])
    T2 = pd.read_csv(R / "table2_per_fix_type.csv")
    gen_d = T2[(T2.block == BL[1]) & T2["generic"].notna()]
    tickets_d = int(a_d.tickets)
    nodict = int(a_d.with_note - a_d.with_dict_note)
    s5 = f"""1. **An issue is known for every ticket; a fix is known for about 7 in 10.** In development W22-W37, {n(a_d.tickets)} tickets fall under the 11 issues and all of them have an issue (that is how they were picked) and a team. Only {n(a_d.usable_fix)} ({p(a_d.usable_fix / tickets_d)}) have a usable fix label: {n(tickets_d - a_d.with_note)} ({p((tickets_d - a_d.with_note) / tickets_d)}) have no close note, {nodict} more have a note with no dictionary word, and {n(a_d.generic_or_survey)} ({p(a_d.generic_or_survey / a_d.with_dict_note)} of the typed ones) fall in one of the 9 generic or survey types (a closing phrase such as "resolved" or "caller closed", or a survey template). In history W05-W21 the usable share is {p(a_h.usable_fix / a_h.tickets)}.
2. **The fixes that are named are spread thin.** There are 41 usable fix types in all; over the 11 issues together the most common type holds only {p(allf.top1_share)} of the usable labels, the top 3 {p(allf.top3_share)}, the top 5 {p(allf.top5_share)}. Inside one issue the picture depends on the issue: the most common fix type holds {p(sfi.top1_share.min())} (Slow / unresponsive, {sfi[sfi.issue == 'Slow / unresponsive'].iloc[0].distinct:.0f} distinct types) to {p(sfi.top1_share.max())} (Battery / charger) of the usable labels, and the top 3 hold {p(sfi.top3_share.min())} to {p(sfi.top3_share.max())} (median {p(sfi.top3_share.median())}); {int(sfi.distinct.min())} to {int(sfi.distinct.max())} distinct types are seen per issue. Slow / unresponsive is by far the largest issue ({n(sfi[sfi.issue == 'Slow / unresponsive'].iloc[0].tickets_with_label)} usable labels) and has the flattest spread (top 3 = {p(sfi[sfi.issue == 'Slow / unresponsive'].iloc[0].top3_share)}). Once the issue is known, naming the fix is a choice among 19-36 types, with a leading type that is right in 7% (Slow) to 66% (Battery) of the cases; naming the issue is a choice among 10 or 11.
3. **The team is easier to fill but not easy.** All {n(a_d.team_filled)} tickets have an assignment group, and {p(a_d.usable_team / tickets_d)} sit in a team with 30+ tickets. Over the 11 issues there are {n(allt.distinct)} teams in development, the biggest holds {p(allt.top1_share)}, the top 3 {p(allt.top3_share)}, the top 5 {p(allt.top5_share)}; per issue the top 3 teams hold {p(sti.top3_share.min())} (Component failure) to {p(sti.top3_share.max())} (Windows OS issue). The store keeps only the final group, so a hand-over cannot be counted (KG_V2).
4. **The close notes that exist are often not about the fix.** {n(a_d.generic_or_survey)} development tickets ({p(a_d.generic_or_survey / a_d.with_dict_note)} of the typed; history {n(a_h.generic_or_survey)} of {n(a_h.with_dict_note)}, test 549 of 1,945) sit in the 9 generic or survey types, and the share grows from week to week: the biggest, "resolved" (FT01), holds {n(T2[(T2['name'] == 'FT01') & (T2.block == BL[0])].iloc[0].tickets)} tickets in history, {n(gen_d[gen_d['name'] == 'FT01'].iloc[0].tickets)} in development and {n(T2[(T2['name'] == 'FT01') & (T2.block == BL[2])].iloc[0].tickets)} in test, with a median of {h1(gen_d[gen_d['name'] == 'FT01'].iloc[0].median_hours)} hours in development (closed at once). "Parent closed resolved" (FT42) and "caller closed" (FT17) hold tickets with medians of {h1(gen_d[gen_d['name'] == 'FT42'].iloc[0].median_hours)} and {h1(gen_d[gen_d['name'] == 'FT17'].iloc[0].median_hours)} hours. The tickets without a usable fix label are {p(1 - a_h.usable_fix / a_h.tickets)} of the history tickets but {p(a_h.hours_no_usable_fix / (a_h.hours_no_usable_fix + a_h.hours_usable_fix))} of its hours (median {h1(a_h.median_hours_no_usable_fix)} hours against {h1(a_h.median_hours_usable_fix)}); in development they are {p(1 - a_d.usable_fix / tickets_d)} of the tickets and {p(a_d.hours_no_usable_fix / (a_d.hours_no_usable_fix + a_d.hours_usable_fix))} of the hours (medians {h1(a_d.median_hours_no_usable_fix)} and {h1(a_d.median_hours_usable_fix)}). So in history the long tickets are the ones without a usable fix; in development the missing labels are mostly quick closures.
5. **The result in the Windows round (table 4, W32-W36).** Given the true issue, the best of the methods that need no ticket text names the right fix type in its top 3 for {p(g('fixtype', 'LTR', 'hit_at_3'))} of {n(g('fixtype', 'LTR', 'tickets'))} tickets (first place {p(g('fixtype', 'LTR', 'hit_at_1'))}); the team in {p(g('team', 'LTR', 'hit_at_3'))} of {n(g('team', 'LTR', 'tickets'))} (first place {p(g('team', 'LTR', 'hit_at_1'))}). The step-21 count for naming the issue at all was 1,158 of 1,359 scorable tickets in the top 3 (85%). Stage-2 triage, which reads the ticket text when the ticket opens, gets the fix type in its top 3 for {p(g('fixtype', 'TRI', 'hit_at_3'))} and the team for {p(g('team', 'TRI', 'hit_at_3'))}: what the ticket says is far better than anything the PC and its history say. It only exists once the ticket is open, so it is no early warning, and its text could hold hints written late; IMPROVE_V2's check on all P validation tickets (not only these) gives the same hit@3 within 0.5 points on the 93% of tickets whose text has no resolution-phase word (fix 0.840 against 0.843).
"""
    head = Path(__file__).resolve().parent / "intro.md"
    intro = head.read_text() if head.exists() else ""
    parts = [
        ("## Table 1. Fix-label funnel and support-team funnel (tickets, hours = resolved minus opened summed, median hours over tickets with hours)", table1()),
        ("## Table 2a. Per fix type: tickets, hours, median hours per block (the 50 types; the 9 generic or survey types are marked)", table2a()),
        ("## Table 2b. Per fix type: share and the issues it falls under most (tests W38-W42: counts only, so no shares)", table2b()),
        ("## Table 3a. Per issue: how spread are the fix types (usable labels only; top 1 / 3 / 5 = share of the issue's usable labels held by the 1 / 3 / 5 most common types)", table3("fixtype")),
        ("## Table 3b. Per issue, development W22-W37: the 5 most common fix types (share of the issue's usable labels, tickets, hours, median hours)", table3_top("fixtype", BL[1])),
        ("## Table 3c. Per issue, history W05-W21: the 5 most common fix types", table3_top("fixtype", BL[0])),
        ("## Table 3d. Per issue: how spread are the support teams (every ticket has a team)", table3("team")),
        ("## Table 3e. Per issue, development W22-W37: the 5 most common teams", table3_top("team", BL[1])),
        ("## Table 3f. Per issue, history W05-W21: the 5 most common teams", table3_top("team", BL[0])),
        ("## Table 4a. WINDOWS ROUND, validation W32-W36: fix type given the true issue, hit@1 / hit@3 in %, per issue", table4("fixtype", "issue", False)),
        ("## Table 4b. WINDOWS ROUND: fix type, tickets named in the top 3 by direct A4 whose right fix is in the method's top 3 (tickets, hours), per issue", table4("fixtype", "issue", True)),
        ("## Table 4c. WINDOWS ROUND: fix type, hit@1 / hit@3 in %, the 15 fix types with most validation tickets (grouped by the true type)", table4("fixtype", "fix type", False)),
        ("## Table 4d. WINDOWS ROUND: fix type, right fix in the top 3 among the tickets named in the top 3 (tickets, hours), the 15 fix types", table4("fixtype", "fix type", True)),
        ("## Table 4e. WINDOWS ROUND: support team given the true issue, hit@1 / hit@3 in %, per issue", table4("team", "issue", False)),
        ("## Table 4f. WINDOWS ROUND: team, right team in the top 3 among the tickets named in the top 3 (tickets, hours), per issue", table4("team", "issue", True)),
        ("## Table 4g. WINDOWS ROUND: team, hit@1 / hit@3 in %, the 15 fix types with most validation tickets with a team", table4("team", "fix type", False)),
        ("## Table 4h. WINDOWS ROUND: team, right team in the top 3 among the tickets named in the top 3 (tickets, hours), the 15 fix types", table4("team", "fix type", True)),
        ("## Table 5. Why fixes are harder than issues, in plain words", s5),
    ]
    body = "\n\n".join(f"{h}\n\n{b}" for h, b in parts)
    (R / "tables.md").write_text(body + "\n")
    (ROOT / "docs" / "build_log" / "ALLPC_FIXTYPES_V1.md").write_text(intro + "\n" + body + "\n")
    print("rendered", len(body))


if __name__ == "__main__":
    main()
