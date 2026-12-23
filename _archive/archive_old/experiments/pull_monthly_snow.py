#!/usr/bin/env python3
"""Pull one month of SNOW incidents, saved INCREMENTALLY by week (crash-safe).

Design goals (from the request):
  - fetch ~a month of incidents,
  - save in a "weeks" fashion (one file per ISO week),
  - keep saving as we pull so nothing is lost if it stops,
  - clear file names.

How it is crash-safe
--------------------
Each incident is appended as one JSON line (JSONL) to its week's file the moment it
arrives. A small state file records the last page offset, so a re-run RESUMES instead
of re-fetching. If the process dies, every incident already written is kept.

Output (data/monthly_pull/):
  snow_incidents_week_YYYY-Www.jsonl   - one file per ISO week, one incident per line
  snow_pull_state.json                 - resume pointer + per-week counts

Usage:  python experiments/pull_monthly_snow.py [--days 30] [--max-pages 4000]
"""

import argparse
import json
import os
import sys
from datetime import datetime

import requests
import urllib3

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
from snow_orion_bulk_analysis import SNOW_LIST_URL, SNOW_HEADERS, PAGE_SIZE  # reuse working API config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OUTDIR = "data/monthly_pull"
STATE = os.path.join(OUTDIR, "snow_pull_state.json")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=30, help="How many days back to fetch (default 30).")
    p.add_argument("--max-pages", type=int, default=4000, help="Safety cap on pages (250 incidents each).")
    p.add_argument("--stop-before", default="",
                   help="Stop once incidents are older than this date (YYYY-MM-DD). Skips data we already have.")
    p.add_argument("--state", default=STATE, help="Resume file (use a new one for a new pull).")
    return p.parse_args()


def incident_date(incident):
    stamp = incident.get("opened_at") or incident.get("sys_created_on") or ""
    return str(stamp)[:10]


def iso_week(incident):
    """Return 'YYYY-Www' from opened_at (fallback sys_created_on); 'unknown' if unparseable."""
    stamp = incident.get("opened_at") or incident.get("sys_created_on") or ""
    try:
        year, week, _ = datetime.strptime(str(stamp)[:10], "%Y-%m-%d").isocalendar()
        return f"{year}-W{week:02d}"
    except (ValueError, TypeError):
        return "unknown"


def load_state(path=STATE):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"offset": 0, "total": None, "fetched": 0, "week_counts": {}}


def save_state(state, path=STATE):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def main():
    args = parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    state = load_state(args.state)

    base_filter = "^".join(["ORDERBYDESCsys_created_on"])
    date_filter = f"Last {args.days} days"
    week_files = {}  # open append handles, reused across pages

    def week_handle(week):
        if week not in week_files:
            path = os.path.join(OUTDIR, f"snow_incidents_week_{week}.jsonl")
            week_files[week] = open(path, "a", encoding="utf-8")
        return week_files[week]

    print(f"Fetching last {args.days} days, resuming at offset {state['offset']:,}")
    offset = state["offset"]
    pages_done = 0
    try:
        while pages_done < args.max_pages:
            params = {"filter": base_filter, "date_filter": date_filter,
                      "offset": str(offset), "limit": str(PAGE_SIZE)}
            resp = requests.get(SNOW_LIST_URL, params=params, headers=SNOW_HEADERS, timeout=60, verify=False)
            if resp.status_code != 200:
                print(f"HTTP {resp.status_code}: {resp.text[:200]} - stopping (state saved).")
                break
            result = resp.json().get("result", {})
            incidents = result.get("incidents", [])
            if not incidents:
                print("No more incidents.")
                break

            # Skip incidents older than the cutoff (data we already have); stop when a
            # whole page is older, since results are newest-first.
            kept = 0
            for incident in incidents:
                if args.stop_before and incident_date(incident) and incident_date(incident) < args.stop_before:
                    continue
                week = iso_week(incident)
                week_handle(week).write(json.dumps(incident, default=str) + "\n")
                state["week_counts"][week] = state["week_counts"].get(week, 0) + 1
                kept += 1
            for handle in week_files.values():
                handle.flush()
            if args.stop_before and kept == 0:
                print(f"Reached cutoff {args.stop_before} (already have older data). Stopping.")
                break

            state["fetched"] += kept
            if state["total"] is None:
                state["total"] = int(result.get("next", [{}])[0].get("totalRowCount", 0))
                print(f"  total available: {state['total']:,}")
            offset += PAGE_SIZE
            state["offset"] = offset
            save_state(state, args.state)  # checkpoint after every page

            pages_done += 1
            if pages_done % 10 == 0:
                print(f"  fetched {state['fetched']:,}/{state['total']:,} "
                      f"({len(state['week_counts'])} weeks)")
            if state["total"] and offset >= state["total"]:
                print("Reached end of available incidents.")
                break
    finally:
        for handle in week_files.values():
            handle.close()
        save_state(state, args.state)

    print(f"\nDone. Fetched {state['fetched']:,} incidents across {len(state['week_counts'])} weeks.")
    for week in sorted(state["week_counts"]):
        print(f"  {week}: {state['week_counts'][week]:,} incidents -> {OUTDIR}/snow_incidents_week_{week}.jsonl")


if __name__ == "__main__":
    main()
