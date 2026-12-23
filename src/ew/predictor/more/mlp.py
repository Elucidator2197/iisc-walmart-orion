"""Family: multi-layer perceptron (EXTENDED_GRIDS): 1 to 3 hidden layers of `hidden` units (a list), L2 penalty alpha, Adam, early stopping on a 10% validation share of
the training rows (validation_fraction)."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.neural_network import MLPClassifier
    q = dict(p)
    hidden = tuple(int(h) for h in q.pop("hidden"))
    return MLPClassifier(hidden_layer_sizes=hidden, early_stopping=True, validation_fraction=0.1, n_iter_no_change=10, max_iter=200, random_state=seed, **q)
