"""Step 21-L, part 1 and 2: GraphH vs GraphC. Node and link counts on the five validation Saturdays (8, 15, 22, 29 Aug, 5 Sep 2026), the date checks, and the exactness test of the query-time PC (the walk with the
added PC against the graph built with that PC in). Nothing is scored; no model. One process, one thread, spawned.

Run (project folder):  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/KG_H_V1_scripts/h1_sizes.py
"""
from __future__ import annotations

import os
import shutil
import sys
import time

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")

import duckdb
import numpy as np
import pandas as pd

from ew.compare_v1 import kgh
from ew.compare_v1 import kgw
from ew.core import paths

OUT = paths.get_root() / "reports" / "kg_final"
SATS = [pd.Timestamp("2026-08-08") + pd.Timedelta(days=7 * k) for k in range(5)]
CORRECTED_5SEP_C = {"links_without_driver": 83371, "TICKET_MODEL": 11180}
t0 = time.time()


def log(m):
    print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)


def free():
    return shutil.disk_usage(paths.get_root()).free / 1e9


assert free() >= 14.0, "free disk under 14 GB"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect()
con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{paths.get_root() / 'results' / 'direct_daily_v1' / '_tmp'}'")
W = kgh.WorldH.light(log, con)
inp = W.inp["fixtype"]
log(f"world: {len(inp.rows):,} candidate past tickets, {len(inp.pcs):,} PCs, {len(inp.models)} models, {len(inp.teams)} teams, {len(inp.classes)} fix types")

first_opened = pd.Series(pd.to_datetime(W.D.t["opened"].to_numpy()[W.D.target]), index=W.D.t["pc"].to_numpy()[W.D.target]).groupby(level=0).min()
nodes = {"graph_c": [], "graph_h": []}
links = {"graph_c": [], "graph_h": []}
check = []
for s in SATS:
    day = str(s.date())
    pres, fam_pc = W.day_state(s)
    gc = W.graph(s, 90.0)
    gh = W.graph_h(s, 90.0)
    for name, g in (("graph_c", gc), ("graph_h", gh)):
        nd = g.node_counts() if name == "graph_h" else {kgh.NODE_NAME[n]: int(b - a) for n, (a, b) in g.off.items()}
        for k, v in nd.items():
            nodes[name].append({"day": day, "type": k, "count": v})
        nodes[name].append({"day": day, "type": "total", "count": int(g.n)})
        lc = kgh.link_counts(g)
        for k, v in lc.items():
            links[name].append({"day": day, "type": {"HAS_INSTALLED": "PC -> driver (HAS_INSTALLED)"}.get(k, k), "count": v})
        wo = sum(v for k, v in lc.items() if k != "HAS_INSTALLED")
        links[name].append({"day": day, "type": "total without PC -> driver", "count": int(wo)})
        links[name].append({"day": day, "type": "total with PC -> driver", "count": int(sum(lc.values()))})
        log(f"{day} {name}: {g.n:,} nodes, {wo:,} links without PC->driver, PC->driver {lc['HAS_INSTALLED']:,}, FIXED_BY {lc['FIXED_BY']:,}, TICKET_MODEL {lc['TICKET_MODEL']:,}")
        if name == "graph_c" and day == "2026-09-05":
            got = {"links_without_driver": wo, "TICKET_MODEL": lc["TICKET_MODEL"]}
            ok = got == CORRECTED_5SEP_C
            log(f"GraphC 5 Sep against the corrected values {CORRECTED_5SEP_C}: got {got} -> {'reproduced' if ok else 'DIFFERENT'}")
    # future checks, both graphs
    pc_first = first_opened.reindex(inp.pcs)
    is_future_pc = (pc_first >= s).to_numpy()
    for name, g in (("graph_c", gc), ("graph_h", gh)):
        pt = g.pt
        has_ticket = np.zeros(len(inp.pcs), bool)
        has_ticket[[inp.pc_ix[p] for p in inp.pc_of[pt]]] = True
        if name == "graph_h":
            pcn = g.pc_nodes
        else:
            pcn = np.arange(len(inp.pcs))
        model_with = np.unique(inp.model_of[[inp.pc_ix[p] for p in inp.pc_of[pt]]])
        team_with = np.unique(inp.team_of[pt][inp.team_of[pt] >= 0])
        n_model = len(g.model_nodes) if name == "graph_h" else len(inp.models)
        n_team = len(g.team_nodes) if name == "graph_h" else len(inp.teams)
        check.append({"day": day, "graph": name, "ticket_nodes": len(pt), "latest_resolved_of_a_ticket_node": str(pd.Timestamp(g.max_resolved)), "latest_opened_of_a_ticket_node": str(pd.to_datetime(inp.opened[pt]).max()),
                      "pc_nodes": len(pcn), "pc_nodes_with_no_past_ticket": int((~has_ticket[pcn]).sum()), "pc_nodes_whose_first_ticket_opens_on_or_after_the_day": int(is_future_pc[pcn].sum()),
                      "model_nodes": n_model, "model_nodes_with_no_past_ticket": int(n_model - len([m for m in model_with if m >= 0])), "team_nodes": n_team, "team_nodes_with_no_past_ticket": int(n_team - len(team_with))})
