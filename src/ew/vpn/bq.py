"""BigQuery helpers of the VPN session (jobs B, C, D).

From _archive/scripts/pull/bq.py (22 Oct pull): every query is dry-run and logged first; a query whose dry run is over the per-query cap, or that would take the session over its cap,
stops with NeedApproval unless its name is in `approved_large` of configs/vpn_pull.yaml; `maximum_bytes_billed` is the dry run + 10%; the job id of a started query is saved in the job
state so a crashed run re-attaches to the finished job for free; rows are read through the Storage Read API with a REST fallback. Changes: the budget is one file for the whole session
(logs/vpn1/bq_budget.json), the caps are read from configs/vpn_pull.yaml, and the client is created only when a query is made (credentials: Google application default credentials,
loaded by the library; nothing is read from .secrets/).
"""

from __future__ import annotations

import csv
import json
import math
import os
from typing import Any, Dict, Iterator, List, Optional

from ew.vpn import core as K


class NeedApproval(RuntimeError):
    """A query is over the per-query cap or would take the session over its cap."""


def dataset() -> str:
    return str(K.bigquery_cfg()["SOURCE_DATASET"])


def host_expr() -> str:
    return K.settings()["bigquery"]["host"]


def _budget_path():
    return K.ROOT / K.settings()["log_dir"] / "bq_budget.json"


def billed_total() -> float:
    p = _budget_path()
    return float(json.loads(p.read_text()).get("billed_bytes", 0)) if p.exists() else 0.0


def add_billed(b: float) -> None:
    p = _budget_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = json.loads(p.read_text()) if p.exists() else {"billed_bytes": 0}
    cur["billed_bytes"] = float(cur.get("billed_bytes", 0)) + float(b)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cur))
    os.replace(tmp, p)


def query_log(row: Dict[str, Any]) -> None:
    p = K.ROOT / K.settings()["log_dir"] / "query_log.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = ["time", "job", "name", "kind", "dry_run_bytes", "dry_run_cost_usd", "status", "billed_bytes", "billed_cost_usd", "job_id"]
    new = not p.exists()
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in fields} | {"time": K.now()})


