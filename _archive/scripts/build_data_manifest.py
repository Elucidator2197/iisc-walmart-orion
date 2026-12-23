#!/usr/bin/env python3
"""data/MANIFEST.csv (every file in the data store) and data/_build/checks.json (layer checks).

MANIFEST columns: layer, path, source, table, pull, week, format, rows, columns, first_date, last_date, size_bytes,
sha256, sha256_plain_before_gzip, script, day_status, duplicates_removed, supersession, september_unique_rows, notes.

day_status (raw weekly files and the weekly layer files): each day of the ISO week is "complete", "partial" or
"missing". missing = no rows that day; partial = fewer than half the median of the same kind of day (weekday /
weekend) over all days with data; complete otherwise. Tickets are counted by opened_at, telemetry by PCs reporting.

  python3 scripts/build_data_manifest.py
"""

import csv
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

BUILD = C.DATA / "_build"
FIELDS = ["layer", "path", "source", "table", "pull", "week", "format", "rows", "columns", "first_date", "last_date",
          "size_bytes", "sha256", "sha256_plain_before_gzip", "script", "day_status", "duplicates_removed",
          "supersession", "september_unique_rows", "notes"]
PULL_SCRIPT = {"option_a": "scripts/pull_option_a.py", "option_a_topup": "scripts/pull_option_a.py (--topup)",
               "fresh_controls": "scripts/pull_fresh_controls.py",
               "sep_incident_pull": "archive/experiments/pull_monthly_orion.py",
               "sep_controls": "archive/experiments/pull_temporal_controls.py"}
DATE_COL = {"device_drivers_daily_detail": ("first_seen", "last_seen"),
            "installed_application_daily_detail": ("first_seen", "last_seen")}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def week_days(week):
    y, w = week.split("-W")
    mon = date.fromisocalendar(int(y), int(w[:2]), 1)
    return [mon + timedelta(days=i) for i in range(7)]


def status(counts, week, medians):
    """'Mon 24 Aug missing; ...' for one ISO week from {date: count}."""
    out = []
    for d in week_days(week):
        n = counts.get(d, 0)
        med = medians["weekend" if d.weekday() >= 5 else "weekday"]
        s = "missing" if n == 0 else ("partial" if n < 0.5 * med else "complete")
        out.append(f"{d:%a %d %b} {s}")
    return "; ".join(out)


def medians_of(per_day):
    s = pd.Series(per_day)
    s = s[s > 0]
    wk = pd.Series([d.weekday() >= 5 for d in s.index], index=s.index)
    return {"weekday": float(s[~wk].median()), "weekend": float(s[wk].median()) if wk.any() else float(s.median())}


