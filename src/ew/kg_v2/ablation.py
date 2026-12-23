"""Ablation of G1 (personalised PageRank) in kg_v2: the graph is rebuilt without ONE edge type at a time (HAS_INSTALLED, SIMILAR_TO, UNUSUAL_IN, IS_MODEL, HANDLED_BY, IN_GROUP) and the same
queries are answered (given the true issue, the ticket's first issue, labels known): hit@1, hit@3 and MRR for the 11 resolution classes and for the fix types, with the paired change against the full graph
(95%, 1,000 resamples of PCs), the graph size (last Saturday) and the mean build time of the five graphs. Dropping an edge type leaves its nodes in the graph without those edges (their seeds
then carry no walk)."""

from __future__ import annotations

import time
from typing import Dict

import numpy as np
import pandas as pd

from ew import algos
from ew.kg import evaluate as EV
from ew.kg_v2 import evaluate as E2
from ew.kg_v2 import graph as G2
from ew.kg_v2 import settings as S
from ew.kg_v2 import targets as TG


def run(log=S.log) -> pd.DataFrame:
    t0 = time.time()
    S.check_disk("ablation")
    ctx = EV.Ctx(log)
    targets = TG.build(ctx.D)
    pipe = E2.Pipeline2(ctx, targets, log)
    base = pipe.base
    pairs = E2.all_pairs(ctx)
    pairs = E2.add_truth(ctx, pairs[pairs["pc"].isin(base.pc_ix)].reset_index(drop=True), targets)
    rows, size_rows = [], []
    variants = [()] + [(e,) for e in G2.ABLATE]
    log(f"ablation: {len(variants)} graphs x 5 Saturdays x 2 label sets; est. {len(variants) * 2 * 1.2:.0f} min, 0 MB of disk; free disk {S.free_gb():.1f} GB")
    for T in ("class", "fixtype"):
        sel = (pairs["issue"] == pairs["prim"]).to_numpy() & pairs[f"known_{T}"].to_numpy()
        sub = pairs[sel].reset_index(drop=True)
        Q = sub[["pc", "issue", "day"]].drop_duplicates().reset_index(drop=True)
        qk = sub.merge(Q.reset_index().rename(columns={"index": "qk"}), on=["pc", "issue", "day"], how="left")["qk"].to_numpy()
        true = sub[f"true_{T}"].to_numpy()
        mult = E2.mult_for(sub["pc"].to_numpy())
        H: Dict[str, Dict[str, np.ndarray]] = {}
        for drop in variants:
            name = "none (full graph)" if not drop else drop[0]
            tq = time.time()
            scores = np.zeros((len(Q), len(targets[T].classes)), dtype=np.float32)
            builds, nodes, edges = [], 0, 0
            for day, idx in Q.groupby("day").groups.items():
                idx = np.asarray(idx)
                c = pipe.context(T, pd.Timestamp(day), drop=drop, with_emb=False)
                r = algos.build("kg", "pagerank_g1", None, S.SEED).fit(c, pd.Timestamp(day))
                pcix = np.array([base.pc_ix[p] for p in Q["pc"].to_numpy()[idx]])
                iss = Q["issue"].to_numpy()[idx].astype(int)
                for a in range(0, len(idx), E2.BATCH):
                    ii = idx[a:a + E2.BATCH]
                    q = {"pc": pcix[a:a + E2.BATCH], "issue": iss[a:a + E2.BATCH], "fam": c.graph.fam_pc[pcix[a:a + E2.BATCH]]}
                    scores[ii] = r.score(q)
                builds.append(c.graph.build_seconds)
                nodes, edges = c.graph.n, len(c.graph.src)
            H[name] = E2.hit_arrays(scores[qk], true)
            size_rows.append({"label_set": T, "dropped_edge_type": name, "nodes_last_graph": nodes, "edges_last_graph": edges, "mean_build_seconds_5_graphs": float(np.mean(builds)), "query_seconds_all_days": time.time() - tq})
            log(f"  {T}: without {name}: hit@1 {H[name]['h1'].mean() * 100:.1f}%, hit@3 {H[name]['h3'].mean() * 100:.1f}% ({len(sub)} tickets, {time.time() - tq:.0f} s)")
        groups = [("TOTAL", np.ones(len(sub), bool))] + [(S.ISSUES[i], (sub["issue"] == i).to_numpy()) for i in range(S.K)]
        full = H["none (full graph)"]
        for lab, g in groups:
            for name, h in H.items():
                for meas, mn in (("h1", "hit_at_1"), ("h3", "hit_at_3"), ("rr", "mrr")):
                    x = h[meas].astype(float)
                    v, lo, hi = E2.interval(mult, g, x)
                    rec = {"label_set": T, "dropped_edge_type": name, "issue": lab, "measure": mn, "tickets": int(g.sum()), "value": v, "lo": lo, "hi": hi}
                    if name != "none (full graph)":
                        d = x - full[meas].astype(float)
                        dv, dlo, dhi = E2.interval(mult, g, d)
                        rec.update({"change_vs_full": dv, "change_lo": dlo, "change_hi": dhi})
                    rows.append(rec)
    out = pd.DataFrame(rows)
    sizes = pd.DataFrame(size_rows)
    out.to_csv(S.report_dir() / "ablation_hits.csv", index=False)
    sizes.to_csv(S.report_dir() / "ablation_graph_size.csv", index=False)
    log(f"ablation done in {time.time() - t0:.0f} s")
    return out
