#!/usr/bin/env python3
"""Prompt 11e step 7: near misses together (fleet folds only).

A. The device profile group + the driver / app change group (versions) + step 6's names (the best OS-build flags and
   the best training-week ticket rates, as chosen in step 6) added together.
B. The event-log templates (system-event types, fleet_agg) + the event-details categories on the 15% sample PCs
   only (rows whose event-details group has data), against the 135 inputs on the same rows.
C. All extra groups together (the 14 fleet groups of data/features_v6, steps 2-4 and 6's inputs, and the columns of
   step 1 with no tested decision), with feature selection on the training weeks only: per fold, a Random Forest (v6
   settings) on the training rows with the 135 inputs + every extra input; extras ranked by impurity importance; the
   top k extras kept, k in {25, 50, 100, 200, all}. C2 adds step 5's tsfresh features (selected per fold as in step 5,
   fdr 0.05) to the candidate pool.
D. The columns of step 1 with no tested decision, as one group.
"""

import json
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402

SPAN = P.WINDOW["lookback"] - C.GAP
FEAT = ROOT / "data/features_v6"
KEY = ["host", "ref_date", "role"]


def group(f, g):
    x = pd.concat([pd.read_parquet(p) for p in sorted((FEAT / g).glob("*.parquet"))], ignore_index=True)
    x["ref_date"] = pd.to_datetime(x["ref_date"])
    x = x.drop(columns=["week"], errors="ignore").drop_duplicates(KEY)
    j = f[KEY].merge(x, on=KEY, how="left")
    cols = [c for c in x.columns if c not in KEY]
    v = j[cols].to_numpy(float)
    v[~np.isfinite(v) | (np.abs(v) > 1e30)] = np.nan
    return pd.DataFrame(v, columns=cols)


def untested_features(f):
    """Inputs for every step-1 column with no tested decision: numbers -> 9 summaries of the daily maximum; lists of
    names -> 9 summaries of the daily count of distinct names; free text -> 9 summaries of the daily count of
    non-empty values; categories -> code of the latest value in the window + distinct values in the window; dates or
    versions -> distinct values in the window."""
    unt = pd.read_csv(P.RUN / "step1_untested_columns.csv")
    unt = unt[~unt["table"].str.startswith("fleet_details")]
    hosts = set(f["host"])
    n = lambda c: ST._NUM.format(c=c)                                              # noqa: E731
    out = {}
    for (t, pull), g in unt.groupby(["table", "pull"]):
        cols = list(g["column"])
        kinds = dict(zip(g["column"], g["kind"]))
        key = ["host", "day"] if pull == "fleet_agg" else ["computer_name", "wk"] if pull == "fleet_users" else ["computer_name", "load_date"]
        sel = []
        for c in cols:
            k = kinds[c]
            if k == "number":
                sel.append(f"max({n('r.' + c)}) AS {c}__num")
            elif k == "list of names":
                sel.append(f"count(DISTINCT r.{c}) AS {c}__names")
            elif k == "free text":
                sel.append(f"count(*) FILTER (WHERE r.{c} IS NOT NULL AND trim(r.{c}) != '') AS {c}__text")
            else:                                                          # category, date or version
                sel.append(f"max(r.{c}) AS {c}__cat")
        weeks = [f"2026-W{w:02d}" for w in range(29, 40)]
        if pull == "fleet_users":
            d = _users(cols, sel, hosts, weeks)
        else:
            d = P.raw_daily(t, key + cols, ", ".join(sel), hosts, pull=pull, weeks=weeks,
                            keyed_by="host" if pull == "fleet_agg" else "computer_name")
        for c in cols:
            k = kinds[c]
            col = [x for x in d.columns if x.startswith(c + "__")][0]
            if k in ("number", "list of names", "free text"):
                dd = d[["host", "date", col]].copy()
                dd[col] = pd.to_numeric(dd[col], errors="coerce").astype("float32")
                st = F.TelemetryStore(dd, [col], set())
                x, _ = F.feature_matrix(st, f["host"].tolist(), f["end_day"].tolist(), SPAN)
                for i, s in enumerate(C.STATS):
                    out[f"untested__{t}__{col}__{s}"] = x[:, i]
            else:
                dd = d[["host", "date", col]].dropna()
                q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].to_numpy(),
                                  "day": pd.to_datetime([F.from_day(x) for x in f["end_day"]]).astype("datetime64[ns]")})
                dd = dd.rename(columns={"date": "day"}).sort_values("day")
                dd["day"] = dd["day"].astype("datetime64[ns]")
                m = pd.merge_asof(q.sort_values("day"), dd, on="day", by="host", direction="backward",
                                  tolerance=pd.Timedelta(days=SPAN)).sort_values("i")
                out[f"untested__{t}__{col}__latest_code"] = [np.nan if pd.isna(v) else float(zlib.crc32(str(v).strip().lower().encode()))
                                                             for v in m[col]]
                w = dd.merge(q, on="host")
                w = w[(w["day_x"] <= w["day_y"]) & (w["day_x"] > w["day_y"] - pd.Timedelta(days=SPAN))] \
                    if "day_x" in w else w
                nd = w.groupby("i")[col].nunique() if len(w) else pd.Series(dtype=float)
                out[f"untested__{t}__{col}__distinct_in_window"] = pd.Series(np.arange(len(f))).map(nd).to_numpy(float)
        P.log("untested features:", t, pull, cols)
    return pd.DataFrame(out)


