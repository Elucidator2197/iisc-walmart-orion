#!/usr/bin/env python3
"""Prompt D3 (25 Oct): what the event rows carry - a time within the day? a message text? how many event ids? - read from the
local raw pulls (no BigQuery cost). Aggregates only: shares, string-length patterns (digits shown as 'd'), counts. No value is printed or written.
Writes runs/2026-10-24_D3/event_facts.csv.   python3 scripts/pull/d3_event_facts.py"""
import collections
import csv
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "orion"
OUT = ROOT / "runs" / "2026-10-24_D3" / "event_facts.csv"
WEEK = "2026-W43"
CAP = 2_000_000
TIME = {"event_details_daily_log": ["start_time_utc", "end_time_utc"], "system_events_daily_log": ["time_created"]}
TEXT = {"event_details_daily_log": ["event_evidence"], "system_events_daily_log": ["message"]}
IDS = {"event_details_daily_log": ["event_category"], "system_events_daily_log": ["event_id", "level", "log_name"]}
HMS = re.compile(r"(\d{2}):(\d{2}):(\d{2})")
SLASH = re.compile(r"^(\d{2})/(\d{2})/(\d{4}) ")      # dd/dd/dddd: which of the first two numbers goes above 12 tells day from month


def pat(v):
    return re.sub(r"\d", "d", v)[:40]


def scan(table, f):
    rows, keys = 0, collections.Counter()
    st = {c: {"n": 0, "pats": collections.Counter(), "nonmid": 0, "hms": set(), "len": 0, "ids": set(), "m1": 0, "m2": 0}
          for c in TIME[table] + TEXT[table] + IDS[table]}
    with gzip.open(f, "rt") as fh:
        for line in fh:
            rows += 1
            if rows > CAP:
                rows -= 1
                break
            d = json.loads(line)
            if rows <= 2000:
                keys.update(d.keys())
            for c, s in st.items():
                v = d.get(c)
                if v is None or v == "":
                    continue
                v = str(v)
                s["n"] += 1
                if c in TIME[table]:
                    s["pats"][pat(v)] += 1
                    sm = SLASH.match(v)
                    if sm:
                        s["m1"] = max(s["m1"], int(sm.group(1)))
                        s["m2"] = max(s["m2"], int(sm.group(2)))
                    m = HMS.search(v)
                    if m:
                        if m.group(0) != "00:00:00":
                            s["nonmid"] += 1
                        if len(s["hms"]) < 200000:
                            s["hms"].add(m.group(0))
                elif c in TEXT[table]:
                    s["len"] += len(v)
                else:
                    if len(s["ids"]) < 1_000_000:
                        s["ids"].add(v)
    out = []
    for c, s in st.items():
        kind = "time" if c in TIME[table] else ("text" if c in TEXT[table] else "id")
        n = s["n"]
        top = "; ".join(f"{p} {k / n:.2f}" for p, k in s["pats"].most_common(2)) if kind == "time" and n else ""
        out.append({"table": table, "pull_file": f.parent.name + "/" + f.name, "rows_read": rows, "capped": rows >= CAP, "column": c, "kind": kind,
                    "in_first_2000_rows": c in keys, "non_null_share": round(n / rows, 4) if rows else 0, "patterns": top,
                    "time_not_midnight_share": round(s["nonmid"] / n, 4) if kind == "time" and n else "",
                    "distinct_hms": len(s["hms"]) if kind == "time" else "",
                    "max_first_number": s["m1"] if kind == "time" and s["m1"] else "", "max_second_number": s["m2"] if kind == "time" and s["m2"] else "",
                    "mean_len": round(s["len"] / n, 1) if kind == "text" and n else "",
                    "distinct_values": len(s["ids"]) if kind == "id" else ""})
    return out


def main():
    res = []
    for table in TIME:
        for f in sorted((RAW / table / WEEK).glob("*.jsonl.gz")):
            res.extend(scan(table, f))
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
        w.writeheader()
        w.writerows(res)
    print(len(res), "rows ->", OUT)


if __name__ == "__main__":
    main()
