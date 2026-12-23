#!/usr/bin/env python3
"""Prompt 11d2 Step 2: Make tickets complete and up to date via ServiceNow API.

Sub-tasks
---------
  2a  Count check for every day Jun 1 - Oct 21 2026 (143 days).
      Compare ServiceNow API totalRowCount with held tickets; re-pull short days.
  2b  Re-pull W41-W43 fresh (Oct 5 - 21).
  2c  Pull Oct 22 - Oct 24.

Usage
-----
  .venv/bin/python3 scripts/pull/step2_tickets.py
"""

import gzip
import hashlib
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup - MUST happen before importing common / snow_pull
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "pull"))
sys.path.insert(0, str(ROOT / "src"))

import common as K  # noqa: E402

# Override RUN to 2026-10-24_pull
K.RUN = ROOT / "runs" / "2026-10-24_pull"
K.STATE = K.RUN / "state.json"
K.LOG = K.RUN / "pull.log"

from orion_ew.common import config as C  # noqa: E402

import requests  # noqa: E402
import urllib3    # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SN = C.cfg("servicenow")
WORKERS = 7
DATE_FILTER_365 = "Last 365 days"
STAGE = K.RUN / "staging_snow_step2"
INCOMING = ROOT / "data" / "incoming"
RAW = ROOT / "data" / "raw" / "snow" / "incidents"

# Date ranges
CHECK_START = date(2026, 6, 1)
CHECK_END = date(2026, 10, 21)
REFRESH_W41 = [date(2026, 10, 5) + timedelta(days=i) for i in range(7)]
REFRESH_W42 = [date(2026, 10, 12) + timedelta(days=i) for i in range(7)]
REFRESH_W43 = [date(2026, 10, 19) + timedelta(days=i) for i in range(3)]
EXT_DAYS = [date(2026, 10, 22), date(2026, 10, 23), date(2026, 10, 24)]

