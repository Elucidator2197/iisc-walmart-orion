"""Measure v3 of Issue B: the technician-review use case, on the saved round 1 validation predictions (W32-W36 only; nothing is retrained and no stored result is changed).

Same predictions, window rule (tickets opened from Saturday S up to but not including S+7 days, each once) and hour rule (opened to resolved, capped at 7 days, no resolved time = 0 h)
as measure v2. What is new: the flag budget is a share of the fleet (0.1% ... 10% of the weighted eligible PCs of each Saturday), the tickets are split into FOLLOW-UP and NEW, the
PCs can be ranked by the raw score or by score x mean hours of the issue, and break-even, calibration, warning time and issue naming are measured. The saved rows hold every case row
(weight 1) and a weighted sample of healthy rows, so fleet figures are weighted estimates; intervals resample PCs (Poisson(1) multiplicity per PC, 1,000 resamples, seed 7) and repeat
the whole selection in every resample. r2 and r3 are given as expected values over all random draws (seed 7 governs the resampling only).
Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.measure_v3
"""

from __future__ import annotations

import json
import re
import shutil
import time
from datetime import timedelta
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ew.core import paths  # noqa: E402
from ew.core.privacy import key as pc_key  # noqa: E402
from ew.issue_b import frame as FR  # noqa: E402
from ew.issue_b import measure_v2 as M2  # noqa: E402
from ew.issue_b.measure_v2 import SatSet, one_hot  # noqa: E402

