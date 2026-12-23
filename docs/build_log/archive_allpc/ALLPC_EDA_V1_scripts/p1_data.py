"""ALLPC_EDA_V1, part 1: the Orion data for all PCs (as step 1 of the first analysis, now by PC type). One process, read only.

For every Orion table used by the frame (frame_v3b: telemetry, events, system events, the 12 NEW reading families, the device table, the presence and change tables): PCs covered in W22-W36,
days per PC, rows per day, fill per column, share of eligible PCs with 7+ days / a value in the 43-day windows; each for ALL PCs (Windows physical + Mac + VM) and for each PC type, plus
the other registry groups (retired, other, no profile). Also the registry fields (model, manufacturer, chassis, operating system) and the reading-day counts per type.
Writes aggregate CSV files to reports/allpc_eda_v1/p1_*.csv. Days up to 6 Sep only; no ticket is read.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p1_data.py [table_id ...]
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
    specs.append(T.TableSpec("drivers_presence_s1", "PRESENCE", "drivers_presence_s1", "driver presence flags, session 1 (to W30)", C.files_for(["data/features/backfill_vpn1_tables/drivers_presence.parquet"]), cols=["ranks"], unit="week", datecol="week",
                             folder="data/features/backfill_vpn1_tables"))
    specs.append(T.TableSpec("apps_changes", "NEW (change counts)", "apps_changes", "application change days (a row = a day with a change)", C.files_for(["data/features/backfill_vpn2_tables/apps_changes.parquet"]), cols=["changed_names"],
                             datecol="date", folder="data/features/backfill_vpn2_tables"))
    specs.append(T.TableSpec("drivers_changes_s1", "NEW (change counts)", "drivers_changes_s1", "driver change days, session 1 (to W30)", C.files_for(["data/features/backfill_vpn1_tables/drivers_changes.parquet"]), cols=["changed_names"],
                             datecol="date", folder="data/features/backfill_vpn1_tables"))
    specs.append(T.TableSpec("drivers_changes_local", "NEW (change counts)", "drivers_changes_local", "driver change days, local table (W31 on, keyed by host)", C.files_for(["data/incoming/fleet_names/drivers_changes.parquet"]),
                             key="host", cols=["changed_names"], datecol="date", folder="data/incoming/fleet_names"))
    specs.append(T.TableSpec("drivers_presence_local", "PRESENCE", "drivers_presence_local", "driver presence flags, local table (W31 on, keyed by host; flags r1..r100)", C.files_for(["data/incoming/fleet_names/drivers_presence.parquet"]),
                             key="host", cols=[f"r{i}" for i in range(1, 6)], unit="week", datecol="week", folder="data/incoming/fleet_names"))
    return specs


def rows_per_day(con, spec: T.TableSpec) -> pd.DataFrame:
    """Per PC type: rows in W22-W36, distinct days, rows per day, distinct PCs per day (mean over the days with any row) -- for day tables; per week for week tables."""
    lo, hi = C.monday(C.FIRST_WEEK), C.sunday(C.LAST_WEEK)
    if spec.unit == "day":
        q = f"""
        WITH x AS (SELECT k, d FROM src WHERE d BETWEEN DATE '{lo}' AND DATE '{hi}'),
             per_day AS (SELECT coalesce(cls.cls, 'not in registry') AS klass, x.d AS d, count(*) AS n_rows, count(DISTINCT x.k) AS n_pcs FROM x LEFT JOIN cls ON {T._join_cls(spec, 'x')} GROUP BY 1, 2)
        SELECT klass, sum(n_rows) AS rows_W22_W36, count(*) AS days_with_rows, sum(n_rows) / count(*) AS rows_per_day_mean, avg(n_pcs) AS pcs_per_day_mean,
               sum(n_rows) / sum(n_pcs) AS rows_per_pc_day FROM per_day GROUP BY 1"""
    else:
        q = f"""
        WITH x AS (SELECT k, wk FROM src WHERE wk BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK}),
             per_day AS (SELECT coalesce(cls.cls, 'not in registry') AS klass, x.wk AS d, count(*) AS n_rows, count(DISTINCT x.k) AS n_pcs FROM x LEFT JOIN cls ON {T._join_cls(spec, 'x')} GROUP BY 1, 2)
        SELECT klass, sum(n_rows) AS rows_W22_W36, count(*) AS days_with_rows, sum(n_rows) / count(*) AS rows_per_day_mean, avg(n_pcs) AS pcs_per_day_mean,
               sum(n_rows) / sum(n_pcs) AS rows_per_pc_day FROM per_day GROUP BY 1"""
    d = con.execute(q).df()
    d.insert(0, "table_id", spec.tid)
    d.insert(1, "unit", spec.unit)
    return d


def main() -> None:
    wanted = set(sys.argv[1:])
    C.guard("start p1")
    con = C.connect(memory="16GB", threads=8)
    C.make_classes(con)
    C.telemetry_counts(con)
    suffix = "_test" if wanted else ""

    # ---- registry groups, reading days per type (the PCs the tables are measured on)
    g = con.execute("""
    SELECT c.ptype, c.grp, count(*) AS pcs, count(*) FILTER (WHERE c.n_serials > 0) AS with_serial, count(*) FILTER (WHERE c.model IS NOT NULL) AS with_model,
           count(*) FILTER (WHERE c.manufacturer IS NOT NULL) AS with_manufacturer, count(*) FILTER (WHERE c.operating_system IS NOT NULL) AS with_os,
           count(*) FILTER (WHERE c.chassis_type IS NOT NULL) AS with_chassis, count(*) FILTER (WHERE t.n_period > 0) AS reading_days_in_W22_W36,
           count(*) FILTER (WHERE t.n_win > 0) AS reading_days_in_windows
    FROM reg_cls c LEFT JOIN tel_cnt t USING (pc_key) GROUP BY ALL ORDER BY pcs DESC""").df()
    elig = " OR ".join(f"t.c{w} >= {C.MIN_DAYS}" for w in range(C.FIRST_WEEK, C.LAST_WEEK + 1))
    e = con.execute(f"SELECT c.grp, count(*) FILTER (WHERE {elig}) AS eligible_at_some_saturday FROM reg_cls c LEFT JOIN tel_cnt t USING (pc_key) GROUP BY 1").df()
    g = g.merge(e, on="grp")
    g["never_7_days"] = g["pcs"] - g["eligible_at_some_saturday"]
    g["no_reading_at_all"] = g["pcs"] - g["reading_days_in_windows"]
    C.write_csv(g, f"p1_registry_groups{suffix}.csv")
    # reading days per PC in W22-W36 per type (distribution)
    d = con.execute("""
    SELECT cls.cls AS ptype, count(*) AS pcs, count(*) FILTER (WHERE t.n_period > 0) AS pcs_with_readings, median(t.n_period) FILTER (WHERE t.n_period > 0) AS median_days_with_readings,
           quantile_cont(t.n_period, 0.25) FILTER (WHERE t.n_period > 0) AS p25_days, quantile_cont(t.n_period, 0.75) FILTER (WHERE t.n_period > 0) AS p75_days,
           avg(t.n_period) FILTER (WHERE t.n_period > 0) AS mean_days
    FROM cls LEFT JOIN tel_cnt t USING (pc_key) GROUP BY 1 ORDER BY 1""").df()
    C.write_csv(d, f"p1_reading_days_by_type{suffix}.csv")
    # eligible PCs per Saturday and type (7+ telemetry days in the 43-day window): the PC-weeks that rates are measured on
    rows = []
    for w in range(C.FIRST_WEEK, C.LAST_WEEK + 1):
        x = con.execute(f"SELECT cls.cls AS ptype, count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS}) AS eligible_pcs FROM cls LEFT JOIN tel_cnt t USING (pc_key) GROUP BY 1").df()
        x.insert(0, "week", w)
        x.insert(1, "saturday", str(C.saturday(w)))
        rows.append(x)
    C.write_csv(pd.concat(rows, ignore_index=True), f"p1_eligible_pcs_per_saturday{suffix}.csv")
    C.log("registry groups and eligibility written")

    # ---- the tables
    specs = [s for s in frame_specs() if not wanted or s.tid in wanted]
    cov, fil, win, rpd, index = [], [], [], [], []
    t_start = time.time()
    for s in specs:
        res = T.analyze(con, con, s)
        cov.append(res["coverage"])
        fil.append(res["fill"])
        win.append(res["windows"])
        rpd.append(rows_per_day(con, s))
        wk = sorted({C.week_of_file(f) for f in s.files if C.week_of_file(f) is not None})
        index.append({"table_id": s.tid, "group": s.group, "family": s.family, "label": s.label, "folder": s.folder, "key": s.key, "unit": s.unit, "files_used": len(s.files),
                      "first_week": wk[0] if wk else None, "last_week": wk[-1] if wk else None, "columns_tested": res["columns"], **{f"seconds_{k}": round(v, 1) for k, v in res["seconds"].items()}})
        C.write_csv(pd.concat(cov, ignore_index=True), f"p1_tables_coverage{suffix}.csv")
        C.write_csv(pd.concat([f for f in fil if len(f)], ignore_index=True), f"p1_tables_fill{suffix}.csv")
        if any(len(w) for w in win):
            C.write_csv(pd.concat([w for w in win if len(w)], ignore_index=True), f"p1_tables_windows{suffix}.csv")
        C.write_csv(pd.concat(rpd, ignore_index=True), f"p1_tables_rows_per_day{suffix}.csv")
        C.write_csv(pd.DataFrame(index), f"p1_tables_index{suffix}.csv")
    if not wanted or "drivers_presence_local" in wanted:
        flags = ", ".join(f"r{i}" for i in range(1, 101))
        d = con.execute(f"""
        SELECT coalesce(cls.cls, 'not in registry') AS ptype, count(*) AS pc_weeks, count(*) FILTER (WHERE greatest({flags}) >= 1) AS pc_weeks_with_a_top_name
        FROM read_parquet('{C.ROOT / 'data/incoming/fleet_names/drivers_presence.parquet'}') p LEFT JOIN cls ON cls.host = p.host
        WHERE try_cast(substr(p.week, 7, 2) AS INTEGER) BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK} AND substr(p.week, 1, 4) = '2026' GROUP BY 1""").df()
        C.write_csv(d, f"p1_presence_local_flags{suffix}.csv")
    C.log(f"p1 finished in {time.time() - t_start:.0f}s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
