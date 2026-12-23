"""MAC_CHECK_V1, step 2b: every other table held (item 2), Mac against Windows. One process, read only.

(a) the other processed Orion tables of data/store/fleet/extra and data/features (daily, weekly and snapshot tables): PCs covered in W22-W36, days per PC, fill per column;
(b) the derived files of the project (frame rows, add-ons, flags) that carry a PC key: rows and PCs per class;
(c) the inventory of what each folder holds (weeks, rows, size), including tables that start after W36 (not read: nothing dated after 6 Sep is opened).
Writes reports/mac_check_v1/tables_other_*.csv.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s2b_other_tables.py [table_id ...]
"""
import glob
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import pyarrow.parquet as pq

import common as C
import tables as T

EXTRA = "data/store/fleet/extra"
V2 = "data/features/backfill_vpn2_tables"
V1 = "data/features/backfill_vpn1_tables"
INC = "data/incoming/fleet_names"


def d3(tid, folder, label, base=EXTRA, **kw):
    return T.TableSpec(tid, "other (processed Orion table)", tid, label, C.files_for([f"{base}/{folder}/2026-W*.parquet"]), folder=f"{base}/{folder}", **kw)


def other_specs():
    S = [
        d3("d3_app_perf_by_app", "d3_app_perf_by_app__app_perf_by_app_daily", "application performance by named application (D3)"),
        d3("d3_driver_class", "d3_drivers__driver_class_daily", "driver classes and ages (D3)"),
        d3("d3_disk_latency", "d3_gpu_disk__disk_latency_daily", "disk latency (D3, from W33)"),
        d3("d3_perf_category", "d3_perf_category__perf_category_daily", "performance category scores (D3)"),
        d3("d3_perf_extra", "d3_perf_extra__perf_extra_daily", "memory pressure and CPU extras (D3)"),
        d3("d3_storage_predictions", "d3_predictions__storage_predictions", "storage risk predictions (D3, from W31)"),
        d3("d3_slowness_predictions", "d3_predictions__slowness_predictions", "slowness predictions (D3, from W37)"),
        d3("d3_stability_predictions", "d3_predictions__stability_predictions", "stability predictions (D3, from W37)"),
        d3("d3_remediation", "d3_remediation__remediation_actions", "remediation actions (D3, from W29)"),
        d3("d3_tanium_targets", "d3_targets__tanium_targets", "Tanium target lists (D3, from W32)"),
        d3("d3_slowness_targets", "d3_targets__slowness_tanium_targets", "slowness Tanium targets (D3, from W37)"),
        d3("d3_stability_targets", "d3_targets__stability_tanium_targets", "stability Tanium targets (D3, from W37)"),
        d3("d3_intune_cert", "d3_intune_profile__intune_cert_daily", "Intune certificates (D3, from W42)"),
        d3("d3_user_profile", "d3_intune_profile__user_profile_daily", "user profiles (D3, from W42)"),
        d3("d3_users_all", "d3_users_all__device_user_all_weekly", "users per PC and week (D3; only counts of filled values are read)", unit="week", datecol="week"),
        d3("vpn2_wireless_all_rows", "wireless_daily", "Wi-Fi daily, all wireless-table rows (session 2)", base=V2),
        d3("vpn2_system_events", "system_events_daily", "system events daily, session-2 copy (W31 on)", base=V2),
        d3("vpn2_netadapter", "netadapter_daily", "network adapter daily, session-2 copy (W31 on)", base=V2),
        d3("vpn2_device_performance_tail", "device_performance_daily", "performance summary, tail pull (W43-W44 only)", base=V2),
        d3("vpn2_event_details_tail", "event_details_daily_log", "event details, tail pull (W43-W44 only)", base=V2),
        d3("vpn2_device_daily_tail", "device_daily", "device table, tail pull (W43-W44 only)", base=V2),
        d3("vpn2_gpu_tail", "gpu_daily_tail", "GPU, tail pull (W43-W44 only)", base=V2),
        d3("vpn2_application_performance_tail", "application_performance_daily_summary", "application performance, tail pull (W43-W44 only)", base=V2),
        T.TableSpec("apps_snapshots_s2", "other (processed Orion table)", "apps_snapshots_s2", "installed applications, snapshots, session 2 (name and version)", C.files_for([f"{V2}/apps_snapshots.parquet"]),
                    cols=["name", "version"], datecol="snap_date", folder=V2),
        T.TableSpec("drivers_snapshots_s1", "other (processed Orion table)", "drivers_snapshots_s1", "driver snapshots, session 1 (name and version)", C.files_for([f"{V1}/drivers_snapshots.parquet"]),
                    cols=["name", "version"], datecol="snap_date", folder=V1),
        T.TableSpec("apps_snapshots_local", "other (processed Orion table)", "apps_snapshots_local", "installed applications, snapshots, local table (keyed by host)", C.files_for([f"{INC}/apps_snapshots.parquet"]),
                    key="host", cols=["name", "version"], datecol="snap_date", folder=INC),
        T.TableSpec("drivers_snapshots_local", "other (processed Orion table)", "drivers_snapshots_local", "driver snapshots, local table (keyed by host)", C.files_for([f"{INC}/drivers_snapshots.parquet"]),
                    key="host", cols=["name", "version"], datecol="snap_date", folder=INC),
        T.TableSpec("apps_changes_local", "other (processed Orion table)", "apps_changes_local", "application change days, local table (keyed by host)", C.files_for([f"{INC}/apps_changes.parquet"]),
                    key="host", cols=["changed_names"], datecol="date", folder=INC),
        T.TableSpec("apps_presence_local", "other (processed Orion table)", "apps_presence_local", "application presence flags, local table (keyed by host; r1..r100)", C.files_for([f"{INC}/apps_presence.parquet"]),
                    key="host", cols=[f"r{i}" for i in range(1, 6)], unit="week", datecol="week", folder=INC),
        T.TableSpec("drivers_ext_changes", "other (processed Orion table)", "drivers_ext_changes", "extra driver change days (session 2)", C.files_for([f"{V2}/drivers_ext_changes.parquet"]), cols=["changed_names"], datecol="date", folder=V2),
        T.TableSpec("drivers_ext_presence", "other (processed Orion table)", "drivers_ext_presence", "extra driver presence flags (session 2)", C.files_for([f"{V2}/drivers_ext_presence.parquet"]), cols=["ranks"], unit="week",
                    datecol="week", folder=V2),
    ]
    return S


