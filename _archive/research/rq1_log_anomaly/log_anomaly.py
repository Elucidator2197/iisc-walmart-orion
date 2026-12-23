"""S2 - RQ1: log sequence anomaly detection. Do unusual event-log sequences precede device trouble?

Unit: a device-day d. Input: the device's log events (S1 templates) in the 7 days up to d.
Anomaly scores (unsupervised; fitted on the selection period only, no labels used):
  * counts      - template-count vector (log1p) -> PCA reconstruction error (Xu et al., 2009), Isolation Forest,
                  Local Outlier Factor (novelty mode);
  * sequences   - first-order Markov chain over the event sequence (mean surprise = -log P(next | previous)), and a
                  DeepLog-style LSTM next-event model (Du et al., 2017): mean surprise and the share of events
                  outside its top-5 guesses;
  * baselines   - event volume in the window, and "any Critical event in the window".
Labels:
  (a) critical  - a Critical event (e.g. unexpected shutdown, Kernel-Power 41) in the next 1-3 days;
  (b) ticket    - a device-health ticket opened 3-9 days after d (the predictor's 3-day gap). Device-days with a
                  device-health ticket in the 14 days before d+3 are left out (known problems).
Split by date so every label window is observed: (a) selection d <= 31 Aug, test 1-10 Sep; (b) tickets are known
24 Aug - 13 Sep only, so selection d in 21-28 Aug, test 29 Aug - 4 Sep. Metrics on the test period: ROC-AUC and
PR-AUC with 95% bootstrap CIs (resampling devices), precision of the top 5% most anomalous device-days.
Run: python3 -m research.rq1_log_anomaly.log_anomaly
"""

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features.logs import EVENTS
from orion_ew.features.logs import log_hosts
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.log_anomaly")["RESULTS"]
SCORES = _paths("research.log_anomaly")["SCORES"]
UNSEEN = _cfg("research", "log_anomaly")["UNSEEN"]   # V4: one shared column / token
WIN, SEQ_CAP, CTX, TOPG = _cfg("research", "log_anomaly")["WIN"], _cfg("research", "log_anomaly")["SEQ_CAP"], _cfg("research", "log_anomaly")["CTX"], _cfg("research", "log_anomaly")["TOPG"]
N_BOOT = _cfg("research", "log_anomaly")["N_BOOT"]
SPLITS = _cfg("research", "log_anomaly")["SPLITS"]
# F4 thresholds: chosen on W35-W36 device-days whose label window closes by 6 Sep, reported on later test days.
THRESHOLD_DAYS = _cfg("research", "log_anomaly")["THRESHOLD_DAYS"]
LSTM_CFG = {"emb": 16, "hidden": 64, "layers": 1, "epochs": 3, "lr": 3e-3, "batch": 1024, "context": CTX,
            "history_cap": 5000, "top_g": TOPG}
EVENT_TYPES = {
    "Unexpected shutdown (Kernel-Power 41, Critical)":
        lambda e: (e["source"] == "Microsoft-Windows-Kernel-Power") & (e["event_id"] == "41"),
    "Blue screen / system crash (Orion 'System Crash' event detail)":
        lambda e: (e["source"] == "EventDetails") & (e["event_id"] == "System Crash"),
    "Disk errors (StorDiag 500-510, Error)":
        lambda e: (e["source"] == "Microsoft-Windows-StorDiag") & (e["level"] == "Error"),
}


def load_events():
    ev = pd.read_parquet(EVENTS)
    ev = ev.dropna(subset=["ts"]).sort_values(["host", "ts"]).reset_index(drop=True)
    ev["host"] = ev["host"].astype(str)
    ev = ev[ev["host"].isin(log_hosts())].reset_index(drop=True)
    ev["d"] = ev["day"].dt.normalize()
    if "n" not in ev:
        ev["n"] = 1
    return ev


def collapse(ev):
    """Drop consecutive repeats of the same template per device (StorDiag floods thousands of identical lines)."""
    same = (ev["host"] == ev["host"].shift()) & (ev["template_id"] == ev["template_id"].shift())
    return ev[~same].reset_index(drop=True)


