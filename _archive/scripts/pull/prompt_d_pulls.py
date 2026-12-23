#!/usr/bin/env python3
"""Prompt D - comprehensive BigQuery pull script.

Steps:
  Step 2   Retired non-Windows PCs (Mac + other, not VM): 7,823 hosts, Feb-Jul readings
  Step 2b  Older readings Sep 2025 - Jan 2026 for ALL PCs (fleet + retired Win + retired Mac/other)
  Step 3   Newest readings (Oct 22-24) + weekly logged-in users (W43+)
  Step 4   Source catalog (INFORMATION_SCHEMA, row counts, fill rates)

Usage:
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py step2
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py step2b
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py step3-readings
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py step3-users
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py step4
    .venv/bin/python3 scripts/pull/prompt_d_pulls.py all
"""

import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import shutil
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "pull"))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd
from google.cloud import bigquery
from orion_ew.common.config import cfg as _cfg
from orion_ew.data import ingest as I

# ── constants ─────────────────────────────────────────────────────────
PROMPT = "Prompt D"
BQ = _cfg("bigquery")
QUERY_PROJECT = BQ["QUERY_PROJECT"]
SOURCE_DATASET = BQ["SOURCE_DATASET"]
HOST_EXPR = "LOWER(SPLIT(computer_name, '.')[OFFSET(0)])"

RUN_DIR = ROOT / "runs" / "2026-10-24_D"
LOG_FILE = RUN_DIR / "prompt_d.log"
QUERY_LOG_FILE = RUN_DIR / "query_log.csv"
RESULTS_FILE = RUN_DIR / "prompt_d_results.json"
INCOMING = ROOT / "data" / "incoming"
FLEET_PARQUET = ROOT / "data" / "fleet" / "pcs.parquet"

CORE_TABLES = [
    "device_daily_detail",
    "device_performance_daily_summary",
    "device_performance_event_daily_summary",
    "application_crash_daily_log",
]

MIN_FREE_GB = 15.0
USD_PER_TB = 6.25
BUDGET_TOTAL_BYTES = 2_600e9  # 2,600 GB budget for this prompt
CHUNK = 1 << 22

PF, DF, EC = I.PERF_FIELDS, I.DETAIL_FIELDS, I.EVENT_CATS
MISSING = sorted(I._MISSING)
READINGS = list(PF) + list(DF) + ["event_total"] + list(EC.values()) + ["crash_count"]

MANIFEST_FIELDS = ["source", "table", "pull", "group", "week", "file", "rows", "pcs",
                   "first_day", "last_day", "size_bytes", "sha256_gz",
                   "sha256_plain_before_gzip", "verified", "bytes_scanned",
                   "cost_usd", "query_job", "pulled_at", "notes"]
QUERY_FIELDS = ["time", "name", "kind", "dry_run_bytes", "dry_run_cost_usd",
                "status", "billed_bytes", "billed_cost_usd", "job_id", "note"]


# ── helpers ───────────────────────────────────────────────────────────
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gb():
    return shutil.disk_usage(ROOT).free / 1e9


def check_disk(extra_gb=0.0):
    f = free_gb()
    if f - extra_gb < MIN_FREE_GB:
        raise SystemExit(f"STOP: {f:.1f} GB free (need {MIN_FREE_GB} GB + {extra_gb:.1f} GB)")
    return f


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def sha256_gunzip(p):
    h = hashlib.sha256()
    with gzip.open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def query_log(row):
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    new = not QUERY_LOG_FILE.exists()
    with open(QUERY_LOG_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, QUERY_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in QUERY_FIELDS} | {"time": now()})


def manifest_add(row):
    INCOMING.mkdir(parents=True, exist_ok=True)
    mf = INCOMING / "PULL_MANIFEST.csv"
    new = not mf.exists()
    with open(mf, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, MANIFEST_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in MANIFEST_FIELDS})


def load_results():
    return json.loads(RESULTS_FILE.read_text()) if RESULTS_FILE.exists() else {}


def save_results(results):
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RESULTS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(results, indent=2, default=str))
    os.replace(tmp, RESULTS_FILE)


_billed_total = 0


def add_billed(b):
    global _billed_total
    _billed_total += b


# ── BQ helpers ────────────────────────────────────────────────────────
def bq_client():
    return bigquery.Client(project=QUERY_PROJECT)


def dry_run(cl, sql, params, name, kind="data"):
    """Free dry run; returns bytes that would be scanned."""
    cfg = bigquery.QueryJobConfig(query_parameters=params, dry_run=True, use_query_cache=False)
    try:
        b = cl.query(sql, job_config=cfg).total_bytes_processed
    except Exception as e:
        err = str(e)
        if ("401" in err or "Unauthorized" in err) and "400" not in err:
            log(f"AUTH FAILURE on dry run {name}: {type(e).__name__}: {e}")
            raise SystemExit(f"AUTH FAILURE (401/403): {e}")
        if "403" in err and "Forbidden" in err:
            log(f"AUTH FAILURE on dry run {name}: {type(e).__name__}: {e}")
            raise SystemExit(f"AUTH FAILURE (401/403): {e}")
        raise
    cost = b / 1e12 * USD_PER_TB
    query_log({"name": name, "kind": kind, "dry_run_bytes": b,
               "dry_run_cost_usd": f"{cost:.4f}", "status": "dry run"})
    log(f"  DRY RUN {name}: {b / 1e9:,.2f} GB, ${cost:.4f}")
    return b