ORDER = "^ORDERBYsys_created_on^ORDERBYnumber"


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
def ts():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = f"[{ts()}] {msg}"
    print(line, flush=True)
    K.RUN.mkdir(parents=True, exist_ok=True)
    with open(K.LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def api_request(params, retries=12):
    """Single API request with retries (mirrors snow_pull.request)."""
    last = ""
    for attempt in range(retries):
        try:
            r = requests.get(
                SN["LIST_URL"],
                params=params,
                headers=C.snow_headers(),
                timeout=SN["TIMEOUT_SECONDS"],
                verify=SN["VERIFY_TLS"],
            )
            if r.status_code == 200:
                return r.json().get("result", {})
            last = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            last = type(e).__name__
        time.sleep(min(90, 3 * 2 ** attempt))
    raise RuntimeError(f"gave up after {retries} tries ({last})")


def count_filter(d):
    """Filter string for a single day (no ORDER clause - just for counting)."""
    nxt = d + timedelta(days=1)
    return f"sys_created_on>={d} 00:00:00^sys_created_on<{nxt} 00:00:00"


def fetch_filter(d):
    """Filter string for fetching (with ORDER clause)."""
    return count_filter(d) + ORDER


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def sha256_gunzip(p):
    h = hashlib.sha256()
    with gzip.open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 2a helpers: count held tickets + API count check
# ---------------------------------------------------------------------------
def count_held_by_day():
    """Read every raw snow file, parse sys_created_on, return {date_str: count} with dedup by ticket number."""
    by_day = defaultdict(set)  # date_str -> set of ticket numbers
    raw_dir = RAW
    if not raw_dir.exists():
        log(f"WARNING: {raw_dir} does not exist")
        return {}

    files = sorted(raw_dir.rglob("*.jsonl.gz"))
    log(f"[2a] Reading {len(files)} raw files for held ticket counts...")

    for fp in files:
        try:
            with gzip.open(fp, "rt", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    r = json.loads(line)
                    day_str = str(r.get("sys_created_on", ""))[:10]
                    num = r.get("number", "")
                    if day_str and num:
                        by_day[day_str].add(num)
        except Exception as e:
            log(f"  WARNING reading {fp}: {e}")

    result = {k: len(v) for k, v in by_day.items()}
    log(f"[2a] Counted held tickets for {len(result)} distinct days")
    return result


def api_count_one_day(d):
    """Get API totalRowCount for one day. Returns (date, count, error_or_None)."""
    try:
        res = api_request({
            "filter": count_filter(d),
            "limit": "1",
            "offset": "0",
        })
        total = int(res.get("next", [{}])[0].get("totalRowCount", 0))
        return d, total, None
    except Exception as e:
        return d, None, f"{type(e).__name__}: {e}"


def api_count_all_days(start, end):
    """Count check via API for every day in [start, end]. Uses WORKERS threads."""
    days_list = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    log(f"[2a] Querying API totalRowCount for {len(days_list)} days with {WORKERS} workers...")

    results = {}
    errors = {}
    done = 0

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(api_count_one_day, d): d for d in days_list}
        for fut in as_completed(futures):
            d, total, err = fut.result()
            done += 1
            if err:
                errors[str(d)] = err
                log(f"  [2a] {d} FAILED: {err} ({done}/{len(days_list)})")
            else:
                results[str(d)] = total
                if done % 20 == 0 or done == len(days_list):
                    log(f"  [2a] progress: {done}/{len(days_list)} days counted")

    return results, errors


# ---------------------------------------------------------------------------
# 2a / 2b / 2c helper: fetch + assemble one day (full pull)
# ---------------------------------------------------------------------------
def fetch_day_full(d, stage_dir, date_filter=DATE_FILTER_365):
    """Page through all records for one day into stage_dir/<day>.jsonl. Resumable. Returns summary dict."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    plain = stage_dir / f"{d}.jsonl"
    sp = stage_dir / f"{d}.state.json"
    st = json.loads(sp.read_text()) if sp.exists() else {"offset": 0, "bytes": 0, "total": None, "done": False}
    if st["done"]:
        return st

    mode = "r+b" if plain.exists() else "wb"
    with open(plain, mode) as out:
        out.truncate(st["bytes"])
        out.seek(st["bytes"])
        while True:
            params = {
                "filter": fetch_filter(d),
                "date_filter": date_filter,
                "offset": str(st["offset"]),
                "limit": str(SN["PAGE_SIZE"]),
            }
            res = api_request(params)
            inc = res.get("incidents", [])
            if st["total"] is None:
                st["total"] = int(res.get("next", [{}])[0].get("totalRowCount", 0))
            for i in inc:
                out.write((json.dumps(i, default=str) + "\n").encode("utf-8"))
            out.flush()
            st["offset"] += len(inc)
            st["bytes"] = out.tell()
            st["done"] = not inc or st["offset"] >= st["total"]
            sp.write_text(json.dumps(st))
            if st["done"]:
                break
    log(f"  fetch {d}: {st['offset']:,} of {st['total']:,} rows")
    return st


def safe_fetch_day(d, stage_dir, date_filter=DATE_FILTER_365):
    """Fetch one day with error handling."""
    try:
        K.check_disk()
        return d, fetch_day_full(d, stage_dir, date_filter), None
    except BaseException as e:
        return d, None, f"{type(e).__name__}: {e}"


def assemble_days(days_list, stage_dir, out_path, label):
    """Join fetched days into a single gzipped JSONL file. Returns summary."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        log(f"[{label}] {out_path} already exists, skipping assemble")
        # Read existing to get counts
        n = 0
        with gzip.open(out_path, "rt") as f:
            for _ in f:
                n += 1
        return {"rows": n, "file": str(out_path), "skipped": True}

    joined = stage_dir / f"{label}.jsonl"
    n_by_day = {}
    seen = set()
    dup = 0

    with open(joined, "wb") as out:
        for d in days_list:
            sp = stage_dir / f"{d}.state.json"
            if not sp.exists():
                log(f"  WARNING: no state file for {d}, skipping")
                n_by_day[str(d)] = 0
                continue
            st = json.loads(sp.read_text())
            n = 0
            day_file = stage_dir / f"{d}.jsonl"
            if day_file.exists():
                with open(day_file, "rb") as src:
                    for line in src:
                        r = json.loads(line)
                        num = r.get("number")
                        if num in seen:
                            dup += 1
                            continue
                        seen.add(num)
                        out.write(line)
                        n += 1
            n_by_day[str(d)] = n

    # Compress with sha256 verification
    h_plain = sha256_file(joined)
    part = out_path.with_name(out_path.name + ".partial")
    with open(joined, "rb") as src, gzip.open(part, "wb", compresslevel=6) as dst:
        for b in iter(lambda: src.read(1 << 22), b""):
            dst.write(b)
    if sha256_gunzip(part) != h_plain:
        part.unlink()
        raise RuntimeError(f"CHECKSUM MISMATCH for {joined}")
    os.replace(part, out_path)
    h_gz = sha256_file(out_path)
    joined.unlink()

    # Clean up staging
    for d in days_list:
        (stage_dir / f"{d}.jsonl").unlink(missing_ok=True)
        (stage_dir / f"{d}.state.json").unlink(missing_ok=True)

    total = sum(n_by_day.values())
    log(f"[{label}] assembled {total:,} rows ({len(days_list)} days, {dup} dups dropped) -> {out_path.name} "
        f"({out_path.stat().st_size / 1e6:.1f} MB)")

    return {
        "rows": total,
        "rows_by_day": n_by_day,
        "duplicates_dropped": dup,
        "file": str(out_path),
        "size_bytes": out_path.stat().st_size,
        "sha256_gz": h_gz,
        "sha256_plain": h_plain,
    }


def fetch_and_assemble(days_list, stage_dir, out_path, label):
    """Fetch all days then assemble into one file."""
    failed = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(safe_fetch_day, d, stage_dir): d for d in days_list}
        for fut in as_completed(futures):
            d, st, err = fut.result()
            if err:
                failed[str(d)] = err
                log(f"  [{label}] {d}: FAILED ({err})")

    if failed:
        log(f"[{label}] {len(failed)} days failed: {sorted(failed)}")
        return {"error": f"{len(failed)} days failed", "failed_days": failed}

    return assemble_days(days_list, stage_dir, out_path, label)