def device_days(ev, start, end):
    """Every monitored device (also those with no events: no events is a normal state) x every day."""
    days = pd.date_range(start, end, freq="D")
    hosts = sorted((set(ev["host"].unique()) | set(pd.read_parquet(C.DEVICES, columns=["host"])["host"])) & log_hosts())
    return pd.MultiIndex.from_product([hosts, days], names=["host", "d"]).to_frame(index=False)


def count_matrix(ev, dd, vocab):
    """[device-days x templates] counts over the WIN days up to and including d."""
    daily = ev.groupby(["host", "d", "template_id"], observed=True)["n"].sum().reset_index()
    daily["j"] = daily["template_id"].astype(str).map(vocab).fillna(vocab.get(UNSEEN, np.nan))
    daily = daily.dropna(subset=["j"])
    out = np.zeros((len(dd), len(vocab)), dtype=np.float32)
    pos = {k: i for i, k in enumerate(zip(dd["host"], dd["d"]))}
    for lag in range(WIN):
        shifted = daily.assign(d=daily["d"] + pd.Timedelta(days=lag))
        idx = [pos.get(k, -1) for k in zip(shifted["host"], shifted["d"])]
        idx = np.array(idx)
        ok = idx >= 0
        np.add.at(out, (idx[ok], shifted["j"].to_numpy()[ok].astype(int)), shifted["n"].to_numpy()[ok])
    return out


# ------------------------------------------------------------------ sequence models
class Markov:
    def fit(self, seqs, k):
        m = np.ones((k + 1, k), dtype=np.float64)        # add-one smoothing; row k = start of sequence
        for s in seqs:
            prev = k
            for t in s:
                m[prev, t] += 1
                prev = t
        self.logp = np.log(m / m.sum(1, keepdims=True))
        self.k = k
        return self

    def surprise(self, s):
        prev = np.r_[self.k, s[:-1]]
        return -self.logp[prev, s]


class LSTMNext:
    """DeepLog-style next-template model: embedding -> LSTM -> softmax over templates."""

    def __init__(self, k, emb=LSTM_CFG["emb"], hidden=LSTM_CFG["hidden"], epochs=LSTM_CFG["epochs"],
                 seed=C.RANDOM_STATE):
        import torch
        torch.manual_seed(seed)
        self.k, self.epochs, self.torch = k, epochs, torch
        nn = torch.nn

        class Net(nn.Module):
            def __init__(s):
                super().__init__()
                s.e, s.l, s.o = nn.Embedding(k + 1, emb), nn.LSTM(emb, hidden, batch_first=True), nn.Linear(hidden, k)

            def forward(s, x):
                h, _ = s.l(s.e(x))
                return s.o(h[:, -1])
        self.net = Net()

    def _windows(self, s):
        pad = np.r_[np.full(CTX, self.k), s]
        idx = np.arange(len(s))[:, None] + np.arange(CTX)[None, :]
        return pad[idx], s

    def fit(self, seqs):
        torch = self.torch
        xs, ys = zip(*(self._windows(np.asarray(s)) for s in seqs if len(s)))
        x, y = torch.tensor(np.vstack(xs)), torch.tensor(np.concatenate(ys))
        opt = torch.optim.Adam(self.net.parameters(), lr=3e-3)
        loss_f = torch.nn.CrossEntropyLoss()
        g = torch.Generator().manual_seed(C.RANDOM_STATE)
        for _ in range(self.epochs):
            perm = torch.randperm(len(y), generator=g)
            for b in range(0, len(y), 1024):
                i = perm[b:b + 1024]
                opt.zero_grad()
                loss_f(self.net(x[i]), y[i]).backward()
                opt.step()
        return self

    def surprise(self, s):
        """(-log P(true next), true next outside the top-g) per event."""
        torch = self.torch
        x, y = self._windows(np.asarray(s))
        with torch.no_grad():
            lp = torch.log_softmax(self.net(torch.tensor(x)), 1).numpy()
        nll = -lp[np.arange(len(y)), y]
        rank = (lp > lp[np.arange(len(y)), y][:, None]).sum(1)
        return nll, (rank >= TOPG).astype(float)


