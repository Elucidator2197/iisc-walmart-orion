#!/usr/bin/env python3
"""Prompt 11g step 0: check the partial Prompt D4 run of 25 Oct 03:30 (runs/2026-10-25_D4/, made by the VPN agent, not
recorded) before anything of it is used. Local files only; no query.

  1. sha256 of every file it wrote into data/incoming (PULL_MANIFEST_D4.csv) recomputed;
  2. query costs: billed bytes against the dry run of every query (cap = dry run + 10%; BigQuery bills 10 MB minimum);
  3. row counts: its source counts (per table and load day: rows, PCs) against Prompt D4-local's local counts
     (runs/2026-10-25_D4local/local_counts.csv) on the days and PCs both cover:
       * D3 pulls (whole fleet, rows of PCs outside the keep list dropped locally): local PCs / source PCs per day;
       * fleet_uniform tables (all PCs of the fleet list, 27 Jul - 21 Oct): local PCs / source PCs per day;
       * core union (4 core tables) against the fleet store's PCs per day;
  4. tickets: its API counts against the file counts of D4-local (tickets_days.csv).
Writes runs/2026-10-25_11g/step0_d4check.json and .csv.
"""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as P  # noqa: E402

D4 = ROOT / "runs/2026-10-25_D4"
D4L = ROOT / "runs/2026-10-25_D4local"
D3MAP = {"application_performance_daily_summary": "d3_app_perf/app_perf_daily", "device_daily_detail": "d3_device_extra/device_extra_daily",
         "device_disk_latency_daily_detail": "d3_gpu_disk/disk_latency_daily", "device_drivers_daily_detail": "d3_drivers/driver_class_daily",
         "device_performance_category_daily_detail": "d3_perf_category/perf_category_daily", "device_performance_daily_summary": "d3_perf_extra/perf_extra_daily",
         "event_details_daily_log": "d3_events/events_daily", "gpu_utilization_daily_detail": "d3_gpu_disk/gpu_daily",
         "intune_mdm_certificate_status_daily_detail": "d3_intune_profile/intune_cert_daily", "network_adapter_daily_detail": "d3_netadapter/netadapter_daily",
         "remediation_action_log": "d3_remediation/remediation_actions", "slowness_predictions_daily": "d3_predictions/slowness_predictions",
         "stability_predictions_daily": "d3_predictions/stability_predictions", "storage_predictions_daily": "d3_predictions/storage_predictions",
         "system_events_daily_log": "d3_system_events/system_events_daily", "tanium_targets_daily": "d3_targets/tanium_targets",
         "slowness_tanium_targets_daily": "d3_targets/slowness_tanium_targets", "stability_tanium_targets_daily": "d3_targets/stability_tanium_targets",
         "user_profile_daily_detail": "d3_intune_profile/user_profile_daily"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main():
    tm = P.Timer("11g step 0 D4 check")
    res = {}
    man = pd.read_csv(ROOT / "data/incoming/PULL_MANIFEST_D4.csv")
    files = []
    for r in man.itertuples():
        p = ROOT / "data/incoming" / r.file
        if not p.exists():
            p = next(iter(ROOT.glob(f"data/raw/snow/incidents/*/{Path(r.file).name}")), p)
        files.append({"file": r.file, "rows": int(r.rows), "sha256_ok": p.exists() and sha(p) == r.sha256_gz})
    res["files"] = files
    q = pd.read_csv(D4 / "query_log_D4.csv")
    dry = q[q["kind"] != "run"].drop_duplicates("name", keep="last").set_index("name")["dry_run_bytes"]
    runs = q[q["kind"] == "run"].copy()
    runs["dry"] = runs["name"].map(dry)
    runs["over_cap"] = runs["billed_bytes"] > runs["dry"] * 1.1
    runs["over_cap_and_over_10MB"] = runs["over_cap"] & (runs["billed_bytes"] > 10.5e6)
    res["queries"] = {"run": int(len(runs)), "billed_gb": float(runs["billed_bytes"].sum() / 1e9), "cost_usd": float(runs["billed_cost_usd"].sum()),
                      "over_cap": runs.loc[runs["over_cap"], ["name", "dry", "billed_bytes"]].to_dict("records"),
                      "over_cap_beyond_10MB_minimum": int(runs["over_cap_and_over_10MB"].sum()),
                      "largest": runs.sort_values("billed_bytes", ascending=False)[["name", "billed_bytes"]].head(5).to_dict("records")}
    src = pd.read_csv(D4 / "source_counts.csv")
    loc = pd.read_csv(D4L / "local_counts.csv")
    rows = []
    for t, pl in D3MAP.items():
        s = src[src["table"] == t][["day", "src_pcs", "src_rows"]]
        l = loc[(loc["pull"] == pl) & (loc["unit"] == "day")][["period", "pcs", "rows"]].rename(columns={"period": "day"})
        m = s.merge(l, on="day", how="outer")
        for r in m.itertuples():
            rows.append({"table": t, "local": pl, "day": r.day, "src_pcs": r.src_pcs, "local_pcs": r.pcs, "src_rows": r.src_rows, "local_rows": r.rows})
    for t in ["application_crash_daily_log", "battery_daily_detail", "device_daily_detail", "device_driver_errors_daily_detail",
              "device_performance_daily_summary", "device_performance_event_daily_summary", "dhcp_interface_daily_detail",
              "hygiene_checks_daily_summary", "network_adapter_daily_detail", "top_process_metric_daily_detail", "wireless_network_daily_detail"]:
        s = src[src["table"] == t][["day", "src_pcs", "src_rows"]]
        l = loc[(loc["pull"] == "fleet_uniform") & (loc["table"] == t) & (loc["layer"] == "raw")][["period", "pcs", "rows"]].rename(columns={"period": "day"})
        m = s.merge(l, on="day", how="inner")
        for r in m.itertuples():
            rows.append({"table": t, "local": "fleet_uniform", "day": r.day, "src_pcs": r.src_pcs, "local_pcs": r.pcs, "src_rows": r.src_rows, "local_rows": r.rows})
    s = src[src["table"].str.startswith("core_readings")][["day", "src_pcs"]]
    l = loc[(loc["pull"] == "data/fleet/telemetry")][["period", "pcs"]].rename(columns={"period": "day"})
    for r in s.merge(l, on="day", how="outer").itertuples():
        rows.append({"table": "core readings (4-table union)", "local": "store data/fleet/telemetry", "day": r.day, "src_pcs": r.src_pcs, "local_pcs": r.pcs})
    cmp_ = pd.DataFrame(rows)
    cmp_["ratio_pcs"] = cmp_["local_pcs"] / cmp_["src_pcs"]
    cmp_.to_csv(P.RUN / "step0_d4check_counts.csv", index=False)
    summ = cmp_.groupby(["table", "local"]).agg(days_both=("ratio_pcs", "count"), days_src_only=("local_pcs", lambda s: int(s.isna().sum())),
                                                days_local_only=("src_pcs", lambda s: int(s.isna().sum())), ratio_min=("ratio_pcs", "min"),
                                                ratio_median=("ratio_pcs", "median"), ratio_max=("ratio_pcs", "max")).reset_index()
    res["counts"] = summ.to_dict("records")
    # tickets
    api = pd.read_csv(D4 / "tickets_api_counts.csv")[["day", "api_total"]]
    tk = pd.read_csv(D4L / "tickets_days.csv")
    m = tk.merge(api, on="day", how="left")
    m["d4_minus_saved"] = m["api_total"] - m["api_count"]
    m["files_minus_d4"] = m["file_count"] - m["api_total"]
    res["tickets"] = {"days_with_d4_api": int(m["api_total"].notna().sum()),
                      "d4_equal_to_saved_check": int((m["d4_minus_saved"] == 0).sum()),
                      "d4_differs_from_saved_check": m.loc[m["d4_minus_saved"].fillna(0) != 0, ["day", "api_count", "api_total"]].to_dict("records"),
                      "files_equal_d4": int((m["files_minus_d4"] == 0).sum()),
                      "files_differ_d4": m.loc[m["files_minus_d4"].fillna(0) != 0, ["day", "file_count", "api_total"]].to_dict("records")}
    m.to_csv(P.RUN / "step0_d4check_tickets.csv", index=False)
    P.save("step0_d4check", res)
    print(json.dumps({k: v for k, v in res.items() if k != "counts"}, indent=1, default=str)[:3000])
    print(summ.to_string())
    tm.done()


if __name__ == "__main__":
    main()
