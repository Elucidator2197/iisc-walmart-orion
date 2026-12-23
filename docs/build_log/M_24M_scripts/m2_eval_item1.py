"""24-M item 1 evaluation on the weekly validation frame (EV.Period as in k7: 1,346 scorable tickets, 107,866 h; lists of each Saturday's scored PCs; named right = an issue of the ticket in the PC's top 3).
Runs: a LOGS only, b METRICS only, c LOGS + METRICS (= the 24-K readings-only model, reused), d all signals without LOGS, e all signals without METRICS, f all signals (kept, saved weekly boosters).
Writes reports/m_24m/item1_runs.csv, item1_by_issue_1pct.csv, item1_paired.csv.  Paired differences: 95%, 1,000 PC resamples (Poisson(1), seed 7)."""
import os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
OUT = ROOT / "reports/m_24m"; K = 8
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / unexpected restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
Pd = EV.Period("m24m_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lg)
T = Pd.T; sc = Pd.sc; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); F = Pd.F
assert int(sc.sum()) == 1346
def vec(path):
    z = pd.concat([pd.read_parquet(p, columns=["pc_key", "day"] + [f"cal_{i}" for i in range(K)]) for p in sorted(Path(path).glob("chunk*.parquet"))], ignore_index=True)
    z["day"] = pd.to_datetime(z["day"]).astype("datetime64[ns]")
    h3 = np.zeros(len(T), bool); h1 = np.zeros(len(T), bool); rk = np.full(len(T), -1)
    for i, W in enumerate(Pd.weeks):
        d = z[z["day"] == W.s].drop_duplicates("pc_key").set_index("pc_key").reindex(W.keys)
        C = d[[f"cal_{j}" for j in range(K)]].to_numpy(np.float64); assert not np.isnan(C).all(1).any(), (path, i)
        M = np.where(W.O, -np.inf, C); key = M.max(1); o = np.lexsort((W.pos, -key)); r = np.empty(W.n, int); r[o] = np.arange(W.n); top3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
        m = (wi == i) & sc; rr = row[m]; ok = np.take_along_axis(F[m], top3[rr], axis=1); h3[m], h1[m] = ok.any(1), ok[:, 0]; rk[m] = r[rr]
    return dict(h3=h3, h1=h1, rk=rk)
MM, KK = ROOT / "models/m_24m/scores", ROOT / "models/k_24k/scores"
VEC = {"a LOGS only": vec(MM / "m_logs_only"), "b METRICS only": vec(MM / "m_metrics_only"), "c LOGS + METRICS (readings only, 24-K model)": vec(KK / "sig_readings_only"),
       "d all signals without LOGS": vec(MM / "m_all_without_logs"), "e all signals without METRICS": vec(MM / "m_all_without_metrics"),
       "f all signals (kept)": dict(h3=T["h3"].to_numpy(), h1=T["h1"].to_numpy(), rk=T["rk"].to_numpy())}
def pred(v, s): return sc & (v["rk"] >= 0) & (v["rk"] < Pd.nl(s)[wi]) & v["h3"]
SH = [0.25, 1.0, 5.0]; tg = lambda s: str(s).replace(".", "p")
rows, by = [], []
for n, v in VEC.items():
    r = dict(run=n, scorable=int(sc.sum()), right_top3=int((v["h3"] & sc).sum()), first=int((v["h1"] & sc).sum()))
    for s in SH:
        p = pred(v, s); h, lo, hi = Pd.fmt(p, True); c, clo, chi = Pd.fmt(p)
        r.update({f"pred_{tg(s)}": int(c), f"pred_{tg(s)}_lo": clo, f"pred_{tg(s)}_hi": chi, f"hours_{tg(s)}": h, f"hours_{tg(s)}_lo": lo, f"hours_{tg(s)}_hi": hi})
    rows.append(r); p1 = pred(v, 1.0)
    for i in range(8):
        m = sc & (T["first"].to_numpy() == i); by.append(dict(run=n, issue=ISS[i], scorable_first_issue=int(m.sum()), predicted_1pct=int((p1 & m).sum())))
    lg(f"{n}: top3 {r['right_top3']}, 1% {r['pred_1p0']}")
pd.DataFrame(rows).to_csv(OUT / "item1_runs.csv", index=False); pd.DataFrame(by).to_csv(OUT / "item1_by_issue_1pct.csv", index=False)
keys = list(VEC); A = lambda c: [k for k in keys if k.startswith(c + " ")][0]
PAIRS = [("a", "b"), ("c", "a"), ("c", "b"), ("f", "d"), ("f", "e")]
pr = []
for x, y in PAIRS:
    a, b = VEC[A(x)], VEC[A(y)]; r = dict(a=A(x), b=A(y))
    def add(tag, u, w, hours=False):
        d = (Pd.hrs if hours else 1.0) * (u.astype(float) - w.astype(float)); lo, hi = Pd.bt.ci(d); r.update({tag: float(d.sum()), tag + "_lo": lo, tag + "_hi": hi})
    add("diff_top3", a["h3"] & sc, b["h3"] & sc); add("diff_first", a["h1"] & sc, b["h1"] & sc)
    for s in SH:
        add(f"diff_pred_{tg(s)}", pred(a, s), pred(b, s)); add(f"diff_hours_{tg(s)}", pred(a, s), pred(b, s), True)
    pr.append(r)
R = pd.DataFrame(pr); R.to_csv(OUT / "item1_paired.csv", index=False); pd.set_option("display.width", 250)
print(pd.DataFrame(rows)[["run", "right_top3", "first", "pred_0p25", "pred_1p0", "pred_5p0"]].to_string()); print(R.round(1)[["a", "b", "diff_top3", "diff_top3_lo", "diff_top3_hi", "diff_pred_1p0", "diff_pred_1p0_lo", "diff_pred_1p0_hi"]].to_string())
