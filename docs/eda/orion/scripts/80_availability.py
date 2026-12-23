"""Step 80 (item 8): does having Orion data depend on having a ticket?
For each Saturday W13-W41 (reference day S) every registry PC in the population (in_population = True) falls into one group:
  A = a ticket of any of the 8 issues opened in (S, S+14 days]   (population P tickets)
  B = tickets in that horizon, none of the 8 issues
  C = no ticket (P) in the horizon
Window before S: days S-45 .. S-3 (43 days; gap 3 days). Per table: share of PC-Saturdays with any row in the window, mean days with a
row (zeros included), and for the two event tables the share with at least one counted event. Only Saturdays whose whole window lies
inside the table's own date range are used (S-45 >= first day, S-3 <= last day); the number of Saturdays is reported.
Table level = full data (per-table PC-day files of steps 11/12). Column level = 1-in-20 PC sample (share of PC-Saturdays with a
non-empty value in the window).  Difference A minus C is flagged when above 10 percentage points (mean days: above 4.3 days = 10% of 43).
Run in the background: .venv/bin/python3 docs/eda/orion/scripts/80_availability.py"""
import sys, os, glob, time, traceback
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import cases
import numpy as np, pandas as pd

log("80_availability start; free disk %.1f GB" % check_disk())
con = connect()
con.execute(f"CREATE TABLE rg AS SELECT * FROM read_parquet('{SCR}registry_groups.parquet')")
con.execute("CREATE TABLE u AS SELECT pc_key, in_sample, lower(trim(split_part(host,'.',1))) AS h FROM rg WHERE in_population")
con.execute("CREATE TABLE hostmap AS SELECT h, min(pc_key) AS pc_key FROM u GROUP BY h")
tf = cases.ticket_flags()
con.register("tf_df", tf)
con.execute("CREATE TABLE tk AS SELECT pc AS pc_key, CAST(opened AS DATE) AS opened, any8 FROM tf_df")
sat = cases.saturdays()
con.register("sat_df", sat)
con.execute(f"CREATE TABLE sat AS SELECT week, CAST(sat AS DATE) AS s FROM sat_df")
# groups per (Saturday, PC)
con.execute(f"""CREATE TABLE hz AS SELECT sat.week, tk.pc_key, max(tk.any8::INT) AS a8 FROM sat JOIN tk ON tk.opened > sat.s AND tk.opened <= sat.s + {cases.HORIZON}
                WHERE tk.pc_key IN (SELECT pc_key FROM u) GROUP BY 1, 2""")
con.execute("""CREATE TABLE grp AS SELECT sat.week, sat.s, u.pc_key, u.in_sample,
               CASE WHEN hz.a8 = 1 THEN 'A' WHEN hz.a8 = 0 THEN 'B' ELSE 'C' END AS grp
               FROM sat CROSS JOIN u LEFT JOIN hz ON hz.week = sat.week AND hz.pc_key = u.pc_key""")
sizes = con.execute("SELECT grp, count(*) AS pc_saturdays, count(DISTINCT pc_key) AS pcs, sum(in_sample::INT) AS pc_saturdays_in_sample FROM grp GROUP BY 1 ORDER BY 1").df()
sizes.to_csv(OUT + "8_group_sizes.csv", index=False)
per_sat = con.execute("SELECT week, grp, count(*) AS pcs FROM grp GROUP BY 1,2 ORDER BY 1,2").df().pivot(index="week", columns="grp", values="pcs").reset_index()
per_sat.to_csv(OUT + "8_group_sizes_by_saturday.csv", index=False)
log("groups: " + sizes.to_string(index=False).replace("\n", " | "))

# event totals per PC-day for the two event tables (store copies, full data)
ev = {"d3_events__events_daily": "SELECT pc_key, CAST(day AS DATE) AS day, ({}) AS total FROM read_parquet('data/store/fleet/extra/d3_events__events_daily/*.parquet')",
      "d3_system_events__system_events_daily": "SELECT pc_key, CAST(day AS DATE) AS day, (all_critical+all_error+all_warning+all_information+all_verbose+all_other_level) AS total FROM read_parquet('data/store/fleet/extra/d3_system_events__system_events_daily/*.parquet')"}
evcols = [c for c in pd.read_parquet("data/store/fleet/extra/d3_events__events_daily/" + os.listdir("data/store/fleet/extra/d3_events__events_daily")[0], columns=None).columns if c.startswith("ev_") and c not in ("ev_rows", "ev_no_results")]
ev["d3_events__events_daily"] = ev["d3_events__events_daily"].format(" + ".join(f"coalesce({c},0)" for c in evcols))

