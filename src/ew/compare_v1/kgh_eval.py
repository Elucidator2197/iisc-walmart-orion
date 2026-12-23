"""Step 21-L, item 3: every graph-dependent result of the knowledge-graph part on the validation weeks (W32-W36), GraphC ("old", the saved scores of compare_v1) against GraphH ("new"), with new minus old as a
95% paired-bootstrap interval over 1,000 PC resamples (the seed of the earlier tables). Methods: B1, B2, B3 (no graph), PR / PRH (PageRank on GraphC / GraphH), LTR / LTRH (the ranker fitted on the training
queries with the PageRank of GraphC / GraphH), LTRNOPR (ranker without the PageRank inputs, no graph), BUILT (kg_v2 G1), B4 (text neighbours, history table only).
Nothing here reads the test weeks W37-W41 or the live weeks; counts, hours and shares only."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.compare_v1 import settings as S
from ew.frame_v3b import measures as MS
from ew.kg import evaluate as EV
from ew.kg_v2 import evaluate as E2

KINDS = K.KINDS
KNAME = {"fixtype": "right fix type", "team": "right team"}
MNAME = {"B1": "B1 issue popularity", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own last label", "B4": "B4 text nearest neighbours", "PR": "PageRank on GraphC", "PRH": "PageRank on GraphH",
         "LTR": "ranker, PageRank of GraphC", "LTRH": "ranker, PageRank of GraphH", "LTRNOPR": "ranker without PageRank", "BUILT": "built choice (kg_v2 G1)"}
PAIRS = [("PR", "PRH"), ("LTR", "LTRH")]                      # (old, new)
Z = 1000


def pct(x):
    return 100.0 * x


class Ev:
    def __init__(self, P: K.Prep, scores: Dict[Tuple[str, str], np.ndarray]):
        self.P, self.scores = P, scores
        self.ctx = P.w.ctx
        self.w = self.ctx.w.ctx
        self.Hh = np.where(np.isnan(self.w.H), 0.0, self.w.H)
        self.sel, self.sub, self.qs, self.true, self.mult, self.hit = {}, {}, {}, {}, {}, {}
        for kind in KINDS:
            sel = (P.pairs["issue"] == P.pairs["prim"]).to_numpy() & P.pairs[f"known_{kind}"].to_numpy()
            sub = P.pairs[sel].reset_index(drop=True)
            self.sel[kind], self.sub[kind], self.qs[kind] = sel, sub, P.val_qk[sel]
            self.true[kind] = sub[f"true_{kind}"].to_numpy()
            self.mult[kind] = E2.mult_for(sub["pc"].to_numpy())
            for (k2, m), s in scores.items():
                if k2 == kind:
                    self.hit[(kind, m)] = E2.hit_arrays(s[self.qs[kind]], self.true[kind])

    # ------------------------------------------------------------------------------------ helpers
    def groups(self, kind: str) -> List[Tuple[str, np.ndarray]]:
        sub = self.sub[kind]
        return [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]

    def rate(self, kind: str, m: str, meas: str, g: np.ndarray) -> Tuple[float, float, float]:
        return E2.interval(self.mult[kind], g, self.hit[(kind, m)][meas].astype(float))

    def diff(self, kind: str, a: str, b: str, meas: str, g: np.ndarray) -> Tuple[float, float, float]:
        """a minus b on the group's rate, paired."""
        return E2.interval(self.mult[kind], g, self.hit[(kind, a)][meas].astype(float) - self.hit[(kind, b)][meas].astype(float))

    def count_diff(self, kind: str, x: np.ndarray, g: np.ndarray) -> Tuple[float, float, float]:
        b = (self.mult[kind] * (g * x)).sum(1)
        return float((g * x).sum()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))

    # ------------------------------------------------------------------------------------ graph-free methods are unchanged
    def unchanged(self, saved: Dict[str, Dict[str, np.ndarray]], new: Dict[str, Dict[str, np.ndarray]]) -> pd.DataFrame:
        rows = []
        for m in saved:
            for part in saved[m]:
                a, b = saved[m][part], new[m][part]
                rows.append({"method": m, "queries": part, "shape": str(a.shape), "identical": bool(np.array_equal(a, b)), "largest_abs_difference": float(np.abs(a.astype(float) - b.astype(float)).max())})
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------------------------ a. Table 4.5
    def table_a(self, methods: List[str]) -> Tuple[pd.DataFrame, pd.DataFrame]:
        rows, drows = [], []
        for kind in KINDS:
            for lab, g in self.groups(kind):
                for m in methods:
                    for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                        v, lo, hi = self.rate(kind, m, meas, g)
                        rows.append({"target": KNAME[kind], "method": m, "method_name": MNAME[m], "issue": lab, "measure": mn, "tickets": int(g.sum()), "value": v, "lo": lo, "hi": hi,
                                     "tickets_with_right_label_in_top3": int(self.hit[(kind, m)]["h3"][g].sum()) if meas == "h3" else np.nan})
                for old, new in PAIRS:
                    for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                        v, lo, hi = self.diff(kind, new, old, meas, g)
                        drows.append({"target": KNAME[kind], "old": old, "new": new, "issue": lab, "measure": mn, "tickets": int(g.sum()), "old_value": self.rate(kind, old, meas, g)[0],
                                      "new_value": self.rate(kind, new, meas, g)[0], "new_minus_old": v, "lo": lo, "hi": hi,
                                      "tickets_new_minus_old": int(round((self.hit[(kind, new)][meas].astype(float) - self.hit[(kind, old)][meas].astype(float))[g].sum())) if meas != "rr" else np.nan})
        return pd.DataFrame(rows), pd.DataFrame(drows)

    # ------------------------------------------------------------------------------------ b. Table 4.6 (what the graph adds to the ranker) given the true issue and end to end
    def table_b(self) -> pd.DataFrame:
        rows = []
        for kind in KINDS:
            g = np.ones(len(self.sub[kind]), bool)
            for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                for graph, pr, ltr in (("GraphC (old)", "PR", "LTR"), ("GraphH (new)", "PRH", "LTRH")):
                    v, lo, hi = self.diff(kind, ltr, "LTRNOPR", meas, g)
                    rows.append({"target": KNAME[kind], "measure": mn, "graph": graph, "ranker_without_pagerank": self.rate(kind, "LTRNOPR", meas, g)[0], "ranker_with_pagerank": self.rate(kind, ltr, meas, g)[0],
                                 "graph_credit_with_minus_without": v, "lo": lo, "hi": hi, "pagerank_alone": self.rate(kind, pr, meas, g)[0], "b3_for_reference": self.rate(kind, "B3", meas, g)[0],
                                 "tickets_with_minus_without": int(round((self.hit[(kind, ltr)][meas].astype(float) - self.hit[(kind, "LTRNOPR")][meas].astype(float)).sum())) if meas != "rr" else np.nan})
                v, lo, hi = self.diff(kind, "LTRH", "LTR", meas, g)
                rows.append({"target": KNAME[kind], "measure": mn, "graph": "new minus old (credit)", "graph_credit_with_minus_without": v, "lo": lo, "hi": hi})
                v, lo, hi = self.diff(kind, "PRH", "PR", meas, g)
                rows.append({"target": KNAME[kind], "measure": mn, "graph": "new minus old (PageRank alone)", "graph_credit_with_minus_without": v, "lo": lo, "hi": hi})
        return pd.DataFrame(rows)

    def e2e_flags(self, kind: str, methods: List[str]) -> Dict[Tuple[str, str], Tuple]:
        out = {}
        for arch, m_ in EV.ARCH.items():
            cal = self.ctx.F.cal[m_]
            for m in methods:
                out[(arch, m)] = E2.flags_for(self.ctx, self.P.pairs, self.P.val_qk, self.scores[(kind, m)], kind, cal)
        return out

    def end_to_end(self, methods: List[str], pairs: List[Tuple[str, str]]) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Validation tickets named in the top 3 of the direct / mixed model AND the label in the method's top 3 / first. pairs: (a, b) -> a minus b."""
        rows, prow = [], []
        w, H = self.w, self.Hh
        for kind in KINDS:
            known_t = np.zeros(len(self.ctx.t), bool)
            known_t[self.P.pairs["ticket"].to_numpy()[self.P.pairs[f"known_{kind}"].to_numpy()]] = True
            fl = self.e2e_flags(kind, methods)
            for arch, m_ in EV.ARCH.items():
                h3, h1 = self.ctx.F.hit[m_]
                for m in methods:
                    rows.append({"target": KNAME[kind], "architecture": arch, "method": m, "scorable_tickets_with_a_known_label": int((known_t & w.has_row).sum()), **EV.named_row(self.ctx, h3, h1, fl[(arch, m)])})
                for a, b in pairs:
                    for idx, nm in ((0, "right_fix_in_top3_when_named_top3"), (2, "right_fix_in_top3_when_named_first")):
                        d = fl[(arch, a)][idx].astype(float) - fl[(arch, b)][idx].astype(float)
                        V = np.column_stack([d, d * H]) * w.has_row[:, None]
                        B = MS.resample(w, V)
                        prow.append({"target": KNAME[kind], "architecture": arch, "a": a, "b": b, "measure": nm, "tickets_a_minus_b": float(V[:, 0].sum()), "lo": float(np.percentile(B[:, 0], 2.5)),
                                     "hi": float(np.percentile(B[:, 0], 97.5)), "hours_a_minus_b": float(V[:, 1].sum()), "hours_lo": float(np.percentile(B[:, 1], 2.5)), "hours_hi": float(np.percentile(B[:, 1], 97.5))})
        return pd.DataFrame(rows), pd.DataFrame(prow)

    # ------------------------------------------------------------------------------------ c. Table 4.7 (alert lists)
    def alert_flags(self, kind: str, m: str) -> Dict[str, np.ndarray]:
        P, ctx = self.P, self.ctx
        tg = P.w.target[kind]
        pos = {c: j for j, c in enumerate(tg.classes)}
        trow = ctx.row_of_tk.reindex(ctx.t["tk"].to_numpy()).to_numpy()
        lab = [tg.labels[int(r)] if r == r else None for r in trow]
        truth = np.array([pos.get(x, -1) if x is not None else -2 for x in lab])
        out, known = {}, {}
        for key in P.info["runs"]:
            if key.startswith("rule b"):
                continue
            sel = (P.aq["setup"] == key).to_numpy()
            ts = P.aq["ticket"].to_numpy()[sel]
            h = E2.hit_arrays(self.scores[(kind, m)][P.val_qa[sel]], truth[ts])
            f = np.zeros(len(ctx.t), bool)
            f[ts] = h["h3"]
            kn = np.zeros(len(ctx.t), bool)
            kn[ts] = truth[ts] >= -1
            out[key], known[key] = f, kn
        return {"flags": out, "known": known}

    def table_c(self, methods: List[str], pairs: List[Tuple[str, str]]) -> Tuple[pd.DataFrame, pd.DataFrame]:
        P = self.P
        U = P.info["U"]
        rows, prow = [], []
        for kind in KINDS:
            af = {m: self.alert_flags(kind, m) for m in methods}
            for key, r in P.info["runs"].items():
                if key.startswith("rule b"):
                    continue
                arch, p_ = key.split("@")
                for m in methods:
                    f, kn = af[m]["flags"][key], af[m]["known"][key]
                    rec = EV.alert_row(U, r["caught"], r["warn"], f)
                    rows.append({"target": KNAME[kind], "setup": key, "architecture": arch, "budget_pct": int(p_), "method": m, "caught_with_a_known_label": int((U.m7 & r["caught"] & kn).sum()), **rec})
                for a, b in pairs:
                    mk = U.m7 & r["caught"]
                    d = (af[a]["flags"][key] & mk).astype(float) - (af[b]["flags"][key] & mk).astype(float)
                    V = np.column_stack([d, d * U.H])
                    B = U.boot(V)
                    prow.append({"target": KNAME[kind], "setup": key, "architecture": arch, "budget_pct": int(p_), "a": a, "b": b, "right_fix_tickets_a_minus_b": float(V[:, 0].sum()),
                                 "lo": float(np.percentile(B[:, 0], 2.5)), "hi": float(np.percentile(B[:, 0], 97.5)), "right_fix_hours_a_minus_b": float(V[:, 1].sum()),
                                 "hours_lo": float(np.percentile(B[:, 1], 2.5)), "hours_hi": float(np.percentile(B[:, 1], 97.5))})
        return pd.DataFrame(rows), pd.DataFrame(prow)

    # ------------------------------------------------------------------------------------ d. Table 4.8 (ranker at alert time, tickets routed right first time)
    def table_d(self) -> pd.DataFrame:
        rows = []
        for kind in KINDS:
            sub = self.sub[kind]
            hrs = self.Hh[sub["ticket"].to_numpy()]
            g = np.ones(len(sub), bool)
            for m in ("LTR", "LTRH"):
                h = self.hit[(kind, m)]
                rows.append({"target": KNAME[kind], "method": m, "method_name": MNAME[m], "tickets": len(sub), "hit_at_1": float(h["h1"].mean()), "hit_at_3": float(h["h3"].mean()), "mrr": float(h["rr"].mean()),
                             "routed_right_first_time_tickets": int(h["h1"].sum()), "routed_right_first_time_hours": float((h["h1"] * hrs).sum()), "all_hours": float(hrs.sum())})
            for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                v, lo, hi = self.diff(kind, "LTRH", "LTR", meas, g)
                rows.append({"target": KNAME[kind], "method": f"new minus old ({mn})", "tickets": len(sub), mn: v, mn + "_lo": lo, mn + "_hi": hi})
            d = self.hit[(kind, "LTRH")]["h1"].astype(float) - self.hit[(kind, "LTR")]["h1"].astype(float)
            c, lo, hi = self.count_diff(kind, d, g)
            ch, hlo, hhi = self.count_diff(kind, d * hrs, g)
            rows.append({"target": KNAME[kind], "method": "new minus old (routed right first time)", "tickets": len(sub), "routed_right_first_time_tickets": c, "tickets_lo": lo, "tickets_hi": hi,
                         "routed_right_first_time_hours": ch, "hours_lo": hlo, "hours_hi": hhi})
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------------------------ e. Table 4.14 (where the accuracy comes from: the ladder of methods)
    def table_e(self) -> pd.DataFrame:
        rows = []
        steps = [("B1 -> B2: add the hardware model", "B1", "B2"), ("B2 -> B3: add the PC's own last label", "B2", "B3"), ("B2 -> PageRank alone", "B2", "PR"), ("B3 -> PageRank alone", "B3", "PR"),
                 ("B2 -> ranker without the graph", "B2", "LTRNOPR"), ("ranker without the graph -> with the graph", "LTRNOPR", "LTR"), ("B3 -> ranker with the graph", "B3", "LTR")]
        for kind in KINDS:
            g = np.ones(len(self.sub[kind]), bool)
            for graph, mp in (("GraphC (old)", {"PR": "PR", "LTR": "LTR"}), ("GraphH (new)", {"PR": "PRH", "LTR": "LTRH"})):
                for label, a, b in steps:
                    a_, b_ = mp.get(a, a), mp.get(b, b)
                    for meas, mn in (("h3", "hit_at_3"), ("h1", "hit_at_1")):
                        v, lo, hi = self.diff(kind, b_, a_, meas, g)
                        rows.append({"target": KNAME[kind], "graph": graph, "step": label, "from": a_, "to": b_, "measure": mn, "from_value": self.rate(kind, a_, meas, g)[0], "to_value": self.rate(kind, b_, meas, g)[0],
                                     "change_points": pct(v), "lo_points": pct(lo), "hi_points": pct(hi), "tickets": int(round((self.hit[(kind, b_)][meas].astype(float) - self.hit[(kind, a_)][meas].astype(float)).sum()))})
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------------------------ f. Table 4.15 and Figure 4.8 data
    def table_f(self, grp: np.ndarray, methods: List[str]) -> Tuple[pd.DataFrame, pd.DataFrame]:
        rows, drows = [], []
        for kind in KINDS:
            gs = grp[self.sel[kind]]
            groups = [("A. past ticket, same issue", gs == "A"), ("B. past tickets, none about this issue", gs == "B"), ("C. no past ticket", gs == "C"), ("All validation tickets", np.ones(len(gs), bool))]
            for lab, g in groups:
                for m in methods:
                    v, lo, hi = self.rate(kind, m, "h3", g)
                    rows.append({"target": KNAME[kind], "group": lab, "method": m, "method_name": MNAME[m], "tickets": int(g.sum()), "right_in_top3": int(self.hit[(kind, m)]["h3"][g].sum()), "rate_points": pct(v),
                                 "lo_points": pct(lo), "hi_points": pct(hi), "pcs": int(self.sub[kind]["pc"][g].nunique())})
                for a, b, nm in (("LTRH", "LTR", "ranker, new graph minus old graph"), ("PRH", "PR", "PageRank alone, new minus old"), ("LTR", "LTRNOPR", "credit of GraphC: ranker with minus without"),
                                 ("LTRH", "LTRNOPR", "credit of GraphH: ranker with minus without")):
                    v, lo, hi = self.diff(kind, a, b, "h3", g)
                    drows.append({"target": KNAME[kind], "group": lab, "comparison": nm, "a": a, "b": b, "tickets": int(g.sum()), "difference_tickets": int(round((self.hit[(kind, a)]["h3"].astype(float) - self.hit[(kind, b)]["h3"].astype(float))[g].sum())),
                                  "difference_points": pct(v), "lo_points": pct(lo), "hi_points": pct(hi), "small_group_under_30": bool(g.sum() < 30)})
        return pd.DataFrame(rows), pd.DataFrame(drows)