def run_query(cl, sql, params, name, dry_bytes):
    """Run a query with byte cap, log, return the job."""
    cap = int(math.ceil(dry_bytes * 1.1)) + 10**7
    cfg = bigquery.QueryJobConfig(query_parameters=params, maximum_bytes_billed=cap)
    try:
        job = cl.query(sql, job_config=cfg)
        log(f"  STARTED {name}: job {job.job_id[:12]}...")
        job.result()
    except Exception as e:
        err = str(e)
        if ("401" in err or "Unauthorized" in err) and "400" not in err:
            log(f"AUTH FAILURE on query {name}: {type(e).__name__}: {e}")
            raise SystemExit(f"AUTH FAILURE (401/403): {e}")
        if "403" in err and "Forbidden" in err:
            log(f"AUTH FAILURE on query {name}: {type(e).__name__}: {e}")
            raise SystemExit(f"AUTH FAILURE (401/403): {e}")
        raise
    billed = job.total_bytes_billed or 0
    add_billed(billed)
    query_log({"name": name, "kind": "run", "dry_run_bytes": dry_bytes,
               "dry_run_cost_usd": f"{dry_bytes / 1e12 * USD_PER_TB:.4f}",
               "status": "done", "billed_bytes": billed,
               "billed_cost_usd": f"{billed / 1e12 * USD_PER_TB:.4f}",
               "job_id": job.job_id})
    log(f"  DONE {name}: billed {billed / 1e9:,.2f} GB (${billed / 1e12 * USD_PER_TB:.4f})")
    return job


def arrow_batches(job):
    result = job.result()
    try:
        from google.cloud import bigquery_storage
        for b in result.to_arrow_iterable(
                bqstorage_client=bigquery_storage.BigQueryReadClient()):
            yield b.to_pylist()
    except Exception:
        log("    Storage API unavailable; reading through REST")
        for page in job.result(page_size=50_000).pages:
            yield [dict(r) for r in page]


# ── GzWriter (same as common.py) ──────────────────────────────────────
class GzWriter:
    def __init__(self, final):
        self.final = Path(final)
        self.part = self.final.with_name(self.final.name + ".partial")
        self.final.parent.mkdir(parents=True, exist_ok=True)
        if self.final.exists():
            raise SystemExit(f"{self.final} exists - refusing to overwrite")
        self.f = gzip.open(self.part, "wb", compresslevel=6)
        self.h = hashlib.sha256()
        self.rows, self.pcs, self.first, self.last = 0, set(), None, None

    def write(self, line, pc=None, days=()):
        b = line.encode("utf-8")
        self.f.write(b)
        self.h.update(b)
        self.rows += 1
        if pc is not None:
            self.pcs.add(pc)
        for day in days:
            if day:
                day = str(day)[:10]
                self.first = day if self.first is None or day < self.first else self.first
                self.last = day if self.last is None or day > self.last else self.last

    def abort(self):
        try:
            self.f.close()
        finally:
            if self.part.exists():
                self.part.unlink()

    def close(self):
        self.f.close()
        h_plain = self.h.hexdigest()
        if sha256_gunzip(self.part) != h_plain:
            self.part.unlink()
            raise SystemExit(f"CHECKSUM MISMATCH for {self.final}; file discarded")
        os.replace(self.part, self.final)
        return {"rows": self.rows, "pcs": len(self.pcs), "first_day": self.first or "",
                "last_day": self.last or "", "size_bytes": self.final.stat().st_size,
                "sha256_gz": sha256_file(self.final), "sha256_plain": h_plain,
                "verified": "gunzip sha256 == plain sha256"}


# ── SQL builders (reused from fleet_history.py) ──────────────────────
WS = " \\t\\r\\n"
_T = f"TRIM(v, '{WS}')"
_S = f"LOWER(TRIM(v, '{WS}'))"
_NUMRE = "r'\\d+(?:\\.\\d+)?'"

PV_UDF = f"""
CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64 AS (
  CASE
    WHEN v IS NULL THEN NULL
    WHEN {_S} IN ({', '.join("'" + m + "'" for m in MISSING)}) OR STARTS_WITH({_S}, 'not available') OR STRPOS({_S}, 'error') > 0 THEN NULL
    WHEN STARTS_WITH({_S}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) / 2
    WHEN REGEXP_CONTAINS({_T}, r'^\\d+(?:\\.\\d+)?\\s*-\\s*\\d+(?:\\.\\d+)?$')
      THEN (SAFE_CAST(REGEXP_EXTRACT({_T}, r'^(\\d+(?:\\.\\d+)?)\\s*-') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({_T}, r'-\\s*(\\d+(?:\\.\\d+)?)$') AS FLOAT64)) / 2
    ELSE SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) END);
"""


