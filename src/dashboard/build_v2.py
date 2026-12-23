"""Step 21-D: version 2 of the Results page and of the alert list (Main) of the static dashboard. New file; src/dashboard/build.py and reports/dashboard/W36 are not touched.

    PYTHONPATH=src nice -n 19 python -m dashboard.build_v2 --week W36      # reports/dashboard/v2/

Results v2: the fix / team panel reads the saved rows of thesis Table 4.5 (reports/kg_final/table_4_5_given_true_issue.csv: GraphH, 41 fix types, given the true issue, window [S, S+7)) for
B1, B3 and the learned ranker with the graph (LTRH), and reports/improve_v2/i1_validation_hit_rates.csv for the triage row. No value is typed here: the numbers in EXPECTED are only a check,
and the build stops (nothing is written) when a value read from a file differs from them. Dates, months and calendar-week numbers appear nowhere: weeks are counted from the first training week (week 1).
Main v2: the "Likely fix" column and the CSV show the cleaned fix-type names of thesis Table 3.7 (build.FIX_NAMES) instead of FT codes; the nine generic types, which have no cleaned name, are skipped: each row shows the first non-generic fix type among its top 3 (the saved per-alert LTRH outputs do not exist for the list: results/kgh_v1/scores/LTRH_*_V.npy hold 1,641 ticket queries, 41 of the 14,451 list rows), or NO_FIX when none of the 3 is specific. Column label FIX_LABEL.
Fleet and PC pages are copied unchanged from reports/dashboard/<week>/ so that the links of the top bar work.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path
from typing import List, Optional

import pandas as pd

from dashboard import build as B

ROOT = B.ROOT
MIN_FREE_GB = 14.0
T45 = ROOT / "reports" / "kg_final" / "table_4_5_given_true_issue.csv"
T48 = ROOT / "reports" / "kg_final" / "table_4_8_ranker_at_alert_time.csv"
TRI = ROOT / "reports" / "improve_v2" / "i1_validation_hit_rates.csv"
NO_FIX = "No specific fix"
FIX_LABEL = "Likely fix (PC's last fix, else model)"
# (stage name shown, how it is read, expected fix %, expected team %): the expected values only check what the files hold
STAGES = [("Most common fix for the issue (B1)", "B1", 36.5, 46.3),
          ("PC's own last fix, else model (B3)", "B3", 50.7, 71.6),
          ("Learned ranker with the graph", "LTRH", 55.1, 74.9),
          ("Triage when the ticket opens", "TRIAGE", 82.0, 91.9)]
DATE_RES = [re.compile(r"\b(january|february|march|april|june|july|august|september|october|november|december)\b", re.I),
            re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)\b\.?\s*\d", re.I), re.compile(r"\b\d{1,2}\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)\b", re.I),
            re.compile(r"\b20\d\d\b"), re.compile(r"\bW\d{2}\b"), re.compile(r"\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b"), re.compile(r"\bISO\b")]


def fix_display(D: "B.Data") -> List[str]:
    """Cleaned names of the 50 fix types (a generic type is never shown), plus one entry for a row without a specific fix."""
    return [B.FIX_NAMES.get(c, "") for c in D.fixes] + [NO_FIX]


def first_specific(D: "B.Data") -> pd.Series:
    """Per list row: index of the first non-generic fix type among the top 3 of method B3 (fx_b3_1..3), or len(D.fixes) (= NO_FIX) when there is none."""
    none = len(D.fixes)
    out = []
    for r in zip(D.L["fx_b3_1"], D.L["fx_b3_2"], D.L["fx_b3_3"]):
        out.append(next((int(i) for i in r if D.fixes[int(i)] in B.FIX_NAMES), none))
    return pd.Series(out, index=D.L.index)


def stage_values():
    """The four stages of the fix / team panel, read from the saved files. Returns (rows, sources, nfix, nteam)."""
    t = pd.read_csv(T45)
    t = t[(t["issue"] == "TOTAL") & (t["measure"] == "hit_at_3")]
    tri = pd.read_csv(TRI)
    tri = tri[(tri["model"] == "stack_lgbm") & tri["tickets"].astype(str).str.startswith("8 issues")]
    rows, src, counts = [], [], {"fix": set(), "team": set()}
    for name, how, ef, et in STAGES:
        vals = {}
        for tg, tkey, tname, exp in (("fix", "right fix type", "fix", ef), ("team", "right team", "team", et)):
            if how == "TRIAGE":
                r = tri[tri["target"] == tname]
                assert len(r) == 1, f"triage row for {tname}: {len(r)} rows in {TRI.name}"
                v, n, f = float(r["hit_at_3"].iloc[0]), int(r["n_tickets"].iloc[0]), "reports/improve_v2/i1_validation_hit_rates.csv"
                sel = f"model=stack_lgbm, tickets='8 issues (the step-21 ticket set)', target={tname}, column hit_at_3"
            else:
                r = t[(t["target"] == tkey) & (t["method"] == how)]
                assert len(r) == 1, f"{how} {tkey}: {len(r)} rows in {T45.name}"
                v, n, f = float(r["value"].iloc[0]), int(r["tickets"].iloc[0]), "reports/kg_final/table_4_5_given_true_issue.csv"
                sel = f"target={tkey}, method={how}, issue=TOTAL, measure=hit_at_3, column value"
            vals[tg] = 100 * v
            counts[tg].add(n)
            src.append({"stage": name, "target": tg, "value_pct_1dp": round(100 * v, 1), "expected_pct": exp, "tickets": n, "file": f, "rows_read": sel})
        rows.append((name, vals["fix"], vals["team"]))
    bad = [s for s in src if abs(s["value_pct_1dp"] - s["expected_pct"]) > 1e-9]
    if bad:
        raise SystemExit("STOP: a value read from the files differs from the expected list:\n" + "\n".join(f"  {s['stage']} / {s['target']}: file {s['file']} gives {s['value_pct_1dp']}, expected {s['expected_pct']}" for s in bad))
    assert len(counts["fix"]) == 1 and len(counts["team"]) == 1, f"ticket counts differ between stages: {counts}"
    return rows, src, counts["fix"].pop(), counts["team"].pop()


def build_results_v2(D: "B.Data", week_label: str, stages, nfix: int, nteam: int, weeks_txt: str) -> str:
    nm = D.nrow("direct")
    d = {s: D.lrow("direct", s) for s in (0.1, 0.25, 1.0, 5.0)}
    tri = pd.read_csv(TRI)
    tri_t = tri[(tri.model == "stack_lgbm") & tri.tickets.str.startswith("8 issues") & (tri.target == "team")].iloc[0]
    rk_t = pd.read_csv(T48).query("target == 'right team' and method == 'LTRH'").iloc[0]
    ltrh_fix = next(f for n, f, _ in stages if n.startswith("Learned ranker"))
    tl = B.tiles([
        B.tile("Right issue in top 3", B.pct(nm.top3_pct), f"{int(nm.top3_tickets):,} of {int(nm.tickets):,} tickets", True),
        B.tile("Tickets predicted, 1% list", B.pct(d[1.0].pct_of_base, 1), f"{int(d[1.0].tickets_predicted)} of {int(nm.tickets):,} · {d[1.0].pct_of_base / 1.0:.0f}× random"),
        B.tile("Median warning", f"{d[1.0].median_days_warning:g} days", "before the ticket is raised"),
        B.tile("Right fix in top 3, learned ranker with graph", B.pct(ltrh_fix), f"{nfix:,} tickets with a known fix type, given the issue"),
        B.tile("Right team first, at triage", B.pct(100 * tri_t.hit_at_1, 1), f"from {100 * rk_t.hit_at_1:.1f}% with the alert-time ranker")])
    mx = d[5.0].pct_of_base
    sizes = ""
    for s, lab in ((0.1, "Top 0.1%"), (0.25, "Top 0.25%"), (1.0, "Top 1%"), (5.0, "Top 5%")):
        r = d[s]
        w = 600 if s == 1.0 else 400
        sizes += (f'<div style="display: grid; grid-template-columns: 84px minmax(0, 1fr) 170px; align-items: center; gap: 12px; font-size: 13px">\n  <span style="font-weight: {w}">{lab}</span>\n'
                  f'  <div style="height: 14px; background: #EFF4FF; border-radius: 4px"><div style="width: {100 * r.pct_of_base / mx:.0f}%; height: 14px; background: {"#1D4ED8" if s == 1.0 else "#93B4F5"}; border-radius: 4px"></div></div>\n'
                  f'  <span style="font-variant-numeric: tabular-nums; font-weight: {w}">{r.pct_of_base:.1f}% · {int(r.tickets_predicted)} · {r.pct_of_base / s:.0f}×</span>\n</div>\n')
    c1 = B.card("List size", "Tickets predicted ahead, by list size", "Share of all tickets · count · times better than a random list", sizes)
    nr = D.naming[(D.naming.method == "direct") & D.naming.group.isin(B.FULL)].copy()
    short = dict(zip(B.FULL, B.ISSUES))
    iss_rows = ""
    for r in nr.sort_values("top3_pct", ascending=False).itertuples():
        iss_rows += B.bar_row(short[r.group], r.top3_pct, f"{r.top3_pct:.0f}% · {int(r.top3_tickets)} of {int(r.tickets)}")
    c2 = B.card("By issue", "Right issue in the top three, by issue", "Readings show the fault building up mainly for Disk and Driver", iss_rows, "; gap: 10px")
    ft = ""
    for name, fx, tmv in stages:
        ft += (f'<div style="display: flex; flex-direction: column; gap: 6px; padding: 8px 0">\n  <span style="font-size: 13px; font-weight: 600">{B.esc(name)}</span>\n'
               f'  <div style="display: grid; grid-template-columns: 44px minmax(0, 1fr) 52px; gap: 10px; align-items: center; font-size: 12px; color: #475569"><span>Fix</span><div style="height: 10px; background: #EFF4FF; border-radius: 5px"><div style="width: {fx:.1f}%; height: 10px; background: #1D4ED8; border-radius: 5px"></div></div><span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{fx:.1f}%</span></div>\n'
               f'  <div style="display: grid; grid-template-columns: 44px minmax(0, 1fr) 52px; gap: 10px; align-items: center; font-size: 12px; color: #475569"><span>Team</span><div style="height: 10px; background: #EFF4FF; border-radius: 5px"><div style="width: {tmv:.1f}%; height: 10px; background: #93B4F5; border-radius: 5px"></div></div><span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{tmv:.1f}%</span></div>\n</div>\n')
    foot = f'<p style="margin: 8px 0 0; font-size: 12px; color: #475569">Out of {nfix:,} tickets with a known fix type and {nteam:,} with a known team, given the issue (validation weeks {weeks_txt}).</p>'
    c3 = B.card("Fix and team", "Right fix and team in the top three", "Each stage adds to the one before", ft + foot, "; gap: 4px")
    cm = D.cmp.set_index(["measure", "unit"])

    def cmp_row(label, dv, mv):
        return (f'<tr style="border-top: 1px solid #E2E8F0"><td style="padding: 10px 0">{B.esc(label)}</td><td style="padding: 10px 8px; font-variant-numeric: tabular-nums; font-weight: 700; color: #1E40AF; text-align: right">{dv:,.0f}</td>'
                f'<td style="padding: 10px 0; font-variant-numeric: tabular-nums; text-align: right; color: #475569">{mv:,.0f}</td></tr>')
    cr = ""
    for lab, key in (("Right issue in top 3", "right issue in top 3"), ("Predicted on the 1% list", "predicted, 1% list"), ("Predicted on the 5% list", "predicted, 5% list")):
        x = cm.loc[(key, "tickets")]
        cr += cmp_row(lab, x.direct, x.mixed)
    for lab, key in (("Hours predicted, 1% list", "predicted, 1% list"), ("Hours predicted, 5% list", "predicted, 5% list")):
        x = cm.loc[(key, "hours")]
        cr += cmp_row(lab, x.direct, x.mixed)
    c4 = (f'<section aria-label="Direct against mixed" style="{B.CARD.replace("gap: 12px", "gap: 8px")}">\n  <div><h2 style="{B.H2}">Direct against mixed design</h2><p style="{B.SUB}">Tickets, validation weeks</p></div>\n'
          '  <table style="width: 100%; border-collapse: collapse; font-size: 14px">\n    <thead><tr style="color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em"><th style="text-align: left; padding: 6px 0; font-weight: 600">Measure</th><th style="text-align: right; padding: 6px 8px; font-weight: 600">Direct</th><th style="text-align: right; padding: 6px 0; font-weight: 600">Mixed</th></tr></thead>\n'
          f'    <tbody>{cr}</tbody>\n  </table>\n</section>')
    yr = D.year.set_index("pct_pcs")
    yl = ""
    for j, (s, lab) in enumerate(((0.25, "Top 0.25%"), (1.0, "Top 1%"), (5.0, "Top 5%"))):
        bold = s == 1.0
        yl += (f'<div style="display: flex; justify-content: space-between; padding: 10px 0; border-top: {"0" if j == 0 else "1px solid #E2E8F0"}; font-size: 14px"><span style="font-weight: {600 if bold else 400}">{lab}</span>'
               f'<span style="font-variant-numeric: tabular-nums; font-weight: 700; color: {"#1E40AF" if bold else "#0B2545"}">{B.nearest50(yr.loc[s, "hours_per_year_52_weeks"]):,.0f} h</span></div>')
    c5 = (f'<section aria-label="Hours" style="{B.CARD.replace("gap: 12px", "gap: 8px")}; grid-column: span 2">\n  <div><h2 style="{B.H2}">Ticket hours predicted ahead, per year</h2><p style="{B.SUB}">If the validation rate holds for 52 weeks</p></div>\n  {yl}\n</section>')
    body = (B.title_row("How well it works", "Measured on five validation weeks that no model was trained on. The test weeks are scored once, with the frozen design.", "Validation weeks · tickets of the eight issues") + "\n" + tl +
            f'\n<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px">\n{c1}\n{c2}\n{c3}\n{c4}\n{c5}\n</div>\n'
            f'<p style="{B.BANNER}">One definition for the issue, list and hours figures: base = scorable tickets of the 8 issues (the PC was scored that Saturday); a ticket is predicted when its PC was on that Saturday\'s list, one of the ticket\'s issues was in the PC\'s top 3, and the ticket opened in the 7 days after the list day. '
            f'Base {int(nm.tickets):,} tickets, {nm.hours:,.0f} hours. Times random = share of tickets predicted divided by share of PCs alerted.</p>')
    return B.page("Results", "How well it works", week_label, body)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--week", default="W36")
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "dashboard" / "v2"))
    a = ap.parse_args(argv)
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < MIN_FREE_GB:
        B.log(f"STOP: free disk {free:.1f} GB under {MIN_FREE_GB:g} GB")
        return 2
    stages, src, nfix, nteam = stage_values()                     # stops here when a value differs from the expected list
    D = B.Data(a)
    wk = f"{min(B.VALIDATION_WEEKS) - B.FIRST_WEEK + 1}-{max(B.VALIDATION_WEEKS) - B.FIRST_WEEK + 1}"
    week_label = f"{'Validation week' if D.week in B.VALIDATION_WEEKS else 'Week'} {D.week_no} · alerts for the next 7 days"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # Main v2: the page of build.py with cleaned fix names
    freq = D.L["model"].value_counts()
    models = {m: i for i, m in enumerate(freq.index)}
    oc = D.week_outcomes()
    status = {int(rk): B.status_of(oc.get(int(ok))) for rk, ok in zip(D.L["rank"], D.L["old_rank"])}
    codes = D.fixes
    first_old = D.L["fx_b3_1"].astype(int)
    D.L["fx_b3_1"] = first_specific(D)                              # the list shows the first specific fix of the top 3; the PC pages keep their top 3
    D.fixes = fix_display(D)
    n_none = int((D.L["fx_b3_1"] == len(codes)).sum())
    n_old_generic = int(sum(1 for i in first_old if codes[int(i)] not in B.FIX_NAMES))
    n_replaced = n_old_generic - n_none
    main_html = B.build_main(D, models, status, week_label, B.N_PC_PAGES)
    old = ">Fix type '+esc(D.fix[r[4]])"
    assert main_html.count(old) == 1, "the fix cell of the alert list was not found in build.build_main"
    main_html = main_html.replace(old, ">'+esc(D.fix[r[4]])")
    assert main_html.count(">Likely fix</th>") == 1, "the Likely fix header was not found in build.build_main"
    main_html = main_html.replace(">Likely fix</th>", f">{B.esc(FIX_LABEL)}</th>")
    pages = {"Main": main_html, "Results": build_results_v2(D, week_label, stages, nfix, nteam, wk)}
    for n, h in pages.items():
        (out / f"{n}.html").write_text(h)
    csv = pd.DataFrame({"list_position": D.L["rank"], "top_1pct": D.L["in_W"], "likely_issue": [B.FULL_SHOWN[i] for i in D.L["issue"]], "chance": D.L["score"].round(5),
                        "likely_fix_pcs_last_fix_else_model": [D.fixes[int(i)] for i in D.L["fx_b3_1"]], "team_first_choice": [D.teams[int(i)] for i in D.L["tm_b3_1"]], "what_happened": [status[int(r)][1] for r in D.L["rank"]]})
    for old_csv in out.glob("alerts_*.csv"):
        old_csv.unlink()
    csv.to_csv(out / f"alerts_week{D.week_no}.csv", index=False)
    pd.DataFrame(src).drop(columns=["expected_pct"]).to_csv(out / "results_v2_sources.csv", index=False)
    # Fleet and PC pages unchanged, so that the links of the top bar work
    base = ROOT / "reports" / "dashboard" / f"W{D.week}"
    n_copy = 0
    for p in list(base.glob("PC*.html")) + [base / "Fleet.html"]:
        if p.exists():
            shutil.copy2(p, out / p.name)
            n_copy += 1
    # checks: no PC key, no operating-system name, no date / month / calendar-week number, no FT code on the two rebuilt pages
    bad = [p.name for p in out.glob("*") if p.is_file() and p.suffix in (".html", ".csv") and (B.KEY_RE.search(p.read_text(errors="ignore")) or B.OS_RE.search(p.read_text(errors="ignore").replace("operating-system", "")))]
    shown = {n: re.sub(r'"rows":\[\[.*?\]\],"reasons"', '"reasons"', h, flags=re.S) for n, h in pages.items()}       # the list positions in the data rows of Main (2000, 2001, ...) are not years
    dated = {n: [m.group(0) for r in DATE_RES for m in r.finditer(h)] for n, h in shown.items()}
    dated = {k: v for k, v in dated.items() if v}
    ft = {n: len(re.findall(r"\bFT\d\d\b", h)) for n, h in pages.items()}
    B.log(f"v2 -> {out}: Main, Results, alerts_week{D.week_no}.csv, results_v2_sources.csv, {n_copy} copied pages; top fix generic in the cache: {n_old_generic:,} of {len(D.L):,} rows; replaced by a specific fix of the top 3: {n_replaced:,}; no specific fix in the top 3: {n_none:,}")
    B.log(f"privacy/OS scan: {bad or 'clean'}; date/month/calendar-week matches: {dated or 'none'}; FT codes left in Main/Results html: {ft}")
    return 1 if (bad or dated) else 0


if __name__ == "__main__":
    sys.exit(main())
