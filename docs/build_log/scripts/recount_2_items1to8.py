"""Recount stage 2 (items 1-8): OLD (saved reports / old population) against NEW (active ticket store tickets_refresh_vpn1, population results/issue_b_refresh).
Input: the scratch files of recount_1_rules.py. Reads from the fleet store only the registry and the count of days with readings (to decide 'scorable'); no reading values, no predictions.
Output: <scratch>/items_1_8.csv (item, table, row, column, old, new, new_same_period) and <scratch>/items_1_8_extra.json. No ticket numbers, PC names or ticket text are written.
'new_same_period' = the NEW store restricted to tickets opened up to the last opened time of the OLD store (2026-10-24 22:23:00): it separates what the refresh changed from what the
longer period (rest of W43 and W44) added.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_2_items1to8.py <scratch_dir>"""
import importlib.util, json, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, "src")
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.issue_b import frame as FR
from ew.issue_b import measures as ME
from ew.issue_b import population
from ew.issue_b import report_tables as RT_
from ew.issue_b import ticket_hours as TH
from ew.issue_b import time_bands as TB

SCR = sys.argv[1]
OLD_LAST = pd.Timestamp("2026-10-24 22:23:00")
LO, HI_NEW = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-10-29")
E = "docs/eda/"
BL = "docs/build_log/"
ROWS = []


def add(item, table, row, col, old=None, new=None, same=None):
    ROWS.append(dict(item=item, table=table, row=row, column=col, old=old, new=new, new_same_period=same))


d = pd.read_parquet(os.path.join(SCR, "rules_per_ticket_new.parquet"))
ex = pd.read_parquet(os.path.join(SCR, "tied_candidate_columns_new.parquet"))
Pn = pd.read_parquet("results/issue_b_refresh/population/P.parquet")
Po = pd.read_parquet("results/issue_b/population/P.parquet")
same = (d["opened_at"] <= OLD_LAST).to_numpy()
wkyear = d["opened_at"].dt.isocalendar()

# ------------------------------------------------------------------ item 1
add(1, "totals", "total tickets", "tickets", 3954917, len(d), int(same.sum()))
add(1, "totals", "first opened", "time", "2026-01-31 23:32:13", str(d["opened_at"].min()), str(d.loc[same, "opened_at"].min()))
add(1, "totals", "last opened", "time", "2026-10-24 22:23:00", str(d["opened_at"].max()), str(d.loc[same, "opened_at"].max()))
add(1, "totals", "opened outside 2026 or no opened time", "tickets", 0, int((wkyear["year"].ne(2026) | d["opened_at"].isna()).sum()), None)
add(1, "totals", "duplicate ticket numbers", "tickets", 0, int(d["number"].duplicated().sum()), None)
t1b = pd.read_csv(E + "issues/T1b_funnel_by_week.csv").set_index("week")
wk = wkyear["week"].astype("Int64")
for w in range(5, 45):
    k = "2026-W%02d" % w
    add(1, "tickets per ISO week of opening", k, "tickets", int(t1b.loc[k, "all_tickets"]) if k in t1b.index else 0, int((wk == w).sum()), int(((wk == w) & same).sum()))

# ------------------------------------------------------------------ item 2
RULES = [("full name", "r1"), ("short name", "r2"), ("serial", "r3"), ("text name", "r4")]
t1 = pd.read_csv(E + "linked/T1_rules.csv").set_index("name_in_ticket_links")
t1c = pd.read_csv(E + "linked/T1c_ticket_links_rule_counts.csv").set_index("stored_rule")["tickets"]


