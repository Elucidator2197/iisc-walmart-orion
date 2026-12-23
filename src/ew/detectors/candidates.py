"""Detector candidates for the engine: one class that fits a detector on the healthy rows of a fold's training weeks and scores the
validation rows (PLAN 5, 7.4), for the contests metric_detectors and log_detectors.

fit_score(train, valid, params, seed): healthy rows = training rows with label 0 (after the purge, unweighted); the detector never
sees validation rows. Returns the validation scores as predictions (a declared-missing score is NaN and stays NaN), every measure of
ew.evaluation.metrics on the scored rows (ROC-AUC, PR-AUC, precision at the top 5%, F1 and confusion matrix at the best F1, NAB with a
threshold from the training weeks, false alarms per 1,000 PC-days at the top 5% and at best F1, lead time, Recall and Precision at 50),
the number of rows scored and missing, and for the log contest the Critical-event and 3-to-9-day ticket labels beside the R1 label.
The registry maps a candidate name to its detector class (one file per algorithm under ew/detectors/metric and ew/detectors/log).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from ew.contest.candidate import Candidate, Skip
from ew.detectors.base import Detector, RowViews
from ew.evaluation import metrics as M
from ew.evaluation import nab


def registry() -> Dict[str, Callable[..., Detector]]:
    from ew.detectors.log.count_iforest import CountIsolationForestDetector
    from ew.detectors.log.count_lof import CountLOFDetector
    from ew.detectors.log.count_rarity import CountRarityDetector
    from ew.detectors.log.count_tfidf_iforest import CountTfidfIsolationForestDetector
    from ew.detectors.log.count_tfidf_lof import CountTfidfLOFDetector
    from ew.detectors.log.count_tfidf_pca import CountTfidfPCADetector
    from ew.detectors.log.count_pca import CountPCADetector
    from ew.detectors.log.lstm import LSTMDetector
    from ew.detectors.log.markov import MarkovDetector
    from ew.detectors.log.rate_cusum import RateCUSUMDetector
    from ew.detectors.log.rate_zscore import RateZScoreDetector
    from ew.detectors.log.rule_any_critical import AnyCriticalRule
    from ew.detectors.log.rule_volume import VolumeRule
    from ew.detectors.metric.autoencoder import AutoencoderDetector
    from ew.detectors.metric.copod import COPODDetector
    from ew.detectors.metric.deep_svdd import DeepSVDDDetector
    from ew.detectors.metric.ecod import ECODDetector
    from ew.detectors.metric.elliptic_envelope import EllipticEnvelopeDetector
    from ew.detectors.metric.half_space_trees import HalfSpaceTreesDetector
    from ew.detectors.metric.hbos import HBOSDetector
    from ew.detectors.metric.knn_distance import KNNDistanceDetector
    from ew.detectors.metric.cusum import CUSUMDetector
    from ew.detectors.metric.ewma import EWMADetector
    from ew.detectors.metric.iforest import IsolationForestDetector
    from ew.detectors.metric.lof import LOFDetector
    from ew.detectors.metric.ocsvm import OneClassSVMDetector
    from ew.detectors.metric.pca import PCADetector
    from ew.detectors.metric.unusual_count import UnusualCountDetector
    from ew.detectors.metric.zscore import ZScoreDetector
    return {"iforest": IsolationForestDetector, "pca": PCADetector, "unusual_count": UnusualCountDetector, "cusum": CUSUMDetector,
            "zscore": ZScoreDetector, "ewma": EWMADetector, "lof": LOFDetector, "ocsvm": OneClassSVMDetector,
            "autoencoder": AutoencoderDetector, "count_pca": CountPCADetector, "count_iforest": CountIsolationForestDetector,
            "count_lof": CountLOFDetector, "simple_rule_volume": VolumeRule, "simple_rule_any_critical": AnyCriticalRule,
            "markov": MarkovDetector, "lstm": LSTMDetector, "elliptic_envelope": EllipticEnvelopeDetector, "knn_distance": KNNDistanceDetector,
            "hbos": HBOSDetector, "copod": COPODDetector, "ecod": ECODDetector, "half_space_trees": HalfSpaceTreesDetector, "count_tfidf_pca": CountTfidfPCADetector, "count_tfidf_iforest": CountTfidfIsolationForestDetector,
            "count_tfidf_lof": CountTfidfLOFDetector, "count_rarity": CountRarityDetector, "rate_zscore": RateZScoreDetector, "rate_cusum": RateCUSUMDetector, "deep_svdd": DeepSVDDDetector}


SEQUENCE = {"markov", "lstm"}
REQUIRES = {"hbos": ("pyod",), "copod": ("pyod",), "ecod": ("pyod",), "deep_svdd": ("pyod", "torch")}


class DetectorCandidate(Candidate):
    """One detector kind; the settings come from the contest YAML."""

    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any], seq_provider: Optional[Callable[[Dict[str, Any]], Any]] = None):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=REQUIRES.get(name, ("sklearn",)))
        self.cfg, self.dcfg, self.thresholds = cfg, cfg["detectors"], cfg["thresholds"]
        self.seq_provider = seq_provider

    def make(self, params: Dict[str, Any]) -> Detector:
        cls = registry()[self.name]
        if self.name in SEQUENCE:
            if self.seq_provider is None:
                raise RuntimeError(f"{self.name} needs the template events (set seq_provider; see ew.detectors.log.events)")
            return cls(params, self.seq_provider(params))
        return cls(params)

    def healthy(self, train: pd.DataFrame) -> pd.DataFrame:
        return train[train["label"] == 0].reset_index(drop=True)

    def fit_score(self, train, valid, params, seed):
        if len(self.healthy(train)) == 0:
            raise Skip("no healthy training rows in this fold")
        det = self.make(params)
        det.fit(RowViews(self.healthy(train), self.dcfg), seed)
        vviews = RowViews(valid, self.dcfg)
        score = det.score(vviews)
        ok = ~np.isnan(score)
        metrics: Dict[str, Any] = {"rows_scored": int(ok.sum()), "rows_missing": int((~ok).sum()), "roc_auc": float("nan")}
        if ok.any():
            sub = valid[ok].reset_index(drop=True)
            m = M.fold_metrics(sub, score[ok], self.thresholds)
            metrics.update(m)
            metrics["rows_scored"], metrics["rows_missing"] = int(ok.sum()), int((~ok).sum())
            metrics.update(self._nab(det, train, sub, score[ok], seed))
            if self.cfg["contest"] in ("log_detectors", "seq_detectors"):
                metrics.update(self._alt_labels(sub, score[ok]))
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": valid["label"].to_numpy(int), "score": score})
        return preds, metrics, det.resolved_params()

    def _nab(self, det: Detector, train: pd.DataFrame, sub: pd.DataFrame, score: np.ndarray, seed: int) -> Dict[str, Any]:
        n = int(self.thresholds.get("nab_train_sample", 0))
        if not n:
            return {}
        idx = np.sort(np.random.RandomState(seed).choice(len(train), min(n, len(train)), replace=False))
        tr = train.iloc[idx].reset_index(drop=True)
        s_tr = det.score(RowViews(tr, self.dcfg))
        ok = ~np.isnan(s_tr)
        if not ok.any():
            return {}
        thr = nab.threshold_from_training(s_tr[ok], tr["weight"].to_numpy(float)[ok])
        return {**nab.nab_scores(sub, score, thr), "nab_threshold": thr}

    def _alt_labels(self, sub: pd.DataFrame, score: np.ndarray) -> Dict[str, Any]:
        from ew.detectors import labels_alt as LA
        out: Dict[str, Any] = {}
        for name, y in (("critical", LA.critical_label(sub, self.dcfg)), ("ticket_3_9", LA.ticket_label(sub, self.dcfg))):
            out[f"label_{name}_cases"] = int(y.sum())
            if 0 < y.sum() < len(y):
                out[f"roc_auc_{name}"] = float(roc_auc_score(y, score))
                out[f"pr_auc_{name}"] = float(average_precision_score(y, score))
                out[f"precision_at_top_fraction_{name}"] = M.precision_at_fraction(y, score, float(self.thresholds["top_fraction"]))
            else:
                out[f"roc_auc_{name}"] = out[f"pr_auc_{name}"] = float("nan")
        return out


def make_candidates(cfg: Dict[str, Any], seq_provider=None) -> Dict[str, DetectorCandidate]:
    return {c["name"]: DetectorCandidate(c["name"], int(c.get("simplicity_rank", 1)), cfg, seq_provider) for c in cfg["candidates"]}
