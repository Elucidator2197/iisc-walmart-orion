"""23-R item 2b/2c/2d + h/i: the kept direct A4 model (registered scores, isotonic on W28-W31) on the SAMPLED validation rows (frame world, weights restore the fleet).
Light: no input matrices are loaded (rows, tickets and saved scores only)."""
import json, numpy as np, pandas as pd
from pathlib import Path
from r_common import ROOT
import os
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")
from ew.frame_v3b import run as RN, measures as MS, rows as RW, settings as ST
from ew.compare_v1 import maint as MT
from ew.direct import registry as RG

OUT = ROOT / "reports" / "reconcile_23r"
K = 8
W = RN.World(1)
ctx = W.ctx
tr = W.rows_t
r = RG.read_index()
run = r[(r["experiment"] == "direct_v1_A4") & (r["status"] == "ok")].sort_values("date").iloc[-1]["run_id"]
sv = pd.read_parquet(RG.runs_root() / run / "scores_validation.parquet")
so = pd.read_parquet(RG.runs_root() / run / "scores_oof.parquet")
assert (sv["pc_key"].to_numpy() == W.rows_v["pc_key"].to_numpy()).all() and (so["pc_key"].to_numpy() == tr["pc_key"].to_numpy()).all()
raw = sv[[f"raw_{i}" for i in range(K)]].to_numpy(float)
oof = so[[f"oof_{i}" for i in range(K)]].to_numpy(float)
cal = MT.apply_cal(MT.calibrate(oof, tr, [28, 29, 30, 31]), raw)
h3, h1 = MS.hits(ctx, MS.rank_rows(cal, W.open_v))
key, named = MS.flag_choice(ctx, cal)
rr = np.where(ctx.has_row, ctx.row_of, 0)
ok = ctx.flags[np.arange(len(ctx.t)), named[rr]] & ctx.has_row
Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
res = {"scorable_tickets": int(ctx.has_row.sum()), "scorable_hours": float(Hh[ctx.has_row].sum()), "named_right_top3": int(h3.sum()), "named_first": int(h1.sum()), "hours_top3": float(Hh[h3].sum())}
fleet = {}
for sh in (0.1, 0.25, 1.0, 5.0):
    f = MS.flagged_fraction(ctx, key, sh)
    c = np.where(ctx.has_row, f[rr], 0.0) * ok
    fleet[sh] = c
    res[f"predicted_{sh}pct"] = float(c.sum()); res[f"hours_{sh}pct"] = float((c * Hh).sum())
    res[f"pcs_flagged_{sh}pct"] = float((f * ctx.rows['weight'].to_numpy(float)).sum())
# check against the saved BASE vectors
z = np.load(ROOT / "results/improve_v1/variants/BASE/vectors.npz")
res["check_vs_saved_BASE"] = {k: float(np.abs(z[k] - v).max()) for k, v in [("h3", h3.astype(float)), ("h1", h1.astype(float)), ("c025", fleet[0.25]), ("c1", fleet[1.0]), ("c5", fleet[5.0])]}
# AUC / AP on the sampled rows
wt = W.rows_v["weight"].to_numpy(float)
per = []
for i in range(K):
    y = W.rows_v[f"t{i}"].to_numpy(float)
    a, p = MS.auc_ap(y, wt, MS.prep_scores(raw[:, i]))
    per.append(dict(issue=ST.targets()[i], roc_auc=a, average_precision=p, positive_rows=int(y.sum()), weighted_base_rate=float((wt * y).sum() / wt.sum())))
P = pd.DataFrame(per)
P.to_csv(OUT / "i2_sampled_auc_ap_per_issue.csv", index=False)
res["roc_auc_mean_sampled"] = float(P["roc_auc"].mean()); res["ap_mean_sampled"] = float(P["average_precision"].mean())
res["n_rows_validation"] = int(len(W.rows_v)); res["sum_weights"] = float(wt.sum())
# which window / population: tickets by day offset in the sampled world
t = ctx.t
res["tickets_total"] = int(len(t)); res["tickets_in_world_with_row"] = int(ctx.has_row.sum())
d = ((t["opened"].dt.normalize() - t["sat"]).dt.days)
res["scorable_by_day_of_window"] = {int(k): int(v) for k, v in pd.Series(d[ctx.has_row]).value_counts().sort_index().items()}
json.dump(res, open(OUT / "i2_sampled_kept_model.json", "w"), indent=1)
print(json.dumps(res, indent=1)); print(P.to_string())