def rules_block(m):
    x = d[m]
    fire = x[[c for _, c in RULES]].notna()
    nf = fire.sum(axis=1)
    cols = [c for _, c in RULES]

    def conflict(a, b):
        return x[a].notna() & x[b].notna() & (x[a] != x[b])
    anyc = pd.Series(False, index=x.index)
    for i in range(4):
        for j in range(i + 1, 4):
            anyc |= conflict(cols[i], cols[j])
    out = {"tied": int(x["stored_pc"].notna().sum()), "distinct_pcs": int(x["stored_pc"].nunique()), "conflict": int(anyc.sum()), "conflict_tied": int((anyc & x["stored_pc"].notna()).sum()),
           "amb_serial": int((x["stored_rule"] == "serial matches several machines").sum()), "amb_machine": int((x["stored_rule"] == "ambiguous machine").sum()), "none": int((x["stored_rule"] == "none").sum())}
    for name, c in RULES:
        f = fire[c]
        cf = pd.Series(False, index=x.index)
        for o in cols:
            if o != c:
                cf |= conflict(c, o)
        out[name] = dict(credited=int((x["stored_rule"] == name).sum()), fires=int(f.sum()), alone=int((f & (nf == 1)).sum()), with_others=int((f & (nf > 1)).sum()), differs=int(cf.sum()),
                         credited_but_later_disagrees=int(((x["stored_rule"] == name) & cf).sum()))
    return out, anyc


rn, anyc_all = rules_block(np.ones(len(d), bool))
rs, _ = rules_block(same)
for name, _c in RULES:
    for col, key in (("tickets tied by this rule (first rule that fires)", "credited"), ("rule fires on its own evaluation", "fires"), ("fires and no other rule fires", "alone"),
                     ("fires and another rule fires too", "with_others"), ("points to a different PC than another rule", "differs")):
        oldv = {"credited": t1.loc[name, "tickets_credited_in_ticket_links"], "fires": t1.loc[name, "fires_on_its_own_evaluation"], "alone": t1.loc[name, "linked_by_it_alone"],
                "with_others": t1.loc[name, "linked_by_it_and_at_least_one_other"], "differs": t1.loc[name, "tickets_where_it_points_to_a_different_pc_than_another_rule"]}[key]
        add(2, "per rule", name, col, int(oldv), rn[name][key], rs[name][key])
add(2, "totals", "tied to a PC (all four rules)", "tickets", 139987, rn["tied"], rs["tied"])
add(2, "totals", "distinct PCs among tied tickets", "PCs", 78093, rn["distinct_pcs"], rs["distinct_pcs"])
add(2, "totals", "ambiguous: serial matches several machines", "tickets", int(t1c["serial matches several machines"]), rn["amb_serial"], rs["amb_serial"])
add(2, "totals", "ambiguous: ambiguous machine (full name)", "tickets", int(t1c["ambiguous machine"]), rn["amb_machine"], rs["amb_machine"])
add(2, "totals", "ambiguous tickets, both kinds", "tickets", int(t1c["serial matches several machines"] + t1c["ambiguous machine"]), rn["amb_serial"] + rn["amb_machine"], rs["amb_serial"] + rs["amb_machine"])
add(2, "totals", "conflicting tickets (two rules point at different PCs)", "tickets", 1668, rn["conflict"], rs["conflict"])
add(2, "totals", "no rule fires", "tickets", int(t1c["none"]), rn["none"], rs["none"])

# ------------------------------------------------------------------ item 3
tied = d["stored_pc"].notna().to_numpy()
noconf = tied & ~anyc_all.reindex(d.index).fillna(False).to_numpy()
tk_tied = pd.Series(False, index=d.index)
tk_all = np.array([pc_key(n, "tk") if t else None for n, t in zip(d["number"], tied)], dtype=object)
inP = pd.Series(tk_all).isin(set(Pn["tk"])).to_numpy()
assert int(inP.sum()) == len(Pn), (int(inP.sum()), len(Pn))
assert not (inP & ~noconf).any(), "a P ticket that is not tied or has a rule conflict"
fun = pd.read_csv(E + "issues/T1_funnel.csv")
steps = [("all tickets", np.ones(len(d), bool)), ("tied to a PC", tied), ("conflicts removed", noconf), ("PC has Orion readings before the ticket (= P)", inP)]
for (name, m), oldn in zip(steps, fun["tickets_left"]):
    add(3, "funnel", name, "tickets", int(oldn), int(m.sum()), int((m & same).sum()))
