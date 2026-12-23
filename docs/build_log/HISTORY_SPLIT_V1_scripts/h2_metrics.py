"""21-H step 2: right label in the top 3 by history group, from saved validation scores. Read-only; nothing is trained or scored."""
import sys, os, json
sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from pathlib import Path
from ew.kg_v2 import evaluate as E2
from ew.frame_v3b import settings as FS

OUT = Path(sys.argv[1])
R = Path("results/compare_v1")
SC = R / "kg" / "scores"
pairs = pd.read_parquet(OUT / "h1_pairs.parquet")
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]


def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((R / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))["setting_index"]


# B4 from kg_v2 (50 fix types, 205 teams), mapped to the compare_v1 queries as the built choice is
z = np.load("results/kg_v2/eval/scores.npz")
q2 = pd.read_parquet("results/kg_v2/eval/queries.parquet")
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
cols41 = [i for i, c in enumerate(c50) if c not in GENERIC]
assert len(cols41) == 41 and len(c50) == 50
key = pairs[["pc", "issue", "day"]].drop_duplicates().reset_index(drop=True)
m = key.merge(q2.reset_index().rename(columns={"index": "q2"}), on=["pc", "issue", "day"], how="left")
assert m["q2"].notna().all(), "kg_v2 queries do not cover the pairs"
qpos = pairs[["pc", "issue", "day"]].merge(m, on=["pc", "issue", "day"], how="left")["q2"].to_numpy().astype(int)

METH = ["B1", "B2", "B3", "B4", "PR", "LTRNOPR", "LTR"]
NAME = {"B1": "B1 issue popularity", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own last fix", "B4": "B4 text nearest neighbours",
        "PR": "PageRank (graph 2) alone", "LTRNOPR": "ranker without the graph's score", "LTR": "ranker with the graph"}
qk = pairs["qk"].to_numpy()
out = {"names": NAME, "meth": METH, "chosen": {}}
seed = int(FS.fv()["reference_seed"])
for kind, tcol in (("fixtype", "true_fixtype"), ("team", "true_team")):
    sel = ((pairs.issue == pairs.prim) & (pairs[tcol] > -2)).to_numpy()
    sub = pairs[sel].reset_index(drop=True)
    true = sub[tcol].to_numpy()
    H = {}
    for mth in METH:
        if mth == "B1":
            S = np.load(SC / f"B1_0_{kind}_V.npy"); rows = qk[sel]
        elif mth in ("B2", "B3", "PR", "LTR"):
            si = chosen(mth, kind); out["chosen"][f"{mth}_{kind}"] = si
            S = np.load(SC / f"{mth}_{si}_{kind}_V.npy"); rows = qk[sel]
        elif mth == "LTRNOPR":
            S = np.load(f"results/improve_v1/kg/LTRNOPR_{kind}_V.npy"); rows = qk[sel]
        else:
            S = z[f"{kind}__B4"]
            if kind == "fixtype":
                S = S[:, cols41]
            rows = qpos[sel]
        H[mth] = E2.hit_arrays(S[rows], true)["h3"]
    mult = E2.mult_for(sub["pc"].to_numpy())
    groups = {"A": (sub.grp == "A").to_numpy(), "B": (sub.grp == "B").to_numpy(), "C": (sub.grp == "C").to_numpy(), "ALL": np.ones(len(sub), bool)}
    res = {}
    for g, msk in groups.items():
        n = int(msk.sum())
        r = {"n": n, "pcs": int(sub.pc[msk].nunique()), "hits": {m_: int(H[m_][msk].sum()) for m_ in METH}}
        d = H["LTR"].astype(float) - H["LTRNOPR"].astype(float)
        v, lo, hi = E2.interval(mult, msk, d)
        r["diff"] = {"tickets": int(round(d[msk].sum())), "pts": 100 * v, "lo_pts": 100 * lo, "hi_pts": 100 * hi, "small": n < 30}
        # extra reading columns (same resamples): graph alone minus B2, ranker with graph minus B2
        res[g] = r
    out[kind] = res
    # check against the saved totals (COMPARE_V1: hit@3 given the true issue)
    print(kind, "ALL n", res["ALL"]["n"], {m_: round(100 * res["ALL"]["hits"][m_] / res["ALL"]["n"], 1) for m_ in METH})
json.dump(out, open(OUT / "h2_metrics.json", "w"), indent=1)
