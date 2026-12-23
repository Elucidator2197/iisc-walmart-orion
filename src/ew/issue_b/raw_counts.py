"""Raw counts, hours definitions and resolution fields of Issue B on the validation windows (W32-W36). Local store and saved round 1 predictions only; nothing is retrained, pulled or changed.

Writes docs/build_log/ISSUE_B_RAW_COUNTS.md and docs/build_log/ISSUE_B_RAW_COUNTS.csv (long table: part, table, rule, subset, issue, group, cap, basis, metric, value).
Same predictions, windows (tickets opened from Saturday S up to S+7, each once) and population as measure v3 (it re-uses measure_v3.Setup for the flags and the alert sets).
Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.raw_counts
"""

from __future__ import annotations

import glob
import hashlib
import shutil
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.issue_b import frame as FR
from ew.issue_b import measure_v3 as M3
from ew.issue_b import measures as ME

CAPS = [("uncapped", np.inf), ("7 days", 168.0), ("2 days", 48.0), ("1 day", 24.0)]
ALL_END = pd.Timestamp("2026-10-26")
START = pd.Timestamp("2026-01-01")
BULK_DAYS, BULK_N = 7, 20
FLAG_PCTS = [1.0, 5.0, 10.0]
OUT: List[Dict[str, Any]] = []


def check_disk() -> None:
    """Stops when free disk is under 15 GB."""
    if shutil.disk_usage(paths.get_results_dir()).free / 1e9 < 15.0:
        raise SystemExit("STOP: free disk is under 15 GB")


def rec(part, table, rule="", subset="", issue="", group="", cap="", basis="", **metrics) -> None:
    """Append one long-table row per metric."""
    for k, v in metrics.items():
        OUT.append({"part": part, "table": table, "rule": rule, "subset": subset, "issue": issue, "group": group, "cap": cap, "basis": basis, "metric": k, "value": v})


def md(df: pd.DataFrame) -> List[str]:
    """Pipe table."""
    def f(v):
        if isinstance(v, (bool, np.bool_)):
            return "yes" if v else "no"
        if v is None or (isinstance(v, float) and v != v):
            return ""
        if isinstance(v, (int, np.integer)):
            return f"{v:,}"
        if isinstance(v, float):
            return f"{v:,.1f}" if abs(v) >= 10 else f"{v:,.3f}"
        return str(v)
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]


# ----------------------------------------------------------------------------------------------------------------- fields and hours

def load_fields(d) -> pd.DataFrame:
    """resolved_at, closed_at, assignment_group of the window tickets, parsed; hours versions A and B (None = left out)."""
    X = M3.ticket_columns(set(d.t["tk"]), ["opened_at", "resolved_at", "closed_at", "assignment_group"], first_week=32)
    t = d.t.merge(X, on="tk", how="left", suffixes=("", "_raw"))
    t["res"] = pd.to_datetime(t["resolved_at"].replace("", None), errors="coerce")
    t["clo"] = pd.to_datetime(t["closed_at"].replace("", None), errors="coerce")
    t["opn"] = pd.to_datetime(t["opened_at"], errors="coerce")
    assert (t["opn"] == pd.to_datetime(t["opened"])).all()
    t["end_B"] = t["res"].fillna(t["clo"])

    def hours(end):
        h = (end - t["opn"]).dt.total_seconds() / 3600
        bad = (h < 0) | (t["opn"] < START) | (end >= ALL_END)
        return h.where(~bad), int(bad.sum())
    t["H_A"], bad_a = hours(t["res"])
    t["H_B"], bad_b = hours(t["end_B"])
    t.attrs["bad"] = (bad_a, bad_b)
    return t


