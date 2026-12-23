#!/usr/bin/env python3
"""Prompt 11c Step 5b: Mac data check (data only, no model).

Check which of the 15 readings Orion has for Macs and how complete they are.
Output: runs/2026-10-24_11c/step5b_mac_check.json
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RUN = ROOT / "runs" / "2026-10-24_11c"
RUN.mkdir(parents=True, exist_ok=True)

READINGS = [
    "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util",
    "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total",
    "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count",
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def main():
    t0 = time.time()
    log("=== Step 5b: Mac Data Check ===")

    results = {"step": "5b: Mac data check (data only)", "prompt": "Prompt 11c"}

    # Load PC registry
    pcs = pd.read_parquet(DATA / "fleet/pcs.parquet")
    mac_mask = (
        pcs["operating_system"].fillna("").str.lower().str.contains("mac")
        | pcs["manufacturer"].fillna("").str.lower().str.contains("apple")
        | pcs["chassis_type"].fillna("").str.lower().str.startswith("mac")
    )
    mac_pcs = pcs[mac_mask].copy()
    results["total_pcs"] = int(len(pcs))
    results["mac_pcs"] = int(len(mac_pcs))
    results["mac_pct"] = round(len(mac_pcs) / len(pcs) * 100, 2)
    results["mac_os_distribution"] = mac_pcs["operating_system"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_manufacturer_distribution"] = mac_pcs["manufacturer"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_chassis_top10"] = mac_pcs["chassis_type"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_in_population"] = int(mac_pcs["in_population"].sum()) if "in_population" in mac_pcs.columns else None
    log(f"Mac PCs: {len(mac_pcs)} out of {len(pcs)} ({results['mac_pct']}%)")

    mac_keys = set(mac_pcs["pc_key"])
    mac_hosts = set(mac_pcs["host"].dropna())

    # Check telemetry for multiple weeks
    # Telemetry uses 'host' column which matches pcs.host (not pc_key) for Macs
    check_weeks = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    multi_week = {}
    sample_tel = None
    sample_wk = None

    for wk in check_weeks:
        wp = DATA / f"fleet/telemetry/{wk}.parquet"
        if not wp.exists():
            continue
        log(f"  Loading telemetry {wk}...")
        tel = pd.read_parquet(wp)
        # Try both pc_key and host matching
        hcol = "host"
        mac_tel = tel[tel[hcol].isin(mac_hosts) | tel["pc_key"].isin(mac_keys)]
        n_mac = int(mac_tel[hcol].nunique())
        multi_week[wk] = {"mac_pcs_with_data": n_mac, "total_mac_rows": int(len(mac_tel))}
        log(f"    {wk}: {n_mac} Mac PCs with data, {len(mac_tel)} rows")
        if sample_tel is None or wk == "2026-W37":
            sample_tel = mac_tel
            sample_wk = wk
    results["multi_week_consistency"] = multi_week

    # Detailed reading check on sample week
    if sample_tel is not None and len(sample_tel) > 0:
        results["sample_week"] = sample_wk
        hcol = "host"
        n_mac_sample = int(sample_tel[hcol].nunique())
        results["mac_with_telemetry"] = n_mac_sample
        results["mac_telemetry_pct"] = round(n_mac_sample / len(mac_pcs) * 100, 2) if len(mac_pcs) > 0 else 0

        reading_completeness = {}
        for reading in READINGS:
            col = reading
            if col in sample_tel.columns:
                vals = pd.to_numeric(sample_tel[col], errors="coerce")
                non_null = int(vals.notna().sum())
                total = len(sample_tel)
                unique_pcs = int(sample_tel.loc[vals.notna(), hcol].nunique())
                reading_completeness[reading] = {
                    "present": True,
                    "non_null_rows": non_null,
                    "total_rows": total,
                    "pct_non_null": round(non_null / total * 100, 2) if total > 0 else 0,
                    "unique_pcs_with_data": unique_pcs,
                    "pct_pcs_with_data": round(unique_pcs / n_mac_sample * 100, 2) if n_mac_sample > 0 else 0,
                    "mean_value": float(vals.mean()) if vals.notna().any() else None,
                    "median_value": float(vals.median()) if vals.notna().any() else None,
                }
            else:
                reading_completeness[reading] = {
                    "present": False,
                    "non_null_rows": 0,
                    "total_rows": 0,
                    "pct_non_null": 0,
                    "unique_pcs_with_data": 0,
                    "pct_pcs_with_data": 0,
                }
                # Try column prefix match
                matching = [c for c in sample_tel.columns if c.startswith(reading)]
                if matching:
                    reading_completeness[reading]["present"] = True
                    reading_completeness[reading]["matched_column"] = matching[0]
                    vals = pd.to_numeric(sample_tel[matching[0]], errors="coerce")
                    reading_completeness[reading]["non_null_rows"] = int(vals.notna().sum())
                    reading_completeness[reading]["total_rows"] = len(sample_tel)
                    reading_completeness[reading]["pct_non_null"] = round(
                        vals.notna().sum() / len(sample_tel) * 100, 2
                    ) if len(sample_tel) > 0 else 0
                    reading_completeness[reading]["unique_pcs_with_data"] = int(
                        sample_tel.loc[vals.notna(), hcol].nunique()
                    )
                    reading_completeness[reading]["pct_pcs_with_data"] = round(
                        reading_completeness[reading]["unique_pcs_with_data"] / n_mac_sample * 100, 2
                    ) if n_mac_sample > 0 else 0

        results["reading_completeness"] = reading_completeness

        present = [r for r, v in reading_completeness.items() if v["present"]]
        absent = [r for r, v in reading_completeness.items() if not v["present"]]
        pct_vals = [v["pct_non_null"] for v in reading_completeness.values() if v["present"]]
        results["summary"] = {
            "total_readings_checked": len(READINGS),
            "readings_present": len(present),
            "readings_absent": len(absent),
            "present_list": present,
            "absent_list": absent,
            "median_pct_non_null": float(np.median(pct_vals)) if pct_vals else 0,
            "min_pct_non_null": float(min(pct_vals)) if pct_vals else 0,
            "max_pct_non_null": float(max(pct_vals)) if pct_vals else 0,
            "note": "Data check only - no Mac model trained",
        }
    else:
        results["summary"] = {"error": "No Mac telemetry data found"}

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    (RUN / "step5b_mac_check.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Done in {elapsed:.1f}s. Saved step5b_mac_check.json")


if __name__ == "__main__":
    main()
