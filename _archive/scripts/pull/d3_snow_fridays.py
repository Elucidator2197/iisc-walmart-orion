#!/usr/bin/env python3
"""Prompt D3 check: is the whole-day re-pull of 23 Oct (a Friday) complete? Compare its ticket count with the previous Fridays and the
weekday median of Sep-Oct, counted per sys_created_on day from the freshest stored copy of each week (data/raw/snow/incidents/<week>/)
and the D3 re-pull. Writes runs/2026-10-24_D3/snow_friday_check.csv (day, weekday, tickets, source). No ticket text is read or kept."""
import csv
import gzip
import re
import statistics
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
PAT = re.compile(rb'"sys_created_on"\s*:\s*"(\d{4}-\d{2}-\d{2})')


def count(path):
    c = Counter()
    with gzip.open(path, "rb") as f:
        for line in f:
            m = PAT.search(line)
            if m:
                c[m.group(1).decode()] += 1
    return c


def main():
    per_day, src = {}, {}
    for wk in range(36, 44):
        d = ROOT / "data" / "raw" / "snow" / "incidents" / f"2026-W{wk}"
        files = sorted(d.glob("*.jsonl.gz"), key=lambda p: p.stat().st_mtime)
        files = [p for p in files if "ext" not in p.name] or files
        if not files:
            continue
        for day, n in count(files[-1]).items():
            if "2026-08-31" <= day <= "2026-10-22":
                per_day[day], src[day] = n, f"{files[-1].parent.name}/{files[-1].name}"
    rp = ROOT / "data" / "incoming" / "snow_repull_D3" / "snow_incidents_2026-10-23.jsonl.gz"
    if rp.exists():
        c = count(rp)
        per_day["2026-10-23"], src["2026-10-23"] = c.get("2026-10-23", 0), "snow_repull_D3 (D3 re-pull)"
    rows = [(d, date.fromisoformat(d).strftime("%a"), n, src[d]) for d, n in sorted(per_day.items())]
    wk = [n for d, w, n, s in rows if w in ("Mon", "Tue", "Wed", "Thu", "Fri") and d != "2026-10-23"]
    with open(RUN / "snow_friday_check.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "weekday", "tickets", "source"])
        w.writerows(rows)
    fri = [(d, n) for d, wd, n, s in rows if wd == "Fri"]
    print("weekday median (Mon-Fri, 31 Aug-22 Oct):", statistics.median(wk), "over", len(wk), "days")
    print("Fridays:", fri)


if __name__ == "__main__":
    main()
