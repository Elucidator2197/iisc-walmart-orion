"""Root-cause memory: attach a root cause + similar past incidents to new tickets and predicted alerts.

Every past incident on a monitored device is stored with:
  * its telemetry fingerprint (device-health features in the window up to the ticket),
  * its ticket text (what the user wrote at creation),
  * its ROOT CAUSE - what actually fixed it, read from the close notes,
  * the fix section of the close note and the incident number, so engineers can refer to it.

Two modes:
  B  new ticket   -> ticket text + telemetry  (text alone if the device is not monitored)
  C  predicted    -> telemetry only (no ticket exists yet)
For a query the memory returns the likely root cause, the top-3 causes with confidence, and the
most similar past incidents with how each was fixed. Which similarity / model is used in each mode
is chosen by the root-cause study (run_tuning.py, study 7), which compares every alternative.
"""

import joblib
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB, GaussianNB
from sklearn.neighbors import NeighborhoodComponentsAnalysis
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.labels import labels as L
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

UNKNOWN_CAUSE = _cfg("explain", "memory")["UNKNOWN_CAUSE"]
MIN_CLASS = _cfg("explain", "memory")["MIN_CLASS"]
RS = _paths("explain.memory")["RS"]
# Causes a device-health alert can lead to: telemetry can plausibly see them before a ticket.
DEVICE_SCOPE = _cfg("explain", "memory")["DEVICE_SCOPE"]


