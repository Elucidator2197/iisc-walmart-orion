"""24-Q items 6 and 7 (saved tables and saved scores only; nothing fitted).
 item 6a  training tickets (8 issues, resolved before the first validation Saturday, as 24-L item 1) whose FIRST issue (training order) is Crash and whose fix type is a real type (the 32 of 24-L: the 41 of the ranker minus the 9 note-only types)
 item 6b  the 75 scorable validation Crash tickets (first issue): the fix types the saved alert-time ranker (LTRH, models/k_24k/ranker_scores_validation.npz) puts first
 item 7   week-15 1% list: what fills the ranker's top three places for the alerts whose shown fix is at place 4-10 or absent (24-L rule: reports/dash_24l/item1_fix_rule_per_issue.csv)
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24Q_scripts/q2_fix_items.py"""
import os, sys, json, time, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.kg import settings as KS
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx, evaluate as EV, settings as S
from ew.frame_v3b import settings as FS, tickets as TK
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
OUT = ROOT / "reports/p_24q"; K = 8; CRASH = 2
names = TG2.fixtype_names().sort_values("fixtype"); nm = dict(zip(names["fixtype"].astype(int), names["name"]))
c50 = list(names["name"]); keep41 = [c for c in c50 if c not in GENERIC]; real = set(keep41) - set(kgx.NOTE_ONLY)
print("fix types:", len(c50), "ranker choices:", len(keep41), "note-only:", len(kgx.NOTE_ONLY), "real:", len(real), "generic (not offered):", len(GENERIC))

