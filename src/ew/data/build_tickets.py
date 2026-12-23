"""Build the ticket store from every raw ServiceNow file (step D3).

Ported from _archive/scripts/p11g_build_tickets.py. One copy per ticket number over all files: files of a folder
are ranked (re-pulls of whole days and the D4 file 3, refresh / completeness / extension files 2, weekly and history
pulls 1, gap-day files 0); on equal rank the later file wins; refreshed copies count only for tickets opened from
the refresh start day. A ticket is written to the ISO week of its opened day, whatever folder it came from.
Each ticket gets the v4 labels (issue type, resolution, device health), the fleet link (four rules, ew.cases.link)
and the v5 labels per week (ew.cases.labels). Writes <out>/<week>.parquet, <out>/labels/<week>.parquet,
<out>/ticket_links.parquet and <out>/_build.json.

The real store was built and checked on 25 Oct; the real-data entry point is guarded like build_store.py and was NOT
run in AG3. Tested on a tiny raw fixture only. Settings: configs/data.yaml (ingest), configs/labels.yaml.
"""

from __future__ import annotations

import gzip
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from ew.cases import labels as L
from ew.cases import link as K
from ew.core import config

_ING = config.load_section("data")["ingest"]
REFRESH_PREFIXES = ("snow_refresh_", "snow_completeness_", "snow_ext_")
RERUN_PREFIXES = ("snow_repull_D3", "D4_tickets")
GAP_PREFIX = "snow_gap_days"
V5_COLUMNS = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
              "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]


def rank_of(name: str) -> int:
    k = name.split(".")[0]
    if k.startswith(RERUN_PREFIXES):
        return 3
    if k.startswith(REFRESH_PREFIXES):
        return 2
    if k.startswith(GAP_PREFIX):
        return 0
    return 1


def short_host(name) -> str:
    return str(name or "").strip().lower().split(".")[0]


def link_serials_v4(inc: pd.DataFrame, reg: pd.DataFrame) -> pd.DataFrame:
    """v4 link: a CI name that is a registry host, else the serial when it belongs to exactly one machine."""
    junk = set(_ING["JUNK_SERIALS"])
    ser = reg[["host", "serials"]].explode("serials").dropna(subset=["serials"])
    ser = ser[~ser["serials"].isin(junk)]
    owners = ser.groupby("serials")["host"].nunique()
    s2h = ser[ser["serials"].isin(owners[owners == 1].index)].drop_duplicates("serials").set_index("serials")["host"]
    inc = inc.copy()
    inc["ci_host"] = inc["host"]
    known = inc["host"].isin(set(reg["host"])).to_numpy()
    via = inc["u_serial_number"].fillna("").str.strip().str.lower().map(s2h)
    use = ~known & via.notna().to_numpy()
    inc.loc[use, "host"] = via[use]
    inc["match"] = ["hostname" if k else "serial" if u else "none" for k, u in zip(known, use)]
    return inc


def read_folder(wd: Path, registry: pd.DataFrame, refresh_from: str) -> Optional[Dict[str, Any]]:
    """One raw week folder -> deduplicated, v4-labelled tickets with ranks (not yet linked with the v5 rule)."""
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
                if f.name.startswith("snow_refresh_") and str(d.get("opened_at") or "")[:10] < refresh_from:
                    skipped += 1
                    continue
                num = d.get("number")
                if r >= rk.get(num, -1):
                    kept[num], rk[num], order[num] = d, r, fi
    if not kept:
        return None
    cols: List[str] = []
    for d in kept.values():
        for k in d:
            if k not in cols:
                cols.append(k)
    df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
    for c in cols:
        df[c] = df[c].astype("string")
    df["source_week"] = pd.Series([wd.name] * len(df), dtype="string")
    inc = pd.DataFrame([{**{k: d.get(k) for k in _ING["INCIDENT_FIELDS"]}, "host": short_host(d.get("cmdb_ci"))}
                        for d in kept.values()])
    for k in ("description", "close_notes"):
        inc[k] = inc[k].map(lambda v: str(v or "")[:1500])
    for col in ("opened_at", "resolved_at", "closed_at"):
        inc[col] = pd.to_datetime(inc[col], errors="coerce")
    for col in inc.columns:
        if inc[col].dtype == object:
            inc[col] = inc[col].astype("string")
    inc = link_serials_v4(inc, registry)
    for c in ("short_description", "category", "subcategory", "close_code"):
        inc[c] = inc[c].fillna("").astype(str)
    inc = L.label_incidents(inc)
    df["opened_at_ts"] = inc["opened_at"].to_numpy()
    df["linked_host"] = inc["host"].astype("string").to_numpy()
    df["ci_host"] = inc["ci_host"].astype("string").to_numpy()
    df["link_match"] = pd.Series(inc["match"].to_numpy(), dtype="string").to_numpy()
    df["linked"] = df["link_match"].isin(["hostname", "serial"]).to_numpy()
    df["issue_type"] = inc["issue_type"].astype("string").to_numpy()
    df["resolution"] = inc["resolution"].astype("string").to_numpy()
    df["is_device_health"] = inc["is_hardware"].astype(bool).to_numpy()
    host_key = registry.drop_duplicates("host").set_index("host")["pc_key"]
    df["pc_key_v4"] = df["linked_host"].map(host_key).where(df["linked"], None).astype("string")
    iso = df["opened_at_ts"].dt.isocalendar()
    df["_week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")
    df["_rank"] = df["number"].map(rk).astype(int)
    df["_order"] = df["number"].map(order).astype(int)
    return {"frame": df, "rows": n_rows, "unique": len(df), "skipped": skipped, "files": len(files)}


