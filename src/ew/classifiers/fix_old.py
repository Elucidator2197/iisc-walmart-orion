"""The earlier fix study ("Study 7", root-cause memory, v4 and v5) as candidates of the fix-classifier contest (PLAN 8.2: "the rest of the 1,933-setting v4 study").

The earlier study (`_archive/old_src/orion_ew/selection/root_cause.py`, `explain/memory.py`; results in docs/build_log/FIX_EARLIER_RESULTS.md) compared, on three boards,
  C   telemetry only, every root cause        15 similarity measures x k x vote weighting, 24 telemetry classifiers, each also blended with the class prior (0.2, 0.4, 0.6)
  Cd  the same, device-scope causes only      the causes a device-health alert can lead to (`tickets.old_study.device_scope`)
  B   text + telemetry                        TF-IDF cosine retrieval, 11 text classifiers, 66 hybrid similarities, 9 late fusions, 4 early fusions, stacking (+ the C methods)
Here they are candidates of the same contest, scored on the same validation tickets as every other candidate (the R1 case tickets of the fold week with a known fix, all of which
carry the 135 inputs). Names (the YAML `candidates`):
  tel_similarity_knn   one of 15 similarity measures on the standardised telemetry, k nearest past tickets vote (uniform or by similarity), optional prior blend
  tel_class_prior, tel_gaussian_nb, tel_logistic, tel_random_forest, tel_extra_trees, tel_hist_gb     telemetry classifiers, optional prior blend
  text_cosine_knn      TF-IDF cosine retrieval on the ticket text, k nearest vote
  hybrid_tfidf_telemetry   alpha x text similarity + (1 - alpha) x min-max scaled telemetry similarity, k nearest vote
  late_fusion          w x text logistic regression + (1 - w) x telemetry random forest (probabilities)
  early_fusion         SVD of the TF-IDF + standardised telemetry, one logistic regression or boosted-tree model
  stacking             logistic regression over out-of-fold text and telemetry probabilities
A name ending in `_device_extra` is a method of the earlier feature-set study (ew.classifiers.fix_extra): its `feature_set` setting names the inputs (the 135 core inputs and / or the
28 extra Orion metrics), it trains and scores on device-scope classes and on the case tickets that have extra data in their window, in a family of its own.
A name ending in `_device` is the same method on the device-scope board: training and validation tickets of device-scope fix classes only (fit_score of FixCandidate); it has its
own family, so screening and the finalist rule never compare two different sets of validation tickets, and decide_fix reports it beside the all-cause winner, never instead of it.
All of these use the telemetry pool (the training tickets that carry the 135 inputs: `has_telemetry`), the earlier "memory"; their fits are cached inside the process by the
content of the pool, so the four prior blends and the k / weighting variants of one measure fit it once. Every random choice takes the job seed. Constants that were fixed in the
earlier code (trees, NCA iterations, TF-IDF) are in `tickets.old_study` of configs/contests/fix_classifier.yaml.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import NeighborhoodComponentsAnalysis
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ew.cases import features as F
from ew.classifiers import fix_text as FT
from ew.classifiers import tickets as T
from ew.contest.candidate import Skip

DEVICE_SUFFIX = "_device"
EXTRA_SUFFIX = "_device_extra"
SIMILARITY = "tel_similarity_knn"
TEL_CLASSIFIERS = ("tel_class_prior", "tel_gaussian_nb", "tel_logistic", "tel_random_forest", "tel_extra_trees", "tel_hist_gb")
TEXT_SIDE = ("text_cosine_knn", "hybrid_tfidf_telemetry", "late_fusion", "early_fusion", "stacking")
BASE_NAMES = (SIMILARITY,) + TEL_CLASSIFIERS + TEXT_SIDE
FEATURE_SET_METHODS = (SIMILARITY, "tel_class_prior", "tel_logistic", "tel_random_forest", "tel_hist_gb")      # FS_PANEL of the earlier study: 5 retrieval measures, 4 classifiers
OLD_NAMES = (BASE_NAMES + tuple(n + DEVICE_SUFFIX for n in (SIMILARITY,) + TEL_CLASSIFIERS)       # the device board holds the telemetry-only methods (as the earlier board Cd did)
             + tuple(n + EXTRA_SUFFIX for n in FEATURE_SET_METHODS))
CACHE_SIZE = 12
_CACHE: "OrderedDict[tuple, Any]" = OrderedDict()


def base_name(name: str) -> str:
    for suffix in (EXTRA_SUFFIX, DEVICE_SUFFIX):
        if name.endswith(suffix):
            return name[:-len(suffix)]
    return name


def is_old(name: str) -> bool:
    return name in OLD_NAMES


def scope_of(name: str) -> str:
    return "device_extra" if name.endswith(EXTRA_SUFFIX) else "device" if name.endswith(DEVICE_SUFFIX) else "all"


def cached(key: tuple, build: Callable[[], Any]) -> Any:
    """Bounded in-process cache (least recently used): the same fit is never repeated for the settings that only differ in k, weighting or prior blend."""
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    value = build()
    _CACHE[key] = value
    while len(_CACHE) > CACHE_SIZE:
        _CACHE.popitem(last=False)
    return value


def signature(*parts: Any) -> str:
    """Short hash of the content of arrays and lists: the cache key of a pool."""
    h = hashlib.sha1()
    for p in parts:
        a = np.asarray(p)
        h.update(str(a.shape).encode())
        h.update(np.nan_to_num(a.astype(float)).tobytes() if a.dtype.kind == "f" else "\x1f".join(map(str, a.ravel())).encode())
        h.update(b"|")
    return h.hexdigest()[:20]


class Pool:
    """The telemetry pool of one job: the training tickets that carry the 135 inputs, their fix classes and the validation inputs."""

    def __init__(self, train: pd.DataFrame, valid: pd.DataFrame, y: np.ndarray, classes: List[str], columns: List[str] = None):
        columns = list(columns) if columns is not None else list(F.FEATURE_COLS)
        mask = train["has_telemetry"].to_numpy(dtype=bool)
        self.rows = train[mask].reset_index(drop=True)
        self.valid = valid.reset_index(drop=True)
        self.y = np.asarray(y)[mask]
        self.classes = list(classes)
        self.columns = columns
        self.x = self.rows[columns].to_numpy(dtype=float)
        self.xq = self.valid[columns].to_numpy(dtype=float)
        if len(self.y) < 3 or len(set(self.y)) < 2:
            raise Skip(f"not judged: the telemetry pool holds {len(self.y)} training ticket(s) of {len(set(self.y))} fix class(es); at least 3 tickets of 2 classes are needed")
        self.sig = signature(self.rows["ticket_key"].to_numpy(), self.y, self.x)
        self.qsig = signature(self.valid["ticket_key"].to_numpy(), self.xq)
        counts = pd.Series(self.y).value_counts(normalize=True)
        self.prior = counts.reindex(self.classes).fillna(0.0).to_numpy()

    def text(self, frame: pd.DataFrame) -> pd.Series:
        return T.model_text(frame)


class Prep:
    """Median-impute and standardise the telemetry with the pool alone (the earlier Prep)."""

    def fit(self, x: np.ndarray) -> "Prep":
        self.imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(x)
        self.sc = StandardScaler().fit(self.imp.transform(x))
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        return np.nan_to_num(self.sc.transform(self.imp.transform(x)))


def _cos(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    an = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    bn = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    return an @ bn.T


def _pair_sim(q: np.ndarray, m: np.ndarray, metric: str) -> np.ndarray:
    if metric == "cosine":
        return _cos(q, m)
    return 1.0 / (1.0 + cdist(q, m, metric="cityblock" if metric == "manhattan" else "euclidean"))


def _forest(oc: Dict[str, Any], key: str, leaf: int, seed: int) -> RandomForestClassifier:
    return RandomForestClassifier(n_estimators=int(oc[key]), min_samples_leaf=leaf, class_weight="balanced", n_jobs=-1, random_state=seed)


def telemetry_similarity(spec: Dict[str, Any], pool: Pool, seed: int, oc: Dict[str, Any]) -> np.ndarray:
    """[n_valid x n_pool] similarity (higher = closer) of the validation tickets to the pool tickets, for one of the 15 measures. `spec`: sim and pct / n / leaf."""
    kind = spec["sim"]
    key = ("sim", kind, spec.get("pct"), spec.get("n"), spec.get("leaf"), seed, pool.sig, pool.qsig)

    def build() -> np.ndarray:
        if kind == "jaccard":
            from ew.explain.kg import symptoms as SY
            fp, fq = pd.DataFrame(pool.x, columns=pool.columns), pd.DataFrame(pool.xq, columns=pool.columns)
            cuts = SY.cutoffs(fp, float(spec["pct"]))
            m, q = SY.symptom_flags(fp, cuts).to_numpy(dtype=float), SY.symptom_flags(fq, cuts).to_numpy(dtype=float)
            inter = q @ m.T
            union = q.sum(1, keepdims=True) + m.sum(1)[None, :] - inter
            return np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0)
        prep = Prep().fit(pool.x)
        z, zq = prep.transform(pool.x), prep.transform(pool.xq)
        if kind in ("euclidean", "manhattan", "cosine"):
            return _pair_sim(zq, z, kind)
        if kind == "pca":
            pca = PCA(n_components=min(int(spec["n"]), z.shape[1], len(z) - 1), whiten=True, random_state=seed)
            m = pca.fit_transform(z)
            return _pair_sim(pca.transform(zq), m, "euclidean")
        if kind == "importance":
            rf = _forest(oc, "importance_trees", 5, seed).fit(z, pool.y)
            w = np.sqrt(rf.feature_importances_ * len(rf.feature_importances_))
            return _pair_sim(zq * w, z * w, "euclidean")
        if kind == "nca":
            nca = NeighborhoodComponentsAnalysis(n_components=min(int(spec["n"]), z.shape[1]), max_iter=int(oc["nca_max_iter"]), random_state=seed)
            m = nca.fit_transform(z, pool.y)
            return _pair_sim(nca.transform(zq), m, "euclidean")
        if kind == "rf":
            rf = _forest(oc, "proximity_trees", int(spec["leaf"]), seed).fit(z, pool.y)
            enc = OneHotEncoder(handle_unknown="ignore").fit(rf.apply(z))
            return np.asarray((enc.transform(rf.apply(zq)) @ enc.transform(rf.apply(z)).T).todense()) / rf.n_estimators
        raise ValueError(f"unknown similarity '{kind}'")
    return cached(key, build)


def _tfidf(oc: Dict[str, Any]) -> TfidfVectorizer:
    tf = dict(oc["tfidf"])
    tf["ngram_range"] = tuple(tf["ngram_range"])
    return TfidfVectorizer(**tf)


def text_similarity(pool: Pool, oc: Dict[str, Any]) -> np.ndarray:
    """TF-IDF cosine of the validation tickets to the pool tickets."""
    def build() -> np.ndarray:
        vec = _tfidf(oc)
        m = vec.fit_transform(pool.text(pool.rows))
        return np.asarray((vec.transform(pool.text(pool.valid)) @ m.T).todense())
    return cached(("textsim", pool.sig, pool.qsig), build)


# ---------------------------------------------------------------------------------------------------------------------------------------- classifiers
def _clean(p: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(p)
    if out.get("class_weight") == "none":
        out["class_weight"] = None
    return out


def _tel_model(name: str, p: Dict[str, Any], oc: Dict[str, Any], seed: int):
    p = _clean(p)
    if name == "tel_class_prior":
        return DummyClassifier(strategy="prior")
    if name == "tel_gaussian_nb":
        return GaussianNB()
    if name == "tel_logistic":
        return LogisticRegression(max_iter=3000, C=float(p["C"]), class_weight=p["class_weight"])
    if name == "tel_random_forest":
        return RandomForestClassifier(n_estimators=int(oc["forest_trees"]), n_jobs=-1, random_state=seed, min_samples_leaf=int(p["min_samples_leaf"]), class_weight=p["class_weight"],
                                      max_depth=p["max_depth"])
    if name == "tel_extra_trees":
        return ExtraTreesClassifier(n_estimators=int(oc["forest_trees"]), n_jobs=-1, random_state=seed, min_samples_leaf=int(p["min_samples_leaf"]), class_weight=p["class_weight"])
    if name == "tel_hist_gb":
        return HistGradientBoostingClassifier(random_state=seed, learning_rate=float(p["learning_rate"]), max_depth=p["max_depth"])
    raise ValueError(name)


MODEL_KEYS = ("C", "class_weight", "min_samples_leaf", "max_depth", "learning_rate")


def telemetry_proba(name: str, params: Dict[str, Any], pool: Pool, seed: int, oc: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Class probabilities of a telemetry classifier fitted on the pool (columns in the order of pool.classes) and the library values it settled on."""
    p = {k: params[k] for k in MODEL_KEYS if k in params}
    key = ("tel", name, tuple(sorted((k, str(v)) for k, v in p.items())), seed, tuple(pool.classes), pool.sig, pool.qsig)

    def build():
        prep = Prep().fit(pool.x)
        model = _tel_model(name, p, oc, seed).fit(prep.transform(pool.x), pool.y)
        return FT.align(model.predict_proba(prep.transform(pool.xq)), model.classes_, pool.classes), _library_values(model)
    return cached(key, build)


