#!/usr/bin/env python3
"""Prompt D3 check (25 Oct): do the event-id counts of d3_system_events add up? Reads every weekly file of the pull with pyarrow and tests, row by row,
  (1) sum of all evid_* columns == sys_rows   (every event of the PC-day has exactly one id class: an id, none, '[no results]' or other)
  (2) all_critical + all_error + all_warning + all_information + all_verbose + all_other_level == sys_rows
Writes runs/2026-10-24_D3/evid_check_weeks.csv (per week) and evid_totals.csv (per evid column: total over the pull and share of all events).
Only counts are stored; no data row is printed."""
import csv
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.json as pj

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
INC = ROOT / "data" / "incoming" / "d3_system_events"
LEVELS = ["all_critical", "all_error", "all_warning", "all_information", "all_verbose", "all_other_level"]


def total_of(t, names):
    acc = None
    for n in names:
        c = pc.fill_null(t[n].cast(pa.int64()), 0)
        acc = c if acc is None else pc.add(acc, c)
    return acc


def main():
    files = sorted(INC.glob("orion_week_*/system_events_daily.jsonl.gz"))
    files = [f for f in files if f.with_name("system_events_daily.done").exists()]
    tot, wk_rows = {}, []
    for f in files:
        with pa.input_stream(str(f), compression="gzip") as s:
            t = pj.read_json(s)
        ev = [c for c in t.column_names if c.startswith("evid_")]
        sysr = pc.fill_null(t["sys_rows"].cast(pa.int64()), 0)
        bad_ev = pc.sum(pc.cast(pc.not_equal(total_of(t, ev), sysr), pa.int64())).as_py() or 0
        bad_lv = pc.sum(pc.cast(pc.not_equal(total_of(t, LEVELS), sysr), pa.int64())).as_py() or 0
        for c in ev + ["sys_rows"]:
            tot[c] = tot.get(c, 0) + (pc.sum(pc.fill_null(t[c].cast(pa.int64()), 0)).as_py() or 0)
        wk_rows.append({"week": f.parent.name.replace("orion_week_", ""), "rows": t.num_rows, "events": pc.sum(sysr).as_py(), "evid_columns": len(ev),
                        "rows_where_evid_sum_differs": bad_ev, "rows_where_level_sum_differs": bad_lv,
                        "evid_other": pc.sum(pc.fill_null(t["evid_other"].cast(pa.int64()), 0)).as_py() or 0})
        print(f"{wk_rows[-1]['week']} rows {t.num_rows:,} evid-differs {bad_ev} level-differs {bad_lv}", file=sys.stderr)
        del t
    with open(RUN / "evid_check_weeks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(wk_rows[0]))
        w.writeheader()
        w.writerows(wk_rows)
    n_all = tot.get("sys_rows", 0)
    with open(RUN / "evid_totals.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["column", "total", "share_of_events"])
        for c, v in sorted(tot.items(), key=lambda x: -x[1]):
            w.writerow([c, v, round(v / n_all, 6) if n_all else ""])
    print(f"{len(files)} weeks; rows with a different sum: ids {sum(r['rows_where_evid_sum_differs'] for r in wk_rows)}, "
          f"levels {sum(r['rows_where_level_sum_differs'] for r in wk_rows)}; events {n_all:,}")


if __name__ == "__main__":
    main()