def per_event_scores(seq_ev, fit_end, vocab, log):
    """Per-event surprise from Markov and LSTM fitted on sequences ending by fit_end; device histories are scored in
    full so each event sees its real predecessors."""
    k = len(vocab)
    seq_ev = seq_ev.assign(t=seq_ev["template_id"].astype(str).map(vocab).fillna(vocab[UNSEEN]).astype(int))
    hist = {h: g for h, g in seq_ev.groupby("host", sort=False)}
    train = [g.loc[g["d"] <= fit_end, "t"].to_numpy()[-5000:] for g in hist.values()]
    mk = Markov().fit(train, k)
    lstm = LSTMNext(k).fit([s for s in train if len(s) > 1])
    log(f"    sequence models fitted on {sum(map(len, train)):,} events ({k} templates)")
    parts = []
    for h, g in hist.items():
        s = g["t"].to_numpy()
        nll, miss = lstm.surprise(s)
        parts.append(pd.DataFrame({"host": h, "d": g["d"].to_numpy(), "markov": mk.surprise(s), "lstm_nll": nll,
                                   "lstm_miss": miss}))
    return pd.concat(parts, ignore_index=True)


def window_mean(per_ev, dd, cols):
    """Mean of per-event scores over the WIN days up to d (0 when the window is empty)."""
    daily = per_ev.groupby(["host", "d"])[cols].agg(["sum", "count"])
    out = pd.DataFrame(0.0, index=pd.MultiIndex.from_frame(dd[["host", "d"]]), columns=[f"{c}_{s}" for c in cols
                                                                                         for s in ("sum", "count")])
    for lag in range(WIN):
        sh = daily.copy()
        sh.index = sh.index.set_levels(sh.index.levels[1] + pd.Timedelta(days=lag), level=1)
        sh.columns = [f"{c}_{s}" for c, s in sh.columns]
        out = out.add(sh.reindex(out.index), fill_value=0).fillna(0)
    res = pd.DataFrame(index=out.index)
    for c in cols:
        res[c] = out[f"{c}_sum"] / out[f"{c}_count"].replace(0, np.nan)
    return res.fillna(0).reset_index(drop=True)


# ------------------------------------------------------------------ labels
def labels(ev, dd):
    crit = ev[ev["level"] == "Critical"].groupby("host")["d"].apply(lambda s: np.sort(s.unique()))
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"]).dropna(subset=["host"])
    hw = inc[inc["is_hardware"]].assign(d=lambda x: x["opened_at"].dt.normalize()).groupby("host")["d"] \
        .apply(lambda s: np.sort(s.unique()))
    (a0, a1), (b0, b1) = SPLITS["critical"][2], SPLITS["ticket"][2]

    def any_in(arr, lo, hi):
        if arr is None or not len(arr):
            return False
        lo, hi = np.datetime64(lo, "ns"), np.datetime64(hi, "ns")
        arr = np.asarray(arr).astype("datetime64[ns]")
        i = np.searchsorted(arr, lo)
        return i < len(arr) and arr[i] <= hi

    y_crit, y_tick, known = [], [], []
    for h, d in zip(dd["host"], dd["d"]):
        c, t = crit.get(h), hw.get(h)
        y_crit.append(any_in(c, d + pd.Timedelta(days=a0), d + pd.Timedelta(days=a1)))
        y_tick.append(any_in(t, d + pd.Timedelta(days=b0), d + pd.Timedelta(days=b1)))
        known.append(any_in(t, d + pd.Timedelta(days=b0 - 14), d + pd.Timedelta(days=b0 - 1)))
    return np.array(y_crit, int), np.array(y_tick, int), np.array(known)


# ------------------------------------------------------------------ evaluation
def boot_ci(y, s, groups, f, n_boot=N_BOOT):
    rng = np.random.default_rng(C.RANDOM_STATE)
    u = np.unique(groups)
    idx = {g: np.flatnonzero(groups == g) for g in u}
    vals = []
    for _ in range(n_boot):
        pick = np.concatenate([idx[g] for g in rng.choice(u, len(u))])
        if 0 < y[pick].sum() < len(pick):
            vals.append(f(y[pick], s[pick]))
    return np.percentile(vals, [2.5, 97.5])


def top_precision(y, s, share=0.05):
    n = max(1, int(round(share * len(s))))
    return float(y[np.argsort(-s, kind="stable")[:n]].mean())