def part_a(t: pd.DataFrame, d) -> List[str]:
    """A. resolved_at against closed_at, the two hours versions."""
    n = len(t)
    hr, hc = t["res"].notna(), t["clo"].notna()
    both, neither = hr & hc, ~hr & ~hc
    gap = ((t["clo"] - t["res"]).dt.total_seconds() / 3600)[both]
    wk = t["sat"].dt.isocalendar().week.astype(int).map(lambda w: f"W{w:02d}")
    rows = [("tickets", n), ("with resolved_at", int(hr.sum())), ("with closed_at", int(hc.sum())), ("with both", int(both.sum())), ("with neither", int(neither.sum())),
            ("with resolved_at only", int((hr & ~hc).sum())), ("with closed_at but no resolved_at", int((~hr & hc).sum())),
            ("closed_at minus resolved_at, hours: median", float(gap.median())), ("closed_at minus resolved_at, hours: 90th percentile", float(gap.quantile(0.9))),
            ("closed_at minus resolved_at, hours: share under 0", float((gap < 0).mean()))]
    A = pd.DataFrame(rows, columns=["item", "value"]).astype({"value": object})
    A["share"] = [np.nan, hr.mean(), hc.mean(), both.mean(), neither.mean(), (hr & ~hc).mean(), (~hr & hc).mean(), np.nan, np.nan, np.nan]
    for it, v, s in zip(A["item"], A["value"], A["share"]):
        rec("A", "resolution fields", group=it, value=v, share=s)
    wkt = pd.DataFrame({"week of the Saturday": sorted(wk.unique())})
    wkt["tickets"] = [int((wk == w).sum()) for w in wkt["week of the Saturday"]]
    wkt["no resolved_at"] = [int(((wk == w) & ~hr).sum()) for w in wkt["week of the Saturday"]]
    wkt["closed_at but no resolved_at"] = [int(((wk == w) & ~hr & hc).sum()) for w in wkt["week of the Saturday"]]
    wkt["neither"] = [int(((wk == w) & neither).sum()) for w in wkt["week of the Saturday"]]
    wkt["neither, share of the week"] = wkt["neither"] / wkt["tickets"]
    for r in wkt.itertuples(index=False):
        rec("A", "missing by week", group=r[0], tickets=r[1], no_resolved=r[2], closed_but_no_resolved=r[3], neither=r[4])
    # missing by issue (primary issue)
    prim = primary_issue(d)
    ish = pd.DataFrame({"issue": d.targets})
    ish["tickets"] = [int((prim == i).sum()) for i in range(d.k)]
    ish["no resolved_at"] = [int(((prim == i) & ~hr).sum()) for i in range(d.k)]
    ish["neither (left out of hours)"] = [int(((prim == i) & neither).sum()) for i in range(d.k)]
    ish["neither, with a row"] = [int(((prim == i) & neither & (t["row"] >= 0)).sum()) for i in range(d.k)]
    ish.loc[len(ish)] = ["total", n, int((~hr).sum()), int(neither.sum()), int((neither & (t["row"] >= 0)).sum())]
    for r in ish.itertuples(index=False):
        rec("A", "left out of hours by issue", issue=r[0], tickets=r[1], no_resolved=r[2], neither=r[3], neither_with_row=r[4])
    # hours versions
    hv = []
    for ver, col in (("(A) resolved_at - opened_at", "H_A"), ("(B) resolved_at, else closed_at, - opened_at", "H_B")):
        for scope, m in (("all 1,787 tickets", np.ones(n, bool)), ("1,345 with a row", (t["row"] >= 0).to_numpy())):
            h = t.loc[m, col]
            hh = h.dropna()
            for cn, cap in CAPS:
                v = np.minimum(hh, cap)
                hv.append({"version": ver, "tickets": scope, "cap": cn, "tickets with hours": int(len(hh)), "tickets left out": int(m.sum() - len(hh)), "total hours": float(v.sum()), "mean": float(v.mean()),
                           "median": float(v.median()), "90th percentile": float(v.quantile(0.9)), "over 24 h": int((hh > 24).sum()), "over 7 days": int((hh > 168).sum())})
                rec("A", "hours versions", rule=ver[:3], subset=scope, cap=cn, tickets_with_hours=len(hh), tickets_left_out=int(m.sum() - len(hh)), total_hours=float(v.sum()), mean=float(v.mean()), median=float(v.median()),
                    p90=float(v.quantile(0.9)), over_24h=int((hh > 24).sum()), over_7d=int((hh > 168).sum()))
    HV = pd.DataFrame(hv)
    L = ["## A. Resolution fields", "",
         f"The {n:,} validation tickets (population P, the 8 issues, opened from a Saturday S of W32-W36 up to S+7; {int((t['row'] >= 0).sum()):,} on a PC with a row). `resolved_at` and `closed_at` are the stored ticket fields (empty string = missing); a ticket is valid for hours when the end is not before the opening, the opening is in 2026 and the end is before 26 Oct 2026 (the same validity rule as the population; it dropped {t.attrs['bad'][0]} tickets for version A and {t.attrs['bad'][1]} for version B).", ""]
    A2 = A.copy()
    A2["share"] = A2["share"].map(lambda v: "" if v != v else f"{100 * v:.1f}%")
    A2["value"] = [f"{int(v):,}" if float(v).is_integer() and abs(v) > 1 else (f"{v:.1f}" if abs(v) >= 1 else f"{v:.3f}") for v in A2["value"]]
    clo_only = (~hr & hc).to_numpy()
    ha_b = t.loc[clo_only, "H_B"].dropna()
    L += md(A2) + ["", f"closed_at minus resolved_at: median {gap.median():.1f} h, 90th percentile {gap.quantile(0.9):,.1f} h (over the {int(both.sum()):,} tickets with both).", "",
                   "Missing ones by week of the Saturday (window):", ""] + md(wkt.assign(**{"neither, share of the week": wkt["neither, share of the week"].map(lambda v: f"{100 * v:.1f}%")})) + ["",
                   "Tickets with neither field (left out of hours, not counted as 0), per issue (a ticket is in the row of the first of its issues in training-block order, so rows add up to the total):", ""] + md(ish) + ["",
                   f"closed_at is about 7 days after resolved_at (median {gap.median():.1f} h), so version B lengthens the {int(clo_only.sum())} tickets that only have closed_at by about a week: they add {ha_b.sum():,.0f} h uncapped and {np.minimum(ha_b, 168).sum():,.0f} h capped at 7 days to the version B totals ({int(ha_b.notna().sum())} of them have a valid value).", "",
                   "Two hours versions: **(A)** resolved_at minus opened_at; **(B)** resolved_at, and when that is empty closed_at, minus opened_at. Tickets with neither are left out (not 0). Capped = each ticket's hours limited to 7 days (168 h), 2 days (48 h) or 1 day (24 h).", ""]
    L += md(HV) + [""]
    return L


# ----------------------------------------------------------------------------------------------------------------- bulk closure

