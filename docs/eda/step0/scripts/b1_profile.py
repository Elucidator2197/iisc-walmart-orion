"""Step 0 / B: profile ONE table-like source (parquet / csv / jsonl[.gz] / large json array) with DuckDB.

Usage: python -I b1_profile.py <source_id> [--force]
Read-only on project data. Writes:
  dict/<id>.md, dict/<id>.columns.csv, dict/<id>.weeks.csv, _work/stats/<id>.json, and hashed id values into the
  scratch ids.duckdb (used later for JOIN_MAP).
Every number comes from SQL run here; failures are written into the md with the exact error text.
"""
import csv
import datetime as dt
import glob
import json
import math
import os
import re
import sys
import time
import traceback

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

SCRIPT = "scripts/b1_profile.py"
SAMPLE_ROWS = 20000
SAMPLE_MOD = int(os.environ.get("STEP0_SAMPLE_MOD", "0"))
WORKDB = None
NCOLS = set()
NARROW = {}
LITE = os.environ.get("STEP0_LITE") == "1"


# ------------------------------------------------------------------ reading
def open_con():
    # on-disk scratch database (compressed, removed at exit) so sample tables never have to fit in RAM
    global WORKDB
    WORKDB = os.path.join(SCRATCH, f"work_{os.getpid()}.duckdb")
    if os.path.exists(WORKDB):
        os.remove(WORKDB)
    con = duckdb.connect(WORKDB)
    tmp = os.path.join(SCRATCH, "duck_tmp", str(os.getpid()))
    os.makedirs(tmp, exist_ok=True)
    con.execute(f"SET temp_directory={ql(tmp)}")
    con.execute(f"SET max_temp_directory_size='{os.environ.get('STEP0_TEMP', '3GB')}'")
    con.execute(f"SET memory_limit='{os.environ.get('STEP0_MEM', '22GB')}'")
    con.execute(f"SET threads={os.environ.get('STEP0_THREADS', '10')}")
    con.execute("SET preserve_insertion_order=false")
    return con


def file_list_sql(files):
    return "[" + ",".join(ql(os.path.join(ROOT, f)) for f in files) + "]"


def reader_sql(src, files, variant=0):
    fl = file_list_sql(files)
    fmt = src["fmt"]
    if fmt == "parquet":
        if variant == 0:
            return f"read_parquet({fl}, union_by_name=true, filename='__file')"
        # fallback: columns whose type differs between files are cast to text file by file, then unioned by name
        # compare the types DuckDB itself assigns per file (arrow metadata can hide JSON vs text differences)
        tcon = duckdb.connect()
        per_file, typeset = {}, {}
        for f in files:
            d = tcon.execute(f"DESCRIBE SELECT * FROM read_parquet({ql(os.path.join(ROOT, f))})").fetchall()
            per_file[f] = {r[0]: r[1] for r in d}
            for c, t in per_file[f].items():
                typeset.setdefault(c, set()).add(t)
        tcon.close()
        mixed = {c for c, ts in typeset.items() if len(ts) > 1}
        parts = []
        for f in files:
            names = set(per_file[f])
            rep = ", ".join(f"CAST({qi(c)} AS VARCHAR) AS {qi(c)}" for c in mixed if c in names)
            sel = f"* REPLACE ({rep})" if rep else "*"
            parts.append(f"SELECT {sel}, {ql(os.path.join(ROOT, f))} AS __file FROM read_parquet({ql(os.path.join(ROOT, f))})")
        return "(" + " UNION ALL BY NAME ".join(parts) + ")"
    if fmt == "csv":
        extra = "" if variant == 0 else ", all_varchar=true, null_padding=true, ignore_errors=true"
        delim = ", delim='\\t'" if src["ext"] == ".tsv" else ""
        return (f"read_csv({fl}, union_by_name=true, filename='__file', header=true, sample_size=-1{delim}{extra})")
    if fmt == "jsonl":
        extra = "" if variant == 0 else ", ignore_errors=true"
        return (f"read_json({fl}, format='newline_delimited', union_by_name=true, filename='__file', "
                f"sample_size={100000 if os.environ.get('STEP0_SAMPLE_MOD') else -1}, maximum_object_size=268435456{extra})")
    raise ValueError(fmt)


def parquet_schema_variation(files):
    """arrow type per column per file -> columns whose type differs between files (metadata only)."""
    import pyarrow.parquet as pq
    types = {}
    nfiles = {}
    for f in files:
        sch = pq.ParquetFile(os.path.join(ROOT, f)).schema_arrow
        for fld in sch:
            types.setdefault(fld.name, {}).setdefault(str(fld.type), 0)
            types[fld.name][str(fld.type)] += 1
            nfiles[fld.name] = nfiles.get(fld.name, 0) + 1
    mixed = {c: t for c, t in types.items() if len(t) > 1}
    partial = {c: n for c, n in nfiles.items() if n < len(files)}
    return mixed, partial


# ------------------------------------------------------------------ helpers
def run(con, sql, what=""):
    t = time.time()
    try:
        return con.execute(sql).fetchall()
    finally:
        dtm = time.time() - t
        if dtm > 60:
            log(f"    slow query {dtm:.0f}s {what}")


def safe_run(con, sql, what=""):
    try:
        return run(con, sql, what), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {str(e)[:400]}"


def pull_expr():
    return ("regexp_replace(regexp_replace(regexp_extract(__file,'([^/]+)$',1),'\\.(jsonl|csv|parquet|json)(\\.gz)?$',''),"
            "'20[0-9][0-9]-W[0-9][0-9]','<W>')")


def fweek_expr():
    return "regexp_extract(__file,'(20[0-9][0-9]-W[0-9][0-9])',1)"


def date_expr(col, kind):
    c = qi(col)
    if kind == "date":
        return f"CAST({c} AS TIMESTAMP)"
    if kind == "str":
        return f"try_cast({c} AS TIMESTAMP)"
    if kind == "epoch_s":
        return f"to_timestamp(CAST({c} AS DOUBLE))"
    if kind == "epoch_ms":
        return f"epoch_ms(CAST({c} AS BIGINT))"
    if kind == "weekstr":
        return None
    raise ValueError(kind)


class ReadError(Exception):
    pass


def pick(vals, n=5):
    out = []
    for v in vals:
        if v is None:
            continue
        try:
            if v != v:  # NaN / NaT
                continue
        except Exception:  # noqa: BLE001
            pass
        if str(v) in ("<NA>", "NaT", "nan"):
            continue
        if v not in out:
            out.append(v)
        if len(out) >= n:
            break
    return out


def show(v):
    if isinstance(v, float):
        return fmt_num(v)
    s = str(v)
    return s if len(s) <= 40 else s[:37] + "..."


