"""Part 1 of compare_v1, the measures on validation (W32-W36): for every KG algorithm with its chosen setting and for the built choice (kg_v2 G1, the PageRank of step 19e on the same labels):
(a) given the ticket's true issue: hit@1, hit@3, MRR per target and issue, with 95% intervals (1,000 resamples of PCs) and paired differences between algorithms;
(b) end to end, direct A4 and mixed F3: tickets and hours named in the top 3 / top 1 AND the actual label in the method's top 3 / first;
(c) the weekly Saturday fleet lists at 1% and 5%: of the tickets caught, those whose actual label is in the method's top 3, with tickets, hours and days of warning.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.frame_v3b import measures as MS
from ew.kg import evaluate as EV
from ew.kg_v2 import evaluate as E2

METHODS = K.ORDER + ["BUILT"]
MNAME = {**K.NAMES, "BUILT": "built choice: PageRank of step 19e (G1)"}


def all_scores(P: K.Prep) -> Dict[Tuple[str, str], np.ndarray]:
    out = {}
    for kind in K.KINDS:
        for m in K.ORDER:
            out[(kind, m)] = K.chosen_scores(P, m, kind)
        out[(kind, "BUILT")] = K.built_scores(P, kind)
    return out


def given_true_issue(P: K.Prep, scores: Dict) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rows, pair_rows = [], []
    for kind in K.KINDS:
        sel = (P.pairs["issue"] == P.pairs["prim"]).to_numpy() & P.pairs[f"known_{kind}"].to_numpy()
        sub = P.pairs[sel].reset_index(drop=True)
        qs = P.val_qk[sel]
        true = sub[f"true_{kind}"].to_numpy()
        mult = E2.mult_for(sub["pc"].to_numpy())
        H = {m: E2.hit_arrays(scores[(kind, m)][qs], true) for m in METHODS}
        groups = [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]
        for lab, g in groups:
            for m in METHODS:
                for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                    x = H[m][meas].astype(float)
                    v, lo, hi = E2.interval(mult, g, x)
                    rec = {"target": kind, "algorithm": m, "issue": lab, "measure": mn, "tickets": int(g.sum()), "value": v, "lo": lo, "hi": hi}
                    d = x - H["BUILT"][meas].astype(float)
                    if m != "BUILT":
                        dv, dlo, dhi = E2.interval(mult, g, d)
                        rec.update({"minus_built": dv, "minus_built_lo": dlo, "minus_built_hi": dhi})
                    rows.append(rec)
        for a in METHODS:
            for b in METHODS:
                if a >= b:
                    continue
                for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3")):
                    d = H[a][meas].astype(float) - H[b][meas].astype(float)
                    v, lo, hi = E2.interval(mult, groups[0][1], d)
                    pair_rows.append({"target": kind, "a": a, "b": b, "measure": mn, "a_minus_b": v, "lo": lo, "hi": hi})
    return pd.DataFrame(rows), pd.DataFrame(pair_rows)


def end_to_end(P: K.Prep, scores: Dict) -> Tuple[pd.DataFrame, pd.DataFrame]:
    ctx = P.w.ctx
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    rows, pair_rows = [], []
    for kind in K.KINDS:
        known_t = np.zeros(len(ctx.t), bool)
        known_t[P.pairs["ticket"].to_numpy()[P.pairs[f"known_{kind}"].to_numpy()]] = True
        for arch, m_ in EV.ARCH.items():
            cal = ctx.F.cal[m_]
            h3, h1 = ctx.F.hit[m_]
            fl = {m: E2.flags_for(ctx, P.pairs, P.val_qk, scores[(kind, m)], kind, cal) for m in METHODS}
            for m, f in fl.items():
                rows.append({"target": kind, "architecture": arch, "algorithm": m, "scorable_tickets_with_a_known_label": int((known_t & w.has_row).sum()), **EV.named_row(ctx, h3, h1, f)})
            for a in METHODS:
                for b in METHODS:
                    if a >= b:
                        continue
                    d = fl[a][0].astype(float) - fl[b][0].astype(float)
                    V = np.column_stack([d, d * H]) * w.has_row[:, None]
                    B = MS.resample(w, V)
                    pair_rows.append({"target": kind, "architecture": arch, "a": a, "b": b, "right3_top3_tickets_a_minus_b": float(V[:, 0].sum()), "lo": float(np.percentile(B[:, 0], 2.5)), "hi": float(np.percentile(B[:, 0], 97.5)),
                                      "hours_a_minus_b": float(V[:, 1].sum()), "hours_lo": float(np.percentile(B[:, 1], 2.5)), "hours_hi": float(np.percentile(B[:, 1], 97.5))})
    return pd.DataFrame(rows), pd.DataFrame(pair_rows)


def alert_tables(P: K.Prep, scores: Dict) -> pd.DataFrame:
    ctx = P.w.ctx
    U = P.info["U"]
    trow = ctx.row_of_tk.reindex(ctx.t["tk"].to_numpy()).to_numpy()
    rows = []
    for kind in K.KINDS:
        tg = P.w.target[kind]
        pos = {c: j for j, c in enumerate(tg.classes)}
        lab = [tg.labels[int(r)] if r == r else None for r in trow]
        truth = np.array([pos.get(x, -1) if x is not None else -2 for x in lab])
        for key, r in P.info["runs"].items():
            if key.startswith("rule b"):
                continue
            arch, pct = key.split("@")
            sel = (P.aq["setup"] == key).to_numpy()
            ts = P.aq["ticket"].to_numpy()[sel]
            fl = {}
            for m in METHODS:
                h = E2.hit_arrays(scores[(kind, m)][P.val_qa[sel]], truth[ts])
                f = np.zeros(len(ctx.t), bool)
                f[ts] = h["h3"]
                fl[m] = f
            known = np.zeros(len(ctx.t), bool)
            known[ts] = truth[ts] >= -1
            for m, f in fl.items():
                ar = EV.alert_row(U, r["caught"], r["warn"], f)
                rec = {"target": kind, "setup": key, "architecture": arch, "budget_pct": int(pct), "algorithm": m, "caught_with_a_known_label": int((U.m7 & r["caught"] & known).sum()), **ar}
                rows.append(rec)
    return pd.DataFrame(rows)


def per_setting_tables() -> Tuple[pd.DataFrame, pd.DataFrame]:
    cv, val = [], []
    for m in K.ORDER:
        store = SR.Store("kg", m)
        for kind in K.KINDS:
            recs = [store.get(f.stem) for f in sorted(store.dir.glob(f"*_{kind}.json"))]
            best = max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))
            for r in recs:
                f = r["fold_top3_tickets"]
                cv.append({"algorithm": m, "target": kind, "setting_index": r["setting_index"], "setting": str(r["setting"]), "fold1": f[0], "fold2": f[1], "fold3": f[2], "fold4": f[3], "fold5": f[4],
                           "cv_top3_tickets": r["cv_top3_tickets"], "cv_tickets_with_a_label": r["cv_tickets_with_a_label"], "chosen": r["setting_index"] == best["setting_index"], "seconds": r["seconds"]})
                v = r["validation_not_used_for_choosing"]
                val.append({"algorithm": m, "target": kind, "setting_index": r["setting_index"], "setting": str(r["setting"]), "validation_tickets": v["tickets"], "named_in_top3": v["named_in_top3"], "hit_at_1": v["hit_at_1"],
                            "hit_at_3": v["hit_at_3"], "mrr": v["mrr"], "chosen_by_training_weeks": r["setting_index"] == best["setting_index"], "note": "validation not used for choosing"})
    return pd.DataFrame(cv), pd.DataFrame(val)


def run(log=S.log) -> None:
    t0 = time.time()
    P = K.Prep(log)
    scores = all_scores(P)
    od = S.report_dir()
    cv, val = per_setting_tables()
    cv.to_csv(od / "kg_cv_training_weeks.csv", index=False)
    val.to_csv(od / "kg_validation_all_settings.csv", index=False)
    a, ap = given_true_issue(P, scores)
    a.to_csv(od / "kg_a_given_true_issue.csv", index=False)
    ap.to_csv(od / "kg_a_paired.csv", index=False)
    b, bp = end_to_end(P, scores)
    b.to_csv(od / "kg_b_end_to_end.csv", index=False)
    bp.to_csv(od / "kg_b_paired.csv", index=False)
    c = alert_tables(P, scores)
    c.to_csv(od / "kg_c_alert_lists.csv", index=False)
    P.w.generic_report.to_csv(od / "kg_generic_types_dropped.csv", index=False)
    log(f"KG tables written in {time.time() - t0:.0f} s")
