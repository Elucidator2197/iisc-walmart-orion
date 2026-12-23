"""24-P item 1: overlap of the validation ticket sets (1,578 KG set, 1,346 weekly frame, 1,359 sampled frame). Saved tables and the ticket population only; nothing trained or scored.
Rules reproduced: 1,578 = pairs with issue == first issue of the validation block tickets (windows Saturday S .. S+6, S = 8 Aug .. 5 Sep) whose PC has a ticket in the KG ticket table (21-Q3 q2_q7_q8.py);
1,346 = `scor` tickets of results/final_v1/kg/v2_validation_tickets.parquet (window S+1 .. S+7, PC scored on S); 1,359 = tickets of the sampled frame world (gap 1) that land on a frame row (`has_row`).
Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24P_scripts/p1_sets.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK, run as RN
from ew.kg import settings as KS
OUT = ROOT / "reports/p_24p"; OUT.mkdir(exist_ok=True)
K = 8
W = RN.World(1)
bva = W.t.copy()                                   # 1,798 validation block tickets (window S..S+6)
has_row = W.ctx.has_row
print("block tickets", len(bva), "with frame row", int(has_row.sum()))
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["pc", "any_target"])
okpc = set(t0_.pc[t0_.any_target])
in_kg = np.array([p in okpc for p in bva["pc"]])
ref = np.load("results/compare_v1/kg/reference.npz", allow_pickle=True)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool); ti, ii = np.nonzero(fl); keep = in_kg[ti]
assert (ti[keep] == ref["pair_ticket"]).all(), "pair set differs from the saved reference"
s1578 = set(bva["tk"][in_kg])
print("KG set", len(s1578))
v2 = pd.read_parquet("results/final_v1/kg/v2_validation_tickets.parquet")
s1346 = set(v2["tk"][v2["scor"]]); s1784 = set(v2["tk"])
s1359 = set(bva["tk"][has_row])
P = FS.load_population().drop_duplicates("tk").set_index("tk")
opened = pd.to_datetime(P["opened"])
resolved = pd.to_datetime(P["resolved"])
def sat_before(d):                                  # new frame: Saturday strictly before the opening day (window S+1..S+7)
    d = d.dt.normalize(); back = ((d.dt.weekday - 5) % 7); back = back.where(back > 0, 7); return d - pd.to_timedelta(back, unit="D")
rows = []
def cnt(name, n, den=""): rows.append(dict(item=name, tickets=int(n), of=den)); print(f"{name}: {n} {den}")
def compare(label, A, B, nameA, nameB):
    both, onlyA, onlyB = A & B, A - B, B - A
    cnt(f"{label}: in both", len(both), f"{nameA} {len(A)} / {nameB} {len(B)}")
    cnt(f"{label}: only in {nameA}", len(onlyA)); cnt(f"{label}: only in {nameB}", len(onlyB))
    return both, onlyA, onlyB
# --- 1,578 vs 1,346
both, oa, ob = compare("1,578 vs 1,346", s1578, s1346, "1,578", "1,346")
op = opened.reindex
def day_of(tks): return opened.reindex(list(tks))
# reasons only in 1,578
oa_l = list(oa); o = opened.reindex(oa_l)
sat_old = pd.Series(bva.set_index("tk")["sat"]).reindex(oa_l)
is_sat = (o.dt.weekday == 5).to_numpy()
new_s = sat_before(o)
outside = ~new_s.isin(sorted(pd.to_datetime(v2["s"].unique()))).to_numpy()
in1784 = np.array([t in s1784 for t in oa_l])
cnt("only in 1,578: opened on the week-11 Saturday itself (the weekly window would belong to the week-10 Saturday, no list)", (is_sat & outside).sum())
cnt("only in 1,578: opened on a Saturday, PC not scored on the Saturday before", (is_sat & ~outside & in1784).sum())
cnt("only in 1,578: other day, PC not scored on the Saturday before", (~is_sat & in1784).sum())
cnt("only in 1,578: not in the 1,784 weekly-frame tickets, other", (~in1784 & ~(is_sat & outside)).sum())
# reasons only in 1,346
ob_l = list(ob); o2 = opened.reindex(ob_l)
inbva = np.array([t in set(bva["tk"]) for t in ob_l])
pcb = P["pc"].reindex(ob_l)
inkg = np.array([p in okpc for p in pcb])
cnt("only in 1,346: opened on the week-16 Saturday (day 7 of the last window, after the 1,578 window)", (o2.dt.normalize() >= pd.Timestamp("2026-09-12")).sum())
cnt("only in 1,346: opened after the week-15 Saturday (Monday to Friday), PC has no earlier ticket in the KG ticket table", ((o2.dt.normalize() < pd.Timestamp("2026-09-12")).to_numpy() & ~inkg).sum())
cnt("only in 1,346: in the 1,798 block tickets and PC in the KG table (other)", (inbva & inkg).sum())
cnt("only in 1,346: PC has no ticket in the KG ticket table, opened up to the week-15 Saturday", ((o2.dt.normalize() < pd.Timestamp("2026-09-07")).to_numpy() & ~inkg).sum())
# in both: opened on a Saturday (list Saturday differs between the two sets)
bl = list(both); ob_ = opened.reindex(bl)
cnt("in both: opened on a Saturday (list Saturday differs by one week between the two sets)", (ob_.dt.weekday == 5).sum(), f"of {len(both)}")
# --- 1,359 vs 1,346
both2, oa2, ob2 = compare("1,359 vs 1,346", s1359, s1346, "1,359", "1,346")
cnt("1,359 vs 1,578: in both", len(s1359 & s1578), "1,359 inside the 1,578?")
cnt("1,359 only (not in 1,578)", len(s1359 - s1578))
oa_l = list(oa2); o = opened.reindex(oa_l); is_sat = (o.dt.weekday == 5).to_numpy(); new_s = sat_before(o)
outside = ~new_s.isin(sorted(pd.to_datetime(v2["s"].unique()))).to_numpy(); in1784 = np.array([t in s1784 for t in oa_l])
cnt("only in 1,359: opened on the week-11 Saturday itself (no list Saturday before it in the weekly frame)", (is_sat & outside).sum())
cnt("only in 1,359: PC not scored on the Saturday before (weekly frame; in 1,784, scor False)", (in1784).sum())
cnt("only in 1,359: other", (~in1784 & ~(is_sat & outside)).sum())
ob_l = list(ob2); o2 = opened.reindex(ob_l)
ing = np.array([t in set(bva["tk"]) for t in ob_l], dtype=bool)
cnt("only in 1,346: opened on the week-16 Saturday (outside the 1,798 block windows)", (~ing & (o2.dt.normalize() >= pd.Timestamp("2026-09-12")).to_numpy()).sum())
cnt("only in 1,346: in the 1,798 block tickets but not on a sampled-frame row (PC not sampled that Saturday, or not scored there)", (ing & ~np.array([t in s1359 for t in ob_l], dtype=bool)).sum())
cnt("only in 1,346: other", (~ing & (o2.dt.normalize() < pd.Timestamp("2026-09-12")).to_numpy()).sum())
c = s1359 - s1578; d_ = s1578 - s1359
cnt("1,359 vs 1,578: only in 1,359 (PC has no earlier ticket in the KG table; opened after the week-15 Saturday)", len(c), f"{int(((opened.reindex(list(c)).dt.normalize() >= pd.Timestamp('2026-09-07'))).sum())} opened after the week-15 Saturday")
cnt("1,359 vs 1,578: only in 1,578 (PC in the KG set but no sampled-frame row)", len(d_))
cnt("1,359: opened on a Saturday", (opened.reindex(list(s1359)).dt.weekday == 5).sum(), "of 1,359")
cnt("1,346: opened on a Saturday", (opened.reindex(list(s1346)).dt.weekday == 5).sum(), "of 1,346")
cnt("1,578: opened on a Saturday", (opened.reindex(list(s1578)).dt.weekday == 5).sum(), "of 1,578")
cnt("1,798 block tickets", len(bva)); cnt("1,784 weekly-frame tickets (day 1-7)", len(s1784))
pd.DataFrame(rows).to_csv(OUT / "item1_overlap.csv", index=False)
