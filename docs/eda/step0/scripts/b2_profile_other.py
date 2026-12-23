"""Step 0 / B: dictionary entries for sources that are not plain tables: json, npy/npz, xlsx, sqlite, model files.

Usage: python -I b2_profile_other.py <source_id> [--force]
Read-only. Never unpickles anything (joblib/pkl are listed by size only). Values are never printed:
only key names, types and counts. Lists of strings under id-like keys are hashed into the scratch ids db.
Large JSON files that hold arrays of records are handed to the table profiler (b1_profile) as sub-sources.
"""
import csv
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time
import traceback
from collections import defaultdict

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402
import b1_profile as b1  # noqa: E402

SCRIPT = "scripts/b2_profile_other.py"
BIG_ARRAY = 1000          # arrays of dicts with at least this many items are profiled as tables
MAX_DEPTH = 6


def tname(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        return "list"
    if isinstance(v, dict):
        return "object"
    return type(v).__name__


class Walk:
    """Collect key-path statistics over one or many JSON documents (no values kept except hashes of id lists)."""

    def __init__(self):
        self.paths = defaultdict(lambda: {"types": defaultdict(int), "n": 0, "parents": 0, "len_min": None, "len_max": None})
        self.parent_count = defaultdict(int)
        self.arrays = []        # (path, n_items, all_dicts)
        self.idlists = defaultdict(list)   # path -> list of strings (id-like key names only)
        self.docs = 0

    def walk(self, v, path, depth, parent_path=None, sample_cap=300):
        rec = self.paths[path]
        rec["types"][tname(v)] += 1
        rec["n"] += 1
        if isinstance(v, dict) and depth < MAX_DEPTH:
            self.parent_count[path] += 1
            for k, x in v.items():
                self.walk(x, f"{path}.{k}" if path else str(k), depth + 1, path)
        elif isinstance(v, list):
            n = len(v)
            rec["len_min"] = n if rec["len_min"] is None else min(rec["len_min"], n)
            rec["len_max"] = n if rec["len_max"] is None else max(rec["len_max"], n)
            if depth < MAX_DEPTH:
                self.parent_count[path + "[]"] += 0
                sub = v if n <= sample_cap else v[:sample_cap]
                for x in sub:
                    self.walk(x, path + "[]", depth + 1, path)
                if n and all(isinstance(x, dict) for x in v[:50]):
                    self.arrays.append((path, n))
                if n >= 20 and all(isinstance(x, str) for x in v[:50]) and ID_NAME_RX.search(path.split(".")[-1] or "x") or (
                        n >= 20 and path == "" and all(isinstance(x, str) for x in v[:50])):
                    self.idlists[path].extend(x for x in v if isinstance(x, str))


def load_json_any(path):
    with open(path, "rb") as f:
        head = f.read(2).lstrip()
    try:
        with open(path) as f:
            return json.load(f), None
    except json.JSONDecodeError:
        # maybe json-lines
        out = []
        with open(path) as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                out.append(json.loads(line))
                if i > 5000:
                    break
        return out, "parsed as json-lines (first 5000 lines)"


def profile_json(src, sid):
    t0 = time.time()
    files = src["files"]
    walks = Walk()
    per_file = []
    notes = []
    sub_tables = []
    idsets = defaultdict(list)
    for f in files:
        ap = os.path.join(ROOT, f)
        size = os.path.getsize(ap)
        try:
            doc, note = load_json_any(ap)
        except Exception as e:  # noqa: BLE001
            per_file.append({"file": f, "size": size, "error": f"{type(e).__name__}: {str(e)[:200]}"})
            continue
        if note:
            notes.append(f"{os.path.basename(f)}: {note}")
        w = Walk()
        w.walk(doc, "", 0)
        top = tname(doc)
        arrays = [(p, n) for p, n in w.arrays]
        per_file.append({"file": f, "size": size, "top": top, "n_top": len(doc) if isinstance(doc, (list, dict)) else None, "arrays": arrays[:6]})
        # merge into the source-level walk
        for p, r in w.paths.items():
            m = walks.paths[p]
            for t, n in r["types"].items():
                m["types"][t] += n
            m["n"] += r["n"]
            for k in ("len_min",):
                if r[k] is not None:
                    m[k] = r[k] if m[k] is None else min(m[k], r[k])
            if r["len_max"] is not None:
                m["len_max"] = r["len_max"] if m["len_max"] is None else max(m["len_max"], r["len_max"])
        for p, n in w.arrays:
            walks.arrays.append((p, n))
        for p, vals in w.idlists.items():
            idsets[p].extend(vals)
        # large arrays of records -> table profile (only when the file is a single document)
        if len(files) <= 3:
            for p, n in sorted(set(w.arrays)):
                depth_keys = p.count(".") + (1 if p else 0)
                if n >= BIG_ARRAY and "[]" not in p and depth_keys <= 2:
                    sub_tables.append((f, p, n))
        del doc
    # id lists into the hashed store
    if idsets:
        import duckdb as _d
        sl = salt()
        idb = _d.connect(IDS_DB)
        idb.execute("CREATE TABLE IF NOT EXISTS vals (colkey VARCHAR, h UBIGINT, hn UBIGINT, n BIGINT)")
        idb.execute("DELETE FROM vals WHERE starts_with(colkey, ?)", [f"{sid}::"])
        for p, vals in idsets.items():
            import pandas as pd
            df = pd.DataFrame({"u": vals})
            idb.register("tmpdf", df)
            idb.execute(f"INSERT INTO vals SELECT {ql(sid + '::' + (p or '<root>') + '[]')}, hash({ql(sl)} || u), "
                        f"hash({ql(sl)} || lower(trim(split_part(u,'.',1)))), count(*) FROM tmpdf WHERE u IS NOT NULL AND trim(u)<>'' GROUP BY u")
            idb.unregister("tmpdf")
        idb.close()
    # table-profile big record arrays
    sub_stats = []
    for (f, p, n) in sub_tables[:4]:
        ap = os.path.join(ROOT, f)
        sub_id = f"{sid}#{p or 'root'}"
        out_stem = f"{sid}__{re.sub(r'[^A-Za-z0-9]+', '_', p or 'root')}"
        try:
            con = b1.open_con()
            accessor = f"unnest({qi(p)})" if p else "unnest(json)"
            view = (f"(SELECT r.*, {ql(f)} AS __file FROM (SELECT {accessor} AS r FROM read_json({ql(ap)}, format='auto', "
                    f"maximum_object_size=2147483647)))")
            fake = dict(src)
            fake["n_files"] = 1
            st = b1.profile_table(con, fake, view, [f], sub_id, out_stem=out_stem,
                                  title_suffix=f"  (array `{p}` inside {os.path.basename(f)})",
                                  source_meta={"zone": src["zone"]})
            sub_stats.append((out_stem, n))
        except Exception as e:  # noqa: BLE001
            notes.append(f"table profile of array `{p}` failed: {type(e).__name__}: {str(e)[:300]}")
        finally:
            try:
                con.close()
            except Exception:  # noqa: BLE001
                pass
    # write
    m = [f"# {sid}", ""]
    A = m.append
    A(f"- **Source id:** `{sid}`  | **zone:** {src['zone']}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** JSON")
    A(f"- **Files:** {src['n_files']:,} (total {src['bytes'] / 1e6:,.2f} MB); modified {dt.datetime.fromtimestamp(src['mtime_min']).date()} .. {dt.datetime.fromtimestamp(src['mtime_max']).date()}")
    A(f"- **Location:** `{src['group_dir']}`")
    A(f"- **Computed by:** `{SCRIPT}` (Python json walk; key names, types and counts only; run {dt.date.today()})")
    A("")
    A("## What one document / row is")
    A("")
    tops = defaultdict(int)
    for pf in per_file:
        tops[pf.get("top", "unreadable")] += 1
    A("Top-level types over files: " + ", ".join(f"{k}: {v}" for k, v in tops.items()))
    A("")
    big = [(pf["file"], pf["arrays"]) for pf in per_file if pf.get("arrays")]
    if sub_stats:
        A("Record arrays profiled as tables: " + ", ".join(f"`dict/{o}.md` ({n:,} items)" for o, n in sub_stats))
        A("")
    A("## Files")
    A("")
    A("| file | size MB | top-level type | items at top | arrays of objects (path: items) |")
    A("|---|---:|---|---:|---|")
    for pf in per_file[:60]:
        if "error" in pf:
            A(f"| {os.path.basename(pf['file'])} | {pf['size'] / 1e6:.3f} | unreadable | | {md_escape(pf['error'])} |")
        else:
            arr = "; ".join(f"`{p or '<root>'}`: {n:,}" for p, n in pf["arrays"]) if pf["arrays"] else ""
            A(f"| {os.path.basename(pf['file'])} | {pf['size'] / 1e6:.3f} | {pf['top']} | {fmt_int(pf['n_top'])} | {arr} |")
    if len(per_file) > 60:
        A(f"| ... {len(per_file) - 60} more files | | | | |")
    A("")
    A("## Key paths (union over files)")
    A("")
    A("`[]` = array element. Types are counts of occurrences. Values are not shown.")
    A("")
    A("| key path | occurrences | types | array length min..max | id-like name |")
    A("|---|---:|---|---|---|")
    rows_csv = []
    for p, r in sorted(walks.paths.items(), key=lambda kv: kv[0])[:400]:
        ty = ", ".join(f"{t}:{n:,}" for t, n in r["types"].items())
        idl = bool(ID_NAME_RX.search((p.split(".")[-1] if p else "")))
        ln = f"{r['len_min']}..{r['len_max']}" if r["len_min"] is not None else ""
        A(f"| `{md_escape(p or '<root>')}` | {r['n']:,} | {ty} | {ln} | {'yes' if idl else ''} |")
        rows_csv.append([p or "<root>", r["n"], ty, ln, idl])
    if len(walks.paths) > 400:
        A(f"| ... {len(walks.paths) - 400} more key paths not listed | | | | |")
    A("")
    if idsets:
        A("## Lists of strings under id-like keys (hashed into the join map, not shown)")
        A("")
        for p, vals in idsets.items():
            A(f"- `{p or '<root>'}`: {len(vals):,} entries, {len(set(vals)):,} distinct")
        A("")
    A("## Anything odd")
    A("")
    odd = []
    for p, r in walks.paths.items():
        ts = [t for t in r["types"] if t != "null"]
        if len(ts) > 1 and not (set(ts) <= {"int", "float"}):
            odd.append(f"`{p or '<root>'}`: mixed types {dict(r['types'])}")
        if "null" in r["types"] and r["types"]["null"] == r["n"] and r["n"] > 0:
            odd.append(f"`{p}`: always null")
    for pf in per_file:
        if "error" in pf:
            odd.append(f"{os.path.basename(pf['file'])} could not be read: {pf['error']}")
    for o in odd[:60]:
        A(f"- {o}")
    if not odd:
        A("- nothing flagged by the automatic checks")
    for n in notes:
        A(f"- NOTE: {md_escape(n)}")
    A("")
    open(os.path.join(DICT, f"{sid}.md"), "w").write("\n".join(m))
    with open(os.path.join(DICT, f"{sid}.columns.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["key_path", "occurrences", "types", "array_length_min_max", "id_like_name"])
        w.writerows(rows_csv)
    os.makedirs(os.path.join(WORK, "stats"), exist_ok=True)
    json.dump({"id": sid, "kind": "json", "files": len(files), "key_paths": len(walks.paths), "sub_tables": [o for o, _ in sub_stats],
               "one_row": "JSON documents; see key paths", "date_summary": {}, "seconds": round(time.time() - t0, 1)},
              open(os.path.join(WORK, "stats", f"{sid}.json"), "w"), indent=1)


def profile_npy(src, sid):
    import numpy as np
    m = [f"# {sid}", ""]
    A = m.append
    A(f"- **Source id:** `{sid}`  | **zone:** {src['zone']}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** {src['ext']}")
    A(f"- **Files:** {src['n_files']} (total {src['bytes'] / 1e6:,.2f} MB); location `{src['group_dir']}`")
    A(f"- **Computed by:** `{SCRIPT}` (numpy header read with mmap; no values shown)")
    A("")
    A("| file | dtype | shape |")
    A("|---|---|---|")
    total_rows = 0
    for f in src["files"]:
        try:
            if f.endswith(".npz"):
                z = np.load(os.path.join(ROOT, f), allow_pickle=False)
                for k in z.files:
                    a = z[k]
                    A(f"| {os.path.basename(f)}:{k} | {a.dtype} | {a.shape} |")
            else:
                a = np.load(os.path.join(ROOT, f), mmap_mode="r", allow_pickle=False)
                A(f"| {os.path.basename(f)} | {a.dtype} | {a.shape} |")
                total_rows += a.shape[0] if a.ndim else 1
        except Exception as e:  # noqa: BLE001
            A(f"| {os.path.basename(f)} | could not read | {type(e).__name__}: {md_escape(str(e)[:200])} |")
    A("")
    A("One row of an array is one vector; the file holds no key column, so it can only be joined by position/order with a companion table.")
    open(os.path.join(DICT, f"{sid}.md"), "w").write("\n".join(m))
    json.dump({"id": sid, "kind": "npy", "rows": total_rows, "one_row": "array (no key column)", "date_summary": {}},
              open(os.path.join(WORK, "stats", f"{sid}.json"), "w"))


def profile_xlsx(src, sid):
    import openpyxl
    m = [f"# {sid}", ""]
    A = m.append
    A(f"- **Source id:** `{sid}`  | **zone:** {src['zone']}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** xlsx")
    A(f"- **Files:** {src['n_files']}; location `{src['group_dir']}`")
    A(f"- **Computed by:** `{SCRIPT}` (openpyxl read-only; sheet sizes and header names; cell values not shown)")
    A("")
    total = 0
    for f in src["files"]:
        try:
            wb = openpyxl.load_workbook(os.path.join(ROOT, f), read_only=True, data_only=True)
            for ws in wb.worksheets:
                hdr = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
                names = [str(h) for h in hdr if h is not None]
                A(f"- `{os.path.basename(f)}` sheet `{ws.title}`: {ws.max_row} rows x {ws.max_column} cols; header: {', '.join(names[:40])}")
                total += max((ws.max_row or 1) - 1, 0)
        except Exception as e:  # noqa: BLE001
            A(f"- `{os.path.basename(f)}`: could not read: {type(e).__name__}: {md_escape(str(e)[:200])}")
    open(os.path.join(DICT, f"{sid}.md"), "w").write("\n".join(m))
    json.dump({"id": sid, "kind": "xlsx", "rows": total, "one_row": "spreadsheet rows", "date_summary": {}},
              open(os.path.join(WORK, "stats", f"{sid}.json"), "w"))


def profile_sqlite(src, sid):
    m = [f"# {sid}", ""]
    A = m.append
    A(f"- **Source id:** `{sid}`  | **zone:** {src['zone']}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** sqlite")
    A(f"- **Files:** {src['n_files']}; location `{src['group_dir']}`; {src['bytes'] / 1e6:,.1f} MB")
    A(f"- **Computed by:** `{SCRIPT}` (sqlite opened read-only; table names, columns and row counts only)")
    A("")
    total = 0
    for f in src["files"]:
        try:
            con = sqlite3.connect(f"file:{os.path.join(ROOT, f)}?mode=ro", uri=True)
            tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for t in tabs:
                n = con.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0]
                cols = [r[1] + ":" + r[2] for r in con.execute(f'PRAGMA table_info("{t}")')]
                A(f"- table `{t}`: {n:,} rows; columns: {', '.join(cols)}")
                total += n
            con.close()
        except Exception as e:  # noqa: BLE001
            A(f"- `{os.path.basename(f)}`: could not read: {type(e).__name__}: {md_escape(str(e)[:200])}")
    open(os.path.join(DICT, f"{sid}.md"), "w").write("\n".join(m))
    json.dump({"id": sid, "kind": "sqlite", "rows": total, "one_row": "sqlite rows", "date_summary": {}},
              open(os.path.join(WORK, "stats", f"{sid}.json"), "w"))


def profile_model(src, sid):
    m = [f"# {sid}", ""]
    A = m.append
    A(f"- **Source id:** `{sid}`  | **zone:** {src['zone']}{' (ARCHIVE/old)' if src.get('archive') else ''}  | **format:** {src['ext']} (serialized model/object)")
    A(f"- **Files:** {src['n_files']}; location `{src['group_dir']}`; {src['bytes'] / 1e6:,.1f} MB")
    A("- Not opened: pickle/joblib files can execute code when loaded, and they are model artifacts, not tables of PC or ticket data. Listed by size only.")
    A("")
    for f in src["files"]:
        A(f"- `{os.path.basename(f)}`: {os.path.getsize(os.path.join(ROOT, f)):,} bytes")
    open(os.path.join(DICT, f"{sid}.md"), "w").write("\n".join(m))
    json.dump({"id": sid, "kind": "model", "rows": None, "one_row": "not opened", "date_summary": {}},
              open(os.path.join(WORK, "stats", f"{sid}.json"), "w"))


def main():
    sid = sys.argv[1]
    force = "--force" in sys.argv
    reg = {r["id"]: r for r in load_registry()}
    src = reg[sid]
    os.makedirs(os.path.join(WORK, "stats"), exist_ok=True)
    marker = os.path.join(WORK, "stats", f"{sid}.json")
    if os.path.exists(marker) and not force:
        log(f"skip {sid} (done)")
        return
    check_disk()
    fmt = src["fmt"]
    try:
        if fmt == "json":
            profile_json(src, sid)
        elif fmt == "npy":
            profile_npy(src, sid)
        elif fmt == "xlsx":
            profile_xlsx(src, sid)
        elif fmt == "sqlite":
            profile_sqlite(src, sid)
        elif fmt == "model":
            profile_model(src, sid)
        else:
            b1.write_error_md(src, sid, f"format {fmt} has no reader", "")
    except StopRun:
        raise
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {str(e)[:500]}"
        log(f"  {sid}: ERROR {err}\n{traceback.format_exc()[-800:]}")
        b1.write_error_md(src, sid, err, "")
    log(f"done {sid}")


if __name__ == "__main__":
    main()
