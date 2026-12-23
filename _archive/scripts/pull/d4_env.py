"""Prompt D4 - shared setup for the BigQuery side (own run folder, state, log, query log, manifest, approvals).
Import this module FIRST (before bq): it points common.K at runs/2026-10-25_D4/ and sets the limits of the standing approval
(200 GB per query, 1,000 GB in total for the whole prompt). Writes only to data/incoming/ and runs/2026-10-25_D4/.
Window: 1 Feb 2026 to the day before the pull (pull day 25 Oct, so 24 Oct is the last day; 25 Oct is the current partial day)."""

import fcntl
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-25_D4"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D4.json", K.RUN / "pull_bq_D4.log", K.RUN / "query_log_D4.csv"
K.MANIFEST = K.INCOMING / "PULL_MANIFEST_D4_orion.csv"
K.BUDGET_TOTAL_BYTES = 1e12          # D4: at most 1,000 GB in total without asking
K.BUDGET_PER_QUERY_BYTES = 200e9     # D4: only queries whose dry run is at most 200 GB without asking
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_D4.json"
SRC = B.SOURCE_DATASET
D0, D1 = "2026-02-01", "2026-10-24"      # window: 1 Feb to yesterday
PULL_DATE = "2026-10-25"                  # current partial day: left out and named
RUN = K.RUN


# Several processes may share state_bq_D4.json: make the read-modify-write safe across processes
# (flock on a lock file; re-entrant per thread because add_billed calls update_state).
_LOCKF = K.RUN / "state_bq_D4.lock"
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
