"""24-M item 3b: PCs with any Orion reading in the 7 days before each validation Saturday, PCs scored, share scored. Saved: readings.npy (telemetry day matrix of the registry population), eligible.npy of the validation_v2 score set.
Computed here (light, DuckDB 4 GB / 2 threads): for each of the 12 daily reading tables, which registry PCs have a row in the 7 days [Saturday-7, Saturday-1], to give 'any table' and 'GPU table' counts. No scoring."""
import sys, numpy as np, pandas as pd, duckdb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "src"))
from ew.direct_daily import eligible as EL, features as F
from ew.frame_v3b import features as FE
u = EL.universe(); R = EL.reading_matrix(); elig = np.load(ROOT / "results/final_v1/scores/validation_v2/eligible.npy")
plan = F.Plan(1)
con = duckdb.connect(); con.execute("SET memory_limit='4GB'; SET threads=2"); con.register("pcs_df", pd.DataFrame({"pc_key": u})); con.execute("CREATE TEMP TABLE pcs AS SELECT * FROM pcs_df")
pos = pd.Series(np.arange(len(u)), index=u)
sats = pd.to_datetime(["2026-08-08", "2026-08-15", "2026-08-22", "2026-08-29", "2026-09-05"]); rows = []; per_table = []
for j, s in enumerate(sats):
    lo, hi = s - pd.Timedelta(days=7), s - pd.Timedelta(days=1); ad = (s - EL.RD_FIRST).days
    tele = R[:, ad - 7:ad].any(1); anyt = tele.copy(); gpu = np.zeros(len(u), bool)
    for sn in plan.spec_names:
        df = FE.read_days(con, plan.specs[sn], plan.cols[sn][:1], lo, hi, "pcs"); idx = pos.reindex(df["pc_key"].unique()).dropna().astype(int).to_numpy()
        m = np.zeros(len(u), bool); m[idx] = True; anyt |= m
        if sn == "gpu": gpu = m
        per_table.append({"saturday": str(s.date()), "table": plan.specs[sn].label, "registry_pcs_with_a_row_in_7_days": int(m.sum())})
    sc = elig[:, j]
    rows.append({"saturday": str(s.date()), "registry_population_pcs": len(u), "any_telemetry_reading_7d": int(tele.sum()), "any_reading_in_any_of_12_tables_7d": int(anyt.sum()),
                 "scored_pcs": int(sc.sum()), "scored_with_telemetry_7d": int((sc & tele).sum()), "scored_with_any_table_7d": int((sc & anyt).sum()), "scored_with_gpu_row_7d": int((sc & gpu).sum()),
                 "any_table_7d_and_scored": int((anyt & sc).sum()), "any_table_7d_not_scored": int((anyt & ~sc).sum())})
    print(rows[-1], flush=True)
D = pd.DataFrame(rows)
D["share_scored_of_any_telemetry_7d"] = D.scored_with_telemetry_7d / D.any_telemetry_reading_7d; D["share_scored_of_any_table_7d"] = D.scored_with_any_table_7d / D.any_reading_in_any_of_12_tables_7d
D.to_csv(ROOT / "reports/m_24m/item3b_population_by_saturday.csv", index=False); pd.DataFrame(per_table).to_csv(ROOT / "reports/m_24m/item3b_tables_7d_by_saturday.csv", index=False)
print(D.T.to_string())