PCTS = [0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
HEAD = [1.0, 5.0]
MINUTES = [15, 30, 60]
CAP_HOURS = 168.0
SEED = 7
N_BOOT = 1000
FOLLOW_DAYS = 14
OPEN_STATES = {"Assigned", "Pending", "Work in Progress"}
REPORT_DIR = "issue_b_measure_v3"


def out_dir():
    """reports/issue_b_measure_v3/."""
    p = paths.get_reports_dir() / REPORT_DIR
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    """Print and append to reports/issue_b_measure_v3/run.log; stops (exit 2) when free disk is under 15 GB."""
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with (out_dir() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if shutil.disk_usage(paths.get_results_dir()).free / 1e9 < 15.0:
        raise SystemExit("STOP: free disk is under 15 GB")


# --------------------------------------------------------------------------------------------- tickets: states and open/closed

def ticket_columns(tks: set, cols: List[str], first_week: int = 5, last_week: int = 37) -> pd.DataFrame:
    """Columns of the stored ticket files (first_week up to W37, the week that holds the last validation window day) for the tickets with the given hashed ids; nothing else is kept."""
    out = []
    for w in range(first_week, last_week + 1):
        f = paths.get_ticket_store() / f"2026-W{w:02d}.parquet"
        x = pd.read_parquet(f, columns=["number"] + cols)
        x["tk"] = [pc_key(n, "tk") for n in x["number"]]
        out.append(x[x["tk"].isin(tks)].drop(columns="number"))
    return pd.concat(out).drop_duplicates("tk").reset_index(drop=True)


def open_forever_set(P: pd.DataFrame) -> set:
    """Hashed ids of tickets with no resolved time whose state says the work is still open (Assigned, Pending, Work in Progress); Canceled/Resolved-without-time tickets are treated as closed."""
    nat = P[pd.to_datetime(P["resolved"]).isna()]
    s = ticket_columns(set(nat["tk"]), ["state"])
    return set(s.loc[s["state"].isin(OPEN_STATES), "tk"])


def open_at(P: pd.DataFrame, x, forever: set) -> np.ndarray:
    """Which tickets of P were open at time x (array or scalar, aligned with P): opened before x and (resolved after x, or never resolved and still open by state)."""
    op = pd.to_datetime(P["opened"]).to_numpy()
    rs = pd.to_datetime(P["resolved"])
    nat = rs.isna().to_numpy()
    res = rs.to_numpy()
    xx = np.asarray(x, dtype="datetime64[ns]")
    return (op < xx) & ((~nat & (res > xx)) | (nat & P["tk"].isin(forever).to_numpy()))


def followup_flags(d: M2.Data, forever: set) -> pd.DataFrame:
    """Per window ticket: FOLLOW-UP if the same PC had a ticket of the same issue that was open when it opened, or opened in the previous 14 days (any issue it shares counts)."""
    P = d.P
    by_pc = {pc: g for pc, g in P.groupby("pc")}
    k = d.k
    f_any = np.zeros(len(d.t), bool)
    f_issue = np.zeros((len(d.t), k), bool)
    why_open = np.zeros(len(d.t), bool)
    why_open_stale = np.zeros(len(d.t), bool)
    for n, r in enumerate(d.t.itertuples()):
        g = by_pc.get(r.pc)
        if g is None:
            continue
        g = g[(pd.to_datetime(g["opened"]) < r.opened) & (g["tk"] != r.tk)]
        if g.empty:
            continue
        op = pd.to_datetime(g["opened"])
        recent = (op >= r.opened - timedelta(days=FOLLOW_DAYS)).to_numpy()
        opn = open_at(g, np.datetime64(r.opened), forever)
        F = g[d.tcols].to_numpy(bool)
        tf = d.tflag[n]
        hit = (recent | opn)[:, None] & F & tf[None, :]
        f_issue[n] = hit.any(0)
        f_any[n] = f_issue[n].any()
        if f_any[n]:
            rec_hit = (recent[:, None] & F & tf[None, :]).any()
            if not rec_hit:
                why_open[n] = True
                o_hit = (opn[:, None] & F & tf[None, :]).any(1)
                why_open_stale[n] = bool(pd.to_datetime(g["resolved"]).isna().to_numpy()[o_hit].all())
    return pd.DataFrame({"follow_up": f_any, "only_through_open_ticket": why_open, "only_through_never_resolved_open_ticket": why_open_stale}).join(
        pd.DataFrame(f_issue, columns=[f"fu{i}" for i in range(k)]))


# --------------------------------------------------------------------------------------------- A. technician time field

TIME_WORDS = re.compile(r"durat|time|busin|calend|effort|work|elapsed", re.I)
NOTE_STAMP = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) - ")


def _num_hours(s: pd.Series) -> Optional[pd.Series]:
    """Numeric value in hours when most non-empty values read as 'number [unit]'; None otherwise."""
    ne = s.dropna().astype(str).str.strip()
    ne = ne[ne != ""]
    if ne.empty:
        return None
    m = ne.str.extract(r"^\s*([0-9][0-9.,]*)\s*(minutes?|mins?|hours?|hrs?|days?|seconds?)?\s*$", flags=re.I)
    if m[0].notna().mean() < 0.8:
        return None
    v = pd.to_numeric(m[0].str.replace(",", ""), errors="coerce")
    unit = m[1].fillna("").str.lower()
    fac = np.where(unit.str.startswith("min"), 1 / 60, np.where(unit.str.startswith("h"), 1.0, np.where(unit.str.startswith("d"), 24.0, np.where(unit.str.startswith("sec"), 1 / 3600, np.nan))))
    # a bare number has no unit: kept as a plain number (reported 'as stored')
    out = pd.Series(np.where(np.isnan(fac), np.nan, v * fac), index=ne.index)
    bare = unit == ""
    return out if (~bare).mean() > 0.5 else None


def _corr(x: pd.Series, y: pd.Series) -> Dict[str, Any]:
    ok = x.notna() & y.notna()
    n = int(ok.sum())
    if n < 5 or x[ok].nunique() < 2:
        return {"n_pairs": n, "pearson": np.nan, "spearman": np.nan}
    return {"n_pairs": n, "pearson": float(np.corrcoef(x[ok], y[ok])[0, 1]), "spearman": float(x[ok].rank().corr(y[ok].rank()))}


def work_time_field(d: M2.Data) -> pd.DataFrame:
    """Every column of the tickets table whose name suggests work time, and the alternatives derived from times that exist, for the validation (window) tickets."""
    import glob
    import pyarrow.parquet as pq
    names = pq.read_schema(sorted(glob.glob(str(paths.get_ticket_store() / "2026-W*.parquet")))[0]).names
    cand = [c for c in names if TIME_WORDS.search(c) and c not in ("opened_at", "resolved_at", "sys_created_on", "sys_updated_on", "closed_at", "sys_created_by", "u_function_impact_type")]
    extra = ["closed_at", "sys_updated_on", "opened_at", "resolved_at"]
    X = ticket_columns(set(d.t["tk"]), list(dict.fromkeys(cand + extra)), first_week=32)
    T = d.t[["tk", "res_hours", "hours"]].merge(X, on="tk", how="left")
    opened = pd.to_datetime(T["opened_at"], errors="coerce")
    res_h, cap_h = T["res_hours"], T["hours"]
    rows = []

    def add(name: str, kind: str, series: Optional[pd.Series], nonempty: pd.Series, unit: str, note: str = "") -> None:
        r = {"column": name, "kind": kind, "tickets": len(T), "share_non_empty": float(nonempty.mean()), "non_empty_tickets": int(nonempty.sum()), "unit_of_median_mean": unit}
        if series is not None and series.notna().sum() > 0:
            s = series.dropna()
            r.update(median=float(s.median()), mean=float(s.mean()))
            r.update({f"{k}_vs_opened_to_resolved": v for k, v in _corr(series, res_h).items()})
            r["pearson_vs_capped_hours"] = _corr(series, cap_h)["pearson"]
        else:
            r.update(median=np.nan, mean=np.nan, n_pairs_vs_opened_to_resolved=0, pearson_vs_opened_to_resolved=np.nan, spearman_vs_opened_to_resolved=np.nan, pearson_vs_capped_hours=np.nan)
        r["note"] = note
        rows.append(r)

    for c in cand:
        s = T[c]
        ne = s.notna() & (s.astype(str).str.strip() != "")
        if c == "work_notes":
            txt = s.fillna("").astype(str)
            n_ent = txt.map(lambda z: len(NOTE_STAMP.findall(z))).astype(float).where(ne)
            add("work_notes: number of time-stamped entries", "derived from text (counts only, no text kept)", n_ent, ne, "entries", "an activity trace, not time worked")
            stamps = txt.map(lambda z: [pd.Timestamp(x) for x in NOTE_STAMP.findall(z)])
            first = stamps.map(lambda z: min(z) if z else pd.NaT)
            last = stamps.map(lambda z: max(z) if z else pd.NaT)
            span = (pd.to_datetime(last) - pd.to_datetime(first)).dt.total_seconds() / 3600
            add("work_notes: hours from first to last entry", "derived from text", span.where(ne & span.notna()), ne & span.notna(), "hours", "span of activity, includes waiting time; 0 when there is one entry")
            lastopen = (pd.to_datetime(last) - opened).dt.total_seconds() / 3600
            add("work_notes: hours from opening to last entry", "derived from text", lastopen.where(ne & lastopen.notna()), ne & lastopen.notna(), "hours", "")
            continue
        hrs = _num_hours(s)
        if hrs is not None:
            add(c, "number with unit", hrs.reindex(T.index), ne, "hours (converted)")
            continue
        dt = pd.to_datetime(s.where(ne), errors="coerce")
        if ne.sum() and dt[ne].notna().mean() > 0.8:
            add(c, "date-time", ((dt - opened).dt.total_seconds() / 3600), ne, "hours after opening")
            continue
        add(c, "text / label", None, ne, "not numeric")
    for c, lab in (("closed_at", "closed_at minus opened_at"), ("sys_updated_on", "sys_updated_on minus opened_at (last update)")):
        dt = pd.to_datetime(T[c], errors="coerce")
        add(lab, "alternative: elapsed time between two stamps", (dt - opened).dt.total_seconds() / 3600, dt.notna(), "hours", "calendar time of the ticket, not work")
    add("resolved_at minus opened_at (the hours definition used everywhere)", "reference", res_h, res_h.notna(), "hours (uncapped)", "capped at 7 days in the measures")
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------- alert rules

class Base:
    """One alert rule on one Saturday: candidate PCs with weights, the issue each names, the order they are flagged in, and how tickets find their candidate."""

    def __init__(self, kind: str, w, pcid, name_p, order, mode, pos_of, fw, fpc, rank_all=None, rank_full=True):
        self.kind, self.w, self.pcid, self.name_p, self.order, self.mode, self.pos_of, self.fw, self.fpc = kind, w, pcid, name_p, order, mode, pos_of, fw, fpc
        self.rank_all, self.rank_full = rank_all, rank_full


class SatSet3(SatSet):
    """SatSet with the fleet (for the share budget), the ticket's day of the window and the rank of each issue at the ticket's PC (naming)."""

    def __init__(self, base: Base, tick, tpos, tflag, thours, tpcid, thas, tday, trank):
        super().__init__(base.w, base.pcid, base.name_p, tick, base.order, base.mode, tpos, tflag, thours, tpcid, thas)
        self.fw, self.fpc, self.tday, self.rank_full = base.fw, base.fpc, tday, base.rank_full
        self.trank = trank
        if trank is not None:
            tf = tflag.astype(bool)
            self.h1 = (tf & (trank == 0)).any(1).astype(float)
            self.h3 = (tf & (trank < 3)).any(1).astype(float)
            self.i1 = (tf & (trank == 0)).astype(float)
            self.i3 = (tf & (trank < 3)).astype(float)
            self.tf = tf.astype(float)
        self.oh_day = np.eye(7)[np.clip(tday, 0, 6)]


def ranks_of(S: np.ndarray) -> np.ndarray:
    """Rank (0 = highest) of every column in every row."""
    order = np.argsort(-S, axis=1, kind="mergesort")
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(S.shape[1])[None, :].repeat(len(S), 0), axis=1)
    return rank.astype(np.int16)


