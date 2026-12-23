"""21-Q2 items 9 and 13, supplements (saved scores only): repeats by issue and 'a same-issue ticket still open at S'; the 90-day ticket-count rule counted over ALL population tickets (as RECONCILE_V1: 29 at 0.1%) against the 8 issues only (56)."""
import sys
sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *
O2 = S.REP / "examiner_21q2"
B = Base(); weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new"); H = hits(TN, weeks, infos); bt = Boot(TN)
sc = TN["scor"].to_numpy(); F_ = flags(TN); tt = B.tt
tfl = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
by_pc = {}
for r, p in enumerate(tt["pc"].to_numpy()):
    by_pc.setdefault(p, []).append(r)
op, rs, tk_ = tt["opened"].to_numpy("datetime64[ns]"), tt["resolved"].to_numpy("datetime64[ns]"), tt["tk"].to_numpy()
forever = B.forever
rep14 = np.zeros(len(TN), bool); open_at_s = np.zeros(len(TN), bool)
for j, (p, s, tk, f) in enumerate(zip(TN["pc"].to_numpy(), TN["s"].to_numpy("datetime64[ns]"), TN["tk"].to_numpy(), F_)):
    for r in by_pc.get(p, []):
        if tk_[r] == tk or not (tfl[r] & f).any() or not op[r] < s:
            continue
        lo = s - np.timedelta64(14, "D")
        if op[r] >= lo or ((not np.isnat(rs[r])) and lo <= rs[r] < s):
            rep14[j] = True
        if (np.isnat(rs[r]) and tk_[r] in forever) or ((not np.isnat(rs[r])) and rs[r] >= s):
            open_at_s[j] = True
p1, p5 = predicted(TN, H, weeks, 1.0), predicted(TN, H, weeks, 5.0)
rows = []
for i in range(K):
    m = sc & (TN["first"].to_numpy() == i)
    rows.append({"first issue": S.ISSUES[i], "base tickets": int(m.sum()), "repeat within 14 days (opened or resolved)": int((m & rep14).sum()), "same-issue ticket still open at S": int((m & open_at_s).sum()), "predicted 1%": int((m & p1).sum()), "predicted 1% that are repeats": int((m & p1 & rep14).sum())})
rows.append({"first issue": "TOTAL", "base tickets": int(sc.sum()), "repeat within 14 days (opened or resolved)": int((sc & rep14).sum()), "same-issue ticket still open at S": int((sc & open_at_s).sum()), "predicted 1%": int(p1.sum()), "predicted 1% that are repeats": int((p1 & rep14).sum())})
pd.DataFrame(rows).to_csv(O2 / "q9b_repeats_by_issue.csv", index=False)
pd.DataFrame([{"set": n, "tickets": int(m.sum()), "same-issue ticket still open at S": int((m & open_at_s).sum()), "repeat14": int((m & rep14).sum()), "repeat14 or open at S": int((m & (rep14 | open_at_s)).sum())} for n, m in (("base", sc), ("predicted 1%", p1), ("predicted 5%", p5))]).to_csv(O2 / "q9b_open_at_s.csv", index=False)
print(pd.DataFrame(rows).to_string()); print(pd.read_csv(O2 / "q9b_open_at_s.csv").to_string())
# rule counted over all population tickets (the 8 issues and the 7 hardware issues), ties at random (seed 0), as RECONCILE_V1
rng = np.random.RandomState(0)
Pn = B.P[["pc", "opened"]]
for W in weeks:
    x = Pn[(Pn["opened"] >= W.s - pd.Timedelta(days=90)) & (Pn["opened"] < W.s)]
    cnt = x.groupby("pc").size().reindex(W.keys).fillna(0).to_numpy()
    tie = rng.permutation(W.n); r = np.empty(W.n, int); r[np.lexsort((tie, -cnt))] = np.arange(W.n); W.rank_all = r
rank_all = np.array([weeks[w].rank_all[r] if r >= 0 else -1 for w, r in zip(TN["wi"], TN["row"])])
rows = []
for share in (0.1, 0.25, 1.0, 5.0):
    onl = sc & (rank_all >= 0) & (rank_all < nl(weeks, share)[TN["wi"].to_numpy()])
    r_ = onl & H["h3"]; mod = predicted(TN, H, weeks, share)
    d = mod.astype(float) - r_; lo, hi = bt.ci(d)
    rows.append({"list": f"{share:g}%", "rule list (all population tickets of the last 90 days) + model naming": int(r_.sum()), "model": int(mod.sum()), "model minus rule": int(d.sum()), "lo": lo, "hi": hi, "rule: tickets on the list (any issue)": int(onl.sum())})
pd.DataFrame(rows).to_csv(O2 / "q13_rule_all_population_tickets.csv", index=False)
print(pd.DataFrame(rows).to_string())
