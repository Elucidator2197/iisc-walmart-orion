"""21-Q3 items 3, 5 and 8(a)/(c) on the 21-R base: saved direct-model scores (results of the weekly A4 list) only; nothing is trained or scored. Validation W32-W36, training W22-W31; tables are cut at 12 Sep on load (q_common).
Item 3: baselines outside Slow: (a) the best fixed three of the seven non-Slow issues chosen on training tickets, (b) the three non-Slow issues with most training tickets.
Item 5: the tower model with and without its PCs: right issue in the top 3, tickets predicted at 1% and 5% (the list is refilled from below when the PCs are removed).
Item 8(c)/(a): tickets of the base that are not resolved before 7 Sep (team label cut), and which tickets enter the mean hours.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q3_q5_q8a.py"""
import itertools
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
import q_common as QC
from q_common import *

OUT3 = QC.S.REP / "examiner_21q3"
OUT3.mkdir(parents=True, exist_ok=True)
B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
sc = TN["scor"].to_numpy()
bt = Boot(TN)
BWT = bt.BW[:, bt.codes]


def rci(v, mask):
    """95% interval (points) of the rate sum(v * mask) / sum(mask) over the 1,000 PC resamples (the denominator is resampled too)."""
    b = (BWT @ (np.asarray(v, np.float32) * mask)) / np.maximum(BWT @ mask.astype(np.float32), 1)
    return 100 * float(np.percentile(b, 2.5)), 100 * float(np.percentile(b, 97.5))

F_ = flags(TN)
first = TN["first"].to_numpy()
pd.set_option("display.width", 250)
log(f"base {int(sc.sum())}, right issue in top 3 {int((H['h3'] & sc).sum())}, predicted 1% {int(predicted(TN, H, weeks, 1.0).sum())}, 5% {int(predicted(TN, H, weeks, 5.0).sum())}")
assert int(sc.sum()) == 1346 and int((H["h3"] & sc).sum()) == 1143

# =============================================================================================== item 3
tt = B.tt
tr = tt[(tt["opened"] >= "2026-05-30") & (tt["opened"] < "2026-08-08")].copy()
SLOW = 0
non_slow = [i for i in range(K) if i != SLOW]
assert S.SHORT[SLOW].lower().startswith("slow")
tr_out = tr[tr["first"] != SLOW]                                    # training tickets outside Slow (first issue not Slow), as the 21-Q "outside Slow"
FL_tr = tr_out[[f"t{i}" for i in range(K)]].to_numpy(bool)
by_flag = {i: int(tr[f"t{i}"].sum()) for i in range(K)}
by_first = {i: int((tr["first"] == i).sum()) for i in range(K)}
# (a) the best fixed triple of the 7 non-Slow issues on the training tickets outside Slow: most tickets with at least one of the three
cover = {tri: int(FL_tr[:, list(tri)].any(1).sum()) for tri in itertools.combinations(non_slow, 3)}
best = sorted(cover, key=lambda t: (-cover[t], t))
triple_a = best[0]
rows_cov = [{"issues": ", ".join(S.SHORT[i] for i in t), "training_tickets_outside_slow": len(FL_tr), "covered": cover[t], "pct": 100 * cover[t] / len(FL_tr)} for t in best[:8]]
pd.DataFrame(rows_cov).to_csv(OUT3 / "q3_best_fixed_three_training.csv", index=False)
triple_b = tuple(sorted(non_slow, key=lambda i: (-by_flag[i], i))[:3])            # most training tickets carrying the issue
triple_b2 = tuple(sorted(non_slow, key=lambda i: (-by_first[i], i))[:3])          # most training tickets with the issue as first issue
sc_out = sc & (first != SLOW)
print("training outside Slow:", len(FL_tr), "best triple:", [S.SHORT[i] for i in triple_a], cover[triple_a], "| most carrying:", [S.SHORT[i] for i in triple_b], "| most first:", [S.SHORT[i] for i in triple_b2])


