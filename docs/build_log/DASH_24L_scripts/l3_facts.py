"""24-L facts that need no page: model X, item d (end to end with the displayed fix), item c (constant rules), item b (Driver reinstall tickets on model X), Figure 3.15 numbers.
Saved results only (validation weeks 11-15 and the training weeks). Aggregates only; no ticket text is written (only word counts).
    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/DASH_24L_scripts/l3_facts.py"""
import json, re, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path("<project>"); sys.path.insert(0, str(ROOT / "src"))
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.kg import settings as KS
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx
OUT = ROOT / "reports" / "dash_24l"
NOTE = list(kgx.NOTE_ONLY)
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / unexpected restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
R = {}
cls = json.loads((ROOT / "results/kgh_v1/alerts_w15/alerts_w15_all_classes.json").read_text())["fixtype"]
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]
assert keep == cls, "the 41 classes of the saved ranker differ from the 41 kept types"
real = set(keep) - set(NOTE)
rule = pd.read_csv(OUT / "item1_fix_rule_per_issue.csv")
shown = {i: set(g.loc[g["passes"], "code"]) for i, g in rule.groupby("issue_index")}
# ---------------------------------------------------------------- registry: model of each PC
pcs = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
TOP = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
isX = lambda keys: (pcs["model"].reindex(keys).to_numpy() == TOP)
chX = pcs.loc[pcs["model"] == TOP, "chassis_type"].value_counts()
R["X_chassis_counts"] = {str(k): int(v) for k, v in chX.items()}; R["X_registry_pcs"] = int((pcs["model"] == TOP).sum())
# ---------------------------------------------------------------- validation tickets
v = pd.read_parquet(ROOT / "reports/e2e_24e/_work/val_tickets.parquet"); sc = v[v["scor"]].copy()
assert len(sc) == 1346
sc["X"] = isX(sc["pc"].to_numpy())
R["fig315"] = {"scorable": 1346, "X_scorable": int(sc["X"].sum()), "driver_first": int((sc["first"] == 5).sum()), "X_driver_first": int((sc["X"] & (sc["first"] == 5)).sum()),
               "first_issue_counts": {ISS[i]: int((sc["first"] == i).sum()) for i in range(8)}}
mp = pd.read_csv(ROOT / "reports/reconcile_23r/modelA_populations.csv"); mp = mp[mp["population"].str.startswith("(a) validation")]
pcrow = mp[mp["measure"].str.startswith("distinct PCs")].iloc[0]; R["fig315"]["X_pcs"] = int(pcrow["model_A"]); R["fig315"]["scored_pcs"] = int(pcrow["of"])
# ---------------------------------------------------------------- item c: constant rules on the 1,346
F = sc[[f"t{i}" for i in range(8)]].to_numpy()
c = {"fixed_three_most_common_Slow_Driver_Disk_any_issue_carried": int(F[:, [0, 5, 4]].any(1).sum()), "Boot_Disk_Driver_any_issue_carried": int(F[:, [3, 4, 5]].any(1).sum()),
     "Boot_Disk_Driver_first_issue_in_set": int(sc["first"].isin([3, 4, 5]).sum()), "non_Slow_first_issue": int((sc["first"] != 0).sum()),
     "first_issue_counts_Boot_Disk_Driver": [int((sc["first"] == i).sum()) for i in (3, 4, 5)]}
q3 = pd.read_csv(ROOT / "reports/examiner_21q3/q3_baselines_outside_slow.csv")
c["saved_21q3_rows"] = q3[q3["baseline"].str.startswith("(a)")][["scope", "tickets", "baseline_right"]].to_dict("records")
R["item_c"] = c
# ---------------------------------------------------------------- item d: the 341 predicted tickets of the 1% list
P = sc[sc["pred_1.0"]].copy(); assert len(P) == 341
fa = P["fix_all"].astype(str)
P["real_rec"] = fa.isin(real)
Q = pd.read_parquet(ROOT / "results/examiner_21q3/q6_alert_queries.parquet"); Q["day"] = pd.to_datetime(Q["day"])      # saved 21-Q3 item 6: the saved ranker on the 5%-list alert queries (validation weeks, old world; no refit)
Z = np.load(ROOT / "results/examiner_21q3/q6_alert_scores.npz"); S_L = Z["fixtype_LTRH"]; S_B3 = Z["fixtype_B3"]
qi = pd.Series(np.arange(len(Q)), index=pd.MultiIndex.from_frame(Q[["pc", "issue", "day"]]))
key = list(zip(P["pc"], P["matched"].astype(int), pd.to_datetime(P["s"])))
have = [k in qi.index for k in key]
R["item_d"] = {"predicted": 341, "alert_queries_found_in_saved_scores": int(sum(have))}
P = P[np.array(have)].copy() if not all(have) else P
ix = qi.reindex(list(zip(P["pc"], P["matched"].astype(int), pd.to_datetime(P["s"])))).to_numpy().astype(int)
true = P["true_fix"].to_numpy()
def top(Sc, k, skip=False):
    A = Sc[ix].copy()
    if skip:
        A[:, [cls.index(x) for x in NOTE]] = -np.inf
    return np.argsort(-A, axis=1, kind="stable")[:, :k]
def hit(Sc, skip=False):
    o = top(Sc, 3, skip); return np.array([t >= 0 and t in r for t, r in zip(true, o)])
