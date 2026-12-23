#!/usr/bin/env python3
"""Prompt 11d2 Steps 6-8: rebuild ticket store with new SNOW files, relink, relabel, and update build.json.
Run after integrate_11d2.py has completed steps 1-5.

  .venv/bin/python3 scripts/integrate_11d2_step6.py
"""

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.data import ingest as I
from orion_ew.data import store as ST

FLEET = C.DATA / "fleet"
RESULTS = {}
REFRESH_FROM = "2026-09-28"


def log(*a, **kw):
    print(*a, flush=True, **kw)


def _read_one_snow_file(args):
    """Read a single snow file and return (file_path, week, records_dict, per_file_stats).
    Records dict: {number: (record_dict, rank)}"""
    fpath, wk = args
    kind = Path(fpath).name.split(".")[0]
    if kind.startswith("snow_refresh_"):
        rank = 2
    elif kind.startswith("snow_completeness_") or kind.startswith("snow_ext_"):
        rank = 2
    elif kind.startswith("snow_gap_days"):
        rank = 0
    else:
        rank = 1

    records = {}
    n = dup_in_file = refresh_skipped = 0
    seen_here = set()
    with gzip.open(fpath, "rt", encoding="utf-8") if str(fpath).endswith(".gz") else open(fpath, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            d = json.loads(line)
            num = d.get("number")
            n += 1
            if kind.startswith("snow_refresh_") and str(d.get("opened_at") or "")[:10] < REFRESH_FROM:
                refresh_skipped += 1
                continue
            if num in seen_here:
                dup_in_file += 1
            seen_here.add(num)
            records[num] = (d, rank)
    stats = {"rows": n, "duplicate_rows_in_file": dup_in_file, "refresh_skipped": refresh_skipped}
    return str(fpath), wk, records, stats


def step6_rebuild_tickets():
    log("\n=== Step 6: Rebuild ticket store ===")
    from orion_ew.labels import labels as L
    from orion_ew.labels import labels_v5 as V

    t0 = time.time()
    files = list(ST.snow_files())
    log(f"  Total SNOW files: {len(files)}")

    # Prepare file args
    file_args = [(str(f), ST.week_of(f)) for f in files]

    # Read all files in parallel
    log("  Reading SNOW files in parallel ...")
    t_read = time.time()
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 4)) as ex:
        results = list(ex.map(_read_one_snow_file, file_args))
    log(f"  Read {len(files)} files in {time.time() - t_read:.0f}s")

    # Merge: latest rank wins
    kept, src_week, rank_of = {}, {}, {}
    per_file = {}
    total_refresh_skipped = 0
    for fpath, wk, records, fstats in results:
        per_file[str(Path(fpath).relative_to(ROOT))] = fstats
        total_refresh_skipped += fstats["refresh_skipped"]
        for num, (d, rank) in records.items():
            if rank >= rank_of.get(num, -1):
                kept[num] = d
                src_week[num] = wk
                rank_of[num] = rank
        log(f"    {Path(fpath).name}: {fstats['rows']:,} rows (week {wk})")

    log(f"  Unique tickets after merge: {len(kept):,}")

    # Build DataFrame
    cols = []
    for d in kept.values():
        for k in d:
            if k not in cols:
                cols.append(k)
    df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
    for c in cols:
        df[c] = df[c].astype("string")
    df["source_week"] = pd.Series([src_week[n] for n in df["number"]], dtype="string")

    # Parse, link, label v4 (same as build_data_store.tickets)
    log("  Parsing and linking tickets (v4) ...")
    inc = pd.DataFrame([{**{k: d.get(k) for k in I.INCIDENT_FIELDS}, "host": I.short_host(d.get("cmdb_ci"))}
                        for d in kept.values()])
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

    # pc_key_v4
    daily_pcs = C.DAILY / "pcs.parquet"
    if daily_pcs.exists():
        dreg = pd.read_parquet(daily_pcs, columns=["host", "pc_key"])
        host_key = dreg.drop_duplicates("host").set_index("host")["pc_key"]
        v4_key = df["linked_host"].map(host_key)
        df["pc_key_v4"] = v4_key.where(df["linked"], None).astype("string")
    else:
        df["pc_key_v4"] = pd.Series([None] * len(df), dtype="string")

    # v5 linking with the expanded registry (including retired PCs)
    log("  Linking tickets (v5) with expanded fleet ...")
    reg = pd.read_parquet(FLEET / "pcs.parquet")
    ok = reg[~reg["ambiguous"]]
    keys_ok = set(ok["pc_key"])
    keys_amb = set(reg.loc[reg["ambiguous"], "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    serial_to = ok.explode("serials").dropna(subset=["serials"]).groupby("serials")["pc_key"].agg(
        lambda x: sorted(set(x)))
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= 6) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    token = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")
    junk = set(I.JUNK_SERIALS)

    link = [None] * len(df)
    kind_arr = ["none"] * len(df)
    v5_stats = Counter()

    for i, (ci, sn, sd, de) in enumerate(zip(
            df["cmdb_ci"].fillna(""), df["u_serial_number"].fillna(""),
            df["short_description"].fillna(""), df["description"].fillna(""))):
        ci_l = str(ci).strip().lower()
        k, why = None, "none"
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
        link[i] = k
        kind_arr[i] = why
        v5_stats[why] += 1

    df["pc_key_v5"] = pd.Series(link, dtype="string")
    df["link_v5"] = pd.Series(kind_arr, dtype="string")

    # Write ticket store
    iso = df["opened_at_ts"].dt.isocalendar()
    df["week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")

    out = C.TICKETS_STORE
    # Remove old ticket files
    log("  Writing ticket store ...")
    for old_f in out.glob("*.parquet"):
        old_f.unlink()

    store_cols = [c for c in df.columns if c != "week"]
    for wk, part in df.groupby("week"):
        part_out = part[store_cols].sort_values("opened_at_ts").reset_index(drop=True)
        pq.write_table(pa.Table.from_pandas(part_out, preserve_index=False),
                       out / f"{wk}.parquet", compression="zstd")

    # Rebuild v5 labels
    log("  Rebuilding v5 labels ...")
    v5_cols = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
               "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
    (out / "labels").mkdir(exist_ok=True)
    # Remove old label files
    for old_f in (out / "labels").glob("*.parquet"):
        old_f.unlink()

    dh_per_week = {}
    for wk, part in df.groupby("week"):
        t_part = part[v5_cols].copy()
        for c in v5_cols:
            if str(t_part[c].dtype) == "string":
                t_part[c] = t_part[c].fillna("").astype(str)
        r_part = V.label_v5(t_part)
        lt = V.long_table(t_part, r_part)
        lt.to_parquet(out / "labels" / f"{wk}.parquet", index=False, compression="zstd")
        dh_per_week[wk] = {
            "tickets": len(part),
            "device_health_v4": int(part["is_device_health"].sum()),
            "device_health_v5": int(r_part["is_device_health_v5"].sum()),
            "linked_v5": int((part["pc_key_v5"].fillna("") != "").sum()),
        }

    total_dh_v4 = sum(w["device_health_v4"] for w in dh_per_week.values())
    total_dh_v5 = sum(w["device_health_v5"] for w in dh_per_week.values())
    total_linked = sum(w["linked_v5"] for w in dh_per_week.values())
    stats = {
        "unique_tickets": len(df),
        "snow_files_read": len(files),
        "refresh_rows_skipped_opened_before_28_sep": total_refresh_skipped,
        "v5_link_stats": dict(v5_stats),
        "device_health_per_week": dh_per_week,
        "total_device_health_v4": total_dh_v4,
        "total_device_health_v5": total_dh_v5,
        "total_linked_v5": total_linked,
        "seconds": round(time.time() - t0)
    }
    RESULTS["step6_tickets"] = stats
    log(f"  Unique tickets: {len(df):,}")
    log(f"  Device health v4: {total_dh_v4:,}, v5: {total_dh_v5:,}")
    log(f"  Linked v5: {total_linked:,}")
    log(f"  v5 link breakdown: {dict(v5_stats)}")
    return stats


