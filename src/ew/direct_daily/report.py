"""Tables of direct_daily_v1 from the scored validation days: the alert simulation of every setup, Tables 1 to 4, the naming results, the registry rows."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as MS
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as S
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as FM
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK

FAMILIES = ["A3r_rc", "A4_rc", "A3r_base", "A4_base"]
SELECTORS = ["w1", "w3", "w7", "soonest"]
BUDGETS = ["1", "5", "split"]
WEEKLY_OF = {"A3r_rc": "A3r", "A3r_base": "A3r", "A4_rc": "A4", "A4_base": "A4"}
SETNAME = {"A3r": "A3r", "A4": "A4"}


def sname(cadence: str, source: str, selector: str, budget: str) -> str:
    return f"{cadence}|{source}|{selector}|{budget}"


def all_setups() -> List[AL.Setup]:
    out = [AL.Setup(sname("daily", f, sel, b), f, "daily", sel, b) for f in FAMILIES for sel in SELECTORS for b in BUDGETS]
    out += [AL.Setup(sname("weekly", s, "w7", b), s, "weekly", "w7", b) for s in ("A3r", "A4") for b in BUDGETS]
    return out


def calibration_variant() -> str:
    return "last4" if json.loads((S.sub("step0") / "decisions.json").read_text())["calibration"] == "last4" else "all"


def score_matrix_for_rows(w, store: AL.Store, cal: AL.Calibrators, source: str, window: int = 7, weekly: bool = False) -> np.ndarray:
    """[rows of the weekly validation frame, 8] calibrated scores of the daily (window) or weekly models on the rows' PC and Saturday (the same PC-Saturdays step 16 scored)."""
    rows = w.rows_v
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    pci = pos.reindex(rows["pc_key"].to_numpy()).fillna(-1).astype(int).to_numpy()
    jd = ((pd.to_datetime(rows["ref_day"]) - S.VAL_FIRST).dt.days).to_numpy()
    out = np.full((len(rows), S.K), np.nan)
    wi = S.WINDOWS.index(window)
    for j in np.unique(jd):
        m = np.flatnonzero(jd == j)
        if weekly:
            p, raw = store.sat_pc(int(j)), cal.cal_weekly(source, store.sat_raw(source, int(j)))
        else:
            p, raw = store.day(int(j)), cal.cal_family(source, store.day_raw(source, int(j)))[:, wi, :]
        where = pd.Series(np.arange(len(p)), index=p)
        r = where.reindex(pci[m]).to_numpy()
        ok = ~np.isnan(r)
        out[m[ok]] = raw[r[ok].astype(int)]
    return out


