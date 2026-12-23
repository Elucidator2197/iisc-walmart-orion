"""Tickets and hours of Issue B per block and per issue, one definition for all blocks, and the reconciliation with T4_issue_counts_by_block.csv.

Tickets = population P tickets of the 8 issues. A ticket belongs to the block of the Saturday window it opens in (window = from Saturday S up to S+7 days; block of S: train W22-W31, validation W32-W36,
test W37-W41, live W42-W43). Each ticket is counted once under its first issue in training-block order (ew.issue_b.raw_counts.primary_issue); the by-issue version counts a two-issue ticket in both.
Hours = resolved_at minus opened_at; no resolved time (or an unusable one) = left out of hours and counted. Only the tickets table and the registry/readings coverage of the training and validation
weeks are used; no prediction, row or reading is read for W37 onward (test and live: ticket counts and hours only).
Writes docs/build_log/ISSUE_B_TICKET_HOURS.md and .csv. Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.ticket_hours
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

CAPS = RC.CAPS
BLOCKS = {"train W22-W31": (22, 31), "validation W32-W36": (32, 36), "test W37-W41": (37, 41), "live W42-W43": (42, 43)}
OUT: List[Dict[str, Any]] = []
MIN_TICKETS = 30


def rec(table, block="", issue="", basis="", group="", cap="", **metrics) -> None:
    """Append one long-table row per metric."""
    for k, v in metrics.items():
        OUT.append({"table": table, "block": block, "issue": issue, "basis": basis, "group": group, "cap": cap, "metric": k, "value": v})


def md(df: pd.DataFrame) -> List[str]:
    return RC.md(df)


def sat_week(s: pd.Series) -> pd.Series:
    """ISO week number of a Saturday."""
    return s.dt.isocalendar().week.astype(int)


def block_of_week(w: pd.Series) -> pd.Series:
    out = pd.Series("outside W22-W43", index=w.index, dtype=object)
    for name, (a, b) in BLOCKS.items():
        out[w.between(a, b)] = name
    return out


def readiness(P: pd.DataFrame) -> np.ndarray:
    """Per ticket: 'scorable', 'not a Windows registry PC', 'under 7 days of readings', or 'not computed' (test, live and tickets outside the blocks: readings are not read)."""
    import duckdb
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    c = FR.cfg()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet") if p.stem <= "2026-W36")
    con = duckdb.connect()
    out = np.array(["not computed"] * len(P), dtype=object)
    inreg = P["pc"].isin(pop).to_numpy()
    out[~inreg] = "not a Windows registry PC"
    for S in sorted(P.loc[P["block"].isin(["train W22-W31", "validation W32-W36"]), "sat"].unique()):
        idx = np.flatnonzero(((P["sat"] == S) & inreg & P["block"].isin(["train W22-W31", "validation W32-W36"])).to_numpy())
        if len(idx) == 0:
            continue
        pcs = P.iloc[idx]["pc"].to_numpy()
        end = pd.Timestamp(S) - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        con.register("cand", pd.DataFrame({"pc_key": pcs}).drop_duplicates())
        cov = con.execute(f"SELECT t.pc_key, count(DISTINCT CAST(t.date AS DATE)) AS days FROM read_parquet({files}) t JOIN cand USING (pc_key) WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1").df()
        days = dict(zip(cov["pc_key"], cov["days"]))
        for j, i in enumerate(idx):
            out[i] = "scorable" if days.get(pcs[j], 0) >= int(c["min_days"]) else "under 7 days of readings"
    return out


def block_table(P: pd.DataFrame, tcols: List[str], targets: List[str], prim: np.ndarray, basis: str) -> pd.DataFrame:
    """Table 1 rows for every block: 8 issues plus the total (each ticket once)."""
    H = P["res_hours"].to_numpy(float)
    nat = P["resolved"].isna().to_numpy()
    flags = P[tcols].to_numpy(bool)
    rows = []
    for block in BLOCKS:
        bm = (P["block"] == block).to_numpy()
        for i in list(range(len(targets))) + [-1]:
            im = (flags[:, i] if basis == "by_flag" else prim == i) if i >= 0 else np.ones(len(P), bool)
            m = bm & im
            issue = targets[i] if i >= 0 else "TOTAL of the 8 (each ticket once)"
            r = {"block": block, "issue": issue, "tickets": int(m.sum()), "no resolved time": int((m & nat).sum()), "resolved time unusable": int((m & ~nat & np.isnan(H)).sum())}
            for k_, lab in (("scorable", "scorable"), ("not a Windows registry PC", "not a Windows registry PC"), ("under 7 days of readings", "under 7 days of readings"), ("not computed", "readiness not computed")):
                r[lab] = int((m & (P["ready"].to_numpy() == k_)).sum())
            for cn, cap in CAPS:
                c = RC.cell(H, m, cap)
                r[f"hours, {cn}"] = c["hours"]
                rec("table1", block, issue, basis, cap=cn, tickets=c["tickets"], with_hours=c["with_hours"], no_hours=c["no_hours"], hours=c["hours"], median_hours=c["median"], p90_hours=c["p90"], over_24h=c["over_24h"], over_7d=c["over_7d"])
            c = RC.cell(H, m, np.inf)
            r.update({"median h": c["median"], "90th pct h": c["p90"], "over 24 h": c["over_24h"], "over 7 days": c["over_7d"], "flag (under 30)": r["tickets"] < MIN_TICKETS})
            rec("table1", block, issue, basis, tickets=r["tickets"], no_resolved_time=r["no resolved time"], resolved_unusable=r["resolved time unusable"], scorable=r["scorable"], not_registry=r["not a Windows registry PC"],
                under_7_days=r["under 7 days of readings"], readiness_not_computed=r["readiness not computed"], flag_under_30=r["flag (under 30)"])
            rows.append(r)
    return pd.DataFrame(rows)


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
    P["week"] = sat_week(P["sat"])
    P["block"] = block_of_week(P["week"])
    P.loc[P["sat"] < FR.ref_day(22), "block"] = "before W22"
    P.loc[P["sat"] > FR.ref_day(43), "block"] = "after W43"
    P["cal_week"] = P["opened"].dt.isocalendar().week.astype(int)
    P["cal_block"] = block_of_week(P["cal_week"])
    P.loc[P["opened"] < "2026-05-25", "cal_block"] = "before W22"
    P.loc[P["cal_week"] > 43, "cal_block"] = "after W43"
    train_order = ME.train_order(population.load()[lambda x: x["any_target"]])
    pos = {i: n for n, i in enumerate(train_order)}
    flags = P[tcols].to_numpy(bool)
    prim = np.array([min(np.flatnonzero(f), key=lambda i: pos[i]) for f in flags])
    P["ready"] = readiness(P)
    assert P["ready"].eq("scorable").sum() > 0
    L = ["# Issue B: tickets and hours per block and issue, one definition", "",
         "Written for the project team. Produced by `src/ew/issue_b/ticket_hours.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text). CSV with every cell: docs/build_log/ISSUE_B_TICKET_HOURS.csv.", "",
         "## Definition (the same for all blocks)", "",
         f"- **Tickets** = population P tickets of the 8 issues ({len(P):,} in all, opened {P['opened'].min().date()} to {P['opened'].max().date()}). **Block** = the block of the Saturday window the ticket opens in (window = from Saturday S up to S+7 days; S of W22 = {FR.ref_day(22).date()}, W31 = {FR.ref_day(31).date()}, W32 = {FR.ref_day(32).date()}, W36 = {FR.ref_day(36).date()}, W37 = {FR.ref_day(37).date()}, W41 = {FR.ref_day(41).date()}, W42 = {FR.ref_day(42).date()}, W43 = {FR.ref_day(43).date()}); "
         f"tickets opened before the W22 Saturday ({int((P['block'] == 'before W22').sum()):,}) or after the W43 window ({int((P['block'] == 'after W43').sum())}) are in no block. Train = W22-W31 (the purged W30-W31 windows are included here: this is a count of tickets, not a training set), validation W32-W36, test W37-W41, live W42-W43.",
         "- **Each ticket once** = counted under the first of its issues in training-block order (" + ", ".join(targets[i] for i in train_order) + "), as in ISSUE_B_RAW_COUNTS.md; the **by-issue version** counts a ticket that fits two or more issues in each of them (the rows then add up to more than the total).",
         "- **Hours** = resolved_at minus opened_at in hours; a ticket with no resolved time, or an unusable one (negative, opened before 2026 or resolved after 25 Oct 2026), is left out of hours (not counted as 0) and counted in its own columns. Caps: 7 days = 168 h, 2 days = 48 h, 1 day = 24 h. Median and 90th percentile are of the uncapped hours of the tickets that have hours.",
         "- **Scorable** = the PC is a Windows registry PC (registry population) and has 7 or more days of readings in the 43-day window ending 3 days before S. This is checked for the train and validation blocks; for test and live only the registry part is checked (no readings of W37 onward are read), so their 'scorable' cell is not computed and the registry-PC split is shown instead.", ""]
    # ---- table 1
    T1 = block_table(P, tcols, targets, prim, "primary")
    T1f = block_table(P, tcols, targets, prim, "by_flag")
    show = ["block", "issue", "tickets", "no resolved time", "resolved time unusable", "scorable", "not a Windows registry PC", "under 7 days of readings", "readiness not computed", "hours, uncapped", "hours, 7 days", "hours, 2 days", "hours, 1 day",
            "median h", "90th pct h", "over 24 h", "over 7 days", "flag (under 30)"]
    L += ["## Table 1. Tickets and hours per block and issue", "", "### 1a. Each ticket once (first issue in training-block order)", ""] + md(T1[show]) + ["", "### 1b. By issue (a two-issue ticket in both issues; the TOTAL row counts each ticket once)", ""] + md(T1f[show]) + [""]
    flagged = T1f[(T1f["flag (under 30)"]) & ~T1f["issue"].str.startswith("TOTAL")][["block", "issue", "tickets"]]
    flagged1 = T1[(T1["flag (under 30)"]) & ~T1["issue"].str.startswith("TOTAL")][["block", "issue", "tickets"]]
    L += ["**Flags (under 30 tickets).** By issue: " + (", ".join(f"{r.block} / {r.issue} ({r.tickets})" for r in flagged.itertuples()) or "none") + ". Each ticket once: " + (", ".join(f"{r.block} / {r.issue} ({r.tickets})" for r in flagged1.itertuples()) or "none") +
          ". No block total is under 30.", ""]
    # stale weeks
    wk = P[P["block"].isin(BLOCKS)].groupby("week").apply(lambda g: pd.Series({"Saturday": str(g["sat"].iloc[0].date()), "tickets": len(g), "no resolved time": int(g["resolved"].isna().sum()), "share with no resolved time": g["resolved"].isna().mean(),
                                                                              "median h": g["res_hours"].median(), "tickets over 24 h": int((g["res_hours"] > 24).sum()), "tickets over 7 days": int((g["res_hours"] > 168).sum())}), include_groups=False).reset_index()
    wk["week"] = wk["week"].map(lambda w: f"W{w:02d}")
    for r in wk.itertuples(index=False):
        rec("stale weeks", block=r.week, tickets=r.tickets, no_resolved=r[3], share_no_resolved=r[4], median_hours=r[5], over_24h=r[6], over_7d=r[7])
    w2 = wk.copy()
    w2["share with no resolved time"] = w2["share with no resolved time"].map(lambda v: f"{100 * v:.1f}%")
    L += ["### 1c. Stale resolution times: tickets by Saturday week", "", "The resolution times of **W36 and W37** are stale: the W36 and W37 ticket pulls were made before most of their tickets closed (the finding of ISSUE_B_EXPLAINED.md), so their hours are lower bounds and their share with no resolved time is high. "
          "The ISO weeks W36 and W37 are Mon 31 Aug - Sun 13 Sep, which in Saturday windows is the second half of window W35 (31 Aug - 4 Sep), the whole of window W36 (5-11 Sep) and the first two days of window W37 (12-13 Sep): "
          "window W36 shows it clearly (16.9% with no resolved time, no ticket over 7 days). The latest tickets (W42, 20.9% with no resolved time) are short of resolution times because they are recent: the last ticket in P opened on 24 Oct, so a ticket of W42 has had at most 2 weeks to close; hours of W36-W43 are right-censored. "
          "By Saturday window week:", ""] + md(w2) + [""]
    iso = P[P["cal_week"].between(32, 43)].groupby("cal_week").apply(lambda g: pd.Series({"first day": str(g["day"].min().date()), "tickets": len(g), "no resolved time": int(g["resolved"].isna().sum()), "share with no resolved time": f"{100 * g['resolved'].isna().mean():.1f}%",
                                                                                     "tickets over 7 days": int((g["res_hours"] > 168).sum()), "longest ticket h": float(g["res_hours"].max())}), include_groups=False).reset_index()
    iso["cal_week"] = iso["cal_week"].map(lambda w: f"ISO W{w:02d}")
    for r in iso.itertuples(index=False):
        rec("stale weeks", block=r[0], tickets=r[2], no_resolved=r[3], over_7d=r[5], longest_hours=r[6], basis="ISO calendar week")
    L += ["By ISO calendar week of opening (the weeks of the ticket files and of T4):", ""] + md(iso.rename(columns={"cal_week": "ISO week"})) + [""]
    # ---- table 2
    su = M3.Setup()
    d = su.d
    t = d.t
    t["H"] = t["res_hours"]
    prim_t = RC.primary_issue(d)
    has_row = (t["row"] >= 0).to_numpy()
    ranks = RC.rank_tables(su, t)
    reasons = RC.no_row_reasons(su, t)
    Hh = t["H"].to_numpy(float)
    vm = P[P["block"] == "validation W32-W36"]
    assert len(vm) == len(t) and int((vm["ready"] == "scorable").sum()) == int(has_row.sum()), (len(vm), len(t), int((vm["ready"] == "scorable").sum()), int(has_row.sum()))
    L += ["## Table 2. Validation (W32-W36): tickets named correctly and their hours", "",
          f"Tickets in the windows: {len(t):,}; **scorable (a model row exists): {int(has_row.sum()):,}**; gap **{int((~has_row).sum())}** = 1,787 - 1,345, by reason: **{int((reasons == 'not a Windows registry PC').sum())}** are on a PC that is not a Windows registry PC (virtual machine, Mac, retired or no profile in the registry) and **{int((reasons == 'under 7 days of readings').sum())}** are on a registry PC with under 7 days of readings in the 43-day window; "
          f"{int((reasons == 'other (in registry, 7+ days, no row)').sum())} other. Per issue:", ""]
    gp = []
    for i in list(range(d.k)) + [-1]:
        im = (prim_t == i) if i >= 0 else np.ones(len(t), bool)
        r = {"issue": d.targets[i] if i >= 0 else "TOTAL", "tickets": int(im.sum()), "scorable": int((im & has_row).sum()), "not scorable": int((im & ~has_row).sum()), "not a Windows registry PC": int((im & (reasons == "not a Windows registry PC")).sum()),
             "under 7 days of readings": int((im & (reasons == "under 7 days of readings")).sum()), "hours of the not scorable, uncapped": float(np.nansum(Hh[im & ~has_row])), "hours of the not scorable, 7 days": float(np.nansum(np.minimum(Hh[im & ~has_row], 168)))}
        gp.append(r)
        rec("table2", "validation W32-W36", r["issue"], "primary", group="gap by reason", **{k.replace(" ", "_"): v for k, v in r.items() if k != "issue"})
    L += md(pd.DataFrame(gp)) + [""]
    sumr = []
    for rule, R in ranks.items():
        hit1 = (d.tflag & (R == 0)).any(1)
        hit3 = (d.tflag & (R < 3)).any(1)
        rows = []
        for i in list(range(d.k)) + [-1]:
            im = (prim_t == i) if i >= 0 else np.ones(len(t), bool)
            sc = im & has_row
            r = {"issue": d.targets[i] if i >= 0 else "TOTAL", "scorable": int(sc.sum()), "named top-3": int((sc & hit3).sum()), "named top-1": int((sc & hit1).sum())}
            for cn, cap in CAPS:
                hs = RC.cell(Hh, sc, cap)["hours"]
                h3 = RC.cell(Hh, sc & hit3, cap)["hours"]
                h1 = RC.cell(Hh, sc & hit1, cap)["hours"]
                r[f"hours scorable, {cn}"], r[f"hours top-3, {cn}"], r[f"hours top-1, {cn}"] = hs, h3, h1
                r[f"share top-3, {cn}"], r[f"share top-1, {cn}"] = (h3 / hs if hs else np.nan), (h1 / hs if hs else np.nan)
                rec("table2", "validation W32-W36", r["issue"], "primary", group=rule, cap=cn, scorable=r["scorable"], named_top3=r["named top-3"], named_top1=r["named top-1"], hours_scorable=hs, hours_top3=h3, hours_top1=h1,
                    share_top3=r[f"share top-3, {cn}"], share_top1=r[f"share top-1, {cn}"])
            rows.append(r)
        R_ = pd.DataFrame(rows)
        sumr.append((rule, R_))
    for rule, R_ in sumr:
        full = R_.copy()
        fmt = lambda v: "" if v != v else f"{100 * v:.1f}%"
        show2 = pd.DataFrame({"issue": full["issue"], "scorable": full["scorable"], "named top-3": full["named top-3"], "named top-1": full["named top-1"],
                              "hours scorable, 7 days": full["hours scorable, 7 days"], "hours top-3, 7 days": full["hours top-3, 7 days"], "share": full["share top-3, 7 days"].map(fmt),
                              "hours top-1, 7 days": full["hours top-1, 7 days"], "share ": full["share top-1, 7 days"].map(fmt), "hours scorable, 1 day": full["hours scorable, 1 day"], "hours top-3, 1 day": full["hours top-3, 1 day"],
                              "share  ": full["share top-3, 1 day"].map(fmt), "hours top-1, 1 day": full["hours top-1, 1 day"], "share   ": full["share top-1, 1 day"].map(fmt)})
        L += [f"**{rule}** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)", ""] + md(show2) + [""]
    L += ["Totals under the four caps, every model and rule (hours of the 1,345 scorable tickets and of those named correctly):", ""]
    tt = []
    for rule, R_ in sumr:
        z = R_[R_["issue"] == "TOTAL"].iloc[0]
        for cn, _ in CAPS:
            tt.append({"rule": rule, "cap": cn, "scorable hours": z[f"hours scorable, {cn}"], "top-3 named: hours": z[f"hours top-3, {cn}"], "top-3 share": fmt(z[f"share top-3, {cn}"]), "top-1 named: hours": z[f"hours top-1, {cn}"], "top-1 share": fmt(z[f"share top-1, {cn}"])})
    L += md(pd.DataFrame(tt)) + [""]
    # ---- table 3 reconcile
    T4 = pd.read_csv("docs/eda/issues/T4_issue_counts_by_block.csv")
    L += ["## Table 3. Reconciliation with T4_issue_counts_by_block.csv", "",
          "T4 counts by the **ISO calendar week the ticket opened** (Monday to Sunday), this document by the **Saturday window** (Saturday to the next Friday). The population P (tickets tied to a PC with a prior reading, rule conflicts removed) and the 8 issue rules are the same; "
          "so the two differ only by which block a ticket is put in. A Saturday window W_k covers Saturday and Sunday of ISO week k and Monday-Friday of week k+1, so every block boundary moves by five days: "
          "the calendar block holds the Monday-Friday before its first Saturday and misses the Monday-Friday after its last Saturday.", ""]
    ct = pd.crosstab(P["cal_block"], P["block"])
    order = ["before W22"] + list(BLOCKS) + ["after W43", "outside W22-W43"]
    ct = ct.reindex(index=[o for o in order if o in ct.index], columns=[o for o in order if o in ct.columns], fill_value=0)
    ct2 = ct.reset_index().rename(columns={"cal_block": "calendar block (T4) \\ Saturday-window block (here)"})
    L += ["Tickets of the 8 issues, calendar block (rows, T4's rule) against window block (columns, this document):", ""] + md(ct2) + [""]
    rr = []
    for block in BLOCKS:
        t4 = T4[(T4["scope"] == block) & T4["issue"].str.startswith("TOTAL")].iloc[0]
        cal_m = (P["cal_block"] == block).to_numpy()
        win_m = (P["block"] == block).to_numpy()
        inn = win_m & ~cal_m
        out_ = cal_m & ~win_m
        Hh_ = P["res_hours"].to_numpy(float)
        r = {"block": block, "T4 tickets": int(t4["tickets"]), "rebuilt from P by ISO week": int(cal_m.sum()), "this document (Saturday windows)": int(win_m.sum()), "difference": int(win_m.sum() - t4["tickets"]),
             "in window, not in calendar block": int(inn.sum()), "in calendar block, not in window": int(out_.sum()), "T4 hours (usable)": float(t4["total_res_hours"]), "hours, this document": float(np.nansum(Hh_[win_m])),
             "hours of tickets moved in": float(np.nansum(Hh_[inn])), "hours of tickets moved out": float(np.nansum(Hh_[out_]))}
        r["hours difference"] = r["hours, this document"] - r["T4 hours (usable)"]
        rr.append(r)
        rec("table3", block, "TOTAL", "primary", **{k.replace(" ", "_"): v for k, v in r.items() if k != "block"})
    RR = pd.DataFrame(rr)
    L += md(RR) + ["", "'Rebuilt from P by ISO week' reproduces T4 exactly for every block, so every difference is a boundary effect: difference = tickets moved in - tickets moved out, and the hours difference = hours moved in - hours moved out.", ""]
    # boundary strips
    strips = []
    for name, (lo, hi, why) in {
            "Mon 25 May - Fri 29 May (Mon-Fri of W22)": ("2026-05-25", "2026-05-29", "T4 train (ISO W22), before the first Saturday window"),
            "Mon 3 Aug - Fri 7 Aug (Mon-Fri of W32)": ("2026-08-03", "2026-08-07", "T4 validation (ISO W32), but in the W31 Saturday window = train here"),
            "Mon 7 Sep - Fri 11 Sep (Mon-Fri of W37)": ("2026-09-07", "2026-09-11", "T4 test (ISO W37), but in the W36 Saturday window = validation here"),
            "Mon 12 Oct - Fri 16 Oct (Mon-Fri of W42)": ("2026-10-12", "2026-10-16", "T4 live (ISO W42), but in the W41 Saturday window = test here")}.items():
        m = ((P["day"] >= lo) & (P["day"] <= hi)).to_numpy()
        strips.append({"strip": name, "tickets": int(m.sum()), "hours (uncapped)": float(np.nansum(P.loc[m, "res_hours"])), "what happens": why})
    L += ["The four strips that move (Monday-Friday of the first ISO week of a block: T4 puts them in that block, the Saturday windows in the previous block):", ""] + md(pd.DataFrame(strips)) + [""]
    # live end
    mx = P["opened"].max()
    L += [f"**Live W42-W43.** The W43 window runs to 30 Oct, but the latest ticket in P opened {mx:%Y-%m-%d %H:%M}, so the live block is cut at the end of the pull: it holds Sat 17 Oct to {mx.date()} here and Mon 12 Oct to Sun 25 Oct in T4 (the {int(((P['cal_block'] == 'live W42-W43') & (P['block'] != 'live W42-W43')).sum())} tickets of Mon-Fri W42 are in the test block here); the W43 window holds only {int(((P['week'] == 43)).sum())} tickets (Saturday 24 Oct). "
          "**Test W37-W41** here = Sat 12 Sep to Fri 16 Oct. The **tickets before the first W22 window** (Mon-Fri 25-29 May) are T4 train but in no block here.", ""]
    # per issue reconcile (by flag)
    pr = []
    for block in BLOCKS:
        for i, issue in enumerate(targets):
            t4 = T4[(T4["scope"] == block) & (T4["issue"] == issue)].iloc[0]
            fl = P[tcols[i]].to_numpy(bool)
            win_m, cal_m = (P["block"] == block).to_numpy() & fl, (P["cal_block"] == block).to_numpy() & fl
            r = {"block": block, "issue": issue, "T4 (by issue)": int(t4["tickets"]), "rebuilt by ISO week": int(cal_m.sum()), "this document (by issue)": int(win_m.sum()), "difference": int(win_m.sum() - t4["tickets"]),
                 "moved in": int((win_m & ~cal_m).sum()), "moved out": int((cal_m & ~win_m).sum()), "T4 tickets without resolved time": int(t4["tickets_without_resolved_time"]), "no resolved time here": int((P["resolved"].isna().to_numpy() & win_m).sum())}
            pr.append(r)
            rec("table3", block, issue, "by_flag", **{k.replace(" ", "_"): v for k, v in r.items() if k not in ("block", "issue")})
    PR = pd.DataFrame(pr)
    L += ["Per issue (T4's issue rows count a two-issue ticket in each issue, so the comparison is with the by-issue version 1b):", ""] + md(PR) + [""]
    L += ["**Explanation of every difference.** (1) Saturday window against ISO calendar week: the five Monday-Friday days at each block boundary change block (strips above). (2) The first calendar week of train (ISO W22, Mon 25 May) starts five days before the first Saturday window, so its Monday-Friday tickets (312) are in no block here. "
          "(3) The live block ends where the ticket pull ends (24 Oct), so the W43 window is nearly empty. (4) Within a block the per-issue rows add up to more than the total in both documents because a ticket with two issues is in both; in 1a each such ticket is counted once under its first issue, so the 1a issue rows differ from T4's issue rows by the two-issue tickets (T4 TOTAL rows are each ticket once and compare directly). "
          "(5) T4's 'tickets without a resolved time' counts only an empty resolved_at, as here ('no resolved time'); an unusable resolved time (negative, outside 2026-01-01..2026-10-25) is a separate column here and joins T4's 'no usable resolution'. Nothing else differs: P, the issue rules and the hours rule are those of T4.", ""]
    RC.check_disk()
    pd.DataFrame(OUT).to_csv(paths.get_build_log_dir() / "ISSUE_B_TICKET_HOURS.csv", index=False)
    (paths.get_build_log_dir() / "ISSUE_B_TICKET_HOURS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("written", len(L), len(OUT))


if __name__ == "__main__":
    run()
