"""21-Q3 item 8(d): the training tickets of the ranker (3,606 fix type / 4,617 team) against the 3,550 scorable training tickets of ISSUE_B_TICKET_HOURS, with the same scorable rule
(src/ew/issue_b/ticket_hours.py readiness: registry PC and 7 or more days of readings in the 43-day window ending 3 days before the Saturday). Training windows W22-W31 only.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q8d_scorable.py"""
import sys
sys.path.insert(0, "src")
from pathlib import Path
import numpy as np
import pandas as pd
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import settings as KS
from ew.issue_b import ticket_hours as TH

K = 8
OUT = Path("reports/examiner_21q3")
END_VAL = pd.Timestamp("2026-09-07")
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
P = FS.load_population()
order = TK.train_order(P)
b = TK.block_tickets(P, "train", order)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"])
okpc = set(t0_.pc[t0_.any_target])
b = b[b["pc"].isin(okpc)].reset_index(drop=True)
b["block"] = "train W22-W31"
b["ready"] = TH.readiness(b)
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet").set_index("tk")["fixtype"]
res = pd.to_datetime(b["resolved"])
ft = np.array([c50[int(a.loc[t])] if t in a.index else None for t in b["tk"]], dtype=object)
res_ok = (res < END_VAL).to_numpy()
fix_known = np.array([x is not None and x not in GENERIC for x in ft]) & res_ok
generic = np.array([x is not None and x in GENERIC for x in ft]) & res_ok
scor = (b["ready"] == "scorable").to_numpy()
rows = [("training tickets of the 8 issues, windows W22-W31", len(b)),
        ("scorable (registry PC, 7 or more days of readings): the 3,550", int(scor.sum())),
        ("not a registry PC (other device types, retired, no profile)", int((~b["ready"].isin(["scorable", "under 7 days of readings", "not computed"])).sum())),
        ("registry PC with under 7 days of readings", int((b["ready"] == "under 7 days of readings").sum())),
        ("ranker, fix target: tickets with a known fix type of the 41 kept types (the 3,606)", int(fix_known.sum())),
        ("   of them scorable", int((fix_known & scor).sum())),
        ("   of them not scorable (the ranker needs no readings: any PC with a ticket record)", int((fix_known & ~scor).sum())),
        ("scorable tickets without a fix label", int((scor & ~fix_known).sum())),
        ("   resolved before 7 Sep, fix type is one of the 9 dropped generic types", int((scor & ~fix_known & generic).sum())),
        ("   resolved before 7 Sep, no close note of 3 or more characters", int((scor & ~fix_known & ~generic & res_ok).sum())),
        ("   not resolved before 7 Sep", int((scor & ~res_ok).sum())),
        ("ranker, team target: tickets resolved before 7 Sep (the 4,617)", int(res_ok.sum())),
        ("   of them scorable", int((res_ok & scor).sum())),
        ("   of them not scorable", int((res_ok & ~scor).sum()))]
df = pd.DataFrame(rows, columns=["set", "tickets"])
df.to_csv(OUT / "q8d_training_tickets_scorable.csv", index=False)
print(df.to_string())
