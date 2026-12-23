"""23-R item 'End to end with the learned ranker' (replaces Table 4.4): right issue AND right fix type / team, both in the top 3, on the whole-fleet weekly lists 0.1 / 0.25 / 1 / 5%, ranker (saved LTRH) against B3,
same labels (41 kept fix types), with and without the 9 note-only types in the choices, all tickets and tickets whose own fix type is a real fix. Uses the 530 alert-query scores saved by 21-Q3 (results/examiner_21q3/);
the lists are nested, so the 0.1% predicted tickets are a subset of the 5% ones and are already scored. Nothing is trained or re-scored."""
import json
from r_common import *

OUT3 = OUT23
B = Base(); weeks = make_weeks(B)
infos = [list_info(W_, saved_scores(W_)) for W_ in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
bt = Boot(TN)
F_ = flags(TN)
SH = [0.1, 0.25, 1.0, 5.0]
preds = {s: predicted(TN, H, weeks, s) for s in SH}
assert [int(preds[s].sum()) for s in SH] == [71, 145, 341, 561], [int(preds[s].sum()) for s in SH]
assert (preds[0.1] <= preds[0.25]).all() and (preds[0.25] <= preds[1.0]).all() and (preds[1.0] <= preds[5.0]).all()
p5 = preds[5.0]
matched = np.full(len(TN), -1)
for i in np.flatnonzero(p5):
    for j in infos[int(TN["wi"].iat[i])]["top3"][int(TN["row"].iat[i])]:
        if F_[i, j]:
            matched[i] = j; break
day_of = np.array([weeks[int(w)].s for w in TN["wi"]])
Qt = pd.DataFrame({"pc": TN["pc"].to_numpy()[p5], "issue": matched[p5], "day": pd.to_datetime(day_of[p5])}).drop_duplicates().reset_index(drop=True)
Qs = pd.read_parquet(ROOT / "results/examiner_21q3/q6_alert_queries.parquet")
assert len(Qs) == len(Qt) and (Qs["pc"].to_numpy() == Qt["pc"].to_numpy()).all() and (Qs["issue"].to_numpy() == Qt["issue"].to_numpy()).all() and (pd.to_datetime(Qs["day"]).to_numpy() == Qt["day"].to_numpy()).all()
qrow = pd.DataFrame({"pc": TN["pc"].to_numpy(), "issue": matched, "day": pd.to_datetime(day_of)}).merge(Qt.reset_index().rename(columns={"index": "r"}), on=["pc", "issue", "day"], how="left")["r"].to_numpy()
Z = np.load(ROOT / "results/examiner_21q3/q6_alert_scores.npz")
meta = json.loads((ROOT / "results/kgh_v1/alerts_w15/LTRH_models.json").read_text())
_cl = json.loads((ROOT / "results/kgh_v1/alerts_w15/alerts_w15_all_classes.json").read_text()); fixc, teamc = _cl["fixtype"], _cl["team"]
print(len(fixc), len(teamc))
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "pc", "assignment_group"])
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
fix_of, grp_of = dict(zip(asg["tk"], asg["fixtype"])), dict(zip(kgt["tk"], kgt["assignment_group"]))
c50 = list(pd.read_csv(ROOT / "results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")["name"])
pos_f, pos_t = {c: j for j, c in enumerate(fixc)}, {c: j for j, c in enumerate(teamc)}
tk = TN["tk"].to_numpy()
true_fix = np.array([pos_f.get(c50[int(fix_of[k])], -1) if (k in fix_of and not pd.isna(fix_of[k])) else -2 for k in tk])
true_team = np.array([pos_t.get(grp_of.get(k), -1) if grp_of.get(k) is not None else -2 for k in tk])
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]
note_idx = [pos_f[c] for c in NOTE_ONLY]
assert all(c in pos_f for c in NOTE_ONLY)
real_fix_ticket = (true_fix >= 0) & ~np.isin(true_fix, note_idx)         # the ticket's own fix type is a real fix
hours = np.where(np.isnan(TN["hours"].to_numpy(float)), 0.0, TN["hours"].to_numpy(float))
n_base = len(TN[TN["scor"]])
rows, drows = [], []
for tgt, true_, kind in (("fix type", true_fix, "fixtype"), ("team", true_team, "team")):
    for choices in (("skip the 9 note-only types", "skip9"), ("all 41 types", "all41")) if kind == "fixtype" else (("all 205 teams", "all"),):
        cname, ckey = choices
        ok_m = {}
        for m in ("B3", "LTRH"):
            S_ = Z[f"{kind}_{m}"].copy()
            if ckey == "skip9":
                S_[:, note_idx] = -np.inf
            top = np.argsort(-S_, 1, kind="stable")[:, :3]
            ok = np.zeros(len(TN), bool)
            ix = np.flatnonzero(p5)
            ok[ix] = (top[qrow[ix].astype(int)] == true_[ix][:, None]).any(1) & (true_[ix] >= 0)
            ok_m[m] = ok
        for tset, tmask in (("all tickets with a known label", true_ >= 0), ("tickets whose own fix type is a real fix", real_fix_ticket)):
            for s in SH:
                pm = preds[s] & tmask
                for m, nm in (("B3", "B3"), ("LTRH", "ranker (saved LTRH, history-only graph)")):
                    c = (pm & ok_m[m]).astype(float)
                    lo, hi = bt.ci(c); hlo, hhi = bt.ci(c * hours)
                    rows.append(dict(target=tgt, choices=cname, ticket_set=tset, list_pct=s, method=nm, predicted_in_set=int(pm.sum()), right_issue_and_label_in_top3=int(c.sum()), lo=lo, hi=hi,
                                     hours=float((c * hours).sum()), hours_lo=hlo, hours_hi=hhi, hours_of_predicted_in_set=float((pm * hours).sum())))
                d = (pm & ok_m["LTRH"]).astype(float) - (pm & ok_m["B3"]).astype(float)
                lo, hi = bt.ci(d); hlo, hhi = bt.ci(d * hours)
                drows.append(dict(target=tgt, choices=cname, ticket_set=tset, list_pct=s, ranker_minus_B3_tickets=int(d.sum()), lo=lo, hi=hi, hours_diff=float((d * hours).sum()), hours_lo=hlo, hours_hi=hhi))
R = pd.DataFrame(rows); D = pd.DataFrame(drows)
R.to_csv(OUT3 / "e2e_ranker_vs_b3.csv", index=False); D.to_csv(OUT3 / "e2e_ranker_minus_b3.csv", index=False)
extra = dict(base_tickets=int(n_base), base_hours=float(hours[TN['scor'].to_numpy()].sum()), tickets_with_known_fix=int(((true_fix >= 0) & TN['scor'].to_numpy()).sum()),
             real_fix_tickets_in_base=int((real_fix_ticket & TN['scor'].to_numpy()).sum()), predicted={str(s): int(preds[s].sum()) for s in SH},
             predicted_with_known_fix={str(s): int((preds[s] & (true_fix >= 0)).sum()) for s in SH}, predicted_real_fix={str(s): int((preds[s] & real_fix_ticket).sum()) for s in SH},
             predicted_known_team={str(s): int((preds[s] & (true_team >= 0)).sum()) for s in SH}, hours_of_predicted={str(s): float((preds[s] * hours).sum()) for s in SH})
json.dump(extra, open(OUT3 / "e2e_counts.json", "w"), indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(json.dumps(extra, indent=1)); print(R.round(1).to_string()); print(D.round(1).to_string())
