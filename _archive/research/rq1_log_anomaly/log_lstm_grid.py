"""B3 - Give the sequence models a fair test: an LSTM grid chosen on W35 <-> W36, and a dominant-event check.

Grid (DeepLog-style next-event LSTM): embedding 16 / 32 x hidden 32 / 64 / 128 x context 10 / 20 / 50 events x
epochs 3 / 10, with two window scores (mean next-event surprise; share of next events outside the top 5). Every fit
uses the same training budget: 300,000 event windows sampled (fixed seed) from the fit period, so differences come
from the setting, not the data size. Label: a Critical event 1-3 days after the device-day (the S2 label).
  * Selection (unsupervised models, so "train" = the event history the model learns from):
      W35 -> W36: learn from events up to 30 Aug, score device-days 31 Aug - 3 Sep;
      W36 -> W35: learn from events 31 Aug - 6 Sep, score device-days 24 - 30 Aug.
    Scored device-days end their label window by 6 Sep, so no W37 event is used to choose.
  * Report once: W37 (learn up to 6 Sep, score 7 - 13 Sep) and W38-W41 (learn up to 13 Sep, score 14 Sep - 6 Oct).
  * Adoption rule as everywhere: the winner replaces the default (emb 16, hidden 64, context 10, 3 epochs) only with
    >= +0.02 mean ROC-AUC and a win on both selection folds.
Dominant-event check (S2 protocol: learn up to 31 Aug, score 1 - 10 Sep): the StorDiag 507 disk-diagnostic event is
~97% of all events. Markov, LSTM and PCA are rerun with it (a) as is, (b) removed, (c) collapsed to one per device-day.
Every result keeps the F4 split: devices with / without a Critical event in the 7-day window. 95% CIs: bootstrap
over devices.
Run: python3 -m research.rq1_log_anomaly.log_lstm_grid
"""

import itertools
import json
import time

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from research.rq1_log_anomaly import log_anomaly as LA
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.log_lstm_grid")["RESULTS"]
OUT_JSON = _paths("research.log_lstm_grid")["OUT_JSON"]
FRAGMENT = RESULTS / "s2_b3_sections.md"
MARKER = _cfg("research", "log_lstm_grid")["MARKER"]
DOM = _cfg("research", "log_lstm_grid")["DOM"]
GRID = _cfg("research", "log_lstm_grid")["GRID"]
DEFAULT = _cfg("research", "log_lstm_grid")["DEFAULT"]
N_TRAIN, BATCH, LR, HIST_CAP, TOPG = 300_000, 1024, 3e-3, 5000, LA.TOPG
FOLDS = _cfg("research", "log_lstm_grid")["FOLDS"]
REPORT = _cfg("research", "log_lstm_grid")["REPORT"]
SCORES = _cfg("research", "log_lstm_grid")["SCORES"]
SCORE_NAMES = _cfg("research", "log_lstm_grid")["SCORE_NAMES"]


