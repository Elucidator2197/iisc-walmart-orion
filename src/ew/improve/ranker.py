"""The fix-type and team ranker stage of BASE: the step-21 learned ranker (LightGBM LambdaRank on the B1, B2, B3 and PageRank scores) with its chosen setting. `stored` = its saved validation scores;
`refit` rebuilds them from the saved B1/B2/B3/PageRank scores with the same setting, seed and training queries (used by the switches-off check)."""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np

from ew import algos
from ew.compare_v1 import kg as K
from ew.improve import settings as S


def stored(P: K.Prep, kind: str) -> np.ndarray:
    return K.chosen_scores(P, "LTR", kind)


def refit(P: K.Prep, kind: str) -> np.ndarray:
    rec = K.chosen("LTR", kind)
    setting = rec["setting"]
    cB2, cB3, cPR = K.chosen("B2", kind), K.chosen("B3", kind), K.chosen("PR", kind)
    ld = lambda m, r, part: np.load(K.sdir("scores") / f"{m}_{r['setting_index']}_{kind}_{part}.npy")
    sB1 = (np.load(K.sdir("scores") / f"B1_0_{kind}_T.npy"), np.load(K.sdir("scores") / f"B1_0_{kind}_V.npy"))
    FT = K.features(P, kind, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), ld("PR", cPR, "T"), P.train_q["issue"].to_numpy())
    FV = K.features(P, kind, sB1[1], ld("B2", cB2, "V"), ld("B3", cB3, "V"), ld("PR", cPR, "V"), P.val_q["issue"].to_numpy())
    true = P.train[f"true_{kind}"].to_numpy()
    L = FT.shape[1]
    known = true >= 0
    tr = np.flatnonzero(known)
    X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
    y = np.zeros((len(tr), L), dtype=int)
    y[np.arange(len(tr)), true[tr]] = 1
    m = algos.build("kg", "lambdarank", dict(setting), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
    return m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)


def hit_rates(P: K.Prep, scores: Dict[str, np.ndarray]) -> Dict[str, Dict]:
    return {kind: K.val_summary(P, kind, scores[kind]) for kind in scores}