def evaluate(frame, label, methods, names=None):
    from joblib import Parallel, delayed
    names = names or METHOD_NAMES
    y, g = frame[label].to_numpy(), frame["host"].to_numpy()

    def one(m):
        s = frame[m].to_numpy()
        lo, hi = boot_ci(y, s, g, roc_auc_score)
        plo, phi = boot_ci(y, s, g, average_precision_score)
        return {"method": names[m], "ROC-AUC": roc_auc_score(y, s), "roc_lo": lo, "roc_hi": hi,
                "PR-AUC": average_precision_score(y, s), "pr_lo": plo, "pr_hi": phi,
                "precision top 5%": top_precision(y, s), "base rate": y.mean()}
    return pd.DataFrame(Parallel(n_jobs=6)(delayed(one)(m) for m in methods))


METHOD_NAMES = _cfg("research", "log_anomaly")["METHOD_NAMES"]


def score_split(ev, seq_ev, vocab, crit_templates, fit, test, log):
    dd = device_days(ev, fit[0], test[1])
    x = np.log1p(count_matrix(ev, dd, vocab))
    is_fit = (dd["d"] < pd.Timestamp(test[0])).to_numpy()
    sc = StandardScaler().fit(x[is_fit])
    z = sc.transform(x)
    pca = PCA(n_components=min(10, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit])
    dd["pca"] = ((z - pca.inverse_transform(pca.transform(z))) ** 2).sum(1)
    dd["iforest"] = -IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(z[is_fit]).score_samples(z)
    fit_rows = np.flatnonzero(is_fit)
    sub = np.random.default_rng(C.RANDOM_STATE).choice(fit_rows, min(20000, len(fit_rows)), replace=False)
    dd["lof"] = -LocalOutlierFactor(n_neighbors=35, novelty=True).fit(z[sub]).score_samples(z)
    per_ev = per_event_scores(seq_ev, pd.Timestamp(test[0]) - pd.Timedelta(days=1), vocab, log)
    dd[["markov", "lstm_nll", "lstm_miss"]] = window_mean(per_ev, dd, ["markov", "lstm_nll", "lstm_miss"]).to_numpy()
    crit_cols = [j for t, j in vocab.items() if t in crit_templates]
    raw = np.expm1(x)
    dd["volume"] = raw.sum(1)
    dd["any_critical"] = (raw[:, crit_cols].sum(1) > 0).astype(float) if crit_cols else 0.0
    dd["test"] = (dd["d"] >= pd.Timestamp(test[0])).to_numpy()
    return dd


def fit_vocab(ev, fit_end):
    """V4: template vocabulary and Critical-template list from events on or before fit_end only; templates first seen
    later share one UNSEEN column / token, so nothing about the test days shapes the features."""
    past = ev[ev["d"] <= pd.Timestamp(fit_end)]
    names = sorted(past["template_id"].astype(str).unique())
    vocab = {t: i for i, t in enumerate(names)}
    vocab[UNSEEN] = len(vocab)
    crit = set(past.loc[past["level"] == "Critical", "template_id"].astype(str).unique())
    return vocab, crit


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[S2] log sequence anomaly detection (RQ1)")
    ev = load_events()
    seq_ev = collapse(ev)
    log(f"  {len(ev):,} events -> {len(seq_ev):,} after collapsing repeats; "
        f"{ev['template_id'].nunique()} templates in all; {ev['host'].nunique():,} devices")
    results, frames = {}, []
    for label, (fit, test, _) in SPLITS.items():
        vocab, crit_templates = fit_vocab(ev, pd.Timestamp(test[0]) - pd.Timedelta(days=1))
        log(f"  label '{label}': fit {fit[0]}..{fit[1]}, test {test[0]}..{test[1]}; vocabulary from fit days: "
            f"{len(vocab) - 1} templates + 1 unseen bucket, {len(crit_templates)} Critical templates")
        dd = score_split(ev, seq_ev, vocab, crit_templates, fit, test, log)
        dd = dd[dd["d"] <= pd.Timestamp(test[1])].reset_index(drop=True)
        dd["y_critical"], dd["y_ticket"], dd["known"] = labels(ev, dd)
        keep = dd["test"] & ~dd["known"] if label == "ticket" else dd["test"]
        te = dd[keep]
        results[label] = (evaluate(te, f"y_{label}", METHOD_NAMES), te)
        frames.append(dd.assign(split=label))
        r = results[label][0]
        log("    " + " | ".join(f"{m.split(' (')[0]} {a:.3f}" for m, a in zip(r["method"], r["ROC-AUC"])))
    scores = pd.concat(frames, ignore_index=True)
    scores.to_parquet(SCORES, index=False)
    _, crit_templates = fit_vocab(ev, pd.Timestamp(SPLITS["critical"][1][0]) - pd.Timedelta(days=1))
    write_md(results, ev, f4_extras(scores, ev, seq_ev, crit_templates, log))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s2_log_anomaly.md")
    return results


