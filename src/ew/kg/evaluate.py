"""kg_v1 measures on the validation weeks (W32-W36); never the test or live weeks. Counts, hours and shares only.

(a) KG alone, given the ticket's true issue: fix hit@1, hit@3, MRR; PageRank (with and without the vector edges) against issue popularity and the vote of the 5 nearest tickets.
(b) End to end for both architectures (direct A4, mixed F3 list): tickets and hours where the issue is named correctly in the top 3 (top 1) AND the actual fix is in the KG's top 3.
(c) The main table: rule b, direct, direct + KG, mixed, mixed + KG: naming, right fix, alerts at 1% and 5% (whole fleet, weekly Saturday, one fleet list): tickets, hours, median days of warning.
The date test (a graph holds only tickets resolved before its alert day) is in `leak_test`.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct import measures as DM
from ew.direct_daily import alerts as DA
from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as MSR
from ew.direct_daily import settings as DS
from ew.frame_v3b import measures as MS
from ew.kg import graph as G
from ew.kg import groups as GR
from ew.kg import query as QU
from ew.kg import settings as S
from ew.kg import tickets as T
from ew.kg import vectors as VC

ARCH = {"direct": "A4", "mixed": "F3"}
MIXED_CONTEST = "mixed_v2"


def edir():
    return S.sub("eval")


class Ctx:
    """Data, groups, the mixed_v2 report frame (world, calibrated scores), validation tickets with their fix class."""

    def __init__(self, log=S.log):
        import os
        assert os.environ.get("EW_MIXED_CONTEST") == MIXED_CONTEST, "set EW_MIXED_CONTEST=mixed_v2"
        from ew.mixed import report as MR
        self.log = log
        self.D = GR.Data()
        ch = json.loads((GR.gdir() / "chosen.json").read_text())
        self.thr = ch["distance_threshold"]
        self.gid = np.load(GR.gdir() / "gid.npy")
        self.groupers = GR.load_groupers(self.thr)
        self.offset = np.cumsum([0] + [len(g.centroids) for g in self.groupers])
        self.F = MR.Frame(log)                                       # mixed_v2 runs F1-F3, direct A3r and A4 (isotonic refitted on W28-W31), the validation world
        self.w = self.F.w
        t = self.w.t.reset_index(drop=True)
        fixmap = pd.Series(self.D.fix, index=self.D.t["tk"].to_numpy())
        t["fix"] = t["tk"].map(fixmap)
        t["has_row"] = self.w.ctx.has_row
        self.t = t
        self.classes = list(self.D.keep)
        self.why = QU.Why()
        self.vi_row = self.D.vi["row"].to_numpy()
        self.row_of_tk = pd.Series(np.arange(len(self.D.t)), index=self.D.t["tk"].to_numpy())

    def pairs(self) -> pd.DataFrame:
        """Every (validation ticket, issue it fits) with a known fix."""
        t = self.t
        ti, ii = np.nonzero(t[[f"t{i}" for i in range(S.K)]].to_numpy(bool))
        p = pd.DataFrame({"ticket": ti, "issue": ii, "pc": t["pc"].to_numpy()[ti], "day": pd.to_datetime(t["sat"]).to_numpy()[ti], "fix": t["fix"].to_numpy(dtype=object)[ti],
                          "prim": t["prim"].to_numpy()[ti], "has_row": t["has_row"].to_numpy()[ti]})
        return p[p["fix"].notna()].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ vectors (v5)
def query_vectors(ctx: Ctx, q: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """Mean of the PC's own past ticket vectors (any P ticket resolved before the day) when it has any, else the weighted centroid of the issue's groups on its hardware model (all the issue's groups
    when none of its tickets is on that model)."""
    D = ctx.D
    t = D.t
    ok = D.has_vec & t["resolved"].notna().to_numpy()
    by_pc: Dict[str, List[int]] = {}
    for r in np.flatnonzero(ok):
        by_pc.setdefault(t["pc"].iat[r], []).append(r)
    res_ts = t["resolved"].to_numpy()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    model_of = reg.reindex(t["pc"].to_numpy()).to_numpy(dtype=object)
    model_q = reg.reindex(q["pc"].to_numpy()).to_numpy(dtype=object)
    Qv = np.zeros((len(q), D.V.shape[1]), dtype=np.float32)
    own = np.zeros(len(q), dtype=bool)
    for k in range(len(q)):
        d = np.datetime64(pd.Timestamp(q["day"].iat[k]))
        rows = [r for r in by_pc.get(q["pc"].iat[k], []) if res_ts[r] < d]
        i = int(q["issue"].iat[k])
        if rows:
            v = D.V[D.vrow[rows]].mean(0)
            own[k] = True
        else:
            g = ctx.groupers[i]
            wts = np.zeros(len(g.centroids))
            if model_q[k] is not None and len(g.centroids):
                tr = np.flatnonzero(D.target & D.flags[:, i] & ok & (res_ts < d) & (model_of == model_q[k]))
                gg = ctx.gid[tr, i] - ctx.offset[i]
                gg = gg[(gg >= 0) & (gg < len(g.centroids))]
                wts = np.bincount(gg, minlength=len(g.centroids)).astype(float)
            if wts.sum() == 0 and len(g.centroids):
                wts = g.sizes.astype(float)
            v = (wts[:, None] * g.centroids).sum(0) if len(g.centroids) else np.zeros(D.V.shape[1], dtype=np.float32)
        Qv[k] = v / max(np.linalg.norm(v), 1e-12)
    return Qv, own


def retrieve(ctx: Ctx, q: pd.DataFrame, stores: Dict[str, Any], n_check: int = 100) -> Dict[str, Any]:
    """The 5 nearest past tickets about the issue (resolved before the day) from FAISS, with the same search in Qdrant for the first n_check queries; fix vote weighted by cosine."""
    D = ctx.D
    Qv, own = query_vectors(ctx, q)
    n = len(q)
    ids = np.full((n, 5), -1, dtype=np.int64)
    sims = np.zeros((n, 5), dtype=np.float32)
    n_sim = np.zeros(n, dtype=int)
    vote = np.zeros((n, len(ctx.classes)))
    pos = {c: j for j, c in enumerate(ctx.classes)}
    agree, tq = [], 0.0
    done_check = 0
    for day, idx in q.groupby("day").groups.items():
        idx = np.asarray(idx)
        bd = VC.day_number(day)
        fi, fs = stores["faiss_flat"].search(Qv[idx], 300, before_day=bd)
        chk = idx[: max(0, min(len(idx), n_check - done_check))] if done_check < n_check else idx[:0]
        if len(chk):
            t0 = time.time()
            qi, qs = stores["qdrant_local"].search(Qv[chk], 300, before_day=bd)
            tq += time.time() - t0
        for a, k in enumerate(idx):
            iss = int(q["issue"].iat[k])
            rows = np.where(fi[a] >= 0, ctx.vi_row[np.where(fi[a] >= 0, fi[a], 0)], -1)
            good = (rows >= 0) & D.target[np.where(rows >= 0, rows, 0)] & D.flags[np.where(rows >= 0, rows, 0), iss]
            sel = np.flatnonzero(good)
            n_sim[k] = int((fs[a][sel] >= 0.6).sum())
            top = sel[:5]
            ids[k, : len(top)] = rows[top]
            sims[k, : len(top)] = fs[a][top]
            for r_, s_ in zip(rows[top], fs[a][top]):
                f = D.fix[r_]
                if f is not None and f in pos:
                    vote[k, pos[f]] += max(float(s_), 0.0)
            if a < len(chk):
                rq = np.where(qi[a] >= 0, ctx.vi_row[np.where(qi[a] >= 0, qi[a], 0)], -1)
                gq = (rq >= 0) & D.target[np.where(rq >= 0, rq, 0)] & D.flags[np.where(rq >= 0, rq, 0), iss]
                agree.append(set(rows[top].tolist()) == set(rq[np.flatnonzero(gq)[:5]].tolist()))
        done_check += len(chk)
    return {"ids": ids, "sims": sims, "n_similar": n_sim, "vote": vote, "own_vector": own, "faiss_qdrant_same_top5": float(np.mean(agree)) if agree else np.nan, "checked": len(agree)}


def hits_for(scores: np.ndarray, true: np.ndarray) -> pd.DataFrame:
    h1, h3, rr = QU.rank_hit(scores, true)
    return pd.DataFrame({"h1": h1, "h3": h3, "rr": rr})


def fix_tables(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, res_v: Dict, res_n: Dict, pop: np.ndarray, ret: Dict) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(a): rows of pairs whose issue is the ticket's first issue (the one the world counts it under), fix hits per method, per issue and total; plus the group target."""
    m = (pairs["issue"] == pairs["prim"]).to_numpy()
    sub = pairs[m].reset_index(drop=True)
    qi = qkey[m]
    true = np.array([ctx.classes.index(f) for f in sub["fix"]])
    methods = {"PageRank + vector edges": res_v["fix"][qi], "PageRank, no vector edges": res_n["fix"][qi], "issue popularity": pop[qi] + 1e-9 * np.arange(len(ctx.classes))[::-1],
               "5 nearest tickets (vote)": ret["vote"][qi] + 1e-9 * pop[qi]}
    rows = []
    for name, sc in methods.items():
        h = hits_for(sc, true)
        for lab, mm in [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]:
            for scope, sm in (("all validation tickets", np.ones(len(sub), bool)), ("scorable tickets (frame row)", sub["has_row"].to_numpy())):
                x = h[mm & sm]
                rows.append({"method": name, "issue": lab, "scope": scope, "tickets_with_known_fix": int((mm & sm).sum()), "hit_at_1": int(x["h1"].sum()), "hit_at_3": int(x["h3"].sum()),
                             "share_hit_at_1": float(x["h1"].mean()) if len(x) else np.nan, "share_hit_at_3": float(x["h3"].mean()) if len(x) else np.nan, "mrr": float(x["rr"].mean()) if len(x) else np.nan})
    # group target: the ticket's own incident group (its text) against the groups ranked for the issue
    D = ctx.D
    trow = ctx.row_of_tk.reindex(ctx.t["tk"].to_numpy()[sub["ticket"].to_numpy()]).to_numpy()
    gtrue = np.array([ctx.gid[int(r), int(i)] if r == r else -1 for r, i in zip(trow, sub["issue"])])
    grows = []
    for name, src in (("PageRank + vector edges", res_v["group"]), ("PageRank, no vector edges", res_n["group"])):
        for lab, mm in [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]:
            h1 = h3 = rr = n = 0
            for k in np.flatnonzero(mm & (gtrue >= 0)):
                i = int(sub["issue"].iat[k])
                a, b = ctx.offset[i], ctx.offset[i + 1]
                sc = src[qi[k]][a:b]
                r = int((sc > sc[gtrue[k] - a]).sum())
                n += 1
                h1 += r == 0
                h3 += r < 3
                rr += 1.0 / (r + 1)
            grows.append({"method": name, "issue": lab, "tickets_with_a_group": n, "hit_at_1": int(h1), "hit_at_3": int(h3), "share_hit_at_1": h1 / n if n else np.nan, "share_hit_at_3": h3 / n if n else np.nan, "mrr": rr / n if n else np.nan})
    # most common group of the issue among past tickets (popularity baseline for the group target)
    inp_gid, inp_res = ctx.gid, D.t["resolved"].to_numpy()
    for lab, mm in [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]:
        h1 = h3 = rr = n = 0
        for k in np.flatnonzero(mm & (gtrue >= 0)):
            i = int(sub["issue"].iat[k])
            d = np.datetime64(pd.Timestamp(sub["day"].iat[k]))
            past = np.flatnonzero(D.target & D.flags[:, i] & (inp_res < d) & (inp_gid[:, i] >= 0))
            cnt = np.bincount(inp_gid[past, i] - ctx.offset[i], minlength=ctx.offset[i + 1] - ctx.offset[i])
            r = int((cnt > cnt[gtrue[k] - ctx.offset[i]]).sum())
            n += 1
            h1 += r == 0
            h3 += r < 3
            rr += 1.0 / (r + 1)
        grows.append({"method": "most common group of the issue", "issue": lab, "tickets_with_a_group": n, "hit_at_1": int(h1), "hit_at_3": int(h3), "share_hit_at_1": h1 / n if n else np.nan, "share_hit_at_3": h3 / n if n else np.nan,
                      "mrr": rr / n if n else np.nan})
    return pd.DataFrame(rows), pd.DataFrame(grows)


