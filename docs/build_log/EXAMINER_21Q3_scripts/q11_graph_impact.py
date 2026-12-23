"""21-Q3 item 11: impact from the graph. On the history-only graph (GraphH) of week 15 (Saturday 5 Sep: past tickets resolved before it) and on the 1,346 validation tickets of the 21-R base (weeks 11-15, Sundays to
Saturdays, cut 12 Sep): the hardware models and the drivers whose PCs carry the most tickets relative to their share of PCs (ticket share / PC share), overall and per issue, and the importance of each in the walk:
personalised PageRank seeded on the issue node alone (the saved setting of the ranker: alpha 0.5, half-life 90 days), read at the model or driver node.
PC share: hardware model over all PC-Saturdays scored in weeks 11-15 (about 1.45 million); driver over a fixed random sample of 40,000 scored PCs per Saturday (presence in the week before, the 100 most common drivers),
because the driver table is read from the telemetry presence files per PC. Ticket share: the tickets of the base on PCs with that model / driver (driver presence as at the ticket's own Saturday).
Names are masked: Model A is the tower model of 21-Q item 8 (the model of the worked example), the other letters follow the model's number of tickets; a driver is written as Driver <rank in the fleet's list of the 100
most common drivers>. No real name is written anywhere.
Run:  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q11_graph_impact.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
sys.path.insert(0, "docs/build_log/EXAMINER_21Q3_scripts")
import q_common as QC
from q_common import *
from q3_graph_common import world, disk, log as glog, ALERTS, RES3
from q3_graph_common import algos as ALG
from q3_graph_common import S as CS

OUT3 = ROOT / "reports" / "examiner_21q3"
OUT3.mkdir(parents=True, exist_ok=True)
TOWER = pd.read_csv("reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]    # the model with most Driver tickets over weeks 1-15 (21-Q item 8); read from its table so that no model name is written here
MIN_TICKETS_ISSUE, MIN_TICKETS_ALL = 5, 10
MIN_PC_MODEL = 30
MIN_PCWEEKS_DRIVER = 200
SAMPLE = 40000
disk()
B = Base()
weeks = make_weeks(B)
TN = ticket_table(B, weeks, "new")
sc = TN["scor"].to_numpy()
Tb = TN[sc].reset_index(drop=True)
F8 = flags(Tb)
n_t = len(Tb)
log(f"base tickets {n_t}")
assert n_t == 1346
issues = list(S.SHORT)

# ---- hardware models: tickets and PC-Saturdays
allkeys = np.concatenate([W_.keys for W_ in weeks])
reg_all = BC.registry(allkeys)["model"].to_numpy()
pcw_model = pd.Series(reg_all).value_counts()                       # PC-Saturdays per model
N_pcw = len(allkeys)
mdl_t = BC.registry(Tb["pc"].to_numpy())["model"].to_numpy()
known_model_t = mdl_t != "(no model recorded)"
# ---- drivers: presence at each ticket's Saturday and on a sample of scored PCs per Saturday
W = world()
from ew.frame_v3b import static as SCS


def presence(keys, day):
    rows = pd.DataFrame({"pc_key": keys, "ref_day": pd.Timestamp(day)})
    return np.nan_to_num(SCS.presence(rows, 1, W._con).to_numpy(float), nan=0.0)[:, 100:200]


rs = np.random.RandomState(11)
drv_pcw = np.zeros(100)
n_sample = 0
drv_t = np.zeros((n_t, 100))
for wi, W_ in enumerate(weeks):
    sel = rs.choice(W_.n, size=min(SAMPLE, W_.n), replace=False)
    drv_pcw += presence(W_.keys[sel], W_.s).sum(0)
    n_sample += len(sel)
    m = (Tb["wi"] == wi).to_numpy()
    if m.any():
        drv_t[m] = presence(Tb["pc"].to_numpy()[m], W_.s)
    log(f"  presence week {wi + 1}: sample {len(sel):,}, tickets {int(m.sum())}")
disk()
drv_share_pc = drv_pcw / n_sample

# ---- the walk: PageRank seeded on the issue node alone, on GraphH of 5 Sep
meta = json.loads((ALERTS / "LTRH_models.json").read_text())
par = meta["pagerank_setting"]["fixtype"]
pp = ALG.build("kg", "pagerank_design", W._plug_params("PR", par), CS.SEED).params
day = pd.Timestamp("2026-09-05")
g = W.graph_h(day, par["half_life"])
nodes = g.node_counts()
log(f"GraphH {day.date()}: nodes {nodes}")
seeds = np.zeros((g.n, 9))
for i in range(8):
    seeds[g.off["issue"][0] + i, i] = 1.0
seeds[[g.off["issue"][0] + i for i in range(8)], 8] = 1.0 / 8
x = g.pagerank_plain(seeds, float(pp["alpha"]), int(pp["max_iter"]), float(pp["tolerance"]))
am, bm = g.off["model"]
ad, bd = g.off["software"]
models = list(W.base.models)
mnode = {m: int(g.model_map[j]) for j, m in enumerate(models) if g.model_map[j] >= 0}


def pr_model(m, col):
    j = mnode.get(m)
    return np.nan if j is None else float(x[am + j, col])


# ---- masks
tick_by_model = pd.Series(mdl_t[known_model_t]).value_counts()
order_models = [TOWER] + [m for m in tick_by_model.index if m != TOWER]
for m in pcw_model.index:
    if m not in order_models and m != "(no model recorded)":
        order_models.append(m)


def letters(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


mask_m = {m: f"Model {letters(i)}" for i, m in enumerate(order_models)}
assert mask_m[TOWER] == "Model A"


def ranks(v):
    """rank 1 = largest; NaN stays NaN."""
    s = pd.Series(v)
    return s.rank(ascending=False, method="min").to_numpy()


rows_m, rows_d = [], []
cols = [("all 8 issues (each ticket once)", None)] + [(issues[i], i) for i in range(8)]
for name, i in cols:
    tk_mask = np.ones(n_t, bool) if i is None else F8[:, i]
    n_i = int(tk_mask.sum())
    pc_col = 8 if i is None else i
    # models
    cand = sorted(set(mdl_t[tk_mask & known_model_t]))
    recs = []
    for m in cand:
        t_m = int((tk_mask & (mdl_t == m)).sum())
        p_m = int(pcw_model.get(m, 0))
        if t_m < (MIN_TICKETS_ALL if i is None else MIN_TICKETS_ISSUE) or p_m < MIN_PC_MODEL:
            continue
        ts, ps = t_m / n_i, p_m / N_pcw
        recs.append({"issue": name, "model": mask_m[m], "is_tower_model_A": m == TOWER, "tickets_of_issue_on_model": t_m, "tickets_of_issue": n_i, "pc_saturdays_of_model": p_m, "pc_saturdays_all": N_pcw,
                     "ticket_share_pct": 100 * ts, "pc_share_pct": 100 * ps, "ratio_ticket_share_over_pc_share": ts / ps, "pagerank_mass": pr_model(m, pc_col), "_name": m})
    d = pd.DataFrame(recs).sort_values(["ratio_ticket_share_over_pc_share", "tickets_of_issue_on_model"], ascending=False).reset_index(drop=True)
    if len(d):
        # importance among ALL model nodes of the graph (rank 1 = largest mass), share of the mass of the model nodes
        allm = np.array([pr_model(m, pc_col) for m in models])
        tot = np.nansum(allm)
        d["pagerank_rank_among_model_nodes"] = [(np.nansum(allm > v) + 1) if v == v else np.nan for v in d["pagerank_mass"]]
        d["model_nodes_in_graph"] = len(mnode)
        d["pagerank_share_of_model_mass_pct"] = 100 * d["pagerank_mass"] / tot
        d["pagerank_times_average_node"] = d["pagerank_mass"] / (tot / len(mnode))
        d["qualifying_models"] = len(d)
        rows_m.append(d.head(10).drop(columns="_name"))
        d.drop(columns="_name").to_csv(RES3 / f"q11_models_all_qualifying_{'all' if i is None else i}.csv", index=False)
        if len(d) > 2:
            from scipy.stats import spearmanr
            ok = d["pagerank_mass"].notna()
            rho = spearmanr(d.loc[ok, "ratio_ticket_share_over_pc_share"], d.loc[ok, "pagerank_mass"])[0] if ok.sum() > 2 else np.nan
            top_r = set(d.head(10)["model"]); top_p = set(d[ok].sort_values("pagerank_mass", ascending=False).head(10)["model"])
            rows_d.append({"kind": "hardware model", "issue": name, "qualifying": len(d), "spearman_ratio_vs_pagerank": rho, "in_both_top10": len(top_r & top_p)})
    # drivers
    recs = []
    for k in range(100):
        pcw = drv_pcw[k]
        t_d = int((tk_mask & (drv_t[:, k] > 0)).sum())
        if t_d < (MIN_TICKETS_ALL if i is None else MIN_TICKETS_ISSUE) or pcw < MIN_PCWEEKS_DRIVER:
            continue
        ts, ps = t_d / n_i, pcw / n_sample
        on_tower = int((tk_mask & (drv_t[:, k] > 0) & (mdl_t == TOWER)).sum())
        j = g.off["software"][0] + k
        recs.append({"issue": name, "driver": f"Driver {k + 1}", "tickets_of_issue_on_pcs_with_driver": t_d, "tickets_of_issue": n_i, "of_them_on_model_A": on_tower, "sampled_pc_saturdays_with_driver": int(pcw),
                     "sampled_pc_saturdays": n_sample, "ticket_share_pct": 100 * ts, "pc_share_pct": 100 * ps, "ratio_ticket_share_over_pc_share": ts / ps, "pagerank_mass": float(x[j, pc_col])})
    d = pd.DataFrame(recs)
    if len(d):
        d = d.sort_values(["ratio_ticket_share_over_pc_share", "tickets_of_issue_on_pcs_with_driver"], ascending=False).reset_index(drop=True)
        allv = x[g.off["software"][0]:g.off["software"][1], pc_col]
        tot = allv.sum()
        d["pagerank_rank_among_100_drivers"] = [int((allv > v).sum() + 1) for v in d["pagerank_mass"]]
        d["pagerank_share_of_driver_mass_pct"] = 100 * d["pagerank_mass"] / tot
        d["pagerank_times_average_driver"] = d["pagerank_mass"] / (tot / 100)
        d["qualifying_drivers"] = len(d)
        rows_m.append(d.head(10).assign(kind="driver"))
        d.to_csv(RES3 / f"q11_drivers_all_qualifying_{'all' if i is None else i}.csv", index=False)
        if len(d) > 2:
            from scipy.stats import spearmanr
            rho = spearmanr(d["ratio_ticket_share_over_pc_share"], d["pagerank_mass"])[0]
            top_r = set(d.head(10)["driver"]); top_p = set(d.sort_values("pagerank_mass", ascending=False).head(10)["driver"])
            rows_d.append({"kind": "driver", "issue": name, "qualifying": len(d), "spearman_ratio_vs_pagerank": rho, "in_both_top10": len(top_r & top_p)})
R = pd.concat(rows_m, ignore_index=True)
Rm = R[R["kind"].isna()].drop(columns=["kind", "driver"], errors="ignore").dropna(axis=1, how="all")
Rd = R[R["kind"] == "driver"].drop(columns=["kind", "model", "is_tower_model_A"], errors="ignore").dropna(axis=1, how="all")
Rm.to_csv(OUT3 / "q11_top10_models_by_issue.csv", index=False)
Rd.to_csv(OUT3 / "q11_top10_drivers_by_issue.csv", index=False)
pd.DataFrame(rows_d).to_csv(OUT3 / "q11_agreement_ratio_vs_pagerank.csv", index=False)
pd.DataFrame([{"graph_day": str(day.date()), **{f"nodes_{k}": v for k, v in nodes.items()}, **{f"links_{k}": v for k, v in g.link_counts().items()}, "pagerank_alpha": pp["alpha"], "half_life_days": par["half_life"],
               "tickets": n_t, "sample_pcs_per_saturday": SAMPLE, "min_tickets_per_issue": MIN_TICKETS_ISSUE, "min_tickets_all": MIN_TICKETS_ALL, "min_pc_saturdays_model": MIN_PC_MODEL, "min_sampled_pc_saturdays_driver": MIN_PCWEEKS_DRIVER}]).to_csv(OUT3 / "q11_setup.csv", index=False)
pd.set_option("display.width", 280); pd.set_option("display.max_columns", 40)
print(Rm.round(2).to_string()); print(Rd.round(2).to_string()); print(pd.DataFrame(rows_d).round(2).to_string())
log(f"done; free disk {disk():.1f} GB")
