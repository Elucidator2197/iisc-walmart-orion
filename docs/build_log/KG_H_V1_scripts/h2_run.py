"""Step 21-L, item 3: GraphH PageRank scores for the training and validation queries, the ranker refitted on them, the controls, and every table old (GraphC) vs new (GraphH). One process, spawned, one thread.
Scores are saved to results/kgh_v1/ (small .npy), tables to reports/kg_final/. A stage whose file exists is skipped. Test weeks W37-W41 and live weeks are never read.

Run (project folder):  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/KG_H_V1_scripts/h2_run.py
"""
from __future__ import annotations

import json
import os
import sys
import time

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")

import duckdb
import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kg as K
from ew.compare_v1 import kgh
from ew.compare_v1 import kgh_eval as KV
from ew.compare_v1 import settings as S
from ew.core import paths
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2

t0 = time.time()
RES = paths.get_results_dir("kgh_v1")
(RES / "scores").mkdir(parents=True, exist_ok=True)
OUT = paths.get_root() / "reports" / "kg_final"
OUT.mkdir(parents=True, exist_ok=True)
LOGF = paths.get_runs_dir() / "logs" / "kgh_v1.log"
LOGF.parent.mkdir(parents=True, exist_ok=True)
FLOOR = 14.0


def log(m):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + f"[{time.time() - t0:5.0f} s] " + m
    print(line, flush=True)
    with LOGF.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def disk():
    import shutil
    g = shutil.disk_usage(paths.get_root()).free / 1e9
    if g < FLOOR:
        log(f"STOP: free disk {g:.1f} GB is under {FLOOR:.0f} GB")
        sys.exit(2)
    return g


disk()
con = duckdb.connect()
con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{paths.get_root() / 'results' / 'direct_daily_v1' / '_tmp'}'")
W = kgh.WorldH(log)
W._con = con
P = K.Prep(log, world=W)
base = W.base
log(f"free disk {disk():.1f} GB")

# ---------------------------------------------------------------------------------------------- 1. the graph-free methods are unchanged
SC = K.sdir("scores")
saved, new = {}, {}
for m, kinds_ in (("B1", None), ("B2", "B2"), ("B3", "B3")):
    saved[m], new[m] = {}, {}
    for kind in K.KINDS:
        rec = {"setting": {}} if m == "B1" else K.chosen(m, kind)
        si = 0 if m == "B1" else rec["setting_index"]
        setting = {} if m == "B1" else rec["setting"]
        for part, Q in (("T", P.train_q), ("V", P.val_q)):
            f = RES / "scores" / f"{m}_{kind}_{part}_recomputed.npy"
            if f.exists():
                r = np.load(f)
            else:
                r = W.score(m, setting, kind, Q)
                np.save(f, r)
            saved[m][f"{kind} {part}"] = np.load(SC / f"{m}_{si}_{kind}_{part}.npy")
            new[m][f"{kind} {part}"] = r
        log(f"  {m} [{kind}] recomputed in the GraphH world: identical = {all(np.array_equal(saved[m][f'{kind} {p}'], new[m][f'{kind} {p}']) for p in 'TV')}")

# ---------------------------------------------------------------------------------------------- 2. control: GraphC PageRank reproduced on one day of validation queries
chosen_pr = {kind: K.chosen("PR", kind) for kind in K.KINDS}
old_pr = {kind: {p: np.load(SC / f"PR_{chosen_pr[kind]['setting_index']}_{kind}_{p}.npy") for p in "TV"} for kind in K.KINDS}
ctrl_rows = []
if not (OUT / "graph_c_control.csv").exists():
    day0 = sorted(P.val_q["day"].unique())[0]
    qi = np.flatnonzero((P.val_q["day"] == day0).to_numpy())[:400]
    for kind in K.KINDS:
        r = W.score("PR", chosen_pr[kind]["setting"], kind, P.val_q.iloc[qi].reset_index(drop=True))
        d = float(np.abs(r - old_pr[kind]["V"][qi]).max())
        ctrl_rows.append({"control": "GraphC PageRank recomputed vs saved", "target": kind, "queries": len(qi), "largest_abs_difference": d, "identical": bool(np.array_equal(r, old_pr[kind]["V"][qi]))})
        log(f"  control GraphC PageRank [{kind}] 400 queries of the first validation Saturday: largest difference {d:.2e}")
    pd.DataFrame(ctrl_rows).to_csv(OUT / "graph_c_control.csv", index=False)

