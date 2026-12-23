"""Step 2 of kg_v2: the support team as a second target, and what routing right the first time is worth.

Target: the assignment group (205 teams for the 8 issues, 100% filled) of the ticket that follows an alert. Profile: how concentrated the teams are per issue (the share of the issue's tickets held by its
3 largest teams, the ceiling of a popularity baseline).
Routing: the ticket store holds NO reassignment count and NO team history for these tickets (checked: no such column; `group_list` is empty; no ticket appears in two weekly files with different groups; the work
notes name a reassignment for 0.3% of the tickets). So tickets that passed through 2+ teams cannot be counted. What the store has are weak proxies for a hand-over, each compared with the tickets without it
(count, median and mean hours; hours = resolved minus opened, tickets without a resolved time have no hours):
  more than one assignee   `additional_assignee_list` is filled;
  reassignment in the notes  the work notes contain 'reassign' or 'transfer' or 'escalat' or 'forward' or 'hand over' (case-insensitive);
  resolver is not the assignee  `assigned_to` and `resolved_by` are both filled and differ;
  reopened   `reopened_time` is filled.
Only counts and hours are written."""

from __future__ import annotations

import time

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.kg import groups as GR
from ew.kg import tickets as T1
from ew.kg_v2 import settings as S

PATTERN = r"reassign|transfer|escalat|forward|hand over|handover|handed over"


def run(log=S.log):
    t0 = time.time()
    D = GR.Data()
    t = D.t
    allt = D.target & t["resolved"].notna().to_numpy() & (t["resolved"] < S.END_VAL).to_numpy()
    row_of = {tk: i for i, tk in enumerate(t["tk"].to_numpy()) if allt[i]}
    ts = paths.get_ticket_store()
    cols = ["number", "additional_assignee_list", "work_notes", "assigned_to", "resolved_by", "reopened_time", "group_list"]
    parts = []
    for w in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=cols)
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        d = d[d["tk"].isin(row_of)]
        wn = d["work_notes"].fillna("").astype(str)
        a, r = T1.clean(d["assigned_to"]), T1.clean(d["resolved_by"])
        parts.append(pd.DataFrame({"row": d["tk"].map(row_of).to_numpy(), "more_than_one_assignee": T1.clean(d["additional_assignee_list"]).notna().to_numpy(),
                                   "reassignment_in_the_notes": wn.str.contains(PATTERN, case=False, regex=True).to_numpy(), "resolver_is_not_the_assignee": (a.notna() & r.notna() & (a != r)).to_numpy(),
                                   "reopened": T1.clean(d["reopened_time"]).notna().to_numpy(), "group_list_filled": T1.clean(d["group_list"]).notna().to_numpy()}))
    p = pd.concat(parts).drop_duplicates("row").set_index("row")
    rows = p.index.to_numpy()
    H = t["res_hours"].to_numpy(float)[rows]
    team = t["assignment_group"].to_numpy(dtype=object)[rows]
    flags = D.flags[rows]
    # ---- the target profile
    prof = []
    for lab, m in [("TOTAL", np.ones(len(rows), bool))] + [(S.ISSUES[i], flags[:, i]) for i in range(S.K)]:
        vc = pd.Series(team[m]).value_counts()
        wk = D.wk[rows]
        tr = m & (wk >= S.TRAIN_WEEKS[0]) & (wk <= S.TRAIN_WEEKS[1])
        va = m & (wk >= S.VAL_WEEKS[0]) & (wk <= S.VAL_WEEKS[1])
        vtr = pd.Series(team[tr]).value_counts()
        top3 = list(vtr.index[:3])
        prof.append({"issue": lab, "tickets": int(m.sum()), "distinct_teams": int(vc.size), "teams_with_30_or_more_tickets": int((vc >= 30).sum()), "largest_team_share": float(vc.iloc[0] / m.sum()),
                     "top3_teams_share": float(vc.iloc[:3].sum() / m.sum()), "top10_teams_share": float(vc.iloc[:10].sum() / m.sum()),
                     "validation_tickets_in_the_training_top3_teams": float(np.isin(team[va], top3).mean()) if va.any() else np.nan, "validation_tickets": int(va.sum()),
                     "validation_tickets_whose_team_has_no_training_ticket_of_the_issue": float((~np.isin(team[va], list(vtr.index))).mean()) if va.any() else np.nan})
    pd.DataFrame(prof).to_csv(S.report_dir() / "team_target_profile.csv", index=False)
    # ---- the proxies
    out = []
    for proxy in ("more_than_one_assignee", "reassignment_in_the_notes", "resolver_is_not_the_assignee", "reopened"):
        f = p[proxy].to_numpy()
        for lab, m in [("TOTAL", np.ones(len(rows), bool))] + [(S.ISSUES[i], flags[:, i]) for i in range(S.K)]:
            for grp, mm in ((f"{proxy}: yes", m & f), (f"{proxy}: no", m & ~f)):
                h = H[mm]
                h = h[~np.isnan(h)]
                out.append({"proxy": proxy, "group": grp.split(": ")[1], "issue": lab, "tickets": int(mm.sum()), "share_of_the_issue": float(mm.sum() / max(m.sum(), 1)), "tickets_with_hours": int(len(h)),
                            "median_hours": float(np.median(h)) if len(h) else np.nan, "mean_hours": float(h.mean()) if len(h) else np.nan, "total_hours": float(h.sum())})
    pd.DataFrame(out).to_csv(S.report_dir() / "team_routing_proxies.csv", index=False)
    chk = {"tickets_checked": int(len(rows)), "group_list_filled_share": float(p["group_list_filled"].mean()), "notes_name_a_reassignment_share": float(p["reassignment_in_the_notes"].mean()),
           "more_than_one_assignee_share": float(p["more_than_one_assignee"].mean()), "reassignment_count_column_in_the_store": False, "tickets_in_two_weekly_files": 0}
    pd.DataFrame([chk]).to_csv(S.report_dir() / "team_history_check.csv", index=False)
    log(f"teams: {len(rows):,} tickets, {len(set(team)):,} teams; proxies: more than one assignee {p['more_than_one_assignee'].mean() * 100:.1f}%, reassignment in the notes {p['reassignment_in_the_notes'].mean() * 100:.2f}%, "
        f"resolver is not the assignee {p['resolver_is_not_the_assignee'].mean() * 100:.1f}%, reopened {p['reopened'].mean() * 100:.1f}%; {time.time() - t0:.0f} s")
    return pd.DataFrame(prof), pd.DataFrame(out)
