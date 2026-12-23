"""21-Q item 5: right fix type in the top 3 recomputed without tickets whose fix type is a Spanish-note type or a non-fix type. Saved validation scores only; nothing is trained or scored.
Ranker with the final graph = LTRH (GraphH ranker, results/kgh_v1/scores/LTRH_fixtype_V.npy); B2 and B3 = the settings chosen on the training weeks (as HISTORY_SPLIT_V1); triage = stack_lgbm of IMPROVE_V2 (I1).
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q5_fix_labels.py"""
import json
import os
import sys

sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np
import pandas as pd
from pathlib import Path

from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2

OUT = Path("reports/examiner_21q")
OUT.mkdir(parents=True, exist_ok=True)
K = 8
R = Path("results/compare_v1")
SC = R / "kg" / "scores"
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
c41 = [c for c in c50 if c not in GENERIC]
assert len(c41) == 41
WORDS = dict(zip(lab["name"], lab["words"]))
SPANISH = ["FT02", "FT33", "FT39"]                                        # notes in Spanish ("para local", "para hoy favor monitor drive", "favor hoy para")
NONFIX = {"duplicates": ["FT12"], "passwords": ["FT14", "FT24"], "licences": ["FT03", "FT22", "FT28"], "printers": ["FT29"]}     # by the words of labels.csv; FT42 (parent closed), FT17 (caller closed) are already dropped as generic
NONFIX_ALL = [c for v in NONFIX.values() for c in v]

# ---- the validation pairs (as HISTORY_SPLIT_V1 h1_prep)
ref = np.load(R / "kg" / "reference.npz", allow_pickle=True)
P = FS.load_population()
order = TK.train_order(P)
bva = TK.block_tickets(P, "validation", order)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool)
ti, ii = np.nonzero(fl)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"])
okpc = set(t0_.pc[t0_.any_target])
keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]])
ti, ii = ti[keep], ii[keep]
assert len(ti) == len(ref["pair_ticket"]) and (ti == ref["pair_ticket"]).all() and (ii == ref["pair_issue"]).all()
pairs = pd.DataFrame({"ticket": ti, "issue": ii, "tk": bva["tk"].to_numpy()[ti], "pc": bva["pc"].to_numpy()[ti], "prim": bva["prim"].to_numpy()[ti], "qk": ref["pair_qk"], "true_fixtype": ref["pair_true_fixtype"]})
sel = ((pairs.issue == pairs.prim) & (pairs.true_fixtype > -2)).to_numpy()
sub = pairs[sel].reset_index(drop=True)
true = sub["true_fixtype"].to_numpy()
code = np.array([c41[t] if t >= 0 else ("(generic type, dropped)" if t == -1 else "?") for t in true])
# the same code from the ticket assignments (50 types) as a check
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet").set_index("tk")["fixtype"]
c_assign = np.array([c50[int(a.loc[t])] if t in a.index else "?" for t in sub["tk"]])
chk = ((code == c_assign) | (true == -1)).all() and (np.array([c in GENERIC for c in c_assign])[true == -1]).all()
print("tickets", len(sub), "generic (never a hit)", int((true == -1).sum()), "code check", chk)

# ---- scores
def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((R / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))["setting_index"]

qk = sub["qk"].to_numpy()
S_ = {"B1 issue popularity": np.load(SC / "B1_0_fixtype_V.npy")[qk]}
for m, nm in (("B2", "B2 issue + hardware model"), ("B3", "B3 the PC's own last fix")):
    S_[nm] = np.load(SC / f"{m}_{chosen(m, 'fixtype')}_fixtype_V.npy")[qk]