# ---------------------------------------------------------------------------------------------- 3. GraphH PageRank scores
setting = {k: chosen_pr[k]["setting"] for k in K.KINDS}
log(f"PageRank settings (chosen on the training weeks under GraphC, not re-tuned): {setting}")
prh = {}
for part, Q in (("T", P.train_q), ("V", P.val_q)):
    files = {k: RES / "scores" / f"PRH_{k}_{part}.npy" for k in K.KINDS}
    if all(f.exists() for f in files.values()):
        for k in K.KINDS:
            prh[(k, part)] = np.load(files[k])
        continue
    out = W.score_pr_h(Q, setting, log)
    for k in K.KINDS:
        np.save(files[k], out[k])
        prh[(k, part)] = out[k]
    log(f"  GraphH PageRank {part}: {len(Q):,} queries done; free disk {disk():.1f} GB")

# ---------------------------------------------------------------------------------------------- 4. the ranker refitted (same 9 inputs and settings); control: refit on GraphC inputs reproduces the saved one
def fit_ltr(kind, pr_T, pr_V, n_jobs=1):
    rec = K.chosen("LTR", kind)
    cB2, cB3 = K.chosen("B2", kind), K.chosen("B3", kind)
    ld = lambda m, r, part: np.load(SC / f"{m}_{r['setting_index']}_{kind}_{part}.npy")
    FT = K.features(P, kind, np.load(SC / f"B1_0_{kind}_T.npy"), ld("B2", cB2, "T"), ld("B3", cB3, "T"), pr_T, P.train_q["issue"].to_numpy())
    FV = K.features(P, kind, np.load(SC / f"B1_0_{kind}_V.npy"), ld("B2", cB2, "V"), ld("B3", cB3, "V"), pr_V, P.val_q["issue"].to_numpy())
    true = P.train[f"true_{kind}"].to_numpy()
    L = FT.shape[1]
    tr = np.flatnonzero(true >= 0)
    X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
    y = np.zeros((len(tr), L), dtype=int)
    y[np.arange(len(tr)), true[tr]] = 1
    m = algos.build("kg", "lambdarank", {**rec["setting"], "n_jobs": n_jobs}, S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
    return m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32), rec["setting"], len(tr), FT.shape[2]


ltr_old_saved = {k: np.load(SC / f"LTR_{K.chosen('LTR', k)['setting_index']}_{k}_V.npy") for k in K.KINDS}
ltrh, rows = {}, []
for kind in K.KINDS:
    f = RES / "scores" / f"LTRH_{kind}_V.npy"
    sc_ctrl, st, n_tr, n_feat = fit_ltr(kind, old_pr[kind]["T"], old_pr[kind]["V"])
    d = float(np.abs(sc_ctrl - ltr_old_saved[kind]).max())
    same_top3 = float(np.mean(np.argsort(-sc_ctrl, 1, kind="stable")[:, :3] == np.argsort(-ltr_old_saved[kind], 1, kind="stable")[:, :3]))
    rows.append({"control": "ranker refitted on the GraphC PageRank inputs vs the saved ranker (n_jobs 1)", "target": kind, "training_tickets": n_tr, "inputs": n_feat, "setting": str(st), "largest_abs_difference": d,
                 "identical": bool(np.array_equal(sc_ctrl, ltr_old_saved[kind])), "share_of_validation_queries_with_identical_top3_in_order": same_top3})
    log(f"  control ranker [{kind}] refit on GraphC inputs: largest score difference {d:.2e}, identical top 3 in {same_top3:.4f} of the queries")
    if f.exists():
        ltrh[kind] = np.load(f)
    else:
        sc, st, n_tr, n_feat = fit_ltr(kind, prh[(kind, "T")], prh[(kind, "V")])
        np.save(f, sc)
        ltrh[kind] = sc
        log(f"  ranker on GraphH inputs [{kind}]: {n_tr:,} training tickets, {n_feat} inputs, setting {st}")
pd.DataFrame(rows).to_csv(OUT / "graph_h_ranker_control.csv", index=False)

