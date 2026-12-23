"""Part 1 of tiers_v1: the tiers T (technician), A (automatic) and R (rare issues) on the whole fleet, validation Saturdays 8 Aug - 5 Sep, direct (weekly A4) and mixed (mixed_v2 F3 list, no triggers).

Alerts per week, tickets caught (a ticket is caught by an alert of its PC and one of its issues raised in the 7 days before it opens), hours caught, tickets per 1,000 alerts, median days of warning, per
issue (the ticket's first issue). Intervals: 95%, 1,000 resamples of PCs. Counts, hours and shares only.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as MSR
from ew.direct_daily import settings as DS
from ew.mixed import alerts as AL
from ew.tiers_v1 import settings as S

ARCH = {"direct": "DIRECT (weekly A4)", "mixed": "MIXED (mixed_v2 F3 list, no triggers)"}
WEEKS = 5


def sources() -> Dict[str, Any]:
    return {"direct": AL.SatSource.from_recommended("weekly direct A4", DS.sub("recommended") / "validation_scores.parquet"),
            "mixed": AL.SatSource.from_parquet("F3 list", paths.get_results_dir("mixed_v2") / "saturday" / "scores_mixed_v2_F3.parquet")}


def catch_stats(U, alerts: pd.DataFrame) -> Dict[str, Any]:
    """Tickets caught (95% interval), hours, tickets per 1,000 alerts, median days of warning, for a set of alerts (pc, issue, ad)."""
    n = len(alerts)
    c, wd, _ = AL.catch_detail(U, alerts, 7)
    m = U.m7 & c
    V = np.column_stack([m.astype(float), m * U.H])
    B = U.boot(V)
    return {"alerts": n, "alerts_per_week": n / WEEKS, "tickets_caught": int(m.sum()), "tickets_caught_lo": float(np.percentile(B[:, 0], 2.5)), "tickets_caught_hi": float(np.percentile(B[:, 0], 97.5)),
            "hours_caught": float((m * U.H).sum()), "hours_caught_lo": float(np.percentile(B[:, 1], 2.5)), "hours_caught_hi": float(np.percentile(B[:, 1], 97.5)),
            "tickets_per_1000_alerts": float(m.sum() / n * 1000) if n else np.nan, "per_1000_lo": float(np.percentile(B[:, 0], 2.5) / n * 1000) if n else np.nan,
            "per_1000_hi": float(np.percentile(B[:, 0], 97.5) / n * 1000) if n else np.nan, "median_days_of_warning": float(np.median(wd[m])) if m.any() else np.nan,
            "mean_days_of_warning": float(np.mean(wd[m])) if m.any() else np.nan}, c, wd


def per_issue(U, name: str, alerts: pd.DataFrame, meta: Dict[str, Any]) -> pd.DataFrame:
    c, wd, _ = AL.catch_detail(U, alerts, 7)
    by = np.bincount(alerts["issue"].to_numpy().astype(int), minlength=S.K).astype(float) if len(alerts) else np.zeros(S.K)
    rows = MSR.table1(U, name, c, None, float(len(alerts)), by, 0.0, meta)
    w = MSR.warning_table(U, name, c, wd, meta)
    wmap = {r["issue"]: r["median_days_of_warning"] for r in w}
    out = pd.DataFrame(rows)
    out["median_days_of_warning"] = out["issue"].map(wmap)
    return out[["setup", "issue", "alerts", "scorable_tickets", "tickets_caught", "tickets_caught_lo", "tickets_caught_hi", "hours_caught", "hours_caught_lo", "hours_caught_hi", "share_of_tickets",
                "tickets_caught_per_1000_alerts", "median_days_of_warning"] + list(meta)]


def run(log=S.log) -> Dict[str, pd.DataFrame]:
    from ew.direct.run import get_world
    t0 = time.time()
    S.check_disk("tiers")
    cfg = S.tiers_config()
    d = cfg["default"]
    w = get_world(1)
    U = MSR.Universe(w)
    _, scor = EL.scorable()
    n_sat = np.array([int(scor[:, 75 + 7 * k].sum()) for k in range(WEEKS)])
    srcs = sources()
    pol = algos.build("tier_policy", "issue_tiers", None, S.SEED).fit(d)
    t_list, r_list = d["technician"]["budgets_pct"], d["rare"]["budgets_pct"]
    auto_def, auto_sens = d["automatic"]["issues"], d["automatic"]["issues"] + cfg["sensitivity"]["automatic_plus"]
    log(f"tiers: scorable PCs on the five Saturdays {n_sat.tolist()}; T budgets {t_list}, R budgets {r_list}, AUTO {auto_def}; sensitivity adds {cfg['sensitivity']['automatic_plus']}; estimate about 6 min, a few MB of disk; free disk {S.free_gb():.1f} GB")
    tier_rows, issue_rows, r_rows, tot_rows, ref_rows = [], [], [], [], []
    store: Dict[Tuple, Dict[str, pd.DataFrame]] = {}
    for arch, src in srcs.items():
        for pct in (1.0, 5.0):                                   # the single fleet lists of step 17, for reference
            a = pol.fleet_list(src, w.L, n_sat, pct)
            st, _, _ = catch_stats(U, a)
            ref_rows.append({"architecture": arch, "setup": f"fleet list {pct:g}%", **st})
        for variant, auto in (("default", auto_def), ("with Slow", auto_sens)):
            for t in t_list:
                for r in r_list:
                    tiers = pol.build(src, L=w.L, n_sat=n_sat, t_pct=t, r_pct=r, all_issues=S.ISSUES, auto_issues=auto)
                    store[(arch, variant, t, r)] = tiers
                    meta = {"architecture": arch, "auto_issues": variant, "t_pct": t, "r_pct": r}
                    allal = pd.concat([tiers["T"], tiers["A"], tiers["R"]], ignore_index=True)
                    for tier in ("T", "A", "R"):
                        a = tiers[tier]
                        if tier == "T" and (variant == "with Slow" or r != r_list[0]):
                            continue                                    # tier T does not depend on the AUTO list or R: reported once per budget
                        st, _, _ = catch_stats(U, a)
                        tier_rows.append({**meta, "tier": tier, **st})
                        pi = per_issue(U, f"{arch} {variant} T{t} R{r} tier {tier}", a, meta)
                        pi["tier"] = tier
                        issue_rows.append(pi)
                    st, c, wd = catch_stats(U, allal)
                    tot_rows.append({**meta, "tier": "T+A+R", **st, "alerts_T_per_week": len(tiers["T"]) / WEEKS, "alerts_A_per_week": len(tiers["A"]) / WEEKS, "alerts_R_per_week": len(tiers["R"]) / WEEKS})
                    pi = per_issue(U, f"{arch} {variant} T{t} R{r} total", allal, meta)
                    pi["tier"] = "T+A+R"
                    issue_rows.append(pi)
                    # tier R by watchlist issue: the watchlist of an issue catches the tickets of that issue
                    for i in [S.ISSUES.index(x) for x in d["rare"]["issues"]]:
                        a = tiers["R"][tiers["R"]["issue"] == i]
                        c, wd, _ = AL.catch_detail(U, a, 7)
                        mi = U.m7 & c & U.flags[:, i]
                        n_i = int((U.m7 & U.flags[:, i]).sum())
                        V = np.column_stack([mi.astype(float), mi * U.H, (U.m7 & U.flags[:, i]).astype(float)])
                        B = U.boot(V)
                        r_rows.append({**meta, "watchlist_issue": S.ISSUES[i], "alerts": len(a), "alerts_per_week": len(a) / WEEKS, "issue_tickets": n_i, "tickets_caught": int(mi.sum()),
                                       "tickets_caught_lo": float(np.percentile(B[:, 0], 2.5)), "tickets_caught_hi": float(np.percentile(B[:, 0], 97.5)), "share_of_issue_tickets": mi.sum() / n_i if n_i else np.nan,
                                       "hours_caught": float((mi * U.H).sum()), "hours_caught_lo": float(np.percentile(B[:, 1], 2.5)), "hours_caught_hi": float(np.percentile(B[:, 1], 97.5)),
                                       "tickets_per_1000_alerts": float(mi.sum() / len(a) * 1000) if len(a) else np.nan, "per_1000_lo": float(np.percentile(B[:, 0], 2.5) / len(a) * 1000) if len(a) else np.nan,
                                       "per_1000_hi": float(np.percentile(B[:, 0], 97.5) / len(a) * 1000) if len(a) else np.nan,
                                       "median_days_of_warning": float(np.median(wd[mi])) if mi.any() else np.nan})
            log(f"  {arch}: tiers built ({time.time() - t0:.0f} s)")
    od = S.report_dir()
    out = {"tiers": pd.DataFrame(tier_rows), "per_issue": pd.concat(issue_rows, ignore_index=True), "rare": pd.DataFrame(r_rows), "total": pd.DataFrame(tot_rows), "reference": pd.DataFrame(ref_rows)}
    for k, v in out.items():
        v.to_csv(od / f"part1_{k}.csv", index=False)
    import pickle
    with open(S.sub("alerts") / "tier_alerts.pkl", "wb") as f:
        pickle.dump({k: v for k, v in store.items() if k[1] == "default"}, f)
    log(f"tiers done in {time.time() - t0:.0f} s")
    return out
