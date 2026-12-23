#!/usr/bin/env python3
"""Items 3 and 6 - which PCs to pull beyond the PCs already in the store.

  python3 scripts/pull/pc_groups.py validate   # check the link rule and the labels against what the store holds (local)
  python3 scripts/pull/pc_groups.py resolve    # candidates -> one cheap Orion lookup (computer_name, serial only)
  python3 scripts/pull/pc_groups.py lists      # link rule -> new PCs (B) and text-named PCs (C), with windows and counts

Group A = every PC already in the store (data/daily/pcs.parquet), 8-21 Oct.
Group B = PCs the current (v5) link rule links to the W42-W43 tickets or to the tickets of the missing days (24-25 Aug,
          13 Sep, 10-11 Oct) that are not in the store: 30 days before their first ticket to 21 Oct.
Group C = PCs named in the text of device-health tickets (v4 OR v5 label) of W35-W43 that no PC is linked to, that exist
          in Orion and are in neither the store nor B: first mention - 30 days to the last mention.
The v5 rule is applied against the store registry plus the machines the Orion lookup finds (a PC the store does not
hold yet can only be linked through Orion's own record of it). Files: data/incoming/pc_lists/.
"""

import argparse
import glob
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.labels import labels_v5 as V  # noqa: E402

END, A_FROM, FROM = "2026-10-21", "2026-10-08", "2026-07-27"
OUT = K.INCOMING / "pc_lists"
JUNK = set(I.JUNK_SERIALS)
TEXT = ["short_description", "description", "close_notes", "work_notes", "comments"]
KEEP = ["number", "cmdb_ci", "u_serial_number", "opened_at", "category", "subcategory", "close_code"] + TEXT
NEW_FILES = {"W42": "snow_incidents_week_2026-W42.jsonl.gz", "W43": "snow_incidents_week_2026-W43.jsonl.gz",
             "gap_aug": "snow_gap_days/snow_incidents_2026-08-24_to_2026-08-25.jsonl.gz",
             "gap_sep": "snow_gap_days/snow_incidents_2026-09-13.jsonl.gz",
             "W41_refresh": "snow_refresh_2026-10-22/snow_incidents_week_2026-W41.jsonl.gz",
             "W40_refresh": "snow_refresh_2026-10-22/snow_incidents_week_2026-W40.jsonl.gz"}
MISSING_DAYS = {"2026-10-10", "2026-10-11"}      # days of the W41 refresh that count as "missing days' tickets"


# ------------------------------------------------------------------------------------------------ tickets
def short(s):
    return str(s or "").strip().lower().split(".")[0]


def load_new():
    parts = []
    for k, rel in NEW_FILES.items():
        p = K.INCOMING / rel
        if not p.exists():
            raise SystemExit(f"{rel} is not pulled yet (run scripts/pull/snow_pull.py first)")
        with gzip.open(p, "rt", encoding="utf-8") as f:
            df = pd.DataFrame([{c: r.get(c) for c in KEEP} for r in map(json.loads, f)])
        df["src"] = k
        parts.append(df)
    t = pd.concat(parts, ignore_index=True)
    t["opened_day"] = pd.to_datetime(t["opened_at"], errors="coerce").dt.normalize()
    return t.drop_duplicates("number", keep="last").reset_index(drop=True)


def load_store_tickets():
    cols = ["number", "cmdb_ci", "u_serial_number", "opened_at_ts", "pc_key_v5", "is_device_health", "category",
            "subcategory", "close_code"] + TEXT
    t = pd.concat([pd.read_parquet(f, columns=cols) for f in sorted(glob.glob(str(C.TICKETS_STORE / "2026-W*.parquet")))],
                  ignore_index=True)
    lab = pd.concat([pd.read_parquet(f, filters=[("label_version", "==", "v5")], columns=["number", "is_device_health"])
                     for f in sorted(glob.glob(str(C.TICKETS_STORE / "labels" / "*.parquet")))])
    t["dh_v4"] = t["is_device_health"].astype(bool)
    t["dh_v5"] = t["number"].map(lab.drop_duplicates("number").set_index("number")["is_device_health"]).fillna(False)\
        .astype(bool)
    t["opened_day"] = pd.to_datetime(t["opened_at_ts"]).dt.normalize()
    return t


