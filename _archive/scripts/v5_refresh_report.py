#!/usr/bin/env python3
"""Step 1 report: what the fresh W40-W41 ticket copies changed, and how many W42-W43 tickets are still open.

  python3 scripts/v5_refresh_report.py --old DIR --out runs/<date>_label/refresh_report.json

--old holds old_tickets_<week>.parquet (number, issue_type, is_device_health, state, pc_key_v5, v5 label) saved
before the store was rebuilt. Compares v4 and v5 (decided) labels ticket by ticket on usable PCs and overall.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

OPEN = {"New", "In Progress", "On Hold", "Assigned", "Work in Progress", "Pending"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    usable = ST.usable_pcs_v5(("main",))
    res = {}
    for w in ("2026-W40", "2026-W41"):
        old = pd.read_parquet(Path(a.old) / f"old_tickets_{w}.parquet")
        new = pd.read_parquet(C.TICKETS_STORE / f"{w}.parquet", columns=["number", "issue_type", "is_device_health",
                                                                            "state", "pc_key_v5", "close_notes"])
        lab = pd.read_parquet(C.TICKETS_STORE / "labels" / f"{w}.parquet")
        v5 = lab[lab["label_version"] == "v5"].set_index("number")["is_device_health"]
        new["dh_v5"] = new["number"].map(v5)
        # old decided-v5 label: v4 device health minus the store-device rule, physical damage left out (those two rules
        # fire first, so the old all-rules label_rule names them whenever they apply)
        old_v5 = old["is_device_health"].astype(bool) & ~old["rule_v5"].fillna("").isin(
            ["not the PC: store device", "physical damage"])
        j = old.assign(dh_v5_old=old_v5).merge(new, on="number", suffixes=("_old", "_new"), how="outer", indicator=True)
        both = j[j["_merge"] == "both"]
        on_pc = both["pc_key_v5_new"].fillna("").isin(usable)
        import gzip
        fresh = set()
        with gzip.open(next((C.RAW / "snow" / "incidents" / w).glob("snow_refresh_*.jsonl.gz")), "rt") as fh:
            for line in fh:
                if line.strip():
                    fresh.add(json.loads(line).get("number"))
        res[w] = {"kept_from_first_pull_only": int((~new["number"].isin(fresh)).sum()),
                  "tickets_before": int((j["_merge"] != "right_only").sum()), "tickets_after": int((j["_merge"] != "left_only").sum()),
                  "only_in_first_pull_kept": int((j["_merge"] == "left_only").sum()),
                  "new_in_fresh_copy": int((j["_merge"] == "right_only").sum()),
                  "v4_label_changed": int((both["is_device_health_old"] != both["is_device_health_new"]).sum()),
                  "v4_label_changed_on_usable_pcs": int(((both["is_device_health_old"] != both["is_device_health_new"]) & on_pc).sum()),
                  "state_changed": int((both["state_old"] != both["state_new"]).sum()),
                  "fix_section_filled_in_fresh_copy": int((both["close_notes"].fillna("") != "").sum())}
        if old_v5 is not None:
            ch = both["dh_v5_old"].astype(bool) != both["dh_v5"].astype(bool)
            res[w].update({"v5_label_changed": int(ch.sum()), "v5_label_changed_on_usable_pcs": int((ch & on_pc).sum())})
    for w in ("2026-W42", "2026-W43"):
        t = pd.read_parquet(C.TICKETS_STORE / f"{w}.parquet", columns=["state", "close_notes", "pc_key_v5", "is_device_health"])
        op = ~t["state"].fillna("").isin(["Closed", "Resolved", "Canceled", "Cancelled"])
        res[w] = {"tickets": int(len(t)), "still_open": int(op.sum()), "still_open_share": round(float(op.mean()), 3),
                  "open_on_usable_pcs": int((op & t["pc_key_v5"].fillna("").isin(usable)).sum()),
                  "empty_fix_section": int((t["close_notes"].fillna("").str.strip() == "").sum()),
                  "states": t["state"].fillna("").value_counts().head(8).to_dict()}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