for (name, m), (_, pm) in zip(steps, steps[:1] + steps[:-1]):
    pass
prev_o = prev_n = prev_s = None
for k, ((name, m), oldn) in enumerate(zip(steps, fun["tickets_left"])):
    n, s = int(m.sum()), int((m & same).sum())
    if k == 0:
        add(3, "funnel share of previous step", name, "share", 1.0, 1.0, 1.0)
        add(3, "funnel share of all tickets", name, "share", 1.0, 1.0, 1.0)
    else:
        add(3, "funnel share of previous step", name, "share", oldn / prev_o, n / prev_n, s / prev_s)
        add(3, "funnel share of all tickets", name, "share", oldn / fun["tickets_left"].iloc[0], n / len(d), s / int(same.sum()))
    prev_o, prev_n, prev_s = oldn, n, s
# by week, W05-W44 (tied, after conflicts, P)
for w in range(5, 45):
    k = "2026-W%02d" % w
    m = (wk == w).to_numpy()
    o = t1b.loc[k] if k in t1b.index else None
    for lab, arr, ocol in (("tied to a PC", tied, "tied_to_a_PC"), ("after conflicts removed", noconf, "after_conflicts_removed"), ("P", inP, "P")):
        add(3, "funnel by week: " + lab, k, "tickets", int(o[ocol]) if o is not None else 0, int((arr & m).sum()), int((arr & m & same).sum()))

# ------------------------------------------------------------------ item 4  (tied tickets, resolved-opened)
g = d[tied].copy()
res = (g["resolved_at"] - g["opened_at"]).dt.total_seconds() / 3600


def dur(mask_period):
    x = g[mask_period] if mask_period is not None else g
    h = (x["resolved_at"] - x["opened_at"]).dt.total_seconds() / 3600
    has = x["resolved_at"].notna() & x["opened_at"].notna()
    ok = has & (x["opened_at"] >= LO) & (x["opened_at"] < HI_NEW) & (x["resolved_at"] >= LO) & (x["resolved_at"] < HI_NEW) & (h >= 0)
    hh = h[ok]
    return dict(n=len(x), pairs=int(has.sum()), kept=int(ok.sum()), removed=int(has.sum() - ok.sum()), no_resolved=int((x["resolved_at"].isna()).sum()),
                median_h=float(hh.median()), median_d=float(hh.median() / 24), p75_d=float(hh.quantile(.75) / 24), p90_d=float(hh.quantile(.9) / 24),
                w1=float((hh <= 24).mean()), w7=float((hh <= 168).mean()), w30=float((hh <= 720).mean()))


dn, ds = dur(None), dur((g["opened_at"] <= OLD_LAST).to_numpy())
t4 = pd.read_csv(E + "linked_times/T4_duration_stats.csv")
t4 = t4[(t4["group"] == "G1") & (t4["duration"] == "resolved-opened")].set_index("unit")
t5 = pd.read_csv(E + "linked_times/T5_share_within.csv")
t5 = t5[(t5["group"] == "G1") & (t5["duration"] == "resolved-opened")].iloc[0]
t2c = pd.read_csv(E + "linked_times/T2_counts.csv").set_index("group").loc["G1"]
for lab, o, k in (("tied tickets", 139987, "n"), ("tied tickets with a resolved time and usable (counted below)", int(t4.loc["days", "count"]), "kept"), ("tied tickets with no resolved time", int(t2c["no_resolved_time"]), "no_resolved"),
                  ("median resolution, hours", float(t4.loc["hours", "median"]), "median_h"), ("median resolution, days", float(t4.loc["days", "median"]), "median_d"),
                  ("75th percentile, days", float(t4.loc["days", "p75"]), "p75_d"), ("90th percentile, days", float(t4.loc["days", "p90"]), "p90_d"),
                  ("share resolved within 1 day", float(t5["within_1d"]), "w1"), ("share resolved within 7 days", float(t5["within_7d"]), "w7"), ("share resolved within 30 days", float(t5["within_30d"]), "w30")):
    add(4, "resolution of tied tickets (resolved_at - opened_at)", lab, "value", o, dn[k], ds[k])