def _users(cols, sel, hosts, weeks):
    import duckdb
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB"})
    P.raw_daily("device_daily_detail", ["computer_name", "load_date"], "count(*) AS n", set(list(hosts)[:1]))  # name map
    nk = P._CACHE["nk"]
    con.register("K", nk[nk["pc_key"].isin(hosts)].reset_index(drop=True))
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in ["computer_name", "wk"] + cols)
    parts = []
    for wk in weeks:
        fp = ROOT / f"data/raw/orion/device_user_weekly/{wk}/fleet_users.jsonl.gz"
        if fp.exists():
            # a weekly row describes Mon-Sun: it is dated by its LAST day (Sunday), so a window only sees weeks complete by
            # its end (run 1 dated it by Monday, which let a window see days after its end: a leak, see DECISIONS)
            parts.append(con.execute(f"""SELECT K.pc_key AS host, CAST(strptime(r.wk || '-7', '%G-W%V-%u') AS DATE) AS date,
                {', '.join(sel)} FROM read_json('{fp}', format='newline_delimited', columns={{{spec}}}, ignore_errors=true) r
                JOIN K ON lower(trim(r.computer_name)) = K.n GROUP BY 1, 2""").df())
    d = pd.concat(parts, ignore_index=True)
    d["date"] = pd.to_datetime(d["date"])
    return d


def importance_select(f, X, k, per_fold=None):
    """extra_fn: per fold, the static extras X + the fold's training-only extras (per_fold(tr)), ranked by the impurity
    importance of a v6 Random Forest on the training rows; the top k kept."""
    x0 = f[C.FEATURE_COLS].to_numpy(float)
    y = f["label_hw"].to_numpy(int)
    cache = {}

    def extra(tr):
        key = int(tr.sum())
        Xf = X if per_fold is None else np.column_stack([X, per_fold(tr)])
        if key not in cache:
            from sklearn.ensemble import RandomForestClassifier
            from sklearn.impute import SimpleImputer
            xx = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x0, Xf])[tr])
            rf = RandomForestClassifier(n_estimators=400, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                        n_jobs=-1, random_state=P.SEED).fit(xx, y[tr])
            cache[key] = np.argsort(-rf.feature_importances_[x0.shape[1]:])
        order = cache[key]
        return Xf[:, order if k == "all" else order[:k]]
    return extra, cache


