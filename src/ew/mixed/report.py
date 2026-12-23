"""Tables of mixed_v1 on the validation Saturdays W32-W36 (never the test or live weeks). Counts, hours and shares only: no PC, user or ticket identifier, no ticket text.

report_frame  Part 1 (detector checks), naming (top 3 and top 1; tickets and hours; per issue; with and without the 15 bulk-closed Freezing tickets), mixed against direct (paired), early warning on the
              frame sample (fleet flag at 0.1 .. 5% and the split budget), ROC-AUC and average precision, the logistic-regression quick check. Direct models are the registered runs of direct_v1 (A3r, A4) with
              their isotonic functions refitted on the last four training weeks like the mixed ones, so that only the architecture differs.
report_fleet  the whole fleet (about 289,000 scorable PCs a Saturday), the alert simulation of direct_daily_v1: the Saturday fusion lists at 1%, 5% and the split budget against weekly direct A4;
              daily event triggers alone; Saturday list + daily triggers within one budget; days of warning; the "why" families and how often they match the ticket's issue.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct import config as CF
from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.direct.run import get_world
from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as MSR
from ew.frame_v3b import measures as MS
from ew.frame_v3b import rows as RW
from ew.frame_v3b import tickets as TK
from ew.mixed import alerts as AL
from ew.mixed import features as FT
from ew.mixed import run as MR
from ew.mixed import settings as S
from ew.mixed import triggers as TG

MIXED = {"F1": f"{S.CONTEST}_F1", "F2": f"{S.CONTEST}_F2", "F3": f"{S.CONTEST}_F3"}
QUICK = {"F2": f"{S.CONTEST}_quick_lr_F2", "F3": f"{S.CONTEST}_quick_lr_F3"} if S.CONTEST == "mixed_v1" else {}
DIRECT = {"A3r": "direct_v1_A3r", "A4": "direct_v1_A4"}
PAIRS = [("F2", "A3r"), ("F3", "A4")]
TRIG_PCTS = [1.0, 5.0]
OPEN_DAYS_OVER_UNIVERSE = 7.0 / 29.0          # an alert covers 7 of the 29 days of the ticket universe
QUICK_MARGIN = 0.02


def n_(x, d: int = 0) -> str:
    return f"{x:,.{d}f}" if pd.notna(x) else "n/a"


def ci(v, lo, hi, d: int = 0) -> str:
    return f"{n_(v, d)} ({n_(lo, d)}-{n_(hi, d)})"


def signed(x, d: int = 0) -> str:
    return "n/a" if pd.isna(x) else f"{x:+,.{d}f}"


def md_table(df: pd.DataFrame, cols: Optional[List[str]] = None) -> str:
    cols = cols or list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if (not isinstance(r[c], str) and pd.isna(r[c])) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def out_dir():
    return S.report_dir()


def latest_run(experiment: str) -> Optional[Dict[str, Any]]:
    """The newest ok experiment run (never a search run) of that experiment name."""
    idx = RG.read_index()
    x = idx[(idx["status"] == "ok") & (idx["kind"] == "experiment") & (idx["experiment"] == experiment)].sort_values("date")
    return None if not len(x) else x.iloc[-1].to_dict()


# ------------------------------------------------------------------------------------------------ frame-based
class Frame:
    def __init__(self, log=CF.log):
        self.log = log
        self.w = get_world(1)
        self.mult, self.codes = DM.boot_multiplicities(self.w)
        self.store = FT.Store()
        self.sv: Dict[str, pd.DataFrame] = {}
        self.raw: Dict[str, np.ndarray] = {}
        self.cal: Dict[str, np.ndarray] = {}
        self.run_id: Dict[str, str] = {}
        for k, e in {**MIXED, **{f"{kk} logistic regression (default)": v for kk, v in QUICK.items()}}.items():
            r = latest_run(e)
            if r is None:
                log(f"no run of {e}")
                continue
            d = RG.runs_root() / r["run_id"]
            sv = pd.read_parquet(d / "scores_validation.parquet")
            assert (sv["pc_key"].to_numpy() == self.w.rows_v["pc_key"].to_numpy()).all()
            self.raw[k] = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
            self.cal[k] = sv[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
            self.run_id[k] = r["run_id"]
        for k, e in DIRECT.items():
            r = latest_run(e)
            d = RG.runs_root() / r["run_id"]
            sv = pd.read_parquet(d / "scores_validation.parquet")
            oof = pd.read_parquet(d / "scores_oof.parquet")
            assert (sv["pc_key"].to_numpy() == self.w.rows_v["pc_key"].to_numpy()).all()
            raw = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
            from ew.direct_daily import step0 as S0
            cal = np.full(raw.shape, np.nan)
            for i in range(S.K):
                iso = S0.fit_iso(oof, i, MR.CAL_WEEKS)
                if iso is not None:
                    ok = ~np.isnan(raw[:, i])
                    cal[ok, i] = iso.predict(raw[ok, i])
            self.raw[k], self.cal[k], self.run_id[k] = raw, cal, r["run_id"]
        self.hit = {k: DM.hits_of(self.w, c) for k, c in self.cal.items()}
        self.rule_hit = DM.rule_hits(self.w)
        ctx = self.w.ctx
        self.H = np.where(np.isnan(ctx.H), 0.0, ctx.H)

    def methods(self) -> List[str]:
        return [m for m in ["F1", "F2", "F3", "A3r", "A4", "F2 logistic regression (default)", "F3 logistic regression (default)"] if m in self.cal]

    # -------------------------------------------------------------- Part 1
    def detector_checks(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """ROC-AUC (95% interval, 1,000 PC resamples) of each family score on the validation rows for the issues the brief relates to it and for any issue; the full 12 x 8 matrix with AUC."""
        rows = self.w.rows_v
        fams = self.store.families
        cfg = S.families_config()["families"]
        X = self.store.lookup(rows["pc_key"], rows["ref_day"])
        wt = rows["weight"].to_numpy(float)
        full, rel = [], []
        for f, fam in enumerate(fams):
            s = np.where(np.isnan(X[:, f]), -1.0, X[:, f]).astype(float)       # a PC with no reading of the family scores lowest
            mat = np.repeat(s[:, None], S.K, axis=1)
            r = DM.roc_ap(self.w, fam, mat, {}, self.mult, self.codes)
            r["family"] = fam
            full.append(r)
            prep = MS.prep_scores(s)
            y = rows["label"].to_numpy(float)
            a, p = MS.auc_ap(y, wt, prep)
            ba, bp = [], []
            for b in range(self.mult.shape[0]):
                x, z = MS.auc_ap(y, wt, prep, self.mult[b][self.codes])
                ba.append(x), bp.append(z)
            any_row = {"family": fam, "label": cfg[fam]["label"], "issue": "any issue", "roc_auc": a, "roc_auc_lo": np.nanpercentile(ba, 2.5), "roc_auc_hi": np.nanpercentile(ba, 97.5),
                       "average_precision": p, "rows_with_score": float(np.mean(~np.isnan(X[:, f]))), "related": False}
            rel.append(any_row)
            for i in cfg[fam]["issues"]:
                q = r[r["issue"] == S.ISSUES[i]].iloc[0]
                rel.append({"family": fam, "label": cfg[fam]["label"], "issue": S.ISSUES[i], "roc_auc": q["roc_auc"], "roc_auc_lo": q["roc_auc_lo"], "roc_auc_hi": q["roc_auc_hi"],
                            "average_precision": q["average_precision"], "rows_with_score": float(np.mean(~np.isnan(X[:, f]))), "related": True})
        return pd.DataFrame(rel), pd.concat(full, ignore_index=True)

    # -------------------------------------------------------------- naming
    def naming(self) -> pd.DataFrame:
        parts = []
        for m in self.methods():
            h3, h1 = self.hit[m]
            parts.append(DM.table1(self.w, m, h3, h1, {"run_id": self.run_id.get(m, "")}))
        for n, (h3, h1) in self.rule_hit.items():
            parts.append(DM.table1(self.w, n, h3, h1, {"run_id": ""}))
        return pd.concat(parts, ignore_index=True)

    def paired(self) -> pd.DataFrame:
        parts = []
        for a, b in PAIRS:
            parts.append(DM.table2(self.w, a, b, self.hit[a], self.hit[b]))
        for q, base in (("F2 logistic regression (default)", "F2"), ("F3 logistic regression (default)", "F3")):
            if q in self.hit:
                parts.append(DM.table2(self.w, q, base, self.hit[q], self.hit[base]))
        return pd.concat(parts, ignore_index=True)

    def early_warning(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        trn = TK.block_tickets(self.w.P, "train", self.w.order)
        train_fit = np.array([float(trn[f"t{i}"].sum()) for i in range(S.K)])
        fl, sp, spi = [], [], []
        for m in self.methods():
            if m.endswith("(default)"):
                continue
            fl.append(DM.fleet_flag(self.w, m, self.cal[m], {"arm": m}, rankings=("probability",)))
            row, per = DM.split_budget(self.w, m, self.cal[m], train_fit, {"arm": m})
            sp.append(pd.DataFrame([row])), spi.append(per)
        fl.append(DM.fleet_flag_rules(self.w))
        return pd.concat(fl, ignore_index=True), pd.concat(sp, ignore_index=True), pd.concat(spi, ignore_index=True)

    def roc_ap(self) -> pd.DataFrame:
        parts = []
        for m in self.methods():
            if m.endswith("(default)"):
                continue
            parts.append(DM.roc_ap(self.w, m, self.raw[m], {}, self.mult, self.codes))
        return pd.concat(parts, ignore_index=True)

    def quick(self) -> pd.DataFrame:
        rows = []
        for s_, q in (("F2", "F2 logistic regression (default)"), ("F3", "F3 logistic regression (default)")):
            if q not in self.hit:
                continue
            h3, h1 = self.hit[q]
            b3, b1 = self.hit[s_]
            rows.append({"input_set": s_, "algorithm": "logistic regression", "setting": "library default C=1 (class weight balanced)", "top3_tickets": int(h3.sum()), "top1_tickets": int(h1.sum()),
                         "top3_hours": float(self.H[h3].sum()), "xgboost_top3_tickets": int(b3.sum()), "xgboost_top1_tickets": int(b1.sum()), "xgboost_top3_hours": float(self.H[b3].sum()),
                         "top3_difference_tickets": int(h3.sum() - b3.sum()), "top3_difference_relative": float((h3.sum() - b3.sum()) / b3.sum()),
                         "more_than_2_percent_better": bool((h3.sum() - b3.sum()) / b3.sum() > QUICK_MARGIN)})
        return pd.DataFrame(rows)


def report_frame(log=CF.log) -> Dict[str, Any]:
    t0 = time.time()
    F = Frame(log)
    od = out_dir()
    rel, full = F.detector_checks()
    rel.to_csv(od / "detector_checks.csv", index=False)
    full.to_csv(od / "detector_auc_all_issues.csv", index=False)
    log("report_frame: detector checks done")
    t1 = F.naming()
    t1.to_csv(od / "table1_named_correctly_long.csv", index=False)
    t2 = F.paired()
    t2.to_csv(od / "table2_mixed_against_direct.csv", index=False)
    fl, sp, spi = F.early_warning()
    fl.to_csv(od / "early_warning_fleet_flag_frame.csv", index=False)
    sp.to_csv(od / "early_warning_split_budget_frame.csv", index=False)
    spi.to_csv(od / "early_warning_split_budget_by_issue_frame.csv", index=False)
    roc = F.roc_ap()
    roc.to_csv(od / "roc_auc_average_precision.csv", index=False)
    qc = F.quick()
    qc.to_csv(od / "quick_check_logistic_regression.csv", index=False)
    log(f"report_frame: done in {time.time() - t0:.0f} s")
    return {"F": F, "rel": rel, "full": full, "t1": t1, "t2": t2, "fl": fl, "sp": sp, "spi": spi, "roc": roc, "qc": qc}


# ------------------------------------------------------------------------------------------------ whole fleet
def fam_issue_matrix(store: FT.Store) -> np.ndarray:
    cfg = S.families_config()["families"]
    M = np.zeros((len(store.families), S.K), dtype=bool)
    for f, fam in enumerate(store.families):
        for i in cfg[fam]["issues"]:
            M[f, i] = True
    return M


def why_families(alerts: pd.DataFrame, store: FT.Store, qtab: np.ndarray) -> np.ndarray:
    """[alerts, 2] the two most unusual families of the PC on the alert day: the highest percentiles of its 12 family scores against the training distribution of each family (a trigger's own family first)."""
    r = store.row_of[alerts["pc"].to_numpy()]
    ad = alerts["ad"].to_numpy()
    X = np.asarray(store.F[r, ad, :], dtype=np.float64)
    pct = np.full(X.shape, -1.0)
    for f in range(X.shape[1]):
        ok = ~np.isnan(X[:, f])
        pct[ok, f] = np.searchsorted(qtab[f], X[ok, f]) / qtab.shape[1]
    trig = alerts["src"].to_numpy() == 1
    pct[np.flatnonzero(trig), alerts["fam"].to_numpy()[trig]] = 2.0
    return np.argsort(-pct, axis=1, kind="stable")[:, :2]


def chance_match(M: np.ndarray) -> np.ndarray:
    """Per issue: the share of random pairs of families (of 12) with at least one family related to the issue."""
    nf = M.shape[0]
    m = M.sum(0)
    tot = nf * (nf - 1) / 2
    return np.array([1.0 - ((nf - mi) * (nf - mi - 1) / 2) / tot for mi in m])


def why_match_rows(name: str, U, alerts: pd.DataFrame, which: np.ndarray, caught: np.ndarray, why: np.ndarray, M: np.ndarray) -> List[Dict[str, Any]]:
    union = np.stack([M[why[:, 0]] | M[why[:, 1]]], axis=0)[0] if len(why) else np.zeros((0, S.K), bool)
    first = M[why[:, 0]] if len(why) else np.zeros((0, S.K), bool)
    sel = U.m7 & caught
    t = np.flatnonzero(sel)
    a = which[t]
    prim = U.prim[t]
    rows = []
    chance = chance_match(M)
    ai = alerts["issue"].to_numpy()
    for i in [-1] + list(range(S.K)):
        g = (prim == i) if i >= 0 else np.ones(len(t), bool)
        n = int(g.sum())
        rec = {"setup": name, "ticket_issue": S.ISSUES[i] if i >= 0 else "TOTAL", "caught_tickets": n,
               "top2_why_matches": int(union[a[g], prim[g]].sum()) if n else 0, "top1_why_matches": int(first[a[g], prim[g]].sum()) if n else 0,
               "top2_why_matches_any_issue_of_ticket": int((union[a[g]] & U.flags[t[g]]).any(1).sum()) if n else 0}
        for k in ("top2_why_matches", "top1_why_matches", "top2_why_matches_any_issue_of_ticket"):
            rec[k + "_share"] = rec[k] / n if n else np.nan
        rec["chance_share_random_pair"] = float(chance[i]) if i >= 0 else float(np.mean(chance[prim])) if n else np.nan
        rows.append(rec)
    return rows


def split_alert_count(alerts: pd.DataFrame) -> Tuple[float, np.ndarray]:
    return MSR.pool_alerts(alerts)


def report_fleet(log=CF.log) -> Dict[str, Any]:
    t0 = time.time()
    from ew.frame_v3b import static as SC
    w = get_world(1)
    U = MSR.Universe(w)
    store = FT.Store() if S.CONTEST == "mixed_v1" else FT.Store("trigger_scores")        # mixed_v2: the triggers and the "why" read the family scores with the PC-days at the cap told apart (grid_v2.write_trigger_scores)
    P = w.P
    L = SC.long_tickets(P, SC.open_forever(P))
    _, scor = EL.scorable()
    n_sat = np.array([int(scor[:, S.VAL_AD0 + 5 + 7 * k].sum()) for k in range(5)])
    trn = TK.block_tickets(P, "train", w.order)
    train_fit = np.array([float(trn[f"t{i}"].sum()) for i in range(S.K)])
    shares = DM.split_shares(train_fit)
    od = out_dir()
    from ew.direct_daily import settings as DS
    src = {"weekly direct A4": AL.SatSource.from_recommended("weekly direct A4", DS.sub("recommended") / "validation_scores.parquet")}
    for k, e in MIXED.items():
        src[f"{k} list"] = AL.SatSource.from_parquet(f"{k} list", S.sub("saturday") / f"scores_{e}.parquet")
    log(f"report_fleet: scorable PCs on the five Saturdays {n_sat.tolist()}; universe U7 {int(U.m7.sum())} tickets; split shares {np.round(shares, 3).tolist()}")
    base_name = "weekly direct A4"
    res: Dict[str, Dict[str, pd.DataFrame]] = {}
    alerts_of: Dict[Tuple[str, str], pd.DataFrame] = {}
    meta_of: Dict[Tuple[str, str], Dict[str, Any]] = {}
    # ---- Saturday lists alone (step 17 style): 1%, 5%, split
    for b in ("1", "5", "split"):
        for name, sc in src.items():
            a = AL.simulate_split(sc, store, L, n_sat, shares) if b == "split" else AL.simulate(sc, None, store, L, n_sat, float(b), log=log)
            alerts_of[(name, b)] = a
    # ---- triggers
    trig_tabs, trig_auc = [], None
    qtab = None
    for pct in TRIG_PCTS:
        tr20, tab20, auc = TG.build(store, pct, AL.TRIGGER_SHARE, log)
        tr100, tab100, _ = TG.build(store, pct, 1.0, log)
        trig_auc = auc if trig_auc is None else trig_auc
        qtab = tr20.qtab
        trig_tabs += [tab20.assign(mode="triggers, 20% of the budget"), tab100.assign(mode="triggers, whole budget")]
        b = str(int(pct))
        alerts_of[("triggers alone (20% of the budget)", b)] = AL.simulate(None, tr20, store, L, n_sat, pct, log=log)
        alerts_of[("F3 list (80%) + daily triggers (20%)", b)] = AL.simulate(src["F3 list"], tr20, store, L, n_sat, pct, log=log)
        alerts_of[("F2 list (80%) + daily triggers (20%)", b)] = AL.simulate(src["F2 list"], tr20, store, L, n_sat, pct, log=log)
        alerts_of[("triggers alone (whole budget)", b)] = AL.simulate(None, tr100, store, L, n_sat, pct, log=log)
        log(f"report_fleet: triggers at {pct:g}% simulated")
    pd.concat(trig_tabs, ignore_index=True).to_csv(od / "triggers_thresholds.csv", index=False)
    trig_auc.to_csv(od / "triggers_training_auc.csv", index=False)
    # ---- measures
    t_rows, w_rows, why_rows, fam_rows, wk_rows = [], [], [], [], []
    M = fam_issue_matrix(store)
    caught_of, warn_of = {}, {}
    for (name, b), a in alerts_of.items():
        c, wd, which = AL.catch_detail(U, a, 7)
        caught_of[(name, b)], warn_of[(name, b)] = c, wd
        if name != base_name and b in ("1", "5") and len(a):
            why = why_families(a, store, qtab)
            why_rows += why_match_rows(f"{name} @ {b}%", U, a, which, c, why, M)
            alert_match = float((M[why[:, 0]] | M[why[:, 1]])[np.arange(len(a)), a["issue"].to_numpy()].mean())
            why_rows.append({"setup": f"{name} @ {b}%", "ticket_issue": "ALL ALERTS (alert's own issue)", "caught_tickets": len(a), "top2_why_matches_share": alert_match})
    for b in ("1", "5", "split"):
        base_c = caught_of[(base_name, b)]
        base_n, _ = split_alert_count(alerts_of[(base_name, b)])
        for (name, bb), a in alerts_of.items():
            if bb != b:
                continue
            n_al, n_by = split_alert_count(a)
            rows = MSR.table1(U, name, caught_of[(name, b)], None if name == base_name else base_c, n_al, n_by, base_n, {"budget": b})
            t_rows += rows
            w_rows += MSR.warning_table(U, name, caught_of[(name, b)], warn_of[(name, b)], {"budget": b})
            if name != base_name and b in ("1", "5") and len(a):
                a2 = a.assign(week=(a["ad"] - S.VAL_AD0) // 7)
                for k, g in a2.groupby(["week", "src"]):
                    wk_rows.append({"setup": name, "budget": b, "week": int(k[0]) + 1, "source": "trigger" if k[1] == 1 else "Saturday list", "alerts": len(g)})
    # triggers by family
    for pct in TRIG_PCTS:
        b = str(int(pct))
        for name in ("triggers alone (20% of the budget)", "F3 list (80%) + daily triggers (20%)"):
            a = alerts_of[(name, b)]
            a = a[a["src"] == 1]
            for f, fam in enumerate(store.families):
                af = a[a["fam"] == f]
                c, _, _ = AL.catch_detail(U, af, 7)
                sel = U.m7 & c
                fam_rows.append({"setup": name, "budget": b, "family": fam, "issue_named": S.ISSUES[int(af["issue"].iloc[0])] if len(af) else "", "alerts": len(af), "tickets_caught": int(sel.sum()),
                                 "hours_caught": float(U.H[sel].sum()), "tickets_caught_per_1000_alerts": float(sel.sum() / len(af) * 1000) if len(af) else np.nan})
    tflag = U.flags[U.m7].sum(0).astype(float)                                   # tickets of each issue in the universe (a ticket can fit several issues)
    exp_rows = []
    for (name, b), a in alerts_of.items():
        if b in ("1", "5") and len(a):
            n_by = np.bincount(a["issue"].to_numpy(), minlength=S.K).astype(float)
            exp = float((n_by * tflag).sum() * OPEN_DAYS_OVER_UNIVERSE / n_sat.mean())
            exp_rows.append({"setup": name, "budget": b, "alerts": len(a), "tickets_caught": int((U.m7 & caught_of[(name, b)]).sum()), "expected_if_the_same_alerts_fell_on_random_PCs": exp})
    pd.DataFrame(exp_rows).to_csv(od / "random_expectation.csv", index=False)
    pd.DataFrame(t_rows).to_csv(od / "fleet_table1.csv", index=False)
    pd.DataFrame(w_rows).to_csv(od / "fleet_table2_warning.csv", index=False)
    pd.DataFrame(why_rows).to_csv(od / "why_match.csv", index=False)
    pd.DataFrame(fam_rows).to_csv(od / "triggers_by_family.csv", index=False)
    pd.DataFrame(wk_rows).to_csv(od / "alerts_per_week.csv", index=False)
    json.dump({"n_sat": n_sat.tolist(), "split_pct": shares.tolist(), "u7_tickets": int(U.m7.sum()), "u7_hours": float(U.H[U.m7].sum())}, open(od / "context.json", "w"), indent=1)
    # keep the alerts' "why" for step 19 (counts only: universe positions are not identifiers but the file holds no key)
    save = []
    for (name, b), a in alerts_of.items():
        if name in ("F3 list", "F3 list (80%) + daily triggers (20%)", "triggers alone (20% of the budget)") and b in ("1", "5") and len(a):
            why = why_families(a, store, qtab)
            fam = store.families
            save.append(pd.DataFrame({"setup": name, "budget": b, "ad": a["ad"].to_numpy(), "issue": a["issue"].to_numpy(), "source": np.where(a["src"] == 1, "trigger", "Saturday list"),
                                      "why_1": [fam[k] for k in why[:, 0]], "why_2": [fam[k] for k in why[:, 1]]}))
    if save:
        pd.concat(save, ignore_index=True).to_parquet(S.sub("for_step19") / "alerts_why_validation.parquet", index=False)
    log(f"report_fleet: done in {time.time() - t0:.0f} s")
    return {"t": pd.DataFrame(t_rows), "w": pd.DataFrame(w_rows), "why": pd.DataFrame(why_rows), "fam": pd.DataFrame(fam_rows)}
