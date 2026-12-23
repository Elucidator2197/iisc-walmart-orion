"""Adds the kg_v2 parts to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The earlier rows are kept."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.core import paths
from ew.kg_v2 import settings as S

MARK = "<!-- kg_v2 -->"
PLUGS = [("B1", "popularity", "issue popularity"), ("B2", "popularity_model", "issue + hardware model popularity"), ("B3", "own_last", "the PC's own last label"), ("B4", "vote_knn", "vote of the 5 nearest past tickets (FAISS)"),
         ("G1", "pagerank_g1", "personalised PageRank"), ("G2", "pagerank_shap", "PageRank seeded by the SHAP families (direct alerts)"), ("G3", "node2vec", "node2vec embeddings, cosine to the PC + issue nodes")]


def rows() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    ch = json.loads((S.sub("fixtypes") / "chosen.json").read_text())
    base = {"library_version": "see library", "seed": 0, "experiment_example": "kg_v2_direct_G1"}
    for code, name, desc in PLUGS:
        spec = algos.spec("kg", name)
        p = {**(spec.get("fixed") or {}), **(spec.get("default") or {})}
        for k, v in p.items():
            out.append({"part": f"kg {code} (kg_v2)", "algorithm": name, "library": spec.get("library", ""), **base, "parameter": k, "value": json.dumps(v), "source": f"configs/algorithms.yaml ({desc})"})
    spec = algos.spec("grouper", "agglomerative_k")
    for k, v in {"metric": "cosine (Euclidean on unit vectors for Ward)", "linkage": ch["linkage"], "n_clusters": ch["k"], "grid_linkage": "average, complete, ward", "grid_n_clusters": "20, 30, 50",
                 "selection": "5-fold by week on W22-W31: held-out adjusted mutual information with the 11 resolution classes; readable = 80% of the types with 20+ training tickets and no type over 25% of the tickets; fewest types within 0.005 of the best",
                 "text": "close notes only (tickets of the 8 issues, opened W22-W31, resolved before 8 Aug 2026, with a note)", "labels": "5 most distinctive dictionary words (TF-IDF over the types), screened as in kg_v1, none for a type of under 5 training tickets"}.items():
        out.append({"part": "fix types (kg_v2)", "algorithm": "agglomerative_k", "library": spec.get("library", ""), **base, "parameter": k, "value": json.dumps(v), "source": "kg_v2 brief"})
    out.append({"part": "vector store (kg_v2)", "algorithm": "faiss_flat", "library": "faiss-cpu", **base, "parameter": "use", "value": json.dumps("FAISS IndexFlatIP is the only store run; qdrant_local stays a plug-in, not run"), "source": "kg_v2 brief"})
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("kg_v2")]
    pd.concat([old, pd.DataFrame(rows())], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    ch = json.loads((S.sub("fixtypes") / "chosen.json").read_text())
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by kg_v2 (31 Oct 2026): improve and compare the knowledge graph

| part | algorithm | setting |
|---|---|---|
| fix types | `grouper.agglomerative_k` on the MiniLM vectors of the close notes | {ch['k']} types, {ch['linkage']} linkage, chosen from {{20, 30, 50}} x {{average, complete, ward}} on the training weeks |
| B1 | `kg.popularity` | the labels of the past tickets about the issue, most common first |
| B2 | `kg.popularity_model` | the same on the PC's hardware model; the issue's counts below 10 known-label tickets |
| B3 | `kg.own_last` | the PC's most recently resolved ticket about the issue with a known label first, then B2 |
| B4 | `kg.vote_knn` (FAISS) | 5 nearest past tickets about the issue among the 300 nearest, weighted by cosine |
| G1 | `kg.pagerank_g1` | alpha 0.3, 100 iterations, recency half-life 90 days, 10 edge types, seeds PC + model + issue + 2 unusual families |
| G2 | `kg.pagerank_shap` | G1 with the 2 families of the largest summed SHAP push (direct A4) as seeds, for direct alerts |
| G3 | `kg.node2vec` | 64 dimensions, 10 walks of 20 nodes per node, p = q = 1, window 10, 5 epochs, negative 5; cosine to the PC + issue nodes |
| vector store | `vector_store.faiss_flat` | the only store run; Qdrant stays a plug-in |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
