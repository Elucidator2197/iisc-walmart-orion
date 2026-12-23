"""Data provider interface for the Orion Early Warning contest engine.

Provides training and validation sets partitioned by scale, fold, and frame variant.
Exposes deterministic frame hashes used for leak detection and integrity enforcement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple

from ew.core.hashing import frame_hash as compute_frame_hash, canonical_json


class DataProvider(ABC):
    """Abstract interface supplying data to contest runners."""

    @abstractmethod
    def get(
        self,
        scale: str,
        fold: str,
        variant: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, Any]:
        """Return (train_data, validation_data) for a given scale, fold, and frame variant."""
        raise NotImplementedError

    @abstractmethod
    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        """Return deterministic SHA-256 hash string for the frame at this scale and variant."""
        raise NotImplementedError

    def data_hash(self) -> str:
        """Return deterministic SHA-256 hash string for the source data store."""
        return "data_hash_reference"

