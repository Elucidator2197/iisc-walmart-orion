"""Family: CatBoost gradient boosting (EXTENDED_GRIDS). Nothing is written to disk (allow_writing_files False), one process, all cores."""

from __future__ import annotations

SCALED = False
REQUIRES = ("catboost",)


def build(p, seed):
    from catboost import CatBoostClassifier
    return CatBoostClassifier(random_seed=seed, thread_count=-1, verbose=0, allow_writing_files=False, **p)
