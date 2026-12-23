"""Family: ridge classifier (EXTENDED_GRIDS): least squares on the +1/-1 label with an L2 penalty alpha. Margins only, so build_model wraps it in the Platt calibration."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.linear_model import RidgeClassifier
    return RidgeClassifier(random_state=seed, **p)
