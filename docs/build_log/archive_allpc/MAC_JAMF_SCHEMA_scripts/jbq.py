"""Metadata-only BigQuery helper for MAC_JAMF_SCHEMA (column names of the Jamf, Mac engineering and Mac app-install tables).

Rules it enforces (from the task brief):
  * only INFORMATION_SCHEMA views are read (COLUMNS, COLUMN_FIELD_PATHS, TABLES, TABLE_STORAGE, PARTITIONS, TABLE_OPTIONS); a query that names any other table,
    view or meta-table (also `__TABLES__`) is refused before any call, so no table row can be read, not even a LIMIT or a sample;
  * only SELECT / WITH statements; CREATE, INSERT, UPDATE, DELETE, MERGE, DROP, ALTER, EXPORT, ... are refused;
  * every query is dry-run first and the bytes it would scan are printed and logged; `plan()` dry-runs the whole set, prints the projected cost and stops (NeedApproval)
    if it, or the running total, would pass SESSION_CAP_USD ($1);
  * maximum_bytes_billed = dry run + 10 % + 20 MB (BigQuery bills at least 10 MiB per query), so a run can not bill more than it showed;
  * a result may only have the columns the caller declared;
  * project and dataset names are replaced by <name> in everything that is printed, logged or written.
Credentials: the Google application default credentials, loaded by the client library (nothing is read from .secrets/).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TMP = ROOT / "results" / "mac_jamf_schema" / "_tmp"          # scratch: deleted at the end
RES = TMP / "bq"
ROLES_JSON = TMP / "roles.json"                              # {role: {project, dataset, tables}}: names, scratch only
DATASETS_TXT = TMP / "all_datasets.txt"                      # every dataset id listed, scratch only (the privacy scan reads it)
OUT = ROOT / "reports" / "mac_jamf_schema"
LOG = OUT / "bq_query_log.csv"

USD_PER_TIB = 6.25            # on-demand price used by configs/vpn_pull.yaml (usd_per_tb); BigQuery bills per TiB = 2**40 bytes
MIN_BILLED = 10 * 2 ** 20     # BigQuery bills at least 10 MiB per query
SESSION_CAP_USD = 1.0         # the brief: stop and ask if the total passes $1
PER_QUERY_CAP_GB = 1.0        # a metadata query is far below this; more means something is wrong: stop
MAX_ROWS = 60000              # column and partition metadata only

FORBIDDEN = re.compile(r"\b(CREATE|INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|EXPORT|TRUNCATE|CALL|EXECUTE|GRANT|REVOKE|DECLARE|BEGIN|COMMIT|ROLLBACK|ASSERT)\b", re.I)
ALLOWED_VIEWS = {"COLUMNS", "COLUMN_FIELD_PATHS", "TABLES", "TABLE_STORAGE", "PARTITIONS", "TABLE_OPTIONS"}
REF = re.compile(r"\b(?:FROM|JOIN)\s+(`[^`]+`|[^\s(),;]+)", re.I)


class NeedApproval(RuntimeError):
    """A dry run is over the per-query cap, or the projected or running total would pass the dollar cap: nothing more is run."""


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
    """Project / dataset names to hide in anything printed, logged or written."""
    for n in names:
        for part in str(n).replace("`", ".").split("."):
            if len(part) > 3 and part not in _NAMES:
                _NAMES.append(part)


def scrub(text: Any) -> str:
    out = str(text)
    s = settings()
    parts = [p for k in ("project", "dataset") for p in s[k].replace("`", ".").split(".") if len(p) > 3] + _NAMES
    for part in sorted(set(parts), key=len, reverse=True):
        out = out.replace(part, "<name>")
    return re.sub(r"Job ID: \S+", "Job ID: <id>", out)


def cost_usd(b: float) -> float:
    return b / 2 ** 40 * USD_PER_TIB


def billed_estimate(b: int) -> int:
    return max(int(b), MIN_BILLED)


def _code_only(sql: str) -> str:
    body = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"'(?:[^'\\]|\\.)*'", "''", body)          # string literals are not code


def check_read_only(sql: str) -> None:
    body = _code_only(sql)
    m = FORBIDDEN.search(body)
    if m:
        raise ValueError(f"not a read-only SELECT: contains {m.group(1)!r}")
    if not re.match(r"\s*(WITH|SELECT)\b", body, re.I):
        raise ValueError("a query must start with WITH or SELECT")


def check_metadata_only(sql: str) -> None:
    """Every FROM / JOIN target must be one of the allowed INFORMATION_SCHEMA views; anything else (a table, a view, __TABLES__, UNNEST of a table) is refused."""
    body = _code_only(sql)
    refs = REF.findall(body)
    if not refs:
        raise ValueError("a metadata query must read an INFORMATION_SCHEMA view")
    for r in refs:
        t = r.strip("`")
        m = re.search(r"(?:^|\.)INFORMATION_SCHEMA\.(\w+)$", t, re.I)
        if not m or m.group(1).upper() not in ALLOWED_VIEWS:
            raise ValueError(f"only INFORMATION_SCHEMA views {sorted(ALLOWED_VIEWS)} may be read; refused a target of {len(t)} characters")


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
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), name, kind, "" if dry_bytes is None else dry_bytes, "" if billed is None else billed, scrub(status), "" if rows is None else rows])


def totals() -> Dict[str, float]:
    """Billed bytes of the runs in the log (a dry run is free)."""
    billed = n_run = n_dry = 0
    if LOG.exists():
        for r in csv.DictReader(open(LOG, encoding="utf-8")):
            if r["kind"] == "run" and r["status"] == "done":
                billed += int(r["billed_bytes"] or 0)
                n_run += 1
            elif r["kind"] == "dry":
                n_dry += 1
    return {"queries_run": n_run, "dry_runs": n_dry, "billed_bytes": billed, "usd": cost_usd(billed)}


def dry(sql: str, name: str) -> int:
    """Free dry run; prints and logs the bytes the query would scan."""
    from google.cloud import bigquery
    check_read_only(sql)
    check_metadata_only(sql)
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        b = int(j.total_bytes_processed or 0)
    except Exception as e:      # noqa: BLE001
        log_row(name, "dry", None, None, "dry run failed: " + type(e).__name__)
        raise RuntimeError(f"dry run of {name} failed: {type(e).__name__}: {scrub(e)[:500]}") from None
    log_row(name, "dry", b, None, "dry run")
    print(f"  dry run  {name}: {b / 1e6:,.2f} MB would be scanned (billed at least 10 MiB: ${cost_usd(billed_estimate(b)):.5f})", flush=True)
    return b


def guard_budget(name: str, b: int, projected_usd: float = 0.0) -> None:
    if b > PER_QUERY_CAP_GB * 1e9:
        log_row(name, "run", b, None, f"NOT RUN: {b / 1e9:,.1f} GB is over the cap of {PER_QUERY_CAP_GB:g} GB")
        raise NeedApproval(f"{name}: dry run {b / 1e9:,.1f} GB is over the {PER_QUERY_CAP_GB:g} GB cap; not run")
    spent = totals()["usd"]
    if spent + max(projected_usd, cost_usd(billed_estimate(b))) > SESSION_CAP_USD:
        log_row(name, "run", b, None, f"NOT RUN: total would pass ${SESSION_CAP_USD:g}")
        raise NeedApproval(f"{name}: ${spent:.4f} spent + ${max(projected_usd, cost_usd(billed_estimate(b))):.4f} would pass the ${SESSION_CAP_USD:g} cap; not run")


def run_dry_checked(sql: str, name: str, expect_cols: Sequence[str], b: int, *, save: bool = True) -> List[Dict[str, Any]]:
    """Run a query that has been dry-run (bytes b): shape check, save the rows to results/.../bq/<name>.csv. Returns the rows (dicts)."""
    from google.cloud import bigquery
    cap = int(math.ceil(b * 1.1)) + 2 * MIN_BILLED
    try:
        j = client().query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
        res = j.result()
        rows = [dict(r) for r in res]
    except Exception as e:      # noqa: BLE001
        log_row(name, "run", b, None, "FAILED: " + type(e).__name__)
        raise RuntimeError(f"run of {name} failed: {type(e).__name__}: {scrub(e)[:500]}") from None
    billed = int(j.total_bytes_billed or 0)
    cols = [f.name for f in res.schema]
    extra = [c for c in cols if c not in set(expect_cols)]
    if extra:
        log_row(name, "run", b, billed, f"RESULT DISCARDED: undeclared columns {extra}", len(rows))
        raise ValueError(f"{name}: result has undeclared columns {extra}; discarded")
    if len(rows) > MAX_ROWS:
        log_row(name, "run", b, billed, f"RESULT DISCARDED: {len(rows)} rows", len(rows))
        raise ValueError(f"{name}: {len(rows)} rows is more than a metadata result; discarded")
    log_row(name, "run", b, billed, "done", len(rows))
    print(f"  run      {name}: {len(rows)} rows, billed {billed / 1e6:,.2f} MB (${cost_usd(billed):.5f}); running total ${totals()['usd']:.5f}", flush=True)
    if save:
        RES.mkdir(parents=True, exist_ok=True)
        with open(RES / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            for r in rows:
                w.writerow({c: r[c] for c in cols})
    return rows


def run(sql: str, name: str, expect_cols: Sequence[str], *, save: bool = True) -> List[Dict[str, Any]]:
    """Dry run, caps check, run."""
    b = dry(sql, name)
    guard_budget(name, b)
    return run_dry_checked(sql, name, expect_cols, b, save=save)


def plan(jobs: Dict[str, Tuple[str, Sequence[str]]]) -> Dict[str, int]:
    """Dry-run every job first (free), print the projected cost of running them all, and stop if that, added to the running total, would pass the cap. Returns {name: dry bytes}."""
    sizes: Dict[str, int] = {}
    for name, (sql, _cols) in jobs.items():
        sizes[name] = dry(sql, name)
    projected = sum(cost_usd(billed_estimate(b)) for b in sizes.values())
    spent = totals()["usd"]
    print(f"projected cost of {len(sizes)} queries: ${projected:.5f}; spent so far ${spent:.5f}; cap ${SESSION_CAP_USD:g}", flush=True)
    if spent + projected > SESSION_CAP_USD:
        raise NeedApproval(f"projected ${projected:.4f} + spent ${spent:.4f} would pass the ${SESSION_CAP_USD:g} cap; nothing run")
    return sizes


def load_roles() -> Dict[str, Dict[str, Any]]:
    if not ROLES_JSON.is_file():
        raise FileNotFoundError(f"{ROLES_JSON.relative_to(ROOT)} is missing: run j1_discover.py first")
    roles = json.loads(ROLES_JSON.read_text())
    for info in roles.values():
        register_names(info["project"], info["dataset"])
    return roles