# ------------------------------------------------------------------ 6a
t = pd.read_parquet(KS.root() / "tickets" / "tickets.parquet", columns=["tk", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
a = pd.read_parquet(KS.root().parent / "kg_v2" / "fixtypes" / "assignments.parquet"); a["code"] = a["fixtype"].map(nm)
P = FS.load_population(); order = TK.train_order(P); pos = {i: n for n, i in enumerate(order)}
tr = t[t["any_target"] & t["resolved"].notna() & (t["resolved"] < KS.VAL_SATURDAYS[0])].merge(a[["tk", "code"]], on="tk", how="left")
fl = tr[[f"t{i}" for i in range(K)]].to_numpy(bool)
tr["prim"] = [min(np.flatnonzero(r), key=lambda i: pos[i]) for r in fl]
print("training tickets", len(tr), "(24-L: 10,780); with real fix", int(tr["code"].isin(real).sum()), "(24-L: 6,584)")
cr = tr[tr["prim"] == CRASH]
cr_real = cr[cr["code"].isin(real)]
vc = cr_real["code"].value_counts()
rows = [dict(item="6a", measure="training tickets, first issue Crash", value=len(cr)), dict(item="6a", measure="... with a real fix type", value=len(cr_real)),
        dict(item="6a", measure="... real types used (of 32)", value=int(vc.size)),
        dict(item="6a", measure="... with a note-only type", value=int(cr["code"].isin(kgx.NOTE_ONLY).sum())), dict(item="6a", measure="... with a generic type (not offered by the ranker)", value=int(cr["code"].isin(GENERIC).sum())),
        dict(item="6a", measure="... with no assigned type", value=int(cr["code"].isna().sum()))]
for r_, (c, n) in enumerate(vc.head(8).items(), 1): rows.append(dict(item="6a", measure=f"real type #{r_}: {c}", value=int(n), share_of_crash_real=n / len(cr_real)))
top5 = list(vc.head(5).index); print("top 5 real types for Crash:", top5, [int(vc[c]) for c in top5], "share of crash real", float(vc.head(5).sum() / len(cr_real)))
rows.append(dict(item="6a", measure="top 5 together", value=int(vc.head(5).sum()), share_of_crash_real=float(vc.head(5).sum() / len(cr_real))))
# the same on the issue counted by membership (24-L definition: any ticket with the Crash flag)
cm = tr[tr["t2"] & tr["code"].isin(real)]; rows.append(dict(item="6a", measure="context: tickets with the Crash flag (any position) and a real type (24-L: 669)", value=len(cm)))

# ------------------------------------------------------------------ 6b
z = np.load(ROOT / "models/k_24k/ranker_scores_validation.npz", allow_pickle=True); cls41 = list(np.load(ROOT / "models/k_24k/classes.npz", allow_pickle=True)["fixtype"])
assert cls41 == keep41, "class order differs from the 41 offered types"
first = z["first"]; m = first == CRASH; sc = z["fixtype_LTRH"]
print("scorable validation Crash tickets (first issue):", int(m.sum()))
fst = pd.Series([cls41[j] for j in sc[m].argmax(1)]).value_counts()
top3 = list(fst.head(3).index)
for r_, (c, n) in enumerate(fst.head(6).items(), 1): rows.append(dict(item="6b", measure=f"ranker first choice #{r_}: {c}", value=int(n), of=int(m.sum()), in_top5_of_6a=bool(c in top5), note_only=bool(c in kgx.NOTE_ONLY)))
rows.append(dict(item="6b", measure="first-choice types used (of 41)", value=int(fst.size), of=int(m.sum())))
rows.append(dict(item="6b", measure="top-3 first-choice types that are among the 6a five", value=int(sum(c in top5 for c in top3)), of=3))
rows.append(dict(item="6b", measure="tickets whose first choice is one of the 6a five", value=int(sum(n for c, n in fst.items() if c in top5)), of=int(m.sum())))
rows.append(dict(item="6b", measure="tickets whose first choice is a note-only type", value=int(sum(n for c, n in fst.items() if c in kgx.NOTE_ONLY)), of=int(m.sum())))
top3sets = [set(cls41[j] for j in np.argsort(-r)[:3]) for r in sc[m]]
rows.append(dict(item="6b", measure="tickets with at least one of the 6a five in the ranker's top 3", value=int(sum(len(s & set(top5)) > 0 for s in top3sets)), of=int(m.sum())))
print("ranker first choice for Crash:", dict(fst.head(6))); pd.DataFrame(rows).to_csv(OUT / "item6_crash_fix_types.csv", index=False)
pd.DataFrame({"fixtype": vc.index, "tickets": vc.values}).to_csv(OUT / "item6a_crash_real_types_all.csv", index=False)

# ------------------------------------------------------------------ 7
Pv = EV.Period("q_w15", "validation_v2", [S.VALIDATION[4]], pd.Timestamp("2026-09-12"), log=lambda m_: None)
W = Pv.weeks[0]; n1 = int(Pv.nl(1.0)[0]); onl = np.flatnonzero(W.rank < n1); onl = onl[np.argsort(W.rank[onl])]
L = pd.DataFrame({"pc_key": W.keys[onl], "issue": W.top3[onl, 0], "rank": W.rank[onl] + 1}); print("week-15 1% list:", len(L))
RES = ROOT / "results/kgh_v1/alerts_w15"
A = pd.read_parquet(RES / "alerts_w15_all_ltrh.parquet"); Sx = np.load(RES / "alerts_w15_all_fix_scores.npy"); cls = json.loads((RES / "alerts_w15_all_classes.json").read_text())["fixtype"]
assert cls == keep41
kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
ai = kidx.reindex(pd.MultiIndex.from_frame(L[["pc_key", "issue"]])).to_numpy(); assert not np.isnan(ai).any(); ai = ai.astype(int)
rule = pd.read_csv(ROOT / "reports/dash_24l/item1_fix_rule_per_issue.csv")
typ = {i: set(g.loc[g["passes"], "code"]) for i, g in rule.groupby("issue_index")}; typ_any = set().union(*typ.values())
ordr = np.argsort(-Sx[ai], axis=1, kind="stable")
places = np.zeros(len(L), int)
for n_, (o, i) in enumerate(zip(ordr, L["issue"])):
    for j, c in enumerate(o[:10]):
        if cls[c] in real and cls[c] in typ[int(i)]:
            places[n_] = j + 1; break
bk = {"rank 1": int((places == 1).sum()), "rank 2-3": int(((places >= 2) & (places <= 3)).sum()), "rank 4-10": int((places >= 4).sum()), "none": int((places == 0).sum())}
print("buckets", bk, "(24-L: 388 / 520 / 1,913 / 69)")
assert (bk["rank 1"], bk["rank 2-3"], bk["rank 4-10"], bk["none"]) == (388, 520, 1913, 69), "bucket control failed"
sel = (places == 0) | (places >= 4); print("alerts in the 4-10 or none groups:", int(sel.sum()))
cnt = dict(note_only=0, real_typical_own=0, real_typical_other=0, real_typical_none=0); has_note = 0; per_issue = {}
for o, i in zip(ordr[sel], L["issue"].to_numpy()[sel]):
    hn = False
    for c in o[:3]:
        code = cls[c]
        if code in kgx.NOTE_ONLY: k = "note_only"; hn = True
        elif code in typ[int(i)]: k = "real_typical_own"
        elif code in typ_any: k = "real_typical_other"
        else: k = "real_typical_none"
        cnt[k] += 1
    has_note += hn
n_places = 3 * int(sel.sum()); 
res = [dict(item="7", measure="alerts on the week-15 1% list", value=len(L)), dict(item="7", measure="alerts with shown fix at place 4-10", value=bk["rank 4-10"]), dict(item="7", measure="alerts with no typical fix in the top 10", value=bk["none"]),
       dict(item="7", measure="alerts in the two groups", value=int(sel.sum())), dict(item="7", measure="top-three places in the two groups", value=n_places)]
lab_ = {"note_only": "(i) note-only types", "real_typical_none": "(ii) real types typical of no issue", "real_typical_other": "(iii) real types typical of another issue (not the alert's)", "real_typical_own": "real types typical of the alert's own issue"}
for k, v in cnt.items(): res.append(dict(item="7", measure=lab_[k], value=v, of=n_places, share=v / n_places))
res.append(dict(item="7", measure="(ii)+(iii): real types not typical of the alert's issue", value=cnt["real_typical_none"] + cnt["real_typical_other"], of=n_places, share=(cnt["real_typical_none"] + cnt["real_typical_other"]) / n_places))
res.append(dict(item="7", measure="alerts with at least one note-only type in the top three", value=int(has_note), of=int(sel.sum()), share=has_note / int(sel.sum())))
# context: all 2,890 alerts
hn_all = int(sum(any(cls[c] in kgx.NOTE_ONLY for c in o[:3]) for o in ordr)); res.append(dict(item="7", measure="context: all 2,890 alerts with a note-only type in the top three", value=hn_all, of=len(L), share=hn_all / len(L)))
for g, mk in (("4-10", places >= 4), ("none", places == 0)):
    c2 = {k: 0 for k in cnt}; hn2 = 0
    for o, i in zip(ordr[mk], L["issue"].to_numpy()[mk]):
        h_ = False
        for c in o[:3]:
            code = cls[c]; k = "note_only" if code in kgx.NOTE_ONLY else "real_typical_own" if code in typ[int(i)] else "real_typical_other" if code in typ_any else "real_typical_none"; c2[k] += 1; h_ |= k == "note_only"
        hn2 += h_
    res.append(dict(item="7", measure=f"group {g}: alerts {int(mk.sum())}; places {3*int(mk.sum())}; note-only / typical-other / typical-none / own", value=f"{c2['note_only']} / {c2['real_typical_other']} / {c2['real_typical_none']} / {c2['real_typical_own']}; alerts with note-only {hn2}"))
pd.DataFrame(res).to_csv(OUT / "item7_dashboard_fix_top3.csv", index=False)
print(pd.DataFrame(res).to_string())
