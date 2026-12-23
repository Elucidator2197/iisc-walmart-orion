"""Step 21-D4: Main page v4 (week-15 1% list, every alert scored by the saved LTRH models, only real fixes shown) and the set of pages that link to it. New file; build.py, build_v2.py, build_v3.py are not edited.

    PYTHONPATH=src nice -n 19 python -m dashboard.build_v4 --week W36        # reports/dashboard/v4/

Reads results/kgh_v1/alerts_w15/alerts_w15_all_ltrh.parquet, alerts_w15_all_fix_scores.npy, alerts_w15_all_classes.json (written by dashboard.ltrh_alerts_all). The ranker's scores are not changed. Per alert, the 41 fix
types are put in the ranker's order (scores descending, ties by class order) and the first type that is not in NON_FIX is shown with its place in that order. The CSV keeps the raw top 3. Results, Fleet and PC pages
are copies of reports/dashboard/v2/ with their links to Main.html pointed at Main_v4.html.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd

from dashboard import build as B
from dashboard import build_v2 as V2

ROOT = B.ROOT
RES = ROOT / "results" / "kgh_v1" / "alerts_w15"
NO_FIX = "No specific fix"
# fix types that are note clusters, not fixes: code -> why
NON_FIX = {
    "FT02": "Spanish-language notes ('para', 'local'); no fix is described (0% of its tickets map to a solution class)",
    "FT33": "Spanish-language notes ('para', 'hoy', 'favor', monitor / drive); no fix is described (11% map to a solution class)",
    "FT39": "Spanish-language short notes ('favor', 'hoy', 'para'); no solution class at all",
    "FT06": "closing phrase ('problem related resolved'): says the ticket is closed, not what was done",
    "FT38": "hand-off phrase ('temporary fix, team, working'): no action named; 44% map to a solution class, spread over several",
    "FT32": "closing phrase ('outlined, worked, resolved, perform, device'): no action named; 20% map to a solution class",
    "FT35": "learning-module notes (module, language, course, progress): a training-platform message, not a fix; 22% map to a solution class",
    "FT12": "duplicate-ticket and chat-confirmation wording: administrative, not a fix; 46% map to a solution class",
    "FT21": "follow-up message wording ('gladly, haven't, proceed, follow'): contact with the user, not a fix; 43% map to a solution class",
}
HOW = ("    <li>For each alert, the knowledge graph built only from tickets resolved before that Saturday is searched with the PC and the alert's issue (a PC with no ticket history is added just for its own search, with its "
       "hardware model, installed drivers and most unusual readings). Its PageRank, the most common fixes for the issue, for the hardware model and the PC's own last fix are the inputs of a learned ranker "
       "(LightGBM LambdaRank, trained on training-week tickets).</li>\n"
       "    <li>The ranker orders 41 fix types and 205 teams. The alert shows the first real fix in that order, with its place in brackets: note-only types (Spanish-language notes, closing phrases, duplicate or "
       "follow-up wording, learning-module notes) are skipped. The top team is attached as it is.</li>\n"
       "    <li>The riskiest PCs are alerted with the fix attached.</li>")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--week", default="W36")
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "dashboard" / "v4"))
    a = ap.parse_args(argv)
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < V2.MIN_FREE_GB:
        B.log(f"STOP: free disk {free:.1f} GB under {V2.MIN_FREE_GB:g} GB")
        return 2
    A = pd.read_parquet(RES / "alerts_w15_all_ltrh.parquet")
    S = np.load(RES / "alerts_w15_all_fix_scores.npy")
    cls = json.loads((RES / "alerts_w15_all_classes.json").read_text())["fixtype"]
    assert S.shape == (len(A), len(cls)) and set(NON_FIX) <= set(cls)
    D = B.Data(a)
    assert D.week == 36
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    week_label = f"Validation week {D.week_no} · alerts for the next 7 days"
    freq = D.L["model"].value_counts()
    models = {m: i for i, m in enumerate(freq.index)}
    oc = D.week_outcomes()
    status = {int(rk): B.status_of(oc.get(int(ok))) for rk, ok in zip(D.L["rank"], D.L["old_rank"])}
    L = D.L[D.L["in_W"]].reset_index(drop=True)
    assert len(L) == len(A) and not A[["pc_key", "issue"]].duplicated().any()
    key = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
    ai = key.reindex(pd.MultiIndex.from_frame(L[["pc_key", "issue"]])).to_numpy()
    assert not np.isnan(ai.astype(float)).any(), "an alert of the 1% list is missing in the saved table"
    ai = ai.astype(int)
    M, S = A.iloc[ai].reset_index(drop=True), S[ai]
    # the first real fix in the ranker's order, with its place
    order = np.argsort(-S, axis=1, kind="stable")
    real = np.array([c not in NON_FIX for c in cls])
    shown, place = [], []
    for o in order:
        hit = np.flatnonzero(real[o])
        shown.append(int(o[hit[0]]) if len(hit) else -1)
        place.append(int(hit[0]) + 1 if len(hit) else 0)
    place = np.array(place)
    names = [B.FIX_NAMES[c] for c in cls]
    pairs = sorted({(s, p) for s, p in zip(shown, place)}, key=lambda t: (t[0] < 0, names[t[0]] if t[0] >= 0 else "", t[1]))
    disp = [f"{names[s]} (rank {p})" if s >= 0 else NO_FIX for s, p in pairs]
    d_ix = {sp: i for i, sp in enumerate(pairs)}
    team_names = D.labels["teams"]
    t_ix = {t: i for i, t in enumerate(team_names)}
    assert not [t for j in (1, 2, 3) for t in M[f"team{j}"].unique() if t not in t_ix], "a team class is not in labels.json"
    L["fx_b3_1"] = [d_ix[(s, p)] for s, p in zip(shown, place)]
    L["tm_b3_1"] = [t_ix[t] for t in M["team1"]]
    D.L, D.fixes, D.n5 = L, disp, len(L)
    html = B.build_main(D, models, status, week_label, B.N_PC_PAGES)

    def sub(h: str, old: str, new: str, n: int = 1) -> str:
        assert h.count(old) == n, f"{old!r}: {h.count(old)} found, {n} expected"
        return h.replace(old, new)
    html = sub(html, ">Fix type '+esc(D.fix[r[4]])", ">'+esc(D.fix[r[4]])")
    html = sub(html, ">Team if needed</th>", ">Likely team</th>")
    html = sub(html, '<button id="b5" style="', '<button id="b5" hidden style="display: none; ')
    html = sub(html, "    <li>The knowledge graph adds the likely fix and team.</li>\n    <li>The riskiest PCs are alerted with the fix attached.</li>", HOW)
    html = sub(html, 'href="Main.html"', 'href="Main_v4.html"', html.count('href="Main.html"'))
    (out / "Main_v4.html").write_text(html)
    # the other pages: copies of v2 with their links to Main.html pointed at Main_v4.html
    src = ROOT / "reports" / "dashboard" / "v2"
    n_copy = n_link = 0
    for p in list(src.glob("PC*.html")) + [src / "Fleet.html", src / "Results.html"]:
        h = p.read_text()
        n_link += h.count('href="Main.html"')
        (out / p.name).write_text(h.replace('href="Main.html"', 'href="Main_v4.html"'))
        n_copy += 1
    # CSV with the raw top 3, the per-issue reports and the non-fix list
    fx = lambda c: B.FIX_NAMES[c]
    csv = pd.DataFrame({"list_position": L["rank"], "likely_issue": [B.FULL_SHOWN[i] for i in L["issue"]], "chance": L["score"].round(5),
                        "likely_fix": [names[s] if s >= 0 else NO_FIX for s in shown], "likely_fix_rank_in_ranker": place,
                        "raw_fix_1": M["fix1"].map(fx), "raw_fix_2": M["fix2"].map(fx), "raw_fix_3": M["fix3"].map(fx), "raw_fix_1_score": M["fix1_score"].round(4),
                        "likely_team": [D.teams[t_ix[t]] for t in M["team1"]], "team_2": [D.teams[t_ix[t]] for t in M["team2"]], "team_3": [D.teams[t_ix[t]] for t in M["team3"]], "team_score": M["team1_score"].round(4),
                        "pc_added_at_query_time": M["added_at_query_time"], "model_status": M["model_status"], "what_happened": [status[int(r)][1] for r in L["rank"]]})
    for old in out.glob("alerts_week*_v4.csv"):
        old.unlink()
    csv.to_csv(out / f"alerts_week{D.week_no}_v4.csv", index=False)
    rows, rk_rows = [], []
    for iss in sorted(L["issue"].unique()):
        sel = (L["issue"] == iss).to_numpy()
        vc = pd.Series([names[s] if s >= 0 else NO_FIX for s in np.array(shown)[sel]]).value_counts()
        for r, (nm, c) in enumerate(vc.head(5).items(), 1):
            rows.append({"issue": B.ISSUES[iss], "alerts": int(sel.sum()), "rank_of_fix_shown": r, "fix_shown": nm, "count": int(c), "share": round(c / sel.sum(), 3)})
        pl = place[sel]
        rk_rows.append({"issue": B.ISSUES[iss], "alerts": int(sel.sum()), "shown_fix_was_rank_1": int((pl == 1).sum()), "rank_2": int((pl == 2).sum()), "rank_3": int((pl == 3).sum()), "rank_4_or_lower": int((pl >= 4).sum()), "no_real_fix": int((pl == 0).sum())})
    pd.DataFrame(rows).to_csv(out / "alerts_w15_top_fix_by_issue_v4.csv", index=False)
    pd.DataFrame(rk_rows).to_csv(out / "alerts_w15_shown_fix_rank_by_issue_v4.csv", index=False)
    f41 = pd.read_csv(ROOT / "reports" / "fix_types" / "fix_types_all.csv").set_index("code")
    kl = pd.read_csv(ROOT / "reports" / "kg_v2" / "fixtypes_labels.csv").set_index("name")
    pd.DataFrame([{"code": c, "name": B.FIX_NAMES[c], "decision": "note only, skipped" if c in NON_FIX else "real fix, kept", "tickets": int(f41.loc[c, "tickets"]), "top_words": f41.loc[c, "top5_words"],
                   "share_of_tickets_with_a_known_solution_class": round(float(kl.loc[c, "known_class_share"]), 2), "why": NON_FIX.get(c, "")} for c in cls]).to_csv(out / "fix_types_real_or_note.csv", index=False)
    # checks
    bad = [p.name for p in out.glob("*") if p.is_file() and p.suffix in (".html", ".csv") and (B.KEY_RE.search(p.read_text(errors="ignore")) or B.OS_RE.search(p.read_text(errors="ignore").replace("operating-system", "")))]
    shown_text = re.sub(r'"rows":\[\[.*?\]\],"reasons"', '"reasons"', html, flags=re.S)
    dated = [m.group(0) for r in V2.DATE_RES for m in r.finditer(shown_text)]
    ft = len(re.findall(r"\bFT\d\d\b", html))
    nonfix_shown = sum(1 for s in shown if s >= 0 and cls[s] in NON_FIX)
    old_links = sum(p.read_text().count('href="Main.html"') for p in out.glob("*.html"))
    B.log(f"Main v4 -> {out / 'Main_v4.html'}: {len(L):,} alerts; {n_copy} pages copied with {n_link} links pointed at Main_v4.html (links still to Main.html: {old_links}); fix shown with no real fix: {int((place == 0).sum())}; note-only types shown: {nonfix_shown}")
    B.log(f"privacy/OS scan: {bad or 'clean'}; date/month/calendar-week matches: {dated or 'none'}; FT codes left in the page: {ft}")
    return 1 if (bad or dated or ft or nonfix_shown or old_links) else 0


if __name__ == "__main__":
    sys.exit(main())
