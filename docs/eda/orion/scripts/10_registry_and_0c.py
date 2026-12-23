"""Step 10: registry groups, the 1-in-20 PC sample (same rule as step 0) and check 0c (pcs vs pcs_base).
Writes (docs/eda/orion/): 0c_registry_only_vs_both.csv, 0c_registry_summary.csv, REGISTRY_GROUP_COUNTS.csv
Scratch: registry_groups.parquet (pc_key, host, groups, in_sample, telemetry first/last/rows/days).
Run: .venv/bin/python3 docs/eda/orion/scripts/10_registry_and_0c.py"""
import sys
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import pandas as pd

log("10_registry_and_0c start; free disk %.1f GB" % check_disk())
con = connect()
S = salt().replace("'", "''")
con.execute("CREATE TABLE reg AS SELECT * FROM read_parquet('data/store/fleet/pcs.parquet')")
con.execute("CREATE TABLE base AS SELECT pc_key FROM read_parquet('data/store/fleet/pcs_base.parquet')")
# store PCs from the pull lists (hosts only; matched by short host name, never written out)
con.execute("CREATE TABLE storelist AS SELECT DISTINCT lower(trim(split_part(host,'.',1))) AS h FROM read_csv_auto('data/raw/orion/_pulls/2026-10-22/pc_lists/store_pcs.csv')")
# telemetry first / last day, rows, distinct days per PC
con.execute("""CREATE TABLE tel AS SELECT pc_key, min(CAST(date AS DATE)) AS tel_first, max(CAST(date AS DATE)) AS tel_last, count(*) AS tel_rows, count(DISTINCT CAST(date AS DATE)) AS tel_days
               FROM read_parquet('data/store/fleet/telemetry/*.parquet') GROUP BY pc_key""")
con.execute(f"""CREATE TABLE g AS SELECT r.pc_key, r.host,
    (hash('{S}' || lower(trim(split_part(r.host,'.',1)))) % {SAMPLE_MOD} = 0) AS in_sample,
    CASE WHEN lower(coalesce(r.operating_system,'')) LIKE 'mac%' OR r.exclusion LIKE 'Mac%' THEN 'Mac'
         WHEN r.is_virtual = 'Yes' THEN 'VM'
         WHEN r.operating_system IS NULL THEN 'unknown' ELSE 'Windows' END AS os_group,
    r.operating_system, r.is_virtual, r.model, r.chassis_type, r.manufacturer, r.exclusion, r.in_population, r.country, r.device_role_type,
    CAST(r.first_day AS VARCHAR) AS reg_first_day, CAST(r.last_day AS VARCHAR) AS reg_last_day,
    (r.pc_key IN (SELECT pc_key FROM base)) AS in_pcs_base,
    (lower(trim(split_part(r.host,'.',1))) IN (SELECT h FROM storelist)) AS store_pc,
    (r.exclusion LIKE '%retired%') AS retired,
    t.tel_first, t.tel_last, coalesce(t.tel_rows,0) AS tel_rows, coalesce(t.tel_days,0) AS tel_days
    FROM reg r LEFT JOIN tel t USING (pc_key)""")
con.execute(f"COPY g TO '{SCR}registry_groups.parquet' (FORMAT parquet)")
n = con.execute("SELECT count(*), sum(in_sample::INT), sum(in_pcs_base::INT), sum(store_pc::INT) FROM g").fetchone()
log(f"registry rows {n[0]}, in 1-in-{SAMPLE_MOD} sample {n[1]}, in pcs_base {n[2]}, store_pc {n[3]}")

# group counts of the whole registry (REGISTRY_GROUP_COUNTS)
rows = []
for c in ["os_group", "operating_system", "is_virtual", "chassis_type", "model", "manufacturer", "exclusion", "in_population", "country", "device_role_type", "store_pc", "retired"]:
    d = con.execute(f"SELECT '{c}' AS column_name, CAST({qi(c)} AS VARCHAR) AS value, count(*) AS pcs, sum(in_sample::INT) AS pcs_in_sample FROM g GROUP BY 2 ORDER BY 3 DESC LIMIT 25").df()
    rows.append(d)
pd.concat(rows).to_csv(OUT + "REGISTRY_GROUP_COUNTS.csv", index=False)

# 0c: PCs in pcs only vs in both
con.execute("CREATE TABLE gg AS SELECT *, CASE WHEN in_pcs_base THEN 'in_both' ELSE 'pcs_only' END AS side, "
            "(tel_rows>0) AS has_telemetry, "
            "substr(reg_first_day,1,7) AS reg_first_month, substr(reg_last_day,1,7) AS reg_last_month, "
            "CAST(tel_first AS VARCHAR) AS tel_first_s, CAST(tel_last AS VARCHAR) AS tel_last_s FROM g")
con.execute("ALTER TABLE gg ADD COLUMN tel_first_month VARCHAR; UPDATE gg SET tel_first_month = substr(CAST(tel_first AS VARCHAR),1,7)")
con.execute("ALTER TABLE gg ADD COLUMN tel_last_month VARCHAR; UPDATE gg SET tel_last_month = substr(CAST(tel_last AS VARCHAR),1,7)")
con.execute("ALTER TABLE gg ADD COLUMN tel_days_band VARCHAR; UPDATE gg SET tel_days_band = CASE WHEN tel_days=0 THEN '0' WHEN tel_days<=7 THEN '1-7' WHEN tel_days<=30 THEN '8-30' WHEN tel_days<=90 THEN '31-90' ELSE '91+' END")
out = []
for c in ["os_group", "operating_system", "is_virtual", "chassis_type", "model", "manufacturer", "exclusion", "retired", "in_population", "country", "device_role_type", "store_pc",
          "has_telemetry", "tel_days_band", "reg_first_month", "reg_last_month", "tel_first_month", "tel_last_month"]:
    d = con.execute(f"""SELECT '{c}' AS group_column, CAST({qi(c)} AS VARCHAR) AS value,
        sum((side='pcs_only')::INT) AS pcs_only_pcs, sum((side='in_both')::INT) AS in_both_pcs FROM gg GROUP BY 2""").df()
    d["pcs_only_pct"] = 100 * d["pcs_only_pcs"] / d["pcs_only_pcs"].sum(); d["in_both_pct"] = 100 * d["in_both_pcs"] / d["in_both_pcs"].sum()
    d = d.sort_values("pcs_only_pcs", ascending=False)
    out.append(d.head(20 if c in ("model", "operating_system", "manufacturer", "country") else 60))
pd.concat(out).to_csv(OUT + "0c_registry_only_vs_both.csv", index=False)
sm = con.execute("""SELECT side, count(*) AS pcs, sum(has_telemetry::INT) AS pcs_with_telemetry_rows, sum(tel_rows) AS telemetry_rows, median(tel_days) AS median_telemetry_days,
   sum(in_population::INT) AS in_population, sum(retired::INT) AS retired_flag, sum(store_pc::INT) AS store_pcs FROM gg GROUP BY side""").df()
sm.to_csv(OUT + "0c_registry_summary.csv", index=False)
print(sm.to_string())
log("10_registry_and_0c done")