def part_abd(f, G, b, n_os, cut, m_, S6, only_d=False):
    res = {}
    if only_d:
        return part_d(f)
    ta = P.Timer("11e step 7A near misses together")
    stat = np.column_stack([G["profile"].to_numpy(float), G["versions"].to_numpy(float)])

    def extra_a(tr):
        top = pd.Series(b[tr]).dropna().value_counts().head(n_os).index
        osf = np.column_stack([(b == v).astype(float) for v in top])
        return np.column_stack([stat, osf, S6.rates(f, tr, cut, m_)])
    res["A"] = P.contest_folds(f, extra_a, "profile+versions+names", "11e step 7 near misses",
                               f"profile + versions groups + OS-build flags (top {n_os}) + ticket rates (cut {cut}, m {m_})")
    ta.done()
    tb = P.Timer("11e step 7B event-log on the 15% sample")
    hd = G["health_event_details"]["health_event_details__has_data"].fillna(0).to_numpy() == 1
    ev = np.column_stack([G["eventlog"].to_numpy(float), G["health_event_details"].to_numpy(float)])
    res["B"] = P.contest(f, ev, "eventlog_on_sample", "11e step 7 near misses",
                         "event-log templates + event-details categories, 15% sample PCs only", rows_mask=hd)
    res["B"]["sample_rows"] = int(hd.sum())
    tb.done()
    res.update(part_d(f))
    return res


def part_d(f):
    res = {}
    td = P.Timer("11e step 7D untested columns")
    U = untested_features(f)
    U.to_parquet(P.RUN / "step7_untested_features.parquet", index=False)
    res["D"] = P.contest(f, U.to_numpy(float), "untested_columns", "11e step 7 near misses",
                         f"the {U.shape[1]} inputs built from step 1's columns with no tested decision")
    res["D"]["inputs"] = list(U.columns)
    tabs = sorted({c.split("__")[1] for c in U.columns})
    for tname in tabs:                                       # which source table carries the gain
        cols = [c for c in U.columns if c.split("__")[1] == tname]
        res[f"D by table: {tname}"] = P.contest(f, U[cols].to_numpy(float), f"untested_{tname}", "11e step 7 near misses",
                                                f"untested columns of {tname} only ({len(cols)} inputs)")
    td.done()
    return res


