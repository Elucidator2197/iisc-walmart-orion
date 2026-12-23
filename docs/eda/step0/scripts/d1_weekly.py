"""Step 0 / D: weekly overview across sources.

Inputs: dict/<source>.weeks.csv (rows per ISO week of each source's primary date column, with distinct PCs/tickets
where the source has such a key) written by b1_profile.py.
Outputs:
  WEEKLY_OVERVIEW.csv       wide: one row per ISO week, columns rows/pcs/tickets for each current-data source
  WEEKLY_ALL_SOURCES_LONG.csv  long: every source (archive and derived too): source, week, rows, pcs, tickets
Dates before 2020-01-01 or after today+370 days are excluded from the week axis (they are duration columns parsed as dates
or typos); the number of rows excluded per source is written to WEEKLY_EXCLUDED.csv so nothing is dropped silently.
"""
import csv
import datetime as dt
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

CURRENT = {"raw_orion", "raw_snow", "raw_phase1", "raw_other", "store_tickets", "store_fleet", "incoming", "features", "cases"}


def main():
    reg = {r["id"]: r for r in load_registry()}
    lo, hi = "2020-W01", iso_week(TODAY + dt.timedelta(days=370))
    long_rows, excl = [], []
    for p in sorted(glob.glob(os.path.join(DICT, "*.weeks.csv"))):
        sid = os.path.basename(p)[: -len(".weeks.csv")]
        sp = os.path.join(WORK, "stats", f"{sid}.json")
        st = json.load(open(sp)) if os.path.exists(sp) else {}
        base = reg.get(sid) or next((reg[k] for k in reg if sid.startswith(k + "__")), {})
        zone = base.get("zone", "")
        arch = bool(base.get("archive"))
        rd = [r for r in csv.DictReader(open(p)) if r["is_primary"] == "True"]
        if not rd:
            continue
        col = rd[0]["date_col"]
        n_ex = 0
        for r in rd:
            if r["iso_week"] < lo or r["iso_week"] > hi:
                n_ex += int(r["rows"])
                continue
            long_rows.append([sid, zone, arch, col, r["iso_week"], r["rows"], r["distinct_pc"], r["distinct_ticket"]])
        if n_ex:
            excl.append([sid, col, n_ex])
    with open(os.path.join(STEP0, "WEEKLY_ALL_SOURCES_LONG.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "zone", "archive_or_old", "date_column", "iso_week", "rows", "distinct_pc", "distinct_ticket"])
        w.writerows(long_rows)
    with open(os.path.join(STEP0, "WEEKLY_EXCLUDED.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "date_column", "rows_outside_2020_to_next_year"])
        w.writerows(excl)
    cur = [r for r in long_rows if r[1] in CURRENT and not r[2]]
    weeks = sorted({r[4] for r in cur})
    allw = week_range(dt.datetime.strptime(weeks[0] + "-1", "%G-W%V-%u").date(), dt.datetime.strptime(weeks[-1] + "-1", "%G-W%V-%u").date())
    srcs = sorted({r[0] for r in cur})
    idx = {(r[0], r[4]): r for r in cur}
    haspc = {s for s in srcs if any(idx.get((s, w)) and idx[(s, w)][6] != "" for w in allw)}
    hastk = {s for s in srcs if any(idx.get((s, w)) and idx[(s, w)][7] != "" for w in allw)}
    hdr = ["iso_week"]
    for s in srcs:
        hdr.append(f"{s}|rows")
        if s in haspc:
            hdr.append(f"{s}|distinct_pc")
        if s in hastk:
            hdr.append(f"{s}|distinct_ticket")
    with open(os.path.join(STEP0, "WEEKLY_OVERVIEW.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for wk in allw:
            row = [wk]
            for s in srcs:
                r = idx.get((s, wk))
                row.append(r[5] if r else 0)
                if s in haspc:
                    row.append(r[6] if r and r[6] != "" else (0 if not r else ""))
                if s in hastk:
                    row.append(r[7] if r and r[7] != "" else (0 if not r else ""))
            w.writerow(row)
    json.dump({"weeks": allw, "sources": srcs}, open(os.path.join(WORK, "weekly_axes.json"), "w"))
    print("weeks", len(allw), "sources", len(srcs), "long rows", len(long_rows))


if __name__ == "__main__":
    main()
