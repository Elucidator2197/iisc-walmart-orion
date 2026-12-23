"""Family: Bernoulli naive Bayes (EXTENDED_GRIDS). The standardised inputs are turned into 0/1 at `binarize` (a z-score cut: 0.0 = above the training mean)."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.naive_bayes import BernoulliNB
    return BernoulliNB(**p)
