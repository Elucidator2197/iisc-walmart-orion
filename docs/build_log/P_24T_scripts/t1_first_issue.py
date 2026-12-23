"""24-T item 1: counts by first issue and by any issue (training block, validation 1,346, test 747), multi-issue pairs, the baselines 'Slow+Driver+Disk' and 'Boot+Disk+Driver'. Saved ticket tables only."""
import os, sys, itertools
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK
OUT = ROOT / "reports/p_24t"; K = 8; SH = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
P = FS.load_population(); order = TK.train_order(P); pos = {i: n for n, i in enumerate(order)}
def first(F): return np.array([min(np.flatnonzero(r), key=lambda i: pos[i]) for r in F])
rows = []
for blk in ("train", "validation", "test"):
    t = TK.block_tickets(P, blk, order)
    rows.append(dict(set=f"{blk} block (all tickets of the 8 issues)", tickets=len(t), **{f"first_{SH[i]}": int((t['prim'] == i).sum()) for i in range(K)}, **{f"any_{SH[i]}": int(t[f't{i}'].sum()) for i in range(K)}))
X = pd.read_parquet(ROOT / "reports/e2e_24e/_work/val_tickets.parquet"); print(X.columns.tolist()[:40])
for nm, Z, m in (("validation scorable", X, X["scor"].to_numpy()),):
    F = Z[[f"t{i}" for i in range(K)]].to_numpy(bool)[m]; f1 = first(F)
    rows.append(dict(set=nm, tickets=int(m.sum()), **{f"first_{SH[i]}": int((f1 == i).sum()) for i in range(K)}, **{f"any_{SH[i]}": int(F[:, i].sum()) for i in range(K)}))
    for nm2, trip in (("Slow, Driver, Disk", [0, 5, 4]), ("Boot, Disk, Driver", [3, 4, 5])):
        anyc = F[:, trip].any(1); fc = np.isin(f1, trip)
        print(nm2, "carrying any:", int(anyc.sum()), "first issue in set:", int(fc.sum()), "of", len(F), "| outside Slow:", "carry", int((anyc & (f1 != 0)).sum()), "first-in-set", int((fc & (f1 != 0)).sum()), "of", int((f1 != 0).sum()))
        rows.append(dict(set=f"validation scorable: {nm2}", tickets=int(m.sum()), carrying_any=int(anyc.sum()), first_issue_in_set=int(fc.sum()), carry_but_first_elsewhere=int((anyc & ~fc).sum()), outside_slow_tickets=int((f1 != 0).sum()),
                         outside_slow_carrying=int((anyc & (f1 != 0)).sum()), outside_slow_first_in_set=int((fc & (f1 != 0)).sum())))
    multi = F.sum(1) > 1; print("multi-issue scorable:", int(multi.sum()), "of", len(F))
    pr = {}
    for r in F[multi]:
        k = tuple(SH[i] for i in np.flatnonzero(r)); pr[k] = pr.get(k, 0) + 1
    pd.DataFrame([dict(issues=" + ".join(k), tickets=v, of_scorable=len(F)) for k, v in sorted(pr.items(), key=lambda kv: -kv[1])]).to_csv(OUT / "item1c_multi_issue_pairs_validation.csv", index=False)
    print(sorted(pr.items(), key=lambda kv: -kv[1]))
pd.DataFrame(rows).to_csv(OUT / "item1_first_issue_counts.csv", index=False); print(pd.DataFrame(rows).T.to_string())