def report_only(log=print):
    """Rebuild the report (incl. F4 sections) from the saved scores of the last full run; no model is refitted."""
    log("[S2] report from saved scores (artifacts/log_anomaly_scores.parquet)")
    ev = load_events()
    _, crit_templates = fit_vocab(ev, pd.Timestamp(SPLITS["critical"][1][0]) - pd.Timedelta(days=1))
    scores = pd.read_parquet(SCORES)
    results = {}
    for label in SPLITS:
        dd = scores[scores["split"] == label]
        te = dd[dd["test"] & ~dd["known"]] if label == "ticket" else dd[dd["test"]]
        results[label] = (evaluate(te.reset_index(drop=True), f"y_{label}", METHOD_NAMES), te)
        log(f"  {label}: main table done")
    write_md(results, ev, f4_extras(scores, ev, collapse(ev), crit_templates, log))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s2_log_anomaly.md")


# ------------------------------------------------------------------ F4 extras
def _days_by_host(ev_sub):
    return ev_sub.groupby("host")["d"].apply(lambda s: np.sort(s.unique()).astype("datetime64[ns]"))


def _any_between(days_by_host, hosts, d, lo, hi):
    out = np.zeros(len(hosts), bool)
    for i, (h, day) in enumerate(zip(hosts, d)):
        arr = days_by_host.get(h)
        if arr is None:
            continue
        a, b = np.datetime64(day + pd.Timedelta(days=lo), "ns"), np.datetime64(day + pd.Timedelta(days=hi), "ns")
        j = np.searchsorted(arr, a)
        out[i] = j < len(arr) and arr[j] <= b
    return out


def prf(y, pred):
    tp = int((y & pred).sum())
    p = tp / max(1, int(pred.sum()))
    r = tp / max(1, int(y.sum()))
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def best_threshold(y, s):
    """Threshold maximising F1 over the score's percentiles (50-99.9)."""
    cands = np.unique(np.percentile(s, np.r_[np.arange(50, 99, 1.0), np.arange(99, 99.95, 0.1)]))
    f1 = [prf(y, s >= t)[2] for t in cands]
    return float(cands[int(np.argmax(f1))])


def boot_prf(y, pred, groups, n_boot=N_BOOT):
    rng = np.random.default_rng(C.RANDOM_STATE)
    u = np.unique(groups)
    idx = {g: np.flatnonzero(groups == g) for g in u}
    vals = []
    for _ in range(n_boot):
        pick = np.concatenate([idx[g] for g in rng.choice(u, len(u))])
        vals.append(prf(y[pick], pred[pick]))
    return np.percentile(np.array(vals), [2.5, 97.5], axis=0)