S_["ranker, final graph (GraphH)"] = np.load("results/kgh_v1/scores/LTRH_fixtype_V.npy")[qk]
S_["ranker, old graph (GraphC)"] = np.load(SC / f"LTR_{chosen('LTR', 'fixtype')}_fixtype_V.npy")[qk]
# triage (I1, stack_lgbm): scores of the validation tickets with a fix label; the 8-issue tickets are those of the step-21 set
tk_i1 = pd.read_parquet("results/improve_v2/i1/tickets.parquet", columns=["tk", "pc", "opened", "any_target", "fix_idx", "open_wk"])
z = np.load("results/improve_v2/i1/stack_fix.npz")["val"]
val_rows = np.flatnonzero(((tk_i1["open_wk"] >= 32) & (tk_i1["open_wk"] <= 36) & (tk_i1["fix_idx"] >= 0)).to_numpy())
print("triage validation rows", len(val_rows), "scores", z.shape)
assert len(val_rows) == len(z)
tv = tk_i1.iloc[val_rows].reset_index(drop=True)
tv["pos"] = np.arange(len(tv))
tv8_all = tv[tv["any_target"]]
tv8 = tv8_all[tv8_all["tk"].isin(set(sub["tk"]))] if "tk" in tv8_all.columns else tv8_all
print("triage tickets of the 8 issues with a fix label:", len(tv8_all), "; of them the 970 of the step-21 set (first issue, PC scorable):", len(tv8), "(IMPROVE_V2: 970)")
cls_i1 = c41                                                                 # triage classes: the 41 kept fix types in the same order (checked below)
tri_code = np.array([cls_i1[int(f)] for f in tv8["fix_idx"]])
tri_S = z[tv8["pos"].to_numpy()]
tri_pc = tv8["pc"].to_numpy()
tri_true = tv8["fix_idx"].to_numpy(int)
# check: the classes of triage match the codes of the same tickets in the assignments
ca = np.array([c50[int(a.loc[t])] if t in a.index else "?" for t in tk_i1.iloc[val_rows]["tk"].to_numpy()[tv8["pos"].to_numpy()]])
print("triage class order check (codes equal the assignments):", bool((ca == tri_code).mean() > 0.999), float((ca == tri_code).mean()))


def hit3(Sc, tr, drop_cols=()):
    S2 = Sc.copy()
    if len(drop_cols):
        S2[:, list(drop_cols)] = -np.inf
    ok = tr >= 0
    h = np.zeros(len(tr), bool)
    top = np.argsort(-S2[ok], axis=1, kind="stable")[:, :3]
    h[ok] = (top == tr[ok][:, None]).any(1)
    return h


def run(kind_name, names_scores, tr, codes, pcs):
    mult = E2.mult_for(pcs)
    cols_of = lambda cs: [c41.index(c) for c in cs]
    defs = {"all tickets with a known fix type": (np.zeros(len(tr), bool), []),
            "without Spanish-note types (FT02, FT33, FT39)": (np.isin(codes, SPANISH), SPANISH),
            "without non-fix types (duplicates, passwords, licences, printers)": (np.isin(codes, NONFIX_ALL), NONFIX_ALL),
            "without both": (np.isin(codes, SPANISH + NONFIX_ALL), SPANISH + NONFIX_ALL),
            "without both, and without the generic dropped types (true label -1)": (np.isin(codes, SPANISH + NONFIX_ALL) | (tr == -1), SPANISH + NONFIX_ALL)}
    rows = []
    base_h = {}
    for dname, (drop, cs) in defs.items():
        keepm = ~drop
        n = int(keepm.sum())
        for mname, Sc in names_scores.items():
            h_all = hit3(Sc, tr)                                           # tickets removed, the choices stay as they were
            h_cols = hit3(Sc, tr, cols_of(cs)) if cs else h_all             # tickets removed and the removed types also taken out of the choices
            for variant, h in (("tickets removed", h_all), ("tickets and types removed from the choices", h_cols)):
                v = float(h[keepm].mean())
                b = (mult * (h * keepm)).sum(1) / np.maximum((mult * keepm).sum(1), 1)
                rows.append({"target": kind_name, "set": dname, "variant": variant, "method": mname, "tickets": n, "hits": int(h[keepm].sum()), "hit3_pct": 100 * v, "lo": 100 * float(np.percentile(b, 2.5)), "hi": 100 * float(np.percentile(b, 97.5))})
                if dname.startswith("all"):
                    base_h[(mname, variant)] = h
    df = pd.DataFrame(rows)
    # differences, for both variants: (set minus all tickets) for the same method on the same PC resamples; ranker minus B2 / B3 inside each set, paired on the same tickets
    diffs = []
    for variant in ("tickets removed", "tickets and types removed from the choices"):
        for dname, (drop, cs) in defs.items():
            keepm = ~drop
            dc = [c41.index(c) for c in cs] if variant != "tickets removed" else []
            hh = {m: hit3(Sc, tr, dc) for m, Sc in names_scores.items()}
            for mname in names_scores:
                h0 = base_h[(mname, "tickets removed")]
                b1 = (mult * (hh[mname] * keepm)).sum(1) / np.maximum((mult * keepm).sum(1), 1)
                b0 = (mult * h0).sum(1) / (mult).sum(1)
                d = b1 - b0
                diffs.append({"target": kind_name, "set": dname, "variant": variant, "method": mname, "kind": "kept set minus all tickets, same method (subset against whole set, same PC resamples)",
                              "diff_points": 100 * (float(hh[mname][keepm].mean()) - float(h0.mean())), "lo": 100 * float(np.percentile(d, 2.5)), "hi": 100 * float(np.percentile(d, 97.5))})
            if "ranker, final graph (GraphH)" in names_scores:
                hr = hh["ranker, final graph (GraphH)"]
                for other in ("B2 issue + hardware model", "B3 the PC's own last fix"):
                    ho = hh[other]
                    d = ((mult * ((hr.astype(float) - ho) * keepm)).sum(1) / np.maximum((mult * keepm).sum(1), 1))
                    diffs.append({"target": kind_name, "set": dname, "variant": variant, "method": "ranker minus " + other, "kind": "paired, same tickets", "diff_points": 100 * float(((hr.astype(float) - ho)[keepm]).mean()),
                                  "lo": 100 * float(np.percentile(d, 2.5)), "hi": 100 * float(np.percentile(d, 97.5))})
    return df, pd.DataFrame(diffs)


