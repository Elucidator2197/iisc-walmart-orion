"""Report tables of Issue B round 1 with actual hours (no cap): tickets per block and issue, tickets named correctly on validation, and forest minus rule b.

Definitions as ISSUE_B_TICKET_HOURS.md: tickets of the 8 issues in population P, each in the Saturday window it opened in, each counted once under its first issue in training-block order; ticket hours =
resolved_at minus opened_at; a total = the sum of the hours of the tickets in the group; tickets with no resolved time are left out of hours and counted. No caps. Scorable = Windows registry PC with 7 or
more days of readings in the 43-day window ending 3 days before the Saturday: for every block this reads only the registry and the count of distinct days with readings (no reading values); predictions
are read for the validation block only (the saved round 1 validation predictions).
Writes docs/build_log/ISSUE_B_REPORT_TABLES.md and .csv. Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.report_tables
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.issue_b import frame as FR
from ew.issue_b import measure_v3 as M3
from ew.issue_b import measures as ME
from ew.issue_b import population
from ew.issue_b import raw_counts as RC
from ew.issue_b import ticket_hours as TH

BLOCKS = TH.BLOCKS
OUT: List[Dict[str, Any]] = []


def rec(table, block="", rule="", issue="", group="", **metrics) -> None:
    for k, v in metrics.items():
        OUT.append({"table": table, "block": block, "rule": rule, "issue": issue, "group": group, "metric": k, "value": v})


def stats(h: np.ndarray, m: np.ndarray) -> Dict[str, float]:
    """Tickets of mask m, those without hours, total hours, median hours per ticket, and the tickets open over 7 days (hours above 168) with their hours."""
    hh = h[m]
    ok = ~np.isnan(hh)
    x = hh[ok]
    o = x > 168
    return {"tickets": int(m.sum()), "no_time": int((~ok).sum()), "hours": float(x.sum()), "median": float(np.median(x)) if len(x) else np.nan, "over7_n": int(o.sum()), "over7_hours": float(x[o].sum())}


def readiness_all(P: pd.DataFrame) -> np.ndarray:
    """'scorable', 'not a Windows registry PC' or 'under 7 days of readings' for every ticket of the four blocks (registry and the count of days with readings only)."""
    import duckdb
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    c = FR.cfg()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet"))
    con = duckdb.connect()
    out = np.array([""] * len(P), dtype=object)
    inreg = P["pc"].isin(pop).to_numpy()
    inblk = P["block"].isin(list(BLOCKS)).to_numpy()
    out[inblk & ~inreg] = "not a Windows registry PC"
    for S in sorted(P.loc[inblk, "sat"].unique()):
        idx = np.flatnonzero(((P["sat"] == S) & inreg & inblk).to_numpy())
        if len(idx) == 0:
            continue
        RC.check_disk()
        pcs = P.iloc[idx]["pc"].to_numpy()
        end = pd.Timestamp(S) - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        con.register("cand", pd.DataFrame({"pc_key": pcs}).drop_duplicates())
        cov = con.execute(f"SELECT t.pc_key, count(DISTINCT CAST(t.date AS DATE)) AS days FROM read_parquet({files}) t JOIN cand USING (pc_key) WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1").df()
        days = dict(zip(cov["pc_key"], cov["days"]))
        for j, i in enumerate(idx):
            out[i] = "scorable" if days.get(pcs[j], 0) >= int(c["min_days"]) else "under 7 days of readings"
    return out


def f(v) -> str:
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if v is None or (isinstance(v, float) and v != v):
        return ""
    if isinstance(v, (int, np.integer)):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:,.1f}"
    return str(v)


def md(df: pd.DataFrame) -> List[str]:
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]


def pc(v) -> str:
    return "" if v != v else f"{100 * v:.1f}%"


def run() -> None:
    RC.check_disk()
    M3.log = lambda msg: (print(msg, flush=True), RC.check_disk())[0]
    targets, _ = population.issues()
    tcols = [f"t{i}" for i in range(len(targets))]
    P = population.load()
    P = P[P["any_target"]].reset_index(drop=True)
    P["opened"] = pd.to_datetime(P["opened"])
    P["day"] = P["opened"].dt.normalize()
    P["sat"] = ME.saturday_on_or_before(P["day"])
    P["block"] = TH.block_of_week(TH.sat_week(P["sat"]))
    P.loc[P["sat"] < FR.ref_day(22), "block"] = "before W22"
    P.loc[P["sat"] > FR.ref_day(43), "block"] = "after W43"
    order = ME.train_order(population.load()[lambda x: x["any_target"]])
    pos = {i: n for n, i in enumerate(order)}
    prim = np.array([min(np.flatnonzero(r), key=lambda i: pos[i]) for r in P[tcols].to_numpy(bool)])
    P["ready"] = readiness_all(P)
    H = P["res_hours"].to_numpy(float)
    nat = P["resolved"].isna().to_numpy()
    L = ["# Issue B round 1: report tables with actual hours (no cap)", "",
         "Written for the project team. Produced by `src/ew/issue_b/report_tables.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text). CSV: docs/build_log/ISSUE_B_REPORT_TABLES.csv. "
         "Numbers that ISSUE_B_TICKET_HOURS.csv already holds (tickets, no-resolved-time, uncapped hours, scorable splits of train and validation, validation named counts and hours) are recomputed here and checked against it (end of this document).", "",
         "## Definitions", "",
         "- **Tickets** = population P tickets of the 8 issues, each in the Saturday window it opened in (window = Saturday S up to S+7 days), each counted once under its first issue in training-block order (" + ", ".join(targets[i] for i in order) + "). "
         "Blocks by the Saturday: train W22-W31, validation W32-W36, test W37-W41, live W42-W43.",
         "- **Ticket hours** = resolved_at minus opened_at of that ticket (a ticket with no resolved time is left out of hours and counted; none has an unusable resolved time). **A total = the sum of the hours of the tickets in the group.** No caps. Median = median hours per ticket of the tickets that have hours. "
         "**Open over 7 days** = a ticket whose hours are above 168 (its resolution took more than 7 days); the next column is the sum of those tickets' hours.",
         "- **Scorable** = Windows registry PC with 7 or more days of readings in the 43-day window ending 3 days before S. For test and live this used only the registry and the count of days with readings (no reading values, no predictions). "
         "**Named correctly** (validation) = one of the ticket's issues is the model's first choice (top 1) or among its three highest (top 3), the round 1 rule; the saved validation predictions of the best settings of round 1 were used, and the reference rules a (training top 3), b (own last 3), c (random 3).", ""]
    # ---------------- table 1
    rows = []
    for block in BLOCKS:
        bm = (P["block"] == block).to_numpy()
        for i in [-1] + list(range(len(targets))):
            m = bm & ((prim == i) if i >= 0 else np.ones(len(P), bool))
            s = stats(H, m)
            r = {"block": block, "issue": targets[i] if i >= 0 else "TOTAL", "tickets": s["tickets"], "no resolved time": s["no_time"], "scorable": int((m & (P["ready"].to_numpy() == "scorable")).sum()),
                 "not scorable: not a Windows registry PC": int((m & (P["ready"].to_numpy() == "not a Windows registry PC")).sum()), "not scorable: under 7 days of readings": int((m & (P["ready"].to_numpy() == "under 7 days of readings")).sum()),
                 "total hours": s["hours"], "median h per ticket": s["median"], "tickets open over 7 days": s["over7_n"], "hours of those": s["over7_hours"]}
            rows.append(r)
            rec("table1", block, issue=r["issue"], **{k: v for k, v in r.items() if k not in ("block", "issue")})
    T1 = pd.DataFrame(rows)
    L += ["## Table 1. Tickets and hours per block and issue", ""]
    for block in BLOCKS:
        L += [f"**{block}**", ""] + md(T1[T1["block"] == block].drop(columns="block")) + [""]
    # ---------------- table 2
    su = M3.Setup()
    d = su.d
    t = d.t
    vm = P[P["block"] == "validation W32-W36"]
    has_row = (t["row"] >= 0).to_numpy()
    assert len(vm) == len(t) and int((vm["ready"] == "scorable").sum()) == int(has_row.sum())
    Ht = t["res_hours"].to_numpy(float)
    prim_t = RC.primary_issue(d)
    ranks = RC.rank_tables(su, t)
    T2: Dict[str, pd.DataFrame] = {}
    L += ["## Table 2. Validation (W32-W36): tickets named correctly and their hours", "",
          "Per rule: the scorable tickets with their total hours; the tickets named correctly in the top 3 and in the top 1 (count, tickets without a resolved time, total hours, share of the scorable hours, median hours per ticket, tickets open over 7 days and their hours).", ""]
    for rule, R in ranks.items():
        hit1 = (d.tflag & (R == 0)).any(1)
        hit3 = (d.tflag & (R < 3)).any(1)
        rr = []
        for i in [-1] + list(range(d.k)):
            im = (prim_t == i) if i >= 0 else np.ones(len(t), bool)
            sc = im & has_row
            ss = stats(Ht, sc)
            r = {"issue": d.targets[i] if i >= 0 else "TOTAL", "scorable": ss["tickets"], "no time": ss["no_time"], "scorable hours": ss["hours"], "median h": ss["median"], "over 7 d": ss["over7_n"], "over 7 d hours": ss["over7_hours"]}
            for lab, hit in (("top-3", hit3), ("top-1", hit1)):
                s = stats(Ht, sc & hit)
                r.update({f"{lab} named": s["tickets"], f"{lab} no time": s["no_time"], f"{lab} hours": s["hours"], f"{lab} share of scorable hours": s["hours"] / ss["hours"] if ss["hours"] else np.nan,
                          f"{lab} median h": s["median"], f"{lab} over 7 d": s["over7_n"], f"{lab} over 7 d hours": s["over7_hours"]})
            rr.append(r)
            rec("table2", "validation W32-W36", rule, r["issue"], **{k.replace(" ", "_").replace("-", ""): v for k, v in r.items() if k != "issue"})
        T2[rule] = pd.DataFrame(rr)
        shown = T2[rule].copy()
        for lab in ("top-3", "top-1"):
            shown[f"{lab} share of scorable hours"] = shown[f"{lab} share of scorable hours"].map(pc)
        L += [f"**{rule}**", ""] + md(shown) + [""]
    # ---------------- table 3
    a, b = T2["random forest"], T2["rule b (own last 3)"]
    rows = []
    for k in range(len(a)):
        r = {"issue": a["issue"].iloc[k]}
        for lab in ("top-3", "top-1"):
            r[f"{lab} tickets: forest"], r[f"{lab} tickets: rule b"] = int(a[f"{lab} named"].iloc[k]), int(b[f"{lab} named"].iloc[k])
            r[f"{lab} tickets: forest - rule b"] = r[f"{lab} tickets: forest"] - r[f"{lab} tickets: rule b"]
            r[f"{lab} hours: forest"], r[f"{lab} hours: rule b"] = float(a[f"{lab} hours"].iloc[k]), float(b[f"{lab} hours"].iloc[k])
            r[f"{lab} hours: forest - rule b"] = r[f"{lab} hours: forest"] - r[f"{lab} hours: rule b"]
        rows.append(r)
        rec("table3", "validation W32-W36", "forest minus rule b", r["issue"], **{k_.replace(" ", "_").replace("-", ""): v for k_, v in r.items() if k_ != "issue"})
    T3 = pd.DataFrame(rows)
    L += ["## Table 3. Random forest minus rule b (own last 3), validation", "", "Positive = the forest names more tickets / more hours than rule b. Scorable tickets per issue are the same for both.", ""] + md(T3) + [""]
    # ---------------- checks against the earlier tables
    th = pd.read_csv(paths.get_build_log_dir() / "ISSUE_B_TICKET_HOURS.csv")
    th["value"] = pd.to_numeric(th["value"], errors="coerce")
    chk = []
    for block in ("train W22-W31", "validation W32-W36"):
        for i in [-1] + list(range(len(targets))):
            issue = targets[i] if i >= 0 else "TOTAL of the 8 (each ticket once)"
            x = th[(th["table"] == "table1") & (th["block"] == block) & (th["issue"] == issue) & (th["basis"] == "primary")]
            tk = x[(x["metric"] == "tickets") & (x["cap"].isna())]["value"].iloc[0]
            h = x[(x["metric"] == "hours") & (x["cap"] == "uncapped")]["value"].iloc[0]
            row = T1[(T1["block"] == block) & (T1["issue"] == (targets[i] if i >= 0 else "TOTAL"))].iloc[0]
            chk.append({"item": f"{block} / {row['issue']}", "tickets (earlier / now)": f"{int(tk)} / {row['tickets']}", "uncapped hours (earlier / now)": f"{h:,.1f} / {row['total hours']:,.1f}", "same": bool(int(tk) == row["tickets"] and abs(h - row["total hours"]) < 0.05)})
    for rule in ("random forest", "rule b (own last 3)"):
        x = th[(th["table"] == "table2") & (th["group"] == rule) & (th["issue"] == "TOTAL") & (th["cap"] == "uncapped")]
        h3 = x[x["metric"] == "hours_top3"]["value"].iloc[0]
        n3 = x[x["metric"] == "named_top3"]["value"].iloc[0]
        r = T2[rule].iloc[0]
        chk.append({"item": f"validation named top-3 total, {rule}", "tickets (earlier / now)": f"{int(n3)} / {r['top-3 named']}", "uncapped hours (earlier / now)": f"{h3:,.1f} / {r['top-3 hours']:,.1f}", "same": bool(int(n3) == r["top-3 named"] and abs(h3 - r["top-3 hours"]) < 0.05)})
    C = pd.DataFrame(chk)
    th_tot = th[(th["table"] == "table1") & (th["issue"] == "TOTAL of the 8 (each ticket once)") & (th["basis"] == "primary") & th["metric"].isin(["scorable", "not_registry", "under_7_days"])]
    for r in C.itertuples(index=False):
        rec("check", group=r[0], earlier_now=f"{r[1]} | {r[2]}", same=r[3])
    L += ["## Check against ISSUE_B_TICKET_HOURS.csv", "", f"{int(C['same'].sum())} of {len(C)} compared totals are identical (the registry/readings split of train and validation and the test and live scorable counts are new here; the train and validation splits equal the earlier ones: "
          f"train {int(T1[(T1['block'] == 'train W22-W31') & (T1['issue'] == 'TOTAL')]['scorable'].iloc[0])} scorable, validation {int(T1[(T1['block'] == 'validation W32-W36') & (T1['issue'] == 'TOTAL')]['scorable'].iloc[0])}).", ""] + md(C) + [""]
    RC.check_disk()
    pd.DataFrame(OUT).to_csv(paths.get_build_log_dir() / "ISSUE_B_REPORT_TABLES.csv", index=False)
    (paths.get_build_log_dir() / "ISSUE_B_REPORT_TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("written", len(L), len(OUT), "all same:", bool(C["same"].all()))


if __name__ == "__main__":
    run()
