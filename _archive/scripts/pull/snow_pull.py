#!/usr/bin/env python3
"""Item 1 - ServiceNow pull into data/incoming/ (no BigQuery cost).

Files (windows are on sys_created_on, half-open, as in the October pull; opened_at differs on 0.04% of tickets):
  snow_gap_days/            24-25 Aug and 13 Sep (days the October pull missed or only half got)
  snow_incidents_week_2026-W42 / W43   new weeks (W43 only up to 21 Oct, the last full day)
  snow_refresh_2026-10-22/  fresh copies of W40 and W41 (state, fix section, work notes written after the first pull);
                            W41 also closes the partial 10 Oct and the missing 11 Oct. The first pull is not touched.
Each day is paged on its own (offset checkpointed after every page, partial pages cut back on resume), then the days of
a file are joined, gzipped with the Prompt-3 sha256 check and the plain copy is removed.

  python3 scripts/pull/snow_pull.py            # run / resume
  python3 scripts/pull/snow_pull.py --plan     # print the plan only
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import requests  # noqa: E402
import urllib3  # noqa: E402

from orion_ew.common import config as C  # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
SN = C.cfg("servicenow")
STAGE = K.RUN / "staging_snow"
ORDER = "^ORDERBYsys_created_on^ORDERBYnumber"
LAST_FULL_DAY = date(2026, 10, 21)


def days(a, b):
    """Inclusive list of dates a..b (ISO strings)."""
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


# priority order: the 60-day API window is about to drop 24 Aug, so the gap days come first
FILES = [
    {"key": "gap_2026-08-24_25", "out": "snow_gap_days/snow_incidents_2026-08-24_to_2026-08-25.jsonl.gz",
     "days": days("2026-08-24", "2026-08-25"), "notes": "gap days missing from the October pull (W35)"},
    {"key": "gap_2026-09-13", "out": "snow_gap_days/snow_incidents_2026-09-13.jsonl.gz",
     "days": days("2026-09-13", "2026-09-13"), "notes": "13 Sep was partial in the October pull (end of W37)"},
    {"key": "2026-W42", "out": "snow_incidents_week_2026-W42.jsonl.gz", "days": days("2026-10-12", "2026-10-18"),
     "notes": "new week, complete"},
    {"key": "2026-W43", "out": "snow_incidents_week_2026-W43.jsonl.gz", "days": days("2026-10-19", "2026-10-21"),
     "notes": "PARTIAL WEEK: 19-21 Oct only (22 Oct not complete when pulled)"},
    {"key": "refresh_2026-W41", "out": "snow_refresh_2026-10-22/snow_incidents_week_2026-W41.jsonl.gz",
     "days": days("2026-10-05", "2026-10-11"),
     "notes": "fresh copy of W41; includes the full 10 Oct (was partial) and 11 Oct (was missing)"},
    {"key": "refresh_2026-W40", "out": "snow_refresh_2026-10-22/snow_incidents_week_2026-W40.jsonl.gz",
     "days": days("2026-09-28", "2026-10-04"), "notes": "fresh copy of W40"},
]


def day_filter(d):
    return f"sys_created_on>={d} 00:00:00^sys_created_on<{d + timedelta(days=1)} 00:00:00{ORDER}"


def request(params):
    """One page with retries and back-off (a dropped VPN / DNS connection waits, it does not lose anything)."""
    last = ""
    for attempt in range(12):
        try:
            r = requests.get(SN["LIST_URL"], params=params, headers=C.snow_headers(), timeout=SN["TIMEOUT_SECONDS"],
                             verify=SN["VERIFY_TLS"])
            if r.status_code == 200:
                return r.json().get("result", {})
            last = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            last = type(e).__name__
        time.sleep(min(90, 3 * 2 ** attempt))
    raise RuntimeError(f"gave up after 12 tries ({last})")


def fetch_day(d):
    """Page one day into staging/<day>.jsonl; returns the day's summary. Resumable."""
    STAGE.mkdir(parents=True, exist_ok=True)
    plain, sp = STAGE / f"{d}.jsonl", STAGE / f"{d}.state.json"
    st = json.loads(sp.read_text()) if sp.exists() else {"offset": 0, "bytes": 0, "total": None, "done": False}
    if st["done"]:
        return st
    mode = "r+b" if plain.exists() else "wb"
    with open(plain, mode) as out:
        out.truncate(st["bytes"])          # cut back a page written but not checkpointed
        out.seek(st["bytes"])
        while True:
            res = request({"filter": day_filter(d), "date_filter": SN["DATE_FILTER"], "offset": str(st["offset"]),
                           "limit": str(SN["PAGE_SIZE"])})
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
    K.log(f"  snow {d}: {st['offset']:,} of {st['total']:,} rows")
    return st