class LSTMNext:
    def __init__(self, k, emb, hidden, ctx, epochs, seed=C.RANDOM_STATE):
        import torch
        torch.manual_seed(seed)
        torch.set_num_threads(8)
        self.k, self.ctx, self.epochs, self.torch = k, ctx, epochs, torch
        nn = torch.nn

        class Net(nn.Module):
            def __init__(s):
                super().__init__()
                s.e, s.l, s.o = nn.Embedding(k + 1, emb), nn.LSTM(emb, hidden, batch_first=True), nn.Linear(hidden, k)

            def forward(s, x):
                h, _ = s.l(s.e(x))
                return s.o(h[:, -1])
        self.net = Net()

    def _windows(self, s, idx):
        pad = np.r_[np.full(self.ctx, self.k), s]
        return pad[idx[:, None] + np.arange(self.ctx)[None, :]], s[idx]

    def fit(self, seqs, n_train=N_TRAIN):
        torch = self.torch
        rng = np.random.default_rng(C.RANDOM_STATE)
        lens = np.array([len(s) for s in seqs])
        owner = rng.choice(len(seqs), n_train, p=lens / lens.sum())
        xs, ys = [], []
        for j in np.unique(owner):
            pos = rng.integers(0, lens[j], int((owner == j).sum()))
            x, y = self._windows(seqs[j], pos)
            xs.append(x)
            ys.append(y)
        x, y = torch.tensor(np.vstack(xs)), torch.tensor(np.concatenate(ys))
        opt = torch.optim.Adam(self.net.parameters(), lr=LR)
        loss_f = torch.nn.CrossEntropyLoss()
        g = torch.Generator().manual_seed(C.RANDOM_STATE)
        for _ in range(self.epochs):
            perm = torch.randperm(len(y), generator=g)
            for b in range(0, len(y), BATCH):
                i = perm[b:b + BATCH]
                opt.zero_grad()
                loss_f(self.net(x[i]), y[i]).backward()
                opt.step()
        return self

    def surprise(self, s, idx):
        """(-log P(true next), true next outside the top-g) for events at positions idx of sequence s."""
        torch = self.torch
        nll, miss = np.empty(len(idx)), np.empty(len(idx))
        with torch.no_grad():
            for b in range(0, len(idx), 8192):
                x, y = self._windows(s, idx[b:b + 8192])
                lp = torch.log_softmax(self.net(torch.tensor(x)), 1).numpy()
                t = lp[np.arange(len(y)), y]
                nll[b:b + 8192] = -t
                miss[b:b + 8192] = ((lp > t[:, None]).sum(1) >= TOPG).astype(float)
        return nll, miss


# ------------------------------------------------------------------ data
def coded(seq_ev, lo, hi):
    """V4: (k, seq_ev with code column t). The vocabulary holds the templates seen on the learn days lo..hi only;
    templates first seen on other days share the UNSEEN code."""
    s = seq_ev if lo is None else seq_ev[seq_ev["d"] >= pd.Timestamp(lo)]
    names = sorted(s.loc[s["d"] <= pd.Timestamp(hi), "template_id"].astype(str).unique())
    vocab = {t: i for i, t in enumerate(names)}
    vocab[LA.UNSEEN] = len(vocab)
    t = seq_ev["template_id"].astype(str).map(vocab).fillna(vocab[LA.UNSEEN]).astype(int)
    return len(vocab), seq_ev.assign(t=t)


def sequences(seq_ev, lo, hi):
    """Per device: template codes of events with lo <= d <= hi (last HIST_CAP)."""
    s = seq_ev
    if lo is not None:
        s = s[s["d"] >= pd.Timestamp(lo)]
    s = s[s["d"] <= pd.Timestamp(hi)]
    return [g["t"].to_numpy()[-HIST_CAP:] for _, g in s.groupby("host", sort=False) if len(g) > 1]


def device_day_frame(ev, d0, d1):
    dd = LA.device_days(ev, d0, d1)
    crit = LA._days_by_host(ev[ev["level"] == "Critical"])
    h, d = dd["host"].to_numpy(), dd["d"]
    dd["y"] = LA._any_between(crit, h, d, 1, 3).astype(int)
    dd["crit_in_window"] = LA._any_between(crit, h, d, -(LA.WIN - 1), 0)
    return dd


def score_lstm(model, seq_ev, dd, d0, d1):
    """Window-mean LSTM scores per device-day; every event is scored with its real predecessors."""
    lo = pd.Timestamp(d0) - pd.Timedelta(days=LA.WIN - 1)
    parts = []
    for h, g in seq_ev[seq_ev["d"] <= pd.Timestamp(d1)].groupby("host", sort=False):
        days = g["d"].to_numpy()
        idx = np.flatnonzero(days >= np.datetime64(lo))
        if not len(idx):
            continue
        nll, miss = model.surprise(g["t"].to_numpy(), idx)
        parts.append(pd.DataFrame({"host": h, "d": days[idx], "lstm_nll": nll, "lstm_miss": miss}))
    per_ev = pd.concat(parts, ignore_index=True)
    return LA.window_mean(per_ev, dd, list(SCORES))


