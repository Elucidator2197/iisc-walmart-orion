"""allpc_compare_v1 driver D: C10 sequence networks stacked into the best classifier. Tensors of daily event counts (the 66 count channels + 5 'day present' channels of seq_v1, 43 days ending the day before
the Saturday) for the rows of the base frame; GRU and TCN (multi-output, 11 issues; hidden size, dropout, learning rate, loss frame / balanced); their scores (out-of-fold over 3 groups of training weeks for the training
rows, the full fit for the check rows) are added to the inputs of the XGBoost A4. REDUCED grid (see the report). Run: drive_d.py build | run <kind> <hidden> <dropout> <lr> <loss>"""
import json, sys, time, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/build_log/ALLPC_COMPARE_V1_scripts")); sys.path.insert(0, str(ROOT / "src"))
import multiprocessing as mp
import numpy as np, pandas as pd, duckdb
import kit as KT, runner as R, common2 as K, structs as S, s2_frame as S2
from ew.direct_daily import features as DF
from ew.frame_v3b import features as FE, settings as ST, static as SC
from ew.seq_v1 import channels as CH

TD = K.RES / "seq"
TD.mkdir(parents=True, exist_ok=True)
DAYS, SLAB, CHUNK = 43, 21, 40000


def build():
    if (TD / "scaler.json").exists():
        return
    S2.patch_settings(43, 22, KT.NI)
    rows = pd.read_parquet(K.RES / "frame" / "base" / "rows.parquet", columns=["pc_key", "ref_day", "wk"])
    rows["ref_day"] = pd.to_datetime(rows["ref_day"])
    ch, pr = CH.channel_list()
    F, NP = len(ch), len(pr)
    first = ST.window(rows["ref_day"].min(), 1)[0]
    last = ST.window(rows["ref_day"].max(), 1)[1]
    pcs_all = np.array(sorted(rows["pc_key"].unique()))
    X = np.lib.format.open_memmap(TD / "X.npy", mode="w+", dtype=np.float16, shape=(len(rows), DAYS, F))
    P = np.lib.format.open_memmap(TD / "P.npy", mode="w+", dtype=np.uint8, shape=(len(rows), DAYS, NP))
    start = ((rows["ref_day"] - pd.Timedelta(days=DAYS) - first).dt.days).to_numpy()
    assert start.min() >= 0
    idx = start[:, None] + np.arange(DAYS)[None, :]
    plan = DF.Plan(1)
    col_slot = {}
    for j, (t, c) in enumerate(ch):
        col_slot.setdefault(t, []).append(j)
    pres_slot = {"system_events": 0, "events": 1, "crash": 2, "drverr": 3, "changes": 4}
    from ew.seq_v1 import build as SB
    t0 = time.time()
    for ci in range(int(np.ceil(len(pcs_all) / CHUNK))):
        chunk = pcs_all[ci * CHUNK:(ci + 1) * CHUNK]
        pcs = pd.Index(chunk)
        con = duckdb.connect()
        con.execute(f"SET memory_limit='10GB'; SET threads=8; SET temp_directory='{K.TMP}'; SET preserve_insertion_order=false")
        con.register("pcs_df", pd.DataFrame({"pc_key": chunk}))
        con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
        sel = np.flatnonzero(rows["pc_key"].isin(set(chunk)).to_numpy())
        loc = pcs.get_indexer(rows["pc_key"].to_numpy()[sel])
        for sn in CH.TABLES:
            cols = [c for t, c in ch if t == sn]
            A = SB.read_changes(con, pcs, first, last) if sn == "changes" else SB.read_table(con, plan, sn, cols, pcs, first, last)
            slot = col_slot[sn]
            W = A[loc[:, None, None], np.arange(len(cols))[None, None, :], idx[sel][:, :, None]]
            miss = np.isnan(W)
            V = np.log1p(np.maximum(np.where(miss, 0.0, W), 0.0)).astype(np.float16)
            X[sel[:, None, None], np.arange(DAYS)[None, :, None], np.array(slot)[None, None, :]] = V
            if sn in pres_slot:
                P[sel, :, pres_slot[sn]] = (~miss.all(2)).astype(np.uint8)
            del A, W, miss, V
        con.close()
        K.log(f"sequence chunk {ci + 1}: {len(sel):,} rows ({time.time() - t0:.0f} s)")
    X.flush(), P.flush()
    tr = np.flatnonzero((rows["wk"] <= 27).to_numpy())
    s1, s2, n = np.zeros(F), np.zeros(F), 0
    for a in range(0, len(tr), 5000):
        v = np.asarray(X[tr[a:a + 5000]], dtype=np.float64).reshape(-1, F)
        s1 += v.sum(0); s2 += (v ** 2).sum(0); n += v.shape[0]
    mu = s1 / n
    sd = np.sqrt(np.maximum(s2 / n - mu ** 2, 0.0))
    sd = np.where(sd < 1e-6, 1.0, sd)
    (TD / "scaler.json").write_text(json.dumps({"mean": mu.tolist(), "std": sd.tolist(), "channels": F, "present": NP, "scaler_rows": "W22-W27 rows (the first fold's training weeks) for all folds"}))
    K.log(f"sequence tensors written in {time.time() - t0:.0f} s")


