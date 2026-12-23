"""B1 - Unsupervised metric anomaly baselines (RQ2's anomaly layer): why the project moved to supervised learning.

Detectors (no labels used to fit; trained on clean controls of the selection weeks only):
  1. Isolation Forest on the 135 telemetry features (median-imputed, standardised);
  2. PCA reconstruction error on the same features (components for 90% variance);
  3. "Unusual readings": number of symptoms beyond the healthy fleet's 80th percentile (the dashboard's notion);
  4. CUSUM change detector, per device: each metric's daily series in the window is standardised by the device's
     own first 7 days; a one-sided CUSUM (k = 0.5, h = 4) runs on the rest in the "worse" direction. Score = number
     of metrics that alarm + 1 / (1 + days since the latest alarm).
Two labels: (a) device-health ticket (the training-set rows: device health vs everyone, D11) and (b) a Critical
event 1-3 days after a device-day (S2 label, S0 log devices). Selection: W35 -> W36 and W36 -> W35 (detectors fitted
on the other week's clean controls); W37 and W38-W41 reported once. Reference = the supervised production model on
the same rows (out-of-fold for W35 / W36, locked W37 export, frozen 13 Sep model on W38-W41). One threshold per
detector, chosen on the selection weeks (max F1), gives false alarms per 1,000 devices per day.
Run: python3 -m research.rq2_fusion.metric_anomaly
"""

import json

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.metric_anomaly")["RESULTS"]
DAYDAYS = _paths("research.metric_anomaly")["DAYDAYS"]
SPAN = C.LOOKBACK - C.GAP
BASE_DAYS, K_CUSUM, H_CUSUM = _cfg("research", "metric_anomaly")["BASE_DAYS"], _cfg("research", "metric_anomaly")["K_CUSUM"], _cfg("research", "metric_anomaly")["H_CUSUM"]
DETECTORS = _cfg("research", "metric_anomaly")["DETECTORS"]
N_BOOT = _cfg("research", "metric_anomaly")["N_BOOT"]
CRIT_SELECT, CRIT_REPORT = _cfg("research", "metric_anomaly")["CRIT_SELECT"], _cfg("research", "metric_anomaly")["CRIT_REPORT"]


class Detectors:
    def fit(self, X):
        self.imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(X)
        Z = self.imp.transform(X)
        self.sc = StandardScaler().fit(Z)
        Z = np.clip(self.sc.transform(Z), -10, 10)
        self.ifo = IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(Z)
        self.pca = PCA(n_components=0.9, random_state=C.RANDOM_STATE).fit(Z)
        self.q = F.feature_quantiles(pd.DataFrame(X, columns=C.FEATURE_COLS))
        return self

    def score(self, X):
        Z = np.clip(self.sc.transform(self.imp.transform(X)), -10, 10)
        sym = G.symptoms_frame(pd.DataFrame(X, columns=C.FEATURE_COLS), self.q, pct=80)
        return {"iforest": -self.ifo.score_samples(Z),
                "pca": ((Z - self.pca.inverse_transform(self.pca.transform(Z))) ** 2).sum(1),
                "symptoms": sym.sum(1).to_numpy(float)}


def cusum_scores(store, hosts, end_days):
    out = np.zeros(len(hosts))
    for i, (h, e) in enumerate(zip(hosts, end_days)):
        if h not in store.index:
            continue
        d, v = store.window(h, e, SPAN)
        if len(d) < BASE_DAYS + 3:
            continue
        v = v * store.sign
        base, rest = v[:BASE_DAYS], v[BASE_DAYS:]
        with np.errstate(all="ignore"):
            mu, sd = np.nanmean(base, 0), np.nanstd(base, 0)
        sd = np.where(np.isfinite(sd), np.maximum(sd, 0.1 * np.abs(np.nan_to_num(mu)) + 1e-3), 1.0)
        z = np.nan_to_num((rest - np.nan_to_num(mu)) / sd)
        s = np.zeros(z.shape[1])
        alarm_any, last = np.zeros(z.shape[1], bool), -1
        for t in range(len(z)):
            s = np.maximum(0, s + z[t] - K_CUSUM)
            hit = s > H_CUSUM
            if hit.any():
                last = t
            alarm_any |= hit
        out[i] = alarm_any.sum() + (1.0 / (1 + (len(z) - 1 - last)) if last >= 0 else 0.0)
    return out


def score_rows(det, store, rows, X):
    s = det.score(X)
    s["cusum"] = cusum_scores(store, rows["host"].tolist(), [F.to_day(r) - C.GAP for r in rows["ref_date"]])
    return pd.DataFrame(s)


