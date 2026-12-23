"""kg_v2 measures on the validation weeks (W32-W36); never the test or live weeks. Counts, hours and shares only.

Targets: the 11 resolution classes of kg_v1 ('class'), the fix types of the close notes ('fixtype') and the support team ('team'). Methods (KGRanker plug-ins): B1 issue popularity, B2 issue + hardware model,
B3 the PC's own last label, B4 vote of the 5 nearest past tickets (FAISS), G1 personalised PageRank, G2 PageRank seeded by the SHAP families (direct alerts), G3 node2vec.
(a) given the ticket's TRUE issue: hit@1, hit@3, mean reciprocal rank, per method, target and issue, with 95% intervals (1,000 resamples of PCs) and paired differences against B1 and against G1.
(b) end to end, direct A4 and mixed F3: tickets and hours named in the top 3 (top 1) AND the actual label in the method's top 3 (top 1) for the named issue.
(c) the weekly Saturday fleet lists at 1% and 5% of the PCs (whole fleet): of the tickets caught, those whose actual label is in the method's top 3 for the alert's PC, issue and Saturday.
Every method reads only tickets resolved before the alert day (the plug-ins check the date when they are fitted); the date test is in `date_test`.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.direct_daily import settings as DS
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as FS
from ew.kg import evaluate as EV
from ew.kg import graph as G0
from ew.kg import query as QU
from ew.kg import vectors as VC
from ew.kg_v2 import context as CX
from ew.kg_v2 import graph as G2
from ew.kg_v2 import settings as S
from ew.kg_v2 import targets as TG

METHODS = [("B1", "popularity"), ("B2", "popularity_model"), ("B3", "own_last"), ("B4", "vote_knn"), ("G1", "pagerank_g1"), ("G2", "pagerank_shap"), ("G3", "node2vec")]
M_NAME = dict(METHODS)
GRAPH_OF = {"class": "class", "team": "class", "fixtype": "fixtype"}
BATCH = 400


def edir():
    return S.sub("eval")


def n2v_dir():
    return S.sub("n2v")


# ------------------------------------------------------------------------------------------------ the pipeline: inputs, graphs, contexts
class Pipeline2:
    def __init__(self, ctx: EV.Ctx, targets: Dict[str, TG.Target], log=S.log):
        import copy
        self.ctx, self.targets, self.log = ctx, targets, log
        D = ctx.D
        rows = np.flatnonzero(D.target & D.has_vec & D.t["resolved"].notna().to_numpy())
        cfg = algos.spec("kg", "pagerank")["fixed"]
        self.half_life = float(cfg["half_life_days"])
        vec_sim = G0.similar_edges(D.V[D.vrow[rows]], D.t["resolved"].to_numpy()[rows], int(cfg["similar_top"]), float(cfg["similar_min_cosine"]))
        pcs_all = list(dict.fromkeys(list(D.t["pc"].to_numpy()[D.target])))
        self.base = G0.Inputs(D, ctx.gid, pcs_all, lambda pc_of, sat: ctx.why.top2(pc_of, sat), vec_sim, log)
        b = self.base
        targets["team"].classes = list(b.teams)

        def relabel(t: TG.Target):
            inp = copy.copy(b)
            inp.fix = t.labels[b.rows]
            inp.classes = list(t.classes)
            return inp
        self.inp_of = {k: relabel(t) for k, t in targets.items()}                  # label view of each target (class graph also serves the team target)
        self.graph_inp = {"class": self.inp_of["class"], "fixtype": self.inp_of["fixtype"]}
        self._day: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        self._graphs: Dict[Tuple, G2.GraphV2] = {}
        self._ctx: Dict[Tuple, CX.DayContext] = {}
        self._con = None
        V, vi = VC.load_vectors()
        ids = np.arange(len(vi), dtype=np.int64)
        self.faiss = algos.build("vector_store", "faiss_flat", None, S.SEED).fit(V, ids, {"day": vi["day"].to_numpy(float)})
        self.vi_row = vi["row"].to_numpy()

    def day_state(self, day: pd.Timestamp):
        key = str(pd.Timestamp(day).date())
        if key not in self._day:
            from ew.direct_daily import features as F
            from ew.frame_v3b import static as SC
            if self._con is None:
                self._con = F.connect()
            rows = pd.DataFrame({"pc_key": self.base.pcs, "ref_day": pd.Timestamp(day)})
            present = np.nan_to_num(SC.presence(rows, 1, self._con).to_numpy(float), nan=0.0)
            fam_pc = self.ctx.why.top2(self.base.pcs, np.full(len(self.base.pcs), pd.Timestamp(day)))
            self._day[key] = (present, fam_pc)
        return self._day[key]

    def graph(self, label: str, day: pd.Timestamp, drop: Tuple[str, ...] = ()) -> G2.GraphV2:
        key = (label, str(pd.Timestamp(day).date()), tuple(sorted(drop)))
        if key not in self._graphs:
            present, fam_pc = self.day_state(day)
            g = G2.GraphV2(self.graph_inp[label], day, present, fam_pc, self.half_life, True, drop)
            g.inp, g.fam_pc = self.graph_inp[label], fam_pc
            self._graphs[key] = g
            self.log(f"  graph {label} {key[1]}{' without ' + '+'.join(key[2]) if key[2] else ''}: {g.n:,} nodes, {len(g.src):,} edges, {len(g.pt):,} past tickets, built in {g.build_seconds:.1f} s")
        return self._graphs[key]

    def context(self, target: str, day: pd.Timestamp, drop: Tuple[str, ...] = (), with_emb: bool = True) -> CX.DayContext:
        key = (target, str(pd.Timestamp(day).date()), tuple(sorted(drop)))
        if key not in self._ctx:
            label = GRAPH_OF[target]
            g = self.graph(label, day, drop)
            emb = None
            p = n2v_dir() / f"emb_{label}_{key[1]}.npy"
            if with_emb and not drop and p.exists():
                emb = np.load(p)
            c = CX.DayContext(self.inp_of[target], day, g, emb, self.faiss.search, self.vi_row, len(self.ctx.D.t))
            c.readout = "team" if target == "team" else "fix"
            self._ctx[key] = c
        return self._ctx[key]


# ------------------------------------------------------------------------------------------------ queries
def all_pairs(ctx: EV.Ctx) -> pd.DataFrame:
    """Every (validation ticket, issue it fits): the ticket's Saturday is the alert day."""
    t = ctx.t
    ti, ii = np.nonzero(t[[f"t{i}" for i in range(S.K)]].to_numpy(bool))
    return pd.DataFrame({"ticket": ti, "issue": ii, "pc": t["pc"].to_numpy()[ti], "day": pd.to_datetime(t["sat"]).to_numpy()[ti], "prim": t["prim"].to_numpy()[ti], "has_row": t["has_row"].to_numpy()[ti]})


