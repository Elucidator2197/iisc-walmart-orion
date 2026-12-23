"""Read-only BigQuery helper for MAC_SIGNALS_V1 (Parts B and C: counts first, a Mac-only download only if the counts justify it).

Rules it enforces (from the task brief):
  * only SELECT / WITH statements; CREATE, INSERT, UPDATE, DELETE, MERGE, DROP, ALTER, EXPORT, ... are refused before any call;
  * every query is dry-run first and the bytes it would scan are printed and logged; a query over PER_QUERY_CAP_GB is NOT run (NeedApproval);
  * the session total (this brief only) may not pass SESSION_CAP_USD: a query that would take it over is NOT run (NeedApproval);
  * maximum_bytes_billed = dry run + 10 % (+10 MB), so a run can not bill more than it showed;
  * a counts result must have only the columns the caller declared (aggregates) and at most MAX_ROWS rows, otherwise it is not written;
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
ROOT = HERE.parents[2]
RES = ROOT / "results" / "mac_signals_v1" / "_tmp" / "bq"
LOG = ROOT / "reports" / "mac_signals_v1" / "bq_query_log.csv"

USD_PER_TIB = 6.25            # on-demand price used by configs/vpn_pull.yaml (usd_per_tb); BigQuery bills per TiB = 2**40 bytes
PER_QUERY_CAP_GB = 200.0      # the brief: more than 200 GB for one query -> ask
SESSION_CAP_USD = 20.0        # the brief: stop and ask if the total would pass $20
MAX_ROWS = 6000               # a counts-only result is never larger than this

FORBIDDEN = re.compile(r"\b(CREATE|INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|EXPORT|TRUNCATE|CALL|EXECUTE|GRANT|REVOKE|DECLARE|BEGIN|COMMIT|ROLLBACK|ASSERT)\b", re.I)


class NeedApproval(RuntimeError):
    """A dry run is over the per-query cap, or the session total would pass the dollar cap: the query is not run."""


def settings() -> Dict[str, str]:
    """QUERY_PROJECT and SOURCE_DATASET, read the way ew.vpn.core does: configs/bigquery.yaml, else the copy in _archive/configs_old/."""
    import yaml
    for p in (ROOT / "configs" / "bigquery.yaml", ROOT / "_archive" / "configs_old" / "bigquery.yaml"):
        if p.is_file():
            c = yaml.safe_load(p.read_text())
            return {"project": str(c["QUERY_PROJECT"]), "dataset": str(c["SOURCE_DATASET"])}
    raise FileNotFoundError("no bigquery.yaml in configs/ or _archive/configs_old/")


_NAMES: List[str] = []


def register_names(*names: str) -> None:
    """Extra project / dataset names to hide in anything printed or written."""
    for n in names:
        for part in str(n).replace("`", ".").split("."):
            if len(part) > 3 and part not in _NAMES:
                _NAMES.append(part)


SANDBOX_NAMES = ROOT / "results" / "mac_signals_v1" / "_tmp" / "sandbox_names.json"


def sandbox_name(label: str) -> str:
    """The name of a dataset of the query (sandbox) project behind a source label. Dataset names are not kept in the code or in the reports: they are read from
    results/mac_signals_v1/_tmp/sandbox_names.json ({label: dataset name}), a scratch file that is deleted with the scratch folder. To re-run b2, b10 or b12, list the
    datasets of the query project (b1_list_orion_tanium.py) and write that file with the labels used in b2_metadata.py."""
    import json
    if not SANDBOX_NAMES.is_file():
        raise FileNotFoundError(f"{SANDBOX_NAMES.relative_to(ROOT)} is missing: write {{label: dataset name}} for the sandbox datasets (labels as in b2_metadata.py)")
    name = json.loads(SANDBOX_NAMES.read_text())[label]
    register_names(name)
    return name


def scrub(text: str) -> str:
    out = str(text)
    s = settings()
    for part in [p for k in ("project", "dataset") for p in s[k].replace("`", ".").split(".") if len(p) > 3] + _NAMES:
        out = out.replace(part, "<name>")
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
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "name", "kind", "dry_run_bytes", "billed_bytes", "status", "rows"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), name, kind, "" if dry_bytes is None else dry_bytes, "" if billed is None else billed, status, "" if rows is None else rows])


def totals() -> Dict[str, float]:
    """Billed bytes of the runs in the log (a dry run is free)."""
    billed = n_run = 0
    if LOG.exists():
        for r in csv.DictReader(open(LOG, encoding="utf-8")):
            if r["kind"] in ("run", "download") and r["status"] in ("done", "downloaded"):
                billed += int(r["billed_bytes"] or 0)
                n_run += 1
    return {"queries_run": n_run, "billed_bytes": billed, "usd": cost_usd(billed)}


def dry(sql: str, name: str) -> int:
    """Free dry run; prints and logs the bytes the query would scan."""
    from google.cloud import bigquery
    check_read_only(sql)
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        b = int(j.total_bytes_processed or 0)
    except Exception as e:      # noqa: BLE001
        log_row(name, "dry", None, None, "dry run failed: " + type(e).__name__)
        raise RuntimeError(f"dry run of {name} failed: {type(e).__name__}: {scrub(e)[:700]}") from None
    log_row(name, "dry", b, None, "dry run")
    print(f"  dry run  {name}: {b / 1e9:,.3f} GB would be scanned (${cost_usd(b):.4f})", flush=True)
    return b


def guard_budget(name: str, b: int, cap_gb: float) -> None:
    if b > cap_gb * 1e9:
        log_row(name, "run", b, None, f"NOT RUN: {b / 1e9:,.1f} GB is over the cap of {cap_gb:g} GB")
        raise NeedApproval(f"{name}: dry run {b / 1e9:,.1f} GB is over the {cap_gb:g} GB cap; not run")
    spent = totals()["usd"]
    if spent + cost_usd(b) > SESSION_CAP_USD:
        log_row(name, "run", b, None, f"NOT RUN: total would pass ${SESSION_CAP_USD:g}")
        raise NeedApproval(f"{name}: ${spent:.2f} spent + ${cost_usd(b):.2f} would pass the ${SESSION_CAP_USD:g} cap; not run")


def run(sql: str, name: str, expect_cols: Sequence[str], *, cap_gb: float = PER_QUERY_CAP_GB, save: bool = True) -> List[Dict[str, Any]]:
    """Dry run, caps check, run, shape check, save the aggregate rows to results/.../bq/<name>.csv. Returns the rows (dicts)."""
    from google.cloud import bigquery
    b = dry(sql, name)
    guard_budget(name, b, cap_gb)
    cap = int(math.ceil(b * 1.1)) + 10 ** 7
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
        res = j.result()
        rows = [dict(r) for r in res]
    except Exception as e:      # noqa: BLE001
        log_row(name, "run", b, None, "FAILED: " + type(e).__name__)
        raise RuntimeError(f"run of {name} failed: {type(e).__name__}: {scrub(e)[:700]}") from None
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
    print(f"  run      {name}: {len(rows)} rows, billed {billed / 1e9:,.3f} GB (${cost_usd(billed):.4f}); session total ${totals()['usd']:.3f}", flush=True)
    if save:
        RES.mkdir(parents=True, exist_ok=True)
        with open(RES / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            for r in rows:
                w.writerow({c: r[c] for c in cols})
    return rows
