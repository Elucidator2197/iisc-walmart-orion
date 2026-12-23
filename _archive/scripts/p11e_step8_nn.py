#!/usr/bin/env python3
"""Prompt 11e step 8: small neural networks on the raw days (fleet folds only).

Input: each example's window, 42 days (ending 3 days before the reference day, as the 135 inputs) x 15 daily
readings. Design choices (stated, not tuned): counts and sizes with long tails (event and crash counts, disk free,
uptime) get log1p; every reading is standardised with the fold's training rows; a missing day or reading is filled
with the training mean (0 after standardising) and no mask channel is given, so a missing reading cannot act as risk
(the v5.3 rule). Models (torch, CPU):
  1-D CNN: two Conv1d layers (channels c, kernel k, ReLU), global average + max pooling, linear -> 1 logit;
           grid c in {16, 32, 64} x k in {3, 7}.
  GRU:     GRU (hidden h, layers l), last hidden state -> linear -> 1 logit; grid h in {16, 32, 64} x l in {1, 2}.
Training: weighted binary cross-entropy (positive weight = negatives / positives of the training rows: class weights),
Adam lr 1e-3, batch 256, at most 30 epochs, early stopping (patience 3) on ROC-AUC of an inner validation set taken
from the training weeks only (the last training week; fold 1, which trains on W35 alone: a stratified 20% of W35).
Each configuration is scored on all 4 folds; per architecture the configuration with the best fold mean is compared
with the tree model (the 135-input v6 Random Forest of the base frame) and with both combined (mean of the two
scores' within-fold ranks), add-on rule for the combination.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

SPAN = P.WINDOW["lookback"] - C.GAP
LOG1P = {"event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count", "disk_free",
         "uptime"}
torch.set_num_threads(6)


def sequences(f):
    p = P.RUN / "step8_sequences.npy"
    if p.exists():
        return np.load(p)
    st = P.store()
    X = np.full((len(f), SPAN, len(C.METRICS)), np.nan, dtype=np.float32)
    for i, (h, end) in enumerate(zip(f["host"], f["end_day"])):
        if h not in st.index:
            continue
        d, v = st.window(h, int(end), SPAN)
        if len(d):
            X[i, (d - (int(end) - SPAN + 1)).astype(int)] = v
    for j, m in enumerate(C.METRICS):
        if m in LOG1P:
            X[:, :, j] = np.sign(X[:, :, j]) * np.log1p(np.abs(X[:, :, j]))
    np.save(p, X)
    return X


class CNN(nn.Module):
    def __init__(self, c, k):
        super().__init__()
        self.net = nn.Sequential(nn.Conv1d(15, c, k, padding=k // 2), nn.ReLU(), nn.Conv1d(c, c, k, padding=k // 2), nn.ReLU())
        self.out = nn.Linear(2 * c, 1)

    def forward(self, x):                      # x: batch, days, 15
        h = self.net(x.transpose(1, 2))
        return self.out(torch.cat([h.mean(2), h.amax(2)], 1)).squeeze(1)


class GRU(nn.Module):
    def __init__(self, h, l):
        super().__init__()
        self.rnn = nn.GRU(15, h, num_layers=l, batch_first=True)
        self.out = nn.Linear(h, 1)

    def forward(self, x):
        _, hn = self.rnn(x)
        return self.out(hn[-1]).squeeze(1)


def train_one(make, xtr, ytr, xes, yes, seed=P.SEED):
    torch.manual_seed(seed)
    np.random.seed(seed)
    m = make()
    opt = torch.optim.Adam(m.parameters(), lr=1e-3)
    pw = torch.tensor((ytr == 0).sum() / max(1, (ytr == 1).sum()), dtype=torch.float32)
    lossf = nn.BCEWithLogitsLoss(pos_weight=pw)
    xt, yt = torch.tensor(xtr), torch.tensor(ytr, dtype=torch.float32)
    xe = torch.tensor(xes)
    best, best_state, bad, hist = -1, None, 0, []
    rng = np.random.default_rng(seed)
    for ep in range(30):
        m.train()
        for b in np.array_split(rng.permutation(len(xt)), max(1, len(xt) // 256)):
            opt.zero_grad()
            loss = lossf(m(xt[b]), yt[b])
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            s = torch.sigmoid(m(xe)).numpy()
        a = roc_auc_score(yes, s) if 0 < yes.sum() < len(yes) else 0.5
        hist.append(float(a))
        if a > best:
            best, best_state, bad = a, {k: v.clone() for k, v in m.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= 3:
                break
    m.load_state_dict(best_state)
    return m, {"epochs": len(hist), "best_inner_auc": float(best), "inner_auc_by_epoch": hist}


def metrics(y, s, w):
    return {"auc": float(roc_auc_score(y, s)), "ap": float(average_precision_score(y, s)), "p_at_50": P._prec_top(y, s, 50),
            "p_at_100": P._prec_top(y, s, 100), "fleet_p_top_0.5pct": P._prec_fleet(y, s, w)}


def main():
    t = P.Timer("11e step 8 neural networks")
    f = P.base_frame()
    base = P.baseline(f)
    X = sequences(f)
    y, w, wk = f["label_hw"].to_numpy(int), f["sample_weight"].to_numpy(float), f["week"].to_numpy()
    tree = pd.read_parquet(P.PRED / "baseline" / "baseline_135.parquet")
    grids = [("cnn", (c, k)) for c in (16, 32, 64) for k in (3, 7)] + [("gru", (h, l)) for h in (16, 32, 64) for l in (1, 2)]
    res = {"design": __doc__, "configs": {}}
    prog = P.RUN / "step8_progress.json"
    done = json.loads(prog.read_text()) if prog.exists() else {}
    for arch, prm in grids:
        name = f"{arch}_{prm[0]}_{prm[1]}"
        if name in done:
            res["configs"][name] = done[name]
            continue
        tc = time.time()
        rows, preds = [], []
        for lab, tr, va in P.folds(f):
            tri = np.flatnonzero(tr)
            trw = sorted(set(wk[tri]))
            if len(trw) > 1:
                inner = tri[wk[tri] == trw[-1]]
                fit_ = tri[wk[tri] != trw[-1]]
            else:
                rng = np.random.default_rng(P.SEED)
                pos, neg = tri[y[tri] == 1], tri[y[tri] == 0]
                inner = np.r_[rng.choice(pos, len(pos) // 5, replace=False), rng.choice(neg, len(neg) // 5, replace=False)]
                fit_ = np.setdiff1d(tri, inner)
            mu = np.nanmean(X[fit_], axis=(0, 1))
            sd = np.nanstd(X[fit_], axis=(0, 1))
            sd[~np.isfinite(sd) | (sd == 0)] = 1
            Z = np.nan_to_num((X - mu) / sd, nan=0.0).astype(np.float32)
            make = (lambda: CNN(*prm)) if arch == "cnn" else (lambda: GRU(*prm))
            m, info = train_one(make, Z[fit_], y[fit_], Z[inner], y[inner])
            m.eval()
            vai = np.flatnonzero(va)
            with torch.no_grad():
                s = torch.sigmoid(m(torch.tensor(Z[vai]))).numpy()
            r = {"fold": lab, **metrics(y[vai], s, w[vai]), **info}
            rows.append(r)
            preds.append(pd.DataFrame({"pc_key": f.loc[vai, "host"].to_numpy(), "ref_date": f.loc[vai, "ref_date"].to_numpy(),
                                       "week": wk[vai], "label": y[vai], "score": s, "fold": lab, "sample_weight": w[vai]}))
        d = P.PRED / "11e_step8_nn"
        d.mkdir(parents=True, exist_ok=True)
        pd.concat(preds).to_parquet(d / f"{name}.parquet", index=False)
        out = {"arch": arch, "params": prm, "folds": rows, "mean_auc": float(np.mean([r["auc"] for r in rows])),
               "seconds": round(time.time() - tc, 1)}
        res["configs"][name] = out
        done[name] = out
        prog.write_text(json.dumps(done, indent=1, default=str))
        P.add_rows([P.row("11e step 8 neural networks", f"{arch.upper()} on the raw days (42 x 15)",
                          f"{name}: {'channels' if arch == 'cnn' else 'hidden'} {prm[0]}, {'kernel' if arch == 'cnn' else 'layers'} {prm[1]}",
                          r["fold"], k, r[k], "grid", "runs/2026-10-24_11e/11e_step8_nn.json")
                    for r in rows for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct", "epochs")])
        P.log(f"{name}: folds {[round(r['auc'], 4) for r in rows]} mean {out['mean_auc']:.4f} ({out['seconds']:.0f}s)")
    # best configuration per architecture, against the tree and combined
    for arch in ("cnn", "gru"):
        best = max((v for v in res["configs"].values() if v["arch"] == arch), key=lambda v: v["mean_auc"])
        name = f"{arch}_{best['params'][0]}_{best['params'][1]}"
        nnp = pd.read_parquet(P.PRED / "11e_step8_nn" / f"{name}.parquet")
        comb_rows, tree_rows, nn_rows = [], [], []
        cp = []
        for (lab, tr, va), b in zip(P.folds(f), base):
            tv = tree[tree["fold"] == lab].reset_index(drop=True)
            nv = nnp[nnp["fold"] == lab].reset_index(drop=True)
            assert (tv["pc_key"].to_numpy() == nv["pc_key"].to_numpy()).all()
            rt, rn = tv["score"].rank(pct=True).to_numpy(), nv["score"].rank(pct=True).to_numpy()
            sc = (rt + rn) / 2
            yy, ww = tv["label"].to_numpy(int), tv["sample_weight"].to_numpy(float)
            comb_rows.append({"fold": lab, **metrics(yy, sc, ww)})
            tree_rows.append({"fold": lab, **metrics(yy, tv["score"].to_numpy(), ww)})
            nn_rows.append({"fold": lab, **metrics(yy, nv["score"].to_numpy(), ww)})
            cp.append(tv.assign(score=sc))
        pd.concat(cp).to_parquet(P.PRED / "11e_step8_nn" / f"combined_tree_{name}.parquet", index=False)
        gains = [c["auc"] - t_["auc"] for c, t_ in zip(comb_rows, tree_rows)]
        adopt, mean, nb, rule = P.SP.addon_adopt(gains)
        res[f"best {arch}"] = {"config": name, "nn": nn_rows, "tree": tree_rows, "combined": comb_rows,
                               "combined_gain_vs_tree": gains, "mean_gain": mean, "better_folds": nb, "kept": bool(adopt),
                               "nn_minus_tree_mean_auc": float(np.mean([a["auc"] - b["auc"] for a, b in zip(nn_rows, tree_rows)]))}
        dec = "kept" if adopt else "not kept"
        P.add_rows([P.row("11e step 8 neural networks", f"tree + best {arch.upper()} combined (mean of within-fold ranks)",
                          name, r["fold"], k, r[k], dec, "runs/2026-10-24_11e/11e_step8_nn.json")
                    for r in comb_rows for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct")]
                   + [P.row("11e step 8 neural networks", f"tree + best {arch.upper()} combined", name, "mean of 4 folds",
                            "auc_gain_vs_tree", mean, dec, "runs/2026-10-24_11e/11e_step8_nn.json")])
        P.log(f"best {arch} {name}: nn {[round(r['auc'], 4) for r in nn_rows]}, combined gains {[round(g, 4) for g in gains]} "
              f"mean {mean:+.4f} better {nb}/4 -> {dec}")
    P.save("11e_step8_nn", res)
    t.done()


if __name__ == "__main__":
    main()
