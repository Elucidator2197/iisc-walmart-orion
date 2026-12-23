"""Completeness check before the re-score: for every validation and test Saturday, the share of scorable PCs with a non-missing value in each input group, on a fixed random sample of PCs.

Readings: per daily table, the mean number of days (of 43) with a value, the share of PCs with at least one day, and the same for the last 7 days of the window (the recent-change inputs read those).
Static: driver and application presence, change counts, device profile, ticket history (any ticket of the 8 issues before the Saturday). The caps are lifted first (ew.final_v1.lift).
"""

from __future__ import annotations

import time
from datetime import timedelta

import numpy as np
import pandas as pd

from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.final_v1 import lift
from ew.final_v1 import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

N_SAMPLE = 15000


def run(log=S.log) -> pd.DataFrame:
    S.check_disk("completeness")
    sats = S.VALIDATION + S.TEST
    lift.apply(sats)
    u = EL.universe()
    elig = np.concatenate([np.load(S.sub("scores", "validation") / "eligible.npy"), np.load(S.sub("scores", "test") / "eligible.npy")], axis=1)      # [PC, 10]
    rng = np.random.RandomState(11)
    pool = np.flatnonzero(elig.all(1))
    sample = np.sort(rng.choice(pool, size=min(N_SAMPLE, len(pool)), replace=False))
    log(f"completeness: {len(sample):,} PCs scorable on all ten Saturdays (of {len(pool):,}); estimate about 5 min, under 0.1 GB, about 6 GB of memory")
    plan = F.Plan(1)
    con = F.connect()
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    first = min(sats) - timedelta(days=S.SPAN)
    last = max(sats) - timedelta(days=1)
    t0 = time.time()
    arrays = F.load_arrays(con, plan, u[sample].to_numpy(), first, last)
    log(f"completeness: readings loaded in {time.time() - t0:.0f} s")
    rows_out = []
    for j, s in enumerate(sats):
        tag = "validation" if j < 5 else "test"
        end = (s - first).days
        for sn in plan.spec_names:
            nn = (~np.isnan(arrays[sn][:, end - S.SPAN:end, :])).any(2)             # [PC, 43]: the PC has a value in some column of the table that day
            d, d7 = nn.sum(1), nn[:, -7:].sum(1)
            rows_out.append({"set": tag, "saturday": str(s.date()), "group": "READINGS: " + plan.specs[sn].group, "input": sn, "mean_days_of_43": float(d.mean()), "share_pcs_with_a_day": float((d > 0).mean()),
                             "mean_days_last7": float(d7.mean()), "share_pcs_last7": float((d7 > 0).mean())})
        rows = pd.DataFrame({"pc_key": u[sample].to_numpy(), "ref_day": s})
        stat = F.static_features(plan, con, rows, L)

        def share(cols, label, grp):
            cols = [c for c in cols if c in stat.columns]
            v = stat[cols].to_numpy(np.float64)
            rows_out.append({"set": tag, "saturday": str(s.date()), "group": grp, "input": label, "mean_days_of_43": np.nan, "share_pcs_with_a_day": float((~np.isnan(v)).any(1).mean()),
                             "mean_days_last7": np.nan, "share_pcs_last7": np.nan})

        share([c for c in stat.columns if c.startswith("pr_apps__")], "application presence (any of 100 flags)", "PRESENCE")
        share([c for c in stat.columns if c.startswith("pr_drivers__")], "driver presence (any of 100 flags)", "PRESENCE")
        for c in ("hc_apps_days", "hc_drivers_days"):
            share([c], c, "CHANGE COUNTS")
        for c in ("pf_first_seen_days", "pf_ram_gb", "pf_store_pc", "pf_has_battery_reading"):
            share([c], c, "PROFILE")
        h = stat["hx_days_since__any"].to_numpy(np.float64)
        rows_out.append({"set": tag, "saturday": str(s.date()), "group": "HISTORY", "input": "PCs with a ticket of the 8 issues opened before the Saturday", "mean_days_of_43": np.nan,
                         "share_pcs_with_a_day": float((h < 366).mean()), "mean_days_last7": np.nan, "share_pcs_last7": np.nan})
        # how many present application / driver flags (a constant 0 would also be "non-missing")
        for k, pre in (("apps", "pr_apps__"), ("drivers", "pr_drivers__")):
            v = stat[[c for c in stat.columns if c.startswith(pre)]].to_numpy(np.float64)
            rows_out.append({"set": tag, "saturday": str(s.date()), "group": "PRESENCE", "input": f"mean flags present ({k})", "mean_days_of_43": float(np.nansum(v, 1).mean()), "share_pcs_with_a_day": np.nan,
                             "mean_days_last7": np.nan, "share_pcs_last7": np.nan})
        log(f"completeness: {s.date()} done ({time.time() - t0:.0f} s)")
    out = pd.DataFrame(rows_out)
    out.to_csv(S.report_dir() / "completeness.csv", index=False)
    return out
