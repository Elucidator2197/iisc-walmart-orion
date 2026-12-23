"""Rounds: the full study run in steps where each round uses more training data and more test data and only the best settings move on (docs/PLAN.md section 12).

Nothing here is covered by the code hash of a stored row (the hash covers the candidate's file, ew/core, ew/contest and the contest YAML): the round machinery wraps the
engine instead of editing it, so the job key, code hash and config hash of every setting are the ones a plain `make run` gives (tests/unit/test_rounds_hashes.py).
"""