# ------------------------------------------------------------------------------------------------ (b) naming + right fix, frame world
def named_issue(ctx: Ctx, cal: np.ndarray, top: int) -> np.ndarray:
    """Per validation ticket: the issue of the ticket that is among the `top` highest of its PC's row (the best-ranked one), -1 when none (or no row)."""
    w = ctx.w
    R = MS.rank_rows(cal, w.open_v)
    ctxw = w.ctx
    r = R[np.where(ctxw.has_row, ctxw.row_of, 0)]
    r = np.where(ctxw.has_row[:, None] & ctxw.flags, r, 99)
    best = r.argmin(1)
    ok = r[np.arange(len(r)), best] < top
    return np.where(ok, best, -1)


def named_issue_scores(ctx: Ctx, S_: np.ndarray, top: int) -> np.ndarray:
    return named_issue(ctx, S_, top)


def end_to_end(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, fix3: np.ndarray, fix1: np.ndarray, cal: np.ndarray, top: int) -> np.ndarray:
    """Per validation ticket: named correctly in the top `top` AND the actual fix in the KG's top 3 (fix3) / top 1 (fix1) for the named issue: bool arrays [tickets, 2]."""
    ni = named_issue(ctx, cal, top)
    out = np.zeros((len(ctx.t), 2), dtype=bool)
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(pairs["ticket"], pairs["issue"]))}
    for t_, i in enumerate(ni):
        if i < 0:
            continue
        k = key.get((t_, int(i)))
        if k is None:
            continue                                   # fix unknown
        out[t_, 0], out[t_, 1] = fix3[qkey[k]], fix1[qkey[k]]
    return out


