"""The three plug-in interfaces every later step uses (direct_v1, 29 Oct 2026).

One interface per part of an architecture:
  Classifier  fit(X, y, weights) / predict_proba(X)          the DIRECT architecture: one classifier per issue on the inputs; also the fusion classifier of the MIXED architecture
  Detector    fit(X_family) / score(X_family)                the MIXED architecture: a detector per input family, fitted on healthy rows, scoring how unusual a row is
  KGRanker    fit(graph, before_date) / rank(pc, issue, day, k)   both architectures end with the knowledge graph (KG)
An algorithm is ONE small class in src/ew/algos/<part>/<name>.py, registered by name with `@register("<part>", "<name>")`; its library, fixed parameters, search grid and default setting are one
entry of configs/algorithms.yaml. Changing an algorithm or a parameter is an edit of that file or `--algo <name> --params key=value` on the command line: no code change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Sequence

import numpy as np


class Algorithm(ABC):
    """Common part: the parameters the class was built with, the seed, and the resolved library parameters after a fit (written to the run record)."""

    part = ""
    name = ""

    def __init__(self, params: Optional[Dict[str, Any]] = None, seed: int = 0):
        self.params: Dict[str, Any] = dict(params or {})
        self.seed = int(seed)
        self.model: Any = None

    def resolved_params(self) -> Dict[str, Any]:
        """Every parameter of the fitted library object, as plain values (what the run record stores). The default is the parameter dictionary the class was built with."""
        return dict(self.params)

    def library_versions(self) -> Dict[str, str]:
        return {}


class Classifier(Algorithm):
    """One binary classifier (one issue versus the rest)."""

    part = "classifier"

    @abstractmethod
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "Classifier":
        """X [rows, inputs] float (NaN = missing), y [rows] 0/1, weights [rows] or None (rows are then equal)."""

    @abstractmethod
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Probability of the positive class, shape [rows] (not the two-column scikit-learn layout)."""

    def importance(self, columns: Sequence[str]) -> Dict[str, float]:
        """Importance of each input after the fit ('gain' where the library has it); empty when the algorithm has none."""
        return {}


class Detector(Algorithm):
    """A detector of one family of inputs (MIXED architecture): fitted on the rows of healthy PCs, a higher score = more unusual."""

    part = "detector"

    @abstractmethod
    def fit(self, X_family: np.ndarray) -> "Detector":
        """X_family [rows, inputs of the family] float (NaN = missing)."""

    @abstractmethod
    def score(self, X_family: np.ndarray) -> np.ndarray:
        """Anomaly score [rows], higher = more unusual."""


class KGRanker(Algorithm):
    """The knowledge-graph ranker (last step of both architectures): from the graph of earlier tickets and fixes, the k best entries for a PC and issue on a day."""

    part = "kg"

    @abstractmethod
    def fit(self, graph: Any, before_date: Any) -> "KGRanker":
        """Use only what is dated before `before_date` (the alert day): never a later ticket."""

    @abstractmethod
    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        """The k best entries (fixes) for the PC, issue and day, best first."""


class Embedder(Algorithm):
    """Text -> vectors (kg_v1): local model, nothing leaves the machine."""

    part = "embedder"

    @abstractmethod
    def fit(self, texts: Sequence[str]) -> "Embedder":
        """Nothing is learned by a pre-trained model; loads the model."""

    @abstractmethod
    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """float32 [n, d], rows normalised to length 1 (cosine = dot product)."""


class VectorStore(Algorithm):
    """Exact nearest-neighbour store of normalised vectors with a numeric payload (kg_v1). Local only (no server)."""

    part = "vector_store"

    @abstractmethod
    def fit(self, vectors: np.ndarray, ids: np.ndarray, payload: Optional[dict] = None) -> "VectorStore":
        """vectors [n, d] float32 normalised, ids [n] int64, payload {name: array [n]} (numbers)."""

    @abstractmethod
    def search(self, queries: np.ndarray, k: int, before_day: Optional[float] = None) -> tuple:
        """(ids [q, k], cosine [q, k]) of the k nearest vectors, best first; with before_day only vectors whose payload `day` is below it (ids -1 / score -1 where fewer)."""

    def size_on_disk(self) -> int:
        return 0


class Grouper(Algorithm):
    """Clusters ticket vectors into incident groups (kg_v1)."""

    part = "grouper"

    @abstractmethod
    def fit(self, vectors: np.ndarray) -> "Grouper":
        """Cluster the vectors (one issue at a time); keeps the centroids."""

    @abstractmethod
    def assign(self, vectors: np.ndarray) -> tuple:
        """(group number [n], cosine to its centroid [n]); group -1 where no centroid is within the distance threshold."""


class Explainer(Algorithm):
    """Reasons for a score (explain_v1): per row, the contribution of every input to the score of one model."""

    part = "explainer"

    @abstractmethod
    def fit(self, model: Any, columns: Sequence[str]) -> "Explainer":
        """model: the fitted model of one issue; columns: the names of its inputs."""

    @abstractmethod
    def explain(self, X: np.ndarray) -> np.ndarray:
        """Contributions [rows, inputs + 1] in the units of the model's raw output (the last column is the base value); a positive value pushes the score up."""


class TierPolicy(Algorithm):
    """Splits the alerts of a weekly fleet list into tiers by action (tiers_v1)."""

    part = "tier_policy"

    @abstractmethod
    def fit(self, config: dict) -> "TierPolicy":
        """config: the `default` block of configs/alert_tiers.yaml."""

    @abstractmethod
    def build(self, source: Any, **kw: Any) -> dict:
        """The alerts of every tier ({tier name: DataFrame with columns pc, issue, ad}) for a score source and a budget choice."""


INTERFACES = {"classifier": Classifier, "detector": Detector, "kg": KGRanker, "embedder": Embedder, "vector_store": VectorStore, "grouper": Grouper, "explainer": Explainer, "tier_policy": TierPolicy}