def add_truth(ctx: EV.Ctx, pairs: pd.DataFrame, targets: Dict[str, TG.Target]) -> pd.DataFrame:
    trow = ctx.row_of_tk.reindex(ctx.t["tk"].to_numpy()).to_numpy()
    for k, tg in targets.items():
        lab = np.array([tg.labels[int(r)] if r == r else None for r in trow], dtype=object)[pairs["ticket"].to_numpy()]
        pos = {c: j for j, c in enumerate(tg.classes)}
        known = np.array([x is not None for x in lab])
        pairs[f"known_{k}"] = known
        pairs[f"true_{k}"] = np.array([pos.get(x, -1) if x is not None else -2 for x in lab])
    return pairs


def alert_queries(ctx: EV.Ctx, info: Dict[str, Any]) -> pd.DataFrame:
    """For the tickets caught by the fleet lists of direct and mixed: the alert (PC, issue, Saturday) that caught them."""
    from ew.direct_daily import eligible as EL
    U, runs = info["U"], info["runs"]
    u = EL.universe()
    parts = []
    for key, r in runs.items():
        if key.startswith("rule b"):
            continue
        ts = np.flatnonzero(U.m7 & r["caught"])
        a = r["alerts"].iloc[r["which"][ts]]
        parts.append(pd.DataFrame({"setup": key, "ticket": ts, "pc": u[a["pc"].to_numpy()].to_numpy(), "issue": a["issue"].to_numpy(), "day": pd.to_datetime(DS.TRAIN_FIRST) + pd.to_timedelta(a["ad"].to_numpy(), unit="D")}))
    return pd.concat(parts, ignore_index=True)