def score_markov(seq_ev, train, k, dd, d0, d1):
    mk = LA.Markov().fit(train, k)
    lo = pd.Timestamp(d0) - pd.Timedelta(days=LA.WIN - 1)
    parts = []
    for h, g in seq_ev[(seq_ev["d"] <= pd.Timestamp(d1))].groupby("host", sort=False):
        days = g["d"].to_numpy()
        keep = days >= np.datetime64(lo)
        if keep.any():
            parts.append(pd.DataFrame({"host": h, "d": days[keep], "markov": mk.surprise(g["t"].to_numpy())[keep]}))
    return LA.window_mean(pd.concat(parts, ignore_index=True), dd, ["markov"])


def auc_ci(y, s, groups, n_boot=500):
    if not 0 < y.sum() < len(y):
        return np.nan, np.nan, np.nan
    lo, hi = LA.boot_ci(y, s, groups, roc_auc_score, n_boot)
    return roc_auc_score(y, s), lo, hi


def split_aucs(dd, col, n_boot=500):
    out = {}
    for name, m in (("all", np.ones(len(dd), bool)), ("with Critical in window", dd["crit_in_window"].to_numpy()),
                    ("without Critical in window", ~dd["crit_in_window"].to_numpy())):
        part = dd[m]
        out[name] = auc_ci(part["y"].to_numpy(), part[col].to_numpy(), part["host"].to_numpy(), n_boot)
    return out


# ------------------------------------------------------------------ grid
def run_grid(seq_ev, ev, log):
    rows, frames, coded_by_fold = [], {}, {}
    for fold, (tl, th, d0, d1) in FOLDS.items():
        frames[fold] = device_day_frame(ev, d0, d1)
        coded_by_fold[fold] = coded(seq_ev, tl, th)
        log(f"  {fold}: {len(frames[fold]):,} device-days, {int(frames[fold]['y'].sum()):,} positive, "
            f"vocabulary {coded_by_fold[fold][0] - 1} templates + unseen")
    combos = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
    for i, cfg in enumerate(combos, 1):
        t0 = time.time()
        r = {**cfg}
        for fold, (tl, th, d0, d1) in FOLDS.items():
            k, s_ev = coded_by_fold[fold]
            m = LSTMNext(k, cfg["emb"], cfg["hidden"], cfg["ctx"], cfg["epochs"]).fit(sequences(s_ev, tl, th))
            dd = frames[fold].copy()
            dd[list(SCORES)] = score_lstm(m, s_ev, dd, d0, d1).to_numpy()
            for sc in SCORES:
                r[f"{fold} | {sc}"] = roc_auc_score(dd["y"], dd[sc])
        rows.append(r)
        log(f"  [{i}/{len(combos)}] {cfg} " + " ".join(f"{k_.split(' |')[0][:3]}{k_.split('| ')[1][5:9]}={v:.3f}"
                                                         for k_, v in r.items() if "|" in k_)
            + f" ({time.time() - t0:.0f}s)")
    g = pd.DataFrame(rows)
    best = None
    for sc in SCORES:
        cols = [f"{f} | {sc}" for f in FOLDS]
        g[f"mean | {sc}"] = g[cols].mean(1)
    long = pd.concat([g[list(GRID) + [f"{f} | {sc}" for f in FOLDS] + [f"mean | {sc}"]]
                     .rename(columns={**{f"{f} | {sc}": f for f in FOLDS}, f"mean | {sc}": "mean"}).assign(score=sc)
                      for sc in SCORES], ignore_index=True)
    best = long.sort_values(["mean"], ascending=False).iloc[0]
    is_def = np.all([long[p] == v for p, v in DEFAULT.items()], axis=0)
    default = long[is_def & (long["score"] == best["score"])].iloc[0]
    gains = [best[f] - default[f] for f in FOLDS]
    adopt = bool(np.mean(gains) >= 0.02 and min(gains) > 0)
    return long, best, default, gains, adopt


