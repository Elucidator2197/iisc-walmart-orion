#!/usr/bin/env python3
"""Shared harness for Prompt 11e (other ways to build the inputs, fleet folds only; W40-W43 are never read).

* Base frame: the rows and labels of the Prompt 11d2 examples (data/examples_v6_11d2: uniform fleet, v5 labels with
  name + caller links, device-health ticket within 14 days, 3-day gap, 50:1 sampling) with the 135 inputs recomputed
  for the served v6 window (45 days back, >= 7 days of data) from data/fleet/telemetry (W05-W43; only days before the
  27 Sep cut-off are read). Cached in runs/2026-10-24_11e/base_frame.parquet.
* Model: the v6 settings (Random Forest, balanced, no depth limit, sqrt, leaf 5, 400 trees as in tuning, missing
  readings count as missing), seed C.RANDOM_STATE. Folds: the 4 forward folds (validate W36, W37, W38, W39).
* contest(): the baseline (135 inputs) and baseline + extra inputs on the same rows; add-on rule (+0.02 on the mean,
  better on >= 3 of 4 folds: splits.addon_adopt); fold ROC-AUC, PR-AUC, precision in the top 50 / 100 (sample) and
  reweighted precision in the top 0.5% of the fleet; every fold's per-PC predictions to
  runs/2026-10-24_11e/predictions/<study>/<name>.parquet; one row per score to outputs/results/all_results.csv
  (append only).
"""

import csv
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("ORION_VARIANT", "v6")
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

PROMPT = "11e"
RUN = ROOT / "runs" / "2026-10-24_11e"
PRED = RUN / "predictions"
RESULTS = ROOT / "outputs" / "results" / "all_results.csv"
HEADER = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric",
          "score", "decision", "source_file", "seed"]
POP = "uniform fleet (v6_11d2 examples, 45/7 window)"
SEED = C.RANDOM_STATE
CFG = {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": None,
                                                "clf__max_features": "sqrt", "clf__min_samples_leaf": 5,
                                                "clf__n_estimators": 400}, "missing": "donor"}
WINDOW = {"lookback": 45, "min_coverage": 7}
WEEKS = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
RUN.mkdir(parents=True, exist_ok=True)
PRED.mkdir(parents=True, exist_ok=True)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def add_rows(rows):
    """Append result rows to outputs/results/all_results.csv (never rewrites existing rows)."""
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})


def row(study, what, setting, fold, metric, score, decision, src, pop=POP, seed=SEED):
    return {"date": str(date.today()), "prompt": PROMPT, "study": study, "what_was_tried": what,
            "setting_and_value": setting, "population": pop, "fold_or_week": fold, "metric": metric,
            "score": score, "decision": decision, "source_file": src, "seed": seed}


class Timer:
    def __init__(self, name):
        self.name, self.t0 = name, time.time()

    def done(self, extra=None):
        sec = round(time.time() - self.t0, 1)
        p = RUN / "timings.json"
        t = json.loads(p.read_text()) if p.exists() else {}
        t[self.name] = {"seconds": sec, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), **(extra or {})}
        p.write_text(json.dumps(t, indent=1))
        add_rows([row(self.name, "time taken", "", "", "seconds", sec, "", "runs/2026-10-24_11e/timings.json")])
        log(f"[{self.name}] took {sec / 60:.1f} min")
        return sec


def store(until=None):
    """Fleet telemetry store up to the label cut-off (cached in the process)."""
    if "s" not in _CACHE:
        _CACHE["s"] = F.TelemetryStore(ST.telemetry_v5(until=until or SP.label_cutoff()))
    return _CACHE["s"]


_CACHE = {}


