"""25-B diagnosis 2: for the one differing ticket of control (c): is its first issue / label / Saturday the same in the two saved tables, and which query would give the saved hit? Writes reports/p_25b/d2_diag.json."""
import json, os, sys
from pathlib import Path
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from ew.final_v1 import block2 as B2, kgx
from ew.kg_v2 import evaluate as E2
meta, boosters = B2.load_models()
W = kgx.world(now_families=True, log=lambda *a: None); B2.reset_now_families(W, False)
tt = pd.read_parquet(ROOT / "reports/e2e_24e/_work/test_tickets.parquet"); tt = tt[tt["wi"] < 3].reset_index(drop=True)
G = pd.read_parquet(ROOT / "results/final_v1/kg/v2_test_primary_tickets.parquet").set_index("tk")
g = G.loc[tt["tk"]]
out = {"first_equal_in_both_tables": int((g["first"].to_numpy() == tt["first"].to_numpy()).sum()), "tickets": len(tt), "s_equal": int((pd.to_datetime(g["s"]).to_numpy() == pd.to_datetime(tt["s"]).to_numpy()).sum())}
kgx.add_pcs(W, list(tt["pc"]), log=lambda *a: None)
Q = tt[["pc", "first", "s"]].rename(columns={"first": "issue", "s": "day"}); Q["day"] = pd.to_datetime(Q["day"]).astype("datetime64[ns]")
Qd = Q.drop_duplicates().reset_index(drop=True)
res = kgx.score(W, Qd, meta, boosters, lambda *a: None)
qi = pd.Series(np.arange(len(Qd)), index=pd.MultiIndex.from_frame(Qd)); r = qi.reindex(pd.MultiIndex.from_frame(Q)).to_numpy().astype(int)
true = g["true_fixtype"].to_numpy()
h = E2.hit_arrays(res["fixtype"]["LTRH"][r], true)
b = int(np.flatnonzero(h["h3"] != g["h3_fixtype_LTRH"].to_numpy(bool))[0])
out["ticket_week"] = int(tt["wi"].iat[b]) + 16; out["first_in_both"] = [int(tt["first"].iat[b]), int(g["first"].iat[b])]; out["true_fixtype_saved"] = int(true[b])
# the same PC and Saturday with each issue as the query
rows = []
for iss in range(8):
    q = pd.DataFrame({"pc": [tt["pc"].iat[b]], "issue": [iss], "day": [pd.Timestamp(tt["s"].iat[b])]})
    s = kgx.score(W, q, meta, boosters, lambda *a: None)["fixtype"]["LTRH"][0]
    o = np.argsort(-s, kind="stable"); rows.append({"query_issue": iss, "rank_of_saved_true_class": int(np.flatnonzero(o == true[b])[0]) + 1})
out["by_query_issue"] = rows
# same ticket's PC: was it a node of the world (past ticket) or added at query time; the other tickets of the same PC and Saturday
same = tt[(tt["pc"] == tt["pc"].iat[b]) & (tt["s"] == tt["s"].iat[b])]
out["tickets_of_the_same_pc_and_saturday"] = int(len(same)); out["their_first_issues"] = [int(x) for x in same["first"]]
out["pc_is_node_of_the_base_world"] = bool(tt["pc"].iat[b] in W.base.pc_ix)
(ROOT / "reports/p_25b/d2_diag.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
