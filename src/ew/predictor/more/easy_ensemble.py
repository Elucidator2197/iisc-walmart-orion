"""Family: easy ensemble (imbalanced-learn; EXTENDED_GRIDS): `n_estimators` AdaBoost models (`ada_estimators` rounds of depth-1 trees), each on all the cases and a
random under-sample of the healthy rows."""

from __future__ import annotations

SCALED = True          # standardised in front: trees ignore the scale, but a tiny-scale input (range under 1e-7) would make every split impossible and AdaBoost refuses a base learner that is no better than chance
REQUIRES = ("imblearn",)


def build(p, seed):
    from imblearn.ensemble import EasyEnsembleClassifier
    from sklearn.ensemble import AdaBoostClassifier
    q = dict(p)
    rounds = q.pop("ada_estimators", 50)
    return EasyEnsembleClassifier(estimator=AdaBoostClassifier(n_estimators=rounds, algorithm="SAMME", random_state=seed), n_jobs=-1, random_state=seed, **q)
