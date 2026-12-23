#!/usr/bin/env python3
"""Prompt 11d2, Steps 2-4 integration: file new SNOW ticket data, build retired-PC telemetry,
update pcs.parquet with fleet details, and rebuild ticket_links.

  .venv/bin/python3 scripts/integrate_11d2.py

Steps:
  1. File SNOW tickets into data/raw/snow/incidents/ (sha256 verified move)
  2. File retired PC readings into data/raw/orion/core_readings_daily/ (sha256 verified copy)
  3. Build retired PC telemetry into data/fleet/telemetry/ (extend existing weekly parquets)
  4. Add retired PCs to data/fleet/pcs.parquet
  5. Merge fleet details into data/fleet/pcs.parquet
  6. Rebuild tickets store (data/tickets/) with all snow files, then relabel + relink
  7. Rebuild data/fleet/ticket_links.parquet with the enlarged fleet registry
  8. Update data/fleet/_build.json
  9. Write results to runs/2026-10-24_pull/step2_4_integration.json
"""

import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.data import ingest as I
from orion_ew.data import store as ST

FLEET = C.DATA / "fleet"
INCOMING = C.DATA / "incoming"
RESULTS = {}


def log(*a, **kw):
    print(*a, flush=True, **kw)


def sha256(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


# ────────────────────────────────────────────────────────────────────────────────
# STEP 1: File SNOW tickets into data/raw/snow/incidents/
# ────────────────────────────────────────────────────────────────────────────────
def step1_file_snow():
    log("\n=== Step 1: File SNOW tickets ===")
    moves = []

    # 1a. Completeness file: Aug 26 -> W35
    src = INCOMING / "snow_completeness" / "snow_completeness_2026-08-26.jsonl.gz"
    dst = C.RAW / "snow" / "incidents" / "2026-W35" / "snow_completeness_2026-08-26.jsonl.gz"
    if src.exists():
        moves.append((src, dst, "completeness re-pull for Aug 26 (W35)"))

    # 1b. Refresh files W41-W43
    refresh_dir = INCOMING / "snow_refresh_2026-10-24"
    for wk in ["W41", "W42", "W43"]:
        src = refresh_dir / f"snow_incidents_week_2026-{wk}.jsonl.gz"
        dst = C.RAW / "snow" / "incidents" / f"2026-{wk}" / "snow_refresh_2026-10-24.jsonl.gz"
        if src.exists():
            moves.append((src, dst, f"refresh {wk}"))

    # 1c. W43 extension (Oct 22-24): file into W43 as snow_ext_2026-10-24
    src = INCOMING / "snow_incidents_week_2026-W43_ext.jsonl.gz"
    dst = C.RAW / "snow" / "incidents" / "2026-W43" / "snow_ext_2026-10-24.jsonl.gz"
    if src.exists():
        moves.append((src, dst, "W43 extension (Oct 22-24)"))

    stats = {"files": [], "total_bytes": 0}
    for src, dst, desc in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        h_before = sha256(src)
        size = src.stat().st_size
        if dst.exists():
            log(f"  SKIP (already filed): {dst.name}")
            continue
        shutil.copy2(src, dst)
        h_after = sha256(dst)
        if h_before != h_after:
            sys.exit(f"CHECKSUM MISMATCH: {src} -> {dst}")
        stats["files"].append({"src": str(src.relative_to(ROOT)),
                                "dst": str(dst.relative_to(ROOT)),
                                "description": desc,
                                "bytes": size,
                                "sha256": h_before})
        stats["total_bytes"] += size
        log(f"  Filed: {dst.name} ({size / 1e6:.1f} MB) [{desc}]")

    stats["count"] = len(stats["files"])
    stats["total_mb"] = round(stats["total_bytes"] / 1e6, 1)
    RESULTS["step1_file_snow"] = stats
    log(f"  Total: {stats['count']} files, {stats['total_mb']} MB")
    return stats


# ────────────────────────────────────────────────────────────────────────────────
# STEP 2: File retired PC readings into raw store
# ────────────────────────────────────────────────────────────────────────────────
def step2_file_readings():
    log("\n=== Step 2: File retired PC readings into data/raw/orion/core_readings_daily/ ===")
    readings_dir = INCOMING / "retired_pcs" / "readings"
    stats = {"files": 0, "total_bytes": 0}
    for f in sorted(readings_dir.glob("core_readings_*.jsonl.gz")):
        m = re.search(r"(\d{4}-W\d{2})", f.name)
        if not m:
            continue
        wk = m.group(1)
        dst_dir = C.RAW / "orion" / "core_readings_daily" / wk
        dst = dst_dir / "retired_pcs.jsonl.gz"
        if dst.exists():
            log(f"  SKIP (already filed): {dst.name} in {wk}")
            continue
        dst_dir.mkdir(parents=True, exist_ok=True)
        h_before = sha256(f)
        shutil.copy2(f, dst)
        h_after = sha256(dst)
        if h_before != h_after:
            sys.exit(f"CHECKSUM MISMATCH: {f} -> {dst}")
        stats["files"] += 1
        stats["total_bytes"] += f.stat().st_size
        log(f"  Filed: {wk}/retired_pcs.jsonl.gz ({f.stat().st_size / 1e6:.1f} MB)")
    stats["total_mb"] = round(stats["total_bytes"] / 1e6, 1)
    RESULTS["step2_file_readings"] = stats
    log(f"  Total: {stats['files']} files, {stats['total_mb']} MB")
    return stats


# ────────────────────────────────────────────────────────────────────────────────
# STEP 3: Build retired PC telemetry into data/fleet/telemetry/
# ────────────────────────────────────────────────────────────────────────────────
def step3_build_telemetry():
    log("\n=== Step 3: Build retired PC telemetry ===")
    # Read the retired PCs manifest for first_day/last_day
    retired_csv = INCOMING / "retired_pcs" / "retired_pcs.csv.gz"
    retired_pcs = {}
    with gzip.open(retired_csv, "rt") as f:
        for row in csv.DictReader(f):
            retired_pcs[row["host"].lower()] = {
                "chassis_type": row["chassis_type"],
                "first_day": row["first_day"],
                "last_day": row["last_day"]
            }
    log(f"  Retired PCs in manifest: {len(retired_pcs)}")

    readings_dir = INCOMING / "retired_pcs" / "readings"
    metrics = list(C.METRICS)
    tel_dir = FLEET / "telemetry"

    week_stats = {}
    for f in sorted(readings_dir.glob("core_readings_*.jsonl.gz")):
        m = re.search(r"(\d{4}-W\d{2})", f.name)
        if not m:
            continue
        wk = m.group(1)
        t0 = time.time()

        # Read the retired PC readings for this week
        rows = []
        with gzip.open(f, "rt") as fh:
            for line in fh:
                if not line.strip():
                    continue
                d = json.loads(line)
                host_raw = d.get("computer_name", "")
                host = host_raw.lower().strip()
                if not host:
                    continue
                day = str(d.get("load_date", ""))[:10]
                if len(day) != 10:
                    continue
                pc_key = A.key(host, "pc")
                short_host = host.split(".")[0]
                row = {"pc_key": pc_key, "host": short_host, "date": day}
                for metric in metrics:
                    val = d.get(metric)
                    if val is None or str(val).lower() in ("none", "null", ""):
                        row[metric] = np.nan
                    else:
                        try:
                            row[metric] = float(val)
                        except (ValueError, TypeError):
                            row[metric] = np.nan
                row["pulls"] = "retired_pcs"
                rows.append(row)

        if not rows:
            continue

        new_df = pd.DataFrame(rows)
        new_df["date"] = pd.to_datetime(new_df["date"])
        for metric in metrics:
            new_df[metric] = new_df[metric].astype("float32")

        # Aggregate: one row per pc_key per date (max of each metric)
        agg_cols = {m: "max" for m in metrics}
        agg_cols["host"] = "first"
        agg_cols["pulls"] = "first"
        new_df = new_df.groupby(["pc_key", "date"], as_index=False).agg(agg_cols)

        existing_pq = tel_dir / f"{wk}.parquet"
        if existing_pq.exists():
            existing = pd.read_parquet(existing_pq)
            # Only add PCs not already in the existing telemetry
            existing_keys = set(existing["pc_key"].unique())
            new_only = new_df[~new_df["pc_key"].isin(existing_keys)]
            if len(new_only) > 0:
                combined = pd.concat([existing, new_only], ignore_index=True)
                combined.sort_values(["pc_key", "date"]).to_parquet(existing_pq, index=False, compression="zstd")
                week_stats[wk] = {"existing_rows": len(existing), "new_rows": len(new_only),
                                  "total_rows": len(combined), "new_pcs": int(new_only["pc_key"].nunique()),
                                  "seconds": round(time.time() - t0, 1)}
                log(f"  {wk}: +{len(new_only)} rows ({new_only['pc_key'].nunique()} retired PCs) "
                    f"-> {len(combined)} total ({combined['pc_key'].nunique()} PCs)")
            else:
                week_stats[wk] = {"existing_rows": len(existing), "new_rows": 0,
                                  "total_rows": len(existing), "new_pcs": 0,
                                  "seconds": round(time.time() - t0, 1)}
                log(f"  {wk}: no new PCs to add (all already present)")
        else:
            # New week file: just the retired PCs
            new_df = new_df[["pc_key", "host", "date"] + metrics + ["pulls"]]
            new_df.sort_values(["pc_key", "date"]).to_parquet(existing_pq, index=False, compression="zstd")
            week_stats[wk] = {"existing_rows": 0, "new_rows": len(new_df),
                              "total_rows": len(new_df), "new_pcs": int(new_df["pc_key"].nunique()),
                              "seconds": round(time.time() - t0, 1)}
            log(f"  {wk}: created with {len(new_df)} rows ({new_df['pc_key'].nunique()} PCs)")

    total_new = sum(v["new_rows"] for v in week_stats.values())
    total_new_pcs = sum(v["new_pcs"] for v in week_stats.values())
    RESULTS["step3_build_telemetry"] = {
        "weeks_updated": len(week_stats),
        "total_new_rows": total_new,
        "per_week": week_stats
    }
    log(f"  Total: {len(week_stats)} weeks updated, {total_new} new rows added")
    return week_stats


# ────────────────────────────────────────────────────────────────────────────────
# STEP 4: Add retired PCs to data/fleet/pcs.parquet
# ────────────────────────────────────────────────────────────────────────────────
def step4_add_retired_pcs():
    log("\n=== Step 4: Add retired PCs to pcs.parquet ===")
    retired_csv = INCOMING / "retired_pcs" / "retired_pcs.csv.gz"
    pcs_pq = FLEET / "pcs.parquet"
    reg = pd.read_parquet(pcs_pq)
    existing_keys = set(reg["pc_key"].values)

    new_rows = []
    with gzip.open(retired_csv, "rt") as f:
        for row in csv.DictReader(f):
            host = row["host"].lower().strip()
            pc_key = A.key(host, "pc")
            if pc_key in existing_keys:
                continue
            new_rows.append({
                "pc_key": pc_key,
                "host": host.split(".")[0],
                "case_variants": 1,
                "ambiguous": False,
                "serials": [],
                "first_day": row["first_day"],
                "last_day": row["last_day"],
                "is_virtual": "",
                "model": "",
                "manufacturer": "",
                "chassis_type": row["chassis_type"],
                "operating_system": "",
                "names_for_short_host": 1,
                "exclusion": "retired",
                "in_population": row["chassis_type"] in [
                    "All-in-One", "Convertible", "Desktop", "Laptop",
                    "Lunch Box", "Mini PC", "Mini Tower", "Notebook", "Space Saving"
                ],
            })
            existing_keys.add(pc_key)

    if new_rows:
        new_df = pd.DataFrame(new_rows)
        # Ensure same dtypes
        for col in reg.columns:
            if col in new_df.columns:
                new_df[col] = new_df[col].astype(reg[col].dtype)
        combined = pd.concat([reg, new_df], ignore_index=True)
        combined.to_parquet(pcs_pq, index=False)
        log(f"  Added {len(new_rows)} retired PCs -> {len(combined)} total PCs")
        # Count in_population among new
        in_pop = sum(1 for r in new_rows if r["in_population"])
        RESULTS["step4_retired_pcs"] = {
            "existing_pcs": len(reg),
            "new_retired_pcs": len(new_rows),
            "new_in_population": in_pop,
            "total_pcs": len(combined),
            "chassis_distribution": Counter(r["chassis_type"] for r in new_rows)
        }
    else:
        log("  No new retired PCs to add (all already present)")
        RESULTS["step4_retired_pcs"] = {"existing_pcs": len(reg), "new_retired_pcs": 0, "total_pcs": len(reg)}

    return RESULTS["step4_retired_pcs"]


# ────────────────────────────────────────────────────────────────────────────────
# STEP 5: Merge fleet details into pcs.parquet
# ────────────────────────────────────────────────────────────────────────────────
def step5_fleet_details():
    log("\n=== Step 5: Merge fleet details into pcs.parquet ===")
    details_file = C.RAW / "orion" / "_pulls" / "2026-10-24" / "fleet_details" / "fleet_details.csv.gz"
    if not details_file.exists():
        log("  Fleet details file not found, skipping")
        RESULTS["step5_fleet_details"] = {"status": "skipped", "reason": "file not found"}
        return

    pcs_pq = FLEET / "pcs.parquet"
    reg = pd.read_parquet(pcs_pq)

    # Read fleet details
    details = []
    with gzip.open(details_file, "rt") as f:
        for row in csv.DictReader(f):
            host = row["host"].lower().strip()
            if not host or host in ("/etc/localtime",):
                continue
            pc_key = A.key(host, "pc")
            details.append({
                "pc_key": pc_key,
                "fd_country": row.get("country", ""),
                "fd_device_role_type": row.get("device_role_type", ""),
                "fd_manufacturer": row.get("manufacturer", ""),
                "fd_model": row.get("model", ""),
            })

    det_df = pd.DataFrame(details).drop_duplicates("pc_key", keep="last")
    # clean: "Not Available in Tanium" etc -> ""
    for col in ["fd_country", "fd_device_role_type"]:
        det_df.loc[det_df[col].isin(["Not Available in Tanium", "Empty string found",
                                     "Tanium reports no results", "Not Provided", "[no results]"]), col] = ""

    # Merge: add the fleet details columns to pcs.parquet
    before_cols = list(reg.columns)
    reg = reg.merge(det_df, on="pc_key", how="left")

    # If manufacturer is empty in reg, fill from fleet details
    empty_mfr = (reg["manufacturer"].fillna("") == "") & (reg["fd_manufacturer"].fillna("") != "")
    reg.loc[empty_mfr, "manufacturer"] = reg.loc[empty_mfr, "fd_manufacturer"]
    empty_model = (reg["model"].fillna("") == "") & (reg["fd_model"].fillna("") != "")
    reg.loc[empty_model, "model"] = reg.loc[empty_model, "fd_model"]

    # Rename fd_ columns
    reg = reg.rename(columns={"fd_country": "country", "fd_device_role_type": "device_role_type"})
    reg = reg.drop(columns=["fd_manufacturer", "fd_model"], errors="ignore")

    reg.to_parquet(pcs_pq, index=False)

    matched = det_df["pc_key"].isin(set(reg["pc_key"])).sum()
    has_country = (reg["country"].fillna("") != "").sum()
    has_role = (reg["device_role_type"].fillna("") != "").sum()
    stats = {
        "fleet_detail_rows": len(det_df),
        "matched_to_pcs": int(matched),
        "pcs_with_country": int(has_country),
        "pcs_with_device_role_type": int(has_role),
        "manufacturer_filled": int(empty_mfr.sum()),
        "model_filled": int(empty_model.sum()),
        "total_pcs": len(reg)
    }
    RESULTS["step5_fleet_details"] = stats
    log(f"  Matched {matched} fleet detail rows to pcs.parquet")
    log(f"  PCs with country: {has_country}, with device_role_type: {has_role}")
    log(f"  Manufacturer filled: {int(empty_mfr.sum())}, model filled: {int(empty_model.sum())}")
    return stats


# ────────────────────────────────────────────────────────────────────────────────
# STEP 6: Rebuild tickets store with all SNOW files, relabel, relink
# ────────────────────────────────────────────────────────────────────────────────
def step6_rebuild_tickets():
    log("\n=== Step 6: Rebuild ticket store ===")
    from orion_ew.labels import labels as L
    from orion_ew.labels import labels_v5 as V

    t0 = time.time()
    files = list(ST.snow_files())
    log(f"  Total SNOW files: {len(files)}")

    # Record which files are from this integration (the new ones)
    new_file_patterns = ["snow_completeness_", "snow_refresh_2026-10-24", "snow_ext_2026-10-24"]

    REFRESH_FROM = "2026-09-28"
    kept, src_week, per_file, rank_of = {}, {}, {}, {}
    refresh_skipped = 0

    for f in files:
        wk = ST.week_of(f)
        kind = Path(f).name.split(".")[0]
        # Rank: refresh > completeness > ext > week_pull > gap_days
        if kind.startswith("snow_refresh_"):
            rank = 2
        elif kind.startswith("snow_completeness_") or kind.startswith("snow_ext_"):
            rank = 2  # Treat completeness re-pulls and extensions like refresh (latest data)
        elif kind.startswith("snow_gap_days"):
            rank = 0
        else:
            rank = 1

        n = dup_in_file = replaced = 0
        seen_here = set()
        with ST.open_text(f) as fh:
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
                elif num in kept:
                    replaced += 1
                seen_here.add(num)
                if rank >= rank_of.get(num, -1):
                    kept[num] = d
                    src_week[num] = wk
                    rank_of[num] = rank
        per_file[str(Path(f).relative_to(ROOT))] = {
            "rows": n, "duplicate_rows_in_file": dup_in_file,
            "already_in_an_earlier_week_file": replaced,
            "is_new": any(p in str(f) for p in new_file_patterns)
        }
        log(f"  Read {Path(f).name}: {n:,} rows (week {wk})")

    cols = []
    for d in kept.values():
        for k in d:
            if k not in cols:
                cols.append(k)
    df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
    for c in cols:
        df[c] = df[c].astype("string")
    df["source_week"] = pd.Series([src_week[n] for n in df["number"]], dtype="string")

    # Parse, link, label (same as build_data_store.tickets)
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

    # v5 linking with the expanded registry (including retired PCs)
    reg = pd.read_parquet(FLEET / "pcs.parquet")
    ok = reg[~reg["ambiguous"]]
    keys_ok = set(ok["pc_key"])
    keys_amb = set(reg.loc[reg["ambiguous"], "pc_key"])
    short_to = ok.groupby("host")["pc_key"].agg(list)
    serial_to = ok.explode("serials").dropna(subset=["serials"]).groupby("serials")["pc_key"].agg(
        lambda x: sorted(set(x)))

    # Text links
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

    # pc_key_v4: the v4 link, from linked_host -> pc_key via the daily pcs registry
    daily_pcs = C.DAILY / "pcs.parquet"
    if daily_pcs.exists():
        dreg = pd.read_parquet(daily_pcs, columns=["host", "pc_key"])
        host_key = dreg.drop_duplicates("host").set_index("host")["pc_key"]
        v4_key = df["linked_host"].map(host_key)
        df["pc_key_v4"] = v4_key.where(df["linked"], None).astype("string")
    else:
        df["pc_key_v4"] = pd.Series([None] * len(df), dtype="string")
    df["pc_key_v5"] = pd.Series(link, dtype="string")
    df["link_v5"] = pd.Series(kind_arr, dtype="string")

    # Write ticket store week by week (same structure as build_data_store: 117 columns, no v5 label columns
    # in the main parquet - those go in data/tickets/labels/)
    iso = df["opened_at_ts"].dt.isocalendar()
    df["week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")

    out = C.TICKETS_STORE
    # Remove old ticket files, rewrite
    for old_f in out.glob("*.parquet"):
        old_f.unlink()

    import pyarrow as pa
    import pyarrow.parquet as pq

    store_cols = [c for c in df.columns if c != "week" and c not in ("issue_type_v5", "is_device_health_v5")]
    for wk, part in df.groupby("week"):
        part_out = part[store_cols].sort_values("opened_at_ts").reset_index(drop=True)
        pq.write_table(pa.Table.from_pandas(part_out, preserve_index=False),
                       out / f"{wk}.parquet", compression="zstd")

    # Rebuild v5 labels
    v5_cols = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
               "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
    (out / "labels").mkdir(exist_ok=True)
    # Also collect v5 stats by week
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
        "refresh_rows_skipped_opened_before_28_sep": refresh_skipped,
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


# ────────────────────────────────────────────────────────────────────────────────
# STEP 7: Rebuild fleet ticket_links.parquet
# ────────────────────────────────────────────────────────────────────────────────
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


# ────────────────────────────────────────────────────────────────────────────────
# STEP 8: Update _build.json
# ────────────────────────────────────────────────────────────────────────────────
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
        "retired_pcs_added": RESULTS.get("step4_retired_pcs", {}).get("new_retired_pcs", 0),
        "fleet_details_matched": RESULTS.get("step5_fleet_details", {}).get("matched_to_pcs", 0),
    }

    bj.write_text(json.dumps(st, indent=1, default=str))
    RESULTS["step8_build_json"] = {"status": "updated"}
    log(f"  _build.json updated")
    return st


# ────────────────────────────────────────────────────────────────────────────────
# MAIN
# ────────────────────────────────────────────────────────────────────────────────
def main():
    t0 = time.time()
    log("Prompt 11d2 Steps 2-4 Integration")
    log("=" * 60)

    step1_file_snow()
    step2_file_readings()
    step3_build_telemetry()
    step4_add_retired_pcs()
    step5_fleet_details()
    step6_rebuild_tickets()
    step7_ticket_links()
    step8_update_build_json()

    RESULTS["prompt"] = "Prompt 11d2"
    RESULTS["description"] = "Steps 2-4 integration: file tickets, build retired PC telemetry, merge fleet details, relabel tickets"
    RESULTS["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
    RESULTS["total_seconds"] = round(time.time() - t0)

    out = ROOT / "runs" / "2026-10-24_pull" / "step2_4_integration.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(RESULTS, indent=2, default=str))
    log(f"\n{'=' * 60}")
    log(f"Results saved to {out.relative_to(ROOT)}")
    log(f"Total time: {RESULTS['total_seconds']}s")


if __name__ == "__main__":
    main()