# ------------------------------------------------------------------ case library
def build_cases(store, inc, lookback=None, min_coverage=None):
    """Every ticket on a monitored device with a known root cause.

    Returns (cases, x_b, x_c): x_b = telemetry up to the ticket (mode B, ticket just opened);
    x_c = telemetry ending GAP days earlier (mode C, what a prediction would have seen).
    """
    lookback = lookback or C.LOOKBACK
    min_cov = max(1, (C.MIN_COVERAGE if min_coverage is None else min_coverage) // 2)
    t = inc[inc["host"].fillna("").isin(store.index) & (inc["resolution"] != UNKNOWN_CAUSE)
            & (inc["opened_at"].dt.normalize() <= F.from_day(F.label_last_day(store)))].copy()
    ends = np.array([F.to_day(x) for x in t["opened_at"]])
    x_b, cov = F.feature_matrix(store, t["host"].tolist(), ends, lookback - C.GAP)
    x_c, cov_c = F.feature_matrix(store, t["host"].tolist(), ends - C.GAP, lookback - C.GAP)
    keep = (cov >= min_cov) & (cov_c >= 1)
    t, x_b, x_c = t[keep].reset_index(drop=True), x_b[keep], x_c[keep]
    counts = t["resolution"].value_counts()
    rare = set(counts[counts < MIN_CLASS].index)
    t["root_cause"] = t["resolution"].where(~t["resolution"].isin(rare), "Other fix")
    iso = t["opened_at"].dt.isocalendar()
    t["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    t["text"] = (t["short_description"].fillna("") + " " + t["description"].fillna("")).str.strip()
    t["fix_note"] = [L.fix_section(n)[:240] for n in t["close_notes"].fillna("")]
    cols = ["number", "host", "opened_at", "week", "root_cause", "issue_type", "short_description", "text",
            "fix_note", "category"]
    return t[cols], x_b, x_c


# ------------------------------------------------------------------ similarity functions
class Prep:
    """Median-impute + standardise telemetry features using the memory (training) cases only."""

    def fit(self, x):
        self.imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(x)
        self.sc = StandardScaler().fit(self.imp.transform(x))
        return self

    def transform(self, x):
        return np.nan_to_num(self.sc.transform(self.imp.transform(x)))


def _cos(a, b):
    an = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    bn = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    return an @ bn.T


def _dist_to_sim(d):
    return 1.0 / (1.0 + d)


def _pair_sim(q, m, metric):
    if metric == "cosine":
        return _cos(q, m)
    return _dist_to_sim(cdist(q, m, metric="cityblock" if metric == "manhattan" else "euclidean"))


class Similarity:
    """fit(x_mem, y_mem, text_mem) then sim(x_q, text_q) -> [n_q x n_mem] similarity (higher = closer)."""
    name, family, why = "", "", ""

    def fit(self, x, y, text):
        return self

    def sim(self, x, text):
        raise NotImplementedError


class JaccardSymptoms(Similarity):
    family = "Symptom overlap (Jaccard)"
    why = "Current product: overlap of named symptoms (yes/no flags). Simple and explainable."

    def __init__(self, pct):
        self.pct, self.name = pct, f"Jaccard on symptoms (p{pct})"

    def fit(self, x, y, text):
        df = pd.DataFrame(x, columns=C.FEATURE_COLS)
        self.q = F.feature_quantiles(df)
        self.m = self._flags(x)
        return self

    def _flags(self, x):
        from orion_ew.explain import graph as G
        return G.symptoms_frame(pd.DataFrame(x, columns=C.FEATURE_COLS), self.q, self.pct).to_numpy().astype(float)

    def sim(self, x, text):
        q = self._flags(x)
        inter = q @ self.m.T
        union = q.sum(1, keepdims=True) + self.m.sum(1)[None, :] - inter
        return np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0)


class Minkowski(Similarity):
    family = "Distance on standardised telemetry"

    def __init__(self, metric):
        self.metric = metric
        self.name = {"euclidean": "Euclidean", "manhattan": "Manhattan", "cosine": "Cosine"}[metric] + " (z-scored)"
        self.why = {"euclidean": "Straight-line distance across all 135 health features.",
                    "manhattan": "Sum of absolute differences - less dominated by one extreme feature.",
                    "cosine": "Compares the SHAPE of the health profile, ignoring overall magnitude."}[metric]

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        self.m = self.p.transform(x)
        return self

    def sim(self, x, text):
        return _pair_sim(self.p.transform(x), self.m, self.metric)


class PCAWhitened(Similarity):
    family = "Decorrelated distance (PCA-whitened ≈ Mahalanobis)"
    why = "Removes redundancy between correlated features (e.g. disk % and disk free) before measuring distance."

    def __init__(self, n):
        self.n, self.name = n, f"PCA-whitened Euclidean ({n} comps)"

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        self.pca = PCA(n_components=min(self.n, x.shape[1], len(x) - 1), whiten=True, random_state=RS)
        self.m = self.pca.fit_transform(self.p.transform(x))
        return self

    def sim(self, x, text):
        return _pair_sim(self.pca.transform(self.p.transform(x)), self.m, "euclidean")


class ImportanceWeighted(Similarity):
    family = "Supervised feature weighting"
    name = "Importance-weighted Euclidean"
    why = "Weights each feature by how much it helps tell root causes apart (random-forest importance)."

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        z = self.p.transform(x)
        rf = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, class_weight="balanced",
                                    n_jobs=-1, random_state=RS).fit(z, y)
        self.w = np.sqrt(rf.feature_importances_ * len(rf.feature_importances_))
        self.m = z * self.w
        return self

    def sim(self, x, text):
        return _pair_sim(self.p.transform(x) * self.w, self.m, "euclidean")


class NCAMetric(Similarity):
    family = "Learned metric (NCA)"
    why = "Neighbourhood Components Analysis learns a projection in which incidents with the same root cause sit close together."

    def __init__(self, n):
        self.n, self.name = n, f"NCA learned metric ({n} dims)"

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        self.nca = NeighborhoodComponentsAnalysis(n_components=self.n, max_iter=60, random_state=RS)
        self.m = self.nca.fit_transform(self.p.transform(x), y)
        return self

    def sim(self, x, text):
        return _pair_sim(self.nca.transform(self.p.transform(x)), self.m, "euclidean")


class RFProximity(Similarity):
    family = "Learned similarity (random-forest proximity)"
    why = ("Two incidents are similar if a forest trained to predict root cause puts them in the same leaves - "
           "similarity only on the features that matter for root cause, handles mixed scales and interactions.")

    def __init__(self, leaf):
        self.leaf, self.name = leaf, f"Random-forest proximity (min leaf {leaf})"

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        z = self.p.transform(x)
        self.rf = RandomForestClassifier(n_estimators=200, min_samples_leaf=self.leaf, class_weight="balanced",
                                         n_jobs=-1, random_state=RS).fit(z, y)
        self.enc = OneHotEncoder(handle_unknown="ignore").fit(self.rf.apply(z))
        self.m = self.enc.transform(self.rf.apply(z)).T.tocsc()
        return self

    def sim(self, x, text):
        q = self.enc.transform(self.rf.apply(self.p.transform(x)))
        return np.asarray((q @ self.m).todense()) / self.rf.n_estimators


