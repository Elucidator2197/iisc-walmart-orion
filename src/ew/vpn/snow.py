"""Job A: ServiceNow tickets opened from a start day up to the moment of the pull, one file per day.

The request, the paging, the filter on sys_created_on, the retries with back-off and the staging with a checkpoint after every page are those of _archive/scripts/pull/snow_pull.py
(22 Oct pull: `request`, `fetch_day`, `assemble`); the date_filter 'Last 365 days' is that of the D3 pull (24 Oct). Changes, all of them parameters or additions: the start day and the output
tag are arguments (so the top-up of about 8 Nov is the same job with another start day); the last day is pulled up to the moment the job starts and marked partial (the earlier pulls
left the pull day out); a day file marked partial is pulled again by a later run; the manifest has one row per day with the min and max opened_at, the max sys_updated_on, the pull times
and the hash; a day that fails does not stop the others. Output: data/raw/snow/<tag>/<day>.jsonl.gz, MANIFEST_tickets.csv, _state_tickets.json. Merging with the current store is
ew.vpn.rebuild_tickets (the newest sys_updated_on of a ticket number wins).
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from ew.vpn import core as K

MANIFEST_FIELDS = ["day", "file", "rows", "api_total", "min_opened_at", "max_opened_at", "max_sys_updated_on", "partial", "cutoff", "first_pulled_at", "last_pulled_at", "size_bytes",
                   "sha256_gz", "sha256_plain_before_gzip", "verified", "tag", "notes"]


def day_filter(d: date, cutoff: Optional[str], order: str) -> str:
    """sys_created_on of the day, half-open (as every earlier pull); the partial last day ends at the moment the job started."""
    end = cutoff or f"{d + timedelta(days=1)} 00:00:00"
    return f"sys_created_on>={d} 00:00:00^sys_created_on<{end}{order}"


def make_request(sn: Dict[str, Any], retries: int, headers_fn: Callable[[], Dict[str, str]] = K.snow_headers, sleep: Callable[[float], None] = time.sleep) -> Callable[[Dict[str, str]], Dict[str, Any]]:
    """One page with retries and back-off (a dropped VPN or DNS connection waits, it does not lose anything). Imports requests only when called."""
    def request(params: Dict[str, str]) -> Dict[str, Any]:
        import requests
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        last = ""
        for attempt in range(retries):
            try:
                r = requests.get(sn["LIST_URL"], params=params, headers=headers_fn(), timeout=sn["TIMEOUT_SECONDS"], verify=sn["VERIFY_TLS"])
                if r.status_code == 200:
                    return r.json().get("result", {})
                last = f"HTTP {r.status_code}"
            except (requests.RequestException, ValueError) as e:
                last = type(e).__name__
            sleep(min(90, 3 * 2 ** attempt))
        raise RuntimeError(f"gave up after {retries} tries ({last})")
    return request


def fetch_day(job: K.Job, d: date, cutoff: Optional[str], request: Callable[[Dict[str, str]], Dict[str, Any]], page_size: int, date_filter: str, order: str,
              stop_after_pages: Optional[int] = None) -> Dict[str, Any]:
    """Page one day into _staging/<day>.jsonl with an offset checkpoint after every page (a page written but not checkpointed is cut back); resumable."""
    stage = job.out / "_staging"
    stage.mkdir(parents=True, exist_ok=True)
    plain, sp = stage / f"{d}.jsonl", stage / f"{d}.state.json"
    st = json.loads(sp.read_text()) if sp.exists() else {"offset": 0, "bytes": 0, "total": None, "done": False, "first_pulled_at": K.now()}
    if st["done"]:
        return st
    mode = "r+b" if plain.exists() else "wb"
    pages = 0
    with open(plain, mode) as out:
        out.truncate(st["bytes"])
        out.seek(st["bytes"])
        while True:
            res = request({"filter": day_filter(d, cutoff, order), "date_filter": date_filter, "offset": str(st["offset"]), "limit": str(page_size)})
            inc = res.get("incidents", [])
            if st["total"] is None:
                st["total"] = int(res.get("next", [{}])[0].get("totalRowCount", 0))
            for i in inc:
                out.write((json.dumps(i, default=str) + "\n").encode("utf-8"))
            out.flush()
            st["offset"] += len(inc)
            st["bytes"] = out.tell()
            st["done"] = not inc or st["offset"] >= st["total"]
            st["last_pulled_at"] = K.now()
            sp.write_text(json.dumps(st))
            pages += 1
            if st["done"]:
                break
            if stop_after_pages is not None and pages >= stop_after_pages:
                raise KeyboardInterrupt("stopped for a test")
    job.log(f"{d}: {st['offset']:,} of {st['total']:,} rows")
    return st


def assemble_day(job: K.Job, d: date, tag: str, partial: bool, cutoff: Optional[str]) -> Dict[str, Any]:
    """Day staging -> data/raw/snow/<tag>/<day>.jsonl.gz (sha256 checked), one manifest row. A ticket number is written once (the last copy of the staging)."""
    stage = job.out / "_staging"
    st = json.loads((stage / f"{d}.state.json").read_text())
    final = job.out / f"{d}.jsonl.gz"
    rows: Dict[str, str] = {}
    min_o, max_o, max_u, dup = None, None, None, 0
    with open(stage / f"{d}.jsonl", "rb") as src:
        for line in src:
            r = json.loads(line)
            num = str(r.get("number"))
            if num in rows:
                dup += 1
            rows[num] = line.decode("utf-8")
            o, u = str(r.get("opened_at") or ""), str(r.get("sys_updated_on") or "")
            if o:
                min_o = o if min_o is None or o < min_o else min_o
                max_o = o if max_o is None or o > max_o else max_o
            if u:
                max_u = u if max_u is None or u > max_u else max_u
    w = K.GzWriter(final)
    try:
        for line in rows.values():
            w.write(line)
    except BaseException:
        w.abort()
        raise
    res = w.close()
    note = f"API total {st['total']}"
    if res["rows"] != st["total"]:
        note += f"; MISMATCH rows {res['rows']} vs API total {st['total']}"
    if dup:
        note += f"; duplicate numbers dropped {dup}"
    if partial:
        note += "; PARTIAL DAY: pulled up to the cutoff, pull again later"
    job.manifest_add({"day": str(d), "file": f"{tag}/{d}.jsonl.gz", "rows": res["rows"], "api_total": st["total"], "min_opened_at": min_o or "", "max_opened_at": max_o or "",
                      "max_sys_updated_on": max_u or "", "partial": partial, "cutoff": cutoff or "", "first_pulled_at": st.get("first_pulled_at", ""), "last_pulled_at": st.get("last_pulled_at", ""),
                      "size_bytes": res["size_bytes"], "sha256_gz": res["sha256_gz"], "sha256_plain_before_gzip": res["sha256_plain_before_gzip"], "verified": res["verified"], "tag": tag,
                      "notes": note})
    job.update_state(f"days/{d}", {"complete": not partial, "partial": partial, "rows": res["rows"], "cutoff": cutoff})
    (stage / f"{d}.jsonl").unlink(missing_ok=True)
    (stage / f"{d}.state.json").unlink(missing_ok=True)
    return {"rows": res["rows"], "partial": partial}


def plan_days(start: str, started: datetime) -> List[Tuple[date, bool, Optional[str]]]:
    """[(day, partial, cutoff)]: every day from the start day to the day of the pull; the day of the pull is partial and ends at the moment the job started."""
    today = started.date()
    out = []
    for d in K.days_between(start, str(today)):
        out.append((d, d == today, started.strftime("%Y-%m-%d %H:%M:%S") if d == today else None))
    return out


def todo_days(job: K.Job, start: str, started: datetime) -> List[Tuple[date, bool, Optional[str]]]:
    """Days still to pull: no finished file, or a finished file of a partial day that is now past (it is moved to _superseded/, never deleted)."""
    todo = []
    for d, partial, cutoff in plan_days(start, started):
        final = job.out / f"{d}.jsonl.gz"
        st = job.load_state().get("days", {}).get(str(d), {})
        if final.exists() and st.get("complete"):
            continue
        if final.exists():                      # a partial day of an earlier run: keep it, pull the day again
            sup = job.out / "_superseded"
            sup.mkdir(parents=True, exist_ok=True)
            final.rename(sup / f"{d}_{started.strftime('%Y%m%d_%H%M%S')}.jsonl.gz")
        todo.append((d, partial, cutoff))
    return todo


def run(start: Optional[str] = None, tag: Optional[str] = None, workers: Optional[int] = None, topup: bool = False, request: Optional[Callable] = None,
        started: Optional[datetime] = None, out_root: Optional[Path] = None) -> Dict[str, Any]:
    """Pull and assemble every missing day. Returns {'days', 'done', 'failed', 'rows', 'out'}; failed days are listed and the next run resumes them."""
    cfg = K.settings()
    t = cfg["tickets"]
    start = start or (t["topup_start"] if topup else t["start"])
    tag = tag or (t["topup_tag"] if topup else t["tag"])
    started = started or datetime.now()
    job = K.Job("tickets", Path(out_root or K.ROOT / t["out_root"]) / tag, MANIFEST_FIELDS)
    sn = K.servicenow_cfg() if request is None else {"PAGE_SIZE": 250}
    request = request or make_request(sn, int(t["retries"]))
    page = int(sn["PAGE_SIZE"])
    job.check_disk()
    todo = todo_days(job, start, started)
    job.log(f"start {start}, tag {tag}: {len(todo)} days to pull (to {started.date()}, the last one partial), free {K.free_gb():.1f} GB")

    def one(item):
        d, partial, cutoff = item
        try:
            job.check_disk()
            fetch_day(job, d, cutoff, request, page, t["date_filter"], t["order"])
            assemble_day(job, d, tag, partial, cutoff)
            return d, None
        except BaseException as e:      # noqa: BLE001  one failing day must not stop the others
            return d, f"{type(e).__name__}: {e}"
    failed: Dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=int(workers or t["workers"])) as ex:
        for d, err in ex.map(one, todo):
            if err:
                failed[str(d)] = err
                job.log(f"{d}: FAILED, resumes on the next run ({err})")
    state = job.load_state().get("days", {})
    rows = sum(int(v.get("rows", 0)) for v in state.values())
    summary = {"days": len(plan_days(start, started)), "done": len([1 for v in state.values() if v.get("complete") or v.get("partial")]), "failed": failed, "rows": rows, "out": str(job.out)}
    job.log(f"finished: {summary['done']} of {summary['days']} days on disk, {rows:,} rows, {len(failed)} days failed")
    K.set_status("tickets", {"state": "failed" if failed else "done", **{k: summary[k] for k in ("days", "done", "rows")}, "failed_days": sorted(failed)})
    return summary


def make_get(retries: int = 3, headers_fn: Callable[[], Dict[str, str]] = K.snow_headers, sleep: Callable[[float], None] = time.sleep, verify: Optional[bool] = None,
             timeout: Optional[int] = None) -> Callable[[str, Dict[str, str]], Tuple[int, Dict[str, str], Any]]:
    """A GET with the headers and TLS settings of job A that RETURNS the answer instead of raising on a non-200: (status, lower-cased headers, JSON body or None). Only network errors are
    retried (with the same back-off as job A); a 401, 403, 404 or 400 is an answer. Used by check B5. Imports requests only when called."""
    def get(url: str, params: Dict[str, str]) -> Tuple[int, Dict[str, str], Any]:
        import requests
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        sn = K.servicenow_cfg()
        last = ""
        for attempt in range(retries):
            try:
                r = requests.get(url, params=params, headers=headers_fn(), timeout=timeout or sn["TIMEOUT_SECONDS"], verify=sn["VERIFY_TLS"] if verify is None else verify)
                try:
                    body = r.json()
                except ValueError:
                    body = None
                return r.status_code, {k.lower(): v for k, v in r.headers.items()}, body
            except requests.RequestException as e:
                last = type(e).__name__
                sleep(min(90, 3 * 2 ** attempt))
        return 0, {}, {"network_error": last}
    return get
