"""24-M item 3c/3d: operating system of the scored PCs on 5 Sep 2026 (week 15 Saturday), registry field operating_system (the field behind the pf_os inputs), and the value counts of the role (device_role_type) and version class (pf_os) profile fields. Saved registry + saved eligible.npy; no scoring."""
import sys, numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "src"))
from ew.core import paths
from ew.direct_daily import eligible as EL
from ew.frame_v3b import static as SC
u = EL.universe(); elig = np.load(ROOT / "results/final_v1/scores/validation_v2/eligible.npy")[:, 4]; scored = set(u[elig])
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population", "operating_system", "device_role_type"]).drop_duplicates("pc_key")
pop = reg[reg["in_population"]]; sc = pop[pop["pc_key"].isin(scored)].copy(); assert len(sc) == int(elig.sum()), (len(sc), elig.sum())
n = len(sc); sc["raw"] = sc["operating_system"]; missing = int(sc["raw"].isna().sum() + (sc["raw"].astype(str).str.strip() == "").sum())
sc["cls"] = sc["raw"].map(SC._os_class)
def major(s):
    s = str(s)
    return "Windows 11" if "Windows 11" in s else "Windows 10" if "Windows 10" in s else ("missing" if s in ("None", "nan", "") else "not Windows 10/11")
sc["major"] = sc["raw"].map(major)
raw = sc["raw"].fillna("(missing)").value_counts().rename_axis("operating_system_value").reset_index(name="scored_pcs"); raw["share"] = raw["scored_pcs"] / n
raw.to_csv(ROOT / "reports/m_24m/item3c_os_values_week15.csv", index=False)
maj = sc["major"].value_counts().rename_axis("major_release").reset_index(name="scored_pcs"); maj["share"] = maj["scored_pcs"] / n; maj.to_csv(ROOT / "reports/m_24m/item3c_os_major_week15.csv", index=False)
cl = sc["cls"].value_counts().rename_axis("pf_os_class").reset_index(name="scored_pcs"); cl["share"] = cl["scored_pcs"] / n; cl.to_csv(ROOT / "reports/m_24m/item3c_os_class_week15.csv", index=False)
print("scored", n, "missing field", missing, "distinct raw values", sc["raw"].nunique()); print(raw.to_string()); print(maj.to_string()); print(cl.to_string())
nonwin = sc[~sc["raw"].astype(str).str.contains("Windows")]; print("non-Windows scored PCs:", len(nonwin), nonwin["raw"].value_counts().to_dict())
# definitions: values of the role field in the registry population (raw) and in the kept pf_role inputs
rr = pop["device_role_type"].astype(str); top = rr.value_counts().head(6).index
role_pop = pd.DataFrame({"distinct_raw_values_registry_population": [rr.nunique()], "values_kept_as_inputs_top6_plus_other": [len(set(rr.where(rr.isin(top), "other")))]})
rs = sc["device_role_type"].astype(str); rs2 = rs.where(rs.isin(top), "other").value_counts().rename_axis("rank_by_scored_count").reset_index(name="scored_pcs"); rs2["share"] = rs2["scored_pcs"] / n
rs2["rank_by_scored_count"] = np.arange(1, len(rs2) + 1); rs2.to_csv(ROOT / "reports/m_24m/item3d_role_counts_week15.csv", index=False)
print(role_pop.to_string()); print(rs2.to_string())
t = pd.read_csv(ROOT / "results/frame_v3b/frame/gap1/inputs_table.csv"); print("pf_role inputs in table:", (t.input.str.startswith("pf_role__")).sum(), "kept", ((t.input.str.startswith("pf_role__")) & (t.decision == "kept")).sum(), "| pf_os inputs:", (t.input.str.startswith("pf_os__")).sum(), "kept", ((t.input.str.startswith("pf_os__")) & (t.decision == "kept")).sum())
print("registry population PCs", len(pop), "operating_system distinct", pop["operating_system"].nunique(), "missing", int(pop["operating_system"].isna().sum()))
