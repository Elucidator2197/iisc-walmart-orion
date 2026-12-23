"""Step 0 / duplicates, level 2: ServiceNow ticket sources, full data.

For every ticket source (number column): rows, distinct numbers, numbers that repeat, and - for each pair of sources -
how many ticket numbers are shared, how many are only in one, and for the shared ones whether the records are identical
(same sys_updated_on; same hash over the columns both sources have, text columns included).
Read-only. Prints/writes counts only; no ticket number or text leaves the database.
Writes DUPLICATES_TICKETS.csv (per source) and DUPLICATES_TICKET_PAIRS.csv (per pair).
"""
import csv
import itertools
import os
import sys

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402
import b1_profile as b1  # noqa: E402

TICKET_SOURCES = {
    "store_tickets": "data__store__tickets__W.parquet",
    "store_by_folder": "data__store__tickets___by_folder__W.parquet",
    "raw_snow": "data__raw__snow__incidents.jsonl_gz",
    "incoming_ext": "data__incoming__snow_incidents_week_W_ext.jsonl_gz",
    "incoming_refresh": "data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz",
    "incoming_completeness": "data__incoming__snow_completeness__snow_completeness_D.jsonl_gz",
    "archive_tickets": "archive__data_old__tickets.parquet",
    "ticket_links": "data__store__tickets__ticket_links.parquet",
}
DERIVED = {"source_week", "linked_host", "ci_host", "link_match", "linked", "issue_type", "resolution", "is_device_health",
           "pc_key_v4", "pc_key_v5", "link_v5", "opened_at_ts", "_week", "_rank", "_order", "__file", "pc_key_fleet", "link_fleet"}


def main():
    reg = {r["id"]: r for r in load_registry()}
    os.makedirs(SCRATCH, exist_ok=True)
    dbp = os.path.join(SCRATCH, "tickets_dups.duckdb")
    if os.path.exists(dbp):
        os.remove(dbp)
    con = duckdb.connect(dbp)
    con.execute("SET memory_limit='6GB'")
    con.execute("SET threads=8")
    con.execute(f"SET temp_directory={ql(os.path.join(SCRATCH, 'duck_tmp_t'))}")
    con.execute("SET max_temp_directory_size='2GB'")
    cols = {}
    views = {}
    for k, sid in TICKET_SOURCES.items():
        src = reg[sid]
        con.execute(f"CREATE OR REPLACE VIEW raw_{k} AS SELECT * FROM {b1.reader_sql(src, src['files'])}")
        cols[k] = {r[0] for r in con.execute(f"DESCRIBE raw_{k}").fetchall()}
    # columns present in every full ticket table (store, by_folder, raw, archive), minus derived ones
    core = set.intersection(*(cols[k] for k in ("store_tickets", "store_by_folder", "raw_snow", "archive_tickets"))) - DERIVED
    text_hash_cols = sorted(core)
    log(f"ticket dups: {len(core)} common columns")
    for k in TICKET_SOURCES:
        check_disk()
        have = [c for c in text_hash_cols if c in cols[k]]
        h = b1.hash_expr_sql([f"CAST({qi(c)} AS VARCHAR)" for c in have]) if have else "NULL"
        su = "CAST(sys_updated_on AS VARCHAR)" if "sys_updated_on" in cols[k] else "CAST(NULL AS VARCHAR)"
        st = "CAST(state AS VARCHAR)" if "state" in cols[k] else "CAST(NULL AS VARCHAR)"
        con.execute(f"CREATE OR REPLACE TABLE t_{k} AS SELECT CAST(number AS VARCHAR) AS number, {su} AS su, {st} AS st, "
                    f"{h if len(have) == len(text_hash_cols) else 'CAST(NULL AS UBIGINT)'} AS h FROM raw_{k}")
        n = con.execute(f"SELECT count(*) FROM t_{k}").fetchone()[0]
        log(f"  t_{k}: {n:,} rows")
    # per source
    rows = []
    for k in TICKET_SOURCES:
        total = con.execute(f"SELECT count(*) FROM t_{k}").fetchone()[0]
        g = con.execute(f"""SELECT count(*) AS dn, count(*) FILTER (WHERE c > 1) AS rep, coalesce(sum(c - 1), 0) AS sur,
                                   count(*) FILTER (WHERE c > 1 AND nh = 1) AS same_copies, count(*) FILTER (WHERE c > 1 AND nsu > 1) AS multi_version
                            FROM (SELECT number, count(*) c, count(DISTINCT h) nh, count(DISTINCT su) nsu FROM t_{k} WHERE number IS NOT NULL GROUP BY number)""").fetchone()
        rows.append({"source": k, "source_id": TICKET_SOURCES[k], "rows": total, "distinct_numbers": g[0], "numbers_appearing_more_than_once": g[1],
                     "surplus_rows": g[2], "of_those_all_copies_identical": g[3], "of_those_with_different_sys_updated_on": g[4]})
    with open(os.path.join(STEP0, "DUPLICATES_TICKETS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # pairs (latest version per number when a source repeats numbers)
    for k in TICKET_SOURCES:
        con.execute(f"""CREATE OR REPLACE TABLE l_{k} AS SELECT number, su, st, h FROM (
                          SELECT *, row_number() OVER (PARTITION BY number ORDER BY su DESC NULLS LAST) rn FROM t_{k} WHERE number IS NOT NULL) WHERE rn = 1""")
    pr = []
    for a, b in itertools.combinations(TICKET_SOURCES, 2):
        da = con.execute(f"SELECT count(*) FROM l_{a}").fetchone()[0]
        db_ = con.execute(f"SELECT count(*) FROM l_{b}").fetchone()[0]
        sh, same_su, same_h, same_st = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE x.su = y.su), count(*) FILTER (WHERE x.h IS NOT NULL AND x.h = y.h),
                                                              count(*) FILTER (WHERE x.st = y.st)
                                                       FROM l_{a} x JOIN l_{b} y USING (number)""").fetchone()
        pr.append({"source_a": a, "source_b": b, "distinct_numbers_a": da, "distinct_numbers_b": db_, "shared_numbers": sh,
                   "only_in_a": da - sh, "only_in_b": db_ - sh, "share_of_a_in_b": round(sh / da, 4) if da else None,
                   "share_of_b_in_a": round(sh / db_, 4) if db_ else None, "shared_with_same_sys_updated_on": same_su,
                   "shared_with_identical_common_columns_hash": same_h, "shared_with_same_state": same_st})
    with open(os.path.join(STEP0, "DUPLICATES_TICKET_PAIRS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pr[0].keys()))
        w.writeheader()
        w.writerows(pr)
    con.close()
    os.remove(dbp)
    print("per-source rows", len(rows), "pairs", len(pr))


if __name__ == "__main__":
    main()
