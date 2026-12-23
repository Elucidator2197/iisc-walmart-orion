"""21-Q item 6(f), follow-up: the model's top-3 naming against the best fixed triple of issues (same open-issue rule), paired, 1,000 PC resamples.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q6f2_fixed_triple.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
sc = TN["scor"].to_numpy()
bt = Boot(TN)
F_ = flags(TN)
first = TN["first"].to_numpy()
outside = sc & (first != 0)
tt = B.tt
tr = tt[(tt["opened"] >= "2026-05-30") & (tt["opened"] < "2026-08-08")]
by_flag = [int(tr[f"t{i}"].sum()) for i in range(K)]
by_first = [int((tr["first"] == i).sum()) for i in range(K)]


def fixed_hits(triple):
    """a fixed triple of issues; issues already open on the PC are skipped and the next issue of the fixed order is offered (the project's rule a)."""
    rank = list(triple) + [i for i in sorted(range(K), key=lambda i: (-by_flag[i], i)) if i not in triple]
    h = np.zeros(len(TN), bool)
    for wi, W in enumerate(weeks):
        m = ((TN["wi"] == wi) & TN["scor"]).to_numpy()
        rr = TN.loc[m, "row"].to_numpy()
        Op = W.O[rr]
        f = F_[m]
        out = np.zeros(m.sum(), bool)
        for k in range(len(rr)):
            offered = [i for i in rank if not Op[k, i]][:3]
            out[k] = f[k, offered].any()
        h[m] = out
    return h


rows = []
model = H["h3"] & sc
for nm, triple in (("3 most common by tickets carrying the issue (training): Slow, Driver, Wi-Fi", sorted(range(K), key=lambda i: (-by_flag[i], i))[:3]),
                   ("3 most common by first issue (training): Slow, Driver, Disk", sorted(range(K), key=lambda i: (-by_first[i], i))[:3])):
    h = fixed_hits(triple) & sc
    for scope, mask in (("all scorable tickets", sc), ("outside Slow (first issue not Slow)", outside)):
        d = (model.astype(float) - h) * mask
        lo, hi = bt.ci(d)
        n = int(mask.sum())
        rows.append({"fixed triple": nm, "issues": ", ".join(S.SHORT[i] for i in triple), "scope": scope, "tickets": n, "fixed_right": int((h & mask).sum()), "fixed_pct": 100 * (h & mask).sum() / n,
                     "model_right": int((model & mask).sum()), "model_pct": 100 * (model & mask).sum() / n, "model_minus_fixed_tickets": int(d.sum()), "lo": lo, "hi": hi, "diff_points": 100 * d.sum() / n, "lo_points": 100 * lo / n, "hi_points": 100 * hi / n})
pd.DataFrame(rows).to_csv(OUT / "q6f_model_vs_fixed_triple.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).round(1).to_string())