# ------------------------------------------------------------------ item 5 (issues in P)
spec = importlib.util.spec_from_file_location("issue_rules_eda", paths.get_root() / "docs/eda/issues/scripts/issue_rules.py")
IR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(IR)
tkex = np.array([pc_key(n, "tk") for n in ex["number"]], dtype=object)
e = ex[pd.Series(tkex).isin(set(Pn["tk"])).to_numpy()].copy()
e["tk"] = tkex[pd.Series(tkex).isin(set(Pn["tk"])).to_numpy()]
e = e.set_index("tk").reindex(Pn["tk"])
assert e["category"].notna().sum() + e["category"].isna().sum() == len(Pn) and e.index.is_unique
cat, sub, ci = e["category"].fillna("").astype(str).reset_index(drop=True), e["subcategory"].fillna("").astype(str).reset_index(drop=True), e["u_ci_class_name"].fillna("").astype(str).reset_index(drop=True)
title = e["short_description"].fillna("").astype(str).str.lower().reset_index(drop=True)
rules = IR.build(cat, sub, ci, title)
M = pd.DataFrame({r[0]: r[3].to_numpy() for r in rules})
fam = {r[0]: r[1] for r in rules}
targets, excluded = population.issues()
for i, nme in enumerate(targets):
    assert (M[nme].to_numpy() == Pn[f"t{i}"].to_numpy()).all(), f"issue flag differs from population: {nme}"
for i, nme in enumerate(excluded):
    if nme in M.columns:
        assert (M[nme].to_numpy() == Pn[f"x{i}"].to_numpy()).all(), f"excluded flag differs: {nme}"
t2 = pd.read_csv(E + "issues/T2_issue_table.csv")
t2f = pd.read_csv(E + "issues/T2f_overlap_summary.csv").set_index("item")["value"]


def issue_stats(mask):
    Mx = M[mask]
    n = len(Mx)
    cnt = Mx.sum()
    keep = cnt[cnt >= 50].sort_values(ascending=False)
    k = Mx[keep.index].sum(axis=1)
    nondev = [(i, int(keep[i])) for i in keep.index if fam[i] != "Hardware"][:4]
    return dict(n=n, issues=len(keep), multi=int((k >= 2).sum()), none=int((k == 0).sum()), nondev=nondev, keep=keep)


i_new, i_same = issue_stats(np.ones(len(Pn), bool)), issue_stats((pd.to_datetime(Pn["opened"]) <= OLD_LAST).to_numpy())
old_nondev = [(r.issue, int(r.tickets)) for r in t2.itertuples() if r.family != "Hardware"][:4]
add(5, "issues in P", "tickets in P", "tickets", 129987, i_new["n"], i_same["n"])
add(5, "issues in P", "issues with 50 or more tickets", "issues", len(t2), i_new["issues"], i_same["issues"])
add(5, "issues in P", "tickets fitting 2 or more issues", "tickets", int(t2f["tickets with 2 or more issues"]), i_new["multi"], i_same["multi"])
add(5, "issues in P", "share fitting 2 or more issues", "share", float(t2f["tickets with 2 or more issues"]) / 129987, i_new["multi"] / i_new["n"], i_same["multi"] / i_same["n"])
add(5, "issues in P", "tickets fitting no issue", "tickets", 14099, i_new["none"], i_same["none"])
add(5, "issues in P", "share fitting no issue", "share", 14099 / 129987, i_new["none"] / i_new["n"], i_same["none"] / i_same["n"])
for r in range(4):
    add(5, "4 largest non-device issues (family other than Hardware)", f"{r + 1}: {old_nondev[r][0]}", "tickets", old_nondev[r][1], dict(i_new["keep"]).get(old_nondev[r][0]), dict(i_same["keep"]).get(old_nondev[r][0]))
    add(5, "4 largest non-device issues, NEW ranking", f"{r + 1}: {i_new['nondev'][r][0]}", "tickets", None, i_new["nondev"][r][1], None)