def step7_ticket_links():
    log("\n=== Step 7: Rebuild fleet ticket_links.parquet ===")
    t0 = time.time()
    reg = pd.read_parquet(FLEET / "pcs.parquet")
    ok = reg[~reg["ambiguous"]]
    keys_ok, keys_amb = set(ok["pc_key"]), set(reg.loc[reg["ambiguous"], "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    serial_to = ok.explode("serials").dropna(subset=["serials"]).groupby("serials")["pc_key"].agg(
        lambda x: sorted(set(x)))
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= 6) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    token = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")
    junk = set(I.JUNK_SERIALS)

    out_rows, stats = [], defaultdict(int)
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        if f.parent.name == "labels":
            continue
        t = pd.read_parquet(f, columns=["number", "cmdb_ci", "u_serial_number", "short_description", "description"])
        for num, ci, sn, sd, de in zip(t["number"], t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna(""),
                                       t["short_description"].fillna(""), t["description"].fillna("")):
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
            stats[why] += 1
            out_rows.append((str(num), k, why))

    lk = pd.DataFrame(out_rows, columns=["number", "pc_key_fleet", "link_fleet"]).drop_duplicates("number", keep="last")
    lk.to_parquet(FLEET / "ticket_links.parquet", index=False)

    link_stats = dict(stats)
    RESULTS["step7_ticket_links"] = link_stats
    log(f"  Ticket links rebuilt: {len(lk):,} tickets")
    log(f"  Link breakdown: {link_stats}")
    log(f"  Time: {round(time.time() - t0)}s")
    return link_stats