DERIVED = (
    [f"data/cases/{n}" for n in ("frame_R1.parquet", "frame_R1_dev.parquet", "frame_R1_smoke.parquet", "sat_coverage_d6_g1_w45.parquet", "sat_coverage_d6_g3_w30.parquet", "sat_coverage_d6_g3_w45.parquet")]
    + [f"data/features/addons/{n}" for n in ("frame_R1_dev__category_scores.parquet", "frame_R1_smoke__category_scores.parquet", "frame_R1_smoke__health_battery.parquet", "frame_R1_smoke__health_smart.parquet",
                                              "frame_R1_smoke__ledger_system_events.parquet", "frame_R1_smoke__orion_storage_predictions.parquet")]
    + ["data/features/log_availability/flags_R1.parquet", "data/features/log_events/matched_rows.parquet", "data/features/log_events/text_days.parquet",
       "data/features/fix_extra/part_0000.parquet", "data/features/fix_extra/part_0000_pcs.parquet",
       "data/store/fleet/profile_history.parquet", "data/store/fleet/pcs_base.parquet",
       "results/frame_v3b/frame/gap1/eligible_all.parquet", "results/frame_v3b/frame/gap1/rows_train.parquet", "results/frame_v3b/frame/gap1/rows_validation.parquet",
       "results/issue_b_refresh/population/P.parquet"]
)