class TextCosine(Similarity):
    family = "Text similarity (TF-IDF cosine)"
    name = "TF-IDF cosine on ticket text"
    why = "Tickets worded alike usually have the same cause; uses only text written at ticket creation."

    def fit(self, x, y, text):
        self.v = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=50000)
        self.m = self.v.fit_transform(text)
        return self

    def sim(self, x, text):
        return np.asarray((self.v.transform(text) @ self.m.T).todense())


class Hybrid(Similarity):
    family = "Hybrid text + telemetry similarity"
    why = "Weighted blend of text similarity and telemetry similarity; the weight is swept 0..1."

    def __init__(self, alpha, tel):
        self.alpha, self.tel = alpha, tel
        self.name = f"Hybrid α_text={alpha:.1f} + {tel.name}"

    def fit(self, x, y, text):
        self.t = TextCosine().fit(x, y, text)
        self.tel.fit(x, y, text)
        return self

    def sim(self, x, text):
        a, b = self.t.sim(x, text), self.tel.sim(x, text)
        b = (b - b.min(1, keepdims=True)) / np.maximum(np.ptp(b, axis=1, keepdims=True), 1e-9)
        return self.alpha * a + (1 - self.alpha) * b


def knn_scores(sim, y_mem, classes, k, weighting):
    """Vote of the k most similar memory cases -> [n_q x n_classes] class scores + neighbour indices."""
    idx = np.argsort(-sim, axis=1)[:, :k]
    s = np.take_along_axis(sim, idx, axis=1)
    w = s if weighting == "similarity" else np.ones_like(s)
    cls_idx = np.searchsorted(classes, y_mem)
    scores = np.zeros((sim.shape[0], len(classes)))
    for j in range(idx.shape[1]):
        np.add.at(scores, (np.arange(sim.shape[0]), cls_idx[idx[:, j]]), w[:, j])
    scores /= np.maximum(scores.sum(1, keepdims=True), 1e-9)
    return scores, idx


# ------------------------------------------------------------------ classifiers (no references on their own)
TELEMETRY_CLASSIFIERS = {
    "Baseline (class prior)": (lambda: DummyClassifier(strategy="prior"), [{}],
                               "Floor: always the most common root cause."),
    "Gaussian NB": (lambda: GaussianNB(), [{}], "Fast probabilistic baseline."),
    "Logistic Regression": (lambda: LogisticRegression(max_iter=3000),
                            [{"C": c, "class_weight": cw} for c in (0.1, 1, 10) for cw in (None, "balanced")],
                            "Linear, interpretable, calibrated-ish probabilities."),
    "Random Forest": (lambda: RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=RS),
                      [{"min_samples_leaf": l, "class_weight": cw, "max_depth": d}
                       for l in (1, 5) for cw in ("balanced", None) for d in (None, 10)],
                      "Bagged trees; strong on noisy tabular data."),
    "Extra Trees": (lambda: ExtraTreesClassifier(n_estimators=300, n_jobs=-1, random_state=RS),
                    [{"min_samples_leaf": l, "class_weight": cw} for l in (1, 5) for cw in ("balanced", None)],
                    "More randomised forest."),
    "Hist Gradient Boosting": (lambda: HistGradientBoostingClassifier(random_state=RS),
                               [{"learning_rate": lr, "max_depth": d} for lr in (0.05, 0.1) for d in (3, None)],
                               "Boosted trees."),
}

TEXT_CLASSIFIERS = {
    "Text Logistic Regression": (lambda: LogisticRegression(max_iter=3000),
                                 [{"C": c, "class_weight": cw} for c in (0.3, 1, 3, 10) for cw in (None, "balanced")]),
    "Text Complement NB": (lambda: ComplementNB(), [{"alpha": a} for a in (0.1, 0.3, 1.0)]),
}