def fix_flags(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, scores: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    true = np.array([ctx.classes.index(f) for f in pairs["fix"]])
    h = hits_for(scores[qkey], true)
    f3 = np.zeros(scores.shape[0], dtype=bool)
    f1 = np.zeros(scores.shape[0], dtype=bool)
    f3[qkey], f1[qkey] = h["h3"].to_numpy(), h["h1"].to_numpy()
    # a query shared by several tickets: its answer depends on the true class, so evaluate per pair instead
    return h["h3"].to_numpy(), h["h1"].to_numpy()


def table_b(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, scores: np.ndarray, cal: np.ndarray, name: str) -> pd.DataFrame:
    """Tickets and hours: named correctly (top 3, top 1), and named correctly with the right fix in the KG's top 3 / top 1; per issue (first issue of the ticket) and total; both scopes."""
    h3p, h1p = fix_flags(ctx, pairs, qkey, scores)
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(pairs["ticket"], pairs["issue"]))}
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    rows = []
    for top in (3, 1):
        ni = named_issue(ctx, cal, top)
        named = ni >= 0
        right3 = np.zeros(len(ctx.t), bool)
        right1 = np.zeros(len(ctx.t), bool)
        for t_ in np.flatnonzero(named):
            k = key.get((t_, int(ni[t_])))
            if k is not None:
                right3[t_], right1[t_] = h3p[k], h1p[k]
        for scope, sm in (("all tickets", np.ones(len(ctx.t), bool)), ("without the 15 bulk-closed Freezing tickets", ~w.bulk)):
            for lab, mm in [("TOTAL", np.ones(len(ctx.t), bool))] + [(S.ISSUES[i], w.prim == i) for i in range(S.K)]:
                g = sm & mm & w.has_row
                known = g & ctx.t["fix"].notna().to_numpy()
                rows.append({"method": name, "named_in_top": top, "scope": scope, "issue": lab, "scorable_tickets": int(g.sum()), "scorable_hours": float(H[g].sum()),
                             "scorable_tickets_with_known_fix": int(known.sum()), "named_tickets": int((g & named).sum()), "named_hours": float(H[g & named].sum()),
                             "named_with_known_fix": int((known & named).sum()), "right_fix_in_top3_tickets": int((g & right3).sum()), "right_fix_in_top3_hours": float(H[g & right3].sum()),
                             "right_fix_in_top1_tickets": int((g & right1).sum()), "right_fix_in_top1_hours": float(H[g & right1].sum())})
    return pd.DataFrame(rows)