# ------------------------------------------------------------------ metrics
def prf(y, pred):
    tp = int((y & pred).sum())
    p, r = tp / max(1, int(pred.sum())), tp / max(1, int(y.sum()))
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def f1_threshold(y, s):
    cands = np.unique(np.percentile(s, np.r_[np.arange(50, 99, 1.0), np.arange(99, 99.95, 0.1)]))
    return float(cands[int(np.argmax([prf(y, s >= t)[2] for t in cands]))])


OPS = _cfg("research", "metric_anomaly")["OPS"]


def thresholds(y, sc):
    """Per score: the max-F1 threshold and the threshold that flags 5% of rows (both from the selection weeks)."""
    out = {}
    for c in sc.columns:
        s = sc[c].fillna(sc[c].median()).to_numpy()
        out[c] = {"f1": f1_threshold(y, s), "top5": float(np.percentile(s, 95)),
                  "share_f1": float((s >= f1_threshold(y, s)).mean())}
    return out


def evaluate(y, scores, thr, n_boot=N_BOOT, share_matched=()):
    """share_matched: scores whose selection-week threshold is on another scale (a different model); for them the
    threshold flags the same share of rows as on the selection weeks."""
    rows = []
    yb = y.astype(bool)
    for col in scores:
        s = scores[col].to_numpy(float)
        a = EV.auc_with_ci(y, s, n_boot)
        ap = EV.pr_auc_with_ci(y, s, n_boot)
        r = {"method": DETECTORS.get(col, col), "ROC-AUC": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
             "PR-AUC": f"{ap['value']:.3f} ({ap['ci_low']:.3f}-{ap['ci_high']:.3f})", "_auc": a["value"]}
        for label, key in OPS.items():
            if col not in thr:
                continue
            t = thr[col][key]
            if col in share_matched:
                t = np.percentile(s, 100 * (1 - (thr[col]["share_f1"] if key == "f1" else 0.05)))
            pred = s >= t
            p, rec, _ = prf(yb, pred)
            k, n = int(pred[~yb].sum()), int((~yb).sum())
            lo, hi = EV.wilson_ci(k, n)
            r[f"{label}: flagged / precision / recall"] = f"{pred.mean():.0%} / {p:.3f} / {rec:.3f}"
            r[f"{label}: false alarms per 1,000 devices per day"] = f"{k / n * 1000:.0f} ({lo * 1000:.0f}-{hi * 1000:.0f})"
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ label (a): device-health ticket
def ticket_part(store, log):
    tr = pd.read_parquet(C.TRAINING_SET)
    tr = tr[tr["source"] != "feedback"].reset_index(drop=True)
    tr["key"] = [A.key(h) for h in tr["host"]]
    oof = pd.read_parquet(C.EVAL / "oof_predictions.parquet")
    w37 = pd.read_parquet(C.EVAL / "w37_predictions.parquet")
    sup = pd.concat([oof, w37], ignore_index=True)[["device_key", "week", "score"]] \
        .rename(columns={"device_key": "key", "score": "supervised"})
    tr = tr.merge(sup, on=["key", "week"], how="left")
    clean = tr["label_any"] == 0
    X = tr[C.FEATURE_COLS].to_numpy(float)
    folds = {"W35 -> W36": (["2026-W35"], "2026-W36"), "W36 -> W35": (["2026-W36"], "2026-W35"),
             "W35+W36 -> W37": (["2026-W35", "2026-W36"], "2026-W37")}
    parts = {}
    for name, (fit_w, test_w) in folds.items():
        fm = (tr["week"].isin(fit_w) & clean).to_numpy()
        te = (tr["week"] == test_w).to_numpy()
        det = Detectors().fit(X[fm])
        sc = score_rows(det, store, tr[te], X[te]).assign(supervised=tr.loc[te, "supervised"].to_numpy())
        parts[name] = (tr.loc[te, "label_hw"].to_numpy(), sc)
        log(f"  ticket {name}: {te.sum():,} rows, {int(tr.loc[te, 'label_hw'].sum())} device-health")
    # W38-W41: detectors fitted on every labelled week's clean controls; reference = frozen model (clean test)
    from orion_ew.evaluation import frozen_eval as FE
    co, *_ = FE.cohort(store, lambda *a: None)
    m5 = pd.read_parquet(C.EVAL / "m5_new_weeks_predictions.parquet")
    assert len(m5) == len(co) and (m5["y"].to_numpy() == co["y"].to_numpy()).all(), "M5 rows do not match the cohort"
    det = Detectors().fit(X[clean.to_numpy()])
    Xc = co[C.FEATURE_COLS].to_numpy(float)
    sc = score_rows(det, store, co, Xc).assign(supervised=m5["Frozen model (13 Sep, before S0)"].to_numpy())
    parts["W38-W41 (frozen model as reference)"] = (co["y"].to_numpy(), sc)
    log(f"  ticket W38-W41: {len(co):,} rows")
    sel_y = np.r_[parts["W35 -> W36"][0], parts["W36 -> W35"][0]]
    sel = pd.concat([parts["W35 -> W36"][1], parts["W36 -> W35"][1]], ignore_index=True)
    thr = thresholds(sel_y, sel)
    out = {}
    for name, (y, sc) in parts.items():
        sc = sc.fillna(sc.median())
        out[name] = (evaluate(y, sc, thr, share_matched=("supervised",) if name.startswith("W38") else ()),
                     int(y.sum()), len(y))
    return out, thr