def part_b(t: pd.DataFrame, d) -> List[str]:
    """B. bulk-closure flag: open 7 days or more (version B hours) and 20 or more tickets of the whole store ended on that calendar day by the same group."""
    cnt: Dict[tuple, int] = {}
    seen: set = set()
    for f in sorted(glob.glob(str(paths.get_ticket_store() / "2026-W*.parquet"))):
        x = pd.read_parquet(f, columns=["number", "resolved_at", "closed_at", "assignment_group"])
        x = x[~x["number"].isin(seen)]
        seen.update(x["number"])
        end = pd.to_datetime(x["resolved_at"].replace("", None), errors="coerce").fillna(pd.to_datetime(x["closed_at"].replace("", None), errors="coerce"))
        day = end.dt.normalize()
        g = pd.DataFrame({"day": day, "grp": x["assignment_group"].fillna("")})[day.notna().to_numpy()].value_counts()
        for k, v in g.items():
            cnt[k] = cnt.get(k, 0) + int(v)
    n_store = len(seen)
    t["end_day"] = t["end_B"].dt.normalize()
    t["same_day_group_n"] = [cnt.get((a, b), 0) if a == a else 0 for a, b in zip(t["end_day"], t["assignment_group"].fillna(""))]
    t["bulk"] = (t["H_B"] >= BULK_DAYS * 24) & (t["same_day_group_n"] >= BULK_N)
    events = sorted({(a, b) for a, b, f in zip(t["end_day"], t["assignment_group"].fillna(""), t["bulk"]) if f})
    prim = primary_issue(d)
    rows = []
    for i in list(range(d.k)) + [-1]:
        m = (prim == i) if i >= 0 else np.ones(len(t), bool)
        fl = m & t["bulk"].to_numpy()
        r = {"issue": d.targets[i] if i >= 0 else "total", "tickets with hours": int((m & t["H_B"].notna()).sum()), "bulk-closed tickets": int(fl.sum()), "of them with a row": int((fl & (t["row"] >= 0)).to_numpy().sum())}
        for cn, cap in CAPS:
            r[f"hours of flagged, {cn}"] = float(np.minimum(t.loc[fl, "H_B"], cap).sum())
        rows.append(r)
        rec("B", "bulk closure by issue", issue=r["issue"], flagged=r["bulk-closed tickets"], flagged_with_row=r["of them with a row"], **{f"flagged_hours_{cn.replace(' ', '_')}": r[f"hours of flagged, {cn}"] for cn, _ in CAPS})
    BI = pd.DataFrame(rows)
    for e in events:
        rec("B", "bulk events", group="g" + hashlib.sha1(e[1].encode()).hexdigest()[:4] + " " + str(e[0].date()), store_tickets=cnt[e], flagged_window_tickets=int(((t["end_day"] == e[0]) & (t["assignment_group"].fillna("") == e[1]) & t["bulk"]).sum()))
    tot = []
    for scope, m in (("all 1,787 tickets", np.ones(len(t), bool)), ("1,345 with a row", (t["row"] >= 0).to_numpy())):
        for cn, cap in CAPS:
            h = t.loc[m, "H_B"]
            fl = t.loc[m, "bulk"]
            allh = float(np.minimum(h.dropna(), cap).sum())
            fh = float(np.minimum(h[fl], cap).sum())
            tot.append({"tickets": scope, "cap": cn, "total hours with them": allh, "flagged hours": fh, "total hours without them": allh - fh, "flagged share of hours": fh / allh if allh else np.nan})
            rec("B", "hours with and without bulk", subset=scope, cap=cn, with_them=allh, flagged=fh, without_them=allh - fh)
    BT = pd.DataFrame(tot)
    sizes = pd.DataFrame({"closing day": [str(a.date()) for a, b in events], "tickets of the store ended that day by that group": [cnt[(a, b)] for a, b in events],
                          "group (short id)": ["g" + hashlib.sha1(b.encode()).hexdigest()[:4] for a, b in events], "flagged window tickets": [int(((t["end_day"] == a) & (t["assignment_group"].fillna("") == b) & t["bulk"]).sum()) for a, b in events]})
    L = ["## B. Bulk-closure check", "",
         f"A window ticket is flagged **bulk-closed** when it was open {BULK_DAYS} days or more (version B hours at least 168 h) and {BULK_N} or more tickets of the whole local ticket store ({n_store:,} tickets, W05-W43, each counted once) ended on the same calendar day in the same assignment group. "
         "The 'resolver group' is the ticket's `assignment_group` (there is no separate resolver-group field; `resolved_by` is a person and is not used). A ticket ends on its resolved_at, or on its closed_at when resolved_at is empty. Groups are shown by a short hashed id.", "",
         f"Flagged: **{int(t['bulk'].sum())}** of {len(t):,} window tickets ({int((t['bulk'] & (t['row'] >= 0)).sum())} with a row), in {len(events)} (day, group) closing events; "
         f"{int((t['bulk'] & (t['same_day_group_n'] >= 100)).sum())} of the flagged tickets are in a group-day with 100 or more tickets closed (large groups that close hundreds of tickets on an ordinary day), {int((t['bulk'] & (t['same_day_group_n'] < 50)).sum())} in a group-day with under 50. "
         "The rule as specified therefore flags ordinary long tickets of busy groups as well as real sweeps. The 15 closing events with the most flagged window tickets (all events: CSV, table `bulk events`):", ""] + md(sizes.sort_values("flagged window tickets", ascending=False).head(15)) + ["", "Per issue:", ""] + md(BI) + ["", "All hours totals with and without the flagged tickets (version B):", ""] + md(BT) + [""]
    return L


# ----------------------------------------------------------------------------------------------------------------- C. plain counts

def primary_issue(d) -> np.ndarray:
    """Index of the first of the ticket's issues in training-block order (each ticket once)."""
    pos = {i: n for n, i in enumerate(d.train_order)}
    out = np.zeros(len(d.t), int)
    for n, f in enumerate(d.tflag):
        idx = np.flatnonzero(f)
        out[n] = min(idx, key=lambda i: pos[i])
    return out


