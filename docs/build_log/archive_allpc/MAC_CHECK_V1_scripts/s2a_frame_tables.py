"""MAC_CHECK_V1, step 2a: the tables that feed frame_v3b, Mac against Windows (item 2). One process, read only.

Daily reading tables (CORE telemetry, EVENTS: D3 events and D3 system events, NEW: the 12 reading families), PROFILE (D3 device table), PRESENCE (application and driver presence flags) and the
change-count tables of NEW. For each: PCs covered in W22-W36, days per PC, share of eligible PCs with 7+ days in the 43-day windows, fill per column, share of eligible PCs with a value in the window.
Writes reports/mac_check_v1/tables_frame_*.csv.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s2a_frame_tables.py [table_id ...]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

import common as C
import tables as T


def frame_specs():
    cfg = C.frame_cfg()
    src = cfg["sources"]
    cols = json.loads((C.FRAME_DIR / "columns.json").read_text())
    specs = []
    specs.append(T.TableSpec("telemetry", "CORE", "telemetry", "fleet telemetry (13 readings)", C.files_for(src["telemetry"]), cols=cols["telemetry"], windows=True, folder="data/store/fleet/telemetry"))
    specs.append(T.TableSpec("events", "EVENTS", "events", "D3 events", C.files_for(src["events"]), cols=cols["events"], windows=True, folder="data/store/fleet/extra/d3_events__events_daily"))
    specs.append(T.TableSpec("system_events", "EVENTS", "system_events", "D3 system events (Windows event log)", C.files_for(src["system_events"]), cols=cols["system_events"], windows=True,
                             folder="data/store/fleet/extra/d3_system_events__system_events_daily"))
    for name, v in src["new"].items():
        specs.append(T.TableSpec(name, "NEW", name, v["label"], C.files_for(v["globs"]), cols=cols[name], nan_days=v.get("nan_days", []), windows=True, folder="; ".join(g.rsplit("/", 1)[0] for g in v["globs"])))
    specs.append(T.TableSpec("device_extra", "PROFILE", "device_extra", "D3 device table (RAM, first seen, role; 42 columns)", C.files_for(["data/store/fleet/extra/d3_device_extra__device_extra_daily/2026-W*.parquet"]),
                             windows=False, folder="data/store/fleet/extra/d3_device_extra__device_extra_daily"))
    specs.append(T.TableSpec("apps_presence", "PRESENCE", "apps_presence", "application presence flags, session 2 (PC and ISO week)", C.files_for(["data/features/backfill_vpn2_tables/apps_presence.parquet"]), cols=["ranks"], unit="week", datecol="week",
                             folder="data/features/backfill_vpn2_tables"))
    specs.append(T.TableSpec("drivers_presence_s1", "PRESENCE", "drivers_presence_s1", "driver presence flags, session 1 (to W30)", C.files_for(["data/features/backfill_vpn1_tables/drivers_presence.parquet"]), cols=["ranks"], unit="week",
                             datecol="week", folder="data/features/backfill_vpn1_tables"))
    specs.append(T.TableSpec("apps_changes", "NEW (change counts)", "apps_changes", "application change days (a row = a day with a change)", C.files_for(["data/features/backfill_vpn2_tables/apps_changes.parquet"]), cols=["changed_names"],
                             datecol="date", folder="data/features/backfill_vpn2_tables"))
    specs.append(T.TableSpec("drivers_changes_s1", "NEW (change counts)", "drivers_changes_s1", "driver change days, session 1 (to W30)", C.files_for(["data/features/backfill_vpn1_tables/drivers_changes.parquet"]), cols=["changed_names"],
                             datecol="date", folder="data/features/backfill_vpn1_tables"))
    specs.append(T.TableSpec("drivers_changes_local", "NEW (change counts)", "drivers_changes_local", "driver change days, local table (W31 on, keyed by host)", C.files_for(["data/incoming/fleet_names/drivers_changes.parquet"]),
                             key="host", cols=["changed_names"], datecol="date", folder="data/incoming/fleet_names"))
    specs.append(T.TableSpec("drivers_presence_local", "PRESENCE", "drivers_presence_local", "driver presence flags, local table (W31 on, keyed by host; flags r1..r100)", C.files_for(["data/incoming/fleet_names/drivers_presence.parquet"]),
                             key="host", cols=[f"r{i}" for i in range(1, 6)], unit="week", datecol="week", folder="data/incoming/fleet_names"))
    return specs


def main() -> None:
    wanted = set(sys.argv[1:])
    C.guard("start s2a")
    con = C.connect(memory="16GB", threads=8)
    C.make_classes(con)
    C.telemetry_counts(con)
    specs = [s for s in frame_specs() if not wanted or s.tid in wanted]
    cov, fil, win, timing, index = [], [], [], [], []
    t_start = time.time()
    for s in specs:
        res = T.analyze(con, con, s)
        cov.append(res["coverage"])
        fil.append(res["fill"])
        win.append(res["windows"])
        wk = sorted({C.week_of_file(f) for f in s.files if C.week_of_file(f) is not None})
        index.append({"table_id": s.tid, "group": s.group, "family": s.family, "label": s.label, "folder": s.folder, "key": s.key, "unit": s.unit, "files_used": len(s.files),
                      "first_week": wk[0] if wk else None, "last_week": wk[-1] if wk else None, "columns_tested": res["columns"], **{f"seconds_{k}": round(v, 1) for k, v in res["seconds"].items()}})
        suffix = "_test" if wanted else ""
        C.write_csv(pd.concat(cov, ignore_index=True), f"tables_frame_coverage{suffix}.csv")
        C.write_csv(pd.concat([f for f in fil if len(f)], ignore_index=True), f"tables_frame_fill{suffix}.csv")
        if any(len(w) for w in win):
            C.write_csv(pd.concat([w for w in win if len(w)], ignore_index=True), f"tables_frame_windows{suffix}.csv")
        C.write_csv(pd.DataFrame(index), f"tables_frame_index{suffix}.csv")
    # the local presence table keeps flags r1..r100: share of PC-weeks with at least one top name present, per class (W22-W36)
    if not wanted or "drivers_presence_local" in wanted:
        flags = ", ".join(f"r{i}" for i in range(1, 101))
        d = con.execute(f"""
        SELECT coalesce(cls.cls, 'not in registry') AS klass, count(*) AS pc_weeks, count(*) FILTER (WHERE greatest({flags}) >= 1) AS pc_weeks_with_a_top_name
        FROM read_parquet('{C.INCOMING / 'drivers_presence.parquet'}') p LEFT JOIN cls ON cls.host = p.host
        WHERE try_cast(substr(p.week, 7, 2) AS INTEGER) BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK} AND substr(p.week, 1, 4) = '2026' GROUP BY 1""").df()
        C.write_csv(d, "tables_frame_presence_local_flags.csv")
    C.log(f"s2a finished in {time.time() - t_start:.0f}s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