def model_bases(d: M2.Data, SC: np.ndarray) -> List[Base]:
    """Alert = the PC's highest-scored issue (SC = raw scores, or scores x mean hours of the issue); PCs flagged from the highest score down."""
    out = []
    rd = pd.to_datetime(d.rows["ref_day"]).to_numpy()
    for S in d.sats:
        idx = np.flatnonzero(rd == np.datetime64(S))
        sub = SC[idx]
        j = np.argmax(sub, axis=1)
        top = sub[np.arange(len(sub)), j]
        pos = pd.Series(np.arange(len(idx)), index=idx)
        w = d.rows["weight"].to_numpy(float)[idx]
        pcid = d.rows_pcid[idx]
        out.append(Base("model", w, pcid, one_hot(j, d.k), np.argsort(-top, kind="mergesort"), "top", lambda tt, pos=pos: pos.reindex(tt["row"].to_numpy()).fillna(-1).astype(int).to_numpy(), w, pcid,
                        rank_all=ranks_of(sub)))
    return out


def random_bases(d: M2.Data, kind: str) -> List[Base]:
    """r2 / r3: random PCs (expected values), naming the most common training issue / a random issue."""
    out = []
    rd = pd.to_datetime(d.rows["ref_day"]).to_numpy()
    for S in d.sats:
        idx = np.flatnonzero(rd == np.datetime64(S))
        pos = pd.Series(np.arange(len(idx)), index=idx)
        w = d.rows["weight"].to_numpy(float)[idx]
        pcid = d.rows_pcid[idx]
        np_ = one_hot(np.full(len(idx), d.train_order[0]), d.k) if kind == "r2" else np.full((len(idx), d.k), 1.0 / d.k)
        out.append(Base(kind, w, pcid, np_, None, "frac", lambda tt, pos=pos: pos.reindex(tt["row"].to_numpy()).fillna(-1).astype(int).to_numpy(), w, pcid))
    return out


def recent_candidates(d: M2.Data, forever: set) -> List[pd.DataFrame]:
    """r1 candidates per Saturday: eligible PCs (registry population, 7 days of readings in the window) with a ticket of the 8 issues in the 28 days before S, the issue named = the first (training
    order) of the most recent ticket's issues; column `skip` marks the PCs with an open ticket of that issue at S (r1-new skips them)."""
    import duckdb
    con = duckdb.connect()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet") if p.stem <= "2026-W36")
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    c = FR.cfg()
    res = []
    for S in d.sats:
        prev = d.P[(d.P["day"] >= S - timedelta(days=28)) & (d.P["day"] < S)].copy()
        prev = prev.sort_values("opened", ascending=False).drop_duplicates("pc")
        prev = prev[prev["pc"].isin(pop)]
        end = S - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        con.register("cand", prev[["pc"]].rename(columns={"pc": "pc_key"}))
        cov = con.execute(f"SELECT t.pc_key, count(DISTINCT CAST(t.date AS DATE)) AS days FROM read_parquet({files}) t JOIN cand USING (pc_key) "
                          f"WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1 HAVING count(DISTINCT CAST(t.date AS DATE)) >= {int(c['min_days'])}").df()
        prev = prev[prev["pc"].isin(set(cov["pc_key"]))].reset_index(drop=True)
        prev["named"] = [int(np.flatnonzero(r)[np.argsort([d.train_order.index(i) for i in np.flatnonzero(r)])[0]]) for r in prev[d.tcols].to_numpy(bool)]
        # open ticket of the named issue at S?
        hist = d.P[d.P["opened"] < S][["tk", "pc", "opened", "resolved"] + d.tcols]
        hist = hist[hist["pc"].isin(set(prev["pc"]))]
        hist = hist.merge(prev[["pc", "named"]], on="pc")
        isn = np.take_along_axis(hist[d.tcols].to_numpy(bool), hist["named"].to_numpy()[:, None], 1)[:, 0]
        opn = open_at(hist, np.datetime64(S), forever) & isn
        prev["skip"] = prev["pc"].isin(set(hist.loc[opn, "pc"]))
        prev["S"] = S
        res.append(prev)
        log(f"r1 {FR.week_label(int(S.isocalendar()[1]))}: candidates {len(prev)}, with an open ticket of the named issue at S {int(prev['skip'].sum())}")
    return res


def recent_bases(d: M2.Data, cands: List[pd.DataFrame], skip_open: bool) -> List[Base]:
    """r1 (all candidates) or r1-new (candidates without an open ticket of the named issue at S), flagged most recent ticket first."""
    out = []
    rd = pd.to_datetime(d.rows["ref_day"]).to_numpy()
    for S, prev in zip(d.sats, cands):
        if skip_open:
            prev = prev[~prev["skip"]].reset_index(drop=True)
        idx = np.flatnonzero(rd == np.datetime64(S))
        pcid = d.pcindex.reindex(prev["pc"]).to_numpy()
        score = pd.to_datetime(prev["opened"]).astype("int64").to_numpy().astype(float)
        pos = pd.Series(np.arange(len(prev)), index=prev["pc"].to_numpy())
        rank_all = np.full((len(prev), d.k), 99, dtype=np.int16)
        rank_all[np.arange(len(prev)), prev["named"].to_numpy()] = 0
        out.append(Base("r1", np.ones(len(prev)), pcid, one_hot(prev["named"].to_numpy(), d.k), np.argsort(-score, kind="mergesort"), "top",
                        lambda tt, pos=pos: pos.reindex(tt["pc"].to_numpy()).fillna(-1).astype(int).to_numpy(), d.rows["weight"].to_numpy(float)[idx], d.rows_pcid[idx], rank_all=rank_all, rank_full=False))
    return out


