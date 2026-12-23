"""24-H item 1: readings-only classifier (CORE + EVENTS + NEW; no PROFILE, HISTORY, PRESENCE).
Same as the kept direct model (improve_v1 BASE, 1,158) in everything else: XGBoost step-16 setting (algos 'default'), training weeks W22-W31, the same sampled rows (71,631 train / 65,943 validation),
5 out-of-fold fits, isotonic calibration on W28-W31, seed 0. Nothing of improve_v1 is written (no fit_variant, no register): outputs only reports/h_24h/ and models/h_24h/.
Comparators (saved scores, not fitted): BASE (saved vectors), A1 profile only and A2 history only (registered direct_v1 runs, recalibrated on W28-W31 like BASE; registered all-weeks calibration also shown).
Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/H_24H_scripts/h1_readings_only.py
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")
import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.improve_v1 import core as C
from ew.improve_v1 import settings as S

T0 = time.time()
MIN_FREE_GB = 5.0
OUT = ROOT / "reports" / "h_24h"
MOD = ROOT / "models" / "h_24h"
OUT.mkdir(parents=True, exist_ok=True)
MOD.mkdir(parents=True, exist_ok=True)
lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= MIN_FREE_GB

b = C.base()
READ = ["CORE", "EVENTS", "NEW"]
cols = DT.kept_columns(1, READ)
forbidden = set(DT.kept_columns(1, ["PROFILE", "HISTORY", "PRESENCE"]))
assert not (set(cols) & forbidden)
lg(f"readings-only inputs: {len(cols)} (A4 has {len(b.cols)}); train {len(b.tr)} rows, validation {len(b.va)} rows")
params = dict(algos.resolve_params("classifier", "xgboost", "default"))
(OUT / "item1_fit_settings.json").write_text(json.dumps({"groups": READ, "n_inputs": len(cols), "params": params, "seed": S.SEED, "cal_weeks": S.CAL_WEEKS, "oof_folds": b.folds,
                                                         "n_train_rows": int(len(b.tr)), "n_validation_rows": int(len(b.va))}, indent=1, default=str))

# ---------------------------------------------------------------- fit (48 fits), calibrate, save (resumable: a finished fit is read back, never repeated)
import xgboost as xgb
if (MOD / "readings_only_scores.npz").exists() and (MOD / "readings_only_issue7.json").exists():
    z = np.load(MOD / "readings_only_scores.npz")
    raw, oof = z["raw"].astype(float), z["oof"].astype(float)
    lg("fit read back from models/h_24h (not repeated)")
else:
    sc = PL.run_classifier(b.tr, b.va, cols, "xgboost", params, S.SEED, b.folds, False, lg, keep_models=True)
    raw, oof = sc.raw, sc.oof
    np.savez_compressed(MOD / "readings_only_scores.npz", raw=raw.astype(np.float32), oof=oof.astype(np.float32))
    for i, clf in sc.models.items():
        clf.booster().save_model(str(MOD / f"readings_only_issue{i}.json"))
        st = getattr(clf.imp, "statistics_", None)
        if st is not None:
            np.save(MOD / f"readings_only_issue{i}_imputer_medians.npy", np.asarray(st, float))
    (MOD / "readings_only_columns.json").write_text(json.dumps(cols))
    lg("fit done and saved")
cal = MT.apply_cal(MT.calibrate(oof, b.tr, S.CAL_WEEKS), raw)
np.save(MOD / "readings_only_cal_W28_W31.npy", cal.astype(np.float32))

# ---------------------------------------------------------------- measures, paired
vec_ro = C.vectors(cal)
vec_full = C.base_vectors()
sm_full = C.summary(vec_full)
assert int(sm_full["h3_tickets"]) == 1158 and int(sm_full["scorable_tickets"]) == 1359, (sm_full["h3_tickets"], sm_full["scorable_tickets"])


def saved_run_vectors(experiment: str, weeks):
    r = RG.read_index()
    run = r[(r["experiment"] == experiment) & (r["status"] == "ok") & (r["kind"] == "experiment")].sort_values("date").iloc[-1]
    sv = pd.read_parquet(RG.runs_root() / run["run_id"] / "scores_validation.parquet")
    so = pd.read_parquet(RG.runs_root() / run["run_id"] / "scores_oof.parquet")
    assert (sv["pc_key"].to_numpy() == b.va["pc_key"].to_numpy()).all() and (so["pc_key"].to_numpy() == b.tr["pc_key"].to_numpy()).all()
    rawv = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
    oofv = so[[f"oof_{i}" for i in range(S.K)]].to_numpy(float)
    calv = MT.apply_cal(MT.calibrate(oofv, b.tr, weeks), rawv)
    reg = sv[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
    return run["run_id"], C.vectors(calv), C.vectors(reg), int(run["n_inputs"])


models = {"readings only (CORE+EVENTS+NEW)": (vec_ro, len(cols), "fitted here"),
          "full model (BASE, A4)": (vec_full, len(b.cols), "saved BASE")}
extra = {}
for exp, nm in (("direct_v1_A1", "profile only (A1)"), ("direct_v1_A2", "ticket history only (A2)")):
    rid, v28, vreg, ni = saved_run_vectors(exp, S.CAL_WEEKS)
    models[nm] = (v28, ni, f"saved run, recalibrated W28-W31")
    extra[nm] = (rid, vreg)

rows = []
for nm, (v, ni, src) in models.items():
    s = C.summary(v)
    rows.append(dict(model=nm, n_inputs=ni, source=src, scorable=int(s["scorable_tickets"]), named_right_top3=int(s["h3_tickets"]), top3_lo=s["h3_tickets_lo"], top3_hi=s["h3_tickets_hi"],
                     named_first=int(s["h1_tickets"]), predicted_0p25=int(s["c025_tickets"]), predicted_1=int(s["c1_tickets"]), predicted_1_lo=s["c1_tickets_lo"], predicted_1_hi=s["c1_tickets_hi"],
                     predicted_5=int(s["c5_tickets"]), predicted_5_lo=s["c5_tickets_lo"], predicted_5_hi=s["c5_tickets_hi"], hours_top3=s["h3_hours"], hours_1=s["c1_hours"], hours_5=s["c5_hours"]))
for nm, (rid, vreg) in extra.items():
    s = C.summary(vreg)
    rows.append(dict(model=nm + " [registered, all-weeks calibration]", n_inputs=models[nm][1], source=rid, scorable=int(s["scorable_tickets"]), named_right_top3=int(s["h3_tickets"]), top3_lo=s["h3_tickets_lo"],
                     top3_hi=s["h3_tickets_hi"], named_first=int(s["h1_tickets"]), predicted_0p25=int(s["c025_tickets"]), predicted_1=int(s["c1_tickets"]), predicted_1_lo=s["c1_tickets_lo"], predicted_1_hi=s["c1_tickets_hi"],
                     predicted_5=int(s["c5_tickets"]), predicted_5_lo=s["c5_tickets_lo"], predicted_5_hi=s["c5_tickets_hi"], hours_top3=s["h3_hours"], hours_1=s["c1_hours"], hours_5=s["c5_hours"]))
pd.DataFrame(rows).to_csv(OUT / "item1_models_counts.csv", index=False)

pr = []
for nm, (v, _, _) in models.items():
    if nm.startswith("readings only"):
        continue
    d = C.paired(vec_ro, v)                                               # readings-only minus the other model
    pr.append(dict(contrast=f"readings only minus {nm}", **{k: d[k] for k in d if k.startswith(("h3_tickets", "h1_tickets", "c1_tickets", "c5_tickets", "c025_tickets"))}))
pd.DataFrame(pr).to_csv(OUT / "item1_paired.csv", index=False)
lg("measures written")

# ---------------------------------------------------------------- SHAP (TreeSHAP, pred_contribs) on the validation rows, weighted to the fleet; the saved boosters are read back
w = b.va["weight"].to_numpy(float)
Xva = b.va[cols].to_numpy(float)
mean_abs = np.zeros((S.K, len(cols)))
for i in range(S.K):
    bst = xgb.Booster(); bst.load_model(str(MOD / f"readings_only_issue{i}.json"))
    med = np.nan_to_num(np.load(MOD / f"readings_only_issue{i}_imputer_medians.npy"), nan=0.0)
    Xp = np.where(np.isnan(Xva), med[None, :], Xva)
    acc = np.zeros(len(cols))
    for a0 in range(0, len(Xp), 20000):
        dm = xgb.DMatrix(np.asarray(Xp[a0:a0 + 20000], dtype=np.float32), missing=np.nan)
        contrib = bst.predict(dm, pred_contribs=True)[:, :-1]
        acc += (np.abs(contrib) * w[a0:a0 + 20000, None]).sum(0)
    mean_abs[i] = acc / w.sum()
    lg(f"SHAP issue {i}")
np.save(OUT / "item1_mean_abs_shap_by_issue.npy", mean_abs)
plain = pd.read_csv(ROOT / "docs" / "build_log" / "ISSUE_B2_INPUTS_PLAIN.csv").set_index("input")
df = pd.DataFrame({"input": cols, "mean_abs_shap_over_issues": mean_abs.mean(0), "largest_issue_mean_abs_shap": mean_abs.max(0), "issue_of_largest": [S.SHORT[j] for j in mean_abs.argmax(0)],
                   "reading": [plain["base_reading_label"].get(c, "") for c in cols], "plain_name": [plain["plain_name"].get(c, "") for c in cols]})
df = df.sort_values("mean_abs_shap_over_issues", ascending=False).reset_index(drop=True)
df.to_csv(OUT / "item1_shap_all_inputs.csv", index=False)
df.head(10).to_csv(OUT / "item1_shap_top10.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).round(1).to_string()); print(pd.DataFrame(pr).round(1).T.to_string()); print(df.head(10).to_string())
lg("done")
