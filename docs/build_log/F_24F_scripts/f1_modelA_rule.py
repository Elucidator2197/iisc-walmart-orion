"""24-F item 1: Model A against the 90-day rule, validation weeks 11-15, Model A's PCs removed from BOTH lists (lists refilled from below, list size unchanged = share of ALL scored PCs of the Saturday).
Model list = final_v1 direct list (highest calibrated chance); rule list = most tickets of the 8 issues in the last 90 days, naming by the PC's own last 3 issues (final_v1.evaluate 'rule_a').
Base = the 1,175 validation tickets whose PC is not Model A. Interval: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired (final_v1.evaluate.Boot). Saved scores only; nothing trained.
Run: OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/F_24F_scripts/f1_modelA_rule.py"""
import os, sys, shutil, time
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from ew.dashboard import build_cache as BC
from ew.dashboard import settings as DSET
from ew.final_v1 import evaluate as EV
from ew.final_v1 import settings as S

T0 = time.time()
assert shutil.disk_usage(ROOT).free / 1e9 >= 5.0
OUT = ROOT / "reports" / "f_24f"; OUT.mkdir(exist_ok=True)
lg = lambda m: print(f"[{time.time()-T0:5.0f} s] {m}", flush=True)
P = EV.Period("f24_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lg)
T, sc, hrs = P.T, P.sc, P.hrs
assert int(sc.sum()) == 1346
TOP = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
isA_pc = lambda keys: BC.registry(np.unique(keys))["model"].reindex(keys).to_numpy() == TOP
wi = T["wi"].to_numpy(); row = T["row"].to_numpy()
isT = P.tower
assert int((sc & isT).sum()) == 171, int((sc & isT).sum())
base = sc & ~isT
lg(f"base without Model A: {int(base.sum())} tickets, {hrs[base].sum():.0f} h")
rk_m, rk_r = np.full(len(T), -1), np.full(len(T), -1)
for i, W in enumerate(P.weeks):
    mask = isA_pc(W.keys)
    for src, dst in ((W.rank, rk_m), (W.rank_a, rk_r)):
        o = np.argsort(src)
        o = o[~mask[o]]                                  # same order, Model A removed -> refilled from below
        r = np.full(W.n, 10 ** 9); r[o] = np.arange(len(o))
        m = (wi == i) & sc
        dst[m] = r[row[m]]
rows = []
for s in EV.SHARES:
    pm = P.on_list(s, rk_m) & T["h3"].to_numpy() & base
    pr = P.on_list(s, rk_r) & T["hB3"].to_numpy() & base
    # full-fleet reproduction check (Model A kept)
    pm0 = P.predicted(s, "direct"); pr0 = P.predicted(s, "rule_a")
    d = pm.astype(float) - pr.astype(float)
    lo, hi = P.bt.ci(d)
    dh = hrs * d; hlo, hhi = P.bt.ci(dh)
    rows.append(dict(list_pct=s, base=int(base.sum()), model_predicted=int(pm.sum()), rule_predicted=int(pr.sum()), diff=int(d.sum()), diff_lo=lo, diff_hi=hi,
                     model_hours=float(hrs[pm].sum()), rule_hours=float(hrs[pr].sum()), diff_hours=float(dh.sum()), diff_hours_lo=hlo, diff_hours_hi=hhi,
                     check_all_pcs_model=int(pm0.sum()), check_all_pcs_rule=int(pr0.sum()), alerts_per_week=float(P.nl(s).mean())))
R = pd.DataFrame(rows); R.to_csv(OUT / "item1_modelA_vs_rule90.csv", index=False)
pd.set_option("display.width", 250); print(R.round(1).to_string())