def _library_values(model: Any) -> Dict[str, Any]:
    from ew.predictor.families import plain_params
    return plain_params(model)


def text_logistic_proba(pool: Pool, oc: Dict[str, Any], seed: int, rows: pd.DataFrame = None, y: np.ndarray = None, query: pd.DataFrame = None) -> np.ndarray:
    """Probabilities of the earlier text model (TF-IDF + logistic regression, C and class weight from `tickets.old_study.late_text`) fitted on `rows` (the pool by default)."""
    rows = pool.rows if rows is None else rows
    y = pool.y if y is None else y
    query = pool.valid if query is None else query
    lt = oc["late_text"]
    vec = _tfidf(oc)
    model = LogisticRegression(max_iter=3000, C=float(lt["C"]), class_weight=_clean({"class_weight": lt["class_weight"]})["class_weight"]).fit(vec.fit_transform(pool.text(rows)), y)
    return FT.align(model.predict_proba(vec.transform(pool.text(query))), model.classes_, pool.classes)


def late_telemetry_proba(pool: Pool, oc: Dict[str, Any], seed: int, x: np.ndarray = None, y: np.ndarray = None, xq: np.ndarray = None) -> np.ndarray:
    """Probabilities of the telemetry random forest of the late fusion and the stacking (`tickets.old_study.late_forest`)."""
    x = pool.x if x is None else x
    y = pool.y if y is None else y
    xq = pool.xq if xq is None else xq
    lf = _clean(dict(oc["late_forest"]))
    prep = Prep().fit(x)
    model = RandomForestClassifier(n_estimators=int(oc["forest_trees"]), n_jobs=-1, random_state=seed, min_samples_leaf=int(lf["min_samples_leaf"]), class_weight=lf["class_weight"],
                                   max_depth=lf["max_depth"]).fit(prep.transform(x), y)
    return FT.align(model.predict_proba(prep.transform(xq)), model.classes_, pool.classes)


