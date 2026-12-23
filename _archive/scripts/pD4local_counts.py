#!/usr/bin/env python3
"""Prompt D4-local step 1: per-day (or per-week) PCs and rows of every table we hold, from the raw pulled files
(data/raw, data/incoming) and, separately, from the built stores (data/fleet, data/daily, data/tickets). Local files
only; nothing is changed. Writes runs/2026-10-25_D4local/local_counts.csv:

  layer (raw / incoming / store), source (orion / snow), table, pull, unit (day / week), period, rows, pcs,
  pcs_in_population (PCs whose short host or pc_key is in data/fleet/pcs.parquet in_population), files

PCs = distinct short host names (lower-cased, before the first '.'); where a row has no host (prediction tables),
its computer_id counts instead. Tickets: rows = tickets by opened_at day (UTC), pcs = distinct numbers.
A day that sits in two weekly files of one pull is counted once over both files (grouping over all files of a pull).
"""

import glob
import gzip
import json
import os
import sys
import time
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-25_D4local"
RUN.mkdir(parents=True, exist_ok=True)
TMP = ROOT / "data/fleet/_tmp"
LOG = RUN / "run_local_counts.log"


def log(*a):
    s = time.strftime("[%H:%M:%S] ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as fh:
        fh.write(s + "\n")


def con_():
    c = duckdb.connect(config={"threads": 8, "memory_limit": "6GB", "max_temp_directory_size": "4GB"})
    c.execute(f"SET temp_directory='{TMP}'")
    c.execute("SET preserve_insertion_order=false")
    return c


reg = pd.read_parquet(ROOT / "data/fleet/pcs.parquet", columns=["pc_key", "host", "in_population"])
POPH = pd.DataFrame({"h": sorted(set(reg.loc[reg["in_population"], "host"].astype(str)))})
POPK = pd.DataFrame({"k": sorted(set(reg.loc[reg["in_population"], "pc_key"]))})
OUT = []


def keys_of(f):
    with gzip.open(f, "rt") as fh:
        return list(json.loads(fh.readline()).keys())


def count_json(layer, source, table, pull, files):
    cols = keys_of(files[0])
    hostc = "host" if "host" in cols else ("computer_name" if "computer_name" in cols else None)
    if "day" in cols:
        per, unit = "substr(CAST(day AS VARCHAR), 1, 10)", "day"
    elif "load_date" in cols:
        per, unit = "substr(CAST(load_date AS VARCHAR), 1, 10)", "day"
    elif "d" in cols:
        per, unit = "substr(CAST(d AS VARCHAR), 1, 10)", "day"
    elif "wk" in cols:
        per, unit = "CAST(wk AS VARCHAR)", "week"
    elif "week" in cols:
        per, unit = "CAST(week AS VARCHAR)", "week"
    else:
        log(f"  {layer} {table} {pull}: no day or week column ({cols[:8]}): skipped")
        return
    hk = f"lower(split_part(trim(CAST({hostc} AS VARCHAR)), '.', 1))" if hostc else "NULL"
    idk = "CAST(computer_id AS VARCHAR)" if "computer_id" in cols else "NULL"
    pc = f"coalesce(nullif({hk}, ''), 'id:' || {idk})"
    need = [x for x in (hostc, "computer_id", "day", "load_date", "d", "wk", "week") if x and x in cols]
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in dict.fromkeys(need))
    c = con_()
    c.register("POPH", POPH)
    t0 = time.time()
    df = c.execute(f"""WITH r AS (SELECT {per} AS period, {pc} AS pc, {hk} AS h
                            FROM read_json({[str(f) for f in files]}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true))
                       SELECT period, count(*) AS rows, count(DISTINCT pc) AS pcs,
                              count(DISTINCT CASE WHEN h IN (SELECT h FROM POPH) THEN h END) AS pcs_in_population
                       FROM r GROUP BY 1 ORDER BY 1""").df()
    c.close()
    df.insert(0, "unit", unit)
    for k, v in (("layer", layer), ("source", source), ("table", table), ("pull", pull), ("files", len(files))):
        df[k] = v
    OUT.append(df)
    log(f"  {layer} {table} {pull}: {len(files)} files, {len(df)} {unit}s, {int(df['rows'].sum()):,} rows, {time.time() - t0:.0f}s")


def count_snow(layer, pull, files):
    c = con_()
    t0 = time.time()
    df = c.execute(f"""SELECT substr(opened_at, 1, 10) AS period, count(*) AS rows, count(DISTINCT number) AS pcs
                       FROM read_json({[str(f) for f in files]}, format='newline_delimited',
                                      columns={{'number': 'VARCHAR', 'opened_at': 'VARCHAR'}}, ignore_errors=true)
                       GROUP BY 1 ORDER BY 1""").df()
    c.close()
    df["pcs_in_population"] = None
    df.insert(0, "unit", "day")
    for k, v in (("layer", layer), ("source", "snow"), ("table", "incidents"), ("pull", pull), ("files", len(files))):
        df[k] = v
    OUT.append(df)
    log(f"  {layer} incidents {pull}: {len(files)} files, {len(df)} days, {int(df['rows'].sum()):,} rows (pcs = distinct ticket numbers), {time.time() - t0:.0f}s")


