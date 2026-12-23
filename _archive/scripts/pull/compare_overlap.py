#!/usr/bin/env python3
"""Item 2 - compare the new 8-9 Oct rows with the October pull's rows of the same days, per table.

New rows: data/incoming/oct_extend/orion_week_2026-W41/<table>.jsonl.gz (load_date 8 and 9 Oct).
Old rows: data/raw/orion/<table>/2026-W41/{option_a,option_a_topup,fresh_controls}.jsonl[.gz] (read only).
Only PCs the old pulls hold for that table are compared (the old pulls took the extra tables for ticket PCs only, so the
other store PCs have nothing to compare with; those are counted as 'PCs with new data only').
Per (PC, day) a fingerprint (row count, order-free hash sum) of all rows is compared; differing groups are then looked
at row by row (up to 300 groups per table) to say which columns changed. Writes runs/2026-10-22_pull/overlap_8_9_oct.csv
and overlap_examples.json (column names and counts only). Never writes under data/.

  python3 scripts/pull/compare_overlap.py [--tables a,b]
"""

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402

DAYS = {"2026-10-08", "2026-10-09"}
OLD_PULLS = ("option_a", "option_a_topup", "fresh_controls")
OUT_CSV, OUT_JSON = K.RUN / "overlap_8_9_oct.csv", K.RUN / "overlap_examples.json"
# first/last-seen tables: compared as the set of (PC, item) seen on 8-9 Oct (old row last_seen >= 8 Oct, new row
# first_seen <= 9 Oct; both windows contain 8-9 Oct)
VERSION_KEYS = {"device_drivers_daily_detail": ["driver_name", "driver_version", "driver_date"],
                "installed_application_daily_detail": ["application_name", "application_version", "application_vendor"]}
VERSION_TABLES = set(VERSION_KEYS)
MAXDIFF = 300
M64 = (1 << 64) - 1


def opener(p):
    return gzip.open(p, "rt", encoding="utf-8") if str(p).endswith(".gz") else open(p, encoding="utf-8")


def old_files(table):
    out = []
    for pull in OLD_PULLS:
        for ext in (".jsonl.gz", ".jsonl"):
            p = C.RAW / "orion" / table / "2026-W41" / f"{pull}{ext}"
            if p.exists():
                out.append(p)
                break
    return out


def host_of(r):
    return str(r.get("computer_name") or r.get("host") or "").strip().lower().split(".")[0]


def digest(r):
    return int.from_bytes(hashlib.blake2b(json.dumps(r, sort_keys=True, default=str).encode(), digest_size=8).digest(), "big")


def rows(paths, keep=None):
    for p in paths:
        with opener(p) as f:
            for line in f:
                r = json.loads(line)
                if str(r.get("load_date"))[:10] in DAYS and (keep is None or host_of(r) in keep):
                    yield r


def fingerprints(it):
    fp = {}
    for r in it:
        k = (host_of(r), str(r["load_date"])[:10])
        c, s = fp.get(k, (0, 0))
        fp[k] = (c + 1, (s + digest(r)) & M64)
    return fp


def detail(table, paths_old, paths_new, groups):
    """Column-level look at differing groups."""
    want = set(groups)
    old, new = defaultdict(list), defaultdict(list)
    for src, paths in ((old, paths_old), (new, paths_new)):
        for r in rows(paths):
            k = (host_of(r), str(r["load_date"])[:10])
            if k in want:
                src[k].append(r)
    cols, only_old, only_new, kinds = Counter(), 0, 0, Counter()
    for k in want:
        o, n = old[k], new[k]
        so, sn = Counter(json.dumps(r, sort_keys=True, default=str) for r in o), Counter(json.dumps(r, sort_keys=True, default=str) for r in n)
        ro, rn = list((so - sn).elements()), list((sn - so).elements())
        only_old += len(ro)
        only_new += len(rn)
        if len(o) != len(n):
            kinds["different row count"] += 1
        else:
            kinds["same row count, different values"] += 1
        for a, b in zip(sorted(ro), sorted(rn)):          # pair leftovers; names the changed columns
            ra, rb = json.loads(a), json.loads(b)
            for c in set(ra) | set(rb):
                if ra.get(c) != rb.get(c):
                    cols[c] += 1
    return dict(kinds), only_old, only_new, dict(cols.most_common(8))


