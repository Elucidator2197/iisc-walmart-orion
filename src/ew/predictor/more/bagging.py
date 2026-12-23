"""Family: bagging of decision trees of depth `base_depth` (EXTENDED_GRIDS): n_estimators trees, each on a bootstrap share `max_samples` of the rows and a share
`max_features` of the inputs."""

from __future__ import annotations

SCALED = False
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.ensemble import BaggingClassifier
    from sklearn.tree import DecisionTreeClassifier
    q = dict(p)
    depth = q.pop("base_depth", None)
    return BaggingClassifier(estimator=DecisionTreeClassifier(max_depth=depth, random_state=seed), n_jobs=-1, random_state=seed, **q)