def history_sql(d0, d1):
    SRC = SOURCE_DATASET
    key = "LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d"
    ok = (f"computer_name IS NOT NULL AND TRIM(computer_name) != '' AND LENGTH(SUBSTR(load_date, 1, 10)) = 10 "
          f"AND SUBSTR(load_date, 1, 10) BETWEEN '{d0}' AND '{d1}'")
    perf = ", ".join(f"MAX(pv({f})) AS {m}" for m, f in PF.items())
    det = ", ".join(f"MAX(pv({f})) AS {m}" for m, f in DF.items())
    cats = ", ".join(f"IFNULL(SUM(IF(cat = '{c}', v, NULL)), 0) AS {m}" for c, m in EC.items())
    return PV_UDF + f"""
WITH perf AS (SELECT {key}, {perf} FROM `{SRC}.device_performance_daily_summary` WHERE {ok} GROUP BY n, d),
det AS (SELECT {key}, {det} FROM `{SRC}.device_daily_detail` WHERE {ok} GROUP BY n, d),
ev0 AS (SELECT {key}, LOWER(IFNULL(event_category, '')) AS cat, MAX(pv(event_match_count)) AS v
        FROM `{SRC}.device_performance_event_daily_summary` WHERE {ok} GROUP BY n, d, cat),
ev AS (SELECT n, d, IFNULL(SUM(IF(v IS NOT NULL AND cat != '' AND NOT STARTS_WITH(cat, '['), v, NULL)), 0) AS event_total, {cats}
       FROM ev0 GROUP BY n, d),
cr0 AS (SELECT {key}, IFNULL(process_name, '') AS p, MAX(pv(crash_count)) AS v
        FROM `{SRC}.application_crash_daily_log` WHERE {ok} GROUP BY n, d, p),
cr AS (SELECT n, d, IFNULL(SUM(v), 0) AS crash_count FROM cr0 GROUP BY n, d),
pres AS (SELECT n, d FROM perf UNION DISTINCT SELECT n, d FROM det UNION DISTINCT SELECT n, d FROM ev0 UNION DISTINCT SELECT n, d FROM cr0)
SELECT pres.n, pres.d, {', '.join('perf.' + m for m in PF)}, {', '.join('det.' + m for m in DF)},
       IFNULL(ev.event_total, 0) AS event_total, {', '.join(f'IFNULL(ev.{m}, 0) AS {m}' for m in EC.values())},
       IFNULL(cr.crash_count, 0) AS crash_count
FROM pres LEFT JOIN perf USING (n, d) LEFT JOIN det USING (n, d) LEFT JOIN ev USING (n, d) LEFT JOIN cr USING (n, d)
ORDER BY pres.n, pres.d"""


def ordered_sql(d0, d1):
    base = history_sql(d0, d1).rsplit("ORDER BY", 1)[0]
    return base.replace(
        "SELECT pres.n, pres.d,",
        "SELECT pres.n, pres.d, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', pres.d)) AS wk,", 1
    ) + "ORDER BY wk DESC, pres.n, pres.d"


def users_sql(d0, d1):
    """Weekly logged-in users SQL (same as fleet_users.py)."""
    return f"""
WITH r AS (
  SELECT LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d, LOWER(TRIM(last_logged_in_user)) AS u
  FROM `{SOURCE_DATASET}.device_daily_detail`
  WHERE computer_name IS NOT NULL AND SUBSTR(load_date, 1, 10) BETWEEN '{d0}' AND '{d1}'
    AND last_logged_in_user IS NOT NULL AND TRIM(last_logged_in_user) != ''
    AND LOWER(TRIM(last_logged_in_user)) NOT IN ({', '.join("'" + m + "'" for m in MISSING)})
    AND STRPOS(LOWER(last_logged_in_user), 'error') = 0 AND STRPOS(LOWER(last_logged_in_user), 'no results') = 0),
c AS (SELECT n, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', d)) AS wk, u, COUNT(DISTINCT d) AS days FROM r GROUP BY n, wk, u)
SELECT n AS computer_name, wk, ARRAY_AGG(u ORDER BY days DESC, u LIMIT 1)[OFFSET(0)] AS top_user, MAX(days) AS top_user_days,
       COUNT(DISTINCT u) AS distinct_users, SUM(days) AS user_days
FROM c GROUP BY n, wk ORDER BY wk, n"""


# ── fleet list loading ────────────────────────────────────────────────
def load_fleet_hosts():
    """All hosts from pcs.parquet (420,305 total including all exclusion categories)."""
    return set(pd.read_parquet(FLEET_PARQUET, columns=["host"])["host"].str.lower())


def load_fleet_in_pop():
    """Just the 373,884 in-population fleet PCs."""
    df = pd.read_parquet(FLEET_PARQUET, columns=["host", "exclusion"])
    return set(df.loc[df["exclusion"] == "in", "host"].str.lower())


def load_fleet_retired_windows():
    """The 46,421 retired Windows PCs."""
    df = pd.read_parquet(FLEET_PARQUET, columns=["host", "exclusion"])
    return set(df.loc[df["exclusion"] == "retired", "host"].str.lower())


def load_retired_mac_other():
    """The remaining non-VM, non-Windows-pop retired hosts from all_retired_hosts.csv.gz."""
    all_retired_file = INCOMING / "retired_pcs" / "all_retired_hosts.csv.gz"
    if not all_retired_file.exists():
        log(f"WARNING: {all_retired_file} does not exist; returning empty set")
        return set()
    df = pd.read_csv(all_retired_file, dtype=str)
    # Exclude VMs
    virt_mask = df["is_virtual"].fillna("").str.lower() == "true"
    chassis_virt = df["chassis_type"].fillna("").str.lower().str.contains("virtual")
    is_vm = virt_mask | chassis_virt
    non_vm = df[~is_vm]
    # Exclude the Windows pop chassis already pulled
    win_chassis = {"Desktop", "Notebook", "Convertible", "Mini PC", "All-in-One",
                   "Mini Tower", "Space Saving", "Laptop", "Lunch Box"}
    is_mac_os = non_vm["operating_system"].fillna("").str.lower().str.contains("mac")
    in_win_pop = non_vm["chassis_type"].fillna("").isin(win_chassis) & ~is_mac_os
    remaining = non_vm[~in_win_pop]
    return set(remaining["host"].str.lower()), remaining


