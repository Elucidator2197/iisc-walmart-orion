"""24-F items 2, 3, 4. Saved results only; nothing is trained.
Item 2: naming baseline = always name the three most common issues (Slow, Driver reinstall, Disk space) for every PC; right issue in the top three; validation 1,346 and test weeks 16-18 747 tickets (per-ticket flags of 24-E,
        reports/e2e_24e/_work); paired difference against the model's own top three with 95% interval from 1,000 PC resamples (final_v1.evaluate.Boot, Poisson(1), seed 7, same T as the earlier intervals).
Item 3: week-15 1% list (2,890 alerts) by first-named issue and how many sit at exactly the top calibrated chance 1.0 (saved validation_v2 scores, final_v1.evaluate.Period).
Item 4: single-signal classifiers: read the saved direct_v1 runs A1 (profile only) and A2 (history only); a readings-only run does not exist.
Run: OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/F_24F_scripts/f2_f3_f4.py"""
import os, sys, shutil, json
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV
from ew.final_v1 import settings as S
assert shutil.disk_usage(ROOT).free / 1e9 >= 5.0
OUT = ROOT / "reports" / "f_24f"; OUT.mkdir(exist_ok=True)
ISS = list(EV.ISSUES); SHORT = list(EV.SHORT)
FIX = [0, 4, 5]                                          # Slow, Disk space, Driver reinstall
assert [SHORT[i] for i in FIX] == ["Slow", "Disk", "Driver"]
WORK = ROOT / "reports" / "e2e_24e" / "_work"
rows = []
for tag, f, sel in (("validation weeks 11-15", "val_tickets.parquet", None), ("test weeks 16-18", "test_tickets.parquet", 3)):
    X = pd.read_parquet(WORK / f)
    if sel:
        X = X[X["wi"] < sel].reset_index(drop=True)          # the primary test Saturdays only, as the saved test intervals (reproduces 640 [589, 700])
    bt = EV.Boot(X)
    m = X["scor"].to_numpy() & ((X["wi"].to_numpy() < sel) if sel else True)
    F = X[[f"t{i}" for i in range(8)]].to_numpy(bool)
    fixed = F[:, FIX].any(1)
    model = X["h3"].to_numpy()
    own = X["hB3"].to_numpy()
    hrs = np.nan_to_num(X["hours"].to_numpy(float))
    for nm, v in (("model top 3", model), ("fixed three (Slow, Driver reinstall, Disk space)", fixed), ("own last three (reference)", own)):
        x = (v & m).astype(float); lo, hi = bt.ci(x)
        rows.append(dict(period=tag, method=nm, right=int(x.sum()), of=int(m.sum()), pct=100 * x.sum() / m.sum(), lo=lo, hi=hi, hours=float((hrs * x).sum()), hours_of=float(hrs[m].sum())))
    d = ((model & m).astype(float) - (fixed & m).astype(float)); lo, hi = bt.ci(d)
    rows.append(dict(period=tag, method="difference: model minus fixed three (paired)", right=int(d.sum()), of=int(m.sum()), pct=100 * d.sum() / m.sum(), lo=lo, hi=hi,
                     hours=float((hrs * d).sum()), hours_of=float(hrs[m].sum())))
    for i in FIX:
        rows.append(dict(period=tag, method=f"tickets carrying {ISS[i]} (any position)", right=int((F[:, i] & m).sum()), of=int(m.sum()), pct=100 * (F[:, i] & m).sum() / m.sum(), lo=np.nan, hi=np.nan, hours=np.nan, hours_of=np.nan))
N = pd.DataFrame(rows); N.to_csv(OUT / "item2_naming_baseline.csv", index=False)
pd.set_option("display.width", 250); print(N.round(1).to_string())

# ---------------------------------------------------------------- item 3
P = EV.Period("f24_w15", "validation_v2", [pd.Timestamp("2026-09-05")], pd.Timestamp("2026-09-12"), log=lambda m: None)
W = P.weeks[0]
nl = int(round(0.01 * W.n)); assert W.n == 289018 and nl == 2890, (W.n, nl)
M = np.where(W.O, -np.inf, W.C); key = M.max(1); first = W.top3[:, 0]
on = W.rank < nl
rows = []
for i in range(8):
    a = on & (first == i)
    rows.append(dict(issue=ISS[i], alerts=int(a.sum()), of=nl, alerts_at_exactly_1_0=int((a & (key == 1.0)).sum()), alerts_at_or_above_0_9995=int((a & (key >= 0.9995)).sum()),
                     min_chance=float(key[a].min()) if a.any() else np.nan, max_chance=float(key[a].max()) if a.any() else np.nan))
R3 = pd.DataFrame(rows)
tot = dict(issue="TOTAL", alerts=int(on.sum()), of=nl, alerts_at_exactly_1_0=int((on & (key == 1.0)).sum()), alerts_at_or_above_0_9995=int((on & (key >= 0.9995)).sum()), min_chance=float(key[on].min()), max_chance=float(key[on].max()))
R3 = pd.concat([R3, pd.DataFrame([tot])], ignore_index=True)
R3["scored_pcs_fleet_at_exactly_1_0_any_rank"] = ""
R3.loc[R3.index[-1], "scored_pcs_fleet_at_exactly_1_0_any_rank"] = f"{int((key == 1.0).sum())} of {W.n}"
R3.to_csv(OUT / "item3_week15_1pct_by_first_issue.csv", index=False); print(R3.to_string())
# cross-check against the saved dashboard list of week 15
A = pd.read_csv(ROOT / "reports/reconcile_23r/dashboard_v5/alerts_week15_v5.csv")
print("dashboard list rows", len(A)); print(A["likely_issue"].value_counts().to_string()); print("dashboard chance==1.0:", int((A["chance"] == 1.0).sum()), "max", A["chance"].max(), "min", A["chance"].min())
json.dump(dict(dashboard_rows=len(A), dashboard_by_issue=A["likely_issue"].value_counts().to_dict(), dashboard_chance_eq_1=int((A["chance"] == 1.0).sum())), open(OUT / "item3_crosscheck.json", "w"), indent=1)

# ---------------------------------------------------------------- item 4
R = ROOT / "reports" / "direct_v1"
ew = pd.read_csv(R / "early_warning_fleet_flag.csv"); ew = ew[ew["ranking"] == "probability"]
t1 = pd.read_csv(R / "table1_named_correctly.csv"); t1 = t1[(t1["scope"] == "all tickets") & (t1["issue"] == "TOTAL")]
rows = []
for arm, desc in (("A1", "profile only (63 inputs)"), ("A2", "ticket history only (49 inputs)"), ("A4", "all groups (924 inputs), for reference")):
    a = t1[t1["method"] == arm].iloc[0]
    r = dict(signal=desc, arm=arm, scorable=int(a["scorable_tickets"]), top3=int(a["top3_tickets"]), top3_lo=a["top3_tickets_lo"], top3_hi=a["top3_tickets_hi"])
    for s in (1.0, 5.0):
        e = ew[(ew["method"] == arm) & (ew["flag_share_pct"] == s)].iloc[0]
        r[f"caught_{int(s)}pct"], r[f"caught_{int(s)}pct_lo"], r[f"caught_{int(s)}pct_hi"] = int(e["tickets_caught"]), e["tickets_caught_lo"], e["tickets_caught_hi"]
    rows.append(r)
rows.insert(0, dict(signal="readings only (no profile, no history)", arm="not run", scorable=np.nan))
R4 = pd.DataFrame(rows); R4.to_csv(OUT / "item4_single_signal.csv", index=False); print(R4.round(1).to_string())
