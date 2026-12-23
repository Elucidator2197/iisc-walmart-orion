"""B6: Mac coverage of the Orion fields, one pass per table (see b5_sql.py).
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b6_coverage.py plan            dry-run every query, print the bytes, run nothing
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b6_coverage.py run NAME [NAME]  run the named jobs (each is dry-run again, capped at 200 GB and at the $20 total)
Results (aggregates only) go to results/mac_signals_v1/_tmp/bq/b6_<job>.csv; the log of every query is reports/mac_signals_v1/bq_query_log.csv."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import bqx  # noqa: E402

ds = bqx.settings()["dataset"]
bqx.register_names(ds)
META = bqx.RES / "b2_orion_columns.csv"
types = {}
for r in csv.DictReader(open(META, encoding="utf-8")):
    types.setdefault(r["table_name"], []).append((r["column_name"], r["data_type"]))

IDENT = {"device_ipv4_address", "network_dns_server", "network_gateway", "serial_number", "fqdn", "last_logged_in_user", "ad_primary_user", "mac_address", "ip_address", "ssid", "dhcp_server",
         "hardware_id", "target_id", "thumbprint", "subject", "issuer", "cert_user", "profile_identifier"}
TEXT = {"message", "event_evidence", "additional_data", "status_message", "risk_reasons", "context_json", "storage_reasons", "raw_result", "target_results", "precondition_detail", "error"}


def cols_of(table, drop=()):
    return [(c, t) for c, t in types[table] if c not in S.ADMIN and c not in IDENT and c not in TEXT and c not in drop]


FULL = S.day_range(*S.RANGE)
# Wednesdays, 28 days apart over the whole range (sample days for the widest tables), and the weekly Wednesdays after the end of the earlier check (2026-09-07 .. 2026-10-28)
SAMPLE = ["2026-04-08", "2026-05-06", "2026-06-03", "2026-07-01", "2026-07-29", "2026-08-26", "2026-09-23", "2026-10-21"]
LATE = ["2026-09-09", "2026-09-16", "2026-09-23", "2026-09-30", "2026-10-07", "2026-10-14", "2026-10-21", "2026-10-28"]

JOBS = {}
# time series that have Mac rows: the whole range
for t in ["device_daily_detail", "battery_daily_detail", "device_performance_daily_summary", "application_crash_daily_log", "device_disk_latency_daily_detail",
          "device_performance_category_daily_detail", "device_performance_event_daily_summary", "top_process_metric_daily_detail", "network_adapter_daily_detail"]:
    JOBS[t] = (t, cols_of(t), FULL, "all 211 days")
# the widest tables with Mac rows: sample days
for t in ["event_details_daily_log", "application_performance_daily_summary", "installed_application_daily_detail"]:
    JOBS[t] = (t, cols_of(t), S.day_list(SAMPLE), "8 sample days")
# no Mac rows up to 2026-09-06: look at the weekly days after it
for t in ["system_events_daily_log", "hygiene_checks_daily_summary", "wireless_network_daily_detail", "dhcp_interface_daily_detail", "gpu_utilization_daily_detail",
          "device_drivers_daily_detail", "device_driver_errors_daily_detail"]:
    JOBS[t] = (t, cols_of(t), S.day_list(LATE), "8 weekly days 09-09..10-28")
# tables that start after 2026-09-06, and the lists of flagged devices: the whole range (small)
for t in ["intune_mdm_certificate_status_daily_detail", "user_profile_daily_detail", "slowness_predictions_daily", "slowness_tanium_targets_daily", "stability_predictions_daily",
          "stability_tanium_targets_daily", "remediation_action_log", "storage_predictions_daily", "tanium_targets_daily"]:
    JOBS[t] = (t, cols_of(t), FULL, "all 211 days")


def build(name):
    table, cols, where, label = JOBS[name]
    sql, expect = S.coverage_sql(ds, table, cols, where)
    return sql, expect, cols, label


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    names = sys.argv[2:] or list(JOBS)
    if mode == "plan":
        plan = []
        for n in names:
            sql, expect, cols, label = build(n)
            try:
                b = bqx.dry(sql, f"b6_{n}")
            except Exception as e:      # noqa: BLE001
                print(f"  PLAN FAILED {n}: {bqx.scrub(e)[:600]}")
                plan.append([n, len(cols), label, "", "failed"])
                continue
            plan.append([n, len(cols), label, b, "ok"])
        with open(bqx.RES / "b6_plan.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["job", "fields", "days", "dry_run_bytes", "state"])
            w.writerows(plan)
        tot = sum(int(p[3]) for p in plan if p[3] != "")
        print(f"plan total {tot / 1e9:,.1f} GB = ${bqx.cost_usd(tot):.2f} for {len(plan)} jobs; spent so far ${bqx.totals()['usd']:.3f}")
    else:
        for n in names:
            sql, expect, cols, label = build(n)
            try:
                bqx.run(sql, f"b6_{n}", expect)
            except bqx.NeedApproval as e:
                print("  STOP, approval needed:", e)
                break
            except Exception as e:      # noqa: BLE001
                print(f"  {n}: {type(e).__name__}: {bqx.scrub(e)[:700]}")
        print("totals so far:", bqx.totals())