def shap_families(base) -> pd.DataFrame:
    """The 2 detector families with the largest summed SHAP push of each alert / validation ticket of explain_v1 (direct A4): key (pc, day, issue), family indices in the graph's family order (-1 none)."""
    from ew.core import paths
    w = pd.read_parquet(paths.get_results_dir() / "explain_v1" / "why_direct.parquet")
    fams = list(base.families)
    cols = [f"push_{f}" for f in fams]
    P = w[cols].to_numpy(float)
    P = np.where(np.isnan(P), -np.inf, P)
    top = np.argsort(-P, axis=1, kind="stable")[:, :2]
    f1 = np.where(np.take_along_axis(P, top[:, :1], 1)[:, 0] > 0, top[:, 0], -1)
    f2 = np.where(np.take_along_axis(P, top[:, 1:2], 1)[:, 0] > 0, top[:, 1], -1)
    out = pd.DataFrame({"pc": w["pc_key"].to_numpy(), "day": pd.to_datetime(w["day"]).to_numpy(), "issue": w["issue"].to_numpy().astype(int), "f1": f1, "f2": f2})
    return out.drop_duplicates(["pc", "day", "issue"])


class Scorer:
    def __init__(self, pipe: Pipeline2, log=S.log):
        self.pipe, self.log = pipe, log
        self.shap = shap_families(pipe.base)

    def score(self, Q: pd.DataFrame, methods=None, targets=None) -> Dict[Tuple[str, str], np.ndarray]:
        """Scores [queries, labels] for every (target, method). Q: columns pc (key), issue, day."""
        pipe = self.pipe
        ctx = pipe.ctx
        base = pipe.base
        methods = methods or [m for m, _ in METHODS]
        targets = targets or S.TARGETS
        Qv, own = EV.query_vectors(ctx, Q)
        m = Q.merge(self.shap, on=["pc", "day", "issue"], how="left")
        has_shap = m["f1"].notna().to_numpy()
        fam_shap = np.column_stack([m["f1"].fillna(-1).to_numpy(int), m["f2"].fillna(-1).to_numpy(int)])
        out = {(T, mm): np.zeros((len(Q), len(pipe.targets[T].classes)), dtype=np.float32) for T in targets for mm in methods}
        self.has_shap, self.own_vector = has_shap, own
        for day, idx in Q.groupby("day").groups.items():
            idx = np.asarray(idx)
            day = pd.Timestamp(day)
            pcix = np.array([base.pc_ix[p] for p in Q["pc"].to_numpy()[idx]])
            iss = Q["issue"].to_numpy()[idx].astype(int)
            q = {"pc": pcix, "issue": iss, "model": base.model_of[pcix], "qvec": Qv[idx], "fam_shap": fam_shap[idx], "has_shap": has_shap[idx]}
            prc: Dict[Tuple[str, str], Dict[str, np.ndarray]] = {}
            for T in targets:
                c = pipe.context(T, day)
                q["fam"] = c.graph.fam_pc[pcix]
                for mm in methods:
                    r = algos.build("kg", M_NAME[mm], None, S.SEED).fit(c, day)
                    if mm in ("G1", "G2"):
                        key = (GRAPH_OF[T], mm)
                        if key not in prc:
                            prc[key] = self._pagerank(r, q, mm, prc.get((GRAPH_OF[T], "G1")))
                        out[(T, mm)][idx] = prc[key]["team" if T == "team" else "fix"]
                    elif mm == "G3":
                        if c.emb is None:
                            continue
                        out[(T, mm)][idx] = r.score(q)
                    else:
                        out[(T, mm)][idx] = r.score(q)
            self.log(f"  scored {len(idx):,} queries of {day.date()}")
        return out

    def _pagerank(self, r, q: Dict[str, np.ndarray], mm: str, g1: Optional[Dict[str, np.ndarray]] = None) -> Dict[str, np.ndarray]:
        """PageRank scores of the 'fix' and 'team' nodes for the batch. G2 is run only for the queries with a SHAP row; the others keep the unusual families (= G1)."""
        n = len(q["issue"])
        sel = np.flatnonzero(q["has_shap"]) if mm == "G2" else np.arange(n)
        res = {blk: np.zeros((n, r.graph.off[blk][1] - r.graph.off[blk][0]), dtype=np.float32) for blk in ("fix", "team")}
        for a in range(0, len(sel), BATCH):
            ii = sel[a:a + BATCH]
            sub = {k: (v[ii] if isinstance(v, np.ndarray) and len(v) == n else v) for k, v in q.items()}
            bl = r.blocks(sub)
            for blk in res:
                res[blk][ii] = bl[blk]
        if mm == "G2":
            rest = np.setdiff1d(np.arange(n), sel)
            for blk in res:
                res[blk][rest] = g1[blk][rest]
        return res


