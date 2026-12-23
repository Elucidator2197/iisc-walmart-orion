"""Ticket time bands of Issue B: tickets and hours by band per block, per issue (validation), the tickets named correctly (validation) and the 20 longest validation tickets.

Same tickets, blocks and hours as ISSUE_B_REPORT_TABLES.md: population P tickets of the 8 issues in the Saturday window they opened in, each counted once under its first issue in training-block order,
hours = resolved_at minus opened_at, no cap; a ticket with no resolved time is its own band. Only the tickets table, the registry-free ticket fields and the saved validation predictions are used
(no readings; no prediction, row or reading from W37 onward). Writes docs/build_log/ISSUE_B_TIME_BANDS.md and .csv.
Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.time_bands
"""

from __future__ import annotations

import glob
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

BANDS = [("under 1 hour", 0, 1), ("1 to 8 hours", 1, 8), ("8 to 24 hours", 8, 24), ("1 to 3 days", 24, 72), ("3 to 7 days", 72, 168), ("7 to 30 days", 168, 720), ("over 30 days", 720, np.inf)]
NO_TIME = "no resolved time"
BAND_NAMES = [b[0] for b in BANDS] + [NO_TIME]
BLOCKS = TH.BLOCKS
OUT: List[Dict[str, Any]] = []


def rec(table, block="", rule="", issue="", band="", **metrics) -> None:
    for k, v in metrics.items():
        OUT.append({"table": table, "block": block, "rule": rule, "issue": issue, "band": band, "metric": k, "value": v})


def band_of(h: np.ndarray) -> np.ndarray:
    """Band name of every ticket (NaN hours = no resolved time)."""
    out = np.array([NO_TIME] * len(h), dtype=object)
    for name, lo, hi in BANDS:
        out[(h >= lo) & (h < hi)] = name
    return out


def band_rows(h: np.ndarray, band: np.ndarray, m: np.ndarray) -> pd.DataFrame:
    """One row per band for the tickets of mask m: tickets, share of tickets, total hours, share of hours (no-time tickets have no hours)."""
    n = int(m.sum())
    tot = float(np.nansum(h[m]))
    rows = []
    for b in BAND_NAMES:
        mm = m & (band == b)
        hs = float(np.nansum(h[mm]))
        rows.append({"band": b, "tickets": int(mm.sum()), "share of tickets": mm.sum() / n if n else np.nan, "total hours": hs, "share of hours": (hs / tot if tot else np.nan) if b != NO_TIME else np.nan})
    rows.append({"band": "TOTAL", "tickets": n, "share of tickets": 1.0 if n else np.nan, "total hours": tot, "share of hours": 1.0 if tot else np.nan})
    return pd.DataFrame(rows)


def fmt(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    for c in d.columns:
        if c.startswith("share"):
            d[c] = d[c].map(lambda v: "" if v != v else f"{100 * v:.1f}%")
    return d


def md(df: pd.DataFrame) -> List[str]:
    return RC.md(df) if False else ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(cell(v) for v in r) + " |" for r in df.itertuples(index=False)]


def cell(v) -> str:
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if v is None or (isinstance(v, float) and v != v):
        return ""
    if isinstance(v, (int, np.integer)):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:,.1f}"
    return str(v)


