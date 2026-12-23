"""The fix classifier (PLAN 8.2): the likely fix of a ticket, six kinds of candidate and the reference.

  most_common_fix   always the most common fix of the training tickets (the reference)
  text_logistic     TF-IDF + logistic regression, C 1, 3, 10, 30 x class weight none or balanced
  text_ridge        TF-IDF + ridge classifier, alpha 0.3, 1, 3
  text_linear_svm   TF-IDF + linear SVM, C 0.1, 0.3, 1
  nearest_tickets   the k most similar past tickets by embedding (k 1, 3, 5, 10, 20, 40), votes uniform or weighted by similarity
  hybrid_text_telemetry  similarity = alpha * text similarity + (1 - alpha) * telemetry similarity (alpha 0.5, 0.7, 0.9); needs the 135 inputs
                    of the past ticket's case row, so its pool is the training tickets that have them
Classes with fewer than `min_class_cases` training tickets are merged into one class. Every candidate returns a score for every class; the
metrics are macro and micro F1, top-1 and top-3 accuracy, the confusion matrix and the reference's top-1 and top-3 (ew.evaluation.metrics).
Selection (macro-F1 with a top-3 floor) is in decide_fix(). Ported from the v4/v5.3 fix study (_archive/old_src/orion_ew/ticketside/fusion.py).
Settings: configs/contests/fix_classifier.yaml.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, RidgeClassifier
from sklearn.svm import LinearSVC

from ew.cases import features as F
from ew.classifiers import tickets as T
from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.core import paths
from ew.evaluation import metrics as M
from ew.predictor.families import plain_params


def merged_classes(y_train: pd.Series, min_cases: int, merged: str) -> Tuple[List[str], pd.Series]:
    """(classes, labels with the small classes replaced by `merged`)."""
    counts = y_train.value_counts()
    keep = set(counts[counts >= min_cases].index)
    lab = y_train.where(y_train.isin(keep), merged)
    classes = sorted(set(lab))
    return classes, lab


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def align(proba: np.ndarray, fitted: np.ndarray, classes: List[str]) -> np.ndarray:
    """Columns of proba (classes in `fitted` order) placed in the order of `classes`; a class the model never saw gets 0."""
    out = np.zeros((proba.shape[0], len(classes)))
    for j, c in enumerate(fitted):
        out[:, classes.index(str(c))] = proba[:, j]
    return out


def telemetry_matrix(df: pd.DataFrame, fill: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """135 inputs filled with the training median and standardised (ew.cases.features order)."""
    x = df[F.FEATURE_COLS].to_numpy(dtype=float)
    x = np.where(np.isnan(x), fill[None, :], x)
    return np.clip((x - mean) / std, -10, 10)


def cosine_rows(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    b = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
    return a @ b.T


def vote(sim: np.ndarray, labels: np.ndarray, classes: List[str], k: int, weighting: str) -> np.ndarray:
    """Class scores from the k most similar training tickets (vote shares). sim: [n_query, n_pool]."""
    k = min(k, sim.shape[1])
    top = np.argpartition(-sim, k - 1, axis=1)[:, :k]
    idx = {c: j for j, c in enumerate(classes)}
    out = np.zeros((sim.shape[0], len(classes)))
    for i in range(sim.shape[0]):
        w = np.maximum(sim[i, top[i]], 1e-6) if weighting == "similarity" else np.ones(k)
        for t, wt in zip(top[i], w):
            out[i, idx[labels[t]]] += wt
        out[i] /= out[i].sum()
    return out


TEXT_MODELS = ("text_logistic", "text_ridge", "text_linear_svm", "text_sgd", "text_complement_nb", "text_lightgbm")
TFIDF_SETTING_KEYS = ("ngram_range", "min_df", "sublinear_tf", "max_features", "max_df")


class FixCandidate(Candidate):
    def __init__(self, name: str, family: str, simplicity_rank: int, cfg: Dict[str, Any], store=None):
        needs = ("sklearn", "sentence_transformers") if name in ("nearest_tickets", "hybrid_text_telemetry") else (("sklearn", "lightgbm") if name == "text_lightgbm" else ("sklearn",))
        super().__init__(name=name, family=family, simplicity_rank=simplicity_rank, requires=needs)
        self.cfg, self.t, self.store = cfg, cfg["tickets"], store
        from ew.classifiers import fix_old
        self.scope = fix_old.scope_of(name)          # "device": the device-scope board of the earlier study, "device_extra": its feature-set board (ew.classifiers.fix_old, fix_extra)

    # ---------------------------------------------------------------------------------------- embeddings
    def _embed(self, table: pd.DataFrame) -> np.ndarray:
        from ew.explain.embed import EmbeddingStore
        store = self.store or EmbeddingStore()
        text = T.embedding_text(table)
        by_number = dict(zip(table["number"], text))
        return store.get(table["number"].tolist(), lambda miss: [by_number[n] for n in miss]).astype("float32")

    def scores(self, train: pd.DataFrame, valid: pd.DataFrame, params: Dict[str, Any], classes: List[str], y: np.ndarray, seed: int):
        """(class scores [n_valid, n_classes], resolved params)."""
        n = self.name
        from ew.classifiers import fix_old
        if fix_old.is_old(n):
            return fix_old.scores(self, n, train, valid, params, classes, y, seed)
        if n == "most_common_fix":
            freq = pd.Series(y).value_counts()
            row = np.array([freq.get(c, 0) for c in classes], dtype=float)
            return np.tile(row / row.sum(), (len(valid), 1)), {"most_common": classes[int(np.argmax(row))]}
        if n in TEXT_MODELS:
            tf = {**self.t["tfidf"], **{k: params[k] for k in TFIDF_SETTING_KEYS if k in params}}           # a setting may give its own TF-IDF values (EXTENDED_GRIDS)
            tf["ngram_range"] = tuple(tf["ngram_range"])
            vec = TfidfVectorizer(**tf)
            x_tr = vec.fit_transform(T.model_text(train))
            x_va = vec.transform(T.model_text(valid))
            if n == "text_logistic":
                cw = None if params["class_weight"] == "none" else params["class_weight"]
                clf = LogisticRegression(C=float(params["C"]), class_weight=cw, max_iter=3000)
            elif n == "text_ridge":
                clf = RidgeClassifier(alpha=float(params["alpha"]))
            elif n == "text_sgd":
                from sklearn.linear_model import SGDClassifier
                cw = None if params.get("class_weight", "none") == "none" else params["class_weight"]
                clf = SGDClassifier(loss=params["loss"], alpha=float(params["alpha"]), class_weight=cw, max_iter=3000, random_state=seed)
            elif n == "text_complement_nb":
                from sklearn.naive_bayes import ComplementNB
                clf = ComplementNB(alpha=float(params["alpha"]))
            elif n == "text_lightgbm":
                from lightgbm import LGBMClassifier
                clf = LGBMClassifier(n_estimators=int(params["n_estimators"]), learning_rate=float(params["learning_rate"]), num_leaves=int(params["num_leaves"]),
                                     min_child_samples=int(params.get("min_child_samples", 20)), random_state=seed, n_jobs=-1, verbose=-1)
            else:
                clf = LinearSVC(C=float(params["C"]), dual="auto", max_iter=5000)
            clf.fit(x_tr, y)
            raw = clf.predict_proba(x_va) if hasattr(clf, "predict_proba") else softmax(np.atleast_2d(clf.decision_function(x_va)))
            return align(raw, clf.classes_, classes), {**plain_params(clf), "tfidf": {k: str(v) for k, v in tf.items()}}
        if n == "nearest_tickets":
            pool = train[train["nn_eligible"]].reset_index(drop=True)
            labels = y[train["nn_eligible"].to_numpy()]
            sim = cosine_rows(self._embed(valid), self._embed(pool))
            return vote(sim, labels, classes, int(params["k"]), params["weighting"]), {"pool": int(len(pool)), **params}
        if n == "hybrid_text_telemetry":
            pool = train[train["has_telemetry"]].reset_index(drop=True)
            labels = y[train["has_telemetry"].to_numpy()]
            tel = pool[F.FEATURE_COLS].to_numpy(dtype=float)
            fill = np.nanmedian(tel, axis=0)
            fill = np.where(np.isnan(fill), 0.0, fill)
            filled = np.where(np.isnan(tel), fill[None, :], tel)
            mean, std = filled.mean(axis=0), np.maximum(filled.std(axis=0), 1e-6)
            a = float(params["alpha"])
            st = (cosine_rows(self._embed(valid), self._embed(pool)) + 1) / 2
            tt = (cosine_rows(telemetry_matrix(valid, fill, mean, std), telemetry_matrix(pool, fill, mean, std)) + 1) / 2
            h = self.t["hybrid"]
            return vote(a * st + (1 - a) * tt, labels, classes, int(params.get("k", h["k"])), params.get("weighting", h["weighting"])), {"pool": int(len(pool)), **h, **params}
        raise ValueError(f"unknown candidate '{n}'")

    # ---------------------------------------------------------------------------------------- one job
    def fit_score(self, train, valid, params, seed):
        if len(valid) == 0:
            raise ValueError("no validation ticket with a known fix in this fold (nothing to score)")
        classes, lab = merged_classes(train["resolution"].astype(str), int(self.t["min_class_cases"]), self.t["merged_class"])
        y = lab.to_numpy()
        y_va = valid["resolution"].astype(str).where(valid["resolution"].astype(str).isin(set(classes)), self.t["merged_class"]).to_numpy()
        if self.t["merged_class"] not in classes and (y_va == self.t["merged_class"]).any():
            classes = sorted(classes + [self.t["merged_class"]])
        if self.scope == "device_extra":             # the feature-set board: the extra Orion metrics of the case row's window; only tickets with extra data are scored (the earlier study kept the cases with extra data)
            from ew.classifiers import fix_extra as FX, fix_old
            from ew.contest.candidate import Skip
            es = FX.settings(self.t)
            key = ("extra", fix_old.signature(train["ticket_key"].to_numpy(), valid["ticket_key"].to_numpy()))
            train, valid = fix_old.cached(key, lambda: FX.attach(train, valid, es))
            train = train.assign(has_telemetry=train["has_telemetry"].to_numpy(bool) & train["has_extra"].to_numpy(bool))
            have = valid["has_extra"].to_numpy(bool)
            if not have.any():
                raise Skip("not judged: no validation ticket has extra Orion data in its window")
            valid, y_va = valid[have].reset_index(drop=True), y_va[have]
        if self.scope in ("device", "device_extra"):                  # the device board: the fix classes a device-health alert can lead to, in training and in validation (the earlier board Cd)
            from ew.contest.candidate import Skip
            device = [c for c in classes if c in set(self.t["old_study"]["device_scope"])]
            keep_tr, keep_va = np.isin(y, device), np.isin(y_va, device)
            if len(device) < 2 or not keep_va.any():
                raise Skip(f"not judged: {len(device)} device-scope fix class(es) in training and {int(keep_va.sum())} validation ticket(s) of a device-scope class")
            train, y, valid, y_va, classes = train[keep_tr].reset_index(drop=True), y[keep_tr], valid[keep_va].reset_index(drop=True), y_va[keep_va], device
        proba, resolved = self.scores(train, valid, params, classes, y, seed)
        m = M.classification_metrics(y_va, proba, classes)
        freq = pd.Series(y).value_counts()
        ref = np.tile([freq.get(c, 0) for c in classes], (len(valid), 1)).astype(float)
        rt = M.topk_accuracy(y_va, ref, classes)
        m.update({"reference_top1": rt["top1"], "reference_top3": rt["top3"], "n_valid_tickets": int(len(valid)), "n_train_tickets": int(len(train)),
                  "n_classes": len(classes), "n_valid_in_merged_class": int((y_va == self.t["merged_class"]).sum()), "scope": self.scope})
        order = np.argsort(-proba, axis=1, kind="mergesort")[:, :3]
        preds = pd.DataFrame({"pc_key": valid["ticket_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": 1, "score": proba.max(axis=1), "true_class": y_va, "pred_class": np.asarray(classes)[order[:, 0]],
                              "top3": [json.dumps([classes[j] for j in o]) for o in order]})
        return preds, m, resolved


def make_fix_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: FixCandidate(c["name"], c["family"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}


def _fix_board(rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """One board of the fix contest: the floor, the tie and switching rules among the settings that pass it. None when no setting of the board has a score."""
    from ew.predictor import studies
    table = selector.setting_table(rows, scale, rules["metric"])
    if not table:
        return None
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    top3, ref3 = {}, []
    for r in ok.itertuples():
        sid = f"{r.candidate}|{json.dumps(json.loads(r.params_json)['setting'], sort_keys=True)}"
        m = json.loads(r.metrics_json)
        top3.setdefault(sid, []).append(m.get("top3", np.nan))
        ref3.append(m.get("reference_top3", np.nan))
    floor = float(np.nanmean(ref3)) if ref3 else float("nan")
    for e in table:
        sid = f"{e['candidate']}|{json.dumps(e['setting'], sort_keys=True)}"
        e["mean_top3"] = float(np.nanmean(top3.get(sid, [np.nan])))
        e["passes_floor"] = bool(e["mean_top3"] >= floor - 1e-12) or e["candidate"] == "most_common_fix"
    passing = [e for e in table if e["passes_floor"]]
    winner, rule, tie, runner_up = selector.pick_winner(passing or table, rules["margin"], rules["switching"])
    return {"winner": dict(studies._brief(winner), candidate=winner["candidate"], mean_top3=winner["mean_top3"]), "rule": rule, "tie_flag": tie,
            "runner_up": dict(studies._brief(runner_up), candidate=runner_up["candidate"]) if runner_up else None,
            "top3_floor": floor, "floor_rule": "mean top-3 accuracy at least that of always the most common fix",
            "settings": [dict(studies._brief(e), candidate=e["candidate"], mean_top3=e["mean_top3"], passes_floor=e["passes_floor"]) for e in selector.rank(table)]}


def decide_fix(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Macro-F1 with a top-3 floor: a candidate can win only if its mean top-3 accuracy is at least the reference's. Tie and switching rules apply
    among the settings that pass the floor. winner.json lists every setting with its floor verdict.

    The candidates whose name ends in `_device` (the device-scope board of the earlier study) are scored on other validation tickets (only the fix classes a device-health alert
    can lead to), so their top-3 floor is their own and they never compete for the winner: the winner is chosen among the all-cause candidates, and the best device-scope
    candidate is written beside it as `device_scope` (same fields; its floor is that of always the most common device-scope fix). The candidates ending in `_device_extra` (the earlier
    feature-set study: device-scope classes, only the tickets with extra Orion data) form a third board, `device_extra_scope`, with its own floor."""
    from ew.predictor import studies
    names = rows["candidate"].astype(str) if len(rows) else pd.Series([], dtype=str)
    is_extra, is_device = names.str.endswith("_device_extra"), names.str.endswith("_device")
    main = _fix_board(rows[~is_device & ~is_extra], scale, rules)
    if main is None:
        return None
    device = _fix_board(rows[is_device], scale, rules)
    extra = _fix_board(rows[is_extra], scale, rules)
    return studies.write_outcome(contest, scale, {**main, "device_scope": device,
                                                  "device_scope_note": "scored on the validation tickets of device-scope fix classes only; never a candidate for the winner above",
                                                  "device_extra_scope": extra,
                                                  "device_extra_scope_note": "the feature-set board of the earlier study: device-scope fix classes, validation tickets with extra Orion data in their window only; its settings differ in the inputs (setting feature_set); never a candidate for the winner above"})
