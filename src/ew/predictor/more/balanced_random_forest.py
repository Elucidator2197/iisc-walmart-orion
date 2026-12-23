"""Family: balanced random forest (imbalanced-learn; EXTENDED_GRIDS): every tree is grown on a bootstrap sample in which the majority class is under-sampled to
`sampling_strategy`."""

from __future__ import annotations

SCALED = False
REQUIRES = ("imblearn",)


def build(p, seed):
    from imblearn.ensemble import BalancedRandomForestClassifier
    return BalancedRandomForestClassifier(n_jobs=-1, random_state=seed, **p)
