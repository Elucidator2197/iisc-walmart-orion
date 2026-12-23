"""24-M item 2: hardware model X baseline lists against the model's lists, validation weeks 11-15 (1,346 scorable) and test weeks 16-18 (747 scorable, opened once for items d and e).
Model X = the hardware model with the most Driver reinstall tickets (reports/examiner_21q/q8_top_models_driver.csv, first row; as ew.final_v1.evaluate.tower).
  a. X-only: every scored PC of model X, named with the 3 issues most common on model X's training-week tickets (tickets of the 8 issues opened in the training Saturdays' weeks, W22-W31; issues already open on a PC are skipped, as in every list of the project);
     if the list size is smaller than the number of model-X PCs: model-X PCs ranked by tickets of the 8 issues in the last 90 days (the 'rule a' ranking of EV.Period, same tie-break). Larger: model-X part only, no fill.
  b. X-first: a, then filled from the 90-day rule list (rank_a order, PCs already listed skipped), those PCs named by their own last three issues (rule b naming of EV.Period).
Paired differences: model list minus b, 95%, 1,000 PC resamples (seed 7). Hours = resolved minus opened, no cap."""
import os, sys, time, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S, lift
from ew.dashboard import build_cache as BC, settings as DSET
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
OUT = ROOT / "reports/m_24m"; K = 8
tower = pd.read_csv(DSET.REP / "examiner_21q" / "q8_top_models_driver.csv")["model"].iloc[0]
Pv = EV.Period("m24m_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lg)
lift.apply(S.TEST)
Pt = EV.Period("m24m_test", "test_v2", S.TEST[:3], S.TEST[2] + pd.Timedelta(days=8), log=lg)
assert int(Pv.sc.sum()) == 1346 and int(Pt.sc.sum()) == 747
SH = [0.25, 1.0, 5.0]; tg = lambda s: str(s).replace(".", "p")
# ---- naming of model X: tickets of the 8 issues on model-X PCs in the training weeks
P, order = BC.load_population(); tt = P[P["any_target"] & P["sat"].isin(DSET.TRAIN_SATURDAYS)]
regP = BC.registry(tt["pc"].to_numpy()); tx = tt[(regP["model"].to_numpy() == tower)]
cnt = np.array([int(tx[f"t{i}"].sum()) for i in range(K)]); POSX = np.empty(K); POSX[np.lexsort((np.arange(K), -cnt))] = np.arange(K)     # rank of each issue on model X (0 = most common)
json.dump({"tickets_model_X_training_weeks": int(len(tx)), "tickets_per_issue_index": cnt.tolist(), "training_saturdays": [str(x.date()) for x in DSET.TRAIN_SATURDAYS]}, open(OUT / "item2_model_x_training_counts.json", "w"))
lg(f"model X training-week tickets: {len(tx)}; per issue {cnt.tolist()}")

def build(Pd):
    """per-week model-X row masks and the X naming; per-ticket X flag."""
    for W in Pd.weeks:
        W.isX = (BC.registry(W.keys)["model"].to_numpy() == tower)
        M = np.where(W.O, -np.inf, 8.0 - POSX[None, :]); W.topX = np.argsort(-M, axis=1, kind="stable")[:, :3]
        W.ordr = np.empty(W.n, int); W.ordr[W.rank_a] = np.arange(W.n)                      # rows by the 90-day ranking, best first
    T = Pd.T; Pd.tX = np.zeros(len(T), bool)
    for i, W in enumerate(Pd.weeks):
        m = ((T["wi"] == i) & T["scor"]).to_numpy(); Pd.tX[m] = W.isX[T.loc[m, "row"].to_numpy()]
    return Pd
Pv, Pt = build(Pv), build(Pt)

def lists(Pd, share):
    """returns predicted flags (per ticket) for model, a, b, plus per-week composition."""
    T = Pd.T; wi = T["wi"].to_numpy(); n = len(T); onA = np.zeros(n, bool); onB = np.zeros(n, bool); okX = np.zeros(n, bool); isXt = np.zeros(n, bool); comp = []
    for i, W in enumerate(Pd.weeks):
        nl = int(Pd.nl(share)[i]); xr = W.ordr[W.isX[W.ordr]]; A = xr[:nl]
        inA = np.zeros(W.n, bool); inA[A] = True; inB = inA.copy()
        fill = 0
        if nl > len(A):
            rest = W.ordr[~inA[W.ordr]][: nl - len(A)]; inB[rest] = True; fill = len(rest)
        m = ((T["wi"] == i) & T["scor"]).to_numpy(); rr = T.loc[m, "row"].to_numpy(); f = Pd.F[m]
        okX[m] = np.take_along_axis(f, W.topX[rr], axis=1).any(1); onA[m] = inA[rr]; onB[m] = inB[rr]; isXt[m] = W.isX[rr]
        comp.append(dict(saturday=str(W.s.date()), list_pct=share, list_size=nl, scored_pcs=W.n, model_X_pcs_scored=int(W.isX.sum()), a_listed=int(len(A)), b_model_X_part=int(len(A)), b_filled=int(fill)))
    hit = np.where(isXt, okX, T["hB3"].to_numpy()); sc = Pd.sc
    return dict(model=Pd.predicted(share), a=sc & onA & okX, b=sc & onB & hit), comp

def table(Pd, name):
    rows, comps = [], []
    for s in SH:
        L, comp = lists(Pd, s); comps += comp
        for k, lab in (("model", "model (frozen list)"), ("a", "a. X-only"), ("b", "b. X-first")):
            v = L[k]; c, clo, chi = Pd.fmt(v); h, hlo, hhi = Pd.fmt(v, True); r = dict(frame=name, list_pct=s, list=lab, tickets_predicted=int(c), lo=clo, hi=chi, base=int(Pd.sc.sum()), hours=h, hours_lo=hlo, hours_hi=hhi, base_hours=float(Pd.hrs[Pd.sc].sum()))
            if k != "b":
                d = L["model"].astype(float) - L["b"].astype(float) if k == "model" else None
                if d is not None:
                    dl, dh = Pd.bt.ci(d); r.update(model_minus_b=float(d.sum()), diff_lo=dl, diff_hi=dh)
                    dh_ = Pd.hrs * d; a_, b_ = Pd.bt.ci(dh_); r.update(hours_model_minus_b=float(dh_.sum()), hdiff_lo=a_, hdiff_hi=b_)
            rows.append(r)
        # a against b too (extra)
        d = L["a"].astype(float) - L["b"].astype(float); dl, dh = Pd.bt.ci(d); rows.append(dict(frame=name, list_pct=s, list="a minus b", tickets_predicted=float(d.sum()), lo=dl, hi=dh))
    return pd.DataFrame(rows), pd.DataFrame(comps)
TV, CV = table(Pv, "validation"); TT, CT = table(Pt, "test")
TV.to_csv(OUT / "item2_lists_validation.csv", index=False); TT.to_csv(OUT / "item2_lists_test.csv", index=False); pd.concat([CV.assign(frame="validation"), CT.assign(frame="test")]).to_csv(OUT / "item2_list_composition.csv", index=False)
# ---- c. inside model X, validation (and test for reference)
def inside(Pd, name, sizes):
    rows = []
    X = Pd.tX & Pd.sc
    for s in sizes:
        L, _ = lists(Pd, s); r = dict(frame=name, list_pct=s, X_scorable=int(X.sum()), X_scorable_hours=float(Pd.hrs[X].sum()), model_predicts_on_X=int((L["model"] & X).sum()), a_predicts_on_X=int((L["a"] & X).sum()), b_predicts_on_X=int((L["b"] & X).sum()),
                                     model_predicts_all=int(L["model"].sum()), model_predicts_not_X=int((L["model"] & ~Pd.tX).sum()))
        rows.append(r)
    return rows
IN = pd.DataFrame(inside(Pv, "validation", [0.1, 0.25, 1.0, 5.0]) + inside(Pt, "test", [0.1, 0.25, 1.0, 5.0])); IN.to_csv(OUT / "item2_inside_x.csv", index=False)
# ---- d, e. weekly rate and test Saturdays
rows = []
for nm, Pd, wk0 in (("validation", Pv, 11), ("test", Pt, 16)):
    T = Pd.T; wi = T["wi"].to_numpy()
    for i, W in enumerate(Pd.weeks):
        m = (wi == i) & Pd.sc; key = np.where(W.O, -np.inf, W.C).max(1); top = float(key.max()); nl01 = int(Pd.nl(0.1)[i]); on01 = (W.rank < nl01)
        rows.append(dict(frame=nm, study_week=wk0 + i, saturday=str(W.s.date()), scored_pcs=W.n, model_X_pcs_scored=int(W.isX.sum()), X_scorable_tickets=int((m & Pd.tX).sum()), all_scorable_tickets=int(m.sum()),
                         list01_size=nl01, list01_on_X=int((on01 & W.isX).sum()), top_calibrated_chance=top, alerts_at_top_chance=int((key == top).sum()), alerts_at_top_chance_on_X=int(((key == top) & W.isX).sum()),
                         list1_size=int(Pd.nl(1.0)[i]), list1_on_X=int(((W.rank < Pd.nl(1.0)[i]) & W.isX).sum())))
WK = pd.DataFrame(rows); WK.to_csv(OUT / "item2_weekly_x.csv", index=False)
d = {"test_X_pcs_scored_distinct": int(len(set(np.concatenate([W.keys[W.isX] for W in Pt.weeks])))), "test_X_pc_saturdays": int(sum(W.isX.sum() for W in Pt.weeks)), "test_X_scorable_tickets": int((Pt.tX & Pt.sc).sum()),
     "val_X_pcs_scored_distinct": int(len(set(np.concatenate([W.keys[W.isX] for W in Pv.weeks])))), "val_X_pc_saturdays": int(sum(W.isX.sum() for W in Pv.weeks)), "val_X_scorable_tickets": int((Pv.tX & Pv.sc).sum()),
     "val_pc_saturdays": int(Pv.NSC.sum()), "test_pc_saturdays": int(Pt.NSC.sum()), "val_pred_1pct": int(Pv.predicted(1.0).sum()), "test_pred": {str(s): int(Pt.predicted(s).sum()) for s in (0.1, 0.25, 1.0, 5.0)}}
json.dump(d, open(OUT / "item2_facts.json", "w"), indent=1); lg(json.dumps(d))
pd.set_option("display.width", 250, "display.max_columns", 30)
print(TV.round(1).to_string()); print(TT.round(1).to_string()); print(IN.to_string()); print(WK.to_string())