def group_day_counts() -> Dict[tuple, int]:
    """Tickets of the whole local ticket store resolved on each calendar day by each assignment group (resolved_at only; each ticket once)."""
    cnt: Dict[tuple, int] = {}
    seen: set = set()
    for f in sorted(glob.glob(str(paths.get_ticket_store() / "2026-W*.parquet"))):
        x = pd.read_parquet(f, columns=["number", "resolved_at", "assignment_group"])
        x = x[~x["number"].isin(seen)]
        seen.update(x["number"])
        day = pd.to_datetime(x["resolved_at"].replace("", None), errors="coerce").dt.normalize()
        g = pd.DataFrame({"day": day, "grp": x["assignment_group"].fillna("")})[day.notna().to_numpy()].value_counts()
        for k, v in g.items():
            cnt[k] = cnt.get(k, 0) + int(v)
    return cnt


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
    H = P["res_hours"].to_numpy(float)
    band = band_of(H)
    L = ["# Issue B: ticket time bands", "",
         "Written for the project team. Produced by `src/ew/issue_b/time_bands.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text; no reading or prediction from W37 onward). CSV: docs/build_log/ISSUE_B_TIME_BANDS.csv.", "",
         "## Definitions", "",
         "- Tickets, blocks and hours exactly as ISSUE_B_REPORT_TABLES.md: population P tickets of the 8 issues, each in the Saturday window it opened in (train W22-W31, validation W32-W36, test W37-W41, live W42-W43), each counted once under its first issue in training-block order (" + ", ".join(targets[i] for i in order) +
         "); hours = resolved_at minus opened_at of the ticket, no cap. A band total is the sum of the hours of its tickets.",
         "- Bands (hours h): under 1 hour (h < 1); 1 to 8 hours (1 <= h < 8); 8 to 24 hours (8 <= h < 24); 1 to 3 days (24 <= h < 72); 3 to 7 days (72 <= h < 168); 7 to 30 days (168 <= h < 720); over 30 days (h >= 720); **no resolved time** = its own row (counted in tickets, no hours). "
         "Share of tickets is of all tickets of the group including those with no resolved time; share of hours is of the total hours of the group.", ""]
    # ---------------- table 1
    L += ["## Table 1. Tickets and hours by time band, per block", ""]
    tot_by_block = {}
    for block in BLOCKS:
        m = (P["block"] == block).to_numpy()
        T = band_rows(H, band, m)
        tot_by_block[block] = (int(m.sum()), int((m & np.isnan(H)).sum()), float(np.nansum(H[m])))
        for r in T.itertuples(index=False):
            rec("table1", block, band=r[0], tickets=r[1], share_of_tickets=r[2], total_hours=r[3], share_of_hours=r[4])
        L += [f"**{block}**", ""] + md(fmt(T)) + [""]
    L += ["### 1b. Validation (W32-W36), per issue (each ticket once)", ""]
    vm = (P["block"] == "validation W32-W36").to_numpy()
    for i in range(len(targets)):
        T = band_rows(H, band, vm & (prim == i))
        for r in T.itertuples(index=False):
            rec("table1b", "validation W32-W36", issue=targets[i], band=r[0], tickets=r[1], share_of_tickets=r[2], total_hours=r[3], share_of_hours=r[4])
        L += [f"**{targets[i]}**", ""] + md(fmt(T)) + [""]
    # ---------------- table 2
    su = M3.Setup()
    d = su.d
    t = d.t
    has_row = (t["row"] >= 0).to_numpy()
    Ht = t["res_hours"].to_numpy(float)
    bt = band_of(Ht)
    assert len(t) == int(vm.sum()) and abs(np.nansum(Ht) - np.nansum(H[vm])) < 1e-6
    ranks = RC.rank_tables(su, t)
    L += ["## Table 2. Validation: the tickets named correctly, by time band", "", "Tickets whose issue the rule named correctly (one of the ticket's issues in the top 3, or the top 1) among the 1,345 scorable tickets; tickets and total hours per band; 'scorable' = all 1,345 for comparison.", ""]
    sel = {}
    for rule, key in (("random forest", "random forest"), ("rule b (own last 3)", "rule b (own last 3)")):
        R = ranks[key]
        sel[f"{rule}, top 3"] = has_row & (d.tflag & (R < 3)).any(1)
        sel[f"{rule}, top 1"] = has_row & (d.tflag & (R == 0)).any(1)
    base = band_rows(Ht, bt, has_row)
    out2 = pd.DataFrame({"band": base["band"], "scorable: tickets": base["tickets"], "scorable: hours": base["total hours"]})
    for name, m in sel.items():
        T = band_rows(Ht, bt, m)
        out2[f"{name}: tickets"], out2[f"{name}: hours"] = T["tickets"], T["total hours"]
        out2[f"{name}: share of its tickets"] = T["share of tickets"].map(lambda v: f"{100 * v:.1f}%")
        out2[f"{name}: share of scorable hours"] = [(h / b if b else np.nan) for h, b in zip(T["total hours"], base["total hours"])]
        out2[f"{name}: share of scorable hours"] = out2[f"{name}: share of scorable hours"].map(lambda v: "" if v != v else f"{100 * v:.1f}%")
        for r, bn, nr, hr in zip(range(len(T)), T["band"], T["tickets"], T["total hours"]):
            rec("table2", "validation W32-W36", rule=name, band=bn, tickets=nr, total_hours=hr, scorable_tickets=int(base["tickets"].iloc[r]), scorable_hours=float(base["total hours"].iloc[r]))
    for name in sel:
        cols = ["band", "scorable: tickets", "scorable: hours", f"{name}: tickets", f"{name}: hours", f"{name}: share of its tickets", f"{name}: share of scorable hours"]
        L += [f"**{name}**", ""] + md(out2[cols]) + [""]
    # ---------------- table 3
    cnt = group_day_counts()
    top = t.assign(H=Ht, prim=prim_t if False else RC.primary_issue(d)).sort_values("H", ascending=False).head(20).copy()
    X = M3.ticket_columns(set(top["tk"]), ["assignment_group"], first_week=32).set_index("tk")["assignment_group"]
    top["group"] = top["tk"].map(X).fillna("")
    top["res_day"] = pd.to_datetime(top["resolved"]).dt.normalize()
    top["same_day"] = [cnt.get((a, g), 0) for a, g in zip(top["res_day"], top["group"])]
    Rrf, Rb = ranks["random forest"], ranks["rule b (own last 3)"]
    rows = []
    for rk, (i, r) in enumerate(top.iterrows(), start=1):
        issues = [targets[j] for j in np.flatnonzero(d.tflag[i])]
        hit = lambda R: "no row (not scorable)" if not has_row[i] else ("yes" if (d.tflag[i] & (R[i] < 3)).any() else "no")
        rows.append({"rank": rk, "issue": " + ".join(issues), "opened": str(pd.Timestamp(r["opened"]).date()), "resolved": str(pd.Timestamp(r["resolved"]).date()), "hours": float(r["H"]), "days": float(r["H"]) / 24, "assignment group": r["group"],
                     "tickets of the group resolved that day": int(r["same_day"]), "10+ others the same day": bool(r["same_day"] - 1 >= 10), "forest named it (top 3)": hit(Rrf), "rule b named it (top 3)": hit(Rb)})
    T3 = pd.DataFrame(rows)
    for r in T3.itertuples(index=False):
        rec("table3", "validation W32-W36", issue=r[1], band=f"rank {r[0]}", opened=r[2], resolved=r[3], hours=r[4], group=r[6], same_day_group_tickets=r[7], ten_or_more_others=r[8], forest_top3=r[9], ruleb_top3=r[10])
    n10 = int(T3["10+ others the same day"].sum())
    L += ["## Table 3. The 20 longest validation tickets", "",
          f"Hours = resolved minus opened. 'Tickets of the group resolved that day' counts the tickets of the whole local ticket store with that assignment group and that resolution date (this ticket included); '10+ others' = at least 10 other tickets of the same group resolved the same calendar day (count of at least 11). "
          f"**{n10} of the 20** were resolved on the same day as 10 or more other tickets of the same group. The 20 hold {T3['hours'].sum():,.1f} h = {100 * T3['hours'].sum() / np.nansum(Ht):.1f}% of the {np.nansum(Ht):,.1f} h of all 1,787 validation tickets.", ""]
    L += md(T3) + [""]
    gday = T3.groupby(["assignment group", "resolved"]).size().reset_index(name="of the 20")
    L += ["The same (group, resolution day) pairs inside the 20:", ""] + md(gday.sort_values("of the 20", ascending=False)) + [""]
    # ---------------- check
    rt = pd.read_csv(paths.get_build_log_dir() / "ISSUE_B_REPORT_TABLES.csv")
    rt["value"] = pd.to_numeric(rt["value"], errors="coerce")
    chk = []
    for block in BLOCKS:
        x = rt[(rt["table"] == "table1") & (rt["block"] == block) & (rt["issue"] == "TOTAL")].set_index("metric")["value"]
        T = pd.DataFrame([r for r in OUT if r["table"] == "table1" and r["block"] == block])
        bn = T[T["metric"] == "tickets"].set_index("band")["value"].astype(float)
        bh = T[T["metric"] == "total_hours"].set_index("band")["value"].astype(float)
        chk.append({"item": f"{block}: band tickets / total tickets", "this document": f"{int(bn.drop('TOTAL').sum()):,}", "ISSUE_B_REPORT_TABLES": f"{int(x['tickets']):,}", "same": bool(int(bn.drop('TOTAL').sum()) == int(x["tickets"]))})
        chk.append({"item": f"{block}: no-resolved-time row / no resolved time", "this document": f"{int(bn[NO_TIME]):,}", "ISSUE_B_REPORT_TABLES": f"{int(x['no resolved time']):,}", "same": bool(int(bn[NO_TIME]) == int(x["no resolved time"]))})
        chk.append({"item": f"{block}: band hours / total hours", "this document": f"{bh.drop('TOTAL').sum():,.1f}", "ISSUE_B_REPORT_TABLES": f"{x['total hours']:,.1f}", "same": bool(abs(bh.drop('TOTAL').sum() - x["total hours"]) < 0.05)})
        ov = bn[["7 to 30 days", "over 30 days"]].sum()
        ovh = bh[["7 to 30 days", "over 30 days"]].sum()
        chk.append({"item": f"{block}: 7+ day bands / tickets open over 7 days and their hours", "this document": f"{int(ov):,} / {ovh:,.1f}", "ISSUE_B_REPORT_TABLES": f"{int(x['tickets open over 7 days']):,} / {x['hours of those']:,.1f}",
                    "same": bool(int(ov) == int(x["tickets open over 7 days"]) and abs(ovh - x["hours of those"]) < 0.05)})
    for name, key in (("random forest, top 3", "top3"), ("random forest, top 1", "top1"), ("rule b (own last 3), top 3", "top3"), ("rule b (own last 3), top 1", "top1")):
        rule = "random forest" if name.startswith("random") else "rule b (own last 3)"
        x = rt[(rt["table"] == "table2") & (rt["rule"] == rule) & (rt["issue"] == "TOTAL")].set_index("metric")["value"]
        T = pd.DataFrame([r for r in OUT if r["table"] == "table2" and r["rule"] == name])
        bn = float(T[(T["metric"] == "tickets") & (T["band"] != "TOTAL")]["value"].sum())
        bh = float(T[(T["metric"] == "total_hours") & (T["band"] != "TOTAL")]["value"].sum())
        chk.append({"item": f"validation named {name}: band tickets / hours", "this document": f"{int(bn):,} / {bh:,.1f}", "ISSUE_B_REPORT_TABLES": f"{int(x[key + '_named']):,} / {x[key + '_hours']:,.1f}", "same": bool(int(bn) == int(x[key + "_named"]) and abs(bh - x[key + "_hours"]) < 0.05)})
    # per issue validation sums against the earlier per-issue rows
    for i, issue in enumerate(targets):
        x = rt[(rt["table"] == "table1") & (rt["block"] == "validation W32-W36") & (rt["issue"] == issue)].set_index("metric")["value"]
        T = pd.DataFrame([r for r in OUT if r["table"] == "table1b" and r["issue"] == issue])
        bn = float(T[(T["metric"] == "tickets") & (T["band"] != "TOTAL")]["value"].sum())
        bh = float(T[(T["metric"] == "total_hours") & (T["band"] != "TOTAL")]["value"].sum())
        chk.append({"item": f"validation / {issue}: band tickets / hours", "this document": f"{int(bn):,} / {bh:,.1f}", "ISSUE_B_REPORT_TABLES": f"{int(x['tickets']):,} / {x['total hours']:,.1f}", "same": bool(int(bn) == int(x["tickets"]) and abs(bh - x["total hours"]) < 0.05)})
    C = pd.DataFrame(chk)
    for r in C.itertuples(index=False):
        rec("check", band=r[0], this_document=r[1], report_tables=r[2], same=r[3])
    L += ["## Check against ISSUE_B_REPORT_TABLES.md", "", f"**The band totals add up to the totals of ISSUE_B_REPORT_TABLES.md: {int(C['same'].sum())} of {len(C)} comparisons are identical** (tickets, tickets with no resolved time, hours, the tickets and hours open over 7 days = the two 7+ day bands, the named-correctly totals of the forest and rule b, and the per-issue validation totals).", ""] + md(C) + [""]
    RC.check_disk()
    pd.DataFrame(OUT).to_csv(paths.get_build_log_dir() / "ISSUE_B_TIME_BANDS.csv", index=False)
    (paths.get_build_log_dir() / "ISSUE_B_TIME_BANDS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("written", len(L), len(OUT), "all same:", bool(C["same"].all()), "n10:", n10)


if __name__ == "__main__":
    run()
