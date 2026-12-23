"""Adds the kg_v1 parts (fix label, embedder, vector stores, grouper, KG ranker) to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The earlier rows are kept."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.core import paths
from ew.kg import embed as EM
from ew.kg import groups as GR
from ew.kg import settings as S

MARK = "<!-- kg_v1 -->"


def rows() -> List[Dict[str, Any]]:
    emb = json.loads((EM.vdir() / "embedding_full.json").read_text())
    thr = json.loads((GR.gdir() / "chosen.json").read_text())["distance_threshold"]
    cmp_ = pd.read_csv(S.report_dir() / "vector_stores_comparison.csv")
    out: List[Dict[str, Any]] = []

    def add(part, algorithm, library, version, seed, example, items):
        for k, v, src in items:
            out.append({"part": part, "algorithm": algorithm, "library": library, "library_version": version, "seed": seed, "experiment_example": example, "parameter": k, "value": json.dumps(v), "source": src})

    add("fix label (kg_v1)", "store field `resolution`", "pandas", "", "none", "kg_v1_direct", [
        ("field", "resolution: 12 classes derived by the ticket pipeline from the close notes and close code with fixed keyword rules (configs/labels.yaml RESOLUTION_RULES); 'Unresolved / other' = unknown fix", "step 0 of kg_v1 (reports/kg_v1/step0_fix_label_profile.csv)"),
        ("classes", "the 11 known classes (each with at least 15 known training tickets of the 8 issues; rarer ones would be 'Other fix')", "kg_v1"),
        ("usable", "59.9% of the tickets of the 8 issues have a known class; the largest class is 17.3% of the known; no value over 80%", "kg_v1 rule (fill 50%, one value 80%)")])
    e = emb["embedder"]
    add("embedder (kg_v1)", "minilm", "sentence-transformers", emb["library_versions"].get("sentence_transformers", ""), "none", "kg_v1_direct", [
        ("model", e["model"], "kg_v1 brief"), ("embedding size", e.get("embedding_size", 384), "model"), ("max_seq_length", e["max_seq_length"], "model default"), ("batch_size", e["batch_size"], "project choice"),
        ("text", "short description + description + close notes of the ticket, spaces collapsed; CPU, local files only (offline); vectors normalised to length 1", "kg_v1 brief"),
        ("torch", emb["library_versions"].get("torch", ""), "installed"), ("tickets embedded", emb["tickets_embedded"], "P tickets resolved before 7 Sep 2026")])
    for _, r in cmp_.iterrows():
        add("vector store (kg_v1)", r["store"], "faiss-cpu" if r["store"] == "faiss_flat" else "qdrant-client", "", "none", "kg_v1_direct", [
            ("search", "exact" + (", IndexFlatIP on normalised vectors" if r["store"] == "faiss_flat" else ", local embedded mode (folder path, no server), cosine"), "kg_v1 brief"),
            ("size on disk (MB)", round(float(r["size_on_disk_mb"]), 1), "measured"), ("build seconds", round(float(r["build_seconds"]), 1), "measured"), ("ms per query (top 10, 1,000 queries)", round(float(r["ms_per_query"]), 2), "measured")])
    add("grouper (kg_v1)", "agglomerative", "scikit-learn", "", "none", "kg_v1_direct", [
        ("linkage", "average", "kg_v1"), ("metric", "cosine", "kg_v1 brief"), ("distance_threshold", thr, "chosen on the training weeks from {0.3, 0.4, 0.5} (5-fold-by-week, group's most common fix against the held-out ticket's fix)"),
        ("scope", "one clustering per issue on the training-week (W22-W31) tickets of the issue; other tickets join the nearest centroid within the threshold", "kg_v1 brief"),
        ("words", "5 most distinctive TF-IDF words per group; dictionary words (lower case, 3+ letters) in at least 20 training tickets", "kg_v1 brief")])
    sp = algos.spec("kg", "pagerank")
    add("KG ranker (kg_v1)", "pagerank", sp["library"], "", "none (deterministic)", "kg_v1_direct",
        [(k, v, "configs/algorithms.yaml") for k, v in sp["fixed"].items()] + [
        ("seeds", "the PC, its hardware model, the named issue and the PC's top 2 unusual detector families on the alert day (mixed_v2), equal restart weight", "kg_v1 brief"),
        ("node types", ["pc", "hardware model", "issue", "past ticket", "fix", "assignment group", "installed driver or application (100 apps + 100 drivers)", "detector family", "incident group"], "kg_v1 brief"),
        ("edge types", ["IS_MODEL", "HAS_INSTALLED", "RAISED", "UNUSUAL_IN", "ABOUT", "FIXED_BY", "HANDLED_BY", "SEEN_IN", "IN_GROUP", "SIMILAR_TO"], "kg_v1 brief (exactly these)"),
        ("past tickets", "tickets of the 8 issues resolved before the alert day (a graph is built for each of the five validation Saturdays)", "kg_v1 brief"),
        ("reference", "issue popularity: the most common fixes of the issue among tickets resolved before the day (comparison only)", "kg_v1 brief")])
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("kg_v1")]
    old = old[~((old["part"] == "KG ranker") & (old["algorithm"].astype(str).str.contains("none yet")))] if "KG ranker" in set(old["part"]) else old
    new = pd.DataFrame(rows())
    pd.concat([old, new], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    thr = json.loads((GR.gdir() / "chosen.json").read_text())["distance_threshold"]
    md += f"""
{MARK}
## Added by kg_v1 (30 Oct 2026): the knowledge graph at the end of both architectures

One method per part, fixed settings; rows of the CSV have parts ending in "(kg_v1)". The earlier rows are unchanged.

| part | algorithm | setting |
|---|---|---|
| fix label | the store's `resolution` class (11 known classes; 'Unresolved / other' = unknown) | step 0 of `KG_V1.md` |
| embedder | all-MiniLM-L6-v2 (sentence-transformers, local, 384 numbers, normalised) | text = short description + description + close notes; 256 tokens |
| vector store | FAISS IndexFlatIP and Qdrant local embedded, both exact | same vectors; compared in `KG_V1.md` |
| grouper | agglomerative clustering, cosine, average linkage, distance threshold {thr} | one clustering per issue on the training-week tickets; chosen from {{0.3, 0.4, 0.5}} on the training weeks |
| KG ranker | personalised PageRank (`src/ew/algos/kg/pagerank.py`) | restart 0.3, recency half-life 90 days, seeds PC + model + issue + top 2 unusual families, 10 edge types, vector (SIMILAR_TO) edges top 10 per ticket at cosine 0.6 or more |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
    print("ALGORITHMS record written")