rows = []
for f in sorted(glob.glob(SCR + "daily/*.parquet")):
    name = os.path.basename(f)[:-8]
    t0 = time.time(); check_disk(name)
    try:
        raw = not (name == "telemetry" or name.startswith("d3_"))
        con.execute("DROP TABLE IF EXISTS dly")
        if raw:
            con.execute(f"CREATE TABLE dly AS SELECT m.pc_key, d.day FROM read_parquet('{f}') d JOIN hostmap m ON m.h = d.pcid WHERE d.day IS NOT NULL")
        else:
            con.execute(f"CREATE TABLE dly AS SELECT d.pcid AS pc_key, d.day FROM read_parquet('{f}') d WHERE d.pcid IN (SELECT pc_key FROM u) AND d.day IS NOT NULL")
        first, last = con.execute("SELECT min(day), max(day) FROM dly").fetchone()
        if first is None:
            continue
        ok = f"sat.s - {cases.WINDOW_LOOKBACK} >= DATE '{first}' AND sat.s - {cases.GAP} <= DATE '{last}'"
        nsat = con.execute(f"SELECT count(*) FROM sat WHERE {ok}").fetchone()[0]
        if nsat == 0:
            rows.append(dict(table=name, group="-", saturdays_used=0, note=f"no Saturday W13-W41 has a full window inside {first}..{last}")); continue
        sel = f"(SELECT week, s FROM sat WHERE {ok})"
        sats = con.execute(f"SELECT week, s FROM sat WHERE {ok} ORDER BY week").fetchall()
        con.execute("CREATE OR REPLACE TABLE w (week VARCHAR, pc_key VARCHAR, days INTEGER)")
        for wk_, s_ in sats:        # one pass per Saturday over the PC-day file (no big join)
            con.execute(f"INSERT INTO w SELECT '{wk_}', pc_key, count(*) FROM dly WHERE day BETWEEN DATE '{s_}' - {cases.WINDOW_LOOKBACK} AND DATE '{s_}' - {cases.GAP} GROUP BY pc_key")
        r = con.execute(f"""SELECT g.grp, count(*) AS pc_saturdays, avg((coalesce(w.days, 0) > 0)::INT) AS share_any_row, avg(coalesce(w.days, 0)) AS mean_days_with_rows
                            FROM grp g JOIN {sel} x ON x.week = g.week LEFT JOIN w ON w.week = g.week AND w.pc_key = g.pc_key GROUP BY 1""").df()
        r["table"] = name; r["saturdays_used"] = nsat; r["table_first_day"] = str(first); r["table_last_day"] = str(last)
        if name in ev:
            con.execute("DROP TABLE IF EXISTS evd")
            con.execute(f"CREATE TABLE evd AS SELECT e.pc_key, e.day, e.total FROM ({ev[name]}) e WHERE e.pc_key IN (SELECT pc_key FROM u) AND e.total > 0")
            con.execute("CREATE OR REPLACE TABLE we (week VARCHAR, pc_key VARCHAR, tot DOUBLE)")
            for wk_, s_ in sats:
                con.execute(f"INSERT INTO we SELECT '{wk_}', pc_key, sum(total) FROM evd WHERE day BETWEEN DATE '{s_}' - {cases.WINDOW_LOOKBACK} AND DATE '{s_}' - {cases.GAP} GROUP BY pc_key")
            e = con.execute(f"""SELECT g.grp, avg((coalesce(we.tot, 0) > 0)::INT) AS share_with_event_counted FROM grp g JOIN {sel} x ON x.week = g.week LEFT JOIN we ON we.week = g.week AND we.pc_key = g.pc_key GROUP BY 1""").df()
            r = r.merge(e, on="grp", how="left")
        rows.append(r.rename(columns={"grp": "group"}))
        log(f"[{name}] saturdays {nsat}, {time.time() - t0:.0f}s")
    except Exception as e:
        log(f"[{name}] FAILED {e!r}"); log(traceback.format_exc()[-500:])
R = pd.concat([pd.DataFrame([x]) if isinstance(x, dict) else x for x in rows], ignore_index=True)
R.to_csv(OUT + "8_availability_by_group_and_table.csv", index=False)
# A minus C per table
w = R[R["group"].isin(["A", "B", "C"])].pivot(index="table", columns="group", values=["share_any_row", "mean_days_with_rows"])
d = pd.DataFrame({"table": w.index})
for k in ("share_any_row", "mean_days_with_rows"):
    for g in "ABC":
        d[f"{k}_{g}"] = w[(k, g)].values