def make_sets(d: M2.Data, bases: List[Base], tmask: np.ndarray) -> List[SatSet3]:
    """The Saturdays of one rule seen through a ticket subset (all tickets, or NEW tickets only)."""
    out = []
    for S, b in zip(d.sats, bases):
        tt = d.t[(d.t["sat"] == S) & tmask]
        tpos = b.pos_of(tt)
        tflag = d.tflag[tt.index]
        tick = np.zeros((len(b.w), d.k), dtype=bool)
        for i, p_ in enumerate(tpos):
            if p_ >= 0:
                tick[p_] |= tflag[i]
        trank = None
        if b.rank_all is not None:
            trank = np.where((tpos >= 0)[:, None], b.rank_all[np.clip(tpos, 0, None)], 99)
        tday = (tt["day"] - S).dt.days.to_numpy()
        out.append(SatSet3(b, tick, tpos, tflag, tt["hours"].to_numpy(), d.t_pcid[tt.index], (tt["row"].to_numpy() >= 0).astype(float), tday, trank))
    return out


# --------------------------------------------------------------------------------------------- measures

SCALAR = ("alerts", "right", "rightpc", "tickets_all", "tickets_row", "caught", "hours_all", "hours_caught", "n_flag", "flag_h1", "flag_h3", "all_n", "all_h1", "all_h3")
VECT = ("flag_i", "flag_h1_i", "flag_h3_i", "all_i", "all_h1_i", "all_h3_i", "alerts_i", "right_i", "caught_i", "hours_caught_i")


def evaluate3(sets: List[SatSet3], pct: float, mult: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
    """Alerts, RIGHT, tickets, hours, the day of the window, and the naming counts for one share budget (pct % of the fleet each Saturday); mult = [resamples, PCs] multiplicities."""
    R = 1 if mult is None else mult.shape[0]
    k = len(sets[0].name_p[0])
    o: Dict[str, np.ndarray] = {x: np.zeros(R) for x in SCALAR}
    o.update({x: np.zeros((R, k)) for x in VECT})
    o["caught_day"], o["hours_day"] = np.zeros((R, 7)), np.zeros((R, 7))
    for sd in sets:
        m = np.ones((R, len(sd.w))) if mult is None else mult[:, sd.pcid].astype(np.float64)
        W = sd.w[None, :] * m
        fleet = np.full(R, sd.fw.sum()) if mult is None else (sd.fw[None, :] * mult[:, sd.fpc]).sum(1)
        budget = (pct / 100.0 * fleet)[:, None]
        if sd.mode == "top":
            Ws = W[:, sd.order]
            c = np.cumsum(Ws, axis=1)
            inc = np.zeros_like(W)
            inc[:, sd.order] = np.clip(budget - (c - Ws), 0, Ws)
        else:
            inc = W * np.minimum(1.0, budget / np.maximum(W.sum(1, keepdims=True), 1e-12))
        o["alerts"] += inc.sum(1)
        o["right"] += (inc * sd.rp[None, :]).sum(1)
        o["rightpc"] += (inc * sd.anyt[None, :]).sum(1)
        mt = np.ones((R, len(sd.tpcid))) if mult is None else mult[:, sd.tpcid].astype(np.float64)
        o["tickets_all"] += mt.sum(1)
        o["hours_all"] += (mt * sd.thours[None, :]).sum(1)
        o["tickets_row"] += (mt * sd.thas[None, :]).sum(1)
        ok = sd.tpos >= 0
        fm = inc / np.maximum(sd.w[None, :], 1e-12)
        ft = fm[:, sd.tpos[ok]]
        caught = ft * sd.q[ok][None, :]
        o["caught"] += caught.sum(1)
        o["hours_caught"] += (caught * sd.thours[ok][None, :]).sum(1)
        o["alerts_i"] += inc @ sd.name_p
        o["right_i"] += inc @ (sd.name_p * sd.tick)
        hit_i = sd.name_p[sd.tpos[ok]] * sd.tflag[ok]
        o["caught_i"] += ft @ hit_i
        o["hours_caught_i"] += (ft * sd.thours[ok][None, :]) @ hit_i
        o["caught_day"] += caught @ sd.oh_day[ok]
        o["hours_day"] += (caught * sd.thours[ok][None, :]) @ sd.oh_day[ok]
        if sd.trank is not None:
            o["n_flag"] += ft.sum(1)
            o["flag_h1"] += ft @ sd.h1[ok]
            o["flag_h3"] += ft @ sd.h3[ok]
            o["flag_i"] += ft @ sd.tf[ok]
            o["flag_h1_i"] += ft @ sd.i1[ok]
            o["flag_h3_i"] += ft @ sd.i3[ok]
            ma = mt[:, ok]
            o["all_n"] += ma.sum(1)
            o["all_h1"] += ma @ sd.h1[ok]
            o["all_h3"] += ma @ sd.h3[ok]
            o["all_i"] += ma @ sd.tf[ok]
            o["all_h1_i"] += ma @ sd.i1[ok]
            o["all_h3_i"] += ma @ sd.i3[ok]
    return o


def _div(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1), np.nan)