# ══════════════════════════════════════════════════════════════════════
# STEP 2: Retired non-Windows PCs (Mac + other, not VM) readings
# ══════════════════════════════════════════════════════════════════════

def step2():
    """Pull 15 readings for retired non-Windows, non-VM PCs (Feb 1 - Jul 26)."""
    t0 = time.time()
    log("=" * 70)
    log("STEP 2: Retired non-Windows PCs (Mac + other) - readings Feb-Jul")
    log("=" * 70)

    hosts_set, hosts_df = load_retired_mac_other()
    log(f"[Step 2] {len(hosts_set):,} retired Mac/other hosts to pull")

    if not hosts_set:
        log("[Step 2] No hosts found. Skipping.")
        return {"skipped": True, "reason": "no hosts"}

    cl = bq_client()
    d0, d1 = "2026-02-01", "2026-07-26"
    pull_name = "retired_mac_other"

    # Check if already done
    out_dir = INCOMING / pull_name
    done_marker = out_dir / "DONE"
    if done_marker.exists():
        log(f"[Step 2] Already done (marker exists). Skipping.")
        return {"skipped": True, "reason": "already done"}

    # Use ordered_sql (no host filter in SQL - scan is same regardless; filter locally)
    sql = ordered_sql(d0, d1)

    # Dry run
    nb = dry_run(cl, sql, [], "step2_retired_mac_other", "data")
    log(f"[Step 2] Dry run: {nb / 1e9:,.2f} GB, ${nb / 1e12 * USD_PER_TB:.4f}")

    if nb > BUDGET_TOTAL_BYTES:
        log(f"[Step 2] ABORT: scan exceeds budget")
        return {"error": "over budget"}

    check_disk()

    # Run the query
    job = run_query(cl, sql, [], "step2_retired_mac_other", nb)
    billed = job.total_bytes_billed or 0

    # Stream results, filter to our host set locally
    writers = {}
    total_rows, dropped = 0, 0
    all_pcs = set()
    weeks_info = []

    try:
        cur_wk = None
        for batch_rows in arrow_batches(job):
            for row in batch_rows:
                host = str(row["n"]).split(".")[0]
                if host not in hosts_set:
                    dropped += 1
                    continue

                wk = row.get("wk", "")
                if wk != cur_wk:
                    if cur_wk and cur_wk in writers:
                        r = writers[cur_wk].close()
                        weeks_info.append({"week": cur_wk, **r})
                        log(f"  Week {cur_wk}: {r['rows']:,} rows, {r['pcs']:,} PCs, {r['size_bytes'] / 1e3:.0f} KB")
                    cur_wk = wk
                    if wk not in writers:
                        writers[wk] = GzWriter(out_dir / f"core_readings_{wk}.jsonl.gz")

                out = {"computer_name": row["n"], "load_date": row["d"],
                       **{m: row[m] for m in READINGS}}
                writers[wk].write(
                    json.dumps(out, separators=(",", ":")) + "\n",
                    pc=host, days=(row["d"],))
                total_rows += 1
                all_pcs.add(host)

        # Close remaining
        for wk, w in sorted(writers.items()):
            if not w.final.exists():
                r = w.close()
                weeks_info.append({"week": wk, **r})
                log(f"  Week {wk}: {r['rows']:,} rows, {r['pcs']:,} PCs, {r['size_bytes'] / 1e3:.0f} KB")
    except BaseException:
        for w in writers.values():
            try:
                w.abort()
            except Exception:
                pass
        raise

    elapsed = time.time() - t0
    done_marker.parent.mkdir(parents=True, exist_ok=True)
    done_marker.write_text(f"{total_rows} rows, {len(all_pcs)} PCs\n")

    result = {
        "step": "Step 2: Retired Mac/other readings",
        "d0": d0, "d1": d1,
        "target_hosts": len(hosts_set),
        "matched_pcs": len(all_pcs),
        "total_rows": total_rows,
        "dropped_not_in_set": dropped,
        "scan_gb": round(nb / 1e9, 2),
        "scan_cost_usd": round(nb / 1e12 * USD_PER_TB, 4),
        "billed_gb": round(billed / 1e9, 2),
        "billed_cost_usd": round(billed / 1e12 * USD_PER_TB, 4),
        "weeks": len(weeks_info),
        "week_summary": [{k: v for k, v in w.items() if k in ("week", "rows", "pcs", "size_bytes")} for w in weeks_info],
        "total_output_bytes": sum(w.get("size_bytes", 0) for w in weeks_info),
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": now(),
    }
    log(f"[Step 2] Done: {total_rows:,} rows, {len(all_pcs):,} PCs, {len(weeks_info)} weeks, "
        f"billed {billed / 1e9:,.2f} GB, elapsed {elapsed:.0f}s")
    return result


# ══════════════════════════════════════════════════════════════════════
# STEP 2b: Older readings Sep 2025 - Jan 2026
# ══════════════════════════════════════════════════════════════════════

