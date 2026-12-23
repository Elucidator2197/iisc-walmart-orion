"""24-Q items 1-3 facts from saved rows and saved boosters (nothing fitted): positive-class weight of the kept weekly A4 XGBoost per issue (healthy rows / case rows of the training rows, and the value stored in each saved booster);
first-issue order and the share of multi-issue tickets; the detector settings of compare_v1 (grid size, drawn).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24Q_scripts/q3_weights_detectors.py"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd, xgboost as xgb
from ew.frame_v3b import settings as FS, tickets as TK, rows as RW
from ew.issue_b import measures as ME
from ew.compare_v1 import det as D, search as SR
OUT = ROOT / "reports/p_24q"; K = 8; tg = FS.targets()
rows = RW.load_rows(1, "train"); print("training rows", len(rows))
out = []
for i in range(K):
    y = rows[f"t{i}"].to_numpy(int); b = xgb.Booster(); b.load_model(str(ROOT / f"results/direct_daily_v1/models/weekly_A4/i{i}.ubj"))
    cfg = json.loads(b.save_config()); spw = cfg["learner"]["learner_train_param"].get("scale_pos_weight", None) if False else None
    gp = cfg["learner"]["gradient_booster"]["tree_train_param"]
    # scale_pos_weight lives in the objective's parameters
    obj = cfg["learner"]["objective"]; spw = obj.get("scale_pos_weight", None) or obj.get("binary_logistic_param", {}).get("scale_pos_weight") or (obj.get("reg_loss_param") or {}).get("scale_pos_weight")
    out.append(dict(issue=tg[i], case_rows=int(y.sum()), healthy_rows=int((y == 0).sum()), healthy_per_case=float((y == 0).sum() / max(1, y.sum())), booster_scale_pos_weight=spw))
pd.DataFrame(out).to_csv(OUT / "item2_positive_weight_per_issue.csv", index=False); print(pd.DataFrame(out).to_string())
P = FS.load_population(); order = TK.train_order(P)
a, b_ = FS.fv()["blocks"]["train"]; sats = {FS.ref_day(w) for w in range(a, b_ + 1)}
t = P[P.any_target].copy(); t["sat"] = ME.saturday_on_or_before(pd.to_datetime(t.opened).dt.normalize()); t = t[t.sat.isin(sats)]
n = {tg[i]: int(t[f"t{i}"].sum()) for i in range(K)}; fl = t[[f"t{i}" for i in range(K)]].to_numpy(bool)
v = TK.block_tickets(P, "validation", order)
pd.DataFrame([dict(rank=r + 1, issue=tg[i], training_block_tickets_with_issue=n[tg[i]]) for r, i in enumerate(order)]).to_csv(OUT / "item1_first_issue_order.csv", index=False)
pd.DataFrame([dict(block="training (W22-W31)", tickets=len(t), with_two_or_more_issues=int((fl.sum(1) > 1).sum())), dict(block="validation block (1,798)", tickets=len(v), with_two_or_more_issues=int((v["n_issues"] > 1).sum()), with_three=int((v["n_issues"] > 2).sum()))]).to_csv(OUT / "item1_multi_issue_tickets.csv", index=False)
print("order", [tg[i] for i in order], n, "multi train", int((fl.sum(1) > 1).sum()), "of", len(t), "validation multi", int((v['n_issues'] > 1).sum()), "of", len(v), "three", int((v['n_issues'] > 2).sum()))
rows3 = []
for a_ in D.ORDER:
    g = D.GRIDS[a_]; ng = len(SR.full_grid(g)) if g else 1; s = D.settings_of(a_)
    rows3.append(dict(detector=D.NAMES[a_], grid_combinations=ng, settings_run=len(s), how="whole grid, no draw" if ng <= 8 else "random permutation of the grid, RandomState(0), first 8", seed=0 if ng > 8 else "", settings=json.dumps(s)))
pd.DataFrame(rows3).to_csv(OUT / "item3_detector_settings.csv", index=False); print(pd.DataFrame(rows3).drop(columns="settings").to_string())
