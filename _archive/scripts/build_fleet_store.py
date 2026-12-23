#!/usr/bin/env python3
"""Fleet store (Prompt 11, 23 Oct): the uniform fleet download (pull fleet_uniform, every monitored PC; fleet_agg for
driver / app / system-event daily counts) as its own layer, data/fleet/, built week by week with DuckDB:

  data/fleet/telemetry/<week>.parquet   one row per PC per day: pc_key, host, date, the 15 readings (ingest's parsing
                                        rules, written as a SQL macro), pulls = 'fleet_uniform'
  data/fleet/pcs.parquet                one row per PC: pc_key (salted hash of the lower-cased full name, the same key
                                        as data/daily/pcs.parquet), host, case variants, ambiguous, serials, latest
                                        profile, in_population + reason
  data/fleet/profile_history.parquet    (pc_key, day, model, manufacturer, chassis_type, operating_system) per change
  data/fleet/ticket_links.parquet       number -> pc_key in the fleet, link kind (full name, short name, serial, text name)
  data/fleet/_build.json                counts

Weeks: W31-W39 only (training windows end at the 27 Sep cut-off); the test weeks W40-W43 are not read in Prompt 11
and are added when a model is frozen (--weeks). Raw files are only read.

  python3 scripts/build_fleet_store.py [--weeks 2026-W31..2026-W39] [--only telemetry,registry,links]
"""

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402

FLEET = C.DATA / "fleet"
PULL = "fleet_uniform"
RAW = C.RAW / "orion"
MISSING = sorted(I._MISSING)


def weeks(spec):
    a, b = spec.split("..")
    w0, w1 = int(a[-2:]), int(b[-2:])
    return [f"{a[:-2]}{w:02d}" for w in range(w0, w1 + 1)]


def con_():
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{FLEET / '_tmp'}'")
    miss = ", ".join("'" + m.replace("'", "''") + "'" for m in MISSING)
    # ingest.parse_value: sentinels / errors -> NULL; "less than N" -> N / 2; "a-b" -> midpoint; else the first number
    con.execute(f"""CREATE MACRO pv(v) AS CASE
        WHEN v IS NULL THEN NULL
        WHEN lower(trim(v)) IN ({miss}) OR lower(trim(v)) LIKE 'not available%' OR lower(v) LIKE '%error%' THEN NULL
        WHEN lower(trim(v)) LIKE 'less than%' THEN TRY_CAST(NULLIF(regexp_extract(v, '\\d+(?:\\.\\d+)?'), '') AS DOUBLE) / 2
        WHEN regexp_matches(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$') THEN
            (CAST(regexp_extract(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 1) AS DOUBLE)
             + CAST(regexp_extract(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 2) AS DOUBLE)) / 2
        ELSE TRY_CAST(NULLIF(regexp_extract(v, '\\d+(?:\\.\\d+)?'), '') AS DOUBLE) END""")
    return con


def src(table, wk, cols):
    f = RAW / table / wk / f"{PULL}.jsonl.gz"
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    return f"read_json('{f}', format='newline_delimited', columns={{{spec}}}, ignore_errors=true)"


