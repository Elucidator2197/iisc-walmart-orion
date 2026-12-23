"""Step 21-P part 2: three predicted validation tickets (Disk, Driver, Slow) written as reports/figures_data/val/case_studies.md. Saved results only (the dashboard lists cache, ticket tables,
kg_v2 labels); one light read of the daily readings of three PCs. No PC name, serial, user, ticket number or ticket text is written: a case is described by week, share of the fleet list and numbers.

Selection rule (fixed before looking at the cases): among the tickets caught by the 1% list of a validation Saturday whose first ticket in the window is of the alert issue, has a recorded fix type
and team, was opened 2 or more days after the Saturday, and where one of the top 3 reasons is a daily reading, take the one with the best rank on the list.
"""
from __future__ import annotations

import json
import sys

import duckdb
import numpy as np
import pandas as pd

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

OUT = S.REP / "figures_data" / "val" / "case_studies.md"
ISSUES_WANTED = [4, 5, 0]                          # Disk, Driver, Slow
L = pd.read_parquet(S.CACHE / "lists.parquet")
lab = json.loads((S.CACHE / "labels.json").read_text())
fixes = {d["id"]: d for d in lab["fix_labels"]}
teams = lab["teams"]
sat_n = pd.read_parquet(S.CACHE / "saturdays.parquet").set_index("day")["scored_pcs"]

from ew.direct_daily import features as F
plan = F.Plan(gap=1)

P, order = BC.load_population()
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "assignment_group"])
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
fix_of, team_of = dict(zip(asg["tk"], asg["fixtype"])), dict(zip(kgt["tk"], kgt["assignment_group"]))
team_ix = {t: i for i, t in enumerate(teams)}

cand = L[L["in_W"] & L["o_caught"] & (L["o_issue"] == L["issue"]) & (L["o_days"] >= 2)].copy()


def reading_reason(r):
    for k in (1, 2, 3):
        n = r[f"r{k}_input"]
        if n in plan.src:
            return k, n
    return None, None


cases = []
for iss in ISSUES_WANTED:
    c = cand[cand["issue"] == iss].sort_values(["rank", "day"])
    print(f"{S.SHORT[iss]}: {len(c)} caught 1%-list tickets of the alert issue with 2+ days of warning", file=sys.stderr)
    found = None
    for _, r in c.iterrows():
        k, name = reading_reason(r)
        if k is None:
            continue
        s, pc = r["day"], r["pc_key"]
        t = P[(P["pc"] == pc) & P["any_target"] & P[f"t{iss}"].astype(bool) & (P["sat"] == s)].sort_values("opened")
        if not len(t):
            continue
        tk = t.iloc[0]["tk"]
        fx, tm = fix_of.get(tk), team_of.get(tk)
        if fx is None or pd.isna(fx) or int(fx) < 0 or tm is None or pd.isna(tm) or tm not in team_ix:
            continue
        found = (r, k, name, int(fx), team_ix[tm], t.iloc[0])
        break
    if found is None:
        print(f"no case for {S.SHORT[iss]}", file=sys.stderr)
        continue
    cases.append(found)

# daily values of the main reading, 43 days ending the day before the Saturday
con = duckdb.connect()
con.execute(f"SET memory_limit='2GB'; SET threads=1; SET temp_directory='{S.RES / 'direct_daily_v1' / '_tmp'}'")
series = []
for r, k, name, fx, tm, tk in cases:
    s = r["day"]
    A = F.load_arrays(con, plan, np.array([r["pc_key"]], dtype=object), s - pd.Timedelta(days=43), s - pd.Timedelta(days=1))
    sn, col, stat = plan.src[name]
    series.append((sn, col, A[sn][0, :, plan.cols[sn].index(col)]))


def words(r, k):
    v, fl, yn = r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"])
    m = r[f"r{k}_meaning"]
    if yn:
        return f"{m}: this PC {'yes' if v >= 0.5 else 'no'}; share of the fleet with it {100 * fl:.0f}%"
    return f"{m}: this PC {v:.3g}; fleet median {fl:.3g}"


def fixtxt(i):
    return fixes[int(i)]["name"]                      # the fix type code only: the cluster keywords come from close notes and are not copied into reports


lines = ["# Three predicted validation tickets (case studies)", "",
         "Validation Saturdays W32-W36, direct A4, the 1% list (one weekly list for the whole fleet). Aggregates and plain words only: no PC name, serial, user, ticket number or ticket text. "
         "Selection rule: of the tickets caught by the 1% list whose first ticket in the week is of the alert issue, with a recorded fix type and team, opened 2 or more days after the Saturday and with a daily reading among the top 3 reasons, "
         "the one with the best list position (fixed before looking at the cases). \"Likely fix\" and \"team\" are method B3 of the knowledge-graph comparison (the PC's own last fix, else the hardware model's most common); the learned ranker "
         "(best method) was not saved per alert. Fix types are shown by their code (clusters of close notes; the cluster keywords are not copied here). Reasons are the three inputs that pushed the chance up most (SHAP).", ""]
for n, ((r, k, name, fx, tm, tk), (sn, col, vals)) in enumerate(zip(cases, series), 1):
    s = r["day"]
    pos = 100.0 * r["rank"] / sat_n[s]
    fx_list = [int(r[f"fx_b3_{j}"]) for j in (1, 2, 3)]
    tm_list = [int(r[f"tm_b3_{j}"]) for j in (1, 2, 3)]
    lines += [f"## Case {n}: {S.ISSUES[int(r['issue'])]}", "",
              f"- Week: W{S.WEEK_OF[s]} (alert Saturday {s.date()}). The PC ranked in the top {pos:.2f}% of the fleet that week (the 1% list holds the top 1%), calibrated chance {float(r['score']):.1%} for this issue.",
              f"- Days of warning: the ticket was opened {int(r['o_days'])} days after the alert Saturday"
              + (f" and took {float(r['o_hours']):.1f} hours to resolve." if not np.isnan(r["o_hours"]) else " (no resolved time)."),
              "- Top 3 reasons:"] + [f"  {j}. {words(r, j)}" for j in (1, 2, 3)]
    ok = np.isfinite(vals)
    lines += ["", f"- Main reading: {r[f'r{k}_meaning']} (daily values, 43 days ending the day before the Saturday, oldest first; \"-\" = no reading that day; fleet median of the summary {r[f'r{k}_fleet']:.3g}):", "",
              "  " + " ".join("-" if not np.isfinite(v) else f"{v:.3g}" for v in vals), "",
              f"  ({int(ok.sum())} of 43 days have a reading; first {vals[ok][0]:.3g}, last {vals[ok][-1]:.3g}, lowest {vals[ok].min():.3g}, highest {vals[ok].max():.3g}.)" if ok.any() else "  (no reading in the window)", "",
              f"- Likely fix (top 3): {'; '.join(fixtxt(i) for i in fx_list)}. Recorded fix type: {fixtxt(fx)} -> " + ("right as the first choice." if fx_list[0] == fx else "in the top 3, not first." if fx in fx_list else "not in the top 3."),
              f"- Team (top 3): {'; '.join(teams[i].strip() for i in tm_list)}. Recorded team: {teams[tm].strip()} -> " + ("the right team was FIRST." if tm_list[0] == tm else "the right team was in the top 3 but not first." if tm in tm_list else "the right team was NOT in the top 3."), ""]
OUT.write_text("\n".join(lines))
print(f"wrote {OUT}")
