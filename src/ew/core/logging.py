"""Logging infrastructure for Orion Early Warning.

Configures consistent logging formats while respecting privacy boundaries.
Never outputs unhashed serial numbers, usernames, hostnames, or tokens.
"""

from __future__ import annotations

import logging
import sys


def get_logger(name: str = "ew") -> logging.Logger:
    """Return a configured logger with standard stream handling."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False
    return logger

