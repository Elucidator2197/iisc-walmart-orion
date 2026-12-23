"""24-T item 16: are the repeated values real? Each pair is recomputed from its own saved files and the two ticket sets are compared. Saved scores and tables only; nothing fitted.
 713   non-Slow first issue (1,346 - 633) and real fixes (known, not note-only)
 397   model list at 5% without the tower model's PCs, list refilled, computed here from the saved weekly scores
 522   A3r (no ticket history) at 5% and the per-issue-share list at 5%: two different ticket sets?
 1,116 profile + history (24-K saved weekly scores) and A4 refit on weeks 1-6 (21-Q saved scores): two different ticket sets?
 524   ranker without the graph (24-K, 1,000 tickets) and the earlier-graph ranker (21-L GraphC, 970 tickets)
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24T_scripts/t16_sanity.py"""
import os, sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
from ew.dashboard import build_cache as BC
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
OUT = ROOT / "reports/p_24t"; K = 8; rows = []
def add(item, what, value, of=None, note=""): rows.append(dict(item=item, what=what, value=value, of=of, note=note)); print(item, "|", what, "|", value, "|", of, "|", note)
Pv = EV.Period("t_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lambda m: None)
T = Pv.T; sc = Pv.sc; wi = T["wi"].to_numpy(); row = T["row"].to_numpy(); F = Pv.F; tk = T["tk"].to_numpy()
# ---------------------------------------------------------------- 713
first = T["first"].to_numpy(); nonslow = sc & (first != 0)
lab = pd.read_parquet(ROOT / "reports/k_24k/_work/frame_labels.parquet"); lab = lab[lab.frame == "validation"].set_index("tk").reindex(tk)
real = sc & lab["fix_known"].to_numpy(bool) & ~lab["fix_note_only"].to_numpy(bool)
add(713, "validation scorable tickets whose first issue is not Slow (1,346 - 633)", int(nonslow.sum()), int(sc.sum()), "val_tickets / Period first issue")
add(713, "scorable tickets with a known fix type that is not a note-only type (real fixes)", int(real.sum()), int(sc.sum()), "reports/k_24k/_work/frame_labels.parquet, item0_subset_sizes.csv says 713")
add(713, "tickets in both sets", int((nonslow & real).sum()), 713, "if the sets were the same this would be 713")
add(713, "non-Slow tickets without a real fix", int((nonslow & ~real).sum())); add(713, "real-fix tickets that are Slow-first", int((real & ~nonslow).sum()))
# ---------------------------------------------------------------- 397
reg = BC.registry(np.unique(np.concatenate([W.keys for W in Pv.weeks]))); tower = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
tw = Pv.tower; hit3 = T["h3"].to_numpy()
rk2 = np.full(len(T), -1)
for i, W in enumerate(Pv.weeks):
    is_t = (reg["model"].reindex(W.keys).to_numpy() == tower)
    M = np.where(W.O, -np.inf, W.C); key = np.where(is_t, -np.inf, M.max(1)); o = np.lexsort((W.pos, -key)); r = np.empty(W.n, int); r[o] = np.arange(W.n)
    m = (wi == i) & sc; rk2[m] = r[row[m]]
base2 = sc & ~tw
for s in (1.0, 5.0):
    pr = base2 & (rk2 >= 0) & (rk2 < Pv.nl(s)[wi]) & hit3; add(397, f"model list at {s:g}% without the tower model's PCs, list refilled: predicted", int(pr.sum()), int(base2.sum()), "recomputed from the saved weekly scores")
s5 = pd.read_csv(ROOT / "reports/examiner_21q3/q5_tower_with_without.csv"); f5 = pd.read_csv(ROOT / "reports/f_24f/item1_modelA_vs_rule90.csv")
add(397, "saved 21-Q3 file q5_tower_with_without.csv rows with 397", int((s5.astype(str).apply(lambda c: c.str.contains(r"\b397\b")).any(axis=1)).sum()), None, "reports/examiner_21q3/q5_tower_with_without.csv")
add(397, "saved 24-F file item1_modelA_vs_rule90.csv rows with 397", int((f5.astype(str).apply(lambda c: c.str.contains(r"\b397\b")).any(axis=1)).sum()), None, "reports/f_24f/item1_modelA_vs_rule90.csv")
# ---------------------------------------------------------------- helpers: a weekly score set from a folder
def vec_of(folder, col="cal_"):
    z = pd.concat([pd.read_parquet(p, columns=["pc_key", "day"] + [f"{col}{i}" for i in range(K)]) for p in sorted(Path(folder).glob("chunk*.parquet"))], ignore_index=True); z["day"] = pd.to_datetime(z["day"]).astype("datetime64[ns]")
    h3 = np.zeros(len(T), bool); rk = np.full(len(T), -1)
    for i, W in enumerate(Pv.weeks):
        d = z[z["day"] == W.s].drop_duplicates("pc_key").set_index("pc_key").reindex(W.keys); C = d[[f"{col}{j}" for j in range(K)]].to_numpy(np.float64)
        M = np.where(W.O, -np.inf, C); key = M.max(1); o = np.lexsort((W.pos, -key)); r = np.empty(W.n, int); r[o] = np.arange(W.n); top3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
        m = (wi == i) & sc; rr = row[m]; ok = np.take_along_axis(F[m], top3[rr], axis=1); h3[m] = ok.any(1); rk[m] = r[rr]
    return h3, rk
def pred(h3, rk, s): return sc & (rk >= 0) & (rk < Pv.nl(s)[wi]) & h3
# ---------------------------------------------------------------- 522
h3a, rka = vec_of(ROOT / "models/k_24k/scores/A3r_saved"); pa = pred(h3a, rka, 5.0)
L3 = pd.read_csv(ROOT / "reports/improve_v1/l3_allocation_by_issue.csv"); ISS = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
sh = L3[L3["total_budget_pct"] == 5.0].set_index("issue")["budget_pct_of_PCs"]; shv = np.array([float(sh[i]) for i in ISS]); ps = np.zeros(len(T), bool)
for i, W in enumerate(Pv.weeks):
    inl = np.zeros(W.n, bool)
    for j in range(K):
        n_i = int(round(shv[j] / 100.0 * W.n))
        if n_i > 0: v = np.where(W.O[:, j], -np.inf, W.C[:, j]); inl[np.lexsort((W.pos, -v))[:n_i]] = True
    m = (wi == i) & sc; ps[m] = inl[row[m]] & hit3[m]
add(522, "A3r (readings + profile, no ticket history, saved weekly scores) predicted at 5%", int(pa.sum()), int(sc.sum()), "models/k_24k/scores/A3r_saved")
add(522, "per-issue-share list (A4 scores) predicted at 5%", int(ps.sum()), int(sc.sum()), "reports/improve_v1/l3_allocation_by_issue.csv shares")
add(522, "tickets in both sets", int((pa & ps).sum()), 522); add(522, "only in A3r", int((pa & ~ps).sum())); add(522, "only in the share list", int((ps & ~pa).sum()))
# ---------------------------------------------------------------- 1,116
hp, _ = vec_of(ROOT / "models/k_24k/scores/sig_profile_history"); hpn = hp & sc
add(1116, "profile + history (24-K saved weekly scores) named right in top 3", int(hpn.sum()), int(sc.sum()), "models/k_24k/scores/sig_profile_history")
sys.path.insert(0, str(ROOT / "docs/build_log/EXAMINER_21Q_scripts"))
import q_common as QC, json
B = QC.Base(); weeks = QC.make_weeks(B); RES = QC.RES
files = sorted((RES / "scores").glob("chunk*.npz"), key=lambda p: int(p.stem[5:])); pc_all, sat_all, raw = [], [], {"A4_w1_6": [], "HISTPROF": []}
for f in files:
    z = np.load(f); pc_all.append(z["pc"]); sat_all.append(z["sat"])
    for m_ in raw: raw[m_].append(z[m_])
pc_all, sat_all = np.concatenate(pc_all), np.concatenate(sat_all); raw = {m_: np.concatenate(v).astype(np.float64) for m_, v in raw.items()}
RAW = {m_: [] for m_ in raw}
for i, W in enumerate(weeks):
    sel = np.flatnonzero(sat_all == i); ix = pd.Series(sel, index=pc_all[sel]).reindex(W.pos.astype(int))
    for m_ in raw: RAW[m_].append(raw[m_][ix.to_numpy().astype(int)])
def iso(path, variant): return json.loads(path.read_text())[variant]
def apply(raws, fns): return [np.column_stack([np.interp(R[:, i], fns[str(i)]["x"], fns[str(i)]["y"]) if fns[str(i)] else np.full(len(R), np.nan) for i in range(K)]) for R in raws]
CALw = apply(RAW["A4_w1_6"], iso(RES / "models" / "A4_w1_6" / "isotonic.json", "holdout")); CALh = apply(RAW["HISTPROF"], iso(RES / "models" / "HISTPROF" / "isotonic.json", "last4"))
TN = QC.ticket_table(B, weeks, "new"); scq = TN["scor"].to_numpy()
Hw = QC.hits(TN, weeks, [QC.list_info(W, C) for W, C in zip(weeks, CALw)]); Hh = QC.hits(TN, weeks, [QC.list_info(W, C) for W, C in zip(weeks, CALh)])
w16 = Hw["h3"] & scq; hh = Hh["h3"] & scq
add(1116, "A4 refit on weeks 1-6, isotonic on weeks 7-10 (21-Q saved scores) named right in top 3", int(w16.sum()), int(scq.sum()), "results/examiner_21q/scores")
add(1116, "21-Q history + profile (same file, other model) named right", int(hh.sum()), int(scq.sum()))
tkq = TN["tk"].to_numpy(); a = pd.Series(w16, index=tkq); b = pd.Series(hh, index=tkq); c = pd.Series(hpn, index=tk).reindex(tkq).fillna(False)
add(1116, "named right by the weeks-1-6 refit and by profile + history (24-K)", int((a & c).sum()), 1116); add(1116, "only the weeks-1-6 refit", int((a & ~c).sum())); add(1116, "only profile + history (24-K)", int((~a & c).sum()))
add(1116, "21-Q profile + history vs 24-K profile + history: tickets that differ (same model, two scripts)", int((b != c).sum()), int(scq.sum()))
# ---------------------------------------------------------------- 524
n24 = pd.read_csv(ROOT / "reports/k_24k/item7_given_issue_all_methods.csv"); r1 = n24[(n24.method == "ranker without the graph") & (n24["subset"] == "all known types") & (n24.frame == "validation")].iloc[0]
t45 = pd.read_csv(ROOT / "reports/kg_final/table_4_5_given_true_issue.csv"); r2 = t45[(t45.method == "LTR") & (t45.target == "right fix type") & (t45.issue == "TOTAL") & (t45.measure == "hit_at_3")].iloc[0]
add(524, "ranker without the graph, right fix in top 3 (24-K, scorable tickets, known fix)", int(r1["right"]), int(r1["base"]), "reports/k_24k/item7_given_issue_all_methods.csv")
add(524, "earlier-graph (GraphC) ranker, right fix in top 3 (Table 4.5 set)", int(r2["tickets_with_right_label_in_top3"]), int(r2["tickets"]), "reports/kg_final/table_4_5_given_true_issue.csv")
R = pd.DataFrame(rows); R.to_csv(OUT / "item16_sanity_checks.csv", index=False)
