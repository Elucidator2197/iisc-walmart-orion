"""Family: complement naive Bayes (EXTENDED_GRIDS). It needs non-negative inputs, so the 135 inputs are first scaled to [0, 1] on the training rows (values outside the
training range are clipped); `norm` is the library option of the weight normalisation."""

from __future__ import annotations

NONNEG = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.naive_bayes import ComplementNB
    return ComplementNB(**p)
