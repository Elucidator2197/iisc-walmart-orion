"""Step 0 / C: inside one source, how do its identifier columns map onto each other?

For every table source (non-archive by default) that has >= 2 identifier columns of role pc/device or ticket, count for each
ordered pair (a, b): distinct a, distinct b, distinct (a, b), and how many b values one a value has (max, share of a with > 1).
Appends rows with scope 'within source' to JOIN_MAP.csv (written by c2) and writes WITHIN_SOURCE_IDS.csv.
Usage: python -I c3_within_source_ids.py [--include-archive]
"""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402
import b1_profile as b1  # noqa: E402

ROLE_OK = ("pc/device", "ticket", "other id")


def role_of(col):
    if TICKET_RX.search(col) and not PC_RX.search(col):
        return "ticket"
    if PC_RX.search(col):
        return "pc/device"
    if USER_RX.search(col):
        return "user/person"
    return "other id"


def main():
    inc_arch = "--include-archive" in sys.argv
    reg = {r["id"]: r for r in load_registry()}
    out = []
    con = b1.open_con()
    for sid, src in sorted(reg.items()):
        if src["fmt"] not in ("parquet", "csv", "jsonl"):
            continue
        if src["archive"] and not inc_arch:
            continue
        if src["zone"] in ("results", "docs", "reports", "tests", "snapshots"):
            continue
        # big compressed JSON tables cost minutes per pair: skipped (stated in WITHIN_SOURCE_IDS.md); parquet/csv and tickets are kept
        if src["fmt"] == "jsonl" and src["bytes"] > 50e6:
            continue
        p = os.path.join(DICT, f"{sid}.columns.csv")
        if not os.path.exists(p):
            continue
        cols = [r for r in csv.DictReader(open(p)) if r["id_like"] == "True" and r["type"].upper().startswith(("VARCHAR", "BIGINT", "INTEGER")) and not r["type"].endswith("]")]
        cols = [r["column"] for r in cols if role_of(r["column"]) in ROLE_OK and r["distinct"] not in ("", "0", "1")]
        # keep the 5 with most distinct values
        dist = {r["column"]: int(r["distinct"]) for r in csv.DictReader(open(p)) if r["distinct"] not in ("",)}
        cols = sorted(cols, key=lambda c: -dist.get(c, 0))[:3]
        if len(cols) < 2:
            continue
        done = os.path.join(WORK, "within", f"{sid}.json")
        if os.path.exists(done):
            out.extend(json.load(open(done)))
            continue
        os.makedirs(os.path.join(WORK, "within"), exist_ok=True)
        check_disk()
        log(f"within-source ids: {sid} cols={len(cols)}")
        res_src = []
        try:
            con.execute(f"CREATE OR REPLACE VIEW v AS SELECT * FROM {b1.reader_sql(src, src['files'])}")
            for i, a in enumerate(cols):
                for b in cols:
                    if a == b:
                        continue
                    qa, qb = qi(a), qi(b)
                    r, e = b1.safe_run(con, f"""SELECT count(DISTINCT a), count(DISTINCT b), sum(nb), max(nb), count(*) FILTER (WHERE nb>1) FROM (
                        SELECT {qa} AS a, count(DISTINCT {qb}) AS nb, any_value({qb}) AS b FROM v WHERE {qa} IS NOT NULL AND {qb} IS NOT NULL GROUP BY {qa})""", f"{a}->{b}")
                    if e:
                        res_src.append({"source_id": sid, "col_a": a, "col_b": b, "error": e})
                        continue
                    da, _, pairs, maxb, a_multi = r[0]
                    r2, e2 = b1.safe_run(con, f"SELECT count(DISTINCT {qb}) FROM v WHERE {qa} IS NOT NULL AND {qb} IS NOT NULL")
                    db_ = r2[0][0] if r2 else None
                    res_src.append({"source_id": sid, "col_a": a, "col_b": b, "distinct_a": da, "distinct_b": db_, "distinct_pairs": pairs,
                                    "max_b_per_a": maxb, "a_values_with_more_than_one_b": a_multi,
                                    "share_a_with_more_than_one_b": round(a_multi / da, 6) if da else None})
        except Exception as e:  # noqa: BLE001
            res_src.append({"source_id": sid, "col_a": "", "col_b": "", "error": f"{type(e).__name__}: {str(e)[:300]}"})
        json.dump(res_src, open(done, "w"))
        out.extend(res_src)
    keys = ["source_id", "col_a", "col_b", "distinct_a", "distinct_b", "distinct_pairs", "max_b_per_a", "a_values_with_more_than_one_b",
            "share_a_with_more_than_one_b", "error"]
    with open(os.path.join(STEP0, "WITHIN_SOURCE_IDS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print("pairs", len(out))


if __name__ == "__main__":
    main()
