"""The label classifier (PLAN 8.1): a second opinion on the keyword rules, from the ticket text alone.

Seven families (logistic regression, linear SVM, SGD, multinomial and complement naive Bayes, ridge, passive aggressive; 33 settings) times
the TF-IDF grid (n-gram (1,1) or (1,2) x min_df 1 or 3 x sublinear on or off = 8) = 264 runs, plus sentence embeddings (all-MiniLM-L6-v2)
with logistic regression, C 0.1, 1, 10. The label is "hardware fix" against "software fix" by the ticket's resolution class. Every run is
fitted on the tickets of the weeks before the fold's week and scored on that week's tickets whose template was not in the training
tickets (ew.classifiers.label_data), so a template is never in both. Decided by ROC-AUC on those unseen templates; reported: PR-AUC, macro
and micro F1, the confusion matrix (threshold 0.5 on a probability, 0 on a margin), the number of validation tickets and templates.
Ported from _archive/old_src/orion_ew/selection/text.py and models/estimators.py (TEXT_FAMILIES). Settings: configs/contests/label_classifier.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, PassiveAggressiveClassifier, RidgeClassifier, SGDClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ew.classifiers import tickets as T
from ew.contest.candidate import Candidate
from ew.evaluation import metrics as M
from ew.predictor.families import plain_params

TFIDF_KEYS = ("ngram_range", "min_df", "sublinear_tf", "max_features", "max_df")          # max_features and max_df are settings since EXTENDED_GRIDS


def make_classifier(family: str, p: Dict[str, Any], seed: int):
    if family == "logistic_regression":
        return LogisticRegression(max_iter=3000, **p)
    if family == "linear_svm":
        return LinearSVC(dual="auto", max_iter=5000, **p)
    if family == "sgd":
        return SGDClassifier(max_iter=3000, random_state=seed, **p)
    if family == "multinomial_nb":
        return MultinomialNB(**p)
    if family == "complement_nb":
        return ComplementNB(**p)
    if family == "ridge":
        return RidgeClassifier(**p)
    if family == "lightgbm":                                  # EXTENDED_GRIDS: gradient boosting on the TF-IDF matrix (sparse input)
        from lightgbm import LGBMClassifier
        return LGBMClassifier(random_state=seed, n_jobs=-1, verbose=-1, **p)
    if family == "passive_aggressive":
        return PassiveAggressiveClassifier(max_iter=3000, random_state=seed, **p)
    raise ValueError(f"unknown family '{family}'")


def split_params(params: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """(TF-IDF settings, classifier settings) of a setting; class_weight 'none' means None."""
    tf = {k: params[k] for k in TFIDF_KEYS if k in params}
    if "ngram_range" in tf:
        tf["ngram_range"] = tuple(tf["ngram_range"])
    clf = {k: v for k, v in params.items() if k not in TFIDF_KEYS}
    if clf.get("class_weight") == "none":
        clf["class_weight"] = None
    return tf, clf


def scores_of(model, x) -> Tuple[np.ndarray, float]:
    """(score, decision threshold): the positive-class probability with threshold 0.5, or the margin with threshold 0."""
    if hasattr(model, "predict_proba"):
        return model.predict_proba(x)[:, 1], 0.5
    return model.decision_function(x), 0.0


class LabelTextCandidate(Candidate):
    """One family; the TF-IDF grid is part of each setting. `minilm_logistic` reads sentence embeddings instead of TF-IDF."""

    def __init__(self, family: str, simplicity_rank: int, cfg: Dict[str, Any], store=None):
        super().__init__(name=family, family=family, simplicity_rank=simplicity_rank,
                         requires={"minilm_logistic": ("sklearn", "sentence_transformers"), "lightgbm": ("sklearn", "lightgbm")}.get(family, ("sklearn",)))
        self.cfg, self.tcfg, self.store = cfg, cfg["text"], store

    def _embed(self, table: pd.DataFrame) -> np.ndarray:
        from ew.explain.embed import EmbeddingStore
        store = self.store or EmbeddingStore()
        text = T.embedding_text(table)
        by_number = dict(zip(table["number"], text))
        return store.get(table["number"].tolist(), lambda miss: [by_number[n] for n in miss]).astype("float32")

    def fit_score(self, train, valid, params, seed):
        y_tr, y_va = train["label"].to_numpy(int), valid["label"].to_numpy(int)
        if self.family == "minilm_logistic":
            model = LogisticRegression(max_iter=3000, **split_params(params)[1])
            x_tr, x_va = self._embed(train), self._embed(valid)
            model.fit(x_tr, y_tr)
        else:
            tf, clf = split_params(params)
            model = Pipeline([("tfidf", TfidfVectorizer(**{"max_features": int(self.tcfg["tfidf_max_features"]), **tf})),         # a setting may give its own max_features
                              ("clf", make_classifier(self.family, clf, seed))])
            x_tr, x_va = T.model_text(train).to_numpy(), T.model_text(valid).to_numpy()
            model.fit(x_tr, y_tr)
        score, thr = scores_of(model, x_va)
        pred = (score >= thr).astype(int)
        two = 0 < y_va.sum() < len(y_va)
        m: Dict[str, Any] = {"roc_auc": float(roc_auc_score(y_va, score)) if two else float("nan"),
                             "pr_auc": float(average_precision_score(y_va, score)) if two else float("nan"),
                             **M.f1_scores(y_va, pred), "accuracy": float((pred == y_va).mean()) if len(y_va) else float("nan"),
                             "confusion_matrix": M.confusion(y_va, pred), "threshold": thr,
                             "n_valid_tickets": int(len(y_va)), "n_valid_templates": int(valid.attrs.get("n_templates", valid["template"].nunique())),
                             "n_train_templates": int(train.attrs.get("n_templates", train["template"].nunique())),
                             "valid_positive_share": float(y_va.mean()) if len(y_va) else float("nan")}
        preds = pd.DataFrame({"pc_key": valid["ticket_key"].to_numpy(), "ref_day": pd.to_datetime(valid["opened_at"]).dt.strftime("%Y-%m-%d").to_numpy(),
                              "label": y_va, "score": score, "pred": pred, "week": valid["week"].to_numpy()})     # pc_key holds the salted ticket key
        return preds, m, plain_params(model)


def make_label_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: LabelTextCandidate(c["name"], int(c.get("simplicity_rank", 1)), cfg) for c in cfg["candidates"]}
