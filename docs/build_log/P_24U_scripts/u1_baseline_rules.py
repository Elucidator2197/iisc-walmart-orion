"""24-U check 1: the non-Slow naming baseline and the model recounted under the same rule. Saved weekly scores only; nothing fitted.
Rules: ANY = a ticket is named right if any of its issues is among the three named; FIRST = only its first issue counts.
Open-issue rule: ON = an issue already open on the PC is never offered (the model's rule; for a fixed list, skipped and the next issue of the fixed order is offered, as 21-Q3); OFF = no issue is skipped (model: top three of all eight chances; fixed list: the three fixed issues).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24U_scripts/u1_baseline_rules.py"""
import os, sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
OUT = ROOT / "reports/p_24u"; K = 8
Pv = EV.Period("u_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lambda m: None)
T, sc, F = Pv.T, Pv.sc, Pv.F; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); first = T["first"].to_numpy().astype(int)
assert int(sc.sum()) == 1346 and int((T["h3"].to_numpy() & sc).sum()) == 1143
BW = Pv.bt.BW[:, Pv.bt.codes]
def ci_sum(d, mask): return Pv.bt.ci(np.asarray(d, float) * mask)
def ci_pts(d, mask):
    m = mask.astype(np.float32); b = (BW @ (np.asarray(d, np.float32) * m)) / np.maximum(BW @ m, 1); return 100 * float(np.percentile(b, 2.5)), 100 * float(np.percentile(b, 97.5))
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
# ---- the model: the three named issues per ticket (open rule on / off)
def offered_model(open_rule):
    out = np.zeros((len(T), 3), int)
    for i, W in enumerate(Pv.weeks):
        m = (wi == i) & sc; rr = row[m]; M = np.where(W.O, -np.inf, W.C) if open_rule else W.C
        out[m] = np.argsort(-M, axis=1, kind="stable")[:, :3][rr]
    return out
def offered_fixed(triple, tail, open_rule):
    rank = list(triple) + [i for i in tail if i not in triple]; out = np.zeros((len(T), 3), int)
    for i, W in enumerate(Pv.weeks):
        m = np.flatnonzero((wi == i) & sc)
        for j in m:
            o = [k for k in rank if not (open_rule and W.O[row[j], k])][:3]; out[j] = o
    return out
def right(off, rule):
    if rule == "ANY": return np.take_along_axis(F, off, axis=1).any(1) & sc
    return (off == first[:, None]).any(1) & sc
nonslow = sc & (first != 0); allsc = sc.copy()
trip_nonslow, tail_ns = [3, 4, 5], [5, 6, 4, 1, 2, 3, 7]            # Boot, Disk, Driver; then the other non-Slow issues by training tickets carrying the issue (Driver, Wi-Fi, Disk, Freezing, Crash, Boot, Battery)
trip_common, tail_c = [0, 5, 4], [0, 5, 6, 4, 1, 2, 3, 7]            # Slow, Driver, Disk; then the other issues in the same order
rows = []
for base_name, triple, tail, scope, mask in (("best three non-Slow (Boot, Disk, Driver)", trip_nonslow, tail_ns, "713 tickets whose first issue is not Slow", nonslow),
                                           ("three most common (Slow, Driver, Disk)", trip_common, tail_c, "all 1,346 scorable tickets", allsc)):
    for open_rule in (True, False):
        om, ob = offered_model(open_rule), offered_fixed(triple, tail, open_rule)
        for rule in ("ANY", "FIRST"):
            m_, b_ = right(om, rule), right(ob, rule); d = m_.astype(float) - b_.astype(float); n = int(mask.sum())
            lo, hi = ci_sum(d, mask); plo, phi = ci_pts(d, mask)
            rows.append(dict(baseline=base_name, scope=scope, rule=rule, open_issue_rule="on for both" if open_rule else "off for both", base=n, model_right=int((m_ & mask).sum()), baseline_right=int((b_ & mask).sum()),
                             diff_tickets=int((d * mask).sum()), diff_lo=lo, diff_hi=hi, diff_points=100 * float((d * mask).sum()) / n, points_lo=plo, points_hi=phi))
R = pd.DataFrame(rows); R.to_csv(OUT / "u1_baseline_recount.csv", index=False)
pd.set_option("display.width", 250); print(R.round(2).to_string())
# ---- the published mix: model with the open rule, baseline as printed in 21-Q3 (fixed list with skip) and plain counts
print("controls: model ANY on, non-Slow:", int((right(offered_model(True), 'ANY') & nonslow).sum()), "(thesis 516); baseline with skip ANY:", int((right(offered_fixed(trip_nonslow, tail_ns, True), 'ANY') & nonslow).sum()), "(thesis 463); plain ANY:", int((right(offered_fixed(trip_nonslow, tail_ns, False), 'ANY') & nonslow).sum()), "; plain FIRST:", int((right(offered_fixed(trip_nonslow, tail_ns, False), 'FIRST') & nonslow).sum()), "(24-T 464)")
# how many of the 713 have an open issue among the baseline's three
op = np.zeros(len(T), bool)
for i, W in enumerate(Pv.weeks):
    m = (wi == i) & sc; op[m] = W.O[row[m]][:, trip_nonslow].any(1)
print("non-Slow tickets whose PC has one of Boot/Disk/Driver open:", int((op & nonslow).sum()))
