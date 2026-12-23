"""Inputs of the fusion models: the 12 family scores (F1), + PROFILE (F2), + HISTORY (F3), for the frame rows (train, validation) and for every scorable PC on the five validation Saturdays.

The family score enters the model as log(1 + score): the raw scores run from 0 to 10^8 (a MAD of 0 is floored at 1e-6), a monotone change that XGBoost does not feel and that keeps the logistic regression
of the quick check from being ruled by a few huge values. A missing family score (a PC with no reading of the family: for example no battery on a desktop) stays missing; XGBoost handles it
natively (`native_missing_prefixes: [fs_]`), the logistic regression fills it with the training median as with every input.
"""

from __future__ import annotations

import json
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ew.direct import data as DT
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.frame_v3b import static as SC
from ew.mixed import settings as S
from ew.mixed.scores import family_keys, sdir

PREFIX = "fs_"


def fs_names() -> List[str]:
    return [PREFIX + k for k in family_keys()]


class Store:
    """The family scores [PC rows, 105 alert days, 12] (memory-mapped) with the lookup from universe positions."""

    def __init__(self, name: str = "family_scores"):
        d = sdir()
        self.F = np.load(d / f"{name}.npy", mmap_mode="r")
        self.sel = np.load(d / f"{name}_pc_index.npy")
        self.u = EL.universe()
        self.row_of = np.full(len(self.u), -1, dtype=np.int64)
        self.row_of[self.sel] = np.arange(len(self.sel))
        self.pos = pd.Series(np.arange(len(self.u)), index=self.u)
        self.families = family_keys()

    def lookup(self, pc_key, day) -> np.ndarray:
        """float32 [rows, 12] raw family scores of (PC, alert day) pairs; NaN when the PC is not in the store or the day is outside 25 May .. 6 Sep."""
        p = self.pos.reindex(np.asarray(pc_key)).to_numpy()
        ad = S.ad_index(pd.Series(pd.to_datetime(day)))
        out = np.full((len(p), len(self.families)), np.nan, dtype=np.float32)
        ok = ~np.isnan(p) & (ad >= 0) & (ad < S.N_AD)
        r = np.where(ok, self.row_of[np.where(ok, p, 0).astype(np.int64)], -1)
        ok &= r >= 0
        out[ok] = np.asarray(self.F[r[ok], ad[ok], :])
        return out

    def day_slice(self, ad_first: int, ad_last: int) -> np.ndarray:
        return np.asarray(self.F[:, ad_first:ad_last + 1, :])


def transform(raw: np.ndarray) -> np.ndarray:
    """mixed_v1: log(1 + score) (the raw scores ran to 10^8). mixed_v2: the scores are capped distances (0 to 10) and enter as they are (a monotone change makes no difference to XGBoost)."""
    if S.CONTEST == "mixed_v1":
        return np.log1p(np.where(np.isnan(raw), np.nan, raw)).astype(np.float32)
    return np.asarray(raw, dtype=np.float32)


def family_frame(pc_key, day, store: Store) -> pd.DataFrame:
    return pd.DataFrame(transform(store.lookup(pc_key, day)), columns=fs_names())


def load_block(block: str, groups: List[str], store: Store) -> pd.DataFrame:
    """Frame rows (keys, labels, weight) + the family scores + the frame inputs of the other groups (PROFILE, HISTORY), raw values."""
    other = [g for g in groups if g != "FAMILIES"]
    base = DT.load_block(1, block, other)
    n_meta = len(base.columns) - sum(1 for _ in DT.kept_columns(1, other))
    fam = family_frame(base["pc_key"], base["ref_day"], store) if "FAMILIES" in groups else pd.DataFrame(index=base.index)
    return pd.concat([base.iloc[:, :n_meta], fam, base.iloc[:, n_meta:]], axis=1)


def input_set_columns(groups: List[str]) -> List[str]:
    other = [g for g in groups if g != "FAMILIES"]
    return (fs_names() if "FAMILIES" in groups else []) + DT.kept_columns(1, other)


# ------------------------------------------------------------------------------------------------ the five validation Saturdays, whole fleet
def saturdays() -> List[pd.Timestamp]:
    return [d for d in S.days(S.VAL_FIRST, S.VAL_LAST) if d.weekday() == 5]


def saturday_dir():
    return S.sub("saturday")


def build_saturday_inputs(log=S.log) -> None:
    """PROFILE and HISTORY of every scorable PC on the five validation Saturdays (the frame's inputs, built by the code of the daily scoring), written to results/mixed_v1/saturday/."""
    S.check_disk("saturday inputs")
    plan = F.Plan(1)
    P = __import__("ew.frame_v3b.settings", fromlist=["x"]).load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    _, scor = EL.scorable()
    u = EL.universe()
    parts = []
    for sat in saturdays():
        ad = (sat - S.TRAIN_FIRST).days
        pc = np.flatnonzero(scor[:, ad])
        rows = pd.DataFrame({"pc_key": u[pc].to_numpy(), "ref_day": sat})
        reg = SC.registry_profile()
        base = reg.reindex(rows["pc_key"].to_numpy()).reset_index(drop=True).astype(np.float32)
        dev = SC.device_extra_profile(con, rows, 1)
        first = pd.to_datetime(rows["pc_key"].map(F.history_battery_cache(con))).reset_index(drop=True)
        end = (pd.to_datetime(rows["ref_day"]) - pd.Timedelta(days=1)).reset_index(drop=True)
        flag = (first <= end).astype(np.float32).rename("pf_has_battery_reading")
        prof = pd.concat([base, dev.astype(np.float32).reset_index(drop=True), flag], axis=1)[plan.group_cols["PROFILE"]]
        hist = SC.history(rows, L).reset_index(drop=True)[plan.group_cols["HISTORY"]].astype(np.float32)
        df = pd.concat([pd.DataFrame({"pos": pc.astype(np.int64), "ad": ad}), prof, hist], axis=1)
        parts.append(df)
        log(f"saturday inputs: {sat.date()} {len(df):,} scorable PCs")
    pd.concat(parts, ignore_index=True).to_parquet(saturday_dir() / "inputs.parquet", index=False, compression="zstd")


def load_saturday_inputs() -> pd.DataFrame:
    return pd.read_parquet(saturday_dir() / "inputs.parquet")