def label_new(df):
    """v4 and v5 device-health flags for tickets the store does not have (same text cut as ingest: 1,500 characters)."""
    d = df.copy()
    for c in ("description", "close_notes"):
        d[c] = d[c].fillna("").str.slice(0, 1500)
    for c in ("short_description", "category", "subcategory", "close_code", "work_notes"):
        d[c] = d[c].fillna("")
    inc = L.label_incidents(d)
    inc["is_device_health"] = inc["is_hardware"].astype(bool)
    v5 = V.label_v5(inc)
    return inc["is_device_health"].to_numpy(), v5["is_device_health_v5"].to_numpy()


# ------------------------------------------------------------------------------------------------ the v5 link rule
class Linker:
    """scripts/build_data_store.py pc_keys(): exact full name, else a short name matching exactly one machine, else a
    serial matching exactly one machine; ambiguous machines are never linked."""

    def __init__(self, reg):
        ok = reg[~reg["ambiguous"]]
        self.short_to = ok.groupby("host")["pc_key"].agg(list)
        ex = ok.explode("serials").dropna(subset=["serials"])
        self.serial_to = ex.groupby("serials")["pc_key"].agg(lambda x: sorted(set(x)))
        self.keys_ok, self.keys_amb = set(ok["pc_key"]), set(reg.loc[reg["ambiguous"], "pc_key"])

    def link(self, ci, sn):
        ci_l, k, why = str(ci or "").strip().lower(), None, "none"
        if ci_l:
            full = A.key(ci_l, "pc")
            if full in self.keys_ok:
                k, why = full, "full name"
            elif full in self.keys_amb:
                why = "ambiguous machine"
            else:
                c = self.short_to.get(ci_l.split(".")[0], [])
                if len(c) == 1:
                    k, why = c[0], "short name"
                elif len(c) > 1:
                    why = "short name matches several machines"
        if k is None and why == "none":
            s = str(sn or "").strip().lower()
            if s and s not in JUNK:
                c = self.serial_to.get(s, [])
                if len(c) == 1:
                    k, why = c[0], "serial"
                elif len(c) > 1:
                    why = "serial matches several machines"
        return k, why

    def link_frame(self, t):
        out = [self.link(a, b) for a, b in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""))]
        return [k for k, _ in out], [w for _, w in out]


def store_registry():
    return pd.read_parquet(C.DAILY / "pcs.parquet", columns=["pc_key", "host", "serials", "ambiguous"])


