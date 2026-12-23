"""Family: quadratic discriminant analysis (EXTENDED_GRIDS). reg_param shrinks each class covariance towards the identity (needed with 135 correlated inputs)."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis
    return QuadraticDiscriminantAnalysis(**p)
