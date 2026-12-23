"""24-I items 3 (first-search settings), 4 (0.1% lists, validation weeks 11-15) and 5 (issue shares of Figure 3.15). Saved files only; nothing fitted or scored.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/I_24I_scripts/i_small.py"""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT)
import numpy as np, pandas as pd
OUT = ROOT / "reports" / "i_24i"; OUT.mkdir(exist_ok=True)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
# ---------------------------------------------------------------- item 3a: the search behind the kept XGBoost (issue_b2 round 2, arm A4 = the kept inputs)
d = pd.read_csv("reports/issue_b2/selection_all_settings.csv"); x = d[(d.arm == "A4") & (d.algo == "xgboost")].copy()
x["spec"] = x["skey"].map(lambda s: json.loads(s)["setting"])
x["learning_rate"] = x.spec.map(lambda s: s["learning_rate"]); x["max_depth"] = x.spec.map(lambda s: s["max_depth"]); x["n_estimators"] = x.spec.map(lambda s: s["n_estimators"])
x["subsample"] = x.spec.map(lambda s: s["subsample"]); x["min_child_weight"] = x.spec.map(lambda s: s["min_child_weight"])
A = x[["scaling", "learning_rate", "max_depth", "n_estimators", "subsample", "min_child_weight", "raw_top3_named", "scorable_tickets", "mean_roc_auc_over_issues", "auc_rank", "screened", "cal_top3_named", "is_best"]].sort_values("auc_rank")
A.to_csv(OUT / "item3a_kept_xgboost_search_issue_b2_A4.csv", index=False); print(A.to_string())
# ---------------------------------------------------------------- item 3b/c: compare_v1 (8 settings each, chosen on the training weeks)
c = pd.read_csv("reports/compare_v1/clf_direct_settings_cv_and_validation.csv"); c = c[c.algorithm.isin(["XGB", "LGBM"])].copy()
st = c["setting"].map(lambda s: eval(s)); keys = sorted({k for s in st for k in s})
for k in keys: c[k] = st.map(lambda s, k=k: s.get(k))
C = c[["algorithm", "setting_index", *keys, "chosen_by_training_weeks", "cv_top3_tickets", "cv_roc_auc_mean", "validation_top3_tickets", "validation_roc_auc_mean"]]
C.to_csv(OUT / "item3bc_compare_v1_xgboost_lightgbm_8_settings.csv", index=False); print(C.to_string())
# ---------------------------------------------------------------- item 4: 0.1% list, model and rule lists, validation weeks 11-15
L = pd.read_csv("reports/final_v1/v2_validation/lists.csv"); L = L[L.list_pct == 0.1][["method", "alerts_per_week", "alerts_total", "tickets_on_list", "tickets_predicted", "lo", "hi", "pct_of_base_tickets", "hours_predicted", "hours_lo", "hours_hi", "pct_of_base_hours", "tickets_predicted_without_resolved_time"]]
L["base_tickets"] = 1346; L["base_hours"] = 107866.3
L.to_csv(OUT / "item4_list_0p1_validation.csv", index=False); print(L.to_string())
# ---------------------------------------------------------------- item 5: issue shares
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
from ew.frame_v3b import settings as ST, tickets as TK
P = ST.load_population(); V = TK.block_tickets(P, "validation", TK.train_order(P))
n_all = V["prim"].value_counts().reindex(range(8)).fillna(0).astype(int).to_numpy()
b = json.load(open("results/improve_v1/variants/BASE/result.json")); n_sc = np.array([int(b[f"issue{i}_tickets"]) for i in range(8)])
v = pd.read_parquet("results/final_v1/kg/v2_validation_nofam_tickets.parquet"); n_w = v.loc[v.scor, "first"].value_counts().reindex(range(8)).fillna(0).astype(int).to_numpy()
S = pd.DataFrame({"issue": ISS, "all_1798_tickets": n_all, "share_all_1798": n_all / n_all.sum(), "scorable_1359_sampled_frame": n_sc, "share_scorable_1359": n_sc / n_sc.sum(), "scorable_1346_weekly": n_w, "share_scorable_1346": n_w / n_w.sum()})
S.to_csv(OUT / "item5_issue_shares.csv", index=False); print(S.round(4).to_string(), n_all.sum(), n_sc.sum(), n_w.sum())
