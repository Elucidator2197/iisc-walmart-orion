"""24-T item 3: the 1,578 set (KG pairs with issue == first issue, PC present in the KG ticket table with any ticket of the 8 issues) against group C of Table C.6 (no ticket of the 8 issues resolved before the alert Saturday).
For each of the 1,578 tickets (window Saturday S .. S+6): what the PC has in the KG ticket table besides the ticket itself. Saved tables only; nothing fitted.
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24T_scripts/t3_set1578.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK
from ew.kg import settings as KS
OUT = ROOT / "reports/p_24t"; K = 8
P = FS.load_population(); order = TK.train_order(P); bva = TK.block_tickets(P, "validation", order)
T = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
print("KG ticket table:", len(T), "tickets; opened", T.opened.min().date(), "to", T.opened.max().date(), "; with any of the 8 issues:", int(T.any_target.sum()))
t8 = T[T.any_target].copy(); okpc = set(t8.pc)
by_pc = {pc: g for pc, g in t8.groupby("pc")}
bv = bva.copy(); bv["in_kg"] = bv["pc"].isin(okpc)
fl = bv[[f"t{i}" for i in range(K)]].to_numpy(bool); ti, ii = np.nonzero(fl); keep = bv["in_kg"].to_numpy()[ti]
pairs = pd.DataFrame({"ticket": ti[keep], "issue": ii[keep]}); pairs = pairs[pairs.issue.to_numpy() == bv["prim"].to_numpy()[pairs.ticket.to_numpy()]]
S1578 = bv.iloc[pairs.ticket.to_numpy()].reset_index(drop=True); print("1,578 set:", len(S1578))
cat = []
for r in S1578.itertuples():
    g = by_pc[r.pc]; g = g[g.tk != r.tk]; sat = pd.Timestamp(r.sat)
    own_in_table = bool((T.tk == r.tk).any()) if False else None
    earlier = g[g.opened < r.opened]; res_before_sat = g[g.resolved.notna() & (g.resolved < sat)]
    later = g[g.opened >= r.opened]
    cat.append(dict(other_in_table=len(g), earlier_opened=len(earlier), resolved_before_sat=len(res_before_sat), later_only=len(g) > 0 and len(earlier) == 0))
C = pd.DataFrame(cat); tk_in_table = S1578.tk.isin(set(T.tk))
res = [("tickets in the 1,578 set", len(S1578)), ("... that are themselves in the KG ticket table (opened before 7 Sep)", int(tk_in_table.sum())),
       ("... PC has NO other ticket of the 8 issues in the table at all (the only table ticket is the ticket itself or none)", int((C.other_in_table == 0).sum())),
       ("... PC has another table ticket opened BEFORE this ticket", int((C.earlier_opened > 0).sum())),
       ("... PC has another table ticket resolved before the alert Saturday (group A or B of Table C.6)", int((C.resolved_before_sat > 0).sum())),
       ("... group C by that rule (no ticket of the 8 issues resolved before the Saturday)", int((C.resolved_before_sat == 0).sum())),
       ("... PC's only other table tickets were opened AFTER this ticket", int(((C.other_in_table > 0) & (C.earlier_opened == 0)).sum()))]
R = pd.DataFrame(res, columns=["measure", "value"]); R["of"] = len(S1578); R.to_csv(OUT / "item3_set1578_vs_groupC.csv", index=False); print(R.to_string())
# the 1,346 frame for comparison (group C of Table C.6, known team 1,308)
g = pd.read_csv(ROOT / "reports/n_24n/item1_group_sizes.csv"); print(g.to_string())
# what the rule removes from the 1,798 validation-block tickets
rem = bv[~bv["in_kg"]]; intab = bv["tk"].isin(set(T.tk))
x = [("validation-block tickets (window S..S+6)", len(bv)), ("removed by the PC rule (PC has no ticket of the 8 issues in the table)", len(rem)), ("... of them opened on or after 7 Sep (not in the table)", int((pd.to_datetime(rem.opened) >= '2026-09-07').sum())),
     ("... of them opened before 7 Sep", int((pd.to_datetime(rem.opened) < '2026-09-07').sum())), ("block tickets that are themselves in the table", int(intab.sum())), ("block tickets not in the table (opened 7-11 Sep)", int((~intab).sum()))]
X = pd.DataFrame(x, columns=["measure", "value"]); X.to_csv(OUT / "item3_rule_removes.csv", index=False); print(X.to_string())
