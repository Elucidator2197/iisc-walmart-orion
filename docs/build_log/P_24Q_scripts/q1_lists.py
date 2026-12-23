"""24-Q items 8-11 (Part C): lists built from the saved weekly scores (ew.final_v1.evaluate.Period); nothing fitted, nothing recalibrated.
 item 8  one fleet list vs per-issue shares (shares from reports/improve_v1/l3_allocation_by_issue.csv; 0.1% = the 1% shares x 0.1, as in Part 0(c) of 22-W), validation
 item 9  lowest free disk share list (rule_b of Period), validation
 item 10 test weeks 17-18 alone (Saturdays 19, 26 Sep)
 item 11 validation re-scored with the two shorter tables cut 5 / 12 days (saved scores validation_cut5 / validation_cut12)
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24Q_scripts/q1_lists.py"""
import os, sys, time, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
OUT = ROOT / "reports/p_24q"; K = 8; SH = EV.SHARES
CUT = pd.Timestamp("2026-09-12")
Pv = EV.Period("q_val", "validation_v2", S.VALIDATION, CUT, log=lg)
assert int(Pv.sc.sum()) == 1346
def diff_row(P, a, b, tag):
    """paired difference a - b in tickets and hours with 95% intervals (Period's PC resamples)."""
    d = a.astype(float) - b.astype(float); lo, hi = P.bt.ci(d)
    h = P.hrs * d; hlo, hhi = P.bt.ci(h)
    return {f"{tag}_diff_tickets": float(d.sum()), f"{tag}_lo": lo, f"{tag}_hi": hi, f"{tag}_diff_hours": float(h.sum()), f"{tag}_hours_lo": hlo, f"{tag}_hours_hi": hhi}

# ---------------------------------------------------------------- item 8
L3 = pd.read_csv(ROOT / "reports/improve_v1/l3_allocation_by_issue.csv")
ISS = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
def shares_for(total):
    d = (L3[L3["total_budget_pct"] == total] if total in (0.25, 1.0, 5.0) else L3[L3["total_budget_pct"] == 1.0]).set_index("issue")["budget_pct_of_PCs"]
    d = d * (1.0 if total in (0.25, 1.0, 5.0) else total / 1.0)
    return np.array([float(d[i]) for i in ISS])
def per_issue_mask(P, total):
    sh = shares_for(total); masks = []
    for W in P.weeks:
        inl = np.zeros(W.n, bool)
        for i in range(K):
            n_i = int(round(sh[i] / 100.0 * W.n))
            if n_i <= 0: continue
            v = np.where(W.O[:, i], -np.inf, W.C[:, i]); inl[np.lexsort((W.pos, -v))[:n_i]] = True
        masks.append(inl)
    return masks
def pred_from_masks(P, masks):
    T = P.T; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); out = np.zeros(len(T), bool)
    for i in range(len(masks)):
        m = (wi == i) & P.sc; out[m] = masks[i][row[m]] & T["h3"].to_numpy()[m]
    return out
rows8 = []; shares_tab = []
for s in SH:
    sh = shares_for(s); shares_tab.append({"list_pct": s, **{n: v for n, v in zip(ISS, sh)}, "sum_of_shares_pct": float(sh.sum())})
    masks = per_issue_mask(Pv, s); pi = pred_from_masks(Pv, masks); pf = Pv.predicted(s, "direct")
    alerts_i = float(np.mean([m.sum() for m in masks]))
    r = {"list_pct": s, "scorable": int(Pv.sc.sum()), "alerts_fleet_per_week": float(Pv.nl(s).mean()), "alerts_per_issue_shares_per_week": alerts_i,
         "fleet_tickets": int(pf.sum()), "fleet_hours": float(Pv.hrs[pf].sum()), "shares_tickets": int(pi.sum()), "shares_hours": float(Pv.hrs[pi].sum())}
    r.update(diff_row(Pv, pf, pi, "fleet_minus_shares")); rows8.append(r); lg(f"item 8 {s}%: fleet {pf.sum()} shares {pi.sum()} diff {r['fleet_minus_shares_diff_tickets']:+.0f}")
pd.DataFrame(rows8).to_csv(OUT / "item8_fleet_vs_issue_shares.csv", index=False); pd.DataFrame(shares_tab).to_csv(OUT / "item8_shares_used.csv", index=False)
saved = pd.read_csv(ROOT / "reports/final_v1/part0_list_rule/list_rule_comparison.csv")
chk = [(int(a), int(b)) for a, b in zip(saved["tickets_fleet_list_i"], saved["tickets_issue_lists_ii"])]
mine = [(r["fleet_tickets"], r["shares_tickets"]) for r in rows8]; lg(f"item 8 saved 22-W table {chk} vs rebuilt {mine}: {'MATCH' if chk == mine else 'DIFFERENT'}")

