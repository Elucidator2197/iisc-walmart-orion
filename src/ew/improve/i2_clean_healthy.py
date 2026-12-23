"""I2 cleaner healthy examples (switch I2). A healthy training row is a PC-week with no ticket of the 8 issues in the frame; some of them are not healthy: the caller of an UNLINKED 8-issue ticket (a ticket the existing links
could not tie to a PC) used that PC as their last logged-in PC that day (the step-20 last-user rule, a unique PC that day) in the week of the row's label window [S, S+7). Those rows are dropped from the training set (fit and
calibration); the validation labels are unchanged. Files read: results/link_v2/links/extras.parquet (salted ticket and PC keys, no caller)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.core import paths
from ew.improve.base import ImprovementBase, State


class Improvement(ImprovementBase):
    id = "I2"

    def filter_train(self, st: State):
        e = pd.read_parquet(paths.get_results_dir("link_v2") / "links" / "extras.parquet", columns=["set", "last_pc", "last_n", "sat", "block"] + [f"t{i}" for i in range(8)])
        e = e[(e["set"] == "extra") & (e["last_n"] == 1) & e[[f"t{i}" for i in range(8)]].any(axis=1) & e["last_pc"].notna()]
        key = set(zip(e["last_pc"].astype(str), pd.to_datetime(e["sat"])))
        tr = st.base.tr
        hit = np.array([(k, pd.Timestamp(d)) in key for k, d in zip(tr["pc_key"], tr["ref_day"])])
        healthy = (tr["part"] == "healthy").to_numpy()
        drop = hit & healthy
        st.notes["I2_unlinked_8issue_tickets_with_unique_last_user_pc"] = int(len(e))
        st.notes["I2_healthy_training_rows_dropped"] = int(drop.sum())
        st.notes["I2_healthy_training_rows"] = int(healthy.sum())
        st.notes["I2_dropped_share_of_healthy"] = float(drop.sum() / max(healthy.sum(), 1))
        st.notes["I2_dropped_weight_share"] = float(tr["weight"].to_numpy(float)[drop].sum() / max(tr["weight"].to_numpy(float)[healthy].sum(), 1e-9))
        st.notes["I2_case_rows_with_this_match"] = int((hit & ~healthy).sum())
        return ~drop
