"""Family: stacking ensemble (EXTENDED_GRIDS). The `members` (as in voting_ensemble) give probabilities through 3-fold cross-validation, and a logistic regression with
C = `final_C` combines them."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def build(p, seed):
    from sklearn.ensemble import StackingClassifier
    from sklearn.linear_model import LogisticRegression
    from ew.predictor.more.voting_ensemble import members
    return StackingClassifier(estimators=members(p, seed), final_estimator=LogisticRegression(C=float(p.get("final_C", 1.0)), max_iter=1000), cv=3,
                              stack_method="predict_proba", n_jobs=1)