def thresholded(scores, label):
    from joblib import Parallel, delayed
    (s0, s1), (t0, t1) = THRESHOLD_DAYS[label]
    dd = scores[scores["split"] == label]
    if label == "ticket":
        dd = dd[~dd["known"]]
    sel = dd[(dd["d"] >= s0) & (dd["d"] <= s1)]
    rep = dd[(dd["d"] >= t0) & (dd["d"] <= t1)]
    ys, yr, g = sel[f"y_{label}"].to_numpy(bool), rep[f"y_{label}"].to_numpy(bool), rep["host"].to_numpy()

    def one(m):
        thr = 0.5 if m == "any_critical" else best_threshold(ys, sel[m].to_numpy())
        pred = rep[m].to_numpy() >= thr
        (p, r, f), ci = prf(yr, pred), boot_prf(yr, pred, g)
        return {"method": METHOD_NAMES[m], "threshold": thr, "flagged share": pred.mean(),
                "precision": f"{p:.3f} ({ci[0][0]:.3f}-{ci[1][0]:.3f})",
                "recall": f"{r:.3f} ({ci[0][1]:.3f}-{ci[1][1]:.3f})",
                "F1": f"{f:.3f} ({ci[0][2]:.3f}-{ci[1][2]:.3f})", "_f1": f}
    out = pd.DataFrame(Parallel(n_jobs=6)(delayed(one)(m) for m in METHOD_NAMES))
    meta = {"select": (s0, s1, len(sel), int(ys.sum())), "report": (t0, t1, len(rep), int(yr.sum()))}
    return out, meta


def f4_extras(scores, ev, seq_ev, crit_templates, log):
    out = {}
    crit = scores[(scores["split"] == "critical") & scores["test"]].reset_index(drop=True)
    for name, mask in (("with", crit["any_critical"] > 0), ("without", crit["any_critical"] == 0)):
        part = crit[mask].reset_index(drop=True)
        out[f"group_{name}"] = (evaluate(part, "y_critical", METHOD_NAMES), part)
        log(f"  F4 group {name} Critical in window: {len(part):,} device-days, {int(part['y_critical'].sum()):,} positive")
    for label in SPLITS:
        out[f"thr_{label}"] = thresholded(scores, label)
        log(f"  F4 thresholds ({label}) done")
    ev = ev.assign(event_id=ev["event_id"].astype(str), source=ev["source"].astype(str), level=ev["level"].astype(str))
    hosts, d = crit["host"].to_numpy(), crit["d"]
    types = {}
    for name, f in EVENT_TYPES.items():
        sub = ev[f(ev)]
        by_host = _days_by_host(sub)
        frame = crit[list(METHOD_NAMES) + ["host"]].copy()
        frame["y"] = _any_between(by_host, hosts, d, 1, 3).astype(int)
        frame["same_type_in_window"] = _any_between(by_host, hosts, d, -(WIN - 1), 0).astype(float)
        names = {**METHOD_NAMES, "same_type_in_window": "Baseline: same event type in window"}
        types[name] = (evaluate(frame, "y", list(names), names), int(frame["y"].sum()), int(sub["host"].nunique()),
                       int(sub["n"].sum()))
        log(f"  F4 event type done: {name} ({int(frame['y'].sum()):,} positive device-days)")
    out["types"] = types
    fit_ends = {lab: pd.Timestamp(test[0]) - pd.Timedelta(days=1) for lab, (_, test, _) in SPLITS.items()}
    train = {}
    for lab, end in fit_ends.items():
        s = seq_ev[seq_ev["d"] <= end]
        n = s.groupby("host").size().clip(upper=LSTM_CFG["history_cap"])
        train[lab] = (int(n.sum()), int((n > 1).sum()), s["d"].min(), end)
    out["lstm_train"] = train
    out["crit_templates"] = sorted(crit_templates)
    return out


def _fmt(r):
    return pd.DataFrame({"method": r["method"],
                         "ROC-AUC": [f"{a:.3f} ({b:.3f}-{c:.3f})" for a, b, c in zip(r["ROC-AUC"], r["roc_lo"],
                                                                                     r["roc_hi"])],
                         "PR-AUC": [f"{a:.3f} ({b:.3f}-{c:.3f})" for a, b, c in zip(r["PR-AUC"], r["pr_lo"],
                                                                                    r["pr_hi"])],
                         "precision top 5%": r["precision top 5%"].round(3)})


