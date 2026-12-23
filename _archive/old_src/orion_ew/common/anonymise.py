"""Salted SHA-256 keys for hostnames, serials and incident numbers (THESIS_GAPS T41).

The salt lives in .secrets/anon_salt (never committed), so keys are stable across runs but cannot be
reversed by anyone without the salt.
"""

import hashlib
import secrets
from functools import lru_cache

from orion_ew.common import config as C
from orion_ew.common.config import module_paths as _paths

SALT_FILE = _paths("common.anonymise")["SALT_FILE"]


@lru_cache(maxsize=1)
def _salt():
    if not SALT_FILE.exists():
        # A new salt would silently change every hashed ID in earlier reports and feedback.
        raise RuntimeError("salt file .secrets/anon_salt is missing. Restore it from the backup; only on "
                           "a fresh install create one with: python3 -m orion_ew.common.anonymise --init")
    return SALT_FILE.read_text().strip()


def init_salt():
    if SALT_FILE.exists():
        raise SystemExit(".secrets/anon_salt already exists; not replacing it")
    SALT_FILE.parent.mkdir(exist_ok=True)
    SALT_FILE.write_text(secrets.token_hex(16))
    SALT_FILE.chmod(0o600)
    print("created .secrets/anon_salt (back it up: hashed IDs depend on it)")


def key(value, prefix="dev"):
    return f"{prefix}_" + hashlib.sha256((_salt() + str(value).strip().lower()).encode()).hexdigest()[:12]


if __name__ == "__main__":
    import sys
    if "--init" in sys.argv:
        init_salt()
    else:
        raise SystemExit("usage: python3 -m orion_ew.common.anonymise --init   (fresh install only)")