def boot_b(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, scores: np.ndarray, cal: np.ndarray, top: int) -> Dict[str, Tuple[float, float, float]]:
    """95% intervals (1,000 resamples of PCs) of: named tickets, right fix in top 3 tickets, right fix in top 3 hours (all tickets)."""
    h3p, h1p = fix_flags(ctx, pairs, qkey, scores)
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(pairs["ticket"], pairs["issue"]))}
    ni = named_issue(ctx, cal, top)
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    named = ni >= 0
    right3 = np.zeros(len(ctx.t), bool)
    for t_ in np.flatnonzero(named):
        k = key.get((t_, int(ni[t_])))
        if k is not None:
            right3[t_] = h3p[k]
    V = np.column_stack([named & w.has_row, (named & w.has_row) * H, right3 & w.has_row, (right3 & w.has_row) * H]).astype(float)
    B = MS.resample(w, V)
    lo, hi = np.percentile(B, 2.5, axis=0), np.percentile(B, 97.5, axis=0)
    return {k: (V[:, j].sum(), lo[j], hi[j]) for j, k in enumerate(["named_tickets", "named_hours", "right3_tickets", "right3_hours"])}


# ------------------------------------------------------------------------------------------------ (c) alerts on the whole fleet
def rule_b_source(ctx: Ctx, scor: np.ndarray) -> DA_Sat:
    u = EL.universe()
    L = ctx.w.L
    pcs, cal = [], []
    for k in range(5):
        ad = 70 + 5 + 7 * k
        S_ = S.VAL_SATURDAYS[k]
        pos = np.flatnonzero(scor[:, ad])
        C = np.full((len(pos), S.K), np.nan, dtype=np.float32)
        before = L[L["opened"] < S_]
        before = before[before["pc"].isin(set(u[pos]))].sort_values("opened", ascending=False).drop_duplicates(["pc", "issue"])
        before["n"] = before.groupby("pc").cumcount()
        ix = pd.Series(np.arange(len(pos)), index=u[pos])
        r = ix.reindex(before["pc"]).to_numpy()
        ok = ~np.isnan(r)
        C[r[ok].astype(int), before["issue"].to_numpy()[ok]] = 1000.0 - before["n"].to_numpy()[ok]
        pcs.append(pos.astype(np.int64)), cal.append(C)
    return AL_SatSource("rule b (own last 3)", pcs, cal)


def AL_SatSource(name, pcs, cal):
    from ew.mixed import alerts as AL
    return AL.SatSource(name, pcs, cal)


class DA_Sat:
    pass


def alert_runs(ctx: Ctx, log=S.log) -> Dict[str, Dict[str, Any]]:
    """The weekly Saturday fleet lists at 1% and 5%: direct (weekly A4 of direct_daily_v1), mixed (the F3 list of mixed_v2, no triggers), rule b. Returns alerts and the catch detail."""
    from ew.mixed import alerts as AL
    w = ctx.w
    U = MSR.Universe(w)
    _, scor = EL.scorable()
    n_sat = np.array([int(scor[:, 70 + 5 + 7 * k].sum()) for k in range(5)])
    src = {"direct": AL.SatSource.from_recommended("weekly direct A4", DS.sub("recommended") / "validation_scores.parquet"),
           "mixed": AL.SatSource.from_parquet("F3 list", paths.get_results_dir(MIXED_CONTEST) / "saturday" / "scores_mixed_v2_F3.parquet"),
           "rule b": rule_b_source(ctx, scor)}
    out: Dict[str, Dict[str, Any]] = {}
    for name, sc in src.items():
        for pct in (1.0, 5.0):
            a = AL.simulate(sc, None, None, w.L, n_sat, pct, log=log)
            c, wd, which = AL.catch_detail(U, a, 7)
            out[f"{name}@{int(pct)}"] = {"alerts": a, "caught": c, "warn": wd, "which": which}
    return {"U": U, "runs": out, "n_sat": n_sat}


