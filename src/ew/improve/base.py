"""The interface of an improvement and the state the pipeline hands to it.

An improvement is a class `Improvement` in its own module with any of these hooks (all optional; the default does nothing, so an improvement that is off is not even imported):

  filter_train(st)        LabelFilter: boolean keep-mask over the training rows (False = row not used to fit or calibrate)
  wrap_classifier(st, fn) replaces the function that fits the 8 per-issue classifiers (e.g. average of seeds); `fn(train, valid, cols, seed) -> (raw, oof)`
  score(st)               replaces how the chance matrices are made from the fits; sets st.raw / st.oof [rows, 8]
  calibrate(st)           sets st.cal (validation, calibrated chances [rows, 8]) and st.cal_note
  build_lists(st)         ListBuilder: sets st.lists (a dict of ticket-level caught vectors for the main list)
  extra(st)               extra outputs (tables) written to the run folder

The order is fixed: filter_train, wrap_classifier, score, calibrate, build_lists, extra.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

import numpy as np
import pandas as pd


class State:
    """What flows through the stages of one run."""

    def __init__(self, base, label: str, ids):
        self.base = base                      # ew.improve_v1.core.Base: frame rows (tr, va, cols, folds), world, ctx
        self.label = label
        self.ids = list(ids)
        self.keep: np.ndarray = np.ones(len(base.tr), bool)          # training rows in use
        self.tr: pd.DataFrame = base.tr
        self.va: pd.DataFrame = base.va
        self.cols = list(base.cols)
        self.seed = 0
        self.fit_classifier: Optional[Callable] = None
        self.raw: Optional[np.ndarray] = None          # validation, raw chances
        self.oof: Optional[np.ndarray] = None          # training rows in use, out-of-fold raw chances
        self.cal: Optional[np.ndarray] = None          # validation, calibrated chances
        self.cal_note: Dict[str, Any] = {}
        self.lists: Optional[Dict[str, np.ndarray]] = None
        self.notes: Dict[str, Any] = {}                # facts to report (counts, choices made on the training weeks)
        self.tables: Dict[str, pd.DataFrame] = {}      # extra tables written next to the run
        self.fit_seconds = 0.0


class ImprovementBase:
    """Optional parent: stores the settings."""

    id = "?"

    def __init__(self, settings: Dict[str, Any]):
        self.settings = dict(settings or {})
