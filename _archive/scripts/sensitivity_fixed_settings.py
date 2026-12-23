"""Report-only sensitivity checks of fixed (not tuned) settings.

One setting changed at a time, everything else at v4. Nothing in production is written: no tuned_params.json, no
artifacts used by the product, no `run()` of any module. Each check saves artifacts/eval/sensitivity/<check>.json;
`report` assembles outputs/thesis/results/sensitivity_fixed_settings.md (+ .json with the verdicts the selection
register reads). Only aggregates are written (no hostnames, serials or ticket numbers).

Verdict rule: "result barely moves" if every tried value's point estimate lies inside the 95% CI of the v4 value;
else "matters".

Run: python3 scripts/sensitivity_fixed_settings.py seed gap recent s2 b5 b3   (cheap checks)
     python3 scripts/sensitivity_fixed_settings.py drain3                     (re-reads all raw logs)
     python3 scripts/sensitivity_fixed_settings.py report
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from orion_ew.common import config as C  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

OUT = _paths("scripts.sensitivity_fixed_settings")["OUT"]
MD = _paths("scripts.sensitivity_fixed_settings")["MD"]
VERDICTS = _paths("scripts.sensitivity_fixed_settings")["VERDICTS"]
BARELY, MATTERS = _cfg("scripts", "sensitivity_fixed_settings")["BARELY"], _cfg("scripts", "sensitivity_fixed_settings")["MATTERS"]
N_BOOT = _cfg("scripts", "sensitivity_fixed_settings")["N_BOOT"]


def log(msg):
    print(msg, flush=True)


def verdict(v4, others):
    """v4 = (value, lo, hi); others = point estimates of the other tried values."""
    _, lo, hi = v4
    return BARELY if all(lo <= o <= hi for o in others if o == o) else MATTERS


def save(name, res, t0):
    res["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=2, default=float))
    log(f"[{name}] {res.get('verdict', res.get('verdicts'))} in {res['seconds']:.0f} s")


# ------------------------------------------------------------------------------------------------ 1 seed
def check_seed():
    from orion_ew.evaluation import ablation as A
    from orion_ew.models import estimators as E
    from orion_ew.models import model as M
    t0 = time.time()
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    y, x = df[label].to_numpy(), M.model_x(df)
    folds, _ = A.selection_folds(df)
    rows = []
    for seed in (C.RANDOM_STATE, 1, 2, 3, 4, 5):
        row = {"seed": seed}
        for name, tr, te in folds:
            m = E.build_predictor(C.PREDICTOR, profile=False)
            m.set_params(**{k: seed for k in m.get_params() if k.endswith("random_state")})
            s = m.fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
            a = EV.auc_with_ci(y[te], s, N_BOOT)
            row[name] = (a["value"], a["ci_low"], a["ci_high"])
        row["selection mean"] = float(np.mean([row[f[0]][0] for f in folds[:2]]))
        rows.append(row)
        log(f"  seed {seed}: " + " | ".join(f"{f[0]} {row[f[0]][0]:.3f}" for f in folds))
    names = [f[0] for f in folds]
    v4 = rows[0]
    per = {n: verdict(v4[n], [r[n][0] for r in rows[1:]]) for n in names}
    spread = {n: {"min": min(r[n][0] for r in rows[1:]), "max": max(r[n][0] for r in rows[1:]),
                  "sd": float(np.std([r[n][0] for r in rows[1:]], ddof=1))} for n in names + ["selection mean"]
              if n != "selection mean"}
    sm = [r["selection mean"] for r in rows[1:]]
    spread["selection mean"] = {"min": min(sm), "max": max(sm), "sd": float(np.std(sm, ddof=1))}
    save("seed", {"folds": names, "rows": rows, "spread": spread, "per_fold": per,
                  "verdict": MATTERS if MATTERS in per.values() else BARELY,
                  "rows_used": int(len(df)), "positives": int(y.sum())}, t0)


# ------------------------------------------------------------------------------------------------ 2 GAP
def check_gap():
    t0 = time.time()
    p = C.THESIS_OUT / "results" / "lead_time.csv"
    t = pd.read_csv(p).set_index("days_ahead")
    rows = [{"gap": int(g), "auc": (t.at[g, "roc_auc"], t.at[g, "roc_ci_low"], t.at[g, "roc_ci_high"]),
             "pr_auc": (t.at[g, "pr_auc"], t.at[g, "pr_ci_low"], t.at[g, "pr_ci_high"]),
             "train_rows": int(t.at[g, "train_rows"]), "test_rows": int(t.at[g, "test_rows"]),
             "test_positives": int(t.at[g, "test_positives"])} for g in (1, 3, 7, 14)]
    v4 = next(r for r in rows if r["gap"] == C.GAP)
    save("gap", {"rows": rows, "source_mtime": pd.Timestamp(p.stat().st_mtime, unit="s").strftime("%d %b %H:%M"),
                 "verdict": verdict(v4["auc"], [r["auc"][0] for r in rows if r is not v4])}, t0)


# ------------------------------------------------------------------------------------------------ 3 RECENT_TICKET_DAYS
def check_recent():
    from orion_ew.features import features as F
    from orion_ew.evaluation import outcomes as O
    t0 = time.time()
    df = pd.read_parquet(O.DAILY)
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"])
    inc = inc[inc["host"].fillna("").isin(set(df["host"]))].copy()
    inc["day"] = inc["opened_at"].dt.normalize()
    hw = inc[inc["is_hardware"].astype(bool)][["host", "day"]]
    lb = 14
    keep_v4 = C.RECENT_TICKET_DAYS
    rows = []
    try:
        for rtd in (7, 14, 30):
            C.RECENT_TICKET_DAYS = rtd
            recent = {d: F.recent_ticket_hosts(inc, d) for d in df["d"].unique()}
            for bname, k in O.BUDGETS.items():
                known = slots = 0
                for d, g in df.groupby("d"):
                    top = g.iloc[EV._desc_order(g["frozen"].to_numpy())[:k]]
                    known += int(top["host"].isin(recent[d]).sum())
                    slots += len(top)
                row = {"days": rtd, "budget": bname, "known_share": (known / slots, *EV.wilson_ci(known, slots)),
                       "slots": slots}
                for sc in ("frozen", "random"):
                    al = O.alerts(df, inc, sc, k)
                    a2 = al.merge(hw, on="host")
                    good = a2[(a2["day"] > a2["d"]) & (a2["day"] <= a2["d"] + pd.Timedelta(days=lb))][["host", "d"]] \
                        .drop_duplicates()
                    row[sc] = (len(good) / len(al), *EV.wilson_ci(len(good), len(al)))
                    row[f"{sc}_alerts"], row[f"{sc}_good"] = len(al), len(good)
                rows.append(row)
                log(f"  {rtd} days {bname}: known {row['known_share'][0]:.3f}, precision frozen "
                    f"{row['frozen'][0]:.3f} random {row['random'][0]:.3f}")
    finally:
        C.RECENT_TICKET_DAYS = keep_v4
    per = {}
    for b in O.BUDGETS:
        v4 = next(r for r in rows if r["budget"] == b and r["days"] == keep_v4)
        per[b] = verdict(v4["frozen"], [r["frozen"][0] for r in rows if r["budget"] == b and r is not v4])
    save("recent", {"rows": rows, "per_budget": per, "verdict": MATTERS if MATTERS in per.values() else BARELY,
                    "days": f"{df['d'].min():%d %b} - {df['d'].max():%d %b}", "look_back": lb}, t0)


# ------------------------------------------------------------------------------------------------ S2 helpers
def critical_inputs(ev):
    """S2 Critical split exactly as log_anomaly.score_split builds it (vocabulary from fit days, 7-day counts)."""
    from sklearn.preprocessing import StandardScaler
    from research.rq1_log_anomaly import log_anomaly as LA
    fit, test, _ = LA.SPLITS["critical"]
    t0 = pd.Timestamp(test[0])
    vocab, _ = LA.fit_vocab(ev, t0 - pd.Timedelta(days=1))
    dd = LA.device_days(ev, fit[0], test[1])
    x = np.log1p(LA.count_matrix(ev, dd, vocab))
    is_fit = (dd["d"] < t0).to_numpy()
    z = StandardScaler().fit(x[is_fit]).transform(x)
    te = (dd["d"] >= t0).to_numpy()
    tdd = dd[te].reset_index(drop=True)
    tdd["y_critical"] = LA.labels(ev, tdd)[0]
    tdd["volume"] = np.expm1(x[te]).sum(1)
    return z, is_fit, te, tdd, len(vocab) - 1


def pca_score(z, is_fit, te, n):
    from sklearn.decomposition import PCA
    pca = PCA(n_components=min(n, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit])
    zt = z[te]
    return ((zt - pca.inverse_transform(pca.transform(zt))) ** 2).sum(1)


def roc_table(tdd, cols):
    from research.rq1_log_anomaly import log_anomaly as LA
    r = LA.evaluate(tdd, "y_critical", cols, {c: c for c in cols})
    return {m: (a, lo, hi) for m, a, lo, hi in zip(r["method"], r["ROC-AUC"], r["roc_lo"], r["roc_hi"])}


def split_info(tdd):
    return {"test_device_days": int(len(tdd)), "devices": int(tdd["host"].nunique()),
            "positives": int(tdd["y_critical"].sum()), "base_rate": float(tdd["y_critical"].mean())}


# ------------------------------------------------------------------------------------------------ 5 S2 detectors
def check_s2():
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor
    from research.rq1_log_anomaly import log_anomaly as LA
    t0 = time.time()
    ev = LA.load_events()
    z, is_fit, te, tdd, n_templates = critical_inputs(ev)
    log(f"  inputs ready ({time.time() - t0:.0f} s): {len(tdd):,} test device-days, {n_templates} templates")
    grid = {"PCA": ("components", (5, 10, 20), 10), "Isolation Forest": ("trees", (100, 300, 500), 300),
            "LOF": ("neighbours", (20, 35, 50), 35)}
    timing = {}
    fit_rows = np.flatnonzero(is_fit)
    sub = np.random.default_rng(C.RANDOM_STATE).choice(fit_rows, min(20000, len(fit_rows)), replace=False)
    for det, (_, values, _) in grid.items():
        t1 = time.time()
        for v in values:
            if det == "PCA":
                tdd[f"{det}={v}"] = pca_score(z, is_fit, te, v)
            elif det == "Isolation Forest":
                tdd[f"{det}={v}"] = -IsolationForest(n_estimators=v, random_state=C.RANDOM_STATE) \
                    .fit(z[is_fit]).score_samples(z[te])
            else:
                tdd[f"{det}={v}"] = -LocalOutlierFactor(n_neighbors=v, novelty=True).fit(z[sub]).score_samples(z[te])
            log(f"    {det} {v} scored")
        timing[det] = time.time() - t1
    cols = [f"{d}={v}" for d, (_, vs, _) in grid.items() for v in vs] + ["volume"]
    t1 = time.time()
    auc = roc_table(tdd, cols)
    t_boot = time.time() - t1
    res = {"split": "critical", **split_info(tdd), "templates": n_templates, "baseline_volume": auc["volume"],
           "detectors": {}, "verdicts": {}}
    for det, (unit, values, v4v) in grid.items():
        rows = [{"value": v, "auc": auc[f"{det}={v}"]} for v in values]
        res["detectors"][det] = {"unit": unit, "v4": v4v, "rows": rows,
                                 "seconds": round(timing[det] + t_boot / 3, 1)}
        res["verdicts"][det] = verdict(auc[f"{det}={v4v}"], [auc[f"{det}={v}"][0] for v in values if v != v4v])
        log(f"  {det}: " + ", ".join(f"{v} {auc[f'{det}={v}'][0]:.3f}" for v in values))
    res["shared_input_seconds"] = round(t1 - t0 - sum(timing.values()), 1)
    save("s2", res, t0)


# ------------------------------------------------------------------------------------------------ 4 Drain3
def check_drain3():
    import drain3.template_miner_config as TMC
    from orion_ew.features import logs as LG
    from research.rq1_log_anomaly import log_anomaly as LA
    t0 = time.time()
    raw, names = LG.read_all(lambda m: None)
    t_read = time.time() - t0
    log(f"  read {len(raw['host']):,} raw events in {t_read:.0f} s")
    orig = TMC.TemplateMinerConfig
    hosts = LG.log_hosts()
    rows = []
    try:
        for sim in (0.4, 0.5, 0.6):
            t1 = time.time()

            class Forced(orig):   # logs.mine sets drain_sim_th = 0.5 after building the config; force the tried value
                def __setattr__(self, k, v, _sim=sim):
                    super().__setattr__(k, _sim if k == "drain_sim_th" else v)
            TMC.TemplateMinerConfig = Forced
            tmpl, tnames, _, stats = LG.mine(raw, names, log)
            TMC.TemplateMinerConfig = orig
            n_sys = sum(1 for t in tnames if not t.startswith("ED:"))
            ev, t2, n = LG.collapse_runs(raw, tmpl)
            ev = pd.DataFrame({
                "host": pd.Categorical.from_codes(ev["host"], names["host"]),
                "ts": pd.to_datetime(np.where(ev["ts"] == np.iinfo(np.int64).min, np.nan, ev["ts"]), unit="s"),
                "day": pd.to_datetime(ev["day"].astype("int64"), unit="D"),
                "level": pd.Categorical.from_codes(ev["lvl"], names["lvl"]),
                "template_id": pd.Categorical.from_codes(t2, tnames), "n": n})
            # the same steps as log_anomaly.load_events on the saved file
            ev = ev.dropna(subset=["ts"]).sort_values(["host", "ts"]).reset_index(drop=True)
            ev["host"] = ev["host"].astype(str)
            ev = ev[ev["host"].isin(hosts)].reset_index(drop=True)
            ev["d"] = ev["day"].dt.normalize()
            z, is_fit, te, tdd, n_vocab = critical_inputs(ev)
            del ev
            tdd["pca"] = pca_score(z, is_fit, te, 10)
            del z
            auc = roc_table(tdd, ["pca", "volume"])
            rows.append({"sim": sim, "templates": n_sys, "event_types": stats["event_types"],
                         "vocab_fit_days": n_vocab, "pca": auc["pca"], "volume": auc["volume"], **split_info(tdd),
                         "seconds": round(time.time() - t1, 1)})
            log(f"  sim {sim}: {n_sys} templates, PCA {auc['pca'][0]:.3f} ({auc['pca'][1]:.3f}-{auc['pca'][2]:.3f})")
    finally:
        TMC.TemplateMinerConfig = orig
    v4 = next(r for r in rows if r["sim"] == 0.5)
    save("drain3", {"rows": rows, "raw_events": int(len(raw["host"])), "read_seconds": round(t_read, 1),
                    "verdict": verdict(v4["pca"], [r["pca"][0] for r in rows if r is not v4])}, t0)


# ------------------------------------------------------------------------------------------------ 6 B5 grouping
def _groups(emb, meta, threshold, window):
    """duplicates.constrained_groups with the leader window as a parameter."""
    from orion_ew.ticketside import vectordb as VD
    gid = np.arange(len(meta))
    opened = meta["opened_at"].to_numpy()
    part = (meta["assignment_group"].fillna("").astype(str) + "|" + meta["ci_class"]).to_numpy()
    for _, pos in pd.Series(np.arange(len(meta))).groupby(part):
        p = pos.to_numpy()
        if len(p) > 1:
            gid[p] = p[VD.leader_groups(emb[p], opened[p], threshold, window_days=window)]
    return gid


def _purity_parts(gid, cause, unknown):
    d = pd.DataFrame({"g": gid, "c": cause})
    sizes = d["g"].map(d["g"].value_counts())
    d = d[(sizes > 1).to_numpy() & (d["c"] != unknown).to_numpy()]
    same = d.groupby(["g", "c"]).size().pipe(lambda n: n * (n - 1) / 2).groupby(level=0).sum()
    tot = d.groupby("g").size().pipe(lambda n: n * (n - 1) / 2)
    same = same.reindex(tot.index).to_numpy()
    tot = tot.to_numpy()
    return same[tot > 0], tot[tot > 0]


def check_b5():
    from orion_ew.ticketside import duplicates as DU
    from orion_ew.ticketside import vectordb as VD
    t0 = time.time()
    emb, meta = DU.load()
    threshold = json.loads(DU.CHOICE.read_text())["threshold"]
    configs = [("window", w, DU.TEMPLATE_N, w) for w in (1, 3, 7)] + \
              [("templated cut", n, n, VD.WINDOW_DAYS) for n in (10, 20, 50)]
    tmask = {n: DU.templated(meta, n) for n in {c[2] for c in configs}}
    rng = np.random.default_rng(C.RANDOM_STATE)
    rows = []
    for setting, value, n_cut, window in configs:
        t1 = time.time()
        hits, hits7, same, tot, per_week = [], [], [], [], {}
        for w in VD.SELECTION_WEEKS:
            wk = np.flatnonzero((meta["week"] == w).to_numpy())
            keep = wk[~tmask[n_cut][wk]]
            m = meta.iloc[keep].reset_index(drop=True)
            gid = _groups(emb[keep], m, threshold, window)
            p3, p7 = VD.truth_pairs(meta, keep), VD.truth_pairs(meta, keep, 7)
            h = np.array([gid[a] == gid[b] for a, b in p3], bool)
            hits.append(h)
            hits7.append(np.array([gid[a] == gid[b] for a, b in p7], bool))
            s, t = _purity_parts(gid, m["resolution"].fillna(VD.UNKNOWN).to_numpy(), VD.UNKNOWN)
            same.append(s)
            tot.append(t)
            per_week[w] = {"tickets": int(len(keep)), "templated": int(len(wk) - len(keep)),
                           "recall": float(h.mean()), "purity": float(s.sum() / t.sum()),
                           "share grouped": float((pd.Series(gid).map(pd.Series(gid).value_counts()) > 1).mean())}
        h, h7, s, t = np.concatenate(hits), np.concatenate(hits7), np.concatenate(same), np.concatenate(tot)
        rec, pur = h.mean(), s.sum() / t.sum()
        f1 = 2 * rec * pur / (rec + pur)
        bs = []
        for _ in range(N_BOOT):   # pairs and groups resampled independently, F1 from each draw
            r = h[rng.integers(0, len(h), len(h))].mean()
            i = rng.integers(0, len(t), len(t))
            p = s[i].sum() / t[i].sum()
            bs.append((r, p, 2 * r * p / (r + p)))
        bs = np.array(bs)
        ci = np.percentile(bs, [2.5, 97.5], axis=0)
        rows.append({"setting": setting, "value": value, "window": window, "templated_cut": n_cut,
                     "tickets": sum(v["tickets"] for v in per_week.values()),
                     "templated": sum(v["templated"] for v in per_week.values()),
                     "linked_pairs": int(len(h)), "linked_pairs_7d": int(len(h7)),
                     "recall": (rec, *EV.wilson_ci(int(h.sum()), len(h))),
                     "recall_7d_links": (h7.mean(), *EV.wilson_ci(int(h7.sum()), len(h7))),
                     "purity": (pur, ci[0, 1], ci[1, 1]), "f1": (f1, ci[0, 2], ci[1, 2]),
                     "per_week": per_week, "seconds": round(time.time() - t1, 1)})
        log(f"  {setting} {value}: recall {rec:.3f}, purity {pur:.3f}, F1 {f1:.3f} ({time.time() - t1:.0f} s)")
    per = {}
    for setting, v4v in (("window", VD.WINDOW_DAYS), ("templated cut", DU.TEMPLATE_N)):
        rs = [r for r in rows if r["setting"] == setting]
        v4 = next(r for r in rs if r["value"] == v4v)
        per[setting] = verdict(v4["f1"], [r["f1"][0] for r in rs if r is not v4])
    save("b5", {"threshold": threshold, "rows": rows, "verdicts": per}, t0)


# ------------------------------------------------------------------------------------------------ 7 B3 + embeddings
def check_b3():
    t0 = time.time()
    p = C.EVAL / "b3_lstm_grid.json"
    g = json.loads(p.read_text())
    summ = ROOT / "outputs" / "logs" / "v4_reports" / "_summary.txt"
    secs = next((ln.split()[-1] for ln in summ.read_text().splitlines() if "b3_lstm_full" in ln), "?") \
        if summ.exists() else "?"
    hub = Path.home() / ".cache" / "huggingface" / "hub"
    st = Path.home() / ".cache" / "torch" / "sentence_transformers"
    cached = sorted(d.name for d in hub.glob("models--*")) + (sorted(d.name for d in st.iterdir()) if st.exists()
                                                            else [])
    alt = [c for c in cached if "sentence-transformers" in c and "MiniLM-L6" not in c]
    gains = g["gains"]
    save("b3", {"grid": g["grid"], "best": g["best"], "default": g["default"], "gains": gains, "adopt": g["adopt"],
                "grid_file_mtime": pd.Timestamp(p.stat().st_mtime, unit="s").strftime("%d %b %H:%M"),
                "grid_run_seconds": secs, "events_mtime": pd.Timestamp(
                    (C.ARTIFACTS / "log_events.parquet").stat().st_mtime, unit="s").strftime("%d %b %H:%M"),
                "verdict": BARELY if all(abs(x) < 0.02 for x in gains) else MATTERS,
                "cached_models": cached, "embedding_alternatives": alt,
                "embedding": "NOT AVAILABLE" if not alt else "available"}, t0)


# ------------------------------------------------------------------------------------------------ report
def ci(v, d=3):
    return f"{v[0]:.{d}f} ({v[1]:.{d}f}-{v[2]:.{d}f})" if v and v[0] == v[0] else "-"


def mark(is_v4):
    return " **(v4)**" if is_v4 else ""


def report():
    R = {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob("*.json"))}
    md = ["# Sensitivity of fixed settings (report only)", "",
          "*One setting changed at a time, everything else at v4. Nothing in production was changed or rewritten "
          "(config, tuned_params.json, saved models, saved scores). No BigQuery. Only aggregates are shown. "
          f"95% CIs throughout. Verdict: **{BARELY}** if every tried value's point estimate lies inside the 95% CI "
          f"of the v4 value, else **{MATTERS}**. Generated by `scripts/sensitivity_fixed_settings.py`.*", ""]
    summary, verdicts = [], {}

    def add(n, setting, values, v4, score, verd, secs):
        summary.append({"check": n, "setting": setting, "values tried": values, "v4": v4, "score": score,
                        "verdict": verd, "run time": f"{secs:,.0f} s"})

    if "seed" in R:
        r = R["seed"]
        f = r["folds"]
        rows = [{"seed": f"{x['seed']}{mark(x['seed'] == C.RANDOM_STATE)}", **{n: ci(x[n]) for n in f},
                 "selection mean": f"{x['selection mean']:.3f}"} for x in r["rows"]]
        sp = r["spread"]
        md += ["## 1. Seed (RANDOM_STATE)", "",
               f"v4 predictor (Random Forest, 2,000 trees, tuned settings, no profile) refitted with seeds 1-5 on the "
               f"ablation folds: {r['rows_used']:,} rows, {r['positives']} positives, engineer feedback left out. "
               "Score = ROC-AUC (stratified bootstrap CI). Calibration does not change the ranking, so it is skipped. "
               f"Seed {C.RANDOM_STATE} is the v4 reference.", "", EV._md(pd.DataFrame(rows), index=False), "",
               "Spread over seeds 1-5 (max - min, SD): " + "; ".join(
                   f"{k} {v['max'] - v['min']:.3f} (SD {v['sd']:.4f})" for k, v in sp.items()) + ".", "",
               f"**Verdict: {r['verdict']}** (per fold: " + ", ".join(f"{k} {v}" for k, v in r["per_fold"].items())
               + f"). Run time {r['seconds']:,.0f} s.", ""]
        w37 = f[-1]
        add(1, "RANDOM_STATE", "1-5 (and 42)", str(C.RANDOM_STATE),
            f"sel. mean {sp['selection mean']['min']:.3f}-{sp['selection mean']['max']:.3f}; W37 "
            f"{sp[w37]['min']:.3f}-{sp[w37]['max']:.3f} (v4 {ci(r['rows'][0][w37])})", r["verdict"], r["seconds"])
        verdicts["RANDOM_STATE"] = r["verdict"]
    if "gap" in R:
        r = R["gap"]
        rows = [{"GAP (days ahead)": f"{x['gap']}{mark(x['gap'] == C.GAP)}", "ROC-AUC": ci(x["auc"]),
                 "PR-AUC": ci(x["pr_auc"]), "train rows": x["train_rows"], "test rows": x["test_rows"],
                 "test positives": x["test_positives"]} for x in r["rows"]]
        v4 = next(x for x in r["rows"] if x["gap"] == C.GAP)
        md += ["## 2. GAP (days between the window end and the ticket)", "",
               f"Reused from the existing lead-time sweep (`lead_time.csv`, written {r['source_mtime']}; retrain per "
               "gap, scored on the locked week W37 as it was run; report only, nothing is chosen on it). "
               f"PR-AUC base rate = positives / test rows (about {v4['test_positives'] / v4['test_rows']:.3f}).", "",
               EV._md(pd.DataFrame(rows), index=False), "",
               f"**Verdict: {r['verdict']}.** Run time {r['seconds']:,.0f} s (reading the saved sweep).", ""]
        add(2, "GAP", "1 / 3 / 7 / 14", str(C.GAP), " / ".join(f"{x['auc'][0]:.3f}" for x in r["rows"])
            + f" (v4 {ci(v4['auc'])})", r["verdict"], r["seconds"])
        verdicts["GAP"] = r["verdict"]
    if "recent" in R:
        r = R["recent"]
        rows = [{"RECENT_TICKET_DAYS": f"{x['days']}{mark(x['days'] == C.RECENT_TICKET_DAYS)}", "budget": x["budget"],
                 "slots taken by known problems (if not excluded)": ci(x["known_share"]),
                 "precision, frozen model": f"{ci(x['frozen'])} [{x['frozen_good']}/{x['frozen_alerts']}]",
                 "precision, random ranking (baseline)": f"{ci(x['random'])} [{x['random_good']}/{x['random_alerts']}]"}
                for x in r["rows"]]
        md += ["## 3. RECENT_TICKET_DAYS (known-problem rule)", "",
               f"B8 setting: the frozen 13 Sep model scores the fleet every day {r['days']} (saved daily scores; the "
               "selection weeks have no daily fleet scores, so this check uses the B8 days). Known-problem share = of "
               "the daily top-k by score *before* exclusion, the share with a ticket of any kind in the last N days. "
               f"Precision = alerts (after exclusion) followed by a device-health ticket within {r['look_back']} days "
               "(Wilson CI) [followed / alerts].", "", EV._md(pd.DataFrame(rows), index=False), "",
               f"**Verdict: {r['verdict']}** (" + ", ".join(f"{k}: {v}" for k, v in r["per_budget"].items())
               + f"). Run time {r['seconds']:,.0f} s.", ""]
        add(3, "RECENT_TICKET_DAYS", "7 / 14 / 30", str(C.RECENT_TICKET_DAYS),
            "High " + " / ".join(f"{x['frozen'][0]:.3f}" for x in r["rows"] if x["budget"].startswith("High")) +
            "; Elevated " + " / ".join(f"{x['frozen'][0]:.3f}" for x in r["rows"] if x["budget"].startswith("Elev")) +
            " (v4 " + ", ".join(ci(x["frozen"]) for x in r["rows"] if x["days"] == C.RECENT_TICKET_DAYS) + ")",
            r["verdict"], r["seconds"])
        verdicts["RECENT_TICKET_DAYS"] = r["verdict"]
    if "drain3" in R:
        r = R["drain3"]
        x0 = r["rows"][0]
        rows = [{"similarity": f"{x['sim']}{mark(x['sim'] == 0.5)}", "templates (system events)": x["templates"],
                 "in the fit-day vocabulary": x["vocab_fit_days"], "PCA ROC-AUC (Critical)": ci(x["pca"]),
                 "baseline: event volume": ci(x["volume"]), "run time": f"{x['seconds']:,.0f} s"} for x in r["rows"]]
        md += ["## 4. Drain3 similarity threshold", "",
               f"All {r['raw_events']:,} raw system / event-detail rows re-read in memory ({r['read_seconds']:,.0f} s), "
               "re-mined at each threshold, collapsed and fed to the S2 PCA detector (10 components) on the S2 "
               f"Critical split: {x0['test_device_days']:,} test device-days, {x0['devices']:,} devices, "
               f"{x0['positives']:,} positives (base rate {x0['base_rate']:.3f}). CI: bootstrap over devices. "
               "Nothing is written; the saved templates and events are untouched.", "",
               EV._md(pd.DataFrame(rows), index=False), "",
               f"**Verdict: {r['verdict']}.** Run time {r['seconds']:,.0f} s.", ""]
        add(4, "Drain3 similarity", "0.4 / 0.5 / 0.6", "0.5",
            " / ".join(f"{x['templates']} templates, PCA {x['pca'][0]:.3f}" for x in r["rows"]) +
            f" (v4 {ci(next(x['pca'] for x in r['rows'] if x['sim'] == 0.5))})", r["verdict"], r["seconds"])
        verdicts["Drain3 settings"] = r["verdict"]
    if "s2" in R:
        r = R["s2"]
        md += ["## 5. S2 detector settings", "",
               f"S2 Critical split (fit 7-31 Aug, test 1-10 Sep), stored v4 events and templates: "
               f"{r['test_device_days']:,} test device-days, {r['devices']:,} devices, {r['positives']:,} positives "
               f"(base rate {r['base_rate']:.3f}). ROC-AUC with bootstrap CI over devices. Baseline: event volume "
               f"{ci(r['baseline_volume'])}. Shared inputs (events, counts) took {r['shared_input_seconds']:,.0f} s.", ""]
        for det, d in r["detectors"].items():
            rows = [{d["unit"]: f"{x['value']}{mark(x['value'] == d['v4'])}", "ROC-AUC (Critical)": ci(x["auc"])}
                    for x in d["rows"]]
            md += [f"**{det}** - verdict: {r['verdicts'][det]}; run time {d['seconds']:,.0f} s.", "",
                   EV._md(pd.DataFrame(rows), index=False), ""]
            add(5, f"S2 {det} {d['unit']}", " / ".join(str(x["value"]) for x in d["rows"]), str(d["v4"]),
                " / ".join(f"{x['auc'][0]:.3f}" for x in d["rows"]) +
                f" (v4 {ci(next(x['auc'] for x in d['rows'] if x['value'] == d['v4']))})", r["verdicts"][det],
                d["seconds"])
        verdicts.update({"S2 PCA": r["verdicts"]["PCA"], "S2 Isolation Forest": r["verdicts"]["Isolation Forest"],
                         "S2 LOF": r["verdicts"]["LOF"]})
    if "b5" in R:
        r = R["b5"]
        rows = [{"setting": x["setting"], "value": f"{x['value']}{mark(x['window'] == 3 and x['templated_cut'] == 20)}",
                 "tickets kept": f"{x['tickets']:,}", "templated left out": f"{x['templated']:,}",
                 "linked pairs": f"{x['linked_pairs']:,}", "recall": ci(x["recall"]), "purity": ci(x["purity"]),
                 "F1": ci(x["f1"]), "recall vs 7-day links": ci(x["recall_7d_links"]),
                 "run time": f"{x['seconds']:,.0f} s"} for x in r["rows"]]
        md += ["## 6. B5 grouping window and templated cut", "",
               f"B5 grouping (text cosine >= {r['threshold']} + same team + same CI class, the saved v4 threshold) on "
               "W35 + W36 pooled. Recall = share of SNOW-linked pairs (parent / problem, opened within 3 days, as in "
               "B5) that land in one group, Wilson CI; purity = same-root-cause share of within-group pairs; F1 CI "
               "from resampling pairs and groups. 'Recall vs 7-day links' counts links up to 7 days apart, so a "
               "wider window is not penalised by the 3-day ground truth. The v4 per-week numbers (mean of weeks) "
               "are in `grouping_duplicates.md`; here the two weeks are pooled.", "",
               EV._md(pd.DataFrame(rows), index=False), "",
               "The templated cut also changes which tickets are graded (tickets kept and linked pairs differ by "
               "row), so its F1 values are not on the same ticket set; the window rows are.", "",
               "**Verdicts (on F1):** " + "; ".join(f"{k}: {v}" for k, v in r["verdicts"].items()) +
               f". Run time {r['seconds']:,.0f} s.", ""]
        for setting, key, v4v in (("window", "Leader-clustering window and thresholds", 3),
                                  ("templated cut", "B5 thresholds / template size", 20)):
            rs = [x for x in r["rows"] if x["setting"] == setting]
            add(6, f"B5 {setting}", " / ".join(str(x["value"]) for x in rs), str(v4v),
                "F1 " + " / ".join(f"{x['f1'][0]:.3f}" for x in rs) +
                f" (v4 {ci(next(x['f1'] for x in rs if x['value'] == v4v))})", r["verdicts"][setting],
                sum(x["seconds"] for x in rs))
            verdicts[key] = r["verdicts"][setting]
    if "b3" in R:
        r = R["b3"]
        g = pd.DataFrame(r["grid"])
        fold = [c for c in g.columns if "->" in c]
        g = g[["emb", "hidden", "ctx", "epochs", "score", *fold, "mean"]].sort_values("mean", ascending=False)
        md += ["## 7. B3 LSTM grid and embedding model (optional)", "",
               f"**LSTM grid.** Not rerun: the grid as written already ran on the v4 data on 12 Oct "
               f"(`artifacts/eval/b3_lstm_grid.json`, {r['grid_file_mtime']}; run time {r['grid_run_seconds']}), "
               f"after the last change to the stored events ({r['events_mtime']}), with fixed seeds, so a rerun "
               "repeats the same numbers. Selection folds only (W35 -> W36, W36 -> W35); ROC-AUC on the Critical "
               "label, point values (the grid stores no CIs).", "",
               EV._md(g.head(10), index=False, floatfmt=".3f"), "",
               f"Default (emb {r['default']['emb']}, hidden {r['default']['hidden']}, context {r['default']['ctx']}, "
               f"{r['default']['epochs']} epochs): mean {r['default']['mean']:.3f}; best: emb {r['best']['emb']}, "
               f"hidden {r['best']['hidden']}, context {r['best']['ctx']}, {r['best']['epochs']} epochs, mean "
               f"{r['best']['mean']:.3f}. Gain per fold: " + ", ".join(f"{x:+.3f}" for x in r["gains"]) +
               " (adoption rule +0.02 on both folds: not met).", "",
               f"**Verdict: {r['verdict']}.** Run time of this check {r['seconds']:,.0f} s (reading the saved grid); "
               f"the grid itself took {r['grid_run_seconds']}.", "",
               f"**Embedding model.** {r['embedding']}: the offline model cache holds only "
               "sentence-transformers/all-MiniLM-L6-v2 among sentence-embedding models (others cached: "
               + ", ".join(c.replace("models--", "").replace("--", "/") for c in r["cached_models"]
                           if "MiniLM" not in c) +
               " - none is a sentence-embedding model). Downloading all-mpnet-base-v2 would need network access; "
               "the W36 MRR comparison was not run.", ""]
        add(7, "B3 LSTM grid", f"{len(r['grid'])} configs", "emb 16 / hid 64 / ctx 10 / 3 ep",
            f"mean {r['default']['mean']:.3f} vs best {r['best']['mean']:.3f}", r["verdict"], r["seconds"])
        add(7, "Embedding model", "all-mpnet-base-v2", "all-MiniLM-L6-v2", "-", r["embedding"], 0)
        verdicts["B3 LSTM grid"] = r["verdict"]
        if r["embedding"] == "NOT AVAILABLE":
            verdicts["Embedding model (S5)"] = "NOT AVAILABLE"
    md[4:4] = ["## Summary", "", EV._md(pd.DataFrame(summary), index=False), ""]
    MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    VERDICTS.write_text(json.dumps(verdicts, indent=2))
    log(f"wrote {MD.relative_to(ROOT)} and {VERDICTS.relative_to(ROOT)}")


CHECKS = {"seed": check_seed, "gap": check_gap, "recent": check_recent, "s2": check_s2, "drain3": check_drain3,
          "b5": check_b5, "b3": check_b3, "report": report}

if __name__ == "__main__":
    for a in sys.argv[1:]:
        log(f"=== {a}")
        CHECKS[a]()