def step2b():
    """Pull 15 readings Sep 8 2025 - Jan 31 2026 for all PCs. Filter locally."""
    t0 = time.time()
    log("=" * 70)
    log("STEP 2b: Older readings Sep 2025 - Jan 2026 for ALL PCs")
    log("=" * 70)

    # Build the combined host set
    fleet_in = load_fleet_in_pop()
    fleet_retired_win = load_fleet_retired_windows()
    try:
        mac_other_set, _ = load_retired_mac_other()
    except Exception:
        mac_other_set = set()
    all_hosts = fleet_in | fleet_retired_win | mac_other_set
    log(f"[Step 2b] Combined host set: {len(all_hosts):,} (fleet {len(fleet_in):,} + "
        f"retired Win {len(fleet_retired_win):,} + Mac/other {len(mac_other_set):,})")

    cl = bq_client()
    d0, d1 = "2025-09-08", "2026-01-31"
    pull_name = "older_readings"

    out_dir = INCOMING / pull_name
    done_marker = out_dir / "DONE"
    if done_marker.exists():
        log(f"[Step 2b] Already done (marker exists). Skipping.")
        return {"skipped": True, "reason": "already done"}

    # No host filter in the SQL (unpartitioned tables scan same amount regardless)
    sql = ordered_sql(d0, d1)

    # Dry run
    nb = dry_run(cl, sql, [], "step2b_older_readings", "data")
    log(f"[Step 2b] Dry run: {nb / 1e9:,.2f} GB, ${nb / 1e12 * USD_PER_TB:.4f}")

    if _billed_total + nb > BUDGET_TOTAL_BYTES:
        log(f"[Step 2b] WARNING: running total {(_billed_total + nb) / 1e9:,.0f} GB approaching budget")

    check_disk()

    # Run the query
    job = run_query(cl, sql, [], "step2b_older_readings", nb)
    billed = job.total_bytes_billed or 0

    writers = {}
    total_rows, dropped = 0, 0
    all_pcs = set()
    weeks_info = []

    try:
        cur_wk = None
        for batch_rows in arrow_batches(job):
            for row in batch_rows:
                host = str(row["n"]).split(".")[0]
                if host not in all_hosts:
                    dropped += 1
                    continue

                wk = row.get("wk", "")
                if wk != cur_wk:
                    if cur_wk and cur_wk in writers:
                        r = writers[cur_wk].close()
                        weeks_info.append({"week": cur_wk, **r})
                        log(f"  Week {cur_wk}: {r['rows']:,} rows, {r['pcs']:,} PCs, {r['size_bytes'] / 1e6:.1f} MB")
                    cur_wk = wk
                    if wk not in writers:
                        writers[wk] = GzWriter(out_dir / f"core_readings_{wk}.jsonl.gz")

                out = {"computer_name": row["n"], "load_date": row["d"],
                       **{m: row[m] for m in READINGS}}
                writers[wk].write(
                    json.dumps(out, separators=(",", ":")) + "\n",
                    pc=host, days=(row["d"],))
                total_rows += 1
                all_pcs.add(host)

            # Check disk after each batch
            if free_gb() < MIN_FREE_GB + 1:
                log(f"[Step 2b] Disk low ({free_gb():.1f} GB free), stopping early")
                break

        for wk, w in sorted(writers.items()):
            if not w.final.exists():
                r = w.close()
                weeks_info.append({"week": wk, **r})
                log(f"  Week {wk}: {r['rows']:,} rows, {r['pcs']:,} PCs, {r['size_bytes'] / 1e6:.1f} MB")
    except BaseException:
        for w in writers.values():
            try:
                w.abort()
            except Exception:
                pass
        raise

    elapsed = time.time() - t0
    done_marker.parent.mkdir(parents=True, exist_ok=True)
    done_marker.write_text(f"{total_rows} rows, {len(all_pcs)} PCs\n")

    result = {
        "step": "Step 2b: Older readings Sep 2025 - Jan 2026",
        "d0": d0, "d1": d1,
        "target_hosts": len(all_hosts),
        "matched_pcs": len(all_pcs),
        "total_rows": total_rows,
        "dropped_not_in_set": dropped,
        "scan_gb": round(nb / 1e9, 2),
        "scan_cost_usd": round(nb / 1e12 * USD_PER_TB, 4),
        "billed_gb": round(billed / 1e9, 2),
        "billed_cost_usd": round(billed / 1e12 * USD_PER_TB, 4),
        "weeks": len(weeks_info),
        "week_summary": [{k: v for k, v in w.items() if k in ("week", "rows", "pcs", "size_bytes")} for w in weeks_info],
        "total_output_bytes": sum(w.get("size_bytes", 0) for w in weeks_info),
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": now(),
    }
    log(f"[Step 2b] Done: {total_rows:,} rows, {len(all_pcs):,} PCs, {len(weeks_info)} weeks, "
        f"billed {billed / 1e9:,.2f} GB, elapsed {elapsed:.0f}s")
    return result


# ══════════════════════════════════════════════════════════════════════
# STEP 3a: Newest readings (Oct 22 - 24)
# ══════════════════════════════════════════════════════════════════════

