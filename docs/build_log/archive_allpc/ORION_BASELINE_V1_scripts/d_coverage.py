"""ORION_BASELINE_V1, step D: coverage of the fleet in telemetry, W22-W37 (days 25 May - 13 Sep), all PCs (not the sample): PCs reporting per day and per week against the registry. Read only."""
import glob, os, sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
import duckdb
import pandas as pd
if shutil.disk_usage(str(ROOT / "data")).free < 12 * 10 ** 9:
    raise SystemExit("STOP: free disk under 12 GB")
fs = [f for f in sorted(glob.glob(str(ROOT / "data/store/fleet/telemetry/2026-W*.parquet"))) if 22 <= int(os.path.basename(f)[6:8]) <= 37]
con = duckdb.connect()
con.execute(f"""CREATE TEMP TABLE reg AS SELECT pc_key, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' ELSE 'other registry groups' END AS ptype
                FROM read_parquet('{ROOT / "data/store/fleet/pcs.parquet"}')""")
con.execute(f"""CREATE TEMP TABLE td AS SELECT DISTINCT t.pc_key, CAST(t.date AS DATE) AS d FROM read_parquet({fs}) t
                WHERE CAST(t.date AS DATE) BETWEEN DATE '2026-05-25' AND DATE '2026-09-13'""")
den = con.execute("SELECT ptype, count(*) n FROM reg GROUP BY 1").df().set_index("ptype")["n"].to_dict()
den["ALL PCs"] = den["Windows"] + den["Mac"] + den["VM"]
den["whole registry"] = sum(v for k, v in den.items() if k in ("Windows", "Mac", "VM", "other registry groups"))
daily = con.execute("SELECT r.ptype, td.d, weekofyear(td.d) wk, count(*) n FROM td JOIN reg r USING (pc_key) GROUP BY 1, 2, 3").df()
weekly = con.execute("SELECT r.ptype, weekofyear(td.d) wk, count(DISTINCT td.pc_key) n FROM td JOIN reg r USING (pc_key) GROUP BY 1, 2").df()
rows = []
for g in ["ALL PCs", "Windows", "Mac", "VM"]:
    dd = daily if g == "ALL PCs" else daily[daily.ptype == g]
    ww = weekly if g == "ALL PCs" else weekly[weekly.ptype == g]
    if g == "ALL PCs":
        dd = dd[dd.ptype.isin(["Windows", "Mac", "VM"])].groupby(["d", "wk"], as_index=False)["n"].sum()
        ww = ww[ww.ptype.isin(["Windows", "Mac", "VM"])].groupby("wk", as_index=False)["n"].sum()   # exact only because a PC has one type
    for wk, x in dd.groupby("wk"):
        rows.append({"group": g, "week": wk, "registry_pcs": den[g], "mean_pcs_reporting_per_day": x["n"].mean(), "share_of_registry_per_day": x["n"].mean() / den[g],
                     "pcs_with_a_row_in_week": int(ww.loc[ww.wk == wk, "n"].iloc[0]), "share_of_registry_in_week": ww.loc[ww.wk == wk, "n"].iloc[0] / den[g]})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "reports" / "orion_baseline_v1" / "part4_coverage_weekly.csv", index=False)
print(out.groupby("group")[["share_of_registry_per_day", "share_of_registry_in_week"]].agg(["min", "mean", "max"]).round(3).to_string())
print(den)
