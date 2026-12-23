"""Tables of Part 2: which group is the top reason per issue, the "why" match rate against chance and against the mixed "why", and five example alerts in plain words. From results/explain_v1/why_direct.parquet.
Counts, shares and plain-language reasons only: no PC, user or ticket identifier."""

from __future__ import annotations

from itertools import combinations
from math import comb
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.direct_daily import measures as MSR
from ew.explain_v1 import settings as S
from ew.explain_v1 import why as WY


def load() -> pd.DataFrame:
    return pd.read_parquet(S.root() / "why_direct.parquet")


def related_matrix() -> np.ndarray:
    fam = WY.families()
    gn = WY.group_names()
    M = np.zeros((len(gn), S.K), dtype=bool)
    for f, spec in fam.items():
        for i in spec["issues"]:
            M[gn.index(f), i] = True
    return M


def group_shares(W: pd.DataFrame) -> pd.DataFrame:
    """Per issue and list: how often each group is the top reason (the group with the largest summed push; and the group of the single input with the largest push)."""
    gn = WY.group_names()
    rows = []
    for lst, mask in (("5% list", W["in_5pct"] & (W["source"] == "alert")), ("1% list", W["in_1pct"] & (W["source"] == "alert")), ("scorable tickets' PCs", W["source"] == "ticket")):
        x = W[mask]
        for i in [-1] + list(range(S.K)):
            y = x if i < 0 else x[x["issue"] == i]
            for how, col in (("group with the largest push", "top_group_by_push"), ("group of the largest single input", "reason1_group")):
                vc = y[col].value_counts()
                for g in gn:
                    rows.append({"list": lst, "issue": "ALL" if i < 0 else S.ISSUES[i], "how": how, "group": g, "alerts": int(vc.get(g, 0)), "share": float(vc.get(g, 0) / len(y)) if len(y) else np.nan, "rows": len(y)})
    return pd.DataFrame(rows)


def chance_uniform(m: int, k: int = 3, n: int = 15) -> float:
    return 1.0 - comb(n - m, k) / comb(n, k)


def match_rate(W: pd.DataFrame, lists: Dict[int, Dict[str, Any]], U, w) -> pd.DataFrame:
    """Caught tickets: does one of the top-3 reasons (inputs) fall in a family related to the ticket's issue? Against (i) 3 groups drawn at random of the 15, (ii) the same measure over ALL alerts of the issue
    (caught or not: what the reasons look like for any alert), and the mixed "why" (top 2 families of the F3 list)."""
    M = related_matrix()
    gn = WY.group_names()
    gi = {g: j for j, g in enumerate(gn)}
    A = W[W["source"] == "alert"].reset_index(drop=True)
    u = __import__("ew.direct_daily.eligible", fromlist=["x"]).universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    A["pc"] = pos.reindex(A["pc_key"].to_numpy()).to_numpy()
    kk = {(int(p), int(d), int(i)): k for k, (p, d, i) in enumerate(zip(A["pc"], A["ad"], A["issue"]))}
    R = A[[f"reason{r}_group" for r in (1, 2, 3)]].to_numpy()
    R_idx = np.vectorize(gi.get)(R)
    rel_issue = A["issue"].to_numpy()
    top3_match = M[R_idx, rel_issue[:, None]].any(1)
    # top 2 families (like for like with the mixed "why"): the two best inputs that belong to a reading family
    fam_only = []
    for j in range(len(A)):
        fams = [g for g in R[j] if g in WY.families()]
        fam_only.append(fams[:2])
    top2_match = np.array([any(M[gi[g], rel_issue[j]] for g in f) for j, f in enumerate(fam_only)])
    # top 3 groups by push
    P = A[[f"push_{g}" for g in gn]].to_numpy()
    topg = np.argsort(-P, axis=1)[:, :3]
    pushmatch = M[topg, rel_issue[:, None]].any(1)
    rows = []
    for pct in (1, 5):
        lst = lists[pct]
        m = U.m7 & lst["caught"]
        ts = np.flatnonzero(m)
        a = lst["alerts"].iloc[lst["which"][ts]]
        idx = np.array([kk.get((int(p), int(d), int(i)), -1) for p, d, i in zip(a["pc"], a["ad"], a["issue"])])
        ok = idx >= 0
        ts, idx, ai = ts[ok], idx[ok], a["issue"].to_numpy()[ok]
        base_list = (A["in_1pct"] if pct == 1 else A["in_5pct"]).to_numpy()
        for lab, sel_t in [("TOTAL", np.ones(len(ts), bool))] + [(S.ISSUES[i], ai == i) for i in range(S.K)]:
            n = int(sel_t.sum())
            if lab == "TOTAL":
                chance = float(np.mean([chance_uniform(int(M[:, i].sum())) for i in ai])) if n else np.nan
                allm = float(top3_match[base_list].mean())
                allm2 = float(top2_match[base_list].mean())
            else:
                i = S.ISSUES.index(lab)
                chance = chance_uniform(int(M[:, i].sum()))
                allm = float(top3_match[base_list & (rel_issue == i)].mean()) if (base_list & (rel_issue == i)).any() else np.nan
                allm2 = float(top2_match[base_list & (rel_issue == i)].mean()) if (base_list & (rel_issue == i)).any() else np.nan
            rows.append({"list": f"{pct}%", "issue": lab, "caught_tickets": n, "top3_reasons_match": int(top3_match[idx[sel_t]].sum()), "top3_reasons_match_share": float(top3_match[idx[sel_t]].mean()) if n else np.nan,
                         "top2_families_match": int(top2_match[idx[sel_t]].sum()), "top2_families_match_share": float(top2_match[idx[sel_t]].mean()) if n else np.nan,
                         "top3_groups_by_push_match_share": float(pushmatch[idx[sel_t]].mean()) if n else np.nan, "chance_3_random_groups_of_15": chance,
                         "same_measure_over_all_alerts_of_the_issue": allm, "top2_over_all_alerts_of_the_issue": allm2, "alerts_in_list": int((base_list & ((rel_issue == S.ISSUES.index(lab)) if lab != "TOTAL" else True)).sum())})
    return pd.DataFrame(rows)


