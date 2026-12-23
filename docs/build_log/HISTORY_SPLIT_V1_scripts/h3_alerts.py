"""21-H step 3: the weekly 1% list of the direct model (A4), rebuilt with the stored simulate(), and the history group of each alert. Read-only; no model is scored."""
import sys, os, json
sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from pathlib import Path
from ew.direct_daily import alerts as DA
from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as DS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC
from ew.kg import settings as KS
from ew.mixed import alerts as AL

OUT = Path(sys.argv[1])
K = 8
P = FS.load_population()
L = SC.long_tickets(P, SC.open_forever(P))
u = EL.universe()
_, scor = EL.scorable()
n_sat = np.array([int(scor[:, 70 + 5 + 7 * k].sum()) for k in range(5)])
src = AL.SatSource.from_recommended("weekly direct A4", DS.sub("recommended") / "validation_scores.parquet")
res = {}
for pct in (1.0, 5.0):
    a = AL.simulate(src, None, None, L, n_sat, pct, log=lambda *x: None)
    print(f"{pct}% list: alerts {len(a):,}  (saved totals 14,460 / 72,305)")
    res[pct] = a
a = res[1.0]
t = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["pc", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
h = t[t.any_target & t.resolved.notna()]
hpc = h["pc"].to_numpy()
hres = pd.to_datetime(h["resolved"]).to_numpy()
hfl = h[[f"t{i}" for i in range(K)]].to_numpy(bool)
by_pc = {}
for r, p in enumerate(hpc):
    by_pc.setdefault(p, []).append(r)
keys = u[a["pc"].to_numpy()].to_numpy()
day = (pd.to_datetime(DS.TRAIN_FIRST) + pd.to_timedelta(a["ad"].to_numpy(), unit="D")).to_numpy()
iss = a["issue"].to_numpy()
n_any = np.zeros(len(a), int)
n_same = np.zeros(len(a), int)
for k in range(len(a)):
    rows = by_pc.get(keys[k])
    if not rows:
        continue
    rows = np.asarray(rows)
    past = rows[hres[rows] < day[k]]
    n_any[k] = len(past)
    n_same[k] = int(hfl[past, iss[k]].sum())
grp = np.where(n_same > 0, "A", np.where(n_any > 0, "B", "C"))
wk = pd.DatetimeIndex(day).isocalendar().week.to_numpy()
df = pd.DataFrame({"grp": grp, "wk": wk})
tot = df.grp.value_counts()
print("alerts by group:", {g: int(tot.get(g, 0)) for g in "ABC"}, "total", len(df))
print("by week:\n", pd.crosstab(df.wk, df.grp))
# distinct PCs (group of the PC at its first alert)
first = pd.DataFrame({"pc": keys, "day": day, "grp": grp}).sort_values("day").drop_duplicates("pc")
print("distinct PCs", len(first), first.grp.value_counts().to_dict())
print("alerts with a past ticket", int((n_any > 0).sum()), f"{(n_any > 0).mean():.3%}")
json.dump({"alerts": len(df), "A": int(tot.get("A", 0)), "B": int(tot.get("B", 0)), "C": int(tot.get("C", 0)), "pcs": int(len(first)),
           "pcsA": int((first.grp == "A").sum()), "pcsB": int((first.grp == "B").sum()), "pcsC": int((first.grp == "C").sum()),
           "by_week": {int(w): {g: int(((df.wk == w) & (df.grp == g)).sum()) for g in "ABC"} for w in sorted(df.wk.unique())}}, open(OUT / "h3_alerts.json", "w"))
