"""24-K item (signals): paired differences between the signal sets, same frame and definitions as k7 on the weekly validation frame (Period of ew.final_v1.evaluate: 1,346 scorable tickets, lists of the Saturday's scored PCs). For each variant: named right (any issue of the ticket in the PC's top 3) and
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

VEC = {"all signals (kept)": kept, "readings only": vec("sig_readings_only"), "profile only": vec("sig_profile_only"), "history only": vec("sig_history_only"), "profile + history": vec("sig_profile_history"), "readings + profile": vec("A3r_saved")}
PAIRS = [("readings only", "profile only"), ("readings only", "history only"), ("readings only", "all signals (kept)"), ("all signals (kept)", "profile + history"), ("all signals (kept)", "readings + profile")]
rows = []
for a, b in PAIRS:
    r = dict(a=a, b=b, scorable=int(sc.sum()))
    for key, x, y in (("top3", VEC[a]["h3"] & sc, VEC[b]["h3"] & sc), ("first", VEC[a]["h1"] & sc, VEC[b]["h1"] & sc)):
        d = x.astype(float) - y.astype(float); lo, hi = Pd.bt.ci(d); r[f"diff_{key}"] = float(d.sum()); r[f"lo_{key}"] = lo; r[f"hi_{key}"] = hi
    for s_ in (1.0, 5.0):
        d = pred(VEC[a], s_).astype(float) - pred(VEC[b], s_).astype(float); lo, hi = Pd.bt.ci(d); t = str(s_).replace(".", "p"); r[f"diff_pred_{t}"] = float(d.sum()); r[f"lo_pred_{t}"] = lo; r[f"hi_pred_{t}"] = hi
    rows.append(r)
R = pd.DataFrame(rows); R.to_csv(OUT / "item_signals_paired_validation.csv", index=False); pd.set_option("display.width", 250); print(R.round(1).to_string())