def step8_update_build_json():
    log("\n=== Step 8: Update _build.json ===")
    bj = FLEET / "_build.json"
    st = json.loads(bj.read_text()) if bj.exists() else {}

    # Update telemetry stats
    tel_dir = FLEET / "telemetry"
    for pq_f in sorted(tel_dir.glob("*.parquet")):
        wk = pq_f.stem
        df = pd.read_parquet(pq_f)
        st.setdefault("telemetry", {})[wk] = {
            "rows": len(df),
            "pcs": int(df["pc_key"].nunique()),
        }

    st["weeks_built"] = sorted(st.get("telemetry", {}).keys())

    # Update registry
    reg = pd.read_parquet(FLEET / "pcs.parquet")
    st["registry"] = {
        "pcs": len(reg),
        "in_population": int(reg["in_population"].sum()),
        "by_exclusion": {k: int(v) for k, v in reg["exclusion"].value_counts().items()},
    }

    # Update links
    if "step7_ticket_links" in RESULTS:
        st["links"] = RESULTS["step7_ticket_links"]

    st["prompt_11d2_integration"] = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    bj.write_text(json.dumps(st, indent=1, default=str))
    log(f"  _build.json updated")
    return st


def main():
    t0 = time.time()
    log("Prompt 11d2 Steps 6-8 (tickets, links, build.json)")
    log("=" * 60)

    step6_rebuild_tickets()
    step7_ticket_links()
    step8_update_build_json()

    RESULTS["prompt"] = "Prompt 11d2"
    RESULTS["description"] = "Steps 6-8: rebuild tickets with new SNOW files, relink with expanded fleet, relabel"
    RESULTS["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
    RESULTS["total_seconds"] = round(time.time() - t0)

    # Merge with existing integration results if they exist
    out = ROOT / "runs" / "2026-10-24_pull" / "step2_4_integration.json"
    existing = {}
    if out.exists():
        try:
            existing = json.loads(out.read_text())
        except Exception:
            pass
    existing.update(RESULTS)
    existing["timestamp"] = RESULTS["timestamp"]
    existing["total_seconds_steps6_8"] = RESULTS["total_seconds"]
    out.write_text(json.dumps(existing, indent=2, default=str))

    log(f"\n{'=' * 60}")
    log(f"Results saved to {out.relative_to(ROOT)}")
    log(f"Total time: {RESULTS['total_seconds']}s")


if __name__ == "__main__":
    main()