class TelemetryClassifier:
    def __init__(self, family, params):
        self.family, self.params = family, params
        self.name = f"{family} {params}" if params else family

    def fit(self, x, y, text):
        self.p = Prep().fit(x)
        self.m = TELEMETRY_CLASSIFIERS[self.family][0]().set_params(**self.params).fit(self.p.transform(x), y)
        return self

    def proba(self, x, text, classes):
        return _align(self.m.predict_proba(self.p.transform(x)), self.m.classes_, classes)


class TextClassifier:
    def __init__(self, family, params):
        self.family, self.params = family, params
        self.name = f"{family} {params}"

    def fit(self, x, y, text):
        self.v = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=50000)
        self.m = TEXT_CLASSIFIERS[self.family][0]().set_params(**self.params).fit(self.v.fit_transform(text), y)
        return self

    def proba(self, x, text, classes):
        return _align(self.m.predict_proba(self.v.transform(text)), self.m.classes_, classes)


class EarlyFusion:
    """Concatenate compressed text (SVD of TF-IDF) with standardised telemetry, then one classifier."""

    def __init__(self, dims, model):
        self.dims, self.model = dims, model
        self.name = f"Early fusion: text SVD {dims} + telemetry -> {model}"

    def fit(self, x, y, text):
        self.v = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=50000)
        t = self.v.fit_transform(text)
        self.svd = TruncatedSVD(n_components=min(self.dims, t.shape[1] - 1), random_state=RS).fit(t)
        self.p = Prep().fit(x)
        z = np.hstack([self.svd.transform(t), self.p.transform(x)])
        self.m = (LogisticRegression(max_iter=3000, C=1.0, class_weight="balanced") if self.model == "LogReg"
                  else HistGradientBoostingClassifier(random_state=RS)).fit(z, y)
        return self

    def proba(self, x, text, classes):
        z = np.hstack([self.svd.transform(self.v.transform(text)), self.p.transform(x)])
        return _align(self.m.predict_proba(z), self.m.classes_, classes)


class LateFusion:
    """p = w * p_text + (1 - w) * p_telemetry."""

    def __init__(self, w, text_clf, tel_clf):
        self.w, self.text_clf, self.tel_clf = w, text_clf, tel_clf
        self.name = f"Late fusion w_text={w:.1f}"

    def fit(self, x, y, text):
        self.text_clf.fit(x, y, text)
        self.tel_clf.fit(x, y, text)
        return self

    def proba(self, x, text, classes):
        return self.w * self.text_clf.proba(x, text, classes) + (1 - self.w) * self.tel_clf.proba(x, text, classes)


class Stacking:
    """Logistic regression over out-of-fold text and telemetry class probabilities."""
    name = "Stacking (logistic over text + telemetry probabilities)"

    def __init__(self, text_clf, tel_clf, classes):
        self.text_clf, self.tel_clf, self.classes = text_clf, tel_clf, classes

    def fit(self, x, y, text):
        from sklearn.model_selection import StratifiedKFold
        z = np.zeros((len(y), 2 * len(self.classes)))
        n_splits = max(2, min(5, int(pd.Series(y).value_counts().min())))
        for tr, te in StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=RS).split(x, y):
            a = type(self.text_clf)(self.text_clf.family, self.text_clf.params).fit(x[tr], y[tr], text[tr])
            b = type(self.tel_clf)(self.tel_clf.family, self.tel_clf.params).fit(x[tr], y[tr], text[tr])
            z[te] = np.hstack([a.proba(x[te], text[te], self.classes), b.proba(x[te], text[te], self.classes)])
        self.meta = LogisticRegression(max_iter=3000, C=1.0).fit(z, y)
        self.text_clf.fit(x, y, text)
        self.tel_clf.fit(x, y, text)
        return self

    def proba(self, x, text, classes):
        z = np.hstack([self.text_clf.proba(x, text, classes), self.tel_clf.proba(x, text, classes)])
        return _align(self.meta.predict_proba(z), self.meta.classes_, classes)


def _align(p, have, classes):
    out = np.zeros((p.shape[0], len(classes)))
    pos = np.searchsorted(classes, have)
    out[:, pos] = p
    return out


