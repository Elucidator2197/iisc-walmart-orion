"""21-Q3 item 6: the end-to-end table of RECONCILE_V1 section 2.5 (right issue AND right fix / right team, both in the top 3, on the 0.25%, 1% and 5% weekly lists, base 1,346) re-scored with the SAVED LTRH models
(results/kgh_v1/alerts_w15/LTRH_*_model.txt; nothing refitted) in place of B3. Definition as in 21-R: a ticket is predicted when its PC is on the list and one of its issues is in the PC's top 3; the issue asked is the PC's
highest-ranked issue among the ticket's issues inside the top 3; the label must then be in the method's top 3 for (PC, issue, Saturday). Every such alert (PC, issue, Saturday) is scored with the saved models; PCs that
are no node of the knowledge-graph world (no ticket of the 8 issues) are added at query time at the end of the PC list as in 21-D4 (src/dashboard/ltrh_alerts_all.py). The other alerts of the lists (no ticket follows)
enter no cell of the table and are not scored; a query's score does not depend on any other query, so this equals scoring every alert (checked: the 1,641 alerts of week 15 scored in 21-D4 give the same top 3 here, see q6_check).
Run:  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q6_end_to_end.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
sys.path.insert(0, "docs/build_log/EXAMINER_21Q3_scripts")
import lightgbm as lgb
from ew.core import paths

import q_common as QC
from q_common import *                                   # Base, make_weeks, saved_scores, list_info, ticket_table, hits, predicted, Boot, flags, BC, S (dashboard settings), K (=8), SATS, ROOT ...
from q3_graph_common import world, chosen, disk, log as glog, ALERTS, SC as KSC, RES3
from q3_graph_common import K as KGK

OUT3 = ROOT / "reports" / "examiner_21q3"
OUT3.mkdir(parents=True, exist_ok=True)
disk()
B = Base()
weeks = make_weeks(B)
infos = [list_info(W_, saved_scores(W_)) for W_ in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
sc = TN["scor"].to_numpy()
bt = Boot(TN)
F_ = flags(TN)
SH = [0.25, 1.0, 5.0]
preds = {s: predicted(TN, H, weeks, s) for s in SH}
log("predicted: " + ", ".join(f"{s:g}% {int(preds[s].sum())}" for s in SH))
assert [int(preds[s].sum()) for s in SH] == [145, 341, 561]
p5 = preds[5.0]
matched = np.full(len(TN), -1)
for i in np.flatnonzero(p5):
    for j in infos[int(TN["wi"].iat[i])]["top3"][int(TN["row"].iat[i])]:
        if F_[i, j]:
            matched[i] = j
            break
assert (matched[p5] >= 0).all()
day_of = np.array([weeks[int(w)].s for w in TN["wi"]])
Qt = pd.DataFrame({"pc": TN["pc"].to_numpy()[p5], "issue": matched[p5], "day": pd.to_datetime(day_of[p5])}).drop_duplicates().reset_index(drop=True)
qrow = pd.DataFrame({"pc": TN["pc"].to_numpy(), "issue": matched, "day": pd.to_datetime(day_of)}).merge(Qt.reset_index().rename(columns={"index": "r"}), on=["pc", "issue", "day"], how="left")["r"].to_numpy()
log(f"alert queries to score: {len(Qt):,} (distinct PC, issue, Saturday) for {int(p5.sum())} predicted tickets of the 5% lists")

# ---- true labels, from the same sources as 21-R (reports/reconcile_v1: KG ticket table and fix-type assignments)
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "pc", "assignment_group"])
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
fix_of, grp_of = dict(zip(asg["tk"], asg["fixtype"])), dict(zip(kgt["tk"], kgt["assignment_group"]))
c50 = list(pd.read_csv(ROOT / "results" / "kg_v2" / "fixtypes" / "labels.csv").sort_values("fixtype")["name"])

# ---- the world, extended with the PCs that are no node of it (21-D4)
meta = json.loads((ALERTS / "LTRH_models.json").read_text())
W = world()
base = W.base
n_old = len(base.pcs)
new = [p for p in dict.fromkeys(Qt["pc"]) if p not in base.pc_ix]
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
mod = reg.reindex(new).astype("object")
blank = (mod.isna() | (mod.astype(str).str.strip() == "")).to_numpy()
mix = {m_: i for i, m_ in enumerate(base.models)}
m_new = np.array([mix.get(x, -1) if not b else -1 for x, b in zip(mod, blank)], dtype=np.int64)
assert W.inp["fixtype"].pcs is base.pcs and W.inp["team"].pc_ix is base.pc_ix
base.pcs.extend(new)
base.pc_ix.update({p: n_old + i for i, p in enumerate(new)})
ext = np.concatenate([base.model_of, m_new])
for o in (base, W.inp["fixtype"], W.inp["team"]):
    o.model_of = ext
W._ctx, W._graph, W._day, W._graph_h = {}, {}, {}, {}
log(f"world extended: {len(new):,} PCs added at query time ({n_old:,} -> {len(base.pcs):,}); registry model blank {int(blank.sum())}, model name not among the known models {int(((~blank) & (m_new < 0)).sum())}")
fixc, teamc = W.target["fixtype"].classes, W.target["team"].classes
pos_f, pos_t = {c: j for j, c in enumerate(fixc)}, {c: j for j, c in enumerate(teamc)}
tk = TN["tk"].to_numpy()
true_fix = np.array([pos_f.get(c50[int(fix_of[k])], -1) if (k in fix_of and not pd.isna(fix_of[k])) else -2 for k in tk])
true_team = np.array([pos_t.get(grp_of.get(k), -1) if grp_of.get(k) is not None else -2 for k in tk])

# ---- scoring with the saved models
boost = {k: lgb.Booster(model_file=str(ALERTS / meta["kinds"][k]["model_file"])) for k in KGK.KINDS}
pr = W.score_pr_h(Qt, meta["pagerank_setting"], glog)
sc_m = {}
for kind in KGK.KINDS:
    s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
    b1, b2, b3 = W.score("B1", {}, kind, Qt), W.score("B2", s2, kind, Qt), W.score("B3", s3, kind, Qt)
    Fm = KGK.features(None, kind, b1, b2, b3, pr[kind], Qt["issue"].to_numpy())
    sc_m[kind] = {"B1": b1, "B2": b2, "B3": b3, "PRH": pr[kind], "LTRH": boost[kind].predict(Fm.reshape(-1, Fm.shape[2])).reshape(Fm.shape[0], Fm.shape[1]).astype(np.float32)}
log(f"scored {len(Qt):,} alerts with the saved models; free disk {disk():.1f} GB")
np.savez_compressed(RES3 / "q6_alert_scores.npz", **{f"{k}_{m}": v for k, d in sc_m.items() for m, v in d.items()})
Qt.assign(**{"day": Qt["day"].astype(str)}).to_parquet(RES3 / "q6_alert_queries.parquet", index=False)

# ---- check against 21-D4 on the week-15 alerts that are also queries here
old = pd.read_parquet(ALERTS / "alerts_w15_all_ltrh.parquet")
oldq = old.reset_index().rename(columns={"index": "oi"})
chk = []
for kind, pre, cls in (("fixtype", "fix", fixc), ("team", "team", teamc)):
    d36 = Qt[Qt["day"] == pd.Timestamp("2026-09-05")].reset_index()
    mm = d36.merge(oldq, left_on=["pc", "issue"], right_on=["pc_key", "issue"], how="inner")
    top = np.argsort(-sc_m[kind]["LTRH"][mm["index"].to_numpy()], 1, kind="stable")[:, :3]
    same = np.ones(len(mm), bool)
    for j in range(3):
        same &= np.array([cls[i] == o for i, o in zip(top[:, j], mm[f"{pre}{j + 1}"])])
    chk.append({"target": kind, "week_15_alert_queries_also_in_21_D4": len(mm), "identical_top3_in_order": int(same.sum())})
pd.DataFrame(chk).to_csv(OUT3 / "q6_check.csv", index=False)
print(pd.DataFrame(chk).to_string())

# ---- the table
cur = pd.read_csv(ROOT / "reports" / "reconcile_v1" / "end_to_end.csv")
cur = cur[cur["method"] == "B3"]
rows, drows = [], []
n_base = int(sc.sum())
for tgt, true_, kind in (("fix", true_fix, "fixtype"), ("team", true_team, "team")):
    ok_m, tops = {}, {}
    for m in ("B1", "B2", "B3", "LTRH"):
        top = np.argsort(-sc_m[kind][m], 1, kind="stable")[:, :3]
        ok = np.zeros(len(TN), bool)
        ix = np.flatnonzero(p5)
        ok[ix] = (top[qrow[ix].astype(int)] == true_[ix][:, None]).any(1) & (true_[ix] >= 0)
        ok_m[m] = ok
    known = true_ >= 0
    for s in SH:
        pm = preds[s]
        for m in ("B1", "B2", "B3", "LTRH"):
            c = pm & ok_m[m]
            lo, hi = bt.ci(c.astype(float))
            rows.append({"list_pct": s, "target": tgt, "method": {"LTRH": "ranker with graph (saved LTRH models)", "B3": "B3, rebuilt in the graph world (same labels)", "B2": "B2", "B1": "B1"}[m],
                         "base_tickets": n_base, "predicted": int(pm.sum()), "predicted_with_known_label": int((pm & known).sum()), "right_issue_and_label_in_top3": int(c.sum()), "lo": lo, "hi": hi,
                         "pct_of_base": 100 * c.sum() / n_base, "pct_of_predicted_with_label": 100 * c.sum() / max(int((pm & known).sum()), 1)})
        cr = cur[(cur["pct_pcs"] == s) & (cur["target"] == tgt)]
        if len(cr):
            r = cr.iloc[0]
            rows.append({"list_pct": s, "target": tgt, "method": "B3 as in the current table (RECONCILE_V1 2.5, all 50 fix types)", "base_tickets": int(r["base_tickets"]), "predicted": int(r["predicted"]),
                         "predicted_with_known_label": int(r["predicted_with_known_label"]), "right_issue_and_label_in_top3": int(r["right_issue_and_label"]), "lo": r["lo"], "hi": r["hi"], "pct_of_base": r["pct_of_base"],
                         "pct_of_predicted_with_label": r["pct_of_predicted_with_label"]})
        d = (pm & ok_m["LTRH"]).astype(float) - (pm & ok_m["B3"]).astype(float)
        lo, hi = bt.ci(d)
        drows.append({"list_pct": s, "target": tgt, "comparison": "ranker (LTRH) minus B3 (same labels), tickets", "difference": int(d.sum()), "lo": lo, "hi": hi})
        d2 = (pm & ok_m["B3"]).astype(float) - (pm & ok_m["B2"]).astype(float)
        lo, hi = bt.ci(d2)
        drows.append({"list_pct": s, "target": tgt, "comparison": "B3 minus B2 (same labels), tickets", "difference": int(d2.sum()), "lo": lo, "hi": hi})
R = pd.DataFrame(rows)
R.to_csv(OUT3 / "q6_end_to_end.csv", index=False)
D = pd.DataFrame(drows)
D.to_csv(OUT3 / "q6_end_to_end_differences.csv", index=False)
pd.set_option("display.width", 250)
print(R.round(1).to_string()); print(D.round(1).to_string())
# given the right issue (the 561 predicted at 5%): label in top 3 and first, for reference
log(f"done; free disk {disk():.1f} GB")