def mixed_reference() -> pd.DataFrame:
    from ew.core import paths
    y = pd.read_csv(paths.get_reports_dir() / "mixed_v2" / "why_match.csv")
    return y[(y["ticket_issue"] == "TOTAL") & y["setup"].str.startswith(("F3 list @", "F2 list @"))][["setup", "caught_tickets", "top2_why_matches", "top2_why_matches_share", "top1_why_matches_share", "chance_share_random_pair"]]


def examples(W: pd.DataFrame, lists: Dict[int, Dict[str, Any]], U, n: int = 5) -> pd.DataFrame:
    """Five alerts of the 1% list that caught a ticket: the highest scored for each different (issue, top reason group), in plain words."""
    u = __import__("ew.direct_daily.eligible", fromlist=["x"]).universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    A = W[(W["source"] == "alert") & W["in_1pct"]].copy()
    A["pc"] = pos.reindex(A["pc_key"].to_numpy()).to_numpy()
    lst = lists[1]
    ts = np.flatnonzero(U.m7 & lst["caught"])
    a = lst["alerts"].iloc[lst["which"][ts]]
    ck = {(int(x), int(y), int(z)) for x, y, z in zip(a["pc"], a["ad"], a["issue"])}
    A = A[[(int(p), int(d), int(i)) in ck for p, d, i in zip(A["pc"], A["ad"], A["issue"])]]
    A = A.sort_values("score", ascending=False)
    rows, used = [], set()
    for r in A.itertuples():
        if (r.issue, r.top_group_by_push) in used:
            continue
        used.add((r.issue, r.top_group_by_push))
        reasons = []
        for k in (1, 2, 3):
            meaning, val, fl, fleet = getattr(r, f"reason{k}_meaning"), getattr(r, f"reason{k}_value"), getattr(r, f"reason{k}_is_yes_no"), getattr(r, f"reason{k}_fleet")
            v = WY.fmt(val, bool(fl))
            f = (f"{fleet * 100:.0f}% of PCs" if fl else WY.fmt(fleet, False))
            reasons.append(f"{meaning}: PC {v}, fleet {'share with it ' if fl else 'median '}{f}")
        rows.append({"alert": len(rows) + 1, "issue": S.ISSUES[r.issue], "calibrated_score": float(r.score), "reason_1": reasons[0], "reason_2": reasons[1], "reason_3": reasons[2],
                     "groups_of_the_reasons": ", ".join([r.reason1_group, r.reason2_group, r.reason3_group]), "alert_saturday": str(pd.Timestamp(r.day).date())})
        if len(rows) == n:
            break
    return pd.DataFrame(rows)
