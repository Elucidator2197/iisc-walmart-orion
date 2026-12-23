"""allpc_headline_v1 (step 21i-H): the six headline tables of docs/build_log/ALLPC_HEADLINE_V1.md. READ ONLY: no model is fitted, nothing is pulled.
Reads: reports/allpc_compare_v1/part1_*.csv, c12_*.csv, c13_*.csv (already reported numbers); results/allpc_compare_v1/frame/base/{tickets,rows}.parquet (the 21i frame's labelled tickets);
results/allpc_compare_v1/vectors/<key>.npz (per-ticket hits of the current choice, seed 0); the scratch ticket table only to rebuild the opened time of the 21i tickets up to Fri 18 Sep.
The test weeks W38-W42 are used as a ticket COUNT only. Hours = resolved minus opened, uncapped; mean = total hours / tickets WITH a resolved time.
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/headline.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import yaml

import common2 as K

REP = ROOT / "reports" / "allpc_compare_v1"
FR = K.RES / "frame" / "base"
SPL = yaml.safe_load((ROOT / "configs" / "split_allpc.yaml").read_text())
ISSUES = list(yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())["issues"])
NI = len(ISSUES)
CHECKS = {"W28-W31": tuple(SPL["folds"]["fold1"]["check"]), "W32-W34": tuple(SPL["folds"]["fold2"]["check"]), "W35-W37": tuple(SPL["folds"]["fold3"]["check"])}
FOLD_OF = {"W28-W31": "fold1", "W32-W34": "fold2", "W35-W37": "fold3"}
SATURDAYS = {"fold1": 4, "fold2": 3, "fold3": 3}


# ---------------------------------------------------------------- formatting
def n0(x):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.0f}"


def n1(x):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.1f}"


def n2(x):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.2f}"


def pc(a, b):
    return "" if not b else f"{100.0 * a / b:.1f}%"


def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def mean_h(total, tickets, nores):
    k = tickets - nores
    return total / k if k > 0 else float("nan")


def wmedian(x, w):
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    ok = ~np.isnan(x) & (w > 0)
    if not ok.any():
        return float("nan")
    x, w = x[ok], w[ok]
    o = np.argsort(x, kind="mergesort")
    x, w = x[o], w[o]
    c = np.cumsum(w)
    return float(x[min(np.searchsorted(c, 0.5 * c[-1]), len(x) - 1)])


def hours_stats(h, w=None):
    """(tickets, tickets without a resolved time, total hours, mean, median) of hours h, optionally weighted by w (a caught fraction)."""
    h = np.asarray(h, float)
    w = np.ones(len(h)) if w is None else np.asarray(w, float)
    t = float(w.sum())
    res = ~np.isnan(h)
    nor = float(w[~res].sum())
    tot = float((w[res] * h[res]).sum())
    return t, nor, tot, mean_h(tot, t, nor), wmedian(h, w)


# ---------------------------------------------------------------- tables 1-3 from the reported part-1 tables
def table1():
    f = pd.read_csv(REP / "part1_table1_funnel.csv")
    f = f[f["block"] == "whole period"].set_index("step")
    kinds = pd.read_csv(REP / "part1_table2_p_by_kind.csv")
    kinds = kinds[kinds["block"] == "whole period"].set_index("kind")
    # distinct PCs with a ticket, tickets up to W37 only (the test weeks are not opened)
    p = pd.read_parquet(K.DATA / "tickets_p.parquet", columns=["pc", "bulk_closed", "alert_week"])
    p = p[p["alert_week"] <= 37]
    pcs_e, pcs_f = p["pc"].nunique(), p.loc[~p["bulk_closed"], "pc"].nunique()
    link = pd.read_csv(REP / "s0_link_agreement.csv")
    link = link[link["ptype"] == "ALL PCs"].set_index("rule")["pcs"].to_dict()
    names = {"a. all tickets": "All tickets", "b. tied to a PC (full name, serial, text name)": "Tied to one PC (full name, serial, text name)", "c. conflicting links removed": "Conflicting links out",
             "d. the PC has readings before the ticket": "The PC has readings before the ticket", "e. PCs in use (Windows, Mac, VM; retired and unknown out)": "PCs in use (Windows, Mac, VM)",
             "f. bulk-closed Freezing tickets out = P": "Bulk-closed Freezing tickets out = **P**"}
    pcs = {"e. PCs in use (Windows, Mac, VM; retired and unknown out)": n0(pcs_e), "f. bulk-closed Freezing tickets out = P": n0(pcs_f)}
    rows = []
    for st, lab in names.items():
        r = f.loc[st]
        rows.append([lab, n0(r["tickets"]), pcs.get(st, "not kept"), n0(r["hours"]), n2(mean_h(r["hours"], r["tickets"], r["no_resolved_time"])), n2(r["median_hours"]), n0(r["no_resolved_time"])])
    t1a = md(["step", "tickets", "PCs", "total hours", "mean hours", "median hours (half resolved within)", "no resolved time"], rows)

    def krow(label, ks, median_ok):
        d = kinds.loc[ks]
        tk, nr, hr = d["tickets"].sum(), d["no_resolved_time"].sum(), d["hours"].sum()
        med = n2(d["median_hours"].iloc[0]) if median_ok else "see note"
        return [label, n0(tk), n0(hr), n2(mean_h(hr, tk, nr)), med, n0(nr)]
    k11 = "the 11 issues"
    kl = "left-out device issues (4)"
    ko = "other hardware rules only"
    rows2 = [krow("**P** (as above)", list(kinds.index), False),
             krow("Not about the PC itself (other rules only)", ["other rules only (not about the PC)"], True),
             krow("Fit no issue", ["fits no issue"], True),
             krow("Device or hardware issues (the next two rows added)", [k11, kl, ko], False),
             krow("&nbsp;&nbsp;The 11 issues", [k11], True),
             krow("&nbsp;&nbsp;Device issues we leave out (the next two lines added)", [kl, ko], False),
             krow("&nbsp;&nbsp;&nbsp;&nbsp;of which: the 4 left-out device issues", [kl], True),
             krow("&nbsp;&nbsp;&nbsp;&nbsp;of which: other hardware rules only", [ko], True)]
    allp = kinds.loc["all P tickets"]
    rows2[0] = ["**P** (as above)", n0(allp["tickets"]), n0(allp["hours"]), n2(mean_h(allp["hours"], allp["tickets"], allp["no_resolved_time"])), n2(allp["median_hours"]), n0(allp["no_resolved_time"])]
    t1b = md(["P split", "tickets", "total hours", "mean hours", "median hours (half resolved within)", "no resolved time"], rows2)
    chk = (kinds.loc[["other rules only (not about the PC)", "fits no issue", k11, kl, ko], "tickets"].sum(), allp["tickets"])
    note = (f"Check: 69,442 + 13,326 + 17,099 + 8,945 + 10,659 = {chk[0]:,.0f} = P ({chk[1]:,.0f}). PCs: distinct PCs with a ticket opened up to W37 (the test weeks are not opened); the PC count of the first three steps was not kept "
            f"(the link step keeps ticket rows of PCs in use only); for reference the largest single link rule ties tickets of {max(link.values()):,.0f} PCs (full name {link['full name']:,.0f}, serial {link['serial']:,.0f}, text name {link['text name']:,.0f}). "
            "Note on medians: the median of a union is not the median of its parts, and the whole-period median of the two combined rows would need the resolved times of the test weeks W38-W42, which this job does not open; the medians of their parts are shown.")
    return t1a, t1b, note


def table2():
    t = pd.read_csv(REP / "part1_table3_per_issue_each_once.csv")
    t = t[t["block"] == "whole period"].set_index("issue")
    rows = []
    for i in ISSUES + ["TOTAL the 11"]:
        r = t.loc[i]
        rows.append([("**" + i + "**") if i.startswith("TOTAL") else i, n0(r["tickets"]), n0(r["hours"]), n2(mean_h(r["hours"], r["tickets"], r["no_resolved_time"])), n2(r["median_hours"]), n0(r["no_resolved_time"])])
    return md(["issue (each ticket once, owner's order)", "tickets", "total hours", "mean hours", "median hours (half resolved within)", "no resolved time"], rows)


def table3():
    t = pd.read_csv(REP / "part1_table3_per_issue_each_once.csv")
    t = t[t["issue"] == "TOTAL the 11"].set_index("block")
    order = [("W05-W21 (history)", "history W05-W21"), ("W22-W27 (learning only)", "fold 1 train W22-W27"), ("W28-W31 (check 1)", "fold 1 check W28-W31"), ("W32-W34 (check 2)", "fold 2 check W32-W34"),
             ("W35-W37 (check 3)", "fold 3 check W35-W37"), ("W43+ (dropped)", "dropped W43+")]
    rows, tot_t, tot_h, tot_n = [], 0, 0.0, 0
    for lab, blk in order:
        r = t.loc[blk]
        rows.append([lab, n0(r["tickets"]), n0(r["hours"]), n2(mean_h(r["hours"], r["tickets"], r["no_resolved_time"])), n2(r["median_hours"]), n0(r["no_resolved_time"])])
        tot_t += r["tickets"]; tot_h += r["hours"]; tot_n += r["no_resolved_time"]
    dev = t.loc["development W22-W37"]
    rows.insert(5, ["*Development total W22-W37 (= W22-W27 + the three checks; a subtotal, not added again)*", n0(dev["tickets"]), n0(dev["hours"]), n2(mean_h(dev["hours"], dev["tickets"], dev["no_resolved_time"])), n2(dev["median_hours"]), n0(dev["no_resolved_time"])])
    test = t.loc["test W38-W42 (counts only)"]
    rows.append(["W38-W42 (final test, **tickets only**)", n0(test["tickets"]), "not read", "not read", "not read", "not read"])
    total_t = tot_t + test["tickets"]
    rows.append(["**All blocks added** (tickets) / all blocks except the test (hours)", f"**{total_t:,.0f}**", n0(tot_h), n2(mean_h(tot_h, tot_t, tot_n)), "", n0(tot_n)])
    return md(["block (alert weeks, Saturday to Friday)", "tickets", "total hours", "mean hours", "median hours (half resolved within)", "no resolved time"], rows), total_t, dev["tickets"]


# ---------------------------------------------------------------- tables 4-6 from the saved per-ticket hits of the current choice
def load_checks():
    tick = pd.read_parquet(FR / "tickets.parquet")
    rows = pd.read_parquet(FR / "rows.parquet", columns=["wk", "rank", "n_case_st"])
    # opened time of the tickets (same order as the frame builder: tickets of the 11 issues, kept weeks 22-37); only tickets opened up to Fri 18 Sep are used
    t = pd.read_parquet(K.DATA / "tickets_p.parquet", columns=["pc", "opened", "bulk_closed"] + [f"t{i}" for i in range(NI)])
    t = t[~t["bulk_closed"]].reset_index(drop=True)
    t = t[pd.to_datetime(t["opened"]) < pd.Timestamp("2026-09-19")].reset_index(drop=True)
    T = np.column_stack([t[f"t{i}"].to_numpy() for i in range(NI)])
    tm = t[T.any(1)].reset_index(drop=True)
    day = pd.to_datetime(tm["opened"]).dt.normalize()
    Sd = day - pd.to_timedelta((day.dt.dayofweek + 2) % 7, unit="D")
    wk = Sd.dt.isocalendar().week.astype(int)
    keep = ((wk >= 22) & (wk <= 37)).to_numpy()
    opened = pd.to_datetime(tm.loc[keep, "opened"]).reset_index(drop=True)
    assert len(opened) == len(tick) and (tm.loc[keep, "pc"].to_numpy() == tick["pc"].to_numpy()).all(), "ticket alignment"
    tick = tick.assign(opened=opened)
    sc = [json.loads(l) for l in (K.RES / "scores" / "C00_ref.jsonl").read_text().splitlines()]
    out = {}
    for lab, (lo, hi) in CHECKS.items():
        fold = FOLD_OF[lab]
        rec = [r for r in sc if r["cand"] == "A4_current" and r["fold"] == fold and json.loads(r["params"]).get("seed") == 0][0]
        z = np.load(K.RES / "vectors" / f"{rec['key']}.npz")
        T = tick[(tick["wk"] >= lo) & (tick["wk"] <= hi)].reset_index(drop=True)
        assert len(T) == len(z["h3"]), (lab, len(T), len(z["h3"]))
        ck = ((rows["wk"] >= lo) & (rows["wk"] <= hi) & ((rows["rank"] < 0) | (rows["rank"] < 50 * rows["n_case_st"]))).to_numpy()
        has = ((T["row"].to_numpy() >= 0) & ck[np.clip(T["row"].to_numpy(), 0, None)])
        assert int(has.sum()) == int(rec["scorable"]), (lab, int(has.sum()), rec["scorable"])
        assert abs(float(z["h3"].sum()) - rec["h3"]) < 0.5 and abs(float(z["c1"].sum()) - rec["c1"]) < 0.5
        flags = T[[f"t{i}" for i in range(NI)]].to_numpy().astype(bool)
        once = np.full(len(T), -1)
        for i in reversed(range(NI)):
            once[flags[:, i]] = i
        days = ((T["opened"] - pd.to_datetime(T["S"])).dt.total_seconds() / 86400.0).to_numpy()
        out[lab] = dict(T=T, has=has, once=once, hours=T["hours"].to_numpy(float), ptype=T["ptype"].to_numpy(), days=days, vec={k: z[k].astype(float) for k in z.files}, rec=rec)
    return out


def cat(ch, labs=None):
    labs = labs or list(ch)
    f = lambda k: np.concatenate([ch[l][k] for l in labs])
    return dict(has=f("has"), once=f("once"), hours=f("hours"), ptype=f("ptype"), days=f("days"), vec={m: np.concatenate([ch[l]["vec"][m] for l in labs]) for m in ("h3", "h1", "c025", "c1", "c5")})


def table4(ch):
    A = cat(ch)
    hdr = ["issue (each ticket once)", "tickets in the checks", "with a scored PC that Saturday", "correct in top 3", "% of scored", "correct at top 1", "% of scored"]
    rows = []
    for i in list(range(NI)) + [None]:
        m = (A["once"] >= 0) if i is None else (A["once"] == i)
        s = m & A["has"]
        h3, h1 = A["vec"]["h3"][s].sum(), A["vec"]["h1"][s].sum()
        lab = "**All 11**" if i is None else ISSUES[i]
        rows.append([lab, n0(m.sum()), n0(s.sum()), n0(h3), pc(h3, s.sum()), n0(h1), pc(h1, s.sum())])
    t4a = md(hdr, rows)
    hdr2 = ["issue", "scored tickets", "no resolved time", "total hours", "mean hours", "median hours", "correct (top 3): tickets", "their total hours", "their mean hours", "their median hours", "% of the hours"]
    rows = []
    for i in list(range(NI)) + [None]:
        m = ((A["once"] >= 0) if i is None else (A["once"] == i)) & A["has"]
        h = A["hours"][m]
        t, nor, tot, mn, md_ = hours_stats(h)
        c = m & (A["vec"]["h3"] >= 0.5)
        tc, _, totc, mnc, mdc = hours_stats(A["hours"][c])
        lab = "**All 11**" if i is None else ISSUES[i]
        rows.append([lab, n0(t), n0(nor), n0(tot), n2(mn), n2(md_), n0(tc), n0(totc), n2(mnc), n2(mdc), pc(totc, tot)])
    t4b = md(hdr2, rows)
    # per check
    rows, rows2 = [], []
    for lab, d in ch.items():
        s = d["has"] & (d["once"] >= 0)
        all_t = int((d["once"] >= 0).sum())
        h3, h1 = d["vec"]["h3"][s].sum(), d["vec"]["h1"][s].sum()
        t, nor, tot, mn, md_ = hours_stats(d["hours"][s])
        c = s & (d["vec"]["h3"] >= 0.5)
        tc, _, totc, mnc, mdc = hours_stats(d["hours"][c])
        rows.append([lab, n0(all_t), n0(s.sum()), n0(h3), pc(h3, s.sum()), n0(h1), pc(h1, s.sum())])
        rows2.append([lab, n0(t), n0(nor), n0(tot), n2(mn), n2(md_), n0(tc), n0(totc), n2(mnc), n2(mdc), pc(totc, tot)])
    allr = cat(ch)
    sT = allr["has"] & (allr["once"] >= 0)
    t4c = md(["check", "tickets", "scored", "correct in top 3", "% of scored", "correct at top 1", "% of scored"], rows)
    t4d = md(hdr2[:1] and ["check"] + hdr2[1:], rows2)
    # per issue per check
    rows = []
    for i in range(NI):
        r = [ISSUES[i]]
        for lab, d in ch.items():
            s = (d["once"] == i) & d["has"]
            r.append(f"{d['vec']['h3'][s].sum():,.0f} / {s.sum():,.0f} ({pc(d['vec']['h3'][s].sum(), s.sum())})")
        rows.append(r)
    t4e = md(["issue: correct in top 3 / scored (%)"] + list(ch), rows)
    n_all, n_sc = int((allr["once"] >= 0).sum()), int(sT.sum())
    return t4a, t4b, t4c, t4d, t4e, n_all, n_sc


def table5(ch):
    A = cat(ch)
    s = A["has"] & (A["once"] >= 0)
    n_sc = float(s.sum())
    cv = pd.read_csv(REP / "c13_list_curve_by_fold.csv")
    cv = cv[cv["list"].isin(["fleet list", "per-issue budgets"])]

    def alerts(lst, b):
        d = cv[(cv["list"] == lst) & (cv["budget_pct"] == b)].set_index("fold")["alerts_per_saturday"]
        return sum(d[f] * SATURDAYS[f] for f in d.index) / sum(SATURDAYS[f] for f in d.index)
    rows = []
    for lab, m, b in (("Fleet list 0.25%", "c025", 0.25), ("Fleet list 1%", "c1", 1.0), ("Fleet list 5%", "c5", 5.0)):
        v = A["vec"][m]
        w = np.where(s, v, 0.0)
        t, nor, tot, mn, md_ = hours_stats(A["hours"], w)
        rows.append([lab, n1(t), pc(t, n_sc), n0(tot), n2(mn), n2(md_), n1(nor), n0(alerts("fleet list", b)), n2(wmedian(A["days"], w))])
    pi = cv[(cv["list"] == "per-issue budgets") & (cv["budget_pct"] == 5.0)].set_index("fold")
    t_pi = pi["tickets_caught"].sum()
    h_pi = pi["hours_caught"].sum()
    rows.append(["Per-issue budgets, 5% in total", n1(t_pi), pc(t_pi, n_sc), n0(h_pi), "not kept", "not kept", "not kept", n0(alerts("per-issue budgets", 5.0)), "not kept"])
    t5 = md(["alert list", "tickets caught", "% of the tickets that could be caught", "total hours of the tickets caught", "mean hours", "median hours (half resolved within)", "caught without a resolved time",
             "alerts per Saturday", "median days of warning"], rows)
    # per check, fleet 1%
    rows = []
    for lab, d in ch.items():
        ss = d["has"] & (d["once"] >= 0)
        for m, nm in (("c025", "0.25%"), ("c1", "1%"), ("c5", "5%")):
            w = np.where(ss, d["vec"][m], 0.0)
            t, nor, tot, mn, md_ = hours_stats(d["hours"], w)
            f = FOLD_OF[lab]
            b = {"c025": 0.25, "c1": 1.0, "c5": 5.0}[m]
            a = cv[(cv["list"] == "fleet list") & (cv["budget_pct"] == b) & (cv["fold"] == f)]["alerts_per_saturday"].iloc[0]
            rows.append([lab, nm, n1(t), pc(t, ss.sum()), n0(tot), n2(mn), n2(md_), n0(a), n2(wmedian(d["days"], w))])
    t5b = md(["check", "fleet list", "tickets caught", "% of those that could be caught", "total hours", "mean hours", "median hours", "alerts per Saturday", "median days of warning"], rows)
    return t5, t5b, n_sc


def table6(ch):
    p = pd.read_csv(REP / "part1_table4_eleven_together_by_pc_type.csv")
    dev = p[(p["block"] == "development W22-W37")].set_index("ptype")
    A = cat(ch)
    rows = []
    for tp in ("Windows", "Mac", "VM", "ALL"):
        m = (A["once"] >= 0) if tp == "ALL" else ((A["ptype"] == tp) & (A["once"] >= 0))
        s = m & A["has"]
        h3 = A["vec"]["h3"][s].sum()
        c1 = A["vec"]["c1"][s].sum()
        r = dev.loc[tp]
        rows.append([("**All**" if tp == "ALL" else tp), n0(r["tickets"]), n0(r["hours"]), n2(mean_h(r["hours"], r["tickets"], r["no_resolved_time"])), n2(r["median_hours"]), n0(m.sum()), n0(s.sum()), n0(h3), pc(h3, s.sum()), n1(c1), pc(c1, s.sum())])
    return md(["PC type", "development tickets W22-W37", "total hours", "mean hours", "median hours", "tickets in the 3 checks", "scored", "correct in top 3", "% of scored", "caught at 1%", "% of scored"], rows)


def main():
    t1a, t1b, note1 = table1()
    t2 = table2()
    t3, total_t, dev_t = table3()
    ch = load_checks()
    t4a, t4b, t4c, t4d, t4e, n_all, n_sc = table4(ch)
    t5, t5b, n_sc5 = table5(ch)
    t6 = table6(ch)
    c12 = pd.read_csv(REP / "c12_cadence_by_fold.csv")
    c12 = c12[(c12["arm"] == "weekly Saturday list") & (c12["budget_pct_per_week"] == 1.0)].set_index("fold")["tickets"]
    per_fold = {lab: (int((d["has"] & (d["once"] >= 0)).sum())) for lab, d in ch.items()}
    c12rows = [[lab, n0(per_fold[lab]), n0(c12[FOLD_OF[lab]])] for lab in ch] + [["**All**", n0(sum(per_fold.values())), n0(c12.sum())]]
    t4f = md(["check", "scored tickets (tables 4 and 5)", "tickets used in C12"], c12rows)
    D = []
    D.append("# ALLPC_HEADLINE_V1: the six headline tables (step 21i-H, read only)\n")
    D.append("Written for the project owner. Company data only: no PC name, serial, user name, ticket number or ticket text. No model was fitted and nothing was pulled. **Hours** = resolved minus opened, uncapped; **mean** = total hours / tickets *with* a resolved time; **median** = half of the tickets were resolved within that many hours; the tickets without a resolved time are counted and have no hours. "
             "Blocks are alert weeks (Saturday to Friday). The final test W38-W42 is shown as a ticket count only; tables 1-3 take the whole-period figures from the already reported Part 1 tables (`reports/allpc_compare_v1/part1_*.csv`, `FUNNEL_AND_HOURS_ALLPC.md`), nothing of the test weeks was opened again. "
             "Tables 4-6 use the saved per-ticket results of the current choice (XGBoost step-16, inputs A4, seed 0) on the three rolling checks W28-W37; the script is `docs/build_log/ALLPC_COMPARE_V1_scripts/headline.py`.\n")
    D.append("## Table 1. The ticket funnel (whole period), and what P is made of\n")
    D.append(t1a + "\n")
    D.append(t1b + "\n")
    D.append(note1 + "\n")
    D.append("## Table 2. The 11 issues, whole period (each ticket once, in the owner's order)\n")
    D.append(t2 + "\n")
    D.append("## Table 3. The 11 issues by block\n")
    D.append(t3 + "\n")
    D.append(f"The rows W05-W21, W22-W27, the three checks, W43+ and the test add to {total_t:,.0f} tickets (development W22-W37 = {dev_t:,.0f} = W22-W27 + the three checks).\n")
    D.append("## Table 4. The current model on the three checks, per issue\n")
    D.append(f"**Tickets checked.** The three checks hold {n_all:,} tickets of the 11 issues (by alert week). **{n_sc:,}** of them had a scored PC on their alert Saturday (the PC had 7 or more reading days in the 43-day window ending the day before, and the PC-Saturday was in the check rows); only these can be correct or caught, and all percentages below are of these. "
             "'Correct in top 3' = an issue of the ticket is among the three highest chances of the PC's row on the Saturday of the ticket's week (issues the PC had open are not offered); 'top 1' = it is the single highest. "
             "**Limit:** the saved results hold one hit per ticket, not the score of each issue, so a ticket that fits several issues is counted under its first issue in the owner's order, and 'correct' means any of its issues was in the top 3 (the saved calibrated scores were deleted in the clean-up; refitting is not allowed in this job).\n")
    D.append("**4a. Counts**\n")
    D.append(t4a + "\n")
    D.append("**4b. Hours** (hours of the scored tickets, and of those that were correct in the top 3)\n")
    D.append(t4b + "\n")
    D.append("**4c. The same per check**\n")
    D.append(t4c + "\n")
    D.append("**4d. Hours per check**\n")
    D.append(t4d + "\n")
    D.append("**4e. Per issue and check:** correct in top 3 / scored (%)\n")
    D.append(t4e + "\n")
    D.append("**Why C12 used 3,061 tickets.** C12 compares a weekly list with daily lists at the same number of alerts per week. A daily list needs all 7 alert days before a ticket, so its tickets are those opened from 6 days after the first alert day of each check, up to the last alert day (Sat 12 Sep at the latest, because nothing after Fri 18 Sep is read). The first 6 days of every check and the last week of check 3 (13-18 Sep) are left out for all arms, so the arms are compared on the same tickets:\n")
    D.append(t4f + "\n")
    D.append("## Table 5. Early alerts (the weekly Saturday list), three checks together\n")
    D.append(f"'Tickets that could be caught' = the {n_sc5:,.0f} scored tickets of table 4. Tickets caught are summed over the folds; a PC exactly at the budget line counts as its fraction, so counts have a decimal. Hours and the median days use the same fractions as weights. "
             "**Median days of warning** = from the alert Saturday (start of the day) to the time the ticket was opened. Alerts per Saturday = flagged PCs (weighted to the whole fleet) per Saturday, averaged over the 10 check Saturdays. "
             "**Limit:** the per-issue-budget list was scored in step 21i from the fit that was deleted afterwards, so only its totals (tickets, hours, alerts) were kept, not its per-ticket results (no mean, median or days of warning).\n")
    D.append(t5 + "\n")
    D.append("**5b. Per check**\n")
    D.append(t5b + "\n")
    D.append("## Table 6. Development tickets by PC type\n")
    D.append("Development = W22-W37 (8,213 tickets); the first block W22-W27 is learning only, so the model's results (correct in top 3, caught at 1%) exist for the three checks W28-W37 only. Percentages are of the scored tickets of the checks.\n")
    D.append(t6 + "\n")
    (ROOT / "docs" / "build_log" / "ALLPC_HEADLINE_V1.md").write_text("\n".join(D), encoding="utf-8")
    K.log("ALLPC_HEADLINE_V1.md written")


if __name__ == "__main__":
    main()