def step3_readings():
    """Pull 15 readings Oct 22 - 24 for all PCs."""
    t0 = time.time()
    log("=" * 70)
    log("STEP 3: Newest readings Oct 22-24")
    log("=" * 70)

    all_hosts = load_fleet_hosts()
    log(f"[Step 3] Fleet host set: {len(all_hosts):,} hosts")

    cl = bq_client()
    d0, d1 = "2026-10-22", "2026-10-24"
    pull_name = "newest_readings"

    out_dir = INCOMING / pull_name
    done_marker = out_dir / "DONE"
    if done_marker.exists():
        log(f"[Step 3] Already done. Skipping.")
        return {"skipped": True, "reason": "already done"}

    sql = ordered_sql(d0, d1)

    nb = dry_run(cl, sql, [], "step3_newest_readings", "data")
    log(f"[Step 3] Dry run: {nb / 1e9:,.2f} GB, ${nb / 1e12 * USD_PER_TB:.4f}")

    check_disk()

    job = run_query(cl, sql, [], "step3_newest_readings", nb)
    billed = job.total_bytes_billed or 0

    writers = {}
    total_rows, dropped = 0, 0
    all_pcs = set()
    weeks_info = []

    try:
        cur_wk = None
        for batch_rows in arrow_batches(job):
            for row in batch_rows:
                host = str(row["n"]).split(".")[0]
                # Keep all hosts (not filtering to fleet only for newest data)
                wk = row.get("wk", "")
                if wk != cur_wk:
                    if cur_wk and cur_wk in writers:
                        r = writers[cur_wk].close()
                        weeks_info.append({"week": cur_wk, **r})
                        log(f"  Week {cur_wk}: {r['rows']:,} rows, {r['pcs']:,} PCs")
                    cur_wk = wk
                    if wk not in writers:
                        writers[wk] = GzWriter(out_dir / f"core_readings_{wk}.jsonl.gz")

                out = {"computer_name": row["n"], "load_date": row["d"],
                       **{m: row[m] for m in READINGS}}
                writers[wk].write(
                    json.dumps(out, separators=(",", ":")) + "\n",
                    pc=host, days=(row["d"],))
                total_rows += 1
                all_pcs.add(host)

        for wk, w in sorted(writers.items()):
            if not w.final.exists():
                r = w.close()
                weeks_info.append({"week": wk, **r})
                log(f"  Week {wk}: {r['rows']:,} rows, {r['pcs']:,} PCs")
    except BaseException:
        for w in writers.values():
            try:
                w.abort()
            except Exception:
                pass
        raise

    elapsed = time.time() - t0
    done_marker.parent.mkdir(parents=True, exist_ok=True)
    done_marker.write_text(f"{total_rows} rows, {len(all_pcs)} PCs\n")

    result = {
        "step": "Step 3: Newest readings Oct 22-24",
        "d0": d0, "d1": d1,
        "matched_pcs": len(all_pcs),
        "total_rows": total_rows,
        "scan_gb": round(nb / 1e9, 2),
        "scan_cost_usd": round(nb / 1e12 * USD_PER_TB, 4),
        "billed_gb": round(billed / 1e9, 2),
        "billed_cost_usd": round(billed / 1e12 * USD_PER_TB, 4),
        "weeks": len(weeks_info),
        "week_summary": [{k: v for k, v in w.items() if k in ("week", "rows", "pcs", "size_bytes")} for w in weeks_info],
        "total_output_bytes": sum(w.get("size_bytes", 0) for w in weeks_info),
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": now(),
    }
    log(f"[Step 3] Done: {total_rows:,} rows, {len(all_pcs):,} PCs, "
        f"billed {billed / 1e9:,.2f} GB, elapsed {elapsed:.0f}s")
    return result


# ══════════════════════════════════════════════════════════════════════
# STEP 3b: Newest weekly logged-in users
# ══════════════════════════════════════════════════════════════════════

def step3_users():
    """Pull weekly logged-in users for the newest weeks (W43 partial, W44 if applicable)."""
    t0 = time.time()
    log("=" * 70)
    log("STEP 3b: Weekly logged-in users (newest weeks)")
    log("=" * 70)

    cl = bq_client()
    # W43 = Oct 19-25, W44 = Oct 26-Nov 1. Today is Oct 24.
    # The existing pull covered through Oct 21. Pull Oct 22 onward.
    d0, d1 = "2026-10-22", "2026-10-24"
    pull_name = "newest_users"

    out_dir = INCOMING / pull_name
    done_marker = out_dir / "DONE"
    if done_marker.exists():
        log(f"[Step 3b] Already done. Skipping.")
        return {"skipped": True, "reason": "already done"}

    sql = users_sql(d0, d1)

    nb = dry_run(cl, sql, [], "step3_users_weekly", "data")
    log(f"[Step 3b] Dry run: {nb / 1e9:,.2f} GB, ${nb / 1e12 * USD_PER_TB:.4f}")

    check_disk()

    job = run_query(cl, sql, [], "step3_users_weekly", nb)
    billed = job.total_bytes_billed or 0

    writers = {}
    total_rows = 0
    all_pcs = set()

    try:
        for batch_rows in arrow_batches(job):
            for r in batch_rows:
                wk = r.get("wk", "")
                w = writers.get(wk)
                if w is None:
                    w = writers[wk] = GzWriter(out_dir / f"device_user_weekly_{wk}.jsonl.gz")
                host = str(r["computer_name"]).split(".")[0]
                w.write(json.dumps(r, separators=(",", ":")) + "\n", pc=host)
                total_rows += 1
                all_pcs.add(host)

        weeks_info = {}
        for wk, w in sorted(writers.items()):
            if not w.final.exists():
                x = w.close()
                weeks_info[wk] = {"rows": x["rows"], "pcs": x["pcs"], "bytes": x["size_bytes"]}
                log(f"  Week {wk}: {x['rows']:,} rows, {x['pcs']:,} PCs")
    except BaseException:
        for w in writers.values():
            try:
                w.abort()
            except Exception:
                pass
        raise

    elapsed = time.time() - t0
    done_marker.parent.mkdir(parents=True, exist_ok=True)
    done_marker.write_text(f"{total_rows} rows\n")

    result = {
        "step": "Step 3b: Newest weekly users",
        "d0": d0, "d1": d1,
        "total_rows": total_rows,
        "total_pcs": len(all_pcs),
        "scan_gb": round(nb / 1e9, 2),
        "billed_gb": round(billed / 1e9, 2),
        "weeks": weeks_info,
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": now(),
    }
    log(f"[Step 3b] Done: {total_rows:,} user-weeks, {len(all_pcs):,} PCs, "
        f"billed {billed / 1e9:,.2f} GB, elapsed {elapsed:.0f}s")
    return result


