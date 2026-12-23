"""Block 2 of step 22-W: right fix type and right team on the test weeks with the SAVED LTRH rankers (no refit), the history-only graph rebuilt on every Saturday from the tickets resolved before it, PCs without
history added at query time, close notes assigned to the saved fix-type centres.

  python -m ew.final_v1 block2 gate         the extended world must reproduce the saved week-15 alerts of 21-D4 (top 3 fix types and teams of all 2,890 alerts)
  python -m ew.final_v1 block2 validation   validation W32-W36 (cut 12 Sep): family signals as in 21-L, then the like-for-like variant without the PC's family links on the day
  python -m ew.final_v1 block2 test         test W37-W41, once

Given the issue: the ticket's first issue; end to end: the PC's list and top 3 issues of the direct model (frozen list, shares 0.1 / 0.25 / 1 / 5 %), then the ranker's top 3 for (PC, the matched issue, Saturday).
Known label: a resolved ticket with a close note whose type is one of the 41 kept types (fix), a resolved ticket with an assignment group (team; a group outside the saved 205 is known and never hit).
Hours = resolved minus opened, no cap; a ticket without a resolved time has a label of neither kind and no hours.
"""

from __future__ import annotations

import json
import os
import sys
import time

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")

import lightgbm as lgb
import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.final_v1 import evaluate as EV
from ew.final_v1 import kgx
from ew.final_v1 import lift
from ew.final_v1 import settings as S
from ew.kg_v2 import evaluate as E2