d["share_any_row_A_minus_C_pp"] = 100 * (d["share_any_row_A"] - d["share_any_row_C"])
d["mean_days_A_minus_C"] = d["mean_days_with_rows_A"] - d["mean_days_with_rows_C"]
if "share_with_event_counted" in R.columns:
    e = R[R["group"].isin(["A", "C"])].pivot(index="table", columns="group", values="share_with_event_counted")
    d = d.merge(e.rename(columns={"A": "share_event_counted_A", "C": "share_event_counted_C"}).reset_index(), on="table", how="left")
    d["share_event_counted_A_minus_C_pp"] = 100 * (d["share_event_counted_A"] - d["share_event_counted_C"])
d["saturdays_used"] = d["table"].map(R.dropna(subset=["saturdays_used"]).drop_duplicates("table").set_index("table")["saturdays_used"])
d["flag_over_10pp"] = (d["share_any_row_A_minus_C_pp"].abs() > 10) | (d["mean_days_A_minus_C"].abs() > 4.3)
d.to_csv(OUT + "8_availability_A_minus_C_tables.csv", index=False)
log("table level done; flagged tables: %d" % int(d["flag_over_10pp"].sum()))

# column level on the 1-in-20 PC sample
crow = []
for f in sorted(glob.glob(SCR + "samples/*.parquet")):
    name = os.path.basename(f)[:-8]
    cp = f"{SCR}parts/{name}/column_stats.csv"
    if not os.path.exists(cp):
        continue
    cs = pd.read_csv(cp)
    numc = cs.loc[(cs["kind"] == "numeric") & (~cs["all_empty"].astype(bool)), "column"].tolist()
    if not numc:
        continue
    try:
        raw = not (name == "telemetry" or name.startswith("d3_"))
        t0 = time.time(); check_disk(name)
        first, last = con.execute(f"SELECT min(day), max(day) FROM read_parquet('{f}')").fetchone()
        ok = f"x.s - {cases.WINDOW_LOOKBACK} >= DATE '{first}' AND x.s - {cases.GAP} <= DATE '{last}'"
        key = "m.pc_key" if raw else "s.pcid"
        join = "JOIN hostmap m ON m.h = s.pcid" if raw else ""
        types = dict(zip(cs["column"], cs["type"]))
        for k in range(0, len(numc), 25):
            ch = numc[k:k + 25]
            sel = ", ".join(f"count(try_cast({qi(c)} AS DOUBLE)) AS {qi(c)}" for c in ch)
            q = f"""WITH x AS (SELECT week, s FROM sat), w AS (SELECT x.week, {key} AS pc_key, {sel} FROM read_parquet('{f}') s {join}
                         JOIN x ON s.day BETWEEN x.s - {cases.WINDOW_LOOKBACK} AND x.s - {cases.GAP} AND {ok} GROUP BY 1, 2)
                    SELECT g.grp, count(*) AS n_pcsat, {", ".join(f"avg((coalesce(w.{qi(c)}, 0) > 0)::INT) AS {qi(c)}" for c in ch)}
                    FROM grp g JOIN x ON x.week = g.week AND {ok} LEFT JOIN w ON w.week = g.week AND w.pc_key = g.pc_key WHERE g.in_sample GROUP BY 1"""
            d_ = con.execute(q).df().set_index("grp")
            for c in ch:
                crow.append(dict(table=name, column=c, n_A=int(d_.at["A", "n_pcsat"]) if "A" in d_.index else 0, n_C=int(d_.at["C", "n_pcsat"]) if "C" in d_.index else 0,
                                 share_value_A=d_.at["A", c] if "A" in d_.index else np.nan, share_value_B=d_.at["B", c] if "B" in d_.index else np.nan, share_value_C=d_.at["C", c] if "C" in d_.index else np.nan))
        log(f"[{name}] column availability {len(numc)} columns, {time.time() - t0:.0f}s")
    except Exception as e:
        log(f"[{name}] column level FAILED {e!r}"); log(traceback.format_exc()[-500:])
C = pd.DataFrame(crow)
C["A_minus_C_pp"] = 100 * (C["share_value_A"] - C["share_value_C"])
C["flag_over_10pp"] = C["A_minus_C_pp"].abs() > 10
C.to_csv(OUT + "8_availability_A_minus_C_columns_sample.csv", index=False)
C[C["flag_over_10pp"]].sort_values("A_minus_C_pp", key=abs, ascending=False).to_csv(OUT + "8_availability_flags.csv", index=False)
log("80_availability done; flagged columns: %d of %d" % (int(C["flag_over_10pp"].sum()), len(C)))
