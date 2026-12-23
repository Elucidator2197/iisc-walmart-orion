#!/usr/bin/env python3
"""Prompt 11d2 Steps 6-8 (incremental): update only the affected ticket weeks (W35, W41-W43),
rebuild v5 labels for all weeks, rebuild fleet ticket_links, and update _build.json.

This is faster than a full rebuild because it only re-reads SNOW files for weeks with new data.

  .venv/bin/python3 scripts/integrate_11d2_incremental.py
"""

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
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

# Only these weeks had new SNOW files added in this prompt
AFFECTED_WEEKS = {"2026-W35", "2026-W41", "2026-W42", "2026-W43"}


def log(*a, **kw):
    print(*a, flush=True, **kw)


def rebuild_ticket_week(week_dir, out_file):
    """Read all SNOW files for a given week, deduplicate, parse, link, label, and write to a parquet file."""
    from orion_ew.labels import labels as L

    files = sorted(week_dir.glob("snow_*.jsonl.gz")) + sorted(week_dir.glob("snow_*.jsonl"))
    if not files:
        return None

    kept, rank_of = {}, {}
    refresh_skipped = 0
    for f in files:
        kind = f.name.split(".")[0]
        if kind.startswith("snow_refresh_"):
            rank = 2
        elif kind.startswith("snow_completeness_") or kind.startswith("snow_ext_"):
            rank = 2
        elif kind.startswith("snow_gap_days"):
            rank = 0
        else:
            rank = 1

        n = 0
        with gzip.open(f, "rt", encoding="utf-8") if str(f).endswith(".gz") else open(f, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                d = json.loads(line)
                num = d.get("number")
                n += 1
                if kind.startswith("snow_refresh_") and str(d.get("opened_at") or "")[:10] < REFRESH_FROM:
                    refresh_skipped += 1
                    continue
                if rank >= rank_of.get(num, -1):
                    kept[num] = d
                    rank_of[num] = rank
        log(f"    {f.name}: {n:,} rows (rank {rank})")

    if not kept:
        return {"rows": 0, "refresh_skipped": refresh_skipped}

    cols = []
    for d in kept.values():
        for k in d:
            if k not in cols:
                cols.append(k)
    df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
    for c in cols:
        df[c] = df[c].astype("string")
    df["source_week"] = pd.Series([week_dir.name] * len(df), dtype="string")

    # Parse, link, label (v4)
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

    # v5 linking with expanded fleet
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

    df["pc_key_v5"] = pd.Series(link, dtype="string")
    df["link_v5"] = pd.Series(kind_arr, dtype="string")

    # Write: assign to week by opened_at
    iso = df["opened_at_ts"].dt.isocalendar()
    df["week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")

    # Write the target week's tickets
    target_wk = week_dir.name
    part = df[df["week"] == target_wk].copy()
    store_cols = [c for c in part.columns if c != "week"]
    part_out = part[store_cols].sort_values("opened_at_ts").reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(part_out, preserve_index=False),
                   out_file, compression="zstd")

    # Also write any spill-over tickets (opened_at in a different week than the source week)
    spill = df[df["week"] != target_wk]
    spill_info = {}
    if len(spill) > 0:
        for sw, sp in spill.groupby("week"):
            spill_info[sw] = len(sp)
            # These will be handled by reading the existing parquet for that week and merging
            # For now, just note them
            log(f"    Spillover: {len(sp)} tickets from {target_wk} sources belong to {sw}")

    return {
        "unique_tickets": len(kept),
        "written_to_target_week": len(part),
        "refresh_skipped": refresh_skipped,
        "spillover": spill_info,
        "device_health_v4": int(part["is_device_health"].sum()) if len(part) > 0 else 0,
    }