# ---------------------------------------------------------------------------------------------- 5. scores dict and tables
scores = {}
for kind in K.KINDS:
    for m in ("B1", "B2", "B3", "PR", "LTR"):
        scores[(kind, m)] = K.chosen_scores(P, m, kind)
    scores[(kind, "PRH")] = prh[(kind, "V")]
    scores[(kind, "LTRH")] = ltrh[kind]
    scores[(kind, "LTRNOPR")] = np.load(paths.get_results_dir("improve_v1") / "kg" / f"LTRNOPR_{kind}_V.npy")
    scores[(kind, "BUILT")] = K.built_scores(P, kind)


def b4_scores(kind):
    z = np.load(paths.get_results_dir("kg_v2") / "eval" / "scores.npz")
    q2 = pd.read_parquet(paths.get_results_dir("kg_v2") / "eval" / "queries.parquet")
    m = P.val_q.merge(q2.reset_index().rename(columns={"index": "q2"}), on=["pc", "issue", "day"], how="left")["q2"]
    ok = m.notna().to_numpy()
    out = np.zeros((len(P.val_q), len(P.w.target[kind].classes)), dtype=np.float32)
    if kind == "fixtype":
        from ew.kg_v2 import targets as TG2
        c50 = TG2.build(P.w.D)["fixtype"].classes
        src = z["fixtype__B4"][:, [c50.index(c) for c in P.w.target["fixtype"].classes]]
    else:
        src = z["team__B4"]
    out[ok] = src[m[ok].astype(int).to_numpy()]
    return out


for kind in K.KINDS:
    scores[(kind, "B4")] = b4_scores(kind)
EVL = KV.Ev(P, scores)
for kind in K.KINDS:
    for m in ("PR", "LTR", "LTRNOPR", "B3", "B2", "B1"):
        h = EVL.hit[(kind, m)]
        log(f"  {kind} {m}: n {len(h['h3'])}, hit@1 {h['h1'].mean():.3f}, hit@3 {h['h3'].mean():.3f}")
EVL.unchanged(saved, new).to_csv(OUT / "graph_free_methods_unchanged.csv", index=False)

ALL = ["B1", "B2", "B3", "PR", "PRH", "LTRNOPR", "LTR", "LTRH"]
a, ad = EVL.table_a(ALL + ["BUILT"])
a.to_csv(OUT / "table_4_5_given_true_issue.csv", index=False)
ad.to_csv(OUT / "table_4_5_new_minus_old.csv", index=False)
EVL.table_b().to_csv(OUT / "table_4_6_graph_credit_given_true_issue.csv", index=False)
b, bp = EVL.end_to_end(["B3", "PR", "PRH", "LTRNOPR", "LTR", "LTRH"], [("PRH", "PR"), ("LTRH", "LTR"), ("LTR", "LTRNOPR"), ("LTRH", "LTRNOPR")])
b.to_csv(OUT / "table_4_6_graph_credit_end_to_end.csv", index=False)
bp.to_csv(OUT / "table_4_6_graph_credit_end_to_end_paired.csv", index=False)
c, cp = EVL.table_c(["B1", "B2", "B3", "PR", "PRH", "LTRNOPR", "LTR", "LTRH"], [("PRH", "PR"), ("LTRH", "LTR"), ("LTR", "LTRNOPR"), ("LTRH", "LTRNOPR")])
c.to_csv(OUT / "table_4_7_alert_lists.csv", index=False)
cp.to_csv(OUT / "table_4_7_alert_lists_paired.csv", index=False)
EVL.table_d().to_csv(OUT / "table_4_8_ranker_at_alert_time.csv", index=False)
EVL.table_e().to_csv(OUT / "table_4_14_where_the_accuracy_comes_from.csv", index=False)

# history groups (as HISTORY_SPLIT_V1: past ticket = a ticket of the 8 issues resolved before the alert Saturday)
ref = np.load(paths.get_root() / "results" / "compare_v1" / "kg" / "reference.npz", allow_pickle=True)
assert len(P.pairs) == len(ref["pair_ticket"]) and (P.pairs["ticket"].to_numpy() == ref["pair_ticket"]).all() and (P.pairs["issue"].to_numpy() == ref["pair_issue"]).all() and (P.val_qk == ref["pair_qk"]).all(), "pairs differ from reference"
tt = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(S.K)])
h = tt[tt.any_target & tt.resolved.notna()]
hfl, hpc, hres = h[[f"t{i}" for i in range(S.K)]].to_numpy(bool), h["pc"].to_numpy(), pd.to_datetime(h["resolved"]).to_numpy()
by_pc = {}
for r, p_ in enumerate(hpc):
    by_pc.setdefault(p_, []).append(r)