# ══════════════════════════════════════════════════════════════════════
# STEP 4: Source catalog
# ══════════════════════════════════════════════════════════════════════

def step4():
    """Build source catalog: table/column inventory, row counts, fill rates."""
    t0 = time.time()
    log("=" * 70)
    log("STEP 4: Source catalog")
    log("=" * 70)

    cl = bq_client()
    # Parse dataset: "project.dataset"
    parts = SOURCE_DATASET.split(".")
    proj, ds = parts[0], parts[1]

    # 4a: INFORMATION_SCHEMA.COLUMNS
    log("[Step 4a] Querying INFORMATION_SCHEMA.COLUMNS...")
    schema_sql = f"""
    SELECT table_name, column_name, ordinal_position, data_type, is_nullable
    FROM `{proj}.{ds}.INFORMATION_SCHEMA.COLUMNS`
    ORDER BY table_name, ordinal_position
    """
    nb = dry_run(cl, schema_sql, [], "step4_schema", "meta")
    job = run_query(cl, schema_sql, [], "step4_schema", nb)
    schema_rows = []
    for batch in arrow_batches(job):
        schema_rows.extend(batch)
    schema_df = pd.DataFrame(schema_rows)
    tables = sorted(schema_df["table_name"].unique())
    log(f"[Step 4a] Found {len(tables)} tables, {len(schema_df)} columns")

    # 4b: Row count and date range per table
    log("[Step 4b] Querying row counts and date ranges...")
    # Check which tables have load_date and what type it is
    load_date_type = {}
    for _, srow in schema_df.iterrows():
        if srow["column_name"] == "load_date":
            load_date_type[srow["table_name"]] = srow["data_type"]

    table_stats = []
    for t in tables:
        ld_type = load_date_type.get(t)
        if ld_type and "DATE" in ld_type.upper() and "STRING" not in ld_type.upper():
            # load_date is DATE type - cast to string
            min_expr = "CAST(MIN(load_date) AS STRING)"
            max_expr = "CAST(MAX(load_date) AS STRING)"
        elif ld_type:
            # load_date is STRING type
            min_expr = "MIN(SUBSTR(load_date, 1, 10))"
            max_expr = "MAX(SUBSTR(load_date, 1, 10))"
        else:
            # No load_date column
            min_expr = "CAST(NULL AS STRING)"
            max_expr = "CAST(NULL AS STRING)"
        stats_sql = f"""
        SELECT COUNT(*) AS row_count,
               {min_expr} AS min_load_date,
               {max_expr} AS max_load_date
        FROM `{SOURCE_DATASET}.{t}`
        """
        try:
            nb = dry_run(cl, stats_sql, [], f"step4_stats_{t}", "meta")
            job = run_query(cl, stats_sql, [], f"step4_stats_{t}", nb)
            rows = []
            for batch in arrow_batches(job):
                rows.extend(batch)
            if rows:
                row = rows[0]
                table_stats.append({
                    "table_name": t,
                    "row_count": row.get("row_count", 0),
                    "min_load_date": str(row.get("min_load_date", "")),
                    "max_load_date": str(row.get("max_load_date", "")),
                    "scan_gb": round(nb / 1e9, 2),
                })
                log(f"  {t}: {row.get('row_count', 0):,} rows, "
                    f"{row.get('min_load_date', '')} to {row.get('max_load_date', '')}")
        except SystemExit:
            raise
        except Exception as e:
            log(f"  {t}: FAILED ({type(e).__name__}: {e})")
            table_stats.append({"table_name": t, "error": str(e)})

    # 4c: Fill rate and distinct count per column (sample of 10,000 rows)
    log("[Step 4c] Querying fill rates per column (10K sample)...")
    column_stats = []
    for t in tables:
        cols = schema_df[schema_df["table_name"] == t]["column_name"].tolist()
        if not cols:
            continue
        fill_exprs = ", ".join(
            f"COUNTIF({c} IS NOT NULL AND CAST({c} AS STRING) != '') AS fill_{i}"
            for i, c in enumerate(cols)
        )
        distinct_exprs = ", ".join(
            f"COUNT(DISTINCT {c}) AS dist_{i}"
            for i, c in enumerate(cols)
        )
        sample_sql = f"""
        SELECT COUNT(*) AS n, {fill_exprs}, {distinct_exprs}
        FROM (SELECT * FROM `{SOURCE_DATASET}.{t}` LIMIT 10000)
        """
        try:
            nb = dry_run(cl, sample_sql, [], f"step4_fill_{t}", "meta")
            job = run_query(cl, sample_sql, [], f"step4_fill_{t}", nb)
            rows = []
            for batch in arrow_batches(job):
                rows.extend(batch)
            if rows:
                row = rows[0]
                n = row.get("n", 10000) or 10000
                for i, c in enumerate(cols):
                    fill = row.get(f"fill_{i}", 0) or 0
                    dist = row.get(f"dist_{i}", 0) or 0
                    column_stats.append({
                        "table_name": t,
                        "column_name": c,
                        "sample_size": n,
                        "fill_count": fill,
                        "fill_rate": round(fill / max(n, 1), 4),
                        "distinct_count": dist,
                    })
                log(f"  {t}: {len(cols)} columns profiled on {n:,} rows")
        except SystemExit:
            raise
        except Exception as e:
            log(f"  {t}: fill rate FAILED ({type(e).__name__}: {e})")

    # Save as CSV
    docs_dir = ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # source_catalog.csv: one row per column with all metadata
    catalog_rows = []
    stats_map = {s["table_name"]: s for s in table_stats}
    col_map = {}
    for cs in column_stats:
        col_map[(cs["table_name"], cs["column_name"])] = cs

    for _, srow in schema_df.iterrows():
        t, c = srow["table_name"], srow["column_name"]
        ts = stats_map.get(t, {})
        cs = col_map.get((t, c), {})
        catalog_rows.append({
            "table_name": t,
            "column_name": c,
            "ordinal_position": srow["ordinal_position"],
            "data_type": srow["data_type"],
            "is_nullable": srow["is_nullable"],
            "table_row_count": ts.get("row_count", ""),
            "table_min_load_date": ts.get("min_load_date", ""),
            "table_max_load_date": ts.get("max_load_date", ""),
            "sample_size": cs.get("sample_size", ""),
            "fill_count": cs.get("fill_count", ""),
            "fill_rate": cs.get("fill_rate", ""),
            "distinct_count": cs.get("distinct_count", ""),
        })

    catalog_df = pd.DataFrame(catalog_rows)
    csv_path = docs_dir / "source_catalog.csv"
    catalog_df.to_csv(csv_path, index=False)
    log(f"[Step 4] Saved {csv_path.relative_to(ROOT)}: {len(catalog_df)} rows")

    # SOURCE_CATALOG.md
    md_lines = ["# Source Catalog\n"]
    md_lines.append(f"Dataset: `{SOURCE_DATASET}`\n")
    md_lines.append(f"Generated: {now()}\n\n")
    md_lines.append(f"## Tables ({len(tables)})\n\n")
    md_lines.append("| Table | Rows | Min Date | Max Date |\n")
    md_lines.append("|-------|------|----------|----------|\n")
    for ts in sorted(table_stats, key=lambda x: x["table_name"]):
        rc = f"{ts.get('row_count', 'N/A'):,}" if isinstance(ts.get("row_count"), int) else str(ts.get("row_count", "N/A"))
        md_lines.append(f"| {ts['table_name']} | {rc} | {ts.get('min_load_date', '')} | {ts.get('max_load_date', '')} |\n")

    md_lines.append(f"\n## Columns ({len(schema_df)})\n\n")
    md_lines.append("See `source_catalog.csv` for the full column inventory with fill rates and distinct counts.\n\n")

    # Summary per table
    for t in tables:
        t_cols = catalog_df[catalog_df["table_name"] == t]
        md_lines.append(f"### {t}\n\n")
        md_lines.append("| # | Column | Type | Fill Rate | Distinct |\n")
        md_lines.append("|---|--------|------|-----------|----------|\n")
        for _, r in t_cols.iterrows():
            fr = f"{r['fill_rate']:.0%}" if r["fill_rate"] != "" else ""
            dc = f"{r['distinct_count']:,}" if r["distinct_count"] != "" and pd.notna(r["distinct_count"]) else ""
            md_lines.append(f"| {r['ordinal_position']} | {r['column_name']} | {r['data_type']} | {fr} | {dc} |\n")
        md_lines.append("\n")

    md_path = docs_dir / "SOURCE_CATALOG.md"
    md_path.write_text("".join(md_lines))
    log(f"[Step 4] Saved {md_path.relative_to(ROOT)}")

    elapsed = time.time() - t0
    result = {
        "step": "Step 4: Source catalog",
        "tables": len(tables),
        "columns": len(schema_df),
        "table_stats": table_stats,
        "csv_path": str(csv_path.relative_to(ROOT)),
        "md_path": str(md_path.relative_to(ROOT)),
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": now(),
    }
    log(f"[Step 4] Done: {len(tables)} tables, {len(schema_df)} columns, elapsed {elapsed:.0f}s")
    return result


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════

