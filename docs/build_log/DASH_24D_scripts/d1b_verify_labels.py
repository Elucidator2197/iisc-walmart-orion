"""24-D item 1 check: the saved per-ticket labels (index into the 41 fix types / 205 teams) agree with the saved ranker scores of the week-15 alerts.
For every week-15 validation ticket whose (PC, first issue) is on the 1% list, the ranker's raw top-1 / top-3 computed from the saved scores must equal the saved hit flags."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import d_common as C
from ew.dashboard import build_cache as BC
V4 = C.V4
A = pd.read_parquet(V4.RES / "alerts_w15_all_ltrh.parquet"); S = np.load(V4.RES / "alerts_w15_all_fix_scores.npy"); St = np.load(V4.RES / "alerts_w15_all_team_scores.npy")
cj = json.loads((V4.RES / "alerts_w15_all_classes.json").read_text())
vt = pd.read_parquet(C.ROOT / "results" / "final_v1" / "kg" / "validation_tickets.parquet"); vt = vt[vt["s"] == pd.Timestamp("2026-09-05")]
P, _ = BC.load_population(); P = P[P["tk"].isin(set(vt["tk"]))][["tk", "pc"]]
m = vt.merge(P, on="tk")
kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
n = 0; agree = {"fix1": 0, "fix3": 0, "team1": 0, "team3": 0}; used = {"fix": 0, "team": 0}
for r in m.itertuples():
    key = (r.pc, int(r.first))
    if key not in kidx.index:
        continue
    ai = int(kidx.loc[key]); n += 1
    if r.true_fixtype >= 0:
        o = np.argsort(-S[ai], kind="stable")[:3]; used["fix"] += 1
        agree["fix1"] += int((o[0] == r.true_fixtype) == bool(r.h1_fixtype_LTRH)); agree["fix3"] += int((r.true_fixtype in o) == bool(r.h3_fixtype_LTRH))
    if r.true_team >= 0:
        o = np.argsort(-St[ai], kind="stable")[:3]; used["team"] += 1
        agree["team1"] += int((o[0] == r.true_team) == bool(r.h1_team_LTRH)); agree["team3"] += int((r.true_team in o) == bool(r.h3_team_LTRH))
print("week-15 tickets in the saved table:", len(vt), "; with the (PC, first issue) on the 1% list:", n, "; with a known fix label:", used["fix"], "; with a known team label:", used["team"])
print("agreement of recomputed hit with the saved flag:", agree)
