"""Candidate interface for the Orion Early Warning contest engine.

Every algorithm in a contest implements this interface:
- name: Unique candidate identifier
- family: Algorithmic family
- simplicity_rank: Integer rank where lower values denote simpler models (used to break ties)
- requires: package names that must be importable (else the job is stored as skipped)
- fit_score(train, valid, params, seed): Trains on train, evaluates on valid, returns (predictions, metrics, resolved_params)
"""

from __future__ import annotations

import inspect
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


class Skip(Exception):
    """Raised by fit_score (or the engine) when a job cannot be judged on this data (no rows, one class, no cases): the job is stored as 'skipped' with this
    reason, not as a failure. Used only for explicit data checks, never to hide an error."""


class Candidate(ABC):
    """Abstract base class for all contest candidates."""

    def __init__(
        self,
        name: str,
        family: str,
        simplicity_rank: int = 1,
        requires: Tuple[str, ...] = (),
    ):
        self.name = name
        self.family = family
        self.simplicity_rank = simplicity_rank
        # Importable package names this candidate needs; a missing one stores a 'skipped' row
        self.requires = tuple(requires)
        # Automatically locate the candidate's implementation file for code hashing
        try:
            self.source_file = Path(inspect.getfile(self.__class__)).resolve()
        except Exception:
            self.source_file = Path(__file__).resolve()

    def unavailable(self) -> list:
        """Reasons this candidate cannot run here (other than a missing package); a non-empty list stores a 'skipped' row with them."""
        return []

    @abstractmethod
    def fit_score(
        self,
        train: Any,
        valid: Any,
        params: Dict[str, Any],
        seed: int,
    ) -> Tuple[Any, Dict[str, Any], Dict[str, Any]]:
        """Fit model on train data, evaluate on validation data.

        Parameters
        ----------
        train : Any
            Training data container (e.g., DataFrame or Dataset).
        valid : Any
            Validation data container.
        params : Dict[str, Any]
            Hyperparameter dictionary from the contest grid.
        seed : int
            Random seed.

        Returns
        -------
        predictions : Any
            Validation predictions (DataFrame or structured array containing pc_key, ref_day, label, score).
        metrics : Dict[str, Any]
            Computed metrics for this fold (e.g. roc_auc, confusion_matrix, thresholds).
        resolved_params : Dict[str, Any]
            Full resolved parameter dictionary including all underlying library defaults
            (e.g., from estimator.get_params(deep=True)).
        """
        raise NotImplementedError

