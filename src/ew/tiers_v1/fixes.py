"""The 5 most common fixes per issue (step 19, kg_v1): the fix label is the store's `resolution` class; tickets of the 8 issues resolved before 7 Sep 2026 (a ticket with several issues counts under each);
shares of the known fixes and of all tickets of the issue; and the largest incident groups of the issue with their word labels (groups of 5 or more tickets). Counts and shares only."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.kg import settings as KS
from ew.kg import tickets as T
from ew.tiers_v1 import settings as S


def run(log=S.log):
    t = pd.read_parquet(KS.sub("tickets") / "tickets.parquet")
    wk = T.week_of(t["opened"])
    train = (wk >= 22) & (wk <= 31) & (t["opened"].dt.year.to_numpy() == 2026)
    keep = T.classes(t, train)
    fx = T.fix_class(t, keep)
    res = t["resolved"].notna() & (t["resolved"] < KS.END_VAL)
    rows = []
    for i in range(S.K):
        m = res & t[f"t{i}"].astype(bool)
        n = int(m.sum())
        known = fx[m].dropna()
        vc = known.value_counts()
        for r, (name, c) in enumerate(vc.head(5).items(), 1):
            rows.append({"issue": S.ISSUES[i], "tickets": n, "known_fix": int(len(known)), "known_fix_share": len(known) / n, "rank": r, "fix": name, "tickets_with_this_fix": int(c),
                         "share_of_known": c / len(known), "share_of_all_tickets_of_the_issue": c / n})
    f = pd.DataFrame(rows)
    f.to_csv(S.report_dir() / "part1_fixes_per_issue.csv", index=False)
    g = pd.read_csv(KS.report_dir() / "incident_groups.csv")
    g = g[(g["training_tickets"] >= 5) & g["words"].notna() & (g["words"].astype(str) != "")]
    out = []
    for i in range(S.K):
        x = g[g["issue"] == i].sort_values("training_tickets", ascending=False).head(3)
        for r, row in enumerate(x.itertuples(), 1):
            out.append({"issue": S.ISSUES[i], "rank": r, "words": row.words, "training_tickets": int(row.training_tickets), "most_common_fix": row.top_fix if isinstance(row.top_fix, str) else "none known"})
    pd.DataFrame(out).to_csv(S.report_dir() / "part1_largest_groups_per_issue.csv", index=False)
    log(f"fixes per issue written: {len(f)} rows")
    return f
