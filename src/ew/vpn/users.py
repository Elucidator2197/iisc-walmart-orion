"""Job F: who used which PC, as the values themselves (step 10c2, written, not run). Decided 28 Oct: the data stays on this machine, so no salt and no hashing.

One scan of device_daily_detail over 2026-01-31 .. 2026-10-27 (configs/vpn_pull.yaml `users`). For every PC and day the columns ad_primary_user and last_logged_in_user are read, lower-cased and
trimmed, and the result keeps only the CHANGE ROWS: the first day of the PC, and every day on which either value differs from the day before. Each change row holds
    the value, lower-cased and trimmed                                                       (columns primary, last)
    the KEY FORM of the value: the text after the last backslash and before the first '@'    (columns primary_key, last_key: a user id, an e-mail address and DOMAIN\\id
                                                                                              of the same person give the same key form)
The four fields travel as one JSON array (a value may hold a comma). The values are user names: they are written to data/raw only. Nothing of them goes to docs/, reports/, the console
summary or the logs (the job logs counts only).

The same query returns the tag F rows: a FORMAT PROFILE per column (rows, filled, with '@', with a backslash, with a space, mean length, distinct values; counts only) so the local check can tell
whether the two sides use the same kind of identifier.

Output data/raw/orion/backfill_vpn2/users/<ISO week of the day>.csv.gz (header host,day,primary,primary_key,last,last_key; an empty field = no user), _format_profile.csv, MANIFEST_users_F.csv.
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from ew.vpn import bq
from ew.vpn import core as K

F_FIELDS = ["table", "week", "file", "rows", "size_bytes", "sha256_gz", "sha256_plain_before_gzip", "verified", "bytes_scanned", "cost_usd", "query_job", "pulled_at", "notes"]
KEY_RE = r"^(?:.*\\)?([^\\@]*)"          # RE2 and Python: the text after the last backslash, up to the first @ (or the next backslash)
HEADER = ["host", "day", "primary", "primary_key", "last", "last_key"]


def out_dir() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn2" / "users"


def normalise(value: Optional[str]) -> Optional[str]:
    """lower-cased, trimmed; empty = no user."""
    v = (value or "").strip().lower()
    return v or None


def key_form(value: Optional[str]) -> Optional[str]:
    v = normalise(value)
    if v is None:
        return None
    m = re.match(KEY_RE, v)
    k = (m.group(1) if m else "").strip()
    return k or None


def sql_users(ds: str, host: str, table: str, pcol: str, lcol: str) -> str:
    """The query of job F (parameters @from_day, @to_next = the day after the last day). Values and key forms come out as they are; no salt, no hash."""
    def k(col: str) -> str:
        return f"NULLIF(TRIM(REGEXP_EXTRACT({col}, r'{KEY_RE}')), '')"

    def prof(name: str, col: str) -> str:
        return (f"SELECT 'F', '{name}', CAST(COUNT(*) AS STRING), TO_JSON_STRING(STRUCT(COUNTIF({col} IS NOT NULL) AS n_filled, COUNTIF({col} LIKE '%@%') AS n_at, "
                f"COUNTIF(STRPOS({col}, '\\\\') > 0) AS n_backslash, COUNTIF({col} LIKE '% %') AS n_space, AVG(LENGTH({col})) AS mean_length, COUNT(DISTINCT {col}) AS n_distinct)) FROM day_u")
    return f"""
WITH base AS (
  SELECT {host} AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    NULLIF(LOWER(TRIM({pcol})), '') AS p, NULLIF(LOWER(TRIM({lcol})), '') AS l
  FROM `{ds}.{table}`
  WHERE load_date >= @from_day AND load_date < @to_next
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
),
day_u AS (SELECT host, d, MAX(p) AS p, MAX(l) AS l FROM base GROUP BY host, d),
chg AS (
  SELECT host, d, p, l, LAG(p) OVER w AS pp, LAG(l) OVER w AS pl, ROW_NUMBER() OVER w AS rn
  FROM day_u WINDOW w AS (PARTITION BY host ORDER BY d)
)
SELECT 'U' AS tag, host AS c1, d AS c2,
  TO_JSON_STRING([IFNULL(p, ''), IFNULL({k('p')}, ''), IFNULL(l, ''), IFNULL({k('l')}, '')]) AS c3