# ------------------------------------------------------------------ label (b): Critical event, device-days
def crit_part(store, log, reuse=False):
    if reuse and DAYDAYS.exists():
        allf = pd.read_parquet(DAYDAYS)
        log(f"  critical: reusing {len(allf):,} saved device-days")
        return crit_eval(allf)
    from research.rq1_log_anomaly.log_anomaly import load_events
    from research.rq1_log_anomaly.log_anomaly import _any_between
    from research.rq1_log_anomaly.log_anomaly import _days_by_host
    from orion_ew.features.logs import log_hosts
    ev = load_events()
    crit = _days_by_host(ev[ev["level"] == "Critical"])
    hosts = sorted(log_hosts() & set(store.index))
    tr = pd.read_parquet(C.TRAINING_SET, columns=["host", "label_any", "week"] + C.FEATURE_COLS)
    clean_fit = tr[(tr["label_any"] == 0) & tr["week"].isin(["2026-W35", "2026-W36"])]
    det = Detectors().fit(clean_fit[C.FEATURE_COLS].to_numpy(float))
    frames = []
    for period, (d0, d1) in {"select": CRIT_SELECT, **CRIT_REPORT}.items():
        days = pd.date_range(d0, d1, freq="D")
        dd = pd.MultiIndex.from_product([hosts, days], names=["host", "d"]).to_frame(index=False)
        ends = [F.to_day(d) for d in dd["d"]]
        X, cov = F.feature_matrix(store, dd["host"].tolist(), ends, SPAN)
        ok = cov >= C.MIN_COVERAGE
        dd, X = dd[ok].reset_index(drop=True), X[ok]
        sc = det.score(X)
        sc["cusum"] = cusum_scores(store, dd["host"].tolist(), [F.to_day(d) for d in dd["d"]])
        dd = pd.concat([dd, pd.DataFrame(sc)], axis=1)
        h, d = dd["host"].to_numpy(), dd["d"]
        dd["y"] = _any_between(crit, h, d, 1, 3).astype(int)
        dd["period"] = period
        frames.append(dd)
        log(f"  critical {period}: {len(dd):,} device-days, {int(dd['y'].sum()):,} positive")
    allf = pd.concat(frames, ignore_index=True)
    allf.to_parquet(DAYDAYS, index=False)
    return crit_eval(allf)


def crit_eval(allf):
    sel = allf[allf["period"] == "select"]
    thr = thresholds(sel["y"].to_numpy(bool), sel[list(DETECTORS)])
    out = {}
    for period in CRIT_REPORT:
        p = allf[allf["period"] == period]
        out[period] = (evaluate(p["y"].to_numpy(), p[list(DETECTORS)], thr, n_boot=300), int(p["y"].sum()), len(p))
    return out, thr