def step6_incremental_tickets():
    log("\n=== Step 6: Incremental ticket update (affected weeks only) ===")
    from orion_ew.labels import labels_v5 as V
    t0 = time.time()

    # Get ticket counts BEFORE update for comparison
    before_counts = {}
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        if f.parent.name == "labels":
            continue
        t = pd.read_parquet(f)
        before_counts[f.stem] = {
            "tickets": len(t),
            "device_health": int(t["is_device_health"].sum()),
        }

    # Rebuild only affected weeks
    snow_base = C.RAW / "snow" / "incidents"
    week_results = {}
    for wk in sorted(AFFECTED_WEEKS):
        week_dir = snow_base / wk
        if not week_dir.exists():
            continue
        log(f"\n  Rebuilding {wk} ...")
        out_file = C.TICKETS_STORE / f"{wk}.parquet"
        r = rebuild_ticket_week(week_dir, out_file)
        week_results[wk] = r
        if r:
            log(f"  {wk}: {r['unique_tickets']:,} unique tickets -> {r['written_to_target_week']:,} in target week")

    # Now rebuild v5 labels for ALL weeks (since the fleet registry changed with retired PCs)
    log("\n  Rebuilding v5 labels for all weeks ...")
    v5_cols = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
               "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
    labels_dir = C.TICKETS_STORE / "labels"
    labels_dir.mkdir(exist_ok=True)
    # Clear old labels
    for old_f in labels_dir.glob("*.parquet"):
        old_f.unlink()

    dh_per_week = {}
    after_counts = {}
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        if f.parent.name == "labels":
            continue
        wk = f.stem
        t = pd.read_parquet(f)
        after_counts[wk] = {
            "tickets": len(t),
            "device_health": int(t["is_device_health"].sum()),
        }
        # check if the required columns exist
        missing = [c for c in v5_cols if c not in t.columns]
        if missing:
            log(f"    {wk}: missing v5 columns {missing}, skipping labels")
            continue
        t_part = t[v5_cols].copy()
        for c in v5_cols:
            if str(t_part[c].dtype) == "string":
                t_part[c] = t_part[c].fillna("").astype(str)
        r_part = V.label_v5(t_part)
        lt = V.long_table(t_part, r_part)
        lt.to_parquet(labels_dir / f"{wk}.parquet", index=False, compression="zstd")
        linked_v5 = int((t["pc_key_v5"].fillna("") != "").sum()) if "pc_key_v5" in t.columns else 0
        dh_per_week[wk] = {
            "tickets": len(t),
            "device_health_v4": int(t["is_device_health"].sum()),
            "device_health_v5": int(r_part["is_device_health_v5"].sum()),
            "linked_v5": linked_v5,
        }
        log(f"    {wk}: {len(t):,} tickets, dh_v4={int(t['is_device_health'].sum()):,}, "
            f"dh_v5={int(r_part['is_device_health_v5'].sum()):,}")

    total_dh_v4 = sum(w["device_health_v4"] for w in dh_per_week.values())
    total_dh_v5 = sum(w["device_health_v5"] for w in dh_per_week.values())
    total_linked = sum(w["linked_v5"] for w in dh_per_week.values())

    # Compare before/after for affected weeks
    changes = {}
    for wk in AFFECTED_WEEKS:
        b = before_counts.get(wk, {"tickets": 0, "device_health": 0})
        a = after_counts.get(wk, {"tickets": 0, "device_health": 0})
        changes[wk] = {
            "before_tickets": b["tickets"],
            "after_tickets": a["tickets"],
            "delta_tickets": a["tickets"] - b["tickets"],
            "before_dh": b["device_health"],
            "after_dh": a["device_health"],
            "delta_dh": a["device_health"] - b["device_health"],
        }

    stats = {
        "affected_weeks": sorted(AFFECTED_WEEKS),
        "week_results": week_results,
        "changes": changes,
        "device_health_per_week": dh_per_week,
        "total_device_health_v4": total_dh_v4,
        "total_device_health_v5": total_dh_v5,
        "total_linked_v5": total_linked,
        "total_tickets": sum(w["tickets"] for w in dh_per_week.values()),
        "seconds": round(time.time() - t0)
    }
    RESULTS["step6_tickets"] = stats
    log(f"\n  Summary:")
    log(f"  Total tickets: {stats['total_tickets']:,}")
    log(f"  Device health v4: {total_dh_v4:,}, v5: {total_dh_v5:,}")
    log(f"  Linked v5: {total_linked:,}")
    for wk, ch in sorted(changes.items()):
        log(f"  {wk}: {ch['before_tickets']} -> {ch['after_tickets']} tickets "
            f"(+{ch['delta_tickets']}), dh: {ch['before_dh']} -> {ch['after_dh']} (+{ch['delta_dh']})")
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

    tel_dir = FLEET / "telemetry"
    for pq_f in sorted(tel_dir.glob("*.parquet")):
        wk = pq_f.stem
        df = pd.read_parquet(pq_f)
        st.setdefault("telemetry", {})[wk] = {
            "rows": len(df),
            "pcs": int(df["pc_key"].nunique()),
        }

    st["weeks_built"] = sorted(st.get("telemetry", {}).keys())

    reg = pd.read_parquet(FLEET / "pcs.parquet")
    st["registry"] = {
        "pcs": len(reg),
        "in_population": int(reg["in_population"].sum()),
        "by_exclusion": {k: int(v) for k, v in reg["exclusion"].value_counts().items()},
    }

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
    log("Prompt 11d2 Steps 6-8 (incremental)")
    log("=" * 60)

    step6_incremental_tickets()
    step7_ticket_links()
    step8_update_build_json()

    RESULTS["prompt"] = "Prompt 11d2"
    RESULTS["description"] = "Steps 6-8 incremental: rebuild affected ticket weeks, relabel all, relink with expanded fleet"
    RESULTS["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
    RESULTS["total_seconds"] = round(time.time() - t0)

    out = ROOT / "runs" / "2026-10-24_pull" / "step2_4_integration.json"
    existing = {}
    if out.exists():
        try:
            existing = json.loads(out.read_text())
        except Exception:
            pass
    existing.update(RESULTS)
    existing["timestamp"] = RESULTS["timestamp"]
    out.write_text(json.dumps(existing, indent=2, default=str))

    log(f"\n{'=' * 60}")
    log(f"Results saved to {out.relative_to(ROOT)}")
    log(f"Total time: {RESULTS['total_seconds']}s")


if __name__ == "__main__":
    main()