def report_periods(seq_ev, ev, cfgs, log):
    out = {}
    for period, (tl, th, d0, d1) in REPORT.items():
        dd = device_day_frame(ev, d0, d1)
        k, s_ev = coded(seq_ev, tl, th)
        train = sequences(s_ev, tl, th)
        for name, cfg in cfgs.items():
            m = LSTMNext(k, cfg["emb"], cfg["hidden"], cfg["ctx"], cfg["epochs"]).fit(train)
            sc = score_lstm(m, s_ev, dd, d0, d1)
            for s in SCORES:
                dd[f"{name} | {s}"] = sc[s].to_numpy()
        dd["markov"] = score_markov(s_ev, train, k, dd, d0, d1)["markov"].to_numpy()
        res = {c: split_aucs(dd, c) for c in [c for c in dd.columns if " | " in c] + ["markov"]}
        out[period] = {"n": len(dd), "pos": int(dd["y"].sum()), "devices": int(dd["host"].nunique()), "auc": res}
        log(f"  report {period}: done")
    return out


# ------------------------------------------------------------------ dominant event
def variant_events(ev, how):
    if how == "as is":
        return ev
    if how == "removed":
        return ev[ev["template_id"].astype(str) != DOM].reset_index(drop=True)
    dom = ev["template_id"].astype(str) == DOM
    one = ev[dom].drop_duplicates(["host", "d"]).assign(n=1)
    return pd.concat([ev[~dom], one]).sort_values(["host", "ts"]).reset_index(drop=True)


def dominant_check(ev, cfg, log):
    fit, test, _ = LA.SPLITS["critical"]
    out = {}
    base_dd = device_day_frame(ev, test[0], test[1])
    for how in ("as is", "removed", "collapsed to one per device-day"):
        e = variant_events(ev, how)
        vocab, _ = LA.fit_vocab(e, fit[1])
        k, seq_ev = coded(LA.collapse(e), None, fit[1])
        dd = base_dd.copy()
        train = sequences(seq_ev, None, fit[1])
        dd["markov"] = score_markov(seq_ev, train, k, dd, test[0], test[1])["markov"].to_numpy()
        m = LSTMNext(k, cfg["emb"], cfg["hidden"], cfg["ctx"], cfg["epochs"]).fit(train)
        dd[list(SCORES)] = score_lstm(m, seq_ev, dd, test[0], test[1]).to_numpy()
        full = LA.device_days(e, fit[0], test[1])
        x = np.log1p(LA.count_matrix(e, full, vocab))
        is_fit = (full["d"] <= pd.Timestamp(fit[1])).to_numpy()
        z = StandardScaler().fit(x[is_fit]).transform(x)
        pca = PCA(n_components=min(10, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit])
        full["pca"] = ((z - pca.inverse_transform(pca.transform(z))) ** 2).sum(1)
        dd = dd.merge(full[["host", "d", "pca"]], on=["host", "d"], how="left").fillna({"pca": 0.0})
        out[how] = {"events": int(len(seq_ev)), "templates": k,
                    "auc": {c: split_aucs(dd, c) for c in ("pca", "markov", *SCORES)}}
        log(f"  dominant event {how}: {len(seq_ev):,} sequence events")
    return out


# ------------------------------------------------------------------ report
def fmt(t):
    v, lo, hi = t
    return "-" if np.isnan(v) else f"{v:.3f} ({lo:.3f}-{hi:.3f})"