def rank_tables(su, t: pd.DataFrame) -> Dict[str, np.ndarray]:
    """[ticket, issue] rank matrices (0 = first named; 99 = no row) for the best RF, XGB, LR settings and reference rules a, b, c, rebuilt from the saved predictions."""
    d = su.d
    out: Dict[str, np.ndarray] = {}
    rowidx = t["row"].to_numpy()
    ok = rowidx >= 0
    for a, lab in (("random_forest", "random forest"), ("xgboost", "XGBoost"), ("logistic_regression", "logistic regression")):
        R = np.full((len(t), d.k), 99, dtype=int)
        R[ok] = M3.ranks_of(d.score[a][rowidx[ok]])
        out[lab] = R
    t1, _ = ME.validation_tickets(d.P, d.rows[["pc_key", "ref_day", "weight", "label"] + d.tcols])
    refs = ME.reference_scores(d.P, t1, d.train_order)
    pos = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
    ti = pos.reindex(t1["tk"]).to_numpy()
    for k, lab in (("reference_a_train_top3", "rule a (training top 3)"), ("reference_b_own_last3", "rule b (own last 3)"), ("reference_c_random3", "rule c (random 3)")):
        R = np.full((len(t), d.k), 99, dtype=int)
        R[ti] = refs[k]
        out[lab] = R
    return out


def cell(h: np.ndarray, m: np.ndarray, cap: float) -> Dict[str, float]:
    """Tickets, hours sum, median, p90 and counts over 24 h / 7 days of the tickets of mask m (tickets with no hours are left out and counted)."""
    hh = h[m]
    hh = hh[~np.isnan(hh)]
    v = np.minimum(hh, cap)
    return {"tickets": int(m.sum()), "with_hours": int(len(hh)), "no_hours": int(m.sum() - len(hh)), "hours": float(v.sum()), "median": float(np.median(v)) if len(v) else np.nan,
            "p90": float(np.percentile(v, 90)) if len(v) else np.nan, "over_24h": int((hh > 24).sum()), "over_7d": int((hh > 168).sum())}


