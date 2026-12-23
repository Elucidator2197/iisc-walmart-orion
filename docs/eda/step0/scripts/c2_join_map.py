"""Step 0 / C: identifier map. Cross-source match rates on identifier-like columns.

Reads the salted-hash id store written by b1/b2 (scratch ids.duckdb: one row per distinct value per column) and
the per-source column tables. Writes IDENTIFIERS.csv (every identifier-like column) and JOIN_MAP.csv (one row per
column pair that shares at least one value). No raw identifier value is ever read or written here: only hashes.
Match is reported two ways: exact string, and normalised (lower-case, trimmed, text after the first '.' dropped).
"""
import csv
import glob
import json
import os
import re
import sys

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

CURRENT_ZONES = {"raw_orion", "raw_snow", "raw_phase1", "raw_other", "store_tickets", "store_fleet", "incoming",
                 "features", "cases", "build", "data_other"}


def role_of(col):
    c = col.split("::")[-1]
    if TICKET_RX.search(c) and not PC_RX.search(c):
        return "ticket"
    if PC_RX.search(c):
        return "pc/device"
    if USER_RX.search(c):
        return "user/person"
    return "other id"


def main():
    reg = {r["id"]: r for r in load_registry()}
    # 1. identifier-like columns from the column tables
    idcols = []
    for p in sorted(glob.glob(os.path.join(DICT, "*.columns.csv"))):
        sid = os.path.basename(p)[: -len(".columns.csv")]
        base = sid.split("__", 0)[0]
        try:
            rd = list(csv.DictReader(open(p)))
        except Exception:  # noqa: BLE001
            continue
        if not rd or "id_like" not in rd[0]:
            continue
        src = reg.get(sid) or next((reg[k] for k in reg if sid.startswith(k + "__")), {})
        for r in rd:
            # timestamps and other date-like columns are not identifiers (the value-based rule can mislabel them)
            if r.get("date_kind") or re.search(r"(_ts|_time|_on|_at|_date|_timestamp|time_created|_utc|expiration)$", r["column"], re.I):
                continue
            if r["id_like"] == "True" or r["shown_as"] == "hidden_id":
                idcols.append({"colkey": f"{sid}::{r['column']}", "source_id": sid, "column": r["column"], "type": r["type"],
                               "distinct": r["distinct"], "share_empty": r["share_empty"], "role": role_of(r["column"]),
                               "zone": src.get("zone", ""), "archive": src.get("archive", "")})
    idc = {x["colkey"]: x for x in idcols}
    # 2. add json id lists present in the store
    db = duckdb.connect(IDS_DB)
    db.execute("SET temp_directory=" + ql(os.path.join(SCRATCH, "duck_tmp")))
    db.execute("SET max_temp_directory_size='3GB'")
    db.execute("SET memory_limit='20GB'")
    allkeys = [r[0] for r in db.execute("SELECT DISTINCT colkey FROM vals").fetchall()]
    for k in allkeys:
        if k not in idc and k.endswith("[]"):
            sid = k.split("::")[0]
            src = reg.get(sid, {})
            idc[k] = {"colkey": k, "source_id": sid, "column": k.split("::")[1], "type": "json string list", "distinct": "",
                      "share_empty": "", "role": "pc/device?", "zone": src.get("zone", ""), "archive": src.get("archive", "")}
    # 3. per column stats from the store (aggregates only; nothing is copied)
    db.execute("SET max_temp_directory_size='5GB'")
    db.execute("SET memory_limit='8GB'")
    db.execute("SET threads=6")
    db.execute("SET preserve_insertion_order=false")
    klist = sorted(idc)
    kid = {k: i for i, k in enumerate(klist)}
    db.execute("CREATE OR REPLACE TEMP TABLE keys AS SELECT * FROM (VALUES " + ",".join(f"({ql(k)}, {ql(idc[k]['role'])}, {kid[k]})" for k in klist) + ") t(colkey, role, kid)")
    st = {}
    for r in db.execute("""SELECT v.colkey, count(*) AS distinct_exact, sum(v.n) AS rows_total, max(v.n) AS max_rows_per_value,
                                  avg(v.n) AS mean_rows_per_value, 0 AS distinct_norm
                           FROM vals v JOIN keys k USING (colkey) GROUP BY 1""").fetchall():
        st[r[0]] = r
    # 4. pair overlaps in hash partitions. PC-like columns are compared inside the same 1-in-20 PC bucket on both sides
    #    (the Orion tables were profiled on exactly that bucket), so rates are like-for-like.
    big = {k for k, s_ in st.items() if s_[1] >= 20}
    db.execute("CREATE OR REPLACE TEMP TABLE big AS SELECT * FROM (VALUES " + ",".join(f"({kid[k]})" for k in sorted(big)) + ") t(kid)")
    db.execute("CREATE OR REPLACE TEMP TABLE pairs_acc (ca INTEGER, cb INTEGER, shared_exact BIGINT, shared_norm BIGINT, rows_a BIGINT, rows_b BIGINT, maxn_a BIGINT, maxn_b BIGINT)")
    db.execute("CREATE OR REPLACE TEMP TABLE bucket_sizes (kid INTEGER, distinct_in_bucket BIGINT)")
    db.execute("CREATE OR REPLACE TEMP TABLE norm_acc (kid INTEGER, dn BIGINT)")
    P = 24
    for part in range(P):
        check_disk()
        log(f"join map partition {part + 1}/{P}")
        db.execute(f"""CREATE OR REPLACE TEMP TABLE vp AS
                       SELECT k.kid, v.h, v.hn, v.n, (k.role LIKE 'pc/device%') AS is_pc,
                              CASE WHEN k.role LIKE 'pc/device%' THEN (v.hn % 20 = 0) ELSE true END AS in_bucket
                       FROM vals v JOIN keys k USING (colkey) WHERE v.hn % {P} = {part}""")
        db.execute("INSERT INTO norm_acc SELECT kid, count(DISTINCT hn) FROM vp GROUP BY 1")
        db.execute("INSERT INTO bucket_sizes SELECT kid, count(DISTINCT hn) FROM vp WHERE in_bucket GROUP BY 1")
        # one row per (column, normalised value) so that shared counts are distinct values, not joined row pairs
        db.execute("""CREATE OR REPLACE TEMP TABLE vq AS SELECT vp.kid, min(vp.h) AS h, vp.hn, sum(vp.n) AS n, vp.is_pc
                      FROM vp JOIN big USING (kid) WHERE in_bucket GROUP BY vp.kid, vp.hn, vp.is_pc""")
        db.execute("""INSERT INTO pairs_acc
                      SELECT a.kid, b.kid, count(*) FILTER (WHERE a.h = b.h), count(*),
                             sum(a.n), sum(b.n), max(a.n), max(b.n)
                      FROM vq a JOIN vq b ON a.hn = b.hn AND a.kid < b.kid AND a.is_pc = b.is_pc
                      GROUP BY 1, 2""")
    bsz = {klist[r[0]]: r[1] for r in db.execute("SELECT kid, sum(distinct_in_bucket) FROM bucket_sizes GROUP BY 1").fetchall()}
    dn = {klist[r[0]]: r[1] for r in db.execute("SELECT kid, sum(dn) FROM norm_acc GROUP BY 1").fetchall()}
    for k in list(st):
        st[k] = st[k][:5] + (dn.get(k, 0),)
    rows = [(klist[r[0]], klist[r[1]]) + tuple(r[2:]) for r in db.execute(
        """SELECT ca, cb, sum(shared_exact), sum(shared_norm), sum(rows_a), sum(rows_b), max(maxn_a), max(maxn_b)
           FROM pairs_acc GROUP BY 1, 2""").fetchall()]
    with open(os.path.join(STEP0, "IDENTIFIERS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "column", "type", "role_guess", "zone", "archive_or_old", "distinct_in_profile", "distinct_hashed_exact",
                    "distinct_hashed_normalised", "rows_with_value", "mean_rows_per_value", "max_rows_per_value",
                    "values_merged_by_normalising"])
        for k, x in sorted(idc.items()):
            s_ = st.get(k)
            w.writerow([x["source_id"], x["column"], x["type"], x["role"], x["zone"], x["archive"], x["distinct"],
                        s_[1] if s_ else "", s_[5] if s_ else "", s_[2] if s_ else "", round(s_[4], 3) if s_ else "", s_[3] if s_ else "",
                        (s_[1] - s_[5]) if s_ else ""])
    # sample flag: which sources were profiled on the PC sample
    sample_src = set()
    for sp in glob.glob(os.path.join(WORK, "stats", "*.json")):
        try:
            d = json.load(open(sp))
        except Exception:  # noqa: BLE001
            continue
        if d.get("sample"):
            sample_src.add(d["id"])
    out = os.path.join(STEP0, "JOIN_MAP.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scope", "col_a", "col_b", "role_a", "role_b", "compared_on", "distinct_a_compared", "distinct_b_compared",
                    "shared_values_normalised", "share_of_a_found_in_b", "share_of_b_found_in_a", "shared_values_exact_string",
                    "rows_per_matched_value_a_mean", "rows_per_matched_value_a_max", "rows_per_matched_value_b_mean",
                    "rows_per_matched_value_b_max", "relation_on_matched_values", "orion_sample_involved"])
        n_out = 0
        for (ca, cb, se, sn, ra, rb, ma, mb) in rows:
            xa, xb = idc[ca], idc[cb]
            pcpair = xa["role"].startswith("pc/device")
            da = bsz.get(ca) if pcpair else st[ca][5]
            db_ = bsz.get(cb) if pcpair else st[cb][5]
            if not da or not db_ or sn < 1:
                continue
            if sn / min(da, db_) < 0.001 and sn < 100:
                continue
            cur = (xa["zone"] in CURRENT_ZONES and xb["zone"] in CURRENT_ZONES and not xa["archive"] and not xb["archive"])
            rel = "1:1" if ma == 1 and mb == 1 else "1:many" if ma == 1 else "many:1" if mb == 1 else "many:many"
            samp = xa["source_id"] in sample_src or xb["source_id"] in sample_src
            w.writerow(["current data" if cur else "archive/derived involved", ca, cb, xa["role"], xb["role"],
                        "1-in-20 PC bucket on both sides" if pcpair else "all values", da, db_, sn, f"{sn / da:.4f}", f"{sn / db_:.4f}", se,
                        round(ra / sn, 3), ma, round(rb / sn, 3), mb, rel, samp])
            n_out += 1
    print("identifier columns:", len(idc), "pairs written:", n_out)


if __name__ == "__main__":
    main()