def safe_fetch(d):
    try:
        K.check_disk()
        return d, fetch_day(d), None
    except BaseException as e:      # noqa: BLE001  one failing day must not stop the others
        return d, None, f"{type(e).__name__}: {e}"


def assemble(f):
    """Join the days of one file, gzip with the sha256 check, record it. Staging copies go only after the check."""
    final = K.INCOMING / f["out"]
    if final.exists():
        return
    joined = STAGE / (f["key"] + ".jsonl")
    n_by_day, totals = {}, {}
    seen, dup, outside = set(), 0, 0
    hosts, first, last = set(), None, None
    with open(joined, "wb") as out:
        for d in f["days"]:
            st = json.loads((STAGE / f"{d}.state.json").read_text())
            totals[str(d)] = st["total"]
            n = 0
            with open(STAGE / f"{d}.jsonl", "rb") as src:
                for line in src:
                    r = json.loads(line)
                    num = r.get("number")
                    if num in seen:
                        dup += 1
                        continue
                    seen.add(num)
                    if str(r.get("sys_created_on", ""))[:10] != str(d):
                        outside += 1
                    h = str(r.get("cmdb_ci") or "").strip().lower().split(".")[0]
                    if h:
                        hosts.add(h)
                    od = str(r.get("opened_at") or "")[:10]
                    if od:
                        first = od if first is None or od < first else first
                        last = od if last is None or od > last else last
                    out.write(line)
                    n += 1
            n_by_day[str(d)] = n
    h_plain, h_gz = K.compress_plain(joined, final)
    rows = sum(n_by_day.values())
    short = {k: (n_by_day[k], totals[k]) for k in n_by_day if n_by_day[k] != totals[k]}
    note = f["notes"] + f"; per-day rows {json.dumps(n_by_day)}; API totals equal rows: {not short}"
    if short:
        note += f"; MISMATCH (rows, api total) {json.dumps(short)}"
    if dup or outside:
        note += f"; duplicate numbers dropped {dup}; rows outside their day {outside}"
    K.manifest_add({"source": "snow", "table": "incidents", "pull": Path(f["out"]).parent.name or "incoming",
                    "group": "tickets", "week": f["key"], "file": f["out"], "rows": rows, "pcs": len(hosts),
                    "first_day": first, "last_day": last, "size_bytes": final.stat().st_size, "sha256_gz": h_gz,
                    "sha256_plain_before_gzip": h_plain, "verified": "gunzip sha256 == plain sha256",
                    "bytes_scanned": 0, "cost_usd": 0, "pulled_at": K.now(), "notes": note})
    K.update_state(f"snow/{f['key']}", {"done": True, "rows": rows, "days": n_by_day, "api_totals": totals})
    for d in f["days"]:
        (STAGE / f"{d}.jsonl").unlink(missing_ok=True)
        (STAGE / f"{d}.state.json").unlink(missing_ok=True)
    K.log(f"[snow] {f['key']}: {rows:,} rows, {len(hosts):,} PCs named, opened {first}..{last}, "
          f"{final.stat().st_size / 1e6:.1f} MB gz, sha256 checked")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    for f in FILES:
        print(f"{f['key']:<20} {f['days'][0]}..{f['days'][-1]} ({len(f['days'])} d) -> data/incoming/{f['out']}")
    if a.plan:
        return
    K.check_disk()
    todo = [f for f in FILES if not (K.INCOMING / f["out"]).exists()]
    tasks = [d for f in todo for d in f["days"]]
    K.log(f"[snow] {len(todo)} files, {len(tasks)} days, free {K.free_gb():.1f} GB")
    failed = {}
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for d, st, err in ex.map(safe_fetch, tasks):
            if err:
                failed[str(d)] = err
                K.log(f"  snow {d}: FAILED, will resume on re-run ({err})")
    for f in todo:
        if any(str(d) in failed for d in f["days"]):
            K.log(f"[snow] {f['key']}: not assembled (days failed); re-run resumes")
            continue
        assemble(f)
    if failed:
        raise SystemExit(f"{len(failed)} days failed: {sorted(failed)}")
    K.log("[snow] all files done")


if __name__ == "__main__":
    main()
