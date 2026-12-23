"""Prompt D3 - shared setup for the BigQuery side (own run folder, state, log, query log, manifest, approvals).
Import this module FIRST (before bq): it points common.K at runs/2026-10-24_D3/ and sets the phase-A limits
(200 GB per query, 1,000 GB in total). Writes only to data/incoming/ and runs/2026-10-24_D3/."""

import fcntl
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D3.json", K.RUN / "pull_bq_D3.log", K.RUN / "query_log_D3.csv"
K.MANIFEST = K.INCOMING / "PULL_MANIFEST_D3_orion.csv"
K.BUDGET_TOTAL_BYTES = 1e12          # phase A: at most 1,000 GB (about $6) in total
K.BUDGET_PER_QUERY_BYTES = 200e9     # phase A: only queries whose dry run is at most 200 GB
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_D3.json"
SRC = B.SOURCE_DATASET
D0, D1 = "2026-02-01", "2026-10-23"      # fleet history starts 1 Feb; 23 Oct = last complete day at the pull (24 Oct is partial)
PULL_DATE = "2026-10-24"


# Several runner processes (one per query) share state_bq_D3.json: make the read-modify-write safe across processes
# (flock on a lock file; re-entrant per thread because add_billed calls update_state).
_LOCKF = K.RUN / "state_bq_D3.lock"
_depth = threading.local()


class _XLock:
    def __enter__(self):
        n = getattr(_depth, "n", 0)
        if n == 0:
            K.RUN.mkdir(parents=True, exist_ok=True)
            _depth.f = open(_LOCKF, "a+")
            fcntl.flock(_depth.f, fcntl.LOCK_EX)
        _depth.n = n + 1

    def __exit__(self, *a):
        _depth.n -= 1
        if _depth.n == 0:
            fcntl.flock(_depth.f, fcntl.LOCK_UN)
            _depth.f.close()


_orig_update, _orig_add = K.update_state, K.add_billed


def _update_state(path, value):
    with _XLock():
        _orig_update(path, value)


def _add_billed(b):
    with _XLock():
        _orig_add(b)


K.update_state, K.add_billed = _update_state, _add_billed