def kg_on_alerts(ctx: Ctx, pipe: QU.Pipeline, info: Dict[str, Any], vector_edges: bool = True) -> Dict[str, Dict[str, np.ndarray]]:
    """For the tickets caught by the fleet lists of direct and mixed: the KG asked for the alert's PC, issue and Saturday; is the ticket's actual fix in its top 3 / top 1?"""
    U, runs = info["U"], info["runs"]
    u = EL.universe()
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for key, r in runs.items():
        if key.startswith("rule b"):
            continue
        m = U.m7 & r["caught"] & ctx.t["fix"].notna().to_numpy()
        ts = np.flatnonzero(m)
        a = r["alerts"].iloc[r["which"][ts]]
        q = pd.DataFrame({"pc": u[a["pc"].to_numpy()].to_numpy(), "issue": a["issue"].to_numpy(), "day": pd.to_datetime(DS.TRAIN_FIRST) + pd.to_timedelta(a["ad"].to_numpy(), unit="D")})
        res = pipe.query(q.reset_index(drop=True), vector_edges)
        true = np.array([ctx.classes.index(f) for f in ctx.t["fix"].to_numpy(dtype=object)[ts]])
        h = hits_for(res["fix"], true)
        r3 = np.zeros(len(ctx.t), bool)
        r1 = np.zeros(len(ctx.t), bool)
        r3[ts], r1[ts] = h["h3"].to_numpy(), h["h1"].to_numpy()
        out[key] = {"right3": r3, "right1": r1, "known": m, "q": q, "top_fix": np.argsort(-res["fix"], axis=1, kind="stable")[:, :3], "ts": ts, "groups": res["group"]}
    return out


def alert_row(U, c: np.ndarray, wd: np.ndarray, extra: Optional[np.ndarray] = None) -> Dict[str, Any]:
    m = U.m7 & c
    V = np.column_stack([m, m * U.H] + ([extra & m, (extra & m) * U.H] if extra is not None else [])).astype(float)
    B = U.boot(V)
    rec = {"tickets_caught": int(m.sum()), "tickets_caught_lo": float(np.percentile(B[:, 0], 2.5)), "tickets_caught_hi": float(np.percentile(B[:, 0], 97.5)), "hours_caught": float((m * U.H).sum()),
           "hours_caught_lo": float(np.percentile(B[:, 1], 2.5)), "hours_caught_hi": float(np.percentile(B[:, 1], 97.5)), "median_days_of_warning": float(np.median(wd[m])) if m.any() else np.nan,
           "scorable_tickets_whole_fleet": int(U.m7.sum())}
    if extra is not None:
        rec.update(right_fix_tickets=int((extra & m).sum()), right_fix_tickets_lo=float(np.percentile(B[:, 2], 2.5)), right_fix_tickets_hi=float(np.percentile(B[:, 2], 97.5)),
                   right_fix_hours=float(((extra & m) * U.H).sum()), right_fix_hours_lo=float(np.percentile(B[:, 3], 2.5)), right_fix_hours_hi=float(np.percentile(B[:, 3], 97.5)))
    return rec


def named_row(ctx: Ctx, h3: np.ndarray, h1: np.ndarray, right: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = None) -> Dict[str, Any]:
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    cols = [h3, h3 * H, h1, h1 * H]
    if right is not None:
        cols += [right[0], right[0] * H, right[1], right[1] * H, right[2], right[2] * H, right[3], right[3] * H]
    V = np.column_stack(cols).astype(float) * w.has_row[:, None]
    B = MS.resample(w, V)
    names = ["top3_tickets", "top3_hours", "top1_tickets", "top1_hours"] + (["right3_top3_tickets", "right3_top3_hours", "right1_top3_tickets", "right1_top3_hours", "right3_top1_tickets", "right3_top1_hours",
                                                                          "right1_top1_tickets", "right1_top1_hours"] if right is not None else [])
    rec = {"scorable_tickets": int(w.has_row.sum()), "scorable_hours": float(H[w.has_row].sum())}
    for j, n in enumerate(names):
        rec[n] = float(V[:, j].sum())
        rec[n + "_lo"] = float(np.percentile(B[:, j], 2.5))
        rec[n + "_hi"] = float(np.percentile(B[:, j], 97.5))
    return rec


def right_flags(ctx: Ctx, pairs: pd.DataFrame, qkey: np.ndarray, scores: np.ndarray, cal: np.ndarray):
    """Boolean arrays [tickets]: (named top 3 & fix top 3, named top 3 & fix top 1, named top 1 & fix top 3, named top 1 & fix top 1)."""
    h3p, h1p = fix_flags(ctx, pairs, qkey, scores)
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(pairs["ticket"], pairs["issue"]))}
    out = []
    for top in (3, 1):
        ni = named_issue(ctx, cal, top)
        a = np.zeros(len(ctx.t), bool)
        b = np.zeros(len(ctx.t), bool)
        for t_ in np.flatnonzero(ni >= 0):
            k = key.get((t_, int(ni[t_])))
            if k is not None:
                a[t_], b[t_] = h3p[k], h1p[k]
        out += [a, b]
    return out[0], out[1], out[2], out[3]


