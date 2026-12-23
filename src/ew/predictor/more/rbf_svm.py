"""Family: support vector machine with an RBF kernel (EXTENDED_GRIDS). Slow on many rows, so the contest YAML gives every setting a training cap (`train_sample`, applied by
ew.predictor.families.FamilyCandidate.prepare). It gives margins only, so build_model wraps it in the Platt (3-fold sigmoid) calibration like the linear SVM."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.svm import SVC
    return SVC(kernel="rbf", probability=False, cache_size=1000, random_state=seed, **p)