def write(res):
    g = pd.DataFrame(res["grid"])
    best, default = res["best"], res["default"]
    L = [MARKER, "", "## B3a. LSTM tuning (grid chosen on W35 <-> W36)", "",
         f"*Grid: embedding {GRID['emb']}, hidden {GRID['hidden']}, context {GRID['ctx']} events, epochs "
         f"{GRID['epochs']}, two window scores = {len(g)} settings x 2 folds. Same training budget for every fit: "
         f"{N_TRAIN:,} event windows sampled (seed {C.RANDOM_STATE}) from the fit period, Adam lr {LR}, batch {BATCH}. "
         "Label: Critical event 1-3 days later. Fold W35 -> W36 learns from events to 30 Aug and scores 31 Aug - 3 "
         "Sep; W36 -> W35 learns from 31 Aug - 6 Sep and scores 24 - 30 Aug (label windows close by 6 Sep). "
         "ROC-AUC per fold; chosen by the mean.*", "",
         "**Top 10 settings and the default** (selection folds):", ""]
    top = g.sort_values("mean", ascending=False).head(10)
    is_def = np.all([g[p] == v for p, v in DEFAULT.items()], axis=0)
    show = pd.concat([top, g[is_def]]).drop_duplicates()
    show = show.assign(score=show["score"].map(SCORE_NAMES)).round(3)
    L += [EV._md(show, index=False), "",
          f"**Winner:** embedding {int(best['emb'])}, hidden {int(best['hidden'])}, context {int(best['ctx'])}, "
          f"{int(best['epochs'])} epochs, score = {SCORE_NAMES[best['score']]}: mean {best['mean']:.3f} vs default "
          f"{default['mean']:.3f} (fold gains {', '.join(f'{x:+.3f}' for x in res['gains'])}). Adoption rule "
          f"(+0.02 mean and better on both): **{'adopted' if res['adopt'] else 'not adopted'}**.", "",
          "**Reported once (winner vs default, same budget; Markov for reference):**", ""]
    rows = []
    for period, r in res["report"].items():
        for col, a in r["auc"].items():
            name = col if col == "markov" else f"{col.split(' | ')[0]} - {SCORE_NAMES[col.split(' | ')[1]]}"
            rows.append({"period": period, "method": name.replace("markov", "Markov chain"),
                         "all": fmt(a["all"]), "with Critical in window": fmt(a["with Critical in window"]),
                         "without Critical in window": fmt(a["without Critical in window"])})
        L.append(f"- {period}: {r['n']:,} device-days on {r['devices']:,} devices, {r['pos']:,} positive.")
    L += ["", EV._md(pd.DataFrame(rows), index=False), "",
          "The F4 rule (\"any Critical event in the window\") scores 0.5 inside each split by construction; its "
          "overall value is in the S2 table above.", "",
          "## B3b. Dominant-event check (StorDiag 507)", "",
          f"*S2 protocol (learn up to {LA.SPLITS['critical'][0][1]}, score {LA.SPLITS['critical'][1][0]} - "
          f"{LA.SPLITS['critical'][1][1]}; label: Critical event 1-3 days later). The disk-diagnostic event "
          f"`{DOM}` is the most frequent template (counts in `s1_log_templates.md`). LSTM = the B3a winner, same training budget. If the sequence "
          "models improve when it is removed or collapsed, the dominant event was hiding the order signal.*", ""]
    rows = []
    for how, r in res["dominant"].items():
        for col, a in r["auc"].items():
            rows.append({"dominant event": how, "events in sequences": f"{r['events']:,}",
                         "method": {"pca": "PCA (counts)", "markov": "Markov chain", **{
                             s: f"LSTM - {SCORE_NAMES[s]}" for s in SCORES}}[col],
                         "all": fmt(a["all"]), "with Critical in window": fmt(a["with Critical in window"]),
                         "without Critical in window": fmt(a["without Critical in window"])})
    L += [EV._md(pd.DataFrame(rows), index=False), ""]
    FRAGMENT.write_text("\n".join(L), encoding="utf-8")
    s2 = RESULTS / "s2_log_anomaly.md"
    text = s2.read_text(encoding="utf-8").split(MARKER)[0].rstrip()
    s2.write_text(text + "\n\n" + FRAGMENT.read_text(encoding="utf-8"), encoding="utf-8")


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B3] LSTM grid + dominant-event check")
    ev = LA.load_events()
    seq_ev = LA.collapse(ev)
    grid, best, default, gains, adopt = run_grid(seq_ev, ev, log)
    win = {p: int(best[p]) for p in GRID}
    rep = report_periods(seq_ev, ev, {"winner": win, "default": DEFAULT}, log)
    dom = dominant_check(ev, win, log)
    res = {"grid": grid.to_dict("records"), "best": best.to_dict(), "default": default.to_dict(), "gains": gains,
           "adopt": adopt, "report": rep, "dominant": dom}
    OUT_JSON.write_text(json.dumps(res, indent=2, default=float))
    write(res)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s2_log_anomaly.md (B3 sections) + {OUT_JSON.relative_to(C.ROOT)}")


if __name__ == "__main__":
    import sys
    if "--report-only" in sys.argv:   # rewrite the B3 sections from the saved grid (no refit)
        write(json.loads(OUT_JSON.read_text()))
    else:
        run()