def raw_stats(files, cache_path):
    """rows / first / last date / columns per raw .jsonl(.gz) file, via DuckDB (cached by path, size, mtime)."""
    import duckdb
    cache = json.load(open(cache_path)) if cache_path.exists() else {}
    con = duckdb.connect(config={"threads": 10})
    out = {}
    for f in files:
        key = f"{f}|{f.stat().st_size}|{int(f.stat().st_mtime)}"
        if key not in cache:
            first = ""
            with ST.open_text(f) as fh:
                for line in fh:
                    if line.strip():
                        first = json.loads(line)
                        break
            cols = list(first)
            lo_c, hi_c = (("first_seen", "last_seen") if "first_seen" in cols else
                          ("load_date", "load_date") if "load_date" in cols else ("opened_at", "opened_at"))
            spec = "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in cols) + "}"
            n, lo, hi = con.execute(f"SELECT count(*), min(substr({lo_c}, 1, 10)), max(substr({hi_c}, 1, 10)) FROM "
                                    f"read_json('{f}', format='newline_delimited', columns={spec})").fetchone()
            cache[key] = {"rows": n, "first": lo, "last": hi, "columns": len(cols)}
        out[f] = cache[key]
    json.dump(cache, open(cache_path, "w"))
    return out


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    comp = {r["gz_path"]: r for r in csv.DictReader(open(C.RAW / "_compress_log.csv"))} \
        if (C.RAW / "_compress_log.csv").exists() else {}
    extra = json.load(open(BUILD / "extra.json")) if (BUILD / "extra.json").exists() else {}
    tick = json.load(open(BUILD / "tickets.json")) if (BUILD / "tickets.json").exists() else {}
    sup = {f: v for t in extra.values() for f, v in t.get("supersession", {}).items()}
    files = sorted(p for p in C.DATA.rglob("*") if p.is_file() and p.name != ".DS_Store" and p != C.DATA_MANIFEST)
    print(f"{len(files)} files; hashing ...", flush=True)
    with ThreadPoolExecutor(8) as ex:
        shas = dict(zip(files, ex.map(sha256, files)))
    raws = [f for f in files if f.name.endswith((".jsonl", ".jsonl.gz")) and "raw" in f.parts]
    print(f"raw stats for {len(raws)} files ...", flush=True)
    rs = raw_stats(raws, BUILD / "raw_stats_cache.json")

    # day status: tickets (opened_at per day) and telemetry (PCs per day, overall and per pull)
    tk = pd.concat([pd.read_parquet(f, columns=["opened_at_ts"]) for f in sorted(C.TICKETS_STORE.glob("*.parquet"))])
    tdays = tk["opened_at_ts"].dt.date.value_counts().to_dict()
    tmed = medians_of(tdays)
    tel = pd.concat([pd.read_parquet(f, columns=["host", "date", "pulls"]) for f in sorted((C.DAILY / "telemetry").glob("*.parquet"))])
    tel["d"] = tel["date"].dt.date
    pc_days = tel.groupby("d")["host"].nunique().to_dict()
    pmed = medians_of(pc_days)
    pull_days = {}
    for pull in ST.PULLS:
        sub = tel[tel["pulls"].str.contains(pull, regex=False)]
        if len(sub):
            pull_days[pull] = (sub.groupby("d")["host"].nunique().to_dict(), medians_of(sub.groupby("d")["host"].nunique().to_dict()))
    dup_by_file = tick.get("files", {})
    extra_days = {}                                   # table -> ({day: PCs}, medians)

    rows = []
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        parts = f.relative_to(C.DATA).parts
        r = {k: "" for k in FIELDS}
        r.update({"path": rel, "size_bytes": f.stat().st_size, "sha256": shas[f],
                  "format": "".join(f.suffixes[-2:]) if f.name.endswith(".jsonl.gz") else f.suffix})
        if rel in comp:
            r["sha256_plain_before_gzip"] = comp[rel]["sha256_plain"]
        if parts[0] == "raw" and len(parts) > 1 and parts[1] == "orion" and parts[2] != "_pulls":
            table, week, pull = parts[2], parts[3], f.name.split(".")[0]
            r.update({"layer": "raw", "source": "orion", "table": table, "week": week, "pull": pull,
                      "script": PULL_SCRIPT[pull] + "; moved: scripts/move_raw_to_store.py"
                                + ("; gzip: scripts/compress_raw.py" if rel in comp else "")})
            if f in rs:
                r.update({"rows": rs[f]["rows"], "columns": rs[f]["columns"], "first_date": rs[f]["first"],
                          "last_date": rs[f]["last"]})
            if pull.startswith("sep_"):
                r["notes"] = ("September pull; its week folder is the TICKET week, rows span "
                              f"{r['first_date']}..{r['last_date']}") if pull == "sep_incident_pull" else \
                             "September control pull, one file for 27 Jul - 13 Sep"
                if rel in sup:
                    r["supersession"] = sup[rel]["verdict"]
                    r["september_unique_rows"] = sup[rel]["unique"]
            elif f.name.endswith(".jsonl.gz") and pull in pull_days and "_W" not in week:
                r["day_status"] = status(pull_days[pull][0], week, pull_days[pull][1])
        elif parts[0] == "raw" and parts[1] == "snow" and parts[2] == "incidents":
            week = parts[3]
            r.update({"layer": "raw", "source": "snow", "table": "incident", "week": week, "pull": "snow_week_pull",
                      "script": ("archive/experiments/pull_monthly_snow.py" if week <= "2026-W37" else
                                 "scripts/pull_snow_weeks.py") + "; moved: scripts/move_raw_to_store.py"
                                + ("; gzip: scripts/compress_raw.py" if rel in comp else ""),
                      "day_status": status(tdays, week, tmed)})
            if f in rs:
                r.update({"rows": rs[f]["rows"], "columns": rs[f]["columns"], "first_date": rs[f]["first"],
                          "last_date": rs[f]["last"]})
            d = dup_by_file.get(rel, {})
            if d:
                r["duplicates_removed"] = d["duplicate_rows_in_file"] + d["already_in_an_earlier_week_file"]
                r["notes"] = (f"week = sys_created_on; {d['duplicate_rows_in_file']} duplicate rows in the file, "
                              f"{d['already_in_an_earlier_week_file']} tickets also in an earlier week file "
                              "(the last copy is kept in data/tickets/)")
        elif parts[0] == "raw":
            kind = "phase1" if parts[1] == "phase1" else ("pull bookkeeping" if "_pulls" in parts else "log")
            r.update({"layer": "raw-meta" if kind != "phase1" else "raw", "source": parts[1] if parts[1] != "phase1" else "phase1",
                      "script": "scripts/move_raw_to_store.py" if kind != "log" else
                      ("scripts/move_raw_to_store.py" if "move" in f.name else "scripts/compress_raw.py"),
                      "notes": {"phase1": "first-phase file (read only by archive/ code)",
                                "pull bookkeeping": "pull-level marker / host list / checkpoint",
                                "log": "store log"}[kind]})
            if parts[-2] in ST.PULLS:
                r["pull"] = parts[-2]
        elif parts[0] == "daily" and len(parts) == 2:          # data/daily/pcs.parquet: the PC registry
            m = pq.read_metadata(f)
            r.update({"layer": "daily", "source": "orion", "table": "pc_registry", "rows": m.num_rows,
                      "columns": m.num_columns, "script": "scripts/build_data_store.py (pc_keys)",
                      "notes": "one row per PC: pc_key = salted hash of the full computer name; ambiguous flag"})
        elif parts[0] == "daily":
            m = pq.read_metadata(f)
            r.update({"layer": "daily", "source": "orion", "table": parts[1] if parts[1] == "telemetry" else parts[2],
                      "week": f.stem, "rows": m.num_rows, "columns": m.num_columns,
                      "script": "scripts/build_data_store.py"})
            datecol = "date" if parts[1] == "telemetry" else (
                "first_seen" if parts[2] in ST_VERSION_TABLES else "day")
            dd = pd.read_parquet(f, columns=[datecol] + (["last_seen"] if datecol == "first_seen" else []))
            r["first_date"] = str(pd.to_datetime(dd[datecol], errors="coerce").min())[:10]
            r["last_date"] = str(pd.to_datetime(dd["last_seen" if datecol == "first_seen" else datecol], errors="coerce").max())[:10]
            if parts[1] == "telemetry" and "_" not in f.stem:
                r["day_status"] = status(pc_days, f.stem, pmed)
                r["notes"] = "15 readings; ingest parsing; October pulls win, September rows only for PC-days they add"
            elif parts[1] == "extra":
                t = extra.get(parts[2], {})
                if parts[2] not in extra_days and "day" in pq.read_schema(f).names:
                    dd_all = pd.concat([pd.read_parquet(x, columns=["host", "day"]) for x in
                                        sorted((C.DAILY / "extra" / parts[2]).glob("*.parquet"))])
                    dd_all["d"] = pd.to_datetime(dd_all["day"], errors="coerce").dt.date
                    per = dd_all.dropna(subset=["d"]).groupby("d")["host"].nunique().to_dict()
                    extra_days[parts[2]] = (per, medians_of(per))
                if parts[2] in extra_days and f.stem[:4].isdigit() and "unknown" not in f.stem:
                    r["day_status"] = status(extra_days[parts[2]][0], f.stem, extra_days[parts[2]][1])
                r["notes"] = (f"table totals: October duplicate rows removed {t.get('october_duplicates_removed')}, "
                              f"September duplicate rows removed {t.get('september_duplicates_removed', '-')}")
        elif parts[0] == "tickets" and parts[1] == "labels":
            m = pq.read_metadata(f)
            r.update({"layer": "tickets", "source": "derived", "table": "ticket_labels", "week": f.stem,
                      "rows": m.num_rows, "columns": m.num_columns, "script": "scripts/build_labels_v5.py",
                      "notes": "both label versions per ticket (label_version v4 / v5); docs/LABELS.md"})
        elif parts[0] == "tickets":
            m = pq.read_metadata(f)
            t = pd.read_parquet(f, columns=["opened_at_ts", "source_week"])
            r.update({"layer": "tickets", "source": "snow", "table": "incident", "week": f.stem, "rows": m.num_rows,
                      "columns": m.num_columns, "first_date": str(t["opened_at_ts"].min())[:10],
                      "last_date": str(t["opened_at_ts"].max())[:10], "script": "scripts/build_data_store.py"})
            if f.stem.startswith("20"):
                r["day_status"] = status(tdays, f.stem, tmed)
                src = f"data/raw/snow/incidents/{f.stem}/snow_week_pull.jsonl.gz"
                d = dup_by_file.get(src, {})
                if d:
                    r["duplicates_removed"] = d["duplicate_rows_in_file"] + d["already_in_an_earlier_week_file"]
                r["notes"] = (f"week = opened_at; {int((t['source_week'] != f.stem).sum())} tickets came from another "
                              "week's file (created and opened in different weeks)")
        elif parts[0] == "_build":
            r.update({"layer": "build-log", "source": "derived", "script": "scripts/build_data_store.py / "
                      "scripts/build_data_manifest.py", "notes": "counts and checks"})
        rows.append(r)
    with open(C.DATA_MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"MANIFEST.csv: {len(rows)} files", flush=True)


ST_VERSION_TABLES = set(DATE_COL)

if __name__ == "__main__":
    main()
