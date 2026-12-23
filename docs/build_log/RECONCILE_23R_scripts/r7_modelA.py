"""23-R: Model A (the tower model) under one definition: share of scored PC-Saturdays, of eight-issue tickets, of Driver reinstall tickets, for (a) validation W32-W36 (whole fleet, 21-R base) and (b) training W22-W31 (eligible
PC-Saturdays of the frame, Sat..Fri windows), plus the 15-week population of 21-Q item 8, and the yearly hours on the 0.1/0.25/1/5% lists with and without Model A's PCs (list refilled)."""
import json
from r_common import *
from ew.frame_v3b import rows as RW
from ew.core import paths

B = Base(); weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new"); H = hits(TN, weeks, infos); sc = TN["scor"].to_numpy()
pcs = pq.read_table(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).to_pandas().drop_duplicates("pc_key").set_index("pc_key")
TOP = pd.read_csv(ROOT / "reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
model_of = lambda keys: pcs["model"].reindex(keys).to_numpy()
rows = []
def add(pop, what, n, of, note=""):
    rows.append(dict(population=pop, measure=what, model_A=int(n), of=int(of), pct=100.0 * n / of if of else np.nan, note=note))
# ---------------- (a) validation, whole fleet
allk = [W.keys for W in weeks]
pcsat = sum(len(k) for k in allk); a_pcsat = sum(int((model_of(k) == TOP).sum()) for k in allk)
uniq = pd.unique(np.concatenate(allk)); a_pcs = int((model_of(uniq) == TOP).sum())
add("(a) validation W32-W36, scored PCs", "PC-Saturdays scored", a_pcsat, pcsat, "5 Saturdays, 8 Aug - 5 Sep")
add("(a) validation W32-W36, scored PCs", "distinct PCs scored on at least one Saturday", a_pcs, len(uniq))
isT = model_of(TN["pc"].to_numpy()) == TOP
F = flags(TN); drv = F[:, 5]
add("(a) validation W32-W36, scored PCs", "eight-issue tickets (21-R base: scorable, Sun..Sat, cut 11 Sep)", (sc & isT).sum(), sc.sum())
add("(a) validation W32-W36, scored PCs", "Driver reinstall tickets (tickets carrying the issue)", (sc & isT & drv).sum(), (sc & drv).sum())
add("(a) validation W32-W36, scored PCs", "Driver reinstall tickets (first issue Driver)", (sc & isT & (TN['first'].to_numpy() == 5)).sum(), (sc & (TN['first'].to_numpy() == 5)).sum())
# ---------------- (b) training weeks 1-10 (W22-W31): eligible PC-Saturdays, tickets with Sat..Fri windows
el = RW.load_eligible(1); el = el[el.wk.between(22, 31)]
bm = model_of(el["pc_key"].to_numpy()) == TOP
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "PC-Saturdays scored", int(bm.sum()), len(el), "frame eligibility: 7+ days of readings, registry population; same rule as the validation fleet")
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "distinct PCs scored on at least one Saturday", int((model_of(pd.unique(el['pc_key'])) == TOP).sum()), el['pc_key'].nunique())
tt = B.tt; day = tt["opened"].dt.normalize(); s = sat_of(day)
m = s.isin(S.TRAIN_SATURDAYS).to_numpy(); T0 = tt[m].copy(); T0["s"] = s[m]
key = set(zip(el["pc_key"], pd.to_datetime(el["ref_day"])))
T0["scored"] = [(p, d) in key for p, d in zip(T0["pc"], T0["s"])]
T0["isA"] = model_of(T0["pc"].to_numpy()) == TOP
Ft = T0[[f"t{i}" for i in range(K)]].to_numpy(bool)
scd = T0["scored"].to_numpy(); isA = T0["isA"].to_numpy()
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "eight-issue tickets, PC scored that Saturday", (scd & isA).sum(), scd.sum(), "Sat..Fri windows (the training label window)")
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "Driver reinstall tickets (carrying), PC scored", (scd & isA & Ft[:, 5]).sum(), (scd & Ft[:, 5]).sum())
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "eight-issue tickets, any PC", isA.sum(), len(T0), "includes PCs that were not scored")
add("(b) training W22-W31, scored PCs (eligible PC-Saturdays)", "Driver reinstall tickets (carrying), any PC", (isA & Ft[:, 5]).sum(), Ft[:, 5].sum())
# ---------------- 21-Q item 8 population: weeks 1-15, any PC
t15 = tt[(tt["opened"] >= "2026-05-30") & (tt["opened"] < CUT)].copy(); t15["s"] = sat_of(t15["opened"].dt.normalize())
t15 = t15[t15.s.isin(S.TRAIN_SATURDAYS + S.SATURDAYS)]
A15 = model_of(t15["pc"].to_numpy()) == TOP
D15 = t15["t5"].astype(bool).to_numpy()
add("(c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8)", "Driver reinstall tickets (carrying)", (A15 & D15).sum(), D15.sum(), "Sat..Fri windows, tickets opened before 12 Sep")
add("(c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8)", "eight-issue tickets", A15.sum(), len(t15))
regPCs = len(B.uni); regA = int((model_of(B.uni) == TOP).sum())
add("(c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8)", "share of the PC universe (first-round PCs of the direct scoring, universe.parquet)", regA, regPCs, "21-Q item 8 'share_of_fleet_pcs' = 0.389%")
add("(c) weeks 1-15 (W22-W36), any PC (population of 21-Q item 8)", "share of all rows of the device registry (pcs.parquet), for reference", int((pcs["model"] == TOP).sum()), len(pcs))
R_ = pd.DataFrame(rows); R_.to_csv(OUT23 / "modelA_populations.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70); print(R_.round(3).to_string())
# ---------------- yearly hours, with and without Model A
def list_without(W, C, mask):
    Mx = np.where(W.O, -np.inf, C); key = Mx.max(1); key2 = np.where(mask, -np.inf, key)
    o = np.lexsort((W.pos, -key2)); rank = np.empty(W.n, int); rank[o] = np.arange(W.n); rank[mask] = 10 ** 9
    return rank
infos_wo = []
for wi, W in enumerate(weeks):
    tm = model_of(W.keys) == TOP; i2 = dict(infos[wi]); i2["rank"] = list_without(W, infos[wi]["C"], tm); infos_wo.append(i2)
Hwo = hits(TN, weeks, infos_wo)
hrs = np.where(np.isnan(TN["hours"].to_numpy(float)), 0.0, TN["hours"].to_numpy(float))
bt = Boot(TN); BWT = bt.BW[:, bt.codes]
yr = []
for sh in (0.1, 0.25, 1.0, 5.0):
    for nm, Hx in (("all PCs", H), ("without Model A's PCs (list refilled)", Hwo)):
        p = predicted(TN, Hx, weeks, sh) & (sc & ~isT if nm.startswith("without") else sc)
        hh = float((p * hrs).sum()); b = BWT @ (p * hrs).astype(np.float32)
        yr.append(dict(list_pct=sh, set=nm, predicted=int(p.sum()), hours_34_days=hh, hours_lo=float(np.percentile(b, 2.5)), hours_hi=float(np.percentile(b, 97.5)),
                       hours_per_year_52_weeks=hh / (34 / 7) * 52, per_year_lo=float(np.percentile(b, 2.5)) / (34 / 7) * 52, per_year_hi=float(np.percentile(b, 97.5)) / (34 / 7) * 52))
Y = pd.DataFrame(yr); Y.to_csv(OUT23 / "modelA_yearly_hours.csv", index=False); print(Y.round(1).to_string())
