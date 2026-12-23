#!/usr/bin/env python3
"""Prompt D3 (25 Oct): do the 11 event_category values of d3_events cover the event rows? Local raw pull (2026-W43 oct_extend, first 1,000,000 rows),
shares only, no value printed. Writes runs/2026-10-24_D3/event_category_coverage.json.   python3 scripts/pull/d3_event_category_check.py"""
import collections
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data" / "raw" / "orion" / "event_details_daily_log" / "2026-W43" / "oct_extend.jsonl.gz"
OUT = ROOT / "runs" / "2026-10-24_D3" / "event_category_coverage.json"
EVC = ["process network latency", "app crash", "memory", "wifi signal", "network outage", "cpu", "disk capacity", "disk latency", "boot time", "logon time", "system crash"]
N = 1_000_000


def main():
    c, n = collections.Counter(), 0
    with gzip.open(SRC, "rt") as fh:
        for line in fh:
            n += 1
            if n > N:
                n -= 1
                break
            c[(json.loads(line).get("event_category") or "").strip().lower()] += 1
    tot = sum(c.values())
    listed, nores, empty = sum(c[k] for k in EVC), c["[no results]"], c[""]
    res = {"file": str(SRC.relative_to(ROOT)), "rows": tot, "share_in_the_11_listed": round(listed / tot, 4), "share_no_results": round(nores / tot, 4),
           "share_empty": round(empty / tot, 4), "share_other_text": round((tot - listed - nores - empty) / tot, 4), "distinct_values": len(c),
           "share_per_listed": {k: round(c[k] / tot, 4) for k in EVC}}
    OUT.write_text(json.dumps(res, indent=1))
    print(OUT, res["share_in_the_11_listed"], res["share_no_results"], res["share_other_text"], res["distinct_values"])


if __name__ == "__main__":
    main()
