#!/usr/bin/env python3
"""Prompt 11e step 5: automatic summaries with tsfresh (0.21.2, EfficientFCParameters), fleet folds only.

Each example's window (42 days ending 3 days before the reference day, as the 135 inputs) of each of the 15 daily
readings is one series (days with a value; missing days left out, as tsfresh needs numbers). Features are extracted in
chunks of examples (bounded memory) and saved to runs/2026-10-24_11e/step5_tsfresh/. Selection on the training weeks
only: per fold, tsfresh.select_features (univariate relevance tests with Benjamini-Hochberg control) on the fold's
training rows; false-discovery level tested at 0.01, 0.05 and 0.10. Each setting: the 135 inputs + the selected
features, add-on rule. Also reported: the selected features alone (no 135 inputs).
"""

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

OUT = P.RUN / "step5_tsfresh"
OUT.mkdir(exist_ok=True)
SPAN = P.WINDOW["lookback"] - C.GAP
CHUNK = 2000


def long_frame(f, idx):
    st = P.store()
    rows = []
    for i in idx:
        h, end = f.at[i, "host"], int(f.at[i, "end_day"])
        if h not in st.index:
            continue
        d, v = st.window(h, end, SPAN)
        if not len(d):
            continue
        for j, m in enumerate(C.METRICS):
            ok = np.isfinite(v[:, j])
            if ok.any():
                rows.append(pd.DataFrame({"id": i, "t": d[ok], "kind": m, "v": v[ok, j]}))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["id", "t", "kind", "v"])


def extract(f):
    from tsfresh import extract_features
    from tsfresh.feature_extraction import EfficientFCParameters
    done = sorted(OUT.glob("chunk_*.parquet"))
    if len(done) * CHUNK >= len(f):
        return pd.concat([pd.read_parquet(p) for p in done]).sort_index()
    for c0 in range(0, len(f), CHUNK):
        p = OUT / f"chunk_{c0:06d}.parquet"
        if p.exists():
            continue
        t0 = time.time()
        lf = long_frame(f, range(c0, min(c0 + CHUNK, len(f))))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            X = extract_features(lf, column_id="id", column_sort="t", column_kind="kind", column_value="v",
                                 default_fc_parameters=EfficientFCParameters(), n_jobs=10, disable_progressbar=True,
                                 impute_function=None)
        X = X.replace([np.inf, -np.inf], np.nan).astype("float32")
        X.to_parquet(p)
        P.log(f"tsfresh chunk {c0}: {X.shape} in {time.time() - t0:.0f}s")
    return pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("chunk_*.parquet"))]).sort_index()


def main():
    t = P.Timer("11e step 5 tsfresh")
    f = P.base_frame()
    P.baseline(f)
    cached = len(sorted(OUT.glob("chunk_*.parquet"))) * CHUNK >= len(f)
    te = P.Timer("11e step 5 tsfresh extraction")
    X = extract(f).reindex(range(len(f)))
    if not cached:
        te.done({"features": int(X.shape[1])})
    cols = list(X.columns)
    keep = [c for c in cols if X[c].notna().mean() > 0 and X[c].nunique(dropna=True) > 1]
    X = X[keep]
    info = {"features_extracted": len(cols), "features_non_constant": len(keep)}
    from tsfresh import select_features
    y = f["label_hw"].to_numpy(int)
    res = {"extraction": info, "settings": {}}
    for q in (0.01, 0.05, 0.10):
        chosen = {}

        def extra(tr, q=q):
            Xt = X[tr].copy()
            Xt = Xt.fillna(Xt.median())                       # tsfresh's tests need numbers (training medians)
            ok = Xt.notna().all() & (Xt.nunique() > 1)       # columns empty or constant in these training rows: out
            Xt = Xt.loc[:, ok]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                sel = select_features(Xt, pd.Series(y[tr], index=Xt.index), fdr_level=q, n_jobs=10)
            chosen[len(chosen)] = list(sel.columns)
            return X[list(sel.columns)].to_numpy(float) if len(sel.columns) else np.zeros((len(X), 0))
        r = P.contest_folds(f, extra, f"tsfresh_fdr{q}", "11e step 5 tsfresh",
                            f"tsfresh efficient features selected on the training weeks (fdr {q})")
        r["selected_per_fold"] = {k: len(v) for k, v in chosen.items()}
        r["selected_names_last_fold"] = chosen.get(3, [])[:200]
        res["settings"][f"fdr {q}"] = r
        P.add_rows([P.row("11e step 5 tsfresh", "features selected per fold", f"fdr {q}", f"fold {k + 1}", "count", len(v),
                          "", "runs/2026-10-24_11e/11e_step5_tsfresh.json") for k, v in chosen.items()])
        # the selected features alone (information: replacing the 135 inputs)
        y_, w_ = y, f["sample_weight"].to_numpy(float)
        alone = []
        for (lab, tr, va), k in zip(P.folds(f), range(4)):
            cs = chosen[k]
            if not cs:
                alone.append(None)
                continue
            from sklearn.metrics import roc_auc_score
            c = json.loads(json.dumps(P.CFG))
            c.pop("missing")                                     # not the 135-column layout
            s = P.fit_predict(X[cs].to_numpy(float)[tr], y_[tr], X[cs].to_numpy(float)[va], cfg=c)
            alone.append(float(roc_auc_score(y_[va], s)))
        res["settings"][f"fdr {q}"]["selected_alone_fold_aucs"] = alone
        P.add_rows([P.row("11e step 5 tsfresh", "selected tsfresh features alone (no 135 inputs)", f"fdr {q}", f"fold {k + 1}",
                          "auc", a, "information", "runs/2026-10-24_11e/11e_step5_tsfresh.json") for k, a in enumerate(alone)])
    P.save("11e_step5_tsfresh", res)
    t.done(info)


if __name__ == "__main__":
    main()
