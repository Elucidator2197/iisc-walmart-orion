"""24-K item 7: fix and team given the issue on the 1,346 (validation, stored family scores) and 747 (test) scorable tickets, subsets of k1; methods B1, B2, B3, walk alone (PRH), ranker without the graph (k2, refit), ranker with the graph (LTRH, saved).
Paired differences (95%, 1,000 PC resamples, Poisson(1), seed 7): ranker with minus without graph, ranker with graph minus B3, walk minus B3, ranker without graph minus B3. Run: PYTHONPATH=src .venv/bin/python docs/build_log/K_24K_scripts/k5_given_issue_tables.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as ST
OUT = ROOT / "reports/k_24k"; WK = OUT / "_work"
P = ST.load_population(); pcmap = P.drop_duplicates("tk").set_index("tk")["pc"]
FL = pd.read_parquet(WK / "frame_labels.parquet") if (WK / "frame_labels.parquet").exists() else None
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]; NOTE = np.array([c in kgx.NOTE_ONLY for c in keep])
METH = ["B1", "B2", "B3", "PRH", "NOGRAPH", "LTRH"]; LAB = {"B1": "B1 most common for the issue", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own history", "PRH": "graph walk alone", "NOGRAPH": "ranker without the graph", "LTRH": "ranker with the graph (kept)"}
rows, pair = [], []
for fr, fname, ng in (("validation", "v2_validation", "validation"), ("test", "v2_test_primary", "test")):
    t = pd.read_parquet(ROOT / f"results/final_v1/kg/{fname}_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True)
    g_ = pd.read_parquet(WK / f"nograph_{ng}.parquet"); assert (g_["tk"].to_numpy() == t["tk"].to_numpy()).all()
    for c in g_.columns:
        if c != "tk":
            t[c] = g_[c].to_numpy()
    pcs = pcmap.reindex(t["tk"]).to_numpy(); codes, uniq = pd.factorize(pcs); Wt = np.random.RandomState(7).poisson(1.0, size=(1000, len(uniq))).astype(float)
    ft, tt = t["true_fixtype"].to_numpy(), t["true_team"].to_numpy()
    kf = ft >= 0; rf = kf & ~NOTE[np.maximum(ft, 0)]; kt = tt >= -1
    for kind, k, sname, g in (("fix", "fixtype", "all known types", kf), ("fix", "fixtype", "real fixes only", rf), ("team", "team", "known team", kt)):
        for m in METH:
            for meas, key in (("top3", "h3"), ("first", "h1")):
                x = t[f"{key}_{k}_{m}"].to_numpy(bool)
                rows.append(dict(frame=fr, target=kind, subset=sname, base=int(g.sum()), method=LAB[m], measure=meas, right=int(x[g].sum()), share=float(x[g].mean())))
        for a, b in (("LTRH", "NOGRAPH"), ("LTRH", "B3"), ("PRH", "B3"), ("NOGRAPH", "B3")):
            for meas, key in (("top3", "h3"), ("first", "h1")):
                d = (t[f"{key}_{k}_{a}"].to_numpy(float) - t[f"{key}_{k}_{b}"].to_numpy(float))
                per = np.bincount(codes, weights=np.where(g, d, 0.0), minlength=len(uniq)); s = Wt @ per
                pair.append(dict(frame=fr, target=kind, subset=sname, base=int(g.sum()), a=LAB[a], b=LAB[b], measure=meas, diff_tickets=float(d[g].sum()), lo=float(np.percentile(s, 2.5)), hi=float(np.percentile(s, 97.5))))
R = pd.DataFrame(rows); R.to_csv(OUT / "item7_given_issue_all_methods.csv", index=False); Pp = pd.DataFrame(pair); Pp.to_csv(OUT / "item7_given_issue_paired_all.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40)
print(R[R.measure == "top3"].pivot_table(index=["frame", "target", "subset", "base"], columns="method", values="right").round(0).to_string())
print(Pp[(Pp.measure == "top3") & (Pp.a.str.startswith("ranker with")) & (Pp.b.str.startswith("ranker without"))].round(1).to_string())