def main():
    ap = argparse.ArgumentParser(description="Prompt D pulls")
    ap.add_argument("step", choices=["step2", "step2b", "step3-readings", "step3-users", "step4", "all"],
                    help="Which step to run")
    a = ap.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    results = load_results()
    results["prompt"] = PROMPT
    results["started"] = now()

    steps = {
        "step2": ("step2", step2),
        "step2b": ("step2b", step2b),
        "step3-readings": ("step3_readings", step3_readings),
        "step3-users": ("step3_users", step3_users),
        "step4": ("step4", step4),
    }

    if a.step == "all":
        order = ["step2", "step2b", "step3-readings", "step3-users", "step4"]
    else:
        order = [a.step]

    for step_name in order:
        key, fn = steps[step_name]
        log(f"\n{'#' * 70}")
        log(f"# Running {step_name}")
        log(f"{'#' * 70}")
        try:
            result = fn()
            results[key] = result
            save_results(results)
        except SystemExit as e:
            log(f"STOPPED at {step_name}: {e}")
            results[key] = {"error": str(e), "timestamp": now()}
            save_results(results)
            raise

    results["finished"] = now()
    results["total_billed_gb"] = round(_billed_total / 1e9, 2)
    results["total_billed_cost_usd"] = round(_billed_total / 1e12 * USD_PER_TB, 4)
    save_results(results)
    log(f"\nPrompt D complete. Total billed: {_billed_total / 1e9:,.2f} GB "
        f"(${_billed_total / 1e12 * USD_PER_TB:.4f}). Free disk: {free_gb():.1f} GB")


if __name__ == "__main__":
    main()