# ------------------------------------------------------------------ product memory
class RootCauseMemory:
    """Production object: holds the case library and the chosen method for each mode."""

    def __init__(self, cases, x_b, x_c, cfg_c, cfg_b):
        self.cases = cases.reset_index(drop=True)
        self.cfg = {"C": cfg_c, "B": cfg_b}
        xs = {"C": x_c, "B": x_b}
        all_idx = np.arange(len(self.cases))
        self.idx = {m: (all_idx[self.cases["root_cause"].isin(DEVICE_SCOPE).to_numpy()]
                        if cfg.get("scope") == "device" else all_idx) for m, cfg in self.cfg.items()}
        self.classes = {m: np.array(sorted(self.cases["root_cause"].iloc[i].unique())) for m, i in self.idx.items()}
        self.prior = {m: self.cases["root_cause"].iloc[i].value_counts(normalize=True).reindex(self.classes[m])
                      .fillna(0).to_numpy() for m, i in self.idx.items()}
        y, text = self.cases["root_cause"].to_numpy(), self.cases["text"].to_numpy()
        self.models, self.refs = {}, {}
        for m, cfg in self.cfg.items():
            i = self.idx[m]
            self.models[m] = build_method(cfg, self.classes[m]).fit(xs[m][i], y[i], text[i])
            self.refs[m] = build_reference_sim(cfg).fit(xs[m][i], y[i], text[i])
        self.text_only = build_method({"kind": "text_classifier", "family": "Text Logistic Regression",
                                       "params": {"C": 3, "class_weight": None}}, self.classes["B"]).fit(
            x_b[self.idx["B"]], y[self.idx["B"]], text[self.idx["B"]])
        self.text_refs = TextCosine().fit(x_b[self.idx["B"]], y[self.idx["B"]], text[self.idx["B"]])

    def _scores(self, mode, x, text):
        cfg, m = self.cfg[mode], self.models[mode]
        if cfg["kind"] in ("retrieval", "hybrid"):
            y_mem = self.cases["root_cause"].to_numpy()[self.idx[mode]]
            sc = knn_scores(m.sim(x, text), y_mem, self.classes[mode], cfg["k"], cfg["weighting"])[0]
        else:
            sc = m.proba(x, text, self.classes[mode])
        lam = cfg.get("prior_blend", 0)
        return (1 - lam) * sc + lam * self.prior[mode] if lam else sc

    def explain(self, mode, x, text=None, k_refs=3):
        """Returns one dict per query row: root cause, confidence, top-3 causes and reference incidents."""
        n = len(x) if x is not None else len(text)
        text = np.array(text if text is not None else [""] * n, dtype=object)
        classes = self.classes[mode]
        if mode == "B" and x is None:
            scores = self.text_only.proba(None, text, classes)
            sim = self.text_refs.sim(None, text)
        else:
            scores = self._scores(mode, x, text)
            sim = self.refs[mode].sim(x, text)
        mem = self.cases.iloc[self.idx[mode]].reset_index(drop=True)
        y_mem = mem["root_cause"].to_numpy()
        out = []
        for i in range(n):
            order = np.argsort(-scores[i])[:3]
            cause = classes[order[0]]
            same = np.flatnonzero(y_mem == cause)
            ref_idx = same[np.argsort(-sim[i, same])[:k_refs]] if len(same) else []
            refs = [{"incident": mem.at[j, "number"], "date": str(mem.at[j, "opened_at"])[:10],
                     "device": mem.at[j, "host"], "title": mem.at[j, "short_description"],
                     "root_cause": mem.at[j, "root_cause"], "fix": mem.at[j, "fix_note"],
                     "similarity": float(sim[i, j])} for j in ref_idx]
            out.append({"root_cause": cause, "confidence": float(scores[i, order[0]]),
                        "top3": [(classes[o], float(scores[i, o])) for o in order], "references": refs})
        return out


def build_similarity(spec):
    kind = spec["sim"]
    if kind == "jaccard":
        return JaccardSymptoms(spec["pct"])
    if kind in ("euclidean", "manhattan", "cosine"):
        return Minkowski(kind)
    if kind == "pca":
        return PCAWhitened(spec["n"])
    if kind == "importance":
        return ImportanceWeighted()
    if kind == "nca":
        return NCAMetric(spec["n"])
    if kind == "rf":
        return RFProximity(spec["leaf"])
    if kind == "text":
        return TextCosine()
    raise ValueError(kind)


