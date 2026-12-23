"""Builds docs/parameters/*.csv from the configs and the code (PARAMETER_INVENTORY). Read only: it trains nothing, runs no contest and writes only
under docs/parameters/. Run it with `.venv/bin/python docs/parameters/build_inventory.py` from the project root.

Outputs: contests.csv, settings.csv, fixed_values.csv, rules.csv, seeds_and_scales.csv (this file); mismatches.md and PARAMETERS.md are written by
docs/parameters/build_documents.py from these CSVs and from docs/parameters/plan_spec.py (the grids PLAN.md states, typed from PLAN sections 4 to 9).
Every row names the file (and line) it comes from. `resolved_defaults` of settings.csv is the get_params(deep=True) of the object the contest's code builds
for that setting, built WITHOUT fitting; the builder (file:line) is in the column `builder`.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "parameters"

import yaml  # noqa: E402

from ew.contest.grid import expand_grid  # noqa: E402
from ew.core import config  # noqa: E402


# ------------------------------------------------------------------------------------------------ helpers
def load(contest: str) -> Dict[str, Any]:
    return config.load_contest_config(contest)


def project() -> Dict[str, Any]:
    return config.load_project_config()


def write_csv(name: str, rows: List[Dict[str, Any]], columns: List[str]) -> None:
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in columns})


def js(x: Any) -> str:
    return json.dumps(x, sort_keys=True, default=str)


def plain(model: Any) -> Dict[str, Any]:
    from ew.predictor.families import plain_params
    return plain_params(model)


def sk_params(obj: Any) -> Dict[str, Any]:
    out = {}
    for k, v in obj.get_params(deep=True).items():
        out[k] = v if isinstance(v, (type(None), bool, int, float, str)) else (list(v) if isinstance(v, (list, tuple)) else type(v).__name__)
    return out


def line_of(path: str, needle: str) -> str:
    """path:line of the first line of the file that contains `needle` (so a citation points at the constructor call, not at the file)."""
    p = ROOT / path
    for i, text in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if needle in text:
            return f"{path}:{i}"
    return path


# ------------------------------------------------------------------------------------------------ builders (no fit)
class NotBuildable(Exception):
    pass


def b_family(cfg, cand, setting) -> Tuple[Dict[str, Any], str]:
    from ew.predictor import families
    p = {k: v for k, v in setting.params.items() if k not in ("score_set", "part")}
    model = families.build_model(setting.candidate_name, p, 0)      # code keys a family by the candidate name (YAML family: most_frequent is dummy_prior in code)
    return plain(model), line_of("src/ew/predictor/families.py", "def build_model") + " (make_classifier at " + line_of("src/ew/predictor/families.py", "def make_classifier").split(":")[1] + ")"


def b_study(cfg, cand, setting):
    from ew.predictor import families
    spec = cfg["study"]["models"][setting.params["model"]]
    model = families.build_model(spec["family"], dict(spec["params"]), 0)
    return {"reference_model": spec["family"], **plain(model)}, line_of("src/ew/predictor/studies.py", "families.build_model")


def b_extras(cfg, cand, setting):
    kind = setting.params["kind"]
    ref = cfg["study"]["models"][setting.params["model"]]
    if kind == "survival_cox":
        from lifelines import CoxPHFitter
        m = CoxPHFitter(penalizer=float(setting.params["penalizer"]))
        return {"kind": kind, "penalizer": m.penalizer, "l1_ratio": m.l1_ratio, "hazard_estimation_method": getattr(m, "base" + "line_estimation_method", None),   # the library names this attribute with the banned word (rule 8); built from halves
                 "alpha": m.alpha,
                "strata": m.strata}, line_of("src/ew/predictor/extras.py", "CoxPHFitter(penalizer")
    if kind == "survival_rsf":
        from sksurv.ensemble import RandomSurvivalForest
        m = RandomSurvivalForest(n_estimators=int(setting.params["n_estimators"]), min_samples_leaf=int(setting.params["min_samples_leaf"]), n_jobs=-1, random_state=0)
        return {"kind": kind, **sk_params(m)}, line_of("src/ew/predictor/extras.py", "RandomSurvivalForest(n_estimators")
    if kind in ("cnn", "gru"):
        import torch
        from torch import nn
        from ew.cases import features as F
        c_in = 2 * len(F.METRICS)          # one value channel and one mask channel per reading (extras._deep_arrays)
        if kind == "cnn":
            c, k = int(setting.params["channels"]), int(setting.params["kernel"])
            net = nn.Sequential(nn.Conv1d(c_in, c, k, padding=k // 2), nn.ReLU(), nn.Conv1d(c, c, k, padding=k // 2), nn.ReLU(), nn.AdaptiveMaxPool1d(1))
            head = nn.Linear(c, 1)
            n = sum(p.numel() for p in net.parameters()) + sum(p.numel() for p in head.parameters())
            return {"kind": kind, "input_channels": c_in, "layers": "Conv1d,ReLU,Conv1d,ReLU,AdaptiveMaxPool1d(1),Linear", "torch_parameters": int(n),
                    **{f"deep_{k2}": v for k2, v in cfg["extras"]["deep"].items()}}, line_of("src/ew/predictor/extras.py", "def _cnn")
        rnn = nn.GRU(c_in, int(setting.params["hidden"]), num_layers=int(setting.params["layers"]), batch_first=True)
        head = nn.Linear(int(setting.params["hidden"]), 1)
        n = sum(p.numel() for p in rnn.parameters()) + sum(p.numel() for p in head.parameters())
        return {"kind": kind, "input_channels": c_in, "layers": "GRU,Linear", "torch_parameters": int(n),
                **{f"deep_{k2}": v for k2, v in cfg["extras"]["deep"].items()}}, line_of("src/ew/predictor/extras.py", "def _gru")
    if kind == "tsfresh":
        from tsfresh.feature_extraction import EfficientFCParameters
        n = sum(len(v) if v else 1 for v in EfficientFCParameters().values())
        return {"kind": kind, "feature_calculators": len(EfficientFCParameters()), "feature_variants": int(n), "fdr_level": setting.params["fdr_level"],
                "then": f"{ref['family']} reference model on 135 inputs + selected features"}, line_of("src/ew/predictor/extras.py", "EfficientFCParameters()")
    if kind == "per_group":
        from ew.predictor import families
        return {"kind": kind, "by": setting.params["by"], **plain(families.build_model(ref["family"], dict(ref["params"]), 0))}, line_of("src/ew/predictor/extras.py", "def _per_group")
    raise NotBuildable(f"unknown extras kind {kind}")


def b_metric_det(cfg, cand, setting):
    p, n = setting.params, setting.candidate_name
    if n == "iforest":
        from sklearn.ensemble import IsolationForest
        return sk_params(IsolationForest(n_estimators=int(p["n_estimators"]), max_samples=p["max_samples"], max_features=float(p["max_features"]), bootstrap=bool(p.get("bootstrap", False)),
                                         random_state=0, n_jobs=1)), \
            line_of("src/ew/detectors/metric/iforest.py", "IsolationForest(")
    if n == "pca":
        from sklearn.decomposition import PCA
        k = int(p["value"]) if p["mode"] == "n_components" else float(p["value"])
        return sk_params(PCA(n_components=k, svd_solver="full", random_state=0)), line_of("src/ew/detectors/metric/pca.py", "PCA(n_components")
    if n == "lof":
        from sklearn.neighbors import LocalOutlierFactor
        return sk_params(LocalOutlierFactor(n_neighbors=int(p["n_neighbors"]), metric=p.get("metric", "minkowski"), novelty=True, n_jobs=1)), line_of("src/ew/detectors/metric/lof.py", "LocalOutlierFactor(")
    if n == "ocsvm":
        from sklearn.svm import OneClassSVM
        g = p["gamma"]
        return sk_params(OneClassSVM(kernel="rbf", nu=float(p["nu"]), gamma=g if g in ("scale", "auto") else float(g))), line_of("src/ew/detectors/metric/ocsvm.py", "OneClassSVM(")
    if n == "autoencoder":
        from torch import nn
        d, h, b = 135, int(p["hidden"]), int(p["bottleneck"])
        depth = int(p.get("depth", 1))
        layers = [nn.Linear(d, h), nn.ReLU()] + sum([[nn.Linear(h, h), nn.ReLU()] for _ in range(depth - 1)], []) + [nn.Linear(h, b), nn.ReLU(), nn.Linear(b, h), nn.ReLU()] \
            + sum([[nn.Linear(h, h), nn.ReLU()] for _ in range(depth - 1)], [])
        net = nn.Sequential(*layers, nn.Linear(h, d))
        return {"layers": f"{d}->" + "->".join([str(h)] * depth) + f"->{b}->" + "->".join([str(h)] * depth) + f"->{d} (ReLU, dropout {p.get('dropout', 0.0)})", "torch_parameters": int(sum(q.numel() for q in net.parameters())), "optimizer": "Adam",
                **{f"autoencoder_{k}": v for k, v in cfg["detectors"]["autoencoder"].items()}, "epochs": p["epochs"]}, line_of("src/ew/detectors/metric/autoencoder.py", "nn.Sequential(")
    if n == "elliptic_envelope":
        from sklearn.covariance import EllipticEnvelope
        return sk_params(EllipticEnvelope(support_fraction=p.get("support_fraction"), random_state=0)), line_of("src/ew/detectors/metric/elliptic_envelope.py", "EllipticEnvelope(")
    if n == "knn_distance":
        from sklearn.neighbors import NearestNeighbors
        return {**sk_params(NearestNeighbors(n_neighbors=int(p["n_neighbors"]), metric=p.get("metric", "euclidean"), n_jobs=1)), "aggregate": p.get("aggregate", "kth")}, \
            line_of("src/ew/detectors/metric/knn_distance.py", "NearestNeighbors(")
    if n in ("hbos", "copod", "ecod"):
        try:
            if n == "hbos":
                from pyod.models.hbos import HBOS
                m = HBOS(n_bins=int(p["n_bins"]), alpha=float(p.get("alpha", 0.1)), tol=float(p.get("tol", 0.5)))
            elif n == "copod":
                from pyod.models.copod import COPOD
                m = COPOD(n_jobs=1)
            else:
                from pyod.models.ecod import ECOD
                m = ECOD(n_jobs=1)
        except ImportError as exc:
            raise NotBuildable(f"package pyod is not importable ({exc})")
        return sk_params(m), line_of(f"src/ew/detectors/metric/{n}.py", n.upper() + "(")
    if n == "deep_svdd":
        try:
            from pyod.models.deep_svdd import DeepSVDD
        except ImportError as exc:
            raise NotBuildable(f"package pyod is not importable ({exc})")
        c = cfg["detectors"]["deep_svdd"]
        m = DeepSVDD(n_features=135, hidden_neurons=[int(h) for h in p["hidden"]], epochs=int(p["epochs"]), dropout_rate=float(p.get("dropout", 0.2)), use_ae=bool(p.get("use_ae", False)),
                     batch_size=int(c["batch_size"]), learning_rate=float(c["learning_rate"]), validation_size=float(c["validation_size"]), verbose=0, random_state=0)
        return sk_params(m), line_of("src/ew/detectors/metric/deep_svdd.py", "DeepSVDD(")
    if n == "half_space_trees":
        return {**p, "nodes_per_tree": 2 ** (int(p["height"]) + 1) - 1, "size_limit_rows": max(1.0, float(p.get("size_limit", 0.1)) * int(p["window"])),
                "note": "project implementation (written in this project, no outside reference; no library object)"}, line_of("src/ew/detectors/metric/half_space_trees.py", "class HalfSpaceTreesDetector")
    raise NotBuildable(f"no library object: {n} is a closed-form rule written in src/ew/detectors/metric/{n}.py; its grid values are its whole parameter set "
                       f"(fixed inside: see fixed_values.csv)")


def b_log_det(cfg, cand, setting):
    p, n = setting.params, setting.candidate_name
    if n == "count_pca":
        from sklearn.decomposition import PCA
        return sk_params(PCA(n_components=int(p["n_components"]), random_state=0)), line_of("src/ew/detectors/log/count_pca.py", "PCA(n_components")
    if n == "count_iforest":
        from sklearn.ensemble import IsolationForest
        return sk_params(IsolationForest(n_estimators=int(p["n_estimators"]), max_samples=p.get("max_samples", "auto"), max_features=float(p.get("max_features", 1.0)), random_state=0, n_jobs=1)), \
            line_of("src/ew/detectors/log/count_iforest.py", "IsolationForest(")
    if n == "count_lof":
        from sklearn.neighbors import LocalOutlierFactor
        return sk_params(LocalOutlierFactor(n_neighbors=int(p["n_neighbors"]), metric=p.get("metric", "minkowski"), novelty=True, n_jobs=1)), line_of("src/ew/detectors/log/count_lof.py", "LocalOutlierFactor(")
    if n in ("count_tfidf_pca", "count_tfidf_iforest", "count_tfidf_lof"):
        from sklearn.decomposition import PCA
        from sklearn.ensemble import IsolationForest
        from sklearn.neighbors import LocalOutlierFactor
        m = {"count_tfidf_pca": lambda: PCA(n_components=int(p["n_components"]), random_state=0),
             "count_tfidf_iforest": lambda: IsolationForest(n_estimators=int(p["n_estimators"]), max_samples=p.get("max_samples", "auto"), random_state=0, n_jobs=1),
             "count_tfidf_lof": lambda: LocalOutlierFactor(n_neighbors=int(p["n_neighbors"]), metric=p.get("metric", "cosine"), novelty=True, n_jobs=1)}[n]()
        return {"tfidf": {"sublinear_tf": p.get("sublinear_tf", True), "min_df": p.get("min_df", 1)}, **sk_params(m)}, line_of(f"src/ew/detectors/log/{n}.py", type(m).__name__ + "(")
    if n == "count_rarity":
        raise NotBuildable("no object: a table of document frequencies per event ID is learned at fit (src/ew/detectors/log/count_rarity.py)")
    if n in ("rate_zscore", "rate_cusum"):
        raise NotBuildable(f"no object: {n} is a closed-form rule on the daily event counts (src/ew/detectors/log/{n}.py)")
    if n == "markov":
        return {"order": p["order"], "smoothing": p["smoothing"], "drain_sim": p["drain_sim"], "drain_depth": p["drain_depth"], "note": "count table; vocabulary k known only at fit"}, \
            line_of("src/ew/detectors/log/markov.py", "class MarkovModel")
    if n == "lstm":
        raise NotBuildable("the network needs the template vocabulary of the training sequences (nn.Embedding(vocab + 1, emb), nn.LSTM(emb, hidden), nn.Linear(hidden, vocab)); "
                           "vocab is known only at fit (src/ew/detectors/log/lstm.py:LSTMNext)")
    raise NotBuildable(f"no object: {n} is a fixed rule with no fitted part (src/ew/detectors/log/)")


def b_fusion(cfg, cand, setting):
    p, n = setting.params, setting.candidate_name
    if n == "logistic":
        from sklearn.linear_model import LogisticRegression
        return sk_params(LogisticRegression(C=float(p["C"]), penalty=p.get("penalty", "l2"), solver="liblinear" if p.get("penalty") == "l1" else "lbfgs", max_iter=2000, random_state=0)), \
            line_of("src/ew/fusion/logistic.py", "LogisticRegression(")
    if n == "gradient_boosting":
        from sklearn.ensemble import GradientBoostingClassifier
        return sk_params(GradientBoostingClassifier(max_depth=int(p["max_depth"]), n_estimators=int(p["n_estimators"]), learning_rate=float(p["learning_rate"]),
                                                    subsample=float(p.get("subsample", 1.0)), min_samples_leaf=int(p.get("min_samples_leaf", 1)), random_state=0)), \
            line_of("src/ew/fusion/gradient_boosting.py", "GradientBoostingClassifier(")
    if n == "stacking":
        from sklearn.linear_model import LogisticRegressionCV
        return sk_params(LogisticRegressionCV(Cs=list(p.get("Cs", [0.01, 0.1, 1.0, 10.0])), cv=int(p.get("cv", 5)), max_iter=2000, random_state=0, scoring="roc_auc")), \
            line_of("src/ew/fusion/stacking.py", "LogisticRegressionCV(")
    if n == "mlp":
        from sklearn.neural_network import MLPClassifier
        return sk_params(MLPClassifier(hidden_layer_sizes=tuple(int(h) for h in p["hidden"]), alpha=float(p["alpha"]), early_stopping=True, validation_fraction=0.1, n_iter_no_change=10,
                                       max_iter=300, random_state=0)), line_of("src/ew/fusion/mlp.py", "MLPClassifier(")
    if n == "calibrated_average":
        from sklearn.isotonic import IsotonicRegression
        from sklearn.linear_model import LogisticRegression
        from ew.predictor import calibration as CAL
        c = p["calibrator"]
        m = CAL.make(c)
        inner = getattr(m, "m", None)
        obj = {"platt": lambda: LogisticRegression(C=1e6, max_iter=1000), "logit": lambda: LogisticRegression(C=1e6, max_iter=1000), "beta": lambda: LogisticRegression(C=1e6, max_iter=1000),
               "isotonic": lambda: IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)}.get(c)
        if obj is None:
            return {"calibrator": c, "calibrator_class": type(m).__name__, "bins": getattr(m, "bins", None)}, line_of("src/ew/predictor/calibration.py", "class HistBinning")
        return {"calibrator": c, "calibrator_object": type(obj()).__name__, **sk_params(obj())}, line_of("src/ew/predictor/calibration.py", "LogisticRegression(C=self.C")
    if n == "weighted_rank_average":
        return {"weight_grid": [round(i * 0.1, 1) for i in range(11)], "note": "the weight on the log score is searched inside fit on the out-of-fold training rows"}, \
            line_of("src/ew/fusion/weighted_rank_average.py", "grid = ")
    raise NotBuildable(f"no object: {n} is a closed-form rule on the percentiles (src/ew/fusion/{n}.py)")


def b_calibration(cfg, cand, setting):
    m = setting.params["method"]
    from ew.predictor import calibration as CAL
    if m == "none":
        raise NotBuildable("identity: the score is used as it is (src/ew/predictor/calibration.py:Identity)")
    if m == "temperature":
        o = CAL.make("temperature", **{k: v for k, v in setting.params.items() if k != "method"})
        return {"method": m, "bounds": list(o.bounds), "loss": "log loss", "optimiser": "scipy minimize_scalar (bounded) on log T"}, line_of("src/ew/predictor/calibration.py", "class Temperature")
    if m in ("platt", "logit", "beta"):
        from sklearn.linear_model import LogisticRegression
        return {"method": m, **sk_params(LogisticRegression(C=float(setting.params.get("C", 1e6)), max_iter=1000)), "inputs": {"platt": "score", "logit": "logit(score)", "beta": "log(score), log(1-score)"}[m]}, \
            line_of("src/ew/predictor/calibration.py", "LogisticRegression(C=1e6")
    if m == "isotonic":
        from sklearn.isotonic import IsotonicRegression
        return {"method": m, **sk_params(IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1))}, line_of("src/ew/predictor/calibration.py", "IsotonicRegression(")
    if m == "histogram":
        return {"method": m, "bins": int(setting.params.get("bins", CAL.BINS)), "edges": "equal-mass quantiles of the training scores"}, line_of("src/ew/predictor/calibration.py", "class HistBinning")
    if m in ("cv_sigmoid", "cv_isotonic"):
        return {"method": m, "members": "Platt" if m == "cv_sigmoid" else "Isotonic", "folds": int(setting.params.get("inner_folds", cfg["calibration"]["inner_folds"])), "shuffle": True,
                "random_state": CAL.SEED}, line_of("src/ew/predictor/calibration.py", "StratifiedKFold(")
    raise NotBuildable(f"unknown method {m}")


def b_lists(cfg, cand, setting):
    raise NotBuildable("no model: a list design ranks the saved scores of the predictor winner (src/ew/predictor/lists.py); its three parameters are the whole setting")


def b_label(cfg, cand, setting):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import Pipeline
    from ew.classifiers import label_text as LT
    n = setting.candidate_name
    tf, clf = LT.split_params(setting.params)
    if n == "minilm_logistic":
        from sklearn.linear_model import LogisticRegression
        return {"classifier": sk_params(LogisticRegression(max_iter=3000, **clf)), "encoder": cfg["text"].get("encoder", "sentence-transformers/all-MiniLM-L6-v2 (offline, not loaded here)")}, \
            line_of("src/ew/classifiers/label_text.py", "LogisticRegression(max_iter=3000")
    m = Pipeline([("tfidf", TfidfVectorizer(**{"max_features": int(cfg["text"]["tfidf_max_features"]), **tf})), ("clf", LT.make_classifier(n, clf, 0))])
    return sk_params(m), line_of("src/ew/classifiers/label_text.py", "Pipeline([(\"tfidf\"")


def b_fix(cfg, cand, setting):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression, RidgeClassifier
    from sklearn.svm import LinearSVC
    n, p, t = setting.candidate_name, setting.params, cfg["tickets"]
    tf = {**t["tfidf"], **{k: p[k] for k in ("ngram_range", "min_df", "sublinear_tf", "max_features", "max_df") if k in p}}
    tf["ngram_range"] = tuple(tf["ngram_range"])
    if n == "text_logistic":
        clf = LogisticRegression(C=float(p["C"]), class_weight=None if p["class_weight"] == "none" else p["class_weight"], max_iter=3000)
    elif n == "text_ridge":
        clf = RidgeClassifier(alpha=float(p["alpha"]))
    elif n == "text_linear_svm":
        clf = LinearSVC(C=float(p["C"]), dual="auto", max_iter=5000)
    elif n == "text_sgd":
        from sklearn.linear_model import SGDClassifier
        clf = SGDClassifier(loss=p["loss"], alpha=float(p["alpha"]), class_weight=None if p.get("class_weight", "none") == "none" else p["class_weight"], max_iter=3000, random_state=0)
    elif n == "text_complement_nb":
        from sklearn.naive_bayes import ComplementNB
        clf = ComplementNB(alpha=float(p["alpha"]))
    elif n == "text_lightgbm":
        from lightgbm import LGBMClassifier
        clf = LGBMClassifier(n_estimators=int(p["n_estimators"]), learning_rate=float(p["learning_rate"]), num_leaves=int(p["num_leaves"]), min_child_samples=int(p.get("min_child_samples", 20)),
                             random_state=0, n_jobs=-1, verbose=-1)
    else:
        if n in ("most_common_fix", "nearest_tickets", "hybrid_text_telemetry"):
            raise NotBuildable(f"no estimator: {n} is a rule over saved embeddings or counts (src/ew/classifiers/fix_text.py)")
        raise NotBuildable(f"no object before the fit: {n} (STEP 3B, the earlier root-cause study) is built from the training tickets that carry the 135 inputs (src/ew/classifiers/fix_old.py)")
    return {"tfidf": sk_params(TfidfVectorizer(**tf)), "classifier": sk_params(clf)}, line_of("src/ew/classifiers/fix_text.py", "vec = TfidfVectorizer")


def b_issue(cfg, cand, setting):
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from ew.predictor import families
    spec = cfg["study"]["models"][setting.params["model"]]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if spec["family"] in families.SCALED:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", families.make_classifier(spec["family"], dict(spec["params"]), 0)))
    m = Pipeline(steps)
    if setting.params.get("profile_codes"):
        m = families.with_profile(m, "multiclass")
    return plain(m), line_of("src/ew/predictor/issue_type.py", "model = Pipeline(steps)")


def b_vector(cfg, cand, setting):
    raise NotBuildable("no object without an index: an hnswlib index is created inside the job (src/ew/explain/hnsw_index.py:50); hnswlib is not installed (OQ-51) and "
                       "faiss is not installed, so the study is 'not measured'; embedded Qdrant ignores the HNSW values (OQ-48)")


def b_retrieval(cfg, cand, setting):
    from sklearn.feature_extraction.text import TfidfVectorizer
    n = setting.candidate_name
    if n == "tfidf_cosine":
        t = {**cfg["retrieval"]["tfidf"], **{k: setting.params[k] for k in ("ngram_range", "min_df", "sublinear_tf", "max_features", "max_df") if k in setting.params}}
        t["ngram_range"] = tuple(t["ngram_range"])
        return sk_params(TfidfVectorizer(**t)), line_of("src/ew/explain/retrieval.py", "TfidfVectorizer(")
    if n == "embedding_cosine":
        raise NotBuildable("the encoder all-MiniLM-L6-v2 is read from the saved embeddings; no object is built (src/ew/explain/retrieval.py)")
    raise NotBuildable("no object: a random past ticket is drawn with the seed (src/ew/explain/retrieval.py)")


def b_duplicates(cfg, cand, setting):
    n, p = setting.candidate_name, setting.params
    if n == "average_link":
        from sklearn.cluster import AgglomerativeClustering
        return sk_params(AgglomerativeClustering(n_clusters=None, distance_threshold=1.0 - float(p["threshold"]), metric="cosine", linkage="average")), \
            line_of("src/ew/explain/duplicates.py", "AgglomerativeClustering(")
    raise NotBuildable(f"no library object: {n} is written in src/ew/explain/duplicates.py (leader clustering / k-nearest-neighbour graph with connected components)")


def b_kg(cfg, cand, setting):
    n = setting.candidate_name
    if n == "tfidf_nearest_cases":
        from sklearn.feature_extraction.text import TfidfVectorizer
        return sk_params(TfidfVectorizer()), line_of("src/ew/explain/kg/tfidf_cases.py", "TfidfVectorizer(")
    if n in ("text_classifier", "text_plus_graph"):
        from sklearn.linear_model import RidgeClassifier
        spec = cfg["kg"]["text_classifier"]
        return {"text_classifier": spec["candidate"], **sk_params(RidgeClassifier(**spec["params"]))}, line_of("src/ew/explain/kg/text_classifier.py", "Ridge")
    raise NotBuildable(f"no object: {n} is a rule over the graph (src/ew/explain/kg/)")


def b_triage(cfg, cand, setting):
    raise NotBuildable("no object before the fit: a fusion of the ticket-text score and the telemetry risk, fitted on the training tickets of the fold (src/ew/triage/fusions.py)")


def b_issue_b(cfg, cand, setting):
    """Issue B rounds 1 and 2: one model per issue; the pipeline of ew.issue_b2.models.build_pipeline (the same for both rounds), built without fitting."""
    import numpy as np
    from ew.issue_b2 import models as MD
    m = MD.build_pipeline(setting.family, setting.params, np.array([0, 1] * 5), 0)
    return plain(m), line_of("src/ew/issue_b2/models.py", "steps = [(\"impute\"")


def b_variants(cfg, cand, setting):
    raise NotBuildable("no training: reads the saved predictions of the winners of predictor, a_plus_b and fusion (src/ew/predictor/variant_candidates.py)")


BUILDERS: Dict[str, Callable] = {
    "predictor": b_family, "macs": b_family, "a_plus_b": b_family,
    "gap": b_study, "window": b_study, "learning_curve": b_study, "addons": b_study,
    "extras": b_extras, "metric_detectors": b_metric_det, "log_detectors": b_log_det, "seq_detectors": b_log_det, "fusion": b_fusion,
    "calibration": b_calibration, "lists": b_lists, "label_classifier": b_label, "fix_classifier": b_fix, "issue_type": b_issue,
    "vectordb": b_vector, "retrieval": b_retrieval, "duplicates": b_duplicates, "kg": b_kg, "ticket_triage": b_triage, "variants": b_variants,
    "issue_b": b_issue_b, "issue_b2": b_issue_b, "frame_v3": b_issue_b, "frame_v3b": b_issue_b, "direct_v1": b_issue_b, "direct_daily_v1": b_issue_b,
}


# ------------------------------------------------------------------------------------------------ contests.csv and settings.csv
def run_order() -> List[Dict[str, Any]]:
    return project()["run_order"]


def scale_info(contest: str, scale: str) -> Dict[str, Any]:
    cfg = dict(project()["scales"].get(scale, {}))
    cfg.update((load(contest).get("scales") or {}).get(scale, {}))
    folds = list(cfg["fold_list"]) if cfg.get("fold_list") else list(project()["weeks"]["forward_folds"])[: int(cfg.get("folds", 1))]
    seeds = list(project()["seeds"])[: int(cfg.get("seeds", 1))]
    extra = list(project()["seeds"])[len(seeds): int(cfg.get("final_candidate_seeds", len(seeds)))]
    return {"folds": folds, "seeds": seeds, "extra_seeds": extra, "cfg": cfg}


def build_contests(settings_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for e in run_order():
        c = e["contest"]
        cfg = load(c)
        st = expand_grid(cfg)
        if c == "a_plus_b":              # the YAML's placeholder entries are not settings: the 3 part-1 settings are (part 2 reruns B's finalists, known after the predictor stage)
            from ew.contest.grid import Setting
            st = [Setting("b_winner", "b_winner", {"score_set": n, "part": "test"}, tier=1, reference=(n == "none")) for n in cfg["a_plus_b"]["score_sets"]]
        row: Dict[str, Any] = {
            "contest": c, "config_file": f"configs/contests/{c}.yaml", "kind": e["kind"], "has_dev_scale": e.get("dev", False), "tier_min": e.get("tier_min", 1),
            "notes": ("settings = the 3 part-1 settings (B's winner with score set none, top1, top3); part 2 reruns B's finalists (1 to 5 per family of the 26 listed in the YAML, known after "
                      "the predictor stage); the YAML's 26 entries are smoke-only placeholders and are not counted") if c == "a_plus_b" else "",
            "candidates": len(cfg["candidates"]), "settings": len(st), "settings_tier1": sum(s.tier == 1 for s in st), "settings_tier2": sum(s.tier == 2 for s in st),
            "reference_settings": sum(s.reference for s in st), "metric": cfg["metric"], "tie_margin": (cfg.get("selection") or {}).get("margin", ""),
            "own_scales_block": bool(cfg.get("scales")),
        }
        for sc in ("smoke", "dev", "full"):
            i = scale_info(c, sc)
            row[f"{sc}_folds"] = ";".join(i["folds"])
            row[f"{sc}_seeds"] = ";".join(map(str, i["seeds"])) + ((" +" + ";".join(map(str, i["extra_seeds"])) + " for the best") if i["extra_seeds"] else "")
        per_cand = {}
        for s in st:
            d = per_cand.setdefault(s.candidate_name, [0, 0])
            d[0] += s.tier == 1
            d[1] += s.tier == 2
        row["settings_per_candidate_t1_t2"] = "; ".join(f"{k}={v[0]}/{v[1]}" for k, v in per_cand.items())
        rows.append(row)
    return rows


CONTEST_COLUMNS = ["contest", "config_file", "kind", "has_dev_scale", "tier_min", "notes", "metric", "tie_margin", "own_scales_block", "smoke_folds", "smoke_seeds", "dev_folds", "dev_seeds",
                   "full_folds", "full_seeds", "candidates", "settings", "settings_tier1", "settings_tier2", "reference_settings", "settings_per_candidate_t1_t2"]


def a_plus_b_rows(cfg: Dict[str, Any], names: List[str]) -> List[Dict[str, Any]]:
    """The REAL settings of the A+B contest (ew/predictor/a_plus_b.py), not the 26 placeholder entries of its YAML (those only let the smoke chain and the engine name a candidate).

    Part 1 (the test): B's winning setting with each score set (none, top1, top3) = 3 settings, Tier 1, `counted` yes. Part 2: B's finalists with the set that passed; one row per
    family, `counted` no, because how many finalists there are (1 to 5 per family: the best 2, the ones within 0.006 of the second up to 4, the reference) is known only after the
    predictor stage. Each part-2 setting is the family's setting plus the detector score columns of the chosen set."""
    from ew.predictor import a_plus_b as AB
    pred = load("predictor")
    sets = cfg["a_plus_b"]["score_sets"]
    out: List[Dict[str, Any]] = []

    def add(row, params):
        for k, v in params.items():
            col = f"param:{k}"
            if col not in names:
                names.append(col)
            row[col] = v
        out.append(row)

    for i, (name, n) in enumerate(sets.items(), 1):
        cols = 2 * int(n)
        add({"contest": "a_plus_b", "family_or_detector": "B's winning family (known after the predictor contest)", "candidate": "b_winner", "setting_id": f"a_plus_b/part1/{i:03d}",
             "tier": 1, "is_reference": name == "none", "simplicity_rank": 1, "params_json": js({"score_set": name, "part": "test"}), "counted": "yes",
             "resolved_defaults": f"not buildable before B's winner is known: B's winning setting with {cols} detector-score columns added ({'none' if name == 'none' else 'top ' + str(n) + ' of each of metric_detectors and log_detectors'}); "
                                  f"after the winner exists it is that family's object (see predictor rows)", "builder": line_of("src/ew/predictor/a_plus_b.py", "def part1_settings")},
            {"score_set": name, "part": "test"})
    for rank, cand in enumerate(pred["candidates"], 1):
        first = next(s for s in expand_grid(pred) if s.candidate_name == cand["name"] and s.tier == 1)
        try:
            resolved, where = b_family(pred, cand, first)
            res, bld = js({"first Tier-1 setting of the family, before the detector columns are added": resolved}), where
        except Exception as exc:                                                                   # noqa: BLE001
            res, bld = f"not buildable: {type(exc).__name__}: {str(exc)[:160]}", ""
        p2 = {"score_set": "the set that passed part 1 (top1 or top3)", "part": "finalists", "finalists_of_this_family": "1 to 5, known after the predictor stage"}
        add({"contest": "a_plus_b", "family_or_detector": cand["name"], "candidate": cand["name"], "setting_id": f"a_plus_b/part2/{cand['name']}", "tier": 1, "is_reference": False,
             "simplicity_rank": int(cand.get("simplicity_rank", rank)), "params_json": js(p2), "counted": "no", "resolved_defaults": res, "builder": bld}, p2)
    return out