FROM chg WHERE rn = 1 OR IFNULL(p, '') != IFNULL(pp, '') OR IFNULL(l, '') != IFNULL(pl, '')
UNION ALL
{prof('primary', 'p')}
UNION ALL
{prof('last', 'l')}"""


class WeekRouter:
    """Change rows -> one gzip CSV per ISO week of the day, finished together at the end of the stream."""

    def __init__(self, job: K.Job, root: Path):
        self.job, self.dir = job, root
        self.w: Dict[str, K.GzWriter] = {}
        self.n = 0
        self.profile: List[Dict[str, Any]] = []
        for p in self.dir.glob("*.csv.gz.partial"):
            p.unlink()

    @staticmethod
    def _line(values: List[str]) -> str:
        b = io.StringIO()
        csv.writer(b, lineterminator="\n").writerow(values)
        return b.getvalue()

    def add(self, row: Dict[str, Any]) -> None:
        if row["tag"] == "F":
            self.profile.append({"column": row["c1"], "rows": row["c2"], **json.loads(row["c3"])})
            return
        wk = K.iso_week(date.fromisoformat(str(row["c2"])[:10]))
        w = self.w.get(wk)
        if w is None:
            w = self.w[wk] = K.GzWriter(self.dir / f"{wk}.csv.gz")
            w.write(self._line(HEADER))
        p, pk, l, lk = json.loads(row["c3"])
        w.write(self._line([row["c1"], str(row["c2"])[:10], p, pk, l, lk]))
        self.n += 1

    def abort(self) -> None:
        for w in self.w.values():
            w.abort()

    def close(self, billed: int, job_id: str, usd_per_tb: float) -> Dict[str, int]:
        res = {}
        total = max(1, sum(w.rows - 1 for w in self.w.values()))
        for wk, w in sorted(self.w.items()):
            rows = w.rows - 1
            r = w.close()
            self.job.manifest_add({"table": "device_daily_detail", "week": wk, "file": f"users/{wk}.csv.gz", **{**r, "rows": rows}, "bytes_scanned": int(billed * rows / total),
                                   "cost_usd": round(billed * rows / total / 1e12 * usd_per_tb, 4), "query_job": job_id[:12], "pulled_at": K.now(), "notes": "change rows; values as they are (lower-cased, trimmed) and key forms; data/raw only"})
            res[wk] = rows
        if self.profile:
            with open(self.dir / "_format_profile.csv", "w", newline="", encoding="utf-8") as f:
                cols = ["column", "rows", "n_filled", "n_at", "n_backslash", "n_space", "mean_length", "n_distinct"]
                wr = csv.DictWriter(f, cols)
                wr.writeheader()
                for r in self.profile:
                    wr.writerow({c: r.get(c, "") for c in cols})
        return res


def run(sess: Optional[bq.Session] = None, free_gb: Optional[float] = None) -> Dict[str, Any]:
    cfg = K.settings()
    u = cfg["users"]
    job = K.Job("users_F", out_dir().parent, F_FIELDS)
    if job.load_state().get("done"):
        job.log("job F is already done")
        return {"state": "done", "failed": {}}
    free = K.free_gb() if free_gb is None else free_gb
    if 1.5 + float(cfg["spare_gb"]) > free:
        K.set_status("users_F", {"state": "skipped", "reason": f"does not fit: 1.5 GB + {cfg['spare_gb']:.0f} GB spare > {free:.1f} GB free"})
        return {"state": "skipped", "failed": {}}
    sess = sess or bq.Session(job)
    ds, host, usd = bq.dataset(), bq.host_expr(), float(cfg["bigquery"]["usd_per_tb"])
    failed: Dict[str, str] = {}
    try:
        sql = sql_users(ds, host, u["table"], u["primary_column"], u["last_column"])
        params = bq.scalars(from_day=u["from_day"], to_next=str(date.fromisoformat(u["to_day"]) + timedelta(days=1)))
        name = "F:users"
        nb = sess.dry(sql, params, name)
        j = sess.start(sql, params, name, nb)
        sess.finish(j, name, nb)
        rt = WeekRouter(job, out_dir())
        try:
            for batch in sess.batches(j):
                for r in batch:
                    rt.add(r)
                job.check_disk()
            res = rt.close(j.total_bytes_billed or 0, j.job_id, usd)
        except BaseException:
            rt.abort()
            raise
        job.update_state("done", True)
        job.update_state("summary", {"rows": rt.n, "weeks": len(res), "finished": K.now()})
        job.log(f"users: {rt.n:,} change rows in {len(res)} weeks; free {K.free_gb():.1f} GB")
    except bq.NeedApproval as e:
        failed["F"] = str(e)
    except SystemExit:
        raise
    except Exception as e:      # noqa: BLE001
        failed["F"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:300]}")
        job.log(f"FAILED {failed['F']}")
    state = "failed" if failed else "done"
    K.set_status("users_F", {"state": state, "failed": failed})
    return {"state": state, "failed": failed}
