"""24-J item 1, validation check: the same stack code on the saved validation inputs (text scores, ranker scores of results/improve_v2/i1; read only). Compares with the saved stack scores and reports the hit rates of the original
(1,305 team / 970 fix tickets of the step-21 set). Run: PYTHONPATH=src .venv/bin/python docs/build_log/J_24J_scripts/j0_validation_repro.py"""
import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from jcommon import *
V = ROOT / "results/improve_v2/i1"
tk = pd.read_parquet(V / "tickets.parquet")
FOLDS = T.FOLD_WEEKS
resolved = pd.to_datetime(tk["resolved"]); wk = tk["open_wk"].to_numpy(int)
y = {"team": tk["team_idx"].to_numpy(int), "fix": tk["fix_idx"].to_numpy(int)}
out_rows, t0 = [], time.time()
for kind in ("team", "fix"):
    ts = np.load(V / f"textscores_{kind}.npz"); lt = np.load(V / f"ltr_{kind}.npz", allow_pickle=True); saved = np.load(V / f"stack_{kind}.npz")
    ncls = ts["oof_a"].shape[1]
    D = DD(tk, {kind: list(range(ncls))}, y, wk)
    train_ok = (wk <= 31) & (resolved < pd.Timestamp("2026-08-08")).to_numpy() & (y[kind] >= 0)
    oof_idx, val_idx = ts["oof_idx"], ts["val_idx"]
    assert (oof_idx == np.flatnonzero(train_ok & (wk >= 22))).all()
    sc, rec, _ = stack_fit_predict(D, kind, train_ok, FOLDS, oof_idx, ts["oof_a"], ts["oof_b"], {"score": lt["score_train"], "tk": lt["tk_train"]}, val_idx, ts["val_a"], ts["val_b"], {"score": lt["score_val"], "tk": lt["tk_val"]})
    h_new, h_old = T.hit_rates(sc, y[kind][val_idx]), T.hit_rates(saved["val"], y[kind][val_idx])
    same_top3 = float((np.argsort(-sc, 1, kind="stable")[:, :3] == np.argsort(-saved["val"], 1, kind="stable")[:, :3]).all(1).mean())
    A = np.isin(tk["tk"].to_numpy()[val_idx], lt["tk_val"]) & (y[kind][val_idx] >= 0)
    for nm, h in (("saved (improve_v2)", h_old), ("this code", h_new)):
        out_rows.append(dict(target=kind, run=nm, set="8 issues (step-21 ticket set)", n=int(A.sum()), hit1=int(h["h1"][A].sum()), hit3=int(h["h3"][A].sum()), hit1_rate=float(h["h1"][A].mean()), hit3_rate=float(h["h3"][A].mean()),
                             all_P_n=int(len(val_idx)), all_P_hit3_rate=float(h["h3"].mean())))
    out_rows[-1]["share_identical_top3_with_saved"] = same_top3
    print(kind, "identical top 3 with the saved scores:", same_top3, f"[{time.time()-t0:.0f} s]")
R = pd.DataFrame(out_rows); R.to_csv(ROOT / "reports/j_24j/item1_validation_reproduction.csv", index=False); pd.set_option("display.width", 250); print(R.round(4).to_string())
