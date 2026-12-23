"""21-Q2 item 9 (repeat tickets) and item 13 (0.1% list against simple rules). Saved scores only; 21-R definitions (base 1,346; predicted = on the Saturday's list and an issue of the ticket in the PC's top 3).
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q2_scripts/q9_q13_repeats_and_rules.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

O2 = S.REP / "examiner_21q2"
O2.mkdir(parents=True, exist_ok=True)
B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
bt = Boot(TN)
sc = TN["scor"].to_numpy()
F_ = flags(TN)
hrs = np.nan_to_num(TN["hours"].to_numpy(float))
tt = B.tt
tflags = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)

# ------------------------------------------------------------------------------------------------ repeat flags per base ticket
by_pc = {}
for r, p in enumerate(tt["pc"].to_numpy()):
    by_pc.setdefault(p, []).append(r)
opened, resolved = tt["opened"].to_numpy("datetime64[ns]"), tt["resolved"].to_numpy("datetime64[ns]")
rep = {k: np.zeros(len(TN), bool) for k in ("open7", "any7", "open14", "any14")}
tk_of = tt["tk"].to_numpy()
for j, (p, s, tk, f) in enumerate(zip(TN["pc"].to_numpy(), TN["s"].to_numpy("datetime64[ns]"), TN["tk"].to_numpy(), F_)):
    rows = by_pc.get(p, [])
    for r in rows:
        if tk_of[r] == tk or not (tflags[r] & f).any() or not opened[r] < s:
            continue
        for w in (7, 14):
            lo = s - np.timedelta64(w, "D")
            o_in = opened[r] >= lo
            r_in = (not np.isnat(resolved[r])) and (resolved[r] >= lo) and (resolved[r] < s)
            if o_in:
                rep[f"open{w}"][j] = True
            if o_in or r_in:
                rep[f"any{w}"][j] = True
pred = {1.0: predicted(TN, H, weeks, 1.0), 5.0: predicted(TN, H, weeks, 5.0)}
rows = []
for nm, m in (("base (scorable tickets)", sc), ("predicted, 1% list", pred[1.0]), ("predicted, 5% list", pred[5.0])):
    r = {"set": nm, "tickets": int(m.sum())}
    for k, v in rep.items():
        r[f"repeat_{k}"] = int((m & v).sum())
        r[f"repeat_{k}_pct"] = 100 * (m & v).sum() / m.sum()
        lo, hi = bt.ci((m & v).astype(float)); r[f"repeat_{k}_lo"], r[f"repeat_{k}_hi"] = lo, hi
    rows.append(r)
pd.DataFrame(rows).to_csv(O2 / "q9_repeat_counts.csv", index=False)
print(pd.DataFrame(rows).round(1).to_string())

# results with the repeats excluded (tickets taken out of numerator and base)
rows = []
for k in ("open7", "any7", "open14", "any14"):
    base_ex = sc & ~rep[k]
    for share in (1.0, 5.0):
        p0, p1 = pred[share], pred[share] & ~rep[k]
        n0, n1 = int(sc.sum()), int(base_ex.sum())
        # rate change on a common set of resamples
        d0, d1 = bt.dist(p0.astype(float)) / bt.dist(sc.astype(float)), bt.dist(p1.astype(float)) / bt.dist(base_ex.astype(float))
        dd = 100 * (d1 - d0)
        lo, hi = bt.ci(p1.astype(float))
        rows.append({"repeat definition": k, "list": f"{share:g}%", "base_all": n0, "predicted_all": int(p0.sum()), "rate_all_pct": 100 * p0.sum() / n0, "base_without_repeats": n1, "predicted_without_repeats": int(p1.sum()), "predicted_wo_lo": lo, "predicted_wo_hi": hi,
                     "rate_without_repeats_pct": 100 * p1.sum() / n1, "rate_change_points": 100 * (p1.sum() / n1 - p0.sum() / n0), "change_lo": float(np.percentile(dd, 2.5)), "change_hi": float(np.percentile(dd, 97.5)), "removed_predicted": int((p0 & rep[k]).sum()),
                     "hours_predicted_without_repeats": float((hrs * p1).sum()), "hours_predicted_all": float((hrs * p0).sum())})
pd.DataFrame(rows).to_csv(O2 / "q9_results_without_repeats.csv", index=False)

# ------------------------------------------------------------------------------------------------ lists with repeat PCs removed and refilled
def window_matrix(W, s, w, mode):
    """bool [n, 8]: the PC had a ticket of the issue opened (mode 'open') or opened or resolved (mode 'any') in the w days before the Saturday."""
    lo = s - pd.Timedelta(days=w)
    t = tt[tt["opened"] < s]
    m_o = t["opened"] >= lo
    m = m_o if mode == "open" else (m_o | ((t["resolved"] >= lo) & (t["resolved"] < s)))
    t = t[m & t["pc"].isin(set(W.keys))]
    M = np.zeros((W.n, K), bool)
    ix = pd.Series(np.arange(W.n), index=W.keys)
    r = ix.reindex(t["pc"]).to_numpy().astype(int)
    fl = t[[f"t{i}" for i in range(K)]].to_numpy(bool)
    for i in range(K):
        M[r[fl[:, i]], i] = True
    return M

def refill(weeks, infos, w, mode, scope):
    """scope 'named': drop the PC when the issue the list would name had a ticket in the window; 'any': drop the PC when it had a ticket of any of the 8 issues."""
    out = []
    removed = {1.0: 0, 5.0: 0}
    for wi, W in enumerate(weeks):
        inf = infos[wi]
        M = window_matrix(W, W.s, w, mode)
        drop = M[np.arange(W.n), inf["named"]] if scope == "named" else M.any(1)
        key = np.where(drop, -np.inf, inf["key"])
        o = np.lexsort((W.pos, -key))
        rank = np.full(W.n, 10 ** 9)
        ok = np.flatnonzero(~drop)
        rank[o[: len(ok)]] = np.arange(len(ok))
        inf2 = dict(inf)
        inf2["rank"] = rank
        out.append(inf2)
        for share in removed:
            n = nl(weeks, share)[wi]
            removed[share] += int((inf["rank"][:] < n)[drop].sum())
    return out, removed

rows = []
for (w, mode, scope) in [(14, "any", "named"), (14, "open", "named"), (7, "any", "named"), (7, "open", "named"), (14, "any", "any")]:
    inf2, removed = refill(weeks, infos, w, mode, scope)
    H2 = hits(TN, weeks, inf2)
    for share in (1.0, 5.0):
        p0, p1 = pred[share], predicted(TN, H2, weeks, share)
        d = p1.astype(float) - p0
        lo, hi = bt.ci(d)
        k = f"{'open' if mode == 'open' else 'any'}{w}"
        # on the base without repeats
        base_ex = sc & ~rep[k]
        rows.append({"rule": f"remove PCs with a ticket of the {'named issue' if scope == 'named' else 'any of the 8 issues'} opened{'' if mode == 'open' else ' or resolved'} in the last {w} days", "list": f"{share:g}%", "alerts_removed_from_current_list": removed[share],
                     "current_predicted": int(p0.sum()), "new_predicted": int(p1.sum()), "difference": int(d.sum()), "diff_lo": lo, "diff_hi": hi, "base": int(sc.sum()),
                     "base_without_repeats": int(base_ex.sum()), "current_predicted_without_repeats": int((p0 & ~rep[k]).sum()), "new_predicted_without_repeats": int((p1 & ~rep[k]).sum()),
                     "diff_without_repeats": int(((p1 & ~rep[k]).astype(float) - (p0 & ~rep[k])).sum()), "diff_wo_lo": bt.ci(((p1 & ~rep[k]).astype(float) - (p0 & ~rep[k])))[0], "diff_wo_hi": bt.ci(((p1 & ~rep[k]).astype(float) - (p0 & ~rep[k])))[1],
                     "hours_new": float((hrs * p1).sum()), "hours_current": float((hrs * p0).sum())})
R = pd.DataFrame(rows)
R.to_csv(O2 / "q9_lists_with_repeat_pcs_removed.csv", index=False)
pd.set_option("display.width", 260)
print(R[["rule", "list", "alerts_removed_from_current_list", "current_predicted", "new_predicted", "difference", "diff_lo", "diff_hi", "diff_without_repeats", "diff_wo_lo", "diff_wo_hi"]].round(1).to_string())
print(pd.read_csv(O2 / "q9_results_without_repeats.csv").round(1).to_string())

# tower model
allreg = BC.registry(B.uni)
TOP = "Dell Pro Tower Plus QBT1250"
mdl = allreg["model"].reindex(TN["pc"]).to_numpy()
isdrv = F_[:, 5]
rows = []
for nm, m in (("Driver tickets on the tower model, base", sc & isdrv & (mdl == TOP)), ("... predicted at 1%", pred[1.0] & isdrv & (mdl == TOP)), ("... predicted at 5%", pred[5.0] & isdrv & (mdl == TOP)),
              ("Driver tickets on other models, base", sc & isdrv & (mdl != TOP)), ("... predicted at 1%", pred[1.0] & isdrv & (mdl != TOP)), ("... predicted at 5%", pred[5.0] & isdrv & (mdl != TOP))):
    r = {"set": nm, "tickets": int(m.sum())}
    for k, v in rep.items():
        r[f"repeat_{k}"] = int((m & v).sum())
    rows.append(r)
pd.DataFrame(rows).to_csv(O2 / "q9_tower_model_repeats.csv", index=False)
print(pd.DataFrame(rows).to_string())

# ------------------------------------------------------------------------------------------------ item 13: 0.1% list against simple rules
SH13 = [0.1, 0.25, 1.0, 5.0]
rng = np.random.RandomState(0)
POSA = np.empty(K); POSA[B.order] = np.arange(K)
for W in weeks:
    s = W.s
    x = tt[(tt["opened"] >= s - pd.Timedelta(days=90)) & (tt["opened"] < s)]
    cnt = x.groupby("pc").size().reindex(W.keys).fillna(0).to_numpy()
    tie = rng.permutation(W.n)
    r = np.empty(W.n, int); r[np.lexsort((tie, -cnt))] = np.arange(W.n); W.rank_a = r
    A = np.tile(8.0 - POSA, (W.n, 1)); Bm = A.copy()
    before = tt[tt["opened"] < s].sort_values("opened", ascending=False)
    before = before[before["pc"].isin(set(W.keys))]
    ix = pd.Series(np.arange(W.n), index=W.keys)
    seen, per = set(), {}
    for pc, fl in zip(before["pc"].to_numpy(), before[[f"t{i}" for i in range(K)]].to_numpy(bool)):
        for i in np.flatnonzero(fl):
            if (pc, i) in seen:
                continue
            seen.add((pc, i)); n = per.get(pc, 0); per[pc] = n + 1
            Bm[ix[pc], i] = 1000.0 - n
    W.ruleA, W.ruleB = np.where(W.O, -np.inf, A), np.where(W.O, -np.inf, Bm)
top3 = {"model names the issue": None}
def rule_hits(attr):
    h3 = np.zeros(len(TN), bool)
    for wi, W in enumerate(weeks):
        m = ((TN["wi"] == wi) & TN["scor"]).to_numpy()
        rr = TN.loc[m, "row"].to_numpy()
        o3 = np.argsort(-getattr(W, attr)[rr], axis=1, kind="stable")[:, :3]
        h3[m] = np.take_along_axis(F_[m], o3, axis=1).any(1)
    return h3
hB, hA = rule_hits("ruleB"), rule_hits("ruleA")
rank_a = np.array([weeks[w].rank_a[r] if r >= 0 else -1 for w, r in zip(TN["wi"], TN["row"])])
def on_rule(share):
    return sc & (rank_a >= 0) & (rank_a < nl(weeks, share)[TN["wi"].to_numpy()])
rows = []
for share in SH13:
    n_l = int(nl(weeks, share).sum())
    mod = predicted(TN, H, weeks, share)
    lo, hi = bt.ci(mod.astype(float)); hlo, hhi = bt.ci(hrs * mod)
    rows.append({"list": f"{share:g}%", "alerts": n_l, "list_by": "model", "naming": "model", "tickets": int(mod.sum()), "lo": lo, "hi": hi, "hours": float((hrs * mod).sum()), "h_lo": hlo, "h_hi": hhi, "diff_vs_model": 0, "d_lo": 0, "d_hi": 0, "hours_diff": 0, "hd_lo": 0, "hd_hi": 0})
    for rn, hv in (("model top 3 (as RECONCILE_V1)", H["h3"]), ("rule b: the PC's last 3 issues", hB), ("rule a: the 3 most common issues", hA)):
        r_ = on_rule(share) & hv
        d = mod.astype(float) - r_; dlo, dhi = bt.ci(d); hd = bt.ci(hrs * (mod.astype(float) - r_))
        lo, hi = bt.ci(r_.astype(float)); hlo, hhi = bt.ci(hrs * r_)
        rows.append({"list": f"{share:g}%", "alerts": n_l, "list_by": "rule: most tickets of the 8 issues in the last 90 days", "naming": rn, "tickets": int(r_.sum()), "lo": lo, "hi": hi, "hours": float((hrs * r_).sum()), "h_lo": hlo, "h_hi": hhi,
                     "diff_vs_model": float(d.sum()), "d_lo": dlo, "d_hi": dhi, "hours_diff": float((hrs * d).sum()), "hd_lo": hd[0], "hd_hi": hd[1]})
    onl = on_rule(share)
    rows.append({"list": f"{share:g}%", "alerts": n_l, "list_by": "rule: PC on the list, any issue (no naming)", "naming": "none", "tickets": int(onl.sum()), "lo": bt.ci(onl.astype(float))[0], "hi": bt.ci(onl.astype(float))[1], "hours": float((hrs * onl).sum())})
R13 = pd.DataFrame(rows)
R13.to_csv(O2 / "q13_lists_model_vs_rules.csv", index=False)
print(R13[R13.list.isin(["0.1%", "0.25%"])].round(0).to_string())
# 0.1% list: hours for Table 4.13
m01 = predicted(TN, H, weeks, 0.1)
h = hrs[m01 & TN["hours"].notna().to_numpy()]
pd.DataFrame([{"alerts_0.1pct": int(nl(weeks, 0.1).sum()), "predicted_tickets": int(m01.sum()), "of_base": int(sc.sum()), "with_resolved_time": len(h), "hours": float(h.sum()), "hours_lo": bt.ci(hrs * m01)[0], "hours_hi": bt.ci(hrs * m01)[1],
               "share_of_all_hours_pct": 100 * h.sum() / hrs[sc].sum(), "all_hours": float(hrs[sc].sum()), "median_h": float(np.median(h)), "mean_h": float(h.mean()), "mean_h_cap30d": float(np.minimum(h, 720).mean()), "hours_cap30d": float(np.minimum(h, 720).sum()),
               "by_issue_first": ", ".join(f"{S.SHORT[i]} {int((m01 & (TN['first'].to_numpy() == i)).sum())}" for i in range(K))}]).to_csv(O2 / "q13_hours_at_0.1pct.csv", index=False)
print(pd.read_csv(O2 / "q13_hours_at_0.1pct.csv").T.to_string())
