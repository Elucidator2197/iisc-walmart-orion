"""Part 1 of explain_v1: per-issue results against base rates, validation W32-W36, direct (A4) and mixed (mixed_v2 F3).

Naming: tickets named in the top 3 / top 1 per issue (the ticket's first issue), against rule a (the 3 issues of the training order), rule c (3 issues of 8 at random: the expected hits over 300 draws,
the issues a PC has open removed as for every method) and rule b (the PC's own last 3 issues); lift = model / rule with a paired 95% interval (1,000 resamples of PCs), and the difference in tickets.
Early warning: a watchlist per issue at 0.5% and 1% of the eligible PCs each Saturday (PCs with the issue open left out): share of the issue's tickets caught, lift over random PCs, tickets per 1,000
alerts, hours. ROC-AUC and average precision with intervals. Summary sorted by mean hours per ticket. Counts, hours and shares only.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.direct import measures as DM
from ew.explain_v1 import settings as S
from ew.frame_v3b import measures as MS

METHODS = {"direct": "A4", "mixed": "F3"}
SHARES = (0.5, 1.0)


def groups(ctx) -> List[Tuple[str, np.ndarray]]:
    return [("TOTAL", np.ones(len(ctx.t), bool))] + [(S.ISSUES[i], ctx.prim == i) for i in range(S.K)]


def random_expectation(w, draws: int = S.DRAWS) -> Tuple[np.ndarray, np.ndarray]:
    """Per ticket: the probability that 'a random 3 of the 8 issues' (the issues the PC has open removed) hits in the top 3 / the top 1, over `draws` random score matrices."""
    ctx = w.ctx
    rng = np.random.RandomState(S.SEED + 17)
    h3 = np.zeros(len(ctx.t))
    h1 = np.zeros(len(ctx.t))
    for _ in range(draws):
        Sx = rng.rand(len(ctx.rows), S.K)
        a, b = MS.hits(ctx, MS.rank_rows(Sx, w.open_v))
        h3 += a
        h1 += b
    return h3 / draws, h1 / draws


def naming(F) -> pd.DataFrame:
    w = F.w
    ctx = w.ctx
    H = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    e3, e1 = random_expectation(w)
    rules = F.rule_hit
    ra, rb = rules["rule a (training top 3)"], rules["rule b (own last 3)"]
    rc = rules["rule c (random 3)"]
    grp = groups(ctx)
    rows = []
    for arch, m in METHODS.items():
        h3, h1 = F.hit[m]
        q = {"n": ctx.has_row.astype(float), "hours": ctx.has_row * H, "m3": h3.astype(float), "m1": h1.astype(float), "a3": ra[0].astype(float), "a1": ra[1].astype(float), "b3": rb[0].astype(float),
             "b1": rb[1].astype(float), "c3": e3 * ctx.has_row, "c1": e1 * ctx.has_row, "cr3": rc[0].astype(float), "cr1": rc[1].astype(float)}
        names = list(q)
        V = np.column_stack([g * q[k] for _, g in grp for k in names]).astype(float)
        B = MS.resample(ctx, V)
        pt = V.sum(0)
        for gi, (lab, g) in enumerate(grp):
            def col(k):
                return gi * len(names) + names.index(k)
            for top in (3, 1):
                n = pt[col("n")]
                mm = pt[col(f"m{top}")]
                nb = float((g & ctx.has_row & ~ctx.bulk).sum())
                hb = float((H * (g & ctx.has_row & ~ctx.bulk)).sum())
                rec = {"architecture": arch, "issue": lab, "named_in_top": top, "scorable_tickets": int(n), "mean_hours_per_ticket": pt[col("hours")] / n if n else np.nan,
                       "mean_hours_per_ticket_without_bulk_closed": hb / nb if nb else np.nan, "model_tickets": mm,
                       "model_tickets_lo": float(np.percentile(B[:, col(f"m{top}")], 2.5)), "model_tickets_hi": float(np.percentile(B[:, col(f"m{top}")], 97.5)), "model_share": mm / n if n else np.nan}
                for rule, key in (("a", f"a{top}"), ("b", f"b{top}"), ("c", f"c{top}")):
                    rt = pt[col(key)]
                    rec[f"rule_{rule}_tickets"] = rt
                    rec[f"rule_{rule}_share"] = rt / n if n else np.nan
                    with np.errstate(all="ignore"):
                        lift = B[:, col(f"m{top}")] / B[:, col(key)]
                        diff = B[:, col(f"m{top}")] - B[:, col(key)]
                    rec[f"lift_over_rule_{rule}"] = mm / rt if rt else np.nan
                    rec[f"lift_over_rule_{rule}_lo"] = float(np.nanpercentile(lift, 2.5)) if np.isfinite(lift).any() else np.nan
                    rec[f"lift_over_rule_{rule}_hi"] = float(np.nanpercentile(lift, 97.5)) if np.isfinite(lift).any() else np.nan
                    rec[f"minus_rule_{rule}_tickets"] = mm - rt
                    rec[f"minus_rule_{rule}_lo"] = float(np.percentile(diff, 2.5))
                    rec[f"minus_rule_{rule}_hi"] = float(np.percentile(diff, 97.5))
                rec["rule_c_realised_draw_tickets"] = pt[col(f"cr{top}")]
                best = np.maximum.reduce([B[:, col(f"a{top}")], B[:, col(f"b{top}")], B[:, col(f"c{top}")]])
                bp = max(pt[col(f"a{top}")], pt[col(f"b{top}")], pt[col(f"c{top}")])
                rec["best_rule_tickets"] = bp
                rec["minus_best_rule_tickets"] = mm - bp
                d = B[:, col(f"m{top}")] - best
                rec["minus_best_rule_lo"], rec["minus_best_rule_hi"] = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
                rows.append(rec)
    return pd.DataFrame(rows)


def watchlists(F) -> pd.DataFrame:
    w = F.w
    ctx = w.ctx
    H = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    wt = ctx.rows["weight"].to_numpy(float)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    rows = []
    for arch, m in METHODS.items():
        cal = F.cal[m]
        for i in range(S.K):
            mi = ctx.flags[:, i] & ctx.has_row
            for pct in SHARES:
                key = np.where(np.isnan(cal[:, i]), -np.inf, np.where(ctx.open_m[:, i], -np.inf, cal[:, i]))
                f = MS.flagged_fraction(ctx, key, pct)
                caught = mi * f[r]
                V = np.column_stack([mi.astype(float), mi * H, caught, caught * H])
                B = MS.resample(ctx, V)
                n, h, c, ch = V.sum(0)
                flagged = float((f * wt).sum())
                exp_t = pct / 100.0 * n
                with np.errstate(all="ignore"):
                    lift = B[:, 2] / (pct / 100.0 * B[:, 0])
                rows.append({"architecture": arch, "issue": S.ISSUES[i], "watchlist_pct": pct, "tickets": int(n), "tickets_caught": c, "tickets_caught_lo": float(np.percentile(B[:, 2], 2.5)),
                             "tickets_caught_hi": float(np.percentile(B[:, 2], 97.5)), "share_of_tickets": c / n if n else np.nan, "expected_if_random_pcs": exp_t, "lift_over_random_pcs": c / exp_t if exp_t else np.nan,
                             "lift_lo": float(np.nanpercentile(lift, 2.5)), "lift_hi": float(np.nanpercentile(lift, 97.5)), "pcs_flagged_over_5_saturdays": flagged,
                             "tickets_per_1000_alerts": c / flagged * 1000 if flagged else np.nan, "per_1000_lo": float(np.percentile(B[:, 2], 2.5)) / flagged * 1000 if flagged else np.nan,
                             "per_1000_hi": float(np.percentile(B[:, 2], 97.5)) / flagged * 1000 if flagged else np.nan, "hours": h, "hours_caught": ch, "hours_caught_lo": float(np.percentile(B[:, 3], 2.5)),
                             "hours_caught_hi": float(np.percentile(B[:, 3], 97.5)), "share_of_hours": ch / h if h else np.nan, "under_30_tickets": bool(n < 30)})
    return pd.DataFrame(rows)


def roc(F) -> pd.DataFrame:
    parts = []
    for arch, m in METHODS.items():
        r = DM.roc_ap(F.w, m, F.raw[m], {"architecture": arch}, F.mult, F.codes)
        parts.append(r)
    return pd.concat(parts, ignore_index=True)


def summary(nm: pd.DataFrame, wl: pd.DataFrame, rc: pd.DataFrame) -> pd.DataFrame:
    """One row per issue and architecture, sorted by mean hours per ticket: where the model adds over the best rule (top 3 and top 1, interval excluding zero) and where it adds nothing."""
    rows = []
    for arch in METHODS:
        for i in range(S.K):
            iss = S.ISSUES[i]
            n3 = nm[(nm["architecture"] == arch) & (nm["issue"] == iss) & (nm["named_in_top"] == 3)].iloc[0]
            n1 = nm[(nm["architecture"] == arch) & (nm["issue"] == iss) & (nm["named_in_top"] == 1)].iloc[0]
            w1 = wl[(wl["architecture"] == arch) & (wl["issue"] == iss) & (wl["watchlist_pct"] == 1.0)].iloc[0]
            r = rc[(rc["architecture"] == arch) & (rc["issue"] == iss)].iloc[0]

            def verdict(x):
                if x["minus_best_rule_lo"] > 0:
                    return "adds"
                if x["minus_best_rule_hi"] < 0:
                    return "worse"
                return "nothing"
            rows.append({"architecture": arch, "issue": iss, "scorable_tickets": n3["scorable_tickets"], "mean_hours_per_ticket": n3["mean_hours_per_ticket"], "mean_hours_per_ticket_without_bulk_closed": n3["mean_hours_per_ticket_without_bulk_closed"],
                         "model_top3_share": n3["model_share"], "best_rule_top3_share": n3["best_rule_tickets"] / n3["scorable_tickets"], "top3_minus_best_rule": n3["minus_best_rule_tickets"],
                         "top3_minus_best_rule_lo": n3["minus_best_rule_lo"], "top3_minus_best_rule_hi": n3["minus_best_rule_hi"], "top3_verdict": verdict(n3),
                         "model_top1_share": n1["model_share"], "top1_minus_best_rule": n1["minus_best_rule_tickets"], "top1_minus_best_rule_lo": n1["minus_best_rule_lo"], "top1_minus_best_rule_hi": n1["minus_best_rule_hi"],
                         "top1_verdict": verdict(n1), "roc_auc": r["roc_auc"], "roc_auc_lo": r["roc_auc_lo"], "roc_auc_hi": r["roc_auc_hi"], "watchlist_1pct_lift": w1["lift_over_random_pcs"],
                         "watchlist_1pct_lift_lo": w1["lift_lo"], "watchlist_1pct_lift_hi": w1["lift_hi"], "watchlist_1pct_share_of_tickets": w1["share_of_tickets"]})
    d = pd.DataFrame(rows)
    return d.sort_values(["architecture", "mean_hours_per_ticket"], ascending=[True, False]).reset_index(drop=True)


def run(log=S.log) -> Dict[str, pd.DataFrame]:
    from ew.mixed import report as MR
    S.check_disk("part 1")
    F = MR.Frame(log)
    od = S.report_dir()
    nm = naming(F)
    nm.to_csv(od / "part1_naming_vs_rules.csv", index=False)
    log("part 1: naming done")
    wl = watchlists(F)
    wl.to_csv(od / "part1_watchlists_per_issue.csv", index=False)
    log("part 1: watchlists done")
    rc = roc(F)
    rc.to_csv(od / "part1_roc_auc_average_precision.csv", index=False)
    sm = summary(nm, wl, rc)
    sm.to_csv(od / "part1_summary_by_hours_per_ticket.csv", index=False)
    log("part 1: done")
    return {"naming": nm, "watchlists": wl, "roc": rc, "summary": sm}
