#!/usr/bin/env python3
"""Prompt 11b item 0b(1) - logged-in user per PC and ISO week, aggregated in BigQuery, 1 May - 21 Oct (fleet PCs; PCs outside the
fleet list are dropped locally). Output data/incoming/fleet_users/orion_week_<wk>/device_user_weekly.jsonl.gz; own state in
runs/2026-10-23_pull/state_fleet_users.json.   python3 scripts/pull/fleet_users.py [plan|run]
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-23_pull"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_fleet_users.json", K.RUN / "pull_fleet_users.log", K.RUN / "query_log_fleet_users.csv"
K.BUDGET_TOTAL_BYTES = 1e12
K.BUDGET_PER_QUERY_BYTES = 1e12
import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_fleet_users.json"

import pandas as pd  # noqa: E402

from orion_ew.data import ingest as I  # noqa: E402

PULL = "fleet_users"
D0, D1 = "2026-05-01", "2026-10-21"
FLEET = K.ROOT / "data" / "raw" / "orion" / "_pulls" / "2026-10-23" / "pc_lists" / "fleet_uniform" / "fleet_pcs.csv.gz"
MISSING = sorted(I._MISSING)

SQL = f"""
WITH r AS (
  SELECT LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d, LOWER(TRIM(last_logged_in_user)) AS u
  FROM `{B.SOURCE_DATASET}.device_daily_detail`
  WHERE computer_name IS NOT NULL AND SUBSTR(load_date, 1, 10) BETWEEN '{D0}' AND '{D1}'
    AND last_logged_in_user IS NOT NULL AND TRIM(last_logged_in_user) != ''
    AND LOWER(TRIM(last_logged_in_user)) NOT IN ({', '.join("'" + m + "'" for m in MISSING)})
    AND STRPOS(LOWER(last_logged_in_user), 'error') = 0 AND STRPOS(LOWER(last_logged_in_user), 'no results') = 0),
c AS (SELECT n, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', d)) AS wk, u, COUNT(DISTINCT d) AS days FROM r GROUP BY n, wk, u)
SELECT n AS computer_name, wk, ARRAY_AGG(u ORDER BY days DESC, u LIMIT 1)[OFFSET(0)] AS top_user, MAX(days) AS top_user_days,
       COUNT(DISTINCT u) AS distinct_users, SUM(days) AS user_days
FROM c GROUP BY n, wk ORDER BY wk, n"""


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else "run"
    cl = B.client()
    nb = B.dry(cl, SQL, [], "users_weekly", "data")
    K.log(f"[users] window {D0}..{D1}; scan {nb / 1e9:,.1f} GB (${nb / 1e12 * K.USD_PER_TB:.2f}); free {K.free_gb():.1f} GB")
    if step == "plan":
        return
    ap = {"users_weekly": {"approved_by": "user (Prompt 11b: Orion queries under 1,000 GB)", "when": K.now(), "dry_run": f"{nb / 1e9:,.1f} GB"}}
    K.RUN.mkdir(parents=True, exist_ok=True)
    B.APPROVALS.write_text(json.dumps(ap, indent=1))
    job = B.start(cl, SQL, [], "users_weekly", nb)
    B.finish(job, "users_weekly", nb)
    billed = job.total_bytes_billed or 0
    hosts = set(pd.read_csv(FLEET, dtype=str, usecols=["host"])["host"])
    writers, n, dropped, pcs = {}, 0, 0, {}
    try:
        for batch in B.arrow_batches(job):
            for r in batch:
                if r["computer_name"].split(".")[0] not in hosts:
                    dropped += 1
                    continue
                w = writers.get(r["wk"])
                if w is None:
                    w = writers[r["wk"]] = K.GzWriter(K.INCOMING / PULL / f"orion_week_{r['wk']}" / "device_user_weekly.jsonl.gz")
                w.write(json.dumps(r, separators=(",", ":")) + "\n", pc=r["computer_name"].split(".")[0])
                n += 1
            K.check_disk()
        tot = n
        for wk, w in sorted(writers.items()):
            x = w.close()
            K.manifest_add({"source": "orion", "table": "device_daily_detail:last_logged_in_user", "pull": PULL, "group": "all", "week": wk,
                            "file": f"{PULL}/orion_week_{wk}/device_user_weekly.jsonl.gz", **x, "bytes_scanned": int(billed * x["rows"] / max(tot, 1)),
                            "cost_usd": round(billed * x["rows"] / max(tot, 1) / 1e12 * K.USD_PER_TB, 4), "query_job": job.job_id[:12],
                            "pulled_at": K.now(), "notes": "per PC and ISO week: most frequent logged-in user, its days, distinct users, user-days (BigQuery); "
                                                           "sentinel / error values dropped"})
            pcs[wk] = {"rows": x["rows"], "pcs": x["pcs"], "bytes": x["size_bytes"]}
    except BaseException:
        for w in writers.values():
            w.abort()
        raise
    K.update_state("users", {"done": True, "rows": n, "dropped_not_in_fleet": dropped, "weeks": pcs, "billed_bytes": billed})
    K.log(f"[users] done: {n:,} PC-weeks in {len(pcs)} weeks, {dropped:,} rows of PCs outside the list dropped, billed {billed / 1e9:,.1f} GB; "
          f"free {K.free_gb():.1f} GB")


if __name__ == "__main__":
    main()