rr = P["real_rec"].to_numpy()
d = R["item_d"]
d.update(real_recorded=int(rr.sum()), any_recorded_50=int(fa.ne("").sum()), ranker_top3_raw=int((hit(S_L) & rr).sum()), ranker_top3_skip9=int((hit(S_L, True) & rr).sum()),
         b3_top3_raw=int((hit(S_B3) & rr).sum()), b3_top3_skip9=int((hit(S_B3, True) & rr).sum()), saved_chain_e1_all_known=int(P["okfix_all_LTRH"].sum()), reproduced_e1_all_known=int((hit(S_L) & P["known_fix"].to_numpy()).sum()))
# the fix displayed by the rule: first real type in the ranker's order, shown for the matched issue, within the top 10
order = np.argsort(-S_L[ix], axis=1, kind="stable")
disp, place = [], []
for r, iss in zip(order, P["matched"].astype(int)):
    got = next(((cls[o], j + 1) for j, o in enumerate(r[:10]) if cls[o] in real and cls[o] in shown[int(iss)]), (None, None))
    disp.append(got[0]); place.append(got[1])
P["disp"], P["place"] = disp, place
d["displayed_rule_equals_recorded_real"] = int(sum(1 for a, b, r_ in zip(disp, fa, rr) if r_ and a == b))
d["displayed_none"] = int(sum(1 for a in disp if a is None)); d["displayed_some"] = int(sum(1 for a in disp if a is not None))
d["displayed_equals_recorded_any_type"] = int(sum(1 for a, b in zip(disp, fa) if a is not None and a == b))
# ---------------------------------------------------------------- item b: Driver reinstall tickets on model X
t = pd.read_parquet(KS.root() / "tickets" / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(8)])
a = pd.read_parquet(ROOT / "results/kg_v2/fixtypes/assignments.parquet"); nm = dict(zip(names["fixtype"].astype(int), names["name"])); a["code"] = a["fixtype"].map(nm)
SAT1 = KS.VAL_SATURDAYS[0]
tr = t[t["any_target"] & t["resolved"].notna() & (t["resolved"] < SAT1)].merge(a[["tk", "code"]], on="tk", how="left")
trF = tr[[f"t{i}" for i in range(8)]].to_numpy(); tr["first"] = np.where(trF.any(1), trF.argmax(1), -1)
tr["X"] = isX(tr["pc"].to_numpy())
vt = sc[sc["X"] & (sc["first"] == 5)][["tk", "opened_week"]] if "opened_week" in sc else sc[sc["X"] & (sc["first"] == 5)][["tk"]]
vcode = sc[["tk"]].merge(t[["tk", "opened"]], on="tk", how="left").merge(a[["tk", "code"]], on="tk", how="left")
vX = sc.loc[sc["X"] & (sc["first"] == 5), ["tk"]].merge(vcode, on="tk")
tX = tr[tr["X"] & (tr["first"] == 5)]
def summ(df, label):
    n = len(df); rec = int(df["code"].notna().sum()); ft25 = int((df["code"] == "FT25").sum())
    wk = df["opened"].dt.isocalendar().week.value_counts()
    return {"set": label, "tickets": n, "with_recorded_fix_type": rec, "FT25": ft25, "FT25_share_of_all_pct": 100 * ft25 / n if n else None, "FT25_share_of_recorded_pct": 100 * ft25 / rec if rec else None,
            "distinct_weeks_with_ticket": int(len(wk)), "weeks_with_at_least_5": int((wk >= 5).sum()), "tickets_per_week": {int(k): int(v) for k, v in wk.sort_index().items()}}
R["item_b"] = [summ(vX, "validation, first issue Driver reinstall, scorable, hardware model X"), summ(tX, "training (resolved before the first validation Saturday), first issue Driver reinstall, hardware model X")]
# words of the short descriptions (aggregate counts only)
ts = paths.get_ticket_store()
want = set(vX["tk"]) | set(tX["tk"])
txt = {}
for w in range(5, 38):
    f = ts / f"2026-W{w:02d}.parquet"
    if not f.exists():
        continue
    dd = pd.read_parquet(f, columns=["number", "short_description"]); dd["tk"] = [pc_key(n, "tk") for n in dd["number"]]
    dd = dd[dd["tk"].isin(want)]
    for k_, s_ in zip(dd["tk"], dd["short_description"]):
        txt.setdefault(k_, str(s_ or ""))
STOP = set("a an the of to in on and or for with is are was were be been it its this that at by from as not no has have had i my me we you your please pc computer laptop device user".split())
def words(tks):
    cnt = Counter(); n_t = 0
    for k_ in tks:
        if k_ in txt:
            n_t += 1
            for w_ in set(re.findall(r"[a-z][a-z\-']+", txt[k_].lower())):           # each word counted once per ticket
                if w_ not in STOP and len(w_) > 2:
                    cnt[w_] += 1
    return n_t, cnt
nv, cv = words(vX["tk"]); nt, ct = words(tX["tk"]); na, ca = words(list(vX["tk"]) + list(tX["tk"]))
R["words"] = {"validation_tickets_with_text": nv, "training_tickets_with_text": nt, "all_with_text": na, "validation_top30": cv.most_common(30), "training_top30": ct.most_common(30), "all_top30": ca.most_common(30)}
(OUT / "_facts_l3.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps({k: v for k, v in R.items() if k != "words"}, indent=1, default=str)[:6000])
print(json.dumps(R["words"], indent=0)[:3500])
