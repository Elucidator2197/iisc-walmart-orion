#!/usr/bin/env python3
"""Pull ServiceNow incidents for ISO weeks in parallel (one worker per week, date-range filter on sys_created_on).

Each worker appends to data/incoming/snow_incidents_week_<week>.jsonl (then file it into the store with
scripts/move_raw_to_store.py --incoming) and checkpoints its offset in
snow_pull_state_<week>.json after every page, so a re-run resumes. Ingest deduplicates by ticket number (last wins).
Usage: python3 scripts/pull_snow_weeks.py 2026-W38 2026-W39 2026-W40 2026-W41
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests
import urllib3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402

SN = C.cfg("servicenow")                  # API settings: configs/servicenow.yaml
SNOW_LIST_URL, PAGE_SIZE = SN["LIST_URL"], SN["PAGE_SIZE"]
SNOW_HEADERS = C.snow_headers()           # credentials: $ORION_SNOW_HEADERS or .secrets/snow_headers.json

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from orion_ew.data import store as ST  # noqa: E402
OUT = ST.incoming()   # new weeks land here; scripts/move_raw_to_store.py --incoming files them into data/raw/


def pull_week(week):
    y, w = week.split("-W")
    start = date.fromisocalendar(int(y), int(w), 1)
    end = start + timedelta(days=7)
    flt = f"sys_created_on>={start} 00:00:00^sys_created_on<{end} 00:00:00^ORDERBYDESCsys_created_on"
    state_path = OUT / f"snow_pull_state_{week}.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"offset": 0, "fetched": 0, "total": None,
                                                                           "done": False}
    if state.get("done"):
        return f"{week}: already done ({state['fetched']:,})"
    with open(OUT / f"snow_incidents_week_{week}.jsonl", "a", encoding="utf-8") as out:
        while True:
            params = {"filter": flt, "date_filter": SN["DATE_FILTER"], "offset": str(state["offset"]),
                      "limit": str(PAGE_SIZE)}
            for attempt in range(SN["RETRIES"]):
                try:
                    r = requests.get(SNOW_LIST_URL, params=params, headers=SNOW_HEADERS, timeout=SN["TIMEOUT_SECONDS"],
                                     verify=SN["VERIFY_TLS"])
                    if r.status_code == 200:
                        break
                except requests.RequestException:
                    pass
            else:
                return f"{week}: stopped at offset {state['offset']:,} (HTTP / network errors; re-run to resume)"
            res = r.json().get("result", {})
            inc = res.get("incidents", [])
            if state["total"] is None:
                state["total"] = int(res.get("next", [{}])[0].get("totalRowCount", 0))
            out.writelines(json.dumps(i, default=str) + "\n" for i in inc)
            out.flush()
            state["fetched"] += len(inc)
            state["offset"] += PAGE_SIZE
            state["done"] = not inc or state["offset"] >= state["total"]
            state_path.write_text(json.dumps(state))
            if state["fetched"] % SN["PROGRESS_EVERY"] < PAGE_SIZE:
                print(f"  {week}: {state['fetched']:,} / {state['total']:,}", flush=True)
            if state["done"]:
                return f"{week}: done, {state['fetched']:,} incidents"


if __name__ == "__main__":
    weeks = sys.argv[1:]
    with ThreadPoolExecutor(max_workers=len(weeks)) as ex:
        for msg in ex.map(pull_week, weeks):
            print(msg, flush=True)