def part_c(su, t: pd.DataFrame) -> List[str]:
    """C1-C3: per issue tables for every model and rule, all tickets and NEW only; unnamed and no-row counts."""
    d = su.d
    H = t["H_B"].to_numpy(float)
    prim = primary_issue(d)
    has_row = (t["row"] >= 0).to_numpy()
    new = ~t["follow_up"].to_numpy()
    ranks = rank_tables(su, t)
    L = ["## C. Plain counts", "",
         "Each ticket is counted once, in the row of the first of its issues in training-block order (" + ", ".join(d.targets[i] for i in d.train_order) +
         f"); {int((d.tflag.sum(1) >= 2).sum())} of the {len(t):,} tickets fit two or more issues, so these rows differ from the issue-specific counts of ISSUE_B_EXPLAINED.md, which count such a ticket in each of its issues (those are in the long CSV as basis `by_flag`; the table below compares the two). **Named correctly** = one of the ticket's issues is the model's first choice (top-1) or among its three highest (top-3), the round 1 rule. "
         "Hours are version (B) (resolved_at, else closed_at, minus opened_at); tickets with neither are left out of hours and shown in the `no hours` column of the CSV. Each hours cell has the sum, median and 90th percentile of its tickets and the number over 24 h and over 7 days (uncapped hours) under the four caps in the CSV (part C, table `per issue`).", ""]
    summary_rows = []
    best_rule = None
    for rule, R in ranks.items():
        hit1 = (d.tflag & (R == 0)).any(1)
        hit3 = (d.tflag & (R < 3)).any(1)
        for subset, sm in (("all tickets", np.ones(len(t), bool)), ("NEW tickets only", new)):
            for i in list(range(d.k)) + [-1]:
                im = (prim == i) if i >= 0 else np.ones(len(t), bool)
                issue = d.targets[i] if i >= 0 else "total"
                sets = {"window": sm & im, "with_row": sm & im & has_row, "named_top1": sm & im & has_row & hit1, "named_top3": sm & im & has_row & hit3}
                for g, m in sets.items():
                    for cn, cap in CAPS:
                        c = cell(H, m, cap)
                        rec("C", "per issue", rule=rule, subset=subset, issue=issue, group=g, cap=cn, basis="primary", **c)
                if i == -1 and subset == "all tickets":
                    summary_rows.append({"rule": rule, "top-3 named / tickets with a row": f"{int(sets['named_top3'].sum()):,} / {int(sets['with_row'].sum()):,}", "top-3 rate": sets["named_top3"].sum() / sets["with_row"].sum(),
                                         "top-1 rate": sets["named_top1"].sum() / sets["with_row"].sum()})
            # by-flag basis (two-issue tickets in both issues), issue-specific hit
            for i in range(d.k):
                fm = sm & d.tflag[:, i]
                for g, m in {"window": fm, "with_row": fm & has_row, "named_top1": fm & has_row & (R[:, i] == 0), "named_top3": fm & has_row & (R[:, i] < 3)}.items():
                    c = cell(H, m, np.inf)
                    rec("C", "per issue", rule=rule, subset=subset, issue=d.targets[i], group=g, cap="uncapped", basis="by_flag", **c)
    cmp_ = pd.DataFrame({"issue": d.targets, "by flag, windows": [int(d.tflag[:, i].sum()) for i in range(d.k)], "by flag, with a row": [int((d.tflag[:, i] & has_row).sum()) for i in range(d.k)],
                         "each ticket once, windows": [int((prim == i).sum()) for i in range(d.k)], "each ticket once, with a row": [int(((prim == i) & has_row).sum()) for i in range(d.k)]})
    cmp_.loc[len(cmp_)] = ["total", int(cmp_.iloc[:, 1].sum()), int(cmp_.iloc[:, 2].sum()), int(cmp_.iloc[:, 3].sum()), int(cmp_.iloc[:, 4].sum())]
    SR = pd.DataFrame(summary_rows)
    best_rule = [r for r in SR.sort_values("top-3 rate", ascending=False)["rule"] if r.startswith("rule")][0]
    L += ["Tickets per issue, by flag (a multi-issue ticket in each of its issues; the EXPLAINED counts) and each ticket once (the rows used below):", ""] + md(cmp_) + [""]
    L += ["Overall named-correct rates (1,345 tickets with a row, either issue counts):", ""] + md(SR) + ["", f"The best reference rule (highest top-3 rate) is **{best_rule}**.", ""]

    def per_issue_md(rule: str, subset: str, full: bool) -> List[str]:
        R = ranks[rule]
        hit1 = (d.tflag & (R == 0)).any(1)
        hit3 = (d.tflag & (R < 3)).any(1)
        sm = np.ones(len(t), bool) if subset == "all tickets" else new
        rows = []
        for i in list(range(d.k)) + [-1]:
            im = (prim == i) if i >= 0 else np.ones(len(t), bool)
            sets = {"all": sm & im, "row": sm & im & has_row, "t1": sm & im & has_row & hit1, "t3": sm & im & has_row & hit3}
            r = {"issue": d.targets[i] if i >= 0 else "total", "tickets in windows": int(sets["all"].sum()), "with a row": int(sets["row"].sum()), "named top-1": int(sets["t1"].sum()), "named top-3": int(sets["t3"].sum())}
            for g, lab in (("all", "all"), ("t1", "top-1"), ("t3", "top-3")):
                for cn, cap in CAPS:
                    if cn in ("2 days",) and not full:
                        continue
                    c = cell(H, sets[g], cap)
                    r[f"hours {lab}, {cn}"] = c["hours"]
            c = cell(H, sets["all"], np.inf), cell(H, sets["t3"], np.inf)
            r["median / p90 h, all"] = f"{c[0]['median']:.1f} / {c[0]['p90']:.1f}"
            r["over 24 h / over 7 d, all"] = f"{c[0]['over_24h']} / {c[0]['over_7d']}"
            r["median / p90 h, top-3"] = f"{c[1]['median']:.1f} / {c[1]['p90']:.1f}"
            r["over 24 h / over 7 d, top-3"] = f"{c[1]['over_24h']} / {c[1]['over_7d']}"
            rows.append(r)
        return md(pd.DataFrame(rows))
    L += ["### C1. Per issue, all tickets", "", "`hours all` = hours of all the issue's window tickets (1,787 base); `hours top-1` / `hours top-3` = hours of the tickets named correctly. Median / p90 and the counts over 24 h and 7 days are of the uncapped hours of the tickets in the cell. Full hours cells (four caps, median, p90, counts, no-hours tickets) for every rule: CSV.", ""]
    for rule in ranks:
        full = rule in ("random forest", best_rule)
        L += [f"**{rule}**", ""] + per_issue_md(rule, "all tickets", full) + [""]
    L += ["### C2. Per issue, NEW tickets only", "", f"NEW = not a follow-up (same PC, same issue, open when it opened or opened in the previous 14 days): {int(new.sum()):,} tickets, {int((new & has_row).sum()):,} with a row.", ""]
    for rule in ("random forest", best_rule, "XGBoost", "logistic regression"):
        L += [f"**{rule}**", ""] + per_issue_md(rule, "NEW tickets only", rule in ("random forest", best_rule)) + [""]
    L += ["The NEW tables of the other rules are in the CSV (subset `NEW tickets only`).", ""]
    # C3
    reasons = no_row_reasons(su, t)
    t["no_row_reason"] = reasons
    rr = []
    for i in list(range(d.k)) + [-1]:
        im = (prim == i) if i >= 0 else np.ones(len(t), bool)
        r = {"issue": d.targets[i] if i >= 0 else "total", "tickets": int(im.sum()), "with a row": int((im & has_row).sum())}
        for k_ in ("not a Windows registry PC", "under 7 days of readings", "other (in registry, 7+ days, no row)"):
            r[f"no row: {k_}"] = int((im & (reasons == k_)).sum())
            rec("C", "no row by reason", issue=r["issue"], group=k_, tickets=r[f"no row: {k_}"])
        rr.append(r)
    L += ["### C3. Tickets with a row the model could not name, and tickets without a row", "", "Tickets without a row by reason (same for every model): the PC is not a Windows registry PC (not in the population of the registry: virtual machine, Mac, retired, no profile), or it has under 7 days of readings in the 43-day window ending 3 days before S; "
          "'other' = in the registry with 7+ days but no row (would need a case row; none expected).", ""] + md(pd.DataFrame(rr)) + [""]
    for rule, R in ranks.items():
        hit1 = (d.tflag & (R == 0)).any(1)
        hit3 = (d.tflag & (R < 3)).any(1)
        rows = []
        for i in list(range(d.k)) + [-1]:
            im = (prim == i) if i >= 0 else np.ones(len(t), bool)
            r = {"issue": d.targets[i] if i >= 0 else "total", "with a row": int((im & has_row).sum()), "not named in top-3": int((im & has_row & ~hit3).sum()), "not named at top-1": int((im & has_row & ~hit1).sum())}
            rows.append(r)
            rec("C", "with row not named", rule=rule, issue=r["issue"], with_row=r["with a row"], not_top3=r["not named in top-3"], not_top1=r["not named at top-1"])
        if rule in ("random forest", best_rule):
            L += [f"**{rule}**: tickets with a row not named", ""] + md(pd.DataFrame(rows)) + [""]
    L += ["The same counts for the other models and rules are in the CSV (table `with row not named`).", ""]
    return L, ranks, best_rule