def early_fusion_proba(pool: Pool, params: Dict[str, Any], oc: Dict[str, Any], seed: int) -> np.ndarray:
    vec = _tfidf(oc)
    t = vec.fit_transform(pool.text(pool.rows))
    svd = TruncatedSVD(n_components=min(int(params["dims"]), t.shape[1] - 1), random_state=seed).fit(t)
    prep = Prep().fit(pool.x)
    z = np.hstack([svd.transform(t), prep.transform(pool.x)])
    zq = np.hstack([svd.transform(vec.transform(pool.text(pool.valid))), prep.transform(pool.xq)])
    if params["model"] == "LogReg":
        model = LogisticRegression(max_iter=3000, C=1.0, class_weight="balanced")
    else:
        model = HistGradientBoostingClassifier(random_state=seed)
    model.fit(z, pool.y)
    return FT.align(model.predict_proba(zq), model.classes_, pool.classes)


def stacking_proba(pool: Pool, oc: Dict[str, Any], seed: int) -> np.ndarray:
    """Logistic regression over the out-of-fold probabilities of the text model and the telemetry forest (the earlier Stacking)."""
    n_cls = len(pool.classes)
    z = np.zeros((len(pool.y), 2 * n_cls))
    n_splits = max(2, min(5, int(pd.Series(pool.y).value_counts().min())))
    for tr, te in StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed).split(pool.x, pool.y):
        z[te] = np.hstack([text_logistic_proba(pool, oc, seed, rows=pool.rows.iloc[tr], y=pool.y[tr], query=pool.rows.iloc[te]),
                           late_telemetry_proba(pool, oc, seed, x=pool.x[tr], y=pool.y[tr], xq=pool.x[te])])
    meta = LogisticRegression(max_iter=3000, C=1.0).fit(z, pool.y)
    zq = np.hstack([text_logistic_proba(pool, oc, seed), late_telemetry_proba(pool, oc, seed)])
    return FT.align(meta.predict_proba(zq), meta.classes_, pool.classes)


