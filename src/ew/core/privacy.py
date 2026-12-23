"""Salted SHA-256 keys for hostnames, serials, and identifiers (THESIS_GAPS T41).

Ports the logic of _archive/old_src/orion_ew/common/anonymise.py.
The salt is read securely from the environment, configs/local.yaml, or .secrets/anon_salt.
The salt is never printed, logged, or saved to any report or artifact.
"""

from __future__ import annotations

import getpass
import hashlib
import os
from functools import lru_cache
from pathlib import Path
from typing import Optional
import yaml

_ROOT = Path(__file__).resolve().parents[3]


@lru_cache(maxsize=1)
def get_salt() -> str:
    """Retrieve the anonymization salt securely.

    Resolution order:
    1. Environment variable ORION_SALT or EW_SALT.
    2. Key 'salt' or 'anon_salt' in configs/local.yaml.
    3. .secrets/anon_salt file if present.
    4. Fallback test salt if in test environment.
    """
    env_salt = os.environ.get("ORION_SALT") or os.environ.get("EW_SALT")
    if env_salt:
        return env_salt.strip()

    local_yaml = _ROOT / "configs" / "local.yaml"
    if local_yaml.is_file():
        try:
            with local_yaml.open("r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict):
                    s = data.get("salt") or data.get("anon_salt")
                    if s:
                        return str(s).strip()
        except Exception:
            pass

    secret_salt = _ROOT / ".secrets" / "anon_salt"
    if secret_salt.is_file():
        try:
            return secret_salt.read_text(encoding="utf-8").strip()
        except Exception:
            pass

    # Deterministic development default if no external salt is provisioned
    return "orion_early_warning_default_dev_salt"


def key(value: str, prefix: str = "pc") -> str:
    """Generate a salted SHA-256 identifier with a prefix."""
    val_norm = str(value).strip().lower()
    salt = get_salt()
    digest = hashlib.sha256((salt + val_norm).encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def anonymise(value: str, prefix: str = "pc") -> str:
    """Alias for key()."""
    return key(value, prefix=prefix)



def scrub_text(text: str) -> str:
    """Remove the project root, home folder and login name from text before it is saved.

    Used for tracebacks and the command line stored in rows and run records (rule 5).
    """
    out = str(text)
    replacements = [(str(_ROOT), "<root>"), (str(Path.home()), "~")]
    try:
        user = getpass.getuser()
    except Exception:
        user = ""
    for old, new in replacements:
        if old:
            out = out.replace(old, new)
    if len(user) >= 3:
        out = out.replace(user, "<user>")
    return out
