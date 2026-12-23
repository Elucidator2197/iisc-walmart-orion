"""Block 2 addition: right label in the top 3 given the issue, by history group of the ticket (A: a past ticket of the PC about the same issue; B: past tickets of the PC, none about this issue; C: no past ticket;
past = a ticket of the 8 issues resolved before the Saturday). Reads the per-ticket hits saved by block2 and the ticket population; nothing is scored.
Run:  PYTHONPATH=src .venv/bin/python docs/build_log/FINAL_V1_scripts/b2_groups.py"""
import numpy as np
import pandas as pd

from ew.final_v1 import evaluate as EV
from ew.final_v1 import settings as S
from ew.frame_v3b import settings as FS

K = 8
P = FS.load_population()
P = P[P["any_target"]].copy()
P["resolved"] = pd.to_datetime(P["resolved"])
FL = P[[f"t{i}" for i in range(K)]].to_numpy(bool)
by_pc = {}
for r, p in enumerate(P["pc"].to_numpy()):
    by_pc.setdefault(p, []).append(r)
res = P["resolved"].to_numpy("datetime64[ns]")
pc_of = P.set_index("tk")["pc"]
row_of = pd.Series(np.arange(len(P)), index=P["tk"].to_numpy())
rows = []
for name in ("validation", "test"):
    T = pd.read_parquet(S.sub("kg") / f"{name}_tickets.parquet")
    grp = np.empty(len(T), dtype="U1")
    for k, (tk, s, i) in enumerate(zip(T["tk"], T["s"].to_numpy("datetime64[ns]"), T["first"])):
        rr = np.asarray(by_pc.get(pc_of[tk], []), dtype=int)
        past = rr[(res[rr] < s)] if len(rr) else rr
        grp[k] = "A" if (len(past) and FL[past, i].any()) else ("B" if len(past) else "C")
    pcs = pc_of.reindex(T["tk"]).to_numpy()
    for kind in ("fixtype", "team"):
        known = (T[f"true_{kind}"] > -2).to_numpy()
        for g, gname in (("A", "A. past ticket, same issue"), ("B", "B. past tickets, none about this issue"), ("C", "C. no past ticket"), ("all", "all")):
            m = known & ((grp == g) if g != "all" else True)
            rec = {"period": name, "target": kind, "group": gname, "tickets": int(m.sum()), "share_of_known": float(m.sum() / max(known.sum(), 1))}
            for meth in ("B1", "B2", "B3", "PRH", "LTRH"):
                rec[f"{meth}_top3"] = float(T[f"h3_{kind}_{meth}"].to_numpy()[m].mean()) if m.any() else np.nan
            rows.append(rec)
out = pd.DataFrame(rows)
for name in ("validation", "test"):
    d = S.report_dir() / name
    out[out["period"] == name].to_csv(d / "kg_by_history_group.csv", index=False)
pd.set_option("display.width", 250)
print(out.round(3).to_string(index=False))
