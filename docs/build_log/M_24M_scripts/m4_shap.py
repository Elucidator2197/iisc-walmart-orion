"""24-M item 1: top 10 inputs by mean |SHAP| for run a (LOGS only) and run b (METRICS only). TreeSHAP (xgboost pred_contribs, log-odds scale) of the eight issue boosters of each model on a fixed random
sample of 20,000 of the 71,631 training rows (seed 0; the validation inputs are not stored per row); mean |SHAP| per input per issue, summed over the eight issues. Reported by family = source table + source column
and summary; grouped per family (sum over the summaries) in a second table. No values of any PC are written."""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, joblib, xgboost as xgb
MOD = ROOT / "models/m_24m/variants"; OUT = ROOT / "reports/m_24m"; K = 8
X = np.load(ROOT / "models/k_24k/weekly_train_X.npy", mmap_mode="r"); names = json.loads((ROOT / "models/k_24k/weekly_train_names.json").read_text()); pos = {n: j for j, n in enumerate(names)}
rows = np.sort(np.random.RandomState(0).choice(X.shape[0], 20000, replace=False))
tab = pd.read_csv(OUT / "item1_input_split.csv").set_index("input")
res = []
for run in ("m_logs_only", "m_metrics_only"):
    cols = json.loads((MOD / run / "columns.json").read_text()); models = joblib.load(MOD / run / "models.joblib")
    Xs = np.asarray(X[:, [pos[c] for c in cols]][rows], dtype=float); tot = np.zeros(len(cols)); per_issue = []
    for i in range(K):
        m = models[i]
        s = m.booster().predict(xgb.DMatrix(m.prepare(Xs)), pred_contribs=True)[:, :-1]; a = np.abs(s).mean(0); tot += a; per_issue.append(a)
    d = pd.DataFrame({"input": cols, "mean_abs_shap_sum_over_8_issues": tot}); d["run"] = run
    d = d.join(tab[["group", "source_table", "source_column", "summary", "block"]], on="input"); d["family"] = d["source_table"] + " | " + d["source_column"].astype(str); res.append(d)
    print(run, len(cols), "inputs, sum of mean|SHAP|", tot.sum().round(3), "rows", len(rows))
R = pd.concat(res); R.to_csv(OUT / "item1_shap_all_inputs.csv", index=False)
top = R.sort_values(["run", "mean_abs_shap_sum_over_8_issues"], ascending=[True, False]).groupby("run").head(10)[["run", "family", "summary", "mean_abs_shap_sum_over_8_issues"]]; top["rank"] = top.groupby("run").cumcount() + 1
top.to_csv(OUT / "item1_shap_top10_inputs.csv", index=False)
fam = R.groupby(["run", "family"])["mean_abs_shap_sum_over_8_issues"].sum().reset_index().sort_values(["run", "mean_abs_shap_sum_over_8_issues"], ascending=[True, False]); fam["rank"] = fam.groupby("run").cumcount() + 1
fam[fam["rank"] <= 10].to_csv(OUT / "item1_shap_top10_families.csv", index=False)
pd.set_option("display.width", 220, "display.max_colwidth", 90); print(top.to_string()); print(fam[fam["rank"] <= 10].to_string())
