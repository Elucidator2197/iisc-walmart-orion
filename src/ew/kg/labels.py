"""Step 0 of kg_v1: profile of the resolution fields of the P tickets and the choice of the fix label. Counts and shares only (no ticket text, no identifiers)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.kg import settings as S
from ew.kg import tickets as T

STRUCTURED = ["close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group"]
FLAGS = {"close_notes": "has_close_notes", "cause": "has_cause", "u_workaround": "has_workaround", "u_possible_root_cause": "has_root_cause"}


def profile(t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    res = t["resolved"].notna() & (t["resolved"] < S.END_VAL)
    for pop, m in (("all P tickets resolved before 7 Sep", res), ("tickets of the 8 issues resolved before 7 Sep", res & t["any_target"])):
        x = t[m]
        for c in STRUCTURED:
            v = x[c].dropna()
            vc = v.value_counts()
            rec = {"population": pop, "tickets": len(x), "field": c, "kind": "structured", "fill_rate": len(v) / len(x), "distinct_values": int(vc.size), "top1_share_of_filled": float(vc.iloc[0] / len(v)) if len(v) else np.nan}
            if vc.size <= 100:
                for k in range(5):
                    rec[f"top{k + 1}_value"] = vc.index[k] if k < vc.size else ""
                    rec[f"top{k + 1}_share"] = float(vc.iloc[k] / len(v)) if k < vc.size else np.nan
            rows.append(rec)
        for c, f in FLAGS.items():
            rows.append({"population": pop, "tickets": len(x), "field": c, "kind": "free text (fill only)", "fill_rate": float(x[f].mean())})
        known = x["resolution"].notna() & (x["resolution"] != T.UNKNOWN_FIX)
        v = x.loc[known, "resolution"].value_counts()
        rows.append({"population": pop, "tickets": len(x), "field": "resolution, known classes only (not 'Unresolved / other')", "kind": "structured", "fill_rate": float(known.mean()), "distinct_values": int(v.size),
                     "top1_share_of_filled": float(v.iloc[0] / v.sum()), **{f"top{k + 1}_value": v.index[k] for k in range(min(5, v.size))}, **{f"top{k + 1}_share": float(v.iloc[k] / v.sum()) for k in range(min(5, v.size))}})
    return pd.DataFrame(rows)


def by_issue(t: pd.DataFrame, keep) -> pd.DataFrame:
    """Known-fix share and class counts per issue (tickets of the issue, resolved before 7 Sep); a ticket with several issues counts under each."""
    res = t["resolved"].notna() & (t["resolved"] < S.END_VAL)
    f = T.fix_class(t, keep)
    rows = []
    for i in range(S.K):
        m = res & t[f"t{i}"].astype(bool)
        x = f[m]
        known = x.notna()
        vc = x.value_counts()
        rows.append({"issue": S.ISSUES[i], "tickets": int(m.sum()), "known_fix_share": float(known.mean()), "top_fix": vc.index[0] if len(vc) else "", "top_fix_share_of_known": float(vc.iloc[0] / vc.sum()) if len(vc) else np.nan,
                     "classes_seen": int(vc.size)})
    return pd.DataFrame(rows)


def run(log=S.log):
    t = pd.read_parquet(T.tdir() / "tickets.parquet")
    p = profile(t)
    p.to_csv(S.report_dir() / "step0_fix_label_profile.csv", index=False)
    wk = T.week_of(t["opened"])
    train = (wk >= S.TRAIN_WEEKS[0]) & (wk <= S.TRAIN_WEEKS[1]) & (t["opened"].dt.year.to_numpy() == 2026)
    keep = T.classes(t, train)
    b = by_issue(t, keep)
    b.to_csv(S.report_dir() / "step0_fix_label_by_issue.csv", index=False)
    log(f"fix classes (>= {T.MIN_CLASS} known training tickets of the 8 issues): {keep}")
    return p, b, keep
