"""23-R small counts: (a) hours of the 14 tickets of Sat 8 Aug; (b) day-of-window shares of the caught tickets; (h, i) whole-fleet AUC and AP of the kept model (calibrated chance; all rows, rows without the issue open);
(j) logistic regression on the sampled rows: named right / first against the kept XGBoost. Saved scores only."""
import json, os
from r_common import *
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")
from sklearn.metrics import roc_auc_score, average_precision_score
from ew.frame_v3b import run as RN, measures as MS
from ew.compare_v1 import maint as MT
from ew.direct import registry as RG

B = Base(); weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
# ---- (a) the 14 tickets opened on Sat 8 Aug
tt = B.tt; d = tt["opened"].dt.normalize(); m = (d == pd.Timestamp("2026-08-08")).to_numpy()
hh = tt.loc[m, "hours"].to_numpy(float)
res_a = dict(tickets_opened_sat_8_aug=int(m.sum()), with_resolved_time=int((~np.isnan(hh)).sum()), hours=float(np.nansum(hh)),
             scorable=int(ticket_table(B, weeks, "old").query("d == 0 and wi == 0")["scor"].sum()))
print("(a)", res_a)
# ---- (h)(i) whole fleet AUC / AP on calibrated chances; labels = ticket of the issue on the PC in the 21-R window
Tn = ticket_table(B, weeks, "new"); F = flags(Tn)
aucs = {"all rows": [], "issue not open": []}; aps = {"all rows": [], "issue not open": []}
Y, Cc, Oo = [], [], []
for i, W in enumerate(weeks):
    y = np.zeros((W.n, K), bool)
    mm = ((Tn["wi"] == i) & Tn["scor"]).to_numpy(); rr = Tn.loc[mm, "row"].to_numpy()
    for k in range(K):
        np.logical_or.at(y[:, k], rr[F[mm][:, k]], True)
    Y.append(y); Cc.append(infos[i]["C"]); Oo.append(W.O)
Y, Cc, Oo = np.concatenate(Y), np.concatenate(Cc), np.concatenate(Oo)
rows = []
for k in range(K):
    r = dict(issue=S.SHORT[k], PC_Saturdays=len(Y), positives_all=int(Y[:, k].sum()))
    for nm, keep in (("all rows", np.ones(len(Y), bool)), ("issue not open", ~Oo[:, k])):
        r[f"roc_auc_{nm}"] = float(roc_auc_score(Y[keep, k], Cc[keep, k])); r[f"ap_{nm}"] = float(average_precision_score(Y[keep, k], Cc[keep, k]))
        r[f"rows_{nm}"] = int(keep.sum()); r[f"positives_{nm}"] = int(Y[keep, k].sum())
    rows.append(r)
A = pd.DataFrame(rows); A.to_csv(OUT23 / "i_whole_fleet_auc_ap.csv", index=False)
print(A.round(4).to_string()); print("means:", {c: float(A[c].mean()) for c in A.columns if c.startswith(("roc", "ap"))})
# ---- (b) day of window of the tickets caught by the weekly 1% / 5% lists, 21-R weekly A4 (whole fleet) and BASE (sampled)
H = hits(Tn, weeks, infos); dd = (Tn["d"]).to_numpy()
out = []
for sh in (1.0, 5.0):
    p = predicted(Tn, H, weeks, sh)
    c = pd.Series(dd[p]).value_counts().sort_index()
    out.append(dict(list_pct=sh, population="whole fleet 21-R window (day 1-7), predicted", **{f"day{k}": int(v) for k, v in c.items()}, total=int(p.sum())))
W0 = RN.World(1); ctx = W0.ctx; tr = W0.rows_t
r = RG.read_index(); run = r[(r["experiment"] == "direct_v1_A4") & (r["status"] == "ok")].sort_values("date").iloc[-1]["run_id"]
sv = pd.read_parquet(RG.runs_root() / run / "scores_validation.parquet"); so = pd.read_parquet(RG.runs_root() / run / "scores_oof.parquet")
raw = sv[[f"raw_{i}" for i in range(K)]].to_numpy(float); oof = so[[f"oof_{i}" for i in range(K)]].to_numpy(float)
cal = MT.apply_cal(MT.calibrate(oof, tr, [28, 29, 30, 31]), raw)
key, named = MS.flag_choice(ctx, cal); rr_ = np.where(ctx.has_row, ctx.row_of, 0); ok = ctx.flags[np.arange(len(ctx.t)), named[rr_]] & ctx.has_row
day0 = ((ctx.t["opened"].dt.normalize() - ctx.t["sat"]).dt.days).to_numpy()
for sh in (1.0, 5.0):
    f = MS.flagged_fraction(ctx, key, sh); c = np.where(ctx.has_row, f[rr_], 0.0) * ok
    row = dict(list_pct=sh, population="sampled rows BASE, window day 0-6 (fleet list)", total=float(c.sum()))
    for k in range(7): row[f"day{k}"] = float(c[day0 == k].sum())
    out.append(row)
O = pd.DataFrame(out); O.to_csv(OUT23 / "i_caught_by_day.csv", index=False); print(O.round(1).to_string())
# ---- (j) logistic regression of the step-21 search on the sampled rows
best = json.loads(Path("/dev/null").read_text() or "{}") if False else None
import glob
recs = [(Path(f).stem, json.load(open(f))) for f in glob.glob(str(ROOT / "results/compare_v1/store/clf/direct/LR/*.json"))]
stem, rec = max(recs, key=lambda x: x[1]["cv"]["cv_top3_tickets"])
Lcal = np.load(ROOT / "results/compare_v1/clf/direct/LR" / stem / "valid_cal.npy").astype(float)
h3x, h1x = MS.hits(ctx, MS.rank_rows(Lcal, W0.open_v)); h3b, h1b = MS.hits(ctx, MS.rank_rows(cal, W0.open_v))
bt_ = MS.resample(ctx, np.column_stack([(h1x.astype(float) - h1b), (h3x.astype(float) - h3b)]))
res_j = dict(lr_setting=stem, lr_named_top3=int(h3x.sum()), lr_named_first=int(h1x.sum()), xgb_named_top3=int(h3b.sum()), xgb_named_first=int(h1b.sum()),
             first_diff=int(h1x.sum() - h1b.sum()), first_lo=float(np.percentile(bt_[:, 0], 2.5)), first_hi=float(np.percentile(bt_[:, 0], 97.5)),
             top3_diff=int(h3x.sum() - h3b.sum()), top3_lo=float(np.percentile(bt_[:, 1], 2.5)), top3_hi=float(np.percentile(bt_[:, 1], 97.5)))
print("(j)", res_j)
json.dump(dict(a=res_a, j=res_j), open(OUT23 / "small_counts_a_j.json", "w"), indent=1)