def base_frame():
    """11d2 rows and labels; 135 inputs at the 45 / 7 window; rows with < 7 days of data dropped (counted)."""
    p = RUN / "base_frame.parquet"
    if p.exists():
        return pd.read_parquet(p)
    ex = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/examples_v6_11d2").glob("*.parquet"))],
                   ignore_index=True)
    keep = [c for c in ex.columns if c not in C.FEATURE_COLS]
    ex = ex[keep].copy()
    ex["ref_date"] = pd.to_datetime(ex["ref_date"])
    ex["end_day"] = [F.to_day(r) - C.GAP for r in ex["ref_date"]]
    x, cov = F.feature_matrix(store(), ex["host"].tolist(), ex["end_day"].tolist(), WINDOW["lookback"] - C.GAP)
    ex["coverage_days_45"] = cov
    ok = cov >= WINDOW["min_coverage"]
    f = pd.concat([ex[ok].reset_index(drop=True), pd.DataFrame(x[ok], columns=C.FEATURE_COLS)], axis=1)
    SP.check_no_leak(f.drop(columns=["end_day"]), "p11e base frame")
    f.to_parquet(p, index=False)
    info = {"rows_11d2": int(len(ex)), "rows_kept": int(ok.sum()), "dropped_low_coverage": int((~ok).sum()),
            "device_health": int(f["label_hw"].sum()),
            "per_week": f.groupby("week").agg(rows=("host", "size"), dh=("label_hw", "sum")).reset_index().to_dict("records")}
    (RUN / "base_frame.json").write_text(json.dumps(info, indent=1, default=str))
    return f


def folds(f):
    return list(SP.fold_masks(f["week"].to_numpy()))


def _prec_top(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def _prec_fleet(y, s, w, share=0.005):
    """Reweighted precision in the top `share` of the fleet (sample weights = 1 / sampling rate)."""
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    top = o[: max(1, int(np.searchsorted(cw, share)) + 1)]
    return float((y[top] * w[top]).sum() / w[top].sum())


def fit_predict(xtr, ytr, xva, cfg=None, seed=None):
    c = json.loads(json.dumps(cfg or CFG))
    c["params"]["clf__random_state"] = SEED if seed is None else seed       # module SEED read at call time
    m = E.build_predictor(c).fit(xtr, ytr)
    return m.predict_proba(xva)[:, 1]


def fold_scores(f, x, name, study, cfg=None, save=True):
    """Train on each fold's training weeks, score its validation week; save per-PC predictions; return metrics."""
    y, w = f["label_hw"].to_numpy(int), f["sample_weight"].to_numpy(float)
    out, preds = [], []
    for lab, tr, va in folds(f):
        s = fit_predict(x[tr], y[tr], x[va], cfg)
        out.append({"fold": lab, "auc": float(roc_auc_score(y[va], s)), "ap": float(average_precision_score(y[va], s)),
                    "p_at_50": _prec_top(y[va], s, 50), "p_at_100": _prec_top(y[va], s, 100),
                    "fleet_p_top_0.5pct": _prec_fleet(y[va], s, w[va])})
        preds.append(pd.DataFrame({"pc_key": f.loc[va, "host"].to_numpy(), "ref_date": f.loc[va, "ref_date"].to_numpy(),
                                   "week": f.loc[va, "week"].to_numpy(), "label": y[va], "score": s, "fold": lab,
                                   "sample_weight": w[va]}))
    if save:
        d = PRED / study
        d.mkdir(parents=True, exist_ok=True)
        pd.concat(preds).to_parquet(d / f"{_safe(name)}.parquet", index=False)
    return out


def _safe(s):
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in str(s))[:120]