def write(tick, tthr, crit, cthr):
    L = ["# B1 - Unsupervised metric anomaly baselines (RQ2, anomaly layer)", "",
         "*Why this report exists: the proposal planned RQ2 as fusing **anomaly** scores from logs and metrics on "
         "public benchmarks with labelled anomaly windows. Production data has ticket labels instead, so the "
         "project uses supervised fusion (S3 / F5). These unsupervised detectors are the baselines that show how far "
         "anomaly detection alone gets. Detectors are fitted on clean controls of the selection weeks only (no "
         "labels). Two thresholds per detector are chosen on the selection weeks and then applied unchanged: the "
         "max-F1 threshold and the threshold that flags the top 5% of rows. Each row is one device on one day, so "
         "the false-alarm rate is per 1,000 devices per day. 95% CIs: bootstrap (ROC / PR-AUC), Wilson (false "
         "alarm rate). The supervised model on W38-W41 is a different model (frozen 13 Sep) on a different score "
         "scale, so its thresholds flag the same share of rows as on the selection weeks.*", "",
         f"Detectors: {'; '.join(DETECTORS.values())}. CUSUM: k = {K_CUSUM}, h = {H_CUSUM}, baseline = the device's "
         f"first {BASE_DAYS} days of the {C.WINDOW_DAYS}-day window.", "",
         "## Label (a): device-health ticket (window ends 3 days before the ticket)", "",
         "Reference row = the supervised production model on the same rows (cross-week out-of-fold for W35 / W36, the "
         "locked export for W37, the frozen 13 Sep model for W38-W41).", ""]
    for name, (t, pos, n) in tick.items():
        L += [f"### {name}", "", f"{n:,} devices, {pos:,} device-health.", "",
              EV._md(t.drop(columns="_auc").replace({"supervised": "Supervised model (reference)"}), index=False), ""]
    L += ["## Label (b): Critical event 1-3 days after a device-day (S0 log devices)", "",
          f"Thresholds chosen on device-days {CRIT_SELECT[0]} - {CRIT_SELECT[1]} (label windows close by 6 Sep). "
          "The S2 one-line rule (any Critical event in the last 7 days) scored 0.695 on 1-10 Sep "
          "(`s2_log_anomaly.md`).", ""]
    for name, (t, pos, n) in crit.items():
        L += [f"### {name}", "", f"{n:,} device-days, {pos:,} positive.", "", EV._md(t.drop(columns="_auc"),
                                                                                      index=False), ""]
    best_t = {name: t.loc[t["method"] != "supervised", "_auc"].max() for name, (t, _, _) in tick.items()}
    sup_t = {name: t.loc[t["method"] == "supervised", "_auc"].iat[0] for name, (t, _, _) in tick.items()}
    best_c = {name: t["_auc"].max() for name, (t, _, _) in crit.items()}
    L += ["## Reading", "",
          "- Device-health ticket: best unsupervised detector per period "
          + ", ".join(f"{k} {best_t[k]:.3f} vs supervised {sup_t[k]:.3f}" for k in tick) + ".",
          "- Critical event (1-3 days ahead): best unsupervised metric detector "
          + ", ".join(f"{k} {v:.3f}" for k, v in best_c.items())
          + "; the S2 log rule (any Critical event in the last 7 days) reached 0.695. Telemetry anomalies do not "
          "anticipate Critical log events.",
          "- With almost no signal, the max-F1 threshold flags about half of all devices (hundreds of false alarms "
          "per 1,000 devices per day): F1 is maximised by flagging nearly everyone when the score barely ranks. At "
          "the top-5% threshold the detectors' precision stays near the base rate.",
          "- Unsupervised detectors flag what is unusual, not what leads to a ticket; with ticket labels available, "
          "a supervised model on the same features is the stronger early-warning method. This is the evidence for "
          "the project's move from anomaly detection to supervised fusion (RQ2 layer 2: `s3_fusion.md`, "
          "`s3_fusion_prospective.md`).", ""]
    (RESULTS / "b1_anomaly_fusion.md").write_text("\n".join(L), encoding="utf-8")
    (C.EVAL / "b1_thresholds.json").write_text(json.dumps({"ticket": tthr, "critical": cthr}, indent=2))


def run(log=print, reuse=False):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B1] unsupervised metric anomaly baselines")
    store = F.TelemetryStore()
    tick, tthr = ticket_part(store, log)
    crit, cthr = crit_part(store, log, reuse)
    write(tick, tthr, crit, cthr)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/b1_anomaly_fusion.md")
    if (C.ARTIFACTS / "log_anomaly_scores.parquet").exists():
        fusion(log)


# ------------------------------------------------------------------ optional: log + metric anomaly fusion
FUSION_HEAD = _cfg("research", "metric_anomaly")["FUSION_HEAD"]
LOG_SCORES, MET = _cfg("research", "metric_anomaly")["LOG_SCORES"], _cfg("research", "metric_anomaly")["MET"]
WEIGHTS = np.round(np.arange(0, 1.01, 0.1), 1)


def _ecdf(ref, x):
    """Percentile of x in the selection-day distribution ref (0-1), so test days never shape the scale."""
    ref = np.sort(ref)
    return np.searchsorted(ref, x, side="right") / len(ref)


