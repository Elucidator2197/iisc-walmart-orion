"""Step 21-G: node and link counts of the FINAL knowledge graph (compare_v1 `GraphC`: 41 fix types, 100 drivers, no incident groups, no SIMILAR_TO, no PC-model link, TICKET_MODEL added) on each validation
Saturday. The graph is built in memory exactly as compare_v1 builds it (ew.compare_v1.kgw.World.graph -> GraphC) and only COUNTED: no score, no model, no query. One process (spawned, not forked), one thread.

Run (project folder):  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/KG_GRAPH_WEEKS_V1_scripts/graph_final_by_week.py
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from types import SimpleNamespace

import duckdb
import numpy as np
import pandas as pd

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from ew.compare_v1 import kgw
from ew.core import paths
from ew.kg import graph as G0
from ew.kg import groups as GR
from ew.kg import query as QU
from ew.kg_v2 import targets as TG2

OUT = paths.get_root() / "reports" / "kg_final"
SATS = [pd.Timestamp("2026-08-08") + pd.Timedelta(days=7 * k) for k in range(5)]
EXPECT = {"nodes_total": 23345, "links_without_driver": 83372, "FIXED_BY": 9880, "TICKET_MODEL": 11181}
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)
assert shutil.disk_usage(paths.get_root()).free / 1e9 >= 14.0, "free disk under 14 GB"
OUT.mkdir(parents=True, exist_ok=True)

# ---- the world of compare_v1 without its evaluation frame (same steps as kgw.World.__init__; nothing is scored)
D = GR.Data()
gid = np.load(GR.gdir() / "gid.npy")
why = QU.Why()
w = kgw.World.__new__(kgw.World)
w.log, w.ctx, w.D = log, SimpleNamespace(D=D, gid=gid, why=why), D
T2 = TG2.build(D)
ft = T2["fixtype"]
labels = np.array([None if (x is None or x in kgw.GENERIC) else x for x in ft.labels], dtype=object)
keep = [c for c in ft.classes if c not in kgw.GENERIC]
pcs_all = list(dict.fromkeys(D.t["pc"].to_numpy()[D.target]))
w.base = G0.Inputs(D, gid, pcs_all, lambda pc_of, sat: why.top2(pc_of, sat), None, log)
import copy
inp = copy.copy(w.base)
inp.fix = labels[w.base.rows]
inp.classes = list(keep)
w.inp = {"fixtype": inp}
w._ctx, w._graph, w._day = {}, {}, {}
con = duckdb.connect()
con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{paths.get_root() / 'results' / 'direct_daily_v1' / '_tmp'}'")
w._con = con
log(f"world: {len(inp.rows):,} candidate past tickets, {len(inp.pcs):,} PCs, {len(inp.models)} models, {len(inp.teams)} teams, {len(keep)} fix types")

LINKS = [("pc", "ticket", "RAISED"), ("ticket", "issue", "ABOUT"), ("ticket", "fix", "FIXED_BY"), ("ticket", "team", "HANDLED_BY"), ("ticket", "model", "TICKET_MODEL"), ("issue", "family", "SEEN_IN"),
         ("pc", "family", "UNUSUAL_IN"), ("pc", "software", "HAS_INSTALLED")]
NODE_NAME = {"pc": "PC", "model": "hardware model", "issue": "issue", "ticket": "past ticket", "fix": "fix type", "team": "team", "software": "driver", "family": "reading family"}
nodes, links, check = [], [], []
first_opened = pd.Series(pd.to_datetime(D.t["opened"].to_numpy()[D.target]), index=D.t["pc"].to_numpy()[D.target]).groupby(level=0).min()
for s in SATS:
    g = w.graph(s, 90.0)
    names = list(g.off)
    starts = np.array([g.off[n][0] for n in names])
    blk = lambda x: np.array(names)[np.searchsorted(starts, x, side="right") - 1]
    sb, db = blk(g.src), blk(g.dst)
    day = str(s.date())
    for n, (a, b) in g.off.items():
        nodes.append({"day": day, "node_type": NODE_NAME[n], "nodes": int(b - a)})
    cnt = {}
    for a, b, name in LINKS:
        cnt[name] = int(((sb == a) & (db == b)).sum())
        links.append({"day": day, "link_type": {"HAS_INSTALLED": "PC -> driver (HAS_INSTALLED)"}.get(name, name), "links": cnt[name]})
    assert sum(cnt.values()) == len(g.src), "an edge fell in no link type"
    # checks for the question "does anything use a ticket opened on or after this Saturday?"
    pt_open = pd.to_datetime(g.inp.opened[g.pt])
    pc_first = first_opened.reindex(g.inp.pcs)
    future_only = int((pc_first >= s).sum())
    pc_ix_future = np.flatnonzero((pc_first >= s).to_numpy())
    is_future_pc = np.zeros(len(g.inp.pcs), bool); is_future_pc[pc_ix_future] = True
    pcn = g.src - g.off["pc"][0]
    pcl = (sb == "pc")
    check.append({"day": day, "ticket_nodes": len(g.pt), "latest_opened_of_a_ticket_node": str(pt_open.max()), "latest_resolved_of_a_ticket_node": str(pd.Timestamp(g.max_resolved)),
                  "pc_nodes": len(g.inp.pcs), "pc_nodes_with_no_ticket_opened_before_this_saturday": future_only,
                  "pc_nodes_with_no_past_ticket_node": int(len(g.inp.pcs) - len(set(g.inp.pc_ix[p] for p in g.inp.pc_of[g.pt]))),
                  "driver_links_of_those_pcs": int((pcl & (db == "software") & is_future_pc[np.clip(pcn, 0, len(is_future_pc) - 1)]).sum()),
                  "family_links_of_those_pcs": int((pcl & (db == "family") & is_future_pc[np.clip(pcn, 0, len(is_future_pc) - 1)]).sum()),
                  "model_nodes": len(g.inp.models), "team_nodes": len(g.inp.teams)})
    log(f"{day}: {g.n:,} nodes, {sum(v for k, v in cnt.items() if k != 'HAS_INSTALLED'):,} links without PC->driver, FIXED_BY {cnt['FIXED_BY']:,}, TICKET_MODEL {cnt['TICKET_MODEL']:,}")
    if day == "2026-09-05":
        got = {"nodes_total": g.n, "links_without_driver": sum(v for k, v in cnt.items() if k != "HAS_INSTALLED"), "FIXED_BY": cnt["FIXED_BY"], "TICKET_MODEL": cnt["TICKET_MODEL"]}
        if got != EXPECT:
            print("STOP: the 5 Sep counts differ from the published ones:", got, "expected", EXPECT)
            sys.exit(3)
        log("5 Sep 2026 reproduced: " + str(got))
pd.DataFrame(nodes).to_csv(OUT / "graph_final_nodes_by_week.csv", index=False)
pd.DataFrame(links).to_csv(OUT / "graph_final_links_by_week.csv", index=False)
pd.DataFrame(check).to_csv(OUT / "graph_final_future_check.csv", index=False)
log(f"written to {OUT}")
