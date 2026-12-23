"""Fix method 5: the nearest past case tickets by TF-IDF on the ticket text, without the graph (k 5, 15, 30; plan 9.7). The k most similar training case
tickets with a known fix vote for their fix. Text = title + description (model_text); TF-IDF settings are those of the fix classifier."""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ew.explain.kg.context import KGData
from ew.explain.kg.nearest_cases import vote


def scores(ctx: KGData, k: int, tfidf: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    known = (ctx.train_cases["fix_class"] != "").to_numpy()
    pool = ctx.train_cases[known]
    tf = dict(tfidf)
    tf["ngram_range"] = tuple(tf["ngram_range"])
    vec = TfidfVectorizer(**tf)
    xp = vec.fit_transform(pool["text"])
    xq = vec.transform(ctx.valid["text"])
    sim = (xq @ xp.T).toarray()
    labels = pool["fix_class"].to_numpy()
    proba, order = vote(sim, labels, ctx.classes, k)
    return proba + 1e-6 * ctx.prior()[None, :], order, labels