extra = {"nondev_new": i_new["nondev"], "nondev_old": old_nondev}

# ------------------------------------------------------------------ item 6 (the 8 issues, W05-W43)
tcols = [f"t{i}" for i in range(8)]
xcols = [f"x{i}" for i in range(7)]


def issue_table(P, cut=None):
    P = P.copy()
    P["opened"] = pd.to_datetime(P["opened"])
    iso = P["opened"].dt.isocalendar()
    P = P[(iso["year"] == 2026) & iso["week"].between(5, 43)]
    if cut is not None:
        P = P[P["opened"] <= cut]
    P = P[P["any_target"]].reset_index(drop=True)
    order = ME.train_order(P)
    pos = {i: n for n, i in enumerate(order)}
    prim = np.array([min(np.flatnonzero(r), key=lambda i: pos[i]) for r in P[tcols].to_numpy(bool)])
    out = {}
    for i in range(8):
        m = P[f"t{i}"].to_numpy(bool)
        out[i] = dict(every=int(m.sum()), once=int((prim == i).sum()), pcs=int(P.loc[m, "pc"].nunique()), median_h=float(P.loc[m, "res_hours"].median()), no_time=int(P.loc[m, "res_hours"].isna().sum()))
    return out, P, order


i6n, P6n, ord_n = issue_table(Pn)
i6s, _, _ = issue_table(Pn, OLD_LAST)
i6o, P6o, ord_o = issue_table(Po)
for i, nme in enumerate(targets):
    for lab, key in (("tickets (under every issue they fit)", "every"), ("tickets counted once (first issue in training-block order)", "once"), ("distinct PCs", "pcs"), ("median hours to resolve", "median_h"), ("tickets with no usable resolved time", "no_time")):
        add(6, "the 8 issues, W05-W43", nme, lab, i6o[i][key], i6n[i][key], i6s[i][key])
add(6, "the 8 issues, W05-W43", "TOTAL", "tickets in any of the 8 (each once)", len(P6o), len(P6n), int(len(issue_table(Pn, OLD_LAST)[1])))
add(6, "the 8 issues, W05-W43", "TOTAL", "tickets with no usable resolved time", int(P6o["res_hours"].isna().sum()), int(P6n["res_hours"].isna().sum()), None)
add(6, "the 8 issues, W05-W43", "TOTAL", "median hours to resolve, all 8", float(P6o["res_hours"].median()), float(P6n["res_hours"].median()), float(issue_table(Pn, OLD_LAST)[1]["res_hours"].median()))


def left_out(P, cut=None):
    P = P.copy()
    P["opened"] = pd.to_datetime(P["opened"])
    iso = P["opened"].dt.isocalendar()
    P = P[(iso["year"] == 2026) & iso["week"].between(5, 43)]
    if cut is not None:
        P = P[P["opened"] <= cut]
    return {j: dict(n=int(P[f"x{j}"].sum()), pcs=int(P.loc[P[f"x{j}"], "pc"].nunique()), med=float(P.loc[P[f"x{j}"], "res_hours"].median())) for j in range(7)}


