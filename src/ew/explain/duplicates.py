"""Duplicate ticket groups (PLAN 8.5, contest duplicates).

Leader clustering in time order: a ticket joins the most similar open group opened inside the window if its embedding's cosine similarity to the group's
leader reaches the threshold, otherwise it starts a new group. Switches: same assignment group, same CI class (the clustering runs inside each partition),
and a templated-text cut (a ticket whose normalised title occurs more than N times on one day is left out: monitoring and bulk alerts). Tier 2 methods:
average-link clustering inside time blocks, and connected components over a k-nearest-neighbour graph. Truth = ServiceNow parent and problem links.
Measures: pair precision (share of within-group pairs that are linked), pair recall (share of linked pairs found together), pair F1 (decides), root-cause
purity against chance (fix class), share of tickets grouped, group size (median, 95th percentile), merged triage steps. Ported from
_archive/old_src/orion_ew/ticketside/duplicates.py and vectordb.py (leader_groups, truth_pairs, score_groups). Settings: configs/contests/duplicates.yaml.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.classifiers import tickets as T
from ew.contest.candidate import Candidate
from ew.contest.provider import DataProvider
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str

UNKNOWN = "Unresolved / other"


# ------------------------------------------------------------------------------------------------ preparation
def norm_title(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.lower().str.replace(r"\d+", "#", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()


def templated(table: pd.DataFrame, cut: int) -> np.ndarray:
    """True for tickets whose normalised title occurs more than `cut` times on their opening day."""
    key = pd.DataFrame({"t": norm_title(table["short_description"]).to_numpy(), "d": pd.to_datetime(table["opened_at"]).dt.normalize().to_numpy()})
    cnt = key.groupby(["d", "t"])["t"].transform("size")
    return ((cnt > cut) & (key["t"] != "")).to_numpy()


# ------------------------------------------------------------------------------------------------ the methods
def leader_groups(emb: np.ndarray, opened: np.ndarray, threshold: float, window_days: int, batch: int = 256) -> np.ndarray:
    """Group id (= position of the group's leader) of each ticket, tickets taken in time order."""
    order = np.argsort(opened, kind="stable")
    gid = np.full(len(order), -1)
    leaders: List[int] = []
    leader_t: List[Any] = []
    win = np.timedelta64(int(window_days), "D")
    for a in range(0, len(order), batch):
        chunk = order[a:a + batch]
        if leaders:
            lt = np.array(leader_t)
            live = np.flatnonzero(lt >= opened[chunk[0]] - win)
            if len(live):
                sims = emb[chunk] @ emb[np.array(leaders)[live]].T
                sims[(lt[live][None, :] < opened[chunk][:, None] - win)] = -1
                best = sims.argmax(1)
                hit = sims[np.arange(len(chunk)), best] >= threshold
                gid[chunk[hit]] = gid[np.array(leaders)[live][best[hit]]]
        new: List[int] = []                       # a chunk spans minutes, so leaders started inside it are within the window
        for i in chunk[gid[chunk] < 0]:
            if new:
                s = emb[new] @ emb[i]
                j = int(s.argmax())
                if s[j] >= threshold:
                    gid[i] = gid[new[j]]
                    continue
            gid[i] = i
            new.append(i)
        leaders += new
        leader_t += [opened[i] for i in new]
    return gid


def _time_blocks(opened: np.ndarray, window_days: int, chunk: int) -> List[np.ndarray]:
    """Index blocks in time order: a new block starts every `window_days` days, and a block is split when it has more than `chunk` tickets."""
    order = np.argsort(opened, kind="stable")
    day = ((opened[order] - opened[order][0]) / np.timedelta64(1, "D")).astype(float) // max(1, window_days) if len(order) else np.array([])
    blocks: List[np.ndarray] = []
    for d in np.unique(day):
        idx = order[day == d]
        blocks += [idx[i:i + chunk] for i in range(0, len(idx), chunk)]
    return blocks


def average_link_groups(emb: np.ndarray, opened: np.ndarray, threshold: float, window_days: int, chunk: int) -> np.ndarray:
    """Average-link agglomerative clustering (cosine distance) inside time blocks; a cluster is a group."""
    from sklearn.cluster import AgglomerativeClustering
    gid = np.arange(len(emb))
    for blk in _time_blocks(opened, window_days, chunk):
        if len(blk) < 2:
            continue
        lab = AgglomerativeClustering(n_clusters=None, distance_threshold=1.0 - threshold, metric="cosine", linkage="average").fit_predict(emb[blk])
        first = {}
        for pos, l in zip(blk, lab):
            first.setdefault(l, pos)
        gid[blk] = [first[l] for l in lab]
    return gid


def knn_graph_groups(emb: np.ndarray, opened: np.ndarray, k: int, threshold: float, window_days: int, chunk: int) -> np.ndarray:
    """Connected components of the graph that links each ticket to its k nearest tickets (inside the window) with similarity >= threshold."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    order = np.argsort(opened, kind="stable")
    t = opened[order]
    e = emb[order]
    win = np.timedelta64(int(window_days), "D")
    rows, cols = [], []
    for a in range(0, len(order), chunk):
        b = min(a + chunk, len(order))
        lo = int(np.searchsorted(t, t[a] - win, side="left"))
        hi = int(np.searchsorted(t, t[b - 1] + win, side="right"))
        s = e[a:b] @ e[lo:hi].T
        near = np.abs((t[a:b][:, None] - t[lo:hi][None, :]) / np.timedelta64(1, "D")) <= window_days
        s = np.where(near, s, -1)
        s[np.arange(b - a), np.arange(a, b) - lo] = -1                            # not itself
        kk = min(k, s.shape[1] - 1) if s.shape[1] > 1 else 0
        if kk <= 0:
            continue
        top = np.argpartition(-s, kk - 1, axis=1)[:, :kk]
        vals = np.take_along_axis(s, top, axis=1)
        r, c = np.nonzero(vals >= threshold)
        rows += list(a + r)
        cols += list(lo + top[r, c])
    n = len(order)
    g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    _, comp = connected_components(g, directed=False)
    first = {}
    gid_sorted = np.array([first.setdefault(c, i) for i, c in enumerate(comp)])
    gid = np.empty(n, dtype=int)
    gid[order] = order[gid_sorted]
    return gid


def grouped(emb: np.ndarray, opened: np.ndarray, partition: Optional[np.ndarray], method: str, p: Dict[str, Any], batch: int, chunk: int) -> np.ndarray:
    """Group ids of the tickets; the method runs inside each partition (same assignment group / same CI class)."""
    def one(e, o):
        if method == "average_link":
            return average_link_groups(e, o, float(p["threshold"]), int(p["window_days"]), chunk)
        if method == "knn_graph":
            return knn_graph_groups(e, o, int(p["k"]), float(p["threshold"]), int(p["window_days"]), chunk)
        return leader_groups(e, o, float(p["threshold"]), int(p["window_days"]), batch)
    gid = np.arange(len(emb))
    if partition is None:
        return one(emb, opened) if len(emb) > 1 else gid
    for _, pos in pd.Series(np.arange(len(emb))).groupby(partition):
        q = pos.to_numpy()
        if len(q) > 1:
            gid[q] = q[one(emb[q], opened[q])]
    return gid


# ------------------------------------------------------------------------------------------------ truth and measures
def truth_pairs(table: pd.DataFrame, window_days: int) -> set:
    """Linked pairs (positions in `table`): inside each parent-incident or problem group, each ticket is paired with the previous one in time if opened
    within the window (linear in the group size)."""
    pos = {n: i for i, n in enumerate(table["number"])}
    t = pd.to_datetime(table["opened_at"]).to_numpy()
    win = np.timedelta64(int(window_days), "D")
    pairs = set()
    for key in ("parent_incident", "problem_id"):
        groups: Dict[str, set] = defaultdict(set)
        for i, v in enumerate(table[key].fillna("").astype(str)):
            if v:
                groups[v].add(i)
                if key == "parent_incident" and v in pos:
                    groups[v].add(pos[v])
        for g in groups.values():
            g = sorted(g, key=lambda i: t[i])
            pairs.update((a, b) for a, b in zip(g, g[1:]) if t[b] - t[a] <= win)
    return pairs


def _pairs(s: pd.Series) -> pd.Series:
    return s * (s - 1) / 2


def pair_measures(gid: np.ndarray, table: pd.DataFrame, pairs: set) -> Dict[str, Any]:
    """Pair precision, recall and F1, purity against chance, share grouped, group sizes."""
    num = table["number"].to_numpy()
    par = table["parent_incident"].fillna("").astype(str).to_numpy()
    parents = set(par[par != ""])
    par = np.where(par != "", par, np.where(np.isin(num, list(parents)), num, ""))
    prob = table["problem_id"].fillna("").astype(str).to_numpy()
    d = pd.DataFrame({"g": gid, "par": par, "prob": prob})
    size = d["g"].map(d["g"].value_counts())
    multi = d[(size > 1).to_numpy()]
    if len(multi):
        tot = _pairs(multi.groupby("g").size())
        a = _pairs(multi[multi["par"] != ""].groupby(["g", "par"]).size()).groupby(level=0).sum()
        b = _pairs(multi[multi["prob"] != ""].groupby(["g", "prob"]).size()).groupby(level=0).sum()
        ab = _pairs(multi[(multi["par"] != "") & (multi["prob"] != "")].groupby(["g", "par", "prob"]).size()).groupby(level=0).sum()
        linked = (a.reindex(tot.index, fill_value=0) + b.reindex(tot.index, fill_value=0) - ab.reindex(tot.index, fill_value=0)).sum()
        precision = float(linked / tot.sum()) if tot.sum() else float("nan")
        total_pairs = float(tot.sum())
    else:
        precision, total_pairs = float("nan"), 0.0
    found = sum(gid[a] == gid[b] for a, b in pairs)
    recall = found / len(pairs) if pairs else float("nan")
    f1 = 2 * precision * recall / (precision + recall) if precision == precision and recall == recall and precision + recall > 0 else (0.0 if precision == precision and recall == recall else float("nan"))
    sizes = pd.Series(gid).value_counts()
    g2 = sizes[sizes > 1]
    cause = table["resolution"].fillna(UNKNOWN).astype(str).to_numpy()
    c = pd.DataFrame({"g": gid, "c": cause})
    c = c[c["g"].isin(g2.index) & (c["c"] != UNKNOWN)]
    same = _pairs(c.groupby(["g", "c"]).size()).sum()
    tot_c = _pairs(c.groupby("g").size()).sum()
    known = cause[cause != UNKNOWN]
    return {"pair_precision": precision, "pair_recall": float(recall), "pair_f1": float(f1), "linked_pairs": int(len(pairs)), "within_group_pairs": total_pairs,
            "purity": float(same / tot_c) if tot_c else float("nan"),
            "chance_purity": float((pd.Series(known).value_counts(normalize=True) ** 2).sum()) if len(known) else float("nan"),
            "share_grouped": float(g2.sum() / len(gid)) if len(gid) else float("nan"), "groups_of_2plus": int(len(g2)),
            "group_size_median": float(g2.median()) if len(g2) else float("nan"), "group_size_p95": float(g2.quantile(0.95)) if len(g2) else float("nan"),
            "group_size_max": int(sizes.max()) if len(sizes) else 0, "merged_triage_steps": int((g2 - 1).sum())}


# ------------------------------------------------------------------------------------------------ provider and candidate
class DuplicatesProvider(DataProvider):
    """The tickets of a fold's week (no training): text columns, links, fix class."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, table: Optional[pd.DataFrame] = None):
        self.cfg = cfg or config.load_contest_config("duplicates")
        self.d = self.cfg["duplicates"]
        self._table = table

    def tickets(self) -> pd.DataFrame:
        if self._table is None:
            cols = ["short_description", "description", "assignment_group", "u_ci_class_name", "parent_incident", "problem_id", "resolution"]
            t = T.load_ticket_table(int(self.d["first_week"]), int(self.d["last_week"]), cols)
            iso = t["opened_at"].dt.isocalendar()
            t["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
            self._table = t
        return self._table

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        FO.assert_readable([fold])
        t = self.tickets()
        w = t[t["week"] == fold].sort_values("opened_at")
        if scale == "smoke":
            w = w.iloc[:int(self.d["smoke"]["max_tickets"])]
        w = w.reset_index(drop=True)
        w["label"] = ((w["parent_incident"].fillna("") != "") | (w["problem_id"].fillna("") != "")).astype(int)
        return w.iloc[0:0].copy(), w

    def data_hash(self) -> str:
        """Hash of the two store build records (what the stores were built from); STEP 3C: the base class returned a fixed word."""
        from ew.cases import frame as FR
        return FR.data_identity()

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        build = paths.get_ticket_store() / "_build.json"
        return sha256_str(canonical_json({"scale": scale, "duplicates": self.d, "ticket_store": sha256_file(build) if build.is_file() else "missing"}))


class DuplicatesCandidate(Candidate):
    def __init__(self, name: str, family: str, simplicity_rank: int, cfg: Dict[str, Any], store=None):
        super().__init__(name=name, family=family, simplicity_rank=simplicity_rank, requires=("sklearn", "sentence_transformers"))
        self.cfg, self.d, self.store = cfg, cfg["duplicates"], store

    def _embed(self, table: pd.DataFrame) -> np.ndarray:
        from ew.explain.embed import EmbeddingStore
        store = self.store or EmbeddingStore()
        text = T.embedding_text(table)
        by_number = dict(zip(table["number"], text))
        return store.get(table["number"].tolist(), lambda miss: [by_number[n] for n in miss]).astype("float32")

    def fit_score(self, train, valid, params, seed):
        method = self.name
        tpl = templated(valid, int(params["template_cut"]))
        keep = np.flatnonzero(~tpl)
        kept = valid.iloc[keep].reset_index(drop=True)
        emb = self._embed(kept)
        opened = pd.to_datetime(kept["opened_at"]).to_numpy()
        parts = []
        if params.get("same_group"):
            parts.append(kept["assignment_group"].fillna("").astype(str))
        if params.get("same_ci"):
            parts.append(kept["u_ci_class_name"].fillna("").astype(str))
        partition = None if not parts else (parts[0] if len(parts) == 1 else parts[0] + "|" + parts[1]).to_numpy()
        gid = grouped(emb, opened, partition, method, params, int(self.d["batch"]), int(self.d["chunk"]))
        m = pair_measures(gid, kept, truth_pairs(kept, int(params["window_days"])))
        m.update({"tickets": int(len(valid)), "tickets_templated_out": int(tpl.sum()), "tickets_grouped_input": int(len(kept))})
        size = pd.Series(gid).map(pd.Series(gid).value_counts()).to_numpy()
        preds = pd.DataFrame({"pc_key": kept["ticket_key"].to_numpy(), "ref_day": kept["opened_at"].dt.strftime("%Y-%m-%d").to_numpy(), "label": kept["label"].to_numpy(),
                              "score": size.astype(float), "group": [T.ticket_key(kept["number"].iloc[g]) for g in gid]})
        return preds, m, {**params, "method": method}


def make_duplicate_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: DuplicatesCandidate(c["name"], c["family"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}