# ------------------------------------------------------------------------------------------------ hits, intervals
def hit_arrays(scores: np.ndarray, true: np.ndarray) -> Dict[str, np.ndarray]:
    """hit@1, hit@3, reciprocal rank per row; true -1 (label not among the classes) and -2 (unknown) are never hits."""
    ok = true >= 0
    h1 = np.zeros(len(true), bool)
    h3 = np.zeros(len(true), bool)
    rr = np.zeros(len(true))
    if ok.any():
        a, b, c = QU.rank_hit(scores[ok], true[ok])
        h1[ok], h3[ok], rr[ok] = a, b, c
    return {"h1": h1, "h3": h3, "rr": rr}


def mult_for(pcs: np.ndarray) -> np.ndarray:
    codes, uniq = pd.factorize(pcs)
    return np.random.RandomState(int(FS.fv()["reference_seed"])).poisson(1.0, size=(1000, len(uniq))).astype(np.float32)[:, codes]


def interval(mult: np.ndarray, g: np.ndarray, x: np.ndarray) -> Tuple[float, float, float]:
    den = (mult * g).sum(1)
    b = (mult * (g * x)).sum(1) / np.maximum(den, 1)
    v = float(x[g].mean()) if g.any() else np.nan
    return v, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def given_true_issue(ctx: EV.Ctx, pairs: pd.DataFrame, qk: np.ndarray, scores: Dict, targets: Dict[str, TG.Target], methods: List[str]) -> pd.DataFrame:
    """(a): per target, method and issue (the ticket's first issue), hit@1, hit@3, MRR with intervals and paired differences against B1 and G1."""
    rows = []
    for T in S.TARGETS:
        sel = (pairs["issue"] == pairs["prim"]).to_numpy() & pairs[f"known_{T}"].to_numpy()
        sub = pairs[sel].reset_index(drop=True)
        qs = qk[sel]
        true = sub[f"true_{T}"].to_numpy()
        mult = mult_for(sub["pc"].to_numpy())
        H = {m: hit_arrays(scores[(T, m)][qs], true) for m in methods if (T, m) in scores}
        groups = [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]
        for lab, g in groups:
            for m, h in H.items():
                for meas in ("h1", "h3", "rr"):
                    x = h[meas].astype(float)
                    v, lo, hi = interval(mult, g, x)
                    rec = {"target": T, "method": m, "issue": lab, "measure": {"h1": "hit_at_1", "h3": "hit_at_3", "rr": "mrr"}[meas], "tickets": int(g.sum()), "value": v, "lo": lo, "hi": hi}
                    for ref in ("B1", "G1"):
                        if ref in H and m != ref:
                            d = x - H[ref][meas].astype(float)
                            dv, dlo, dhi = interval(mult, g, d)
                            rec.update({f"minus_{ref}": dv, f"minus_{ref}_lo": dlo, f"minus_{ref}_hi": dhi})
                    rows.append(rec)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ (b) and (c)