pd.DataFrame(check).to_csv(OUT / "graph_h_future_check.csv", index=False)
for name in nodes:
    pd.DataFrame(nodes[name]).to_csv(OUT / f"{name}_nodes_by_week.csv", index=False)
    pd.DataFrame(links[name]).to_csv(OUT / f"{name}_links_by_week.csv", index=False)
log("size tables written")

# ---- exactness of the query-time PC: walk with the added PC against the graph built with that PC in
s = SATS[0]
pres, fam_pc = W.day_state(s)
gh = W.graph_h(s, 90.0)
rng = np.random.RandomState(0)
non_nodes = np.flatnonzero(gh.pc_map < 0)
nodes_ = np.flatnonzero(gh.pc_map >= 0)
test_pcs = np.concatenate([rng.choice(non_nodes, 6, replace=False), rng.choice(nodes_, 3, replace=False)])
issue = rng.randint(0, 8, len(test_pcs))
c = W.context("fixtype", s)
params = {"alpha": 0.5, "w_hist": 5, "w_model": 3}
X, ex = W._batch(gh, c, test_pcs, issue, params)
xb = gh.pagerank(X, 0.5, 100, 1e-9, ex)
worst = 0.0
for k, pc in enumerate(test_pcs):
    explicit = kgh.GraphH(inp, s, pres, fam_pc, 90.0, extra_pcs=[int(pc)])
    Xe, ex_e = W._batch(explicit, c, test_pcs[k:k + 1], issue[k:k + 1], params)
    assert len(ex_e[0]) == 0, "the explicit graph still wants an added PC"
    xe = explicit.pagerank_plain(Xe[:explicit.n], 0.5, 100, 1e-9)
    for blk in ("fix", "team", "ticket", "issue"):
        a, b = gh.off[blk]
        a2, b2 = explicit.off[blk]
        d = np.abs(xb[a:b, k] - xe[a2:b2, 0]).max()
        worst = max(worst, d)
    kind = "added at query time" if gh.pc_map[pc] < 0 else "already a node"
    log(f"  exactness test PC {k} ({kind}): largest difference over fix, team, ticket, issue blocks {worst:.2e}")
log(f"exactness test: largest difference {worst:.2e} (tolerance of the walk 1e-9)")
assert worst < 1e-8, "the batched added-PC walk differs from the built graph"
pd.DataFrame([{"test": "added PC at query time vs graph built with the PC", "day": str(s.date()), "queries": len(test_pcs), "of_them_added_at_query_time": 6, "largest_abs_difference": worst}]).to_csv(OUT / "graph_h_exactness_test.csv", index=False)
log(f"done, free disk {free():.1f} GB")