def telemetry(wks, log=print):
    out = FLEET / "telemetry"
    out.mkdir(parents=True, exist_ok=True)
    pf, df = I.PERF_FIELDS, I.DETAIL_FIELDS
    stats = {}
    for wk in wks:
        t0 = time.time()
        con = con_()
        key = "lower(trim(computer_name)) AS n, substr(load_date, 1, 10) AS d"
        ok = "computer_name IS NOT NULL AND trim(computer_name) != '' AND length(substr(load_date, 1, 10)) = 10"
        perf = ", ".join(f"max(pv({f})) AS {m}" for m, f in pf.items())
        det = ", ".join(f"max(pv({f})) AS {m}" for m, f in df.items())
        cats = ", ".join(f"coalesce(sum(v) FILTER (WHERE cat = '{c}'), 0) AS {m}" for c, m in I.EVENT_CATS.items())
        sql = f"""
        WITH perf AS (SELECT {key}, {perf} FROM {src('device_performance_daily_summary', wk, ['computer_name', 'load_date'] + list(pf.values()))}
                      WHERE {ok} GROUP BY 1, 2),
             det AS (SELECT {key}, {det} FROM {src('device_daily_detail', wk, ['computer_name', 'load_date'] + list(df.values()))}
                     WHERE {ok} GROUP BY 1, 2),
             ev0 AS (SELECT {key}, lower(coalesce(event_category, '')) AS cat, max(pv(event_match_count)) AS v
                     FROM {src('device_performance_event_daily_summary', wk, ['computer_name', 'load_date', 'event_category', 'event_match_count'])}
                     WHERE {ok} GROUP BY 1, 2, 3),
             ev AS (SELECT n, d, coalesce(sum(v) FILTER (WHERE v IS NOT NULL AND cat != '' AND NOT starts_with(cat, '[')), 0) AS event_total,
                    {cats} FROM ev0 GROUP BY 1, 2),
             cr0 AS (SELECT {key}, coalesce(process_name, '') AS p, max(pv(crash_count)) AS v
                     FROM {src('application_crash_daily_log', wk, ['computer_name', 'load_date', 'process_name', 'crash_count'])}
                     WHERE {ok} GROUP BY 1, 2, 3),
             cr AS (SELECT n, d, coalesce(sum(v), 0) AS crash_count FROM cr0 GROUP BY 1, 2),
             pres AS (SELECT n, d FROM perf UNION SELECT n, d FROM det UNION SELECT n, d FROM ev0 UNION SELECT n, d FROM cr0)
        SELECT pres.n, split_part(pres.n, '.', 1) AS host, CAST(pres.d AS DATE) AS date,
               {', '.join(f'CAST(perf.{m} AS FLOAT) AS {m}' for m in pf)},
               {', '.join(f'CAST(det.{m} AS FLOAT) AS {m}' for m in df)},
               CAST(coalesce(ev.event_total, 0) AS FLOAT) AS event_total,
               {', '.join(f'CAST(coalesce(ev.{m}, 0) AS FLOAT) AS {m}' for m in I.EVENT_CATS.values())},
               CAST(coalesce(cr.crash_count, 0) AS FLOAT) AS crash_count
        FROM pres LEFT JOIN perf USING (n, d) LEFT JOIN det USING (n, d) LEFT JOIN ev USING (n, d) LEFT JOIN cr USING (n, d)
        WHERE TRY_CAST(pres.d AS DATE) IS NOT NULL"""
        t = con.execute(sql).df()
        names = t["n"].unique()
        keymap = {n: A.key(n, "pc") for n in names}
        t.insert(0, "pc_key", t["n"].map(keymap))
        t = t.drop(columns="n")
        t["pulls"] = PULL
        t = t[["pc_key", "host", "date"] + list(C.METRICS) + ["pulls"]]
        t["date"] = pd.to_datetime(t["date"])
        # rows are filed by the ISO week of load_date: a raw week file holds exactly its week's days
        t.sort_values(["pc_key", "date"]).to_parquet(out / f"{wk}.parquet", index=False, compression="zstd")
        stats[wk] = {"rows": int(len(t)), "pcs": int(t["pc_key"].nunique()), "seconds": round(time.time() - t0)}
        log(wk, stats[wk], flush=True)
        con.close()
    return stats


def registry(wks, log=print):
    con = con_()
    cols = ["computer_name", "load_date", "serial_number", "is_virtual", "model", "manufacturer", "chassis_type",
            "operating_system"]
    union = " UNION ALL ".join(f"SELECT * FROM {src('device_daily_detail', wk, cols)}" for wk in wks)
    v = con.execute(f"""SELECT lower(trim(computer_name)) AS n, computer_name AS exact,
          list(DISTINCT lower(trim(serial_number))) AS serials, min(substr(load_date, 1, 10)) AS first_day,
          max(substr(load_date, 1, 10)) AS last_day, arg_max(is_virtual, load_date) AS is_virtual,
          arg_max(model, load_date) AS model, arg_max(manufacturer, load_date) AS manufacturer,
          arg_max(chassis_type, load_date) AS chassis_type, arg_max(operating_system, load_date) AS operating_system
        FROM ({union}) WHERE computer_name IS NOT NULL AND trim(computer_name) != '' GROUP BY 1, 2""").df()
    hist = con.execute(f"""SELECT lower(trim(computer_name)) AS n, model, manufacturer, chassis_type, operating_system,
          min(substr(load_date, 1, 10)) AS day FROM ({union}) WHERE computer_name IS NOT NULL GROUP BY 1, 2, 3, 4, 5""").df()
    junk = set(I.JUNK_SERIALS)
    v["serials"] = v["serials"].map(lambda xs: sorted({x for x in xs if x and x not in junk}))
    rows = []
    for n, g in v.groupby("n", sort=False):
        sets = [set(x) for x in g["serials"] if x]
        disjoint = any(not (a & b) for i, a in enumerate(sets) for b in sets[i + 1:])
        last = g.sort_values("last_day").iloc[-1]
        rows.append({"pc_key": A.key(n, "pc"), "host": n.split(".")[0], "case_variants": len(g), "ambiguous": bool(disjoint),
                     "serials": sorted(set().union(*sets)) if sets else [], "first_day": g["first_day"].min(),
                     "last_day": g["last_day"].max(), **{c: last[c] for c in ("is_virtual", "model", "manufacturer",
                                                                                  "chassis_type", "operating_system")}})
    reg = pd.DataFrame(rows)
    reg["names_for_short_host"] = reg.groupby("host")["pc_key"].transform("nunique")
    # population: Windows desktops and laptops - the chassis types found among the store PCs (data/daily/pcs.parquet)
    store = pd.read_parquet(C.DAILY / "pcs.parquet")
    store = store[(store["pool"] == "main") & ~store["ambiguous"] & (store["is_virtual"].fillna("") != "Yes")]
    win = store["operating_system"].fillna("").str.contains("windows", case=False)
    ch = store.loc[win, "chassis_type"].fillna("").value_counts()
    chassis = sorted(c for c, k in ch.items() if c and k >= 20)
    os_ = reg["operating_system"].fillna("").str.lower()
    reason = np.select(
        [reg["ambiguous"], reg["is_virtual"].fillna("").eq("Yes"),
         os_.str.contains("mac") | reg["manufacturer"].fillna("").str.lower().str.contains("apple"),
         ~os_.str.contains("windows"), ~reg["chassis_type"].fillna("").isin(chassis)],
        ["ambiguous name (case variants with disjoint serials)", "virtual machine", "Mac", "not Windows",
         "chassis type not among store PCs"], default="in")
    reg["exclusion"] = reason
    reg["in_population"] = reason == "in"
    reg.to_parquet(FLEET / "pcs.parquet", index=False)
    hist["pc_key"] = hist["n"].map(lambda n: A.key(n, "pc"))
    hist = hist.drop(columns="n").rename(columns={"pc_key": "host"})
    hist["day"] = pd.to_datetime(hist["day"], errors="coerce")
    hist.dropna(subset=["day"]).to_parquet(FLEET / "profile_history.parquet", index=False)
    st = {"pcs": int(len(reg)), "store_chassis_types_kept": chassis,
          "store_chassis_counts": {k: int(x) for k, x in ch.items()},
          "by_exclusion": {k: int(x) for k, x in reg["exclusion"].value_counts().items()},
          "in_population": int(reg["in_population"].sum()),
          "chassis_in_population": {k: int(x) for k, x in reg.loc[reg["in_population"], "chassis_type"].value_counts().items()},
          "os_out_not_windows": {k: int(x) for k, x in reg.loc[reg["exclusion"] == "not Windows", "operating_system"]
                                 .fillna("(none)").value_counts().head(10).items()},
          "chassis_out": {k: int(x) for k, x in reg.loc[reg["exclusion"] == "chassis type not among store PCs", "chassis_type"]
                          .fillna("(none)").value_counts().head(15).items()}}
    log("[registry]", st)
    return st


