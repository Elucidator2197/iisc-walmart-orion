#!/usr/bin/env python3
"""Prompt 11g step 0c: remove the impossible days of the daily store (data/daily/extra event_details_daily_log and
system_events_daily_log): rows whose day is not a date between 2025-09-01 (no Orion table starts earlier: Prompt D
catalogue, first load day 8 Sep 2025) and 2026-10-24, the last day held - the 14 D periods of Prompt D4-local.
Cause: scripts/build_data_store.py dated event rows by the event's own time (start_time_utc / time_created), which can
be a device-clock value or a sensor error; the builder now leaves such rows out. Each affected parquet file is moved to
runs/2026-10-25_11g/replaced/daily_extra/<table>/ (a rename, no copy) and, if it also holds possible days, rewritten
without the impossible rows. Writes runs/2026-10-25_11g/step0c_impossible.json and one results row per removed day."""
import glob
import shutil
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as P  # noqa: E402

LO, HI = "2025-09-01", "2026-10-24"


def main():
    tm = P.Timer("11g step 0c impossible days")
    con = duckdb.connect()
    removed, files = [], []
    for t in ("event_details_daily_log", "system_events_daily_log"):
        bad_cond = f"NOT (TRY_CAST(day AS DATE) BETWEEN DATE '{LO}' AND DATE '{HI}') OR TRY_CAST(day AS DATE) IS NULL"
        for f in sorted(glob.glob(str(ROOT / f"data/daily/extra/{t}/*.parquet"))):
            d = con.execute(f"SELECT coalesce(CAST(day AS VARCHAR), '(null)') AS day, count(*) AS n FROM read_parquet('{f}') WHERE {bad_cond} GROUP BY 1").df()
            if d.empty:
                continue
            keep = con.execute(f"SELECT count(*) FROM read_parquet('{f}') WHERE NOT ({bad_cond})").fetchone()[0]
            dst = P.RUN / "replaced" / "daily_extra" / t / Path(f).name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(f, dst)
            if keep:
                con.execute(f"COPY (SELECT * FROM read_parquet('{dst}') WHERE NOT ({bad_cond})) TO '{f}' (FORMAT PARQUET, COMPRESSION ZSTD)")
            files.append({"table": t, "file": Path(f).name, "rows_removed": int(d["n"].sum()), "rows_kept": int(keep)})
            for r in d.itertuples():
                removed.append({"table": t, "day": r.day, "rows": int(r.n), "file": Path(f).name})
    P.save("step0c_impossible", {"removed": removed, "files": files, "rows_removed": sum(r["rows"] for r in removed)})
    P.add_rows([P.row("11g step 0c impossible days", f"rows removed from data/daily/extra/{r['table']}", f"day {r['day']}", r["file"], "rows",
                      r["rows"], "removed (original file in runs/2026-10-25_11g/replaced/daily_extra/)", "runs/2026-10-25_11g/step0c_impossible.json",
                      pop="store PCs (data/daily)") for r in removed])
    print(files, sum(r["rows"] for r in removed))
    tm.done({"rows_removed": sum(r["rows"] for r in removed)})


if __name__ == "__main__":
    main()
