"""Deterministic seed management for Orion Early Warning.

Enforces reproducibility across all fitting, sampling, and evaluation routines.
"""

from __future__ import annotations

import os
import random
from typing import Optional


def set_seed(seed: int) -> None:
    """Set seeds across Python's random, numpy, and torch (if available)."""
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)

    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass

    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            pass
    except ImportError:
        pass

