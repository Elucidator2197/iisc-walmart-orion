"""Read-only BigQuery helper for the Mac check (counts only).

Rules it enforces (from the task brief):
  * only SELECT / WITH statements; CREATE, INSERT, UPDATE, DELETE, MERGE, DROP, ALTER, EXPORT, ... are refused before any call;
  * every query is dry-run first and the bytes it would scan are printed and logged; a query over PER_QUERY_CAP_GB is NOT run (NeedApproval);
  * maximum_bytes_billed = dry run + 10 % (+10 MB), so a run can not bill more than it showed;
  * a result must have only the columns the caller declared (aggregates) and at most MAX_ROWS rows, otherwise it is not written;
  * project and dataset names are replaced by <project> / <dataset> in everything that is printed, logged or written.
Credentials: the Google application default credentials, loaded by the client library (nothing is read from .secrets/).
"""

from __future__ import annotations

import csv
import datetime as dt
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RES = HERE / "results"
LOG = HERE / "query_log.csv"

USD_PER_TIB = 6.25            # on-demand price used by configs/vpn_pull.yaml (usd_per_tb); BigQuery bills per TiB = 2**40 bytes
PER_QUERY_CAP_GB = 200.0      # the brief: more than 200 GB for one query -> filter first or ask
MAX_ROWS = 6000               # a counts-only result is never larger than this

FORBIDDEN = re.compile(r"\b(CREATE|INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|EXPORT|TRUNCATE|CALL|EXECUTE|GRANT|REVOKE|DECLARE|BEGIN|COMMIT|ROLLBACK|ASSERT)\b", re.I)


class NeedApproval(RuntimeError):
    """A dry run is over the per-query cap: the query is not run."""


def settings() -> Dict[str, str]:
    """QUERY_PROJECT and SOURCE_DATASET, read the way ew.vpn.core does: configs/bigquery.yaml, else the copy in _archive/configs_old/."""
    import yaml
    for p in (ROOT / "configs" / "bigquery.yaml", ROOT / "_archive" / "configs_old" / "bigquery.yaml"):
        if p.is_file():
            c = yaml.safe_load(p.read_text())
            return {"project": str(c["QUERY_PROJECT"]), "dataset": str(c["SOURCE_DATASET"])}
    raise FileNotFoundError("no bigquery.yaml in configs/ or _archive/configs_old/")


def scrub(text: str) -> str:
    out = str(text)
    s = settings()
    for key, label in (("project", "<project>"), ("dataset", "<dataset>")):
        for part in s[key].replace("`", ".").split("."):
            if len(part) > 3:
                out = out.replace(part, label)
    return re.sub(r"Job ID: \S+", "Job ID: <id>", out)


def cost_usd(b: float) -> float:
    return b / 2 ** 40 * USD_PER_TIB


def check_read_only(sql: str) -> None:
    body = re.sub(r"--[^\n]*", " ", sql)
    body = re.sub(r"'(?:[^'\\]|\\.)*'", "''", body)          # string literals are not code
    m = FORBIDDEN.search(body)
    if m:
        raise ValueError(f"not a read-only SELECT: contains {m.group(1)!r}")
    if not re.match(r"\s*(WITH|SELECT)\b", body, re.I):
        raise ValueError("a query must start with WITH or SELECT")


_client = None


def client():
    global _client
    if _client is None:
        from google.cloud import bigquery
        _client = bigquery.Client(project=settings()["project"])
    return _client


def log_row(name: str, kind: str, dry_bytes: Optional[int], billed: Optional[int], status: str, rows: Optional[int] = None) -> None:
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "name", "kind", "dry_run_bytes", "billed_bytes", "status", "rows"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), name, kind, "" if dry_bytes is None else dry_bytes, "" if billed is None else billed, status, "" if rows is None else rows])


def dry(sql: str, name: str) -> int:
    """Free dry run; prints and logs the bytes the query would scan."""
    from google.cloud import bigquery
    check_read_only(sql)
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        b = int(j.total_bytes_processed or 0)
    except Exception as e:      # noqa: BLE001
        log_row(name, "dry", None, None, "dry run failed: " + type(e).__name__)
        raise RuntimeError(f"dry run of {name} failed: {type(e).__name__}: {scrub(e)[:600]}") from None
    log_row(name, "dry", b, None, "dry run")
    print(f"  dry run  {name}: {b / 1e9:,.3f} GB would be scanned (${cost_usd(b):.4f})", flush=True)
    return b


def run(sql: str, name: str, expect_cols: Sequence[str], *, cap_gb: float = PER_QUERY_CAP_GB, save: bool = True) -> List[Dict[str, Any]]:
    """Dry run, cap check, run, shape check, save the aggregate rows to results/<name>.csv. Returns the rows (dicts)."""
    from google.cloud import bigquery
    b = dry(sql, name)
    if b > cap_gb * 1e9:
        log_row(name, "run", b, None, f"NOT RUN: {b / 1e9:,.1f} GB is over the cap of {cap_gb:g} GB")
        raise NeedApproval(f"{name}: dry run {b / 1e9:,.1f} GB is over the {cap_gb:g} GB cap; not run")
    cap = int(math.ceil(b * 1.1)) + 10 ** 7
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
        res = j.result()
        rows = [dict(r) for r in res]
    except Exception as e:      # noqa: BLE001
        log_row(name, "run", b, None, "FAILED: " + type(e).__name__)
        raise RuntimeError(f"run of {name} failed: {type(e).__name__}: {scrub(e)[:600]}") from None
    billed = int(j.total_bytes_billed or 0)
    cols = [f.name for f in res.schema]
    extra = [c for c in cols if c not in set(expect_cols)]
    if extra:
        log_row(name, "run", b, billed, f"RESULT DISCARDED: undeclared columns {extra}", len(rows))
        raise ValueError(f"{name}: result has undeclared columns {extra}; discarded")
    if len(rows) > MAX_ROWS:
        log_row(name, "run", b, billed, f"RESULT DISCARDED: {len(rows)} rows", len(rows))
        raise ValueError(f"{name}: {len(rows)} rows is not a counts-only result; discarded")
    log_row(name, "run", b, billed, "done", len(rows))
    print(f"  run      {name}: {len(rows)} rows, billed {billed / 1e9:,.3f} GB (${cost_usd(billed):.4f})", flush=True)
    if save:
        RES.mkdir(parents=True, exist_ok=True)
        with open(RES / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            for r in rows:
                w.writerow({c: r[c] for c in cols})
    return rows


def totals() -> Dict[str, float]:
    """Dry-run and billed bytes from the log: the run rows only (a dry run is free)."""
    billed = n_run = 0
    if LOG.exists():
        for r in csv.DictReader(open(LOG, encoding="utf-8")):
            if r["kind"] == "run" and r["status"] == "done":
                billed += int(r["billed_bytes"] or 0)
                n_run += 1
    return {"queries_run": n_run, "billed_bytes": billed, "usd": cost_usd(billed)}