def flags_for(ctx: EV.Ctx, pairs: pd.DataFrame, qk: np.ndarray, scores: np.ndarray, T: str, cal: np.ndarray) -> Tuple[np.ndarray, ...]:
    """Booleans over the validation tickets: (named in the top 3 & label in the top 3, named top 3 & label first, named first & label top 3, named first & label first)."""
    h = hit_arrays(scores[qk], pairs[f"true_{T}"].to_numpy())
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(pairs["ticket"], pairs["issue"]))}
    out = []
    for top in (3, 1):
        ni = EV.named_issue(ctx, cal, top)
        a = np.zeros(len(ctx.t), bool)
        b = np.zeros(len(ctx.t), bool)
        for t_ in np.flatnonzero(ni >= 0):
            k = key.get((t_, int(ni[t_])))
            if k is not None:
                a[t_], b[t_] = h["h3"][k], h["h1"][k]
        out += [a, b]
    return tuple(out)


def end_to_end(ctx: EV.Ctx, pairs: pd.DataFrame, qk: np.ndarray, scores: Dict, methods: List[str]) -> pd.DataFrame:
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    rows = []
    for T in S.TARGETS:
        known_t = np.zeros(len(ctx.t), bool)
        known_t[pairs["ticket"].to_numpy()[pairs[f"known_{T}"].to_numpy()]] = True
        for arch, m_ in EV.ARCH.items():
            cal = ctx.F.cal[m_]
            h3, h1 = ctx.F.hit[m_]
            fl = {m: flags_for(ctx, pairs, qk, scores[(T, m)], T, cal) for m in methods if (T, m) in scores}
            for m, f in fl.items():
                rec = {"target": T, "architecture": arch, "method": m, "scorable_tickets_with_a_known_label": int((known_t & w.has_row).sum()), **EV.named_row(ctx, h3, h1, f)}
                for ref in ("B1", "G1"):
                    if ref in fl and m != ref:
                        d = f[0].astype(float) - fl[ref][0].astype(float)
                        V = np.column_stack([d, d * H]) * w.has_row[:, None]
                        B = MS.resample(w, V)
                        rec.update({f"right3_top3_tickets_minus_{ref}": float(V[:, 0].sum()), f"right3_top3_tickets_minus_{ref}_lo": float(np.percentile(B[:, 0], 2.5)), f"right3_top3_tickets_minus_{ref}_hi": float(np.percentile(B[:, 0], 97.5)),
                                    f"right3_top3_hours_minus_{ref}": float(V[:, 1].sum()), f"right3_top3_hours_minus_{ref}_lo": float(np.percentile(B[:, 1], 2.5)), f"right3_top3_hours_minus_{ref}_hi": float(np.percentile(B[:, 1], 97.5))})
                rows.append(rec)
    return pd.DataFrame(rows)