# ------------------------------------------------------------------ main profiler
def profile_table(con, src, view_sql, files, sid, title_suffix="", out_stem=None, extra_notes=None,
                  source_meta=None):
    out_stem = out_stem or sid
    notes = list(extra_notes or [])
    t0 = time.time()
    try:
        con.execute(f"CREATE OR REPLACE VIEW vfull AS SELECT * FROM {view_sql}")
        desc = con.execute("DESCRIBE vfull").fetchall()
        cols = [(r[0], r[1]) for r in desc if r[0] != "__file"]
        has_file = any(r[0] == "__file" for r in desc)
        ncol = len(cols)
        full_rows = None if SAMPLE_MOD else run(con, "SELECT count(*) FROM vfull", "count full")[0][0]
        sample_info = None
        if SAMPLE_MOD:
            # one scan: narrow table with only date-like, PC-like columns and the file name -> full-data rows / weeks / PCs
            keep = [c for c, t in cols if type_group(t) == "date"
                    or (t.upper().startswith("VARCHAR") and (DATE_NAME_RX.search(c) or PC_RX.search(c)))]
            if os.environ.get("STEP0_NARROW_MIN") == "1":
                # smallest possible full-data side table: first PC column + typed date columns, no file name (disk is tight)
                pcs_ = [c for c in keep if PC_RX.search(c) and c not in [x for x, t in cols if type_group(t) == "date"]][:1]
                keep = pcs_ + [c for c, t in cols if type_group(t) == "date"][:2]
                NARROW["min"] = True
                notes.append("full-data side table kept only the PC column and the first date columns (disk limit): no per-file-name breakdown for this source")
            sel_n = ", ".join(qi(c) for c in keep + (["__file"] if (has_file and not NARROW.get("min")) else []))
            if os.environ.get("STEP0_NO_NARROW") == "1":
                # no side table at all (disk): full-data counts / weeks are computed by scanning the files directly
                full_rows = run(con, "SELECT count(*) FROM vfull", "count full")[0][0]
                NCOLS.clear()
                NCOLS.update(c for c, _ in cols)
                NARROW["min"] = True
                NARROW["none"] = True
                notes.append("no full-data side table (disk limit): row count and weekly counts come from direct scans of the files; no per-file-name breakdown")
            else:
                con.execute(f"CREATE OR REPLACE TABLE n AS SELECT {sel_n} FROM vfull")
                full_rows = run(con, "SELECT count(*) FROM n", "count n")[0][0]
                NCOLS.clear()
                NCOLS.update(keep)
            names = [c for c, t in cols if t.upper().startswith("VARCHAR")]
            pref = [n for n in ("computer_name", "hostname", "host", "pc_key", "device_name", "computer_id") if n in names]
            pcname = pref[0] if pref else next((n for n in names if PC_RX.search(n)), None)
            if pcname:
                sl = salt()
                cond = f"hash({ql(sl)} || lower(trim(split_part({qi(pcname)},'.',1)))) % {SAMPLE_MOD} = 0"
                con.execute(f"CREATE OR REPLACE TABLE s AS SELECT * FROM vfull WHERE {cond}")
                sample_info = f"PC sample: rows of every PC whose hashed normalised `{pcname}` falls in 1 of {SAMPLE_MOD} buckets (all weeks kept)"
            else:
                con.execute(f"CREATE OR REPLACE TABLE s AS SELECT * FROM vfull USING SAMPLE {100 / SAMPLE_MOD} PERCENT (bernoulli, 42)")
                sample_info = f"row sample: Bernoulli {100 / SAMPLE_MOD:.1f}% of rows (no PC column found)"
            con.execute("CREATE OR REPLACE VIEW v AS SELECT * FROM s")
            notes.append("SAMPLE PROFILE - " + sample_info + ". Row count, date range, rows per week and distinct PCs per week are from the FULL data; "
                         "everything else (columns, distinct counts, keys, duplicates) is from the sample.")
        elif os.environ.get("STEP0_MATERIALIZE") == "1":
            # one scan into a compressed on-disk table (deleted at exit); every later pass reads the native table
            check_disk()
            textc = [c for c, t in cols if t.upper().startswith("VARCHAR") and TEXT_NAME_RX.search(c)]
            if textc:
                th = hash_expr_sql([qi(c) for c in textc])
                con.execute(f"CREATE OR REPLACE TABLE m AS SELECT * EXCLUDE ({', '.join(qi(c) for c in textc)}), {th} AS __text_hash FROM vfull")
            else:
                con.execute("CREATE OR REPLACE TABLE m AS SELECT * FROM vfull")
            con.execute("CREATE OR REPLACE VIEW v AS SELECT * FROM m")
            if textc:
                text_cols_full = [(c, t) for c, t in cols if c in textc]
                cols = [(c, t) for c, t in cols if c not in textc] + [("__text_hash", "UBIGINT")]
                ncol = len(cols)
            notes.append("source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan")
        else:
            con.execute("CREATE OR REPLACE VIEW v AS SELECT * FROM vfull")
        rows = run(con, "SELECT count(*) FROM v", "count")[0][0]
        if full_rows is None:
            full_rows = rows
    except Exception as e:  # noqa: BLE001
        raise ReadError(f"{type(e).__name__}: {str(e)[:500]}")
    DV = ("vfull" if NARROW.get("none") else "n") if SAMPLE_MOD else "v"
    text_cols_full = locals().get("text_cols_full", [])
    log(f"  {sid}: {full_rows:,} rows ({rows:,} profiled), {ncol} cols")

    info = {c: {"name": c, "type": t, "grp": type_group(t)} for c, t in cols}

    # ---- pass 1: nulls / blanks / lengths / numeric + date ranges
    def p1_select(idx, c, t):
        q = qi(c)
        g = info[c]["grp"]
        k = f"c{idx}"
        sel = [f"count({q}) AS {k}_nn"]
        if g == "str":
            sel += [f"count(*) FILTER (WHERE {q} IS NOT NULL AND trim({q})='') AS {k}_blank",
                    f"min(length({q})) AS {k}_lmin", f"avg(length({q})) AS {k}_lavg",
                    f"approx_quantile(length({q}),0.5) AS {k}_lmed", f"max(length({q})) AS {k}_lmax"]
        elif g == "list":
            sel += [f"count(*) FILTER (WHERE len({q})=0) AS {k}_blank", f"min(len({q})) AS {k}_lmin",
                    f"avg(len({q})) AS {k}_lavg", f"approx_quantile(len({q}),0.5) AS {k}_lmed",
                    f"max(len({q})) AS {k}_lmax"]
        elif g == "num":
            sel += [f"min({q}) AS {k}_min", f"max({q}) AS {k}_max", f"avg(CAST({q} AS DOUBLE)) AS {k}_avg",
                    f"count(*) FILTER (WHERE {q}<0) AS {k}_neg", f"count(*) FILTER (WHERE {q}=0) AS {k}_zero"]
            if t.upper() in ("FLOAT", "DOUBLE", "REAL"):
                sel += [f"count(*) FILTER (WHERE isnan({q})) AS {k}_nan",
                        f"count(*) FILTER (WHERE isinf({q})) AS {k}_inf"]
        elif g == "date":
            sel += [f"min({q}) AS {k}_min", f"max({q}) AS {k}_max",
                    f"count(*) FILTER (WHERE CAST({q} AS TIMESTAMP) > TIMESTAMP {ql(str(TODAY) + ' 23:59:59')}) AS {k}_future",
                    f"count(*) FILTER (WHERE CAST({q} AS TIMESTAMP) < TIMESTAMP '2000-01-01') AS {k}_ancient"]
        elif g == "bool":
            sel += [f"count(*) FILTER (WHERE {q}) AS {k}_true"]
        return sel

    def absorb(res_row, sel, part):
        d = dict(zip([x.rsplit(" AS ", 1)[-1] for x in sel], res_row))
        for idx, c, t in part:
            k = f"c{idx}"
            I = info[c]
            I["nn"] = d.get(f"{k}_nn")
            for f in ("blank", "lmin", "lavg", "lmed", "lmax", "min", "max", "avg", "neg", "zero", "nan", "inf",
                      "future", "ancient", "true"):
                if f"{k}_{f}" in d:
                    I[f] = d[f"{k}_{f}"]

    CH = 40
    indexed = [(i, c, t) for i, (c, t) in enumerate(cols)]
    for i in range(0, ncol, CH):
        part = indexed[i:i + CH]
        sel = [x for idx, c, t in part for x in p1_select(idx, c, t)]
        res, err = safe_run(con, "SELECT " + ",".join(sel) + " FROM v", f"pass1 chunk {i}")
        if not err:
            absorb(res[0], sel, part)
            continue
        notes.append(f"pass-1 chunk error (retried per column): {err}")
        for idx, c, t in part:
            s1 = p1_select(idx, c, t)
            r2, e2 = safe_run(con, "SELECT " + ",".join(s1) + " FROM v")
            if e2:
                info[c]["pass1_error"] = e2
                info[c]["nn"] = None
                notes.append(f"column `{c}` could not be summarised: {e2}")
            else:
                absorb(r2[0], s1, [(idx, c, t)])

    # ---- sample (for samples, date-likeness, mixed text, copy detection)
    sample = None
    try:
        sel = ", ".join(qi(c) for c, _ in cols)
        # reservoir sample reads everything once
        sdf = con.execute(f"SELECT {sel} FROM v USING SAMPLE reservoir({SAMPLE_ROWS} ROWS) REPEATABLE (7)").fetchdf()
        sample = sdf
    except Exception as e:  # noqa: BLE001
        notes.append(f"sample query failed: {type(e).__name__}: {str(e)[:300]}")

    # ---- classify columns (needs lengths); date-likeness for strings
    DATE_RX = re.compile(r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?)?")
    WEEK_RX = re.compile(r"^\d{4}-W\d{2}$")
    for c, t in cols:
        I = info[c]
        g = I["grp"]
        I["rows"] = rows
        nn = I.get("nn", 0) or 0
        I["null_share"] = (rows - nn) / rows if rows else 0
        blank = I.get("blank", 0) if g in ("str",) else 0
        I["blank_share"] = (blank or 0) / rows if rows else 0
        I["empty_share"] = I["null_share"] + I["blank_share"]
        I["idlike_name"] = bool(ID_NAME_RX.search(c))
        I["strict_id"] = bool(STRICT_ID_RX.search(c))
        I["pc_role"] = bool(PC_RX.search(c))
        I["ticket_role"] = bool(TICKET_RX.search(c))
        I["user_role"] = bool(USER_RX.search(c))
        I["text_name"] = bool(TEXT_NAME_RX.search(c))
        I["date_kind"] = None
        I["numeric_text"] = None
        if g == "date":
            I["date_kind"] = "date"
        if g == "str" and sample is not None and c in sample:
            vals = [x for x in sample[c].tolist() if isinstance(x, str) and x.strip() != ""]
            if vals:
                if sum(1 for x in vals if WEEK_RX.match(x)) / len(vals) >= 0.95:
                    I["date_kind"] = "weekstr"
                elif sum(1 for x in vals if DATE_RX.match(x)) / len(vals) >= 0.95 and not I["text_name"]:
                    I["date_kind"] = "str"
                else:
                    def isnum(x):
                        try:
                            float(x)
                            return True
                        except Exception:  # noqa: BLE001
                            return False
                    share = sum(1 for x in vals if isnum(x)) / len(vals)
                    I["numeric_text"] = round(share, 4)
        if g == "num" and I.get("min") is not None and DATE_NAME_RX.search(c) and not I["idlike_name"]:
            try:
                mn, mx = float(I["min"]), float(I["max"])
                if 9e8 <= mn and mx <= 4.2e9:
                    I["date_kind"] = "epoch_s"
                elif 9e11 <= mn and mx <= 4.2e12:
                    I["date_kind"] = "epoch_ms"
            except Exception:  # noqa: BLE001
                pass

    # ---- pass 2: distinct counts
    hold = rows
    chunk = 20 if hold <= 5_000_000 else (4 if hold <= 50_000_000 else 2)
    if ncol > 60:
        chunk = min(chunk, 8)
    dcols = cols
    if LITE:
        dcols = [(c, t) for c, t in cols if ID_NAME_RX.search(c) or DATE_NAME_RX.search(c) or PC_RX.search(c)]
        for c, t in cols:
            if (c, t) not in dcols:
                info[c]["distinct"] = None
                info[c]["distinct_method"] = "not computed (light profile)"
        notes.append("LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.")
        chunk = 6
    for i in range(0, len(dcols), chunk):
        part = dcols[i:i + chunk]
        sel = []
        for c, t in part:
            I = info[c]
            q = qi(c)
            k = f"c{cols.index((c, t))}"
            if I["grp"] == "str" and (I.get("lavg") or 0) > 40:
                sel.append(f"count(DISTINCT hash({q})) AS {k}_d")
                I["distinct_method"] = "exact (64-bit hash)"
            else:
                sel.append(f"count(DISTINCT {q}) AS {k}_d")
                I["distinct_method"] = "exact"
        res, err = safe_run(con, "SELECT " + ",".join(sel) + " FROM v", f"distinct chunk {i}")
        if not err:
            for (c, t), val in zip(part, res[0]):
                info[c]["distinct"] = val
            continue
        notes.append(f"distinct chunk error ({[c for c, _ in part]}): {err}")
        for c, t in part:
            q = qi(c)
            r2, e2 = safe_run(con, f"SELECT count(DISTINCT {q}) FROM v")
            if e2:
                r3, e3 = safe_run(con, f"SELECT approx_count_distinct({q}) FROM v")
                if e3:
                    info[c]["distinct"] = None
                    info[c]["distinct_method"] = f"FAILED: {e3}"
                else:
                    info[c]["distinct"] = r3[0][0]
                    info[c]["distinct_method"] = f"approx (HLL) because exact failed: {e2[:120]}"
            else:
                info[c]["distinct"] = r2[0][0]
                info[c]["distinct_method"] = "exact"

    # ---- finalize classification, hide rules
    for c, t in cols:
        I = info[c]
        g = I["grp"]
        d = I.get("distinct")
        lavg = I.get("lavg") or 0
        lmax = I.get("lmax") or 0
        I["text_like"] = bool(g == "str" and (I["text_name"] or lavg > 40 or lmax > 300))
        idv = False
        if g == "str" and d is not None and d >= 1000 and 4 <= lavg <= 40 and not I["text_like"] and rows:
            idv = True  # high-cardinality short token -> identifier-like by value
        I["id_by_value"] = idv
        weak_ok = I["idlike_name"] and d is not None and d <= 30 and rows >= 1000 and (
            (not I["strict_id"]) or g in ("num", "bool", "date"))
        id_like = (I["idlike_name"] and not weak_ok and g in ("str", "num", "list", "other", "nested", "json")) or idv
        I["id_like"] = bool(id_like)
        name_hide = bool(NAME_RX.search(c)) and (d is None or d > 30)
        if g in ("nested", "json"):
            I["show"] = "type_only"
        elif I["text_like"]:
            I["show"] = "length_only"
        elif I["id_like"] or name_hide or (I["user_role"] and not (g in ("num", "bool", "date") and (d or 99) <= 30)):
            I["show"] = "hidden_id"
        elif g == "list":
            I["show"] = "length_only"
        elif g == "str":
            if d is not None and d <= 30:
                I["show"] = "top_values"
            elif d is not None and d <= 300 and SAFE_CAT_RX.search(c):
                I["show"] = "sample"
            elif I.get("numeric_text") is not None and I["numeric_text"] >= 0.99:
                I["show"] = "sample"
            elif I["date_kind"] in ("str", "weekstr"):
                I["show"] = "sample"
            else:
                I["show"] = "hidden_hicard"
        else:
            I["show"] = "sample"

    # value-pattern check (tickets, e-mail, 32-hex reference ids, key-like ids) on the sample, then *_dv inheritance
    if sample is not None:
        for c, t in cols:
            I = info[c]
            if I["show"] in ("top_values", "sample") and I["grp"] == "str" and c in sample:
                vals = [x for x in sample[c].tolist() if isinstance(x, str) and x.strip()]
                if vals and sum(1 for x in vals if VALUE_PII_RX.search(x.strip())) / len(vals) >= 0.2:
                    I["show"] = "hidden_id"
                    I["id_like"] = True
                    I["hidden_reason"] = "values look like ticket numbers / e-mail / reference ids"
    changed = True
    while changed:
        changed = False
        for c, t in cols:
            I = info[c]
            if c.endswith("_dv") and I["show"] in ("top_values", "sample") and c[:-3] in info and info[c[:-3]]["show"] == "hidden_id":
                I["show"] = "hidden_id"
                I["hidden_reason"] = "display copy of a hidden identifier column"
                changed = True

    # ---- top values for low-cardinality strings / bools
    for c, t in cols:
        I = info[c]
        if I["show"] == "top_values":
            r, e = safe_run(con, f"SELECT {qi(c)}, count(*) n FROM v WHERE {qi(c)} IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5")
            if not e:
                I["samples"] = [f"{show(a)} ({b:,})" for a, b in r]
        elif I["show"] == "sample" and sample is not None and c in sample:
            I["samples"] = [show(x) for x in pick(sample[c].tolist())]
        if I["grp"] == "bool" and "true" in I:
            I["samples"] = [f"true={I['true']:,}", f"false={(I.get('nn') or 0) - I['true']:,}"]

    # ---- roles + primary date column
    date_cols = [c for c, _ in cols if info[c]["date_kind"]]
    # keep date columns that have values
    date_cols = [c for c in date_cols if (info[c].get("nn") or 0) > 0]
    pc_cols = sorted([c for c, _ in cols if info[c]["id_like"] and info[c]["pc_role"] and info[c]["grp"] in ("str", "num")],
                     key=lambda c: (-(info[c].get("distinct") or 0)))
    tk_cols = sorted([c for c, _ in cols if info[c]["id_like"] and info[c]["ticket_role"] and info[c]["grp"] in ("str", "num")],
                     key=lambda c: (-(info[c].get("distinct") or 0)))
    # prefer the PC column with a name that is exactly a host/computer name
    pref_pc = [c for c in pc_cols if re.fullmatch(r"(computer_name|hostname|host|pc_key|device_name)", c)]
    pc_cols = pref_pc + [c for c in pc_cols if c not in pref_pc]
    pref_tk = [c for c in tk_cols if c == "number"]
    tk_cols = pref_tk + [c for c in tk_cols if c not in pref_tk]
    other_id = [c for c, _ in cols if info[c]["id_like"] and c not in pc_cols and c not in tk_cols
                and info[c]["grp"] in ("str", "num") and not info[c]["user_role"]]

    def date_rank(c):
        nm = c.lower()
        pref = PRIMARY_DATE_PREF.index(nm) if nm in PRIMARY_DATE_PREF else 99
        return (pref, -(info[c].get("nn") or 0), c)
    date_cols.sort(key=date_rank)
    primary_date = date_cols[0] if date_cols else None

    # ---- date columns: rows per ISO week
    weeks_out = []
    date_summ = {}
    pc1 = pc_cols[0] if pc_cols else None
    tk1 = tk_cols[0] if tk_cols else None
    # all non-primary date columns in ONE scan (one row per column per source row, then grouped by column and ISO week)
    batch_res = {}
    others = [c for c in date_cols if c != primary_date and info[c]["date_kind"] != "weekstr"
              and (not SAMPLE_MOD or c in NCOLS)]
    if len(others) > 1:
        structs = ",".join(f"{{'c': {ql(c)}, 'd': {date_expr(c, info[c]['date_kind'])}}}" for c in others)
        bres, berr = safe_run(con, f"SELECT u.c, strftime(u.d,'%G-W%V') AS wk, count(*) AS n, count(DISTINCT CAST(u.d AS DATE)) AS days, "
                                   f"min(u.d) AS mn, max(u.d) AS mx FROM (SELECT unnest([{structs}]) AS u FROM {DV}) "
                                   f"WHERE u.d IS NOT NULL GROUP BY 1, 2 ORDER BY 1, 2", "weeks batch")
        if berr:
            notes.append(f"batched week query failed, falling back to one scan per date column: {berr}")
        else:
            for row in bres:
                batch_res.setdefault(row[0], []).append(row[1:])
            for c in others:
                batch_res.setdefault(c, [])
    for c in date_cols:
        I = info[c]
        kind = I["date_kind"]
        if SAMPLE_MOD and DV == "n" and c not in NCOLS:
            date_summ[c] = {"error": "not kept in the full-data side table (disk limit); no weekly counts for this column"}
            continue
        if kind == "weekstr":
            wk = qi(c)
            where = f"regexp_matches({qi(c)}, '^[0-9]{{4}}-W[0-9]{{2}}$')"
            first_last = f"min({qi(c)}), max({qi(c)})"
            sel = f"{wk} AS wk, count(*) AS n, NULL AS days, min({qi(c)}) AS mn, max({qi(c)}) AS mx"
        else:
            de = date_expr(c, kind)
            where = f"{de} IS NOT NULL"
            sel = (f"strftime({de},'%G-W%V') AS wk, count(*) AS n, count(DISTINCT CAST({de} AS DATE)) AS days, "
                   f"min({de}) AS mn, max({de}) AS mx")
        ok_pc = pc1 and (not SAMPLE_MOD or pc1 in NCOLS)
        ok_tk = tk1 and (not SAMPLE_MOD or tk1 in NCOLS)
        if c == primary_date:
            if ok_pc:
                sel += f", count(DISTINCT {qi(pc1)}) AS pcs"
            if ok_tk:
                sel += f", count(DISTINCT {qi(tk1)}) AS tks"
        if c in batch_res:
            res, err = batch_res[c], None
        else:
            res, err = safe_run(con, f"SELECT {sel} FROM {DV} WHERE {where} GROUP BY 1 ORDER BY 1", f"weeks {c}")
        if err:
            date_summ[c] = {"error": err}
            continue
        names = ["wk", "n", "days", "mn", "mx"] + (["pcs"] if c == primary_date and ok_pc else []) + \
                (["tks"] if c == primary_date and ok_tk else [])
        rr = [dict(zip(names, r)) for r in res]
        if not rr:
            date_summ[c] = {"error": "no parseable values"}
            continue
        if kind == "weekstr":
            first, last = min(r["mn"] for r in rr), max(r["mx"] for r in rr)
            fd = dt.datetime.strptime(first + "-1", "%G-W%V-%u").date()
            ld = dt.datetime.strptime(last + "-1", "%G-W%V-%u").date()
            allw = week_range(fd, ld)
        else:
            first = min(r["mn"] for r in rr)
            last = max(r["mx"] for r in rr)
            allw = week_range(first.date(), last.date())
        have = {r["wk"]: r for r in rr}
        missing = [w for w in allw if w not in have]
        ns = sorted(r["n"] for r in rr)
        parsed = sum(r["n"] for r in rr)
        date_summ[c] = {
            "first": str(first), "last": str(last), "weeks_total": len(allw), "weeks_with_rows": len(have),
            "missing_weeks": missing, "rows_parsed": parsed, "rows_nonnull": parsed if SAMPLE_MOD else I.get("nn"),
            "unparsed": None if SAMPLE_MOD else (I.get("nn") or 0) - (I.get("blank") or 0) - parsed, "blank_strings": I.get("blank") or 0, "min_rows_week": ns[0], "median_rows_week": ns[len(ns) // 2],
            "max_rows_week": ns[-1], "kind": kind, "is_primary": c == primary_date,
        }
        for w in allw:
            r = have.get(w)
            weeks_out.append({"date_col": c, "is_primary": c == primary_date, "iso_week": w,
                              "rows": r["n"] if r else 0, "days_present": (r["days"] if r else 0) if kind != "weekstr" else "",
                              "distinct_pc": (r.get("pcs") if r else 0) if (c == primary_date and ok_pc) else "",
                              "distinct_ticket": (r.get("tks") if r else 0) if (c == primary_date and ok_tk) else ""})

    # ---- file-pull breakdown + week-of-file vs week-of-data
    pulls = None
    off_week = None
    if has_file and len(files) > 1 and not NARROW.get("min"):
        sel = f"{pull_expr()} AS pull, count(*) AS n, count(DISTINCT __file) AS nf"
        if primary_date and info[primary_date]["date_kind"] not in ("weekstr", None):
            de = date_expr(primary_date, info[primary_date]["date_kind"])
            sel += f", min({de}) AS mn, max({de}) AS mx"
        pulls_pc = bool(pc1 and (not SAMPLE_MOD or pc1 in NCOLS))
        if pulls_pc:
            sel += f", count(DISTINCT {qi(pc1)}) AS pcs"
        res, err = safe_run(con, f"SELECT {sel} FROM {DV} GROUP BY 1 ORDER BY 2 DESC", "pulls")
        if err:
            notes.append(f"pull breakdown failed: {err}")
        else:
            names = ["pull", "rows", "files"] + (["first", "last"] if primary_date and info[primary_date]["date_kind"] not in ("weekstr", None) else []) + (["distinct_pc"] if pulls_pc else [])
            pulls = [dict(zip(names, r)) for r in res]
        if primary_date and info[primary_date]["date_kind"] not in ("weekstr", None) and re.search(r"20\d\d-W\d\d", " ".join(files[:3])):
            de = date_expr(primary_date, info[primary_date]["date_kind"])
            res, err = safe_run(con, f"SELECT count(*) FILTER (WHERE strftime({de},'%G-W%V') <> {fweek_expr()} AND {fweek_expr()} <> '') AS off, "
                                     f"count(*) FILTER (WHERE {fweek_expr()} <> '') AS withweek FROM {DV} WHERE {de} IS NOT NULL", "offweek")
            if not err:
                off_week = {"rows_off_file_week": res[0][0], "rows_with_file_week": res[0][1]}

    # ---- keys and duplicates
    key_tests = []
    one_row = None
    if rows:
        # unique single columns
        uniq = [c for c, _ in cols if rows > 0 and info[c].get("distinct") == rows and (info[c].get("nn") == rows)
                and info[c]["grp"] not in ("nested", "json", "list")]
        for c in uniq:
            key_tests.append({"key": c, "rows_tested": rows, "distinct": rows, "surplus": 0, "unique": True, "how": "from column stats"})
        idc = (pc_cols[:2] + tk_cols[:2] + other_id[:2])[:4]
        dts = date_cols[:2]
        if LITE:
            idc, dts, uniq = (pc_cols[:1] + tk_cols[:1])[:1], date_cols[:1], []
        h_expr = hash_expr_sql([qi(c) for c, _ in cols]) if (cols and not LITE) else None
        best = None
        tests = []
        for a in ([] if uniq else idc):
            tests.append((a,))
            for d in dts:
                tests.append((a, d))
        for tk in tests:
            if len(tk) == 1:
                if LITE:
                    continue
                c = tk[0]
                nn = info[c].get("nn") or 0
                dist = info[c].get("distinct")
                if dist is None:
                    continue
                key_tests.append({"key": c, "rows_tested": nn, "distinct": dist, "surplus": nn - dist, "unique": nn == dist, "how": "from column stats"})
                continue
            a, d = tk
            kd = info[d]["date_kind"]
            de = date_expr(d, kd) if kd != "weekstr" else qi(d)
            dexpr = f"CAST({de} AS DATE)" if kd != "weekstr" else de
            r, e = safe_run(con, f"SELECT count(*), count(DISTINCT ({qi(a)}, {dexpr})) FROM v WHERE {qi(a)} IS NOT NULL AND {de} IS NOT NULL", f"key {a},{d}")
            if e:
                key_tests.append({"key": f"{a} + {d} (day)", "error": e})
                continue
            n, dist = r[0]
            kt = {"key": f"{a} + {d} (day)", "rows_tested": n, "distinct": dist, "surplus": n - dist, "unique": n == dist, "how": "SQL count(distinct)"}
            key_tests.append(kt)
            if best is None or kt["surplus"] < best[1]["surplus"] or (kt["surplus"] == best[1]["surplus"] and kt["rows_tested"] > best[1]["rows_tested"]):
                best = ((a, d), kt)
        # extend the best (id,date) key with one more column if it is not unique
        if best and not best[1]["unique"] and not LITE:
            a, d = best[0]
            kd = info[d]["date_kind"]
            de = date_expr(d, kd) if kd != "weekstr" else qi(d)
            dexpr = f"CAST({de} AS DATE)" if kd != "weekstr" else de
            cands = []
            for c, t in cols:
                I = info[c]
                if c in (a, d) or I["grp"] not in ("str", "num", "bool", "date") or I["text_like"]:
                    continue
                if t.upper() in ("FLOAT", "DOUBLE", "REAL"):
                    continue
                dd = I.get("distinct") or 0
                if dd < 2 or dd > min(2_000_000, rows):
                    continue
                if I["date_kind"] and c in date_cols:
                    pass
                cands.append(c)
            cands.sort(key=lambda c: (0 if re.search(r"(name|id|type|index|adapter|process|app|drive|event|code|category|key|class|interface|ssid|source|slot)", c, re.I) else 1, info[c]["distinct"]))
            for x in cands[:int(os.environ.get('STEP0_KEY_EXT', '8'))]:
                r, e = safe_run(con, f"SELECT count(*), count(DISTINCT ({qi(a)}, {dexpr}, {qi(x)})) FROM v WHERE {qi(a)} IS NOT NULL AND {de} IS NOT NULL", f"key3 {x}")
                if e:
                    continue
                n, dist = r[0]
                key_tests.append({"key": f"{a} + {d} (day) + {x}", "rows_tested": n, "distinct": dist, "surplus": n - dist, "unique": n == dist, "how": "SQL count(distinct)"})
        # exact duplicate rows
        dup = None
        if h_expr:
            parts = 1 if rows <= 40_000_000 else int(math.ceil(rows / 40_000_000))
            tot = 0
            err = None
            for p in range(parts):
                w = f"WHERE {h_expr} % {parts} = {p}" if parts > 1 else ""
                r, e = safe_run(con, f"SELECT count(*), count(DISTINCT {h_expr}) FROM v {w}", f"dups part {p}")
                if e:
                    err = e
                    break
                tot += r[0][0] - r[0][1]
            dup = {"exact_duplicate_surplus_rows": tot} if not err else {"error": err}
            dup["method"] = "count(*) - count(distinct hash(all columns)), 64-bit hash"
        else:
            dup = {"error": "not computed in the light profile" if LITE else "no columns"}
        # duplicates on the best (id, date) key, split by pull
        keydup = None
        if best and not best[1]["unique"] and h_expr:
            a, d = best[0]
            kd = info[d]["date_kind"]
            de = date_expr(d, kd) if kd != "weekstr" else qi(d)
            dexpr = f"CAST({de} AS DATE)" if kd != "weekstr" else de
            parts = 1 if rows <= 30_000_000 else int(math.ceil(rows / 30_000_000))
            agg = {"groups_with_dups": 0, "surplus_rows": 0, "groups_over_multiple_pulls": 0, "groups_with_conflicting_values": 0, "groups_identical_copies": 0}
            err = None
            pe = pull_expr() if has_file and len(files) > 1 else "'x'"
            for p in range(parts):
                w = f"AND hash({qi(a)}) % {parts} = {p}" if parts > 1 else ""
                sql = (f"SELECT count(*), coalesce(sum(n-1),0), count(*) FILTER (WHERE np>1), count(*) FILTER (WHERE nh>1), count(*) FILTER (WHERE nh=1) FROM ("
                       f"SELECT count(*) n, count(DISTINCT {pe}) np, count(DISTINCT {h_expr}) nh FROM v WHERE {qi(a)} IS NOT NULL AND {de} IS NOT NULL {w} "
                       f"GROUP BY {qi(a)}, {dexpr} HAVING count(*)>1)")
                r, e = safe_run(con, sql, f"keydups part {p}")
                if e:
                    err = e
                    break
                for kname, v in zip(agg.keys(), r[0]):
                    agg[kname] += v or 0
            keydup = {"key": f"{a} + {d} (day)", **agg} if not err else {"key": f"{a} + {d} (day)", "error": err}
        # verdict
        uniq_pair = [k for k in key_tests if k.get("unique") and "+" in k["key"] and k.get("rows_tested") == rows]
        uniq_single = [k for k in key_tests if k.get("unique") and "+" not in k["key"] and k.get("rows_tested") == rows and rows > 0]
        if uniq_single:
            one_row = f"one row per `{uniq_single[0]['key']}` (distinct = rows = {rows:,}, no nulls)"
        elif uniq_pair:
            one_row = f"one row per {uniq_pair[0]['key']} (all {rows:,} rows distinct on this key)"
        else:
            cand = [k for k in key_tests if "surplus" in k and k.get("rows_tested")]
            if cand:
                b = min(cand, key=lambda k: (k["surplus"] / max(k["rows_tested"], 1)))
                one_row = (f"no tested key is unique. Closest: {b['key']} -> {b['rows_tested']:,} rows, {b['distinct']:,} distinct, "
                           f"{b['surplus']:,} surplus rows. Rows repeat on that key; one row is NOT one per this key")
            else:
                one_row = "not determined: no identifier column and no date column found, and no single column is unique"
    else:
        dup, keydup = None, None
        one_row = "no rows"

    # ---- columns that look like copies of each other (sample first, then verified on the full table)
    copies = []
    if sample is not None and len(sample) > 0 and not LITE:
        sig = {}
        for c, t in cols:
            I = info[c]
            if I["grp"] in ("nested", "json", "list") or (I.get("nn") or 0) == 0:
                continue
            try:
                key = (str(sample[c].tolist()),)
            except Exception:  # noqa: BLE001
                continue
            sig.setdefault(key, []).append(c)
        for key, cs in sig.items():
            if len(cs) > 1:
                a = cs[0]
                for b in cs[1:6]:
                    r, e = safe_run(con, f"SELECT count(*) FILTER (WHERE {qi(a)} IS DISTINCT FROM {qi(b)}) FROM v", f"copy {a},{b}")
                    if e:
                        # types may differ -> compare as text
                        r, e = safe_run(con, f"SELECT count(*) FILTER (WHERE CAST({qi(a)} AS VARCHAR) IS DISTINCT FROM CAST({qi(b)} AS VARCHAR)) FROM v")
                    if not e:
                        copies.append({"a": a, "b": b, "rows_differ": r[0][0]})

    # ---- id values -> hashed store for JOIN_MAP
    id_store = []
    try:
        check_disk()
        sl = salt()
        idb = duckdb.connect(IDS_DB)
        idb.execute("CREATE TABLE IF NOT EXISTS vals (colkey VARCHAR, h UBIGINT, hn UBIGINT, n BIGINT)")
        idb.execute("DELETE FROM vals WHERE starts_with(colkey, ?)", [f"{out_stem}::"])
        idb.close()
        con.execute(f"ATTACH {ql(IDS_DB)} AS idb")
        for c, t in cols:
            I = info[c]
            if not I["id_like"] and I["show"] not in ("hidden_id", "hidden_hicard") and not (I["user_role"] and I["grp"] in ("str", "num")):
                continue
            if I["grp"] in ("nested", "json"):
                continue
            if LITE and not (I["pc_role"] or I["ticket_role"]):
                continue
            q = qi(c)
            if I["grp"] == "list":
                valx = "CAST(u AS VARCHAR)"
                src_sql = f"(SELECT unnest({q}) AS u FROM v)"
                colx = "u"
            else:
                src_sql = f"(SELECT CAST({q} AS VARCHAR) AS u FROM v WHERE {q} IS NOT NULL)"
                colx = "u"
            norm = f"lower(trim(split_part({colx},'.',1)))"
            sql = (f"INSERT INTO idb.vals SELECT {ql(out_stem + '::' + c)}, hash({ql(sl)} || {colx}), "
                   f"hash({ql(sl)} || {norm}), count(*) FROM {src_sql} WHERE {colx} IS NOT NULL AND trim({colx}) <> '' GROUP BY {colx}")
            r, e = safe_run(con, sql, f"idstore {c}")
            if e:
                notes.append(f"id store failed for {c}: {e}")
            else:
                id_store.append(c)
        con.execute("DETACH idb")
    except Exception as e:  # noqa: BLE001
        notes.append(f"id store error: {type(e).__name__}: {str(e)[:300]}")
        try:
            con.execute("DETACH idb")
        except Exception:  # noqa: BLE001
            pass

    # ---- free-text columns that were left out of the temporary table: their own single scan (length statistics only)
    if text_cols_full:
        cols = [(c, t) for c, t in cols if c != "__text_hash"]
        info.pop("__text_hash", None)
        sel = []
        for i, (c, t) in enumerate(text_cols_full):
            q = qi(c)
            sel += [f"count({q}) AS t{i}_nn", f"count(*) FILTER (WHERE {q} IS NOT NULL AND trim({q})='') AS t{i}_blank",
                    f"min(length({q})) AS t{i}_lmin", f"avg(length({q})) AS t{i}_lavg", f"approx_quantile(length({q}),0.5) AS t{i}_lmed",
                    f"max(length({q})) AS t{i}_lmax", f"count(DISTINCT hash({q})) AS t{i}_d"]
        res, err = safe_run(con, "SELECT " + ",".join(sel) + " FROM vfull", "text columns")
        if err:
            notes.append(f"text-column scan failed: {err}")
        else:
            d = dict(zip([x.rsplit(" AS ", 1)[-1] for x in sel], res[0]))
            for i, (c, t) in enumerate(text_cols_full):
                nn = d[f"t{i}_nn"] or 0
                blank = d[f"t{i}_blank"] or 0
                info[c] = {"name": c, "type": t, "grp": "str", "rows": rows, "nn": nn, "blank": blank, "null_share": (rows - nn) / rows if rows else 0,
                           "blank_share": blank / rows if rows else 0, "empty_share": ((rows - nn) + blank) / rows if rows else 0,
                           "lmin": d[f"t{i}_lmin"], "lavg": d[f"t{i}_lavg"], "lmed": d[f"t{i}_lmed"], "lmax": d[f"t{i}_lmax"],
                           "distinct": d[f"t{i}_d"], "distinct_method": "exact (64-bit hash)", "idlike_name": False, "strict_id": False,
                           "pc_role": False, "ticket_role": False, "user_role": False, "text_name": True, "text_like": True, "id_like": False,
                           "id_by_value": False, "date_kind": None, "numeric_text": None, "show": "length_only"}
                cols.append((c, t))

    # ---- odd things
    odd = []
    for c, t in cols:
        I = info[c]
        d = I.get("distinct")
        if (I.get("nn") or 0) == 0:
            odd.append(f"`{c}`: all values empty (null)")
        elif d == 1:
            odd.append(f"`{c}`: constant column (one distinct value, {I['null_share']:.1%} null)")
        if I["grp"] == "str" and I.get("numeric_text") is not None and I["numeric_text"] >= 0.99 and not I["id_like"]:
            odd.append(f"`{c}`: stored as text but {I['numeric_text']:.1%} of sampled values are numbers")
        if I["grp"] == "str" and I["blank_share"] > 0:
            odd.append(f"`{c}`: {I['blank_share']:.1%} blank strings (not null)")
        if I["grp"] == "num":
            if (I.get("nan") or 0) > 0:
                odd.append(f"`{c}`: {I['nan']:,} NaN values")
            if (I.get("inf") or 0) > 0:
                odd.append(f"`{c}`: {I['inf']:,} infinite values")
            if (I.get("neg") or 0) > 0 and re.search(r"(pct|percent|util|count|free|uptime|score|total|size|bytes|rate)", c, re.I):
                odd.append(f"`{c}`: {I['neg']:,} negative values (min {fmt_num(I['min'])}) in a column whose name suggests it cannot be negative")
            if re.search(r"(pct|percent|util)", c, re.I) and I.get("max") is not None and float(I["max"]) > 100:
                odd.append(f"`{c}`: max {fmt_num(I['max'])} is above 100 in a percentage-named column")
        if I["grp"] == "date":
            if (I.get("future") or 0) > 0:
                odd.append(f"`{c}`: {I['future']:,} values after today ({TODAY})")
            if (I.get("ancient") or 0) > 0:
                odd.append(f"`{c}`: {I['ancient']:,} values before 2000-01-01")
    for c, s in date_summ.items():
        if "error" in s:
            odd.append(f"date column `{c}`: could not be summarised: {s['error']}")
            continue
        if s.get("unparsed"):
            odd.append(f"date column `{c}`: {s['unparsed']:,} non-blank values could not be parsed as a date")
        if s["missing_weeks"]:
            odd.append(f"date column `{c}`: {len(s['missing_weeks'])} ISO weeks between first and last have no rows")
    for cp in copies:
        if cp["rows_differ"] == 0:
            odd.append(f"`{cp['a']}` and `{cp['b']}` are identical in every row")
        else:
            odd.append(f"`{cp['a']}` and `{cp['b']}` are identical in the sample but differ in {cp['rows_differ']:,} rows")
    if off_week and off_week["rows_off_file_week"]:
        odd.append(f"{off_week['rows_off_file_week']:,} of {off_week['rows_with_file_week']:,} rows have a primary-date week different from the week in their file path")

    # ---- write outputs
    if SAMPLE_MOD and one_row:
        one_row += " [tested on the 1-in-20 PC sample]"
    stats = {"id": sid, "rows": full_rows, "profiled_rows": rows, "sample": (sample_info if SAMPLE_MOD else None), "ncols": ncol, "primary_date": primary_date, "pc_cols": pc_cols[:4], "ticket_cols": tk_cols[:4],
             "other_id_cols": other_id[:6], "date_summary": date_summ, "one_row": one_row, "key_tests": key_tests, "dup": dup,
             "keydup": keydup, "pulls": pulls, "off_week": off_week, "copies": copies, "odd": odd, "notes": notes,
             "id_stored": id_store, "seconds": round(time.time() - t0, 1)}
    write_outputs(src, sid, out_stem, files, cols, info, stats, weeks_out, source_meta, title_suffix)
    return stats


def write_outputs(src, sid, out_stem, files, cols, info, stats, weeks_out, source_meta, title_suffix):
    os.makedirs(os.path.join(DICT), exist_ok=True)
    # columns csv
    with open(os.path.join(DICT, f"{out_stem}.columns.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["column", "type", "share_null", "share_blank", "share_empty", "distinct", "distinct_method", "min", "max",
                    "len_min", "len_median", "len_max", "id_like", "text_like", "date_kind", "shown_as", "sample_values"])
        for c, t in cols:
            I = info[c]
            samples = " ; ".join(I.get("samples", [])) if I["show"] in ("sample", "top_values") else ""
            if I["show"] == "hidden_id":
                samples = f"<id: {fmt_int(I.get('distinct'))} distinct>"
            elif I["show"] == "hidden_hicard":
                samples = f"<string: {fmt_int(I.get('distinct'))} distinct>"
            elif I["show"] == "length_only":
                samples = f"<text/list: length min {fmt_num(I.get('lmin'))} / median {fmt_num(I.get('lmed'))} / max {fmt_num(I.get('lmax'))}>"
            elif I["show"] == "type_only":
                samples = "<nested>"
            show_mm = I["grp"] in ("num", "date")
            w.writerow([c, t, f"{I['null_share']:.6f}", f"{I['blank_share']:.6f}", f"{I['empty_share']:.6f}", I.get("distinct", ""),
                        I.get("distinct_method", ""), fmt_num(I.get("min")) if show_mm else "", fmt_num(I.get("max")) if show_mm else "",
                        fmt_num(I.get("lmin")), fmt_num(I.get("lmed")), fmt_num(I.get("lmax")), I["id_like"], I["text_like"],
                        I["date_kind"] or "", I["show"], samples])
    # weeks csv
    with open(os.path.join(DICT, f"{out_stem}.weeks.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date_col", "is_primary", "iso_week", "rows", "days_present", "distinct_pc", "distinct_ticket"])
        w.writeheader()
        for r in weeks_out:
            w.writerow(r)
    os.makedirs(os.path.join(WORK, "stats"), exist_ok=True)
    json.dump(stats, open(os.path.join(WORK, "stats", f"{out_stem}.json"), "w"), indent=1, default=str)

    # markdown
    m = []
    A = m.append
    A(f"# {out_stem}{title_suffix}")
    A("")
    meta = source_meta or {}
    A(f"- **Source id:** `{sid}`  | **zone:** {meta.get('zone', src['zone'])}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** {src['fmt']} ({src['ext']})")
    A(f"- **Files:** {src['n_files']:,} (total {src['bytes'] / 1e6:,.1f} MB on disk); first/last modified {dt.datetime.fromtimestamp(src['mtime_min']).date()} / {dt.datetime.fromtimestamp(src['mtime_max']).date()}")
    A(f"- **Location:** `{src['group_dir']}`" + (f" (stem `{src['stem']}`)" if src['stem'] != '*' else ''))
    A(f"- **Rows (full data):** {stats['rows']:,}  | **Columns:** {stats['ncols']}")
    if stats.get("sample"):
        A(f"- **SAMPLE:** {stats['sample']}; columns, distinct counts, keys and duplicates below are from {stats['profiled_rows']:,} sampled rows. Dates and weeks are from the full data.")
    A(f"- **Computed by:** `{SCRIPT}` (DuckDB scans over all files; run {dt.date.today()}; {stats['seconds']} s)")
    A("")
    A("## What one row is")
    A("")
    A(stats["one_row"] or "")
    A("")
    if stats["key_tests"]:
        A("| key tested | rows tested | distinct | surplus rows | unique? |")
        A("|---|---:|---:|---:|---|")
        for k in stats["key_tests"]:
            if "error" in k:
                A(f"| {md_escape(k['key'])} | error | | | {md_escape(k['error'])} |")
            else:
                A(f"| {md_escape(k['key'])} | {k['rows_tested']:,} | {k['distinct']:,} | {k['surplus']:,} | {'yes' if k['unique'] else 'no'} |")
        A("")
    A("## Duplicates")
    A("")
    d = stats["dup"]
    if d:
        if "error" in d:
            A(f"- exact duplicate rows: not computed ({d['error']})")
        else:
            A(f"- exact duplicate rows (surplus copies beyond the first): **{d['exact_duplicate_surplus_rows']:,}** ({d['method']})")
    kd = stats["keydup"]
    if kd:
        if "error" in kd:
            A(f"- duplicates on {kd['key']}: not computed ({kd['error']})")
        else:
            A(f"- duplicates on {kd['key']}: {kd['groups_with_dups']:,} keys appear more than once, {kd['surplus_rows']:,} surplus rows; "
              f"{kd['groups_identical_copies']:,} of those keys have identical copies (same values), {kd['groups_with_conflicting_values']:,} have differing values; "
              f"{kd['groups_over_multiple_pulls']:,} keys occur in more than one pull-file name")
    A("")
    A("## Dates")
    A("")
    if stats["date_summary"]:
        A("| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |")
        A("|---|---|---|---|---:|---:|---:|---:|---|---|")
        for c, s in stats["date_summary"].items():
            if "error" in s:
                A(f"| `{c}` | | | | | | | | | error: {md_escape(s['error'])} |")
                continue
            mw = s["missing_weeks"]
            mws = ", ".join(mw) if len(mw) <= 40 else ", ".join(mw[:40]) + f" ... (+{len(mw) - 40} more; full list in weeks.csv)"
            A(f"| `{c}`{' (primary)' if s['is_primary'] else ''} | {s['kind']} | {s['first']} | {s['last']} | {fmt_int(s['rows_nonnull'])} | {fmt_int(s['unparsed'])} | {s['weeks_total']} | {s['weeks_with_rows']} | {s['min_rows_week']:,} / {s['median_rows_week']:,} / {s['max_rows_week']:,} | {mws or 'none'} |")
        A("")
        A(f"Rows per ISO week for every date column: `dict/{out_stem}.weeks.csv`.")
    else:
        A("No date/time column found.")
    A("")
    if stats["pulls"]:
        A("## Pull / file-name breakdown")
        A("")
        hdr = list(stats["pulls"][0].keys())
        A("| " + " | ".join(hdr) + " |")
        A("|" + "---|" * len(hdr))
        for r in stats["pulls"][:40]:
            A("| " + " | ".join(md_escape(fmt_int(v) if isinstance(v, int) else v) for v in r.values()) + " |")
        if len(stats["pulls"]) > 40:
            A(f"... {len(stats['pulls']) - 40} more")
        A("")
    A("## Columns")
    A("")
    A("Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. "
      "Identifier-like columns show only the distinct count; free text shows length statistics only.")
    A("")
    A("| column | type | share empty (null + blank) | distinct | min .. max | values / note |")
    A("|---|---|---:|---:|---|---|")
    for c, t in cols:
        I = info[c]
        if I["show"] in ("sample", "top_values"):
            sv = " ; ".join(I.get("samples", []))
        elif I["show"] == "hidden_id":
            sv = f"<id: {fmt_int(I.get('distinct'))} distinct>"
        elif I["show"] == "hidden_hicard":
            sv = f"<string, {fmt_int(I.get('distinct'))} distinct; length {fmt_num(I.get('lmin'))}/{fmt_num(I.get('lmed'))}/{fmt_num(I.get('lmax'))}>"
        elif I["show"] == "length_only":
            sv = f"<text: length min {fmt_num(I.get('lmin'))} / median {fmt_num(I.get('lmed'))} / max {fmt_num(I.get('lmax'))}>"
        else:
            sv = "<nested>"
        mm = f"{fmt_num(I.get('min'))} .. {fmt_num(I.get('max'))}" if I["grp"] in ("num", "date") and I.get("min") is not None else ""
        A(f"| `{c}` | {md_escape(t)} | {I['empty_share']:.2%} | {fmt_int(I.get('distinct')) if I.get('distinct') is not None else 'n/a'} | {md_escape(mm)} | {md_escape(sv)} |")
    A("")
    A(f"Full table: `dict/{out_stem}.columns.csv`.")
    A("")
    A("## Anything odd")
    A("")
    if stats["odd"]:
        for o in stats["odd"][:80]:
            A(f"- {o}")
        if len(stats["odd"]) > 80:
            A(f"- ... {len(stats['odd']) - 80} more (see stats json)")
    else:
        A("- nothing flagged by the automatic checks")
    for n in stats["notes"]:
        A(f"- NOTE: {md_escape(n)}")
    if source_meta and source_meta.get("schema_variation"):
        A("")
        A("## Schema variation between files")
        A("")
        A(source_meta["schema_variation"])
    A("")
    open(os.path.join(DICT, f"{out_stem}.md"), "w").write("\n".join(m))


# ------------------------------------------------------------------ driver
def cleanup():
    for ext in ("", ".wal"):
        try:
            if WORKDB and os.path.exists(WORKDB + ext):
                os.remove(WORKDB + ext)
        except OSError:
            pass


def main():
    import atexit
    atexit.register(cleanup)
    sid = sys.argv[1]
    force = "--force" in sys.argv
    reg = {r["id"]: r for r in load_registry()}
    src = reg[sid]
    done_marker = os.path.join(WORK, "stats", f"{sid}.json")
    if os.path.exists(done_marker) and not force:
        log(f"skip {sid} (done)")
        return
    check_disk()
    con = open_con()
    files = src["files"]
    meta = {}
    if src["fmt"] == "parquet":
        try:
            mixed, partial = parquet_schema_variation(files)
            txt = []
            if mixed:
                txt.append("Columns whose arrow type differs between files: " + "; ".join(f"`{c}`: " + ", ".join(f"{t} in {n} files" for t, n in ts.items()) for c, ts in list(mixed.items())[:30]))
            if partial:
                txt.append("Columns missing from some files (present in n of %d files): " % len(files) + ", ".join(f"`{c}` ({n})" for c, n in list(partial.items())[:40]))
            meta["schema_variation"] = "\n\n".join(txt) if txt else "All files have the same column names and types."
        except Exception as e:  # noqa: BLE001
            meta["schema_variation"] = f"could not read parquet metadata: {type(e).__name__}: {str(e)[:200]}"
    variant = 1 if (os.environ.get("STEP0_FORCE_FALLBACK") == "1" and src["fmt"] == "parquet") else 0
    if variant:
        globals()["FIRST_ERR"] = "columns typed differently in different weekly files (text in some, JSON in others); read with the fallback from the start"
    while True:
        try:
            view_sql = reader_sql(src, files, variant)
            stats = profile_table(con, src, view_sql, files, sid, source_meta=meta,
                                  extra_notes=([] if variant == 0 else ["file read with the fallback reader (" + ("mixed-type columns cast to text per file" if src["fmt"] == "parquet" else "all text, bad lines skipped") + "); first error was: " + FIRST_ERR]))
            break
        except StopRun:
            raise
        except ReadError as e:
            err = str(e)
            log(f"  {sid}: READ ERROR variant {variant}: {err[:200]}")
            if variant == 0 and src["fmt"] in ("csv", "jsonl", "parquet"):
                globals()["FIRST_ERR"] = err
                variant = 1
                continue
            write_error_md(src, sid, err, "")
            return
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:500]}"
            log(f"  {sid}: PROFILE ERROR: {err}\n{traceback.format_exc()[-1200:]}")
            write_error_md(src, sid, err, traceback.format_exc())
            return
    log(f"done {sid} in {stats['seconds']}s")


def write_error_md(src, sid, err, tb):
    open(os.path.join(DICT, f"{sid}.md"), "w").write(
        f"# {sid}\n\n- zone: {src['zone']}  | format: {src['fmt']}  | files: {src['n_files']}  | {src['bytes'] / 1e6:,.1f} MB\n\n"
        f"## COULD NOT BE PROFILED\n\nExact error: `{err}`\n")
    os.makedirs(os.path.join(WORK, "stats"), exist_ok=True)
    json.dump({"id": sid, "error": err}, open(os.path.join(WORK, "stats", f"{sid}.json"), "w"))


if __name__ == "__main__":
    main()
