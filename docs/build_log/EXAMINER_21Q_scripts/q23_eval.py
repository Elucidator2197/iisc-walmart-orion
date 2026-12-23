"""21-Q items 2 and 3, stage 3: calibrate and measure. Validation Saturdays W32-W36 only; the 21-R definition (base 1,346 scorable tickets; predicted = on the Saturday's list and an issue of the ticket in the PC's top 3).
Variants (name: model set, calibration):
  CUR_last4     current design: A4 fitted on weeks 1-10, isotonic on the out-of-fold scores of weeks 7-10 (W28-W31)
  CUR_all       A4 fitted on weeks 1-10, isotonic on the out-of-fold scores of weeks 1-10 (cross-fitted, option c)
  W1_6_hold     A4 fitted on weeks 1-6, isotonic on its scores of weeks 7-10, which it never saw (option b)
  HIST_last4, HISTPROF_last4 (and _all)   history only; history + PC profile (same calibration as the current design)
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q23_eval.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *
from ew.direct_daily import settings as DS

B = Base()
weeks = make_weeks(B)
# ---- raw scores aligned to the PCs of each week
files = sorted((RES / "scores").glob("chunk*.npz"), key=lambda p: int(p.stem[5:]))
MODELS = ["CUR", "A4_w1_6", "HIST", "HISTPROF"]
pc_all, sat_all, raw = [], [], {m: [] for m in MODELS}
for f in files:
    z = np.load(f)
    pc_all.append(z["pc"]); sat_all.append(z["sat"])
    for m in MODELS:
        raw[m].append(z[m])
pc_all, sat_all = np.concatenate(pc_all), np.concatenate(sat_all)
raw = {m: np.concatenate(v).astype(np.float64) for m, v in raw.items()}
log(f"{len(files)} chunks, {len(pc_all):,} PC-Saturdays")
RAW = {m: [] for m in MODELS}
for i, W in enumerate(weeks):
    sel = np.flatnonzero(sat_all == i)
    ix = pd.Series(sel, index=pc_all[sel]).reindex(W.pos.astype(int))
    assert not ix.isna().any(), f"week {i}: PCs of the saved list missing in the new scores: {int(ix.isna().sum())}"
    assert len(sel) == W.n, (len(sel), W.n)
    for m in MODELS:
        RAW[m].append(raw[m][ix.to_numpy().astype(int)])


def iso(path, variant):
    import json
    return json.loads(path.read_text())[variant]


def apply(raws, fns):
    out = []
    for R in raws:
        C = np.empty(R.shape, np.float64)
        for i in range(K):
            fn = fns[str(i)]
            C[:, i] = np.interp(R[:, i], fn["x"], fn["y"]) if fn else np.nan
        out.append(C)
    return out


wd = DS.sub("models/weekly_A4")
VAR = {"CUR_last4": ("CUR", iso(wd / "isotonic.json", "last4")), "CUR_all": ("CUR", iso(wd / "isotonic.json", "all")),
       "W1_6_hold": ("A4_w1_6", iso(RES / "models" / "A4_w1_6" / "isotonic.json", "holdout")),
       "HIST_last4": ("HIST", iso(RES / "models" / "HIST" / "isotonic.json", "last4")), "HISTPROF_last4": ("HISTPROF", iso(RES / "models" / "HISTPROF" / "isotonic.json", "last4")),
       "HIST_all": ("HIST", iso(RES / "models" / "HIST" / "isotonic.json", "all")), "HISTPROF_all": ("HISTPROF", iso(RES / "models" / "HISTPROF" / "isotonic.json", "all"))}
CAL = {v: apply(RAW[m], fn) for v, (m, fn) in VAR.items()}
# ---- reproduction of the saved scores
saved = [saved_scores(W) for W in weeks]
dif = max(float(np.nanmax(np.abs(CAL["CUR_last4"][i] - saved[i]))) for i in range(5))
same_order = [bool((np.argmax(np.where(weeks[i].O, -np.inf, CAL["CUR_last4"][i]), 1) == np.argmax(np.where(weeks[i].O, -np.inf, saved[i]), 1)).mean() > 0.999) for i in range(5)]
log(f"reproduction of validation_scores.parquet: max |difference| {dif:.2e}; same named issue (>99.9%): {same_order}")
pd.DataFrame([{"max_abs_difference_of_calibrated_scores": dif, "weeks_with_same_named_issue_over_99.9pct": int(sum(same_order))}]).to_csv(OUT / "q23_reproduction_check.csv", index=False)

TN = ticket_table(B, weeks, "new")
bt = Boot(TN)
sc = TN["scor"].to_numpy()
hrs = np.nan_to_num(TN["hours"].to_numpy(float))
INF, HH = {}, {}
for v in VAR:
    INF[v] = [list_info(W, C) for W, C in zip(weeks, CAL[v])]
    HH[v] = hits(TN, weeks, INF[v])
base = "CUR_last4"
rows = []
nb = int(sc.sum())
for v in VAR:
    H = HH[v]
    r = {"variant": v, "base_tickets": nb}
    vecs = {"top3": (H["h3"] & sc).astype(float), "top1": (H["h1"] & sc).astype(float), "pred1": predicted(TN, H, weeks, 1.0).astype(float), "pred5": predicted(TN, H, weeks, 5.0).astype(float)}
    vecs["onlist1"], vecs["onlist5"] = on_list(TN, H, weeks, 1.0).astype(float), on_list(TN, H, weeks, 5.0).astype(float)
    for k, x in vecs.items():
        r[k] = int(x.sum())
        r[k + "_lo"], r[k + "_hi"] = bt.ci(x)
        d = x - {"top3": (HH[base]["h3"] & sc).astype(float), "top1": (HH[base]["h1"] & sc).astype(float), "pred1": predicted(TN, HH[base], weeks, 1.0).astype(float), "pred5": predicted(TN, HH[base], weeks, 5.0).astype(float),
                 "onlist1": on_list(TN, HH[base], weeks, 1.0).astype(float), "onlist5": on_list(TN, HH[base], weeks, 5.0).astype(float)}[k]
        r[k + "_diff_vs_current"] = int(d.sum())
        r[k + "_diff_lo"], r[k + "_diff_hi"] = bt.ci(d)
    r["hours_pred1"], r["hours_pred5"] = float((hrs * vecs["pred1"]).sum()), float((hrs * vecs["pred5"]).sum())
    rows.append(r)
R = pd.DataFrame(rows)
R.to_csv(OUT / "q23_variants_measures.csv", index=False)
pd.set_option("display.width", 250)
print(R[["variant", "base_tickets", "top3", "top3_diff_vs_current", "top3_diff_lo", "top3_diff_hi", "pred1", "pred1_diff_vs_current", "pred1_diff_lo", "pred1_diff_hi", "pred5", "pred5_diff_vs_current", "pred5_diff_lo", "pred5_diff_hi"]].to_string())

# ---- calibration of each variant on the validation Saturdays (mean predicted / observed, per issue; whole fleet = unweighted over scored PCs)
rows = []
tn_sc = TN[TN["scor"]]
for v in VAR:
    for i, issue in enumerate(S.SHORT):
        pred, obs = 0.0, 0.0
        for wi, W in enumerate(weeks):
            C = CAL[v][wi][:, i]
            pred += float(np.nansum(C))
            m = (tn_sc["wi"] == wi).to_numpy()
            rr = tn_sc.loc[m, "row"].to_numpy()
            f = flags(tn_sc[m])[:, i]
            obs += float(pd.Series(f).groupby(rr).max().sum())
        rows.append({"variant": v, "issue": issue, "mean_predicted_chances_sum": pred, "PC_Saturdays_with_a_ticket_of_the_issue": obs, "predicted_over_observed": pred / max(obs, 1)})
pd.DataFrame(rows).to_csv(OUT / "q23_calibration_validation.csv", index=False)

# ---- (d) slots at a calibrated chance of exactly 1.0 on the 1% list
rows = []
for v in ("CUR_last4", "CUR_all", "W1_6_hold", "HIST_last4", "HISTPROF_last4"):
    n_l = nl(weeks, 1.0)
    for wi, W in enumerate(weeks):
        inf = INF[v][wi]
        idx = np.flatnonzero(inf["rank"] < n_l[wi])
        at1 = idx[inf["key"][idx] >= 1.0]
        all1 = int((inf["key"] >= 1.0).sum())
        tk = tn_sc[tn_sc["wi"] == wi]
        fl_by_row = {r: np.stack(g["FLi"].to_numpy()).any(0) for r, g in tk.groupby("row")}
        for iss in range(K):
            sl = at1[inf["named"][at1] == iss]
            if not len(sl):
                continue
            named_hit = sum(bool(fl_by_row.get(r, np.zeros(K, bool))[iss]) for r in sl)
            any_hit = sum(int(r in fl_by_row) for r in sl)
            rows.append({"variant": v, "saturday": str(W.s.date()), "issue": S.SHORT[iss], "slots_on_1pct_list": int(n_l[wi]), "slots_at_exactly_1.0": int(len(sl)), "of_them_raised_the_named_issue": int(named_hit), "of_them_raised_any_of_the_8": int(any_hit),
                         "pcs_at_1.0_in_the_whole_fleet_that_saturday": all1})
D = pd.DataFrame(rows)
D.to_csv(OUT / "q2d_slots_at_exactly_one.csv", index=False)
if len(D):
    S_ = D.groupby(["variant", "issue"]).agg(slots=("slots_at_exactly_1.0", "sum"), named=("of_them_raised_the_named_issue", "sum"), any8=("of_them_raised_any_of_the_8", "sum")).reset_index()
    T_ = D.groupby("variant").agg(slots=("slots_at_exactly_1.0", "sum"), named=("of_them_raised_the_named_issue", "sum"), any8=("of_them_raised_any_of_the_8", "sum")).reset_index()
    S_.to_csv(OUT / "q2d_slots_at_exactly_one_by_issue.csv", index=False)
    T_.to_csv(OUT / "q2d_slots_at_exactly_one_total.csv", index=False)
    print(S_.to_string()); print(T_.to_string())
else:
    print("no slots at exactly 1.0 in any variant")
tot = []
for v in ("CUR_last4", "CUR_all", "W1_6_hold"):
    mx = [float(np.nanmax(INF[v][wi]["key"])) for wi in range(5)]
    n1 = [int((INF[v][wi]["key"] >= 1.0).sum()) for wi in range(5)]
    tot.append({"variant": v, "max_key_by_saturday": ", ".join(f"{m:.4f}" for m in mx), "PCs_at_1.0_by_saturday": ", ".join(map(str, n1)), "list_slots_1pct_by_saturday": ", ".join(map(str, nl(weeks, 1.0)))})
pd.DataFrame(tot).to_csv(OUT / "q2d_top_of_the_list.csv", index=False)
print(pd.DataFrame(tot).to_string())

# ---- ranking quality that calibration cannot change: ROC-AUC of the raw scores per issue (whole fleet, label = a ticket of the issue in the 21-R window), to separate model strength from calibration
from sklearn.metrics import roc_auc_score
rows = []
Fm = flags(tn_sc)
lab = []
for wi, W in enumerate(weeks):
    L_ = np.zeros((W.n, K), bool)
    m = (tn_sc["wi"] == wi).to_numpy()
    rr = tn_sc.loc[m, "row"].to_numpy()
    for r_, f_ in zip(rr, Fm[m]):
        L_[r_] |= f_
    lab.append(L_)
Lall = np.concatenate(lab)
for m in MODELS:
    Rm = np.concatenate(RAW[m])
    for i in range(K):
        y = Lall[:, i]
        rows.append({"model": m, "issue": S.SHORT[i], "PC_Saturdays": len(y), "with_a_ticket": int(y.sum()), "roc_auc_raw": float(roc_auc_score(y, Rm[:, i])) if y.sum() > 0 else np.nan})
A = pd.DataFrame(rows)
A.to_csv(OUT / "q23_raw_auc_per_issue.csv", index=False)
print(A.pivot(index="issue", columns="model", values="roc_auc_raw").round(4).to_string())