def count_parquet(table, pull, pat, keyc, perc, unit, popkey):
    fl = sorted(glob.glob(str(ROOT / pat)))
    if not fl:
        return
    c = con_()
    c.register("POPK", POPK)
    c.register("POPH", POPH)
    pop = "POPK" if popkey == "k" else "POPH"
    col = "k" if popkey == "k" else "h"
    t0 = time.time()
    df = c.execute(f"""SELECT {perc} AS period, count(*) AS rows, count(DISTINCT {keyc}) AS pcs,
                              count(DISTINCT CASE WHEN CAST({keyc} AS VARCHAR) IN (SELECT {col} FROM {pop}) THEN {keyc} END) AS pcs_in_population
                       FROM read_parquet({fl}, union_by_name=true) GROUP BY 1 ORDER BY 1""").df()
    c.close()
    df["period"] = df["period"].astype(str).str[:10]
    df.insert(0, "unit", unit)
    for k, v in (("layer", "store"), ("source", "snow" if table == "incidents" else "orion"), ("table", table), ("pull", pull), ("files", len(fl))):
        df[k] = v
    OUT.append(df)
    log(f"  store {table} {pull}: {len(fl)} files, {len(df)} {unit}s, {int(df['rows'].sum()):,} rows, {time.time() - t0:.0f}s")


def main():
    t0 = time.time()
    LOG.write_text("")
    # raw Orion: data/raw/orion/<table>/<week>/<pull>.jsonl.gz
    groups = {}
    for f in glob.glob(str(ROOT / "data/raw/orion/*/*/*.jsonl.gz")):
        p = Path(f)
        groups.setdefault((p.parts[-3], p.name.split(".")[0]), []).append(p)
    log(f"raw Orion: {len(groups)} table-pull groups")
    for (t, pl), fl in sorted(groups.items()):
        count_json("raw", "orion", t, pl, sorted(fl))
    # incoming Orion pulls (D3 and others not filed); copies of filed pulls are skipped (counted in raw)
    man = pd.read_csv(ROOT / "data/incoming/PULL_MANIFEST_D3_orion.csv")
    tabmap = {(r.pull, Path(r.file).name): r.table for r in man.itertuples()}
    inc = {}
    for f in glob.glob(str(ROOT / "data/incoming/d3_*/*/*.jsonl.gz")):
        p = Path(f)
        pl = p.parts[-3]
        t = tabmap.get((pl, p.name), p.name.split(".")[0])
        inc.setdefault((t, pl, p.name), []).append(p)
    log(f"incoming D3: {len(inc)} table-pull groups")
    for (t, pl, nm), fl in sorted(inc.items()):
        count_json("incoming", "orion", t, f"{pl}/{nm.split('.')[0]}", sorted(fl))
    # ServiceNow raw and incoming
    sg = {}
    for f in glob.glob(str(ROOT / "data/raw/snow/incidents/*/*.jsonl.gz")):
        p = Path(f)
        sg.setdefault(("raw", p.name.split(".")[0]), []).append(p)
    for d in ("snow_history_2", "snow_repull_D3", "D4_tickets"):
        fl = sorted(Path(ROOT / "data/incoming" / d).glob("*.jsonl.gz"))
        if fl:
            sg[("incoming", d)] = fl
    for (layer, pl), fl in sorted(sg.items()):
        count_snow(layer, pl, sorted(fl))
    # stores
    count_parquet("core_readings_daily", "data/fleet/telemetry", "data/fleet/telemetry/*.parquet", "pc_key", "CAST(date AS DATE)", "day", "k")
    count_parquet("core_readings_daily", "data/daily/telemetry", "data/daily/telemetry/*.parquet", "pc_key", "CAST(date AS DATE)", "day", "k")
    for d in sorted(glob.glob(str(ROOT / "data/daily/extra/*"))):
        t = os.path.basename(d)
        cols = duckdb.connect().execute(f"SELECT * FROM read_parquet('{sorted(glob.glob(d + '/*.parquet'))[0]}') LIMIT 0").df().columns
        if "day" in cols:
            count_parquet(t, "data/daily/extra", f"data/daily/extra/{t}/*.parquet", "pc_key", "day", "day", "k")
        elif "week" in cols:
            count_parquet(t, "data/daily/extra", f"data/daily/extra/{t}/*.parquet", "pc_key", "week", "week", "k")
    count_parquet("incidents", "data/tickets", "data/tickets/2026-W*.parquet", "number", "CAST(opened_at_ts AS DATE)", "day", "k")
    for kind in ("drivers", "apps"):
        count_parquet(f"{kind}_presence (names)", "data/incoming/fleet_names", f"data/incoming/fleet_names/{kind}_presence.parquet", "host", "week", "week", "h")
    out = pd.concat(OUT, ignore_index=True)[["layer", "source", "table", "pull", "unit", "period", "rows", "pcs", "pcs_in_population", "files"]]
    out.to_csv(RUN / "local_counts.csv", index=False)
    log(f"done: {len(out):,} rows -> local_counts.csv, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
