#!/usr/bin/env python3
"""Prompt 11g step 0a: rebuild the ticket store from every raw ServiceNow file into data/tickets_2026-10-25/
(data/tickets stays as it was).

One copy per ticket number over all files (W05-W43 week folders): rank refresh / completeness / ext copies (2) over the
weekly and history pulls (1) over gap-day copies (0), and the newest whole-day copies - the D3 re-pull of 23 Oct and
the D4 file of 24 Oct - over all (3); on equal rank the later file (folder order, then file name) wins; refreshed
copies count only for tickets opened from 28 Sep (as before). A ticket is written to the ISO week of its opened day,
whatever folder it came from (the per-week rebuild of Prompt 11d2 left such spill-over tickets out).
Each ticket gets the v4 issue type, resolution and device-health flag (labels.label_incidents), the v4 link, and the
fleet link on the new registry (data/fleet_2026-10-25/pcs.parquet; build_fleet_store.links' rule: full name, short name,
serial, PC name in the text); v5 labels per week (labels_v5.label_v5). Writes data/tickets_2026-10-25/<week>.parquet,
labels/<week>.parquet, ticket_links.parquet, _build.json.
Usage: p11g_build_tickets.py read | write
"""

import glob
import gzip
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as P  # noqa: E402
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402

OUT = P.TICKETS2
TMP = OUT / "_by_folder"
REFRESH_FROM = "2026-09-28"


def rank_of(name):
    k = name.split(".")[0]
    if k.startswith(("snow_repull_D3", "D4_tickets")):
        return 3
    if k.startswith(("snow_refresh_", "snow_completeness_", "snow_ext_")):
        return 2
    if k.startswith("snow_gap_days"):
        return 0
    return 1


def read():
    from orion_ew.labels import labels as L
    tm = P.Timer("11g step 0a tickets: read and v4-label every folder")
    TMP.mkdir(parents=True, exist_ok=True)
    folders = sorted(Path(ROOT / "data/raw/snow/incidents").glob("2026-W*"))
    stats = {}
    for fo, wd in enumerate(folders):
        out = TMP / f"{wd.name}.parquet"
        if out.exists():
            continue
        t0 = time.time()
        files = sorted(wd.glob("*.jsonl.gz")) + sorted(wd.glob("*.jsonl"))
        kept, rk, order = {}, {}, {}
        n_rows = skipped = 0
        for fi, f in enumerate(files):
            r = rank_of(f.name)
            with (gzip.open(f, "rt", encoding="utf-8") if f.suffix == ".gz" else open(f, encoding="utf-8")) as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    d = json.loads(line)
                    n_rows += 1
                    if f.name.startswith("snow_refresh_") and str(d.get("opened_at") or "")[:10] < REFRESH_FROM:
                        skipped += 1
                        continue
                    num = d.get("number")
                    if r >= rk.get(num, -1):
                        kept[num], rk[num], order[num] = d, r, fi
        cols = []
        for d in kept.values():
            for k in d:
                if k not in cols:
                    cols.append(k)
        df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
        for c in cols:
            df[c] = df[c].astype("string")
        df["source_week"] = pd.Series([wd.name] * len(df), dtype="string")
        inc = pd.DataFrame([{**{k: d.get(k) for k in I.INCIDENT_FIELDS}, "host": I.short_host(d.get("cmdb_ci"))} for d in kept.values()])
        for k in ("description", "close_notes"):
            inc[k] = inc[k].map(lambda v: str(v or "")[:1500])
        for col in ("opened_at", "resolved_at", "closed_at"):
            inc[col] = pd.to_datetime(inc[col], errors="coerce")
        for col in inc.columns:
            if inc[col].dtype == object:
                inc[col] = inc[col].astype("string")
        inc = I.link_serials(inc, pd.read_parquet(C.DEVICES))
        inc = L.label_incidents(inc)
        df["opened_at_ts"] = inc["opened_at"].to_numpy()
        df["linked_host"] = inc["host"].astype("string").to_numpy()
        df["ci_host"] = inc["ci_host"].astype("string").to_numpy()
        df["link_match"] = inc["match"].astype("string").to_numpy()
        df["linked"] = df["link_match"].isin(["hostname", "serial"]).to_numpy()
        df["issue_type"] = inc["issue_type"].astype("string").to_numpy()
        df["resolution"] = inc["resolution"].astype("string").to_numpy()
        df["is_device_health"] = inc["is_hardware"].astype(bool).to_numpy()
        daily = pd.read_parquet(C.DAILY / "pcs.parquet", columns=["host", "pc_key"]).drop_duplicates("host").set_index("host")["pc_key"]
        df["pc_key_v4"] = df["linked_host"].map(daily).where(df["linked"], None).astype("string")
        iso = df["opened_at_ts"].dt.isocalendar()
        df["_week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")
        df["_rank"] = df["number"].map(rk).astype(int)
        df["_order"] = fo * 100 + df["number"].map(order).astype(int)
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), out, compression="zstd")
        stats[wd.name] = {"files": len(files), "rows": n_rows, "unique": len(df), "refresh_rows_before_28_sep_skipped": skipped,
                          "spill_to_other_weeks": int((df["_week"] != wd.name).sum()), "seconds": round(time.time() - t0)}
        P.log(wd.name, stats[wd.name])
    p = OUT / "_read_stats.json"
    old = json.loads(p.read_text()) if p.exists() else {}
    old.update(stats)
    p.write_text(json.dumps(old, indent=1))
    tm.done({"folders": len(stats)})