def fixed_hits(triple, tail_order):
    """a fixed triple of non-Slow issues; issues already open on the PC are skipped and the next issue of the fixed order (the other non-Slow issues by training count) is offered, as the project's rule; Slow is never offered."""
    rank = list(triple) + [i for i in tail_order if i not in triple]
    h = np.zeros(len(TN), bool)
    for wi, W in enumerate(weeks):
        m = ((TN["wi"] == wi) & TN["scor"]).to_numpy()
        rr = TN.loc[m, "row"].to_numpy()
        Op = W.O[rr]
        f = F_[m]
        o = np.zeros(m.sum(), bool)
        for k in range(len(rr)):
            offered = [i for i in rank if not Op[k, i]][:3]
            o[k] = f[k, offered].any()
        h[m] = o
    return h


tail = sorted(non_slow, key=lambda i: (-by_flag[i], i))
model = H["h3"] & sc
rows = []
for nm, tri in (("(a) best fixed three chosen on training tickets outside Slow", triple_a), ("(b) the three non-Slow issues with most training tickets (tickets carrying the issue)", triple_b),
                ("(b') the three non-Slow issues with most training tickets (first issue)", triple_b2)):
    h = fixed_hits(tri, tail) & sc
    for scope, mask in (("outside Slow (first issue not Slow)", sc_out), ("all scorable tickets", sc)):
        n = int(mask.sum())
        d = (model.astype(float) - h)
        lo, hi = rci(d, mask)
        hl, hh = rci(h, mask)
        ml, mh = rci(model, mask)
        rows.append({"baseline": nm, "issues": ", ".join(S.SHORT[i] for i in tri), "scope": scope, "tickets": n, "baseline_right": int((h & mask).sum()), "baseline_pct": 100 * (h & mask).sum() / n, "base_lo_pct": hl, "base_hi_pct": hh,
                     "model_right": int((model & mask).sum()), "model_pct": 100 * (model & mask).sum() / n, "model_lo_pct": ml, "model_hi_pct": mh,
                     "model_minus_baseline_tickets": int((d * mask).sum()), "diff_points": 100 * (d * mask).sum() / n, "diff_lo_points": lo, "diff_hi_points": hi})
R3 = pd.DataFrame(rows)
R3.to_csv(OUT3 / "q3_baselines_outside_slow.csv", index=False)
print(R3.round(1).to_string())
# the same on the Slow tickets themselves, for reference of the weak spot: not asked, skipped

