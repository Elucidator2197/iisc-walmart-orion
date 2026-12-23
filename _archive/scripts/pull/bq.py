"""BigQuery helpers for the 22 Oct pull: every query is dry-run and logged first; the budget guards stop anything over
200 GB (or past 1 TB in total) unless the user approved that query by name in runs/2026-10-22_pull/approvals.json."""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

from google.cloud import bigquery  # noqa: E402

from orion_ew.common import config as C  # noqa: E402

BQ = C.cfg("bigquery")
QUERY_PROJECT, SOURCE_DATASET = BQ["QUERY_PROJECT"], BQ["SOURCE_DATASET"]
APPROVALS = K.RUN / "approvals.json"


class NeedApproval(SystemExit):
    pass


def client():
    return bigquery.Client(project=QUERY_PROJECT)


def approved(name):
    return name in (json.loads(APPROVALS.read_text()) if APPROVALS.exists() else {})


def dry(cl, sql, params, name, kind="data"):
    """Free dry run; logged with bytes and list-price cost. Returns bytes."""
    cfg = bigquery.QueryJobConfig(query_parameters=params, dry_run=True, use_query_cache=False)
    b = cl.query(sql, job_config=cfg).total_bytes_processed
    cost = b / 1e12 * K.USD_PER_TB
    K.query_log({"name": name, "kind": kind, "dry_run_bytes": b, "dry_run_cost_usd": f"{cost:.3f}", "status": "dry run"})
    K.log(f"  dry run {name}: {b / 1e9:,.1f} GB scanned, ${cost:.2f}")
    return b


def guard(name, b):
    """Raise unless this query is inside the standing approval (< 200 GB, total < 1 TB) or approved by name."""
    if approved(name):
        return
    if b > K.BUDGET_PER_QUERY_BYTES:
        raise NeedApproval(f"NEEDS APPROVAL: {name} would scan {b / 1e9:,.0f} GB (> 200 GB)")
    jobs = K.load_state().get("jobs", {})
    inflight = sum(j.get("dry_run_bytes", 0) for j in jobs.values() if j.get("job_id") and not j.get("billed_bytes_recorded"))
    if K.billed_total() + inflight + b > K.BUDGET_TOTAL_BYTES:
        raise NeedApproval(f"NEEDS APPROVAL: {name} ({b / 1e9:,.0f} GB) would take this prompt past 1 TB "
                           f"({(K.billed_total() + inflight) / 1e9:,.0f} GB billed or running)")


def start(cl, sql, params, name, dry_bytes):
    """Start (or re-attach to) the query job of this name. The job id is saved so a crash re-reads the finished result
    for free instead of scanning again."""
    jobs = K.load_state().get("jobs", {})
    if jobs.get(name, {}).get("job_id"):
        job = cl.get_job(jobs[name]["job_id"], location=jobs[name]["location"])
        K.log(f"  {name}: re-attached to job {job.job_id[:12]}... ({job.state})")
        return job
    guard(name, dry_bytes)
    K.check_disk()
    cap = int(math.ceil(dry_bytes * 1.1)) + 10**7
    cfg = bigquery.QueryJobConfig(query_parameters=params, maximum_bytes_billed=cap)
    job = cl.query(sql, job_config=cfg)
    K.update_state(f"jobs/{name}", {"job_id": job.job_id, "location": job.location, "started": K.now(),
                                    "dry_run_bytes": dry_bytes})
    return job


def finish(job, name, dry_bytes):
    """Wait for the job, record its billed bytes once, return the job. A failed job is forgotten so a re-run starts it
    again (a query that failed on the byte cap bills nothing)."""
    try:
        job.result()
    except Exception:
        K.update_state(f"jobs/{name}", {})
        K.query_log({"name": name, "kind": "run", "dry_run_bytes": dry_bytes, "status": "FAILED", "job_id": job.job_id})
        raise
    billed = job.total_bytes_billed or 0
    st = K.load_state().get("jobs", {}).get(name, {})
    if not st.get("billed_bytes_recorded"):
        K.add_billed(billed)
        K.update_state(f"jobs/{name}/billed_bytes_recorded", billed)
        K.query_log({"name": name, "kind": "run", "dry_run_bytes": dry_bytes,
                     "dry_run_cost_usd": f"{dry_bytes / 1e12 * K.USD_PER_TB:.3f}", "status": "done",
                     "billed_bytes": billed, "billed_cost_usd": f"{billed / 1e12 * K.USD_PER_TB:.3f}",
                     "job_id": job.job_id})
    return job


def arrow_batches(job):
    """Result rows as lists of dicts, via the Storage Read API (as in the October pull) with a REST fallback."""
    result = job.result()
    try:
        from google.cloud import bigquery_storage
        for b in result.to_arrow_iterable(bqstorage_client=bigquery_storage.BigQueryReadClient()):
            yield b.to_pylist()
    except Exception as e:      # noqa: BLE001
        K.log(f"    storage API unavailable ({type(e).__name__}); reading through REST")
        for page in job.result(page_size=50_000).pages:
            yield [dict(r) for r in page]


def param_arrays(**arrays):
    return [bigquery.ArrayQueryParameter(k, "STRING", list(v)) for k, v in arrays.items()]


def scalars(**vals):
    return [bigquery.ScalarQueryParameter(k, "STRING", v) for k, v in vals.items()]