def derive(o: Dict[str, np.ndarray], rank_full: bool = True) -> Dict[str, np.ndarray]:
    """Headline figures (arrays over the replicates) from the accumulated counts."""
    a = o["alerts"]
    r: Dict[str, np.ndarray] = {"alerts": a, "right_alerts": o["right"], "precision": _div(o["right"], a), "issue_accuracy": _div(o["right"], o["rightpc"]),
                                "tickets_caught": o["caught"], "caught_per_alert": _div(o["caught"], a), "recall_all": _div(o["caught"], o["tickets_all"]), "recall_with_row": _div(o["caught"], o["tickets_row"]),
                                "hours_caught": o["hours_caught"], "hours_share": _div(o["hours_caught"], o["hours_all"])}
    mh = _div(o["hours_caught"], o["caught"])
    r["mean_hours_per_caught_ticket"] = mh
    for mi in MINUTES:
        r[f"break_even_precision_{mi}min"] = _div(np.full_like(mh, mi / 60.0), mh)
        r[f"net_hours_{mi}min"] = o["hours_caught"] - a * mi / 60.0
    cd, hd = o["caught_day"], o["hours_day"]
    r["warning_share_3d_plus"] = _div(cd[:, 3:].sum(1), o["caught"])
    r["warning_hours_3d_plus"] = hd[:, 3:].sum(1)
    r["warning_hours_share_3d_plus"] = _div(hd[:, 3:].sum(1), o["hours_caught"])
    for j in range(7):
        r[f"caught_day{j}"] = cd[:, j]
    r["named_top1_caught_pcs"] = _div(o["flag_h1"], o["n_flag"])
    r["named_top3_caught_pcs"] = _div(o["flag_h3"], o["n_flag"]) if rank_full else np.full_like(a, np.nan)
    r["named_top1_all_tickets"] = _div(o["all_h1"], o["all_n"])
    r["named_top3_all_tickets"] = _div(o["all_h3"], o["all_n"]) if rank_full else np.full_like(a, np.nan)
    with np.errstate(all="ignore"):
        r["named_top1_avg8_caught_pcs"] = np.nanmean(_div(o["flag_h1_i"], o["flag_i"]), axis=1)
        r["named_top3_avg8_caught_pcs"] = np.nanmean(_div(o["flag_h3_i"], o["flag_i"]), axis=1) if rank_full else np.full_like(a, np.nan)
        r["named_top1_avg8_all_tickets"] = np.nanmean(_div(o["all_h1_i"], o["all_i"]), axis=1)
        r["named_top3_avg8_all_tickets"] = np.nanmean(_div(o["all_h3_i"], o["all_i"]), axis=1) if rank_full else np.full_like(a, np.nan)
    return r


class Setup:
    """Everything the run needs, built once."""

    def __init__(self):
        log("measure v3: loading rows, tickets and saved predictions (measure_v2.Data)")
        self.d = d = M2.Data()
        self.forever = open_forever_set(d.P)
        self.fu = followup_flags(d, self.forever)
        d.t = d.t.join(self.fu)
        self.new_mask = ~d.t["follow_up"].to_numpy()
        self.all_mask = np.ones(len(d.t), bool)
        log(f"tickets in the windows {len(d.t)}; follow-ups {int(d.t['follow_up'].sum())}; NEW {int(self.new_mask.sum())}")
        tr = pd.read_parquet(FR.frame_dir() / "rows_train.parquet", columns=["ref_day", "purged"])
        self.train_sats = sorted(pd.to_datetime(tr.loc[~tr["purged"], "ref_day"]).unique())
        P = d.P.copy()
        P["sat"] = pd.to_datetime(P["day"]).pipe(lambda x: x - pd.to_timedelta((x.dt.weekday - 5) % 7, unit="D"))
        P["hours"] = P["res_hours"].clip(upper=CAP_HOURS).fillna(0.0)
        P = P[P["sat"].isin(set(pd.to_datetime(self.train_sats)))]
        self.train_tickets = len(P)
        self.mean_hours = np.array([float(P.loc[P[c].astype(bool), "hours"].mean()) for c in d.tcols])
        log("mean capped hours per issue in the training block (post-purge Saturdays): " + ", ".join(f"{d.targets[i]} {self.mean_hours[i]:.1f}" for i in range(d.k)))
        self.cands = recent_candidates(d, self.forever)
        self.rules: Dict[str, List[Base]] = {}
        self.meta_rule: Dict[str, Dict[str, str]] = {}
        for algo, lab in (("random_forest", "RF"), ("xgboost", "XGB")):
            S = d.score[algo]
            self.rules[f"{lab} raw"] = model_bases(d, S)
            self.rules[f"{lab} value"] = model_bases(d, S * self.mean_hours[None, :])
        self.rules["r1"] = recent_bases(d, self.cands, False)
        self.rules["r1-new"] = recent_bases(d, self.cands, True)
        self.rules["r2"] = random_bases(d, "r2")
        self.rules["r3"] = random_bases(d, "r3")
        self.views: Dict[tuple, List[SatSet3]] = {}
        for name, bases in self.rules.items():
            for sub, mask in (("all", self.all_mask), ("new", self.new_mask)):
                self.views[(name, sub)] = make_sets(d, bases, mask)

    def rank_full(self, name: str) -> bool:
        return self.rules[name][0].rank_full


def point_table(su: Setup) -> pd.DataFrame:
    """Every rule x ticket subset x share budget: headline figures, lift over r3 and the net-hours marks."""
    rows = []
    for (name, sub), sets in su.views.items():
        for pct in PCTS:
            o = evaluate3(sets, pct)
            r = {k: float(v[0]) for k, v in derive(o, su.rank_full(name)).items()}
            rows.append({"rule": name, "subset": sub, "flag_share_pct": pct, **r})
    T = pd.DataFrame(rows)
    r3 = T[T["rule"] == "r3"].set_index(["subset", "flag_share_pct"])
    T["lift_tickets_over_r3"] = [c / r3.loc[(s, p), "tickets_caught"] if r3.loc[(s, p), "tickets_caught"] > 0 else np.nan for c, s, p in zip(T["tickets_caught"], T["subset"], T["flag_share_pct"])]
    T["lift_hours_over_r3"] = [c / r3.loc[(s, p), "hours_caught"] if r3.loc[(s, p), "hours_caught"] > 0 else np.nan for c, s, p in zip(T["hours_caught"], T["subset"], T["flag_share_pct"])]
    T["alerts_per_saturday"] = T["alerts"] / len(su.d.sats)
    for mi in MINUTES:
        T[f"net_positive_{mi}min"] = T[f"net_hours_{mi}min"] > 0
        best = T.groupby(["rule", "subset"])[f"net_hours_{mi}min"].transform("max")
        T[f"largest_net_hours_{mi}min"] = np.isclose(T[f"net_hours_{mi}min"], best)
    return T