def leak_test(ctx: Ctx, pipe: QU.Pipeline, q: pd.DataFrame, log=S.log) -> pd.DataFrame:
    """Dates: for each alert Saturday the graph holds only tickets resolved before it (asserted when the ranker is fitted); the latest ticket in the graph, the gap to the alert day, the number of
    tickets; and a sensitivity check that the test has teeth: the same queries asked of a graph that wrongly includes the tickets resolved in the next 7 days (the answers change for some queries)."""
    rows = []
    sample = q.groupby("day").head(150).reset_index(drop=True)
    for day in sorted(sample["day"].unique()):
        day = pd.Timestamp(day)
        r = pipe.ranker(day, True)                                  # fit() raises when a ticket is resolved on or after the day
        g = r.graph
        late = pipe.inp.resolved[~g.past]
        sub = sample[sample["day"] == day].reset_index(drop=True)
        base = pipe.query(sub, True)
        # a wrong graph: built as of day + 7
        from ew.kg.graph import GraphD
        inp = pipe.inp
        wrong_day = day + pd.Timedelta(days=7)
        wg = pipe.graph(wrong_day, True)
        wr = algos.build("kg", "pagerank", None, S.SEED).fit(wg, wrong_day)
        pcix = np.array([inp.pc_ix[p] for p in sub["pc"]])
        res = wr.rank_batch(pcix, sub["issue"].to_numpy().astype(int), g.fam_pc[pcix])
        top_a = np.argsort(-base["fix"], axis=1, kind="stable")[:, :3]
        top_b = np.argsort(-res["fix"], axis=1, kind="stable")[:, :3]
        changed = int((top_a != top_b).any(1).sum())
        rows.append({"alert_day": str(day.date()), "tickets_in_graph": int(len(g.pt)), "latest_resolved_in_graph": str(pd.Timestamp(g.max_resolved).date()), "days_between_latest_and_alert_day": float((np.datetime64(day) - g.max_resolved) / np.timedelta64(1, "D")),
                     "tickets_resolved_on_or_after_the_day_in_the_graph": int((pipe.inp.resolved[g.pt] >= np.datetime64(day)).sum()), "tickets_resolved_on_or_after_the_day_not_in_graph": int(len(late)),
                     "queries_checked": len(sub), "queries_whose_top3_fixes_change_if_the_next_7_days_are_added": changed})
    return pd.DataFrame(rows)


def examples(ctx: Ctx, pipe: QU.Pipeline, ret_alert: Dict[str, Any], info: Dict[str, Any], kg_alerts: Dict[str, Dict[str, np.ndarray]], n: int = 5) -> pd.DataFrame:
    """Five example alerts of the mixed list at 1%, in plain words: issue, the two 'why' families, the 3 likely fixes, how many similar past tickets, the typical words of the best group. One alert for each
    of five different issues (the best-scored caught alert of each of the issues with the most caught tickets). No PC, user or ticket identifier."""
    fam_label = {k: v["label"] for k, v in S_families().items()}
    key = "mixed@1"
    r = info["runs"][key]
    kg = kg_alerts[key]
    a = r["alerts"]
    ts = kg["ts"]
    rows = []
    used = set()
    order = np.argsort(-a.iloc[r["which"][ts]]["score"].to_numpy(), kind="stable")
    meta = pd.read_csv(S.report_dir() / "incident_groups.csv")
    chosen_oi: List[int] = []
    seen = set()
    for second_pass in (False, True):                              # one alert for each issue first; if fewer than n issues have a caught alert, the next best alerts fill up
        for oi in order:
            t_ = ts[oi]
            iss = int(a.iloc[r["which"][t_]]["issue"])
            sig = (iss, tuple(kg["top_fix"][oi]), tuple(ctx.why.top2([kg["q"]["pc"].iat[oi]], [kg["q"]["day"].iat[oi]])[0]))
            if len(chosen_oi) == n or oi in chosen_oi or (not second_pass and iss in used) or sig in seen:
                continue
            used.add(iss)
            seen.add(sig)
            chosen_oi.append(oi)
    for oi in chosen_oi:
        t_ = ts[oi]
        iss = int(a.iloc[r["which"][t_]]["issue"])
        q = kg["q"].iloc[oi]
        fam = ctx.why.top2([q["pc"]], [q["day"]])[0]
        fams = [fam_label[ctx.why.families[f]] for f in fam if f >= 0]
        top = [ctx.classes[j] for j in kg["top_fix"][oi]]
        gs = kg["groups"][oi][ctx.offset[iss]:ctx.offset[iss + 1]]
        gbest = int(np.argmax(gs)) if len(gs) else -1
        words = meta[(meta["issue"] == iss) & (meta["group"] == ctx.offset[iss] + gbest)]["words"].iloc[0] if gbest >= 0 else ""
        rows.append({"alert": len(rows) + 1, "issue": S.ISSUES[iss], "unusual_families": " and ".join(fams) if fams else "none scored", "likely_fixes": "; ".join(top),
                     "actual_fix_in_top_3": bool(kg["right3"][t_]), "actual_fix_was_first": bool(kg["right1"][t_]), "similar_past_tickets_about_the_issue_among_the_300_nearest_with_cosine_0.6_or_more": int(ret_alert["n_similar"][oi]),
                     "typical_words_of_the_best_matching_incident_group": words, "pc_had_earlier_tickets": bool(ret_alert["own_vector"][oi]), "alert_saturday": str(pd.Timestamp(q["day"]).date())})
    return pd.DataFrame(rows)


