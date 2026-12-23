"""Per-contest synthetic checks for tests/fixtures/synthetic_fit.py: build the object a contest's code builds for one setting and fit it on a tiny synthetic table (EXTENDED_GRIDS test a).

Every function returns ("ok", "") or ("skipped", reason); an exception is a real failure. Skips are written with their reason (docs/parameters/fit_check.csv), never silent.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from tests.fixtures.synthetic_fit import check_family, missing, shrink, synthetic_table

DET_UNITS = {"n_estimators": 3, "epochs": 1, "n_trees": 3, "window": 200, "iterations": 3}


def _shrink_det(p):
    out = shrink(p)
    if isinstance(out, dict):
        for k, v in DET_UNITS.items():
            if k in out and isinstance(out[k], (int, float)) and not isinstance(out[k], bool):
                out[k] = min(out[k], v)
    return out


def detector_views(n: int = 160, seed: int = 0):
    """RowViews of a synthetic table: the 135 inputs (5% missing), keys, and the daily-value tensor primed in the cache (so no data store is read)."""
    from ew.cases import features as F
    from ew.detectors.base import RowViews
    rng = np.random.RandomState(seed)
    x = rng.randn(n, len(F.FEATURE_COLS))
    x[rng.rand(*x.shape) < 0.05] = np.nan
    t = pd.DataFrame(x, columns=F.FEATURE_COLS)
    t["pc_key"] = [f"pc{i % 40}" for i in range(n)]
    t["ref_day"] = pd.Timestamp("2026-09-05")
    t["label"] = (rng.rand(n) < 0.1).astype(int)
    t["weight"] = 1.0
    daily = rng.randn(n, 43, len(F.METRICS))
    daily[rng.rand(*daily.shape) < 0.05] = np.nan
    cfg = {"span": 42, "sample_rows": 100, "autoencoder": {"learning_rate": 0.001, "batch_size": 32, "threads": 1},
           "deep_svdd": {"batch_size": 32, "learning_rate": 0.001, "validation_size": 0.1, "threads": 1}}
    return RowViews(t, cfg, {"daily42": daily}), t


def metric_detector(candidate: str, params: Dict[str, Any]) -> Tuple[str, str]:
    from ew.detectors.candidates import REQUIRES, registry
    why = missing(REQUIRES.get(candidate, ("sklearn",)))
    if why:
        return "skipped", why
    views, table = detector_views()
    det = registry()[candidate](_shrink_det(params))
    det.fit(views, 0)
    s = det.score(views)
    assert s.shape == (len(table),) and np.isfinite(s[~np.isnan(s)]).all() and (~np.isnan(s)).any()
    det.resolved_params()
    return "ok", ""


def log_views(n: int = 160, seed: int = 0):
    """RowViews with synthetic 7-day event-ID counts, daily totals, volume and Critical columns primed in the cache (no data store is read)."""
    from ew.detectors.base import RowViews
    rng = np.random.RandomState(seed)
    counts = rng.poisson(2.0, size=(n, 30)).astype(float)
    counts[rng.rand(n, 30) < 0.5] = 0.0
    has = rng.rand(n) < 0.9
    counts[~has] = np.nan
    t = pd.DataFrame({"pc_key": [f"pc{i % 40}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-05"), "end_day": 20000 + (np.arange(n) % 7), "label": (rng.rand(n) < 0.1).astype(int)})
    daily = rng.poisson(3.0, size=(n, 43)).astype(float)
    daily[~has] = np.nan
    cfg = {"count_window_days": 7, "rate_span": 42, "sample_rows": 100, "critical_column": "all_critical",
           "lstm": {"optimiser": "adam", "learning_rate": 0.003, "batch_size": 64, "windows": 500, "history_cap": 500, "top_guesses": 5, "seed": 42, "threads": 1, "device": "cpu"}}
    ev = rng.poisson(1.0, size=(n, 17)).astype(float)                      # STEP 3B: the d3_events columns and the 7 meaning-group columns (views `counts_ev`, `counts_grp`, `counts_ev_grp`)
    grp = rng.poisson(3.0, size=(n, 7)).astype(float)
    ev[~has], grp[~has] = np.nan, np.nan
    cache = {"counts": (counts, has), "counts_ev": (np.hstack([counts, ev]), has), "counts_grp": (np.hstack([counts, grp]), has), "counts_ev_grp": (np.hstack([counts, ev, grp]), has),
             "volume": (np.nansum(counts, axis=1), has), "critical": ((np.nan_to_num(counts[:, 0]) > 0).astype(float), has),
             "daily_counts_42_total": (daily, has), "daily_counts_42_critical": (daily, has)}
    return RowViews(t, cfg, cache), t


def seq_data(n_pcs: int = 40, seed: int = 0):
    from ew.detectors.log.seq import SeqData
    rng = np.random.RandomState(seed)
    rows = [(f"pc{p}", 19990 + d, int(rng.randint(0, 12))) for p in range(n_pcs) for d in range(0, 30)]
    return SeqData(pd.DataFrame(rows, columns=["pc_key", "day", "tid"]), history_cap=500, collapse=False)


def log_detector(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.detectors.candidates import REQUIRES, SEQUENCE, registry
    why = missing(REQUIRES.get(candidate, ("sklearn",)))
    if why:
        return "skipped", why
    views, table = log_views()
    p = _shrink_det(params)
    if candidate in ("lstm",):
        p.update({k: min(v, 16) for k, v in p.items() if k in ("embedding", "hidden")})
    det = registry()[candidate](p, seq_data()) if candidate in SEQUENCE else registry()[candidate](p)
    det.fit(views, 0)
    s = det.score(views)
    assert s.shape == (len(table),) and np.isfinite(s[~np.isnan(s)]).all()
    det.resolved_params()
    return "ok", ""


def fusion_check(candidate: str, params: Dict[str, Any]) -> Tuple[str, str]:
    from ew.fusion.base import FusionData
    from ew.fusion.contest import registry
    rng = np.random.RandomState(0)
    n = 200
    inputs = "top3" if candidate == "stacking" else params["inputs"]
    k = {"top1": 1, "top3": 3, "top5": 5}[inputs]
    y = (rng.rand(n) < 0.2).astype(int)
    y[:4] = 1
    y[4:8] = 0
    metric = rng.rand(n, k) + 0.5 * y[:, None]
    log = rng.rand(n, k) + 0.3 * y[:, None]
    log[rng.rand(n, k) < 0.1] = np.nan
    d = FusionData(pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-05")}), y, metric, log, [f"m{i}" for i in range(k)], [f"l{i}" for i in range(k)])
    comb = registry()[candidate]({kk: vv for kk, vv in _shrink_det(params).items() if kk != "inputs"})
    comb.fit(d, 0)
    s = comb.score(d)
    assert s.shape == (n,) and np.isfinite(s[~np.isnan(s)]).all() and (~np.isnan(s)).any()
    comb.resolved_params()
    return "ok", ""


# ------------------------------------------------------------------------------------------------ post-score contests
def calibration_check(params: Dict[str, Any]) -> Tuple[str, str]:
    from ew.predictor import calibration as CAL
    rng = np.random.RandomState(0)
    p_true = rng.beta(0.5, 6, 600)
    y = (rng.rand(600) < p_true).astype(int)
    s = np.clip(p_true ** 0.4, 1e-4, 1 - 1e-4)
    options = {k: v for k, v in params.items() if k != "method"}
    cal = CAL.make(params["method"], **options).fit(s[:400], y[:400])
    q = cal.transform(s[400:])
    assert q.shape == (200,) and np.isfinite(q).all() and (q >= -1e-9).all() and (q <= 1 + 1e-9).all()
    # edge values at the ends of the range
    edge = cal.transform(np.array([0.0, 1e-12, 0.5, 1 - 1e-12, 1.0]))
    assert np.isfinite(edge).all()
    return "ok", ""


def lists_check(params: Dict[str, Any]) -> Tuple[str, str]:
    from ew.predictor import lists as LI
    n = 240
    day = pd.to_datetime("2026-09-01") + pd.to_timedelta(np.arange(n) % 2, unit="D")
    y = np.zeros(n, int)
    lead = np.zeros(n)
    for i, lv in ((0, 0), (1, 5), (2, 10), (3, 0), (120, 3)):
        y[i], lead[i] = 1, lv
    opened = pd.Series(day) + pd.to_timedelta(lead, unit="D")
    opened[y == 0] = pd.NaT
    t = pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": day, "label": y, "ticket_opened": opened, "weight": 1.0, "known_problem": False, "score": np.linspace(1, 0, n)})
    m = LI.evaluate_design(t, t["score"], params["cadence"], int(params["size"]), int(params["horizon"]))
    assert m["alerts"] > 0
    return "ok", ""


def study_check(contest: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    """The reference model of a study fits; the frame-variant values are accepted by FrameSettings. The frame itself needs the data store (partial)."""
    from ew.cases import frame as FR
    spec = cfg["study"]["models"][params.get("model", "reference")]
    check_family(spec["family"], dict(spec["params"]))
    variant = {k: params[k] for k in cfg["study"].get("frame_variant", []) if k in params}
    if variant:
        s = FR.settings_from_variant(variant)
        assert all(getattr(s, k) == v for k, v in variant.items())
    if contest == "window":
        assert 0 < int(params["min_days"]) <= int(params["window_days"]), "minimum days cannot exceed the window"
    if contest == "gap":
        assert 0 < int(params["gap_days"]) < 60
    if contest == "learning_curve" and params.get("train_weeks"):
        assert int(params["train_weeks"]) >= 1
    return "partial", "model fitted and frame-variant values accepted; the frame itself is built from the data store (not available in a synthetic test)"


def addons_check(params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    import re
    from ew.core import config
    spec = cfg["study"]["models"][params["model"]]
    check_family(spec["family"], dict(spec["params"]))
    g = params["group"]
    known = set(config.load_section("frame")["addons"]["groups"]) | set(cfg["addons"].get("extra_groups") or {}) | {"profile_codes"}
    assert g in known or re.fullmatch(r"pool_top\d+", g), f"unknown add-on group {g}"
    return "partial", "model fitted and the group name checked; the group's columns are read from the data store (not available in a synthetic test)"


def extras_check(params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    kind = params["kind"]
    rng = np.random.RandomState(0)
    n, span = 80, 10
    y = (rng.rand(n) < 0.3).astype(int)
    y[:4] = 1
    y[4:8] = 0
    if kind == "survival_cox":
        why = missing(("lifelines",))
        if why:
            return "skipped", why
        from lifelines import CoxPHFitter
        df = pd.DataFrame(rng.randn(n, 5), columns=list("abcde"))
        df["T"], df["E"] = rng.randint(1, 15, n), y
        CoxPHFitter(penalizer=float(params["penalizer"])).fit(df, duration_col="T", event_col="E")
        return "ok", ""
    if kind == "survival_rsf":
        why = missing(("sksurv",))
        if why:
            return "skipped", why
        from sksurv.ensemble import RandomSurvivalForest
        from sksurv.util import Surv
        RandomSurvivalForest(n_estimators=3, min_samples_leaf=int(params["min_samples_leaf"]), random_state=0).fit(rng.randn(n, 5), Surv.from_arrays(y.astype(bool), rng.randint(1, 15, n).astype(float)))
        return "ok", ""
    if kind in ("cnn", "gru"):
        why = missing(("torch",))
        if why:
            return "skipped", why
        import torch
        from torch import nn
        c_in = 30
        x = torch.randn(n, span + 1, c_in)
        if kind == "cnn":
            c, k = int(params["channels"]), int(params["kernel"])
            net = nn.Sequential(nn.Conv1d(c_in, c, k, padding=k // 2), nn.ReLU(), nn.Conv1d(c, c, k, padding=k // 2), nn.ReLU(), nn.AdaptiveMaxPool1d(1))
            out = nn.Linear(c, 1)(net(x.transpose(1, 2)).squeeze(2))
        else:
            rnn = nn.GRU(c_in, int(params["hidden"]), num_layers=int(params["layers"]), batch_first=True)
            out = nn.Linear(int(params["hidden"]), 1)(rnn(x)[0][:, -1])
        assert out.shape == (n, 1)
        out.sum().backward() if out.requires_grad else None
        return "ok", ""
    if kind == "tsfresh":
        why = missing(("tsfresh",))
        if why:
            return "skipped", why
        from tsfresh import extract_features, select_features
        from tsfresh.feature_extraction import MinimalFCParameters
        df = pd.DataFrame({"id": np.repeat(np.arange(n), span + 1), "time": np.tile(np.arange(span + 1), n), "m": rng.randn(n * (span + 1))})
        f = extract_features(df, column_id="id", column_sort="time", default_fc_parameters=MinimalFCParameters(), n_jobs=0, disable_progressbar=True)
        select_features(f.fillna(0), pd.Series(y, index=f.index), fdr_level=float(params["fdr_level"]), n_jobs=0)
        return "ok", ""
    if kind == "per_group":
        spec = cfg["study"]["models"][params["model"]]
        check_family(spec["family"], dict(spec["params"]))
        return "partial", "the reference model fitted; the grouping column is read from the registry in the data store"
    raise AssertionError(f"unknown extras kind {kind}")


def issue_check(params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from ew.predictor import families
    spec = cfg["study"]["models"][params["model"]]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if spec["family"] in families.SCALED:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", families.make_classifier(spec["family"], shrink(dict(spec["params"])), 0)))
    m = Pipeline(steps)
    if params.get("profile_codes"):
        m = families.with_profile(m, "multiclass")
    x, _ = synthetic_table(150, 135 + (4 if params.get("profile_codes") else 0))
    lab = np.array(["a", "b", "c"])[np.arange(150) % 3]
    m.fit(x, lab)
    assert m.predict_proba(x).shape == (150, 3)
    return "ok", ""


# ------------------------------------------------------------------------------------------------ ticket side
class FakeStore:
    """Stands in for ew.explain.embed.EmbeddingStore: a fixed random unit vector per ticket number (clustered by the first character of the number)."""

    def get(self, numbers, fn):
        out = []
        for n in numbers:
            r = np.random.RandomState(abs(hash(("emb", str(n)[-3:]))) % (2 ** 31))
            v = r.randn(32) + 3 * np.random.RandomState(ord(str(n)[0])).randn(32)
            out.append(v / np.linalg.norm(v))
        return np.array(out, dtype=np.float32)


def text_tables(n_train: int = 90, n_valid: int = 45, seed: int = 0):
    from ew.cases import features as F
    rng = np.random.RandomState(seed)
    words = np.array(["disk", "slow", "crash", "boot", "driver", "battery", "update", "network", "memory", "login", "fan", "screen"])
    classes = np.array(["Disk cleanup", "Reboot", "Driver update", "Reimage"])

    def make(n, off):
        cls = rng.randint(0, 4, n)
        desc = [" ".join(rng.choice(words, 8)) + f" {classes[c].split()[0].lower()} " + " ".join(words[(c * 3 + np.arange(3)) % 12]) for c in cls]
        t = pd.DataFrame({"number": [f"{chr(65 + c)}{off + i:06d}" for i, c in enumerate(cls)], "short_description": [d.split()[0] + " " + d.split()[1] for d in desc], "description": desc,
                          "resolution": classes[cls], "label": (cls % 2).astype(int), "template": [f"t{i % 12}" for i in range(n)]})
        t["ticket_key"] = [f"tk{x}" for x in t["number"]]
        t["opened_at"] = pd.Timestamp("2026-09-01") + pd.to_timedelta(np.arange(n), unit="h")
        t["fixed_at"] = t["opened_at"] - pd.Timedelta(days=3)
        t["week"] = "2026-W36"
        t["ref_day"] = t["opened_at"].dt.normalize()
        t["nn_eligible"] = True
        t["has_telemetry"] = True
        t["assignment_group"] = ["g%d" % (i % 3) for i in range(n)]
        t["u_ci_class_name"] = "Laptop"
        t["parent_incident"] = ["INC1" if i % 5 == 0 else "" for i in range(n)]
        t["problem_id"] = ""
        x = rng.randn(n, len(F.FEATURE_COLS))
        t = pd.concat([t, pd.DataFrame(x, columns=F.FEATURE_COLS)], axis=1)
        return t
    tr, va = make(n_train, 1), make(n_valid, 5000)
    tr.attrs["n_templates"] = va.attrs["n_templates"] = 12
    return tr, va, list(classes)


def label_check(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.classifiers.label_text import LabelTextCandidate
    req = {"minilm_logistic": ("sklearn", "sentence_transformers"), "lightgbm": ("sklearn", "lightgbm")}.get(candidate, ("sklearn",))
    why = missing(req)
    if why:
        return "skipped", why
    tr, va, _ = text_tables()
    cand = LabelTextCandidate(candidate, 1, cfg, store=FakeStore())
    preds, m, res = cand.fit_score(tr, va, shrink(params), 0)
    assert len(preds) == len(va) and np.isfinite(preds["score"]).all()
    return "ok", ""


def fix_check(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.classifiers.fix_text import FixCandidate
    why = missing(("sklearn", "lightgbm") if candidate == "text_lightgbm" else ("sklearn",))
    if why:
        return "skipped", why
    tr, va, classes = text_tables()
    if candidate.endswith("_device_extra"):                    # STEP 3C 10f: the feature-set board reads the nine summaries of the 28 extra metrics (random numbers here)
        from ew.classifiers import fix_extra as FX
        cols = FX.columns_of(FX.metrics(FX.settings(cfg["tickets"])))
        rng = np.random.RandomState(1)
        tr = pd.concat([tr, pd.DataFrame(rng.randn(len(tr), len(cols)), columns=cols)], axis=1)
        va = pd.concat([va, pd.DataFrame(rng.randn(len(va), len(cols)), columns=cols)], axis=1)
    cand = FixCandidate(candidate, "x", 1, cfg, store=FakeStore())
    y = tr["resolution"].to_numpy()
    proba, resolved = cand.scores(tr, va, shrink(params), classes, y, 0)
    assert proba.shape == (len(va), len(classes)) and np.isfinite(proba).all()
    return "ok", ""


def retrieval_check(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.explain.retrieval import RetrievalCandidate
    tr, va, _ = text_tables()
    cand = RetrievalCandidate(candidate, "x", 1, cfg, store=FakeStore())
    preds, m, res = cand.fit_score(tr, va, params, 0)
    assert 0.0 <= m["mrr"] <= 1.0 and len(preds) == len(va)
    return "ok", ""


def duplicates_check(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.explain.duplicates import DuplicatesCandidate
    _, va, _ = text_tables()
    va = va.assign(label=0)
    cand = DuplicatesCandidate(candidate, "x", 1, cfg, store=FakeStore())
    preds, m, res = cand.fit_score(va.iloc[0:0], va, params, 0)
    assert "pair_f1" in m or "f1" in m or len(m) > 3
    return "ok", ""


def vector_check(candidate: str, params: Dict[str, Any]) -> Tuple[str, str]:
    why = missing(("hnswlib",))
    if why:
        return "skipped", why + "; faiss is not installed either, so the index study is 'not measured' (OQ-51)"
    import hnswlib
    rng = np.random.RandomState(0)
    x = rng.randn(300, 16).astype("float32")
    idx = hnswlib.Index(space="cosine", dim=16)
    idx.init_index(max_elements=300, M=int(params["m"]), ef_construction=int(params["ef_construct"]), random_seed=0)
    idx.add_items(x)
    idx.set_ef(int(params["search_ef"]) if params.get("search_ef") else 10)
    idx.knn_query(x[:5], k=3)
    return "ok", ""


def kg_data(seed: int = 0):
    from ew.cases import features as F
    from ew.core import config
    from ew.explain.kg.context import KGData
    rng = np.random.RandomState(seed)
    kcfg = config.load_contest_config("kg")["kg"]
    classes = ["Disk cleanup", "Reboot", "Driver update", "Other fix"]
    n_tr, n_va, n_rows = 90, 40, 300

    def cases(n, off):
        c = rng.randint(0, 3, n)
        return pd.DataFrame({"ticket_key": [f"k{off + i}" for i in range(n)], "pc_key": [f"p{off + i}" for i in range(n)], "opened_at": pd.Timestamp("2026-09-01"),
                             "issue_type": np.array(["Disk / Storage", "Crash / Freeze", "Boot / Power"])[c], "fix": np.array(classes)[c], "fix_class": np.array(classes)[c],
                             "title": [f"title {x}" for x in c], "text": [f"disk slow {classes[x]} crash" for x in c]})
    tc, va = cases(n_tr, 0), cases(n_va, 1000)
    rows = pd.DataFrame(rng.randn(n_rows, len(F.FEATURE_COLS)), columns=F.FEATURE_COLS)
    rows["pc_key"] = [f"p{i % 120}" for i in range(n_rows)]
    rows["label"] = (np.arange(n_rows) % 4 == 0).astype(int)
    rows["ref_day"] = pd.Timestamp("2026-09-01")
    case_rows = pd.DataFrame(rng.randn(n_tr, len(F.FEATURE_COLS)), columns=F.FEATURE_COLS)
    valid_rows = pd.DataFrame(rng.randn(n_va, len(F.FEATURE_COLS)), columns=F.FEATURE_COLS)
    fac = lambda n: [frozenset({f"model:m{rng.randint(4)}", f"os:o{rng.randint(2)}", f"drv:d{rng.randint(6)}"}) for _ in range(n)]
    return KGData(cfg=kcfg, classes=classes, train_cases=tc, valid=va, train_rows=rows, factors_train=fac(n_tr), factors_valid=fac(n_va), case_rows=case_rows, valid_rows=valid_rows)


def kg_check(candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    from ew.explain.kg import most_common, nearest_cases, pattern_fix, random_fix, tfidf_cases
    from ew.core import config
    ctx = kg_data()
    n = len(ctx.valid)
    pct = int(cfg["kg"]["symptom_percentile"])
    if candidate == "most_common_fix":
        p = most_common.scores(ctx, n)
    elif candidate == "random_fix":
        p = random_fix.scores(ctx, n, int(params["draw_seed"]))
    elif candidate == "graph_nearest_cases":
        p, _, _ = nearest_cases.scores(ctx, int(params["k"]), params["drop_factor"], pct)
    elif candidate == "graph_patterns":
        p, _ = pattern_fix.scores(ctx, int(params["percentile"]), int(params["min_support"]), params["scoring"])
    elif candidate == "tfidf_nearest_cases":
        p, _, _ = tfidf_cases.scores(ctx, int(params["k"]), config.load_contest_config("fix_classifier")["tickets"]["tfidf"])
    else:
        return "skipped", "uses the fix-classifier winner and the fix-ticket tables of the data store (no synthetic stand-in)"
    p = np.asarray(p, dtype=float)
    assert p.shape == (n, len(ctx.classes)) and np.isfinite(p).all()
    return "ok", ""



def triage_check(candidate: str, params: Dict[str, Any]) -> Tuple[str, str]:
    """STEP 3B: one way of fusing the ticket text score with the telemetry risk, fitted on 200 synthetic tickets and scored on 100 others."""
    from ew.triage import fusions as FU
    rng = np.random.RandomState(0)
    y = (rng.rand(300) < 0.4).astype(int)
    a = 1 / (1 + np.exp(-(2 * (y - 0.5) + rng.randn(300))))
    b = 1 / (1 + np.exp(-(0.6 * (y - 0.5) + rng.randn(300))))
    s = FU.build(candidate, params, 0).fit(a[:200], b[:200], y[:200]).score(a[200:], b[200:])
    assert np.isfinite(s).all() and len(s) == 100
    return "ok", ""


def dispatch(contest: str, candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    if contest == "ticket_triage":
        return triage_check(candidate, params)
    if contest in ("predictor", "macs", "a_plus_b"):
        p = {k: v for k, v in params.items() if k not in ("score_set", "part")}
        if contest == "a_plus_b":          # the A+B placeholders carry no model parameters: the real settings are B's winning setting, so a Tier 1 setting of the predictor stands in
            from ew.contest.grid import expand_grid
            from ew.core import config
            p = next(s.params for s in expand_grid(config.load_contest_config("predictor")) if s.candidate_name == candidate and s.tier == 1)
        st, why = check_family(candidate, p)
        if contest == "a_plus_b" and st == "ok":
            return "partial", "the family fitted; the detector-score columns are read from data/features/detector_scores (not available in a synthetic test)"
        return st, why
    if contest in ("issue_b", "issue_b2"):                  # one model per issue: the family with the grid's parameters (the issue only picks the label)
        return check_family(candidate, {k: v for k, v in params.items() if k != "issue"})
    if contest == "metric_detectors":
        return metric_detector(candidate, params)
    if contest == "fusion":
        return fusion_check(candidate, params)
    if contest == "calibration":
        return calibration_check(params)
    if contest == "lists":
        return lists_check(params)
    if contest in ("gap", "window", "learning_curve"):
        return study_check(contest, params, cfg)
    if contest == "addons":
        return addons_check(params, cfg)
    if contest == "extras":
        return extras_check(params, cfg)
    if contest == "issue_type":
        return issue_check(params, cfg)
    if contest == "label_classifier":
        return label_check(candidate, params, cfg)
    if contest == "fix_classifier":
        return fix_check(candidate, params, cfg)
    if contest == "retrieval":
        return retrieval_check(candidate, params, cfg)
    if contest == "duplicates":
        return duplicates_check(candidate, params, cfg)
    if contest == "vectordb":
        return vector_check(candidate, params)
    if contest == "kg":
        return kg_check(candidate, params, cfg)
    if contest == "variants":
        return "skipped", "no training: reads the saved predictions of the winners of predictor, a_plus_b and fusion"
    if contest in ("log_detectors", "seq_detectors"):
        return log_detector(candidate, params, cfg)
    return "skipped", f"no synthetic check written yet for {contest}"