def compare_versions(table, new_p, old_p):
    keys = VERSION_KEYS[table]

    def items(paths, old):
        s, hosts = set(), set()
        for p in paths:
            with opener(p) as f:
                for line in f:
                    r = json.loads(line)
                    h = host_of(r)
                    hosts.add(h)
                    day = str(r.get("last_seen" if old else "first_seen"))[:10]
                    if (day >= "2026-10-08") if old else (day <= "2026-10-09"):
                        s.add((h,) + tuple(str(r.get(k)) for k in keys))
        return s, hosts
    so, ho = items(old_p, True)
    sn, hn = items(new_p, False)
    sn_old_pcs = {k for k in sn if k[0] in ho}
    both = so & sn_old_pcs
    only_old, only_new = so - sn_old_pcs, sn_old_pcs - so
    bad_pcs = {k[0] for k in only_old | only_new}
    return {"table": table, "status": "compared as sets of (PC, item) seen on 8-9 Oct", "pc_days_old": len(ho),
            "pc_days_new_for_old_pcs": len({k[0] for k in sn_old_pcs}), "pc_days_in_both": len(both),
            "identical": len(both), "different": len(only_old) + len(only_new),
            "pc_days_only_in_old": len(only_old), "pc_days_only_in_new": len(only_new),
            "rows_old": len(so), "rows_new_total": len(sn), "pcs_with_new_data_only": len(hn - ho),
            "identical_share": round(len(both) / max(1, len(both | only_old | only_new)), 6),
            "diff_columns": json.dumps({"pcs_with_a_difference": len(bad_pcs)})}


def compare(table):
    new_p = [p for p in [K.INCOMING / "oct_extend" / "orion_week_2026-W41" / f"{table}.jsonl.gz"] if p.exists()]
    old_p = old_files(table)
    if not new_p:
        return {"table": table, "status": "no new file"}
    if not old_p:
        return {"table": table, "status": "no old file for W41"}
    if table in VERSION_TABLES:
        return compare_versions(table, new_p, old_p)
    old_fp = fingerprints(rows(old_p))
    old_hosts = {h for h, _ in old_fp}
    new_fp = fingerprints(rows(new_p, keep=None))
    new_hosts = {h for h, _ in new_fp}
    comp = {k for k in new_fp if k[0] in old_hosts}
    both = comp & set(old_fp)
    same = [k for k in both if new_fp[k] == old_fp[k]]
    diff = sorted(k for k in both if new_fp[k] != old_fp[k])
    only_old = [k for k in old_fp if k not in new_fp]
    only_new = [k for k in comp if k not in old_fp]
    res = {"table": table, "status": "compared", "pc_days_old": len(old_fp), "pc_days_new_for_old_pcs": len(comp),
           "pc_days_in_both": len(both), "identical": len(same), "different": len(diff),
           "pc_days_only_in_old": len(only_old), "pc_days_only_in_new": len(only_new),
           "rows_old": sum(c for c, _ in old_fp.values()), "rows_new_total": sum(c for c, _ in new_fp.values()),
           "pcs_with_new_data_only": len(new_hosts - old_hosts), "identical_share": round(len(same) / max(1, len(both)), 6)}
    if diff:
        kinds, oo, on, cols = detail(table, old_p, new_p, diff[:MAXDIFF])
        res.update({"diff_kinds": json.dumps(kinds), "diff_rows_only_old": oo, "diff_rows_only_new": on,
                    "diff_columns": json.dumps(cols), "diff_groups_looked_at": min(len(diff), MAXDIFF)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default="")
    a = ap.parse_args()
    done = sorted(p.stem for p in (K.INCOMING / "oct_extend").glob("*.done"))
    tables = [t for t in (a.tables.split(",") if a.tables else done) if t]
    old = pd.read_csv(OUT_CSV) if OUT_CSV.exists() else pd.DataFrame()
    res = [r for r in old.to_dict("records") if r["table"] not in tables]
    for t in tables:
        K.log(f"[overlap] {t}")
        r = compare(t)
        K.log(f"[overlap] {t}: " + ", ".join(f"{k}={v}" for k, v in r.items() if k != "table")[:400])
        res.append(r)
        pd.DataFrame(res).to_csv(OUT_CSV, index=False)
    OUT_JSON.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