grp = np.empty(len(P.pairs), dtype="U1")
for k, (p_, d_, i_) in enumerate(zip(P.pairs.pc.to_numpy(), P.pairs.day.to_numpy(), P.pairs.issue.to_numpy())):
    rows_ = by_pc.get(p_)
    past = np.asarray(rows_)[hres[np.asarray(rows_)] < d_] if rows_ else np.zeros(0, int)
    grp[k] = "A" if (len(past) and hfl[past, i_].any()) else ("B" if len(past) else "C")
f1, f2 = EVL.table_f(grp, ["B1", "B2", "B3", "B4", "PR", "PRH", "LTRNOPR", "LTR", "LTRH"])
f1.to_csv(OUT / "table_4_15_by_history_group.csv", index=False)
f2.to_csv(OUT / "table_4_15_by_history_group_paired.csv", index=False)
f1[f1["method"].isin(["LTRNOPR", "LTR", "LTRH"])].to_csv(OUT / "figure_4_8_data.csv", index=False)
log("tables written")

# ---------------------------------------------------------------------------------------------- 6. the worked example (FT25, hardware model A) under both graphs
ISS = S.ISSUES.index("Driver reinstall") if "Driver reinstall" in S.ISSUES else 5
fix_classes = P.w.target["fixtype"].classes
if "FT25" in fix_classes:
    ft = fix_classes.index("FT25")
    day = pd.Timestamp("2026-08-29")
    cand = np.flatnonzero(((P.pairs["issue"] == ISS) & (P.pairs["prim"] == ISS) & (P.pairs["day"] == day) & (P.pairs["true_fixtype"] == ft)).to_numpy())
    cx = W.context("fixtype", day)
    found = []
    for k in cand:
        pcix = base.pc_ix[P.pairs["pc"].iloc[k]]
        mod = int(base.model_of[pcix])
        mc = cx.model_counts(ISS, mod)
        if mc is None or int(mc.sum()) != 231 or int(mc[ft]) != 125:
            continue
        q = int(P.val_qk[k])
        own_issue = len(cx.own_positions(pcix, ISS)) and bool(cx.flags[cx.own_positions(pcix, ISS), ISS].any())
        gh = W.graph_h(day, chosen_pr["fixtype"]["setting"]["half_life"])
        def rank_of(sc):
            order = np.argsort(-sc[q], kind="stable")
            return int(np.flatnonzero(order == ft)[0]) + 1, [fix_classes[j] for j in order[:3]], [round(float(sc[q][j]), 3) for j in order[:3]]
        def share(sc):
            s_ = np.maximum(sc[q], 0)
            return round(float(s_[ft] / max(s_.sum(), 1e-12)), 3)
        rec = {"day": str(day.date()), "issue": "Driver reinstall", "model_tickets_about_the_issue": int(mc.sum()), "model_tickets_with_FT25": int(mc[ft]),
               "pc_is_a_node_in_GraphH": bool(gh.pc_map[pcix] >= 0), "model_is_a_node_in_GraphH": bool(gh.model_map[mod] >= 0), "pc_has_own_ticket_about_issue": own_issue}
        for m in ("B1", "B2", "B3", "PR", "PRH", "LTR", "LTRH"):
            r_, top3, top3s = rank_of(scores[("fixtype", m)])
            rec[f"{m}_rank_of_FT25"] = r_
            rec[f"{m}_score_of_FT25"] = round(float(scores[("fixtype", m)][q][ft]), 3)
            rec[f"{m}_top3"] = " ".join(top3)
            rec[f"{m}_top3_scores"] = " ".join(map(str, top3s))
            if m in ("PR", "PRH"):
                rec[f"{m}_share_of_FT25"] = share(scores[("fixtype", m)])
        found.append(rec)
    pd.DataFrame(found).to_csv(OUT / "worked_example_graph_h.csv", index=False)
    log(f"worked example: {len(found)} validation query(ies) match 231 / 125 on 29 Aug")
log(f"done in {time.time() - t0:.0f} s, free disk {disk():.1f} GB")
