"""Step 21-D3: Main page v3, the week-15 1% alert list with the fix type and team of the learned ranker on the history-only graph (LTRH), read from the saved per-alert results
results/kgh_v1/alerts_w15/alerts_w15_ltrh_top3.parquet (written by dashboard.ltrh_alerts). New file; build.py and build_v2.py are not edited.

    PYTHONPATH=src nice -n 19 python -m dashboard.build_v3 --week W36        # reports/dashboard/v2/Main_v3.html

Fix types are shown with the cleaned names of thesis Table 3.7 (build.FIX_NAMES); teams as the masked "Team <letter>" of build.py. An alert whose PC is not a node of the knowledge-graph world (no ticket of the eight
issues in the study data) has no ranker result and shows NOT_SCORED. Only the 1% list is shown. Also written: alerts_week15_v3.csv and alerts_w15_top_fix_by_issue.csv (the five most common top fix types per issue).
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
from dashboard import build_v2 as V2

ROOT = B.ROOT
RES = ROOT / "results" / "kgh_v1" / "alerts_w15"
NOT_SCORED = "Not scored: no ticket history"
HOW = ("    <li>For each alert, the knowledge graph built only from tickets resolved before that Saturday is searched with the PC and the alert's issue. Its PageRank, the most common fixes for the issue, "
       "for the hardware model and the PC's own last fix are the inputs of a learned ranker (LightGBM LambdaRank, trained on training-week tickets).</li>\n"
       "    <li>The ranker orders 41 fix types and 205 teams. Its top fix type and top team are attached to the alert. A PC with no ticket of the eight issues in the data cannot be searched and shows \"Not scored\".</li>\n"
       "    <li>The riskiest PCs are alerted with the fix attached.</li>")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--week", default="W36")
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "dashboard" / "v2"))
    a = ap.parse_args(argv)
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < V2.MIN_FREE_GB:
        B.log(f"STOP: free disk {free:.1f} GB under {V2.MIN_FREE_GB:g} GB")
        return 2
    A = pd.read_parquet(RES / "alerts_w15_ltrh_top3.parquet")
    D = B.Data(a)
    assert D.week == 36, "the saved alert results are those of week 15 (W36)"
    week_label = f"Validation week {D.week_no} · alerts for the next 7 days"
    out = Path(a.out)
    # models, statuses and ranks as in build.py (computed on the full 5% list, so that letters and PC pages agree), then the 1% list only
    freq = D.L["model"].value_counts()
    models = {m: i for i, m in enumerate(freq.index)}
    oc = D.week_outcomes()
    status = {int(rk): B.status_of(oc.get(int(ok))) for rk, ok in zip(D.L["rank"], D.L["old_rank"])}
    L = D.L[D.L["in_W"]].reset_index(drop=True)
    assert len(L) == len(A) and A[["pc_key", "issue"]].duplicated().sum() == 0, "the saved alert table is not the 1% list of this build"
    M = L[["pc_key", "issue"]].merge(A, on=["pc_key", "issue"], how="left", validate="one_to_one")
    assert len(M) == len(L) and M["scored"].notna().all(), "an alert of the 1% list is missing in the saved table"
    # display lists
    fix_codes = sorted({c for j in (1, 2, 3) for c in M[f"fix{j}"].dropna().unique()})
    missing = [c for c in fix_codes if c not in B.FIX_NAMES]
    assert not missing, f"fix types without a cleaned name: {missing}"
    fixes = [B.FIX_NAMES[c] for c in fix_codes] + [NOT_SCORED]
    fix_ix = {c: i for i, c in enumerate(fix_codes)}
    team_names = D.labels["teams"]
    t_ix = {t: i for i, t in enumerate(team_names)}
    bad_t = sorted({t for j in (1, 2, 3) for t in M[f"team{j}"].dropna().unique() if t not in t_ix})
    assert not bad_t, f"{len(bad_t)} team classes not in labels.json"
    teams = list(D.teams) + [NOT_SCORED]
    scored = M["scored"].to_numpy(bool)
    L["fx_b3_1"] = [fix_ix[c] if s else len(fixes) - 1 for c, s in zip(M["fix1"], scored)]
    L["tm_b3_1"] = [t_ix[t] if s else len(teams) - 1 for t, s in zip(M["team1"], scored)]
    D.L, D.fixes, D.teams, D.n5 = L, fixes, teams, len(L)
    html = B.build_main(D, models, status, week_label, B.N_PC_PAGES)

    def sub(old: str, new: str, n: int = 1) -> None:
        nonlocal html
        assert html.count(old) == n, f"{old!r}: {html.count(old)} found, {n} expected"
        html = html.replace(old, new)
    sub(">Fix type '+esc(D.fix[r[4]])", ">'+esc(D.fix[r[4]])")
    sub(">Team if needed</th>", ">Likely team</th>")
    sub('<button id="b5" style="', '<button id="b5" hidden style="display: none; ')
    sub("    <li>The knowledge graph adds the likely fix and team.</li>\n    <li>The riskiest PCs are alerted with the fix attached.</li>", HOW)
    sub('href="Main.html"', 'href="Main_v3.html"', html.count('href="Main.html"'))
    (out / "Main_v3.html").write_text(html)
    # CSV of the 1% list and the per-issue report
    fx = lambda c: B.FIX_NAMES[c] if isinstance(c, str) else NOT_SCORED
    tm = lambda t: D.teams[t_ix[t]] if isinstance(t, str) else NOT_SCORED
    csv = pd.DataFrame({"list_position": L["rank"], "likely_issue": [B.FULL_SHOWN[i] for i in L["issue"]], "chance": L["score"].round(5),
                        "likely_fix": [fx(c) for c in M["fix1"]], "fix_2": [fx(c) for c in M["fix2"]], "fix_3": [fx(c) for c in M["fix3"]], "fix_score": M["fix1_score"].round(4),
                        "likely_team": [tm(t) for t in M["team1"]], "team_2": [tm(t) for t in M["team2"]], "team_3": [tm(t) for t in M["team3"]], "team_score": M["team1_score"].round(4),
                        "ranker_scored": scored, "what_happened": [status[int(r)][1] for r in L["rank"]]})
    for old in out.glob("alerts_week*_v3.csv"):
        old.unlink()
    csv.to_csv(out / f"alerts_week{D.week_no}_v3.csv", index=False)
    rows = []
    for iss in sorted(L["issue"].unique()):
        sel = M[(M["issue"] == iss)]
        n_sc = int(sel["scored"].sum())
        vc = sel.loc[sel["scored"], "fix1"].map(B.FIX_NAMES).value_counts()
        for r, (name, c) in enumerate(vc.head(5).items(), 1):
            rows.append({"issue": B.ISSUES[iss], "alerts_on_list": len(sel), "alerts_scored": n_sc, "rank": r, "top_fix_type": name, "alerts": int(c), "share_of_scored_alerts": round(c / n_sc, 3)})
        if not len(vc):
            rows.append({"issue": B.ISSUES[iss], "alerts_on_list": len(sel), "alerts_scored": 0, "rank": 1, "top_fix_type": NOT_SCORED, "alerts": 0, "share_of_scored_alerts": 0.0})
    pd.DataFrame(rows).to_csv(out / "alerts_w15_top_fix_by_issue.csv", index=False)
    # checks
    bad = [p.name for p in out.glob("*") if p.is_file() and p.suffix in (".html", ".csv") and (B.KEY_RE.search(p.read_text(errors="ignore")) or B.OS_RE.search(p.read_text(errors="ignore").replace("operating-system", "")))]
    shown = re.sub(r'"rows":\[\[.*?\]\],"reasons"', '"reasons"', html, flags=re.S)
    dated = [m.group(0) for r in V2.DATE_RES for m in r.finditer(shown)]
    ft = len(re.findall(r"\bFT\d\d\b", html))
    B.log(f"Main v3 -> {out / 'Main_v3.html'}: {len(L):,} alerts (1% list), {int(scored.sum()):,} with a ranker result, {int((~scored).sum()):,} not scored")
    B.log(f"privacy/OS scan: {bad or 'clean'}; date/month/calendar-week matches: {dated or 'none'}; FT codes left in the page: {ft}")
    return 1 if (bad or dated or ft) else 0


if __name__ == "__main__":
    sys.exit(main())
