"""Q5: the last two days of the range (2026-09-05 and 2026-09-06) for the seven tables that had no Mac rows in window E, window L and the 55 days between them (q4), so that 'no Mac rows' holds for all 143 days of the range
(E 43 + middle 55 + L 43 + these 2). Same coverage query as check 2 over that one period; the 'A' rows are the devices with at least one row in the period, by device class.
Run: .venv/bin/python -I _mac_check/q5_tail.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402
from q4_middle import TABLES  # noqa: E402

ds = bqx.settings()["dataset"]
T = ("2026-09-05", "2026-09-06")

if __name__ == "__main__":
    for t in TABLES:
        name = f"a_tail__{t}"
        if (bqx.RES / f"{name}.csv").exists():
            print(f"  {name}: already done, skipped")
            continue
        try:
            bqx.run(B.sql_coverage(ds, t, [T]), name, B.COVERAGE_COLS)
        except Exception as e:      # noqa: BLE001
            print(f"  {name}: {type(e).__name__}: {str(e)[:600]}")
    print("totals so far:", bqx.totals())