def alert_tables(ctx: EV.Ctx, info: Dict[str, Any], aq: pd.DataFrame, qa: np.ndarray, scores: Dict, truth: Dict[str, np.ndarray], methods: List[str]) -> pd.DataFrame:
    """(c): per target, setup (direct/mixed at 1% and 5%) and method: caught tickets and those whose actual label is in the method's top 3 for the alert's PC, issue and Saturday."""
    U = info["U"]
    rows = []
    for T in S.TARGETS:
        for key, r in info["runs"].items():
            if key.startswith("rule b"):
                continue
            arch, pct = key.split("@")
            sel = (aq["setup"] == key).to_numpy()
            ts = aq["ticket"].to_numpy()[sel]
            true = truth[T][ts]
            fl = {}
            for m in methods:
                if (T, m) not in scores:
                    continue
                h = hit_arrays(scores[(T, m)][qa[sel]], true)
                f = np.zeros(len(ctx.t), bool)
                f[ts] = h["h3"]
                fl[m] = f
            known = np.zeros(len(ctx.t), bool)
            known[ts] = true >= -1
            for m, f in fl.items():
                ar = EV.alert_row(U, r["caught"], r["warn"], f)
                rec = {"target": T, "setup": key, "architecture": arch, "budget_pct": int(pct), "method": m, "caught_with_a_known_label": int((U.m7 & r["caught"] & known).sum()), **ar}
                for ref in ("B1", "G1"):
                    if ref in fl and m != ref:
                        mm = U.m7 & r["caught"]
                        d = (f.astype(float) - fl[ref].astype(float)) * mm
                        B = U.boot(np.column_stack([d, d * U.H]))
                        rec.update({f"right_fix_tickets_minus_{ref}": float(d.sum()), f"right_fix_tickets_minus_{ref}_lo": float(np.percentile(B[:, 0], 2.5)), f"right_fix_tickets_minus_{ref}_hi": float(np.percentile(B[:, 0], 97.5)),
                                    f"right_fix_hours_minus_{ref}": float((d * U.H).sum()), f"right_fix_hours_minus_{ref}_lo": float(np.percentile(B[:, 1], 2.5)), f"right_fix_hours_minus_{ref}_hi": float(np.percentile(B[:, 1], 97.5))})
                rows.append(rec)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ the date test
