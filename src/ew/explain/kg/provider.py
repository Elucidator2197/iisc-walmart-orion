"""Data of the knowledge-graph contest (PLAN 9): the frame rows of a fold with the ticket facts of the case rows.

get(scale, fold) returns (train, valid):
  train = every frame row of the fold's training weeks (after the purge), with, for the label-1 rows, the ticket's number, opening time, issue type
          (labels v5), fix class (resolution), title and text;
  valid = one row per case ticket of the validation week that has a known fix: the ticket's last label-1 row (the state at alert time), with the same
          ticket columns.
Smoke scale reads the dev frame (the 1% PC slice holds no known-fix case ticket in a fold; OQ-47), keeps all case rows and a seeded sample of the other
training rows (`kg.smoke.max_train_rows`) and at most `kg.smoke.max_valid_tickets` validation tickets chosen by the salted hash.
Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.classifiers import tickets as T
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str

FRAME_COLS = ["pc_key", "ref_day", "end_day", "week", "label", "ticket_key"]


class KGProvider(P.FrameProvider):
    def __init__(self, cfg: Optional[Dict[str, Any]] = None, tickets: Optional[pd.DataFrame] = None):
        super().__init__()
        self.cfg = cfg or config.load_contest_config("kg")
        self.k = self.cfg["kg"]
        self._tickets = tickets

    def tickets(self, keys) -> pd.DataFrame:
        """Ticket facts of the given ticket keys: number, opened_at, issue_type, fix (raw resolution class), title, text."""
        if self._tickets is None:
            meta = FR.load_tickets()
            meta["ticket_key"] = [T.ticket_key(n) for n in meta["number"]]
            want = set(keys)
            meta = meta[meta["ticket_key"].isin(want)]
            tdir = paths.get_ticket_store()
            parts = []
            for w in T.week_labels(5, 39):
                f = tdir / f"{w}.parquet"
                if f.exists():
                    x = pd.read_parquet(f, columns=["number", "short_description", "description"])
                    x["number"] = x["number"].astype(str)
                    parts.append(x[x["number"].isin(set(meta["number"]))])
            text = pd.concat(parts, ignore_index=True).drop_duplicates("number")
            t = meta.merge(text, on="number", how="left")
            t["title"] = t["short_description"].fillna("").astype(str)
            t["text"] = T.model_text(t)
            self._tickets = t.rename(columns={"issue_v5": "issue_type", "resolution": "fix"})[
                ["ticket_key", "number", "opened_at", "issue_type", "fix", "title", "text"]]
        return self._tickets

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        FO.assert_readable([fold])
        smoke = scale == "smoke"
        f = self._frame("dev" if smoke else scale, variant)
        tr_mask, va_mask = FO.fold_masks(f, fold)
        cols = FRAME_COLS + F.FEATURE_COLS
        train = f.loc[tr_mask, cols].reset_index(drop=True)
        va = f.loc[va_mask & (f["label"] == 1), cols].sort_values("ref_day")
        valid = va.drop_duplicates("ticket_key", keep="last").reset_index(drop=True)
        info = self.tickets(set(f.loc[f["label"] == 1, "ticket_key"]))                  # every case ticket of the frame, loaded once
        train = train.merge(info, on="ticket_key", how="left")
        valid = valid.merge(info, on="ticket_key", how="left")
        unknown = set(self.k["unknown_fix"])
        valid = valid[valid["fix"].notna() & ~valid["fix"].isin(unknown)].reset_index(drop=True)
        if smoke:
            rng = np.random.RandomState(int(self.k["seed"]))
            case = (train["label"] == 1).to_numpy()
            rest = np.flatnonzero(~case)
            take = rng.choice(rest, max(0, min(len(rest), int(self.k["smoke"]["max_train_rows"]) - int(case.sum()))), replace=False)
            train = train.iloc[np.sort(np.r_[np.flatnonzero(case), take])].reset_index(drop=True)
            order = np.argsort([FR.salted_u(k, "kg-smoke") for k in valid["ticket_key"]], kind="mergesort")[:int(self.k["smoke"]["max_valid_tickets"])]
            valid = valid.iloc[np.sort(order)].reset_index(drop=True)
        train["opened_at"] = pd.to_datetime(train["opened_at"])
        valid["opened_at"] = pd.to_datetime(valid["opened_at"])
        valid["label"] = 1
        for part in (train, valid):
            part.attrs["fold"], part.attrs["scale"] = fold, scale
        return train, valid

    def rows(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """(training rows, validation rows) of the fold, every row, without ticket columns (for the blast-radius test)."""
        FO.assert_readable([fold])
        f = self._frame("dev" if scale == "smoke" else scale, variant)
        tr_mask, va_mask = FO.fold_masks(f, fold)
        cols = FRAME_COLS + F.FEATURE_COLS
        tr, va = f.loc[tr_mask, cols].reset_index(drop=True), f.loc[va_mask, cols].reset_index(drop=True)
        if scale == "smoke":
            rng = np.random.RandomState(int(self.k["seed"]))
            cap = int(self.k["smoke"]["max_train_rows"])
            case = (tr["label"] == 1).to_numpy()
            rest = np.flatnonzero(~case)
            take = rng.choice(rest, max(0, min(len(rest), cap - int(case.sum()))), replace=False)
            tr = tr.iloc[np.sort(np.r_[np.flatnonzero(case), take])].reset_index(drop=True)
            capv = min(len(va), cap // 3)
            va = va.iloc[np.sort(rng.choice(len(va), capv, replace=False))].reset_index(drop=True)
        return tr, va

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        build = paths.get_ticket_store() / "_build.json"
        return sha256_str(canonical_json({"frame": super().frame_hash("dev" if scale == "smoke" else scale, variant), "scale": scale, "kg": self.k,
                                          "ticket_store": sha256_file(build) if build.is_file() else "missing"}))