def main():
    t = P.Timer("11e step 7 near misses")
    f = P.base_frame()
    P.baseline(f)
    res = {}
    groups = sorted(p.name for p in FEAT.iterdir() if p.is_dir())
    G = {g: group(f, g) for g in groups}
    # step 6 bests (from their results)
    s6 = json.loads((P.RUN / "11e_step6_names.json").read_text())
    s6r = json.loads((P.RUN / "11e_step6_names_rates_crossfit.json").read_text())
    best_os = max((k for k in s6 if k.startswith("os builds")), key=lambda k: s6[k]["mean_gain"])
    best_rate = max((k for k in s6r if k.startswith("rates")), key=lambda k: s6r[k]["mean_gain"])
    n_os = int(best_os.split()[-1])
    cut, m_ = int(best_rate.split()[2]), int(best_rate.split()[4])
    import p11e_step6_names as S6
    b = S6.os_builds(f)
    res["step6_bests_used"] = {"os_builds": best_os, "rates": best_rate}
    c2_only = "--c2-only" in sys.argv
    dc = "--dc" in sys.argv
    out_name = "11e_step7_near_misses" + ("_C2" if c2_only else "")
    if dc:
        r1 = json.loads((P.RUN / "11e_step7_AB_run1.json").read_text())
        res.update({k: r1[k] for k in ("A", "B")})
        res.update(part_abd(f, G, b, n_os, cut, m_, S6, only_d=True))
    elif not c2_only:
        res.update(part_abd(f, G, b, n_os, cut, m_, S6))
    else:
        res["D"] = {"note": "see 11e_step7_near_misses.json"}
    U = pd.read_parquet(P.RUN / "step7_untested_features.parquet")
    # C. all extra groups together with selection on the training weeks
    if not c2_only:
        tc = P.Timer("11e step 7C all extras with selection")
    pieces = [G[g].add_prefix("") for g in groups]
    x2 = [F.feature_matrix(P.store(), f["host"].tolist(), f["end_day"].tolist(), k)[0] for k in (3, 7, 14)]
    pool = pd.concat(pieces + [pd.DataFrame(np.column_stack(x2)).add_prefix("recent_"), U], axis=1)
    import p11e_steps234 as S234
    Xpool = pool.to_numpy(float)
    Xpool[~np.isfinite(Xpool)] = np.nan
    ratios_p = P.RUN / "step7_ratio_inputs.npy"
    if not ratios_p.exists():
        np.save(ratios_p, S234.ratio_matrix(f)[0])
    Xpool = np.column_stack([Xpool, np.load(ratios_p)])
    zfn = S234.z_extra(f, 20)                                      # step 3's best minimum (20 rows)

    def per_fold(tr):                                              # training-weeks-only inputs of steps 3 and 6
        top = pd.Series(b[tr]).dropna().value_counts().head(n_os).index
        osf = np.column_stack([(b == v).astype(float) for v in top])
        return np.column_stack([zfn(tr), S6.rates(f, tr, cut, m_), osf])
    res["C_pool_inputs"] = int(Xpool.shape[1]) + 30 + 4 + n_os
    for k in (() if c2_only else (25, 50, 100, 200, "all")):
        fn, cache = importance_select(f, Xpool, k, per_fold)
        res[f"C top {k}"] = P.contest_folds(f, fn, f"all_extras_top{k}", "11e step 7 near misses",
                                            f"all extra groups + steps 2-4, 6 inputs + untested columns "
                                            f"({res['C_pool_inputs']} inputs), top {k} by training-week importance")
    if not c2_only:
        tc.done()
    # C2 with tsfresh's per-fold selection added to the pool
    ts_dir = P.RUN / "step5_tsfresh"
    if c2_only and (P.RUN / "11e_step5_tsfresh.json").exists():
        t2 = P.Timer("11e step 7C2 all extras + tsfresh with selection")
        Xt = pd.concat([pd.read_parquet(p) for p in sorted(ts_dir.glob("chunk_*.parquet"))]).sort_index().reindex(range(len(f)))
        keep = [c for c in Xt.columns if Xt[c].notna().any() and Xt[c].nunique(dropna=True) > 1]
        Xt = Xt[keep]
        y = f["label_hw"].to_numpy(int)
        ts_cache = {}

        def per_fold2(tr):                         # tsfresh selection redone on this fold's training rows (fdr 0.05)
            key = int(tr.sum())
            if key not in ts_cache:
                import warnings
                from tsfresh import select_features
                Xtr = Xt[tr].copy()
                Xtr = Xtr.fillna(Xtr.median())
                Xtr = Xtr.loc[:, Xtr.notna().all() & (Xtr.nunique() > 1)]   # empty / constant in these training rows: out
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    ts_cache[key] = list(select_features(Xtr, pd.Series(y[tr], index=Xtr.index), fdr_level=0.05,
                                                         n_jobs=10).columns)
            return np.column_stack([per_fold(tr), Xt[ts_cache[key]].to_numpy(float)])
        for k in (25, 50, 100, 200, "all"):
            fn, _ = importance_select(f, Xpool, k, per_fold2)
            res[f"C2 top {k}"] = P.contest_folds(f, fn, f"all_extras_tsfresh_top{k}", "11e step 7 near misses",
                                                 f"C pool + tsfresh features selected per fold (fdr 0.05), top {k} by training-week importance")
        res["C2_tsfresh_selected_per_fold"] = {k: len(v) for k, v in ts_cache.items()}
        t2.done()
    P.save(out_name, res)
    t.done()


if __name__ == "__main__":
    main()
