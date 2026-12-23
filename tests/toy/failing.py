"""Toy candidate that always fails (tests only)."""

from __future__ import annotations

from ew.contest.candidate import Candidate


class ToyFailingCandidate(Candidate):
    def __init__(self):
        super().__init__(name="toy_failing", family="broken", simplicity_rank=3)

    def fit_score(self, train, valid, params, seed):
        raise RuntimeError("Simulated intentional failure in toy candidate")