# ===========================================================================
# Sub-task 2a: Count check
# ===========================================================================
def run_step2a():
    log("=" * 70)
    log("[2a] Prompt 11d2 Step 2a: Count check Jun 1 - Oct 21 (143 days)")
    log("=" * 70)
    t0 = time.time()

    # 1. Count held tickets per day from raw files
    held = count_held_by_day()

    # 2. API count for each day
    api_counts, api_errors = api_count_all_days(CHECK_START, CHECK_END)

    # 3. Compare
    days_list = [CHECK_START + timedelta(days=i) for i in range((CHECK_END - CHECK_START).days + 1)]
    comparison = {}
    short_days = []

    for d in days_list:
        ds = str(d)
        api_total = api_counts.get(ds)
        held_count = held.get(ds, 0)
        is_short = False
        if api_total is not None and held_count < api_total:
            is_short = True
            short_days.append(ds)

        comparison[ds] = {
            "api_total": api_total,
            "held": held_count,
            "short": is_short,
            "missing": (api_total - held_count) if api_total is not None else None,
            "api_error": api_errors.get(ds),
        }

    total_missing = sum(
        c["missing"] for c in comparison.values() if c["missing"] is not None and c["missing"] > 0
    )

    log(f"[2a] {len(short_days)} short days out of {len(days_list)}; total missing tickets: {total_missing:,}")
    for ds in short_days:
        c = comparison[ds]
        log(f"  SHORT: {ds} held={c['held']} api={c['api_total']} missing={c['missing']}")

    # 4. Save completeness report
    completeness = {
        "prompt": "Prompt 11d2",
        "step": "2a",
        "description": "Count check Jun 1 - Oct 21 2026",
        "check_range": f"{CHECK_START} to {CHECK_END}",
        "total_days_checked": len(days_list),
        "api_error_days": len(api_errors),
        "short_days_count": len(short_days),
        "total_missing_tickets": total_missing,
        "short_days": short_days,
        "per_day": comparison,
        "timestamp": ts(),
    }
    comp_path = K.RUN / "ticket_completeness.json"
    comp_path.write_text(json.dumps(completeness, indent=2, default=str))
    log(f"[2a] Saved completeness report to {comp_path}")

    # 5. Re-pull short days
    repull_results = {}
    if short_days:
        log(f"[2a] Re-pulling {len(short_days)} short days...")
        repull_stage = K.RUN / "staging_completeness"
        repull_out_dir = INCOMING / "snow_completeness"
        repull_out_dir.mkdir(parents=True, exist_ok=True)

        short_dates = [date.fromisoformat(ds) for ds in short_days]
        failed = {}
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futures = {ex.submit(safe_fetch_day, d, repull_stage): d for d in short_dates}
            for fut in as_completed(futures):
                d, st, err = fut.result()
                if err:
                    failed[str(d)] = err
                    log(f"  [2a re-pull] {d}: FAILED ({err})")
                else:
                    log(f"  [2a re-pull] {d}: {st['offset']:,} rows fetched")

        # Assemble each short day as its own file
        for ds in short_days:
            d = date.fromisoformat(ds)
            if str(d) in failed:
                repull_results[ds] = {"error": failed[str(d)]}
                continue
            out_file = repull_out_dir / f"snow_completeness_{ds}.jsonl.gz"
            res = assemble_days([d], repull_stage, out_file, f"2a-repull-{ds}")
            repull_results[ds] = res
    else:
        log("[2a] No short days found - no re-pulls needed")

    elapsed = time.time() - t0
    log(f"[2a] Completed in {elapsed:.1f}s")

    return {
        "total_days_checked": len(days_list),
        "short_days_count": len(short_days),
        "total_missing_tickets": total_missing,
        "short_days": short_days,
        "api_errors": api_errors,
        "repull_results": repull_results,
        "elapsed_seconds": round(elapsed, 1),
    }


