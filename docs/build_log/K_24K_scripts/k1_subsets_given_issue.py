"""24-K item 1 (frame + subsets) and the saved methods of 'fix and team given the issue' on the SCORABLE tickets: validation weeks 11-15 (1,346) and test weeks 16-18 (747).
Source: per-ticket hit flags saved by FINAL_V1 block 2 (results/final_v1/kg/v2_validation_tickets.parquet = stored family scores as 21-L, v2_validation_nofam = like the test, v2_test_primary), restricted to scor == True.
Methods saved: B1, B2, B3, PRH (walk alone), LTRH (ranker with the graph). Not saved here: text neighbours alone, ranker without the graph (see k2). Intervals: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/K_24K_scripts/k1_subsets_given_issue.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.kg_v2 import targets as TG2
from ew.compare_v1.kgw import GENERIC
from ew.final_v1 import kgx
from ew.frame_v3b import settings as ST, tickets as TK
OUT = ROOT / "reports/k_24k"; OUT.mkdir(exist_ok=True)
names = TG2.fixtype_names().sort_values("fixtype"); keep = [c for c in names["name"] if c not in GENERIC]
NOTE = np.array([c in kgx.NOTE_ONLY for c in keep])
P = ST.load_population()
METH = ["B1", "B2", "B3", "PRH", "LTRH"]
def boot_w(pcs, n=1000, seed=7):
    codes, uniq = pd.factorize(pcs); W = np.random.RandomState(seed).poisson(1.0, size=(n, len(uniq))).astype(float); return codes, W
def ci(codes, W, d, g):
    per = np.bincount(codes, weights=np.where(g, d, 0.0), minlength=W.shape[1]); s = W @ per
    return float(d[g].sum()), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))
frames = {"validation (stored family scores)": ("v2_validation", 1346), "validation (no family links, like the test)": ("v2_validation_nofam", 1346), "test": ("v2_test_primary", 747)}
sizes, rows, pair = [], [], []
for fname, (f, nsc) in frames.items():
    t = pd.read_parquet(ROOT / f"results/final_v1/kg/{f}_tickets.parquet"); t = t[t["scor"]].reset_index(drop=True)
    assert len(t) == nsc, (f, len(t))
    pcmap = P.drop_duplicates("tk").set_index("tk")["pc"]; pcs = pcmap.reindex(t["tk"]).to_numpy()
    codes, W = boot_w(pcs)
    ft = t["true_fixtype"].to_numpy(); tt = t["true_team"].to_numpy()
    known_fix = ft >= 0; real_fix = known_fix & ~NOTE[np.maximum(ft, 0)]; known_team = tt >= -1
    sizes.append(dict(frame=fname, scorable_tickets=nsc, hours=float(t["hours"].sum()), known_fix_type_41=int(known_fix.sum()), real_fix_not_note_only=int(real_fix.sum()), known_resolving_team=int(known_team.sum()), known_team_in_205=int((tt >= 0).sum())))
    subs = {("fix", "all known types"): known_fix, ("fix", "real fixes only"): real_fix, ("team", "known team"): known_team}
    for (kind, sname), g in subs.items():
        k = "fixtype" if kind == "fix" else "team"
        for m in METH:
            for meas in ("h3", "h1"):
                x = t[f"{meas}_{k}_{m}"].to_numpy(bool)
                rows.append(dict(frame=fname, target=kind, subset=sname, base=int(g.sum()), method=m, measure="top3" if meas == "h3" else "first", right=int(x[g].sum()), share=float(x[g].mean())))
        for a, b in (("LTRH", "B3"), ("PRH", "B3"), ("LTRH", "B2"), ("LTRH", "B1"), ("LTRH", "PRH")):
            for meas in ("h3", "h1"):
                d = t[f"{meas}_{k}_{a}"].to_numpy(float) - t[f"{meas}_{k}_{b}"].to_numpy(float)
                v, lo, hi = ci(codes, W, d, g)
                pair.append(dict(frame=fname, target=kind, subset=sname, base=int(g.sum()), a=a, b=b, measure="top3" if meas == "h3" else "first", diff_tickets=v, lo=lo, hi=hi))
S = pd.DataFrame(sizes); S.to_csv(OUT / "item0_subset_sizes.csv", index=False); R = pd.DataFrame(rows); R.to_csv(OUT / "item7_given_issue_saved_methods.csv", index=False); Pp = pd.DataFrame(pair); Pp.to_csv(OUT / "item7_given_issue_paired_saved.csv", index=False)
pd.set_option("display.width", 250); print(S.round(1).to_string()); print(R[(R.measure == "top3")].pivot_table(index=["frame", "target", "subset", "base"], columns="method", values="right").to_string())