class Session:
    """The queries of one job."""

    def __init__(self, job: K.Job, client_factory=None):
        self.job = job
        self.cfg = K.settings()["bigquery"]
        self._client = None
        self._factory = client_factory

    @property
    def client(self):
        if self._client is None:
            if self._factory:
                self._client = self._factory()
            else:
                from google.cloud import bigquery
                self._client = bigquery.Client(project=K.bigquery_cfg()["QUERY_PROJECT"], location=self.cfg.get("location"))
        return self._client

    def dry(self, sql: str, params: List[Any], name: str) -> int:
        """Free dry run, logged. Returns the bytes the query would scan."""
        from google.cloud import bigquery
        cfg = bigquery.QueryJobConfig(query_parameters=params, dry_run=True, use_query_cache=False)
        b = int(self.client.query(sql, job_config=cfg).total_bytes_processed)
        cost = b / 1e12 * float(self.cfg["usd_per_tb"])
        query_log({"job": self.job.name, "name": name, "kind": "dry", "dry_run_bytes": b, "dry_run_cost_usd": f"{cost:.3f}", "status": "dry run"})
        self.job.log(f"  dry run {name}: {b / 1e9:,.1f} GB scanned, ${cost:.2f}")
        return b

    def guard(self, name: str, b: int) -> None:
        if name in set(self.cfg.get("approved_large") or ()):
            if billed_total() + b > float(self.cfg["session_cap_gb"]) * 1e9:
                raise NeedApproval(f"NEEDS APPROVAL: {name} ({b / 1e9:,.0f} GB) would take the session past {self.cfg['session_cap_gb']} GB ({billed_total() / 1e9:,.0f} GB billed so far)")
            return
        if b > float(self.cfg["per_query_cap_gb"]) * 1e9:
            raise NeedApproval(f"NEEDS APPROVAL: {name} would scan {b / 1e9:,.0f} GB (per-query cap {self.cfg['per_query_cap_gb']} GB)")
        if billed_total() + b > float(self.cfg["session_cap_gb"]) * 1e9:
            raise NeedApproval(f"NEEDS APPROVAL: {name} ({b / 1e9:,.0f} GB) would take the session past {self.cfg['session_cap_gb']} GB ({billed_total() / 1e9:,.0f} GB billed so far)")

    def start(self, sql: str, params: List[Any], name: str, dry_bytes: int):
        """Start the query job of this name, or re-attach to the one already started (the finished result is read for free)."""
        from google.cloud import bigquery
        jobs = self.job.load_state().get("jobs", {})
        if jobs.get(name, {}).get("job_id"):
            j = self.client.get_job(jobs[name]["job_id"], location=jobs[name]["location"])
            self.job.log(f"  {name}: re-attached to job {j.job_id[:12]}... ({j.state})")
            return j
        self.guard(name, dry_bytes)
        self.job.check_disk()
        cap = int(math.ceil(dry_bytes * 1.1)) + 10 ** 7
        j = self.client.query(sql, job_config=bigquery.QueryJobConfig(query_parameters=params, maximum_bytes_billed=cap))
        self.job.update_state(f"jobs/{name}", {"job_id": j.job_id, "location": j.location, "started": K.now(), "dry_run_bytes": dry_bytes})
        return j

    def finish(self, j, name: str, dry_bytes: int):
        """Wait for the job and record its billed bytes once. A failed job is forgotten so a re-run starts it again."""
        try:
            j.result()
        except Exception:
            self.job.update_state(f"jobs/{name}", {})
            query_log({"job": self.job.name, "name": name, "kind": "run", "dry_run_bytes": dry_bytes, "status": "FAILED", "job_id": j.job_id})
            raise
        billed = j.total_bytes_billed or 0
        st = self.job.load_state().get("jobs", {}).get(name, {})
        if not st.get("billed_bytes_recorded"):
            add_billed(billed)
            self.job.update_state(f"jobs/{name}/billed_bytes_recorded", billed)
            query_log({"job": self.job.name, "name": name, "kind": "run", "dry_run_bytes": dry_bytes, "status": "done", "billed_bytes": billed,
                       "billed_cost_usd": f"{billed / 1e12 * float(self.cfg['usd_per_tb']):.3f}", "job_id": j.job_id})
        return j

    def batches(self, j) -> Iterator[List[Dict[str, Any]]]:
        """Result rows as lists of dicts, through the Storage Read API (as in the October pull) with a REST fallback."""
        result = j.result()
        try:
            from google.cloud import bigquery_storage
            for b in result.to_arrow_iterable(bqstorage_client=bigquery_storage.BigQueryReadClient()):
                yield b.to_pylist()
        except Exception as e:      # noqa: BLE001
            self.job.log(f"    storage API unavailable ({type(e).__name__}); reading through REST")
            for page in j.result(page_size=50_000).pages:
                yield [dict(r) for r in page]

    def small(self, sql: str, params: List[Any], name: str, *, cap_gb: Optional[float] = None) -> Optional[List[Dict[str, Any]]]:
        """A counts-only query: dry run, guard against `cap_gb`, run, return the (small) result rows. Returns None when the dry run is over the cap (logged, not run)."""
        b = self.dry(sql, params, name)
        if cap_gb is not None and b > cap_gb * 1e9:
            self.job.log(f"  {name}: SKIPPED, {b / 1e9:,.0f} GB is over the cap of {cap_gb:g} GB for one check")
            return None
        j = self.start(sql, params, name, b)
        self.finish(j, name, b)
        self.job.update_state("scanned_bytes", float(self.job.load_state().get("scanned_bytes", 0)) + float(b))
        return [r for batch in self.batches(j) for r in batch]


def scalars(**vals: str) -> List[Any]:
    from google.cloud import bigquery
    return [bigquery.ScalarQueryParameter(k, "STRING", v) for k, v in vals.items()]


def arrays(**vals: List[str]) -> List[Any]:
    from google.cloud import bigquery
    return [bigquery.ArrayQueryParameter(k, "STRING", list(v)) for k, v in vals.items()]