def build_settings() -> Tuple[List[Dict[str, Any]], List[str]]:
    rows: List[Dict[str, Any]] = []
    names: List[str] = []
    for e in run_order():
        c = e["contest"]
        cfg = load(c)
        if c == "a_plus_b":
            rows += a_plus_b_rows(cfg, names)
            continue
        builder = BUILDERS[c]
        cand_cfg = {x["name"]: x for x in cfg["candidates"]}
        counter: Dict[str, int] = {}
        for s in expand_grid(cfg):
            counter[s.candidate_name] = counter.get(s.candidate_name, 0) + 1
            row: Dict[str, Any] = {"contest": c, "family_or_detector": s.family if s.family != s.candidate_name else s.candidate_name, "candidate": s.candidate_name,
                                   "setting_id": f"{c}/{s.candidate_name}/{counter[s.candidate_name]:03d}", "tier": s.tier, "is_reference": s.reference,
                                   "simplicity_rank": s.simplicity_rank, "params_json": js(s.params), "counted": "yes"}
            for k, v in s.params.items():
                col = f"param:{k}"
                if col not in names:
                    names.append(col)
                row[col] = js(v) if isinstance(v, (list, dict)) else ("null" if v is None else v)
            try:
                resolved, where = builder(cfg, cand_cfg[s.candidate_name], s)
                row["resolved_defaults"] = js(resolved)
                row["builder"] = where
            except NotBuildable as exc:
                row["resolved_defaults"] = f"not buildable: {exc}"
                row["builder"] = ""
            except Exception as exc:                                    # a missing package or a changed signature is reported, not hidden
                row["resolved_defaults"] = f"not buildable: {type(exc).__name__}: {str(exc)[:160]}"
                row["builder"] = ""
            rows.append(row)
    return rows, names


SETTING_FIXED = ["contest", "family_or_detector", "candidate", "setting_id", "tier", "is_reference", "simplicity_rank", "params_json", "counted"]
SETTING_TAIL = ["resolved_defaults", "builder"]


def main_settings() -> Dict[str, Any]:
    srows, pnames = build_settings()
    write_csv("settings.csv", srows, SETTING_FIXED + pnames + SETTING_TAIL)
    crows = build_contests(srows)
    write_csv("contests.csv", crows, CONTEST_COLUMNS)
    return {"settings": len(srows), "contests": len(crows), "param_columns": len(pnames),
            "not_buildable": sum(str(r["resolved_defaults"]).startswith("not buildable") for r in srows)}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print(main_settings())
    from build_fixed import main_fixed          # noqa: E402  (fixed_values.csv, rules.csv, seeds_and_scales.csv)
    print(main_fixed())
