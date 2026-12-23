"""24-E part 3: alert outcome, Model A, and the exact counts of items a-j. Reads the per-ticket flags of e1 (reports/e2e_24e/_work) and saved reports; q_common (21-Q) for the validation score matrices
(Model A without its PCs, the hours of the 1,798 tickets). Read-only; writes json/csv to reports/e2e_24e/. No names: hashed keys in memory only, hardware model masked."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "EXAMINER_21Q_scripts"))
sys.path.insert(0, str(ROOT / "src"))
from q_common import *  # noqa: F401,F403,E402
from ew.core import paths  # noqa: E402

WORK = ROOT / "reports" / "e2e_24e" / "_work"
OUT24 = ROOT / "reports" / "e2e_24e"
ISS = list(S.ISSUES)
SH = [0.1, 0.25, 1.0, 5.0]
res = {}


def tab(name, df):
    df.to_csv(OUT24 / f"{name}.csv", index=False)
    return df


Xv = pd.read_parquet(WORK / "val_tickets.parquet")
Xt = pd.read_parquet(WORK / "test_tickets.parquet")
Lv, Lt = np.load(WORK / "val_lists5.npz"), np.load(WORK / "test_lists5.npz")
nv = np.array([int(Lv[f"n_{i}"][0]) for i in range(5)])
nt = np.array([int(Lt[f"n_{i}"][0]) for i in range(5)])
sc_v, sc_t = Xv["scor"].to_numpy(), Xt["scor"].to_numpy()
hv, ht = np.nan_to_num(Xv["hours"].to_numpy(float)), np.nan_to_num(Xt["hours"].to_numpy(float))

# ------------------------------------------------------------------------------------------------ alert outcome (validation)
rows = []
fleet_n = int(nv.sum())
for s in (1.0, 5.0):
    on = Xv[f"on_{s}"].to_numpy() & sc_v
    pr = Xv[f"pred_{s}"].to_numpy() & sc_v
    nal = int(sum(int(round(s / 100.0 * n)) for n in nv))
    a_any = Xv[on][["pc", "wi"]].drop_duplicates().shape[0]
    a_top3 = Xv[pr][["pc", "wi"]].drop_duplicates().shape[0]
    rows.append(dict(list_pct=s, alerted_pc_saturdays=nal, followed_by_any_8_issue_ticket=a_any, followed_by_ticket_with_issue_in_top3=a_top3,
                     tickets_on_alerted_pcs=int(on.sum()), tickets_predicted=int(pr.sum()), rate_any_pct=100 * a_any / nal, rate_top3_pct=100 * a_top3 / nal))
anyf = Xv[sc_v][["pc", "wi"]].drop_duplicates().shape[0]
top3f = Xv[sc_v & Xv["h3"].to_numpy()][["pc", "wi"]].drop_duplicates().shape[0]
rows.append(dict(list_pct="fleet (all scored PC-Saturdays)", alerted_pc_saturdays=fleet_n, followed_by_any_8_issue_ticket=anyf, followed_by_ticket_with_issue_in_top3=top3f,
                 tickets_on_alerted_pcs=int(sc_v.sum()), tickets_predicted=int((sc_v & Xv["h3"].to_numpy()).sum()), rate_any_pct=100 * anyf / fleet_n, rate_top3_pct=100 * top3f / fleet_n))
A = tab("alert_outcome_validation", pd.DataFrame(rows))
# per Saturday fleet rate (weekly) for the same basis
wk = []
for w in range(5):
    m = sc_v & (Xv["wi"].to_numpy() == w)
    wk.append(dict(week=w + 11, scored=int(nv[w]), any_8_issue=Xv[m][["pc"]].drop_duplicates().shape[0], top3=Xv[m & Xv["h3"].to_numpy()][["pc"]].drop_duplicates().shape[0]))
tab("alert_outcome_fleet_by_week", pd.DataFrame(wk))
print(A.round(3).to_string())

# ------------------------------------------------------------------------------------------------ Model A (validation, scored PCs)
pcs = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")
TOP = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
isA_pc = lambda keys: pcs["model"].reindex(keys).to_numpy() == TOP
isT = isA_pc(Xv["pc"].to_numpy())
B = Base(); weeks = make_weeks(B)
uniq = pd.unique(np.concatenate([W.keys for W in weeks]))
pcsat = sum(len(W.keys) for W in weeks)
a_pcsat = sum(int(isA_pc(W.keys).sum()) for W in weeks)
drv = Xv["t5"].to_numpy()
mA = dict(model_a_pcs_distinct=int(isA_pc(uniq).sum()), pcs_distinct=int(len(uniq)), model_a_pc_saturdays=a_pcsat, pc_saturdays=int(pcsat),
          tickets_model_a=int((sc_v & isT).sum()), tickets=int(sc_v.sum()), driver_tickets_model_a=int((sc_v & isT & drv).sum()), driver_tickets=int((sc_v & drv).sum()),
          hours_model_a_tickets=float(hv[sc_v & isT].sum()), hours_base=float(hv[sc_v].sum()))
rows = []
for s in SH:
    pr = Xv[f"pred_{s}"].to_numpy() & sc_v
    for i, nm in enumerate(ISS):
        c = int((pr & isT & (Xv["matched"].to_numpy() == i)).sum())
        rows.append(dict(list_pct=s, issue=nm, predicted_model_a=c))
    rows.append(dict(list_pct=s, issue="TOTAL", predicted_model_a=int((pr & isT).sum())))
    rows.append(dict(list_pct=s, issue="all predicted tickets", predicted_model_a=int(pr.sum())))
byissue = tab("modelA_predicted_by_issue", pd.DataFrame(rows))
# without its PCs: the list is refilled from below (as 23-R item 9)
infos = [list_info(W, saved_scores(W)) for W in weeks]


def list_without(W, C, mask):
    Mx = np.where(W.O, -np.inf, C); key = Mx.max(1); key2 = np.where(mask, -np.inf, key)
    o = np.lexsort((W.pos, -key2)); rank = np.empty(W.n, int); rank[o] = np.arange(W.n); rank[mask] = 10 ** 9
    return rank


TN = ticket_table(B, weeks, "new")
assert len(TN) == len(Xv) and (TN["tk"].to_numpy() == Xv["tk"].to_numpy()).all()
infos_wo = []
for wi, W in enumerate(weeks):
    i2 = dict(infos[wi]); i2["rank"] = list_without(W, infos[wi]["C"], isA_pc(W.keys)); infos_wo.append(i2)
Hwo = hits(TN, weeks, infos_wo)
rows = []
for s in SH:
    p = predicted(TN, Hwo, weeks, s) & (sc_v & ~isT)
    rows.append(dict(list_pct=s, predicted_without_model_a=int(p.sum()), remaining_tickets=int((sc_v & ~isT).sum()), hours=float(hv[p].sum()), hours_remaining=float(hv[sc_v & ~isT].sum()),
                     predicted_all_pcs=int((Xv[f"pred_{s}"].to_numpy() & sc_v).sum())))
Wo = tab("modelA_without_lists_refilled", pd.DataFrame(rows))
res["modelA"] = mA
print(mA); print(byissue[byissue.list_pct == 1.0].to_string()); print(Wo.to_string())

# ------------------------------------------------------------------------------------------------ item a: outside Slow (validation)
out = sc_v & (Xv["first"].to_numpy() != 0)
q3 = pd.read_csv(ROOT / "reports/examiner_21q3/q3_baselines_outside_slow.csv")
ia = dict(outside_slow=int(out.sum()), model_top3=int((out & Xv["h3"].to_numpy()).sum()), own_last_three=int((out & Xv["hB3"].to_numpy()).sum()))
res["a"] = ia
print(ia); print(q3.to_string())
# item b: test
ib = dict(test_base=int((sc_t & (Xt["wi"].to_numpy() < 3)).sum()), model_top3=int((sc_t & (Xt["wi"].to_numpy() < 3) & Xt["h3"].to_numpy()).sum()), own_last_three=int((sc_t & (Xt["wi"].to_numpy() < 3) & Xt["hB3"].to_numpy()).sum()))
mo = sc_t & (Xt["wi"].to_numpy() < 3) & (Xt["first"].to_numpy() != 0)
ib.update(outside_slow=int(mo.sum()), outside_model_top3=int((mo & Xt["h3"].to_numpy()).sum()), outside_own_last_three=int((mo & Xt["hB3"].to_numpy()).sum()))
res["b"] = ib; print(ib)

# ------------------------------------------------------------------------------------------------ item c: 5% list, days ahead
rows = []
for nm, X, sc, wis in (("validation", Xv, sc_v, range(5)), ("test weeks 16-18", Xt, sc_t, range(3))):
    m5 = X["pred_5.0"].to_numpy() & sc & X["wi"].isin(list(wis)).to_numpy()
    m1 = X["pred_1.0"].to_numpy() & sc & X["wi"].isin(list(wis)).to_numpy()
    for s, m in ((5.0, m5), (1.0, m1)):
        d = X["d"].to_numpy()
        r = dict(period=nm, list_pct=s, predicted=int(m.sum()))
        for k in range(1, 8):
            r[f"opened_day_{k}"] = int((m & (d == k)).sum())
        r["flagged_3_to_6_days_ahead"] = int((m & (d >= 3) & (d <= 6)).sum())
        rows.append(r)
C_ = tab("days_ahead", pd.DataFrame(rows)); print(C_.to_string())

# ------------------------------------------------------------------------------------------------ item f: PCs on the weekly 1% / 5% list with and without a past ticket
kt = pd.read_parquet(ROOT / "results/kg_v1/tickets/tickets.parquet", columns=["pc", "any_target", "resolved"])
kt = kt[kt["any_target"] & kt["resolved"].notna()]
first_res = kt.groupby("pc")["resolved"].min()
rows = []
for s in (1.0, 5.0):
    for w in range(5):
        sat = pd.Timestamp(str(Lv[f"sat_{w}"][0]))
        nl = int(round(s / 100.0 * nv[w]))
        keys = Lv[f"keys_{w}"][:nl]
        fr = first_res.reindex(keys)
        has = (fr < sat).to_numpy()
        rows.append(dict(list_pct=s, week=w + 11, saturday=str(sat.date()), alerts=nl, with_past_ticket=int(has.sum()), none=int((~has).sum())))
F_ = pd.DataFrame(rows)
tot = F_.groupby("list_pct")[["alerts", "with_past_ticket", "none"]].sum().reset_index()
tab("past_ticket_by_week", F_); tab("past_ticket_total", tot)
print(F_.to_string()); print(tot.to_string())

# ------------------------------------------------------------------------------------------------ item h: longest 10% of tickets and the hours
TNo = ticket_table(B, weeks, "old")
rows = []
for nm, T_ in (("all tickets of the 8 issues opened 8 Aug - 11 Sep, any PC, windows day 0-6 (21-N 1,798)", TNo),
               ("tickets opened day 1-7 after a Saturday, any PC (1,784)", TN),
               ("scorable tickets, day 1-7 (the 1,346 base)", TN[TN["scor"]])):
    h = np.nan_to_num(T_["hours"].to_numpy(float)); n = len(h); k10 = int(round(0.1 * n)); k1 = int(round(0.01 * n))
    o = np.sort(h)[::-1]
    rows.append(dict(ticket_set=nm, tickets=n, with_resolved_time=int(T_["hours"].notna().sum()), hours=float(h.sum()), top10pct_tickets=k10, top10pct_hours=float(o[:k10].sum()), top10pct_share=100 * float(o[:k10].sum()) / float(h.sum()),
                     top1pct_tickets=k1, top1pct_share=100 * float(o[:k1].sum()) / float(h.sum())))
H_ = tab("longest_tickets_hours", pd.DataFrame(rows)); print(H_.round(2).to_string())

# ------------------------------------------------------------------------------------------------ item i: test Driver reinstall
pm = sc_t & (Xt["wi"].to_numpy() < 3)
drvT = Xt["t5"].to_numpy()
rows = []
for s in SH:
    pr = Xt[f"pred_{s}"].to_numpy() & pm
    rows.append(dict(list_pct=s, tickets_carrying_driver=int((pm & drvT).sum()), tickets=int(pm.sum()), first_issue_driver=int((pm & (Xt["first"].to_numpy() == 5)).sum()),
                     predicted_carrying_driver=int((pr & drvT).sum()), predicted_matched_issue_driver=int((pr & (Xt["matched"].to_numpy() == 5)).sum()), predicted_all=int(pr.sum()), driver_hours=float(ht[pm & drvT].sum())))
Id = tab("test_driver_reinstall", pd.DataFrame(rows)); print(Id.to_string())
rows = []
for s in SH:
    pr = Xv[f"pred_{s}"].to_numpy() & sc_v
    rows.append(dict(list_pct=s, tickets_carrying_driver=int((sc_v & drv).sum()), first_issue_driver=int((sc_v & (Xv["first"].to_numpy() == 5)).sum()), predicted_carrying_driver=int((pr & drv).sum()),
                     predicted_matched_issue_driver=int((pr & (Xv["matched"].to_numpy() == 5)).sum())))
tab("validation_driver_reinstall", pd.DataFrame(rows))
(OUT24 / "counts_e3.json").write_text(json.dumps(res, indent=1))
