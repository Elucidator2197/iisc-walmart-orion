"""Frame provider of the log detector contest (STEP 3B): the plain frame provider, with the event-ID lookup in the frame hash.

The count-based detectors with `groups: true` read the meaning groups of data/_build/event_id_lookup.csv, so the file is an input of every stored row: a row stored with another
lookup (or none) is stale. The rows themselves are the frame's rows, as before.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ew.cases import provider as P
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.detectors.log import event_lookup as EL


class LogProvider(P.FrameProvider):
    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        lk = EL.lookup_path()
        return sha256_str(canonical_json({"frame": super().frame_hash(scale, variant), "event_id_lookup": sha256_file(lk) if lk.is_file() else "missing"}))
