"""21-Q3 shared code for the graph items (4, 6, 11): the KG world with GraphH, the validation pairs of 21-L, and a GraphH walk with one link type removed. Saved models and saved scores only;
nothing is trained. Validation Saturdays W32-W36 (8 Aug - 5 Sep) and training weeks only; the test weeks and live weeks are not read.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import time
from pathlib import Path

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, "src")

import duckdb
import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew import algos
from ew.compare_v1 import kg as K
from ew.compare_v1 import kgh
from ew.compare_v1 import settings as S
from ew.core import paths
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2

ROOT = paths.get_root()
OUT = ROOT / "reports" / "examiner_21q3"
OUT.mkdir(parents=True, exist_ok=True)
RES3 = ROOT / "results" / "examiner_21q3"
RES3.mkdir(parents=True, exist_ok=True)
MIN_FREE_GB = 5.0
t0 = time.time()
KK = 8
RC = ROOT / "results" / "compare_v1"
SC = RC / "kg" / "scores"
ALERTS = ROOT / "results" / "kgh_v1" / "alerts_w15"


def log(m):
    print(time.strftime("%H:%M:%S ") + f"[{time.time() - t0:6.0f} s] " + m, flush=True)


def disk():
    g = shutil.disk_usage(ROOT).free / 1e9
    if g < MIN_FREE_GB:
        log(f"STOP: free disk {g:.1f} GB is under {MIN_FREE_GB:.0f} GB")
        sys.exit(2)
    return g


def world():
    con = duckdb.connect()
    con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{ROOT / 'results' / 'direct_daily_v1' / '_tmp'}'")
    W = kgh.WorldH(log)
    W._con = con
    return W


def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((RC / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))["setting_index"]


def validation_pairs():
    """All validation (ticket, issue) pairs of 21-L with the Saturday, PC, first issue and true labels (fix type, team); the row order is that of results/compare_v1/kg/reference.npz."""
    ref = np.load(RC / "kg" / "reference.npz", allow_pickle=True)
    P = FS.load_population()
    order = TK.train_order(P)
    bva = TK.block_tickets(P, "validation", order)
    fl = bva[[f"t{i}" for i in range(KK)]].to_numpy(bool)
    ti, ii = np.nonzero(fl)
    t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"])
    okpc = set(t0_.pc[t0_.any_target])
    keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]])
    ti, ii = ti[keep], ii[keep]
    assert len(ti) == len(ref["pair_ticket"]) and (ti == ref["pair_ticket"]).all() and (ii == ref["pair_issue"]).all()
    return pd.DataFrame({"ticket": ti, "issue": ii, "tk": bva["tk"].to_numpy()[ti], "pc": bva["pc"].to_numpy()[ti], "prim": bva["prim"].to_numpy()[ti], "day": pd.to_datetime(bva["sat"].to_numpy()[ti]),
                         "qk": ref["pair_qk"], "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})


# ------------------------------------------------------------------------------------------------ GraphH with one link type removed
LINK_BLOCKS = {"PC -> unusual family": ("pc", "family"), "PC -> driver": ("pc", "software"), "ticket -> hardware model": ("ticket", "model"), "ticket -> fix history": ("ticket", "fix"),
               "ticket -> team": ("ticket", "team")}


def ablate(g, link: str):
    """A shallow copy of the cached graph with the links of one type removed (the cached graph itself is never changed). Seeds that rest on the removed link are removed too: no family seeds and no family links
    for the added PC (PC -> unusual family), no driver links for the added PC (PC -> driver), no hardware-model seed (ticket -> hardware model)."""
    if link == "full graph":
        return g
    a, b = LINK_BLOCKS[link]
    names = list(g.off)
    starts = np.array([g.off[n][0] for n in names])
    blk = lambda x: np.array(names)[np.searchsorted(starts, x, side="right") - 1]
    sb, db = blk(g.src), blk(g.dst)
    drop = (sb == a) & (db == b)
    keep = ~drop
    h = copy.copy(g)
    s, d, w = g.src[keep], g.dst[keep], g.w[keep]
    h.src, h.dst, h.w = s, d, w
    h.A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([s, d]), np.concatenate([d, s]))), shape=(g.n, g.n)).tocsr()
    h.deg = np.asarray(h.A.sum(1)).ravel()
    h.invd = np.where(h.deg > 0, 1.0 / np.maximum(h.deg, 1e-300), 0.0)
    h.links_removed = int(drop.sum())
    if link == "PC -> unusual family":
        h.fam_pc = np.full_like(g.fam_pc, -1)
    elif link == "PC -> driver":
        h.present = np.zeros_like(g.present)
    elif link == "ticket -> hardware model":
        h.model_map = np.full_like(g.model_map, -1)
    return h


def score_walk(W, Q: pd.DataFrame, params: dict, link: str = "full graph") -> dict:
    """GraphH PageRank scores {kind: [queries, labels]} as WorldH.score_pr_h, on the graph with `link` removed."""
    base = W.base
    kinds = list(params)
    outs = {k: np.zeros((len(Q), len(W.target[k].classes)), dtype=np.float32) for k in kinds}
    pcix_all = np.array([base.pc_ix[p] for p in Q["pc"]])
    issue_all = Q["issue"].to_numpy().astype(int)
    by_set = {}
    full = {k: algos.build("kg", "pagerank_design", W._plug_params("PR", params[k]), S.SEED).params for k in kinds}
    for k in kinds:
        by_set.setdefault((params[k]["half_life"], full[k]["alpha"], full[k]["w_hist"], full[k]["w_model"], full[k]["max_iter"], full[k]["tolerance"]), []).append(k)
    removed = 0
    for (hl, alpha, wh, wm, mi, tol), ks in by_set.items():
        for day, idx in Q.groupby("day").groups.items():
            idx = np.asarray(idx)
            day = pd.Timestamp(day)
            g = ablate(W.graph_h(day, hl), link)
            removed = getattr(g, "links_removed", 0)
            c = W.context(ks[0], day)
            for s0 in range(0, len(idx), kgh.BATCH):
                sub = idx[s0:s0 + kgh.BATCH]
                X, ex = W._batch(g, c, pcix_all[sub], issue_all[sub], {"w_hist": wh, "w_model": wm})
                x = g.pagerank(X, float(alpha), int(mi), float(tol), ex)
                for k in ks:
                    a, b = g.off["fix" if k == "fixtype" else "team"]
                    blk = x[a:b].T
                    if k == "team":
                        full_ = np.zeros((len(sub), len(W.target[k].classes)))
                        full_[:, g.team_nodes] = blk
                        blk = full_
                    outs[k][sub] = blk
    log(f"  walk [{link}]: {len(Q):,} queries; links removed on the last day's graph: {removed:,}")
    return outs
