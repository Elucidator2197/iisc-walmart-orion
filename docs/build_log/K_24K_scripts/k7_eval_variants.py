"""24-K: evaluate the variants of k6 on the weekly validation frame (Period of ew.final_v1.evaluate: 1,346 scorable tickets, lists of the Saturday's scored PCs). For each variant: named right (any issue of the ticket in the PC's top 3) and
first, tickets predicted on the 0.1 / 0.25 / 1 / 5% lists, and the paired difference against the kept direct model (saved weekly A4 scores, 95%, 1,000 PC resamples, seed 7).
Run: PYTHONPATH=src .venv/bin/python docs/build_log/K_24K_scripts/k7_eval_variants.py [names...]"""
import os, sys, time, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
SD = ROOT / "models/k_24k/scores"; OUT = ROOT / "reports/k_24k"; K = 8
Pd = EV.Period("k24k_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lg)
T = Pd.T; sc = Pd.sc; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); F = Pd.F
assert int(sc.sum()) == 1346
names = sys.argv[1:] or sorted(p.name for p in SD.iterdir() if (p / "done").exists())
kept = dict(h3=T["h3"].to_numpy(), h1=T["h1"].to_numpy(), rk=T["rk"].to_numpy())
def vec(name):
    z = pd.concat([pd.read_parquet(p, columns=["pc_key", "day"] + [f"cal_{i}" for i in range(K)]) for p in sorted((SD / name).glob("chunk*.parquet"))], ignore_index=True)
    z["day"] = pd.to_datetime(z["day"]).astype("datetime64[ns]")
    h3 = np.zeros(len(T), bool); h1 = np.zeros(len(T), bool); rk = np.full(len(T), -1)
    for i, W in enumerate(Pd.weeks):
        d = z[z["day"] == W.s].drop_duplicates("pc_key").set_index("pc_key").reindex(W.keys)
        C = d[[f"cal_{j}" for j in range(K)]].to_numpy(np.float64); assert not np.isnan(C).all(1).any(), (name, i)
        M = np.where(W.O, -np.inf, C); key = M.max(1); o = np.lexsort((W.pos, -key)); r = np.empty(W.n, int); r[o] = np.arange(W.n); top3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
        m = (wi == i) & sc; rr = row[m]; ok = np.take_along_axis(F[m], top3[rr], axis=1); h3[m], h1[m] = ok.any(1), ok[:, 0]; rk[m] = r[rr]
    return dict(h3=h3, h1=h1, rk=rk)
def pred(v, s): return Pd.sc & (v["rk"] >= 0) & (v["rk"] < Pd.nl(s)[wi]) & v["h3"]
rows = []
for nm in names:
    v = vec(nm); r = dict(variant=nm, scorable=int(sc.sum()), right_top3=int(v["h3"][sc].sum()), first=int(v["h1"][sc].sum()))
    for key, a, b in (("top3", v["h3"] & sc, kept["h3"] & sc), ("first", v["h1"] & sc, kept["h1"] & sc)):
        d = a.astype(float) - b.astype(float); lo, hi = Pd.bt.ci(d); r[f"diff_{key}"] = float(d.sum()); r[f"diff_{key}_lo"] = lo; r[f"diff_{key}_hi"] = hi
    for s in EV.SHARES:
        pv, pk = pred(v, s), pred(kept, s); d = pv.astype(float) - pk.astype(float); lo, hi = Pd.bt.ci(d)
        tag = str(s).replace(".", "p"); r[f"pred_{tag}"] = int(pv.sum()); r[f"diff_pred_{tag}"] = float(d.sum()); r[f"diff_pred_{tag}_lo"] = lo; r[f"diff_pred_{tag}_hi"] = hi
    rows.append(r); lg(f"{nm}: top3 {r['right_top3']}, first {r['first']}, 1% {r['pred_1p0']}")
rk = dict(variant="KEPT (saved weekly A4)", scorable=int(sc.sum()), right_top3=int(kept["h3"][sc].sum()), first=int(kept["h1"][sc].sum()), **{f"pred_{str(s).replace('.', 'p')}": int(pred(kept, s).sum()) for s in EV.SHARES})
f = OUT / "item_variants_validation.csv"; old = pd.read_csv(f) if f.exists() else pd.DataFrame()
R = pd.concat([old if old.empty else old[~old.variant.isin([x["variant"] for x in rows] + [rk["variant"]])], pd.DataFrame([rk] + rows)], ignore_index=True); R.to_csv(f, index=False)
pd.set_option("display.width", 250); print(R[["variant", "right_top3", "first", "pred_0p1", "pred_0p25", "pred_1p0", "pred_5p0", "diff_top3", "diff_pred_1p0"]].to_string())