lo_n, lo_s, lo_o = left_out(Pn), left_out(Pn, OLD_LAST), left_out(Po)
for j, nme in enumerate(excluded):
    add(6, "the 7 left-out device issues, W05-W43", nme, "tickets (under every issue they fit)", lo_o[j]["n"], lo_n[j]["n"], lo_s[j]["n"])
    add(6, "the 7 left-out device issues, W05-W43", nme, "distinct PCs", lo_o[j]["pcs"], lo_n[j]["pcs"], lo_s[j]["pcs"])
    add(6, "the 7 left-out device issues, W05-W43", nme, "median hours to resolve", lo_o[j]["med"], lo_n[j]["med"], lo_s[j]["med"])
extra.update(order_new=[targets[i] for i in ord_n], order_old=[targets[i] for i in ord_o])

# ------------------------------------------------------------------ items 7 and 8 (blocks)
old_rt = pd.read_csv(BL + "ISSUE_B_REPORT_TABLES.csv")
old_rt = old_rt[old_rt["table"] == "table1"]
ref_rt = pd.read_csv(BL + "ISSUE_B_REPORT_TABLES_refresh.csv")
ref_rt = ref_rt[ref_rt["table"] == "table1"]
old_tb = pd.read_csv(BL + "ISSUE_B_TIME_BANDS.csv")
old_tb = old_tb[(old_tb["table"] == "table1") & old_tb["issue"].isna()]


def block_frame(P):
    P = P[P["any_target"]].reset_index(drop=True).copy()
    P["opened"] = pd.to_datetime(P["opened"])
    P["day"] = P["opened"].dt.normalize()
    P["sat"] = ME.saturday_on_or_before(P["day"])
    P["block"] = TH.block_of_week(TH.sat_week(P["sat"]))
    P.loc[P["sat"] < FR.ref_day(22), "block"] = "before W22"
    P.loc[P["sat"] > FR.ref_day(43), "block"] = "after W43"
    return P