def load_seq():
    X = np.load(TD / "X.npy", mmap_mode="r")
    P = np.load(TD / "P.npy", mmap_mode="r")
    sc = json.loads((TD / "scaler.json").read_text())
    return X, P, np.array(sc["mean"], np.float32), np.array(sc["std"], np.float32)


def batch(X, P, mu, sd, idx):
    a = (np.asarray(X[idx], dtype=np.float32) - mu) / sd
    return np.concatenate([a, np.asarray(P[idx], dtype=np.float32)], axis=2)


def make_net(kind, n_in, hidden, dropout, n_out):
    import torch
    class Tcn(torch.nn.Module):
        def __init__(s):
            super().__init__()
            layers, c = [], n_in
            for d in (1, 2, 4):
                layers += [torch.nn.Conv1d(c, hidden, 3, dilation=d, padding=d), torch.nn.ReLU()]
                c = hidden
            s.conv = torch.nn.Sequential(*layers); s.drop = torch.nn.Dropout(dropout); s.out = torch.nn.Linear(hidden, n_out)
        def forward(s, x):
            z = s.conv(x.transpose(1, 2))
            return s.out(s.drop(z.max(dim=2).values))
    class Gru(torch.nn.Module):
        def __init__(s):
            super().__init__()
            s.rnn = torch.nn.GRU(n_in, hidden, batch_first=True); s.drop = torch.nn.Dropout(dropout); s.out = torch.nn.Linear(hidden, n_out)
        def forward(s, x):
            o, h = s.rnn(x)
            return s.out(s.drop(h[-1]))
    return Tcn() if kind == "tcn" else Gru()


def train_predict(kind, params, Xs, Ps, mu, sd, tr_idx, Ytr, wtr, pred_sets, seed=0, epochs=8):
    import torch
    torch.set_num_threads(11)
    torch.manual_seed(seed)
    rng = np.random.RandomState(seed)
    net = make_net(kind, Xs.shape[2] + Ps.shape[2], params["hidden"], params["dropout"], Ytr.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=params["lr"])
    Yt = torch.from_numpy(Ytr.astype(np.float32))
    if params["loss"] == "balanced":
        pos = np.maximum(Ytr.sum(0), 1.0)
        posw = torch.from_numpy(((len(Ytr) - Ytr.sum(0)) / pos).astype(np.float32))
        wt = None
    else:
        posw = None
        wt = torch.from_numpy((wtr / wtr.mean()).astype(np.float32))
    bs = 512
    for ep in range(epochs):
        net.train()
        perm = rng.permutation(len(tr_idx))
        for a in range(0, len(perm), bs):
            b = perm[a:a + bs]
            xb = torch.from_numpy(batch(Xs, Ps, mu, sd, tr_idx[b]))
            logit = net(xb)
            if posw is not None:
                loss = torch.nn.functional.binary_cross_entropy_with_logits(logit, Yt[b], pos_weight=posw)
            else:
                loss = (torch.nn.functional.binary_cross_entropy_with_logits(logit, Yt[b], reduction="none").mean(1) * wt[b]).mean()
            opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    outs = []
    with torch.no_grad():
        for pidx in pred_sets:
            o = np.zeros((len(pidx), Ytr.shape[1]), np.float32)
            for a in range(0, len(pidx), 2048):
                o[a:a + 2048] = torch.sigmoid(net(torch.from_numpy(batch(Xs, Ps, mu, sd, pidx[a:a + 2048])))).numpy()
            outs.append(o)
    return outs


