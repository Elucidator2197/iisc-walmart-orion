"""24-T item 12(b): alternative readings of 'a ticket of the same issue on the same PC within the 14 days before the list' among the 1% predicted tickets. Saved scores and tickets only."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
K = 8
Pv = EV.Period("t_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lambda m: None)
T = Pv.T; tt = Pv.tt; FL = Pv.FL; pr = {s: Pv.predicted(s, "direct") for s in (1.0, 5.0)}
by_pc = {}
for r_, p in enumerate(tt["pc"].to_numpy()): by_pc.setdefault(p, []).append(r_)
opened = tt["opened"].to_numpy("datetime64[ns]"); F = Pv.F
def flag(kind):
    out = np.zeros(len(T), bool)
    for j, (p, s_, tk, f, o_) in enumerate(zip(T["pc"].to_numpy(), T["s"].to_numpy("datetime64[ns]"), T["tk"].to_numpy(), F, T["opened"].to_numpy("datetime64[ns]"))):
        for r_ in by_pc.get(p, []):
            if tt["tk"].iat[r_] == tk or not (FL[r_] & f).any(): continue
            if kind == "before_list_14d" and s_ - np.timedelta64(14, "D") <= opened[r_] < s_: out[j] = True; break
            if kind == "before_ticket_14d" and o_ - np.timedelta64(14, "D") <= opened[r_] < o_: out[j] = True; break
            if kind == "any_earlier_ticket_same_issue" and opened[r_] < o_: out[j] = True; break
            if kind == "resolved_before_list_14d" and (not pd.isna(tt["resolved"].iat[r_])) and s_ - np.timedelta64(14, "D") <= tt["resolved"].to_numpy("datetime64[ns]")[r_] < s_: out[j] = True; break
    return out
rows = []
for kind in ("before_list_14d", "before_ticket_14d", "resolved_before_list_14d", "any_earlier_ticket_same_issue"):
    f = flag(kind)
    for s in (1.0, 5.0):
        p = pr[s]; rows.append(dict(reading=kind, list_pct=s, predicted=int(p.sum()), of_them_repeat=int((p & f).sum()), share=float((p & f).sum() / p.sum()), scorable_repeat=int((f & Pv.sc).sum()), scorable=int(Pv.sc.sum())))
R = pd.DataFrame(rows); R.to_csv(ROOT / "reports/p_24t/item12b_repeat_definitions.csv", index=False); print(R.to_string())