# =============================================================================================== item 5: the tower model
allreg = BC.registry(B.uni)
TOP = pd.read_csv("reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]    # the model with most Driver tickets over weeks 1-15 (21-Q item 8); read from its table so that no model name is written here
mdl_t = allreg["model"].reindex(TN["pc"]).to_numpy()
isT = mdl_t == TOP
rows5 = []


def list_without(W, C, tower_mask):
    """ranks among the PCs that are NOT of the tower model; the tower PCs get no place (the list is refilled from below)."""
    M = np.where(W.O, -np.inf, C)
    key = M.max(1)
    key2 = np.where(tower_mask, -np.inf, key)
    o = np.lexsort((W.pos, -key2))
    rank = np.empty(W.n, int)
    rank[o] = np.arange(W.n)
    rank[tower_mask] = 10 ** 9
    return rank


tw_keys = []
infos_wo = []
for wi, W in enumerate(weeks):
    tm = allreg["model"].reindex(W.keys).to_numpy() == TOP
    tw_keys.append(tm)
    inf2 = dict(infos[wi])
    inf2["rank"] = list_without(W, infos[wi]["C"], tm)
    infos_wo.append(inf2)
H_wo = hits(TN, weeks, infos_wo)
keepT = sc & ~isT                                                           # base without the tower PCs' tickets
n_l1, n_l5 = nl(weeks, 1.0), nl(weeks, 5.0)
rows5.append({"what": "tower-model PCs among the PCs scored (5 Saturdays)", "value": int(sum(m.sum() for m in tw_keys)), "of": int(sum(W.n for W in weeks))})
rows5.append({"what": "validation base tickets on the tower model", "value": int((sc & isT).sum()), "of": int(sc.sum())})


def one(name, mask, Hx):
    n = int(mask.sum())
    r = {"set": name, "base_tickets": n}
    for lab, v in (("right_issue_top3", Hx["h3"] & mask), ("predicted_1pct", predicted(TN, Hx, weeks, 1.0) & mask), ("predicted_5pct", predicted(TN, Hx, weeks, 5.0) & mask)):
        lo, hi = rci(v.astype(float), mask)
        r[lab] = int(v.sum()); r[lab + "_pct"] = 100 * v.sum() / n; r[lab + "_lo_pct"] = lo; r[lab + "_hi_pct"] = hi
    return r


with_ = one("with all PCs (as run)", sc, H)
without_naive = one("without the tower PCs' tickets, the list as it was (not refilled)", keepT, H)
without_refill = one("without the tower PCs, list refilled from below", keepT, H_wo)
tow_only = one("tickets of the tower PCs only, list as run", sc & isT, H)
R5 = pd.DataFrame([with_, without_naive, without_refill, tow_only])
# differences in rates (without minus with) on the same PC resamples
diffs = []
for lab, key_ in (("right_issue_top3", "h3"), ("predicted_1pct", 1.0), ("predicted_5pct", 5.0)):
    def vec(Hx, mask):
        return (Hx["h3"] & mask) if key_ == "h3" else (predicted(TN, Hx, weeks, key_) & mask)
    a = vec(H_wo, keepT).astype(float)
    bb = vec(H, sc).astype(float)
    dist = (bt.BW[:, bt.codes] @ a) / np.maximum(bt.BW[:, bt.codes] @ keepT.astype(np.float32), 1) - (bt.BW[:, bt.codes] @ bb) / np.maximum(bt.BW[:, bt.codes] @ sc.astype(np.float32), 1)
    pt = a.sum() / keepT.sum() - bb.sum() / sc.sum()
    diffs.append({"measure": lab, "without_refilled_minus_with_points": 100 * pt, "lo": 100 * float(np.percentile(dist, 2.5)), "hi": 100 * float(np.percentile(dist, 97.5))})
pd.DataFrame(diffs).to_csv(OUT3 / "q5_tower_differences.csv", index=False)
R5.to_csv(OUT3 / "q5_tower_with_without.csv", index=False)
pd.DataFrame(rows5).to_csv(OUT3 / "q5_tower_counts.csv", index=False)
print(R5.round(1).T.to_string()); print(pd.DataFrame(diffs).round(2).to_string()); print(pd.DataFrame(rows5).to_string())
# how many places of the 1% / 5% lists the tower PCs held, per Saturday
sl = []
for wi, W in enumerate(weeks):
    r = infos[wi]["rank"]
    sl.append({"saturday": str(W.s.date()), "slots_1pct": int(n_l1[wi]), "tower_PCs_in_1pct": int(((r < n_l1[wi]) & tw_keys[wi]).sum()), "slots_5pct": int(n_l5[wi]), "tower_PCs_in_5pct": int(((r < n_l5[wi]) & tw_keys[wi]).sum())})
sl = pd.DataFrame(sl)
sl.loc[len(sl)] = ["TOTAL"] + [int(sl[c].sum()) for c in sl.columns[1:]]
sl.to_csv(OUT3 / "q5_tower_places_on_lists.csv", index=False)
print(sl.to_string())

# =============================================================================================== item 8 (c) on the 21-R base, (a) hours
Tb = TN[sc].copy()
rs = pd.to_datetime(Tb["resolved"]) if "resolved" in Tb.columns else None
if rs is None:
    rs = pd.to_datetime(B.tt.loc[B.tt["tk"].isin(Tb["tk"]), ["tk", "resolved"]].drop_duplicates("tk").set_index("tk")["resolved"].reindex(Tb["tk"]).to_numpy())
rs = pd.Series(rs.to_numpy() if hasattr(rs, "to_numpy") else rs)
CUTV = pd.Timestamp("2026-09-07")
rows8 = [{"set": "base tickets (21-R: scorable, opened Sun to Sat, cut 12 Sep)", "tickets": len(Tb)},
         {"set": "resolved before 7 Sep (a team label exists)", "tickets": int((rs < CUTV).sum())},
         {"set": "resolved on or after 7 Sep", "tickets": int((rs >= CUTV).sum())},
         {"set": "not resolved in the store (28 Oct pull)", "tickets": int(rs.isna().sum())},
         {"set": "mean hours: tickets with a resolved time only (n)", "tickets": int(rs.notna().sum())}]
pd.DataFrame(rows8).to_csv(OUT3 / "q8c_base_1346_team_label.csv", index=False)
print(pd.DataFrame(rows8).to_string())
