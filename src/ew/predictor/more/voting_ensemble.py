"""Family: soft-voting ensemble (EXTENDED_GRIDS). `members` is a list of {family, params}; each member is built exactly as its own family is (ew.predictor.families.make_classifier)
and the ensemble averages their probabilities (weights optional). The members named in the contest YAML are the families that led the plan's earlier results; the actual top
families of a run are used by editing `members` (a new setting, not a change)."""

from __future__ import annotations

SCALED = True
REQUIRES = ("sklearn",)


def members(p, seed):
    from ew.predictor import families
    return [(f"{i}_{m['family']}", families.make_classifier(m["family"], dict(m.get("params") or {}), seed)) for i, m in enumerate(p["members"])]


def build(p, seed):
    from sklearn.ensemble import VotingClassifier
    return VotingClassifier(estimators=members(p, seed), voting="soft", weights=p.get("weights"), n_jobs=1)