def net_job(kind, params, fold, out):
    """The out-of-fold chances of the net on the training rows (ratio 20, 3 week groups, trained on ratio 10) and its chances on the check rows; written to `out`."""
    F = KT.frame("base")
    Xs, Ps, mu, sd = load_seq()
    (tlo, thi), (clo, chi) = KT.FOLDS[fold]
    tr20 = F.sel(tlo, thi, KT.TRAIN_RATIO)
    tr10 = F.sel(tlo, thi, 10)
    ck = F.sel(clo, chi, KT.CHECK_RATIO)
    wk10, wk20 = F.wk[tr10], F.wk[tr20]
    weeks = sorted(set(wk10))
    groups = [weeks[i::3] for i in range(3)]
    scores = np.full((len(F.rows), KT.NI), np.nan, np.float32)
    for g in groups:
        h10, h20 = np.isin(wk10, g), np.isin(wk20, g)
        (o,) = train_predict(kind, params, Xs, Ps, mu, sd, tr10[~h10], F.Y[tr10[~h10]], F.weight(tr10[~h10], 10), [tr20[h20]])
        scores[tr20[h20]] = o
    (o,) = train_predict(kind, params, Xs, Ps, mu, sd, tr10, F.Y[tr10], F.weight(tr10, 10), [ck])
    scores[ck] = o
    np.save(out, scores)


def stack_run(kind, params, folds=("fold1", "fold2", "fold3"), tag=None):
    F = KT.frame("base")
    W = R.worlds("base")
    A4 = KT.input_set(F, "A4")
    Xs, Ps, mu, sd = load_seq()
    cand = tag or f"{kind.upper()} h{params['hidden']} d{params['dropout']} lr{params['lr']} {params['loss']}"
    for fold in folds:
        pj = {"kind": kind, **params}
        key = KT.setting_key("C10_sequence", cand, pj, fold)
        if key in KT.load_scores("C10_sequence"):
            continue
        t0 = time.time()
        (tlo, thi), (clo, chi) = KT.FOLDS[fold]
        tr20 = F.sel(tlo, thi, KT.TRAIN_RATIO)
        tr10 = F.sel(tlo, thi, 10)
        ck = F.sel(clo, chi, KT.CHECK_RATIO)
        out = TD / f"net_scores_{key}.npy"
        if not out.exists():                       # the nets run in a fresh (spawned) process: forking the XGBoost pool after torch has used its threads hangs
            with mp.get_context("spawn").Pool(1) as pool:
                pool.apply(net_job, (kind, params, fold, str(out)))
        scores = np.load(out)
        t_net = time.time() - t0
        F2 = copy.copy(F)
        F2.X = np.hstack([F.X, scores])
        F2.cols = F.cols + [f"seq__{i}" for i in range(KT.NI)]
        ci = np.concatenate([A4, F.X.shape[1] + np.arange(KT.NI)])
        r = KT.fold_fit(F2, fold, ci, "xgb", {}, 0, KT.TRAIN_RATIO, None, 4)
        S.record("C10_sequence", cand, pj, fold, W[fold].vectors(r["cal"]), W[fold], r["fit_seconds"] + t_net * 11, len(ci), len(r["tr"]))
        K.log(f"C10 {cand} {fold}: nets {t_net:.0f} s, stacked XGBoost {r['wall_seconds']:.0f} s wall")
        del F2, scores


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "build":
        build()
    else:
        kind = a[1]
        stack_run(kind, {"hidden": int(a[2]), "dropout": float(a[3]), "lr": float(a[4]), "loss": a[5]}, folds=tuple(a[6].split(",")) if len(a) > 6 else ("fold1", "fold2", "fold3"))