# ===========================================================================
# Sub-task 2b: Re-pull W41-W43 fresh
# ===========================================================================
def run_step2b():
    log("=" * 70)
    log("[2b] Prompt 11d2 Step 2b: Re-pull W41-W43 fresh")
    log("=" * 70)
    t0 = time.time()

    refresh_dir = INCOMING / "snow_refresh_2026-10-24"
    refresh_dir.mkdir(parents=True, exist_ok=True)
    stage_2b = K.RUN / "staging_refresh"
    results = {}

    # W41: Oct 5-11
    log("[2b] Pulling W41 (Oct 5-11)...")
    out_w41 = refresh_dir / "snow_incidents_week_2026-W41.jsonl.gz"
    results["W41"] = fetch_and_assemble(REFRESH_W41, stage_2b, out_w41, "2b-W41")

    # W42: Oct 12-18
    log("[2b] Pulling W42 (Oct 12-18)...")
    out_w42 = refresh_dir / "snow_incidents_week_2026-W42.jsonl.gz"
    results["W42"] = fetch_and_assemble(REFRESH_W42, stage_2b, out_w42, "2b-W42")

    # W43: Oct 19-21 (partial)
    log("[2b] Pulling W43 partial (Oct 19-21)...")
    out_w43 = refresh_dir / "snow_incidents_week_2026-W43.jsonl.gz"
    results["W43"] = fetch_and_assemble(REFRESH_W43, stage_2b, out_w43, "2b-W43")

    elapsed = time.time() - t0
    log(f"[2b] Completed in {elapsed:.1f}s")

    tickets_per_week = {}
    for wk, r in results.items():
        tickets_per_week[wk] = r.get("rows", 0)
    log(f"[2b] Tickets per week: {json.dumps(tickets_per_week)}")

    results["elapsed_seconds"] = round(elapsed, 1)
    results["tickets_per_week"] = tickets_per_week
    return results


# ===========================================================================
# Sub-task 2c: Pull Oct 22-24
# ===========================================================================
def run_step2c():
    log("=" * 70)
    log("[2c] Prompt 11d2 Step 2c: Pull Oct 22-24")
    log("=" * 70)
    t0 = time.time()

    stage_2c = K.RUN / "staging_ext"
    out_path = INCOMING / "snow_incidents_week_2026-W43_ext.jsonl.gz"

    log(f"[2c] Pulling Oct 22-24 (3 days, today Oct 24 may be incomplete)...")
    result = fetch_and_assemble(EXT_DAYS, stage_2c, out_path, "2c-W43ext")

    elapsed = time.time() - t0
    log(f"[2c] Completed in {elapsed:.1f}s")

    result["elapsed_seconds"] = round(elapsed, 1)
    result["note"] = "Oct 24 2026 is today; may be incomplete"
    return result


# ===========================================================================
# Main orchestrator
# ===========================================================================
def main():
    log("=" * 70)
    log("Prompt 11d2 Step 2: Make tickets complete and up to date")
    log("=" * 70)
    t_total = time.time()

    K.check_disk()
    log(f"Free disk: {K.free_gb():.1f} GB")

    # Run sub-tasks in order
    result_2a = run_step2a()
    result_2b = run_step2b()
    result_2c = run_step2c()

    total_elapsed = time.time() - t_total

    # Comprehensive results
    step2_results = {
        "prompt": "Prompt 11d2",
        "step": "Step 2: Make tickets complete and up to date",
        "timestamp": ts(),
        "step2a": result_2a,
        "step2b": result_2b,
        "step2c": result_2c,
        "total_elapsed_seconds": round(total_elapsed, 1),
    }

    out = K.RUN / "step2_tickets.json"
    out.write_text(json.dumps(step2_results, indent=2, default=str))
    log(f"Saved comprehensive results to {out}")

    # Summary
    log("=" * 70)
    log("Prompt 11d2 Step 2 SUMMARY")
    log("=" * 70)
    log(f"  2a: {result_2a['total_days_checked']} days checked, "
        f"{result_2a['short_days_count']} short, "
        f"{result_2a['total_missing_tickets']} total missing, "
        f"{len(result_2a.get('repull_results', {}))} days re-pulled "
        f"({result_2a['elapsed_seconds']:.0f}s)")

    w_rows = result_2b.get("tickets_per_week", {})
    log(f"  2b: W41={w_rows.get('W41', '?')}, W42={w_rows.get('W42', '?')}, W43={w_rows.get('W43', '?')} "
        f"({result_2b.get('elapsed_seconds', 0):.0f}s)")

    log(f"  2c: {result_2c.get('rows', '?')} tickets for Oct 22-24 "
        f"({result_2c.get('elapsed_seconds', 0):.0f}s)")

    log(f"  Total elapsed: {total_elapsed:.0f}s")
    log("Prompt 11d2 Step 2 DONE")


if __name__ == "__main__":
    main()