def link_table(reg):
    ok = reg[~reg["ambiguous"].astype(bool)]
    keys_ok, keys_amb = set(ok["pc_key"]), set(reg.loc[reg["ambiguous"].astype(bool), "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    ser = ok[["pc_key", "serials"]].explode("serials").dropna(subset=["serials"])
    serial_to = ser.groupby("serials")["pc_key"].agg(lambda x: sorted(set(x)))
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= 6) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    return keys_ok, keys_amb, short_to, serial_to, name2pc


def link(df, lt):
    keys_ok, keys_amb, short_to, serial_to, name2pc = lt
    token = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")
    junk = set(I.JUNK_SERIALS)
    ks, ws = [], []
    for ci, sn, sd, de in zip(df["cmdb_ci"].fillna(""), df["u_serial_number"].fillna(""), df["short_description"].fillna(""), df["description"].fillna("")):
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
        ks.append(k)
        ws.append(why)
    return ks, ws


def write():
    from orion_ew.labels import labels_v5 as V
    tm = P.Timer("11g step 0a tickets: one copy per ticket, links, v5 labels")
    reg = pd.read_parquet(P.FLEET2 / "pcs.parquet")
    lt = link_table(reg)
    tmp = sorted(TMP.glob("*.parquet"))
    weeks = sorted(set(pd.concat([pd.read_parquet(f, columns=["_week"]) for f in tmp])["_week"]))
    ref_cols = pq.read_schema(ROOT / "data/tickets/2026-W33.parquet").names
    (OUT / "labels").mkdir(parents=True, exist_ok=True)
    links, stats = [], {}
    for wk in weeks:
        t0 = time.time()
        parts = [pq.read_table(f, filters=[("_week", "==", wk)]).to_pandas() for f in tmp]
        df = pd.concat([p for p in parts if len(p)], ignore_index=True)
        df = df.sort_values(["_rank", "_order"]).drop_duplicates("number", keep="last").reset_index(drop=True)
        k, w = link(df, lt)
        df["pc_key_v5"] = pd.Series(k, dtype="string")
        df["link_v5"] = pd.Series(w, dtype="string")
        for c in ref_cols:
            if c not in df.columns:
                df[c] = pd.Series([None] * len(df), dtype="string")
        out = df[ref_cols].sort_values("opened_at_ts").reset_index(drop=True)
        pq.write_table(pa.Table.from_pandas(out, preserve_index=False), OUT / f"{wk}.parquet", compression="zstd")
        v5c = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code", "work_notes",
               "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
        t = out[v5c].copy()
        for c in v5c:
            if str(t[c].dtype) == "string":
                t[c] = t[c].fillna("").astype(str)
        r = V.label_v5(t)
        V.long_table(t, r).to_parquet(OUT / "labels" / f"{wk}.parquet", index=False, compression="zstd")
        links.append(pd.DataFrame({"number": out["number"].astype(str), "pc_key_fleet": out["pc_key_v5"].astype(object), "link_fleet": out["link_v5"].astype(str)}))
        stats[wk] = {"tickets": int(len(out)), "device_health_v4": int(out["is_device_health"].astype(bool).sum()),
                     "device_health_v5": int(r["is_device_health_v5"].sum()), "linked": int(out["pc_key_v5"].notna().sum()), "seconds": round(time.time() - t0)}
        P.log(wk, stats[wk])
    lk = pd.concat(links, ignore_index=True)
    lk["pc_key_fleet"] = lk["pc_key_fleet"].where(lk["pc_key_fleet"].notna(), None)
    lk.to_parquet(OUT / "ticket_links.parquet", index=False)
    (OUT / "_build.json").write_text(json.dumps({"prompt": "Prompt 11g", "weeks": stats, "links": lk["link_fleet"].value_counts().to_dict()}, indent=1))
    P.add_rows([P.row("11g step 0a build tickets", "ticket store week rebuilt (data/tickets_2026-10-25)", "one copy per ticket over all files", wk, m, v[m], "built",
                      "data/tickets_2026-10-25/_build.json", pop="ServiceNow tickets") for wk, v in stats.items() for m in ("tickets", "device_health_v5", "linked")])
    tm.done({"weeks": len(stats)})


if __name__ == "__main__":
    {"read": read, "write": write}[sys.argv[1]]()