ALERTS = S.root().parent / "kgh_v1" / "alerts_w15"
SHARES = [0.1, 0.25, 1.0, 5.0]
METHODS = ["B1", "B2", "B3", "PRH", "LTRH"]
MNAME = {"B1": "B1 issue popularity", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own last label", "PRH": "walk alone (history-only graph)", "LTRH": "ranker with graph (saved LTRH)"}
TNAME = {"fixtype": "right fix type", "team": "right team"}
t0 = time.time()


def top3(sc):
    return np.argsort(-sc, 1, kind="stable")[:, :3]


def load_models():
    meta = json.loads((ALERTS / "LTRH_models.json").read_text())
    boosters = {k: lgb.Booster(model_file=str(ALERTS / meta["kinds"][k]["model_file"])) for k in K.KINDS}
    return meta, boosters


def reset_now_families(W, on: bool):
    from ew.kg import query as QU
    W.ctx.why = QU.Why() if on else kgx.NullWhy()
    W._ctx, W._graph, W._day, W._graph_h = {}, {}, {}, {}


# ------------------------------------------------------------------------------------------------ gate
def gate():
    S.log(f"block 2 gate: the extended world must give the saved top 3 of the 2,890 week-15 alerts; estimate about 6 min, under 0.1 GB; free disk {S.free_gb():.1f} GB")
    W = kgx.world(now_families=True, log=S.log)
    meta, boosters = load_models()
    old = pd.read_parquet(ALERTS / "alerts_w15_all_ltrh.parquet")
    Q = pd.DataFrame({"pc": old["pc_key"].to_numpy(), "issue": old["issue"].to_numpy().astype(int), "day": pd.Timestamp("2026-09-05")})
    kgx.add_pcs(W, list(Q["pc"]))
    res = kgx.score(W, Q, meta, boosters, S.log)
    rec = {"alerts": int(len(Q)), "table": W.info}
    bad = np.zeros(len(Q), bool)
    for kind, pre, cls in (("fixtype", "fix", W.target["fixtype"].classes), ("team", "team", W.target["team"].classes)):
        t3 = top3(res[kind]["LTRH"])
        same = np.ones(len(Q), bool)
        for j in range(3):
            same &= np.array([cls[i] == o for i, o in zip(t3[:, j], old[f"{pre}{j + 1}"])])
        rec[kind] = {"identical_top3_in_order": int(same.sum()), "different": int((~same).sum())}
        bad |= ~same
    rec["different_by_model_status"] = old.loc[bad, "model_status"].value_counts().to_dict()
    rec["all_identical"] = bool(not bad.any())
    out = S.report_dir() / "part2_gate.json"
    out.write_text(json.dumps(rec, indent=1, default=str))
    S.log(f"gate: fix types identical {rec['fixtype']['identical_top3_in_order']} of {len(Q)}, teams {rec['team']['identical_top3_in_order']}; different by model status {rec['different_by_model_status']}")
    return rec


# ------------------------------------------------------------------------------------------------ evaluation
def labels_of(W, tks: np.ndarray):
    t = W.table
    row_of = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
    r = row_of.reindex(tks).to_numpy()
    assert not np.isnan(r).any(), "a ticket of the test table is missing from the extended world"
    r = r.astype(int)
    out = {}
    for kind in K.KINDS:
        tg = W.target[kind]
        pos = {c: j for j, c in enumerate(tg.classes)}
        lab = tg.labels[r]
        out[kind] = {"label": lab, "known": np.array([x is not None for x in lab]), "true": np.array([pos.get(x, -1) if x is not None else -2 for x in lab])}
    return out


class Rates:
    def __init__(self, Pd):
        self.bt = Pd.bt
        self.w = Pd.bt.BW[:, Pd.bt.codes]

    def rate(self, g, x):
        den = (self.w * g).sum(1)
        b = (self.w * (g * x)).sum(1) / np.maximum(den, 1)
        v = float(x[g].mean()) if g.any() else np.nan
        return v, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def run_period(name: str, Pd, W, meta, boosters, family_note: str):
    log = S.log
    T = Pd.T
    n = len(T)
    lab = labels_of(W, T["tk"].to_numpy())
    kgx.add_pcs(W, list(T["pc"]))
    R = Rates(Pd)
    out_dir = S.report_dir() / name
    out_dir.mkdir(parents=True, exist_ok=True)
    sat = pd.to_datetime(T["s"]).astype("datetime64[ns]")
    first = T["first"].to_numpy().astype(int)
    # ---- counts
    cnt = [{"item": "tickets of the 8 issues opened day 1-7 after a Saturday of the period", "tickets": n},
           {"item": "of them scorable by the direct model (the PC was scored that Saturday)", "tickets": int(Pd.sc.sum())},
           {"item": "with a resolved time", "tickets": int(Pd.has_hours.sum())},
           {"item": "with a known fix type (close note, one of the 41 kept types)", "tickets": int(lab["fixtype"]["known"].sum())},
           {"item": "with a known fix type, without the 9 note-only types", "tickets": int((lab["fixtype"]["known"] & ~pd.Series(lab["fixtype"]["label"]).isin(kgx.NOTE_ONLY).to_numpy()).sum())},
           {"item": "with a known team (resolved, assignment group)", "tickets": int(lab["team"]["known"].sum())},
           {"item": "known team outside the 205 saved teams (never a hit)", "tickets": int((lab["team"]["true"] == -1).sum())}]
    pd.DataFrame(cnt).to_csv(out_dir / "kg_counts.csv", index=False)
    # ---- given the issue (the ticket's first issue)
    Qg = pd.DataFrame({"pc": T["pc"].to_numpy(), "issue": first, "day": sat}).drop_duplicates().reset_index(drop=True)
    qg = pd.DataFrame({"pc": T["pc"].to_numpy(), "issue": first, "day": sat}).merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
    log(f"{name}: given the issue: {len(Qg):,} distinct queries for {n:,} tickets")
    SG = kgx.score(W, Qg, meta, boosters, log)
    rows, prow, irow = [], [], []
    hits = {}
    for kind in K.KINDS:
        true = lab[kind]["true"]
        for m in METHODS:
            hits[(kind, m)] = E2.hit_arrays(SG[kind][m][qg], true)
    note_only = pd.Series(lab["fixtype"]["label"]).isin(kgx.NOTE_ONLY).to_numpy()
    for kind in K.KINDS:
        known = lab[kind]["known"]
        subsets = [("all tickets with a known label", known)]
        if kind == "fixtype":
            subsets.append(("real fixes only (9 note-only types out)", known & ~note_only))
        for sname, g in subsets:
            for m in METHODS:
                for meas, mn in (("h3", "hit_at_3"), ("h1", "hit_at_1")):
                    v, lo, hi = R.rate(g, hits[(kind, m)][meas].astype(float))
                    rows.append({"target": TNAME[kind], "subset": sname, "method": m, "method_name": MNAME[m], "measure": mn, "tickets": int(g.sum()), "right_tickets": int(hits[(kind, m)][meas][g].sum()), "value": v, "lo": lo, "hi": hi})
            for a, b in (("LTRH", "B3"), ("LTRH", "B1"), ("LTRH", "B2"), ("LTRH", "PRH")):
                for meas, mn in (("h3", "hit_at_3"), ("h1", "hit_at_1")):
                    d = hits[(kind, a)][meas].astype(float) - hits[(kind, b)][meas].astype(float)
                    v, lo, hi = R.rate(g, d)
                    prow.append({"target": TNAME[kind], "subset": sname, "a": a, "b": b, "measure": mn, "tickets": int(g.sum()), "a_minus_b_points": 100 * v, "lo_points": 100 * lo, "hi_points": 100 * hi,
                                 "a_minus_b_tickets": int(round(d[g].sum()))})
        g = known
        for i in range(EV.K):
            gi = g & (first == i)
            if not gi.any():
                continue
            for m in ("B1", "B3", "LTRH"):
                v, lo, hi = R.rate(gi, hits[(kind, m)]["h3"].astype(float))
                irow.append({"target": TNAME[kind], "issue": EV.ISSUES[i], "method": m, "tickets": int(gi.sum()), "right_tickets": int(hits[(kind, m)]["h3"][gi].sum()), "hit_at_3": v, "lo": lo, "hi": hi})
    pd.DataFrame(rows).to_csv(out_dir / "kg_given_issue.csv", index=False)
    pd.DataFrame(prow).to_csv(out_dir / "kg_given_issue_paired.csv", index=False)
    pd.DataFrame(irow).to_csv(out_dir / "kg_given_issue_per_issue.csv", index=False)
    # ---- end to end on the frozen list
    e_rows, ep_rows = [], []
    base_n = int(Pd.sc.sum())
    hrs = Pd.hrs
    F = Pd.F
    matched_all, qe_all = {}, {}
    for s in SHARES:
        pm = Pd.predicted(s, "direct")
        matched = np.full(n, -1)
        for i in np.flatnonzero(pm):
            top = Pd.weeks[int(T["wi"].iat[i])].top3[int(T["row"].iat[i])]
            for j in top:
                if F[i, j]:
                    matched[i] = j
                    break
        assert (matched[pm] >= 0).all()
        matched_all[s] = (pm, matched)
    qe = pd.concat([pd.DataFrame({"pc": T["pc"].to_numpy()[pm], "issue": mt[pm], "day": sat[pm]}) for pm, mt in matched_all.values()]).drop_duplicates().reset_index(drop=True)
    log(f"{name}: end to end: {len(qe):,} distinct alert queries for the lists")
    SE = kgx.score(W, qe, meta, boosters, log)
    qrow = pd.DataFrame({"pc": T["pc"].to_numpy(), "issue": first, "day": sat})
    for s in SHARES:
        pm, mt = matched_all[s]
        mq = pd.DataFrame({"pc": T["pc"].to_numpy(), "issue": mt, "day": sat}).merge(qe.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
        ok = {}
        for kind in K.KINDS:
            true = lab[kind]["true"]
            for m in METHODS:
                h = np.zeros(n, bool)
                ix = np.flatnonzero(pm)
                h[ix] = E2.hit_arrays(SE[kind][m][mq[ix].astype(int)], true[ix])["h3"]
                ok[(kind, m)] = h
        for kind in K.KINDS:
            known = lab[kind]["known"]
            subsets = [("all tickets with a known label", known)]
            if kind == "fixtype":
                subsets.append(("real fixes only (9 note-only types out)", known & ~note_only))
            for sname, g in subsets:
                for m in METHODS:
                    c = pm & g & ok[(kind, m)]
                    v, lo, hi = Pd.fmt(c.astype(float))
                    h_, hlo, hhi = Pd.fmt(c.astype(float), hours=True)
                    e_rows.append({"list_pct": s, "target": TNAME[kind], "subset": sname, "method": m, "method_name": MNAME[m], "base_tickets": base_n, "predicted_tickets": int(pm.sum()), "predicted_with_a_known_label": int((pm & g).sum()),
                                   "right_issue_and_label_in_top3": int(c.sum()), "lo": lo, "hi": hi, "pct_of_base": 100 * c.sum() / base_n, "pct_of_predicted_with_label": 100 * c.sum() / max(int((pm & g).sum()), 1),
                                   "hours": h_, "hours_lo": hlo, "hours_hi": hhi, "right_tickets_without_hours": int((c & ~Pd.has_hours).sum())})
                for a, b in (("LTRH", "B3"), ("LTRH", "B1"), ("LTRH", "B2")):
                    d = (pm & g & ok[(kind, a)]).astype(float) - (pm & g & ok[(kind, b)]).astype(float)
                    v, lo, hi = Pd.fmt(d)
                    h_, hlo, hhi = Pd.fmt(d, hours=True)
                    ep_rows.append({"list_pct": s, "target": TNAME[kind], "subset": sname, "a": a, "b": b, "a_minus_b_tickets": v, "lo": lo, "hi": hi, "a_minus_b_hours": h_, "hours_lo": hlo, "hours_hi": hhi})
    pd.DataFrame(e_rows).to_csv(out_dir / "kg_end_to_end.csv", index=False)
    pd.DataFrame(ep_rows).to_csv(out_dir / "kg_end_to_end_paired.csv", index=False)
    # per-ticket table (no names): what the later block reads
    tk = pd.DataFrame({"tk": T["tk"].to_numpy(), "s": sat, "first": first, "wi": T["wi"].to_numpy(), "scor": Pd.sc, "hours": T["hours"].to_numpy(float)})
    for kind in K.KINDS:
        tk[f"true_{kind}"] = lab[kind]["true"]
        for m in METHODS:
            tk[f"h3_{kind}_{m}"] = hits[(kind, m)]["h3"]
            tk[f"h1_{kind}_{m}"] = hits[(kind, m)]["h1"]
    tk.to_parquet(S.sub("kg") / f"{name}_tickets.parquet", index=False)
    (out_dir / "kg_setup.json").write_text(json.dumps({"family_signals": family_note, "table": W.info, "given_issue_queries": int(len(Qg)), "end_to_end_queries": int(len(qe)), "seconds": round(time.time() - t0, 1)}, indent=1, default=str))
    log(f"{name}: block 2 tables written to {out_dir}")


def run(which: str):
    S.log(f"block 2 [{which}]: estimate about 15 min, under 0.1 GB; free disk {S.free_gb():.1f} GB")
    if S.free_gb() < S.MIN_FREE_GB:
        S.log("STOP: free disk under 5 GB")
        sys.exit(2)
    meta, boosters = load_models()
    W = kgx.world(now_families=True, log=S.log)
    if which == "validation":
        Pd = EV.Period("validation", "validation", S.VALIDATION, pd.Timestamp("2026-09-12"))
        run_period("validation", Pd, W, meta, boosters, "stored family scores (as 21-L)")
        reset_now_families(W, False)
        run_period("validation_nofam", Pd, W, meta, boosters, "PC family links on the day and family seeds removed; past tickets keep their family state (like the test)")
    elif which == "test":
        Pd = EV.Period("test", "test", S.TEST, S.TEST[-1] + pd.Timedelta(days=8))
        reset_now_families(W, True)
        run_period("test", Pd, W, meta, boosters, "no stored family score after 6 Sep: no family link on the day, no family seed; past tickets before 7 Sep keep their state")
    elif which == "v2_validation":                       # corrected run: scores/validation_v2 (identical to the saved scores), read caps lifted
        lift.apply(S.TEST)
        Pd = EV.Period("v2_validation", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"))
        run_period("v2_validation", Pd, W, meta, boosters, "stored family scores (as 21-L)")
        reset_now_families(W, False)
        run_period("v2_validation_nofam", Pd, W, meta, boosters, "PC family links on the day and family seeds removed; past tickets keep their family state (like the test)")
    elif which == "v2_test":                             # primary test 12, 19, 26 Sep; 3 and 10 Oct separately as the stale-data check; no family links
        lift.apply(S.TEST)
        reset_now_families(W, False)
        note = "no family scores after 6 Sep: no family link on the day, no family seed; past tickets before 7 Sep keep their state"
        for nm, sats in (("v2_test_primary", S.TEST[:3]), ("v2_test_overlap", S.TEST[1:3]), ("v2_stale_03oct", S.TEST[3:4]), ("v2_stale_10oct", S.TEST[4:5])):
            Pd = EV.Period(nm, "test_v2", sats, sats[-1] + pd.Timedelta(days=8))
            run_period(nm, Pd, W, meta, boosters, note)
    else:
        raise ValueError(which)
    S.log(f"block 2 [{which}] done in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