def no_row_reasons(su, t: pd.DataFrame) -> np.ndarray:
    """Reason a window ticket has no row: PC not in the registry population, under 7 days of readings, or other."""
    import duckdb
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    out = np.array([""] * len(t), dtype=object)
    c = FR.cfg()
    con = duckdb.connect()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet") if p.stem <= "2026-W36")
    for S in su.d.sats:
        idx = np.flatnonzero(((t["sat"] == S) & (t["row"] < 0)).to_numpy())
        if len(idx) == 0:
            continue
        pcs = t.iloc[idx]["pc"].to_numpy()
        inp = np.array([p in pop for p in pcs])
        end = S - pd.Timedelta(days=int(c["gap_days"]))
        a = end - pd.Timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        con.register("cand", pd.DataFrame({"pc_key": pcs[inp]}).drop_duplicates())
        cov = con.execute(f"SELECT t.pc_key, count(DISTINCT CAST(t.date AS DATE)) AS days FROM read_parquet({files}) t JOIN cand USING (pc_key) WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1").df()
        days = dict(zip(cov["pc_key"], cov["days"]))
        for j, i in enumerate(idx):
            if not inp[j]:
                out[i] = "not a Windows registry PC"
            elif days.get(pcs[j], 0) < int(c["min_days"]):
                out[i] = "under 7 days of readings"
            else:
                out[i] = "other (in registry, 7+ days, no row)"
    return out


# ----------------------------------------------------------------------------------------------------------------- C4 fleet flag counts

def caught_vector(su, name: str, pct: float):
    """Per window ticket the weight caught (right PC, right issue) at a flag share, plus per Saturday the fleet, flagged PCs (weighted) and flagged rows."""
    d = su.d
    cv = np.zeros(len(d.t))
    per = []
    for S, sd in zip(d.sats, su.views[(name, "all")]):
        idx = np.flatnonzero((d.t["sat"] == S).to_numpy())
        W = sd.w[None, :].astype(float)
        fleet = float(sd.fw.sum())
        budget = pct / 100.0 * fleet
        if sd.mode == "top":
            Ws = W[:, sd.order]
            c = np.cumsum(Ws, axis=1)
            inc = np.zeros_like(W)
            inc[:, sd.order] = np.clip(budget - (c - Ws), 0, Ws)
        else:
            inc = W * min(1.0, budget / W.sum())
        fm = (inc / np.maximum(W, 1e-12))[0]
        ok = sd.tpos >= 0
        cv[idx[ok]] = fm[sd.tpos[ok]] * sd.q[ok]
        per.append({"saturday": str(S.date()), "fleet": fleet, "budget": budget, "flagged_pcs_weighted": float(inc.sum()), "flagged_rows": float(fm.sum()), "candidates": int(len(W[0]))})
    return cv, pd.DataFrame(per)


def part_c4(su, t: pd.DataFrame) -> List[str]:
    """C4. Fleet flag counts for the best XGBoost, random forest and the ticket-history rule (r1) at 1%, 5% and 10% of the eligible fleet."""
    d = su.d
    H = t["H_B"].to_numpy(float)
    prim = primary_issue(d)
    has_row = (t["row"] >= 0).to_numpy()
    den = {}
    for cn, cap in CAPS:
        den[cn] = (float(np.minimum(H[~np.isnan(H)], cap).sum()), float(np.minimum(H[has_row & ~np.isnan(H)], cap).sum()))
    L = ["## C4. Fleet flag counts (ranking by the raw score; r1 = the ticket-history rule: PCs with a ticket of the 8 issues in the previous 28 days, most recent first)", "",
         "Denominators: **fleet** = weight total of the saved rows of that Saturday (about 280,500 eligible PCs, about 3% below the full eligible fleet), tickets = 1,787 in the windows (1,345 with a row), hours = version (B) of the tickets with hours: "
         + "; ".join(f"{cn} {den[cn][0]:,.1f} h (with a row {den[cn][1]:,.1f} h)" for cn, _ in CAPS) + ". Every share below is given against the all-tickets denominator and, for hours, also against the with-a-row denominator.", ""]
    for name, lab in (("XGB raw", "best XGBoost"), ("RF raw", "best random forest"), ("r1", "ticket-history rule r1")):
        for pct in FLAG_PCTS:
            cv, per = caught_vector(su, name, pct)
            tot = {"fleet": per["fleet"].sum(), "flagged_pcs_weighted": per["flagged_pcs_weighted"].sum(), "flagged_rows": per["flagged_rows"].sum()}
            per_w = per.copy()
            for r in per.itertuples(index=False):
                rec("C", "fleet flags per Saturday", rule=lab, group=r.saturday, cap=f"{pct:g}%", fleet=r.fleet, budget=r.budget, flagged_pcs_weighted=r.flagged_pcs_weighted, flagged_sample_rows=r.flagged_rows, candidates=r.candidates)
            rows = []
            for i in list(range(d.k)) + [-1]:
                m = (prim == i) if i >= 0 else np.ones(len(t), bool)
                r = {"issue": d.targets[i] if i >= 0 else "total", "tickets in windows": int(m.sum()), "with a row": int((m & has_row).sum()), "tickets caught": float(cv[m].sum())}
                for cn, cap in CAPS:
                    r[f"hours caught, {cn}"] = float((cv[m] * np.nan_to_num(np.minimum(H[m], cap))).sum())
                rows.append(r)
                rec("C", "fleet flags caught per issue", rule=lab, issue=r["issue"], cap=f"{pct:g}%", tickets_caught=r["tickets caught"], **{f"hours_caught_{cn.replace(' ', '_')}": r[f"hours caught, {cn}"] for cn, _ in CAPS})
            T = pd.DataFrame(rows)
            tt = T[T["issue"] == "total"].iloc[0]
            sh = {"tickets caught / 1,787": tt["tickets caught"] / len(t), "tickets caught / 1,345": tt["tickets caught"] / int(has_row.sum())}
            for cn, _ in CAPS:
                sh[f"hours caught / all hours, {cn}"] = tt[f"hours caught, {cn}"] / den[cn][0]
                sh[f"hours caught / hours with a row, {cn}"] = tt[f"hours caught, {cn}"] / den[cn][1]
            for k, v in sh.items():
                rec("C", "fleet flags shares", rule=lab, cap=f"{pct:g}%", group=k, value_=v)
            L += [f"**{lab}, top {pct:g}% of the fleet each Saturday.** PCs flagged per week: " + ", ".join(f"{r.saturday} {r.flagged_pcs_weighted:,.0f} of fleet {r.fleet:,.0f}" for r in per.itertuples()) +
                  f"; in total **{tot['flagged_pcs_weighted']:,.0f}** weighted PCs (fleet {tot['fleet']:,.0f}), **{tot['flagged_rows']:,.0f}** sample rows" + (f" (only {int(per['candidates'].sum()):,} candidates exist)" if name == "r1" else "") + ".", ""]
            L += md(T) + ["", "Shares: " + "; ".join(f"{k} {100 * v:.2f}%" for k, v in sh.items()), ""]
    return L