def naming(w, store, cal) -> pd.DataFrame:
    rows = []
    # step 16 as published (calibration on all training weeks) and the refitted weekly models under the calibration of this step
    for s, exp in (("A3r", "direct_v1_A3r"), ("A4", "direct_v1_A4")):
        r = RG.latest(exp)
        sv = pd.read_parquet(RG.runs_root() / r["run_id"] / "scores_validation.parquet")
        c = sv[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
        t = S0.named_by_issue(w, c)
        t.insert(0, "method", f"weekly {s}, step 16 as published (all training weeks)")
        rows.append(t)
        t = S0.named_by_issue(w, score_matrix_for_rows(w, store, cal, s, weekly=True))
        t.insert(0, "method", f"weekly {s}, refitted, calibration of this step")
        rows.append(t)
    for f in FAMILIES:
        for win in S.WINDOWS:
            t = S0.named_by_issue(w, score_matrix_for_rows(w, store, cal, f, win))
            t.insert(0, "method", f"daily {f}, {win}-day window, scored on the Saturday")
            rows.append(t)
    return pd.concat(rows, ignore_index=True)


def run(log=S.log, variant: str = None, subdir: str = None) -> Dict[str, Any]:
    t0 = time.time()
    variant = variant or calibration_variant()
    w = DM.world(1)
    U = MS.Universe(w)
    store = AL.Store(FAMILIES)
    cal = AL.Calibrators(variant)
    P = w.P
    L = SC.long_tickets(P, SC.open_forever(P))
    u = EL.universe()
    cnt, scor = EL.scorable()
    sat_j = [j for j, d in enumerate(SCR.VAL_DAYS) if d.weekday() == 5]
    n_sat = np.array([int(scor[:, EL.VAL_AD0 + j].sum()) for j in sat_j])
    trn = TK.block_tickets(P, "train", w.order)
    train_fit = np.array([float(trn[f"t{i}"].sum()) for i in range(S.K)])
    shares = {"split_pct": AL.split_shares_pct(train_fit), "train_tickets": train_fit, "n_sat": n_sat}
    log(f"report: calibration '{variant}'; scorable PCs on the five Saturdays {n_sat.tolist()}; split shares {np.round(shares['split_pct'], 3).tolist()}; universe U7 {int(U.m7.sum())} tickets, U14 {int(U.m14.sum())}")
    setups = all_setups()
    alerts = AL.simulate(setups, store, cal, L, n_sat, shares, log)
    res = {}
    for s in setups:
        a = alerts[s.name]
        c7, w7 = U.catch(a, 7)
        c14, w14 = U.catch(a, 14)
        n, nb = MS.pool_alerts(a)
        res[s.name] = {"setup": s, "alerts": a, "c7": c7, "w7": w7, "c14": c14, "w14": w14, "n": n, "nb": nb}
    out_dir = S.report_dir() / subdir if subdir else S.report_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    t1, t2, t3, t4 = [], [], [], []
    for s in setups:
        r = res[s.name]
        meta = {"input_set": s.source, "cadence": s.cadence, "window_selector": s.selector, "budget": s.budget}
        base = None
        if s.cadence == "daily":
            base = res[sname("weekly", WEEKLY_OF[s.source], "w7", s.budget)]
        t1 += MS.table1(U, s.name, r["c7"], None if base is None else base["c7"], r["n"], r["nb"], 0.0 if base is None else base["n"], meta)
        t2 += MS.warning_table(U, s.name, r["c7"], r["w7"], meta)
        # Table 4: the 14-day view on U14
        V7, lab = MS.cells(U, r["c7"], U.m14)
        V14, _ = MS.cells(U, r["c14"], U.m14)
        for j in range(0, len(lab), 3):
            t4.append({**meta, "setup": s.name, "issue": lab[j][0], "tickets_in_universe": V7[:, j].sum(), "caught_within_7_days": V7[:, j + 1].sum(), "caught_within_14_days": V14[:, j + 1].sum(),
                       "hours_within_7_days": V7[:, j + 2].sum(), "hours_within_14_days": V14[:, j + 2].sum(), "alerts": r["n"] if lab[j][0] == "TOTAL" else float(r["nb"][S.ISSUES.index(lab[j][0])])})
        # Table 3: with the recent-change inputs against without
        if s.cadence == "daily" and s.source.endswith("_rc"):
            b = res[sname("daily", s.source.replace("_rc", "_base"), s.selector, s.budget)]
            Va, labels = MS.cells(U, r["c7"], U.m7)
            Vb, _ = MS.cells(U, b["c7"], U.m7)
            Bd = U.boot(Va - Vb)
            for j in range(0, len(labels), 3):
                t3.append({**meta, "setup": s.name, "issue": labels[j][0], "with_recent_change_tickets": Va[:, j + 1].sum(), "without_tickets": Vb[:, j + 1].sum(), "change_tickets": Va[:, j + 1].sum() - Vb[:, j + 1].sum(),
                           "change_tickets_lo": np.percentile(Bd[:, j + 1], 2.5), "change_tickets_hi": np.percentile(Bd[:, j + 1], 97.5), "with_hours": Va[:, j + 2].sum(), "without_hours": Vb[:, j + 2].sum(),
                           "change_hours": Va[:, j + 2].sum() - Vb[:, j + 2].sum(), "change_hours_lo": np.percentile(Bd[:, j + 2], 2.5), "change_hours_hi": np.percentile(Bd[:, j + 2], 97.5),
                           "alerts_with": r["n"], "alerts_without": b["n"]})
    pd.DataFrame(t1).to_csv(out_dir / "table1_tickets_caught.csv", index=False)
    pd.DataFrame(t2).to_csv(out_dir / "table2_days_of_warning.csv", index=False)
    pd.DataFrame(t3).to_csv(out_dir / "table3_recent_change_inputs.csv", index=False)
    pd.DataFrame(t4).to_csv(out_dir / "table4_14_day_view.csv", index=False)
    nm = naming(w, store, cal)
    nm.to_csv(out_dir / "naming_top3_top1.csv", index=False)
    # alerts per setup (counts) for the record
    pd.DataFrame([{"setup": k, "alerts": v["n"], **{f"alerts_{S.ISSUES[i]}": v["nb"][i] for i in range(S.K)}} for k, v in res.items()]).to_csv(out_dir / "alert_counts.csv", index=False)
    json.dump({"calibration": variant, "n_sat": n_sat.tolist(), "split_pct": shares["split_pct"].tolist(), "u7": int(U.m7.sum()), "u14": int(U.m14.sum()), "u7_hours": float(U.H[U.m7].sum())}, open(out_dir / "context.json", "w"), indent=1)
    log(f"report: tables written in {time.time() - t0:.0f} s")
    return {"res": res, "naming": nm, "U": U}