# ---------------------------------------------------------------------------------------------------------------------------------------- the entry point
SPEC_KEYS = ("pct", "n", "leaf")


def scores(cand: Any, name: str, train: pd.DataFrame, valid: pd.DataFrame, params: Dict[str, Any], classes: List[str], y: np.ndarray, seed: int) -> Tuple[np.ndarray, Dict[str, Any]]:
    """(class scores [n_valid, n_classes], resolved values) of one candidate of the earlier study; `y` are the training fix classes (rows of `train`)."""
    oc = cand.t["old_study"]
    base = base_name(name)
    fs = params.get("feature_set")
    if scope_of(name) == "device_extra":
        from ew.classifiers import fix_extra as FX
        pool = Pool(train, valid, y, classes, FX.input_columns(fs or "base", FX.settings(cand.t)))
    else:
        pool = Pool(train, valid, y, classes)
    resolved: Dict[str, Any] = {"pool_tickets": int(len(pool.y)), "pool_classes": int(len(set(pool.y))), "classes_scored": int(len(classes)), "scope": scope_of(name)}
    if scope_of(name) == "device_extra":
        resolved.update({"feature_set": fs or "base", "n_inputs": int(len(pool.columns))})
    if base == SIMILARITY:
        spec = {"sim": params["sim"], **{k: params[k] for k in SPEC_KEYS if k in params}}
        sim = telemetry_similarity(spec, pool, seed, oc)
        proba = FT.vote(sim, pool.y, classes, int(params["k"]), params["weighting"])
        resolved.update({"measure": params["sim"], "forest_trees": int(oc["importance_trees"]) if params["sim"] == "importance" else int(oc["proximity_trees"]) if params["sim"] == "rf" else 0,
                         "nca_max_iter": int(oc["nca_max_iter"]) if params["sim"] == "nca" else 0, "k_used": min(int(params["k"]), len(pool.y))})
    elif base in TEL_CLASSIFIERS:
        proba, lib = telemetry_proba(base, params, pool, seed, oc)
        resolved.update({"library": lib})
    elif base == "text_cosine_knn":
        proba = FT.vote(text_similarity(pool, oc), pool.y, classes, int(params["k"]), params["weighting"])
        resolved.update({"tfidf": {k: str(v) for k, v in oc["tfidf"].items()}, "k_used": min(int(params["k"]), len(pool.y))})
    elif base == "hybrid_tfidf_telemetry":
        spec = {"sim": params["sim"], **{k: params[k] for k in SPEC_KEYS if k in params}}
        tel = telemetry_similarity(spec, pool, seed, oc)
        tel = (tel - tel.min(1, keepdims=True)) / np.maximum(np.ptp(tel, axis=1, keepdims=True), 1e-9)
        a = float(params["alpha"])
        proba = FT.vote(a * text_similarity(pool, oc) + (1 - a) * tel, pool.y, classes, int(params["k"]), "similarity")
        resolved.update({"weighting": "similarity", "tfidf": {k: str(v) for k, v in oc["tfidf"].items()}, "k_used": min(int(params["k"]), len(pool.y))})
    elif base == "late_fusion":
        w = float(params["w"])
        proba = w * text_logistic_proba(pool, oc, seed) + (1 - w) * late_telemetry_proba(pool, oc, seed)
        resolved.update({"text_model": dict(oc["late_text"]), "telemetry_model": dict(oc["late_forest"]), "forest_trees": int(oc["forest_trees"])})
    elif base == "early_fusion":
        proba = early_fusion_proba(pool, params, oc, seed)
        resolved.update({"tfidf": {k: str(v) for k, v in oc["tfidf"].items()}, "svd_dims": int(params["dims"])})
    elif base == "stacking":
        proba = stacking_proba(pool, oc, seed)
        resolved.update({"text_model": dict(oc["late_text"]), "telemetry_model": dict(oc["late_forest"]), "forest_trees": int(oc["forest_trees"]), "meta": "logistic regression C 1"})
    else:
        raise ValueError(f"unknown candidate '{name}'")
    lam = float(params.get("prior_blend", 0) or 0)
    if lam:
        proba = (1 - lam) * proba + lam * pool.prior
        resolved["prior_blend"] = lam
    return proba, resolved