def write_md(results, ev, extras=None):
    inc_hosts = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    hosts = set(ev["host"])
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    ctrl_logs = len(hosts & (set(dev.loc[dev["pool"] == "control_pull", "host"]) - inc_hosts))
    note = (["**Interim data:** event logs exist only for devices that filed a ticket, so the ticket label compares "
             "device-health ticket devices with other-ticket devices (the M3 contrast), not with the healthy fleet.", ""]
            if not ctrl_logs else
            [f"Population: every monitored device (devices with no events count as quiet); {ctrl_logs:,} clean "
             "controls have at least one event. Ticket label: device-health ticket vs no device-health ticket "
             "(tickets are known 24 Aug - 13 Sep only).", ""])
    lines = ["# S2 - RQ1: log sequence anomaly detection", "",
             f"*{len(hosts):,} devices with event logs ({len(hosts & inc_hosts):,} of them filed a ticket at some "
             f"point), {ev['d'].min():%d %b} - {ev['d'].max():%d %b %Y}. Unit = device-day; input = the device's "
             f"Critical / Error / Warning events and event-detail events (S1 templates) in the {WIN} days up to that "
             "day. All anomaly models are unsupervised and fitted on the selection period only. 95% CIs: bootstrap "
             "over devices.*", "", *note]
    for label, (r, te) in results.items():
        fit, test, (lo, hi) = SPLITS[label]
        what = ("a Critical event" if label == "critical" else "a device-health ticket")
        show = pd.DataFrame({"method": r["method"],
                             "ROC-AUC": [f"{a:.3f} ({b:.3f}-{c:.3f})" for a, b, c in zip(r["ROC-AUC"], r["roc_lo"],
                                                                                         r["roc_hi"])],
                             "PR-AUC": [f"{a:.3f} ({b:.3f}-{c:.3f})" for a, b, c in zip(r["PR-AUC"], r["pr_lo"],
                                                                                        r["pr_hi"])],
                             "precision top 5%": r["precision top 5%"].round(3)})
        lines += [f"## Label: {what} {lo}-{hi} days later", "",
                  f"Test {test[0]} - {test[1]}: {len(te):,} device-days on {te['host'].nunique():,} devices, "
                  f"{int(te[f'y_{label}'].sum()):,} positive (base rate {te[f'y_{label}'].mean():.3f}).", "",
                  EV._md(show, index=False), ""]
    if extras:
        lines += f4_lines(extras)
    b3 = RESULTS / "s2_b3_sections.md"   # written by log_lstm_grid; kept when this report is rewritten
    if b3.exists():
        lines += ["", b3.read_text(encoding="utf-8")]
    (RESULTS / "s2_log_anomaly.md").write_text("\n".join(lines), encoding="utf-8")


