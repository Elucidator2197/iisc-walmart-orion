"""Step 70 (item 7): event tables.
Store copies (full data, read from the parquet files): d3_system_events (level counts and one column per event ID), d3_events (14 event categories).
Raw event tables with no store copy (from the 1-in-20 PC samples of step 12): system_events_daily_log (event_id, level, n per line), event_details_daily_log (event_category).
Outputs: 7_event_ids_system_events_store.csv (top 25 by volume and by share of PCs), 7_event_ids_raw_log_sample.csv, 7_event_categories.csv,
7_levels_by_week.csv, 7_zero_events_vs_no_row_by_week.csv.  Event-ID numbers are public Windows event IDs, not PC data.
Run: .venv/bin/python3 docs/eda/orion/scripts/70_events.py"""
import sys, os, glob
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import pandas as pd, numpy as np

log("70_events start; free disk %.1f GB" % check_disk())
con = connect()
SE = "read_parquet('data/store/fleet/extra/d3_system_events__system_events_daily/*.parquet')"
EV = "read_parquet('data/store/fleet/extra/d3_events__events_daily/*.parquet')"
TEL = "read_parquet('data/store/fleet/telemetry/*.parquet')"
wk = week_of("CAST(day AS DATE)")
cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {SE}").fetchall()]
evid = [c for c in cols if c.startswith("evid_")]
levels = ["all_critical", "all_error", "all_warning", "all_information", "all_verbose", "all_other_level"]
# volume (full data) and share of PCs (PCs with a row that day-range; PC counted if the event ID is non-zero on any day) per event-ID column
tot_pcs = con.execute(f"SELECT count(DISTINCT pc_key) FROM {SE}").fetchone()[0]
vol = con.execute("SELECT " + ", ".join(f"sum({c}) AS {c}" for c in evid) + f" FROM {SE}").df().iloc[0]
pcs = con.execute("WITH p AS (SELECT pc_key, " + ", ".join(f"sum({c}) AS {c}" for c in evid) + f" FROM {SE} GROUP BY 1) SELECT " + ", ".join(f"count(*) FILTER (WHERE {c} > 0) AS {c}" for c in evid) + " FROM p").df().iloc[0]
rows = pd.DataFrame({"event_id_column": evid, "events_total": [vol[c] for c in evid], "pcs_with_event": [pcs[c] for c in evid]})
rows["share_of_pcs_with_any_row"] = rows["pcs_with_event"] / tot_pcs; rows["share_of_all_counted_events"] = rows["events_total"] / rows["events_total"].sum()
byv = rows.sort_values("events_total", ascending=False).head(25).assign(ranking="top 25 by volume"); byp = rows.sort_values("pcs_with_event", ascending=False).head(25).assign(ranking="top 25 by share of PCs")
pd.concat([byv, byp]).to_csv(OUT + "7_event_ids_system_events_store.csv", index=False)
log("system-event ID table done")
# levels per week (full data)
lv = con.execute(f"SELECT {wk} AS week, count(*) AS rows, count(DISTINCT pc_key) AS pcs, " + ", ".join(f"sum({c}) AS {c}" for c in levels + ["system_critical", "system_error", "system_warning", "storage_critical", "storage_error", "storage_warning"]) + f" FROM {SE} GROUP BY 1 ORDER BY 1").df()
lv.to_csv(OUT + "7_levels_by_week.csv", index=False)
# event categories of d3_events: volume and PC share (full data)
ecols = [c for c in [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {EV}").fetchall()] if c.startswith("ev_") and c != "ev_rows"]
tot2 = con.execute(f"SELECT count(DISTINCT pc_key) FROM {EV}").fetchone()[0]
v2 = con.execute("SELECT " + ", ".join(f"sum({c}) AS {c}" for c in ecols) + f" FROM {EV}").df().iloc[0]
p2 = con.execute("WITH p AS (SELECT pc_key, " + ", ".join(f"sum({c}) AS {c}" for c in ecols) + f" FROM {EV} GROUP BY 1) SELECT " + ", ".join(f"count(*) FILTER (WHERE {c} > 0) AS {c}" for c in ecols) + " FROM p").df().iloc[0]
cat = pd.DataFrame({"event_category": ecols, "events_total": [v2[c] for c in ecols], "pcs_with_event": [p2[c] for c in ecols]})
cat["share_of_pcs_with_any_row"] = cat["pcs_with_event"] / tot2
cat.sort_values("events_total", ascending=False).to_csv(OUT + "7_event_categories.csv", index=False)
# zero events vs no row: PCs active in telemetry that ISO week (full data)
for tname, src, tot in (("d3_system_events", SE, "(all_critical+all_error+all_warning+all_information+all_verbose+all_other_level)"),
                        ("d3_events", EV, "(" + " + ".join(f"coalesce({c},0)" for c in ecols if c != "ev_no_results") + ")")):
    d = con.execute(f"""WITH t AS (SELECT {week_of('CAST(date AS DATE)')} AS week, pc_key FROM {TEL} GROUP BY 1, 2),
                             e AS (SELECT {wk} AS week, pc_key, count(*) AS rows, sum({tot}) AS events FROM {src} GROUP BY 1, 2)
                        SELECT t.week, count(*) AS pcs_active_in_telemetry,
                               count(*) FILTER (WHERE e.pc_key IS NULL) AS no_row_at_all,
                               count(*) FILTER (WHERE e.pc_key IS NOT NULL AND e.events = 0) AS row_but_zero_events,
                               count(*) FILTER (WHERE e.events > 0) AS with_events
                        FROM t LEFT JOIN e ON e.week = t.week AND e.pc_key = t.pc_key GROUP BY 1 ORDER BY 1""").df()
    d.insert(0, "event_table", tname)
    d["share_no_row"] = d["no_row_at_all"] / d["pcs_active_in_telemetry"]; d["share_row_but_zero"] = d["row_but_zero_events"] / d["pcs_active_in_telemetry"]; d["share_with_events"] = d["with_events"] / d["pcs_active_in_telemetry"]
    out = OUT + "7_zero_events_vs_no_row_by_week.csv"
    d.to_csv(out, mode="a" if (os.path.exists(out) and tname != "d3_system_events") else "w", header=not (os.path.exists(out) and tname != "d3_system_events"), index=False)
log("zero vs no-row done")
# raw log samples (if step 12 produced them)
f = SCR + "samples/system_events_daily_log.parquet"
if os.path.exists(f):
    n_pc = con.execute(f"SELECT count(DISTINCT pcid) FROM read_parquet('{f}')").fetchone()[0]
    r = con.execute(f"""SELECT event_id, level, sum(coalesce(try_cast(n AS DOUBLE), 1)) AS volume, count(DISTINCT pcid) AS pcs FROM read_parquet('{f}') GROUP BY 1, 2""").df()
    a = r.groupby("event_id").agg(volume=("volume", "sum"), pcs=("pcs", "max")).reset_index()
    a["share_of_sample_pcs"] = a["pcs"] / n_pc
    lvl = r.groupby("event_id").apply(lambda g: g.sort_values("volume").iloc[-1]["level"], include_groups=False).rename("main_level").reset_index()
    a = a.merge(lvl, on="event_id")
    pd.concat([a.sort_values("volume", ascending=False).head(25).assign(ranking="top 25 by volume"), a.sort_values("pcs", ascending=False).head(25).assign(ranking="top 25 by share of PCs")]).to_csv(OUT + "7_event_ids_raw_log_sample.csv", index=False)
    lv2 = con.execute(f"""SELECT {week_of('day')} AS week, level, sum(coalesce(try_cast(n AS DOUBLE), 1)) AS volume, count(DISTINCT pcid) AS pcs FROM read_parquet('{f}') GROUP BY 1, 2 ORDER BY 1, 2""").df()
    lv2.to_csv(OUT + "7_levels_by_week_raw_log_sample.csv", index=False)
g = SCR + "samples/event_details_daily_log.parquet"
if os.path.exists(g):
    n_pc = con.execute(f"SELECT count(DISTINCT pcid) FROM read_parquet('{g}')").fetchone()[0]
    c = con.execute(f"SELECT event_category, count(*) AS lines, count(DISTINCT pcid) AS pcs FROM read_parquet('{g}') GROUP BY 1 ORDER BY 2 DESC LIMIT 25").df()
    c["share_of_sample_pcs"] = c["pcs"] / n_pc
    c.to_csv(OUT + "7_event_categories_raw_details_sample.csv", index=False)
log("70_events done")
