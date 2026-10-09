"""Product tuning studies: every component is compared exhaustively and every combination saved.

Protocol (shared by all studies):
  * Tuning / model selection uses only the training weeks, with blocked-by-week folds
    (each training week is predicted by a model trained on the other weeks).
  * The latest week is UNTOUCHED until the final study, which reports how the chosen
    configuration performs on it - it is never used to pick anything.
"""
