"""Similar-ticket retrieval (PLAN 8.4, contest retrieval): embeddings against TF-IDF cosine against a random past ticket. No training.

For a fold week, the queries are a seeded sample of the tickets of that week that have a known fix; the memory is every ticket with a known fix
that was fixed before the query was opened (tickets of the weeks from `memory_first_week`). A retrieved ticket is right when its fix class is the
query's. Measures per job: Recall@1, 3, 5 (a right ticket among the top k), Precision@3, MRR, and the chance precision. decide_retrieval() applies the
rule used so far: embeddings are adopted over TF-IDF only if they beat it on both MRR and Precision@3 (means over the folds). Ported from
_archive/old_src/orion_ew/ticketside/vectordb.py (retrieval) and evaluation/retrieval_eval.py (per_query). Settings: configs/contests/retrieval.yaml.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from ew.cases import folds as FO
from ew.classifiers import tickets as T
from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.contest.provider import DataProvider
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.evaluation import metrics as M

KS = (1, 3, 5)


def per_query(rel: np.ndarray) -> Dict[str, np.ndarray]:
    """[n_queries, top] booleans -> per-query Recall@k (a right ticket in the top k), Precision@3 and reciprocal rank."""
    rel = rel.astype(float)
    first = np.where(rel.any(1), rel.argmax(1), -1)
    out = {"mrr": np.where(first >= 0, 1.0 / np.maximum(first + 1, 1), 0.0)}
    for k in KS:
        out[f"recall_at_{k}"] = rel[:, :k].any(1).astype(float)
    out["precision_at_3"] = rel[:, :3].sum(1) / 3.0
    return out


class RetrievalProvider(DataProvider):
    """(memory, queries) of a fold: tickets with a known fix, their text and the time they were fixed."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, table: Optional[pd.DataFrame] = None):
        self.cfg = cfg or config.load_contest_config("retrieval")
        self.r = self.cfg["retrieval"]
        self._table = table

    def tickets(self) -> pd.DataFrame:
        if self._table is None:
            t = T.load_ticket_table(int(self.r["memory_first_week"]), int(self.r["last_week"]),
                                    ["short_description", "description", "resolution", "resolved_at", "closed_at"])
            t = t[T.known_fix(t["resolution"], self.r["unknown_fix"])].copy()
            t["fixed_at"] = pd.to_datetime(t.pop("resolved_at"), errors="coerce").fillna(pd.to_datetime(t.pop("closed_at"), errors="coerce"))
            iso = t["opened_at"].dt.isocalendar()
            t["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
            self._table = t[t["fixed_at"].notna()].reset_index(drop=True)
        return self._table

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        FO.assert_readable([fold])
        t = self.tickets()
        rng = np.random.RandomState(int(self.r["seed"]))
        q = t[t["week"] == fold]
        nq = int(self.r["smoke"]["queries"] if scale == "smoke" else self.r["queries"])
        if len(q) > nq:
            q = q.iloc[np.sort(rng.choice(len(q), nq, replace=False))]
        mem = t[(t["week"] <= fold) & (t["fixed_at"] < q["opened_at"].max())]
        if scale == "smoke" and len(mem) > int(self.r["smoke"]["memory_max"]):
            mem = mem.iloc[np.sort(rng.choice(len(mem), int(self.r["smoke"]["memory_max"]), replace=False))]
        mem, q = mem.reset_index(drop=True), q.reset_index(drop=True)
        mem["label"], q["label"] = 0, 1
        return mem, q

    def data_hash(self) -> str:
        """Hash of the two store build records (what the stores were built from); STEP 3C: the base class returned a fixed word."""
        from ew.cases import frame as FR
        return FR.data_identity()

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        build = paths.get_ticket_store() / "_build.json"
        return sha256_str(canonical_json({"scale": scale, "retrieval": self.r, "ticket_store": sha256_file(build) if build.is_file() else "missing"}))


class RetrievalCandidate(Candidate):
    def __init__(self, name: str, family: str, simplicity_rank: int, cfg: Dict[str, Any], store=None):
        super().__init__(name=name, family=family, simplicity_rank=simplicity_rank,
                         requires=("sklearn", "sentence_transformers") if family == "embedding" else ("sklearn",))
        self.cfg, self.r, self.store = cfg, cfg["retrieval"], store

    def _embed(self, table: pd.DataFrame) -> np.ndarray:
        from ew.explain.embed import EmbeddingStore
        store = self.store or EmbeddingStore()
        text = T.embedding_text(table)
        by_number = dict(zip(table["number"], text))
        return store.get(table["number"].tolist(), lambda miss: [by_number[n] for n in miss]).astype("float32")

    def fit_score(self, train, valid, params, seed):
        method = params["method"]
        top, chunk = int(params.get("top_k", self.r["top_k"])), int(self.r["chunk"])
        min_sim = params.get("min_similarity")                  # EXTENDED_GRIDS: a neighbour below this cosine similarity is not retrieved (None: no cut-off)
        ym, yq = train["resolution"].to_numpy(), valid["resolution"].to_numpy()
        fixed, opened = train["fixed_at"].to_numpy(), valid["opened_at"].to_numpy()
        rng = np.random.RandomState(seed)
        if method == "embeddings":
            em, eq = self._embed(train), self._embed(valid)
            sim = lambda a, b: eq[a:b] @ em.T                                                    # noqa: E731
        elif method == "tfidf":
            tf = {**self.r["tfidf"], **{k: params[k] for k in ("ngram_range", "min_df", "sublinear_tf", "max_features", "max_df") if k in params}}
            tf["ngram_range"] = tuple(tf["ngram_range"])
            vec = TfidfVectorizer(**tf)
            xm = vec.fit_transform(T.model_text(train))
            xq = vec.transform(T.model_text(valid))
            sim = lambda a, b: (xq[a:b] @ xm.T).toarray()                                        # noqa: E731
        else:
            sim = lambda a, b: rng.random((b - a, len(train)))                                   # noqa: E731
        rels, chance = [], []
        for a in range(0, len(valid), chunk):
            b = min(a + chunk, len(valid))
            s = sim(a, b)
            eligible = fixed[None, :] < opened[a:b][:, None]
            s = np.where(eligible, s, -np.inf)
            k = min(top, s.shape[1])
            idx = np.argpartition(-s, k - 1, axis=1)[:, :k]
            order = np.argsort(-np.take_along_axis(s, idx, axis=1), axis=1, kind="stable")
            idx = np.take_along_axis(idx, order, axis=1)
            got = np.take_along_axis(s, idx, axis=1)
            ok = np.isfinite(got) & (got >= float(min_sim) if min_sim is not None else True)
            rels.append((ym[idx] == yq[a:b, None]) & ok)
            chance.append(np.array([(ym[e] == y).mean() if e.any() else np.nan for e, y in zip(eligible, yq[a:b])]))
        rel = np.vstack(rels)
        pq = per_query(rel)
        m = {k: float(v.mean()) for k, v in pq.items()}
        m.update({"queries": int(len(valid)), "memory_tickets": int(len(train)), "chance_precision": float(np.nanmean(np.concatenate(chance))),
                  "queries_without_eligible_memory": int((~rel.any(1) & (rel.shape[1] == 0)).sum())})
        preds = pd.DataFrame({"pc_key": valid["ticket_key"].to_numpy(), "ref_day": pd.to_datetime(valid["opened_at"]).dt.strftime("%Y-%m-%d").to_numpy(),
                              "label": 1, "score": pq["mrr"], "precision_at_3": pq["precision_at_3"]})
        return preds, m, {**params, "top_k": top, "tfidf": {k: str(v) for k, v in tf.items()} if method == "tfidf" else None}


def make_retrieval_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: RetrievalCandidate(c["name"], c["family"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}


def decide_retrieval(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Winner by MRR, and the adoption rule: embeddings replace TF-IDF only if better on both MRR and Precision@3 (means over the folds)."""
    from ew.predictor import studies
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    if ok.empty:
        return None
    agg: Dict[Any, Dict[str, list]] = {}
    for r in ok.itertuples():
        m = json.loads(r.metrics_json)
        sid = (r.candidate, json.dumps(json.loads(r.params_json)["setting"], sort_keys=True))
        a = agg.setdefault(sid, {k: [] for k in ("mrr", "precision_at_3", "recall_at_1", "recall_at_3", "recall_at_5")})
        for k in a:
            a[k].append(m.get(k, np.nan))
    per_setting = {sid: {k: float(np.nanmean(v)) for k, v in d.items()} for sid, d in agg.items()}
    mean: Dict[str, Dict[str, float]] = {}                  # per candidate: its best setting by MRR (one setting each before EXTENDED_GRIDS, so the numbers are unchanged)
    for (cand, _), d in per_setting.items():
        if cand not in mean or d["mrr"] > mean[cand]["mrr"]:
            mean[cand] = d
    emb, tf = mean.get("embedding_cosine"), mean.get("tfidf_cosine")
    adopt = bool(emb and tf and emb["mrr"] > tf["mrr"] and emb["precision_at_3"] > tf["precision_at_3"])
    table = selector.setting_table(rows, scale, rules["metric"])
    winner = selector.rank(table)[0] if table else None
    return studies.write_outcome(contest, scale, {
        "means": mean, "embeddings_adopted_over_tfidf": adopt,
        "rule": "embeddings are adopted over TF-IDF only if they beat it on both MRR and Precision@3 (means over the folds)",
        "best_by_mrr": winner["candidate"] if winner else None,
        "serving_choice": "embedding_cosine" if adopt else "tfidf_cosine", "folds": sorted(ok["fold"].unique())})
