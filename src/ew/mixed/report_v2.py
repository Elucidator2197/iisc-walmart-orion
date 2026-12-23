"""Tables of mixed_v2 beside mixed_v1 (step 18): grid on the training weeks, share of PC-days at the cap (and the share of step 18 at 100,000 or more), detector checks before and after, naming (totals, per
issue, tickets and hours, both scopes), paired differences, early warning on the whole fleet, days of warning, the "why". Reads the CSVs of reports/mixed_v1/ (step 18, never changed) and reports/mixed_v2/.
Counts, hours and shares only: no PC, user or ticket identifier, no ticket text. Writes reports/mixed_v2/compare_with_step18.md (and the same tables as CSV files compare_*.csv).
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.mixed import settings as S
from ew.mixed.report import ci, md_table, n_, signed

ISSUES = S.ISSUES
SHORT = {"Slow / unresponsive": "Slow", "Freezing / hanging": "Freezing", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Disk space / storage": "Disk", "Driver reinstall": "Driver",
         "Wi-Fi": "Wi-Fi", "Battery / charger": "Battery", "TOTAL": "TOTAL"}
SCOPES = ["all tickets", "without the 15 bulk-closed Freezing tickets"]


def r1(name: str) -> pd.DataFrame:
    return pd.read_csv(paths.get_reports_dir() / "mixed_v1" / f"{name}.csv")


def r2(name: str) -> pd.DataFrame:
    return pd.read_csv(S.report_dir() / f"{name}.csv")


def sec(title: str, *parts: str) -> str:
    return f"### {title}\n\n" + "\n\n".join(p for p in parts if p) + "\n"


def step18_share_at_100k() -> pd.DataFrame:
    """Share of the scorable validation PC-days with a family score of 100,000 or more in step 18 (from its stored family scores)."""
    F = np.load(paths.get_results_dir("mixed_v1") / "scores" / "family_scores.npy", mmap_mode="r")
    fams = list(__import__("yaml").safe_load((paths.get_root() / "configs" / "mixed_families.yaml").read_text())["families"].keys())
    out = []
    for q, f in enumerate(fams):
        v = np.asarray(F[:, S.VAL_AD0:, q])
        have = ~np.isnan(v)
        out.append({"family": f, "step18_pc_days_with_a_score": int(have.sum()), "step18_share_100000_or_more": float((v[have] >= 1e5).mean()) if have.any() else np.nan})
    return pd.DataFrame(out)


def tables() -> Dict[str, str]:
    out: Dict[str, str] = {}
    cfg = S.families_config()["families"]
    # ---- grid
    g = r2("grid_training_weeks_cv")
    rows = [{"rank": int(x.rank), "cap": x.cap, "top_k": x.top_k, "distance": "own only" if x.distance == "own" else "larger of own and peer", "top-3 tickets (held-out folds)": n_(x.cv_top3_tickets),
             "top-1 tickets": n_(x.cv_top1_tickets), "mean out-of-fold ROC-AUC": f"{x.cv_roc_auc_mean:.4f}", "scorable training tickets": n_(x.cv_scorable_tickets)} for x in g.itertuples()]
    out["grid"] = sec("The 8 detector settings on the training weeks (5-fold-by-week cross-validation of F3, W22-W31; validation not used)", md_table(pd.DataFrame(rows)))
    # ---- share at cap
    sh = r2("share_at_cap")
    old = step18_share_at_100k()
    old.to_csv(S.report_dir() / "compare_step18_share_100000.csv", index=False)
    rows = []
    for fam in cfg:
        v = sh[(sh["family"] == fam) & sh["block"].str.startswith("validation")].iloc[0]
        t = sh[(sh["family"] == fam) & sh["block"].str.startswith("training")].iloc[0]
        o = old[old["family"] == fam].iloc[0]
        rows.append({"family": cfg[fam]["label"], "step 18: score 100,000 or more (validation)": f"{o.step18_share_100000_or_more * 100:.1f}%",
                     "mixed_v2: strongest column at the cap (validation)": f"{v.strongest_column_at_cap_share * 100:.1f}%", "mixed_v2: family score at the cap (validation)": f"{v.family_score_at_cap_share * 100:.1f}%",
                     "mixed_v2: strongest column at the cap (training)": f"{t.strongest_column_at_cap_share * 100:.1f}%", "mixed_v2: family score at the cap (training)": f"{t.family_score_at_cap_share * 100:.1f}%"})
    out["cap"] = sec(f"Share of PC-days at the cap per family (scorable PC-days with a family score; cap {int(sh['cap'].iloc[0])}, top {int(sh['top_k'].iloc[0])})", md_table(pd.DataFrame(rows)))
    # ---- detector checks before and after
    a, b = r1("detector_checks"), r2("detector_checks")
    rows = []
    for fam in cfg:
        for x in b[(b["family"] == fam) & (b["related"] | (b["issue"] == "any issue"))].itertuples():
            y = a[(a["family"] == fam) & (a["issue"] == x.issue)].iloc[0]
            rows.append({"family": cfg[fam]["label"], "against": "any issue" if x.issue == "any issue" else SHORT[x.issue],
                         "step 18 ROC-AUC": f"{y.roc_auc:.3f} ({y.roc_auc_lo:.3f}-{y.roc_auc_hi:.3f})", "mixed_v2 ROC-AUC": f"{x.roc_auc:.3f} ({x.roc_auc_lo:.3f}-{x.roc_auc_hi:.3f})",
                         "change": f"{x.roc_auc - y.roc_auc:+.3f}", "rows with a score (v2)": f"{x.rows_with_score * 100:.1f}%"})
    out["detector"] = sec("Detector checks, validation rows (frame sample, 65,943 rows): ROC-AUC of each family score for its related issue(s) and for any issue, step 18 beside mixed_v2 (95% interval from 1,000 resamples of PCs)",
                          md_table(pd.DataFrame(rows)))
    fa, fb = r1("detector_auc_all_issues"), r2("detector_auc_all_issues")
    rows = []
    for fam in cfg:
        rec = {"family": cfg[fam]["label"]}
        for iss in ISSUES:
            ya = fa[(fa["family"] == fam) & (fa["issue"] == iss)]["roc_auc"].iloc[0]
            yb = fb[(fb["family"] == fam) & (fb["issue"] == iss)]["roc_auc"].iloc[0]
            rec[SHORT[iss]] = f"{ya:.3f} / {yb:.3f}"
        rows.append(rec)
    anyr = {"family": "range over families (any issue), step 18 / mixed_v2"}
    anyr.update({"Slow": f"{a[a['issue'] == 'any issue']['roc_auc'].min():.3f}-{a[a['issue'] == 'any issue']['roc_auc'].max():.3f} / {b[b['issue'] == 'any issue']['roc_auc'].min():.3f}-{b[b['issue'] == 'any issue']['roc_auc'].max():.3f}"})
    out["detector_all"] = sec("ROC-AUC of every family score against every issue, step 18 / mixed_v2 (point values; a PC with no reading of the family ranks lowest)", md_table(pd.DataFrame(rows)), anyr["family"] + ": " + anyr["Slow"])
    # ---- naming
    t1a, t1b = r1("table1_named_correctly_long"), r2("table1_named_correctly_long")
    cols = [("F1", "F1 (step 18)", t1a), ("F1", "F1 (v2)", t1b), ("F2", "F2 (step 18)", t1a), ("F2", "F2 (v2)", t1b), ("A3r", "A3r direct", t1b), ("F3", "F3 (step 18)", t1a), ("F3", "F3 (v2)", t1b),
            ("A4", "A4 direct", t1b), ("rule b (own last 3)", "rule b", t1b), ("rule c (random 3)", "rule c", t1b)]
    parts = []
    for scope in SCOPES:
        rows = []
        for m, lab, t in cols:
            x = t[(t["method"] == m) & (t["scope"] == scope) & (t["issue"] == "TOTAL")]
            d = {r.group: r for r in x.itertuples()}
            rows.append({"method": lab, "scorable tickets": n_(d["scorable"].tickets), "top-3 tickets": ci(d["top3"].tickets, d["top3"].tickets_lo, d["top3"].tickets_hi), "top-1 tickets": ci(d["top1"].tickets, d["top1"].tickets_lo, d["top1"].tickets_hi),
                         "top-3 hours": ci(d["top3"].hours, d["top3"].hours_lo, d["top3"].hours_hi), "top-1 hours": ci(d["top1"].hours, d["top1"].hours_lo, d["top1"].hours_hi)})
        parts.append(sec(f"Naming, totals ({scope}); validation W32-W36", md_table(pd.DataFrame(rows))))
        for grp, meas, title in (("top3", "tickets", "top-3 tickets"), ("top1", "tickets", "top-1 tickets"), ("top3", "hours", "top-3 hours"), ("top1", "hours", "top-1 hours")):
            rows = []
            for iss in ["TOTAL"] + ISSUES:
                rec = {"issue": SHORT[iss]}
                sc = t1b[(t1b["method"] == "A4") & (t1b["scope"] == scope) & (t1b["issue"] == iss) & (t1b["group"] == "scorable")]
                rec["scorable"] = n_(sc[meas].iloc[0])
                for m, lab, t in cols[:8]:
                    z = t[(t["method"] == m) & (t["scope"] == scope) & (t["issue"] == iss) & (t["group"] == grp)]
                    rec[lab] = n_(z[meas].iloc[0]) if len(z) else ""
                rows.append(rec)
            parts.append(sec(f"Naming per issue, {title} ({scope})", md_table(pd.DataFrame(rows))))
    out["naming"] = "\n".join(parts)
    # ---- paired
    pa, pb = r1("table2_mixed_against_direct"), r2("table2_mixed_against_direct")
    parts = []
    for scope in SCOPES:
        for contrast in ("F2 minus A3r", "F3 minus A4"):
            rows = []
            for iss in ["TOTAL"] + ISSUES:
                rec = {"issue": SHORT[iss]}
                for lab, t in (("step 18", pa), ("mixed_v2", pb)):
                    for grp in ("top3", "top1"):
                        for meas in ("tickets", "hours"):
                            z = t[(t["scope"] == scope) & (t["contrast"] == contrast) & (t["issue"] == iss) & (t["group"] == grp) & (t["measure"] == meas)]
                            rec[f"{lab} {'top-3' if grp == 'top3' else 'top-1'} {meas}"] = f"{signed(z['a_minus_b'].iloc[0])} ({signed(z['lo'].iloc[0])} to {signed(z['hi'].iloc[0])})" if len(z) else ""
                rows.append(rec)
            parts.append(sec(f"Paired difference {contrast}, step 18 beside mixed_v2 ({scope}; 95% interval from 1,000 paired resamples of PCs)", md_table(pd.DataFrame(rows))))
    out["paired"] = "\n".join(parts)
    # ---- early warning on the whole fleet
    fa, fb = r1("fleet_table1"), r2("fleet_table1")
    ra, rb = r1("random_expectation"), r2("random_expectation")
    names = {"1": "1% of the scorable PCs per week (fleet list)", "5": "5% of the scorable PCs per week (fleet list)", "split": "split budget (1% in total, shared by issue)"}
    parts = []
    for b in ("1", "5", "split"):
        rows = []
        for ver, f, rnd in (("step 18", fa, ra), ("mixed_v2", fb, rb)):
            x = f[(f["budget"].astype(str) == b) & (f["issue"] == "TOTAL")]
            for s in x["setup"].unique():
                if ver == "mixed_v2" and s == "weekly direct A4":
                    continue
                if s == "weekly direct A4" and ver == "step 18":
                    lab = s
                else:
                    lab = f"{s} ({ver})"
                r = x[x["setup"] == s].iloc[0]
                rr = rnd[(rnd["setup"] == s) & (rnd["budget"].astype(str) == b)]
                rows.append({"setup": lab, "alerts": n_(r.alerts), "tickets caught": ci(r.tickets_caught, r.tickets_caught_lo, r.tickets_caught_hi), "share of tickets": f"{r.share_of_tickets * 100:.1f}%",
                             "change vs weekly A4": f"{signed(r.change_tickets)} ({signed(r.change_tickets_lo)} to {signed(r.change_tickets_hi)})" if pd.notna(r.change_tickets) else "", "hours caught": n_(r.hours_caught),
                             "caught per 1,000 alerts": n_(r.tickets_caught_per_1000_alerts, 1), "expected on random PCs": n_(rr["expected_if_the_same_alerts_fell_on_random_PCs"].iloc[0], 1) if len(rr) else ""})
        parts.append(sec(f"Early warning, whole fleet, totals, {names[b]} (1,127 tickets opened 9 Aug - 6 Sep)", md_table(pd.DataFrame(rows))))
    out["fleet"] = "\n".join(parts)
    wa, wb = r1("fleet_table2_warning"), r2("fleet_table2_warning")
    parts = []
    for b in ("1", "5", "split"):
        rows = []
        for ver, w in (("step 18", wa), ("mixed_v2", wb)):
            x = w[(w["budget"].astype(str) == b) & (w["issue"] == "TOTAL")]
            for s in x["setup"].unique():
                if ver == "mixed_v2" and s == "weekly direct A4":
                    continue
                r = x[x["setup"] == s].iloc[0]
                if int(r.tickets_caught) == 0:
                    continue
                rows.append({"setup": s if s == "weekly direct A4" else f"{s} ({ver})", "tickets caught": n_(r.tickets_caught), "median days": n_(r.median_days_of_warning, 1), "mean days": n_(r.mean_days_of_warning, 2),
                             "same day": f"{n_(r['same day'])} ({r['same day share'] * 100:.0f}%)", "1-2 days": f"{n_(r['1-2 days'])} ({r['1-2 days share'] * 100:.0f}%)", "3-6 days": f"{n_(r['3-6 days'])} ({r['3-6 days share'] * 100:.0f}%)"})
        parts.append(sec(f"Days of warning, totals, {names[b]}", md_table(pd.DataFrame(rows))))
    out["warning"] = "\n".join(parts)
    # ---- why
    ya, yb = r1("why_match"), r2("why_match")
    rows = []
    for ver, y in (("step 18", ya), ("mixed_v2", yb)):
        x = y[(y["ticket_issue"] == "TOTAL")]
        for r in x.itertuples():
            if not r.setup.startswith(("F3 list @", "F2 list @", "F3 list (80%)")):
                continue
            rows.append({"setup": f"{r.setup} ({ver})", "caught tickets": n_(r.caught_tickets), "top-2 why matches": f"{n_(r.top2_why_matches)} ({r.top2_why_matches_share * 100:.0f}%)",
                         "top-1 why matches": f"{n_(r.top1_why_matches)} ({r.top1_why_matches_share * 100:.0f}%)", "chance (random pair of families)": f"{r.chance_share_random_pair * 100:.0f}%"})
    out["why"] = sec("The \"why\" (top 2 unusual families) against the ticket's issue, tickets caught by the F3 list and F2 list, step 18 beside mixed_v2", md_table(pd.DataFrame(rows)))
    return out


def build() -> str:
    t = tables()
    text = "# mixed_v2 beside step 18 (mixed_v1), validation W32-W36\n\nCompany data only; counts, hours and shares. Intervals: 95%, 1,000 resamples of PCs.\n\n" + "\n".join(
        t[k] for k in ("grid", "cap", "detector", "detector_all", "naming", "paired", "fleet", "warning", "why"))
    (S.report_dir() / "compare_with_step18.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    print(len(build()))
