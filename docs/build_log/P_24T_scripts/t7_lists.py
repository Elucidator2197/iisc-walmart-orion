"""24-T items 7, 8, 9 (and the control): lists from the saved weekly scores (ew.final_v1.evaluate.Period); nothing fitted.
 7  readings-only model (models/k_24k/scores/sig_readings_only) against the 90-day rule, paired
 8  naming by the PC's own last three issues (hB3) against the model's top three (h3), paired
 9  mean calibrated top chance of the 1% alerts against the share of alerts followed by a ticket; fleet base rate
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24T_scripts/t7_lists.py"""
import os, sys, time, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
OUT = ROOT / "reports/p_24t"; K = 8; SH = EV.SHARES
Pv = EV.Period("t_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lambda m: None)
ctrl = [int(Pv.predicted(s, "direct").sum()) for s in SH]; ctrl_r = [int(Pv.predicted(s, "rule_a").sum()) for s in SH]
print("control", ctrl, ctrl_r); assert ctrl == [71, 145, 341, 561] and ctrl_r == [59, 96, 210, 298], "CONTROL FAILED"
pd.DataFrame([dict(list="kept one-fleet list", got="/".join(map(str, ctrl)), required="71/145/341/561", passed=True), dict(list="90-day rule", got="/".join(map(str, ctrl_r)), required="59/96/210/298", passed=True)]).to_csv(OUT / "control.csv", index=False)
T = Pv.T; sc = Pv.sc; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); F = Pv.F
def diff(a, b):
    d = a.astype(float) - b.astype(float); lo, hi = Pv.bt.ci(d); return float(d.sum()), lo, hi
# ---- item 7
SD = ROOT / "models/k_24k/scores/sig_readings_only"
z = pd.concat([pd.read_parquet(p, columns=["pc_key", "day"] + [f"cal_{i}" for i in range(K)]) for p in sorted(SD.glob("chunk*.parquet"))], ignore_index=True); z["day"] = pd.to_datetime(z["day"]).astype("datetime64[ns]")
h3 = np.zeros(len(T), bool); rk = np.full(len(T), -1)
for i, W in enumerate(Pv.weeks):
    d = z[z["day"] == W.s].drop_duplicates("pc_key").set_index("pc_key").reindex(W.keys); C = d[[f"cal_{j}" for j in range(K)]].to_numpy(np.float64)
    M = np.where(W.O, -np.inf, C); key = M.max(1); o = np.lexsort((W.pos, -key)); r = np.empty(W.n, int); r[o] = np.arange(W.n); top3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
    m = (wi == i) & sc; rr = row[m]; ok = np.take_along_axis(F[m], top3[rr], axis=1); h3[m] = ok.any(1); rk[m] = r[rr]
rows7 = []
for s in SH:
    pr_ = sc & (rk >= 0) & (rk < Pv.nl(s)[wi]) & h3; rule = Pv.predicted(s, "rule_a"); d, lo, hi = diff(pr_, rule)
    dh = Pv.hrs * (pr_.astype(float) - rule.astype(float)); hlo, hhi = Pv.bt.ci(dh)
    rows7.append(dict(list_pct=s, readings_only=int(pr_.sum()), rule_90_day=int(rule.sum()), diff=d, lo=lo, hi=hi, readings_only_hours=float(Pv.hrs[pr_].sum()), rule_hours=float(Pv.hrs[rule].sum()), diff_hours=float(dh.sum()), hours_lo=hlo, hours_hi=hhi, of=int(sc.sum())))
    print("item 7", rows7[-1])
pd.DataFrame(rows7).to_csv(OUT / "item7_readings_only_vs_90day.csv", index=False)
# ---- item 8
hB3 = T["hB3"].to_numpy() & sc; h3k = T["h3"].to_numpy() & sc; d, lo, hi = diff(hB3, h3k)
pd.DataFrame([dict(measure="own last three issues named right", value=int(hB3.sum()), of=int(sc.sum())), dict(measure="model top three named right", value=int(h3k.sum()), of=int(sc.sum())),
              dict(measure="own last three minus model (paired)", value=d, lo=lo, hi=hi, of=int(sc.sum())), dict(measure="model minus own last three (paired)", value=-d, lo=-hi, hi=-lo, of=int(sc.sum())),
              dict(measure="own last three, first place right", value=int((T['hB1'].to_numpy() & sc).sum()), of=int(sc.sum()))]).to_csv(OUT / "item8_own_last_three.csv", index=False)
print("item 8", int(hB3.sum()), int(h3k.sum()), d, lo, hi)
# ---- item 9
tops = []; on_rows = []; nsc = 0
for i, W in enumerate(Pv.weeks):
    M = np.where(W.O, -np.inf, W.C); key = M.max(1); sel = np.flatnonzero(W.rank < Pv.nl(1.0)[i]); tops.append(key[sel]); on_rows += [(i, r) for r in sel]; nsc += W.n
top = np.concatenate(tops); alerts = len(top)
pr1 = Pv.predicted(1.0, "direct"); anyon = Pv.on_list(1.0, T["rk"].to_numpy())
fol_named = len({(w, r) for w, r in zip(wi[pr1], row[pr1])}); fol_any = len({(w, r) for w, r in zip(wi[anyon], row[anyon])})
allrows = len({(w, r) for w, r in zip(wi[sc], row[sc])})
res = [("alerts on the 1% lists (5 Saturdays)", alerts, None), ("mean calibrated top chance of the alerted PCs", float(top.mean()), None), ("median calibrated top chance", float(np.median(top)), None),
       ("alerts followed by a ticket of a named issue (top 3)", fol_named, alerts), ("... share", fol_named / alerts, None), ("alerts followed by a ticket of any of the 8 issues", fol_any, alerts), ("... share", fol_any / alerts, None),
       ("scored PC-Saturdays", nsc, None), ("PC-Saturdays followed by a ticket of the 8 issues (day 1-7)", allrows, nsc), ("... fleet base rate", allrows / nsc, None),
       ("PC-Saturdays followed by a ticket, if the 8-issue tickets of unscored PCs are excluded this is all scorable", allrows, nsc)]
R = pd.DataFrame(res, columns=["measure", "value", "of"]); R.to_csv(OUT / "item9_chances.csv", index=False); print(R.to_string())
