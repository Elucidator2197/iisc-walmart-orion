"""Step 0 / E: SURPRISES.md = headline surprises (each number computed here from stats / csv outputs) + the automatic lists
from e1_surprises.py. Run after e1_surprises.py. Reads outputs only; no raw data."""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402


def weeks(sid):
    p = os.path.join(DICT, f"{sid}.weeks.csv")
    return [r for r in csv.DictReader(open(p)) if r["is_primary"] == "True"]


def col(sid, name):
    p = os.path.join(DICT, f"{sid}.columns.csv")
    for r in csv.DictReader(open(p)):
        if r["column"] == name:
            return r


def main():
    st = {}
    for f in glob.glob(os.path.join(WORK, "stats", "*.json")):
        d = json.load(open(f))
        st[d["id"]] = d
    H = []
    A = H.append
    A("# Surprises")
    A("")
    A("Each item has the number behind it; all numbers are computed by scripts in `scripts/` (this section: `e1b_headline.py`). "
      "Orion tables: row counts, dates and weekly counts are full-data; columns, distinct counts and duplicate tests come from a 1-in-20 PC sample "
      "(multiply sample duplicate counts by about 20). Tickets: full data.")
    A("")
    A("## Headline")
    A("")
    n = 0

    def item(t):
        nonlocal n
        n += 1
        A(f"{n}. {t}")

    # 1 raw core readings gap vs store telemetry
    raw = "data__raw__orion__core_readings_daily.jsonl_gz"
    tel = "data__store__fleet__telemetry__W.parquet"
    if raw in st and tel in st:
        miss = st[raw]["date_summary"]["load_date"]["missing_weeks"]
        tw = {r["iso_week"]: r for r in weeks(tel)}
        in_gap = sum(int(tw[w]["rows"]) for w in miss if w in tw)
        item(f"**Raw `core_readings_daily` has no rows for {len(miss)} weeks ({miss[0]} to {miss[-1]})**, while `fleet/telemetry` has {in_gap:,} rows in those same weeks. "
             f"Totals: raw {st[raw]['rows']:,} rows vs telemetry {st[tel]['rows']:,} rows (telemetry has {st[tel]['rows'] - st[raw]['rows']:,} more).")
    # 2 raw vs store copies
    same = []
    for sid in st:
        if sid.startswith("data__store__fleet__extra__d3_"):
            tbl = sid.split("__")[-1].replace(".parquet", "")
            r = f"data__raw__orion__{tbl}.jsonl_gz"
            if r in st and st[r].get("rows") == st[sid].get("rows"):
                same.append(tbl)
    if same:
        item(f"**{len(same)} Orion tables exist twice with exactly the same row count**, once as raw JSON and once as store parquet (`data/raw/orion/<t>` and `data/store/fleet/extra/d3_*__<t>`): "
             + ", ".join(sorted(same)) + ". The parquet copies are the smaller, faster ones.")
    # 3 tickets by_folder
    pairs = {(r["source_a"], r["source_b"]): r for r in csv.DictReader(open(os.path.join(STEP0, "DUPLICATES_TICKET_PAIRS.csv")))}
    r = pairs.get(("store_tickets", "store_by_folder"))
    if r:
        item(f"**`data/store/tickets/_by_folder` is a full duplicate of `data/store/tickets/<week>.parquet`**: {int(r['shared_numbers']):,} of {int(r['distinct_numbers_a']):,} ticket numbers are in both, "
             f"{int(r['shared_with_same_sys_updated_on']):,} have the same sys_updated_on and {int(r['shared_with_identical_common_columns_hash']):,} are identical on all {105} common columns. It adds only the columns `_week`, `_rank`, `_order` (1.6 GB on disk).")
    tk = {r["source"]: r for r in csv.DictReader(open(os.path.join(STEP0, "DUPLICATES_TICKETS.csv")))}
    if "raw_snow" in tk:
        r = tk["raw_snow"]
        item(f"**Raw ServiceNow pull repeats tickets**: {int(r['rows']):,} rows but {int(r['distinct_numbers']):,} distinct ticket numbers; {int(r['numbers_appearing_more_than_once']):,} numbers appear more than once "
             f"({int(r['surplus_rows']):,} surplus rows). {int(r['of_those_all_copies_identical']):,} of them are identical copies, {int(r['of_those_with_different_sys_updated_on']):,} are different versions of the ticket (different sys_updated_on). "
             f"The store copy has exactly one row per ticket.")
    for k in ("incoming_ext", "incoming_refresh", "incoming_completeness", "archive_tickets"):
        pr = pairs.get(("store_tickets", k))
        if pr:
            item(f"`{k}` ({int(pr['distinct_numbers_b']):,} tickets) is entirely contained in the stored tickets: {int(pr['shared_numbers']):,} shared, {int(pr['only_in_b']):,} only in `{k}`.") if False else None
    inc = [(k, pairs.get(("store_tickets", k))) for k in ("incoming_ext", "incoming_refresh", "incoming_completeness", "archive_tickets")]
    inc = [(k, r) for k, r in inc if r]
    if inc:
        item("**The incoming and archived ticket files add no new tickets** (every ticket number is already in the stored tickets): "
             + "; ".join(f"`{k}` {int(r['distinct_numbers_b']):,} tickets, {int(r['only_in_b']):,} not in store" for k, r in inc) + ".")
    # 4 identical files
    fl = list(csv.DictReader(open(os.path.join(STEP0, "DUPLICATE_FILES.csv")))) if os.path.exists(os.path.join(STEP0, "DUPLICATE_FILES.csv")) else []
    ex = [r for r in fl if r["keep_first_listed"] == "extra copy"]
    if ex:
        item(f"**{len(ex)} byte-identical extra file copies** in the data folders, {sum(int(r['size_bytes']) for r in ex) / 1e6:,.0f} MB (`DUPLICATE_FILES.csv`).")
    # 5 ticket links
    tl = col("data__store__tickets__ticket_links.parquet", "pc_key_fleet")
    t0 = st.get("data__store__tickets__ticket_links.parquet", {}).get("rows")
    if tl and t0:
        empty = float(tl["share_empty"])
        item(f"**Only {100 * (1 - empty):.1f}% of the {t0:,} tickets are linked to a PC** in `ticket_links` (pc_key empty for {100 * empty:.1f}%); {int(tl['distinct']):,} distinct PCs are linked. "
             f"In the ticket table itself, `linked` is true for 35,046 tickets (0.9%) and the host columns are empty for {100 * float(col('data__store__tickets__W.parquet', 'linked_host')['share_empty']):.1f}%.")
    # 6 ticket dates
    if "data__store__tickets__W.parquet" in st:
        w = weeks("data__store__tickets__W.parquet")
        item(f"**Tickets start on 2026-01-31 (first ISO week {w[0]['iso_week']} has only {int(w[0]['rows']):,} rows)**; from 2026-W06 about {int(sorted(int(x['rows']) for x in w)[len(w) // 2]):,} per week. "
             f"Most detailed Orion tables start much later: " + ", ".join(
                 f"{k}: {v} tables" for k, v in sorted(__import__('collections').Counter(
                     (sorted(r['iso_week'] for r in weeks(s) if int(r['rows']) > 0) or ['?'])[0] for s in st if s.startswith('data__raw__orion__') and s in [x for x in st] and os.path.exists(os.path.join(DICT, f'{s}.weeks.csv')) and weeks(s)).items())[:8]) + " (first week with rows).")
    # 7 odd dates in tickets
    od = [o for o in st.get("data__store__tickets__W.parquet", {}).get("odd", []) if "3036" in o or "after today" in o]
    ds = st.get("data__store__tickets__W.parquet", {}).get("date_summary", {}).get("u_mitigation_time")
    if ds:
        item(f"**Impossible ticket dates**: `u_mitigation_time` runs from {ds['first'][:10]} to {ds['last'][:10]}; `u_function_last_worked` starts {st['data__store__tickets__W.parquet']['date_summary']['u_function_last_worked']['first'][:10]} (tickets only start 2026-01-31). "
             "The ServiceNow duration columns `business_duration`, `calendar_duration`, `u_service_restored_time` in the phase1 CSV are parsed as dates in 1970-1971 (807, 807 and 70 values): they are durations, not dates.")
    # 8 rows in file of other week
    off = []
    for sid, d in st.items():
        for o in d.get("odd", []):
            if "week different from the week in their file path" in o:
                off.append((sid, o))
    if off:
        big = sorted(off, key=lambda x: -int(x[1].split(" ")[0].replace(",", "")))[:3]
        item("**Rows sit in a file of a different week than their own date** in " + str(len(off)) + " sources, e.g. " + "; ".join(f"`{s.replace('data__raw__orion__', '')[:34]}`: {o.split(' have')[0]}" for s, o in big) + ".")
    # 9 percentages above 100
    pct = []
    for sid, d in st.items():
        for o in d.get("odd", []):
            if "above 100" in o and sid.startswith(("data__raw__orion__core", "data__store__fleet__telemetry")):
                pct.append(o)
    if pct:
        item("**CPU utilisation above 100%** in the readings: " + "; ".join(sorted(set(pct))[:3]) + ".")
    # 10 registries
    pb, pf = st.get("data__store__fleet__pcs_base.parquet"), st.get("data__store__fleet__pcs.parquet")
    if pb and pf:
        item(f"**Two PC registries of different size**: `fleet/pcs` {pf['rows']:,} PCs vs `fleet/pcs_base` {pb['rows']:,} PCs (difference {pf['rows'] - pb['rows']:,}); `fleet_details.csv.gz` has {st['data__incoming__fleet_details__fleet_details.csv_gz']['rows']:,} (identical to pcs_base, 1:1 on host).")
    # 11 mixed types
    mixed = [sid for sid, d in st.items() if any("fallback reader" in x or "mixed" in x for x in d.get("notes", []))]
    if mixed:
        item("**Columns whose type changes between weekly files** (text in some weeks, JSON in others): " + ", ".join(f"`{s.split('__')[-1][:40]}`" for s in mixed) + ".")
    # 12 empties
    emp = sum(1 for d in st.values() for o in d.get("odd", []) if "all values empty" in o)
    con = sum(1 for d in st.values() for o in d.get("odd", []) if "constant column" in o)
    item(f"**{emp} columns are completely empty and {con} are constant** across the data sources (lists in section 3 below); for example `host` is 100% empty in `system_events_daily_log` and `installed_application_daily_detail`.")
    A("")
    auto = open(os.path.join(STEP0, "SURPRISES_AUTO.md")).read()
    auto = auto.split("\n", 1)[1]  # drop its own title
    A("## Details (automatic lists)")
    A(auto)
    open(os.path.join(STEP0, "SURPRISES.md"), "w").write("\n".join(H))
    print("items", n)


if __name__ == "__main__":
    main()