def S_families():
    return G.S_families()["families"]


def run_all(log=S.log, limit_queries: int = 0) -> Dict[str, Any]:
    t0 = time.time()
    S.check_disk("kg evaluation")
    ctx = Ctx(log)
    D = ctx.D
    pairs = ctx.pairs()
    q = pairs[["pc", "issue", "day"]].drop_duplicates().reset_index(drop=True)
    if limit_queries:
        q = q.sample(limit_queries, random_state=0).reset_index(drop=True)
        pairs = pairs.merge(q, on=["pc", "issue", "day"]).reset_index(drop=True)
    qi = q.reset_index().rename(columns={"index": "qk"})
    qkey = pairs.merge(qi, on=["pc", "issue", "day"], how="left")["qk"].to_numpy()
    log(f"evaluation: {len(pairs):,} (ticket, issue) pairs with a known fix, {len(q):,} distinct queries; validation tickets {len(ctx.t):,}")
    # vectors, similar-ticket edges
    V, vi = VC.load_vectors()
    stores = VC.open_stores(V, vi)
    rows = np.flatnonzero(D.target & D.has_vec & D.t["resolved"].notna().to_numpy())
    cfg = algos.spec("kg", "pagerank")["fixed"]
    vec_sim = G.similar_edges(D.V[D.vrow[rows]], D.t["resolved"].to_numpy()[rows], int(cfg["similar_top"]), float(cfg["similar_min_cosine"]))
    pipe = QU.Pipeline(D, ctx.gid, ctx.groupers, [], ctx.why, vec_sim, log)
    # (a)
    res_v = pipe.query(q, True)
    res_n = pipe.query(q, False)
    pop = QU.popularity(pipe.inp, q)
    ret = retrieve(ctx, q, stores)
    log(f"queries answered in {time.time() - t0:.0f} s; FAISS and Qdrant gave the same 5 tickets for {ret['faiss_qdrant_same_top5'] * 100:.0f}% of {ret['checked']} queries")
    tab_a, tab_g = fix_tables(ctx, pairs, qkey, res_v, res_n, pop, ret)
    od = S.report_dir()
    tab_a.to_csv(od / "a_kg_alone_fix_hits.csv", index=False)
    tab_g.to_csv(od / "a_kg_alone_group_target.csv", index=False)
    # counts per node and edge type, per block
    nodes, edges = [], []
    for day in S.VAL_SATURDAYS:
        for ve in (True, False):
            g = pipe.graph(day, ve)
            n_, e_ = g.counts()
            n_["vector_edges"], e_["vector_edges"] = ve, ve
            nodes.append(n_), edges.append(e_)
    pd.concat(nodes).to_csv(od / "graph_nodes_by_type.csv", index=False)
    pd.concat(edges).to_csv(od / "graph_edges_by_type_and_block.csv", index=False)
    # (b), (c)
    info = alert_runs(ctx, log)
    kg_a = kg_on_alerts(ctx, pipe, info, True)
    F = ctx.F
    tb, main_rows = [], []
    for arch, m in ARCH.items():
        cal = F.cal[m]
        for lab, res in (("PageRank + vector edges", res_v), ("PageRank, no vector edges", res_n)):
            tb.append(table_b(ctx, pairs, qkey, res["fix"], cal, f"{arch} + KG ({lab})"))
    pd.concat(tb).to_csv(od / "b_end_to_end_both_architectures.csv", index=False)
    rb = F.rule_hit["rule b (own last 3)"]
    pools = {"rule b": (rb[0], rb[1], None, None), "direct": (F.hit["A4"][0], F.hit["A4"][1], None, "direct"), "mixed": (F.hit["F3"][0], F.hit["F3"][1], None, "mixed")}
    for arch, m in ARCH.items():
        fl = right_flags(ctx, pairs, qkey, res_v["fix"], F.cal[m])
        pools[f"{arch} + KG"] = (F.hit[m][0], F.hit[m][1], fl, arch)
    order = ["rule b", "direct", "direct + KG", "mixed", "mixed + KG"]
    for name in order:
        h3, h1, fl, arch = pools[name]
        rec = {"row": name, **named_row(ctx, h3, h1, fl)}
        key = {"rule b": "rule b", "direct": "direct", "direct + KG": "direct", "mixed": "mixed", "mixed + KG": "mixed"}[name]
        for pct in (1, 5):
            r = info["runs"][f"{key}@{pct}"]
            extra = kg_a.get(f"{key}@{pct}", {}).get("right3") if name.endswith("+ KG") else None
            ar = alert_row(info["U"], r["caught"], r["warn"], extra)
            rec.update({f"alerts_{pct}pct_{k}": v for k, v in ar.items()})
            rec[f"alerts_{pct}pct_alerts"] = int(len(r["alerts"]))
        main_rows.append(rec)
    kg_a_n = kg_on_alerts(ctx, pipe, info, False)
    for arch, m in ARCH.items():
        fl = right_flags(ctx, pairs, qkey, res_n["fix"], F.cal[m])
        rec = {"row": f"{arch} + KG (no vector edges)", **named_row(ctx, F.hit[m][0], F.hit[m][1], fl)}
        for pct in (1, 5):
            r = info["runs"][f"{arch}@{pct}"]
            ar = alert_row(info["U"], r["caught"], r["warn"], kg_a_n[f"{arch}@{pct}"]["right3"])
            rec.update({f"alerts_{pct}pct_{k}": v for k, v in ar.items()})
            rec[f"alerts_{pct}pct_alerts"] = int(len(r["alerts"]))
        main_rows.append(rec)
    pd.DataFrame(main_rows).to_csv(od / "c_main_table.csv", index=False)
    # alert-time retrieval for the examples
    ex_q = kg_a["mixed@1"]["q"].reset_index(drop=True)
    ret_a = retrieve(ctx, ex_q, stores, n_check=0)
    ex = examples(ctx, pipe, ret_a, info, kg_a)
    ex.to_csv(od / "d_example_alerts.csv", index=False)
    lk = leak_test(ctx, pipe, q, log)
    lk.to_csv(od / "date_test.csv", index=False)
    # who is right: the alert-time fix flags per setting (counts)
    rows_k = []
    for key, v in kg_a.items():
        U = info["U"]
        m = v["known"]
        rows_k.append({"setup": key, "caught_tickets": int((U.m7 & info["runs"][key]["caught"]).sum()), "caught_with_known_fix": int(m.sum()), "right_fix_top3": int(v["right3"].sum()), "right_fix_top1": int(v["right1"].sum())})
    pd.DataFrame(rows_k).to_csv(od / "c_alert_time_right_fix.csv", index=False)
    json.dump({"faiss_qdrant_same_top5_share": ret["faiss_qdrant_same_top5"], "checked": ret["checked"], "own_vector_share": float(ret["own_vector"].mean()), "queries": len(q), "pairs": len(pairs),
               "seconds": time.time() - t0}, open(od / "context.json", "w"), indent=1)
    np.savez(edir() / "answers.npz", fix_v=res_v["fix"], fix_n=res_n["fix"], pop=pop, vote=ret["vote"], qkey=qkey)
    log(f"evaluation done in {time.time() - t0:.0f} s")
    return {"ctx": ctx, "pipe": pipe, "info": info, "kg_alerts": kg_a, "pairs": pairs, "q": q, "qkey": qkey, "res_v": res_v, "res_n": res_n, "ret": ret}