def build_ticket_store(raw_snow: Path, out_dir: Path, registry: pd.DataFrame, refresh_from: str,
                       ref_columns: Optional[List[str]] = None, log=print) -> Dict[str, Any]:
    """Raw incident folders -> weekly parquet store with labels and links. Returns the build record."""
    tmp = out_dir / "_by_folder"
    tmp.mkdir(parents=True, exist_ok=True)
    (out_dir / "labels").mkdir(parents=True, exist_ok=True)
    read_stats = {}
    for fo, wd in enumerate(sorted((raw_snow / "incidents").glob("2026-W*"))):
        out = tmp / f"{wd.name}.parquet"
        if out.exists():
            continue
        t0 = time.time()
        res = read_folder(wd, registry, refresh_from)
        if res is None:
            continue
        df = res["frame"]
        df["_order"] = fo * 100 + df["_order"]
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), out, compression="zstd")
        read_stats[wd.name] = {k: res[k] for k in ("files", "rows", "unique", "skipped")}
        read_stats[wd.name]["seconds"] = round(time.time() - t0, 2)
        log(wd.name, read_stats[wd.name])
    (out_dir / "_read_stats.json").write_text(json.dumps(read_stats, indent=1))

    lt = K.build_link_tables(registry)
    parts_files = sorted(tmp.glob("*.parquet"))
    weeks = sorted(set(pd.concat([pd.read_parquet(f, columns=["_week"]) for f in parts_files])["_week"]))
    links, stats = [], {}
    for wk in weeks:
        t0 = time.time()
        parts = [pq.read_table(f, filters=[("_week", "==", wk)]).to_pandas() for f in parts_files]
        df = pd.concat([p for p in parts if len(p)], ignore_index=True)
        df = df.sort_values(["_rank", "_order"]).drop_duplicates("number", keep="last").reset_index(drop=True)
        k, w = K.link_tickets(df.assign(cmdb_ci=df.get("cmdb_ci"), u_serial_number=df.get("u_serial_number")), lt)
        df["pc_key_v5"] = pd.Series(k, dtype="string")
        df["link_v5"] = pd.Series(w, dtype="string")
        cols = ref_columns or [c for c in df.columns if not c.startswith("_")]
        for c in cols:
            if c not in df.columns:
                df[c] = pd.Series([None] * len(df), dtype="string")
        out = df[cols].sort_values("opened_at_ts").reset_index(drop=True)
        pq.write_table(pa.Table.from_pandas(out, preserve_index=False), out_dir / f"{wk}.parquet", compression="zstd")
        t = out[V5_COLUMNS].copy()
        for c in V5_COLUMNS:
            if str(t[c].dtype) == "string":
                t[c] = t[c].fillna("").astype(str)
        t["is_device_health"] = t["is_device_health"].astype(bool)
        r = L.label_v5(t)
        L.long_table(t, r).to_parquet(out_dir / "labels" / f"{wk}.parquet", index=False, compression="zstd")
        links.append(pd.DataFrame({"number": out["number"].astype(str), "pc_key_fleet": out["pc_key_v5"].astype(object),
                                   "link_fleet": out["link_v5"].astype(str)}))
        stats[wk] = {"tickets": int(len(out)), "device_health_v4": int(out["is_device_health"].astype(bool).sum()),
                     "device_health_v5": int(r["is_device_health_v5"].sum()), "linked": int(out["pc_key_v5"].notna().sum()),
                     "seconds": round(time.time() - t0, 2)}
        log(wk, stats[wk])
    lk = pd.concat(links, ignore_index=True)
    lk["pc_key_fleet"] = lk["pc_key_fleet"].where(lk["pc_key_fleet"].notna(), None)
    lk.to_parquet(out_dir / "ticket_links.parquet", index=False)
    record = {"weeks": stats, "links": lk["link_fleet"].value_counts().to_dict()}
    (out_dir / "_build.json").write_text(json.dumps(record, indent=1))
    return record


def rebuild_real_tickets(rebuild: bool = False) -> None:
    """The real-data command. It refuses to run without rebuild=True; AG3 did not run it."""
    if not rebuild:
        raise RuntimeError("refusing to rebuild the 25 Oct ticket store: pass rebuild=True (--rebuild) only if you mean it")
    raise NotImplementedError("use build_ticket_store() with explicit folders; the real rebuild is not part of AG3")