# ----------------------------------------------------------------------------------------------------------------- C5, C6

def part_c5(su, t: pd.DataFrame) -> List[str]:
    """C5: the hours-share denominator of measure v3 and its 1%, 5%, 10% figures in absolute hours."""
    V = pd.read_csv(paths.get_reports_dir() / "issue_b_measure_v3" / "c_d_all_rules_by_flag_share.csv")
    V = V[(V["subset"] == "all") & V["flag_share_pct"].isin(FLAG_PCTS) & V["rule"].isin(["RF raw", "RF value", "XGB raw", "XGB value", "r1", "r1-new"])]
    tot_all = float(t["hours"].sum())
    tot_row = float(t.loc[t["row"] >= 0, "hours"].sum())
    rows = []
    for r in V.itertuples():
        rows.append({"rule": r.rule, "flag share": f"{r.flag_share_pct:g}%", "hours caught (v3, capped 7 d, missing = 0)": r.hours_caught, "share of all hours (v3 figure)": f"{100 * r.hours_share:.2f}%",
                     "share of hours of the 1,345 with a row": f"{100 * r.hours_caught / tot_row:.2f}%"})
        rec("C", "v3 restated", rule=r.rule, cap=f"{r.flag_share_pct:g}%", hours_caught=r.hours_caught, share_v3=r.hours_share, share_with_row=r.hours_caught / tot_row)
    return ["## C5. The hours-share denominator of ISSUE_B_MEASURE_V3.md", "",
            f"The V3 hours share divides by **{tot_all:,.1f} h** = the capped (7 days) hours of **all 1,787** window tickets, a ticket with no resolved time counting 0 h (not the {tot_row:,.1f} h of the 1,345 tickets with a row). The numerator is the capped hours of the tickets caught. "
            "Because caught tickets are all on PCs with a row, the share against the 1,345-ticket total would be higher by 57,784 / 44,969 = 1.285. The V3 figures in absolute hours:", ""] + md(pd.DataFrame(rows)) + [""]