def baseline(f):
    """Fold scores of the 135 inputs (cached: the same baseline for every contest on the base frame)."""
    p = RUN / "baseline_folds.json"
    if p.exists():
        return json.loads(p.read_text())
    b = fold_scores(f, f[C.FEATURE_COLS].to_numpy(float), "baseline_135", "baseline")
    p.write_text(json.dumps(b, indent=1))
    add_rows([row("baseline", "135 inputs (15 readings x 9 summaries)", "v6 Random Forest 45/7, missing as missing",
                  r["fold"], m, r[m], "reference", "runs/2026-10-24_11e/baseline_folds.json")
              for r in b for m in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct")])
    return b


def contest(f, extra, name, study, what, base=None, base_x=None, rows_mask=None, src=None):
    """Baseline (135 inputs, or base_x) vs baseline + extra on the same rows; the add-on rule; log everything."""
    m = np.ones(len(f), bool) if rows_mask is None else np.asarray(rows_mask, bool)
    g = f[m].reset_index(drop=True)
    bx = (g[C.FEATURE_COLS].to_numpy(float) if base_x is None else np.asarray(base_x, float)[m])
    ex = np.asarray(extra, float)[m]
    if base is None:
        base = baseline(f) if rows_mask is None and base_x is None else \
            fold_scores(g, bx, f"{name}__baseline_same_rows", study)
    w_ = fold_scores(g, np.column_stack([bx, ex]), name, study)
    gains = [a["auc"] - b["auc"] for a, b in zip(w_, base)]
    adopt, mean, nb, rule = SP.addon_adopt(gains)
    res = {"name": name, "what": what, "inputs_added": int(ex.shape[1]), "rows": int(m.sum()),
           "device_health": int(g["label_hw"].sum()), "baseline": base, "with": w_, "gains": gains, "mean_gain": mean,
           "better_folds": nb, "kept": bool(adopt), "rule": rule,
           "mean_auc_baseline": float(np.mean([b["auc"] for b in base])), "mean_auc_with": float(np.mean([a["auc"] for a in w_]))}
    src = src or f"runs/2026-10-24_11e/{study}.json"
    dec = "kept" if adopt else "not kept"
    rows = []
    for a, b in zip(w_, base):
        for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct"):
            rows.append(row(study, what, f"{name} (+{ex.shape[1]} inputs)", a["fold"], k, a[k], dec, src))
            if base_x is not None or rows_mask is not None:
                rows.append(row(study, what, f"{name}: baseline on the same rows", b["fold"], k, b[k], "reference", src))
    rows.append(row(study, what, name, "mean of 4 folds", "auc_gain", mean, dec, src))
    rows.append(row(study, what, name, "folds better", "count", nb, dec, src))
    add_rows(rows)
    log(f"{study} {name}: +{ex.shape[1]} inputs, gains {[round(x, 4) for x in gains]} mean {mean:+.4f} "
        f"better {nb}/4 -> {dec}")
    return res


def save(study, obj):
    (RUN / f"{study}.json").write_text(json.dumps(obj, indent=1, default=str))


def contest_folds(f, extra_fn, name, study, what, src=None):
    """As contest(), for inputs that must be computed from each fold's training weeks only: extra_fn(train_mask)
    returns the extra matrix for every row, built from the rows in train_mask."""
    y, w = f["label_hw"].to_numpy(int), f["sample_weight"].to_numpy(float)
    x0 = f[C.FEATURE_COLS].to_numpy(float)
    base = baseline(f)
    out, preds = [], []
    k = None
    for lab, tr, va in folds(f):
        ex = np.asarray(extra_fn(tr), float)
        k = ex.shape[1]
        s = fit_predict(np.column_stack([x0, ex])[tr], y[tr], np.column_stack([x0, ex])[va])
        out.append({"fold": lab, "auc": float(roc_auc_score(y[va], s)), "ap": float(average_precision_score(y[va], s)),
                    "p_at_50": _prec_top(y[va], s, 50), "p_at_100": _prec_top(y[va], s, 100),
                    "fleet_p_top_0.5pct": _prec_fleet(y[va], s, w[va])})
        preds.append(pd.DataFrame({"pc_key": f.loc[va, "host"].to_numpy(), "ref_date": f.loc[va, "ref_date"].to_numpy(),
                                   "week": f.loc[va, "week"].to_numpy(), "label": y[va], "score": s, "fold": lab,
                                   "sample_weight": w[va]}))
    d = PRED / study
    d.mkdir(parents=True, exist_ok=True)
    pd.concat(preds).to_parquet(d / f"{_safe(name)}.parquet", index=False)
    gains = [a["auc"] - b["auc"] for a, b in zip(out, base)]
    adopt, mean, nb, rule = SP.addon_adopt(gains)
    res = {"name": name, "what": what, "inputs_added": int(k), "rows": int(len(f)), "baseline": base, "with": out,
           "gains": gains, "mean_gain": mean, "better_folds": nb, "kept": bool(adopt), "rule": rule,
           "mean_auc_with": float(np.mean([a["auc"] for a in out]))}
    src = src or f"runs/2026-10-24_11e/{study}.json"
    dec = "kept" if adopt else "not kept"
    add_rows([row(study, what, f"{name} (+{k} inputs)", a["fold"], m, a[m], dec, src)
              for a in out for m in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct")]
             + [row(study, what, name, "mean of 4 folds", "auc_gain", mean, dec, src),
                row(study, what, name, "folds better", "count", nb, dec, src)])
    log(f"{study} {name}: +{k} inputs, gains {[round(x, 4) for x in gains]} mean {mean:+.4f} better {nb}/4 -> {dec}")
    return res


def raw_daily(table, cols, sel, hosts, pull="fleet_uniform", weeks=None, keyed_by="computer_name"):
    """Daily values per example PC from raw fleet files, one weekly file at a time (bounded memory).
    sel: SQL select list over the raw columns (VARCHAR), grouped by PC and day."""
    import duckdb
    from orion_ew.common import anonymise as A
    weeks = weeks or [f"2026-W{w:02d}" for w in range(29, 40)]
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB", "max_temp_directory_size": "2GB"})
    con.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    reg = pd.read_parquet(ROOT / "data/fleet/pcs.parquet")
    if keyed_by == "host":
        hk = reg[(reg["names_for_short_host"] == 1) & reg["pc_key"].isin(hosts)][["host", "pc_key"]]
        con.register("K", hk.rename(columns={"host": "n"}))
        key, day = "lower(trim(r.host))", "substr(r.day, 1, 10)"
    else:
        if "nk" not in _CACHE:
            names = []
            for wk in [f"2026-W{w:02d}" for w in range(31, 44)]:
                fp = ROOT / f"data/raw/orion/device_daily_detail/{wk}/fleet_uniform.jsonl.gz"
                if fp.exists():
                    names.append(con.execute(f"SELECT DISTINCT lower(trim(computer_name)) n FROM read_json('{fp}', "
                                             "format='newline_delimited', columns={'computer_name': 'VARCHAR'}, "
                                             "ignore_errors=true) WHERE computer_name IS NOT NULL").df())
            nk = pd.concat(names).drop_duplicates("n")
            nk["pc_key"] = [A.key(x, "pc") for x in nk["n"]]
            _CACHE["nk"] = nk
        nk = _CACHE["nk"]
        con.register("K", nk[nk["pc_key"].isin(hosts)].reset_index(drop=True))
        key, day = "lower(trim(r.computer_name))", "substr(r.load_date, 1, 10)"
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    parts = []
    for wk in weeks:
        fp = ROOT / f"data/raw/orion/{table}/{wk}/{pull}.jsonl.gz"
        if not fp.exists():
            continue
        parts.append(con.execute(f"""SELECT K.pc_key AS host, TRY_CAST({day} AS DATE) AS date, {sel}
            FROM read_json('{fp}', format='newline_delimited', columns={{{spec}}}, ignore_errors=true) r
            JOIN K ON {key} = K.n GROUP BY 1, 2""").df())
    con.close()
    d = pd.concat(parts, ignore_index=True).dropna(subset=["date"])
    d["date"] = pd.to_datetime(d["date"])
    return d