def links(log=print):
    """Ticket -> fleet PC, v5's rule on the fleet registry: exact full name, else a short name or a serial matching
    exactly one non-ambiguous fleet PC, else a PC name in the ticket text matching exactly one fleet PC (safe now: no
    fleet PC's data was chosen by its tickets)."""
    reg = pd.read_parquet(FLEET / "pcs.parquet")
    ok = reg[~reg["ambiguous"]]
    keys_ok, keys_amb = set(ok["pc_key"]), set(reg.loc[reg["ambiguous"], "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    serial_to = ok.explode("serials").dropna(subset=["serials"]).groupby("serials")["pc_key"].agg(lambda x: sorted(set(x)))
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= 6) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    token = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")
    junk = set(I.JUNK_SERIALS)
    out, stats = [], defaultdict(int)
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
        for num, ci, sn, sd, de in zip(t["number"], t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""),
                                       t["short_description"].fillna(""), t["description"].fillna("")):
            ci_l, k, why = str(ci).strip().lower(), None, "none"
            if ci_l:
                full = A.key(ci_l, "pc")
                if full in keys_ok:
                    k, why = full, "full name"
                elif full in keys_amb:
                    why = "ambiguous machine"
                else:
                    c = short_to.get(ci_l.split(".")[0], [])
                    if len(c) == 1:
                        k, why = c[0], "short name"
                    elif len(c) > 1:
                        why = "short name matches several machines"
            if k is None and why == "none":
                s = str(sn).strip().lower()
                if s and s not in junk:
                    c = serial_to.get(s, [])
                    if len(c) == 1:
                        k, why = c[0], "serial"
                    elif len(c) > 1:
                        why = "serial matches several machines"
            if k is None and why == "none":
                named = {name2pc[w] for w in token.findall(f"{sd} {de}".lower()) if w in name2pc}
                if len(named) == 1:
                    k, why = named.pop(), "text name"
            stats[why] += 1
            out.append((str(num), k, why))
    lk = pd.DataFrame(out, columns=["number", "pc_key_fleet", "link_fleet"]).drop_duplicates("number", keep="last")
    lk.to_parquet(FLEET / "ticket_links.parquet", index=False)
    log("[links]", dict(stats))
    return dict(stats)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", default="2026-W31..2026-W39")
    ap.add_argument("--only", default="telemetry,registry,links")
    a = ap.parse_args()
    FLEET.mkdir(parents=True, exist_ok=True)
    (FLEET / "_tmp").mkdir(exist_ok=True)
    wks = weeks(a.weeks)
    bj = FLEET / "_build.json"
    st = json.loads(bj.read_text()) if bj.exists() else {}
    only = a.only.split(",")
    if "registry" in only:
        st["registry"] = registry(wks)
    if "telemetry" in only:
        st.setdefault("telemetry", {}).update(telemetry(wks))
    if "links" in only:
        st["links"] = links()
    st["weeks_built"] = sorted(set(st.get("weeks_built", [])) | set(wks))
    bj.write_text(json.dumps(st, indent=1, default=str))


if __name__ == "__main__":
    main()
