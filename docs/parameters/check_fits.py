"""Fits every setting of every contest on a tiny synthetic table (EXTENDED_GRIDS test a) and writes docs/parameters/fit_check.csv: setting_id, status (ok, partial, skipped,
FAILED), reason. Read only apart from that file; no data store, no results, no real frame. Run: `.venv/bin/python docs/parameters/check_fits.py` from the project root."""

from __future__ import annotations

import csv
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from ew.contest.grid import expand_grid  # noqa: E402
from ew.core import config  # noqa: E402
from tests.fixtures.synthetic_fit import check  # noqa: E402


def run(contests=None):
    rows = []
    for e in config.load_project_config()["run_order"]:
        c = e["contest"]
        if contests and c not in contests:
            continue
        cfg = config.load_contest_config(c)
        counter = {}
        for s in expand_grid(cfg):
            counter[s.candidate_name] = counter.get(s.candidate_name, 0) + 1
            sid = f"{c}/{s.candidate_name}/{counter[s.candidate_name]:03d}"
            try:
                status, why = check(c, s.candidate_name, s.params, cfg)
            except Exception as exc:                                                    # noqa: BLE001
                status, why = "FAILED", f"{type(exc).__name__}: {str(exc)[:200]}"
            rows.append({"setting_id": sid, "contest": c, "status": status, "reason": why})
    return rows


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    out = run()
    with (ROOT / "docs" / "parameters" / "fit_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["setting_id", "contest", "status", "reason"])
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    print(Counter(r["status"] for r in out))
