"""Family: linear discriminant analysis (EXTENDED_GRIDS). solver svd (no shrinkage) or lsqr with a shrinkage (None, auto or a number between 0 and 1)."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    return LinearDiscriminantAnalysis(**p)