d1, p1 = run("fix type, ranker and baselines", S_, true, code, sub["pc"].to_numpy())
tri = {"triage stack_lgbm (opening text)": tri_S}
d2, p2 = run("fix type, triage", tri, tri_true, tri_code, tri_pc)
# triage on all 1,239 validation tickets of the 8 issues with a fix type (also those whose PC was not scorable)
tri_code_w = np.array([cls_i1[int(f)] for f in tv8_all["fix_idx"]])
d3, p3 = run("fix type, triage, all 8-issue tickets with a fix type (wider set)", {"triage stack_lgbm (opening text)": z[tv8_all["pos"].to_numpy()]}, tv8_all["fix_idx"].to_numpy(int), tri_code_w, tv8_all["pc"].to_numpy())
pd.concat([d1, d2, d3]).to_csv(OUT / "q5_fix_hit3_without_non_fix_types.csv", index=False)
pd.concat([p1, p2, p3]).to_csv(OUT / "q5_fix_hit3_differences.csv", index=False)
# counts of the excluded types among the validation tickets
cnt = pd.DataFrame({"code": code}).value_counts().rename("tickets").reset_index()
cnt["words"] = cnt["code"].map(WORDS)
cnt["group"] = cnt["code"].map(lambda c: "Spanish note" if c in SPANISH else next((k for k, v in NONFIX.items() if c in v), ""))
cnt.to_csv(OUT / "q5_validation_tickets_by_fix_type.csv", index=False)
codes_used = pd.DataFrame([{"code": c, "group": "Spanish note", "words": WORDS[c]} for c in SPANISH] + [{"code": c, "group": g, "words": WORDS[c]} for g, v in NONFIX.items() for c in v])
codes_used.to_csv(OUT / "q5_codes_used.csv", index=False)
pd.set_option("display.width", 250)
print(codes_used.to_string())
print(pd.concat([d1, d2, d3])[lambda d: d.variant == "tickets removed"].to_string())
print(pd.concat([d1, d2, d3])[lambda d: d.variant != "tickets removed"][lambda d: d.method.isin(["ranker, final graph (GraphH)", "triage stack_lgbm (opening text)"])].to_string())
print(pd.concat([p1, p2, p3]).to_string())
print(cnt[cnt.group != ""].to_string()); print("generic never-hit tickets:", int((true == -1).sum()), "of", len(true))
