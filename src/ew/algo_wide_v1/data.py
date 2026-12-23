"""Training and validation inputs of the two architectures (direct A4: 924 inputs; mixed F3: 12 family scores + profile + history), written once as float32 .npy files for the workers, and the training world
(the training tickets with their frame rows) used to count the tickets named in the top 3 on held-out folds."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import settings as S
from ew.direct import data as DT
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK


def ddir():
    return S.sub("data")


class Data:
    def __init__(self, arch: str, log=S.log):
        self.arch = arch
        d = ddir()
        if arch == "direct":
            tr = DT.load_block(1, "train", S.A4_GROUPS)
            va = DT.load_block(1, "validation", S.A4_GROUPS)
            cols = DT.kept_columns(1, S.A4_GROUPS)
        else:
            from ew.mixed import features as FT
            store = FT.Store()
            groups = {"mixed": ["FAMILIES", "PROFILE", "HISTORY"], "mixedF1": ["FAMILIES"], "mixedF2": ["FAMILIES", "PROFILE"]}[arch]
            tr = FT.load_block("train", groups, store)
            va = FT.load_block("validation", groups, store)
            cols = FT.input_set_columns(groups)
        self.cols = list(cols)
        keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]
        self.train = tr[keys].reset_index(drop=True)
        self.valid = va[keys].reset_index(drop=True)
        self.Y = self.train[[f"t{i}" for i in range(S.K)]].to_numpy(int)
        self.wk = self.train["wk"].to_numpy()
        self.folds: Dict[str, List[int]] = FS.fv()["oof_folds"]
        self.root = str(d)
        if not (d / f"{arch}_train.npy").exists():
            np.save(d / f"{arch}_train.npy", tr[self.cols].to_numpy(np.float32))
            np.save(d / f"{arch}_valid.npy", va[self.cols].to_numpy(np.float32))
            np.save(d / f"{arch}_Y.npy", self.Y)
            np.save(d / f"{arch}_wk.npy", self.wk)
            native = [j for j, c in enumerate(self.cols) if c.startswith("fs_")] if arch.startswith("mixed") else []
            (d / f"{arch}_meta.json").write_text(json.dumps({"native_idx": native, "n_inputs": len(self.cols)}))
        log(f"{arch}: train {len(tr):,} rows, validation {len(va):,} rows, {len(self.cols)} inputs")
        del tr, va


class TrainWorld:
    """The training tickets with their frame rows, for counting the tickets of W22-W31 named correctly in the top 3 on held-out folds."""

    def __init__(self, rows: pd.DataFrame):
        P = FS.load_population()
        order = TK.train_order(P)
        L = SC.long_tickets(P, SC.open_forever(P))
        self.t = TK.block_tickets(P, "train", order)
        self.row_of = TK.attach_rows(self.t, rows)
        self.open_m = SC.open_matrix(rows, L)
        self.ctx = SimpleNamespace(has_row=self.row_of >= 0, row_of=self.row_of, flags=self.t[[f"t{i}" for i in range(S.K)]].to_numpy(bool))
        self.rows = rows