def inventory(spec: T.TableSpec) -> dict:
    """Weeks and rows of the whole folder (parquet metadata only: no value is read) and what falls inside W16-W36."""
    files = []
    for p in glob.glob(str(C.ROOT / spec.folder.split("; ")[0] / "*.parquet")):
        files.append(p)
    if len(spec.files) == 1 and spec.files[0].endswith(".parquet") and C.week_of_file(spec.files[0]) is None:
        files = list(spec.files)
    wk = sorted({C.week_of_file(f) for f in files if C.week_of_file(f) is not None})
    rows = 0
    size = 0
    for f in files:
        try:
            rows += pq.ParquetFile(f).metadata.num_rows
            size += os.path.getsize(f)
        except Exception:
            pass
    return {"all_files": len(files), "all_first_week": wk[0] if wk else None, "all_last_week": wk[-1] if wk else None, "all_rows": rows, "all_size_mb": round(size / 1e6, 1)}


def derived_index(con) -> pd.DataFrame:
    rows = []
    for rel in DERIVED:
        p = C.ROOT / rel
        if not p.exists():
            continue
        names = {r[0]: r[1] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{p}')").fetchall()}
        key = next((k for k in ("pc_key", "pc", "host") if k in names), None)
        rec = {"file": rel, "columns": len(names), "rows": pq.ParquetFile(str(p)).metadata.num_rows, "key_column": key or "(none)"}
        if key:
            on = "cls.host" if key == "host" else "cls.pc_key"
            d = con.execute(f"SELECT coalesce(cls.cls, 'not in registry') AS k, count(*) AS n, count(DISTINCT t.\"{key}\") AS pcs FROM read_parquet('{p}') t LEFT JOIN cls ON {on} = t.\"{key}\" GROUP BY 1").df()
            for r in d.itertuples():
                rec[f"rows_{r.k}"] = int(r.n)
                rec[f"pcs_{r.k}"] = int(r.pcs)
        rows.append(rec)
    return pd.DataFrame(rows)


def main() -> None:
    wanted = set(sys.argv[1:])
    C.guard("start s2b")
    con = C.connect(memory="16GB", threads=8)
    C.make_classes(con)
    C.telemetry_counts(con)
    t_start = time.time()
    cov, fil, index = [], [], []
    for s in other_specs():
        if wanted and s.tid not in wanted:
            continue
        inv = inventory(s)
        rec = {"table_id": s.tid, "label": s.label, "folder": s.folder, "key": s.key, "unit": s.unit, "files_used_W16_W36": len(s.files), **inv}
        if not s.files:
            rec.update({"note": "no file dated W16-W36 (the table starts after W36 or has no week file in range): not read", "columns_tested": 0})
            index.append(rec)
            C.log(f"{s.tid}: no file in W16-W36, not read")
            continue
        res = T.analyze(con, con, s)
        cov.append(res["coverage"])
        fil.append(res["fill"])
        rec.update({"columns_tested": res["columns"], **{f"seconds_{k}": round(v, 1) for k, v in res["seconds"].items()}})
        index.append(rec)
        suffix = "_test" if wanted else ""
        C.write_csv(pd.concat(cov, ignore_index=True), f"tables_other_coverage{suffix}.csv")
        C.write_csv(pd.concat([f for f in fil if len(f)], ignore_index=True), f"tables_other_fill{suffix}.csv")
        C.write_csv(pd.DataFrame(index), f"tables_other_index{suffix}.csv")
    suffix = "_test" if wanted else ""
    C.write_csv(pd.DataFrame(index), f"tables_other_index{suffix}.csv")
    if not wanted:
        # local application presence table (flags r1..r100): PC-weeks with at least one top name present, per class, W22-W36
        flags = ", ".join(f"r{i}" for i in range(1, 101))
        d = con.execute(f"""
        SELECT coalesce(cls.cls, 'not in registry') AS klass, count(*) AS pc_weeks, count(*) FILTER (WHERE greatest({flags}) >= 1) AS pc_weeks_with_a_top_name
        FROM read_parquet('{C.INCOMING / 'apps_presence.parquet'}') p LEFT JOIN cls ON cls.host = p.host
        WHERE try_cast(substr(p.week, 7, 2) AS INTEGER) BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK} AND substr(p.week, 1, 4) = '2026' GROUP BY 1""").df()
        C.write_csv(d, "tables_other_presence_local_flags.csv")
        C.write_csv(derived_index(con), "tables_derived_index.csv")
    C.log(f"s2b finished in {time.time() - t_start:.0f}s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
