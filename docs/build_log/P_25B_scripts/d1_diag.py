"""25-B diagnosis (run without the read-cap lift: it reproduces the first failure) of the one given-the-issue fix-type difference of control (c): which ticket, its scores, and whether the batch composition of the queries changes it. Reads saved files only; scores with the saved ranker; writes reports/p_25b/d1_diag.json."""
import json, os, sys
from pathlib import Path
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from ew.final_v1 import block2 as B2, kgx
from ew.kg_v2 import evaluate as E2
OUT = ROOT / "reports" / "p_25b"
meta, boosters = B2.load_models()
W = kgx.world(now_families=True, log=print)
B2.reset_now_families(W, False)
tt = pd.read_parquet(ROOT / "reports/e2e_24e/_work/test_tickets.parquet"); tt = tt[tt["wi"] < 3].reset_index(drop=True)
G = pd.read_parquet(ROOT / "results/final_v1/kg/v2_test_primary_tickets.parquet").set_index("tk")
Qall = tt[["pc", "first", "s"]].rename(columns={"first": "issue", "s": "day"}); Qall["day"] = pd.to_datetime(Qall["day"]).astype("datetime64[ns]")
Qg = Qall.drop_duplicates().reset_index(drop=True)
kgx.add_pcs(W, list(tt["pc"]), log=print)
res = kgx.score(W, Qg, meta, boosters, print)
qi = pd.Series(np.arange(len(Qg)), index=pd.MultiIndex.from_frame(Qg))
r = qi.reindex(pd.MultiIndex.from_frame(Qall)).to_numpy().astype(int)
true = G.loc[tt["tk"], "true_fixtype"].to_numpy()
h = E2.hit_arrays(res["fixtype"]["LTRH"][r], true)
bad = np.flatnonzero(h["h3"] != G.loc[tt["tk"], "h3_fixtype_LTRH"].to_numpy(bool))
out = {"differing_tickets": len(bad)}
for b in bad:
    sc = res["fixtype"]["LTRH"][r[b]]; o = np.argsort(-sc, kind="stable")
    t = int(true[b]); rank_true = int(np.flatnonzero(o == t)[0]) + 1 if t >= 0 else None
    out.update(week=int(tt["wi"].iat[b]) + 16, first_issue=int(tt["first"].iat[b]), true_class_index=t, new_rank_of_true=rank_true, saved_h3=bool(G.loc[tt["tk"].iat[b], "h3_fixtype_LTRH"]),
               score_true=float(sc[t]), score_3rd=float(sc[o[2]]), score_4th=float(sc[o[3]]), gap_true_minus_3rd=float(sc[t] - sc[o[2]]), top5_scores=[float(sc[i]) for i in o[:5]],
               n_classes_tied_with_true=int((sc == sc[t]).sum()))
    # same query scored alone and in a small batch
    q1 = Qall.iloc[[b]].reset_index(drop=True)
    for tag, Q in (("alone", q1), ("with_first_50_queries", pd.concat([q1, Qg.iloc[:50]]).drop_duplicates().reset_index(drop=True))):
        s2 = kgx.score(W, Q, meta, boosters, print)["fixtype"]["LTRH"][0]
        o2 = np.argsort(-s2, kind="stable")
        out[f"rank_of_true_{tag}"] = int(np.flatnonzero(o2 == t)[0]) + 1
        out[f"max_abs_score_difference_{tag}"] = float(np.abs(s2 - sc).max())
(OUT / "d1_diag.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