def part_c6(su, t: pd.DataFrame, ranks) -> List[str]:
    """C6: checks against ISSUE_B_EXPLAINED.md and ISSUE_B_MEASURE_V3.md."""
    d = su.d
    has_row = (t["row"] >= 0).to_numpy()
    V = pd.read_csv(paths.get_reports_dir() / "issue_b_measure_v3" / "c_d_all_rules_by_flag_share.csv")
    v = V[(V["subset"] == "all")].set_index(["rule", "flag_share_pct"])
    two = d.tflag.sum(1) >= 2
    h_scored = t.loc[has_row, "H_A"].fillna(0).sum()
    rows = [("tickets in the windows", 1787, len(t), "EXPLAINED"), ("tickets with a row", 1345, int(has_row.sum()), "EXPLAINED"), ("tickets without a row", 442, int((~has_row).sum()), "EXPLAINED"),
            ("distinct PCs among the 1,345", 1222, int(t.loc[has_row, "pc"].nunique()), "EXPLAINED"), ("tickets with two or more issues among the 1,345", 132, int((two & has_row).sum()), "EXPLAINED"),
            ("scored tickets with no resolution time (version A)", 88, int((has_row & t["H_A"].isna()).sum()), "EXPLAINED"), ("scored tickets with a resolution time", 1257, int((has_row & t["H_A"].notna()).sum()), "EXPLAINED"),
            ("unscored tickets with a resolution time", 411, int((~has_row & t["H_A"].notna()).sum()), "EXPLAINED"),
            ("hours of the 1,345, version A uncapped", 86957.2, round(float(h_scored), 1), "EXPLAINED"), ("hours of the 1,345, version A capped 7 d (missing = 0)", 44969.1, round(float(np.minimum(t.loc[has_row, "H_A"].fillna(0), 168).sum()), 1), "EXPLAINED"),
            ("hours of the 1,787, version A capped 7 d (missing = 0)", 57784.1, round(float(np.minimum(t["H_A"].fillna(0), 168).sum()), 1), "MEASURE_V3"),
            ("follow-ups among the 1,787", 134, int(t["follow_up"].sum()), "MEASURE_V3"), ("follow-ups among the 1,345", 98, int((t["follow_up"] & has_row).sum()), "MEASURE_V3")]
    ex = {"random forest": (0.841, [0.997, 0.767, 0.434, 0.389, 0.836, 0.919, 0.143, 0.478]), "XGBoost": (0.836, [0.989, 0.742, 0.292, 0.242, 0.860, 0.970, 0.357, 0.217]),
          "logistic regression": (0.776, [0.846, 0.767, 0.311, 0.463, 0.854, 0.889, 0.243, 0.174]), "rule a (training top 3)": (0.674, [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0]),
          "rule b (own last 3)": (0.734, [1.0, 0.082, 0.066, 0.063, 0.404, 0.996, 0.971, 0.043]), "rule c (random 3)": (0.405, [0.370, 0.390, 0.406, 0.326, 0.304, 0.406, 0.443, 0.348])}
    # EXPLAINED lists issues in the contest order: Slow, Freezing, Crash, Boot, Disk, Driver, Wi-Fi, Battery = d.targets order
    for rule, R in ranks.items():
        hit3 = (d.tflag & (R < 3)).any(1)
        rows.append((f"top-3 rate, {rule}", ex[rule][0], round(float(hit3[has_row].mean()), 3), "EXPLAINED"))
        spec = [float(((R[:, i] < 3) & d.tflag[:, i] & has_row).sum() / (d.tflag[:, i] & has_row).sum()) for i in range(d.k)]
        rows.append((f"issue-specific top-3 rates (8 issues), {rule}", " ".join(f"{x:.3f}" for x in ex[rule][1]), " ".join(f"{x:.3f}" for x in spec), "EXPLAINED"))
    for r_, p_ in (("XGB raw", 1.0), ("RF raw", 1.0), ("XGB raw", 5.0), ("r1", 1.0)):
        cv, _ = caught_vector(su, r_, p_)
        rows.append((f"tickets caught, {r_} at {p_:g}%", round(float(v.loc[(r_, p_), "tickets_caught"]), 1), round(float(cv.sum()), 1), "MEASURE_V3"))
        rows.append((f"hours caught (capped 7 d, missing = 0), {r_} at {p_:g}%", round(float(v.loc[(r_, p_), "hours_caught"]), 1), round(float((cv * t["hours"].to_numpy()).sum()), 1), "MEASURE_V3"))
    C = pd.DataFrame(rows, columns=["item", "other document", "this run", "other document is"])
    C["same"] = [str(a) == str(b) for a, b in zip(C["other document"], C["this run"])]
    for r in C.itertuples(index=False):
        rec("C", "check against EXPLAINED and V3", group=r[0], other=str(r[1]), this_run=str(r[2]), same=r[4])
    L = ["## C6. Check against ISSUE_B_EXPLAINED.md and ISSUE_B_MEASURE_V3.md", "", "Same ticket counts, rates and caught figures rebuilt here; `same` = identical as printed.", ""] + md(C) + [""]
    return L, C


def run() -> None:
    """Build everything and write the document and the long CSV."""
    check_disk()
    M3.log = lambda msg: (print(msg, flush=True), check_disk())[0]      # do not append to the measure v3 run log
    su = M3.Setup()
    d = su.d
    t = load_fields(d)
    # t is d.t plus the raw fields (same order: merge on tk keeps d.t order)
    assert (t["tk"].to_numpy() == d.t["tk"].to_numpy()).all()
    chk = float(np.nanmax(np.abs(t["H_A"].to_numpy(float) - d.t["res_hours"].to_numpy(float))))
    L = ["# Issue B: raw counts, hours definitions and resolution fields (validation W32-W36)", "",
         "Written for the project team. Produced by `src/ew/issue_b/raw_counts.py` (read-only: local ticket store, local fleet store and the saved round 1 predictions; nothing pulled, retrained or changed; no PC names, serials, user names, ticket numbers or ticket text). "
         "Same saved predictions (best random forest, XGBoost and logistic regression settings of round 1 and reference rules a, b, c), windows (tickets opened from Saturday S up to S+7) and population as ISSUE_B_MEASURE_V3.md. "
         "Long table with every cell: docs/build_log/ISSUE_B_RAW_COUNTS.csv. The bulk-closure check counts tickets of the whole local store by closing day and group (columns assignment_group, resolved_at, closed_at only); no prediction, row or reading after W36 is used. "
         f"Check: version A hours equal the population's resolution hours for every ticket that has one (largest difference {chk:.2g} h).", ""]
    L += part_a(t, d)
    L += part_b(t, d)
    Lc, ranks, best_rule = part_c(su, t)
    L += Lc
    L += part_c4(su, t)
    L += part_c5(su, t)
    Lc6, C = part_c6(su, t, ranks)
    L += Lc6
    check_disk()
    pd.DataFrame(OUT).to_csv(paths.get_build_log_dir() / "ISSUE_B_RAW_COUNTS.csv", index=False)
    (paths.get_build_log_dir() / "ISSUE_B_RAW_COUNTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("written; lines", len(L), "csv rows", len(OUT), "best rule", best_rule)


if __name__ == "__main__":
    run()