def f4_lines(x):
    tmpl = pd.read_parquet(C.ARTIFACTS / "log_templates.parquet") if (C.ARTIFACTS / "log_templates.parquet").exists() \
        else None
    crit_names = x["crit_templates"]
    if tmpl is not None and "template_id" in tmpl:
        lab = tmpl.assign(template_id=tmpl["template_id"].astype(str)).set_index("template_id")
        col = next((c for c in ("template", "name", "text") if c in lab), None)
        if col:
            crit_names = [f"{t}: {str(lab[col].get(t, ''))[:80]}" for t in crit_names]
    L = ["## How the one-line rule is defined", "",
         "**Rule (\"Baseline: any Critical event in window\"):** for device *h* and day *d*, score = 1 if *h* logged at "
         f"least one event of a **Critical-level template** in the {WIN} days *d-{WIN - 1} .. d* (inclusive), else 0. "
         "A Critical-level template is any S1 template that occurs with level = Critical in the data:",
         "", *[f"- `{t}`" for t in crit_names], "",
         "Kernel-Power 41 (unexpected shutdown) is about 98% of all Critical events, so the rule is close to "
         "\"the device had an unexpected shutdown in the last 7 days\". The **Critical label** is: at least one "
         "event with level = Critical on days *d+1 .. d+3*. The rule is a binary score, so its ROC-AUC is the mean "
         "of its true-positive and true-negative rates. Its value on the full test period is in the table above.", ""]
    L += ["## F4a. Critical label, split by whether the window already holds a Critical event", "",
          "The rule is constant inside each group (always 1 / always 0), so it scores 0.5 there by construction. "
          "What matters is whether any anomaly score ranks devices **within** a group.", ""]
    for name, title in (("with", "Devices WITH a Critical event in the 7-day window"),
                        ("without", "Devices WITHOUT a Critical event in the 7-day window")):
        r, part = x[f"group_{name}"]
        best = r[~r["method"].str.startswith("Baseline")].sort_values("ROC-AUC").iloc[-1]
        L += [f"### {title}", "",
              f"{len(part):,} device-days on {part['host'].nunique():,} devices, {int(part['y_critical'].sum()):,} "
              f"positive (base rate {part['y_critical'].mean():.3f}). Best anomaly score: {best['method']} "
              f"{best['ROC-AUC']:.3f} ({best['roc_lo']:.3f}-{best['roc_hi']:.3f}).", "",
              EV._md(_fmt(r), index=False), ""]
    L += ["## F4b. Window-level precision, recall and F1 at a fixed threshold", "",
          "One threshold per method, chosen to maximise F1 on selection device-days only (W35-W36 days whose label "
          "window closes by 6 Sep; W37 never used to choose). The rule needs no threshold (score >= 0.5). "
          "Reported on later days that were not used to choose. CIs: bootstrap over devices (1,000).", ""]
    for label in SPLITS:
        t, m = x[f"thr_{label}"]
        (s0, s1, ns, ps), (r0, r1, nr, pr) = m["select"], m["report"]
        what = "Critical event 1-3 days later" if label == "critical" else "device-health ticket 3-9 days later"
        L += [f"### {what}", "",
              f"Threshold chosen on {s0} - {s1} ({ns:,} device-days, {ps:,} positive); reported on {r0} - {r1} "
              f"({nr:,} device-days, {pr:,} positive, base rate {pr / max(1, nr):.3f}).", "",
              EV._md(t.drop(columns="_f1").assign(threshold=t["threshold"].round(4),
                                                  **{"flagged share": t["flagged share"].round(4)}), index=False), ""]
    L += ["## F4c. Results per event type (label: that event type 1-3 days later; test 1-10 Sep)", "",
          "Event types come from the Orion feed. The curated feed has no BugCheck events, so \"blue screen\" uses "
          "Orion's own 'System Crash' event detail. An extra baseline flags devices that had the same event type in "
          "the window.", ""]
    for name, (r, npos, nhosts, nev) in x["types"].items():
        L += [f"### {name}", "", f"{nev:,} events on {nhosts:,} devices in the logs; {npos:,} positive test "
                                f"device-days.", "", EV._md(_fmt(r), index=False), ""]
    tr = x["lstm_train"]
    L += ["## F4d. LSTM setup (DeepLog-style next-event model)", "",
          f"- **Architecture:** template embedding ({LSTM_CFG['emb']} dims, vocabulary = templates seen on the fit days + 1 "
          "shared token for templates first seen later + 1 padding "
          f"token) -> 1-layer LSTM ({LSTM_CFG['hidden']} hidden units) -> linear layer -> softmax over templates. "
          f"Input = the previous {LSTM_CFG['context']} events of the device (left-padded).",
          f"- **Training:** cross-entropy on the next template, Adam (lr {LSTM_CFG['lr']}), batch {LSTM_CFG['batch']}, "
          f"{LSTM_CFG['epochs']} epochs, seed {C.RANDOM_STATE}, CPU.",
          f"- **Scores:** per event, -log P(true next template) (\"next-event surprise\") and whether the true next "
          f"template is outside the model's top {LSTM_CFG['top_g']} guesses; averaged over the device's events in "
          f"the {WIN}-day window (0 if no events).",
          f"- **Training data:** every device in the S0 log set (VMs excluded) with more than one event; consecutive "
          f"repeats of the same template collapsed; per device the last {LSTM_CFG['history_cap']:,} events dated on "
          "or before the fit end. "
          + "; ".join(f"{lab} label: {n:,} events on {dv:,} devices, {start:%d %b} - {end:%d %b}"
                      for lab, (n, dv, start, end) in tr.items()) + ".",
          "- **Grid:** the settings above are fixed DeepLog-style defaults (Du et al., 2017). No labels are used in "
          "training; the model is fitted once per label on the fit period and scored on the test period. A grid "
          "(embedding, hidden size, context, epochs) chosen on W35 <-> W36 is in section B3a below.",
          "- **Markov chain** (for comparison): first-order transition matrix over the same sequences, add-one "
          "smoothing, same training data.", ""]
    return L


if __name__ == "__main__":
    import sys
    report_only() if "--report-only" in sys.argv else run()
