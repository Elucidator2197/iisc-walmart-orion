#!/usr/bin/env python3
"""Prompt 11d2: Finish remaining steps after the incremental script timed out.
Completes: labels for W41-W43, ticket_links, _build.json, and result file.

  .venv/bin/python3 scripts/integrate_11d2_finish.py
"""

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.data import ingest as I

FLEET = C.DATA / "fleet"
RESULTS = {}


def log(*a, **kw):
    print(*a, flush=True, **kw)


def finish_labels():
    """Rebuild v5 labels for weeks that are missing or need updating."""
    from orion_ew.labels import labels_v5 as V
    log("\n=== Finish v5 labels ===")
    v5_cols = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
               "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
    labels_dir = C.TICKETS_STORE / "labels"
    labels_dir.mkdir(exist_ok=True)

    dh_per_week = {}
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        if f.parent.name == "labels":
            continue
        wk = f.stem
        label_f = labels_dir / f"{wk}.parquet"
        # Only rebuild if missing or ticket file is newer than label file
        if label_f.exists() and label_f.stat().st_mtime >= f.stat().st_mtime:
            # Read existing label to get stats
            t = pd.read_parquet(f)
            lt = pd.read_parquet(label_f)
            v5_dh = lt[lt["label_version"] == "v5"]["is_device_health"].sum() if "label_version" in lt.columns else 0
            linked_v5 = int((t["pc_key_v5"].fillna("") != "").sum()) if "pc_key_v5" in t.columns else 0
            dh_per_week[wk] = {
                "tickets": len(t),
                "device_health_v4": int(t["is_device_health"].sum()),
                "device_health_v5": int(v5_dh),
                "linked_v5": linked_v5,
            }
            log(f"  {wk}: labels up to date (skipped)")
            continue

        t = pd.read_parquet(f)
        missing = [c for c in v5_cols if c not in t.columns]
        if missing:
            log(f"  {wk}: missing columns {missing}, skipping")
            continue

        t_part = t[v5_cols].copy()
        for c in v5_cols:
            if str(t_part[c].dtype) == "string":
                t_part[c] = t_part[c].fillna("").astype(str)
        r_part = V.label_v5(t_part)
        lt = V.long_table(t_part, r_part)
        lt.to_parquet(label_f, index=False, compression="zstd")
        linked_v5 = int((t["pc_key_v5"].fillna("") != "").sum()) if "pc_key_v5" in t.columns else 0
        dh_per_week[wk] = {
            "tickets": len(t),
            "device_health_v4": int(t["is_device_health"].sum()),
            "device_health_v5": int(r_part["is_device_health_v5"].sum()),
            "linked_v5": linked_v5,
        }
        log(f"  {wk}: {len(t):,} tickets, dh_v4={int(t['is_device_health'].sum()):,}, "
            f"dh_v5={int(r_part['is_device_health_v5'].sum()):,}")

    RESULTS["labels"] = dh_per_week
    return dh_per_week


def rebuild_ticket_links():
    log("\n=== Rebuild fleet ticket_links.parquet ===")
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


def update_build_json():
    log("\n=== Update _build.json ===")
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
    log("Prompt 11d2: Finish integration (labels, links, build.json)")
    log("=" * 60)

    dh_per_week = finish_labels()
    rebuild_ticket_links()
    update_build_json()

    # Build final results
    RESULTS["prompt"] = "Prompt 11d2"
    RESULTS["description"] = "Steps 2-4 integration (completion): labels, ticket_links, build.json"
    RESULTS["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
    RESULTS["total_seconds_finish"] = round(time.time() - t0)

    # Merge with existing results
    out = ROOT / "runs" / "2026-10-24_pull" / "step2_4_integration.json"
    existing = {}
    if out.exists():
        try:
            existing = json.loads(out.read_text())
        except Exception:
            pass
    existing.update(RESULTS)
    existing["timestamp"] = RESULTS["timestamp"]

    # Add summary stats
    total_tickets = sum(w["tickets"] for w in dh_per_week.values())
    total_dh_v4 = sum(w["device_health_v4"] for w in dh_per_week.values())
    total_dh_v5 = sum(w["device_health_v5"] for w in dh_per_week.values())
    total_linked = sum(w["linked_v5"] for w in dh_per_week.values())
    existing["summary"] = {
        "total_tickets": total_tickets,
        "total_device_health_v4": total_dh_v4,
        "total_device_health_v5": total_dh_v5,
        "total_linked_v5": total_linked,
        "device_health_per_week": dh_per_week,
    }

    out.write_text(json.dumps(existing, indent=2, default=str))

    log(f"\n{'=' * 60}")
    log(f"Results saved to {out.relative_to(ROOT)}")
    log(f"Total time: {round(time.time() - t0)}s")
    log(f"Total tickets: {total_tickets:,}")
    log(f"Device health v4: {total_dh_v4:,}, v5: {total_dh_v5:,}")
    log(f"Linked v5: {total_linked:,}")


if __name__ == "__main__":
    main()
