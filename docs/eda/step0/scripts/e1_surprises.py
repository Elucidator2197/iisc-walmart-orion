"""Step 0 / E: SURPRISES.md and DUPLICATES.md, built only from numbers computed by the other scripts
(stats json per source, weekly tables, duplicate csvs, JOIN_MAP.csv). Nothing here reads raw data.
"""
import csv
import glob
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402


def load_stats():
    out = {}
    for f in glob.glob(os.path.join(WORK, "stats", "*.json")):
        d = json.load(open(f))
        out[d["id"]] = d
    return out


def main():
    reg = {r["id"]: r for r in load_registry()}
    st = load_stats()
    data_ids = [i for i, r in reg.items() if r["role"] == "data"]
    S = []
    A = S.append
    A("# Surprises (everything unexpected, each with the number behind it)")
    A("")
    A("Every number below comes from a script in `scripts/` (stats per source in `_work/stats/`, tables in this folder). "
      "Orion tables were profiled on a 1-in-20 PC sample (row counts, dates and weeks are full-data); tickets are full data.")
    A("")

    # 1. coverage gaps and short windows
    A("## 1. Date coverage")
    A("")
    long_rows = list(csv.DictReader(open(os.path.join(STEP0, "WEEKLY_ALL_SOURCES_LONG.csv"))))
    by_src = defaultdict(list)
    for r in long_rows:
        if r["archive_or_old"] == "False":
            by_src[r["source_id"]].append(r)
    firsts = {}
    for sid, rs in by_src.items():
        ws = sorted(x["iso_week"] for x in rs if int(x["rows"]) > 0)
        if ws:
            firsts[sid] = (ws[0], ws[-1])
    orion = {s: v for s, v in firsts.items() if "__raw__orion__" in s and "_pulls" not in s}
    tick = {s: v for s, v in firsts.items() if "tickets" in s and "ticket_links" not in s or "raw__snow" in s}
    if orion:
        from collections import Counter
        c = Counter(v[0] for v in orion.values())
        A(f"- Raw Orion tables ({len(orion)}) start in these ISO weeks: " + ", ".join(f"{w} ({n} tables)" for w, n in sorted(c.items())) + ".")
    if tick:
        A("- Ticket sources first..last ISO week: " + "; ".join(f"`{s.split('__')[-1][:34]}` {v[0]}..{v[1]}" for s, v in sorted(tick.items())) + ".")
    gaps = []
    for sid, rs in by_src.items():
        mw = [x["iso_week"] for x in rs if int(x["rows"]) == 0]
        if mw:
            gaps.append((len(mw), sid, mw))
    for n, sid, mw in sorted(gaps, reverse=True)[:15]:
        A(f"- `{sid}` has {n} ISO weeks with no rows inside its own range: {', '.join(mw[:12])}{' ...' if n > 12 else ''}.")
    A("")

    # 2. raw vs store row counts
    A("## 2. Same table in two places: row counts")
    A("")
    for sid in sorted(data_ids):
        m = re.match(r"data__store__fleet__extra__d3_[a-z_]+?__(.+)\.parquet", sid)
        if m:
            raw = f"data__raw__orion__{m.group(1)}.jsonl_gz"
            if raw in st and sid in st and "rows" in st[raw] and "rows" in st[sid]:
                a, b = st[raw]["rows"], st[sid]["rows"]
                A(f"- `{m.group(1)}`: raw {a:,} rows vs store copy {b:,} rows ({'identical' if a == b else f'difference {a - b:+,}'}).")
    tel = st.get("data__store__fleet__telemetry__W.parquet")
    raw_cr = st.get("data__raw__orion__core_readings_daily.jsonl_gz")
    if tel and raw_cr:
        A(f"- `core_readings_daily`: raw {raw_cr['rows']:,} rows vs `fleet/telemetry` {tel['rows']:,} rows.")
    A("")

    # 3. odd things per source (aggregate)
    A("## 3. Odd values found by the automatic checks (counts)")
    A("")
    kinds = defaultdict(list)
    for sid in data_ids:
        for o in st.get(sid, {}).get("odd", []):
            if "constant column" in o:
                kinds["constant column"].append(sid)
            elif "all values empty" in o:
                kinds["all-empty column"].append(sid)
            elif "after today" in o:
                kinds["dates in the future"].append((sid, o))
            elif "before 2000" in o:
                kinds["dates before 2000"].append((sid, o))
            elif "negative" in o:
                kinds["negative in non-negative column"].append((sid, o))
            elif "above 100" in o:
                kinds["percentage above 100"].append((sid, o))
            elif "identical in every row" in o:
                kinds["duplicate column"].append((sid, o))
            elif "stored as text" in o:
                kinds["numbers stored as text"].append((sid, o))
            elif "NaN" in o or "infinite" in o:
                kinds["NaN / infinite"].append((sid, o))
            elif "week different from the week in their file path" in o:
                kinds["row in a file of another week"].append((sid, o))
    for k, v in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        srcs = sorted({x if isinstance(x, str) else x[0] for x in v})
        A(f"- **{k}**: {len(v)} columns/cases in {len(srcs)} sources.")
        for x in v[:6]:
            if not isinstance(x, str):
                A(f"  - `{x[0].replace('data__', '')[:60]}`: {x[1]}")
    A("")

    # 4. read problems
    A("## 4. Things that could not be read or computed")
    A("")
    for sid in sorted(data_ids):
        d = st.get(sid, {})
        if d.get("error"):
            A(f"- `{sid}`: {d['error'][:300]}")
        for n in d.get("notes", []):
            if "fallback reader" in n or "failed" in n.lower() or "error" in n.lower():
                A(f"- `{sid}`: {n[:300]}")
    A("")
    open(os.path.join(STEP0, "SURPRISES_AUTO.md"), "w").write("\n".join(S))

    # duplicates report
    D = []
    B = D.append
    B("# Duplicates (nothing was deleted or changed)")
    B("")
    B("## A. Byte-identical files (safe candidates to delete: keep the first path of each group)")
    B("")
    fl = list(csv.DictReader(open(os.path.join(STEP0, "DUPLICATE_FILES.csv")))) if os.path.exists(os.path.join(STEP0, "DUPLICATE_FILES.csv")) else []
    extra = [r for r in fl if r["keep_first_listed"] == "extra copy"]
    B(f"- {len({r['group'] for r in fl})} groups of identical files; {len(extra)} extra copies; {sum(int(r['size_bytes']) for r in extra) / 1e6:,.0f} MB. Full list: `DUPLICATE_FILES.csv`.")
    B("")
    B("## B. ServiceNow tickets (full data)")
    B("")
    p = os.path.join(STEP0, "DUPLICATES_TICKETS.csv")
    if os.path.exists(p):
        B("| source | rows | distinct ticket numbers | numbers repeated | surplus rows | repeats whose copies are identical | repeats with different sys_updated_on |")
        B("|---|---:|---:|---:|---:|---:|---:|")
        for r in csv.DictReader(open(p)):
            B(f"| {r['source']} | {int(r['rows']):,} | {int(r['distinct_numbers']):,} | {int(r['numbers_appearing_more_than_once']):,} | {int(r['surplus_rows']):,} | {int(r['of_those_all_copies_identical']):,} | {int(r['of_those_with_different_sys_updated_on']):,} |")
        B("")
    p = os.path.join(STEP0, "DUPLICATES_TICKET_PAIRS.csv")
    if os.path.exists(p):
        B("Overlap between ticket sources (latest version per ticket number):")
        B("")
        B("| A | B | numbers in A | numbers in B | shared | only in A | only in B | shared with same sys_updated_on | shared with identical common columns |")
        B("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for r in csv.DictReader(open(p)):
            B(f"| {r['source_a']} | {r['source_b']} | {int(r['distinct_numbers_a']):,} | {int(r['distinct_numbers_b']):,} | {int(r['shared_numbers']):,} | {int(r['only_in_a']):,} | {int(r['only_in_b']):,} | {int(r['shared_with_same_sys_updated_on']):,} | {int(r['shared_with_identical_common_columns_hash']):,} |")
        B("")
    B("## C. Orion tables (sample-based; counts x 20 estimate the full table)")
    B("")
    B("| source | rows (full) | profiled rows | exact duplicate rows in profiled rows | key tested | keys repeated | surplus rows | identical copies | conflicting values | across pull names |")
    B("|---|---:|---:|---:|---|---:|---:|---:|---:|---:|")
    for sid in sorted(data_ids):
        d = st.get(sid, {})
        if "rows" not in d or d.get("kind"):
            continue
        dup = d.get("dup") or {}
        kd = d.get("keydup") or {}
        ex = dup.get("exact_duplicate_surplus_rows")
        if (ex or 0) == 0 and not kd.get("groups_with_dups"):
            continue
        B(f"| {sid.replace('data__', '')[:60]} | {d['rows']:,} | {d.get('profiled_rows', d['rows']):,} | {fmt_int(ex) if ex is not None else 'n/a'} | {kd.get('key', '')} | "
          f"{fmt_int(kd.get('groups_with_dups', ''))} | {fmt_int(kd.get('surplus_rows', ''))} | {fmt_int(kd.get('groups_identical_copies', ''))} | {fmt_int(kd.get('groups_with_conflicting_values', ''))} | {fmt_int(kd.get('groups_over_multiple_pulls', ''))} |")
    B("")
    B("Sources not listed have no exact duplicate rows and no repeated key among the profiled rows.")
    open(os.path.join(STEP0, "DUPLICATES.md"), "w").write("\n".join(D))
    print("ok")


if __name__ == "__main__":
    main()
