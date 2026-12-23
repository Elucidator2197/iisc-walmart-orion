"""Family: AdaBoost over decision trees of depth `base_depth` (EXTENDED_GRIDS). algorithm SAMME (the SAMME.R option is removed in newer scikit-learn)."""

from __future__ import annotations

SCALED = True          # standardised in front: trees ignore the scale, but a tiny-scale input (range under 1e-7) would make every split impossible and AdaBoost refuses a base learner that is no better than chance
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.ensemble import AdaBoostClassifier
    from sklearn.tree import DecisionTreeClassifier
    q = dict(p)
    depth = q.pop("base_depth", 1)
    return AdaBoostClassifier(estimator=DecisionTreeClassifier(max_depth=depth, random_state=seed), algorithm="SAMME", random_state=seed, **q)