def machines_from_resolve(df):
    """Rows (exact, host, serial, first_day, last_day) -> one row per machine like pc_keys(): pc_key, host, serials,
    ambiguous (case variants with disjoint serials)."""
    df = df.copy()
    df["name_l"] = df["exact"].astype(str).str.strip().str.lower()
    rows = []
    for (host, name_l), g in df.groupby(["host", "name_l"], sort=False):
        sets = [{s for s in gg["serial"].dropna() if s and s not in JUNK} for _, gg in g.groupby("exact")]
        sets = [s for s in sets if s]
        disjoint = any(not (a & b) for i, a in enumerate(sets) for b in sets[i + 1:])
        rows.append({"pc_key": A.key(name_l, "pc"), "host": host, "name_l": name_l, "ambiguous": bool(disjoint),
                     "serials": sorted(set().union(*sets)) if sets else [], "first_day": g["first_day"].min(),
                     "last_day": g["last_day"].max()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ text candidates
_TOK = re.compile(r"(?<![a-z0-9])[a-z][a-z0-9]{7,14}(?![a-z0-9])")


def shape(s):
    return re.sub(r"\d", "9", re.sub(r"[a-z]", "a", s))


def token_table(t, shapes):
    """Tokens of the text columns whose letter/digit shape is one of the PC-name shapes; per token the first and last
    day of the tickets that mention it and the ticket count."""
    seen, ok_cache, rec = None, {}, {}
    for num, day, txt in zip(t["number"], t["opened_day"], t["_text"]):
        for tok in set(_TOK.findall(txt)):
            ok = ok_cache.get(tok)
            if ok is None:
                ok = ok_cache[tok] = sum(c.isdigit() for c in tok) >= 5 and shape(tok) in shapes
            if ok:
                r = rec.get(tok)
                if r is None:
                    rec[tok] = [day, day, 1]
                else:
                    r[0], r[1], r[2] = min(r[0], day), max(r[1], day), r[2] + 1
    return pd.DataFrame([(k, *v) for k, v in rec.items()], columns=["host", "first_day", "last_day", "tickets"])


# ------------------------------------------------------------------------------------------------ steps
def validate():
    reg = store_registry()
    lk = Linker(reg)
    ex = load_store_tickets()
    s = ex[ex["number"].str[-1].isin(list("0123"))].copy()          # a 40% sample is enough
    keys, why = lk.link_frame(s)
    same = (pd.Series(keys, index=s.index).fillna("") == s["pc_key_v5"].fillna("")).mean()
    print(f"link rule vs stored pc_key_v5 on {len(s):,} tickets: identical for {same:.4%}")
    u = s[s["opened_day"].between("2026-10-05", "2026-10-09")].head(20000)
    v4, v5 = label_new(u)
    print(f"labels on {len(u):,} W41 tickets: v4 agrees {(v4 == u['dh_v4'].to_numpy()).mean():.4%}, "
          f"v5 agrees {(v5 == u['dh_v5'].to_numpy()).mean():.4%}")
    return same


def candidates():
    """Ticket sets and candidate lists shared by `resolve` and `lists`."""
    new, ex = load_new(), load_store_tickets()
    refreshed = new[new["src"].isin(["W40_refresh", "W41_refresh"])]
    brand_new = new[~new["src"].isin(["W40_refresh", "W41_refresh"]) | ~new["number"].isin(set(ex["number"]))]
    # item 3: W42-W43 tickets + the missing days' tickets (gap days, 10-11 Oct of the W41 refresh)
    miss = new[new["src"].isin(["W42", "W43", "gap_aug", "gap_sep"]) |
               (new["src"].eq("W41_refresh") & new["opened_day"].dt.strftime("%Y-%m-%d").isin(MISSING_DAYS))]
    return new, ex, refreshed, brand_new, miss


def text_frame(new, ex):
    """All W35-W43 tickets with text (refreshed text wins for W40-W41) and the v4 / v5 device-health flags."""
    ex = ex.copy()
    fresh = new.drop_duplicates("number").set_index("number")
    for c in TEXT:
        m = ex["number"].map(fresh[c])
        ex[c] = np.where(m.notna(), m, ex[c])
    only_new = new[~new["number"].isin(set(ex["number"]))].copy()
    v4, v5 = label_new(only_new)
    only_new["dh_v4"], only_new["dh_v5"] = v4, v5
    cols = ["number", "cmdb_ci", "u_serial_number", "opened_day", "dh_v4", "dh_v5"] + TEXT
    t = pd.concat([ex[cols], only_new[cols]], ignore_index=True)
    t["dh"] = t["dh_v4"] | t["dh_v5"]
    t["_text"] = t[TEXT].fillna("").astype(str).agg(" ".join, axis=1).str.lower()
    return t


def resolve():
    import bq as B
    OUT.mkdir(parents=True, exist_ok=True)
    res = OUT / "resolved_machines.csv"
    if res.exists():
        K.log(f"[resolve] {res.name} exists; not repeated")
        return
    new, ex, refreshed, brand_new, miss = candidates()
    reg = store_registry()
    host_shapes = reg["host"].map(shape).value_counts()
    shapes = set(host_shapes[host_shapes >= 20].index)
    b_hosts = {h for h in miss["cmdb_ci"].map(short) if h}
    b_serials = {str(s).strip().lower() for s in miss["u_serial_number"].fillna("")} - JUNK - {""}
    t = text_frame(new, ex)
    link_store = Linker(reg)
    un = t[t["dh"]].copy()
    un["k"] = [k for k, _ in (link_store.link(a, b) for a, b in zip(un["cmdb_ci"].fillna(""), un["u_serial_number"].fillna("")))]
    un = un[un["k"].isna()]
    tokens = token_table(un, shapes)
    store_hosts = set(reg["host"])
    tokens = tokens[~tokens["host"].isin(store_hosts)]
    K.log(f"[resolve] item 3 candidates: {len(b_hosts):,} ticket hostnames, {len(b_serials):,} serials from "
          f"{len(miss):,} tickets; item 6 candidates: {len(un):,} unlinked device-health tickets -> "
          f"{len(tokens):,} name-shaped tokens not in the store (shapes covering "
          f"{host_shapes[host_shapes >= 20].sum() / host_shapes.sum():.1%} of store hostnames)")
    tokens.to_csv(OUT / "text_tokens.csv", index=False)
    hosts = sorted(b_hosts | set(tokens["host"]))
    sql = (f"SELECT computer_name AS exact, {B_HOST} AS host, LOWER(TRIM(serial_number)) AS serial, "
           f"MIN(load_date) AS first_day, MAX(load_date) AS last_day FROM `{B.SOURCE_DATASET}.device_daily_detail` "
           f"WHERE load_date BETWEEN @start AND @end AND ({B_HOST} IN UNNEST(@hosts) OR "
           f"LOWER(TRIM(serial_number)) IN UNNEST(@serials)) GROUP BY exact, host, serial")
    params = B.scalars(start=FROM, end=END) + B.param_arrays(hosts=hosts, serials=sorted(b_serials))
    cl = B.client()
    nbytes = B.dry(cl, sql, params, "resolve_new_pcs", "lookup")
    job = B.start(cl, sql, params, "resolve_new_pcs", nbytes)
    B.finish(job, "resolve_new_pcs", nbytes)
    rows = [r for batch in B.arrow_batches(job) for r in batch]
    df = pd.DataFrame(rows, columns=["exact", "host", "serial", "first_day", "last_day"])
    df.to_csv(res, index=False)
    K.log(f"[resolve] Orion knows {df['host'].nunique():,} of {len(hosts):,} looked-up hostnames "
          f"({df['serial'].nunique():,} serials)")


B_HOST = "LOWER(SPLIT(computer_name, '.')[OFFSET(0)])"


def lists():
    new, ex, refreshed, brand_new, miss = candidates()
    reg = store_registry()
    res = pd.read_csv(OUT / "resolved_machines.csv", dtype=str)
    mach = machines_from_resolve(res)
    extra = mach[~mach["pc_key"].isin(set(reg["pc_key"]))][["pc_key", "host", "serials", "ambiguous"]]
    reg_all = pd.concat([reg, extra], ignore_index=True)
    lk = Linker(reg_all)
    store_keys = set(reg["pc_key"])
    # ---- item 3: B
    keys, why = lk.link_frame(miss)
    m = miss.assign(pc_key=keys, why=why)
    linked = m[m["pc_key"].notna()]
    new_keys = sorted(set(linked["pc_key"]) - store_keys)
    host_of = reg_all.drop_duplicates("pc_key").set_index("pc_key")["host"]
    first = linked[linked["pc_key"].isin(new_keys)].groupby("pc_key")["opened_day"].min()
    # older tickets (store) that the extended rule links to these PCs also count for "first ticket"
    bh = {host_of[k] for k in new_keys}
    bs = {s for k in new_keys for s in reg_all.set_index("pc_key").loc[k, "serials"]} if new_keys else set()
    ex_sub = ex[ex["cmdb_ci"].map(short).isin(bh) | ex["u_serial_number"].fillna("").str.strip().str.lower().isin(bs)]
    k2, _ = lk.link_frame(ex_sub)
    old_first = ex_sub.assign(pc_key=k2).dropna(subset=["pc_key"]).groupby("pc_key")["opened_day"].min()
    first = pd.concat([first, old_first[old_first.index.isin(new_keys)]]).groupby(level=0).min()
    b = pd.DataFrame({"pc_key": new_keys})
    b["host"] = b["pc_key"].map(host_of)
    b["first_ticket_day"] = b["pc_key"].map(first)
    b["start_day"] = (b["first_ticket_day"] - pd.Timedelta(days=30)).dt.strftime("%Y-%m-%d")
    b["end_day"] = END
    b["tickets_in_new_set"] = b["pc_key"].map(linked.groupby("pc_key").size())
    b["group"] = "B"
    b = b.drop_duplicates("host")
    # ---- item 6: C
    tok = pd.read_csv(OUT / "text_tokens.csv", parse_dates=["first_day", "last_day"])
    known = set(res["host"])
    store_hosts = set(reg["host"])
    c = tok[tok["host"].isin(known) & ~tok["host"].isin(store_hosts) & ~tok["host"].isin(set(b["host"]))].copy()
    c["start_day"] = (c["first_day"] - pd.Timedelta(days=30)).dt.strftime("%Y-%m-%d")
    c["end_day"] = c["last_day"].clip(upper=pd.Timestamp(END)).dt.strftime("%Y-%m-%d")
    c = c.rename(columns={"first_day": "first_mention_day", "last_day": "last_mention_day", "tickets": "tickets_naming_it"})
    c["group"] = "C"
    # a PC both in text and in the store is reported, not pulled
    in_store_named = tok[tok["host"].isin(store_hosts)]
    a = pd.DataFrame({"host": sorted(reg["host"].unique())})
    a["group"], a["start_day"], a["end_day"] = "A", A_FROM, END
    OUT.mkdir(parents=True, exist_ok=True)
    a.to_csv(OUT / "store_pcs.csv", index=False)
    b.to_csv(OUT / "new_pcs.csv", index=False)
    c.to_csv(OUT / "text_pcs.csv", index=False)
    days_b = (pd.Timestamp(END) - pd.to_datetime(b["start_day"])).dt.days + 1
    days_c = (pd.to_datetime(c["end_day"]) - pd.to_datetime(c["start_day"])).dt.days + 1
    counts = {"tickets_item3": len(miss), "tickets_item3_linked_by_rule": int(len(linked)),
              "link_kinds": linked["why"].value_counts().to_dict(),
              "pcs_linked_total": int(linked["pc_key"].nunique()), "pcs_in_store_already": int(linked["pc_key"].isin(store_keys).groupby(linked["pc_key"]).first().sum()),
              "B_new_pcs": len(b), "B_pc_days": int(days_b.sum()),
              "store_pcs_A": len(a), "C_text_named_in_orion_not_in_store": len(c), "C_pc_days": int(days_c.sum()),
              "C_text_named_already_in_store": int(in_store_named["host"].nunique()),
              "C_candidate_tokens": int(len(tok)), "C_found_in_orion_total": int(tok["host"].isin(known).sum())}
    (OUT / "counts.json").write_text(json.dumps(counts, indent=1, default=str))
    K.log("[lists] " + json.dumps(counts, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["validate", "resolve", "lists"])
    a = ap.parse_args()
    {"validate": validate, "resolve": resolve, "lists": lists}[a.step]()


if __name__ == "__main__":
    main()
