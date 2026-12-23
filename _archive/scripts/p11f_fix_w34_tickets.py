#!/usr/bin/env python3
"""Prompt 11f: restore the W34 tickets (17-23 Aug) to the ticket store.

Found in Prompt 11f step 1: data/tickets/2026-W34.parquet holds 6 tickets (the 23 Aug spill-over of the 22 Oct build)
although the raw week file data/raw/snow/incidents/2026-W34/snow_history.jsonl.gz holds ~100,000 and Prompt 11d2's
count check (runs/2026-10-24_pull/ticket_completeness.json) matched the API on every day 17-23 Aug. The history ticket
weeks W23-W33 were written on 24 Oct 01:28-01:35; W34 was never written, so every study since (11d, 11d2, 11e, 11c)
ran without the W34 tickets.

This script rebuilds W34 with the same functions as Prompt 11d2's per-week rebuild
(scripts/integrate_11d2_incremental.rebuild_ticket_week: parse, v4 label, v4 link, v5 link on the current fleet
registry), keeps the 6 tickets of the old file that the raw W34 file does not hold, writes the v5 labels
(labels_v5.label_v5 + long_table) and adds the W34 tickets to data/fleet/ticket_links.parquet (same rule as the
other weeks: full name, short name, serial, text name). Raw files are only read. The replaced files are kept in
runs/2026-10-24_11f/replaced/.
"""

import json
import shutil
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import integrate_11d2_incremental as INC  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.labels import labels_v5 as V  # noqa: E402

RUN = ROOT / "runs" / "2026-10-24_11f"
REP = RUN / "replaced"
WK = "2026-W34"


def main():
    t0 = time.time()
    REP.mkdir(parents=True, exist_ok=True)
    tk = C.TICKETS_STORE / f"{WK}.parquet"
    lb = C.TICKETS_STORE / "labels" / f"{WK}.parquet"
    lk = C.DATA / "fleet" / "ticket_links.parquet"
    for p in (tk, lb, lk):
        dst = REP / (p.parent.name + "__" + p.name)
        if not dst.exists():
            shutil.copy2(p, dst)
    old = pd.read_parquet(REP / f"tickets__{WK}.parquet")
    tmp = RUN / f"_rebuild_{WK}.parquet"
    info = INC.rebuild_ticket_week(C.RAW / "snow" / "incidents" / WK, tmp)
    new = pd.read_parquet(tmp)
    ref_cols = pq.read_schema(C.TICKETS_STORE / "2026-W33.parquet").names
    missing_cols = [c for c in ref_cols if c not in new.columns]
    extra_cols = [c for c in new.columns if c not in ref_cols]
    for c in missing_cols:
        new[c] = pd.Series([None] * len(new), dtype="string")
    keep_old = old[~old["number"].isin(new["number"])]
    out = pd.concat([new[ref_cols], keep_old[ref_cols]], ignore_index=True).sort_values("opened_at_ts")
    out = out.reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(out, preserve_index=False), tk, compression="zstd")
    tmp.unlink()
    # v5 labels (as integrate_11d2 step 6)
    v5_cols = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
               "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
    t = out[v5_cols].copy()
    for c in v5_cols:
        if str(t[c].dtype) == "string":
            t[c] = t[c].fillna("").astype(str)
    r = V.label_v5(t)
    V.long_table(t, r).to_parquet(lb, index=False, compression="zstd")
    # fleet links: the W34 tickets' v5 link on the current registry (same rule as ticket_links' other rows)
    links = pd.read_parquet(REP / "fleet__ticket_links.parquet")
    add = pd.DataFrame({"number": out["number"].astype(str), "pc_key_fleet": out["pc_key_v5"].astype(object),
                        "link_fleet": out["link_v5"].astype(str)})
    add["pc_key_fleet"] = add["pc_key_fleet"].where(add["pc_key_fleet"].notna(), None)
    replaced = int(links["number"].isin(add["number"]).sum())
    links = pd.concat([links[~links["number"].isin(add["number"])], add], ignore_index=True)
    links.to_parquet(lk, index=False)
    day = pd.to_datetime(out["opened_at_ts"]).dt.strftime("%Y-%m-%d").value_counts().sort_index()
    comp = json.loads((ROOT / "runs/2026-10-24_pull/ticket_completeness.json").read_text())["per_day"]
    check = {d: {"store_now": int(day.get(d, 0)), "api_total_11d2": comp.get(d, {}).get("api_total")}
             for d in sorted(set(day.index) | {k for k in comp if "2026-08-17" <= k <= "2026-08-23"})}
    res = {"prompt": "Prompt 11f", "week": WK, "tickets_before": int(len(old)), "tickets_after": int(len(out)),
           "kept_from_old_file": int(len(keep_old)), "rebuild": info, "columns_missing_filled": missing_cols,
           "columns_dropped": extra_cols, "device_health_v4": int(out["is_device_health"].astype(bool).sum()),
           "device_health_v5": int(r["is_device_health_v5"].sum()), "physical_damage": int(r["physical_damage"].sum()),
           "fleet_links_added": int(len(add)), "fleet_links_replaced": replaced,
           "link_kinds": add["link_fleet"].value_counts().to_dict(), "per_day_check": check,
           "seconds": round(time.time() - t0, 1)}
    (RUN / "fix_w34_tickets.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "per_day_check"}, indent=1, default=str))
    print(json.dumps(check, indent=1))


if __name__ == "__main__":
    main()