def date_test(pipe: Pipeline2, sc: Scorer, Q: pd.DataFrame, log=S.log) -> pd.DataFrame:
    """For each alert Saturday and each graph: the graph holds only tickets resolved before the day (the plug-ins refuse otherwise); the latest ticket, the gap, the counts; and a check that the test has teeth:
    G1 asked of a graph that wrongly includes the tickets resolved in the next 7 days changes the top-3 labels of some queries."""
    rows = []
    sample = Q.groupby("day").head(150).reset_index(drop=True)
    base = pipe.base
    for day in sorted(sample["day"].unique()):
        day = pd.Timestamp(day)
        sub = sample[sample["day"] == day].reset_index(drop=True)
        pcix = np.array([base.pc_ix[p] for p in sub["pc"]])
        iss = sub["issue"].to_numpy().astype(int)
        for T, lab in (("class", "class"), ("fixtype", "fixtype"), ("team", "class")):
            c = pipe.context(T, day)
            r = algos.build("kg", "pagerank_g1", None, S.SEED).fit(c, day)              # fit() raises when a ticket is resolved on or after the day
            g = c.graph
            q = {"pc": pcix, "issue": iss, "fam": g.fam_pc[pcix]}
            a = r.score(q)
            wc = pipe.context(T, day + pd.Timedelta(days=7), with_emb=False)
            wr = algos.build("kg", "pagerank_g1", None, S.SEED).fit(wc, day + pd.Timedelta(days=7))
            b = wr.score({"pc": pcix, "issue": iss, "fam": g.fam_pc[pcix]})
            ta, tb = np.argsort(-a, axis=1, kind="stable")[:, :3], np.argsort(-b, axis=1, kind="stable")[:, :3]
            rows.append({"alert_day": str(day.date()), "target": T, "tickets_in_graph": int(len(g.pt)), "latest_resolved_in_graph": str(pd.Timestamp(g.max_resolved).date()),
                         "days_between_latest_and_alert_day": float((np.datetime64(day) - g.max_resolved) / np.timedelta64(1, "D")),
                         "tickets_resolved_on_or_after_the_day_in_the_graph": int((pipe.base.resolved[g.pt] >= np.datetime64(day)).sum()), "queries_checked": len(sub),
                         "queries_whose_top3_change_if_the_next_7_days_are_added": int((ta != tb).any(1).sum())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ graphs for node2vec
def export_graphs(log=S.log):
    """Build the graphs of the five Saturdays (class and fix-type labels) and save their walk matrices for node2vec (results/kg_v2/n2v/graph_*.npz)."""
    S.check_disk("graphs")
    t0 = time.time()
    ctx = EV.Ctx(log)
    targets = TG.build(ctx.D)
    pipe = Pipeline2(ctx, targets, log)
    for day in S.VAL_SATURDAYS:
        for label in ("class", "fixtype"):
            g = pipe.graph(label, day)
            P = g.P.tocsr()
            np.savez(n2v_dir() / f"graph_{label}_{day.date()}.npz", data=P.data.astype(np.float32), indices=P.indices.astype(np.int32), indptr=P.indptr.astype(np.int64), n=g.n)
    log(f"graphs exported in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")


# ------------------------------------------------------------------------------------------------ the run
def run_all(log=S.log, limit: int = 0) -> Dict[str, Any]:
    t0 = time.time()
    S.check_disk("kg_v2 evaluation")
    ctx = EV.Ctx(log)
    targets = TG.build(ctx.D)
    pipe = Pipeline2(ctx, targets, log)
    pairs = all_pairs(ctx)
    pairs = pairs[pairs["pc"].isin(pipe.base.pc_ix)].reset_index(drop=True)             # tickets opened on or after 7 Sep are not read: their PCs may not be in the graph, and they have no label
    pairs = add_truth(ctx, pairs, targets)
    info = EV.alert_runs(ctx, log)
    aq = alert_queries(ctx, info)
    aq = aq[aq["pc"].isin(pipe.base.pc_ix)].reset_index(drop=True)
    Qa = pairs[["pc", "issue", "day"]]
    Qal = aq[["pc", "issue", "day"]]
    Q = pd.concat([Qa, Qal]).drop_duplicates().reset_index(drop=True)
    if limit:
        Q = Q.sample(limit, random_state=0).reset_index(drop=True)
    qi = Q.reset_index().rename(columns={"index": "qk"})
    qk = pairs.merge(qi, on=["pc", "issue", "day"], how="left")["qk"].to_numpy()
    qa = aq.merge(qi, on=["pc", "issue", "day"], how="left")["qk"].to_numpy()
    if limit:
        keep = ~np.isnan(qk)
        pairs, qk = pairs[keep].reset_index(drop=True), qk[keep].astype(int)
        keepa = ~np.isnan(qa)
        aq, qa = aq[keepa].reset_index(drop=True), qa[keepa].astype(int)
    qk, qa = qk.astype(int), qa.astype(int)
    log(f"evaluation: {len(pairs):,} (ticket, issue) pairs, {len(aq):,} alert queries, {len(Q):,} distinct queries; est. time {len(Q) / 20 / 60 + 3:.0f} min")
    sc = Scorer(pipe, log)
    scores = sc.score(Q)
    log(f"queries scored in {time.time() - t0:.0f} s; SHAP families for {sc.has_shap.mean() * 100:.0f}% of the queries; PC's own ticket vector for {sc.own_vector.mean() * 100:.0f}%")
    od = S.report_dir()
    methods = [m for m, _ in METHODS]
    present = [m for m in methods if all((T, m) in scores for T in S.TARGETS) and np.abs(scores[("fixtype", m)]).sum() > 0]
    np.savez_compressed(edir() / "scores.npz", **{f"{T}__{m}": v for (T, m), v in scores.items()})
    Q.to_parquet(edir() / "queries.parquet", index=False)
    a = given_true_issue(ctx, pairs, qk, scores, targets, present)
    a.to_csv(od / "a_given_true_issue.csv", index=False)
    b = end_to_end(ctx, pairs, qk, scores, present)
    b.to_csv(od / "b_end_to_end.csv", index=False)
    trow = ctx.row_of_tk.reindex(ctx.t["tk"].to_numpy()).to_numpy()
    truth = {}
    for T in S.TARGETS:
        pos = {c: j for j, c in enumerate(targets[T].classes)}
        lab = [targets[T].labels[int(r)] if r == r else None for r in trow]
        truth[T] = np.array([pos.get(x, -1) if x is not None else -2 for x in lab])
    c = alert_tables(ctx, info, aq, qa, scores, truth, present)
    c.to_csv(od / "c_alert_lists.csv", index=False)
    d = date_test(pipe, sc, Q, log)
    d.to_csv(od / "date_test.csv", index=False)
    # coverage and context
    cov = {"pairs": len(pairs), "queries": len(Q), "alert_queries": len(aq), "shap_coverage_all_queries": float(sc.has_shap.mean()), "shap_coverage_alert_queries_direct": float(sc.has_shap[qa[aq["setup"].str.startswith("direct").to_numpy()]].mean()),
           "own_vector_share": float(sc.own_vector.mean()), "methods_run": present, "seconds": time.time() - t0, "known_label_pairs": {T: int(pairs[f"known_{T}"].sum()) for T in S.TARGETS}}
    json.dump(cov, open(od / "context.json", "w"), indent=1)
    log(f"evaluation done in {time.time() - t0:.0f} s")
    return {"ctx": ctx, "pipe": pipe, "scores": scores, "pairs": pairs, "qk": qk, "targets": targets, "sc": sc, "Q": Q}


# ------------------------------------------------------------------------------------------------ extra paired contrasts (from the saved scores)
CONTRASTS = [("B3", "B2"), ("B2", "G1"), ("B3", "G1"), ("G2", "G1"), ("B4", "B2")]


def extra_pairs(log=S.log) -> pd.DataFrame:
    """Paired differences (hit@1, hit@3, MRR; total and per issue) between methods that the main table does not pair: B3 minus B2, B2 minus G1, B3 minus G1, G2 minus G1, B4 minus B2."""
    ctx = EV.Ctx(log)
    targets = TG.build(ctx.D)
    pcs = set(ctx.D.t["pc"].to_numpy()[ctx.D.target])
    pairs = all_pairs(ctx)
    pairs = add_truth(ctx, pairs[pairs["pc"].isin(pcs)].reset_index(drop=True), targets)
    Q = pd.read_parquet(edir() / "queries.parquet")
    qk = pairs.merge(Q.reset_index().rename(columns={"index": "qk"}), on=["pc", "issue", "day"], how="left")["qk"].to_numpy().astype(int)
    z = np.load(edir() / "scores.npz")
    rows = []
    for T in S.TARGETS:
        sel = (pairs["issue"] == pairs["prim"]).to_numpy() & pairs[f"known_{T}"].to_numpy()
        sub = pairs[sel].reset_index(drop=True)
        true = sub[f"true_{T}"].to_numpy()
        mult = mult_for(sub["pc"].to_numpy())
        H = {m: hit_arrays(z[f"{T}__{m}"][qk[sel]], true) for m in ("B2", "B3", "B4", "G1", "G2")}
        groups = [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]
        for a, b in CONTRASTS:
            for lab, g in groups:
                for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                    d = H[a][meas].astype(float) - H[b][meas].astype(float)
                    v, lo, hi = interval(mult, g, d)
                    rows.append({"target": T, "contrast": f"{a} minus {b}", "issue": lab, "measure": mn, "tickets": int(g.sum()), "difference": v, "lo": lo, "hi": hi})
    out = pd.DataFrame(rows)
    out.to_csv(S.report_dir() / "a_extra_paired.csv", index=False)
    return out