def bootstrap(su: Setup, pcts=HEAD) -> pd.DataFrame:
    """95% intervals (PCs resampled 1,000 times, seed 7) for every derived figure of every rule x subset at the headline budgets."""
    d = su.d
    keys = list(su.views)
    acc: Dict[tuple, Dict[str, List[np.ndarray]]] = {(k_, p): {} for k_ in keys for p in pcts}
    rng = np.random.RandomState(SEED)
    chunk = 100
    for c in range(N_BOOT // chunk):
        mult = rng.poisson(1.0, size=(chunk, d.npc)).astype(np.uint8)
        for k_ in keys:
            for p in pcts:
                o = evaluate3(su.views[k_], p, mult)
                for x, v in o.items():
                    acc[(k_, p)].setdefault(x, []).append(v)
        log(f"bootstrap chunk {c + 1}/{N_BOOT // chunk}")
    rows = []
    cat = {kp: {x: np.concatenate(v) for x, v in a.items()} for kp, a in acc.items()}
    pts = {kp: evaluate3(su.views[kp[0]], kp[1]) for kp in cat}
    for (k_, p), o in cat.items():
        dv = derive(o, su.rank_full(k_[0]))
        r3o, pr3 = cat[(("r3", k_[1]), p)], pts[(("r3", k_[1]), p)]
        dv["lift_tickets_over_r3"] = _div(o["caught"], r3o["caught"])
        dv["lift_hours_over_r3"] = _div(o["hours_caught"], r3o["hours_caught"])
        pt = derive(pts[(k_, p)], su.rank_full(k_[0]))
        pt["lift_tickets_over_r3"] = _div(pts[(k_, p)]["caught"], pr3["caught"])
        pt["lift_hours_over_r3"] = _div(pts[(k_, p)]["hours_caught"], pr3["hours_caught"])
        for x, v in dv.items():
            vv = v[np.isfinite(v)]
            rows.append({"rule": k_[0], "subset": k_[1], "flag_share_pct": p, "measure": x, "point": float(pt[x][0]), "ci_low": float(np.percentile(vv, 2.5)) if len(vv) else np.nan,
                         "ci_high": float(np.percentile(vv, 97.5)) if len(vv) else np.nan, "resamples": int(len(vv))})
    # follow-up share of the tickets caught (all vs NEW)
    for name in su.rules:
        for p in pcts:
            a_, n_ = cat[((name, "all"), p)], cat[((name, "new"), p)]
            v = 1.0 - _div(n_["caught"], a_["caught"])
            pa, pn = pts[((name, "all"), p)]["caught"], pts[((name, "new"), p)]["caught"]
            vv = v[np.isfinite(v)]
            rows.append({"rule": name, "subset": "all", "flag_share_pct": p, "measure": "follow_up_share_of_caught_tickets", "point": float(1.0 - pn[0] / pa[0]) if pa[0] > 0 else np.nan,
                         "ci_low": float(np.percentile(vv, 2.5)) if len(vv) else np.nan, "ci_high": float(np.percentile(vv, 97.5)) if len(vv) else np.nan, "resamples": int(len(vv))})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------- E. calibration

def wquantile_bins(x: np.ndarray, w: np.ndarray, nb: int = 10) -> np.ndarray:
    """Bin number (0..nb-1) of each value by weighted quantiles of x."""
    o = np.argsort(x, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    b = np.minimum((cw - 1e-12) * nb, nb - 1e-9).astype(int)
    out = np.empty(len(x), int)
    out[o] = b
    return out


def calibration(d: M2.Data):
    """Brier score per issue and overall, and reliability tables, for the best random forest and XGBoost on the weighted validation rows."""
    w = d.rows["weight"].to_numpy(float)
    y7 = d.tick.astype(float)
    y14 = d.rows[d.tcols].to_numpy(float)
    brier, rel_pool, rel_issue = [], [], []
    for algo in ("random_forest", "xgboost"):
        S = d.score[algo]
        for lab, Y in (("ticket in the 7-day window (v3 window)", y7), ("label of the frame (14 days)", y14)):
            per = []
            for i, issue in enumerate(d.targets):
                s, y = S[:, i], Y[:, i]
                prev = (w * y).sum() / w.sum()
                bs = float((w * (s - y) ** 2).sum() / w.sum())
                base = float(prev * (1 - prev))
                per.append(bs)
                brier.append({"algorithm": algo, "outcome": lab, "issue": issue, "brier": bs, "brier_of_constant_prevalence": base, "skill_vs_constant": 1 - bs / base if base > 0 else np.nan,
                              "mean_predicted": float((w * s).sum() / w.sum()), "observed_rate": float(prev)})
            brier.append({"algorithm": algo, "outcome": lab, "issue": "overall (average of the 8 issues)", "brier": float(np.mean(per)),
                          "brier_of_constant_prevalence": float(np.mean([r["brier_of_constant_prevalence"] for r in brier[-8:]])),
                          "skill_vs_constant": 1 - float(np.mean(per)) / float(np.mean([r["brier_of_constant_prevalence"] for r in brier[-8:]])),
                          "mean_predicted": float(np.mean([r["mean_predicted"] for r in brier[-8:]])), "observed_rate": float(np.mean([r["observed_rate"] for r in brier[-8:]]))})
        # reliability: pooled over issues, then per issue
        sp, wp = S.ravel(), np.repeat(w, S.shape[1])
        ypool7, ypool14 = y7.ravel(), y14.ravel()
        b = wquantile_bins(sp, wp)
        for j in range(10):
            mk = b == j
            rel_pool.append({"algorithm": algo, "bin": j + 1, "mean_predicted": float((wp[mk] * sp[mk]).sum() / wp[mk].sum()), "observed_rate_7d_window": float((wp[mk] * ypool7[mk]).sum() / wp[mk].sum()),
                             "observed_rate_14d_label": float((wp[mk] * ypool14[mk]).sum() / wp[mk].sum()), "weighted_count": float(wp[mk].sum()), "rows": int(mk.sum())})
        for i, issue in enumerate(d.targets):
            bi = wquantile_bins(S[:, i], w)
            for j in range(10):
                mk = bi == j
                if mk.sum() == 0:
                    continue
                rel_issue.append({"algorithm": algo, "issue": issue, "bin": j + 1, "mean_predicted": float((w[mk] * S[mk, i]).sum() / w[mk].sum()),
                                  "observed_rate_7d_window": float((w[mk] * y7[mk, i]).sum() / w[mk].sum()), "observed_rate_14d_label": float((w[mk] * y14[mk, i]).sum() / w[mk].sum()),
                                  "weighted_count": float(w[mk].sum()), "rows": int(mk.sum())})
    return pd.DataFrame(brier), pd.DataFrame(rel_pool), pd.DataFrame(rel_issue)


def brier_intervals(d: M2.Data) -> pd.DataFrame:
    """95% intervals of the overall Brier score (7-day window outcome) by resampling PCs."""
    w = d.rows["weight"].to_numpy(float)
    y7 = d.tick.astype(float)
    pc = d.rows_pcid
    rng = np.random.RandomState(SEED)
    rows = []
    se = {a: ((d.score[a] - y7) ** 2).mean(1) for a in ("random_forest", "xgboost")}
    vals = {a: [] for a in se}
    for c in range(N_BOOT // 100):
        mult = rng.poisson(1.0, size=(100, d.npc)).astype(np.float64)
        ww = w[None, :] * mult[:, pc]
        for a in se:
            vals[a].append((ww * se[a][None, :]).sum(1) / ww.sum(1))
    for a, v in vals.items():
        v = np.concatenate(v)
        rows.append({"algorithm": a, "measure": "overall_brier_7d_window", "point": float((w * se[a]).sum() / w.sum()), "ci_low": float(np.percentile(v, 2.5)), "ci_high": float(np.percentile(v, 97.5)), "resamples": len(v)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------- run

def followup_tables(su: Setup, T: pd.DataFrame):
    """B: follow-up share of tickets and hours per issue, and of the tickets caught by r1, r1-new and the models."""
    d = su.d
    t = d.t
    rows = []
    hrs = t["hours"].to_numpy()
    for scope, mk in (("all window tickets", np.ones(len(t), bool)), ("tickets with a row", (t["row"] >= 0).to_numpy())):
        for i, issue in enumerate(d.targets):
            m = mk & d.tflag[:, i]
            f = t[f"fu{i}"].to_numpy(bool)
            rows.append({"scope": scope, "issue": issue, "tickets": int(m.sum()), "follow_up_tickets": int((m & f).sum()), "follow_up_share_of_tickets": float((m & f).sum() / m.sum()) if m.sum() else np.nan,
                         "hours": float(hrs[m].sum()), "follow_up_hours": float(hrs[m & f].sum()), "follow_up_share_of_hours": float(hrs[m & f].sum() / hrs[m].sum()) if hrs[m].sum() else np.nan})
        f = t["follow_up"].to_numpy(bool)
        rows.append({"scope": scope, "issue": "any of the 8 (ticket level)", "tickets": int(mk.sum()), "follow_up_tickets": int((mk & f).sum()), "follow_up_share_of_tickets": float((mk & f).sum() / mk.sum()),
                     "hours": float(hrs[mk].sum()), "follow_up_hours": float(hrs[mk & f].sum()), "follow_up_share_of_hours": float(hrs[mk & f].sum() / hrs[mk].sum())})
    per = pd.DataFrame(rows)
    ct = []
    for name in su.rules:
        for p in PCTS:
            a = T[(T["rule"] == name) & (T["subset"] == "all") & (T["flag_share_pct"] == p)].iloc[0]
            n = T[(T["rule"] == name) & (T["subset"] == "new") & (T["flag_share_pct"] == p)].iloc[0]
            ct.append({"rule": name, "flag_share_pct": p, "alerts": a["alerts"], "tickets_caught": a["tickets_caught"], "tickets_caught_new": n["tickets_caught"],
                       "follow_up_share_of_caught": 1 - n["tickets_caught"] / a["tickets_caught"] if a["tickets_caught"] > 0 else np.nan,
                       "hours_caught": a["hours_caught"], "hours_caught_new": n["hours_caught"], "follow_up_share_of_caught_hours": 1 - n["hours_caught"] / a["hours_caught"] if a["hours_caught"] > 0 else np.nan})
    return per, pd.DataFrame(ct)


def charts(T: pd.DataFrame) -> None:
    """Hours share, recall and net hours (30 min) against the flag share, all tickets."""
    g = T[T["subset"] == "all"]
    pal = {"RF raw": "#0072B2", "RF value": "#56B4E9", "XGB raw": "#D55E00", "XGB value": "#E69F00", "r1": "#009E73", "r1-new": "#117733", "r2": "#999999", "r3": "#444444"}
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
    for key, ax, yl, tt in (("hours_share", axs[0], "share of all hours caught", "Hours captured"), ("recall_all", axs[1], "share of the 1,787 tickets caught", "Tickets caught"),
                            ("net_hours_30min", axs[2], "net hours at 30 minutes per alert", "Net hours")):
        for name, col in pal.items():
            x = g[g["rule"] == name].sort_values("flag_share_pct")
            y = x[key] * (100 if key != "net_hours_30min" else 1)
            ax.plot(x["flag_share_pct"], y, marker="o", ms=3, color=col, lw=1.6, ls="--" if name in ("r2", "r3") else "-", label=name)
        ax.set_xscale("log")
        ax.set_xlabel("share of the fleet flagged each Saturday (%)")
        ax.set_ylabel(yl + (" (%)" if key != "net_hours_30min" else ""))
        ax.set_title(tt)
        ax.spines[["top", "right"]].set_visible(False)
    axs[2].axhline(0, color="#888", lw=0.8)
    axs[0].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out_dir() / "chart_hours_recall_net_by_flag_share.png", dpi=130)
    plt.close(fig)


def run() -> Dict[str, Any]:
    """Compute every table and write reports/issue_b_measure_v3/*.csv|png and docs/build_log/ISSUE_B_MEASURE_V3.csv."""
    su = Setup()
    d = su.d
    D = out_dir()
    # A
    A = work_time_field(d)
    A.to_csv(D / "a_work_time_columns.csv", index=False)
    log(f"A done: {len(A)} rows")
    # B, C, D
    T = point_table(su)
    T.to_csv(D / "c_d_all_rules_by_flag_share.csv", index=False)
    per, ct = followup_tables(su, T)
    per.to_csv(D / "b_follow_up_share_by_issue.csv", index=False)
    ct.to_csv(D / "b_follow_up_share_of_caught_tickets.csv", index=False)
    pd.DataFrame({"measure": ["window tickets", "follow-ups (any issue shared)", "NEW", "follow-ups through an open ticket only (no ticket of the issue in the previous 14 days)",
                              "of those, only through a ticket that was never resolved (state still open)", "never-resolved tickets of P treated as still open (state Assigned/Pending/WIP)"],
                  "value": [len(d.t), int(d.t["follow_up"].sum()), int((~d.t["follow_up"]).sum()), int(d.t["only_through_open_ticket"].sum()), int(d.t["only_through_never_resolved_open_ticket"].sum()), len(su.forever)]}
                 ).to_csv(D / "b_follow_up_definition_counts.csv", index=False)
    cols_c = ["rule", "subset", "flag_share_pct", "alerts", "alerts_per_saturday", "right_alerts", "tickets_caught", "recall_all", "recall_with_row", "hours_caught", "hours_share", "lift_tickets_over_r3", "lift_hours_over_r3"]
    T[cols_c].to_csv(D / "c_measure1_hours_captured.csv", index=False)
    cols_d = ["rule", "subset", "flag_share_pct", "alerts", "right_alerts", "precision", "caught_per_alert", "tickets_caught", "hours_caught", "mean_hours_per_caught_ticket"] + \
             [f"{x}_{mi}min" for mi in MINUTES for x in ("break_even_precision", "net_hours", "net_positive", "largest_net_hours")]
    T[cols_d].to_csv(D / "d_measure2_break_even.csv", index=False)
    log("C, D done")
    # E
    br, rp, ri = calibration(d)
    bi = brier_intervals(d)
    br.to_csv(D / "e_brier.csv", index=False)
    rp.to_csv(D / "e_reliability_pooled.csv", index=False)
    ri.to_csv(D / "e_reliability_per_issue.csv", index=False)
    bi.to_csv(D / "e_brier_intervals.csv", index=False)
    log("E done")
    # F, G from the point table
    f_cols = ["rule", "subset", "flag_share_pct", "tickets_caught"] + [f"caught_day{j}" for j in range(7)] + ["warning_share_3d_plus", "hours_caught", "warning_hours_3d_plus", "warning_hours_share_3d_plus"]
    T[T["flag_share_pct"].isin(HEAD)][f_cols].to_csv(D / "f_measure5_warning_time.csv", index=False)
    gr = []
    for name in ("RF raw", "RF value", "XGB raw", "XGB value", "r1", "r1-new"):
        for p in HEAD + ["all 1,345 tickets"]:
            if p == "all 1,345 tickets" and name.startswith("r1"):
                continue
            sets = su.views[(name, "all")]
            o = evaluate3(sets, HEAD[0] if p == "all 1,345 tickets" else p)
            tag = "caught_pcs" if p != "all 1,345 tickets" else "all_tickets"
            pre = "flag" if tag == "caught_pcs" else "all"
            n_all = float(o[f"{pre}_n" if pre == "all" else "n_flag"][0])
            rf = su.rank_full(name)
            row = {"rule": name, "ticket_group": f"tickets whose PC is in the top {p}% of the fleet" if tag == "caught_pcs" else "all tickets with a row", "tickets": n_all,
                   "top1_right_issue": float(o[f"{pre}_h1"][0] / n_all) if n_all else np.nan, "top3_right_issue": float(o[f"{pre}_h3"][0] / n_all) if (n_all and rf) else np.nan}
            for i, issue in enumerate(d.targets):
                ni = float(o[f"{pre}_i"][0, i])
                row[f"n_{issue}"] = ni
                row[f"top1_{issue}"] = float(o[f"{pre}_h1_i"][0, i] / ni) if ni else np.nan
                row[f"top3_{issue}"] = float(o[f"{pre}_h3_i"][0, i] / ni) if (ni and rf) else np.nan
            row["top1_average_over_8_issues"] = float(np.nanmean([row[f"top1_{x}"] for x in d.targets]))
            row["top3_average_over_8_issues"] = float(np.nanmean([row[f"top3_{x}"] for x in d.targets])) if rf else np.nan
            gr.append(row)
    pd.DataFrame(gr).to_csv(D / "g_measure6_issue_naming.csv", index=False)
    log("F, G done")
    pi = []
    for name in su.rules:
        for p in HEAD:
            o = evaluate3(su.views[(name, "all")], p)
            for i, issue in enumerate(d.targets):
                pi.append({"rule": name, "flag_share_pct": p, "issue": issue, "alerts_naming_it": float(o["alerts_i"][0, i]), "right_alerts": float(o["right_i"][0, i]), "tickets_caught": float(o["caught_i"][0, i]),
                           "hours_caught": float(o["hours_caught_i"][0, i]), "tickets_of_issue_in_windows": float(o["tickets_all"][0] and su.d.tflag[:, i].sum())})
    pd.DataFrame(pi).to_csv(D / "i_per_issue_alerts_and_caught.csv", index=False)
    # H
    H = bootstrap(su)
    H.to_csv(D / "h_intervals_1pct_5pct.csv", index=False)
    log("H done")
    charts(T)
    T.to_csv(paths.get_build_log_dir() / "ISSUE_B_MEASURE_V3.csv", index=False)
    meta = {"mean_hours_per_issue_training": {d.targets[i]: float(su.mean_hours[i]) for i in range(d.k)}, "training_saturdays_used": [str(pd.Timestamp(x).date()) for x in su.train_sats], "training_tickets": su.train_tickets,
            "best_settings": d.best, "tickets": int(len(d.t)), "tickets_with_row": int((d.t["row"] >= 0).sum()), "follow_ups": int(d.t["follow_up"].sum()),
            "hours_capped_all": float(d.t["hours"].sum()), "hours_capped_with_row": float(d.t.loc[d.t["row"] >= 0, "hours"].sum()),
            "fleet_weight_by_saturday": {str(S.date()): float(d.rows.loc[pd.to_datetime(d.rows["ref_day"]) == S, "weight"].sum()) for S in d.sats},
            "r1_candidates": {str(pd.Timestamp(S).date()): [int(len(c)), int(c["skip"].sum())] for S, c in zip(d.sats, su.cands)}}
    (D / "meta.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    return {"T": T, "H": H, "A": A, "per": per, "ct": ct, "br": br, "bi": bi}


if __name__ == "__main__":
    run()