PB = block_frame(Pn)
order = ME.train_order(Pn[Pn["any_target"]])
pos = {i: n for n, i in enumerate(order)}
prim = np.array([min(np.flatnonzero(r), key=lambda i: pos[i]) for r in PB[tcols].to_numpy(bool)])
PB["ready"] = RT_.readiness_all(PB)
rows_v = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet", columns=["pc_key", "ref_day"])
have = set(zip(rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"])))
PB["has_row"] = [(p, pd.Timestamp(s)) in have for p, s in zip(PB["pc"], PB["sat"])]
H = PB["res_hours"].to_numpy(float)
OLDMAP = {"tickets": "tickets", "no resolved time": "no resolved time", "scorable": "scorable", "not scorable: not a Windows registry PC": "not scorable: not a Windows registry PC",
          "not scorable: under 7 days of readings": "not scorable: under 7 days of readings", "total hours": "total hours", "median h per ticket": "median h per ticket",
          "tickets open over 7 days": "tickets open over 7 days", "hours of those": "hours of those"}


def oldv(rt, block, issue, metric):
    x = rt[(rt["block"] == block) & (rt["issue"] == issue) & (rt["metric"] == metric)]["value"]
    return float(x.iloc[0]) if len(x) else None


def blockstats(m, ready):
    hh = H[m]
    ok = ~np.isnan(hh)
    x = hh[ok]
    o = x > 168
    return {"tickets": int(m.sum()), "no resolved time": int((~ok).sum()), "scorable": int((m & (ready == "scorable")).sum()), "not scorable: not a Windows registry PC": int((m & (ready == "not a Windows registry PC")).sum()),
            "not scorable: under 7 days of readings": int((m & (ready == "under 7 days of readings")).sum()), "total hours": float(x.sum()), "median h per ticket": float(np.median(x)) if len(x) else np.nan,
            "tickets open over 7 days": int(o.sum()), "hours of those": float(x[o].sum())}


ready = PB["ready"].to_numpy()
chk = []
for block in TH.BLOCKS:
    bm = (PB["block"] == block).to_numpy()
    for i in [-1] + list(range(8)):
        m = bm & ((prim == i) if i >= 0 else True)
        s = blockstats(m, ready)
        issue = targets[i] if i >= 0 else "TOTAL"
        sm = m & (PB["opened"] <= OLD_LAST).to_numpy()
        ss = blockstats(sm, ready)
        for met, v in s.items():
            add(7, "blocks (Saturday windows, each ticket once): " + block, issue, met, oldv(old_rt, block, issue, met), v, ss[met])
            rv = oldv(ref_rt, block, issue, met)
            if met not in ("scorable",) and rv is not None:
                chk.append(abs(float(v) - rv) < 1e-6 if v == v else rv != rv)
        if block == "validation W32-W36":
            vs = int((m & (ready == "scorable") & PB["has_row"].to_numpy()).sum())
            add(7, "blocks (Saturday windows, each ticket once): " + block, issue, "scorable AND a saved round 1 row (the refresh report's 'scorable')", oldv(old_rt, block, issue, "scorable"), vs, None)
# W44 so far, by calendar week of opening
w44 = (PB["opened"].dt.isocalendar()["week"] == 44).to_numpy()
for i in [-1] + list(range(8)):
    m = w44 & ((prim == i) if i >= 0 else True)
    s = blockstats(m, ready)
    for met in ("tickets", "no resolved time", "total hours", "median h per ticket", "tickets open over 7 days", "hours of those"):
        add(7, "W44 so far (tickets opened 26-28 Oct; also inside the W43 Saturday window)", targets[i] if i >= 0 else "TOTAL", met, None, s[met], None)
extra["block_check_vs_refresh_csv_equal"] = [int(sum(chk)), len(chk)]
# item 8
BANDS = TB.BAND_NAMES
bandN = TB.band_of(H)
for block in TH.BLOCKS:
    bm = (PB["block"] == block).to_numpy()
    sm = bm & (PB["opened"] <= OLD_LAST).to_numpy()
    T, Ts = TB.band_rows(H, bandN, bm), TB.band_rows(H, bandN, sm)
    for r, rs_ in zip(T.itertuples(index=False), Ts.itertuples(index=False)):
        for col, ix, mname in (("tickets", 1, "tickets"), ("total hours", 3, "total_hours")):
            x = old_tb[(old_tb["block"] == block) & (old_tb["band"] == r[0]) & (old_tb["metric"] == mname)]["value"]
            add(8, "time bands: " + block, r[0], col, float(x.iloc[0]) if len(x) else None, r[ix], rs_[ix])
bw = bandN
mW = w44
T = TB.band_rows(H, bw, mW)
for r in T.itertuples(index=False):
    add(8, "time bands: W44 so far (opened 26-28 Oct)", r[0], "tickets", None, r[1], None)
    add(8, "time bands: W44 so far (opened 26-28 Oct)", r[0], "total hours", None, r[3], None)

df = pd.DataFrame(ROWS)
df.to_csv(os.path.join(SCR, "items_1_8.csv"), index=False)
json.dump(extra, open(os.path.join(SCR, "items_1_8_extra.json"), "w"), indent=1, default=str)
# gained/lost P tickets by week against the old population (counts only)
po, pn = Po.set_index("tk"), Pn.set_index("tk")
cmp_ = []
for w in range(5, 45):
    a = set(Po.loc[pd.to_datetime(Po["opened"]).dt.isocalendar()["week"] == w, "tk"])
    b = set(Pn.loc[pd.to_datetime(Pn["opened"]).dt.isocalendar()["week"] == w, "tk"])
    cmp_.append(dict(week=w, old=len(a), new=len(b), only_old=len(a - b), only_new=len(b - a)))
pd.DataFrame(cmp_).to_csv(os.path.join(SCR, "P_gained_lost_by_week.csv"), index=False)
print(len(df), "rows;", extra["block_check_vs_refresh_csv_equal"], "block cells equal to the step-10g refresh report")