def intervals(log=S.log) -> pd.DataFrame:
    """95% intervals (1,000 resamples of PCs, seed of the frame) of the fix hits of (a) and of the paired differences between methods: PageRank + vector edges minus issue popularity, minus PageRank
    without the vector edges, minus the vote of the 5 nearest tickets. Read from the answers saved by run_all."""
    from ew.frame_v3b import settings as FS
    ctx = Ctx(log)
    pairs = ctx.pairs()
    z = np.load(edir() / "answers.npz")
    qkey = z["qkey"]
    m = (pairs["issue"] == pairs["prim"]).to_numpy()
    sub = pairs[m].reset_index(drop=True)
    qi = qkey[m]
    true = np.array([ctx.classes.index(f) for f in sub["fix"]])
    meth = {"PageRank + vector edges": z["fix_v"][qi], "PageRank, no vector edges": z["fix_n"][qi], "issue popularity": z["pop"][qi] + 1e-9 * np.arange(len(ctx.classes))[::-1], "5 nearest tickets (vote)": z["vote"][qi] + 1e-9 * z["pop"][qi]}
    H = {k: hits_for(v, true) for k, v in meth.items()}
    codes, uniq = pd.factorize(sub["pc"])
    mult = np.random.RandomState(int(FS.fv()["reference_seed"])).poisson(1.0, size=(1000, len(uniq))).astype(np.float64)[:, codes]       # [1000, tickets]
    rows = []
    groups = [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]
    for lab, g in groups:
        den = (mult * g).sum(1)
        for k in ("h1", "h3"):
            est = {}
            for name, h in H.items():
                x = h[k].to_numpy().astype(float)
                b = (mult * (g * x)).sum(1) / np.maximum(den, 1)
                est[name] = x
                rows.append({"issue": lab, "comparison": name, "measure": k, "value": float(x[g].mean()) if g.any() else np.nan, "lo": float(np.percentile(b, 2.5)), "hi": float(np.percentile(b, 97.5)), "tickets": int(g.sum())})
            for other in ("issue popularity", "PageRank, no vector edges", "5 nearest tickets (vote)"):
                d = est["PageRank + vector edges"] - est[other]
                b = (mult * (g * d)).sum(1) / np.maximum(den, 1)
                rows.append({"issue": lab, "comparison": f"PageRank + vector edges minus {other}", "measure": k, "value": float(d[g].mean()) if g.any() else np.nan, "lo": float(np.percentile(b, 2.5)), "hi": float(np.percentile(b, 97.5)), "tickets": int(g.sum())})
    out = pd.DataFrame(rows)
    out.to_csv(S.report_dir() / "a_kg_alone_intervals.csv", index=False)
    return out