# ---------------------------------------------------------------- item 9
T = Pv.T; FL = Pv.F; disk_t = FL[:, 4]
rows9 = []
for s in SH:
    pb, pf = Pv.predicted(s, "rule_b"), Pv.predicted(s, "direct")
    r = {"list_pct": s, "free_disk_tickets": int(pb.sum()), "free_disk_hours": float(Pv.hrs[pb].sum()), "free_disk_tickets_of_disk_issue": int((pb & disk_t).sum()),
         "model_tickets": int(pf.sum()), "model_hours": float(Pv.hrs[pf].sum())}
    r.update(diff_row(Pv, pf, pb, "model_minus_freedisk")); rows9.append(r)
    lg(f"item 9 {s}%: free-disk {pb.sum()} (disk-issue tickets {int((pb&disk_t).sum())}), model {pf.sum()}, diff {r['model_minus_freedisk_diff_tickets']:+.0f}")
pd.DataFrame(rows9).to_csv(OUT / "item9_free_disk_list.csv", index=False)

# ---------------------------------------------------------------- item 10
Pt = EV.Period("q_test_w17_18", "test_v2", S.TEST[1:3], S.TEST[2] + pd.Timedelta(days=8), log=lg)
rows10 = []; sct = Pt.sc
for s in SH:
    pm, pr = Pt.predicted(s, "direct"), Pt.predicted(s, "rule_a")
    r = {"list_pct": s, "scorable": int(sct.sum()), "scorable_hours": float(Pt.hrs[sct].sum()), "model_tickets": int(pm.sum()), "model_hours": float(Pt.hrs[pm].sum()), "rule_tickets": int(pr.sum()), "rule_hours": float(Pt.hrs[pr].sum()),
         "model_median_days_warning": float(np.median(Pt.T['d'].to_numpy()[pm])) if pm.any() else np.nan, "rule_median_days_warning": float(np.median(Pt.T['d'].to_numpy()[pr])) if pr.any() else np.nan}
    r.update(diff_row(Pt, pm, pr, "model_minus_rule")); rows10.append(r)
    lg(f"item 10 {s}%: model {pm.sum()} rule {pr.sum()} diff {r['model_minus_rule_diff_tickets']:+.0f}")
pd.DataFrame(rows10).to_csv(OUT / "item10_test_w17_18.csv", index=False)
n3 = int((Pt.T["h3"].to_numpy() & sct).sum())
pd.DataFrame([{"scorable": int(sct.sum()), "scorable_hours": float(Pt.hrs[sct].sum()), "tickets_without_resolved_time": int((sct & ~Pt.has_hours).sum()), "right_issue_top3": n3, "right_issue_first": int((Pt.T["h1"].to_numpy() & sct).sum()),
               "model_1pct_median_days": rows10[2]["model_median_days_warning"], "weeks": "17 and 18 (Saturdays 19 and 26 Sep)"}]).to_csv(OUT / "item10_test_w17_18_naming.csv", index=False)
lg(f"item 10 scorable {int(sct.sum())}, hours {Pt.hrs[sct].sum():.1f}, top3 {n3}")

# ---------------------------------------------------------------- item 11
rows11 = []
kept_top3 = int((Pv.T["h3"].to_numpy() & Pv.sc).sum()); lg(f"kept top3 {kept_top3}")
for cut in (5, 12):
    Pc = EV.Period(f"q_cut{cut}", f"validation_cut{cut}", S.VALIDATION, CUT, log=lg)
    assert int(Pc.sc.sum()) == 1346
    chg = []; n_list = []
    for Wk, Wc in zip(Pv.weeks, Pc.weeks):
        k1 = Wk.n and set(Wk.keys[Wk.rank < Pv.nl(1.0)[Pv.weeks.index(Wk)]]); wi_ = Pv.weeks.index(Wk)
        k2 = set(Wc.keys[Wc.rank < Pc.nl(1.0)[wi_]])
        chg.append(len(k2 - k1)); n_list.append((len(k1), len(k2)))
    r = {"cut_days": cut, "pcs_changed_on_1pct_list_sum_5_weeks": int(sum(chg)), "per_week_changed": "/".join(map(str, chg)), "per_week_list_size_before": "/".join(str(a) for a, b in n_list), "per_week_list_size_after": "/".join(str(b) for a, b in n_list),
         "list_size_total_before": int(sum(a for a, b in n_list)), "right_top3_before": kept_top3, "right_top3_after": int((Pc.T["h3"].to_numpy() & Pc.sc).sum()),
         "right_first_before": int((Pv.T["h1"].to_numpy() & Pv.sc).sum()), "right_first_after": int((Pc.T["h1"].to_numpy() & Pc.sc).sum()), "scorable": 1346}
    for s in SH:
        tag = str(s).replace(".", "p"); r[f"pred_{tag}_before"] = int(Pv.predicted(s, "direct").sum()); r[f"pred_{tag}_after"] = int(Pc.predicted(s, "direct").sum())
    rows11.append(r); lg(f"item 11 cut {cut}: changed {sum(chg)}; top3 {kept_top3} -> {r['right_top3_after']}; preds after {[r[f'pred_{str(s).replace(chr(46),chr(112))}_after'] for s in SH]}")
pd.DataFrame(rows11).to_csv(OUT / "item11_shorter_tables.csv", index=False)
lg("done")
