"""I5 calibration weeks per issue (switch I5). BASE calibrates every issue with isotonic regression on the out-of-fold scores of W28-W31. In 21b Driver was predicted 4.1x observed on W28-W31 and 1.5x on W26-W31.
Modes: driver_w26_31 = Driver on W26-W31, the other issues as BASE (the 21b finding came from the validation weeks: stated in the results); per_issue_cv = the number of last training weeks per issue (2, 4, 6, 8 or 10)
chosen on the TRAINING weeks only by forward chaining: for each target week w in W28-W31 calibrate on the n weeks before w (not before W22) and score the weighted log loss on week w; the n with the lowest
total is used for that issue on the validation weeks (the last n training weeks)."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from ew.compare_v1 import maint as MT
from ew.direct_daily import step0 as S0
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State

NS = [2, 4, 6, 8, 10]
EPS = 1e-6


def forward_scores(oof: np.ndarray, tr: pd.DataFrame) -> pd.DataFrame:
    odf = pd.DataFrame({"wk": tr["wk"].to_numpy(), "weight": tr["weight"].to_numpy(float), **{f"t{i}": tr[f"t{i}"].to_numpy(int) for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    rows = []
    for i in range(S.K):
        for n in NS:
            tot, w_tot = 0.0, 0.0
            for w in (28, 29, 30, 31):
                weeks = list(range(max(22, w - n), w))
                iso = S0.fit_iso(odf, i, weeks)
                m = (odf["wk"] == w).to_numpy() & ~np.isnan(odf[f"oof_{i}"].to_numpy())
                if iso is None or not m.any():
                    continue
                p = np.clip(iso.predict(odf[f"oof_{i}"].to_numpy()[m]), EPS, 1 - EPS)
                y = odf[f"t{i}"].to_numpy()[m]
                wt = odf["weight"].to_numpy()[m]
                tot += float((wt * -(y * np.log(p) + (1 - y) * np.log(1 - p))).sum())
                w_tot += float(wt.sum())
            rows.append({"issue": S.SHORT[i], "last_weeks_used": n, "weighted_log_loss_per_row": tot / max(w_tot, 1e-12)})
    return pd.DataFrame(rows)


class Improvement(ImprovementBase):
    id = "I5"

    def calibrate(self, st: State):
        mode = self.settings.get("mode", "per_issue_cv")
        weeks_of: Dict[int, List[int]] = {i: list(S.CAL_WEEKS) for i in range(S.K)}
        if mode == "driver_w26_31":
            weeks_of[5] = list(range(26, 32))
        else:
            fs = forward_scores(st.oof, st.tr)
            st.tables["i5_forward_chaining_log_loss"] = fs
            for i in range(S.K):
                g = fs[fs["issue"] == S.SHORT[i]]
                n = int(g.loc[g["weighted_log_loss_per_row"].idxmin(), "last_weeks_used"])
                weeks_of[i] = list(range(32 - n, 32))
        cal = np.full(st.raw.shape, np.nan)
        cache: Dict[tuple, list] = {}
        for i in range(S.K):
            k = tuple(weeks_of[i])
            if k not in cache:
                cache[k] = MT.calibrate(st.oof, st.tr, list(k))
            cal[:, i] = MT.apply_cal(cache[k], st.raw)[:, i]
        st.cal = cal
        st.notes["I5_mode"] = mode
        st.notes["I5_calibration_weeks"] = {S.SHORT[i]: f"W{weeks_of[i][0]}-W{weeks_of[i][-1]}" for i in range(S.K)}