def build_method(cfg, classes):
    k = cfg["kind"]
    if k == "retrieval":
        return build_similarity(cfg["spec"])
    if k == "hybrid":
        return Hybrid(cfg["alpha"], build_similarity(cfg["tel_spec"]))
    if k == "tel_classifier":
        return TelemetryClassifier(cfg["family"], cfg["params"])
    if k == "text_classifier":
        return TextClassifier(cfg["family"], cfg["params"])
    if k == "early":
        return EarlyFusion(cfg["dims"], cfg["model"])
    if k == "late":
        return LateFusion(cfg["w"], TextClassifier(**cfg["text"]), TelemetryClassifier(**cfg["tel"]))
    if k == "stack":
        return Stacking(TextClassifier(**cfg["text"]), TelemetryClassifier(**cfg["tel"]), classes)
    raise ValueError(k)


def build_reference_sim(cfg):
    """Similarity used to pick the reference incidents shown to engineers. P6: tickets (mode B) use ticket text only;
    the tuned hybrid's 10% telemetry share added nothing (retrieval_eval: MRR -0.005, p = 0.38)."""
    if cfg["kind"] in ("retrieval", "hybrid"):
        return build_method(cfg, None)
    if "ref_hybrid" in cfg:
        return TextCosine()
    return build_similarity(cfg.get("ref_spec", {"sim": "cosine"}))


DEFAULT_C = _cfg("explain", "memory")["DEFAULT_C"]
DEFAULT_B = _cfg("explain", "memory")["DEFAULT_B"]


def feedback_cases(store):
    """Engineer-confirmed root causes on predicted alerts become new memory cases."""
    from orion_ew.serving import feedback as FB
    fb = FB.load()
    if fb.empty or "root_cause" not in fb:
        return None
    fb = fb[(fb["verdict"] == "Confirmed issue") & fb["root_cause"].notna() & (fb["root_cause"] != "")]
    fb = fb[fb["host"].isin(store.index)].sort_values("ts").groupby("host").tail(1)
    if fb.empty:
        return None
    ends = np.array([F.to_day(pd.Timestamp(w)) for w in fb["window_end"]])
    x, _ = F.feature_matrix(store, fb["host"].tolist(), ends, C.LOOKBACK - C.GAP)
    cases = pd.DataFrame({"number": [f"FEEDBACK-{h}" for h in fb["host"]], "host": fb["host"].values,
                          "opened_at": pd.to_datetime(fb["window_end"]).values, "week": "feedback",
                          "root_cause": fb["root_cause"].values, "issue_type": fb["likely_issue"].fillna("").values,
                          "short_description": "Engineer-confirmed on a predicted alert", "text": "",
                          "fix_note": fb["note"].fillna("").values, "category": ""})
    return cases, x


def run(store, log=print):
    log("[memory] building root-cause memory (case library + chosen methods)")
    inc = pd.read_parquet(C.INCIDENTS)
    cases, x_b, x_c = build_cases(store, inc)
    extra = feedback_cases(store)
    if extra is not None:
        cases = pd.concat([cases, extra[0]], ignore_index=True)
        x_b, x_c = np.vstack([x_b, extra[1]]), np.vstack([x_c, extra[1]])
    tuned = C.load_tuned().get("root_cause", {})
    mem = RootCauseMemory(cases, x_b, x_c, tuned.get("mode_c", DEFAULT_C), tuned.get("mode_b", DEFAULT_B))
    joblib.dump(mem, C.MEMORY, compress=3)
    cases.drop(columns=["text"]).to_parquet(C.MEMORY_CASES, index=False)
    log(f"  memory: {len(cases):,} past incidents with a known root cause on {cases['host'].nunique():,} devices | "
        f"{0 if extra is None else len(extra[0])} engineer-confirmed | mode C = {mem.cfg['C']['kind']} over "
        f"{len(mem.classes['C'])} causes | mode B = {mem.cfg['B']['kind']} over {len(mem.classes['B'])} causes")
    return mem


def load():
    return joblib.load(C.MEMORY)