def fusion(log=print, n_boot=500):
    """Fuse the S2 log anomaly scores (PCA, Markov) with the B1 telemetry Isolation Forest per device-day.
    Selection (weight) on 24-31 Aug, report once on 1-10 Sep. Methods: max, rank average, weighted rank average,
    noisy-OR of the percentile scores. DeLong test against the better single score."""
    s2 = pd.read_parquet(C.ARTIFACTS / "log_anomaly_scores.parquet",
                         columns=["host", "d", *LOG_SCORES, "split", "test", "y_critical", "y_ticket", "known"])
    s2 = s2[s2["split"] == "critical"].drop(columns="split")
    b1 = pd.read_parquet(DAYDAYS, columns=["host", "d", MET, "period"])
    m = s2.merge(b1[b1["period"] != "W38-W41"][["host", "d", MET]], on=["host", "d"])
    sel, rep = m[~m["test"]], m[m["test"]]
    rows, tests = [], []
    for lg in LOG_SCORES:
        pl, pm = _ecdf(sel[lg], rep[lg]), _ecdf(sel[MET], rep[MET])
        sl, sm = _ecdf(sel[lg], sel[lg]), _ecdf(sel[MET], sel[MET])
        ys = sel["y_critical"].to_numpy()
        w = max(WEIGHTS, key=lambda w: roc_auc_score(ys, w * sl + (1 - w) * sm))
        for label, ycol, mask in (("Critical event 1-3 days ahead", "y_critical", np.ones(len(rep), bool)),
                                  ("Device-health ticket 3-9 days ahead",  "y_ticket",
                                   (~rep["known"] & (rep["d"] <= pd.Timestamp("2026-09-04"))).to_numpy())):
            y = rep[ycol].to_numpy()[mask]
            cand = {f"log only ({lg})": pl, f"telemetry only ({MET})": pm, "max": np.maximum(pl, pm),
                    "rank average": (pl + pm) / 2, f"weighted rank average (w_log = {w}, set on 24-31 Aug)":
                        w * pl + (1 - w) * pm, "noisy-OR": 1 - (1 - pl) * (1 - pm)}
            cand = {k: v[mask] for k, v in cand.items()}
            single = max([f"log only ({lg})", f"telemetry only ({MET})"], key=lambda k: roc_auc_score(y, cand[k]))
            for name, s in cand.items():
                a = EV.auc_with_ci(y, s, n_boot)
                d = EV.delong_test(y, s, cand[single]) if name != single and "only" not in name else None
                rows.append({"label": label, "log score": lg, "method": name,
                             "ROC-AUC": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
                             "vs better single score": "-" if d is None else
                             f"{a['value'] - roc_auc_score(y, cand[single]):+.3f}, p = "
                             + (f"{d['p_value']:.2g}" if d["p_value"] > 0 else "< 1e-300")})
        log(f"  fusion with {lg}: weight {w}")
    tab = pd.DataFrame(rows)
    L = [FUSION_HEAD, "",
         "*Per device-day, the S2 log anomaly score (PCA or Markov) and the B1 telemetry Isolation Forest are turned "
         "into percentiles of their 24-31 Aug distribution, then fused. The weight is chosen on 24-31 Aug "
         "(Critical-event label); everything is reported once on 1-10 Sep. DeLong test against the better of the "
         f"two single scores. {len(rep):,} report device-days.*", "", EV._md(tab, index=False), "",
         "Reading: for Critical events no fusion beats the log score alone (the telemetry score adds noise; the "
         "weight chosen on 24-31 Aug puts all or most weight on the log score). For device-health tickets a plain "
         "rank average gains a little (up to +0.03) but stays near chance (<= 0.58), far below the supervised "
         "fusion (S3 / F5: 0.73-0.77). Unsupervised fusion is not a usable early-warning signal here.", ""]
    p = RESULTS / "b1_anomaly_fusion.md"
    txt = p.read_text(encoding="utf-8")
    cut = txt.find(FUSION_HEAD)
    p.write_text((txt[:cut] if cut >= 0 else txt.rstrip("\n") + "\n\n") + "\n".join(L), encoding="utf-8")
    tab.to_csv(RESULTS / "b1_anomaly_fusion_optional.csv", index=False)
    log(f"  added the fusion section to {p.relative_to(C.ROOT)}")
    return tab


if __name__ == "__main__":
    import sys
    if "--fusion" in sys.argv:
        fusion()
    else:
        run(reuse="--reuse" in sys.argv)
